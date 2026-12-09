
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ADDRESS

from .const import DOMAIN


class AthomBLEConfigFlow(
    config_entries.ConfigFlow,
    domain=DOMAIN,
):
    """Athom BLE configuration flow."""

    VERSION = 1

    async def async_step_bluetooth(self, discovery_info):
        """Handle Bluetooth discovery."""

        address = discovery_info.device.address

        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title="Athom RGBCW Bulb",
            data={
                CONF_ADDRESS: address,
            },
        )

    async def async_step_user(self, user_input=None):
        """Handle manual configuration."""

        errors = {}

        if user_input is not None:
            address = user_input[CONF_ADDRESS].strip().upper()

            await self.async_set_unique_id(address)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title="Athom RGBCW Bulb",
                data={
                    CONF_ADDRESS: address,
                },
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_ADDRESS): str,
            }),
            errors=errors,
        )
