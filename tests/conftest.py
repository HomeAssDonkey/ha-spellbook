"""Shared fixtures."""

from types import MappingProxyType

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.spellbook.const import DOMAIN, WAND_DOMAIN
from homeassistant.config_entries import ConfigSubentry
from homeassistant.helpers import device_registry as dr, entity_registry as er


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    """Let Home Assistant load the integration."""


@pytest.fixture
def calls(hass):
    """Record calls to test.run."""
    return async_mock_service(hass, "test", "run")


@pytest.fixture
def wands(hass):
    """Two wands, as the Magic Caster Wand integration registers them."""
    entry = MockConfigEntry(domain=WAND_DOMAIN)
    entry.add_to_hass(hass)
    made = []
    for number in (1, 2):
        device = dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(WAND_DOMAIN, str(number))},
            name=f"Wand {number}",
        )
        wand = er.async_get(hass).async_get_or_create(
            "event",
            WAND_DOMAIN,
            f"mcw_{number}_cast_result",
            suggested_object_id=f"wand_{number}_cast_result",
            device_id=device.id,
            config_entry=entry,
        )
        hass.states.async_set(wand.entity_id, "unknown")
        made.append(wand)
    return made


_clock = iter(range(1, 10000))


@pytest.fixture
def cast(hass):
    """Cast a spell with a wand."""

    async def _cast(entity_id, spell, result="recognized"):
        hass.states.async_set(
            entity_id,
            f"2026-01-01T00:00:00.{next(_clock):04}+00:00",
            {"event_type": result, "spell": spell},
        )
        await hass.async_block_till_done()

    return _cast


@pytest.fixture
def setup_book(hass):
    """Set up a book with the given pages."""

    async def _setup(*pages):
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="Spellbook",
            subentries_data=[
                ConfigSubentry(
                    data=MappingProxyType(page),
                    subentry_type="spell",
                    title=page["spells"][0],
                    unique_id=None,
                ).as_dict()
                for page in pages
            ],
        )
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        return entry

    return _setup


def run(**data):
    """Return an action that calls test.run."""
    return {"action": "test.run", "data": data}
