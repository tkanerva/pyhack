"""``dat/fakewiz1.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: the Wizard's fake tower -- the portal from wizard3).

The ``mazegrid`` shell, the 9x9 ``center``/``center`` fragment (the
moat ``}`` ring), the ``bounds2`` protected-area computation, the map
contents (the three ``region_islev`` levregions, the teleport region,
the ``portal`` levregion named wizard3, the east mazewalk, the
irregular ordinary arrival room, three monsters, four board traps)
and the ``hell_tweaks(protected)`` tail.

Lua -> Python notes:

  - ``des.level_init({ style="mazegrid", bg="-" })`` fills the maze
    grid with ``-`` (HWALL) BEFORE the map (C's lvlfill_maze_grid,
    des.py 853-861); the ``selection.match("-")`` / ``:bounds()`` /
    ``selection.fillrect(...)`` triple then reads the WHOLE-level
    frame's grid (the Wave-187 ``_hell2`` shape: every corner through
    ``cvt_to_abscoord``).
  - ``bounds2:negate()`` is the METHOD form -> C's argc>0
    ``l_selection_not`` -> the port's ``Selection.negate()`` (a flip).
    ``protected`` is ``bounds2.negate() | map_sel`` (``map_sel`` is
    ``des.map``'s return value -- the fragment's absolute squares).
  - ``des.mazewalk(08, 05, "east")`` is the 3-arg positional Lua form
    (C's lspo_mazewalk): x / y frame-relative, stocked defaults TRUE.
  - ``des.levregion({ region={01,00,79,20}, region_islev=1,
    exclude={0,0,8,8}, ...})``: the exclude has NO ``exclude_islev``
    -> its corners go through ``get_location`` (the FRAGMENT frame
    inside the map contents callback).  The same for the teleport
    region's ``exclude={2,2,6,6}`` and the portal's
    ``region={4,4,4,4}`` (no ``region_islev``).
  - ``des.region({ region={04,03,06,06}, lit=0, type="ordinary",
    irregular=1, arrival_room=true })`` is the Wave-181 lesson: an
    irregular ordinary region DOES create a room record (the
    ``flood_fill_rm`` + ``add_room`` arm).
  - ``hell_tweaks(protected)`` is ``core.nhlib.hell_tweaks``.
  - The fragment is 9 wide, 9 tall (no padding spaces).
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

# C: dat/fakewiz1.lua's map fragment -- 9 wide, 9 tall (the table form,
# halign="center", valign="center").  NO leading newline (the
# Wave-156 rule).
_MAP = (
    ".........\n"
    ".}}}}}}}.\n"
    ".}}---}}.\n"
    ".}--.--}.\n"
    ".}|...|}.\n"
    ".}--.--}.\n"
    ".}}---}}.\n"
    ".}}}}}}}.\n"
    ".........\n"
)


@register("fakewiz1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/fakewiz1.lua."""
    D.level_init(des, style="mazegrid", bg="-")
    D.level_flags(des, "mazelevel")

    w, h = des.map.width, des.map.height
    tmpbounds = Selection(w, h).match(des.map, "-")
    bnds = tmpbounds.getbounds()
    # C: selection.fillrect(bnds.lx, bnds.ly + 1, bnds.hx - 2,
    # bnds.hy - 1) -- the corners go through get_location_coord (the
    # whole-level frame's xstart = 1 IS added).
    ax1, ay1 = cvt_to_abscoord(des.frame, bnds.lx, bnds.ly + 1)
    ax2, ay2 = cvt_to_abscoord(des.frame, bnds.hx - 2, bnds.hy - 1)
    bounds2 = Selection(w, h).area(ax1, ay1, ax2, ay2)

    def _contents(_cw: Any, _ch: Any) -> None:
        D.levregion(
            des,
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 8, 8),
            type="stair-up",
        )
        D.levregion(
            des,
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 8, 8),
            type="stair-down",
        )
        D.levregion(
            des,
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 8, 8),
            type="branch",
        )
        D.teleport_region(
            des, region=(1, 0, 79, 20), region_islev=True, exclude=(2, 2, 6, 6)
        )
        D.levregion(des, region=(4, 4, 4, 4), type="portal", name="wizard3")
        D.mazewalk(des, 8, 5, "east")
        D.region(
            des,
            region=(4, 3, 6, 6),
            lit=0,
            type="ordinary",
            irregular=True,
            arrival_room=True,
        )
        D.monster(des, id="L", x=4, y=4)
        D.monster(des, id="vampire lord", x=3, y=4)
        D.monster(des, id="kraken", x=6, y=6)
        # And to make things a little harder.
        D.trap(des, type="board", x=4, y=3)
        D.trap(des, type="board", x=4, y=5)
        D.trap(des, type="board", x=3, y=4)
        D.trap(des, type="board", x=5, y=4)

    map_sel = D.map_(
        des, map=_MAP, halign="center", valign="center", contents=_contents
    )

    protected = bounds2.negate() | map_sel
    nhlib.hell_tweaks(des, protected)
