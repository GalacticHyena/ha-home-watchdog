"""Sensor platform for Home Watchdog."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HomeWatchdogCoordinator, WatchdogData


@dataclass(frozen=True, kw_only=True)
class WatchdogSensorDescription(SensorEntityDescription):
    """Describes a Home Watchdog sensor."""

    value_fn: Callable[[WatchdogData], int | str]
    attrs_fn: Callable[[WatchdogData], dict[str, Any]]


def _compact_summary_state(data: WatchdogData) -> str:
    """Build a single-line summary that fits within HA's 255-char state limit."""
    text = data.summary.replace("\n", " | ")
    if len(text) <= 250:
        return text
    return text[:247] + "..."


SENSORS: tuple[WatchdogSensorDescription, ...] = (
    WatchdogSensorDescription(
        key="summary",
        name="Summary",
        icon="mdi:text-box-check-outline",
        value_fn=_compact_summary_state,
        attrs_fn=lambda d: {
            "full_summary": d.summary,
            "total_issues": d.total_issues,
        },
    ),
    WatchdogSensorDescription(
        key="issues",
        name="Issues",
        icon="mdi:alert-circle-outline",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.total_issues,
        attrs_fn=lambda d: {
            "summary": d.summary,
            "low_batteries": d.low_batteries,
            "errors": d.errors,
            "offline_devices": d.offline_devices,
            "pending_updates": d.pending_updates,
            "repairs": d.repairs,
        },
    ),
    WatchdogSensorDescription(
        key="low_batteries",
        name="Low batteries",
        icon="mdi:battery-alert",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: len(d.low_batteries),
        attrs_fn=lambda d: {"items": d.low_batteries},
    ),
    WatchdogSensorDescription(
        key="errors",
        name="Errors",
        icon="mdi:alert-octagon",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: len(d.errors),
        attrs_fn=lambda d: {"items": d.errors},
    ),
    WatchdogSensorDescription(
        key="offline",
        name="Offline devices",
        icon="mdi:lan-disconnect",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: len(d.offline_devices),
        attrs_fn=lambda d: {"items": d.offline_devices},
    ),
    WatchdogSensorDescription(
        key="updates",
        name="Pending updates",
        icon="mdi:package-up",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: len(d.pending_updates),
        attrs_fn=lambda d: {"items": d.pending_updates},
    ),
    WatchdogSensorDescription(
        key="repairs",
        name="HA Repairs",
        icon="mdi:wrench-clock",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: len(d.repairs),
        attrs_fn=lambda d: {"items": d.repairs},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Home Watchdog sensors."""
    coordinator: HomeWatchdogCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        HomeWatchdogSensor(coordinator, entry, description)
        for description in SENSORS
    )


class HomeWatchdogSensor(CoordinatorEntity[HomeWatchdogCoordinator], SensorEntity):
    """Represents a Home Watchdog count & detail sensor."""

    entity_description: WatchdogSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: HomeWatchdogCoordinator,
        entry: ConfigEntry,
        description: WatchdogSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Home Watchdog",
            manufacturer="HyenaWorks",
            model="Smart Health Monitor",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> int | str:
        """Return count or summary text for this sensor."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return structured details for dashboards and automations."""
        return self.entity_description.attrs_fn(self.coordinator.data)
