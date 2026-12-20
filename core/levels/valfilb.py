"""``dat/Val-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Valkyrie's quest filler level B: the DOUBLE ``level_init`` mines
shell (``fg="."`` / ``bg="L"`` / ``smoothed=true`` / ``joined=true`` /
``lit=1`` / ``walled=false``), the coordinate-less up / down stairs,
the eleven random objects, the seven-monster crowd (three fire ants +
the ``a`` class row + three ``peaceful=0`` fire giants) and the five
random fire traps + two random traps.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init -- the upstream "lit field" pattern; the Wave-172
    double-init lesson).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2)
    (lspo_level_init 3870 defaults a missing lit to BOOL_RANDOM).  The
    port runs the call too (the Wave-185 fix); the SECOND (mines) is
    the observable shape and overwrites the first fill.

  - The mines init carries ``lit=1`` (the dat's own field).

  - The ``des.monster("a")`` row is the 1-char STRING form: 'a' is the
    ANT class in the port's DEFCHARS (the Wave-168 class-glyph
    lesson) -- the seeded draw lands on a giant ant.  The
    ``peaceful=0`` fire-giant rows keep the dat's
    explicit field (the Wave-169 lesson; the species is
    peace-incapable, so the mutation is expected to be masked -- the
    Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

_OBJECTS = 11
_FIRE_ANTS = 3
_FIRE_GIANTS = 3
_FIRE_TRAPS = 5
_RANDOM_TRAPS = 2


@register("Val-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Val-filb.lua."""
    # C: des.level_init({ style = "solidfill", fg = "L" });  -- the
    # FIRST of the file's two level_init calls.  C's fill is
    # overwritten by the mines init, but the call is NOT free:
    # splev_initlev 2992-2993 resolves the omitted ``lit`` with
    # rn2(2), so C's stream has one draw here.  The port runs
    # the call (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg="L")
    D.level_flags(des, "mazelevel", "icedpools", "noflip")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="L",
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
    for _ in range(_FIRE_GIANTS):
        D.monster(des, id="fire giant", peaceful=0)

    for _ in range(_FIRE_TRAPS):
        D.trap(des, type="fire")
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
