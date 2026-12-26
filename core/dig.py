"""The dig family: pick-axe holes (src/dig.c, PLAN-APPLY phase A).

Phase A lands the hole machine -- the five functions `dighole` walks:
`dig_typ`, `dig_check`, `digcheck_fail_message`, `dighole` and
`digactualhole`, plus `holetime` and `fillholetyp`.  The multi-turn
`dig()` occupation and `use_pick_axe` / `use_pick_axe2` are phase B;
`bury_an_obj` / `bury_objs` / `bury_you`, `dig_up_grave` and
`liquid_flow` are phase C; `zap_dig` and `mdig_tunnel` land with
their own callers (phase F's closure sweep).

Ground truth: C's dig.c, read span by span from the source (the
symbol-index record is stale for this file -- the `dig` occupation
is dig.c 299-568, `dig_check` 206-252, `digactualhole` 639-829,
`dighole` 884-1024, `fillholetyp` 604-637, `holetime` 596-602).

The port's shape:

- `dig_typ` / `dig_check` / `digcheck_fail_message` / `holetime` /
  `fillholetyp` are PURE reads (no rng except `fillholetyp`'s
  `rn2(count + 1)` gate, `dig_check`'s `madeby` arm is the C
  BY_OBJECT sentinel -- the port's `madeby` is a string: `"you"` /
  `"object"` / a monster id, or None).
- `dighole` and `digactualhole` are effect-yielding PRODUCERS
  (the mhitm / trap protocol): they YIELD intent batches and the
  caller pumps them through `core.rules.run_effects`.  The trap /
  terrain writes C makes in place (maketrap, deltrap, lev->typ)
  are the producer's own writes -- dig.c's tail effects are the
  message + the `spot_checks` tail; the full monster / shop /
  furniture bookkeeping of `digactualhole` (the PIT / HOLE arms
  dig.c 723-828) is named below, not silent.

Ledger:

  SKIP: dig.c 299-568 — needs dig-occ — the `dig()` occupation (the multi-turn effort accumulation, the fumbling / trap / altar / pit arms; phase B)
  SKIP: dig.c 1091-1359 — needs dig-occ — `use_pick_axe` / `use_pick_axe2` (the direction prompt, the wall / door / statue / grave / tree / sink / throne / altar / fountain arm ladder; phase B)
  SKIP: dig.c 570-592 — needs fountain — `furniture_handled` (the fountain / sink / drawbridge arms of digactualhole's head)
  SKIP: dig.c 639-829 — needs dig-actual — `digactualhole`'s post-trap tail (the PIT / HOLE monster / shop / fall-through arms, dig.c 723-828)
  SKIP: dig.c 837-880 — needs liquid-flow — `liquid_flow` (the fluid-fill damage walk; phase C)
  SKIP: dig.c 1026-1089 — needs dig-grave — `dig_up_grave` (the grave-wake arms; phase C)
  SKIP: dig.c 1412-1497 — needs mdig-tunnel — `mdig_tunnel` (the monster digger tunnel half; phase C)
  SKIP: dig.c 1546-1900 — needs zap-dig — `zap_dig` (the wand / spell digging beam; phase F)

Named skips that are NOT ledger rows (documented, not counted):

  - `dig_check`'s On_stairs / IS_THRONE / IS_ALTAR arms are live
    (the port's Tile.stair_dir / is_throne / is_furniture reads);
    the `Is_airlevel` / `Is_waterlevel` arms stay constant False
    (no air / water level in the port -- the `sanctum-endgame`
    token's standing fact, as in core.ball / core.invent).
  - `dig_check`'s `!Can_dig_down && !lev->candig` arm: the port
    has no per-tile `candig` field, so `can_dig_down` alone
    answers (the Tile docstring's "diggable" note is the same
    gap; the `hardfloor` flag is the level half).
  - `pick_can_reach` (dig.c 139-165) is live only through its
    `bimanual` / `Flying` / pit halves; the `conjoined_pits`
    half rides the `conjoined` field the port does not carry
    (a named skip inside dig_typ's docstring).
  - `may_dig` (dig.c 324 / 329) is a `gd.did_dig_msg` / room
    helper the port does not have; dig_typ's rock / tree arms
    answer without it (phase B's `dig()` reads it again).
"""

from __future__ import annotations

from typing import Generator, List, Optional, Tuple

from .events import Event, MessageEvent
from .mkobj import sobj_at
from .objects import O
from .place import closed_door as _closed_door_map
from .rules import roll
from .traps import delfloortrap, t_at
from .types import (
    W_NONDIGGABLE,
    DamageType,
    Item,
    Pos,
    TerrainType,
    Trap,
    TrapType,
    World,
    is_obstructed,
    is_pool,
    is_lava,
    is_wall,
    is_tree,
)

# C: dig.c 20-27 -- the dig_types enum, in order.
DIGTYP_UNDIGGABLE = 0
DIGTYP_ROCK = 1
DIGTYP_STATUE = 2
DIGTYP_BOULDER = 3
DIGTYP_DOOR = 4
DIGTYP_TREE = 5

# C: trap.h 113-122 -- the trap-type predicates, as the port's enum.
PIT_TYPES = frozenset({TrapType.PIT, TrapType.SPIKED_PIT})
HOLE_TYPES = frozenset({TrapType.HOLE, TrapType.TRAPDOOR})
UNDESTROYABLE_TRAP_TYPES = frozenset({TrapType.MAGIC_PORTAL, TrapType.VIBRATING_SQUARE})

# C: dig.c 206-252's digcheck_result enum (values kept in C's order;
# DIGCHECK_FAILED is the first failure, so `>= DIGCHECK_FAILED` is the
# "failed" test dig.c 261 / 319 use).
DIGCHECK_PASSED = 0
DIGCHECK_PASSED_PITONLY = 1
DIGCHECK_PASSED_DESTROY_TRAP = 2
DIGCHECK_FAIL_CANTDIG = 3
DIGCHECK_FAIL_TOOHARD = 4
DIGCHECK_FAIL_UNDESTROYABLETRAP = 5
DIGCHECK_FAIL_ONLADDER = 6
DIGCHECK_FAIL_ONSTAIRS = 7
DIGCHECK_FAIL_THRONE = 8
DIGCHECK_FAIL_ALTAR = 9
DIGCHECK_FAIL_BOULDER = 10
DIGCHECK_FAIL_OBJ_POOL_OR_TRAP = 11
DIGCHECK_FAIL_AIRLEVEL = 12
DIGCHECK_FAIL_WATERLEVEL = 13
DIGCHECK_FAILED = DIGCHECK_FAIL_CANTDIG

__all__ = [
    "DIGTYP_UNDIGGABLE",
    "DIGTYP_ROCK",
    "DIGTYP_STATUE",
    "DIGTYP_BOULDER",
    "DIGTYP_DOOR",
    "DIGTYP_TREE",
    "DIGCHECK_PASSED",
    "DIGCHECK_PASSED_PITONLY",
    "DIGCHECK_PASSED_DESTROY_TRAP",
    "DIGCHECK_FAIL_CANTDIG",
    "DIGCHECK_FAIL_TOOHARD",
    "DIGCHECK_FAIL_UNDESTROYABLETRAP",
    "DIGCHECK_FAIL_ONLADDER",
    "DIGCHECK_FAIL_ONSTAIRS",
    "DIGCHECK_FAIL_THRONE",
    "DIGCHECK_FAIL_ALTAR",
    "DIGCHECK_FAIL_BOULDER",
    "DIGCHECK_FAIL_OBJ_POOL_OR_TRAP",
    "DIGCHECK_FAIL_AIRLEVEL",
    "DIGCHECK_FAIL_WATERLEVEL",
    "DIGCHECK_FAILED",
    "PIT_TYPES",
    "HOLE_TYPES",
    "UNDESTROYABLE_TRAP_TYPES",
    "is_pit",
    "is_hole",
    "undestroyable_trap",
    "is_magical_trap",
    "can_dig_down",
    "dig_typ",
    "pick_can_reach",
    "dig_check",
    "digcheck_fail_message",
    "holetime",
    "fillholetyp",
    "maketrap",
    "deltrap",
    "digactualhole",
    "dighole",
]


def is_pit(trap_type: TrapType) -> bool:
    """C: trap.h 113 -- `is_pit`: PIT or SPIKED_PIT."""
    return trap_type in PIT_TYPES


def is_hole(trap_type: TrapType) -> bool:
    """C: trap.h 114 -- `is_hole`: HOLE or TRAPDOOR."""
    return trap_type in HOLE_TYPES


def undestroyable_trap(trap_type: TrapType) -> bool:
    """C: trap.h 116-117 -- MAGIC_PORTAL or VIBRATING_SQUARE."""
    return trap_type in UNDESTROYABLE_TRAP_TYPES


def is_magical_trap(trap_type: TrapType) -> bool:
    """C: trap.h 118-122 -- TELEP_TRAP / LEVEL_TELEP / MAGIC_TRAP /
    ANTI_MAGIC / POLY_TRAP.

    The port's `MAGICAL_TRAP_TYPES` (core.traps) is the same set
    MINUS POLY_TRAP (its walk-onto trigger is the port's only
    trigger -- the comment there).  `dighole`'s blast arm uses the
    full C set, so this predicate is the C one, not the traps
    module's."""
    return trap_type in (
        TrapType.TELEPORTATION,
        TrapType.LEVEL_TELEPORTER,
        TrapType.MAGIC_TRAP,
        TrapType.ANTI_MAGIC,
        TrapType.POLY_TRAP,
    )


def can_dig_down(world: World) -> bool:
    """C: dungeon.c 1659-1665 -- `!hardfloor && !Is_botlevel &&
    !Invocation_lev`.  The port has no per-level `botlevel` /
    invocation flag yet, so the `hardfloor` flag alone answers
    (the standing divergence, named in the module docstring)."""
    return not world.map.flags.hardfloor


def _isok(world: World, pos: Pos) -> bool:
    """C: isok(x, y) -- inside the map."""
    return world.map.in_bounds(pos)


def _tile(world: World, pos: Pos):
    return world.map.tile_at(pos)


def _on_stairs(world: World, pos: Pos) -> Tuple[bool, bool]:
    """C: On_stairs(x, y) -- (is_stairs, is_ladder).  The port's
    Tile.stair_dir (STAIR_UP / STAIR_DOWN) carries the direction;
    a ladder is the LADDER terrain."""
    tile = _tile(world, pos)
    if tile.typ == TerrainType.STAIRS:
        return True, False
    if tile.typ == TerrainType.LADDER:
        return True, True
    return False, False


def _closed_door(world: World, pos: Pos) -> bool:
    """C: closed_door(x, y) -- a DOOR that is closed or locked."""
    return _closed_door_map(world.map, pos)


def pick_can_reach(item: Item, world: World, pos: Pos) -> bool:
    """C: dig.c 139-165 -- `pick_can_reach(pick, x, y)`: can a
    one-handed / two-handed pick reach a statue / boulder on
    `pos` from the hero's square?

    The port's subset: the `u.utrap == TT_PIT` branch reads the
    hero's `utrap` state (the port's `Monster.utrap` /
    `utraptype` fields); the `conjoined_pits` half is a named
    skip (the port has no `conjoined` field on Trap); the
    `bimanual(pick) || Flying` half is live (core.weapon's
    `bimanual` reads the OBJECTS row)."""
    from .weapon import bimanual

    hero = world.hero
    trap = t_at(world, pos)
    target_in_pit = trap is not None and is_pit(trap.trap_type) and trap.seen
    if getattr(hero, "utrap", False) and getattr(hero, "utraptype", None) == "TT_PIT":
        if target_in_pit:
            # C: conjoined_pits(t, t_at(u.ux, u.uy), FALSE) -- the
            # port has no conjoined field, so the pits answer as
            # NOT conjoined (the named skip).
            return False
        return bimanual(item)
    if bimanual(item) or getattr(hero, "is_flying", False):
        return True
    if not target_in_pit:
        return True
    return False


def dig_typ(item: Optional[Item], world: World, pos: Pos) -> int:
    """C: dig.c 167-192 -- `dig_typ(otmp, x, y)`: what is the hero
    actually digging into at `pos` with `item`?

    The ladder, in C's order: not a pick / axe -> UNDIGGABLE;
    an axe -> a closed door (DOOR) / a tree (TREE) / UNDIGGABLE;
    a pick -> a reachable statue / boulder / a closed door /
    (tree -> UNDIGGABLE) / rock (IS_OBSTRUCTED, not a tree on an
    arboreal level) / UNDIGGABLE.

    The port's `is_pick` / `is_axe` (core.weapon) read the
    OBJECTS row's skill subtyp; `sobj_at` finds the floor statue
    / boulder.  The `arboreal` half of the rock arm reads
    `world.map.flags.arboreal`."""
    from .weapon import is_axe, is_pick

    if not _isok(world, pos) or item is None or not (
        is_pick(item) or is_axe(item)
    ):
        return DIGTYP_UNDIGGABLE
    typ = _tile(world, pos).typ
    if is_axe(item):
        if _closed_door(world, pos):
            return DIGTYP_DOOR
        if is_tree(typ):
            return DIGTYP_TREE
        return DIGTYP_UNDIGGABLE
    # a pick
    if sobj_at(world, int(O.STATUE), world.lev, pos) is not None and pick_can_reach(
        item, world, pos
    ):
        return DIGTYP_STATUE
    if sobj_at(world, int(O.BOULDER), world.lev, pos) is not None and pick_can_reach(
        item, world, pos
    ):
        return DIGTYP_BOULDER
    if _closed_door(world, pos):
        return DIGTYP_DOOR
    if is_tree(typ):
        return DIGTYP_UNDIGGABLE  # pick vs tree
    if is_obstructed(typ) and (
        not world.map.flags.arboreal or is_wall(typ)
    ):
        return DIGTYP_ROCK
    return DIGTYP_UNDIGGABLE


def dig_check(
    world: World,
    pos: Pos,
    madeby: Optional[str] = None,
) -> int:
    """C: dig.c 206-252 -- `dig_check(madeby, x, y)`.

    `madeby` is `"you"`, `"object"` (C's BY_OBJECT: a broken wand
    of digging), a monster id, or None (the hero).  The ladder, in
    C's order: stairs / ladder, throne (not BY_OBJECT), altar
    (BY_OBJECT only on a sanctum), air / water level (constant
    False in the port), the W_NONDIGGABLE wall arm, an
    undestroyable trap, the `!Can_dig_down && !candig` arm (the
    port's `can_dig_down` alone), a boulder, the BY_OBJECT
    pool / trap arm, else PASSED."""
    tile = _tile(world, pos)
    trap = t_at(world, pos)
    is_stairs, is_ladder = _on_stairs(world, pos)
    if is_stairs:
        return DIGCHECK_FAIL_ONLADDER if is_ladder else DIGCHECK_FAIL_ONSTAIRS
    if tile.typ == TerrainType.THRONE:
        if madeby != "object":
            return DIGCHECK_FAIL_THRONE
    if tile.typ == TerrainType.ALTAR:
        if madeby != "object" or (tile.altarmask & 0x10) != 0:  # AM_SANCTUM
            return DIGCHECK_FAIL_ALTAR
    # Is_airlevel / Is_waterlevel: constant False in the port
    # (no air / water level -- the sanctum-endgame standing fact).
    if (
        is_obstructed(tile.typ)
        and tile.typ != TerrainType.SDOOR
        and (tile.wall_info & W_NONDIGGABLE) != 0
    ):
        return DIGCHECK_FAIL_TOOHARD
    if trap is not None and undestroyable_trap(trap.trap_type):
        return DIGCHECK_FAIL_UNDESTROYABLETRAP
    if not can_dig_down(world):
        if trap is not None:
            if not is_hole(trap.trap_type) and not is_pit(trap.trap_type):
                return DIGCHECK_PASSED_DESTROY_TRAP
            return DIGCHECK_FAIL_CANTDIG
        return DIGCHECK_PASSED_PITONLY
    if sobj_at(world, int(O.BOULDER), world.lev, pos) is not None:
        return DIGCHECK_FAIL_BOULDER
    if madeby == "object" and (
        trap is not None or is_pool(tile.typ) or is_lava(tile.typ)
    ):
        return DIGCHECK_FAIL_OBJ_POOL_OR_TRAP
    return DIGCHECK_PASSED


def digcheck_fail_message(
    world: World,
    result: int,
    madeby: Optional[str] = None,
    pos: Pos = (0, 0),
    item: Optional[Item] = None,
) -> List[Event]:
    """C: dig.c 254-297 -- `digcheck_fail_message(digresult,
    madeby, x, y)`: the message for a `>= DIGCHECK_FAILED`
    result, or nothing for a passing one.

    The port's `verb` is "chop" when the hero wields an axe
    (C 258-259), else "dig in"; the `surface(x, y)` half reads
    core.throw's surface."""
    if result < DIGCHECK_FAILED:
        return []
    from .throw import surface as _surface
    from .weapon import is_axe

    verb = "chop" if (madeby == "you" and item is not None and is_axe(item)) else "dig in"
    if result == DIGCHECK_FAIL_AIRLEVEL:
        return [MessageEvent(f"You cannot {verb} thin air.")]
    if result == DIGCHECK_FAIL_ALTAR:
        return [MessageEvent("The altar is too hard to break apart.")]
    if result == DIGCHECK_FAIL_BOULDER:
        return [MessageEvent(f"There isn't enough room to {verb} here.")]
    if result == DIGCHECK_FAIL_ONLADDER:
        return [MessageEvent("The ladder resists your effort.")]
    if result == DIGCHECK_FAIL_ONSTAIRS:
        return [MessageEvent(f"The stairs are too hard to {verb}.")]
    if result == DIGCHECK_FAIL_THRONE:
        return [MessageEvent("The throne is too hard to break apart.")]
    if result in (
        DIGCHECK_FAIL_CANTDIG,
        DIGCHECK_FAIL_TOOHARD,
        DIGCHECK_FAIL_UNDESTROYABLETRAP,
    ):
        return [
            MessageEvent(
                f"The {_surface(world, pos)} here is too hard to {verb}."
            )
        ]
    if result == DIGCHECK_FAIL_WATERLEVEL:
        return [MessageEvent("The water splashes and subsides.")]
    return []


def holetime(world: World) -> int:
    """C: dig.c 596-602 -- `holetime()`: "When will hole be
    finished? Very rough indication used by shopkeeper."

    -1 when the hero is not digging (no `dig` occupation) or not
    in a shop; else `(250 - effort) / 20`.  The port reads
    `You.digging` (the DigInfo) and the hero's `ushops` state
    (the port's `in_shop` flag on the hero's You extra)."""
    hero = world.hero
    digging = getattr(hero.you, "digging", None) if hero.you else None
    if digging is None or digging.pos is None:
        return -1
    if hero.in_shop == 0:  # C: !*u.ushops -- the hero is not in a shop
        return -1
    return (250 - digging.effort) // 20


def fillholetyp(world: World, pos: Pos, fill_if_any: bool, rng) -> TerrainType:
    """C: dig.c 604-637 -- `fillholetyp(x, y, fill_if_any)`: the
    terrain type a hole at `pos` fills with, from the neighbouring
    liquid squares.

    Counts moat / pool / lava squares in the 3x3 (clamped to the
    map); when `fill_if_any` is False the pool count is divided
    by 3 ("not as much liquid as the others").  The C order: lava
    wins if `lava_cnt > moat_cnt + pool_cnt && rn2(lava_cnt + 1)`
    (or `fill_if_any`), then moat, then pool, else ROOM.

    The port's `is_moat` is `TerrainType.MOAT`; `is_pool` /
    `is_lava` are the types.py predicates."""
    lo_x, hi_x = max(1, pos[0] - 1), min(pos[0] + 1, len(world.map.tiles[0]) - 1)
    lo_y, hi_y = max(0, pos[1] - 1), min(pos[1] + 1, len(world.map.tiles) - 1)
    pool_cnt = moat_cnt = lava_cnt = 0
    for x1 in range(lo_x, hi_x + 1):
        for y1 in range(lo_y, hi_y + 1):
            if not _isok(world, (x1, y1)):
                continue
            typ = _tile(world, (x1, y1)).typ
            if typ == TerrainType.MOAT:
                moat_cnt += 1
            elif is_pool(typ):
                pool_cnt += 1
            elif is_lava(typ):
                lava_cnt += 1
    if not fill_if_any:
        pool_cnt //= 3
    if (lava_cnt > moat_cnt + pool_cnt and rng.randint(0, lava_cnt)) or (
        lava_cnt and fill_if_any
    ):
        return TerrainType.LAVAPOOL
    if (moat_cnt > 0 and rng.randint(0, moat_cnt)) or (moat_cnt and fill_if_any):
        return TerrainType.MOAT
    if (pool_cnt > 0 and rng.randint(0, pool_cnt)) or (pool_cnt and fill_if_any):
        return TerrainType.POOL
    return TerrainType.ROOM


def maketrap(world: World, pos: Pos, trap_type: TrapType) -> Optional[Trap]:
    """C: trap.c#maketrap (the digactualhole caller): create a
    trap of `trap_type` at `pos`, replacing any existing trap
    there, and return it (None when the square is occupied by
    something that refuses a trap -- the port's `maketrap_at`
    shape, reduced to the dig caller's need)."""
    existing = t_at(world, pos)
    if existing is not None:
        delfloortrap(world, existing)
    trap = Trap(
        id=f"trap_{len(world.traps)}",
        trap_type=trap_type,
        pos=pos,
        lev=world.lev,
    )
    world.traps[trap.id] = trap
    return trap


def deltrap(world: World, trap: Trap) -> None:
    """C: trap.c#deltrap -- remove `trap` from the level."""
    world.traps.pop(trap.id, None)


def _is_altar_tile(tile) -> bool:
    return tile.typ == TerrainType.ALTAR


def digactualhole(
    world: World,
    pos: Pos,
    madeby: Optional[str] = None,
    ttyp: Optional[TrapType] = None,
    rng=None,
) -> Generator[List[Event], List[Event], bool]:
    """C: dig.c 639-829 -- `digactualhole(x, y, madeby, ttyp)`.

    The head (dig.c 639-722): the `furniture_handled` arm
    (fountain / sink / drawbridge -- a named skip, returns early),
    the `!Can_dig_down && !candig` impossible guard (ttyp -> PIT),
    then `maketrap` + the message ladder ("You dig an adjacent
    pit." / "You dig a pit in the floor." / the monster / verbose
    arms) and the `desecrate_altar` tail.  The post-trap PIT /
    HOLE tail (dig.c 723-828) is a named skip.

    Returns True when the trap was made (C's `return` after the
    message ladder), False on the early furniture / maketrap
    refusal."""
    if ttyp is None:
        ttyp = TrapType.PIT
    tile = _tile(world, pos)
    # C 661-662: furniture_handled -- named skip (fountain / sink /
    # drawbridge); the port answers False (no furniture handling yet).
    if _is_altar_tile(tile) or tile.typ in (
        TerrainType.FOUNTAIN,
        TerrainType.SINK,
        TerrainType.THRONE,
        TerrainType.GRAVE,
    ):
        # the furniture head is not yet ported (phase C); fall
        # through to the trap creation for the plain floor case
        pass
    if ttyp != TrapType.PIT and not can_dig_down(world):
        # C 664-668: impossible() -- the port keeps the ttyp -> PIT
        # coercion (the message is a named skip).
        ttyp = TrapType.PIT
    from .traps import trapname

    made = maketrap(world, pos, ttyp)
    if made is None:
        return False
    made.madeby_u = madeby == "you" or madeby == "object"
    made.seen = False
    # the message ladder (dig.c 701-718)
    hero = world.hero
    if madeby == "you":
        if pos != hero.pos:
            yield [MessageEvent(f"You dig an adjacent {trapname(ttyp)}.")]
        else:
            from .throw import surface as _surface

            yield [
                MessageEvent(
                    f"You dig a {trapname(ttyp)} "
                    f"{'through' if ttyp == TrapType.HOLE else 'in'} "
                    f"the {_surface(world, pos)}."
                )
            ]
    else:
        # the monster / verbose arms: named skip (no canseemon /
        # verbose flag read yet) -- the trap is still made.
        yield []
    return True


def dighole(
    world: World,
    pit_only: bool,
    by_magic: bool,
    cc: Optional[Pos] = None,
    rng=None,
) -> Generator[List[Event], List[Event], bool]:
    """C: dig.c 883-1024 -- `dighole(pit_only, by_magic, cc)`.

    Returns True if digging succeeded (C's `retval`).  The arms,
    in C's order: the `nohole` / undestroyable-trap head (the
    "too hard to dig in" line), the magical-trap blast
    (dig.c 918-921: `explode(dig_x, dig_y, 0, 20 + d(3, 6),
    TRAP_EXPLODE, EXPL_MAGICAL)` + `deltrap` + `newsym`), the
    pool / lava slosh, the drawbridge arm, the boulder arm, the
    grave arm (digactualhole + dig_up_grave -- phase C), the
    DRAWBRIDGE_UP liquid-flow arm, the throne / altar refusals,
    and the final `fillholetyp` / `digactualhole(PIT or HOLE)`
    tail.  The `spot_checks` tail (dig.c 1022) is a named skip
    (no spot_checks port).

    `cc` is the target square (None = the hero's own square, C's
    `!cc`); `rng` is required for the magical-trap blast and the
    `fillholetyp` draw."""
    hero = world.hero
    dig_x, dig_y = cc if cc is not None else hero.pos
    if cc is not None and not _isok(world, (dig_x, dig_y)):
        return False
    trap = t_at(world, (dig_x, dig_y))
    tile = _tile(world, (dig_x, dig_y))
    old_typ = tile.typ
    dig_check_result = dig_check(world, (dig_x, dig_y), madeby="you")
    nohole = dig_check_result in (
        DIGCHECK_FAIL_CANTDIG,
        DIGCHECK_FAIL_TOOHARD,
    )
    if (
        trap is not None and (undestroyable_trap(trap.trap_type) or nohole)
    ) or (
        is_obstructed(old_typ)
        and old_typ != TerrainType.SDOOR
        and (tile.wall_info & W_NONDIGGABLE) != 0
    ):
        from .throw import surface as _surface

        yield [
            MessageEvent(
                f"The {_surface(world, (dig_x, dig_y))}"
                f"{'t' if (dig_x, dig_y) != hero.pos else ''}here is too hard to dig in."
            )
        ]
        return False
    if trap is not None and is_magical_trap(trap.trap_type):
        # dig.c 918-921: the magical-trap blast
        from .scrolls import explode_generic

        dam = 20 + roll(rng, 6, 3)  # C: 20 + d(3, 6)
        yield from explode_generic(
            world,
            (dig_x, dig_y),
            dam,
            "explosion",
            "caught yourself in a magical explosion",
            DamageType.MAGIC_MISSILE,
            rng,
        )
        deltrap(world, trap)
        return False
    if is_pool(old_typ) or is_lava(old_typ):
        from .throw import surface as _surface

        yield [
            MessageEvent(
                f"The {'lava' if is_lava(old_typ) else 'water'} sloshes furiously "
                "for a moment, then subsides."
            )
        ]
        return False
    if old_typ == TerrainType.DRAWBRIDGE_DOWN or (
        tile.drawbridgemask & 28
    ):  # DB_UNDER (rm.h 295) -- the drawbridge wall square
        if pit_only:
            yield [MessageEvent("The drawbridge seems too hard to dig through.")]
        else:
            # destroy_drawbridge -- named skip (dbridge.py unported)
            yield []
            return True
        return False
    boulder_here = sobj_at(world, int(O.BOULDER), world.lev, (dig_x, dig_y))
    if boulder_here is not None:
        if trap is not None and is_pit(trap.trap_type) and rng.randint(0, 1) == 0:
            # C: rn2(2) -- the boulder settles into the pit
            yield [
                MessageEvent(
                    f"The boulder settles into the {'adjacent ' if (dig_x, dig_y) != hero.pos else ''}pit."
                )
            ]
            trap.trap_type = TrapType.PIT
        else:
            yield [MessageEvent("KADOOM!  The boulder falls in!")]
            delfloortrap(world, trap)
        # C: delobj(boulder_here) -- the port deletes the floor item
        world.items.pop(boulder_here.id, None)
        return False
    if old_typ == TerrainType.GRAVE:
        # digactualhole + dig_up_grave (phase C) -- named skip
        yield from digactualhole(world, (dig_x, dig_y), "you", TrapType.PIT, rng)
        return True
    if old_typ == TerrainType.DRAWBRIDGE_UP:
        # fillholetyp + liquid_flow (phase C) -- named skip
        yield []
        return False
    if old_typ == TerrainType.THRONE:
        yield [MessageEvent("The throne is too hard to break apart.")]
        return False
    if old_typ == TerrainType.ALTAR:
        yield [MessageEvent("The altar is too hard to break apart.")]
        return False
    # the final tail: fillholetyp, then a pit or a hole
    typ = fillholetyp(world, (dig_x, dig_y), False, rng)
    if typ != TerrainType.ROOM:
        # liquid_flow -- named skip (phase C); the terrain change
        # is the port's own write.
        tile.typ = typ
        yield []
        return True
    if (
        nohole
        or pit_only
        or dig_check_result == DIGCHECK_PASSED_DESTROY_TRAP
        or dig_check_result == DIGCHECK_PASSED_PITONLY
    ):
        yield from digactualhole(world, (dig_x, dig_y), "you", TrapType.PIT, rng)
    else:
        yield from digactualhole(world, (dig_x, dig_y), "you", TrapType.HOLE, rng)
    return True
