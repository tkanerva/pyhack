"""``dat/Ran-strt.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Ranger's quest START level: the DOUBLE ``level_init`` (the first
solidfill, the second -- mines -- IS the observable shape; both run
-- the Wave-185 fix) + the ``chance=5`` forest ``replace_terrain``
scatter, the
76x21 fragment (the besieged forest clearing; the ``halign="left",
valign="center"`` TABLE form -- the file's own quirk, C's 6204-6205 /
6224-6234 arms), the lit whole-fragment area, the branch levregion
(``region_islev=1``), the down stair, the Orion (leather armor spe 4 +
yumi spe 4 + the ``quantity=50`` arrows) with his treasure CHEST, the
eight positional hunter guards, the whole-fragment non_diggable wall,
the two pinned arrow traps + the pinned pit trap + the three TYPED
random-location traps (``spiked pit`` + two ``bear``) and the siege:
the sleeping minotaur, the eighteen positional
``peaceful=0`` forest centaurs, the six random ``peaceful=0`` plains
centaurs + the two ``peaceful=0`` scorpions.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2).
    The port runs the call too (the Wave-185 fix); the SECOND (mines)
    is the observable shape and overwrites the first fill.

  - The fragment is 76 wide, 21 tall (MEASURED against the dat file --
    the byte comparison; the Lua's [[...]] leading newline is dropped
    -- the Wave-156 rule; every row is padded to 76 columns in the dat
    itself, the port re-pads with ljust).  The TABLE form places it:
    halign="left" -> SPLEV_LEFT, and ``splev_init_present`` IS TRUE
    (the first solidfill init ran -- C 3862; the port's map_ reads its
    own init_present, set by the mines init), so gx.xstart = 1 (the
    odd-bump does nothing -- 1 is ODD); valign="center" -> ystart = 2
    + ((18 - 2 - 21) // 2) = -1 (PYTHON FLOOR DIVISION of the
    negative) -> ODD -> no bump, and the y-start OVERFLOW arm (C
    6237-6248) moves it +2 -> 1.  The port's MEASURED frame is
    (3,0) size (76,21) -- the port's table arm and C's differ by one
    on both axes; the fragment's last column lands on the map's
    border column.  Every Lua coordinate is FRAGMENT-RELATIVE (the
    pin arithmetic derives from the MEASURED frame -- the
    Wave-167 rule).

  - The ``replace_terrain`` row runs BEFORE the fragment: its region
    corners go through get_location (ANY_LOC -- the whole map is
    solidfill ".", so every square passes), the walk sets one point
    per square of the 77x20 rect and EVERY square rolls ``rn2(100) <
    5`` -> TREE (chance=5, the forest).  The fragment write follows
    and overwrites its own rectangle -- and the fragment rect (76x21
    at (3,0)) COVERS the scatter's whole walk rect, so NO TREE square
    survives (MEASURED: the level carries zero trees; C's own order
    leaves the same nothing -- the MASKED fact, the Wave-178 "P"-ring
    lesson; the rng draws still run and the pins keep them).

  - The branch levregion carries ``region_islev=1`` -- its corners are
    LEVEL coordinates (C's l_get_lregion 5437-5445 skips the frame
    conversion; the Wave-176 lesson) -- passed verbatim.

  - Orion (PM_ORION) is OUTSIDE the port's player-type raise range
    (archeologist..wizard -- des.py 2613), so the quest leader goes
    through plain ``des.monster`` with the ``inventory=`` callback
    (the Wave-168 lesson).  His ``ya`` row's ``quantity = 50`` is a
    literal.  The ``hunter`` guards (PM_HUNTER) are outside the range
    too: plain makemon rows (no mk_mplayer).

  - Every ``peaceful=0`` row keeps the dat's explicit field (C's table
    form: an explicit peaceful overrides makemon's default and re-runs
    set_malign -- sp_lev.c 2127-2131, the Wave-169 lesson).  The
    centaur / scorpion species are always-hostile, so the mutation is
    expected to be masked (the Wave-171 / 177 lesson).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Ran-strt.lua's map fragment -- 76 wide, 21 tall, the trailing
# columns all SPACE (C's str_lines_maxlen reads wid 76 -- the longest
# row IS 76).  The rows are kept RSTRIPPED and re-padded with ljust(76)
# (the Arc-goal / Cav-strt shape): no trailing whitespace in the
# source, the wid intact.
_MAP_ROWS = (
    "                                       xx",
    "   ...................................  x",
    "  ..                                 ..",
    " ..  ...............F...............  ..",
    " .  ..             .F.             ..  .",
    " . ..  .............F.............  .. .",
    " . .  ..                         ..  . .",
    " . . ..  .......................  .. ...",
    " . . .  ..                     ..  .",
    " ... . ..  .|..................... ......",
    " FFF . .  ..S..................",
    " ... . ..  .|.................  .... ...",
    " . . .  ..                     ..  . . .",
    " . . ..  .......................  .. . .",
    " . .  ..                         ..  . .",
    " . ..  .............F.............  .. .",
    " .  ..             .F.             ..  .",
    " ..  ...............F...............  ..",
    "  ..                                 ..",
    "   ...................................  x",
    "                                       xx",
)

_MAP = "\n".join(r.ljust(76) for r in _MAP_ROWS) + "\n"

# C: the eight positional hunter guards, in the Lua's order (the
# audience chamber; the positional des.monster("hunter", x, y) form).
_HUNTERS: Tuple[Tuple[int, int], ...] = (
    (19, 9),
    (20, 9),
    (21, 9),
    (19, 10),
    (21, 10),
    (19, 11),
    (20, 11),
    (21, 11),
)

# C: the two pinned arrow traps + the pinned pit trap, in the Lua's
# order (the three TYPED random-coordinate rows follow).
_PINNED_TRAPS: Tuple[Tuple[str, int, int], ...] = (
    ("arrow", 30, 9),
    ("arrow", 30, 10),
    ("pit", 40, 9),
)

# C: the eighteen positional forest-centaur siege rows, in the Lua's
# order (all carry peaceful=0).
_CENTAURS: Tuple[Tuple[int, int], ...] = (
    (19, 3),
    (19, 4),
    (19, 5),
    (21, 3),
    (21, 4),
    (21, 5),
    (1, 9),
    (2, 9),
    (3, 9),
    (1, 11),
    (2, 11),
    (3, 11),
    (19, 15),
    (19, 16),
    (19, 17),
    (21, 15),
    (21, 16),
    (21, 17),
)

# C: des.trap("spiked pit") / des.trap("bear") x2 -- types WITHOUT a
# coordinate (C's random-location arm keeps the type).
_LOOSE_TRAPS: Tuple[str, ...] = ("spiked pit", "bear", "bear")
_PLAINSA_CENTAURS = 6
_SCORPIONS = 2


def _shape(des: "Des") -> None:
    """The map-only prefix (the probe's measurement shape)."""
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=".",
        smoothed=True,
        joined=True,
        lit=1,
        walled=False,
    )
    D.map_(des, _MAP, halign="left", valign="center")


@register("Ran-strt")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Ran-strt.lua."""
    # C: des.level_init({ style = "solidfill", fg = "." });  -- the
    # FIRST of the file's two level_init calls (Wave 185: the port used
    # to drop it; its rn2(2) lit draw is not free).  splev_init_present
    # is set (3862) -- the map's halign="left" arm reads it (6205) --
    # and it is set either way by the mines init below.
    D.level_init(des, style="solidfill", fg=".")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "arboreal")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=".",
        smoothed=True,
        joined=True,
        lit=1,
        walled=False,
    )

    # The forest scatter (BEFORE the fragment -- C's order): every
    # square of the 77x20 rect rolls rn2(100) < 5 -> TREE.
    D.replace_terrain(
        des,
        region=(0, 0, 76, 19),
        fromterrain=".",
        toterrain="T",
        chance=5,
    )

    D.map_(des, _MAP, halign="left", valign="center")

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 40, 20), "lit")
    # Stairs
    D.stair(des, dir="down", x=10, y=10)
    # Portal arrival point; just about anywhere on the right hand side
    # of the map (region_islev=1 -- the corners are LEVEL coordinates,
    # the Wave-176 lesson).
    D.levregion(des, region=(51, 2, 77, 18), region_islev=True, type="branch")

    # Orion
    def _orion_inventory(_mon):
        D.object_(des, id="leather armor", spe=4)
        D.object_(des, id="yumi", spe=4)
        D.object_(des, id="ya", spe=4, quantity=50)

    D.monster(des, id="Orion", coord=(20, 10), inventory=_orion_inventory)
    # The treasure of Orion
    D.object_(des, id="chest", x=20, y=10)
    # Guards for the audience chamber
    for x, y in _HUNTERS:
        D.monster(des, id="hunter", x=x, y=y)
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 40, 20))
    # Traps
    for ttype, x, y in _PINNED_TRAPS:
        D.trap(des, type=ttype, x=x, y=y)
    for ttype in _LOOSE_TRAPS:
        D.trap(des, type=ttype)
    # Monsters on siege duty.
    D.monster(des, id="minotaur", x=33, y=9, peaceful=0, asleep=1)
    for x, y in _CENTAURS:
        D.monster(des, id="forest centaur", x=x, y=y, peaceful=0)
    for _ in range(_PLAINSA_CENTAURS):
        D.monster(des, id="plains centaur", peaceful=0)
    for _ in range(_SCORPIONS):
        D.monster(des, id="scorpion", peaceful=0)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
