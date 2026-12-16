# Home Watchdog

Vlastní integrace pro **Home Assistant** (připravená pro HACS), která automaticky hlídá zdraví chytré domácnosti a spojuje všechny problémy do jediného přehledného senzoru — bez ručního psaní složitých Jinja2 šablon.

## Co hlídá
- **🪫 Slabé baterie** — senzory a binární senzory s `device_class: battery` pod nastavitelným prahem (výchozí `20 %`).
- **🚨 Chyby a bezpečnostní alarmy** — `problem`, `safety`, `smoke`, `gas`, `moisture`, `carbon_monoxide`, `tamper`, výpadky `connectivity` a diagnostické `*_error` / `*_fault` senzory.
- **📡 Offline zařízení** — seskupená podle `device_id` s nastavitelným zpožděním (`offline_minutes`, výchozí `10 min`), aby nehlásila krátké výpadky při restartu.
- **🔄 Čekající aktualizace** — všechny `update.*` ve stavu `on`.
- **🔧 Opravy HA (Repairs)** — aktivní neignorované záznamy přímo z `issue_registry`.

## Chytré filtrování
- Automaticky ignoruje telefony, tablety a hodinky (`mobile_app`).
- Podporuje **štítky HA** (výchozí `watchdog_ignore`), ruční výběr ignorovaných entit v UI i čárkou oddělený seznam štítků / `entity_id` / ID oprav.

## Instalace
1. **Přes HACS:** přidejte tento repozitář jako *Custom repository* (typ **Integration**) a nainstalujte **Home Watchdog**, nebo zkopírujte složku `custom_components/home_watchdog` do `/config/custom_components/`.
2. Restartujte Home Assistant.
3. Přejděte do **Nastavení → Zařízení a služby → `+ Přidat integraci` → Home Watchdog** (kompletně v češtině i angličtině).

## Vytvořené entity
- `binary_sensor.home_watchdog_alert` (`on` / `off`)
- `sensor.home_watchdog_summary` (krátký textový přehled přímo ve stavu entity)
- `sensor.home_watchdog_issues` (celkový počet problémů + atributy `summary`, `low_batteries`, `errors`, `offline_devices`, `pending_updates`, `repairs`)
- `sensor.home_watchdog_low_batteries`, `sensor.home_watchdog_errors`, `sensor.home_watchdog_offline_devices`, `sensor.home_watchdog_pending_updates`, `sensor.home_watchdog_ha_repairs`

## Ukázka Markdown karty v HA
```yaml
type: markdown
title: ⚠️ Home Watchdog
content: "{{ state_attr('sensor.home_watchdog_issues', 'summary') }}"
```
