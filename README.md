# Home Watchdog

A custom **Home Assistant** integration (HACS-ready) that automatically monitors your smart home health and aggregates actionable issues into a single summary sensor — no manual Jinja2 templates required.

## What It Monitors
- **🪫 Low Batteries** — `sensor` and `binary_sensor` entities with `device_class: battery` below a configurable threshold (default `20%`).
- **🚨 Errors & Safety Alarms** — `binary_sensor` problems (`problem`, `safety`, `smoke`, `gas`, `moisture`, `carbon_monoxide`, `tamper`), `connectivity` losses, and diagnostic `*_error` / `*_fault` sensors.
- **📡 Offline Devices** — grouped by `device_id` with a configurable debounce delay (`offline_minutes`, default `10 min`) to avoid false alerts during restarts.
- **🔄 Pending Updates** — all `update.*` entities in the `on` state.
- **🔧 Home Assistant Repairs** — active, non-dismissed issues directly from `issue_registry`.

## Smart Noise Filtering
- Automatically ignores phones, tablets, and watches (`mobile_app`).
- Supports **Home Assistant Labels** (default `watchdog_ignore`), a native entity picker for ignored entities, and a comma-separated ignore list (labels, `entity_id`s, or repair `issue_id`s).

## Installation
1. **Via HACS:** Add this repository as a *Custom repository* (category **Integration**) and install **Home Watchdog**, or copy `custom_components/home_watchdog` into `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → `+ Add integration` → Home Watchdog** (UI setup in English & Czech).

## Entities Created
- `binary_sensor.home_watchdog_alert` (`on` / `off`)
- `sensor.home_watchdog_summary` (compact readable text summary in state)
- `sensor.home_watchdog_issues` (total issue count + `summary`, `low_batteries`, `errors`, `offline_devices`, `pending_updates`, `repairs` attributes)
- `sensor.home_watchdog_low_batteries`, `sensor.home_watchdog_errors`, `sensor.home_watchdog_offline_devices`, `sensor.home_watchdog_pending_updates`, `sensor.home_watchdog_ha_repairs`

## Example Markdown Card
```yaml
type: markdown
title: ⚠️ Home Watchdog
content: "{{ state_attr('sensor.home_watchdog_issues', 'summary') }}"
```
