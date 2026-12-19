"""``dat/bigrm-7.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 7: the diagonal staircase room with three lava
pools; behind a 1-in-4 pick the pools are replaced with one of four
terrains (whole-map replace_terrain), then the lit region, both stairs,
non_diggable and the 15 / 6 / 28 tails.  NOTE: this variant has NO
"noflip" (C's ``des.level_flags("mazelevel")`` only).

Lua -> Python notes:

  - the fragment is 75 wide, 19 tall;
  - ``math.random(1, #terrain)`` is 1-BASED: ``terrain[tidx - 1]``;
  - ``replace_terrain({region={00,00,74,18}, ...})`` -- the region
    corners go through C's get_location(ANY_LOC) (5121-5128); the port
    does the same in ``des.replace_terrain``'s region arm.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-7.lua's map fragment -- 75 wide, 19 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """                                                        -----
                                                ---------...---
                                        ---------.........L...---
                                ---------.......................---
                        ---------.................................---
                ---------...........................................---
        ---------.....................................................---
---------...............................................................---
|.........................................................................|
|.L.....................................................................L.|
|.........................................................................|
---...............................................................---------
  ---.....................................................---------
    ---...........................................---------
      ---.................................---------
        ---.......................---------
          ---...L.........---------
            ---...---------
              -----
"""

# C: local terrain = { "L", "T", "{", "." } -- Lua's 1-based table.
_TERRAINS = ("L", "T", "{", ".")


@register("bigrm-7")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-7.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel")  # C: no "noflip" here

    D.map_(des, _MAP)

    tidx = des.rng.randint(1, len(_TERRAINS))  # C: math.random(1, #terrain)
    D.replace_terrain(
        des,
        region=(0, 0, 74, 18),
        fromterrain="L",
        toterrain=_TERRAINS[tidx - 1],
    )

    D.region(des, Selection(des.map.width, des.map.height).area(1, 1, 73, 17), "lit")

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    D.non_diggable(des)

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for _i in range(28):
        D.monster(des)
