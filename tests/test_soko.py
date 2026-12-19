"""PLAN-SPLEV phase 7, §6 row 10: the Sokoban levels (soko1-1 .. soko4-2).

The pins for the eight ``dat/soko*.lua`` programs (``core/levels/soko*.py``):
the registry, the fragments' byte-exactness (through the Lua copies
under ``tests/_dat_tmp/``), the frame origins (MEASURED), the level
flags (the sokoban flag + the soko4 hardfloor), the boulders, the trap
rows (rolling boulder + holes / pits), the monster-generation
exclusions, the stairs / doors / non_diggable walls, the soko1 mimics +
the percent reward gates (through the gate-value rng stand-in), the
soko4 branch levregions, and the end-to-end build (the premapped +
solidify post passes).

The coordinate pins DERIVE from the actual frame rectangle (C is the
ground truth for where the centred fragment lands -- the oracle /
Wave-158 / Wave-161 rules).  The soko levels carry NO noflip flag, so
the post-build map MAY be mirrored; every program-only pin below reads
the PROGRAM-ONLY shape (``sokoXX.build(des)`` directly).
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
from core.levels import soko11, soko12, soko21, soko22  # noqa: F401
from core.levels import soko31, soko32, soko41, soko42  # noqa: F401
from core.objects import OBJECTS, O
from core.objects_defs import ObjClass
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

# C: the eight programs, their dat stems, their fragments (width,
# height) and their MEASURED origins -- the lspo_map 6153-6235 string
# form: xstart = 2 + ((78 - 2 - wid) // 2) -> odd bump; ystart =
# 2 + ((20 - 2 - hei) // 2) with the PORT's y_maze_max = 20 (the
# level_frame's (height - 1) & ~1; C's maze bound is 19) -> odd bump.
_LEVELS = [
    ("soko11", "soko1-1.lua", soko11, (26, 18), (27, 3)),
    ("soko12", "soko1-2.lua", soko12, (26, 17), (27, 3)),
    ("soko21", "soko2-1.lua", soko21, (20, 12), (31, 5)),
    ("soko22", "soko2-2.lua", soko22, (22, 13), (29, 5)),
    ("soko31", "soko3-1.lua", soko31, (29, 12), (25, 5)),
    ("soko32", "soko3-2.lua", soko32, (26, 14), (27, 5)),
    ("soko41", "soko4-1.lua", soko41, (14, 13), (33, 5)),
    ("soko42", "soko4-2.lua", soko42, (15, 11), (33, 5)),
]

# C: the boulder counts (one des.object("boulder", x, y) per row).
_BOULDER_COUNTS = {
    "soko1-1.lua": 18,
    "soko1-2.lua": 20,
    "soko2-1.lua": 13,
    "soko2-2.lua": 16,
    "soko3-1.lua": 20,
    "soko3-2.lua": 16,
    "soko4-1.lua": 10,
    "soko4-2.lua": 12,
}


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _build(mod, seed: bytes, presets=()):
    """Build the program on a seeded Rng; `presets` (a tuple of gate
    values) are served FIRST by a _ForcedRng stand-in, then the seeded
    Rng takes over (a constant stand-in STALLS the maker tails -- the
    Wave-158 rule)."""
    w = _stone_world()
    rng: Any = RND.Rng(seed)
    if presets:
        rng = _ForcedRng(rng, list(presets))
    des = Des(world=w, map=w.map, rng=rng)
    mod.build(des)
    return w, des


def _boulders(w):
    return [
        it
        for it in w.items.values()
        if it.carrier is None and it.pos is not None and it.otyp == int(O.BOULDER)
    ]


def _of_class(items, cls):
    """The items whose fine otyp belongs to `cls` (the ObjClass band:
    OBJECTS rows run bases[cls] .. bases[cls+1]-1, the port's
    objects.py class table)."""
    return [
        it
        for it in items
        if it.oclass == int(cls) or int(OBJECTS[it.otyp].oclass) == int(cls)
    ]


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
# the registry + the fragments + the origins
# ------------------------------------------------------------


def test_registry_carries_all_soko_levels():
    # the registry's keys are the dat-file STEMS (the Lua's own
    # des.level_init names the level); the module names drop the hyphen
    for _name, lua, _mod, _size, _origin in _LEVELS:
        assert lua[:-4] in LEVELS


@pytest.mark.skipif(
    not (TMP / "soko1-1.lua").exists(),
    reason=(
        "the byte-exact verification needs copies of the eight "
        "dat/soko*.lua under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy "
        "them back to re-run.  The verification PASSED in Wave 166."
    ),
)
def test_fragments_byte_exact():
    """The eight hand-ported _MAPs vs the dat files, row by row
    (trailing spaces are functionally optional -- the Wave-157 rule --
    so the comparison strips them; a DROPPED ROW or a WRONG WIDTH is
    the bug class this pin exists for)."""
    facts = []
    for _name, lua, mod, _size, _origin in _LEVELS:
        if not (TMP / lua).exists():
            continue
        rows = _lua_rows(lua)
        port = mod._MAP.split("\n")[:-1]
        if len(rows) != len(port):
            facts.append(f"{lua}: ROWCOUNT lua={len(rows)} port={len(port)}")
        for i, (lr, pr) in enumerate(zip(rows, port)):
            if lr.rstrip() != pr.rstrip():
                facts.append(f"{lua} row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts)


@pytest.mark.parametrize(
    "name,lua,mod,size,origin",
    [(n, l, m, s, o) for n, l, m, s, o in _LEVELS],
)
def test_fragment_origin(name, lua, mod, size, origin):
    """The string form centres every fragment (the lspo_map 6153-6235
    arithmetic + the odd-bump on the COMPUTED start); the origins are
    MEASURED against the dat files (the Wave-166 probe)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(name.encode()))
    mod.build(des)
    assert (des.frame.xsize, des.frame.ysize) == size
    assert (des.frame.xstart, des.frame.ystart) == origin


@pytest.mark.parametrize(
    "name,lua,mod,size,origin",
    [(n, l, m, s, o) for n, l, m, s, o in _LEVELS],
)
def test_level_flags_and_shell(name, lua, mod, size, origin):
    """The shared head of all eight programs: the solidfill shell, the
    five level flags (mazelevel / noteleport / premapped / sokoban /
    solidify; soko4 adds hardfloor), and the fragment carved over the
    slate -- a corridor square is ROOM, column 1 keeps its STONE (C's
    lvlfill_solid walk from x = 2)."""
    w, des = _build(mod, name.encode() + b"-flags")
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.noteleport is True
    assert w.map.flags.sokoban_rules is True
    assert des.premapped is True
    assert des.solidify is True
    assert w.map.flags.hardfloor is (name in ("soko41", "soko42"))
    # the origin square is the fragment's top-left; every origin here
    # carries a '-' or '|' wall on row 0 -- pick an interior '.' row
    ox, oy = origin
    probe = None
    for dy in range(size[1]):
        for dx in range(size[0]):
            if w.map.tile_at((ox + dx, oy + dy)).typ == TerrainType.ROOM:
                probe = (ox + dx, oy + dy)
                break
        if probe is not None:
            break
    assert probe is not None, f"{name}: no ROOM square carved"
    assert w.map.tile_at((1, 10)).typ == TerrainType.STONE


@pytest.mark.parametrize(
    "name,lua,mod,size,origin",
    [(n, l, m, s, o) for n, l, m, s, o in _LEVELS],
)
def test_boulders(name, lua, mod, size, origin):
    """One boulder per des.object(\"boulder\", x, y) row, every one
    inside the fragment."""
    w, _des = _build(mod, name.encode() + b"-boulders")
    rocks = _boulders(w)
    expected = _BOULDER_COUNTS[lua]
    assert len(rocks) == expected, f"{name}: {len(rocks)} != {expected}"
    ox, oy = origin
    outside = [
        r
        for r in rocks
        if not (ox <= r.pos[0] < ox + size[0] and oy <= r.pos[1] < oy + size[1])
    ]
    assert not outside, str([(r.pos) for r in outside][:6])


@pytest.mark.parametrize(
    "name,lua,mod,size,origin",
    [(n, l, m, s, o) for n, l, m, s, o in _LEVELS],
)
def test_trap_rows(name, lua, mod, size, origin):
    """The trap row(s): at least one rolling-boulder trap, every trap
    inside the fragment, and the hole / pit types only (soko1-3: holes;
    soko4: pits)."""
    w, _des = _build(mod, name.encode() + b"-traps")
    traps = list(w.traps.values())
    assert traps, f"{name}: no traps"
    ox, oy = origin
    for t in traps:
        assert t.trap_type in (
            TrapType.HOLE,
            TrapType.PIT,
            TrapType.ROLLING_BOULDER,
        ), (name, t.trap_type)
        assert ox <= t.pos[0] < ox + size[0] and oy <= t.pos[1] < oy + size[1], (
            name,
            t.pos,
        )
    kinds = [t.trap_type for t in traps]
    assert kinds.count(TrapType.ROLLING_BOULDER) >= 1, name
    if name in ("soko41", "soko42"):
        assert kinds.count(TrapType.PIT) >= 5, name
        assert TrapType.HOLE not in kinds, name
    else:
        assert kinds.count(TrapType.HOLE) >= 10, name
        assert TrapType.PIT not in kinds, name


@pytest.mark.parametrize(
    "name,lua,mod,size,origin",
    [(n, l, m, s, o) for n, l, m, s, o in _LEVELS],
)
def test_nondiggable_whole_fragment(name, lua, mod, size, origin):
    """The whole-fragment non_diggable / non_passwall walls:
    area(0,0,w-1,h-1) -> the fragment rectangle.  THE mutation pin:
    neuter the non_diggable write and this fails."""
    w, _des = _build(mod, name.encode() + b"-nd")
    ox, oy = origin
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    assert nd, f"{name}: nothing non-diggable"
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (
        ox,
        ox + size[0] - 1,
        oy,
        oy + size[1] - 1,
    )


@pytest.mark.parametrize(
    "name,lua,mod,size,origin",
    [(n, l, m, s, o) for n, l, m, s, o in _LEVELS],
)
def test_exclusions(name, lua, mod, size, origin):
    """The monster-generation exclusion rectangle(s) over the filled
    holes / pits, every one inside the fragment."""
    w, _des = _build(mod, name.encode() + b"-excl")
    ez = w.map.exclusions
    assert ez, f"{name}: no exclusions"
    # the exclusion rectangles are ABSOLUTE (C's exclusion corners go
    # through get_location -- no region_islev), so they carry the frame
    ox, oy = origin
    for z in ez:
        assert z.zonetype == 7, (name, z.zonetype)  # monster-generation
        assert (
            0 <= z.lx - ox <= z.hx - ox < size[0]
            and 0 <= z.ly - oy <= z.hy - oy < size[1]
        ), (name, (z.lx, z.ly, z.hx, z.hy))
    assert len(ez) == (2 if name == "soko42" else 1)


# ------------------------------------------------------------
# soko1-1 / soko1-2: mimics, doors, zoo, reward tail
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name,mod,seed", [("soko11", soko11, b"s1"), ("soko12", soko12, b"s2")]
)
def test_mimics(name, mod, seed):
    """The two boulder-disguised giant mimics -- the appear_as arm is
    the Wave-154 named SKIP (the mimic spawns, undisguised)."""
    w, _des = _build(mod, seed + b"-mimic")
    mimics = [m for m in w.actors.values() if not m.is_hero and m.name == "giant mimic"]
    assert len(mimics) == 2


@pytest.mark.parametrize(
    "name,mod,seed", [("soko11", soko11, b"s1"), ("soko12", soko12, b"s2")]
)
def test_random_objects(name, mod, seed):
    """The six random objects: four '%' (potion class) + one '=' + one
    '/' (the 1-char class forms).  The '%' draw is a random object of
    the WHOLE object table, so its class is NOT guaranteed; the '='
    and '/' draws ARE (the class gate), and the reward tail (soko1 only)
    adds the cursed scare-monster scroll."""
    w, _des = _build(mod, seed + b"-robjs")
    all_items = [
        it for it in w.items.values() if it.otyp != 0 and it.otyp != int(O.GOLD_PIECE)
    ]
    scrolls = _of_class(all_items, ObjClass.SCROLL)
    # the '=' random object is a scroll, so at least one scroll of the
    # level exists (soko1-1 / soko1-2 add the scare-monster scroll on
    # top -- the reward pins check it)
    assert len(scrolls) >= 1, name
    assert len(scrolls) <= 2, name
    # the six random objects + the level's fixed items all exist
    assert len(all_items) >= 6, name


@pytest.mark.parametrize(
    "name,mod,seed", [("soko11", soko11, b"s1"), ("soko12", soko12, b"s2")]
)
def test_stair_doors_zoo(name, mod, seed):
    """The down stair, the three reward doors (soko1-1: locked (23,13)
    + closed (17,11/13/15); soko1-2: locked (23,12) + closed
    (17,10/12/14)) and the irregular lit zoo room."""
    w, des = _build(mod, seed + b"-rooms")
    ox, oy = des.frame.xstart, des.frame.ystart
    stairs = [s for s in w.stairs if s.up is False]
    assert len(stairs) == 1
    # the fragment's '+' square (soko1-1 (22,11), soko1-2 (22,12))
    # carries the down stair
    door_xy = (23, 13) if name == "soko11" else (23, 12)
    tile = w.map.tile_at((ox + door_xy[0], oy + door_xy[1]))
    assert tile.door_mask & DoorMask.LOCKED, tile.door_mask
    zoos = [r for r in w.map.rooms if r.rtype == RoomType.ZOO]
    assert len(zoos) == 1, name
    assert zoos[0].irregular is True


def test_reward_gate_bag_variant():
    """soko1-1's percent(75) TRUE branch: the bag of holding + the
    amulet arm OFF, the engraving + the cursed scare-monster scroll on
    the picked square (one of the three set points).  The gate is
    pinned through its GATE VALUE (the _ForcedRng shape -- the maker
    draws interleave): a preset of 0 (roll < 75) opens the bag."""
    w, des = _build(soko11, b"s1-reward-a", presets=(0,))
    ox, oy = des.frame.xstart, des.frame.ystart
    bags = [
        it
        for it in w.items.values()
        if it.carrier is None and it.name == "bag of holding"
    ]
    amulets = [
        it
        for it in w.items.values()
        if it.carrier is None and it.otyp == int(O.AMULET_OF_REFLECTION)
    ]
    assert len(amulets) == 0
    assert len(bags) == 1
    # THE MUTATION PIN: the reward lands on one of the three set
    # points -- neuter the place selection (or the coord= conversion)
    # and this fails
    x, y = bags[0].pos
    assert (x, y) in (
        (ox + 16, oy + 11),
        (ox + 16, oy + 13),
        (ox + 16, oy + 15),
    ), (x, y)
    # the engraving + the cursed scroll share the square
    assert w.map.tile_at((x, y)).engr is not None
    scare = [
        it
        for it in w.items.values()
        if it.pos is not None and it.otyp == int(O.SCR_SCARE_MONSTER) and it.cursed
    ]
    assert len(scare) == 1 and scare[0].pos == (x, y)


def test_reward_gate_amulet_variant():
    """soko1-1's percent(75) FALSE branch (a preset of 75 -- the
    BOUNDARY: rn2(100) == 75 is NOT < 75): the amulet of reflection
    instead of the bag."""
    w, des = _build(soko11, b"s1-reward-b", presets=(75,))
    bags = [
        it
        for it in w.items.values()
        if it.carrier is None and it.name == "bag of holding"
    ]
    amulets = [
        it
        for it in w.items.values()
        if it.carrier is None and it.otyp == int(O.AMULET_OF_REFLECTION)
    ]
    assert len(bags) == 0
    assert len(amulets) == 1
    assert amulets[0].pos in (
        (des.frame.xstart + 16, des.frame.ystart + 11),
        (des.frame.xstart + 16, des.frame.ystart + 13),
        (des.frame.xstart + 16, des.frame.ystart + 15),
    ), amulets[0].pos


def test_soko12_reward_gate_percent25():
    """soko1-2's percent(25) gate: a preset of 0 opens the bag; a
    preset of 25 (the boundary) does not."""
    w, _des = _build(soko12, b"s2-reward-a", presets=(0,))
    bags = [
        it
        for it in w.items.values()
        if it.carrier is None and it.name == "bag of holding"
    ]
    assert len(bags) == 1
    w2, _des2 = _build(soko12, b"s2-reward-b", presets=(25,))
    bags2 = [
        it
        for it in w2.items.values()
        if it.carrier is None and it.name == "bag of holding"
    ]
    amulets2 = [
        it
        for it in w2.items.values()
        if it.carrier is None and it.otyp == int(O.AMULET_OF_REFLECTION)
    ]
    assert len(bags2) == 0
    assert len(amulets2) == 1


# ------------------------------------------------------------
# soko2-x / soko3-x: stairs + locked doors
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name,mod,seed,down,up,locked",
    [
        ("soko21", soko21, b"s21", (6, 10), (16, 4), ((18, 8),)),
        ("soko22", soko22, b"s22", (6, 11), (15, 6), ((19, 9), (19, 11))),
        ("soko31", soko31, b"s31", (11, 2), (23, 4), ((27, 9),)),
        ("soko32", soko32, b"s32", (3, 1), (20, 4), ((24, 9),)),
    ],
)
def test_stairs_and_locked_doors(name, mod, seed, down, up, locked):
    """The two stairs and the locked door(s) of the middle levels
    (fragment-relative -> absolute through the frame)."""
    w, des = _build(mod, seed + b"-stairs")
    ox, oy = des.frame.xstart, des.frame.ystart
    downs = [s for s in w.stairs if s.pos == (ox + down[0], oy + down[1]) and not s.up]
    ups = [s for s in w.stairs if s.pos == (ox + up[0], oy + up[1]) and s.up]
    assert len(downs) == 1, (name, "down")
    assert len(ups) == 1, (name, "up")
    for lx, ly in locked:
        tile = w.map.tile_at((ox + lx, oy + ly))
        assert tile.door_mask & DoorMask.LOCKED, (name, (lx, ly), tile.door_mask)


# ------------------------------------------------------------
# soko4-x: the branch levregion + the scrolls of earth
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name,mod,seed,square",
    [("soko41", soko41, b"s41", (6, 4)), ("soko42", soko42, b"s42", (3, 1))],
)
def test_branch_levregion(name, mod, seed, square):
    """The single-square branch levregion at the up-stair square
    (fragment-relative; C's levregion_add runs the corners through
    get_location -- no region_islev)."""
    w, des = _build(mod, seed + b"-branch")
    ox, oy = des.frame.xstart, des.frame.ystart
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1, name
    assert branch[0].inarea == (
        ox + square[0],
        oy + square[1],
        ox + square[0],
        oy + square[1],
    )


@pytest.mark.parametrize(
    "name,mod,seed", [("soko41", soko41, b"s41"), ("soko42", soko42, b"s42")]
)
def test_scrolls_of_earth(name, mod, seed):
    """The two scrolls of earth (the Lua's 'A little help')."""
    w, des = _build(mod, seed + b"-earth")
    ox, oy = des.frame.xstart, des.frame.ystart
    earth = [
        it
        for it in w.items.values()
        if it.carrier is None and it.pos is not None and it.otyp == int(O.SCR_EARTH)
    ]
    assert len(earth) == 2, name
    for it in earth:
        assert ox <= it.pos[0] < ox + 15 and oy <= it.pos[1] < oy + 13, (name, it.pos)
    # THE MUTATION PIN: the two scrolls sit on their fragment squares
    # (soko4-1: (2,11) + (3,11); soko4-2: (1,9) + (2,9)) -- neuter the
    # scroll-of-earth calls and this fails
    spots = ((2, 11), (3, 11)) if name == "soko41" else ((1, 9), (2, 9))
    for sx, sy in spots:
        assert any(it.pos == (ox + sx, oy + sy) for it in earth), (name, (sx, sy))


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name,lua,mod,size,origin",
    [(n, l, m, s, o) for n, l, m, s, o in _LEVELS],
)
def test_end_to_end_build(name, lua, mod, size, origin):
    """build_level runs the whole chain (program + C's post passes --
    premapped + solidify) without raising; the level keeps its flags,
    fixup_special consumes Map.lregions, and the solidify pass made the
    fragment's stone squares non-diggable."""
    w = _stone_world()
    rng = RND.Rng(name.encode() + b"-e2e")
    des = build_level(w, w.map, rng, lua[:-4])
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.sokoban_rules is True
    assert des.map.lregions == []  # fixup_special consumed them
    # solidify: a stone square outside the fragment is non-diggable
    ox, oy = origin
    assert w.map.tile_at((1, 10)).wall_info & W_NONDIGGABLE


# ------------------------------------------------------------
# helpers
# ------------------------------------------------------------


class _ForcedRng:
    """A gate-value stand-in (the test_knox shape): `presets` are the
    GATE VALUES the program's percent() gates read, in draw order --
    NOT raw draws.  Every width-100 draw (the percent gate's
    randint(0, 99)) pops the next preset value; every OTHER draw goes
    to the inner seeded Rng (the maker tails need real draws; a
    constant stand-in STALLS them -- the Wave-158 rule)."""

    def __init__(self, inner, presets):
        self._inner = inner
        self._presets = list(presets)

    def randint(self, a, b):
        if b - a + 1 == 100 and self._presets:
            return a + self._presets.pop(0)
        return self._inner.randint(a, b)

    def __getattr__(self, name):
        return getattr(self._inner, name)
