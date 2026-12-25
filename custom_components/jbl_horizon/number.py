"""Clock brightness levels."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE

from . import HorizonEntity, HorizonEntry


async def async_setup_entry(hass, entry: HorizonEntry, async_add_entities):
    async_add_entities(
        HorizonBrightness(entry.runtime_data, key) for key in ("brightness", "night")
    )


class HorizonBrightness(HorizonEntity, NumberEntity):
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    @property
    def native_min_value(self):
        return 0 if self.key == "night" else 1

    @property
    def native_value(self):
        return self.coordinator.data[self.key]

    async def async_set_native_value(self, value: float) -> None:
        if int(value) != value:
            raise ValueError("Whole percentages only")
        await self.coordinator.change(self.key, int(value))
