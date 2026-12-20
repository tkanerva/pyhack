"""``dat/Rog-filb.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Rogue's quest filler level B: BYTE-IDENTICAL to Rog-fila's six
rooms (verified against the dat file) -- the same no-init / room-open
/ class-glyph notes (see rogfila.py); filb imports fila's ``_run``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register
from .rogfila import _ROOMS, _run

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des


@register("Rog-filb")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Rog-filb.lua."""
    for calls in _ROOMS:

        def _contents(_room, calls=calls):
            _run(des, calls)

        D.room(des, type="ordinary", contents=_contents)

    D.random_corridors(des)
