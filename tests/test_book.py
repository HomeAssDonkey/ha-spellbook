"""Casting spells."""

import asyncio

from pytest_homeassistant_custom_component.common import mock_restore_cache
import pytest

from homeassistant.core import State
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.setup import async_setup_component

from .conftest import run

QUIET = "switch.spellbook_quiet_mode"


async def quiet(hass, on):
    await hass.services.async_call(
        "switch", f"turn_{'on' if on else 'off'}", {"entity_id": QUIET}, blocking=True
    )


async def test_any_wand_runs_the_actions(hass, wands, cast, calls, setup_book):
    await setup_book(
        {
            "spells": ["lumos"],
            "actions": [run(s="{{ spell_name }}", w="{{ wand_name }}")],
        }
    )
    await cast(wands[0].entity_id, "lumos")
    await cast(wands[1].entity_id, "Lumos")
    assert [dict(c.data) for c in calls] == [
        {"s": "Lumos", "w": "Wand 1"},
        {"s": "Lumos", "w": "Wand 2"},
    ]


async def test_other_spells_and_misses_do_nothing(hass, wands, cast, calls, setup_book):
    await setup_book({"spells": ["lumos"], "actions": [run()]})
    await cast(wands[0].entity_id, "nox")
    await cast(wands[0].entity_id, None, "not_recognized")
    assert not calls


async def test_only_the_chosen_wand_even_when_renamed(
    hass, wands, cast, calls, setup_book
):
    await setup_book({"spells": ["lumos"], "wands": [wands[0].id], "actions": [run()]})
    await cast(wands[1].entity_id, "lumos")
    assert not calls
    er.async_get(hass).async_update_entity(
        wands[0].entity_id, new_entity_id="event.renamed"
    )
    hass.states.async_set("event.renamed", "unknown")
    await cast("event.renamed", "lumos")
    assert len(calls) == 1


async def test_several_spells_share_actions(hass, wands, cast, calls, setup_book):
    await setup_book(
        {"spells": ["cantis", "the_force_spell"], "actions": [run(s="{{ spell }}")]}
    )
    await cast(wands[0].entity_id, "The Force Spell")
    await cast(wands[0].entity_id, "cantis")
    assert [c.data["s"] for c in calls] == ["the_force_spell", "cantis"]


async def test_restored_cast_is_not_a_new_cast(hass, wands, cast, calls, setup_book):
    await setup_book({"spells": ["lumos"], "actions": [run()]})
    entity_id = wands[0].entity_id
    hass.states.async_set(entity_id, "unavailable")
    await cast(entity_id, "lumos")  # the wand integration reloaded
    hass.states.async_remove(entity_id)
    await cast(entity_id, "lumos")  # Home Assistant restarted
    assert not calls
    # Only an attribute changed
    state = hass.states.get(entity_id)
    hass.states.async_set(entity_id, state.state, {**state.attributes, "icon": "x"})
    await hass.async_block_till_done()
    assert not calls
    await cast(entity_id, "lumos")
    assert len(calls) == 1


async def test_other_event_entities_are_ignored(hass, wands, cast, calls, setup_book):
    await setup_book({"spells": ["lumos"], "actions": [run()]})
    hass.states.async_set("event.doorbell", "unknown")
    await cast("event.doorbell", "lumos")
    assert not calls


async def test_quiet_mode(hass, wands, cast, calls, setup_book):
    entry = await setup_book({"spells": ["lumos"], "actions": [run()]})
    assert hass.states.get(QUIET).state == "off"
    await quiet(hass, True)
    await cast(wands[0].entity_id, "lumos")
    assert not calls

    # Changing a spell reloads the book; quiet mode has to survive that
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(QUIET).state == "on"
    await cast(wands[0].entity_id, "lumos")
    assert not calls

    await quiet(hass, False)
    await cast(wands[0].entity_id, "lumos")
    assert len(calls) == 1


async def test_quiet_mode_survives_a_restart(hass, wands, cast, calls, setup_book):
    mock_restore_cache(hass, [State(QUIET, "on")])
    await setup_book({"spells": ["lumos"], "actions": [run()]})
    await cast(wands[0].entity_id, "lumos")
    assert hass.states.get(QUIET).state == "on"
    assert not calls


async def test_runs_an_automation_that_is_off(hass, wands, cast, calls, setup_book):
    """The automation is off, so only the book can start it, and quiet mode counts."""
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Storm",
                "initial_state": False,
                "triggers": {"trigger": "state", "entity_id": wands[0].entity_id},
                "conditions": "{{ trigger.to_state is not none }}",
                "actions": [run(storm=True)],
            }
        },
    )
    await setup_book(
        {
            "spells": ["fulgari"],
            "actions": [
                {
                    "action": "automation.trigger",
                    "target": {"entity_id": "automation.storm"},
                    "data": {"skip_condition": True},
                }
            ],
        }
    )
    await cast(wands[0].entity_id, "fulgari")
    assert len(calls) == 1
    await quiet(hass, True)
    await cast(wands[0].entity_id, "fulgari")
    assert len(calls) == 1


async def test_a_cast_while_running_is_ignored(hass, wands, cast, setup_book):
    started = 0
    release = asyncio.Event()

    async def slow(call):
        nonlocal started
        started += 1
        await release.wait()

    hass.services.async_register("test", "slow", slow)
    await setup_book({"spells": ["lumos"], "actions": [{"action": "test.slow"}]})
    for stamp in ("a", "b"):
        hass.states.async_set(
            wands[0].entity_id, stamp, {"event_type": "recognized", "spell": "lumos"}
        )
        for _ in range(10):
            await asyncio.sleep(0)
    assert started == 1
    release.set()
    await hass.async_block_till_done()
    await cast(wands[0].entity_id, "lumos")
    assert started == 2


@pytest.mark.parametrize("bad", [{"nonsense": 1}, {"action": "not an action"}])
async def test_one_broken_page_does_not_stop_the_rest(
    hass, wands, cast, calls, setup_book, bad
):
    await setup_book(
        {"spells": ["nox"], "actions": [bad]},
        {"spells": ["lumos"], "actions": [run()]},
    )
    await cast(wands[0].entity_id, "lumos")
    assert len(calls) == 1
    assert len(ir.async_get(hass).issues) == 1


async def test_a_failing_action_does_not_break_the_next_cast(
    hass, wands, cast, calls, setup_book, caplog
):
    await setup_book(
        {"spells": ["nox"], "actions": [{"action": "missing.service"}]},
        {"spells": ["lumos"], "actions": [run()]},
    )
    await cast(wands[0].entity_id, "nox")
    assert "nox failed" in caplog.text
    await cast(wands[0].entity_id, "lumos")
    assert len(calls) == 1
