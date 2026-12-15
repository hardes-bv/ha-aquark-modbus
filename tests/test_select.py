"""Tests for the Aquark Modbus select platform.

The operating mode is the select entity the integration publishes: it reads
the settings registers and writes the chosen mode back over Modbus.
"""

from __future__ import annotations

from homeassistant.components.select import (
    ATTR_OPTION,
    SERVICE_SELECT_OPTION,
)
from homeassistant.components.select import (
    DOMAIN as SELECT_DOMAIN,
)
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusConnection
from pytest_homeassistant_custom_component.common import MockConfigEntry

from tests.conftest import DEFAULT_UNIT

ENTITY_ID = "select.mr_pure_pro_operating_mode"
"""State id of the operating mode select on the mock Mr Pure Pro."""


async def test_operating_mode_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """The select reports the operating mode from the settings registers."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "auto_mode"
    assert state.attributes["friendly_name"] == "Mr Pure Pro Operating Mode"
    assert state.attributes["options"] == [
        "shutdown",
        "auto_mode",
        "shock_mode",
        "factory_test_mode",
    ]


async def test_operating_mode_select_option(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_connection: MockModbusConnection,
) -> None:
    """Selecting an option writes the mode value to the operating mode register."""
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {"entity_id": ENTITY_ID, ATTR_OPTION: "shock_mode"},
        blocking=True,
    )
    await hass.async_block_till_done()

    registers = await mock_connection.for_unit(DEFAULT_UNIT).read_holding_registers(
        0, 1
    )
    assert registers == [2]  # SHOCK_MODE
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "shock_mode"
