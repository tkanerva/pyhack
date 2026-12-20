"""``dat/Tou-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Tourist's quest filler level A: the DOUBLE ``level_init`` mines
shell (``fg="."`` / ``bg=" "`` / ``smoothed=true`` / ``joined=true`` /
``walled=true`` -- NO ``lit`` field, so C's BOOL_RANDOM draws
``rn2(2)``; the first solidfill's own rn2(2) draw is kept, the Wave-185
fix), the
coordinate-less up / down stairs, the seven random objects, the four
random traps, the five ``peaceful=0`` soldiers + the ``{class="H"}`` /
``{class="C"}`` rows (the GIANT / SPIDER classes) + the Ankh-Morpork
citizens (the ``peaceful=1`` dwarf + the two ``percent(50)`` gated
crowd blocks: two dwarves, two rock trolls).

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg=" " first,
    then the mines init).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2).
    The port runs the call too (the Wave-185 fix); the SECOND (mines)
    is the observable shape and overwrites the first fill.

  - The mines init carries NO ``lit`` field -- the port must NOT pass
    ``lit=`` (the Wave-172 Cav-fila lesson); the seeded roll is pinned
    by the lit-count pin.

  - The ``{class="H", peaceful=0}`` / ``{class="C", peaceful=0}``
    rows are the class-glyph form ('H' is the GIANT class, 'C' the
    SPIDER class -- the Wave-172 / 179 lessons); the class draw is
    seed-dependent -- pin through the SEEDED name lists.

  - The ``peaceful=1`` citizen rows are peaceful-observable (the
    Wave-169 field lesson): the dwarf / rock troll species are
    peace-capable, so the field pins.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

_OBJECTS = 7
_TRAPS = 4
_SOLDIERS = 5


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
    # the fragment-free filler: nothing else to shape


@register("Tou-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Tou-fila.lua."""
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

    for _ in range(_SOLDIERS):
        D.monster(des, id="soldier", peaceful=0)
    D.monster(des, class_="H", peaceful=0)
    D.monster(des, class_="C", peaceful=0)
    # Ankh-Morpork citizens
    D.monster(des, id="dwarf", peaceful=1)
    if _percent(des, 50):
        D.monster(des, id="dwarf", peaceful=1)
        D.monster(des, id="dwarf", peaceful=1)
    if _percent(des, 50):
        D.monster(des, id="rock troll", peaceful=1)
        D.monster(des, id="rock troll", peaceful=1)


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold) = math.random(0,
    99) < threshold = rn2(100) < threshold."""
    return des.rng.rn2(100) < threshold
