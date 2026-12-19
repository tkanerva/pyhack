"""``dat/bigrm-13.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The pillars: the 75x17 shell (the same as bigrm-1's, minus its
decoration), then a 7x3 grid of 3x3 pillar fragments placed by EIGHT
filter functions (all / 3 vertical lines / checkerboard / center row /
top+bottom rows / random 50% / corners+center / slanted), one filter
chosen by ``math.random(1, 8)``.  Each placed pillar is a
``des.map({coord=..., map=pillar, contents=function() end})`` call;
then the lit region, wallify, non_diggable, the stairs and the tails.

Lua -> Python notes:

  - the fragment is 75 wide, 18 tall;
  - the pillar fragment ``[[\\n---\\n| |\\n---]]`` HAS a leading newline
    in C (mapfrag_fromstr counts it -- the Wave-156 rule): its hei is
    4, not 3, and every row shifts by one.  The port's ``_PILLAR``
    keeps the leading newline (it IS the data here);
  - ``filters[idx](x, y)``: the port carries the eight predicates as
    a tuple of plain functions (C's Lua closures); filter 6's
    ``math.random(0,1)`` is C's nhlib shim -> ``rng.randint(0, 1)``
    (1 + nh.rn2(2), 0-based per the house rule); filter 7's
    ``(x/3)%2`` is Lua 5.3's FLOAT division truncated by ``%`` -- the
    port reads it as ``(x // 3) % 2`` (the coordinates are small
    non-negative integers, so floor and truncation agree);
  - ``des.map({coord={12 + x*9, 4 + y*5}, ...})``: the coord arm
    places the fragment's TOP-LEFT at (x, y) (C 6179-6200); the port's
    ``map_`` table form takes the same numbers;
  - ``contents=function() end`` is the EMPTY callback: C runs it with
    the frame's extent and resets the frame after (6318-6322); the
    port's ``map_`` does the same with a no-op callable.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, List

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-13.lua's map fragment -- 75 wide, 18 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """---------------------------------------------------------------------------
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
|.........................................................................|
---------------------------------------------------------------------------
"""

# C: local pillar = [[\n---\n| |\n---]] -- the leading newline IS data
# (mapfrag_fromstr counts it: hei 4, the Wave-156 rule).
_PILLAR = """
---
| |
---"""

# C: the eight filters, in the Lua table's order (1-based; the port's
# tuple is 0-based -- idx = rng.randint(1, 8) - 1).  Each takes the
# pillar's (x, y) in the 7x3 grid, plus the rng (only filter 6 draws).
Filter = Callable[..., bool]


def _f_all(rng, x: int, y: int) -> bool:
    return True


def _f_vertical(rng, x: int, y: int) -> bool:
    return x % 2 == 1


def _f_checker(rng, x: int, y: int) -> bool:
    return (x + y) % 2 == 0


def _f_center_row(rng, x: int, y: int) -> bool:
    return y % 2 == 1


def _f_top_bottom(rng, x: int, y: int) -> bool:
    return y % 2 == 0


def _f_random(rng, x: int, y: int) -> bool:
    # C: math.random(0, 1) == 0 -- nhlib's shim: 1 + nh.rn2(2) -> 0-based
    return rng.randint(0, 1) == 0


def _f_corners_center(rng, x: int, y: int) -> bool:
    # C: (x/3)%2 == y%2 -- Lua 5.3 float division + truncating %; the
    # grid coords are small non-negative integers, so floor == truncation
    return (x // 3) % 2 == y % 2


def _f_slanted(rng, x: int, y: int) -> bool:
    # C: (x+1)//3 == y -- Lua's integer floor division
    return (x + 1) // 3 == y


_FILTERS: List[Filter] = [
    _f_all,
    _f_vertical,
    _f_checker,
    _f_center_row,
    _f_top_bottom,
    _f_random,
    _f_corners_center,
    _f_slanted,
]


@register("bigrm-13")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-13.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)

    idx = des.rng.randint(1, len(_FILTERS))  # C: math.random(1, #filters)
    filt = _FILTERS[idx - 1]

    for y in range(3):  # C: for y = 0,2
        for x in range(7):  # C: for x = 0,6
            if filt(des.rng, x, y):
                D.map_(
                    des,
                    map=_PILLAR,
                    coord=(12 + x * 9, 4 + y * 5),
                    contents=lambda w, h: None,  # C: the empty callback
                )

    D.region(des, Selection(des.map.width, des.map.height).area(0, 0, 75, 18), "lit")
    D.wallify(des)
    D.non_diggable(des)

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for _i in range(28):
        D.monster(des)
