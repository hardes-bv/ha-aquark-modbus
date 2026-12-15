"""Tests for the Aquark Modbus switch platform.

The timer enable setting is the switch the integration publishes: it reads
the settings registers and writes 1/0 back over Modbus.
"""

from __future__ import annotations

from homeassistant.components.switch import (
    DOMAIN as SWITCH_DOMAIN,
)
from homeassistant.components.switch import (
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusConnection
from pytest_homeassistant_custom_component.common import MockConfigEntry

from tests.conftest import DEFAULT_UNIT

ENTITY_ID = "switch.mr_pure_pro_timer"
"""State id of the timer switch on the mock Mr Pure Pro."""


async def test_timer_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """The switch reports the timer enable setting from the settings registers."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "off"
    assert state.attributes["friendly_name"] == "Mr Pure Pro Timer"


async def test_timer_turn_on_off(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_connection: MockModbusConnection,
) -> None:
    """Toggling the switch writes 1/0 to the timer enable register."""
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_ON, {"entity_id": ENTITY_ID}, blocking=True
    )
    await hass.async_block_till_done()

    registers = await mock_connection.for_unit(DEFAULT_UNIT).read_holding_registers(
        5, 1
    )
    assert registers == [1]
    assert hass.states.get(ENTITY_ID) is not None
    assert hass.states.get(ENTITY_ID).state == "on"  # type: ignore[union-attr]

    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {"entity_id": ENTITY_ID}, blocking=True
    )
    await hass.async_block_till_done()

    registers = await mock_connection.for_unit(DEFAULT_UNIT).read_holding_registers(
        5, 1
    )
    assert registers == [0]
    assert hass.states.get(ENTITY_ID) is not None
    assert hass.states.get(ENTITY_ID).state == "off"  # type: ignore[union-attr]
