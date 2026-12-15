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


@pytest.mark.parametrize(
    ("entity_id", "expected_state", "unit", "device_class"),
    [
        ("sensor.mr_pure_pro_orp", "750", "mV", None),
        ("sensor.mr_pure_pro_ph", "7.5", None, "ph"),
        ("sensor.mr_pure_pro_electrical_conductivity", "1200", "ppm", None),
        ("sensor.mr_pure_pro_pool_temperature", "26.5", "°C", "temperature"),
        ("sensor.mr_pure_pro_controller_temperature", "35.0", "°C", "temperature"),
        ("sensor.mr_pure_pro_chlorine_production", "80", "%", None),
        ("sensor.mr_pure_pro_water_quality", "perfect", None, "enum"),
        ("sensor.mr_pure_pro_electrolytic_plate_specifications", "20", "g", "weight"),
        ("sensor.mr_pure_pro_sj", "2000", "mV", None),
        ("sensor.mr_pure_pro_si", "100", None, None),
        ("sensor.mr_pure_pro_sv", "200", None, None),
        ("sensor.mr_pure_pro_electrolytic_current", "1.5", "A", "current"),
        ("sensor.mr_pure_pro_electrolytic_voltage", "12.0", "V", "voltage"),
    ],
)
async def test_reading_value(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    entity_id: str,
    expected_state: str,
    unit: str | None,
    device_class: str | None,
) -> None:
    """Each reading sensor reports its register value with the documented unit."""
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == expected_state
    if unit is None:
        assert "unit_of_measurement" not in state.attributes
    else:
        assert state.attributes["unit_of_measurement"] == unit
    if device_class is None:
        assert "device_class" not in state.attributes
    else:
        assert state.attributes["device_class"] == device_class
    if device_class != "enum":
        assert state.attributes["state_class"] == "measurement"


async def test_water_quality_options(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """The water quality enum sensor exposes the rating options."""
    state = hass.states.get("sensor.mr_pure_pro_water_quality")
    assert state is not None
    assert state.attributes["options"] == ["poor", "good", "perfect"]


async def test_pool_temperature_snapshot(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """The pool temperature sensor state matches the snapshot."""
    state = hass.states.get("sensor.mr_pure_pro_pool_temperature")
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
