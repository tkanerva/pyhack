"""``dat/asmodeus.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: Asmodeus' lair).

The ``mazegrid`` shell, TWO map fragments --
``asmo1`` the 21x12 ``half-left``/``center`` lair and ``asmo2`` the
33x5 ``half-right``/``center`` entry corridor -- each with a contents
callback, the ``bounds2`` protected-area computation, the three
``region_islev`` levregions (stair-up / branch / teleport) between the
two maps, and the ``hell_tweaks(protected)`` tail.

Lua -> Python notes:

  - ``des.map(...)`` returns the fragment's absolute selection
    (C: 6324-6326); ``protected = bounds2:negate() | asmo1 | asmo2``
    ORs the two fragments together.
  - both contents callbacks are the frame-relative form: the port's
    ``_area`` helper converts ``selection.area`` corners through
    ``cvt_to_abscoord`` (the fragment frame the des layer holds).
  - ``des.region(selection.area(00,00,20,11)`` is the non_diggable/
    non_passwall-style selection and ``des.region(selection.area(01,01,
    20,10),"unlit")`` is C's ``lspo_region`` argc==2 arm (no grow for
    ``"unlit"``, sel_set_lit over every point).
  - ``des.monster("&")`` (one character) is the CLASS form -> the
    DEMON class through ``mkclass``; ``"L"`` is the LICH class and
    ``"V"`` the VAMPIRE class (C's def_monsyms, the Wave-168 rule).
  - ``hell_tweaks(protected)`` is ``core.nhlib.hell_tweaks``.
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

# C: dat/asmodeus.lua's FIRST map fragment -- 21 wide, 12 tall (the
# table form, halign="half-left", valign="center").  NO leading
# newline (the Wave-156 rule).
_MAP1 = (
    "---------------------\n"
    "|.............|.....|\n"
    "|.............S.....|\n"
    "|---+------------...|\n"
    "|.....|.........|-+--\n"
    "|..---|.........|....\n"
    "|..|..S.........|....\n"
    "|..|..|.........|....\n"
    "|..|..|.........|-+--\n"
    "|..|..-----------...|\n"
    "|..S..........|.....|\n"
    "---------------------\n"
)

# C: dat/asmodeus.lua's SECOND map fragment -- 33 wide, 5 tall (the
# table form, halign="half-right", valign="center").
_MAP2 = (
    "---------------------------------\n"
    "................................|\n"
    "................................+\n"
    "................................|\n"
    "---------------------------------\n"
)

# C: asmo1's objects, in the Lua's order (the two "[" rows, two ")",
# "*", two "!", three "?").
_OBJECTS = ("[", "[", ")", ")", "*", "!", "!", "?", "?", "?")

# C: asmo1's traps -- the first two carry coordinates, the rest are
# random-location rows (C's lspo_trap keeps the TYPE on the no-coord
# arm, the Wave-186 rule).
_TRAPS = (
    ("spiked pit", 5, 2),
    ("fire", 8, 6),
    ("sleep gas", None, None),
    ("anti magic", None, None),
    ("fire", None, None),
    ("magic", None, None),
    ("magic", None, None),
)


@register("asmodeus")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/asmodeus.lua."""
    D.level_init(des, style="mazegrid", bg="-")
    D.level_flags(des, "mazelevel")

    w, h = des.map.width, des.map.height
    tmpbounds = Selection(w, h).match(des.map, "-")
    bnds = tmpbounds.getbounds()
    ax1, ay1 = cvt_to_abscoord(des.frame, bnds.lx, bnds.ly + 1)
    ax2, ay2 = cvt_to_abscoord(des.frame, bnds.hx - 2, bnds.hy - 1)
    bounds2 = Selection(w, h).area(ax1, ay1, ax2, ay2)

    def _contents1(_cw: Any, _ch: Any) -> None:
        # Doors
        D.door(des, state="closed", x=4, y=3)
        D.door(des, state="locked", x=18, y=4)
        D.door(des, state="closed", x=18, y=8)
        D.stair(des, dir="down", x=13, y=7)
        # Non diggable walls
        D.non_diggable(des, _area(des, 0, 0, 20, 11))
        # Entire main area
        D.region(des, _area(des, 1, 1, 20, 10), "unlit")
        # The fellow in residence
        D.monster(des, id="Asmodeus", x=12, y=7)
        # Some random weapons and armor.
        for ident in _OBJECTS:
            D.object_(des, id=ident)
        # Some traps.
        for ttype, tx, ty in _TRAPS:
            if tx is None:
                D.trap(des, type=ttype)
            else:
                D.trap(des, type=ttype, x=tx, y=ty)
        # Random monsters.
        D.monster(des, id="ghost", x=11, y=7)
        D.monster(des, id="horned devil", x=10, y=5)
        D.monster(des, id="L")
        # Some Vampires for good measure
        for _ in range(3):
            D.monster(des, id="V")

    asmo1 = D.map_(
        des, map=_MAP1, halign="half-left", valign="center", contents=_contents1
    )

    D.levregion(
        des,
        region=(1, 0, 6, 20),
        region_islev=True,
        exclude=(6, 1, 70, 16),
        exclude_islev=True,
        type="stair-up",
    )
    D.levregion(
        des,
        region=(1, 0, 6, 20),
        region_islev=True,
        exclude=(6, 1, 70, 16),
        exclude_islev=True,
        type="branch",
    )
    D.teleport_region(
        des,
        region=(1, 0, 6, 20),
        region_islev=True,
        exclude=(6, 1, 70, 16),
        exclude_islev=True,
    )

    def _contents2(_cw: Any, _ch: Any) -> None:
        D.mazewalk(des, 32, 2, "east")
        # Non diggable walls
        D.non_diggable(des, _area(des, 0, 0, 32, 4))
        D.door(des, state="closed", x=32, y=2)
        for _ in range(3):
            D.monster(des, id="&")
        D.trap(des, type="anti magic")
        D.trap(des, type="fire")
        D.trap(des, type="magic")

    asmo2 = D.map_(
        des, map=_MAP2, halign="half-right", valign="center", contents=_contents2
    )

    protected = bounds2.negate() | asmo1 | asmo2
    nhlib.hell_tweaks(des, protected)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
