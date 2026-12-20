"""``dat/Wiz-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Wizard's quest START level: the SINGLE solidfill init (fg=" " --
the file carries NO second mines init; the per-FILE rule), the 76x20
fragment (Neferet's tower + the pond + the siege ground), the TWO
``replace_terrain`` cloud gates (the whole-fragment '.' -> 'C' at
``chance=10``, then the tower interior 'C' -> '.' at ``chance=100``),
the lit whole-fragment area + the three unlit area rows + the ordinary
tower region, the down stair, the branch levregion (the portal arrival
point -- the corners go through get_location like C's levregion_add,
NO ``region_islev``), the whole-fragment non_diggable wall, the eight
door rows, Neferet the Green (elven cloak + quarterstaff, both spe 5,
through the inventory callback) with her treasure CHEST on the same
square, the eight positional apprentice guards, the three pond eels
and the fifteen ``peaceful=0`` siege rows (the 'B' / 'W' / 'i' class
glyphs) + the six random traps.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second mines init, so the solidfill IS the observable shape (the
    single-init lesson is per-FILE; the Wave-176 / 179 rule).  The
    lit BOOL_RANDOM draw (rn2(2)) runs before the fill (C's
    lspo_level_init).

  - The fragment is 76 wide, 20 tall (MEASURED; every dat row padded
    to 76 -- the source keeps RSTRIPPED rows + ``ljust(76)``; the
    tower's '\\' row keeps its backslash through the r-string form).
    The string form CENTRES it: xstart = 2 + ((78 - 2 - 76) // 2) = 2
    -> EVEN -> the odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) =
    2 + (-1) = 1 (PYTHON FLOOR DIVISION of a negative -- the
    Wave-167 lesson) -> ODD -> no bump.  The hand derivation says
    (3,1); the MEASURED origin is pinned by the test.  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The TWO ``replace_terrain`` rows are the file's cloud gates: C's
    lspo_replace_terrain (5060-5153) runs the region corners through
    get_location(ANY_LOC) (the port's arm) and rolls ``rn2(100) <
    chance`` per MATCHING square (the fromterrain match; '.' is ROOM,
    'C' is CLOUD).  The first gate's region covers the WHOLE fragment
    (the clouds scatter over every '.' square); the second gate's
    region (13,5)-(33,15) covers the tower interior, so the seeded
    100% gate clears EVERY 'C' square inside it.  C's own order
    (clouds first, then the clearing) is kept.

  - ``des.region(selection.area(00,00,75,19), "lit")`` is C's argc-2
    arm (grow by one square when lit); the ``{region=..., lit=0,
    type="ordinary", irregular=1}`` row is C's flood_fill_rm arm (a
    room record IS created -- unlike the room_not_needed ordinary
    rows, the Wave-180 lesson: ``irregular=1`` keeps it).

  - Neferet the Green is OUTSIDE the port's player-type range
    (archeologist..wizard -- des.py 2613), so she goes through plain
    ``des.monster`` with the ``inventory=`` callback (the Wave-168
    lesson).  The "apprentice" species is a plain makemon row (the
    human wizard class species -- NOT the mk_mplayer player type).

  - The ``{class="B"}`` / ``{class="W"}`` / ``{class="i"}`` rows are
    the class-glyph form ('B' the BARFIGHTER class, 'W' the ORC class,
    'i' the IMAGINARY class -- C's def_monsyms); the class draw is
    seed-dependent -- pin through the SEEDED name lists (the
    Wave-168 / 172 class-glyph lesson).  The explicit ``peaceful=0``
    keeps the dat's field (the Wave-169 lesson; the orc rows'
    mutation is expected to be masked -- peace-incapable species).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Wiz-strt.lua's map fragment -- 76 wide, 20 tall, every row
# SPACE-PADDED to 76 in the dat.  RSTRIPPED rows + ljust(76).
_MAP_ROWS = (
    "............................................................................",
    ".....................C....CC.C........................C.....................",
    "..........CCC.....................CCC.......................................",
    "........CC........-----------.......C.C...C...C....C........................",
    ".......C.....---------------------...C..C..C..C.............................",
    r"......C..C...------....\....------....C.....C...............................",
    "........C...||....|.........|....||.........................................",
    ".......C....||....|.........+....||.........................................",
    ".......C...||---+--.........|....|||........................................",
    "......C....||...............|--S--||........................................",
    "...........||--+--|++----|---|..|.SS..........C......C......................",
    "........C..||.....|..|...|...|--|.||..CC..C.....C..........C................",
    ".......C...||.....|..|.--|.|.|....||.................C..C...................",
    ".....C......||....|..|.....|.|.--||..C..C..........C...........}}}..........",
    "......C.C...||....|..-----.|.....||...C.C.C..............C....}}}}}}........",
    ".........C...------........|------....C..C.....C..CC.C......}}}}}}}}}}}.....",
    ".........CC..---------------------...C.C..C.....CCCCC.C.......}}}}}}}}......",
    ".........C........-----------..........C.C.......CCC.........}}}}}}}}}......",
    "..........C.C.........................C............C...........}}}}}........",
    "......................CCC.C" + "." * 49,
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the eight door rows, in the Lua's order.
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("closed", 31, 9),
    ("closed", 16, 8),
    ("closed", 28, 7),
    ("locked", 34, 10),
    ("locked", 35, 10),
    ("closed", 15, 10),
    ("locked", 19, 10),
    ("locked", 20, 10),
)

# C: the eight positional apprentice guards, in the Lua's order.
_APPRENTICES: Tuple[Tuple[int, int], ...] = (
    (30, 7),
    (24, 6),
    (15, 6),
    (15, 12),
    (26, 11),
    (27, 11),
    (19, 9),
    (20, 9),
)

# C: the three pond eels, in the Lua's order.
_EELS: Tuple[Tuple[int, int], ...] = (
    (62, 14),
    (69, 15),
    (67, 17),
)

# C: the fifteen siege rows -- (class glyph, x, y), in the Lua's order.
_SIEGE: Tuple[Tuple[str, int, int], ...] = (
    ("B", 60, 9),
    ("W", 60, 10),
    ("B", 60, 11),
    ("B", 60, 12),
    ("i", 60, 13),
    ("B", 61, 10),
    ("B", 61, 11),
    ("B", 61, 12),
    ("B", 35, 3),
    ("i", 35, 17),
    ("B", 36, 17),
    ("B", 34, 16),
    ("i", 34, 17),
    ("W", 67, 2),
    ("B", 10, 19),
)

_RANDOM_TRAPS = 6


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Wiz-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Wiz-strt.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # file's ONLY level_init (no second mines init -- the solidfill IS
    # the observable shape, the per-FILE rule).
    _shape(des)

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    # first do cloud everywhere
    D.replace_terrain(
        des, region=(0, 0, 75, 19), fromterrain=".", toterrain="C", chance=10
    )
    # then replace clouds inside the tower back to floor
    D.replace_terrain(
        des, region=(13, 5, 33, 15), fromterrain="C", toterrain=".", chance=100
    )

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    D.region(des, _area(des, 35, 0, 49, 3), "unlit")
    D.region(des, _area(des, 43, 12, 49, 16), "unlit")
    D.region(des, region=(19, 11, 33, 15), lit=0, type="ordinary", irregular=1)
    D.region(des, _area(des, 30, 10, 31, 10), "unlit")
    # Stairs
    D.stair(des, dir="down", x=30, y=10)
    # Portal arrival point
    D.terrain(des, 63, 6, ".")
    D.levregion(des, region=(63, 6, 63, 6), type="branch")
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)

    # Neferet the Green, the quest leader
    def _neferet_inventory(_mon):
        D.object_(des, id="elven cloak", spe=5)
        D.object_(des, id="quarterstaff", spe=5)

    D.monster(des, id="Neferet the Green", coord=(23, 5), inventory=_neferet_inventory)
    # The treasure of the quest leader
    D.object_(des, id="chest", x=24, y=5)
    # apprentice guards for the audience chamber
    for x, y in _APPRENTICES:
        D.monster(des, id="apprentice", x=x, y=y)
    # Eels in the pond
    for x, y in _EELS:
        D.monster(des, id="giant eel", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Monsters on siege duty.
    for cls, x, y in _SIEGE:
        D.monster(des, class_=cls, x=x, y=y, peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
