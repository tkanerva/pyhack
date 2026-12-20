"""``dat/Sam-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Samurai's quest START level: the single solidfill init, the 76x20
fragment (the samurai keep), the lit whole-fragment area, the throne
region (``filled=2``), the portal ``branch`` levregion, the down stair,
the ten doors, Lord Sato (splint mail spe 5 + katana spe 4, the
``eroded=-1`` / ``buc="not-cursed"`` fields) with his treasure CHEST,
the eight roshi guards, the whole-fragment non_diggable wall, the six
random traps and the thirteen-row siege (nine ``peaceful=0`` ninjas --
the PLAYER-TYPE rows that go through ``mk_mplayer`` (the Wave-173 arm)
-- four wolves and one closing stalker).

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second (mines) init, so the solidfill IS the observable shape (the
    Rogue-strt shape).

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  The string form CENTRES it: xstart = 2 +
    ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3;
    ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR
    DIVISION of a negative -- the Wave-167 lesson) -> ODD -> no bump:
    the MEASURED origin is (3, 1).  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Sam-strt``); the
    module name drops the hyphen (the soko rule): samstrt.

  - Lord Sato (PM_LORD_SATO) is OUTSIDE the port's player-type range,
    so the quest leader goes through plain ``des.monster`` with the
    ``inventory=`` callback (the Wave-168 lesson).

  - The ``{id = "ninja", peaceful=0}`` rows ARE inside the player-type
    range (PM_NINJA), so C's create_monster mk_mplayer arm runs for
    them (sp_lev.c 1985-1986, the Wave-173 port).

  - The throne room's dat comment is faithful: the room designation
    produces the atmospheric messages but no throne is placed (the
    measured COURT room record carries needfill 2 -- the ``filled=2``
    field).

  - The ten door rows become only FOUR locked + TEN door squares: the
    dat's rows assume the pre-map state (the Wave-176 lesson) -- the
    pin is the MEASURED door-square count, not the row count.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Sam-strt.lua's map fragment -- 76 wide, 20 tall, no padding.
_MAP_ROWS = (
    "..............................................................PP............",
    "...............................................................PP...........",
    "..........---------------------------------------------------...PPP.........",
    "..........|......|.........|...|..............|...|.........|....PPPPP......",
    "......... |......|.........S...|..............|...S.........|.....PPPP......",
    "..........|......|.........|---|..............|---|.........|.....PPP.......",
    "..........+......|.........+...-------++-------...+.........|......PP.......",
    "..........+......|.........|......................|.........|......PP.......",
    "......... |......---------------------++--------------------|........PP.....",
    "..........|.................................................|.........PP....",
    "..........|.................................................|...........PP..",
    "..........----------------------------------------...-------|............PP.",
    "..........................................|.................|.............PP",
    ".............. ................. .........|.................|..............P",
    "............. } ............... } ........|.................|...............",
    ".............. ........PP....... .........|.................|...............",
    ".....................PPP..................|.................|...............",
    "......................PP..................-------------------...............",
    "............................................................................",
    "............................................................................",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the ten doors, in the Lua's order (five locked, five closed).
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 10, 6),
    ("locked", 10, 7),
    ("closed", 27, 4),
    ("closed", 27, 6),
    ("closed", 38, 6),
    ("locked", 38, 8),
    ("closed", 39, 6),
    ("locked", 39, 8),
    ("closed", 50, 4),
    ("closed", 50, 6),
)

# C: the eight roshi guards, in the Lua's order (the audience chamber).
_ROSHIS: Tuple[Tuple[int, int], ...] = (
    (18, 4),
    (18, 5),
    (18, 6),
    (18, 7),
    (26, 4),
    (26, 5),
    (26, 6),
    (26, 7),
)

# C: the thirteen siege rows, in the Lua's order (the ninja rows carry
# the dat's explicit peaceful=0; the wolf / stalker rows do not).
_SIEGE: Tuple[Tuple[str, int, int, bool], ...] = (
    ("ninja", 64, 0, True),
    ("wolf", 65, 1, False),
    ("ninja", 67, 2, True),
    ("ninja", 69, 5, True),
    ("ninja", 69, 6, True),
    ("wolf", 69, 7, False),
    ("ninja", 70, 6, True),
    ("ninja", 70, 7, True),
    ("ninja", 72, 1, True),
    ("wolf", 75, 9, False),
    ("ninja", 73, 5, True),
    ("ninja", 68, 2, True),
    ("stalker", -1, -1, False),
)

_RANDOM_TRAPS = 6


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Sam-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Sam-strt.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    D.region(des, region=(18, 3, 26, 7), lit=1, type="throne", filled=2)
    # Portal arrival zone
    D.levregion(des, type="branch", region=(62, 12, 70, 17))
    # Stairs
    D.stair(des, dir="down", x=29, y=4)
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)

    # Lord Sato
    def _sato_inventory(_mon):
        D.object_(
            des,
            id="splint mail",
            spe=5,
            eroded=-1,
            buc="not-cursed",
        )
        D.object_(
            des,
            id="katana",
            spe=4,
            eroded=-1,
            buc="not-cursed",
        )

    D.monster(des, id="Lord Sato", coord=(20, 4), inventory=_sato_inventory)
    # The treasure of Lord Sato
    D.object_(des, id="chest", x=20, y=4)
    # roshi guards for the audience chamber
    for x, y in _ROSHIS:
        D.monster(des, id="roshi", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Monsters on siege duty.
    for ident, x, y, peaceful in _SIEGE:
        if x < 0:
            D.monster(des, id=ident, peaceful=0 if peaceful else None)
        else:
            D.monster(des, id=ident, x=x, y=y, peaceful=0 if peaceful else None)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
