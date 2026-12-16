"""Binary sensor platform for Home Watchdog."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HomeWatchdogCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Home Watchdog binary sensors."""
    coordinator: HomeWatchdogCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([HomeWatchdogAlertBinarySensor(coordinator, entry)])


class HomeWatchdogAlertBinarySensor(
    CoordinatorEntity[HomeWatchdogCoordinator], BinarySensorEntity
):
    """Binary sensor that turns ON whenever any watched issue is active."""

    _attr_has_entity_name = True
    _attr_name = "Alert"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:shield-alert"

    def __init__(
        self, coordinator: HomeWatchdogCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_alert"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Home Watchdog",
            manufacturer="HyenaWorks",
            model="Smart Health Monitor",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def is_on(self) -> bool:
        """Return true if there is at least one active issue."""
        return self.coordinator.data.total_issues > 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return summary text and counts."""
        data = self.coordinator.data
        return {
            "total_issues": data.total_issues,
            "summary": data.summary,
            "low_batteries_count": len(data.low_batteries),
            "errors_count": len(data.errors),
            "offline_count": len(data.offline_devices),
            "updates_count": len(data.pending_updates),
            "repairs_count": len(data.repairs),
        }
