"""``dat/Ran-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Ranger's quest GOAL level: the single solidfill init (fg=" " -- NO
second mines init; the solidfill IS the observable shape), the 76x20
SPACE-PADDED fragment (the Ranger's hall), the lit whole-fragment area,
the up stair, the whole-fragment non_diggable wall, the bow
("The Longbow of Diana"; the ``name=`` is C's oname -- the standing
named skip) + the chest + the eight ``coord=`` random-object rows +
the five bare random objects, the six random traps, the fourteen door
rows (four locked + ten closed -- the Wave-176 door-row lesson), the
crowd: Scorpius on the bow's square, the nine positional ``peaceful=0``
centaurs, the four corner ``peaceful=0`` mountain centaurs, the two
random centaur rows, the two ``{class="C", peaceful=0}`` rows, the six
positional ``peaceful=0`` scorpions, the two random scorpion rows and
the closing ``{class="s", peaceful=0}`` row, and the closing
``des.wallify()``.

MEASURED (the Wave-179 probe): the door rows become FOURTEEN door
squares, all fourteen carry the mask, the four ``locked`` rows' four
squares carry LOCKED (the clean Wave-176 case -- every row lands on a
fragment door square).  The ``{class="C"}`` / ``{class="s"}`` rows'
SEEDED draws land on ONE cave spider + two PLAIN centaurs (the
plain-centaur draws are the ``"forest centaur"`` / ``"mountain
centaur"`` class draws landing on the plains species -- the Wave-175
"a random draw can land on any class member" lesson).

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second (mines) init, so the solidfill IS the observable shape (the
    single-init lesson is per-FILE; the Rogue-goal shape).

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    every row padded to 76 columns; the source keeps the rows
    RSTRIPPED and re-pads with ``ljust(76)``).  The string form
    CENTRES it: xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the
    Wave-158 odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 +
    (-1) = 1 (PYTHON FLOOR DIVISION of a negative -- the Wave-167
    lesson) -> ODD -> no bump: the MEASURED origin is (3, 1).  Every
    Lua coordinate is FRAGMENT-RELATIVE.

  - The ``coord = {36, 09}`` object rows are the coordinate form (the
    port's ``coord=`` kwarg; the random object id -- C's
    get_free_room_loc arm, the Wave-171 rndcoord note's sibling).

  - The ``{class="C", peaceful=0}`` rows are the class-glyph form: 'C'
    is the SPIDER class (19) in the port's DEFCHARS; the
    ``{class="s", peaceful=0}`` row is the same SPIDER class (C's
    def_monsyms maps 's' to the spider symbol, NOT the snake -- the
    Wave-168 class-glyph lesson; the Wave-179 MEASURED fact: the two
    'C' rows' seeded draws land on ONE cave spider and the 's' row's
    on a plain centaur -- the class draw is seed-dependent, pin the
    SEEDED name lists).  Scorpius (PM_SCORPIUS) is outside the
    player-type range -> plain makemon (no mk_mplayer).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Ran-goal.lua's map fragment -- 76 wide, 20 tall, every row
# SPACE-PADDED to 76 in the dat (rows 0 and 19 are all SPACE -- they
# ARE the fragment's height, the Wave-169 lesson).  RSTRIPPED rows +
# ljust(76).
_MAP_ROWS = (
    "",
    "  ...                                                                  ...  ",
    " .......................................................................... ",
    "  ...                                +                                 ...  ",
    "   .     ............     .......    .                   .......        .   ",
    "   .  .............................  .       ........   .........S..    .   ",
    "   .   ............    .  ......     .       .      .    .......   ..   .   ",
    "   .     .........     .   ....      +       . ...  .               ..  .   ",
    "   .        S          .         .........   .S.    .S...............   .   ",
    "   .  ...   .     ...  .         .........          .                   .   ",
    "   . ........    .....S.+.......+....\\....+........+.                   .",
    "   .  ...         ...    S       .........           ..      .....      .   ",
    "   .                    ..       .........            ..      ......    .   ",
    "   .      .......     ...            +       ....    ....    .......... .   ",
    "   . ..............  ..              .      ......  ..  .............   .   ",
    "   .     .............               .     ..........          ......   .   ",
    "  ...                                +                                 ...  ",
    " .......................................................................... ",
    "  ...                                                                  ...  ",
    "",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the fourteen door rows, in the Lua's order (the four locked rows
# carry state="locked", the ten closed rows state="closed").
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 12, 8),
    ("closed", 22, 10),
    ("locked", 24, 10),
    ("closed", 25, 11),
    ("closed", 32, 10),
    ("closed", 37, 3),
    ("closed", 37, 7),
    ("closed", 37, 13),
    ("closed", 37, 16),
    ("closed", 42, 10),
    ("locked", 46, 8),
    ("closed", 51, 10),
    ("locked", 53, 8),
    ("closed", 65, 5),
)

# C: the eight coord= random-object rows, in the Lua's order.
_COORD_OBJECTS: Tuple[Tuple[int, int], ...] = (
    (36, 9),
    (36, 10),
    (36, 11),
    (37, 9),
    (37, 11),
    (38, 9),
    (38, 10),
    (38, 11),
)

# C: the nine positional centaur rows (the bow's guard), in the Lua's
# order.
_CENTAURS: Tuple[Tuple[str, int, int], ...] = (
    ("forest centaur", 36, 9),
    ("forest centaur", 36, 10),
    ("forest centaur", 36, 11),
    ("forest centaur", 37, 9),
    ("forest centaur", 37, 11),
    ("forest centaur", 38, 9),
    ("mountain centaur", 38, 10),
    ("mountain centaur", 38, 11),
)

# C: the four corner mountain-centaur rows, in the Lua's order.
_CORNER_CENTAURS: Tuple[Tuple[int, int], ...] = (
    (2, 2),
    (71, 2),
    (2, 16),
    (71, 16),
)

# C: the six positional scorpion rows, in the Lua's order.
_SCORPIONS: Tuple[Tuple[int, int], ...] = (
    (3, 2),
    (72, 2),
    (3, 17),
    (72, 17),
    (41, 10),
    (33, 9),
)

_RANDOM_TRAPS = 6
_RANDOM_OBJECTS = 5
_RANDOM_FOREST_CENTAURS = 2
_RANDOM_MOUNTAIN_CENTAURS = 2
_COCKATRICE_ROWS = 2
_RANDOM_SCORPIONS = 2
_SNAKE_ROW = 1


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Ran-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Ran-goal.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    # Stairs
    D.stair(des, dir="up", x=19, y=10)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Objects
    # C's oname ("The Longbow of Diana") is the standing named skip --
    # the type / spe / BUC are the observable.
    D.object_(
        des,
        id="bow",
        x=37,
        y=10,
        buc="blessed",
        spe=0,
        name="The Longbow of Diana",
    )
    D.object_(des, id="chest", x=37, y=10)
    for x, y in _COORD_OBJECTS:
        D.object_(des, coord=(x, y))
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Random monsters.
    D.monster(des, id="Scorpius", x=37, y=10, peaceful=0)
    for ident, x, y in _CENTAURS:
        D.monster(des, id=ident, x=x, y=y, peaceful=0)
    for x, y in _CORNER_CENTAURS:
        D.monster(des, id="mountain centaur", x=x, y=y, peaceful=0)
    for _ in range(_RANDOM_FOREST_CENTAURS):
        D.monster(des, id="forest centaur", peaceful=0)
    for _ in range(_RANDOM_MOUNTAIN_CENTAURS):
        D.monster(des, id="mountain centaur", peaceful=0)
    for _ in range(_COCKATRICE_ROWS):
        D.monster(des, class_="C", peaceful=0)
    for x, y in _SCORPIONS:
        D.monster(des, id="scorpion", x=x, y=y, peaceful=0)
    for _ in range(_RANDOM_SCORPIONS):
        D.monster(des, id="scorpion", peaceful=0)
    D.monster(des, class_="s", peaceful=0)

    D.wallify(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
