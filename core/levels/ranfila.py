"""``dat/Ran-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Ranger's quest filler level A: the DOUBLE ``level_init`` mines
shell (``fg="."`` / ``bg="T"`` / ``smoothed=true`` / ``joined=true`` /
``walled=true`` -- NO ``lit`` field, so C's BOOL_RANDOM draws
``rn2(2)``; the first solidfill DROPPED with a note), the
coordinate-less up / down stairs, the seven random objects, the
seven-monster crowd (the two ``peaceful=0`` mountain centaurs + the
two ``peaceful=0`` forest centaurs + the ``{class="C"}`` row + the
``peaceful=0`` scorpion) and the four random traps.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg=" " first,
    then the mines init).  C runs both; the SECOND (mines) is the
    observable shape, so the port DROPS the first solidfill call with a
    note -- the named divergence (the Wave-172 double-init lesson).

  - The mines init carries NO ``lit`` field -- C's BOOL_RANDOM -> the
    port must NOT pass ``lit=`` then (the Wave-172 Cav-fila lesson);
    the ``bg="T"`` gives TREE fill squares around the mkmap walk.

  - The ``{class="C", peaceful=0}`` row is the class-glyph form: 'C'
    is the SPIDER class (19) in the port's DEFCHARS -- the Wave-179
    MEASURED fact: the seeded draw lands on a SCORPION (the class draw
    is seed-dependent; the scorpion species IS the SPIDER class) --
    pin through the mlet counts / the SEEDED name lists (the Wave-168 /
    172 class-glyph lesson).  The centaur / scorpion rows keep the
    dat's explicit ``peaceful=0`` (the Wave-169 lesson; the
    always-hostile species' mutation is expected to be masked -- the
    Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

_OBJECTS = 7
_MOUNTAIN_CENTAURS = 2
_FOREST_CENTAURS = 2
_COCKATRICE_ROW = 1
_SCORPION_ROW = 1
_TRAPS = 4


@register("Ran-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Ran-fila.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Cav-fila pattern).
    D.level_flags(des, "mazelevel", "noflip")
    # The mines init (the file's second level_init -- NO lit field:
    # C's BOOL_RANDOM draw, the Wave-172 lesson).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="T",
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

    for _ in range(_MOUNTAIN_CENTAURS):
        D.monster(des, id="mountain centaur", peaceful=0)
    for _ in range(_FOREST_CENTAURS):
        D.monster(des, id="forest centaur", peaceful=0)
    D.monster(des, class_="C", peaceful=0)
    D.monster(des, id="scorpion", peaceful=0)
