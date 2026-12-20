"""``dat/Sam-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Samurai's quest filler level B: the single solidfill init + the
60x16 SPACE-PADDED fragment (the source keeps the rows RSTRIPPED and
re-pads them with ``ljust(60)``, the Arc-goal shape), the unlit
fragment region, the four closed doors, the coordinate-less up / down
stairs, the nine random objects, the eight-monster crowd (one ``d``
class row + four wolves + three stalkers) and the four random traps.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- NO
    second (mines) init, so the solidfill IS the observable shape.

  - The fragment is 60 wide, 16 tall, every row SPACE-PADDED to 60
    (MEASURED against the dat file; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 60) // 2) = 2 + 8 = 10 -> EVEN -> the
    Wave-158 odd-bump -> 11; ystart = 2 + ((20 - 2 - 16) // 2) = 2 +
    1 = 3 -> ODD -> no bump: the MEASURED origin is (11, 3).  Every
    Lua coordinate is FRAGMENT-RELATIVE.

  - The ``des.monster("d")`` row is the 1-char class-glyph form
    (``class_=`` through mkclass): 'd' is the DOG class in the port's
    DEFCHARS (S_DOG -- NOT the Dragon class; the Wave-168 class-glyph
    lesson).  The seeded draw lands on a jackal (a DOG-class species).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Sam-filb.lua's map fragment -- 60 wide, 16 tall, every row
# SPACE-PADDED to 60 (the dat's own padding).  The source keeps the
# rows RSTRIPPED and re-pads them with ljust(60): the source stays
# free of trailing whitespace, the wid intact.
_MAP_ROWS = (
    "-------------                                  -------------",
    "|...........|                                  |...........|",
    "|...-----...|----------------------------------|...-----...|",
    "|...|   |...|..................................|...|   |...|",
    "|...-----..........................................-----...|",
    "|...........|--S----------------------------S--|...........|",
    "----...--------.|..........................|.--------...----",
    "   |...|........+..........................+........|...|   ",
    "   |...|........+..........................+........|...|   ",
    "----...--------.|..........................|.--------...----",
    "|...........|--S----------------------------S--|...........|",
    "|...-----..........................................-----...|",
    "|...|   |...|..................................|...|   |...|",
    "|...-----...|----------------------------------|...-----...|",
    "|...........|                                  |...........|",
    "-------------                                  -------------",
)

_MAP = "\n".join(r.ljust(60) for r in _MAP_ROWS) + "\n"

# C: the four closed doors, in the Lua's order.
_DOORS: Tuple[Tuple[int, int], ...] = (
    (16, 7),
    (16, 8),
    (43, 7),
    (43, 8),
)

_OBJECTS = 9
_TRAPS = 4


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Sam-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Sam-filb.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel")

    D.region(des, _area(des, 0, 0, 59, 15), "unlit")
    # Doors
    for x, y in _DOORS:
        D.door(des, state="closed", x=x, y=y)
    #
    D.stair(des, dir="up")
    D.stair(des, dir="down")
    #
    for _ in range(_OBJECTS):
        D.object_(des)
    #
    D.monster(des, class_="d")
    for _ in range(4):
        D.monster(des, id="wolf")
    for _ in range(3):
        D.monster(des, id="stalker")
    #
    for _ in range(_TRAPS):
        D.trap(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
