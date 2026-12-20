"""``dat/Bar-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Barbarian's quest filler level A: no map fragment at all -- the
mines fill plus random stairs, random objects, the four random traps
and a small ogre / rock-troll crowd.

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

  - Every monster row carries ``peaceful=0`` (C's table form: an
    explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson).  The
    ``{class="O"}`` row is the class-glyph form (the ``class_=``
    kwarg): 'O' is the OGRE class (C's def_monsyms, monst_defs.py
    176-237).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the monster rows, in the Lua's order (two ogres, the 'O' class
# row, one rock troll).
_MONSTERS = (
    ("ogre", 2),
    ("O", 1),
    ("rock troll", 1),
)

_OBJECTS = 8
_TRAPS = 4


@register("Bar-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Bar-fila.lua."""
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
        bg=".",
        smoothed=True,
        joined=True,
        lit=0,
        walled=False,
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
