"""``dat/Pri-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Priest's quest filler level B: six ``des.room`` blocks (no
``level_init`` -- C's ``clear_level_structures`` slate, the Mon-filb /
Arc-filb shape) and ``des.random_corridors()``.  Like Pri-fila there
are NO class rows: rooms 2, 4 and 6 carry ``type="morgue"`` and the
monsters are plain ``human zombie`` / ``wraith`` rows (three rooms
carry BOTH).

Lua -> Python notes:

  - The dat file has NO ``des.level_init``: the program runs on C's
    ``clear_level_structures`` slate (the all-STONE Map the caller
    supplies -- the minetn-6 / no-init shape), so the port calls
    neither level_init nor a map fragment.

  - Every ``des.room({type=..., contents=function() ... end})`` is the
    port's ``D.room(des, type=..., contents=...)``; the Lua's
    no-coordinate room draws C's random room (lspo_room 4037-4126), and
    the contents callback runs with the room OPEN (C's gc.coder->croom).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the six room contents callbacks, in the Lua's order (one tuple of
# the des calls per room); the room types too ("ordinary" / "morgue").
_ROOMS = (
    (
        "ordinary",
        (
            ("stair", "up"),
            ("object",),
            ("monster", "human zombie"),
            ("monster", "wraith"),
        ),
    ),
    (
        "morgue",
        (("object",), ("object",), ("object",)),
    ),
    (
        "ordinary",
        (
            ("object",),
            ("trap",),
            ("object",),
            ("monster", "human zombie"),
            ("monster", "wraith"),
        ),
    ),
    (
        "morgue",
        (("stair", "down"), ("object",), ("object",), ("trap",)),
    ),
    (
        "ordinary",
        (
            ("object",),
            ("object",),
            ("trap",),
            ("monster", "human zombie"),
            ("monster", "wraith"),
        ),
    ),
    (
        "morgue",
        (("object",), ("trap",)),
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


@register("Pri-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Pri-filb.lua."""
    for rtype, calls in _ROOMS:

        def _contents(_room, calls=calls):
            _run(des, calls)

        D.room(des, type=rtype, contents=_contents)

    D.random_corridors(des)
