"""Tests for the Aquark Modbus number platform.

The ideal pH setting is the first writable setting the integration exposes:
a slider that reads the settings registers and writes them back over Modbus.
"""

from __future__ import annotations

import pytest
from homeassistant.components.number import (
    ATTR_VALUE,
    SERVICE_SET_VALUE,
)
from homeassistant.components.number import (
    DOMAIN as NUMBER_DOMAIN,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from modbus_connection import ModbusError
from modbus_connection.mock import MockModbusConnection
from pytest_homeassistant_custom_component.common import MockConfigEntry
from syrupy.assertion import SnapshotAssertion

from tests.conftest import DEFAULT_UNIT

ENTITY_ID = "number.mr_pure_pro_ideal_ph"
"""State id of the ideal pH number entity on the mock Mr Pure Pro."""


async def test_ideal_ph_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """The number reports the ideal pH setting scaled from the holding registers."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "7.45"
    assert state.attributes["friendly_name"] == "Mr Pure Pro Ideal pH"
    assert state.attributes["device_class"] == "ph"
    assert state.attributes["min"] == 6.5
    assert state.attributes["max"] == 8.0
    assert state.attributes["step"] == 0.1
    assert state.attributes["mode"] == "slider"


async def test_ideal_ph_snapshot(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """The number state matches the snapshot."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state == snapshot


async def test_ideal_ph_set_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_connection: MockModbusConnection,
) -> None:
    """Setting the value writes it to the ideal pH holding register (x100)."""
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {"entity_id": ENTITY_ID, ATTR_VALUE: 7.2},
        blocking=True,
    )
    await hass.async_block_till_done()

    registers = await mock_connection.for_unit(DEFAULT_UNIT).read_holding_registers(
        3, 1
    )
    assert registers == [720]
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "7.2"


@pytest.fixture
def fail_settings_block(mock_connection: MockModbusConnection) -> None:
    """Make the settings block (holding registers 0..7) refuse to answer."""
    mock_connection.for_unit(DEFAULT_UNIT).fail_read(
        0, ModbusError("refused"), register_type="holding"
    )


async def test_ideal_ph_unavailable_when_read_fails(
    hass: HomeAssistant,
    fail_settings_block: None,
    init_integration: MockConfigEntry,
) -> None:
    """When the settings block fails, the ideal pH number is unavailable."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "unavailable"


async def test_ideal_ph_set_value_write_fails(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_connection: MockModbusConnection,
) -> None:
    """A refused write surfaces as a HomeAssistantError and changes nothing."""
    mock_connection.for_unit(DEFAULT_UNIT).fail_write(3, ModbusError("refused"))

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {"entity_id": ENTITY_ID, ATTR_VALUE: 7.2},
            blocking=True,
        )

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "7.45"
