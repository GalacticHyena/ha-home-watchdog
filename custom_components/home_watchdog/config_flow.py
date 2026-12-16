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
)


def _build_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build the shared Voluptuous schema for setup and options flows."""
    return vol.Schema(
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
                CONF_IGNORE_LABEL,
                description={
                    "suggested_value": defaults.get(
                        CONF_IGNORE_LABEL, DEFAULT_IGNORE_LABEL
                    )
                },
            ): selector.TextSelector(),
            vol.Optional(
                CONF_IGNORED_ENTITIES,
                description={
                    "suggested_value": defaults.get(CONF_IGNORED_ENTITIES, [])
                },
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(multiple=True)
            ),
        }
    )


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

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        merged = {**self._config_entry.data, **self._config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(merged),
        )
