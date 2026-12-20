"""``dat/fakewiz2.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: the Wizard's fake tower -- the one with the treasure).

Same shape as ``fakewiz1`` (the mazegrid shell, the 9x9 fragment, the
``bounds2`` protected area, ``hell_tweaks(protected)``) WITHOUT the
portal levregion / the irregular region, and WITH the ``des.object
("\\"", 04, 04)`` treasure at the centre.

Lua -> Python notes:

  - ``des.level_init({ style="mazegrid", bg="-" })`` fills the maze
    grid with ``-`` (HWALL) BEFORE the map (des.py 853-861); the
    ``selection.match("-")`` / ``:bounds()`` / ``selection.fillrect``
    triple reads the WHOLE-level frame (the Wave-187 ``_hell2`` shape).
  - ``bounds2:negate()`` is the METHOD form -> the port's
    ``Selection.negate()`` flip; ``protected = bounds2.negate() |
    map_sel`` (``map_sel`` is ``des.map``'s return value).
  - ``des.mazewalk(08, 05, "east")`` is the 3-arg positional form.
  - the exclude / region corners without a ``*_islev`` flag go through
    ``get_location`` (the FRAGMENT frame inside the map contents).
  - ``des.object("\\"", 04, 04)`` is the 1-char class glyph id (C's
    ``find_objtype`` answers STRANGE_OBJECT for it; des.py's
    ``object_`` id string arm) -- the "treasure" random-class draw.
  - the fragment is 9 wide, 9 tall (no padding spaces).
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

# C: dat/fakewiz2.lua's map fragment -- 9 wide, 9 tall (the table form,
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


@register("fakewiz2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/fakewiz2.lua."""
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
        D.mazewalk(des, 8, 5, "east")
        D.monster(des, id="L", x=4, y=4)
        D.monster(des, id="vampire lord", x=3, y=4)
        D.monster(des, id="kraken", x=6, y=6)
        # And to make things a little harder.
        D.trap(des, type="board", x=4, y=3)
        D.trap(des, type="board", x=4, y=5)
        D.trap(des, type="board", x=3, y=4)
        D.trap(des, type="board", x=5, y=4)
        # treasures
        D.object_(des, id='"', x=4, y=4)

    map_sel = D.map_(
        des, map=_MAP, halign="center", valign="center", contents=_contents
    )

    protected = bounds2.negate() | map_sel
    nhlib.hell_tweaks(des, protected)
