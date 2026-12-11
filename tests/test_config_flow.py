"""Test the Vitafit config flow."""

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vitafit_ble.const import (
    CONF_POLL_INTERVAL,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
)
from homeassistant import config_entries
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData

from . import ADDRESS, NOT_VITAFIT_SERVICE_INFO, VITAFIT_SERVICE_INFO

TITLE = "Vitafit VT701 AA60"


@pytest.fixture(autouse=True)
def mock_request_active_scan() -> Generator[AsyncMock]:
    """Skip the active scan that the user step requests."""
    with patch(
        "custom_components.vitafit_ble.config_flow.bluetooth.async_request_active_scan"
    ) as mock:
        yield mock


async def test_bluetooth_discovery(hass: HomeAssistant) -> None:
    """Test discovery and confirmation."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=VITAFIT_SERVICE_INFO,
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "bluetooth_confirm"

    with patch("custom_components.vitafit_ble.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == TITLE
    assert result["data"] == {}
    assert result["result"].unique_id == ADDRESS


async def test_bluetooth_discovery_not_supported(hass: HomeAssistant) -> None:
    """Test discovery of an unsupported device."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=NOT_VITAFIT_SERVICE_INFO,
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_bluetooth_discovery_already_configured(hass: HomeAssistant) -> None:
    """Test discovery of a configured device."""
    MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=VITAFIT_SERVICE_INFO,
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user_setup(
    hass: HomeAssistant, mock_request_active_scan: AsyncMock
) -> None:
    """Test manual setup."""
    with patch(
        "custom_components.vitafit_ble.config_flow.async_discovered_service_info",
        return_value=[VITAFIT_SERVICE_INFO, NOT_VITAFIT_SERVICE_INFO],
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    mock_request_active_scan.assert_awaited_once_with(hass)

    with patch("custom_components.vitafit_ble.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={CONF_ADDRESS: ADDRESS}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == TITLE
    assert result["result"].unique_id == ADDRESS


async def test_user_no_devices(hass: HomeAssistant) -> None:
    """Test manual setup with no devices."""
    with patch(
        "custom_components.vitafit_ble.config_flow.async_discovered_service_info",
        return_value=[],
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices_found"


async def test_user_skips_configured(hass: HomeAssistant) -> None:
    """Test manual setup ignores configured devices."""
    MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS).add_to_hass(hass)
    with patch(
        "custom_components.vitafit_ble.config_flow.async_discovered_service_info",
        return_value=[VITAFIT_SERVICE_INFO],
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices_found"


async def test_user_setup_replaces_discovery(hass: HomeAssistant) -> None:
    """Test manual setup aborts the discovery flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=VITAFIT_SERVICE_INFO,
    )
    assert result["type"] is FlowResultType.FORM

    with patch(
        "custom_components.vitafit_ble.config_flow.async_discovered_service_info",
        return_value=[VITAFIT_SERVICE_INFO],
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
    with patch("custom_components.vitafit_ble.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={CONF_ADDRESS: ADDRESS}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert not hass.config_entries.flow.async_progress(DOMAIN)


async def test_options(hass: HomeAssistant) -> None:
    """Test setting the cooldown, which applies without a reload."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS)
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    [key] = result["data_schema"].schema
    assert key.default() == DEFAULT_POLL_INTERVAL

    # Too short to stop the same weigh-in being read twice.
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            result["flow_id"], user_input={CONF_POLL_INTERVAL: 0}
        )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_POLL_INTERVAL: 15.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_POLL_INTERVAL: 15}

    # The form then suggests the saved value.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    [key] = result["data_schema"].schema
    assert key.description == {"suggested_value": 15}
