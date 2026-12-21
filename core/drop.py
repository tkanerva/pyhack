"""Dropping: the way items leave the pack (port of the drop family of
src/do.c, PLAN-DROP.md wave 6c).

The drop path is the C call chain, and the where-state moves through
the two single writers in C's order (PLAN-DROP.md decision 6 + the
``dropz`` trap of §6): ``freeinv`` (out of the pack -- the item is on
the floor at the hero's feet the moment it leaves the chain) ->
clear the weapon slots (``setuwep`` / ``setuqwep`` / ``setuswapwep``,
the only writers) -> ``flooreffects`` (the terrain registry, phase G)
-> ``place_object`` (re-asserted on the floor) -> ``stackobj`` (merge
into the floor pile -- the item's id may go, the survivor is the
pile).  ``conftest.assert_item_locations`` holds at every point: an
item is in exactly one place, never two.

Included (C spans in the function docstrings; the full function map
is PLAN-DROP.md §1.1):

- ``canletgo`` (do.c 664-711): the drop / throw gate -- the three
  refusals in the port (worn armor / accessory, the welded wielded
  weapon, the cursed loadstone); the leash and saddle halves do not
  exist (decision 5);
- ``drop`` (713-780): one item, the count prefix, the corpse-paranoia
  prompt, the "You drop the X." line, the dropx hand-off;
- ``dropx`` / ``dropy`` / ``dropz`` (785-843): the freeinv -> masks ->
  flooreffects -> place_object -> stackobj chain;
- ``doddrop`` (923-944 + the menudrop loop 980-1107): the ``D``
  batch -- one turn for every item;
- ``better_not_try_to_drop_that`` (946-962): the cockatrice-corpse
  prompt, as a pure question (``corpse_drop_question``) plus the
  force-gated refusal;
- ``flooreffects`` (161-359) with the ``FLOOR_EFFECTS`` registry
  (decision 7): the dispatcher and its named, spanned, UNPORTED
  branches -- the registry is empty today, so a drop on plain floor
  lands and nothing else happens.

``obj_no_longer_held`` (do.c 890-920, the crysknife reversion and the
recursion into a container's contents) lives in ``core.mkobj``: its
two ported callers are ``place_object`` and ``add_to_container``, and
importing this module from there would close a cycle.  The drop path
reaches it the way C does -- through ``place_object``.

Deliberate divergences (PLAN-DROP.md §5):

- No ``hitfloor``, no levitation (§5.1): the ``can_reach_floor``
  branch of C's drop() (the "you drop it, but it does not reach the
  floor" line) is refused instead when the floor is out of reach --
  and the floor is always reachable in the port (no flight), so the
  branch is the plain drop.
- No shop interaction (§5.2): dropx's ``ship_object`` and drop's
  ``sellobj_state(SELL_DELIBERATE)`` are PLAN-SPECIAL-ROOMS' later
  theft path; dropping an unpaid item in a shop is a normal drop
  until then (the shop answers through its own hooks).
- No ``dosinkring``, no ``trycall``, no ``boulder_hits_pool`` (§5.3):
  sinks, naming and boulders do not exist; a boulder is a
  ROCK-class item with no special drop behaviour.
- ``doaltarobj`` (§5.4, do.c 362-390) is a named, spanned, unported
  registry branch: dropping on an altar today is a plain drop (C
  would suppress the "You drop" line and run the altar bookkeeping;
  the line stays, the bookkeeping waits).
- The count prefix splits via core.mkobj.splitobj (C's getobj did it
  inside the prompt); the split child drops, the parent keeps its
  letter and the rest of the stack (the C finish_splitting
  re-addition has no consumer: pyhack's freeinv composes the
  unlink + place, so a free child drops directly).
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from .events import Event, MessageEvent
from . import ball, invent, mkobj, wield
from .mondata import touch_petrifies
from .monst import LOW_PM, MONS, NUMMONS
from .objects import (
    ObjType,
    W_ACCESSORY,
    W_ARMG,
    W_ARMOR,
    W_QUIVER,
    W_SWAPWEP,
    W_WEP,
)
from .types import Item, Monster, TerrainType, World
from .weapon import bimanual
from .worn import which_armor

# ------------------------------------------------------------
# The drop gate (C: canletgo, do.c 664-711)
# ------------------------------------------------------------


def canletgo(
    world: World, mon: Monster, item: Item, word: str = "drop"
) -> Optional[str]:
    """C: canletgo (src/do.c 664-711): the drop / throw gate -- returns
    the refusal message, or None when the item may go.

    The three refusals in the port, in C's order: worn armor /
    accessory (C's ``W_ARMOR | W_ACCESSORY`` test -- the trap of
    PLAN-DROP.md §6: checking only W_ARMOR lets the amulet hit the
    floor while it still counts toward uac), the WELDED wielded
    weapon (core.wield.welded; C's body-part plural for a two-handed
    weapon), and the cursed loadstone (C's ``plur`` on the stack
    count).  The leash and saddle halves do not exist (decision 5).
    C's ``set_bknown`` (loadstone) and the getobj corpsenm kludge are
    dropped (no belief bookkeeping; the console's count prefix is
    clamped by the caller).  With ``word`` "" (C's silent call sites)
    the refusal still answers non-None; the message is simply not the
    caller's to print.
    """
    if item.owornmask & (W_ARMOR | W_ACCESSORY):
        if word:
            return f"You cannot {word} something you are wearing."
        return "You cannot drop something you are wearing."
    wep = which_armor(world, mon, W_WEP)
    if item is wep and wield.welded(world, mon, item):
        if word:
            hand = "hands" if bimanual(item) else "hand"
            return f"You cannot {word} something welded to your {hand}."
        return "You cannot drop something welded to your hand."
    if item.otyp == int(ObjType.LOADSTONE) and item.cursed:
        if word:
            stones = "stones" if item.quan > 1 else "stone"
            return f"For some reason, you cannot {word} the {stones}!"
        return "For some reason, you cannot drop the stone!"
    return None


# ------------------------------------------------------------
# The corpse paranoia (C: better_not_try_to_drop_that, do.c 946-962)
# ------------------------------------------------------------


def corpse_drop_question(world: World, mon: Monster, item: Item) -> Optional[str]:
    """C: better_not_try_to_drop_that (src/do.c 946-962), as a pure
    question: the prompt text when the hero would drop a FATAL corpse
    without protection, else None.  The console asks it (it is a UI
    question, PLAN-DROP.md phase A item 3) and fills ``force`` in the
    DropCommand; the core's ``drop`` answers the refusal itself when
    ``force`` is False, so the path is testable without a prompt.

    C's ``u_safe_from_fatal_corpse(otmp, st_all)`` reduces here to the
    gloves test (the stone-resistance half is the property system's,
    and it is not ported): a fatal (touch_petrifies) corpse with no
    gloves on asks.  C's body-part(HAND) wording is "hand protection".
    """
    if item.otyp != int(ObjType.CORPSE):
        return None
    ptr = MONS[item.corpsenm] if LOW_PM <= item.corpsenm < NUMMONS else None
    if ptr is None or not touch_petrifies(ptr):
        return None
    if which_armor(world, mon, W_ARMG) is not None:
        return None
    # C: body_part(HAND) for the human hero is "hand"
    return f"Drop the {ptr.pmnames[2]} corpse without hand protection on?"


def better_not_try_to_drop_that(
    world: World, mon: Monster, item: Item, force: bool = False
) -> Optional[str]:
    """C: better_not_try_to_drop_that (src/do.c 946-962): the
    drop-side answer to the corpse question -- None when the drop may
    proceed (``force`` is the console's ynq answer), else the prompt
    text as the refusal message."""
    if force:
        return None
    return corpse_drop_question(world, mon, item)


# ------------------------------------------------------------
# The floor-effect hook (C: flooreffects, do.c 161-359; phase G)
# ------------------------------------------------------------

# A floor effect: (world, item, x, y, verb) -> True when the item went
# away (C's boolean return), else False.  The item arrives FREE (not
# carried) -- the C `obj->where != OBJ_FREE` panic, spelled as a
# ValueError here.
FloorEffect = Callable[[World, Item, int, int, str], bool]

# C: flooreffects (src/do.c 161-359) -- what happens when an item
# LANDS, keyed by the landing tile's terrain.  The C branches, each
# named with its span, and the wave that fills it (decision 7: the
# registry SHAPE lands now, so the terrain waves add entries without
# touching drop.py):
#
#   TerrainType.POOL      the boulder pool / pit fill (do.c 185-268)
#                         and the splash / water_damage half
#                         (272-287; boulder_hits_pool 49-140,
#                         water_damage in src/objects.c)
#   TerrainType.LAVAPOOL  the lava destruction (do.c 270-271;
#                         lava_damage in src/objects.c)
#   TerrainType.ALTAR     doaltarobj (do.c 315-317 calling 362-390):
#                         the bknown / priest half
#   TerrainType.SINK      the ring-on-sink table (drop's dosinkring,
#                         do.c 497-661 -- the drop() caller side)
#   TerrainType.GRAVE     the make_grave half (do.c, the grave
#                         branch of flooreffects' callers)
#   + a boulder into a pit / trap DOOR (the TRAP half, do.c 187-268:
#     t_at, not the terrain -- keyed off the trap, not the tile, so
#     it lands with the trap wave)
#   + "lands on a monster's head" (the m_at half of C's dropz /
#     flooreffects callers -- the monster wave)
#
# The registry is EMPTY today: none of the terrains is ever
# generated in a reachable state, so a drop always lands plain
# (returns False, the item stays).
FLOOR_EFFECTS: Dict[TerrainType, FloorEffect] = {}


def flooreffects(world: World, item: Item, x: int, y: int, verb: str = "drop") -> bool:
    """C: flooreffects (src/do.c 161-359), as the dispatcher: look up
    the landing tile's terrain in ``FLOOR_EFFECTS`` and run the entry.
    Returns True when the item went away (C's boolean), False when
    nothing special happened (C's caller then place_object's it).

    The precondition is C's panic: the item must be free (not
    carried) -- ``dropz`` runs it after ``freeinv``.  The C body's
    branches are the named, spanned entries above (the registry is
    empty today); the ``bhitpos`` save/restore and the globby /
    hot-ground-potion / trap halves are not ported (divergences
    above).
    """
    if item.carrier is not None:
        raise ValueError(f"flooreffects: {item.id} is not free")
    handler = FLOOR_EFFECTS.get(world.map.tile_at((x, y)).typ)
    if handler is not None:
        return handler(world, item, x, y, verb)
    return False


# ------------------------------------------------------------
# The drop chain (C: drop / dropx / dropy / dropz, do.c 713-843)
# ------------------------------------------------------------


def drop(
    world: World,
    mon_id: str,
    item_id: str,
    count: int = 0,
    rng=None,
    force: bool = False,
) -> List[Event]:
    """C: drop (src/do.c 713-780): drop one item (or ``count`` of a
    stack) from ``mon``'s pack to the floor at its feet.

    The order is C's: the gate (canletgo), the corpse-paranoia prompt
    (force-gated, phase A item 3), the count split (C's getobj did it
    in the prompt; the child is what flies -- the parent keeps its
    letter and the rest), the weapon-slot clearing (C's drop lines
    722-734: BEFORE the message and before freeinv, so the message
    has no "(wielded)" tail and the setu* writers' inventory scan
    still finds the item), the "You drop the X." line (C prints it
    before dropx, and not on an altar -- the altar half is deferred,
    so the line is unconditional here), then dropx.  The swallow /
    sink-ring / levitation branches do not exist (divergences above).
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    item = world.items.get(item_id)
    if item is None or item.carrier != mon_id:
        return [MessageEvent("You don't have that.")]
    refusal = canletgo(world, mon, item, "drop")
    if refusal is not None:
        return [MessageEvent(refusal)]
    question = better_not_try_to_drop_that(world, mon, item, force)
    if question is not None:
        return [MessageEvent(question)]
    # C: the getobj count prefix -- split `count` off the stack (the
    # child is free; the parent keeps its letter and the rest).  The
    # splittable refusals (cursed loadstone, the welded wielded
    # weapon) already fired in canletgo, so the guard below is the
    # unreachable safety net.
    if 0 < count < item.quan and invent.splittable(item, mon):
        item = mkobj.splitobj(world, item, count)
    # C's drop lines 722-734: the weapon slots clear through the
    # setu* writers (the only writers) while the item is still in the
    # pack; the split child carries no mask, so a counted drop leaves
    # the parent's slot alone
    if item.owornmask & W_WEP:
        wield.setuwep(world, mon, None)
    if item.owornmask & W_SWAPWEP:
        wield.setuswapwep(world, mon, None)
    if item.owornmask & W_QUIVER:
        wield.setuqwep(world, mon, None)
    events: List[Event] = [MessageEvent(f"You drop the {invent.doname(mon, item)}.")]
    events += dropx(world, mon, item, rng)
    return events


def dropx(world: World, mon: Monster, item: Item, rng=None) -> List[Event]:
    """C: dropx (src/do.c 785-796): take the dropped item out of the
    inventory and put it at its destination.  C's ``ship_object``
    (the shop theft, deferred -- §5.2) and the altar's ``doaltarobj``
    (deferred -- the FLOOR_EFFECTS entry) are the two C branches the
    port skips between the freeinv and the dropy; the chain below is
    C's order otherwise."""
    invent.freeinv(world, mon.id, item)
    return dropy(world, mon, item, rng)


def dropy(world: World, mon: Monster, item: Item, rng=None) -> List[Event]:
    """C: dropy (src/do.c 799-803): put the dropped object at its
    destination -- ``dropz`` with the no-impact flag (C's
    with_impact is the throw wave's container damage)."""
    return dropz(world, mon, item, rng)


def dropz(world: World, mon: Monster, item: Item, rng=None) -> List[Event]:
    """C: dropz (src/do.c 806-843): really put the dropped object at
    its destination.  The order is the PLAN-DROP.md §6 trap, spelled
    out: clear the weapon slots (C empties them before the floor so a
    place_object side effect cannot find a dangling uwep), then
    flooreffects (the registry may eat the item), then place_object,
    then stackobj (the floor pile absorbs the item -- the survivor is
    the pile, and the item's id may be gone when this returns).  The
    clearing here is the OUT-OF-PACK form (wield.clear_slot_offpack):
    freeinv already ran, so the setu* writers' inventory scan cannot
    find the item -- C's dropz lines 809-814 run on the slot pointers
    for exactly this reason.  core.drop.drop pre-clears in-pack (C's
    order) for the `d` / `D` paths; this line covers the callers that
    reach dropz directly (drop_uswapwep, the throw wave).  The
    swallow / drop_ball / sellobj / newsym / encumber_msg halves are
    out (divergences above).

    ``rng`` is passed straight to ``place_object``, whose
    ``obj_no_longer_held`` is the crysknife reversion: a dropped (or
    spilled) crysknife becomes a worm tooth as it lands, C's do.c
    892-920 -- and no draw is spent unless the knife is oerodeproof.
    """
    wield.clear_slot_offpack(mon, item)
    x, y = mon.pos
    if flooreffects(world, item, x, y, "drop"):
        return []  # C: `if (flooreffects(...)) return;` -- the item is gone
    mkobj.place_object(world, item, (x, y), mon.lev, rng)
    events: List[Event] = []
    if ball.punished(world) and ball.current_ball(world) is item:
        # C: do.c 833-834 -- a dropped iron ball pulls the hero after it
        events += ball.drop_ball(world, x, y)
    invent.stackobj(world, item)  # C: the floor pile merge (the id may go)
    return events


# ------------------------------------------------------------
# The batch (C: doddrop / menudrop, do.c 923-944 + 980-1107; phase B)
# ------------------------------------------------------------


def doddrop(
    world: World,
    mon_id: str,
    items: Tuple[Tuple[str, int], ...],
    rng=None,
    force: bool = False,
) -> List[Event]:
    """C: doddrop (src/do.c 923-944) + the menudrop loop (980-1107):
    the ``D`` command -- drop SEVERAL items in one turn (C: a loop of
    drop() calls inside one command, the ECMD_TIME spent once).

    ``items`` is the snapshot (PLAN-DROP.md trap 2 / decision 3):
    (item id, count) pairs, resolved BEFORE the loop, so a stack that
    drops to zero (a useup) or a floor pile that swallows an item
    (a stackobj merge) cannot invalidate the entries behind it -- and
    a refusal (the worn item in the batch) reports its line and the
    rest still drops (phase B test 3).  The interactive multi-select
    (C's ggetobj menu) is PLAN-INVENT G's select_many; the console
    builds the tuple from a letter list (``D,`` is the C comma:
    everything carried).
    """
    events: List[Event] = []
    for item_id, count in items:
        events += drop(world, mon_id, item_id, count, rng, force)
    return events
