"""``dat/bigrm-3.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 3: the 75x17 shell with two pillar clusters,
the dotted top / bottom rows, behind a ``percent(66)`` gate one wall
shape is replaced (``selection.match("[.w.]")`` -- every square whose
3x3 neighbourhood is all floor or wall -- painted in one of four
terrains), then the lit region, both stairs, non_diggable, 15 objects,
6 traps and 28 monsters at PINNED coordinates (the Lua's
``des.monster({x=, y=})`` list -- frame-relative, so (1, 1) is the
fragment's top-left corner square).

Lua -> Python notes:

  - ``selection.match("[.w.]")``: the 3x3 fragment's ``[`` / ``]`` are
    NOT in the legend (INVALID_TYPE), and ``match_maptyps`` answers TRUE
    for a non-concrete type (sp_lev.c 217-224), so the brackets are
    wildcards; the centre ``.`` (ROOM) and the four ``w`` (MATCH_WALL,
    matches any wall-or-stone) do the real work.  The port's
    ``Selection.match`` keeps C's semantics (mapfrag.py).
  - The Lua table ``terrains = { "F", "T", "W", "Z" }`` is 1-BASED:
    ``math.random(1, 4)`` -> ``terrains[tidx - 1]``.
  - ``des.monster({x=, y=})`` coordinates are FRAME-RELATIVE (C's
    get_location 1201-1269: x >= 0 is relative to the open room or the
    map origin; the frame here is the centred (3, 3) fragment), so the
    port's ``D.monster(des, x=..., y=...)`` takes the SAME numbers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Tuple

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-3.lua's map fragment -- 75 wide, 18 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """---------------------------------------------------------------------------
|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|..............---.......................................---..............|
|...............|.........................................|...............|
|.....|.|.|.|.|---|.|.|.|.|...................|.|.|.|.|.|---|.|.|.|.|.....|
|.....|--------   --------|...................|----------   --------|.....|
|.....|.|.|.|.|---|.|.|.|.|...................|.|.|.|.|.|---|.|.|.|.|.....|
|...............|.........................................|...............|
|..............---.......................................---..............|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|.|
---------------------------------------------------------------------------
"""

# C: local terrains = { "F", "T", "W", "Z" } -- Lua's 1-based table.
_TERRAINS = ("F", "T", "W", "Z")

# C: the 28 ``des.monster({x=, y=})`` calls, in the Lua's order
# (frame-relative coordinates).
_MONSTER_COORDS: List[Tuple[int, int]] = [
    (1, 1),
    (13, 1),
    (25, 1),
    (37, 1),
    (49, 1),
    (61, 1),
    (73, 1),
    (7, 7),
    (13, 7),
    (25, 7),
    (37, 7),
    (49, 7),
    (61, 7),
    (67, 7),
    (7, 9),
    (13, 9),
    (25, 9),
    (37, 9),
    (49, 9),
    (61, 9),
    (67, 9),
    (1, 16),
    (13, 16),
    (25, 16),
    (37, 16),
    (49, 16),
    (61, 16),
    (73, 16),
]


@register("bigrm-3")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-3.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)
    D.region(des, Selection(des.map.width, des.map.height).area(1, 1, 73, 16), "lit")

    if _percent(des, 66):
        sel = Selection(des.map.width, des.map.height).match(des.map, "[.w.]")
        typ = _TERRAINS[des.rng.randint(1, 4) - 1]  # C: 1-based table
        D.terrain(des, sel, typ)

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    D.non_diggable(des)

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for x, y in _MONSTER_COORDS:
        D.monster(des, x=x, y=y)


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold
