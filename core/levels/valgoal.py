"""``dat/Val-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Valkyrie's quest GOAL level: the DOUBLE ``level_init`` mines shell
(``fg="."`` / ``bg="L"`` / ``smoothed=true`` / ``joined=true`` /
``lit=1`` / ``walled=false``), the 35x17 fragment (the concentric lava
rings of Surtur's hall), the lit whole-fragment area, the
``replace_terrain`` percent-gate room (the off-map up stair's clearing:
``chance=50`` per LAVAPOOL square), the up stair, the whole-fragment
non_diggable wall, the TWO drawbridge rows (the northern one
``percent(75)``-gated), the Orb of Fate (a blessed +5 crystal ball;
the ``name=`` is C's oname -- the standing named skip) + the fourteen
random objects, the two pinned bear traps + the four random fire
traps + the random board / trap rows and the crowd: Lord Surtur on the
orb's square, the four fire ants, the two ``a`` class rows, the ten
positional ``peaceful=0`` fire giants + two random ones and the closing
``{class="H", peaceful=0}`` row.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2).
    The port runs the call too (the Wave-185 fix); the SECOND (mines)
    is the observable shape and overwrites the first fill.

  - The fragment is 35 wide, 17 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  The string form CENTRES it: xstart = 2 + ((78 - 2
    - 35) // 2) = 2 + 20 = 22 -> EVEN -> the Wave-158 odd-bump -> 23;
    ystart = 2 + ((20 - 2 - 17) // 2) = 2 + 0 = 2 -> EVEN -> the
    Wave-158 odd-bump -> 3: the MEASURED origin is (23, 3).  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The ``replace_terrain`` row's ``region`` corners go through
    get_location (the frame conversion -- the port's replace_terrain
    does C's 5121-5128 arm), then EVERY set point matching ``L``
    (LAVAPOOL) rolls ``rn2(100) < 50`` and becomes ``.`` (ROOM) -- one
    draw per matching square, in C's bounds-walk order (x outer, y
    inner).

  - The drawbridge rows: C's ``dir="south"`` is DB_SOUTH -- the wall
    square one step SOUTH (y+1); ``dir="north"`` DB_NORTH -- one step
    NORTH (y-1).  The ``state="random"`` arm draws ``!rn2(2)``
    (lspo_drawbridge 5766-5767, the port's drawbridge).  The southern
    row's ``percent(75)`` gate is nhlib's ``math.random(0, 99) < 75``
    -> ``rn2(100) < 75``.

  - The Orb of Fate's ``name=`` is C's oname -- the standing named
    skip; the type / spe / BUC are the observable.  Lord Surtur is
    himself a GIANT-class species, so a GIANT mlet count sees him too
    (the Wave-175 "a random draw can share the class" lesson).

  - The ``{class="H", peaceful=0}`` row is the class-glyph form
    (``class_=``): 'H' is the GIANT class (34) -- the seeded draw
    lands on a stone giant.  The ``des.monster("a")`` rows are the
    1-char STRING form ('a' the ANT class -- the two seeded draws
    land on a giant ant + a killer bee, BOTH ANT class).  Every
    ``peaceful=0`` keeps the dat's explicit field (the Wave-169
    lesson; the fire-giant rows' mutation is expected to be masked --
    the Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Val-goal.lua's map fragment -- 35 wide, 17 tall, no padding.
_MAP_ROWS = (
    "xxxxxx.....................xxxxxxxx",
    "xxxxx.......LLLLL.LLLLL......xxxxxx",
    "xxxx......LLLLLLLLLLLLLLL......xxxx",
    "xxxx.....LLL|---------|LLL.....xxxx",
    "xxxx....LL|--.........--|LL.....xxx",
    "x......LL|-...LLLLLLL...-|LL.....xx",
    ".......LL|...LL.....LL...|LL......x",
    "......LL|-..LL.......LL..-|LL......",
    "......LL|.................|LL......",
    "......LL|-..LL.......LL..-|LL......",
    ".......LL|...LL.....LL...|LL.......",
    "xx.....LL|-...LLLLLLL...-|LL......x",
    "xxx.....LL|--.........--|LL.....xxx",
    "xxxx.....LLL|---------|LLL...xxxxxx",
    "xxxxx.....LLLLLLLLLLLLLLL...xxxxxxx",
    "xxxxxx......LLLLL.LLLLL.....xxxxxxx",
    "xxxxxxxxx..................xxxxxxxx",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the two pinned bear traps, in the Lua's order.
_PINNED_TRAPS: Tuple[Tuple[int, int], ...] = (
    (13, 8),
    (21, 8),
)

_FIRE_TRAPS = 4
_RANDOM_TRAPS = 2
_RANDOM_OBJECTS = 14
_FIRE_ANTS = 4
_FIRE_GIANTS = 2


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="L",
        smoothed=True,
        joined=True,
        lit=1,
        walled=False,
    )
    D.map_(des, _MAP)


@register("Val-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Val-goal.lua."""
    # C: des.level_init({ style = "solidfill", fg = "L" });  -- the
    # FIRST of the file's two level_init calls (Wave 185: the port used
    # to drop it -- and to run the mines init twice through _shape).
    D.level_init(des, style="solidfill", fg="L")
    D.level_flags(des, "mazelevel", "icedpools")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg="L",
        smoothed=True,
        joined=True,
        lit=1,
        walled=False,
    )

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 34, 16), "lit")
    # Stairs
    # Note:  The up stairs are *intentionally* off of the map.
    # if the stairs are surrounded by lava, maybe give some room
    D.replace_terrain(
        des,
        region=(44, 9, 46, 11),
        fromterrain="L",
        toterrain=".",
        chance=50,
    )
    D.stair(des, dir="up", x=45, y=10)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 34, 16))
    # Drawbridges; northern one opens from the south (portcullis) to
    # further north (lowered span), southern one from the north to
    # further south
    D.drawbridge(des, x=17, y=2, dir="south", state="random")
    if _percent(des, 75):
        D.drawbridge(des, x=17, y=14, dir="north", state="open")
    else:
        D.drawbridge(des, x=17, y=14, dir="north", state="random")
    # Objects
    # C's oname ("The Orb of Fate") is the standing named skip -- the
    # type / spe / BUC are the observable.
    D.object_(
        des,
        id="crystal ball",
        x=17,
        y=8,
        buc="blessed",
        spe=5,
        name="The Orb of Fate",
    )
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Traps
    for x, y in _PINNED_TRAPS:
        D.trap(des, type="board", x=x, y=y)
    # Random traps
    for _ in range(_FIRE_TRAPS):
        D.trap(des, type="fire")
    D.trap(des, type="board")
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Lord Surtur", x=17, y=8)
    for _ in range(_FIRE_ANTS):
        D.monster(des, id="fire ant")
    for _ in range(2):
        D.monster(des, class_="a")
    # the positional fire giants' explicit peaceful=0 is MASKED (the
    # Wave-171 / 177 lesson): the fire giant is peace-incapable.
    for y in range(6, 11):
        D.monster(des, id="fire giant", x=10, y=y, peaceful=0)
    for y in range(6, 11):
        D.monster(des, id="fire giant", x=24, y=y, peaceful=0)
    for _ in range(_FIRE_GIANTS):
        D.monster(des, id="fire giant", peaceful=0)
    D.monster(des, class_="H", peaceful=0)


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold) = math.random(0,
    99) < threshold = rn2(100) < threshold."""
    return des.rng.rn2(100) < threshold


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
