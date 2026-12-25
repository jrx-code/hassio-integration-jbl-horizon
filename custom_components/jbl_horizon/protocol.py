"""JBL Horizon 3 display messages. No device or account identifiers."""

from datetime import time

QUERY = bytes.fromhex("aa8600")
TAGS = {"brightness": 0x81, "bedtime": 0x82, "start": 0x83, "end": 0x84, "night": 0x85}
type Value = int | bool | time | str | bytes
type Display = dict[str, Value]


def encode(key: str, value: Value) -> bytes:
    """Encode exactly one field, preserving the other schedule slots."""
    if (
        key in ("start", "end")
        and isinstance(value, time)
        and not (value.second or value.microsecond)
    ):
        raw = bytes([value.hour, value.minute])
    elif key == "bedtime" and type(value) is bool:
        raw = bytes([value])
    elif (
        key in ("brightness", "night")
        and type(value) is int
        and (0 if key == "night" else 1) <= value <= 100
    ):
        raw = bytes([value])
    else:
        raise ValueError("Invalid display setting")
    return bytes([0xAA, 0x88, len(raw) + 2, TAGS[key], len(raw)]) + raw


def decode(frame: bytes) -> Display:
    """Reject malformed, ambiguous and partial snapshots."""
    if len(frame) < 3 or frame[:2] != b"\xaa\x87" or frame[2] != len(frame) - 3:
        raise ValueError("Invalid display response")
    pos = 3
    fields = {}
    while pos < len(frame):
        if pos + 2 > len(frame):
            raise ValueError("Short header")
        tag, size = frame[pos : pos + 2]
        pos += 2
        if tag in fields or pos + size > len(frame):
            raise ValueError("Invalid field")
        fields[tag] = frame[pos : pos + size]
        pos += size
    result: Display = {}
    for key, tag in TAGS.items():
        raw = fields.get(tag, b"")
        if key in ("start", "end") and len(raw) == 2:
            result[key] = time(*raw)
        elif key == "bedtime" and raw in (b"\x00", b"\x01"):
            result[key] = bool(raw[0])
        elif key in ("brightness", "night") and len(raw) == 1 and raw[0] <= 100:
            result[key] = raw[0]
        else:
            raise ValueError("Invalid or missing setting")
    return result
