import pytest

from custom_components.jbl_horizon.controls import read_lamp, write_lamp


def test_lamp():
    data = bytes.fromhex("71010072012873013c")
    assert read_lamp(data) == dict(lamp=False, lamp_level=40, lamp_temperature=60)
    assert write_lamp("lamp", True, data).hex() == "aa8003710101"
    assert write_lamp("lamp_level", 9, data).hex() == "aa8003720109"
    assert write_lamp("lamp_temperature", 100, data).hex() == "aa8003730164"
    with pytest.raises(ValueError):
        read_lamp(data[:-1])
    with pytest.raises(ValueError):
        write_lamp("lamp_level", 101, data)


def test_alarms():
    from custom_components.jbl_horizon.controls import (
        read_alarms,
        read_snooze,
        write_alarm,
        write_snooze,
    )

    row = bytes.fromhex(
        "720201007301027401037603060a007701017801007901107a0202047c03053b007d0101"
    )
    payload = bytes([0, len(row)]) + row
    original = read_alarms(payload)
    assert original["alarm1_repeat"] == "weekdays"
    assert original["alarm1_volume"] == 16
    assert (
        write_alarm("alarm1_volume", 12, payload).hex()
        == "aa89247101c2720201007603060a007d01017c03053b007401037a02020477010179010c780100"
    )
    assert read_snooze(bytes.fromhex("02037e0100")) == dict(snooze=False)
    assert write_snooze("snooze", True, b"").hex() == "aa89067101c67e0101"
    with pytest.raises(ValueError):
        read_alarms(payload[:-1])
    with pytest.raises(ValueError):
        write_alarm("alarm2_volume", 10, payload)
    with pytest.raises(ValueError):
        read_alarms(payload + payload[1:])

    with pytest.raises(ValueError):
        write_alarm("alarm1_volume", 17, payload)


def test_sunrise():
    from datetime import time

    from custom_components.jbl_horizon.controls import read_alarms, write_alarm

    row = bytes.fromhex(
        "720201007301027401037603060a007701017801007901107a0202047c03053b007d0101"
    )
    payload = bytes([0, len(row)]) + row
    original = read_alarms(payload)
    assert original["alarm1_light_time"] == time(5, 59)
    for k, v in (("sunrise", False), ("light", False), ("light_time", time(5, 55))):
        data = write_alarm("alarm1_" + k, v, payload)[6:]
        assert read_alarms(bytes([0, len(data)]) + data) == {
            **original,
            "alarm1_" + k: v,
        }
    with pytest.raises(ValueError):
        write_alarm("alarm1_sunrise", 1, payload)


def test_sleep():
    from custom_components.jbl_horizon.controls import read_sleep, write_sleep

    p = bytes.fromhex("710101730100740164750101760208077701017a020102")
    current = read_sleep(p)
    assert current["sleep_minutes"] == 30 and current["sleep_sound"] == "ocean"
    assert write_sleep("sleep_enabled", False, p) == bytes.fromhex("aa8c03710100")
    for key, v in (
        ("sleep_level", 12),
        ("sleep_temperature", 98),
        ("sleep_minutes", 60),
        ("sleep_light", False),
        ("sleep_mode", "breathing"),
        ("sleep_sound", "rain"),
    ):
        frame = write_sleep(key, v, p)
        assert frame[:6] == bytes.fromhex("aa8c1a720130")
        assert read_sleep(frame[6:]) == {**current, key: v}
    for key, v in (
        ("sleep_level", -1),
        ("sleep_minutes", 121),
        ("sleep_mode", "unknown"),
        ("sleep_sound", "radio"),
    ):
        with pytest.raises(ValueError):
            write_sleep(key, v, p)
    with pytest.raises(ValueError):
        write_sleep("sleep_minutes", 15, p + b"\x80\x01\x00")


def test_radio():
    from custom_components.jbl_horizon.controls import (
        play_radio,
        radio_state,
        read_presets,
        tune,
    )

    fm = bytes.fromhex("7201057304a0860100750101760101770101")
    dab = bytes.fromhex("720106780401020304750101760102770100")
    p = b"\x00\x12" + fm + b"\x12" + dab
    assert read_presets(p, dab[:9])["station"] == "preset_2"
    assert read_presets(p, b"other")["station"] == "unselected"
    assert read_presets(p, fm[:9]) == {
        "station": "preset_1",
        "station_choices": ("preset_1", "preset_2"),
    }
    assert read_presets(b"\x00") == {"station_choices": ()}
    assert tune("station", "preset_1", p) == bytes.fromhex(
        "aa770c7101c37201057304a0860100"
    )
    assert tune("station", "preset_2", p) == bytes.fromhex(
        "aa770c7101c3720106780401020304"
    )
    with pytest.raises(ValueError):
        tune("station", "preset_3", p)
    with pytest.raises(ValueError):
        read_presets(p + p[1:])
    for value, code in [(True, 199), (False, 200)]:
        assert radio_state(bytes([4, 3, 121, 1, code])) == {"radio": value}
        assert play_radio("radio", value, b"") == bytes([170, 119, 3, 113, 1, code])


def test_clock():
    from custom_components.jbl_horizon.controls import read_clock, write_clock

    p = bytes.fromhex("8601018901028a01018b01018c030105ff")
    assert read_clock(p) == dict(
        theme="theme_1",
        hour_format="24h",
        date_format="yyyy-mm-dd",
        language="en",
        language_choices=("en", "de"),
    )
    assert "language" not in read_clock(p[:-5])
    for key, v, expected in [
        ("theme", "theme_8", "860108"),
        ("hour_format", "12h", "890101"),
        ("language", "de", "8b0105"),
    ]:
        assert write_clock(key, v, p) == bytes.fromhex("aa8803" + expected)
    for k, v in [
        ("language", "pl"),
        ("theme", "theme_9"),
        ("date_format", "dd-mm-yyyy"),
    ]:
        with pytest.raises(ValueError):
            write_clock(k, v, p)


def test_mired_scale():
    from custom_components.jbl_horizon.controls import MIREDS, level_from_mired

    assert (MIREDS[0], MIREDS[100]) == (119, 420)
    assert list(MIREDS) == sorted(MIREDS)
    # Neutral white and 4000 K sit one and two thirds along the slider.
    assert abs(MIREDS[33] - 152) <= 1 and abs(MIREDS[67] - 250) <= 2
    for level, mired in enumerate(MIREDS):
        assert MIREDS[level_from_mired(mired)] == mired
        assert abs(level_from_mired(mired) - level) <= 1
