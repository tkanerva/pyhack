"""``dat/wizard3.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: the Wizard's tower, bottom level -- the fakewiz portal
is here).

The ``mazegrid`` shell, the 29x13 ``center``/``center`` fragment, the
``bounds2`` protected area, the map contents (three ``region_islev``
levregions + the teleport region + the ``portal`` levregion named
fakewiz1, the east mazewalk, the morgue + beehive regions, the
ordinary arrival room with its ``percent(50)`` secret-door contents
callback, a closed door, the up ladder, the four non_diggable /
non_passwall areas, the monsters, four board traps, the loot, the
``"`` treasure) and the ``hell_tweaks(protected)`` tail.

Lua -> Python notes:

  - the arrival-room ``contents`` callback draws ``percent(50)`` (the
    nhlib gate: ``rng.randint(0, 99) < 50``): ``"north"`` if it fails,
    ``"west"`` if it opens -> ``des.door({ state="secret", wall=w })``
    (the no-coordinate create_door arm, des.py 1132-1141).
  - ``des.levregion({ region={25,11,25,11}, type="portal",
    name="fakewiz1" })`` has NO ``region_islev`` -> the corners go
    through ``get_location`` (the FRAGMENT frame inside the contents).
  - the ``x`` column of the fragment is MAX_TYPE and is SKIPPED by
    ``map_`` (des.py's ``mptyp >= MAX_TYPE`` continue).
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

# C: dat/wizard3.lua's map fragment -- 29 wide, 13 tall (the table
# form, halign="center", valign="center").  NO leading newline.
_MAP = (
    "----------------------------x\n"
    "|..|............S..........|x\n"
    "|..|..------------------S--|x\n"
    "|..|..|.........|..........|x\n"
    "|..S..|.}}}}}}}.|..........|x\n"
    "|..|..|.}}---}}.|-S--------|x\n"
    "|..|..|.}--.--}.|..|.......|x\n"
    "|..|..|.}|...|}.|..|.......|x\n"
    "|..---|.}--.--}.|..|.......|x\n"
    "|.....|.}}---}}.|..|.......|x\n"
    "|.....S.}}}}}}}.|..|.......|x\n"
    "|.....|.........|..|.......|x\n"
    "----------------------------x\n"
)

# C: the surrounding horrors, in the Lua's order.
_SEA = (
    ("kraken", 8, 5),
    ("giant eel", 8, 8),
    ("kraken", 14, 5),
    ("giant eel", 14, 8),
)

# C: the four board traps.
_BOARDS = ((10, 7), (12, 7), (11, 6), (11, 8))

# C: the loot (")", "!", "?", "?", "("), in the Lua's order.
_LOOT = (")", "!", "?", "?", "(")


@register("wizard3")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/wizard3.lua."""
    D.level_init(des, style="mazegrid", bg="-")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    w, h = des.map.width, des.map.height
    tmpbounds = Selection(w, h).match(des.map, "-")
    bnds = tmpbounds.getbounds()
    ax1, ay1 = cvt_to_abscoord(des.frame, bnds.lx, bnds.ly + 1)
    ax2, ay2 = cvt_to_abscoord(des.frame, bnds.hx - 2, bnds.hy - 1)
    bounds2 = Selection(w, h).area(ax1, ay1, ax2, ay2)

    def _entry_chamber(_room: Any) -> None:
        # make the entry chamber a real room; it affects monster arrival
        wall = "north"
        if nhlib.percent(des.rng, 50):
            wall = "west"
        D.door(des, state="secret", wall=wall)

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
        D.levregion(des, region=(25, 11, 25, 11), type="portal", name="fakewiz1")
        D.mazewalk(des, 28, 9, "east")
        D.region(des, region=(7, 3, 15, 11), lit=0, type="morgue", filled=2)
        D.region(des, region=(17, 6, 18, 11), lit=0, type="beehive", filled=1)
        # make the entry chamber a real room; it affects monster arrival
        D.region(
            des,
            region=(20, 6, 26, 11),
            lit=0,
            type="ordinary",
            arrival_room=True,
            contents=_entry_chamber,
        )
        D.door(des, state="closed", x=18, y=5)
        D.ladder(des, dir="up", x=11, y=7)
        # Non diggable walls
        D.non_diggable(des, _area(des, 0, 0, 6, 12))
        D.non_diggable(des, _area(des, 6, 0, 27, 2))
        D.non_diggable(des, _area(des, 16, 2, 27, 12))
        D.non_diggable(des, _area(des, 6, 12, 16, 12))
        D.non_passwall(des, _area(des, 0, 0, 6, 12))
        D.non_passwall(des, _area(des, 6, 0, 27, 2))
        D.non_passwall(des, _area(des, 16, 2, 27, 12))
        D.non_passwall(des, _area(des, 6, 12, 16, 12))
        D.monster(des, id="L", x=10, y=7)
        D.monster(des, id="vampire lord", x=12, y=7)
        # Some surrounding horrors
        for name, mx, my in _SEA:
            D.monster(des, id=name, x=mx, y=my)
        # Other monsters
        D.monster(des, id="L")
        D.monster(des, id="D")
        D.monster(des, id="D", x=26, y=9)
        D.monster(des, id="&")
        D.monster(des, id="&")
        D.monster(des, id="&")
        # And to make things a little harder.
        for bx, by in _BOARDS:
            D.trap(des, type="board", x=bx, y=by)
        # Some loot
        for ident in _LOOT:
            D.object_(des, id=ident)
        # treasures
        D.object_(des, id='"', x=11, y=7)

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
