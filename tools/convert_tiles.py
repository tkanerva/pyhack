#!/usr/bin/env python3
"""One-off converter: NetHack's tile art -> ``ui/web/tile_data.py``.

The web port (ui/web/) draws NetHack 5.0's *tiles*, so it needs what
C's tileset build computes: the atlas index of every drawable thing.
C derives that from the art files themselves -- ``util/tile2bmp`` packs
``win/share/monsters.txt``, ``objects.txt`` and ``other.txt`` into one
bitmap in that order, 40 tiles to the row (``include/tile2x11.h``'s
``TILES_PER_ROW``), and every later lookup is an offset into that
packing (``win/X11/winmap.c``'s ``map_update`` blits
``tile % TILES_PER_ROW`` / ``tile / TILES_PER_ROW``) -- so this tool
reads the same three files and reproduces the packing.

Most of the packing is *structure*, and ``ui/web/tiles.py`` states it
in code: two art tiles per ``mons[]`` row, one generic art tile per
object class, one art tile per cmap symbol plus the altar's extra four.
Only the facts that cannot be read off a header go into the generated
table, because only they need counting:

- ``MONSTER_TILES`` / ``OBJECT_TILES`` / ``OTHER_TILES`` -- the three
  block sizes, i.e. the offset of `other`'s first tile, which is where
  the terrain block every map square comes from begins;
- ``MON_EXTRA_PAIRS`` -- the ``mons[]`` rows whose art carries a
  *second* pair, under a name NetHack retired (``Cerberus`` after the
  hell hound, ``beholder`` after the shocking sphere, Shaman Karnov's
  two extra candidates, ...).  ``win/share/tilemap.c``'s
  ``conditionals[]`` table is what declares them; they are why the
  monster block is 789 tiles long and not 766.
- the four terrain tiles that are found by *name* rather than by
  index: the neutral altar (what ``cmap_to_glyph(S_altar)`` draws,
  display.h 625), and the ``unexplored`` / ``nothing`` markers the
  window port fills a fresh screen with (``map_all_unexplored()``).

The run is checked before anything is written, because a plausible
looking table is worse than a crash: the three art files must be
numbered contiguously from tile 0 (that is the packing's premise), the
monster block must come out exactly as long as the art and every
``mons[]`` row's own pair must sit where the offsets say with the row's
own name in the art, the generic object block must be where the class
offsets say, and a table of terrain anchors (``stone``, ``no door``,
the five altars, ``grave``, ``pit``, ``web``, ``unexplored``, ...) must
sit at the computed indices.

It is a development tool, not part of the game: nothing imports it, no
build step depends on it, and the generated file is checked in.  Run it
from the repository root:

    python tools/convert_tiles.py            # rewrite ui/web/tile_data.py
    python tools/convert_tiles.py --check    # compare, write nothing

The atlas itself (``dat/nhtiles.bmp``) is not generated here: it is the
NetHack build's own, and ui/web/server.py's docstring has the commands.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
NETHACK = REPO_ROOT.parent / "NetHack"
SHARE = NETHACK / "win" / "share"
TILEMAP_C = SHARE / "tilemap.c"
TARGET = REPO_ROOT / "ui" / "web" / "tile_data.py"

# the tile files tile2bmp packs, in its own order (win/share/tile2bmp.c
# `tilefilenames`): monsters, objects, other, then a grayscale copy of
# the monsters and the decals -- nothing pyhack draws lives past
# `other`, so the pack ends there.
ART_FILES = ("monsters.txt", "objects.txt", "other.txt")

# The `#ifndef`d sections this build defines (the notes of
# tools/convert_monsters.py: 5.0's global.h always defines
# MAIL_STRUCTURES), i.e. the conditionals those guards *exclude*.
# CHARON stays undefined, so Cerberus and Charon remain art tiles.
DEFINED_SECTIONS = ("MAIL_STRUCTURES",)

# the object-class count of the glyph space (core/glyph.py MAXOCLASSES):
# the art's generic-object block carries one tile per class.
MAXOCLASSES = 18

# the five altar tiles the art carries where the glyph space has one
# S_altar symbol (defsym.h: PCHAR(33, '_', S_altar, "altar", CLR_GRAY));
# `cmap_to_glyph(S_altar)` is altar_to_glyph(AM_NEUTRAL), i.e. the
# neutral one (display.h 625).
ALTAR_CMAP = 33
ALTAR_TILES = 5
ALTAR_NAME = "neutral altar"
ALTAR_NAMES = (
    "unaligned altar",
    "chaotic altar",
    "neutral altar",
    "lawful altar",
    "other altar",
)

# terrain anchors: the art name that must sit at the index tiles.py
# computes.  Deliberately spread over the three stretches of the terrain
# block (the plain prefix, the altar block, the shifted tail).
CMAP_ANCHORS: Dict[str, str] = {
    "S_stone": "stone",
    "S_vwall": "main walls vertical",
    "S_trwall": "main walls trwall",
    "S_ndoor": "no door",
    "S_hcdoor": "horizontal closed door",
    "S_room": "floor of a room",
    "S_corr": "corridor",
    "S_upstair": "staircase up",
    "S_grave": "grave",
    "S_throne": "throne",
    "S_fountain": "fountain",
    "S_pool": "pool",
    "S_lava": "molten lava",
    "S_air": "air",
    "S_water": "water",
    "S_arrow_trap": "arrow trap",
    "S_fire_trap": "fire trap",
    "S_pit": "pit",
    "S_spiked_pit": "spiked pit",
    "S_web": "web",
    "S_trapped_chest": "trapped chest",
}

# the tile lines of the art files (they are data, not comments -- see
# the header of any of them)
TILE_LINE = re.compile(r"^# tile (\d+) \((.+)\)$")
# one row of tilemap.c's conditionals[] table
COND_LINE = re.compile(r'^\{\s*(MON_GLYPH|OBJ_GLYPH),\s*(\w+),\s*"(.*)"\s*\}$')
GUARD_OPEN = re.compile(r"^#ifndef\s+(\w+)")


# ------------------------------------------------------------
# C sources -> the facts
# ------------------------------------------------------------


def tile_names(path: Path) -> List[str]:
    """The names of an art file's tiles, in file order.

    The ``# tile N (name)`` lines are the file's own index: tile2bmp
    writes the tiles in the order they appear and counts them the same
    way, so a gap or a repeat means the premise of the packing is gone.
    """
    names: List[str] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = TILE_LINE.match(line.strip())
        if match is None:
            continue
        index = int(match.group(1))
        if index != len(names):
            raise SystemExit(
                f"{path.name}: tile {index} out of order "
                f"(expected {len(names)}); the file is not contiguous"
            )
        names.append(match.group(2))
    if not names:
        raise SystemExit(f"{path.name}: no '# tile' lines found")
    return names


def conditionals(path: Path) -> List[Tuple[str, str, str]]:
    """The ``conditionals[]`` rows of tilemap.c as (set, pm, name).

    These are the art names that belong to an *existing* row rather
    than to a row of their own: the obsolete species names NetHack kept
    the artwork for.  The ``#ifndef`` guards follow the opposite sense
    of monst.c, so a guard naming a section this build defines excludes
    its row (``MAIL_STRUCTURES`` is defined, so ``stamped / mail`` is
    not a tile of the pack).
    """
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        block = text.split("conditionals[] = {", 1)[1].split("};", 1)[0]
    except IndexError:
        raise SystemExit(f"{path.name}: no conditionals[] table found")
    rows: List[Tuple[str, str, str]] = []
    guards: List[str] = []
    pending = ""
    for line in block.splitlines():
        line = line.strip()
        if not pending:
            opened = GUARD_OPEN.match(line)
            if opened is not None:
                guards.append(opened.group(1))
                continue
            if line.startswith("#endif"):
                if guards:
                    guards.pop()
                continue
            if line.startswith("#if") or line.startswith("#else"):
                raise SystemExit(f"{path.name}: unhandled guard {line!r}")
        # an entry may be split over two lines (the long object names)
        pending = (pending + " " + line).strip() if pending else line
        if "{" in pending and "}" not in pending:
            continue
        match = COND_LINE.match(pending)
        pending = ""
        if match is None:
            continue
        if any(section in DEFINED_SECTIONS for section in guards):
            continue
        rows.append((match.group(1), match.group(2), match.group(3)))
    return rows


def pm_index(enum_name: str, names: Sequence[str]) -> int:
    """The ``mons[]`` index of a C ``PM_`` name (``HELL_HOUND`` is
    ``hell hound``, the row's neutral name, which is what the table
    stores)."""
    wanted = enum_name.replace("_", " ").lower()
    for index, name in enumerate(names):
        if name.lower() == wanted:
            return index
    raise SystemExit(f"no mons[] row named {wanted!r} (from PM_{enum_name})")


def extra_pairs(
    rows: Sequence[Tuple[str, str, str]], names: Sequence[str]
) -> List[int]:
    """The ``mons[]`` rows that own a spare art pair, in C order (one
    entry per pair: Shaman Karnov has two)."""
    extras = sorted(
        pm_index(pm, names) for kind, pm, _name in rows if kind == "MON_GLYPH"
    )
    return extras


# ------------------------------------------------------------
# The layout tiles.py implements (checked here, not emitted)
# ------------------------------------------------------------


def monster_pair(mnum: int, extras: Sequence[int]) -> Tuple[int, int]:
    """The (male, female) art indices of a ``mons[]`` row: two tiles
    per row, shifted by the spare pairs that come before it."""
    base = 2 * mnum + 2 * sum(1 for extra in extras if extra < mnum)
    return base, base + 1


def cmap_local(cmap: int, altar_local: int) -> int:
    """The terrain-block index of a defsym.h cmap symbol: plain up to
    the altar, the neutral altar tile for S_altar itself (what
    cmap_to_glyph draws), then shifted by the four extra altar tiles."""
    if cmap < ALTAR_CMAP:
        return cmap
    if cmap == ALTAR_CMAP:
        return altar_local
    return cmap + (ALTAR_TILES - 1)


# ------------------------------------------------------------
# Emitting the module
# ------------------------------------------------------------


def render(
    nummons: int,
    counts: Sequence[int],
    extras: Sequence[int],
    invisible: int,
    altar_local: int,
    unexplored_local: int,
    nothing_local: int,
) -> str:
    """The generated module's text."""
    monster_count, object_count, other_count = counts
    total = monster_count + object_count + other_count
    out = [
        '"""The tile atlas counts (generated by tools/convert_tiles.py).',
        "",
        "Do not edit: run ``python tools/convert_tiles.py`` instead.",
        "",
        "These are the facts that had to be *counted* out of NetHack 5.0's",
        "tile art (``win/share/monsters.txt``, ``objects.txt``,",
        "``other.txt``); the layout rules that turn them into the atlas",
        "index of a glyph live in ``ui/web/tiles.py``.  The atlas itself is",
        "the ``dat/nhtiles.bmp`` the NetHack build packs out of the same",
        "three files, in the same order.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "# len(mons[]): the C table the monster block is laid out on.",
        f"NUMMONS = {nummons}",
        "",
        "# The three art blocks, in the packing order of util/tile2bmp:",
        "# monsters, then objects, then the terrain ('other').",
        f"MONSTER_TILES = {monster_count}",
        f"OBJECT_TILES = {object_count}",
        f"OTHER_TILES = {other_count}",
        "# everything a pyhack glyph can name; the atlas itself carries more",
        "# (tile2bmp goes on with a grayscale copy of the monsters and the",
        "# decals, which nothing here draws)",
        f"TILE_COUNT = {total}",
        "",
        "# The mons[] rows whose art carries a second, obsolete-named pair",
        "# (tilemap.c conditionals[]: Cerberus, beholder, ...).  The pair",
        "# follows the row's own, which is why the monster block is longer",
        "# than two tiles per row.",
        'MON_EXTRA_PAIRS: "tuple[int, ...]" = (',
        *[f"    {value}," for value in extras],
        ")",
        "",
        "# The single trailing 'invisible monster' tile, for a monster with",
        "# no art of its own (C: PM_INVISIBLE).",
        f"INVISIBLE_TILE = {invisible}",
        "",
        "# Terrain-block positions found by name: the neutral altar (what",
        "# cmap_to_glyph(S_altar) draws, display.h 625) and the two 'nothing",
        "# here' markers a fresh screen is filled with (map_all_unexplored).",
        f"ALTAR_LOCAL = {altar_local}",
        f"UNEXPLORED_LOCAL = {unexplored_local}",
        f"NOTHING_LOCAL = {nothing_local}",
        "",
    ]
    return "\n".join(out)


def main(argv: Sequence[str]) -> int:
    check = "--check" in argv
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0

    # the C tables the packing is laid out on
    sys.path.insert(0, str(REPO_ROOT))
    from core.glyph import Cmap
    from core.monst_data import PM_NAMES

    art = {name: tile_names(SHARE / name) for name in ART_FILES}
    monsters, objects, other = (art[name] for name in ART_FILES)
    counts = [len(monsters), len(objects), len(other)]
    other_base = counts[0] + counts[1]

    extras = extra_pairs(conditionals(TILEMAP_C), PM_NAMES)
    invisible = 2 * len(PM_NAMES) + 2 * len(extras)
    if invisible + 1 != counts[0]:
        raise SystemExit(
            f"monster block is {counts[0]} tiles, the layout says "
            f"{invisible + 1} ({len(PM_NAMES)} rows + "
            f"{2 * len(extras)} conditional tiles + 1 invisible)"
        )

    # every row's own pair must sit at the computed index, named after
    # the row; the spare pairs are the obsolete names and are not
    # checked (that is what `extras` is).
    wrong: List[str] = []
    for mnum, name in enumerate(PM_NAMES):
        male, female = monster_pair(mnum, extras)
        if monsters[male].lower() != f"{name},male".lower():
            wrong.append(f"{mnum}: {monsters[male]!r} is not {name!r} (male)")
        if monsters[female].lower() != f"{name},female".lower():
            wrong.append(f"{mnum}: {monsters[female]!r} is not {name!r} (female)")
    if wrong:
        raise SystemExit(
            f"{len(wrong)} of {len(PM_NAMES)} mons[] rows do not name the "
            "art tile their index points at:\n   " + "\n   ".join(wrong[:20])
        )

    # the generic object block: one tile per class, numbered by class
    for cls in range(1, MAXOCLASSES):
        if "/ generic " not in objects[cls]:
            raise SystemExit(
                f"object tile {cls} is {objects[cls]!r}, not a generic class tile"
            )

    def local(name: str) -> int:
        for index, entry in enumerate(other):
            if entry.lower() == name:
                return index
        raise SystemExit(f"no terrain tile named {name!r}")

    # the altar block is where the layout says it is
    altar_local = local(ALTAR_NAME)
    altar_start = altar_local - ALTAR_NAMES.index(ALTAR_NAME)
    for offset, name in enumerate(ALTAR_NAMES):
        if other[altar_start + offset] != name:
            raise SystemExit(f"the altar block does not hold {name!r}")
    for symbol, name in CMAP_ANCHORS.items():
        index = cmap_local(int(getattr(Cmap, symbol)), altar_local)
        if other[index].lower() != name:
            raise SystemExit(
                f"terrain anchor {symbol} wants {name!r} at {index}, "
                f"the art has {other[index]!r}"
            )

    text = render(
        nummons=len(PM_NAMES),
        counts=counts,
        extras=extras,
        invisible=invisible,
        altar_local=altar_local,
        unexplored_local=local("unexplored"),
        nothing_local=local("nothing"),
    )

    if check:
        old = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if old != text:
            print(f"{TARGET} is out of date; run tools/convert_tiles.py")
            return 1
        print(f"{TARGET} is up to date")
        return 0

    TARGET.write_text(text, encoding="utf-8")
    print(
        f"wrote {TARGET.relative_to(REPO_ROOT)}: {counts[0]} monster + "
        f"{counts[1]} object + {counts[2]} terrain = {sum(counts)} tiles, "
        f"{len(PM_NAMES)} monster rows, {len(extras)} spare pair(s)"
    )
    print(f"the terrain block starts at atlas tile {other_base}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
