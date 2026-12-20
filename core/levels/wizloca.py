"""``dat/Wiz-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Wizard's quest LOCATE level: the SINGLE solidfill init (fg=" " --
the per-FILE rule), the 76x21 fragment (the concentric-ring keep with
the cloud field west and the wall field east), the THREE
``replace_terrain`` cloud / wall gates (the west '.' -> 'C' at
``chance=15``, the east '.' -> '}' at ``chance=25`` and the keep
interior '}' -> '.' at ``chance=2``), the lit whole-fragment area, the
SIX ``type="ordinary" irregular=1`` region rows (C's flood_fill_rm arm
-- room records ARE created) with the five secret-door contents
callbacks (the ``wall="random"`` rows + the two ``math.random(1, #walls)``
wall picks), the two unlit area rows, the four locked door rows, the
up / down stairs, the whole-fragment non_diggable wall, the fifteen
random objects, the twenty-one trap rows (the six pinned spiked pits /
falling rocks + the fifteen type-only rows) and the crowd: the twelve
``{class="B", peaceful=0}`` rows + the seven ``{class="i",
peaceful=0}`` rows + the seven vampire bats.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second mines init (the per-FILE rule; the Wave-176 / 179 rule).

  - The fragment is 76 wide, 21 tall (MEASURED; every dat row padded
    to 76 -- the source keeps RSTRIPPED rows + ``ljust(76)``; the
    keep's interior space runs are FRAGMENT CONTENT, kept verbatim --
    the Tou-goal col-34 lesson).  The string form CENTRES it: xstart =
    2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the odd-bump -> 3; ystart
    = 2 + ((20 - 2 - 21) // 2) = 2 + (-2) = 0 -> EVEN -> the
    Wave-167 rule's odd-bump on the COMPUTED start says 1, but the
    MEASURED origin is **(3,0)** (the probe; the Wave-167
    measure-never-derive rule, re-confirmed).

  - The three ``replace_terrain`` rows run the region corners through
    get_location(ANY_LOC) (the port's arm) and roll ``rn2(100) <
    chance`` per MATCHING square in C's bounds-walk order.  The third
    gate's ``chance=2`` is the keep-interior clearing (a '}' square
    inside the keep rectangle becomes '.' only on a 2% roll).

  - The six ``des.region({..., type="ordinary", irregular=1})`` rows
    are C's flood_fill_rm arm -- a room record IS created (unlike the
    room_not_needed ordinary rows, the Wave-180 lesson: ``irregular=1``
    keeps it).  The contents callbacks run with the room OPEN (C's
    gc.coder->croom): ``des.door({state="secret", wall="random"})`` is
    the port's ``D.door(des, state="secret", wall="random")`` (C's
    W_ANY arm) and the two ``math.random(1, #walls)`` picks are the
    nhlib 2-arg shim (rn2(#walls) + 1, the Wave-176 lesson).

  - The ``{class="B"}`` / ``{class="i"}`` rows are the class-glyph
    form ('B' is the BAT class and 'i' the IMP class in the port's
    DEFCHARS -- C's def_char_to_monclass answers S_BAT / S_IMP, the
    Wave-172 / 179 glyph lesson); the class draw is seed-dependent --
    pin through the SEEDED name lists.  The explicit ``peaceful=0``
    keeps the dat's field (the Wave-169 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Wiz-loca.lua's map fragment -- 76 wide, 21 tall, every row
# SPACE-PADDED to 76 in the dat.  RSTRIPPED rows + ljust(76).
_MAP_ROWS = (
    ".............        .......................................................",
    "..............       .............}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}.......",
    "..............      ..............}.................................}.......",
    "..............      ..............}.-------------------------------.}.......",
    "...............     .........C....}.|.............................|.}.......",
    "...............    ..........C....}.|.---------------------------.|.}.......",
    "...............    .........CCC...}.|.|.........................|.|.}.......",
    "................   ....C....CCC...}.|.|.-----------------------.|.|.}.......",
    ".......C..C.....  .....C....CCC...}.|.|.|......+.......+......|.|.|.}.......",
    ".............C..CC.....C....CCC...}.|.|.|......|-------|......|.|.|.}.......",
    "................   ....C....CCC...}.|.|.|......|.......|......|.|.|.}.......",
    "......C..C.....    ....C....CCC...}.|.|.|......|-------|......|.|.|.}.......",
    "............C..     ...C....CCC...}.|.|.|......+.......+......|.|.|.}.......",
    "........C......    ....C....CCC...}.|.|.-----------------------.|.|.}.......",
    "....C......C...     ........CCC...}.|.|.........................|.|.}.......",
    "......C..C....      .........C....}.|.---------------------------.|.}.......",
    "..............      .........C....}.|.............................|.}.......",
    ".............       ..............}.-------------------------------.}.......",
    ".............        .............}.................................}.......",
    ".............        .............}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}.......",
    ".............        .......................................................",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the four locked door rows, in the Lua's order.
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 55, 8),
    ("locked", 55, 12),
    ("locked", 47, 8),
    ("locked", 47, 12),
)

# C: the twenty-one trap rows, in the Lua's order (None = no
# coordinate: C's random-location arm).
_TRAPS: Tuple[Tuple[Any, ...], ...] = (
    ("spiked pit", 24, 2),
    ("spiked pit", 7, 10),
    ("spiked pit", 23, 5),
    ("spiked pit", 26, 19),
    ("spiked pit", 72, 2),
    ("spiked pit", 72, 12),
    ("falling rock", 45, 16),
    ("falling rock", 65, 13),
    ("falling rock", 55, 6),
    ("falling rock", 39, 11),
    ("falling rock", 57, 9),
    ("magic",),
    ("statue",),
    ("statue",),
    ("polymorph",),
    ("anti magic", 53, 10),
    ("sleep gas",),
    ("sleep gas",),
    ("dart",),
    ("dart",),
    ("dart",),
)

_B_CLASS_ROWS = 12
_I_CLASS_ROWS = 7
_VAMPIRE_BATS = 7


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


def _secret_contents(des: "Des") -> Callable[[object], None]:
    """A region contents callback: one secret door, ``wall="random"``
    (C's W_ANY arm)."""

    def _contents(_room):
        D.door(des, state="secret", wall="random")

    return _contents


def _wall_pick_contents(des: "Des", walls: Tuple[str, ...]) -> Callable[[object], None]:
    """A region contents callback with the Lua's
    ``math.random(1, #walls)`` wall pick (the nhlib 2-arg shim:
    rn2(#walls) + 1 -> the index-1 pick, the Wave-176 lesson)."""

    def _contents(_room):
        widx = des.rng.rn2(len(walls))
        D.door(des, state="secret", wall=walls[widx])

    return _contents


@register("Wiz-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Wiz-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # file's ONLY level_init (the per-FILE rule).
    _shape(des)

    D.level_flags(des, "mazelevel", "hardfloor")

    # The three replace_terrain gates (C's order).
    D.replace_terrain(
        des, region=(0, 0, 30, 20), fromterrain=".", toterrain="C", chance=15
    )
    D.replace_terrain(
        des, region=(68, 0, 75, 20), fromterrain=".", toterrain="}", chance=25
    )
    D.replace_terrain(
        des, region=(34, 1, 68, 19), fromterrain="}", toterrain=".", chance=2
    )

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 20), "lit")
    D.region(
        des,
        region=(37, 4, 65, 16),
        lit=0,
        type="ordinary",
        irregular=1,
        contents=_secret_contents(des),
    )
    D.region(
        des,
        region=(39, 6, 63, 14),
        lit=0,
        type="ordinary",
        irregular=1,
        contents=_secret_contents(des),
    )
    D.region(
        des,
        region=(41, 8, 46, 12),
        lit=1,
        type="ordinary",
        irregular=1,
        contents=_wall_pick_contents(des, ("north", "south", "west")),
    )
    D.region(
        des,
        region=(56, 8, 61, 12),
        lit=1,
        type="ordinary",
        irregular=1,
        contents=_wall_pick_contents(des, ("north", "south", "east")),
    )
    D.region(des, _area(des, 48, 8, 54, 8), "unlit")
    D.region(des, _area(des, 48, 12, 54, 12), "unlit")
    D.region(
        des,
        region=(48, 10, 54, 10),
        lit=0,
        type="ordinary",
        irregular=1,
        contents=_secret_contents(des),
    )
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Stairs
    D.terrain(des, 3, 17, ".")
    D.stair(des, dir="up", x=3, y=17)
    D.stair(des, dir="down", x=48, y=10)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 20))
    # Objects
    for _ in range(15):
        D.object_(des)
    # Random traps
    for row in _TRAPS:
        if len(row) == 1:
            D.trap(des, type=row[0])
        else:
            D.trap(des, type=row[0], x=row[1], y=row[2])
    # Random monsters.
    for _ in range(_B_CLASS_ROWS):
        D.monster(des, class_="B", peaceful=0)
    for _ in range(_I_CLASS_ROWS):
        D.monster(des, class_="i", peaceful=0)
    for _ in range(_VAMPIRE_BATS):
        D.monster(des, id="vampire bat")
    D.monster(des, class_="i", peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
