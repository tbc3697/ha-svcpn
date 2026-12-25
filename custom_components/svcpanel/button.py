"""Restart buttons for svcpanel managed services."""

from __future__ import annotations

from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_ENABLE_CONTROL, DEFAULT_ENABLE_CONTROL
from .coordinator import SvcpanelCoordinator
from .entity import SvcpanelEntity, async_control_service, find_service


class SvcpanelRestartButton(SvcpanelEntity, ButtonEntity):
    """A one-shot restart button for one managed service."""

    _attr_icon = "mdi:restart"

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
        service_id: str,
    ) -> None:
        super().__init__(coordinator, entry)
        self._service_id = service_id
        self._attr_name = f"{service_id} restart"
        self._attr_unique_id = f"{entry.entry_id}_service_restart_{service_id}"

    @property
    def available(self) -> bool:
        """Unavailable if the service disappeared from the latest snapshot."""
        return (
            super().available
            and find_service(self.coordinator.data or {}, self._service_id) is not None
        )

    async def async_press(self, **kwargs: Any) -> None:
        """Restart the service through the authenticated action API."""
        await async_control_service(self.coordinator, self._service_id, "restart")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Create restart buttons only when controls are opted in."""
    if not entry.options.get(CONF_ENABLE_CONTROL, DEFAULT_ENABLE_CONTROL):
        return
    coordinator: SvcpanelCoordinator = entry.runtime_data
    entities: list[ButtonEntity] = []
    seen: set[str] = set()
    for item in (coordinator.data or {}).get("services") or []:
        service_id = item.get("id") or item.get("name")
        if not isinstance(service_id, str) or not service_id or service_id in seen:
            continue
        if item.get("controllable") is False or item.get("self") or item.get("role") == "agent":
            continue
        seen.add(service_id)
        entities.append(SvcpanelRestartButton(coordinator, entry, service_id))
    async_add_entities(entities)
