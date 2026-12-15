"""Coordinator that polls the Aquark chlorinator's live readings.

The integration is a thin wrapper around the ``aquark-modbus`` library, so this
class only bridges the library's polls onto Home Assistant's
``DataUpdateCoordinator``: the static model registers are read once, the
readings (pH, ORP, temperatures, ...) and settings are re-polled every
update interval.
"""

from __future__ import annotations

import logging
from typing import override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)
from modbus_connection import ModbusError

from aquark_modbus import Chlorinator
from aquark_modbus.model import Model
from aquark_modbus.readings import Readings
from aquark_modbus.settings import Settings

from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class AquarkDataUpdateCoordinator(DataUpdateCoordinator[Model]):
    """Poll the device's readings and settings via the ``Chlorinator``.

    The model registers are read once and never change; the readings and
    settings are re-polled on every refresh. The coordinator data stays the
    static ``Model``, the live ``Readings`` and ``Settings`` are exposed via
    :attr:`readings` and :attr:`settings`.
    """

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        chlorinator: Chlorinator,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self._chlorinator = chlorinator

    @property
    def readings(self) -> Readings:
        """The latest readings polled from the chlorinator."""
        return self._chlorinator.readings

    @property
    def settings(self) -> Settings:
        """The latest settings polled from the chlorinator."""
        return self._chlorinator.settings

    @override
    async def _async_update_data(self) -> Model:
        """Poll readings and settings; wrap any transport failure in ``UpdateFailed``.

        Partial block failures land in the library's ``UpdateReport`` and do
        not fail the refresh; the affected values simply stay ``None``.
        """
        try:
            await self._chlorinator.async_update()
        except ModbusError as err:
            raise UpdateFailed(f"Unable to read from the chlorinator: {err}") from err
        return self._chlorinator.model
