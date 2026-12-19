"""``dat/medusa-1.lua`` hand-ported (PLAN-SPLEV.md §6 row 7, option D).

Medusa's island -- the first of the four Medusa hall programs: a
solidfill shell plus the 75x20 fragment, the lit/unlit region pair, the
downstairs-room ``arrival_room``, the two teleport regions (down to the
up-stairs island, up to Medusa's island), the up / down stairs, the
four doors, the branch levregion with the Medusa-building exclusion,
the non_diggable wall, the Perseus statue (with its percent-gated
contents), the seven empty statues, the random objects, the random and
board traps, and the monster crowd (Medusa asleep on the down stair,
the eels / jellyfish / water trolls, the two 'S' class guards and the
random tail).

Lua -> Python notes:

  - The fragment is 75 wide, 20 tall (MEASURED against the dat file --
    the Wave-163 byte-exact probe); the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 75) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1
    (ODD, no bump); 1 + 20 = 21 <= ROWNO so the overflow arm does NOT
    fire (the "ysize == ROWNO -> start at 0" arm needs ysize == 21,
    not 20).
    The final origin is (3, 1) (C: 6201-6248) -- the FIRST medusa
    origin that is not (3,3); MEASURED, not derived (the Wave-161
    rule), and the pin reads it back.  Every Lua coordinate is
    FRAGMENT-RELATIVE (C's get_location adds gx.xstart / gy.ystart).

  - ``des.monster({class='S'})`` is the 1-char CLASS glyph form (the
    port's ``class_=`` kwarg): mkclass over S_SNAKE, the two locked
    guards on the board traps.  ``des.monster("Medusa")`` resolves
    through name_to_monplus (PM_MEDUSA).

  - The Perseus statue's contents callback carries C's four percent
    gates verbatim; the object personal name (C's oname) is a named
    SKIP -- the port has no object-name field (the des.py docstring's
    standing row).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/medusa-1.lua's map fragment -- 75 wide, 20 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}.}}}}}..}}}}}......}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}....}}}...}}}}}
}...}}.....}}}}}....}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}...............}
}....}}}}}}}}}}....}}}..}}}}}}}}}}}.......}}}}}}}}}}}}}}}}..}}.....}}}...}}
}....}}}}}}}}.....}}}}..}}}}}}.................}}}}}}}}}}}.}}}}.....}}...}}
}....}}}}}}}}}}}}.}}}}.}}}}}}.-----------------.}}}}}}}}}}}}}}}}}.........}
}....}}}}}}}}}}}}}}}}}}.}}}...|...............S...}}}}}}}}}}}}}}}}}}}....}}
}.....}.}}....}}}}}}}}}.}}....--------+--------....}}}}}}..}}}}}}}}}}}...}}
}......}}}}..}}}}}}}}}}}}}........|.......|........}}}}}....}}}}}}}}}}}}}}}
}.....}}}}}}}}}}}}}}}}}}}}........|.......|........}}}}}...}}}}}}}}}.}}}}}}
}.....}}}}}}}}}}}}}}}}}}}}....--------+--------....}}}}}}.}.}}}}}}}}}}}}}}}
}......}}}}}}}}}}}}}}}}}}}}...S...............|...}}}}}}}}}}}}}}}}}.}}}}}}}
}.......}}}}}}}..}}}}}}}}}}}}.-----------------.}}}}}}}}}}}}}}}}}....}}}}}}
}........}}.}}....}}}}}}}}}}}}.................}}}}}..}}}}}}}}}.......}}}}}
}.......}}}}}}}......}}}}}}}}}}}}}}.......}}}}}}}}}.....}}}}}}...}}..}}}}}}
}.....}}}}}}}}}}}.....}}}}}}}}}}}}}}}}}}}}}}.}}}}}}}..}}}}}}}}}}....}}}}}}}
}}..}}}}}}}}}}}}}....}}}}}}}}}}}}}}}}}}}}}}...}}..}}}}}}}.}}.}}}}..}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
"""


@register("medusa-1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/medusa-1.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noteleport")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 74, 19), "lit")
    D.region(des, _area(des, 31, 7, 45, 7), "unlit")
    # make the downstairs room a real room to control arriving monsters,
    # and also as a fixup_special hack; the first room defined on
    # Medusa's level receives some statues
    D.region(des, region=(35, 9, 41, 10), lit=0, type="ordinary", arrival_room=True)
    D.region(des, _area(des, 31, 12, 45, 12), "unlit")

    # Teleport: down to up stairs island, up to Medusa's island
    D.teleport_region(des, region=(1, 1, 5, 17), dir="down")
    D.teleport_region(des, region=(26, 4, 50, 15), dir="up")

    # Stairs
    D.stair(des, dir="up", x=5, y=14)
    D.stair(des, dir="down", x=36, y=10)

    # Doors
    D.door(des, state="closed", x=46, y=7)
    D.door(des, state="locked", x=38, y=8)
    D.door(des, state="locked", x=38, y=11)
    D.door(des, state="closed", x=30, y=12)

    # Branch, not allowed inside Medusa's building.
    D.levregion(des, region=(1, 0, 79, 20), exclude=(30, 6, 46, 13), type="branch")

    # Non diggable walls
    D.non_diggable(des, _area(des, 30, 6, 46, 13))

    # Objects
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
        x=36,
        y=10,
        buc="uncursed",
        montype="knight",
        historic=1,
        male=1,
        contents=_perseus_contents,
    )

    # Specifying explicit contents forces them to be empty.
    for _i in range(7):
        D.object_(des, id="statue", contents=0)
    for _i in range(7):
        D.object_(des)

    # Random traps
    for _i in range(5):
        D.trap(des)
    D.trap(des, type="board", x=38, y=7)
    D.trap(des, type="board", x=38, y=12)

    # Random monsters
    D.monster(des, id="Medusa", x=36, y=10, asleep=1)
    D.monster(des, id="giant eel", x=11, y=6)
    D.monster(des, id="giant eel", x=23, y=13)
    D.monster(des, id="giant eel", x=29, y=2)
    D.monster(des, id="jellyfish", x=2, y=3)
    D.monster(des, id="jellyfish", x=0, y=8)
    D.monster(des, id="jellyfish", x=4, y=18)
    D.monster(des, id="water troll", x=51, y=3)
    D.monster(des, id="water troll", x=64, y=11)
    D.monster(des, class_="S", x=38, y=7)
    D.monster(des, class_="S", x=38, y=12)
    for _i in range(10):
        D.monster(des)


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
