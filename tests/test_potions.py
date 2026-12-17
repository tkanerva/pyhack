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

from core.objects import ObjType
from core.objects_defs import ObjClass
from core.potions import quaff
from core.types import Item, ObjectType, PotionType
from conftest import (
    assert_item_locations,
    make_hero,
    make_monster,
    make_world,
)


def world_with_potion(potion_type, hp=20, max_hp=25, **hero_kw):
    w = make_world(hero=make_hero(hp=hp, max_hp=max_hp, **hero_kw))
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
# POT_OBJECT_DETECTION -- the potion of seeing
# ============================================================
#
# peffect_object_detection (potion.c 954-961) is the FIRST caller of
# the landed object_detect core (detect.c 602-789, Wave 122):
#     if (object_detect(otmp, 0))
#         return 1;  /* nothing detected */
#     exercise(A_WIS, TRUE);
# The exercise tail is the port's standing skip (no attribute
# exercise, PLAN-EXPERIENCE.md), and C's return-1 arm changes nothing
# the port can observe either -- so the quaff's whole observable is
# object_detect's ladder plus the useup.


def test_seeing_potion_detects_floor_objects():
    """C: the level has an object away from the hero (ct) -- the
    detection line, C's 0, and dopotion's useup still empties the
    flask."""
    w = world_with_potion(PotionType.SEEING)
    it = Item(
        id="loot_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(ObjType.DAGGER),  # the class-0 sweep reads every item
        pos=(2, 2),
    )
    w.items["loot_0"] = it
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert [e.text for e in events] == ["You detect the presence of objects."]
    assert w.hero.inventory == []  # C: dopot useups the flask
    assert "pot_0" not in w.items


def test_seeing_potion_otyp_resolves_seeing():
    """C: peffects switches on otmp->otyp -- the port's table-known
    POT_OBJECT_DETECTION row resolves to the same effect without a
    hand-set PotionType (the otyp identity path of quaff)."""
    w = make_world(hero=make_hero(hp=20))
    pot = Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="potion of seeing",
        otyp=int(ObjType.POT_OBJECT_DETECTION),
        carrier="player",
    )
    w.items["pot_0"] = pot
    w.hero.inventory.append(pot)
    it = Item(id="loot_0", otype=ObjectType.WEAPON, name="dagger", pos=(2, 2))
    w.items["loot_0"] = it
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert [e.text for e in events] == ["You detect the presence of objects."]
    assert "pot_0" not in w.items


def test_seeing_potion_undispatched_c_row_is_a_noop_useup():
    """C: peffects' switch has NO default line -- an un-ported row
    (POT_SEE_INVISIBLE and friends) falls out of dopotion and the
    flask is still used up.  The port keeps that shape: no event, no
    effect, useup."""
    w = make_world(hero=make_hero(hp=20))
    pot = Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="potion of see invisible",
        otyp=int(ObjType.POT_SEE_INVISIBLE),  # C's arm is unported
        carrier="player",
    )
    w.items["pot_0"] = pot
    w.hero.inventory.append(pot)
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert events == []
    assert "pot_0" not in w.items
    assert w.hero.hp == 20  # C's peffect_see_invisible did NOT run


def test_seeing_potion_empty_level_is_silent_and_still_used_up():
    """C 686-691 via peffect_object_detection on an UNCURSED flask:
    C's strange_feeling ladder (688-690 -> potion.c 1463-1467) prints
    the plain line (the detector's useup at 1475 is invisible here --
    the flask is used up by dopotion anyway): "You feel a lack of
    something.", C's 1, and the quaff's only remaining observable is
    the useup.  (The NULL-detector silence -- C's ``if (detector)``
    gate -- is pinned through core.detect directly.)"""
    w = world_with_potion(PotionType.SEEING)
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert [e.text for e in events] == ["You feel a lack of something."]
    assert "pot_0" not in w.items


def test_blessed_seeing_potion_observes_the_level():
    """C 609-611 + 650-651 through the quaff: the detector IS C's otmp,
    so a BLESSED flask observes (dknown) every floor item it sweeps --
    the ladder line is unchanged and dopotion's useup still empties
    the pack (the flask is spent exactly once: strange_feeling's useup
    only runs on the empty-level arm, which this level is not)."""
    w = world_with_potion(PotionType.SEEING)
    pot = w.items["pot_0"]
    pot.blessed = True
    pot.oclass = int(ObjClass.POTION)  # the real flask's class (do_dknown)
    it = Item(
        id="loot_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(ObjType.DAGGER),
        pos=(2, 2),
    )
    w.items["loot_0"] = it
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert [e.text for e in events] == ["You detect the presence of objects."]
    assert it.dknown is True
    assert w.hero.inventory == []
    assert "pot_0" not in w.items


def test_seeing_potion_with_nothing_to_observe_still_uses_up_once():
    """The blessed empty-level arm end to end: strange_feeling prints
    the line AND uses the flask up inside the core (potion.c 1475),
    then quaff's own useup finds nothing left -- the flask is gone
    exactly once (C's double-useup is invisible because useup is
    idempotent; the pin is the single removal + the line)."""
    w = world_with_potion(PotionType.SEEING)
    w.items["pot_0"].blessed = True
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert [e.text for e in events] == ["You feel a lack of something."]
    assert "pot_0" not in w.items
    assert w.hero.inventory == []


def test_seeing_potion_only_under_hero_senses_nearby():
    """C 692-693 via the quaff: the only object is under the hero's
    own square (ctu) -- "You sense objects nearby.", C's 0."""
    hero = make_hero(pos=(3, 2))
    w = make_world(hero=hero)
    pot = Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="Potion",
        potion_type=PotionType.SEEING,
        carrier="player",
    )
    w.items["pot_0"] = pot
    hero.inventory.append(pot)
    it = Item(id="loot_0", otype=ObjectType.WEAPON, name="dagger", pos=(3, 2))
    w.items["loot_0"] = it
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert [e.text for e in events] == ["You sense objects nearby."]


def test_seeing_potion_hallucination_says_something():
    """C 632-633 through the quaff: the Hallucination override reads
    "something" on the detection line."""
    w = world_with_potion(PotionType.SEEING, hallucinating=10)
    it = Item(id="loot_0", otype=ObjectType.WEAPON, name="dagger", pos=(2, 2))
    w.items["loot_0"] = it
    events = quaff(w, "player", "pot_0", random.Random(1))
    assert [e.text for e in events] == ["You detect the presence of something."]


def test_seeing_potion_on_a_monster_is_a_gated_noop_useup():
    """A PORT DIVERGENCE, pinned (the code site names it): C's quaff
    is generic over the drinker, but object_detect's pline ladder is
    u.*-shaped ("You detect ...").  The port's object_detect prints
    the hero line verbatim, so a NON-hero drinker would get the wrong
    subject -- the port leaves the arm a no-op for a non-hero drinker
    (no such path exists yet: the monster AI never quaffs detection
    potions) and reopens it when a monster-AI quaff arm lands.  The
    useup still runs for every drinker (C's dopotion)."""
    m = make_monster(kind="goblin", pos=(8, 4))
    w = make_world(monsters=[m])
    pot = Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="Potion",
        potion_type=PotionType.SEEING,
        carrier=m.id,
    )
    w.items["pot_0"] = pot
    m.inventory.append(pot)  # make_world only packs hero-side items
    events = quaff(w, m.id, "pot_0", random.Random(1))
    assert events == []
    assert "pot_0" not in w.items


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
