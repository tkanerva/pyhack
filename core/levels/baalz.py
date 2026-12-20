"""``dat/baalz.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: Baalzebub's lair).

The ``solidfill`` shell (``fg=" "`` -- STONE, ``lit=0``), the two
flags (``mazelevel`` + ``corrmaze``), ONE 49x13 ``right``/``center``
fragment with NO contents callback (so ``des.frame`` STAYS on the
fragment: C's ``lspo_map`` resets ``reset_xystart_size()`` only for
``has_contents``, sp_lev.c 6318-6322 -- every later call on this level
reads FRAGMENT coordinates), the three ``region_islev`` levregions
with ``exclude_islev``, the ``non_diggable`` selection, the west
``mazewalk`` (stocked -> ``fill_empty_maze``), the down stair at
fragment (44,6), the locked door at (0,6), Baalzebub, the object /
trap / monster rows.

Lua -> Python notes:

  - the dat's fragment rows carry TRAILING SPACES (C's
    ``str_lines_maxlen`` reads wid 49): the port keeps the stripped
    rows and re-pads with ``ljust(49)`` (the Wave-169 padded-fragment
    rule -- a trailing-space strip in the SOURCE keeps flake8 W291
    away, the literal is padded in code).
  - ``des.non_diggable(selection.area(00,00,47,12))`` goes through
    ``get_location_coord`` -> the fragment frame's xstart/ystart IS
    added (the per-file ``_area`` helper).
  - the two ``P`` squares in the fragment are the fake pools
    (``des.map``'s legend: 'P' -> POOL); C's ``baalz_fixup``
    (``fixup_special``'s level-identity arm, mkmaze.c 691-693) turns
    them into the beetle's leg joints AFTER the program -- the port's
    ``core.mkmaze.baalz_fixup`` landed in Wave 196, so the PROGRAM-ONLY
    shape (this module's own output) still shows the two POOL squares
    while the post-build map has the walls.
  - NO ``hell_tweaks`` call in this dat file.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/baalz.lua's map fragment -- 49 wide, 13 tall (the table form,
# halign="right", valign="center").  The dat rows are space-padded to
# the 49-column wid; the source keeps them stripped (flake8 W291) and
# the literal re-pads with ljust(49) -- C's str_lines_maxlen reads the
# PADDED width.
_MAP_ROWS = (
    "-------------------------------------------------",
    "|                   ----               ----",
    "|          ----     |     -----------  |",
    "| ------      |  ---------|.........|--P",
    "| F....|  -------|...........--------------",
    "---....|--|..................S............|----",
    "+...--....S..----------------|............S...|",
    "---....|--|..................|............|----",
    "| F....|  -------|...........-----S--------",
    "| ------      |  ---------|.........|--P",
    "|          ----     |     -----------  |",
    "|                   ----               ----",
    "-------------------------------------------------",
)
_MAP = "\n".join(row.ljust(49) for row in _MAP_ROWS) + "\n"

# C: the 10 random weapons / armor / tool rows, in the Lua's order.
_OBJECTS = ("[", "[", ")", ")", "*", "!", "!", "?", "?", "?")

# C: the seven random-location traps (the TYPE is kept on the no-coord
# arm -- the Wave-186 rule), in the Lua's order.
_TRAPS = (
    "spiked pit",
    "fire",
    "sleep gas",
    "anti magic",
    "fire",
    "magic",
    "magic",
)


@register("baalz")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/baalz.lua."""
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "corrmaze")

    D.map_(des, map=_MAP, halign="right", valign="center")

    D.levregion(
        des,
        region=(1, 0, 15, 20),
        region_islev=True,
        exclude=(15, 1, 70, 16),
        exclude_islev=True,
        type="stair-up",
    )
    D.levregion(
        des,
        region=(1, 0, 15, 20),
        region_islev=True,
        exclude=(15, 1, 70, 16),
        exclude_islev=True,
        type="branch",
    )
    D.teleport_region(
        des,
        region=(1, 0, 15, 20),
        region_islev=True,
        exclude=(15, 1, 70, 16),
        exclude_islev=True,
    )
    # this actually leaves the farthest right column diggable
    D.non_diggable(des, _area(des, 0, 0, 47, 12))
    D.mazewalk(des, 0, 6, "west")
    D.stair(des, dir="down", x=44, y=6)
    D.door(des, state="locked", x=0, y=6)
    # The fellow in residence
    D.monster(des, id="Baalzebub", x=35, y=6)
    # Some random weapons and armor.
    for ident in _OBJECTS:
        D.object_(des, id=ident)
    # Some traps.
    for ttype in _TRAPS:
        D.trap(des, type=ttype)
    # Random monsters.
    D.monster(des, id="ghost", x=37, y=7)
    D.monster(des, id="horned devil", x=32, y=5)
    D.monster(des, id="barbed devil", x=38, y=7)
    D.monster(des, id="L")
    # Some Vampires for good measure
    for _ in range(3):
        D.monster(des, id="V")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
