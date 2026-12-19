"""``dat/Mon-loca.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Monk's quest LOCATE level: the double-``level_init`` mines shell,
the 76x21 fragment, the lit whole-fragment area, the up / down stairs,
the whole-fragment non_diggable wall, the fifteen random objects, the
spinach tin (quantity 2, blessed) on the negated mapchar-filtered
selection with its Elbereth engraving, the six random traps, and the
twenty-three-strong earth elemental / xorn crowd.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (solidfill fg=" " first,
    then mines fg="L" bg="." smoothed=false joined=false lit=0
    walled=false -- the Wave-172 double-init lesson).  C runs both
    (lspo_level_init 3846-3885 just re-fills); the SECOND (mines) is
    the observable shape, so the port DROPS the first solidfill call
    with a note -- the named divergence.

  - The fragment is 76 wide, 21 tall (MEASURED against the dat file --
    the probe; the Lua's [[...]] leading newline is dropped -- the
    Wave-156 rule).  No row is padded (the longest row is 75 columns).
    The string form CENTRES it: xstart = 2 + ((78 - 2 - 76) // 2) = 2
    -> EVEN -> the Wave-158 odd-bump -> 3; ystart = 2 + ((20 - 2 - 21)
    // 2) = 2 + (-3 // 2) = 2 + (-1) = 1 (PYTHON FLOOR DIVISION of a
    negative -- 1 is ODD, no bump; the Wave-167 lesson).  The hand
    derivation says (3, 1); the MEASURED origin is (3, 0) (the probe --
    the ystart clamping arm runs after the bump).  Every Lua
    coordinate is FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Mon-loca``); the
    module name drops the hyphen (the soko rule): monloca.

  - ``selection.negate():filter_mapchar('.')``: C's l_selection_not
    NO-ARG arm (nhlsel.c 260-268) -- a NEW whole-map selection with
    ``selection_clear(sel, 1)`` (selvar.c 47-62), NOT a flip of an
    existing selection; the port's ``_negated`` is ``clear(1)`` (the
    Wave-174 correction: the first port flipped a filled selection to
    EMPTY).  The filter keeps the '.' (ROOM) squares and draws NOTHING.
    ``:rndcoord(0)`` is the METHOD form but its removeit flag reads
    FALSE (the flag is the ARG, not the method -- Wave 171's
    correction: only a truthy arg 2 removes).  The pick is ABSOLUTE:
    convert back through ``cvt_to_relcoord`` before the relative
    ``coord=`` des calls (the tin + its engraving share the square).
    The seeded pick (1,18) falls OUTSIDE the fragment (xstart 3), so
    its relative pair (-2,18) carries a negative x -- C's
    get_location (1225-1256) reads that as the RANDOM-location arm and
    the faithful landing is the map corner (78,20) (MEASURED).

  - The tin's ``montype="spinach"`` (the corpusenm arm, C create_object
    3668-3731) and ``quantity=2`` / ``buc="blessed"`` are the port's
    existing arms -- no new machinery.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from ..types import TerrainType
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Mon-loca.lua's map fragment -- 76 wide, 21 tall, no padding.
_MAP_ROWS = (
    "             ----------------------------------------------------   --------",
    "           ---.................................................-    --.....|",
    "         ---...--------........------........................---     ---...|",
    "       ---.....-      --.......-    ----..................----         --.--",
    "     ---.....----      ---------       --..................--         --..|",
    "   ---...-----                       ----.----.....----.....---      --..||",
    "----..----                       -----..---  |...---  |.......---   --...|",
    "|...---                       ----....---    |.---    |.........-- --...||",
    "|...-                      ----.....---     ----      |..........---....|",
    "|...----                ----......---       |         |...|.......-....||",
    "|......-----          ---.........-         |     -----...|............|",
    "|..........-----   ----...........---       -------......||...........||",
    "|..............-----................---     |............|||..........|",
    "|-S----...............................---   |...........|| |.........||",
    "|.....|..............------.............-----..........||  ||........|",
    "|.....|.............--    ---.........................||    |.......||",
    "|.....|.............-       ---.....................--|     ||......|",
    "|---S--------.......----      --.................----        |.....||",
    "|...........|..........--------..............-----           ||....|",
    "|...........|............................-----                |....|",
    "------------------------------------------                    ------",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

_OBJECTS = 15
_RANDOM_TRAPS = 6

# C: the twenty-three monster rows, in the Lua's order: fourteen earth
# elementals, then nine xorns.
_EARTH_ELEMENTALS = 14
_XORNS = 9


@register("Mon-loca")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Mon-loca.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls; the second (mines) is
    # the observable shape and overwrites this fill, so the port drops
    # it (the named divergence, the Wave-172 double-init lesson).
    D.level_flags(des, "mazelevel")
    # The mines init (the file's second level_init).
    D.level_init(
        des,
        style="mines",
        fg="L",
        bg=".",
        smoothed=False,
        joined=False,
        lit=0,
        walled=False,
    )

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 75, 20), "lit")
    # Stairs
    D.stair(des, dir="up")
    D.stair(des, dir="down")
    # Non diggable walls
    D.non_diggable(des, _area(des, 0, 0, 75, 20))
    # Objects
    for _ in range(_OBJECTS):
        D.object_(des)
    # since vegetarian monks shouldn't eat giant corpses, give a chance
    # for Str boost that isn't throttled by exercise restrictions; make
    # a modest effort (Elbereth only) to prevent xorns from eating the
    # tins
    tinplace = _negated(des).filter_mapchar(des.map, TerrainType.ROOM)
    tinloc = tinplace.rndcoord(des.rng, removeit=False)
    rel = (
        cvt_to_relcoord(des.frame, tinloc[0], tinloc[1])
        if tinloc is not None
        else (-1, -1)
    )
    D.object_(
        des,
        id="tin",
        coord=rel,
        quantity=2,
        buc="blessed",
        montype="spinach",
    )
    D.engraving(des, coord=rel, type="burn", text="Elbereth")
    # Random traps
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    for _ in range(_EARTH_ELEMENTALS):
        D.monster(des, id="earth elemental")
    for _ in range(_XORNS):
        D.monster(des, id="xorn")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)


def _negated(des: "Des") -> Selection:
    """C: ``selection.negate()`` with NO argument -- l_selection_not's
    argc==0 arm (nhlsel.c 260-268) pushes a NEW selection and runs
    ``selection_clear(sel, 1)`` (selvar.c 47-62): a WHOLE-MAP filled
    selection.  It is NOT a flip of an existing selection (the port's
    ``Selection.negate`` flips a clone's points, which is C's argc>0
    arm); the no-arg form is just ``clear(1)``."""
    sel = Selection(des.map.width, des.map.height)
    sel.clear(1)
    return sel
