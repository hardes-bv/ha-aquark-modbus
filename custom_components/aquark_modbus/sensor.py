"""Sensor platform for the Aquark Modbus integration.

Publishes the firmware version reported in the chlorinator's model registers
and the live readings from its input registers (pH, ORP, temperatures, ...).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfMass,
    UnitOfRatio,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from aquark_modbus.readings import Readings

from .coordinator import AquarkDataUpdateCoordinator
from .entity import AquarkEntity, model_sw_version


@dataclass(kw_only=True, frozen=True)
class ReadingEntityDescription(SensorEntityDescription):
    """A sensor description for a live reading, plus how to read it."""

    value_fn: Callable[[Readings], float | int | str | None]


def _water_quality(readings: Readings) -> str | None:
    """The water quality rating as a lowercase enum option, or ``None``."""
    quality = readings.water_quality
    return quality.name.lower() if quality is not None else None


FIRMWARE_VERSION: Final = SensorEntityDescription(
    key="firmware_version",
    translation_key="firmware_version",
    icon="mdi:chip",
)

ORP: Final = ReadingEntityDescription(
    key="orp",
    translation_key="orp",
    native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.orp,
)

PH: Final = ReadingEntityDescription(
    key="ph",
    translation_key="ph",
    device_class=SensorDeviceClass.PH,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.ph,
)

ELECTRICAL_CONDUCTIVITY: Final = ReadingEntityDescription(
    key="electrical_conductivity",
    translation_key="electrical_conductivity",
    native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.electrical_conductivity,
)

POOL_TEMPERATURE: Final = ReadingEntityDescription(
    key="pool_temperature",
    translation_key="pool_temperature",
    device_class=SensorDeviceClass.TEMPERATURE,
    native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.pool_temperature,
)

CONTROLLER_TEMPERATURE: Final = ReadingEntityDescription(
    key="controller_temperature",
    translation_key="controller_temperature",
    device_class=SensorDeviceClass.TEMPERATURE,
    native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.controller_temperature,
)

CHLORINE_PRODUCTION: Final = ReadingEntityDescription(
    key="chlorine_production",
    translation_key="chlorine_production",
    native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.chlorine_production,
)

WATER_QUALITY: Final = ReadingEntityDescription(
    key="water_quality",
    translation_key="water_quality",
    device_class=SensorDeviceClass.ENUM,
    options=["poor", "good", "perfect"],
    value_fn=_water_quality,
)

ELECTROLYTIC_PLATE_SPECIFICATIONS: Final = ReadingEntityDescription(
    key="electrolytic_plate_specifications",
    translation_key="electrolytic_plate_specifications",
    device_class=SensorDeviceClass.WEIGHT,
    native_unit_of_measurement=UnitOfMass.GRAMS,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.electrolytic_plate_specifications,
)

SJ: Final = ReadingEntityDescription(
    key="sj",
    translation_key="sj",
    native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.sj,
)

SI: Final = ReadingEntityDescription(
    key="si",
    translation_key="si",
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.si,
)

SV: Final = ReadingEntityDescription(
    key="sv",
    translation_key="sv",
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.sv,
)

ELECTROLYTIC_CURRENT: Final = ReadingEntityDescription(
    key="electrolytic_current",
    translation_key="electrolytic_current",
    device_class=SensorDeviceClass.CURRENT,
    native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.electrolytic_current,
)

ELECTROLYTIC_VOLTAGE: Final = ReadingEntityDescription(
    key="electrolytic_voltage",
    translation_key="electrolytic_voltage",
    device_class=SensorDeviceClass.VOLTAGE,
    native_unit_of_measurement=UnitOfElectricPotential.VOLT,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda readings: readings.electrolytic_voltage,
)

READING_DESCRIPTIONS: Final = (
    ORP,
    PH,
    ELECTRICAL_CONDUCTIVITY,
    POOL_TEMPERATURE,
    CONTROLLER_TEMPERATURE,
    CHLORINE_PRODUCTION,
    WATER_QUALITY,
    ELECTROLYTIC_PLATE_SPECIFICATIONS,
    SJ,
    SI,
    SV,
    ELECTROLYTIC_CURRENT,
    ELECTROLYTIC_VOLTAGE,
)


class AquarkSensor(AquarkEntity, SensorEntity):
    """Base for the Aquark sensors, driven by a shared entity description."""

    def __init__(
        self,
        coordinator: AquarkDataUpdateCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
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


class FirmwareVersionSensor(AquarkSensor):
    """The firmware version reported in the model registers."""

    @property
    @override
    def native_value(self) -> str | None:
        """The firmware version, or ``None`` when the board reports none."""
        return model_sw_version(self.coordinator.data)


class ReadingSensor(AquarkSensor):
    """A live reading reported in the input registers."""

    entity_description: ReadingEntityDescription

    def __init__(
        self,
        coordinator: AquarkDataUpdateCoordinator,
        description: ReadingEntityDescription,
    ) -> None:
        """Initialize the reading sensor."""
        super().__init__(coordinator, description)

    @property
    @override
    def native_value(self) -> float | int | str | None:
        """The reading, or ``None`` when the chlorinator reported none."""
        return self.entity_description.value_fn(self.coordinator.readings)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Aquark Modbus sensors from a config entry."""
    del hass
    coordinator: AquarkDataUpdateCoordinator = entry.runtime_data
    async_add_entities(
        [FirmwareVersionSensor(coordinator, FIRMWARE_VERSION)]
        + [
            ReadingSensor(coordinator, description)
            for description in READING_DESCRIPTIONS
        ]
    )
