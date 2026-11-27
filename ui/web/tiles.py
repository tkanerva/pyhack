"""Glyph -> tile atlas index: the tiled window port's glyphmap.

The display layer never talks about characters or pictures -- it talks
about *glyphs* (core/glyph.py): an integer that identifies one drawable
thing.  Turning one into something visible is the window port's job,
and C's two ports do it in exactly the same two steps:

    print_glyph()   stores, per map cell, what `map_glyphinfo()` says
                    the glyph *is*: a character (tty) or a tile index
                    into the tileset (X11, win/X11/winmap.c 158-230)
    map_update()    draws it (tty: a font cell; X11: an XCopyArea out
                    of the tile pixmap, winmap.c 1552-1575)

`map_glyphinfo()` itself is a table read: `glyphmap[glyph]` holds the
symbol, the colour and the `tileidx` (src/display.c 2650-2652).  This
module is pyhack's `glyphmap[]`: `glyph_to_tile()` is the `tileidx`
half of `map_glyphinfo()`, and `ui/web/server.py` is the port that
hands the result to a canvas (the browser's `drawImage` is
`XCopyArea`).

The atlas is NetHack 5.0's own ``nhtiles.bmp``: ``TILES_PER_ROW``
tiles to the row (include/tile2x11.h), each ``TILE_SIZE`` square
(win/share/tile.h TILE_X / TILE_Y), packed by ``util/tile2bmp`` in the
order monsters, objects, other.  So a tile index is read back as

    src_x = (tile % TILES_PER_ROW) * TILE_SIZE
    src_y = (tile / TILES_PER_ROW) * TILE_SIZE

which is winmap.c 1570-1571 verbatim.

The three blocks, and how a pyhack glyph lands in one:

    monsters  MONSTER_TILES tiles: two per `mons[]` row, male then
              female, plus a spare pair for the rows whose art carries
              a retired name (`tile_data.MON_EXTRA_PAIRS`) and the
              trailing invisible-monster tile.  A monster is *not* a
              glyph in pyhack (core/display.py: "monsters float above
              the map"), so the renderer overlays one live through
              `mon_to_tile()` -- C's `mon_to_glyph()` plus the table.
    objects   OBJECT_TILES tiles: one *generic* tile per object class
              (`weapon / generic weapon`, ...), numbered by the class
              index.  That is exactly the granularity of pyhack's
              object glyphs (core/glyph.py: one glyph per class, not
              per object type), so a class's object glyph reads
              `CLASS_TILES[c]` -- the tile C shows for a class whose
              object type is not known.
    other     OTHER_TILES tiles: the terrain, indexed by the defsym.h
              cmap symbol, one tile per symbol -- except the altar,
              where the art spends five and `cmap_to_glyph(S_altar)`
              takes the neutral one (display.h 625).  Everything after
              it is therefore shifted by four.  The block also holds
              the "nothing here" markers: `UNEXPLORED_TILE` is what a
              square the hero has never seen draws (C:
              `map_all_unexplored()`, winmap.c 1176-1214), which is
              why unwalked rock looks like rock instead of a blank.

Deliberate simplifications, each because the C feature behind it is not
ported:

  - the monster tiles are per *species*, not per glyph block: pyhack has
    no pet / detected / ridden glyph variants (C: GLYPH_PET_*,
    GLYPH_DETECT_*, GLYPH_RIDDEN_*), so `mon_to_tile()` always returns
    the plain pair's entry.  C picks the female variant from
    `mtmp->female`; pyhack's `Monster.female` is the same bit.
  - a monster that cannot be identified as a `mons[]` row (the flat
    demo monsters of the old cave have no `mdata`) draws as the
    invisible-monster tile rather than crashing on a missing row.
  - the hero is drawn with its own `mdata` row (PM_HUMAN); C's
    `set_hero_glyph()` uses the *role's* row, so a Wizard hero is the
    wizard tile there.  The role table is not ported (pyhack has one
    hero shape), so this is the honest approximation.
  - objects are drawn per class, never per object type: the item's
    `oclass` is the finest identity the core's glyph space carries.
  - the terrain block's second half (zaps, beams, explosions, the
    per-branch wall variants, ...) is unreachable: nothing in pyhack
    draws with `tmp_at()` yet, so those tiles are only addressed by
    index, never chosen.
"""

from __future__ import annotations

import bisect
from typing import Tuple

from core.display import obj_to_glyph
from core.glyph import (
    GLYPH_CMAP_OFF,
    GLYPH_OBJ_OFF,
    MAXOCLASSES,
    MAXPCHARS,
    Cmap,
    glyph_is_cmap,
    glyph_is_object,
    glyph_is_unexplored,
)
from core.types import Item, Monster

from . import tile_data

# ============================================================
# The atlas geometry (include/tile2x11.h, win/share/tile.h)
# ============================================================

# how wide each row of the atlas is, in tiles (tile2x11.h)
TILES_PER_ROW = 40

# the size of one tile, in pixels (tile.h TILE_X / TILE_Y)
TILE_SIZE = 16

# the atlas index of the first tile past everything these three blocks
# hold: the atlas itself goes on with a grayscale copy of the monsters
# and the decals (util/tile2bmp's order), which nothing here draws.
TILE_COUNT = tile_data.TILE_COUNT

# ============================================================
# The three blocks
# ============================================================

# the object block starts after the monsters, the terrain after both
# (util/tile2bmp packs them in this order)
OBJECT_BASE = tile_data.MONSTER_TILES
OTHER_BASE = tile_data.MONSTER_TILES + tile_data.OBJECT_TILES

# the altar: C's glyph space has one S_altar symbol where the art has
# five tiles, and `cmap_to_glyph(S_altar)` is the neutral one.
ALTAR_CMAP = int(Cmap.S_altar)
ALTAR_TILES = 5


def _cmap_local(cmap: int) -> int:
    """The terrain-block index of a defsym.h cmap symbol (C: the art
    order walk of tilemap.c's `init_tilemap`)."""
    if cmap < ALTAR_CMAP:
        return cmap
    if cmap == ALTAR_CMAP:
        return tile_data.ALTAR_LOCAL
    return cmap + (ALTAR_TILES - 1)


# the atlas tile of every cmap symbol, in defsym.h order (indexed by
# Cmap value, so CMAP_TILES[Cmap.S_vwall] is the vertical wall)
CMAP_TILES: Tuple[int, ...] = tuple(
    OTHER_BASE + _cmap_local(cmap) for cmap in range(MAXPCHARS)
)

# the atlas tile of every object class (C: the art's generic-object
# block, numbered by class index -- see the module docstring)
CLASS_TILES: Tuple[int, ...] = tuple(
    OBJECT_BASE + oclass for oclass in range(MAXOCLASSES)
)

# the two "nothing here" markers
UNEXPLORED_TILE = OTHER_BASE + tile_data.UNEXPLORED_LOCAL
NOTHING_TILE = OTHER_BASE + tile_data.NOTHING_LOCAL


# ============================================================
# The lookups
# ============================================================


def glyph_to_tile(glyph: int) -> int:
    """The atlas index of a glyph (C: `glyphmap[glyph].tileidx`, which
    `map_glyphinfo()` copies into the cell's `glyph_info`).

    GLYPH_UNEXPLORED is the "never seen" marker, so it draws the
    unexplored tile; GLYPH_NOTHING draws the nothing tile.  Both are
    what makes a fresh screen read as a map rather than as garbage.
    """
    if glyph_is_cmap(glyph):
        return CMAP_TILES[glyph - GLYPH_CMAP_OFF]
    if glyph_is_object(glyph):
        return CLASS_TILES[glyph - GLYPH_OBJ_OFF]
    if glyph_is_unexplored(glyph):
        return UNEXPLORED_TILE
    return NOTHING_TILE


def monster_tiles(mnum: int) -> Tuple[int, int]:
    """The (male, female) atlas pair of a `mons[]` row.

    Two tiles per row, in C order, shifted by the spare pairs of the
    rows before it -- `tile_data.MON_EXTRA_PAIRS` is that shift (see
    the module docstring).  An index outside the table is not a
    monster pyhack can draw; the caller gets the invisible-monster
    tile, which is exactly what the art keeps it for.
    """
    if not 0 <= mnum < tile_data.NUMMONS:
        return tile_data.INVISIBLE_TILE, tile_data.INVISIBLE_TILE
    base = 2 * mnum + 2 * bisect.bisect_left(tile_data.MON_EXTRA_PAIRS, mnum)
    return base, base + 1


def mon_to_tile(mon: Monster) -> int:
    """The atlas index of a monster (C: `mon_to_glyph(mtmp)` plus the
    `glyphmap[]` read).

    The row comes from the species, as in C (`monsndx(mtmp->data)`),
    and the pair's entry from `Monster.female`; a monster with no
    `mdata` (the old cave's flat-stat monsters) has no row to draw and
    gets the invisible-monster tile.
    """
    if mon.mdata is None:
        return tile_data.INVISIBLE_TILE
    male, female = monster_tiles(int(mon.mdata.pmidx))
    return female if mon.female else male


def obj_to_tile(item: Item) -> int:
    """The atlas index of an object on the floor, as C's chain reads it:
    `obj_to_glyph(obj)` (core.display) and then the glyph's tile.

    Per class, not per object type: see the module docstring's
    simplification list.  A hand-built item without a class (C's
    RANDOM) draws the "strange object" tile, as the glyph space's
    class-0 glyph does.
    """
    return glyph_to_tile(obj_to_glyph(item))


def tile_rect(tile: int) -> Tuple[int, int]:
    """The (column, row) of a tile in the atlas, i.e. where
    `drawImage`'s source rectangle starts.  C: winmap.c 1570-1571."""
    return tile % TILES_PER_ROW, tile // TILES_PER_ROW
