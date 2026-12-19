"""``dat/castle.lua`` hand-ported (PLAN-SPLEV.md §6 row 8, option D).

The stronghold level: the mazegrid shell, the 63x17 fragment, the two
shuffled registers (the storeroom object classes and the throne-room
court species), the two teleport regions + the stair-up levregion, the
fountain, the eighteen doors, THE DRAWBRIDGE (the row's new
``des.drawbridge`` port -- C's lspo_drawbridge 5729-5773 +
create_drawbridge, dbridge.c 234-283), the four storerooms, the wand of
wishing chest (the ``place`` pick + the contents callback + the
Elbereth engraving + the cursed scare-monster scroll), the lord's
treasure chest, the five trap doors, the soldier / lieutenant guards,
the four 'D' dragons, the moat crowd, the throne-room court, and the
two ``des.mazewalk`` calls (the standing phase-9 gap).

Lua -> Python notes:

  - The fragment is 63 wide, 17 tall (MEASURED against the dat file --
    the Wave-164 byte-exact probe); the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 63) // 2) = 8 -> EVEN -> the Wave-158
    odd-bump -> 9; ystart = 2 + ((20 - 2 - 17) // 2) = 3 (ODD, no
    bump; no overflow: 3 + 17 = 20).  The origin is (9, 3) -- MEASURED,
    not derived (the Wave-161 rule).  Every Lua coordinate is
    FRAGMENT-RELATIVE (C's get_location adds gx.xstart / gy.ystart).

  - ``des.level_init({style="mazegrid", bg="-"})`` is the phase-9 gap
    (the port's level_init raises on mazegrid); the level runs on C's
    ``clear_level_structures`` slate instead (the all-STONE Map the
    caller supplies -- the minetn-6 / no-init level shape).  The
    mazegrid fill is cosmetic for this level: the fragment overwrites
    every playable square (the 63x17 fragment covers x 9..71, y 3..19,
    and the level's own walls are the fragment's).

  - The two ``shuffle`` registers (nhlib.lua 17-21) walk the port's
    ``rng.shuffle`` (the tut1 / minend-3 note); the 1-based reads
    ``object[n]`` / ``monster[n]`` are ``object[n - 1]`` /
    ``monster[n - 1]``.

  - ``place`` is C's ``selection.new()`` with four ``:set`` points;
    ``place:rndcoord(1)`` is a LUA METHOD call -- C's arg 2 is the
    ``removeit`` flag (nhlsel.c 407-412: the self is arg 1, the
    literal 1 is arg 2), so the pick REMOVES the square (unobservable
    here: the selection is not read again after the one pick).  The
    absolute pick is converted BACK through cvt_to_relcoord (nhlsel.c
    413-421) before it becomes a ``coord=``.

  - ``des.drawbridge({dir="east", state="closed", x=05, y=08})`` is
    the row's new machinery (core.des.drawbridge): the bridge square
    (5,8) -> (14,11) and the wall square one step east (6,8) ->
    (15,11) -- the closed state lays DRAWBRIDGE_UP + a non-diggable
    DBWALL.  C's SpLev_Map write (5770) is the port's
    ``Des.splev_map``.

  - ``des.monster("D", 47, 05)`` and the court's single-letter ids
    ("L" / "N" / "E" / "H" / "M" / "O" / "R" / "T" / "X" / "Z") are the
    1-char CLASS glyph forms (lspo_monster 3250-3252: class = the
    glyph, id NON_PM -> mkclass).  The port's ``monster`` treats a
    1-char ``id`` as ``class_`` the same way.

  - ``des.mazewalk`` is C's lspo_mazewalk (sp_lev.c 5779-5879): NOT
    ported yet -- the named SKIP below (the phase-9 / corrmaze gap,
    the bigrm-10 / minend-3 shape).  The castle's connectivity tail is
    incomplete until the walker lands.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/castle.lua's map fragment -- 63 wide, 17 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """}}}}}}}}}.............................................}}}}}}}}}
}-------}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}-------}
}|.....|-----------------------------------------------|.....|}
}|.....+...............................................+.....|}
}-------------------------------+-----------------------------}
}}}}}}|........|..........+...........|.......S.S.......|}}}}}}
.....}|........|..........|...........|.......|.|.......|}.....
.....}|........------------...........---------S---------}.....
.....}|...{....+..........+.........\\.S.................+......
.....}|........------------...........---------S---------}.....
.....}|........|..........|...........|.......|.|.......|}.....
}}}}}}|........|..........+...........|.......S.S.......|}}}}}}
}-------------------------------+-----------------------------}
}|.....+...............................................+.....|}
}|.....|-----------------------------------------------|.....|}
}-------}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}-------}
}}}}}}}}}.............................................}}}}}}}}}
"""

# C: local place = selection.new(); place:set(04,02); place:set(58,02);
# place:set(04,14); place:set(58,14) -- FRAGMENT-RELATIVE.
_PLACE = ((4, 2), (58, 2), (4, 14), (58, 14))

# C: local object = { "[", ")", "*", "%" }; shuffle(object) -- the four
# storeroom object classes as 1-char CLASS glyphs (lspo_object 3625-3631:
# class = the glyph, id STRANGE_OBJECT): "[" ARMOR, ")" WEAPON, "*" GEM,
# "%" FOOD (defsym.h 474: OBJCLASS(7, '%', FOOD, ...)).
_OBJECTS = ("[", ")", "*", "%")

# C: local monster = { "L", "N", "E", "H", "M", "O", "R", "T", "X", "Z" }
_MONSTERS = ("L", "N", "E", "H", "M", "O", "R", "T", "X", "Z")

# C: the eighteen ``des.door`` calls, in the Lua's order.
_DOORS = (
    ("closed", 7, 3),
    ("closed", 55, 3),
    ("locked", 32, 4),
    ("locked", 26, 5),
    ("locked", 46, 5),
    ("locked", 48, 5),
    ("locked", 47, 7),
    ("closed", 15, 8),
    ("closed", 26, 8),
    ("locked", 38, 8),
    ("locked", 56, 8),
    ("locked", 47, 9),
    ("locked", 26, 11),
    ("locked", 46, 11),
    ("locked", 48, 11),
    ("locked", 32, 12),
    ("closed", 7, 13),
    ("closed", 55, 13),
)

# C: the four storerooms -- object[1] armour at (39..45, 5..6),
# object[2] at (49..55, 5..6), object[3] at (39..45, 10..11), object[4]
# at (49..55, 10..11).
_ROOMS = (
    (0, 39, 5, 7, 6),
    (1, 49, 5, 7, 6),
    (2, 39, 10, 7, 11),
    (3, 49, 10, 7, 11),
)

# C: the five ``des.trap("trap door", ...)`` calls.
_TRAPS = ((40, 8), (44, 8), (48, 8), (52, 8), (55, 8))

# C: the soldiers guarding the entry hall.
_HALL_SOLDIERS = (
    (8, 6),
    (9, 5),
    (11, 5),
    (12, 6),
    (8, 10),
    (9, 11),
    (11, 11),
    (12, 10),
)

# C: the soldiers guarding the towers.
_TOWER_SOLDIERS = (
    (3, 2),
    (5, 2),
    (57, 2),
    (59, 2),
    (3, 14),
    (5, 14),
    (57, 14),
    (59, 14),
)

# C: the four dragons guarding the storerooms.
_DRAGONS = ((47, 5), (47, 6), (47, 10), (47, 11))

# C: the moat crowd (the eels + the sharks).
_EELS = ((5, 7), (5, 9), (57, 7), (57, 9))
_SHARKS = ((5, 0), (5, 16), (57, 0), (57, 16))

# C: the throne room's court -- monster[10] / [1] / [2] / ... (the
# 1-based reads; the court's 27 pinned squares, in the Lua's order).
_COURT = (
    (10, 27, 5),
    (1, 30, 5),
    (2, 33, 5),
    (3, 36, 5),
    (4, 28, 6),
    (5, 31, 6),
    (6, 34, 6),
    (7, 37, 6),
    (8, 27, 7),
    (9, 30, 7),
    (10, 33, 7),
    (1, 36, 7),
    (2, 28, 8),
    (3, 31, 8),
    (4, 34, 8),
    (5, 27, 9),
    (6, 30, 9),
    (7, 33, 9),
    (8, 36, 9),
    (9, 28, 10),
    (10, 31, 10),
    (1, 34, 10),
    (2, 37, 10),
    (3, 27, 11),
    (4, 30, 11),
    (5, 33, 11),
    (6, 36, 11),
)


@register("castle")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/castle.lua."""
    # C: des.level_init({ style="mazegrid", bg ="-" }) -- the phase-9
    # gap (the port's level_init raises on mazegrid); the level runs on
    # the all-STONE slate the caller supplies (the minetn-6 shape).
    D.level_flags(des, "mazelevel", "noteleport", "noflipy")

    D.map_(des, _MAP)

    # Random registers initialisation
    objects = list(_OBJECTS)
    des.rng.shuffle(objects)
    monsters = list(_MONSTERS)
    des.rng.shuffle(monsters)

    place = Selection(des.map.width, des.map.height)
    for x, y in _PLACE:
        ax, ay = cvt_to_abscoord(des.frame, x, y)
        place.set(ax, ay)

    # C: des.teleport_region({region={01,00,10,20}, region_islev=1,
    # exclude={1,1,61,15}, dir="down"}) -- the region is LEVEL
    # coordinates; the exclude converts through get_location (+9,+3).
    D.teleport_region(
        des,
        region=(1, 0, 10, 20),
        region_islev=1,
        exclude=(10, 4, 70, 18),
        dir="down",
    )
    D.teleport_region(
        des,
        region=(69, 0, 79, 20),
        region_islev=1,
        exclude=(10, 4, 70, 18),
        dir="up",
    )
    # C: des.levregion({region={01,00,10,20}, region_islev=1,
    # exclude={0,0,62,16}, type="stair-up"}) -- same shape.
    D.levregion(
        des,
        region=(1, 0, 10, 20),
        region_islev=1,
        exclude=(9, 3, 71, 19),
        type="stair-up",
    )
    D.feature(des, type="fountain", x=10, y=8)

    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)

    # The drawbridge (the row's new machinery)
    D.drawbridge(des, dir="east", state="closed", x=5, y=8)

    # Storeroom number 1..4
    for objidx, x0, y0, width, y1 in _ROOMS:
        for x in range(x0, x0 + width):
            for y in (y0, y1):
                D.object_(des, class_=objects[objidx], x=x, y=y)

    # THE WAND OF WISHING in 1 of the 4 towers
    loc = _rel(des, place.rndcoord(des.rng, removeit=True))

    def _chest_contents(_o):
        D.object_(des, id="wishing")
        D.object_(des, id="potion of gain level")

    D.object_(
        des,
        id="chest",
        trapped=0,
        locked=1,
        coord=loc,
        contents=_chest_contents,
    )
    # Prevent monsters from eating it.  (@'s never eat objects)
    D.engraving(des, coord=loc, type="burn", text="Elbereth")
    D.object_(des, id="scroll of scare monster", coord=loc, buc="cursed")
    # The treasure of the lord
    D.object_(des, id="chest", x=37, y=8)

    # Traps
    for x, y in _TRAPS:
        D.trap(des, type="trap door", x=x, y=y)

    # Soldiers guarding the entry hall
    for x, y in _HALL_SOLDIERS:
        D.monster(des, id="soldier", x=x, y=y)
    D.monster(des, id="lieutenant", x=9, y=8)

    # Soldiers guarding the towers
    for x, y in _TOWER_SOLDIERS:
        D.monster(des, id="soldier", x=x, y=y)

    # The four dragons that are guarding the storerooms
    for x, y in _DRAGONS:
        D.monster(des, id="D", x=x, y=y)

    # Sea monsters in the moat
    for x, y in _EELS:
        D.monster(des, id="giant eel", x=x, y=y)
    for x, y in _SHARKS:
        D.monster(des, id="shark", x=x, y=y)

    # The throne room and the court monsters
    for monidx, x, y in _COURT:
        D.monster(des, id=monsters[monidx - 1], x=x, y=y)

    # MazeWalks
    # SKIP: sp_lev.c 5779-5879 — needs mazewalk — des.mazewalk(00,10,"west")
    # SKIP: sp_lev.c 5779-5879 — needs mazewalk — des.mazewalk(62,06,"east")

    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 62, 16))

    # Subrooms:
    #   Entire castle area
    D.region(des, _area(des, 0, 0, 62, 16), "unlit")
    #   Courtyards
    D.region(des, _area(des, 0, 5, 5, 11), "lit")
    D.region(des, _area(des, 57, 5, 62, 11), "lit")
    #   Throne room
    D.region(des, region=(27, 5, 37, 11), lit=1, type="throne", filled=2)
    #   Antechamber
    D.region(des, _area(des, 7, 5, 14, 11), "lit")
    #   Storerooms
    D.region(des, _area(des, 39, 5, 45, 6), "lit")
    D.region(des, _area(des, 39, 10, 45, 11), "lit")
    D.region(des, _area(des, 49, 5, 55, 6), "lit")
    D.region(des, _area(des, 49, 10, 55, 11), "lit")
    #   Corners
    D.region(des, _area(des, 2, 2, 6, 3), "lit")
    D.region(des, _area(des, 56, 2, 60, 3), "lit")
    D.region(des, _area(des, 2, 13, 6, 14), "lit")
    D.region(des, _area(des, 56, 13, 60, 14), "lit")
    #   Barracks
    D.region(des, region=(16, 5, 25, 6), lit=1, type="barracks", filled=1)
    D.region(des, region=(16, 10, 25, 11), lit=1, type="barracks", filled=1)
    #   Hallways
    D.region(des, _area(des, 8, 3, 54, 3), "unlit")
    D.region(des, _area(des, 8, 13, 54, 13), "unlit")
    D.region(des, _area(des, 16, 8, 25, 8), "unlit")
    D.region(des, _area(des, 39, 8, 55, 8), "unlit")
    #   Storeroom alcoves
    D.region(des, _area(des, 47, 5, 47, 6), "unlit")
    D.region(des, _area(des, 47, 10, 47, 11), "unlit")


def _rel(des: "Des", pt):
    """C: l_selection_rndcoord's frame subtraction (nhlsel.c 413-421)
    -- the absolute pick becomes the fragment-relative coordinate the
    des layer's coord= arms add back."""
    if pt is None:
        return None
    return cvt_to_relcoord(des.frame, pt[0], pt[1])


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
