"""Potion system: quaff() applies the potion's effect and returns events.

Ported from t
PLAN-ITEMS phase 0 (the group's to-do list; every span verified
against nethack_index/symbols/potion.json) -- the quaff ladder the
port's reduced `quaff()` does not carry (PLAN-ITEMS phase A):

  SKIP: potion.c 55-86 -- needs prop-system -- itimeout / itimeout_incr / set_itimeout / incr_itimeout (the timeout counters; no H* timeout state)
  SKIP: potion.c 88-468 -- needs prop-system -- the make_* status writers (make_confused / make_stunned / make_sick / make_slimed / make_stoned / make_vomiting / make_blinded / toggle_blindness / make_hallucinated / make_deaf / make_glib; no status-counter state)
  SKIP: potion.c 504-615 -- needs unaware -- drink_ok / dodrink (the #quaff command's gates; no drink command)
  SKIP: potion.c 627-638 -- needs display -- dopotion's makeknown / trycall disclosure split (the potion_nothing feel line IS ported below)
  SKIP: potion.c 645-1330 -- needs prop-system -- the 26 peffect_* arms (the port's quaff dispatches 6 otyps over the reduced PotionType axis)
  SKIP: potion.c 1427-1458 -- needs prop-system -- healup (the heal-up tail; no heal-up state)
  SKIP: potion.c 1487-1494 -- needs display -- bottlename (the bottle's name line; no dknown naming)
  SKIP: potion.c 2918-2928 -- needs speed-system -- speed_up (the speed tail; no speed state)
  SKIP: potion.c 2872-2915 -- needs splitting -- split_mon (the gremlin split; no splitting monsters)
  SKIP: potion.c 480-500 -- needs invisibility -- ghost_from_bottle (the bottle-ghost family; no bottle state)
  SKIP: potion.c 2795-2868 -- needs wizard -- mongrantswish / djinni_from_bottle (the bottle's djinni; wizard mode only)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generator, List, Optional

from .detect import object_detect
from .events import DamageEvent, DiscoveryEvent, Event, MessageEvent
from .invent import addinv, delobj, freeinv, type_name_known, useup, useupall
from .items import cancel_items
from .mkobj import splitobj
from .monst_defs import PM_LICHEN
from .objects import OBJECTS, ObjType
from .objnam import simpleonames
from .weapon import is_poisonable, permapoisoned
from .objects_defs import ObjClass
from .polymorph import can_polymorph, polyself
from .rules import apply_confusion, heal, put_to_sleep
from .types import DamageType, Item, Monster, ObjectType, PotionType, World


# C: gp.potion_nothing (the dispatcher's "the arm did nothing" counter,
# potion.c 623 / 627-631).  The port's arms cannot return a counter
# (they return events), so a potion_nothing arm appends this private
# marker; ``dopotion`` consumes it (the feel line) and it never reaches
# the UI (process_events' fallback would pass it through -- the marker
# is consumed before that).
@dataclass(frozen=True)
class _PotionNothing(Event):
    """C: gp.potion_nothing++ -- the arm's "nothing happened" signal."""


# The C potion rows the port's quaff dispatches.  A table-known otyp
# OUTSIDE this set is a C peffect arm the port has not ported (C's
# switch has no default line: dopot just useups the flask) -- the
# quaff is then a no-op plus the useup, pinned by
# tests/test_potions.py's un-dispatched-row test.  (The port's own
# port-only PotionType members -- SLEEPING_SICKNESS / CANCELLATION /
# INCREASE_AC / SEEING -- live on the PotionType axis, not here.)
_PORT_OTYP_ROWS = frozenset(
    {
        int(ObjType.POT_HEALING),
        int(ObjType.POT_CONFUSION),
        int(ObjType.POT_SLEEPING),
        int(ObjType.POT_SICKNESS),
        int(ObjType.POT_POLYMORPH),
        int(ObjType.POT_OBJECT_DETECTION),
    }
)


def _potion_type_from_otyp(item: Item) -> Optional[PotionType]:
    """The quaff identity of a table-known potion otyp (C: peffects
    switches on otmp->otyp, potion.c 1333+).

    The port's PotionType is a REDUCED list: members map onto C's
    POT_* rows, and C rows with no port effect (POT_SEE_INVISIBLE and
    friends) have no member -- C's peffect_see_invisible arm stays
    unported.  A table-known otyp that is NOT one of the port's
    effect rows (e.g. ObjType.POT_SEE_INVISIBLE) resolves to None --
    the quaff is then a no-op plus useup, exactly the port's
    un-dispatched-arm shape (the port's quaff has no C "unknown
    potion" line to print); a hand-built fixture with no otyp at all
    keeps the standing HEALING default.

    C's dopotion has no confused-reader branch (unlike doread) -- the
    port's quaff agrees."""
    otyp = item.otyp  # C: otmp->otyp
    if otyp is None:
        return None
    if otyp == int(ObjType.POT_OBJECT_DETECTION):
        return PotionType.SEEING
    # Every other row -- an un-ported C arm (POT_SEE_INVISIBLE and the
    # rest of C's peffects switch; C's dopot switch has no default
    # line) -- stays None: the port's PotionType axis is the identity
    # of those quaffs.
    return None


# C: hliquids[] (do_name.c 1497-1507, the 40 rows verbatim) -- the
# hallucinating drinker's random liquid (hliquid, do_name.c 1509-1528).
_HLIQUIDS = (
    "yoghurt",
    "oobleck",
    "clotted blood",
    "diluted water",
    "purified water",
    "instant coffee",
    "tea",
    "herbal infusion",
    "liquid rainbow",
    "creamy foam",
    "mulled wine",
    "bouillon",
    "nectar",
    "grog",
    "flubber",
    "ketchup",
    "slow light",
    "oil",
    "vinaigrette",
    "liquid crystal",
    "honey",
    "caramel sauce",
    "ink",
    "aqueous humour",
    "milk substitute",
    "fruit juice",
    "glowing lava",
    "gastric acid",
    "mineral water",
    "cough syrup",
    "quicksilver",
    "sweet vitriol",
    "grey goo",
    "pink slime",
    "cosmic latte",
    "bone oil",
    "custard",
    "lard",
    "vinegar",
    "creosote",
)


def _dice(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides (1..x each)."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


def _bcsign(item: Item) -> int:
    """C: bcsign (mkobj.c 1871-1875) -- !!blessed - !!cursed."""
    return (1 if item.blessed else 0) - (1 if item.cursed else 0)


def _find_potion(world: World, monster_id: str, item_id: str) -> Optional[Item]:
    item = world.items.get(item_id)
    if item is None or item.otype != ObjectType.POTION or item.carrier != monster_id:
        return None
    return item


def quaff(world: World, monster_id: str, item_id: str, rng) -> List[Event]:
    item = _find_potion(world, monster_id, item_id)
    if item is None:
        return [MessageEvent("You don't have such a potion.")]
    if item.quan <= 0:
        return [MessageEvent("The potion is empty.")]

    actor = world.actors[monster_id]
    ptype = item.potion_type
    if ptype is None and item.otyp is not None:
        # C: dopot(otmp) reaches peffects, whose switch reads otmp->otyp
        # (potion.c 618 / 1333) -- a table-known otyp is the fallback
        # identity.  An un-dispatched C row (POT_SEE_INVISIBLE and the
        # rest of C's switch) STAYS None -- C's switch has no default
        # line, so the quaff is a no-op plus the useup below (no
        # ladder arm matches None).
        ptype = _potion_type_from_otyp(item)
    elif ptype is None:
        # a truly type-less hand-built fixture keeps the standing
        # healing default (the port's shape before the otyp axis).
        ptype = PotionType.HEALING
    events: List[Event] = []
    if ptype == PotionType.HEALING:
        # C: peffect_healing -- 8 + d(4 + 2*bcsign, 4), nxtra 1 unless
        # cursed (potion.c 1118-1125).  healup's overflow arm raises the
        # maximum by nxtra instead of capping (potion.c 1436-1441).
        b = _bcsign(item)
        amount = 8 + _dice(rng, 4 + 2 * b, 4)
        nxtra = 0 if item.cursed else 1
        events += heal(world, monster_id, amount, nxtra=nxtra)
        # C 1124: exercise(A_CON, TRUE) -- the same tail peffect_healing
        # carries (this reduced ladder is the pre-phase-A dispatcher, so
        # the two entry points agree).
        if actor.is_hero:
            from .attrib import A_CON, exercise

            events += exercise(world, A_CON, True, rng)
    elif ptype == PotionType.CONFUSION:
        events += apply_confusion(world, monster_id, 20)
    elif ptype == PotionType.SLEEPING_SICKNESS:
        events += put_to_sleep(world, monster_id, 15)
    elif ptype == PotionType.POLYMORPH:
        # C: peffect_polymorph (potion.c 1318) calls polyself(0) on the
        # quaffer -- the REAL polymorph (PLAN-POLYMORPH.md decision 10;
        # the old "Polymorphed <name>" rename is re-grounded per the
        # fidelity rule).  The !can_polymorph gate is C's polyok +
        # placeholder + genocided gate (decision 7).
        if not can_polymorph(world, actor):
            events.append(
                MessageEvent(
                    "You are unaffected."
                    if actor.is_hero
                    else f"{actor.name} is unaffected."
                )
            )
        else:
            events += polyself(world, actor.id, rng)
    elif ptype == PotionType.CANCELLATION:
        events += cancel_items(world, actor)
    elif ptype == PotionType.INCREASE_AC:
        actor.ac -= 1
        events.append(
            MessageEvent(
                "You feel stronger."
                if actor.is_hero
                else f"{actor.name} feels stronger."
            )
        )
    elif ptype == PotionType.SEEING:
        # C: peffect_object_detection (potion.c 954-961) -- the FIRST
        # caller of the landed object_detect core:
        #     if (object_detect(otmp, 0))
        #         return 1;  /* nothing detected */
        #     exercise(A_WIS, TRUE);
        # The detector IS C's otmp (Wave 125: the detector-gated arms
        # of the core -- the do_dknown observation half, 639-641, and
        # the strange_feeling line, gated `if (detector)`, 688-690 --
        # are LIVE), so the port passes the flask itself and prints
        # C's class-0 ladder verbatim ("objects" / the Hallucination
        # "something"); C's return-1 arm carries strange_feeling's line
        # + the detector's useup for a detector-carrying caller (the
        # empty-flask quaff gate above keeps a fully-drained one out,
        # so the flask is spent exactly once either way).  C 959's
        # exercise(A_WIS, TRUE) rides the detected arm only.
        if actor.is_hero:
            from .attrib import A_WIS, exercise

            # C: object_detect(otmp, 0) -- the flask is the detector
            # (a BLESSED one observes everything it sweeps, detect.c
            # 609-611).
            events, _detected = object_detect(world, actor, item)
            if not _detected:
                events += exercise(world, A_WIS, True, rng)
        else:
            # C's quaff is generic over the drinker, but its pline
            # lines are u.*-shaped ("You detect ..."): the port's
            # object_detect prints the hero line verbatim too, so a
            # NON-hero drinker (no such path in the port yet -- the
            # monster AI never quaffs detection potions) would get the
            # wrong subject.  Left as a no-op rather than print a
            # wrong line; revisit when the monster-AI quaff arm lands.
            pass

    # C: dopot -- the flask is used up (C: useup(otmp): a potion's
    # count is its quan, and the last flask takes the item with it)
    useup(world, monster_id, item)
    return events


# ------------------------------------------------------------
# PLAN-ITEMS phase A: the quaff ladder (potion.c 525-1458)
# ------------------------------------------------------------
#
# C's path is dodrink (the #quaff command, 525-615) -> dopotion (617-
# 641) -> peffects (1332-1425, the switch on otmp->otyp) -> the 26
# peffect_* arms (645-1330) -> healup (1427-1458).  The port's
# ``quaff()`` above is the pre-phase-A shape (the reduced PotionType
# axis); this block lands C's own dispatch: ``dopotion`` is the shared
# effect dispatcher, ``PEFFECTS`` the table keyed by ObjType.POT_*
# (the plan's decision 2 -- ObjType, not PotionType, is the dispatch
# axis), and each arm is a ``peffect_<name>`` function.
#
# The arms CANNOT all land in one wave: several read machinery the
# port has not got (enlightenment's do_enlightenment_effect, speed's
# speed_up / heal_legs, levitation's float_up, gain_level's
# Can_rise_up).  Those stay NAMED SKIPs (the ledger rows
# below); the arms that CAN land, land.  C's ``peffects`` return-1 arm
# (the detectors) is the only non-negative return; the port's arms
# return ``(c_int, events)`` or a bare ``List[Event]`` (the
# disclosure-split decision, previous_result.md item 13).
#
# SKIP: potion.c 794-808 -- needs enlightenment -- peffect_enlightenment's do_enlightenment_effect (the cursed / blessed halves ARE ported below)
# SKIP: potion.c 1051-1070 -- needs speed-system -- peffect_speed's speed_up / heal_legs (the HFast timeout + the intrinsic line ARE ported below)
# SKIP: potion.c 1164-1221 -- needs fly-state -- peffect_levitation (no float_up / stairway_at; the HLevitation timeout exists but the levitation system does not)
# SKIP: potion.c 1082-1116 -- needs map-display -- peffect_gain_level's cursed arm (Can_rise_up / goto_level to a shallower level; the pluslvl half IS ported below)
# SKIP: potion.c 871-877 -- needs map-display -- peffect_see_invisible's set_mimic_blocking / see_monsters / newsym display half
# SKIP: potion.c 627-638 -- needs display -- dopotion's trycall disclosure half (the feel line + the makeknown / more_experienced split ARE ported below)


def _healup_hero(
    world: World,
    actor: Monster,
    nhp: int,
    nxtra: int = 0,
    curesick: bool = False,
    cureblind: bool = False,
) -> List[Event]:
    """C: healup (potion.c 1427-1458) routed through the port's
    ``rules.healup`` (the one heal path)."""
    from .rules import healup

    return healup(world, actor.id, nhp, nxtra, curesick, cureblind)


def peffect_healing(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_healing (potion.c 1118-1125): You_feel("better.") +
    healup(8 + d(4 + 2*bcsign, 4), !cursed ? 1 : 0, !!blessed, !cursed)
    + exercise(A_CON, TRUE)."""
    from .attrib import A_CON, exercise

    events: List[Event] = [
        MessageEvent(
            "You feel better." if actor.is_hero else f"{actor.name} feels better."
        )
    ]
    b = _bcsign(item)
    events += _healup_hero(
        world,
        actor,
        8 + _dice(rng, 4 + 2 * b, 4),
        0 if item.cursed else 1,
        curesick=bool(item.blessed),
        cureblind=not item.cursed,
    )
    # C 1124: exercise(A_CON, TRUE) -- the exercise is the hero's (the
    # port's exercise() reads world.hero, so a non-hero drinker skips it).
    if actor.is_hero:
        events += exercise(world, A_CON, True, rng)
    return events


def peffect_extra_healing(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_extra_healing (potion.c 1127-1141): You_feel("much
    better.") + healup(16 + d(4 + 2*bcsign, 8), blessed ? 5 : !cursed
    ? 2 : 0, !cursed, TRUE) + make_hallucinated(0L, TRUE, 0L) +
    exercise(A_CON, TRUE) + exercise(A_STR, TRUE) + the blessed
    heal_legs arm (named skip: no Wounded_legs state)."""
    from .attrib import A_CON, A_STR, exercise

    events: List[Event] = [
        MessageEvent(
            "You feel much better."
            if actor.is_hero
            else f"{actor.name} feels much better."
        )
    ]
    b = _bcsign(item)
    nxtra = 5 if item.blessed else (0 if item.cursed else 2)
    events += _healup_hero(
        world, actor, 16 + _dice(rng, 4 + 2 * b, 8), nxtra, cureblind=True
    )
    # C: make_hallucinated(0L, TRUE, 0L) -- clear any hallucination
    from .rules import apply_hallucination

    events += apply_hallucination(world, actor.id, 0)
    # C 1135-1136: exercise(A_CON, TRUE) + exercise(A_STR, TRUE)
    if actor.is_hero:
        events += exercise(world, A_CON, True, rng)
        events += exercise(world, A_STR, True, rng)
    # SKIP: potion.c 1139-1140 — needs wounded-legs — the blessed heal_legs(0) arm (no Wounded_legs state)
    return events


def peffect_full_healing(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_full_healing (potion.c 1143-1162): You_feel("completely
    healed.") + healup(400, 4 + 4*bcsign, !cursed, TRUE) + the blessed
    level restore (ulevelmax -= 1 + pluslvl) + make_hallucinated(0L,
    TRUE, 0L) + exercise(A_STR, TRUE) + exercise(A_CON, TRUE) + the
    heal_legs arms (named skip: no Wounded_legs)."""
    from .attrib import A_CON, A_STR, exercise

    events: List[Event] = [
        MessageEvent(
            "You feel completely healed."
            if actor.is_hero
            else f"{actor.name} feels completely healed."
        )
    ]
    b = _bcsign(item)
    events += _healup_hero(world, actor, 400, 4 + 4 * b, cureblind=True)
    # C: the blessed level restore
    if item.blessed:
        from .experience import pluslvl
        from .types import you

        if you(actor).ulevel < you(actor).ulevelmax:
            you(actor).ulevelmax -= 1
            events += pluslvl(world, False, rng)
    from .rules import apply_hallucination

    events += apply_hallucination(world, actor.id, 0)
    # C 1156-1157: exercise(A_STR, TRUE) + exercise(A_CON, TRUE)
    if actor.is_hero:
        events += exercise(world, A_STR, True, rng)
        events += exercise(world, A_CON, True, rng)
    # SKIP: potion.c 1160-1161 — needs wounded-legs — the heal_legs(0) arms (no Wounded_legs state)
    return events


def peffect_confusion(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_confusion (potion.c 1013-1027): the "What a trippy
    feeling!" / "Huh, What?  Where am I?" line (the already-confused
    arm sets potion_nothing) + make_confused(itimeout_incr(HConfusion,
    rn1(7, 16 - 8*bcsign)), FALSE)."""
    events: List[Event] = []
    if actor.confused:
        # C: gp.potion_nothing++ -- the dispatcher's feel line covers it
        events.append(_PotionNothing())
    elif actor.hallucinating:
        events.append(
            MessageEvent(
                "What a trippy feeling!"
                if actor.is_hero
                else f"{actor.name} feels trippy!"
            )
        )
    else:
        events.append(
            MessageEvent(
                "Huh, What?  Where am I?"
                if actor.is_hero
                else f"{actor.name} looks confused."
            )
        )
    b = _bcsign(item)
    from .rules import apply_confusion

    events += apply_confusion(
        world, actor.id, actor.confused + _rn1(rng, 7, 16 - 8 * b), talk=False
    )
    return events


def peffect_blindness(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_blindness (potion.c 1072-1080): the Blind / BBlinded
    gate sets potion_nothing + make_blinded(itimeout_incr(BlindedTimeout,
    rn1(200, 250 - 125*bcsign)), !Blind)."""
    from .rules import apply_blind

    events: List[Event] = []
    if actor.blind:
        # C 1075-1076: the Blind || ((HBlinded || EBlinded) && BBlinded)
        # gate -- the port's one blind counter IS C's Blind.
        events.append(_PotionNothing())
    b = _bcsign(item)
    events += apply_blind(
        world,
        actor.id,
        actor.blind + _rn1(rng, 200, 250 - 125 * b),
        talk=not actor.blind,
    )
    return events


def peffect_sickness(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_sickness (potion.c 963-1011): "Yecch!  This stuff
    tastes like poison." + the blessed / poisoned / healer ladder +
    the contamination damage + the Hallucination shock-back-to-senses
    tail."""
    from .attrib import A_CON, exercise
    from .objects_defs import Prop
    from .props import has_property
    from .role import PM_HEALER, role_if
    from .rules import apply_damage, apply_hallucination

    events: List[Event] = [
        MessageEvent(
            "Yecch!  This stuff tastes like poison."
            if actor.is_hero
            else f"{actor.name} gags."
        )
    ]
    hero = actor.is_hero
    poisoned_res = has_property(world, actor, Prop.POISON_RES) if hero else False
    if item.blessed:
        events.append(
            MessageEvent(
                "(But in fact it was mildly stale fruit.)"
                if hero
                else "(But in fact it was mildly stale.)"
            )
        )
        # C: Role_if(PM_HEALER) gate -- the demo hero is a Wizard, not a Healer
        if not (hero and role_if(world, PM_HEALER)):
            events += apply_damage(
                world,
                actor.id,
                1,
                DamageType.POISON,
                "mildly contaminated potion",
                rng=rng,
            )
    else:
        if poisoned_res:
            events.append(
                MessageEvent(
                    "(But in fact it was biologically contaminated fruit.)"
                    if hero
                    else "(But in fact it was biologically contaminated.)"
                )
            )
        if hero and role_if(world, PM_HEALER):
            events.append(
                MessageEvent("Fortunately, you have been immunized." if hero else "")
            )
        else:
            # C: the contamination damage -- rnd(10) + 5*!!cursed, minus
            # the poison-resistance halving (apply_damage's resists arm)
            dmg = _rnd(rng, 10) + (5 if item.cursed else 0)
            events += apply_damage(
                world,
                actor.id,
                dmg,
                DamageType.POISON,
                "contaminated potion",
                rng=rng,
            )
            # C 1004: exercise(A_CON, FALSE) -- the contamination abuse
            # (the non-Healer arm only, exactly C's placement).
            if actor.is_hero:
                events += exercise(world, A_CON, False, rng)
    # C: the Hallucination shock-back-to-senses tail
    if actor.hallucinating:
        events.append(
            MessageEvent(
                "You are shocked back to your senses!"
                if hero
                else f"{actor.name} is shocked back to their senses!"
            )
        )
        events += apply_hallucination(world, actor.id, 0, talk=False)
    return events


def peffect_gain_ability(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_gain_ability (potion.c 1029-1049): the cursed "Ulch!
    That potion tasted foul!" line + the adjattrib ladder (blessed
    raises all six, uncursed tries up to 6 random ones)."""
    from .attrib import A_MAX, adjattrib
    from .objects_defs import Prop
    from .props import has_property

    events: List[Event] = []
    if item.cursed:
        events.append(
            MessageEvent(
                "Ulch!  That potion tasted foul!"
                if actor.is_hero
                else f"{actor.name} gags."
            )
        )
        return events
    if has_property(world, actor, Prop.FIXED_ABIL):
        return events
    # C: the blessed raises all; the uncursed tries up to 6 random ones
    if item.blessed:
        for i in range(A_MAX):
            _changed, ev = adjattrib(world, i, 1, 0, rng)
            events += ev
    else:
        for _ in range(6):
            i = _rn2(rng, A_MAX)
            changed, ev = adjattrib(world, i, 1, 0, rng)
            events += ev
            if changed:
                break
    return events


def peffect_gain_energy(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_gain_energy (potion.c 1223-1257): the cursed "lackluster"
    / uncursed "Magical energies" line + the uenmax / uen arithmetic
    (d(blessed?3:!cursed?2:1, 6), the cursed negated; uenmax += num,
    uen += 3*num, both clamped)."""
    from .attrib import A_WIS, exercise
    from .types import you

    events: List[Event] = []
    if item.cursed:
        events.append(
            MessageEvent(
                "You feel lackluster."
                if actor.is_hero
                else f"{actor.name} feels lackluster."
            )
        )
    else:
        events.append(
            MessageEvent(
                "Magical energies course through your body."
                if actor.is_hero
                else f"{actor.name} crackles with energy."
            )
        )
    ndice = 3 if item.blessed else (1 if item.cursed else 2)
    num = _dice(rng, ndice, 6)
    if item.cursed:
        num = -num
    you(actor).uenmax += num
    if you(actor).uenmax > you(actor).uenpeak:
        you(actor).uenpeak = you(actor).uenmax
    elif you(actor).uenmax <= 0:
        you(actor).uenmax = 0
    you(actor).uen += 3 * num
    if you(actor).uen > you(actor).uenmax:
        you(actor).uen = you(actor).uenmax
    elif you(actor).uen <= 0:
        you(actor).uen = 0
    # C 1256: exercise(A_WIS, TRUE)
    if actor.is_hero:
        events += exercise(world, A_WIS, True, rng)
    return events


def _fix_petrification(world: World, actor: Monster) -> List[Event]:
    """C: fix_petrification (eat.c 871-882) -- the cure tail: the
    "You feel limber!" line (the Hallucination "ruined a future piece of
    <CHA>art!" arm) + make_stoned(0L, buf, 0, 0).  The port's
    ``apply_stoned`` with a 0 duration IS the 0L write (the flip is
    silent when the killer name is None, C's msg=0 shape)."""
    from .hacklib import is_hallucinating
    from .rules import apply_stoned

    if is_hallucinating(actor):
        # C: Sprintf(buf, "What a pity--you just ruined a future piece of
        # %sart!", ACURR(A_CHA) > 15 ? "fine " : "")
        fine = ""
        if actor.is_hero:
            from .attrib import A_CHA, acurr

            if acurr(actor, A_CHA) > 15:
                fine = "fine "
        msg = f"What a pity--you just ruined a future piece of {fine}art!"
    else:
        msg = "You feel limber!"
    # C's make_stoned(0L, buf, 0, 0) PRINTS buf on the 0<->nonzero flip;
    # the port's apply_stoned stores the name but does not print it, so
    # the line is emitted here (the C-faithful shape).
    events: List[Event] = [MessageEvent(msg)]
    events += apply_stoned(world, actor.id, 0, killer_name=msg)
    return events


def peffect_acid(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_acid (potion.c 1296-1315): the Acid_resistance gate +
    "This tastes sour / tangy" (the Hallucination pick) + "This burns a
    little / a lot / like acid!" + losehp(d(cursed?2:1, blessed?4:8))
    (Maybe_Half_Phys) + exercise(A_CON, FALSE) + the fix_petrification
    tail (C 1312-1313: ``if (Stoned) fix_petrification()`` -- the port's
    fix_petrification lives in eat.py's shape, here as the local helper
    below)."""
    from .attrib import A_CON, exercise
    from .hacklib import is_hallucinating, is_stoned
    from .objects_defs import Prop
    from .props import has_property
    from .rules import apply_damage

    events: List[Event] = []
    if has_property(world, actor, Prop.ACID_RES):
        # C 1301: "This tastes %s." -- Hallucination ? "tangy" : "sour"
        taste = "tangy" if is_hallucinating(actor) else "sour"
        events.append(
            MessageEvent(
                f"This tastes {taste}."
                if actor.is_hero
                else f"{actor.name} smells {taste}."
            )
        )
    else:
        burn = (
            " a little" if item.blessed else (" a lot" if item.cursed else " like acid")
        )
        events.append(
            MessageEvent(
                f"This burns{burn}!" if actor.is_hero else f"{actor.name} burns{burn}!"
            )
        )
        dmg = _dice(rng, 2 if item.cursed else 1, 4 if item.blessed else 8)
        # C: Maybe_Half_Phys -- the hero's HALF_PHDAM prop is the C gate.
        if has_property(world, actor, Prop.HALF_PHDAM):
            dmg = max(1, dmg // 2)
        events += apply_damage(
            world, actor.id, dmg, DamageType.ACID, "potion of acid", rng=rng
        )
        # C 1310: exercise(A_CON, FALSE) -- the acid abuse (the hero only)
        if actor.is_hero:
            events += exercise(world, A_CON, False, rng)
    # C 1312-1313: if (Stoned) fix_petrification() -- the local tail
    if is_stoned(actor):
        events += _fix_petrification(world, actor)
    return events


def peffect_polymorph(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_polymorph (potion.c 1317-1330): You_feel("a little
    normal / strange.") + the !Unchanging gate + polyself (the blessed
    controlled arm collapses to the plain polyself -- the port has no
    POLY_CONTROLLED flags)."""
    from .objects_defs import Prop
    from .props import has_property

    events: List[Event] = [
        MessageEvent(
            f"You feel a little {'normal' if actor.hallucinating else 'strange'}."
            if actor.is_hero
            else f"{actor.name} feels a little strange."
        )
    ]
    if not has_property(world, actor, Prop.UNCHANGING):
        if not can_polymorph(world, actor):
            events.append(
                MessageEvent(
                    "You are unaffected."
                    if actor.is_hero
                    else f"{actor.name} is unaffected."
                )
            )
        else:
            events += polyself(world, actor.id, rng)
    return events


def peffect_sleeping(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_sleeping (potion.c 900-911): the Sleep_resistance /
    Free_action yawn arm + fall_asleep(-rn1(10, 25 - 12*bcsign), TRUE).
    The port's fall_asleep stand-in is ``put_to_sleep`` (the sleeping
    counter IS C's negative-multi sleep)."""
    from .objects_defs import Prop
    from .props import has_property
    from .rules import put_to_sleep

    events: List[Event] = []
    if has_property(world, actor, Prop.SLEEP_RES) or has_property(
        world, actor, Prop.FREE_ACTION
    ):
        events.append(
            MessageEvent("You yawn." if actor.is_hero else f"{actor.name} yawns.")
        )
    else:
        events.append(
            MessageEvent(
                "You suddenly fall asleep!"
                if actor.is_hero
                else f"{actor.name} suddenly falls asleep!"
            )
        )
        b = _bcsign(item)
        events += put_to_sleep(
            world, actor.id, _rn1(rng, 10, 25 - 12 * b), message=False
        )
    return events


def peffect_paralysis(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_paralysis (potion.c 880-898): the Free_action "stiffen
    momentarily" arm + the nomul(-(rn1(10, 25 - 12*bcsign))) freeze with
    C's "frozen by a potion" reason."""
    from .attrib import A_DEX, exercise
    from .hack import nomul
    from .objects_defs import Prop
    from .props import has_property

    events: List[Event] = []
    if has_property(world, actor, Prop.FREE_ACTION):
        events.append(
            MessageEvent(
                "You stiffen momentarily."
                if actor.is_hero
                else f"{actor.name} stiffens momentarily."
            )
        )
        return events
    b = _bcsign(item)
    events.append(
        MessageEvent(
            "Your feet are frozen to the floor!"
            if actor.is_hero
            else f"{actor.name} is frozen in place!"
        )
    )
    events += nomul(world, -_rn1(rng, 10, 25 - 12 * b))
    world.multi_reason = "frozen by a potion"
    world.nomovemsg = "You can move again."
    # C 896: exercise(A_DEX, FALSE)
    if actor.is_hero:
        events += exercise(world, A_DEX, False, rng)
    return events


def peffect_booze(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_booze (potion.c 770-792): the "Ooph!  This tastes
    like liquid fire!" line + the !blessed make_confused(d(2 + u.uhs,
    8), FALSE) + the healup(1) + the hunger += 10*(2+bcsign) +
    newuhs(FALSE) + the cursed pass-out nomul(-rnd(15)).  The port's
    Item has no odiluted flag, so the healup(1) always rides (C's
    !odiluted gate is vacuously true for the demo's booze)."""
    from .attrib import A_WIS, exercise
    from .hack import nomul
    from .hunger import lesshungry
    from .rules import apply_confusion, healup
    from .types import you

    events: List[Event] = [
        MessageEvent(
            "Ooph!  This tastes like liquid fire!"
            if actor.is_hero
            else f"{actor.name} burps."
        )
    ]
    hero = you(actor) if actor.is_hero else None
    if not item.blessed:
        # C: make_confused(itimeout_incr(HConfusion, d(2 + u.uhs, 8)), FALSE)
        uhs = int(you(actor).uhs) if hero else 0
        events += apply_confusion(
            world, actor.id, actor.confused + _dice(rng, 2 + uhs, 8), talk=False
        )
    events += healup(world, actor.id, 1)
    # C: u.uhunger += 10 * (2 + bcsign); newuhs(FALSE)
    if hero is not None:
        events += lesshungry(world, actor.id, 10 * (2 + _bcsign(item)), rng)
    # C 786: exercise(A_WIS, FALSE) -- the booze's wisdom abuse
    if actor.is_hero:
        events += exercise(world, A_WIS, False, rng)
    if item.cursed:
        events.append(
            MessageEvent(
                "You pass out." if actor.is_hero else f"{actor.name} passes out."
            )
        )
        events += nomul(world, -_rnd(rng, 15))
        world.multi_reason = "passing out"
        world.nomovemsg = "You awake with a headache."
    return events


def peffect_hallucination(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_hallucination (potion.c 695-714): the Halluc_resistance
    / already-hallucinating potion_nothing arms + make_hallucinated
    (itimeout_incr(HHallucination, rn1(200, 600 - 300*bcsign)), TRUE, 0)
    + the blessed / uncursed self-enlightenment roll (named skip: no
    enlightenment machinery)."""
    from .objects_defs import Prop
    from .props import has_property
    from .rules import apply_hallucination

    events: List[Event] = []
    if has_property(world, actor, Prop.HALLUC_RES):
        # C 698-700: the resistance arm -- potion_nothing + early return
        events.append(_PotionNothing())
        return events
    if actor.hallucinating:
        # C 701-703: the already-hallucinating arm -- potion_nothing,
        # but the make_hallucinated still runs (the timeout refreshes).
        events.append(_PotionNothing())
    b = _bcsign(item)
    events += apply_hallucination(
        world, actor.id, actor.hallucinating + _rn1(rng, 200, 600 - 300 * b)
    )
    # SKIP: potion.c 707-713 — needs enlightenment — the blessed / uncursed self-enlightenment roll (no enlightenment machinery)
    return events


def _self_invis_message(world: World) -> MessageEvent:
    """C: self_invis_message (potion.c 470-478) -- the hero's
    self-invisibility line: the Hallucination / See_invisible picks."""
    from .hacklib import is_hallucinating

    if is_hallucinating(world.hero):
        return MessageEvent("Far out, man!  You can't see yourself.")
    return MessageEvent("Gee!  All of a sudden, you can't see yourself.")


def peffect_invisibility(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_invisibility (potion.c 810-838): the Invis / Blind /
    BInvis potion_nothing arms + self_invis_message (823) + the HInvis
    timeout write (incr_itimeout(&HInvis, d(6 - 3*bcsign, 100) + 100),
    the blessed FROMOUTSIDE arm) + the cursed "your presence is known"
    aggravate arm.  The port's invisibility query is the computed prop
    (core.props.hero_invis); the HInvis timeout is the phase-A field on
    the hero extra; C's is_spell mummy-wrapping gate (816-819) is dead
    (the port's quaff is the potion path only)."""
    from .objects_defs import Prop
    from .props import add_timeout, hero_invis

    events: List[Event] = []
    if hero_invis(world) or actor.blind:
        # C: gp.potion_nothing++ -- the dispatcher's feel line covers it
        events.append(_PotionNothing())
    else:
        # C 823: self_invis_message (470-478)
        events.append(_self_invis_message(world))
    if actor.is_hero:
        add_timeout(
            world, actor, Prop.INVIS, _dice(rng, 6 - 3 * _bcsign(item), 100) + 100
        )
    # C 825-828: the blessed FROMOUTSIDE arm (rn2(HInvis ? 15 : 30)) --
    # the port's hero-invisibility intrinsic IS the computed prop, so the
    # blessed arm's only observable is the skip (the FROMOUTSIDE bit is
    # the worn / intrinsic contribution core.props already computes).
    if item.cursed:
        # C 830-837: the cursed aggravate + the FROMOUTSIDE clear
        events.append(
            MessageEvent(
                "For some reason, you feel your presence is known."
                if actor.is_hero
                else f"{actor.name} feels its presence is known."
            )
        )
        from .mcastu import aggravate

        aggravate(world, rng)
    return events


def peffect_see_invisible(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_see_invisible (potion.c 840-878): the taste line
    (the cursed "rotten / overripe" arm, the fruit-juice ladder) + the
    POT_FRUIT_JUICE hunger arm (856-860) + the !cursed make_blinded(0L,
    TRUE) cure + the HSee_invisible timeout write (rn1(100, 750)) +
    the blessed FROMOUTSIDE arm.  The set_mimic_blocking / see_monsters
    / newsym display half (871-877) is the named skip."""
    from .hacklib import is_hallucinating
    from .hunger import lesshungry
    from .objects_defs import Prop
    from .props import add_timeout
    from .rules import apply_blind

    events: List[Event] = []
    hero = actor.is_hero
    # C 847-860: the taste line + the fruit-juice hunger arm
    if item.cursed:
        # C 847-849: "Yecch!  This tastes %s." -- Hallucination ?
        # "overripe" : "rotten"
        taste = "overripe" if is_hallucinating(actor) else "rotten"
        events.append(
            MessageEvent(
                f"Yecch!  This tastes {taste}." if hero else f"{actor.name} gags."
            )
        )
    else:
        # C 850-855: the fruit-juice ladder -- the port has no
        # fruitname (the objname token), so the line keeps C's shape
        # with the object's own name (the port's demo naming)
        events.append(
            MessageEvent(
                "This tastes like fruit juice." if hero else f"{actor.name} drinks."
            )
        )
    if item.otyp == int(ObjType.POT_FRUIT_JUICE):
        # C 856-860: u.uhunger += (odiluted ? 5 : 10) * (2 + bcsign);
        # newuhs(FALSE) -- the port has no odiluted flag, so 10 rides.
        if hero:
            events += lesshungry(world, actor.id, 10 * (2 + _bcsign(item)), rng)
        return events
    if not item.cursed:
        # C 861-866: make_blinded(0L, TRUE) -- cure any blindness
        events += apply_blind(world, actor.id, 0)
    if actor.is_hero:
        # C 867-870: the blessed FROMOUTSIDE arm (rn2(permchance)) is
        # the port's named skip (the timeout IS the state); the
        # uncursed / blessed timeout write is live.
        add_timeout(world, actor, Prop.SEE_INVIS, _rn1(rng, 100, 750))
    # SKIP: potion.c 871-877 — needs map-display — the set_mimic_blocking / see_monsters / newsym display half
    return events


def peffect_water(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_water (potion.c 716-768): the uncursed
    "This tastes like %s." (hliquid) + u.uhunger += rnd(10) + newuhs arm;
    the blessed / cursed holy / unholy ladder behind the
    mon_hates_blessings (undead / demon) || A_CHAOTIC gate (726-767):
    the blessed acid-burn + lycanthropy cure + exercise(A_CON, FALSE) +
    the holy damage, the cursed "quite proud" + healup + you_were +
    exercise(A_CON, TRUE), the co-aligned awe / dread + the
    lycanthropy / exercise tails."""
    from .attrib import A_CON, A_WIS, exercise
    from .hunger import lesshungry
    from .rules import is_polymorphed
    from .mondata import hates_blessings
    from .monst_defs import A_CHAOTIC, A_LAWFUL, NON_PM
    from .objects_defs import Prop
    from .props import has_property
    from .rules import apply_damage, healup, make_sick
    from .types import you

    events: List[Event] = []
    if not item.blessed and not item.cursed:
        # C 719-724: pline("This tastes like %s.", hliquid("water"))
        # + u.uhunger += rnd(10) + newuhs(FALSE)
        events.append(
            MessageEvent(
                f"This tastes like {_hliquid(world, actor, 'water', rng)}."
                if actor.is_hero
                else f"{actor.name} drinks."
            )
        )
        if actor.is_hero:
            events += lesshungry(world, actor.id, _rnd(rng, 10), rng)
        return events
    # C 725: gp.potion_unkn++
    # C 726-727: the mon_hates_blessings (undead / demon) || A_CHAOTIC gate
    hero = actor.is_hero
    hates = actor.mdata is not None and hates_blessings(actor.mdata)
    align = world.hero_align if hero else A_LAWFUL
    if hates or align == A_CHAOTIC:
        if item.blessed:
            # C 728-739: the acid burn + exercise(A_CON, FALSE) + the
            # lycanthropy cure + losehp(d(2, 6))
            events.append(
                MessageEvent(
                    f"This burns like {_hliquid(world, actor, 'acid', rng)}!"
                    if hero
                    else f"{actor.name} burns."
                )
            )
            if hero:
                events += exercise(world, A_CON, False, rng)
                events += _water_lycan_cure(world, actor, rng)
            dmg = _dice(rng, 2, 6)
            if has_property(world, actor, Prop.HALF_PHDAM):
                dmg = (dmg + 1) // 2
            events += apply_damage(
                world,
                actor.id,
                dmg,
                DamageType.ACID,
                "potion of holy water",
                rng=rng,
            )
        elif item.cursed:
            # C 740-746: "quite proud" + healup(d(2, 6)) + you_were +
            # exercise(A_CON, TRUE)
            events.append(
                MessageEvent(
                    "You feel quite proud of yourself."
                    if hero
                    else f"{actor.name} feels proud."
                )
            )
            events += healup(world, actor.id, _dice(rng, 2, 6))
            if hero and you(actor).ulycn != NON_PM and not is_polymorphed(actor):
                from .were import you_were

                events += you_were(world, actor.id, rng)
            if hero:
                events += exercise(world, A_CON, True, rng)
        return events
    # C 747-767: the co-aligned half
    if item.blessed:
        # C 748-755: "full of awe" + make_sick(0L) + exercise(A_WIS/CON,
        # TRUE) + the were purification
        events.append(
            MessageEvent(
                "You feel full of awe." if hero else f"{actor.name} glows briefly."
            )
        )
        events += make_sick(world, actor.id, 0)
        if hero:
            events += exercise(world, A_WIS, True, rng)
            events += exercise(world, A_CON, True, rng)
            if you(actor).ulycn != NON_PM:
                from .were import you_unwere

                events += you_unwere(world, actor.id, True, rng)
    else:
        # C 756-766: the lawful arm's acid burn + "full of dread" +
        # the were change + exercise(A_CON, FALSE)
        if hero and world.hero_align == A_LAWFUL:
            events.append(
                MessageEvent(f"This burns like {_hliquid(world, actor, 'acid', rng)}!")
            )
            dmg = _dice(rng, 2, 6)
            if has_property(world, actor, Prop.HALF_PHDAM):
                dmg = (dmg + 1) // 2
            events += apply_damage(
                world,
                actor.id,
                dmg,
                DamageType.ACID,
                "potion of unholy water",
                rng=rng,
            )
        else:
            events.append(
                MessageEvent(
                    "You feel full of dread." if hero else f"{actor.name} shudders."
                )
            )
        if hero and you(actor).ulycn != NON_PM and not is_polymorphed(actor):
            from .were import you_were

            events += you_were(world, actor.id, rng)
        if hero:
            events += exercise(world, A_CON, False, rng)
    return events


def _hliquid(world: World, actor: Monster, liquidpref: str, rng) -> str:
    """C: hliquid (do_name.c 1509-1528) -- the hallucinating drinker's
    random liquid; the non-hallucinating drinker gets the prefix as-is.
    The port's table is C's hliquids[] (do_name.c 1497-1507, 40 rows)."""
    from .hacklib import is_hallucinating

    if not is_hallucinating(actor):
        return liquidpref
    return _HLIQUIDS[_rn2(rng, len(_HLIQUIDS))]


def _water_lycan_cure(world: World, actor: Monster, rng) -> List[Event]:
    """C's holy-water lycanthropy cure (potion.c 731-737): the
    "affinity to <beast> disappears!" line + the in-form unwere + the
    set_ulycn(NON_PM) cure."""
    from .hacklib_inflection import makeplural
    from .mkobj import is_ismnum
    from .monst import MONS, monname
    from .types import you
    from .were import set_ulycn

    events: List[Event] = []
    ulycn = you(actor).ulycn
    if is_ismnum(ulycn):
        row = MONS[ulycn]
        assert row is not None  # is_ismnum guarantees the row exists
        name = makeplural(monname(row))
        events.append(
            MessageEvent(
                f"Your affinity to {name} disappears!"
                if actor.is_hero
                else f"{actor.name}'s affinity to {name} disappears!"
            )
        )
        if actor.mdata is MONS[ulycn]:
            from .were import you_unwere

            events += you_unwere(world, actor.id, False, rng)
        set_ulycn(world, actor.id, -1)  # C: set_ulycn(NON_PM)
    return events


def peffect_oil(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_oil (potion.c 1259-1294): the lamplit fire arm (the
    "refreshing drink" for a fire-licker, the "burn your FACE" +
    losehp(d(vulnerable?4:2, 4)) otherwise) + the cursed "castor oil" /
    "That was smooth!" taste lines + exercise(A_WIS, good_for_you).
    The burn_away_slime tail (1287) is the timeout.c 447-453 port
    (core.timeout.burn_away_slime, over rules.make_slimed)."""
    from .attrib import A_WIS, exercise
    from .objects_defs import Prop
    from .props import has_property
    from .rules import apply_damage

    events: List[Event] = []
    good_for_you = False
    if item.lamplit:
        # C 1264-1287: the lamplit arm.  C's likes_fire(gy.youmonst.data)
        # is the fire-licker gate; the port's hero is never a
        # fire-licker, so the arm takes the burn branch.
        events.append(
            MessageEvent(
                "You burn your face." if actor.is_hero else f"{actor.name} burns."
            )
        )
        # C 1276-1279: vulnerable = !Fire_resistance || Cold_resistance
        vulnerable = not (
            has_property(world, actor, Prop.FIRE_RES)
            and not has_property(world, actor, Prop.COLD_RES)
        )
        dmg = _dice(rng, 4 if vulnerable else 2, 4)
        events += apply_damage(
            world,
            actor.id,
            dmg,
            DamageType.FIRE,
            "quaffing a burning potion of oil",
            rng=rng,
        )
        # C 1287: burn_away_slime (timeout.c 447-453) -- the slime
        # burns away off a slimed hero (the make_slimed(0L, ...) flip
        # prints the line; an unslimed actor gets no line).
        from .timeout import burn_away_slime

        events += burn_away_slime(world, actor.id)
    elif item.cursed:
        # C 1288-1289: "This tastes like castor oil."
        events.append(
            MessageEvent(
                "This tastes like castor oil."
                if actor.is_hero
                else f"{actor.name} gags."
            )
        )
    else:
        # C 1290-1291: "That was smooth!"
        events.append(
            MessageEvent(
                "That was smooth!" if actor.is_hero else f"{actor.name} drinks."
            )
        )
    # C 1293: exercise(A_WIS, good_for_you)
    if actor.is_hero:
        events += exercise(world, A_WIS, good_for_you, rng)
    return events


def peffect_speed(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_speed (potion.c 1051-1070): the Wounded_legs heal arm
    (named skip: no wounded-legs state) + speed_up(rn1(10, 100 +
    60*bcsign)) (the HFast timeout write; speed_up's own tail is the
    named skip -- the port has no speed state beyond the timeout) +
    the non-cursed "quickness feels very natural" intrinsic line."""
    from .objects_defs import Prop
    from .props import add_timeout

    events: List[Event] = []
    # C 1056-1061: the Wounded_legs heal arm -- named skip (no
    # wounded-legs state; the heal_legs(0) arm cannot be reached).
    # C 1063: speed_up(rn1(10, 100 + 60*bcsign)) -- the port's HFast
    # timeout IS the speed state the port has; speed_up's tail (the
    # nomul / moves bookkeeping) is the named skip (no speed system).
    if actor.is_hero:
        add_timeout(world, actor, Prop.FAST, _rn1(rng, 10, 100 + 60 * _bcsign(item)))
    # C 1065-1069: the non-cursed intrinsic-speed line
    if item.otyp == int(ObjType.POT_SPEED) and not item.cursed:
        events.append(
            MessageEvent(
                "Your quickness feels very natural."
                if actor.is_hero
                else f"{actor.name} feels quick."
            )
        )
    return events


def peffect_restore_ability(
    world: World, actor: Monster, item: Item, rng
) -> List[Event]:
    """C: peffect_restore_ability (potion.c 645-693): the cursed
    "Ulch!  This makes you feel mediocre!" line + the "good / better /
    great" ladder (the blessed unfixable_trouble_count gate, 658-661) +
    the ABASE -> AMAX recovery ladder (the random start, the
    ``!blessed`` break, 675-676) + the blessed level restore (687-691:
    the ``do { pluslvl(FALSE); } while (ulevel < ulevelmax &&
    otmp->blessed)`` loop).  The port's unfixable_trouble_count reads
    the phase-A status counters (Stoned / Slimed / Sick / Stunned /
    Confusion / Hallucination / Vomiting / Deaf); the Strangled /
    wounded-legs / weak-hunger terms are the port's named skips (no
    Strangled / wounded-legs state on the hero)."""
    from .attrib import A_MAX, abase, aexe, amax, set_abase, set_aexe
    from .objects_defs import Prop
    from .props import has_property
    from .types import you

    events: List[Event] = []
    if item.cursed:
        events.append(
            MessageEvent(
                "Ulch!  This makes you feel mediocre!"
                if actor.is_hero
                else f"{actor.name} feels mediocre."
            )
        )
        return events
    # C 658-661: pline("Wow!  This makes you feel %s!", (!otmp->blessed)
    # ? "good" : unfixable_trouble_count(FALSE) ? "better" : "great")
    if item.blessed:
        feel = "better" if _unfixable_trouble_count(world, actor, False) else "great"
    else:
        feel = "good"
    events.append(
        MessageEvent(
            f"Wow!  This makes you feel {feel}!"
            if actor.is_hero
            else f"{actor.name} feels {feel}."
        )
    )
    if has_property(world, actor, Prop.FIXED_ABIL):
        return events
    # C 662-680: the recovery ladder -- random start, raise every
    # attribute below its peak; the ``!blessed`` break (675-676) stops
    # after the FIRST found.
    i = _rn2(rng, A_MAX)
    for _ in range(A_MAX):
        lim = amax(actor, i)
        if abase(actor, i) < lim:
            set_abase(actor, i, lim)
            # reset stat abuse (but not exercise) to 0 as well
            set_aexe(actor, i, max(aexe(actor, i), 0))
            if not item.blessed:
                break
        i = (i + 1) % A_MAX
    # C 687-691: the level restore (the potion, not the spell): while
    # u.ulevel < u.ulevelmax, pluslvl(FALSE); the blessed arm loops
    # until the level is full.
    if (
        item.otyp == int(ObjType.POT_RESTORE_ABILITY)
        and you(actor).ulevel < you(actor).ulevelmax
    ):
        from .experience import pluslvl

        events += pluslvl(world, False, rng)
        while item.blessed and you(actor).ulevel < you(actor).ulevelmax:
            events += pluslvl(world, False, rng)
    return events


def _unfixable_trouble_count(world: World, actor: Monster, is_horn: bool) -> int:
    """C: unfixable_trouble_count (apply.c 4432-4471) -- the count of
    troubles the potion / horn CANNOT fix.  The port reads the phase-A
    status counters (the Monster fields); the Strangled / wounded-legs /
    weak-hunger terms (4440-4445) are the port's named skips (no
    Strangled / wounded-legs state on the hero), and the horn's TIMEOUT
    disjunct (``(!is_horn || (H* & ~TIMEOUT) != 0L)``) collapses to the
    port's counter truthiness (the port's counters are the C timeouts
    already)."""
    from .hacklib import is_confused, is_hallucinating, is_stoned, is_stunned

    trbl = 0
    if is_stoned(actor):
        trbl += 1
    if actor.slimed > 0:
        trbl += 1
    # C 4442-4445: the wounded-legs / weak-hunger terms (named skips --
    # no Strangled / wounded-legs state on the hero; the port's hunger
    # counter is not the C uhs state the term reads)
    if actor.sick > 0:
        trbl += 1
    if is_stunned(actor):
        trbl += 1
    if is_confused(actor):
        trbl += 1
    if is_hallucinating(actor):
        trbl += 1
    if actor.vomiting > 0:
        trbl += 1
    if actor.deaf > 0:
        trbl += 1
    return trbl


def peffect_enlightenment(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_enlightenment (potion.c 794-808): the cursed
    "uneasy feeling" arm (exercise(A_WIS, FALSE)) + the blessed INT /
    WIS adjattrib (+1) + do_enlightenment_effect (the named skip -- the
    port has no enlightenment machinery; the line it prints is the
    standing display skip)."""
    from .attrib import A_INT, A_WIS, adjattrib, exercise

    events: List[Event] = []
    if item.cursed:
        # C 797-800: gp.potion_unkn++ + You("have an uneasy feeling...")
        # + exercise(A_WIS, FALSE)
        events.append(
            MessageEvent(
                "You have an uneasy feeling..."
                if actor.is_hero
                else f"{actor.name} has an uneasy feeling."
            )
        )
        if actor.is_hero:
            events += exercise(world, A_WIS, False, rng)
        return events
    if item.blessed:
        # C 802-805: adjattrib(A_INT, 1, FALSE) + adjattrib(A_WIS, 1, FALSE)
        for attr in (A_INT, A_WIS):
            _changed, ev = adjattrib(world, attr, 1, 0, rng)
            events += ev
    # C 806: do_enlightenment_effect() -- the named skip (no
    # enlightenment machinery); the port prints nothing for it.
    return events


def peffect_object_detection(world: World, actor: Monster, item: Item, rng):
    """C: peffect_object_detection (potion.c 954-961): object_detect(otmp,
    0) -- the detector IS the flask.  Returns C's int (1 = nothing
    detected, the dopotion return-1 arm)."""
    if not actor.is_hero:
        # C's quaff is generic over the drinker, but object_detect's
        # pline ladder is u.*-shaped; a non-hero drinker is the
        # standing gated no-op (the quaff test pins it).
        return 0, []
    from .attrib import A_WIS, exercise

    events, detected = object_detect(world, actor, item)
    # C 959: exercise(A_WIS, TRUE) -- C's return-1 arm (nothing
    # detected) leaves before the exercise.
    if not detected:
        events += exercise(world, A_WIS, True, rng)
    return detected, events


def peffect_monster_detection(world: World, actor: Monster, item: Item, rng):
    """C: peffect_monster_detection (potion.c 913-952): the blessed
    HDetect_monsters timeout write + the monster_detect core.  Returns
    C's int (1 = nothing detected)."""
    from .attrib import A_WIS, exercise
    from .detect import monster_detect
    from .objects_defs import Prop
    from .props import add_timeout, timeout_left

    events: List[Event] = []
    if actor.is_hero and item.blessed:
        # C 919-929: the >= 300 repeated-use arm, then incr_itimeout.
        if timeout_left(world, actor, Prop.DETECT_MONSTERS) >= 300:
            i = 1
        else:
            i = _rn2(rng, 100) + 100
        add_timeout(world, actor, Prop.DETECT_MONSTERS, i)
    # C: the swallowed / underwater fall-through -- the port has no
    # swallow / water level state on the hero, so the blessed arm's
    # see_monsters walk is skipped and the detector core runs.
    if monster_detect(world, actor, item)[1]:
        return 1, events
    # C 950: exercise(A_WIS, TRUE) -- C's "nothing detected" arm returns
    # before the exercise, so it is the detected arm only.
    if actor.is_hero:
        events += exercise(world, A_WIS, True, rng)
    return 0, events


def peffect_gain_level(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: peffect_gain_level (potion.c 1082-1116): the cursed arm's
    Can_rise_up / goto_level ladder (named skip) + the pluslvl(FALSE)
    + the blessed rndexp arm (named skip: no rndexp)."""
    from .experience import pluslvl

    events: List[Event] = []
    if item.cursed:
        # SKIP: potion.c 1085-1109 — needs map-display — the cursed arm's Can_rise_up / goto_level shallower-level ladder
        events.append(
            MessageEvent(
                "You have an uneasy feeling."
                if actor.is_hero
                else f"{actor.name} seems uneasy."
            )
        )
        return events
    events += pluslvl(world, False, rng)
    # SKIP: potion.c 1114-1115 — needs experience — the blessed rndexp(TRUE) arm (no rndexp)
    return events


# The PEFFECTS table (the plan's decision 2: ObjType is the dispatch
# axis, C: peffects' switch on otmp->otyp, potion.c 1332-1425).  A
# table-known otyp OUTSIDE this table is a C peffect arm the port has
# not ported (C's switch has no default line: dopot just useups the
# flask) -- the quaff is then a no-op plus the useup.  The SPE_* rows
# of C's switch (the spell forms) are not here: the port's quaff is
# the potion path only.
PEFFECTS = {
    int(ObjType.POT_HEALING): peffect_healing,
    int(ObjType.POT_EXTRA_HEALING): peffect_extra_healing,
    int(ObjType.POT_FULL_HEALING): peffect_full_healing,
    int(ObjType.POT_CONFUSION): peffect_confusion,
    int(ObjType.POT_BLINDNESS): peffect_blindness,
    int(ObjType.POT_SICKNESS): peffect_sickness,
    int(ObjType.POT_GAIN_ABILITY): peffect_gain_ability,
    int(ObjType.POT_GAIN_ENERGY): peffect_gain_energy,
    int(ObjType.POT_ACID): peffect_acid,
    int(ObjType.POT_POLYMORPH): peffect_polymorph,
    int(ObjType.POT_SLEEPING): peffect_sleeping,
    int(ObjType.POT_PARALYSIS): peffect_paralysis,
    int(ObjType.POT_BOOZE): peffect_booze,
    int(ObjType.POT_HALLUCINATION): peffect_hallucination,
    int(ObjType.POT_INVISIBILITY): peffect_invisibility,
    int(ObjType.POT_SEE_INVISIBLE): peffect_see_invisible,
    int(ObjType.POT_WATER): peffect_water,
    int(ObjType.POT_RESTORE_ABILITY): peffect_restore_ability,
    int(ObjType.POT_OBJECT_DETECTION): peffect_object_detection,
    int(ObjType.POT_MONSTER_DETECTION): peffect_monster_detection,
    int(ObjType.POT_GAIN_LEVEL): peffect_gain_level,
    int(ObjType.POT_ENLIGHTENMENT): peffect_enlightenment,
    int(ObjType.POT_SPEED): peffect_speed,
    int(ObjType.POT_OIL): peffect_oil,
    int(ObjType.POT_FRUIT_JUICE): peffect_see_invisible,
}
# C's peffects switch has no default line: an otyp outside PEFFECTS is
# an un-ported arm -- the quaff is a no-op plus the useup (the port's
# standing shape, pinned by tests/test_potions.py's un-dispatched-row
# test).  The port-only PotionType members (SLEEPING_SICKNESS /
# CANCELLATION / INCREASE_AC / SEEING) ride the OLD quaff() ladder
# above, not this table.


def dopotion(world: World, actor: Monster, item: Item, rng) -> List[Event]:
    """C: dopotion (potion.c 617-641) -- the shared effect dispatcher.

    C's shape: ``peffects(otmp)`` runs the arm; a return >= 0 means
    the arm handled the "nothing detected" case (the detector's own
    feel line + useup already ran) and dopotion returns early; a
    return -1 falls through to the ``potion_nothing`` feel line and
    the ``makeknown`` / ``trycall`` disclosure split, then the useup.
    The port's arms return ``(c_int, events)`` (the C switch's return
    value + the lines) or a bare ``List[Event]``.  The disclosure split
    (627-638): a ``potion_nothing`` arm (the confusion / blindness /
    invisibility arms, which set the counter through the dispatcher's
    ``_PotionNothing`` marker) prints the "peculiar / normal feeling"
    line; the dknown / oc_name_known arm discloses the type (the
    ``_learn_potiontyp`` precedent of the read.c dispatcher) and
    awards 10 experience.  C's ``trycall`` half (637) is the named
    skip (the port has no trycall / item-call machinery)."""
    events: List[Event] = []
    otyp = item.otyp
    arm = PEFFECTS.get(otyp) if otyp else None
    nothing = False
    if arm is not None:
        result = arm(world, actor, item, rng)
        if isinstance(result, tuple):
            c_int, arm_events = result
            events += arm_events
            if c_int >= 0:
                # C: the return-1 arm (nothing detected) -- the
                # detector's own lines ran; no feel line, no useup here
                # (the caller's useup below still runs, as C's dopotion
                # useups at 639 on every path).
                useup(world, actor.id, item)
                return events
        else:
            # C 623: gp.potion_nothing -- the arms signal it through
            # the private marker; consume it here (it never reaches the
            # UI).
            nothing = any(isinstance(e, _PotionNothing) for e in result)
            events += [e for e in result if not isinstance(e, _PotionNothing)]
    # C 627-631: gp.potion_nothing -- the "peculiar / normal feeling" line
    if nothing:
        events.append(
            MessageEvent(
                "You have a %s feeling for a moment, then it passes."
                % ("normal" if actor.hallucinating else "peculiar")
                if actor.is_hero
                else f"{actor.name} has a feeling for a moment, then it passes."
            )
        )
    # C 632-638: the dknown / oc_name_known disclosure split
    if item.dknown and not type_name_known(world, otyp):
        from .experience import more_experienced
        from .rules import process_events

        if world.obj_tables is not None:
            process_events(
                world,
                [DiscoveryEvent(otyp=otyp, mark_known=True, mark_encountered=True)],
                rng,
            )
        more_experienced(world, 0, 10)
        # SKIP: potion.c 637 — needs display — the trycall half (the port has no trycall / item-call machinery)
    useup(world, actor.id, item)
    return events


def dodrink(world: World, monster_id: str, item_id: str, rng) -> List[Event]:
    """C: dodrink (potion.c 525-615) -- the #quaff command.

    The port's ``quaff()`` above is the command's entry (the front-end
    hands it the object id directly -- there is no getobj loop in the
    core); this wrapper lands C's two command-level gates: the
    Strangled refusal (530-533) and the worn-potion unwear (591-598,
    the port's owornmask stand-in).  The fountain / sink / water
    dungeon-feature arms (540-568) are the standing skip (no
    drinkfountain / drinksink)."""
    actor = world.actors[monster_id]
    # C: the Strangled refusal
    from .objects_defs import Prop
    from .props import has_property

    if has_property(world, actor, Prop.STRANGLED):
        return [
            MessageEvent(
                "If you can't breathe air, how can you drink liquid?"
                if actor.is_hero
                else f"{actor.name} cannot drink."
            )
        ]
    item = _find_potion(world, monster_id, item_id)
    if item is None:
        return [MessageEvent("You don't have such a potion.")]
    if item.quan <= 0:
        return [MessageEvent("The potion is empty.")]
    # C: the worn-potion unwear (591-598): a worn potion is unworn
    # before it is drunk (the port's owornmask stand-in).  The stack
    # split arm (592-594) is the standing skip (the port's useup
    # already handles quan > 1).
    if item.owornmask:
        from .worn import setworn

        setworn(actor, None, item.owornmask)
    # C: dopotion(otmp) -- the shared dispatcher
    return dopotion(world, actor, item, rng)


# ------------------------------------------------------------
# The dip / mix half (PLAN-ITEMS phase B, potion.c 1497-2792)
# ------------------------------------------------------------


def mixtype(o1: Item, o2: Item, rng) -> int:
    """C: mixtype (potion.c 2121-2209) -- the potion type when ``o1``
    is dipped in ``o2``; STRANGE_OBJECT (0) when the pair mixes into
    nothing.

    C's swap head (2127-2135): when ``o1`` is a potion and ``o2`` is
    one of the seven "strong" types (gain level / gain energy /
    healing / extra healing / full healing / enlightenment / fruit
    juice), the two otyps swap -- the ladder below is written for the
    STRONG type in the ``o1typ`` slot.  The port keeps C's ladder
    verbatim, switch for switch, including the two ``rn2(3)`` draws
    (gain_level+confusion -> booze / enlightenment;
    enlightenment+levitation -> gain level)."""
    o1typ = o1.otyp
    o2typ = o2.otyp
    # C 2127-2135: the swap head (o1 is a potion, o2 is a strong type)
    if o1.oclass == int(ObjClass.POTION) and o2typ in (
        int(ObjType.POT_GAIN_LEVEL),
        int(ObjType.POT_GAIN_ENERGY),
        int(ObjType.POT_HEALING),
        int(ObjType.POT_EXTRA_HEALING),
        int(ObjType.POT_FULL_HEALING),
        int(ObjType.POT_ENLIGHTENMENT),
        int(ObjType.POT_FRUIT_JUICE),
    ):
        o1typ, o2typ = o2typ, o1typ

    if o1typ in (
        int(ObjType.POT_HEALING),
        int(ObjType.POT_EXTRA_HEALING),
        int(ObjType.POT_FULL_HEALING),
        int(ObjType.UNICORN_HORN),
    ):
        # C 2138-2160: the healing fall-through + the unicorn-horn arm
        # (C's case labels share one switch body)
        if o1typ == int(ObjType.POT_HEALING) and o2typ == int(ObjType.POT_SPEED):
            return int(ObjType.POT_EXTRA_HEALING)
        if o2typ in (int(ObjType.POT_GAIN_LEVEL), int(ObjType.POT_GAIN_ENERGY)):
            if o1typ == int(ObjType.POT_HEALING):
                return int(ObjType.POT_EXTRA_HEALING)
            if o1typ == int(ObjType.POT_EXTRA_HEALING):
                return int(ObjType.POT_FULL_HEALING)
            return int(ObjType.POT_GAIN_ABILITY)
        if o2typ == int(ObjType.POT_SICKNESS):
            return int(ObjType.POT_FRUIT_JUICE)
        if o2typ in (
            int(ObjType.POT_HALLUCINATION),
            int(ObjType.POT_BLINDNESS),
            int(ObjType.POT_CONFUSION),
        ):
            return int(ObjType.POT_WATER)
    elif o1typ == int(ObjType.AMETHYST):
        # C 2161-2164: "a-methyst" == "not intoxicated"
        if o2typ == int(ObjType.POT_BOOZE):
            return int(ObjType.POT_FRUIT_JUICE)
    elif o1typ in (int(ObjType.POT_GAIN_LEVEL), int(ObjType.POT_GAIN_ENERGY)):
        # C 2165-2181
        if o2typ == int(ObjType.POT_CONFUSION):
            return (
                int(ObjType.POT_BOOZE)
                if _rn2(rng, 3)
                else int(ObjType.POT_ENLIGHTENMENT)
            )
        if o2typ == int(ObjType.POT_HEALING):
            return int(ObjType.POT_EXTRA_HEALING)
        if o2typ == int(ObjType.POT_EXTRA_HEALING):
            return int(ObjType.POT_FULL_HEALING)
        if o2typ == int(ObjType.POT_FULL_HEALING):
            return int(ObjType.POT_GAIN_ABILITY)
        if o2typ == int(ObjType.POT_FRUIT_JUICE):
            return int(ObjType.POT_SEE_INVISIBLE)
        if o2typ == int(ObjType.POT_BOOZE):
            return int(ObjType.POT_HALLUCINATION)
    elif o1typ == int(ObjType.POT_FRUIT_JUICE):
        # C 2182-2193
        if o2typ == int(ObjType.POT_SICKNESS):
            return int(ObjType.POT_SICKNESS)
        if o2typ in (int(ObjType.POT_ENLIGHTENMENT), int(ObjType.POT_SPEED)):
            return int(ObjType.POT_BOOZE)
        if o2typ in (int(ObjType.POT_GAIN_LEVEL), int(ObjType.POT_GAIN_ENERGY)):
            return int(ObjType.POT_SEE_INVISIBLE)
    elif o1typ == int(ObjType.POT_ENLIGHTENMENT):
        # C 2194-2205
        if o2typ == int(ObjType.POT_LEVITATION):
            if _rn2(rng, 3):
                return int(ObjType.POT_GAIN_LEVEL)
        elif o2typ == int(ObjType.POT_FRUIT_JUICE):
            return int(ObjType.POT_BOOZE)
        elif o2typ == int(ObjType.POT_BOOZE):
            return int(ObjType.POT_CONFUSION)
    return int(ObjType.STRANGE_OBJECT)


def _dip_hold_potion(world: World, mon: Monster, item: Item) -> Item:
    """C: hold_potion (potion.c 2242-2262) -- remove the (possibly
    transformed) item from the pack and re-insert it, possibly merging
    with a compatible stack.  C's ``near_capacity`` /
    ``pickup_burden`` dance (2248-2253, 2259) has no port observable
    (no capacity drop path here); the extract + re-insert IS the
    observable (the merge result)."""
    freeinv(world, mon.id, item)
    return addinv(world, mon.id, item)


def _dip_poof(world: World, mon: Monster, potion: Item) -> None:
    """C: poof (potion.c 2407-2413) -- the potion is used up; the
    dknown ``trycall`` disclosure half (2410-2411) is a named skip
    (no trycall / item-call machinery in the port)."""
    useup(world, mon.id, potion)


def _dip_worn(world: World, hero: Monster, otyp: int) -> bool:
    """The hero wears an item of type ``otyp`` (C: a uarm* slot scan).
    The alchemy smock (a cloak) is the only reader today."""
    from .objects_defs import W_ARMC
    from .worn import which_armor

    item = which_armor(world, hero, W_ARMC)
    return item is not None and item.otyp == otyp


def _dip_h2o(world: World, potion: Item, targobj: Item) -> bool:
    """C: H2Opotion_dip (potion.c 1497-1589) -- the BUC-change half of
    dipping an item into a potion of water.  Returns C's ``res``:
    TRUE when the water did something (the caller then poofs it).

    The blessed / cursed arms land (bless / curse / unbless / uncurse,
    1514-1535).  The uncursed ``water_damage`` arm (1536-1546) is a
    named skip; the glow / bknown display half (1552-1569) and the
    shop-price half (1570-1581) are named skips too."""
    from .mkobj import bless, curse, unbless, uncurse

    if potion is None or potion.otyp != int(ObjType.POT_WATER):
        return False
    func = None
    if potion.blessed:
        if targobj.cursed:
            func = uncurse
        elif not targobj.blessed:
            func = bless
    elif potion.cursed:
        if targobj.blessed:
            func = unbless
        elif not targobj.cursed:
            func = curse
    else:
        # SKIP: potion.c 1536-1546 -- needs water-damage -- the uncursed water_damage arm (gm.mentioned_water / makeknown(POT_WATER))
        pass
    if func is not None:
        # SKIP: potion.c 1552-1569 -- needs display -- the glow / bknown half (the hcolor aura line + targobj.bknown)
        # SKIP: potion.c 1570-1581 -- needs shop-billing -- the unpaid water shop-price half (alter_cost / costly_alteration)
        func(targobj)
        return True
    return False


def _dip_explode(world: World, hero: Monster, obj: Item, dmg: int, rng):
    """C: dip_potion_explosion (potion.c 2416-2438) -- the alchemic
    blast.  Returns ``(events, exploded)``: ``exploded`` is TRUE when
    the stack blew (the caller returns); the events carry C's inlined
    pline / wake / exercise / losehp stream.

    The gate (2419-2421): cursed, or acid, or burning oil, or the
    1-in-10 (1-in-30 with the alchemy smock) roll.  C's ``in_use``
    flag has no port field (the useupall below removes the item)."""
    from .attrib import A_STR, exercise
    from .monmove import wake_nearto_core
    from .rules import apply_damage
    from .weapon import BOLT_LIM

    smock = _dip_worn(world, hero, int(ObjType.ALCHEMY_SMOCK))
    if (
        obj.cursed
        or obj.otyp == int(ObjType.POT_ACID)
        or (obj.otyp == int(ObjType.POT_OIL) and obj.lamplit)
        or not _rn2(rng, 30 if smock else 10)
    ):
        events: List[Event] = []
        # C 2427: the BOOM! line (the Deaf gate: a deaf hero hears no
        # boom -- the port reads the deaf counter)
        events.append(
            MessageEvent(
                "You hear a muffled explosion." if hero.deaf else "BOOM!  They explode!"
            )
        )
        # C 2428: wake_nearto((BOLT_LIM + 1)^2)
        events += wake_nearto_core(world, hero.pos, (BOLT_LIM + 1) ** 2)
        # C 2429: exercise(A_STR, FALSE)
        events += exercise(world, A_STR, False, rng)
        # SKIP: potion.c 2430-2431 -- needs prop-system -- the potionbreathe vapour half (the breathless / haseyes gate + the generator driver)
        # C 2432: useupall -- the whole stack goes
        useupall(world, hero.id, obj)
        # C 2433-2434: losehp(dmg, "alchemic blast") -- non-physical
        events += apply_damage(
            world, hero.id, dmg, DamageType.MELEE, "alchemic blast", rng=rng
        )
        return events, True
    return [], False


def _dip_mix(world: World, hero: Monster, obj: Item, potion: Item, rng):
    """C: potion_dip's mix branch (potion.c 2503-2594) -- two different
    potions mixed.  Returns ``(events, done)``: ``done`` is C's
    ECMD_TIME (the mix consumed / transformed the stack)."""
    from .objnam import simple_typename, the

    events: List[Event] = []
    amt = obj.quan
    mixture = mixtype(obj, potion, rng)
    magic = (
        OBJECTS[mixture].magic
        if mixture != int(ObjType.STRANGE_OBJECT)
        else (OBJECTS[obj.otyp].magic or OBJECTS[potion.otyp].magic)
    )
    qbuf = "The"
    # C 2512-2532: the amt cap (diluted -> 2, magic -> 3..8, else 7..N)
    if amt > (2 if obj.odiluted else (3 if magic else 7)):
        if obj.odiluted:
            amt = 2
        elif magic:
            amt = _rnd(rng, min(amt, 8) - 2) + 2
        else:
            amt = _rnd(rng, amt - 6) + 6
        if amt < obj.quan:
            obj = splitobj(world, obj, amt)
            qbuf = f"{obj.quan} of the"
    # C 2533-2536: the mix line
    events.append(
        MessageEvent(
            f"{qbuf} {simpleonames(obj)} mixes with "
            f"{'one of ' if potion.quan > 1 else ''}"
            f"{the(simple_typename(world, potion.otyp))}..."
        )
    )
    # C 2538: useup the dippee
    useup(world, hero.id, potion)
    # C 2541: the explosion gate (amt + rnd(9))
    boom_events, exploded = _dip_explode(world, hero, obj, amt + _rnd(rng, 9), rng)
    events += boom_events
    if exploded:
        return events, True
    # C 2544-2546: the BUC / bknown reset
    obj.blessed = False
    obj.cursed = False
    obj.bknown = False
    if hero.blind or hero.hallucinating:
        obj.dknown = False
    # C 2548-2576: the outcome
    if mixture != int(ObjType.STRANGE_OBJECT):
        obj.otyp = mixture
    else:
        roll = 1 if obj.odiluted else _rnd(rng, 8)
        if roll == 1:
            obj.otyp = int(ObjType.POT_WATER)
        elif roll in (2, 3):
            obj.otyp = int(ObjType.POT_SICKNESS)
        elif roll == 4:
            # C 2562-2567: the random-pick arm -- a fresh potion of
            # any class, only its otyp survives; fixup_oil runs when
            # either side is oil, then C's obfree(otmp, 0) (the port's
            # delobj removes the unplaced pick from the registry).
            from .mkobj import fixup_oil, mkobj

            otmp = mkobj(world, rng, int(ObjClass.POTION), False, False)
            obj.otyp = otmp.otyp
            if obj.otyp == int(ObjType.POT_OIL) or otmp.otyp == int(ObjType.POT_OIL):
                fixup_oil(world, obj, otmp)
            delobj(world, otmp.id)
        else:
            # C 2570-2573: the mixture evaporates
            useupall(world, hero.id, obj)
            events.append(
                MessageEvent(
                    "The mixture glows brightly and evaporates."
                    if not hero.blind
                    else "The mixture evaporates."
                )
            )
            return events, True
    obj.odiluted = obj.otyp != int(ObjType.POT_WATER)
    # C 2578-2583: the look line (the hcolor colour word is a named
    # skip -- the port drops the colour)
    if obj.otyp == int(ObjType.POT_WATER) and not hero.hallucinating:
        events.append(
            MessageEvent(
                "The mixture bubbles, then clears."
                if not hero.blind
                else "The mixture bubbles."
            )
        )
    elif not hero.blind:
        events.append(MessageEvent("The mixture looks strange."))
    # C 2591-2592: freeinv + hold_potion (the merge result)
    _dip_hold_potion(world, hero, obj)
    return events, True


def potion_dip(world: World, hero: Monster, obj: Item, potion: Item, rng):
    """C: potion_dip (potion.c 2441-2792) -- called by dodip / dip_into
    after the object and the potion have been chosen.  Returns
    ``(events, spent)``: ``spent`` is C's ECMD_TIME (the mix / dip
    consumed a turn); False is ECMD_OK (the Klein-bottle / hands
    refusals, which spend no turn).

    The water / mix / lichen / towel / poison / acid / oil / lamp /
    unicorn-horn arms land.  The polymorph arm (2468-2502) is a named
    skip (no poly_obj / obj_unpolyable)."""
    from .objnam import cxname, the, xname

    events: List[Event] = []
    # C 2448-2451: the Klein bottle refusal (ECMD_OK, no turn)
    if potion is obj and potion.quan == 1:
        return [MessageEvent("That is a potion bottle, not a Klein bottle!")], False
    # C 2458: pickup_prev clear (the port's freeinv / addinv carry it)
    obj.pickup_prev = False

    # C 2460-2467: the water arm
    if potion.otyp == int(ObjType.POT_WATER):
        if _dip_h2o(world, potion, obj):
            _dip_poof(world, hero, potion)
            return events, True
    # SKIP: potion.c 2468-2502 -- needs poly -- the polymorph arm (poly_obj / obj_unpolyable / the polypiles conduct counter)
    # C 2503-2594: the mix arm
    elif obj.oclass == int(ObjClass.POTION) and obj.otyp != potion.otyp:
        mix_events, done = _dip_mix(world, hero, obj, potion, rng)
        events += mix_events
        return events, done

    # C 2596-2606: the lichen corpse + acid arm
    if (
        potion.otyp == int(ObjType.POT_ACID)
        and obj.otyp == int(ObjType.CORPSE)
        and obj.corpsenm == PM_LICHEN
    ):
        events.append(
            MessageEvent(
                f"The {cxname(obj)} turns "
                f"{'wrinkled' if hero.blind else 'red'} around the edges."
            )
        )
        # SKIP: potion.c 2603-2604 -- needs display -- the dknown trycall disclosure half
        return events, True

    # C 2608-2613: the towel + water arm
    if potion.otyp == int(ObjType.POT_WATER) and obj.otyp == int(ObjType.TOWEL):
        events.append(MessageEvent("The towel soaks it up!"))
        _dip_poof(world, hero, potion)
        return events, True

    # C 2615-2636: the poison coating arms
    if is_poisonable(obj):
        if potion.otyp == int(ObjType.POT_SICKNESS) and not obj.opoisoned:
            events.append(
                MessageEvent(
                    f"{the(xname(world, potion))} forms a coating on "
                    f"{the(xname(world, obj))}."
                )
            )
            obj.opoisoned = True
            _dip_poof(world, hero, potion)
            return events, True
        elif (
            obj.opoisoned
            and not permapoisoned(obj)
            and potion.otyp
            in (
                int(ObjType.POT_HEALING),
                int(ObjType.POT_EXTRA_HEALING),
                int(ObjType.POT_FULL_HEALING),
            )
        ):
            events.append(
                MessageEvent(f"A coating wears off {the(xname(world, obj))}.")
            )
            obj.opoisoned = False
            _dip_poof(world, hero, potion)
            return events, True

    # C 2638-2643: the acid erode arm
    if potion.otyp == int(ObjType.POT_ACID):
        from .worn import EF_GREASE, ERODE_CORRODE, erode_obj

        _ev, code = erode_obj(world, obj, None, ERODE_CORRODE, EF_GREASE, rng)
        if code != 0:  # C: != ER_NOTHING
            _dip_poof(world, hero, potion)
            return events, True

    # C 2645-2686: the oil arm
    if potion.otyp == int(ObjType.POT_OIL):
        from .rules import make_glib
        from .weapon import is_ammo, is_weptool
        from .worn import is_corrodeable, is_rustprone

        wisx = False
        more_dips = False
        if potion.lamplit:
            # C 2648-2649: the burning potion of oil sets the dippee
            # on fire (fire_damage(obj, TRUE, ux, uy)); the return
            # value is ignored -- wisx stays FALSE and the useup tail
            # below runs as usual.
            from .destroy import fire_damage

            fd_events, _destroyed = fire_damage(
                world, obj, True, hero.pos[0], hero.pos[1], rng
            )
            events += fd_events
        elif potion.cursed:
            events.append(
                MessageEvent("The potion spills and covers your fingers with oil.")
            )
            events += make_glib(world, hero.id, hero.glib + _dice(rng, 2, 10))
        elif obj.oclass != int(ObjClass.WEAPON) and not is_weptool(obj):
            # C 2654-2656: the non-weapon falls through to more_dips
            more_dips = True
        elif (
            (not is_rustprone(obj) and not is_corrodeable(obj))
            or is_ammo(obj)
            or (not obj.oeroded and not obj.oeroded2)
        ):
            # C 2663-2668: uses up the potion, no grease set
            events.append(MessageEvent(f"The {obj.name} gleams with an oily sheen."))
        else:
            # C 2669-2680: the de-rust / de-corrode arm
            events.append(
                MessageEvent(
                    f"The {obj.name} feels less "
                    f"{'corroded and rusty' if obj.oeroded and obj.oeroded2 else ('rusty' if obj.oeroded else 'corroded')}."
                )
            )
            if obj.oeroded > 0:
                obj.oeroded -= 1
            if obj.oeroded2 > 0:
                obj.oeroded2 -= 1
            wisx = True
        if not more_dips:
            events += _dip_exercise_wis(world, hero, wisx, rng)
            if potion.dknown:
                # SKIP: potion.c 2682-2683 -- needs display -- the makeknown(potion->otyp) disclosure half
                pass
            useup(world, hero.id, potion)
            return events, True

    # C 2689-2724: the lamp-filling arm
    if obj.otyp in (int(ObjType.OIL_LAMP), int(ObjType.MAGIC_LAMP)) and (
        potion.otyp == int(ObjType.POT_OIL)
    ):
        if obj.lamplit or potion.lamplit:
            # SKIP: potion.c 2695 -- needs zap-explode -- the explode(ux, uy, 11, d(6,6), EXPL_FIERY) arm
            useup(world, hero.id, potion)
            return events, True
        if obj.otyp == int(ObjType.MAGIC_LAMP) and obj.spe == 0:
            obj.otyp = int(ObjType.OIL_LAMP)
            obj.age = 0
        if obj.age > 1000:
            events.append(MessageEvent(f"The {obj.name} is full."))
        else:
            events.append(MessageEvent(f"You fill the {obj.name} with oil."))
            obj.age += (3 if potion.odiluted else 4) * potion.age // 2
            if obj.age > 1500:
                obj.age = 1500
            useup(world, hero.id, potion)
            events += _dip_exercise_wis(world, hero, True, rng)
        if potion.dknown:
            # SKIP: potion.c 2719-2720 -- needs display -- the makeknown(POT_OIL) disclosure half
            pass
        obj.spe = 1
        return events, True

    # C 2727-2788: the unicorn horn / amethyst mix arm
    if obj.otyp in (int(ObjType.UNICORN_HORN), int(ObjType.AMETHYST)):
        mixture = mixtype(obj, potion, rng)
        if mixture != int(ObjType.STRANGE_OBJECT):
            # SKIP: potion.c 2746 -- needs shop-billing -- the costly_alteration(COST_NUTRLZ) shop-degradation half
            single = potion
            if potion.quan > 1:
                single = splitobj(world, potion, 1)
            single.otyp = mixture
            single.blessed = False
            if mixture == int(ObjType.POT_WATER):
                single.cursed = False
                single.odiluted = False
            else:
                single.cursed = obj.cursed
            single.bknown = False
            single.dknown = False
            # SKIP: potion.c 2755-2782 -- needs display -- the observe_object / hcolor colour / docall disclosure half
            _dip_hold_potion(world, hero, single)
            return events, True

    events.append(MessageEvent("Interesting..."))
    return events, True


def _dip_exercise_wis(world: World, hero: Monster, wisx: bool, rng):
    """C: exercise(A_WIS, wisx) (potion.c 2681 / 2717) -- the port's
    attrib.exercise (the A_WIS arm)."""
    from .attrib import A_WIS, exercise

    return exercise(world, A_WIS, wisx, rng)


def dodip(world: World, hero_id: str, obj_id: str, potion_id: str, rng):
    """C: dodip (potion.c 2266-2372) -- the #dip command.  The port's
    front-end hands the two object ids directly (there is no getobj
    loop in the core); the fountain / sink / pool arms (2310-2363) are
    named skips (no fountain.c / dipsink / water_damage).  Returns
    ``(events, spent)``."""
    hero = world.actors[hero_id]
    obj = world.items.get(obj_id)
    potion = world.items.get(potion_id)
    if obj is None or potion is None:
        return [MessageEvent("You don't have such an item.")], False
    # SKIP: potion.c 2310-2363 -- needs fountain -- the fountain / sink / pool dip arms (dipfountain / dipsink / water_damage)
    return potion_dip(world, hero, obj, potion, rng)


def dip_into(world: World, hero_id: str, obj_id: str, potion_id: str, rng):
    """C: dip_into (potion.c 2378-2405) -- #altdip, the same two
    objects asked in the opposite order.  The port's front-end hands
    the ids directly; the cmdq_peek guard (2384-2387) is C's command
    queue (no port equivalent).  Returns ``(events, spent)``."""
    hero = world.actors[hero_id]
    obj = world.items.get(obj_id)
    potion = world.items.get(potion_id)
    if obj is None or potion is None:
        return [MessageEvent("You don't have such an item.")], False
    if potion.oclass != int(ObjClass.POTION):
        return [MessageEvent("You can't dip into that.")], False
    return potion_dip(world, hero, obj, potion, rng)


# ------------------------------------------------------------
# potionhit (potion.c 1625-1928): a broken potion's contents
# ------------------------------------------------------------


def potionhit_events(
    world: World, mon: Monster, item: Item, how: int, rng
) -> List[Event]:
    """Drive ``potionhit`` through ``rules.run_effects`` and return the
    applied event stream (the plain-function driver for the call sites
    that are not themselves generators: toss_up, thitmonst's potion
    arm, ohitmon, m_throw's hero branch)."""
    from .rules import run_effects

    _value, applied = run_effects(world, potionhit(world, mon, item, how, rng), rng)
    return applied


# POTHIT_* (obj.h 475-478): HERO_BASH 0, HERO_THROW 1,
# MONST_THROW 2, OTHER_THROW 3.  ``your_fault = (how <=
# POTHIT_HERO_THROW)`` (1).
POTHIT_HERO_BASH = 0
POTHIT_HERO_THROW = 1
POTHIT_MONST_THROW = 2
POTHIT_OTHER_THROW = 3
#
# The function is an effect-yielding producer (the mhitm protocol):
# it yields intents and the driver (``rules.run_effects``) applies
# them before the switch resumes, so the death reads below a damage
# yield see applied state.  The item is consumed at the end (C's
# ``obfree(obj, (struct obj *) 0)``, 1927) via ``invent.delobj`` --
# callers that re-read the object afterwards must not.
#
# Named skips inside the switch (the ledger, anchored here):
#   SKIP: potion.c 1645-1651 — needs mon-worn-gear — the saddle-hit lottery's ``misc_worn_check & W_SADDLE`` head (which_armor is the stand-in)
#   SKIP: potion.c 1675-1676 — needs wake — the ``rn2(5) && mon->mhp > 1 && !hit_saddle`` shard-damage ``mon->mhp--``
#   SKIP: potion.c 1680-1681 — needs display — the ``Tobjnam(obj, "evaporate")`` line (the port's naming)
#   SKIP: potion.c 1685-1688 — needs zap-explode — the hero oil ``explode_oil`` arm (lamplit only)
#   SKIP: potion.c 1910-1911 — needs display — the ``else if (obj->dknown && cansee(tx, ty))`` trycall half of the potionbreathe tail
#   SKIP: potion.c 1913-1926 — needs shop-billing — the ``*u.ushops && obj->unpaid`` shop arm
#   SKIP: potion.c 1823-1825 — needs monster-blind — the ``mon_perma_blind`` gate of the BLINDNESS arm
#   SKIP: potion.c 1783-1800 — needs invisibility — the POT_INVISIBILITY arm's ``map_invisible`` / ``canspotmon`` halves
#   SKIP: potion.c 1727-1903 — needs display — the ``wake_nearto`` / ``shieldeff`` / ``monstseesu`` display halves of the monster switch
#   SKIP: potion.c 1743-1744 — needs pestilence — the ``PM_PESTILENCE`` ``goto do_illness`` arm (no pestilence row)
#   SKIP: potion.c 1759-1766 — needs pestilence — the SICKNESS arm's ``dmgtype(AD_DISE) / dmgtype(AD_PEST)`` disjuncts
#   SKIP: potion.c 1831-1864 — needs blessings — the POT_WATER ``mon_hates_blessings`` / gremlin ``split_mon`` / iron-golem rust arms
#   SKIP: potion.c 1885-1886 — needs bhitm — the monster POT_POLYMORPH arm (``bhitm(mon, obj)``; the port's _zap_polymorph shape)
#   SKIP: potion.c 1690-1692 — needs display — the hero POT_POLYMORPH ``You_feel`` line + ``polyself`` (Unchanging / Antimagic gates)
#   SKIP: potion.c 1694-1703 — needs display — the hero POT_ACID ``This burns`` line + ``losehp`` (Maybe_Half_Phys)
#   SKIP: potion.c 1715-1726 — needs saddle-glow — the saddle ``H2Opotion_dip`` arm (the water-damage half)
#   SKIP: potion.c 1802-1807 — needs sleep — the SLEEPING arm's ``sleep_monst`` + ``slept_monst`` tail
#   SKIP: potion.c 1809-1815 — needs mfrozen — the PARALYSIS arm's ``paralyze_monst`` (mcanmove / mfrozen pair)
#   SKIP: potion.c 1817-1820 — needs speed-system — the POT_SPEED ``mon_adjust_speed(mon, 1, obj)`` arm
#   SKIP: potion.c 1778-1782 — needs resistances — the CONFUSION / BOOZE ``resist(mon, POTION_CLASS, 0, NOTELL)`` gate
#   SKIP: potion.c 1749-1758 — needs healmon — the do_healing arm's ``healmon(mon, mon->mhpmax, 0)`` + ``mcureblindness``
#   SKIP: potion.c 1870-1883 — needs acid — the monster POT_ACID ``resists_acid`` / ``resist`` / ``monkilled`` arms
#   SKIP: potion.c 1866-1869 — needs zap-explode — the monster POT_OIL ``explode_oil`` arm


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)`` through the 0-based ``randint(0, n - 1)`` house rule."""
    return rng.randint(0, n - 1)


def _rn1(rng, n: int, off: int) -> int:
    """C ``rn1(n, off)``: rn2(n) + off (the phase-A peffect arms' draw)."""
    return _rn2(rng, n) + off


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: 1..n."""
    return _rn2(rng, n) + 1


def _healmon(world: World, mon: Monster, amt: int, overheal: int = 0) -> int:
    """C: healmon (mon.c 4605-4623) -- the monster-side heal.

    ``mhp + amt > mhpmax + overheal`` caps at ``mhpmax += overheal``;
    else ``mhp += amt`` and ``mhpmax`` grows to meet it.  Returns the
    hp gained.  (The hero arm routes through ``healup`` -- the port's
    ``rules.heal`` -- and is not called here.)"""
    oldhp = mon.hp
    if mon.hp + amt > mon.max_hp + overheal:
        mon.max_hp += overheal
        mon.hp = mon.max_hp
    else:
        mon.hp += amt
        if mon.hp > mon.max_hp:
            mon.max_hp = mon.hp
    return mon.hp - oldhp


def _mcureblindness(mon: Monster) -> None:
    """C: mcureblindness (muse.c 2872-2880) -- restore sight.

    The port folds C's ``mcansee`` / ``mblinded`` pair into the one
    ``Monster.blind`` counter (C's ``if (!mon->mcansee)`` is
    ``blind > 0`` here).  C's ``verbos && haseyes(mon->data)`` "X can
    see again." line rides the display half (named skip, potion.c
    1727-1903's family)."""
    if mon.blind:
        mon.blind = 0


def _resist(mon: Monster, rng) -> bool:
    """C: resist (zap.c 6114-6170) -- the mr lottery, in the
    ``POTION_CLASS`` call shape every potionhit site uses (C passes
    ``POTION_CLASS, 0, NOTELL``): ``alev`` POTION_CLASS's 6, ``dlev``
    the monster's level capped at 50 / floored at 1, resisted when
    ``rn2(100 + alev - dlev) < mon->data->mr``.

    C's ``damage`` parameter is 0 at every call site, so its halving
    arm (``(damage + 1) / 2``) never fires here and the port does not
    carry it; the ``tell`` / ``shieldeff_mon`` display half is a named
    skip.  A flat-stat fixture (``mdata is None``) has no ``mr`` row
    to read, so the lottery is not drawn and the answer is "not
    resisted" -- the port does not dereference a PerMonst C assumes."""
    if mon.mdata is None:
        return False
    alev = 6  # POTION_CLASS
    dlev = mon.m_lev
    if dlev > 50:
        dlev = 50
    elif dlev < 1:
        dlev = 1
    return _rn2(rng, 100 + alev - dlev) < mon.mdata.mr


def _sleep_monst(mon: Monster, amt: int, how: int, rng) -> bool:
    """C: sleep_monst (mhitm.c 1223-1246) -- return 1 if affected.

    ``resists_sleep`` / ``defended(AD_SLEE)`` / ``resist(how)`` gates,
    then the freeze: ``mfrozen = min(amt + mfrozen, 127)`` and
    ``mcanmove = 0``.  The port's single freeze counter is
    ``Monster.stuck`` -- the standing mcanmove / mfrozen stand-in (0
    is "can move", a positive value is the frozen turns) -- so C's
    ``amt += mon->mfrozen`` adds nothing under the ``mcanmove`` gate."""
    from . import mondata as _mondata

    if mon.mdata is not None and _mondata.resists_sleep(mon):
        return False
    if how >= 0 and _resist(mon, rng):
        return False
    if mon.stuck == 0:  # C: mon->mcanmove
        if amt > 0:
            mon.stuck = min(amt, 127)  # C: mcanmove = 0, mfrozen = amt
        else:
            mon.sleeping = 1
        return True
    return False


def _paralyze_monst(mon: Monster, amt: int) -> None:
    """C: paralyze_monst (mhitm.c 1210-1219) -- the freeze (C's
    ``mcanmove = 0`` / ``mfrozen = amt`` pair is the port's one
    ``stuck`` counter)."""
    if amt > 127:
        amt = 127
    mon.stuck = amt  # C: mcanmove = 0, mfrozen = amt
    mon.meating = 0
    # C's ``mstrategy &= ~STRAT_WAITFORU`` rides the strategy half
    # (named skip, potion.c 1727-1903's family).


def _wakeup(mon: Monster, via_attack: bool) -> None:
    """C: wakeup (mon.c 4342-4372) -- clear the sleep, anger on attack.

    Reduced to the port's state: ``sleeping = 0`` (the C clear reads
    through ``finish_meating`` / ``seemimic`` / ``growl`` /
    ``setmangry`` -- named skip, potion.c 1727-1903's family).  C's
    wakeup touches ONLY ``msleeping``: the freeze (the port's ``stuck``
    stand-in for mcanmove / mfrozen) and the confusion (``confused``)
    the switch just set survive it."""
    mon.sleeping = 0
    if via_attack:
        mon.mpeaceful = False
        mon.mavenge = True


# C's ``killed`` (mon.c 3477) and ``monkilled`` (mon.c 3382) have no
# home of their own here any more: the death is not a call but the
# DamageEvent intent's apply_damage, whose ``source`` carries C's
# pick -- the hero's id for ``killed`` (xkilled, the hero's kill), the
# empty string for ``monkilled`` (no kill credit).  (The old pair
# called ``apply_damage(..., amount=0)``, which apply_damage refuses,
# so the kill path -- the DeathEvent, the mvitals counter, the kill XP
# and the death hook -- never ran.)


# C: potion.c 1478-1485 -- the bottle-name tables (ROLL_FROM picks a
# random entry; the port's SeqRng / random.Random draw reads the
# table by index, the same shape as the other ROLL_FROM tables).
_BOTTLENAMES = ("bottle", "phial", "flagon", "carafe", "flask", "jar", "vial")
_HBOTTLENAMES = (
    "jug",
    "pitcher",
    "barrel",
    "tin",
    "bag",
    "box",
    "glass",
    "beaker",
    "tumbler",
    "vase",
    "flowerpot",
    "pan",
    "thingy",
    "mug",
    "teacup",
    "teapot",
    "keg",
    "bucket",
    "thermos",
    "amphora",
    "wineskin",
    "parcel",
    "bowl",
    "ampoule",
)


def _bottlename(world: World, rng) -> str:
    """C: bottlename (potion.c 1488-1494) -- a random bottle name."""
    table = _HBOTTLENAMES if world.hero.hallucinating else _BOTTLENAMES
    return table[_rn2(rng, len(table))]


def _half_gas_damage(world: World) -> bool:
    """C: Half_gas_damage (youprop.h 405-406) -- a wet towel worn as
    eyewear (``ublindf`` with ``otyp == TOWEL && spe > 0``).  The port
    has no blindfold slot (PLAN-DROP.md drops WORN_BLINDF); the worn
    eyewear scan is the W_TOOL half, the same stand-in detect.py's
    fund uses."""
    from .objects_defs import W_TOOL

    for item in world.hero.inventory:
        if item.owornmask & W_TOOL and item.otyp == int(ObjType.TOWEL) and item.spe > 0:
            return True
    return False


def _breathe_ability(world: World, item: Item, rng) -> List[Event]:
    """C: potionbreathe 1950-1976 (RESTORE / GAIN_ABILITY).  Cursed:
    the smell / eyes-sting ladder (breathless / haseyes, eyecount for
    the plural).  Otherwise ``i = rn2(A_MAX)`` and walk ``ABASE(i) <
    AMAX(i)`` raising, stopping on the first raise unless blessed."""
    from . import mondata as _mondata
    from .attrib import A_MAX, abase, amax, set_abase
    from .hacklib_inflection import makeplural, vtense

    hero = world.hero
    if item.cursed:
        if hero.mdata is not None and not _mondata.breathless(hero.mdata):
            return [MessageEvent("Ulch!  That potion smells terrible!")]
        if hero.mdata is not None and _mondata.haseyes(hero.mdata):
            eyes = "eye"  # C: body_part(EYE) -- "eye" for the human hero
            if _mondata.eyecount(hero.mdata) != 1:
                eyes = makeplural(eyes)
            return [MessageEvent(f"Your {eyes} {vtense(eyes, 'sting')}!")]
        return []
    i = _rn2(rng, A_MAX)
    for _ in range(A_MAX):
        if abase(hero, i) < amax(hero, i):
            set_abase(hero, i, abase(hero, i) + 1)
            if not item.blessed:
                return []  # C: isdone = !(obj->blessed)
        i = (i + 1) % A_MAX
    return []


def _breathe_heal(world: World, rng) -> List[Event]:
    """C: potionbreathe 1977-2006 (FULL / EXTRA / HEALING fallthrough).
    ``+1`` hp (the poly form's ``mh`` and the human ``uhp`` -- the
    port's one ``hp`` field, capped at ``max_hp``), ``cureblind`` by
    BUC (FULL always, EXTRA unless cursed, HEALING if blessed), then
    ``exercise(A_CON, TRUE)``.  C's ``make_blinded(0L, !u.ucreamed)`` /
    ``make_deaf`` cure-blind half has no port state (named skip)."""
    from .attrib import A_CON, exercise

    hero = world.hero
    # SKIP: potion.c 2001-2004 — needs prop-system — the cureblind ``make_blinded(0L, !u.ucreamed)`` / ``make_deaf(0L, TRUE)`` half (no ucreamed / deaf state)
    if hero.hp < hero.max_hp:
        hero.hp += 1
    return exercise(world, A_CON, True, rng)


def potionbreathe(
    world: World, item: Item, rng
) -> Generator[List[Event], List[Event], None]:
    """C: potionbreathe (potion.c 1932-2118) -- vapours inhaled by
    the hero, or getting in his eyes.  An effect-yielding producer:
    the exercise / nomul / you_were delegations yield their events
    (the driver applies them before the switch resumes), the hp
    writes are direct (C's ``u.uhp++`` / ``u.mh++`` / sickness
    ``u.uhp -= 5`` floors -- no message, no cap dance).

    ``switch (Half_gas_damage ? TOWEL : obj->otyp)``: the wet-towel
    head prints the harmless line and breaks (the naming half --
    ``makeknown`` / ``trycall`` at 2111-2115 -- is a named skip).

    Named skips inside the switch (the ledger, anchored here):
    - INVISIBILITY (2033-2040): the ``!Blind && !Invis`` ``kn++`` /
      See_invisible line -- the port's hero invisibility is a
      computed prop, not a counter.
    - BLINDNESS (2071-2079): ``make_blinded(itimeout_incr(BlindedTimeout, rnd(5)))``
      + the vision_clears line -- no hero blind timeout state.
    - SPEED (2065-2070): ``incr_itimeout(&HFast, rnd(5))`` -- no hero
      fast timeout state (the exercise(A_DEX, TRUE) IS live).
    - WATER (2080-2091): the gremlin ``split_mon`` arm (no split_mon
      home) -- the lycanthropy arms ARE live (you_unwere / you_were).
    """
    from . import mondata as _mondata
    from .attrib import A_CON, A_DEX, exercise
    from .hack import nomul
    from .hacklib import is_confused
    from .rules import apply_confusion
    from .objects_defs import Prop
    from .props import has_property
    from .role import PM_HEALER, role_if
    from .rules import is_polymorphed

    hero = world.hero
    otyp = item.otyp
    if _half_gas_damage(world):
        yield [MessageEvent("Some vapor passes harmlessly around you.")]
        return
    if otyp in (int(ObjType.POT_RESTORE_ABILITY), int(ObjType.POT_GAIN_ABILITY)):
        yield _breathe_ability(world, item, rng)
        return
    if otyp in (
        int(ObjType.POT_FULL_HEALING),
        int(ObjType.POT_EXTRA_HEALING),
        int(ObjType.POT_HEALING),
    ):
        yield _breathe_heal(world, rng)
        return
    if otyp == int(ObjType.POT_SICKNESS):
        if not role_if(world, PM_HEALER):
            if hero.hp <= 5:
                hero.hp = 1
            else:
                hero.hp -= 5
            yield exercise(world, A_CON, False, rng)
        return
    if otyp == int(ObjType.POT_HALLUCINATION):
        yield [MessageEvent("You have a momentary vision.")]
        return
    if otyp in (int(ObjType.POT_CONFUSION), int(ObjType.POT_BOOZE)):
        if not is_confused(hero):
            yield [MessageEvent("You feel somewhat dizzy.")]
        # C: make_confused(itimeout_incr(HConfusion, rnd(5)), FALSE) --
        # the port's apply_confusion adds (max()) the absolute duration
        yield apply_confusion(world, hero.id, _rnd(rng, 5))
        return
    if otyp == int(ObjType.POT_PARALYSIS):
        if not has_property(world, hero, Prop.FREE_ACTION):
            yield [MessageEvent("Something seems to be holding you.")]
            yield nomul(world, -_rnd(rng, 5))
            world.multi_reason = "frozen by a potion"
            yield exercise(world, A_DEX, False, rng)
        else:
            yield [MessageEvent("You stiffen momentarily.")]
        return
    if otyp == int(ObjType.POT_SLEEPING):
        if not has_property(world, hero, Prop.FREE_ACTION) and not has_property(
            world, hero, Prop.SLEEP_RES
        ):
            yield [MessageEvent("You feel rather tired.")]
            yield nomul(world, -_rnd(rng, 5))
            world.multi_reason = "sleeping off a magical draught"
            yield exercise(world, A_DEX, False, rng)
        else:
            yield [MessageEvent("You yawn.")]
            _mondata.monstseesu(world, _mondata.M_SEEN_SLEEP)
        return
    if otyp == int(ObjType.POT_INVISIBILITY):
        # SKIP: potion.c 2033-2040 — needs invisibility — the ``!Blind && !Invis`` ``kn++`` / See_invisible line (the port's hero invisibility is a computed prop, not a counter)
        return
    if otyp == int(ObjType.POT_SPEED):
        if not has_property(world, hero, Prop.FAST):
            yield [MessageEvent("Your knees seem more flexible now.")]
        # SKIP: potion.c 2068 — needs prop-system — ``incr_itimeout(&HFast, rnd(5))`` (no hero fast timeout)
        yield exercise(world, A_DEX, True, rng)
        return
    if otyp == int(ObjType.POT_BLINDNESS):
        # SKIP: potion.c 2071-2079 — needs prop-system — ``make_blinded(itimeout_incr(BlindedTimeout, rnd(5)))`` + the vision_clears line (no hero blind timeout state)
        return
    if otyp == int(ObjType.POT_WATER):
        # SKIP: potion.c 2081-2082 — needs splitting — the gremlin ``split_mon`` arm
        from .monst_defs import LOW_PM
        from .types import you
        from .were import you_unwere, you_were

        from .mondata_data import PM_GREMLIN

        if hero.mdata is not None and hero.mdata.pmidx == PM_GREMLIN:
            pass  # the split_mon arm (named skip above)
        elif you(hero).ulycn >= LOW_PM:
            if item.blessed and hero.mdata is not None and _mondata.is_were(hero.mdata):
                yield you_unwere(world, hero.id, False, rng)
            elif item.cursed and not is_polymorphed(hero):
                yield you_were(world, hero.id, rng)
        return
    if otyp in (int(ObjType.POT_ACID), int(ObjType.POT_POLYMORPH)):
        yield exercise(world, A_CON, False, rng)
        return
    # C's commented-out arm (2096-2105): GAIN_LEVEL / GAIN_ENERGY /
    # LEVITATION / FRUIT_JUICE / MONSTER_DETECTION / OBJECT_DETECTION /
    # OIL fall through to the naming tail -- no effect.
    # SKIP: potion.c 2111-2115 — needs display — the naming tail (``makeknown`` when kn, else ``trycall``; the port has no dknown naming)
    return


def _potionhit_breathe(
    world: World, mon: Monster, item: Item, distance: int, rng
) -> List[Event]:
    """C: the potionbreathe tail (potion.c 1906-1911) -- the hero
    inhales the vapours when close (``distance == 0`` or ``distance <
    3`` with the DEX gate) and the hero is not breathless or has eyes;
    the ``else if (obj->dknown && cansee(tx, ty))`` trycall half is a
    named skip (the port's cansee / dknown display).

    ``distance`` is C's ``distu(tx, ty)``: 0 for a hero victim (C's own
    ``if (isyou) distance = 0``), else the hero-to-victim distance.

    DIVERGENCE (recorded, not a row): C runs this tail for ANY victim
    -- a potion that breaks on a monster one or two squares away can
    reach the hero.  The port's ``mon.is_hero`` guard narrows the tail
    to the hero victim, so the ``distance == 0`` disjunct (C's own
    hero value) is the one that fires and the ``distance < 3`` DEX
    ``rn2`` gate cannot be reached until the monster-victim path
    opens.  The gate keeps C's shape, and it is draw-free on every
    path the port can walk: ``distance == 0`` short-circuits the
    ``or``, and a monster victim returns before the test."""
    from . import mondata as _mondata
    from .attrib import A_DEX, acurr
    from .rules import run_effects

    if mon.is_hero:
        hero = world.hero
        # C: (!breathless(gy.youmonst.data) || haseyes(gy.youmonst.data))
        if (
            hero.mdata is not None
            and _mondata.breathless(hero.mdata)
            and not _mondata.haseyes(hero.mdata)
        ):
            return []
        if distance == 0 or (
            distance < 3 and not _rn2(rng, (1 + acurr(hero, A_DEX)) // 2)
        ):
            _value, applied = run_effects(world, potionbreathe(world, item, rng), rng)
            return applied
    return []


def potionhit(
    world: World, mon: Monster, item: Item, how: int, rng
) -> Generator[List[Event], List[Event], None]:
    """C: potionhit (potion.c 1625-1928) -- a broken potion hits a
    monster (which might be the hero); ``obj`` is always used up.

    An effect-yielding producer: yields event batches, the driver
    applies them before the switch resumes.  ``how`` is a POTHIT_*
    constant (BASH 0, HERO_THROW 1, MONST_THROW 2, OTHER_THROW 3);
    ``your_fault = (how <= POTHIT_HERO_THROW)`` (1) gates the
    ``angermon`` wake and C's ``killed`` / ``monkilled`` death pick
    (the damage intents' ``source``: the hero's id for C's ``killed``,
    the empty string for ``monkilled``).

    Every hp change is a ``DamageEvent`` intent -- C's ``mon->mhp--`` /
    ``mon->mhp /= 2`` / ``mon->mhp -= d(...)`` -- so the death rides
    ``rules.apply_damage`` (its ``DeathEvent``, the mvitals kill
    counter, the kill XP and the death hook all live there, and the
    switch's ``mon.alive`` read below sees the applied answer).

    The three victim classes, in C's order:

    - ``isyou`` (the hero): the crash line + ``losehp`` of
      ``Maybe_Half_Phys(rnd(2))``, then the hero switch (OIL /
      POLYMORPH / ACID).
    - ``hit_saddle`` (a worn saddle, the ``!rn2(10)`` lottery, or the
      holy-water ``rnl(10) > 7 && cursed`` / ``rnl(10) < 4 &&
      blessed`` / ``!rn2(3)`` lottery): the saddle switch (WATER /
      POLYMORPH).
    - else (the monster switch): HEALING / EXTRA_HEALING /
      FULL_HEALING / RESTORE_ABILITY / GAIN_ABILITY (do_healing),
      SICKNESS, CONFUSION / BOOZE, INVISIBILITY, SLEEPING,
      PARALYSIS, SPEED, BLINDNESS, WATER, OIL, ACID, POLYMORPH.
    """
    from . import mondata as _mondata
    from .objects_defs import W_SADDLE
    from .worn import which_armor

    botlnam = _bottlename(world, rng)
    isyou = mon.is_hero
    your_fault = how <= 1  # POTHIT_HERO_THROW
    tx, ty = mon.pos
    # C 1634-1635 / 1652: ``distance = distu(tx, ty)`` for a monster
    # victim, and 0 for the hero (C sets it inside its ``if (isyou)``
    # arm).  C's ``distu`` is the SQUARED Euclidean distance
    # (hack.h 1548 -> dist2), the reading the port's other distu call
    # sites use (core.hacklib.dist2) -- which is why C's ``distance <
    # 3`` test means "an adjacent square".
    from .hacklib import dist2

    distance = 0 if isyou else dist2(mon.pos, world.hero.pos)
    hit_saddle = False
    saddle = None
    if not isyou:
        # C 1645-1651: the saddle lottery
        saddle = which_armor(world, mon, W_SADDLE)
        if saddle is not None and (
            not _rn2(rng, 10)
            or (
                item.otyp == int(ObjType.POT_WATER)
                and (
                    (_rn2(rng, 10) > 7 and item.cursed)
                    or (_rn2(rng, 10) < 4 and item.blessed)
                    or not _rn2(rng, 3)
                )
            )
        ):
            hit_saddle = True
        # C 1653-1674: the crash line (cansee gate -- the port speaks
        # unconditionally; the display half is a named skip)
        if hit_saddle and saddle is not None:
            yield [
                MessageEvent(
                    f"The {botlnam} crashes on the {mon.name}'s saddle "
                    "and breaks into shards."
                )
            ]
        elif mon.mdata is not None and _mondata.has_head(mon.mdata):
            yield [
                MessageEvent(
                    f"The {botlnam} crashes on the {mon.name}'s head "
                    "and breaks into shards."
                )
            ]
        else:
            yield [
                MessageEvent(
                    f"The {botlnam} crashes on the {mon.name} "
                    "and breaks into shards."
                )
            ]
        # C 1675-1676: the shard damage -- C's ``mon->mhp--`` rides a
        # DamageEvent intent (apply_damage is the only hp writer).  The
        # source stays empty: C's shard is not a kill credit, and the
        # ``mon->mhp > 1`` gate keeps it non-lethal in any case.
        if _rn2(rng, 5) and mon.hp > 1 and not hit_saddle:
            yield [
                DamageEvent(
                    target=mon.id,
                    amount=1,
                    damage_type=DamageType.MELEE,
                    source="",
                )
            ]
    else:
        # C 1633-1641: the hero crash line + losehp
        yield [
            MessageEvent(f"The {botlnam} crashes on your head and breaks into shards.")
        ]
        # C's losehp(Maybe_Half_Phys(rnd(2))) -- Maybe_Half_Phys is
        # the half-damage token; the port's apply_damage shape
        yield [
            DamageEvent(
                target=mon.id,
                amount=_rnd(rng, 2),
                damage_type=DamageType.MELEE,
                source=mon.id,
            )
        ]

    # C 1680-1681: the evaporate line (named skip)
    # SKIP: potion.c 1680-1681 — needs display — the ``Tobjnam(obj, "evaporate")`` line

    if isyou:
        otyp = item.otyp
        if otyp == int(ObjType.POT_OIL):
            # SKIP: potion.c 1685-1688 — needs zap-explode — the hero oil ``explode_oil`` arm (lamplit only)
            pass
        elif otyp == int(ObjType.POT_POLYMORPH):
            # SKIP: potion.c 1689-1693 — needs display — the hero POT_POLYMORPH ``You_feel`` line + ``polyself`` (Unchanging / Antimagic gates)
            pass
        elif otyp == int(ObjType.POT_ACID):
            # SKIP: potion.c 1694-1703 — needs display — the hero POT_ACID ``This burns`` line + ``losehp`` (Maybe_Half_Phys)
            pass
    elif hit_saddle and saddle is not None:
        # C 1706-1726: the saddle switch
        if item.otyp == int(ObjType.POT_WATER):
            # SKIP: potion.c 1715-1720 — needs saddle-glow — the ``H2Opotion_dip`` arm
            pass
        elif item.otyp == int(ObjType.POT_POLYMORPH):
            pass  # C 1721-1723: "Do we allow the saddle to polymorph?" -- no
    else:
        # C 1727-1903: the monster switch
        angermon = your_fault
        otyp = item.otyp
        if otyp in (
            int(ObjType.POT_FULL_HEALING),
            int(ObjType.POT_EXTRA_HEALING),
            int(ObjType.POT_HEALING),
            int(ObjType.POT_RESTORE_ABILITY),
            int(ObjType.POT_GAIN_ABILITY),
        ):
            # C 1731-1758: do_healing (the FULL / EXTRA / HEALING
            # fallthrough sets cureblind from the BUC state)
            cureblind = False
            if otyp == int(ObjType.POT_FULL_HEALING):
                cureblind = True
            elif otyp == int(ObjType.POT_EXTRA_HEALING):
                if not item.cursed:
                    cureblind = True
            elif otyp == int(ObjType.POT_HEALING):
                if item.blessed:
                    cureblind = True
            # C 1743-1744: the PM_PESTILENCE goto do_illness (named skip)
            if mon.mdata is not None and mon.hp < mon.max_hp:
                _healmon(world, mon, mon.max_hp, 0)
            if cureblind:
                _mcureblindness(mon)
            angermon = False
        elif otyp == int(ObjType.POT_SICKNESS):
            # C 1759-1777: the illness arm.  C's ``mon->mhp /= 2`` is a
            # DamageEvent intent: the amount is the half that comes
            # off (hp - hp // 2), and the ``mon->mhp > 2`` gate keeps
            # the result >= 1, so the halve never kills.
            if mon.mdata is not None and mon.hp > 2:
                yield [
                    DamageEvent(
                        target=mon.id,
                        amount=mon.hp - mon.hp // 2,
                        damage_type=DamageType.MELEE,
                        source="",
                    )
                ]
        elif otyp in (int(ObjType.POT_CONFUSION), int(ObjType.POT_BOOZE)):
            # C 1778-1782: the confusion arm (resist gate).  C's bare
            # ``mon->mconf = TRUE`` is the port's ``confused`` counter
            # -- the one ``hacklib.is_confused`` reads (the direct-write
            # idiom eat.py's ``mconf = 0`` / scrolls.py's ``mconf = 1``
            # use).
            if not _resist(mon, rng):
                mon.confused = 1
        elif otyp == int(ObjType.POT_INVISIBILITY):
            # C 1783-1801: the invisibility arm (map_invisible /
            # canspotmon halves named)
            sawit = mon.minvis == 0  # canspotmon stand-in: visible
            cursed_potion = item.cursed
            angermon = bool(mon.minvis and cursed_potion)
            from .worn import mon_set_minvis

            mon_set_minvis(mon, cursed_potion=cursed_potion)
            if sawit and mon.minvis:
                yield [MessageEvent(f"The {mon.name} briefly seems to be transparent.")]
            elif not sawit and not mon.minvis:
                yield [MessageEvent(f"The {mon.name} appears!")]
        elif otyp == int(ObjType.POT_SLEEPING):
            # C 1802-1807: the sleep arm
            if _sleep_monst(mon, _rnd(rng, 12), int(ObjClass.POTION), rng):
                yield [MessageEvent(f"The {mon.name} falls asleep.")]
        elif otyp == int(ObjType.POT_PARALYSIS):
            # C 1809-1815: the paralysis arm -- C's ``mon->mcanmove``
            # gate is the port's ``stuck == 0`` (the same field the
            # freeze writes)
            if mon.stuck == 0:
                _paralyze_monst(mon, _rnd(rng, 25))
        elif otyp == int(ObjType.POT_SPEED):
            # C 1817-1820: the speed arm
            angermon = False
            from .worn import mon_adjust_speed

            yield mon_adjust_speed(world, mon, 1)
        elif otyp == int(ObjType.POT_BLINDNESS):
            # C 1821-1830: the blindness arm (the mon_perma_blind gate
            # is a named skip -- the port has no perma-blind state).
            # C's ``mblinded`` / ``mcansee`` pair is the port's one
            # ``blind`` counter (``hacklib.is_blind``).  C's draw order
            # kept: the first rn2(32), the second rn2(32), then the
            # resist lottery (C's ``rn2(32) * !resist(...)``).
            if mon.mdata is not None and _mondata.haseyes(mon.mdata):
                btmp = 64 + _rn2(rng, 32)
                extra = _rn2(rng, 32)
                if not _resist(mon, rng):
                    btmp += extra
                btmp += mon.blind
                mon.blind = min(btmp, 127)
        elif otyp == int(ObjType.POT_WATER):
            # C 1831-1864: the water arm (hates_blessings / gremlin /
            # iron golem halves named)
            pass
        elif otyp == int(ObjType.POT_OIL):
            # C 1866-1869: the oil arm
            pass
        elif otyp == int(ObjType.POT_ACID):
            # C 1870-1883: the acid arm -- the resists_acid + resist
            # gates, then C's ``mon->mhp -= d(...)`` as a DamageEvent
            # intent.  The death rides apply_damage's kill path, and
            # C's ``killed`` / ``monkilled`` pick is the intent's
            # source: the hero's id when your_fault (C's ``killed`` ->
            # xkilled, the hero's kill), the empty string otherwise
            # (C's ``monkilled``, no kill credit).
            if (
                mon.mdata is not None
                and not _mondata.resists_acid(mon)
                and not _resist(mon, rng)
            ):
                yield [
                    DamageEvent(
                        target=mon.id,
                        amount=_dice(
                            rng, 2 if item.cursed else 1, 4 if item.blessed else 8
                        ),
                        damage_type=DamageType.ACID,
                        source=world.hero.id if your_fault else "",
                    )
                ]
        elif otyp == int(ObjType.POT_POLYMORPH):
            # C 1885-1886: the bhitm arm (named skip)
            pass
        # C 1898-1903: the wake / sleep tail
        if mon.alive:
            if angermon:
                _wakeup(mon, True)
            else:
                mon.sleeping = 0

    # C 1906-1911: the potionbreathe tail
    yield _potionhit_breathe(world, mon, item, distance, rng)

    # C 1913-1926: the shop arm (named skip)
    # C 1927: obfree -- the potion is used up
    delobj(world, item.id)
