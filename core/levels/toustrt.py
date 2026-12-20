"""``dat/Tou-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Tourist's quest START level: the SINGLE solidfill init (fg=" " --
the file carries NO second mines init; the per-FILE rule), the 76x20
fragment (the besieged Discworld town), the lit whole-fragment area,
the morgue region, the down stair, the branch levregion (the portal
arrival point -- the corners go through get_location like C's
levregion_add, NO ``region_islev`` -- the file does not carry it), the
whole-fragment non_diggable wall, the nineteen door rows (the Wave-176
door-row lesson: MEASURE the door-square count), the twelve giant
spiders + the two ``{class="s"}`` rows + the eight forest centaurs +
the ``{class="C"}`` row (the SPIDER class), Twoflower (walking shoes
+ hawaiian shirt, both spe 3, through the inventory callback) with his
treasure CHEST on the same square, the eleven positional guides, the
two named watchman guards (the ``name=`` is C's christen_monst -- the
standing skip), the five river monsters, the four Discworld NPCs (the
``name=`` / ``male=`` / ``female=`` / ``keep_default_invent=false``
arms -- the Wave-180 new shape) and the four historic wumpus statues
(the ``montype=`` / ``historic=1`` / ``contents=0`` arms) + the nine
random traps.

Lua -> Python notes:

  - The dat file calls des.level_init ONCE (solidfill fg=" ") -- no
    second mines init, so the solidfill IS the observable shape (the
    single-init lesson is per-FILE; the Wave-176 / 179 rule).  The
    lit BOOL_RANDOM draw (rn2(2)) runs before the fill (C's
    lspo_level_init); the seeded roll is pinned by the lit-count pin.

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    every row padded to 76 columns; the source keeps the rows RSTRIPPED
    and re-pads with ``ljust(76)``; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the odd-bump ->
    3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 + (-1) = 1 (PYTHON FLOOR
    DIVISION of a negative -- the Wave-167 lesson) -> ODD -> no bump.
    The hand derivation says (3,1); the MEASURED origin is pinned by
    the test.  Every Lua coordinate is FRAGMENT-RELATIVE.

  - ``{class="s"}`` / ``{class="C"}`` are the class-glyph form: both
    glyphs are the SPIDER class in the port's DEFCHARS (the Wave-179
    measured fact); the class draw is seed-dependent -- pin through the
    SEEDED name lists (the Wave-168 / 172 class-glyph lesson).

  - The ``"s"`` / ``"C"`` STRING rows (``des.monster("s")``) are C's
    1-char STRING arm (the class form through mkclass, the Wave-177
    lesson); the ``{class=...}`` TABLE rows are the ``class_=`` kwarg.
    Both routes land on the same class gate in create_monster.

  - Twoflower (PM_TWOFLOWER) is OUTSIDE the port's player-type range
    (archeologist..wizard -- des.py 2613), so the quest leader goes
    through plain ``des.monster`` with the ``inventory=`` callback (the
    Wave-168 lesson).  The "guide" / "watchman" species are plain
    makemon rows; the "barbarian" / "rogue" NPC rows ARE in the
    player-type range and go through ``core/mplayer.py``'s
    ``mk_mplayer`` (the Wave-173 port, C 1985-1986).

  - The Discworld NPCs' ``name=`` is C's christen_monst (1994-1995,
    the standing mon-nam skip -- no monster personal-name field); the
    ``male=1`` / ``female=1`` fields set the female flag through C's
    3350-3357 override arm (an explicit female overrides the random
    species draw); ``keep_default_invent=false`` WITHOUT an inventory
    callback sets has_invent = NO_INVENT (C 3374-3375) and create_monster's tail runs discard_minvent -- the NPC spawns with NO species kit (the Wave-180 observable).

  - The four statues carry ``montype="wumpus"`` (corpsenm = PM_WUMPUS)
    + ``historic=1`` (CORPSTAT_HISTORIC) + ``contents=0`` (the
    explicit-empty-container flag -- the port's SP_OBJ_CONTAINER arm;
    the statues are created EMPTY).  The ``spe`` lands as
    CORPSTAT_HISTORIC (4, C's lspo_object 3718-3725).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Tou-strt.lua's map fragment -- 76 wide, 20 tall, every row
# SPACE-PADDED to 76 in the dat.  RSTRIPPED rows + ljust(76).
_MAP_ROWS = (
    ".......}}....---------..-------------------------------------------------...",
    "........}}...|.......|..|.-------------------------------------------...|...",
    ".........}}..|.......|..|.|......|......|.............|......|......|...|...",
    r"..........}}.|.......|..|.|......+......+.............+......+..\...|...|...",
    "...........}}}..........|.|......|......|.............|......|......|...|...",
    ".............}}.........|.|----S-|--S---|S----------S-|---S--|------|...|...",
    "..............}}}.......|...............................................|...",
    "................}}}.....----S------++--S----------S----------S-----------...",
    "..................}}...........   ....   ...................................",
    "......-------......}}}}........}}}}..}}}}..}}}}..}}}}.......................",
    "......|.....|.......}}}}}}..}}}}  ....  }}}}..}}}}..}}}.....................",
    "......|.....+...........}}}}}}........................}}}..}}}}..}}}..}}}...",
    "......|.....|...........................................}}}}..}}}..}}}}.}}}}",
    "......-------...............................................................",
    "............................................................................",
    "...-------......-------.....................................................",
    "...|.....|......|.....|.....................................................",
    "...|.....+......+.....|.....................................................",
    "...|.....|......|.....|.....................................................",
    "...-------......-------.....................................................",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the nineteen door rows, in the Lua's order (the locked / closed /
# open states as the file carries them).
_DOORS: Tuple[Tuple[str, int, int], ...] = (
    ("locked", 31, 5),
    ("locked", 36, 5),
    ("locked", 41, 5),
    ("locked", 52, 5),
    ("locked", 58, 5),
    ("locked", 28, 7),
    ("locked", 39, 7),
    ("locked", 50, 7),
    ("locked", 61, 7),
    ("closed", 33, 3),
    ("closed", 40, 3),
    ("closed", 54, 3),
    ("closed", 61, 3),
    ("open", 12, 11),
    ("open", 9, 17),
    ("open", 16, 17),
    ("locked", 35, 7),
    ("locked", 36, 7),
)

# C: the eleven positional guide rows, in the Lua's order.
_GUIDES: Tuple[Tuple[int, int], ...] = (
    (29, 3),
    (32, 4),
    (35, 2),
    (38, 3),
    (45, 3),
    (48, 2),
    (49, 4),
    (51, 3),
    (57, 3),
    (62, 4),
    (66, 4),
)

# C: the five river monsters, in the Lua's order.
_RIVER: Tuple[Tuple[str, int, int], ...] = (
    ("giant eel", 62, 12),
    ("piranha", 47, 10),
    ("piranha", 29, 11),
    ("kraken", 34, 9),
    ("kraken", 37, 9),
)

# C: the four historic wumpus statues' coordinates (the Brass Bridge),
# in the Lua's order.
_STATUES: Tuple[Tuple[int, int], ...] = (
    (34, 8),
    (37, 8),
    (34, 10),
    (37, 10),
)

_GIANT_SPIDERS = 12
_S_CLASS_ROWS = 2
_FOREST_CENTAURS = 8
_C_CLASS_ROW = 1
_RANDOM_TRAPS = 9


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(des, style="solidfill", fg=" ")
    D.map_(des, _MAP)


@register("Tou-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Tou-strt.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # file's ONLY level_init (no second mines init -- the solidfill IS
    # the observable shape, the per-FILE rule).
    _shape(des)

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 19), "lit")
    D.region(des, region=(14, 1, 20, 3), lit=0, type="morgue", filled=1)
    D.region(des, _area(des, 7, 10, 11, 12), "unlit")
    D.region(des, _area(des, 4, 16, 8, 18), "unlit")
    D.region(des, _area(des, 17, 16, 21, 18), "unlit")
    D.region(des, _area(des, 27, 2, 32, 4), "unlit")
    D.region(des, _area(des, 34, 2, 39, 4), "unlit")
    D.region(des, _area(des, 41, 2, 53, 4), "unlit")
    D.region(des, _area(des, 55, 2, 60, 4), "unlit")
    D.region(des, _area(des, 62, 2, 67, 4), "lit")
    # Stairs
    D.stair(des, dir="down", x=66, y=3)
    # Portal arrival point (the corners go through get_location -- the
    # file carries NO region_islev flag).
    D.levregion(des, region=(68, 14, 68, 14), type="branch")
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))
    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)
    # Monsters on siege duty.
    for _ in range(_GIANT_SPIDERS):
        D.monster(des, id="giant spider")
    for _ in range(_S_CLASS_ROWS):
        D.monster(des, class_="s")
    for _ in range(_FOREST_CENTAURS):
        D.monster(des, id="forest centaur")
    D.monster(des, class_="C")

    # Twoflower
    def _twoflower_inventory(_mon):
        D.object_(des, id="walking shoes", spe=3)
        D.object_(des, id="hawaiian shirt", spe=3)

    D.monster(des, id="Twoflower", coord=(64, 3), inventory=_twoflower_inventory)
    # The treasure of Twoflower
    D.object_(des, id="chest", x=64, y=3)
    # guides for the audience chamber
    for x, y in _GUIDES:
        D.monster(des, id="guide", x=x, y=y)
    # path guards (the name= rows are C's christen_monst -- the
    # standing skip)
    D.monster(des, id="watchman", x=35, y=8, name="Sergeant Colon", male=1)
    D.monster(des, id="watchman", x=36, y=8, name="Corporal Nobbs", male=1)
    # river monsters
    for ident, x, y in _RIVER:
        D.monster(des, id=ident, x=x, y=y)
    # a few more Discworld NPCs for flavour (the keep_default_invent=
    # false rows spawn WITHOUT their species kit -- C 3374-3375 +
    # create_monster's discard_minvent tail)
    D.monster(
        des,
        id="barbarian",
        peaceful=1,
        name="Bravd",
        male=1,
        keep_default_invent=False,
    )
    D.monster(
        des,
        id="rogue",
        peaceful=1,
        name="the Weasel",
        male=1,
        keep_default_invent=False,
    )
    D.monster(des, id="werewolf", peaceful=1, name="Angua", female=1)
    D.monster(des, id="rock troll", peaceful=1, name="Detritus", male=1)
    # the Brass Bridge is lined with statues of 'hippos'
    for x, y in _STATUES:
        D.object_(
            des,
            id="statue",
            montype="wumpus",
            x=x,
            y=y,
            historic=1,
            contents=0,
        )
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
