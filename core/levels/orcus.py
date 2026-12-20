"""``dat/orcus.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: Orcus' ghost town).

The ``mazegrid`` shell, the 45x17 ``right``/``center`` fragment (a
ghost town of ruined walls), the ``bounds2`` protected-area
computation, the map contents (the west mazewalk, the unlit
selection-area region, the down stair, 24 boulders, 16 doors, the
sanctum altar, the morgue + two shop regions, eight random traps, ten
random objects, the ``math.random(0, 1)`` magic-marker / magic-lamp
gate, Orcus + the companions + the random undead crowd, five random
monsters) and the ``hell_tweaks(protected)`` tail.

Lua -> Python notes:

  - ``des.level_init({ style="mazegrid", bg="-" })`` fills the maze
    grid with ``-`` (HWALL) BEFORE the map; the ``selection.match("-")``
    / ``:bounds()`` / ``selection.fillrect(...)`` triple reads the
    WHOLE-level frame's grid (the Wave-187 ``_hell2`` shape: every
    corner through ``cvt_to_abscoord``).
  - ``des.region(selection.area(01,00,44,16),"unlit")`` is C's
    ``lspo_region`` argc==2 arm (sp_lev.c 5623-5641): a clone of the
    selection, NO grow for ``"unlit"`` (only ``"lit"`` grows), then
    ``sel_set_lit`` over every point.  ``selection.area`` converts its
    corners through ``get_location_coord`` (the fragment frame inside
    the contents callback), so the port's ``_area`` helper wraps the
    conversion.
  - ``des.door("nodoor", x, y)`` is D_NODOOR (mask 0) -- the square
    still becomes a DOOR tile (C's sel_set_door writes the terrain).
  - ``math.random(0, 1)`` is the nhlib 2-arg shim ``rn2(0 + 1 + 1 -
    0)`` + 0 = ``rn2(2)`` -> the port's ``randint(0, 1)`` (the house
    0-based convention).
  - the altar's ``type="sanctum"`` + ``align="noalign"``: C's
    create_altar (2446-2487) only ORs AM_SHRINE / AM_SANCTUM when the
    square is inside a TEMPLE room (``in_rooms(x, y, TEMPLE)``) --
    orcus has none, so the mask stays ``sp_amask_to_amask(AM_NONE)``
    = 0 (the port's altar's named shrine skip is a no-op here).
  - ``hell_tweaks(protected)`` is ``core.nhlib.hell_tweaks``;
    ``protected = bounds2:negate() | orcus1`` (``orcus1`` is
    ``des.map``'s return value).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .. import des as D
from .. import nhlib
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/orcus.lua's map fragment -- 45 wide, 17 tall (the table form,
# halign="right", valign="center").  NO leading newline (the Wave-156
# rule).
_MAP = (
    ".|....|....|....|..............|....|........\n"
    ".|....|....|....|..............|....|........\n"
    ".|....|....|....|--...-+-------|.............\n"
    ".|....|....|....|..............+.............\n"
    ".|.........|....|..............|....|........\n"
    ".--+-...-+----+--....-------...--------.-+---\n"
    ".....................|.....|.................\n"
    ".....................|.....|.................\n"
    ".--+----....-+---....|.....|...----------+---\n"
    ".|....|....|....|....---+---...|......|......\n"
    ".|.........|....|..............|......|......\n"
    ".----...---------.....-----....+......|......\n"
    ".|........................|....|......|......\n"
    ".----------+-...--+--|....|....----------+---\n"
    ".|....|..............|....+....|.............\n"
    ".|....+.......|......|....|....|.............\n"
    ".|....|.......|......|....|....|.............\n"
)

# C: the wall "ruins" -- 24 boulders, in the Lua's order.
_BOULDERS = (
    (19, 2),
    (20, 2),
    (21, 2),
    (36, 2),
    (36, 3),
    (6, 4),
    (5, 5),
    (6, 5),
    (7, 5),
    (39, 5),
    (8, 8),
    (9, 8),
    (10, 8),
    (11, 8),
    (6, 10),
    (5, 11),
    (6, 11),
    (7, 11),
    (21, 11),
    (21, 12),
    (13, 13),
    (14, 13),
    (15, 13),
    (14, 14),
)

# C: the 16 door rows (state, x, y), in the Lua's order.
_DOORS = (
    ("closed", 23, 2),
    ("open", 31, 3),
    ("nodoor", 3, 5),
    ("closed", 9, 5),
    ("closed", 14, 5),
    ("closed", 41, 5),
    ("open", 3, 8),
    ("nodoor", 13, 8),
    ("open", 41, 8),
    ("closed", 24, 9),
    ("closed", 31, 11),
    ("open", 11, 13),
    ("closed", 18, 13),
    ("closed", 41, 13),
    ("open", 26, 14),
    ("closed", 6, 15),
)

# C: the eight random traps, in the Lua's order.
_TRAPS = (
    "spiked pit",
    "sleep gas",
    "anti magic",
    "fire",
    "fire",
    "fire",
    "magic",
    "magic",
)

# C: Orcus' preferred companions (name, x, y), in the Lua's order.
_COMPANIONS = (
    ("human zombie", 32, 15),
    ("shade", 32, 14),
    ("shade", 32, 16),
    ("vampire", 35, 16),
    ("vampire", 35, 14),
    ("vampire lord", 36, 14),
    ("vampire lord", 36, 15),
)

# C: the randomly placed companions, in the Lua's order (23 rows).
_RANDOM_MONS = (
    "skeleton",
    "skeleton",
    "skeleton",
    "skeleton",
    "skeleton",
    "shade",
    "shade",
    "shade",
    "shade",
    "giant zombie",
    "giant zombie",
    "giant zombie",
    "ettin zombie",
    "ettin zombie",
    "ettin zombie",
    "human zombie",
    "human zombie",
    "human zombie",
    "vampire",
    "vampire",
    "vampire",
    "vampire lord",
    "vampire lord",
)


@register("orcus")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/orcus.lua."""
    D.level_init(des, style="mazegrid", bg="-")
    D.level_flags(des, "mazelevel", "shortsighted")

    w, h = des.map.width, des.map.height
    tmpbounds = Selection(w, h).match(des.map, "-")
    bnds = tmpbounds.getbounds()
    ax1, ay1 = cvt_to_abscoord(des.frame, bnds.lx, bnds.ly + 1)
    ax2, ay2 = cvt_to_abscoord(des.frame, bnds.hx - 2, bnds.hy - 1)
    bounds2 = Selection(w, h).area(ax1, ay1, ax2, ay2)

    def _contents(_cw: Any, _ch: Any) -> None:
        D.mazewalk(des, 0, 6, "west")
        # Entire main area
        D.region(des, _area(des, 1, 0, 44, 16), "unlit")
        D.stair(des, dir="down", x=33, y=15)
        # Wall "ruins"
        for bx, by in _BOULDERS:
            D.object_(des, id="boulder", x=bx, y=by)
        # Doors
        for state, dx, dy in _DOORS:
            D.door(des, state=state, x=dx, y=dy)
        # Special rooms
        D.altar(des, x=24, y=7, align="noalign", type="sanctum")
        D.region(des, region=(22, 12, 25, 16), lit=0, type="morgue", filled=1)
        D.region(des, region=(32, 9, 37, 12), lit=1, type="shop", filled=1)
        D.region(des, region=(12, 0, 15, 4), lit=1, type="shop", filled=1)
        # Some traps.
        for ttype in _TRAPS:
            D.trap(des, type=ttype)
        # Some random objects
        for _ in range(10):
            D.object_(des)
        # An object that's worth most of a wish
        if des.rng.randint(0, 1) == 1:
            D.object_(des, id="magic marker")
        else:
            D.object_(des, id="magic lamp")
        # The resident nasty
        D.monster(des, id="Orcus", x=33, y=15)
        # And its preferred companions
        for name, mx, my in _COMPANIONS:
            D.monster(des, id=name, x=mx, y=my)
        # Randomly placed companions
        for name in _RANDOM_MONS:
            D.monster(des, id=name)
        # A few more for the party
        for _ in range(5):
            D.monster(des)

    map_sel = D.map_(des, map=_MAP, halign="right", valign="center", contents=_contents)

    D.levregion(
        des,
        region=(1, 0, 12, 20),
        region_islev=True,
        exclude=(20, 1, 70, 20),
        exclude_islev=True,
        type="stair-up",
    )
    D.levregion(
        des,
        region=(1, 0, 12, 20),
        region_islev=True,
        exclude=(20, 1, 70, 20),
        exclude_islev=True,
        type="branch",
    )
    D.teleport_region(
        des,
        region=(1, 0, 12, 20),
        region_islev=True,
        exclude=(20, 1, 70, 20),
        exclude_islev=True,
    )

    protected = bounds2.negate() | map_sel
    nhlib.hell_tweaks(des, protected)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
