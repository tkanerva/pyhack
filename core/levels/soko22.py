"""``dat/soko2-2.lua`` hand-ported (PLAN-SPLEV.md §6 row 10, option D).

Sokoban level 2-2 -- the solidfill shell plus the 22x13 fragment, the
up / down stairs, the two locked doors, the lit / non_diggable /
non_passwall area, the sixteen boulders, the monster-generation
exclusion over the hole row, and the rolling-boulder + hole trap row.

Lua -> Python notes: the soko1-1 notes carry over verbatim; the
fragment (22x13) centres at origin (29,5) -- MEASURED, not derived.
The fragment's ALL-SPACE row (0) is STONE (the named divergence).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/soko2-2.lua's map fragment -- 22 wide, 13 tall.
_MAP = """  --------
--|.|....|
|........|----------
|.-...-..|.|.......|
|...-......|.......|
|.-....|...|.......|
|....-.--.-|.......|
|..........|.......|
|.--...|...|.......---
|....-.|---|.......+.|
--|....|------------.|
  |................+.|
  --------------------
"""

# C: the sixteen boulders, in the Lua's order.
_BOULDERS = (
    (4, 2),
    (4, 3),
    (5, 3),
    (7, 3),
    (8, 3),
    (2, 4),
    (3, 4),
    (5, 5),
    (6, 6),
    (9, 6),
    (3, 7),
    (4, 7),
    (7, 7),
    (6, 9),
    (5, 10),
    (5, 11),
)

# C: the trap row: a rolling boulder at 07,11 then the holes 08..18,11.
_ROLLING = (7, 11)
_HOLE_ROW = [(x, 11) for x in range(8, 19)]

_RANDOM_CLASSES = ("%", "%", "%", "%", "=", "/")


@register("soko2-2")  # module soko22
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/soko2-2.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "premapped", "sokoban", "solidify")
    D.map_(des, _MAP)

    D.stair(des, dir="down", x=6, y=11)
    D.stair(des, dir="up", x=15, y=6)
    D.door(des, state="locked", x=19, y=9)
    D.door(des, state="locked", x=19, y=11)
    D.region(des, _area(des, 0, 0, 21, 12), "lit")
    D.non_diggable(des, _area(des, 0, 0, 21, 12))
    D.non_passwall(des, _area(des, 0, 0, 21, 12))

    # Boulders
    for x, y in _BOULDERS:
        D.object_(des, id="boulder", x=x, y=y)

    # prevent monster generation over the (filled) holes
    D.exclusion(des, type="monster-generation", region=(6, 11, 18, 11))

    # Traps
    D.trap(des, type="rolling boulder", x=7, y=11)
    for x, y in _HOLE_ROW:
        D.trap(des, type="hole", x=x, y=y)

    # Random objects
    for cls in _RANDOM_CLASSES:
        D.object_(des, class_=cls)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
