"""``dat/Tou-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Tourist's quest GOAL level: the SINGLE solidfill init (fg=" " --
the per-FILE rule), the 76x20 fragment (the town of Bums Bhelyk with
its inn and police station), the lit region rows (the Inn / the
barracks / the police station / the town / the two shops), the
whole-fragment non_diggable wall, the up stair, the twenty-nine door
rows (the Wave-176 lesson: MEASURE), the Platinum Yendorian Express
Card (the ``name=`` is C's oname -- the standing skip) + the fourteen
random objects, the six trap-loop picks (the ``filter_mapchar('.')``
selection minus ONE shop rectangle -- the Lua's single-operand minus,
``:rndcoord(1)`` REMOVES each pick), the Master of Thieves + the
sixteen giant spiders + the two ``{class="s"}`` rows, the six
ladies-of-the-evening, the nine police-station rows (the explicit
``peaceful=0``) + the three prisoners and the closing watchman row,
and the closing ``des.wallify()``.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second mines init (the per-FILE rule).

  - The fragment is 76 wide, 20 tall (MEASURED; every dat row padded
    to 76 -- the source keeps RSTRIPPED rows + ``ljust(76)``; the
    interior column-34 SPACE pair is NOT padding -- it is the fragment
    content, kept verbatim).  The string form CENTRES it (the hand
    derivation (3,1); the MEASURED origin is pinned by the test).

  - The credit card row's ``spe=0`` / ``buc="blessed"`` /
    ``name=``: the name is C's oname (the standing skip); the
    observable is the type + the BUC + the spe + the square.

  - The police rows' explicit ``peaceful=0``: the prisoner / Kop
    species are peace-capable, so the field IS observable (the
    Wave-169 lesson -- pin mpeaceful).

  - The ``{class="s"}`` rows are the class-glyph form (the SPIDER
    class; the seeded draw is seed-dependent -- pin the SEEDED names).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from ..types import TerrainType
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Tou-goal.lua's map fragment -- 76 wide, 20 tall, every row
# SPACE-PADDED to 76 in the dat.  RSTRIPPED rows + ljust(76).
_MAP_ROWS = (
    "----------------------------------------------------------------------------",
    "|.........|.........|..........|..| |.................|........|........|..|",
    "|.........|.........|..........|..| |....--------.....|........|........|..|",
    "|------S--|--+-----------+------..| |....|......|.....|........|........|..|",
    "|.........|.......................| |....|......+.....--+-------------+--..|",
    "|.........|.......................| |....|......|..........................|",
    "|-S-----S-|......----------.......| |....|......|..........................|",
    "|..|..|...|......|........|.......| |....-----------.........----..........|",
    "|..+..+...|......|........|.......| |....|.........|.........|}}|..........|",
    "|..|..|...|......+........|.......| |....|.........+.........|}}|..........|",
    "|..|..|...|......|........|.......S.S....|.........|.........----..........|",
    "|---..----|......|........|.......| |....|.........|.......................|",
    "|.........+......|+F-+F-+F|.......| |....-----------.......................|",
    "|---..----|......|..|..|..|.......| |......................--------------..|",
    "|..|..|...|......--F-F--F--.......| |......................+............|..|",
    "|..+..+...|.......................| |--.---...-----+-----..|............|..|",
    "|--|..----|--+-----------+------..| |.....|...|.........|..|------------|..|",
    "|..+..+...|.........|..........|..| |.....|...|.........|..+............|..|",
    "|..|..|...|.........|..........|..| |.....|...|.........|..|............|..|",
    "----------------------------------------------------------------------------",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the twenty-nine door rows, in the Lua's order (the four "random"
# rows are C's rnddoor draw).
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 7, 3),
    ("locked", 2, 6),
    ("locked", 8, 6),
    ("closed", 3, 8),
    ("closed", 6, 8),
    ("open", 10, 12),
    ("closed", 3, 15),
    ("closed", 6, 15),
    ("closed", 3, 17),
    ("closed", 6, 17),
    ("closed", 13, 3),
    ("random", 25, 3),
    ("closed", 13, 16),
    ("random", 25, 16),
    ("locked", 17, 9),
    ("locked", 18, 12),
    ("locked", 21, 12),
    ("locked", 24, 12),
    ("locked", 34, 10),
    ("locked", 36, 10),
    ("random", 48, 4),
    ("random", 56, 4),
    ("random", 70, 4),
    ("random", 51, 9),
    ("random", 51, 15),
    ("open", 59, 14),
    ("open", 59, 17),
)

# C: the six ladies-of-the-evening rows, in the Lua's order.
_LOVES: Tuple[Tuple[str, int, int], ...] = (
    ("succubus", 2, 8),
    ("succubus", 8, 8),
    ("incubus", 2, 14),
    ("incubus", 8, 14),
    ("incubus", 2, 17),
    ("incubus", 8, 17),
)

# C: the nine police-station rows, in the Lua's order.
_KOPS: Tuple[Tuple[str, int, int], ...] = (
    ("Kop Kaptain", 24, 9),
    ("Kop Lieutenant", 20, 9),
    ("Kop Lieutenant", 22, 11),
    ("Kop Lieutenant", 22, 7),
    ("Keystone Kop", 19, 7),
    ("Keystone Kop", 19, 8),
    ("Keystone Kop", 22, 9),
    ("Keystone Kop", 24, 11),
    ("Keystone Kop", 19, 11),
)

# C: the three drunken prisoners, in the Lua's order.
_PRISONERS: Tuple[Tuple[int, int], ...] = (
    (19, 13),
    (21, 13),
    (24, 13),
)

_RANDOM_OBJECTS = 14
_TRAP_LOOP = 6
_TRAP_SHOP = (60, 14, 71, 18)
_GIANT_SPIDERS = 16
_S_CLASS_ROWS = 2


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Tou-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Tou-goal.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # file's ONLY level_init (the per-FILE rule).
    _shape(des)

    D.level_flags(des, "mazelevel")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    # The Inn
    D.region(des, _area(des, 1, 1, 9, 2), "lit")
    D.region(des, region=(1, 4, 9, 5), lit=1, type="barracks", filled=1)
    D.region(des, _area(des, 1, 7, 2, 10), "unlit")
    D.region(des, _area(des, 7, 7, 9, 10), "unlit")
    D.region(des, _area(des, 1, 14, 2, 15), "unlit")
    D.region(des, _area(des, 7, 14, 9, 15), "unlit")
    D.region(des, _area(des, 1, 17, 2, 18), "unlit")
    D.region(des, _area(des, 7, 17, 9, 18), "unlit")
    #
    D.region(des, region=(11, 1, 19, 2), lit=0, type="barracks", filled=1)
    D.region(des, _area(des, 21, 1, 30, 2), "unlit")
    D.region(des, region=(11, 17, 19, 18), lit=0, type="barracks", filled=1)
    D.region(des, _area(des, 21, 17, 30, 18), "unlit")
    # Police Station
    D.region(des, _area(des, 18, 7, 25, 11), "lit")
    D.region(des, _area(des, 18, 13, 19, 13), "unlit")
    D.region(des, _area(des, 21, 13, 22, 13), "unlit")
    D.region(des, _area(des, 24, 13, 25, 13), "unlit")
    # The town itself
    D.region(des, _area(des, 42, 3, 47, 6), "unlit")
    D.region(des, _area(des, 42, 8, 50, 11), "unlit")
    D.region(des, region=(37, 16, 41, 18), lit=0, type="morgue", filled=1)
    D.region(des, _area(des, 47, 16, 55, 18), "unlit")
    D.region(des, _area(des, 55, 1, 62, 3), "unlit")
    D.region(des, _area(des, 64, 1, 71, 3), "unlit")
    D.region(des, region=(60, 14, 71, 15), lit=1, type="shop", filled=1)
    D.region(des, region=(60, 17, 71, 18), lit=1, type="shop", filled=1)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Stairs
    D.stair(des, dir="up", x=70, y=8)
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Objects
    # C's oname ("The Platinum Yendorian Express Card") is the
    # standing named skip -- the type / spe / BUC are the observable.
    D.object_(
        des,
        id="credit card",
        x=4,
        y=1,
        buc="blessed",
        spe=0,
        name="The Platinum Yendorian Express Card",
    )
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Random traps - must avoid the 2 shops
    validtraps = _area(des, 0, 0, 75, 19).filter_mapchar(des.map, TerrainType.ROOM)
    validtraps = validtraps - _area(des, *_TRAP_SHOP)
    for _ in range(_TRAP_LOOP):
        pick = validtraps.rndcoord(des.rng, removeit=True)
        rel = cvt_to_relcoord(des.frame, pick[0], pick[1]) if pick else (-1, -1)
        D.trap(des, coord=rel)
    # Random monsters.
    D.monster(des, id="Master of Thieves", x=4, y=1, peaceful=0)
    for _ in range(_GIANT_SPIDERS):
        D.monster(des, id="giant spider")
    for _ in range(_S_CLASS_ROWS):
        D.monster(des, class_="s")
    # ladies of the evening
    for ident, x, y in _LOVES:
        D.monster(des, id=ident, x=x, y=y)
    # Police station (with drunken prisoners)
    for ident, x, y in _KOPS:
        D.monster(des, id=ident, x=x, y=y, peaceful=0)
    for x, y in _PRISONERS:
        D.monster(des, id="prisoner", x=x, y=y)
    #
    D.monster(des, id="watchman", x=33, y=10, peaceful=0)

    D.wallify(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
