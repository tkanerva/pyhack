"""``dat/nhlib.lua`` -- the Lua helper library, hand-ported.

Only the pieces the ported level programs actually call live here:

  dat/nhlib.lua  15-21   shuffle(list)        -- the Knuth downward
                         shuffle (juiblex's random registers)
                 43-45   percent(threshold)   -- the rn2(100) gate
                 57-131  hell_tweaks(protected_area) -- the Gehennom
                         tweaks (random lava pools, a lava river, walls
                         turned to boulders / iron bars)

The rest of the Lua library stays where it already was: the per-file
``_percent`` shims of bigrm-12 / minetn-2, the ``align`` shuffle and
``monkfoodshop`` (minetn-2), the ``d(dice, faces)`` die, the tutorial
callbacks (not ported).

The C ground truth is the Lua file itself -- ``dat/nhlib.lua`` has no C
function behind it; it calls the des API (``des.terrain`` /
``des.object``) and the selection algebra (``selection.*``).

The selection algebra's FRAME rule (the Wave-171 / 174 lesson), kept
here verbatim because ``hell_tweaks`` is the first caller that has to
get it right:

  - ``selection.rndcoord(sel)`` answers a FRAME-RELATIVE pair (the
    wrapper subtracts xstart / ystart, nhlsel.c 413-421); the port's
    ``Selection.rndcoord`` is ABSOLUTE, and ``selection.randline``'s
    coordinates go back through ``get_location_coord`` (nhlsel.c
    617-620) -- so passing the port's absolute pair straight into
    ``Selection.randline`` is the same thing.
  - ``sel:iterate(f)`` hands the callback a FRAME-RELATIVE point (C's
    ``cvt_to_relcoord``, nhlsel.c 939); the port's ``iterate`` yields
    ABSOLUTE points, so a callback that calls ``des.terrain(x, y)`` (the
    des layer converts the pair again) must convert BACK first.
  - ``selection.set(selection.new())`` is NOT an empty selection: the
    argc==1 arm of ``l_selection_setpoint`` (nhlsel.c 167-196) packs the
    (-1,-1) RANDOM coordinate and draws a random square (two rn2 draws
    through ``get_location_coord``).  ``:set()`` with no argument (the
    argc==0 arm) is the same new-selection-with-a-random-point.
  - ``selection.negate()`` with NO argument is the argc==0 arm of
    ``l_selection_not`` (nhlsel.c 265-268): a NEW selection with EVERY
    point set (``selection_clear(sel, 1)``), i.e. the whole map.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .mapfrag import ANY_LOC, cvt_to_abscoord, cvt_to_relcoord
from .selection import W_ANY, W_NORTH, W_RANDOM, W_WEST, Selection

if TYPE_CHECKING:  # pragma: no cover
    from .des import Des


def percent(rng: Any, threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- ``percent(threshold)``: one rn2(100)
    draw, true when it lands below the threshold."""
    return rng.randint(0, 99) < threshold


# ------------------------------------------------------------
# hell_tweaks (dat/nhlib.lua 57-131)
# ------------------------------------------------------------


def whole_map(des: "Des") -> Selection:
    """C: ``selection.negate()`` with no argument (nhlsel.c 265-268)
    -- a NEW selection with every point set."""
    sel = Selection(des.map.width, des.map.height)
    sel.clear(1)
    return sel


def random_square(des: "Des") -> Any:
    """C: ``sel:set()`` / ``selection.set(selection.new())`` -- one
    RANDOM point packed as SP_COORD_PACK_RANDOM and drawn through
    get_location_coord's ANY_LOC arm (two rn2 draws: x and y)."""
    return des._loc(-1, -1, ANY_LOC, des._pack(-1, -1))


def set_new_grow(des: "Des", dir_: int) -> Selection:
    """C: ``selection.grow(selection.set(selection.new()), dir)`` -- a
    NEW selection holding ONE random point, grown one square."""
    sel = Selection(des.map.width, des.map.height)
    x, y = random_square(des)
    sel.setpoint(x, y, 1)
    return sel.grow(des.rng, dir_)


def _randline(des: "Des", a: Any, b: Any, roughness: int) -> Selection:
    """C: ``selection.randline(selection.new(), a.x, a.y, b.x, b.y,
    roughness)`` (nhlsel.c 591-626).

    ``a`` / ``b`` are the port's ABSOLUTE ``rndcoord`` pairs.  C's
    rndcoord answer is frame-relative and the wrapper adds the frame
    back (get_location_coord), so the absolute pair passes straight
    through.  An EMPTY selection answers (-1, -1), which C packs as
    SP_COORD_PACK(-1, -1) -- the 255,255 coordinate -- and offsets by
    the frame; the port keeps that shape."""
    if a is None:
        a = cvt_to_abscoord(des.frame, 0xFF, 0xFF)
    if b is None:
        b = cvt_to_abscoord(des.frame, 0xFF, 0xFF)
    sel = Selection(des.map.width, des.map.height)
    return sel.randline(des.rng, a[0], a[1], b[0], b[1], roughness)


def _u_depth(des: "Des") -> int:
    """C: ``u.depth`` (nhlua.c 2015-2017) -- depth(&u.uz)."""
    from .dungeon import depth

    return depth(des.world, des.world.uz)


def hell_tweaks(des: "Des", protected_area: Selection) -> None:
    """C: dat/nhlib.lua 57-131 -- the Gehennom level tweaks.

    ``protected_area`` is a selection where nothing is changed; C
    negates it again (``prot``) so the tweaks stay outside it.  The
    shape is C's, three gates in C's order:

      1. random lava pools  (percent(20 + u.depth)): 5 + math.random(
         u.depth) random seeds, three "set-new + grow" seeds (west /
         north / random), the pool ground (the 80% gate: grow("all")
         then percentage(pval) -> floor) and the pools themselves;
      2. a lava river       (percent(50)): a randline between two
         rndcoord picks of the '.' floor, grown north / west behind two
         50% gates, repeated while fewer than reqpts points are covered
         (up to 7 tries), the riverbanks behind the 60% gate, the river;
      3. walls -> boulders  (percent(20)): percentage(amount) of the
         horizontal / vertical '.w.' matches inside prot, each square
         turned to floor + a boulder;
      4. walls -> iron bars (percent(20)): the same two matches,
         grown("all") & the 'w' match & prot, the whole set to "F".

    ``math.random(a, b)`` is the nhlib shim (dat/nhlib.lua 5-13):
    ``a + rn2(b + 1 - a)`` -- the port's ``rng.randint(a, b)``; the
    1-arg ``math.random(n)`` is ``1 + rn2(n)`` (the port's ``rng.rnd``).
    ``nhc.COLNO * nhc.ROWNO`` is the map's own extent in the port.
    """
    from . import des as D

    w, h = des.map.width, des.map.height
    liquid = "L"
    ground = "."
    n_prot = protected_area.numpoints()
    prot = protected_area.negate()

    # random pools
    if percent(des.rng, 20 + _u_depth(des)):
        pools = Selection(w, h)
        maxpools = 5 + des.rng.rn2(_u_depth(des))  # 5 + math.random(u.depth)
        for _ in range(maxpools):
            rx, ry = random_square(des)
            pools.setpoint(rx, ry, 1)
        pools = pools | set_new_grow(des, W_WEST)
        pools = pools | set_new_grow(des, W_NORTH)
        pools = pools | set_new_grow(des, W_RANDOM)

        pools = pools & prot

        if percent(des.rng, 80):
            poolground = pools.clone().grow(des.rng, W_ANY) & prot
            pval = des.rng.randint(1, 8) * 10
            D.terrain(des, poolground.percentage(des.rng, pval), ground)
        D.terrain(des, pools, liquid)

    # river
    if percent(des.rng, 50):
        allrivers = Selection(w, h)
        # C: ((nhc.COLNO * nhc.ROWNO) - n_prot) / 12 -- a Lua float divide
        reqpts = ((w * h) - n_prot) / 12
        rpts = 0
        rivertries = 0

        while True:
            floor = Selection(w, h).match(des.map, ground)
            a = floor.rndcoord(des.rng)
            b = floor.rndcoord(des.rng)
            lavariver = _randline(des, a, b, 10)

            if percent(des.rng, 50):
                lavariver = lavariver.grow(des.rng, W_NORTH)
            if percent(des.rng, 50):
                lavariver = lavariver.grow(des.rng, W_WEST)
            allrivers = allrivers | lavariver
            allrivers = allrivers & prot

            rpts = allrivers.numpoints()
            rivertries += 1
            if rpts > reqpts or rivertries > 7:
                break

        if percent(des.rng, 60):
            prc = 10 * des.rng.randint(1, 6)
            riverbanks = allrivers.grow(des.rng, W_ANY)
            riverbanks = riverbanks & prot
            D.terrain(des, riverbanks.percentage(des.rng, prc), ground)

        D.terrain(des, allrivers, liquid)

    # replacing some walls with boulders
    if percent(des.rng, 20):
        amount = 3 * des.rng.randint(1, 8)
        bwalls = Selection(w, h).match(des.map, ".w.").percentage(
            des.rng, amount
        ) | Selection(w, h).match(des.map, ".\nw\n.").percentage(des.rng, amount)
        bwalls = bwalls & prot
        for x, y in list(bwalls.iterate()):
            # C's iterate hands the callback a FRAME-RELATIVE pair
            # (cvt_to_relcoord) and des.terrain converts it back.
            rx, ry = cvt_to_relcoord(des.frame, x, y)
            D.terrain(des, rx, ry, ".")
            D.object_(des, id="boulder", x=rx, y=ry)

    # replacing some walls with iron bars
    if percent(des.rng, 20):
        amount = 3 * des.rng.randint(1, 8)
        fwalls = Selection(w, h).match(des.map, ".w.").percentage(
            des.rng, amount
        ) | Selection(w, h).match(des.map, ".\nw\n.").percentage(des.rng, amount)
        fwalls = fwalls.grow(des.rng, W_ANY) & Selection(w, h).match(des.map, "w")
        fwalls = fwalls & prot
        D.terrain(des, fwalls, "F")


def shuffle(rng: Any, seq: list) -> None:
    """C: dat/nhlib.lua 15-21 -- ``shuffle(list)``: the Knuth downward
    loop ``for i = #list, 2, -1 do j = math.random(i) ... end``.  The
    nhlib ``math.random(i)`` is the 1-arg shim ``1 + rn2(i)``, so the
    port's ``1 + rn2(i)`` is the 1-based j (the draw IS ``rn2(i)``)."""
    for i in range(len(seq), 1, -1):
        j = 1 + rng.rn2(i)
        seq[i - 1], seq[j - 1] = seq[j - 1], seq[i - 1]


__all__ = [
    "hell_tweaks",
    "percent",
    "random_square",
    "set_new_grow",
    "shuffle",
    "whole_map",
]
