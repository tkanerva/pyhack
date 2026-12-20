"""``dat/Sam-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Samurai's quest GOAL level: the single solidfill init, the 52x20
SPACE-PADDED fragment (the concentric rings of the Imperial Palace --
the source keeps the rows RSTRIPPED and re-pads them with
``ljust(52)``, the Arc-goal / Bar-goal shape, so the fragment's width
-- and its centred origin -- stay the dat's), the unlit whole-fragment
region, the ``math.random``-picked up stair (the two-square ``place``
table -- the nhlib ``math.random(a,b)`` shim), the four closed doors,
the three ``math.random``-picked ring-wall holes (``des.terrain``),
the whole-fragment non_diggable wall, the Tsurugi of Muramasa (a
blessed +0 tsurugi; the ``name=`` is C's oname -- the standing named
skip) + the fourteen random objects, the three pinned bear traps + the
six random traps and the crowd: Ashikaga Takauji on the sword's
square, five ``peaceful=0`` samurai + five ``peaceful=0`` ninjas (BOTH
PLAYER-TYPE rows -- the ``mk_mplayer`` arm), four wolves, two ``d``
class rows and nine stalkers.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- NO
    second (mines) init, so the solidfill IS the observable shape (the
    Rogue-goal shape).

  - The fragment is 52 wide, 20 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  The FIRST row is all spaces -- it IS the
    fragment's height (the Wave-169 lesson), so it stays as an empty
    string that ``ljust(52)`` re-pads.  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 52) // 2) = 2 + 12 = 14 -> EVEN -> the
    Wave-158 odd-bump -> 15; ystart = 2 + ((20 - 2 - 20) // 2) = 2 +
    (-1) = 1 (PYTHON FLOOR DIVISION of a negative -- the Wave-167
    lesson) -> ODD -> no bump: the MEASURED origin is (15, 1).  Every
    Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Sam-goal``); the
    module name drops the hyphen (the soko rule): samgoal.

  - ``math.random(1, #place)`` is the nhlib shim: ``rn2(#place) + 1``
    -- the port's ``randint(0, n - 1)`` (the Wave-176 lesson).  The
    four picks (the stair + the three holes) draw in the Lua's order.

  - The Tsurugi's ``name="The Tsurugi of Muramasa"`` is C's oname --
    the standing named skip; the type / spe / BUC are the observable.

  - The ``des.monster("d")`` rows are the 1-char class-glyph form
    (``class_=`` through mkclass): 'd' is the DOG class in the port's
    DEFCHARS (S_DOG -- NOT the Dragon class; the Wave-168 class-glyph
    lesson).  The seeded draws land on jackals (DOG-class species).

  - The ``{id = "samurai", peaceful=0}`` / ``{id = "ninja",
    peaceful=0}`` rows ARE inside the player-type range (PM_SAMURAI /
    PM_NINJA), so C's create_monster mk_mplayer arm runs for them
    (sp_lev.c 1985-1986, the Wave-173 port).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from ..types import TerrainType
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Sam-goal.lua's map fragment -- 52 wide, 20 tall, every row
# SPACE-PADDED to 52 (the dat's own padding).  The source keeps the
# rows RSTRIPPED and re-pads them with ljust(52): the source stays
# free of trailing whitespace, the wid intact.  The first row is all
# spaces -- it IS the fragment's height (the Wave-169 lesson).
_MAP_ROWS = (
    "",
    "           .......................           ",
    "       ......-------------------......       ",
    "    ......----.................----......    ",
    "   ....----.....-------------.....----....   ",
    "  ....--.....----...........----.....--....  ",
    "  ...||....---....---------....---....||...  ",
    "  ...|....--....---.......---....--....|...  ",
    " ....|...||...---...--+--...---...||...|.... ",
    " ....|...|....|....|-...-|....|....|...|.... ",
    " ....|...|....|....+.....+....|....|...|.... ",
    " ....|...|....|....|-...-|....|....|...|.... ",
    " ....|...||...---...--+--...---...||...|.... ",
    "  ...|....--....---.......---....--....|...  ",
    "  ...||....---....---------....---....||...  ",
    "  ....--.....----...........----.....--....  ",
    "   ....----.....-------------.....----....   ",
    "    ......----.................----......    ",
    "       ......-------------------......       ",
    "           .......................           ",
)

_MAP = "\n".join(r.ljust(52) for r in _MAP_ROWS) + "\n"

# C: the four closed doors, in the Lua's order.
_DOORS: Tuple[Tuple[int, int], ...] = (
    (19, 10),
    (22, 8),
    (22, 12),
    (25, 10),
)

# C: the three ring-wall hole tables, in the Lua's order.
_HOLES: Tuple[Tuple[Tuple[int, int], ...], ...] = (
    ((22, 14), (30, 10), (22, 6), (14, 10)),
    ((22, 4), (35, 10), (22, 16), (9, 10)),
    ((22, 2), (22, 18)),
)

# C: the three pinned bear traps, in the Lua's order.
_PINNED_TRAPS: Tuple[Tuple[int, int], ...] = (
    (22, 9),
    (24, 10),
    (22, 11),
)

_RANDOM_OBJECTS = 14
_RANDOM_TRAPS = 6

_SAMURAI_ROWS = 5
_NINJA_ROWS = 5
_WOLVES = 4
_D_CLASS_ROWS = 2
_STALKERS = 9


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Sam-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Sam-goal.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel", "noteleport")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 44, 19), "unlit")
    # Doors
    for x, y in _DOORS:
        D.door(des, state="closed", x=x, y=y)
    # Stairs
    place = ((2, 11), (42, 9))
    D.stair(des, dir="up", coord=place[_rand_idx(des, len(place))])

    # Holes in the concentric ring walls
    for table in _HOLES:
        x, y = table[_rand_idx(des, len(table))]
        D.terrain(des, x, y, TerrainType.ROOM)

    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 44, 19))
    # Objects
    # C's oname ("The Tsurugi of Muramasa") is the standing named skip
    # -- the type / spe / BUC are the observable.
    D.object_(
        des,
        id="tsurugi",
        x=22,
        y=10,
        buc="blessed",
        spe=0,
        name="The Tsurugi of Muramasa",
    )
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    #
    for x, y in _PINNED_TRAPS:
        D.trap(des, type="board", x=x, y=y)
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Ashikaga Takauji", x=22, y=10)
    for _ in range(_SAMURAI_ROWS):
        D.monster(des, id="samurai", peaceful=0)
    for _ in range(_NINJA_ROWS):
        D.monster(des, id="ninja", peaceful=0)
    for _ in range(_WOLVES):
        D.monster(des, id="wolf")
    for _ in range(_D_CLASS_ROWS):
        D.monster(des, class_="d")
    for _ in range(_STALKERS):
        D.monster(des, id="stalker")


def _rand_idx(des: "Des", n: int) -> int:
    """C: ``math.random(1, n)`` -- the nhlib shim's ``nh.random(1,
    n + 1 - 1)`` = ``nh_random(1, n)`` = ``rn2(n) + 1`` -> the port's
    0-based adapter: ``randint(0, n - 1)`` (a 1-based caller is fed
    the 1-based value; the house rule)."""
    return des.rng.randint(0, n - 1)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
