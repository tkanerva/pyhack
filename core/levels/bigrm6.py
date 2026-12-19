"""``dat/bigrm-6.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 6: four overlapping circles of rooms with trees
and two fountains -- the only variant with NO decoration gate: the
plainest program of the set (map, lit region, stairs, non_diggable,
the 15 / 6 / 28 tails).

Lua -> Python notes:

  - the fragment is 73 wide, 19 tall (trailing spaces are STONE);
  - ``des.region(selection.area(01,01,72,17), "lit")`` -- absolute
    (Lua's global selection), the grow is W_ANY (no die).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-6.lua's map fragment -- 73 wide, 19 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """     ---------         ---------         ---------         ---------
   ---.......---     ---.......---     ---.......---     ---.......---
  --...........--   --...........--   --...........--   --...........--
 --.............-- --.............-- --.............-- --.............--
 -...............- -...............- -...............- -...............-
--...............---...............---...............---...............--
|.................-.................-.................-.................|
|........T.................T.................T.................T........|
|.......................................................................|
|......T.{.....................................................{.T......|
|.......................................................................|
|........T.................T.................T.................T........|
|.................-.................-.................-.................|
--...............---...............---...............---...............--
 -...............- -...............- -...............- -...............-
 --.............-- --.............-- --.............-- --.............--
  --...........--   --...........--   --...........--   --...........--
   ---.......---     ---.......---     ---.......---     ---.......---
     ---------         ---------         ---------         ---------
"""


@register("bigrm-6")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-6.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)

    D.region(des, Selection(des.map.width, des.map.height).area(1, 1, 72, 17), "lit")

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    D.non_diggable(des)

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for _i in range(28):
        D.monster(des)
