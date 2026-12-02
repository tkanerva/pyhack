"""Tests for the room-primitive layer (core.mkroom).

The room records are plain data on the level (core.types.Room); this
module is what everybody else asks about them.  The interesting
behaviour is the geometry: which square is "free" inside a room, which
room a square belongs to, and the shop-shape rejection.
"""

from typing import List

import pytest

from core import mkroom
from core.mklev import add_room, add_subroom, blank_map, topologize
from core.mkroom import (
    ANY_SHOP,
    ANY_TYPE,
    has_dnstairs,
    has_upstairs,
    inside_room,
    invalid_shop_shape,
    isbig,
    nexttodoor,
    occupied,
    pick_room,
    search_special,
    shrine_pos,
    somex,
    somexy,
    somexyspace,
    somey,
)
from core.rnd import Rng
from core.types import (
    DoorMask,
    Pos,
    Room,
    RoomType,
    Stairway,
    TerrainType,
    Tile,
    Trap,
    TrapType,
    World,
)

W, H = 40, 20


def _rng(seed: int = 1) -> Rng:
    return Rng(b"mkroom-test:%d" % seed)


def _room_map(lx=5, ly=4, hx=12, hy=9) -> "object":
    m = blank_map(W, H)
    room = add_room(m, lx, ly, hx, hy, True, RoomType.OROOM, False)
    topologize(m, room)
    return m, room


def _door(m, pos: Pos, room: Room) -> None:
    """Write a door tile and register it (the tests write the terrain
    themselves, so this only does the bookkeeping)."""
    from core.mklev import add_door

    m.tiles[pos[1]][pos[0]] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    add_door(m, pos[0], pos[1], room)


# ------------------------------------------------------------
# geometry
# ------------------------------------------------------------


def test_isbig_is_the_c_area_test():
    """C (mkroom.c 41-48): `area = (hx-lx+1) * (hy-ly+1); return area >
    20` -- the *floor* rectangle, and a STRICT `>` (20 is not big).
    isbig() is the general-store gate of mkshop (mkroom.c 196-201): a
    room this size that rolled a wand or spellbook shop is made
    shoptype 0 instead."""
    m = blank_map(W, H)
    small = add_room(m, 2, 2, 7, 6, False, RoomType.OROOM, False)  # 6x5 = 30
    big = add_room(m, 14, 2, 30, 12, False, RoomType.OROOM, False)  # 17x11
    tiny = add_room(m, 2, 10, 5, 13, False, RoomType.OROOM, False)  # 4x4 = 16
    exactly = add_room(m, 32, 2, 36, 5, False, RoomType.OROOM, False)  # 5x4 = 20
    assert not isbig(tiny)
    assert isbig(small) and isbig(big)
    assert not isbig(exactly)  # `> 20`, not `>= 20`


def test_somex_somey_stay_inside_the_room():
    """C (mkroom.c 675-685): `rn1(hx - lx + 1, lx)` -- an inclusive draw
    over the floor rectangle, so lx..hx / ly..hy and never the wall
    ring."""
    m, room = _room_map()
    rng = _rng()
    for _ in range(50):
        x = somex(room, rng)
        y = somey(room, rng)
        assert room.lx <= x <= room.hx
        assert room.ly <= y <= room.hy


def test_inside_room_includes_the_wall_ring():
    """C (mkroom.c 686-697): for a rectangular room inside_room is the
    lx-1 .. hx+1 / ly-1 .. hy+1 test -- a staircase on the room's
    doorway square still counts as "in the room" for the stair
    generator.  An irregular room instead answers `!edge && roomno ==
    (croom - svr.rooms) + ROOMOFFSET`, i.e. its inside only."""
    m, room = _room_map()
    assert inside_room(m, room, (7, 6))
    assert inside_room(m, room, (4, 3))  # a corner of the wall ring
    assert not inside_room(m, room, (1, 1))
    assert not inside_room(m, room, (40, 20))


def test_somexy_returns_a_square_in_the_room():
    """C (mkroom.c 727-731): a room with no subrooms answers
    `somex`/`somey` straight away and does NOT look at the terrain, so
    the answer is the floor rectangle (C's own comment at 699-702 warns
    it can be a non-accessible square in a themed room)."""
    m, room = _room_map()
    rng = _rng()
    for _ in range(20):
        pos = somexy(m, room, rng)
        assert pos is not None
        assert room.lx <= pos[0] <= room.hx
        assert room.ly <= pos[1] <= room.hy


def test_somexy_skips_subrooms():
    """C (mkroom.c 733-749): with subrooms the draw is retried (up to
    100 times) while the square is a WALL or `inside_room(subroom)` --
    and inside_room of a rectangular subroom includes its wall ring
    (lx-1..hx+1), not just its floor."""
    m, room = _room_map(2, 2, 20, 12)
    sub = add_subroom(m, room, 6, 5, 12, 9, False)
    rng = _rng()
    for _ in range(50):
        pos = somexy(m, room, rng)
        assert pos is not None
        assert not (
            sub.lx - 1 <= pos[0] <= sub.hx + 1 and sub.ly - 1 <= pos[1] <= sub.hy + 1
        )
        # the other half of the same loop: a wall square is rejected too
        assert m.tile_at(pos).typ == TerrainType.ROOM


def test_somexy_for_an_irregular_room_uses_the_room_number():
    """C (mkroom.c 709-725): an irregular room is searched through
    levl[].roomno + edge, not through the rectangle -- up to 100 tries
    for a `!edge && roomno == (croom - svr.rooms) + ROOMOFFSET` square,
    then an exhaustive scan of the bounding box, and FALSE only when the
    box holds no such square at all.  Every floor square here is marked
    `edge` except (7, 6), so (7, 6) is the only possible answer and the
    exhaustive scan is the arm that has to find it."""
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, True)
    room.irregular = True
    roomno = m.room_of(room)
    for x in range(5, 11):
        for y in range(4, 9):
            m.tiles[y][x].typ = TerrainType.ROOM
            m.tiles[y][x].roomno = roomno
            m.tiles[y][x].edge = (x, y) != (7, 6)
    rng = _rng()
    for _ in range(10):
        pos = somexy(m, room, rng)
        assert pos == (7, 6)
        assert m.tile_at(pos).roomno == roomno
    # ... and with every square an edge square C runs out of answers
    m.tiles[6][7].edge = True
    assert somexy(m, room, rng) is None


def test_somexyspace_avoids_occupied_squares():
    """C (mkroom.c 753-766): `somexy() && isok() && !occupied() && typ in
    {ROOM, CORR, ICE}`, retried `while (trycnt++ < 100 && !okay)` -- i.e.
    up to 101 draws, then the caller has to cope with a FALSE.  It never
    gives up early, so a single free square is enough."""
    m, room = _room_map(5, 4, 7, 6)  # a 3x3 room, one free square left
    traps: List[Trap] = []
    for i, pos in enumerate(
        [(5, 4), (6, 4), (7, 4), (5, 5), (7, 5), (5, 6), (6, 6), (7, 6)]
    ):
        traps.append(Trap(id=f"t{i}", trap_type=TrapType.PIT, pos=pos))
    rng = _rng()
    pos = somexyspace(m, traps, room, rng)
    assert pos == (6, 5)


def test_occupied_checks_traps_and_furniture_but_not_monsters():
    """C (mklev.c 1809-1815): `t_at(x, y) || IS_FURNITURE(typ) ||
    is_lava(x, y) || is_pool(x, y) || invocation_pos(x, y)`.  Monsters
    and floor objects are NOT part of it -- mkswamp (mkroom.c 552) adds
    `!OBJ_AT && !MON_AT` itself; occupied() is not the caller's."""
    m, room = _room_map()
    traps = [Trap(id="t0", trap_type=TrapType.PIT, pos=(6, 5))]
    assert occupied(m, traps, (6, 5))
    assert not occupied(m, traps, (7, 5))
    m.tiles[5][7] = Tile(typ=TerrainType.FOUNTAIN)
    assert occupied(m, [], (7, 5))
    # a pool and a lava pool are separate clauses (IS_POOL stops at
    # DRAWBRIDGE_UP, rm.h; LAVAPOOL is only lava)
    m.tiles[5][8] = Tile(typ=TerrainType.POOL)
    assert occupied(m, [], (8, 5))
    m.tiles[5][9] = Tile(typ=TerrainType.LAVAPOOL)
    assert occupied(m, [], (9, 5))


def test_nexttodoor_looks_at_the_whole_3x3_box():
    """C (mkroom.c 632-647): the loop is dx,dy = -1..1, so it is the
    nine squares around (sx, sy) -- the square ITSELF included -- and
    both a DOOR and a SDOOR count (mkswamp relies on the SDOOR half to
    keep pools away from secret doors)."""
    m, room = _room_map()
    m.tiles[4][6] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    assert nexttodoor(m, 5, 5)  # the door is a NE neighbour
    assert not nexttodoor(m, 8, 8)
    assert nexttodoor(m, 6, 4)  # dx = dy = 0: the door square itself
    m.tiles[4][9] = Tile(typ=TerrainType.SDOOR)
    assert nexttodoor(m, 10, 5)


def test_has_stairs_asks_the_stairway_list():
    """C (mkroom.c 649-673): both questions walk `gs.stairs` and ask
    `inside_room(sroom, stway->sx, stway->sy)`; the direction comes from
    the stairway record (`stway->up`), never from the terrain."""
    m, room = _room_map()
    down = Stairway(pos=(7, 6), up=False)
    up = Stairway(pos=(9, 7), up=True)
    assert has_dnstairs(m, [down], room)
    assert not has_dnstairs(m, [up], room)
    assert has_upstairs(m, [up], room)
    outside = Stairway(pos=(1, 1), up=False)
    assert not has_dnstairs(m, [outside], room)


# ------------------------------------------------------------
# room lookup
# ------------------------------------------------------------


def test_pick_room_prefers_an_unused_ordinary_room():
    """C (mkroom.c 219-241): a random start in rooms[] walked for nroom
    steps (wrapping), skipping `rtype != OROOM`, the stair rooms and --
    for the mkzoo(FALSE) call -- a down-stair room 2 times in 3; a room
    with `doorct == 1` is then taken without another draw.  The ZOO room
    is never a candidate."""
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    topologize(m, room)
    _door(m, (5, 3), room)
    add_room(m, 14, 4, 20, 8, False, RoomType.ZOO, False)  # not a candidate
    repicked = pick_room(m, [], _rng(), False)
    assert repicked is room


def test_pick_room_will_take_a_multi_door_room_occasionally():
    """C: `if (sroom->doorct == 1 || !rn2(5) || wizard) return sroom;`
    -- the single-door room is the common case but 1 draw in 5 accepts
    any other door count, a room with NO door included (doorct 0 fails
    `== 1` and falls through to the same `!rn2(5)`), and the walk ends
    in NULL when no candidate is taken."""
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    topologize(m, room)
    _door(m, (5, 3), room)
    _door(m, (5, 9), room)
    picks = {pick_room(m, [], _rng(s), False) for s in range(30)}
    assert picks == {room, None}


def test_pick_room_refuses_the_room_the_stairs_are_in():
    """C: `strict` (mktemple's call, mkroom.c 614) refuses a room with
    EITHER stair; `!strict` (mkzoo's, 248) refuses an up staircase
    outright and a down one only `has_dnstairs(sroom) && rn2(3)` -- 2
    times in 3 -- so a zoo can still land on the down-staircase room."""
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    topologize(m, room)
    _door(m, (5, 3), room)
    up = [Stairway(pos=(7, 6), up=True)]
    assert pick_room(m, up, _rng(), True) is None
    assert pick_room(m, up, _rng(), False) is None
    down = [Stairway(pos=(7, 6), up=False)]
    assert pick_room(m, down, _rng(), True) is None
    picks = {pick_room(m, down, _rng(s), False) for s in range(30)}
    assert picks == {room, None}


def test_search_special_finds_by_type_and_by_the_two_wildcards():
    """C (mkroom.c 774-790): the walk is `svr.rooms[]` (then
    `gs.subrooms[]`) in order, first hit wins, and a hit is
    `(type == ANY_TYPE && rtype != OROOM) || (type == ANY_SHOP && rtype
    >= SHOPBASE) || rtype == type`.  ANY_TYPE (-1) and ANY_SHOP (-2) are
    the two negative wildcards of mkroom.h; because the real types are
    `rtype == type` too, an ordinary search for OROOM works."""
    m = blank_map(W, H)
    ordinary = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    zoo = add_room(m, 14, 4, 20, 8, False, RoomType.ZOO, False)
    shop = add_room(m, 24, 4, 30, 8, False, RoomType.ARMORSHOP, False)
    assert search_special(m, RoomType.ZOO) is zoo
    assert search_special(m, RoomType.OROOM) is ordinary
    assert search_special(m, ANY_TYPE) is zoo
    assert search_special(m, ANY_SHOP) is shop
    assert search_special(m, RoomType.TEMPLE) is None


def test_room_of_stair_resolves_through_the_room_number():
    """C has no stair -> room lookup: `pos_to_room` (mklev.c 1679-1691)
    is the primitive -- walk `svr.rooms[]` in order and answer the first
    `inside_room(curr, x, y)`, NULL when the square is in no room.  A
    stairway's own square comes from the `gs.stairs` record; the
    `roomno` stamp is the irregular-room half of inside_room."""
    m, room = _room_map()
    stairs = [Stairway(pos=(7, 6), up=False)]
    assert mkroom.room_of_stair(m, stairs, False) is room
    assert mkroom.room_of_stair(m, stairs, True) is None


# ------------------------------------------------------------
# shapes and shrine placement
# ------------------------------------------------------------


def test_shrine_pos_is_the_room_center_when_it_is_free():
    """C (mkroom.c 576-605): `buf.x = lx + (hx-lx)/2`, `buf.y = ly +
    (hy-ly)/2`, and the extra `if ((delta % 2) && rn2(2)) buf++` only
    fires when that delta is ODD.  Here delta_x = 11-5 = 6 and delta_y =
    8-4 = 4 are both even, so the centre is the exact middle of a 7x5
    room -- (8, 6) -- and the function draws nothing at all."""
    m, room = _room_map(5, 4, 11, 8)  # 7x5 -> odd, exact center 8,6
    pos = shrine_pos(m, [], room, _rng())
    assert pos == (8, 6)


def test_shrine_pos_falls_back_to_a_free_square():
    """A blocked center means a random free square instead.  The test is
    `roomno != (this room) || typ` not in {ROOM, ICE, CLOUD}; a fountain
    fails both halves (its tile was replaced, so its roomno is also
    NO_ROOM), and somexyspace() can never answer it back."""
    m, room = _room_map(5, 4, 11, 8)
    m.tiles[6][8] = Tile(typ=TerrainType.FOUNTAIN)
    pos = shrine_pos(m, [], room, _rng())
    assert pos is not None and pos != (8, 6)


def test_invalid_shop_shape_rejects_the_dead_end_square():
    """C (mkroom.c 1042-1106): a themed room can generate a door whose
    inside square touches only ONE other ROOM square, and then the
    shopkeeper could stand in the doorway forever:

           ---
        ---..
        +....
        ---..
           ---

    So count the ROOM squares in the 3x3 around the room's FIRST door,
    intersected with the room box; `insidect > 1` is fine, `insidect ==
    1` rescans the 3x3 around that single square (skipping it) and is a
    dead end when exactly one ROOM neighbour is left."""
    m = blank_map(W, H)
    # a 2x1 room, door on the west wall: one square inside the door,
    # one square beyond it -- the dead-end shape
    room = add_room(m, 6, 4, 7, 4, False, RoomType.OROOM, False)
    topologize(m, room)
    _door(m, (5, 4), room)
    assert invalid_shop_shape(m, room) is True
    # a 5x3 room: the whole west column (three squares) touches the
    # door, so the keeper can step around a customer
    room2 = add_room(m, 10, 4, 14, 6, False, RoomType.OROOM, False)
    topologize(m, room2)
    _door(m, (9, 5), room2)
    assert invalid_shop_shape(m, room2) is False


def test_invalid_shop_shape_needs_a_door():
    """C never asks this question of a doorless room: mkshop calls
    invalid_shop_shape only for `doorct == 1` (or a wizard's `doorct !=
    0`, mkroom.c 173-175), and the shape it judges is read out of
    `svd.doors[sroom->fdoor]`.  So the False here is the port's standing
    answer for a shape with no door to be a dead end at."""
    m, room = _room_map()
    assert invalid_shop_shape(m, room) is False


# ------------------------------------------------------------
# the special-room dispatch
# ------------------------------------------------------------


def test_do_mkroom_routes_the_zoo_family_and_refuses_the_rest():
    """C (mkroom.c 51-92): `roomtype >= SHOPBASE` -> mkshop(); COURT /
    ZOO / BEEHIVE / MORGUE / BARRACKS / LEPREHALL / COCKNEST / ANTHOLE ->
    mkzoo(type); SWAMP -> mkswamp(); TEMPLE -> mktemple(); anything else
    (THEMEROOM, VAULT, DELPHI ...) -> `impossible()`, which the port
    raises as ValueError.

    The zoo family claims the room only: mkzoo (243-254) is
    `pick_room(FALSE)` + `rtype = type` + `needfill = FILL_NORMAL`, and
    the stocking is the end-of-level fill_special_room (tests/
    test_zoo.py).  (The shop is covered in tests/test_shop.py, the swamp
    in tests/test_swamp.py.)"""
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 10, 8, False, RoomType.OROOM, False)
    topologize(m, room)
    _door(m, (5, 3), room)
    w = World(map=m)
    claimed = mkroom.do_mkroom(w, m, [], [], _rng(), 1, RoomType.COURT)
    assert claimed is room and room.rtype == RoomType.COURT
    with pytest.raises(ValueError):
        mkroom.do_mkroom(w, m, [], [], _rng(), 1, RoomType.DELPHI)
