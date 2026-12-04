"""Potion system: quaff() applies the potion's effect and returns events.

Ported from the old potion.py.  Simplifications (documented in
ARCHITECTURE.md): effects are keyed by an explicit PotionType, and the
broken blessed/cursed inversion logic from the old PotionActor (which
flipped blessed/cursed on *every* quaff unconditionally) is dropped.
"""

from __future__ import annotations

from typing import List, Optional

from .events import Event, MessageEvent
from .invent import useup
from .items import cancel_items
from .rules import apply_confusion, can_polymorph, heal, put_to_sleep
from .types import Item, ObjectType, PotionType, World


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
    ptype = item.potion_type or PotionType.HEALING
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

    # C: dopot -- the flask is used up (C: useup(otmp): a potion's
    # count is its quan, and the last flask takes the item with it)
    useup(world, monster_id, item)
    return events
