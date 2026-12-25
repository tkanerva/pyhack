"""PLAN-SPLEV phase 7, §6 row 12: the Tourist's quest levels.

The pins for ``dat/Tou-strt.lua`` / ``Tou-loca.lua`` / ``Tou-goal.lua``
(``core/levels/toustrt.py`` / ``touloca.py`` / ``tougoal.py``) and the
two fillers ``Tou-fila.lua`` / ``Tou-filb.lua``
(``toufila.py`` / ``toufilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the morgue /
shop / barracks / zoo / temple room records, the trap loops (the
``filter_mapchar`` + shop-minus + ``:rndcoord(1)`` removeit shape),
the percent-gated NPC crowds, the historic wumpus statues, the
``keep_default_invent=false`` kit-less NPCs and the door / wallify
counts.

Every fragment origin is MEASURED (the Wave-180 probe): all three map
files are 76x20 SPACE-PADDED and centre at (3,1); the fillers carry no
fragment (the mkmap whole-map shape, frame (1,0) size (79,21)).  The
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
    toufila,
    toufilb,
    tougoal,
    touloca,
    toustrt,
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

# the fragment origins: MEASURED (the Wave-180 probe) -- all three map
# files are 76x20 padded; the string form centres them at (3,1).
_ORIGIN = (3, 1)
_SIZE = (76, 20)

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the object ids, MEASURED through the port's tables (the probe)
_CHEST_OTYP = 215
_STATUE_OTYP = int(ObjType.STATUE)
_BLANK_PAPER_OTYP = 365
_CREDIT_CARD_OTYP = int(ObjType.CREDIT_CARD)

# the SPIDER class (the ``C`` / ``s`` rows' class -- the scorpion /
# centipede / cave-spider species share it)
SPIDER = MonsterClass.SPIDER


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


def _stone_count(w):
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.STONE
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
    "name", ["Tou-strt", "Tou-loca", "Tou-fila", "Tou-filb", "Tou-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [
        (toustrt, "Tou-strt.lua"),
        (touloca, "Tou-loca.lua"),
        (tougoal, "Tou-goal.lua"),
    ],
    ids=["strt", "loca", "goal"],
)
@pytest.mark.skipif(
    not (TMP / "Tou-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 180."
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
    "mod",
    [toustrt, touloca, tougoal],
    ids=["strt", "loca", "goal"],
)
def test_fragment_origin(mod):
    """The three fragment origins, MEASURED (the probe): the 76x20
    padded fragment centres at (3,1) through the string form."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGIN
    assert (des.frame.xsize, des.frame.ysize) == _SIZE


# ------------------------------------------------------------
# Tou-strt: Twoflower, the siege, the statues
# ------------------------------------------------------------


def test_strt_lregion_stairs_morgue():
    """The branch levregion (the corners through get_location -- the
    file carries NO region_islev: fragment (68,14) -> absolute
    (71,15)) + the down stair at fragment (66,3) -> absolute (69,4) +
    the morgue room record (``filled=1``, unlit)."""
    w, _des = _build(toustrt)
    branch = [r for r in w.map.lregions if r.rtype == int(LevelRegionType.LR_BRANCH)]
    assert len(branch) == 1
    assert branch[0].inarea == (71, 15, 71, 15)
    assert branch[0].in_islev is False
    down = [s for s in w.stairs if not s.up]
    assert [s.pos for s in down] == [(69, 4)]
    morgue = [r for r in w.map.rooms if r.rtype.name == "MORGUE"]
    assert len(morgue) == 1
    assert (morgue[0].lx, morgue[0].ly, morgue[0].hx, morgue[0].hy) == (17, 2, 23, 4)
    assert morgue[0].needfill == 1


def test_strt_twoflower_and_statues():
    """Twoflower at fragment (64,3) -> absolute (67,4) with the
    walking shoes (spe 3) + hawaiian shirt (spe 3) through the
    inventory callback and the treasure CHEST on the SAME square; the
    four historic wumpus statues at their fragment squares (the
    ``montype=`` / ``historic=1`` / ``contents=0`` arms -- the spe
    lands as CORPSTAT_HISTORIC 4)."""
    w, _des = _build(toustrt)
    tw = [m for m in _mons(w) if m.name == "Twoflower"]
    assert len(tw) == 1
    assert tw[0].pos == (67, 4)
    shoes = [i for i in tw[0].inventory if i.spe == 3]
    assert len(shoes) == 2  # the walking shoes + the hawaiian shirt
    chests = [it for it in _items(w) if it.otyp == _CHEST_OTYP]
    assert len(chests) == 1
    assert chests[0].pos == (67, 4)
    statues = [it for it in _items(w) if it.otyp == _STATUE_OTYP]
    assert len(statues) == 4
    assert sorted(it.pos for it in statues) == [(37, 9), (37, 11), (40, 9), (40, 11)]
    assert all(it.spe == 4 for it in statues)  # CORPSTAT_HISTORIC


def test_strt_guides_river_and_npcs():
    """The eleven positional guides, the five river monsters and the
    four Discworld NPCs at their pinned squares; the two named
    watchmen (the christen_monst skip -- the species name is the
    pin); the ``keep_default_invent=false`` NPC rows carry NO species
    kit (Bravd / the Weasel / Angua / Detritus) while the guides DO
    (the kit-drop observable).

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded draws -- the MEASURED barbarian square is the new one."""
    w, _des = _build(toustrt)
    guides = sorted(m.pos for m in _mons(w) if m.name == "guide")
    assert guides == [
        (32, 4),
        (35, 5),
        (38, 3),
        (41, 4),
        (48, 4),
        (51, 3),
        (52, 5),
        (54, 4),
        (60, 4),
        (65, 5),
        (69, 5),
    ]
    assert all(m.inventory for m in _mons(w) if m.name == "guide")
    river = sorted(
        (m.name, m.pos)
        for m in _mons(w)
        if m.name in ("giant eel", "piranha", "kraken")
    )
    assert river == [
        ("giant eel", (65, 13)),
        ("kraken", (37, 10)),
        ("kraken", (40, 10)),
        ("piranha", (32, 12)),
        ("piranha", (50, 11)),
    ]
    npcs = {
        m.name: m
        for m in _mons(w)
        if m.name in ("barbarian", "rogue", "werewolf", "rock troll")
    }
    # the christen skip: the personal names are gone; the species +
    # the square carry the row (Bravd -> the barbarian at fragment
    # (33,7)... MEASURED (23,17); the Weasel -> the rogue (58,11);
    # Angua -> the werewolf (9,18); Detritus -> the rock troll
    # (14,15) -- the Wave-261 re-grounded squares).
    assert npcs["barbarian"].pos == (23, 17)
    assert npcs["rogue"].pos == (58, 11)
    assert npcs["werewolf"].pos == (9, 18)
    assert npcs["rock troll"].pos == (14, 15)
    for row in ("barbarian", "rogue", "werewolf"):
        assert not npcs[row].inventory  # keep_default_invent=false
    # the explicit peaceful=1 rows are peaceful (the Wave-169 field
    # lesson); the barbarian / rogue went through mk_mplayer (the
    # Wave-173 arm) and the werewolf / rock troll plain makemon.
    assert all(npcs[k].mpeaceful for k in npcs)


def test_strt_siege_and_traps():
    """The siege: the twelve giant spiders + the eight forest + one
    plains centaur (the ``C`` row's SEEDED draw) + the two cave
    spiders (the ``s`` rows' SEEDED draws -- the SPIDER class), the
    nine random traps at their SEEDED squares, the nineteen door rows
    -> EIGHTEEN door squares (the Wave-176 lesson: one row lands on a
    non-door square), the eleven locked squares and the whole-fragment
    non_diggable wall (MEASURED: 1520) + the lit count (1382: the
    solidfill's seeded unlit roll + the nine region rows).

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded draws -- the MEASURED trap list is the new one."""
    w, _des = _build(toustrt)
    assert len(_mons(w)) == 46
    spiders = [m for m in _mons(w) if m.name == "giant spider"]
    assert len(spiders) == 12
    centaurs = [m for m in _mons(w) if "centaur" in m.name]
    assert sorted(m.name for m in centaurs) == ["forest centaur"] * 8 + [
        "plains centaur"
    ]
    spider_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(SPIDER)
    ]
    assert (
        sorted(m.name for m in spider_class)
        == [
            "cave spider",
            "cave spider",
        ]
        + ["giant spider"] * 12
    )
    assert len(w.traps) == 9
    assert sorted((t.trap_type.name, t.pos) for t in w.traps.values()) == [
        ("ARROW_TRAP", (45, 10)),
        ("DART_TRAP", (9, 15)),
        ("FIRE_TRAP", (3, 10)),
        ("PIT", (17, 20)),
        ("ROCKTRAP", (5, 15)),
        ("ROCKTRAP", (42, 14)),
        ("ROLLING_BOULDER", (35, 14)),
        ("RUST_TRAP", (25, 15)),
        ("STATUE_TRAP", (37, 13)),
    ]
    doors = _door_squares(w)
    assert len(doors) == 18
    assert doors == [
        (12, 18),
        (15, 12),
        (19, 18),
        (31, 8),
        (34, 6),
        (36, 4),
        (38, 8),
        (39, 6),
        (39, 8),
        (42, 8),
        (43, 4),
        (44, 6),
        (53, 8),
        (55, 6),
        (57, 4),
        (61, 6),
        (64, 4),
        (64, 8),
    ]
    locked = _locked_squares(w)
    assert locked == [
        (31, 8),
        (34, 6),
        (38, 8),
        (39, 6),
        (39, 8),
        (42, 8),
        (44, 6),
        (53, 8),
        (55, 6),
        (61, 6),
        (64, 8),
    ]
    assert _nd(w) == 1520
    assert _lit(w) == 1382


# ------------------------------------------------------------
# Tou-loca: the rooms, the trap loop, the NPC gates
# ------------------------------------------------------------


def test_loca_rooms_stairs():
    """The eight filled room records (morgue unlit + the two shops +
    the three barracks + the zoo + the temple, all lit), the up / down
    stairs at their fragment squares -> absolute (13,5) / (76,6) and
    the lit / non_diggable counts (1502 / 1520)."""
    w, _des = _build(touloca)
    rooms = {
        (r.rtype.name, r.lx, r.ly, r.hx, r.hy): (r.needfill, int(r.rlit))
        for r in w.map.rooms
    }
    assert rooms == {
        ("MORGUE", 4, 2, 7, 6): (1, 0),
        ("SHOPBASE", 18, 4, 23, 6): (1, 1),
        ("SHOPBASE", 65, 4, 74, 5): (1, 1),
        ("BARRACKS", 4, 18, 14, 19): (1, 1),
        ("BARRACKS", 15, 10, 23, 11): (1, 1),
        ("ZOO", 56, 12, 62, 15): (1, 1),
        ("BARRACKS", 66, 15, 75, 17): (1, 1),
        ("TEMPLE", 35, 15, 43, 17): (1, 1),
    }
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (13, 5)
    assert down[0].pos == (76, 6)
    assert _lit(w) == 1502
    assert _nd(w) == 1520


def test_loca_objects_traps():
    """The fourteen random objects + the two toilet-paper rolls (the
    kit drops bring the floor count to 34; both blank-paper rows stack
    on the down stair's square) + the nine trap-loop picks at their
    SEEDED squares (the shop-minus selection, the removeit walk)."""
    w, _des = _build(touloca)
    items = _items(w)
    assert len(items) == 34
    paper = [it for it in items if it.otyp == _BLANK_PAPER_OTYP]
    assert len(paper) == 2
    assert all(it.pos == (74, 13) for it in paper)
    assert len(w.traps) == 9
    assert sorted((t.trap_type.name, t.pos) for t in w.traps.values()) == [
        ("ANTI_MAGIC", (17, 2)),
        ("ARROW_TRAP", (50, 19)),
        ("BEAR_TRAP", (31, 18)),
        ("POLY_TRAP", (25, 10)),
        ("SLEEPING_GAS", (23, 10)),
        ("SQKY_BOARD", (57, 3)),
        ("TELEPORTATION", (58, 15)),
        ("TRAPDOOR", (23, 19)),
        ("WEB", (4, 3)),
    ]


def test_loca_crowd_and_npc_gates():
    """The sixteen giant spiders + the ONE surviving SPIDER-class row
    (the ``s`` rows' SEEDED draws) and the ONE surviving percent(10)
    gate (Cohen -> the barbarian, peaceful, NO species kit); the
    other nine gates rolled false on the probe seed.

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded draws -- the MEASURED values are the new ones (the
    percent(10) gate now rolls false for EVERY row, so the barbarian
    gate is absent; the SPIDER-class shape carries the pin)."""
    w, _des = _build(touloca)
    assert len(_mons(w)) == 18
    spiders = [m for m in _mons(w) if m.name == "giant spider"]
    # the sixteen rows' SEEDED draws landed on SEVENTEEN giant
    # spiders: one of the two ``s`` class rows' draws is ALSO a giant
    # spider (the class draw is seed-dependent -- the Wave-175 /
    # 178 lesson); the other landed on a cave spider.
    assert len(spiders) == 17
    spider_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(SPIDER)
    ]
    assert (
        sorted(m.name for m in spider_class)
        == [
            "cave spider",
        ]
        + ["giant spider"] * 17
    )
    bar = [m for m in _mons(w) if m.name == "barbarian"]
    assert len(bar) == 0  # the percent(10) gate rolled false (Wave 261)
    assert all(not m.mpeaceful for m in _mons(w) if m.name == "giant spider")


def test_loca_doors():
    """The thirty-seven door rows become THIRTY-FIVE door squares (the
    Wave-176 lesson) and the four ``locked`` rows' squares carry
    LOCKED."""
    w, _des = _build(touloca)
    doors = _door_squares(w)
    assert len(doors) == 35
    assert doors == [
        (8, 6),
        (8, 10),
        (11, 4),
        (11, 15),
        (13, 17),
        (14, 10),
        (14, 13),
        (17, 6),
        (18, 17),
        (24, 10),
        (24, 13),
        (26, 18),
        (28, 4),
        (29, 16),
        (31, 14),
        (32, 4),
        (34, 4),
        (35, 9),
        (39, 18),
        (40, 12),
        (43, 8),
        (44, 4),
        (51, 7),
        (51, 14),
        (51, 16),
        (58, 6),
        (59, 4),
        (63, 14),
        (63, 17),
        (65, 12),
        (67, 9),
        (72, 12),
        (75, 4),
        (76, 17),
        (77, 5),
    ]
    assert _locked_squares(w) == [(24, 10), (24, 13), (44, 4), (77, 5)]


# ------------------------------------------------------------
# Tou-goal: the card, the police station, the wallify
# ------------------------------------------------------------


def test_goal_card_stairs():
    """The up stair at fragment (70,8) -> absolute (73,9) + the
    Platinum Yendorian Express Card (blessed spe 0 -- the oname
    standing skip) at fragment (4,1) -> absolute (7,2) with the Master
    of Thieves on the SAME square."""
    w, _des = _build(tougoal)
    up = [s for s in w.stairs if s.up]
    assert up[0].pos == (73, 9)
    card = [it for it in _items(w) if it.otyp == _CREDIT_CARD_OTYP]
    assert len(card) == 1
    assert card[0].pos == (7, 2)
    assert card[0].blessed and not card[0].cursed
    assert card[0].spe == 0
    mot = [m for m in _mons(w) if m.name == "Master of Thieves"]
    assert len(mot) == 1
    assert mot[0].pos == (7, 2)
    assert not mot[0].mpeaceful


def test_goal_rooms_and_traps():
    """The six filled room records (the three barracks + the morgue +
    the two shops) + the six trap-loop picks (ONE shop rectangle
    minus, the removeit walk) at their SEEDED squares."""
    w, _des = _build(tougoal)
    rooms = {
        (r.rtype.name, r.lx, r.ly, r.hx, r.hy): (r.needfill, int(r.rlit))
        for r in w.map.rooms
    }
    assert rooms == {
        ("BARRACKS", 4, 5, 12, 6): (1, 1),
        ("BARRACKS", 14, 2, 22, 3): (1, 0),
        ("BARRACKS", 14, 18, 22, 19): (1, 0),
        ("MORGUE", 40, 17, 44, 19): (1, 0),
        ("SHOPBASE", 63, 15, 74, 16): (1, 1),
        ("SHOPBASE", 63, 18, 74, 19): (1, 1),
    }
    assert len(w.traps) == 6
    assert sorted((t.trap_type.name, t.pos) for t in w.traps.values()) == [
        ("PIT", (67, 2)),
        ("ROLLING_BOULDER", (8, 8)),
        ("ROLLING_BOULDER", (32, 12)),
        ("SQKY_BOARD", (57, 10)),
        ("TELEPORTATION", (18, 8)),
        ("TRAPDOOR", (75, 7)),
    ]


def test_goal_crowd():
    """The thirty-eight-monster crowd: the Master of Thieves, the
    sixteen giant spiders + the two SPIDER-class rows (the SEEDED
    draws: a cave spider + a CENTIPEDE -- the Wave-175 lesson), the
    six amorous demons (the succubus / incubus species' neutral name),
    the nine police rows (ALL hostile -- the explicit peaceful=0 on
    the peace-capable Kop species IS observable) + the three
    PEACEFUL prisoners (no peaceful field -- C's table-form
    BOOL_RANDOM; the seeded rolls made them peaceful) + the watchman
    (hostile)."""
    w, _des = _build(tougoal)
    assert len(_mons(w)) == 38
    demons = [m for m in _mons(w) if m.name == "amorous demon"]
    assert len(demons) == 6
    assert sorted(m.pos for m in demons) == [
        (5, 9),
        (5, 15),
        (5, 18),
        (11, 9),
        (11, 15),
        (11, 18),
    ]
    kops = [m for m in _mons(w) if "Kop" in m.name]
    assert len(kops) == 9
    assert all(not m.mpeaceful for m in kops)
    prisoners = [m for m in _mons(w) if m.name == "prisoner"]
    assert len(prisoners) == 3
    assert all(m.mpeaceful for m in prisoners)
    watch = [m for m in _mons(w) if m.name == "watchman"]
    assert len(watch) == 1
    assert not watch[0].mpeaceful
    spider_class = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(SPIDER)
    ]
    assert (
        sorted(m.name for m in spider_class)
        == ["cave spider", "centipede"] + ["giant spider"] * 16
    )


def test_goal_doors_and_wallify():
    """The twenty-nine door rows become TWENTY-SIX door squares (the
    Wave-176 lesson), the nine ``locked`` rows' squares carry LOCKED
    and the closing ``des.wallify()`` leaves the MEASURED 175 STONE
    squares (the lit / non_diggable counts 1299 / 1520)."""
    w, _des = _build(tougoal)
    doors = _door_squares(w)
    assert len(doors) == 26
    assert doors == [
        (5, 7),
        (6, 9),
        (6, 16),
        (6, 18),
        (9, 9),
        (9, 16),
        (9, 18),
        (10, 4),
        (11, 7),
        (13, 13),
        (16, 4),
        (16, 17),
        (20, 10),
        (21, 13),
        (24, 13),
        (27, 13),
        (28, 4),
        (28, 17),
        (37, 11),
        (39, 11),
        (51, 5),
        (54, 16),
        (59, 5),
        (62, 15),
        (62, 18),
        (73, 5),
    ]
    assert _locked_squares(w) == [
        (5, 7),
        (10, 4),
        (11, 7),
        (20, 10),
        (21, 13),
        (24, 13),
        (27, 13),
        (37, 11),
        (39, 11),
    ]
    assert _stone_count(w) == 175
    assert _lit(w) == 1299
    assert _nd(w) == 1520


# ------------------------------------------------------------
# the two fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Tou-fila: the mines double-init shape (NO ``lit`` -- the
    BOOL_RANDOM draw; the seeded roll lit the level UNLIT), the
    coordinate-less stairs, the seven random objects, the four traps,
    the five ``peaceful=0`` soldiers + the ``H`` row's SEEDED draw (a
    stone giant) + the ``C`` row's SEEDED draw (a plains centaur --
    the CENTAUR class, NOT the spider) + the dwarf (the dwarf gate
    rolled FALSE on the probe seed; the rock-troll gate rolled TRUE
    and gave the pair) -- every percent(50) NPC is peaceful and
    carries its species kit."""
    w, _des = _build(toufila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 7
    mons = _mons(w)
    assert len(mons) == 10
    assert len([m for m in mons if m.name == "soldier"]) == 5
    assert len([m for m in mons if m.name == "stone giant"]) == 1
    assert len([m for m in mons if m.name == "plains centaur"]) == 1
    dwarves = [m for m in mons if m.name == "dwarf"]
    assert len(dwarves) == 1
    assert all(m.mpeaceful for m in dwarves)
    assert all(m.inventory for m in dwarves)
    trolls = [m for m in mons if m.name == "rock troll"]
    assert len(trolls) == 2
    assert all(m.mpeaceful for m in trolls)
    assert all(not m.mpeaceful for m in mons if m.name not in ("dwarf", "rock troll"))
    assert _lit(w) == 0


def test_filb_shape():
    """Tou-filb: the mines double-init shape (the seeded roll lit the
    level UNLIT), the coordinate-less stairs, the eleven random
    objects + the ``C`` row's kit drop (the floor count 12), the four
    traps and the crowd (the soldier + the two captains + the ``H``
    rows' SEEDED draws -- a stone giant + a hill giant + the ``s``
    STRING row's SEEDED draw -- a cave spider, the SPIDER class + the
    ``C`` row's centaur-class plains centaur; ALL hostile)."""
    w, _des = _build(toufilb)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 12
    mons = _mons(w)
    assert len(mons) == 7
    assert len([m for m in mons if m.name == "soldier"]) == 1
    assert len([m for m in mons if m.name == "captain"]) == 2
    assert len([m for m in mons if m.name == "stone giant"]) == 1
    assert len([m for m in mons if m.name == "hill giant"]) == 1
    assert len([m for m in mons if m.name == "plains centaur"]) == 1
    spider_class = [
        m for m in mons if m.mdata is not None and m.mdata.mlet == int(SPIDER)
    ]
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws:
    # the 's' row's draw landed on a centipede)
    assert sorted(m.name for m in spider_class) == ["centipede"]
    # the ``C`` row's draw is a CENTAUR-class plains centaur: 'C' is
    # the SPIDER glyph (the port's DEFCHARS, the Wave-179 measurement)
    # but the SEEDED mkclass draw landed on the CENTAUR class -- the
    # class draw is seed-dependent (the Wave-175 / 178 lesson).
    assert all(not m.mpeaceful for m in mons)
    assert _lit(w) == 0


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Tou-strt", "Tou-loca", "Tou-fila", "Tou-filb", "Tou-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
