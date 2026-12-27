"""Small, independent groups of clock settings."""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Control:
    kind: str
    low: int = 0
    high: int = 100
    unit: str | None = None
    step: int = 1
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class Group:
    query: bytes
    decode: Callable
    encode: Callable
    controls: dict[str, Control]


def packet(opcode: int, payload: bytes) -> bytes:
    return bytes([170, opcode, len(payload)]) + payload


def field(tag: int, value: bytes | int) -> bytes:
    data = bytes([value]) if isinstance(value, int) else value
    return bytes([tag, len(data)]) + data


def unpack(data: bytes) -> dict[int, bytes]:
    result = {}
    while data:
        if len(data) < 2 or len(data) < data[1] + 2 or data[0] in result:
            raise ValueError("Invalid or repeated field")
        result[data[0]] = data[2 : 2 + data[1]]
        data = data[2 + data[1] :]
    return result


def one(fields, tag, limit=255):
    raw = fields.get(tag, b"")
    if len(raw) != 1 or raw[0] > limit:
        raise ValueError("Invalid byte field")
    return raw[0]


def percent(value):
    if type(value) is not int or not 0 <= value <= 100:
        raise ValueError("Expected whole percentage")
    return value


def flag(value):
    if type(value) is not bool:
        raise ValueError("Expected switch state")
    return int(value)


def _mireds():
    # Colors of the JBL One slider, from cool at 0 to warm at 100, matched to
    # black-body temperatures: #D3EBFF, #FFFFFF, #FFCFA5 and #FF9C39.
    stops = [1_000_000 / kelvin for kelvin in (8400, 6600, 4000, 2380)]
    result = []
    for level in range(101):
        index = min(level * 3 // 100, 2)
        share = level * 3 / 100 - index
        result.append(round(stops[index] * (1 - share) + stops[index + 1] * share))
    return tuple(result)


MIREDS = _mireds()


def level_from_mired(value):
    return min(range(101), key=lambda level: abs(MIREDS[level] - value))


def read_lamp(payload):
    f = unpack(payload)
    return {
        "lamp": bool(one(f, 113, 1)),
        "lamp_level": one(f, 114, 100),
        "lamp_temperature": one(f, 115, 100),
    }


def write_lamp(key, value, payload):
    tag = {"lamp": 113, "lamp_level": 114, "lamp_temperature": 115}[key]
    return packet(128, field(tag, flag(value) if tag == 113 else percent(value)))


GROUPS = [
    Group(
        packet(122, b""),
        read_lamp,
        write_lamp,
        {
            "lamp": Control("switch"),
            "lamp_level": Control("number", unit="%"),
            "lamp_temperature": Control(
                "number", low=MIREDS[0], high=MIREDS[-1], unit="mired"
            ),
        },
    )
]


def controls(kind):
    return {k: v for g in GROUPS for k, v in g.controls.items() if v.kind == kind}


from datetime import time

REPEAT = {1: "daily", 2: "once", 3: "weekdays", 4: "weekends", 193: "custom"}
TONES = {i: f"tone_{i}" for i in range(1, 6)}


def records(payload, category):
    if not payload or payload[0] != category:
        raise ValueError("Unexpected category")
    raw = payload[1:]
    result = []
    while raw:
        length = raw[0]
        if not length or len(raw) <= length:
            raise ValueError("Truncated record")
        result.append(unpack(raw[1 : length + 1]))
        raw = raw[length + 1 :]
    return result


def timestamp(raw):
    if len(raw) != 3:
        raise ValueError("Invalid clock time")
    return time(*raw)


def clock_bytes(value):
    if not isinstance(value, time) or value.microsecond:
        raise ValueError("Expected time")
    return bytes([value.hour, value.minute, value.second])


def alarms(payload):
    rows = records(payload, 0)
    if any(len(r.get(114, b"")) != 2 for r in rows) or len(
        {r[114] for r in rows}
    ) != len(rows):
        raise ValueError("Ambiguous alarm")
    return sorted(rows, key=lambda r: r[114])


def read_alarms(payload):
    data = {}
    for i, r in enumerate(alarms(payload)[:2], 1):
        p = f"alarm{i}_"
        data[p + "identity"] = r[114]
        data[p + "enabled"] = bool(one(r, 120, 1))
        data[p + "time"] = timestamp(r.get(118, b""))
        data[p + "volume"] = one(r, 121, 100)
        data[p + "repeat"] = REPEAT.get(one(r, 116), "custom")
        if 119 in r:
            data[p + "sunrise"] = bool(one(r, 119, 1))
        if 125 in r:
            data[p + "light"] = bool(one(r, 125, 1))
        if 124 in r:
            data[p + "light_time"] = timestamp(r[124])
        sound = r.get(122, b"")
        if len(sound) == 2:
            data[p + "sound"] = (
                TONES.get(sound[1], "other") if sound[0] == 2 else "radio"
            )
    return data


def lookup(options, value):
    for code, label in options.items():
        if label == value:
            return code
    raise ValueError("Unsupported choice")


def write_alarm(key, value, payload):
    name, what = key.split("_", 1)
    rows = alarms(payload)
    index = int(name[-1]) - 1
    if index < 0 or index >= len(rows):
        raise ValueError("Missing alarm")
    r = rows[index]
    read_alarms(payload)
    if what == "sunrise":
        r[119] = bytes([flag(value)])
    elif what == "light":
        r[125] = bytes([flag(value)])
    elif what == "light_time":
        r[124] = clock_bytes(value)
    elif what == "enabled":
        r[120] = bytes([flag(value)])
    elif what == "volume":
        if not percent(value) or value % 3:
            raise ValueError("Choose an alarm level in increments of three")
        r[121] = bytes([value])
    elif what == "time":
        r[118] = clock_bytes(value)
    elif what == "repeat":
        code = lookup(REPEAT, value)
        if code == 193 and not r.get(117):
            raise ValueError("Choose custom days in JBL One")
        r[116] = bytes([code])
        if code != 193:
            r.pop(117, None)
    elif what == "sound":
        r[122] = bytes([2, lookup(TONES, value)])
    else:
        raise ValueError("Unknown alarm property")
    ordered = [114, 118, 125, 124, 116, 117, 122, 119, 121, 120]
    if set(r) - set(ordered) - {115}:
        raise ValueError("Unrecognized alarm settings")
    return packet(
        137, field(113, 194) + b"".join(field(k, r[k]) for k in ordered if k in r)
    )


def read_snooze(payload):
    rows = records(payload, 2)
    if len(rows) != 1:
        raise ValueError("Invalid snooze response")
    return {"snooze": bool(one(rows[0], 126, 1))}


def write_snooze(key, value, payload):
    return packet(137, field(113, 198) + field(126, flag(value)))


ALARM_CONTROLS = {
    f"alarm{i}_{key}": spec
    for i in (1, 2)
    for key, spec in {
        "sunrise": Control("switch"),
        "light": Control("switch"),
        "light_time": Control("time"),
        "enabled": Control("switch"),
        "time": Control("time"),
        "volume": Control("number", low=3, high=99, unit="%", step=3),
        "repeat": Control("select", options=tuple(REPEAT.values())[:-1]),
        "sound": Control("select", options=tuple(TONES.values())),
    }.items()
}
GROUPS.extend(
    [
        Group(packet(120, b"\x00"), read_alarms, write_alarm, ALARM_CONTROLS),
        Group(
            packet(120, b"\x02"),
            read_snooze,
            write_snooze,
            {"snooze": Control("switch")},
        ),
    ]
)

SOUNDS = {1: "forest", 2: "ocean", 3: "rain", 4: "wind_chime", 5: "camp_fire"}
EFFECTS = {1: "steady", 2: "breathing"}
SLEEP_TAGS = (113, 115, 116, 117, 118, 119, 122)


def read_sleep(payload):
    f = unpack(payload)
    if (
        len(f.get(118, b"")) != 2
        or len(f.get(122, b"")) != 2
        or one(f, 117) not in EFFECTS
    ):
        raise ValueError("Invalid sleep data")
    source, index = f[122]
    return {
        "sleep_enabled": bool(one(f, 113, 1)),
        "sleep_level": one(f, 115, 100),
        "sleep_temperature": one(f, 116, 100),
        "sleep_mode": EFFECTS[one(f, 117)],
        "sleep_minutes": int.from_bytes(f[118], "little") // 60,
        "sleep_light": bool(one(f, 119, 1)),
        "sleep_sound": SOUNDS.get(index, "other") if source == 1 else "radio",
    }


def write_sleep(key, value, payload):
    read_sleep(payload)
    f = unpack(payload)
    if key == "sleep_enabled":
        return packet(140, field(113, flag(value)))
    if set(f) != set(SLEEP_TAGS):
        raise ValueError("Unknown sleep settings")
    if key == "sleep_minutes":
        if type(value) is not int or not 1 <= value <= 120:
            raise ValueError("Invalid timer")
        f[118] = (60 * value).to_bytes(2, "little")
    elif key == "sleep_sound":
        f[122] = bytes([1, lookup(SOUNDS, value)])
    elif key == "sleep_mode":
        f[117] = bytes([lookup(EFFECTS, value)])
    elif key == "sleep_light":
        f[119] = bytes([flag(value)])
    elif key in ("sleep_level", "sleep_temperature"):
        f[115 if key == "sleep_level" else 116] = bytes([percent(value)])
    else:
        raise ValueError("Unknown sleep setting")
    return packet(140, field(114, 48) + b"".join(field(k, f[k]) for k in SLEEP_TAGS))


GROUPS.append(
    Group(
        packet(138, b""),
        read_sleep,
        write_sleep,
        {
            "sleep_enabled": Control("switch"),
            "sleep_light": Control("switch"),
            "sleep_level": Control("number", unit="%"),
            "sleep_temperature": Control(
                "number", low=MIREDS[0], high=MIREDS[-1], unit="mired"
            ),
            "sleep_mode": Control("select", options=tuple(EFFECTS.values())),
            "sleep_sound": Control("select", options=tuple(SOUNDS.values())),
            "sleep_minutes": Control("number", low=1, high=120, unit="min"),
        },
    )
)


def radio_state(payload):
    rows = records(payload, 4)
    if len(rows) != 1 or one(rows[0], 121) not in (199, 200):
        raise ValueError("Missing radio state")
    data = {"radio": one(rows[0], 121) == 199}
    row = rows[0]
    if 114 in row:
        band = one(row, 114)
        tag = {5: 115, 6: 120}.get(band)
        if tag and len(row.get(tag, b"")) == 4:
            data["radio_identity"] = field(114, band) + field(tag, row[tag])
    return data


def play_radio(key, value, payload):
    return packet(119, field(113, 199 if flag(value) else 200))


def stations(payload):
    result = {}
    for row in records(payload, 0):
        slot = one(row, 118, 100)
        band = one(row, 114)
        tag = {5: 115, 6: 120}.get(band)
        if not slot or not tag or len(row.get(tag, b"")) != 4 or one(row, 117, 1) != 1:
            raise ValueError("Invalid preset")
        if slot in result:
            raise ValueError("Ambiguous preset number")
        result[slot] = (row, field(114, band) + field(tag, row[tag]))
    return result


def read_presets(payload, current=None):
    saved = stations(payload)
    if not saved:
        return {"station_choices": ()}
    # The active flag in the preset list can outlive a tuning change.
    if current is None:
        raise ValueError("Missing tuner identity")
    active = [slot for slot, (_, identity) in saved.items() if identity == current]
    if len(active) > 1:
        raise ValueError("Ambiguous station")
    return {
        "station_choices": tuple(f"preset_{slot}" for slot in sorted(saved)),
        "station": f"preset_{active[0]}" if active else "unselected",
    }


def tune(key, value, payload):
    for slot, (_, data) in stations(payload).items():
        if value == f"preset_{slot}":
            return packet(119, field(113, 195) + data)
    raise ValueError("Preset no longer saved")


GROUPS.extend(
    [
        Group(
            packet(117, b"\x04"), radio_state, play_radio, {"radio": Control("switch")}
        ),
        Group(packet(117, b"\x00"), read_presets, tune, {"station": Control("select")}),
    ]
)

LANGUAGES = dict(
    enumerate(
        "en fr es pt de it nl nb fi ru sv pl sk da ar ja ko zh_tw zh id pt_br es_mx he".split(),
        1,
    )
)
CLOCK = {
    "theme": (134, {i: f"theme_{i}" for i in range(1, 9)}),
    "hour_format": (137, {1: "12h", 2: "24h"}),
    "date_format": (138, {1: "yyyy-mm-dd", 2: "dd-mm-yyyy"}),
    "language": (139, LANGUAGES),
}


def read_clock(payload):
    f = unpack(payload)
    data = {}
    for key, (tag, choices) in CLOCK.items():
        if tag in f and (value := one(f, tag)) in choices:
            data[key] = choices[value]
    supported = f.get(140, b"")
    data["language_choices"] = tuple(
        LANGUAGES[i] for i in dict.fromkeys(supported) if i in LANGUAGES
    )
    if not data["language_choices"]:
        data.pop("language", None)
    return data


def write_clock(key, value, payload):
    current = read_clock(payload)
    if (
        key == "date_format"
        or key not in current
        or (key == "language" and value not in current["language_choices"])
    ):
        raise ValueError("Unsupported clock choice")
    tag, choices = CLOCK[key]
    return packet(136, field(tag, lookup(choices, value)))


GROUPS.append(
    Group(
        packet(134, b""),
        read_clock,
        write_clock,
        {
            k: Control("sensor")
            if k == "date_format"
            else Control("select", options=tuple(values.values()))
            for k, (_, values) in CLOCK.items()
        },
    )
)
