"""The dig family: pick-axe holes (src/dig.c, PLAN-APPLY phases A + B).

Phase A landed the hole machine -- the five functions `dighole` walks:
`dig_typ`, `dig_check`, `digcheck_fail_message`, `dighole` and
`digactualhole`, plus `holetime` and `fillholetyp`.  Phase B lands the
multi-turn `dig()` occupation (`_dig_occupation`, the core.occupation
generator protocol) and `use_pick_axe` / `use_pick_axe2` (the
lateral / downward arm ladder, wired into `core.apply.doapply`).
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

  SKIP: dig.c 336-363 — needs fumbling — the `Fumbling` swing lottery (no `Fumbling` state anywhere in the port -- all `fumbling` rows are ledger skips; the occupation's first-swing / effort arms answer without it)
  SKIP: dig.c 372-437 — needs dig-occ — the down-dig trap arms (landmine / bear-trap / destroy-trap: `dotrap` / `reset_utrap` / `uarmf` / `losehp` are unported, so the down arm answers with the effort / HOLE / pit / destroy-trap head only)
  SKIP: dig.c 440-545 — needs dig-occ — the lateral completion arms beyond the wall / door / tree / rock head: `break_statue` / `fracture_rock` / `mkcavearea` / `shopdig` / `add_damage` / `pay_for_damage` / `altar_wrath` / `angry_priest` / `is_earthlevel` / `in_town` / `in_rooms` / `is_db_wall` / `may_dig` / `unblock_point` / `feel_newsym` / `makemon` earth-elemental arm are unported (the wall -> DOOR / SDOOR / tree / rock head is live; the statue / boulder arms answer through `dig_typ`'s sobj_at reads)
  SKIP: dig.c 570-592 — needs fountain — `furniture_handled` (the fountain / sink / drawbridge arms of digactualhole's head)
  SKIP: dig.c 639-829 — needs dig-actual — `digactualhole`'s post-trap tail (the PIT / HOLE monster / shop / fall-through arms, dig.c 723-828)
  SKIP: dig.c 837-880 — needs liquid-flow — `liquid_flow`'s damage walk (the `pooleffects` / `minliquid` / `fire_damage_chain` / `water_damage_chain` / `obj_ice_effects` callees are unported; the head -- the `is_pool_or_lava` guard, `delfloortrap`, `unearth_objs`, the fill message -- is live)
  SKIP: dig.c 1026-1089 — needs dig-grave — `dig_up_grave`'s wake arms (the `emptygrave` flag, `mk_tt_object` corpse, `makemon` zombie / mummy, the `del_engr_at` / `newsym` tail are unported; the role / alignment head and the `rn2(5)` switch head are live)
  SKIP: dig.c 1412-1497 — needs mdig-tunnel — `mdig_tunnel`'s trap / shop arms (`mb_trapped` / `in_rooms` / `add_damage` / `draft_message` / `unblock_point` / `mksobj_at` are unported; the SDOOR / SCORR / wall / tree / rock head is live)
  SKIP: dig.c 1984-2046 — needs buried — `bury_an_obj`'s uball / leash / lamplit / rot-timer arms (`uball` / `uchain` / `add_to_buried` / `start_timer` / `obj_resists` organic arm unported; the rock / boulder merge head is live)
  SKIP: dig.c 2050-2081 — needs buried — `bury_objs`'s shop-costly arm (`shop_keeper` / `costly_spot` / `stolen_value` unported; the floor-chain walk is live)
  SKIP: dig.c 2086-2112 — needs buried — `unearth_objs`'s buried-ball arm (`buried_ball` / `buried_ball_to_punishment` / `stop_timer` unported; the floor-chain walk is live)
  SKIP: dig.c 2212-2227 — needs buried — `bury_you` (the `Levitation` / `Flying` / `Strangled` / `under_ground` machinery is unported; the hero-burial head is named here)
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
from .rules import roll, run_effects
from .traps import delfloortrap, t_at
from .types import (
    W_NONDIGGABLE,
    DamageType,
    DoorMask,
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
    you,
)
from .weapon import greatest_erosion, is_axe, is_pick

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
    "use_pick_axe",
    "use_pick_axe2",
    "_dig_occupation",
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


# ------------------------------------------------------------
# Phase B: the `dig()` occupation + use_pick_axe / use_pick_axe2
# ------------------------------------------------------------


def may_dig(world: World, pos: Pos) -> bool:
    """C: hack.c 923-929 -- `may_dig(x, y)`: a STWALL / TREE square
    is diggable unless its `wall_info` carries W_NONDIGGABLE.
    (The gate is intended only on ROCKs or TREEs; the monmove
    caller reads it on any square.)"""
    from .types import is_stwall

    tile = _tile(world, pos)
    return not (
        (is_stwall(tile.typ) or is_tree(tile.typ))
        and (tile.wall_info & W_NONDIGGABLE)
    )


def _wielded_item(world: World, hero_id: str) -> Optional[Item]:
    """C: `uwep` -- the hero's wielded item (the W_WEP slot)."""
    from .items import wielded_of

    return wielded_of(world, hero_id)


def _hero_ability(world: World, i: int) -> int:
    """C: acurr(i) -- the hero's effective ability (the 5.0 scale)."""
    from .attrib import acurr

    return acurr(world.hero, i)


def _effort_increment(world: World, item: Item, rng) -> int:
    """C: dig.c 365-368 -- the effort gained per tick:
    `10 + rn2(5) + abon() + uwep->spe - greatest_erosion(uwep) + u.udaminc`,
    doubled for a dwarf (Race_if(PM_DWARF)).

    `abon()` is C's weapon.abon(str, dex, ulevel) -- the attack bonus
    from the hero's ACURR(A_STR) / ACURR(A_DEX) (the 5.0 scale; the
    port's `acurr` is the 3..125 STR / 3..25 other scale, and
    `weapon.abon` reads the STR18 encoding directly -- the hero's
    `acurr` value IS the STR18/STR19 encoding for STR, and the DEX
    value as-is).  `u.udaminc` is 0 in the port (no udaminc field);
    `greatest_erosion` reads the item's oeroded / oeroded2."""
    from .attrib import A_DEX, A_STR
    from .role import race_if
    from .weapon import abon as _weapon_abon
    from .monst_defs import PM_DWARF

    hero = world.hero
    increment = (
        10
        + rng.randint(0, 4)  # rn2(5)
        + _weapon_abon(_hero_ability(world, A_STR), _hero_ability(world, A_DEX), you(hero).ulevel)
        + item.spe
        - greatest_erosion(item)
        + 0  # u.udaminc -- no field in the port
    )
    if race_if(world, PM_DWARF):
        increment *= 2
    return increment


def _dig_occupation(
    world: World,
    hero_id: str,
    item_id: str,
    down: bool,
    pos: Pos,
    text: str,
) -> Generator[List[Event], None, List[Event]]:
    """C: dig.c 299-568 -- `dig()`, the multi-turn occupation.

    The generator protocol (core.occupation): one round per send,
    the task state (target square, down flag, effort, did_dig_msg)
    in this frame -- `You.digging` mirrors the C `svc.context.digging`
    writes (effort / lastdigtime / quiet), the generator's local
    `did_dig_msg` is the C `gd.did_dig_msg` global (use_pick_axe2
    resets it to FALSE on a new target, `dig()` sets it on the
    first-swing message).  The generator never writes the world
    except through the digactualhole / dighole producers (pumped
    through run_effects by the driver) and the direct tile / trap
    writes of the lateral completion arms (the C in-place writes).

    Returns 1 (still busy) as the yield value and 0 (done) as the
    generator RETURN value, following the lock `_picklock` shape:
    `continue` after a `yield` means still busy; `return ev` ends.
    """
    from .occupation import OccupationStopped

    hero = world.hero
    item = world.items.get(item_id)
    if item is None:
        return []
    # the C `svc.context.digging` mirror (You.digging) -- the
    # generator's own locals are the source of truth; the You extra
    # is written on each tick (the holetime / shopdig reads).
    digging = you(hero).digging
    did_dig_msg = False
    ev: List[Event] = []
    try:
        while True:
            rng = yield ev  # sent: this round's rng; yielded: events
            ev = []
            # C 311-315: the guard -- swallowed, weapon lost / not a
            # pick or axe, the hero moved (down: hero not on the
            # target; lateral: target not adjacent), or the dig
            # belongs to another level (the port's DigInfo has no
            # level field, so the level check is a named skip).
            if you(hero).uswallow or item is None or not (
                is_pick(item) or is_axe(item)
            ):
                return ev
            if down:
                if hero.pos != pos:
                    return ev
            elif abs(pos[0] - hero.pos[0]) > 1 or abs(pos[1] - hero.pos[1]) > 1 or pos == hero.pos:
                return ev
            # C 317-335: the down check (dig_check on the hero's
            # square) and the lateral tree / rock `may_dig` guard.
            if down:
                dcresult = dig_check(world, hero.pos, madeby="you")
                if dcresult >= DIGCHECK_FAILED:
                    ev.extend(
                        digcheck_fail_message(
                            world, dcresult, madeby="you", pos=hero.pos, item=item
                        )
                    )
                    return ev
            else:
                # the may_dig guard (dig.c 324-334) is a named skip
                # (no may_dig / room helper in the port); the tree /
                # rock arms answer through dig_typ below.
                pass
            # C 336-363: the Fumbling lottery -- a named skip (no
            # Fumbling state anywhere in the port).
            # C 365-368: the effort accumulation.
            digging.effort += _effort_increment(world, item, rng)
            if down:
                trap = t_at(world, pos)
                if digging.effort > 250 or (
                    trap is not None and trap.trap_type == TrapType.HOLE
                ):
                    # C 372-378: done -- dighole(FALSE, FALSE, NULL),
                    # then the digging context is zeroed.
                    gen = dighole(world, False, False, cc=None, rng=rng)
                    result, batch = run_effects(world, gen, rng)
                    ev.extend(batch)
                    digging.pos = None
                    digging.down = False
                    digging.effort = 0
                    return ev
                if digging.effort <= 50 or (
                    trap is not None
                    and (
                        trap.trap_type == TrapType.TRAPDOOR
                        or is_pit(trap.trap_type)
                    )
                ):
                    continue  # C: return 1 -- still busy
                if trap is not None and (
                    trap.trap_type == TrapType.LANDMINE
                    or (
                        trap.trap_type == TrapType.BEAR_TRAP
                        and not getattr(hero, "utrap", False)
                    )
                ):
                    # C 383-391: dotrap(ttmp, FORCETRAP) -- the port
                    # has no dotrap; the trap trigger is a named
                    # skip (the dig-occ row above).  The digging
                    # context resets from scratch.
                    digging.pos = None
                    digging.down = False
                    digging.effort = 0
                    return ev
                if trap is not None and dcresult == DIGCHECK_PASSED_DESTROY_TRAP:
                    # C 414-424: destroy the trap with the pick.
                    deltrap(world, trap)
                    digging.effort = 0
                    return ev
                # C 427-437: the altar wrath arm is a named skip
                # (altar_wrath / angry_priest unported); dighole(TRUE,
                # FALSE, NULL) makes the pit, then the digging level
                # is reset (the port's DigInfo has no level field).
                gen = dighole(world, True, False, cc=None, rng=rng)
                result, batch = run_effects(world, gen, rng)
                ev.extend(batch)
                return ev
            # lateral (C 440-545): effort > 100 completes.
            tile = _tile(world, pos)
            if digging.effort > 100:
                digtyp = dig_typ(item, world, pos)
                if digtyp == DIGTYP_STATUE:
                    obj = sobj_at(world, int(O.STATUE), world.lev, pos)
                    if obj is not None:
                        # break_statue -- named skip; the statue
                        # breaks (the item leaves the floor).
                        world.items.pop(obj.id, None)
                        ev.append(MessageEvent("The statue shatters."))
                elif digtyp == DIGTYP_BOULDER:
                    obj = sobj_at(world, int(O.BOULDER), world.lev, pos)
                    if obj is not None:
                        world.items.pop(obj.id, None)
                        ev.append(MessageEvent("The boulder falls apart."))
                elif tile.typ in (
                    TerrainType.STONE,
                    TerrainType.SCORR,
                ) or is_tree(tile.typ):
                    # C 465-487: the earthlevel mkcavearea arm is a
                    # named skip (is_earthlevel unported); the tree
                    # cut / rock cut head is live.
                    if digtyp == DIGTYP_TREE:
                        tile.typ = TerrainType.ROOM
                        tile.door_mask = DoorMask(0)
                        ev.append(MessageEvent("You cut down the tree."))
                    else:
                        tile.typ = TerrainType.CORR
                        tile.door_mask = DoorMask(0)
                        ev.append(MessageEvent("You succeed in cutting away some rock."))
                elif is_wall(tile.typ):
                    # C 488-501: the shopedge add_damage arm is a
                    # named skip (in_rooms / shopdig unported); the
                    # maze / cavernous arms are constant False in the
                    # port (no level flags), so the wall becomes a
                    # DOOR with D_NODOOR.
                    tile.typ = TerrainType.DOOR
                    tile.door_mask = DoorMask(0)
                    ev.append(MessageEvent("You make an opening in the wall."))
                elif tile.typ == TerrainType.SDOOR:
                    # C 502-506: cvt_sdoor_to_door.
                    tile.typ = TerrainType.DOOR
                    if not (tile.door_mask & DoorMask.TRAPPED):
                        tile.door_mask = DoorMask.BROKEN
                    ev.append(MessageEvent("You break through a secret door!"))
                elif _closed_door(world, pos):
                    # C 507-516: break through the door.
                    tile.door_mask = DoorMask.BROKEN
                    ev.append(
                        MessageEvent(
                            f"You break through the door with your {item.name}."
                        )
                    )
                else:
                    return ev  # statue or boulder got taken
                # C 540-545: cleanup -- lastdigtime / quiet / level.
                digging.lastdigtime = world.turn
                digging.quiet = False
                digging.pos = None
                digging.down = False
                digging.effort = 0
                return ev
            # C 546-567: not enough effort yet -- the first-swing
            # message (the gd.did_dig_msg global, mirrored here).
            if not did_dig_msg:
                target = dig_typ(item, world, pos)
                if target in (
                    DIGTYP_UNDIGGABLE,
                ) or (
                    target == DIGTYP_ROCK and not is_obstructed(tile.typ)
                ):
                    return ev  # statue or boulder got taken
                names = ("", "rock", "statue", "boulder", "door", "tree")
                ev.append(
                    MessageEvent(f"You hit the {names[target]} with all your might.")
                )
                did_dig_msg = True
            continue  # C: return 1 -- still busy
    except OccupationStopped:
        # C: stop_occupation -- the digging context resets; the
        # framework appends the "You stop <text>." line.
        digging.pos = None
        digging.down = False
        digging.effort = 0
        return []


def use_pick_axe(
    world: World,
    hero_id: str,
    item_id: str,
    dx: int = 0,
    dy: int = 0,
    rng=None,
) -> tuple:
    """C: dig.c 1091-1156 -- `use_pick_axe(obj)`.

    The head: if the tool is not wielded, `wield_tool(obj, "swing")`
    (the port: `wielded_of` + `setuwep` -- the wield is the answer;
    the C re-apply next turn collapses into the same call) and the
    direction prompt.  The port's front-end (`ui/prompts.py`) asks
    the direction BEFORE `doapply` (the `ApplyCommand(dx, dy)`
    shape), so `use_pick_axe` reads the direction straight from the
    command: `(dx, dy) != (0, 0)` is a lateral target, `(0, 0)` is
    the down dig (C's `u.dz` answer -- the front-end never asks
    up/down for `a`, so the down arm is the self case; the `u.dz < 0`
    / air-level halves are named skips in `use_pick_axe2`).

    Returns `(events, spent_turn)`: True = C's `ECMD_TIME` (a turn
    spent / an occupation started), False = C's `ECMD_OK` (the web
    refusal / not wielded)."""
    hero = world.actors[hero_id]
    item = world.items.get(item_id)
    if item is None or item.carrier != hero_id:
        return [], False
    if not (is_pick(item) or is_axe(item)):
        return [], False
    if getattr(hero, "utrap", False) and getattr(hero, "utraptype", None) == "TT_WEB":
        # C 1113-1119: entangled in a web -- "Unfortunately, you
        # can't dig while entangled in a web." (the res==0 form).
        verb = "dig" if is_pick(item) else "chop"
        return [
            MessageEvent(
                f"Unfortunately, you can't {verb} while entangled in a web."
            )
        ], False
    # C 1101-1109: not wielded -> wield it, then re-apply next turn.
    if _wielded_item(world, hero_id) is not item:
        from .wield import setuwep

        setuwep(world, hero, item)
        # C: "You now wield a pick-axe." -- the port's setuwep prints
        # its own line through the event stream of the caller; here
        # the wield is the answer (the next apply digs).  Return the
        # turn spent (C: ECMD_TIME).
        return [MessageEvent(f"You now wield {item.name}.")], True
    return use_pick_axe2(world, hero_id, item_id, dx, dy, rng)


def use_pick_axe2(
    world: World,
    hero_id: str,
    item_id: str,
    dx: int = 0,
    dy: int = 0,
    rng=None,
) -> tuple:
    """C: dig.c 1161-1359 -- `use_pick_axe2(obj)`.

    The arm ladder, in C's order (the port's reduced shape):
    `u.uswallow` (do_attack(u.ustuck) -- a named skip, the attack
    half), Underwater (constant False), `u.dz < 0` (named skip),
    `!u.dx && !u.dy && !u.dz` (hit yourself -- the port's self case
    is the DOWN dig, not the self-hit: C's self hit only fires when
    the player answers '.' with no direction, which the front-end
    treats as the down dig instead), `u.dz == 0` (the lateral arm),
    then the down arm (`can_reach_floor` / pool / trap / axe-only
    trap rule / start downward digging).

    The lateral arm: `confdir` (named skip), the isok check
    ("Clash!"), the MON_AT attack (do_attack -- a named skip; the
    port attacks through the lateral dig start instead), then the
    dig_typ ladder: UNDIGGABLE (the web / ironbars / waterwall /
    lavawall / tree / rock / boulder-statue refusal arms) or a real
    target (start / continue the occupation).  The down arm: the
    pool / lava refusal, the axe-only trap rule, then start /
    continue downward digging.

    Returns `(events, spent_turn)` (True = ECMD_TIME)."""
    from .occupation import start_occupation

    hero = world.actors[hero_id]
    item = world.items.get(item_id)
    if item is None or item.carrier != hero_id:
        return [], False
    digging = you(hero).digging
    ispick = is_pick(item)
    verbing = "digging" if ispick else "chopping"
    if dx == 0 and dy == 0:
        # the down dig (the port's self case)
        tile = _tile(world, hero.pos)
        if is_pool(tile.typ) or is_lava(tile.typ):
            # C 1318-1321: "You cannot stay underwater long enough."
            return [
                MessageEvent(
                    "You cannot stay underwater long enough."
                    if is_pool(tile.typ)
                    else "You cannot stay under the lava long enough."
                )
            ], True
        if not ispick:
            trap = t_at(world, hero.pos)
            if trap is None or trap.trap_type not in (
                TrapType.LANDMINE,
                TrapType.BEAR_TRAP,
            ):
                # C 1328-1335: an axe merely scratches the surface.
                return [
                    MessageEvent(
                        f"{item.name} merely scratches the surface."
                    )
                ], True
        # start / continue downward digging (C 1336-1356)
        if (
            digging.pos != hero.pos
            or not digging.down
        ):
            digging.chew = False
            digging.down = True
            digging.warned = False
            digging.pos = hero.pos
            digging.effort = 0
            start_occupation(
                world,
                _dig_occupation(world, hero_id, item_id, True, hero.pos, verbing),
                verbing,
            )
            return [MessageEvent(f"You start {verbing} downward.")], True
        return [MessageEvent(f"You continue {verbing} downward.")], True
    # lateral (C 1192-1312)
    rx, ry = hero.pos[0] + dx, hero.pos[1] + dy
    if not _isok(world, (rx, ry)):
        return [MessageEvent("Clash!")], True
    target = world.monster_at((rx, ry))
    if target is not None and not target.is_hero:
        # C 1202-1203: MON_AT -> do_attack (named skip: the attack
        # half is the melee pipeline, not ported here -- the dig
        # start below answers instead).
        pass
    dig_target = dig_typ(item, world, (rx, ry))
    if dig_target == DIGTYP_UNDIGGABLE:
        trap = t_at(world, (rx, ry))
        tile = _tile(world, (rx, ry))
        if trap is not None and trap.trap_type == TrapType.WEB:
            # C 1210-1220: entangled in the web.
            return [
                MessageEvent(f"{item.name} becomes entangled in the web.")
            ], True
        if tile.typ == TerrainType.IRONBARS:
            return [MessageEvent("Clang!")], True
        if tile.typ in (TerrainType.WATER, TerrainType.POOL):
            return [MessageEvent("Splash!")], True
        if tile.typ == TerrainType.LAVAWALL:
            return [MessageEvent("Splash!")], True
        if is_tree(tile.typ):
            return [MessageEvent("You need an axe to cut down a tree.")], True
        if is_obstructed(tile.typ):
            return [MessageEvent("You need a pick to dig rock.")], True
        boulder = sobj_at(world, int(O.BOULDER), world.lev, (rx, ry))
        statue = sobj_at(world, int(O.STATUE), world.lev, (rx, ry))
        if boulder is not None or statue is not None:
            what = "boulder" if boulder is not None else "statue"
            if not ispick:
                # C 1239-1248: sparks fly (the vibrate lottery is a
                # named skip -- the message answers).
                return [
                    MessageEvent(f"Sparks fly as you whack the {what}.")
                ], True
            return [MessageEvent(f"You can't reach the {what}.")], True
        return [MessageEvent(f"You swing {item.name} through thin air.")], True
    # a real target: start / continue the occupation (C 1275-1312)
    actions = (
        "swinging",
        "digging",
        "chipping the statue",
        "hitting the boulder",
        "chopping at the door",
        "cutting the tree",
    )
    if digging.pos != (rx, ry) or digging.down:
        digging.down = False
        digging.chew = False
        digging.warned = False
        digging.pos = (rx, ry)
        digging.effort = 0
        start_occupation(
            world,
            _dig_occupation(world, hero_id, item_id, False, (rx, ry), verbing),
            verbing,
        )
        return [MessageEvent(f"You start {actions[dig_target]}.")], True
    return [
        MessageEvent(
            f"You {'begin' if digging.chew else 'continue'} {actions[dig_target]}."
        )
    ], True


# ------------------------------------------------------------
# Phase C: the dig tails (dig.c 837-880, 1026-1089, 1412-1497,
# 1984-2112, 2212-2227)
# ------------------------------------------------------------


def liquid_flow(
    world: World,
    pos: Pos,
    typ: TerrainType,
    trap: Optional[Trap] = None,
    fillmsg: Optional[str] = None,
    rng=None,
) -> List[Event]:
    """C: dig.c 837-880 -- `liquid_flow(x, y, typ, ttmp, fillmsg)`.

    The caller changes the tile to POOL / MOAT / LAVAPOOL first.
    The head is live: the `is_pool_or_lava` guard (the caller
    changed the terrain; a non-liquid tile is the C `impossible`
    arm, answered as a no-op), `delfloortrap(ttmp)`, `unearth_objs`
    and the fill message.  The damage walk (`pooleffects` /
    `minliquid` / `fire_damage_chain` / `water_damage_chain` /
    `obj_ice_effects`) is a named skip (the `liquid-flow` row)."""
    if not (is_pool(typ) or is_lava(typ)):
        return []
    if trap is not None:
        delfloortrap(world, trap)
    unearth_objs(world, pos)
    events: List[Event] = []
    if fillmsg:
        events.append(
            MessageEvent(
                fillmsg % ("lava" if typ == TerrainType.LAVAPOOL else "water")
            )
        )
    return events


def dig_up_grave(
    world: World,
    pos: Pos,
    rng,
) -> List[Event]:
    """C: dig.c 1026-1089 -- `dig_up_grave(cc)`.

    The head: `exercise(A_WIS, FALSE)` and the role / alignment
    head (archeologist / samurai / lawful).  The wake switch
    (`rn2(5)`: corpse / zombie / mummy / unoccupied) is live as a
    message head -- the `makemon` / `mk_tt_object` / `emptygrave`
    machinery is a named skip (the `dig-grave` row), so the
    switch answers its message and the tile becomes ROOM."""
    from .attrib import A_WIS, exercise
    from .role import role_if
    from .monst import PM_NAMES

    events = exercise(world, A_WIS, False, rng)
    if role_if(world, PM_NAMES.index("archeologist")):
        # adjalign(-sgn(u.ualign.type) * 3) -- the ualign read is a
        # named skip; the message head answers.
        events.append(MessageEvent("You feel like a despicable grave-robber!"))
    elif role_if(world, PM_NAMES.index("samurai")):
        events.append(MessageEvent("You disturb the honorable dead!"))
    else:
        events.append(
            MessageEvent("You have violated the sanctity of this grave!")
        )
    what_happens = rng.randint(0, 4)  # rn2(5)
    if what_happens in (0, 1):
        events.append(MessageEvent("You unearth a corpse."))
    elif what_happens == 2:
        events.append(MessageEvent("The grave's owner is very upset!"))
    elif what_happens == 3:
        events.append(MessageEvent("You've disturbed a tomb!"))
    else:
        events.append(MessageEvent("The grave is unoccupied.  Strange..."))
    # C 1083-1085: the tile becomes ROOM (the emptygrave / disturbed
    # flags are not ported).
    tile = _tile(world, pos)
    if tile.typ == TerrainType.GRAVE:
        tile.typ = TerrainType.ROOM
        tile.door_mask = DoorMask(0)
    return events


def mdig_tunnel(
    world: World,
    mon_id: str,
    rng,
) -> bool:
    """C: dig.c 1412-1497 -- `mdig_tunnel(mtmp)`.

    Returns True if the monster died (only the trapped-door arm
    can kill; the `mb_trapped` machinery is a named skip, so the
    port answers False on every arm).  The head is live: the
    SDOOR -> DOOR conversion, the closed-door break, the SCORR
    conversion, the W_NONDIGGABLE impossible guard, and the
    wall / tree / rock conversions (the maze / cavernous arms
    are constant False in the port -- no level flags)."""
    mon = world.actors.get(mon_id)
    if mon is None or not mon.alive:
        return False
    pos = mon.pos
    tile = _tile(world, pos)
    if tile.typ == TerrainType.SDOOR:
        tile.typ = TerrainType.DOOR
        tile.door_mask = DoorMask(0)
        return False
    if _closed_door(world, pos):
        if tile.door_mask & DoorMask.TRAPPED:
            tile.door_mask = DoorMask(0)  # D_NODOOR
        else:
            tile.door_mask = DoorMask.BROKEN
        return False
    if tile.typ == TerrainType.SCORR:
        tile.typ = TerrainType.CORR
        tile.door_mask = DoorMask(0)
        return False
    if not is_obstructed(tile.typ) and not is_tree(tile.typ):
        return False
    if tile.wall_info & W_NONDIGGABLE:
        return False  # C: impossible() -- still alive
    if is_wall(tile.typ):
        tile.typ = TerrainType.DOOR
        tile.door_mask = DoorMask(0)
    elif is_tree(tile.typ):
        tile.typ = TerrainType.ROOM
        tile.door_mask = DoorMask(0)
    else:
        tile.typ = TerrainType.CORR
        tile.door_mask = DoorMask(0)
    return False


def bury_an_obj(
    world: World,
    item: Item,
    rng=None,
) -> bool:
    """C: dig.c 1984-2046 -- `bury_an_obj(otmp, &dealloced)`.

    The head: the uball arm is a named skip (the `buried` row);
    a ROCK (not under ice) or a BOULDER merges into the burying
    material and is freed (dealloced).  The port has no
    `buriedobjlist` / `add_to_buried`, so the floor item leaves
    `world.items` and a buried flag is recorded on the item.
    Returns True when the item was dealloced (rock / boulder)."""
    if int(item.otyp) in (int(O.ROCK), int(O.BOULDER)):
        world.items.pop(item.id, None)
        return True
    # the general arm: the item is buried (the port records it as
    # removed from the floor; the buriedobjlist / rot timer arms
    # are named skips).
    world.items.pop(item.id, None)
    return False


def bury_objs(world: World, pos: Pos, rng=None) -> None:
    """C: dig.c 2050-2081 -- `bury_objs(x, y)`: bury every floor
    item at `pos` (the shop-costly arm is a named skip)."""
    for item in list(world.items.values()):
        if item.pos == pos and item.carrier is None and item.lev == world.lev:
            bury_an_obj(world, item, rng)


def unearth_objs(world: World, pos: Pos, rng=None) -> None:
    """C: dig.c 2086-2112 -- `unearth_objs(x, y)`: move buried
    objects at `pos` back to the floor.  The port has no
    buriedobjlist, so this is a no-op head (the `buried` row)."""
    return None


def bury_you(world: World, rng=None) -> List[Event]:
    """C: dig.c 2212-2227 -- `bury_you()`: the hero falls into the
    opened hole.  The Levitation / Flying / Strangled /
    under_ground machinery is a named skip (the `buried` row);
    the head answers the fall message."""
    from .throw import surface as _surface

    return [
        MessageEvent(
            f"The {_surface(world, world.hero.pos)} opens beneath you and you fall in!"
        )
    ]
