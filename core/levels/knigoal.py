"""``dat/Kni-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Knight's quest GOAL level: the 76x20 SPACE-PADDED fragment, the
lit / unlit regions, the pinned up stair, the whole-fragment
non_diggable wall, the quest artefact (a blessed +0 mirror -- the oname
standing skip), the fifteen coordinate-pinned objects (the 33..35 x
01..05 grid) + six random objects, the three ``spiked pit`` traps + five
random traps, Ixoth on the mirror square, the sixteen quasits, the two
``{class="i"}`` rows, the eight ochre jellies and the closing
``{class="j"}`` row.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  Its rows are SPACE-PADDED to the full 76 columns
    in the dat file (C's str_lines_maxlen: the wid IS 76) -- the port
    keeps the rows RSTRIPPED and re-pads them with ``ljust(76)`` (the
    Arc-goal shape), so the source carries no trailing whitespace
    (flake8 W291) while the fragment is byte-identical to the dat's.
    The longest STRIPPED row is 71 columns.  The string form CENTRES
    it: xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1
    (PYTHON FLOOR DIVISION of a negative -- 1 is ODD, no bump).  The
    final origin is (3, 1) -- MEASURED.  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Kni-goal``); the
    module name drops the hyphen (the soko rule): knigoal.

  - The quest artefact's personal name (C's oname: "The Magic Mirror
    of Merlin") is the standing named skip (the des.py object_
    docstring) -- the artefact's type / spe / BUC are the observable.

  - Every ``des.monster`` row carries ``peaceful=0`` (C's table form:
    an explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson).  Ixoth
    (PM_IXOTH) is a plain mons[] row (the quest nemesis, not a player
    type); the ``{class="i"}`` / ``{class="j"}`` rows are the
    class-glyph form (the ``class_=`` kwarg): 'i' is the INVISIBLE
    class and 'j' the JELLY class.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Kni-goal.lua's map fragment -- 76 wide, 20 tall, each row
# SPACE-PADDED to the full width in the dat file.  RSTRIPPED rows +
# ljust(76): the source stays free of trailing whitespace, the
# fragment stays byte-identical (the wid IS 76 -- C's str_lines_maxlen
# counts the padding).
_MAP_ROWS = (
    "....PPPP..PPP..",
    ".PPPPP...PP..     ..........     .................................",
    "..PPPPP...P..    ...........    ...................................",
    "..PPP.......   ...........    ......................................",
    "...PPP.......    .........     ...............   .....................",
    "...........    ............    ............     ......................",
    "............   .............      .......     .....................",
    "..............................            .........................",
    "...............................   ..................................",
    ".............................    ....................................",
    ".........    ......................................................",
    ".....PP...    .....................................................",
    ".....PPP....    ....................................................",
    "......PPP....   ..............   ....................................",
    ".......PPP....  .............    .....................................",
    "........PP...    ............    ......................................",
    "...PPP........     ..........     ..................................",
    "..PPPPP........     ..........     ..............................",
    "....PPPPP......       .........     ..........................",
    ".......PPPP...",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the fifteen coordinate-pinned objects, in the Lua's order (the
# 33..35 x 01..05 grid).
_PINNED_OBJECTS: Tuple[Tuple[int, int], ...] = (
    (33, 1),
    (33, 2),
    (33, 3),
    (33, 4),
    (33, 5),
    (34, 1),
    (34, 2),
    (34, 3),
    (34, 4),
    (34, 5),
    (35, 1),
    (35, 2),
    (35, 3),
    (35, 4),
    (35, 5),
)

_RANDOM_OBJECTS = 6

# C: the three pinned spiked pits, in the Lua's order (the five
# ``des.trap()`` rows after them are the random-location arm).
_SPIKED_PITS = ((13, 7), (12, 8), (12, 9))

_RANDOM_TRAPS = 5

_QUASITS = 16
_OCHRE_JELLIES = 8


@register("Kni-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Kni-goal.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 14, 19), "lit")
    D.region(des, _area(des, 15, 0, 75, 19), "unlit")
    # Stairs
    D.stair(des, dir="up", x=3, y=8)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Objects
    # C's oname ("The Magic Mirror of Merlin") is the standing named
    # skip (the des.py object_ docstring) -- the type / spe / BUC are
    # the observable.
    D.object_(
        des,
        id="mirror",
        x=50,
        y=6,
        buc="blessed",
        spe=0,
        name="The Magic Mirror of Merlin",
    )
    for x, y in _PINNED_OBJECTS:
        D.object_(des, coord=(x, y))
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Random traps
    for x, y in _SPIKED_PITS:
        D.trap(des, type="spiked pit", x=x, y=y)
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Ixoth", x=50, y=6, peaceful=0)
    for _ in range(_QUASITS):
        D.monster(des, id="quasit", peaceful=0)
    D.monster(des, class_="i", peaceful=0)
    D.monster(des, class_="i", peaceful=0)
    for _ in range(_OCHRE_JELLIES):
        D.monster(des, id="ochre jelly", peaceful=0)
    D.monster(des, class_="j", peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
