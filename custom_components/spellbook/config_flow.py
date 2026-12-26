"""Setup and spell forms for Spellbook."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    ActionSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .book import async_prepare_actions
from .const import (
    CONF_ACTIONS,
    CONF_SPELLS,
    CONF_WANDS,
    DOMAIN,
    SPELLS,
    SUBENTRY_SPELL,
    WAND_DOMAIN,
    spell_key,
    spell_name,
)

SPELL_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SPELLS): SelectSelector(
            SelectSelectorConfig(
                options=[
                    SelectOptionDict(value=spell, label=spell_name(spell))
                    for spell in SPELLS
                ],
                multiple=True,
                custom_value=True,
                mode=SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(CONF_WANDS): EntitySelector(
            EntitySelectorConfig(
                filter={"integration": WAND_DOMAIN, "domain": "event"}, multiple=True
            )
        ),
        vol.Required(CONF_ACTIONS): ActionSelector(),
        vol.Optional(CONF_NAME): TextSelector(),
    }
)


class SpellbookConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add the Spellbook itself."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask to confirm; there is nothing to fill in."""
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Spellbook", data={})

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Return the kinds of thing that can be added to the book."""
        return {SUBENTRY_SPELL: SpellFlow}


class SpellFlow(ConfigSubentryFlow):
    """Add or change what a spell does."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a spell."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors, placeholders = await _async_check(self.hass, user_input)
            if not errors:
                return self.async_create_entry(title=_title(data), data=data)
            return self._show("user", user_input, errors, placeholders)
        # Without a starting value, the form picks the first spell by itself.
        return self._show("user", {CONF_SPELLS: []}, errors, {})

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change a spell."""
        subentry = self._get_reconfigure_subentry()
        if user_input is not None:
            data, errors, placeholders = await _async_check(self.hass, user_input)
            if not errors:
                return self.async_update_and_abort(
                    self._get_entry(), subentry, title=_title(data), data=data
                )
            return self._show("reconfigure", user_input, errors, placeholders)
        return self._show(
            "reconfigure", _to_entity_ids(self.hass, subentry.data), {}, {}
        )

    def _show(
        self,
        step_id: str,
        values: Mapping[str, Any],
        errors: dict[str, str],
        placeholders: dict[str, str],
    ) -> SubentryFlowResult:
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(SPELL_SCHEMA, values),
            errors=errors,
            description_placeholders={"error": "", **placeholders},
        )


async def _async_check(
    hass: HomeAssistant, user_input: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str], dict[str, str]]:
    """Return what to store, the errors and the text for them."""
    # dict.fromkeys drops repeats and keeps the order.
    spells = list(
        dict.fromkeys(
            key for spell in user_input[CONF_SPELLS] if (key := spell_key(spell))
        )
    )
    actions = user_input[CONF_ACTIONS]
    if isinstance(actions, dict):
        actions = [actions]

    errors: dict[str, str] = {}
    placeholders: dict[str, str] = {}
    if not spells:
        errors[CONF_SPELLS] = "no_spells"
    if not actions:
        errors[CONF_ACTIONS] = "no_actions"
    else:
        try:
            await async_prepare_actions(hass, actions)
        except (vol.Invalid, HomeAssistantError) as err:
            errors[CONF_ACTIONS] = "bad_actions"
            placeholders["error"] = str(err)

    data: dict[str, Any] = {CONF_SPELLS: spells, CONF_ACTIONS: actions}
    if wands := user_input.get(CONF_WANDS):
        # Registry ids keep working when a wand's entity is renamed.
        registry = er.async_get(hass)
        data[CONF_WANDS] = [
            entry.id if (entry := registry.async_get(wand)) else wand for wand in wands
        ]
    if name := user_input.get(CONF_NAME, "").strip():
        data[CONF_NAME] = name
    return data, errors, placeholders


def _to_entity_ids(hass: HomeAssistant, data: Mapping[str, Any]) -> dict[str, Any]:
    """Turn stored wands back into the entity ids that the form shows."""
    registry = er.async_get(hass)
    return {
        **data,
        CONF_WANDS: [
            entry.entity_id if (entry := registry.async_get(wand)) else wand
            for wand in data.get(CONF_WANDS, [])
        ],
    }


def _title(data: Mapping[str, Any]) -> str:
    """Return the name in the list: the chosen one, or the spells."""
    if name := data.get(CONF_NAME):
        return name
    names = [spell_name(spell) for spell in data[CONF_SPELLS]]
    if len(names) > 3:
        return f"{', '.join(names[:3])} +{len(names) - 3}"
    return ", ".join(names)
