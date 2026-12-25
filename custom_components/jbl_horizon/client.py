"""Short BLE sessions routed through Home Assistant."""

import asyncio
from contextlib import suppress

from bleak import BleakClient, BleakError
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from .controls import GROUPS
from .protocol import QUERY, Display, Value, decode, encode

DOMAIN = "jbl_horizon"
MODEL = "JBL Horizon 3"
SERVICE = "0000fddf-0000-1000-8000-00805f9b34fb"
RX = "65786365-6c70-6f69-6e74-2e636f6d0001"
TX = "65786365-6c70-6f69-6e74-2e636f6d0002"
ERRORS = (BleakError, OSError, ValueError, TimeoutError, EOFError)


def matches(info: bluetooth.BluetoothServiceInfoBleak) -> bool:
    return info.name == MODEL and SERVICE in info.service_data and info.connectable


async def exchange(
    hass: HomeAssistant,
    address: str,
    change: tuple[str, Value] | None = None,
    *,
    full: bool = False,
    previous: Display | None = None,
) -> Display:
    """Never replay writes on a missing acknowledgement."""
    info = bluetooth.async_last_service_info(hass, address, connectable=True)
    if not info or not matches(info):
        raise BleakError("No matching connectable advertisement")
    async with asyncio.timeout(35):
        client = await establish_connection(
            BleakClient, info.device, MODEL, max_attempts=2
        )
        try:
            replies: asyncio.Queue[bytes] = asyncio.Queue()

            def receive(_, data: bytearray) -> None:
                if len(data) >= 3 and data[0] == 170 and data[2] == len(data) - 3:
                    replies.put_nowait(bytes(data))

            await client.start_notify(RX, receive)

            async def query(request: bytes) -> bytes:
                while not replies.empty():
                    replies.get_nowait()
                await client.write_gatt_char(TX, request, response=True)
                async with asyncio.timeout(4):
                    while True:
                        frame = await replies.get()
                        if frame[1] == request[1] + 1 and (
                            len(request) == 3 or frame[3:4] == request[3:4]
                        ):
                            return frame

            async def decode_current(group, payload):
                if "station" not in group.controls:
                    return group.decode(payload)
                radio = next(g for g in GROUPS if "radio" in g.controls)
                data = radio.decode((await query(radio.query))[3:])
                data.update(group.decode(payload, data.get("radio_identity")))
                return data

            group = next(
                (group for group in GROUPS if change and change[0] in group.controls),
                None,
            )
            if group:
                key, value = change
                payload = (await query(group.query))[3:]
                before = await decode_current(group, payload)
                if key.startswith("alarm"):
                    identity = key.split("_")[0] + "_identity"
                    if not previous or previous.get(identity) != before.get(identity):
                        raise ValueError("Alarm changed, refresh before editing")
                command = group.encode(key, value, payload)
                if key not in before:
                    raise ValueError("Unavailable setting")
                if before[key] != value:
                    await client.write_gatt_char(TX, command, response=True)
                    await asyncio.sleep(0.45)
                    return await decode_current(group, (await query(group.query))[3:])
                return before
            display_frame = await query(QUERY)
            before = decode(display_frame)
            if change:
                key, value = change
                command = encode(key, value)
                if before[key] != value:
                    await client.write_gatt_char(TX, command, response=True)
                    await asyncio.sleep(0.45)
                    return decode(await query(QUERY))
            elif full:
                for group in GROUPS:
                    try:
                        payload = (
                            display_frame
                            if group.query == QUERY
                            else await query(group.query)
                        )[3:]
                        if "station" in group.controls:
                            before.update(
                                group.decode(payload, before.get("radio_identity"))
                            )
                        else:
                            before.update(group.decode(payload))
                    except (TimeoutError, ValueError):
                        continue
            return before
        finally:
            with suppress(BleakError, OSError, TimeoutError):
                async with asyncio.timeout(4):
                    await client.disconnect()
