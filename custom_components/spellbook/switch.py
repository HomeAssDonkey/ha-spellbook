"""The quiet switch."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import SpellbookConfigEntry
from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpellbookConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the quiet switch."""
    async_add_entities([QuietSwitch(entry)])


class QuietSwitch(SwitchEntity, RestoreEntity):
    """While on, spells don't run their actions."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "quiet"

    def __init__(self, entry: SpellbookConfigEntry) -> None:
        """Initialize."""
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_quiet"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Spellbook",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def is_on(self) -> bool:
        """Return whether quiet mode is on."""
        return self._entry.runtime_data.quiet

    async def async_added_to_hass(self) -> None:
        """Bring back the state from before a restart or reload."""
        await super().async_added_to_hass()
        if last := await self.async_get_last_state():
            self._entry.runtime_data.quiet = last.state == STATE_ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn quiet mode on."""
        self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn quiet mode off."""
        self._set(False)

    def _set(self, quiet: bool) -> None:
        self._entry.runtime_data.quiet = quiet
        self.async_write_ha_state()
