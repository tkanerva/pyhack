"""``dat/soko4-1.lua`` hand-ported (PLAN-SPLEV.md §6 row 10, option D).

Sokoban level 4-1 (the BOTTOM level of the Sokoban branch) -- the
solidfill shell plus the 14x13 fragment, the branch levregion at the
up-stair square, the up stair, the lit / non_diggable / non_passwall
area, the ten boulders, the monster-generation exclusion over the pit
block, the pit + rolling-boulder traps, the two scrolls of earth (the
Lua's "A little help"), and the random objects.

Lua -> Python notes: the soko1-1 notes carry over verbatim; this level
also carries the ``hardfloor`` flag and the branch levregion.  The
fragment (14x13) centres at origin (33,5) -- MEASURED, not derived.
The fragment's ALL-SPACE rows (0, 8, 12) are STONE (the named
divergence).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/soko4-1.lua's map fragment -- 14 wide, 13 tall.
_MAP = """------  -----
|....|  |...|
|....----...|
|...........|
|..|-|.|-|..|
---------|.---
|......|.....|
|..----|.....|
--.|   |.....|
 |.|---|.....|
 |...........|
 |..|---------
 ----
"""

# C: the ten boulders, in the Lua's order.
_BOULDERS = (
    (2, 2),
    (2, 3),
    (10, 2),
    (9, 3),
    (10, 4),
    (8, 7),
    (9, 8),
    (9, 9),
    (8, 10),
    (10, 10),
)

# C: the traps, in the Lua's order (the pit block + the two rolling
# boulders at the block's exits).
_TRAPS = (
    ("pit", 4, 6),
    ("pit", 2, 6),
    ("pit", 2, 7),
    ("pit", 2, 8),
    ("rolling boulder", 2, 9),
    ("pit", 2, 10),
    ("pit", 3, 10),
    ("pit", 4, 10),
    ("pit", 5, 10),
    ("pit", 6, 10),
    ("rolling boulder", 7, 10),
)

_RANDOM_CLASSES = ("%", "%", "%", "%", "=", "/")


@register("soko4-1")  # module soko41
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/soko4-1.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(
        des, "mazelevel", "noteleport", "hardfloor", "premapped", "sokoban", "solidify"
    )
    D.map_(des, _MAP)

    D.levregion(des, region=(6, 4, 6, 4), type="branch")
    D.stair(des, dir="up", x=6, y=6)
    D.region(des, _area(des, 0, 0, 13, 12), "lit")
    D.non_diggable(des, _area(des, 0, 0, 13, 12))
    D.non_passwall(des, _area(des, 0, 0, 13, 12))

    # Boulders
    for x, y in _BOULDERS:
        D.object_(des, id="boulder", x=x, y=y)

    # prevent monster generation over the (filled) pits
    D.exclusion(des, type="monster-generation", region=(1, 6, 7, 11))

    # Traps
    for ttype, x, y in _TRAPS:
        D.trap(des, type=ttype, x=x, y=y)

    # A little help
    D.object_(des, id="scroll of earth", x=2, y=11)
    D.object_(des, id="scroll of earth", x=3, y=11)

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
