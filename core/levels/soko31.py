"""``dat/soko3-1.lua`` hand-ported (PLAN-SPLEV.md §6 row 10, option D).

Sokoban level 3-1 -- the solidfill shell plus the 29x12 fragment, the
up / down stairs, the locked door, the lit / non_diggable /
non_passwall area, the twenty boulders, the monster-generation
exclusion over the hole row, and the rolling-boulder + hole trap row.

Lua -> Python notes: the soko1-1 notes carry over verbatim; the
fragment (29x12) centres at origin (25,5) -- MEASURED, not derived.
The fragment's ALL-SPACE rows (0, 2, 4, 5, 6, 7, 8) are STONE (the
named divergence).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/soko3-1.lua's map fragment -- 29 wide, 12 tall.
_MAP = """-----------       -----------
|....|....|--     |.........|
|....|......|     |.........|
|.........|--     |.........|
|....|....|       |.........|
|-.---------      |.........|
|....|.....|      |.........|
|....|.....|      |.........|
|..........|      |.........|
|....|.....|---------------+|
|....|......................|
-----------------------------
"""

# C: the twenty boulders, in the Lua's order.
_BOULDERS = (
    (3, 2),
    (4, 2),
    (6, 2),
    (6, 3),
    (7, 2),
    (3, 6),
    (2, 7),
    (3, 7),
    (3, 8),
    (2, 9),
    (3, 9),
    (4, 9),
    (6, 7),
    (6, 9),
    (8, 7),
    (8, 10),
    (9, 8),
    (9, 9),
    (10, 7),
    (10, 10),
)

# C: the trap row: a rolling boulder at 11,10 then the holes 12..26,10.
_ROLLING = (11, 10)
_HOLE_ROW = [(x, 10) for x in range(12, 27)]

_RANDOM_CLASSES = ("%", "%", "%", "%", "=", "/")


@register("soko3-1")  # module soko31
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/soko3-1.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "premapped", "sokoban", "solidify")
    D.map_(des, _MAP)

    D.stair(des, dir="down", x=11, y=2)
    D.stair(des, dir="up", x=23, y=4)
    D.door(des, state="locked", x=27, y=9)
    D.region(des, _area(des, 0, 0, 28, 11), "lit")
    D.non_diggable(des, _area(des, 0, 0, 28, 11))
    D.non_passwall(des, _area(des, 0, 0, 28, 11))

    # Boulders
    for x, y in _BOULDERS:
        D.object_(des, id="boulder", x=x, y=y)

    # prevent monster generation over the (filled) holes
    D.exclusion(des, type="monster-generation", region=(11, 10, 27, 10))

    # Traps
    D.trap(des, type="rolling boulder", x=11, y=10)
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
