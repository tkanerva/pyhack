"""PLAN-SPLEV phase 7, §6 row 4: the Oracle level program.

The pins for ``dat/oracle.lua`` (``core/levels/oracle.py``): the
registry, the noflip flag, the eight historic class-C statues at the
pinned room-relative coordinates (the 5x5 alignment grid puts the
11x9 room where C's create_room puts it), the delphi subroom (its
type, its lit flag, the four fountains, the Oracle at its centre --
female, from the row's M2_FEMALE), the doorless door C's create_door
writes on the subroom's wall, the two stairs, the room count and the
random tail.

The coordinate pins derive from the ACTUAL room rectangle (the port's
create_room carries C's grid + clamp arithmetic; hardcoding lx / ly
would pin the arithmetic twice, and C -- not this file -- is the ground
truth for where a room lands).
"""

from __future__ import annotations

from conftest import make_world
from core import rnd as RND
from core.levels import LEVELS, build_level
from core.levels import oracle as oracle_mod  # noqa: F401  (registers)
from core.objects import O
from core.types import Map, RoomType, TerrainType, Tile

# C: the eight statue coordinates from dat/oracle.lua, room-relative.
_STATUE_COORDS = (
    (0, 0),
    (0, 8),
    (10, 0),
    (10, 8),
    (5, 1),
    (5, 7),
    (2, 4),
    (8, 4),
)


def _stone_world(width=80, height=21):
    """An all-STONE world (C's clear_level_structures shell: oracle.lua
    has no des.level_init, so the caller supplies the slate)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _run(seed: bytes):
    w = _stone_world()
    rng = RND.Rng(seed)
    d = build_level(w, w.map, rng, "oracle")
    return w, d


def _main_room(w):
    """The one top-level room that is the program's big ordinary room
    (the 11x9 one made irregular by its delphi subroom)."""
    cands = [r for r in w.map.rooms if r.rtype == RoomType.OROOM and r.irregular]
    assert len(cands) == 1
    return cands[0]


def _delphi(w):
    subs = [r for r in w.map.subrooms if r.rtype == RoomType.DELPHI]
    assert len(subs) == 1
    return subs[0]


def test_registry_carries_oracle():
    assert "oracle" in LEVELS


def test_oracle_noflip():
    """des.level_flags("noflip"): the coder's allow_flips goes to 0 and
    the post pass's flip_level_rnd therefore never fires."""
    w, d = _run(b"oracle-flags")
    assert d.allow_flips == 0
    # the shell survives unflipped: both stairs exist and every statue
    # still sits inside the main room (a flip would move one or both)
    assert len(w.stairs) == 2
    room = _main_room(w)
    statues = [
        it
        for it in w.items.values()
        if it.carrier is None and int(it.otyp) == int(O.STATUE)
    ]
    for it in statues:
        assert room.contains(it.pos)


def test_oracle_main_room_and_statues():
    """The 11x9 ordinary room, lit, and the eight historic class-C
    statues at the pinned room-relative coordinates."""
    w, _d = _run(b"oracle-statues")
    room = _main_room(w)
    assert (room.hx - room.lx + 1, room.hy - room.ly + 1) == (11, 9)
    assert room.rlit is True

    statues = [
        it
        for it in w.items.values()
        if it.carrier is None and int(it.otyp) == int(O.STATUE)
    ]
    # exactly the eight pinned statues: the OTHER random des.object
    # calls never make a statue (they carry no id / montype), so the
    # count pins the statue block end to end
    assert len(statues) == 8
    positions = sorted(it.pos for it in statues if it.pos is not None)
    expected = sorted((room.lx + dx, room.ly + dy) for dx, dy in _STATUE_COORDS)
    assert positions == expected
    for it in statues:
        assert it.corpsenm >= 0  # montype="C" resolved through mkclass
        assert it.spe & 0x04  # CORPSTAT_HISTORIC (mkobj.py)


def test_oracle_delphi_subroom():
    """The nested 3x3 delphi room (room-relative (4,3) inside the
    main room): its type, its lit flag, and the four fountains around
    its centre."""
    w, _d = _run(b"oracle-delphi")
    sub = _delphi(w)
    assert sub.rlit is True
    assert (sub.hx - sub.lx + 1, sub.hy - sub.ly + 1) == (3, 3)
    room = _main_room(w)
    assert (sub.lx, sub.ly) == (room.lx + 4, room.ly + 3)
    fountains = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.FOUNTAIN
    ]
    assert sorted(fountains) == sorted(
        [
            (sub.lx, sub.ly + 1),
            (sub.lx + 1, sub.ly),
            (sub.lx + 1, sub.ly + 2),
            (sub.lx + 2, sub.ly + 1),
        ]
    )


def test_oracle_monster_at_subroom_centre():
    """des.monster("Oracle", 1, 1): the Oracle at the delphi room's
    centre (lx+1, ly+1), female per the row's M2_FEMALE (no draw)."""
    w, _d = _run(b"oracle-uniq")
    oracles = [m for m in w.actors.values() if m.name == "Oracle"]
    assert len(oracles) == 1
    orc = oracles[0]
    sub = _delphi(w)
    assert orc.pos == (sub.lx + 1, sub.ly + 1)
    assert orc.female is True


def test_oracle_doorless_door_on_subroom_wall():
    """des.door({state="nodoor", wall="all"}): C's create_door with
    mask 0 WRITES a DOOR terrain square with an empty doormask, on one
    of the open (delphi) room's walls -- the square sits on the
    subroom's wall ring, one step outside its floor."""
    w, _d = _run(b"oracle-door")
    sub = _delphi(w)
    # on the delphi room's wall ring: the ring of the subroom's box
    ring = [
        (rx, ry)
        for rx in range(sub.lx - 1, sub.hx + 2)
        for ry in range(sub.ly - 1, sub.hy + 2)
    ]
    ring_doors = [
        (x, y) for (x, y) in ring if w.map.tile_at((x, y)).typ == TerrainType.DOOR
    ]
    assert len(ring_doors) == 1
    x, y = ring_doors[0]
    assert w.map.tile_at((x, y)).door_mask == 0  # D_NODOOR: open, empty
    # the OTHER doors on the map are the random rooms' create_door
    # lottery (des.room's add_doors_to_room) -- not this pin's subject


def test_oracle_stairs_and_room_count():
    """One up stair, one down stair, six rooms (the five random
    rooms plus the main one; the delphi room is a SUBROOM)."""
    w, _d = _run(b"oracle-stairs")
    assert len(w.map.rooms) == 6
    # des.random_corridors ran: the level has corridor squares (the
    # six rooms joined by makecorridors' passes)
    ncorr = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.CORR
    )
    assert ncorr > 0, "no corridors were dug"
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1
    assert len(downs) == 1
    # both random stairs were placed on ROOM / CORR / ICE squares
    # (good_stair_loc) and mkstairs then wrote STAIRS over them
    for s in w.stairs:
        assert w.map.tile_at(s.pos).typ == TerrainType.STAIRS


def test_oracle_random_tail_ran():
    """The random rooms stocked their contents: at least one trap from
    the three des.trap() calls, and monsters beyond the two random
    main-room ones + the Oracle (the random des.monster() calls carry
    their kit, so the items filter on carrier)."""
    w, _d = _run(b"oracle-tail")
    assert len(w.traps) >= 1
    mons = [m for m in w.actors.values() if not m.is_hero]
    assert len(mons) >= 3  # 2 main-room random + Oracle + tail draws
    assert all(m.mdata is not None for m in mons)
