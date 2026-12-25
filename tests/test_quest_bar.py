"""PLAN-SPLEV phase 7, §6 row 12: the Barbarian's quest levels.

The pins for ``dat/Bar-strt.lua`` / ``Bar-loca.lua`` / ``Bar-goal.lua``
(``core/levels/barstrt.py`` / ``barloca.py`` / ``bargoal.py``) and the
two mines fillers ``Bar-fila.lua`` / ``Bar-filb.lua`` (``barfila.py`` /
``barfilb.py``): the registry, the fragments' byte-exactness (through
the Lua copies under ``tests/_dat_tmp/``), the frame origins (MEASURED
-- the probe, never derived), the forest gates, the guaranteed path,
the regions, the doors, the stairs, the altars, the leader + the
inventory callback, the artefacts, the traps, the object / monster
counts, the class-glyph rows, and the two fillers' shapes.

Every Bar fragment is 76x20, so the origin is the valley / sanctum /
Hea-strt (3, 1).  Bar-loca and Bar-goal are SPACE-PADDED fragments
(the ljust(76) pins); Bar-strt's rows are unpadded dots.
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
    barfila,
    barfilb,
    bargoal,
    barloca,
    barstrt,
)  # noqa: F401  (the registry pin)
from core.monst import MonsterClass
from core.monst_defs import AM_CHAOTIC, AM_LAWFUL
from core.objects import O
from core.types import (
    DoorMask,
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the three fragment origins: every Bar fragment is 76x20 -> (3, 1)
# (Wave 261: the exact-position pins carry their MEASURED lists inline
# at the site -- the genesis roll re-shuffled the seeded picks)
_ORIGIN = (3, 1)

# the seed the rng-dependent pins (the forest gates, the path) use
_SEED = b"probe"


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


def _mlet(w, mlet):
    return [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)]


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
    "name", ["Bar-strt", "Bar-loca", "Bar-fila", "Bar-filb", "Bar-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(barstrt, "Bar-strt.lua"), (barloca, "Bar-loca.lua"), (bargoal, "Bar-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Bar-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 171."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (the trailing
    spaces are the fragment's own width padding -- the Bar-loca /
    Bar-goal ljust(76) arm -- so the comparison strips them; a DROPPED
    ROW or a WRONG WIDTH is the bug class this pin exists for)."""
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
    "mod", [barstrt, barloca, bargoal], ids=["strt", "loca", "goal"]
)
def test_fragment_origin(mod):
    """The three 76x20 fragments centre at (3, 1) (MEASURED -- the
    probe's dump; the valley / sanctum / Hea-strt shape)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGIN
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


@pytest.mark.parametrize(
    "mod,maxstripped",
    [(barloca, 74), (bargoal, 68)],
    ids=["loca", "goal"],
)
def test_padded_fragment_width_is_76(mod, maxstripped):
    """Bar-loca / Bar-goal's dat rows are SPACE-PADDED to the full
    width (C's str_lines_maxlen -> wid 76): the port's ljust(76)
    re-pad is load-bearing -- a stripped fragment would centre
    elsewhere (loca at (4,1), goal at (6,1)), not (3,1)."""
    rows = mod._MAP.split("\n")
    assert max(len(r.rstrip()) for r in rows) == maxstripped
    assert max(len(r) for r in rows) == 76


# ------------------------------------------------------------
# Bar-strt: the forest gates, the path, the leader, the siege
# ------------------------------------------------------------


def test_strt_stair_and_lregion():
    """The down stair at fragment (9,9) -> absolute (12,10); the branch
    levregion at fragment (62,2) -> absolute (65,3)."""
    w, des = _build(barstrt)
    down = [s for s in w.stairs if not s.up]
    assert len(down) == 1
    assert down[0].pos == (12, 10)
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (65, 3, 65, 3)
    assert branch[0].in_islev is False


def test_strt_forest_gates():
    """The three replace_terrain forest gates: region (37,0)-(59,19) ->
    absolute x 40..62 at chance 5, (60,0)-(64,19) -> 63..67 at 10,
    (65,0)-(75,19) -> 68..78 at 20.  The seeded tree counts per band
    (8 / 13 / 38) and NO tree west of the first band's left edge."""
    w, _des = _build(barstrt)
    bands = {"a": 0, "b": 0, "c": 0}
    for y in range(w.map.height):
        for x in range(w.map.width):
            if w.map.tile_at((x, y)).typ == TerrainType.TREE:
                assert x >= 40
                if x <= 62:
                    bands["a"] += 1
                elif x <= 67:
                    bands["b"] += 1
                else:
                    bands["c"] += 1
    assert (bands["a"], bands["b"], bands["c"]) == (8, 13, 38)


def test_strt_path_guarantee():
    """The randline's '.' path + the portal square: the portal square
    at fragment (62,2) -> absolute (65,3) is ROOM (the
    ``des.terrain({62,02}, ".")`` arm), and the seeded forest keeps a
    room band along the walk (the ROOM count in the forest stops the
    gates' trees)."""
    w, _des = _build(barstrt)
    assert w.map.tile_at((65, 3)).typ == TerrainType.ROOM
    rooms = sum(
        1
        for y in range(1, 21)
        for x in range(40, 79)
        if w.map.tile_at((x, y)).typ == TerrainType.ROOM
    )
    assert rooms == _STRT_FOREST_ROOMS


_STRT_FOREST_ROOMS = 679  # measured (the seeded randline + pedestal)


def test_strt_doors():
    """The eight doors: fragment (12,5)/(12,9) -> absolute (15,6)/
    (15,10) are SDOOR locked (the map's 'S' squares), (21,7) ->
    (24,8) closed, the five 'open' rows -> OPEN doors."""
    w, _des = _build(barstrt)
    for x, y in ((15, 6), (15, 10)):
        tile = w.map.tile_at((x, y))
        assert tile.typ == TerrainType.SDOOR
        assert tile.door_mask & DoorMask.LOCKED
    tile = w.map.tile_at((24, 8))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED
    for x, y in ((10, 14), (21, 14), (26, 14), (28, 11), (31, 6)):
        tile = w.map.tile_at((x, y))
        assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
        assert tile.door_mask & DoorMask.ISOPEN


def test_strt_quest_leader():
    """Pelias at fragment (10,7) -> absolute (13,8), carrying his
    runesword (spe 5) and chain mail (spe 5) through the inventory
    callback, with the treasure chest on the (9,5) -> (12,6) square."""
    w, _des = _build(barstrt)
    leader = [m for m in _mons(w) if m.name == "Pelias"]
    assert len(leader) == 1
    assert leader[0].pos == (13, 8)
    inv = {O(i.otyp).name: i for i in leader[0].inventory}
    assert inv["RUNESWORD"].spe == 5
    assert inv["CHAIN_MAIL"].spe == 5
    chests = [it for it in _items(w) if it.otyp == int(O.CHEST)]
    assert len(chests) == 1
    assert chests[0].pos == (12, 6)


def test_strt_guards_eels_and_trap():
    """The eight chieftain guards at their pinned squares, the three
    river eels, and the single spiked-pit trap at fragment (37,7) ->
    absolute (40,8)."""
    w, _des = _build(barstrt)
    chiefs = sorted(m.pos for m in _mons(w) if m.name == "chieftain")
    assert chiefs == [
        (13, 6),
        (13, 10),
        (14, 6),
        (14, 10),
        (17, 6),
        (17, 10),
        (19, 6),
        (19, 10),
    ]
    eels = sorted(m.pos for m in _mons(w) if m.name == "giant eel")
    assert eels == [(39, 2), (40, 10), (42, 16)]
    assert len(w.traps) == 1
    trap = list(w.traps.values())[0]
    assert trap.pos == (40, 8)


def test_strt_non_diggable():
    """The whole-fragment non_diggable wall: area(0,0,75,19) ->
    absolute (3,1)-(78,20)."""
    w, _des = _build(barstrt)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)


def test_strt_siege_ogres():
    """The twelve siege ogres: picked from
    ``selection.floodfill(37,7) & selection.area(40,03, 45,20)``
    (absolute x 43..48, y 4..20) -- TWELVE DISTINCT squares (the
    ``:rndcoord(1)`` method call's removeit flag), all hostile.  The
    seeded picks are pinned EXACTLY: with the removeit flag neutered
    the draws come from an undiminished selection (and the occupied
    squares shuffle through enexto), so the position list moves."""
    # Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    # the seeded picks (the ``flip_level_rnd`` coin rides the same
    # stream) -- the MEASURED list below is the new one; the distinct-
    # squares + hostile-shape invariants carry the pin.
    w, _des = _build(barstrt)
    ogres = [m for m in _mons(w) if m.name == "ogre"]
    assert len(ogres) == 12
    pos = sorted(m.pos for m in ogres)
    assert len(set(pos)) == 12
    assert pos == [
        (43, 8),
        (44, 8),
        (44, 9),
        (44, 14),
        (45, 10),
        (46, 4),
        (47, 5),
        (47, 6),
        (47, 14),
        (47, 17),
        (47, 19),
        (48, 5),
    ]
    for x, y in pos:
        assert 43 <= x <= 48, pos
        assert 4 <= y <= 20, pos
    assert all(not m.mpeaceful for m in ogres)


# (the pre-Wave-261 measured list was deleted with the re-grounding;
# the live pin carries the new MEASURED list inline -- see
# test_strt_siege_ogres.)


# ------------------------------------------------------------
# Bar-loca: the regions, the doors, the objects, the horde
# ------------------------------------------------------------


def test_loca_stairs_doors_and_traps():
    """The up / down stairs at fragment (5,2)/(70,13) -> absolute
    (8,3)/(73,14); the ten doors (the 'open' / 'locked' / 'closed' /
    SDOOR arms); the four pinned spiked pits (fragment (10,13) ->
    absolute (13,14)) plus the four random traps = 8."""
    w, _des = _build(barloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (8, 3)
    assert down[0].pos == (73, 14)
    tile = w.map.tile_at((26, 4))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.ISOPEN
    tile = w.map.tile_at((41, 6))
    assert tile.door_mask & DoorMask.LOCKED
    tile = w.map.tile_at((46, 4))
    assert tile.typ == TerrainType.SDOOR
    assert tile.door_mask & DoorMask.CLOSED
    assert len(w.traps) == 8
    assert any(t.pos == (13, 14) for t in w.traps.values())


def test_loca_objects_and_crowd():
    """The fifteen placed objects; the twenty-eight monster rows in
    order: 14 placed ogres + 3 random + the 'O' class row (ogre class
    18), the 'T' class row, 5 placed rock trolls + 2 random + the
    closing 'T' (troll class 9).  Every row is hostile (peaceful 0)."""
    w, _des = _build(barloca)
    assert len(_items(w)) == 15
    assert len(_mlet(w, MonsterClass.OGRE)) >= 18
    assert len(_mlet(w, MonsterClass.TROLL)) >= 9
    names = [m.name for m in _mons(w)]
    assert names.count("ogre") == 18
    assert names.count("rock troll") == 8
    ogres = [m for m in _mons(w) if m.name == "ogre"]
    assert all(not m.mpeaceful for m in ogres)
    assert (15, 10) in [m.pos for m in ogres]  # fragment (12,9)
    assert (21, 12) in [m.pos for m in ogres]  # fragment (18,11)
    trolls = [m for m in _mons(w) if m.name == "rock troll"]
    assert (49, 7) in [m.pos for m in trolls]  # fragment (46,6)


# ------------------------------------------------------------
# Bar-goal: the altar, the Heart of Ahriman, Thoth Amon, wallify
# ------------------------------------------------------------


def test_goal_altar_and_stair():
    """The noncoaligned altar at fragment (63,4) -> absolute (66,5)
    (C's AM_SPLEV_NONCO: the rn2(2) flip of the hero's alignment --
    law / chaos here); the up stair at fragment (36,5) -> (39,6); the
    two locked secret doors at (25,10) / (29,10)."""
    w, _des = _build(bargoal)
    tile = w.map.tile_at((66, 5))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask in (AM_LAWFUL, AM_CHAOTIC)
    up = [s for s in w.stairs if s.up]
    assert up[0].pos == (39, 6)
    for x, y in ((25, 10), (29, 10)):
        tile = w.map.tile_at((x, y))
        assert tile.typ == TerrainType.SDOOR
        assert tile.door_mask & DoorMask.LOCKED


def test_goal_artefact_and_crowd():
    """The Heart of Ahriman (a blessed +0 luckstone) at fragment
    (63,4) -> absolute (66,5); the fourteen random objects; the six
    random traps; Thoth Amon on the altar square; the 18 ogre-class /
    9 troll-class rows."""
    w, _des = _build(bargoal)
    luck = [i for i in _items(w) if i.otyp == int(O.LUCKSTONE)]
    assert len(luck) == 1
    assert luck[0].pos == (66, 5)
    assert luck[0].spe == 0
    assert luck[0].blessed and not luck[0].cursed
    assert len(_items(w)) == 15
    assert len(w.traps) == 6
    thoth = [m for m in _mons(w) if m.name == "Thoth Amon"]
    assert len(thoth) == 1
    assert thoth[0].pos == (66, 5)
    assert not thoth[0].mpeaceful
    assert len(_mlet(w, MonsterClass.OGRE)) >= 18
    assert len(_mlet(w, MonsterClass.TROLL)) >= 9


def test_goal_nondiggable_and_wallify():
    """The whole-fragment non_diggable wall (3,1)-(78,20) and the
    closing ``des.wallify()``: 383 wall squares appear around the
    fragment's floor (C's wallify_map)."""
    w, _des = _build(bargoal)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)
    walls = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.HWALL, TerrainType.VWALL)
    )
    assert walls == 383


# ------------------------------------------------------------
# the two mines fillers
# ------------------------------------------------------------


def _tilecount(w, *types):
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in types
    )


def test_fila_shape():
    """Bar-fila: the mines fill (walled=false -- NO walls, the playable
    area is ROOM), the up / down stairs, the eight random objects, the
    four random traps, and the two ogres + the 'O' class row + one
    rock troll (all hostile)."""
    w, _des = _build(barfila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 8
    assert len(_mlet(w, MonsterClass.OGRE)) >= 3
    assert len(_mlet(w, MonsterClass.TROLL)) >= 1
    assert all(not m.mpeaceful for m in _mons(w))
    assert _tilecount(w, TerrainType.HWALL, TerrainType.VWALL) == 0
    assert _tilecount(w, TerrainType.ROOM) == 1657


def test_filb_shape():
    """Bar-filb: the mines fill (walled=true, bg ' ' -- the 441 HWALL /
    76 VWALL shell around 593 ROOM squares), the 11 random objects,
    the four traps, and the seven ogres + 'O' + three rock trolls +
    the closing 'T' class row."""
    w, _des = _build(barfilb)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 11
    assert len(_mlet(w, MonsterClass.OGRE)) >= 8
    assert len(_mlet(w, MonsterClass.TROLL)) >= 4
    assert all(not m.mpeaceful for m in _mons(w))
    assert _tilecount(w, TerrainType.HWALL) == 441
    assert _tilecount(w, TerrainType.VWALL) == 76
    assert _tilecount(w, TerrainType.ROOM) == 568


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Bar-strt", "Bar-loca", "Bar-fila", "Bar-filb", "Bar-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
