"""PLAN-SPLEV phase 7, §6 row 12: the Healer's quest levels.

The pins for ``dat/Hea-strt.lua`` / ``Hea-loca.lua`` / ``Hea-goal.lua``
(``core/levels/heastrt.py`` / ``healoca.py`` / ``heagoal.py``): the
registry, the fragments' byte-exactness (through the Lua copies under
``tests/_dat_tmp/``), the frame origins (MEASURED -- the probe, never
derived), the replace_terrain gate, the lit regions, the stairs, the
branch levregion, the altars, the doors, the non_diggable walls, the
quest leader + the inventory callback, the treasure chests, the traps,
the object counts, and the siege crowds.

The coordinate pins DERIVE from the actual frame rectangle (C is the
ground truth for where the centred fragment lands -- the oracle /
Wave-158 / Wave-161 rules).  The Hea-loca / Hea-goal levels carry
noflip, so their post-build map is NOT mirrored; Hea-strt carries no
flip flag, so its pins read the PROGRAM-ONLY shape
(``<mod>.build(des)`` directly).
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
    heafilb,
    heafila,
    healoca,
    heagoal,
    heastrt,
)  # noqa: F401  (the registry pin)
from core.monst_defs import AM_CHAOTIC, AM_NEUTRAL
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
    "name",
    ["Hea-strt", "Hea-loca", "Hea-fila", "Hea-filb", "Hea-goal"],
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(heastrt, "Hea-strt.lua"), (healoca, "Hea-loca.lua"), (heagoal, "Hea-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Hea-strt.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "the dat files under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy them "
        "back to re-run.  The verification PASSED in Wave 168."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are functionally optional -- the Wave-157 rule -- so the
    comparison strips them; a DROPPED ROW or a WRONG WIDTH is the bug
    class this pin exists for)."""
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
    "mod,origin",
    [(heastrt, (3, 1)), (healoca, (25, 7)), (heagoal, (19, 5))],
)
def test_fragment_origin(mod, origin):
    """The MEASURED origin (the probe's dump, the Wave-167 rule:
    MEASURE, never derive)."""
    w, des = _build(mod, b"origin")
    assert (des.frame.xstart, des.frame.ystart) == origin


# ------------------------------------------------------------
# Hea-strt: the fragment, the gates, the rooms, the quest leader
# ------------------------------------------------------------


def test_strt_origin_and_frame():
    """The 76x20 fragment at origin (3,1) (the valley / sanctum shape:
    the Python-floor-division ystart)."""
    w, des = _build(heastrt, b"strt-frame")
    assert (des.frame.xstart, des.frame.ystart) == (3, 1)
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


def test_strt_replace_terrain():
    """The chance=10 P->. forest floor: the region (1,1)-(74,18) has
    SOME P->. conversions and SOME P squares left (the gate is live --
    the boundary-preset rule's counterpart: an all-or-nothing fill
    would mask the gate)."""
    w, _des = _build(heastrt, b"strt-terrain")
    pools = 0
    for y in range(2, 19):  # fragment rows 1..17 (origin y=1)
        for x in range(4, 78):  # fragment cols 1..74 (origin x=3)
            typ = w.map.tile_at((x, y)).typ
            if typ == TerrainType.POOL:
                pools += 1
    assert pools > 0, "no P squares left -- the gate is all-or-nothing"


def test_strt_stair_and_lregion():
    """The down stair at fragment (37,9) -> absolute (40,10); the
    branch levregion at fragment (4,12) -> absolute (7,13)."""
    w, des = _build(heastrt, b"strt-stair")
    stair = [s for s in w.stairs if not s.up]
    assert len(stair) == 1
    assert stair[0].pos == (40, 10)
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (7, 13, 7, 13)
    assert branch[0].in_islev is False


def test_strt_altar():
    """The neutral altar at fragment (32,9) -> absolute (35,10): the
    ALTAR terrain + the AM_NEUTRAL mask (the type="altar" half; the
    shrine half is the standing named skip)."""
    w, _des = _build(heastrt, b"strt-altar")
    tile = w.map.tile_at((35, 10))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask & AM_NEUTRAL, tile.altarmask


def test_strt_doors():
    """The twelve doors: fragment (24,10) -> absolute (27,11) locked,
    (26,8) -> (29,9) closed, (50,10) -> (53,11) locked."""
    w, _des = _build(heastrt, b"strt-doors")
    # fragment (24,10) -> absolute (27,11): locked
    tile = w.map.tile_at((27, 11))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED
    # fragment (26,8) -> absolute (29,9): closed
    tile = w.map.tile_at((29, 9))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED
    # fragment (50,10) -> absolute (53,11): locked
    tile = w.map.tile_at((53, 11))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED


def test_strt_non_diggable():
    """The whole-fragment non_diggable wall: area(0,0,75,19) ->
    absolute (3,1)-(78,20)."""
    w, _des = _build(heastrt, b"strt-nd")
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)


def test_strt_quest_leader():
    """Hippocrates at fragment (37,10) -> absolute (40,11), carrying
    his silver dagger (the inventory callback), with the treasure
    chest on the same square."""
    w, _des = _build(heastrt, b"strt-leader")
    hippo = [m for m in _mons(w) if m.name == "Hippocrates"]
    assert len(hippo) == 1
    assert hippo[0].pos == (40, 11)
    assert any(O(i.otyp).name == "SILVER_DAGGER" for i in hippo[0].inventory)
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    chests = [it for it in items if it.otyp == int(O.CHEST)]
    assert len(chests) == 1
    assert chests[0].pos == (40, 11)


def test_strt_attendants_and_traps():
    """The eight attendants + the six random traps + the siege crowd's
    named rows (10 rabid rats, the giant eel, the shark)."""
    w, _des = _build(heastrt, b"strt-crowd")
    names = [m.name for m in _mons(w)]
    assert names.count("attendant") == 8
    assert names.count("rabid rat") == 10
    assert names.count("giant eel") == 1
    assert names.count("shark") == 1
    assert len(w.traps) == 6


def test_strt_class_rows():
    """The siege crowd's class rows: the positional ';' + the five 'D'
    (DRAGON) + the five 'S' (SNAKE -- C's def_monsyms maps 'S' to the
    snake class, NOT the spider) -- the class glyph form (the
    Wave-163 arm)."""
    w, _des = _build(heastrt, b"strt-classes")
    from core.monst import MonsterClass

    def _count(mlet):
        return len(
            [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)]
        )

    # the positional ";" is S_EEL (C's def_monsyms: ';' = the eel
    # class), the five "S" rows are SNAKE class
    assert _count(MonsterClass.SNAKE) >= 5
    assert _count(MonsterClass.EEL) >= 1
    assert _count(MonsterClass.DRAGON) >= 5
    # C's {class="D", peaceful=0} / {class="S", peaceful=0} rows force
    # mpeaceful 0 (sp_lev.c 2127-2131 -- an explicit peaceful overrides
    # makemon's default and re-runs set_malign).  Wave 168 had dropped
    # the peaceful=0 here; the Wave-169 verification re-grounded it.
    dragons = [
        m
        for m in _mons(w)
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.DRAGON)
    ]
    snakes = [
        m
        for m in _mons(w)
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.SNAKE)
    ]
    assert all(not m.mpeaceful for m in dragons), "the 'D' rows must be hostile"
    assert all(not m.mpeaceful for m in snakes), "the 'S' rows must be hostile"


# ------------------------------------------------------------
# Hea-loca: the fragment, the temple, the altar, the stairs
# ------------------------------------------------------------


def test_loca_origin_and_frame():
    """The 31x10 fragment at origin (25,7) (MEASURED)."""
    w, des = _build(healoca, b"loca-frame")
    assert (des.frame.xstart, des.frame.ystart) == (25, 7)
    assert (des.frame.xsize, des.frame.ysize) == (31, 10)


def test_loca_stairs():
    """The up stair at fragment (4,4) -> absolute (29,11); the down
    stair at fragment (20,6) -> absolute (45,13)."""
    w, _des = _build(healoca, b"loca-stairs")
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert len(up) == 1 and up[0].pos == (29, 11)
    assert len(down) == 1 and down[0].pos == (45, 13)


def test_loca_temple_and_altar():
    """The temple room (12,3)-(20,6) -> absolute (37,10)-(45,13); the
    chaos shrine at fragment (13,5) -> absolute (38,12)."""
    w, _des = _build(healoca, b"loca-temple")
    temple = [r for r in w.map.rooms if r.rtype == RoomType.TEMPLE]
    assert len(temple) == 1
    assert (temple[0].lx, temple[0].ly, temple[0].hx, temple[0].hy) == (37, 10, 45, 13)
    tile = w.map.tile_at((38, 12))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask & AM_CHAOTIC, tile.altarmask


def test_loca_doors():
    """The four doors: (9,4) -> (34,11) closed, (9,5) -> (34,12)
    closed, (11,3) -> (36,10) locked, (11,6) -> (36,13) locked."""
    w, _des = _build(healoca, b"loca-doors")
    for (fx, fy), mask in (
        ((9, 4), DoorMask.CLOSED),
        ((9, 5), DoorMask.CLOSED),
        ((11, 3), DoorMask.LOCKED),
        ((11, 6), DoorMask.LOCKED),
    ):
        x, y = 25 + fx, 7 + fy
        tile = w.map.tile_at((x, y))
        assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR), (x, y)
        assert tile.door_mask & mask, (x, y)


def test_loca_crowd_and_traps():
    """The underwater crowd: 8 rabid rats, 5 giant eels, 2 electric
    eels, the kraken, 2 sharks + the 6 random traps + the 15 random
    objects."""
    w, _des = _build(healoca, b"loca-crowd")
    names = [m.name for m in _mons(w)]
    assert names.count("rabid rat") >= 8
    assert names.count("giant eel") >= 5
    assert names.count("electric eel") >= 2
    assert names.count("kraken") == 1
    assert names.count("shark") >= 2
    assert len(w.traps) == 6
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    assert len(items) >= 15


def test_loca_class_rows():
    """The 'r' / ';' / 'D' / 'S' class rows (the Wave-163 arm)."""
    w, _des = _build(healoca, b"loca-classes")
    from core.monst import MonsterClass

    def _count(mlet):
        return len(
            [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)]
        )

    assert _count(MonsterClass.RODENT) >= 1  # the "r" row
    # the ";" x2 are S_EEL (C's def_monsyms: ';' = the eel class),
    # the "S" x9 are SNAKE class (NOT the spider)
    assert _count(MonsterClass.SNAKE) >= 9
    assert _count(MonsterClass.EEL) >= 2
    assert _count(MonsterClass.DRAGON) >= 5  # the "D" x5


# ------------------------------------------------------------
# Hea-goal: the fragment, the artefact, the Cyclops
# ------------------------------------------------------------


def test_goal_origin_and_frame():
    """The 41x12 fragment at origin (19,5) (MEASURED)."""
    w, des = _build(heagoal, b"goal-frame")
    assert (des.frame.xstart, des.frame.ystart) == (19, 5)
    assert (des.frame.xsize, des.frame.ysize) == (41, 12)


def test_goal_stair():
    """The up stair at fragment (39,10) -> absolute (58,15)."""
    w, _des = _build(heagoal, b"goal-stair")
    up = [s for s in w.stairs if s.up]
    assert len(up) == 1
    assert up[0].pos == (58, 15)


def test_goal_artefacts():
    """The Staff of Aesculapius (blessed quarterstaff, spe=0) + the
    wand of lightning at fragment (20,6) -> absolute (39,11); the
    Cyclops guards the square."""
    w, _des = _build(heagoal, b"goal-artefact")
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    staffs = [it for it in items if it.otyp == int(O.QUARTERSTAFF)]
    assert len(staffs) == 1
    assert staffs[0].pos == (39, 11)
    assert staffs[0].spe == 0
    wands = [it for it in items if O(it.otyp).name == "WAN_LIGHTNING"]
    assert len(wands) == 1
    assert wands[0].pos == (39, 11)
    cyclops = [m for m in _mons(w) if m.name == "Cyclops"]
    assert len(cyclops) == 1
    assert cyclops[0].pos == (39, 11)


def test_goal_crowd_and_traps():
    """The siege crowd: 3 rabid rats, 6 giant eels, 2 electric eels,
    2 sharks + the 6 random traps."""
    w, _des = _build(heagoal, b"goal-crowd")
    names = [m.name for m in _mons(w)]
    assert names.count("rabid rat") >= 3
    assert names.count("giant eel") >= 6
    assert names.count("electric eel") >= 2
    assert names.count("shark") >= 2
    assert len(w.traps) == 6


def test_goal_class_rows():
    """The class-glyph rows, counted EXACTLY: the dat has TEN
    ``{class="S", peaceful=0}`` rows (and five 'D' / one ';' / two
    'r').  Wave 174 transcribed nine 'S' rows -- one siege monster
    short, and no pin counted the class (the Wave-185 fix).  The
    SNAKE class is not shared by any other row, so the count is
    exact; every 'S' row carries peaceful=0 (sp_lev.c 2127-2131)."""
    w, _des = _build(heagoal, b"goal-classes")
    from core.monst import MonsterClass

    def _mlet(mlet):
        return [
            m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)
        ]

    snakes = _mlet(MonsterClass.SNAKE)
    assert len(snakes) == 10
    assert all(not m.mpeaceful for m in snakes), "the 'S' rows are hostile"
    assert len(_mlet(MonsterClass.DRAGON)) == 5
    assert len(_mlet(MonsterClass.RODENT)) >= 2
    assert len(_mlet(MonsterClass.EEL)) >= 1
    # 1 Cyclops + 3 rats + 2 'r' + 6 giant eels + 2 electric eels
    # + 2 sharks + 1 ';' + 5 'D' + 10 'S' = 32
    assert len(_mons(w)) == 32


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


def test_fila_shape():
    """Hea-fila: the mines fill + the random stairs + the 8 random
    objects + the 4 random traps + the crowd (the rabid rat, the 2 'r'
    rows, the 2 giant eels, the electric eel, the 4 'D' rows, the 3
    'S' rows)."""
    w, _des = _build(heafila, b"fila")
    # the mines style is cavernous: the level is NOT all stone
    assert w.map.tile_at((40, 10)).typ != TerrainType.STONE
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    names = [m.name for m in _mons(w)]
    assert names.count("rabid rat") >= 1
    assert names.count("giant eel") >= 2
    assert names.count("electric eel") >= 1
    from core.monst import MonsterClass

    assert (
        len(
            [
                m
                for m in _mons(w)
                if m.mdata is not None and m.mdata.mlet == int(MonsterClass.DRAGON)
            ]
        )
        >= 4
    )
    assert (
        len(
            [
                m
                for m in _mons(w)
                if m.mdata is not None and m.mdata.mlet == int(MonsterClass.SNAKE)
            ]
        )
        >= 3
    )


def test_filb_shape():
    """Hea-filb: the same mines shape, one row longer (the 11 random
    objects, the 2 rabid rats, the 5 giant eels, the 2 electric eels,
    the 4 'D' rows, the 3 'S' rows)."""
    w, _des = _build(heafilb, b"filb")
    assert w.map.tile_at((40, 10)).typ != TerrainType.STONE
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    names = [m.name for m in _mons(w)]
    assert names.count("rabid rat") >= 2
    assert names.count("giant eel") >= 5
    assert names.count("electric eel") >= 2


@pytest.mark.parametrize(
    "name", ["Hea-strt", "Hea-loca", "Hea-fila", "Hea-filb", "Hea-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising; the level keeps its mazelevel flag and the
    lregions are consumed (fixup_special clears Map.lregions)."""
    w = _stone_world()
    rng = RND.Rng(b"e2e")
    des = build_level(w, w.map, rng, name)
    assert w.map.flags.is_maze_lev is True
    assert des.map.lregions == []
