"""``dat/Mon-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Monk's quest START level: the solidfill shell, the 76x20 fragment
(the double-``level_init`` Kni-strt shape -- the solidfill is the ONLY
init here), the two region rows (the lit whole-fragment area + the
``temple`` table row WITHOUT ``filled``), the two ``replace_terrain``
forest gates, the portal ``spacelocs`` floodfill + arrival square, the
branch levregion, the down stair, the eighteen doors, the unaligned
altar, the Grand Master (with his robe spe 6 through the inventory
callback), the eight abbot guards, the non_diggable wall, the two
floodfill-pinned ``dart`` traps + four random traps, the eight earth
elementals + four xorns on the floodfill, the spinach tin (quantity 2)
and the food rations (quantity 4).

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ").  Unlike
    Kni-strt there is no second (mines) init, so the solidfill IS the
    observable shape -- the port runs it.

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  No row is padded.  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1
    (PYTHON FLOOR DIVISION of a negative -- 1 is ODD, no bump).  The
    origin is (3, 1) -- the hand derivation, and the same origin the
    byte-identical Pri-strt fragment gets.

    Wave 185: row 15 (0-based 14) carried a STRAY ``|`` (``|..|----``
    where the dat has ``|..----``), which made the fragment 77 wide.
    That is a C-parity bug twice over: ``mapfrag_fromstr``'s wid
    becomes 77, so C's truncating ``2 + ((78 - 2 - 77) / 2)`` = 2
    (the odd-bump -> 3) whereas the port's floor division answered
    1, and the whole fragment sat two columns left.  The byte-exact
    pin (tests/test_quest_mon.py, the tests/_dat_tmp copy) is the
    guard that catches it.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Mon-strt``); the
    module name drops the hyphen (the soko rule): monstrt.

  - The two ``replace_terrain`` gates (the x 00..10 and 65..75 bands,
    '.' -> 'T' at chance 10) are C's region-form gate (the Bar-strt
    forest shape); every gate square draws ``rn2(100)`` in the bounds
    walk, in the same order as C.

  - ``spacelocs = selection.floodfill(05,04)`` floods from the
    frame-converted start square with the start tile's OWN terrain type
    as the predicate (the barstrt / minetn-1 adapter shape).  The
    floodfill runs BEFORE the ``des.terrain({05,04}, ".")`` arrival
    write (C's order), so the square (5,4) is still the fragment's '.'
    (ROOM) when the flood starts.

  - ``spacelocs:rndcoord(1)`` is a Lua METHOD call -> the removeit
    flag SETS (the Wave-171 rule, nhlsel.c 407-412).  The picks are
    ABSOLUTE: convert back through ``cvt_to_relcoord`` before the
    relative ``coord=`` / x= / y= des calls.

  - The Grand Master (PM_GRAND_MASTER) is OUTSIDE the port's
    player-type raise range, so the quest leader goes through plain
    ``des.monster`` with the ``inventory=`` callback (the Wave-168
    lesson).  The eight ``des.monster("abbot", 32, 07)`` rows are the
    POSITIONAL id,x,y Lua form -- the port's ``des.monster`` is
    kwargs-only, so they carry id= / x= / y=.

  - The tin row's ``montype="spinach"`` (the corpusenm arm, C
    create_object 3668-3731) and both rows' ``quantity=`` (the merge
    arm, 2299-2302) are the port's ``_montype_fields`` / ``quan``
    arms -- no new machinery.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Mon-strt.lua's map fragment -- 76 wide, 20 tall, no padding.
_MAP_ROWS = (
    "............................................................................",
    "............................................................................",
    "............................................................................",
    "....................------------------------------------....................",
    "....................|................|.....|.....|.....|....................",
    "....................|..------------..|--+-----+-----+--|....................",
    "....................|..|..........|..|.................|....................",
    "....................|..|..........|..|+---+---+-----+--|....................",
    "..................---..|..........|......|...|...|.....|....................",
    "..................+....|..........+......|...|...|.....|....................",
    "..................+....|..........+......|...|...|.....|....................",
    "..................---..|..........|......|...|...|.....|....................",
    "....................|..|..........|..|+-----+---+---+--|....................",
    "....................|..|..........|..|.................|....................",
    "....................|..------------..|--+-----+-----+--|....................",
    "....................|................|.....|.....|.....|....................",
    "....................------------------------------------....................",
    "............................................................................",
    "............................................................................",
    "............................................................................",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the two replace_terrain forest gates, in the Lua's order (the x
# 00..10 and 65..75 bands -- the region= table form).
_GATES: Tuple[Tuple[Tuple[int, int, int, int], int], ...] = (
    ((0, 0, 10, 19), 10),
    ((65, 0, 75, 19), 10),
)

# C: the eighteen doors, in the Lua's order (outside / inside /
# watchroom).
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 18, 9),
    ("locked", 18, 10),
    ("closed", 34, 9),
    ("closed", 34, 10),
    ("closed", 40, 5),
    ("closed", 46, 5),
    ("closed", 52, 5),
    ("locked", 38, 7),
    ("closed", 42, 7),
    ("closed", 46, 7),
    ("closed", 52, 7),
    ("locked", 38, 12),
    ("closed", 44, 12),
    ("closed", 48, 12),
    ("closed", 52, 12),
    ("closed", 40, 14),
    ("closed", 46, 14),
    ("closed", 52, 14),
)

# C: the eight abbot guards, in the Lua's order (the positional
# des.monster("abbot", 32, 07) form -> id= / x= / y=).
_ABBOTS: Tuple[Tuple[int, int], ...] = (
    (32, 7),
    (32, 8),
    (32, 11),
    (32, 12),
    (33, 7),
    (33, 8),
    (33, 11),
    (33, 12),
)

_RANDOM_TRAPS = 4
_EARTH_ELEMENTALS = 8
_XORNS = 4


@register("Mon-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Mon-strt.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    D.region(des, region=(24, 6, 33, 13), lit=1, type="temple")

    D.replace_terrain(
        des, region=(0, 0, 10, 19), fromterrain=".", toterrain="T", chance=10
    )
    D.replace_terrain(
        des, region=(65, 0, 75, 19), fromterrain=".", toterrain="T", chance=10
    )

    spacelocs = _floodfill(des, 5, 4)

    # Portal arrival point
    D.terrain(des, 5, 4, ".")
    D.levregion(des, type="branch", region=(5, 4, 5, 4))
    # Stairs
    D.stair(des, dir="down", x=52, y=9)
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Unattended Altar - unaligned due to conflict - player must align it.
    D.altar(des, x=28, y=9, align="noalign", type="altar")
    # The Grand Master

    def _gm_inventory(_mon):
        D.object_(des, id="robe", spe=6)

    D.monster(des, id="Grand Master", coord=(28, 10), inventory=_gm_inventory)
    # No treasure chest!
    # guards for the audience chamber
    for x, y in _ABBOTS:
        D.monster(des, id="abbot", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 18, 3, 55, 16))
    # Random traps
    for _ in range(2):
        pt = _pick(des, spacelocs)
        D.trap(des, type="dart", coord=pt)
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Monsters on siege duty.
    for _ in range(_EARTH_ELEMENTALS):
        pt = _pick(des, spacelocs)
        D.monster(des, id="earth elemental", coord=pt)
    for _ in range(_XORNS):
        pt = _pick(des, spacelocs)
        D.monster(des, id="xorn", coord=pt)
    # next to leader, so possibly tricky to pick up if not ready for quest
    # yet; there's no protection against a xorn eating these tins; BUC
    # state is random
    D.object_(des, id="tin", coord=(29, 9), quantity=2, montype="spinach")
    # ensure enough vegetarian food generates for vegetarian games
    D.object_(des, id="food ration", coord=(46, 4), quantity=4)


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
    """One ``spacelocs:rndcoord(1)`` pick: the METHOD form -> the
    removeit flag SETS (the Wave-171 rule); the ABSOLUTE answer goes
    back through cvt_to_relcoord so the relative coord= arms land on
    the same squares C does."""
    pt = sel.rndcoord(des.rng, removeit=True)
    if pt is None:
        return (-1, -1)
    return cvt_to_relcoord(des.frame, pt[0], pt[1])
