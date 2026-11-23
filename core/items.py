"""Item helpers: the carried-item queries the systems share.

The item LOCATION writers (where an item is: floor / pack / container /
gone) live in core.invent (the pack half) and core.mkobj (the
place_object / add_to_container half) -- the PLAN-INVENT.md
"single writer" rule.  This module is query-only.
"""

from __future__ import annotations

from typing import List, Optional

from .events import Event, MessageEvent
from .objects import W_WEP
from .types import Item, Monster, World


def cancel_items(world: World, monster: Monster) -> List[Event]:
    """Cancel all charged items in a monster's inventory (cancellation
    zap / anti-magic trap / potion of cancellation).

    C: cancel_items (src/zap.c) -- the charged half zeroes `spe` (the
    wand / book / tool charge field), not a separate counter.
    """
    changed = False
    for item in monster.inventory:
        if item.spe > 0:
            item.spe = 0
            changed = True
    if changed:
        text = (
            "Your magical items are cancelled!"
            if monster.is_hero
            else f"{monster.name}'s magical items are cancelled!"
        )
        return [MessageEvent(text)]
    text = (
        "Nothing happens." if monster.is_hero else f"Nothing happens to {monster.name}."
    )
    return [MessageEvent(text)]


def wielded_of(world: World, monster_id: str) -> Optional[Item]:
    """The item a monster is wielding (C: uwep for the hero), or None.

    PLAN-DROP.md phase C: the wielded state IS the item's ``W_WEP`` bit,
    found by the inventory scan (core.worn.which_armor) -- the old
    ``Monster.wielded`` id field is deleted, so a dangling id (the item
    consumed / dropped / merged away) is unrepresentable: the slot is
    empty when the scan finds nothing.  core.wield.setuwep is the only
    writer of the bit.
    """
    from .worn import which_armor  # local import: worn imports this module

    mon = world.actors.get(monster_id)
    if mon is None:
        return None
    return which_armor(world, mon, W_WEP)
