"""``dat/Arc-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Archeologist's quest GOAL level: the solidfill shell plus the 76x20
fragment, the twenty-three region rows (the lit / unlit bands, the
chaos temple), the up stair, the whole-fragment non_diggable wall, the
altar of Huhetotl, the quest artefact (the Orb of Detection, a blessed
+5 crystal ball), the fourteen random objects, the six random traps +
the rolling boulder, the Minion of Huhetotl on the altar square, and
the twenty-seven monster rows.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall.  Its rows are SPACE-PADDED to the
    full 76 columns in the dat file (C's str_lines_maxlen: the wid IS
    76, not the longest stripped row) -- the port builds each row from
    an (indent, text) pair and re-pads it with ``ljust(76)``, so the
    source carries no trailing whitespace (flake8 W291) while the
    fragment is byte-identical to the dat's.  The Lua's [[...]] leading
    newline is dropped (the Wave-156 rule -- the first and last rows
    are the Lua's own all-SPACE padding rows, KEPT: they are the
    fragment's height).  The string form CENTRES it: xstart = 2 + ((78
    - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3; ystart
    = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR DIVISION of
    a negative -- 1 is ODD, no bump).  The final origin is (3, 1) --
    MEASURED.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The Minion of Huhetotl (PM_MINION_OF_HUHETOTL) is OUTSIDE the
    port's player-type raise range (archeologist..wizard -- des.py
    2613), so it goes through plain ``des.monster`` (the Hea-goal
    Cyclops shape).

  - The quest artefact's personal name (C's oname: "The Orb of
    Detection") is the standing named skip (the des.py object_
    docstring) -- the artefact's type / spe / BUC are the observable.

  - The 1-char ``des.monster("S")`` / ``des.monster("M")`` rows are the
    CLASS glyph form (the Wave-163 arm): 'S' is the SNAKE class and 'M'
    the MUMMY class (C's def_monsyms, monst_defs.py 176-237).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Arc-goal.lua's map fragment -- 76 wide, 20 tall, each row
# SPACE-PADDED to the full width in the dat file.  (indent, text) pairs
# + ljust(76): the source stays free of trailing whitespace, the
# fragment stays byte-identical (the wid IS 76 -- C's str_lines_maxlen
# counts the padding).
_GOAL_ROWS = (
    (0, ""),
    (34, "---------"),
    (34, "|..|.|..|"),
    (23, "-----------|..S.S..|-----------"),
    (23, "|.|........|+-|.|-+|........|.|"),
    (23, "|.S........S..|.|..S........S.|"),
    (23, "|.|........|..|.|..|........|.|"),
    (20, "------------------+------------------"),
    (20, "|..|..........|.......|..........|..|"),
    (20, "|..|..........+.......|..........S..|"),
    (20, "|..S..........|.......+..........|..|"),
    (20, "|..|..........|.......|..........|..|"),
    (20, "------------------+------------------"),
    (23, "|.|........|..|.|..|........|.|"),
    (23, "|.S........S..|.|..S........S.|"),
    (23, "|.|........|+-|.|-+|........|.|"),
    (23, "-----------|..S.S..|-----------"),
    (34, "|..|.|..|"),
    (34, "---------"),
    (0, ""),
)

_MAP = "\n".join((" " * n + t).ljust(76) for n, t in _GOAL_ROWS) + "\n"

# C: the twenty-three region rows, in the Lua's order.  The "area" rows
# are the selection.area(x1,y1,x2,y2) pair form; the one "table" row is
# the chaos temple.
_REGIONS: Tuple[Tuple[Any, ...], ...] = (
    ("area", 0, 0, 75, 19, "lit"),
    ("area", 35, 2, 36, 3, "unlit"),
    ("area", 40, 2, 41, 3, "unlit"),
    ("area", 24, 4, 24, 6, "unlit"),
    ("area", 26, 4, 33, 6, "lit"),
    ("area", 38, 2, 38, 6, "unlit"),
    ("area", 43, 4, 50, 6, "lit"),
    ("area", 52, 4, 52, 6, "unlit"),
    ("area", 35, 5, 36, 6, "unlit"),
    ("area", 40, 5, 41, 6, "unlit"),
    ("area", 21, 8, 22, 11, "unlit"),
    ("area", 24, 8, 33, 11, "lit"),
    ("area", 35, 8, 41, 11, "unlit"),
    ("area", 43, 8, 52, 11, "lit"),
    ("area", 54, 8, 55, 11, "unlit"),
    ("area", 24, 13, 24, 15, "unlit"),
    ("area", 26, 13, 33, 15, "unlit"),
    ("area", 35, 13, 36, 14, "unlit"),
    ("area", 35, 16, 36, 17, "unlit"),
    ("area", 38, 13, 38, 17, "unlit"),
    ("area", 40, 13, 41, 14, "unlit"),
    ("area", 40, 16, 41, 17, "unlit"),
    ("table", 43, 13, 50, 15, 0, "temple", 2, False),
    ("area", 52, 13, 52, 15, "unlit"),
)


@register("Arc-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Arc-goal.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel")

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
    # Stairs
    D.stair(des, dir="up", x=38, y=10)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # The altar of Huhetotl.  Unattended.
    D.altar(des, x=50, y=14, align="chaos", type="altar")
    # Objects
    # C's oname ("The Orb of Detection") is the standing named skip (the
    # des.py object_ docstring) -- the type / spe / BUC are the
    # observable.
    D.object_(
        des,
        id="crystal ball",
        x=50,
        y=14,
        buc="blessed",
        spe=5,
        name="The Orb of Detection",
    )
    for _ in range(14):
        D.object_(des)
    # Random traps
    for _ in range(6):
        D.trap(des)
    D.trap(des, type="rolling boulder", x=46, y=14)
    # Random monsters.
    D.monster(des, id="Minion of Huhetotl", x=50, y=14)
    for _ in range(18):
        D.monster(des, id="S")
    for _ in range(8):
        D.monster(des, id="human mummy")
    D.monster(des, id="M")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
