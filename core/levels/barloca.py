"""``dat/Bar-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Barbarian's quest LOCATE level: the solidfill shell plus the 76x20
fragment, the seven region rows (the whole-fragment lit area plus the
lit / unlit bands), the ten doors, the up / down stairs, the fifteen
placed objects (the ogre treasure piles), the four pinned spiked pits
plus the four random traps, and the twenty-eight monster rows (the
fourteen placed ogres, the class 'O' / 'T' rows, the placed rock
trolls and the random draws).

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  Its rows are SPACE-PADDED to the full 76 columns
    in the dat file (C's str_lines_maxlen: the wid IS 76, not the
    longest stripped row) -- the port keeps the rows RSTRIPPED and
    re-pads them with ``ljust(76)`` (the Arc-goal shape), so the source
    carries no trailing whitespace (flake8 W291) while the fragment is
    byte-identical to the dat's.  The longest STRIPPED row is only 74
    columns -- a stripped fragment would centre at (4, 1), not (3, 1)
    (the origin pin is the guard).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1
    (PYTHON FLOOR DIVISION of a negative -- 1 is ODD, no bump).  The
    final origin is (3, 1) -- MEASURED.  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Bar-loca``): C builds
    the level name from ``gu.urole.filecode`` ("Bar") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): barloca.

  - Every ``des.monster`` row here carries ``peaceful=0`` (C's table
    form: an explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson).  The
    ``{class="O"}`` / ``{class="T"}`` rows are the class-glyph form
    (the ``class_=`` kwarg); 'O' is the OGRE class and 'T' the TROLL
    class (C's def_monsyms, monst_defs.py 176-237).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Bar-loca.lua's map fragment -- 76 wide, 20 tall, each row
# SPACE-PADDED to the full width in the dat file.  RSTRIPPED rows +
# ljust(76): the source stays free of trailing whitespace, the
# fragment stays byte-identical (the wid IS 76 -- C's str_lines_maxlen
# counts the padding).
_MAP_ROWS = (
    "..........PPP.........................................",
    "...........PP..........................................        .......",
    "..........PP...........-----..........------------------     ..........",
    "...........PP..........+...|..........|....S...........|..  ............",
    "..........PPP..........|...|..........|-----...........|...  .............",
    "...........PPP.........-----..........+....+...........|...  .............",
    "..........PPPPPPPPP...................+....+...........S.................",
    "........PPPPPPPPPPPPP.........-----...|-----...........|................",
    "......PPPPPPPPPPPPPP..P.......+...|...|....S...........|          ...",
    ".....PPPPPPP......P..PPPP.....|...|...------------------..         ...",
    "....PPPPPPP.........PPPPPP....-----........................      ........",
    "...PPPPPPP..........PPPPPPP..................................   ..........",
    "....PPPPPPP........PPPPPPP....................................  ..........",
    ".....PPPPP........PPPPPPP.........-----........................   ........",
    "......PPP..PPPPPPPPPPPP...........+...|.........................    .....",
    "..........PPPPPPPPPPP.............|...|.........................     ....",
    "..........PPPPPPPPP...............-----.........................       .",
    "..............PPP.................................................",
    "...............PP....................................................",
    "................PPP...................................................",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the seven region rows, in the Lua's order (the
# selection.area(x1,y1,x2,y2) pair form).
_REGIONS = (
    (0, 0, 75, 19, "lit"),
    (24, 3, 26, 4, "unlit"),
    (31, 8, 33, 9, "unlit"),
    (35, 14, 37, 15, "unlit"),
    (39, 3, 54, 8, "lit"),
    (56, 0, 75, 8, "unlit"),
    (64, 9, 75, 16, "unlit"),
)

# C: the ten doors, in the Lua's order.
_DOORS = (
    ("open", 23, 3),
    ("open", 30, 8),
    ("open", 34, 14),
    ("locked", 38, 5),
    ("locked", 38, 6),
    ("closed", 43, 3),
    ("closed", 43, 5),
    ("closed", 43, 6),
    ("closed", 43, 8),
    ("locked", 55, 6),
)

# C: the fifteen placed objects, in the Lua's order (the three treasure
# piles: the two chest rooms and the troll den).
_OBJECTS = (
    (42, 3),
    (42, 3),
    (42, 3),
    (41, 3),
    (41, 3),
    (41, 3),
    (41, 3),
    (41, 8),
    (41, 8),
    (42, 8),
    (42, 8),
    (42, 8),
    (71, 13),
    (71, 13),
    (71, 13),
)

# C: the four pinned spiked pits; the four ``des.trap()`` rows after
# them are the random-location arm.
_TRAPS = ((10, 13), (21, 7), (67, 8), (68, 9))

# C: the fourteen placed ogres, in the Lua's order.
_OGRES = (
    (12, 9),
    (18, 11),
    (45, 5),
    (45, 6),
    (47, 5),
    (46, 5),
    (56, 3),
    (56, 4),
    (56, 5),
    (56, 6),
    (57, 3),
    (57, 4),
    (57, 5),
    (57, 6),
)

# C: the five placed rock trolls, in the Lua's order.
_TROLLS = (
    (46, 6),
    (47, 6),
    (56, 7),
    (57, 7),
    (70, 13),
)

# C: the random draws + class rows, in the Lua's order (the three
# random ogres, the "O" / "T" class rows, the two random rock
# trolls, the closing "T" class row).
_OGRES_RANDOM = 3
_TROLLS_RANDOM = 2


@register("Bar-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Bar-loca.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "hardfloor")

    D.map_(des, _MAP)

    # Dungeon Description
    for x1, y1, x2, y2, lit in _REGIONS:
        D.region(des, _area(des, x1, y1, x2, y2), lit)
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Stairs
    D.stair(des, dir="up", x=5, y=2)
    D.stair(des, dir="down", x=70, y=13)
    # Objects
    for x, y in _OBJECTS:
        D.object_(des, x=x, y=y)
    # Random traps
    for x, y in _TRAPS:
        D.trap(des, type="spiked pit", x=x, y=y)
    for _ in range(4):
        D.trap(des)
    # Random monsters.
    for x, y in _OGRES:
        D.monster(des, id="ogre", x=x, y=y, peaceful=0)
    for _ in range(_OGRES_RANDOM):
        D.monster(des, id="ogre", peaceful=0)
    D.monster(des, id="O", peaceful=0)
    D.monster(des, id="T", peaceful=0)
    for x, y in _TROLLS:
        D.monster(des, id="rock troll", x=x, y=y, peaceful=0)
    for _ in range(_TROLLS_RANDOM):
        D.monster(des, id="rock troll", peaceful=0)
    D.monster(des, id="T", peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
