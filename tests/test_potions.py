"""Tests for the potion system (C: doquaff -> dopotion -> peffects).

The C path is one switch.  doquaff (potion.c 525-615) picks the object
with getobj("drink", drink_ok) -- drink_ok allows POTION_CLASS and
nothing else (505-521) -- opens the stopper and calls dopotion (618),
which runs peffects (1333-1425, the POT_* dispatch at 1376-1401) and
then `useup(otmp)` (639).  So a drunk potion is *gone* whatever the arm
did (invent.c 1319-1333: quan 1 -> useupall -> freeinv + obfree).

The port's PotionType (core.types) is a reduced list.  HEALING and
CONFUSION are C's POT_HEALING / POT_CONFUSION and POLYMORPH is
POT_POLYMORPH; SLEEPING_SICKNESS, CANCELLATION and INCREASE_AC have no
single C row -- objects.h 1125-1177 has separate "sleeping" and
"sickness" potions and no potion of cancellation or of "increase AC" at
all -- so those members are port-only and are flagged where they are
tested.
"""

import random

from core.potions import quaff
from core.types import Item, ObjectType, PotionType
from conftest import assert_item_locations, make_hero, make_world


def world_with_potion(potion_type, hp=20, max_hp=25):
    w = make_world(hero=make_hero(hp=hp, max_hp=max_hp))
    pot = Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="Potion",
        potion_type=potion_type,
        carrier="player",
    )
    w.items["pot_0"] = pot
    w.hero.inventory.append(pot)
    return w


# ============================================================
# POT_HEALING
# ============================================================
#
# peffect_healing (potion.c 1118-1125) prints You_feel("better.") and
# calls
#     healup(8 + d(4 + 2 * bcsign(otmp), 4), !otmp->cursed ? 1 : 0,
#            !!otmp->blessed, !otmp->cursed)
# where bcsign is `!!blessed - !!cursed` (mkobj.c 1871-1875), so an
# uncursed potion heals 8 + 4d4 = 12..24 and passes nxtra = 1.
#
# healup (1427-1458) does NOT cap at u.uhpmax:
#     u.uhp += nhp;
#     if (u.uhp > u.uhpmax) {
#         u.uhp = (u.uhpmax += nxtra);       /* the max grows by nxtra */
#         if (u.uhpmax > u.uhppeak) u.uhppeak = u.uhpmax;
#     }
# That overflow arm is the "drink a healing potion at full health to
# raise your maximum" rule of the game; an uncursed or blessed potion
# adds 1 point of maximum HP every time it overflows, a cursed one
# (nxtra 0) never does.


def test_healing_potion():
    """20 hp + 12..24 always overflows a maximum of 25, so healup's
    overflow arm runs: hp = max_hp += nxtra (1, uncursed) = 26/26 --
    *not* a cap at 25.  dopotion's useup() then removes the potion."""
    w = world_with_potion(PotionType.HEALING, hp=20)
    quaff(w, "player", "pot_0", random.Random(1))
    assert (w.hero.hp, w.hero.max_hp) == (26, 26)
    assert w.hero.inventory == []  # empty potion consumed
    assert "pot_0" not in w.items  # C: useup -> useupall -> obfree
    assert_item_locations(w)


def test_healing_overflow_raises_max_hp_by_one():
    """The same arm one point higher: 24 + 12..24 > 26, so the hero ends
    at max_hp + 1 = 27 with a maximum of 27 (nxtra is 1 for an uncursed
    potion, 0 for a cursed one)."""
    w = world_with_potion(PotionType.HEALING, hp=24, max_hp=26)
    quaff(w, "player", "pot_0", random.Random(1))
    assert (w.hero.hp, w.hero.max_hp) == (27, 27)


def test_healing_below_max_hp_leaves_the_maximum_alone():
    """No overflow: 5 + 12..24 = 17..29 stays under 40, so healup only
    adds the dice.  nxtra lives inside the overflow arm (potion.c
    1436-1441), so the maximum must not move here."""
    w = world_with_potion(PotionType.HEALING, hp=5, max_hp=40)
    quaff(w, "player", "pot_0", random.Random(1))
    assert 17 <= w.hero.hp <= 29  # 5 + 8 + 4d4
    assert w.hero.max_hp == 40


# ============================================================
# POT_CONFUSION
# ============================================================


def test_confusion_potion():
    """C: peffect_confusion (potion.c 1013-1027) prints "Huh, What?
    Where am I?" for a hero who is not already confused and then
        make_confused(itimeout_incr(HConfusion,
                                    rn1(7, 16 - 8 * bcsign(otmp))), FALSE)
    -- 16 + rn2(7) = 16..22 turns uncursed, 8..14 blessed and 24..30
    cursed.  The pinned 20 is 16 + rn2(7) == 4.  itimeout_incr
    (68-71) *adds* to a running timeout, so the field is a turn count
    that stacks, not a "was confused" flag."""
    w = world_with_potion(PotionType.CONFUSION)
    quaff(w, "player", "pot_0", random.Random(1))
    assert w.hero.confused == 20


# ============================================================
# POT_SLEEPING / POT_SICKNESS
# ============================================================


def test_sleeping_sickness():
    """A port-only member: C has two rows where the port has this one.

    C's *sleeping* potion is peffect_sleeping (potion.c 900-911):
        fall_asleep(-rn1(10, 25 - 12 * bcsign(otmp)), TRUE)
    = 25 + rn2(10) = 25..34 turns uncursed (13..22 blessed, 37..46
    cursed), unless Sleep_resistance / Free_action turn it into a yawn.
    C's *sickness* potion (peffect_sickness, 963-1011) does not put the
    hero to sleep at all -- "Yecch!  This stuff tastes like poison.",
    then rnd(10) damage plus an adjattrib loss.

    So the 15 pinned here is a port duration with no C derivation: it is
    below C's 25-turn minimum, and the port's other two sleep sites (the
    sleeping-gas trap, C: `fall_asleep(-rnd(25))` at trap.c 1578, and the
    wand of sleep) both use 25.  Keep it pinned as the port's value; the
    C rule is the range above.
    """
    w = world_with_potion(PotionType.SLEEPING_SICKNESS)
    quaff(w, "player", "pot_0", random.Random(1))
    assert w.hero.sleeping == 15


# ============================================================
# Refusals (C: getobj, not a peffect arm)
# ============================================================


def test_unknown_item_is_rejected():
    """The port's quaff() is handed the object id directly -- there is no
    getobj loop in the core -- so an id the world does not hold is
    refused with one line and nothing is quaffed.

    C reaches the same refusal through getobj's retry line, "You don't
    have that object." (invent.c 2058-2062), and a *carried* object of
    the wrong class through silly_thing's "That is a silly thing to
    drink." (invent.c 2071-2073 + decl.c 43; drink_ok 517-520 allows
    POTION_CLASS only).  "You don't have such a potion." is the port's
    rendering of that refusal -- the same line ui/prompts.py and the
    console suite pin (tests/test_console.py's quaff keymap docstring) --
    so it is a port-wide wording, not this file's to change."""
    w = make_world()
    ev = quaff(w, "player", "nope", random.Random(1))
    assert ev[0].text == "You don't have such a potion."
    assert w.hero.hp == 25  # nothing happened
    assert w.hero.inventory == []
