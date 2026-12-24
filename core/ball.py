"""C: src/ball.c -- the ball & chain (Wave 203).

``ball.c`` is source-group 5's last missing file: the punishment ball
and chain -- where the pair lies, the blind hero's "felt" glyph
bookkeeping, the drag rules of a hero step, and the several small entry
points that take the pair off the map and put it back (the level
change, the covet pin).

The C file's functions (spans from ``nethack_index/symbols/ball.json``):

  ballrelease              23-39     let go of the ball
  ballfall                 43-67     the ball hits the hero on a fall
  placebc_core            120-144    put the ball & chain on the floor
  unplacebc_core          147-177    take them off the floor
  check_restriction       180-189    the bcrestriction gate
  placebc                 193-209    the public place (gated)
  unplacebc               212-219    the public unplace
  unplacebc_and_covet_... 222-233    take them off and pin the state
  lift_covet_and_placebc  236-254    put them back under the pin
  bc_order                354-371    which of the pair is on top
  set_bc                  380-424    the blind "felt" state
  move_bc                 437-556    the pick-up / put-down pair
  drag_ball               560-874    the drag rules of a hero step
  drop_ball               886-966    the ball pulls the hero along
  litter                  970-988    the drag-down inventory litter
  drag_down               991-1036   going down the stairs punished
  bc_sanity_check        1039-1107   the wizard-mode self-check

C's ``#ifdef BREADCRUMBS`` half (Placebc / Unplacebc /
Unplacebc_and_covet_placebc / Lift_covet_and_placebc, ball.c 258-347)
is a source-location tracing variant of the same four wrappers; the
shipping C build has BREADCRUMBS undefined, so the port keeps only the
ordinary wrappers.

The state (core/types.py)

  You.uball / You.uchain   C's GLOBALS (you.h 508-509): the two
                           objects' ids.  ``Punished`` is ``uball != 0``
                           (youprop.h 77) -- this module's punished().
  You.bc_order             C: u.bc_order -- BCPOS_DIFFER / _CHAIN / _BALL
  You.bc_felt              C: u.bc_felt -- the BC_BALL / BC_CHAIN bits
  You.bglyph / You.cglyph  C: u.bglyph / u.cglyph -- the glyphs that
                           lay under the ball / chain while the hero is
                           blind
  World.bcrestriction      C: ball.c 17's file-static bcrestriction

The port's where-state

C keeps the two objects ON THE FLOOR (OBJ_FLOOR) with the W_BALL /
W_CHAIN bits in owornmask -- an object on the floor and "worn" at once
(the worn[] table holds the pointers, worn.c 32-33).  The port's
where-state is the three-way ``Item.pos`` / ``carrier`` / ``contents``
split (PLAN-INVENT.md), so:

- on the floor: ``Item.pos`` set (place_object), the W_* bit on the
  item's owornmask, and the id in You.uball / You.uchain;
- carried (the hero picked the ball up, or is wielding it): the item is
  in the pack (``carrier`` set) and ``_xy`` answers C's (0, 0) -- C's
  remove_object / obj_extract_self zero the coords;
- "free" (C's OBJ_FREE -- the instant between unplacebc() and
  placebc(), or between move_bc(1, ...) and move_bc(0, ...)):
  ``Item.pos`` is None.  C's remove_object leaves ox/oy readable
  across the unlink, so the port returns the position from
  ``_remove_object`` and the callers that read it back (set_bc,
  move_bc, drop_ball) keep it in a local, as C does in its
  ``uchain->ox`` reads.

``newsym`` / ``map_object`` are core.display's; the port's
``display.object_at`` reads the pile top as "the last registered
item", the same convention as C's LIFO chain read from its head
(core.ball's _pile_at reads the pile newest-first for bc_order).

Named divergences (the port's standing rules, not ledger rows)

- ``impossible()`` has no home: ``bc_sanity_check`` answers its
  findings as a list of strings (the wizard-mode reader's observable);
- ``flags.verbose`` is always true (the verbose-gated "does not
  protect you" line always prints);
- ``gi.invent`` in the "cannot drag" line is "the hero carries
  something" (any item in the pack);
- the swallow state (``You.uswallow`` / ``You.ustuck``, Waves 250-252)
  IS live, so ``unplacebc_core``'s swallowed head and ``set_bc``'s
  ``already_blind || uswallow`` disjunct landed; C's
  ``Is_waterlevel(&u.uz)`` gate of the swallowed unplace head keeps a
  ledger row (the water level is unported -- the constant False);
- ``maybe_unhide_at`` does not exist (no hiding-under state);
- ``body_part(HEAD)`` is the literal "head" (no body-part table);
- ``Levitation`` is core.props.has_property(hero, Prop.LEVITATION);
- ``u.dx`` / ``u.dy`` (the hero's last move direction, drop_ball
  943-945) is a parameter -- the port has no move-direction state.

The ledger rows this module opens (all standing tokens):

SKIP: ball.c 64 — needs half-damage — Maybe_Half_Phys on the iron-ball-fall damage
SKIP: ball.c 150 — needs sanctum-endgame — unplacebc_core's swallowed head's Is_waterlevel gate (the water level is unported; the swallowed head itself is live)
SKIP: ball.c 167 — needs hiding — unplacebc_core's maybe_unhide_at on the ball square
SKIP: ball.c 173 — needs hiding — unplacebc_core's maybe_unhide_at on the chain square
SKIP: ball.c 529 — needs hiding — move_bc's maybe_unhide_at on the chain square
SKIP: ball.c 533 — needs hiding — move_bc's maybe_unhide_at on the ball square
SKIP: ball.c 794-829 — needs hmon — drag_ball's jerk-back arm: the ball's HMON_DRAGGED hit, the in_out_region relocation and the spoteffects tail
SKIP: ball.c 900-931 — needs utrap-type — drop_ball's trapped-hero pull-out arm (the TT_* switch, set_wounded_legs, reset_utrap, fill_pit)
SKIP: ball.c 935-946 — needs region — drop_ball's in_out_region gates on the hero's landing square
SKIP: ball.c 963 — needs spot-effects — drop_ball's spoteffects(TRUE) after the pull
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, List, Optional, Tuple

from . import display, invent, mkobj, traps, wield, worn
from .attrib import A_STR, exercise
from .events import DamageEvent, Event, MessageEvent
from .hack import nomul_zero
from .hacklib import dist2, distmin, is_blind
from .objects_defs import W_ARMH, W_BALL, W_CHAIN, W_QUIVER, W_SWAPWEP, W_WEP, Prop
from .types import (
    DoorMask,
    DamageType,
    TerrainType,
    TrapType,
    is_door,
    is_obstructed,
    is_pool,
    you,
)

if TYPE_CHECKING:  # pragma: no cover
    from .types import Item, Monster, Pos, World

# C: include/you.h 440-441 -- the u.bc_felt bit masks
BC_BALL = 0x01
BC_CHAIN = 0x02
# C: ball.c 107-109 -- the u.bc_order values
BCPOS_DIFFER = 0
BCPOS_CHAIN = 1
BCPOS_BALL = 2
# C: include/hack.h 110 -- the check_restriction "override" pin
OVERRIDE_RESTRICTION = -1


# ============================================================
# Small helpers (the port's shape; no C counterpart)
# ============================================================


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1 (the port's 0-based convention)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return _rn2(rng, n) + 1


def _rn1(rng, n: int, off: int) -> int:
    """C ``rn1(n, off)``: off + a roll in 0..n-1."""
    return _rn2(rng, n) + off


def punished(world: World) -> bool:
    """C: Punished (youprop.h 77: ``uball != 0``)."""
    return you(world.hero).uball is not None


def current_ball(world: World) -> Optional["Item"]:
    """C: the global ``uball`` -- the heavy iron ball, if any."""
    bid = you(world.hero).uball
    return None if bid is None else world.items.get(bid)


def current_chain(world: World) -> Optional["Item"]:
    """C: the global ``uchain`` -- the attached chain, if any."""
    cid = you(world.hero).uchain
    return None if cid is None else world.items.get(cid)


def _xy(item: Optional["Item"]) -> "Pos":
    """C's ``obj->ox / obj->oy``.

    Only meaningful on the floor: an object that is carried or free
    carries (0, 0) in C too (obj_extract_self / freeinv zero the
    coords), so the port's ``pos is None`` answers the same pair.
    """
    if item is None or item.pos is None:
        return (0, 0)
    return item.pos


def _carried(hero: "Monster", item: Optional["Item"]) -> bool:
    """C: carried(obj) -- the item is in the actor's pack."""
    return item is not None and item.carrier == hero.id


def _remove_object(world: World, item: "Item") -> "Pos":
    """C: remove_object (mkobj.c 2523-2536) -- unlink a floor object.

    C's remove_object extracts the chain links and leaves ox/oy
    readable; the port's where-state IS ``Item.pos``, so the position
    is returned for the caller to keep (the C callers read it back:
    set_bc 401, move_bc 530, drop_ball 957).
    """
    pos = item.pos if item.pos is not None else (0, 0)
    item.pos = None
    return pos


def _place(world: World, item: "Item", pos: "Pos") -> None:
    """C: place_object(obj, x, y) -- link a floor object at `pos`."""
    mkobj.place_object(world, item, pos, world.lev)


def _movobj(world: World, item: "Item", pos: "Pos") -> None:
    """C: movobj (mkobj.c) -- move a floor object to a new square and
    refresh what the hero sees there (C's ``newsym`` tail)."""
    item.pos = pos
    item.carrier = None
    item.lev = world.lev
    world.items[item.id] = item
    display.newsym(world, pos)


def _pile_at(world: World, pos: "Pos") -> List["Item"]:
    """The floor pile at `pos`, the TOP first (C's ``level.objects[x][y]``
    is a LIFO chain: place_object links at the head, so the newest
    placement is the top; the port's ``World.items`` is an
    insertion-ordered dict and ``display.object_at`` reads its LAST
    match as the top -- the same convention, read the other way)."""
    return [
        it
        for it in reversed(list(world.items.values()))
        if it.pos == pos and it.carrier is None and it.lev == world.lev
    ]


def _is_pit(trap) -> bool:
    """C: is_pit (trap.h 113): PIT or SPIKED_PIT."""
    return trap is not None and trap.trap_type in (
        TrapType.PIT,
        TrapType.SPIKED_PIT,
    )


def _is_hole(trap) -> bool:
    """C: is_hole (trap.h 114): HOLE or TRAPDOOR."""
    return trap is not None and trap.trap_type in (
        TrapType.HOLE,
        TrapType.TRAPDOOR,
    )


def _is_chain_rock(world: World, pos: "Pos") -> bool:
    """C: IS_CHAIN_ROCK (ball.c 611-614) -- solid rock or a closed /
    locked door: the chain is never dragged into it."""
    tile = world.map.tile_at(pos)
    if is_obstructed(tile.typ):
        return True
    if is_door(tile.typ):
        return bool(tile.door_mask & (DoorMask.CLOSED | DoorMask.LOCKED))
    return False


def _levitating(world: World, mon: "Monster") -> bool:
    """C: Levitation -- the hero's flight property."""
    from .props import has_property  # local import: props <- worn <- ball

    return has_property(world, mon, Prop.LEVITATION)


def _yname(mon: "Monster", item: "Item") -> str:
    """C Yname2 phrasing: "Your X" for the hero."""
    if mon.is_hero:
        return f"Your {item.name}"
    return f"{mon.name}'s {item.name}"


def _losehp(world: World, mon: "Monster", amount: int, source: str, rng) -> List[Event]:
    """C: losehp(amount, source, NO_KILLER_PREFIX) -- the port's
    DamageEvent (core.rules applies it)."""
    from .rules import process_events  # local import: rules imports step's kin

    if amount <= 0:
        return []
    return process_events(
        world,
        [
            DamageEvent(
                target=mon.id,
                amount=amount,
                damage_type=DamageType.MELEE,
                source=source,
            )
        ],
        rng,
    )


# ============================================================
# ballrelease / ballfall (ball.c 22-67)
# ============================================================


def ballrelease(world: World, showmsg: bool, rng=None) -> List[Event]:
    """C: ballrelease (ball.c 23-39) -- the hero lets go of the ball.

    Only fires while the hero CARRIES the ball and it is not welded to
    the hand: the weapon slots are emptied (C's ``if (uwep == uball)``
    trio), then ``freeinv`` takes it out of the pack and the hero is
    re-encumbered.  C's ``freeinv`` leaves the object OBJ_FREE (the
    next ``placebc`` puts it down); the port's ``invent.freeinv`` also
    lands it on the hero's square -- its documented two-in-one shape
    (invent.py's freeinv docstring).
    """
    hero = world.hero
    ball = current_ball(world)
    events: List[Event] = []
    if ball is None or not _carried(hero, ball):
        return events
    if wield.welded(world, hero, ball):
        return events
    if showmsg:
        events.append(MessageEvent("Startled, you drop the iron ball."))
    if worn.which_armor(world, hero, W_WEP) is ball:
        wield.setuwep(world, hero, None)
    if worn.which_armor(world, hero, W_SWAPWEP) is ball:
        wield.setuswapwep(world, hero, None)
    if worn.which_armor(world, hero, W_QUIVER) is ball:
        wield.setuqwep(world, hero, None)
    invent.freeinv(world, hero.id, ball)
    from .pickup import encumber_msg  # local import: pickup <- wield <- ...

    events += encumber_msg(world)
    return events


def ballfall(world: World, rng) -> List[Event]:
    """C: ballfall (ball.c 43-67) -- the iron ball falls on the hero.

    The gate: no ball at all, or a ball the hero CARRIES and is welded
    to the hand.  ``gets_hit`` is the ball being on a different square
    from the hero AND (unless wielded) the ``rn2(5)`` lottery --
    note the lottery is skipped only when the ball IS the wielded
    weapon, and it is spent before ``ballrelease``.

    The damage is ``rn1(7, 25)`` reduced to 3 by a hard helmet;
    ``Maybe_Half_Phys`` is a ledger row (half-damage).
    """
    hero = world.hero
    ball = current_ball(world)
    events: List[Event] = []
    if ball is None:
        return events
    if _carried(hero, ball) and wield.welded(world, hero, ball):
        return events
    wielded = worn.which_armor(world, hero, W_WEP) is ball
    gets_hit = (_xy(ball) != hero.pos) and (False if wielded else bool(_rn2(rng, 5)))
    events += ballrelease(world, True, rng)
    if not gets_hit:
        return events
    dmg = _rn1(rng, 7, 25)
    events.append(MessageEvent("The iron ball falls on your head."))
    helmet = worn.which_armor(world, hero, W_ARMH)
    if helmet is not None:
        if worn.hard_helmet(helmet):
            events.append(MessageEvent("Fortunately, you are wearing a hard helmet."))
            dmg = 3
        else:
            events.append(MessageEvent(f"{_yname(hero, helmet)} does not protect you."))
    # C: losehp(Maybe_Half_Phys(dmg), "crunched in the head by an iron
    # ball", NO_KILLER_PREFIX)
    events += _losehp(world, hero, dmg, "crunched in the head by an iron ball", rng)
    return events


# ============================================================
# placebc / unplacebc / the covet pin (ball.c 119-254)
# ============================================================


def placebc_core(world: World) -> None:
    """C: placebc_core (ball.c 120-144) -- put the pair under the hero.

    The chain is always placed; the ball only when the hero is not
    carrying it (C's ``carried(uball)`` arm records the stacking as
    BCPOS_DIFFER instead).  ``flooreffects`` runs first -- the chain
    might rust, C's comment -- and both squares remember the glyph
    that was under them (``u.bglyph`` / ``u.cglyph``).
    """
    hero = world.hero
    ball = current_ball(world)
    chain = current_chain(world)
    if chain is None or ball is None:
        # C: impossible("Where are your ball and chain?")
        return
    from .drop import flooreffects  # local import: drop <- wield <- ...

    flooreffects(world, chain, hero.pos[0], hero.pos[1], "")
    if _carried(hero, ball):
        you(hero).bc_order = BCPOS_DIFFER
    else:
        flooreffects(world, ball, hero.pos[0], hero.pos[1], "")
        _place(world, ball, hero.pos)
        you(hero).bc_order = BCPOS_CHAIN
    _place(world, chain, hero.pos)
    glyph = world.map.tile_at(hero.pos).glyph
    you(hero).bglyph = glyph
    you(hero).cglyph = glyph
    display.newsym(world, hero.pos)
    world.bcrestriction = 0


def unplacebc_core(world: World) -> None:
    """C: unplacebc_core (ball.c 147-177) -- take the pair off the floor.

    Picks up the ball (when it is not carried) and the chain, drops the
    remembered glyphs back into the map memory when the blind hero
    felt them, and clears ``u.bc_felt``.

    C's swallowed head (149-161, Wave 253): while the hero is
    swallowed the pair is NEVER unplaced -- the only work C does is the
    water-level floor extraction (``obj_extract_self`` on the ball and
    the chain so ``movebubbles()`` disregards them, the vision bits
    ignored).  The port's ``Is_waterlevel(&u.uz)`` is the constant
    False (the water level is unported -- the standing place.py
    note), so the head reduces to the bare early return; the
    extraction stays a ledger row until a water-level wave lands.
    """
    hero = world.hero
    ball = current_ball(world)
    chain = current_chain(world)
    if chain is None or ball is None:
        return
    if you(hero).uswallow:
        # C 149-161: ball&chain not unplaced while swallowed -- the
        # water-level extraction arm is the ledger row (sanctum-endgame)
        return
    if not _carried(hero, ball):
        bpos = _remove_object(world, ball)
        if is_blind(hero) and (you(hero).bc_felt & BC_BALL):
            world.map.tile_at(bpos).glyph = you(hero).bglyph
        display.newsym(world, bpos)
    cpos = _remove_object(world, chain)
    if is_blind(hero) and (you(hero).bc_felt & BC_CHAIN):
        world.map.tile_at(cpos).glyph = you(hero).cglyph
    display.newsym(world, cpos)
    you(hero).bc_felt = 0


def check_restriction(world: World, restriction: int) -> bool:
    """C: check_restriction (ball.c 180-189) -- the pin gate.

    No restriction in effect (``bcrestriction == 0``) or the override
    pin accepts anything; otherwise the restriction must equal the
    pin.
    """
    if not world.bcrestriction or restriction == OVERRIDE_RESTRICTION:
        return True
    return world.bcrestriction == restriction


def placebc(world: World) -> None:
    """C: placebc (ball.c 193-209) -- the public place, gated.

    C's ``uchain->where != OBJ_FREE`` panic (an already-placed pair) is
    the port's "the chain is already on the floor" test: the port's
    where-state has no OBJ_FREE flag, so a set ``pos`` is the same
    answer.
    """
    if not check_restriction(world, 0):
        return
    chain = current_chain(world)
    if chain is not None and chain.pos is not None:
        # C: impossible("bc already placed?")
        return
    placebc_core(world)


def unplacebc(world: World) -> None:
    """C: unplacebc (ball.c 212-219) -- the public unplace."""
    if world.bcrestriction:
        # C: impossible("unplacebc denied, restriction in place")
        return
    unplacebc_core(world)


def unplacebc_and_covet_placebc(world: World, rng) -> int:
    """C: unplacebc_and_covet_placebc (ball.c 222-233) -- take the pair
    off the floor and mint the restriction pin (``rnd(400)``).

    Returns the pin (0 when the call was denied because a restriction
    was already in effect) -- C's return value.
    """
    restriction = 0
    if world.bcrestriction:
        # C: impossible("unplacebc_and_covet_placebc denied, already
        # restricted")
        return 0
    restriction = world.bcrestriction = _rnd(rng, 400)
    unplacebc_core(world)
    return restriction


def lift_covet_and_placebc(world: World, pin: int) -> None:
    """C: lift_covet_and_placebc (ball.c 236-254) -- put the pair back
    and drop the pin (the pin must match the live restriction)."""
    if not check_restriction(world, pin):
        return
    chain = current_chain(world)
    if chain is not None and chain.pos is not None:
        # C: impossible("bc already placed?")
        return
    placebc_core(world)


# ============================================================
# bc_order / set_bc / move_bc (ball.c 349-556)
# ============================================================


def bc_order(world: World) -> int:
    """C: bc_order (ball.c 354-371) -- the stacking of the pair.

    BCPOS_DIFFER when they are apart (or the ball is carried);
    otherwise whichever of the two the pile walk meets first is on
    TOP: BCPOS_CHAIN / BCPOS_BALL.
    """
    hero = world.hero
    ball = current_ball(world)
    chain = current_chain(world)
    if ball is None or chain is None:
        return BCPOS_DIFFER
    if _xy(chain) != _xy(ball) or _carried(hero, ball):
        return BCPOS_DIFFER
    for obj in _pile_at(world, _xy(ball)):
        if obj is chain:
            return BCPOS_CHAIN
        if obj is ball:
            return BCPOS_BALL
    # C: impossible("bc_order:  ball&chain not in same location!")
    return BCPOS_DIFFER


def set_bc(world: World, already_blind: bool) -> None:
    """C: set_bc (ball.c 380-424) -- set up the blind hero's "felt"
    state.

    Records the stacking and marks what the blind hero feels (both
    pieces when the ball is on the floor, the chain alone when the
    hero carries the ball).  When the hero can still see (and is not
    already blind) the pair is taken off the map for an instant so the
    glyphs BENEATH them can be read, then put back in the right order.
    """
    hero = world.hero
    ball = current_ball(world)
    chain = current_chain(world)
    if ball is None or chain is None:
        return
    ball_on_floor = not _carried(hero, ball)
    you(hero).bc_order = bc_order(world)
    you(hero).bc_felt = (BC_BALL | BC_CHAIN) if ball_on_floor else BC_CHAIN
    if already_blind or you(hero).uswallow:  # C 387 (Wave 253: live)
        glyph = world.map.tile_at(hero.pos).glyph
        you(hero).cglyph = glyph
        you(hero).bglyph = glyph
        return
    cpos = _remove_object(world, chain)
    bpos = _remove_object(world, ball) if ball_on_floor else _xy(ball)
    display.newsym(world, cpos)
    you(hero).cglyph = world.map.tile_at(cpos).glyph
    if you(hero).bc_order == BCPOS_DIFFER:
        _place(world, chain, cpos)
        display.newsym(world, cpos)
        if ball_on_floor:
            display.newsym(world, bpos)
            you(hero).bglyph = world.map.tile_at(bpos).glyph
            _place(world, ball, bpos)
            display.newsym(world, bpos)
    else:
        you(hero).bglyph = you(hero).cglyph
        if you(hero).bc_order == BCPOS_CHAIN:
            _place(world, ball, bpos)
            _place(world, chain, cpos)
        else:
            _place(world, chain, cpos)
            _place(world, ball, bpos)
        display.newsym(world, bpos)


def move_bc(
    world: World,
    before: int,
    control: int,
    ballpos: "Pos",
    chainpos: "Pos",
) -> None:
    """C: move_bc (ball.c 437-556) -- move the ball and chain.

    Called twice per hero move: ``before`` (pick them up off the map)
    and ``not before`` (put them down at their new squares).  A blind
    hero is the hard case: the pair is never picked up, the "felt"
    glyph bookkeeping has to drop the remembered glyphs when a piece
    moves and pick up the glyphs under the new squares instead.
    """
    hero = world.hero
    ball = current_ball(world)
    chain = current_chain(world)
    if ball is None or chain is None:
        return
    if is_blind(hero):
        if not before:
            if (control & BC_CHAIN) and (control & BC_BALL):
                # both moved: drop the felt glyphs, pick up the new ones
                if you(hero).bc_felt & BC_BALL:
                    world.map.tile_at(_xy(ball)).glyph = you(hero).bglyph
                if you(hero).bc_felt & BC_CHAIN:
                    world.map.tile_at(_xy(chain)).glyph = you(hero).cglyph
                you(hero).bc_felt = 0
                you(hero).bglyph = world.map.tile_at(ballpos).glyph
                you(hero).cglyph = world.map.tile_at(chainpos).glyph
                _movobj(world, ball, ballpos)
                _movobj(world, chain, chainpos)
            elif control & BC_BALL:
                if you(hero).bc_felt & BC_BALL:
                    if you(hero).bc_order == BCPOS_DIFFER:
                        world.map.tile_at(_xy(ball)).glyph = you(hero).bglyph
                    elif you(hero).bc_order == BCPOS_BALL:
                        if you(hero).bc_felt & BC_CHAIN:
                            display.map_object(world, _xy(chain), chain)
                        else:
                            world.map.tile_at(_xy(ball)).glyph = you(hero).bglyph
                    you(hero).bc_felt &= ~BC_BALL
                if ballpos != chainpos:
                    you(hero).bglyph = world.map.tile_at(ballpos).glyph
                else:
                    you(hero).bglyph = you(hero).cglyph
                _movobj(world, ball, ballpos)
            elif control & BC_CHAIN:
                if you(hero).bc_felt & BC_CHAIN:
                    if you(hero).bc_order == BCPOS_DIFFER:
                        world.map.tile_at(_xy(chain)).glyph = you(hero).cglyph
                    elif you(hero).bc_order == BCPOS_CHAIN:
                        if you(hero).bc_felt & BC_BALL:
                            display.map_object(world, _xy(ball), ball)
                        else:
                            world.map.tile_at(_xy(chain)).glyph = you(hero).cglyph
                    you(hero).bc_felt &= ~BC_CHAIN
                if ballpos != chainpos:
                    you(hero).cglyph = world.map.tile_at(chainpos).glyph
                else:
                    you(hero).cglyph = you(hero).bglyph
                _movobj(world, chain, chainpos)
            you(hero).bc_order = bc_order(world)
        return
    # the sighted half: pick the pair up before the move, put it down after
    if before:
        if not control:
            # neither is moving: remember the stacking until the put-down
            you(hero).bc_order = bc_order(world)
        cpos = _remove_object(world, chain)
        display.newsym(world, cpos)
        if not _carried(hero, ball):
            bpos = _remove_object(world, ball)
            display.newsym(world, bpos)
    else:
        on_floor = not _carried(hero, ball)
        if (control & BC_CHAIN) or (not control and you(hero).bc_order == BCPOS_CHAIN):
            if on_floor:
                _place(world, ball, ballpos)
            _place(world, chain, chainpos)
        else:
            _place(world, chain, chainpos)
            if on_floor:
                _place(world, ball, ballpos)
        display.newsym(world, chainpos)
        if on_floor:
            display.newsym(world, ballpos)


# ============================================================
# drag_ball (ball.c 558-874)
# ============================================================


@dataclass
class DragResult:
    """The out-parameters of C's drag_ball (ball.c 560-562).

    ``keep_going`` is C's boolean return: True -- the hero may move and
    the caller places the ball & chain down afterwards (``move_bc(0,
    ...)`` with these squares); False -- the move is refused.
    """

    keep_going: bool = True
    control: int = 0
    ball: "Pos" = (0, 0)
    chain: "Pos" = (0, 0)
    cause_delay: bool = False


def drag_ball(
    world: World,
    x: int,
    y: int,
    rng,
    allow_drag: bool = True,
) -> Tuple[List[Event], DragResult]:
    """C: drag_ball (ball.c 560-874) -- the drag rules of a hero step.

    Called before the hero moves (C: hack.c 2862, trap.c 5408,
    dothrow.c 902, teleport.c 510).  The answer is the pair's new
    squares and a control mask (BC_CHAIN only when the chain alone has
    to move, BC_BALL | BC_CHAIN when the ball is dragged too), plus
    C's ``cause_delay`` "the drag costs a turn of movement".

    The chain-only half is the IS_CHAIN_ROCK geometry: the chain is
    never dragged into solid rock, and when the target square is rock
    the C macro jumps (``SKIP_TO_DRAG``) to the full drag; the port
    records the skip in a flag and falls through to the drag section.
    """
    hero = world.hero
    ball = current_ball(world)
    chain = current_chain(world)
    events: List[Event] = []
    if ball is None or chain is None:
        return events, DragResult(True)
    ballpos = _xy(ball)
    chainpos = _xy(chain)
    control = 0
    cause_delay = False

    # C 588-591: the chain is still within reach -- nothing moved
    if dist2((x, y), chainpos) <= 2:
        move_bc(world, 1, control, ballpos, chainpos)
        return events, DragResult(True, control, ballpos, chainpos, False)

    # C 593-772: only the chain needs to move?
    if _carried(hero, ball) or distmin((x, y), ballpos) <= 2:
        oldchain = chainpos
        control = BC_CHAIN
        move_bc(world, 1, control, ballpos, chainpos)
        if _carried(hero, ball):
            # move the chain only if necessary
            if distmin((x, y), chainpos) > 1:
                chainpos = hero.pos
            return events, DragResult(True, control, ballpos, chainpos, False)

        already_in_rock = (
            _is_chain_rock(world, hero.pos)
            or _is_chain_rock(world, chainpos)
            or _is_chain_rock(world, ballpos)
        )

        def chain_in_middle(chpos: "Pos") -> bool:
            return distmin((x, y), chpos) <= 1 and distmin(chpos, ballpos) <= 1

        d2 = dist2((x, y), ballpos)
        skip_to_drag = False
        hero_ball_d2 = dist2(hero.pos, ballpos)
        if d2 == 8:
            # two spaces diagonal from the ball: the chain goes in-between
            chainpos = ((ballpos[0] + x) // 2, (ballpos[1] + y) // 2)
            if _is_chain_rock(world, chainpos) and not already_in_rock:
                skip_to_drag = True
        elif d2 == 5:
            # distance 2/1 from the ball: move the chain to one of the two
            # squares between; C picks the one closest to the old chain
            if abs(x - ballpos[0]) == 1:
                tempx, tempx2 = x, ballpos[0]
                tempy = tempy2 = (ballpos[1] + y) // 2
            else:
                tempx = tempx2 = (ballpos[0] + x) // 2
                tempy, tempy2 = y, ballpos[1]
            rock1 = _is_chain_rock(world, (tempx, tempy))
            rock2 = _is_chain_rock(world, (tempx2, tempy2))
            if rock1 and not rock2 and not already_in_rock:
                if allow_drag:
                    if (hero_ball_d2 == 5 and dist2((x, y), (tempx, tempy)) == 1) or (
                        hero_ball_d2 == 4 and dist2((x, y), (tempx, tempy)) == 2
                    ):
                        skip_to_drag = True
                chainpos = (tempx2, tempy2)
            elif not rock1 and rock2 and not already_in_rock:
                if allow_drag:
                    if (hero_ball_d2 == 5 and dist2((x, y), (tempx2, tempy2)) == 1) or (
                        hero_ball_d2 == 4 and dist2((x, y), (tempx2, tempy2)) == 2
                    ):
                        skip_to_drag = True
                chainpos = (tempx, tempy)
            elif rock1 and rock2 and not already_in_rock:
                skip_to_drag = True
            elif dist2((tempx, tempy), oldchain) < dist2(
                (tempx2, tempy2), (oldchain[0], oldchain[1])
            ) or (
                dist2((tempx, tempy), oldchain) == dist2((tempx2, tempy2), oldchain)
                and _rn2(rng, 2)
            ):
                chainpos = (tempx, tempy)
            else:
                chainpos = (tempx2, tempy2)
        elif d2 == 4:
            # the ball is two spaces horizontally or vertically away
            if not chain_in_middle(oldchain):
                chainpos = ((x + ballpos[0]) // 2, (y + ballpos[1]) // 2)
                if _is_chain_rock(world, chainpos) and not already_in_rock:
                    skip_to_drag = True
        elif d2 == 2 and dist2((x, y), oldchain) == 4:
            # the special case: the chain sits across the diagonal
            if oldchain[1] == y:
                chainpos = (ballpos[0], chainpos[1])
            else:
                chainpos = (chainpos[0], ballpos[1])
            if _is_chain_rock(world, chainpos) and not already_in_rock:
                skip_to_drag = True
        else:
            # C's case 2 fallthrough, case 1 and case 0: do nothing if
            # the chain is already in the middle, else drag it to the
            # hero's old square, else to the hero's new square
            if not chain_in_middle(oldchain):
                if chain_in_middle(hero.pos):
                    chainpos = hero.pos
                else:
                    chainpos = (x, y)
        if not skip_to_drag:
            return events, DragResult(True, control, ballpos, chainpos, False)
        # C's SKIP_TO_DRAG: undo the chain move and fall into the drag
        chainpos = oldchain
        move_bc(world, 0, control, ballpos, chainpos)

    # --- drag: (C 774-874) ---
    if (
        invent.near_capacity(hero) > invent.SLT_ENCUMBER
        and dist2((x, y), (hero.pos[0], hero.pos[1])) <= 2
    ):
        carry = "carry all that and also " if hero.inventory else ""
        events.append(MessageEvent(f"You cannot {carry}drag the heavy iron ball."))
        # C 779: nomul(0) -- the refusal cancels the hero's multi-turn
        # action (core.hack.nomul_zero)
        events += nomul_zero(world)
        return events, DragResult(False, control, ballpos, chainpos, cause_delay)

    trap = traps.t_at(world, chainpos)
    chain_typ = world.map.tile_at(chainpos).typ
    ball_typ = world.map.tile_at(ballpos).typ
    pulled = is_pool(chain_typ) and (
        chain_typ == TerrainType.POOL
        or not is_pool(ball_typ)
        or ball_typ == TerrainType.POOL
    )
    if pulled or _is_pit(trap) or _is_hole(trap):
        if _levitating(world, hero):
            events.append(MessageEvent("You feel a tug from the iron ball."))
            if trap is not None:
                trap.seen = True
        else:
            # C 794-829: the jerk-back arm (the ball's HMON_DRAGGED hit,
            # the hero relocation and spoteffects) -- ledger row (hmon)
            events.append(MessageEvent("You are jerked back by the iron ball!"))
            control = BC_BALL
            move_bc(world, 1, control, ballpos, chainpos)
            ballpos = chainpos
            move_bc(world, 0, control, ballpos, chainpos)
            return events, DragResult(False, control, ballpos, chainpos, cause_delay)

    control = BC_BALL | BC_CHAIN
    move_bc(world, 1, control, ballpos, chainpos)
    if dist2((x, y), hero.pos) > 2:
        # Awful case: the hero teleported further than one square, so the
        # chain cannot be dragged -- both follow the hero.
        ballpos = chainpos = (x, y)
    else:
        newchain = hero.pos
        if dist2((x, y), chainpos) == 4 and not _is_chain_rock(world, newchain):
            newchain = ((x + chainpos[0]) // 2, (y + chainpos[1]) // 2)
            if _is_chain_rock(world, newchain):
                newchain = hero.pos
        ballpos = chainpos
        chainpos = newchain
    cause_delay = True
    return events, DragResult(True, control, ballpos, chainpos, cause_delay)


# ============================================================
# drop_ball / litter / drag_down / bc_sanity_check (ball.c 876-1107)
# ============================================================


def drop_ball(world: World, x: int, y: int, dx: int = 0, dy: int = 0) -> List[Event]:
    """C: drop_ball (ball.c 886-966) -- the punished hero drops the ball.

    The ball lands on another square (a throw, or the drag of a
    dropped ball) and pulls the hero after it: the chain is moved onto
    the hero's square and the hero steps onto the ball's square when
    it is safe (a pool or a pit / hole, the hero not levitating and
    nobody standing there).

    ``dx`` / ``dy`` are C's ``u.dx`` / ``u.dy`` (the hero's last move
    direction, 943-945): the square the hero came from.  The port has
    no move-direction state, so the caller passes it (dropz passes
    nothing -- the hero is not moving when the ball is dropped).
    """
    hero = world.hero
    events: List[Event] = []
    if is_blind(hero):
        you(hero).bc_order = bc_order(world)
        you(hero).bglyph = (
            you(hero).cglyph if you(hero).bc_order else world.map.tile_at((x, y)).glyph
        )
    if (x, y) == hero.pos:
        return events
    # C 900-931: the trapped-hero pull-out arm (the TT_* switch,
    # set_wounded_legs, reset_utrap, fill_pit) -- ledger row (utrap-type)
    ux0, uy0 = hero.pos
    trap = traps.t_at(world, (x, y))
    landing_ok = (
        not _levitating(world, hero)
        and world.monster_at((x, y)) is None
        and hero.stuck <= 0
        and (is_pool(world.map.tile_at((x, y)).typ) or _is_pit(trap) or _is_hole(trap))
    )
    # the in_out_region gate is a ledger row (region): the port always
    # allows the move
    if landing_ok:
        hero.pos = (x, y)
    elif dx or dy:
        hero.pos = (x - dx, y - dy)
    # else: no move-direction state -- the hero stays put
    if is_blind(hero):
        # drop the glyph under the chain, feel nothing, pick up the new one
        chain = current_chain(world)
        if you(hero).bc_felt & BC_CHAIN and chain is not None:
            world.map.tile_at(_xy(chain)).glyph = you(hero).cglyph
        you(hero).bc_felt = 0
        you(hero).cglyph = (
            you(hero).bglyph
            if you(hero).bc_order
            else world.map.tile_at(hero.pos).glyph
        )
    chain = current_chain(world)
    if chain is not None:
        _movobj(world, chain, hero.pos)  # C: movobj(uchain, u.ux, u.uy)
    if is_blind(hero):
        you(hero).bc_order = bc_order(world)
    display.newsym(world, (ux0, uy0))  # clean up the old position
    if (ux0, uy0) != hero.pos:
        # C: spoteffects(TRUE) -- ledger row (spot-effects)
        pass
    return events


def litter(world: World, rng) -> List[Event]:
    """C: litter (ball.c 970-988) -- the ball & chain cause the hero to
    lose inventory down the stairs.

    For every item in the pack (the ball excepted) the ``rnd(capacity)``
    lottery is spent by weight; a hit the hero CAN let go of is dropped
    with the "You drop %s and %s %s down the stairs with you." line.
    """
    hero = world.hero
    events: List[Event] = []
    ball = current_ball(world)
    capacity = invent.weight_cap(hero)
    from .drop import canletgo  # local import
    from .throw import hitfloor  # local import: throw <- wield <- ...

    for otmp in list(hero.inventory):
        if otmp is ball:
            continue
        if _rnd(rng, capacity) <= otmp.owt:
            if canletgo(world, hero, otmp, "") is None:
                they = "it" if otmp.quan == 1 else "they"
                falls = "falls" if otmp.quan == 1 else "fall"
                events.append(
                    MessageEvent(
                        f"You drop your {otmp.name} and {they}"
                        f" {falls} down the stairs with you."
                    )
                )
                worn.setnotworn(hero, otmp)
                invent.freeinv(world, hero.id, otmp)
                events += hitfloor(world, hero, otmp, False, rng)
    return events


def drag_down(world: World, rng) -> List[Event]:
    """C: drag_down (ball.c 991-1036) -- going down the stairs punished.

    ``forward`` is the ball falling ahead of the hero: the hero wields
    it, or holds it in a free hand (``rn2(3)`` decides the empty-hand
    case), or the hero is not carrying it at all.  The forward fall is
    a ``rn2(6)`` lottery; the backward one a ``rn2(2)`` smack plus a
    ``rnd(6)`` drag chance.  Both litter the pack.
    """
    hero = world.hero
    events: List[Event] = []
    ball = current_ball(world)
    if ball is None:
        return events
    wielded = worn.which_armor(world, hero, W_WEP) is ball
    carried = _carried(hero, ball)
    # C: forward = carried(uball) && (uwep == uball || !uwep || !rn2(3))
    # -- the rn2(3) is spent only when the hero holds a weapon that is
    # not the ball (C's short-circuit)
    forward = carried and (
        wielded or worn.which_armor(world, hero, W_WEP) is None or not _rn2(rng, 3)
    )
    if carried and not wield.welded(world, hero, ball):
        events.append(MessageEvent("You lose your grip on the iron ball."))
    dragchance = 3
    if forward:
        if _rn2(rng, 6):
            events.append(MessageEvent("The iron ball drags you downstairs!"))
            events += _losehp(
                world, hero, _rnd(rng, 6), "dragged downstairs by an iron ball", rng
            )
            events += litter(world, rng)
    else:
        if _rn2(rng, 2):
            events.append(MessageEvent("The iron ball smacks into you!"))
            events += _losehp(world, hero, _rnd(rng, 20), "iron ball collision", rng)
            events += exercise(world, A_STR, False, rng)  # C: 1025
            dragchance -= 2
        if dragchance >= _rnd(rng, 6):
            events.append(MessageEvent("The iron ball drags you downstairs!"))
            events += _losehp(
                world, hero, _rnd(rng, 3), "dragged downstairs by an iron ball", rng
            )
            events += exercise(world, A_STR, False, rng)  # C: 1032
            events += litter(world, rng)
    return events


def bc_sanity_check(world: World) -> List[str]:
    """C: bc_sanity_check (ball.c 1039-1107) -- the wizard-mode check.

    C reports through ``impossible()``; the port collects the same
    findings as strings (an empty list is the healthy state).  The
    checks are C's: Punished without the two objects (or the objects
    without Punished), the ball's type / where-state / worn bits, the
    chain's, and the "should be under or next to the hero" distance
    rule.
    """
    hero = world.hero
    ball = current_ball(world)
    chain = current_chain(world)
    problems: List[str] = []
    if you(hero).uball is not None and chain is None:
        # C: Punished && (!uball || !uchain)
        problems.append("Punished without attached chain?")
    elif you(hero).uball is None and (
        you(hero).uchain is not None or ball is not None or chain is not None
    ):
        # C: !Punished && (uball || uchain)
        problems.append("Attached ball or chain without being Punished?")
    freechain = chain is None or chain.pos is None
    freeball = ball is None or ball.pos is None
    from .objects import O  # local import: the object table is large

    if ball is not None:
        if (
            ball.otyp != int(O.HEAVY_IRON_BALL)
            or (freeball ^ freechain)
            or not (ball.owornmask & W_BALL)
            or (ball.owornmask & ~(W_BALL | W_WEP | W_SWAPWEP | W_QUIVER))
        ):
            problems.append(
                f"uball: type {ball.otyp}, where "
                f"{'free' if freeball else 'floor'}, "
                f"wornmask=0x{ball.owornmask:08x}"
            )
    if chain is not None:
        if (
            chain.otyp != int(O.IRON_CHAIN)
            or (freechain ^ freeball)
            or not (chain.owornmask & W_CHAIN)
            or (chain.owornmask & ~W_CHAIN)
        ):
            problems.append(
                f"uchain: type {chain.otyp}, where "
                f"{'free' if freechain else 'floor'}, "
                f"wornmask=0x{chain.owornmask:08x}"
            )
    if ball is not None and chain is not None and not (freeball and freechain):
        cx, cy = _xy(chain)
        bx, by = hero.pos if _carried(hero, ball) else _xy(ball)
        if (
            abs(cx - hero.pos[0]) > 1
            or abs(cy - hero.pos[1]) > 1
            or abs(bx - cx) > 1
            or abs(by - cy) > 1
        ):
            problems.append(
                f"b&c distance: you@<{hero.pos[0]},{hero.pos[1]}>, "
                f"chain@<{cx},{cy}>, ball@<{bx},{by}>"
            )
    return problems
