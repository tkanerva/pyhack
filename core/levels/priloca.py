"""``dat/Pri-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Priest's quest LOCATE level: the double-``level_init`` mines shell
(``fg="."`` / ``bg="."`` / ``lit=1`` -- the upstream "kludge to init
the level as a lit field"), the 40x14 fragment, the FOUR ``morgue``
table rows (``filled=1``) + the ``temple`` row (``filled=1,
irregular=1`` -- the irregular flood arm), the noalign shrine altar +
the mk_roamer-shaped aligned cleric, the six locked doors, the
intentionally OFF-fragment up stair (43,05), the down stair (20,06),
the whole-temple-area non_diggable wall, the fifteen coordinate-pinned
antechamber objects, the four pinned traps + two random traps.  There
are NO monsters of the program's own -- the morgue generation puts
them in (a named skip, phase 8).

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init -- the upstream "lit field" pattern; the Wave-172
    double-init lesson).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2)
    (lspo_level_init 3870 defaults a missing lit to BOOL_RANDOM).  The
    port runs the call too (the Wave-185 fix); the SECOND (mines) is
    the observable shape and overwrites the first fill.

  - The fragment is 40 wide, 14 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  The string form CENTRES it: xstart = 2 +
    ((78 - 2 - 40) // 2) = 2 + 18 = 20 -> EVEN -> the Wave-158
    odd-bump -> 21; ystart = 2 + ((20 - 2 - 14) // 2) = 2 + 2 = 4 ->
    EVEN -> bump -> 5.  The hand derivation says (21, 5); the MEASURED
    origin comes from the probe.  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Pri-loca``); the
    module name drops the hyphen (the soko rule): priloca.

  - The ``{id="aligned cleric", align="noalign", peaceful=0}`` row
    hits C's mk_roamer arm (create_monster 1983-1984 -- priest.c
    723-752); the port's ``_create_monster`` RAISES on a non-random
    sp_amask (the standing named skip), so the program calls the
    sanctum.py ``_roamer_cleric`` stand-in directly (the mk_roamer
    shape: makemon with C's roamer flags, mpeaceful 0, the trap
    learning, set_malign; the min_align / renegade / isminion fields
    stay unported -- named at the site).

  - The up stair at (43,05) is INTENTIONALLY off the 40-wide fragment
    (the dat's own comment) -- it lands on the absolute (64, 10) with
    the port's frame-add.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des
    from ..types import Monster

# C: dat/Pri-loca.lua's map fragment -- 40 wide, 14 tall, no padding.
_MAP_ROWS = (
    "........................................",
    "........................................",
    "..........----------+----------.........",
    "..........|........|.|........|.........",
    "..........|........|.|........|.........",
    "..........|----.----.----.----|.........",
    "..........+...................+.........",
    "..........+...................+.........",
    "..........|----.----.----.----|.........",
    "..........|........|.|........|.........",
    "..........|........|.|........|.........",
    "..........----------+----------.........",
    "........................................",
    "........................................",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the fifteen antechamber objects, in the Lua's order (all
# coordinate-pinned through the coord= table form).
_OBJECTS: Tuple[Tuple[int, int], ...] = (
    (14, 3),
    (15, 3),
    (16, 3),
    (14, 10),
    (15, 10),
    (16, 10),
    (17, 10),
    (24, 3),
    (25, 3),
    (26, 3),
    (27, 3),
    (24, 10),
    (25, 10),
    (26, 10),
    (27, 10),
)

# C: the six locked doors, in the Lua's order.
_DOORS: Tuple[Tuple[int, int], ...] = (
    (10, 6),
    (10, 7),
    (20, 2),
    (20, 11),
    (30, 6),
    (30, 7),
)

# C: the four coordinate-pinned traps, in the Lua's order.
_PINNED_TRAPS: Tuple[Tuple[int, int], ...] = (
    (15, 4),
    (25, 4),
    (15, 9),
    (25, 9),
)

_RANDOM_TRAPS = 2


@register("Pri-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Pri-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls.  C's fill is
    # overwritten by the mines init, but the call is NOT free:
    # splev_initlev 2992-2993 resolves the omitted ``lit`` with
    # rn2(2), so C's stream has one draw here.  The port runs
    # the call (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "hardfloor", "noflip")
    # This is a kludge to init the level as a lit field.
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=".",
        smoothed=False,
        joined=False,
        lit=1,
        walled=False,
    )

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, region=(0, 0, 9, 13), lit=0, type="morgue", filled=1)
    D.region(des, region=(9, 0, 30, 1), lit=0, type="morgue", filled=1)
    D.region(des, region=(9, 12, 30, 13), lit=0, type="morgue", filled=1)
    D.region(des, region=(31, 0, 39, 13), lit=0, type="morgue", filled=1)
    D.region(
        des, region=(11, 3, 29, 10), lit=1, type="temple", filled=1, irregular=True
    )
    # The altar inside the temple
    D.altar(des, x=20, y=7, align="noalign", type="shrine")
    _roamer_cleric(des, 20, 7)
    # Doors
    for x, y in _DOORS:
        D.door(des, state="locked", x=x, y=y)
    # Stairs
    # Note:  The up stairs are *intentionally* off of the map.
    D.stair(des, dir="up", x=43, y=5)
    D.stair(des, dir="down", x=20, y=6)
    # Non diggable walls
    D.non_diggable(des, _area(des, 10, 2, 30, 13))
    # Objects (inside the antechambers).
    for x, y in _OBJECTS:
        D.object_(des, coord=(x, y))
    # Random traps
    for x, y in _PINNED_TRAPS:
        D.trap(des, coord=(x, y))
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # No random monsters - the morgue generation will put them in.


def _roamer_cleric(des: "Des", x: int, y: int) -> "Monster | None":
    """C: create_monster's mk_roamer arm for the aligned cleric
    (``align="noalign"`` -- sp_lev.c 1983-1984, priest.c 723-752).
    The port's ``_create_monster`` raises on a non-random sp_amask
    (the standing named skip, des.py 2609-2612), so the cleric is
    created here through ``core.makemon.makemon`` with C's roamer
    flags; the min_align / renegade / isminion fields are unported
    (named at the site).  The Lua's x= / y= are FRAME-RELATIVE (C's
    get_location adds the frame).  (The sanctum.py shape.)"""
    from .. import makemon as MK
    from ..mondata import mon_learns_traps
    from ..mondata import name_to_monplus
    from ..monst import MONS
    from ..types import MmFlags

    pm_id, _mgend = name_to_monplus("aligned cleric")
    ax, ay = cvt_to_abscoord(des.frame, x, y)
    mon = MK.makemon(
        des.world,
        des.rng,
        MONS[pm_id],
        (ax, ay),
        MmFlags.ADJACENTOK | MmFlags.EMIN | MmFlags.NOMSG,
        map_=des.map,
        lev=des.world.lev,
        in_mklev=True,
    )
    if mon is not None:
        mon.mpeaceful = False  # C: peaceful = 0
        mon_learns_traps(mon, -1)  # C: mon_learns_traps(roamer, ALL_TRAPS)
        mon.sleeping = 0  # C: roamer->msleeping = 0
        MK.set_malign(des.world, mon)
    return mon


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
