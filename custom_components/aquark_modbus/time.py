"""Time platform for the Aquark Modbus integration.

Exposes the scheduled power on/off times of the chlorinator as time
entities, each reading its holding register and writing it back over Modbus.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import time as dt_time
from typing import Final, override

from homeassistant.components.time import TimeEntity, TimeEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from aquark_modbus.settings import Settings

from .coordinator import AquarkDataUpdateCoordinator
from .entity import AquarkEntity


@dataclass(kw_only=True, frozen=True)
class TimeSettingDescription(TimeEntityDescription):
    """A time description for a writable setting, plus how to read/write it."""

    value_fn: Callable[[Settings], dt_time | None]
    write_fn: Callable[[Settings, dt_time], Awaitable[None]]


POWER_ON_TIME: Final = TimeSettingDescription(
    key="power_on_time",
    translation_key="power_on_time",
    value_fn=lambda settings: settings.power_on_time,
    write_fn=lambda settings, value: settings.async_write_power_on_time(value),
)

POWER_OFF_TIME: Final = TimeSettingDescription(
    key="power_off_time",
    translation_key="power_off_time",
    value_fn=lambda settings: settings.power_off_time,
    write_fn=lambda settings, value: settings.async_write_power_off_time(value),
)

TIME_SETTING_DESCRIPTIONS: Final = (POWER_ON_TIME, POWER_OFF_TIME)


class TimeSetting(AquarkEntity, TimeEntity):
    """A writable scheduled time setting of the chlorinator."""

    entity_description: TimeSettingDescription

    def __init__(
        self,
        coordinator: AquarkDataUpdateCoordinator,
        description: TimeSettingDescription,
    ) -> None:
        """Initialize the time setting."""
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
    def native_value(self) -> dt_time | None:
        """The scheduled time, or ``None`` when the chlorinator reported none."""
        return self.entity_description.value_fn(self.coordinator.settings)

    @override
    async def async_set_value(self, value: dt_time) -> None:
        """Write the scheduled time to the chlorinator."""
        await self._async_write(
            lambda: self.entity_description.write_fn(self.coordinator.settings, value)
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Aquark Modbus time entities from a config entry."""
    del hass
    coordinator: AquarkDataUpdateCoordinator = entry.runtime_data
    async_add_entities(
        [
            TimeSetting(coordinator, description)
            for description in TIME_SETTING_DESCRIPTIONS
        ]
    )
