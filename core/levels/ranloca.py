"""``dat/Ran-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Ranger's quest LOCATE level: the DOUBLE ``level_init`` mines shell
(``fg="."`` / ``bg="."`` / ``smoothed=true`` / ``joined=false`` /
``lit=1`` / ``walled=false`` -- the first solidfill DROPPED with a
note), the 54x20 SPACE-PADDED fragment, the lit whole-fragment area,
the pinned up / down stairs, the whole-fragment non_diggable wall, the
eight random objects, the two random ``spiked pit`` traps + two random
``teleport`` traps + two random ``arrow`` traps and the crowd: the
sleeping ``peaceful=0`` wumpus on the down stair, the four
``peaceful=0`` giant bats, the four ``peaceful=0`` forest centaurs, the
eight ``peaceful=0`` mountain centaurs, the four ``peaceful=0``
scorpions and the two ``{class="s", peaceful=0}`` rows.

MEASURED (the Wave-179 probe): the ``{class="s"}`` rows' SEEDED draws
land on TWO CAVE SPIDERS (SPIDER class -- NOT the SNAKE class: C's
def_monsyms maps 's' to the spider symbol, the Wave-168 class-glyph
lesson; the scorpion species is ALSO SPIDER class, so a SPIDER mlet
count sees it too -- pin the SEEDED name lists).

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg=" " first,
    then the mines init).  C runs both (lspo_level_init 3846-3885);
    the SECOND (mines) is the observable shape, so the port DROPS the
    first solidfill call with a note -- the named divergence (the
    Wave-172 double-init lesson).

  - The fragment is 55 wide, 20 tall (MEASURED against the dat file --
    every row padded to 55 columns; the source keeps the rows
    RSTRIPPED and re-pads with ``ljust(55)``, the Arc-goal / Cav-strt
    shape).  The string form CENTRES it: xstart = 2 + ((78 - 2 - 55)
    // 2) = 2 + 10 = 12 -> EVEN -> the Wave-158 odd-bump -> 13;
    ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR
    DIVISION of a negative -- the Wave-167 lesson) -> ODD -> no bump:
    the MEASURED origin is (13, 1).  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The ``{class="s", peaceful=0}`` rows are the class-glyph form
    (``class_=``): 's' is the SPIDER class (19) in the port's DEFCHARS
    (the Wave-168 class-glyph lesson; C's def_monsyms maps 's' to the
    spider symbol -- NOT the snake, which is ';') -- the seeded draws
    land on TWO CAVE SPIDERS (MEASURED); pin through the mlet counts
    (the scorpions share the class), not a species name.  The wumpus
    (QUADRUPED) and the bats / centaurs / scorpions carry their own
    ids; every ``peaceful=0`` keeps the dat's explicit field (the
    Wave-169 lesson; the always-hostile species' mutation is expected
    to be masked -- the Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Ran-loca.lua's map fragment -- 55 wide, 20 tall, every row
# SPACE-PADDED to 55 in the dat (MEASURED -- the probe; the docstring
# above says 54, the byte comparison says 55: the dat wins).  RSTRIPPED
# rows + ljust(55).
_MAP_ROWS = (
    "              .......  .........  .......              ",
    "     ...................       ...................     ",
    "  ....        .......             .......        ....",
    "...    .....     .       .....       .     .....    ...",
    ".   .......... .....  ...........  ..... ..........   .",
    ".  ..  ..... ..........  .....  .......... .....  ..  .",
    ".  .     .     .....       .       .....     .     .  .",
    ".  .   .....         .............         .....   .  .",
    ".  .  ................  .......  ................  .  .",
    ".  .   .....            .......            .....   .  .",
    ".  .     .    ......               ......    .     .  .",
    ".  .     ...........   .........   ...........     .  .",
    ".  .          ..........       ..........          .  .",
    ".  ..  .....     .       .....       .     .....  ..  .",
    ".   .......... .....  ...........  ..... ..........   .",
    ".      ..... ..........  .....  .......... .....      .",
    ".        .     .....       .       .....     .        .",
    "...   .......           .......           .......   ...",
    "  ..............     .............     ..............  ",
    "      .......  .......  .......  .......  .......      ",
)

_MAP = "\n".join(r.ljust(55) for r in _MAP_ROWS) + "\n"

_OBJECTS = 8
_SPIKED_PITS = 2
_TELEPORT_TRAPS = 2
_ARROW_TRAPS = 2
_GIANT_BATS = 4
_FOREST_CENTAURS = 4
_MOUNTAIN_CENTAURS = 8
_SCORPIONS = 4
_SNAKE_ROWS = 2


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=".",
        smoothed=True,
        joined=False,
        lit=1,
        walled=False,
    )
    D.map_(des, _MAP)


@register("Ran-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Ran-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Cav-fila pattern).
    D.level_flags(des, "mazelevel", "hardfloor")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=".",
        smoothed=True,
        joined=False,
        lit=1,
        walled=False,
    )

    _shape(des)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 54, 19), "lit")
    # Stairs
    D.stair(des, dir="up", x=25, y=5)
    D.stair(des, dir="down", x=27, y=18)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 54, 19))
    # Objects
    for _ in range(_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_SPIKED_PITS):
        D.trap(des, type="spiked pit")
    for _ in range(_TELEPORT_TRAPS):
        D.trap(des, type="teleport")
    for _ in range(_ARROW_TRAPS):
        D.trap(des, type="arrow")
    # Random monsters.
    D.monster(des, id="wumpus", x=27, y=18, peaceful=0, asleep=1)
    for _ in range(_GIANT_BATS):
        D.monster(des, id="giant bat", peaceful=0)
    for _ in range(_FOREST_CENTAURS):
        D.monster(des, id="forest centaur", peaceful=0)
    for _ in range(_MOUNTAIN_CENTAURS):
        D.monster(des, id="mountain centaur", peaceful=0)
    for _ in range(_SCORPIONS):
        D.monster(des, id="scorpion", peaceful=0)
    for _ in range(_SNAKE_ROWS):
        D.monster(des, class_="s", peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
