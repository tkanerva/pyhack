"""``dat/Pri-goal.lua`` hand-ported (PLAN-SPLEV.md §6 row 12, option D).

The Priest's quest GOAL level: the double-``level_init`` mines shell
(``fg="L"`` lava / ``lit=0``), the 26x11 fragment (BYTE-IDENTICAL to
Mon-goal's), the unlit area, the pinned up stair, the quest artefact
(the Mitre of Holiness -- a blessed +0 helm strip, ``eroded=-1`` ->
``oerodeproof=1``; the oname standing skip) on one of the two
``math.random``-picked squares, the fourteen random objects, the four
``fire`` traps + two random traps, Nalzok on the picked square, the
sixteen human zombies, the two 'Z' (ZOMBIE) class rows, the nine
wraiths and the closing 'W' (WRAITH) class row.

Lua -> Python notes:

  - The dat file calls des.level_init TWICE (the solidfill first, then
    the mines init -- the upstream "lit field" pattern; the Wave-172
    double-init lesson).  C runs BOTH, and the first is NOT free:
    splev_initlev 2992-2993 resolves its omitted ``lit`` with rn2(2)
    (lspo_level_init 3870 defaults a missing lit to BOOL_RANDOM).  The
    port runs the call too (the Wave-185 fix); the SECOND (mines) is
    the observable shape and overwrites the first fill.

  - The fragment is 26 wide, 11 tall (MEASURED against the dat file --
    byte-identical to Mon-goal's; the Lua's [[...]] leading newline is
    dropped -- the Wave-156 rule).  The string form CENTRES it:
    xstart = 2 + ((78 - 2 - 26) // 2) = 2 + 25 = 27 -> ODD -> no bump;
    ystart = 2 + ((20 - 2 - 11) // 2) = 2 + 3 = 5 -> ODD -> no bump.
    The final origin is (27, 5) -- MEASURED.  Every Lua coordinate is
    FRAGMENT-RELATIVE.

  - The registry key KEEPS the dat stem's case (``Pri-goal``); the
    module name drops the hyphen (the soko rule): prigoal.

  - The ``place = { {14,04},{13,07} }`` + ``math.random(1, #place)``
    pick is 1-BASED: ``randint(1, 2)`` then ``place[idx - 1]``.  The
    unlit region row's litstate_rnd rn2(2) draw comes AFTER the pick
    in C's order, so the pick's absolute square MOVES between seeds
    -- the two-seed guard (the Wave-174 lesson).

  - The Mitre of Holiness's ``eroded=-1`` sets ``oerodeproof=1`` (the
    port's existing ``_create_object`` arm); its personal name (C's
    oname: "The Mitre of Holiness") is the standing named skip -- the
    type / BUC / oerodeproof are the observable.  C's id "helm of
    brilliance" RESOLVES through the port's ``_find_objtype`` name
    walk (MEASURED: otyp 96 -- the row DOES carry its name; an early
    "shuffled appearance" reading was a regex miscount).  C's
    ``mksobj_at(otyp, init=TRUE)`` would have drawn the armour init
    (curse / blessorcurse), but the port's ``not named`` arm skips it
    (the mkobj_at shape the bare des.object rows share) -- a named
    divergence.  Nalzok (PM_NALZOK) is a plain mons[] row (the quest
    nemesis, NOT a player type).  The 'Z' / 'W' one-char ids are the
    CLASS-glyph form: 'Z' is the ZOMBIE class and 'W' the WRAITH class
    in the port's DEFCHARS (the Wave-168 class-glyph lesson -- pin
    through the mlet counts).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/Pri-goal.lua's map fragment -- 26 wide, 11 tall, no padding
# (byte-identical to Mon-goal's).
_MAP_ROWS = (
    "xxxxxx..xxxxxx...xxxxxxxxx",
    "xxxx......xx......xxxxxxxx",
    "xx.xx.............xxxxxxxx",
    "x....................xxxxx",
    "......................xxxx",
    "......................xxxx",
    "xx........................",
    "xxx......................x",
    "xxx................xxxxxxx",
    "xxxx.....x.xx.......xxxxxx",
    "xxxxx...xxxxxx....xxxxxxxx",
)

_MAP = "\n".join(_MAP_ROWS) + "\n"

# C: the two candidate squares of the Lua's ``place`` table (1-based).
_PLACE: Tuple[Tuple[int, int], ...] = ((14, 4), (13, 7))

# C: "helm of brilliance" -- the Mitre of Holiness's base type (the
# port's _find_objtype name walk resolves it: MEASURED otyp 96).
_MITRE_ID = "helm of brilliance"

_RANDOM_OBJECTS = 14
_FIRE_TRAPS = 4
_RANDOM_TRAPS = 2
_HUMAN_ZOMBIES = 16
_ZOMBIE_CLASS_ROWS = 2
_WRAITHS = 8


@register("Pri-goal")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/Pri-goal.lua."""
    # C: des.level_init({ style = "solidfill", fg = " " });  -- the
    # FIRST of the file's two level_init calls.  C's fill is
    # overwritten by the mines init, but the call is NOT free:
    # splev_initlev 2992-2993 resolves the omitted ``lit`` with
    # rn2(2), so C's stream has one draw here.  The port runs
    # the call (the Wave-185 fix).
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel")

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
    idx = des.rng.randint(1, len(_PLACE))  # C: math.random(1, #place)
    picked = _PLACE[idx - 1]
    D.region(des, _area(des, 0, 0, 25, 10), "unlit")
    # Stairs
    D.stair(des, dir="up", x=20, y=5)
    # Objects
    # C's id "helm of brilliance" is the Mitre of Holiness's base
    # type; the port's name walk resolves it (MEASURED otyp 96).
    # C's oname ("The Mitre of Holiness") is the standing named skip;
    # the spe / BUC / oerodeproof are the observable (the spe-0 /
    # blessed pin catches a dropped spe=0 -- the armour init would
    # roll a random one).
    D.object_(
        des,
        id=_MITRE_ID,
        coord=picked,
        buc="blessed",
        spe=0,
        eroded=-1,
        name="The Mitre of Holiness",
    )
    for _ in range(_RANDOM_OBJECTS):
        D.object_(des)
    # Random traps
    for _ in range(_FIRE_TRAPS):
        D.trap(des, type="fire")
    for _ in range(_RANDOM_TRAPS):
        D.trap(des)
    # Random monsters.
    D.monster(des, id="Nalzok", coord=picked)
    for _ in range(_HUMAN_ZOMBIES):
        D.monster(des, id="human zombie")
    for _ in range(_ZOMBIE_CLASS_ROWS):
        D.monster(des, id="Z")
    for _ in range(_WRAITHS):
        D.monster(des, id="wraith")
    D.monster(des, id="W")


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
