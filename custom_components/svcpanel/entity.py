"""Base entities for the svcpanel integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import SvcpanelApiError
from .const import CONF_URL, DOMAIN, MANUFACTURER
from .coordinator import SvcpanelCoordinator


class SvcpanelEntity(CoordinatorEntity[SvcpanelCoordinator]):
    """Common device-backed entity."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry

    @property
    def device_info(self) -> DeviceInfo:
        """Return the svcpanel host device."""
        data = self.coordinator.data or {}
        host = data.get("host") or {}
        host_id = host.get("id") or self._entry.unique_id or self._entry.entry_id
        return DeviceInfo(
            identifiers={(DOMAIN, str(host_id))},
            name=host.get("name") or self._entry.title or "svcpanel",
            manufacturer=MANUFACTURER,
            model=host.get("model"),
            sw_version=host.get("os"),
            configuration_url=self._entry.data.get(CONF_URL),
        )


def find_service(data: dict[str, Any], service_id: str) -> dict[str, Any] | None:
    """Return one service from a snapshot by stable id."""
    for item in data.get("services") or []:
        if (item.get("id") or item.get("name")) == service_id:
            return item
    return None


async def async_control_service(
    coordinator: SvcpanelCoordinator,
    service_id: str,
    action: str,
) -> None:
    """Call the authenticated control API and refresh the snapshot."""
    try:
        await coordinator.api.async_control_service(service_id, action)
    except SvcpanelApiError as err:
        raise HomeAssistantError(
            f"svcpanel {action} failed for {service_id}: {err}"
        ) from err
    await coordinator.async_request_refresh()
