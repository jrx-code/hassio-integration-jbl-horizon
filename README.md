<img src="custom_components/jbl_horizon/brand/icon.png" width="92" alt="Black JBL Horizon 3 clock radio">

# JBL Horizon 3 for Home Assistant

Control the clock over local Bluetooth Low Energy. Set a dim level at night and restore daytime brightness in the morning. The clock keeps its own schedule even when Home Assistant is down. No account, phone relay or cloud service is required.

[Polski](README.pl.md) · [Releases](https://github.com/jrx-code/hassio-integration-jbl-horizon/releases) · [Report an issue](https://github.com/jrx-code/hassio-integration-jbl-horizon/issues)

## Installation

1. Use Home Assistant 2026.3 or later with Bluetooth enabled and an adapter or **active** Bluetooth proxy within range. A passive scanner cannot make GATT connections.
2. In HACS or Marketplace, open Custom repositories. Add `https://github.com/jrx-code/hassio-integration-jbl-horizon` as an **Integration**. Download JBL Horizon 3 and restart Home Assistant. For manual installation copy only `custom_components/jbl_horizon` into your configuration's `custom_components` directory and restart.
3. In **Settings → Devices & services**, confirm the discovered clock or add **JBL Horizon 3** and select its Bluetooth address. Setup reads the display without changing it.

## Controls

| Entity | Effect |
| --- | --- |
| Display brightness | Manual level, 1–100% |
| Bedtime brightness | Night level, 0–100%. Zero may blank the display. |
| Bedtime schedule | Enable or disable the clock's built-in schedule globally |
| Bedtime 1 start / end | First interval, local clock time, one-minute resolution |

Select active slots and configure other intervals in JBL One. The switch controls the whole schedule. Times can cross midnight. Pairing and music playback are handled separately.

### Feature coverage

| Feature | Home Assistant integration | JBL One |
| --- | --- | --- |
| Display | Manual and bedtime brightness, schedule switch, first interval, clock theme, 12/24-hour format, date format (read-only) and language | Also select active periods and time sync |
| Ambient light | Power, brightness and color temperature | Power, brightness and color temperature |
| Alarms | Two existing alarms, sunrise, wake light and snooze | Time, repeat days, sound, volume, snooze and gradual sunrise light |
| Sleep | Timer, sound and lighting | Timer, ambient sound and lighting |
| Radio | Power and saved stations | Stations, scanning and presets |

The list describes JBL One 2.9.4 for Android and the Horizon 3. Options depend on firmware and regional model. Audio playback from Home Assistant requires a separate media player.

### When the scheduled minimum is too bright

The clock reports two distinct values. Equal numbers may produce different perceived brightness. For a predictable manual setting, turn off the built-in bedtime schedule and set **Display brightness** with two Home Assistant time triggers. Here is an example for the automation editor. Replace the entity ID and choose your own daytime level. Home Assistant must be running at the trigger times.

```yaml
alias: Clock display levels
triggers:
  - trigger: time
    at: "21:00:00"
    id: evening
  - trigger: time
    at: "08:00:00"
    id: morning
actions:
  - action: number.set_value
    target:
      entity_id: number.jbl_horizon_3_display_brightness
    data:
      value: "{{ 1 if trigger.id == 'evening' else 35 }}"
```

## Verification and troubleshooting

The integration reads every five minutes and after a change. It serializes requests, skips identical writes and checks the reported value. A Bluetooth timeout can occur after a command reaches the clock. Refresh the entity before trying again. Move the adapter closer or close JBL One if connections fail. A reported percentage cannot measure physical luminance.

This integration targets the JBL Horizon 3 advertising its original name and service. Direct BLE reads were verified with firmware 26.42.5. Home Assistant control paths were exercised with a simulated device. Physical writes and simultaneous music playback have not been verified. Other Horizon models are untested.

Removing the integration stops polling and leaves saved settings on the clock. When reporting problems, include the HA and firmware versions and remove addresses, identifiers and private log content.

## Languages

The integration is available in English, Polish, Czech, German and Spanish. Home Assistant picks the one set in your profile.

## Development

Use Python 3.14 in a virtual environment. Run `pip install -r requirements-test.txt` and `python -m pytest -q`. Tests use synthetic Bluetooth data. CI runs pytest, Hassfest and HACS validation.

Independent community integration. JBL is a trademark of its respective owner. MIT license.

The icon is a new AI-generated product illustration based on the [JBL Horizon 3 product reference](https://jp.jbl.com/HORIZON-3-FM.html).

### Ambient light power, brightness and color temperature

Switch ambient light on or off and adjust brightness and color temperature independently. Brightness is a percentage. Color temperature is in mired, from 119 (cool, about 8400 K) to 420 (warm, about 2380 K). The clock stores a 0 to 100 level, so Home Assistant shows the nearest step. The scale is matched to the slider colors in JBL One, not measured with an instrument.

Changing either lamp slider also turns the lamp on. The switch reflects the actual power state after readback. Switch it off again to keep the new level for later.

### Alarm times, repeat days, volume and snooze

Edit two existing alarms ordered by device ID. Set time, power, volume, one of five tones and daily, once, weekday or weekend repetition. The snooze switch applies to both. Create alarms, select radio sounds or define custom weekdays in JBL One. Changing a custom repeat pattern replaces it.
The tested clock rounded volume 17 down to 15. Use three-point increments. The returned value is authoritative.

### Sunrise simulation for alarms

Control sunrise simulation, wake light and the local start time for each alarm separately. Check the light start after changing the alarm time.

### Sleep timer, nature sounds and sleep light

Configure the sleep timer, five nature sounds and sleep light settings. Switching the mode can affect playback. Use JBL One to assign a radio station.

### Radio and saved stations

Start or stop the built-in tuner. Select FM or DAB presets by slot. The selector requires a saved station. Manage presets and scanning in JBL One. Tuning may switch the current audio source.

### Clock theme, language and date format

JBL One shows the themes as pictures without names, so the labels here describe their look:

| Value | Label |
| --- | --- |
| `theme_1` | No screen saver |
| `theme_2` | Dotted digits |
| `theme_3` | Large digits |
| `theme_4` | Hands with 12, 3, 6, 9 |
| `theme_5` | Hands only |
| `theme_6` | Hands with hour marks |
| `theme_7` | Hands with Roman numerals |
| `theme_8` | Hands in a ring |

Change the clock theme, time format and language. Date format is read-only because the tested clock ignored changes. The language list follows the clock firmware. The language of Home Assistant is independent.
