"""``dat/Arc-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Archeologist's quest START level: the solidfill shell plus the
76x20 fragment, the sixteen lit / unlit regions, the down stair, the
branch levregion, the twelve doors, Lord Carnarvon (with his fedora and
bullwhip through the inventory callback), his treasure chest, the eight
student guards, the two watchmen, the three moat eels, the
whole-fragment non_diggable wall, the six random traps, and the twelve
siege rows (the 'S' / 'M' class glyphs at pinned coordinates).

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  The string form CENTRES it: xstart = 2 + ((78 - 2
    - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3; ystart = 2 +
    ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR DIVISION of a
    negative -- 1 is ODD, no bump; the valley / sanctum / Hea-strt
    shape).  The final origin is (3, 1) -- MEASURED.  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Arc-strt``): C builds
    the level name from ``gu.urole.filecode`` ("Arc") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): arcstrt.

  - Lord Carnarvon (PM_LORD_CARNARVON) is OUTSIDE the port's
    player-type raise range (archeologist..wizard -- des.py 2613), so
    the quest leaders go through plain ``des.monster`` (C: a quest
    leader is a mons[] entry, NOT an mk_mplayer).  The student guard
    ("student" -- PM_STUDENT) and the watchmen (PM_WATCHMAN) are the
    same: plain mons[] rows, NOT player types (the Hea-strt note).
    The inventory callback is a plain Python callable taking the
    monster (the port's des.monster ``inventory=`` arm, des.py
    2522-2541); C's des.object inside it lands on the carrying monster
    (the port's ``invent_carrying_monster``).

  - The 1-char ``des.monster("S", x, y)`` / ``des.monster("M", x, y)``
    siege rows are the CLASS glyph form (the Wave-163 arm): 'S' is the
    SNAKE class and 'M' the MUMMY class (C's def_monsyms, monst_defs.py
    176-237) -- NOT the spider / the "S" the dat-file reader expects.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Arc-strt.lua's map fragment -- 76 wide, 20 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = r"""............................................................................
............................................................................
............................................................................
............................................................................
....................}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}.................
....................}-------------------------------------}.................
....................}|..S......+.................+.......|}.................
....................}-S---------------+----------|.......|}.................
....................}|.|...............|.......+.|.......|}.................
....................}|.|...............---------.---------}.................
....................}|.S.\.............+.................+..................
....................}|.|...............---------.---------}.................
....................}|.|...............|.......+.|.......|}.................
....................}-S---------------+----------|.......|}.................
....................}|..S......+.................+.......|}.................
....................}-------------------------------------}.................
....................}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}.................
............................................................................
............................................................................
............................................................................
"""

# C: the sixteen region rows, in the Lua's order (the first is the
# whole-fragment lit area, the rest are the selection.area(x1,y1,x2,y2)
# pair form).
_REGIONS = (
    (0, 0, 75, 19, "lit"),
    (22, 6, 23, 6, "unlit"),
    (25, 6, 30, 6, "unlit"),
    (32, 6, 48, 6, "unlit"),
    (50, 6, 56, 8, "lit"),
    (40, 8, 46, 8, "unlit"),
    (22, 8, 22, 12, "unlit"),
    (24, 8, 38, 12, "unlit"),
    (48, 8, 48, 8, "lit"),
    (40, 10, 56, 10, "lit"),
    (48, 12, 48, 12, "lit"),
    (40, 12, 46, 12, "unlit"),
    (50, 12, 56, 14, "lit"),
    (22, 14, 23, 14, "unlit"),
    (25, 14, 30, 14, "unlit"),
    (32, 14, 48, 14, "unlit"),
)

# C: the twelve doors, in the Lua's order.
_DOORS = (
    ("closed", 22, 7),
    ("closed", 38, 7),
    ("locked", 47, 8),
    ("locked", 23, 10),
    ("locked", 39, 10),
    ("locked", 57, 10),
    ("locked", 47, 12),
    ("closed", 22, 13),
    ("closed", 38, 13),
    ("locked", 24, 14),
    ("closed", 31, 14),
    ("locked", 49, 14),
)

# C: the eight student guards for the audience chamber, in the Lua's
# order.
_STUDENTS = (
    (26, 9),
    (27, 9),
    (28, 9),
    (26, 10),
    (28, 10),
    (26, 11),
    (27, 11),
    (28, 11),
)

# C: the two city-watch guards in the antechambers.
_WATCHMEN = ((50, 6), (50, 14))

# C: the three giant eels in the moat.
_EELS = ((20, 10), (45, 4), (33, 16))

# C: the siege rows -- the 'S' (SNAKE) / 'M' (MUMMY) class glyphs at
# pinned coordinates, in the Lua's order.
_SIEGE = (
    ("S", 60, 9),
    ("M", 60, 10),
    ("S", 60, 11),
    ("S", 60, 12),
    ("M", 60, 13),
    ("S", 61, 10),
    ("S", 61, 11),
    ("S", 61, 12),
    ("S", 30, 3),
    ("M", 20, 17),
    ("S", 67, 2),
    ("S", 10, 19),
)


@register("Arc-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Arc-strt.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")
    D.map_(des, _MAP)

    # Dungeon Description
    for x1, y1, x2, y2, lit in _REGIONS:
        D.region(des, _area(des, x1, y1, x2, y2), lit)
    # Stairs
    D.stair(des, dir="down", x=55, y=7)
    # Portal arrival point
    D.levregion(des, type="branch", region=(63, 6, 63, 6))
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Lord Carnarvon

    def _carnarvon_inventory(_mon):
        D.object_(des, id="fedora", spe=5)
        D.object_(des, id="bullwhip", spe=4)

    D.monster(des, id="Lord Carnarvon", coord=(25, 10), inventory=_carnarvon_inventory)
    # The treasure of Lord Carnarvon
    D.object_(des, id="chest", x=25, y=10)
    # student guards for the audience chamber
    for x, y in _STUDENTS:
        D.monster(des, id="student", x=x, y=y)
    # city watch guards in the antechambers
    for x, y in _WATCHMEN:
        D.monster(des, id="watchman", x=x, y=y)
    # Eels in the moat
    for x, y in _EELS:
        D.monster(des, id="giant eel", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Random traps
    for _ in range(6):
        D.trap(des)
    # Monsters on siege duty.
    for cls, x, y in _SIEGE:
        D.monster(des, id=cls, x=x, y=y)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
