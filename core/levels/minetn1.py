"""``dat/minetn-1.lua`` hand-ported (PLAN-SPLEV.md §6 row 5, option D).

Minetown variant 1 -- "Orcish Town": a variant of Frontier Town that
has been overrun by orcs (the barricades are the iron bars).  The only
town variant with NO ``des.room`` at all: the MINES cavern generator
plus a 37x19 fragment, the defiled shrine, eleven random shop doors,
four interior-wall breaches, the shuffled ``place[]`` corpse / candle /
wand block, the orc army behind ``selection.floodfill(18,8)``, and the
forced full-level wallification.

Lua -> Python notes:

  - The fragment is 37 wide, 19 tall; the string form CENTRES it, so on
    an 80x21 map xstart = 2 + ((78 - 2 - 37) // 2) = 21 (odd, no bump)
    and ystart = 2 + ((20 - 2 - 19) // 2) = 1 (ODD -- no bump; the
    Wave-158 rule bumps only an EVEN start).  Every Lua coordinate is
    FRAGMENT-RELATIVE (C's get_location adds gx.xstart / gy.ystart when
    no room is open, sp_lev.c 1215-1224) -- the port's ``_loc`` does the
    same through the frame.

  - **TRAP 1 (the frame double-add).**  C's Lua wrappers convert the
    selection arguments themselves: ``floodfill`` runs its seed through
    get_location_coord (nhlsel.c 746-747), ``rndcoord`` RETURNS
    FRAME-RELATIVE values (nhlsel.c 413-421: it subtracts croom->lx /
    gx.xstart), and ``line`` / ``fillrect`` (``area``) convert both
    corners (nhlsel.c 540-543, 569-572).  The port's Selection methods
    are ABSOLUTE (selection.py's module docstring), so every coordinate
    here goes through the module's ``_abs`` / ``_rel`` adapters --
    minetn-1 is the row's first rndcoord / floodfill caller, the
    Wave-160 trap with its first reader.

  - **TRAP 2 (the floodfill seed).**  The fragment centres at (21,1),
    so the Lua's seed (18,8) is ABSOLUTE (39,9) -- the orc camp's
    central room.  Flooding from the raw (18,8) would start in the
    cavern's solid rock and select nothing.

  - ``place`` is shuffled with nhlib's ``shuffle`` (nhlib.lua 17-21,
    ``math.random(i)`` = 1-based over 1..i); the port's ``rng.shuffle``
    walks the same widths with the same 0-based rn2 (the tut1 note).
    The 1-based reads ``place[n]`` are ``place[n - 1]``.

  - The shaman loop's count ``math.random(1,6)`` is drawn ONCE (C's
    ``for i = 1, math.random(1,6)`` evaluates the bound first); the
    port draws it into a local the same way.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/minetn-1.lua's map fragment -- 37 wide, 19 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """.....................................
.----------------F------------------.
.|.................................|.
.|.-------------......------------.|.
.|.|...|...|...|......|..|...|...|.|.
.F.|...|...|...|......|..|...|...|.|.
.|.|...|...|...|......|..|...|...|.F.
.|.|...|...|----......------------.|.
.|.---------.......................|.
.|.................................|.
.|.---------.....--...--...........|.
.|.|...|...|----.|.....|.---------.|.
.|.|...|...|...|.|.....|.|..|....|.|.
.|.|...|...|...|.|.....|.|..|....|.|.
.|.|...|...|...|.|.....|.|..|....|.|.
.|.-------------.-------.---------.|.
.|.................................F.
.-----------F------------F----------.
.....................................
"""

# C: local place = { {05,04}, ... } -- the ten shop spots,
# FRAGMENT-RELATIVE (Lua's coords are map-relative; get_location adds
# the frame).
_PLACE = (
    (5, 4),
    (9, 5),
    (13, 4),
    (26, 4),
    (31, 5),
    (30, 14),
    (5, 14),
    (10, 13),
    (26, 14),
    (27, 13),
)

# C: the eleven ``des.object({id="corpse", ...})`` calls, in the Lua's
# order; a place[] entry is the 1-based index (resolved in build).
_CORPSES = (
    ("aligned cleric", None),
    ("shopkeeper", 1),
    ("shopkeeper", 2),
    ("shopkeeper", 3),
    ("shopkeeper", 4),
    ("shopkeeper", 5),
    ("watchman", None),
    ("watchman", None),
    ("watchman", None),
    ("watchman", None),
    ("watch captain", None),
)

# C: the six guaranteed candles (the Lua's quantity rolls, in order:
# 1..2, 2..4, 1..2, 1..3, 1..2, 1..2) and the five wands, each with its
# 1-based place[] entry.
_CANDLES = (
    ("wax candle", 4, (1, 2)),
    ("wax candle", 1, (2, 4)),
    ("wax candle", 2, (1, 2)),
    ("tallow candle", 3, (1, 3)),
    ("tallow candle", 2, (1, 2)),
    ("tallow candle", 4, (1, 2)),
)
_LAMP_PLACE = 2  # des.object("oil lamp", place[2])
_WANDS = (
    ("wand of striking", 1),
    ("wand of striking", 3),
    ("wand of striking", 4),
    ("wand of magic missile", 4),
    ("wand of magic missile", 5),
)

# C: the eleven ``des.door("random", x, y)`` calls, in the Lua's order.
_DOORS = (
    (5, 8),
    (9, 8),
    (13, 7),
    (22, 5),
    (27, 7),
    (31, 7),
    (5, 10),
    (9, 10),
    (15, 13),
    (25, 13),
    (31, 11),
)

# C: the four interior-wall breaches.
_BREACHES = (
    ((7, 4, 11, 6), 18),
    ((25, 4, 29, 6), 18),
    ((7, 12, 11, 14), 18),
    ((28, 12, 28, 14), 33),
)


@register("minetn-1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minetn-1.lua."""
    D.level_flags(des, "mazelevel")

    D.level_init(
        des, style="mines", fg=".", bg=" ", smoothed=True, joined=True, walled=True
    )

    D.map_(des, _MAP)

    # Don't let the player fall into his likely death (the C comment):
    # the town excludes teleports both ways.  C: only the region is
    # level coordinates; the exclude {01,00,35,21} converts through
    # get_location onto the town's own footprint (22,3)-(56,24).
    D.teleport_region(
        des,
        region=(1, 1, 75, 19),
        exclude=(1, 0, 35, 21),
        region_islev=1,
    )
    D.region(des, _area(des, 1, 1, 35, 17), "lit")
    # C: the region IS level coordinates (region_islev=1) but the
    # exclude is NOT -- its corners go through get_location (l_get_lregion
    # 5419-5446), so {00,01,36,17} converts to the town's own footprint
    # (21,4)-(57,20) on the centred frame: the stairs land in the
    # cavern OUTSIDE the town.
    D.levregion(
        des,
        type="stair-up",
        region=(1, 3, 21, 19),
        region_islev=1,
        exclude=(0, 1, 36, 17),
    )
    D.levregion(
        des,
        type="stair-down",
        region=(57, 3, 75, 19),
        region_islev=1,
        exclude=(0, 1, 36, 17),
    )

    # shame we can't make polluted fountains
    D.feature(des, type="fountain", x=16, y=9)
    D.feature(des, type="fountain", x=25, y=9)

    # the altar's defiled; useful for BUC but never coaligned
    D.altar(des, x=20, y=13, align="noalign", type="shrine")

    # set up the shop doors; could be broken down
    for dx, dy in _DOORS:
        D.door(des, state="random", x=dx, y=dy)

    # knock a few holes in the shop interior walls
    for region, chance in _BREACHES:
        D.replace_terrain(
            des, region=region, fromterrain="|", toterrain=".", chance=chance
        )

    # One spot each in most shops...
    place = list(_PLACE)
    des.rng.shuffle(place)

    # scatter some bodies
    for montype, pidx in _CORPSES:
        if pidx is None:
            D.object_(des, id="corpse", montype=montype)
        else:
            x, y = place[pidx - 1]
            D.object_(des, id="corpse", coord=(x, y), montype=montype)

    # Rubble!
    for _i in range(des.rng.randint(10, 19)):  # C: math.random(10,19)
        if _percent(des, 90):
            D.object_(des, id="boulder")
        D.object_(des, id="rock")

    # Guarantee 7 candles since we won't have Izchak available
    for oid, pidx, (lo, hi) in _CANDLES:
        x, y = place[pidx - 1]
        D.object_(des, id=oid, coord=(x, y), quantity=des.rng.randint(lo, hi))

    D.object_(des, id="oil lamp", coord=place[_LAMP_PLACE - 1])
    for wid, pidx in _WANDS:
        x, y = place[pidx - 1]
        D.object_(des, id=wid, coord=(x, y), buc="uncursed", spe=0)

    _orc_army(des)

    # Hack to force full-level wallification
    D.wallify(des)


def _orc_army(des: "Des") -> None:
    """The three monster loops: the army inside the flooded camp, the
    shamans in / near the temple, the roamers outside the bars."""
    inside = _floodfill(des, 18, 8)
    near_temple = _area(des, 17, 8, 23, 14) & inside

    for _i in range(des.rng.randint(5, 15)):
        if _percent(des, 50):
            D.monster(des, id="orc-captain", coord=_rnd(des, inside), peaceful=0)
        elif _percent(des, 80):
            D.monster(des, id="Uruk-hai", coord=_rnd(des, inside), peaceful=0)
        else:
            D.monster(des, id="Mordor orc", coord=_rnd(des, inside), peaceful=0)

    # shamans can be hanging out in/near the temple; one is higher level
    for i in range(1, des.rng.randint(1, 6) + 1):
        D.monster(
            des,
            id="orc shaman",
            coord=_rnd(des, near_temple),
            peaceful=0,
            m_lev_adj=3 if i == 1 else 0,
        )

    # these are not such a big deal -- to run into outside the bars
    for _i in range(des.rng.randint(10, 19)):
        if _percent(des, 90):
            D.monster(des, id="hill orc", peaceful=0)
        else:
            D.monster(des, id="goblin", peaceful=0)


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold


def _abs(des: "Des", x: int, y: int) -> tuple:
    """A fragment-relative Lua coordinate to an ABSOLUTE one (C's
    get_location's ``*x += gx.xstart`` with no open room, 1215-1224)."""
    return cvt_to_abscoord(des.frame, x, y)


def _rel(des: "Des", x: int, y: int) -> tuple:
    """The inverse (C's cvt_to_relcoord, 4802-4812)."""
    return cvt_to_relcoord(des.frame, x, y)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area(x1,y1,x2,y2) -- the whole-map global's
    fillrect clone with BOTH corners converted through
    get_location_coord (nhlsel.c 569-572); the port's Selection.area is
    ABSOLUTE, so the corners are converted here."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = _abs(des, x1, y1)
    ax2, ay2 = _abs(des, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)


def _floodfill(des: "Des", x: int, y: int) -> Selection:
    """C: selection.floodfill(x,y) -- the seed goes through
    get_location_coord (nhlsel.c 746-747) and the flood runs on the
    ABSOLUTE grid from there; the port's floodfill is absolute."""
    w, h = des.map.width, des.map.height
    ax, ay = _abs(des, x, y)
    return Selection(w, h).floodfill(des.map, ax, ay)


def _rnd(des: "Des", sel: Selection) -> tuple:
    """C: sel:rndcoord(1) -- the wrapper RETURNS FRAME-RELATIVE
    coordinates (nhlsel.c 413-421) which des.monster's coord= adds back
    through get_location; the port's Selection.rndcoord is ABSOLUTE, so
    the pick is converted back through cvt_to_relcoord (TRAP 1).
    removeit=1: the C call removes the drawn square (nhlsel.c
    410-412).  C answers (-1,-1) when the selection is empty -- the
    random-coordinate arm."""
    pick = sel.rndcoord(des.rng, removeit=True)
    if pick is None:
        return (-1, -1)
    return _rel(des, pick[0], pick[1])
