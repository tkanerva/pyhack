"""``dat/minend-1.lua`` hand-ported (PLAN-SPLEV.md §6 row 6, option D).

Mine end level variant 1 -- "Mimic of the Mines": a solidfill shell
plus the 68x18 fragment, the shuffled ``place[]`` mimic-niche block
(four gem niches, one of them carrying the luckstone with its
achievement flag, and the "m"-class mimic that wears them), the entry
chamber's arrival_room, the unlit pockets, the seven locked secret
doors, the explicit up stair, the whole-fragment non_diggable wall and
the gnome court (king / lord / wizard / gnome / hobbit / dwarf / "h").

Lua -> Python notes:

  - The fragment is 75 wide, 18 tall (MEASURED against the dat file --
    the Wave-157 byte-exact probe); the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 75) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 18) // 2) = 2 -> EVEN -> 3
    (no overflow: 3 + 18 = 21).  Every Lua coordinate is
    FRAGMENT-RELATIVE (C's get_location adds gx.xstart / gy.ystart --
    the minetn-1 TRAP 1 rule); the port's des layer's ``x=`` / ``y=``
    kwargs do the same through the frame.

  - ``place`` is shuffled with nhlib's ``shuffle`` (the minetn-1 note);
    the 1-based reads ``place[n]`` are ``place[n - 1]``.  The C comment
    "Note: place[6] empty" is about the SIXTH entry -- the Lua reads
    place[7] / place[1] .. place[5] only.

  - ``des.monster({class="m", appear_as="obj:luckstone"})`` is the
    MIMIC class glyph (the port's ``class_="m"`` -> mkclass over
    S_MIMIC) wearing a stone; the appear_as arm is the Wave-154 named
    SKIP (no m_ap_type field) -- the mimic still spawns.

  - ``des.object("*")`` / ``des.object("(")`` are the 1-char CLASS
    GLYPH form (lspo_object 3598-3600: "*" is GEM_SYM -- a random gem;
    "(" is TOOL_SYM -- a random tool); the port's ``class_=`` kwarg is
    the same shape.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/minend-1.lua's map fragment -- 75 wide, 18 tall.  NO leading
# newline (the Wave-156 rule); the trailing spaces are STONE.
_MAP = """------------------------------------------------------------------   ------
|                        |.......|     |.......-...|       |.....|.       |
|    ---------        ----.......-------...........|       ---...-S-      |
|    |.......|        |..........................-S-      --.......|      |
|    |......-------   ---........................|.       |.......--      |
|    |..--........-----..........................|.       -.-..----       |
|    --..--.-----........-.....................---        --..--          |
|     --..--..| -----------..................---.----------..--           |
|      |...--.|    |..S...S..............---................--            |
|     ----..-----  ------------........--- ------------...---             |
|     |.........--            ----------              ---...-- -----      |
|    --.....---..--                           --------  --...---...--     |
| ----..-..-- --..---------------------      --......--  ---........|     |
|--....-----   --..-..................---    |........|    |.......--     |
|.......|       --......................S..  --......--    ---..----      |
|--.--.--        ----.................---     ------..------...--         |
| |....S..          |...............-..|         ..S...........|          |
--------            --------------------           ------------------------
"""

# C: local place = { {08,16},{13,07},{21,08},{41,14},{50,04},{50,16},
# {66,01} } -- FRAGMENT-RELATIVE (the minetn-1 TRAP 1 rule).
_PLACE = (
    (8, 16),
    (13, 7),
    (21, 8),
    (41, 14),
    (50, 4),
    (50, 16),
    (66, 1),
)

# C: the niche blocks, in the Lua's order: each is (the 1-based place[]
# entry, the three objects, the mimic's disguise).  The C comment
# "Note: place[6] empty" refers to the SIXTH entry; the Lua never reads
# place[6].  The fifth block (place[4]) carries NO mimic; its luckstone
# is a separate des.object call (the Lua's own order).
_NICHES = (
    (7, ("diamond", "emerald", "worthless piece of violet glass"), "obj:luckstone"),
    (1, ("worthless piece of white glass", "emerald", "amethyst"), "obj:loadstone"),
    (2, ("diamond", "worthless piece of green glass", "amethyst"), "obj:flint"),
    (
        3,
        (
            "worthless piece of white glass",
            "emerald",
            "worthless piece of violet glass",
        ),
        "obj:touchstone",
    ),
    (4, ("worthless piece of red glass", "ruby", "loadstone"), None),
    (5, ("ruby", "worthless piece of red glass"), None),
)

# C: the seven ``des.door("locked", x, y)`` calls, in the Lua's order.
_DOORS = (
    (7, 16),
    (22, 8),
    (26, 8),
    (40, 14),
    (50, 3),
    (51, 16),
    (66, 2),
)

# C: the gnome court's fixed names, in the Lua's order (the "h" tail is
# the 1-char class glyph -- S_HUMANOID, a random humanoid).
_COURT = (
    ("gnome king", 1),
    ("gnome lord", 3),
    ("gnomish wizard", 2),
    ("gnome", 9),
    ("hobbit", 2),
    ("dwarf", 3),
)


@register("minend-1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minend-1.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel")

    D.map_(des, _MAP)

    # Dungeon Description
    place = list(_PLACE)
    des.rng.shuffle(place)

    # make the entry chamber a real room; it affects monster arrival
    D.region(
        des,
        region=(26, 1, 32, 1),
        lit=0,
        type="ordinary",
        irregular=1,
        arrival_room=True,
    )
    D.region(des, _area(des, 20, 8, 21, 8), "unlit")
    D.region(des, _area(des, 23, 8, 25, 8), "unlit")

    # Secret doors
    for dx, dy in _DOORS:
        D.door(des, state="locked", x=dx, y=dy)

    # Stairs
    D.stair(des, dir="up", x=36, y=4)

    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 74, 17))

    # Niches
    for pidx, oids, disguise in _NICHES:
        x, y = place[pidx - 1]
        for oid in oids:
            D.object_(des, id=oid, coord=(x, y))
        if disguise is not None:
            D.monster(des, class_="m", coord=(x, y), appear_as=disguise)

    # place[5]'s luckstone: the C table's FIFTH block (the Lua's order:
    # the diamond / red-glass pair, then the achievement stone).
    x, y = place[4]
    D.object_(des, id="luckstone", coord=(x, y), buc="not-cursed", achievement=1)

    # Random objects (C: des.object("*") is the 1-char CLASS form --
    # "*" is GEM_SYM, a random gem; "(" is TOOL_SYM, a random tool)
    for _i in range(7):
        D.object_(des, class_="*")
    D.object_(des, class_="(")
    D.object_(des, class_="(")
    for _i in range(3):
        D.object_(des)

    # Random traps
    for _i in range(6):
        D.trap(des)

    # Random monsters
    for name, n in _COURT:
        for _i in range(n):
            D.monster(des, id=name)
    D.monster(des, id="h")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
