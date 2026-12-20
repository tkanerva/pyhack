"""``dat/Rog-fila.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Rogue's quest filler level A: six ``des.room`` blocks (no
``level_init`` -- C's ``clear_level_structures`` slate, the Arc-fila /
Pri-fila shape) and ``des.random_corridors()``.  All six rooms are
``type="ordinary"``; the monsters are the leprechaun / water nymph /
guardian naga rows plus ONE ``{class = "l"}`` (LEPRECHAUN class) row
(room 4).

Lua -> Python notes:

  - The dat file has NO ``des.level_init``: the program runs on C's
    ``clear_level_structures`` slate (the all-STONE Map the caller
    supplies -- the minetn-6 / no-init shape).

  - Every ``des.room({type=..., contents=function() ... end})`` is the
    port's ``D.room(des, type=..., contents=...)``; the Lua's
    no-coordinate room draws C's random room (lspo_room 4037-4126), and
    the contents callback runs with the room OPEN (C's gc.coder->croom
    -- so the stairs / objects / traps / monsters inside land in that
    room).

  - The 1-char ``{class = "l"}`` row is the CLASS-glyph form ('l' is
    the LEPRECHAUN class in the port's DEFCHARS -- the Wave-168
    class-glyph lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the six room contents callbacks, in the Lua's order (one tuple of
# the des calls per room).
_ROOMS: Tuple = (
    (("stair", "up"), ("object",), ("monster", "leprechaun")),
    (
        ("object",),
        ("object",),
        ("monster", "leprechaun"),
        ("monster", "guardian naga"),
    ),
    (
        ("object",),
        ("trap",),
        ("trap",),
        ("object",),
        ("monster", "water nymph"),
    ),
    (
        ("stair", "down"),
        ("object",),
        ("trap",),
        ("trap",),
        ("monster", "l"),
        ("monster", "guardian naga"),
    ),
    (
        ("object",),
        ("object",),
        ("trap",),
        ("trap",),
        ("monster", "leprechaun"),
    ),
    (
        ("object",),
        ("trap",),
        ("trap",),
        ("monster", "leprechaun"),
        ("monster", "water nymph"),
    ),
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


@register("Rog-fila")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Rog-fila.lua."""
    for calls in _ROOMS:

        def _contents(_room, calls=calls):
            _run(des, calls)

        D.room(des, type="ordinary", contents=_contents)

    D.random_corridors(des)
