"""Pick up items from the floor (PLAN-PICKUP.md phase A: the port of
src/pickup.c's ``pickup(what)`` entry, ``pickup_object`` and
``pick_obj``).

C's ``pickup(what)`` (pickup.c 671-910) is a big function; this module
holds the subset phase A lands:

- ``pickup(world, mon_id, rng, what=0)``: C's own int argument --
  ``0`` ("g", the topmost item) and ``1`` (",", everything on the
  square in ``world.items_at`` order).  C's count form (``what < 0``),
  the menu and the autopickup branch (``what > 0``) are not here yet.
- ``pick_obj`` (C 1900-1946): the shop billing (``costly_spot`` ->
  ``add_one_tobill``) then ``addinv``, whose return value is where the
  object ends up (a merge moves the stack into the carried copy).
- ``pickup_object`` (C 1806-1892): the ``observe_object`` discovery
  (as a ``DiscoveryEvent`` intent -- ``core.rules.apply_discovery``
  applies it through ``process_events`` -- which ``_pick_one`` runs
  per item BEFORE the line is built, because C's 1821-1822 order
  observes the object BEFORE ``pickup_prinv`` (1887) names it, so the
  name renders the discovered form; the mattacku/breamm precedent -- a
  producer may process its own events internally) and the handoff to
  ``pick_obj``.

Deliberately out (documented, not bugs):

- The gates C spends 120 lines on in ``pickup_checks`` (hack.c
  3787-3872: swallowed / pool / lava / levitation / pit /
  ``can_reach_floor``).  None is reachable in the port yet (no engulf,
  no swimming, no levitation), so there is nothing to gate; they land
  with the phase that introduces the state they gate.  C's swallowed-
  hero branch (pickup.c 741-747: the chain walked is the ENGULFER's
  pack) is likewise a named skip of a PLAN-MAKEMON state.
- ``pickup_object``'s refusal arms: the attached chain (``uchain`` --
  no ball), the engulfed-and-worn object (no engulf), the artifact
  touch (no artifacts), the cockatrice-corpse mistake (no corpses) and
  the scare-monster scroll special case (no scrolls on the floor).
- The ``count`` argument (a partial stack, C 1809 / 1880-1881) -- it
  is ``carry_count``'s output, so the split lands with phase B's
  capacity machinery.
- ``lift_object`` / ``carry_count`` / ``encumber_msg`` (phase B), the
  containers (phase C), ``look_here`` (phase E), autopickup (phase F).
- The line is "You pick up the X." -- the port's sentence shape,
  C-faithful in its NAME (PLAN-INVENT.md phase C item 4): C prints
  the inventory form (pickup_prinv -> prinv -> xprname, pickup.c
  1948-1976 / invent.c 2915-2995, "a - a dagger", with " (N in total)."
  for a partial stack), but the player-facing rule keeps the port's
  sentence and routes the name through C's own naming function at this
  site -- ``xname``.  The article stays the port's "the".  The stack
  itself is real: ``addinv`` merges a compatible item into the pack
  (PLAN-INVENT.md phase B), so a second dagger becomes ``quan == 2``
  of the one already carried while the message still names the dagger
  that was on the floor (C: the pickup line is printed on the object
  that was picked, before the prinv on the survivor's " (N in total)."
  tail -- the port's one line names the floor object; see
  test_pickup.py's header).
- "Topmost" is the item C's per-tile chain head would be: the most
  recently placed (C add_lev() inserts at the head), i.e. the last
  entry in ``world.items_at()``'s insertion order.

The hazards are PLAN-PICKUP §5's named divergences (no bags-of-holding
explosions, no quantum cat, no ice boxes, no ``#tip``, no ``loot_mon``);
they have no pickup-side code to skip yet.
"""

from __future__ import annotations

from typing import List

from .events import DiscoveryEvent, Event, MessageEvent
from .hacklib import is_blind
from .invent import addinv
from .objnam import xname
from .objects import FIRST_OBJECT, ObjClass
from .rules import process_events
from .types import Item, Monster, World


def pickup(world: World, mon_id: str, rng, what: int = 0) -> List[Event]:
    """C: pickup() (src/pickup.c 671-910) -- take items off the actor's
    tile into the actor's inventory.

    ``what`` is C's own argument, kept as the int (PLAN-PICKUP §3.1):
    ``0`` (C ``pickup(0)``, 'g') takes the topmost object (C's chain
    walk stops at the first), ``1`` (',', pyhack's binding for the
    whole pile) takes everything on the square with one line per
    object (C's per-object loop, pickup.c 841-889, whose menu / class /
    count questions the port has no widget for).  The ALL loop iterates
    a SNAPSHOT and re-checks each item's ``pos`` -- ``addinv`` may
    merge one of the objects away mid-walk (PLAN-PICKUP §6's trap).
    The shop billing half (C: pick_obj -> addtobill) lives in
    ``_shop_billing``.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    pile = world.items_at(mon.pos)
    if what == 0 and not pile:
        return [MessageEvent("You see nothing here to pick up.")]
    events: List[Event] = []
    for item in (pile[-1:] if what == 0 else list(pile)):
        # the ALL walk iterates a SNAPSHOT: addinv may merge one object
        # away mid-walk (PLAN-PICKUP §6's trap)
        if item.pos != mon.pos:
            continue  # merged away mid-walk (defensive today: only
            # addinv moves items, and it moves the CURRENT one)
        events += _pick_one(world, mon, item, rng)
    return events


def _pick_one(world: World, mon: Monster, item: Item, rng) -> List[Event]:
    """One square's object: C: pickup_object (1806-1892) down to
    pick_obj (1900-1946) and addinv, with the count / refusal arms out
    (the module docstring).  Returns the discovery's applied events
    (none -- apply_discovery is silent), the pickup line naming the
    floor object, and any shop billing."""
    # C 1821-1822: observe_object unless Blind -- a picked-up object
    # becomes seen (Item.dknown + the type's encountered half).  The
    # intent goes through the choke point (process_events ->
    # apply_discovery), never by assignment (PLAN-PICKUP §3.9), and is
    # applied HERE, before the line: C's order is observe (1822) ->
    # pick_obj (1883) -> prinv (1887), so the name renders discovered.
    if not is_blind(mon) and item.otyp >= FIRST_OBJECT:
        process_events(
            world,
            [
                DiscoveryEvent(
                    otyp=item.otyp,
                    item_id=item.id,
                    mark_known=False,
                    mark_encountered=True,
                    reveal_spe=False,
                )
            ],
            rng,
        )  # apply_discovery emits no events; the call IS the mutation
    # C: pickup_object -> lift_object (the count arms) -> pick_obj.
    # lift_object's refusals are phase B's (no capacity check yet).
    survivor = pick_obj(world, mon, item)
    line = MessageEvent(f"You pick up the {xname(world, item)}.")
    events: List[Event] = [line]
    if mon.is_hero:
        events += _shop_billing(world, mon, survivor)
    return events


def pick_obj(world: World, mon: Monster, item: Item) -> Item:
    """C: pick_obj (src/pickup.c 1900-1946): move one floor object into
    the actor's pack and answer where it ended up.

    The item is already free (the floor IS its where-state, so C's
    ``obj_extract_self`` is ``addinv``'s ``pos = None``); the newsym /
    map redraw is the renderer's business.  ``addinv`` merges a
    compatible stack into the pack's copy, so the returned item may not
    be ``item`` -- C's own comment says exactly this ("This may be
    different from otmp because of merging").  The C order is
    bill-then-add (so the merger sees ``unpaid``); this port bills the
    survivor AFTER the addinv -- the bill is keyed by item id, so
    billing an object a merge has deleted would name a ghost
    (``_shop_billing``).
    """
    return addinv(world, mon.id, item)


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
