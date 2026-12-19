"""``dat/Cav-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Caveman's quest LOCATE level: the solidfill shell plus the 76x20
fragment, the two region rows (the whole-fragment unlit area and the
irregular ordinary room), the locked door, the up / down stairs, the
fifteen random objects, the six random traps, the bugbear / hill-giant
crowd (with the ``{class="h"}`` HUMANOID and ``{class="H"}`` GIANT
class rows), and the closing ``des.wallify()``.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  Its rows are SPACE-PADDED to the full 76 columns
    in the dat file (C's str_lines_maxlen: the wid IS 76, not the
    longest stripped row) -- the port keeps the rows RSTRIPPED and
    re-pads them with ``ljust(76)`` (the Arc-goal shape), so the source
    carries no trailing whitespace (flake8 W291) while the fragment is
    byte-identical to the dat's.  The first and last rows are the
    Lua's own all-SPACE padding rows and they ARE the fragment's
    height (20) -- kept.  The longest STRIPPED row is 74 columns -- a
    stripped fragment would centre at (4, 1), not (3, 1) (the origin
    pin is the guard).  The string form CENTRES it: xstart = 2 + ((78
    - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3; ystart
    = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR DIVISION of
    a negative -- 1 is ODD, no bump).  The final origin is (3, 1) --
    MEASURED.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Cav-loca``): C builds
    the level name from ``gu.urole.filecode`` ("Cav") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): cavloca.

  - Every ``des.monster`` row carries ``peaceful=0`` (C's table form:
    an explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson).  The
    ``{class="h"}`` / ``{class="H"}`` rows are the class-glyph form
    (the ``class_=`` kwarg): 'h' is the HUMANOID class and 'H' the
    GIANT class (C's def_monsyms, monst_defs.py 176-237).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Cav-loca.lua's map fragment -- 76 wide, 20 tall, each row
# SPACE-PADDED to the full width in the dat file.  RSTRIPPED rows +
# ljust(76): the source stays free of trailing whitespace, the
# fragment stays byte-identical (the wid IS 76 -- C's str_lines_maxlen
# counts the padding).
_MAP_ROWS = (
    "",
    "    .............                     ...........",
    "   ...............                   .............",
    "    .............                  ...............        ..........",
    "     ...........                    .............      ...............",
    "        ...                                    ...   ..................",
    "         ...                ..........          ... ..................",
    "          ...              ............          BBB...................",
    "           ...              ..........          ......................",
    "            .....                 ..      .....B........................",
    "  ....       ...............      .    ........B..........................",
    " ......     .. .............S..............         ..................",
    "  ....     ..                ...........             ...............",
    "     ..  ...                                    ....................",
    "      ....                                      BB...................",
    "         ..                 ..                 ..  ...............",
    "          ..   .......     ....  .....  ....  ..     .......   S",
    "           ............     ....... ..  .......       .....    ...  ....",
    "               .......       .....   ......                      .......",
    "",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the two region rows, in the Lua's order.  The "area" row is the
# selection.area(x1,y1,x2,y2) pair form (the lit / unlit argument);
# the one "table" row is the irregular ordinary room.
_REGIONS: Tuple[Tuple[Any, ...], ...] = (
    ("area", 0, 0, 75, 19, "unlit"),
    ("table", 52, 6, 73, 15, 1, "ordinary", 0, True),
)

# C: the thirteen pinned bugbears, in the Lua's order.
_BUGBEARS = (
    (2, 10),
    (3, 11),
    (4, 12),
    (2, 11),
    (16, 16),
    (17, 17),
    (18, 18),
    (19, 16),
    (30, 6),
    (31, 7),
    (32, 8),
    (33, 6),
    (34, 7),
)

# C: the three pinned hill giants, in the Lua's order.
_HILL_GIANTS = ((3, 12), (20, 17), (35, 8))

# C: the random draws after the pinned rows (four bugbears, four hill
# giants) and the class rows: the '{class="h"}' HUMANOID row, then the
# two '{class="H"}' GIANT rows (one after the bugbears, one closing the
# file).
_BUGBEARS_RANDOM = 4
_HILL_GIANTS_RANDOM = 4

_OBJECTS = 15
_TRAPS = 6


@register("Cav-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Cav-loca.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "hardfloor")

    D.map_(des, _MAP)

    # Dungeon Description
    for row in _REGIONS:
        x1, y1, x2, y2 = row[1], row[2], row[3], row[4]
        if row[0] == "area":
            D.region(des, _area(des, x1, y1, x2, y2), row[5])
        else:
            D.region(
                des,
                region=(x1, y1, x2, y2),
                lit=row[5],
                type=row[6],
                filled=row[7],
                irregular=row[8],
            )
    # Doors
    D.door(des, state="locked", x=28, y=11)
    # Stairs
    D.stair(des, dir="up", x=4, y=3)
    D.stair(des, dir="down", x=73, y=10)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Objects
    for _ in range(_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_TRAPS):
        D.trap(des)
    # Random monsters.
    for x, y in _BUGBEARS:
        D.monster(des, id="bugbear", x=x, y=y, peaceful=0)
    for _ in range(_BUGBEARS_RANDOM):
        D.monster(des, id="bugbear", peaceful=0)
    D.monster(des, class_="h", peaceful=0)
    D.monster(des, class_="H", peaceful=0)
    for x, y in _HILL_GIANTS:
        D.monster(des, id="hill giant", x=x, y=y, peaceful=0)
    for _ in range(_HILL_GIANTS_RANDOM):
        D.monster(des, id="hill giant", peaceful=0)
    D.monster(des, class_="H", peaceful=0)
    D.wallify(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
