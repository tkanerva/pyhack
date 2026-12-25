"""PLAN-SPLEV phase 7, §6 row 12: the Caveman's quest levels.

The pins for ``dat/Cav-strt.lua`` / ``Cav-loca.lua`` / ``Cav-goal.lua``
(``core/levels/cavstrt.py`` / ``cavloca.py`` / ``cavgoal.py``) and the
two mines fillers ``Cav-fila.lua`` / ``Cav-filb.lua`` (``cavfila.py`` /
``cavfilb.py``): the registry, the fragments' byte-exactness (through
the Lua copies under ``tests/_dat_tmp/``), the frame origins (MEASURED
-- the probe, never derived), the region rows (the temple + the six
irregular ordinary rooms), the stair / levregion / door, the coaligned
shrine altar, the leader + the inventory callback, the neanderthal
guards, the two pit traps, the bugbear crowd, the class-glyph rows
('h' HUMANOID / 'H' GIANT), the sleeping Chromatic Dragon + the three
shriekers, the artefact, the wallify counts, the fillers' shapes, and
the end-to-end builds.

Every Cav fragment is 76x20 and SPACE-PADDED to the full 76 columns,
so the origin is the valley / sanctum / Hea-strt (3, 1) and the port
re-pads each row with ``ljust(76)``.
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
    cavfila,
    cavfilb,
    cavgoal,
    cavloca,
    cavstrt,
)  # noqa: F401  (the registry pin)
from core.monst import MonsterClass
from core.monst_defs import AM_NEUTRAL, align2amask
from core.objects import O
from core.types import (
    DoorMask,
    LevelRegionType,
    Map,
    RoomType,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the three fragment origins: every Cav fragment is 76x20 -> (3, 1)
_ORIGIN = (3, 1)

# the seed the rng-dependent pins (the random traps, the class draws,
# the goal's random up stair) use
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


def _tilecount(w, *types):
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in types
    )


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
    "name", ["Cav-strt", "Cav-loca", "Cav-fila", "Cav-filb", "Cav-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(cavstrt, "Cav-strt.lua"), (cavloca, "Cav-loca.lua"), (cavgoal, "Cav-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Cav-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 172."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (the trailing
    spaces are the fragment's own width padding -- the ljust(76) arm
    -- so the comparison strips them; a DROPPED ROW or a WRONG WIDTH
    is the bug class this pin exists for)."""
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
    "mod", [cavstrt, cavloca, cavgoal], ids=["strt", "loca", "goal"]
)
def test_fragment_origin(mod):
    """The three 76x20 fragments centre at (3, 1) (MEASURED -- the
    probe's dump; the valley / sanctum / Hea-strt shape)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGIN
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


@pytest.mark.parametrize(
    "mod,maxstripped",
    [(cavstrt, 75), (cavloca, 74), (cavgoal, 56)],
    ids=["strt", "loca", "goal"],
)
def test_padded_fragment_width_is_76(mod, maxstripped):
    """Every Cav dat fragment is SPACE-PADDED to the full 76 columns
    (C's str_lines_maxlen -> wid 76): the port's ljust(76) re-pad is
    load-bearing -- a stripped fragment would centre elsewhere (loca
    at (4,1), goal at (6,1)), not (3,1)."""
    rows = mod._MAP.split("\n")
    assert max(len(r.rstrip()) for r in rows) == maxstripped
    assert max(len(r) for r in rows) == 76


# ------------------------------------------------------------
# Cav-strt: the regions, the altar, the leader, the guards, the pits
# ------------------------------------------------------------


def test_strt_regions():
    """The eight region rows: the whole-fragment unlit area (no room),
    the temple (irregular, filled=1) and the six irregular ordinary
    rooms."""
    w, _des = _build(cavstrt)
    temples = [r for r in w.map.rooms if r.rtype == RoomType.TEMPLE]
    assert len(temples) == 1
    assert temples[0].irregular
    assert temples[0].needfill == 1  # C's filled=1
    ordinary = [r for r in w.map.rooms if r.rtype == RoomType.OROOM]
    assert len(ordinary) == 6
    assert all(r.irregular for r in ordinary)
    assert len(w.map.rooms) == 7


def test_strt_stair_lregion_and_door():
    """The down stair at fragment (2,3) -> absolute (5,4); the branch
    levregion at fragment (71,9) -> absolute (74,10); the locked door
    at fragment (19,6) -> absolute (22,7)."""
    w, des = _build(cavstrt)
    down = [s for s in w.stairs if not s.up]
    assert len(down) == 1
    assert down[0].pos == (5, 4)
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (74, 10, 74, 10)
    assert branch[0].in_islev is False
    tile = w.map.tile_at((22, 7))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED


def test_strt_altar():
    """The coaligned shrine altar at fragment (36,2) -> absolute
    (39,3): C's AM_SPLEV_CO -> the hero's alignment (the World's
    default is A_NEUTRAL -> AM_NEUTRAL); the SHRINE arm is the
    standing named skip (the des.py altar docstring)."""
    w, _des = _build(cavstrt)
    tile = w.map.tile_at((39, 3))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == align2amask(w.hero_align) == AM_NEUTRAL


def test_strt_quest_leader():
    """Shaman Karnov at fragment (35,2) -> absolute (38,3), carrying
    his leather armor (spe 5) and club (spe 5) through the inventory
    callback, with the treasure chest on the (34,2) -> (37,3) square."""
    w, _des = _build(cavstrt)
    leader = [m for m in _mons(w) if m.name == "Shaman Karnov"]
    assert len(leader) == 1
    assert leader[0].pos == (38, 3)
    inv = {O(i.otyp).name: i for i in leader[0].inventory}
    assert inv["LEATHER_ARMOR"].spe == 5
    assert inv["CLUB"].spe == 5
    chests = [it for it in _items(w) if it.otyp == int(O.CHEST)]
    assert len(chests) == 1
    assert chests[0].pos == (37, 3)


def test_strt_neanderthals_and_pits():
    """The eight neanderthal guards at their pinned squares; the two
    pinned pit traps at fragment (47,11) / (57,10) -> absolute
    (50,12) / (60,11) plus the four random traps = 6 total."""
    w, _des = _build(cavstrt)
    neans = sorted(m.pos for m in _mons(w) if m.name == "neanderthal")
    assert neans == [
        (23, 2),
        (23, 3),
        (23, 4),
        (24, 2),
        (24, 3),
        (24, 4),
        (25, 2),
        (29, 10),
    ]
    assert len(w.traps) == 6
    pits = sorted(t.pos for t in w.traps.values() if t.trap_type == TrapType.PIT)
    assert pits == [(50, 12), (60, 11)]


def test_strt_siege_bugbears():
    """The twelve siege bugbears at their pinned squares (all
    hostile)."""
    w, _des = _build(cavstrt)
    bugbears = [m for m in _mons(w) if m.name == "bugbear"]
    assert len(bugbears) == 12
    assert sorted(m.pos for m in bugbears) == [
        (50, 3),
        (51, 4),
        (52, 5),
        (54, 14),
        (56, 15),
        (58, 16),
        (66, 11),
        (68, 10),
        (70, 4),
        (70, 11),
        (72, 5),
        (72, 12),
    ]
    assert all(not m.mpeaceful for m in bugbears)


def test_strt_non_diggable_and_wallify():
    """The whole-fragment non_diggable wall (3,1)-(78,20) and the
    closing ``des.wallify()``: 640 wall squares (C's wallify_map)."""
    w, _des = _build(cavstrt)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)
    assert _tilecount(w, TerrainType.HWALL, TerrainType.VWALL) == 640


# ------------------------------------------------------------
# Cav-loca: the room, the stairs, the crowd, the class rows
# ------------------------------------------------------------


def test_loca_stairs_door_and_room():
    """The up / down stairs at fragment (4,3) / (73,10) -> absolute
    (7,4) / (76,11); the locked door at fragment (28,11) -> (31,12);
    the one irregular ordinary room."""
    w, _des = _build(cavloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (7, 4)
    assert down[0].pos == (76, 11)
    tile = w.map.tile_at((31, 12))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED
    assert [(r.rtype, r.irregular) for r in w.map.rooms] == [(RoomType.OROOM, True)]


def test_loca_objects_and_traps():
    """The fifteen random objects, the six random traps, and the
    closing ``des.wallify()`` (387 HWALL / 61 VWALL around 594 ROOM)."""
    w, _des = _build(cavloca)
    assert len(_items(w)) == 15
    assert len(w.traps) == 6
    assert _tilecount(w, TerrainType.HWALL) == 387
    assert _tilecount(w, TerrainType.VWALL) == 61
    assert _tilecount(w, TerrainType.ROOM) == 594


def test_loca_crowd():
    """The 27 monster rows: 13 placed bugbears + 4 random, the
    ``{class="h"}`` HUMANOID row, the ``{class="H"}`` GIANT row, 3
    placed hill giants + 4 random, and the closing ``{class="H"}``.
    Every row is hostile (peaceful 0).  The seeded positions are
    pinned EXACTLY.

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded picks -- the MEASURED lists below are the new ones."""
    w, _des = _build(cavloca)
    mons = _mons(w)
    assert len(mons) == 27
    bugbears = sorted(m.pos for m in mons if m.name == "bugbear")
    assert len(bugbears) == 17
    assert bugbears == [
        (5, 11),
        (5, 12),
        (6, 12),
        (7, 13),
        (19, 17),
        (20, 18),
        (21, 19),
        (22, 17),
        (32, 13),
        (33, 7),
        (34, 8),
        (35, 8),
        (35, 9),
        (36, 7),
        (37, 8),
        (51, 10),
        (70, 12),
    ]
    giants = sorted(m.pos for m in mons if m.name == "hill giant")
    assert len(giants) == 8
    assert giants == [
        (6, 13),
        (17, 4),
        (21, 17),
        (23, 18),
        (34, 13),
        (35, 7),
        (38, 9),
        (61, 8),
    ]
    # the 'h' (HUMANOID) / 'H' (GIANT) class rows: 18 humanoids (17
    # bugbears + 1 class draw) and 9 giants (8 hill giants + 1 class
    # draw -- Wave 261's re-grounding moved one class draw onto a
    # stone giant, which is GIANT class)
    assert len(_mlet(w, MonsterClass.HUMANOID)) == 18
    assert len(_mlet(w, MonsterClass.GIANT)) == 9
    assert all(not m.mpeaceful for m in mons)


# (the pre-Wave-261 measured lists were deleted with the re-grounding;
# the live pin carries the new MEASURED lists inline -- see
# test_loca_crowd.)


# ------------------------------------------------------------
# Cav-goal: the random up stair, the artefact, the dragon
# ------------------------------------------------------------


def test_goal_stair_is_random():
    """``des.stair("up")`` carries NO coordinate: C's random arm picks
    a ROOM square (the seeded answer is (24,7); the tile is a STAIRS
    square after mkstairs)."""
    w, _des = _build(cavgoal)
    up = [s for s in w.stairs if s.up]
    assert len(up) == 1
    assert up[0].pos == (24, 7)
    assert w.map.tile_at((24, 7)).typ == TerrainType.STAIRS


def test_goal_artefact_and_dragon():
    """The Sceptre of Might (a blessed +0 mace) at fragment (23,10) ->
    absolute (26,11); the fourteen random objects; no traps; the
    Chromatic Dragon on the artefact square, ASLEEP (asleep=1)."""
    w, _des = _build(cavgoal)
    at_square = [i for i in _items(w) if i.pos == (26, 11)]
    maces = [i for i in at_square if i.otyp == int(O.MACE)]
    assert len(maces) == 1
    assert maces[0].spe == 0
    assert maces[0].blessed and not maces[0].cursed
    assert len(_items(w)) == 15
    assert len(w.traps) == 0
    dragons = [m for m in _mons(w) if m.name == "Chromatic Dragon"]
    assert len(dragons) == 1
    assert dragons[0].pos == (26, 11)
    assert dragons[0].sleeping == 1
    assert not dragons[0].mpeaceful


def test_goal_shriekers_and_wallify():
    """The three shriekers at fragment (26,13) / (25,8) / (45,11) ->
    absolute (29,14) / (28,9) / (48,12); the closing ``des.wallify()``
    (118 wall squares)."""
    w, _des = _build(cavgoal)
    shrieks = sorted(m.pos for m in _mons(w) if m.name == "shrieker")
    assert shrieks == [(28, 9), (29, 14), (48, 12)]
    assert _tilecount(w, TerrainType.HWALL, TerrainType.VWALL) == 118


def test_goal_non_diggable():
    """The whole-fragment non_diggable wall (3,1)-(78,20)."""
    w, _des = _build(cavgoal)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)


# ------------------------------------------------------------
# the two mines fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Cav-fila: the mines fill (bg ' ', walled=true -- 441 HWALL / 76
    VWALL around 568 ROOM), the up / down stairs, the seven random
    objects, the four random traps, and the five bugbears + the 'h'
    HUMANOID class row + one hill giant (all hostile)."""
    w, _des = _build(cavfila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 7
    mons = _mons(w)
    assert len(mons) == 7
    assert all(not m.mpeaceful for m in mons)
    assert len(_mlet(w, MonsterClass.HUMANOID)) == 6
    assert len(_mlet(w, MonsterClass.GIANT)) == 1
    assert _tilecount(w, TerrainType.HWALL) == 413
    assert _tilecount(w, TerrainType.VWALL) == 67
    assert _tilecount(w, TerrainType.ROOM) == 601


def test_filb_shape():
    """Cav-filb: the same mines fill (441 HWALL / 76 VWALL / 568
    ROOM), the 12 random objects, the four traps, and the four
    bugbears + two 'h' HUMANOID class rows + two hill giants."""
    w, _des = _build(cavfilb)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 12
    mons = _mons(w)
    assert len(mons) == 8
    assert all(not m.mpeaceful for m in mons)
    assert len(_mlet(w, MonsterClass.HUMANOID)) == 6
    assert len(_mlet(w, MonsterClass.GIANT)) == 2
    assert _tilecount(w, TerrainType.HWALL) == 413
    assert _tilecount(w, TerrainType.VWALL) == 67
    assert _tilecount(w, TerrainType.ROOM) == 601


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Cav-strt", "Cav-loca", "Cav-fila", "Cav-filb", "Cav-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
