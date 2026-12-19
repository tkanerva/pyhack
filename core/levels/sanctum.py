"""``dat/sanctum.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, option D).

Moloch's Sanctum: the solidfill shell plus the 76x19 fragment, the
pre-map non_passwall barrier strip, the temple region with its secret
door contents callback, the Moloch sanctum altar, the irregular unlit
morgue region, the whole-fragment non_diggable wall, the invisible
non_passwall barrier, the four doors, the fire-trap moat around the
temple, the random traps, the random objects, the demon horde + the
Moloch-aligned clerics, the liches / vamps, the up stair, and the
teleport region.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the Wave-167 byte-exact probe; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule, the knox shape); the string form
    CENTRES it: xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the
    Wave-158 odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 +
    (-1) = 1 (PYTHON FLOOR DIVISION of a negative -- 1 is ODD, no
    bump; the PORT's y_maze_max is 20).  The final origin is (3, 1) --
    MEASURED, not derived (the knox / medusa-1 shape).  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The Lua's FIRST des.non_passwall call runs BEFORE des.map --
    "outside the main map, below" -- so it is ABSOLUTE map coordinates
    (area(39,00,41,00)); the port keeps C's order (the call precedes
    map_, so the whole-level frame is still in effect -- the same
    absolute numbers).

  - The temple region's contents callback is C's
    ``des.door({wall="random", state="secret"})`` -- a secret door in
    the OPEN room's wall (create_door, C's no-coordinate arm).

  - The Moloch-aligned clerics (``align="noalign"``) take C's mk_roamer
    arm (create_monster 1983-1984, priest.c 723-752): the port's
    ``_create_monster`` raises on a non-random sp_amask (the standing
    named skip), so the ported program calls ``mk_roamer`` directly
    through ``core.priest`` -- the port's mk_roamer stand-in (the
    isminion / min_align fields are unported; the observable is the
    monster + its peaceful state).  The clerics are created at their
    fragment coordinates (the Lua's x= / y= are frame-relative).

  - The teleport_region at the END (``region_islev=1``) is LEVEL
    coordinates -- C converts neither corner (the minend-2 shape).

  - The up stair (63,15) is the invocation entrance's arrival point;
    the teleport_region's rightmost-third note is C's own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/sanctum.lua's map fragment -- 76 wide, 19 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """----------------------------------------------------------------------------
|             --------------                                               |
|             |............|             -------                           |
|       -------............-----         |.....|                           |
|       |......................|        --.....|            ---------      |
|    ----......................---------|......----         |.......|      |
|    |........---------..........|......+.........|     ------+---..|      |
|  ---........|.......|..........--S----|.........|     |........|..|      |
|  |..........|.......|.............|   |.........-------..----------      |
|  |..........|.......|..........----   |..........|....|..|......|        |
|  |..........|.......|..........|      --.......----+---S---S--..|        |
|  |..........---------..........|       |.......|.............|..|        |
|  ---...........................|       -----+-------S---------S---       |
|    |...........................|          |...| |......|    |....|--     |
|    ----.....................----          |...---....---  ---......|     |
|       |.....................|             |..........|    |.....----     |
|       -------...........-----             --...-------    |.....|        |
|             |...........|                  |...|          |.....|        |
|             -------------                  -----          -------        |
----------------------------------------------------------------------------
"""

# C: the fire-trap moat around the temple, in the Lua's order (the two
# rows, then the two columns).
_FIRE_TRAPS = (
    [(13 + i, 5) for i in range(11)]
    + [(13 + i, 12) for i in range(11)]
    + [(13, 6 + i) for i in range(6)]
    + [(23, 6 + i) for i in range(6)]
)

# C: the random traps (the six bare draws, in the Lua's order).
_RANDOM_TRAPS = (
    "spiked pit",
    "fire",
    "sleep gas",
    "anti magic",
    "fire",
    "magic",
)

# C: the random objects, in the Lua's order.
_RANDOM_CLASSES = (
    "[",
    "[",
    "[",
    "[",
    ")",
    ")",
    "*",
    "!",
    "!",
    "!",
    "!",
    "?",
    "?",
    "?",
    "?",
    "?",
)

# C: Moloch's horde -- the nine aligned clerics, in the Lua's order.
_CLERICS = (
    (20, 3),
    (15, 4),
    (11, 5),
    (11, 7),
    (11, 9),
    (11, 12),
    (15, 13),
    (17, 13),
    (21, 13),
)


@register("sanctum")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/sanctum.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "nommap")
    # This is outside the main map, below, so we must do it before adding
    # that map and anchoring coordinates to it.  This extends the invisible
    # barrier up to the top row, which falls outside the drawn map.
    # ABSOLUTE map coordinates (the Lua's own note).
    D.non_passwall(des, Selection(des.map.width, des.map.height).area(39, 0, 41, 0))
    D.map_(des, _MAP)

    def _temple_contents(_room):
        D.door(des, wall="random", state="secret")

    D.region(
        des,
        region=(15, 7, 21, 10),
        lit=1,
        type="temple",
        filled=2,
        contents=_temple_contents,
    )
    D.altar(des, x=18, y=8, align="noalign", type="sanctum")
    D.region(
        des, region=(41, 6, 48, 11), lit=0, type="morgue", filled=1, irregular=True
    )
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Invisible barrier separating the left & right halves of the level
    D.non_passwall(des, _area(des, 37, 0, 39, 19))
    # Doors
    D.door(des, state="closed", x=40, y=6)
    D.door(des, state="locked", x=62, y=6)
    D.door(des, state="closed", x=46, y=12)
    D.door(des, state="closed", x=53, y=10)
    # Surround the temple with fire
    for x, y in _FIRE_TRAPS:
        D.trap(des, type="fire", x=x, y=y)
    # Some traps.
    for ttype in _RANDOM_TRAPS:
        D.trap(des, type=ttype)
    # Some random objects
    for cls in _RANDOM_CLASSES:
        D.object_(des, class_=cls)
    # Some monsters.
    D.monster(des, id="horned devil", x=14, y=12, peaceful=0)
    D.monster(des, id="barbed devil", x=18, y=8, peaceful=0)
    D.monster(des, id="erinys", x=10, y=4, peaceful=0)
    D.monster(des, id="marilith", x=7, y=9, peaceful=0)
    D.monster(des, id="nalfeshnee", x=27, y=8, peaceful=0)
    # Moloch's horde
    for x, y in _CLERICS:
        _roamer_cleric(des, x, y)
    # A few nasties
    D.monster(des, id="L")
    D.monster(des, id="L")
    D.monster(des, id="V")
    D.monster(des, id="V")
    D.monster(des, id="V")
    D.stair(des, dir="up", x=63, y=15)
    # Teleporting to this level is allowed after the invocation creates its
    # entrance.  Force arrival in that case to be on rightmost third of level.
    D.teleport_region(des, region=(54, 1, 79, 18), region_islev=True, dir="down")


def _roamer_cleric(des: "Des", x: int, y: int):
    """C: create_monster's mk_roamer arm for the aligned clerics
    (``align="noalign"`` -- priest.c 723-752).  The port's
    ``_create_monster`` raises on a non-random sp_amask (the standing
    named skip, des.py 1983-1984), so the clerics are created here
    through ``core.makemon.makemon`` with C's roamer flags; the
    min_align / renegade / isminion fields are unported (named at the
    site).  The Lua's x= / y= are FRAME-RELATIVE (C's get_location
    adds the frame)."""
    from .. import makemon as MK
    from ..mondata import name_to_monplus
    from ..mondata import mon_learns_traps
    from ..types import MmFlags

    from ..monst import MONS

    pm_id, _mgend = name_to_monplus("aligned cleric")
    ax, ay = cvt_to_abscoord(des.frame, x, y)
    mon = MK.makemon(
        des.world,
        des.rng,
        MONS[pm_id],
        (ax, ay),
        MmFlags.ADJACENTOK | MmFlags.EMIN | MmFlags.NOMSG,
        map_=des.map,
        lev=des.world.lev,
        in_mklev=True,
    )
    if mon is not None:
        mon.mpeaceful = False  # C: peaceful = 0
        mon_learns_traps(mon, -1)  # C: mon_learns_traps(roamer, ALL_TRAPS)
        mon.sleeping = 0  # C: roamer->msleeping = 0
        MK.set_malign(des.world, mon)
    return mon


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
