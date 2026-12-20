"""``dat/Kni-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Knight's quest START level: the double-``level_init`` mines shell
plus the 50x16 fragment, the four region rows (the lit / unlit areas
and the throne room), the branch levregion, the down stair, the fifteen
doors, King Arthur (with Excalibur and a plate mail through the
inventory callback), the treasure chest, the four knight guards, the
six pages, the whole-fragment non_diggable wall, the two ``sleep gas``
traps + four random traps, the twelve siege quasits and the
``2 + nh.rn2(3)`` warhorses (each with a 50% saddle).

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init -- the upstream "lit field" pattern; the Wave-172
    double-init lesson).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2)
    (lspo_level_init 3870 defaults a missing lit to BOOL_RANDOM).  The
    port runs the call too (the Wave-185 fix); the SECOND (mines) is
    the observable shape and overwrites the first fill.

  - The fragment is 50 wide, 16 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  No row is padded.  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 50) // 2) = 2 + 13 = 15 -> ODD -> no
    bump; ystart = 2 + ((20 - 2 - 16) // 2) = 2 + 1 = 3 -> ODD -> no
    bump.  The final origin is (15, 3) -- MEASURED.  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Kni-strt``): C builds
    the level name from ``gu.urole.filecode`` ("Kni") + the level name
    (dungeon.c 1151-1152).  The module name drops the hyphen (the soko
    rule): knistrt.

  - King Arthur (PM_KING_ARTHUR) is OUTSIDE the port's player-type
    raise range (archeologist..wizard -- des.py), so the quest leader
    goes through plain ``des.monster`` (C: a quest leader is a mons[]
    entry, NOT an mk_mplayer).  The chest, the pages and the quasits
    are plain mons[] rows too.

  - The four ``des.monster({id="knight", x=, y=, peaceful=1})`` guards
    ARE player types (PM_KNIGHT sits inside archeologist..wizard), so
    C's create_monster mk_mplayer arm runs (sp_lev.c 1985-1986) -- the
    Wave-173 port (core/mplayer.py).  C's mk_mplayer sets mpeaceful 0
    and re-runs set_malign, then create_monster's attribute block sets
    the row's own ``peaceful=1`` and re-runs set_malign again
    (sp_lev.c 2127-2131).

  - The warhorse loop is a Lua ``for i = 1, 2 + nh.rn2(3)``: the port
    draws ``des.rng.rn2(3)`` (no nh.rn2 stand-in) and runs the body
    that many times.  The body's ``percent(50)`` is nhlib.lua 43-45
    (the minetn2 ``_percent`` helper shape); the ``inventory=``
    callback is a plain Python callable taking the monster (the port's
    des.monster inventory arm).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Kni-strt.lua's map fragment -- 50 wide, 16 tall, no padding.
_MAP_ROWS = (
    "..................................................",
    ".-----......................................-----.",
    ".|...|......................................|...|.",
    ".--|+-------------------++-------------------+|--.",
    "...|...................+..+...................|...",
    "...|.|-----------------|++|-----------------|.|...",
    "...|.|.................|..|.........|.......|.|...",
    "...|.|...\\.............+..+.........|.......|.|...",
    "...|.|.................+..+.........+.......|.|...",
    "...|.|.................|..|.........|.......|.|...",
    "...|.|--------------------------------------|.|...",
    "...|..........................................|...",
    ".--|+----------------------------------------+|--.",
    ".|...|......................................|...|.",
    ".-----......................................-----.",
    "..................................................",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the four region rows, in the Lua's order.  The "area" rows are the
# selection.area(x1,y1,x2,y2) pair form (the lit / unlit argument);
# the "table" row is the region= table (lit, type, filled).
_REGIONS: Tuple[Tuple[Any, ...], ...] = (
    ("area", 0, 0, 49, 15, "lit"),
    ("area", 4, 4, 45, 11, "unlit"),
    ("table", 6, 6, 22, 9, 1, "throne", 2),
    ("area", 27, 6, 43, 9, "lit"),
)

# C: the fifteen doors, in the Lua's order (outside / inside /
# watchroom).
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 24, 3),
    ("locked", 25, 3),
    ("closed", 23, 4),
    ("closed", 26, 4),
    ("locked", 24, 5),
    ("locked", 25, 5),
    ("closed", 23, 7),
    ("closed", 26, 7),
    ("closed", 23, 8),
    ("closed", 26, 8),
    ("closed", 36, 8),
    ("closed", 4, 3),
    ("closed", 45, 3),
    ("closed", 4, 12),
    ("closed", 45, 12),
)

# C: the four knight guards of the watchrooms, in the Lua's order.
_KNIGHTS = ((4, 2), (4, 13), (45, 2), (45, 13))

# C: the six page guards of the audience chamber, in the Lua's order.
_PAGES = ((16, 6), (18, 6), (20, 6), (16, 9), (18, 9), (20, 9))

# C: the two pinned sleep gas traps, in the Lua's order (the four
# ``des.trap()`` rows after them are the random-location arm).
_SLEEP_GAS = ((24, 4), (25, 4))

# C: the twelve siege quasits, in the Lua's order.
_QUASITS = (
    (14, 0),
    (16, 0),
    (18, 0),
    (20, 0),
    (22, 0),
    (24, 0),
    (26, 0),
    (28, 0),
    (30, 0),
    (32, 0),
    (34, 0),
    (36, 0),
)

_RANDOM_TRAPS = 4


@register("Kni-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Kni-strt.lua."""
    # C: des.level_init({ style = "solidfill", fg = "." });  -- the
    # FIRST of the file's two level_init calls.  C's fill is
    # overwritten by the mines init, but the call is NOT free:
    # splev_initlev 2992-2993 resolves the omitted ``lit`` with
    # rn2(2), so C's stream has one draw here.  The port runs
    # the call (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg=".")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=".",
        smoothed=False,
        joined=False,
        lit=1,
        walled=False,
    )

    D.map_(des, _MAP)

    # Dungeon Description
    for row in _REGIONS:
        x1, y1, x2, y2 = row[1], row[2], row[3], row[4]
        if row[0] == "area":
            D.region(des, _area(des, x1, y1, x2, y2), row[5])
        else:
            D.region(
                des,
                region=(x1, y1, x2, y2),
                lit=row[5],
                type=row[6],
                filled=row[7],
            )
    # Portal arrival point
    D.levregion(des, type="branch", region=(20, 14, 20, 14))
    # Stairs
    D.stair(des, dir="down", x=40, y=7)
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # King Arthur

    def _arthur_inventory(_mon):
        D.object_(
            des,
            id="long sword",
            spe=4,
            buc="blessed",
            name="Excalibur",
        )
        D.object_(des, id="plate mail", spe=4)

    D.monster(des, id="King Arthur", coord=(9, 7), inventory=_arthur_inventory)
    # The treasure of King Arthur
    D.object_(des, id="chest", x=9, y=7)
    # knight guards for the watchrooms
    for x, y in _KNIGHTS:
        D.monster(des, id="knight", x=x, y=y, peaceful=1)
    # page guards for the audience chamber
    for x, y in _PAGES:
        D.monster(des, id="page", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 49, 15))
    # Random traps
    for x, y in _SLEEP_GAS:
        D.trap(des, type="sleep gas", x=x, y=y)
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Monsters on siege duty.
    for x, y in _QUASITS:
        D.monster(des, id="quasit", x=x, y=y, peaceful=0)

    # Some warhorses
    def _warhorse_inventory(_mon):
        if _percent(des, 50):
            D.object_(des, id="saddle")

    for _ in range(2 + des.rng.rn2(3)):
        D.monster(
            des,
            id="warhorse",
            peaceful=1,
            inventory=_warhorse_inventory,
        )


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
