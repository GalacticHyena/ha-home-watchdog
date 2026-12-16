"""Constants for the Home Watchdog integration."""

from __future__ import annotations

DOMAIN = "home_watchdog"
PLATFORMS: list[str] = ["sensor", "binary_sensor"]

# Config / Options keys
CONF_BATTERY_THRESHOLD = "battery_threshold"
CONF_OFFLINE_MINUTES = "offline_minutes"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_CHECK_BATTERIES = "check_batteries"
CONF_CHECK_ERRORS = "check_errors"
CONF_CHECK_OFFLINE = "check_offline"
CONF_CHECK_UPDATES = "check_updates"
CONF_CHECK_REPAIRS = "check_repairs"
CONF_IGNORE_MOBILE_APP = "ignore_mobile_app"
CONF_IGNORE_LABEL = "ignore_label"
CONF_IGNORED_DEVICES = "ignored_devices"
CONF_IGNORED_ENTITIES = "ignored_entities"
CONF_QUICK_IGNORE = "quick_ignore"

# Defaults
DEFAULT_BATTERY_THRESHOLD = 20
DEFAULT_OFFLINE_MINUTES = 10
DEFAULT_SCAN_INTERVAL = 60  # seconds
DEFAULT_CHECK_BATTERIES = True
DEFAULT_CHECK_ERRORS = True
DEFAULT_CHECK_OFFLINE = False
DEFAULT_CHECK_UPDATES = True
DEFAULT_CHECK_REPAIRS = True
DEFAULT_IGNORE_MOBILE_APP = True
DEFAULT_IGNORE_LABEL = "watchdog_ignore"

# Binary sensor device_classes treated as active errors/problems when state == "on"
PROBLEM_BINARY_DEVICE_CLASSES: frozenset[str] = frozenset(
    {
        "problem",
        "safety",
        "smoke",
        "gas",
        "moisture",
        "carbon_monoxide",
        "tamper",
    }
)

# Values considered healthy/benign for diagnostic error/fault sensors
BENIGN_ERROR_VALUES: frozenset[str] = frozenset(
    {
        "",
        "0",
        "0.0",
        "none",
        "no error",
        "no_error",
        "ok",
        "off",
        "false",
        "normal",
        "idle",
        "unknown",
        "unavailable",
    }
)

# Domains ignored when scanning for generic offline/unavailable devices
OFFLINE_IGNORED_DOMAINS: frozenset[str] = frozenset(
    {
        "scene",
        "script",
        "automation",
        "button",
        "input_button",
        "event",
        "update",
        "tts",
        "stt",
        "conversation",
        "person",
        "zone",
        "sun",
        "weather",
        "calendar",
        "notify",
        "persistent_notification",
    }
)
