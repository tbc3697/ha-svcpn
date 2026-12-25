"""The svcpanel integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .api import SvcpanelApi
from .const import CONF_TOKEN, CONF_URL
from .coordinator import SvcpanelCoordinator

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.BUTTON,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one svcpanel host."""
    api = SvcpanelApi(hass, entry.data[CONF_URL], entry.data[CONF_TOKEN])
    coordinator = SvcpanelCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a configured svcpanel host."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
