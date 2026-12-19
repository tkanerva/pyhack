"""``dat/Bar-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Barbarian's quest filler level A: no map fragment at all -- the
mines fill plus random stairs, random objects, the four random traps
and a small ogre / rock-troll crowd.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg=" " first,
    then mines -- the upstream "lit field" pattern, the Hea-fila /
    Kni-strt shape).  C runs both (lspo_level_init 3846-3885 just
    re-fills); the SECOND (mines) is the observable shape (mkmap
    through core.mkmap), so the port DROPS the first solidfill call
    with a note -- the named divergence.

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
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Hea-fila pattern).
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
