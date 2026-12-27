"""Clock levels and lamp color temperature."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE

from . import HorizonEntity, HorizonEntry
from .controls import MIREDS, controls, level_from_mired


async def async_setup_entry(hass, entry: HorizonEntry, async_add_entities):
    async_add_entities(
        HorizonBrightness(entry.runtime_data, key) for key in controls("number")
    )
    async_add_entities(
        HorizonBrightness(entry.runtime_data, key) for key in ("brightness", "night")
    )


class HorizonBrightness(HorizonEntity, NumberEntity):
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        self.spec = controls("number").get(key)
        if self.spec:
            self._attr_native_max_value = self.spec.high
            self._attr_native_step = self.spec.step
            self._attr_native_unit_of_measurement = self.spec.unit

    @property
    def native_min_value(self):
        if self.spec:
            return self.spec.low
        return 0 if self.key == "night" else 1

    @property
    def native_value(self):
        value = self.coordinator.data.get(self.key)
        if value is not None and self.native_unit_of_measurement == "mired":
            return MIREDS[value]
        return value

    async def async_set_native_value(self, value: float) -> None:
        if int(value) != value:
            raise ValueError("Whole numbers only")
        value = int(value)
        if self.native_unit_of_measurement == "mired":
            value = level_from_mired(value)
        await self.coordinator.change(self.key, value)
