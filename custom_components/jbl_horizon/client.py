"""Short BLE sessions routed through Home Assistant."""

import asyncio
from contextlib import suppress

from bleak import BleakClient, BleakError
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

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
    hass: HomeAssistant, address: str, change: tuple[str, Value] | None = None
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
                if data[:2] == b"\xaa\x87":
                    replies.put_nowait(bytes(data))

            await client.start_notify(RX, receive)

            async def query() -> Display:
                while not replies.empty():
                    replies.get_nowait()
                await client.write_gatt_char(TX, QUERY, response=True)
                return decode(await asyncio.wait_for(replies.get(), 6))

            before = await query()
            if change is None:
                return before
            key, value = change
            packet = encode(key, value)
            if before[key] == value:
                return before
            await client.write_gatt_char(TX, packet, response=True)
            await asyncio.sleep(0.45)
            return await query()
        finally:
            with suppress(BleakError, OSError, TimeoutError):
                async with asyncio.timeout(4):
                    await client.disconnect()
