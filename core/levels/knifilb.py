"""``dat/Kni-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Knight's quest filler level B: the same mines fill as Kni-fila with
11 random objects, the four random traps and the larger crowd (four
quasits, the ``{class="i"}`` INVISIBLE class row, three ochre jellies).

Lua -> Python notes: the file is Kni-fila's shape with the counts
changed -- the double ``level_init`` (the first solidfill dropped with a
note), the coordinate-less stairs, the ``peaceful=0`` on every monster
row, and the ``{class="i"}`` class-glyph row (the ``class_=`` kwarg).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the monster rows, in the Lua's order (four quasits, the 'i' class
# row, three ochre jellies).
_MONSTERS: Tuple[Tuple[str, int], ...] = (
    ("quasit", 4),
    ("i", 1),
    ("ochre jelly", 3),
)

_OBJECTS = 11
_TRAPS = 4


@register("Kni-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Kni-filb.lua."""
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
