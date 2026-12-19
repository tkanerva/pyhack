"""``dat/Kni-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Knight's quest filler level A: no map fragment at all -- the mines
fill with ``bg="P"``, random up / down stairs, 8 random objects, the
four random traps and a small quasit / ochre-jelly crowd (with the
``{class="i"}`` INVISIBLE class row).

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg="." first,
    then mines -- the Wave-172 double-init lesson).  C runs both; the
    SECOND (mines) is the observable shape, so the port DROPS the
    first solidfill call with a note -- the named divergence.

  - The mines init carries ``bg="P"`` (the mapfrag legend's POOL --
    C's splev_initlev background fill) and ``lit=1`` (the dat's own).

  - The stairs carry NO coordinate: C's lspo_stair random arm draws
    through get_location (the port's des.stair same).

  - Every monster row carries ``peaceful=0`` (C's table form: an
    explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson).  The
    ``{class="i"}`` row is the class-glyph form (the ``class_=``
    kwarg): 'i' is the INVISIBLE class (C's def_monsyms).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the monster rows, in the Lua's order (four quasits, the 'i' class
# row, one ochre jelly).
_MONSTERS: Tuple[Tuple[str, int], ...] = (
    ("quasit", 4),
    ("i", 1),
    ("ochre jelly", 1),
)

_OBJECTS = 8
_TRAPS = 4


@register("Kni-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Kni-fila.lua."""
    # C: des.level_init({ style = "solidfill", fg = "." });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Hea-fila / Cav-fila pattern).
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

    for _ in range(_OBJECTS):
        D.object_(des)

    for ident, n in _MONSTERS:
        for _ in range(n):
            if ident == "i":
                D.monster(des, class_="i", peaceful=0)
            else:
                D.monster(des, id=ident, peaceful=0)

    for _ in range(_TRAPS):
        D.trap(des)
