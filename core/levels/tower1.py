"""``dat/tower1.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: Vlad's Tower, upper stage).

The solidfill shell, the 15x11 ``halign="half-left", valign="center"``
fragment, the shuffled six niches, the ladder, Vlad and his court
(three ``"V"`` class rows), the three named vampire ladies (``name=``
is the standing mon-nam skip: stored, no christen_monst), the seven
doors, the seven chests (two with candle contents) and the
non_diggable 15x11 wall.

Lua -> Python notes:

  - ``des.level_init({ style = "solidfill", fg = " " })`` carries NO
    ``lit``: C's BOOL_RANDOM default draws rn2(2) (lspo_level_init
    3870) -- the port's level_init does the same.
  - ``shuffle(niches)`` is nhlib.lua's Knuth downward shuffle
    (``rng.randint(2, i) - 1``); one shuffle pass on the six pairs.
  - ``des.monster("V", niches[1])`` is the positional Lua form whose
    second argument is a ``{x, y}`` table; the port passes x= / y=.
  - ``nh.is_genocided("vampire")`` (nhlua.c 962-980) reads
    ``svm.mvitals[i].mvflags & G_GENOD`` -- the port's
    ``world.mon_state.mvitals[name_to_mon(...)]``; when the species is
    genocided the three vampire ladies carry NO name (the Lua's Vnames
    is then the nil table).
  - ``name=`` / ``waiting=`` on the vampire ladies are the port's
    monster() fields; the christen_monst write is the standing mon-nam
    skip (des.py 2603) -- ``waiting`` sets STRAT_WAITFORU (des.py
    2697-2699).
  - ``des.object({ id = "chest", coord=..., contents=function()
    des.object({ id = "wax candle", quantity=math.random(4, 8) })
    end })``: the container contents callback runs on the port's
    container_stack; math.random(4, 8) is the nhlib 2-arg shim
    (dat/nhlib.lua 5-13) = rn2(8 + 1 - 4) + 4 = randint(4, 8).
  - The fragment is 15 wide, 11 tall and carries TRAILING SPACES in
    the dat; stripped here and re-padded with ljust(15) (the
    Wave-169 / 171 rule: the padded width is the fragment's wid).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..mondata import G_GENOD, name_to_monplus
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/tower1.lua's map fragment -- 15 wide, 11 tall (the table form,
# halign="half-left", valign="center").  NO leading newline (the
# Wave-156 rule); the trailing spaces are re-padded by ljust(15).
_MAP_ROWS = (
    "  --- --- ---",
    "  |.| |.| |.|",
    "---S---S---S---",
    "|.......+.+...|",
    "---+-----.-----",
    "  |...\\.|.+.|",
    "---+-----.-----",
    "|.......+.+...|",
    "---S---S---S---",
    "  |.| |.| |.|",
    "  --- --- ---",
)

_MAP = "\n".join(r.ljust(15) for r in _MAP_ROWS) + "\n"

# C: the six niches, in the Lua's order (shuffled before use).
_NICHES: Tuple[Tuple[int, int], ...] = (
    (3, 1),
    (3, 9),
    (7, 1),
    (7, 9),
    (11, 1),
    (11, 9),
)

# C: the three bride names (the Lua's Vnames, used only when the
# vampire species is NOT genocided).
_VNAMES: Tuple[str, ...] = ("Madame", "Marquise", "Countess")


def _shuffle(des: "Des", lst: List[Any]) -> None:
    """C: nhlib.lua's ``shuffle(list)`` -- the Knuth downward shuffle
    ``for i = #list, 2, -1 do j = math.random(i) end`` (the port's
    ``randint(2, i) - 1`` is the 1-based j)."""
    for i in range(len(lst), 1, -1):
        j = des.rng.randint(2, i) - 1
        lst[i - 1], lst[j] = lst[j], lst[i - 1]


def _is_genocided(des: "Des", name: str) -> bool:
    """C: nhl_is_genocided (nhlua.c 962-980) -- ``nh.is_genocided(name)``:
    name_to_mon then ``svm.mvitals[i].mvflags & G_GENOD``."""
    i, _mgend = name_to_monplus(name, 0)
    if i < 0 or i >= len(des.world.mon_state.mvitals):
        return False
    return bool(des.world.mon_state.mvitals[i].mvflags & G_GENOD)


@register("tower1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/tower1.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "solidify")
    D.map_(des, map=_MAP, halign="half-left", valign="center")

    niches: List[Tuple[int, int]] = list(_NICHES)
    _shuffle(des, niches)

    D.ladder(des, dir="down", x=11, y=5)
    # The lord and his court
    D.monster(des, id="Vlad the Impaler", x=6, y=5)
    for i in range(3):
        nx, ny = niches[i]
        D.monster(des, id="V", x=nx, y=ny)
    # The brides
    vgenod = _is_genocided(des, "vampire")
    vnames: Tuple[Any, ...] = (None, None, None) if vgenod else _VNAMES
    for i in range(3):
        nx, ny = niches[3 + i]
        D.monster(des, id="vampire lady", x=nx, y=ny, name=vnames[i], waiting=True)
    # The doors
    D.door(des, state="closed", x=8, y=3)
    D.door(des, state="closed", x=10, y=3)
    D.door(des, state="closed", x=3, y=4)
    D.door(des, state="locked", x=10, y=5)
    D.door(des, state="locked", x=8, y=7)
    D.door(des, state="locked", x=10, y=7)
    D.door(des, state="closed", x=3, y=6)
    # treasures
    D.object_(des, id="chest", x=7, y=5)
    for i in (5, 0, 1, 2):
        nx, ny = niches[i]
        D.object_(des, id="chest", x=nx, y=ny)

    def _wax(_container: Any) -> None:
        D.object_(des, id="wax candle", quantity=des.rng.randint(4, 8))

    def _tallow(_container: Any) -> None:
        D.object_(des, id="tallow candle", quantity=des.rng.randint(4, 8))

    D.object_(
        des,
        id="chest",
        x=niches[3][0],
        y=niches[3][1],
        contents=_wax,
    )
    D.object_(
        des,
        id="chest",
        x=niches[4][0],
        y=niches[4][1],
        contents=_tallow,
    )
    # We have to protect the tower against outside attacks
    D.non_diggable(des, _area(des, 0, 0, 14, 10))


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
