"""``dat/Bar-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Barbarian's quest GOAL level: the solidfill shell plus the 76x20
fragment, the whole-fragment unlit region, the two locked doors, the up
stair, the unattended noncoaligned altar, the whole-fragment
non_diggable wall, the quest artefact (the Heart of Ahriman -- a
blessed +0 luckstone), the fourteen random objects, the six random
traps, Thoth Amon on the altar square, the ogre / rock-troll horde,
and the closing ``des.wallify()``.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  Its rows are SPACE-PADDED to the full 76 columns
    in the dat file (C's str_lines_maxlen: the wid IS 76, not the
    longest stripped row) -- the port keeps the rows RSTRIPPED and
    re-pads them with ``ljust(76)`` (the Arc-goal shape), so the source
    carries no trailing whitespace (flake8 W291) while the fragment is
    byte-identical to the dat's.  The first and last rows are the Lua's
    own all-SPACE padding rows and they ARE the fragment's height (20)
    -- kept.  The longest STRIPPED row is only 68 columns -- a stripped
    fragment would centre at (6, 1), not (3, 1) (the origin pin is the
    guard).  The string form CENTRES it: xstart = 2 + ((78 - 2 - 76) //
    2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3; ystart = 2 + ((20 - 2
    - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR DIVISION of a negative --
    1 is ODD, no bump).  The final origin is (3, 1) -- MEASURED.  Every
    Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Bar-goal``): C builds
    the level name from ``gu.urole.filecode`` ("Bar") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): bargoal.

  - The altar is ``align="noncoaligned"`` -- C's AM_SPLEV_NONCO
    (sp_amask_to_amask 1907-1922: the rn2(2) flip of the hero's
    alignment -- the altar is UNATTENDED and none of the three
    alignments is guaranteed).

  - The quest artefact's personal name (C's oname: "The Heart of
    Ahriman") is the standing named skip (the des.py object_
    docstring) -- the artefact's type / spe / BUC are the observable.

  - The 1-char ``{class="O"}`` / ``{class="T"}`` rows are the class
    glyph form (the ``class_=`` kwarg): 'O' is the OGRE class and 'T'
    the TROLL class (C's def_monsyms, monst_defs.py 176-237).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Bar-goal.lua's map fragment -- 76 wide, 20 tall, each row
# SPACE-PADDED to the full width in the dat file.  RSTRIPPED rows +
# ljust(76): the source stays free of trailing whitespace, the
# fragment stays byte-identical (the wid IS 76 -- C's str_lines_maxlen
# counts the padding).
_MAP_ROWS = (
    "",
    "                               .............",
    "                             ..................",
    "        ....              .........................          ....",
    "      .......          ..........................           .......",
    "      ......             ........................          .......",
    "      ..  ......................................             ..",
    "       ..                 .....................             ..",
    "        ..                 ..................              ..",
    "         ..         ..S...S..............   ................",
    "          ..                   ........                ...",
    "       .........                                         ..",
    "       ......  ..                                         ...  ....",
    "      .. ...    ..                             ......       ........",
    "   ....          .. ..................        ........       ......",
    "  ......          ......................       ......         ..",
    "   ....             ..................              ...........",
    "                      ..............",
    "                        ...........",
    "",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the two locked doors (the dat's "Secret doors" block), in the
# Lua's order.
_DOORS = ((22, 9), (26, 9))

# C: the closing horde, in the Lua's order (16 ogres, the two 'O'
# class rows, 8 rock trolls, the 'T' class row).
_OGRES = 16
_TROLLS = 8


@register("Bar-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Bar-goal.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "unlit")
    # Secret doors
    for x, y in _DOORS:
        D.door(des, state="locked", x=x, y=y)
    # Stairs
    D.stair(des, dir="up", x=36, y=5)
    # The altar.  Unattended.
    D.altar(des, x=63, y=4, align="noncoaligned", type="altar")
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Objects
    # C's oname ("The Heart of Ahriman") is the standing named skip
    # (the des.py object_ docstring) -- the type / spe / BUC are the
    # observable.
    D.object_(
        des,
        id="luckstone",
        x=63,
        y=4,
        buc="blessed",
        spe=0,
        name="The Heart of Ahriman",
    )
    for _ in range(14):
        D.object_(des)
    # Random traps
    for _ in range(6):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Thoth Amon", x=63, y=4, peaceful=0)
    for _ in range(_OGRES):
        D.monster(des, id="ogre", peaceful=0)
    for _ in range(2):
        D.monster(des, id="O", peaceful=0)
    for _ in range(_TROLLS):
        D.monster(des, id="rock troll", peaceful=0)
    D.monster(des, id="T", peaceful=0)
    D.wallify(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
