"""Tests for the Aquark Modbus sensor platform.

The firmware version sensor and the pH reading sensor are the entities the
integration publishes: they host the device, so these tests also verify the
device registry is populated from the model.
"""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceRegistry
from modbus_connection import ModbusError
from modbus_connection.mock import MockModbusConnection
from pytest_homeassistant_custom_component.common import MockConfigEntry
from syrupy.assertion import SnapshotAssertion

from custom_components.aquark_modbus.const import DOMAIN, unique_id_for
from tests.conftest import DEFAULT_UNIT


async def test_firmware_version_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """The sensor reports the firmware version from the model registers."""
    state = hass.states.get("sensor.mr_pure_pro_firmware_version")
    assert state is not None
    assert state.state == "2.1.3"
    assert state.attributes["friendly_name"] == "Mr Pure Pro Firmware Version"


async def test_firmware_version_snapshot(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """The sensor state matches the snapshot."""
    state = hass.states.get("sensor.mr_pure_pro_firmware_version")
    assert state is not None
    assert state == snapshot


async def test_ph_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """The pH sensor reports the scaled reading from the input registers."""
    state = hass.states.get("sensor.mr_pure_pro_ph")
    assert state is not None
    assert state.state == "7.5"
    assert state.attributes["friendly_name"] == "Mr Pure Pro pH"
    assert state.attributes["device_class"] == "ph"
    assert state.attributes["state_class"] == "measurement"


async def test_ph_snapshot(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """The pH sensor state matches the snapshot."""
    state = hass.states.get("sensor.mr_pure_pro_ph")
    assert state is not None
    assert state == snapshot


@pytest.fixture
def fail_readings_block(mock_connection: MockModbusConnection) -> None:
    """Make the readings block (input registers 0..12) refuse to answer."""
    mock_connection.for_unit(DEFAULT_UNIT).fail_read(
        1, ModbusError("refused"), register_type="input"
    )


async def test_ph_unavailable_when_read_fails(
    hass: HomeAssistant,
    fail_readings_block: None,
    init_integration: MockConfigEntry,
) -> None:
    """When the readings block fails, the pH sensor is unavailable."""
    state = hass.states.get("sensor.mr_pure_pro_ph")
    assert state is not None
    assert state.state == "unavailable"


async def test_device_info(
    hass: HomeAssistant,
    device_registry: DeviceRegistry,
    init_integration: MockConfigEntry,
) -> None:
    """The device registry is populated from the model registers."""
    entry = init_integration
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, unique_id_for(entry.data)),
        config_entry_id=entry.entry_id,
    )
    assert device is not None
    assert device.manufacturer == "Aquark"
    assert device.model == "Mr Pure Pro"
    assert device.sw_version == "2.1.3"
    assert device.name == "Mr Pure Pro"


@pytest.mark.parametrize(
    "register_image",
    [
        {
            # No model registers (input 13..15): the board reports no
            # firmware version, so the sensor must not show a bogus one.
            "input": {address: 0 for address in range(13)},
            "discrete": {50: True},
            "holding": {address: 0 for address in range(8)},
        }
    ],
    indirect=True,
)
async def test_firmware_version_unavailable_when_missing(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """Without model registers the firmware version sensor is unavailable."""
    state = hass.states.get("sensor.mr_pure_firmware_version")
    assert state is not None
    assert state.state == "unavailable"
