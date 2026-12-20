"""``dat/Bar-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Barbarian's quest filler level B: the same mines-fill shape as
Bar-fila with the bigger table (11 objects, a 7-ogre / 3-troll crowd
and the closing 'T' class row).

Lua -> Python notes: the same double-level_init / mines-observable /
explicit-peaceful / class-glyph notes as Bar-fila.  This file's mines
init is the WALLED variant (bg=" ", walled=true).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the monster rows, in the Lua's order (seven ogres, the 'O' class
# row, three rock trolls, the closing 'T' class row).
_MONSTERS = (
    ("ogre", 7),
    ("O", 1),
    ("rock troll", 3),
    ("T", 1),
)

_OBJECTS = 11
_TRAPS = 4


@register("Bar-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Bar-filb.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls.  C's fill is
    # overwritten by the mines init, but the call is NOT free:
    # splev_initlev 2992-2993 resolves the omitted ``lit`` with
    # rn2(2), so C's stream has one draw here.  The port runs
    # the call (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=" ",
        smoothed=True,
        joined=True,
        lit=0,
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
            D.monster(des, id=ident, peaceful=0)
