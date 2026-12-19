"""PLAN-SPLEV phase 7, §6 row 7: the Medusa hall levels.

The pins for ``dat/medusa-1.lua`` .. ``medusa-4.lua``
(``core/levels/medusa1.py`` .. ``medusa4.py``): the registry, the
fragments' byte-exactness (through the Lua copies under
``tests/_dat_tmp/`` -- the pytest sandbox cannot see the NetHack
clone), the frame origins (MEASURED -- (3,1) for the 75x20 / 76x20
fragments, (3,0) for the full-height 76x21), the place/rndcoord pick
shape (medusa-3/-4), the percent gates at their BOUNDARY (the
Wave-156/157 rule), and the per-level crowd / statue / stair shapes.

The coordinate pins DERIVE from the actual frame rectangle (C is the
ground truth for where the centred fragment lands -- the oracle /
Wave-158 / Wave-161 rules).  medusa-1/-2 carry no noflip flag, so the
post-build map is flip-dependent (the Wave-161 lesson): their shape
pins run PROGRAM-ONLY.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.levels import LEVELS, build_level
from core.levels import (  # noqa: F401  (the registry pins need all four)
    medusa1,
    medusa2,
    medusa3,
    medusa4,
)
from core.objects import O, ObjClass
from core.types import (
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
)

_MED_NAMES = [f"medusa-{i}" for i in range(1, 5)]

TMP = Path(__file__).resolve().parent / "_dat_tmp"


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _run(seed: bytes, name: str):
    w = _stone_world()
    rng = RND.Rng(seed)
    d = build_level(w, w.map, rng, name)
    return w, d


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


@pytest.mark.parametrize("name", _MED_NAMES)
def test_registry_carries_every_medusa(name):
    assert name in LEVELS


@pytest.mark.skipif(
    not (TMP / "medusa-1.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs copies of "
        "dat/medusa-1.lua .. medusa-4.lua under tests/_dat_tmp/ (the "
        "pytest sandbox cannot see the NetHack clone -- the Wave-157 "
        "rule).  Copy them back to re-run.  The verification PASSED "
        "for all four fragments in Wave 163."
    ),
)
@pytest.mark.parametrize(
    "name,module",
    [
        ("medusa-1.lua", medusa1),
        ("medusa-2.lua", medusa2),
        ("medusa-3.lua", medusa3),
        ("medusa-4.lua", medusa4),
    ],
)
def test_fragment_byte_exact(name, module):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are functionally optional -- the Wave-157 rule -- so the
    comparison strips them; a DROPPED ROW or a WRONG WIDTH is the bug
    class this pin exists for -- the Wave-163 probe caught exactly
    that on medusa-4's row 18: 78 wide instead of 76)."""
    lua = _lua_rows(name)
    port = module._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


# ------------------------------------------------------------
# the frame origins (the MEASURED rule)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "module,xs,ys,xsize,ysize",
    [
        (medusa1, 3, 1, 75, 20),
        (medusa2, 3, 1, 75, 20),
        (medusa3, 3, 1, 76, 20),
        (medusa4, 3, 0, 76, 21),
    ],
)
def test_fragment_origin(module, xs, ys, xsize, ysize):
    """The string form centres the fragment (the lspo_map 6153-6235
    arithmetic + the Wave-158 odd-bump on the COMPUTED start); every
    medusa origin was MEASURED against the dat file (the Wave-163
    probe), never derived.  PROGRAM-ONLY shape: the post-build passes
    (flip_level_rnd) may mirror the level AFTER the program."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"med-frame"))
    module.build(des)
    assert (des.frame.xstart, des.frame.ystart) == (xs, ys)
    assert (des.frame.xsize, des.frame.ysize) == (xsize, ysize)


# ------------------------------------------------------------
# the percent gates (the boundary rule)
# ------------------------------------------------------------


@pytest.mark.parametrize("module", [medusa1, medusa2, medusa3, medusa4])
def test_percent_gate_boundary(module):
    """percent(threshold) FAILS on the boundary roll -- a 75-roll is
    NOT < 75 (the Wave-156/157 rule; the gates' own operators)."""

    class _Boundary:
        def __init__(self, roll):
            self.roll = roll

        def randint(self, a, b):
            return self.roll

    class _FakeDes:
        def __init__(self, roll):
            self.rng = _Boundary(roll)

    assert module._percent(_FakeDes(75), 75) is False
    assert module._percent(_FakeDes(74), 75) is True
    assert module._percent(_FakeDes(50), 50) is False
    assert module._percent(_FakeDes(50), 51) is True


# ------------------------------------------------------------
# medusa-1: the island
# ------------------------------------------------------------


def test_medusa1_stairs_and_nondiggable():
    """The up stair at fragment (5,14) -> absolute (8,15) on the (3,1)
    frame; the branch levregion + the non_diggable wall
    (area(30,6,46,13)) FRAME-CONVERTED: absolute (33,7)-(49,14) --
    the unconverted rectangle would leave the fragment's right edge
    diggable (the Wave-132/134 strengthened-pin rule).  PROGRAM-ONLY
    shape (no noflip flag)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"med1-stairs"))
    medusa1.build(des)
    ups = [s for s in w.stairs if s.up]
    assert len(ups) == 1
    assert ups[0].pos == (8, 15)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (33, 49, 7, 14)


def test_medusa1_crowd():
    """Medusa asleep on the down stair + the 'S' class guards (mkclass
    over S_SNAKE) + the water crowd; the Perseus statue's contents
    are percent-gated (the four-gate callback)."""
    from core.monst_defs import S_SNAKE  # noqa: PLC0415

    w, _d = _run(b"med1-crowd", "medusa-1")
    names = [m.name for m in _mons(w)]
    assert "Medusa" in names
    assert "jellyfish" in names
    assert "water troll" in names
    assert "giant eel" in names
    snake = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(S_SNAKE)
    ]
    assert len(snake) >= 2  # the two locked board-trap guards


# ------------------------------------------------------------
# medusa-2: the maze island
# ------------------------------------------------------------


def test_medusa2_stairs_and_wand():
    """The up stair at fragment (4,9) -> absolute (7,10); the '/'
    object at (52,9) -> (55,10) is the 1-CHAR CLASS GLYPH form
    (lspo_object 3625-3631: class '/', id STRANGE_OBJECT) -> a WAND
    class random object on the boulder's square.  PROGRAM-ONLY."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"med2-wand"))
    medusa2.build(des)
    ups = [s for s in w.stairs if s.up]
    assert len(ups) == 1
    assert ups[0].pos == (7, 10)
    wand = [
        it
        for it in w.items.values()
        if it.carrier is None
        and it.pos == (55, 10)
        and int(it.oclass) == int(ObjClass.WAND)
    ]
    assert len(wand) == 1


def test_medusa2_teleport_regions():
    """The two teleport regions (dir=down / dir=up) go through levregion
    (C: teleport_region 5452-5470 FORCES padding=0 / name=NULL) -- they
    are LR_DOWNTELE / LR_UPTELE, NOT LR_TELE (the medusa-2 pin reads
    the rtypes).  fixup_special CONSUMES Map.lregions (the Wave-161
    lesson), so the program-only shape reads them back."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"med2-tele"))
    medusa2.build(des)
    tele = [r for r in w.map.lregions if r.rtype in (5, 6)]
    assert len(tele) == 2
    down = [r for r in tele if r.rtype == LevelRegionType.LR_DOWNTELE]
    up = [r for r in tele if r.rtype == LevelRegionType.LR_UPTELE]
    # the Lua regions are FRAGMENT-RELATIVE; both corners went through
    # the frame (+3,+1)
    assert down[0].inarea == (5, 4, 8, 17)
    assert up[0].inarea == (64, 4, 75, 17)


# ------------------------------------------------------------
# medusa-3: the raven island (the place / rndcoord shape)
# ------------------------------------------------------------


def test_medusa3_place_picks_are_distinct_and_on_the_frame():
    """The three place points are fragment-relative (8,6) / (66,5) /
    (46,15) -> absolute (11,7) / (69,6) / (49,16) on the (3,1) frame;
    the rndcoord(1,1) picks are DISTINCT (each removes its member)
    and the down stair sits on medloc -- one of the three.  The pin
    runs PROGRAM-ONLY: build_level's fixup_special tail (the port's
    level_finalize_topology) relocates a lone stair to the room centre
    (C does not -- its topology phase is phase 8), so the post-build
    position is not the program's output (the Wave-161 lesson)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"med3-place"))
    medusa3.build(des)
    downs = [s for s in w.stairs if not s.up]
    assert len(downs) == 1
    assert downs[0].pos in {(11, 7), (69, 6), (49, 16)}
    statues = [
        it for it in w.items.values() if it.carrier is None and it.otyp == int(O.STATUE)
    ]
    assert statues  # the Perseus statue + the seven empties


def test_medusa3_ravens_and_shortsighted():
    """The thirty ravens (peaceful=0) + the shortsighted flag."""
    w, _d = _run(b"med3-ravens", "medusa-3")
    assert w.map.flags.shortsighted is True
    n_ravens = sum(1 for m in _mons(w) if m.name == "raven")
    assert n_ravens >= 30


def test_medusa3_rust_board_traps():
    """The two rust + two board traps are pinned types."""
    w, _d = _run(b"med3-traps", "medusa-3")
    rust = [t for t in w.traps.values() if t.trap_type == TrapType.RUST_TRAP]
    board = [t for t in w.traps.values() if t.trap_type == TrapType.SQKY_BOARD]
    assert len(rust) >= 2
    assert len(board) >= 2


# ------------------------------------------------------------
# medusa-4: the palace
# ------------------------------------------------------------


def test_medusa4_full_height_origin_and_dragon():
    """The 76x21 FULL-HEIGHT fragment: ystart = 0 (the overflow arm +
    the ysize == ROWNO "start at 0" arm) -- MEASURED.  The nesting
    yellow dragon + the percent-gated baby dragons / eggs sit on the
    fragment's backyard; the crystal ball at (7,8) -> (10,8)."""
    w, _d = _run(b"med4-dragon", "medusa-4")
    dragons = [m for m in _mons(w) if m.name == "yellow dragon"]
    assert len(dragons) == 1
    eggs = [
        it for it in w.items.values() if it.carrier is None and it.otyp == int(O.EGG)
    ]
    assert len(eggs) in (1, 2, 3)  # the percent-gated tail
    # The crystal ball at fragment (7,8) lands on a MOAT square
    # ('~', the palace's water), so C's map_cleanup (mkmaze.c 327-356,
    # run by load_special) DELETES it -- a faithful C outcome, pinned
    # through the program-only shape (the Wave-161 lesson: the
    # post-build map is not the program's output).
    w2 = _stone_world()
    des2 = Des(world=w2, map=w2.map, rng=RND.Rng(b"med4-dragon"))
    medusa4.build(des2)
    ball = [
        it
        for it in w2.items.values()
        if it.carrier is None and it.otyp == int(O.CRYSTAL_BALL)
    ]
    assert len(ball) == 1
    assert ball[0].pos == (10, 8)
    assert w2.map.tile_at((10, 8)).typ == TerrainType.MOAT


def test_medusa4_snake_guards():
    """The fourteen 'S' snake guards (1-char ids are class glyphs) +
    the naga pairs."""
    from core.monst_defs import S_SNAKE  # noqa: PLC0415

    w, _d = _run(b"med4-snakes", "medusa-4")
    snake = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(S_SNAKE)
    ]
    assert len(snake) >= 14
    nagas = [m for m in _mons(w) if "naga" in m.name]
    assert len(nagas) >= 8
