"""PLAN-SPLEV phase 9 -- the per-dungeon FILLERS (core/levels/minefill.py
+ core/levels/hellfill.py + core/nhlib.py).

The Gnomish Mines' fill (``dat/minefill.lua``) and Gehennom's fill
(``dat/hellfill.lua``) are the two level programs the dungeon table
points at through ``lvlfill`` (dat/dungeon.lua 94 / 176 ->
core.dungeon_data's "hellfill" / "minefill").

The pins:

  - the registry: ``minefill`` and ``hellfill`` are level programs;
  - the eleven hellfill map fragments, BYTE-EXACT against the dat copy
    under ``tests/_dat_tmp/`` (skipped when the copy is absent -- the
    Wave-157 rule);
  - the minefill build: the TWO level_inits (the solidfill + the mines
    fill), the flags (the mines fill's walled+joined arm clears
    is_maze_lev -- C's mkmap.c 481-484), the two stairs and the SEEDED
    monster / object / trap counts;
  - the seven ``hells`` variants: each runs and leaves its own terrain
    signature (lava / maze / cold / ...);
  - the hellfill build: the variant pick (one rn2(7)), the up stair +
    the down stair -- or the VIBRATING SQUARE on the invocation level
    (core.dungeon.invocation_lev), the seeded stock;
  - core.nhlib: percent's boundary, whole_map (C's no-arg
    ``selection.negate()``), hell_tweaks' gates and its selection
    helpers (the ``selection.set(selection.new())`` random point).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

import pytest

from conftest import make_world
from core import nhlib
from core import rnd as RND
from core.des import Des
from core.dungeon import init_dungeons, invocation_lev
from core.levels import LEVELS, hellfill, minefill
from core.selection import W_WEST
from core.types import DLevel, Map, TerrainType, Tile, TrapType

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# The 11 hellfill map fragments, in the dat file's [[...]] order.
_HELLFILL_MAPS = (
    "_MAP1",
    "_MAP2",
    "_MAP3",
    "_MAP4",
    "_MAP5",
    "_MAP6",
    "_MAP7",
    "_MAP8",
    "_MAP9A",
    "_MAP9B",
    "_MAP10",
)


def _stone_world(width: int = 80, height: int = 21):
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _topo_world(seed: bytes = b"topo-probe"):
    """A world with the dungeon topology built (depth() / In_hell read
    it: hell_tweaks reads u.depth, and the filler's invocation arm
    reads Invocation_lev)."""
    w = _stone_world()
    init_dungeons(w, RND.Rng(seed))
    return w


def _dnum(w, name: str) -> int:
    for i, d in enumerate(w.dungeons):
        if d.name == name:
            return i
    raise AssertionError(f"no dungeon {name!r}")


def _hell_world(seed: bytes = b"topo-probe", dlevel: int = 3):
    """A topology world whose hero stands on a Gehennom level."""
    w = _topo_world(seed)
    w.uz = DLevel(dnum=_dnum(w, "Gehennom"), dlevel=dlevel)
    return w


def _build(mod, seed: bytes, world=None):
    w = world if world is not None else _hell_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(seed))
    mod.build(des)
    return w, des


def _count_typ(w, typ) -> int:
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == typ
    )


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _items(w):
    return [it for it in w.items.values() if it.carrier is None and it.pos is not None]


def _traps(w):
    return list(w.traps.values())


# ------------------------------------------------------------
# the registry
# ------------------------------------------------------------


@pytest.mark.parametrize("stem", ["minefill", "hellfill"])
def test_registry_carries(stem):
    assert stem in LEVELS


# ------------------------------------------------------------
# the hellfill fragments, byte-exact
# ------------------------------------------------------------


@pytest.mark.skipif(
    not (TMP / "hellfill.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of dat/hellfill.lua "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule)."
    ),
)
def test_hellfill_fragments_byte_exact():
    """Every one of the eleven [[...]] map blocks against the dat copy:
    a dropped row / a wrong width is the bug class this pin exists for
    (trailing spaces are the fragment's own padding -- the comparison
    rstrips)."""
    text = (TMP / "hellfill.lua").read_text(encoding="utf-8")
    blocks = re.findall(r"\[\[(.*?)\]\]", text, re.S)
    assert len(blocks) == 13  # the 11 maps + the two [[w]] fragments
    facts: List[str] = []
    for i, name in enumerate(_HELLFILL_MAPS):
        body = blocks[i]
        if not body.startswith("\n"):
            facts.append(f"{name}: no leading newline")
            continue
        rows = body[1:].split("\n")
        if rows and rows[-1] == "":
            rows = rows[:-1]
        got = getattr(hellfill, name).split("\n")[:-1]
        if len(got) != len(rows):
            facts.append(f"{name}: rows lua={len(rows)} port={len(got)}")
        for j, (lr, pr) in enumerate(zip(rows, got)):
            if lr.rstrip() != pr.rstrip():
                facts.append(f"{name} row {j}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts)


def test_hellfill_fragment_sizes():
    """The MEASURED fragment sizes (wid x hei) -- the map_ centring
    reads them, so a silent width change moves the prefab."""
    sizes = {
        "_MAP1": (6, 16),
        "_MAP2": (17, 17),
        "_MAP3": (13, 11),
        "_MAP4": (62, 5),
        "_MAP5": (7, 7),
        "_MAP6": (7, 7),
        "_MAP7": (10, 10),
        "_MAP8": (9, 9),
        "_MAP9A": (5, 5),
        "_MAP9B": (5, 5),
        "_MAP10": (3, 17),
    }
    for name, (wid, hei) in sizes.items():
        rows = getattr(hellfill, name).split("\n")[:-1]
        assert (len(rows[0]), len(rows)) == (wid, hei), name
        assert all(len(r) == wid for r in rows), name


# ------------------------------------------------------------
# minefill (dat/minefill.lua)
# ------------------------------------------------------------


def test_minefill_shape():
    """The two level_inits + the flags + the two stairs.  The MINES
    fill's ``walled and joined`` arm clears is_maze_lev and sets
    is_cavernous_lev (C: mkmap.c 481-484) -- so the "mazelevel" flag
    the program set is GONE after the fill (C-faithful)."""
    w, des = _build(minefill, b"minefill", world=_stone_world())
    assert w.map.flags.is_maze_lev is False
    assert w.map.flags.is_cavernous_lev is True
    assert des.allow_flips == 0  # noflip
    # the mines fill carved a cavern out of the all-STONE slate
    assert _count_typ(w, TerrainType.ROOM) > 100
    assert _count_typ(w, TerrainType.STONE) > 0
    # the two stairways (C's des.stair("up") / des.stair("down"))
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1 and len(downs) == 1
    assert _count_typ(w, TerrainType.STAIRS) == 2


def test_minefill_seeded_counts():
    """The seeded stock (seed b"minefill"): 14 monsters (the gnome
    crowd 6..8, the gnome lord, two dwarves, two 'G' rows + the
    percent(50) row), 8 FLOOR items (the gem / tool / random /
    boulder rows -- the rest of the world's 26 items are the
    monsters' own gear; MEASURED 26 on this seed -- Wave 261's
    genesis roll re-shuffled the seeded gear) and the six random
    traps."""
    w, _des = _build(minefill, b"minefill", world=_stone_world())
    assert len(_mons(w)) == 14
    assert len(_items(w)) == 8
    assert len(w.items) == 26
    assert len(_traps(w)) == 6
    # the six traps are the bare des.trap() rows -> typed by rndtrap
    # (never a hole / vibrating square / portal: C's rndtrap 1163-1166)
    for tr in _traps(w):
        assert tr.trap_type not in (
            TrapType.HOLE,
            TrapType.VIBRATING_SQUARE,
            TrapType.MAGIC_PORTAL,
        )


def test_minefill_monster_rows():
    """The rows the dat spells out: the two dwarves, the gnome lord
    (the port's "gnome leader" PM row) and the 6..8 gnome loop (the
    1-char ids are the CLASS-GLYPH form: 'G' the GNOME class, 'h' the
    humanoid class)."""
    w, _des = _build(minefill, b"minefill", world=_stone_world())
    names = [m.name for m in _mons(w)]
    assert names.count("dwarf") == 2
    assert names.count("gnome leader") == 1
    assert sum(1 for n in names if n.startswith("gnome")) >= 8


# ------------------------------------------------------------
# hellfill: the seven hells variants
# ------------------------------------------------------------


def test_hells_table_has_seven():
    assert len(hellfill._HELLS) == 7
    assert len(hellfill._HELL_PREFABS) == 10


@pytest.mark.parametrize(
    "idx,typ,n",
    [
        (0, TerrainType.LAVAPOOL, 100),  # 1: mines cavern flooded with lava
        (2, TerrainType.ROOM, 100),  # 3: a plain maze
        (5, TerrainType.ICE, 100),  # 6: the cold maze
        (6, TerrainType.LAVAPOOL, 100),  # 7: the open cavern (lava walls)
    ],
)
def test_hells_variants_run_and_leave_their_terrain(idx, typ, n):
    """Each variant runs on a fresh topology world and leaves its own
    terrain signature."""
    w = _hell_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"hellfill-%d" % (idx + 1)))
    hellfill._HELLS[idx](des)
    assert _count_typ(w, typ) >= n


def test_hell_variant4_wall_terrain_is_lava_or_iron():
    """Variant 4 (the maze whose walls become irons bars or lava): the
    shuffled wallterrain[1] pick lands on one of the two, and the
    whole '-w-' match is rewritten (C's replace_terrain mapfragment)."""
    w = _hell_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"hellfill-4"))
    hellfill._HELLS[3](des)
    lava = _count_typ(w, TerrainType.LAVAPOOL)
    bars = _count_typ(w, TerrainType.IRONBARS)
    # one of the two wall terrains was written over the maze walls
    assert lava + bars > 100


def test_hell_variant5_thick_walls():
    """Variant 5: wallthick = 1 + math.random(2) (2..3) -- a thick
    maze with the 50%-gated lava wall replacement."""
    w = _hell_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"hellfill-5"))
    hellfill._HELLS[4](des)
    assert _count_typ(w, TerrainType.ROOM) > 100


def test_hell_variant2_hell_tweaks():
    """Variant 2: the mazegrid + one mazewalk + ``hell_tweaks`` -- the
    tweaks only ever write lava (liquid) / floor (ground), so the map
    must carry LAVAPOOL squares (the pools gate) or the corridor grid
    stays (the protection)."""
    w = _hell_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"hellfill-2"))
    hellfill._HELLS[1](des)
    # the mazegrid + mazewalk shape is there (ROOM carved + maze walls)
    assert _count_typ(w, TerrainType.ROOM) > 100
    # hell_tweaks' lava pools / river landed (the seed run: 32 lava
    # squares -- the pools gate opened) and the 13x11 lava-hall prefab
    # fired (the DRAWBRIDGE_UP pair the 25% gate picked)
    assert _count_typ(w, TerrainType.LAVAPOOL) >= 20
    assert _count_typ(w, TerrainType.DRAWBRIDGE_UP) == 4


# ------------------------------------------------------------
# hellfill build: the variant pick + the stairs
# ------------------------------------------------------------


def test_hellfill_build_seeded():
    """The seeded build (seed b"hellfill"): the first draw
    (math.random(1, 7)) picks variant 3 (the plain maze, wallthick 1),
    then the up + down stairs and populatemaze's stock."""
    assert RND.Rng(b"hellfill").rn2(7) == 2  # -> _HELLS[2] = _hell3
    w, _des = _build(hellfill, b"hellfill")
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1 and len(downs) == 1
    assert _count_typ(w, TerrainType.HWALL) > 100  # the maze walls
    assert _count_typ(w, TerrainType.ROOM) > 100
    assert len(_traps(w)) >= 8  # populatemaze's rnd(6) + 7 traps
    assert len(_mons(w)) >= 8  # the minotaurs + the random hostiles
    assert len(_items(w)) >= 12


def test_hellfill_invocation_level_gets_the_vibrating_square():
    """``u.invocation_level`` (nhlua.c 2018-2019) -> Invocation_lev
    (dungeon.c 2027-2032): Gehennom + the dungeon's num_dunlevs - 1.
    The filler then lays a VIBRATING SQUARE trap instead of the down
    stair (dat/hellfill.lua's ``if u.invocation_level`` arm)."""
    w0 = _hell_world()
    dnum = w0.uz.dnum
    num = w0.dungeons[dnum].num_dunlevs
    w = _hell_world(dlevel=num - 1)
    assert invocation_lev(w) is True
    assert invocation_lev(_hell_world(dlevel=1)) is False
    des = Des(world=w, map=w.map, rng=RND.Rng(b"hellfill"))
    hellfill.build(des)
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1
    assert len(downs) == 0
    vs = [t for t in _traps(w) if t.trap_type == TrapType.VIBRATING_SQUARE]
    assert len(vs) == 1


# ------------------------------------------------------------
# core.nhlib
# ------------------------------------------------------------


def test_percent_boundary():
    """dat/nhlib.lua 43-45 -- percent(threshold) is one rn2(100) draw
    compared ``<``: a roll of 0 opens a threshold of 1, a roll of 1
    does not."""

    class _Fixed:
        def __init__(self, v):
            self.v = v

        def randint(self, a, b):
            assert (a, b) == (0, 99)
            return self.v

    assert nhlib.percent(_Fixed(0), 1) is True
    assert nhlib.percent(_Fixed(1), 1) is False
    assert nhlib.percent(_Fixed(99), 99) is False
    assert nhlib.percent(_Fixed(98), 99) is True


def test_whole_map_is_the_noarg_negate():
    """C: ``selection.negate()`` with no argument (nhlsel.c 265-268) is
    a NEW selection with EVERY point set -- the argc==0 arm, NOT the
    complement of anything."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"nhlib"))
    sel = nhlib.whole_map(des)
    assert sel.numpoints() == w.map.width * w.map.height


def test_set_new_grow_is_a_random_point():
    """C: ``selection.set(selection.new())`` is NOT an empty selection:
    the argc==1 arm of l_selection_setpoint (nhlsel.c 167-196) packs the
    (-1,-1) random coordinate -> a random square (two rn2 draws).  The
    ``grow(sel, "west")`` around it adds the western neighbour."""

    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"nhlib-grow"))
    sel = nhlib.set_new_grow(des, W_WEST)
    # the seed point + its western neighbour (unless it sits at x = 0)
    assert sel.numpoints() in (1, 2)
    # the draw is deterministic: the same seed answers the same square
    des2 = Des(world=w, map=w.map, rng=RND.Rng(b"nhlib-grow"))
    sel2 = nhlib.set_new_grow(des2, W_WEST)
    assert list(sel.iterate()) == list(sel2.iterate())


def test_hell_tweaks_reads_u_depth():
    """hell_tweaks' pools gate is percent(20 + u.depth) and the pool
    count is 5 + math.random(u.depth) -- depth(&u.uz) (nhlua.c
    2015-2017).  On a deep level the gate/loop widths move."""
    from core.dungeon import depth

    w = _hell_world()
    assert depth(w, w.uz) == w.dungeons[w.uz.dnum].depth_start + 3 - 1
    assert nhlib._u_depth(Des(world=w, map=w.map, rng=RND.Rng(b"x"))) == depth(w, w.uz)
