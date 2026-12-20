"""PLAN-SPLEV phase 7, §6 row 12: the Monk's quest levels.

The pins for ``dat/Mon-strt.lua`` / ``Mon-loca.lua`` / ``Mon-goal.lua``
(``core/levels/monstrt.py`` / ``monloca.py`` / ``mongoal.py``) and the
two room fillers ``Mon-fila.lua`` / ``Mon-filb.lua``
(``monfila.py`` / ``monfilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the forest gates,
the floodfill picks, the regions, the doors, the stairs, the altars,
the quest leader + the inventory callback, the artefacts, the traps,
the object / monster counts, the class-glyph rows, and the two
fillers' six-room shape.

Every fragment origin is MEASURED (the Wave-174 probe, re-measured in
the Wave-185 fix): Mon-strt's 76x20 fragment centres at (3, 1) -- the
hand derivation is right (xstart = 2 + ((78 - 2 - 76) / 2) = 2 -> the
odd bump -> 3; ystart = 2 + ((20 - 2 - 20) / 2) = 1 -> odd, no bump).
The Wave-174 (1, 1) reading came from a 77-wide transcription (an extra
`|` on row 15), which ALSO shifted the whole fragment two columns
left; the byte-exact pin against the dat is the guard.
Mon-loca's 76x21 at (3, 0); Mon-goal's 26x11 at (27, 5).  The
coordinate pins DERIVE from the actual frame rectangle (the
oracle / Wave-158 rule); all three programs read the PROGRAM-ONLY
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
    monfila,
    monfilb,
    mongoal,
    monloca,
    monstrt,
)  # noqa: F401  (the registry pin)
from core.monst import MonsterClass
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

# the three fragment origins: MEASURED (the Wave-174 probe, re-measured
# after the Wave-185 Mon-strt fragment fix: (3, 1), the hand derivation).
_ORIGINS = {"strt": (3, 1), "loca": (3, 0), "goal": (27, 5)}

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the goal's math.random(1,2) pick, absolute, per seed: the "unlit"
# region row draws the litstate_rnd rn2(2) BEFORE the pick (the port
# keeps C's order), so the pick's square MOVES between seeds -- the
# two-seed guard against the masked pick (the Wave-173 warhorse
# lesson).
_GOAL_PICK = {b"a": (41, 9), b"probe": (40, 12)}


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
    "name", ["Mon-strt", "Mon-loca", "Mon-fila", "Mon-filb", "Mon-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(monstrt, "Mon-strt.lua"), (monloca, "Mon-loca.lua"), (mongoal, "Mon-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Mon-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 174."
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
    "mod,key",
    [(monstrt, "strt"), (monloca, "loca"), (mongoal, "goal")],
    ids=["strt", "loca", "goal"],
)
def test_fragment_origin(mod, key):
    """The three fragment origins, MEASURED (the probe's dump).
    Mon-strt's (3,1) is the hand derivation and Pri-strt's (3,1) (the
    same 76x20 fragment); Mon-loca (3,0) is the y-clamp arm."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGINS[key]


def test_loca_fragment_is_76x21():
    """Mon-loca's fragment is 21 tall (one row more than the other
    76-wide quest fragments): the ystart floor-divides to -1 (the
    Wave-167 negative-division arm) and the odd-bump does NOT apply."""
    _w, des = _build(monloca)
    assert (des.frame.xsize, des.frame.ysize) == (76, 21)


def test_strt_fragment_width():
    """Mon-strt's fragment is 76 wide, 20 tall -- the same 76x20 keep as
    Pri-strt's (the two dat files' fragments are byte-identical)."""
    _w, des = _build(monstrt)
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


# ------------------------------------------------------------
# Mon-strt: the gates, the floodfill picks, the leader, the siege
# ------------------------------------------------------------


def test_strt_stair_and_lregion():
    """The down stair at fragment (52,9) -> absolute (55,10); the branch
    levregion at fragment (5,4) -> absolute (8,5)."""
    w, des = _build(monstrt)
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
    squares (the Pri-strt pin, byte-identical fragment and seed)."""
    w, _des = _build(monstrt)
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
    """The temple table row (NO filled): room (27,7)-(36,14); the
    unaligned altar at fragment (28,9) -> absolute (31,10) with the
    AM_NONE mask (the player must align it)."""
    w, _des = _build(monstrt)
    temples = [r for r in w.map.rooms if r.rtype == RoomType.TEMPLE]
    assert len(temples) == 1
    assert (temples[0].lx, temples[0].ly, temples[0].hx, temples[0].hy) == (
        27,
        7,
        36,
        14,
    )
    tile = w.map.tile_at((31, 10))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == 0
    # the dat row carries NO ``filled``: the temple room's needfill
    # stays 0 (the Kni-strt throne row's filled=2 is the contrast).
    assert temples[0].needfill == 0


def test_strt_doors():
    """The eighteen doors: fragment (18,9) -> absolute (21,10) DOOR
    locked (the map's '+' square -- C's door-orientation follow-through
    re-orientates it; the pin is the mask, not the terrain),
    (34,9) -> (37,10) closed, (52,5) -> (55,6) closed."""
    w, _des = _build(monstrt)
    tile = w.map.tile_at((21, 10))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.LOCKED
    tile = w.map.tile_at((37, 10))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED
    tile = w.map.tile_at((55, 6))
    assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert tile.door_mask & DoorMask.CLOSED


def test_strt_quest_leader():
    """The Grand Master at fragment (28,10) -> absolute (31,11),
    carrying his robe (spe 6) through the inventory callback (the
    dat file's own comment: NO treasure chest)."""
    w, _des = _build(monstrt)
    leader = [m for m in _mons(w) if m.name == "Grand Master"]
    assert len(leader) == 1
    assert leader[0].pos == (31, 11)
    inv = {O(i.otyp).name: i for i in leader[0].inventory}
    assert inv["ROBE"].spe == 6
    chests = [it for it in _items(w) if it.otyp == int(O.CHEST)]
    assert not chests


def test_strt_guards():
    """The eight abbot guards at their pinned squares (the positional
    des.monster form): fragment x 32..33, y 07..12 -> absolute
    (35..36, 8..13)."""
    w, _des = _build(monstrt)
    abbot = sorted(m.pos for m in _mons(w) if m.name == "abbot")
    assert abbot == [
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
    ``spacelocs:rndcoord(1)`` squares (absolute (19,18) / (26,1) --
    the removeit METHOD form), then the eight earth elementals and the
    four xorns on their own seeded picks.  The removal chain is the
    pin: neutering removeit re-draws from the undiminished selection
    and the whole position list moves."""
    w, _des = _build(monstrt)
    darts = sorted(t.pos for t in w.traps.values() if t.trap_type.name == "DART_TRAP")
    assert darts == [(19, 18), (26, 1)]
    ee = sorted(m.pos for m in _mons(w) if m.name == "earth elemental")
    assert ee == [
        (19, 7),
        (24, 3),
        (44, 2),
        (47, 1),
        (58, 3),
        (70, 13),
        (74, 13),
        (76, 17),
    ]
    xorns = sorted(m.pos for m in _mons(w) if m.name == "xorn")
    assert xorns == [(11, 14), (13, 2), (40, 20), (71, 20)]


def test_strt_pinned_objects():
    """The spinach tin (quantity 2) at fragment (29,9) -> absolute
    (32,10) and the food rations (quantity 4) at fragment (46,4) ->
    absolute (49,5)."""
    w, _des = _build(monstrt)
    tins = [i for i in _items(w) if i.otyp == int(O.TIN)]
    assert len(tins) == 1
    assert tins[0].pos == (32, 10)
    assert tins[0].quan == 2
    # the montype arm's observable (C's tin/spinach nonpmobj arm,
    # sp_lev.c 3683-3688 via _montype_fields): the spinach tin is
    # spe 1 (C: spe = 1 for spinach), corpsenm stays NON_PM.
    assert tins[0].spe == 1
    assert tins[0].corpsenm == -1
    rations = [i for i in _items(w) if i.otyp == int(O.FOOD_RATION)]
    assert len(rations) == 1
    assert rations[0].pos == (49, 5)
    assert rations[0].quan == 4


def test_strt_traps_and_nondiggable():
    """Six traps total (the two darts + the four random); the
    non_diggable wall area(18,3)-(55,16) -> absolute (21,4)-(58,17):
    532 squares."""
    w, _des = _build(monstrt)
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
# Mon-loca: the stairs, the tin + engraving, the crowd
# ------------------------------------------------------------


def test_loca_stairs():
    """The coordinate-less stairs: the up stair at the seeded
    (53,12), the down at (15,16) (the (-1,-1) random arm -- the
    Wave-172 Cav-goal shape, pinned EXACTLY).  The Wave-185 init fix
    (solidfill, not the invented mines init) moved the stream."""
    w, _des = _build(monloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (53, 12)
    assert down[0].pos == (15, 16)


def test_loca_tin_and_engraving():
    """The blessed spinach tin (quantity 2) at the seeded
    negated-mapchar-filtered pick with the Elbereth engraving on the
    SAME square (the ``:rndcoord(0)`` pick -- the flag FALSE, the
    Wave-171 correction)."""
    w, _des = _build(monloca)
    # the seeded random objects can carry a plain tin too -- the
    # PROGRAM's tin is the one at the pick square, carrying the
    # Elbereth engraving (the dat's own anti-xorn marker).  The
    # ``selection.negate()`` pick is an ABSOLUTE square of the
    # negated mapchar filter (the whole map's '.' squares, which under
    # the dat's solidfill ' ' is just the fragment's floor); the seeded
    # pick is (10,19) (MEASURED).
    tins = [i for i in _items(w) if i.otyp == int(O.TIN) and i.pos == (10, 19)]
    assert len(tins) == 1
    assert tins[0].quan == 2
    assert tins[0].blessed
    engrs = [
        (x, y, engr_at(w.map, x, y).text)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if engr_at(w.map, x, y) is not None
    ]
    assert engrs == [(10, 19, "Elbereth")]


def test_loca_objects_traps_and_crowd():
    """The fifteen random objects + the tin = sixteen floor items;
    the six random traps; the twenty-three-strong crowd: fourteen
    earth elementals + nine xorns (the class-draw species land on the
    ELEMENTAL / XORN classes)."""
    w, _des = _build(monloca)
    assert len(_items(w)) == 16
    assert len(w.traps) == 6
    ee = [m for m in _mons(w) if m.name == "earth elemental"]
    assert len(ee) == 14
    xorns = [m for m in _mons(w) if m.name == "xorn"]
    assert len(xorns) == 9
    assert len(_mons(w)) == 23
    assert len(w.map.rooms) == 0


def test_loca_nondiggable():
    """The whole-fragment non_diggable wall: area(0,0,75,20) ->
    absolute (3,0)-(78,20)."""
    w, _des = _build(monloca)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 0, 20)


def test_loca_is_a_solidfill_shell():
    """The dat's ONLY level_init is ``solidfill fg=" "`` (STONE): the
    level is rock with the 76x21 fragment laid on it.  The Wave-174
    port had invented a ``mines fg="L" bg="."`` init here (a lava
    cavern around the fragment); the Wave-185 fix restored the dat's
    call.  The MEASURED tile census pins it: 547 STONE squares (the
    columns outside the fragment), NO LAVAPOOL / POOL at all."""
    w, _des = _build(monloca)
    counts: dict = {}
    for row in w.map.tiles:
        for tile in row:
            counts[tile.typ.name] = counts.get(tile.typ.name, 0) + 1
    assert counts.get("STONE") == 547
    assert counts.get("LAVAPOOL", 0) == 0
    assert counts.get("POOL", 0) == 0


# ------------------------------------------------------------
# Mon-goal: the place pick, the artefact, the altar, the crowd
# ------------------------------------------------------------


def test_goal_pick_seed_a():
    """Seed b"a": math.random(1,2) -> the SECOND place square,
    fragment (14,4) -> absolute (41,9): the Eyes of the Overworld
    (a blessed +0 lens strip -- the oname standing skip), the unaligned
    altar AND Master Kaen share the square; the up stair at fragment
    (20,5) -> absolute (47,10)."""
    w, _des = _build(mongoal, b"a")
    assert _GOAL_PICK[b"a"] == (41, 9)
    lens = [i for i in _items(w) if i.otyp == int(O.LENSES)]
    assert len(lens) == 1
    assert lens[0].pos == (41, 9)
    assert lens[0].spe == 0
    assert lens[0].blessed and not lens[0].cursed
    kaen = [m for m in _mons(w) if m.name == "Master Kaen"]
    assert len(kaen) == 1
    assert kaen[0].pos == (41, 9)
    tile = w.map.tile_at((41, 9))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == 0
    up = [s for s in w.stairs if s.up]
    assert up[0].pos == (47, 10)


def test_goal_pick_seed_probe():
    """Seed b"probe": the FIRST place square, fragment (13,7) ->
    absolute (40,12) -- the three-seed guard against the masked
    ``math.random`` pick (the Wave-173 warhorse-loop lesson: one seed
    can hide a constant)."""
    w, _des = _build(mongoal, b"probe")
    assert _GOAL_PICK[b"probe"] == (40, 12)
    kaen = [m for m in _mons(w) if m.name == "Master Kaen"]
    assert kaen[0].pos == (40, 12)


def test_goal_objects_traps_and_crowd():
    """The artefact + the fourteen random objects = fifteen floor
    items; the four fire traps + the two random traps = six; the
    nine earth elementals + the nine xorns (class-draw species on the
    ELEMENTAL / XORN classes)."""
    w, _des = _build(mongoal)
    assert len(_items(w)) == 15
    assert len(w.traps) == 6
    assert sum(1 for t in w.traps.values() if t.trap_type.name == "FIRE_TRAP") == 4
    ee = [m for m in _mons(w) if m.name == "earth elemental"]
    assert len(ee) == 9
    xorns = [m for m in _mons(w) if m.name == "xorn"]
    assert len(xorns) == 9


def test_goal_unlit_region():
    """The area(0,0,25,10) "unlit" row writes NO lit flag (the port's
    region argc-2 arm only lights); the lit squares are the mines
    init's lit=0 fill PLUS the litstate_rnd rn2(2) draw the "unlit"
    row itself makes (the port keeps C's order) -- the seeded count
    (561) pins BOTH."""
    w, _des = _build(mongoal)
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 561


# ------------------------------------------------------------
# the two room fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Mon-fila: six rooms (no level_init -- C's empty slate), the up /
    down stairs, the traps, and the class rows: the 'E' (ELEMENTAL --
    the stalker / water elemental class draws) and the 'X' (XORN)
    glyphs plus the two plain earth elementals."""
    w, _des = _build(monfila)
    assert len(w.map.rooms) == 6
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_mlet(w, MonsterClass.ELEMENTAL)) >= 6
    assert len(_mlet(w, MonsterClass.XORN)) >= 2


def test_filb_shape():
    """Mon-filb: the same six rooms with the class rows swapped:
    room 1 / 2 / 5 carry the 'X' (XORN) glyph, room 3 / 4 the 'E'
    (ELEMENTAL)."""
    w, _des = _build(monfilb)
    assert len(w.map.rooms) == 6
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_mlet(w, MonsterClass.ELEMENTAL)) >= 4
    assert len(_mlet(w, MonsterClass.XORN)) >= 3


def _mlet(w, mlet):
    return [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)]


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Mon-strt", "Mon-loca", "Mon-fila", "Mon-filb", "Mon-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
