"""First bedtime schedule interval, in local clock time."""

from datetime import time

from homeassistant.components.time import TimeEntity

from . import HorizonEntity, HorizonEntry


async def async_setup_entry(hass, entry: HorizonEntry, async_add_entities):
    async_add_entities(HorizonTime(entry.runtime_data, key) for key in ("start", "end"))


class HorizonTime(HorizonEntity, TimeEntity):
    @property
    def native_value(self):
        return self.coordinator.data[self.key]

    async def async_set_value(self, value: time):
        await self.coordinator.change(self.key, value)
