"""``dat/medusa-4.lua`` hand-ported (PLAN-SPLEV.md §6 row 7, option D).

Medusa's palace -- the fourth Medusa hall program: "the Medusa rules
some slithery monsters from her 'palace', with a yellow dragon nesting
in the backyard".  A solidfill shell plus the 76x21 fragment (the
FULL-HEIGHT form: ystart = 0 after the bump, no overflow), the four
downstairs-eligible room centres (``place``), the two random picks
(medloc / altloc), the lit region, the irregular leaderboard-statue
room, the two teleport regions + the stair-up levregion, the down
stair on medloc, the seven locked doors, the branch levregion, the
non_diggable wall, the crystal ball, the Perseus statue on medloc
(percent-gated contents), the altloc statue + the six empty statues +
the random tail, the seven random traps, Medusa asleep on medloc, the
kraken, the nesting yellow dragon (+ the percent-gated baby dragons
and eggs), the water crowd, the fourteen 'S' snake guards and the
naga hatchling / adult pairs.

Lua -> Python notes:

  - The fragment is 76 wide, 21 tall (MEASURED against the dat file --
    the Wave-163 byte-exact probe); the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 21) // 2) = 2 + (-2) = 0
    (EVEN -> the bump -> 1); the overflow arm (1 + 21 > 21) ->
    ystart = -1, and ysize == ROWNO (21) fires the "start at 0" arm:
    the final origin is (3, 0) (C: 6237-6248) -- MEASURED, not
    derived (the Wave-161 rule); the pin reads it back (the probe's
    first run read (1,0) only while the row-18 width bug made the
    fragment 78 wide, which re-centres x to 0 -> 1).  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - ``place`` / ``medloc`` / ``altloc`` follow medusa-3's shape (the
    selection set + rndcoord(1,1) with the frame conversion back).

  - The dragon's nest block is C's percent gates verbatim: percent(50)
    baby yellow dragon, percent(25) second baby, then the egg + its
    own percent(50) / percent(25) gates.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/medusa-4.lua's map fragment -- 76 wide, 21 tall (the string
# form, centred; the FULL-HEIGHT fragment).  NO leading newline (the
# Wave-156 rule).
_MAP = """}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}........}}}}}}}}}}}}}}}}}}}}}}}..}}}.....}}}}}}}}}}}----|}}}}}
}}}}}}..----------F-.....}}}}}}}}}}}}}}}}..---...}}}}....T.}}}}}}}....|}}}}}
}}}.....|...F......S}}}}....}}}}}}}...}}.....|}}.}}}}}}}......}}}}|......}}}
}}}.....+...|..{...|}}}}}}}}}}}}.....}}}}|...|}}}}}}}}}}}.}}}}}}}}----.}}}}}
}}......|...|......|}}}}}}}}}......}}}}}}|.......}}}}}}}}}}}}}..}}}}}...}}}}
}}|-+--F|-+--....|F|-|}}}}}....}}}....}}}-----}}.....}}}}}}}......}}}}.}}}}}
}}|...}}|...|....|}}}|}}}}}}}..}}}}}}}}}}}}}}}}}}}}....}}}}}}}}....T.}}}}}}}
}}|...}}F...+....F}}}}}}}..}}}}}}}}}}}}}}...}}}}}}}}}}}}}}}}}}}}}}....}}..}}
}}|...}}|...|....|}}}|}....}}}}}}....}}}...}}}}}...}}}}}}}}}}}}}}}}}.....}}}
}}--+--F|-+--....-F|-|....}}}}}}}}}}.T...}}}}....---}}}}}}}}}}}}}}}}}}}}}}}}
}}......|...|......|}}}}}.}}}}}}}}}....}}}}}}}.....|}}}}}}}}}.}}}}}}}}}}}}}}
}}}}....+...|..{...|.}}}}}}}}}}}}}}}}}}}}}}}}}}.|..|}}}}}}}......}}}}...}}}}
}}}}}}..|...F......|...}}}}}}}}}}..---}}}}}}}}}}--.-}}}}}....}}}}}}....}}}}}
}}}}}}}}-----S----F|....}}}}}}}}}|...|}}}}}}}}}}}}...}}}}}}...}}}}}}..}}}}}}
}}}}}}}}}..............T...}}}}}.|.......}}}}}}}}}}}}}}..}...}.}}}}....}}}}}
}}}}}}}}}}....}}}}...}...}}}}}.......|.}}}}}}}}}}}}}}.......}}}}}}}}}...}}}}
}}}}}}}}}}..}}}}}}}}}}.}}}}}}}}}}-..--.}}}}}}}}..}}}}}}..T...}}}..}}}}}}}}}}
}}}}}}}}}...}}}}}}}}}}}}}}}}}}}}}}}...}}}}}}}....}}}}}}}.}}}..}}}...}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}.}}}}}}....}}}}}}}}}}}}}}}}}}}...}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
"""

# C: local place = selection.new(); place:set(04,08); place:set(10,04);
# place:set(10,08); place:set(10,12) -- FRAGMENT-RELATIVE.
_PLACE = ((4, 8), (10, 4), (10, 8), (10, 12))


@register("medusa-4")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/medusa-4.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "noteleport", "mazelevel")

    D.map_(des, _MAP)

    # place handling is similar to medusa-3.lua except that there are 4
    # downstairs-eligible rooms rather than 3, and only 2 of them are used
    place = Selection(des.map.width, des.map.height)
    for x, y in _PLACE:
        ax, ay = cvt_to_abscoord(des.frame, x, y)
        place.set(ax, ay)

    # location of Medusa and downstairs and Perseus's statue
    medloc = _rel(des, place.rndcoord(des.rng, removeit=True))
    # specific location for some other statue in a different
    # downstairs-eligible room, to prevent object detection from
    # becoming a trivial way to pinpoint Medusa's location
    altloc = _rel(des, place.rndcoord(des.rng, removeit=True))

    D.region(des, _area(des, 0, 0, 74, 19), "lit")
    # fixup_special hack: The first "room" region in Medusa levels gets
    # filled with some leaderboard statues, so this needs to be a room;
    # setting irregular=1 will force this
    D.region(des, region=(13, 3, 18, 13), lit=1, type="ordinary", irregular=1)

    D.teleport_region(des, region=(64, 1, 74, 17), dir="down")
    D.teleport_region(des, region=(2, 2, 18, 13), dir="up")

    D.levregion(des, region=(67, 1, 74, 20), type="stair-up")

    # place the downstairs at the same spot where Medusa will be placed
    D.stair(des, dir="down", coord=medloc)

    D.door(des, state="locked", x=4, y=6)
    D.door(des, state="locked", x=4, y=10)
    D.door(des, state="locked", x=8, y=4)
    D.door(des, state="locked", x=8, y=12)
    D.door(des, state="locked", x=10, y=6)
    D.door(des, state="locked", x=10, y=10)
    D.door(des, state="locked", x=12, y=8)

    D.levregion(des, region=(27, 0, 79, 20), type="branch")

    D.non_diggable(des, _area(des, 1, 1, 22, 14))

    #
    D.object_(des, id="crystal ball", x=7, y=8)

    # same spot as Medusa plus downstairs
    def _perseus_contents(_o):
        if _percent(des, 75):
            D.object_(des, id="shield of reflection", buc="cursed", spe=0)
        if _percent(des, 25):
            D.object_(des, id="levitation boots", spe=0)
        if _percent(des, 50):
            D.object_(des, id="scimitar", buc="blessed", spe=2)
        if _percent(des, 50):
            D.object_(des, id="sack")

    # SKIP: sp_lev.c 3699-3713 — needs objname — the statue's personal name ("Perseus", C's oname; the standing des.py row's token)
    D.object_(
        des,
        id="statue",
        coord=medloc,
        buc="uncursed",
        montype="knight",
        historic=1,
        male=1,
        contents=_perseus_contents,
    )

    # first random statue is in one of the designated stair rooms but
    # not the one with Medusa plus downstairs
    D.object_(des, id="statue", coord=altloc, contents=0)
    for _i in range(6):
        D.object_(des, id="statue", contents=0)
    for _i in range(8):
        D.object_(des)

    for _i in range(7):
        D.trap(des)

    # place Medusa before placing other monsters so that they won't be
    # able to unintentionally steal her spot on the downstairs
    D.monster(des, id="Medusa", coord=medloc, asleep=1)
    D.monster(des, id="kraken", x=7, y=7)

    # the nesting dragon
    D.monster(des, id="yellow dragon", x=5, y=4, asleep=1)
    if _percent(des, 50):
        D.monster(des, id="baby yellow dragon", x=4, y=4, asleep=1)
    if _percent(des, 25):
        D.monster(des, id="baby yellow dragon", x=4, y=5, asleep=1)
    D.object_(des, id="egg", x=5, y=4, montype="yellow dragon")
    if _percent(des, 50):
        D.object_(des, id="egg", x=5, y=4, montype="yellow dragon")
    if _percent(des, 25):
        D.object_(des, id="egg", x=5, y=4, montype="yellow dragon")

    D.monster(des, id="giant eel")
    D.monster(des, id="giant eel")
    D.monster(des, id="jellyfish")
    D.monster(des, id="jellyfish")
    for _i in range(14):
        D.monster(des, id="S")
    for _i in range(4):
        D.monster(des, id="black naga hatchling")
        D.monster(des, id="black naga")


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold


def _rel(des: "Des", pt):
    """C: l_selection_rndcoord's frame subtraction (nhlsel.c 413-421)
    -- the absolute pick becomes the fragment-relative coordinate the
    des layer's coord= arms add back."""
    if pt is None:
        return None
    return cvt_to_relcoord(des.frame, pt[0], pt[1])


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
