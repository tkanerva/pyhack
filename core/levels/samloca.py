"""``dat/Sam-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Samurai's quest LOCATE level: the single solidfill init (the Rogue
contrast -- NO second mines init), the 76x20 fragment, the lit
whole-fragment area, the twenty-four doors (sixteen locked, eight
closed), the pinned up / down stairs, the whole-fragment non_diggable
wall, the thirty-two coordinate-pinned random-class objects (eight
``*`` + eight ``[`` + eight ``)`` + eight ``(``), the six random traps
and the crowd: the eighteen-row ninja / wolf / 'd' siege (nine
``peaceful=0`` ninjas -- the PLAYER-TYPE rows that go through
``mk_mplayer``), the nine closing stalkers and the six positional
``peaceful=0`` samurai courtyard guards (also PLAYER-TYPE rows).

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- NO
    second (mines) init, so the solidfill IS the observable shape (the
    Rogue-loca shape).

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  The string form CENTRES it: xstart = 2 +
    ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3;
    ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR
    DIVISION of a negative -- the Wave-167 lesson) -> ODD -> no bump:
    the MEASURED origin is (3, 1).  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Sam-loca``); the
    module name drops the hyphen (the soko rule): samloca.

  - The 1-char ``des.object`` ids are the CLASS-glyph form (``[`` is
    the ARMOR class, ``)`` the BALL, ``(`` the GEMSTONE -- C's
    find_objtype class prefixes / DEF_OC_SYMS); the ``*`` rows are
    random objects (id STRANGE_OBJECT).  The dat writes them as the
    ``id = "["`` string, so the port passes ``id=ch`` (NOT
    ``class_=ch``: C's find_objtype answers STRANGE_OBJECT for a
    class-glyph ``id`` -- the class hint is the separate table key).
    The seeded draws land on a fox (a ``)`` roll) and a little dog
    (a ``*`` roll) -- pin the class counts, not the species names.

  - The ``{id = "ninja", peaceful=0}`` / ``{id = "samurai",
    peaceful=0}`` rows ARE inside the player-type range (PM_NINJA /
    PM_SAMURAI), so C's create_monster mk_mplayer arm runs for them
    (sp_lev.c 1985-1986, the Wave-173 port).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Sam-loca.lua's map fragment -- 76 wide, 20 tall, no padding.
_MAP_ROWS = (
    "............................................................................",
    "............................................................................",
    "........-----..................................................-----........",
    "........|...|..................................................|...|........",
    "........|...---..}..--+------------------------------+--..}..---...|........",
    "........|-|...|.....|...|....|....|....|....|....|.|...|.....|...|-|........",
    "..........|...-------...|....|....|....|....|....S.|...-------...|..........",
    "..........|-|.........------+----+-+-------+-+--------.........|-|..........",
    "............|..--------.|}........................}|.--------..|............",
    "............|..+........+..........................+........+..|............",
    "............|..+........+..........................+........+..|............",
    "............|..--------.|}........................}|.--------..|............",
    "..........|-|.........--------+-+-------+-+----+------.........|-|..........",
    "..........|...-------...|.S....|....|....|....|....|...-------...|..........",
    "........|-|...|.....|...|.|....|....|....|....|....|...|.....|...|-|........",
    "........|...---..}..--+------------------------------+--..}..---...|........",
    "........|...|..................................................|...|........",
    "........-----..................................................-----........",
    "............................................................................",
    "............................................................................",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the twenty-four doors, in the Lua's order (sixteen locked, eight
# closed).
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 22, 4),
    ("locked", 22, 15),
    ("locked", 53, 4),
    ("locked", 53, 15),
    ("locked", 49, 6),
    ("locked", 26, 13),
    ("locked", 28, 7),
    ("locked", 30, 12),
    ("locked", 33, 7),
    ("locked", 32, 12),
    ("locked", 35, 7),
    ("locked", 40, 12),
    ("locked", 43, 7),
    ("locked", 42, 12),
    ("locked", 45, 7),
    ("locked", 47, 12),
    ("closed", 15, 9),
    ("closed", 15, 10),
    ("closed", 24, 9),
    ("closed", 24, 10),
    ("closed", 51, 9),
    ("closed", 51, 10),
    ("closed", 60, 9),
    ("closed", 60, 10),
)

# C: the thirty-two coordinate-pinned random-class objects, in the
# Lua's order (eight '*' rows, eight '[', eight ')', eight '('), each
# carrying the dat's own (x, y) -- the coordinate is PART of the row
# (the Wave-186 audit: the class-only port dropped them and the draws
# went to random squares instead).
_OBJECTS: Tuple[Tuple[str, int, int], ...] = (
    ("*", 25, 5),
    ("*", 26, 5),
    ("*", 27, 5),
    ("*", 28, 5),
    ("*", 25, 6),
    ("*", 26, 6),
    ("*", 27, 6),
    ("*", 28, 6),
    ("[", 40, 5),
    ("[", 41, 5),
    ("[", 42, 5),
    ("[", 43, 5),
    ("[", 40, 6),
    ("[", 41, 6),
    ("[", 42, 6),
    ("[", 43, 6),
    (")", 27, 13),
    (")", 28, 13),
    (")", 29, 13),
    (")", 30, 13),
    (")", 27, 14),
    (")", 28, 14),
    (")", 29, 14),
    (")", 30, 14),
    ("(", 37, 13),
    ("(", 38, 13),
    ("(", 39, 13),
    ("(", 40, 13),
    ("(", 37, 14),
    ("(", 38, 14),
    ("(", 39, 14),
    ("(", 40, 14),
)

_RANDOM_TRAPS = 6

# C: the eighteen-row siege crowd, in the Lua's order (the ninja rows
# carry the dat's explicit peaceful=0; the 'd' row is the class-glyph
# form -- the 5-tuple's second field is its class character).
_SIEGE: Tuple[Tuple[Any, ...], ...] = (
    ("ninja", 15, 5, True),
    ("ninja", 16, 5, True),
    ("wolf", 17, 5, False),
    ("wolf", 18, 5, False),
    ("ninja", 19, 5, True),
    ("wolf", 15, 14, False),
    ("wolf", 16, 14, False),
    ("ninja", 17, 14, True),
    ("ninja", 18, 14, True),
    ("wolf", 56, 5, False),
    ("ninja", 57, 5, True),
    ("wolf", 58, 5, False),
    ("wolf", 59, 5, False),
    ("ninja", 56, 14, True),
    ("wolf", 57, 14, False),
    ("ninja", 58, 14, True),
    ("class", "d", 59, 14, False),
    ("wolf", 60, 14, False),
)

_STALKERS = 9

# C: the six positional samurai guards (the central courtyard).
_GUARDS: Tuple[Tuple[int, int], ...] = (
    (30, 5),
    (31, 5),
    (32, 5),
    (32, 14),
    (33, 14),
    (34, 14),
)


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Sam-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Sam-loca.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel", "hardfloor")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Stairs
    D.stair(des, dir="up", x=10, y=10)
    D.stair(des, dir="down", x=25, y=14)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Objects
    for ch, x, y in _OBJECTS:
        D.object_(des, id=ch, x=x, y=y)
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    for row in _SIEGE:
        if row[0] == "class":
            # C's 1-char STRING row never carries the explicit
            # peaceful=0 (the Wave-169 lesson: only the TABLE form's
            # key does).
            D.monster(des, class_=row[1], x=row[2], y=row[3])
        else:
            D.monster(
                des, id=row[0], x=row[1], y=row[2], peaceful=0 if row[3] else None
            )
    for _ in range(_STALKERS):
        D.monster(des, id="stalker")
    # "guards" for the central courtyard.
    for x, y in _GUARDS:
        D.monster(des, id="samurai", x=x, y=y, peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
