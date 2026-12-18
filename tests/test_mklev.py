"""Tests for the ported level generator (core.mklev): rooms, corridors,
doors, walls, stairs.

These assert *structure*, not exact layouts: the C draw sequence uses
the level size (COLNO/ROWNO in C, map.width/height here), so a byte
comparison against NetHack's own output is not meaningful.  What must
hold is what makes a level playable -- every room reachable, every room
entered through a door, the stairs standing on free floor, and the whole
thing reproducible from a seed.
"""

from typing import Set, Tuple

import pytest

from core import mklev as M
from core.mklev import (
    Rect,
    RectManager,
    add_room,
    blank_map,
    check_room,
    dig_corridor,
    makelevel,
    sort_rooms,
    topologize,
)
from core.rnd import Rng
from core.types import (
    DoorMask,
    FILL_NORMAL,
    Map,
    ROOMOFFSET,
    RoomType,
    SHARED,
    STAIR_DOWN,
    STAIR_UP,
    TerrainType,
    World,
)
from conftest import make_hero

W, H = 40, 20


def _rng(seed: int = 1) -> Rng:
    """The level generators draw through the NetHack rng API (rn2 / rnd
    / rn1 / rnl), i.e. core.rnd.Rng -- not random.Random."""
    return Rng(b"mklev-test:%d" % seed)


def _gen(seed: int = 1, lev: int = 2, max_lev: int = 5) -> Tuple[World, Map]:
    """A generated level in a bare World (no hero needed by makelevel)."""
    rng = _rng(seed)
    w = World(map=blank_map(W, H))
    w.max_lev = max_lev
    w.actors["player"] = make_hero(pos=(1, 1))
    m = makelevel(w, w.map, rng, lev)
    return w, m


def _passable(map_: Map, pos: Tuple[int, int]) -> bool:
    """Walkable, or a door the hero could open (a closed door is not
    walkable, but it is never a dead end)."""
    tile = map_.tile_at(pos)
    if tile.typ == TerrainType.DOOR:
        return True
    return map_.is_walkable(pos)


_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


def _reachable(map_: Map, start: Tuple[int, int]) -> Set[Tuple[int, int]]:
    """Flood over the squares the hero can walk to, diagonals included.

    NetHack heroes move in eight directions, and C's flood_fill_rm()
    (mkmap.c 152-242) reaches diagonal neighbours too: it walks the row
    above/below and, wherever the column straight up/down does not
    match, recurses into ``i - 1`` / ``i + 1``."""
    seen = {start}
    frontier = [start]
    while frontier:
        x, y = frontier.pop()
        for dx, dy in _DIRS:
            pos = (x + dx, y + dy)
            if pos in seen or not map_.in_bounds(pos):
                continue
            if _passable(map_, pos):
                seen.add(pos)
                frontier.append(pos)
    return seen


# ------------------------------------------------------------
# the building blocks
# ------------------------------------------------------------


def test_blank_map_is_all_stone():
    """C: clear_level_structures() (mklev.c 849-927) memsets every levl
    square with ``zerorm``, whose ``typ`` is 0 -- STONE (rm.h 56) -- and
    empties the room / door bookkeeping before the generator runs."""
    m = blank_map(10, 6)
    assert m.width == 10 and m.height == 6
    assert all(t.typ == TerrainType.STONE for row in m.tiles for t in row)
    assert m.rooms == [] and m.subrooms == [] and m.doors == []


def test_add_room_paints_walls_corners_and_floor():
    """C: do_room_or_subroom -- the wall ring, the four corner types and
    the ROOM inside; the record is registered on the map."""
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, True, RoomType.OROOM, False)
    assert m.rooms == [room]
    assert (room.lx, room.ly, room.hx, room.hy) == (5, 4, 10, 8)
    assert room.rlit is True
    assert m.tile_at((5, 3)).typ == TerrainType.HWALL  # top wall
    assert m.tile_at((5, 9)).typ == TerrainType.HWALL  # bottom wall
    assert m.tile_at((4, 5)).typ == TerrainType.VWALL  # left wall
    assert m.tile_at((11, 5)).typ == TerrainType.VWALL  # right wall
    assert m.tile_at((4, 3)).typ == TerrainType.TLCORNER
    assert m.tile_at((11, 3)).typ == TerrainType.TRCORNER
    assert m.tile_at((4, 9)).typ == TerrainType.BLCORNER
    assert m.tile_at((11, 9)).typ == TerrainType.BRCORNER
    for x in range(5, 11):
        for y in range(4, 9):
            assert m.tile_at((x, y)).typ == TerrainType.ROOM
    # the light covers the wall ring too (C lights lowx-1 .. hix+1)
    assert m.tile_at((4, 3)).lit and m.tile_at((7, 6)).lit
    assert room.needjoining is True
    assert room.doorct == 0


def test_add_room_special_only_records_geometry():
    """`special` rooms are recorded, never painted (C: the caller drew
    the terrain)."""
    m = blank_map(W, H)
    add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, True)
    assert all(t.typ == TerrainType.STONE for row in m.tiles for t in row)


def test_topologize_stamps_roomno_and_edges():
    """topologize (mklev.c 1599-1660): the interior loop stamps
    `roomno` on lx..hx / ly..hy first, then the two edge loops (the
    lowy-1 / hiy+1 rows over lowx-1..hix+1, and the lowx-1 / hix+1
    columns over ly..hy) set `edge` and either claim the square or turn
    an already-claimed one into SHARED.  C runs it from
    level_finalize_topology(), i.e. after every room has been filled."""
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    topologize(m, room)
    roomno = ROOMOFFSET + 0
    assert m.room_at((7, 6)) is room
    assert m.tile_at((7, 6)).roomno == roomno
    # the wall ring is the room's edge
    assert m.tile_at((5, 3)).edge and m.tile_at((4, 5)).edge
    assert m.tile_at((5, 3)).roomno == roomno
    # outside the room nothing was stamped
    assert m.tile_at((1, 1)).roomno == 0
    assert m.room_at((1, 1)) is None


def test_topologize_marks_a_shared_boundary():
    """A wall square two rooms both claim becomes SHARED (C: the
    `if (levl[x][y].roomno) ... else SHARED` branch)."""
    m = blank_map(W, H)
    left = add_room(m, 4, 4, 9, 8, False, RoomType.OROOM, False)
    right = add_room(m, 11, 4, 16, 8, False, RoomType.OROOM, False)
    topologize(m, left)
    topologize(m, right)
    assert m.tile_at((10, 4)).roomno == SHARED
    assert m.room_at((10, 4)) is None  # SHARED belongs to no single room


def test_sort_rooms_orders_left_to_right_and_renumbers():
    """sort_rooms (mklev.c 209-228) qsorts svr.rooms by `lx` alone
    (mkroom_cmp, 59-69) and then rewrites every stamped roomno through
    the room's remembered `roomnoidx`, so the map follows the new array
    order.  makecorridors() relies on that: by default it joins rooms
    N and N+1."""
    m = blank_map(W, H)
    far = add_room(m, 20, 4, 25, 8, False, RoomType.OROOM, False)
    near = add_room(m, 4, 4, 9, 8, False, RoomType.OROOM, False)
    topologize(m, far)
    topologize(m, near)
    sort_rooms(m)
    assert m.rooms == [near, far]
    assert m.room_at((5, 5)) is near
    assert m.tile_at((5, 5)).roomno == ROOMOFFSET
    assert m.tile_at((22, 5)).roomno == ROOMOFFSET + 1


def test_check_room_refuses_a_taken_spot():
    """check_room (sp_lev.c 1406-1479) answers FALSE twice over for a spot
    a room already occupies: a non-STONE square in the search band gives
    `!rn2(3)` -> FALSE, and when the roll does not fire C shrinks the
    candidate (lowx/hix or lowy/hiy jump past the offender) and retries
    at `chk`, so the box is eaten away until `hix <= *lowx` returns
    FALSE.  Either way the answer is FALSE."""
    m = blank_map(W, H)
    add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    assert check_room(m, 6, 5, 4, 3, _rng()) is None


def test_check_room_accepts_free_rock():
    """Nothing but STONE in the search band, so check_room (sp_lev.c
    1406-1479) returns TRUE with the box untouched.  C passes
    (lowx, ddx, lowy, ddy, vault) and answers a boolean, rewriting the
    two deltas in place; the port hands back the resulting
    (lowx, lowy, ddx, ddy) as a tuple, which is why the requested 4/3
    come back unchanged."""
    m = blank_map(W, H)
    out = check_room(m, 12, 6, 4, 3, _rng())
    assert out is not None
    lowx, lowy, ddx, ddy = out
    assert lowx == 12 and lowy == 6 and ddx >= 1 and ddy >= 1


def test_dig_corridor_connects_two_points():
    """C: dig_corridor (sp_lev.c 2549-2664).  It steps one square at a
    time (4-adjacent, never diagonally), converting every square whose
    typ is `btyp` to `ftyp` -- or to SCORR when maybe_sdoor(100) fires,
    which needs depth > 2 -- and counts each conversion in *npoints.
    The path aims at the farther axis and switches axis on
    `!rn2(dix - diy + 1)` (and when the next square is already dug), so
    it wanders rather than drawing a clean L."""
    m = blank_map(W, H)
    # the `3` is the dungeon depth the caller passes down to maybe_sdoor()
    ok, npoints = dig_corridor(
        m, _rng(), 3, (3, 3), (12, 8), False, TerrainType.CORR, TerrainType.STONE
    )
    assert ok and npoints > 0
    # the corridor is a connected (4-adjacent) run of dug squares from
    # org to dest; npoints counts every square it converted, so it can
    # never be smaller than the flood's set minus the untouched start.
    seen = {(3, 3)}
    frontier = [(3, 3)]
    while frontier:
        x, y = frontier.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pos = (x + dx, y + dy)
            if pos in seen or not m.in_bounds(pos):
                continue
            if m.tile_at(pos).typ != TerrainType.STONE:
                seen.add(pos)
                frontier.append(pos)
    assert (12, 8) in seen
    assert npoints >= len(seen) - 1


def test_rect_manager_splits_a_room_out_of_the_level():
    """C: rect.c -- a room carves its box (plus margin) out of a free
    rectangle; the remainder stays available."""
    m = blank_map(W, H)
    rects = RectManager(m)
    assert rects.rects == [Rect(0, 0, W - 1, H - 1)]
    r1 = rects.rnd_rect(_rng(1))
    assert r1 is not None
    rects.split_rects(r1, Rect(10, 5, 20, 10))
    assert Rect(10, 5, 20, 10) not in rects.rects
    assert all(not r.contains(Rect(10, 5, 20, 10)) for r in rects.rects)


# ------------------------------------------------------------
# the finished level
# ------------------------------------------------------------


@pytest.mark.parametrize("seed", [1, 2, 3, 42, 1337])
def test_makelevel_builds_rooms_and_corridors(seed):
    """The rooms+corridors generator only (C's alternative makemaz() /
    makeroguerooms() branches of makelevel are out of scope here, hence
    `is_cavernous_lev` False).  Port scope note: C's makelevel also calls
    do_mkroom() to turn one room into a shop/zoo/temple/..., while
    core.mkroom.do_mkroom is still a stub, which is why only OROOM and
    VAULT rooms appear in this suite."""
    world, m = _gen(seed)
    assert m.rooms, "the generator must make rooms"
    assert m.flags.is_cavernous_lev is False
    # every room is a real rectangle of standable floor (the vault is
    # the one non-ordinary room: PLAN-SPECIAL-ROOMS.md phase 5)
    for room in m.rooms:
        assert room.rtype in (RoomType.OROOM, RoomType.VAULT)
        # the corner is ROOM floor -- or whatever the room fillers put
        # there.  Every one of them draws its square from somexyspace()
        # -> somexy() -> somex()/somey(), i.e. rn1 over the whole room
        # rectangle with the corners included (mkroom.c 675-766); on a
        # fresh level that is STAIRS (generate_stairs, mklev.c 2253) or
        # one of fill_ordinary_room's furniture kinds (mkfount / mksink
        # / mkaltar / mkgrave).  A wall there would be a bug.
        assert m.tile_at((room.lx, room.ly)).typ in (
            TerrainType.ROOM,
            TerrainType.STAIRS,
            TerrainType.FOUNTAIN,
            TerrainType.SINK,
            TerrainType.ALTAR,
            TerrainType.GRAVE,
        )
        assert room.hx > room.lx and room.hy > room.ly
    # and the level is not a solid block: corridors exist
    corrs = [
        (x, y)
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ in (TerrainType.CORR, TerrainType.SCORR)
    ]
    assert corrs, "makecorridors() must dig at least one corridor"


@pytest.mark.parametrize("seed", list(range(1, 11)) + [42, 1337])
def test_every_room_is_reachable_from_the_hero_side(seed):
    """The whole point of makecorridors(): no room may be sealed off."""
    world, m = _gen(seed)
    stairs = [
        (x, y)
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ == TerrainType.STAIRS
    ]
    assert stairs, "the level must have staircases"
    reach = _reachable(m, stairs[0])
    for room in m.rooms:
        if room.rtype == RoomType.VAULT:
            # C: the sealed vault -- it is created *after* makecorridors
            # (mklev.c 1319-1345), so it is "not connected to the rest";
            # the way in is the hero's own digging/teleport, the
            # TELEP_TRAP niche makevtele() carves 1 time in 3, or the
            # Knox portal, never a corridor
            continue
        inside = [
            (x, y)
            for x in range(room.lx, room.hx + 1)
            for y in range(room.ly, room.hy + 1)
        ]
        assert any(
            pos in reach for pos in inside
        ), f"room {room.lx},{room.ly} is walled off"


@pytest.mark.parametrize("seed", [1, 2, 3, 42, 1337])
def test_every_room_is_entered_through_a_door(seed):
    """Rooms connect through doors, not through holes in the wall.

    The vault is the exception on both counts: C's vault is added after
    makecorridors() has run, so nothing is ever dug into it and its
    doorct stays 0 (make_niches only looks at ordinary rooms), which
    makes the level-wide door count short by one per vault.
    """
    world, m = _gen(seed)
    for room in m.rooms:
        if room.rtype == RoomType.VAULT:
            assert room.doorct == 0, "the vault has no door (C)"
            continue
        assert room.doorct >= 1, f"room {room.lx},{room.ly} has no door"
        for door in room.doors:
            assert m.tile_at(door).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    # doors are level-wide bookkeeping too (C: svd.doors[])
    vaults = sum(1 for r in m.rooms if r.rtype == RoomType.VAULT)
    assert len(m.doors) >= len(m.rooms) - vaults


@pytest.mark.parametrize("seed", [1, 2, 3, 42, 1337])
def test_doors_carry_a_valid_state(seed):
    """dosdoor (mklev.c 614-676) is the only door writer.  A DOOR gets
    D_NODOOR 2 times in 3 (the outer `!rn2(3)` gate fails; D_ISOPEN
    instead when the door is in a shop), and inside the remaining 1/3 it
    is D_ISOPEN (1/5), else D_LOCKED (1/6 of what is left), else
    D_CLOSED; a non-open, non-shop door on difficulty >= 5 may then also
    pick up D_TRAPPED (1/25).  A rogue level forces D_NODOOR.  An SDOOR
    is D_LOCKED (always in a shop area, else 1/5) or D_CLOSED, with the
    same optional D_TRAPPED at 1/20 and difficulty >= 4.  D_BROKEN never
    appears, and D_TRAPPED never stands alone."""
    world, m = _gen(seed)
    for y in range(m.height):
        for x in range(m.width):
            tile = m.tiles[y][x]
            if tile.typ == TerrainType.DOOR:
                assert tile.door_mask in (
                    DoorMask(0),
                    DoorMask.ISOPEN,
                    DoorMask.CLOSED,
                    DoorMask.LOCKED,
                    DoorMask.CLOSED | DoorMask.TRAPPED,
                    DoorMask.LOCKED | DoorMask.TRAPPED,
                )
            elif tile.typ == TerrainType.SDOOR:
                # a secret door is part of the wall until it is found
                assert tile.door_mask & (DoorMask.CLOSED | DoorMask.LOCKED)


def test_level_has_a_down_stair_and_an_up_stair():
    """C: generate_stairs -- the down staircase first, then the up one;
    level 1 gets no upstairs, the bottom level no downstairs."""
    world, m = _gen(1, lev=2, max_lev=5)
    downs = [
        (x, y)
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ == TerrainType.STAIRS
        and m.tile_at((x, y)).stair_dir == STAIR_DOWN
    ]
    ups = [
        (x, y)
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ == TerrainType.STAIRS
        and m.tile_at((x, y)).stair_dir == STAIR_UP
    ]
    assert len(downs) == 1 and len(ups) == 1

    world, m = _gen(1, lev=1, max_lev=5)
    assert not any(
        m.tile_at((x, y)).stair_dir == STAIR_UP
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ == TerrainType.STAIRS
    )

    world, m = _gen(1, lev=5, max_lev=5)
    assert not any(
        m.tile_at((x, y)).stair_dir == STAIR_DOWN
        for y in range(m.height)
        for x in range(m.width)
        if m.tile_at((x, y)).typ == TerrainType.STAIRS
    )


def test_stairs_stand_on_free_room_floor():
    """generate_stairs (mklev.c 2253) puts both stairs through
    somexyspace(), which only answers a free ROOM/CORR/ICE square of
    that room, and mkstairs() then turns it into STAIRS + LA_UP/LA_DOWN
    (2162-2201).  topologize runs later, so the stair square keeps the
    roomno of the room it stands in."""
    world, m = _gen(42, lev=3, max_lev=5)
    for y in range(m.height):
        for x in range(m.width):
            tile = m.tiles[y][x]
            if tile.typ != TerrainType.STAIRS:
                continue
            assert m.is_walkable((x, y))
            assert m.room_at((x, y)) is not None


def test_same_seed_same_level():
    """Determinism: the generator is a pure function of (seed, size,
    depth) -- only the injected rng drives it."""
    _, a = _gen(99)
    _, b = _gen(99)
    assert [[t.typ for t in row] for row in a.tiles] == [
        [t.typ for t in row] for row in b.tiles
    ]
    assert [(r.lx, r.ly, r.hx, r.hy) for r in a.rooms] == [
        (r.lx, r.ly, r.hx, r.hy) for r in b.rooms
    ]
    assert a.doors == b.doors
    _, c = _gen(100)
    assert [[t.typ for t in row] for row in a.tiles] != [
        [t.typ for t in row] for row in c.tiles
    ]


def test_the_generator_stocks_the_level():
    """fill_ordinary_room(): monsters and the demo trap kit land on the
    level (gold / chests / fountains wait for the object port).

    C puts a monster in one room in three -- the gate is
    `(u.uhave.amulet || !rn2(3)) && somexyspace(croom, &pos)` (mklev.c
    974) -- and then runs the trap loop `while (!rn2(8 - level/6))`,
    so a *single* level can legitimately come out empty of either -- and
    the demo's 40x20 grid only holds 2..6 rooms, because the
    free-rectangle margins (XLIM 4 / YLIM 3) are NetHack's and a
    NetHack-sized map makes twice as many (80x21 gives 8 rooms).  The
    check therefore spans a handful of seeds and asserts the invariants
    of whatever was placed instead of pinning one lucky level.

    The monster is created with `makemon(NULL, x, y, MM_NOGRP)` -- MM_NOGRP
    only, *no* MM_ASLEEP (the "put a sleeping monster inside" comment
    above that line is stale), so it starts awake unless its species says
    otherwise (leprechaun; wumpus / long worm / giant eel / demons at
    4 in 5 while the hero has no Amulet; jabberwock / nymph at 4 in 5).
    """
    monsters = traps = 0
    for seed in range(1, 11):
        world, m = _gen(seed, lev=2, max_lev=5)
        for mon in world.actors.values():
            if mon.is_hero:
                continue
            monsters += 1
            assert mon.lev == 2
            # somexyspace() only answers a ROOM/CORR/ICE square that is
            # inside croom, so the monster stands on room floor
            assert m.is_walkable(mon.pos)
            assert m.room_at(mon.pos) is not None, "C: inside a room"
        for trap in world.traps.values():
            traps += 1
            assert trap.lev == 2
            assert m.in_bounds(trap.pos)
            assert m.is_walkable(trap.pos)
    assert monsters, "the room filler must place monsters"
    assert traps, "the room filler must place traps"


def test_level_size_comes_from_the_map():
    """The C generators are COLNO/ROWNO bound; this port reads the map,
    so a small grid works (and stays inside its bounds)."""
    rng = _rng(4)
    w = World(map=blank_map(24, 12))
    w.max_lev = 3
    m = makelevel(w, w.map, rng, 2)
    assert m.width == 24 and m.height == 12
    assert m.rooms
    for x, y in [
        (x, y)
        for room in m.rooms
        for x in (room.lx, room.hx)
        for y in (room.ly, room.hy)
    ]:
        assert 0 < x < 24 and 0 < y < 12


def test_makelevel_is_idempotent_over_an_existing_level():
    """clear_level_structures() wipes the map, the rooms, the flags and
    the level's items / traps / monsters (C frees the level's object and
    monster lists in the same call), so generating twice into the same
    Map over the same World is safe."""
    world, m = _gen(11)
    first = [[t.typ for t in row] for row in m.tiles]
    makelevel(world, m, _rng(11), 2)
    second = [[t.typ for t in row] for row in m.tiles]
    assert first == second
    assert len(m.doors) == len(set(m.doors))


# ------------------------------------------------------------
# the special-room hooks
# ------------------------------------------------------------


def test_mkshop_records_the_room_type_and_needfill():
    """mkshop is the shop handler that needs no stocking at call time:
    it picks a room and sets its type + needfill (C: "we set its rtype,
    and it gets stocked at the end of makelevel()").  C's walk wants
    exactly one door, so the room gets its door first; the stocking is
    core.shk.stock_room -- tests/test_shop.py.  (The temple, the zoo
    family and the swamp are in too: core.mkroom.mktemple / fill_zoo +
    fill_special_room / mkswamp -- tests/test_priest.py,
    tests/test_zoo.py, tests/test_swamp.py.)

    C's walk (mkroom.c 158-179) also skips an OROOM that holds a stair
    (`has_dnstairs() || has_upstairs()`) and one whose door has no second
    square for the shopkeeper to stand on (invalid_shop_shape), and it
    lights the room when it is not lit yet (180-187)."""
    from core import mkroom

    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    M.add_door(m, 5, 3, room)
    claimed = mkroom.mkshop(m, [], _rng())
    assert claimed is room
    assert room.rtype >= RoomType.SHOPBASE
    assert room.needfill == FILL_NORMAL


def test_mkzoo_records_the_room_type_and_needfill():
    """mkzoo is the zoo-family handler that needs no stocking at call
    time: it picks a room and sets its type + needfill (C: mkroom.c
    mkzoo -- "the room does not get stocked at this time -- it will get
    stocked at the end of makelevel()").

    pick_room() wants a single-door room (C: `doorct == 1 || !rn2(5)`),
    so the room gets its door first.
    """
    from core import mkroom

    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    M.add_door(m, 5, 3, room)
    claimed = mkroom.mkzoo(m, [], _rng(), RoomType.ZOO)
    assert claimed is room
    assert room.rtype == RoomType.ZOO
    assert room.needfill == FILL_NORMAL


def test_set_levltyp_lit_sets_terrain_and_light():
    """C: mkmaze.c#set_levltyp_lit (124-145) -- the terrain mutator +
    the light tri-state: SET_LIT_NOCHANGE (-2) leaves .lit alone, 0/1
    set it outright, SET_LIT_RANDOM (-1) draws rn2(2), and a LAVA
    destination is ALWAYS lit (the IS_LAVA arm wins over RANDOM).
    The write also passes through set_levltyp's own refusals, which
    propagate as the return value."""
    from core.mklev import set_levltyp_lit

    m = blank_map(W, H)
    # the 0/1 arms
    assert set_levltyp_lit(m, 5, 5, TerrainType.ROOM, 1)
    assert m.tiles[5][5].typ == TerrainType.ROOM and m.tiles[5][5].lit
    assert set_levltyp_lit(m, 6, 5, TerrainType.ROOM, 0)
    assert not m.tiles[5][6].lit
    # NOCHANGE leaves the light state untouched
    m.tiles[5][7].lit = True
    assert set_levltyp_lit(m, 7, 5, TerrainType.CORR, -2)
    assert m.tiles[5][7].typ == TerrainType.CORR and m.tiles[5][7].lit
    # the refusal propagates (out of bounds -> no write, no light)
    assert not set_levltyp_lit(m, -1, 0, TerrainType.ROOM, 1)


def test_set_levltyp_lit_lava_is_forced_lit():
    """C 136-137: IS_LAVA(typ) -> lit = 1, BEFORE the RANDOM check --
    so even SET_LIT_RANDOM over lava lights it with no draw at all (the
    empty-rng tripwire: a draw here would raise on the None rng)."""
    from core.mklev import set_levltyp_lit

    m = blank_map(W, H)
    assert set_levltyp_lit(m, 3, 3, TerrainType.LAVAPOOL, -1)
    assert m.tiles[3][3].typ == TerrainType.LAVAPOOL and m.tiles[3][3].lit


def test_set_levltyp_lit_random_draws_two():
    """C 138-139: the RANDOM arm on a non-lava square spends exactly
    one rn2(2).  The port takes the die as an rng (None raises -- named
    divergence); a preset-1 rng answers the dark arm."""
    from core.mklev import set_levltyp_lit
    from conftest import SeqRng

    m = blank_map(W, H)
    # conftest.SeqRng's rn2 answers `preset % x`, so preset 0 is the
    # dark arm of rn2(2)
    assert set_levltyp_lit(m, 4, 4, TerrainType.ROOM, -1, rng=SeqRng(0))
    assert m.tiles[4][4].typ == TerrainType.ROOM and not m.tiles[4][4].lit
    # and with no rng the arm refuses loudly, never silently
    with pytest.raises(NotImplementedError):
        set_levltyp_lit(m, 5, 4, TerrainType.ROOM, -1)
