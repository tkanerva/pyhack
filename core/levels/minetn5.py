"""``dat/minetn-5.lua`` hand-ported (PLAN-SPLEV.md §6 row 5, option D).

Minetown variant 5 by Kelly Bailey -- "Grotto Town": a solidfill shell
plus a 75x21 fragment over the MINES-style cavern, five gated terrain
tweaks (the ``selection.line`` / ``area`` blocks), the explicit stairs
and fountains, the unlit-then-lit region sandwich, the monster crowd,
and the REGION-FORM shops (``des.region({type=..., filled=1})`` -- the
Wave-160 stocking tail is their real test), the gnome homes and the
temple.

Lua -> Python notes:

  - The fragment is 75 wide, 21 tall; the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 75) // 2) = 2 -> EVEN -> the odd-bump ->
    3; ystart = 2 + ((20 - 2 - 21) // 2) = 0 -> EVEN -> bump -> 1 ->
    the overflow arm (1 + 21 > 21, 6237-6248: ystart += -2 -> -1) ->
    the ysize == map.height clamp -> 0.  The fragment covers the FULL
    height, so the Lua's y-coordinates are ABSOLUTE ALREADY (C's
    get_location adds gy.ystart = 0) while the x-coordinates are
    fragment-relative (xstart 3).  The port's ``_abs`` adapter does the
    same through the frame -- the minetn-1 TRAP 1 rule.
  - ``selection.line`` / ``area`` / the bare ``{46,13}`` coord all go
    through get_location_coord in C (nhlsel.c 540-543, 569-572); the
    port's Selection methods are absolute, so the corners are
    converted here (the minetn-1 adapters).
  - The region-form shops carry ``filled=1`` -- C's lspo_region writes
    the room into svr.rooms with needfill, and the end-of-level
    fill_special_room tail (Wave 160) stocks it.
  - ``des.stair("up", 01,01)`` is the explicit-coordinate arm
    (l_create_stairway, force=TRUE).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register
from .minetn2 import _ALIGN1, _monkfoodshop, _percent

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/minetn-5.lua's map fragment -- 75 wide, 21 tall (the trailing
# spaces are STONE).  NO leading newline (the Wave-156 rule).
_MAP = """-----         ---------
|...---  ------.......--    -------                       ---------------
|.....----.........--..|    |.....|          -------      |.............|
--..-....-.----------..|    |.....|          |.....|     --+---+--.----+-
 --.--.....----     ----    |.....|  ------  --....----  |..-...--.-.+..|
  ---.........----  -----   ---+---  |..+.|   ---..-..----..---+-..---..|
    ----.-....|..----...--    |.|    |..|.|    ---+-.....-+--........--+-
       -----..|....-.....---- |.|    |..|.------......--................|
    ------ |..|.............---.--   ----.+..|-.......--..--------+--..--
    |....| --......---...........-----  |.|..|-...{....---|.........|..--
    |....|  |........-...-...........----.|..|--.......|  |.........|...|
    ---+--------....-------...---......--.-------....---- -----------...|
 ------.---...--...--..-..--...-..---...|.--..-...-....------- |.......--
 |..|-.........-..---..-..---.....--....|........---...-|....| |.-------
 |..+...............-+---+-----..--..........--....--...+....| |.|...S.
-----.....{....----...............-...........--...-...-|....| |.|...|
|..............-- --+--.---------.........--..-........------- |.--+-------
-+-----.........| |...|.|....|  --.......------...|....---------.....|....|
|...| --..------- |...|.+....|   ---...---    --..|...--......-...{..+..-+|
|...|  ----       ------|....|     -----       -----.....----........|..|.|
-----                   ------                     -------  ---------------
"""


@register("minetn-5")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minetn-5.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel")

    D.map_(des, _MAP)

    # the five gated terrain tweaks (the Lua's percent ladder)
    if _percent(des, 75):
        if _percent(des, 50):
            D.terrain(des, _line(des, 25, 8, 25, 9), "|")
        else:
            D.terrain(des, _line(des, 16, 13, 17, 13), "-")
    if _percent(des, 75):
        if _percent(des, 50):
            D.terrain(des, _line(des, 36, 10, 36, 11), "|")
        else:
            D.terrain(des, _line(des, 32, 15, 33, 15), "-")
    if _percent(des, 50):
        D.terrain(des, _area(des, 21, 4, 22, 5), ".")
        D.terrain(des, _line(des, 14, 9, 14, 10), "|")
    if _percent(des, 50):
        # C: des.terrain({46,13}, "|") -- the bare {x,y} coord form
        # (lspo_terrain 5012-5019, get_coord's array arm); the port's
        # terrain takes the coord through x= / y=.
        D.terrain(des, x=46, y=13, typ="|")
        D.terrain(des, _line(des, 43, 5, 47, 5), "-")
        D.terrain(des, _line(des, 42, 6, 46, 6), ".")
        D.terrain(des, _line(des, 46, 7, 47, 7), ".")
    if _percent(des, 50):
        D.terrain(des, _area(des, 69, 11, 71, 11), "-")

    D.stair(des, dir="up", x=1, y=1)
    D.stair(des, dir="down", x=46, y=3)
    D.feature(des, type="fountain", x=50, y=9)
    D.feature(des, type="fountain", x=10, y=15)
    D.feature(des, type="fountain", x=66, y=18)

    D.region(des, _area(des, 0, 0, 74, 20), "unlit")
    D.region(des, _area(des, 9, 13, 11, 17), "lit")
    D.region(des, _area(des, 8, 14, 12, 16), "lit")
    D.region(des, _area(des, 49, 7, 51, 11), "lit")
    D.region(des, _area(des, 48, 8, 52, 10), "lit")
    D.region(des, _area(des, 64, 17, 68, 19), "lit")
    D.region(des, _area(des, 37, 13, 39, 17), "lit")
    D.region(des, _area(des, 36, 14, 40, 17), "lit")
    D.region(des, _area(des, 59, 2, 72, 10), "lit")

    for _i in range(4):
        D.monster(des, id="watchman", peaceful=1)
    D.monster(des, id="watch captain", peaceful=1)
    for _i in range(6):
        D.monster(des, id="gnome")
    D.monster(des, id="gnome lord")
    D.monster(des, id="gnome lord")
    for _i in range(3):
        D.monster(des, id="dwarf")

    # The shops
    D.region(des, region=(25, 17, 28, 19), lit=1, type="candle shop", filled=1)
    D.door(des, state="closed", x=24, y=18)
    D.region(des, region=(59, 9, 67, 10), lit=1, type="shop", filled=1)
    D.door(des, state="closed", x=66, y=8)
    D.region(des, region=(57, 13, 60, 15), lit=1, type="tool shop", filled=1)
    D.door(des, state="closed", x=56, y=14)
    D.region(des, region=(5, 9, 8, 10), lit=1, type=_monkfoodshop(des), filled=1)
    D.door(des, state="closed", x=7, y=11)

    # Gnome homes
    D.door(des, state="closed", x=4, y=14)
    D.door(des, state="locked", x=1, y=17)
    D.monster(des, id="gnomish wizard", x=2, y=19)
    D.door(des, state="locked", x=20, y=16)
    D.monster(des, id="G", x=20, y=18)
    D.door(des, state="random", x=21, y=14)
    D.door(des, state="random", x=25, y=14)
    D.door(des, state="random", x=42, y=8)
    D.door(des, state="locked", x=40, y=5)
    D.monster(des, id="G", x=38, y=7)
    D.door(des, state="random", x=59, y=3)
    D.door(des, state="random", x=58, y=6)
    D.door(des, state="random", x=63, y=3)
    D.door(des, state="random", x=63, y=5)
    D.door(des, state="locked", x=71, y=3)
    D.door(des, state="locked", x=71, y=6)
    D.door(des, state="closed", x=69, y=4)
    D.door(des, state="closed", x=67, y=16)
    D.monster(des, id="gnomish wizard", x=67, y=14)
    # C: des.object("=", 70, 14) -- the 1-char string form is a CLASS
    # GLYPH (lspo_object 3598-3600: class = the char, id =
    # STRANGE_OBJECT); "=" is RING_SYM (defsym.h) -- a random ring.
    D.object_(des, class_="=", x=70, y=14)
    D.door(des, state="locked", x=69, y=18)
    D.monster(des, id="gnome lord", x=71, y=19)
    D.door(des, state="locked", x=73, y=18)
    D.object_(des, id="chest", x=73, y=19)
    D.door(des, state="locked", x=50, y=6)
    # C: des.object("(", 50, 3) -- "(" is TOOL_SYM (defsym.h): a
    # random tool (the 1-char class glyph form, 3598-3600).
    D.object_(des, class_="(", x=50, y=3)
    D.object_(des, id="statue", x=38, y=15, montype="gnome king", historic=1)

    # Temple
    D.region(des, region=(29, 2, 33, 4), lit=1, type="temple", filled=1)
    D.door(des, state="closed", x=31, y=5)
    D.altar(des, x=31, y=3, align=_ALIGN1, type="shrine")


def _abs(des: "Des", x: int, y: int) -> tuple:
    """A fragment-relative Lua coordinate to an ABSOLUTE one (C's
    get_location, 1215-1224)."""
    return cvt_to_abscoord(des.frame, x, y)


def _line(des: "Des", x1: int, y1: int, x2: int, y2: int) -> "Selection":
    """C: selection.line(x1,y1,x2,y2) -- both corners through
    get_location_coord (nhlsel.c 540-543); the port's line is absolute."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = _abs(des, x1, y1)
    ax2, ay2 = _abs(des, x2, y2)
    return Selection(w, h).line(ax1, ay1, ax2, ay2)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> "Selection":
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = _abs(des, x1, y1)
    ax2, ay2 = _abs(des, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
