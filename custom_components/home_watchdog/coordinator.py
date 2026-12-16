"""Coordinator for the Home Watchdog integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
    label_registry as lr,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    BENIGN_ERROR_VALUES,
    CONF_BATTERY_THRESHOLD,
    CONF_CHECK_BATTERIES,
    CONF_CHECK_ERRORS,
    CONF_CHECK_OFFLINE,
    CONF_CHECK_REPAIRS,
    CONF_CHECK_UPDATES,
    CONF_IGNORE_LABEL,
    CONF_IGNORE_MOBILE_APP,
    CONF_IGNORED_DEVICES,
    CONF_IGNORED_ENTITIES,
    CONF_OFFLINE_MINUTES,
    CONF_SCAN_INTERVAL,
    DEFAULT_BATTERY_THRESHOLD,
    DEFAULT_CHECK_BATTERIES,
    DEFAULT_CHECK_ERRORS,
    DEFAULT_CHECK_OFFLINE,
    DEFAULT_CHECK_REPAIRS,
    DEFAULT_CHECK_UPDATES,
    DEFAULT_IGNORE_LABEL,
    DEFAULT_IGNORE_MOBILE_APP,
    DEFAULT_OFFLINE_MINUTES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    OFFLINE_IGNORED_DOMAINS,
    PROBLEM_BINARY_DEVICE_CLASSES,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class WatchdogData:
    """Aggregated health data produced by Home Watchdog."""

    low_batteries: list[dict[str, Any]] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)
    offline_devices: list[dict[str, Any]] = field(default_factory=list)
    pending_updates: list[dict[str, Any]] = field(default_factory=list)
    repairs: list[dict[str, Any]] = field(default_factory=list)
    summary: str = ""

    @property
    def total_issues(self) -> int:
        """Return total number of active issues across all categories."""
        return (
            len(self.low_batteries)
            + len(self.errors)
            + len(self.offline_devices)
            + len(self.pending_updates)
            + len(self.repairs)
        )


class HomeWatchdogCoordinator(DataUpdateCoordinator[WatchdogData]):
    """Periodically scans Home Assistant states and registries for actionable issues."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self._unavailable_since: dict[str, datetime] = {}
        scan_seconds = int(self._get_opt(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=max(15, scan_seconds)),
        )

    def _get_opt(self, key: str, default: Any) -> Any:
        if key in self.entry.options:
            return self.entry.options[key]
        if key in self.entry.data:
            return self.entry.data[key]
        return default

    async def _async_update_data(self) -> WatchdogData:
        """Scan entities, devices, and repairs and build a unified health snapshot."""
        now = dt_util.utcnow()

        battery_threshold = float(self._get_opt(CONF_BATTERY_THRESHOLD, DEFAULT_BATTERY_THRESHOLD))
        offline_minutes = float(self._get_opt(CONF_OFFLINE_MINUTES, DEFAULT_OFFLINE_MINUTES))
        check_batteries = bool(self._get_opt(CONF_CHECK_BATTERIES, DEFAULT_CHECK_BATTERIES))
        check_errors = bool(self._get_opt(CONF_CHECK_ERRORS, DEFAULT_CHECK_ERRORS))
        check_offline = bool(self._get_opt(CONF_CHECK_OFFLINE, DEFAULT_CHECK_OFFLINE))
        check_updates = bool(self._get_opt(CONF_CHECK_UPDATES, DEFAULT_CHECK_UPDATES))
        check_repairs = bool(self._get_opt(CONF_CHECK_REPAIRS, DEFAULT_CHECK_REPAIRS))
        ignore_mobile_app = bool(self._get_opt(CONF_IGNORE_MOBILE_APP, DEFAULT_IGNORE_MOBILE_APP))
        ignore_label_raw = str(self._get_opt(CONF_IGNORE_LABEL, DEFAULT_IGNORE_LABEL) or "").strip()
        ignored_devices = set(self._get_opt(CONF_IGNORED_DEVICES, []) or [])
        ignored_entities = set(self._get_opt(CONF_IGNORED_ENTITIES, []) or [])

        # Parse comma-separated tokens from ignore_label so users can also paste entity_ids or repair issue_ids
        ignore_tokens = [t.strip() for t in ignore_label_raw.split(",") if t.strip()]
        ignore_tokens_lower = {t.lower() for t in ignore_tokens}
        ignored_entities_lower = {e.lower() for e in ignored_entities} | ignore_tokens_lower

        ent_reg = er.async_get(self.hass)
        dev_reg = dr.async_get(self.hass)
        ignore_label_ids: set[str] = set()
        for tok in ignore_tokens:
            ignore_label_ids |= self._resolve_label_ids(tok)

        low_batteries: list[dict[str, Any]] = []
        battery_device_ids_with_pct: set[str] = set()
        binary_low_battery_candidates: list[tuple[str | None, dict[str, Any]]] = []
        errors: list[dict[str, Any]] = []
        pending_updates: list[dict[str, Any]] = []

        # Offline grouping: key (device_id or entity_id) -> list of (entity_id, display_name)
        offline_groups: dict[str, dict[str, Any]] = {}
        currently_unavailable_keys: set[str] = set()

        for state in self.hass.states.async_all():
            entity_id = state.entity_id
            if entity_id.lower() in ignored_entities_lower:
                continue

            reg_entry = ent_reg.async_get(entity_id)
            if reg_entry is not None:
                if reg_entry.platform == DOMAIN:
                    continue
                if reg_entry.disabled_by is not None:
                    continue
                if ignore_mobile_app and reg_entry.platform == "mobile_app":
                    continue
                if ignore_label_ids and (reg_entry.labels & ignore_label_ids):
                    continue

            device = dev_reg.async_get(reg_entry.device_id) if (reg_entry and reg_entry.device_id) else None
            if device is not None:
                if device.id in ignored_devices:
                    continue
                if ignore_label_ids and (device.labels & ignore_label_ids):
                    continue
                if ignore_mobile_app and any(
                    ident[0] == "mobile_app" for ident in device.identifiers
                ):
                    continue

            domain = state.domain
            device_class = str(state.attributes.get("device_class") or "").lower()
            friendly_name = str(state.attributes.get("friendly_name") or entity_id)
            raw_state = state.state

            # 1) Offline / Unavailable detection (grouped by device_id)
            if check_offline and domain not in OFFLINE_IGNORED_DOMAINS:
                if raw_state == STATE_UNAVAILABLE:
                    group_key = f"dev:{device.id}" if device else f"ent:{entity_id}"
                    group_name = (
                        (device.name_by_user or device.name or friendly_name)
                        if device
                        else friendly_name
                    )
                    currently_unavailable_keys.add(group_key)
                    if group_key not in offline_groups:
                        offline_groups[group_key] = {
                            "name": group_name,
                            "entities": [entity_id],
                            "device_id": device.id if device else None,
                        }
                    else:
                        offline_groups[group_key]["entities"].append(entity_id)
                    continue

            # 2) Low batteries
            if check_batteries:
                if domain == "sensor" and device_class == "battery":
                    if raw_state not in (STATE_UNAVAILABLE, STATE_UNKNOWN, ""):
                        try:
                            level = float(raw_state)
                        except (TypeError, ValueError):
                            level = None
                        if level is not None and level < battery_threshold:
                            low_batteries.append(
                                {
                                    "entity_id": entity_id,
                                    "name": friendly_name,
                                    "level": round(level),
                                }
                            )
                            if device is not None:
                                battery_device_ids_with_pct.add(device.id)
                elif domain == "binary_sensor" and device_class == "battery" and raw_state == STATE_ON:
                    binary_low_battery_candidates.append(
                        (
                            device.id if device else None,
                            {
                                "entity_id": entity_id,
                                "name": friendly_name,
                                "level": None,
                            },
                        )
                    )

            # 3) Errors, safety alarms, connectivity loss, diagnostic error/fault sensors
            if check_errors:
                error_item = self._detect_error(state, reg_entry, device_class, friendly_name)
                if error_item is not None:
                    errors.append(error_item)

            # 4) Pending updates
            if check_updates and domain == "update" and raw_state == STATE_ON:
                pending_updates.append(
                    {
                        "entity_id": entity_id,
                        "name": friendly_name,
                        "latest_version": state.attributes.get("latest_version"),
                    }
                )

        # Add binary low-battery flags only if the device didn't already report a numeric %
        for dev_id, item in binary_low_battery_candidates:
            if dev_id is None or dev_id not in battery_device_ids_with_pct:
                low_batteries.append(item)

        # Debounce offline devices by offline_minutes
        offline_devices: list[dict[str, Any]] = []
        if check_offline:
            # Remove recovered keys
            for stale_key in list(self._unavailable_since):
                if stale_key not in currently_unavailable_keys:
                    self._unavailable_since.pop(stale_key, None)

            threshold_delta = timedelta(minutes=max(0.0, offline_minutes))
            for group_key, info in offline_groups.items():
                first_seen = self._unavailable_since.setdefault(group_key, now)
                elapsed = now - first_seen
                if elapsed >= threshold_delta:
                    offline_devices.append(
                        {
                            "name": info["name"],
                            "device_id": info["device_id"],
                            "entity_count": len(info["entities"]),
                            "entities": info["entities"][:10],
                            "minutes": int(elapsed.total_seconds() // 60),
                        }
                    )
        else:
            self._unavailable_since.clear()

        # 5) Native Home Assistant Repairs (issue_registry)
        repairs: list[dict[str, Any]] = []
        if check_repairs:
            try:
                issue_reg = ir.async_get(self.hass)
                for issue in issue_reg.issues.values():
                    if getattr(issue, "ignored", False):
                        continue
                    if getattr(issue, "dismissed_version", None) is not None:
                        continue
                    if not getattr(issue, "active", True):
                        continue
                    full_key = f"{issue.domain}: {issue.issue_id}".lower()
                    if (
                        issue.issue_id.lower() in ignore_tokens_lower
                        or full_key in ignore_tokens_lower
                        or f"{issue.domain}.{issue.issue_id}".lower() in ignore_tokens_lower
                    ):
                        continue
                    repairs.append(
                        {
                            "domain": issue.domain,
                            "issue_id": issue.issue_id,
                            "severity": str(issue.severity),
                        }
                    )
            except Exception as err:  # pragma: no cover - defensive across HA versions
                _LOGGER.debug("Could not inspect issue_registry: %s", err)

        # Sort deterministically
        low_batteries.sort(key=lambda x: (x["level"] is None, x["level"] or 999, x["name"]))
        errors.sort(key=lambda x: x["name"])
        offline_devices.sort(key=lambda x: x["name"])
        pending_updates.sort(key=lambda x: x["name"])

        data = WatchdogData(
            low_batteries=low_batteries,
            errors=errors,
            offline_devices=offline_devices,
            pending_updates=pending_updates,
            repairs=repairs,
        )
        data.summary = self._build_summary(data)
        return data

    def _resolve_label_ids(self, label_name_or_id: str) -> set[str]:
        if not label_name_or_id:
            return set()
        result: set[str] = {label_name_or_id}
        try:
            label_reg = lr.async_get(self.hass)
            target_lower = label_name_or_id.lower()
            for label in label_reg.async_list_labels():
                if (
                    label.label_id.lower() == target_lower
                    or label.name.lower() == target_lower
                ):
                    result.add(label.label_id)
        except Exception:  # pragma: no cover - older HA compatibility
            pass
        return result

    @staticmethod
    def _detect_error(
        state: State,
        reg_entry: er.RegistryEntry | None,
        device_class: str,
        friendly_name: str,
    ) -> dict[str, Any] | None:
        domain = state.domain
        raw_state = state.state
        lower_state = raw_state.strip().lower()

        if domain == "binary_sensor":
            if device_class in PROBLEM_BINARY_DEVICE_CLASSES and raw_state == STATE_ON:
                return {
                    "entity_id": state.entity_id,
                    "name": friendly_name,
                    "reason": device_class,
                    "state": raw_state,
                }
            if device_class == "connectivity" and raw_state == STATE_OFF:
                return {
                    "entity_id": state.entity_id,
                    "name": friendly_name,
                    "reason": "offline",
                    "state": raw_state,
                }
            return None

        if domain == "sensor":
            is_diag = reg_entry is not None and str(reg_entry.entity_category) == "diagnostic"
            eid_lower = state.entity_id.lower()
            looks_like_error = (
                eid_lower.endswith("_error")
                or eid_lower.endswith("_error_code")
                or eid_lower.endswith("_fault")
                or (is_diag and ("error" in eid_lower or "fault" in eid_lower))
            )
            if looks_like_error and lower_state not in BENIGN_ERROR_VALUES:
                return {
                    "entity_id": state.entity_id,
                    "name": friendly_name,
                    "reason": "diagnostic_error",
                    "state": raw_state,
                }

        return None

    @staticmethod
    def _build_summary(data: WatchdogData) -> str:
        lines: list[str] = []

        if data.errors:
            shown = [f"{e['name']} ({e['state']})" for e in data.errors[:4]]
            extra = f" +{len(data.errors) - 4}" if len(data.errors) > 4 else ""
            lines.append(f"🚨 Chyby ({len(data.errors)}): {', '.join(shown)}{extra}")

        if data.offline_devices:
            shown = [d["name"] for d in data.offline_devices[:4]]
            extra = f" +{len(data.offline_devices) - 4}" if len(data.offline_devices) > 4 else ""
            lines.append(f"📡 Offline ({len(data.offline_devices)}): {', '.join(shown)}{extra}")

        if data.low_batteries:
            shown = [
                f"{b['name']} ({b['level']} %)" if b["level"] is not None else b["name"]
                for b in data.low_batteries[:4]
            ]
            extra = f" +{len(data.low_batteries) - 4}" if len(data.low_batteries) > 4 else ""
            lines.append(f"🪫 Slabá baterie ({len(data.low_batteries)}): {', '.join(shown)}{extra}")

        if data.repairs:
            shown = [f"{r['domain']}: {r['issue_id']}" for r in data.repairs[:3]]
            extra = f" +{len(data.repairs) - 3}" if len(data.repairs) > 3 else ""
            lines.append(f"🔧 Opravy HA ({len(data.repairs)}): {', '.join(shown)}{extra}")

        if data.pending_updates:
            shown = [u["name"] for u in data.pending_updates[:4]]
            extra = f" +{len(data.pending_updates) - 4}" if len(data.pending_updates) > 4 else ""
            lines.append(f"🔄 Aktualizace ({len(data.pending_updates)}): {', '.join(shown)}{extra}")

        return "\n".join(lines) if lines else "Vše v pořádku"
