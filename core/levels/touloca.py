"""``dat/Tou-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Tourist's quest LOCATE level: the SINGLE solidfill init (fg=" " --
the per-FILE rule), the 76x20 fragment (the Ankh-Morpork streets), the
lit whole-fragment area, the whole-fragment non_diggable wall, the
eight filled rooms (morgue / two shops / three barracks / zoo /
temple), the twenty ``type="ordinary"`` region rows (C's
room_not_needed arm -- light only, NO room record), the two ``lit=0`` /
``lit=1`` table rows that ARE ordinary (light only too), the two
unlit / lit area rows, the up / down stairs, the thirty-seven door
rows (the Wave-176 lesson: MEASURE), the fourteen random objects + the
two toilet-paper rolls (both on the down stair's square), the nine
trap-loop picks (the ``filter_mapchar('.')`` selection minus the two
shops, ``:rndcoord(1)`` REMOVES each pick), the sixteen giant spiders
+ the two ``{class="s"}`` rows and the ten ``percent(10)`` Discworld
NPC gates.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second mines init (the per-FILE rule; the Wave-176 / 179 rule).

  - The fragment is 76 wide, 20 tall (MEASURED; every dat row padded
    to 76 -- the source keeps RSTRIPPED rows + ``ljust(76)``).  The
    string form CENTRES it (the hand derivation (3,1); the MEASURED
    origin is pinned by the test).

  - C's lspo_region: a table row with ``type="ordinary"`` and NO
    irregular / arrival_room flag hits the ``room_not_needed`` arm
    (5662-5676) -- ``light_region`` ONLY, no room record, no fill.
    The eight filled rows (morgue / shop / barracks / zoo / temple)
    DO create room records (``Room.needfill``).  The corners go
    through get_location (ANY_LOC) like C's 5650-5651.

  - The trap loop: ``selection.area(00,00,75,19):filter_mapchar('.')``
    keeps the '.' (ROOM) squares; the minus arm
    (``validtraps - (area + area)``) drops the two shop rectangles
    (C's Lua ``+`` is the selection OR alias); ``:rndcoord(1)`` is the
    METHOD form -> the removeit flag SETS (the Wave-171 rule) and the
    pick is ABSOLUTE -- converted back through ``cvt_to_relcoord``
    before the relative ``coord=`` (the _rel lesson).

  - The ten NPC gates are nhlib ``percent(10)`` (rn2(100) < 10) around
    ``{id=..., name=..., male=/female=1, peaceful=1,
    keep_default_invent=false}`` rows: the ``name=`` is C's
    christen_monst (the standing skip), the explicit gender overrides
    C's 3350-3357 draw, and ``keep_default_invent=false`` WITHOUT a
    callback spawns the NPC WITHOUT its species kit (C 3374-3375 +
    create_monster's discard_minvent tail).  "wizard" / "priest" /
    "watch captain" ids are OUTSIDE the mk_mplayer range (plain
    makemon); "barbarian" / "dwarf" ids ARE in range (the Wave-173
    arm).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from ..types import TerrainType
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Tou-loca.lua's map fragment -- 76 wide, 20 tall, every row
# SPACE-PADDED to 76 in the dat.  RSTRIPPED rows + ljust(76).
_MAP_ROWS = (
    "----------------------------------------------------------------------------",
    "|....|......|..........|......|......|...|....|.....|......|...............|",
    "|....|......|.|------|.|......|......|.|.|....|..}..|......|.|----------|..|",
    "|....|--+----.|......|.|-S---+|+-----|.|.S....|.....|---+--|.|..........+..|",
    "|....|........|......|.|...|.........|.|------|..............|..........|-+|",
    "|....+...}}...+......|.|...|.|-----|.|..............|--+----------------|..|",
    "|----|........|------|.|---|.|.....|......|-----+-|.|.......|...........|--|",
    "|............................|.....|.|--+-|.......|.|.......|...........|..|",
    "|----|.....|-------------|...|--+--|.|....|.......|.|-----------+-------|..|",
    "|....+.....+.........S...|...........|....|-------|........................|",
    "|....|.....|.........|...|.|---------|....|.........|-------|.|----------|.|",
    r"|....|.....|---------|---|.|......|..+....|-------|.|.......|.+......S.\.|.|",
    "|....|.....+.........S...|.|......|..|....|.......|.|.......|.|......|...|.|",
    "|-------|..|.........|---|.|+-------------------+-|.|.......+.|----------|.|",
    "|.......+..|---------|.........|.........|..........|.......|.|..........|.|",
    "|.......|..............|--+--|.|.........|.|----+-----------|.|..........|.|",
    "|---------+-|--+-----|-|.....|.|.........|.|........|.|.....+.|..........+.|",
    "|...........|........|.S.....|.|----+----|.|--------|.|.....|.|----------|.|",
    "|...........|........|.|.....|........................|.....|..............|",
    "----------------------------------------------------------------------------",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the eight FILLED room rows, in the Lua's order (lit, type,
# filled=1).
_ROOMS: Tuple[Tuple[int, int, int, int, int, str], ...] = (
    (1, 1, 4, 5, 0, "morgue"),
    (15, 3, 20, 5, 1, "shop"),
    (62, 3, 71, 4, 1, "shop"),
    (1, 17, 11, 18, 1, "barracks"),
    (12, 9, 20, 10, 1, "barracks"),
    (53, 11, 59, 14, 1, "zoo"),
    (63, 14, 72, 16, 1, "barracks"),
    (32, 14, 40, 16, 1, "temple"),
)

# C: the twenty ``type="ordinary"`` region rows, in the Lua's order
# (C's room_not_needed arm -- light only, no room record).
_ORDINARY: Tuple[Tuple[int, int, int, int], ...] = (
    (6, 1, 11, 2),
    (24, 1, 29, 2),
    (31, 1, 36, 2),
    (42, 1, 45, 3),
    (53, 1, 58, 2),
    (24, 4, 26, 5),
    (30, 6, 34, 7),
    (1, 9, 4, 12),
    (1, 14, 7, 15),
    (12, 12, 20, 13),
    (13, 17, 20, 18),
    (22, 9, 24, 10),
    (22, 12, 24, 12),
    (24, 16, 28, 18),
    (28, 11, 33, 12),
    (38, 8, 41, 12),
    (43, 7, 49, 8),
    (43, 12, 49, 12),
    (44, 16, 51, 16),
    (53, 6, 59, 7),
    (61, 6, 71, 7),
    (55, 16, 59, 18),
    (63, 11, 68, 12),
    (70, 11, 72, 12),
)

# C: the thirty-seven door rows, in the Lua's order.
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("closed", 5, 5),
    ("closed", 5, 9),
    ("closed", 8, 14),
    ("closed", 8, 3),
    ("closed", 11, 9),
    ("closed", 11, 12),
    ("closed", 10, 16),
    ("closed", 14, 5),
    ("closed", 15, 16),
    ("locked", 21, 9),
    ("locked", 21, 12),
    ("closed", 23, 17),
    ("closed", 25, 3),
    ("closed", 26, 15),
    ("closed", 29, 3),
    ("closed", 28, 13),
    ("closed", 31, 3),
    ("closed", 32, 8),
    ("closed", 37, 11),
    ("closed", 36, 17),
    ("locked", 41, 3),
    ("closed", 40, 7),
    ("closed", 48, 6),
    ("closed", 48, 13),
    ("closed", 48, 15),
    ("closed", 56, 3),
    ("closed", 55, 5),
    ("closed", 72, 3),
    ("locked", 74, 4),
    ("closed", 64, 8),
    ("closed", 62, 11),
    ("closed", 69, 11),
    ("closed", 60, 13),
    ("closed", 60, 16),
    ("closed", 73, 16),
)

# C: the ten percent(10) Discworld NPC gates, in the Lua's order.
_NPCS: Tuple[Tuple[str, str, int], ...] = (
    ("wizard", "Rincewind", 1),
    ("barbarian", "Cohen", 1),
    ("barbarian", "Hrun", 1),
    ("wizard", "Ridcully", 1),
    ("wizard", "the Bursar", 1),
    ("priest", "Mightily Oats", 1),
    ("watch captain", "Vimes", 1),
    ("dwarf", "Cheery", 0),  # female=1, no pick-axe
    ("clay golem", "Dorfl", 1),
    ("clay golem", "Gladys", 0),  # female=1
)

_RANDOM_OBJECTS = 14
_TOILET_PAPER_ROWS = 2
_TRAP_LOOP = 9
_GIANT_SPIDERS = 16
_S_CLASS_ROWS = 2
_TRAP_SHOPS = ((15, 3, 20, 5), (62, 3, 71, 4))


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Tou-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Tou-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # file's ONLY level_init (the per-FILE rule).
    _shape(des)

    D.level_flags(des, "mazelevel", "hardfloor")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    #
    for x1, y1, x2, y2, lit, rtype in _ROOMS:
        D.region(des, region=(x1, y1, x2, y2), lit=lit, type=rtype, filled=1)
    #
    for x1, y1, x2, y2 in _ORDINARY:
        D.region(des, region=(x1, y1, x2, y2), type="ordinary")
    D.region(des, _area(des, 73, 5, 74, 5), "unlit")
    D.region(des, _area(des, 35, 11, 36, 12), "lit")
    # Stairs
    D.stair(des, dir="up", x=10, y=4)
    D.stair(des, dir="down", x=73, y=5)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)

    # Objects
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Toilet paper
    D.object_(des, id="blank paper", x=71, y=12)
    D.object_(des, id="blank paper", x=71, y=12)
    # Random traps - must avoid the 2 shops
    validtraps = _area(des, 0, 0, 75, 19).filter_mapchar(des.map, TerrainType.ROOM)
    shops = _area(des, *_TRAP_SHOPS[0]) | _area(des, *_TRAP_SHOPS[1])
    validtraps = validtraps - shops
    for _ in range(_TRAP_LOOP):
        pick = validtraps.rndcoord(des.rng, removeit=True)
        rel: Optional[Tuple[int, int]] = (
            cvt_to_relcoord(des.frame, pick[0], pick[1]) if pick else None
        )
        D.trap(des, coord=rel if rel else (-1, -1))
    # Random monsters.
    for _ in range(_GIANT_SPIDERS):
        D.monster(des, id="giant spider")
    for _ in range(_S_CLASS_ROWS):
        D.monster(des, class_="s")
    # Selection of Discworld NPCs (the percent(10) gates).
    for ident, name, male in _NPCS:
        if _percent(des, 10):
            kw = dict(id=ident, name=name, peaceful=1, keep_default_invent=False)
            if male:
                kw["male"] = 1
            else:
                kw["female"] = 1
            D.monster(des, **kw)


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
