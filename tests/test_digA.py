"""PLAN-APPLY phase A pins: core/dig.py's hole machine.

`dig_typ`, `dig_check`, `digcheck_fail_message`, `dighole`,
`digactualhole`, `holetime`, `fillholetyp` -- the dig.c 167-1024
core.  The `dig()` occupation and `use_pick_axe` are phase B.
"""

from core import dig
from core.events import MessageEvent
from core.objects import OBJECTS, O
from core.rules import run_effects
from core.types import (
    Item,
    ObjectType,
    TerrainType,
    Tile,
    Trap,
    TrapType,
    you,
)
from conftest import SeqRng, make_hero, make_map, make_world


def _hero_world(hero_pos=(5, 4), walls=()):
    hero = make_hero(pos=hero_pos)
    w = make_world(map=make_map(walls=walls), hero=hero)
    return w


def _pick_axe(hero_id="player"):
    return Item(
        id="pick",
        otype=ObjectType.WEAPON,
        name="pick-axe",
        otyp=int(O.PICK_AXE),
        oclass=int(OBJECTS[int(O.PICK_AXE)].oclass),
        carrier=hero_id,
    )


def _axe(hero_id="player"):
    return Item(
        id="axe",
        otype=ObjectType.WEAPON,
        name="axe",
        otyp=int(O.AXE),
        oclass=int(OBJECTS[int(O.AXE)].oclass),
        carrier=hero_id,
    )


def test_dig_typ_pick_undiggable_for_non_pick():
    w = _hero_world()
    dagger = Item(
        id="dagger",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(O.DAGGER),
        oclass=4,
        carrier="player",
    )
    assert dig.dig_typ(dagger, w, (6, 4)) == dig.DIGTYP_UNDIGGABLE


def test_dig_typ_pick_into_wall_is_rock():
    w = _hero_world(walls=[(6, 4)])
    pick = _pick_axe()
    assert dig.dig_typ(pick, w, (6, 4)) == dig.DIGTYP_ROCK


def test_dig_typ_axe_vs_tree():
    w = _hero_world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.TREE)
    axe = _axe()
    assert dig.dig_typ(axe, w, (6, 4)) == dig.DIGTYP_TREE
    # a pick against a tree is UNDIGGABLE (C 187)
    assert dig.dig_typ(_pick_axe(), w, (6, 4)) == dig.DIGTYP_UNDIGGABLE


def test_dig_check_throne_and_axe_verb():
    w = _hero_world()
    w.map.tiles[4][6] = Tile(typ=TerrainType.THRONE)
    assert dig.dig_check(w, (6, 4), madeby="you") == dig.DIGCHECK_FAIL_THRONE
    # BY_OBJECT may dig a throne (C 218)
    assert dig.dig_check(w, (6, 4), madeby="object") == dig.DIGCHECK_PASSED
    # the fail message for the throne
    ev = dig.digcheck_fail_message(
        w, dig.DIGCHECK_FAIL_THRONE, madeby="you", pos=(6, 4)
    )
    assert ev == [MessageEvent("The throne is too hard to break apart.")]


def test_dig_check_hardfloor_pitonly():
    w = _hero_world()
    w.map.flags.hardfloor = True
    # no trap: PASSED_PITONLY
    assert dig.dig_check(w, (5, 4), madeby="you") == dig.DIGCHECK_PASSED_PITONLY
    # a non-pit trap: PASSED_DESTROY_TRAP
    w.traps["t1"] = Trap(id="t1", trap_type=TrapType.BEAR_TRAP, pos=(5, 4))
    assert dig.dig_check(w, (5, 4), madeby="you") == dig.DIGCHECK_PASSED_DESTROY_TRAP
    # a pit trap: FAIL_CANTDIG
    w.traps["t1"].trap_type = TrapType.PIT
    assert dig.dig_check(w, (5, 4), madeby="you") == dig.DIGCHECK_FAIL_CANTDIG


def test_dighole_magical_trap_blast():
    # hero at 30 hp: the blast is 20 + d(3,6); presets (2,3,4) give
    # 20 + 9 = 29, leaving the hero at 1 hp -- an off-by-one dam (+1)
    # kills him, so the pin observes the die boundary.
    hero = make_hero(pos=(5, 4), hp=30)
    w = make_world(map=make_map(), hero=hero)
    trap = Trap(id="mt", trap_type=TrapType.MAGIC_TRAP, pos=hero.pos)
    w.traps["mt"] = trap
    gen = dig.dighole(w, False, False, cc=hero.pos, rng=SeqRng(2, 3, 4))
    result, events = run_effects(w, gen, SeqRng(2, 3, 4))
    assert result is False  # the blast arm returns FALSE (C 921)
    assert "mt" not in w.traps  # deltrap ran
    assert hero.hp == 1


def test_dighole_pool_slosh_no_draw():
    w = _hero_world()
    w.map.tiles[4][5] = Tile(typ=TerrainType.POOL)
    gen = dig.dighole(w, False, False, cc=(5, 4), rng=SeqRng())
    result, events = run_effects(w, gen, SeqRng())
    assert result is False
    assert any("sloshes furiously" in str(e) for e in events)


def test_dighole_floor_makes_hole():
    w = _hero_world()
    # dig on a plain floor square: fillholetyp answers ROOM (no
    # neighbours), then digactualhole(HOLE) makes a hole trap
    gen = dig.dighole(w, False, False, cc=w.hero.pos, rng=SeqRng())
    result, events = run_effects(w, gen, SeqRng())
    assert result is True
    assert any(t.trap_type == TrapType.HOLE for t in w.traps.values())


def test_dighole_pit_only_makes_pit():
    w = _hero_world()
    hero = w.hero
    gen = dig.dighole(w, True, False, cc=hero.pos, rng=SeqRng())
    result, events = run_effects(w, gen, SeqRng())
    assert result is True
    assert any(t.trap_type == TrapType.PIT for t in w.traps.values())


def test_digactualhole_adjacent_message():
    w = _hero_world()
    gen = dig.digactualhole(w, (6, 4), "you", TrapType.PIT, rng=SeqRng())
    result, events = run_effects(w, gen, SeqRng())
    assert result is True
    assert any("You dig an adjacent pit." in str(e) for e in events)


def test_fillholetyp_lava_wins_only_on_rn2():
    w = _hero_world()
    # hero at (5,4); lava at (6,4) and (5,3): lava_cnt=2
    w.map.tiles[4][6] = Tile(typ=TerrainType.LAVAPOOL)
    w.map.tiles[3][5] = Tile(typ=TerrainType.LAVAPOOL)
    # rn2(lava_cnt+1) = rn2(3) over randint(0, lava_cnt): a
    # width-aware rng (preset % (b - a + 1) + a) makes the width
    # observable -- preset 2 is truthy at width 3 (2 % 3 == 2,
    # lava wins) but falsy at width 2 (2 % 2 == 0, falls through
    # to ROOM), so the pin catches a lava_cnt-1 width mutation.

    class WidthRng:
        def __init__(self, *values):
            self._values = list(values)

        def randint(self, a, b):
            return a + (self._values.pop(0) % (b - a + 1))

    assert (
        dig.fillholetyp(w, (5, 4), False, WidthRng(2)) == TerrainType.LAVAPOOL
    )
    assert dig.fillholetyp(w, (5, 4), False, WidthRng(0)) == TerrainType.ROOM


def test_holetime_no_digging():
    w = _hero_world()
    assert dig.holetime(w) == -1
    # digging set but not in a shop: still -1
    you(w.hero).digging.pos = (5, 4)
    you(w.hero).digging.effort = 100
    assert dig.holetime(w) == -1
    # in a shop: (250 - 100) // 20 = 7
    w.hero.in_shop = 3
    assert dig.holetime(w) == 7


def test_trap_predicates():
    assert dig.is_pit(TrapType.PIT) and dig.is_pit(TrapType.SPIKED_PIT)
    assert not dig.is_pit(TrapType.HOLE)
    assert dig.is_hole(TrapType.HOLE) and dig.is_hole(TrapType.TRAPDOOR)
    assert dig.undestroyable_trap(TrapType.MAGIC_PORTAL)
    assert dig.undestroyable_trap(TrapType.VIBRATING_SQUARE)
    assert not dig.undestroyable_trap(TrapType.PIT)
    assert dig.is_magical_trap(TrapType.POLY_TRAP)
    assert dig.is_magical_trap(TrapType.MAGIC_TRAP)
    assert not dig.is_magical_trap(TrapType.PIT)


def test_digcheck_fail_message_passing_is_empty():
    w = _hero_world()
    assert dig.digcheck_fail_message(w, dig.DIGCHECK_PASSED, "you", (5, 4)) == []
    assert (
        dig.digcheck_fail_message(
            w, dig.DIGCHECK_PASSED_PITONLY, "you", (5, 4)
        )
        == []
    )
