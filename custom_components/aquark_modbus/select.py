"""Select platform for the Aquark Modbus integration.

Exposes the operating mode of the chlorinator as a select entity, reading
its holding register and writing the chosen mode back over Modbus.
"""

from __future__ import annotations

from typing import Final, override

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from aquark_modbus.const import OperatingMode

from .coordinator import AquarkDataUpdateCoordinator
from .entity import AquarkEntity

OPERATING_MODES: Final = {mode.name.lower(): mode for mode in OperatingMode}
"""The select options mapped to their ``OperatingMode`` value."""

OPERATING_MODE: Final = SelectEntityDescription(
    key="operating_mode",
    translation_key="operating_mode",
    options=list(OPERATING_MODES),
)


class OperatingModeSelect(AquarkEntity, SelectEntity):
    """The operating mode of the chlorinator, writable over Modbus."""

    entity_description = OPERATING_MODE

    def __init__(self, coordinator: AquarkDataUpdateCoordinator) -> None:
        """Initialize the operating mode select."""
        super().__init__(coordinator)

    @property
    @override
    def available(self) -> bool:
        """Unavailable until a usable value has been reported."""
        return super().available and self.current_option is not None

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
    def current_option(self) -> str | None:
        """The operating mode as a lowercase option, or ``None`` when unknown."""
        mode = self.coordinator.settings.operating_mode
        return mode.name.lower() if mode is not None else None

    @override
    async def async_select_option(self, option: str) -> None:
        """Write the selected operating mode to the chlorinator."""
        await self._async_write(
            lambda: self.coordinator.settings.async_write_operating_mode(
                OPERATING_MODES[option]
            )
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Aquark Modbus select entities from a config entry."""
    del hass
    coordinator: AquarkDataUpdateCoordinator = entry.runtime_data
    async_add_entities([OperatingModeSelect(coordinator)])
