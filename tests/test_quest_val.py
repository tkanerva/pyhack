"""PLAN-SPLEV phase 7, §6 row 12: the Valkyrie's quest levels.

The pins for ``dat/Val-strt.lua`` / ``Val-loca.lua`` / ``Val-goal.lua``
(``core/levels/valstrt.py`` / ``valloca.py`` / ``valgoal.py``) and the
two fillers ``Val-fila.lua`` / ``Val-filb.lua``
(``valfila.py`` / ``valfilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the ice-pool
machinery (the thirteen random seeds + the three grows + the lava ring
/ pool writes), the Norn + the inventory callback + the treasure chest,
the ``replace_terrain`` clearing + the two drawbridges + the Orb of
Fate, the traps, the object / monster counts and the 'a' (ANT class) /
'H' (GIANT class) rows.

Every fragment origin is MEASURED (the Wave-178 probe): Val-strt (3,1)
(the 76x20 fragment), Val-loca (21,5) (the 40x13 fragment -- the
EVEN-ystart odd-bump), Val-goal (23,3) (the 35x17 fragment).  The
coordinate pins DERIVE from the actual frame rectangle (the
Wave-158 rule); all programs read the PROGRAM-ONLY shape
(``<mod>.build(des)`` directly, the Wave-167 rule).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.levels import LEVELS, build_level
from core.levels import (
    valfila,
    valfilb,
    valgoal,
    valloca,
    valstrt,
)  # noqa: F401  (the registry pin)
from core.monst_defs import MonsterClass
from core.objects import ObjType
from core.types import (
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the fragment origins: MEASURED (the Wave-178 probe).
_ORIGIN_STRT = (3, 1)
_ORIGIN_LOCA = (21, 5)
_ORIGIN_GOAL = (23, 3)

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the object ids, MEASURED through the port's tables (the probe):
_CRYSTAL_BALL_OTYP = int(ObjType.CRYSTAL_BALL)
_BANDED_MAIL_OTYP = int(ObjType.BANDED_MAIL)
_LONG_SWORD_OTYP = int(ObjType.LONG_SWORD)
_CHEST_OTYP = 215  # the chest otyp (the Wave-177 samstrt measurement)


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _build(mod, seed: bytes = _SEED):
    """Build the program on a seeded Rng (the Wave-167 shape)."""
    w = _stone_world()
    rng: Any = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    mod.build(des)
    return w, des


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _items(w):
    return [it for it in w.items.values() if it.carrier is None and it.pos is not None]


def _class_mons(w, cls: MonsterClass):
    return [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(cls)]


def _lua_rows(name: str):
    text = (TMP / name).read_text(encoding="utf-8")
    m = re.search(r"des\.map\(\[\[(.*?)\]\]\)", text, re.S)
    assert m is not None, f"no map in {name}"
    body = m.group(1)
    # C's mapfrag_fromstr counts the leading newline as an empty line;
    # the port's literals drop it (the Wave-156 rule).
    assert body.startswith("\n")
    return body[1:].split("\n")[:-1]


# ------------------------------------------------------------
# the registry + the fragments
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Val-strt", "Val-loca", "Val-fila", "Val-filb", "Val-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [
        (valstrt, "Val-strt.lua"),
        (valloca, "Val-loca.lua"),
        (valgoal, "Val-goal.lua"),
    ],
)
@pytest.mark.skipif(
    not (TMP / "Val-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 178."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are the fragment's own width padding, so the comparison
    strips them; a DROPPED ROW or a WRONG WIDTH is the bug class this
    pin exists for)."""
    lua = _lua_rows(name)
    port = mod._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"ROW{i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts)


@pytest.mark.parametrize(
    "mod,origin,size",
    [
        (valstrt, _ORIGIN_STRT, (76, 20)),
        (valloca, _ORIGIN_LOCA, (40, 13)),
        (valgoal, _ORIGIN_GOAL, (35, 17)),
    ],
    ids=["strt", "loca", "goal"],
)
def test_fragment_origin(mod, origin, size):
    """The three fragment origins, MEASURED (the probe)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == origin
    assert (des.frame.xsize, des.frame.ysize) == size


# ------------------------------------------------------------
# Val-strt: the ice pools, the Norn, the siege
# ------------------------------------------------------------


def test_strt_ice_pool_machinery():
    """The ice-pool machinery (dat/Val-strt.lua 16-28): the thirteen
    ``pools:set()`` calls each draw ONE random ANY_LOC square (two
    rn2 draws through get_location_coord -- the Wave-187 lesson), the
    three ``selection.grow(selection.set(selection.new()), dir)``
    seeds each make a NEW random-point selection and grow it one
    square (the ``random`` one draws random_wdir's rn2(4) first); the
    "P" ring is ``pools:clone():grow("all")``, the "L" write covers
    the seeds themselves.  The fragment then overwrites whatever
    falls inside its 76x20 box, so the surviving shape is the
    MEASURED ``probe``-seed one: 15 LAVAPOOL squares (the pin list),
    103 POOL ring squares and 1232 ICE squares."""
    w, _des = _build(valstrt)
    lavas = sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.LAVAPOOL
    )
    assert lavas == [
        (5, 13),
        (11, 5),
        (16, 17),
        (28, 19),
        (29, 19),
        (31, 18),
        (37, 3),
        (47, 0),
        (50, 13),
        (52, 7),
        (53, 15),
        (76, 12),
        (77, 5),
        (77, 16),
        (77, 17),
    ]
    pool = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.POOL
    )
    assert pool == 103
    ice = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ICE
    )
    assert ice == 1232


def test_strt_lregion_fountain_and_doors():
    """The branch levregion (the MEASURED absolute corner (69,18)),
    the fountain at fragment (53,2) -> absolute (56,3) and the two
    locked door rows: BOTH squares are DOOR squares of the fragment's
    keep wall and BOTH carry the LOCKED bit (the measured door_mask
    is exactly LOCKED -- the sel_set_door write lands on the two
    fragment door squares; the Wave-176 door-row lesson's clean
    case)."""
    w, _des = _build(valstrt)
    branch = [r for r in w.map.lregions if r.rtype == int(LevelRegionType.LR_BRANCH)]
    assert len(branch) == 1
    assert branch[0].inarea == (69, 18, 69, 18)
    assert branch[0].in_islev is False
    fnt = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.FOUNTAIN
    ]
    assert fnt == [(56, 3)]
    from core.types import DoorMask

    for pos in ((29, 11), (46, 11)):
        t = w.map.tile_at(pos)
        assert t.typ == TerrainType.DOOR
        assert t.door_mask & DoorMask.LOCKED


def test_strt_norn_and_warriors():
    """The Norn at fragment (35,10) -> absolute (38,11), carrying the
    banded mail (spe 5) + the long sword (spe 4) through the
    inventory callback, with the treasure CHEST on the adjacent
    fragment (36,10) square; the eight warrior guards (C's mons[] row
    381 -- a S_HUMAN species named "warrior") at their pinned squares
    (the audience chamber's x 27 / 42 columns -> absolute 30 / 45)."""
    w, _des = _build(valstrt)
    norn = [m for m in _mons(w) if m.name == "Norn"]
    assert len(norn) == 1
    assert norn[0].pos == (38, 11)
    inv = {i.otyp: i for i in norn[0].inventory}
    assert inv[_BANDED_MAIL_OTYP].spe == 5
    assert inv[_LONG_SWORD_OTYP].spe == 4
    chests = [it for it in _items(w) if it.otyp == _CHEST_OTYP]
    assert len(chests) == 1
    assert chests[0].pos == (39, 11)
    warriors = sorted(m.pos for m in _mons(w) if m.name == "warrior")
    assert warriors == [
        (30, 9),
        (30, 10),
        (30, 12),
        (30, 13),
        (45, 9),
        (45, 10),
        (45, 12),
        (45, 13),
    ]
    assert all(m.inventory for m in _mons(w) if m.name == "warrior")


def test_strt_siege_and_traps():
    """The twelve-row siege (the ten fire ants at their pinned squares
    + the two positional ``peaceful=0`` fire giants), the six random
    fire traps, the lit region's seeded 1521 lit squares and the
    whole-fragment non_diggable wall (the 18x7 area -> 126 squares)."""
    w, _des = _build(valstrt)
    ants = sorted(m.pos for m in _mons(w) if m.name == "fire ant")
    assert ants == [
        (7, 13),
        (11, 9),
        (17, 5),
        (20, 12),
        (27, 11),
        (48, 11),
        (57, 3),
        (58, 8),
        (61, 15),
        (66, 18),
    ]
    giants = sorted(m.pos for m in _mons(w) if m.name == "fire giant")
    assert giants == [(13, 17), (21, 2)]
    assert all(
        not m.mpeaceful for m in _mons(w) if m.name in ("fire ant", "fire giant")
    )
    assert len(_mons(w)) == 21
    assert len(w.traps) == 6
    assert all(t.trap_type == TrapType.FIRE_TRAP for t in w.traps.values())
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1521
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 126


# ------------------------------------------------------------
# Val-loca: the stairs, the crowd
# ------------------------------------------------------------


def test_loca_stairs():
    """The pinned stairs: fragment (48,14) -> absolute (69,19) and
    (20,6) -> (41,11) (the (21,5) frame -- the off-map up stair's
    clamped landing)."""
    w, _des = _build(valloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (69, 19)
    assert down[0].pos == (41, 11)


def test_loca_objects_traps():
    """The fifteen random objects at their SEEDED squares + the six
    traps (four fire + two random)."""
    w, _des = _build(valloca)
    items = _items(w)
    assert len(items) == 15
    assert sorted(it.pos for it in items) == [
        (25, 5),
        (28, 11),
        (32, 13),
        (35, 13),
        (36, 9),
        (38, 7),
        (38, 7),
        (38, 12),
        (41, 7),
        (42, 14),
        (47, 8),
        (48, 14),
        (50, 11),
        (52, 10),
        (57, 9),
    ]
    assert len(w.traps) == 6
    fires = [t for t in w.traps.values() if t.trap_type == TrapType.FIRE_TRAP]
    assert len(fires) == 4


def test_loca_crowd():
    """The twenty-six-monster crowd: the fire ants at their pinned
    squares (16 of the 17 rows placed -- one random placement found
    every square taken and C's makemon answers NULL for an occupied
    square), the two ``{class="H"}`` rows (the SEEDED draws land on a
    stone giant + an ettin -- BOTH GIANT class), the ``"a"`` row
    (the SEEDED giant ant -- ANT class) and the seven ``peaceful=0``
    fire giants at their seeded squares.  The Wave-185 fix restored
    the dat's seven fire-giant rows (the port had nine)."""
    w, _des = _build(valloca)
    assert len(_mons(w)) == 26
    ants = sorted(m.pos for m in _mons(w) if m.name == "fire ant")
    assert ants == [
        (21, 8),
        (21, 11),
        (27, 14),
        (29, 15),
        (30, 15),
        (33, 14),
        (33, 15),
        (36, 15),
        (37, 9),
        (40, 7),
        (44, 12),
        (45, 7),
        (46, 15),
        (49, 13),
        (52, 9),
        (52, 10),
    ]
    giants = _class_mons(w, MonsterClass.GIANT)
    assert len(giants) == 9  # the seven fire giants + the two 'H' rows
    assert sorted(m.name for m in giants) == ["ettin"] + ["fire giant"] * 7 + [
        "stone giant",
    ]
    antclass = _class_mons(w, MonsterClass.ANT)
    assert sorted(m.name for m in antclass) == ["fire ant"] * 16 + ["giant ant"]
    assert all(not m.mpeaceful for m in giants)


def test_loca_nondiggable_and_lit():
    """The whole-fragment non_diggable wall (40x13 = 520 squares) +
    the lit region row's seeded 1659 lit squares (the mkmap fill's
    own lighting -- the ``lit=1`` init)."""
    w, _des = _build(valloca)
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 520
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1659


# ------------------------------------------------------------
# Val-goal: the clearing, the drawbridges, the orb, the crowd
# ------------------------------------------------------------


def test_goal_replace_terrain_and_stair():
    """The ``replace_terrain`` clearing (the off-map up stair's room:
    the region's LAVAPOOL squares each roll ``rn2(100) < 50`` and
    become ROOM) + the up stair at fragment (45,10) -> absolute
    (68,13) -- the SEEDED clearing differs between the two seeds (the
    position lists move; the seed b"probe" / b"a" pins are the
    two-seed guard against the constant-clearing mutation)."""
    for seed, room in (
        (_SEED, 26),
        (b"a", 19),
    ):
        w, _des = _build(valgoal, seed)
        up = [s for s in w.stairs if s.up]
        assert len(up) == 1
        assert up[0].pos == (68, 13)
        rooms = [
            (x, y)
            for y in range(10, 15)
            for x in range(65, 72)
            if w.map.tile_at((x, y)).typ == TerrainType.ROOM
        ]
        assert len(rooms) == room, str(seed)


def test_goal_drawbridges():
    """The two drawbridge rows: the northern (17,2) -> absolute
    (40,5) dir south (the wall square one step SOUTH) and the
    southern (17,14) -> (40,17) dir north (one step NORTH, the DOOR
    square of the open state).  The states are SEEDED: seed b"probe"
    rolls BOTH bridges CLOSED (DRAWBRIDGE_UP x2), seed b"a" rolls the
    southern one OPEN and the northern one CLOSED -- the Wave-185
    init fix (the solidfill's own rn2(2) draw) moved the stream."""
    w, _des = _build(valgoal)
    down = sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.DRAWBRIDGE_DOWN
    )
    assert down == []
    up = sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.DRAWBRIDGE_UP
    )
    assert up == [(40, 5), (40, 17)]
    w, _des = _build(valgoal, b"a")
    down = sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.DRAWBRIDGE_DOWN
    )
    assert down == [(40, 17)]
    up = sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.DRAWBRIDGE_UP
    )
    assert up == [(40, 5)]


def test_goal_orb_and_surtur():
    """The Orb of Fate (a blessed +5 crystal ball, otyp 231 -- the
    oname standing skip) at fragment (17,8) -> absolute (40,11) with
    Lord Surtur on the SAME square."""
    w, _des = _build(valgoal)
    orb = [it for it in _items(w) if it.otyp == _CRYSTAL_BALL_OTYP]
    assert len(orb) == 1
    assert orb[0].pos == (40, 11)
    assert orb[0].blessed and not orb[0].cursed
    assert orb[0].spe == 5
    sur = [m for m in _mons(w) if m.name == "Lord Surtur"]
    assert len(sur) == 1
    assert sur[0].pos == (40, 11)
    assert not sur[0].mpeaceful
    assert len(_items(w)) == 15


def test_goal_traps():
    """The two pinned bear traps at fragment (13,8) / (21,8) ->
    absolute (36,11) / (44,11) (the random traps may roll MORE board
    traps -- the Wave-175 lesson: pin the PINNED squares) + the four
    fire + the random board / trap rows = nine traps; the SEEDED random
    draws rolled ONE MORE fire trap (five fire total -- the Wave-175
    "a random draw can land on any class member" lesson) and one
    landmine."""
    w, _des = _build(valgoal)
    for pos in ((36, 11), (44, 11)):
        boards = [t for t in w.traps.values() if t.pos == pos]
        assert len(boards) == 1
        assert boards[0].trap_type.name == "SQKY_BOARD"
    assert len(w.traps) == 9
    assert len([t for t in w.traps.values() if t.trap_type == TrapType.FIRE_TRAP]) == 4


def test_goal_crowd():
    """The twenty-monster crowd: Lord Surtur, the four fire ants at
    their seeded squares, the two ``"a"`` rows (the SEEDED draws land
    on a giant ant + a killer bee -- BOTH ANT class), the ten
    positional ``peaceful=0`` fire giants at the x 10 / 24 columns
    (-> absolute 33 / 47, the y 6..10 rows -> 9..13) + the two random
    ones and the closing ``{class="H"}`` row (the SEEDED stone giant).
    The Wave-185 fix restored the dat's four fire-ant rows (the port
    had five).  Wave 261 re-grounded: the mkobj genesis roll (C
    886-887) shifted the seeded draws -- the MEASURED ant squares are
    the new ones.
    """
    w, _des = _build(valgoal)
    assert len(_mons(w)) == 20
    ants = sorted(m.pos for m in _mons(w) if m.name == "fire ant")
    assert ants == [(40, 10), (43, 12), (53, 8), (55, 9)]
    giants = sorted(m.pos for m in _mons(w) if m.name == "fire giant")
    assert giants == [
        (33, 9),
        (33, 10),
        (33, 11),
        (33, 12),
        (33, 13),
        (36, 11),
        (41, 7),
        (47, 9),
        (47, 10),
        (47, 11),
        (47, 12),
        (47, 13),
    ]
    giantclass = _class_mons(w, MonsterClass.GIANT)
    # 12 fire giants + the 'H' row's stone giant + Lord Surtur himself
    # (a GIANT-class species -- the mlet count sees him too).
    assert len(giantclass) == 14
    assert "stone giant" in [m.name for m in giantclass]
    antclass = _class_mons(w, MonsterClass.ANT)
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws:
    # the 'a' rows now land on two giant ants)
    assert sorted(m.name for m in antclass) == [
        "fire ant",
        "fire ant",
        "fire ant",
        "fire ant",
        "giant ant",
        "giant ant",
    ]


def test_goal_nondiggable_and_lit():
    """The whole-fragment non_diggable wall (35x17 = 595 squares) +
    the lit region row's seeded 1659 lit squares."""
    w, _des = _build(valgoal)
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 595
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1659


# ------------------------------------------------------------
# the two fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Val-fila: the mines double-init shape (the first solidfill
    dropped with a note), the coordinate-less stairs, the nine random
    objects, the seven traps, the seven-monster crowd (the five fire
    ants + the ``"a"`` row's SEEDED giant ant + one ``peaceful=0``
    fire giant) and the LIT level (the ``lit=1`` init)."""
    w, _des = _build(valfila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 7
    assert len(_items(w)) == 9
    mons = _mons(w)
    assert len(mons) == 7
    assert len([m for m in mons if m.name == "fire ant"]) == 5
    assert len([m for m in mons if m.name == "fire giant"]) == 1
    antclass = _class_mons(w, MonsterClass.ANT)
    assert sorted(m.name for m in antclass) == ["fire ant"] * 5 + ["giant ant"]
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1659


def test_filb_shape():
    """Val-filb: the mines double-init shape, the coordinate-less
    stairs, the eleven random objects, the seven traps (five fire +
    two random) and the seven-monster crowd (the three fire ants +
    the ``"a"`` row's SEEDED giant ant + three ``peaceful=0`` fire
    giants)."""
    w, _des = _build(valfilb)
    assert len(w.stairs) == 2
    assert len(w.traps) == 7
    assert len([t for t in w.traps.values() if t.trap_type == TrapType.FIRE_TRAP]) == 5
    assert len(_items(w)) == 11
    mons = _mons(w)
    assert len(mons) == 7
    assert len([m for m in mons if m.name == "fire ant"]) == 3
    assert len([m for m in mons if m.name == "fire giant"]) == 3
    antclass = _class_mons(w, MonsterClass.ANT)
    assert sorted(m.name for m in antclass) == ["fire ant"] * 3 + ["giant ant"]
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1659


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Val-strt", "Val-loca", "Val-fila", "Val-filb", "Val-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
