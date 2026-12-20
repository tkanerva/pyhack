"""``dat/hellfill.lua`` hand-ported (PLAN-SPLEV.md phase 9 -- the
per-dungeon fillers, option D).

Gehennom's FILLER level: the program C runs for any Gehennom level that
is not a named special level (``dat/dungeon.lua``'s
``lvlfill = "hellfill"`` -- dungeon.c 1016 / 1061-1063, and
``mklev.c 1276-1277``'s ``makemaz(svd.dungeons[u.uz.dnum].fill_lvl)``).

The shape:

  - ``hells``: SEVEN level-shape variants, picked by ``math.random(1,
    #hells)`` (one rn2(7)): (1) a mines cavern flooded with lava, (2) a
    mazegrid + one mazewalk + ``hell_tweaks`` + a 25% prefab, (3) a
    plain maze (wallthick 1), (4) a maze whose walls become iron bars
    or lava, (5) thick-wall mazes with a 50% lava wall replacement,
    (6) a cold maze of ice / water / pool, (7) an open mines cavern
    with a stone-or-lava background;
  - the up stair, then the down stair -- or a VIBRATING SQUARE when
    ``u.invocation_level`` (C: ``Invocation_lev(&u.uz)``, nhlua.c
    2018-2019);
  - ``populatemaze()``: the gem / random / rock objects, the minotaurs,
    the random hostiles, the gold and the traps.

``hell_tweaks`` (the dat/nhlib.lua function variant 2 calls) lives in
``core/nhlib.py``.

Lua -> Python notes:

  - The ``hell_prefabs`` table: TEN entries, either a plain table
    (``repeatable`` + a ``contents`` function) or a FUNCTION taking the
    ``coldhell`` flag.  ``rnd_hell_prefab`` is C's repeat/until: a
    function entry runs ONCE (``dorepeat = false``); a table entry
    re-rolls while ``math.random(0, nloops * 2)`` lands on 0
    (``repeatable`` true) with the loop cap at ``nloops > 5``.  The
    port keeps the SAME draws: ``math.random(a, b)`` is the nhlib shim
    (dat/nhlib.lua 5-13) = ``rng.randint(a, b)``; ``math.random(n)`` is
    ``1 + rn2(n)`` (the port's ``rng.rnd``).

  - ``des.map(...)`` inside the prefabs is the TABLE form (``halign`` /
    ``valign``, or ``x`` / ``y``), never the string form: the
    rnd_halign / rnd_valign draws happen when the table is built (in
    field order).  Every prefab map carries a ``contents`` function --
    the port's ``map_`` resets the frame after it (C's
    reset_xystart_size, sp_lev.c 6318-6322), exactly as the Lua does.

  - ``selection.area(x1, y1, x2, y2)`` is ``l_selection_fillrect``'s
    4-arg arm, which runs BOTH corners through get_location_coord
    (nhlsel.c 569-572) -- i.e. the pairs are FRAGMENT-RELATIVE.  The
    port's ``_area`` helper converts through ``cvt_to_abscoord`` (the
    minetn-1 / wizstrt adapter shape).  The same conversion applies to
    ``des.exclusion`` / ``des.replace_terrain`` / ``des.drawbridge``
    (the des layer does it) and to ``selection.fillrect(...)`` in
    variant 2 (the whole-level frame's xstart = 1 IS added -- C's own
    shift).

  - ``selection.match("-")`` / ``selection.match("w")`` /
    ``selection.match(" ")`` are ``l_selection_match`` -- ABSOLUTE
    whole-map matches (nhlsel.c 681-720); the port's
    ``Selection(w, h).match(map_, pattern)``.

  - ``selection.negate()`` with NO argument is the argc==0 arm of
    ``l_selection_not`` (nhlsel.c 265-268): a NEW all-ones selection
    (the whole map) -- ``core.nhlib.whole_map``.

  - ``u.invocation_level`` is Invocation_lev(&u.uz) (dungeon.c
    2027-2032): In_hell AND the dlevel is the dungeon's
    num_dunlevs - 1.

  - ``des.trap("vibrating square")`` is the typed trap row (the
    Wave-186 lesson: the type IS kept).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Sequence

from .. import des as D
from .. import nhlib
from ..mapfrag import cvt_to_abscoord
from ..selection import W_ANY, Selection
from ..types import TerrainType
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# ------------------------------------------------------------
# The map fragments (MEASURED from dat/hellfill.lua -- each block's
# inner lines, the Lua's leading newline dropped -- the Wave-156 rule)
# ------------------------------------------------------------

_MAP1 = "\n".join(("......",) * 16) + "\n"

_MAP2_ROWS = (
    "xxxxxx.....xxxxxx",
    "xxxx.........xxxx",
    "xx.............xx",
    "xx.............xx",
    "x...............x",
    "x...............x",
    ".................",
    ".................",
    ".................",
    ".................",
    ".................",
    "x...............x",
    "x...............x",
    "xx.............xx",
    "xx.............xx",
    "xxxx.........xxxx",
    "xxxxxx.....xxxxxx",
)
_MAP2 = "\n".join(_MAP2_ROWS) + "\n"

_MAP3_ROWS = (
    "xxxxxx.xxxxxx",
    "xLLLLLLLLLLLx",
    "xL---------Lx",
    "xL|.......|Lx",
    "xL|.......|Lx",
    ".L|.......|L.",
    "xL|.......|Lx",
    "xL|.......|Lx",
    "xL---------Lx",
    "xLLLLLLLLLLLx",
    "xxxxxx.xxxxxx",
)
_MAP3 = "\n".join(_MAP3_ROWS) + "\n"

_MAP4 = "\n".join(("." * 62,) * 5) + "\n"

_MAP5_ROWS = (
    "x.....x",
    ".......",
    ".......",
    ".......",
    ".......",
    ".......",
    "x.....x",
)
_MAP5 = "\n".join(_MAP5_ROWS) + "\n"

_MAP6_ROWS = (
    "BBBBBBB",
    "B.....B",
    "B.....B",
    "B.....B",
    "B.....B",
    "B.....B",
    "BBBBBBB",
)
_MAP6 = "\n".join(_MAP6_ROWS) + "\n"

_MAP7_ROWS = (
    "..........",
    "..........",
    "..........",
    "...FFFF...",
    "...F..F...",
    "...F..F...",
    "...FFFF...",
    "..........",
    "..........",
    "..........",
)
_MAP7 = "\n".join(_MAP7_ROWS) + "\n"

_MAP8_ROWS = (
    ".........",
    ".}}}}}}}.",
    ".}}---}}.",
    ".}--.--}.",
    ".}|...|}.",
    ".}--.--}.",
    ".}}---}}.",
    ".}}}}}}}.",
    ".........",
)
_MAP8 = "\n".join(_MAP8_ROWS) + "\n"

_MAP9A = "\n".join((".....", ".LLL.", ".LZL.", ".LLL.", ".....")) + "\n"
_MAP9B = "\n".join((".....", ".PPP.", ".PWP.", ".PPP.", ".....")) + "\n"

_MAP10 = "\n".join(("...",) * 17) + "\n"


# ------------------------------------------------------------
# The helper functions of dat/hellfill.lua
# ------------------------------------------------------------

# C: rnd_halign() / rnd_valign() -- the three-name alignment tables.
_HALIGNS = ("half-left", "center", "half-right")
_VALIGNS = ("top", "center", "bottom")


def _rnd_halign(des: "Des") -> str:
    """C: dat/hellfill.lua's rnd_halign() -- math.random(1, 3)."""
    return _HALIGNS[des.rng.rn2(len(_HALIGNS))]


def _rnd_valign(des: "Des") -> str:
    """C: dat/hellfill.lua's rnd_valign() -- math.random(1, 3)."""
    return _VALIGNS[des.rng.rn2(len(_VALIGNS))]


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)


def _noop(*_args: Any) -> None:
    """C: the Lua's ``contents = function() end``."""


def _hellobjects(des: "Des") -> None:
    """C: dat/hellfill.lua's hellobjects() -- defined in the dat file
    and never called there (the same here: kept for the port's
    one-to-one reading of the file)."""
    objclass = ["(", "/", "=", "+", ")", "[", "?", "*", "%"]
    des.rng.shuffle(objclass)
    D.object_(des, class_=objclass[0])
    D.object_(des, class_=objclass[0])
    D.object_(des, class_=objclass[1])
    D.object_(des, class_=objclass[2])
    D.object_(des, class_=objclass[3])
    D.object_(des, class_=objclass[4])
    D.object_(des)
    D.object_(des)


def _hellmonsters(des: "Des") -> None:
    """C: dat/hellfill.lua's hellmonsters() -- defined, never called."""
    monclass = ["V", "D", " ", "&", "Z"]
    des.rng.shuffle(monclass)
    D.monster(des, class_=monclass[0], peaceful=0)
    D.monster(des, class_=monclass[0], peaceful=0)
    D.monster(des, class_=monclass[1], peaceful=0)
    D.monster(des, class_=monclass[1], peaceful=0)
    D.monster(des, class_=monclass[2], peaceful=0)
    D.monster(des, class_=monclass[3], peaceful=0)
    D.monster(des, peaceful=0)
    D.monster(des, class_="H", peaceful=0)


def _helltraps(des: "Des") -> None:
    """C: dat/hellfill.lua's helltraps() -- defined, never called."""
    for _ in range(12):
        D.trap(des)


def _populatemaze(des: "Des") -> None:
    """C: dat/hellfill.lua's populatemaze() -- the level's stock."""
    for _ in range(des.rng.rnd(8) + 11):  # math.random(8) + 11
        if nhlib.percent(des.rng, 50):
            D.object_(des, class_="*")
        else:
            D.object_(des)

    for _ in range(des.rng.rnd(10) + 2):  # math.random(10) + 2
        D.object_(des, class_="`")

    for _ in range(des.rng.rnd(3)):  # math.random(3)
        D.monster(des, id="minotaur", peaceful=0)

    for _ in range(des.rng.rnd(5) + 7):  # math.random(5) + 7
        D.monster(des, peaceful=0)

    for _ in range(des.rng.rnd(6) + 7):  # math.random(6) + 7
        D.gold(des)

    for _ in range(des.rng.rnd(6) + 7):  # math.random(6) + 7
        D.trap(des)


# ------------------------------------------------------------
# hell_prefabs (dat/hellfill.lua) -- ten entries
# ------------------------------------------------------------


class _Prefab:
    """C: a ``hell_prefabs`` TABLE entry (``repeatable`` + a
    ``contents`` function)."""

    __slots__ = ("repeatable", "contents")

    def __init__(
        self, repeatable: bool, contents: Callable[["Des", bool], None]
    ) -> None:
        self.repeatable = repeatable
        self.contents = contents


def _prefab_map1(des: "Des", _coldhell: bool = False) -> None:
    D.map_(des, map=_MAP1, halign=_rnd_halign(des), valign="center", contents=_noop)


def _prefab_map2(des: "Des", _coldhell: bool = False) -> None:
    D.map_(des, map=_MAP2, halign=_rnd_halign(des), valign="center", contents=_noop)


def _prefab_map4(des: "Des", _coldhell: bool = False) -> None:
    D.map_(des, map=_MAP4, halign="center", valign="center", contents=_noop)


def _prefab_map5(des: "Des", _coldhell: bool = False) -> None:
    D.map_(
        des,
        map=_MAP5,
        halign=_rnd_halign(des),
        valign=_rnd_valign(des),
        lit=True,
        contents=_noop,
    )


def _prefab_map10(des: "Des", _coldhell: bool = False) -> None:
    for _ in range(3):  # for dx = 1, 3 do
        D.map_(
            des,
            map=_MAP10,
            x=des.rng.randint(3, 75),  # math.random(3, 75)
            y=3,
            contents=_noop,
        )


def _prefab3(des: "Des", coldhell: bool) -> None:
    """C: the 13x11 lava hall prefab (a FUNCTION entry)."""

    def _contents(*_args: Any) -> None:
        D.non_diggable(des, _area(des, 2, 2, 10, 8))
        D.region(des, _area(des, 4, 4, 8, 6), "lit")
        D.exclusion(des, type="teleport", region=(2, 2, 10, 8))
        if coldhell:
            D.replace_terrain(des, region=(1, 1, 11, 9), fromterrain="L", toterrain="P")
        dblocs = [
            {"x": 1, "y": 5, "dir": "east", "state": "closed"},
            {"x": 11, "y": 5, "dir": "west", "state": "closed"},
            {"x": 6, "y": 1, "dir": "south", "state": "closed"},
            {"x": 6, "y": 9, "dir": "north", "state": "closed"},
        ]
        des.rng.shuffle(dblocs)
        for i in range(des.rng.randint(1, len(dblocs))):
            D.drawbridge(des, **dblocs[i])
        mons = ["H", "T", "@"]
        des.rng.shuffle(mons)
        for _ in range(3 + des.rng.randint(1, 5)):
            D.monster(des, id=mons[0], x=6, y=5)

    D.map_(
        des,
        map=_MAP3,
        halign=_rnd_halign(des),
        valign=_rnd_valign(des),
        contents=_contents,
    )


def _prefab6(des: "Des", _coldhell: bool = False) -> None:
    """C: the 7x7 temple prefab (a FUNCTION entry)."""

    def _contents(*_args: Any) -> None:
        D.region(des, region=(2, 2, 2, 2), type="temple", filled=1, irregular=1)
        D.altar(
            des,
            x=3,
            y=3,
            align="noalign",
            type="altar" if nhlib.percent(des.rng, 75) else "shrine",
        )

    D.map_(
        des,
        map=_MAP6,
        halign=_rnd_halign(des),
        valign=_rnd_valign(des),
        contents=_contents,
    )


def _prefab7(des: "Des", _coldhell: bool = False) -> None:
    """C: the 10x10 iron-bar ring prefab (a FUNCTION entry)."""

    def _contents(*_args: Any) -> None:
        D.exclusion(des, type="teleport", region=(4, 4, 5, 5))
        mons = ["Angel", "D", "H", "L"]
        D.monster(
            des, id=mons[des.rng.rn2(len(mons))], x=4, y=4
        )  # math.random(1, #mons)

    D.map_(
        des,
        map=_MAP7,
        halign=_rnd_halign(des),
        valign=_rnd_valign(des),
        contents=_contents,
    )


def _prefab8(des: "Des", _coldhell: bool = False) -> None:
    """C: the 9x9 water-lined vault prefab (a FUNCTION entry)."""

    def _contents(*_args: Any) -> None:
        D.exclusion(des, type="teleport", region=(3, 3, 5, 5))
        D.monster(des, id="L", x=4, y=4)

    D.map_(
        des,
        map=_MAP8,
        halign=_rnd_halign(des),
        valign=_rnd_valign(des),
        contents=_contents,
    )


def _prefab9(des: "Des", _coldhell: bool = False) -> None:
    """C: the five 5x5 lava-or-water pools prefab (a FUNCTION entry)."""
    mapstr = _MAP9A if nhlib.percent(des.rng, 30) else _MAP9B
    for dx in range(1, 6):  # for dx = 1, 5 do
        D.map_(
            des,
            map=mapstr,
            x=dx * 14 - 4,
            y=des.rng.randint(3, 15),  # math.random(3, 15)
            contents=_noop,
        )


# C: the hell_prefabs table, in the Lua's order (1-based there).
_HELL_PREFABS: Sequence[Any] = (
    _Prefab(True, _prefab_map1),
    _Prefab(True, _prefab_map2),
    _prefab3,
    _Prefab(True, _prefab_map4),
    _Prefab(True, _prefab_map5),
    _prefab6,
    _prefab7,
    _prefab8,
    _prefab9,
    _Prefab(True, _prefab_map10),
)


def _rnd_hell_prefab(des: "Des", coldhell: bool) -> None:
    """C: dat/hellfill.lua's rnd_hell_prefab(coldhell) -- the repeat
    loop: a FUNCTION prefab runs once; a TABLE prefab re-rolls while
    math.random(0, nloops * 2) lands on 0 (``repeatable``), capped at
    nloops > 5."""
    dorepeat = True
    nloops = 0
    while True:
        nloops += 1
        pf = des.rng.randint(1, len(_HELL_PREFABS))  # math.random(1, #t)
        fab = _HELL_PREFABS[pf - 1]

        if isinstance(fab, _Prefab):
            fab.contents(des, coldhell)
            dorepeat = not (fab.repeatable and des.rng.rn2(nloops * 2 + 1) == 0)
        else:
            fab(des, coldhell)
            dorepeat = False

        if (not dorepeat) or (nloops > 5):
            break


# ------------------------------------------------------------
# hells (dat/hellfill.lua) -- the seven level-shape variants
# ------------------------------------------------------------


def _hell1(des: "Des") -> None:
    """1: "mines" style with lava."""
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "noflip")
    D.level_init(
        des, style="mines", fg=".", smoothed=True, joined=True, lit=0, walled=True
    )
    D.replace_terrain(des, fromterrain=" ", toterrain="L")
    D.replace_terrain(des, fromterrain=".", toterrain="L", chance=5)
    D.replace_terrain(des, mapfragment="w", toterrain="L", chance=20)
    D.replace_terrain(des, mapfragment="w", toterrain=".", chance=15)


def _hell2(des: "Des") -> None:
    """2: mazes like original, with some hell_tweaks."""
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "noflip")
    D.level_init(des, style="mazegrid", bg="-")
    D.mazewalk(des, coord=(1, 10), dir="east", stocked=False)
    w, h = des.map.width, des.map.height
    tmpbounds = Selection(w, h).match(des.map, "-")
    bnds = tmpbounds.getbounds()
    # C: selection.fillrect(bnds.lx, bnds.ly + 1, bnds.hx - 2, bnds.hy - 1)
    # -- the 4 corners go through get_location_coord (the whole-level
    # frame's xstart = 1 IS added).
    ax1, ay1 = cvt_to_abscoord(des.frame, bnds.lx, bnds.ly + 1)
    ax2, ay2 = cvt_to_abscoord(des.frame, bnds.hx - 2, bnds.hy - 1)
    protected_area = Selection(w, h).area(ax1, ay1, ax2, ay2)
    nhlib.hell_tweaks(des, protected_area.negate())
    if nhlib.percent(des.rng, 25):
        _rnd_hell_prefab(des, False)


def _hell3(des: "Des") -> None:
    """3: mazes, style 1: wall thick = 1, random wid corr."""
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "noflip")
    D.level_init(des, style="maze", wallthick=1)


def _hell4(des: "Des") -> None:
    """4: mazes, style 2: replace wall with iron bars or lava."""
    cwid = des.rng.rnd(4)  # math.random(4)
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "noflip")
    D.level_init(des, style="maze", wallthick=1, corrwid=cwid)
    w, h = des.map.width, des.map.height
    outside_walls = Selection(w, h).match(des.map, " ")
    wallterrain = ["F", "L"]
    des.rng.shuffle(wallterrain)
    D.replace_terrain(des, mapfragment="w", toterrain=wallterrain[0])
    if cwid == 1:
        if wallterrain[0] == "F" and nhlib.percent(des.rng, 80):
            # replace some horizontal iron bars walls with floor
            D.replace_terrain(
                des,
                mapfragment=".\nF\n.",
                toterrain=".",
                chance=25 * des.rng.rnd(4),  # 25 * math.random(4)
            )
        elif nhlib.percent(des.rng, 25):
            _rnd_hell_prefab(des, False)
    D.terrain(des, outside_walls, " ")  # outside back to solid wall


def _hell5(des: "Des") -> None:
    """5: mazes, thick walls, occasionally lava instead of walls."""
    wwid = 1 + des.rng.rnd(2)  # 1 + math.random(2)
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "noflip")
    D.level_init(
        des, style="maze", wallthick=wwid, corrwid=des.rng.rnd(2)  # math.random(2)
    )
    if nhlib.percent(des.rng, 50):
        w, h = des.map.width, des.map.height
        outside_walls = Selection(w, h).match(des.map, " ")
        D.replace_terrain(des, mapfragment="w", toterrain="L")
        D.terrain(des, outside_walls, " ")  # outside back to solid wall
        if wwid == 3 and nhlib.percent(des.rng, 40):
            sel = Selection(w, h).match(des.map, "LLL\nLLL\nLLL")
            D.terrain(des, sel.percentage(des.rng, 30 * des.rng.rnd(4)), "Z")


def _hell6(des: "Des") -> None:
    """6: cold maze, with ice and water."""
    cwid = des.rng.rnd(4)  # math.random(4)
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "noflip", "cold")
    D.level_init(des, style="maze", wallthick=1, corrwid=cwid)
    w, h = des.map.width, des.map.height
    outside_walls = Selection(w, h).match(des.map, " ")
    icey = nhlib.whole_map(des).percentage(des.rng, 10)
    icey = icey.grow(des.rng, W_ANY)
    icey = icey.filter_mapchar(des.map, TerrainType.ROOM)
    D.terrain(des, icey, "I")
    if cwid > 1:
        # turn some ice into wall of water
        D.terrain(des, icey.percentage(des.rng, 1), "W")
    D.terrain(des, icey.percentage(des.rng, 5), "P")
    if nhlib.percent(des.rng, 25):
        D.terrain(des, Selection(w, h).match(des.map, "w"), "W")  # walls of water
    if cwid == 1 and nhlib.percent(des.rng, 25):
        _rnd_hell_prefab(des, True)
    D.terrain(des, outside_walls, " ")  # outside back to solid wall


def _hell7(des: "Des") -> None:
    """7: open cavern, "mines" with more space."""
    # walls are either stone or lava
    wter = " " if nhlib.percent(des.rng, 50) else "L"
    D.level_init(des, style="solidfill", fg=" ", lit=0)
    D.level_flags(des, "mazelevel", "noflip")
    D.level_init(des, style="mines", fg=".", bg=wter, smoothed=True, joined=True, lit=0)
    w, h = des.map.width, des.map.height
    sel = Selection(w, h).match(des.map, ".").grow(des.rng, W_ANY)
    D.terrain(des, selection=sel, typ=".", lit=0)

    # C: selection.rect(0, 0, 78, 20) -- its corners go through
    # get_location_coord too (nhlsel.c 540-543).
    bx1, by1 = cvt_to_abscoord(des.frame, 0, 0)
    bx2, by2 = cvt_to_abscoord(des.frame, 78, 20)
    border = Selection(w, h).rect(bx1, by1, bx2, by2)
    D.terrain(des, selection=border, typ=wter, lit=0)
    D.wallify(des)


# C: the hells table, in the Lua's order (1-based there).
_HELLS: Sequence[Callable[["Des"], None]] = (
    _hell1,
    _hell2,
    _hell3,
    _hell4,
    _hell5,
    _hell6,
    _hell7,
)


def _invocation_level(des: "Des") -> bool:
    """C: ``u.invocation_level`` (nhlua.c 2018-2019) -- Invocation_lev."""
    from ..dungeon import invocation_lev

    return invocation_lev(des.world)


@register("hellfill")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/hellfill.lua."""
    hellno = des.rng.randint(1, len(_HELLS))  # math.random(1, #hells)
    _HELLS[hellno - 1](des)

    D.stair(des, dir="up")
    if _invocation_level(des):
        D.trap(des, type="vibrating square")
    else:
        D.stair(des, dir="down")

    _populatemaze(des)
