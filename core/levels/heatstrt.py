"""``dat/Hea-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Healer's quest START level: the solidfill shell plus the 76x20
fragment, the chance=10 P->. forest-floor replace_terrain, the lit
region, the down stair, the branch levregion, the neutral altar, the
twelve doors, Hippocrates (with his silver dagger through the inventory
callback), his treasure chest, the eight attendants, the whole-fragment
non_diggable wall, the six random traps, and the siege crowd.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the Wave-167 byte-exact probe; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1
    (PYTHON FLOOR DIVISION of a negative -- 1 is ODD, no bump; the
    valley / sanctum shape).  The final origin is (3, 1) -- MEASURED,
    not derived.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Hea-strt``): C builds
    the level name from ``gu.urole.filecode`` ("Hea") + the level name
    (dungeon.c 1151-1152), and the quest dat stems are capitalised.
    The module name drops the hyphen (the soko rule): heatstrt.

  - The ``chance=10`` replace_terrain is C's own region arm
    (lspo_replace_terrain 5060-5153): the region's corners go through
    get_location(ANY_LOC) (frame-relative), and every P (POOL) square
    in it becomes ROOM on an rn2(100) < 10 roll.

  - Hippocrates (PM_HIPPOCRATES) is OUTSIDE the port's player-type
    raise range (archeologist..wizard -- des.py 2613), so the quest
    leaders go through plain ``des.monster`` (C: a quest leader is a
    mons[] entry, NOT an mk_mplayer).  The inventory callback is a
    plain Python callable taking the monster (the port's des.monster
    ``inventory=`` arm, des.py 2522-2541); C's des.object inside it
    lands on the carrying monster (the port's
    ``invent_carrying_monster``).

  - The 1-char ``des.monster(";")`` is the CLASS glyph form (the
    Wave-163 arm); the ``{class="D"}`` / ``{class="S"}`` table rows are
    the same shape through the ``class_=`` kwarg.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Hea-strt.lua's map fragment -- 76 wide, 20 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = r"""PPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPP
PPPP........PPPP.....PPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPP.P..PPPPP......PPPPPPPP
PPP..........PPPP...PPPPP.........................PPPP..PPPPP........PPPPPPP
PP............PPPPPPPP..............................PPP...PPPP......PPPPPPPP
P.....PPPPPPPPPPPPPPP................................PPPPPPPPPPPPPPPPPPPPPPP
PPPP....PPPPPPPPPPPP...................................PPPPP.PPPPPPPPPPPPPPP
PPPP........PPPPP.........-----------------------........PP...PPPPPPP.....PP
PPP............PPPPP....--|.|......S..........S.|--.....PPPP.PPPPPPP.......P
PPPP..........PPPPP.....|.S.|......-----------|S|.|......PPPPPP.PPP.......PP
PPPPPP......PPPPPP......|.|.|......|...|......|.|.|.....PPPPPP...PP.......PP
PPPPPPPPPPPPPPPPPPP.....+.|.|......S.\.S......|.|.+......PPPPPP.PPPP.......P
PPP...PPPPP...PPPP......|.|.|......|...|......|.|.|.......PPPPPPPPPPP.....PP
PP.....PPP.....PPP......|.|S|-----------......|.S.|......PPPPPPPPPPPPPPPPPPP
PPP..PPPPP...PPPP.......--|.S..........S......|.|--.....PPPPPPPPP....PPPPPPP
PPPPPPPPPPPPPPPP..........-----------------------..........PPPPP..........PP
PPPPPPPPPPPPPPPPP........................................PPPPPP............P
PPP.............PPPP...................................PPP..PPPP..........PP
PP...............PPPPP................................PPPP...PPPP........PPP
PPP.............PPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPP....PPPPPP
PPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPP
"""

# C: the twelve doors, in the Lua's order.
_DOORS = (
    ("locked", 24, 10),
    ("closed", 26, 8),
    ("closed", 27, 12),
    ("locked", 28, 13),
    ("closed", 35, 7),
    ("locked", 35, 10),
    ("locked", 39, 10),
    ("closed", 39, 13),
    ("locked", 46, 7),
    ("closed", 47, 8),
    ("closed", 48, 12),
    ("locked", 50, 10),
)

# C: the eight intern guards for the audience chamber, in the Lua's
# order.
_ATTENDANTS = (
    (29, 8),
    (29, 9),
    (29, 10),
    (29, 11),
    (40, 9),
    (40, 10),
    (40, 11),
    (40, 13),
)

# C: the siege crowd's class rows, in the Lua's order: the positional
# ";" string row (NO peaceful= -- C's BOOL_RANDOM default), then the
# {class="D", peaceful=0} x5 and {class="S", peaceful=0} x5 table rows
# (C: 2127-2131 -- an explicit peaceful overrides makemon's default and
# re-runs set_malign).
_CLASS_ROWS = ("D", "D", "D", "D", "D", "S", "S", "S", "S", "S")


@register("Hea-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Hea-strt.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")
    D.map_(des, _MAP)

    # The forest floor: the P (POOL) squares become floor at 10%.
    D.replace_terrain(
        des, region=(1, 1, 74, 18), fromterrain="P", toterrain=".", chance=10
    )

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    # Stairs
    D.stair(des, dir="down", x=37, y=9)
    # Portal arrival point
    D.levregion(des, type="branch", region=(4, 12, 4, 12))
    # altar for the Temple
    D.altar(des, x=32, y=9, align="neutral", type="altar")
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Hippocrates

    def _hippocrates_inventory(_mon):
        D.object_(des, id="silver dagger", spe=5)

    D.monster(des, id="Hippocrates", coord=(37, 10), inventory=_hippocrates_inventory)
    # The treasure of Hippocrates
    D.object_(des, id="chest", x=37, y=10)
    # intern guards for the audience chamber
    for x, y in _ATTENDANTS:
        D.monster(des, id="attendant", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Random traps
    for _ in range(6):
        D.trap(des)
    # Monsters on siege duty.
    for _ in range(10):
        D.monster(des, id="rabid rat")
    D.monster(des, id="giant eel")
    D.monster(des, id="shark")
    D.monster(des, id=";")
    for cls in _CLASS_ROWS:
        D.monster(des, id=cls, peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
