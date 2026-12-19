"""``dat/tut-2.lua`` hand-ported (PLAN-SPLEV.md §6 row 3, option D).

The tutorial level 2: a tiny 14x8 room fragment on the solidfill
shell, the same newbie-friendly level flags, the lit region, the UP
stair + its engraving lesson, the magic-portal exit, non_diggable.
Fully deterministic -- NO draws at all (the level's ``lit`` is left
to ``level_init``'s solidfill default).

Lua -> Python notes:

  - the fragment is 14 wide, 8 tall; NO leading newline (the
    Wave-156 rule);
  - ``nh.eckey("up")`` reads the frozen default key table (tut1's
    ``_ECKEY_DEFAULTS`` -- "<" on the default bindings); the live
    binding system is tut1's named SKIP row;
  - ``des.region(selection.area(1,1,73,16), "lit")`` -- the rectangle
    is wider than the 14-wide fragment (C's own copy-paste quirk);
    the lit flag lands on the whole rectangle, the port's argc-2 arm
    grows W_ANY (no die) before lighting, same as C.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register
from .tut1 import _eckey

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/tut-2.lua's map fragment -- 14 wide, 8 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """--------------
|............|
|............|
|............|
|............|
|............|
|............|
--------------
"""


@register("tut-2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/tut-2.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(
        des, "mazelevel", "noflip", "nomongen", "nodeathdrops", "noautosearch"
    )

    D.map_(des, _MAP)

    D.region(des, Selection(des.map.width, des.map.height).area(1, 1, 73, 16), "lit")

    D.stair(des, dir="up", coord=(2, 2))

    D.engraving(
        des,
        coord=(1, 1),
        type="burn",
        text=f"Use '{_eckey(des, 'up')}' to go up the stairs",
        degrade=False,
    )

    D.trap(des, type="magic portal", coord=(11, 5), seen=True)

    D.non_diggable(des)
