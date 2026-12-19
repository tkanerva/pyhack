"""``dat/minend-2.lua`` hand-ported (PLAN-SPLEV.md §6 row 6, option D).

Mine end level variant 2 -- "Gnome King's Wine Cellar": a solidfill
shell plus the 75x18 fragment, four ``percent(50)`` terrain-gate blocks
(the wine-cellar wall breaches), the central teleport_region (the
uncontrolled-arrival guard), the fountain + the unlit/lit region
sandwich, the two locked secret doors, the explicit up stair, the six
non_diggable wall runs, the Trespassers engravings, the booze cellar,
the treasure chamber (with its achievement luckstone), the scattered
gems, the traps and the gnome court (the same crowd as minend-1).

Lua -> Python notes:

  - The fragment is 75 wide, 18 tall; the string form CENTRES it.  The
    origin is MEASURED (the Wave-161 rule): xstart = 2 +
    ((x_maze_max - 2 - 75) // 2) = 2 -> EVEN -> the odd-bump -> 3;
    ystart = 2 + ((20 - 2 - 18) // 2) = 2 -> EVEN -> 3 (no overflow:
    3 + 18 = 21).  Every Lua coordinate is FRAGMENT-RELATIVE (C's
    get_location adds the frame -- the minetn-1 TRAP 1 rule); the port's
    des layer's ``x=`` / ``y=`` kwargs do the same.

  - The ``des.teleport_region({region=..., region_islev=1})`` region IS
    level coordinates (C: no get_location conversion on the region with
    region_islev) -- the port passes ``region_islev=1`` the same way
    (the minetn-1 levregion note).

  - ``des.object("!", x, y)`` is the 1-char CLASS form ("!" is
    POTION_SYM -- a random potion; lspo_object 3598-3600).

  - ``percent(50)`` is nhlib's (the minetn-2 shim, imported).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register
from .minetn2 import _percent

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/minend-2.lua's map fragment -- 75 wide, 18 tall.  NO leading
# newline (the Wave-156 rule); the trailing spaces are STONE.
_MAP = """---------------------------------------------------------------------------
|...................................................|                     |
|.|---------S--.--|...|--------------------------|..|                     |
|.||---|   |.||-| |...|..........................|..|                     |
|.||...| |-|.|.|---...|.............................|                ..   |
|.||...|-|.....|....|-|..........................|..|.               ..   |
|.||.....|-S|..|....|............................|..|..                   |
|.||--|..|..|..|-|..|----------------------------|..|-.                   |
|.|   |..|..|....|..................................|...                  |
|.|   |..|..|----|..-----------------------------|..|....                 |
|.|---|..|--|.......|----------------------------|..|.....                |
|...........|----.--|......................|     |..|.......              |
|-----------|...|.| |------------------|.|.|-----|..|.....|..             |
|-----------|.{.|.|--------------------|.|..........|.....|....           |
|...............|.S......................|-------------..-----...         |
|.--------------|.|--------------------|.|.........................       |
|.................|                    |.....................|........    |
---------------------------------------------------------------------------
"""

# C: the gnome court's fixed names, in the Lua's order (the "h" tail is
# the 1-char class glyph -- S_HUMANOID).  Same crowd as minend-1.
_COURT = (
    ("gnome king", 1),
    ("gnome lord", 3),
    ("gnomish wizard", 2),
    ("gnome", 9),
    ("hobbit", 2),
    ("dwarf", 3),
)


@register("minend-2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minend-2.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel")

    D.map_(des, _MAP)

    if _percent(des, 50):
        D.terrain(des, x=55, y=14, typ="-")
        D.terrain(des, x=56, y=14, typ="-")
        D.terrain(des, x=61, y=15, typ="|")
        D.terrain(des, x=52, y=5, typ="S")
        D.door(des, state="locked", x=52, y=5)
    if _percent(des, 50):
        D.terrain(des, x=18, y=1, typ="|")
        D.terrain(des, _area(des, 7, 12, 8, 13), ".")
    if _percent(des, 50):
        D.terrain(des, x=49, y=4, typ="|")
        D.terrain(des, x=21, y=5, typ=".")
    if _percent(des, 50):
        if _percent(des, 50):
            D.terrain(des, x=22, y=1, typ="|")
        else:
            D.terrain(des, x=50, y=7, typ="-")
            D.terrain(des, x=51, y=7, typ="-")

    # uncontrolled arrival (via trap door, level teleport) will be in
    # the central portion of level (the C comment); the region IS level
    # coordinates (region_islev=1 -- C converts neither corner).
    D.teleport_region(des, region=(23, 3, 48, 16), region_islev=1)

    # Dungeon Description
    D.feature(des, type="fountain", x=14, y=13)
    D.region(des, _area(des, 23, 3, 48, 6), "lit")
    D.region(des, _area(des, 21, 6, 22, 6), "lit")
    D.region(des, _area(des, 14, 4, 14, 4), "unlit")
    D.region(des, _area(des, 10, 5, 14, 8), "unlit")
    D.region(des, _area(des, 10, 9, 11, 9), "unlit")
    D.region(des, _area(des, 15, 8, 16, 8), "unlit")

    # Secret doors
    D.door(des, state="locked", x=12, y=2)
    D.door(des, state="locked", x=11, y=6)

    # Stairs
    D.stair(des, dir="up", x=36, y=4)

    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 52, 17))
    D.non_diggable(des, _area(des, 53, 0, 74, 0))
    D.non_diggable(des, _area(des, 53, 17, 74, 17))
    D.non_diggable(des, _area(des, 74, 1, 74, 16))
    D.non_diggable(des, _area(des, 53, 7, 55, 7))
    D.non_diggable(des, _area(des, 53, 14, 61, 14))

    # The Gnome King's wine cellar.  The Trespassers sign is a
    # long-running joke (the C comment).
    D.engraving(
        des,
        x=12,
        y=3,
        type="engrave",
        text="You are now entering the Gnome King's wine cellar.",
    )
    D.engraving(des, x=12, y=4, type="engrave", text="Trespassers will be persecuted!")
    D.object_(des, id="potion of booze", x=10, y=7)
    D.object_(des, id="potion of booze", x=10, y=7)
    D.object_(des, class_="!", x=10, y=7)
    D.object_(des, id="potion of booze", x=10, y=8)
    D.object_(des, id="potion of booze", x=10, y=8)
    D.object_(des, class_="!", x=10, y=8)
    D.object_(des, id="potion of booze", x=10, y=9)
    D.object_(des, id="potion of booze", x=10, y=9)
    D.object_(des, id="potion of object detection", x=10, y=9)

    # Objects -- The Treasure chamber...
    D.object_(des, id="diamond", x=69, y=4)
    D.object_(des, class_="*", x=69, y=4)
    D.object_(des, id="diamond", x=69, y=4)
    D.object_(des, class_="*", x=69, y=4)
    D.object_(des, id="emerald", x=70, y=4)
    D.object_(des, class_="*", x=70, y=4)
    D.object_(des, id="emerald", x=70, y=4)
    D.object_(des, class_="*", x=70, y=4)
    D.object_(des, id="emerald", x=69, y=5)
    D.object_(des, class_="*", x=69, y=5)
    D.object_(des, id="ruby", x=69, y=5)
    D.object_(des, class_="*", x=69, y=5)
    D.object_(des, id="ruby", x=70, y=5)
    D.object_(des, id="amethyst", x=70, y=5)
    D.object_(des, class_="*", x=70, y=5)
    D.object_(des, id="amethyst", x=70, y=5)
    D.object_(des, id="luckstone", x=70, y=5, buc="not-cursed", achievement=1)

    # Scattered gems...
    for _i in range(7):
        D.object_(des, class_="*")
    D.object_(des, class_="(")
    D.object_(des, class_="(")
    for _i in range(3):
        D.object_(des)

    # Random traps
    for _i in range(6):
        D.trap(des)

    # Random monsters.
    for name, n in _COURT:
        for _i in range(n):
            D.monster(des, id=name)
    D.monster(des, id="h")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
