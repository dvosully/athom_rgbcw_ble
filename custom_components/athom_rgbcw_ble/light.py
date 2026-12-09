
import asyncio

from bleak import BleakClient

from homeassistant.components import bluetooth
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.const import CONF_ADDRESS
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo

from .const import (
    CHARACTERISTIC_UUID,
    DOMAIN,
)


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up the Athom BLE light."""

    async_add_entities([
        AthomBLELight(hass, entry)
    ])


class AthomBLELight(LightEntity):
    """Athom RGB+CCT BLE light."""

    _attr_has_entity_name = True
    _attr_name = "Light"

    _attr_supported_color_modes = {
        ColorMode.RGB,
        ColorMode.COLOR_TEMP,
    }

    _attr_color_mode = ColorMode.RGB
    _attr_is_on = False
    _attr_brightness = 255
    _attr_rgb_color = (255, 255, 255)

    _attr_min_color_temp_kelvin = 3000
    _attr_max_color_temp_kelvin = 6500
    _attr_color_temp_kelvin = 4000

    def __init__(self, hass, entry):
        """Initialize the light."""

        self.hass = hass
        self.address = entry.data[CONF_ADDRESS]

        self._attr_unique_id = (
            f"athom_ble_{self.address.replace(':', '').lower()}"
        )

        self._lock = asyncio.Lock()

        self._cold_fraction = (
            4000 - 3000
        ) / (6500 - 3000)

        self._warm_fraction = 1.0 - self._cold_fraction

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.address)},
            name="Athom RGBCW Bulb",
            manufacturer="Athom",
            model="ESP32-C3 RGB+CCT",
        )

    async def _write_command(self, payload):
        """Write a command to the BLE characteristic."""

        async with self._lock:

            device = bluetooth.async_ble_device_from_address(
                self.hass,
                self.address,
                connectable=True,
            )

            if device is None:
                raise HomeAssistantError(
                    "Athom bulb is not reachable through Bluetooth."
                )

            try:
                async with BleakClient(
                    device,
                    timeout=15,
                ) as client:

                    await client.write_gatt_char(
                        CHARACTERISTIC_UUID,
                        payload,
                        response=True,
                    )

            except Exception as err:
                raise HomeAssistantError(
                    f"Unable to communicate with Athom bulb: {err}"
                ) from err

    async def async_turn_on(self, **kwargs):
        """Turn on and configure the light."""

        brightness = int(
            kwargs.get(
                ATTR_BRIGHTNESS,
                self._attr_brightness,
            )
        )

        brightness = max(0, min(255, brightness))

        mode = self._attr_color_mode or ColorMode.RGB

        red, green, blue = self._attr_rgb_color

        cold = self._cold_fraction
        warm = self._warm_fraction

        if ATTR_RGB_COLOR in kwargs:

            mode = ColorMode.RGB

            red, green, blue = kwargs[ATTR_RGB_COLOR]

        elif ATTR_COLOR_TEMP_KELVIN in kwargs:

            mode = ColorMode.COLOR_TEMP

            kelvin = max(
                3000,
                min(6500, kwargs[ATTR_COLOR_TEMP_KELVIN]),
            )

            cold = (kelvin - 3000) / 3500
            warm = 1.0 - cold

        if mode == ColorMode.RGB:

            command = bytes([
                1,
                brightness,
                int(red),
                int(green),
                int(blue),
                0,
                0,
            ])

        else:

            command = bytes([
                2,
                brightness,
                0,
                0,
                0,
                round(cold * 255),
                round(warm * 255),
            ])

        await self._write_command(command)

        self._attr_is_on = True
        self._attr_brightness = brightness
        self._attr_color_mode = mode

        self._attr_rgb_color = (
            int(red),
            int(green),
            int(blue),
        )

        self._cold_fraction = cold
        self._warm_fraction = warm

        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        """Turn off the light."""

        await self._write_command(
            bytes([0, 0, 0, 0, 0, 0, 0])
        )

        self._attr_is_on = False

        self.async_write_ha_state()
