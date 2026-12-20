"""``dat/Sam-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Samurai's quest filler level A: the double ``level_init`` mines
shell (``fg="."`` / ``bg="P"`` / ``smoothed=true`` / ``joined=true`` /
``walled=true`` -- no ``lit`` field, C's BOOL_RANDOM -> rn2(2), the
Cav-fila shape), the coordinate-less up / down stairs, the nine random
objects, the seven-monster crowd (one ``d`` class row + five wolves +
one stalker) and the four random traps.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg=" " first,
    then the mines init).  C runs both (lspo_level_init 3846-3885 just
    re-fills); the SECOND (mines) is the observable shape, so the port
    DROPS the first solidfill call with a note -- the named divergence
    (the Wave-172 double-init lesson).

  - The mines init carries NO ``lit`` field: C's BOOL_RANDOM ->
    rn2(2), so the port must NOT pass ``lit=`` then (the Cav-fila /
    -filb lesson).  The seeded roll is 0 (the whole level UNLIT --
    the measured shape).

  - The ``des.monster("d")`` row is the 1-char class-glyph form
    (``class_=`` through mkclass): 'd' is the DOG class in the port's
    DEFCHARS (S_DOG, monst_defs.py 180 -- NOT the Dragon class; the
    Wave-168 class-glyph lesson).  The seeded draw lands on a jackal
    (a DOG-class species).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

_OBJECTS = 9
_TRAPS = 4


@register("Sam-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Sam-fila.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Cav-fila pattern).
    D.level_flags(des, "mazelevel", "noflip")
    # The mines init (the file's second level_init; no lit field --
    # C's BOOL_RANDOM -> rn2(2)).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="P",
        smoothed=True,
        joined=True,
        walled=True,
    )

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    for _ in range(_OBJECTS):
        D.object_(des)

    D.monster(des, class_="d")
    for _ in range(5):
        D.monster(des, id="wolf")
    D.monster(des, id="stalker")

    for _ in range(_TRAPS):
        D.trap(des)
