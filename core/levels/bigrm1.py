"""``dat/bigrm-1.lua`` hand-ported (PLAN-SPLEV.md §2 option D, §8
divergence 1: one module per level program, citing the ``des`` calls it
uses).

The Big Room, variant 1: one big lit rectangle in a stone shell, an
optional decoration (one of six shapes over one of five terrain
types, behind an 80% gate), up + down stairs, everything non-diggable,
and the standard 15 objects / 6 traps / 28 monsters sprinkled at random
coordinates.

The Lua source's calls, in order: ``des.level_init`` (solidfill,
fg=" "), ``des.level_flags("mazelevel", "noflip")``, ``des.map`` (the
75x17 fragment -- the string form CENTRES itself, so on an 80x21 map
the origin is (3, 3): xstart = 2 + ((78 - 2 - 75) // 2) = 2 -> odd-bump
-> 3, ystart = 2 + ((20 - 2 - 17) // 2) = 2 -> 3), the ``percent(80)``
decoration block, ``des.region(selection.area(1,1,73,16), "lit")``,
``des.stair("up")`` / ``des.stair("down")``, ``des.non_diggable()``,
then the 15 / 6 / 28 random-object / random-trap / random-monster
loops.

Lua -> Python notes:

  - ``percent(threshold)`` is dat/nhlib.lua 43-45 (no C file):
    ``math.random(0, 99) < threshold`` -> ``rng.randint(0, 99)``.
  - ``math.random(1, n)`` (nhlib's shim) is 1-BASED: Lua's
    ``terrains[tidx]`` indexes 1..5, so the port reads
    ``terrains[tidx - 1]``.
  - Lua's global ``selection`` is an empty whole-map selection used as
    the clone base (``line`` / ``rect`` / ``fillrect`` all return
    clones -- nhlsel.c's clone-vs-mutate split); the port builds
    ``Selection(map.width, map.height)`` per use.
  - C's ``region(sel, "lit")`` grows the selection by ONE square
    (W_ANY -- no die) before lighting it; the port's argc-2 arm of
    ``des.region`` is the same.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-1.lua's map fragment -- 75 wide, 17 tall.  NO leading
# newline: C's mapfrag_fromstr (sp_lev.c 239-251) counts a leading "\n"
# as an empty line (hei becomes 18 and every row shifts by one), so the
# Lua long-string's newline after [[ is NOT in the data.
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

# C: local terrains = { "-", "F", "L", "T", "C" } -- Lua's 1-based
# table; index with [tidx - 1].
_TERRAINS = ("-", "F", "L", "T", "C")


@register("bigrm-1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-1.lua.
    (The port's des API is module functions over the explicit Des value,
    not methods -- PLAN-SPLEV.md §3.1.)"""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)

    if _percent(des, 80):
        _decorate(des)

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
    """C: dat/nhlib.lua 43-45 -- percent(threshold): true when a
    d(100) roll is under the threshold."""
    return des.rng.randint(0, 99) < threshold


def _decorate(des: "Des") -> None:
    """The ``percent(80)`` block: one of five shapes, painted in one of
    five terrains (the choice-5 arm is C's "nothing")."""
    tidx = des.rng.randint(1, 5)  # C: math.random(1, #terrains), 1-BASED
    choice = des.rng.randint(0, 5)  # C: math.random(0, 5)
    typ = _TERRAINS[tidx - 1]
    w, h = des.map.width, des.map.height

    if choice == 0:
        # one horizontal line
        D.terrain(des, Selection(w, h).line(10, 8, 65, 8), typ)
    elif choice == 1:
        # two vertical lines
        sel = Selection(w, h).line(15, 4, 15, 13) | Selection(w, h).line(59, 4, 59, 13)
        D.terrain(des, sel, typ)
    elif choice == 2:
        # plus sign
        sel = Selection(w, h).line(10, 8, 64, 8) | Selection(w, h).line(37, 3, 37, 14)
        D.terrain(des, sel, typ)
    elif choice == 3:
        # brackets:  [  ]
        D.terrain(des, Selection(w, h).rect(4, 4, 70, 13), typ)
        sel = Selection(w, h).line(25, 4, 50, 4) | Selection(w, h).line(25, 13, 50, 13)
        D.terrain(des, sel, ".")
    elif choice == 4:
        # snake
        D.terrain(des, Selection(w, h).fillrect(5, 5, 69, 12), typ)
        for i in range(8):
            x = 6 + i * 8
            y = 5 + (i % 2)
            D.terrain(des, Selection(w, h).fillrect(x, y, x + 6, y + 6), ".")
    # else: C's "nothing" arm -- no decoration
