"""Tests for the erosion half of core.worn -- PLAN-ARMOR.md phase 4.

Phase 4 landed as code with no test pinning it (the plan's own
"Phase 4's test suite is pending"); this file is that suite, plus the
``fire-trap-erodes-armour`` regression PLAN-MKOBJ.md's Definition of
Done names (before ``Item`` grew its erosion fields the fire trap hit
``AttributeError`` on a hero in worn armour).

What is under test, in C's order:

- the material predicates (obj.h + mkobj.c ``is_flammable`` /
  ``is_rustprone`` / ``is_crackable`` / ``is_rottable`` /
  ``is_corrodeable`` / ``is_damageable``) over REAL table rows;
- ``erosion_matters`` (objnam.c) and ``obj_erode_type`` (do_wear.c);
- ``erode_obj`` (the hero-facing subset of trap.c): the ``oeroded`` /
  ``oeroded2`` counters, the message ladder (plain / further /
  completely), the grease protection with its 1/2 wear-off, the blessed
  1/4 resistance, ``oerodeproof``, and the ``EF_DESTROY`` destruction
  (the worn slot is cleared and the item leaves the world);
- the two live call sites: ``burnarmor`` (trap.c, the fire trap and
  every other fire hit) and ``erode_armor`` (uhitm.c, the AD_RUST /
  AD_CORRODE / AD_ROT handlers -- its second argument is the ERODE_*
  type, not a damage amount);
- the destroy-armour scroll's two entry points ``disintegrate_arm`` /
  ``destroy_arm`` (do_wear.c).

The AC effect is free and gets its own assertion: ``arm_bonus`` reads
``greatest_erosion`` and ``worn.uac`` is computed on every query, so an
eroded suit lowers the hero's AC with no cache to invalidate.
"""

from __future__ import annotations

import itertools

from core.mkobj import may_generate_eroded, mkobj_erosions
from core.objects import OBJECTS, ObjClass, ObjType, W_ARM, W_ARMC, W_ARMH
from core.types import Item, ObjectType, Trap, TrapType
from core.worn import (
    EF_DESTROY,
    EF_GREASE,
    EF_NONE,
    EF_VERBOSE,
    ER_DAMAGED,
    ER_DESTROYED,
    ER_GREASED,
    ER_NOTHING,
    ERODE_BURN,
    ERODE_CORRODE,
    ERODE_CRACK,
    ERODE_ROT,
    ERODE_RUST,
    MAX_ERODE,
    arm_bonus,
    burnarmor,
    destroy_arm,
    disintegrate_arm,
    erode_armor,
    erode_obj,
    erosion_matters,
    is_corrodeable,
    is_crackable,
    is_damageable,
    is_flammable,
    is_rottable,
    is_rustprone,
    obj_erode_type,
    uac,
)
from core.traps import TRAP_EFFECTS, check_traps
from core.rules import run_effects
from conftest import SeqRng, make_hero, make_world

_ids = itertools.count()

_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.POTION): ObjectType.POTION,
    int(ObjClass.SCROLL): ObjectType.SCROLL,
    int(ObjClass.BALL): ObjectType.TOOL,
    int(ObjClass.TOOL): ObjectType.TOOL,
}


def _item(otyp: ObjType, owornmask: int = 0, name=None, **kw) -> Item:
    """A runtime Item with the fine identity of table row `otyp`."""
    row = OBJECTS[otyp.value]
    return Item(
        id=f"it_{next(_ids)}",
        otype=_COARSE[int(row.oclass)],
        name=name if name is not None else str(row.name),
        otyp=otyp.value,
        oclass=int(row.oclass),
        owornmask=owornmask,
        **kw,
    )


def _add(w, mon, item) -> Item:
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    return item


def _messages(events):
    return [e.text for e in events if hasattr(e, "text")]


# ------------------------------------------------------------
# the material predicates (obj.h + mkobj.c)
# ------------------------------------------------------------


def test_material_predicates_against_real_rows():
    """objclass.h 200-212 + mkobj.c 2285/2304: rust is IRON-only,
    corrosion IRON or COPPER, cracking GLASS *armour*, and flammable /
    rottable are "material <= WOOD and not LIQUID" (flammable also takes
    PLASTIC and exempts candles, FIRE_RES gear and WAN_FIRE; rottable
    also takes DRAGON_HIDE).  is_damageable is their disjunction.
    """
    leather = _item(ObjType.LEATHER_ARMOR)
    assert is_flammable(leather) and is_rottable(leather)
    assert not is_rustprone(leather)
    assert not is_corrodeable(leather)
    assert not is_crackable(leather)
    assert is_damageable(leather)

    mail = _item(ObjType.CHAIN_MAIL)  # IRON
    assert is_rustprone(mail) and is_corrodeable(mail)
    assert not is_flammable(mail)
    assert not is_rottable(mail)
    assert not is_crackable(mail)
    assert is_damageable(mail)

    crystal = _item(ObjType.CRYSTAL_PLATE_MAIL)  # GLASS armour
    assert is_crackable(crystal)
    assert not is_rustprone(crystal)
    assert not is_corrodeable(crystal)
    assert not is_flammable(crystal)
    assert is_damageable(crystal)

    robe = _item(ObjType.ROBE)  # CLOTH
    assert is_flammable(robe) and is_rottable(robe)


def test_erosion_matters_only_for_weapon_and_armor():
    """objnam.c 1195: ARMOR, WEAPON, BALL and CHAIN always matter; a
    TOOL only when it is a weptool (`is_weptool`, i.e. a pick / axe like
    the dwarvish mattock); every other class -- potions, scrolls, food
    -- never erodes at all, which is what keeps erode_obj silent for
    them (its `!erosion_matters(otmp)` arm comes before every message).
    """
    assert erosion_matters(_item(ObjType.LEATHER_ARMOR))
    assert erosion_matters(_item(ObjType.SHORT_SWORD))
    # a potion / a scroll / food never erodes (C: objnam.c erosion_matters)
    assert not erosion_matters(_item(ObjType.POT_OIL))
    assert not erosion_matters(_item(ObjType.SCR_TELEPORTATION))


def test_obj_erode_type_priority():
    """do_wear.c 3260: burn, rust, crack, rot, corrode -- in that order,
    first match wins (so a wooden item is BURN, never ROT), and
    ERODE_NONE when nothing matches.  destroy_arm and the passive acid
    attack both feed this answer straight into erode_obj."""
    # C's do_wear.c priority order is burn, rust, crack, rot, corrode
    assert obj_erode_type(_item(ObjType.LEATHER_ARMOR)) == ERODE_BURN
    assert obj_erode_type(_item(ObjType.CHAIN_MAIL)) == ERODE_RUST
    assert obj_erode_type(_item(ObjType.CRYSTAL_PLATE_MAIL)) == ERODE_CRACK


# ------------------------------------------------------------
# erode_obj: the counters and the message ladder
# ------------------------------------------------------------


def test_erode_obj_counts_and_messages():
    """trap.c 203-353, the whole erode_obj ladder in C's order: the
    `type` switch only picks `vulnerable` / the counter / the wording
    arrays (action / msg / bythe); then grease, `erosion_matters`, the
    proof+resistance gates, and only then the three-way damage roll --
    `erosion < MAX_ERODE` (the adverb is "" / " further" / " completely"
    off the counter, and the counter ticks before the return), the
    EF_DESTROY arm at MAX_ERODE, and the silent "already completely
    rusted" arm behind EF_VERBOSE.
    """
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    assert arm_bonus(mail) == 5
    assert uac(w, hero) == 0  # base 5 - 5

    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_VERBOSE, SeqRng())
    assert code == ER_DAMAGED
    assert _messages(ev) == ["Your chain mail rusts!"]
    assert mail.oeroded == 1
    assert arm_bonus(mail) == 4  # the AC follows for free

    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_VERBOSE, SeqRng())
    assert _messages(ev) == ["Your chain mail rusts further!"]
    assert mail.oeroded == 2

    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_VERBOSE, SeqRng())
    assert _messages(ev) == ["Your chain mail rusts completely!"]
    assert mail.oeroded == MAX_ERODE
    assert arm_bonus(mail) == 2

    # at MAX_ERODE without EF_DESTROY nothing more happens; only a
    # verbose call says so (C: the "looks completely rusted" line)
    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_NONE, SeqRng())
    assert (ev, code) == ([], ER_NOTHING)
    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_VERBOSE, SeqRng())
    assert code == ER_NOTHING
    assert _messages(ev) == ["Your chain mail looks completely rusted."]


def test_erode_obj_secondary_counter():
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    ev, code = erode_obj(w, mail, None, ERODE_CORRODE, EF_VERBOSE, SeqRng())
    assert code == ER_DAMAGED
    assert _messages(ev) == ["Your chain mail corrodes!"]
    assert (mail.oeroded, mail.oeroded2) == (0, 1)  # the SECOND counter
    # C: ARM_BONUS subtracts greatest_erosion(), the MAX of the two
    # counters (hack.h 1543, obj.h 126), so corrosion costs AC exactly
    # like rust does
    assert arm_bonus(mail) == 4
    # rot is secondary too
    robe = _add(w, hero, _item(ObjType.ROBE, owornmask=W_ARMC))
    ev, code = erode_obj(w, robe, None, ERODE_ROT, EF_VERBOSE, SeqRng())
    assert _messages(ev) == ["Your robe rots!"]
    assert (robe.oeroded, robe.oeroded2) == (0, 1)


def test_erode_obj_destroys_at_max():
    """The EF_DESTROY arm (trap.c 301-341): it only fires at
    `erosion == MAX_ERODE`, says `<action> away!` (or "shatters!" for
    the crackers / ERODE_CRACK case), unwears the item
    (`remove_worn_item`, so the slot empties) and `delobj`s it.  With
    EF_DESTROY absent the same item falls into the
    "looks completely ..." arm instead and survives.
    """
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    mail.oeroded = MAX_ERODE
    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_DESTROY, SeqRng())
    assert code == ER_DESTROYED
    assert _messages(ev) == ["Your chain mail rusts away!"]
    assert mail.id not in w.items
    assert mail not in hero.inventory
    assert mail.owornmask == 0
    assert uac(w, hero) == 5  # nothing worn any more

    # crystal armour SHATTERS instead (C: the crackers branch)
    crystal = _add(w, hero, _item(ObjType.CRYSTAL_PLATE_MAIL, owornmask=W_ARM))
    crystal.oeroded = MAX_ERODE
    ev, code = erode_obj(w, crystal, None, ERODE_CRACK, EF_DESTROY, SeqRng())
    assert code == ER_DESTROYED
    assert _messages(ev) == ["Your crystal plate mail shatters!"]
    assert crystal.id not in w.items


def test_erode_obj_grease_protection():
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM, greased=True))
    # the grease protects (C: grease_protect, trap.c 360) and its 1/2
    # wear-off roll `if (!rn2(2))` carries it away: rn2(2) == 1 keeps it.
    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_GREASE, SeqRng(1))
    assert code == ER_GREASED
    assert _messages(ev) == ["Your chain mail is protected by the layer of grease!"]
    assert mail.greased is True
    assert mail.oeroded == 0
    # ...and this time rn2(2) == 0, so the grease dissolves (ER_GREASED
    # either way -- the caller only learns that the grease helped)
    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_GREASE, SeqRng(0))
    assert code == ER_GREASED
    assert _messages(ev) == [
        "Your chain mail is protected by the layer of grease!",
        "The grease dissolves.",
    ]
    assert mail.greased is False


def test_erode_obj_blessed_resistance():
    # C: the blessed 1/4 resistance (`otmp->blessed && !rnl(4)`, trap.c
    # 257; rnl is plain rn2 at zero Luck) -> exactly one draw, and only
    # for an object that is blessed
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM, blessed=True))
    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_VERBOSE, SeqRng(0))
    assert code == ER_NOTHING
    assert _messages(ev) == [
        "Somehow, your chain mail is not affected by the oxidation."
    ]
    assert mail.oeroded == 0
    # a non-resisting roll erodes as usual
    ev, code = erode_obj(w, mail, None, ERODE_RUST, EF_VERBOSE, SeqRng(1))
    assert code == ER_DAMAGED
    assert mail.oeroded == 1


def test_erode_obj_oerodeproof_and_non_erodeable():
    """A proof suit resists its erosion, and the two "not affected" lines.

    C has TWO of them (trap.c 251-276).  The plain
    ``... is not affected by oxidation.`` branch needs ``!vulnerable ||
    (oerodeproof && rknown)`` and prints only with EF_VERBOSE; an item
    that is merely oerodeproof, whose rustproofing the hero has not yet
    learned, takes the hedged ``Somehow, ... is not affected by the
    oxidation.`` branch and sets ``rknown``.  ``rknown`` (obj.h 114) is
    not one of the port's Item fields, so the proof column is treated
    as already known: the plain line on the first hit, and the
    EF_VERBOSE half of the gate keeps later hits quiet.
    """
    w = make_world()
    hero = w.hero
    proof = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM, oerodeproof=True))
    ev, code = erode_obj(w, proof, None, ERODE_RUST, EF_VERBOSE, SeqRng())
    assert code == ER_NOTHING
    assert proof.oeroded == 0
    assert _messages(ev) == ["Your chain mail is not affected by oxidation."]
    # silent without EF_VERBOSE (C: the `print` half of the gate)
    assert erode_obj(w, proof, None, ERODE_RUST, EF_NONE, SeqRng()) == (
        [],
        ER_NOTHING,
    )

    # a potion is not erodeable at all
    potion = _add(w, hero, _item(ObjType.POT_OIL))
    ev, code = erode_obj(w, potion, None, ERODE_BURN, EF_VERBOSE, SeqRng())
    assert (ev, code) == ([], ER_NOTHING)

    # a non-vulnerable item under an explicit (verbose) call says so
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    ev, code = erode_obj(w, mail, None, ERODE_BURN, EF_VERBOSE, SeqRng())
    assert code == ER_NOTHING
    assert _messages(ev) == ["Your chain mail is not affected by heat."]


def test_erode_obj_invalid_type_raises():
    """C's `default:` arm calls impossible("Invalid erosion type in
    erode_obj") and returns ER_NOTHING (trap.c 234-236); the port's
    impossible() is a raise, so an unknown type cannot be swallowed."""
    w = make_world()
    mail = _add(w, w.hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    try:
        erode_obj(w, mail, None, 99, EF_NONE, SeqRng())
    except ValueError:
        pass
    else:  # pragma: no cover - the raise IS the assertion
        raise AssertionError("erode_obj accepted an invalid erosion type")


def test_mkobj_erosions_generates_the_proof_flag():
    """C: mkobj_erosions (mkobj.c 196) -- the erodeproof roll
    (rn2(100) == 0) sets Item.oerodeproof and skips the two EROSION
    rolls, but not the greasing roll, which sits outside the if/else:
    a proof item can still generate greased.  Draws, in C's order:
    rn2(100), [rn2(80) + the `do ... while (oeroded < 3 && !rn2(9))`
    loop], rn2(80), rn2(1000).

    may_generate_eroded (mkobj.c 177) is the gate in front of all of
    that: it refuses a proof item, an item whose class / material cannot
    erode (`erosion_matters` / `is_damageable`), the two body-part tools
    (WORM_TOOTH / UNICORN_HORN) and an artifact (no artifacts here);
    C's initial-inventory gate is the one named skip.
    """
    w = make_world()
    mail = _add(w, w.hero, _item(ObjType.CHAIN_MAIL))
    assert may_generate_eroded(mail)
    # rn2(100) == 0 -> proof; then the grease roll (1 in 1000) says no
    mkobj_erosions(w, SeqRng(0, 7), mail)
    assert mail.oerodeproof is True
    assert mail.oeroded == 0 and mail.greased is False

    # the ordinary path: rn2(100) 50 -> no proof; rn2(80) 0 -> the
    # flammability roll fires; the loop's rn2(9) 0 keeps it going and
    # the next rn2(9) 1 stops it at two; the second rn2(80) 20 is not a
    # rot/corrode hit; the grease roll 7 is not a hit either
    w2 = make_world()
    leather = _add(w2, w2.hero, _item(ObjType.LEATHER_ARMOR))
    mkobj_erosions(w2, SeqRng(50, 80, 9, 1, 500, 7), leather)
    assert leather.oerodeproof is False
    assert leather.oeroded == 2
    assert leather.greased is False

    # non-erodable classes take no rolls at all
    potion = _add(w2, w2.hero, _item(ObjType.POT_OIL))
    assert not may_generate_eroded(potion)
    mkobj_erosions(w2, SeqRng(), potion)
    assert potion.oeroded == 0


def test_mkobj_erosions_proof_item_still_rolls_the_grease():
    """C 202-220: the greasing roll (rn2(1000)) sits OUTSIDE the
    if/else, so a proof item can still generate greased.  The two
    presets are the whole stream: rn2(100) 0 (the proof) and rn2(1000)
    0 (greased) -- the old early `return` stopped after the first."""
    w = make_world()
    mail = _add(w, w.hero, _item(ObjType.CHAIN_MAIL))
    mkobj_erosions(w, SeqRng(0, 0), mail)
    assert mail.oerodeproof is True and mail.greased is True
    assert (mail.oeroded, mail.oeroded2) == (0, 0)


def test_mkobj_erosions_arm_one_burns_rusts_or_cracks():
    """C: mkobj_erosions 205-210 -- the first rn2(80) arms the `oeroded`
    counter when the item is flammable, rustprone or crackable.  Each
    fixture isolates ONE disjunct: leather (flammable), chain mail
    (rustprone), crystal plate mail (crackable).  Draws: rn2(100) 50
    (no proof), rn2(80) 0 (the hit), the loop's rn2(9) 1 (stop at 1),
    the second rn2(80) 40 (no rot arm), rn2(1000) 7 (no grease)."""
    for otyp in (
        ObjType.LEATHER_ARMOR,
        ObjType.CHAIN_MAIL,
        ObjType.CRYSTAL_PLATE_MAIL,
    ):
        w = make_world()
        item = _add(w, w.hero, _item(otyp))
        mkobj_erosions(w, SeqRng(50, 0, 1, 40, 7), item)
        assert (item.oeroded, item.oeroded2) == (1, 0), otyp
        assert item.oerodeproof is False and item.greased is False


def test_mkobj_erosions_arm_two_rots_or_corrodes():
    """C: mkobj_erosions 211-215 -- the SECOND rn2(80) arms `oeroded2`
    when the item is rottable (leather) or corrodeable (iron).  The
    leather pin's first roll (40) misses, so `oeroded` stays 0: the two
    counters are independent.  A chain mail is NOT rottable, so its pin
    is the is_corrodeable term's own tripwire."""
    w = make_world()
    leather = _add(w, w.hero, _item(ObjType.LEATHER_ARMOR))
    mkobj_erosions(w, SeqRng(50, 40, 0, 0, 1, 7), leather)
    assert (leather.oeroded, leather.oeroded2) == (0, 2)
    mail = _add(w, w.hero, _item(ObjType.CHAIN_MAIL))
    mkobj_erosions(w, SeqRng(50, 40, 0, 1, 7), mail)
    assert (mail.oeroded, mail.oeroded2) == (0, 1)


def test_mkobj_erosions_stops_the_counter_at_the_cap():
    """C's `do { counter++ } while (counter < 3 && !rn2(9))`: the rn2(9)
    is SHORT-CIRCUITED at MAX_ERODE, so the stream carries exactly TWO
    rn2(9) draws for a counter that reaches 3 (a third would eat the
    later preset and raise)."""
    w = make_world()
    item = _add(w, w.hero, _item(ObjType.LEATHER_ARMOR))
    mkobj_erosions(w, SeqRng(50, 0, 0, 0, 40, 7), item)
    assert (item.oeroded, item.oeroded2) == (3, 0)


def test_may_generate_eroded_c_refusals():
    """C: may_generate_eroded 177-192 -- the proof refusal (183), the two
    body-part tools (186-187) and the class / material gate
    (erosion_matters / is_damageable: the BALL class counts -- C's
    erosion_matters names WEAPON / ARMOR / BALL / CHAIN).

    A MASKED GATE (recorded, Wave 148): a worm tooth (a BONE weapon) and
    a unicorn horn (a BONE weptool) are both refused by is_damageable
    FIRST -- BONE is above WOOD in the material order, so is_flammable /
    is_rottable both answer false (mkobj.c 2300 / 2308).  The 186-187
    gate is kept for C's shape; its mutation is masked, which the pins
    below document rather than detect."""
    assert may_generate_eroded(_item(ObjType.CHAIN_MAIL))
    assert not may_generate_eroded(_item(ObjType.CHAIN_MAIL, oerodeproof=True))
    assert not may_generate_eroded(_item(ObjType.WORM_TOOTH))
    assert not may_generate_eroded(_item(ObjType.UNICORN_HORN))
    assert not may_generate_eroded(_item(ObjType.POT_OIL))
    assert may_generate_eroded(_item(ObjType.HEAVY_IRON_BALL))
    # a refused item spends NO draw (the empty SeqRng is the tripwire)
    w = make_world()
    mkobj_erosions(w, SeqRng(), _item(ObjType.WORM_TOOTH))


# ------------------------------------------------------------
# the two live call sites
# ------------------------------------------------------------


def test_erode_armor_picks_a_worn_piece():
    """C: erode_armor(mdef, hurt) (uhitm.c 126) -- `hurt` IS the ERODE_*
    type the attack handler passes (AD_RUST -> ERODE_RUST, AD_CORRODE ->
    ERODE_CORRODE, AD_ROT -> ERODE_ROT), not an amount of damage.  The
    `switch (rn2(5))` picks the slot: 0 helmet,
    1 cloak/suit/shirt (the torso tier, tried in that order), 2 shield,
    3 gloves, 4 boots.  Cases 0/2/3/4 `continue` when the slot is empty
    or the erode came back ER_NOTHING, so the attack keeps hunting; the
    torso case always breaks and always erodes with EF_VERBOSE.
    """
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    # rn2(5) == 1 (the torso tier): no cloak, no shirt -> the suit
    ev = erode_armor(w, hero, ERODE_RUST, SeqRng(1))
    assert _messages(ev) == ["Your chain mail rusts!"]
    assert mail.oeroded == 1

    # a carrier with nothing worn gets no events at all (C would spin
    # in its `while (1)`: every branch continues)
    bare = make_world()
    assert erode_armor(bare, bare.hero, ERODE_RUST, SeqRng()) == []


def test_burnarmor_picks_a_worn_piece():
    """C: burnarmor(victim) (trap.c 88) -- a wet towel dries first
    (rn2(spe + 1)), then the `switch (rn2(5))` picks the slot: 0
    helmet, 1 cloak/suit/shirt, 2 shield, 3 gloves, 4 boots.  Every
    pick is `erode_obj(piece, ostr, ERODE_BURN, EF_GREASE)` with a
    fixed alternate name ("wooden shield", "gloves", "boots",
    "<material> <helm/hat>", the cloak/suit simple name).  The torso
    tier is the one that returns TRUE; the other four `continue` while
    the erode came back FALSE (ER_NOTHING).
    """
    w = make_world()
    hero = w.hero
    leather = _add(w, hero, _item(ObjType.LEATHER_ARMOR, owornmask=W_ARM))
    ev, hit = burnarmor(w, hero, SeqRng(1))  # rn2(5) == 1 -> the torso tier
    assert hit  # the torso tier returns TRUE (Wave 223's (events, hit))
    assert _messages(ev) == ["Your leather armor smoulders!"]
    assert leather.oeroded == 1


def test_fire_trap_erodes_the_worn_armour():
    """The PLAN-MKOBJ.md DoD regression: a fire trap on a hero in worn
    armour erodes it.  This path used to raise ``AttributeError`` (Item
    had no ``oeroded`` / ``oerodeproof`` -- PLAN-MKOBJ §2's live defect)."""
    w = make_world()
    hero = w.hero
    leather = _add(w, hero, _item(ObjType.LEATHER_ARMOR, owornmask=W_ARM))
    # the trap effect directly: C's dofiretrap (trap.c 4241) burns the
    # hero for d(2, 4) and then runs `burnarmor(&gy.youmonst) ||
    # rn2(3)` (4309), so the armour is scorched on every firing.  The
    # presets are the damage draw and then 1s, i.e. rn2(5) == 1 = the
    # torso tier (conftest's SeqRng is 0-based); the spare 1s are only
    # there so the pick cannot run off the end of the list.
    ev = _drive_trap_effect(
        w, TRAP_EFFECTS[TrapType.FIRE_TRAP], _fire_trap(), "player", SeqRng(3, 1, 1, 1)
    )
    assert any("fire trap" in text for text in _messages(ev))
    assert any("smoulders" in text for text in _messages(ev))
    assert leather.oeroded == 1

    # ...and through the whole trigger path (the port's lead-in roll,
    # then the damage and the 1s of the torso tier, as above)
    w2 = make_world()
    hero2 = w2.hero
    cloak = _add(w2, hero2, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    trap = _fire_trap()
    w2.traps[trap.id] = trap
    rng2 = SeqRng(30, 4, 1, 1, 1, 1)
    _, ev = run_effects(w2, check_traps(w2, "player", rng2), rng2)
    assert any("smoulders" in text for text in _messages(ev))
    assert cloak.oeroded == 1


def _drive_trap_effect(w, effect, trap, actor_id, rng):
    """PLAN-TRAP-PURE.md: the TRAP_EFFECTS entries are effect-yielding
    generators now -- ``core.rules.run_effects`` pumps their batches
    through the choke points (the same rng object drives both sides)."""
    _, events = run_effects(w, effect(w, trap, actor_id, rng), rng)
    return events


def _fire_trap() -> Trap:
    return Trap(id="trap_fire", trap_type=TrapType.FIRE_TRAP, pos=(6, 4))


# ------------------------------------------------------------
# the destroy-armour scroll's two entry points
# ------------------------------------------------------------


def test_disintegrate_arm_takes_the_first_piece_in_c_order():
    """C: disintegrate_arm(atmp) (do_wear.c 3201) -- the destroy-armour
    scroll's arm.  The candidates are tried in one fixed order (cloak,
    suit, shirt, helmet, gloves, boots, shield) and only the first live
    one goes; the chain is guarded by `resistedc` / `resistedsuit`, so a
    resisting cloak also saves the suit and shirt under it, and the
    return is 1 on a hit or 0 when nothing was worn.

    Each candidate first passes `maybe_destroy_armor`'s
    `obj_resists(armor, 0, 90)` (zap.c 1472): ordinary objects never
    resist (`chance < ochance` with ochance 0 is impossible), only
    artifacts do, at 90%.  pyhack has no artifacts, so the port takes no
    draw at all -- hence the empty SeqRng here.

    The wording is the port's item name; C uses cloak_simple_name /
    suit_simple_name in these two lines ("Your cloak ...", "Your mail
    ...", objnam.c 5505/5526), a naming helper, not a rule.
    """
    w = make_world()
    hero = w.hero
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    suit = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    ev = disintegrate_arm(w, "player", SeqRng())
    # C's order is cloak, suit, shirt, helmet, gloves, boots, shield
    assert _messages(ev) == ["Your leather cloak crumbles and turns to dust!"]
    assert cloak.id not in w.items
    assert suit.id in w.items
    assert suit.owornmask == W_ARM  # untouched

    # with no cloak, the suit goes next
    ev = disintegrate_arm(w, "player", SeqRng())
    assert _messages(ev) == ["Your chain mail turns to dust and falls to the floor!"]
    assert suit.id not in w.items

    # nothing worn -> C's 0 (an empty event list)
    assert disintegrate_arm(w, "player", SeqRng()) == []


def test_destroy_arm_erodes_and_stops_at_destruction():
    """C: destroy_arm() (do_wear.c 3278) gathers the worn armour into a
    pool in a fixed order -- suit, cloak, helmet, shield, gloves, boots,
    shirt -- and hits it `rn2(4) + 1` times, each hit picking
    `armors[rn2(idx)]`.  A piece is eroded only when `erosion_matters &&
    is_damageable && !oerodeproof` and `obj_erode_type` finds a type
    (so a non-erodeable piece just soaks up a hit), the call is
    `erode_obj(piece, xname(piece), erosion, EF_PAY|EF_DESTROY)`, and a
    destroyed piece ends the loop early.
    """
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    mail.oeroded = MAX_ERODE  # one more rust destroys it
    # hits = rn2(4) + 1 = 4, and the one-piece pool is always index 0 --
    # the first hit destroys the suit, so the loop breaks there
    ev = destroy_arm(w, "player", SeqRng(3, 0))
    assert _messages(ev) == ["Your chain mail rusts away!"]
    assert mail.id not in w.items

    # nothing worn -> no events.  (C draws the `hits = rn2(4) + 1` in
    # its declaration before the `if (!idx) return 0`, so the spare
    # value is there in case the port keeps that order.)
    bare = make_world()
    assert destroy_arm(bare, "player", SeqRng(0)) == []
    # a helmet-only hero takes a hit on the helmet: iron, so the type is
    # ERODE_RUST, one hit (rn2(4) == 0) and nothing is destroyed yet
    w2 = make_world(hero=make_hero())
    helm = _add(w2, w2.hero, _item(ObjType.HELMET, owornmask=W_ARMH))
    ev = destroy_arm(w2, "player", SeqRng(0, 0))
    assert _messages(ev) == ["Your helmet rusts!"]
    assert helm.oeroded == 1
