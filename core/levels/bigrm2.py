"""``dat/bigrm-2.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 2: the same 75x17 shell as bigrm-1, but instead
of a painted decoration a set of DARK quadrants (``math.random(0, 3)``
picks one of four darkness layouts, or none), each unlit and -- behind
a ``percent(25)`` gate -- its floor replaced with ICE on the region's
``grow()`` ring.  Then the lit region, both stairs, non_diggable and
the 15 / 6 / 28 random-object / random-trap / random-monster loops.

The Lua source's calls, in order: ``des.level_init`` (solidfill,
fg=" "), ``des.level_flags("mazelevel", "noflip")``, ``des.map`` (the
same 75x17 fragment as bigrm-1, centred at (3, 3)), ``des.region``
(lit), the darkness block, ``des.stair("up")`` / ``des.stair("down")``,
``des.non_diggable()``, the tails.

Lua -> Python notes (the bigrm-1 set, plus two new ones):

  - ``percent(threshold)`` is dat/nhlib.lua 43-45:
    ``math.random(0, 99) < threshold`` -> ``rng.randint(0, 99)``.
  - Lua's global ``selection`` is ABSOLUTE (whole map); ``area()`` is
    nhlsel's fillrect (a clone).  The port rebuilds whole-map
    ``Selection`` values and ORs them with ``|`` (same width/height,
    so the ``_bounds_with`` stale-box question does not arise -- C's
    operators read the cached box too, selection.py 355-365).
  - ``darkness = nil`` (choice 3) is the port's ``None``; C's
    ``darkness ~= nil`` gate is ``if darkness is not None``.
  - Lua's ``selection:grow()`` default is W_ANY (nhlsel.c 643's
    ``luaL_checkoption(L, 2, "all", ...)``) -- NO die, unlike the port's
    ``Selection.grow`` default W_RANDOM; the port passes ``W_ANY``
    explicitly.  The grow ring overlaps the lit region's ring, but C
    writes the same values in the same order, so the overlap is
    invisible.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from .. import des as D
from ..selection import W_ANY, Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-2.lua's map fragment -- the SAME 75x17 shell as bigrm-1.
# NO leading newline: C's mapfrag_fromstr (sp_lev.c 239-251) counts a
# leading "\n" as an empty line (the Wave-156 rule).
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
---------------------------------------------------------------------------
"""


def _darkness_quad(w: int, h: int) -> Selection:
    """choice 0: the four quadrant blocks (area's four corners + the
    two mid-band strips)."""
    return (
        Selection(w, h)
        .area(1, 7, 22, 9)
        .area(24, 1, 50, 5)
        .area(24, 11, 50, 16)
        .area(52, 7, 73, 9)
    )


@register("bigrm-2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-2.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)
    D.region(des, Selection(des.map.width, des.map.height).area(1, 1, 73, 16), "lit")

    darkness = _darkness(des)
    if darkness is not None:
        D.region(des, darkness, "unlit")
        if _percent(des, 25):
            D.replace_terrain(
                des,
                selection=darkness.grow(des.rng, W_ANY),
                fromterrain=".",
                toterrain="I",
            )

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


def _darkness(des: "Des") -> Optional[Selection]:
    """C: the ``math.random(0, 3)`` darkness block -- one of three
    layouts, or None (choice 3 = C's nil)."""
    choice = des.rng.randint(0, 3)
    w, h = des.map.width, des.map.height
    if choice == 0:
        return _darkness_quad(w, h)
    if choice == 1:
        return Selection(w, h).area(24, 1, 50, 16)
    if choice == 2:
        return Selection(w, h).area(1, 1, 22, 16) | Selection(w, h).area(52, 1, 73, 16)
    return None
