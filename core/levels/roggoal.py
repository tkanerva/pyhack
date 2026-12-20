"""``dat/Rog-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Rogue's quest GOAL level: the solidfill shell (the FIRST init --
the only one), the 76x21 fragment (the Rogue's own city map), the lit
whole-fragment area, the STAIR-UP levregion (the ``region_islev=1``
form -- the surveyed Rogue quirk), the spiked-pit trap + the
Master-Keystone objects (the Master Key of Thievery + the chameleon
tin), the fourteen random objects, the eleven random traps, the
Master Assassin, the seventeen leprechaun + two 'l' class rows + the
seven guardian naga + three 'N' class rows + five chameleon crowd and
the four positional shark guards.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- NO
    second (mines) init, so the solidfill IS the observable shape.

  - The fragment is 76 wide, 21 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Rog-goal``); the
    module name drops the hyphen (the soko rule): roggoal.

  - ``des.levregion({ region={01,00,15,20}, region_islev=1,
    exclude={01,18,04,20}, type="stair-up" })``: ``region_islev``
    means the region corners are LEVEL coordinates (the port's
    ``levregion`` skips the frame conversion when the flag is set --
    the surveyed Rogue quirk).  The ``exclude`` corners are
    frame-relative (no ``exclude_islev``).

  - The Master Key of Thievery's ``name="The Master Key of Thievery"``
    is C's oname -- the standing named skip; the type / spe / BUC are
    the observable.  The tin's ``montype="chameleon"`` is the
    corpusenm arm (the port's existing ``_montype_fields``).

  - The 1-char ``{class = "l"}`` / ``{class = "N"}`` rows are the
    CLASS-glyph form ('l' LEPRECHAUN, 'N' NAGA -- the Wave-168
    lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Rog-goal.lua's map fragment -- 76 wide, 21 tall, no padding.
_MAP_ROWS = (
    "-----      -------.......................................|-----------------|",
    "|...|  -----.....|.......................................|.................|",
    "|...----...|.....|.......................................|....---------....|",
    "|.---......---..--.................................------------.......|....|",
    "|...............|..................................|..|...|...----........-|",
    "|.....-----....--.................................|-..--..-|.....----S----| ",
    "|--S---...|....|.................................|-........-|....|........| ",
    "|.........---------.............................|-....}}....-|...|...|....| ",
    "|....|.....S......|............................|-.....}}.....-|..--.------| ",
    "|-----.....--.....|...........................|-...}}}}}}}}...-|....|.....--",
    "|...........--....------S-----...............|-....}}}}}}}}....-|..........|",
    "|............--........|...| |..............--.....}}.}}........----------S-",
    "|.............|........|...| |..............|......}}}}}}}}......|...|.....|",
    "|S-.---.---.---.---.---|...| ------------...--........}}.}}.....--..---....|",
    "|.---.---.---.---.-S-..----- |....|.....|....|-....}}}}}}}}....---..S.|--..|",
    "|...|.......|..........|...---....---...S.....|-...}}}}}}}}...-|.S..|...|..|",
    "|...|..|....|..........|............|..--..----|-.....}}.....-|..----...-S--",
    "|...|---....----.......|----- ......|...---|    |-....}}....-|...|..--.--..|",
    "-----.....---.....--.---....--...--------..|     |-........-|....|.........|",
    "    |.............|..........|.............S...   |S-------|.....|..-----..|",
    "    ----------------------------------------  ......       ----------   ----",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

_RANDOM_OBJECTS = 14
_RANDOM_TRAPS = 11

# C: the crowd, in the Lua's order: the Master Assassin at the key's
# square, seventeen leprechauns, two 'l' rows, seven guardian nagas,
# three 'N' rows, five chameleons, four positional sharks.
_LEPRECHAUNS = 17
_LEPRECHAUN_CLASS_ROWS = 2
_GUARDIAN_NAGAS = 7
_NAGA_CLASS_ROWS = 3
_CHAMELEONS = 5
_SHARKS: tuple = ((51, 14), (53, 9), (55, 15), (58, 10))


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Rog-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Rog-goal.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel", "noteleport")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 20), "lit")
    # Stairs
    # The surveyed Rogue quirk: region_islev=1 -- the region corners
    # are LEVEL coordinates (the port's levregion keeps them).
    D.levregion(
        des,
        type="stair-up",
        region=(1, 0, 15, 20),
        region_islev=True,
        exclude=(1, 18, 4, 20),
    )
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 20))
    # One trap to keep the gnomes at bay.
    D.trap(des, type="spiked pit", x=37, y=7)
    # Objects
    # C's oname ("The Master Key of Thievery") is the standing named
    # skip -- the type / spe / BUC are the observable.
    D.object_(
        des,
        id="skeleton key",
        x=38,
        y=10,
        buc="blessed",
        spe=0,
        name="The Master Key of Thievery",
    )
    D.object_(des, id="tin", x=26, y=12, montype="chameleon")
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Master Assassin", x=38, y=10, peaceful=0)
    for _ in range(_LEPRECHAUNS):
        D.monster(des, id="leprechaun", peaceful=0)
    for _ in range(_LEPRECHAUN_CLASS_ROWS):
        D.monster(des, id="l", peaceful=0)
    for _ in range(_GUARDIAN_NAGAS):
        D.monster(des, id="guardian naga", peaceful=0)
    for _ in range(_NAGA_CLASS_ROWS):
        D.monster(des, id="N", peaceful=0)
    for _ in range(_CHAMELEONS):
        D.monster(des, id="chameleon", peaceful=0)
    for x, y in _SHARKS:
        D.monster(des, id="shark", x=x, y=y, peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
