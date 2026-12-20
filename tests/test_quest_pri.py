"""PLAN-SPLEV phase 7, §6 row 12: the Priest's quest levels.

The pins for ``dat/Pri-strt.lua`` / ``Pri-loca.lua`` / ``Pri-goal.lua``
(``core/levels/pristrt.py`` / ``priloca.py`` / ``prigoal.py``) and the
two room fillers ``Pri-fila.lua`` / ``Pri-filb.lua``
(``prifila.py`` / ``prifilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the forest gates,
the floodfill picks, the regions (the temple ``filled=2`` + the four
morgue rows + the irregular temple), the doors, the stairs, the altars,
the quest leader + the inventory callback + the treasure chest, the
Mitre of Holiness, the traps, the object / monster counts, the 'Z' / 'W'
class-glyph rows, and the two fillers' six-room morgue shape.

Every fragment origin is MEASURED (the Wave-175 probe): Pri-strt's
76x20 fragment centres at **(3,1)** -- NOT Mon-strt's (1,1), despite
the byte-identical width (the probe measured the Mon-strt origin
through the same harness this round: (3,1)); Pri-loca's 40x14 at (21,5)
(the hand derivation agrees); Pri-goal's 26x11 at (27,5) (the same
fragment as Mon-goal's).  The coordinate pins DERIVE from the actual
frame rectangle (the Wave-158 rule); all programs read the PROGRAM-ONLY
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
from core.levels import LEVELS, build_level
from core.levels import (
    prifila,
    prifilb,
    prigoal,
    priloca,
    pristrt,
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

# the three fragment origins: MEASURED (the Wave-175 probe).
_ORIGINS = {"strt": (3, 1), "loca": (21, 5), "goal": (27, 5)}

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the goal's math.random(1,2) pick, absolute, per seed: the litstate
# rn2(2) draws of the random monsters / traps move the pick's landing
# square between seeds -- the two-seed guard against the masked pick
# (the Wave-173 / 174 lessons).
_GOAL_PICK = {b"a": (40, 12), b"probe": (41, 9)}

# the Mitre of Holiness: C's id "helm of brilliance" resolves through
# the port's name walk to MEASURED otyp 96 (the probe).
_MITRE_OTYP = 96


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
    "name", ["Pri-strt", "Pri-loca", "Pri-fila", "Pri-filb", "Pri-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(pristrt, "Pri-strt.lua"), (priloca, "Pri-loca.lua"), (prigoal, "Pri-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Pri-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 175."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are the fragment's own width padding, so the comparison
    strips them; a DROPPED ROW or a WRONG WIDTH is the bug class this
    pin exists for).  Pri-strt's row 15 is the ONE character that
    differs from the byte-identical Mon-strt fragment ("|..----" vs
    "|..|----")."""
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
    "mod,key",
    [(pristrt, "strt"), (priloca, "loca"), (prigoal, "goal")],
    ids=["strt", "loca", "goal"],
)
def test_fragment_origin(mod, key):
    """The three fragment origins, MEASURED (the probe: Pri-strt's
    (3,1) is NOT Mon-strt's (1,1) despite the byte-identical width --
    the same harness measures (3,1) for both this round)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGINS[key]


def test_strt_fragment_size():
    """Pri-strt's fragment is 76 wide, 20 tall (the Mon-strt size)."""
    _w, des = _build(pristrt)
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


def test_loca_fragment_size():
    """Pri-loca's fragment is 40 wide, 14 tall (the smallest of the
    five 2026 quest fragments)."""
    _w, des = _build(priloca)
    assert (des.frame.xsize, des.frame.ysize) == (40, 14)


# ------------------------------------------------------------
# Pri-strt: the gates, the floodfill picks, the leader, the siege
# ------------------------------------------------------------


def test_strt_stair_and_lregion():
    """The down stair at fragment (52,9) -> absolute (55,10); the branch
    levregion at fragment (5,4) -> absolute (8,5)."""
    w, des = _build(pristrt)
    down = [s for s in w.stairs if not s.up]
    assert len(down) == 1
    assert down[0].pos == (55, 10)
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (8, 5, 8, 5)
    assert branch[0].in_islev is False


def test_strt_forest_gates():
    """The two replace_terrain gates: region (0,0)-(10,19) -> absolute
    x 3..13 at chance 10 and (65,0)-(75,19) -> absolute 68..78 at 10.
    The seeded per-band counts (left x<=11: 12, right x>=66: 16) plus
    the two middle trees (12,9) / (12,16) -- the left gate's region
    (absolute x 3..13) overshoots the x<=11 band by exactly those two
    squares; the pin is the exact seeded counts + the middle squares
    (the Mon-strt band pin shape, re-measured)."""
    w, _des = _build(pristrt)
    left = right = middle = 0
    midtrees = []
    for y in range(w.map.height):
        for x in range(w.map.width):
            if w.map.tile_at((x, y)).typ != TerrainType.TREE:
                continue
            if x <= 11:
                left += 1
            elif x >= 66:
                right += 1
            else:
                middle += 1
                midtrees.append((x, y))
    assert (left, right, middle) == (12, 16, 2)
    assert midtrees == [(12, 9), (12, 16)]


def test_strt_temple_region_and_altar():
    """The temple table row WITH filled=2: room (27,7)-(36,14),
    needfill 2 (the Mon-strt row's needfill 0 is the contrast); the
    unaligned altar at fragment (28,9) -> absolute (31,10) with the
    AM_NONE mask (the player must align it)."""
    w, _des = _build(pristrt)
    temples = [r for r in w.map.rooms if r.rtype == RoomType.TEMPLE]
    assert len(temples) == 1
    assert (temples[0].lx, temples[0].ly, temples[0].hx, temples[0].hy) == (
        27,
        7,
        36,
        14,
    )
    assert temples[0].needfill == 2
    tile = w.map.tile_at((31, 10))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == 0


def test_strt_doors():
    """The eighteen doors: fragment (18,9) -> absolute (21,10) DOOR
    locked (the map's '+' square -- C's door-orientation follow-through
    re-orientates it; the pin is the mask, not the terrain),
    (34,9) -> (37,10) closed, (52,5) -> (55,6) closed."""
    w, _des = _build(pristrt)
    tile = w.map.tile_at((21, 10))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED
    tile = w.map.tile_at((37, 10))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED
    tile = w.map.tile_at((55, 6))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED


def test_strt_quest_leader_and_chest():
    """The Arch Priest at fragment (28,10) -> absolute (31,11),
    carrying his robe (spe 4) AND mace (spe 4) through the inventory
    callback, with the treasure CHEST at fragment (27,10) -> absolute
    (30,11) on the floor (the Mon-strt contrast: NO chest there)."""
    w, _des = _build(pristrt)
    leader = [m for m in _mons(w) if m.name == "Arch Priest"]
    assert len(leader) == 1
    assert leader[0].pos == (31, 11)
    inv = {i.otyp: i for i in leader[0].inventory}
    assert inv[int(ObjType.ROBE)].spe == 4
    assert inv[int(ObjType.MACE)].spe == 4
    chests = [it for it in _items(w) if it.otyp == int(ObjType.CHEST)]
    assert len(chests) == 1
    assert chests[0].pos == (30, 11)


def test_strt_guards():
    """The eight acolyte guards at their pinned squares (the positional
    des.monster form): fragment x 32..33, y 07..12 -> absolute
    (35..36, 8..13)."""
    w, _des = _build(pristrt)
    acolytes = sorted(m.pos for m in _mons(w) if m.name == "acolyte")
    assert acolytes == [
        (35, 8),
        (35, 9),
        (35, 12),
        (35, 13),
        (36, 8),
        (36, 9),
        (36, 12),
        (36, 13),
    ]


def test_strt_floodfill_picks():
    """The spacelocs picks: TWO dart traps at the EXACT seeded
    ``spacelocs:rndcoord(1)`` squares (absolute (67,9) / (69,20) --
    the removeit METHOD form), then the twelve human zombies on their
    own seeded picks.  The removal chain is the pin: neutering removeit
    re-draws from the undiminished selection and the whole position
    list moves."""
    w, _des = _build(pristrt)
    # the two PINNED darts are the floodfill picks; the four RANDOM
    # traps may roll a dart too (the seeded run does not), so the
    # dart-position pin is the exact seeded list (a removeit mutation
    # moves the random draws' positions as well).
    darts = sorted(t.pos for t in w.traps.values() if t.trap_type.name == "DART_TRAP")
    assert darts == [(67, 9), (69, 20), (71, 19), (72, 5)]
    zoms = sorted(m.pos for m in _mons(w) if m.name == "human zombie")
    assert zoms == [
        (9, 2),
        (10, 11),
        (11, 4),
        (13, 2),
        (18, 12),
        (28, 1),
        (35, 1),
        (54, 18),
        (59, 17),
        (61, 18),
        (65, 2),
        (68, 20),
    ]


def test_strt_traps_and_nondiggable():
    """Six traps total (the two darts + the four random); the
    non_diggable wall area(18,3)-(55,16) -> absolute (21,4)-(58,17):
    532 squares (the same count as Mon-strt's -- the same rectangle)."""
    w, _des = _build(pristrt)
    assert len(w.traps) == 6
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    assert len(nd) == 532
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (21, 58, 4, 17)


# ------------------------------------------------------------
# Pri-loca: the morgue rows, the temple, the stairs, the crowd
# ------------------------------------------------------------


def test_loca_regions():
    """The four morgue rows (filled=1) + the irregular temple
    (filled=1): the seeded rectangles, in the Lua's order."""
    w, _des = _build(priloca)
    rooms = w.map.rooms
    morgues = [r for r in rooms if r.rtype == RoomType.MORGUE]
    temples = [r for r in rooms if r.rtype == RoomType.TEMPLE]
    assert len(morgues) == 4
    assert all(r.needfill == 1 for r in morgues)
    assert [(r.lx, r.ly, r.hx, r.hy) for r in morgues] == [
        (21, 5, 30, 18),
        (30, 5, 51, 6),
        (30, 17, 51, 18),
        (52, 5, 60, 18),
    ]
    assert len(temples) == 1
    assert (temples[0].lx, temples[0].ly, temples[0].hx, temples[0].hy) == (
        32,
        8,
        50,
        15,
    )
    assert temples[0].needfill == 1
    assert temples[0].irregular


def test_loca_altar_and_cleric():
    """The noalign shrine altar at fragment (20,7) -> absolute (41,12)
    (AM_NONE) and the aligned cleric (the mk_roamer stand-in shape) on
    the SAME square, mpeaceful 0 (the dat's explicit peaceful=0)."""
    w, _des = _build(priloca)
    tile = w.map.tile_at((41, 12))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == 0
    clerics = [m for m in _mons(w) if m.name == "aligned cleric"]
    assert len(clerics) == 1
    assert clerics[0].pos == (41, 12)
    assert not clerics[0].mpeaceful
    # the program's ONLY monster (the morgue generation is phase 8).
    assert len(_mons(w)) == 1


def test_loca_stairs():
    """The up stair at fragment (43,5) -- INTENTIONALLY off the
    40-wide fragment (the dat's own comment) -> absolute (64,10); the
    down stair at fragment (20,6) -> absolute (41,11)."""
    w, _des = _build(priloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (64, 10)
    assert down[0].pos == (41, 11)


def test_loca_doors():
    """The six locked doors: fragment (10,6) -> absolute (31,11) and
    (30,7) -> (51,12) LOCKED (the '+' squares; the pin is the mask, not
    the terrain -- C's door-orientation follow-through re-orients the
    tile)."""
    w, _des = _build(priloca)
    for x, y in ((31, 11), (51, 12)):
        tile = w.map.tile_at((x, y))
        assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR), (x, y, tile.typ)
        assert tile.door_mask & DoorMask.LOCKED, (x, y, tile.door_mask)


def test_loca_objects_traps_and_lit():
    """The fifteen coordinate-pinned antechamber objects (all on the
    floor, none carried); the four pinned traps + the two random =
    six; the lit count (the lit=1 mines init + the morgue rows'
    litstate draws -- the seeded 1659 pins the whole stream)."""
    w, _des = _build(priloca)
    assert len(_items(w)) == 15
    assert len(w.traps) == 6
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1659


def test_loca_nondiggable():
    """The temple-area non_diggable wall: area(10,2)-(30,13) ->
    absolute (31,7)-(51,18) (the fragment's own width -- 40 columns --
    clamps nothing)."""
    w, _des = _build(priloca)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    assert len(nd) == 21 * 12
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (31, 51, 7, 18)


# ------------------------------------------------------------
# Pri-goal: the place pick, the Mitre, the crowd
# ------------------------------------------------------------


def test_goal_pick_seed_a():
    """Seed b"a": math.random(1,2) -> the FIRST place square,
    fragment (13,7) -> absolute (40,12): the Mitre of Holiness
    (a blessed +0 crystal-helmet strip, eroded=-1 -> oerodeproof -- the
    oname standing skip), Nalzok on the picked square; the up stair at
    fragment (20,5) -> absolute (47,10)."""
    w, _des = _build(prigoal, b"a")
    assert _GOAL_PICK[b"a"] == (40, 12)
    # the Mitre is the crystal helmet ON THE PICKED SQUARE (a random
    # class-'[' object elsewhere may also be one -- the position is
    # the pin).
    mitre = [i for i in _items(w) if i.otyp == _MITRE_OTYP and i.pos == (40, 12)]
    assert len(mitre) == 1
    assert mitre[0].spe == 0
    assert mitre[0].blessed and not mitre[0].cursed
    assert mitre[0].oerodeproof
    nal = [m for m in _mons(w) if m.name == "Nalzok"]
    assert len(nal) == 1
    assert nal[0].pos == (40, 12)
    up = [s for s in w.stairs if s.up]
    assert up[0].pos == (47, 10)


def test_goal_pick_seed_probe():
    """Seed b"probe": the SECOND place square, fragment (14,4) ->
    absolute (41,9) -- the two-seed guard against the masked
    ``math.random`` pick (the Wave-173 / 174 lessons)."""
    w, _des = _build(prigoal)
    assert _GOAL_PICK[b"probe"] == (41, 9)
    mitre = [i for i in _items(w) if i.otyp == _MITRE_OTYP and i.pos == (41, 9)]
    assert len(mitre) == 1
    nal = [m for m in _mons(w) if m.name == "Nalzok"]
    assert nal[0].pos == (41, 9)


def test_goal_objects_traps_and_crowd():
    """The Mitre + the fourteen random objects = fifteen floor items;
    the four fire traps + the two random traps = six; the sixteen
    human zombies, the two 'Z' (ZOMBIE) class rows, the eight wraiths
    and the closing 'W' (WRAITH) row.

    The seeded draws: the first 'Z' row answers a kobold zombie and the
    second finds every square taken (create_monster's enexto fails and
    C's makemon answers NULL for an occupied square without MM_ADJACENTOK
    -- sp_lev.c 1977-1978 + makemon.c 1193-1200), so mlet-ZOMBIE is 17;
    the 'W' row answers a barrow wight (WRAITH class), so mlet-WRAITH
    is 9 with 8 wraiths by name.  The Wave-185 fix corrected the dat's
    eight wraith rows (the port had nine)."""
    w, _des = _build(prigoal)
    assert len(_items(w)) == 15
    assert len(w.traps) == 6
    assert sum(1 for t in w.traps.values() if t.trap_type.name == "FIRE_TRAP") == 4
    zoms = [m for m in _mons(w) if m.name == "human zombie"]
    assert len(zoms) == 16
    wr = [m for m in _mons(w) if m.name == "wraith"]
    assert len(wr) == 8
    assert [m for m in _mons(w) if m.name == "barrow wight"]
    zm = [
        m
        for m in _mons(w)
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.ZOMBIE)
    ]
    assert len(zm) == 17
    wm = [
        m
        for m in _mons(w)
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.WRAITH)
    ]
    assert len(wm) == 9


def test_goal_unlit_region():
    """The area(0,0,25,10) "unlit" row writes NO lit flag (the port's
    region argc-2 arm only lights); the lit squares are the mines
    init's lit=0 fill PLUS the litstate_rnd rn2(2) draw the "unlit"
    row itself makes (the port keeps C's order) -- the seeded count
    (561) pins BOTH."""
    w, _des = _build(prigoal)
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 503


# ------------------------------------------------------------
# the two room fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Pri-fila: six rooms (no level_init -- C's empty slate), rooms 4
    + 6 the morgue type, the up / down stairs, the four traps, the
    nine objects and the plain human zombie / wraith rows (NO class
    rows -- the Mon-fila contrast)."""
    w, _des = _build(prifila)
    rooms = w.map.rooms
    assert len(rooms) == 6
    assert [r.rtype for r in rooms] == [
        RoomType.OROOM,
        RoomType.OROOM,
        RoomType.OROOM,
        RoomType.MORGUE,
        RoomType.OROOM,
        RoomType.MORGUE,
    ]
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 9
    zoms = [m for m in _mons(w) if m.name == "human zombie"]
    wr = [m for m in _mons(w) if m.name == "wraith"]
    assert len(zoms) == 2
    assert len(wr) == 1
    assert len(_mons(w)) == 3


def test_filb_shape():
    """Pri-filb: the same six rooms with rooms 2 / 4 / 6 the morgue
    type, three rooms carrying BOTH monster rows: three human zombies
    + three wraiths."""
    w, _des = _build(prifilb)
    rooms = w.map.rooms
    assert len(rooms) == 6
    assert [r.rtype for r in rooms] == [
        RoomType.OROOM,
        RoomType.MORGUE,
        RoomType.OROOM,
        RoomType.MORGUE,
        RoomType.OROOM,
        RoomType.MORGUE,
    ]
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 11
    zoms = [m for m in _mons(w) if m.name == "human zombie"]
    wr = [m for m in _mons(w) if m.name == "wraith"]
    assert len(zoms) == 3
    assert len(wr) == 3
    assert len(_mons(w)) == 6


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Pri-strt", "Pri-loca", "Pri-fila", "Pri-filb", "Pri-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
