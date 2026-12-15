"""Tests for the Aquark Modbus time platform.

The scheduled power on/off times are the time entities the integration
publishes: they read the settings registers and write them back over Modbus.
"""

from __future__ import annotations

import pytest
from homeassistant.components.time import (
    ATTR_TIME,
    SERVICE_SET_VALUE,
)
from homeassistant.components.time import (
    DOMAIN as TIME_DOMAIN,
)
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusConnection
from pytest_homeassistant_custom_component.common import MockConfigEntry

from tests.conftest import DEFAULT_UNIT


@pytest.mark.parametrize(
    ("entity_id", "expected_state"),
    [
        ("time.mr_pure_pro_power_on_time", "08:00:00"),
        ("time.mr_pure_pro_power_off_time", "20:00:00"),
    ],
)
async def test_time_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    entity_id: str,
    expected_state: str,
) -> None:
    """Each time entity reports its scheduled time from the settings registers."""
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == expected_state


async def test_power_on_time_set_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_connection: MockModbusConnection,
) -> None:
    """Setting the power on time writes hour:minute to its holding register."""
    await hass.services.async_call(
        TIME_DOMAIN,
        SERVICE_SET_VALUE,
        {"entity_id": "time.mr_pure_pro_power_on_time", ATTR_TIME: "07:30:00"},
        blocking=True,
    )
    await hass.async_block_till_done()

    registers = await mock_connection.for_unit(DEFAULT_UNIT).read_holding_registers(
        6, 1
    )
    assert registers == [(7 << 8) | 30]
    state = hass.states.get("time.mr_pure_pro_power_on_time")
    assert state is not None
    assert state.state == "07:30:00"
