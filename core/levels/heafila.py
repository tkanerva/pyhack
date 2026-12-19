"""``dat/Hea-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Healer's quest filler level A: no map fragment at all -- the mines
fill plus random stairs, random objects, the underwater crowd, and the
four random traps.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg="P" first,
    then mines -- the upstream "lit field" pattern, the Hea-loca /
    Kni-strt shape).  C runs both (lspo_level_init 3846-3885 just
    re-fills); the SECOND (mines) is the observable shape (mkmap
    through core.mkmap), so the port DROPS the first solidfill call
    with a note -- the named divergence.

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
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Hea-loca pattern).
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
