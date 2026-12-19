"""``dat/Mon-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Monk's quest filler level A: six ``des.room`` blocks (no
``level_init`` -- C's ``clear_level_structures`` slate, the Arc-fila
shape) and ``des.random_corridors()``.

Lua -> Python notes:

  - The dat file has NO ``des.level_init``: the program runs on C's
    ``clear_level_structures`` slate (the all-STONE Map the caller
    supplies -- the minetn-6 / no-init shape), so the port calls
    neither level_init nor a map fragment.

  - Every ``des.room({type="ordinary", contents=function() ... end})``
    is the port's ``D.room(des, contents=...)``; the Lua's
    no-coordinate room draws C's random room (lspo_room 4037-4126), and
    the contents callback runs with the room OPEN (C's gc.coder->croom
    -- so the stairs / objects / traps / monsters inside land in that
    room).

  - The ``{class="E", peaceful=0}`` / ``{class="X", peaceful=0}`` rows
    are the CLASS-glyph form (the ``class_=`` kwarg): 'E' is the
    ELEMENTAL class and 'X' the XORN class; the explicit ``peaceful=0``
    is C's table-form field (the Wave-169 lesson -- pinned even where
    makemon's own default would agree).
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
    (("stair", "up"), ("object",), ("monster", "class", "E")),
    (("object",), ("object",), ("monster", "class", "E")),
    (
        ("object",),
        ("trap",),
        ("object",),
        ("monster", "xorn"),
        ("monster", "earth elemental"),
    ),
    (
        ("stair", "down"),
        ("object",),
        ("trap",),
        ("monster", "class", "E"),
        ("monster", "earth elemental"),
    ),
    (("object",), ("object",), ("trap",), ("monster", "class", "X")),
    (("object",), ("trap",), ("monster", "earth elemental")),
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
        elif kind == "monster" and call[1] == "class":
            D.monster(des, class_=call[2], peaceful=0)
        else:
            D.monster(des, id=call[1])


@register("Mon-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Mon-fila.lua."""
    for calls in _ROOMS:

        def _contents(_room, calls=calls):
            _run(des, calls)

        D.room(des, type="ordinary", contents=_contents)

    D.random_corridors(des)
