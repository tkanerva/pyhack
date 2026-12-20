"""``dat/Tou-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Tourist's quest filler level B: the DOUBLE ``level_init`` mines
shell (the same parameter set as -fila -- NO ``lit``, C's BOOL_RANDOM;
the first solidfill's own rn2(2) draw is kept, the Wave-185 fix), the
coordinate-less up /
down stairs, the eleven random objects, the four random traps and the
crowd: the ``peaceful=0`` soldier + captain pair, the two ``H`` + the
``C`` class rows and the closing ``"s"`` STRING row (the SPIDER class).

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg=" " first,
    then the mines init).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2).
    The port runs the call too (the Wave-185 fix).

  - The mines init carries NO ``lit`` field -- the Wave-172 lesson.

  - The closing ``des.monster("s")`` is C's 1-char STRING arm (the
    class form through mkclass -- 's' is the SPIDER class, the
    Wave-168 / 179 lessons); the class draw is seed-dependent.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

_OBJECTS = 11
_TRAPS = 4


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=" ",
        smoothed=True,
        joined=True,
        walled=True,
    )


@register("Tou-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Tou-filb.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls (Wave 185: the port used
    # to drop it; its rn2(2) lit draw is not free).
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")
    # The mines init (the file's second level_init -- NO lit field:
    # C's BOOL_RANDOM draw, the Wave-172 lesson).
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

    D.monster(des, id="soldier", peaceful=0)
    D.monster(des, id="captain", peaceful=0)
    D.monster(des, id="captain", peaceful=0)
    D.monster(des, class_="H", peaceful=0)
    D.monster(des, class_="H", peaceful=0)
    D.monster(des, class_="C", peaceful=0)
    # C's 1-char STRING arm == the class-glyph form for 's' (the
    # SPIDER class); the port's kwargs-only convention spells it
    # class_= (the Wave-177 lesson).
    D.monster(des, class_="s")
