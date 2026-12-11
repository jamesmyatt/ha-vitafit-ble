"""Test the Vitafit diagnostics."""

from unittest.mock import patch

from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator
from syrupy.assertion import SnapshotAssertion
from syrupy.filters import props

from custom_components.vitafit_ble.const import DOMAIN
from homeassistant.core import HomeAssistant

from . import ADDRESS, MANUFACTURER_DATA, inject_service_info, make_service_info
from .conftest import FakeScaleClient


async def test_diagnostics(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_scale: FakeScaleClient,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the config entry diagnostics before and after a weigh-in."""
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=ADDRESS, title="Vitafit VT701 AA60"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert diagnostics["service_info"] is None

    with patch("homeassistant.helpers.discovery_flow.async_create_flow"):
        inject_service_info(
            hass, make_service_info(manufacturer_data=MANUFACTURER_DATA)
        )
        await hass.async_block_till_done(wait_background_tasks=True)

    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert diagnostics == snapshot(
        exclude=props("created_at", "modified_at", "entry_id")
    )
    # The address, also as it appears in the manufacturer data.
    assert ADDRESS not in str(diagnostics)
    assert ADDRESS.replace(":", "").lower() not in str(diagnostics)
