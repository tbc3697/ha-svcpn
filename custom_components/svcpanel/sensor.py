"""Host sensors for the svcpanel integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .coordinator import SvcpanelCoordinator
from .entity import SvcpanelEntity

SENSORS: tuple[tuple[SensorEntityDescription, str, str], ...] = (
    (
        SensorEntityDescription(
            key="cpu_usage",
            name="CPU Usage",
            native_unit_of_measurement="%",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:cpu-64-bit",
        ),
        "host",
        "cpu_percent",
    ),
    (
        SensorEntityDescription(
            key="memory_usage",
            name="Memory Usage",
            native_unit_of_measurement="%",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:memory",
        ),
        "host",
        "mem_percent",
    ),
    (
        SensorEntityDescription(
            key="disk_usage",
            name="Disk Usage",
            native_unit_of_measurement="%",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:harddisk",
        ),
        "host",
        "disk_percent",
    ),
    (
        SensorEntityDescription(
            key="memory_used",
            name="Memory Used",
            native_unit_of_measurement="GB",
            device_class=SensorDeviceClass.DATA_SIZE,
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:memory",
        ),
        "host",
        "mem_used_gb",
    ),
    (
        SensorEntityDescription(
            key="memory_total",
            name="Memory Total",
            native_unit_of_measurement="GB",
            device_class=SensorDeviceClass.DATA_SIZE,
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:memory",
        ),
        "host",
        "mem_total_gb",
    ),
    (
        SensorEntityDescription(
            key="disk_used",
            name="Disk Used",
            native_unit_of_measurement="GB",
            device_class=SensorDeviceClass.DATA_SIZE,
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:harddisk",
        ),
        "host",
        "disk_used_gb",
    ),
    (
        SensorEntityDescription(
            key="disk_total",
            name="Disk Total",
            native_unit_of_measurement="GB",
            device_class=SensorDeviceClass.DATA_SIZE,
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:harddisk",
        ),
        "host",
        "disk_total_gb",
    ),
    (
        SensorEntityDescription(
            key="cpu_temperature",
            name="CPU Temperature",
            native_unit_of_measurement="°C",
            device_class=SensorDeviceClass.TEMPERATURE,
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:thermometer",
        ),
        "host",
        "cpu_temp_c",
    ),
    (
        SensorEntityDescription(
            key="fan_speed",
            name="Fan Speed",
            native_unit_of_measurement="rpm",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:fan",
        ),
        "host",
        "fan_rpm",
    ),
    (
        SensorEntityDescription(
            key="uptime",
            name="Uptime",
            native_unit_of_measurement="h",
            device_class=SensorDeviceClass.DURATION,
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:clock-outline",
        ),
        "host",
        "uptime_h",
    ),
    (
        SensorEntityDescription(
            key="load_1m",
            name="Load 1m",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:speedometer",
        ),
        "host",
        "load1",
    ),
    (
        SensorEntityDescription(
            key="cpu_cores",
            name="CPU Cores",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:cpu-64-bit",
        ),
        "host",
        "cores",
    ),
    (
        SensorEntityDescription(
            key="services_running",
            name="Services Running",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:play-circle-outline",
        ),
        "summary",
        "services_running",
    ),
    (
        SensorEntityDescription(
            key="services_total",
            name="Services Total",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:server",
        ),
        "summary",
        "services_total",
    ),
    (
        SensorEntityDescription(
            key="services_issues",
            name="Services Issues",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:alert-circle-outline",
        ),
        "summary",
        "services_issues",
    ),
    (
        SensorEntityDescription(
            key="systemd_failed",
            name="Systemd Failed",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:alert-octagon-outline",
        ),
        "summary",
        "systemd_failed",
    ),
    (
        SensorEntityDescription(
            key="smart_temperature",
            name="SMART Temperature",
            native_unit_of_measurement="°C",
            device_class=SensorDeviceClass.TEMPERATURE,
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:thermometer",
        ),
        "host",
        "smart_temp_c",
    ),
    (
        SensorEntityDescription(
            key="smart_wear",
            name="SMART Wear",
            native_unit_of_measurement="%",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:progress-clock",
        ),
        "host",
        "smart_wear_percent",
    ),
)


class SvcpanelMaintenanceSensor(SvcpanelEntity, SensorEntity):
    """Current svcpanel maintenance mode."""

    _attr_name = "Maintenance Mode"
    _attr_icon = "mdi:shield-check"

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_maintenance_mode"

    @property
    def native_value(self) -> str:
        """Return normal, maintenance, locked, or unknown."""
        maintenance = (self.coordinator.data or {}).get("maintenance") or {}
        if not isinstance(maintenance, dict):
            return "unknown"
        return str(maintenance.get("mode") or "unknown")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose maintenance end time and reason."""
        maintenance = (self.coordinator.data or {}).get("maintenance") or {}
        if not isinstance(maintenance, dict):
            return {}
        return {
            "until": maintenance.get("until"),
            "reason": maintenance.get("reason"),
        }


class SvcpanelLastAlertSensor(SvcpanelEntity, SensorEntity):
    """Latest service alert recorded by svcpanel."""

    _attr_name = "Last Alert"
    _attr_icon = "mdi:alert"

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_last_alert"

    @property
    def native_value(self) -> str:
        """Return the latest alert text, or a no-alert marker."""
        alerts = (self.coordinator.data or {}).get("alerts") or {}
        latest = alerts.get("latest") if isinstance(alerts, dict) else None
        if isinstance(latest, dict) and latest.get("text"):
            return str(latest["text"])
        return "无告警"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose alert counters and the latest alert metadata."""
        alerts = (self.coordinator.data or {}).get("alerts") or {}
        if not isinstance(alerts, dict):
            return {}
        latest = alerts.get("latest")
        attrs: dict[str, Any] = {
            "alert_count": alerts.get("count", 0),
            "alert_count_24h": alerts.get("count_24h", 0),
        }
        if isinstance(latest, dict):
            attrs.update(
                {
                    "latest_timestamp": latest.get("ts"),
                    "latest_name": latest.get("name"),
                    "latest_kind": latest.get("kind"),
                    "latest_text": latest.get("text"),
                }
            )
        return attrs


class SvcpanelHostSensor(SvcpanelEntity, SensorEntity):
    """A host metric exposed as a native sensor."""

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: SvcpanelCoordinator,
        entry: ConfigEntry,
        description: SensorEntityDescription,
        section: str,
        field: str,
    ) -> None:
        super().__init__(coordinator, entry)
        self.entity_description = description
        self._section = section
        self._field = field
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"

    @property
    def native_value(self) -> Any:
        """Return the current metric value."""
        data = self.coordinator.data or {}
        section = data.get(self._section) or {}
        return section.get(self._field)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Set up host sensor entities."""
    coordinator: SvcpanelCoordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        SvcpanelHostSensor(coordinator, entry, description, section, field)
        for description, section, field in SENSORS
    ]
    entities.append(SvcpanelLastAlertSensor(coordinator, entry))
    entities.append(SvcpanelMaintenanceSensor(coordinator, entry))
    async_add_entities(entities)
