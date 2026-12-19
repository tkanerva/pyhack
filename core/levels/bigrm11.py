"""``dat/bigrm-11.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The boulder maze: a MAZE-style level (corridor width 3 + rn2(3),
wall thickness 1, deadends behind a t_or_f coin flip), every wall
square replaced with floor + a BOULDER object (the horizontal/vertical
match OR'd with the vertical/horizontal one, then the leftover corner
walls), then the stairs, 15 objects, 6 ROLLING BOULDER traps and 28
monsters.

Lua -> Python notes:

  - ``des.level_init({style="maze", ...})``: the maze style is a
    phase-0 / phase-9 gap (PLAN-SPLEV.md §5) -- the port's
    ``level_init`` raises NotImplementedError naming it, so this
    program raises at the same place C's maze generator would run.
    The module is still registered (the registry pin covers it); the
    END-TO-END pin cannot run until the maze style lands.
  - ``nh.rn2(3)`` is C's rn2 -- the port's ``des.rng.rn2(3)``.
  - ``t_or_f()`` is ``percent(50)`` (dat/nhlib.lua 43-45).
  - ``selection.match("[[.w.]]") | selection.match(".\\nw\\n.")``: the
    first is the 3x3 all-floor-or-wall fragment, the second the 3x3
    vertical wall fragment (floor / wall / floor rows); their OR is
    every wall square with floor on two opposite sides.  The port's
    ``Selection.match(map_, pattern)`` keeps C's semantics.
  - ``sel:iterate(replace_wall_boulder)``: C's callback; the port's
    ``Selection.iterate`` yields the points in C's walk order.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des


@register("bigrm-11")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-11.lua."""
    D.level_flags(des, "mazelevel", "noflip")
    D.level_init(
        des,
        style="maze",
        corrwid=3 + des.rng.rn2(3),  # C: 3 + nh.rn2(3)
        wallthick=1,
        deadends=_t_or_f(des),
    )

    D.region(des, Selection(des.map.width, des.map.height).area(0, 0, 75, 18), "lit")
    D.non_diggable(des)

    def replace_wall_boulder(x: int, y: int) -> None:
        D.terrain(des, x, y, ".")
        D.object_(des, id="boulder", x=x, y=y)

    # C: the horizontal/vertical match OR'd with the vertical/horizontal
    base = Selection(des.map.width, des.map.height)
    sel = base.match(des.map, ".w.") | base.match(des.map, ".\nw\n.")
    for x, y in sel.iterate():
        replace_wall_boulder(x, y)
    # C: the leftover corner walls
    sel = base.match(des.map, ".w.")
    for x, y in sel.iterate():
        replace_wall_boulder(x, y)

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des, type="rolling boulder")

    for _i in range(28):
        D.monster(des)


def _t_or_f(des: "Des") -> bool:
    """C: dat/bigrm-11.lua's t_or_f() -- percent(50)."""
    return des.rng.randint(0, 99) < 50
