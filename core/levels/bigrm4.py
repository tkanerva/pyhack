"""``dat/bigrm-4.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 4: a diamond (rotated-square) room with two lava
pools, behind a 1-in-10 gate the pools are replaced with one of ten
terrains ("L" keeps them lava), four fountains at the corners, then
the lit region, both stairs, non_diggable and the 15 / 6 / 28 tails.

Lua -> Python notes:

  - ``math.random(1, #terrains)`` is 1-BASED (nhlib's shim): the port
    reads ``_TERRAINS[tidx - 1]``.
  - The ``toterr ~= "L"`` gate: C skips the replace_terrain when the
    pick IS "L" (the pools stay lava).
  - ``des.replace_terrain({fromterrain=, toterrain=})`` with NO region
    and NO selection is the WHOLE MAP (C 5114-5119's
    ``selection_clear(sel, 1)``); the port's ``des.replace_terrain``
    grew the same whole-map arm (the Wave-157 fix).
  - ``des.feature("fountain", 05,02)`` coordinates are FRAME-RELATIVE
    (C's get_location): the port's ``feature`` takes the same numbers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-4.lua's map fragment -- 75 wide, 18 tall (every row
# carries its trailing spaces: they are STONE squares, the diamond's
# outside).  NO leading newline (the Wave-156 rule).
_MAP = """-----------                                                     -----------
|.........|                                                     |.........|
|.........-------------                             -------------.........|
---...................------------       ------------...................---
  --.............................---------.............................--
   --.................................................................--
    --...............................................................--
     --......LLLLL.......................................LLLLL......--
      --.....LLLLL.......................................LLLLL.....--
      --.....LLLLL.......................................LLLLL.....--
     --......LLLLL.......................................LLLLL......--
    --...............................................................--
   --.................................................................--
  --.............................---------.............................--
---...................------------       ------------...................---
|.........-------------                             -------------.........|
|.........|                                                     |.........|
-----------                                                     -----------
"""

# C: local terrains = { ".", ".", ".", ".", "P", "L", "-", "T", "W", "Z" }
# -- Lua's 1-based table; index with [tidx - 1].
_TERRAINS = (".", ".", ".", ".", "P", "L", "-", "T", "W", "Z")


@register("bigrm-4")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-4.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)

    tidx = des.rng.randint(1, len(_TERRAINS))  # C: math.random(1, #terrains)
    toterr = _TERRAINS[tidx - 1]
    if toterr != "L":
        # C: no region / selection -- the WHOLE map (5114-5119)
        D.replace_terrain(des, fromterrain="L", toterrain=toterr)

    D.feature(des, type="fountain", x=5, y=2)
    D.feature(des, type="fountain", x=5, y=15)
    D.feature(des, type="fountain", x=69, y=2)
    D.feature(des, type="fountain", x=69, y=15)

    D.region(des, Selection(des.map.width, des.map.height).area(1, 1, 73, 16), "lit")

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    D.non_diggable(des)

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for _i in range(28):
        D.monster(des)
