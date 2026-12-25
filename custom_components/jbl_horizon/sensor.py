"""Clock settings reported by the device."""

from homeassistant.components.sensor import SensorEntity

from . import HorizonEntity, HorizonEntry


async def async_setup_entry(hass, entry: HorizonEntry, async_add_entities):
    async_add_entities([DateFormat(entry.runtime_data, "date_format")])


class DateFormat(HorizonEntity, SensorEntity):
    @property
    def native_value(self):
        return self.coordinator.data.get(self.key)
