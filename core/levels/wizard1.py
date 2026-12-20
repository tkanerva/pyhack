"""``dat/wizard1.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: the top (real) Wizard's tower).

The ``mazegrid`` shell, the 29x13 ``center``/``center`` fragment (the
moat ``}`` ring, the ``x`` see-through column), the ``bounds2``
protected area, the map contents (the three ``region_islev``
levregions + the teleport region, the morgue region with its
SECRET-DOOR contents callback, the ordinary arrival room, the east
mazewalk, the down ladder, the four non_diggable / non_passwall
areas, the Wizard of Yendor (asleep) + the guards, the Book of the
Dead, the kraken / eel / piranha ring, the class rows, four board
traps, four random traps, the loot) and the ``hell_tweaks(protected)``
tail.

Lua -> Python notes:

  - ``des.door({ wall = sdwall[math.random(1, #sdwall)], state =
    "secret" })`` inside the morgue's ``contents`` callback is the
    NO-COORDINATE arm of lspo_door -> create_door (des.py 1132-1141):
    a door somewhere on that wall of the open room.  ``math.random(1,
    #sdwall)`` = the nhlib 2-arg shim ``rn2(3) + 1``
    (``des.rng.randint(1, 3)``).
  - ``des.region({ ..., contents = function() ... end })`` -- the
    port's ``region`` calls ``contents(troom)`` (one argument).
  - ``des.monster({ id = "Wizard of Yendor", x=16, y=05, asleep=1 })``
    -> ``asleep=True`` sets ``mon.sleeping`` (des.py 2674-2675).
  - the ``x`` column of the fragment is MAX_TYPE and is SKIPPED by
    ``map_`` (des.py's ``mptyp >= MAX_TYPE`` continue) -- the frame
    is still 29 wide.
  - ``hell_tweaks(protected)`` is ``core.nhlib.hell_tweaks``;
    ``protected = bounds2.negate() | map_sel``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .. import des as D
from .. import nhlib
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/wizard1.lua's map fragment -- 29 wide, 13 tall (the table
# form, halign="center", valign="center").  NO leading newline.
_MAP = (
    "----------------------------x\n"
    "|.......|..|.........|.....|x\n"
    "|.......S..|.}}}}}}}.|.....|x\n"
    "|..--S--|..|.}}---}}.|---S-|x\n"
    "|..|....|..|.}--.--}.|..|..|x\n"
    "|..|....|..|.}|...|}.|..|..|x\n"
    "|..--------|.}--.--}.|..|..|x\n"
    "|..|.......|.}}---}}.|..|..|x\n"
    "|..S.......|.}}}}}}}.|..|..|x\n"
    "|..|.......|.........|..|..|x\n"
    "|..|.......|-----------S-S-|x\n"
    "|..|.......S...............|x\n"
    "----------------------------x\n"
)

# C: the three-walled sdwall list (sdwall = { "south", "west", "east" }).
_SDWALL = ("south", "west", "east")

# C: the surrounding ring of sea monsters, in the Lua's order.
_SEA = (
    ("kraken", 14, 2),
    ("giant eel", 17, 2),
    ("kraken", 13, 4),
    ("giant eel", 13, 6),
    ("kraken", 19, 4),
    ("giant eel", 19, 6),
    ("kraken", 15, 8),
    ("giant eel", 17, 8),
    ("piranha", 15, 2),
    ("piranha", 19, 8),
)

# C: the random loot (ruby, !, !, ?, ?, +, +, +), in the Lua's order.
_LOOT = ("ruby", "!", "!", "?", "?", "+", "+", "+")

# C: the four board traps + the four random trap types.
_BOARDS = ((16, 4), (16, 6), (15, 5), (17, 5))
_RANDOM_TRAPS = ("spiked pit", "sleep gas", "anti magic", "magic")


@register("wizard1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/wizard1.lua."""
    D.level_init(des, style="mazegrid", bg="-")
    D.level_flags(des, "mazelevel", "noteleport", "hardfloor")

    w, h = des.map.width, des.map.height
    tmpbounds = Selection(w, h).match(des.map, "-")
    bnds = tmpbounds.getbounds()
    ax1, ay1 = cvt_to_abscoord(des.frame, bnds.lx, bnds.ly + 1)
    ax2, ay2 = cvt_to_abscoord(des.frame, bnds.hx - 2, bnds.hy - 1)
    bounds2 = Selection(w, h).area(ax1, ay1, ax2, ay2)

    def _morgue(room: Any) -> None:
        sw = _SDWALL[des.rng.randint(1, len(_SDWALL)) - 1]
        D.door(des, wall=sw, state="secret")

    def _contents(_cw: Any, _ch: Any) -> None:
        D.levregion(
            des,
            type="stair-up",
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 28, 12),
        )
        D.levregion(
            des,
            type="stair-down",
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 28, 12),
        )
        D.levregion(
            des,
            type="branch",
            region=(1, 0, 79, 20),
            region_islev=True,
            exclude=(0, 0, 28, 12),
        )
        D.teleport_region(
            des, region=(1, 0, 79, 20), region_islev=True, exclude=(0, 0, 27, 12)
        )
        D.region(
            des,
            region=(12, 1, 20, 9),
            lit=0,
            type="morgue",
            filled=2,
            contents=_morgue,
        )
        # another region to constrain monster arrival
        D.region(
            des,
            region=(1, 1, 10, 11),
            lit=0,
            type="ordinary",
            arrival_room=True,
        )
        D.mazewalk(des, 28, 5, "east")
        D.ladder(des, dir="down", x=6, y=5)
        # Non diggable walls
        D.non_diggable(des, _area(des, 0, 0, 11, 12))
        D.non_diggable(des, _area(des, 11, 0, 21, 0))
        D.non_diggable(des, _area(des, 11, 10, 27, 12))
        D.non_diggable(des, _area(des, 21, 0, 27, 10))
        # Non passable walls
        D.non_passwall(des, _area(des, 0, 0, 11, 12))
        D.non_passwall(des, _area(des, 11, 0, 21, 0))
        D.non_passwall(des, _area(des, 11, 10, 27, 12))
        D.non_passwall(des, _area(des, 21, 0, 27, 10))
        # The wizard and his guards
        D.monster(des, id="Wizard of Yendor", x=16, y=5, asleep=True)
        D.monster(des, id="hell hound", x=15, y=5)
        D.monster(des, id="vampire lord", x=17, y=5)
        # The local treasure
        D.object_(des, id="Book of the Dead", x=16, y=5)
        # Surrounding terror
        for name, mx, my in _SEA:
            D.monster(des, id=name, x=mx, y=my)
        # Random monsters
        for ident in ("D", "H", "&", "&", "&", "&"):
            D.monster(des, id=ident)
        # And to make things a little harder.
        for bx, by in _BOARDS:
            D.trap(des, type="board", x=bx, y=by)
        # Random traps.
        for ttype in _RANDOM_TRAPS:
            D.trap(des, type=ttype)
        # Some random loot.
        for ident in _LOOT:
            D.object_(des, id=ident)

    map_sel = D.map_(
        des, map=_MAP, halign="center", valign="center", contents=_contents
    )

    protected = bounds2.negate() | map_sel
    nhlib.hell_tweaks(des, protected)


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
