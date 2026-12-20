"""``dat/Hea-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Healer's quest GOAL level: the solidfill shell plus the 41x12
fragment, the lit region, the up stair, the whole-fragment
non_diggable wall, the quest artefacts (the Staff of Aesculapius +
the wand of lightning at the Cyclops' square), the random objects,
the six random traps, and the underwater siege crowd with the Cyclops
guarding the artefact.

Lua -> Python notes:

  - The fragment is 41 wide, 12 tall (MEASURED against the dat file --
    the Wave-167 byte-exact probe; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 41) // 2) = 19 -> ODD -> no bump; ystart =
    2 + ((20 - 2 - 12) // 2) = 5 -> ODD -> no bump.  The MEASURED
    origin is (19, 5) -- the probe (the Wave-167 rule: MEASURE, never
    derive).  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The dat file calls des.level_init TWICE (solidfill fg="P" first,
    then mines -- the upstream "lit field" pattern).  C runs BOTH,
    and the first is not free: splev_initlev 2992-2993 resolves its
    omitted ``lit`` with rn2(2) (the port keeps the call and the draw
    -- the Wave-185 fix).  The SECOND (mines) is the observable shape
    and overwrites the first fill.

  - The Cyclops (PM_CYCLOPS) is OUTSIDE the port's player-type raise
    range (archeologist..wizard -- des.py 2613), so it goes through
    plain ``des.monster``.  The quest artefact's personal name (C's
    oname) is the standing named skip (the des.py object_ docstring).

  - The 1-char ``{class="r"}`` / ``{class=";"}`` / ``{class="D"}`` /
    ``{class="S"}`` rows are the CLASS glyph form (the Wave-163 arm).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Hea-goal.lua's map fragment -- 41 wide, 12 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """.P....................................PP.
PP.......PPPPPPP....PPPPPPP....PPPP...PP.
...PPPPPPP....PPPPPPP.....PPPPPP..PPP...P
...PP..............................PPP...
..PP..............................PP.....
..PP..............................PPP....
..PPP..............................PP....
.PPP..............................PPPP...
...PP............................PPP...PP
..PPPP...PPPPP..PPPP...PPPPP.....PP...PP.
P....PPPPP...PPPP..PPPPP...PPPPPPP...PP..
PPP..................................PPP.
"""

# C: the siege crowd, in the Lua's order (the Cyclops at the artefact
# square, the three rabid rats, the two "r" rows, the six giant eels,
# the two electric eels, the two sharks, the ";" row, the five "D"
# rows, the ten "S" rows).
_MONSTERS = (
    ("rabid rat", 3),
    ("r", 2),
    ("giant eel", 6),
    ("electric eel", 2),
    ("shark", 2),
    (";", 1),
    ("D", 5),
    ("S", 10),
)


@register("Hea-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Hea-goal.lua."""
    # C: des.level_init({ style = "solidfill", fg = "P" });  -- the
    # FIRST of the file's two level_init calls.  Its fill is overwritten
    # by the mines init, but the call is NOT free: splev_initlev 2992-
    # 2993 resolves the omitted ``lit`` with rn2(2), so C's stream has
    # one draw here.  The port runs it (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg="P")
    D.level_flags(des, "mazelevel")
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
    D.region(des, _area(des, 0, 0, 40, 11), "lit")
    # Stairs
    D.stair(des, dir="up", x=39, y=10)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 40, 11))
    # Objects
    # C's oname ("The Staff of Aesculapius") is the standing named skip
    # (the des.py object_ docstring) -- the artefact's type / spe / BUC
    # are the observable.
    D.object_(
        des,
        id="quarterstaff",
        x=20,
        y=6,
        buc="blessed",
        spe=0,
        name="The Staff of Aesculapius",
    )
    D.object_(des, id="wand of lightning", x=20, y=6)
    for _ in range(14):
        D.object_(des)
    # Random traps
    for _ in range(6):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Cyclops", x=20, y=6, peaceful=0)
    for ident, n in _MONSTERS:
        if ident in ("r", ";", "D", "S"):
            for _ in range(n):
                D.monster(des, id=ident, peaceful=0)
        else:
            for _ in range(n):
                D.monster(des, id=ident)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
