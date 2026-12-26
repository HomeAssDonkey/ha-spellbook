"""Spellbook: run actions when a Magic Caster Wand casts a spell."""

from __future__ import annotations

from dataclasses import dataclass, field

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .book import Spellbook

PLATFORMS = [Platform.SWITCH]


@dataclass
class SpellbookData:
    """What a running Spellbook keeps in memory."""

    quiet: bool = False
    book: Spellbook | None = field(default=None)


type SpellbookConfigEntry = ConfigEntry[SpellbookData]


async def async_setup_entry(hass: HomeAssistant, entry: SpellbookConfigEntry) -> bool:
    """Set up Spellbook."""
    entry.runtime_data = SpellbookData()

    # The switch comes first, so a saved quiet mode counts from the first cast.
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.runtime_data.book = Spellbook(hass, entry)
    await entry.runtime_data.book.async_start()

    # Adding, changing or deleting a spell updates the entry.
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: SpellbookConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: SpellbookConfigEntry) -> bool:
    """Unload Spellbook."""
    if entry.runtime_data.book:
        await entry.runtime_data.book.async_stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
