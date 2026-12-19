"""``dat/minetn-2.lua`` hand-ported (PLAN-SPLEV.md §6 row 5, option D).

Minetown variant 2 -- "Town Square": one big lit 31x15 ordinary room
(the 5x5 alignment grid's centre cell) carrying ~17 subrooms -- the
seven gated gnome holes, the four shops (including the
``monkfoodshop()`` stand-in), the locked gnome lairs and the temple --
then the town watch, then the four fully random rooms (up /
down+trap+two gnomes / dwarf / trap+gnome) and ``des.random_corridors()``.

This module also carries the town's SHARED shims (``_percent``,
``_monkfoodshop``) -- minetn-3 .. -7 import them; the Lua's nhlib.lua
is shared the same way.

Lua -> Python notes:

  - The subroom coordinates are ROOM-RELATIVE (C's cvt_to_abscoord
    through the open room; the port's ``x=`` / ``y=`` kwargs go through
    ``Des._loc`` the same way -- the oracle note).
  - ``align[1]`` (nhlib.lua 24-25) is the SHUFFLED
    {"law","neutral","chaos"} list's first entry.  C shuffles it ONCE
    per Lua state (nhl_init, nhlua.c 2354-2357 -- BEFORE the program
    runs), so C's value is the SAME for every level of a run and is NOT
    reproducible from the game seed; the port's stand-in is a FIXED
    module constant (documented divergence -- the altar's alignment is
    the only reader and C's own value is run-random).
  - ``monkfoodshop()`` (nhlib.lua 47-52): the port reads the hero's
    name (the tut1 ``_hero_role`` stand-in -- "Hero" matches neither
    Monk nor Knight), so the default answer is "food shop".
  - The subroom ``des.door({state=..., wall=...})`` calls go through
    C's create_door on the open (sub)room's wall -- the port's
    ``des.door`` no-coordinate arm is the same.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: nhlib.lua 24-25's ``align`` -- the shuffled {"law","neutral",
# "chaos"}; ``align[1]`` is the first entry.  The port's stand-in is a
# fixed module constant (the divergence note above; C's per-run shuffle
# is not reproducible from the seed).
_ALIGN1 = "law"


@register("minetn-2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minetn-2.lua."""

    def _main_contents(_room):
        D.feature(des, type="fountain", x=17, y=5)
        D.feature(des, type="fountain", x=13, y=8)

        # the seven gated gnome holes (the Lua's percent(75) arms)
        if _percent(des, 75):
            _hole(des, x=2, y=0, door=("closed", "west"))
        if _percent(des, 75):
            _hole(des, x=5, y=0, door=("closed", "south"), lit=0)
        if _percent(des, 75):
            _hole(des, x=8, y=0, door=("closed", "east"))
        if _percent(des, 75):
            _hole(des, x=16, y=0, door=("closed", "west"), lit=1)
        if _percent(des, 75):
            _hole(des, x=19, y=0, door=("closed", "south"), lit=0)
        if _percent(des, 75):
            _hole(des, x=22, y=0, door=("closed", "south"), monster="gnome")
        if _percent(des, 75):
            _hole(des, x=25, y=0, door=("closed", "east"), lit=0)
        if _percent(des, 75):
            _hole(des, x=2, y=5, door=("closed", "north"), lit=1)
        if _percent(des, 75):
            _hole(des, x=5, y=5, door=("closed", "south"), lit=1)
        if _percent(des, 75):
            _hole(des, x=8, y=5, door=("locked", "north"), monster="gnome")

        D.room(
            des,
            type="shop",
            chance=90,
            lit=1,
            x=2,
            y=10,
            w=4,
            h=3,
            contents=_door_only(des, "closed", "west"),
        )
        D.room(
            des,
            type="tool shop",
            chance=90,
            lit=1,
            x=23,
            y=10,
            w=4,
            h=3,
            contents=_door_only(des, "closed", "east"),
        )
        D.room(
            des,
            type=_monkfoodshop(des),
            chance=90,
            lit=1,
            x=24,
            y=5,
            w=3,
            h=4,
            contents=_door_only(des, "closed", "north"),
        )
        D.room(
            des,
            type="candle shop",
            lit=1,
            x=11,
            y=10,
            w=4,
            h=3,
            contents=_door_only(des, "closed", "east"),
        )
        if _percent(des, 75):
            _hole(des, x=7, y=10, door=("locked", "north"), monster="gnome", lit=0)

        def _temple_contents(_sub):
            D.door(des, state="closed", wall="north")
            D.altar(des, x=2, y=2, align=_ALIGN1, type="shrine")
            D.monster(des, id="gnomish wizard")
            D.monster(des, id="gnomish wizard")

        D.room(
            des,
            type="temple",
            lit=1,
            x=19,
            y=5,
            w=4,
            h=4,
            contents=_temple_contents,
        )

        if _percent(des, 75):
            D.room(
                des,
                type="ordinary",
                lit=1,
                x=18,
                y=10,
                w=4,
                h=3,
                contents=_lair(des, "locked", "west", "gnome lord"),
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


def tail_rooms(des: "Des") -> None:
    """The four fully random rooms -- the Lua tail SHARED by minetn-2
    .. -7 (up / down+trap+two gnomes / dwarf / trap+gnome, same order)."""

    def _up_contents(_room):
        D.stair(des, dir="up")

    D.room(des, contents=_up_contents)

    def _down_contents(_room):
        D.stair(des, dir="down")
        D.trap(des)
        D.monster(des, id="gnome")
        D.monster(des, id="gnome")

    D.room(des, contents=_down_contents)

    def _dwarf_contents(_room):
        D.monster(des, id="dwarf")

    D.room(des, contents=_dwarf_contents)

    def _trap_contents(_room):
        D.trap(des)
        D.monster(des, id="gnome")

    D.room(des, contents=_trap_contents)


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold


def _monkfoodshop(des: "Des") -> str:
    """C: dat/nhlib.lua 47-52 -- monkfoodshop(): the Monk role gets the
    health food shop; the port reads the hero's name (the tut1
    ``_hero_role`` stand-in -- "Hero" matches neither)."""
    if des.world.hero.name == "Monk":
        return "health food shop"
    return "food shop"


def _door_only(des: "Des", state: str, wall: str):
    """A subroom whose contents are one door on the named wall."""

    def _contents(_sub):
        D.door(des, state=state, wall=wall)

    return _contents


def _lair(des: "Des", state: str, wall: str, monster_id: str):
    """A door + one monster (the lair contents)."""

    def _contents(_sub):
        D.door(des, state=state, wall=wall)
        D.monster(des, id=monster_id)

    return _contents


def _hole(
    des: "Des",
    *,
    x: int,
    y: int,
    door: tuple,
    lit: int = -1,
    monster: str | None = None,
):
    """A 2x2 gnome-hole subroom: an ordinary room, the door, and -- for
    the gated arms that carry one -- a gnome.  ``lit`` -1 is C's
    BOOL_RANDOM default (the room's own lit roll)."""
    contents = (
        _lair(des, door[0], door[1], monster) if monster else _door_only(des, *door)
    )
    D.room(des, type="ordinary", lit=lit, x=x, y=y, w=2, h=2, contents=contents)
