"""``dat/Val-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Valkyrie's quest LOCATE level: the DOUBLE ``level_init`` mines
shell (``fg="."`` / ``bg="I"`` / ``smoothed=true`` / ``joined=false`` /
``lit=1`` / ``walled=false``), the 40x13 fragment, the lit
whole-fragment area, the pinned up / down stairs, the whole-fragment
non_diggable wall, the fifteen random objects, the four random fire
traps + two random traps and the crowd: the seventeen fire ants, the
``a`` class row, the two ``{class="H"}`` rows and the seven
``peaceful=0`` fire giants.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2).
    The port runs the call too (the Wave-185 fix); the SECOND (mines)
    is the observable shape and overwrites the first fill.

  - The fragment is 40 wide, 13 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  The string form CENTRES it: xstart = 2 + ((78 - 2
    - 40) // 2) = 20 -> EVEN -> the Wave-158 odd-bump -> 21; ystart =
    2 + ((20 - 2 - 13) // 2) = 2 + 2 = 4 -> EVEN -> the Wave-158
    odd-bump -> 5: the MEASURED origin is (21, 5).  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The ``{class="H", peaceful=0}`` rows are the class-glyph form (the
    ``class_=`` kwarg): 'H' is the GIANT class (34) in the port's
    DEFCHARS (the Wave-172 lesson) -- the seeded draws land on stone
    giants.  The ``des.monster("a")`` row is the 1-char STRING form:
    'a' is the ANT class in the port's DEFCHARS (C's def_monsyms;
    the Wave-168 class-glyph lesson) -- the seeded draw lands on a
    soldier ant (pin through the mlet counts, not a species name).
    The fire-giant rows are ALSO GIANT class, so a GIANT mlet count
    sees them too (the Wave-175 "a random draw can share the class"
    lesson).

  - Every ``peaceful=0`` row keeps the dat's explicit field (C's table
    form: an explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson; the
    fire-giant species is peace-incapable, so the mutation is expected
    to be masked -- the Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Val-loca.lua's map fragment -- 40 wide, 13 tall, no padding.
_MAP_ROWS = (
    "PPPPxxxx                      xxxxPPPPPx",
    "PLPxxx                          xPPLLLPP",
    "PPP    .......................    PPPLLP",
    "xx   ............................   PPPP",
    "x  ...............................  xxxx",
    "  .................................   xx",
    "....................................   x",
    "  ...................................".ljust(40),
    "x  ..................................  x",
    "xx   ..............................   PP",
    "xPPP  ..........................     PLP",
    "xPLLP                             xxPLLP",
    "xPPPPxx                         xxxxPPPP",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

_OBJECTS = 15
_FIRE_TRAPS = 4
_RANDOM_TRAPS = 2
_FIRE_ANTS = 17
_FIRE_GIANTS = 7


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="I",
        smoothed=True,
        joined=False,
        lit=1,
        walled=False,
    )
    D.map_(des, _MAP)


@register("Val-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Val-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls (Wave 185: the port used
    # to drop it -- and to run the mines init twice through _shape).
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "hardfloor", "icedpools", "noflip")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="I",
        smoothed=True,
        joined=False,
        lit=1,
        walled=False,
    )

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 39, 12), "lit")
    # Stairs
    D.stair(des, dir="up", x=48, y=14)
    D.stair(des, dir="down", x=20, y=6)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 39, 12))
    # Objects
    for _ in range(_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_FIRE_TRAPS):
        D.trap(des, type="fire")
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    for _ in range(_FIRE_ANTS):
        D.monster(des, id="fire ant")
    D.monster(des, class_="a")
    D.monster(des, class_="H", peaceful=0)
    for _ in range(_FIRE_GIANTS):
        # the dat's explicit peaceful=0 is MASKED on these rows (the
        # Wave-171 / 177 lesson): the fire giant is peace-incapable,
        # so dropping the field changes nothing observable.
        D.monster(des, id="fire giant", peaceful=0)
    D.monster(des, class_="H", peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
