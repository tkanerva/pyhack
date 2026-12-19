"""``dat/Arc-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Archeologist's quest LOCATE level: the solidfill shell plus the
76x20 fragment, the fourteen region rows (the whole-fragment lit area,
three temples, four irregular ordinary rooms, the lit / unlit bands),
the sixteen doors, the up / down stairs, the three unattended altars
(the align[1..3] table), the whole-fragment non_diggable wall, the
fifteen random objects, the four "X marks the spot." engravings, the
twenty-three traps, and the twenty-seven monster rows.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  The string form CENTRES it: xstart = 2 + ((78 - 2
    - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3; ystart = 2 +
    ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR DIVISION of a
    negative -- 1 is ODD, no bump).  The final origin is (3, 1) --
    MEASURED.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - ``align[1]`` / ``align[2]`` / ``align[3]`` are nhlib.lua 24-25's
    SHUFFLED {"law","neutral","chaos"} list.  C shuffles it ONCE per
    Lua state (nhl_init, nhlua.c 2354-2357 -- BEFORE the program runs),
    so C's assignment is not reproducible from the game seed; the
    port's stand-in is the unshuffled tuple (the minetn2 ``_ALIGN1``
    divergence -- the three altars still get the three distinct
    alignments, only C's shuffle order is lost).

  - The four ``des.region({..., irregular=1})`` calls are C's
    flood_fill_rm arm (the port's region irregular branch) -- the room
    is the flood's bounding box, as in C.

  - The four engravings carry NO coordinate: C packs a random
    coordinate (SP_COORD_PACK_RANDOM) and runs it through
    get_location_coord(DRY) -- the port's engraving (-1, -1) arm.

  - The 1-char ``des.monster("S")`` / ``des.monster("M")`` rows are the
    CLASS glyph form (the Wave-163 arm): 'S' is the SNAKE class and 'M'
    the MUMMY class (C's def_monsyms, monst_defs.py 176-237).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Arc-loca.lua's map fragment -- 76 wide, 20 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """............................................................................
............................................................................
............................................................................
........................-------------------------------.....................
........................|....|.S......................|.....................
........................|....|.|.|+------------------.|.....................
........................|....|.|.|.|.........|......|.|.....................
........................|....|.|.|.|.........|......|.|.....................
........................|---+-.|.|.|..---....+......|.|.....................
........................|....|.|.|.---|.|....|......|.|.....................
........................|....S.|.|.+..S.|--S-----S--|.|.....................
........................|....|.|.|.---|.|....|......+.|.....................
........................|---+-.|.|.|..---....|.------.|.....................
........................|....|.|.|.|.........|.|....+.|.....................
........................|....|.|.|.|.........|+|....|-|.....................
........................|....|.|.|------------+------.S.....................
........................|....|.S......................|.....................
........................-------------------------------.....................
............................................................................
............................................................................
"""

# C: the fourteen region rows, in the Lua's order.  The "area" rows are
# the selection.area(x1,y1,x2,y2) pair form (the lit / unlit argument);
# the "table" rows are the region= table (lit, type, filled, irregular).
_REGIONS: Tuple[Tuple[Any, ...], ...] = (
    ("area", 0, 0, 75, 19, "lit"),
    ("table", 25, 4, 28, 7, 1, "temple", 2, False),
    ("table", 25, 9, 28, 11, 0, "temple", 2, False),
    ("table", 25, 13, 28, 16, 1, "temple", 2, False),
    ("area", 30, 4, 30, 16, "lit"),
    ("area", 32, 4, 32, 16, "unlit"),
    ("table", 33, 4, 53, 4, 0, "ordinary", 0, True),
    ("area", 36, 10, 37, 10, "unlit"),
    ("area", 39, 9, 39, 11, "unlit"),
    ("table", 36, 6, 42, 8, 0, "ordinary", 0, True),
    ("table", 36, 12, 42, 14, 0, "ordinary", 0, True),
    ("area", 46, 6, 51, 9, "unlit"),
    ("table", 46, 11, 49, 11, 0, "ordinary", 0, True),
    ("area", 48, 13, 51, 14, "unlit"),
)

# C: the sixteen doors, in the Lua's order.
_DOORS = (
    ("closed", 31, 4),
    ("closed", 28, 8),
    ("locked", 29, 10),
    ("closed", 28, 12),
    ("closed", 31, 16),
    ("locked", 34, 5),
    ("locked", 35, 10),
    ("locked", 38, 10),
    ("closed", 43, 10),
    ("closed", 45, 8),
    ("locked", 46, 14),
    ("locked", 46, 15),
    ("locked", 49, 10),
    ("locked", 52, 11),
    ("closed", 52, 13),
    ("closed", 54, 15),
)

# C: nhlib.lua 24-25's ``align`` -- the SHUFFLED {"law","neutral",
# "chaos"} list.  C's per-run shuffle is not reproducible from the
# seed, so the port's stand-in is a fixed tuple (the minetn2 _ALIGN1
# divergence; all three altars still get the three alignments).
_ALIGNS = ("law", "neutral", "chaos")

# C: the three unattended altars -- (x, y, align index), in the Lua's
# order.
_ALTARS = ((26, 5, 0), (26, 10, 1), (26, 15, 2))

# C: the twenty-three trap rows, in the Lua's order (None = no
# coordinate: C's random-location arm).
_TRAPS: Tuple[Tuple[str, Optional[int], Optional[int]], ...] = (
    ("spiked pit", 24, 2),
    ("spiked pit", 37, 0),
    ("spiked pit", 23, 5),
    ("spiked pit", 26, 19),
    ("spiked pit", 55, 10),
    ("spiked pit", 55, 8),
    ("pit", 51, 1),
    ("pit", 23, 18),
    ("pit", 31, 18),
    ("pit", 48, 19),
    ("pit", 55, 15),
    ("magic", 60, 4),
    ("statue", 72, 7),
    ("statue", None, None),
    ("statue", None, None),
    ("anti magic", 64, 12),
    ("sleep gas", None, None),
    ("sleep gas", None, None),
    ("dart", None, None),
    ("dart", None, None),
    ("dart", None, None),
    ("rolling boulder", 32, 10),
    ("rolling boulder", 40, 16),
)

# C: the monster rows, in the Lua's order (the eighteen 'S' class
# rows, the 'M', the seven human mummies, the 'M').
_MONSTERS = (
    ("S", 18),
    ("M", 1),
    ("human mummy", 7),
    ("M", 1),
)

_ENGRAVING_TEXT = "X marks the spot."


@register("Arc-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Arc-loca.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "hardfloor")

    D.map_(des, _MAP)

    # Dungeon Description
    for row in _REGIONS:
        x1, y1, x2, y2 = row[1], row[2], row[3], row[4]
        if row[0] == "area":
            D.region(des, _area(des, x1, y1, x2, y2), row[5])
        else:
            D.region(
                des,
                region=(x1, y1, x2, y2),
                lit=row[5],
                type=row[6],
                filled=row[7],
                irregular=row[8],
            )
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Stairs
    D.stair(des, dir="up", x=3, y=17)
    D.stair(des, dir="down", x=39, y=10)
    # Altars - three types.  All are unattended.
    for x, y, n in _ALTARS:
        D.altar(des, x=x, y=y, align=_ALIGNS[n], type="altar")
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Objects
    for _ in range(15):
        D.object_(des)
    # Treasure?
    for _ in range(4):
        D.engraving(des, type="engrave", text=_ENGRAVING_TEXT)
    # Random traps
    for ttype, tx, ty in _TRAPS:
        if tx is None:
            D.trap(des, type=ttype)
        else:
            D.trap(des, type=ttype, x=tx, y=ty)
    # Random monsters.
    for ident, n in _MONSTERS:
        for _ in range(n):
            D.monster(des, id=ident)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
