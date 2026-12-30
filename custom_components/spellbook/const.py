"""Constants for Spellbook."""

DOMAIN = "spellbook"

WAND_DOMAIN = "magic_caster_wand"
CAST_RESULT_SUFFIX = "_cast_result"
CAST_RECOGNIZED = "recognized"

SUBENTRY_SPELL = "spell"

CONF_SPELLS = "spells"
CONF_WANDS = "wands"
CONF_ACTIONS = "actions"

# The spells the Magic Caster Wand integration can recognize.
SPELLS = [
    "aberto",
    "accio",
    "aguamenti",
    "alohomora",
    "anteoculatia",
    "appare_vestigium",
    "arania_exumai",
    "ascendio",
    "bombarda",
    "brachiabindo",
    "calvorio",
    "cantis",
    "colloportus",
    "colloshoo",
    "colovaria",
    "confringo",
    "confundo",
    "densaugeo",
    "depulso",
    "descendo",
    "entomorphis",
    "evanesco",
    "everte_statum",
    "expecto_patronum",
    "expelliarmus",
    "expulso",
    "finestra",
    "finite",
    "flagrate",
    "flipendo",
    "fulgari",
    "glacius",
    "herbivicus",
    "immobulus",
    "impedimenta",
    "incarcerous",
    "incendio",
    "langlock",
    "locomotor",
    "lumos",
    "melefors",
    "meteolojinx",
    "mucus_ad_nauseum",
    "nox",
    "orchideous",
    "pestis_incendium",
    "petrificus_totalus",
    "piertotum_locomotor",
    "protego",
    "quietus",
    "reducto",
    "reparo",
    "revelio",
    "rictusempra",
    "riddikulus",
    "salvio_hexia",
    "scourgify",
    "silencio",
    "sonorus",
    "spongify",
    "stupefy",
    "the_cheering_charm",
    "the_force_spell",
    "the_hair_thickening_growing_charm",
    "the_hour_reversal_charm",
    "the_hour_reversal_reversal_charm",
    "the_pepper_breath_hex",
    "the_sleeping_charm",
    "the_stretching_jinx",
    "ventus",
    "verdimillious",
    "vermillious",
    "wingardium_leviosa",
]


def spell_key(spell: str) -> str:
    """Return the form used to compare spells: lower case with underscores."""
    return "_".join(spell.replace("_", " ").lower().split())


def spell_name(spell: str) -> str:
    """Return the form shown to people."""
    return spell_key(spell).replace("_", " ").title()
