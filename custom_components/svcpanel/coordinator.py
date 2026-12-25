"""Data update coordinator for the svcpanel integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SvcpanelApi, SvcpanelApiError, SvcpanelAuthError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class SvcpanelCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll the svcpanel snapshot endpoint."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: SvcpanelApi,
    ) -> None:
        try:
            scan_interval = int(
                entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            )
        except (TypeError, ValueError):
            scan_interval = DEFAULT_SCAN_INTERVAL
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"svcpanel {entry.title}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch the latest snapshot from svcpanel."""
        try:
            return await self.api.async_get_snapshot()
        except SvcpanelAuthError as err:
            raise ConfigEntryAuthFailed("The svcpanel API token was rejected") from err
        except SvcpanelApiError as err:
            raise UpdateFailed(f"Error communicating with svcpanel: {err}") from err
