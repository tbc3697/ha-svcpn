"""Base entities and service selection helpers for the svcpanel integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import SvcpanelApiError
from .const import (
    CONF_CONTROL_SERVICES,
    CONF_ENABLE_CONTROL,
    CONF_URL,
    DEFAULT_ENABLE_CONTROL,
    DOMAIN,
    MANUFACTURER,
)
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


def service_ids(data: dict[str, Any]) -> set[str]:
    """Return all service ids present in a snapshot."""
    result: set[str] = set()
    for item in data.get("services") or []:
        if not isinstance(item, dict):
            continue
        service_id = item.get("id") or item.get("name")
        if isinstance(service_id, str) and service_id:
            result.add(service_id)
    return result


def controllable_services(data: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Return services that the server marks as safe to control."""
    result: list[tuple[str, dict[str, Any]]] = []
    for item in data.get("services") or []:
        if not isinstance(item, dict):
            continue
        service_id = item.get("id") or item.get("name")
        if not isinstance(service_id, str) or not service_id:
            continue
        if (
            item.get("controllable") is False
            or item.get("self")
            or item.get("role") == "agent"
        ):
            continue
        result.append((service_id, item))
    return result


def default_control_service_ids(data: dict[str, Any]) -> list[str]:
    """Default control selection: exclude the data group (MySQL/Redis)."""
    return [
        service_id
        for service_id, item in controllable_services(data)
        if item.get("group") != "数据"
    ]


def control_selected_service_ids(
    entry: ConfigEntry,
    data: dict[str, Any],
) -> set[str]:
    """Return the service ids currently allowed to expose controls."""
    if not entry.options.get(CONF_ENABLE_CONTROL, DEFAULT_ENABLE_CONTROL):
        return set()
    services = controllable_services(data)
    raw = entry.options.get(CONF_CONTROL_SERVICES)
    if raw is None:
        return {
            service_id
            for service_id, item in services
            if item.get("group") != "数据"
        }
    if isinstance(raw, str):
        selected = {raw}
    elif isinstance(raw, (list, tuple, set)):
        selected = {str(value) for value in raw}
    else:
        selected = set()
    return {service_id for service_id, _item in services if service_id in selected}


class ServiceEntityManager:
    """Keep one platform's service entities in sync with the snapshot."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        coordinator: SvcpanelCoordinator,
        async_add_entities: Callable[[list[Any]], None],
        entity_cls: type[Any],
        domain: str,
        unique_prefix: str,
        selection: Callable[[ConfigEntry, dict[str, Any]], set[str]],
    ) -> None:
        self._hass = hass
        self._entry = entry
        self._coordinator = coordinator
        self._async_add_entities = async_add_entities
        self._entity_cls = entity_cls
        self._domain = domain
        self._unique_prefix = unique_prefix
        self._selection = selection
        self._entities: dict[str, Any] = {}
        self._unsub: Callable[[], None] | None = None

    def _desired(self) -> set[str] | None:
        data = self._coordinator.data
        if not isinstance(data, dict) or not isinstance(data.get("services"), list):
            return None
        return set(self._selection(self._entry, data))

    def _cleanup_registry(self, keep: set[str]) -> None:
        registry = er.async_get(self._hass)
        prefix = f"{self._entry.entry_id}{self._unique_prefix}"
        for item in list(registry.entities.values()):
            if item.config_entry_id != self._entry.entry_id:
                continue
            if item.platform != DOMAIN or item.domain != self._domain:
                continue
            if not item.unique_id.startswith(prefix):
                continue
            service_id = item.unique_id[len(prefix):]
            if service_id in keep:
                continue
            registry.async_remove(item.entity_id)

    def _add(self, services: set[str]) -> None:
        new_entities: list[Any] = []
        for service_id in sorted(services):
            if service_id in self._entities:
                continue
            entity = self._entity_cls(self._coordinator, self._entry, service_id)
            self._entities[service_id] = entity
            new_entities.append(entity)
        if new_entities:
            self._async_add_entities(new_entities)

    def async_start(self) -> None:
        """Do initial reconciliation and subscribe to service list changes."""
        desired = self._desired()
        if desired is not None:
            self._cleanup_registry(desired)
            self._add(desired)
        self._unsub = self._coordinator.async_add_listener(self._handle_update)
        self._entry.async_on_unload(self._unsub)

    def _handle_update(self) -> None:
        desired = self._desired()
        if desired is None:
            return
        added = desired - set(self._entities)
        if added:
            self._add(added)
        for service_id in sorted(set(self._entities) - desired):
            entity = self._entities.pop(service_id)
            self._hass.async_create_task(self._async_remove_entity(entity))

    async def _async_remove_entity(self, entity: Any) -> None:
        """Remove state and entity registry entry for a disappeared service."""
        await entity.async_remove(force_remove=True)
        if getattr(entity, "entity_id", None):
            registry = er.async_get(self._hass)
            registry.async_remove(entity.entity_id)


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
