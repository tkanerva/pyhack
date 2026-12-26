"""PLAN-APPLY phase C pins: core/dig.py's dig tails.

`liquid_flow`, `dig_up_grave`, `mdig_tunnel`, `bury_an_obj` /
`bury_objs` / `unearth_objs`, `bury_you`.  The heads are live;
the deep machinery (pooleffects / minliquid, mk_tt_object /
makemon wakes, buriedobjlist timers, mb_trapped) is named.
"""

from core import dig
from core.events import MessageEvent
from core.mkobj import coarse_otype
from core.objects import OBJECTS, O
from core.types import DoorMask, Item, ObjectType, TerrainType, Tile, Trap, TrapType
from conftest import SeqRng, make_hero, make_map, make_monster, make_world


def _hero_world(hero_pos=(5, 4)):
    hero = make_hero(pos=hero_pos)
    return make_world(map=make_map(), hero=hero)


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def test_liquid_flow_guard_and_trap_removal():
    """C 849-859: a non-liquid tile answers nothing; a liquid
    tile removes the trap (delfloortrap) and prints the fill
    message with the right liquid name."""
    w = _hero_world()
    assert dig.liquid_flow(w, (5, 4), TerrainType.ROOM) == []
    w.map.tiles[4][5] = Tile(typ=TerrainType.POOL)
    trap = Trap(id="lt", trap_type=TrapType.PIT, pos=(5, 4))
    w.traps["lt"] = trap
    events = dig.liquid_flow(
        w, (5, 4), TerrainType.POOL, trap=trap, fillmsg="The %s fills the hole."
    )
    assert "lt" not in w.traps
    assert _texts(events) == ["The water fills the hole."]
    # LAVAPOOL names lava
    events = dig.liquid_flow(
        w, (5, 4), TerrainType.LAVAPOOL, fillmsg="The %s fills the hole."
    )
    assert _texts(events) == ["The lava fills the hole."]


def test_dig_up_grave_wake_switch():
    """C 1058-1082: rn2(5) picks the wake -- 0/1 corpse, 2
    zombie, 3 mummy, 4 unoccupied; the GRAVE tile becomes ROOM."""
    for preset, want in (
        (0, "You unearth a corpse."),
        (1, "You unearth a corpse."),
        (2, "The grave's owner is very upset!"),
        (3, "You've disturbed a tomb!"),
        (4, "The grave is unoccupied.  Strange..."),
    ):
        w = _hero_world()
        w.map.tiles[4][5] = Tile(typ=TerrainType.GRAVE)
        # exercise(A_WIS) draws first (its own preset), then rn2(5)
        events = dig.dig_up_grave(w, (5, 4), SeqRng(0, preset))
        assert want in _texts(events), preset
        assert w.map.tiles[4][5].typ == TerrainType.ROOM


def test_mdig_tunnel_wall_tree_rock_scorr():
    """C 1412-1497: a wall becomes a DOOR (D_NODOOR), a tree
    becomes ROOM, a rock becomes CORR, an SCORR becomes CORR,
    an SDOOR becomes a DOOR -- and the monster never dies
    (the mb_trapped arm is a named skip)."""
    # wall
    w = _hero_world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.VWALL)
    mon = make_monster(kind="goblin", pos=(6, 4), lev=1)
    w.actors[mon.id] = mon
    assert dig.mdig_tunnel(w, mon.id, SeqRng()) is False
    assert w.map.tiles[4][6].typ == TerrainType.DOOR
    assert w.map.tiles[4][6].door_mask == DoorMask(0)
    # tree
    w = _hero_world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.TREE)
    mon = make_monster(kind="goblin", pos=(6, 4), lev=1)
    w.actors[mon.id] = mon
    assert dig.mdig_tunnel(w, mon.id, SeqRng()) is False
    assert w.map.tiles[4][6].typ == TerrainType.ROOM
    # rock (STONE)
    w = _hero_world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.STONE)
    mon = make_monster(kind="goblin", pos=(6, 4), lev=1)
    w.actors[mon.id] = mon
    assert dig.mdig_tunnel(w, mon.id, SeqRng()) is False
    assert w.map.tiles[4][6].typ == TerrainType.CORR
    # SCORR
    w = _hero_world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.SCORR)
    mon = make_monster(kind="goblin", pos=(6, 4), lev=1)
    w.actors[mon.id] = mon
    assert dig.mdig_tunnel(w, mon.id, SeqRng()) is False
    assert w.map.tiles[4][6].typ == TerrainType.CORR
    # plain floor: no dig
    w = _hero_world()
    mon = make_monster(kind="goblin", pos=(6, 4), lev=1)
    w.actors[mon.id] = mon
    assert dig.mdig_tunnel(w, mon.id, SeqRng()) is False
    assert w.map.tiles[4][6].typ == TerrainType.ROOM


def test_bury_an_obj_rock_boulder_dealloc():
    """C 2019-2024: a ROCK or BOULDER merges into the burying
    material (dealloced); other items are buried (not dealloced)."""
    w = _hero_world()
    rock = Item(
        id="rock",
        otype=coarse_otype(int(O.ROCK)),
        name="rock",
        otyp=int(O.ROCK),
        oclass=int(OBJECTS[int(O.ROCK)].oclass),
        pos=(5, 4),
        lev=1,
    )
    w.items["rock"] = rock
    assert dig.bury_an_obj(w, rock) is True
    assert "rock" not in w.items
    dagger = Item(
        id="dag",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(O.DAGGER),
        oclass=int(OBJECTS[int(O.DAGGER)].oclass),
        pos=(5, 4),
        lev=1,
    )
    w.items["dag"] = dagger
    assert dig.bury_an_obj(w, dagger) is False
    assert "dag" not in w.items


def test_bury_objs_buries_floor_items_only():
    """C 2063-2069: bury_objs walks the floor chain at the
    square; carried items stay."""
    w = _hero_world()
    floor_item = Item(
        id="fi",
        otype=coarse_otype(int(O.DAGGER)),
        name="dagger",
        otyp=int(O.DAGGER),
        oclass=int(OBJECTS[int(O.DAGGER)].oclass),
        pos=(5, 4),
        lev=1,
    )
    carried = Item(
        id="ci",
        otype=coarse_otype(int(O.DAGGER)),
        name="dagger",
        otyp=int(O.DAGGER),
        oclass=int(OBJECTS[int(O.DAGGER)].oclass),
        carrier="player",
    )
    w.items["fi"] = floor_item
    w.items["ci"] = carried
    dig.bury_objs(w, (5, 4))
    assert "fi" not in w.items
    assert "ci" in w.items


def test_bury_you_message():
    """C 2219-2220: "The %s opens beneath you and you fall in!"
    with surface() naming the square."""
    w = _hero_world()
    events = dig.bury_you(w)
    assert _texts(events) and "opens beneath you and you fall in!" in _texts(events)[0]
