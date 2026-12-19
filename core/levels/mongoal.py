"""``dat/Mon-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Monk's quest GOAL level: the double-``level_init`` mines shell
(``fg="L"`` lava / ``lit=0``), the 26x11 fragment, the unlit
area, the pinned up stair, the quest artefact (the Eyes of the
Overworld -- a blessed +0 lens strip, the oname standing skip) on one
of the two ``math.random``-picked squares, the fourteen random objects,
the four ``fire`` traps + two random traps, Master Kaen + the
unaligned altar on the picked square, and the nine earth elementals +
nine xorns.

Lua -> Python notes:

  - The dat file has the solidfill level_init COMMENTED OUT and calls
    ``des.level_init({style="mines", ...})`` once -- no double-init
    here (unlike Kni-loca); the port runs the single mines init.

  - The fragment is 26 wide, 11 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  No row is padded.  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 26) // 2) = 2 + 25 = 27 -> ODD -> no bump;
    ystart = 2 + ((20 - 2 - 11) // 2) = 2 + 3 = 5 -> ODD -> no bump.
    The final origin is (27, 5) -- MEASURED.  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Mon-goal``); the
    module name drops the hyphen (the soko rule): mongoal.

  - The ``place = { {14,04},{13,07} }`` + ``math.random(1, #place)``
    pick is 1-BASED (the bigrm-3 / bigrm-7 shape): ``randint(1, 2)``
    then ``place[idx - 1]``.  Both the artefact and the altar /
    Master Kaen row share the picked square.

  - Master Kaen (PM_MASTER_KAEN) is a plain mons[] row (the quest
    nemesis, NOT a player type); the altar is ``align="noalign"`` (C's
    AM_NONE -- the player must align it).  The quest artefact's
    personal name (C's oname: "The Eyes of the Overworld") is the
    standing named skip (the des.py object_ docstring) -- the type /
    spe / BUC are the observable.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Mon-goal.lua's map fragment -- 26 wide, 11 tall, no padding.
_MAP_ROWS = (
    "xxxxxx..xxxxxx...xxxxxxxxx",
    "xxxx......xx......xxxxxxxx",
    "xx.xx.............xxxxxxxx",
    "x....................xxxxx",
    "......................xxxx",
    "......................xxxx",
    "xx........................",
    "xxx......................x",
    "xxx................xxxxxxx",
    "xxxx.....x.xx.......xxxxxx",
    "xxxxx...xxxxxx....xxxxxxxx",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the two candidate squares of the Lua's ``place`` table (1-based).
_PLACE: Tuple[Tuple[int, int], ...] = ((14, 4), (13, 7))

_RANDOM_OBJECTS = 14
_FIRE_TRAPS = 4
_RANDOM_TRAPS = 2

# C: the eighteen monster rows, in the Lua's order: nine earth
# elementals, then nine xorns.
_EARTH_ELEMENTALS = 9
_XORNS = 9


@register("Mon-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Mon-goal.lua."""
    D.level_flags(des, "mazelevel")

    D.level_init(
        des,
        style="mines",
        fg="L",
        bg=".",
        smoothed=False,
        joined=False,
        lit=0,
        walled=False,
    )

    D.map_(des, _MAP)

    # Dungeon Description
    idx = des.rng.randint(1, len(_PLACE))  # C: math.random(1, #place)
    picked = _PLACE[idx - 1]
    D.region(des, _area(des, 0, 0, 25, 10), "unlit")
    # Stairs
    D.stair(des, dir="up", x=20, y=5)
    # Objects
    # C's oname ("The Eyes of the Overworld") is the standing named
    # skip (the des.py object_ docstring) -- the type / spe / BUC are
    # the observable.
    D.object_(
        des,
        id="lenses",
        coord=picked,
        buc="blessed",
        spe=0,
        name="The Eyes of the Overworld",
    )
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_FIRE_TRAPS):
        D.trap(des, type="fire")
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Master Kaen", coord=picked)
    D.altar(des, coord=picked, align="noalign", type="altar")
    for _ in range(_EARTH_ELEMENTALS):
        D.monster(des, id="earth elemental")
    for _ in range(_XORNS):
        D.monster(des, id="xorn")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
