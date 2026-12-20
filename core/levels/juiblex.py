"""``dat/juiblex.lua`` hand-ported (PLAN-SPLEV.md §6 row 11, the
Gehennom batch: Juiblex' swamp lair -- the LAST of the 14).

The ``swamp`` level_init (``lvlfill_swamp``, sp_lev.c 391-425 -- the
Wave-194 port), the four flags (``mazelevel`` / ``shortsighted`` /
``noflip`` / ``temperate``), THREE map fragments (two 8x5 corner
reaches plus the 51x18 ``center``/``center`` lair, the string form),
the ``shuffle``d ``{"j", "b", "P", "F"}`` register list, the
``selection.new()`` + ``place:set`` named squares (the fountain and the
three ``appear_as`` giant mimics), the swamp region, the five
levregions / teleport regions, the monsters / objects / traps.

Lua -> Python notes:

  - ``des.level_init({ style = "swamp", lit = 0 })``: C's
    ``splev_initlev`` SWAMP arm resolves a BOOL_RANDOM ``lit`` with
    rn2(2) and calls ``lvlfill_swamp(fg, bg, lit)``; ``fg`` defaults to
    ROOM ('.') and ``bg`` to MOAT ('}') (sp_lev.c 3879-3880).  Here
    ``lit=0`` is given -> NO rn2(2) draw.
  - NONE of the three ``des.map`` calls has a contents callback, so
    ``des.frame`` STAYS on the LAST fragment after the third call
    (C's ``lspo_map`` resets it only for ``has_contents``, 6318-6322):
    every later ``des.*`` call reads FRAGMENT coordinates.  The
    MEASURED frame is the 51x18 fragment at (15, 3).
  - ``place = selection.new(); place:set(04,02)`` is C's
    ``l_selection_setpoint`` argc==2 arm (nhlsel.c 171-176): a NEW
    selection with ONE point, and the coordinate goes through
    ``get_location_coord`` (the frame's xstart/ystart IS added).
  - ``place:rndcoord(1)`` is the METHOD form -> ``removeit = 1``
    (nhlsel.c 407-412): the pick is REMOVED from the selection, and the
    Lua-side answer is FRAME-RELATIVE (413-421) -> convert back through
    ``cvt_to_relcoord`` before the des call (the Wave-171 / 174 rule).
  - ``shuffle(monster)`` is nhlib.lua 15-21's Knuth downward loop ->
    ``core.nhlib.shuffle`` (its ``math.random(i)`` is ``1 + rn2(i)``).
  - the ``x`` squares of the fragments are MAX_TYPE -> SKIPPED by
    ``map_`` (the Wave-191 rule: the swamp fill underneath shows).
  - ``des.monster({ id = "giant mimic", ..., appear_as = "ter:fountain" })``
    parses "ter:" into MonsterSpec.appear / appear_as; the create
    monster arm itself is the standing mimic skip (des.py 2652).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .. import des as D
from .. import nhlib
from ..mapfrag import cvt_to_abscoord, cvt_to_relcoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/juiblex.lua's FIRST 8x5 fragment (halign="left", valign="bottom").
_MAP1 = "xxxxxxxx\n" "xx...xxx\n" "xxx...xx\n" "xxxx.xxx\n" "xxxxxxxx\n"

# C: the SECOND 8x5 fragment (halign="right", valign="top").
_MAP2 = "xxxxxxxx\n" "xxxx.xxx\n" "xxx...xx\n" "xx...xxx\n" "xxxxxxxx\n"

# C: the 51x18 lair (the string form -> centered; the Luas leading
# newline is data, the port drops it -- the Wave-156 rule).
_MAP3 = (
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\n"
    "xxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxx\n"
    "xxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...xxx\n"
    "xxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxx\n"
    "xxxxxxxxxxxxxxxxxxxxxxxx}}}xxxxxxxxxxxxxxx}}}}}xxxx\n"
    "xxxxxxxxxxxxxxxxxxxxxxx}}}}}xxxxxxxxxxxxx}.....}xxx\n"
    "xxxxxxxxxxxxxxxxxxxxxx}}...}}xxxxxxxxxxx}..P.P..}xx\n"
    "xxxxxxxxxxxxxxxxxxxxx}}..P..}}xxxxxxxxxxx}.....}xxx\n"
    "xxxxxxxxxxxxxxxxxxxxx}}.P.P.}}xxxxxxxxxxxx}...}xxxx\n"
    "xxxxxxxxxxxxxxxxxxxxx}}..P..}}xxxxxxxxxxxx}...}xxxx\n"
    "xxxxxxxxxxxxxxxxxxxxxx}}...}}xxxxxxxxxxxxxx}}}xxxxx\n"
    "xxxxxxxxxxxxxxxxxxxxxxx}}}}}xxxxxxxxxxxxxxxxxxxxxxx\n"
    "xxxxxxxxxxxxxxxxxxxxxxxx}}}xxxxxxxxxxxxxxxxxxxxxxxx\n"
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\n"
    "xxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxx\n"
    "xxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...xxx\n"
    "xxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxx\n"
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\n"
)

# C: the four ``place:set`` squares of the named selection, in the Lua's
# order (FRAGMENT coordinates of the lair frame).
_PLACE = ((4, 2), (46, 2), (4, 15), (46, 15))


@register("juiblex")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/juiblex.lua."""
    D.level_flags(des, "mazelevel", "shortsighted", "noflip", "temperate")
    D.level_init(des, style="swamp", lit=0)

    # guarantee at least one open spot to ensure successful stair placement
    D.map_(des, map=_MAP1, halign="left", valign="bottom")
    D.object_(des, id="boulder")
    D.map_(des, map=_MAP2, halign="right", valign="top")
    D.object_(des, id="boulder")
    # lair
    D.map_(des, _MAP3)

    # Random registers
    monster = ["j", "b", "P", "F"]
    nhlib.shuffle(des.rng, monster)

    place = Selection(des.map.width, des.map.height)
    for px, py in _PLACE:
        ax, ay = cvt_to_abscoord(des.frame, px, py)
        place.setpoint(ax, ay, 1)

    # Dungeon description
    D.region(des, region=(0, 0, 50, 17), lit=0, type="swamp", filled=2)
    D.levregion(
        des,
        region=(1, 0, 11, 20),
        region_islev=True,
        exclude=(0, 0, 50, 17),
        type="stair-down",
    )
    D.levregion(
        des,
        region=(69, 0, 79, 20),
        region_islev=True,
        exclude=(0, 0, 50, 17),
        type="stair-up",
    )
    D.levregion(
        des,
        region=(1, 0, 11, 20),
        region_islev=True,
        exclude=(0, 0, 50, 17),
        type="branch",
    )
    D.teleport_region(
        des, region=(1, 0, 11, 20), region_islev=True, exclude=(0, 0, 50, 17), dir="up"
    )
    D.teleport_region(
        des,
        region=(69, 0, 79, 20),
        region_islev=True,
        exclude=(0, 0, 50, 17),
        dir="down",
    )
    px, py = _pick(des, place)
    D.feature(des, type="fountain", x=px, y=py)
    for _ in range(3):
        px, py = _pick(des, place)
        D.monster(des, id="giant mimic", x=px, y=py, appear_as="ter:fountain")
    # The demon of the swamp
    D.monster(des, id="Juiblex", x=25, y=8)
    # And a couple demons
    D.monster(des, id="lemure", x=43, y=8)
    D.monster(des, id="lemure", x=44, y=8)
    D.monster(des, id="lemure", x=45, y=8)
    # Some liquids and gems
    D.object_(des, id="*", x=43, y=6)
    D.object_(des, id="*", x=45, y=6)
    D.object_(des, id="!", x=43, y=9)
    D.object_(des, id="!", x=44, y=9)
    D.object_(des, id="!", x=45, y=9)
    # And lots of blobby monsters
    D.monster(des, id=monster[3], x=25, y=6)
    D.monster(des, id=monster[0], x=24, y=7)
    D.monster(des, id=monster[1], x=26, y=7)
    D.monster(des, id=monster[2], x=23, y=8)
    D.monster(des, id=monster[2], x=27, y=8)
    D.monster(des, id=monster[1], x=24, y=9)
    D.monster(des, id=monster[0], x=26, y=9)
    D.monster(des, id=monster[3], x=25, y=10)
    for _ in range(4):
        D.monster(des, id="j")
    for _ in range(4):
        D.monster(des, id="P")
    for _ in range(3):
        D.monster(des, id="b")
    for _ in range(3):
        D.monster(des, id="F")
    for _ in range(2):
        D.monster(des, id="m")
    for _ in range(2):
        D.monster(des, id="jellyfish")
    # Some random objects
    for _ in range(3):
        D.object_(des, id="!")
    for _ in range(3):
        D.object_(des, id="%")
    D.object_(des, id="boulder")
    # Some traps
    for _ in range(2):
        D.trap(des, type="sleep gas")
    for _ in range(2):
        D.trap(des, type="anti magic")
    for _ in range(2):
        D.trap(des, type="magic")


def _pick(des: "Des", place: Selection) -> Any:
    """C: ``place:rndcoord(1)`` -- the METHOD form (removeit) whose Lua
    answer is FRAME-RELATIVE (nhlsel.c 406-428); the caller passes it
    straight into a des call, which converts it back."""
    p = place.rndcoord(des.rng, removeit=True)
    assert p is not None
    return cvt_to_relcoord(des.frame, p[0], p[1])
