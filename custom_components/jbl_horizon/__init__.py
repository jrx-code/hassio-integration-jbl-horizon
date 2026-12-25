"""JBL Horizon 3 display controls."""

import asyncio
import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)

from .client import DOMAIN, ERRORS, MODEL, exchange
from .protocol import Display, Value

PLATFORMS = (
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.TIME,
    Platform.SELECT,
    Platform.SENSOR,
)


class HorizonCoordinator(DataUpdateCoordinator[Display]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=5),
            always_update=False,
        )
        self.address = entry.data[CONF_ADDRESS]
        self.lock = asyncio.Lock()

    async def _async_update_data(self) -> Display:
        async with self.lock:
            try:
                return await exchange(self.hass, self.address, full=True)
            except ERRORS as err:
                raise UpdateFailed("Cannot read the display over Bluetooth") from err

    async def change(self, key: str, value: Value) -> None:
        async with self.lock:
            try:
                actual = await exchange(
                    self.hass, self.address, (key, value), previous=self.data
                )
            except ERRORS as err:
                self.async_set_update_error(UpdateFailed("Display readback failed"))
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="unconfirmed"
                ) from err
            self.async_set_updated_data({**self.data, **actual})
            if actual.get(key) != value:
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="mismatch"
                )


type HorizonEntry = ConfigEntry[HorizonCoordinator]


class HorizonEntity(CoordinatorEntity[HorizonCoordinator]):
    _attr_has_entity_name = True

    @property
    def available(self):
        return super().available and self.key in self.coordinator.data

    def __init__(self, coordinator: HorizonCoordinator, key: str):
        super().__init__(coordinator)
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.address}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=MODEL,
            manufacturer="JBL",
            model="Horizon 3",
        )


async def async_setup_entry(hass: HomeAssistant, entry: HorizonEntry) -> bool:
    entry.runtime_data = coordinator = HorizonCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HorizonEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
