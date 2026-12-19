"""``dat/Hea-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Healer's quest LOCATE level: the solidfill shell plus the 31x10
fragment, the lit region, the temple room, the four doors, the up /
down stairs, the non_diggable pocket, the chaos-aligned shrine altar,
the fifteen random objects, the six random traps, and the underwater
siege crowd.

Lua -> Python notes:

  - The fragment is 31 wide, 10 tall (MEASURED against the dat file --
    the Wave-167 byte-exact probe; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 31) // 2) = 22 -> EVEN -> the Wave-158
    odd-bump -> 25; ystart = 2 + ((20 - 2 - 10) // 2) = 6 -> EVEN ->
    the odd-bump -> 7.  The MEASURED origin is (25, 7) -- the probe
    (the Wave-167 rule: MEASURE, never derive).  Every Lua coordinate
    is FRAGMENT-RELATIVE.

    (The xstart arithmetic: 2 + ((78 - 2 - 31) // 2) = 24 -> EVEN ->
    bump -> 25 -- the port's x_maze_max is 78, not 76.)

  - The dat file calls des.level_init TWICE (solidfill first, then
    mines -- the upstream "kludge to init the level as a lit field"
    pattern, the Kni-strt shape).  C runs both (lspo_level_init 3846-
    3885 just re-fills); the SECOND (mines) is the observable shape
    (mkmap through core.mkmap), so the port DROPS the first solidfill
    call with a note -- the named divergence (a solidfill fill that
    mkmap immediately overwrites).

  - The 1-char ``{class="r"}`` / ``{class=";"}`` / ``{class="D"}`` /
    ``{class="S"}`` rows are the CLASS glyph form (the Wave-163 arm):
    class_ through mkclass.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Hea-loca.lua's map fragment -- 31 wide, 10 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """PPPPPPPPPPPPP.......PPPPPPPPPPP
PPPPPPPP...............PPPPPPPP
PPPP.....-------------...PPPPPP
PPPPP....|.S.........|....PPPPP
PPP......+.|.........|...PPPPPP
PPP......+.|.........|..PPPPPPP
PPPP.....|.S.........|..PPPPPPP
PPPPP....-------------....PPPPP
PPPPPPPP...............PPPPPPPP
PPPPPPPPPPP........PPPPPPPPPPPP
"""

# C: the four doors, in the Lua's order.
_DOORS = (
    ("closed", 9, 4),
    ("closed", 9, 5),
    ("locked", 11, 3),
    ("locked", 11, 6),
)

# C: the underwater siege crowd, in the Lua's order (the eight rabid
# rats, the "r" row, the five giant eels, the two electric eels, the
# kraken, the two sharks, the ";" row, the five "D" rows, the nine
# "S" rows).
_MONSTERS = (
    ("rabid rat", 1),
    ("rabid rat", 2),
    ("rabid rat", 3),
    ("rabid rat", 4),
    ("rabid rat", 5),
    ("rabid rat", 6),
    ("rabid rat", 7),
    ("rabid rat", 8),
    ("r", 1),
    ("giant eel", 1),
    ("giant eel", 2),
    ("giant eel", 3),
    ("giant eel", 4),
    ("giant eel", 5),
    ("electric eel", 1),
    ("electric eel", 2),
    ("kraken", 1),
    ("shark", 1),
    ("shark", 2),
    (";", 1),
    (";", 2),
    ("D", 5),
    ("S", 9),
)


@register("Hea-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Hea-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Kni-strt pattern).
    D.level_flags(des, "mazelevel", "hardfloor")
    # The mines init (the file's second level_init -- the "lit field"
    # shape; C runs both, mkmap wins).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="P",
        smoothed=True,
        joined=True,
        lit=1,
        walled=False,
    )
    D.map_(des, _MAP)
    # Dungeon Description
    D.region(des, _area(des, 0, 0, 30, 9), "lit")
    D.region(des, region=(12, 3, 20, 6), lit=1, type="temple", filled=1)
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Stairs
    D.stair(des, dir="up", x=4, y=4)
    D.stair(des, dir="down", x=20, y=6)
    # Non diggable walls
    D.non_diggable(des, _area(des, 11, 2, 21, 7))
    # Altar in the temple.
    D.altar(des, x=13, y=5, align="chaos", type="shrine")
    # Objects
    for _ in range(15):
        D.object_(des)
    # Random traps
    for _ in range(6):
        D.trap(des)
    # Random monsters.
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
