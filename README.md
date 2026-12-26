# Spellbook

A Home Assistant integration that lets you choose what happens when a Magic Caster Wand casts a spell. No automations to write: pick a spell, pick an action, save.

- **Every spell in one list.** Add, change or delete them under **Settings → Devices & services → Spellbook**.
- **Any action.** Lights, plugs, scenes, scripts, sounds: it uses Home Assistant's own action picker.
- **Any wand, or only some.**
- **Quiet mode.** One switch stops all spells from doing anything, for example at night or during a game.

## What you need

- Home Assistant 2026.10 or newer
- The [Magic Caster Wand integration](https://github.com/eigger/hass-magic-caster-wand), with your wands added and Spell Tracking on

## Install

1. In HACS, open **⋮ → Custom repositories**, add `https://github.com/HomeAssDonkey/ha-spellbook` and choose the type **Integration**.
2. Download **Spellbook**, then restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and choose **Spellbook**.

## Add a spell

Open Spellbook and click **Add spell**:

| Field | What it does |
|---|---|
| **Spells** | Any of these spells runs the actions. |
| **Wands** | Only these wands count. Leave it empty for any wand. |
| **Actions** | What happens. To run something only sometimes, make the first action a condition. |
| **Name** | The name in the list. Leave it empty to use the spells. |

If a spell is in two entries, both run. A cast is ignored while the same entry is still running.

### Run an automation

A long effect can stay in its own automation:

1. Turn the automation **off**, so it can't start by itself.
2. Add the spell with the action **Automation: Trigger**, and choose that automation.

The automation now runs only through Spellbook, so quiet mode stops it too. It is started without its trigger, so its actions can't use `trigger` in templates.

### Several spells in one entry

Templates in the actions can use these:

| Variable | Example |
|---|---|
| `spell` | `the_force_spell` |
| `spell_name` | `The Force Spell` |
| `wand` | `event.wand_1_cast_result` |
| `wand_name` | `Wand 1` |

This entry has the spells Vermillious and Aguamenti, and gives each its own color:

```yaml
action: light.turn_on
target:
  entity_id: light.example
data:
  hs_color: "{{ {'vermillious': [0, 100], 'aguamenti': [240, 100]}[spell] }}"
```

## Quiet mode

While **Quiet mode** is on, casting a spell runs nothing. Actions that are already running finish. It stays on through a restart, and you can turn it on and off from a dashboard or an automation like any switch.

It covers only what Spellbook runs. An automation that listens to the wands by itself still runs.

This is an unofficial fan project. It isn't connected to the makers of the wands or the owners of the names.
