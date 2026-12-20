"""``dat/Rog-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Rogue's quest LOCATE level: the solidfill shell (the FIRST init --
the only one; the Rogue's -loca / -goal files are the SINGLE-init
contrast to the double-init -loca of most roles), the 76x21 fragment
(the Rogue's own city map), the lit whole-fragment area, the up /
down stairs (the random-coordinate arm), the whole-fragment
non_diggable wall, the coordinate-pinned cursed teleport scroll + the
fourteen random objects, the six random traps, and the seventeen
leprechaun + 'l' (LEPRECHAUN class) + seven guardian naga + three 'N'
(NAGA class) + five chameleon crowd, every row with the dat's
explicit ``peaceful=0``.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- NO
    second (mines) init, so the solidfill IS the observable shape (the
    Pri-strt / Mon-loca contrast: Mon-loca carries the double init).

  - The fragment is 76 wide, 21 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Rog-loca``); the
    module name drops the hyphen (the soko rule): rogloca.

  - The 1-char ``{class = "l"}`` / ``{class = "N"}`` rows are the
    CLASS-glyph form: 'l' is the LEPRECHAUN class and 'N' the NAGA
    class in the port's DEFCHARS (the Wave-168 class-glyph lesson --
    pin through the mlet counts).

  - ``des.object()``'s bare random-object rows draw through the
    seeded rng; the one pinned scroll carries ``buc="cursed"`` /
    ``spe=0`` (the C fields).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Rog-loca.lua's map fragment -- 76 wide, 21 tall, no padding.
_MAP_ROWS = (
    "             ----------------------------------------------------   --------",
    "           ---.................................................-    --.....|",
    "         ---...--------........-------.......................---     ---...|",
    "       ---.....-      ---......-     ---..................----         --.--",
    "     ---.....----       --------       --..................--         --..| ",
    "   ---...-----                       ----.----.....----.....---      --..|| ",
    "----..----                       -----..---  |...---  |.......---   --...| ",
    "|...---                       ----....---    |.---    |.........-- --...|| ",
    "|...-                      ----.....---     ----      |..........---....|  ",
    "|...----                ----......---       |         |...|.......-....||  ",
    "|......-----          ---.........-         |     -----...|............|   ",
    "|..........-----   ----...........---       -------......||...........||   ",
    "|..............-----................---     |............|||..........|    ",
    "|------...............................---   |...........|| |.........||    ",
    "|.....|..............------.............-----..........||  ||........|     ",
    "|.....|.............--    ---.........................||    |.......||     ",
    "|.....|.............-       ---.....................--|     ||......|      ",
    "|-S----------.......----      --.................----        |.....||      ",
    "|...........|..........--------..............-----           ||....|       ",
    "|...........|............................-----                |....|       ",
    "------------------------------------------                    ------       ",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the four pinned + fourteen random objects; six random traps.
_RANDOM_OBJECTS = 14
_RANDOM_TRAPS = 6

# C: the monster crowd, in the Lua's order: seventeen leprechauns,
# one 'l' (LEPRECHAUN class) row, seven guardian nagas, three 'N'
# (NAGA class) rows, five chameleons.
_LEPRECHAUNS = 17
_LEPRECHAUN_CLASS_ROWS = 1
_GUARDIAN_NAGAS = 7
_NAGA_CLASS_ROWS = 3
_CHAMELEONS = 5


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Rog-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Rog-loca.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 20), "lit")
    # Stairs
    D.stair(des, dir="up")
    D.stair(des, dir="down")
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 20))
    # Objects
    D.object_(des, id="scroll of teleportation", x=11, y=18, buc="cursed", spe=0)
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    for _ in range(_LEPRECHAUNS):
        D.monster(des, id="leprechaun", peaceful=0)
    D.monster(des, id="l", peaceful=0)
    for _ in range(_GUARDIAN_NAGAS):
        D.monster(des, id="guardian naga", peaceful=0)
    for _ in range(_NAGA_CLASS_ROWS):
        D.monster(des, id="N", peaceful=0)
    for _ in range(_CHAMELEONS):
        D.monster(des, id="chameleon", peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
