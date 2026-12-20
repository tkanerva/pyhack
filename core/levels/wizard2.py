"""``dat/wizard2.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: the Wizard's tower, middle level).

The ``mazegrid`` shell, the 29x13 ``center``/``center`` fragment, the
``bounds2`` protected area, the map contents (three ``region_islev``
levregions + the teleport region, the ordinary arrival room, the zoo
region, two closed doors, the east mazewalk, the ladder pair, the
non_diggable / non_passwall rectangle, four random traps, five loot
rows, the ``"`` treasure) and the ``hell_tweaks(protected)`` tail.

Lua -> Python notes:

  - the ``x`` column of the fragment is MAX_TYPE and is SKIPPED by
    ``map_`` (des.py's ``mptyp >= MAX_TYPE`` continue) -- the frame is
    still 29 wide.
  - ``des.region({ region={09,03,17,09}, type="zoo", filled=1 })`` is
    a REAL room record (filled special room; the Wave-180 lesson).
  - ``hell_tweaks(protected)`` is ``core.nhlib.hell_tweaks``;
    ``protected = bounds2.negate() | map_sel``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .. import des as D
from .. import nhlib
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/wizard2.lua's map fragment -- 29 wide, 13 tall (the table
# form, halign="center", valign="center").  NO leading newline.
_MAP = (
    "----------------------------x\n"
    "|.....|.S....|.............|x\n"
    "|.....|.-------S--------S--|x\n"
    "|.....|.|.........|........|x\n"
    "|..-S--S|.........|........|x\n"
    "|..|....|.........|------S-|x\n"
    "|..|....|.........|.....|..|x\n"
    "|-S-----|.........|.....|..|x\n"
    "|.......|.........|S--S--..|x\n"
    "|.......|.........|.|......|x\n"
    "|-----S----S-------.|......|x\n"
    "|............|....S.|......|x\n"
    "----------------------------x\n"
)

# C: the four random trap types, in the Lua's order.
_RANDOM_TRAPS = ("spiked pit", "sleep gas", "anti magic", "magic")

# C: the five random loot rows (two "!", two "?", one "+"), in the
# Lua's order.
_LOOT = ("!", "!", "?", "?", "+")


@register("wizard2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/wizard2.lua."""
    D.level_init(des, style="mazegrid", bg="-")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    w, h = des.map.width, des.map.height
    tmpbounds = Selection(w, h).match(des.map, "-")
    bnds = tmpbounds.getbounds()
    ax1, ay1 = cvt_to_abscoord(des.frame, bnds.lx, bnds.ly + 1)
    ax2, ay2 = cvt_to_abscoord(des.frame, bnds.hx - 2, bnds.hy - 1)
    bounds2 = Selection(w, h).area(ax1, ay1, ax2, ay2)

    def _contents(_cw: Any, _ch: Any) -> None:
        D.levregion(
            des,
            type="stair-up",
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 28, 12),
        )
        D.levregion(
            des,
            type="stair-down",
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 28, 12),
        )
        D.levregion(
            des,
            type="branch",
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 28, 12),
        )
        D.teleport_region(
            des, region=(1, 0, 79, 20), region_islev=True, exclude=(0, 0, 27, 12)
        )
        # entire tower in a region, constrains monster migration
        D.region(
            des,
            region=(1, 1, 26, 11),
            lit=0,
            type="ordinary",
            arrival_room=True,
        )
        D.region(des, region=(9, 3, 17, 9), lit=0, type="zoo", filled=1)
        D.door(des, state="closed", x=15, y=2)
        D.door(des, state="closed", x=11, y=10)
        D.mazewalk(des, 28, 5, "east")
        D.ladder(des, dir="up", x=12, y=1)
        D.ladder(des, dir="down", x=14, y=11)
        # Non diggable walls everywhere
        D.non_diggable(des, _area(des, 0, 0, 27, 12))
        D.non_passwall(des, _area(des, 0, 0, 27, 12))
        # Random traps.
        for ttype in _RANDOM_TRAPS:
            D.trap(des, type=ttype)
        # Some random loot.
        for ident in _LOOT:
            D.object_(des, id=ident)
        # treasures
        D.object_(des, id='"', x=4, y=6)

    map_sel = D.map_(
        des, map=_MAP, halign="center", valign="center", contents=_contents
    )

    protected = bounds2.negate() | map_sel
    nhlib.hell_tweaks(des, protected)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
