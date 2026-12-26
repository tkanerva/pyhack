"""PLAN-APPLY phase B pins: core/dig.py's `dig()` occupation +
`use_pick_axe` / `use_pick_axe2`, wired into `core.apply.doapply`.

Ground truth: C's dig.c 299-568 (`dig()`) and 1091-1359
(`use_pick_axe` / `use_pick_axe2`).  The occupation runs through
`core.occupation.start_occupation` / `run_occupation` (the step
tick); the pins drive it directly with a SeqRng.

Draw discipline: the effort formula is `10 + rn2(5) + abon() +
spe - greatest_erosion + udaminc` (0 in the port) -- with the
default hero (STR 12, DEX 12, level 1) `weapon.abon` answers 1
(the low-level kludge: sbon 0 + 1, dex 12 is in the 8..13 band).
So each tick adds `10 + rn2(5) + 1 = 11 + rn2(5)`; a preset of 0
adds 11, a preset of 4 adds 15.  Lateral completion needs
effort > 100; the down arm finishes at effort > 250.
"""

from core.apply import doapply
from core.events import MessageEvent
from core.objects import OBJECTS, O
from core.occupation import run_occupation
from core.types import (
    DoorMask,
    Item,
    ObjectType,
    TerrainType,
    Tile,
    TrapType,
    you,
)
from conftest import SeqRng, equip, make_hero, make_map, make_world


def _pick_axe(hero_id="player", spe=0):
    return Item(
        id="pick",
        otype=ObjectType.WEAPON,
        name="pick-axe",
        otyp=int(O.PICK_AXE),
        oclass=int(OBJECTS[int(O.PICK_AXE)].oclass),
        carrier=hero_id,
        spe=spe,
    )


def _axe(hero_id="player", spe=0):
    return Item(
        id="axe",
        otype=ObjectType.WEAPON,
        name="axe",
        otyp=int(O.AXE),
        oclass=int(OBJECTS[int(O.AXE)].oclass),
        carrier=hero_id,
        spe=spe,
    )


def _world(hero_pos=(5, 4), walls=()):
    hero = make_hero(pos=hero_pos)
    w = make_world(map=make_map(walls=walls), hero=hero)
    return w


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def test_use_pick_axe_not_wielded_wields_then_digs():
    """C 1101-1109: an unwielded pick-axe is wielded first (a turn
    spent, "You now wield a pick-axe."), and the next apply digs."""
    w = _world()
    pick = _pick_axe()
    w.items[pick.id] = pick
    pick.carrier = "player"
    events, spent = doapply(w, "player", pick.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You now wield pick-axe."]
    from core.objects import W_WEP

    assert pick.owornmask & W_WEP  # setuwep marks the wielded slot


def test_use_pick_axe_lateral_wall_start_then_ticks_to_opening():
    """C 1275-1312 + 440-501: a lateral dig at a wall starts an
    occupation ("You start digging."), ticks accumulate effort, and
    at effort > 100 the wall becomes a DOOR with D_NODOOR
    ("You make an opening in the wall.").  A VWALL tile is the
    IS_WALL arm; a STONE tile takes the rock arm (CORR) instead."""
    w = _world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.VWALL)
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    events, spent = doapply(w, "player", pick.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You start digging."]
    assert w.occupation is not None
    # tick 10 times at rn2(5) preset 4: effort += 15 each = 150 > 100
    events = []
    for _ in range(10):
        events = run_occupation(w, SeqRng(4))
        if w.occupation is None:
            break
    assert w.map.tiles[4][6].typ == TerrainType.DOOR
    assert w.map.tiles[4][6].door_mask == DoorMask(0)  # D_NODOOR
    assert "You make an opening in the wall." in _texts(events)
    assert w.occupation is None  # done


def test_use_pick_axe_lateral_first_swing_message():
    """C 561-565: the first tick (effort <= 100) prints "You hit
    the rock with all your might." once (gd.did_dig_msg)."""
    w = _world(walls=[(6, 4)])
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    doapply(w, "player", pick.id, 1, 0, SeqRng())
    events = run_occupation(w, SeqRng(4))
    assert _texts(events) == ["You hit the rock with all your might."]
    # second tick: no repeat (did_dig_msg set)
    events = run_occupation(w, SeqRng(4))
    assert events == []


def test_use_pick_axe_down_dig_pit_only():
    """C 1336-1356 + 369-437: a self (0, 0) apply starts a downward
    dig; at effort > 250 (or a HOLE trap) `dighole(FALSE, FALSE)`
    finishes and the digging context zeroes."""
    w = _world()
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    events, spent = doapply(w, "player", pick.id, 0, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You start digging downward."]
    assert you(w.hero).digging.down is True
    # C 369-437: effort > 50 with no trap yet makes a pit via
    # dighole(TRUE, ...), then the occupation ends (return 0).
    events = []
    for _ in range(20):
        events = run_occupation(w, SeqRng(4))
        if w.occupation is None:
            break
    # the pit is made by the first tick that pushes effort past 50
    assert any(t.trap_type == TrapType.PIT for t in w.traps.values())
    assert w.occupation is None  # the occupation ended (C: return 0)


def test_use_pick_axe_down_dig_axe_scratches():
    """C 1328-1335: an axe with no trap under the hero merely
    scratches the surface."""
    w = _world()
    axe = _axe()
    equip(w, w.hero, axe, wield=True)
    events, spent = doapply(w, "player", axe.id, 0, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["axe merely scratches the surface."]


def test_use_pick_axe_lateral_stone_becomes_corr():
    """C 465-487: a STONE square takes the rock arm -- at effort
    > 100 it becomes CORR ("You succeed in cutting away some
    rock."), not a DOOR (that is the IS_WALL arm)."""
    w = _world(walls=[(6, 4)])
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    doapply(w, "player", pick.id, 1, 0, SeqRng())
    events = []
    for _ in range(10):
        events = run_occupation(w, SeqRng(4))
        if w.occupation is None:
            break
    assert w.map.tiles[4][6].typ == TerrainType.CORR
    assert "You succeed in cutting away some rock." in _texts(events)


def test_use_pick_axe_undiggable_tree_with_pick():
    """C 1229-1230: a pick against a tree answers "You need an axe
    to cut down a tree." and starts no occupation."""
    w = _world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.TREE)
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    events, spent = doapply(w, "player", pick.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You need an axe to cut down a tree."]
    assert w.occupation is None


def test_use_pick_axe_axe_cuts_tree():
    """C 477-483: an axe digs a tree; at effort > 100 the tree
    becomes ROOM ("You cut down the tree.")."""
    w = _world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.TREE)
    axe = _axe()
    equip(w, w.hero, axe, wield=True)
    events, spent = doapply(w, "player", axe.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You start cutting the tree."]
    events = []
    for _ in range(10):
        events = run_occupation(w, SeqRng(4))
        if w.occupation is None:
            break
    assert w.map.tiles[4][6].typ == TerrainType.ROOM
    assert "You cut down the tree." in _texts(events)


def test_use_pick_axe_out_of_bounds_clash():
    """C 1196-1200: a lateral target outside the map answers
    "Clash!" and spends the turn."""
    w = _world(hero_pos=(0, 4))
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    events, spent = doapply(w, "player", pick.id, -1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["Clash!"]


def test_dig_occupation_guard_stops_when_weapon_lost():
    """C 311-315: the occupation returns 0 (done) when the wielded
    item is no longer a pick/axe (e.g. the nymph stole it)."""
    w = _world(walls=[(6, 4)])
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    doapply(w, "player", pick.id, 1, 0, SeqRng())
    assert w.occupation is not None
    # remove the pick from the world (the nymph stole it)
    w.items.pop(pick.id)
    run_occupation(w, SeqRng(4))
    assert w.occupation is None


def test_use_pick_axe_continue_same_target():
    """C 1306-1310: a second apply on the same square continues
    the dig ("You continue digging.") without resetting effort."""
    w = _world(walls=[(6, 4)])
    pick = _pick_axe()
    equip(w, w.hero, pick, wield=True)
    doapply(w, "player", pick.id, 1, 0, SeqRng())
    run_occupation(w, SeqRng(4))  # effort 15
    assert you(w.hero).digging.effort == 15  # the tick accumulated
    events, spent = doapply(w, "player", pick.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You continue digging."]
    assert you(w.hero).digging.effort == 15  # not reset
