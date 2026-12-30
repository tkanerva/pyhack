"""The flight path of a thrown object (port of src/zap.c#bhit, the one
piece of the throwing machinery that lives in neither `dothrow.c` nor
`mthrowu.c`).

C's `bhit()` (zap.c 3840-4153) answers one question for every missile
in the game -- "where does it end up, and what does it stop at?" -- by
walking the line square by square from the thrower and leaving the
answer in the `gb.bhitpos` global (`gb.bhitpos` is the LANDING square;
the return value is the monster it stopped at, or NULL).  `throwit()`
(the hero, dothrow.c 1676-1679) and `m_throw()` (the monsters,
mthrowu.c 700+) both call it, which is why the walker is its own
module here: the two halves of the throw wave share it, and the beams
(`zap.c#dobuzz`) will migrate onto it later (PLAN-THROW.md phase I).

What the port keeps, in C's order (the line numbers are `bhit`'s):

- the map edge: step off the map, back up one square, stop
  (3893-3897 -- the missile lands on the last legal square);
- the water wall: `IS_WATERWALL` (WATER) and LAVAWALL stop a thrown
  object *on* that square, with no back-up (3909-3912) -- an ordinary
  pool does NOT stop it, the missile flies over and lands in the water
  (that is `throwit`'s floor handling, not the walker's);
- the first living monster (3940-3953, 4008-4043): a thrown missile
  always stops on it, `fhitm` or no `fhitm`;
- the sink: a physical object falls onto a sink and stops there
  (4106-4107);
- the blocking terrain test (4090-4094): `!ZAP_POS(typ)` -- every
  terrain below POOL, i.e. stone, walls, trees, a secret door or
  corridor -- or a closed door, which backs up one square and stops.

Deliberate divergences (PLAN-THROW.md §5):

- **No animation.** C paints the glyph along the path with `tmp_at` /
  `nh_delay_output` (3875-3882, 4095-4102); the console redraws per
  turn, so there is nothing to paint and nothing to clean up.
- **No `fhitm` / `fhito` callbacks.** C passes two function pointers
  and uses them for the zap and the kick halves; the throw path passes
  NULL for both (`throwit` handles the monster itself, via
  `throwit_mon_hit`).  The port has one object in flight at a time and
  the caller knows what it threw, so it returns a `Flight` value and
  cannot be told to do anything.
- **No `gb.bhitpos` global, no `gt.thrownobj`.** The answer travels as
  the return value (PLAN-THROW.md decision 4 -- the `ZapSpec` pattern).
- **The deferred branches are named, not silent.**  Iron bars
  (3918-3927) need `IRONBARS` terrain that no generator makes; the web
  trap (3942-3953) needs a web, and the port's trap table
  (PLAN-MAKEMON.md phase G's `mktrap`) never places one; the rock that
  skips across a pool (3870-3873, 3955-3984) needs a rock thrown at a
  pool; the shade's miss and the mimic pretending to be an object
  (3997-4006) need `shade_miss` / `M_AP_*`, both unported; the heavy
  iron ball's boulder / drag test (4110-4133) needs `ball.c`'s chain;
  and the shopkeeper's catch (3899-3904 -- `is_pick(obj) &&
  inside_shop(x, y) && shkcatch(...)`, which would make a thrown pick
  land in the shopkeeper's hand) has no shop (§5.3).
  None of them is reachable today, and the two that DRAW (the rock skip
  and the web, one `rn2(3)` each) draw only when their terrain exists
  -- which is why this walker takes no rng at all.  When one of them
  lands, the draw arrives with it.
- **Only two of C's six call types are ported here.**  `ZAPPED_WAND`
  landed with H1b-2c-ii in `core/zap.py`'s `_zap_beam` -- C's `bhit`
  is deliberately pure (no rng, no events), so the beam walk lives
  with its only caller (weffects' IMMEDIATE arm); this module's
  `BhitType.ZAPPED_WAND` stays unported on purpose.  `FLASHED_LIGHT`
  and `INVIS_BEAM` walk the same squares with a different "what
  happens on each" step; they belong to the wave that ports real
  beams (PLAN-THROW.md phase I, PLAN-BREATH.md).

The walker never mutates: it reads the map, the actors and the terrain
and returns a value.  Every mutation of the missile (`freeinv`,
`place_object`, `useup`, breakage) is the caller's, through the
single writers -- the same split `drop` / `pickup` use.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional

from .types import (
    DoorMask,
    Monster,
    Pos,
    TerrainType,
    World,
    is_door,
    is_obstructed,
)


class BhitType(Enum):
    """What is flying (C: enum bhit_call_types, include/hack.h 119-126,
    same names and order).

    `bhit` serves the first two; the other four are named so the
    call types have one home in the tree and the enum does not move
    when the beams land (PLAN-THROW.md phase I).
    """

    ZAPPED_WAND = auto()  # C: 0 -- dobuzz's beam; the zap wave
    THROWN_WEAPON = auto()  # C: 1 -- throwit's missile
    THROWN_TETHERED_WEAPON = auto()  # C: 2 -- the aklys; same walk
    # C: 3 -- dokick's kicked object (PLAN-KICK.md phase A): the walk
    # is the same as a thrown weapon's -- C's per-square difference is
    # the fhito / fhitm callbacks, which the port does not have (the
    # caller resolves a hit with thitmonst, exactly as throwit does)
    KICKED_WEAPON = auto()
    FLASHED_LIGHT = auto()  # C: 4 -- a camera / a light flash
    INVIS_BEAM = auto()  # C: 5 -- the invisibility beam


@dataclass(frozen=True)
class Flight:
    """Where a missile ended up (C: the `gb.bhitpos` global plus
    ``bhit``'s return value, as one frozen value).

    ``pos`` is the landing square -- the monster's square when
    ``target`` is set, the blocking square (a wall backs the missile
    off one square first, a sink and a water wall do not), or the last
    square the range reached.  ``target`` is the living monster the
    flight stopped at (C's return value), ``blocked`` is True when
    terrain or the map edge stopped it short of its range.

    ``destroyed`` and ``returned`` are the caller's half: `throwit`
    fills them when the missile breaks (C's `*pobj == NULL`, phase F)
    or comes back to the hand (the aklys / boomerang, phase H).  The
    walker itself never sets them -- it does not touch the object.
    """

    pos: Pos
    target: Optional[Monster] = None
    blocked: bool = False
    destroyed: bool = False
    returned: bool = False


def closed_door(world: World, pos: Pos) -> bool:
    """C: closed_door (src/monmove.c 2183-2187) -- a door whose mask has
    D_CLOSED or D_LOCKED.

    D_TRAPPED does not count (C's mask is exactly those two bits), so
    the port does not reuse ``Tile.is_door_open``, whose passability
    test also treats a trapped door as shut.
    """
    if not world.map.in_bounds(pos):
        return False
    tile = world.map.tile_at(pos)
    return is_door(tile.typ) and bool(
        tile.door_mask & (DoorMask.CLOSED | DoorMask.LOCKED)
    )


def blocking_terrain(world: World, pos: Pos) -> bool:
    """C: blocking_terrain (src/mthrowu.c 1281-1288) -- the terrain test
    a monster's line of fire uses: off the map, absolutely
    non-accessible (`IS_OBSTRUCTED`: STONE..SCORR), a closed door, a
    wall of water or a lava wall.

    C has this predicate twice -- once here for `linedup`, once inline
    in `bhit`'s stop test -- with slightly different arms (the walker
    uses `ZAP_POS`, which is the same set, and adds the bars, the sink
    and the web).  The port keeps ONE predicate, in this module, and
    `core.mthrowu` imports it (PLAN-THROW.md phase A item 3).
    """
    if not world.map.in_bounds(pos):
        return True
    typ = world.map.tile_at(pos).typ
    return (
        is_obstructed(typ)
        or closed_door(world, pos)
        or typ == TerrainType.WATER
        or typ == TerrainType.LAVAWALL
    )


def bhit(
    world: World,
    start: Pos,
    delta: Pos,
    max_range: int,
    kind: BhitType = BhitType.THROWN_WEAPON,
) -> Flight:
    """Walk a missile from `start` in the direction `delta` (a unit
    step: one of the eight C `u.dx/u.dy` pairs) for at most `max_range`
    squares and answer where it stopped (C: `bhit`, zap.c 3840-4153).

    `start` is the THROWER's square, not the first square flown
    through: the first step is always `start + delta`, exactly as C's
    `while (range-- > 0)` loop begins with `gb.bhitpos += ddx/ddy`.
    A `max_range` of 0 therefore answers `start` itself -- C's "the
    range is spent before the first step" case, which `throwit` reaches
    only on a levitating hero (the recoil rule).

    The hero is never the target: C's `m_at(x, y)` walks `fmon`, which
    does not contain `&gy.youmonst`, and a missile aimed at the
    thrower's own square is refused before the walk (`throw_obj`'s
    "You cannot throw an object at yourself.").  The guard below keeps
    the two rules in one place.

    `THROWN_TETHERED_WEAPON` walks exactly like a thrown weapon in the
    port: C's only difference is the display pointer it hands to
    `tmp_at` (3877-3880), and there is no display.
    """
    if kind not in (
        BhitType.THROWN_WEAPON,
        BhitType.THROWN_TETHERED_WEAPON,
        BhitType.KICKED_WEAPON,
    ):
        raise NotImplementedError(
            f"bhit: {kind.name} is not ported (PLAN-THROW.md phase I: "
            "the beams and the flash walk these squares with a "
            "different per-square step)"
        )
    dx, dy = delta
    pos = start
    if max_range <= 0:
        return Flight(pos=pos)
    while max_range > 0:
        max_range -= 1
        pos = (pos[0] + dx, pos[1] + dy)
        if not world.map.in_bounds(pos):
            # C 3893-3897: back up one square and stop -- the missile
            # lands on the last legal square
            return Flight(pos=(pos[0] - dx, pos[1] - dy), blocked=True)
        typ = world.map.tile_at(pos).typ
        if typ == TerrainType.WATER or typ == TerrainType.LAVAWALL:
            # C 3909-3912: a wall of water / lava stops it ON this
            # square (no back-up -- the missile falls in)
            return Flight(pos=pos, blocked=True)
        # C 3918-3927 (iron bars) is deferred: no generator makes
        # IRONBARS terrain (PLAN-THROW.md §5.10)
        monster = world.monster_at(pos)
        if monster is not None and not monster.is_hero:
            return Flight(pos=pos, target=monster)
        # C 3942-3953 (a thrown object caught in a web, !rn2(3)) is
        # deferred: the trap table never places a web, so there is no
        # draw to keep here (PLAN-MAKEMON.md phase G's mktrap)
        if typ == TerrainType.SINK:
            # C 4106-4107: a physical object falls onto the sink and
            # stops there
            return Flight(pos=pos, blocked=True)
        if is_obstructed(typ) or closed_door(world, pos):
            # C 4090-4094: !ZAP_POS(typ) || closed_door(x, y) -- back
            # up and stop in front of it.  ZAP_POS is `typ >= POOL`
            # (rm.h 127), i.e. is_obstructed()'s complement: STONE, the
            # walls, a tree, a secret door and a corridor all block a
            # missile
            return Flight(pos=(pos[0] - dx, pos[1] - dy), blocked=True)
    return Flight(pos=pos)


__all__ = [
    "BhitType",
    "Flight",
    "bhit",
    "blocking_terrain",
    "closed_door",
]
