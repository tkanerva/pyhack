"""``dat/Cav-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Caveman's quest GOAL level: the solidfill shell plus the 76x20
fragment, the whole-fragment lit region, the coordinate-less up stair
(C's random arm), the whole-fragment non_diggable wall, the quest
artefact (the Sceptre of Might -- a blessed +0 mace), the fourteen
random objects, the sleeping Chromatic Dragon on the artefact square,
the three shriekers, and the closing ``des.wallify()``.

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
    height (20) -- kept.  The longest STRIPPED row is only 56 columns
    -- a stripped fragment would centre at (10, 1), not (3, 1) (the
    origin pin is the guard).  The string form CENTRES it: xstart = 2 +
    ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3;
    ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR
    DIVISION of a negative -- 1 is ODD, no bump).  The final origin is
    (3, 1) -- MEASURED.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Cav-goal``): C builds
    the level name from ``gu.urole.filecode`` ("Cav") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): cavgoal.

  - ``des.stair("up")`` carries NO coordinate: C's l_create_stairway
    random arm (SP_COORD_PACK_RANDOM through get_location_coord with
    the good_stair_loc hook -- ROOM / CORR / ICE); the port's des.stair
    same (the -1,-1 arm).

  - The Chromatic Dragon (PM_CHROMATIC_DRAGON, 359) is OUTSIDE the
    port's player-type raise range (archeologist..wizard -- des.py
    2613), so it goes through plain ``des.monster``.  Its ``asleep=1``
    is the LIVE des.monster asleep= kwarg (des.py 2632-2633: the
    sleeping field on the placed monster).  The shriekers are plain
    mons[] rows too.

  - The quest artefact's personal name (C's oname: "The Sceptre of
    Might") is the standing named skip (the des.py object_ docstring)
    -- the artefact's type / spe / BUC are the observable.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Cav-goal.lua's map fragment -- 76 wide, 20 tall, each row
# SPACE-PADDED to the full width in the dat file.  RSTRIPPED rows +
# ljust(76): the source stays free of trailing whitespace, the
# fragment stays byte-identical (the wid IS 76 -- C's str_lines_maxlen
# counts the padding).
_MAP_ROWS = (
    "",
    "                          .....................",
    "                         .......................",
    "                        .........................",
    "                       ...........................",
    "                      .............................",
    "                     ...............................",
    "                    .................................",
    "                   ...................................",
    "                  .....................................",
    "                 .......................................",
    "                  .....................................",
    "                   ...................................",
    "                    .................................",
    "                     ...............................",
    "                      .............................",
    "                       ...........................",
    "                        .........................",
    "                         .......................",
    "",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the three shriekers around the artefact square, in the Lua's
# order.
_SHRIEKERS = ((26, 13), (25, 8), (45, 11))

_OBJECTS = 14


@register("Cav-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Cav-goal.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    # Stairs
    D.stair(des, dir="up")
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Objects
    # C's oname ("The Sceptre of Might") is the standing named skip
    # (the des.py object_ docstring) -- the type / spe / BUC are the
    # observable.
    D.object_(
        des,
        id="mace",
        x=23,
        y=10,
        buc="blessed",
        spe=0,
        name="The Sceptre of Might",
    )
    for _ in range(_OBJECTS):
        D.object_(des)
    # monsters.
    D.monster(des, id="Chromatic Dragon", x=23, y=10, asleep=1)
    for x, y in _SHRIEKERS:
        D.monster(des, id="shrieker", x=x, y=y)
    D.wallify(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
