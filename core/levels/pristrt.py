"""``dat/Pri-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Priest's quest START level: the solidfill shell, the 76x20 fragment
(the SAME 20 rows as Mon-strt EXCEPT row 15's ``|..----`` vs ``|..|----``
-- MEASURED character-by-character), the two region rows (the lit
whole-fragment area + the ``temple`` table row WITH ``filled=2`` --
the Mon-strt row does NOT carry it), the two ``replace_terrain`` forest
gates, the portal ``spacelocs`` floodfill + arrival square, the branch
levregion, the down stair, the eighteen doors, the unaligned altar, the
Arch Priest (robe spe 4 + mace spe 4 through the inventory callback)
with his treasure CHEST, the eight positional-form acolyte guards, the
non_diggable wall, the two floodfill-pinned ``dart`` traps + four
random traps, and the twelve human zombies on the siege.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second (mines) init, so the solidfill IS the observable shape (the
    Mon-strt shape).

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule).  The MEASURED origin is (3, 1) -- the SAME as
    Mon-strt's (Wave 185 fixed Mon-strt's 77-wide row 15 and re-measured
    it; the (1, 1) reading was the Wave-175 harness's).  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Pri-strt``); the
    module name drops the hyphen (the soko rule): pristrt.

  - The temple row carries ``filled=2`` (C's needfill observable --
    the Wave-174 needfill lesson).

  - ``spacelocs = selection.floodfill(05,04)`` floods from the
    frame-converted start square; the floodfill runs BEFORE the
    ``des.terrain({05,04}, ".")`` arrival write (the dat file's order
    here is the REVERSE of Mon-strt's -- keep each file's own order).

  - ``spacelocs:rndcoord(1)`` is a Lua METHOD call -> the removeit
    flag SETS (the Wave-171 rule, nhlsel.c 407-412).  The picks are
    ABSOLUTE: convert back through ``cvt_to_relcoord`` before the
    relative ``coord=`` des calls.

  - The Arch Priest (PM_ARCH_PRIEST) is OUTSIDE the port's player-type
    raise range, so the quest leader goes through plain ``des.monster``
    with the ``inventory=`` callback (the Wave-168 lesson).  The
    dat's positional ``des.object("chest", 27, 10)`` form is the
    port's ``object_(des, id="chest", x=27, y=10)``.  The eight
    ``des.monster("acolyte", 32, 07)`` rows are the POSITIONAL
    id,x,y Lua form -- the port's ``des.monster`` is kwargs-only, so
    they carry id= / x= / y=.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Pri-strt.lua's map fragment -- 76 wide, 20 tall, no padding.
# (Row 15 is "|..----" -- the ONE character that differs from the
# byte-identical Mon-strt fragment's "|..|----".)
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

# C: the eight acolyte guards, in the Lua's order (the positional
# des.monster("acolyte", 32, 07) form -> id= / x= / y=).
_ACOLYTES: Tuple[Tuple[int, int], ...] = (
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
_HUMAN_ZOMBIES = 12


@register("Pri-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Pri-strt.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    D.region(des, region=(24, 6, 33, 13), lit=1, type="temple", filled=2)

    D.replace_terrain(
        des, region=(0, 0, 10, 19), fromterrain=".", toterrain="T", chance=10
    )
    D.replace_terrain(
        des, region=(65, 0, 75, 19), fromterrain=".", toterrain="T", chance=10
    )
    D.terrain(des, 5, 4, ".")

    spacelocs = _floodfill(des, 5, 4)

    # Portal arrival point
    D.levregion(des, type="branch", region=(5, 4, 5, 4))
    # Stairs
    D.stair(des, dir="down", x=52, y=9)
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Unattended Altar - unaligned due to conflict - player must align it.
    D.altar(des, x=28, y=9, align="noalign", type="altar")
    # High Priest

    def _ap_inventory(_mon):
        D.object_(des, id="robe", spe=4)
        D.object_(des, id="mace", spe=4)

    D.monster(des, id="Arch Priest", coord=(28, 10), inventory=_ap_inventory)
    # The treasure of High Priest
    D.object_(des, id="chest", x=27, y=10)
    # knight guards for the audience chamber
    for x, y in _ACOLYTES:
        D.monster(des, id="acolyte", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 18, 3, 55, 16))
    # Random traps
    for _ in range(2):
        pt = _pick(des, spacelocs)
        D.trap(des, type="dart", coord=pt)
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Monsters on siege duty.
    for _ in range(_HUMAN_ZOMBIES):
        pt = _pick(des, spacelocs)
        D.monster(des, id="human zombie", coord=pt)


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
