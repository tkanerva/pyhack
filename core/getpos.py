"""The coordinate prompt: pick a map location (port of src/getpos.c).

C's ``getpos()`` walks a cursor over the map with the movement keys --
the blessed scroll of fire's explosion centre, the scroll of
teleportation's controlled destination and the farlook cursor all ask
through it.  The port takes the file in its two halves (the split
botl.c took):

- the **data model** -- this module: the ``GLOC_*`` location classes and
  their ``gloc_descr[][]`` texts, the ``GFILTER_*`` target filters and
  their ``gloc_filtertxt[]`` suffixes, the ``GPCOORDS_*``
  ``whatis_coord`` formats (flag.h 177-181), the four look modes a pick
  key answers (hack.h 543-546, ``LOOK_TRADITIONAL`` .. ``LOOK_VERBOSE``)
  and the default getpos key bindings (cmd.c 3176-3198); and the pure
  helpers: the direction pair ``xytodir`` / ``directionname`` (cmd.c
  3855 / 4321), ``dxdy_to_dist_descr``, ``coord_desc``,
  ``truncate_to_map``, ``cmp_coord_distu``,
  ``gloc_filter_classify_glyph`` and the ``gloc_filter_*`` flood fill,
  ``known_vibrating_square_at``, ``gather_locs_interesting`` /
  ``gather_locs``, ``mapxy_valid``, the hilite state pair
  ``getpos_sethilite`` / ``getpos_toggle_hilite_state``,
  ``getpos_getvalids_selection`` and ``getpos_refresh``;
- the **prompt** -- also this module: ``getpos_begin`` / ``getpos_key``,
  the ``readchar_poskey`` cursor loop's key handling (getpos.c
  770-1167) as a pure step machine (one key in, one ``GetposStep``
  out); ``ui/prompts.py``'s ``COORD`` question drives it and both
  front-ends answer through the shared ladder.  The ``?`` help window,
  the candidate menu and the cursor's automatic description stay
  ledger rows below.

The state is ``core.types.GetposState`` (``World.getpos_state``): C's
file-level statics -- the two callbacks (``getpos_hilitefunc`` /
``getpos_getvalid``), the hilite state pair, the area filter's
selection and its match glyph, and the cursor square (``gg.getposx`` /
``gg.getposy``).

The options C reads (``iflags.getloc_filter`` / ``getloc_usemenu`` /
``getloc_moveskip`` / ``getloc_travelmode`` / ``getpos_coords`` /
``autodescribe`` / ``bgcolors``) are keyword arguments with C's
defaults: the port has no option system yet (the ``options`` token).

Adaptations (documented, not bugs):

- the port's object glyph block is one glyph per object CLASS
  (core.glyph's docstring), so C's ``GLOC_OBJS`` exclusion of BOULDER
  and ROCK becomes the ROCK class's own glyph (a boulder drops out, and
  so does everything else in that class -- statues, the iron ball and
  chain, the venoms), while the gem-class ``ROCK`` cannot be told from
  any other gem;
- the port's monster glyph block is the single ``GLYPH_MONSTER``
  sentinel (core.glyph), so C's long-worm-tail glyph exclusion reads
  the worm instead: a worm shown on a square that is not its head stands
  on one of its ``Wseg`` tail segments (core.worm);
- C's ``u.dx`` / ``u.dy`` (the hero's last move direction, which the
  area filter uses to pick the side of a doorway) are parameters: the
  port's hero carries no last-move delta;
- C's ``gc.Cmd.spkeys`` are configurable; the port has no key-binding
  system, so the default keys are the module constants below;
- C's ``GLOC_EXPLORE`` arm's ``!glyph_is_nothing(glyph_to_cmap(glyph))``
  is dead (a cmap index is never GLYPH_NOTHING); the port keeps the
  shape, like the other dead C clauses it carries.

The ledger rows for the deferred half (the prompt loop and the windows):

  SKIP: getpos.c 44-63 — needs map-display — getpos_sethilite's valid-location selection refresh (map_frame_color + selection_force_newsyms; the port paints no highlight)
  SKIP: getpos.c 136-307 — needs menu — getpos_help_keyxhelp / getpos_help (the '?' help window text)
  SKIP: getpos.c 639-662 — needs map-display — auto_describe (do_screen_description's what-is text for the cursor square)
  SKIP: getpos.c 664-725 — needs menu — getpos_menu (the PICK_ONE menu of candidate locations)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from functools import cmp_to_key
from typing import Callable, List, Optional, Tuple

from .display import back_to_glyph, docrt, glyph_at, trap_at
from .glyph import (
    CMAP_CHARS,
    Cmap,
    glyph_is_cmap,
    glyph_is_monster,
    glyph_is_nothing,
    glyph_is_object,
    glyph_is_unexplored,
    glyph_to_cmap,
    is_cmap_corr,
    is_cmap_door,
    is_cmap_drawbridge,
    is_cmap_engraving,
    is_cmap_furniture,
    is_cmap_lava,
    is_cmap_room,
    is_cmap_trap,
    is_cmap_wall,
    is_cmap_water,
    objclass_to_glyph,
)
from .mkmaze import invocation_pos
from .objects_defs import ObjClass
from .selection import Selection
from .types import Pos, TrapType, World, is_door
from .vision import can_see

# ============================================================
# What the cursor looks for (C: flag.h 595-602, 184-188)
# ============================================================

GLOC_MONS = 0
GLOC_OBJS = 1
GLOC_DOOR = 2
GLOC_EXPLORE = 3
GLOC_INTERESTING = 4
GLOC_VALID = 5
NUM_GLOCS = 6

GFILTER_NONE = 0
GFILTER_VIEW = 1
GFILTER_AREA = 2
NUM_GFILTER = 3

# C: flag.h 177-181 -- the whatis_coord option's values (a one-char code)
GPCOORDS_NONE = "n"
GPCOORDS_MAP = "m"
GPCOORDS_COMPASS = "c"
GPCOORDS_COMFULL = "f"
GPCOORDS_SCREEN = "s"

# C: enum lookmode (hack.h 543-546) -- what a pick key answers
LOOK_TRADITIONAL = 0  # '.' -- ask about "more info?"
LOOK_QUICK = 1  # ',' -- skip "more info?"
LOOK_ONCE = 2  # ';' -- skip and stop looping
LOOK_VERBOSE = 3  # ':' -- show more info w/o asking

# C: getpos.c 117-128 -- gloc_descr[gloc][0..3]: the "You cannot %s %s."
# noun, the menu's "Pick %s" noun, and the help text's two forms
# ("move the cursor to %s" / "get a menu of %s").
GLOC_DESCR: Tuple[Tuple[str, str, str, str], ...] = (
    ("any monsters", "monster", "next/previous monster", "monsters"),
    ("any items", "item", "next/previous object", "objects"),
    ("any doors", "door", "next/previous door or doorway", "doors or doorways"),
    (
        "any unexplored areas",
        "unexplored area",
        "unexplored location",
        "locations next to unexplored locations",
    ),
    (
        "anything interesting",
        "interesting thing",
        "anything interesting",
        "anything interesting",
    ),
    ("any valid locations", "valid location", "valid location", "valid locations"),
)

# C: getpos.c 130-134 -- gloc_filtertxt[]
GLOC_FILTERTXT: Tuple[str, ...] = ("", " in view", " in this area")

# ============================================================
# The default getpos key bindings (C: cmd.c 3176-3198, spkeys_binds[])
# ============================================================

# C: getpos.c 773-780's pick_chars_def[] -- the four pick keys in the
# order C scans them: the INDEX is the look mode the key answers.
PICK_KEYS: Tuple[str, ...] = (".", ",", ";", ":")

# C: getpos.c 781-794's mMoOdDxX_def[] with cmd.c's default bindings:
# the twelve next/previous keys, two per GLOC_* class (the class is the
# index // 2, next is the even half).
GLOC_KEYS: Tuple[str, ...] = (
    "m",
    "M",  # GLOC_MONS
    "o",
    "O",  # GLOC_OBJS
    "d",
    "D",  # GLOC_DOOR
    "x",
    "X",  # GLOC_EXPLORE
    "a",
    "A",  # GLOC_INTERESTING
    "z",
    "Z",  # GLOC_VALID
)

GETPOS_SELF_KEY = "@"
GETPOS_HELP_KEY = "?"
GETPOS_SHOWVALID_KEY = "$"
GETPOS_AUTODESC_KEY = "#"
GETPOS_LIMITVIEW_KEY = '"'
GETPOS_MOVESKIP_KEY = "*"
GETPOS_MENU_KEY = "!"

# C: cmd.c 3354's sdir[] -- the movement keystrokes the cursor walks
# with (the vi set; the port's Direction delta table).
MOVE_KEYS = {
    "h": (-1, 0),
    "j": (0, 1),
    "k": (0, -1),
    "l": (1, 0),
    "y": (-1, -1),
    "u": (1, -1),
    "b": (-1, 1),
    "n": (1, 1),
}

# C: getpos.c 169-170's fastmovemode[] (the run / rush step)
FAST_MOVE_DISTANCE = 8

# ============================================================
# The hilite state (C: getpos.c 30-38)
# ============================================================


class HiliteState(IntEnum):
    """C: enum getposHiliteState (getpos.c 30-34) -- what the cursor's
    valid-location highlight is drawn with."""

    NORMAL_MAP = 0
    GOODPOS_SYMBOL = 1
    BACKGROUND = 2


# ============================================================
# The direction pair (C: cmd.c 3855 / 4321) and the coordinate texts
# ============================================================

# C: hack.h 639-655 -- the movement direction codes
DIR_ERR = -1
DIR_W = 0
DIR_NW = 1
DIR_N = 2
DIR_NE = 3
DIR_E = 4
DIR_SE = 5
DIR_S = 6
DIR_SW = 7
DIR_DOWN = 8
DIR_UP = 9
N_DIRS = 8
N_DIRS_Z = 10

# C: decl.c 77-79 -- xdir[] / ydir[] (the zdir[] pair is up / down and
# never comes from an x,y delta)
XDIR: Tuple[int, ...] = (-1, -1, 0, 1, 1, 1, 0, -1, 0, 0)
YDIR: Tuple[int, ...] = (0, -1, -1, -1, 0, 1, 1, 1, 0, 0)

# C: cmd.c 4321-4331 -- directionname[]
DIRECTION_NAMES: Tuple[str, ...] = (
    "west",
    "northwest",
    "north",
    "northeast",
    "east",
    "southeast",
    "south",
    "southwest",
    "down",
    "up",
)

# C: getpos.c 568-572 -- the short / full compass words for the
# distance form ("2n,4w" / "2 north,4 west")
_DIST_WORDS: Tuple[Tuple[str, str], ...] = (
    ("n", "north"),
    ("s", "south"),
    ("w", "west"),
    ("e", "east"),
)


def _sgn(value: int) -> int:
    """C: sgn(x) -- -1, 0 or 1."""
    if value > 0:
        return 1
    return -1 if value < 0 else 0


def xytodir(x: int, y: int) -> int:
    """C: xytodir (cmd.c 3855-3863) -- the direction index of an x,y
    delta, or DIR_ERR for anything that is not a unit step."""
    for dd in range(N_DIRS):
        if x == XDIR[dd] and y == YDIR[dd]:
            return dd
    return DIR_ERR


def directionname(dir_: int) -> str:
    """C: directionname (cmd.c 4321-4331) -- "west" .. "up", or
    "invalid" for a code that is no direction."""
    if dir_ < 0 or dir_ >= N_DIRS_Z:
        return "invalid"
    return DIRECTION_NAMES[dir_]


def dxdy_to_dist_descr(dx: int, dy: int, fulldir: bool = False) -> str:
    """C: dxdy_to_dist_descr (getpos.c 556-589) -- "here" for no delta,
    the compass name for a unit step, else the distance form ("2n,4w",
    or "2 north,4 west" with ``fulldir``).  C clamps a giant delta to
    9999 (its buffer guard); the port keeps the clamp."""
    if not dx and not dy:
        return "here"
    dst = xytodir(dx, dy)
    if dst != DIR_ERR:
        return directionname(dst)
    full = 1 if fulldir else 0
    buf = ""
    if dy:
        if abs(dy) > 9999:
            dy = _sgn(dy) * 9999
        buf += f"{abs(dy)}{_DIST_WORDS[dy > 0][full]}"
        if dx:
            buf += ","
    if dx:
        if abs(dx) > 9999:
            dx = _sgn(dx) * 9999
        buf += f"{abs(dx)}{_DIST_WORDS[2 + (dx > 0)][full]}"
    return buf


def coord_desc(world: World, x: int, y: int, cmode: str = GPCOORDS_NONE) -> str:
    """C: coord_desc (getpos.c 594-635) -- a location in the
    ``whatis_coord`` formats: "" (none), "(3s,2e)" (compass),
    "(3 south,2 east)" (comfull), "<x,y>" (map), "[rr,cc]" (screen).

    C measures the compass / comfull forms from the hero (``u.ux`` /
    ``u.uy``) and the screen form's field widths from ROWNO / COLNO;
    the port's ROWNO / COLNO are the World's map's."""
    hero = world.hero_or_none
    hx, hy = hero.pos if hero is not None else (0, 0)
    if cmode in (GPCOORDS_COMFULL, GPCOORDS_COMPASS):
        descr = dxdy_to_dist_descr(x - hx, y - hy, cmode == GPCOORDS_COMFULL)
        return f"({descr})"
    if cmode == GPCOORDS_MAP:
        # upper left corner of the map is <1,0>
        return f"<{x},{y}>"
    if cmode == GPCOORDS_SCREEN:
        # C 625-631: two-digit fields while the map's rows / columns stay
        # under 100 (the usual 21x80 map), three otherwise; the map's
        # line 0 is screen row 2 and map column 1 is screen column 1.
        rows = world.map.height - 1 + 2
        cols = world.map.width - 1
        rwf = "02" if rows < 100 else "03"
        cwf = "02" if cols < 100 else "03"
        return f"[{y + 2:{rwf}d},{x:{cwf}d}]"
    return ""


def truncate_to_map(cx: int, cy: int, dx: int, dy: int, map_) -> Pos:
    """C: truncate_to_map (getpos.c 728-748) -- step (cx, cy) by (dx, dy),
    clamping at the map's edge; a diagonal loses the component the edge
    ate (C's "diagonal moves complicate this").  x runs 1..COLNO-1 and y
    0..ROWNO-1, as C's isok() has them."""
    if cx + dx < 1:
        dy -= _sgn(dy) * (1 - (cx + dx))
        dx = 1 - cx
    elif cx + dx > map_.width - 1:
        dy += _sgn(dy) * ((map_.width - 1) - (cx + dx))
        dx = (map_.width - 1) - cx
    if cy + dy < 0:
        dx -= _sgn(dx) * (0 - (cy + dy))
        dy = 0 - cy
    elif cy + dy > map_.height - 1:
        dx += _sgn(dx) * ((map_.height - 1) - (cy + dy))
        dy = (map_.height - 1) - cy
    return (cx + dx, cy + dy)


def cmp_coord_distu(c1: Pos, c2: Pos, hero_pos: Pos) -> int:
    """C: cmp_coord_distu (getpos.c 311-329) -- the qsort comparator the
    location list is ordered with: nearest first (C's max(|dx|,|dy|)
    distance), ties by y then x.  The hero's own square (distance 0) is
    therefore always first, which is what makes the cycling wrap there."""
    d1 = max(abs(hero_pos[0] - c1[0]), abs(hero_pos[1] - c1[1]))
    d2 = max(abs(hero_pos[0] - c2[0]), abs(hero_pos[1] - c2[1]))
    if d1 == d2:
        if c1[1] != c2[1]:
            return c1[1] - c2[1]
        return c1[0] - c2[0]
    return d1 - d2


# ============================================================
# The area filter's flood fill (C: getpos.c 340-419)
# ============================================================


def gloc_filter_classify_glyph(glyph: int) -> int:
    """C: gloc_filter_classify_glyph (getpos.c 340-361) -- the terrain
    class the flood fill calls "the same area": 1 floor / furniture,
    2 wall / tree, 3 corridor, 4 water, 5 lava, 0 anything else."""
    if not glyph_is_cmap(glyph):
        return 0
    c = glyph_to_cmap(glyph)
    if is_cmap_room(c) or is_cmap_furniture(c):
        return 1
    if is_cmap_wall(c) or c == Cmap.S_tree:
        return 2
    if is_cmap_corr(c):
        return 3
    if is_cmap_water(c):
        return 4
    if is_cmap_lava(c):
        return 5
    return 0


def gloc_filter_floodfill_matcharea(world: World, x: int, y: int) -> bool:
    """C: gloc_filter_floodfill_matcharea (getpos.c 363-379) -- is this
    square part of the area the flood started in?  A square the hero has
    never seen (seenv 0) never matches."""
    state = world.getpos_state
    if not world.map.tile_at((x, y)).seenv:
        return False
    glyph = back_to_glyph(world, (x, y))
    if glyph == state.floodfill_match_glyph:
        return True
    return gloc_filter_classify_glyph(glyph) == gloc_filter_classify_glyph(
        state.floodfill_match_glyph
    )


def gloc_filter_floodfill(world: World, x: int, y: int) -> None:
    """C: gloc_filter_floodfill (getpos.c 381-388) -- flood the area
    filter's selection from (x, y) over squares of the same terrain
    class."""
    state = world.getpos_state
    if state.gloc_filter_map is None:
        state.gloc_filter_map = Selection(world.map.width, world.map.height)
    state.floodfill_match_glyph = back_to_glyph(world, (x, y))
    state.gloc_filter_map = state.gloc_filter_map.floodfill(
        world.map,
        x,
        y,
        False,
        check=lambda mx, my: gloc_filter_floodfill_matcharea(world, mx, my),
    )


def gloc_filter_init(
    world: World, filter_: int = GFILTER_NONE, dx: int = 0, dy: int = 0
) -> None:
    """C: gloc_filter_init (getpos.c 390-409) -- build the area filter's
    selection for this gather_locs() walk when the filter is in use.

    ``dx`` / ``dy`` are C's ``u.dx`` / ``u.dy``: in a doorway the flood
    starts on the side the hero is stepping toward (with no step, C's own
    TODO -- both sides -- is not done either)."""
    if filter_ != GFILTER_AREA:
        return
    state = world.getpos_state
    if state.gloc_filter_map is None:
        state.gloc_filter_map = Selection(world.map.width, world.map.height)
    hx, hy = world.hero.pos
    if is_door(world.map.tile_at((hx, hy)).typ):
        if (dx or dy) and _isok(world.map, hx + dx, hy + dy):
            gloc_filter_floodfill(world, hx + dx, hy + dy)
    else:
        gloc_filter_floodfill(world, hx, hy)


def gloc_filter_done(world: World) -> None:
    """C: gloc_filter_done (getpos.c 411-419) -- drop the area filter's
    selection (C frees it; the port clears the slot)."""
    world.getpos_state.gloc_filter_map = None


# ============================================================
# What the cursor can land on (C: getpos.c 421-554)
# ============================================================


def _isok(map_, x: int, y: int) -> bool:
    """C: isok (cmd.c 4334-4338) -- x is 1..COLNO-1 (column 0 is the
    never-drawn left edge), y is 0..ROWNO-1."""
    return 1 <= x <= map_.width - 1 and 0 <= y <= map_.height - 1


def _is_unexplored_loc(world: World, x: int, y: int) -> bool:
    """C: IS_UNEXPLORED_LOC (getpos.c 331-334) -- a square the hero has
    never seen (its memory glyph is still GLYPH_UNEXPLORED and the seen
    vector is empty)."""
    if not _isok(world.map, x, y):
        return False
    tile = world.map.tile_at((x, y))
    return glyph_is_unexplored(tile.glyph) and not tile.seenv


def _same_area(world: World, x: int, y: int) -> bool:
    """C: GLOC_SAME_AREA (getpos.c 336-338) -- is the square in the area
    filter's selection?"""
    if not _isok(world.map, x, y):
        return False
    sel = world.getpos_state.gloc_filter_map
    return bool(sel is not None and sel.getpoint(x, y))


def _worm_tail_at(world: World, x: int, y: int) -> bool:
    """C excludes the long worm's two TAIL glyphs from GLOC_MONS
    (getpos.c 458-460).  The port's monster glyph is one sentinel, so
    the test reads the worm itself: a worm shown on a square that is not
    its head stands on one of its Wseg tail segments (core.worm)."""
    mon = world.monster_at((x, y))
    return bool(mon is not None and mon.wormno and mon.pos != (x, y))


def known_vibrating_square_at(world: World, x: int, y: int) -> bool:
    """C: known_vibrating_square_at (getpos.c 421-433) -- the genuine
    vibrating square (the invocation position, not a wizard-mode fake)
    once the hero knows the trap."""
    if invocation_pos(world, world.map, (x, y)):
        trap = trap_at(world, (x, y))
        return (
            trap is not None
            and trap.trap_type == TrapType.VIBRATING_SQUARE
            and trap.seen
        )
    return False


def gather_locs_interesting(
    world: World, x: int, y: int, gloc: int, filter_: int = GFILTER_NONE
) -> bool:
    """C: gather_locs_interesting (getpos.c 437-507) -- is (x, y) a
    location the ``gloc`` class asks for?

    C's ``default:`` shares the GLOC_MONS arm, and GLOC_VALID without a
    valid-target callback falls through into GLOC_INTERESTING -- both
    kept.  The GLOC_INTERESTING arm calls the GLOC_DOOR arm first
    (C 488); the port inlines it (the filters have already passed)."""
    if filter_ == GFILTER_VIEW and not can_see(world, (x, y)):
        return False
    if filter_ == GFILTER_AREA and not (
        _same_area(world, x, y)
        or _same_area(world, x - 1, y)
        or _same_area(world, x, y - 1)
        or _same_area(world, x + 1, y)
        or _same_area(world, x, y + 1)
    ):
        return False

    glyph = glyph_at(world, (x, y))
    sym = glyph_to_cmap(glyph) if glyph_is_cmap(glyph) else -1
    valid = world.getpos_state.getvalid

    if gloc == GLOC_OBJS:
        # C 461-464: an object, but not a boulder or a rock.  The port's
        # object glyph block is per CLASS (module docstring), so the
        # exclusion is the ROCK class's glyph.
        return glyph_is_object(glyph) and glyph != objclass_to_glyph(ObjClass.ROCK)
    if gloc == GLOC_DOOR:
        # C 465-469: a door, a drawbridge or the broken-doorway symbol
        return glyph_is_cmap(glyph) and (
            is_cmap_door(sym) or is_cmap_drawbridge(sym) or sym == Cmap.S_ndoor
        )
    if gloc == GLOC_EXPLORE:
        # C 470-481: a walkable doorway / room / corridor next to a
        # square the hero has never seen
        return (
            glyph_is_cmap(glyph)
            # C 472: !glyph_is_nothing(glyph_to_cmap(glyph)) -- dead
            # (a cmap index is never GLYPH_NOTHING); the shape is kept
            and not glyph_is_nothing(glyph_to_cmap(glyph))
            and (
                is_cmap_door(sym)
                or is_cmap_drawbridge(sym)
                or sym == Cmap.S_ndoor
                or is_cmap_room(sym)
                or is_cmap_corr(sym)
            )
            and (
                _is_unexplored_loc(world, x + 1, y)
                or _is_unexplored_loc(world, x - 1, y)
                or _is_unexplored_loc(world, x, y + 1)
                or _is_unexplored_loc(world, x, y - 1)
            )
        )
    if gloc == GLOC_VALID and valid is not None:
        # C 482-484: the caller's own valid-target test
        return bool(valid(x, y))
    if gloc == GLOC_VALID or gloc == GLOC_INTERESTING:
        # C 487-503 (GLOC_VALID without a callback falls through here)
        return (
            # the GLOC_DOOR arm (C 488's recursive call)
            (
                glyph_is_cmap(glyph)
                and (
                    is_cmap_door(sym) or is_cmap_drawbridge(sym) or sym == Cmap.S_ndoor
                )
            )
            or not (
                (
                    glyph_is_cmap(glyph)
                    and (
                        is_cmap_wall(sym)
                        or sym == Cmap.S_tree
                        or sym == Cmap.S_bars
                        or sym == Cmap.S_ice
                        or sym == Cmap.S_air
                        or sym == Cmap.S_cloud
                        or is_cmap_lava(sym)
                        or is_cmap_water(sym)
                        or sym == Cmap.S_ndoor
                        or is_cmap_room(sym)
                        or is_cmap_corr(sym)
                    )
                )
                or glyph_is_nothing(glyph)
                or glyph_is_unexplored(glyph)
            )
            or known_vibrating_square_at(world, x, y)
        )
    # C 454-460: `default:` and GLOC_MONS -- a monster, but not a long
    # worm's tail segment
    return glyph_is_monster(glyph) and not _worm_tail_at(world, x, y)


def gather_locs(world: World, gloc: int, filter_: int = GFILTER_NONE) -> List[Pos]:
    """C: gather_locs (getpos.c 512-554) -- every location the ``gloc``
    class asks for, nearest first.

    The hero's own square is always included (C's ``u_at`` test), so the
    list is never empty and its first entry is always where the cursor
    returns to after cycling through all the targets."""
    gloc_filter_init(world, filter_)
    hero_pos = world.hero.pos
    locs: List[Pos] = []
    for x in range(1, world.map.width):
        for y in range(world.map.height):
            if (x, y) == hero_pos or gather_locs_interesting(
                world, x, y, gloc, filter_
            ):
                locs.append((x, y))

    def _cmp(a: Pos, b: Pos) -> int:
        return cmp_coord_distu(a, b, hero_pos)

    locs.sort(key=cmp_to_key(_cmp))
    gloc_filter_done(world)
    return locs


def mapxy_valid(world: World, x: int, y: int) -> bool:
    """C: mapxy_valid (getpos.c 93-99) -- does the installed valid-target
    callback accept (x, y)?  No callback, no valid location."""
    valid = world.getpos_state.getvalid
    if valid is not None:
        return bool(valid(x, y))
    return False


def getpos_getvalids_selection(
    sel: Optional[Selection], validf: Optional[Callable[[int, int], bool]]
) -> None:
    """C: getpos_getvalids_selection (getpos.c 101-115) -- mark every
    square the valid-target callback accepts in ``sel`` (C's loop starts
    at x = 1: column 0 is the never-used left edge).  It is the selection
    the window port's hilite half paints -- the ledger row above."""
    if sel is None or validf is None:
        return
    for x in range(1, sel.wid):
        for y in range(sel.hei):
            if validf(x, y):
                sel.setpoint(x, y, 1)


# ============================================================
# The hilite state (C: getpos.c 40-91, 750-766)
# ============================================================


def getpos_sethilite(
    world: World,
    hilitef: Optional[Callable[[bool], None]],
    getvalidf: Optional[Callable[[int, int], bool]],
    bgcolors: bool = False,
) -> None:
    """C: getpos_sethilite (getpos.c 40-64) -- install (or clear) the two
    callbacks the cursor honors; changing the valid-target callback
    resets the hilite state to the default.

    C's selection / map_frame_color half is the window port's highlight
    -- the ledger row above."""
    state = world.getpos_state
    old_getvalid = state.getvalid
    default_state = HiliteState.BACKGROUND if bgcolors else HiliteState.NORMAL_MAP
    state.default_hilite_state = int(default_state)
    if getvalidf != old_getvalid:
        state.hilite_state = int(default_state)
    state.hilitefunc = hilitef
    state.getvalid = getvalidf


def getpos_toggle_hilite_state(world: World, bgcolors: bool = False) -> None:
    """C: getpos_toggle_hilite_state (getpos.c 71-91) -- cycle the hilite
    state (two states without the background-colour option, three with
    it), telling the hilite callback when the temporary 'goodpos' symbol
    goes on / off."""
    state = world.getpos_state
    if state.hilite_state == HiliteState.GOODPOS_SYMBOL:
        # currently on, finish
        if state.hilitefunc is not None:
            state.hilitefunc(False)  # tmp_at(DISP_END)
    span = 3 if bgcolors else 2
    state.hilite_state = (int(state.hilite_state) + 1) % span
    getpos_sethilite(world, state.hilitefunc, state.getvalid, bgcolors)
    if state.hilite_state == HiliteState.GOODPOS_SYMBOL:
        # now on, begin
        if state.hilitefunc is not None:
            state.hilitefunc(True)


def getpos_refresh(world: World, bgcolors: bool = False) -> None:
    """C: getpos_refresh (getpos.c 752-766) -- the ^R redraw: drop the
    temporary 'goodpos' symbol, repaint the map, and re-install the
    background highlight when that is the active state."""
    state = world.getpos_state
    if state.hilitefunc and state.hilite_state == HiliteState.GOODPOS_SYMBOL:
        state.hilitefunc(False)
        state.hilite_state = state.default_hilite_state
    docrt(world)
    if state.hilitefunc and state.hilite_state == HiliteState.BACKGROUND:
        getpos_sethilite(world, state.hilitefunc, state.getvalid, bgcolors)


# ============================================================
# The prompt loop (C: getpos.c 770-1167)
# ============================================================

# C: cmd.c 1843-1846 -- the run / rush prefix keys (do_run / do_rush).
# getpos reads the NEXT key after one of them and makes it an 8x move
# (or a moveskip walk when iflags.getloc_moveskip is on).
GETPOS_RUN_KEY = "G"
GETPOS_RUSH_KEY = "g"

# C: getpos.c 945 -- redraw_cmd(c): control-R.
GETPOS_REDRAW_KEY = "\x12"

# C: getpos.c 1040 -- quitchars: the keys that end the loop ("Done.")
# when the caller passed force FALSE.
QUIT_CHARS = " \r\n"

# C: getpos.c 1122-1128 -- the four move keys the unknown-direction
# note names (do_move_west / south / north / east, the port's vi
# MOVE_KEYS) and the pick key it offers last.
GETPOS_NOTE_KEYS: Tuple[str, ...] = ("h", "j", "k", "l")

# C: getpos.c 972-976 -- view_filters[]: the '"' limit-view cycle.
VIEW_FILTERS: Tuple[str, ...] = (
    "Not limiting targets",
    "Limiting targets to those in sight",
    "Limiting targets to those in same area",
)

# the two spellings of ESC the two front-ends send (ui.prompts.CANCEL
# and the bare byte); C's NHKF_ESC.
GETPOS_ESC_KEYS = frozenset({"Escape", "\x1b"})


@dataclass(frozen=True)
class GetposResult:
    """C: ``getpos(coord *ccp, boolean force, const char *goal)``'s answer
    -- the int it returns and the ``coord *ccp`` it fills.

    ``result`` is C's int: the LOOK_* mode of the pick key (0..3), or -1
    for an aborted prompt (ESC -- with x == y == -10, C's own marker),
    or 0 with x == -1, y == 0 for the "Done." arm (a quitchar with
    ``force`` FALSE)."""

    result: int = -1
    x: int = 0
    y: int = 0

    @property
    def ok(self) -> bool:
        """C's ``getpos(...) >= 0``: a location came back."""
        return self.result >= 0


@dataclass(frozen=True)
class GetposStep:
    """One key at the coordinate prompt: one pass of C's loop as data.

    ``result`` is None while the loop goes on; ``lines`` are what C
    would print this pass (a refusal, a toggle's confirmation, the
    "Can't find dungeon feature" line, "Done.")."""

    result: Optional[GetposResult] = None
    lines: Tuple[str, ...] = ()


def getpos_begin(world: World, x: int, y: int, verbose: bool = True) -> List[str]:
    """C: getpos's entry (getpos.c 841-854): the cursor starts at
    (x, y) -- the caller's ``cc`` -- and the "(For instructions type a
    '?')" line is printed (when ``flags.verbose``).

    The goal (C's ``goal``, the ``Move cursor to %s:`` prompt) is the
    question's text in ui.prompts, not loop state."""
    state = world.getpos_state
    state.getposx = x
    state.getposy = y
    lines: List[str] = []
    if verbose:
        lines.append(f"(For instructions type a '{GETPOS_HELP_KEY}')")
    return lines


def _getpos_finish(
    world: World, result: int, x: int, y: int, lines: Tuple[str, ...] = ()
) -> GetposStep:
    """C's exitgetpos (getpos.c 1151-1160): ``ccp->x = cx; ccp->y = cy``
    and the cursor square back to (0, 0)."""
    state = world.getpos_state
    state.getposx = 0
    state.getposy = 0
    return GetposStep(result=GetposResult(result=result, x=x, y=y), lines=lines)


def getpos_key(
    world: World, key: str, force: bool = True, verbose: bool = True
) -> GetposStep:
    """C: one pass of getpos's readchar_poskey loop (getpos.c 859-1150).

    The keys, in C's own order: ESC aborts (``result`` -1, the cursor
    left at C's (-10, -10) marker); the four ``PICK_KEYS`` answer their
    ``LOOK_*`` mode; a movement key walks (a pending run / rush prefix
    turns it into C's rushrun: eight squares, or the glyph-matching
    walk when ``getloc_moveskip`` is set); ``?`` / ^R redraw; ``$``
    toggles the valid-location highlight; ``#`` the automatic
    description; ``"`` the view filter; ``!`` the candidate menu; ``@``
    jumps to the hero; ``*`` the moveskip option; the twelve
    ``GLOC_KEYS`` cycle the gather lists; anything else is the terrain
    symbol walk, the "Unknown direction" line or the "Done." arm.

    The two windows the loop opens are still ledger rows: the ``?``
    help text (136-307), the candidate menu (664-725) and the cursor's
    auto-description (639-662) -- the ``!`` toggle and the menu arm
    keep C's message but open nothing."""
    state = world.getpos_state
    map_ = world.map
    cx, cy = state.getposx, state.getposy
    lines: List[str] = []

    def cont(x: int, y: int) -> GetposStep:
        """C's ``nxtc`` (1143-1149): the cursor moves, the loop goes on."""
        state.getposx = x
        state.getposy = y
        return GetposStep(lines=tuple(lines))

    # C 898-901: the run / rush prefix reads the next key in the same
    # pass; a key-at-a-time ladder remembers the prefix instead
    if state.rushrun:
        rushrun = True
        state.rushrun = False
    elif key in (GETPOS_RUN_KEY, GETPOS_RUSH_KEY):
        state.rushrun = True
        return GetposStep()
    else:
        rushrun = False

    # C 892-897: ESC aborts and leaves cc at C's (-10, -10) marker
    if key in GETPOS_ESC_KEYS:
        return _getpos_finish(world, -1, -10, -10)

    # C 910-913: the pick keys answer the LOOK_* mode of their index
    if key in PICK_KEYS:
        return _getpos_finish(world, PICK_KEYS.index(key), cx, cy)

    # C 914-943: the movement keys (the rush / run prefix goes to the
    # rushrun arm: 8 squares, or the glyph-matching walk)
    if key in MOVE_KEYS:
        dx, dy = MOVE_KEYS[key]
        if rushrun:
            if state.getloc_moveskip:
                glyph = glyph_at(world, (cx, cy))
                stepx, stepy = dx, dy
                while (
                    _isok(map_, cx + stepx, cy + stepy)
                    and glyph == glyph_at(world, (cx + stepx, cy + stepy))
                    and _isok(map_, cx + stepx + dx, cy + stepy + dy)
                    and glyph == glyph_at(world, (cx + stepx + dx, cy + stepy + dy))
                ):
                    stepx += dx
                    stepy += dy
                dx, dy = stepx, stepy
            else:
                dx *= FAST_MOVE_DISTANCE
                dy *= FAST_MOVE_DISTANCE
        nx, ny = truncate_to_map(cx, cy, dx, dy, map_)
        return cont(nx, ny)

    if key == GETPOS_HELP_KEY or key == GETPOS_REDRAW_KEY:
        # C 945-954: the '?' help window is a ledger row (needs menu);
        # the redraw itself is getpos_refresh
        getpos_refresh(world)
        return cont(cx, cy)
    if key == GETPOS_SHOWVALID_KEY:
        # C 955-961: '$' toggles the valid-location highlight
        if state.hilitefunc is not None:
            getpos_toggle_hilite_state(world)
        return cont(cx, cy)
    if key == GETPOS_AUTODESC_KEY:
        # C 962-970: '#' toggles the automatic description
        state.autodescribe = not state.autodescribe
        lines.append(
            "Automatic description "
            f"{'of features under cursor ' if verbose else ''}is "
            f"{'on' if state.autodescribe else 'off'}."
        )
        return cont(cx, cy)
    if key == GETPOS_LIMITVIEW_KEY:
        # C 971-988: '"' cycles the view filter and drops the caches
        state.getloc_filter = (state.getloc_filter + 1) % NUM_GFILTER
        for i in range(NUM_GLOCS):
            state.gloc_lists[i] = None
            state.gloc_index[i] = 0
        lines.append(f"{VIEW_FILTERS[state.getloc_filter]}.")
        return cont(cx, cy)
    if key == GETPOS_MENU_KEY:
        # C 989-996: '!' toggles the candidate-menu option
        state.getloc_usemenu = not state.getloc_usemenu
        lines.append(
            "Using a menu to show possible targets for 'm|M', 'o|O', 'd|D', "
            "and 'x|X'."
            if state.getloc_usemenu
            else "Not using a menu to show possible targets."
        )
        return cont(cx, cy)
    if key == GETPOS_SELF_KEY:
        # C 997-1004: '@' resets the cycles and jumps to the hero
        for i in range(NUM_GLOCS):
            state.gloc_index[i] = 0
        hx, hy = world.hero.pos
        return cont(hx, hy)
    if key == GETPOS_MOVESKIP_KEY:
        # C 1005-1010: '*' toggles fast-move skips over similar terrain
        state.getloc_moveskip = not state.getloc_moveskip
        lines.append(
            f"{'S' if state.getloc_moveskip else 'Not s'}kipping over "
            "similar terrain when fastmoving the cursor."
        )
        return cont(cx, cy)
    if key in GLOC_KEYS:
        # C 1011-1038: the twelve next / previous keys
        gtmp = GLOC_KEYS.index(key)
        gloc = gtmp >> 1
        if state.getloc_usemenu:
            # C's getpos_menu (664-725) is the ledger row: the menu
            # opens nothing, the cursor stays put
            return cont(cx, cy)
        if state.gloc_lists[gloc] is None:
            state.gloc_lists[gloc] = gather_locs(world, gloc, state.getloc_filter)
            state.gloc_index[gloc] = 0
        locs = state.gloc_lists[gloc]
        assert locs is not None  # just gathered
        idx = state.gloc_index[gloc]
        if not (gtmp & 1):
            idx = (idx + 1) % len(locs)
        else:
            idx -= 1
            if idx < 0:
                idx = len(locs) - 1
        state.gloc_index[gloc] = idx
        nx, ny = locs[idx]
        return cont(nx, ny)

    # C 1039-1142: the terrain-symbol walk, the unknown-direction line
    # and (without force) the "Done." arm
    if key not in QUIT_CHARS:
        matching = _matching_cmaps(key)
        if matching:
            found = _find_matching_square(world, matching, key, cx, cy)
            if found is not None:
                return cont(found[0], found[1])
            lines.append(f"Can't find dungeon feature '{key}'.")
            return cont(cx, cy)
        if force:
            note = (
                f"use '{GETPOS_NOTE_KEYS[0]}', '{GETPOS_NOTE_KEYS[1]}', "
                f"'{GETPOS_NOTE_KEYS[2]}', '{GETPOS_NOTE_KEYS[3]}' or "
                f"'{PICK_KEYS[0]}'"
            )
        else:
            note = "aborted"
        lines.append(f"Unknown direction: '{key}' ({note}).")
        return cont(cx, cy)
    if force:
        return cont(cx, cy)
    lines.append("Done.")
    return _getpos_finish(world, 0, -1, 0, tuple(lines))


def _matching_cmaps(key: str) -> List[int]:
    """C: getpos.c 1045-1062 -- the cmap indices a terrain key stands for
    (the walls, rooms, corridors and doors are skipped: they are never
    a 'dungeon feature'; '^' also matches any trap and the engraving
    symbol the engraved corridors).

    C compares against both ``defsyms[sidx].sym`` and ``gs.showsyms``;
    the port has one symbol table (``CMAP_CHARS``, the default
    showsyms), so the two tests collapse into one."""
    matching: List[int] = []
    for sidx in range(len(CMAP_CHARS)):
        if (
            is_cmap_wall(sidx)
            or is_cmap_room(sidx)
            or is_cmap_corr(sidx)
            or is_cmap_door(sidx)
            or sidx == int(Cmap.S_ndoor)
        ):
            continue
        if (
            key == CMAP_CHARS[sidx]
            or (key == "^" and is_cmap_trap(sidx))
            or (key == CMAP_CHARS[int(Cmap.S_engroom)] and is_cmap_engraving(sidx))
        ):
            matching.append(sidx)
    return matching


def _find_matching_square(
    world: World, matching: List[int], key: str, cx: int, cy: int
) -> Optional[Pos]:
    """C: getpos.c 1063-1113 -- the two-pass scan for the next square
    showing one of the ``matching`` cmaps: from just past the cursor to
    the lower right, then from the upper left down to the cursor.

    Each square is tested three ways, in C's order: what is visible now
    (``glyph_at``), the remembered glyph (C's ``levl[x][y].glyph``:
    the port's memory is always on, C's ``flags.hero_memory``, and it
    has no ``iflags.terrainmode``), and -- once ``seenv`` -- the actual
    terrain's glyph (``back_to_glyph``).  C's '~' arm answers the known
    vibrating square."""
    map_ = world.map
    for pass_ in (0, 1):
        lo_y = cy if pass_ == 0 else 0
        hi_y = map_.height - 1 if pass_ == 0 else cy
        for ty in range(lo_y, hi_y + 1):
            lo_x = cx + 1 if (pass_ == 0 and ty == lo_y) else 1
            hi_x = cx if (pass_ == 1 and ty == hi_y) else map_.width - 1
            for tx in range(lo_x, hi_x + 1):
                k = glyph_at(world, (tx, ty))
                if glyph_is_cmap(k) and glyph_to_cmap(k) in matching:
                    return (tx, ty)
                k = map_.tile_at((tx, ty)).glyph
                if glyph_is_cmap(k) and glyph_to_cmap(k) in matching:
                    return (tx, ty)
                if key == "~" and known_vibrating_square_at(world, tx, ty):
                    return (tx, ty)
                if map_.tile_at((tx, ty)).seenv:
                    k = back_to_glyph(world, (tx, ty))
                    if glyph_is_cmap(k) and glyph_to_cmap(k) in matching:
                        return (tx, ty)
    return None
