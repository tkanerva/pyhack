"""``dat/medusa-3.lua`` hand-ported (PLAN-SPLEV.md §6 row 7, option D).

"Here you disturb ravens nesting in the trees" -- Medusa's island
variant 3: a solidfill shell plus the 76x20 fragment, the three
downstairs-eligible room centres (``place``), the three random picks
(medloc / altloc / othloc, each REMOVING its point), the lit region,
the arrival_room (the fixup_special leaderboard-statue room), the two
unlit pockets, the three non_diggable walls, the teleport region + the
stair-up levregion, the down stair on medloc, the four doors, the
fountain on othloc, the Perseus statue on medloc (percent-gated
contents), the altloc statue + the six empty statues + the random
tail, the two blank-paper scrolls, the rust / board traps, Medusa
asleep on medloc and the water crowd (the eels / jellyfish / nymphs),
then the thirty ravens.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the Wave-163 byte-exact probe); the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1
    (ODD, no bump; no overflow: 1 + 20 = 21).  The origin is (3, 1) --
    MEASURED, not derived (the Wave-161 rule).  Every Lua coordinate is FRAGMENT-RELATIVE.

  - ``place`` is C's ``selection.new()`` with three ``:set`` points;
    ``place:rndcoord(1,1)`` picks a random member and REMOVES it (C's
    l_selection_rndcoord subtracts the frame back -- nhlsel.c 413-421
    -- so the port converts the absolute pick through
    cvt_to_relcoord before it becomes a ``coord=``).  The three picks
    are medloc (Medusa + down stair + Perseus), altloc (the decoy
    statue) and othloc (the fountain).

  - ``des.feature("fountain", othloc)`` goes through the same
    cvt_to_relcoord (des.feature's coord= adds the frame back).

  - The raven tail is C's ``for i=1,30 do des.monster({id="raven",
    peaceful=0}) end`` -- peaceful=0 (the Lua's 0 is C's BOOL_FALSE).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/medusa-3.lua's map fragment -- 76 wide, 20 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}.}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}.}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}T..T.}}}}}}}}}}}}}}}}}}}}..}}}}}}}}.}}}...}}}}}}}.}}}}}......}}}}}}}
}}}}}}.......T.}}}}}}}}}}}..}}}}..T.}}}}}}...T...T..}}...T..}}..-----..}}}}}
}}}...-----....}}}}}}}}}}.T..}}}}}...}}}}}.....T..}}}}}......T..|...|.T..}}}
}}}.T.|...|...T.}}}}}}}.T......}}}}..T..}}.}}}.}}...}}}}}.T.....+...|...}}}}
}}}}..|...|.}}.}}}}}.....}}}T.}}}}.....}}}}}}.T}}}}}}}}}}}}}..T.|...|.}}}}}}
}}}}}.|...|.}}}}}}..T..}}}}}}}}}}}}}T.}}}}}}}}..}}}}}}}}}}}.....-----.}}}}}}
}}}}}.--+--..}}}}}}...}}}}}}}}}}}}}}}}}}}T.}}}}}}}}}}}}}}}}.T.}........}}}}}
}}}}}.......}}}}}}..}}}}}}}}}.}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}.}}}.}}.T.}}}}}}
}}.T...T...}}}}T}}}}}}}}}}}....}}}}}}}}}}T}}}}}.T}}...}}}}}}}}}}}}}}...}}}}}
}}}...T}}}}}}}..}}}}}}}}}}}.T...}}}}}}}}.T.}.T.....T....}}}}}}}}}}}}}.}}}}}}
}}}}}}}}}}}}}}}....}}}}}}}...}}.}}}}}}}}}}............T..}}}}}.T.}}}}}}}}}}}
}}}}}}}}}}}}}}}}..T..}}}}}}}}}}}}}}..}}}}}..------+--...T.}}}....}}}}}}}}}}}
}}}}.}..}}}}}}}.T.....}}}}}}}}}}}..T.}}}}.T.|...|...|....}}}}}.}}}}}...}}}}}
}}}.T.}...}..}}}}T.T.}}}}}}.}}}}}}}....}}...|...+...|.}}}}}}}}}}}}}..T...}}}
}}}}..}}}.....}}...}}}}}}}...}}}}}}}}}}}}}T.|...|...|}}}}}}}}}}}....T..}}}}}
}}}}}..}}}.T..}}}.}}}}}}}}.T..}}}}}}}}}}}}}}---S-----}}}}}}}}}}}}}....}}}}}}
}}}}}}}}}}}..}}}}}}}}}}}}}}}.}}}}}}}}}}}}}}}}}T..T}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
"""

# C: local place = selection.new(); place:set(08,06); place:set(66,05);
# place:set(46,15) -- FRAGMENT-RELATIVE points (the set arm converts
# them through the frame; the port stores them absolute and converts
# the rndcoord pick back).
_PLACE = ((8, 6), (66, 5), (46, 15))


@register("medusa-3")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/medusa-3.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "noteleport", "mazelevel", "shortsighted")

    D.map_(des, _MAP)

    # each of these spots are inside a distinct room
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
    # location of a fountain, in the remaining of three
    # downstairs-eligible rooms
    othloc = _rel(des, place.rndcoord(des.rng, removeit=True))

    D.region(des, _area(des, 0, 0, 74, 19), "lit")
    # fixup_special hack: the first room defined on a Medusa level gets
    # some leaderboard statues, use arrival_room to force it to be a
    # room even though monsters won't arrive within it
    D.region(des, region=(49, 14, 51, 16), lit=-1, type="ordinary", arrival_room=True)
    D.region(des, _area(des, 7, 5, 9, 7), "unlit")
    D.region(des, _area(des, 65, 4, 67, 6), "unlit")
    D.region(des, _area(des, 45, 14, 47, 16), "unlit")

    # Non diggable walls
    # 4th room has diggable walls as Medusa is never placed there
    D.non_diggable(des, _area(des, 6, 4, 10, 8))
    D.non_diggable(des, _area(des, 64, 3, 68, 7))
    D.non_diggable(des, _area(des, 44, 13, 48, 17))

    # All places are accessible also with jumping, so don't bother
    # restricting the placement when teleporting from levels below this.
    D.teleport_region(des, region=(33, 2, 38, 7), dir="down")
    D.levregion(des, region=(32, 1, 39, 7), type="stair-up")

    # place the downstairs at the same spot where Medusa will be placed
    D.stair(des, dir="down", coord=medloc)

    D.door(des, state="locked", x=8, y=8)
    D.door(des, state="locked", x=64, y=5)
    D.door(des, state="random", x=50, y=13)
    D.door(des, state="locked", x=48, y=15)

    # in one of the three designated rooms, but not the one with Medusa
    # plus downstairs and also not 'altloc' where a random statue will
    # be placed
    D.feature(des, type="fountain", coord=othloc)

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

    # first random statue is in one of the three designated rooms but
    # not the one with Medusa plus downstairs or the one with the
    # fountain
    D.object_(des, id="statue", coord=altloc, contents=0)
    for _i in range(6):
        D.object_(des, id="statue", contents=0)
    for _i in range(8):
        D.object_(des)
    D.object_(des, id="scroll of blank paper", x=48, y=18)
    D.object_(des, id="scroll of blank paper", x=48, y=18)

    #
    D.trap(des, type="rust")
    D.trap(des, type="rust")
    D.trap(des, type="board")
    D.trap(des, type="board")
    D.trap(des)

    # place Medusa before placing other monsters so that they won't be
    # able to unintentionally steal her spot on the downstairs
    D.monster(des, id="Medusa", coord=medloc, asleep=1)
    D.monster(des, id="giant eel")
    D.monster(des, id="giant eel")
    D.monster(des, id="jellyfish")
    D.monster(des, id="jellyfish")
    D.monster(des, id="wood nymph")
    D.monster(des, id="wood nymph")
    D.monster(des, id="water nymph")
    D.monster(des, id="water nymph")

    for _i in range(30):
        D.monster(des, id="raven", peaceful=0)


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
