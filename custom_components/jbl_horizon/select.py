"""Enumerated JBL controls."""

from homeassistant.components.select import SelectEntity

from . import HorizonEntity, HorizonEntry
from .controls import controls


async def async_setup_entry(hass, entry: HorizonEntry, async_add_entities):
    async_add_entities(
        HorizonChoice(entry.runtime_data, key) for key in controls("select")
    )


class HorizonChoice(HorizonEntity, SelectEntity):
    @property
    def current_option(self):
        return self.coordinator.data.get(self.key)

    @property
    def options(self):
        options = list(
            self.coordinator.data.get(
                self.key + "_choices", controls("select")[self.key].options
            )
        )
        if self.current_option and self.current_option not in options:
            options.append(self.current_option)
        return options

    async def async_select_option(self, option):
        await self.coordinator.change(self.key, option)
