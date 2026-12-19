"""``dat/Arc-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Archeologist's quest filler level B: the same six-room shape as
Arc-fila with the first three rooms' guard rows swapped to the 'M'
(MUMMY) class -- the same no-init / room-open / class-glyph notes (see
arcfila.py).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register
from .arcfila import _run

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the six room contents callbacks, in the Lua's order.
_ROOMS = (
    (("stair", "up"), ("object",), ("monster", "M")),
    (("object",), ("object",), ("monster", "M")),
    (("object",), ("trap",), ("object",), ("monster", "M")),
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


@register("Arc-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Arc-filb.lua."""
    for calls in _ROOMS:

        def _contents(_room, calls=calls):
            _run(des, calls)

        D.room(des, type="ordinary", contents=_contents)

    D.random_corridors(des)
