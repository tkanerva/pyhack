"""PLAN-SPLEV phase 7, §6 row 12: the Rogue's quest levels.

The pins for ``dat/Rog-strt.lua`` / ``Rog-loca.lua`` / ``Rog-goal.lua``
(``core/levels/rogstrt.py`` / ``rogloca.py`` / ``roggoal.py``) and the
two room fillers ``Rog-fila.lua`` / ``Rog-filb.lua``
(``rogfila.py`` / ``rogfilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the shuffled
exit squares, the streets floodfill picks, the doors, the quest leader
+ the inventory callback + the treasure chest, the stair-up levregion
(the ``region_islev`` quirk), the Master Key of Thievery + the
chameleon tin, the traps, the object / monster counts, the 'l' / 'N'
class-glyph rows, and the two fillers' six-room shape.

Every fragment origin is MEASURED (the Wave-176 probe): all three
76x21 fragments centre at **(3,0)** (the same harness measures the
Mon-loca fragment at (3,0) too -- the Wave-175 harness note).  The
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
    rogfila,
    rogfilb,
    roggoal,
    rogloca,
    rogstrt,
)  # noqa: F401  (the registry pin)
from core.monst import MonsterClass
from core.objects import ObjType
from core.types import (
    DoorMask,
    LevelRegionType,
    Map,
    RoomType,
    TerrainType,
    Tile,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the fragment origin: MEASURED (the Wave-176 probe) for all three.
_ORIGIN = (3, 0)

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the object ids, MEASURED through the port's tables (the probe):
_MASTER_KEY_OTYP = 221
_TIN_OTYP = 296
_CHEST_OTYP = 215
_CHAMELEON_PM = 327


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
    "name", ["Rog-strt", "Rog-loca", "Rog-fila", "Rog-filb", "Rog-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(rogstrt, "Rog-strt.lua"), (rogloca, "Rog-loca.lua"), (roggoal, "Rog-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Rog-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 176."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are the fragment's own width padding, so the comparison
    strips them; a DROPPED ROW or a WRONG WIDTH is the bug class this
    pin exists for).  Rog-loca's rows 4..7 / 9..10 carry ONE trailing
    space each and Rog-goal's rows 5..8 / 17..18 ONE -- the ljust
    re-padding keeps them (the Wave-169 padded-fragment lesson)."""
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
    "mod", [rogstrt, rogloca, roggoal], ids=["strt", "loca", "goal"]
)
def test_fragment_origin(mod):
    """The three fragment origins, MEASURED: all three 76x21 fragments
    centre at (3,0) (the probe)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGIN


def test_fragment_sizes():
    """All three fragments are 76 wide, 21 tall."""
    for mod in (rogstrt, rogloca, roggoal):
        _w, des = _build(mod)
        assert (des.frame.xsize, des.frame.ysize) == (76, 21)


# ------------------------------------------------------------
# Rog-strt: the shuffled exits, the leader, the siege, the streets
# ------------------------------------------------------------


def test_strt_shuffled_exits():
    """The shuffled exit squares: seed b"probe" lands the down stair
    at place[0] = the shuffled FIRST square -> absolute (36,0) (the
    dat's (33,0) + the (3,0) frame), with the three mimic guards on
    the other three squares (giant (28,20) = (25,20), large (78,5) =
    (75,5), small (3,12) = (0,12)) -- the EXACT seeded shuffle (a
    constant-pick mutation moves all four)."""
    w, _des = _build(rogstrt)
    down = [s for s in w.stairs if not s.up]
    assert len(down) == 1
    assert down[0].pos == (36, 0)
    mimics = {m.name: m.pos for m in _mons(w) if m.name.endswith("mimic")}
    assert mimics == {
        "giant mimic": (28, 20),
        "large mimic": (78, 5),
        "small mimic": (3, 12),
    }


def test_strt_lregion_and_portal():
    """The branch levregion at fragment (19,9) -> absolute (22,9)."""
    _w, des = _build(rogstrt)
    branch = [r for r in des.map.lregions if r.rtype == int(LevelRegionType.LR_BRANCH)]
    assert len(branch) == 1
    assert branch[0].inarea == (22, 9, 22, 9)
    assert branch[0].in_islev is False


def test_strt_doors():
    """The fourteen locked doors (the pin is the mask count -- every
    locked square carries the LOCKED bit) and a closed-door pair:
    fragment (52,1) -> absolute (55,1) + (23,14) -> (26,14) (the
    dat's DUPLICATE row lands on the same square twice -- C runs
    both)."""
    w, _des = _build(rogstrt)
    locked = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).door_mask & DoorMask.LOCKED
    )
    assert locked == 14
    for x, y in ((55, 1), (26, 14)):
        tile = w.map.tile_at((x, y))
        assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR), (x, y, tile.typ)
        assert tile.door_mask & DoorMask.CLOSED, (x, y, tile.door_mask)
    # the door-SQUARE count is 45, NOT the 46 rows' worth: SEVEN of
    # the dat's 46 door coordinates do not become door squares -- one
    # falls off the map edge ((75,2) -> absolute (78,2), the 76-wide
    # fragment's own last column) and six land on squares that are
    # NOT doors in the fragment (the dat's rows assume the pre-map
    # state; C's sel_set_door just writes what it can).  The
    # door-square count is the pin that catches a dropped door row
    # (the mask-count pin cannot see it -- the Wave-176 masked
    # mutation).
    doors = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )
    assert doors == 45


def test_strt_quest_leader_and_chest():
    """The Master of Thieves at fragment (36,11) -> absolute (39,11),
    carrying the leather armor (spe 5) + the silver dagger (spe 4) +
    the d(2,4)-quantity daggers (the SEEDED quantity 5 at this seed --
    the loop is pinned through the two-seed test below) through the
    inventory callback, with the treasure CHEST on the SAME square."""
    w, _des = _build(rogstrt)
    leader = [m for m in _mons(w) if m.name == "Master of Thieves"]
    assert len(leader) == 1
    assert leader[0].pos == (39, 11)
    inv = {i.otyp: i for i in leader[0].inventory}
    assert inv[int(ObjType.LEATHER_ARMOR)].spe == 5
    # the MEASURED otyps (the probe): silver dagger 37, dagger 34
    assert inv[37].spe == 4
    daggers = [i for i in leader[0].inventory if i.otyp == 34]
    assert len(daggers) == 1
    assert daggers[0].spe == 2
    # Wave 258 re-grounded: the mimic disguise (set_mimic_sym, C
    # makemon.c 1303-1306) now runs for the level's giant / large / small
    # mimic guards, shifting the stream -- the seeded d(2,4) reads 7 here.
    assert daggers[0].quan == 7  # the seeded d(2,4) on the new stream
    chests = [it for it in _items(w) if it.otyp == _CHEST_OTYP]
    assert len(chests) == 1
    assert chests[0].pos == (39, 11)


def test_strt_dagger_quantity_seed_a():
    """The two-seed guard for the ``d(2,4)`` loop (the Wave-173 / 174
    lessons): seed b"a" draws a DIFFERENT quantity than the default
    seed (a constant-quantity mutation cannot move between seeds).
    Wave 258 re-grounded to the new (mimic-disguise-shifted) stream:
    seed b"a" reads 3 here (it read 7 before the shift)."""
    w, _des = _build(rogstrt, b"a")
    leader = [m for m in _mons(w) if m.name == "Master of Thieves"]
    daggers = [i for i in leader[0].inventory if i.otyp == 34]
    # Wave 258 re-grounded (the mimic-disguise draw shift, above): the
    # two-seed guard still proves the d(2,4) loop moves between seeds.
    assert daggers[0].quan == 3


def test_strt_thugs():
    """The nine positional thug guards at their seeded squares
    (fragment x 28..36, y 07..15 -> absolute (31..39, 8..16))."""
    w, _des = _build(rogstrt)
    thugs = sorted(m.pos for m in _mons(w) if m.name == "thug")
    assert thugs == [
        (31, 10),
        (32, 11),
        (33, 9),
        (33, 15),
        (34, 7),
        (34, 13),
        (36, 14),
        (38, 9),
        (39, 13),
    ]


def test_strt_nondiggable():
    """The whole-fragment non_diggable wall: area(0,0,75,20) ->
    absolute (3,0)-(78,20) = 76 * 21 = 1596 squares."""
    w, _des = _build(rogstrt)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    assert len(nd) == 1596


def test_strt_traps_and_lit():
    """Sixteen random traps; the solidfill shell leaves the whole map
    UNLIT (the lit=0 default -- the seeded 0 pins the whole stream's
    lit draws)."""
    w, _des = _build(rogstrt)
    assert len(w.traps) == 16
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 0


def test_strt_siege_and_streets():
    """The four exit sieges (the pinned pairs) + the two wandering
    loops: seed b"probe" runs wander1 = 4 (two nymph + two leprechaun
    picks each) and wander2 = 9 (nine chameleon picks) -- the exact
    seeded position lists are the pin (the removeit chain moves the
    whole list when neutered)."""
    w, _des = _build(rogstrt)
    # the four siege squares (absolute = fragment + (3,0))
    sieges = [
        ("leprechaun", (4, 12)),
        ("water nymph", (5, 12)),
        ("water nymph", (36, 1)),
        ("leprechaun", (36, 2)),
        ("water nymph", (77, 5)),
        ("leprechaun", (77, 4)),
        ("leprechaun", (28, 19)),
        ("water nymph", (28, 18)),
    ]
    by_pos = {(m.name, m.pos): m for m in _mons(w)}
    for ident, pos in sieges:
        assert (ident, pos) in by_pos, (ident, pos)
    lepr = sorted(m.pos for m in _mons(w) if m.name == "leprechaun")
    assert lepr == [
        (4, 12),
        (28, 19),
        (31, 13),
        (33, 17),
        (36, 2),
        (42, 15),
        (71, 6),
        (77, 4),
    ]
    nymphs = sorted(m.pos for m in _mons(w) if m.name == "water nymph")
    assert nymphs == [
        (5, 12),
        (28, 18),
        (36, 1),
        (36, 3),
        (37, 5),
        (55, 15),
        (74, 13),
        (77, 5),
    ]
    cham = sorted(m.pos for m in _mons(w) if m.name == "chameleon")
    assert cham == [
        (11, 12),
        (12, 12),
        (27, 15),
        (47, 16),
        (54, 1),
        (65, 14),
        (68, 16),
    ]


# ------------------------------------------------------------
# Rog-loca: the stairs, the crowd, the classes
# ------------------------------------------------------------


def test_loca_stairs():
    """The coordinate-less stairs take the random-location arm: the
    SEEDED up (53,12) / down (15,16) (the exact seeded squares -- a
    constant-arm mutation moves both)."""
    w, _des = _build(rogloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (53, 12)
    assert down[0].pos == (15, 16)


def test_loca_objects_traps():
    """The pinned cursed teleport scroll (fragment (11,18) -> absolute
    (14,18), the cursed BUC) + the fourteen random objects = fifteen
    floor items; the six random traps."""
    w, _des = _build(rogloca)
    assert len(_items(w)) == 15
    assert len(w.traps) == 6
    scroll = [it for it in _items(w) if it.pos == (14, 18)]
    assert len(scroll) == 1
    assert scroll[0].cursed and not scroll[0].blessed
    assert scroll[0].spe == 0


def test_loca_crowd_and_classes():
    """The thirty-three-monster crowd: seventeen leprechauns + the
    'l' (LEPRECHAUN class) row, seven guardian nagas + three 'N'
    (NAGA class) rows (the seeded 'N' draws land on red / black
    nagas), five chameleons.  Every row carries the dat's explicit
    peaceful=0."""
    w, _des = _build(rogloca)
    assert len(_mons(w)) == 33
    lepr = [m for m in _mons(w) if m.name == "leprechaun"]
    assert len(lepr) == 18  # 17 + the seeded 'l' draw
    gn = [m for m in _mons(w) if m.name == "guardian naga"]
    assert len(gn) == 7
    naga = [
        m
        for m in _mons(w)
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.NAGA)
    ]
    assert len(naga) == 10  # 7 + the 3 'N' rows
    cham = [m for m in _mons(w) if m.name == "chameleon"]
    assert len(cham) == 5
    assert all(not m.mpeaceful for m in _mons(w))


def test_loca_nondiggable_and_lit():
    """The whole-fragment non_diggable wall (1596 squares) + the lit
    region row's seeded 1596 lit squares (the lit=1 solidfill fill +
    the region row's litstate draws -- the count pins BOTH)."""
    w, _des = _build(rogloca)
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 1596
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1596


# ------------------------------------------------------------
# Rog-goal: the region_islev levregion, the key, the crowd
# ------------------------------------------------------------


def test_goal_stair_up_levregion():
    """The surveyed Rogue quirk: the stair-up levregion with
    ``region_islev=1`` -- the region corners stay LEVEL coordinates
    (1,0,15,20) while the exclude corners go through the frame
    ((1,18) -> (4,18), (4,20) -> (7,20))."""
    _w, des = _build(roggoal)
    up = [r for r in des.map.lregions if r.rtype == int(LevelRegionType.LR_UPSTAIR)]
    assert len(up) == 1
    assert up[0].inarea == (1, 0, 15, 20)
    assert up[0].in_islev is True
    assert up[0].delarea == (4, 18, 7, 20)


def test_goal_master_key_and_tin():
    """The Master Key of Thievery (a blessed +0 skeleton key, otyp
    221 -- the oname standing skip) at fragment (38,10) -> absolute
    (41,10) with the Master Assassin on the SAME square, and the
    chameleon tin (corpsenm = MEASURED chameleon 327) at fragment
    (26,12) -> absolute (29,12)."""
    w, _des = _build(roggoal)
    key = [it for it in _items(w) if it.otyp == _MASTER_KEY_OTYP and it.pos == (41, 10)]
    assert len(key) == 1
    assert key[0].blessed and not key[0].cursed
    assert key[0].spe == 0
    ma = [m for m in _mons(w) if m.name == "Master Assassin"]
    assert len(ma) == 1
    assert ma[0].pos == (41, 10)
    tins = [it for it in _items(w) if it.otyp == _TIN_OTYP and it.pos == (29, 12)]
    assert len(tins) == 1
    assert tins[0].corpsenm == _CHAMELEON_PM


def test_goal_trap_and_objects():
    """The pinned spiked pit at fragment (37,7) -> absolute (40,7)
    (the random traps may roll MORE spiked pits -- the Wave-175
    lesson: pin the PINNED square, not the class count), the thirteen
    random objects + the key + the tin = fifteen floor items, and
    eleven random traps (twelve trap squares total)."""
    w, _des = _build(roggoal)
    pit = [t for t in w.traps.values() if t.pos == (40, 7)]
    assert len(pit) == 1
    assert pit[0].trap_type.name == "SPIKED_PIT"
    assert len(_items(w)) == 15
    assert len(w.traps) == 12


def test_goal_crowd_and_sharks():
    """The thirty-nine-monster crowd: the Master Assassin, sixteen
    leprechauns + the two 'l' rows (18 leprechaun-class), eight
    guardian nagas + three 'N' rows (11 naga-class), five chameleons
    and the four POSITIONAL shark guards (the exact seeded squares)."""
    w, _des = _build(roggoal)
    assert len(_mons(w)) == 39
    lepr = [m for m in _mons(w) if m.name == "leprechaun"]
    assert len(lepr) == 18
    gn = [m for m in _mons(w) if m.name == "guardian naga"]
    assert len(gn) == 8
    naga = [
        m
        for m in _mons(w)
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.NAGA)
    ]
    assert len(naga) == 11
    cham = [m for m in _mons(w) if m.name == "chameleon"]
    assert len(cham) == 5
    sharks = sorted(m.pos for m in _mons(w) if m.name == "shark")
    assert sharks == [(54, 14), (56, 9), (58, 15), (61, 10)]


def test_goal_lit_and_nondiggable():
    """The lit region row's seeded 1596 lit squares + the
    whole-fragment non_diggable wall (1596 squares)."""
    w, _des = _build(roggoal)
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1596
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 1596


# ------------------------------------------------------------
# the two room fillers
# ------------------------------------------------------------


@pytest.mark.parametrize("mod,name", [(rogfila, "fila"), (rogfilb, "filb")])
def test_filler_shape(mod, name):
    """The Rogue's fillers are BYTE-IDENTICAL (verified against the
    dat files): six ordinary rooms, the up / down stairs, the eight
    traps, the nine objects and the nine monsters (five leprechauns +
    two water nymphs + two guardian nagas -- the room-4 'l' class row
    draws a leprechaun at both seeds)."""
    w, _des = _build(mod)
    rooms = w.map.rooms
    assert len(rooms) == 6
    assert all(r.rtype == RoomType.OROOM for r in rooms)
    assert len(w.stairs) == 2
    assert len(w.traps) == 8
    assert len(_items(w)) == 9
    assert len(_mons(w)) == 9
    names = sorted(m.name for m in _mons(w))
    assert names == [
        "guardian naga",
        "guardian naga",
        "leprechaun",
        "leprechaun",
        "leprechaun",
        "leprechaun",
        "leprechaun",
        "water nymph",
        "water nymph",
    ]


def test_filb_rooms_byte_identical():
    """Rog-filb imports Rog-fila's room table (the byte-identical
    dat pair) -- the shape pin above covers both; this pin is the
    shared-table fact itself."""
    from core.levels import rogfila as a
    from core.levels import rogfilb as b

    assert b._ROOMS is a._ROOMS


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Rog-strt", "Rog-loca", "Rog-fila", "Rog-filb", "Rog-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
