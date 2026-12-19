"""``dat/valley.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, option D).

The Valley of the Dead (Moloch's approach): the solidfill shell plus
the 76x19 fragment, the three percent(50) path-unpredictability gates,
the Moloch shrine temple region, the three irregular unlit morgue
regions, the down stair, the branch levregion + the teleport region,
the three locked doors, the Moloch altar, the whole-fragment
non_diggable wall, the twenty-two role corpses, the random weapons /
armor, the random loot, the (not so) random traps, and the undead
crowd.

Lua -> Python notes:

  - The fragment is 76 wide, 20 tall (MEASURED against the dat file --
    the Wave-167 byte-exact probe; the Lua's [[...]] leading newline
    is dropped -- the Wave-156 rule, the knox shape); the string form
    CENTRES it: xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> the
    Wave-158 odd-bump -> 3; ystart = 2 + ((20 - 2 - 20) // 2) = 2 +
    (-1) = 1 (PYTHON FLOOR DIVISION of a negative -- 1 is ODD, no
    bump; the PORT's y_maze_max is 20).  The final origin is (3, 1) --
    MEASURED, not derived (the knox / medusa-1 shape).  Every Lua
    coordinate is FRAGMENT-RELATIVE (C's get_location adds
    gx.xstart / gy.ystart).

  - ``des.level_flags("mazelevel", "noteleport", "hardfloor", "nommap",
    "temperate")``: the five flags are all LIVE (lspo_level_flags
    3768-3841; the port's level_flags carries them -- temperate writes
    Map.flags.temperature = 0).

  - The three ``percent(50)`` path gates (nhlib.lua 43-45) are
    ``rng.randint(0, 99) < 50`` (the knox ``_percent`` shape; the
    boundary-preset rule).  Their ``des.terrain(selection.line(...),
    ch)`` calls take an ABSOLUTE selection (C's selection.line runs
    both corners through get_location_coord, nhlsel.c 508-527) -- the
    ``_line`` adapter converts them through the frame.  The single-
    square ``des.terrain({x=, y=, typ=})`` arms are the table form.

  - The twenty-two ``des.object({id="corpse", montype=<role>})`` rows
    are C's own list (the port's minetn-1 corpse shape: id "corpse",
    montype the role name).

  - The undead crowd's 1-char ids ("L", "V", "Z", "M") are the CLASS
    glyph form (the Wave-163 arm: class_ = the glyph, id NON_PM ->
    mkclass over the class).

  - Moloch's altar is ``type="shrine"`` with ``align="noalign"``:
    create_altar's shrine half (priestini) is the standing named skip
    (the des.py altar site -- no croom temple status), so the altar
    terrain + the AM_NONE mask are the whole observable.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/valley.lua's map fragment -- 76 wide, 19 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """----------------------------------------------------------------------------
|...S.|..|.....|  |.....-|      |................|   |...............| |...|
|---|.|.--.---.|  |......--- ----..........-----.-----....---........---.-.|
|   |.|.|..| |.| --........| |.............|   |.......---| |-...........--|
|   |...S..| |.| |.......-----.......------|   |--------..---......------- |
|----------- |.| |-......| |....|...-- |...-----................----       |
|.....S....---.| |.......| |....|...|  |..............-----------          |
|.....|.|......| |.....--- |......---  |....---.......|                    |
|.....|.|------| |....--   --....-- |-------- ----....---------------      |
|.....|--......---BBB-|     |...--  |.......|    |..................|      |
|..........||........-|    --...|   |.......|    |...||.............|      |
|.....|...-||-........------....|   |.......---- |...||.............--     |
|.....|--......---...........--------..........| |.......---------...--    |
|.....| |------| |--.......--|   |..B......----- -----....| |.|  |....---  |
|.....| |......--| ------..| |----..B......|       |.--------.-- |-.....---|
|------ |........|  |.|....| |.....----BBBB---------...........---.........|
|       |........|  |...|..| |.....|  |-.............--------...........---|
|       --.....-----------.| |....-----.....----------     |.........----  |
|        |..|..B...........| |.|..........|.|              |.|........|    |
----------------------------------------------------------------------------
"""

# C: the twenty-two role corpses, in the Lua's order.
_CORPSES = (
    "archeologist",
    "archeologist",
    "barbarian",
    "barbarian",
    "caveman",
    "cavewoman",
    "healer",
    "healer",
    "knight",
    "knight",
    "ranger",
    "ranger",
    "rogue",
    "rogue",
    "samurai",
    "samurai",
    "tourist",
    "tourist",
    "valkyrie",
    "valkyrie",
    "wizard",
    "wizard",
)

# C: the random weapons / armor ("[" x4, ")" x4) + the random loot
# (ruby, "*" x2, "!" x3, "?" x3, "/" x2, "=" x2, "+" x2, "(" x3), in
# the Lua's order.
_LOOT = (
    "[",
    "[",
    "[",
    "[",
    ")",
    ")",
    ")",
    ")",
    "ruby",
    "*",
    "*",
    "!",
    "!",
    "!",
    "?",
    "?",
    "?",
    "/",
    "/",
    "=",
    "=",
    "+",
    "+",
    "(",
    "(",
    "(",
)

# C: the (not so) random traps, in the Lua's order (the three pinned
# spiked pits / sleep gas / board / darts, then the five random draws).
_TRAPS = (
    ("spiked pit", 5, 2),
    ("spiked pit", 14, 5),
    ("sleep gas", 3, 1),
    ("board", 21, 12),
    ("board", None, None),
    ("dart", 60, 1),
    ("dart", 26, 17),
    ("anti magic", None, None),
    ("anti magic", None, None),
    ("magic", None, None),
    ("magic", None, None),
)

# C: the undead crowd, in the Lua's order (6 ghosts, 3 vampire bats,
# the lich, the "V" / "Z" / "M" class rows).
_GHOSTS = 6
_VAMPIRE_BATS = 3
_CLASS_ROWS = ("L", "V", "V", "V", "Z", "Z", "Z", "Z", "M", "M", "M", "M")


@register("valley")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/valley.lua."""
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noteleport", "hardfloor", "nommap", "temperate")
    D.map_(des, _MAP)

    # Make the path somewhat unpredictable
    # If you get "lucky", you may have to go through all three graveyards.
    if _percent(des, 50):
        D.terrain(des, _line(des, 50, 8, 53, 8), "-")
        D.terrain(des, _line(des, 40, 8, 43, 8), "B")
    if _percent(des, 50):
        D.terrain(des, 27, 12, "|")
        D.terrain(des, _line(des, 27, 3, 29, 3), "B")
        D.terrain(des, 28, 2, "-")
    if _percent(des, 50):
        D.terrain(des, _line(des, 16, 10, 16, 11), "|")
        D.terrain(des, _line(des, 9, 13, 14, 13), "B")

    # Dungeon Description
    # The shrine to Moloch.
    D.region(des, region=(1, 6, 5, 14), lit=1, type="temple", filled=2)
    # The Morgues
    D.region(des, region=(19, 1, 24, 8), lit=0, type="morgue", filled=1, irregular=True)
    D.region(
        des, region=(9, 14, 16, 18), lit=0, type="morgue", filled=1, irregular=True
    )
    D.region(
        des, region=(37, 9, 43, 14), lit=0, type="morgue", filled=1, irregular=True
    )
    # Stairs
    D.stair(des, dir="down", x=1, y=1)
    # Branch location
    D.levregion(des, type="branch", region=(66, 17, 66, 17))
    D.teleport_region(des, region=(58, 9, 72, 18), dir="down")

    # Secret Doors
    D.door(des, state="locked", x=4, y=1)
    D.door(des, state="locked", x=8, y=4)
    D.door(des, state="locked", x=6, y=6)

    # The altar of Moloch.
    D.altar(des, x=3, y=10, align="noalign", type="shrine")

    # Non diggable walls - everywhere!
    D.non_diggable(des, _area(des, 0, 0, 75, 19))

    # Objects
    # **LOTS** of dead bodies (all human).
    # note: no priest(esse)s or monks - maybe Moloch has a *special*
    #       fate reserved for members of *those* classes.
    for role in _CORPSES:
        D.object_(des, id="corpse", montype=role)

    # Some random weapons and armor.
    # Some random loot.
    for ident in _LOOT:
        D.object_(des, id=ident)

    # (Not so) Random traps.
    for ttype, x, y in _TRAPS:
        if x is None:
            D.trap(des, type=ttype)
        else:
            D.trap(des, type=ttype, x=x, y=y)

    # Random monsters.
    # The ghosts.
    for _ in range(_GHOSTS):
        D.monster(des, id="ghost")
    # Add a few bats for atmosphere.
    for _ in range(_VAMPIRE_BATS):
        D.monster(des, id="vampire bat")
    # And a lich for good measure.
    # Some undead nasties for good measure
    for cls in _CLASS_ROWS:
        D.monster(des, id=cls)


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


def _line(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.line(x1,y1,x2,y2) -- both corners through
    get_location_coord (nhlsel.c 508-527); the port's Selection.line is
    absolute (the minetn-5 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).line(ax1, ay1, ax2, ay2)
