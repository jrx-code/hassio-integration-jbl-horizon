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
            "lamp_temperature": Control("number", unit="%"),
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
