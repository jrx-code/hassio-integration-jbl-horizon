"""Bluetooth discovery and explicit confirmation."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS
from homeassistant.data_entry_flow import FlowResult

from .client import DOMAIN, ERRORS, MODEL, exchange, matches


class HorizonFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    _address: str

    async def async_step_bluetooth(
        self, discovery_info: bluetooth.BluetoothServiceInfoBleak
    ) -> FlowResult:
        if not matches(discovery_info):
            return self.async_abort(reason="not_supported")
        self._address = discovery_info.address
        await self.async_set_unique_id(self._address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": MODEL}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._validate()
        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={"address": self._address},
        )

    async def async_step_user(self, user_input=None) -> FlowResult:
        if user_input is not None:
            self._address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(self._address)
            self._abort_if_unique_id_configured()
            return await self._validate()
        choices = {
            info.address: f"{MODEL} ({info.address})"
            for info in bluetooth.async_discovered_service_info(
                self.hass, connectable=True
            )
            if matches(info) and info.address not in self._async_current_ids()
        }
        if not choices:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(choices)}),
        )

    async def _validate(self) -> FlowResult:
        try:
            await exchange(self.hass, self._address)
        except ERRORS:
            return self.async_abort(reason="cannot_connect")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=MODEL, data={CONF_ADDRESS: self._address})
