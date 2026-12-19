"""``dat/soko1-2.lua`` hand-ported (PLAN-SPLEV.md §6 row 10, option D).

Sokoban level 1-2 -- the solidfill shell plus the 26x17 fragment, the
three reward-pick set points, the down stair, the lit / non_diggable /
non_passwall area, the twenty boulders, the monster-generation
exclusion over the hole row, the rolling-boulder + hole trap row, the
two boulder-disguised giant mimics, the random objects, the reward
doors, the irregular lit zoo, and the percent(25) reward gate (a bag
of holding or an amulet of reflection + the Elbereth engraving + the
cursed scare-monster scroll on the picked square).

Lua -> Python notes: the soko1-1 notes carry over verbatim; the only
differences are the fragment (26x17 -> origin (27,3)), the percent(25)
gate, and the level's own coordinates.  The fragment's ALL-SPACE rows
(0, 3, 4, 5, 6, 7, 8, 13) are STONE (the named divergence); the
leading newline is dropped (the Wave-156 rule).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/soko1-2.lua's map fragment -- 26 wide, 17 tall.
_MAP = """  ------------------------
  |......................|
  |..-------------------.|
----.|    -----        |.|
|..|.--  --...|        |.|
|.....|--|....|        |.|
|.....|..|....|        |.|
--....|......--        |.|
 |.......|...|   ------|.|
 |....|..|...| --|.....|.|
 |....|--|...| |.+.....|.|
 |.......|..-- |-|.....|.|
 ----....|.--  |.+.....+.|
    ---.--.|   |-|.....|--
     |.....|   |.+.....|
     |..|..|   --|.....|
     -------     -------
"""

# C: place:set(16,10); place:set(16,12); place:set(16,14).
_PLACE = ((16, 10), (16, 12), (16, 14))

# C: the twenty boulders, in the Lua's order.
_BOULDERS = (
    (4, 4),
    (2, 6),
    (3, 6),
    (4, 7),
    (5, 7),
    (2, 8),
    (5, 8),
    (3, 9),
    (4, 9),
    (3, 10),
    (5, 10),
    (6, 12),
    (7, 14),
    (11, 5),
    (12, 6),
    (10, 7),
    (11, 7),
    (10, 8),
    (12, 9),
    (11, 10),
)

# C: the trap row: a rolling boulder at 05,01 then the holes 06..24,01.
_ROLLING = (5, 1)
_HOLE_ROW = [(x, 1) for x in range(6, 25)]

_RANDOM_CLASSES = ("%", "%", "%", "%", "=", "/")


@register("soko1-2")  # module soko12
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/soko1-2.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "premapped", "sokoban", "solidify")
    D.map_(des, _MAP)

    place = Selection(des.map.width, des.map.height)
    for x, y in _PLACE:
        ax, ay = cvt_to_abscoord(des.frame, x, y)
        place.setpoint(ax, ay, 1)

    D.stair(des, dir="down", x=6, y=15)
    D.region(des, _area(des, 0, 0, 25, 16), "lit")
    D.non_diggable(des, _area(des, 0, 0, 25, 16))
    D.non_passwall(des, _area(des, 0, 0, 25, 16))

    # Boulders
    for x, y in _BOULDERS:
        D.object_(des, id="boulder", x=x, y=y)

    # prevent monster generation over the (filled) holes
    D.exclusion(des, type="monster-generation", region=(5, 1, 23, 1))

    # Traps
    D.trap(des, type="rolling boulder", x=5, y=1)
    for x, y in _HOLE_ROW:
        D.trap(des, type="hole", x=x, y=y)

    D.monster(des, id="giant mimic", appear_as="obj:boulder")
    D.monster(des, id="giant mimic", appear_as="obj:boulder")

    # Random objects
    for cls in _RANDOM_CLASSES:
        D.object_(des, class_=cls)

    # Rewards
    D.door(des, state="locked", x=23, y=12)
    D.door(des, state="closed", x=17, y=10)
    D.door(des, state="closed", x=17, y=12)
    D.door(des, state="closed", x=17, y=14)

    D.region(des, region=(18, 9, 22, 15), lit=1, type="zoo", filled=1, irregular=1)

    pt = place.rndcoord(des.rng)
    if pt is not None:
        # C's rndcoord answer is ABSOLUTE; des.object's coord= arm
        # adds the frame back, so convert the pick BACK through
        # cvt_to_relcoord first (the _rel lesson, third time)
        pt = cvt_to_relcoord(des.frame, pt[0], pt[1])
    if pt is not None:
        if _percent(des, 25):
            D.object_(
                des, id="bag of holding", coord=pt, buc="not-cursed", achievement=1
            )
        else:
            D.object_(
                des,
                id="amulet of reflection",
                coord=pt,
                buc="not-cursed",
                achievement=1,
            )
        D.engraving(des, coord=pt, type="burn", text="Elbereth")
        D.object_(des, id="scroll of scare monster", coord=pt, buc="cursed")


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
