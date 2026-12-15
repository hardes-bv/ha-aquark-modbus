"""Number platform for the Aquark Modbus integration.

Exposes the numeric settings of the chlorinator as slider/box number
entities, each reading its holding register and writing it back over Modbus.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Final, override

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfElectricPotential, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from aquark_modbus.settings import Settings

from .coordinator import AquarkDataUpdateCoordinator
from .entity import AquarkEntity


@dataclass(kw_only=True, frozen=True)
class SettingEntityDescription(NumberEntityDescription):
    """A number description for a writable setting, plus how to read/write it."""

    value_fn: Callable[[Settings], float | None]
    write_fn: Callable[[Settings, float], Awaitable[None]]


IDEAL_PH_SETTING: Final = SettingEntityDescription(
    key="ideal_ph_setting",
    translation_key="ideal_ph_setting",
    device_class=NumberDeviceClass.PH,
    native_min_value=6.5,
    native_max_value=8.0,
    native_step=0.1,
    mode=NumberMode.SLIDER,
    value_fn=lambda settings: settings.ideal_ph_setting,
    write_fn=lambda settings, value: settings.async_write_ideal_ph(value),
)

PARALLEL_ADDRESS_SETTING: Final = SettingEntityDescription(
    key="parallel_address_setting",
    translation_key="parallel_address_setting",
    native_min_value=1,
    native_max_value=28,
    native_step=1,
    mode=NumberMode.BOX,
    value_fn=lambda settings: settings.parallel_address_setting,
    write_fn=lambda settings, value: settings.async_write_parallel_address(int(value)),
)

IDEAL_ORP_SETTING: Final = SettingEntityDescription(
    key="ideal_orp_settings",
    translation_key="ideal_orp_settings",
    native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
    native_min_value=650,
    native_max_value=800,
    native_step=1,
    mode=NumberMode.SLIDER,
    value_fn=lambda settings: settings.ideal_orp_settings,
    write_fn=lambda settings, value: settings.async_write_ideal_orp(int(value)),
)

POOL_VOLUME_SETTING: Final = SettingEntityDescription(
    key="pool_volume_settings",
    translation_key="pool_volume_settings",
    device_class=NumberDeviceClass.VOLUME,
    native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
    native_min_value=5,
    native_max_value=120,
    native_step=1,
    mode=NumberMode.SLIDER,
    value_fn=lambda settings: settings.pool_volume_settings,
    write_fn=lambda settings, value: settings.async_write_pool_volume(int(value)),
)

SETTING_DESCRIPTIONS: Final = (
    IDEAL_PH_SETTING,
    PARALLEL_ADDRESS_SETTING,
    IDEAL_ORP_SETTING,
    POOL_VOLUME_SETTING,
)


class SettingNumber(AquarkEntity, NumberEntity):
    """A writable numeric setting of the chlorinator."""

    entity_description: SettingEntityDescription

    def __init__(
        self,
        coordinator: AquarkDataUpdateCoordinator,
        description: SettingEntityDescription,
    ) -> None:
        """Initialize the setting number."""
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

    @property
    @override
    def native_value(self) -> float | None:
        """The setting, or ``None`` when the chlorinator reported none."""
        return self.entity_description.value_fn(self.coordinator.settings)

    @override
    async def async_set_native_value(self, value: float) -> None:
        """Write the setting to the chlorinator."""
        await self._async_write(
            lambda: self.entity_description.write_fn(self.coordinator.settings, value)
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
            SettingNumber(coordinator, description)
            for description in SETTING_DESCRIPTIONS
        ]
    )
