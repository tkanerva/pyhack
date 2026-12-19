"""``dat/bigrm-10.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The fog maze: a grid of CLOUD walls with C CLOUD pillars between them.
Behind a ``percent(40)`` gate the maze is broken up (a 5%-chance floor
pass, then a whole-map terrain swap), the level is lit, a
teleport_region keeps falling-down arrivals out of the fog maze, then
the 15 / 6 / 28 tails -- and the stairs are special: the UP stair is a
levregion (never inside the fog maze) and the DOWN stair is plain, with
a mazewalk stocked at (4, 2) heading south.

Lua -> Python notes:

  - the fragment is 71 wide, 19 tall;
  - the two replace_terrain calls carry ``region={0,0,70,18}`` (the
    first with ``chance=5``);
  - ``des.mazewalk`` is C's lspo_mazewalk (sp_lev.c 5779+): NOT ported
    yet -- the named skip below (the phase-9 / corrmaze gap, PLAN-
    SPLEV.md §5);
  - ``des.levregion({region=..., exclude=..., type="stair-up"})`` IS
    ported (core.des.levregion).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-10.lua's map fragment -- 71 wide, 19 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """.......................................................................
.......................................................................
.......................................................................
.......................................................................
...C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C...
...CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC...
...C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C...
...CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC...
...C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C...
...CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC...
...C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C...
...CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC...
...C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C...
...CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC...
...C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C C...
.......................................................................
.......................................................................
.......................................................................
.......................................................................
"""

# C: local terrain = { "L", "}", "T", "-", "F" } -- Lua's 1-based.
_TERRAINS = ("L", "}", "T", "-", "F")


@register("bigrm-10")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-10.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)

    if _percent(des, 40):
        # C: "occasionally it's not a fog maze" -- break it up a bit
        tidx = des.rng.randint(1, len(_TERRAINS))  # C: math.random(1, #terrain)
        D.replace_terrain(
            des, region=(0, 0, 70, 18), fromterrain="C", toterrain=".", chance=5
        )
        D.replace_terrain(
            des, region=(0, 0, 70, 18), fromterrain="C", toterrain=_TERRAINS[tidx - 1]
        )

    D.region(des, Selection(des.map.width, des.map.height).area(0, 0, 70, 18), "lit")

    # C: "when falling down on this level, never end up in the fog maze"
    D.teleport_region(des, region=(0, 0, 70, 18), exclude=(2, 3, 68, 15), dir="down")

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for _i in range(28):
        D.monster(des)

    # SKIP: sp_lev.c 5779-5879 — needs mazewalk — des.mazewalk({x=4, y=2, dir="south", stocked=0})
    # (C's lspo_mazewalk: the corrmaze walker; phase 9, PLAN-SPLEV.md §5)

    # C: "Stairs up, not in the fog maze"
    D.levregion(des, region=(0, 0, 70, 18), exclude=(2, 3, 68, 15), type="stair-up")
    D.stair(des, dir="down")


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold
