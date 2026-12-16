"""Config flow and options flow for Home Watchdog."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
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
    CONF_QUICK_IGNORE,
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
)


def _build_schema(
    defaults: dict[str, Any],
    quick_ignore_options: list[selector.SelectOptionDict] | None = None,
) -> vol.Schema:
    """Build the Voluptuous schema for setup and options flows."""
    fields: dict[Any, Any] = {}

    if quick_ignore_options:
        fields[vol.Optional(CONF_QUICK_IGNORE, default=[])] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=quick_ignore_options,
                multiple=True,
                mode=selector.SelectSelectorMode.LIST,
            )
        )

    fields.update(
        {
            vol.Required(
                CONF_BATTERY_THRESHOLD,
                default=defaults.get(CONF_BATTERY_THRESHOLD, DEFAULT_BATTERY_THRESHOLD),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=80,
                    step=1,
                    unit_of_measurement="%",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_OFFLINE_MINUTES,
                default=defaults.get(CONF_OFFLINE_MINUTES, DEFAULT_OFFLINE_MINUTES),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0,
                    max=1440,
                    step=1,
                    unit_of_measurement="min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=defaults.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=15,
                    max=3600,
                    step=5,
                    unit_of_measurement="s",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_CHECK_BATTERIES,
                default=defaults.get(CONF_CHECK_BATTERIES, DEFAULT_CHECK_BATTERIES),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_CHECK_ERRORS,
                default=defaults.get(CONF_CHECK_ERRORS, DEFAULT_CHECK_ERRORS),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_CHECK_OFFLINE,
                default=defaults.get(CONF_CHECK_OFFLINE, DEFAULT_CHECK_OFFLINE),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_CHECK_UPDATES,
                default=defaults.get(CONF_CHECK_UPDATES, DEFAULT_CHECK_UPDATES),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_CHECK_REPAIRS,
                default=defaults.get(CONF_CHECK_REPAIRS, DEFAULT_CHECK_REPAIRS),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_IGNORE_MOBILE_APP,
                default=defaults.get(CONF_IGNORE_MOBILE_APP, DEFAULT_IGNORE_MOBILE_APP),
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_IGNORED_DEVICES,
                description={
                    "suggested_value": defaults.get(CONF_IGNORED_DEVICES, [])
                },
            ): selector.DeviceSelector(
                selector.DeviceSelectorConfig(multiple=True)
            ),
            vol.Optional(
                CONF_IGNORED_ENTITIES,
                description={
                    "suggested_value": defaults.get(CONF_IGNORED_ENTITIES, [])
                },
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(multiple=True)
            ),
            vol.Optional(
                CONF_IGNORE_LABEL,
                description={
                    "suggested_value": defaults.get(
                        CONF_IGNORE_LABEL, DEFAULT_IGNORE_LABEL
                    )
                },
            ): selector.TextSelector(),
        }
    )

    return vol.Schema(fields)


class HomeWatchdogConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Home Watchdog."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(title="Home Watchdog", data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema({}),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> HomeWatchdogOptionsFlow:
        """Get the options flow for this handler."""
        return HomeWatchdogOptionsFlow(config_entry)


class HomeWatchdogOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Home Watchdog."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    def _build_quick_ignore_options(self) -> list[selector.SelectOptionDict]:
        """Build a live checklist of all currently flagged issues for 1-click ignoring."""
        coordinator = self.hass.data.get(DOMAIN, {}).get(self._config_entry.entry_id)
        if coordinator is None or coordinator.data is None:
            return []

        data = coordinator.data
        options: list[selector.SelectOptionDict] = []
        seen: set[str] = set()

        def _add(val: str, label: str) -> None:
            if val not in seen:
                seen.add(val)
                options.append(selector.SelectOptionDict(value=val, label=label))

        for item in data.errors:
            _add(f"ent:{item['entity_id']}", f"🚨 {item['name']} ({item['state']})")

        for item in data.offline_devices:
            dev_id = item.get("device_id")
            if dev_id:
                _add(f"dev:{dev_id}", f"📡 Offline: {item['name']} ({item['entity_count']} entit)")
            elif item.get("entities"):
                _add(f"ent:{item['entities'][0]}", f"📡 Offline: {item['name']}")

        for item in data.low_batteries:
            lvl = f" ({item['level']} %)" if item.get("level") is not None else ""
            _add(f"ent:{item['entity_id']}", f"🪫 {item['name']}{lvl}")

        for item in data.pending_updates:
            _add(f"ent:{item['entity_id']}", f"🔄 Update: {item['name']}")

        for item in data.repairs:
            key = f"{item['domain']}: {item['issue_id']}"
            _add(f"rep:{key}", f"🔧 Repair: {key}")

        return options

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            data = dict(user_input)
            quick_selected: list[str] = list(data.pop(CONF_QUICK_IGNORE, []) or [])

            ignored_devices = list(data.get(CONF_IGNORED_DEVICES, []) or [])
            ignored_entities = list(data.get(CONF_IGNORED_ENTITIES, []) or [])
            ignore_label_str = str(data.get(CONF_IGNORE_LABEL, "") or "").strip()
            ignore_tokens = [t.strip() for t in ignore_label_str.split(",") if t.strip()]

            for token in quick_selected:
                if token.startswith("dev:"):
                    dev_id = token[4:]
                    if dev_id not in ignored_devices:
                        ignored_devices.append(dev_id)
                elif token.startswith("ent:"):
                    ent_id = token[4:]
                    if ent_id not in ignored_entities:
                        ignored_entities.append(ent_id)
                elif token.startswith("rep:"):
                    rep_key = token[4:]
                    if rep_key not in ignore_tokens:
                        ignore_tokens.append(rep_key)

            data[CONF_IGNORED_DEVICES] = ignored_devices
            data[CONF_IGNORED_ENTITIES] = ignored_entities
            data[CONF_IGNORE_LABEL] = ", ".join(ignore_tokens)

            return self.async_create_entry(title="", data=data)

        merged = {**self._config_entry.data, **self._config_entry.options}
        quick_options = self._build_quick_ignore_options()
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(merged, quick_ignore_options=quick_options),
        )
