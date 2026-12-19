"""``dat/Cav-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Caveman's quest START level: the solidfill shell plus the 76x20
fragment, the eight region rows (the whole-fragment unlit area, the
temple, the six irregular ordinary rooms), the down stair, the branch
levregion, the locked door, the coaligned shrine altar, Shaman Karnov
(with his leather armor and club through the inventory callback), the
treasure chest, the eight neanderthal guards, the whole-fragment
non_diggable wall, the two pit traps + four random traps, the twelve
siege bugbears, and the closing ``des.wallify()``.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  Its rows are SPACE-PADDED to the full 76 columns
    in the dat file (C's str_lines_maxlen: the wid IS 76) -- the port
    keeps the rows RSTRIPPED and re-pads them with ``ljust(76)`` (the
    Arc-goal shape), so the source carries no trailing whitespace
    (flake8 W291) while the fragment is byte-identical to the dat's.
    The first and last rows are the Lua's own all-SPACE padding rows
    and they ARE the fragment's height (20) -- kept.  The longest
    STRIPPED row is 75 columns.  The string form CENTRES it: xstart = 2
    + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3;
    ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR
    DIVISION of a negative -- 1 is ODD, no bump).  The final origin is
    (3, 1) -- MEASURED.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Cav-strt``): C builds
    the level name from ``gu.urole.filecode`` ("Cav") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): cavstrt.

  - The temple row and the six ordinary rooms are TABLE regions (lit /
    type / filled / irregular): C's flood_fill_rm arm (the port's
    region irregular branch) -- the room is the flood's bounding box,
    as in C (the Arc-loca shape).

  - The altar is ``align="coaligned", type="shrine"``: C's AM_SPLEV_CO
    (sp_amask_to_amask 1907-1922 -> the hero's alignment).  The SHRINE
    arm (the AM_SHRINE bit / the priestini call, 2474-2486) is the
    standing named skip (the des.py altar docstring): with no room
    open the port cannot answer the temple status.  The altar terrain
    + the alignment mask are the observable.

  - Shaman Karnov (PM_SHAMAN_KARNOV, 346) is OUTSIDE the port's
    player-type raise range (archeologist..wizard -- des.py 2613), so
    the quest leaders go through plain ``des.monster`` (C: a quest
    leader is a mons[] entry, NOT an mk_mplayer).  The neanderthal
    guard (PM_NEANDERTHAL, 371) and the bugbear (PM_BUGBEAR, 45) are
    the same: plain mons[] rows.  The inventory callback is a plain
    Python callable taking the monster (the port's des.monster
    ``inventory=`` arm, des.py 2522-2541); C's des.object inside it
    lands on the carrying monster (the port's
    ``invent_carrying_monster``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Cav-strt.lua's map fragment -- 76 wide, 20 tall, each row
# SPACE-PADDED to the full width in the dat file.  RSTRIPPED rows +
# ljust(76): the source stays free of trailing whitespace, the
# fragment stays byte-identical (the wid IS 76 -- C's str_lines_maxlen
# counts the padding).
_MAP_ROWS = (
    "",
    "  ......     ..........................       ...        ....  ......",
    " ......       ..........................     ........       ....    .....",
    "  ..BB      .............................    .........            ....  ..",
    "     ..    ......................              .......      ..     ....  ..",
    "     ..     ....................                     ..  .......    ..  ...",
    "   ..              S   BB                .....     .......   ....      ....",
    "    ..        ...  .   ..               ........  ..     ..   ..       ...",
    "     ..      ......     ..             ............       ..          ...",
    "       .      ....       ..             ........           ..  ...........",
    "  ...   ..     ..        .............                  ...................",
    " .....   .....            ...............................      ...........",
    "  .....B................            ...                               ...",
    "  .....     .  ..........        .... .      ...  ..........           ...",
    "   ...     ..          .............  ..    ...................        ....",
    "          BB       ..   .........      BB    ...  ..........  ..   ...  ...",
    "       ......    .....  B          ........         ..         .. ....  ...",
    "     ..........  ..........         ..... ...      .....        ........",
    "       ..  ...    .  .....         ....    ..       ...            ..",
    "",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the eight region rows, in the Lua's order.  The "area" row is the
# selection.area(x1,y1,x2,y2) pair form (the lit / unlit argument);
# the "table" rows are the region= table (lit, type, filled,
# irregular).
_REGIONS: Tuple[Tuple[Any, ...], ...] = (
    ("area", 0, 0, 75, 19, "unlit"),
    ("table", 13, 1, 40, 5, 1, "temple", 1, True),
    ("table", 2, 1, 8, 3, 1, "ordinary", 0, True),
    ("table", 1, 11, 6, 14, 1, "ordinary", 0, True),
    ("table", 13, 8, 18, 10, 1, "ordinary", 0, True),
    ("table", 5, 17, 14, 18, 1, "ordinary", 0, True),
    ("table", 17, 16, 23, 18, 1, "ordinary", 0, True),
    ("table", 35, 16, 44, 18, 1, "ordinary", 0, True),
)

# C: the eight neanderthal guards for the audience chamber, in the
# Lua's order.
_NEANDERTHALS = (
    (20, 3),
    (20, 2),
    (20, 1),
    (21, 3),
    (21, 2),
    (21, 1),
    (22, 1),
    (26, 9),
)

# C: the two pinned pit traps, in the Lua's order (the four
# ``des.trap()`` rows after them are the random-location arm).
_PITS = ((47, 11), (57, 10))

# C: the twelve siege bugbears (in the outer caves), in the Lua's
# order.
_BUGBEARS = (
    (47, 2),
    (48, 3),
    (49, 4),
    (67, 3),
    (69, 4),
    (51, 13),
    (53, 14),
    (55, 15),
    (63, 10),
    (65, 9),
    (67, 10),
    (69, 11),
)


@register("Cav-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Cav-strt.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    D.map_(des, _MAP)

    # Dungeon Description
    for row in _REGIONS:
        x1, y1, x2, y2 = row[1], row[2], row[3], row[4]
        if row[0] == "area":
            D.region(des, _area(des, x1, y1, x2, y2), row[5])
        else:
            D.region(
                des,
                region=(x1, y1, x2, y2),
                lit=row[5],
                type=row[6],
                filled=row[7],
                irregular=row[8],
            )
    # Stairs
    D.stair(des, dir="down", x=2, y=3)
    # Portal arrival point
    D.levregion(des, type="branch", region=(71, 9, 71, 9))
    # Doors
    D.door(des, state="locked", x=19, y=6)
    # The temple altar (this will force a priest(ess) to be created)
    D.altar(des, x=36, y=2, align="coaligned", type="shrine")
    # Shaman Karnov

    def _karnov_inventory(_mon):
        D.object_(des, id="leather armor", spe=5)
        D.object_(des, id="club", spe=5)

    D.monster(des, id="Shaman Karnov", coord=(35, 2), inventory=_karnov_inventory)
    # The treasure of Shaman Karnov
    D.object_(des, id="chest", x=34, y=2)
    # neanderthal guards for the audience chamber
    for x, y in _NEANDERTHALS:
        D.monster(des, id="neanderthal", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Random traps
    for x, y in _PITS:
        D.trap(des, type="pit", x=x, y=y)
    for _ in range(4):
        D.trap(des)
    # Monsters on siege duty (in the outer caves).
    for x, y in _BUGBEARS:
        D.monster(des, id="bugbear", x=x, y=y, peaceful=0)
    D.wallify(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
