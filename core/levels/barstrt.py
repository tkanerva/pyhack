"""``dat/Bar-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Barbarian's quest START level: the solidfill shell plus the 76x20
fragment, the three forest replace_terrain gates (the river's far
bank), the guaranteed path (``selection.randline``) and the portal
square, the ten lit / unlit regions, the down stair, the branch
levregion, the eight doors, Pelias (with his runesword and chain mail
through the inventory callback), his treasure chest, the eight
chieftain guards, the whole-fragment non_diggable wall, the spiked-pit
trap, the three river eels, and the twelve siege ogres picked out of
``selection.floodfill(37,7) & selection.area(40,03, 45,20)``.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  The string form CENTRES it: xstart = 2 + ((78 - 2
    - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3; ystart = 2 +
    ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR DIVISION of a
    negative -- 1 is ODD, no bump; the valley / sanctum / Hea-strt
    shape).  The final origin is (3, 1) -- MEASURED.  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Bar-strt``): C builds
    the level name from ``gu.urole.filecode`` ("Bar") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): barstrt.

  - The three ``replace_terrain({region={...}, chance=N})`` rows are
    C's own region arm (lspo_replace_terrain 5060-5153): the region's
    corners go through get_location(ANY_LOC) (frame-relative), and
    every '.' square in it becomes 'T' on an rn2(100) < chance roll.

  - ``selection.randline(selection.new(), 37,7, 62,02, 7)`` is the
    row's first randline: a NEW whole-map selection (nhlsel.c
    l_selection_new) with the drunkard's walk added; both corners go
    through get_location_coord (nhlsel.c 617-620) -- the ``_randline``
    adapter below.  ``des.terrain({62,02}, ".")`` is C's 2-arg table
    form (lspo_terrain 5012-5019): the square goes through
    get_location_coord too.

  - ``selection.floodfill(37,7) & selection.area(40,03, 45,20)``: the
    floodfill's start square is frame-converted and the predicate is
    the START tile's own terrain type (nhlsel.c 746-751); the area is
    the fillrect adapter (the minetn-1 shape).  ``ogrelocs:rndcoord(1)``
    is a LUA METHOD call -- C's arg 2 is the ``removeit`` flag, so the
    twelve ogres take twelve DISTINCT squares (nhlsel.c 407-412: the
    method self is arg 1, the literal 1 is arg 2).  The pick is
    ABSOLUTE and converted BACK through cvt_to_relcoord before the
    ``coord=`` arm adds the frame back (nhlsel.c 413-421).

  - Pelias (PM_PELIAS) is OUTSIDE the port's player-type raise range
    (archeologist..wizard -- des.py 2613), so the quest leaders go
    through plain ``des.monster`` (C: a quest leader is a mons[] entry,
    NOT an mk_mplayer).  The chieftain guard ("chieftain" -- PM_CHIEFTAIN)
    and the giant eel are the same plain mons[] rows.  The inventory
    callback is a plain Python callable taking the monster (the port's
    des.monster ``inventory=`` arm, des.py 2522-2541).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Bar-strt.lua's map fragment -- 76 wide, 20 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP_ROWS = (
    "..................................PP........................................",
    "...................................PP.......................................",
    "...................................PP.......................................",
    "....................................PP......................................",
    "........--------------......-----....PPP....................................",
    "........|...S........|......+...|...PPP.....................................",
    "........|----........|......|...|....PP.....................................",
    "........|.\\..........+......-----...........................................",
    "........|----........|...............PP.....................................",
    "........|...S........|...-----.......PPP....................................",
    "........--------------...+...|......PPPPP...................................",
    ".........................|...|.......PPP....................................",
    "...-----......-----......-----........PP....................................",
    "...|...+......|...+..--+--.............PP...................................",
    "...|...|......|...|..|...|..............PP..................................",
    "...-----......-----..|...|.............PPPP.................................",
    ".....................-----............PP..PP................................",
    ".....................................PP...PP................................",
    "....................................PP...PP.................................",
    "....................................PP....PP................................",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the three forest gates -- (region, chance), in the Lua's order:
# the region's corners are FRAGMENT-RELATIVE (get_location ANY_LOC).
_FORESTS = (
    ((37, 0, 59, 19), 5),
    ((60, 0, 64, 19), 10),
    ((65, 0, 75, 19), 20),
)

# C: the ten region rows, in the Lua's order (the first is the
# whole-fragment lit area, the rest are the selection.area(x1,y1,x2,y2)
# pair form).
_REGIONS = (
    (0, 0, 75, 19, "lit"),
    (9, 5, 11, 5, "unlit"),
    (9, 7, 11, 7, "lit"),
    (9, 9, 11, 9, "unlit"),
    (13, 5, 20, 9, "lit"),
    (29, 5, 31, 6, "lit"),
    (26, 10, 28, 11, "lit"),
    (4, 13, 6, 14, "lit"),
    (15, 13, 17, 14, "lit"),
    (22, 14, 24, 15, "lit"),
)

# C: the eight doors, in the Lua's order.
_DOORS = (
    ("locked", 12, 5),
    ("locked", 12, 9),
    ("closed", 21, 7),
    ("open", 7, 13),
    ("open", 18, 13),
    ("open", 23, 13),
    ("open", 25, 10),
    ("open", 28, 5),
)

# C: the eight chieftain guards for the audience chamber, in the Lua's
# order.
_CHIEFTAINS = (
    (10, 5),
    (10, 9),
    (11, 5),
    (11, 9),
    (14, 5),
    (14, 9),
    (16, 5),
    (16, 9),
)

# C: the three giant eels in the river.
_EELS = ((36, 1), (37, 9), (39, 15))


@register("Bar-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Bar-strt.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    D.map_(des, _MAP)

    # the forest beyond the river
    for region, chance in _FORESTS:
        D.replace_terrain(
            des,
            region=region,
            fromterrain=".",
            toterrain="T",
            chance=chance,
        )
    # guarantee a path and free spot for the portal
    D.terrain(des, _randline(des, 37, 7, 62, 2, 7), ".")
    D.terrain(des, 62, 2, ".")

    # Dungeon Description
    for x1, y1, x2, y2, lit in _REGIONS:
        D.region(des, _area(des, x1, y1, x2, y2), lit)
    # Stairs
    D.stair(des, dir="down", x=9, y=9)
    # Portal arrival point
    D.levregion(des, type="branch", region=(62, 2, 62, 2))
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Elder

    def _pelias_inventory(_mon):
        D.object_(des, id="runesword", spe=5)
        D.object_(des, id="chain mail", spe=5)

    D.monster(des, id="Pelias", coord=(10, 7), inventory=_pelias_inventory)
    # The treasure of Pelias
    D.object_(des, id="chest", x=9, y=5)
    # chieftain guards for the audience chamber
    for x, y in _CHIEFTAINS:
        D.monster(des, id="chieftain", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # One trap to keep the ogres at bay.
    D.trap(des, type="spiked pit", x=37, y=7)
    # Eels in the river
    for x, y in _EELS:
        D.monster(des, id="giant eel", x=x, y=y)
    # Monsters on siege duty.
    ogrelocs = _floodfill(des, 37, 7) & _area(des, 40, 3, 45, 20)
    for _ in range(12):
        pt: Optional[Tuple[int, int]] = ogrelocs.rndcoord(des.rng, removeit=True)
        # C's rndcoord answer is ABSOLUTE; the coord= arm adds the
        # frame back (the medusa-3 / castle _rel adapter).
        rel = cvt_to_relcoord(des.frame, pt[0], pt[1]) if pt is not None else (-1, -1)
        D.monster(des, id="ogre", coord=rel, peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)


def _randline(des: "Des", x1: int, y1: int, x2: int, y2: int, rough: int) -> Selection:
    """C: selection.randline(selection.new(), x1,y1, x2,y2, roughness)
    -- a NEW whole-map selection (l_selection_new) with the walk added;
    both corners go through get_location_coord (nhlsel.c 617-620)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).randline(des.rng, ax1, ay1, ax2, ay2, rough)


def _floodfill(des: "Des", x: int, y: int) -> Selection:
    """C: selection.floodfill(x,y) -- a NEW selection flooded from the
    frame-converted start square (nhlsel.c 746-751); the predicate is
    the start tile's own terrain type (the Selection.floodfill
    default)."""
    w, h = des.map.width, des.map.height
    ax, ay = cvt_to_abscoord(des.frame, x, y)
    return Selection(w, h).floodfill(des.map, ax, ay)
