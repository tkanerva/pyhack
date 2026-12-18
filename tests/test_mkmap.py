"""Tests for the cavern generator (core.mkmap).

The cellular automaton is deterministic, small, and its output has a
flat shape: a blob of floor in solid rock, optionally (joined) linked
into ONE walkable cavern by corridors dug between its separate blobs.
The tests pin the invariants a playable level needs, the tuning
constants, and the two helpers the room-based generator shares
(flood_fill_rm, litstate_rnd).

Ground truth: ``src/mkmap.c``.  Its dimensions are the compile-time
COLNO (80) / ROWNO (21) turned into ``WIDTH = COLNO - 2`` and
``HEIGHT = ROWNO - 1`` -- 78 x 20 -- and the automaton's working area is
x 1..WIDTH by y 0..HEIGHT-1 (``get_map``'s in-range box).  The port
cannot change COLNO, so it substitutes the map it is handed: on this
suite's 40x20 map that is ``WIDTH = m.width - 2 = 38`` and
``HEIGHT = m.height - 1 = 19``, which is why every range assertion below
is spelled with those two expressions instead of with numbers.
"""

from typing import Set, Tuple

import pytest

from core import mkmap as MM
from core.mkmap import flood_fill_rm, get_map, init_fill, init_map, litstate_rnd, mkmap
from core.rnd import Rng
from core.types import (
    NO_ROOM,
    ROOMOFFSET,
    SHARED,
    Map,
    Room,
    TerrainType,
    Tile,
    is_wall,
)

W, H = 40, 20


def _rng(seed: int = 1) -> Rng:
    return Rng(b"mkmap-test:%d" % seed)


def _blank(width: int = W, height: int = H) -> Map:
    return Map(
        [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    )


def _passable(m: Map, pos: Tuple[int, int]) -> bool:
    return m.tile_at(pos).typ in (
        TerrainType.ROOM,
        TerrainType.CORR,
        TerrainType.DOOR,
        TerrainType.STAIRS,
    )


_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


def _reachable(m: Map, start: Tuple[int, int]) -> Set[Tuple[int, int]]:
    """Flood over the squares the hero can walk to -- diagonals
    included, because that is how a hero moves and how the C flood fill
    groups a cavern (a diagonal-only link is a real passage)."""
    seen = {start}
    frontier = [start]
    while frontier:
        x, y = frontier.pop()
        for dx, dy in _DIRS:
            pos = (x + dx, y + dy)
            if pos in seen or not m.in_bounds(pos):
                continue
            if _passable(m, pos):
                seen.add(pos)
                frontier.append(pos)
    return seen


# ------------------------------------------------------------
# the small pieces
# ------------------------------------------------------------


def test_litstate_rnd_resolves_the_minus_one_draw():
    """C (mkmap.c 442-448): `litstate_rnd(litstate)` turns the special
    value -1 into `rnd(1 + abs(depth)) < 11 && rn2(77)` -- i.e. 1 chance
    in 77, and only on levels shallower than 11 -- and returns any other
    value unchanged.  The short-circuit matters: a `rnd` of 11 or more
    means the `rn2(77)` is never drawn."""
    assert litstate_rnd(_rng(), 1, 5) is True
    assert litstate_rnd(_rng(), 0, 5) is False

    class Counting:
        def __init__(self) -> None:
            self.runs = 0
            self.rands = 0

        def rnd(self, n: int) -> int:
            self.runs += 1
            return 1

        def rn2(self, n: int) -> int:
            self.rands += 1
            return 1

    counting = Counting()
    assert litstate_rnd(counting, -1, 3) is True
    assert counting.runs == 1 and counting.rands == 1

    class Deep(Counting):
        def rnd(self, n: int) -> int:
            self.runs += 1
            return 11  # 11 < 11 is false -> never reaches rn2

    deep = Deep()
    assert litstate_rnd(deep, -1, 10) is False
    assert deep.runs == 1 and deep.rands == 0


def test_init_map_resets_every_square():
    """C (mkmap.c 23-34): `init_map` rewrites exactly THREE rm fields of
    every square in columns 1..COLNO-1, rows 0..ROWNO-1 -- roomno =
    NO_ROOM, typ = bg_typ, lit = FALSE.  Column 0 is the off-limits map
    border and is not even visited, and nothing else in `struct rm`
    (edge, in particular) is touched: `edge` keeps whatever a previous
    room left there."""
    m = _blank()
    m.tiles[5][5] = Tile(typ=TerrainType.ROOM, roomno=7, lit=True, edge=True)
    m.tiles[5][0] = Tile(typ=TerrainType.ROOM, roomno=7, lit=True)
    init_map(m, TerrainType.STONE)
    for x in range(1, m.width):
        for y in range(m.height):
            tile = m.tiles[y][x]
            assert tile.typ == TerrainType.STONE
            assert tile.roomno == NO_ROOM and not tile.lit
    # the fields init_map does not own, and the column it skips
    assert m.tile_at((5, 5)).edge is True
    assert m.tile_at((0, 5)).typ == TerrainType.ROOM
    assert m.tile_at((0, 5)).roomno == 7


def test_init_fill_puts_about_forty_percent_floor_down():
    """C (mkmap.c 36-51): `limit = (WIDTH * HEIGHT * 2) / 5` and the
    loop only increments `count` when it actually converts a bg square,
    so the fill lands on the limit exactly (40%, not "about").  The
    draws are `rn1(WIDTH - 1, 2)` for x (2..WIDTH) and
    `rnd(HEIGHT - 1)` for y."""
    m = _blank()
    init_map(m, TerrainType.STONE)
    init_fill(m, _rng(3), TerrainType.STONE, TerrainType.ROOM)
    floor = sum(1 for row in m.tiles for t in row if t.typ == TerrainType.ROOM)
    width, height = m.width - 2, m.height - 1
    # init_fill always lands on exactly the limit
    assert floor == (width * height * 2) // 5


def test_get_map_reads_outside_the_level_as_background():
    """C (mkmap.c 54-60): `get_map` answers `bg_typ` for anything outside
    the automaton's box -- col <= 0, row < 0, col > WIDTH, row >= HEIGHT
    -- and the real tile inside it.  The bounds are inclusive at col 1 /
    row 0 and at col WIDTH / row HEIGHT - 1, so column 0 IS out of range
    while column 1 is in it."""
    m = Map([[Tile(typ=TerrainType.ROOM) for _ in range(W)] for _ in range(H)])
    bg = TerrainType.STONE
    # out of range -> the background type, not what is on the map
    assert get_map(m, 0, 5, bg) == bg
    assert get_map(m, 5, -1, bg) == bg
    assert get_map(m, m.width - 1, 5, bg) == bg
    assert get_map(m, 5, m.height - 1, bg) == bg
    # in range (the four edges of the box) -> the tile itself
    assert get_map(m, 1, 0, bg) == TerrainType.ROOM
    assert get_map(m, m.width - 2, 5, bg) == TerrainType.ROOM
    assert get_map(m, 5, m.height - 2, bg) == TerrainType.ROOM


def test_pass_one_kills_a_lone_square_and_fills_a_gap():
    """C (mkmap.c 67-96): 8-neighbour counting (out-of-box neighbours
    read as background), then `case 0,1,2` -> background, `case 5..8` ->
    foreground and `default` (3 or 4) leaves the square alone.  `mkmap`
    runs it N_P1_ITER = 1 time."""
    m = _blank()
    init_map(m, TerrainType.STONE)
    m.tiles[5][5].typ = TerrainType.ROOM  # a lone dot: dies
    for x in range(10, 15):  # a hole in the blob
        m.tiles[5][x].typ = TerrainType.ROOM
    for y in (4, 6):
        for x in range(10, 15):
            m.tiles[y][x].typ = TerrainType.ROOM
    m.tiles[5][12].typ = TerrainType.STONE  # the gap
    MM.pass_one(m, TerrainType.STONE, TerrainType.ROOM)
    assert m.tile_at((5, 5)).typ == TerrainType.STONE
    assert m.tile_at((12, 5)).typ == TerrainType.ROOM
    # (15,5) is background with exactly 3 foreground neighbours, which
    # is the `default` arm: neither born nor killed
    assert m.tile_at((15, 5)).typ == TerrainType.STONE


# ------------------------------------------------------------
# flood fill
# ------------------------------------------------------------


def test_flood_fill_marks_one_region_and_reports_its_extents():
    """C (mkmap.c 146-242): `flood_fill_rm` stamps one connected region
    of `fg_typ` with `rmno` (and `lit`) and reports its bounding box and
    size.  C keeps the box in the globals gm.min_rx/min_ry/max_rx/max_ry
    and every caller seeds them with the start square before the call
    (join_map mkmap.c 270-272, sp_lev.c 5686-5687); the port's return
    value is that same record.  Note `lit` is passed straight through --
    join_map passes FALSE, the irregular-room code passes the room's
    rlit."""
    m = _blank()
    for x in range(5, 9):
        for y in range(4, 7):
            m.tiles[y][x].typ = TerrainType.ROOM
    filled = flood_fill_rm(m, 5, 4, ROOMOFFSET, True, False)
    assert (filled.min_rx, filled.max_rx) == (5, 8)
    assert (filled.min_ry, filled.max_ry) == (4, 6)
    assert filled.count == 12
    for x in range(5, 9):
        for y in range(4, 7):
            tile = m.tiles[y][x]
            assert tile.roomno == ROOMOFFSET and tile.lit is True


def test_flood_fill_marks_the_walls_around_an_anyroom_fill():
    """With `anyroom` the wall/door ring joins the room as its `edge`
    (that is how an irregular room learns its own outline).  The ring
    is the 3x3 box around every filled square -- the leftmost one
    reaches one column further left -- and it is `roomno`-stamped but
    NOT counted in `n_loc_filled`."""
    m = _blank()
    for x in range(5, 9):
        for y in range(4, 7):
            m.tiles[y][x].typ = TerrainType.ROOM
    for x in range(4, 10):
        m.tiles[3][x].typ = TerrainType.HWALL
    filled = flood_fill_rm(m, 6, 5, ROOMOFFSET, False, True)
    assert filled.count == 12  # walls are not floor squares
    assert m.tile_at((5, 3)).edge is True
    assert m.tile_at((5, 3)).roomno == ROOMOFFSET
    # the ring is lit only when the fill is
    assert m.tile_at((5, 3)).lit is False


def test_flood_fill_marks_a_shared_wall():
    """Two irregular rooms that touch a common wall: the second fill
    finds the wall ring already claimed by the first and turns those
    squares into SHARED (C: `else if (roomno != rmno) roomno = SHARED`),
    while each room's own floor keeps its own number."""
    m = _blank()
    for x in range(2, 6):  # room A: (2..5, 5)
        m.tiles[5][x].typ = TerrainType.ROOM
    for x in range(2, 8):  # the wall both rooms touch
        m.tiles[6][x].typ = TerrainType.HWALL
    for x in range(2, 8):  # room B: (2..7, 7)
        m.tiles[7][x].typ = TerrainType.ROOM
    a = flood_fill_rm(m, 2, 5, ROOMOFFSET, False, True)
    b = flood_fill_rm(m, 2, 7, ROOMOFFSET + 1, False, True)
    assert a.count == 4 and b.count == 6
    assert m.tile_at((3, 6)).roomno == SHARED
    assert m.tile_at((3, 6)).edge is True
    assert m.tile_at((3, 5)).roomno == ROOMOFFSET
    assert m.tile_at((3, 7)).roomno == ROOMOFFSET + 1


# ------------------------------------------------------------
# the finished cavern
# ------------------------------------------------------------


@pytest.mark.parametrize("seed", [1, 2, 3, 42, 1337])
def test_mkmap_builds_a_walkable_cavern(seed):
    """C (mkmap.c 450-476): init_map -> init_fill -> 1x pass_one ->
    1x pass_two -> N_P3_ITER = 2x pass_three (when smoothed) -> join_map
    -> finish_map.  `walled && join` is what makes the level cavernous
    instead of mazelike (470-473).  The rooms join_map builds are
    TEMPORARY: they exist only to drive the corridors, and
    `join_map_cleanup` (245-255) throws the records away again and wipes
    every `roomno` back to NO_ROOM -- so a cavern level has no rooms at
    all, which is why nothing stocks it room by room (the mines filler
    places its monsters and traps with des.monster / des.trap)."""
    m = _blank()
    mkmap(m, _rng(seed), depth=3, walled=True)
    floor = [
        (x, y)
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ == TerrainType.ROOM
    ]
    assert len(floor) > 100, "the cavern should be a real level"
    # walled + joined -> a cavernous (not mazelike) level
    assert m.flags.is_cavernous_lev is True
    assert m.flags.is_maze_lev is False
    # no rooms survive join_map_cleanup, and no square keeps a roomno
    assert m.rooms == []
    assert all(t.roomno == NO_ROOM for row in m.tiles for t in row)


@pytest.mark.parametrize("seed", list(range(1, 11)) + [42, 1337])
def test_every_blob_of_a_cavern_is_joined(seed):
    """join_map() chains the blobs together: it digs from a floor square
    of `croom` to one of `croom2` and only then moves the first pointer
    on (`mkmap.c 303-326`), so the whole cavern is ONE component.  Both
    endpoints are real blob floor -- `somexy` on an irregular room only
    answers a `!edge && roomno == idx` square (mkroom.c 709-725, 100
    random tries and then an exhaustive scan) -- and dig_corridor walks
    4-adjacently, so the chain holds.  A blob of <= 3 squares never gets
    a room at all: it is erased instead (mkmap.c 283-291), C: "avoid
    having the player end up here with no way out"."""
    m = _blank()
    mkmap(m, _rng(seed), depth=3, walled=True)
    floor = {
        (x, y)
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ == TerrainType.ROOM
    }
    assert floor
    reach = _reachable(m, min(floor))
    assert floor <= reach, "a blob is walled off"


def test_walled_cavern_is_surrounded_by_walls():
    """C (mkmap.c 340-341 + sp_lev.c 2865-2892): `wallify_map(1, 0,
    COLNO-1, ROWNO-1)` only ever rewrites a STONE square that has a
    room square in its 3x3 box, and only into HWALL (the neighbour is in
    another row) or VWALL (the same row).  So it never changes the
    floor, and afterwards every floor square has walls all around it."""
    plain = _blank()
    mkmap(plain, _rng(7), depth=3, walled=False)
    walled = _blank()
    mkmap(walled, _rng(7), depth=3, walled=True)

    changed = 0
    for y in range(walled.height):
        for x in range(walled.width):
            before = plain.tiles[y][x].typ
            after = walled.tiles[y][x].typ
            if before == after:
                continue
            changed += 1
            assert before == TerrainType.STONE
            assert after in (TerrainType.HWALL, TerrainType.VWALL)
    assert changed > 0, "wallify should have made walls"

    # nothing floor-shaped is left open to the rock
    for y in range(walled.height):
        for x in range(walled.width):
            if walled.tiles[y][x].typ != TerrainType.ROOM:
                continue
            for dx, dy in _DIRS:
                pos = (x + dx, y + dy)
                if not walled.in_bounds(pos):
                    continue
                neighbour = walled.tile_at(pos).typ
                assert neighbour == TerrainType.ROOM or is_wall(neighbour)


def test_lit_cavern_lights_the_floor():
    """C (mkmap.c 343-353): with `lit` on, finish_map lights every square
    matching fg_typ, every square matching a passable bg_typ, and every
    wall square when `walled`.  The `rlit` loop that follows walks
    `svr.rooms[0..nroom)` -- and a cavern has no rooms (join_map_cleanup),
    so it lights nothing there."""
    m = _blank()
    mkmap(m, _rng(8), depth=3, lit=1)
    assert all(t.lit for row in m.tiles for t in row if t.typ == TerrainType.ROOM)
    assert m.rooms == []


def test_unlit_cavern_stays_dark():
    """`lit` 0 goes through `litstate_rnd(0)`, which returns it
    unchanged, so nothing is lit.  The only squares finish_map lights
    regardless are LAVAPOOL ones, and the automaton never makes lava
    (it only ever writes bg_typ, fg_typ and wallify's two wall types)."""
    m = _blank()
    mkmap(m, _rng(8), depth=3, lit=0)
    assert not any(t.lit for row in m.tiles for t in row)


def test_mkmap_is_deterministic():
    """None of the passes draw random numbers -- the draws are init_fill,
    the `litstate_rnd` coin and join_map (somexy + dig_corridor's
    turning rolls) -- so one seed fully determines the layout."""
    a = _blank()
    b = _blank()
    mkmap(a, _rng(99), depth=3)
    mkmap(b, _rng(99), depth=3)
    assert [[t.typ for t in row] for row in a.tiles] == [
        [t.typ for t in row] for row in b.tiles
    ]
    c = _blank()
    mkmap(c, _rng(100), depth=3)
    assert [[t.typ for t in row] for row in a.tiles] != [
        [t.typ for t in row] for row in c.tiles
    ]


def _room(m: Map, lx: int, ly: int, hx: int, hy: int) -> int:
    """Append a room record and stamp its floor with the roomno C's
    generator would carry (index + ROOMOFFSET)."""
    room = Room(lx=lx, ly=ly, hx=hx, hy=hy)
    m.rooms.append(room)
    no = len(m.rooms) - 1 + ROOMOFFSET
    for x in range(lx, hx + 1):
        for y in range(ly, hy + 1):
            m.tiles[y][x].roomno = no
    return no


def test_remove_rooms_drops_fully_inside_rooms():
    """`remove_rooms(lx, ly, hx, hy)` (mkmap.c 379-401) works on the
    half-open region lx <= x < hx (likewise y): a room is skipped when
    its box misses the region (`croom->hx < lx || croom->lx >= hx ||
    ...`), removed when it lies wholly inside (`remove_room`, 412-436 --
    the last room is swapped into the hole and the moved room's squares
    are re-stamped), and a PARTIALLY overlapping one is left alone (C
    only impossible()s for a regular room and changes nothing -- the
    port keeps the no-op, named at the site)."""
    m = _blank()
    _room(m, 2, 2, 4, 4)  # wholly inside (index 0, stamp 3)
    _room(m, 20, 2, 22, 4)  # wholly outside (index 1, stamp 4)
    _room(m, 6, 6, 12, 12)  # straddles the region's right edge (idx 2)
    MM.remove_rooms(m, 0, 0, 10, 10)
    # only the straddling + the outside room survive; the LAST room
    # (the straddler) was swapped into the hole
    assert [(r.lx, r.ly) for r in m.rooms] == [(6, 6), (20, 2)]
    # the swapped-in straddler's tiles were re-stamped to the hole's
    # number (its new index 0)
    assert m.tiles[6][6].roomno == 0 + ROOMOFFSET
    # the removed room's tiles keep their STALE roomno -- C's contract
    # is that the overlay loader (des.map) clears them; the port keeps
    # it (the stale number equals the hole's new number by construction,
    # a C property, not a port one)
    assert m.tiles[2][2].roomno == 3
    # the untouched outside room keeps its stamp (index 1)
    assert m.tiles[2][20].roomno == 1 + ROOMOFFSET


def test_remove_room_restamps_the_swapped_room():
    """`remove_room(map_, roomno)` (mkmap.c 412-436): the LAST room is
    swapped into the hole, and because C re-stamps the moved room's
    squares with its NEW index, the survivor's stamped roomno follows
    it -- C's `*croom = *maxroom` struct copy has no list analogue, so
    the port swaps entries and rewrites `roomno == old_last_index +
    ROOMOFFSET` to the hole's number (the divergence named in the
    docstring)."""
    m = _blank()
    _room(m, 2, 2, 4, 4)
    _room(m, 10, 10, 12, 12)
    _room(m, 20, 2, 22, 4)
    MM.remove_room(m, 0)  # drop the first of three
    assert len(m.rooms) == 2
    # the third room (index 2) took the first room's slot -> index 0
    assert m.rooms[0] is not None and (m.rooms[0].lx, m.rooms[0].ly) == (20, 2)
    assert m.tiles[2][20].roomno == 0 + ROOMOFFSET
