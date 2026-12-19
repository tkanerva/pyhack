"""The selection algebra: point sets over the level grid.

Port of ``src/selvar.c`` with the ``src/nhlsel.c`` Lua wrappers folded
in: the Python API IS the Lua API (PLAN-SPLEV.md phase 1 -- "the 26
selvar operations + the nhlsel constructors, fully tested, no map or
Lua dependency"), which is what the ``dat/*.lua`` level programs call
as ``selection.area(...)`` / ``sel:rndcoord()``.

C provenance (all ``src/selvar.c``):

  selection_new()               14-30     selection_free()             32-44
  selection_clear()             47-62     selection_clone()            64-73
  selection_getbounds()         76-95     selection_recalc_bounds()    98-165
  selection_getpoint()          167-178   selection_setpoint()         180-208
  selection_not()               210-221   selection_filter_percent()   223-245
  selection_filter_mapchar()    247-281   selection_rndcoord()         283-318
  selection_do_grow()           320-367   set_selection_floodfillchk() 371-375
  sel_flood_havepoint()         378-392   selection_floodfill()        394-452
  selection_do_ellipse()        455-538   line_dist_coord()            541-566
  selection_do_gradient()       569-622   selection_do_line()          625-680
  selection_do_randline()       682-723   selection_iterate()          725-743
  selection_is_irregular()      746-760   selection_size_description() 763-778
  selection_from_mkroom()       780-799   selection_force_newsyms()    801-810

and the ``l_selection_*`` wrappers of ``src/nhlsel.c`` (57-1051), whose
argument shapes the method shapes below follow:

  new / clone / get / set / numpoints / negate / percentage / rndcoord /
  line / randline / rect / fillrect (== area) / grow / filter_mapchar /
  match / floodfill / circle / ellipse / gradient / iterate / bounds /
  room / describe_size, plus the metatable operators ``&`` ``|`` ``^``
  ``-`` (C's ``__band`` / ``__bor`` / ``__bxor`` / ``__sub``); ``~``
  (``__bnot``) is ``negate``.

The helpers the selection code calls are folded in too:

  src/sp_lev.c     match_maptyps() 217-224, random_wdir() 4588-4592,
                   floodfillchk_match_under() 4596-4600,
                   set_floodfillchk_match_under() 4602-4607,
                   floodfillchk_match_accessible() 4609-4615
  src/hacklib.c    dist2() 672-678
  include/sp_lev.h W_RANDOM / W_NORTH / W_SOUTH / W_EAST / W_WEST /
                   W_ANY (9-14), SEL_GRADIENT_RADIAL / _SQUARE (63-64)
  src/cmd.c        isok() 4334-4338 (x 1..wid-1, y 0..hei-1: column 0 is
                   the reserved border)
  src/rect.c       rect_bounds() 134-140 (the operators' bounding box)

Cloning vs. mutating is C's, per wrapper: ``line`` / ``rect`` /
``fillrect`` / ``randline`` / ``grow`` / ``negate`` / ``percentage`` /
``filter_mapchar`` / the operators return a NEW ``Selection`` (C clones
the receiver first), whereas ``set`` / ``circle`` / ``ellipse`` /
``gradient`` mutate the receiver and return it (C's wrappers do not
clone those).

Coordinates are ABSOLUTE level coordinates (``isok``: x in 1..wid-1, y
in 0..hei-1).  C's Lua wrapper runs every coordinate through
``get_location_coord()`` (sp_lev.c), which applies the open-room /
xstart-ystart FRAME and the ``-1,-1`` random packing; pyhack makes that
an explicit frame argument of ``core.mapfrag.get_location_coord``
(PLAN-SPLEV.md phase 2, "never an ambient variable") so the des layer
(phase 3) converts once and hands this module absolute points.

The map-fragment constructor ``Selection.match()`` (nhlsel.c 681-720)
is LIVE: it reads ``core.mapfrag`` (PLAN-SPLEV.md phase 2), imported
inside the method because ``core.mapfrag`` itself imports
``match_maptyps`` from this module.

Documented divergences (planned, not accidental):

  - the C bitmap stores ``char`` point values biased by one
    (``memset(..., 1)`` is C's empty selection); pyhack stores the 0/1
    point value itself in a ``bytearray``.  The +1 bias is a C
    implementation detail, not an observable;
  - ``selection_force_newsyms()`` calls C's ``newsym_force()``, whose
    glyph-buffer bookkeeping the port does not have: the port calls
    ``core.display.newsym()`` for every set point (the hero-memory
    update is the observable);
  - ``line_dist_coord()``'s ``float lu`` is a Python float (double).
    The coordinates live in a small 80x21 box, so the two agree on the
    truncation; the one rounding point is named at the function;
  - the two ambient C hooks -- ``gc.coder->croom`` in
    ``selection_from_mkroom`` and the ``selection_flood_check_func``
    function pointer -- are explicit parameters (the ``room`` argument
    and the ``check`` callable; ``floodfillchk_match_under`` /
    ``floodfillchk_match_accessible`` are the two C predicates);
  - ``selection_rndcoord()`` answers via out-parameters plus a boolean;
    the port returns the point (or ``None`` when the selection is
    empty -- C's ``(-1,-1)``);
  - ``selection_iterate()`` takes a C callback; the port yields the
    points (``iterate()``), the same (x outer, y inner) walk;
  - C's ``selection_setpoint()`` writes ``(char)(c + 1)`` into a flat
    ``char *`` -- the port's ``map`` holds 0/1 and ``setpoint`` clamps a
    truthy ``c`` to 1 (C only ever passes 0 or 1).
"""

from __future__ import annotations

from typing import Callable, Iterator, List, Optional, Tuple

from .mklev import Rect
from .types import TerrainType, accessible, is_stwall

# C: sp_lev.h 9-14 -- the wall-direction mask of selection_do_grow().
W_RANDOM = -1
W_NORTH = 1
W_SOUTH = 2
W_EAST = 4
W_WEST = 8
W_ANY = W_NORTH | W_SOUTH | W_EAST | W_WEST

# C: sp_lev.h 63-64 -- the gradient types.
SEL_GRADIENT_RADIAL = 0
SEL_GRADIENT_SQUARE = 1

# C: sp_lev.c 4590 -- random_wdir()'s table (C's order).
_WDIRS = (W_NORTH, W_SOUTH, W_EAST, W_WEST)


def _isok(sel: "Selection", x: int, y: int) -> bool:
    """C: isok() (cmd.c 4334-4338) on the selection's own extent: column 0
    is the reserved border, so x runs 1..wid-1 and y 0..hei-1."""
    return 1 <= x < sel.wid and 0 <= y < sel.hei


def match_maptyps(typ: TerrainType, levltyp: TerrainType) -> bool:
    """C: sp_lev.c#match_maptyps (217-224) -- does the selection/map
    type ``typ`` match the map's ``levltyp``?

    ``MATCH_WALL`` matches any wall-or-stone square; a ``typ`` that is
    NOT a concrete type (``MAX_TYPE`` / ``INVALID_TYPE``: C's
    transparency) matches everything; otherwise it is equality."""
    if typ == TerrainType.MATCH_WALL and not is_stwall(levltyp):
        return False
    if typ < TerrainType.MAX_TYPE and typ != levltyp:
        return False
    return True


def random_wdir(rng) -> int:
    """C: sp_lev.c#random_wdir (4588-4592) -- one of the four W_* dirs
    (the ``rn2(4)`` draw the W_RANDOM grow spends)."""
    return _WDIRS[rng.rn2(4)]


def _dist2(x0: int, y0: int, x1: int, y1: int) -> int:
    """C: hacklib.c#dist2 (672-678) -- the square of the distance."""
    dx = x0 - x1
    dy = y0 - y1
    return dx * dx + dy * dy


def _line_dist_coord(x1: int, y1: int, x2: int, y2: int, x3: int, y3: int) -> int:
    """C: selvar.c#line_dist_coord (541-566) -- the square of the
    distance from the segment (x1,y1)-(x2,y2) to the point (x3,y3).

    C's ``lu`` is a 32-bit ``float``; pyhack's float is a double.  The
    coordinates are small integers in a win 80x21 box, so the truncation
    into C's ``long x`` / ``long y`` lands on the same integer (the one
    rounding point of the port; the tests pin the single-point and
    midpoint cases)."""
    px = x2 - x1
    py = y2 - y1
    if x1 == x2 and y1 == y2:
        return _dist2(x1, y1, x3, y3)
    s = px * px + py * py
    lu = ((x3 - x1) * px + (y3 - y1) * py) / s
    if lu > 1:
        lu = 1
    elif lu < 0:
        lu = 0
    x = int(x1 + lu * px)
    y = int(y1 + lu * py)
    dx = x - x3
    dy = y - y3
    return dx * dx + dy * dy


class Selection:
    """C: struct selectionvar (hack.h 776-781) -- a ``wid`` x ``hei``
    point set with a cached bounding rectangle.

    ``map`` is one byte per square in row-major order (C's ``char *map``,
    the point value 0/1); ``bounds`` is the cached ``NhRect`` and
    ``bounds_dirty`` the flag that says it must be recomputed.  C's own
    contract is kept verbatim: ``setpoint()`` widens the cached box on a
    set (while the box is clean) and only MARKS it dirty on a clear --
    ``getbounds()`` does the expensive scan."""

    def __init__(self, wid: int, hei: int) -> None:
        self.wid = wid
        self.hei = hei
        self.map = bytearray(wid * hei)
        # C: selection_new() -- bounds.lx = COLNO / ly = ROWNO is the
        # "empty" sentinel: selection_getbounds() answers the whole map
        # for it.
        self.bounds = Rect(wid, hei, 0, 0)
        self.bounds_dirty = False

    # ------------------------------------------------------------
    # The point set (selvar.c 167-208)
    # ------------------------------------------------------------

    def getpoint(self, x: int, y: int) -> int:
        """C: selection_getpoint (167-178) -- 1 if the point is in the
        set, 0 if not (and for anything out of bounds)."""
        if x < 0 or y < 0 or x >= self.wid or y >= self.hei:
            return 0
        return self.map[self.wid * y + x]

    def setpoint(self, x: int, y: int, c: int) -> None:
        """C: selection_setpoint (180-208) -- set (c truthy) or clear
        (c false) one point, keeping the cached bounds in step."""
        if x < 0 or y < 0 or x >= self.wid or y >= self.hei:
            return
        idx = self.wid * y + x
        if c and not self.bounds_dirty:
            if self.bounds.lx > x:
                self.bounds.lx = x
            if self.bounds.ly > y:
                self.bounds.ly = y
            if self.bounds.hx < x:
                self.bounds.hx = x
            if self.bounds.hy < y:
                self.bounds.hy = y
        # only set bounds_dirty if changing a point from 1 to 0; if
        # changing a point from 0 to 0, nothing has really changed with
        # the bounds
        elif self.map[idx] != 0:
            self.bounds_dirty = True
        self.map[idx] = 1 if c else 0

    def set(self, x: int, y: int, val: int = 1) -> "Selection":
        """C: nhlsel.c#l_selection_setpoint (158-199) -- the Lua's
        ``sel:set(x, y, val)`` (default val 1), in place; the
        coordinate's frame conversion is the des layer's."""
        self.setpoint(x, y, val)
        return self

    def get(self, x: int, y: int) -> int:
        """C: nhlsel.c#l_selection_getpoint (223-252)."""
        return self.getpoint(x, y)

    def clear(self, val: int = 0) -> None:
        """C: selection_clear (47-62) -- every point becomes val."""
        if val:
            self.map[:] = b"\x01" * (self.wid * self.hei)
            self.bounds = Rect(0, 0, self.wid - 1, self.hei - 1)
        else:
            self.map[:] = bytes(self.wid * self.hei)
            self.bounds = Rect(self.wid, self.hei, 0, 0)
        self.bounds_dirty = False

    def clone(self) -> "Selection":
        """C: selection_clone (64-73)."""
        out = Selection(self.wid, self.hei)
        out.map = bytearray(self.map)
        out.bounds = Rect(
            self.bounds.lx, self.bounds.ly, self.bounds.hx, self.bounds.hy
        )
        out.bounds_dirty = self.bounds_dirty
        return out

    # ------------------------------------------------------------
    # The bounds (selvar.c 76-165)
    # ------------------------------------------------------------

    def recalc_bounds(self) -> None:
        """C: selection_recalc_bounds (98-165) -- the four edge scans,
        only when the cached box is dirty."""
        if not self.bounds_dirty:
            return
        self.bounds = Rect(self.wid, self.hei, 0, 0)
        r = Rect(-1, -1, -1, -1)

        # left
        for x in range(self.wid):
            for y in range(self.hei):
                if self.getpoint(x, y):
                    r.lx = x
                    break
            if r.lx > -1:
                break

        if r.lx > -1:
            # right
            for x in range(self.wid - 1, r.lx - 1, -1):
                for y in range(self.hei):
                    if self.getpoint(x, y):
                        r.hx = x
                        break
                if r.hx > -1:
                    break

            # top
            for y in range(self.hei):
                for x in range(r.lx, r.hx + 1):
                    if self.getpoint(x, y):
                        r.ly = y
                        break
                if r.ly > -1:
                    break

            # bottom
            for y in range(self.hei - 1, r.ly - 1, -1):
                for x in range(r.lx, r.hx + 1):
                    if self.getpoint(x, y):
                        r.hy = y
                        break
                if r.hy > -1:
                    break
            self.bounds = r

        self.bounds_dirty = False

    def getbounds(self) -> Rect:
        """C: selection_getbounds (76-95) -- the bounding rectangle.

        C's empty sentinel (``bounds.lx >= wid``) answers the WHOLE map
        (``0, 0, COLNO-1, ROWNO-1``) -- kept, because every walk below
        relies on it."""
        self.recalc_bounds()
        if self.bounds.lx >= self.wid:
            return Rect(0, 0, self.wid - 1, self.hei - 1)
        return Rect(self.bounds.lx, self.bounds.ly, self.bounds.hx, self.bounds.hy)

    def numpoints(self) -> int:
        """C: nhlsel.c#l_selection_numpoints (202-220) -- how many points
        are in the set."""
        rect = self.getbounds()
        ret = 0
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                if self.getpoint(x, y):
                    ret += 1
        return ret

    # ------------------------------------------------------------
    # Set algebra (selvar.c 210-221 + nhlsel.c 259-385)
    # ------------------------------------------------------------

    def negate(self) -> "Selection":
        """C: selection_not (210-221) + nhlsel.c#l_selection_not
        (259-277) -- a CLONE with every point flipped (C's selection_not
        also settles the dirty bounds; the wrapper's ``sel:negate()`` is
        this call, and ``~sel`` the same)."""
        out = self.clone()
        for x in range(out.wid):
            for y in range(out.hei):
                out.setpoint(x, y, 0 if out.getpoint(x, y) else 1)
        # C's selection_not (selvar.c 210-221) ends with
        # selection_getbounds, which RECALCULATES whenever bounds_dirty
        # is set -- and C's selection_setpoint (selvar.c 201-205) marks
        # the bounds dirty on a 1->0 flip.  The port's setpoint cache
        # only marks dirty on a 1->0 flip too, but a flip of a FULL
        # selection turns every point 1->0 and the LAST such flip
        # leaves the box covering only that one square; C's recalc
        # rescans the whole map instead.  Force the same full recalc
        # (the Wave-174 Mon-loca tinplace bug: the negated selection
        # answered an empty bounds rect).
        out.bounds_dirty = True
        out.getbounds()
        return out

    __invert__ = negate

    def _bounds_with(self, other: "Selection") -> Rect:
        """C: rect.c#rect_bounds (134-140) -- the rectangle containing
        both.  NOTE: C's operators read the CACHED ``bounds`` (not
        ``selection_getbounds()``), so a dirty box is used stale --
        kept verbatim."""
        return Rect(
            min(self.bounds.lx, other.bounds.lx),
            min(self.bounds.ly, other.bounds.ly),
            max(self.bounds.hx, other.bounds.hx),
            max(self.bounds.hy, other.bounds.hy),
        )

    def __and__(self, other: "Selection") -> "Selection":
        """C: nhlsel.c#l_selection_and (280-302) -- pointwise AND over
        the pair's bounds (``&``)."""
        rect = self._bounds_with(other)
        out = Selection(self.wid, self.hei)
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                out.setpoint(x, y, self.getpoint(x, y) & other.getpoint(x, y))
        return out

    def __or__(self, other: "Selection") -> "Selection":
        """C: nhlsel.c#l_selection_or (305-328) -- pointwise OR (``|``,
        and C's ``+`` alias)."""
        rect = self._bounds_with(other)
        out = Selection(self.wid, self.hei)
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                out.setpoint(x, y, self.getpoint(x, y) | other.getpoint(x, y))
        out.bounds = rect
        return out

    def __xor__(self, other: "Selection") -> "Selection":
        """C: nhlsel.c#l_selection_xor (331-356) -- pointwise XOR (``~``
        in Lua's metatable)."""
        rect = self._bounds_with(other)
        out = Selection(self.wid, self.hei)
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                out.setpoint(x, y, self.getpoint(x, y) ^ other.getpoint(x, y))
        # this may have created a smaller or irregular selection with
        # bounds_dirty set to true - update its boundaries
        out.recalc_bounds()
        return out

    def __sub__(self, other: "Selection") -> "Selection":
        """C: nhlsel.c#l_selection_sub (360-385) -- points in self but
        not in other: ``(a ^ b) & a``."""
        rect = self._bounds_with(other)
        out = Selection(self.wid, self.hei)
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                a_pt = self.getpoint(x, y)
                b_pt = other.getpoint(x, y)
                out.setpoint(x, y, (a_pt ^ b_pt) & a_pt)
        out.recalc_bounds()
        return out

    # ------------------------------------------------------------
    # Filters (selvar.c 223-281)
    # ------------------------------------------------------------

    def percentage(self, rng, percent: int) -> "Selection":
        """C: selection_filter_percent (223-245) + nhlsel.c 388-402 --
        a new selection keeping each set point on an rn2(100) roll.

        The draw is per SET point (C's ``selection_getpoint(...) &&
        (rn2(100) < percent)`` short-circuit): a sparse selection spends
        one draw per member, not per square of its bounds."""
        ret = Selection(self.wid, self.hei)
        rect = self.getbounds()
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                if self.getpoint(x, y) and rng.rn2(100) < percent:
                    ret.setpoint(x, y, 1)
        return ret

    def filter_mapchar(
        self, map_, typ: TerrainType, lit: int = -2, rng=None
    ) -> "Selection":
        """C: selection_filter_mapchar (247-281) + nhlsel.c 656-678 --
        a new selection of the set points whose TILE matches ``typ``
        (match_maptyps: a TerrainType, MATCH_WALL or MAX_TYPE).

        ``lit`` is C's: -2 (the nhlsel default) ignores the lit bit, -1
        keeps the match on an rn2(2) roll (``rng`` required), 0 / 1
        require the tile's ``lit`` to equal it."""
        ret = Selection(self.wid, self.hei)
        rect = self.getbounds()
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                if not self.getpoint(x, y):
                    continue
                tile = map_.tile_at((x, y))
                if not match_maptyps(typ, tile.typ):
                    continue
                if lit == -1:
                    ret.setpoint(x, y, rng.rn2(2))
                elif lit in (0, 1):
                    if int(tile.lit) == lit:
                        ret.setpoint(x, y, 1)
                else:  # C: default: case -2 -- ignore the lit bit
                    ret.setpoint(x, y, 1)
        return ret

    # ------------------------------------------------------------
    # The shape constructors (selvar.c 283-723)
    # ------------------------------------------------------------

    def rndcoord(self, rng, removeit: bool = False) -> Optional[Tuple[int, int]]:
        """C: selection_rndcoord (283-318) + nhlsel.c 406-428 -- one
        random set point.

        C's two-pass walk: count the members (``idx``), draw
        ``rn2(idx)``, walk to the chosen one.  C answers (-1,-1) + 0
        when there is none; the port returns None."""
        rect = self.getbounds()
        idx = 0
        for dx in range(rect.lx, rect.hx + 1):
            for dy in range(rect.ly, rect.hy + 1):
                if self.getpoint(dx, dy):
                    idx += 1
        if idx:
            c = rng.rn2(idx)
            for dx in range(rect.lx, rect.hx + 1):
                for dy in range(rect.ly, rect.hy + 1):
                    if self.getpoint(dx, dy):
                        if not c:
                            if removeit:
                                self.setpoint(dx, dy, 0)
                            return (dx, dy)
                        c -= 1
        return None

    def grow(self, rng, dir: int = W_ANY) -> "Selection":
        """C: selection_do_grow (320-367) + nhlsel.c 630-652 -- a CLONE
        dilated one square in the W_* mask ``dir`` (W_RANDOM draws
        random_wdir()'s rn2(4) FIRST, C's order)."""
        out = self.clone()
        _do_grow(out, rng, dir)
        return out

    def floodfill(
        self, map_, x: int, y: int, diagonals: bool = False, check=None
    ) -> "Selection":
        """C: selection_floodfill (394-452) + nhlsel.c 725-754 -- a NEW
        selection flooded from (x, y).

        C's default predicate is ``set_floodfillchk_match_under``: the
        start tile's own terrain type (bound here from ``map_`` at
        (x, y), the Lua wrapper's own call); pass ``check`` for another
        predicate (``floodfillchk_match_accessible`` is the C other
        one)."""
        out = Selection(self.wid, self.hei)
        if not _isok(out, x, y):
            return out
        if check is None:
            check = floodfillchk_match_under(map_, map_.tile_at((x, y)).typ)
        _floodfill(out, x, y, diagonals, check)
        return out

    def line(self, x1: int, y1: int, x2: int, y2: int) -> "Selection":
        """C: selection_do_line (625-680) + nhlsel.c 508-527 -- a CLONE
        with the Bresenham line added."""
        out = self.clone()
        _do_line(out, x1, y1, x2, y2)
        return out

    def rect(self, x1: int, y1: int, x2: int, y2: int) -> "Selection":
        """C: nhlsel.c#l_selection_rect (530-552) -- a CLONE with the
        rectangle OUTLINE (C's four calls to selection_do_line)."""
        out = self.clone()
        _do_line(out, x1, y1, x2, y1)
        _do_line(out, x1, y1, x1, y2)
        _do_line(out, x2, y1, x2, y2)
        _do_line(out, x1, y2, x2, y2)
        return out

    def fillrect(self, x1: int, y1: int, x2: int, y2: int) -> "Selection":
        """C: nhlsel.c#l_selection_fillrect (558-584) -- a CLONE with the
        filled rectangle added (C's ``x1 == x2`` single-column arm kept
        verbatim; the Lua's ``selection.area`` is this same function)."""
        out = self.clone()
        if x1 == x2:
            for y in range(y1, y2 + 1):
                out.setpoint(x1, y, 1)
        else:
            for y in range(y1, y2 + 1):
                _do_line(out, x1, y, x2, y)
        return out

    # C: nhlsel.c 994 -- `{ "area", l_selection_fillrect }`
    area = fillrect

    def randline(
        self, rng, x1: int, y1: int, x2: int, y2: int, roughness: int = 7
    ) -> "Selection":
        """C: selection_do_randline (682-723) + nhlsel.c 590-626 -- a
        CLONE with the drunkard's walk added (the wrapper's rec = 12,
        roughness default 7)."""
        out = self.clone()
        _do_randline(out, rng, x1, y1, x2, y2, roughness, 12)
        return out

    def ellipse(
        self, x: int, y: int, a: int, b: int, filled: bool = False
    ) -> "Selection":
        """C: selection_do_ellipse (455-538) + nhlsel.c 809-854 --
        McIlroy's ellipse, IN PLACE (the C wrapper does not clone).

        The C argument dance is kept: the wrapper passes ``!filled`` into
        C's ``filled`` parameter, which the function inverts again."""
        _do_ellipse(self, x, y, a, b, not filled)
        return self

    def circle(self, x: int, y: int, r: int, filled: bool = False) -> "Selection":
        """C: nhlsel.c#l_selection_circle (761-803) -- a circle is the
        ellipse with equal radii, in place."""
        return self.ellipse(x, y, r, r, filled)

    def gradient(
        self,
        rng,
        x: int,
        y: int,
        x2: int,
        y2: int,
        gtyp: int = SEL_GRADIENT_RADIAL,
        mindist: int = 0,
        maxdist: int = 0,
    ) -> "Selection":
        """C: selection_do_gradient (569-622) + nhlsel.c 861-915 -- a
        distance-based random fill, IN PLACE (the C wrapper does not
        clone).

        C's Lua wrapper reads a table; the Python API takes the fields.
        A missing x2 / y2 is the Lua table's default (-1,-1), which the
        wrapper turns into the single centre point (x, y).  One rn2(dofs)
        is drawn per square NOT inside mindist (C's short-circuit)."""
        if x2 == -1 and y2 == -1:
            x2, y2 = x, y
        _do_gradient(self, rng, x, y, x2, y2, gtyp, mindist, maxdist)
        return self

    def match(self, map_, pattern: str) -> "Selection":
        """C: nhlsel.c#l_selection_match (681-720) -- the map-fragment
        constructor.

        A NEW selection over the whole map (C's ``l_selection_new`` ->
        ``selection_new``: COLNO x ROWNO) whose set points are the
        squares where the fragment MATCHES (each point is the fragment's
        centre).  An invalid fragment raises ValueError with C's own
        message (``core.mapfrag.mapfrag_error``).
        """
        from .mapfrag import mapfrag_error, mapfrag_fromstr, mapfrag_match

        mf = mapfrag_fromstr(pattern)
        err = mapfrag_error(mf)
        if err is not None:
            raise ValueError(err)
        assert mf is not None  # mapfrag_error answered None
        sel = Selection(map_.width, map_.height)
        for y in range(sel.hei):
            for x in range(1, sel.wid):
                sel.setpoint(x, y, 1 if mapfrag_match(mf, map_, x, y) else 0)
        # C: selection_recalc_bounds -- the bounds sentinel fix-up
        sel.recalc_bounds()
        return sel

    # ------------------------------------------------------------
    # Walk / describe (selvar.c 725-778)
    # ------------------------------------------------------------

    def iterate(self) -> Iterator[Tuple[int, int]]:
        """C: selection_iterate (725-743) -- C takes a callback; the port
        yields the points in C's walk order (x outer, y inner, only the
        ``isok`` squares)."""
        rect = self.getbounds()
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                if _isok(self, x, y) and self.getpoint(x, y):
                    yield (x, y)

    def is_irregular(self) -> bool:
        """C: selection_is_irregular (746-760) -- is the set not a
        rectangle (a hole, or a ragged edge)?"""
        rect = self.getbounds()
        for x in range(rect.lx, rect.hx + 1):
            for y in range(rect.ly, rect.hy + 1):
                if _isok(self, x, y) and not self.getpoint(x, y):
                    return True
        return False

    def size_description(self) -> str:
        """C: selection_size_description (763-778) + nhlsel.c 961-977 --
        C's own description string ("square 3 by 3")."""
        rect = self.getbounds()
        dx = rect.hx - rect.lx + 1
        dy = rect.hy - rect.ly + 1
        shape = (
            "irregularly shaped"
            if self.is_irregular()
            else ("square" if dx == dy else "rectangular")
        )
        return "%s %i by %i" % (shape, dx, dy)

    def force_newsyms(self, world) -> None:
        """C: selection_force_newsyms (801-810) -- redraw every set point.

        C calls newsym_force(), whose glyph-buffer bookkeeping the port
        does not have: core.display.newsym() IS the port's update.  The
        loop is C's (x from 1 -- column 0 is off limits -- y from 0)."""
        from .display import newsym

        for x in range(1, self.wid):
            for y in range(self.hei):
                if self.getpoint(x, y):
                    newsym(world, (x, y))


# ------------------------------------------------------------
# selection_from_mkroom (selvar.c 780-799) + the flood predicates
# ------------------------------------------------------------


def selection_from_mkroom(map_, room=None) -> Selection:
    """C: selection_from_mkroom (780-799) + nhlsel.c 431-450 -- the
    selection of a room's interior: every square whose ``roomno`` is the
    room's and whose ``edge`` is clear.

    C's ``croom == NULL`` falls back to the coder's open room
    (``gc.coder->croom``); the port takes the room explicitly and
    answers the empty selection for None (the des layer passes the open
    room -- an ambient coder is exactly what the port does not keep)."""
    sel = Selection(map_.width, map_.height)
    if room is None:
        return sel
    rmno = map_.room_of(room)
    for y in range(room.ly, room.hy + 1):
        for x in range(room.lx, room.hx + 1):
            if _isok(sel, x, y):
                tile = map_.tile_at((x, y))
                if not tile.edge and tile.roomno == rmno:
                    sel.setpoint(x, y, 1)
    return sel


def floodfillchk_match_under(map_, typ: int) -> Callable[[int, int], bool]:
    """C: sp_lev.c#floodfillchk_match_under (4596-4600) +
    set_floodfillchk_match_under (4602-4607) -- the predicate "the
    tile's terrain is ``typ``" (the caller binds the START tile's own
    type, which is what the Lua wrapper does)."""

    def check(x: int, y: int) -> bool:
        return int(map_.tile_at((x, y)).typ) == int(typ)

    return check


def floodfillchk_match_accessible(map_) -> Callable[[int, int], bool]:
    """C: sp_lev.c#floodfillchk_match_accessible (4609-4615) -- the
    predicate "the tile is passable" (ACCESSIBLE, or a secret door /
    secret corridor)."""

    def check(x: int, y: int) -> bool:
        typ = map_.tile_at((x, y)).typ
        return accessible(typ) or typ == TerrainType.SDOOR or typ == TerrainType.SCORR

    return check


# ------------------------------------------------------------
# The selvar.c helpers (pure walks on a Selection)
# ------------------------------------------------------------


def _do_grow(ov: Selection, rng, dir: int) -> None:
    """C: selection_do_grow (320-367) -- dilate ``ov`` one square in the
    W_* mask ``dir``."""
    tmp = Selection(ov.wid, ov.hei)
    if dir == W_RANDOM:
        dir = random_wdir(rng)
    rect = ov.getbounds()
    for x in range(max(0, rect.lx - 1), min(ov.wid - 1, rect.hx + 1) + 1):
        for y in range(max(0, rect.ly - 1), min(ov.hei - 1, rect.hy + 1) + 1):
            # note: dir is a mask of multiple directions, but the only
            # way to specify diagonals is by including the two adjacent
            # orthogonal directions, which effectively specifies three-
            # way growth [WEST|NORTH => WEST plus WEST|NORTH plus NORTH]
            if (
                (dir & W_WEST and ov.getpoint(x + 1, y))
                or (
                    (dir & (W_WEST | W_NORTH)) == (W_WEST | W_NORTH)
                    and ov.getpoint(x + 1, y + 1)
                )
                or (dir & W_NORTH and ov.getpoint(x, y + 1))
                or (
                    (dir & (W_NORTH | W_EAST)) == (W_NORTH | W_EAST)
                    and ov.getpoint(x - 1, y + 1)
                )
                or (dir & W_EAST and ov.getpoint(x - 1, y))
                or (
                    (dir & (W_EAST | W_SOUTH)) == (W_EAST | W_SOUTH)
                    and ov.getpoint(x - 1, y - 1)
                )
                or (dir & W_SOUTH and ov.getpoint(x, y - 1))
                or (
                    (dir & (W_SOUTH | W_WEST)) == (W_SOUTH | W_WEST)
                    and ov.getpoint(x + 1, y - 1)
                )
            ):
                tmp.setpoint(x, y, 1)
    rect = tmp.getbounds()
    for x in range(rect.lx, rect.hx + 1):
        for y in range(rect.ly, rect.hy + 1):
            if tmp.getpoint(x, y):
                ov.setpoint(x, y, 1)


def _floodfill(
    ov: Selection, x: int, y: int, diagonals: bool, check: Callable[[int, int], bool]
) -> None:
    """C: selection_floodfill (394-452) -- the stack walk.

    C keeps a (COLNO*ROWNO) stack array of pending squares and
    ``sel_flood_havepoint()`` scans it for a duplicate; the visited set
    is the ``tmp`` selection.  The port's ``stack`` is the same stack
    (a duplicate check by membership, the same ``idx`` semantics: only
    the entries STILL ON the stack count).

    The two ``_isok`` tests (the neighbour push gate and the pop-side
    write) are JOINTLY REDUNDANT -- Wave 149's neuter of either one
    survives, because the other keeps column 0 out (recorded, the
    masked-mutation rule).  The live gate the seam pins bite is the
    ``diagonals`` arm.  The start square's own gate is ``floodfill``'s."""
    tmp = Selection(ov.wid, ov.hei)
    stack: List[Tuple[int, int]] = [(x, y)]
    while stack:
        x, y = stack.pop()
        if _isok(ov, x, y):
            ov.setpoint(x, y, 1)
            tmp.setpoint(x, y, 1)
        offsets = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if diagonals:
            offsets += [(1, 1), (-1, -1), (-1, 1), (1, -1)]
        for ox, oy in offsets:
            mx, my = x + ox, y + oy
            if (
                _isok(ov, mx, my)
                and check(mx, my)
                and not tmp.getpoint(mx, my)
                and (mx, my) not in stack
            ):
                stack.append((mx, my))


def _do_ellipse(ov: Selection, xc: int, yc: int, a: int, b: int, filled: bool) -> None:
    """C: selection_do_ellipse (455-538) -- McIlroy's ellipse algorithm.

    ``filled`` is C's PARAMETER (the function inverts it on entry, then
    outlines when the inverted flag is false) -- the Lua wrapper passes
    ``!filled``, and so does ``Selection.ellipse``."""
    x = 0
    y = b
    a2 = a * a
    b2 = b * b
    crit1 = -(a2 // 4 + a % 2 + b2)
    crit2 = -(b2 // 4 + b % 2 + a2)
    crit3 = -(b2 // 4 + b % 2)
    t = -a2 * y  # e(x+1/2,y-1/2) - (a^2+b^2)/4
    dxt = 2 * b2 * x
    dyt = -2 * a2 * y
    d2xt = 2 * b2
    d2yt = 2 * a2
    width = 1

    filled = not filled

    if not filled:
        while y >= 0 and x <= a:
            ov.setpoint(xc + x, yc + y, 1)
            if x != 0 or y != 0:
                ov.setpoint(xc - x, yc - y, 1)
            if x != 0 and y != 0:
                ov.setpoint(xc + x, yc - y, 1)
                ov.setpoint(xc - x, yc + y, 1)
            if t + b2 * x <= crit1 or t + a2 * y <= crit3:  # e(x+1,y-1/2) / e(x+1/2,y)
                x += 1
                dxt += d2xt
                t += dxt
            elif t - a2 * y > crit2:  # e(x+1/2,y-1) > 0
                y -= 1
                dyt += d2yt
                t += dyt
            else:
                x += 1
                dxt += d2xt
                t += dxt
                y -= 1
                dyt += d2yt
                t += dyt
    else:
        while y >= 0 and x <= a:
            if t + b2 * x <= crit1 or t + a2 * y <= crit3:
                x += 1
                dxt += d2xt
                t += dxt
                width += 2
            elif t - a2 * y > crit2:
                for i in range(width):
                    ov.setpoint(xc - x + i, yc - y, 1)
                if y != 0:
                    for i in range(width):
                        ov.setpoint(xc - x + i, yc + y, 1)
                y -= 1
                dyt += d2yt
                t += dyt
            else:
                for i in range(width):
                    ov.setpoint(xc - x + i, yc - y, 1)
                if y != 0:
                    for i in range(width):
                        ov.setpoint(xc - x + i, yc + y, 1)
                x += 1
                dxt += d2xt
                t += dxt
                y -= 1
                dyt += d2yt
                t += dyt
                width += 2


def _do_gradient(
    ov: Selection,
    rng,
    x: int,
    y: int,
    x2: int,
    y2: int,
    gtyp: int,
    mind: int,
    maxd: int,
) -> None:
    """C: selection_do_gradient (569-622) -- the radial / square
    probability band.  C's ``default: impossible(...)`` arm falls
    through to the radial loop, which is what the ``else`` is."""
    if mind > maxd:
        mind, maxd = maxd, mind

    dofs = maxd * maxd - mind * mind
    if dofs < 1:
        dofs = 1

    if gtyp == SEL_GRADIENT_SQUARE:
        for dx in range(ov.wid):
            for dy in range(ov.hei):
                d1 = _line_dist_coord(x, y, x2, y2, x, dy)
                d2 = _line_dist_coord(x, y, x2, y2, dx, y)
                d3 = _line_dist_coord(x, y, x2, y2, x2, dy)
                d4 = _line_dist_coord(x, y, x2, y2, dx, y2)
                d5 = _line_dist_coord(x, y, x2, y2, dx, dy)
                d0 = min(d5, min(max(d1, d2), max(d3, d4)))

                if d0 <= mind * mind or (
                    d0 <= maxd * maxd and d0 - mind * mind < rng.rn2(dofs)
                ):
                    ov.setpoint(dx, dy, 1)
    else:
        for dx in range(ov.wid):
            for dy in range(ov.hei):
                d0 = _line_dist_coord(x, y, x2, y2, dx, dy)

                if d0 <= mind * mind or (
                    d0 <= maxd * maxd and d0 - mind * mind < rng.rn2(dofs)
                ):
                    ov.setpoint(dx, dy, 1)


def _do_line(ov: Selection, x1: int, y1: int, x2: int, y2: int) -> None:
    """C: selection_do_line (625-680) -- Bresenham's line."""
    if x1 < x2:
        xi = 1
        dx = x2 - x1
    else:
        xi = -1
        dx = x1 - x2
    if y1 < y2:
        yi = 1
        dy = y2 - y1
    else:
        yi = -1
        dy = y1 - y2

    ov.setpoint(x1, y1, 1)

    if not dx and not dy:
        # single point - already all done
        pass
    elif dx > dy:
        ai = (dy - dx) * 2
        bi = dy * 2
        d0 = bi - dx
        while True:
            if d0 >= 0:
                y1 += yi
                d0 += ai
            else:
                d0 += bi
            x1 += xi
            ov.setpoint(x1, y1, 1)
            if x1 == x2:
                break
    else:
        ai = (dx - dy) * 2
        bi = dx * 2
        d0 = bi - dy
        while True:
            if d0 >= 0:
                x1 += xi
                d0 += ai
            else:
                d0 += bi
            y1 += yi
            ov.setpoint(x1, y1, 1)
            if y1 == y2:
                break


def _do_randline(
    ov: Selection,
    rng,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    rough: int,
    rec: int,
) -> None:
    """C: selection_do_randline (682-723) -- the recursive drunkard's
    walk (midpoint displacement)."""
    if rec < 1 or (x2 == x1 and y2 == y1):
        return

    span = max(abs(x2 - x1), abs(y2 - y1))
    if rough > span:
        rough = span

    if rough < 2:
        mx = (x1 + x2) // 2
        my = (y1 + y2) // 2
    else:
        while True:
            dx = rng.rn2(rough) - (rough // 2)
            dy = rng.rn2(rough) - (rough // 2)
            mx = (x1 + x2) // 2 + dx
            my = (y1 + y2) // 2 + dy
            if not (mx > ov.wid - 1 or mx < 0 or my < 0 or my > ov.hei - 1):
                break

    if not ov.getpoint(mx, my):
        ov.setpoint(mx, my, 1)

    rough = (rough * 2) // 3
    rec -= 1

    _do_randline(ov, rng, x1, y1, mx, my, rough, rec)
    _do_randline(ov, rng, mx, my, x2, y2, rough, rec)

    ov.setpoint(x2, y2, 1)


__all__ = [
    "Selection",
    "SEL_GRADIENT_RADIAL",
    "SEL_GRADIENT_SQUARE",
    "W_ANY",
    "W_EAST",
    "W_NORTH",
    "W_RANDOM",
    "W_SOUTH",
    "W_WEST",
    "floodfillchk_match_accessible",
    "floodfillchk_match_under",
    "match_maptyps",
    "random_wdir",
    "selection_from_mkroom",
]
