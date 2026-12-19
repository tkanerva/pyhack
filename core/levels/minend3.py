"""``dat/minend-3.lua`` hand-ported (PLAN-SPLEV.md §6 row 6, option D).

"Catacombs" by Kelly Bailey -- mine end level variant 3: a solidfill
shell (fg "-") plus the 77x18 fragment placed with the TABLE form
(halign="center", valign="bottom"), the two non_diggable pockets, the
fountains, the unlit-then-lit region sandwich, the four closed doors,
the explicit up stair, the forced wallification, the gem / scroll /
spellbook tails (with the shuffled ``place[]`` luckstone + the two
level-teleport traps), and the mummy / ettin-mummy / vampire / zombie /
eye crowd.

Lua -> Python notes:

  - The fragment is 76 wide, 17 tall (MEASURED against the dat file --
    the Wave-157 byte-exact probe; the LAST row's trailing space is
    dropped -- functionally optional, the Wave-157 rule: mapfrag_get
    pads a ragged edge with STONE == C reading the trailing space).
    The table form's halign="center" / valign="bottom" compute the
    start from the maze bounds (C's 6201-6235 arm) and force ODD
    starts (the Wave-158 bump): xstart = 2 + ((78 - 2 - 76) // 2) = 2
    -> 3; ystart = y_maze_max - hei - 1 = 20 - 17 - 1 = 2 -> 3 (no
    overflow: 3 + 17 = 20).  MEASURED, not derived (the Wave-161
    rule); the pin reads it back.  Every Lua coordinate is
    FRAGMENT-RELATIVE (C's get_location adds the frame -- the minetn-1
    TRAP 1 rule).

  - ``des.mazewalk`` is C's lspo_mazewalk (sp_lev.c 5779-5879): NOT
    ported yet -- the named SKIP below (the phase-9 / corrmaze gap,
    the bigrm-10 shape; PLAN-SPLEV.md §5).  The C comment "Relies on
    some very specific behavior of MAZEWALK" means the level's
    connectivity tail is incomplete until the walker lands.

  - ``des.monster("M")`` / ``"V"`` / ``"Z"`` / ``"e"`` are the 1-char
    CLASS glyphs (mkclass over S_MUMMY / S_VAMPIRE / S_ZOMBIE /
    S_EYE); the port's ``monster`` treats a 1-char ``id`` as ``class_``
    the same way.  ``"ettin mummy"`` is the full name.

  - ``place`` is shuffled with nhlib's ``shuffle``; the 1-based reads
    ``place[n]`` are ``place[n - 1]``.  The two "level teleport" traps
    read place[2] / place[1] (C's order: the luckstone's square first,
    then place[1]).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/minend-3.lua's map fragment -- 76 wide, 17 tall (the table
# form; the rows carry their own leading / trailing spaces).  NO
# leading newline (the Wave-156 rule).
_MAP = """ - - - - - - - - - - -- -- - - . - - - - - - - - - -- - - -- - - - - . - - |
------...---------.-----------...-----.-------.-------     ----------------|
 - - - - - - - - - - - . - - - . - - - - - - - - - - -- - -- - . - - - - - |
------------.---------...-------------------------.---   ------------------|
 - - - - - - - - - - . . - - --- - . - - - - - - - - -- -- - - - - |.....| |
--.---------------.......------------------------------- ----------|.....S-|
 - - - - |.. ..| - ....... . - - - - |.........| - - - --- - - - - |.....| |
----.----|.....|------.......--------|.........|--------------.------------|
 - - - - |..{..| - - -.... . --- - -.S.........S - - - - - - - - - - - - - |
---------|.....|--.---...------------|.........|---------------------------|
 - - - - |.. ..| - - - . - - - - - - |.........| - --- . - - - - - - - - - |
----------------------...-------.---------------------...------------------|
---..| - - - - - - - - . --- - - - - - - - - - - - - - . - - --- - - --- - |
-.S..|----.-------.------- ---------.-----------------...----- -----.-------
---..| - - - - - - - -- - - -- . - - - - - . - - - . - . - - -- -- - - - --
-.S..|--------.---.---       -...---------------...{.---------   ---------
--|. - - - - - - - -- - - - -- . - - - --- - - - . . - - - - -- - - - - - -
"""

# C: local place = { {1,15},{68,6},{1,13} } -- FRAGMENT-RELATIVE.
_PLACE = ((1, 15), (68, 6), (1, 13))


@register("minend-3")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minend-3.lua."""
    D.level_init(des, style="solidfill", fg="-")
    D.level_flags(des, "mazelevel", "nommap")

    D.map_(des, map=_MAP, halign="center", valign="bottom")

    place = list(_PLACE)
    des.rng.shuffle(place)

    D.non_diggable(des, _area(des, 67, 3, 73, 7))
    D.non_diggable(des, _area(des, 0, 12, 2, 16))
    D.feature(des, type="fountain", x=12, y=8)
    D.feature(des, type="fountain", x=51, y=15)
    D.region(des, _area(des, 0, 0, 75, 16), "unlit")
    D.region(des, _area(des, 38, 6, 46, 10), "lit")
    D.door(des, state="closed", x=37, y=8)
    D.door(des, state="closed", x=47, y=8)
    D.door(des, state="closed", x=73, y=5)
    D.door(des, state="closed", x=2, y=15)

    # SKIP: sp_lev.c 5779-5879 — needs mazewalk — des.mazewalk({x=36, y=8, dir="west", stocked=false})
    # (C's lspo_mazewalk: the corrmaze walker; phase 9, the bigrm-10 shape)

    D.stair(des, dir="up", x=42, y=8)
    D.wallify(des)

    # Objects
    D.object_(des, id="diamond")
    D.object_(des, class_="*")
    D.object_(des, id="diamond")
    D.object_(des, class_="*")
    D.object_(des, id="emerald")
    D.object_(des, class_="*")
    D.object_(des, id="emerald")
    D.object_(des, class_="*")
    D.object_(des, id="emerald")
    D.object_(des, class_="*")
    D.object_(des, id="ruby")
    D.object_(des, class_="*")
    D.object_(des, id="ruby")
    D.object_(des, id="amethyst")
    D.object_(des, class_="*")
    D.object_(des, id="amethyst")
    x, y = place[1]
    D.object_(des, id="luckstone", coord=(x, y), buc="not-cursed", achievement=1)
    x, y = place[0]
    D.object_(des, id="flint", coord=(x, y))
    for _i in range(5):
        D.object_(des, class_="?")
    for _i in range(4):
        D.object_(des, class_="+")
    for _i in range(3):
        D.object_(des)

    for _i in range(7):
        D.trap(des)

    # One-time annoyance factor (the C comment)
    x, y = place[1]
    D.trap(des, type="level teleport", coord=(x, y))
    x, y = place[0]
    D.trap(des, type="level teleport", coord=(x, y))

    for _i in range(5):
        D.monster(des, id="M")
    D.monster(des, id="ettin mummy")
    for _i in range(5):
        D.monster(des, id="V")
    for _i in range(6):
        D.monster(des, id="Z")
    for _i in range(5):
        D.monster(des, id="V")
    for _i in range(4):
        D.monster(des, id="e")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
