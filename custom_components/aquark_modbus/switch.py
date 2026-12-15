"""Switch platform for the Aquark Modbus integration.

Exposes the timer enable setting of the chlorinator as a switch, reading
its holding register and writing 1/0 back over Modbus.
"""

from __future__ import annotations

from typing import Final, override

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import AquarkDataUpdateCoordinator
from .entity import AquarkEntity

TIMER_ENABLE: Final = SwitchEntityDescription(
    key="timer_enable",
    translation_key="timer_enable",
)


class TimerEnableSwitch(AquarkEntity, SwitchEntity):
    """The timer enable setting of the chlorinator, writable over Modbus."""

    entity_description = TIMER_ENABLE

    def __init__(self, coordinator: AquarkDataUpdateCoordinator) -> None:
        """Initialize the timer enable switch."""
        super().__init__(coordinator)

    @property
    @override
    def available(self) -> bool:
        """Unavailable until a usable value has been reported."""
        return super().available and self._timer_enable is not None

    @property
    @override
    def unique_id(self) -> str:
        """One unique id per connection, derived from the config entry's."""
        return (
            f"{self.coordinator.config_entry.unique_id or ''}"
            f":{self.entity_description.key}"
        )

    @property
    def _timer_enable(self) -> int | None:
        """The raw timer enable setting, or ``None`` when not reported."""
        return self.coordinator.settings.timer_enable

    @property
    @override
    def is_on(self) -> bool | None:
        """Whether the timer is enabled."""
        return self._timer_enable == 1

    @override
    async def async_turn_on(self, **kwargs: object) -> None:
        """Enable the timer on the chlorinator."""
        await self._async_write(
            lambda: self.coordinator.settings.async_write_timer_enable(1)
        )

    @override
    async def async_turn_off(self, **kwargs: object) -> None:
        """Disable the timer on the chlorinator."""
        await self._async_write(
            lambda: self.coordinator.settings.async_write_timer_enable(0)
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Aquark Modbus switch entities from a config entry."""
    del hass
    coordinator: AquarkDataUpdateCoordinator = entry.runtime_data
    async_add_entities([TimerEnableSwitch(coordinator)])
