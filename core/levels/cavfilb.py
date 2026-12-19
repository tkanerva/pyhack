"""``dat/Cav-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Caveman's quest filler level B: the same mines-fill shape as
Cav-fila with the bigger table (12 objects, four bugbears, two 'h'
class rows and two hill giants).

Lua -> Python notes: the same double-level_init / mines-observable /
no-lit (BOOL_RANDOM) / explicit-peaceful / class-glyph notes as
Cav-fila.  This file's mines init is the WALLED variant (bg=" ",
walled=true, the same call as Cav-fila).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the monster rows, in the Lua's order (four bugbears, two 'h'
# class rows, two hill giants).
_MONSTERS: Tuple[Tuple[str, int], ...] = (
    ("bugbear", 4),
    ("h", 2),
    ("hill giant", 2),
)

_OBJECTS = 12
_TRAPS = 4


@register("Cav-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Cav-filb.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Hea-fila pattern).
    D.level_flags(des, "mazelevel", "noflip")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=" ",
        smoothed=True,
        joined=True,
        walled=True,
    )

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    for _ in range(_OBJECTS):
        D.object_(des)

    for _ in range(_TRAPS):
        D.trap(des)

    for ident, n in _MONSTERS:
        for _ in range(n):
            if ident == "h":
                D.monster(des, class_="h", peaceful=0)
            else:
                D.monster(des, id=ident, peaceful=0)
