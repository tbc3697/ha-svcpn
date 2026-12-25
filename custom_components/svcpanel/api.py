"""HTTP client for the svcpanel integration API."""

from __future__ import annotations

import asyncio
import json
from typing import Any
from urllib.parse import quote

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import API_SERVICE_ACTION_PATH, API_SNAPSHOT_PATH, API_VERSION

REQUEST_TIMEOUT = 10
ACTION_TIMEOUT = 240


class SvcpanelApiError(Exception):
    """Base error for svcpanel API failures."""


class SvcpanelAuthError(SvcpanelApiError):
    """Raised when the API rejects the token."""


class SvcpanelPermissionError(SvcpanelApiError):
    """Raised when the token is valid but lacks the control scope."""


class SvcpanelUnsupportedVersion(SvcpanelApiError):
    """Raised when the API schema is newer than this integration knows."""


class SvcpanelApi:
    """Small async client around the svcpanel snapshot endpoint."""

    def __init__(self, hass: HomeAssistant, base_url: str, token: str) -> None:
        self._session = async_get_clientsession(hass)
        self._base_url = base_url.rstrip("/")
        self._token = token

    async def async_get_snapshot(self) -> dict[str, Any]:
        url = f"{self._base_url}{API_SNAPSHOT_PATH}"
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self._token}",
        }
        try:
            async with self._session.get(
                url,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                if response.status in (401, 403):
                    raise SvcpanelAuthError(f"HTTP {response.status}")
                if response.status != 200:
                    body = await response.text()
                    raise SvcpanelApiError(
                        f"HTTP {response.status}: {body[:200]}"
                    )
                try:
                    data = await response.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError) as err:
                    raise SvcpanelApiError("invalid JSON response") from err
        except asyncio.TimeoutError as err:
            raise SvcpanelApiError("request timed out") from err
        except aiohttp.ClientError as err:
            raise SvcpanelApiError("connection error") from err

        if not isinstance(data, dict):
            raise SvcpanelApiError("snapshot is not an object")
        if data.get("api_version") != API_VERSION:
            raise SvcpanelUnsupportedVersion(
                f"unsupported API version: {data.get('api_version')}"
            )
        return data

    async def async_control_service(self, service_id: str, action: str) -> dict[str, Any]:
        """Start, stop or restart one managed service."""
        url = self._base_url + API_SERVICE_ACTION_PATH.format(
            service_id=quote(service_id, safe=""),
            action=quote(action, safe=""),
        )
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self._token}",
        }
        try:
            async with self._session.post(
                url,
                headers=headers,
                json={},
                timeout=aiohttp.ClientTimeout(total=ACTION_TIMEOUT),
            ) as response:
                if response.status == 401:
                    raise SvcpanelAuthError(
                        f"HTTP 401: {await self._error_detail(response)}"
                    )
                if response.status == 403:
                    raise SvcpanelPermissionError(
                        "the API token lacks the control scope"
                    )
                if response.status != 200:
                    raise SvcpanelApiError(
                        f"HTTP {response.status}: "
                        f"{await self._error_detail(response)}"
                    )
                try:
                    data = await response.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError) as err:
                    raise SvcpanelApiError("invalid JSON response") from err
        except asyncio.TimeoutError as err:
            raise SvcpanelApiError("request timed out") from err
        except aiohttp.ClientError as err:
            raise SvcpanelApiError("connection error") from err

        if not isinstance(data, dict):
            raise SvcpanelApiError("action response is not an object")
        if data.get("ok") is not True:
            detail = (
                data.get("message")
                or data.get("out")
                or data.get("error")
                or "action failed"
            )
            raise SvcpanelApiError(str(detail)[:300])
        return data

    @staticmethod
    async def _error_detail(response: aiohttp.ClientResponse) -> str:
        """Return a concise error message from a non-200 response."""
        body = await response.text()
        try:
            data = json.loads(body)
        except (TypeError, ValueError):
            return body[:200] or f"HTTP {response.status}"
        if isinstance(data, dict):
            detail = data.get("message") or data.get("error") or data.get("detail")
            if detail:
                return str(detail)[:200]
        return body[:200] or f"HTTP {response.status}"
