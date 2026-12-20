"""``dat/Wiz-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Wizard's quest GOAL level: the SINGLE solidfill init (fg=" " --
the per-FILE rule), the 76x20 fragment (the two-hall endgame: the
temple hall with the altar + the Dark One on the left, the eight
prison cells on the right), the temple region row (``filled=2``) +
the seventeen lit / unlit area rows, the sixteen locked door rows, the
up stair, the whole-fragment non_diggable wall, the noncoaligned
altar, the Amulet of ESP (``blessed``, ``spe=0``; the ``name=`` "The
Eye of the Aethiopica" is C's oname -- the standing skip) + the
fourteen random objects, the six random traps, the Dark One on the
altar's square, the twelve ``{class="B",random,peaceful=0}`` + the
seven ``{class="i",random,peaceful=0}`` + the seven vampire bats
crowd, the eight captive prisoners (the explicit ``peaceful=1`` + the
three ``asleep=1`` rows; the two ``name=`` rows are C's christen_monst
-- the standing skip) and the closing ``des.monster({class="i",
random, peaceful=0})`` row.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second mines init (the per-FILE rule).

  - The fragment is 76 wide, 20 tall.  MEASURED against the dat file:
    the four all-SPACE rows (Lua rows 1-3 / 17-20) are 76 columns of
    padding and the sixteen hall rows are 62 wide -- so the fragment's
    wid is 76 and the port keeps the rows RSTRIPPED + ``ljust(76)``
    (the Wave-169 / 177 padded-fragment rule).  The Lua's [[...]]
    leading newline is dropped (the Wave-156 rule).  The string form
    CENTRES it (the hand derivation (3,1); the MEASURED origin is
    pinned by the test).

  - The ``{class="B",random,peaceful=0}`` rows carry the Lua's
    BARE ``random`` element: C's table reader ignores non-key table
    entries, so the rows are plain ``class_=`` rows (the port passes
    no ``random`` field -- C never reads it).

  - The altar row's ``aligned="noncoaligned"`` is C's get_table_align
    arm (the port's ``align="noncoaligned"`` -- the rn2(2) flip
    through sp_amask_to_amask); the ``type="altar"`` is C's altar /
    shrine split (the port's named shrine skip).  The Dark One stands
    on the altar's square (C's order: altar first, then the object,
    then the monster).

  - The captive rows' explicit ``peaceful=1`` IS observable (the
    peace-capable species -- the Wave-169 field lesson) and the three
    ``asleep=1`` rows set ``mon.sleeping`` (C's 3300s attribute
    block).  The ``name=`` rows ("Pug" / "Newt") are C's
    christen_monst -- the standing skip (the species + the square
    carry the row).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Wiz-goal.lua's map fragment -- 76 wide, 20 tall; the four
# all-SPACE rows are 76-wide padding, the sixteen hall rows are 62
# wide (MEASURED).  RSTRIPPED rows + ljust(76).
_MAP_ROWS = (
    "",
    "",
    "",
    "                   -------------                 -------------",
    "                   |...........|                 |...........|",
    "            -------|...........-------------------...........|",
    "            |......S...........|..|..|..|..|..|..|...........|",
    "            |......|...........|..|..|..|..|..|..|...........|",
    "            |......|...........-F+-F+-F+-F+-F+-F+-...........|",
    "            --S----|...........S.................+...........|",
    "            |......|...........-F+-F+-F+-F+-F+-F+-...........|",
    "            |......|...........|..|..|..|..|..|..|...........|",
    "            |......|...........|..|..|..|..|..|..|...........|",
    "            -------|...........-------------------...........|",
    "                   |...........|                 |...........|",
    "                   -------------                 -------------",
    "",
    "",
    "",
    "",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the sixteen locked door rows, in the Lua's order.
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 19, 6),
    ("locked", 14, 9),
    ("locked", 31, 9),
    ("locked", 33, 8),
    ("locked", 36, 8),
    ("locked", 39, 8),
    ("locked", 42, 8),
    ("locked", 45, 8),
    ("locked", 48, 8),
    ("locked", 33, 10),
    ("locked", 36, 10),
    ("locked", 39, 10),
    ("locked", 42, 10),
    ("locked", 45, 10),
    ("locked", 48, 10),
    ("locked", 49, 9),
)

# C: the eight captive prisoners, in the Lua's order (None = no field).
_CAPTIVES: Tuple[Tuple[str, int, int, bool, bool], ...] = (
    ("rogue", 35, 6, False, False),
    ("owlbear", 47, 6, True, False),
    ("wizard", 32, 11, True, False),
    ("Grey-elf", 44, 11, False, False),
    ("hill giant", 47, 11, True, False),
    ("gnomish wizard", 38, 6, False, False),
    ("prisoner", 35, 11, False, False),
    ("prisoner", 41, 11, True, False),
)

# C: the two named captives' names (the christen_monst standing skip).
_CAPTIVE_NAMES = {"rogue": "Pug", "wizard": "Newt"}

_RANDOM_TRAPS = 6
_B_CLASS_ROWS = 12
_I_CLASS_ROWS = 7
_VAMPIRE_BATS = 7


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Wiz-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Wiz-goal.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # file's ONLY level_init (the per-FILE rule).
    _shape(des)

    D.level_flags(des, "mazelevel")

    # Dungeon Description
    D.region(des, region=(13, 10, 18, 12), lit=0, type="temple", filled=2)
    D.region(des, _area(des, 13, 6, 18, 8), "lit")
    D.region(des, _area(des, 20, 4, 30, 14), "unlit")
    D.region(des, _area(des, 32, 6, 33, 7), "unlit")
    D.region(des, _area(des, 35, 6, 36, 7), "unlit")
    D.region(des, _area(des, 38, 6, 39, 7), "unlit")
    D.region(des, _area(des, 41, 6, 42, 7), "unlit")
    D.region(des, _area(des, 44, 6, 45, 7), "unlit")
    D.region(des, _area(des, 47, 6, 48, 7), "unlit")
    D.region(des, _area(des, 32, 9, 48, 9), "unlit")
    D.region(des, _area(des, 32, 11, 33, 12), "unlit")
    D.region(des, _area(des, 35, 11, 36, 12), "unlit")
    D.region(des, _area(des, 38, 11, 39, 12), "unlit")
    D.region(des, _area(des, 41, 11, 42, 12), "unlit")
    D.region(des, _area(des, 44, 11, 45, 12), "unlit")
    D.region(des, _area(des, 47, 11, 48, 12), "unlit")
    D.region(des, _area(des, 50, 4, 60, 14), "lit")
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Stairs
    D.stair(des, dir="up", x=55, y=5)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # The altar.  This is not a shrine.
    D.altar(des, coord=(16, 11), align="noncoaligned", type="altar")
    # Objects
    # C's oname ("The Eye of the Aethiopica") is the standing named
    # skip -- the type / spe / BUC / square are the observable.
    D.object_(
        des,
        id="amulet of ESP",
        x=16,
        y=11,
        buc="blessed",
        spe=0,
        name="The Eye of the Aethiopica",
    )
    for _ in range(14):
        D.object_(des)
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Dark One", x=16, y=11)
    for _ in range(_B_CLASS_ROWS):
        D.monster(des, class_="B", peaceful=0)
    for _ in range(_I_CLASS_ROWS):
        D.monster(des, class_="i", peaceful=0)
    for _ in range(_VAMPIRE_BATS):
        D.monster(des, id="vampire bat")
    D.monster(des, class_="i", peaceful=0)
    # Captive Monsters in the dungeon
    for ident, x, y, asleep, _ in _CAPTIVES:
        name = _CAPTIVE_NAMES.get(ident)
        D.monster(
            des,
            id=ident,
            x=x,
            y=y,
            peaceful=1,
            asleep=1 if asleep else None,
            name=name,
        )


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
