"""Public fixtures use synthetic state and no installed device IDs."""

import json
import re
from datetime import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from bleak import BleakError
from homeassistant.const import CONF_ADDRESS
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.jbl_horizon import client
from custom_components.jbl_horizon.protocol import QUERY, decode, encode

ADDR = "02:00:00:00:00:01"
FRAME = bytes.fromhex("aa87118101188201008302161e8402062d850103")
INFO = SimpleNamespace(
    name=client.MODEL,
    address=ADDR,
    connectable=True,
    service_data={client.SERVICE: b"sample"},
    device=object(),
)


def test_packet():
    assert decode(FRAME) == dict(
        brightness=24, bedtime=False, start=time(22, 30), end=time(6, 45), night=3
    )
    assert encode("night", 0) == bytes.fromhex("aa8803850100")
    assert encode("start", time(23, 30)) == bytes.fromhex("aa88048302171e")
    assert encode("bedtime", True) == bytes.fromhex("aa8803820101")
    assert encode("brightness", 1) == bytes.fromhex("aa8803810101")
    assert decode(FRAME[:2] + bytes([20]) + FRAME[3:] + b"\x94\x01\x01") == decode(
        FRAME
    )


@pytest.mark.parametrize(
    "data",
    [
        b"",
        FRAME[:-1],
        FRAME[:2] + bytes([20]) + FRAME[3:] + FRAME[3:6],
        FRAME[:5] + bytes([101]) + FRAME[6:],
        FRAME[:11] + bytes([28]) + FRAME[12:],
        b"\xaa\x87\x01\xff",
        b"\xaa\x87\x00",
        FRAME.replace(b"\x82\x01\x00", b"\x82\x01\x02"),
    ],
)
def test_bad_frame(data):
    with pytest.raises(ValueError):
        decode(data)


@pytest.mark.parametrize(
    "key,val",
    [
        ("brightness", 0),
        ("night", -1),
        ("brightness", 101),
        ("night", False),
        ("start", time(1, 2, 3)),
        ("bedtime", 1),
        ("alarm", 1),
    ],
)
def test_bad_setting(key, val):
    with pytest.raises(ValueError):
        encode(key, val)


LANGUAGES = ("en", "pl", "cs", "de", "es")


def test_translations():
    d = Path(client.__file__).parent
    en = json.loads((d / "strings.json").read_text())
    assert en == json.loads((d / "translations/en.json").read_text())

    def keys(x):
        return {k: keys(v) for k, v in x.items()} if isinstance(x, dict) else None

    def flat(x):
        return [i for v in x.values() for i in flat(v)] if isinstance(x, dict) else [x]

    assert {f.stem for f in (d / "translations").iterdir()} == set(LANGUAGES)
    for language in LANGUAGES:
        other = json.loads((d / f"translations/{language}.json").read_text())
        assert keys(en) == keys(other), language
        for source, text in zip(flat(en), flat(other), strict=True):
            assert text.strip(), language
            assert re.findall(r"{\w+}", source) == re.findall(r"{\w+}", text), text


class Fake:
    def __init__(self):
        self.state = bytearray(FRAME)
        self.writes = []
        self.fail = False
        self.closed = False

    async def start_notify(self, uuid, callback):
        assert uuid == client.RX
        self.cb = callback

    async def write_gatt_char(self, uuid, msg, response):
        assert uuid == client.TX and response
        if msg[1] == 117:
            self.cb(None, bytes.fromhex("aa760504037901c8" if msg[3] else "aa760100"))
            return
        if msg[1] == 138:
            self.cb(
                None,
                bytes.fromhex("aa8b17710101730100740164750101760208077701017a020102"),
            )
            return
        if msg == bytes.fromhex("aa7a00"):
            self.cb(None, bytes.fromhex("aa7b0971010072010c73011b"))
            return
        if msg[1] == 120:
            self.cb(
                None, bytes.fromhex("aa790100" if msg[3] == 0 else "aa790502037e0100")
            )
            return
        if msg == QUERY:
            self.cb(None, b"\xaa\x00")
            self.cb(None, self.state)
        else:
            self.writes.append(msg)
            if self.fail:
                raise BleakError("lost")
            self.state[5] = msg[-1]

    async def disconnect(self):
        self.closed = True


def test_option_labels():
    from custom_components.jbl_horizon.controls import controls

    root = Path(__file__).parents[1] / "custom_components/jbl_horizon"
    for name in ("strings.json", *(f"translations/{i}.json" for i in LANGUAGES)):
        labels = json.loads((root / name).read_text())["entity"]["select"]
        for key, control in controls("select").items():
            if key != "station":
                assert set(control.options) <= set(labels[key]["state"]), (name, key)


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setattr(client.bluetooth, "async_setup", AsyncMock(return_value=True))
    f = Fake()
    monkeypatch.setattr(
        client.bluetooth, "async_last_service_info", lambda *a, **kw: INFO
    )
    monkeypatch.setattr(client, "establish_connection", AsyncMock(return_value=f))
    return f


@pytest.mark.asyncio
async def test_exchange(fake):
    assert (await client.exchange(None, ADDR, ("brightness", 1)))["brightness"] == 1
    await client.exchange(None, ADDR, ("brightness", 1))
    assert fake.writes == [encode("brightness", 1)] and fake.closed


@pytest.mark.asyncio
async def test_lost(fake):
    fake.fail = True
    with pytest.raises(BleakError):
        await client.exchange(None, ADDR, ("brightness", 1))
    assert len(fake.writes) == 1 and fake.closed


async def test_lifecycle(hass, enable_custom_integrations, fake):
    entry = MockConfigEntry(
        domain=client.DOMAIN,
        unique_id=ADDR,
        data={CONF_ADDRESS: ADDR},
        title=client.MODEL,
    )
    entry.add_to_hass(hass)
    with patch("homeassistant.setup.async_process_deps_reqs", return_value=None):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        ids = {
            s.entity_id for s in hass.states.async_all() if "jbl_horizon" in s.entity_id
        }
        assert len(ids) == 38
        coordinator = entry.runtime_data
        lamp = next(i for i in ids if i.endswith("lamp_color_temperature"))
        state = hass.states.get(lamp)
        # The fake lamp reports level 27.
        assert state.state == "145"
        assert state.attributes["unit_of_measurement"] == "mired"
        assert (state.attributes["min"], state.attributes["max"]) == (119, 420)
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                "number", "set_value", {"entity_id": lamp, "value": 250}, blocking=True
            )
        assert fake.writes[-1].hex() == "aa8003730142"
        with pytest.raises(HomeAssistantError):
            await coordinator.change("night", 4)
        assert coordinator.data["night"] == 3
        fake.fail = True
        with pytest.raises(HomeAssistantError):
            await coordinator.change("brightness", 8)
        assert not coordinator.last_update_success
        fake.fail = False
        await coordinator.async_refresh()
        assert coordinator.last_update_success
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert ids == {
            s.entity_id for s in hass.states.async_all() if "jbl_horizon" in s.entity_id
        }
        current = entry.runtime_data
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        assert all(hass.states.get(i).state == "unavailable" for i in ids)
        assert not current._listeners and not coordinator._listeners
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
        assert all(hass.states.get(i) is None for i in ids)


async def test_flow(hass, enable_custom_integrations, fake, monkeypatch):
    from homeassistant import config_entries

    monkeypatch.setattr(
        client.bluetooth, "async_discovered_service_info", lambda *a, **kw: [INFO]
    )
    with patch("homeassistant.setup.async_process_deps_reqs", return_value=None):
        flow = hass.config_entries.flow
        result = await flow.async_init(
            client.DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] == "form"
        created = await flow.async_configure(result["flow_id"], {CONF_ADDRESS: ADDR})
        assert created["type"] == "create_entry"
        await hass.async_block_till_done()
        duplicate = await flow.async_init(
            client.DOMAIN,
            context={"source": config_entries.SOURCE_BLUETOOTH},
            data=INFO,
        )
        assert duplicate["reason"] == "already_configured"
        assert not fake.writes


async def test_discovery(hass, enable_custom_integrations, fake):
    with patch("homeassistant.setup.async_process_deps_reqs", return_value=None):
        flow = hass.config_entries.flow
        result = await flow.async_init(
            client.DOMAIN, context={"source": "bluetooth"}, data=INFO
        )
        assert result["step_id"] == "bluetooth_confirm"
        assert not fake.closed
        result = await flow.async_configure(result["flow_id"], {})
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
