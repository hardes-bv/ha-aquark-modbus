"""Number platform for the Aquark Modbus integration.

Exposes the writable settings of the chlorinator as number entities,
starting with the ideal pH setting.
"""

from __future__ import annotations

from typing import Final, override

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import AquarkDataUpdateCoordinator
from .entity import AquarkEntity

IDEAL_PH_SETTING: Final = NumberEntityDescription(
    key="ideal_ph_setting",
    translation_key="ideal_ph_setting",
    device_class=NumberDeviceClass.PH,
    native_min_value=6.5,
    native_max_value=8.0,
    native_step=0.1,
    mode=NumberMode.SLIDER,
)


class AquarkNumber(AquarkEntity, NumberEntity):
    """Base for the Aquark number entities, driven by a shared entity description."""

    def __init__(
        self,
        coordinator: AquarkDataUpdateCoordinator,
        description: NumberEntityDescription,
    ) -> None:
        """Initialize the number entity."""
        super().__init__(coordinator)
        self.entity_description = description

    @property
    @override
    def available(self) -> bool:
        """Unavailable until a usable value has been reported."""
        return super().available and self.native_value is not None

    @property
    @override
    def unique_id(self) -> str:
        """One unique id per connection, derived from the config entry's."""
        return (
            f"{self.coordinator.config_entry.unique_id or ''}"
            f":{self.entity_description.key}"
        )


class IdealPhSettingNumber(AquarkNumber):
    """The ideal pH setting of the chlorinator, writable over Modbus."""

    @property
    @override
    def native_value(self) -> float | None:
        """The ideal pH setting, or ``None`` when the chlorinator reported none."""
        return self.coordinator.settings.ideal_ph_setting

    @override
    async def async_set_native_value(self, value: float) -> None:
        """Write the ideal pH setting [6.50..8.00] to the chlorinator."""
        await self._async_write(
            lambda: self.coordinator.settings.async_write_ideal_ph(value)
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Aquark Modbus number entities from a config entry."""
    del hass
    coordinator: AquarkDataUpdateCoordinator = entry.runtime_data
    async_add_entities(
        [
            IdealPhSettingNumber(coordinator, IDEAL_PH_SETTING),
        ]
    )
