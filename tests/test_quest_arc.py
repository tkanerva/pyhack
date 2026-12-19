"""PLAN-SPLEV phase 7, §6 row 12: the Archeologist's quest levels.

The pins for ``dat/Arc-strt.lua`` / ``Arc-loca.lua`` / ``Arc-goal.lua``
(``core/levels/arcstrt.py`` / ``arcloca.py`` / ``arcgoal.py``) and the
two room fillers ``Arc-fila.lua`` / ``Arc-filb.lua`` (``arcfila.py`` /
``arcfilb.py``): the registry, the fragments' byte-exactness (through
the Lua copies under ``tests/_dat_tmp/``), the frame origins (MEASURED
-- the probe, never derived), the regions, the doors, the stairs, the
altars, the quest leader + the inventory callback, the artefact, the
traps, the object / engraving counts, the class-glyph rows, and the
two fillers' six-room shape.

The coordinate pins DERIVE from the actual frame rectangle (the
oracle / Wave-158 / Wave-161 rules); every Arc fragment is 76x20, so
the origin is the valley / sanctum / Hea-strt (3, 1).  Arc-strt and
Arc-goal carry no noflip flag, so their pins read the PROGRAM-ONLY
shape (``<mod>.build(des)`` directly, the Wave-167 rule).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.engrave import engr_at
from core.levels import LEVELS, build_level
from core.levels import (
    arcfila,
    arcfilb,
    arcgoal,
    arcloca,
    arcstrt,
)  # noqa: F401  (the registry pin)
from core.monst import MonsterClass
from core.monst_defs import AM_CHAOTIC, AM_LAWFUL, AM_NEUTRAL
from core.objects import O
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

# the three fragment origins: every Arc fragment is 76x20 -> (3, 1)
_ORIGIN = (3, 1)


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _build(mod, seed: bytes):
    """Build the program on a seeded Rng (the Wave-167 shape)."""
    w = _stone_world()
    rng: Any = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    mod.build(des)
    return w, des


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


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
    "name", ["Arc-strt", "Arc-loca", "Arc-fila", "Arc-filb", "Arc-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(arcstrt, "Arc-strt.lua"), (arcloca, "Arc-loca.lua"), (arcgoal, "Arc-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Arc-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 169."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are the fragment's own width padding -- the Arc-goal
    ljust(76) arm -- so the comparison strips them; a DROPPED ROW or a
    WRONG WIDTH is the bug class this pin exists for)."""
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
    "mod", [arcstrt, arcloca, arcgoal], ids=["strt", "loca", "goal"]
)
def test_fragment_origin(mod):
    """The three 76x20 fragments centre at (3, 1) (MEASURED -- the
    probe's dump; the valley / sanctum / Hea-strt shape)."""
    _w, des = _build(mod, b"origin")
    assert (des.frame.xstart, des.frame.ystart) == _ORIGIN
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


def test_goal_fragment_width_is_76():
    """The Arc-goal fragment is 76 wide because its dat rows are
    SPACE-PADDED to the full width (C's str_lines_maxlen): the port's
    ljust(76) re-pad is load-bearing -- the longest STRIPPED row is
    only 57 columns (a stripped fragment would centre at (11,1), not
    (3,1))."""
    assert max(len(r.rstrip()) for r in arcgoal._MAP.split("\n")) == 57
    assert max(len(r) for r in arcgoal._MAP.split("\n")) == 76


# ------------------------------------------------------------
# Arc-strt: the fragment, the regions, the leader, the siege rows
# ------------------------------------------------------------


def test_strt_stair_and_lregion():
    """The down stair at fragment (55,7) -> absolute (58,8); the branch
    levregion at fragment (63,6) -> absolute (66,7)."""
    w, des = _build(arcstrt, b"strt-stair")
    down = [s for s in w.stairs if not s.up]
    assert len(down) == 1
    assert down[0].pos == (58, 8)
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (66, 7, 66, 7)
    assert branch[0].in_islev is False


def test_strt_doors():
    """The twelve doors: fragment (22,7) -> absolute (25,8) closed,
    (47,8) -> (50,9) locked, (49,14) -> (52,15) locked."""
    w, _des = _build(arcstrt, b"strt-doors")
    tile = w.map.tile_at((25, 8))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED
    tile = w.map.tile_at((50, 9))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED
    tile = w.map.tile_at((52, 15))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED


def test_strt_quest_leader():
    """Lord Carnarvon at fragment (25,10) -> absolute (28,11), carrying
    his fedora (spe 5) and bullwhip (spe 4) through the inventory
    callback, with the treasure chest on the same square."""
    w, _des = _build(arcstrt, b"strt-leader")
    leader = [m for m in _mons(w) if m.name == "Lord Carnarvon"]
    assert len(leader) == 1
    assert leader[0].pos == (28, 11)
    inv = {O(i.otyp).name: i for i in leader[0].inventory}
    assert inv["FEDORA"].spe == 5
    assert inv["BULLWHIP"].spe == 4
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    chests = [it for it in items if it.otyp == int(O.CHEST)]
    assert len(chests) == 1
    assert chests[0].pos == (28, 11)


def test_strt_guards_eels_and_traps():
    """The eight student guards, the two watchmen, the three moat eels
    and the six random traps."""
    w, _des = _build(arcstrt, b"strt-crowd")
    names = [m.name for m in _mons(w)]
    assert names.count("student") == 8
    assert names.count("watchman") == 2
    assert names.count("giant eel") == 3
    assert len(w.traps) == 6


def test_strt_non_diggable():
    """The whole-fragment non_diggable wall: area(0,0,75,19) ->
    absolute (3,1)-(78,20)."""
    w, _des = _build(arcstrt, b"strt-nd")
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)


def test_strt_siege_class_rows():
    """The twelve siege rows: nine 'S' (SNAKE -- C's def_monsyms maps
    'S' to the snake class, NOT the spider) and three 'M' (MUMMY) class
    glyphs."""
    w, _des = _build(arcstrt, b"strt-siege")
    assert len(_mlet(w, MonsterClass.SNAKE)) >= 9
    assert len(_mlet(w, MonsterClass.MUMMY)) >= 3


# ------------------------------------------------------------
# Arc-loca: the temples, the irregular rooms, the altars, the traps
# ------------------------------------------------------------


def test_loca_temples():
    """The three temple rooms: (25,4)-(28,7) -> absolute (28,5)-(31,8),
    (25,9)-(28,11) -> (28,10)-(31,12), (25,13)-(28,16) ->
    (28,14)-(31,17)."""
    w, _des = _build(arcloca, b"loca-temples")
    temples = sorted(
        (r.lx, r.ly, r.hx, r.hy) for r in w.map.rooms if r.rtype == RoomType.TEMPLE
    )
    assert temples == [(28, 5, 31, 8), (28, 10, 31, 12), (28, 14, 31, 17)]


def test_loca_irregular_rooms():
    """The four irregular ordinary regions (C's flood_fill_rm arm):
    four OROOM rooms flagged irregular, plus the three temples."""
    w, _des = _build(arcloca, b"loca-irregular")
    irregular = [r for r in w.map.rooms if r.irregular]
    assert len(irregular) == 4
    assert all(r.rtype == RoomType.OROOM for r in irregular)
    assert len(w.map.rooms) == 7


def test_loca_altars():
    """The three unattended altars at fragment (26,5) / (26,10) /
    (26,15) -> absolute (29,6) / (29,11) / (29,16): the align[1..3]
    table -- all three alignments, distinct (the minetn2 _ALIGN1
    stand-in)."""
    w, _des = _build(arcloca, b"loca-altars")
    masks = []
    for x, y in ((29, 6), (29, 11), (29, 16)):
        tile = w.map.tile_at((x, y))
        assert tile.typ == TerrainType.ALTAR
        masks.append(tile.altarmask)
    assert len(set(masks)) == 3
    assert masks == [AM_LAWFUL, AM_NEUTRAL, AM_CHAOTIC]


def test_loca_stairs_and_engravings():
    """The up stair at fragment (3,17) -> absolute (6,18) and the down
    stair at (39,10) -> (42,11); the four uncoordinated "X marks the
    spot." engravings."""
    w, _des = _build(arcloca, b"loca-stairs")
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (6, 18)
    assert down[0].pos == (42, 11)
    texts = [
        engr_at(w.map, x, y).text
        for y in range(w.map.height)
        for x in range(w.map.width)
        if engr_at(w.map, x, y) is not None
    ]
    assert len(texts) == 4
    assert set(texts) == {"X marks the spot."}


def test_loca_traps():
    """The twenty-three traps: the six spiked pits, five pits, the
    magic / anti-magic / two statues / two sleep-gas / three darts /
    two rolling boulders, plus the one pinned statue trap at fragment
    (72,7) -> absolute (75,8)."""
    w, _des = _build(arcloca, b"loca-traps")
    assert len(w.traps) == 23
    pos = [(t.pos, t.trap_type) for t in w.traps.values()]
    assert any(p == (75, 8) for p, _ in pos)
    assert any(p == (27, 3) for p, _ in pos)  # spiked pit (24,2)


def test_loca_engraving_objects_and_crowd():
    """The fifteen random objects and the twenty-seven monster rows
    (eighteen 'S' snake-class, the 'M' + the seven human mummies + the
    closing 'M' = nine mummy-class)."""
    w, _des = _build(arcloca, b"loca-crowd")
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    assert len(items) >= 15
    assert len(_mlet(w, MonsterClass.SNAKE)) >= 18
    assert len(_mlet(w, MonsterClass.MUMMY)) >= 9


def test_loca_doors():
    """The sixteen doors: fragment (31,4) -> absolute (34,5) closed,
    (29,10) -> (32,11) locked, (54,15) -> (57,16) closed."""
    w, _des = _build(arcloca, b"loca-doors")
    tile = w.map.tile_at((34, 5))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED
    tile = w.map.tile_at((32, 11))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED
    tile = w.map.tile_at((57, 16))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED


# ------------------------------------------------------------
# Arc-goal: the temple, the altar, the Orb, the Minion
# ------------------------------------------------------------


def test_goal_temple_and_altar():
    """The chaos temple (43,13)-(50,15) -> absolute (46,14)-(53,16);
    the chaos altar at fragment (50,14) -> absolute (53,15)."""
    w, _des = _build(arcgoal, b"goal-temple")
    temples = [r for r in w.map.rooms if r.rtype == RoomType.TEMPLE]
    assert len(temples) == 1
    assert (temples[0].lx, temples[0].ly, temples[0].hx, temples[0].hy) == (
        46,
        14,
        53,
        16,
    )
    tile = w.map.tile_at((53, 15))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask & AM_CHAOTIC, tile.altarmask


def test_goal_artefact():
    """The Orb of Detection (a blessed crystal ball, spe 5) at fragment
    (50,14) -> absolute (53,15); the Minion of Huhetotl guards the
    square."""
    w, _des = _build(arcgoal, b"goal-orb")
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    orbs = [it for it in items if it.otyp == int(O.CRYSTAL_BALL)]
    assert len(orbs) == 1
    assert orbs[0].pos == (53, 15)
    assert orbs[0].spe == 5
    minion = [m for m in _mons(w) if m.name == "Minion of Huhetotl"]
    assert len(minion) == 1
    assert minion[0].pos == (53, 15)


def test_goal_stair_traps_and_crowd():
    """The up stair at fragment (38,10) -> absolute (41,11); the six
    random traps + the rolling boulder at fragment (46,14) ->
    absolute (49,15); the crowd (eighteen 'S', eight human mummies, the
    closing 'M')."""
    w, _des = _build(arcgoal, b"goal-crowd")
    up = [s for s in w.stairs if s.up]
    assert len(up) == 1
    assert up[0].pos == (41, 11)
    assert len(w.traps) == 7
    assert any(t.pos == (49, 15) for t in w.traps.values())
    assert len(_mlet(w, MonsterClass.SNAKE)) >= 18
    assert len(_mlet(w, MonsterClass.MUMMY)) >= 9


def test_goal_objects_and_nondiggable():
    """The fourteen random objects + the whole-fragment non_diggable
    wall (3,1)-(78,20)."""
    w, _des = _build(arcgoal, b"goal-obj")
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    assert len(items) >= 15  # the Orb + the fourteen random objects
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
# the two room fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Arc-fila: six rooms (no level_init -- C's empty slate), the up /
    down stairs, the eight random objects, the four traps, and the 'S'
    (SNAKE -- four rows) class rows."""
    w, _des = _build(arcfila, b"afila")
    assert len(w.map.rooms) == 6
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_mlet(w, MonsterClass.SNAKE)) >= 4
    names = [m.name for m in _mons(w)]
    assert names.count("human mummy") >= 1


def test_filb_shape():
    """Arc-filb: the same six rooms with the first three rooms' guards
    swapped to the 'M' (MUMMY) class."""
    w, _des = _build(arcfilb, b"afilb")
    assert len(w.map.rooms) == 6
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_mlet(w, MonsterClass.MUMMY)) >= 3
    assert len(_mlet(w, MonsterClass.SNAKE)) >= 2


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Arc-strt", "Arc-loca", "Arc-fila", "Arc-filb", "Arc-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
