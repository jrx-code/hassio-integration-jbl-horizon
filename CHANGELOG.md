# Changelog

## 0.8.0

- **Breaking:** Lamp color temperature and Sleep color temperature now use mired, from 119 (cool) to 420 (warm), instead of 0 to 100%. Update automations that set or compare these two numbers. The clock itself only knows a 0 to 100 level. The scale is matched to the slider colors in JBL One, not measured with an instrument.
- Describe the eight clock themes by their look, for example Large digits or Hands with Roman numerals. JBL One shows them only as pictures without names. Clock language and time format have readable labels too. Stored option values are unchanged.
- Add Czech, German and Spanish translations.

## 0.7.1

- Show the five alarm sounds under their JBL One names: Daybreak, Sunbeam, Soft Chimes, Forest and Buzzer. Alarm repetition, sleep sounds and sleep light effects now have readable labels too. Stored option values are unchanged, so existing automations keep working.

## 0.7.0

- Change the clock theme, time format and language. Date format is read-only because the tested clock ignored changes. The language list follows the clock firmware. The language of Home Assistant is independent.

## 0.6.0

- Start or stop the built-in tuner. Select FM or DAB presets by slot. The selector requires a saved station. Manage presets and scanning in JBL One. Tuning may switch the current audio source.

## 0.5.0

- Configure the sleep timer, five nature sounds and sleep light settings. Switching the mode can affect playback. Use JBL One to assign a radio station.

## 0.4.0

- Control sunrise simulation, wake light and the local start time for each alarm separately. Check the light start after changing the alarm time.

## 0.3.0

- Edit two existing alarms ordered by device ID. Set time, power, volume, one of five tones and daily, once, weekday or weekend repetition. The snooze switch applies to both. Create alarms, select radio sounds or define custom weekdays in JBL One. Changing a custom repeat pattern replaces it.

## 0.2.0

- Switch ambient light on or off and adjust brightness and color temperature independently on the clock's native 0–100 scale.

## 0.1.1

- Replace the generic clock with a transparent photographic rendering of the black Horizon 3 at 256 and 512 pixels.
- Document the boundary between the integration and JBL One in Polish and English.
- Keep the same Bluetooth protocol, setup flow, entity IDs and stored settings.

## 0.1.0

- Discover JBL Horizon 3 over connectable Bluetooth and confirm setup in the UI.
- Read and set manual and bedtime brightness, the schedule switch and first interval.
- Verify changes by reading display settings back from the clock.
- Include English and Polish translations, local brand icons and a manual brightness automation example.
