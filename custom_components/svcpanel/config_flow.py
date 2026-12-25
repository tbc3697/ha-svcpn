"""Config flow for the svcpanel integration."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .api import (
    SvcpanelApi,
    SvcpanelApiError,
    SvcpanelAuthError,
    SvcpanelUnsupportedVersion,
)
from .const import (
    CONF_ENABLE_CONTROL,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    CONF_URL,
    DEFAULT_ENABLE_CONTROL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_URL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)


def _token_selector() -> selector.TextSelector:
    return selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
    )


def _normalize_url(value: str) -> str:
    value = value.strip()
    if "://" not in value:
        value = f"http://{value}"
    return value.rstrip("/")


def _valid_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _supports_control(snapshot: dict[str, Any]) -> bool:
    capabilities = snapshot.get("capabilities")
    return isinstance(capabilities, dict) and capabilities.get("control") is True


class SvcpanelConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle adding an svcpanel host."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> SvcpanelOptionsFlow:
        """Return the options flow."""
        return SvcpanelOptionsFlow()

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial setup form."""
        errors: dict[str, str] = {}
        if user_input is not None:
            url = _normalize_url(str(user_input[CONF_URL]))
            token = str(user_input[CONF_TOKEN]).strip()
            enable_control = bool(user_input.get(CONF_ENABLE_CONTROL))
            if not _valid_url(url):
                errors["base"] = "invalid_url"
            elif not token:
                errors["base"] = "invalid_auth"
            else:
                api = SvcpanelApi(self.hass, url, token)
                try:
                    snapshot = await api.async_get_snapshot()
                except SvcpanelAuthError:
                    errors["base"] = "invalid_auth"
                except SvcpanelUnsupportedVersion:
                    errors["base"] = "unsupported_version"
                except SvcpanelApiError:
                    errors["base"] = "cannot_connect"
                except Exception:
                    errors["base"] = "unknown"
                else:
                    if enable_control and not _supports_control(snapshot):
                        errors["base"] = "control_not_available"
                    else:
                        host = snapshot.get("host") or {}
                        host_id = str(host.get("id") or host.get("name") or url)
                        await self.async_set_unique_id(host_id)
                        self._abort_if_unique_id_configured()
                        return self.async_create_entry(
                            title=str(host.get("name") or host_id or "svcpanel"),
                            data={CONF_URL: url, CONF_TOKEN: token},
                            options={CONF_ENABLE_CONTROL: enable_control},
                        )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL, default=DEFAULT_URL): str,
                    vol.Required(CONF_TOKEN): _token_selector(),
                    vol.Required(
                        CONF_ENABLE_CONTROL,
                        default=DEFAULT_ENABLE_CONTROL,
                    ): selector.BooleanSelector(),
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: dict[str, Any],
    ) -> ConfigFlowResult:
        """Handle a token rotation or expired token."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Ask for a replacement API token."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = str(user_input[CONF_TOKEN]).strip()
            api = SvcpanelApi(self.hass, entry.data[CONF_URL], token)
            try:
                snapshot = await api.async_get_snapshot()
            except SvcpanelAuthError:
                errors["base"] = "invalid_auth"
            except SvcpanelUnsupportedVersion:
                errors["base"] = "unsupported_version"
            except SvcpanelApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"
            else:
                controls_enabled = bool(
                    entry.options.get(
                        CONF_ENABLE_CONTROL, DEFAULT_ENABLE_CONTROL
                    )
                )
                if controls_enabled and not _supports_control(snapshot):
                    errors["base"] = "control_not_available"
                else:
                    return self.async_update_reload_and_abort(
                        entry,
                        data_updates={CONF_TOKEN: token},
                    )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TOKEN): _token_selector(),
                }
            ),
            errors=errors,
            description_placeholders={"url": entry.data[CONF_URL]},
        )


class SvcpanelOptionsFlow(OptionsFlowWithReload):
    """Options for a configured svcpanel host."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage polling and optional service controls."""
        errors: dict[str, str] = {}
        if user_input is not None:
            enable_control = bool(user_input.get(CONF_ENABLE_CONTROL))
            if enable_control:
                api = SvcpanelApi(
                    self.hass,
                    self.config_entry.data[CONF_URL],
                    self.config_entry.data[CONF_TOKEN],
                )
                try:
                    snapshot = await api.async_get_snapshot()
                except SvcpanelAuthError:
                    errors["base"] = "invalid_auth"
                except SvcpanelUnsupportedVersion:
                    errors["base"] = "unsupported_version"
                except SvcpanelApiError:
                    errors["base"] = "cannot_connect"
                except Exception:
                    errors["base"] = "unknown"
                else:
                    if not _supports_control(snapshot):
                        errors["base"] = "control_not_available"
            if not errors:
                options = dict(self.config_entry.options)
                options[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
                options[CONF_ENABLE_CONTROL] = enable_control
                return self.async_create_entry(title="", data=options)

        try:
            current = int(
                self.config_entry.options.get(
                    CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                )
            )
        except (TypeError, ValueError):
            current = DEFAULT_SCAN_INTERVAL
        current_control = bool(
            self.config_entry.options.get(
                CONF_ENABLE_CONTROL, DEFAULT_ENABLE_CONTROL
            )
        )
        if user_input is not None:
            try:
                current = int(user_input[CONF_SCAN_INTERVAL])
            except (TypeError, ValueError):
                pass
            current_control = bool(user_input.get(CONF_ENABLE_CONTROL))
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=current): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                            step=1,
                            mode=selector.NumberSelectorMode.BOX,
                            unit_of_measurement="s",
                        )
                    ),
                    vol.Required(
                        CONF_ENABLE_CONTROL,
                        default=current_control,
                    ): selector.BooleanSelector(),
                }
            ),
            errors=errors,
        )
