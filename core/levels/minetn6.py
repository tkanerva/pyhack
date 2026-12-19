"""``dat/minetn-6.lua`` hand-ported (PLAN-SPLEV.md §6 row 5, option D).

Minetown variant 6 by Kelly Bailey -- "Bustling Town": TWO
``des.level_init`` calls -- the solidfill shell, then the MINES cavern
(bg "-", lit=1, walled) -- then a 40x20 fragment (the table form:
halign="center", valign="top"), the lit region, the two stair
levregions, the unlit back-alley, the REGION-FORM shops (the Wave-160
stocking tail's second test), the temple with its altar, the pinned
doors and the monster crowd.

Lua -> Python notes:

  - The fragment is 40 wide, 20 tall; halign="center" gives xstart = 2
    + ((78 - 2 - 40) // 2) = 20 -> EVEN -> the odd-bump -> 21;
    valign="top" sets ystart 3, but the 20 rows overflow (3 + 20 > 21)
    -> the overflow arm (6237-6248) moves it to 1.  The Lua's
    coordinates are FRAGMENT-RELATIVE (the minetn-1 TRAP 1 rule) -- but
    this program's only selection call is ``area(0,0,39,19)``, whose
    corners convert to (21,1)-(60,20), and every door / monster
    coordinate goes through the port's ``_loc`` (the frame's xstart /
    ystart) exactly as C's get_location does.
  - The second level_init's lit=1 keeps the cavern lit under the town;
    the first init's BOOL_RANDOM lit resolves with rn2(2) BEFORE its
    fill (splev_initlev 2991-2995) -- both draws are C's, in order.
  - ``des.region(sel, "unlit")`` does NOT grow (C 5634-5636: the grow
    is inside ``if (rlit)`` -- the bigrm-9 note).
  - ``align[1]`` / ``_monkfoodshop`` / ``_percent`` are the shared
    shims (the minetn-2 notes).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register
from .minetn2 import _ALIGN1, _monkfoodshop

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/minetn-6.lua's map fragment -- 40 wide, 20 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """x--------xxxxxxxxxxx-------------------x
x------xxxxxxxxxxxxxx-----------------xx
.-----................----------------.x
.|...|................|...|..|...|...|..
.|...+..--+--.........|...|..|...|...|..
.|...|..|...|..-----..|...|..|-+---+--..
.-----..|...|--|...|..--+---+-.........x
........|...|..|...+.............-----.x
........-----..|...|......--+-...|...|..
x----...|...|+------..{...|..|...+...|..
x|..+...|...|.............|..|...|...|..
.|..|...|...|-+-.....---+-------------.x
.----...--+--..|..-+-|..................
...|........|..|..|..|----....--------.x
...|..T.....----..|..|...+....|......|..
...|-....{........|..|...|....+......|x.
...--..-....T.....--------....|......|x.
.......--.....................----------
.xxxx-----xxxxxxxxxxxxxxxxxx------------
xxxx-------xxxxxxxxxxxxxxx--------------
"""


@register("minetn-6")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minetn-6.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "inaccessibles")

    # Map extends the full height of the playable area in order to
    # prevent any of the cavern fill from getting cut off by walls of
    # the town buildings (the C comment).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="-",
        smoothed=True,
        joined=True,
        lit=1,
        walled=True,
    )

    D.map_(des, map=_MAP, halign="center", valign="top")

    D.region(
        des,
        Selection(des.map.width, des.map.height).area(0, 0, 39, 19),
        "lit",
    )

    # stairs can generate 1 column left or right inside the map, in
    # case the randomly generated mines layout doesn't extend outside
    # the map (the C comment).  C: only the region is level
    # coordinates; the excludes convert through get_location (the
    # minetn-1 note) -- on the (21,1) frame they land one column left
    # / right of the town's own footprint.
    D.levregion(
        des,
        type="stair-up",
        region=(1, 3, 21, 19),
        region_islev=1,
        exclude=(1, 0, 39, 18),
    )
    D.levregion(
        des,
        type="stair-down",
        region=(60, 3, 75, 19),
        region_islev=1,
        exclude=(0, 0, 38, 18),
    )

    D.region(
        des,
        Selection(des.map.width, des.map.height).area(13, 7, 14, 8),
        "unlit",
    )
    D.region(des, region=(9, 9, 11, 11), lit=1, type="candle shop", filled=1)
    D.region(des, region=(16, 6, 18, 8), lit=1, type="tool shop", filled=1)
    D.region(des, region=(23, 3, 25, 5), lit=1, type="shop", filled=1)
    D.region(des, region=(22, 14, 24, 15), lit=1, type=_monkfoodshop(des), filled=1)
    D.region(des, region=(31, 14, 36, 16), lit=1, type="temple", filled=1)
    D.altar(des, x=35, y=15, align=_ALIGN1, type="shrine")

    for dx, dy, state in (
        (5, 4, "closed"),
        (4, 10, "locked"),
        (10, 4, "closed"),
        (10, 12, "closed"),
        (13, 9, "locked"),
        (14, 11, "locked"),
        (19, 7, "closed"),
        (19, 12, "closed"),
        (24, 6, "closed"),
        (24, 11, "closed"),
        (25, 14, "closed"),
        (28, 6, "closed"),
        (28, 8, "locked"),
        (30, 15, "closed"),
        (31, 5, "closed"),
        (35, 5, "closed"),
        (33, 9, "closed"),
    ):
        D.door(des, state=state, x=dx, y=dy)

    for _i in range(6):
        D.monster(des, id="gnome")
    D.monster(des, id="gnome", x=14, y=8)
    D.monster(des, id="gnome lord", x=14, y=7)
    D.monster(des, id="gnome", x=27, y=10)
    D.monster(des, id="gnome lord")
    D.monster(des, id="gnome lord")
    for _i in range(3):
        D.monster(des, id="dwarf")
    D.monster(des, id="dwarf", peaceful=1)
    D.monster(des, id="dwarf", peaceful=1)
    D.monster(des, id="gnome", peaceful=1)
    D.monster(des, id="gnome", peaceful=1)
    D.monster(des, id="hobbit", peaceful=1)
    D.monster(des, id="goblin", peaceful=1)
    D.monster(des, id="kobold", peaceful=1)
    D.monster(des, id="dog", peaceful=1)
    D.monster(des, id="watchman", peaceful=1)
    D.monster(des, id="watchman", peaceful=1)
    D.monster(des, id="watchman", peaceful=1)
    D.monster(des, id="watch captain", peaceful=1)
    D.monster(des, id="watch captain", peaceful=1)
