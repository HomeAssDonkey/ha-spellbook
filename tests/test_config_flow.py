"""The forms."""

from custom_components.spellbook.const import DOMAIN

from .conftest import run


async def test_add_the_book_once(hass):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert flow["type"] == "form"
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    again = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert again["reason"] == "single_instance_allowed"


async def test_add_change_and_delete_a_spell(hass, wands, cast, calls, setup_book):
    entry = await setup_book()
    manager = hass.config_entries.subentries

    flow = await manager.async_init(
        (entry.entry_id, "spell"), context={"source": "user"}
    )
    done = await manager.async_configure(
        flow["flow_id"],
        {
            "spells": ["lumos"],
            "wands": [wands[0].entity_id],
            "actions": [run(n=1)],
        },
    )
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Lumos"
    assert subentry.data["wands"] == [wands[0].id]
    await cast(wands[0].entity_id, "lumos")
    await cast(wands[1].entity_id, "lumos")
    assert [c.data["n"] for c in calls] == [1]

    flow = await manager.async_init(
        (entry.entry_id, "spell"),
        context={"source": "reconfigure", "subentry_id": subentry.subentry_id},
    )
    suggested = {
        str(key): (key.description or {}).get("suggested_value")
        for key in flow["data_schema"].schema
    }
    assert suggested["wands"] == [wands[0].entity_id]
    done = await manager.async_configure(
        flow["flow_id"],
        {"spells": ["nox"], "actions": [run(n=2)], "name": "Lights off"},
    )
    assert done["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Lights off"
    await cast(wands[1].entity_id, "lumos")
    await cast(wands[1].entity_id, "nox")
    assert [c.data["n"] for c in calls] == [1, 2]

    hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    await hass.async_block_till_done()
    await cast(wands[1].entity_id, "nox")
    assert len(calls) == 2


async def test_no_spell_is_chosen_beforehand(hass, setup_book):
    entry = await setup_book()
    flow = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "spell"), context={"source": "user"}
    )
    spells = next(key for key in flow["data_schema"].schema if key == "spells")
    assert spells.description["suggested_value"] == []


async def test_mistakes_are_shown(hass, setup_book):
    entry = await setup_book()
    manager = hass.config_entries.subentries
    flow = await manager.async_init(
        (entry.entry_id, "spell"), context={"source": "user"}
    )
    for user_input, errors in (
        ({"spells": [], "actions": [run()]}, {"spells": "no_spells"}),
        ({"spells": ["lumos"], "actions": []}, {"actions": "no_actions"}),
        ({"spells": ["lumos"], "actions": [{"x": 1}]}, {"actions": "bad_actions"}),
    ):
        flow = await manager.async_configure(flow["flow_id"], user_input)
        assert flow["errors"] == errors
    done = await manager.async_configure(
        flow["flow_id"],
        {"spells": ["lumos", "nox", "accio", "cantis"], "actions": [run()]},
    )
    assert done["title"] == "Lumos, Nox, Accio +1"
