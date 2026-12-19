"""``dat/knox.lua`` hand-ported (PLAN-SPLEV.md §6 row 9, option D).

Croesus's Fort Knox level -- the solidfill shell plus the 76x20
fragment, the whole-fragment non_diggable wall, the portal arrival
point (a branch levregion), the two teleport regions (up / down near
the portal), the throne room (Croesus on the throne, the two 50%
secret-door / throne-row variants), the treasure vault (the
``treasure_spot`` iterate callback: gold + a 1/4 spiked-pit / land-mine
trap), the four corner-tower light regions, the treasure zoo (the
irregular lit room), the arrival chamber (``arrival_room``) + the two
unlit wall strips, the barracks, the eleven doors, the soldier /
lieutenant guards, the stone giant, the four 'D' dragons, the four
moat eels, and the twelve corner-room gems.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the Wave-164 byte-exact probe); the string form CENTRES it:
    xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the Wave-158
    odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 1 -> ODD, no
    bump; 1 + 20 = 21 <= ROWNO so the overflow arm does NOT fire (the
    "ysize == ROWNO -> start at 0" arm needs ysize == 21, not 20).
    The final origin is (3, 1) -- the medusa-1 shape -- MEASURED, not
    derived (the Wave-161 rule), and the pin reads it back.  Every Lua
    coordinate is FRAGMENT-RELATIVE (C's get_location adds gx.xstart /
    gy.ystart).

  - ``des.level_init({style="solidfill", fg=" "})`` IS ported (the
    Wave-156 arm): the level starts from the all-STONE slate the caller
    supplies and the fill carves the playable area (C's lvlfill_solid
    walk from x = 2, so column 1 keeps its STONE and the fragment
    overwrites the rest).

  - ``percent(50)`` (nhlib.lua 43-45) is ``rng.randint(0, 99) <
    threshold`` (the medusa-1 ``_percent`` shape; the boundary-preset
    rule, Waves 156/157).  The two gates are C's: the throne variant
    (Croesus at (43,10) vs (43,09) + the two terrain rewrites) and the
    entry secret door (the (47,09)/(47,10) terrain writes -- the '|' at
    (47,10) is ALREADY the fragment's wall, so only the SDOOR at
    (47,09) is observable; C rewrites both).

  - ``treasury:iterate(treasure_spot)`` -- C's selection_iterate walks
    x outer / y inner over the isok squares (the whole 15x4 rectangle
    is floor); the port's ``Selection.iterate`` yields the ABSOLUTE
    points and C's callback is FRAGMENT-RELATIVE (C converts the
    absolute pick back through cvt_to_relcoord before the des.gold /
    des.trap calls -- the castle _rel lesson); the callback runs per
    square, C's draw order kept: gold 600 + math.random(0, 300) (the
    Lua shim's nh.random(0, 301) -> ``rng.randint(0, 300)``), then the
    1/4 trap (math.random(0,2) == 0, then math.random(0,2) == 0 ->
    spiked pit else land mine -> ``rng.rn2(3) == 0``).  mkgold STACKS
    onto an existing pile (C: mkobj.c mkgold), so one square hit twice
    would merge -- no square is hit twice.

  - ``des.monster("Croesus", x=43, y=09/10, peaceful = 0)`` resolves
    through name_to_monplus (PM_CROESUS, exact match); ``peaceful=0``
    is C's explicit hostile write (create_monster's 2127-2131 arm).
    The throne room (type="throne") is stocked by C's own
    ``fill_special_room`` tail (``fill_zoo``'s COURT arm) AFTER the
    program: C's maze-level IS_THRONE scan (mkroom.c 290-295) finds no
    pre-placed throne (the Lua never writes one), so
    ``mk_zoo_thronemon`` plants a SECOND monarch next to Croesus -- a
    faithful post-build outcome, NOT a program output; the throne-room
    pins read the PROGRAM-ONLY shape.

  - The irregular rooms (the zoo ``region={03,10,07,13},
    irregular=1`` and the barracks ``{62,03,71,04}, irregular=1``)
    flood through C's ``flood_fill_rm`` (mkmap.c 153: fg_typ = the
    seed square's terrain, the roomno guard makes the flood idempotent
    per room, the anyroom wall ring is marked edge) -- the port's
    ``region`` irregular arm is the same call.  The zoo's flood stays
    inside its chamber: the (08,10) corridor's '.' is walled off from
    the zoo interior by the (08,11) door square.

  - ``des.monster("D", ...)`` is the 1-char CLASS glyph form (the
    Wave-163 arm: class = the glyph, id NON_PM -> mkclass over
    S_DRAGON); the port's ``monster`` treats a 1-char ``id`` as
    ``class_`` the same way.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/knox.lua's map fragment -- 76 wide, 20 tall (the string form,
# centred).  NO leading newline (the Wave-156 rule).
_MAP = """----------------------------------------------------------------------------
| |........|...............................................................|
| |........|.................................................------------..|
| --S----S--.................................................|..........|..|
|   #   |........}}}}}}}....................}}}}}}}..........|..........|..|
|   #   |........}-----}....................}-----}..........--+--+--...|..|
|   # ---........}|...|}}}}}}}}}}}}}}}}}}}}}}|...|}.................|...|..|
|   # |..........}---S------------------------S---}.................|...|..|
|   # |..........}}}|...............|..........|}}}.................+...|..|
| --S----..........}|...............S..........|}...................|...|..|
| |.....|..........}|...............|......\\...S}...................|...|..|
| |.....+........}}}|...............|..........|}}}.................+...|..|
| |.....|........}---S------------------------S---}.................|...|..|
| |.....|........}|...|}}}}}}}}}}}}}}}}}}}}}}|...|}.................|...|..|
| |..-S----......}-----}....................}-----}..........--+--+--...|..|
| |..|....|......}}}}}}}....................}}}}}}}..........|..........|..|
| |..|....|..................................................|..........|..|
| -----------................................................------------..|
|           |..............................................................|
----------------------------------------------------------------------------
"""

# C: the eleven ``des.door`` calls, in the Lua's order.
_DOORS = (
    ("closed", 6, 14),
    ("closed", 9, 3),
    ("open", 63, 5),
    ("open", 66, 5),
    ("open", 68, 8),
    ("locked", 8, 11),
    ("open", 68, 11),
    ("closed", 63, 14),
    ("closed", 66, 14),
    ("closed", 4, 3),
    ("closed", 4, 9),
)

# C: the soldiers guarding the fort.
_SOLDIERS = (
    (12, 14),
    (12, 13),
    (11, 10),
    (13, 2),
    (14, 3),
    (20, 2),
    (30, 2),
    (40, 2),
    (30, 16),
    (32, 16),
    (40, 16),
    (54, 16),
    (54, 14),
    (54, 13),
    (57, 10),
    (57, 9),
)

# C: the four dragons guarding the fort.
_DRAGONS = ((18, 9), (49, 10), (33, 5), (33, 14))

# C: the eels in the moat.
_EELS = ((17, 8), (17, 11), (48, 8), (48, 11))

# C: the corner rooms' treasures -- the twelve gem piles.
_GEMS = (
    ("diamond", 19, 6),
    ("diamond", 20, 6),
    ("diamond", 21, 6),
    ("emerald", 19, 13),
    ("emerald", 20, 13),
    ("emerald", 21, 13),
    ("ruby", 46, 6),
    ("ruby", 47, 6),
    ("ruby", 48, 6),
    ("amethyst", 46, 13),
    ("amethyst", 47, 13),
    ("amethyst", 48, 13),
)


@register("knox")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/knox.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport")
    # Fort's entry is via a secret door rather than a drawbridge;
    # the moat must be manually circumvented.
    D.map_(des, _MAP)

    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 19))

    # Portal arrival point
    D.levregion(des, region=(8, 16, 8, 16), type="branch")
    # accessible via ^V in wizard mode; arrive near the portal
    D.teleport_region(des, region=(6, 15, 9, 16), dir="up")
    D.teleport_region(des, region=(6, 15, 9, 16), dir="down")

    # Throne room, with Croesus on the throne
    D.region(des, region=(37, 8, 46, 11), lit=1, type="throne", filled=1)
    # 50% chance each to move throne and/or fort's entry secret door up one row
    if _percent(des, 50):
        D.monster(des, id="Croesus", x=43, y=10, peaceful=0)
    else:
        D.monster(des, id="Croesus", x=43, y=9, peaceful=0)
        D.terrain(des, 43, 9, "\\")
        D.terrain(des, 43, 10, ".")
    if _percent(des, 50):
        D.terrain(des, 47, 9, "S")
        D.terrain(des, 47, 10, "|")

    # The Vault
    def _treasure_spot(x: int, y: int) -> None:
        D.gold(des, x=x, y=y, amount=600 + des.rng.randint(0, 300))
        if des.rng.rn2(3) == 0:  # C: math.random(0,2) == 0
            if des.rng.rn2(3) == 0:
                D.trap(des, type="spiked pit", x=x, y=y)
            else:
                D.trap(des, type="land mine", x=x, y=y)

    D.region(des, region=(21, 8, 35, 11), lit=1, type="ordinary")
    treasury = _area(des, 21, 8, 35, 11)
    for tx, ty in treasury.iterate():
        # C: treasure_spot(x,y) is a FRAGMENT-RELATIVE callback (C's
        # selection_iterate hands C's absolute coordinates back to the
        # Lua, and des.gold's x,y arm converts them again -- the
        # castle _rel shape: convert the absolute pick BACK before the
        # relative des call).
        rx, ry = cvt_to_relcoord(des.frame, tx, ty)
        _treasure_spot(rx, ry)

    # Vault entrance also varies
    if _percent(des, 50):
        D.terrain(des, 36, 9, "|")
        D.terrain(des, 36, 10, "S")

    # Corner towers
    D.region(des, _area(des, 19, 6, 21, 6), "lit")
    D.region(des, _area(des, 46, 6, 48, 6), "lit")
    D.region(des, _area(des, 19, 13, 21, 13), "lit")
    D.region(des, _area(des, 46, 13, 48, 13), "lit")

    # A welcoming committee
    D.region(des, region=(3, 10, 7, 13), lit=1, type="zoo", filled=1, irregular=True)
    # arrival chamber; needs to be a real room to control migrating
    # monsters, and `unfilled' is a kludge to force an ordinary room
    # to remain a room
    D.region(des, region=(6, 15, 9, 16), lit=0, type="ordinary", arrival_room=True)

    # Force left and top walls of the arrival chamber to be unlit in
    # order to hide the candle-lighting quirk (the Lua's long comment).
    D.region(des, _area(des, 5, 14, 5, 17), "unlit")
    D.region(des, _area(des, 5, 14, 9, 14), "unlit")

    # Barracks
    D.region(
        des, region=(62, 3, 71, 4), lit=1, type="barracks", filled=1, irregular=True
    )

    # Doors
    for state, x, y in _DOORS:
        D.door(des, state=state, x=x, y=y)

    # Soldiers guarding the fort
    for x, y in _SOLDIERS:
        D.monster(des, id="soldier", x=x, y=y)
    D.monster(des, id="lieutenant", x=15, y=8)

    # Possible source of a boulder
    D.monster(des, id="stone giant", x=3, y=1)

    # Four dragons guarding each side
    for x, y in _DRAGONS:
        D.monster(des, id="D", x=x, y=y)

    # Eels in the moat
    for x, y in _EELS:
        D.monster(des, id="giant eel", x=x, y=y)

    # The corner rooms' treasures
    for oid, x, y in _GEMS:
        D.object_(des, id=oid, x=x, y=y)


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
