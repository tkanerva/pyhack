"""``dat/minetn-3.lua`` hand-ported (PLAN-SPLEV.md §6 row 5, option D).

Minetown variant 3 by Kelly Bailey -- "Alley Town": one big lit 31x15
ordinary room (the 5x5 alignment grid's centre cell) carrying 16
subrooms -- two fountains, the tool / wand / candle shops (three behind
``chance`` rolls), the locked gnome lairs (three with the ``random``
xalign sentinel), the temple, and the ``monkfoodshop()`` stand-in --
then the town watch, then the four fully random rooms and
``des.random_corridors()``.

Lua -> Python notes:

  - The subroom coordinates are ROOM-RELATIVE (the oracle note); the
    ``random`` xalign entries are C's -1 sentinel (the port's
    ``_ROOM_XALIGN`` carries "random": -1).
  - ``des.monster("G")`` is the one-character class glyph (C's
    mkclass over class G -- the gnome class); the port's ``monster``
    treats a 1-char ``id`` as ``class_`` the same way.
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


@register("minetn-3")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minetn-3.lua."""

    def _main_contents(_room):
        D.feature(des, type="fountain", x=1, y=6)
        D.feature(des, type="fountain", x=29, y=13)

        D.room(
            des,
            type="ordinary",
            x=2,
            y=2,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "south"),
        )
        D.room(
            des,
            type="tool shop",
            chance=30,
            lit=1,
            x=5,
            y=3,
            w=2,
            h=3,
            contents=_door_only(des, "closed", "south"),
        )
        D.room(
            des,
            type="ordinary",
            x=2,
            y=10,
            w=2,
            h=3,
            contents=_lair(des, "locked", "north", "G"),
        )
        D.room(
            des,
            type="ordinary",
            x=5,
            y=9,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "north"),
        )

        def _temple_contents(_sub):
            D.door(des, state="closed", wall="east")
            D.altar(des, x=1, y=1, align=_ALIGN1, type="shrine")
            D.monster(des, id="gnomish wizard")
            D.monster(des, id="gnomish wizard")

        D.room(
            des,
            type="temple",
            lit=1,
            x=10,
            y=2,
            w=3,
            h=4,
            contents=_temple_contents,
        )

        D.room(
            des,
            type="ordinary",
            x=11,
            y=7,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "west"),
        )
        D.room(
            des,
            type="shop",
            lit=1,
            x=10,
            y=10,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "west"),
        )
        D.room(
            des,
            type="ordinary",
            xalign="random",
            x=14,
            y=8,
            w=2,
            h=2,
            contents=_lair(des, "locked", "north", "G"),
        )
        D.room(
            des,
            type="ordinary",
            xalign="random",
            x=14,
            y=11,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "south"),
        )
        D.room(
            des,
            type="tool shop",
            chance=40,
            lit=1,
            x=17,
            y=10,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "north"),
        )
        D.room(
            des,
            type="ordinary",
            x=21,
            y=11,
            w=2,
            h=2,
            contents=_lair(des, "locked", "east", "G"),
        )
        D.room(
            des,
            type=_monkfoodshop(des),
            chance=90,
            lit=1,
            x=26,
            y=8,
            w=3,
            h=2,
            contents=_door_only(des, "closed", "west"),
        )
        D.room(
            des,
            type="ordinary",
            xalign="random",
            x=16,
            y=2,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "west"),
        )
        D.room(
            des,
            type="ordinary",
            xalign="random",
            x=19,
            y=2,
            w=2,
            h=2,
            contents=_door_only(des, "closed", "north"),
        )
        D.room(
            des,
            type="wand shop",
            chance=30,
            lit=1,
            x=19,
            y=5,
            w=3,
            h=2,
            contents=_door_only(des, "closed", "west"),
        )
        D.room(
            des,
            type="candle shop",
            lit=1,
            x=25,
            y=2,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "south"),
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
        w=31,
        h=15,
        contents=_main_contents,
    )

    tail_rooms(des)
    D.random_corridors(des)
