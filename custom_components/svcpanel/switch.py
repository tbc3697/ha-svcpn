"""Start/stop switches for svcpanel managed services."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_ENABLE_CONTROL, DEFAULT_ENABLE_CONTROL
from .coordinator import SvcpanelCoordinator
from .entity import SvcpanelEntity, async_control_service, find_service


class SvcpanelServiceSwitch(SvcpanelEntity, SwitchEntity):
    """Power switch backed by the svcpanel start/stop actions."""

    _attr_icon = "mdi:power"

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
        service_id: str,
    ) -> None:
        super().__init__(coordinator, entry)
        self._service_id = service_id
        self._attr_name = service_id
        self._attr_unique_id = f"{entry.entry_id}_service_switch_{service_id}"

    def _service(self) -> dict[str, Any] | None:
        return find_service(self.coordinator.data or {}, self._service_id)

    @property
    def available(self) -> bool:
        """Unavailable if the service disappeared from the latest snapshot."""
        return super().available and self._service() is not None

    @property
    def is_on(self) -> bool:
        """Return true when the service is running."""
        item = self._service()
        return bool(item and item.get("state") == "running")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the operational state alongside the power control."""
        item = self._service()
        if item is None:
            return {}
        attrs: dict[str, Any] = {
            "service_id": self._service_id,
            "group": item.get("group"),
            "health_state": item.get("health_state"),
            "cpu_percent": item.get("cpu"),
            "memory_mb": item.get("mem_mb"),
            "uptime": item.get("etime"),
            "port": item.get("port"),
        }
        if item.get("health_error"):
            attrs["health_error"] = item["health_error"]
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start the service."""
        await async_control_service(self.coordinator, self._service_id, "start")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the service."""
        await async_control_service(self.coordinator, self._service_id, "stop")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Create switches only when controls are opted in."""
    if not entry.options.get(CONF_ENABLE_CONTROL, DEFAULT_ENABLE_CONTROL):
        return
    coordinator: SvcpanelCoordinator = entry.runtime_data
    entities: list[SwitchEntity] = []
    seen: set[str] = set()
    for item in (coordinator.data or {}).get("services") or []:
        service_id = item.get("id") or item.get("name")
        if not isinstance(service_id, str) or not service_id or service_id in seen:
            continue
        if item.get("controllable") is False or item.get("self") or item.get("role") == "agent":
            continue
        seen.add(service_id)
        entities.append(SvcpanelServiceSwitch(coordinator, entry, service_id))
    async_add_entities(entities)
