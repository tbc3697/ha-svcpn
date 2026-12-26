"""Service status entities for the svcpanel integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .coordinator import SvcpanelCoordinator
from .entity import (
    ServiceEntityManager,
    SvcpanelEntity,
    find_service,
    service_ids,
)


class SvcpanelServicesOkBinarySensor(SvcpanelEntity, BinarySensorEntity):
    """Aggregate readiness of all managed services."""

    _attr_name = "Services OK"
    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_icon = "mdi:server"

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_services_ok"

    @property
    def is_on(self) -> bool:
        """Return true when no service is down or unhealthy."""
        summary = (self.coordinator.data or {}).get("summary") or {}
        return int(summary.get("services_issues") or 0) == 0


class SvcpanelServiceBinarySensor(SvcpanelEntity, BinarySensorEntity):
    """One managed service, represented by its ready state."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
        service_id: str,
    ) -> None:
        super().__init__(coordinator, entry)
        self._service_id = service_id
        self._attr_name = service_id
        self._attr_unique_id = f"{entry.entry_id}_service_{service_id}"
        self._attr_icon = _service_icon(service_id)

    def _service(self) -> dict[str, Any] | None:
        return find_service(self.coordinator.data or {}, self._service_id)

    @property
    def available(self) -> bool:
        """Unavailable if the service disappeared from the latest snapshot."""
        return super().available and self._service() is not None

    @property
    def is_on(self) -> bool:
        """Return true when the service is running and not unhealthy."""
        item = self._service()
        return bool(item and item.get("ready"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the details used by the integration API."""
        item = self._service()
        if item is None:
            return {}
        attrs: dict[str, Any] = {
            "service_id": item.get("id") or item.get("name"),
            "group": item.get("group"),
            "kind": item.get("kind"),
            "state": item.get("state"),
            "health": item.get("health"),
            "health_state": item.get("health_state"),
            "health_ms": item.get("health_ms"),
            "cpu_percent": item.get("cpu"),
            "memory_mb": item.get("mem_mb"),
            "restarts": item.get("restarts"),
            "uptime": item.get("etime"),
            "port": item.get("port"),
        }
        if item.get("health_error"):
            attrs["health_error"] = item["health_error"]
        return attrs


def _service_icon(service_id: str) -> str:
    if service_id in {"mysql", "redis"}:
        return "mdi:database"
    if service_id == "t2fanrd":
        return "mdi:fan"
    return "mdi:server"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Set up service binary sensors from the initial snapshot."""
    coordinator: SvcpanelCoordinator = entry.runtime_data
    async_add_entities([SvcpanelServicesOkBinarySensor(coordinator, entry)])
    manager = ServiceEntityManager(
        hass,
        entry,
        coordinator,
        async_add_entities,
        SvcpanelServiceBinarySensor,
        "binary_sensor",
        "_service_",
        lambda _entry, data: service_ids(data),
    )
    manager.async_start()
