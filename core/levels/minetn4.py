"""``dat/minetn-4.lua`` hand-ported (PLAN-SPLEV.md §6 row 5, option D).

Minetown variant 4 by Kelly Bailey -- "College Town": one big lit 30x15
ordinary room (the 5x5 alignment grid's centre cell) carrying 12
subrooms -- two fountains, the book / candle / tool shops, the temple,
the kobold-shaman lair with a kitten and a cat (``des.monster("f")`` --
the class glyph, class F), the ``monkfoodshop()`` stand-in -- then the
town watch, then the four fully random rooms and
``des.random_corridors()``.

Lua -> Python notes:

  - The subroom coordinates are ROOM-RELATIVE (the oracle note); every
    subroom here is ungated -- the only town variant whose shops carry
    ``chance`` instead of ``percent`` gates.
  - ``align[1]`` / ``monkfoodshop()`` / the tail rooms are the shared
    shims (the minetn-2 notes).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register
from .minetn2 import (
    _ALIGN1,
    _door_only,
    _lair,
    _monkfoodshop,
    tail_rooms,
)

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des


@register("minetn-4")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minetn-4.lua."""

    def _main_contents(_room):
        D.feature(des, type="fountain", x=8, y=7)
        D.feature(des, type="fountain", x=18, y=7)

        D.room(
            des,
            type="book shop",
            lit=1,
            x=4,
            y=2,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "south"),
        )
        D.room(
            des,
            type="ordinary",
            x=8,
            y=2,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "south"),
        )

        def _temple_contents(_sub):
            D.door(des, state="closed", wall="south")
            D.altar(des, x=2, y=1, align=_ALIGN1, type="shrine")
            D.monster(des, id="gnomish wizard")
            D.monster(des, id="gnomish wizard")

        D.room(
            des,
            type="temple",
            lit=1,
            x=11,
            y=3,
            w=5,
            h=4,
            contents=_temple_contents,
        )
        D.room(
            des,
            type="ordinary",
            x=19,
            y=2,
            w=2,
            h=2,
            contents=_lair(des, "locked", "east", "G"),
        )
        D.room(
            des,
            type="candle shop",
            lit=1,
            x=22,
            y=2,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "south"),
        )
        D.room(
            des,
            type="ordinary",
            x=26,
            y=2,
            w=2,
            h=2,
            contents=_lair(des, "locked", "east", "G"),
        )
        D.room(
            des,
            type="tool shop",
            chance=90,
            lit=1,
            x=4,
            y=10,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "north"),
        )

        def _kobold_contents(_sub):
            D.door(des, state="locked", wall="south")
            D.monster(des, id="kobold shaman")
            D.monster(des, id="kobold shaman")
            D.monster(des, id="kitten")
            D.monster(des, id="f")

        D.room(
            des,
            type="ordinary",
            x=8,
            y=11,
            w=2,
            h=2,
            contents=_kobold_contents,
        )
        D.room(
            des,
            type=_monkfoodshop(des),
            chance=90,
            lit=1,
            x=11,
            y=11,
            w=3,
            h=2,
            contents=_door_only(des, "closed", "east"),
        )
        D.room(
            des,
            type="ordinary",
            x=17,
            y=11,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "west"),
        )
        D.room(
            des,
            type="ordinary",
            x=20,
            y=10,
            w=2,
            h=2,
            contents=_lair(des, "locked", "north", "G"),
        )
        D.room(
            des,
            type="shop",
            chance=90,
            lit=1,
            x=23,
            y=10,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "north"),
        )

        # The Town Watch
        for _i in range(4):
            D.monster(des, id="watchman", peaceful=1)
        D.monster(des, id="watch captain", peaceful=1)

    D.room(
        des,
        type="ordinary",
        lit=1,
        x=3,
        y=3,
        xalign="center",
        yalign="center",
        w=30,
        h=15,
        contents=_main_contents,
    )

    tail_rooms(des)
    D.random_corridors(des)
