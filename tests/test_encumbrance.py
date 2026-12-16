"""Tests for the weight / encumbrance group (PLAN-INVENT.md phase D).

C provenance (NetHack 5.0, local clone at ../NetHack): src/hack.c --
weight_cap (4295-4346), inv_weight (4351-4365), calc_capacity
(4372-4382), near_capacity (4384-4388), max_capacity (4390-4396);
include/weight.h (the WT_* / MAX_CARR_CAP constants); include/hack.h
456-464 (the UNENCUMBERED..OVERLOADED levels); src/botl.c 11-13
(enc_stat[], the status-line burden words).

The encumbrance level is computed, never cached (PLAN-INVENT decision
6): weight_cap reads rules.current_ability's table (STR / CON + the
worn ability-ring spe), inv_weight sums the pack's Item.owt (with the
coin ``(quan + 50) / 100`` and the rock-thrower boulder specials), and
calc_capacity maps the overage onto 0..5.

House conventions: the starting kit's weight is computed by the same
core.mkobj.weight() mksobj would use (worldgen._stamp_weights), so the
capacity arithmetic here is the REAL arithmetic, not a mock.
"""

from core.invent import (
    EXT_ENCUMBER,
    HVY_ENCUMBER,
    MAX_CARR_CAP,
    MOD_ENCUMBER,
    OVERLOADED,
    SLT_ENCUMBER,
    UNENCUMBERED,
    WT_HUMAN,
    WT_WEIGHTCAP_SPARE,
    WT_WEIGHTCAP_STRCON,
    calc_capacity,
    inv_weight,
    max_capacity,
    near_capacity,
    weight_cap,
)
from core.objects import ObjClass, ObjType, Prop, W_ARMF, W_RINGL
from core.types import (
    Item,
    ObjectType,
    you,
)
from conftest import make_hero, make_world


# a plain heavy lump of any class -- the otyp is irrelevant to the
# encumbrance arithmetic (only oclass COIN and the boulder exemption
# special-case), so the tests use a TOOL row as the generic weight
def _lump(w, item_id, owt, **kw):
    return _carry(w, item_id, 0, ObjClass.TOOL.value, owt, **kw)


def _carry(w, item_id, otyp, oclass, owt, **kw):
    """Put one carried item in the hero's pack (the test's fourth
    writer -- the same shape conftest.equip uses, without the worn
    bits)."""
    it = Item(
        id=item_id,
        otype=ObjectType.FOOD,
        name=item_id,
        otyp=otyp,
        oclass=oclass,
        owt=owt,
        carrier="player",
        **kw,
    )
    w.hero.inventory.append(it)
    w.items[it.id] = it
    return it


# ------------------------------------------------------------
# weight_cap (hack.c 4295-4346)
# ------------------------------------------------------------


def test_weight_cap_is_25_times_str_plus_con_plus_50():
    """The demo hero (STR 12, CON 12) caps at 25 * 24 + 50 = 650, the
    WT_WEIGHTCAP_STRCON / WT_WEIGHTCAP_SPARE arithmetic of hack.c
    4311-4312 -- under MAX_CARR_CAP, so no clamping."""
    w = make_world(hero=make_hero())
    assert weight_cap(w.hero) == WT_WEIGHTCAP_STRCON * 24 + WT_WEIGHTCAP_SPARE
    assert weight_cap(w.hero) == 650


def test_weight_cap_caps_at_max_carr_cap_without_levitation():
    """hack.c 4329-4330: a very strong hero's raw cap is clamped to
    MAX_CARR_CAP (1000) -- the ceiling that lets boulders be heavier."""
    w = make_world(hero=make_hero(ustr=40, ucon=40))
    # raw would be 25 * 80 + 50 = 2050
    assert weight_cap(w.hero) == MAX_CARR_CAP


def test_weight_cap_levitation_lifts_the_ceiling():
    """hack.c 4325-4327: the Levitation arm returns MAX_CARR_CAP --
    here (unlike the wounded-leg arm, which the demo cannot reach) the
    cap EXCEEDS it, so the clamp is lifted."""
    w = make_world(hero=make_hero(ustr=40, ucon=40))
    you(w.hero).intrinsics = {Prop.LEVITATION}
    assert weight_cap(w.hero) == WT_WEIGHTCAP_STRCON * 80 + WT_WEIGHTCAP_SPARE


def test_weight_cap_counts_a_worn_strength_ring():
    """The never-cached style (PLAN-INVENT decision 6): a worn ring of
    gain strength raises the cap for free -- the STR read is the
    computed ability, not the base (rules.current_ability's table)."""
    w = make_world(hero=make_hero())
    ring = _carry(
        w,
        "ring_str",
        ObjType.RIN_GAIN_STRENGTH.value,
        ObjClass.RING.value,
        10,
        spe=3,
    )
    ring.owornmask = W_RINGL
    # 25 * (12 + 3 + 12) + 50 = 725
    assert weight_cap(w.hero) == 725


# ------------------------------------------------------------
# inv_weight (hack.c 4351-4365)
# ------------------------------------------------------------


def test_inv_weight_is_the_pack_minus_the_cap():
    """hack.c 4351-4365: the sum of the pack's owt minus weight_cap;
    NEGATIVE below capacity.  The starting kit is hand-built (otyp 0,
    unstamped), so an empty pack is -650 for the demo hero."""
    w = make_world(hero=make_hero())
    assert inv_weight(w.hero) == -weight_cap(w.hero)


def test_inv_weight_counts_gold_as_quan_plus_50_over_100():
    """hack.c 4357-4358: a coin stack weighs (quan + 50) / 100, NOT
    its owt -- 250 pieces weigh 3 (the gold-weight special, mirrored
    in pickup's GOLD_WT)."""
    w = make_world(hero=make_hero())
    _carry(w, "gold", ObjType.GOLD_PIECE.value, ObjClass.COIN.value, 0, quan=250)
    # pack weight 3 - cap 650
    assert inv_weight(w.hero) == 3 - 650


def test_inv_weight_free_boulder_for_a_rock_thrower():
    """hack.c 4359-4360: a BOULDER in a throws_rocks actor's pack
    weighs NOTHING (the ammunition exemption).  The demo hero is human
    (never a rock-thrower), so the same boulder counts for him."""
    from dataclasses import replace

    from core.monst import MONS
    from core.monst_data import PM_NAMES
    from core.monst_defs import M2_ROCKTHROW

    w = make_world(hero=make_hero())
    _carry(w, "rock", ObjType.BOULDER.value, ObjClass.ROCK.value, 800)
    assert inv_weight(w.hero) == 800 - 650
    # a rock-thrower's form (the C's throws_rocks(youmonst.data) arm)
    # carries it free
    ettin = MONS[PM_NAMES.index("ettin")]
    w.hero.mdata = replace(ettin, mflags2=ettin.mflags2 | M2_ROCKTHROW)
    assert inv_weight(w.hero) == -650
    # the human hero's own form still counts it
    w.hero.mdata = MONS[PM_NAMES.index("human")]
    assert inv_weight(w.hero) == 800 - 650


# ------------------------------------------------------------
# calc_capacity / near_capacity (hack.c 4372-4388)
# ------------------------------------------------------------


def test_near_capacity_is_zero_below_capacity():
    """hack.c 4376-4377: the plan's exit -- an empty (or lightly
    loaded) pack is UNENCUMBERED; the starting kit weighs nothing, so
    near_capacity is 0."""
    w = make_world(hero=make_hero())
    assert near_capacity(w.hero) == UNENCUMBERED
    _lump(w, "feather", 1)
    assert near_capacity(w.hero) == UNENCUMBERED


def test_calc_capacity_projects_extra_weight():
    """hack.c 4372-4382: calc_capacity(xtra_wt) answers where a NEW
    object would land -- the pickup / throw capacity check.  Cap 650:
    an extra 651 pushes wt to 1, level = 1*2//650 + 1 = 1 (SLT)."""
    w = make_world(hero=make_hero())
    assert calc_capacity(w.hero, 650) == UNENCUMBERED
    assert calc_capacity(w.hero, 651) == SLT_ENCUMBER
    # three times the cap: wt 1950 -> (1950 * 2 // 650) + 1 = 7 -> 5
    assert calc_capacity(w.hero, 1950) == OVERLOADED
    # beyond that the min(cap, OVERLOADED) ceiling holds
    assert calc_capacity(w.hero, 100000) == OVERLOADED


def test_near_capacity_walks_the_ladder():
    """The exit condition: near_capacity climbs 1..5 as the floor is
    hoovered.  Over the cap of 650: wt 1 -> 1, wt 326 -> 2, wt 651 ->
    3, wt 976 -> 4, wt 1300+ -> 5 (the (wt * 2 // wc) + 1 curve,
    capped at OVERLOADED)."""
    w = make_world(hero=make_hero())
    _lump(w, "lump1", 651)
    assert near_capacity(w.hero) == SLT_ENCUMBER
    _lump(w, "lump2", 325)
    assert near_capacity(w.hero) == MOD_ENCUMBER
    _lump(w, "lump3", 325)
    assert near_capacity(w.hero) == HVY_ENCUMBER
    _lump(w, "lump4", 325)
    assert near_capacity(w.hero) == EXT_ENCUMBER
    _lump(w, "lump5", 325)
    assert near_capacity(w.hero) == OVERLOADED


# ------------------------------------------------------------
# max_capacity (hack.c 4390-4396)
# ------------------------------------------------------------


def test_max_capacity_is_weight_past_double():
    """hack.c 4390-4396: inv_weight() - 2 * weight_cap() -- negative
    while within double capacity; 0 exactly at double."""
    w = make_world(hero=make_hero())
    cap = weight_cap(w.hero)
    # C: inv_weight() - 2 * weight_cap(); an empty pack is
    # -cap - 2*cap = -3*cap (inv_weight already subtracted the cap once)
    assert max_capacity(w.hero) == -3 * cap
    _lump(w, "lump", 3 * cap)
    assert max_capacity(w.hero) == 0  # exactly at double capacity


# ------------------------------------------------------------
# the WT_HUMAN constant (the polyform divisor the demo cannot reach)
# ------------------------------------------------------------


def test_wt_human_matches_the_table():
    """include/weight.h: WT_HUMAN = 1450 (the human body weight the
    Upolyd cwt scaling divides by -- the port has no polymorph, but the
    constant is part of the landed group)."""
    assert WT_HUMAN == 1450


# ------------------------------------------------------------
# the status line (botl.c 11-13 enc_stat[])
# ------------------------------------------------------------


def test_status_line_shows_the_burden_word():
    """C: the botl BL_CAP slot prints enc_stat[near_capacity] from
    SLT_ENCUMBER up (botl.c 2902-2906); UNENCUMBERED prints nothing, so
    the segment is hidden until the pack weighs in."""
    from core.invent import ENC_STAT
    from ui import render

    w = make_world(hero=make_hero())
    assert "🏋️" not in render(w, [])
    _lump(w, "lump", 651)
    assert f"🏋️ {ENC_STAT[SLT_ENCUMBER]}" in render(w, [])
    _lump(w, "lump2", 100000)
    assert f"🏋️ {ENC_STAT[OVERLOADED]}" in render(w, [])


def test_worn_leather_boots_do_not_lift_the_cap_by_themselves():
    """The boots-of-levitation sequencing save/restore (hack.c
    4297-4306) is a NAMED skip: the port does not defer the boots'
    benefit, so a worn pair of levitation boots reads through the
    worn-oprop scan like any other levitating gear -- and a CARRIED
    (unworn) pair reads nothing (only the worn bits confer)."""
    w = make_world(hero=make_hero(ustr=40, ucon=40))
    boots = _carry(
        w,
        "lzboots",
        ObjType.LEVITATION_BOOTS.value,
        ObjClass.ARMOR.value,
        20,
    )
    # carried, not worn: the oprop scan must not fire (the gear is not
    # in a worn slot)
    assert weight_cap(w.hero) == MAX_CARR_CAP  # already clamped at 40/40
    boots.owornmask = W_ARMF
    assert weight_cap(w.hero) == WT_WEIGHTCAP_STRCON * 80 + WT_WEIGHTCAP_SPARE
