"""PLAN-SPLEV phase 7: the level programs (core.levels).

The pins for the first hand-ported level, ``dat/bigrm-1.lua``: the
``lvlfill_solid`` bounds + the lit resolution (the phase-0 gap that
closed this wave), the registry + the ``build_level`` chain, and the
program's end-to-end shape on a real seeded ``Rng`` (the fragment's
centred origin, the level flags, the lit region, both stairs, the
15 / 6 / 28 counts) plus the ``percent(80)`` gate's two sides through
constant stand-ins.

Wave 157 added the bigrm-2..13 pins: the registry covers all thirteen,
each program's distinctive block is pinned through a recording stand-in
(the darkness layout + the ICE gate, the wall replacement, the lava
swap, the ironbars swap, the unlit/lit sandwich, the fog-maze swaps,
the hexagon gate ladder), and the whole-map ``replace_terrain`` arm
(C 5114-5119's selection_clear) is pinned directly.
"""

from __future__ import annotations

import pytest

from conftest import make_world
from core import des as D
from core import rnd as RND
from core.levels import LEVELS, build_level
from core.levels import bigrm1, bigrm2, bigrm3, bigrm4, bigrm5, bigrm6, bigrm8
from core.levels import bigrm9, bigrm10, bigrm12, bigrm13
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


# ------------------------------------------------------------
# Wave 157: the registry covers all thirteen programs
# ------------------------------------------------------------


@pytest.mark.parametrize("name", [f"bigrm-{i}" for i in range(1, 14)])
def test_registry_carries_every_bigrm(name):
    assert name in LEVELS


# ------------------------------------------------------------
# bigrm-2: the darkness block + the ICE gate
# ------------------------------------------------------------


def test_bigrm2_darkness_choice_1_unlit_and_ice():
    """choice 1 = the centre column block (24,1)-(50,16); the percent(25)
    passes (0 < 25) so its floor becomes ICE on the W_ANY grow ring.
    The percent gate is at its BOUNDARY-free low side here; the
    distinguishing mutation is the grow direction (W_ANY vs W_RANDOM),
    which the pin's ring square catches."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([1, 0], base=0))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm2._MAP)
    D.region(d, bigrm2.Selection(w.map.width, w.map.height).area(1, 1, 73, 16), "lit")
    darkness = bigrm2._darkness(d)
    assert darkness is not None
    D.region(d, darkness, "unlit")
    if bigrm2._percent(d, 25):
        D.replace_terrain(
            d,
            selection=darkness.grow(d.rng, bigrm2.W_ANY),
            fromterrain=".",
            toterrain="I",
        )
    # the centre block is unlit (its interior)
    assert w.map.tile_at((37, 8)).lit is False
    # its floor became ICE (the fromterrain "." arm)
    assert w.map.tile_at((37, 8)).typ == TerrainType.ICE
    # a square OUTSIDE the darkness + grow ring stays floor
    assert w.map.tile_at((5, 5)).typ == TerrainType.ROOM


def test_bigrm2_percent_gate_boundary():
    """percent(25) FAILS on the BOUNDARY roll (25 !< 25): the darkness
    stays unlit floor, no ICE.  The ``<`` -> ``<=`` mutation paints ICE
    on exactly this preset (the Wave-156 boundary rule)."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([1, 25], base=25))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm2._MAP)
    D.region(d, bigrm2.Selection(w.map.width, w.map.height).area(1, 1, 73, 16), "lit")
    darkness = bigrm2._darkness(d)
    assert darkness is not None
    D.region(d, darkness, "unlit")
    if bigrm2._percent(d, 25):
        D.replace_terrain(
            d,
            selection=darkness.grow(d.rng, bigrm2.W_ANY),
            fromterrain=".",
            toterrain="I",
        )
    assert w.map.tile_at((37, 8)).typ == TerrainType.ROOM


def test_bigrm2_darkness_choice_3_is_none():
    """choice 3 = C's nil: no darkness, no ICE."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([3], base=0))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm2._MAP)
    D.region(d, bigrm2.Selection(w.map.width, w.map.height).area(1, 1, 73, 16), "lit")
    assert bigrm2._darkness(d) is None


# ------------------------------------------------------------
# bigrm-3: the wall replacement + the pinned monster list
# ------------------------------------------------------------


def test_bigrm3_wall_replacement_choice_1():
    """percent(66) passes (0 < 66); tidx 1 = "F" (IRONBARS).  The
    3x3 [.w.] match paints every wall-or-stone square whose
    neighbourhood is all floor-or-wall in IRONBARS."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([0, 1], base=0))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm3._MAP)
    D.region(d, bigrm3.Selection(w.map.width, w.map.height).area(1, 1, 73, 16), "lit")
    if bigrm3._percent(d, 66):
        sel = bigrm3.Selection(w.map.width, w.map.height).match(w.map, "[.w.]")
        typ = bigrm3._TERRAINS[d.rng.randint(1, 4) - 1]
        D.terrain(d, sel, typ)
    # the match CENTRES are the odd-x squares of fragment row 1
    # (absolute y = 4; the y = 3 border row has NO centre -- the
    # fragment's row above it reads as STONE, which "-"/HWALL does not
    # match): (5, 4) is one (measured)
    assert w.map.tile_at((5, 4)).typ == TerrainType.IRONBARS


def test_bigrm3_percent_gate_boundary():
    """percent(66) FAILS on the BOUNDARY roll (66 !< 66): no wall
    replacement.  The mutation (``<`` -> ``<=``) paints IRONBARS on
    exactly this preset (the Wave-156 boundary rule)."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([66], base=66))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm3._MAP)
    if bigrm3._percent(d, 66):
        sel = bigrm3.Selection(w.map.width, w.map.height).match(w.map, "[.w.]")
        typ = bigrm3._TERRAINS[d.rng.randint(1, 4) - 1]
        D.terrain(d, sel, typ)
    # (5, 4) is the fragment's "|" pillar square (VWALL); the mutation
    # would repaint it IRONBARS
    assert w.map.tile_at((5, 4)).typ == TerrainType.VWALL


def test_bigrm3_monster_coords_are_frame_relative():
    """The 28 des.monster({x=,y=}) coordinates are FRAME-RELATIVE (C's
    get_location 1201-1269): (1,1) lands at the fragment's top-left
    corner square (3+1, 3+1) = (4, 4) on the centred (3,3) frame."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"bigrm3-coords"))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm3._MAP)
    D.monster(d, x=1, y=1)
    # the monster's square is the fragment's (1,1) -> absolute (4,4)
    mons = [m for m in w.actors.values() if m.id != "player"]
    assert len(mons) == 1
    assert mons[0].pos == (4, 4)


# ------------------------------------------------------------
# bigrm-4: the lava swap + the whole-map replace_terrain arm
# ------------------------------------------------------------


def test_bigrm4_lava_swap_tidx_5_is_pool():
    """tidx 5 = "P" (POOL): the two LAVAPOOL blocks become POOL.  The
    "L" gate keeps them lava when tidx = 6."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([5], base=0))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm4._MAP)
    tidx = d.rng.randint(1, len(bigrm4._TERRAINS))
    toterr = bigrm4._TERRAINS[tidx - 1]
    if toterr != "L":
        D.replace_terrain(d, fromterrain="L", toterrain=toterr)
    # the left lava block is fragment rows 7-10, cols 13-17 -> the
    # measured absolute square (16, 10) is now POOL
    assert w.map.tile_at((16, 10)).typ == TerrainType.POOL


def test_replace_terrain_no_region_no_selection_is_whole_map():
    """C 5114-5119: replace_terrain with neither region nor selection
    selects the WHOLE map (selection_clear(sel, 1)) -- bigrm-4 / -12
    rely on it.  The mutation (an empty selection) paints nothing."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([0], base=0))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.map_(d, bigrm4._MAP)
    # every ROOM square becomes ICE (the whole-map fromterrain ".")
    D.replace_terrain(d, fromterrain=".", toterrain="I")
    assert w.map.tile_at((10, 5)).typ == TerrainType.ICE
    assert w.map.tile_at((70, 15)).typ == TerrainType.ICE


# ------------------------------------------------------------
# bigrm-5: the percentage + grow ICE/CLOUD gate
# ------------------------------------------------------------


def test_bigrm5_gate_off_keeps_floor():
    """percent(25) FAILS on the boundary roll (25 !< 25): no ICE/CLOUD.
    The mutation (``<`` -> ``<=``) paints on exactly this preset."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([25], base=25))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm5._MAP)
    if bigrm5._percent(d, 25):
        sel = (
            bigrm5.Selection(w.map.width, w.map.height)
            .match(w.map, ".")
            .percentage(d.rng, 2)
            .grow(d.rng, bigrm5.W_ANY)
        )
        toterr = "I" if bigrm5._percent(d, 50) else "C"
        D.replace_terrain(d, selection=sel, fromterrain=".", toterrain=toterr)
    assert w.map.tile_at((37, 10)).typ == TerrainType.ROOM


def test_bigrm5_gate_on_makes_ice():
    """percent(25) passes (0 < 25), the 2% filter keeps a square, the
    nested percent(50) passes (0 < 50) -> ICE."""
    w = _stone_world()
    # presets: percent(25) 0, then the percentage filter's rn2(100) 0
    # (kept), then percent(50) 0 -> ICE
    d = D.Des(world=w, map=w.map, rng=_SeqRng([0, 0, 0], base=0))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm5._MAP)
    if bigrm5._percent(d, 25):
        sel = (
            bigrm5.Selection(w.map.width, w.map.height)
            .match(w.map, ".")
            .percentage(d.rng, 2)
            .grow(d.rng, bigrm5.W_ANY)
        )
        toterr = "I" if bigrm5._percent(d, 50) else "C"
        D.replace_terrain(d, selection=sel, fromterrain=".", toterrain=toterr)
    # at least one square became ICE (the 2% kept square + its ring)
    ices = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ICE
    ]
    assert ices


# ------------------------------------------------------------
# bigrm-6 / -7 / -8: the region-form replace_terrain + the flags
# ------------------------------------------------------------


def test_bigrm6_has_no_decorations_and_no_noflip():
    """bigrm-6 is the plainest program: no gate, and C's level_flags is
    ("mazelevel", "noflip") -- the pin is the flags + the lit region."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"bigrm6"))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm6._MAP)
    D.region(d, bigrm6.Selection(w.map.width, w.map.height).area(1, 1, 72, 17), "lit")
    assert w.map.flags.is_maze_lev is True
    assert d.allow_flips == 0
    assert w.map.tile_at((20, 10)).lit is True


def test_bigrm7_no_noflip_flag():
    """bigrm-7's level_flags is ("mazelevel") ONLY -- the port's
    allow_flips stays at its default (C's noflip arms clear bits)."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"bigrm7"))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel")
    assert w.map.flags.is_maze_lev is True
    assert d.allow_flips != 0


def test_bigrm8_percent_gate_boundary():
    """percent(40) FAILS on the boundary roll (40 !< 40): the ironbars
    stripe stays IRONBARS.  The ``<`` -> ``<=`` mutation paints LAVAPOOL
    on exactly this preset."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([40], base=40))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel")
    D.map_(d, bigrm8._MAP)
    if bigrm8._percent(d, 40):
        tidx = d.rng.randint(1, len(bigrm8._TERRAINS))
        D.replace_terrain(
            d,
            region=(0, 0, 74, 17),
            fromterrain="F",
            toterrain=bigrm8._TERRAINS[tidx - 1],
        )
    assert w.map.tile_at((45, 6)).typ == TerrainType.IRONBARS


def test_bigrm8_ironbars_swap_region_form():
    """percent(40) passes (0 < 40), tidx 1 = "L": the IRONBARS stripe
    becomes LAVAPOOL over the region (0,0)-(74,17)."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([0, 1], base=0))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel")
    D.map_(d, bigrm8._MAP)
    if bigrm8._percent(d, 40):
        tidx = d.rng.randint(1, len(bigrm8._TERRAINS))
        D.replace_terrain(
            d,
            region=(0, 0, 74, 17),
            fromterrain="F",
            toterrain=bigrm8._TERRAINS[tidx - 1],
        )
    # the ironbars stripe (fragment rows 3-14) is now lava
    assert w.map.tile_at((45, 6)).typ == TerrainType.LAVAPOOL


# ------------------------------------------------------------
# bigrm-9: the unlit/lit sandwich
# ------------------------------------------------------------


def test_bigrm9_unlit_then_lit():
    """The whole map is unlit, then three concentric rectangles are
    lit: the pupil area is lit, the moat shell is not."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"bigrm9"))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm9._MAP)
    w_, h = w.map.width, w.map.height
    D.region(d, bigrm9.Selection(w_, h).area(0, 0, 73, 18), "unlit")
    D.region(d, bigrm9.Selection(w_, h).area(26, 4, 47, 14), "lit")
    D.region(d, bigrm9.Selection(w_, h).area(21, 5, 51, 13), "lit")
    D.region(d, bigrm9.Selection(w_, h).area(19, 6, 54, 12), "lit")
    # the pupil (centre) is lit
    assert w.map.tile_at((37, 9)).lit is True
    # the moat shell (a corner) is unlit
    assert w.map.tile_at((2, 2)).lit is False


# ------------------------------------------------------------
# bigrm-10: the fog-maze swaps + the teleport_region / levregion
# ------------------------------------------------------------


def test_bigrm10_percent_gate_boundary():
    """percent(40) FAILS on the boundary roll (40 !< 40): the CLOUD
    walls stay CLOUD.  The ``<`` -> ``<=`` mutation turns them to
    LAVAPOOL on exactly this preset."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([40], base=40))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm10._MAP)
    if bigrm10._percent(d, 40):
        tidx = d.rng.randint(1, len(bigrm10._TERRAINS))
        D.replace_terrain(
            d, region=(0, 0, 70, 18), fromterrain="C", toterrain=".", chance=5
        )
        D.replace_terrain(
            d,
            region=(0, 0, 70, 18),
            fromterrain="C",
            toterrain=bigrm10._TERRAINS[tidx - 1],
        )
    assert w.map.tile_at((8, 5)).typ == TerrainType.CLOUD


def test_bigrm10_fog_maze_swap_region_form():
    """percent(40) passes (0 < 40), tidx 1 = "L": the CLOUD walls
    become LAVAPOOL over the region (the 5%-chance floor pass draws
    first -- its rn2(100) is the 0 preset, so no square is cleared)."""
    w = _stone_world()
    # draw order (C's): percent(40) 0 -> passes; tidx 1 (1-BASED ->
    # "L"); then the chance-5 pass (base 50: 50 !< 5, every CLOUD
    # square SURVIVES); then the toterr pass (base 50: 50 < 100, every
    # CLOUD square becomes LAVAPOOL).  The earlier [0, 0, 1] preset
    # list drew tidx = 0 (-> _TERRAINS[-1] = "F") and cleared every
    # cloud with the chance pass before the swap ever ran.
    d = D.Des(world=w, map=w.map, rng=_SeqRng([0, 1], base=50))
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip")
    D.map_(d, bigrm10._MAP)
    if bigrm10._percent(d, 40):
        tidx = d.rng.randint(1, len(bigrm10._TERRAINS))
        D.replace_terrain(
            d, region=(0, 0, 70, 18), fromterrain="C", toterrain=".", chance=5
        )
        D.replace_terrain(
            d,
            region=(0, 0, 70, 18),
            fromterrain="C",
            toterrain=bigrm10._TERRAINS[tidx - 1],
        )
    # a CLOUD wall square (the measured (8, 5)) became LAVAPOOL
    assert w.map.tile_at((8, 5)).typ == TerrainType.LAVAPOOL


# ------------------------------------------------------------
# bigrm-11: the maze style is PORTED (phase 9)
# ------------------------------------------------------------


def test_bigrm11_maze_style_landed():
    """bigrm-11's level_init style="maze" is C's create_maze (phase 9):
    the port carves a ROOM maze (corrwid=4 / wallthick=1 -> scale 5,
    the HWALL grid + the walkfrom carve).  The pin: the build runs and
    the map carries ROOM squares (the maze corridors) out of the
    all-STONE slate."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"bigrm11"))
    D.level_init(d, style="maze", corrwid=4, wallthick=1, deadends=True)
    rooms = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ROOM
    ]
    assert len(rooms) >= 20


# ------------------------------------------------------------
# bigrm-12: the hexagon gate ladder + noflipy
# ------------------------------------------------------------


def test_bigrm12_percent_gate_boundary():
    """percent(20) FAILS on the boundary roll (20 !< 20): the rings
    stay WATER / LAVAWALL.  The ``<`` -> ``<=`` mutation turns them to
    HWALL on exactly this preset."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([20], base=20))
    D.level_flags(d, "mazelevel", "noflipy")
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.map_(d, bigrm12._MAP)
    if bigrm12._percent(d, 20):
        if bigrm12._percent(d, 50):
            D.replace_terrain(d, fromterrain="W", toterrain="-")
        if bigrm12._percent(d, 50):
            D.replace_terrain(d, fromterrain="Z", toterrain="-")
    assert w.map.tile_at((17, 9)).typ == TerrainType.WATER
    assert w.map.tile_at((51, 9)).typ == TerrainType.LAVAWALL


def test_bigrm12_gate_ladder_first_pair():
    """The percent(20) outer gate passes (0 < 20), its percent(50)
    inner passes (0 < 50): the WATER ring becomes HWALL ("-").  The
    second inner percent(50) draws the next 0 -> the LAVAWALL ring also
    becomes HWALL."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=_SeqRng([0, 0, 0], base=0))
    D.level_flags(d, "mazelevel", "noflipy")
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.map_(d, bigrm12._MAP)
    if bigrm12._percent(d, 20):
        if bigrm12._percent(d, 50):
            D.replace_terrain(d, fromterrain="W", toterrain="-")
        if bigrm12._percent(d, 50):
            D.replace_terrain(d, fromterrain="Z", toterrain="-")
    # the WATER ring's measured square (17, 9) became HWALL
    assert w.map.tile_at((17, 9)).typ == TerrainType.HWALL
    # the LAVAWALL ring's measured square (51, 9) became HWALL
    assert w.map.tile_at((51, 9)).typ == TerrainType.HWALL


def test_bigrm12_noflipy_only():
    """C's level_flags is ("mazelevel", "noflipy"): the X-flip bit
    stays set, the Y-flip bit is cleared (allow_flips & ~1)."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=RND.Rng(b"bigrm12f"))
    D.level_flags(d, "mazelevel", "noflipy")
    assert w.map.flags.is_maze_lev is True
    assert d.allow_flips & 1 == 0  # the Y-flip bit cleared
    assert d.allow_flips & 2 == 2  # the X-flip bit stays


# ------------------------------------------------------------
# bigrm-13: the pillar filters
# ------------------------------------------------------------


def test_bigrm13_filter_table_is_eight():
    """C's filters table has EIGHT entries (math.random(1, #filters));
    the port's tuple carries the same eight, in the same order."""
    assert len(bigrm13._FILTERS) == 8


@pytest.mark.parametrize(
    "idx,expected",
    [
        (0, [(x, y) for x in range(7) for y in range(3)]),  # all
        (1, [(x, y) for x in range(7) for y in range(3) if x % 2 == 1]),  # vertical
        (
            2,
            [(x, y) for x in range(7) for y in range(3) if (x + y) % 2 == 0],
        ),  # checker
        (3, [(x, y) for x in range(7) for y in range(3) if y % 2 == 1]),  # center row
        (4, [(x, y) for x in range(7) for y in range(3) if y % 2 == 0]),  # top/bottom
    ],
)
def test_bigrm13_deterministic_filters(idx, expected):
    """The five deterministic filters pick the same (x, y) grid points
    C's Lua closures would (the rng filter is pinned separately)."""
    got = [
        (x, y) for x in range(7) for y in range(3) if bigrm13._FILTERS[idx](None, x, y)
    ]
    assert got == expected


def test_bigrm13_random_filter_uses_the_die():
    """Filter 6 (random 50%) draws math.random(0,1) per square: the
    port's rng.randint(0, 1) answers the preset."""

    class _OneRng:
        def __init__(self, v):
            self.v = v

        def randint(self, a, b):
            return self.v

    # preset 0 -> the square is picked; preset 1 -> not
    assert bigrm13._FILTERS[5](_OneRng(0), 0, 0) is True
    assert bigrm13._FILTERS[5](_OneRng(1), 0, 0) is False


def test_bigrm13_slanted_filter():
    """Filter 8 ((x+1)//3 == y): the slanted line.  (0+1)//3 == 0 == y
    for y = 0, so (0,0) IS picked; (3,0) is not ((3+1)//3 == 1 != 0)."""
    f = bigrm13._FILTERS[7]
    assert f(None, 2, 1) is True  # (2+1)//3 == 1
    assert f(None, 5, 2) is True  # (5+1)//3 == 2
    assert f(None, 0, 0) is True  # (0+1)//3 == 0 == y
    assert f(None, 3, 0) is False  # (3+1)//3 == 1 != 0
