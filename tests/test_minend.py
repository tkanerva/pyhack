"""PLAN-SPLEV phase 7, §6 row 6: the Mines' end levels.

The pins for ``dat/minend-1.lua`` .. ``minend-3.lua`` (``core/levels/
minend1.py`` .. ``minend3.py``): the registry, the fragment frame
origins (the Wave-158 bump rules, MEASURED per the Wave-161 rule), the
mimic niches + the achievement luckstone (minend-1), the wine-cellar
terrains + the engravings + the treasure chamber (minend-2), and the
catacombs' wallify + the level-teleport traps + the mazewalk SKIP (the
program-only shape -- minend-3 carries no noflip flag).

The coordinate pins DERIVE from the actual frame / room rectangles (C
is the ground truth for where the centred fragment lands -- the
oracle / Wave-158 / Wave-161 rules).
"""

from __future__ import annotations

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.levels import LEVELS, build_level
from core.levels import (  # noqa: F401  (the registry pins need all three)
    minend1,
    minend2,
    minend3,
)
from core.objects import O
from core.types import (
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
)

_END_NAMES = [f"minend-{i}" for i in range(1, 4)]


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


def _floor_items(w):
    return [it for it in w.items.values() if it.carrier is None]


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _tiles(w, typ):
    return [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == typ
    ]


# ------------------------------------------------------------
# the registry
# ------------------------------------------------------------


@pytest.mark.parametrize("name", _END_NAMES)
def test_registry_carries_every_minend(name):
    assert name in LEVELS


# ------------------------------------------------------------
# minend-1: the fragment frame + the mimic niches
# ------------------------------------------------------------


def test_minend1_fragment_origin():
    """The 75x18 fragment (MEASURED -- the Wave-157 probe) centres:
    xstart = 2 + ((78-2-75)//2) = 2 -> EVEN -> the Wave-158 odd-bump
    -> 3; ystart = 2 + ((20-2-18)//2) = 2 -> EVEN -> 3 (no overflow:
    3 + 18 = 21).  PROGRAM-ONLY shape: minend-1 carries no noflip flag,
    so flip_level_rnd may mirror the level AFTER the program (the
    Wave-161 lesson) -- the post-build map is not the program's
    output."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend1-frame"))
    minend1.build(des)
    assert des.frame.xstart == 3
    assert des.frame.ystart == 3
    # the fragment's top-left corner is the border wall ('-')
    assert w.map.tile_at((3, 3)).typ == TerrainType.HWALL


def test_minend1_niches_and_mimics():
    """The four disguised mimics (class 'm' -> mkclass over S_MIMIC)
    each sit on a niche square; the appear_as arm is the Wave-154 named
    SKIP (no m_ap_type), so the mimic is a plain mimic-typed monster.
    The luckstone sits on its OWN niche square (C's place[5] block):
    the strengthened pin -- an index mutation place[5]->place[6] would
    move the stone to C's "empty" entry, a square with no other object,
    and a count-of-one pin would not see it (the Wave-132/134 rule)."""
    w, _d = _run(b"minend1-niches", "minend-1")
    from core.monst_defs import S_MIMIC  # noqa: PLC0415

    mimics = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(S_MIMIC)
    ]
    assert len(mimics) == 4  # place[7], [1], [2], [3] carry disguises
    luck = [it for it in _floor_items(w) if it.otyp == int(O.LUCKSTONE)]
    assert len(luck) == 1
    same_square = [it for it in _floor_items(w) if it.pos == luck[0].pos]
    assert len(same_square) == 3


def test_minend1_secret_doors_and_stair():
    """The seven locked secret doors ('S' in the fragment is SDOOR;
    des.door("locked") re-masks them) + the explicit up stair at
    fragment (36,4) -> absolute (39,7) on the (3,3) frame.  The
    non_diggable wall (area(0,0,74,17)) is FRAME-CONVERTED: on the
    (3,3) frame it covers x (3,77) / y (3,20) -- the unconverted
    (0,0)-(74,17) would leave the fragment's right edge undiggable
    (the Wave-132/134 strengthened-pin rule).  PROGRAM-ONLY shape:
    minend-1 carries no noflip flag, so post-build stair positions are
    flip-dependent (the Wave-161 lesson)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend1-doors"))
    minend1.build(des)
    ups = [s for s in w.stairs if s.up]
    assert len(ups) == 1
    assert ups[0].pos == (39, 7)
    doors = _tiles(w, TerrainType.DOOR)
    sdoors = _tiles(w, TerrainType.SDOOR)
    # the fragment's four 'S' squares are SDOOR terrain; the seven
    # locked doors write DOOR terrain where the square was floor/wall
    assert len(doors) + len(sdoors) >= 7
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 77, 3, 20)


# ------------------------------------------------------------
# minend-2: the wine cellar
# ------------------------------------------------------------


def test_minend2_fragment_origin():
    """The 75x18 fragment centres: xstart = 2 + ((78-2-75)//2) = 2 ->
    EVEN -> 3; ystart = 2 + ((20-2-18)//2) = 2 -> EVEN -> 3 (no
    overflow: 3 + 18 = 21).  PROGRAM-ONLY shape (no noflip flag)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend2-frame"))
    minend2.build(des)
    assert des.frame.xstart == 3
    assert des.frame.ystart == 3


def test_minend2_engravings_and_stair():
    """The Trespassers engravings at fragment (12,3) / (12,4) ->
    absolute (15,6) / (15,7); the explicit up stair at (36,4) ->
    (39,7).  PROGRAM-ONLY shape (no noflip flag)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend2-engr"))
    minend2.build(des)
    engr = [
        (x, y, w.map.tile_at((x, y)).engr.text)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).engr is not None
    ]
    texts = {t for _, _, t in engr}
    assert "You are now entering the Gnome King's wine cellar." in texts
    assert "Trespassers will be persecuted!" in texts
    ups = [s for s in w.stairs if s.up]
    assert len(ups) == 1
    assert ups[0].pos == (39, 7)


def test_minend2_teleport_region_is_level_coords():
    """des.teleport_region({region=..., region_islev=1}): the region IS
    level coordinates (C converts neither corner) -- the lregion record
    carries in_islev True and the raw rectangle (23,3)-(48,16).
    fixup_special CONSUMES Map.lregions (the Wave-161 lesson), so the
    program-only shape reads it back."""
    w2 = _stone_world()
    d2 = Des(world=w2, map=w2.map, rng=RND.Rng(b"minend2-tele"))
    minend2.build(d2)
    tele = [r for r in w2.map.lregions if r.rtype == LevelRegionType.LR_TELE]
    assert len(tele) == 1
    assert tele[0].inarea == (23, 3, 48, 16)
    assert tele[0].in_islev is True


def test_minend2_treasure_chamber():
    """The treasure chamber's named gems + the achievement luckstone;
    the booze cellar's potions of booze."""
    w, _d = _run(b"minend2-treasure", "minend-2")
    otypes = {int(it.otyp) for it in _floor_items(w)}
    assert int(O.LUCKSTONE) in otypes
    assert int(O.DIAMOND) in otypes
    assert int(O.POT_BOOZE) in otypes


def test_minend2_percent_gate_boundary():
    """The Wave-156/157 rule: percent(threshold) FAILS on the boundary
    roll -- a 50-roll preset is NOT < 50.  minend-2's four gated
    terrain blocks each carry one percent(50) draw; the boundary pin is
    the gate's own operator (the minetn2._percent boundary pin's shape,
    re-confirmed through the module's import)."""

    class _Boundary:
        def randint(self, a, b):
            return 50  # the boundary roll: percent(50) is FALSE

    class _FakeDes:
        rng = _Boundary()

    assert minend2._percent(_FakeDes(), 50) is False
    assert minend2._percent(_FakeDes(), 51) is True


# ------------------------------------------------------------
# minend-3: the catacombs
# ------------------------------------------------------------


def test_minend3_fragment_origin():
    """The 76x17 fragment (MEASURED -- the Wave-157 probe), table form
    halign="center" / valign="bottom": xstart = 2 + ((78-2-76)//2) =
    2 -> 3; ystart = 20 - 17 - 1 = 2 -> EVEN -> the odd-bump -> 3 (no
    overflow: 3 + 17 = 20).  PROGRAM-ONLY shape (no noflip flag)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend3-frame"))
    minend3.build(des)
    assert des.frame.xstart == 3
    assert des.frame.ystart == 3
    assert des.frame.ysize == 17
    # the fragment's bottom row sits one row above the maze floor
    assert des.frame.ystart + des.frame.ysize <= w.map.height


def test_minend3_wallify_and_stair():
    """des.wallify() runs the single-square wallify pass; the explicit
    up stair at fragment (42,8).  PROGRAM-ONLY shape (minend-3 carries
    no noflip flag -- the Wave-161 lesson)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend3-wall"))
    minend3.build(des)
    ups = [s for s in w.stairs if s.up]
    assert len(ups) == 1
    # the stair square is STAIRS terrain (the explicit arm forces it)
    assert w.map.tile_at(ups[0].pos).typ == TerrainType.STAIRS


def test_minend3_level_teleport_traps():
    """The two 'level teleport' traps (the one-time annoyance factor)
    read place[2] / place[1] -- the shuffled entries; both are
    LEVEL_TELEPORTER traps at the niche squares."""
    w, _d = _run(b"minend3-traps", "minend-3")
    lt = [t for t in w.traps.values() if t.trap_type == TrapType.LEVEL_TELEPORTER]
    assert len(lt) == 2


def test_minend3_crowd_classes():
    """The M / V / Z / e class glyphs resolve (mkclass over S_MUMMY /
    S_VAMPIRE / S_ZOMBIE / S_EYE) and the ettin mummy spawns by name."""
    w, _d = _run(b"minend3-crowd", "minend-3")
    from core.monst_defs import S_EYE, S_MUMMY, S_VAMPIRE, S_ZOMBIE  # noqa: PLC0415

    mlets = {int(m.mdata.mlet) for m in _mons(w) if m.mdata is not None}
    assert int(S_MUMMY) in mlets
    assert int(S_VAMPIRE) in mlets
    assert int(S_ZOMBIE) in mlets
    assert int(S_EYE) in mlets
    names = {m.name for m in _mons(w)}
    assert "ettin mummy" in names


def test_minend3_mazewalk_is_the_named_skip():
    """des.mazewalk is C's lspo_mazewalk (phase 9, the bigrm-10 shape):
    the program does NOT call it -- the level's connectivity tail is
    incomplete until the corrmaze walker lands.  The pin is the absence
    (the build runs without raising) plus the SKIP row's presence in
    the module source."""
    import inspect  # noqa: PLC0415
    from pathlib import Path  # noqa: PLC0415

    src = Path(inspect.getsourcefile(minend3)).read_text(encoding="utf-8")
    assert "needs mazewalk" in src
    # and the build runs (the skip is a comment, not a call)
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minend3-mazewalk"))
    minend3.build(des)
