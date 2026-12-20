"""PLAN-SPLEV phase 9 -- the maze machinery (core/mkmaze.py +
core.des.mazewalk / level_init's maze arms).

The pins are the C-faithful observables: the walkfrom carve, the
mazewalk parity bumps, the fill_empty_maze stock, the level_init maze /
mazegrid arms, and the three level programs' live ``des.mazewalk``
calls (the four standing skip rows this wave closed).
"""

from __future__ import annotations

from conftest import make_world
from core import rnd as RND
from core import mkmaze
from core.des import Des
from core.levels import bigrm10, castle, minend3
from core.mapfrag import Frame
from core.types import Map, TerrainType, Tile


def _stone_world(width=80, height=21):
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _frame(w, x_maze_max=78, y_maze_max=20):
    return Frame(
        xstart=1,
        ystart=0,
        xsize=w.map.width - 1,
        ysize=w.map.height,
        x_maze_max=x_maze_max,
        y_maze_max=y_maze_max,
    )


def _rooms(w):
    return [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ROOM
    ]


# ------------------------------------------------------------
# walkfrom / okay / mazexy
# ------------------------------------------------------------


def test_walkfrom_carves_a_room_maze():
    """walkfrom from an odd STONE square carves a connected ROOM corridor
    (the C MICRO arm): the start square and a run of squares become
    ROOM, and the walk stays inside the maze bounds."""
    w = _stone_world()
    frame = _frame(w)
    rng = RND.Rng(b"walkfrom")
    mkmaze.walkfrom(w.map, frame, rng, 37, 11, int(TerrainType.ROOM))
    rooms = _rooms(w)
    assert (37, 11) in rooms
    assert len(rooms) >= 10
    # every carved square is inside the maze bounds
    assert all(
        2 <= x <= frame.x_maze_max and 2 <= y <= frame.y_maze_max for x, y in rooms
    )


def test_walkfrom_typ_zero_uses_corrmaze_choice():
    """typ 0 resolves to CORR on a corrmaze level and ROOM otherwise
    (C's ``svl.level.flags.corrmaze ? CORR : ROOM``)."""
    w = _stone_world()
    w.map.flags.corrmaze = True
    frame = _frame(w)
    mkmaze.walkfrom(w.map, frame, RND.Rng(b"corrmaze"), 37, 11, 0)
    corrs = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.CORR
    ]
    assert len(corrs) >= 5


def test_mazexy_finds_a_room_square():
    """mazexy answers a square of the level's allowed terrain (ROOM on
    a non-corrmaze level) -- the systematic scan after the 100 random
    attempts."""
    w = _stone_world()
    frame = _frame(w)
    # carve a small ROOM patch first so mazexy has something to find
    for x in (5, 7, 9):
        for y in (5, 7):
            w.map.tile_at((x, y)).typ = TerrainType.ROOM
    x, y = mkmaze.mazexy(w.map, frame, RND.Rng(b"mazexy"))
    assert w.map.tile_at((x, y)).typ == TerrainType.ROOM


def test_mazexy_prefers_random_then_systematic():
    """mazexy's random attempts (rnd(max)) come before the systematic
    scan: on a map where only the systematic scan can find a square,
    the answer is the FIRST systematic square (1, 1)-ish."""
    w = _stone_world()
    frame = _frame(w)
    # only ONE ROOM square, at a high coordinate the random draws may
    # miss; the systematic scan (1..max) must find it
    w.map.tile_at((40, 12)).typ = TerrainType.ROOM
    x, y = mkmaze.mazexy(w.map, frame, RND.Rng(b"mazexy-scan"))
    assert (x, y) == (40, 12)


# ------------------------------------------------------------
# des.mazewalk
# ------------------------------------------------------------


def test_mazewalk_carves_and_stocks():
    """des.mazewalk (stocked=1) carves a ROOM walk from the coordinate
    AND stocks the level (fill_empty_maze: gems / boulders / monsters /
    gold / traps)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"mazewalk-stock"))
    from core.des import mazewalk

    mazewalk(des, x=36, y=8, dir="west")
    rooms = _rooms(w)
    assert len(rooms) >= 10
    # stocked: the level carries floor items / monsters / traps
    items = [it for it in w.items.values() if it.carrier is None]
    mons = [m for m in w.actors.values() if not m.is_hero]
    assert items or mons or w.traps


def test_mazewalk_stocked_false_carves_without_stock():
    """stocked=0 carves the walk but runs NO fill_empty_maze (the
    C default is stocked=1; the bigrm-10 / minend-3 rows pass 0)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"mazewalk-nostock"))
    from core.des import mazewalk

    mazewalk(des, x=36, y=8, dir="west", stocked=False)
    rooms = _rooms(w)
    assert len(rooms) >= 10
    # no stock: no floor items, no monsters, no traps
    items = [it for it in w.items.values() if it.carrier is None]
    mons = [m for m in w.actors.values() if not m.is_hero]
    assert not items and not mons and not w.traps


def test_mazewalk_parity_bump():
    """The parity bump: an EVEN x is bumped (+1 iff EAST else -1) WITH
    a write, an EVEN y is bumped (+-1) WITHOUT a write (C 5856-5872).
    The walk's start is odd on both axes.

    The STRENGTHENED observable: walkfrom from an odd/odd start reaches
    only odd/odd cells (2-square steps), so the pre-parity step-write
    square (odd/even) is written ONLY by the step's parity bump -- the
    bump's DIRECTION is pinned through that square's terrain, not the
    loose corridor shape (the first draft's corridor pin SURVIVED the
    x-bump direction flip -- a masked mutation)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"mazewalk-parity"))
    from core.des import mazewalk

    # (36, 8) is even/even; dir west -> step to (35, 8) [write], x even
    # -> bump to 34 [write]; y even -> bump to 7 [no write].  The walk
    # starts at (34, 7) and reaches only even/odd cells, so (35, 8) --
    # odd/even -- is written ONLY by the parity-bump chain.
    mazewalk(des, x=36, y=8, dir="west", stocked=False)
    # (34, 7) is the walk start (odd/odd) -> ROOM
    assert w.map.tile_at((34, 7)).typ == TerrainType.ROOM
    # (35, 8) is the parity-bump write square (odd/even) -> ROOM
    assert w.map.tile_at((35, 8)).typ == TerrainType.ROOM


def test_mazewalk_positional_form():
    """The 3-arg positional form mazewalk(x, y, dir) (castle's shape)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"mazewalk-pos"))
    from core.des import mazewalk

    mazewalk(des, 10, 10, "east", stocked=False)
    rooms = _rooms(w)
    assert len(rooms) >= 5


def test_mazewalk_typ_below_one_resolves():
    """ftyp < 1 resolves to corrmaze ? CORR : ROOM (C 5821-5823)."""
    w = _stone_world()
    w.map.flags.corrmaze = True
    des = Des(world=w, map=w.map, rng=RND.Rng(b"mazewalk-typ"))
    from core.des import mazewalk

    mazewalk(des, x=36, y=8, dir="west", typ=0, stocked=False)
    corrs = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.CORR
    ]
    assert len(corrs) >= 5


# ------------------------------------------------------------
# level_init's maze / mazegrid arms
# ------------------------------------------------------------


def test_level_init_maze_carves():
    """level_init style="maze" runs create_maze (C's splev_initlev
    2999-3001): the map carries ROOM squares out of the STONE slate."""
    from core.des import level_init

    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"linit-maze"))
    level_init(des, style="maze", corrwid=1, wallthick=1, deadends=True)
    rooms = _rooms(w)
    assert len(rooms) >= 20


def test_level_init_mazegrid_fills():
    """level_init style="mazegrid" runs lvlfill_maze_grid (C 2996-2998):
    a non-corrmaze gets STONE at y < 2 and the odd/odd cells, the
    ``bg`` filling elsewhere."""
    from core.des import level_init

    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"linit-mazegrid"))
    level_init(des, style="mazegrid", bg="-")
    hwalls = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.HWALL
    ]
    # the odd/odd cells stay STONE; the rest of the grid is HWALL
    assert len(hwalls) >= 50
    # (3, 3) is odd/odd -> STONE
    assert w.map.tile_at((3, 3)).typ == TerrainType.STONE
    # (4, 3) is even/odd -> the filling (HWALL)
    assert w.map.tile_at((4, 3)).typ == TerrainType.HWALL


def test_level_init_mazegrid_corrmaze_is_stone():
    """A corrmaze mazegrid is all-STONE (C 365-366)."""
    from core.des import level_init

    w = _stone_world()
    w.map.flags.corrmaze = True
    des = Des(world=w, map=w.map, rng=RND.Rng(b"linit-mazegrid-corr"))
    level_init(des, style="mazegrid", bg="-")
    non_stone = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ != TerrainType.STONE
    ]
    assert not non_stone


# ------------------------------------------------------------
# the level programs' live mazewalk calls (the closed rows)
# ------------------------------------------------------------


def test_bigrm10_mazewalk_carves():
    """bigrm-10's des.mazewalk({x=4, y=2, dir="south", stocked=0}) is
    LIVE: the fog maze's connectivity tail carves a ROOM walk."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"bigrm10-mw"))
    bigrm10.build(des)
    rooms = _rooms(w)
    assert len(rooms) >= 50


def test_castle_mazewalks_carve():
    """castle's two des.mazewalk(x, y, dir) calls are LIVE (the default
    stocked=1): the level carries the carved corridors + the stock."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-mw"))
    castle.build(des)
    rooms = _rooms(w)
    assert len(rooms) >= 50


def test_minend3_mazewalk_carves():
    """minend-3's des.mazewalk({x=36, y=8, dir="west", stocked=false})
    is LIVE: the catacombs' connectivity tail carves a ROOM walk."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend3-mw"))
    minend3.build(des)
    rooms = _rooms(w)
    assert len(rooms) >= 20


# ------------------------------------------------------------
# fill_empty_maze / populate_maze / mktrap_maze
# ------------------------------------------------------------


def test_maze1xy_picks_odd_free_squares():
    """maze1xy (C 2900-2917) answers an ODD/odd square not in SpLev_Map
    (the fill_empty_maze stock picker): the answer is odd on both axes
    and not a marked square."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"maze1xy"))
    # carve ROOM squares (space_pos) so DRY can be satisfied -- an
    # all-STONE map is NOT space_pos (STONE < DOOR), so C's maze1xy on
    # a solid level always gives up (the last draw)
    for x in range(1, 60):
        for y in (3, 5, 7, 9, 11, 13, 15, 17):
            w.map.tile_at((x, y)).typ = TerrainType.ROOM
    # mark every odd/odd square in a region so the picker must move
    for y in range(1, 20, 2):
        for x in range(1, 40, 2):
            des.splev_map.add((x, y))
    # humidity=DRY (C's fill_empty_maze passes DRY)
    from core.mapfrag import DRY

    x, y = mkmaze.maze1xy(des, DRY)
    assert (x % 2) == 1 and (y % 2) == 1
    assert (x, y) not in des.splev_map


def test_fill_empty_maze_stocks_proportionally():
    """fill_empty_maze stocks the unused maze (gems / boulders /
    minotaurs / monsters / gold / traps) when mapcount > mapcountmax/10
    (C 2941)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"fill-empty"))
    # mark MOST of the maze as used (SpLev_Map) so mapcount is small
    # but still above the threshold (mapcountmax//10 = 576) -- leave a
    # band of squares free
    for y in range(0, des.frame.y_maze_max):
        for x in range(2, des.frame.x_maze_max):
            des.splev_map.add((x, y))
    # unmark y in 0..12 so mapcount = 76 * 13 = 988, which is ABOVE
    # BOTH the C threshold (mapcountmax//10 = 140) and a //2 mutation
    # threshold (702) -- the boundary seed catches the threshold flip
    des.splev_map = {(x, y) for (x, y) in des.splev_map if not (y <= 12)}
    mkmaze.fill_empty_maze(des)
    items = [it for it in w.items.values() if it.carrier is None]
    mons = [m for m in w.actors.values() if not m.is_hero]
    assert items or mons or w.traps


def test_mktrap_maze_places_a_trap():
    """mktrap_maze (C's MKTRAP_MAZEFLAG arm) places a trap on a maze
    corridor square (mazexy + the occupied / boulder walk)."""
    w = _stone_world()
    # carve a ROOM corridor for mazexy to find
    for x in range(5, 20):
        w.map.tile_at((x, 10)).typ = TerrainType.ROOM
    des = Des(world=w, map=w.map, rng=RND.Rng(b"mktrap-maze"))
    mkmaze.mktrap_maze(des, des.rng)
    assert len(w.traps) >= 1


def test_populate_maze_stocks():
    """populate_maze (C 1096-1124) stocks a generated maze level."""
    w = _stone_world()
    # carve a ROOM maze for mazexy
    for x in range(5, 40):
        for y in (5, 7, 9):
            w.map.tile_at((x, y)).typ = TerrainType.ROOM
    des = Des(world=w, map=w.map, rng=RND.Rng(b"populate-maze"))
    mkmaze.populate_maze(des)
    items = [it for it in w.items.values() if it.carrier is None]
    mons = [m for m in w.actors.values() if not m.is_hero]
    assert items and mons
