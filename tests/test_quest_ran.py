"""PLAN-SPLEV phase 7, §6 row 12: the Ranger's quest levels.

The pins for ``dat/Ran-strt.lua`` / ``Ran-loca.lua`` / ``Ran-goal.lua``
(``core/levels/ranstrt.py`` / ``ranloca.py`` / ``rangoal.py``) and the
two fillers ``Ran-fila.lua`` / ``Ran-filb.lua``
(``ranfila.py`` / ``ranfilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the
``chance=5`` forest scatter + the ``halign="left"`` TABLE-form map,
the Orion + the inventory callback + the treasure chest, the
Longbow of Diana + the door rows + the wallify, the traps, the object /
monster counts and the ``C`` / ``s`` (BOTH SPIDER class) rows.

Every fragment origin is MEASURED (the Wave-179 probe): Ran-strt (3,0)
(the 76x21 fragment -- the halign/valign TABLE form), Ran-loca (13,1)
(the 54x20 fragment), Ran-goal (3,1) (the 76x20 fragment).  The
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
    ranfila,
    ranfilb,
    rangoal,
    ranloca,
    ranstrt,
)  # noqa: F401  (the registry pin)
from core.monst_defs import MonsterClass
from core.objects import ObjType
from core.types import (
    DoorMask,
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the fragment origins: MEASURED (the Wave-179 probe).
_ORIGIN_STRT = (3, 0)
_ORIGIN_LOCA = (13, 1)
_ORIGIN_GOAL = (3, 1)

# the SPIDER class (the ``C`` / ``s`` rows' class -- the scorpion
# species shares it)
SPIDER = MonsterClass.SPIDER

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the object ids, MEASURED through the port's tables (the probe):
_BOW_OTYP = int(ObjType.BOW)
_LEATHER_ARMOR_OTYP = int(ObjType.LEATHER_ARMOR)
_YUMI_OTYP = int(ObjType.YUMI)
_YA_OTYP = int(ObjType.YA)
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
    # the two map forms: the bare ``des.map([[...]]);`` string form and
    # the ``des.map({ halign = ..., map = [[...]] });`` table form.
    m = re.search(r"des\.map\(\[\[(.*?)\]\]\)", text, re.S)
    if m is None:
        m = re.search(r"map = \[\[(.*?)\]\]", text, re.S)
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
    "name", ["Ran-strt", "Ran-loca", "Ran-fila", "Ran-filb", "Ran-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [
        (ranstrt, "Ran-strt.lua"),
        (ranloca, "Ran-loca.lua"),
        (rangoal, "Ran-goal.lua"),
    ],
    ids=["strt", "loca", "goal"],
)
@pytest.mark.skipif(
    not (TMP / "Ran-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 179."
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
        (ranstrt, _ORIGIN_STRT, (76, 21)),
        (ranloca, _ORIGIN_LOCA, (55, 20)),
        (rangoal, _ORIGIN_GOAL, (76, 20)),
    ],
    ids=["strt", "loca", "goal"],
)
def test_fragment_origin(mod, origin, size):
    """The three fragment origins, MEASURED (the probe)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == origin
    assert (des.frame.xsize, des.frame.ysize) == size


# ------------------------------------------------------------
# Ran-strt: the forest, Orion, the siege
# ------------------------------------------------------------


def test_strt_forest_scatter_is_masked():
    """The ``chance=5`` forest scatter runs BEFORE the fragment (C's
    order) and almost every TREE it lays is overwritten by the 76x21
    fragment (halign="left" -> xstart 1).  ONE TREE survives at (1,6):
    that fragment cell is a BLANK (a space is not a terrain write --
    mapfrag_get answers INVALID_TYPE and lspo_map skips the square), so
    the scatter's forest floor shows through there (MEASURED)."""
    w, _des = _build(ranstrt)
    trees = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.TREE
    ]
    assert trees == [(1, 6)]


def test_strt_lregion_stairs():
    """The branch levregion (``region_islev=1`` -- the corners are
    LEVEL coordinates, carried verbatim) + the down stair at fragment
    (10,10) -> absolute (13,10) (the MEASURED (3,0) frame)."""
    w, _des = _build(ranstrt)
    branch = [r for r in w.map.lregions if r.rtype == int(LevelRegionType.LR_BRANCH)]
    assert len(branch) == 1
    assert branch[0].inarea == (51, 2, 77, 18)
    assert branch[0].in_islev is True
    down = [s for s in w.stairs if not s.up]
    assert [s.pos for s in down] == [(13, 10)]


def test_strt_orion_and_hunters():
    """The Orion at fragment (20,10) -> absolute (23,10), carrying the
    leather armor (spe 4) + the yumi (spe 4) + the arrows (spe 4)
    through the inventory callback, with the treasure CHEST on the SAME
    fragment (20,10) square; the eight positional hunter guards at
    their pinned squares (the audience chamber's x 19..21 columns ->
    absolute 22..24)."""
    w, _des = _build(ranstrt)
    orion = [m for m in _mons(w) if m.name == "Orion"]
    assert len(orion) == 1
    assert orion[0].pos == (23, 10)
    inv = {i.otyp: i for i in orion[0].inventory}
    assert inv[_LEATHER_ARMOR_OTYP].spe == 4
    assert inv[_YUMI_OTYP].spe == 4
    assert inv[_YA_OTYP].spe == 4
    chests = [it for it in _items(w) if it.otyp == _CHEST_OTYP]
    assert len(chests) == 1
    assert chests[0].pos == (23, 10)
    hunters = sorted(m.pos for m in _mons(w) if m.name == "hunter")
    assert hunters == [
        (22, 9),
        (22, 10),
        (22, 11),
        (23, 9),
        (23, 11),
        (24, 9),
        (24, 10),
        (24, 11),
    ]


def test_strt_siege_and_traps():
    """The siege: the minotaur (non-peaceful), the eighteen positional
    forest centaurs at their pinned squares, the six random
    ``peaceful=0`` plains centaurs + the two ``peaceful=0`` scorpions
    at their SEEDED squares, the three pinned traps (two arrow + one
    pit) + the three TYPED random-location traps (one ``spiked pit`` +
    two ``bear`` -- the Wave-186 audit: the dat's rows carry a type),
    the lit region's seeded 1659 lit squares and the whole-fragment
    non_diggable wall (MEASURED: 861 -- the fragment's own square set)."""
    w, _des = _build(ranstrt)
    mino = [m for m in _mons(w) if m.name == "minotaur"]
    assert len(mino) == 1
    assert mino[0].pos == (36, 9)
    assert not mino[0].mpeaceful
    forest = sorted(m.pos for m in _mons(w) if m.name == "forest centaur")
    assert forest == [
        (4, 9),
        (4, 11),
        (5, 9),
        (5, 11),
        (6, 9),
        (6, 11),
        (22, 3),
        (22, 4),
        (22, 5),
        (22, 15),
        (22, 16),
        (22, 17),
        (24, 3),
        (24, 4),
        (24, 5),
        (24, 15),
        (24, 16),
        (24, 17),
    ]
    plains = sorted(m.pos for m in _mons(w) if m.name == "plains centaur")
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws)
    assert plains == [(9, 13), (13, 1), (40, 1), (42, 4), (42, 17), (43, 1)]
    scorps = sorted(m.pos for m in _mons(w) if m.name == "scorpion")
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws)
    assert scorps == [(15, 1), (28, 9)]
    # the peaceful states are SEEDED (MEASURED): the eight positional
    # hunter guards + Orion carry NO peaceful field -- C's table form
    # defaults it to BOOL_RANDOM and the seeded rolls made ALL NINE
    # PEACEFUL; the minotaur's explicit peaceful=0 is MASKED (the
    # Wave-171 / 177 lesson: the minotaur is peace-incapable, so the
    # roll cannot make it peaceful); the explicit peaceful=0 rows are
    # all hostile.
    assert all(m.mpeaceful for m in _mons(w) if m.name in ("hunter", "Orion"))
    assert all(
        not m.mpeaceful
        for m in _mons(w)
        if m.name in ("minotaur", "forest centaur", "plains centaur", "scorpion")
    )
    assert len(_mons(w)) == 36
    assert len(w.traps) == 6
    arrows = [t for t in w.traps.values() if t.trap_type == TrapType.ARROW_TRAP]
    assert sorted(t.pos for t in arrows) == [(33, 9), (33, 10)]
    # the three TYPED loose traps keep their type (the Wave-186 audit
    # fix -- the port had called the bare des.trap() three times)
    types = sorted(t.trap_type.name for t in w.traps.values())
    assert types == [
        "ARROW_TRAP",
        "ARROW_TRAP",
        "BEAR_TRAP",
        "BEAR_TRAP",
        "PIT",
        "SPIKED_PIT",
    ]
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1659
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 861


# ------------------------------------------------------------
# Ran-loca: the stairs, the crowd
# ------------------------------------------------------------


def test_loca_stairs():
    """The pinned stairs: fragment (25,5) -> absolute (38,6) and
    (27,18) -> (40,19) (the (13,1) frame)."""
    w, _des = _build(ranloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (38, 6)
    assert down[0].pos == (40, 19)


def test_loca_objects_traps():
    """The eight random objects at their SEEDED squares (the kit-drop
    lesson: a bare makemon's kit is a FLOOR item -- the count pins the
    SEEDED total) + the six traps (two spiked pit + two teleport +
    two arrow)."""
    w, _des = _build(ranloca)
    items = _items(w)
    assert len(items) == 14
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws)
    assert sorted(it.pos for it in items) == [
        (15, 3),
        (22, 18),
        (27, 16),
        (42, 8),
        (42, 9),
        (42, 18),
        (46, 6),
        (48, 7),
        (52, 6),
        (54, 9),
        (54, 19),
        (57, 6),
        (57, 10),
        (64, 11),
    ]
    assert len(w.traps) == 6
    types = sorted(t.trap_type.name for t in w.traps.values())
    assert types == [
        "ARROW_TRAP",
        "ARROW_TRAP",
        "SPIKED_PIT",
        "SPIKED_PIT",
        "TELEPORTATION",
        "TELEPORTATION",
    ]


def test_loca_crowd():
    """The twenty-three-monster crowd: the wumpus (QUADRUPED class) at
    the down stair, the four giant bats, the twelve centaurs (BOTH
    CENTAUR class -- the four forest + the eight mountain rows), the
    four scorpions and the two ``{class="s"}`` rows (the SEEDED draws
    land on TWO CAVE SPIDERS -- SPIDER class, the Wave-179 measured
    fact; pin through the mlet counts)."""
    w, _des = _build(ranloca)
    assert len(_mons(w)) == 23
    wumpus = [m for m in _mons(w) if m.name == "wumpus"]
    assert len(wumpus) == 1
    assert wumpus[0].pos == (40, 19)
    bats = sorted(m.pos for m in _mons(w) if m.name == "giant bat")
    assert bats == [(16, 12), (21, 15), (43, 10), (51, 6)]
    centaurs = _class_mons(w, MonsterClass.CENTAUR)
    assert len(centaurs) == 12
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws)
    assert (
        sorted(m.name for m in centaurs)
        == [
            "forest centaur",
        ]
        * 4
        + ["mountain centaur"] * 8
    )
    spiders = _class_mons(w, SPIDER)
    # the four scorpion rows are ALSO SPIDER class (the Wave-179
    # measured fact): the count sees them too.
    assert sorted(m.name for m in spiders) == [
        "cave spider",
        "cave spider",
        "scorpion",
        "scorpion",
        "scorpion",
        "scorpion",
    ]
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws)
    assert sorted(m.pos for m in spiders if m.name == "cave spider") == [
        (54, 9),
        (57, 10),
    ]
    assert all(not m.mpeaceful for m in _mons(w))


def test_loca_nondiggable_and_lit():
    """The whole-fragment non_diggable wall (MEASURED: 1100 -- the
    fragment's own square set) + the lit region row's seeded 1100 lit
    squares, around the dat's SOLIDFILL shell (1084 STONE squares --
    the Wave-185 fix: the port used to run a mines init here, twice)."""
    w, _des = _build(ranloca)
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 1100
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1100
    stone = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.STONE
    )
    assert stone == 1084


# ------------------------------------------------------------
# Ran-goal: the bow, the doors, the crowd
# ------------------------------------------------------------


def test_goal_stairs_and_bow():
    """The up stair at fragment (19,10) -> absolute (22,11) + the Longbow
    of Diana (a blessed +0 bow -- the oname standing skip) at fragment
    (37,10) -> absolute (40,11) with Scorpius + the treasure CHEST on
    the SAME square; the eight ``coord=`` rows land on their pinned
    fragment squares (+ the (3,1) frame)."""
    w, _des = _build(rangoal)
    up = [s for s in w.stairs if s.up]
    assert up[0].pos == (22, 11)
    bow = [it for it in _items(w) if it.otyp == _BOW_OTYP]
    assert len(bow) == 1
    assert bow[0].pos == (40, 11)
    assert bow[0].blessed and not bow[0].cursed
    assert bow[0].spe == 0
    sur = [m for m in _mons(w) if m.name == "Scorpius"]
    assert len(sur) == 1
    assert sur[0].pos == (40, 11)
    assert not sur[0].mpeaceful
    chests = [it for it in _items(w) if it.otyp == _CHEST_OTYP]
    assert len(chests) == 1
    assert chests[0].pos == (40, 11)
    # the eight coord= rows (fragment (36..38, 9..11) -> absolute
    # (39..41, 10..12)); the SEEDED random draws may stack on the same
    # squares (otyp 293 x2 at (40,10)) -- pin the otyp-square pairs the
    # probe measured for the coord rows.
    coord_rows = [
        (39, 10),
        (39, 11),
        (39, 12),
        (40, 10),
        (40, 12),
        (41, 10),
        (41, 11),
        (41, 12),
    ]
    squares = set(it.pos for it in _items(w))
    for pos in coord_rows:
        assert pos in squares


def test_goal_traps():
    """The six random traps (the SEEDED draws -- Wave 261 re-grounded:
    arrow, bear, landmine, rocktrap, spiked pit, web)."""
    w, _des = _build(rangoal)
    assert len(w.traps) == 6
    types = sorted(t.trap_type.name for t in w.traps.values())
    assert types == [
        "ARROW_TRAP",
        "BEAR_TRAP",
        "LANDMINE",
        "ROCKTRAP",
        "SPIKED_PIT",
        "WEB",
    ]


def test_goal_doors():
    """The fourteen door rows become FOURTEEN door squares (the clean
    Wave-176 case: every row lands on a fragment door square) and the
    four ``locked`` rows' squares carry LOCKED."""
    w, _des = _build(rangoal)
    doors = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).door_mask
    ]
    assert sorted(doors) == [
        (15, 9),
        (25, 11),
        (27, 11),
        (28, 12),
        (35, 11),
        (40, 4),
        (40, 8),
        (40, 14),
        (40, 17),
        (45, 11),
        (49, 9),
        (54, 11),
        (56, 9),
        (68, 6),
    ]
    locked = [
        (x, y) for (x, y) in doors if w.map.tile_at((x, y)).door_mask & DoorMask.LOCKED
    ]
    assert sorted(locked) == [(15, 9), (27, 11), (49, 9), (56, 9)]


def test_goal_crowd():
    """The twenty-eight-monster crowd: Scorpius, the nine positional
    centaurs at the bow's guard, the four corner mountain centaurs,
    the two random centaur rows (the SEEDED draws land on two PLAINS
    centaurs -- CENTAUR class), the two ``{class="C"}`` rows (the
    SEEDED draws land on ONE cave spider + one plains centaur) + the
    closing ``{class="s"}`` row (the SEEDED draw lands on a plain
    centaur) and the six positional + two random scorpions."""
    w, _des = _build(rangoal)
    assert len(_mons(w)) == 28
    centaurs = _class_mons(w, MonsterClass.CENTAUR)
    assert len(centaurs) == 18
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws:
    # the two random rows now land on forest / mountain centaurs)
    assert (
        sorted(m.name for m in centaurs)
        == [
            "forest centaur",
        ]
        * 8
        + ["mountain centaur"] * 9
        + ["plains centaur"] * 1
    )
    spiders = _class_mons(w, SPIDER)
    # the eight scorpions are ALSO SPIDER class (the Wave-179 measured
    # fact) + Scorpius himself + the one 'C' row's cave spider -- the
    # count sees them all; the other 'C' row and the 's' row landed on
    # plains centaurs (the seeded class draws).
    assert (
        sorted(m.name for m in spiders)
        == ["Scorpius", "cave spider"]
        + [
            "scorpion",
        ]
        * 8
    )
    scorps = [m for m in _mons(w) if m.name == "scorpion"]
    assert len(scorps) == 8
    # the six positional rows' pinned squares (fragment -> +(3,1)):
    # (6,3), (75,3), (6,18), (75,18), (44,11), (36,10).
    positions = sorted(m.pos for m in scorps)
    for pos in ((6, 3), (36, 10), (44, 11), (6, 18), (75, 3), (75, 18)):
        assert pos in positions
    assert all(not m.mpeaceful for m in _mons(w))


def test_goal_nondiggable_lit_and_wallify():
    """The whole-fragment non_diggable wall (MEASURED: 1520 squares),
    the lit region's seeded 1520 lit squares and the closing
    ``des.wallify()`` (the map's STONE count post-wallify -- the
    MEASURED 425)."""
    w, _des = _build(rangoal)
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 1520
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1520
    stone = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.STONE
    )
    assert stone == 425


# ------------------------------------------------------------
# the two fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Ran-fila: the mines double-init shape (NO ``lit`` -- the
    BOOL_RANDOM draw; the seeded roll lit the level UNLIT), the
    coordinate-less stairs, the seven random objects (the eighth floor
    item is a kit drop -- the Wave-168 kit lesson), the four traps,
    the seven-monster crowd (the two mountain + the three forest centaurs
    + the ``C`` row's SEEDED draw -- a mountain centaur, CENTAUR class --
    + the scorpion row).  The Wave-185 fix restored the dat's third
    forest centaur (the port had two)."""
    w, _des = _build(ranfila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 8
    mons = _mons(w)
    assert len(mons) == 7
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws:
    # the 'C' row now lands on a forest centaur)
    assert len([m for m in mons if m.name == "mountain centaur"]) == 2
    assert len([m for m in mons if m.name == "forest centaur"]) == 4
    spider = _class_mons(w, SPIDER)
    assert sorted(m.name for m in spider) == ["scorpion"]
    assert all(not m.mpeaceful for m in mons)
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 0


def test_filb_shape():
    """Ran-filb: the mines double-init shape (the seeded roll lit the
    level UNLIT), the coordinate-less stairs, the eleven random
    objects, the four traps, the seven-monster crowd (the four
    mountain centaurs + the ``C`` row's SEEDED draw -- a mountain
    centaur, CENTAUR class -- + the two scorpion rows)."""
    w, _des = _build(ranfilb)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 13
    mons = _mons(w)
    assert len(mons) == 7
    # Wave 261 re-grounded (the genesis roll shifted the seeded draws)
    assert len([m for m in mons if m.name == "mountain centaur"]) == 4
    assert len([m for m in mons if m.name == "forest centaur"]) == 0
    spider = _class_mons(w, SPIDER)
    assert sorted(m.name for m in spider) == ["scorpion", "scorpion"]
    assert len([m for m in mons if m.name == "scorpion"]) == 2
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 0


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Ran-strt", "Ran-loca", "Ran-fila", "Ran-filb", "Ran-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
