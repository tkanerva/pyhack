"""Tests for core.bhit -- the flight walker (PLAN-THROW.md phase A).

The walker is pure: every case here builds a tiny map, walks a missile
and asserts the `Flight` value.  The five exits the plan names are the
edge stop, the wall stop, the closed-door stop, the first-monster stop
(with a second monster behind it) and "range 0 lands on the thrower's
own square"; the rest pin C's asymmetries -- a wall backs the missile
off one square, a sink and a wall of water do not, and a pool is not a
stop at all.
"""

import pytest

from core.bhit import BhitType, Flight, bhit, blocking_terrain, closed_door
from core.types import DoorMask, TerrainType
from conftest import make_map, make_monster, make_world

EAST, WEST, SOUTH, NORTHEAST = (1, 0), (-1, 0), (0, 1), (1, -1)


def _world(tiles=(), **kw):
    """A world on a 12x8 floor with the given (pos, TerrainType) tiles
    painted in, hero at (6, 4)."""
    m = make_map(width=12, height=8)
    for pos, typ in tiles:
        m.tiles[pos[1]][pos[0]].typ = typ
    return make_world(map=m, **kw)


def _door_world(door_mask, pos=(3, 4)):
    w = _world([(pos, TerrainType.DOOR)])
    w.map.tile_at(pos).door_mask = door_mask
    return w


# ------------------------------------------------------------
# The terrain predicates
# ------------------------------------------------------------


def test_closed_door_reads_the_c_mask():
    """C's mask is D_CLOSED | D_LOCKED -- a trapped door is not shut
    (monmove.c 2183-2187), unlike Tile.is_door_open's passability."""
    assert closed_door(_door_world(DoorMask.CLOSED), (3, 4))
    assert closed_door(_door_world(DoorMask.LOCKED), (3, 4))
    assert closed_door(_door_world(DoorMask.ISOPEN), (3, 4)) is False
    assert closed_door(_door_world(DoorMask.TRAPPED), (3, 4)) is False
    # a non-door square is never a closed door
    assert closed_door(_world(), (3, 4)) is False


def test_blocking_terrain():
    """mthrowu.c 1281-1288: off the map, obstructed, a closed door, a
    wall of water or a lava wall block a monster's line of fire."""
    w = _world(
        [
            ((3, 4), TerrainType.VWALL),
            ((4, 4), TerrainType.STONE),
            ((5, 4), TerrainType.WATER),
            ((6, 4), TerrainType.LAVAWALL),
            ((7, 4), TerrainType.POOL),
        ]
    )
    assert blocking_terrain(w, (3, 4)) is True  # a wall
    assert blocking_terrain(w, (4, 4)) is True  # stone
    assert blocking_terrain(w, (5, 4)) is True  # a wall of water
    assert blocking_terrain(w, (6, 4)) is True  # a lava wall
    assert blocking_terrain(w, (7, 4)) is False  # a pool is not a wall
    assert blocking_terrain(w, (1, 1)) is False  # open floor
    assert blocking_terrain(w, (-1, 4)) is True  # off the map
    assert blocking_terrain(_door_world(DoorMask.CLOSED), (3, 4)) is True
    assert blocking_terrain(_door_world(DoorMask.ISOPEN), (3, 4)) is False


# ------------------------------------------------------------
# The walk -- the five exits
# ------------------------------------------------------------


def test_the_map_edge_stops_on_the_last_legal_square():
    """C 3893-3897: back up one square -- the missile lands on the last
    square that exists."""
    w = _world()
    flight = bhit(w, (1, 4), WEST, 5)
    assert flight == Flight(pos=(0, 4), blocked=True)


def test_a_wall_stops_in_front_of_it():
    """C 4090-4094: !ZAP_POS -- back up and stop in front of the wall."""
    w = _world([((3, 4), TerrainType.VWALL)])
    flight = bhit(w, (1, 4), EAST, 5)
    assert flight.pos == (2, 4)  # not the wall's own square
    assert flight.target is None and flight.blocked is True


def test_stone_and_a_tree_also_block():
    w = _world([((3, 4), TerrainType.STONE), ((5, 4), TerrainType.TREE)])
    assert bhit(w, (1, 4), EAST, 5).pos == (2, 4)
    assert bhit(w, (4, 4), EAST, 5).pos == (4, 4)


def test_a_closed_door_stops_and_an_open_one_does_not():
    closed = _door_world(DoorMask.CLOSED)
    assert bhit(closed, (1, 4), EAST, 5) == Flight(pos=(2, 4), blocked=True)
    opened = _door_world(DoorMask.ISOPEN)
    assert bhit(opened, (1, 4), EAST, 5) == Flight(pos=(6, 4))


def test_the_first_monster_stops_the_flight():
    """C 4008-4043: a thrown missile always stops on the first living
    monster, and the square it stopped on is the monster's."""
    first = make_monster(kind="goblin", pos=(3, 4), id="goblin_0")
    second = make_monster(kind="orc", pos=(5, 4), id="orc_0")
    w = _world(monsters=[first, second])
    flight = bhit(w, (1, 4), EAST, 6)
    assert flight.pos == (3, 4)
    assert flight.target is first
    assert flight.blocked is False  # stopped by a monster, not terrain


def test_a_dead_monster_does_not_stop_the_flight():
    ghost = make_monster(kind="goblin", pos=(3, 4), id="goblin_0", alive=False)
    w = _world(monsters=[ghost])
    assert bhit(w, (1, 4), EAST, 5) == Flight(pos=(6, 4))


def test_the_hero_is_never_the_target():
    """C: m_at walks fmon, which the hero is not in -- and throwing at
    yourself is refused before the walk."""
    w = _world()
    flight = bhit(w, (2, 4), WEST, 5)
    assert flight.target is None


def test_range_zero_lands_on_the_throwers_square():
    w = _world()
    assert bhit(w, (6, 4), EAST, 0) == Flight(pos=(6, 4))


def test_the_range_runs_out_on_open_floor():
    w = _world()
    flight = bhit(w, (1, 4), EAST, 3)
    assert flight == Flight(pos=(4, 4))
    assert flight.blocked is False


def test_a_diagonal_walk():
    w = _world([((5, 2), TerrainType.VWALL)])  # (5, 2) is NE of (4, 3)
    assert bhit(w, (4, 3), NORTHEAST, 4) == Flight(pos=(4, 3), blocked=True)
    assert bhit(_world(), (4, 3), NORTHEAST, 2).pos == (6, 1)


# ------------------------------------------------------------
# The stops that do NOT back up
# ------------------------------------------------------------


def test_a_sink_is_the_landing_square():
    """C 4106-4107: a physical object falls onto a sink -- no back-up,
    the sink square IS the landing square."""
    w = _world([((3, 4), TerrainType.SINK)])
    assert bhit(w, (1, 4), EAST, 5) == Flight(pos=(3, 4), blocked=True)


def test_a_wall_of_water_is_the_landing_square():
    """C 3909-3912: a wall of water / a lava wall stops the missile on
    its own square (the pool arm below it does NOT stop one)."""
    w = _world([((3, 4), TerrainType.WATER)])
    assert bhit(w, (1, 4), EAST, 5) == Flight(pos=(3, 4), blocked=True)
    lava = _world([((3, 4), TerrainType.LAVAWALL)])
    assert bhit(lava, (1, 4), EAST, 5) == Flight(pos=(3, 4), blocked=True)


def test_a_pool_does_not_stop_a_thrown_object():
    """C: IS_POOL is not in the thrown object's stop test -- the
    missile flies over and lands in the water (throwit's floor
    handling, not the walker's)."""
    w = _world([((3, 4), TerrainType.POOL)])
    assert bhit(w, (1, 4), EAST, 5) == Flight(pos=(6, 4))


# ------------------------------------------------------------
# The call types
# ------------------------------------------------------------


def test_a_tethered_weapon_walks_the_same_squares():
    """C's only difference is the display pointer (zap.c 3877-3880)."""
    w = _world([((3, 4), TerrainType.VWALL)])
    thrown = bhit(w, (1, 4), EAST, 5, BhitType.THROWN_WEAPON)
    tethered = bhit(w, (1, 4), EAST, 5, BhitType.THROWN_TETHERED_WEAPON)
    assert thrown == tethered


@pytest.mark.parametrize(
    "kind",
    [
        BhitType.ZAPPED_WAND,
        BhitType.KICKED_WEAPON,
        BhitType.FLASHED_LIGHT,
        BhitType.INVIS_BEAM,
    ],
)
def test_the_other_call_types_are_named_but_unported(kind):
    w = _world()
    with pytest.raises(NotImplementedError, match=kind.name):
        bhit(w, (1, 4), EAST, 5, kind)
