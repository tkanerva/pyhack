"""Tests for the swamp (core.mkroom.mkswamp) -- PLAN-SPECIAL-ROOMS.md
phase 3.

Ground truth: src/mkroom.c `mkswamp()` (529-574), with `nexttodoor()`
(632-647) and the `has_upstairs`/`has_dnstairs` pair it consults
(649-673); the end-of-level counterpart is `fill_special_room`
(src/sp_lev.c 2731-2805).

What must hold, in C's own order:

* the room sweep is FIVE ATTEMPTS, not five rooms.  `for (i = 0; i < 5;
  i++)` draws `&svr.rooms[rn2(svn.nroom)]` (538) -- a RANDOM room each
  time, so a room may come up twice (the second time it fails the
  `rtype != OROOM` test, being a SWAMP already) and fewer than five
  rooms may end up wet.  A drawn room is skipped on `hx < 0 ||
  rtype != OROOM || has_upstairs() || has_dnstairs()` (539-541).
* a swamped room is `rtype = SWAMP` (546) and is stocked INLINE: the
  eels and the fungus below are mkswamp's own `makemon` calls, and C's
  `fill_special_room` has no SWAMP arm that could stock one later -- its
  only SWAMP case is `flags.has_swamp = TRUE` in the trailing flag
  switch (sp_lev.c 2801-2803), which mkswamp does itself (572).  mkswamp
  never writes `needfill` either, so the room keeps the FILL_NONE
  default and `fill_special_room` returns at the `rtype == OROOM ||
  needfill == FILL_NONE` gate (2746-2748) before that switch is reached.
* the square filter is four `!`s BEFORE the checkerboard: a square must
  be `IS_ROOM()` and carry the room's own `roomno` (549-551) and then be
  free of objects, monsters, TRAPS and doors -- `!OBJ_AT && !MON_AT &&
  !t_at && !nexttodoor` (552-553).  `nexttodoor` is the 3x3 box
  INCLUDING the square itself and counts a secret door (632-647), so the
  guard is stronger than "never on a doorway".
* only then does the parity decide the square's fate: `(sx + sy) % 2`
  true (an ODD sum) makes it a POOL, after `del_engr_at` (the engraving
  is destroyed, 554-556); an EVEN sum reaches the 1-in-4 fungus roll
  (567) instead.
* `eelct` is LEVEL-wide, not per room: `if (!eelct || !rn2(4))` (557)
  gives the whole level exactly one guaranteed eel, on the first
  qualifying pool square, and a 1-in-4 roll for each one after it.  The
  species is `rn2(5) ? PM_GIANT_EEL : rn2(2) ? PM_PIRANHA :
  PM_ELECTRIC_EEL` (559-563), i.e. 4/5 giant eel, 1/10 piranha, 1/10
  electric eel -- and never the kraken / shark / jellyfish a
  `mkclass(S_EEL, 0)` would have allowed (the C comment says exactly
  that: "mkclass() won't do, as we might get kraken").
* the dry (even-sum) squares get `mkclass(S_FUNGUS, 0)` on `!rn2(4)`
  (567-569).  A NULL from mkclass -- every fungus genocided -- would be
  handed straight to `makemon(NULL, ...)`, which makes a RANDOM monster;
  the port has no genocide, so that arm cannot arise here.
* `svl.level.flags.has_swamp = 1` is set once per swamped room, INSIDE
  the attempt loop and after that room's square scan (572), so it is set
  iff at least one room was accepted.

Port notes (not C claims): C's `mkswamp(void)` takes no arguments and
works on the global level, while the port is `mkswamp(world, map, [],
[], rng, attempts)` (two list arguments with no C counterpart, and the
attempt count spelled out).  C also keeps one monster list per level, so
the C call never passes a level; the `lev` argument of `_mons()` below
filters the port's flat `World.actors` list instead.
"""

from typing import Tuple

from core import mkroom
from core.mklev import add_door, add_room, blank_map, topologize
from core.monst import MONS, PM_ELECTRIC_EEL, PM_GIANT_EEL, PM_PIRANHA
from core.monst_defs import S_EEL, S_FUNGUS
from core.rnd import Rng
from core.types import (
    DoorMask,
    FILL_NONE,
    Map,
    Room,
    RoomType,
    TerrainType,
    Tile,
    World,
)
from conftest import assert_item_locations, make_hero

W, H = 40, 20
LX, LY, HX, HY = 5, 4, 14, 10  # a 10x7 floor: 70 squares, 35 odd / 35 even
DOOR = (LX, LY - 1)  # the top-wall door (5, 3)


def _rng(seed: int = 1) -> Rng:
    return Rng(b"swamp-test:%d" % seed)


def _room_map(door: bool = True, rtype: RoomType = RoomType.OROOM) -> Tuple[Map, Room]:
    """A single lit 10x7 room (floor 5..14 by 4..10) with one door on
    the top wall (the shape the other room tests use).  The door tile
    keeps the stamped roomno / edge / lit of the wall it replaces."""
    m = blank_map(W, H)
    room = add_room(m, LX, LY, HX, HY, True, rtype, False)
    topologize(m, room)
    if door:
        wall = m.tiles[LY - 1][LX]
        m.tiles[LY - 1][LX] = Tile(
            typ=TerrainType.DOOR,
            door_mask=DoorMask.CLOSED,
            roomno=wall.roomno,
            edge=wall.edge,
            lit=wall.lit,
        )
        add_door(m, LX, LY - 1, room)
    return m, room


def _world(m: Map, lev: int) -> World:
    w = World(map=m)
    w.lev = lev
    w.actors["player"] = make_hero(pos=(1, 1))
    return w


def _pools(m: Map):
    return [
        (x, y)
        for y in range(H)
        for x in range(W)
        if m.tile_at((x, y)).typ == TerrainType.POOL
    ]


def _mons(w: World, lev: int, mlet):
    return [
        a
        for a in w.actors.values()
        if not a.is_hero
        and a.lev == lev
        and a.pos is not None
        and a.mdata is not None
        and a.mdata.mlet == mlet
    ]


def _room_squares():
    return [(x, y) for y in range(LY, HY + 1) for x in range(LX, HX + 1)]


# ------------------------------------------------------------
# the terrain (pools on the checkerboard, never in a doorway)
# ------------------------------------------------------------


def test_pools_land_only_on_checkerboard_squares_not_in_doorways():
    """C (mkroom.c 547-572): a pool is written only on a square with an
    ODD (sx + sy) sum (the other half stays floor) and only when the
    square is not within `nexttodoor`'s 3x3 box; the room is set to
    SWAMP and flags.has_swamp is set.

    The two halves are checked independently on purpose: the exact pool
    COUNT catches a port that applies the parity but not the door guard
    (or the other way round), and the explicit tile scan of each pool's
    3x3 box does not trust the port's own `nexttodoor`."""
    m, room = _room_map()
    w = _world(m, 5)
    mkroom.mkswamp(w, m, [], [], _rng(), 5)
    assert room.rtype == RoomType.SWAMP
    assert m.flags.has_swamp
    pools = _pools(m)
    assert pools  # the room has odd-sum squares
    for x, y in pools:
        assert (x + y) % 2 == 1, (x, y)
        assert not mkroom.nexttodoor(m, x, y), (x, y)
        # C's nexttodoor is the 3x3 box INCLUDING the square itself
        # (mkroom.c 638-645), so no pool may sit within one square of a
        # door/secret door -- port-helper-independent restatement.
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H:
                    assert m.tile_at((nx, ny)).typ not in (
                        TerrainType.DOOR,
                        TerrainType.SDOOR,
                    ), (x, y, nx, ny)
    # 70 floor squares = 35 odd / 35 even; the only odd-sum square in the
    # door's 3x3 box is (5, 4) (5 + 4 = 9), so exactly 34 squares are
    # left to become pools.
    assert len(pools) == 34
    # the door tile is untouched: it is on the wall ring, outside the
    # lx..hx / ly..hy box the C loop scans, and it is not IS_ROOM anyway
    assert m.tile_at(DOOR).typ == TerrainType.DOOR
    assert_item_locations(w)


def test_pools_run_over_an_engraving():
    """C (mkroom.c 554-556): `del_engr_at(sx, sy)` runs BEFORE the pool
    write, so the flood destroys any engraving on the square (it does
    not move it, and it does not spare the square)."""
    from core import engrave

    m, room = _room_map()
    w = _world(m, 5)
    # (6, 5): 6 + 5 = 11 (odd) -- a checkerboard square, free, and not
    # in the 3x3 box of the door (5, 3), so it becomes a pool
    engrave.make_engr_at(m, LX + 1, LY + 1, "Elbereth")
    assert m.tile_at((LX + 1, LY + 1)).engr is not None
    mkroom.mkswamp(w, m, [], [], _rng(), 5)
    assert m.tile_at((LX + 1, LY + 1)).typ == TerrainType.POOL
    assert m.tile_at((LX + 1, LY + 1)).engr is None
    assert_item_locations(w)


# ------------------------------------------------------------
# the stocking (eels in the water, fungus on the dry squares)
# ------------------------------------------------------------


def test_eels_are_in_the_water():
    """C (mkroom.c 557-566): a pool square gets an eel when `!eelct`
    (the level's FIRST eel, guaranteed) or on a 1-in-4 roll; eelct is
    level-wide, so there is one guaranteed eel per swamp sweep, not one
    per room.  The species is giant eel / piranha / electric eel
    (4/5, 1/10, 1/10) -- exactly what `mkclass(S_EEL, 0)` would NOT
    give, since that class also holds the jellyfish, the shark and the
    kraken.  Every eel stands in the water."""
    m, room = _room_map()
    w = _world(m, 5)
    mkroom.mkswamp(w, m, [], [], _rng(), 5)
    eels = _mons(w, 5, S_EEL)
    assert eels  # the first pool square always gets one
    allowed = (MONS[PM_GIANT_EEL], MONS[PM_PIRANHA], MONS[PM_ELECTRIC_EEL])
    for eel in eels:
        assert m.tile_at(eel.pos).typ == TerrainType.POOL, eel.pos
        assert eel.mdata in allowed, eel.name  # never a kraken / shark
    assert_item_locations(w)


def test_fungus_are_on_the_dry_squares():
    """C (mkroom.c 567-569): the EVEN-sum branch of the checkerboard
    gets `makemon(mkclass(S_FUNGUS, 0), ...)` on a `!rn2(4)` roll
    ("swamps tend to be moldy").  It is the `else` of the pool branch,
    so the square keeps its ROOM terrain (this map is all plain floor --
    a fountain or a stair square is IS_ROOM too and would stay put) and
    is never in the water."""
    m, room = _room_map()
    w = _world(m, 5)
    mkroom.mkswamp(w, m, [], [], _rng(), 5)
    fungus = _mons(w, 5, S_FUNGUS)
    assert fungus  # 35 dry squares at 1 in 4, seed 1 has some
    for f in fungus:
        assert m.tile_at(f.pos).typ == TerrainType.ROOM, f.pos
        assert (f.pos[0] + f.pos[1]) % 2 == 0, f.pos
    assert_item_locations(w)


# ------------------------------------------------------------
# the two-phase model (the swamp is stocked inline, not by the dispatcher)
# ------------------------------------------------------------


def test_the_swamp_is_stocked_inline_not_by_the_dispatcher():
    """PLAN-SPECIAL-ROOMS.md: the swamp, like the temple, is stocked in
    its mk* handler (no needfill).

    Two independent C facts make that true, and both are pinned here:
    mkswamp never writes `needfill`, so the room keeps FILL_NONE and
    `fill_special_room` returns at its `needfill == FILL_NONE` gate
    (sp_lev.c 2746-2748); and the FILL_NORMAL switch behind that gate
    has no SWAMP case at all (2760-2777), so even a FILL_NORMAL swamp
    would gain no monsters, objects or gold -- its only SWAMP arm is the
    `flags.has_swamp = TRUE` flag in the trailing switch (2801-2803),
    which mkswamp has already set itself (mkroom.c 572)."""
    m, room = _room_map()
    w = _world(m, 5)
    mkroom.mkswamp(w, m, [], [], _rng(), 5)
    assert room.needfill == FILL_NONE
    before_pools = len(_pools(m))
    before_actors = len(w.actors)
    mkroom.fill_special_room(w, _rng(), m, [], room, 5)
    assert len(_pools(m)) == before_pools
    assert len(w.actors) == before_actors
    assert m.flags.has_swamp
    assert_item_locations(w)


def test_mkswamp_only_writes_pool_over_the_room_floor():
    """C (mkroom.c 547-571): the square loop writes exactly one terrain
    value -- POOL, on the odd-sum squares it accepted -- and nothing
    else.  So every square of the room's floor box is still ROOM or
    POOL afterwards (mkswamp never carves a wall, a corridor or a
    door), and the door tile on the wall ring is untouched: the loop
    runs lx..hx by ly..hy (the FLOOR box) and a door is not IS_ROOM
    (549) even where a room's bbox does reach it."""
    m, room = _room_map()
    w = _world(m, 5)
    mkroom.mkswamp(w, m, [], [], _rng(), 5)
    for sx, sy in _room_squares():
        typ = m.tile_at((sx, sy)).typ
        assert typ in (TerrainType.ROOM, TerrainType.POOL), (sx, sy, typ)
    assert m.tile_at(DOOR).typ == TerrainType.DOOR
    assert_item_locations(w)


def test_a_non_ordinary_room_is_skipped_and_sets_no_flag():
    """C (mkroom.c 538-541): the attempt loop `continue`s on a room whose
    `rtype != OROOM` (and on `hx < 0`, and on a room holding a staircase
    either way).  Since `flags.has_swamp = 1` sits inside the loop AFTER
    that guard (572), a sweep that accepts no room floods nothing and
    sets nothing; the refused room keeps its own type."""
    m, room = _room_map(rtype=RoomType.ZOO)
    w = _world(m, 5)
    mkroom.mkswamp(w, m, [], [], _rng(), 5)
    assert room.rtype == RoomType.ZOO
    assert not m.flags.has_swamp
    assert _pools(m) == []
    assert [a for a in w.actors.values() if not a.is_hero] == []
    assert_item_locations(w)
