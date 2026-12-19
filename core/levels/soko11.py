"""``dat/soko1-1.lua`` hand-ported (PLAN-SPLEV.md §6 row 10, option D).

Sokoban level 1-1 -- the solidfill shell plus the 26x18 fragment, the
three reward-pick set points, the down stair, the lit / non_diggable /
non_passwall area, the eighteen boulders, the monster-generation
exclusion over the hole row, the rolling-boulder + hole trap row, the
two boulder-disguised giant mimics, the random objects, the reward
doors, the irregular lit zoo, and the percent(75) reward gate (a bag
of holding or an amulet of reflection + the Elbereth engraving + the
cursed scare-monster scroll on the picked square).

Lua -> Python notes:

  - The fragment is 26 wide, 18 tall (MEASURED against the dat file --
    the Wave-166 byte-exact probe); the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 26) // 2) = 26 -> EVEN -> the Wave-158
    odd-bump -> 27; ystart = 2 + ((y_maze_max - 2 - 18) // 2) with
    the PORT's y_maze_max = 20 (the level_frame's (height - 1) & ~1;
    C's maze bound is 19) = 2 -> EVEN -> the odd-bump -> 3.  The
    final origin is (27, 3) -- MEASURED, not derived (the Wave-161
    rule), and the pin reads it back.  Every Lua coordinate is
    FRAGMENT-RELATIVE (C's get_location adds gx.xstart / gy.ystart).

  - The fragment's ALL-SPACE rows (3, 4, 5, 6, 9, 10, 14) are STONE
    (C's mapfrag_get reads trailing space as STONE); the port's
    ``map_`` skips INVALID_TYPE squares, so the all-STONE slate's stone
    stands -- the named divergence (the Wave-156 rule).  The
    fragment's LEADING NEWLINE is dropped (the Wave-156 rule).

  - ``percent(75)`` (nhlib.lua 43-45) is ``rng.randint(0, 99) < 75``
    (the knox ``_percent`` shape; the boundary-preset rule).  The
    reward pick is ``selection:rndcoord(place)`` -- ONE argument, so
    the point is NOT removed (C's second argument is 0; the HANDOFF
    rule).  The port's ``Selection.rndcoord`` yields ABSOLUTE points
    and ``des.object(coord=)`` ADDS the frame back, so the pick is
    converted BACK through ``cvt_to_relcoord`` first (the ``_rel``
    lesson, third occurrence -- the first draft double-added the
    frame and the reward landed out of the set points).

  - ``des.monster({id="giant mimic", appear_as="obj:boulder"})`` is
    the Wave-154 named SKIP (no m_ap_type field -- the minend-1
    mimic-shape row): the mimic still spawns, undisguised.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/soko1-1.lua's map fragment -- 26 wide, 18 tall.  NO leading
# newline (the Wave-156 rule); trailing spaces are STONE.
_MAP = """--------------------------
|........................|
|.......|---------------.|
-------.------         |.|
 |...........|         |.|
 |...........|         |.|
--------.-----         |.|
|............|         |.|
|............|         |.|
-----.--------   ------|.|
 |..........|  --|.....|.|
 |..........|  |.+.....|.|
 |.........|-  |-|.....|.|
-------.----   |.+.....+.|
|........|     |-|.....|--
|........|     |.+.....|
|...|-----     --|.....|
-----            -------
"""

# C: local place = selection.new(); place:set(16,11); set(16,13);
# set(16,15) -- FRAGMENT-RELATIVE.
_PLACE = ((16, 11), (16, 13), (16, 15))

# C: the eighteen boulders, in the Lua's order.
_BOULDERS = (
    (3, 5),
    (5, 5),
    (7, 5),
    (9, 5),
    (11, 5),
    (4, 7),
    (4, 8),
    (6, 7),
    (9, 7),
    (11, 7),
    (3, 12),
    (4, 10),
    (5, 12),
    (6, 10),
    (7, 11),
    (8, 10),
    (9, 12),
    (3, 14),
)

# C: the trap row over the (filled) holes: a rolling boulder at 07,01
# then sixteen holes at 09..24,01 (08,01 is skipped by C's own
# numbering -- the Lua's row is 07, 08, then 09..24: the rolling
# boulder + the holes).
_HOLE_ROW = [(x, 1) for x in range(8, 25)]

# C: the six random objects: four "%" + one "=" + one "/".
_RANDOM_CLASSES = ("%", "%", "%", "%", "=", "/")


@register("soko1-1")  # module soko11
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/soko1-1.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "premapped", "sokoban", "solidify")
    D.map_(des, _MAP)

    place = Selection(des.map.width, des.map.height)
    for x, y in _PLACE:
        ax, ay = cvt_to_abscoord(des.frame, x, y)
        place.setpoint(ax, ay, 1)

    D.stair(des, dir="down", x=1, y=1)
    D.region(des, _area(des, 0, 0, 25, 17), "lit")
    D.non_diggable(des, _area(des, 0, 0, 25, 17))
    D.non_passwall(des, _area(des, 0, 0, 25, 17))

    # Boulders
    for x, y in _BOULDERS:
        D.object_(des, id="boulder", x=x, y=y)

    # prevent monster generation over the (filled) holes
    D.exclusion(des, type="monster-generation", region=(7, 1, 23, 1))

    # Traps
    D.trap(des, type="rolling boulder", x=7, y=1)
    for x, y in _HOLE_ROW:
        D.trap(des, type="hole", x=x, y=y)

    D.monster(des, id="giant mimic", appear_as="obj:boulder")
    D.monster(des, id="giant mimic", appear_as="obj:boulder")

    # Random objects
    for cls in _RANDOM_CLASSES:
        D.object_(des, class_=cls)

    # Rewards
    D.door(des, state="locked", x=23, y=13)
    D.door(des, state="closed", x=17, y=11)
    D.door(des, state="closed", x=17, y=13)
    D.door(des, state="closed", x=17, y=15)

    D.region(des, region=(18, 10, 22, 16), lit=1, type="zoo", filled=1, irregular=1)

    pt = place.rndcoord(des.rng)
    if pt is not None:
        # C's rndcoord answer is ABSOLUTE; des.object's coord= arm
        # adds the frame back, so convert the pick BACK through
        # cvt_to_relcoord first (the _rel lesson, third time --
        # knox's iterate + castle's rndcoord)
        pt = cvt_to_relcoord(des.frame, pt[0], pt[1])
    if pt is not None:
        if _percent(des, 75):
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
