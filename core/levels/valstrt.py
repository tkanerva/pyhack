"""``dat/Val-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Valkyrie's quest START level: the single solidfill init, the ICE-POL
``selection.grow`` machinery (the thirteen random pool seeds + the three
``selection.grow`` picks -- the ``icedpools`` level flag), the lava ring
(``grow("all")`` -> POOL) + the pools (-> LAVAPOOL), the 76x20 fragment
(the besieged keep), the lit whole-fragment area, the portal ``branch``
levregion, the down stair, the FOUNTAIN feature, the two locked doors,
the Norn (banded mail spe 5 + long sword spe 4) with her treasure CHEST,
the eight warrior guards, the whole-fragment non_diggable wall, the six
random fire traps and the twelve-row siege (ten fire ants + two
positional ``peaceful=0`` fire giants).

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg="I") -- no
    second (mines) init, so the solidfill IS the observable shape.

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    every row exactly 76, no padding; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1
    (PYTHON FLOOR DIVISION of a negative -- the Wave-167 lesson) ->
    ODD -> no bump: the MEASURED origin is (3, 1).  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The ice-pool machinery (the file's NEW shape): C's ``pools:set()``
    (the method form -> l_selection_setpoint's argc==1 arm, nhlsel.c
    167-196) packs the (-1,-1) RANDOM coordinate (SP_COORD_PACK_RANDOM)
    and get_location_coord draws a random ANY_LOC square (two rn2
    draws over the whole-level frame: x = 1 + rn2(79), y = rn2(21)).
    ``selection.grow(selection.set(selection.new()), dir)`` makes a NEW
    selection holding ONE RANDOM point (the same draw) and grows it one
    square -- the FUNCTION form (l_selection_grow clones arg 1).  The
    three grows are the core.nhlib.set_new_grow helper; the thirteen
    seeds are core.nhlib.random_square.  ``pools | ...`` is the __bor
    operator; ``pools:clone():grow("all")`` the method form (the port's
    grow returns a clone, C's mutates its clone).  The fragment then
    OVERWRITES whatever falls inside its 76x20 box: the MEASURED probe
    seed leaves 15 LAVAPOOL + 103 POOL + 1232 ICE squares.

  - The ``"P"`` ring is written with ``des.terrain(sel, "P")`` BEFORE
    the pools' own "L" write (C's order): the pool squares end as
    LAVAPOOL, the ring stays POOL.  The ``icedpools`` level flag is
    carried on the Des (mkmap never generates ice yet -- the standing
    note, core/mkmap.py).

  - The Norn (PM_NORN) is OUTSIDE the port's player-type range, so the
    quest leader goes through plain ``des.monster`` with the
    ``inventory=`` callback (the Wave-168 lesson).  The ``"warrior"``
    guards are C's mons[] row 381 (monsters.h 3897 -- a S_HUMAN
    species whose name IS "warrior"; the Wave-178 measurement: the
    pmnames[] arm of name_to_monplus answers it, the rank-title
    fallback never runs).  PM_WARRIOR is outside the port's
    archeologist..wizard range, so C's create_monster takes the plain
    makemon arm (no mk_mplayer).

  - The ``{id = "fire giant", peaceful=0}`` rows keep the dat's
    explicit peaceful=0 (C's table form: an explicit peaceful
    overrides makemon's default and re-runs set_malign -- sp_lev.c
    2127-2131, the Wave-169 lesson; the fire-giant species is
    peace-incapable, so the mutation is expected to be masked -- the
    Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from .. import nhlib
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection, W_ANY, W_NORTH, W_RANDOM, W_WEST
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Val-strt.lua's map fragment -- 76 wide, 20 tall, no padding.
_MAP_ROWS = (
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "xxxxxxxxxxxxxxxxx..xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxxxxxx",
    "xxxxxxxxxxxxxxxx..xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx..{..xxxxxxxxxxxxxxxxxxxx",
    "xxxxxxxxxxxxxxx..xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.....xxxxxxxxxxxxxxxxxxx",
    "xxxxxxxxxxxxxx..xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxxxxx",
    "xxxxxxxxxxxxx..xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxxxxx",
    "xxxxxxxxxxxx..xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx..xxxxxxxxxxxxxxxxxxx",
    "xxxxxxxx.....xxxxxxxxxxxxx|----------------|xxxxxxxxxxx.xxxxxxxxxxxxxxxxxxxx",
    "xxxxxxx..xxx...xxxxxxxxxxx|................|xxxxxxxxxx..xxxxxxxxxxxxxxxxxxxx",
    "xxxxxx..xxxxxx......xxxxx.|................|.xxxxxxxxx.xxxxxxxxxxxxxxxxxxxxx",
    "xxxxx..xxxxxxxxxxxx.......+................+...xxxxxxx.xxxxxxxxxxxxxxxxxxxxx",
    "xxxx..xxxxxxxxx.....xxxxx.|................|.x...xxxxx.xxxxxxxxxxxxxxxxxxxxx",
    "xxx..xxxxxxxxx..xxxxxxxxxx|................|xxxx.......xxxxxxxxxxxxxxxxxxxxx",
    "xxxx..xxxxxxx..xxxxxxxxxxx|----------------|xxxxxxxxxx...xxxxxxxxxxxxxxxxxxx",
    "xxxxxx..xxxx..xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxx",
    "xxxxxxx......xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxx",
    "xxxxxxxxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...x......xxxxxx",
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.........xxxxx",
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.......xxxxxx",
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the two locked doors, in the Lua's order.
_DOORS: Tuple[Tuple[int, int], ...] = (
    (26, 10),
    (43, 10),
)

# C: the eight warrior guards, in the Lua's order (the audience
# chamber; PM_HUMAN rows -- the audience guards of the Norn).
_WARRIORS: Tuple[Tuple[int, int], ...] = (
    (27, 8),
    (27, 9),
    (27, 11),
    (27, 12),
    (42, 8),
    (42, 9),
    (42, 11),
    (42, 12),
)

# C: the siege rows, in the Lua's order (the two fire-giant rows carry
# the dat's explicit peaceful=0; the fire-ant rows do not).
_SIEGE: Tuple[Tuple[str, int, int, bool], ...] = (
    ("fire ant", 4, 12, False),
    ("fire ant", 8, 8, False),
    ("fire ant", 14, 4, False),
    ("fire ant", 17, 11, False),
    ("fire ant", 24, 10, False),
    ("fire ant", 45, 10, False),
    ("fire ant", 54, 2, False),
    ("fire ant", 55, 7, False),
    ("fire ant", 58, 14, False),
    ("fire ant", 63, 17, False),
    ("fire giant", 18, 1, True),
    ("fire giant", 10, 16, True),
)

_RANDOM_TRAPS = 6
_POOL_SEEDS = 13


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg="I")
    D.map_(des, _MAP)


@register("Val-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Val-strt.lua."""
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "icedpools")
    D.level_init(des, style="solidfill", fg="I")

    # The ice pools (the file's new machinery -- see the module notes).
    # C: local pools = selection.new(); for i = 1,13: pools:set();
    pools = Selection(des.map.width, des.map.height)
    for _ in range(_POOL_SEEDS):
        # C: ``pools:set()`` -- the argc==1 arm of l_selection_setpoint
        # (nhlsel.c 167-196) packs the (-1,-1) RANDOM coordinate and
        # get_location_coord draws a random ANY_LOC square (two rn2
        # draws; ``des._pack(-1, -1)`` is the random sentinel -- a bare
        # ``des._loc(-1, -1, ANY_LOC)`` packs (255, 255) instead: the
        # Wave-187 bug).  core.nhlib.random_square is that one point.
        x, y = nhlib.random_square(des)
        pools.setpoint(x, y, 1)
    # C: pools = pools | selection.grow(selection.set(selection.new()),
    # "west") -- each call makes a NEW selection holding one RANDOM
    # point (nhlsel.c 167-196: selection.set(selection.new()) packs
    # SP_COORD_PACK_RANDOM and draws a square -- the Wave-187 lesson)
    # and grows it one square in that direction.  The helper is
    # core.nhlib.set_new_grow (the same shape hell_tweaks uses).
    pools = pools | nhlib.set_new_grow(des, W_WEST)
    pools = pools | nhlib.set_new_grow(des, W_NORTH)
    pools = pools | nhlib.set_new_grow(des, W_RANDOM)

    # Lava pools surrounded by water (C's comment; the chars are the
    # mapfrag legend: "P" the POOL ring, "L" the LAVAPOOL interior).
    # C's order: the solidfill ran BEFORE these writes, so the POOL /
    # LAVAPOOL squares SURVIVE everywhere the fragment does not cover
    # (the Wave-185 fix: the port used to re-run the solidfill here --
    # through ``_shape`` -- which wiped them).
    D.terrain(des, pools.clone().grow(des.rng, W_ANY), "P")
    D.terrain(des, pools, "L")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    # Portal arrival point
    D.levregion(des, region=(66, 17, 66, 17), type="branch")
    # Stairs
    D.stair(des, dir="down", x=18, y=1)
    D.feature(des, type="fountain", x=53, y=2)
    # Doors
    for x, y in _DOORS:
        D.door(des, state="locked", x=x, y=y)

    # Norn
    def _norn_inventory(_mon):
        D.object_(des, id="banded mail", spe=5)
        D.object_(des, id="long sword", spe=4)

    D.monster(des, id="Norn", coord=(35, 10), inventory=_norn_inventory)
    # The treasure of the Norn
    D.object_(des, id="chest", x=36, y=10)
    # valkyrie guards for the audience chamber
    for x, y in _WARRIORS:
        D.monster(des, id="warrior", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 26, 7, 43, 13))
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des, type="fire")
    # Monsters on siege duty.
    for ident, x, y, peaceful in _SIEGE:
        D.monster(des, id=ident, x=x, y=y, peaceful=0 if peaceful else None)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
