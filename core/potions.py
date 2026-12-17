"""Potion system: quaff() applies the potion's effect and returns events.

Ported from the old potion.py.  Simplifications (documented in
ARCHITECTURE.md): effects are keyed by an explicit PotionType, and the
broken blessed/cursed inversion logic from the old PotionActor (which
flipped blessed/cursed on *every* quaff unconditionally) is dropped.
"""

from __future__ import annotations

from typing import List, Optional

from .detect import object_detect
from .events import Event, MessageEvent
from .invent import useup
from .items import cancel_items
from .objects import ObjType
from .rules import apply_confusion, can_polymorph, heal, put_to_sleep
from .types import Item, ObjectType, PotionType, World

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
    elif ptype == PotionType.CONFUSION:
        events += apply_confusion(world, monster_id, 20)
    elif ptype == PotionType.SLEEPING_SICKNESS:
        events += put_to_sleep(world, monster_id, 15)
    elif ptype == PotionType.POLYMORPH:
        if not can_polymorph(actor):
            events.append(
                MessageEvent(
                    "You are unaffected."
                    if actor.is_hero
                    else f"{actor.name} is unaffected."
                )
            )
        else:
            actor.name = f"Polymorphed {actor.name}"
            events.append(
                MessageEvent(
                    "You shudder and transform!"
                    if actor.is_hero
                    else f"{actor.name} shudders and transforms!"
                )
            )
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
        # The detector is C's otmp, but the detector-carrying arms of
        # object_detect (the do_dknown observation half, 639-641,
        # and the strange_feeling line, gated `if (detector)`,
        # 688-690) are named skips of the landed core -- the port
        # passes the world+hero and prints C's class-0 NULL-detector
        # ladder verbatim ("objects" / the Hallucination "something").
        # C's exercise(A_WIS, TRUE) tail is the module's standing skip
        # (no attribute-exercise system, PLAN-EXPERIENCE.md) and C's
        # return-1 "nothing detected" arm changes nothing the port can
        # observe either (the empty event list IS the silence).
        if actor.is_hero:
            # C: object_detect(NULL, 0) -- the detector argument only
            # feeds the detector-gated arms of the core (do_dknown,
            # 639-641, and the strange_feeling line, 688-690), and
            # those are the landed core's named skips, so the port's
            # answer is the class-0 ladder verbatim.  (The detector
            # arms land with the appearance layer -- HANDOFF §5.)
            events, _detected = object_detect(world, actor)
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
