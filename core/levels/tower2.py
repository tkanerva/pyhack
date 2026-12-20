"""``dat/tower2.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: Vlad's Tower, middle stage).

The solidfill shell, the 15x11 ``halign="half-left", valign="center"``
fragment, the shuffled ten niches, the ladder pair, the two locked
doors, the monsters / chests / items placed on the shuffled niches,
the shuffled spellbook pick and the non_diggable 15x11 wall.

Lua -> Python notes:

  - ``des.level_init({ style = "solidfill", fg = " " })`` carries NO
    ``lit``: C's BOOL_RANDOM default draws rn2(2) (lspo_level_init
    3870) -- the port's level_init does the same.
  - ``shuffle(place)`` is nhlib.lua's Knuth downward shuffle
    (``rng.randint(2, i) - 1``); ``shuffle(spbooks)`` is the same on
    the seven spellbook names.
  - ``des.monster("&", place[10])`` / ``des.object("...", place[7])``
    are the positional Lua forms whose second argument is a ``{x, y}``
    table; the port passes x= / y=.
  - ``des.object({ id = "chest", coord=place[5], contents=function()
    des.object("amulet of life saving") end })``: the container
    contents callback runs on the port's container_stack.
  - The fragment is 15 wide, 11 tall and carries TRAILING SPACES in
    the dat; stripped here and re-padded with ljust(15) (the
    Wave-169 / 171 rule: the padded width is the fragment's wid).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/tower2.lua's map fragment -- 15 wide, 11 tall (the table form,
# halign="half-left", valign="center").  NO leading newline (the
# Wave-156 rule); the trailing spaces are re-padded by ljust(15).
_MAP_ROWS = (
    "  --- --- ---",
    "  |.| |.| |.|",
    "---S---S---S---",
    "|.S.........S.|",
    "---.------+----",
    "  |......|..|",
    "--------.------",
    "|.S......+..S.|",
    "---S---S---S---",
    "  |.| |.| |.|",
    "  --- --- ---",
)

_MAP = "\n".join(r.ljust(15) for r in _MAP_ROWS) + "\n"

# C: the ten niches, in the Lua's order (shuffled before use).
_PLACE: Tuple[Tuple[int, int], ...] = (
    (3, 1),
    (7, 1),
    (11, 1),
    (1, 3),
    (13, 3),
    (1, 7),
    (13, 7),
    (3, 9),
    (7, 9),
    (11, 9),
)

# C: the seven spellbook names, in the Lua's order (shuffled; the
# program then reads spbooks[1]).
_SPBOOKS: Tuple[str, ...] = (
    "spellbook of invisibility",
    "spellbook of cone of cold",
    "spellbook of create familiar",
    "spellbook of clairvoyance",
    "spellbook of charm monster",
    "spellbook of stone to flesh",
    "spellbook of polymorph",
)


def _shuffle(des: "Des", lst: List[Any]) -> None:
    """C: nhlib.lua's ``shuffle(list)`` -- the Knuth downward shuffle
    ``for i = #list, 2, -1 do j = math.random(i) end`` (the port's
    ``randint(2, i) - 1`` is the 1-based j)."""
    for i in range(len(lst), 1, -1):
        j = des.rng.randint(2, i) - 1
        lst[i - 1], lst[j] = lst[j], lst[i - 1]


@register("tower2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/tower2.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "solidify")
    D.map_(des, map=_MAP, halign="half-left", valign="center")

    place: List[Tuple[int, int]] = list(_PLACE)
    _shuffle(des, place)

    D.ladder(des, dir="up", x=11, y=5)
    D.ladder(des, dir="down", x=3, y=7)
    D.door(des, state="locked", x=10, y=4)
    D.door(des, state="locked", x=9, y=7)
    D.monster(des, id="&", x=place[9][0], y=place[9][1])
    D.monster(des, id="&", x=place[0][0], y=place[0][1])
    D.monster(des, id="hell hound pup", x=place[1][0], y=place[1][1])
    D.monster(des, id="hell hound pup", x=place[2][0], y=place[2][1])
    D.monster(des, id="winter wolf", x=place[3][0], y=place[3][1])

    def _life_saving(_container: Any) -> None:
        D.object_(des, id="amulet of life saving")

    def _strangulation(_container: Any) -> None:
        D.object_(des, id="amulet of strangulation")

    D.object_(
        des,
        id="chest",
        x=place[4][0],
        y=place[4][1],
        contents=_life_saving,
    )
    D.object_(
        des,
        id="chest",
        x=place[5][0],
        y=place[5][1],
        contents=_strangulation,
    )
    D.object_(des, id="water walking boots", x=place[6][0], y=place[6][1])
    D.object_(des, id="crystal plate mail", x=place[7][0], y=place[7][1])

    spbooks: List[str] = list(_SPBOOKS)
    _shuffle(des, spbooks)
    D.object_(des, id=spbooks[0], x=place[8][0], y=place[8][1])

    # Walls in the tower are non diggable
    D.non_diggable(des, _area(des, 0, 0, 14, 10))


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
