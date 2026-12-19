"""``dat/minetn-7.lua`` hand-ported (PLAN-SPLEV.md §6 row 5, option D).

Minetown variant 7 by Kelly Bailey -- "Bazaar Town": one big lit 30x15
ordinary room (the 5x5 alignment grid's centre cell) carrying 18
subrooms -- two fountains, the ten gated ``percent(75)`` gnome holes,
the five ``chance``-gated shops (the ``monkfoodshop()`` stand-in twice,
the tool / candle / general shops), the sink room, the temple -- then
the town watch and the gnome / monkey crowd, then the four fully random
rooms and ``des.random_corridors()``.

Lua -> Python notes:

  - The subroom coordinates are ROOM-RELATIVE (the oracle note); the
    gated holes' ``lit`` values are the Lua's own (1 / 0 / absent ->
    C's BOOL_RANDOM).
  - ``des.door({state="closed", wall="south", pos=0})`` carries the
    explicit wall POSITION (C's create_door pos arm -- the port's
    ``des.door`` no-coordinate arm carries ``pos`` the same way).
  - ``des.monster("n")`` is the one-character class glyph -- lowercase
    "n" is C's NYMPH class (def_monsyms; UPPERCASE "N" is the naga
    class).  The port's DEFCHARS carries S_NYMPH: "n" the same way.
  - ``des.feature("sink", 00,00)`` is room-relative (0,0) -- the sink
    room's own corner.
  - ``align[1]`` / ``_monkfoodshop`` / ``_percent`` / the tail rooms
    are the shared shims (the minetn-2 notes).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register
from .minetn2 import (
    _ALIGN1,
    _door_only,
    _monkfoodshop,
    _percent,
    tail_rooms,
)

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des


@register("minetn-7")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minetn-7.lua."""

    def _main_contents(_room):
        D.feature(des, type="fountain", x=12, y=7)
        D.feature(des, type="fountain", x=11, y=13)

        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                x=2,
                y=2,
                w=4,
                h=2,
                contents=_door_only(des, "closed", "south"),
            )
        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                x=7,
                y=2,
                w=2,
                h=2,
                contents=_door_only(des, "closed", "north"),
            )
        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                x=7,
                y=5,
                w=2,
                h=2,
                contents=_door_only(des, "closed", "south"),
            )
        if _percent(des, 75):

            def _zoo_contents(_sub):
                D.monster(des, id="gnome")
                D.monster(des, id="monkey")
                D.monster(des, id="monkey")
                D.monster(des, id="monkey")
                D.door(des, state="closed", wall="south")

            D.room(
                des,
                type="ordinary",
                lit=1,
                x=10,
                y=2,
                w=3,
                h=4,
                contents=_zoo_contents,
            )
        if _percent(des, 75):

            def _naga_contents(_sub):
                D.door(des, state="closed", wall="south", pos=0)
                D.monster(des, id="n")

            D.room(
                des,
                type="ordinary",
                x=14,
                y=2,
                w=4,
                h=2,
                contents=_naga_contents,
            )
        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                x=16,
                y=5,
                w=2,
                h=2,
                contents=_door_only(des, "closed", "south"),
            )
        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                lit=0,
                x=19,
                y=2,
                w=2,
                h=2,
                contents=_lair_locked_east(des, "gnome king"),
            )

        D.room(
            des,
            type=_monkfoodshop(des),
            chance=50,
            lit=1,
            x=19,
            y=5,
            w=2,
            h=3,
            contents=_door_only(des, "closed", "south"),
        )
        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                x=2,
                y=7,
                w=2,
                h=2,
                contents=_door_only(des, "closed", "east"),
            )
        D.room(
            des,
            type="tool shop",
            chance=50,
            lit=1,
            x=2,
            y=10,
            w=2,
            h=3,
            contents=_door_only(des, "closed", "south"),
        )
        D.room(
            des,
            type="candle shop",
            lit=1,
            x=5,
            y=10,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "north"),
        )
        if _percent(des, 75):

            def _gnome_lair(_sub):
                D.door(des, state="locked", wall="west")
                D.monster(des, id="G")

            D.room(
                des,
                type="ordinary",
                x=11,
                y=10,
                w=2,
                h=2,
                contents=_gnome_lair,
            )
        D.room(
            des,
            type="shop",
            chance=60,
            lit=1,
            x=14,
            y=10,
            w=2,
            h=3,
            contents=_door_only(des, "closed", "north"),
        )
        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                x=17,
                y=11,
                w=4,
                h=2,
                contents=_door_only(des, "closed", "north"),
            )
        if _percent(des, 75):

            def _sink_contents(_sub):
                D.door(des, state="closed", wall="south")
                D.feature(des, type="sink", x=0, y=0)

            D.room(
                des,
                type="ordinary",
                x=22,
                y=11,
                w=2,
                h=2,
                contents=_sink_contents,
            )
        D.room(
            des,
            type=_monkfoodshop(des),
            chance=50,
            lit=1,
            x=25,
            y=11,
            w=3,
            h=2,
            contents=_door_only(des, "closed", "east"),
        )
        D.room(
            des,
            type="tool shop",
            chance=30,
            lit=1,
            x=25,
            y=2,
            w=3,
            h=3,
            contents=_door_only(des, "closed", "west"),
        )

        def _temple_contents(_sub):
            D.door(des, state="closed", wall="west")
            D.altar(des, x=2, y=1, align=_ALIGN1, type="shrine")
            D.monster(des, id="gnomish wizard")
            D.monster(des, id="gnomish wizard")

        D.room(
            des,
            type="temple",
            lit=1,
            x=24,
            y=6,
            w=4,
            h=4,
            contents=_temple_contents,
        )

        # The Town Watch + the crowd
        for _i in range(4):
            D.monster(des, id="watchman", peaceful=1)
        D.monster(des, id="watch captain", peaceful=1)
        for _i in range(3):
            D.monster(des, id="gnome")
        D.monster(des, id="gnome lord")
        D.monster(des, id="monkey")
        D.monster(des, id="monkey")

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


def _lair_locked_east(des: "Des", monster_id: str):
    """The locked east-door lair (the Lua's ``gnome king`` arm)."""

    def _contents(_sub):
        D.door(des, state="locked", wall="east")
        D.monster(des, id=monster_id)

    return _contents
