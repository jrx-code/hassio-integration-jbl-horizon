"""Small, independent groups of clock settings."""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Control:
    kind: str
    low: int = 0
    high: int = 100
    unit: str | None = None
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
