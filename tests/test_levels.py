"""PLAN-SPLEV phase 7: the level programs (core.levels).

The pins for the first hand-ported level, ``dat/bigrm-1.lua``: the
``lvlfill_solid`` bounds + the lit resolution (the phase-0 gap that
closed this wave), the registry + the ``build_level`` chain, and the
program's end-to-end shape on a real seeded ``Rng`` (the fragment's
centred origin, the level flags, the lit region, both stairs, the
15 / 6 / 28 counts) plus the ``percent(80)`` gate's two sides through
constant stand-ins.
"""

from __future__ import annotations

import pytest

from conftest import make_world
from core import des as D
from core import rnd as RND
from core.levels import LEVELS, build_level
from core.levels import bigrm1
from core.types import NO_ROOM, W_NONDIGGABLE, Map, TerrainType, Tile


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _run(seed: bytes, name: str = "bigrm-1"):
    w = _stone_world()
    rng = RND.Rng(seed)
    d = build_level(w, w.map, rng, name)
    return w, d


# ------------------------------------------------------------
# lvlfill_solid (sp_lev.c 374-388) + level_init's SOLIDFILL arm
# ------------------------------------------------------------


def test_level_init_solidfill_is_live_and_bounded():
    """C 378-379: x = 2..gx.x_maze_max, y = 0..gy.y_maze_max.  The
    mutation (starting the walk at x = 1) clears column 1's fields --
    the observable is the field-clear, not the terrain (fg " " paints
    STONE over STONE)."""
    w = _stone_world()
    w.map.tiles[0][1].horizontal = True  # column 1, y = 0
    w.map.tiles[0][79].horizontal = True  # past x_maze_max (78)
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"solidfill"))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    assert d.init_present is True
    # column 1 and column 79 are OUTSIDE the walk: fields untouched
    assert w.map.tile_at((1, 0)).horizontal is True
    assert w.map.tile_at((79, 0)).horizontal is True
    # the walk DID run (the field-clear pin above proves the bounds;
    # this proves the fill itself wrote): fg "." reaches every square
    w2 = _stone_world()
    d2 = D.Des(world=w2, map=w2.map, rng=RND.Rng(b"fill2"))
    D.level_init(d2, style="solidfill", fg=".", lit=0)
    assert w2.map.tile_at((2, 0)).typ == TerrainType.ROOM  # y = 0 is IN
    assert w2.map.tile_at((78, 20)).typ == TerrainType.ROOM  # the far corner


def test_lvlfill_solid_clears_the_fields():
    """C 380-386: every square set_levltyp_lit accepts has its door
    mask / horizontal / roomno / edge cleared."""
    w = _stone_world()
    w.map.tiles[5][10].horizontal = True
    w.map.tiles[5][10].edge = True
    w.map.tiles[5][10].roomno = 3
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"fill"))
    D.level_init(d, style="solidfill", fg=".", lit=0)
    tile = w.map.tile_at((10, 5))
    assert tile.typ == TerrainType.ROOM
    assert tile.horizontal is False
    assert tile.edge is False
    assert tile.roomno == NO_ROOM


def test_level_init_solidfill_random_lit_resolves_first():
    """C: splev_initlev 2991-2995 -- the BOOL_RANDOM default draws
    rn2(2) BEFORE the fill; every square gets that one bit.  The
    mutation (skipping the resolve) leaves the squares unlit."""

    class _OneRng:
        """rn2 answers 1 (lit); the fill never draws again."""

        def rn2(self, x):
            return 1

    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_OneRng())
    D.level_init(d, style="solidfill", fg=".")
    assert w.map.tile_at((10, 5)).lit is True
    assert w.map.tile_at((40, 10)).lit is True


def test_level_init_solidfill_stairs_are_refused():
    """C: set_levltyp_lit returns FALSE on a STAIRS square (380's
    ``continue``), so the fill neither writes it nor clears it."""
    from core.types import STAIR_UP

    w = _stone_world()
    tile = w.map.tiles[5][10]
    tile.typ = TerrainType.STAIRS
    tile.stair_dir = STAIR_UP
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"x"))
    D.level_init(d, style="solidfill", fg=".", lit=0)
    assert w.map.tile_at((10, 5)).typ == TerrainType.STAIRS


# ------------------------------------------------------------
# the registry + build_level
# ------------------------------------------------------------


def test_registry_carries_bigrm1():
    assert "bigrm-1" in LEVELS
    assert LEVELS["bigrm-1"] is bigrm1.build


def test_build_level_unknown_name_raises():
    w = _stone_world()
    with pytest.raises(KeyError, match="no level program"):
        build_level(w, w.map, RND.Rng(b"x"), name="nope")


# ------------------------------------------------------------
# bigrm-1 end to end (a real seeded Rng)
# ------------------------------------------------------------


def test_bigrm1_the_fragment_is_centred_at_3_3():
    """The 75x17 fragment centres itself: xstart = 3 (2 +
    ((78 - 2 - 75) // 2) = 2, odd-bumped), ystart = 3.  The border's
    top-left '-' (HWALL) lands at (3, 3); the mutation (a different
    origin) moves every square below."""
    w, _d = _run(b"bigrm-centre")
    # the border's top-left lands at (3, 3).  load_special's
    # wallification rewrites the plain '-' (HWALL) into the corner /
    # T shapes, so the pin is wall-ness, not a specific terrain.
    assert w.map.is_wall((3, 3))
    # the room floor one square in (the fragment's '.' field)
    assert w.map.tile_at((4, 4)).typ == TerrainType.ROOM
    # the border's bottom-right corner: (3 + 74, 3 + 16)
    assert w.map.is_wall((77, 19))
    # the shell around the fragment is untouched stone
    assert w.map.tile_at((2, 3)).typ == TerrainType.STONE
    assert w.map.tile_at((3, 2)).typ == TerrainType.STONE


def test_bigrm1_level_flags():
    w, d = _run(b"bigrm-flags")
    assert w.map.flags.is_maze_lev is True
    assert d.allow_flips == 0  # "noflip"


def test_bigrm1_stairs():
    w, _d = _run(b"bigrm-stairs")
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1 and len(downs) == 1
    for s in ups + downs:
        # good_stair_loc put it on ROOM/CORR/ICE; mkstairs made it STAIRS
        assert w.map.tile_at(s.pos).typ == TerrainType.STAIRS


def test_bigrm1_lit_region():
    """des.region(area(1,1,73,16), "lit") -- Lua's global selection is
    ABSOLUTE (whole map), so the rectangle is (1,1)-(73,16) absolute;
    the grow is W_ANY (no die)."""
    w, _d = _run(b"bigrm-lit")
    # inside the region (and on the fragment's room floor)
    assert w.map.tile_at((20, 10)).lit is True
    # outside the region AND its grow ring the shell stays dark
    assert w.map.tile_at((79, 20)).lit is False


def test_bigrm1_counts():
    """15 objects / 6 traps / 28 monsters, every monster typed."""
    w, _d = _run(b"bigrm-counts")
    # the hero's starting kit rides in its pack (carrier set); the
    # program's objects lie on the floor (carrier None)
    items = [it for it in w.items.values() if it.lev == w.lev and it.carrier is None]
    traps = [t for t in w.traps.values() if t.lev == w.lev]
    # the bare des.monster() calls go through C's mkclass, which may
    # spawn a GROUP (C: create_monster's mcount arm) -- the program's
    # contract is "at least 28, all typed", the exact count is seed-dependent
    mons = [m for m in w.actors.values() if m.id != "player"]
    assert len(items) == 15
    assert len(traps) == 6
    assert len(mons) >= 28
    for m in mons:
        assert m.mdata is not None  # every random monster got a row


def test_bigrm1_non_diggable():
    w, _d = _run(b"bigrm-nondig")
    assert w.map.tile_at((20, 10)).wall_info & W_NONDIGGABLE


def test_bigrm1_load_special_ran():
    """build_level ends with the post passes: the level's stairs made
    it into world.stairs through the program, and the map kept its
    flags (a pin that the chain did NOT stop at the program)."""
    w, d = _run(b"bigrm-chain")
    assert w.map.flags.is_maze_lev is True
    assert d.splev_map  # the stairs joined it


# ------------------------------------------------------------
# the percent(80) gate's two sides (constant stand-ins)
# ------------------------------------------------------------


class _SeqRng:
    """A recording stand-in: the first draws answer the given presets
    (percent, tidx, choice), then every draw is a fixed value.  The
    full duck-type (rn1 / rnd / d) is the Wave-154 lesson: the
    object / monster makers reach for them."""

    def __init__(self, presets, base):
        self._presets = list(presets)
        self._base = base
        self.calls: list = []

    def _draw(self, name, a, b):
        self.calls.append((name, a, b))
        if self._presets:
            return self._presets.pop(0)
        return self._base

    def rn2(self, x):
        return self._draw("rn2", x, 0)

    def rn1(self, x, y):
        return self._draw("rn1", x, y)

    def rnd(self, x):
        return self._draw("rnd", x, 0)

    def d(self, n, x):
        return self._draw("d", n, x)

    def randint(self, a, b):
        return self._draw("randint", a, b)


def _decorate_only(rng):
    """Run ONLY the percent(80) block: the full program's tail (15
    objects / 6 traps / 28 monsters) drives the makers' own random
    walks, and a constant rng can stall them (C's mkclass group loop);
    the gate's contract is the decoration, so that is what is pinned."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=rng)
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm1._MAP)
    if bigrm1._percent(d, 80):
        bigrm1._decorate(d)
    return w, d


def test_bigrm1_percent_gate_zero_side():
    """percent passes (0 < 80), tidx = 1 (the FIRST terrain),
    choice = 0 -- the horizontal line, ABSOLUTE (Lua's global
    selection spans the whole map), painted in "-" (HWALL)."""
    w, _d = _decorate_only(_SeqRng([0, 1, 0], base=0))
    assert w.map.tile_at((10, 8)).typ == TerrainType.HWALL
    assert w.map.tile_at((65, 8)).typ == TerrainType.HWALL
    # a non-line square is still the floor
    assert w.map.tile_at((30, 6)).typ == TerrainType.ROOM


def test_bigrm1_percent_gate_high_side():
    """percent FAILS on the BOUNDARY roll (80 !< 80) -- no decoration.
    The mutation (the gate's ``<`` becoming ``<=``) paints the line on
    exactly this preset, so the pin IS the boundary (a 99-roll pin
    SURVIVED the mutation -- only roll == threshold distinguishes the
    two operators)."""
    w, _d = _decorate_only(_SeqRng([80], base=80))
    assert w.map.tile_at((10, 8)).typ == TerrainType.ROOM
    assert w.map.tile_at((65, 8)).typ == TerrainType.ROOM


def test_bigrm1_terrain_index_mapping():
    """C's Lua table is 1-BASED: tidx = 1 reads terrains[1] = "-"
    (HWALL).  The mutation (a 0-based read) would paint terrains[2] =
    "L" (LAVAPOOL) instead."""
    w, _d = _decorate_only(_SeqRng([0, 1, 0], base=0))
    assert w.map.tile_at((10, 8)).typ == TerrainType.HWALL
    # the LAVAPOOL terrain is NOT on the line (the 0-based mutation's
    # answer)
    assert w.map.tile_at((30, 8)).typ != TerrainType.LAVAPOOL
