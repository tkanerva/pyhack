"""PLAN-SPLEV phase 9, §6 row 11: Vlad's Tower (tower1, tower2, tower3).

The pins for ``dat/tower1.lua`` / ``dat/tower2.lua`` /
``dat/tower3.lua`` (``core/levels/tower1.py`` .. ``tower3.py``): the
registry, the fragments' byte-exactness (through the Lua copies under
``tests/_dat_tmp/``), the frame origins (MEASURED -- (17, 5) for all
three), the level flags (mazelevel / noteleport / hardfloor + the
coder's solidify), the terrain counts, the ladder(s), the doors (the
fragment's own 'S' secret doors + the explicit door rows), the
monsters (Vlad / the shuffled niches / the vampire ladies / the
positional random rows), the chests (two with candle contents) and the
non_diggable wall.

The coordinate pins DERIVE from the frame rectangle the probe measured
(the Wave-167 measure-never-derive rule): origin (17, 5) for all three
(half-left: xstart = 2 + (78 - 2 - wid) / 4 -> 17 for a 15-wide
fragment, 2 + (78 - 2 - 19) / 4 -> 16 -> the odd-bump -> 17 for the
19-wide one; valign center: ystart = 2 + (20 - 2 - hei) / 2 -> 5 for
the 11-tall fragment, 4? -> the MEASURED 5 for the 13-tall one).
Every pin reads the PROGRAM-ONLY shape (``<mod>.build(des)`` directly).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.levels import LEVELS
from core.levels import tower1, tower2, tower3  # noqa: F401  (the registry)
from core.objects import O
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


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _build(mod, seed: bytes):
    w = _stone_world()
    rng: Any = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    mod.build(des)
    return w, des


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _floor(w):
    return [it for it in w.items.values() if it.carrier is None and it.pos is not None]


def _lua_rows(name: str):
    text = (TMP / name).read_text(encoding="utf-8")
    m = re.search(r"map = \[\[(.*?)\]\]", text, re.S)
    assert m is not None, f"no map in {name}"
    body = m.group(1)
    # C's mapfrag_fromstr counts the leading newline as an empty line;
    # the port's literals drop it (the Wave-156 rule).
    assert body.startswith("\n")
    return body[1:].split("\n")[:-1]


def _counts(w):
    out: dict = {}
    for row in w.map.tiles:
        for t in row:
            out[t.typ.name] = out.get(t.typ.name, 0) + 1
    return out


def _door_squares(w):
    return sorted(
        (x, y, w.map.tile_at((x, y)).door_mask)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )


# ------------------------------------------------------------
# the registry + the fragments
# ------------------------------------------------------------


@pytest.mark.parametrize("name", ["tower1", "tower2", "tower3"])
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(tower1, "tower1.lua"), (tower2, "tower2.lua"), (tower3, "tower3.lua")],
)
@pytest.mark.skipif(
    not (TMP / "tower3.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "the dat files under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy them "
        "back to re-run."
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
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


@pytest.mark.parametrize(
    "mod,size",
    [(tower1, (15, 11)), (tower2, (15, 11)), (tower3, (19, 13))],
)
def test_fragment_origin_and_size(mod, size):
    """MEASURED (the Wave-189 probe): all three fragments land at
    (17, 5) -- tower1/2's 15x11 and tower3's 19x13 (the halign
    half-left + valign center arithmetic, the PORT's x_maze_max 78 /
    y_maze_max 20)."""
    w, des = _build(mod, b"tower-frame")
    assert (des.frame.xstart, des.frame.ystart) == (17, 5)
    assert (des.frame.xsize, des.frame.ysize) == size


@pytest.mark.parametrize("mod", [tower1, tower2, tower3])
def test_level_flags(mod):
    """mazelevel / noteleport / hardfloor on the map + the coder's
    solidify field (lspo_level_flags 3768-3841)."""
    w, des = _build(mod, b"tower-flags")
    f = w.map.flags
    assert f.is_maze_lev is True
    assert f.noteleport is True
    assert f.hardfloor is True
    assert des.solidify is True
    assert des.allow_flips == 3  # no noflip flag


@pytest.mark.parametrize(
    "mod,expected",
    [
        (
            tower1,
            {
                "DOOR": 7,
                "HWALL": 68,
                "LADDER": 1,
                "ROOM": 35,
                "SDOOR": 6,
                "STONE": 1543,
                "THRONE": 1,
                "VWALL": 19,
            },
        ),
        (
            tower2,
            {
                "DOOR": 2,
                "HWALL": 69,
                "LADDER": 2,
                "ROOM": 35,
                "SDOOR": 10,
                "STONE": 1543,
                "VWALL": 19,
            },
        ),
        (
            tower3,
            {
                "DOOR": 1,
                "HWALL": 79,
                "LADDER": 1,
                "ROOM": 91,
                "SDOOR": 10,
                "STONE": 1469,
                "VWALL": 29,
            },
        ),
    ],
)
def test_terrain_counts(mod, expected):
    """The MEASURED per-terrain counts on the `probe` seed: the
    solidfill shell (STONE 1543 -- the solidfill wrote STONE, the
    fragment covers 165 / 165 / 247 squares), the fragment's own
    walls / rooms / secret doors, the THRONE of tower1's `\\.` row and
    the ladder squares."""
    w, _des = _build(mod, b"probe")
    assert _counts(w) == expected


def test_tower1_throne_square():
    """tower1's fragment row 5 `  |...\\.|.+.|` -- the mapfrag legend's
    `\\` is the THRONE terrain (mapfrag.py 161), at fragment (6, 5) ->
    absolute (23, 10) (origin (17, 5))."""
    w, _des = _build(tower1, b"probe")
    assert w.map.tile_at((23, 10)).typ == TerrainType.THRONE


# ------------------------------------------------------------
# tower1: the soldiers of the tower
# ------------------------------------------------------------


def test_tower1_monsters():
    """Vlad the Impaler at fragment (6,5) -> (23,10), the shuffled six
    niches' three 'V' class rows + the three vampire ladies (the
    vampire lady's neutral name is "vampire leader") with the WAITING
    flag, MEASURED on the `probe` seed."""
    w, _des = _build(tower1, b"probe")
    got = sorted((m.name, m.pos) for m in _mons(w))
    assert got == [
        ("Vlad the Impaler", (23, 10)),
        ("vampire", (20, 6)),
        ("vampire", (20, 14)),
        ("vampire leader", (24, 6)),
        ("vampire leader", (24, 14)),
        ("vampire leader", (28, 6)),
        ("vampire leader", (28, 14)),
    ]
    # the three vampire ladies (the waiting=1 rows) carry
    # STRAT_WAITFORU; Vlad carries it too from makemon's own strategy
    # (STRAT_APPEARMSG | STRAT_WAITFORU)
    from core.makemon import STRAT_WAITFORU

    waiting = sorted(m.pos for m in _mons(w) if m.mstrategy & STRAT_WAITFORU)
    assert waiting == [(23, 10), (24, 6), (24, 14), (28, 14)]


def test_tower1_is_genocided_helper():
    """C: nhl_is_genocided (nhlua.c 962-980) -- nh.is_genocided(name)
    is name_to_mon then svm.mvitals[i].mvflags & G_GENOD (the port reads
    world.mon_state)."""
    from core.mondata import G_GENOD, name_to_monplus

    w, des = _build(tower1, b"tower-genod")
    assert tower1._is_genocided(des, "vampire") is False
    i, _gend = name_to_monplus("vampire", 0)
    w.mon_state.mvitals[i].mvflags |= G_GENOD
    assert tower1._is_genocided(des, "vampire") is True
    # an unknown name answers False (C's i != NON_PM gate)
    assert tower1._is_genocided(des, "no such monster") is False


def test_tower1_doors():
    """The fragment's six 'S' secret doors (terrain SDOOR, the SECRET
    bit stripped by sel_set_door -- door_mask 0) + the seven explicit
    door rows at fragment -> absolute (origin (17, 5))."""
    w, _des = _build(tower1, b"probe")
    sd = [p for p in _door_squares(w) if p[2] == DoorMask(0)]
    assert [(x, y) for x, y, _m in sd] == [
        (20, 7),
        (20, 13),
        (24, 7),
        (24, 13),
        (28, 7),
        (28, 13),
    ]
    for x, y, _m in sd:
        assert w.map.tile_at((x, y)).typ == TerrainType.SDOOR
    expect = {
        (25, 8): DoorMask.CLOSED,  # closed 8,3 (fragment '+')
        (27, 8): DoorMask.CLOSED,  # closed 10,3
        (20, 9): DoorMask.CLOSED,  # closed 3,4
        (27, 10): DoorMask.LOCKED,  # locked 10,5
        (25, 12): DoorMask.LOCKED,  # locked 8,7
        (27, 12): DoorMask.LOCKED,  # locked 10,7
        (20, 11): DoorMask.CLOSED,  # closed 3,6
    }
    for pos, mask in expect.items():
        assert w.map.tile_at(pos).door_mask == mask, pos


def test_tower1_chests_and_candles():
    """The seven chests (the pinned (7,5) one + the four niche ones +
    the two contents chests) and the two candle contents: the
    math.random(4, 8) shim gave 6 / 7 candles on the `probe` seed."""
    w, _des = _build(tower1, b"probe")
    chests = sorted(it.pos for it in _floor(w) if it.otyp == int(O.CHEST))
    assert chests == [
        (20, 6),
        (20, 14),
        (24, 6),
        (24, 10),
        (24, 14),
        (28, 6),
        (28, 14),
    ]
    by_pos = {it.pos: it for it in _floor(w) if it.otyp == int(O.CHEST)}
    wax = [w.items[c] for c in by_pos[(24, 6)].contents]
    assert [(it.otyp, it.quan) for it in wax] == [(int(O.WAX_CANDLE), 6)]
    tallow = [w.items[c] for c in by_pos[(28, 14)].contents]
    assert [(it.otyp, it.quan) for it in tallow] == [(int(O.TALLOW_CANDLE), 7)]


def test_tower1_ladder_and_walls():
    """The down ladder at fragment (11,5) -> (28,10); the non_diggable
    15x11 wall area(0,0,14,10) -> absolute (17,5)-(31,15)."""
    w, _des = _build(tower1, b"probe")
    ladders = [s for s in w.stairs if s.is_ladder]
    assert len(ladders) == 1
    assert ladders[0].pos == (28, 10)
    assert ladders[0].up is False
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (17, 31, 5, 15)


# ------------------------------------------------------------
# tower2
# ------------------------------------------------------------


def test_tower2_monsters():
    """The shuffled ten niches' five monster rows, MEASURED on the
    `probe` seed: two '&' class rows (amorous demon -- the succubus /
    incubus neutral name, one of them ASLEEP), two hell hound pups and
    a winter wolf."""
    w, _des = _build(tower2, b"probe")
    got = sorted((m.name, m.pos, m.sleeping) for m in _mons(w))
    assert got == [
        ("amorous demon", (20, 6), 1),
        ("amorous demon", (30, 8), 0),
        ("hell hound pup", (18, 12), 0),
        ("hell hound pup", (30, 12), 0),
        ("winter wolf", (28, 14), 0),
    ]


def test_tower2_items():
    """The two contents chests (amulet of life saving / strangulation),
    the boots, the crystal plate mail and the shuffled spellbook pick
    (spellbook of invisibility on the `probe` seed)."""
    w, _des = _build(tower2, b"probe")
    floor = _floor(w)
    got = sorted((O(it.otyp).name, it.pos) for it in floor)
    assert got == [
        ("CHEST", (18, 8)),
        ("CHEST", (24, 6)),
        ("CRYSTAL_PLATE_MAIL", (24, 14)),
        ("SPE_INVISIBILITY", (20, 14)),
        ("WATER_WALKING_BOOTS", (28, 6)),
    ]
    by_pos = {it.pos: it for it in floor}
    for pos, name in (
        ((18, 8), "AMULET_OF_STRANGULATION"),
        ((24, 6), "AMULET_OF_LIFE_SAVING"),
    ):
        gotc = [w.items[c].otyp for c in by_pos[pos].contents]
        assert gotc == [int(getattr(O, name))], (pos, gotc)


def test_tower2_ladders_doors_walls():
    """The ladder pair (up at fragment (11,5) -> (28,10); down at
    (3,7) -> (20,12)), the two locked doors, and the non_diggable
    15x11 wall."""
    w, _des = _build(tower2, b"probe")
    ups = sorted((s.pos, s.up) for s in w.stairs if s.is_ladder)
    assert ups == [((20, 12), False), ((28, 10), True)]
    assert w.map.tile_at((27, 9)).door_mask == DoorMask.LOCKED  # locked 10,4
    assert w.map.tile_at((26, 12)).door_mask == DoorMask.LOCKED  # locked 9,7
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (17, 31, 5, 15)


# ------------------------------------------------------------
# tower3
# ------------------------------------------------------------


def test_tower3_monsters():
    """The unshuffled ten niches: the 'D' row (white dragon at
    fragment (13,5) -> (30,10)), the two positional random monsters at
    (12,4)/(12,6) and the six plain random rows -- MEASURED on the
    `probe` seed."""
    w, _des = _build(tower3, b"probe")
    got = sorted((m.name, m.pos) for m in _mons(w))
    assert got == [
        ("jackal", (28, 8)),
        ("jackal", (28, 10)),
        ("jackal", (29, 8)),
        ("jackal", (29, 11)),
        ("lichen", (29, 9)),
        ("lichen", (30, 14)),
        ("newt", (19, 10)),
        ("newt", (22, 6)),
        ("newt", (29, 12)),
        ("newt", (30, 11)),
        ("white dragon", (30, 10)),
    ]


def test_tower3_objects_and_traps():
    """The four object + trap pairs on the (unshuffled) niches 1-4:
    long sword (3,3) -> (20,8), lock pick (5,1) -> (22,6), elven
    cloak (9,1) -> (26,6), blindfold (13,1) -> (30,6)."""
    w, _des = _build(tower3, b"probe")
    got = sorted((O(it.otyp).name, it.pos) for it in _floor(w))
    assert got == [
        ("BLINDFOLD", (30, 6)),
        ("ELVEN_CLOAK", (26, 6)),
        ("LOCK_PICK", (22, 6)),
        ("LONG_SWORD", (20, 8)),
    ]
    traps = sorted(
        ((t.trap_type, t.pos) for t in w.traps.values()), key=lambda p: p[1]
    )
    assert traps == [
        (TrapType.TRAPDOOR, (20, 8)),
        (TrapType.SPIKED_PIT, (22, 6)),
        (TrapType.SQKY_BOARD, (26, 6)),
        (TrapType.POLY_TRAP, (30, 6)),
    ]


def test_tower3_ladder_door_region_walls():
    """The up ladder at fragment (5,7) -> (22,12); the locked entry
    door (14,5) -> (31,10); the branch levregion (region_islev is
    ABSENT -> the corners go through get_location: (2,5) -> (19,10));
    the non_diggable 19x13 wall area(0,0,18,12) -> (17,5)-(35,17)."""
    w, _des = _build(tower3, b"probe")
    ladders = [s for s in w.stairs if s.is_ladder]
    assert len(ladders) == 1
    assert ladders[0].pos == (22, 12) and ladders[0].up is True
    assert w.map.tile_at((31, 10)).door_mask == DoorMask.LOCKED
    branch = [r for r in w.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (19, 10, 19, 10)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (17, 35, 5, 17)
