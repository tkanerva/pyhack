"""``dat/Kni-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Knight's quest LOCATE level (the Isle of Glass): the double
``level_init`` mines shell with ``bg="P"``, the 40x12 fragment, the two
region rows (the lit whole-fragment area and the ``temple`` irregular
room with ``filled=2``), the up / down stairs, the neutral shrine
altar, the fifteen random objects, the 45 ``magic`` traps + the seven
random ``anti magic`` sinkholes, and the quasit / ochre-jelly crowd
(with the ``{class="i"}`` and two ``{class="j"}`` class rows).

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init -- the upstream "lit field" pattern; the Wave-172
    double-init lesson).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2)
    (lspo_level_init 3870 defaults a missing lit to BOOL_RANDOM).  The
    port runs the call too (the Wave-185 fix); the SECOND (mines) is
    the observable shape and overwrites the first fill.

  - The fragment is 40 wide, 12 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  No row is padded.  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 40) // 2) = 2 + 18 = 20 -> EVEN -> the
    Wave-158 odd-bump -> 21; ystart = 2 + ((20 - 2 - 12) // 2) = 2 + 3
    = 5 -> ODD -> no bump.  The final origin is (21, 5) -- MEASURED.
    Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Kni-loca``); the
    module name drops the hyphen (the soko rule): kniloca.

  - Every ``des.monster`` row carries ``peaceful=0`` (C's table form:
    an explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson).  The
    ``{class="i"}`` / ``{class="j"}`` rows are the class-glyph form
    (the ``class_=`` kwarg): 'i' is the INVISIBLE class (the quasit's
    own class) and 'j' the JELLY class (the ochre jelly's).

  - The altar is ``align="neutral", type="shrine"``: C's AM_SPLEV_NCAL
    literal (a NEUTRAL altar); the SHRINE arm (the AM_SHRINE bit / the
    priestini call, 2474-2486) is the standing named skip (the des.py
    altar docstring).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Kni-loca.lua's map fragment -- 40 wide, 12 tall, no padding.
_MAP_ROWS = (
    "xxxxxxxxx......xxxx...........xxxxxxxxxx",
    "xxxxxxx.........xxx.............xxxxxxxx",
    "xxxx..............................xxxxxx",
    "xx.................................xxxxx",
    "....................................xxxx",
    ".......................................x",
    "........................................",
    "xx...................................xxx",
    "xxxx..............................xxxxxx",
    "xxxxxx..........................xxxxxxxx",
    "xxxxxxxx.........xx..........xxxxxxxxxxx",
    "xxxxxxxxx.......xxxxxx.....xxxxxxxxxxxxx",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the two region rows, in the Lua's order: the lit whole-fragment
# area, then the temple table row (lit, type, filled).
_REGIONS: Tuple[Tuple[Any, ...], ...] = (
    ("area", 0, 0, 39, 11, "lit"),
    ("table", 9, 2, 27, 9, 1, "temple", 2),
)

# C: the 45 pinned magic traps, in the Lua's order (South, West,
# North).
_MAGIC_TRAPS: Tuple[Tuple[int, int], ...] = (
    (8, 11),
    (9, 11),
    (10, 11),
    (11, 11),
    (12, 11),
    (13, 11),
    (14, 11),
    (15, 11),
    (16, 11),
    (20, 11),
    (21, 11),
    (22, 11),
    (23, 11),
    (24, 11),
    (25, 11),
    (26, 11),
    (27, 11),
    (28, 11),
    (0, 3),
    (0, 4),
    (0, 5),
    (0, 6),
    (6, 0),
    (7, 0),
    (8, 0),
    (9, 0),
    (10, 0),
    (11, 0),
    (12, 0),
    (13, 0),
    (14, 0),
    (19, 0),
    (20, 0),
    (21, 0),
    (22, 0),
    (23, 0),
    (24, 0),
    (25, 0),
    (26, 0),
    (27, 0),
    (28, 0),
    (29, 0),
    (30, 0),
    (31, 0),
    (32, 0),
)

_ANTI_MAGIC_TRAPS = 7
_OBJECTS = 15

# C: the monster rows, in the Lua's order: 17 quasits, the 'i' class
# row, one 'j' class row, seven ochre jellies and one closing 'j' row.
_QUASITS = 17
_OCHRE_JELLIES = 7


@register("Kni-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Kni-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls.  C's fill is
    # overwritten by the mines init, but the call is NOT free:
    # splev_initlev 2992-2993 resolves the omitted ``lit`` with
    # rn2(2), so C's stream has one draw here.  The port runs
    # the call (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "hardfloor")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="P",
        smoothed=False,
        joined=True,
        lit=1,
        walled=False,
    )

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
            )
    # Stairs
    D.stair(des, dir="up", x=38, y=0)
    D.stair(des, dir="down", x=18, y=5)
    # The altar atop the Tor and its attendant (creating altar makes
    # the priest).
    D.altar(des, x=17, y=5, align="neutral", type="shrine")
    # Objects
    for _ in range(_OBJECTS):
        D.object_(des)
    # Random traps
    # All of the avenues are guarded by magic except for the East.
    for x, y in _MAGIC_TRAPS:
        D.trap(des, type="magic", x=x, y=y)
    # Even so, there are magic "sinkholes" around.
    for _ in range(_ANTI_MAGIC_TRAPS):
        D.trap(des, type="anti magic")
    # Random monsters.
    for _ in range(_QUASITS):
        D.monster(des, id="quasit", peaceful=0)
    D.monster(des, class_="i", peaceful=0)
    D.monster(des, class_="j", peaceful=0)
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
