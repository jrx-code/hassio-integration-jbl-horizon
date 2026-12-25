"""Global bedtime schedule."""

from homeassistant.components.switch import SwitchEntity

from . import HorizonEntity, HorizonEntry


async def async_setup_entry(hass, entry: HorizonEntry, async_add_entities):
    async_add_entities([HorizonSchedule(entry.runtime_data, "bedtime")])


class HorizonSchedule(HorizonEntity, SwitchEntity):
    @property
    def is_on(self):
        return self.coordinator.data[self.key]

    async def async_turn_on(self, **kwargs):
        await self.coordinator.change(self.key, True)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.change(self.key, False)
