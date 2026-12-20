"""``dat/Hea-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Healer's quest filler level B: no map fragment -- the mines fill
plus random stairs, random objects, the bigger underwater crowd, and
the four random traps.

Lua -> Python notes: the same double-level_init / mines-observable /
class-glyph notes as Hea-fila (the same file shape, one row longer).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the underwater crowd, in the Lua's order (the two rabid rats, the
# two "r" rows, the five giant eels, the two electric eels, the four
# "D" rows, the three "S" rows).
_MONSTERS = (
    ("rabid rat", 2),
    ("r", 2),
    ("giant eel", 5),
    ("electric eel", 2),
    ("D", 4),
    ("S", 3),
)


@register("Hea-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Hea-filb.lua."""
    # C: des.level_init({ style = "solidfill", fg = "P" });  -- the
    # FIRST of the file's two level_init calls.  C's fill is
    # overwritten by the mines init, but the call is NOT free:
    # splev_initlev 2992-2993 resolves the omitted ``lit`` with
    # rn2(2), so C's stream has one draw here.  The port runs
    # the call (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg="P")
    D.level_flags(des, "mazelevel", "noflip")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="P",
        smoothed=False,
        joined=True,
        lit=1,
        walled=False,
    )

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    for _ in range(11):
        D.object_(des)

    for ident, n in _MONSTERS:
        if ident in ("r", "D", "S"):
            for _ in range(n):
                D.monster(des, id=ident, peaceful=0)
        else:
            for _ in range(n):
                D.monster(des, id=ident)

    for _ in range(4):
        D.trap(des)
