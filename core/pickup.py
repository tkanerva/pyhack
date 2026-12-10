"""Pick up items from the floor (port of the top-item subset of
src/pickup.c pickobj()).

C's pickobj() is a big function (containers, merging, the INV_MAX
inventory cap, leashes, the "pick up all" 'G' variant, the
pick-up-while-swallowed cases).  This is the deliberately tiny subset
(PLAN-ARMOR.md decision 10): take the topmost item on the actor's
tile, "You pick up the X."; an empty tile gets "You see nothing here
to pick up."  The move itself is core.invent.addinv (C: pickobj ->
pick_obj -> hold_another_object -> addinv) -- the pack half of the
item's where-state has exactly one writer.

Simplifications (documented, not bugs):

- No inventory cap (C INV_MAX), no leashes / containers / food
  checks, no encumbrance refusal (C's hold_another_object
  near_capacity branch) and no encumbrance prefix on the line (C's
  pickup_prinv "slightly / moderately burdened" prefix, pickup.c
  1959-1973) -- both PLAN-PICKUP phase B's: the capacity machinery
  they read (`invent.near_capacity` / `calc_capacity`) landed with
  PLAN-INVENT phase D (Wave 26).
- The line is "You pick up the X." -- the port's sentence shape,
  C-faithful in its NAME (PLAN-INVENT.md phase C item 4): C prints
  the inventory form (pickup_prinv -> prinv -> xprname, pickup.c
  1948-1976 / invent.c 2915-2995, "a - a dagger", with
  " (N in total)." for a partial stack), but the player-facing rule
  keeps the port's sentence and routes the name through C's own
  naming function at this site -- `xname` (the `prinv`/`xprname` line
  is built on `doname`, whose name half IS `xname`; PLAN-INVENT.md
  decision 9's slice).  The article stays the port's "the" (C's form
  carries the count / article / BUC prefix; see test_pickup.py's
  header).  The stack itself is real: addinv merges a compatible item
  into the pack (PLAN-INVENT.md phase B), so a second dagger becomes
  `quan == 2` of the one already carried while the message still
  names the dagger that was on the floor (C: the picked object,
  before it merges).
- "Topmost" is the item C's per-tile chain head would be: the most
  recently placed (C add_lev() inserts at the head), i.e. the last
  entry in ``world.items_at()``'s insertion order.  Unobservable in
  the subset while every tile holds at most one item.
"""

from __future__ import annotations

from typing import List

from .events import Event, MessageEvent
from .invent import addinv
from .objnam import xname
from .objects import ObjClass
from .types import World


def pickup(world: World, mon_id: str, rng) -> List[Event]:
    """C: pickobj() -- take the topmost item on the actor's tile into
    the actor's inventory (core.invent.addinv).

    The shop billing half (C: pickobj -> addtobill, shk.c 3510+): when
    the hero picks up an item on a costly_spot that is not a coin and
    not no_charge, it goes on the shopkeeper's bill (core.shk
    .add_one_tobill) -- no extra message, C's pickup line is the only
    one.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    here = world.items_at(mon.pos)
    if not here:
        return [MessageEvent("You see nothing here to pick up.")]
    top = here[-1]
    # the survivor: addinv merges, so ``top`` may be gone from the world
    # afterwards and the pack's stack is the item that is really carried
    item = addinv(world, mon_id, top)
    # C: pickup_prinv -> prinv -> xprname, whose name half is doname's
    # xname; the port keeps its sentence shape, C-faithful name
    events: List[Event] = [MessageEvent(f"You pick up the {xname(world, top)}.")]
    if mon.is_hero:
        events += _shop_billing(world, mon, item)
    return events


def _shop_billing(world: World, mon, item) -> List[Event]:
    """The pickup billing hook (C: pickobj -> addtobill).  A picked-up
    item on a costly_spot that is not a coin and not no_charge goes on
    the shopkeeper's bill.

    ``item`` is the stack addinv answered (the one actually in the pack),
    not the floor object it came from: the bill is keyed by item id, so
    billing an object a merge has deleted would name a ghost.
    """
    from .shk import add_one_tobill, costly_spot, inside_shop, shop_keeper

    x, y = mon.pos
    if (
        costly_spot(world, x, y)
        and item.oclass != int(ObjClass.COIN)
        and not item.no_charge
    ):
        roomno = inside_shop(world.map, mon.pos)
        shkp = shop_keeper(world, world.lev, roomno)
        return add_one_tobill(world, shkp, item)
    return []
