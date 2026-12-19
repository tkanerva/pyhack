"""``dat/soko4-2.lua`` hand-ported (PLAN-SPLEV.md §6 row 10, option D).

Sokoban level 4-2 -- the solidfill shell plus the 15x11 fragment, the
branch levregion at the up-stair square, the up stair, the lit /
non_diggable / non_passwall area, the twelve boulders, the TWO
monster-generation exclusions over the pit columns, the pit +
rolling-boulder traps, the two scrolls of earth, and the random
objects.

Lua -> Python notes: the soko4-1 notes carry over verbatim (the
``hardfloor`` flag, the branch levregion).  The fragment (15x11)
centres at origin (33,5) -- MEASURED, not derived.  The fragment's
ALL-SPACE row (0) is STONE (the named divergence).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/soko4-2.lua's map fragment -- 15 wide, 11 tall.
_MAP = """-------- ------
|.|....|-|....|
|.|-..........|
|.||....|.....|
|.||....|.....|
|.|-----|.-----
|.|    |......|
|.-----|......|
|.............|
|..|---|......|
----   --------
"""

# C: the twelve boulders, in the Lua's order.
_BOULDERS = (
    (5, 2),
    (6, 2),
    (6, 3),
    (7, 3),
    (9, 5),
    (10, 3),
    (11, 2),
    (12, 3),
    (7, 8),
    (8, 8),
    (9, 8),
    (10, 8),
)

# C: the traps, in the Lua's order (the pit column + the exit row).
_TRAPS = (
    ("pit", 1, 2),
    ("pit", 1, 3),
    ("pit", 1, 4),
    ("pit", 1, 5),
    ("pit", 1, 6),
    ("rolling boulder", 1, 7),
    ("pit", 1, 8),
    ("pit", 2, 8),
    ("pit", 3, 8),
    ("pit", 4, 8),
    ("pit", 5, 8),
    ("rolling boulder", 6, 8),
)

_RANDOM_CLASSES = ("%", "%", "%", "%", "=", "/")


@register("soko4-2")  # module soko42
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/soko4-2.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(
        des, "mazelevel", "noteleport", "hardfloor", "premapped", "sokoban", "solidify"
    )
    D.map_(des, _MAP)

    D.levregion(des, region=(3, 1, 3, 1), type="branch")
    D.stair(des, dir="up", x=1, y=1)
    D.region(des, _area(des, 0, 0, 14, 10), "lit")
    D.non_diggable(des, _area(des, 0, 0, 14, 10))
    D.non_passwall(des, _area(des, 0, 0, 14, 10))

    # Boulders
    for x, y in _BOULDERS:
        D.object_(des, id="boulder", x=x, y=y)

    # prevent monster generation over the (filled) pits
    D.exclusion(des, type="monster-generation", region=(1, 1, 1, 9))
    D.exclusion(des, type="monster-generation", region=(1, 8, 7, 9))

    # Traps
    for ttype, x, y in _TRAPS:
        D.trap(des, type=ttype, x=x, y=y)

    # A little help
    D.object_(des, id="scroll of earth", x=1, y=9)
    D.object_(des, id="scroll of earth", x=2, y=9)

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
