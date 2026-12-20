"""``dat/tower3.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: Vlad's Tower, bottom stage).

The solidfill shell, the 19x13 ``halign="half-left", valign="center"``
fragment, the ten (UNSHUFFLED) niches, the branch levregion, the
ladder, the locked entry door, the dragon and the two positional
random monsters + the six plain random ones, the four object + trap
pairs on the niches and the non_diggable 19x13 wall.

Lua -> Python notes:

  - ``des.level_init({ style = "solidfill", fg = " " })`` carries NO
    ``lit``: C's BOOL_RANDOM default draws rn2(2) (lspo_level_init
    3870) -- the port's level_init does the same.
  - ``local place = {...}`` carries NO ``shuffle`` here (unlike
    tower1 / tower2) -- the ten niches stay in the dat's order.
  - ``des.monster({ x=12, y=04 })`` is a monster TABLE with only a
    coordinate: C's lspo_monster leaves both id and class at NON_PM,
    so create_monster's random arm (makemon(None)) picks the species.
  - ``des.object("long sword", place[4])`` / ``des.trap({ coord =
    place[4] })`` are the positional Lua forms whose second argument
    is a ``{x, y}`` table; the port passes x= / y= (the trap has NO
    type -- C's rndtrap draw).
  - The fragment is 19 wide, 13 tall and carries TRAILING SPACES in
    the dat; stripped here and re-padded with ljust(19) (the
    Wave-169 / 171 rule: the padded width is the fragment's wid).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/tower3.lua's map fragment -- 19 wide, 13 tall (the table form,
# halign="half-left", valign="center").  NO leading newline (the
# Wave-156 rule); the trailing spaces are re-padded by ljust(19).
_MAP_ROWS = (
    "    --- --- ---",
    "    |.| |.| |.|",
    "  ---S---S---S---",
    "  |.S.........S.|",
    "-----.........-----",
    "|...|.........+...|",
    "|.---.........---.|",
    "|.|.S.........S.|.|",
    "|.---S---S---S---.|",
    "|...|.|.|.|.|.|...|",
    "---.---.---.---.---",
    "  |.............|",
    "  ---------------",
)

_MAP = "\n".join(r.ljust(19) for r in _MAP_ROWS) + "\n"

# C: the ten niches, in the Lua's order (NO shuffle in this dat).
_PLACE: Tuple[Tuple[int, int], ...] = (
    (5, 1),
    (9, 1),
    (13, 1),
    (3, 3),
    (15, 3),
    (3, 7),
    (15, 7),
    (5, 9),
    (9, 9),
    (13, 9),
)


@register("tower3")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/tower3.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "solidify")
    D.map_(des, map=_MAP, halign="half-left", valign="center")

    place = _PLACE

    D.levregion(des, type="branch", region=(2, 5, 2, 5))
    D.ladder(des, dir="up", x=5, y=7)
    # Entry door is, of course, locked
    D.door(des, state="locked", x=14, y=5)
    # Let's put a dragon behind the door, just for the fun...
    D.monster(des, id="D", x=13, y=5)
    D.monster(des, x=12, y=4)
    D.monster(des, x=12, y=6)
    for _ in range(6):
        D.monster(des)
    D.object_(des, id="long sword", x=place[3][0], y=place[3][1])
    D.trap(des, x=place[3][0], y=place[3][1])
    D.object_(des, id="lock pick", x=place[0][0], y=place[0][1])
    D.trap(des, x=place[0][0], y=place[0][1])
    D.object_(des, id="elven cloak", x=place[1][0], y=place[1][1])
    D.trap(des, x=place[1][0], y=place[1][1])
    D.object_(des, id="blindfold", x=place[2][0], y=place[2][1])
    D.trap(des, x=place[2][0], y=place[2][1])
    # Walls in the tower are non diggable
    D.non_diggable(des, _area(des, 0, 0, 18, 12))


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
