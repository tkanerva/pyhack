"""``dat/Wiz-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Wizard's quest filler level A: six ``des.room`` blocks (the up
stairs / the two objects / the traps / the vampire bats) and
``des.random_corridors()`` -- NO ``level_init`` at all (the Arc-fila
shape: the program runs on C's ``clear_level_structures`` slate, the
all-STONE Map the caller supplies).

Lua -> Python notes:

  - The dat file has NO ``des.level_init``: the port calls neither
    level_init nor a map fragment (the Arc-fila / no-init shape).

  - Every ``des.room({type="ordinary", contents=function() ... end})``
    is the port's ``D.room(des, contents=...)``; the Lua's
    no-coordinate room draws C's random room (lspo_room 4037-4126),
    and the contents callback runs with the room OPEN (C's
    gc.coder->croom -- so the stairs / objects / monsters inside land
    in that room).

  - The ``{class="i", peaceful=0}`` rows are the class-glyph form
    ('i' is the IMP class in the port's DEFCHARS -- C's
    def_char_to_monclass answers S_IMP; the Wave-172 / 179 glyph
    lesson); the class draw is seed-dependent -- pin through the
    SEEDED name lists.  The explicit ``peaceful=0`` keeps the dat's
    field (the Wave-169 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the six room contents callbacks, in the Lua's order (one tuple of
# the des calls per room).
_ROOMS = (
    (("stair", "up"), ("object",), ("monster", "class", "i", 0)),
    (("object",), ("object",), ("monster", "class", "i", 0)),
    (
        ("object",),
        ("trap",),
        ("object",),
        ("monster", "id", "vampire bat"),
        ("monster", "id", "vampire bat"),
    ),
    (
        ("stair", "down"),
        ("object",),
        ("trap",),
        ("monster", "class", "i", 0),
        ("monster", "id", "vampire bat"),
    ),
    (("object",), ("object",), ("trap",), ("monster", "class", "i", 0)),
    (("object",), ("trap",), ("monster", "id", "vampire bat")),
)


def _run(des: "Des", calls) -> None:
    """One contents callback: the room's des calls in C's order."""
    for call in calls:
        kind = call[0]
        if kind == "stair":
            D.stair(des, dir=call[1])
        elif kind == "object":
            D.object_(des)
        elif kind == "trap":
            D.trap(des)
        elif call[1] == "class":
            D.monster(des, class_=call[2], peaceful=call[3])
        else:
            D.monster(des, id=call[2])


@register("Wiz-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Wiz-fila.lua."""
    for calls in _ROOMS:

        def _contents(_room, calls=calls):
            _run(des, calls)

        D.room(des, type="ordinary", contents=_contents)

    D.random_corridors(des)
