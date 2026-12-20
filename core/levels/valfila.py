"""``dat/Val-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Valkyrie's quest filler level A: the DOUBLE ``level_init`` mines
shell (``fg="."`` / ``bg="I"`` / ``smoothed=true`` / ``joined=true`` /
``lit=1`` / ``walled=false``), the coordinate-less up / down stairs,
the nine random objects, the seven-monster crowd (five fire ants + the
``a`` class row + one ``peaceful=0`` fire giant) and the seven random
traps.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg="I" first,
    then the mines init).  C runs both; the SECOND (mines) is the
    observable shape, so the port DROPS the first solidfill call with a
    note -- the named divergence (the Wave-172 double-init lesson).

  - The mines init carries ``lit=1`` (the dat's own field -- no
    BOOL_RANDOM draw here, the Cav-fila contrast).

  - The ``des.monster("a")`` row is the 1-char STRING form: 'a' is the
    ANT class in the port's DEFCHARS (C's def_monsyms; the Wave-168
    class-glyph lesson) -- the seeded draw lands on a giant ant.  The
    ``peaceful=0`` fire-giant row
    keeps the dat's explicit field (the Wave-169 lesson; the species
    is peace-incapable, so the mutation is expected to be masked --
    the Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

_OBJECTS = 9
_FIRE_ANTS = 5
_TRAPS = 7


@register("Val-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Val-fila.lua."""
    # C: des.level_init({ style = "solidfill", fg = "I" });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Cav-fila pattern).
    D.level_flags(des, "mazelevel", "icedpools", "noflip")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="I",
        smoothed=True,
        joined=True,
        lit=1,
        walled=False,
    )

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    for _ in range(_OBJECTS):
        D.object_(des)

    for _ in range(_FIRE_ANTS):
        D.monster(des, id="fire ant")
    D.monster(des, class_="a")
    D.monster(des, id="fire giant", peaceful=0)

    for _ in range(_TRAPS):
        D.trap(des)
