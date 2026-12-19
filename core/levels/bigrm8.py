"""``dat/bigrm-8.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 8: the diagonal corridor room with an IRONBARS
stripe; behind a ``percent(40)`` gate the bars are replaced with one of
six terrains (whole-region replace_terrain), then the lit region, both
stairs, non_diggable and the 15 / 6 / 28 tails.  NOTE: no "noflip"
(C's ``des.level_flags("mazelevel")`` only).

Lua -> Python notes:

  - the fragment is 75 wide, 18 tall;
  - ``math.random(1, #terrain)`` is 1-BASED: ``terrain[tidx - 1]``;
  - C's ``};`` after the block is a Lua no-op (the stray semicolon);
    the port just closes the ``if``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-8.lua's map fragment -- 75 wide, 18 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """----------------------------------------------
|............................................---
--.............................................---
 ---......................................FF.....---
   ---...................................FF........---
     ---................................FF...........---
       ---.............................FF..............---
         ---..........................FF.................---
           ---.......................FF....................---
             ---....................FF.......................---
               ---.................FF..........................---
                 ---..............FF.............................---
                   ---...........FF................................----
                     ---........FF...................................---
                       ---.....FF......................................---
                         ---.............................................--
                           ---............................................|
                             ----------------------------------------------
"""

# C: local terrain = { "L", "}", "T", ".", "-", "C" } -- Lua's 1-based.
_TERRAINS = ("L", "}", "T", ".", "-", "C")


@register("bigrm-8")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-8.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel")  # C: no "noflip" here

    D.map_(des, _MAP)

    if _percent(des, 40):
        tidx = des.rng.randint(1, len(_TERRAINS))  # C: math.random(1, #terrain)
        D.replace_terrain(
            des,
            region=(0, 0, 74, 17),
            fromterrain="F",
            toterrain=_TERRAINS[tidx - 1],
        )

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


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold
