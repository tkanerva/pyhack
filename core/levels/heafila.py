"""``dat/Hea-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Healer's quest filler level A: no map fragment at all -- the mines
fill plus random stairs, random objects, the underwater crowd, and the
four random traps.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init -- the upstream "lit field" pattern; the Wave-172
    double-init lesson).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2)
    (lspo_level_init 3870 defaults a missing lit to BOOL_RANDOM).  The
    port runs the call too (the Wave-185 fix); the SECOND (mines) is
    the observable shape and overwrites the first fill.

  - The stairs carry NO coordinate: C's lspo_stair random arm draws
    through get_location (the port's des.stair same).

  - The 1-char ``{class="r"}`` / ``{class="D"}`` / ``{class="S"}``
    rows are the CLASS glyph form (the Wave-163 arm).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the underwater crowd, in the Lua's order (the rabid rat, the two
# "r" rows, the two giant eels, the electric eel, the four "D" rows,
# the three "S" rows).
_MONSTERS = (
    ("rabid rat", 1),
    ("r", 2),
    ("giant eel", 2),
    ("electric eel", 1),
    ("D", 4),
    ("S", 3),
)


@register("Hea-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Hea-fila.lua."""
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

    for _ in range(8):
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
