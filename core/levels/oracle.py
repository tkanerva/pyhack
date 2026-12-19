"""``dat/oracle.lua`` hand-ported (PLAN-SPLEV.md §6 row 4, option D).

The Oracle level: ``des.level_flags("noflip")`` only, then one big lit
ordinary room (11x9 at the room-grid's (3,3) cell) carrying the eight
historic "C"-class statues at pinned room-relative coordinates, the
nested ``delphi`` subroom (3x3, four fountains around the Oracle at
its centre, ``des.door({state="nodoor", wall="all"})``), and two random
monsters; then five more fully random rooms (up-stair + object,
down-stair + object + trap + two monsters, and three
object/trap/monster mixes), then ``des.random_corridors()``.

Lua -> Python notes:

  - The Lua has NO ``des.level_init`` call.  In C, ``makelevel`` runs
    ``clear_level_structures()`` (mklev.c 850-868: every square is the
    zeroed ``struct rm``) BEFORE ``makemaz(slev->proto)`` reaches
    ``load_special``, so the program runs on a clean slate: STONE
    (terrain 0) everywhere, unlit, no rooms.  The port's caller
    supplies the same shell -- an all-STONE ``Map`` -- so this module
    makes NO init call either (the ``build_level`` contract; the
    tutorial / bigrm programs call ``des.level_init`` because THEIR
    Lua files do).
  - ``des.room``'s ``x=3, y=3, xalign="center", yalign="center"`` is C
    create_room's 5x5 alignment grid (sp_lev.c 2865-2900): the (3,3)
    cell is the map centre, so on an 80x21 map the 11x9 room's floor
    lands at lx 34 / ly 8 with the clamps the port's ``create_room``
    carries.  The pinned statue / subroom coordinates are
    ROOM-RELATIVE (C's cvt_to_abscoord through the open room); the
    port's ``x=`` / ``y=`` kwargs go through ``Des._loc`` the same way.
  - ``montype = "C"`` is a one-character class glyph: ``_montype_fields``
    draws ``mkclass`` over class C (the "C" statue rows carry a random
    class -- the pins count statues, not species).
  - ``des.monster("Oracle", 1, 1)``: the row is M2_FEMALE, so the
    gender comes from the table (no rn2(2) draw); the G_UNIQ row is
    gated on G_EXTINCT like every explicit-id monster.
  - ``des.door({state="nodoor", wall="all"})`` is C's create_door with
    mask 0 (D_NODOOR): it WRITES a DOOR terrain square with an empty
    doormask (open), on a random wall of the open (delphi) room.
  - ``des.random_corridors()`` is C's makecorridors over the six rooms
    (the port hands it a fresh smeq list -- every room its own
    component -- the named divergence in ``_create_corridor``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..monst import MONS, PM_NAMES
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: the eight ``des.object({id="statue", montype="C", historic=true})``
# calls, in the Lua's order (room-relative coordinates).
_STATUE_COORDS = (
    (0, 0),
    (0, 8),
    (10, 0),
    (10, 8),
    (5, 1),
    (5, 7),
    (2, 4),
    (8, 4),
)

# C: the delphi subroom's four ``des.feature("fountain", x, y)`` calls,
# in the Lua's order (subroom-relative coordinates).
_FOUNTAIN_COORDS = (
    (0, 1),
    (1, 0),
    (1, 2),
    (2, 1),
)


@register("oracle")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/oracle.lua."""
    D.level_flags(des, "noflip")

    def _main_room_contents(_room):
        for x, y in _STATUE_COORDS:
            D.object_(des, id="statue", x=x, y=y, montype="C", historic=True)

        def _delphi_contents(_subroom):
            for x, y in _FOUNTAIN_COORDS:
                D.feature(des, type="fountain", x=x, y=y)
            D.monster(des, id="Oracle", x=1, y=1)
            D.door(des, state="nodoor", wall="all")

        D.room(
            des,
            type="delphi",
            lit=1,
            x=4,
            y=3,
            w=3,
            h=3,
            contents=_delphi_contents,
        )

        D.monster(des)
        D.monster(des)

    D.room(
        des,
        type="ordinary",
        lit=1,
        x=3,
        y=3,
        xalign="center",
        yalign="center",
        w=11,
        h=9,
        contents=_main_room_contents,
    )

    def _up_room_contents(_room):
        D.stair(des, dir="up")
        D.object_(des)

    D.room(des, contents=_up_room_contents)

    def _down_room_contents(_room):
        D.stair(des, dir="down")
        D.object_(des)
        D.trap(des)
        D.monster(des)
        D.monster(des)

    D.room(des, contents=_down_room_contents)

    def _mix1_contents(_room):
        D.object_(des)
        D.object_(des)
        D.monster(des)

    D.room(des, contents=_mix1_contents)

    def _mix2_contents(_room):
        D.object_(des)
        D.trap(des)
        D.monster(des)

    D.room(des, contents=_mix2_contents)

    def _mix3_contents(_room):
        D.object_(des)
        D.trap(des)
        D.monster(des)

    D.room(des, contents=_mix3_contents)

    D.random_corridors(des)


# The import-time tripwire: the species the delphi room pins by name
# (PM_NAMES carries the capitalised neutral name).
_ORACLE_PM = PM_NAMES.index("Oracle")
assert MONS[_ORACLE_PM] is not None
