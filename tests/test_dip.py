"""Tests for PLAN-ITEMS phase B (the dip / mix half, potion.c
1497-2792): mixtype / potion_dip / H2Opotion_dip / dodip / dip_into /
the alchemic blast.

Every pin cites its C span.  The arms that read un-ported machinery
(water_damage, poly_obj, fixup_oil, costly_alteration, hcolor, ...)
stay named skips -- the ledger rows in core/potions.py name them.
"""

import random

from core.objects import ObjType
from core.objects_defs import ObjClass
from core.potions import dodip, dip_into, mixtype, potion_dip
from core.types import Item, ObjectType
from conftest import SeqRng, make_hero, make_world


def _pot(id, otyp, quan=1, **kw):
    """A carried potion Item with a real table row."""
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    return Item(
        id=id,
        otype=ObjectType.POTION,
        name=row.name if row.name is not None else "potion",
        otyp=otyp,
        oclass=int(row.oclass),
        quan=quan,
        carrier="player",
        **kw,
    )


def _world_with(hero=None):
    w = make_world(hero=hero or make_hero(hp=25, max_hp=25))
    w.lev = 1
    return w


def _carry(w, item):
    w.items[item.id] = item
    w.hero.inventory.append(item)
    return item


# ------------------------------------------------------------
# mixtype (potion.c 2121-2209) -- the pure mix table
# ------------------------------------------------------------


def test_mixtype_healing_plus_speed_is_extra_healing():
    """C 2138-2140: POT_HEALING dipped in POT_SPEED -> POT_EXTRA_HEALING."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_HEALING),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_SPEED),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_EXTRA_HEALING)


def test_mixtype_healing_plus_gain_level_is_extra_healing():
    """C 2143-2148: the healing fall-through -- POT_HEALING +
    POT_GAIN_LEVEL -> POT_EXTRA_HEALING."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_HEALING),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_GAIN_LEVEL),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_EXTRA_HEALING)


def test_mixtype_extra_healing_plus_gain_level_is_full_healing():
    """C 2146-2147: POT_EXTRA_HEALING + POT_GAIN_LEVEL -> POT_FULL_HEALING."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_EXTRA_HEALING),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_GAIN_LEVEL),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_FULL_HEALING)


def test_mixtype_full_healing_plus_gain_level_is_gain_ability():
    """C 2148: POT_FULL_HEALING + POT_GAIN_LEVEL -> POT_GAIN_ABILITY."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_FULL_HEALING),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_GAIN_LEVEL),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_GAIN_ABILITY)


def test_mixtype_unicorn_horn_plus_sickness_is_fruit_juice():
    """C 2151-2154: UNICORN_HORN + POT_SICKNESS -> POT_FRUIT_JUICE."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.UNICORN_HORN),
        oclass=int(ObjClass.TOOL),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_SICKNESS),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_FRUIT_JUICE)


def test_mixtype_unicorn_horn_plus_confusion_is_water():
    """C 2155-2158: UNICORN_HORN + POT_CONFUSION -> POT_WATER."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.UNICORN_HORN),
        oclass=int(ObjClass.TOOL),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_CONFUSION),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_WATER)


def test_mixtype_amethyst_plus_booze_is_fruit_juice():
    """C 2161-2163: AMETHYST + POT_BOOZE -> POT_FRUIT_JUICE."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.AMETHYST),
        oclass=int(ObjClass.GEM),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_BOOZE),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_FRUIT_JUICE)


def test_mixtype_gain_level_plus_confusion_is_booze_or_enlightenment():
    """C 2165-2169: POT_GAIN_LEVEL + POT_CONFUSION -> rn2(3) ? BOOZE :
    ENLIGHTENMENT.  The pinned draw is 0 (booze)."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_GAIN_LEVEL),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_CONFUSION),
        oclass=int(ObjClass.POTION),
    )
    # C: rn2(3) ? BOOZE : ENLIGHTENMENT -- a truthy draw (1) is BOOZE,
    # the zero draw is ENLIGHTENMENT.  SeqRng returns the preset verbatim.
    assert mixtype(o1, o2, SeqRng(1)) == int(ObjType.POT_BOOZE)
    assert mixtype(o1, o2, SeqRng(0)) == int(ObjType.POT_ENLIGHTENMENT)


def test_mixtype_gain_level_plus_fruit_juice_is_see_invisible():
    """C 2176-2177: POT_GAIN_LEVEL + POT_FRUIT_JUICE -> POT_SEE_INVISIBLE."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_GAIN_LEVEL),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_FRUIT_JUICE),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_SEE_INVISIBLE)


def test_mixtype_enlightenment_plus_levitation_is_gain_level_or_nothing():
    """C 2194-2199: POT_ENLIGHTENMENT + POT_LEVITATION -> rn2(3) ?
    POT_GAIN_LEVEL : (fall through to STRANGE_OBJECT).  The pinned
    draw is 0 (gain level)."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_ENLIGHTENMENT),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_LEVITATION),
        oclass=int(ObjClass.POTION),
    )
    # C: rn2(3) truthy -> GAIN_LEVEL; the zero draw falls through to
    # STRANGE_OBJECT.  SeqRng returns the preset verbatim.
    assert mixtype(o1, o2, SeqRng(1)) == int(ObjType.POT_GAIN_LEVEL)
    # the fall-through arm: no gain level, nothing happens
    assert mixtype(o1, o2, SeqRng(0)) == int(ObjType.STRANGE_OBJECT)


def test_mixtype_enlightenment_plus_booze_is_confusion():
    """C 2202-2203: POT_ENLIGHTENMENT + POT_BOOZE -> POT_CONFUSION."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_ENLIGHTENMENT),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_BOOZE),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.POT_CONFUSION)


def test_mixtype_unknown_pair_is_strange_object():
    """C 2208: a pair with no mix rule returns STRANGE_OBJECT."""
    o1 = Item(
        id="a",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_SLEEPING),
        oclass=int(ObjClass.POTION),
    )
    o2 = Item(
        id="b",
        otype=ObjectType.POTION,
        name="p",
        otyp=int(ObjType.POT_PARALYSIS),
        oclass=int(ObjClass.POTION),
    )
    assert mixtype(o1, o2, random.Random(1)) == int(ObjType.STRANGE_OBJECT)


# ------------------------------------------------------------
# potion_dip (potion.c 2441-2792)
# ------------------------------------------------------------


def test_potion_dip_klein_bottle_refusal_spends_no_turn():
    """C 2448-2451: dipping a lone potion into itself is the Klein
    bottle refusal -- ECMD_OK (spent False), no turn."""
    w = _world_with()
    pot = _carry(w, _pot("pot_0", int(ObjType.POT_HEALING)))
    events, spent = potion_dip(w, w.hero, pot, pot, random.Random(1))
    assert spent is False
    assert any("Klein bottle" in e.text for e in events)
    assert "pot_0" in w.items  # nothing used up


def test_potion_dip_water_uncursed_is_a_noop_skip():
    """C 2460-2467 + H2Opotion_dip 1536-1546: an uncursed water potion's
    water_damage arm is a named skip -- the dip is a no-op (the potion
    is NOT poofed, nothing changes)."""
    w = _world_with()
    water = _carry(w, _pot("water", int(ObjType.POT_WATER)))
    dagger = _carry(
        w,
        Item(
            id="d",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=int(ObjType.DAGGER),
            oclass=int(ObjClass.WEAPON),
        ),
    )
    events, spent = potion_dip(w, w.hero, dagger, water, random.Random(1))
    assert spent is True
    assert "water" in w.items  # not poofed (the skip arm)
    assert not dagger.cursed and not dagger.blessed


def test_potion_dip_blessed_water_blesses_a_cursed_item():
    """C 1514-1518 + 2464-2466: blessed water + a cursed target ->
    uncurse; the water is poofed (res TRUE)."""
    w = _world_with()
    water = _carry(w, _pot("water", int(ObjType.POT_WATER), blessed=True))
    dagger = _carry(
        w,
        Item(
            id="d",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=int(ObjType.DAGGER),
            oclass=int(ObjClass.WEAPON),
            cursed=True,
        ),
    )
    events, spent = potion_dip(w, w.hero, dagger, water, random.Random(1))
    assert spent is True
    assert not dagger.cursed  # uncurse
    assert "water" not in w.items  # poofed


def test_potion_dip_cursed_water_curses_a_blessed_item():
    """C 1525-1529 + 2464-2466: cursed water + a blessed target ->
    unbless; the water is poofed."""
    w = _world_with()
    water = _carry(w, _pot("water", int(ObjType.POT_WATER), cursed=True))
    dagger = _carry(
        w,
        Item(
            id="d",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=int(ObjType.DAGGER),
            oclass=int(ObjClass.WEAPON),
            blessed=True,
        ),
    )
    events, spent = potion_dip(w, w.hero, dagger, water, random.Random(1))
    assert spent is True
    assert not dagger.blessed  # unbless
    assert "water" not in w.items  # poofed


def test_potion_dip_uncursed_water_on_uncursed_item_is_noop():
    """C 1519-1524 + 1530-1535: uncursed water + an uncursed, unblessed,
    uncursed target -> no func -> res FALSE (no poof)."""
    w = _world_with()
    water = _carry(w, _pot("water", int(ObjType.POT_WATER)))
    dagger = _carry(
        w,
        Item(
            id="d",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=int(ObjType.DAGGER),
            oclass=int(ObjClass.WEAPON),
        ),
    )
    events, spent = potion_dip(w, w.hero, dagger, water, random.Random(1))
    assert spent is True
    assert "water" in w.items  # not poofed (res FALSE)


def test_potion_dip_towel_soaks_water():
    """C 2608-2613: a towel dipped in water soaks it up -- the line +
    the water is poofed."""
    w = _world_with()
    water = _carry(w, _pot("water", int(ObjType.POT_WATER)))
    towel = _carry(
        w,
        Item(
            id="t",
            otype=ObjectType.POTION,
            name="towel",
            otyp=int(ObjType.TOWEL),
            oclass=int(ObjClass.TOOL),
        ),
    )
    events, spent = potion_dip(w, w.hero, towel, water, random.Random(1))
    assert spent is True
    assert any("soaks it up" in e.text for e in events)
    assert "water" not in w.items  # poofed


def test_potion_dip_lichen_corpse_acid():
    """C 2596-2606: acid + a lichen corpse -> the "turns red around the
    edges" line (the trycall half is a named skip)."""
    from core.monst_defs import PM_LICHEN

    w = _world_with()
    acid = _carry(w, _pot("acid", int(ObjType.POT_ACID)))
    corpse = _carry(
        w,
        Item(
            id="c",
            otype=ObjectType.FOOD,
            name="corpse",
            otyp=int(ObjType.CORPSE),
            oclass=int(ObjClass.FOOD),
            corpsenm=PM_LICHEN,
        ),
    )
    events, spent = potion_dip(w, w.hero, corpse, acid, random.Random(1))
    assert spent is True
    assert any("around the edges" in e.text for e in events)


def test_potion_dip_poison_coating():
    """C 2615-2626: a poisonable weapon + a sickness potion -> the
    coating forms, opoisoned set, the potion poofed."""
    w = _world_with()
    sickness = _carry(w, _pot("sick", int(ObjType.POT_SICKNESS)))
    shuriken = _carry(
        w,
        Item(
            id="s",
            otype=ObjectType.WEAPON,
            name="shuriken",
            otyp=int(ObjType.SHURIKEN),
            oclass=int(ObjClass.WEAPON),
        ),
    )
    events, spent = potion_dip(w, w.hero, shuriken, sickness, random.Random(1))
    assert spent is True
    assert shuriken.opoisoned
    assert any("coating" in e.text for e in events)
    assert "sick" not in w.items  # poofed


def test_potion_dip_poison_wears_off_with_healing():
    """C 2627-2635: a poisoned weapon + a healing potion -> the coating
    wears off, opoisoned cleared, the potion poofed."""
    w = _world_with()
    healing = _carry(w, _pot("heal", int(ObjType.POT_HEALING)))
    shuriken = _carry(
        w,
        Item(
            id="s",
            otype=ObjectType.WEAPON,
            name="shuriken",
            otyp=int(ObjType.SHURIKEN),
            oclass=int(ObjClass.WEAPON),
            opoisoned=True,
        ),
    )
    events, spent = potion_dip(w, w.hero, shuriken, healing, random.Random(1))
    assert spent is True
    assert not shuriken.opoisoned
    assert any("wears off" in e.text for e in events)


def test_potion_dip_oil_cursed_makes_glib():
    """C 2650-2653: a cursed oil potion -> the spill line +
    make_glib(Glib + d(2,10)); the potion is used up."""
    w = _world_with()
    oil = _carry(w, _pot("oil", int(ObjType.POT_OIL), cursed=True))
    dagger = _carry(
        w,
        Item(
            id="d",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=int(ObjType.DAGGER),
            oclass=int(ObjClass.WEAPON),
        ),
    )
    events, spent = potion_dip(w, w.hero, dagger, oil, random.Random(1))
    assert spent is True
    assert w.hero.glib >= 2  # d(2,10) >= 2
    assert any("oil" in e.text for e in events)
    assert "oil" not in w.items  # used up


def test_potion_dip_oil_on_rusty_metal_de_rusts():
    """C 2669-2680: oil + a rusty iron item -> the "less rusty" line +
    oeroded decremented + wisx (exercise A_WIS)."""
    w = _world_with()
    oil = _carry(w, _pot("oil", int(ObjType.POT_OIL)))
    # an iron weapon with erosion (rustprone + corrodeable)
    sword = _carry(
        w,
        Item(
            id="sw",
            otype=ObjectType.WEAPON,
            name="long sword",
            otyp=int(ObjType.LONG_SWORD),
            oclass=int(ObjClass.WEAPON),
            oeroded=1,
            oeroded2=1,
        ),
    )
    events, spent = potion_dip(w, w.hero, sword, oil, random.Random(1))
    assert spent is True
    assert sword.oeroded == 0
    assert sword.oeroded2 == 0
    assert any("less" in e.text for e in events)


def test_potion_dip_lamp_filled():
    """C 2689-2724: oil into an oil lamp -> the fill line + the lamp's
    age grows + spe set + the potion used up."""
    w = _world_with()
    oil = _carry(w, _pot("oil", int(ObjType.POT_OIL)))
    oil.age = 600  # a partly-used oil potion
    lamp = _carry(
        w,
        Item(
            id="l",
            otype=ObjectType.TOOL,
            name="oil lamp",
            otyp=int(ObjType.OIL_LAMP),
            oclass=int(ObjClass.TOOL),
            age=0,
        ),
    )
    events, spent = potion_dip(w, w.hero, lamp, oil, random.Random(1))
    assert spent is True
    assert lamp.spe == 1
    assert lamp.age == 4 * 600 // 2  # (4) * age / 2 (not diluted)
    assert any("fill" in e.text for e in events)
    assert "oil" not in w.items  # used up


def test_potion_dip_magic_lamp_becomes_oil_lamp():
    """C 2699-2703: oil into an uncharged magic lamp -> it becomes an
    oil lamp (otyp swap, age 0)."""
    w = _world_with()
    oil = _carry(w, _pot("oil", int(ObjType.POT_OIL)))
    lamp = _carry(
        w,
        Item(
            id="l",
            otype=ObjectType.TOOL,
            name="magic lamp",
            otyp=int(ObjType.MAGIC_LAMP),
            oclass=int(ObjClass.TOOL),
            spe=0,
        ),
    )
    events, spent = potion_dip(w, w.hero, lamp, oil, random.Random(1))
    assert spent is True
    assert lamp.otyp == int(ObjType.OIL_LAMP)
    assert lamp.spe == 1


def test_potion_dip_unicorn_horn_mix():
    """C 2727-2788: the unicorn horn dipped in a sickness potion -> the
    horn's mix arm (the potion becomes fruit juice, the costly_alteration
    + observe halves are named skips)."""
    w = _world_with()
    sickness = _carry(w, _pot("sick", int(ObjType.POT_SICKNESS)))
    horn = _carry(
        w,
        Item(
            id="h",
            otype=ObjectType.TOOL,
            name="unicorn horn",
            otyp=int(ObjType.UNICORN_HORN),
            oclass=int(ObjClass.TOOL),
        ),
    )
    events, spent = potion_dip(w, w.hero, horn, sickness, random.Random(1))
    assert spent is True
    # the potion (split off) became fruit juice
    assert sickness.otyp == int(ObjType.POT_FRUIT_JUICE) or any(
        it.otyp == int(ObjType.POT_FRUIT_JUICE) for it in w.items.values()
    )


def test_potion_dip_interesting_fallthrough():
    """C 2790-2791: a dip with no arm matching -> "Interesting..." """
    w = _world_with()
    water = _carry(w, _pot("water", int(ObjType.POT_WATER)))
    rock = _carry(
        w,
        Item(
            id="r",
            otype=ObjectType.BOULDER,
            name="rock",
            otyp=int(ObjType.ROCK),
            oclass=int(ObjClass.ROCK),
        ),
    )
    events, spent = potion_dip(w, w.hero, rock, water, random.Random(1))
    assert spent is True
    assert any("Interesting" in e.text for e in events)


def test_potion_dip_cursed_potion_explodes():
    """C 2416-2438 (dip_potion_explosion) + 2541: a CURSED potion in
    the mix branch always explodes (the cursed gate, 2419) -- the whole
    stack is used up (useupall) and the hero takes the alchemic blast
    damage.  The mix branch runs first (2503), so the dippee is a
    cursed potion and the target another potion."""
    w = _world_with(make_hero(hp=25, max_hp=25))
    cursed_pot = _carry(w, _pot("cp", int(ObjType.POT_HEALING), cursed=True))
    other = _carry(w, _pot("op", int(ObjType.POT_SICKNESS)))
    hp_before = w.hero.hp
    events, spent = potion_dip(w, w.hero, cursed_pot, other, random.Random(1))
    assert spent is True
    # the cursed potion exploded: the whole stack is gone
    assert "cp" not in w.items
    # the hero took damage (the alchemic blast, 2433-2434)
    assert w.hero.hp < hp_before
    assert any("explode" in e.text for e in events)


# ------------------------------------------------------------
# dodip / dip_into (potion.c 2266-2372 / 2378-2405)
# ------------------------------------------------------------


def test_dodip_missing_item():
    """C 2280-2281: a missing object is a refusal."""
    w = _world_with()
    events, spent = dodip(w, "player", "nope", "nope2", random.Random(1))
    assert spent is False
    assert any("such an item" in e.text for e in events)


def test_dip_into_rejects_non_potion():
    """C 2393-2394: dip_into's potion must be a POTION_CLASS object."""
    w = _world_with()
    _carry(
        w,
        Item(
            id="r",
            otype=ObjectType.BOULDER,
            name="rock",
            otyp=int(ObjType.ROCK),
            oclass=int(ObjClass.ROCK),
        ),
    )
    _carry(
        w,
        Item(
            id="d",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=int(ObjType.DAGGER),
            oclass=int(ObjClass.WEAPON),
        ),
    )
    assert "r" in w.items and "d" in w.items
    events, spent = dip_into(w, "player", "d", "r", random.Random(1))
    assert spent is False
    assert any("can't dip into that" in e.text for e in events)
