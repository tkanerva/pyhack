"""``dat/minefill.lua`` hand-ported (PLAN-SPLEV.md phase 9 -- the
per-dungeon fillers, option D).

The Gnomish Mines' FILLER level: the program C runs for any Mines level
that is not a named special level (``dat/dungeon.lua``'s
``lvlfill = "minefill"`` -- dungeon.c 1016 / 1061-1063, and
``mklev.c 1276-1277``'s ``makemaz(svd.dungeons[u.uz.dnum].fill_lvl)``).

The shape: the TWO level_inits (solidfill " " seeded first -- with the
BOOL_RANDOM lit draw -- then the MINES fill), the mazelevel / noflip
flags, the up + down stairs, a wild mix of objects (a random 2..5 GEM
rows, one TOOL, a random 2..4, the 75%-gated 1..2 boulders), the
monster rows (a random 6..8 gnomes, the gnome lord, the two dwarves,
the two 'G' class rows and the 50%-gated 'h' / 'G' row) and the six
random traps.

Lua -> Python notes:

  - ``des.level_init({ style = "solidfill", fg = " " })`` leaves ``lit``
    at C's BOOL_RANDOM default (nhlib's rn2(2) happens inside
    lspo_level_init 3870 -> splev_initlev 2992-2993) -- the port's
    ``level_init`` draws the same rn2(2) on the SET_LIT_RANDOM default.

  - ``des.object("*")`` / ``des.object("(")`` are the CLASS-GLYPH form
    (the Wave-163 arm): '*' is GEM, '(' is TOOL.  ``des.object()`` is
    the bare random-object call.

  - ``des.monster("G")`` is the one-character CLASS-GLYPH id (the
    Wave-172 / 179 glyph lesson: 'G' is the GNOME class, 'h' the
    DWARF class -- C's name_to_monplus/def_char_to_monclass).  The
    ``percent(50) and "h" or "G"`` row is one draw with C's Lua
    short-circuit.

  - ``math.random(a, b)`` is the nhlib shim (dat/nhlib.lua 5-13):
    ``a + rn2(b + 1 - a)``, i.e. the port's ``rng.randint(a, b)``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from .. import nhlib
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

_TRAILING_TRAPS = 6


@register("minefill")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/minefill.lua."""
    # ``des.level_init({ style = "solidfill", fg = " " });`` -- no lit
    # (C's BOOL_RANDOM default draws the rn2(2) inside level_init).
    D.level_init(des, style="solidfill", fg=" ")

    D.level_flags(des, "mazelevel", "noflip")

    D.level_init(
        des,
        style="mines",
        fg=".",
        bg=" ",
        smoothed=True,
        joined=True,
        walled=True,
    )

    # Stairs
    D.stair(des, dir="up")
    D.stair(des, dir="down")

    # Objects
    for _ in range(des.rng.randint(2, 5)):  # for i = 1, math.random(2, 5)
        D.object_(des, class_="*")
    D.object_(des, class_="(")
    for _ in range(des.rng.randint(2, 4)):  # for i = 1, math.random(2, 4)
        D.object_(des)
    if nhlib.percent(des.rng, 75):
        for _ in range(des.rng.randint(1, 2)):  # math.random(1, 2)
            D.object_(des, id="boulder")

    # Monsters
    for _ in range(des.rng.randint(6, 8)):  # for i = 1, math.random(6, 8)
        D.monster(des, id="gnome")
    D.monster(des, id="gnome lord")
    D.monster(des, id="dwarf")
    D.monster(des, id="dwarf")
    D.monster(des, id="G")
    D.monster(des, id="G")
    D.monster(des, id="h" if nhlib.percent(des.rng, 50) else "G")

    # Traps
    for _ in range(_TRAILING_TRAPS):
        D.trap(des)
