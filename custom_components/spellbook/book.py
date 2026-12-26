"""Listens to the wands and runs what each spell is set to do."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Any

import voluptuous as vol

from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import (
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.event import TrackStates, async_track_state_change_filtered
from homeassistant.helpers.script import Script, async_validate_actions_config

from .const import (
    CAST_RECOGNIZED,
    CAST_RESULT_SUFFIX,
    CONF_ACTIONS,
    CONF_SPELLS,
    CONF_WANDS,
    DOMAIN,
    SUBENTRY_SPELL,
    WAND_DOMAIN,
    spell_key,
    spell_name,
)

if TYPE_CHECKING:
    from . import SpellbookConfigEntry

_LOGGER = logging.getLogger(__name__)


async def async_prepare_actions(
    hass: HomeAssistant, actions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Check actions and return them ready to run. The input is left as it was."""
    return await async_validate_actions_config(
        hass, cv.SCRIPT_SCHEMA(deepcopy(actions))
    )


@dataclass
class Page:
    """One entry in the book: some spells, some wands and what they do."""

    title: str
    spells: set[str]
    wands: set[str]
    script: Script


class Spellbook:
    """Runs the actions for every spell that is cast."""

    def __init__(self, hass: HomeAssistant, entry: SpellbookConfigEntry) -> None:
        """Initialize."""
        self._hass = hass
        self._entry = entry
        self._pages: list[Page] = []
        self._stop_listening: Callable[[], None] | None = None

    async def async_start(self) -> None:
        """Load the pages and start listening."""
        for subentry in self._entry.subentries.values():
            if subentry.subentry_type == SUBENTRY_SPELL:
                await self._async_load_page(subentry)

        # Every event entity is watched and then filtered, so a wand that is
        # added later works without a restart.
        self._stop_listening = async_track_state_change_filtered(
            self._hass, TrackStates(False, set(), {"event"}), self._handle_event
        ).async_remove

    async def _async_load_page(self, subentry: ConfigSubentry) -> None:
        issue_id = f"broken_{subentry.subentry_id}"
        try:
            actions = await async_prepare_actions(
                self._hass, list(subentry.data[CONF_ACTIONS])
            )
        except (vol.Invalid, HomeAssistantError) as err:
            _LOGGER.error("The actions for %s don't work: %s", subentry.title, err)
            ir.async_create_issue(
                self._hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key="broken_actions",
                translation_placeholders={"title": subentry.title, "error": str(err)},
            )
            return

        ir.async_delete_issue(self._hass, DOMAIN, issue_id)
        self._pages.append(
            Page(
                title=subentry.title,
                spells={spell_key(spell) for spell in subentry.data[CONF_SPELLS]},
                wands=set(subentry.data.get(CONF_WANDS, [])),
                # A cast is ignored while the same page is still running.
                script=Script(
                    self._hass,
                    actions,
                    subentry.title,
                    DOMAIN,
                    logger=_LOGGER,
                    max_exceeded="SILENT",
                ),
            )
        )

    async def async_stop(self) -> None:
        """Stop listening and stop anything still running."""
        if self._stop_listening:
            self._stop_listening()
            self._stop_listening = None
        for page in self._pages:
            await page.script.async_stop()
        self._pages.clear()

    @callback
    def _handle_event(self, event: Event[EventStateChangedData]) -> None:
        old = event.data["old_state"]
        new = event.data["new_state"]
        if (
            new is None
            or new.state in (STATE_UNAVAILABLE, STATE_UNKNOWN)
            # The last cast comes back after a restart or reload: not a new cast.
            or old is None
            or old.state in (STATE_UNAVAILABLE, new.state)
            or new.attributes.get("event_type") != CAST_RECOGNIZED
            or not (spell := new.attributes.get("spell"))
        ):
            return

        wand = er.async_get(self._hass).async_get(new.entity_id)
        if (
            wand is None
            or wand.platform != WAND_DOMAIN
            or not wand.unique_id.endswith(CAST_RESULT_SUFFIX)
        ):
            return

        key = spell_key(spell)
        pages = [
            page
            for page in self._pages
            if key in page.spells and (not page.wands or wand.id in page.wands)
        ]
        if not pages:
            return
        if self._entry.runtime_data.quiet:
            _LOGGER.debug("%s was cast, but quiet mode is on", key)
            return

        variables = {
            "spell": key,
            "spell_name": spell_name(key),
            "wand": new.entity_id,
            "wand_name": self._wand_name(wand),
        }
        for page in pages:
            self._entry.async_create_task(
                self._hass,
                self._async_run(page, variables, Context(parent_id=event.context.id)),
                f"spellbook {page.title}",
            )

    def _wand_name(self, wand: er.RegistryEntry) -> str:
        device = (
            dr.async_get(self._hass).async_get(wand.device_id)
            if wand.device_id
            else None
        )
        return (device and (device.name_by_user or device.name)) or wand.entity_id

    async def _async_run(
        self, page: Page, variables: dict[str, Any], context: Context
    ) -> None:
        try:
            await page.script.async_run(variables, context)
        except (vol.Invalid, HomeAssistantError) as err:
            _LOGGER.error("%s failed: %s", page.title, err)
        except Exception:
            _LOGGER.exception("%s failed", page.title)
