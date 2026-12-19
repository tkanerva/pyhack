"""``dat/Arc-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Archeologist's quest filler level A: six ``des.room`` blocks (the
up stairs / the down stairs / the two objects / the traps / the 'S'
class rows and the one human mummy) and ``des.random_corridors()``.

Lua -> Python notes:

  - The dat file has NO ``des.level_init``: the program runs on C's
    ``clear_level_structures`` slate (the all-STONE Map the caller
    supplies -- the minetn-6 / no-init shape), so the port calls
    neither level_init nor a map fragment.

  - Every ``des.room({type="ordinary", contents=function() ... end})``
    is the port's ``D.room(des, contents=...)``; the Lua's no-coordinate
    room draws C's random room (lspo_room 4037-4126), and the contents
    callback runs with the room OPEN (C's gc.coder->croom -- so the
    stairs / objects / monsters inside land in that room).

  - The 1-char ``des.monster("S")`` rows are the CLASS glyph form (the
    Wave-163 arm): 'S' is the SNAKE class (C's def_monsyms).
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
    (("stair", "up"), ("object",), ("monster", "S")),
    (("object",), ("object",), ("monster", "S")),
    (("object",), ("trap",), ("object",), ("monster", "S")),
    (
        ("stair", "down"),
        ("object",),
        ("trap",),
        ("monster", "S"),
        ("monster", "human mummy"),
    ),
    (("object",), ("object",), ("trap",), ("monster", "S")),
    (("object",), ("trap",), ("monster", "S")),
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
        else:
            D.monster(des, id=call[1])


@register("Arc-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Arc-fila.lua."""
    for calls in _ROOMS:

        def _contents(_room, calls=calls):
            _run(des, calls)

        D.room(des, type="ordinary", contents=_contents)

    D.random_corridors(des)
