"""``dat/bigrm-5.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 5: a big octagonal room.  Behind a
``percent(25)`` gate a random 2% of the floor squares become ICE or
CLOUD (``selection.match(".")`` -> ``percentage(2)`` -> ``grow()``,
then ``replace_terrain`` on the selection, the toterrain itself behind
a nested ``percent(50)``).  Then the lit region, both stairs,
non_diggable and the 15 / 6 / 28 tails.

Lua -> Python notes:

  - ``selection.match(".")`` is a 1x1 ROOM fragment (odd w/h, centre
    "."): the selection is every ROOM square (mapfrag_match over the
    whole map, mapfrag.py 312-331).
  - ``percentage(2)`` keeps each set point on an rn2(100) roll
    (nhlsel.c 388-402; the port's ``Selection.percentage``).
  - ``grow()`` is Lua's W_ANY default (nhlsel.c 643) -- NO die, unlike
    the port's ``Selection.grow`` default W_RANDOM; the port passes
    ``W_ANY`` explicitly (the bigrm-2 note).
  - ``percent(50) and "I" or "C"`` is Lua's ternary; the draw ORDER is
    C's: the outer percent(25) first, then the 2% filter's rolls, then
    the grow (no die), then the inner percent(50).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import W_ANY, Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-5.lua's map fragment -- 74 wide, 19 tall (the trailing
# spaces are STONE).  NO leading newline (the Wave-156 rule).
_MAP = """                            ------------------
                    ---------................---------
              -------................................-------
         ------............................................------
      ----......................................................----
    ---............................................................---
  ---................................................................---
---....................................................................---
|........................................................................|
|........................................................................|
|........................................................................|
---....................................................................---
  ---................................................................---
    ---............................................................---
      ----......................................................----
         ------............................................------
              -------................................-------
                    ---------................---------
                            ------------------
"""


@register("bigrm-5")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-5.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)

    if _percent(des, 25):
        sel = (
            Selection(des.map.width, des.map.height)
            .match(des.map, ".")
            .percentage(des.rng, 2)
            .grow(des.rng, W_ANY)
        )
        toterr = "I" if _percent(des, 50) else "C"
        D.replace_terrain(des, selection=sel, fromterrain=".", toterrain=toterr)

    D.region(des, Selection(des.map.width, des.map.height).area(0, 0, 72, 18), "lit")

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
