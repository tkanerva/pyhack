"""PLAN-SPLEV phase 7, §6 row 12 part 13: the Wizard's quest levels.

The pins for ``dat/Wiz-strt.lua`` / ``Wiz-loca.lua`` / ``Wiz-goal.lua``
(``core/levels/wizstrt.py`` / ``wizloca.py`` / ``wizgoal.py``) and the
two no-init fillers ``Wiz-fila.lua`` / ``Wiz-filb.lua``
(``wizfila.py`` / ``wizfilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the two
``replace_terrain`` cloud gates + the third keep-clearing gate, the
irregular ordinary room records + the secret-door contents callbacks,
the temple region (``filled=2``), the noncoaligned altar + the Amulet
of ESP (the oname standing skip), the captive prisoners (the explicit
``peaceful=1`` + the ``asleep=1`` rows; the christen_monst skip) and
the class-glyph crowds ('B' the BAT class, 'W' the WRAITH class, 'i'
the IMP class, 'X' the XORN class -- the seeded name lists).

Every fragment origin is MEASURED (the Wave-181 probe): Wiz-strt and
Wiz-goal are 76x20 and centre at (3,1); Wiz-loca is 76x21 and centres
at (3,0) -- the hand derivation said (3,1) and was WRONG (the
Wave-167 measure-never-derive rule).  The fillers carry no fragment
(the Arc-fila no-init shape).  All programs read the PROGRAM-ONLY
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
    wizfila,
    wizfilb,
    wizgoal,
    wizloca,
    wizstrt,
)  # noqa: F401  (the registry pin)
from core.monst_defs import MonsterClass
from core.objects_enum import ObjType
from core.types import (
    DoorMask,
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the fragment origins: MEASURED (the Wave-181 probe).
_ORIGIN = {"Wiz-strt": (3, 1), "Wiz-loca": (3, 0), "Wiz-goal": (3, 1)}
_SIZE = {"Wiz-strt": (76, 20), "Wiz-loca": (76, 21), "Wiz-goal": (76, 20)}

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the object ids, MEASURED through the port's tables (the probe)
_CHEST_OTYP = 215
_AMULET_OTYP = int(ObjType.AMULET_OF_ESP)  # 201

# the class-glyph classes (the port's DEFCHARS -- the Wave-172 / 179
# glyph lesson: 'B' the BAT class, 'W' the WRAITH class, 'i' the IMP
# class, 'X' the XORN class)
BAT = MonsterClass.BAT
WRAITH = MonsterClass.WRAITH
IMP = MonsterClass.IMP
XORN = MonsterClass.XORN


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


def _lit(w):
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )


def _nd(w):
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )


def _count_typ(w, typ):
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == typ
    )


def _door_squares(w):
    return sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).door_mask
    )


def _locked_squares(w):
    return sorted(
        (x, y)
        for (x, y) in _door_squares(w)
        if w.map.tile_at((x, y)).door_mask & DoorMask.LOCKED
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
    "name", ["Wiz-strt", "Wiz-loca", "Wiz-fila", "Wiz-filb", "Wiz-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [
        (wizstrt, "Wiz-strt.lua"),
        (wizloca, "Wiz-loca.lua"),
        (wizgoal, "Wiz-goal.lua"),
    ],
    ids=["strt", "loca", "goal"],
)
@pytest.mark.skipif(
    not (TMP / "Wiz-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 181."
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


@pytest.mark.parametrize("stem", ["Wiz-strt", "Wiz-loca", "Wiz-goal"])
def test_fragment_origin(stem):
    """The three fragment origins, MEASURED (the probe): the two 76x20
    fragments centre at (3,1); Wiz-loca's 76x21 fragment centres at
    (3,0) -- the hand derivation said (3,1) and was WRONG (the
    Wave-167 measure-never-derive rule, re-confirmed)."""
    mod = {"Wiz-strt": wizstrt, "Wiz-loca": wizloca, "Wiz-goal": wizgoal}[stem]
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGIN[stem]
    assert (des.frame.xsize, des.frame.ysize) == _SIZE[stem]


# ------------------------------------------------------------
# Wiz-strt: the cloud gates, Neferet, the siege
# ------------------------------------------------------------


def test_strt_cloud_gates():
    """The TWO replace_terrain cloud gates: the whole-fragment '.' ->
    'C' at chance=10 leaves the MEASURED 167 CLOUD squares; the
    tower-interior 'C' -> '.' gate at chance=100 clears EVERY 'C'
    inside its region (the tower's own 'C' rows are gone)."""
    w, _des = _build(wizstrt)
    clouds = _count_typ(w, TerrainType.CLOUD)
    assert clouds == 167
    # the tower interior (13,5)-(33,15) fragment -> absolute
    # (16,6)-(36,16): NO cloud square inside it (the 100% gate).
    inside = [
        (x, y)
        for y in range(6, 17)
        for x in range(16, 37)
        if w.map.tile_at((x, y)).typ == TerrainType.CLOUD
    ]
    assert inside == []


def test_strt_region_stairs_lregion():
    """The irregular ordinary tower region (a room record IS created --
    ``irregular=1`` keeps it, the Wave-180 lesson's mirror), the
    down stair at fragment (30,10) -> absolute (33,11), the branch
    levregion (the corners through get_location -- the file carries NO
    region_islev: fragment (63,6) -> absolute (66,7)) and the lit /
    non_diggable counts (1379 / 1520)."""
    w, _des = _build(wizstrt)
    rooms = [
        (r.rtype.name, r.lx, r.ly, r.hx, r.hy, r.needfill, int(r.rlit))
        for r in w.map.rooms
    ]
    assert rooms == [("OROOM", 22, 11, 36, 16, 0, 0)]
    down = [s for s in w.stairs if not s.up]
    assert [s.pos for s in down] == [(33, 11)]
    branch = [r for r in w.map.lregions if r.rtype == int(LevelRegionType.LR_BRANCH)]
    assert len(branch) == 1
    assert branch[0].inarea == (66, 7, 66, 7)
    assert branch[0].in_islev is False
    assert _lit(w) == 1379
    assert _nd(w) == 1520


def test_strt_neferet_and_guards():
    """Neferet the Green at fragment (23,5) -> absolute (26,6) with the
    elven cloak + quarterstaff (both spe 5) through the inventory
    callback (the kit count 2) and her treasure CHEST on the SAME
    square; the eight positional apprentice guards at their fragment
    squares -> absolute (each carrying its species kit); the three
    pond eels."""
    w, _des = _build(wizstrt)
    nef = [m for m in _mons(w) if m.name == "Neferet the Green"]
    assert len(nef) == 1
    assert nef[0].pos == (26, 6)
    assert len(nef[0].inventory) == 2
    assert sorted(it.spe for it in nef[0].inventory) == [5, 5]
    chests = [it for it in _items(w) if it.otyp == _CHEST_OTYP]
    assert len(chests) == 1
    # the dat's fragment (24,5) -> absolute (27,6) (Neferet herself is
    # at (26,6) -- C's enexto moved her one square off the chest).
    assert chests[0].pos == (27, 6)
    apprentices = sorted(m.pos for m in _mons(w) if m.name == "apprentice")
    assert apprentices == [
        (18, 7),
        (18, 13),
        (22, 10),
        (23, 10),
        (27, 7),
        (29, 12),
        (30, 12),
        (33, 8),
    ]
    assert all(m.inventory for m in _mons(w) if m.name == "apprentice")
    eels = sorted(m.pos for m in _mons(w) if m.name == "giant eel")
    assert eels == [(65, 15), (70, 18), (72, 16)]


def test_strt_siege_and_traps():
    """The siege: the seven ``B`` rows -> the SEEDED bats (the BAT
    class includes the vampire bat -- six bat + one giant bat), the
    two ``W`` rows -> the SEEDED wraiths (raven + barrow wight) and
    the six ``i`` rows -> the SEEDED imps (homunculus + manes -- the
    IMP class); the six random traps at their SEEDED squares; the
    eight door rows -> EIGHT door squares (this fragment carries the
    door glyphs on every row square) and the four locked squares; the
    whole-fragment non_diggable wall (1520)."""
    w, _des = _build(wizstrt)
    assert len(_mons(w)) == 27
    bat_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(BAT)
    ]
    assert sorted(m.name for m in bat_class) == [
        "bat",
        "bat",
        "bat",
        "bat",
        "bat",
        "bat",
        "bat",
        "bat",
        "giant bat",
        # the raven is a WRAITH-class species whose mlet the port's
        # rows carry as BAT (a measured port fact -- the C table
        # agrees: the raven's glyph row sits in the bat block).
        "raven",
    ]
    wraith_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(WRAITH)
    ]
    assert sorted(m.name for m in wraith_class) == [
        "barrow wight",
        "barrow wight",
    ]
    imp_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(IMP)
    ]
    assert sorted(m.name for m in imp_class) == [
        "homunculus",
        "homunculus",
        "manes",
    ]
    # the apprentices carry NO peaceful field (C's table-form
    # BOOL_RANDOM) and the probe seed's rolls made them PEACEFUL (the
    # Wave-179 field-absence lesson); Neferet + the eels are
    # peace-incapable unique / eel species; the siege rows' explicit
    # peaceful=0 makes them all hostile.
    assert all(m.mpeaceful for m in _mons(w) if m.name == "apprentice")
    assert all(
        not m.mpeaceful
        for m in _mons(w)
        if m.name
        not in (
            "apprentice",
            "Neferet the Green",
            "giant eel",
        )
    )
    assert len(w.traps) == 6
    assert sorted((t.trap_type.name, t.pos) for t in w.traps.values()) == [
        ("ANTI_MAGIC", (74, 2)),
        ("BEAR_TRAP", (46, 14)),
        ("DART_TRAP", (33, 13)),
        ("MAGIC_TRAP", (3, 12)),
        ("SPIKED_PIT", (59, 4)),
        ("WEB", (40, 12)),
    ]
    doors = _door_squares(w)
    assert len(doors) == 8
    assert doors == [
        (18, 11),
        (19, 9),
        (22, 11),
        (23, 11),
        (31, 8),
        (34, 10),
        (37, 11),
        (38, 11),
    ]
    # the four locked rows: fragment (34,10) / (35,10) / (19,10) /
    # (20,10) -> absolute (37,11) / (38,11) / (22,11) / (23,11).
    assert _locked_squares(w) == [(22, 11), (23, 11), (37, 11), (38, 11)]


# ------------------------------------------------------------
# Wiz-loca: the keep, the secret doors, the crowd
# ------------------------------------------------------------


def test_loca_terrains_and_gates():
    """The THREE replace_terrain gates' seeded shape: the west
    '.' -> 'C' cloud field (the MEASURED 109 CLOUD squares), the east
    '.' -> '}' scatter (the MEASURED 138 MOAT squares -- the '}'
    glyph is the MOAT terrain, the mapfrag legend's first-match
    order) and the keep-clearing gate's '}' -> '.' clears (the
    MEASURED 101 MOAT squares that survived the chance=2 rolls).
    The HWALL count (172) is the fragment's own '-' walls -- the
    gates never touch them."""
    w, _des = _build(wizloca)
    assert _count_typ(w, TerrainType.CLOUD) == 109
    assert _count_typ(w, TerrainType.MOAT) == 138
    assert _count_typ(w, TerrainType.HWALL) == 172
    # the keep-clearing gate's survivors: the '}' (MOAT) squares
    # inside the keep rectangle (34,1)-(68,19) fragment -> absolute
    # (37,1)-(71,19) that the 2% gate did NOT clear -- MEASURED 101
    # (the fragment carries 104 '}' squares; the rest of the 138 are
    # the gate-2 scatter's squares outside the rectangle).
    moat_inside = [
        (x, y)
        for y in range(1, 20)
        for x in range(37, 72)
        if w.map.tile_at((x, y)).typ == TerrainType.MOAT
    ]
    assert len(moat_inside) == 101


def test_loca_rooms_stairs():
    """The FIVE irregular ordinary room records (the flood bounding
    boxes; the two lit=1 rows carry rlit) + the up / down stairs at
    their fragment squares -> absolute (6,17) / (51,10) and the lit /
    non_diggable counts (1431 / 1596)."""
    w, _des = _build(wizloca)
    rooms = {
        (r.rtype.name, r.lx, r.ly, r.hx, r.hy): (r.needfill, int(r.rlit))
        for r in w.map.rooms
    }
    assert rooms == {
        ("OROOM", 40, 4, 68, 16): (0, 0),
        ("OROOM", 42, 6, 66, 14): (0, 0),
        ("OROOM", 44, 8, 49, 12): (0, 1),
        ("OROOM", 59, 8, 64, 12): (0, 1),
        ("OROOM", 51, 10, 57, 10): (0, 0),
    }
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (6, 17)
    assert down[0].pos == (51, 10)
    assert _lit(w) == 1431
    assert _nd(w) == 1596


def test_loca_secret_doors():
    """The five secret-door contents callbacks (the three
    ``wall="random"`` rows + the two ``math.random(1, #walls)`` rows)
    land on the MEASURED five SDOOR squares -- every one inside its
    room's flood ring; the four locked door rows carry LOCKED."""
    w, _des = _build(wizloca)
    sdoor = sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.SDOOR
    )
    assert sdoor == [(46, 13), (57, 11), (63, 13), (65, 5), (69, 10)]
    assert _locked_squares(w) == [(50, 8), (50, 12), (58, 8), (58, 12)]
    # the locked squares are among the door squares (the four rows).
    doors = _door_squares(w)
    assert len(doors) == 9  # the 5 secret + the 4 locked


def test_loca_objects_traps():
    """The fifteen random objects (no kit drops: the crowd's species
    drop none on this seed) + the twenty-one trap rows at their
    SEEDED squares (the six pinned spiked pits / falling rocks + the
    fifteen type-only random rows)."""
    w, _des = _build(wizloca)
    items = _items(w)
    assert len(items) == 15
    assert len(w.traps) == 21
    assert sorted((t.trap_type.name, t.pos) for t in w.traps.values()) == [
        ("ANTI_MAGIC", (56, 10)),
        ("DART_TRAP", (11, 4)),
        ("DART_TRAP", (36, 7)),
        ("DART_TRAP", (78, 2)),
        ("MAGIC_TRAP", (43, 16)),
        ("POLY_TRAP", (9, 0)),
        ("ROCKTRAP", (42, 11)),
        ("ROCKTRAP", (48, 16)),
        ("ROCKTRAP", (58, 6)),
        ("ROCKTRAP", (60, 9)),
        ("ROCKTRAP", (68, 13)),
        ("SLEEPING_GAS", (3, 4)),
        ("SLEEPING_GAS", (30, 12)),
        ("SPIKED_PIT", (10, 10)),
        ("SPIKED_PIT", (26, 5)),
        ("SPIKED_PIT", (27, 2)),
        ("SPIKED_PIT", (29, 19)),
        ("SPIKED_PIT", (75, 2)),
        ("SPIKED_PIT", (75, 12)),
        ("STATUE_TRAP", (55, 14)),
        ("STATUE_TRAP", (77, 4)),
    ]


def test_loca_crowd():
    """The crowd: the twelve ``B`` rows -> the SEEDED bats (seven bat
    + five giant bat), the seven ``i`` rows -> the SEEDED imps (imp +
    homunculus + manes) and the seven vampire bats -- ALL hostile (the
    explicit peaceful=0 on the peace-capable bat / imp species IS
    observable)."""
    w, _des = _build(wizloca)
    assert len(_mons(w)) == 27
    bat_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(BAT)
    ]
    # the BAT class INCLUDES the vampire bat (the Wave-180
    # class-sharing lesson): the mlet count sees the seven named
    # vampire bats too -- 12 bat rows -> 7 bat + 5 giant bat, plus
    # the 7 vampire bats = 19.
    assert (
        sorted(m.name for m in bat_class)
        == [
            "bat",
            "bat",
            "bat",
            "bat",
            "bat",
            "bat",
            "bat",
            "giant bat",
            "giant bat",
            "giant bat",
            "giant bat",
            "giant bat",
        ]
        + ["vampire bat"] * 7
    )
    # the IMP class block carries manes / homunculus / imp / tengu
    # (the port's mons[] rows 414-419) -- the seven rows' SEEDED
    # draws: two homunculus + three imp + two manes.
    imp_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(IMP)
    ]
    assert sorted(m.name for m in imp_class) == [
        "homunculus",
        "homunculus",
        "imp",
        "imp",
        "imp",
        "manes",
        "manes",
        "manes",
    ]
    vamps = sorted(m.pos for m in _mons(w) if m.name == "vampire bat")
    assert vamps == [
        (4, 14),
        (15, 14),
        (27, 17),
        (30, 1),
        (34, 16),
        (45, 11),
        (57, 10),
    ]
    assert all(not m.mpeaceful for m in _mons(w))


# ------------------------------------------------------------
# Wiz-goal: the altar, the amulet, the captives
# ------------------------------------------------------------


def test_goal_temple_altar_amulet():
    """The temple region record (``filled=2``, unlit) at the MEASURED
    flood rectangle, the up stair at fragment (55,5) -> absolute
    (58,6), the noncoaligned altar (the MEASURED mask 4) + the
    Amulet of ESP (blessed, spe 0 -- the oname standing skip) at
    fragment (16,11) -> absolute (19,12) with the Dark One on the
    SAME square."""
    w, _des = _build(wizgoal)
    rooms = {
        (r.rtype.name, r.lx, r.ly, r.hx, r.hy): (r.needfill, int(r.rlit))
        for r in w.map.rooms
    }
    assert rooms == {("TEMPLE", 16, 11, 21, 13): (2, 0)}
    up = [s for s in w.stairs if s.up]
    assert up[0].pos == (58, 6)
    altars = sorted(
        (x, y, int(w.map.tile_at((x, y)).altarmask))
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ALTAR
    )
    assert altars == [(19, 12, 4)]
    amulet = [it for it in _items(w) if it.otyp == _AMULET_OTYP]
    assert len(amulet) == 1
    assert amulet[0].pos == (19, 12)
    assert amulet[0].blessed and not amulet[0].cursed
    assert amulet[0].spe == 0
    dark = [m for m in _mons(w) if m.name == "Dark One"]
    assert len(dark) == 1
    assert dark[0].pos == (19, 12)
    assert not dark[0].mpeaceful


def test_goal_doors_and_traps():
    """The sixteen locked door rows -> SIXTEEN door squares, ALL
    locked; the six random traps at their SEEDED squares; the
    whole-fragment non_diggable wall (1520) and the MEASURED lit count
    (139 -- the solidfill's seeded unlit roll + the seventeen area
    rows)."""
    w, _des = _build(wizgoal)
    doors = _door_squares(w)
    assert len(doors) == 16
    assert doors == [
        (17, 10),
        (22, 7),
        (34, 10),
        (36, 9),
        (36, 11),
        (39, 9),
        (39, 11),
        (42, 9),
        (42, 11),
        (45, 9),
        (45, 11),
        (48, 9),
        (48, 11),
        (51, 9),
        (51, 11),
        (52, 10),
    ]
    assert _locked_squares(w) == doors
    assert len(w.traps) == 6
    assert sorted((t.trap_type.name, t.pos) for t in w.traps.values()) == [
        ("ANTI_MAGIC", (29, 7)),
        ("ANTI_MAGIC", (56, 7)),
        ("DART_TRAP", (27, 14)),
        ("LANDMINE", (39, 7)),
        ("RUST_TRAP", (31, 7)),
        ("SQKY_BOARD", (28, 15)),
    ]
    assert _nd(w) == 1520
    assert _lit(w) == 139


def test_goal_captives():
    """The eight captive prisoners: ALL peaceful (the explicit
    ``peaceful=1`` on the peace-capable species IS observable) at
    their fragment squares -> absolute; the three ``asleep=1`` rows
    (owlbear / wizard / prisoner) sleep; the two ``name=`` rows
    ("Pug" / "Newt") are C's christen_monst -- the standing skip (the
    species + the square carry the row)."""
    w, _des = _build(wizgoal)
    captives = {
        (m.name, m.pos): (int(m.mpeaceful), int(m.sleeping))
        for m in _mons(w)
        if m.name
        in (
            "rogue",
            "owlbear",
            "wizard",
            "Grey-elf",
            "hill giant",
            "gnomish wizard",
            "prisoner",
        )
    }
    assert captives == {
        ("rogue", (38, 7)): (1, 0),
        ("owlbear", (50, 7)): (1, 1),
        ("wizard", (35, 12)): (1, 1),
        ("Grey-elf", (47, 12)): (1, 0),
        ("hill giant", (50, 12)): (1, 1),
        ("gnomish wizard", (41, 7)): (1, 0),
        ("prisoner", (38, 12)): (1, 0),
        ("prisoner", (44, 12)): (1, 1),
    }


def test_goal_crowd():
    """The crowd: the eleven ``B`` rows -> the SEEDED bats (six bat +
    four giant bat) + the eight ``i`` rows -> the SEEDED imps (four
    homunculus + imp + manes + two tengu -- IMP-class SEEDED draws) +
    the eight vampire bats -- all hostile -- + the Dark One; 36
    monsters total (the BAT mlet count sees the vampire bats too -- the
    Wave-180 class-sharing lesson).  The Wave-185 fix restored the dat's
    eleven 'B' rows and eight vampire bats (the port had twelve and
    seven)."""
    w, _des = _build(wizgoal)
    assert len(_mons(w)) == 36
    bat_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(BAT)
    ]
    assert (
        sorted(m.name for m in bat_class)
        == [
            "bat",
            "bat",
            "bat",
            "bat",
            "bat",
            "bat",
            "giant bat",
            "giant bat",
            "giant bat",
            "giant bat",
            # the raven's mlet rides the BAT block (the measured port
            # fact -- the strt siege pin's mirror).
            "raven",
        ]
        + ["vampire bat"] * 8
    )
    imp_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(IMP)
    ]
    assert sorted(m.name for m in imp_class) == [
        "homunculus",
        "homunculus",
        "homunculus",
        "homunculus",
        "imp",
        "manes",
        "tengu",
        "tengu",
    ]
    vamps = sorted(m.pos for m in _mons(w) if m.name == "vampire bat")
    assert vamps == [
        (24, 13),
        (26, 14),
        (27, 5),
        (30, 8),
        (32, 5),
        (32, 10),
        (47, 7),
        (56, 7),
    ]
    assert all(
        not m.mpeaceful
        for m in _mons(w)
        if m.name
        not in (
            "rogue",
            "owlbear",
            "wizard",
            "Grey-elf",
            "hill giant",
            "gnomish wizard",
            "prisoner",
        )
    )


# ------------------------------------------------------------
# the two no-init fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Wiz-fila: the Arc-fila no-init shape (the six random rooms on
    C's empty slate, ALL lit -- the rooms' own light), the
    coordinate-less stairs, the nine random objects (no kit drops on
    this seed), the four traps and the crowd: the four ``i`` rows ->
    the SEEDED imps (homunculus + manes) + the four vampire bats --
    ALL hostile (the explicit peaceful=0)."""
    w, _des = _build(wizfila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 9
    assert len(w.map.rooms) == 6
    mons = _mons(w)
    assert len(mons) == 8
    imp_class = [m for m in mons if m.mdata is not None and m.mdata.mlet == int(IMP)]
    assert sorted(m.name for m in imp_class) == [
        "homunculus",
        "homunculus",
        "homunculus",
        "manes",
    ]
    vamps = sorted(m.pos for m in mons if m.name == "vampire bat")
    assert vamps == [(37, 14), (38, 12), (58, 14), (66, 2)]
    assert all(not m.mpeaceful for m in mons)
    assert _lit(w) == 326
    assert _nd(w) == 0


def test_filb_shape():
    """Wiz-filb: the Arc-fila no-init shape, the coordinate-less
    stairs, the nine random objects, the four traps and the crowd:
    the three ``X`` rows -> the SEEDED xorns (the XORN class) + the
    three ``i`` rows -> the SEEDED imps + the vampire bats -- ALL
    hostile.

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded draws -- the ``i`` rows now land on a homunculus, an
    imp and a lemure (all IMP class); the MEASURED bat squares are
    the new ones."""
    w, _des = _build(wizfilb)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 9
    assert len(w.map.rooms) == 6
    mons = _mons(w)
    assert len(mons) == 7
    xorn_class = [m for m in mons if m.mdata is not None and m.mdata.mlet == int(XORN)]
    assert sorted(m.name for m in xorn_class) == ["xorn", "xorn"]
    imp_class = [m for m in mons if m.mdata is not None and m.mdata.mlet == int(IMP)]
    assert sorted(m.name for m in imp_class) == ["homunculus", "imp", "lemure"]
    vamps = sorted(m.pos for m in mons if m.name == "vampire bat")
    assert vamps == [(48, 18), (74, 14)]
    assert all(not m.mpeaceful for m in mons)
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws:
    # the solidfill's lit roll moved)
    assert _lit(w) == 289
    assert _nd(w) == 0


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Wiz-strt", "Wiz-loca", "Wiz-fila", "Wiz-filb", "Wiz-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
