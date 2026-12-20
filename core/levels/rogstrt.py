"""``dat/Rog-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Rogue's quest START level: the solidfill shell, the 76x21 fragment
(the Rogue's own city map), the lit whole-fragment area, the streets
floodfill, the FOUR exits with the down stair + the three mimic
guards (the ``appear_as`` arm -- the standing named skip), the portal
``levregion`` + arrival square, the fourteen locked + thirty-two
closed doors, the Master of Thieves (leather armor spe 5 + silver
dagger spe 4 + the ``d(2,4)``-quantity daggers) with his treasure
CHEST, the eleven positional thug guards, the whole-fragment
non_diggable wall, the sixteen random traps, and the four exit sieges
+ the two ``math.random``-counted wandering loops (the streets
``rndcoord`` picks).

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second (mines) init, so the solidfill IS the observable shape (the
    Pri-strt shape).

  - The fragment is 76 wide, 21 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Rog-strt``); the
    module name drops the hyphen (the soko rule): rogstrt.

  - ``shuffle(place)`` is nhlib.lua's own function (the Knuth
    downward shuffle): ``for i = #list, 2, -1: j = math.random(i)``
    and ``math.random(i)`` is the shim's ``1 + nh.rn2(i)`` -- so the
    port's ``_shuffle`` draws ``randint(2, i) - 1`` for i = 4, 3, 2.

  - The mimic guards' ``appear_as = "ter:staircase down"`` hits C's
    appear_as arm (sp_lev.c 2002-2124 -- m_ap_type / mappearance
    state), a STANDING named skip (des.py); the monsters are created
    and the appearance is not applied.

  - The Master of Thieves (PM_MASTER_OF_THIEVES) is OUTSIDE the port's
    player-type raise range, so the quest leader goes through plain
    ``des.monster`` with the ``inventory=`` callback (the Wave-168
    lesson).  His daggers' ``quantity = d(2,4)`` is nhlib's ``d()``:
    ``math.random(1, 4)`` per die -- the port's ``_d24`` (two seeded
    draws, 2..8).

  - ``streets:rndcoord(1)`` is a Lua METHOD call -> the removeit flag
    SETS (the Wave-171 rule).  The picks are ABSOLUTE: convert back
    through ``cvt_to_relcoord`` before the relative ``coord=`` des
    calls.

  - The two wandering loops' ``math.random(4,7)`` / ``math.random(7,10)``
    counts are the nhlib shim's ``nh.random(4, 11-4)`` -> ``rn2(8) + 4``
    and ``rn2(4) + 7``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Rog-strt.lua's map fragment -- 76 wide, 21 tall, no padding.
_MAP_ROWS = (
    "---------------------------------.------------------------------------------",
    "|.....|.||..........|....|......|.|.........|.......+............---.......|",
    "|.....|..+..........+....---....S.|...-S-----.-----.|............+.+.......|",
    "|.....+.||........---......|....|.|...|.....|.|...|.---.....------.--------|",
    "|-----|.-------|..|........------.-----.....|.--..|...-------..............|",
    "|.....|........------+------..........+.....|..--S---.........------.-----..",
    "|.....|.------...............-----.}}.--------.|....-------.---....|.+...--|",
    "|..-+--.|....|-----.--------.|...|.....+.....|.|....|.....+.+......|.--....|",
    "|..|....|....|....+.|......|.|...-----.|.....|.--...|.....|.|......|..|....|",
    "|..|.-----S----...|.+....-----...|...|.----..|..|.---....--.---S-----.|----|",
    "|..|.|........|...------.|.S.....|...|....-----.+.|......|..|.......|.|....|",
    "|---.-------..|...|....|.|.|.....|...----.|...|.|---.....|.|-.......|.---..|",
    "...........|..S...|....---.----S----..|...|...+.|..-------.---+-....|...--+|",
    "|---------.---------...|......|....S..|.---...|.|..|...........----.---....|",
    "|........|.........|...+.------....|---.---...|.--+-.----.----....|.+...--+|",
    "|........|.---+---.|----.--........|......-----......|..|..|.--+-.|.-S-.|..|",
    "|........|.|.....|........----------.----.......---.--..|-.|....|.-----.|..|",
    "|----....+.|.....----+---............|..|--------.+.|...SS.|....|.......|..|",
    "|...--+-----.....|......|.------------............---...||.------+--+----..|",
    "|..........S.....|......|.|..........S............|.....||...|.....|....|..|",
    "-------------------------.--------------------------------------------------",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the four exit squares of the Lua's ``place`` table (1-based;
# shuffle() reorders them before the des calls).
_PLACE: Tuple[Tuple[int, int], ...] = ((33, 0), (0, 12), (25, 20), (75, 5))

# C: the fourteen locked doors, in the Lua's order.
_LOCKED_DOORS: Tuple[Tuple[int, int], ...] = (
    (32, 2),
    (63, 9),
    (27, 10),
    (31, 12),
    (35, 13),
    (69, 15),
    (56, 17),
    (57, 17),
    (11, 19),
    (37, 19),
    (39, 2),
    (49, 5),
    (10, 9),
    (14, 12),
)

# C: the thirty-two closed doors, in the Lua's order ((23,14) is
# listed TWICE -- the dat file's own duplicate; C runs both rows).
_CLOSED_DOORS: Tuple[Tuple[int, int], ...] = (
    (52, 1),
    (9, 2),
    (20, 2),
    (65, 2),
    (67, 2),
    (6, 3),
    (21, 5),
    (38, 5),
    (69, 6),
    (4, 7),
    (39, 7),
    (58, 7),
    (60, 7),
    (18, 8),
    (20, 9),
    (48, 10),
    (46, 12),
    (62, 12),
    (74, 12),
    (23, 14),
    (23, 14),
    (50, 14),
    (68, 14),
    (74, 14),
    (14, 15),
    (63, 15),
    (9, 17),
    (21, 17),
    (50, 17),
    (6, 18),
    (65, 18),
    (68, 18),
)

# C: the eleven thug guards, in the Lua's order (the positional
# des.monster("thug", x, y) form -> id= / x= / y=).
_THUGS: Tuple[Tuple[int, int], ...] = (
    (28, 10),
    (29, 11),
    (30, 9),
    (31, 7),
    (31, 13),
    (33, 14),
    (30, 15),
    (35, 9),
    (36, 13),
)

# C: the eight exit-siege rows, in the Lua's order (the four exits,
# each a leprechaun + a water nymph pair).
_SIEGE: Tuple[Tuple[str, int, int], ...] = (
    ("leprechaun", 1, 12),
    ("water nymph", 2, 12),
    ("water nymph", 33, 1),
    ("leprechaun", 33, 2),
    ("water nymph", 74, 5),
    ("leprechaun", 74, 4),
    ("leprechaun", 25, 19),
    ("water nymph", 25, 18),
)

_RANDOM_TRAPS = 16


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape): the init +
    the fragment, no rng consumers after."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Rog-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Rog-strt.lua."""
    _shape(des)

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "nommap")

    # The streets: selection.floodfill(0, 12) -- a NEW selection
    # flooded from the frame-converted square.
    streets = _floodfill(des, 0, 12)

    # The down stairs is at one of the 4 "exits".  The others are
    # mimics, mimicking stairwells.
    place: List[Tuple[int, int]] = list(_PLACE)
    _shuffle(des, place)

    D.stair(des, dir="down", coord=place[0])
    # C's appear_as arm (sp_lev.c 2002-2124) is the standing named
    # skip -- the mimics are created; the appearance is not applied.
    D.monster(des, id="giant mimic", coord=place[1])
    D.monster(des, id="large mimic", coord=place[2])
    D.monster(des, id="small mimic", coord=place[3])
    # Portal arrival point
    D.levregion(des, type="branch", region=(19, 9, 19, 9))
    # Doors (secret)
    for x, y in _LOCKED_DOORS:
        D.door(des, state="locked", x=x, y=y)
    # Doors (regular)
    for x, y in _CLOSED_DOORS:
        D.door(des, state="closed", x=x, y=y)
    # Master of Thieves

    def _mot_inventory(_mon):
        D.object_(des, id="leather armor", spe=5)
        D.object_(des, id="silver dagger", spe=4)
        D.object_(des, id="dagger", spe=2, quantity=_d24(des), buc="not-cursed")

    D.monster(des, id="Master of Thieves", coord=(36, 11), inventory=_mot_inventory)
    # The treasure of Master of Thieves
    D.object_(des, id="chest", x=36, y=11)
    # thug guards, room #1..#3
    for x, y in _THUGS:
        D.monster(des, id="thug", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 20))
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Monsters to get in the way.  (The four exit sieges.)
    for ident, x, y in _SIEGE:
        D.monster(des, id=ident, x=x, y=y, peaceful=0)
    # Wandering the streets.
    for _ in range(_rand_wander1(des)):
        D.monster(des, id="water nymph", coord=_pick(des, streets), peaceful=0)
        D.monster(des, id="leprechaun", coord=_pick(des, streets), peaceful=0)
    for _ in range(_rand_wander2(des)):
        D.monster(des, id="chameleon", coord=_pick(des, streets), peaceful=0)


def _shuffle(des: "Des", lst: List) -> None:
    """C: nhlib.lua's ``shuffle(list)`` -- the Knuth downward
    shuffle ``for i = #list, 2, -1 do j = math.random(i) end`` with
    the nhlib ``math.random(i)`` shim = ``1 + nh.rn2(i)`` -> the port's
    ``randint(2, i) - 1`` is the 1-based j."""
    for i in range(len(lst), 1, -1):
        j = des.rng.randint(2, i) - 1
        lst[i - 1], lst[j] = lst[j], lst[i - 1]


def _d24(des: "Des") -> int:
    """C: nhlib.lua's ``d(2, 4)`` -- ``math.random(1,4)`` per die,
    two dice summed (the port's seeded draws)."""
    return des.rng.randint(1, 4) + des.rng.randint(1, 4)


def _rand_wander1(des: "Des") -> int:
    """C: ``math.random(4,7)`` -- the nhlib shim's ``nh.random(4,
    7 + 1 - 4)`` = ``nh_random(4, 8)`` = ``rn2(8) + 4`` (the port's
    0-based adapter: ``randint(0, 7) + 4``)."""
    return des.rng.randint(0, 7) + 4


def _rand_wander2(des: "Des") -> int:
    """C: ``math.random(7,10)`` -- ``nh.random(7, 10 + 1 - 7)`` =
    ``rn2(4) + 7``."""
    return des.rng.randint(0, 3) + 7


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)


def _floodfill(des: "Des", x: int, y: int) -> Selection:
    """C: selection.floodfill(x,y) -- a NEW selection flooded from the
    frame-converted start square (nhlsel.c 746-751); the predicate is
    the start tile's own terrain type (the Selection.floodfill
    default)."""
    w, h = des.map.width, des.map.height
    ax, ay = cvt_to_abscoord(des.frame, x, y)
    return Selection(w, h).floodfill(des.map, ax, ay)


def _pick(des: "Des", sel: Selection) -> Tuple[int, int]:
    """One ``streets:rndcoord(1)`` pick: the METHOD form -> the
    removeit flag SETS (the Wave-171 rule); the ABSOLUTE answer goes
    back through cvt_to_relcoord so the relative coord= arms land on
    the same squares C does."""
    pt = sel.rndcoord(des.rng, removeit=True)
    if pt is None:
        return (-1, -1)
    return cvt_to_relcoord(des.frame, pt[0], pt[1])
