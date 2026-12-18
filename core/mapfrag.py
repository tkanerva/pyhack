"""The map-fragment reader, the map-character legend and the coordinate
frame (PLAN-SPLEV.md phase 2).

C provenance:

  src/nhlua.c    char2typ[] (334-373: the 34-entry legend, in C's
                 order -- '-' twelve times for the wall family, 'B' the
                 boundary hack, 'w' / 'x' the match_maptyps wildcards),
                 splev_chr2typ (375-384), check_mapchr (386-392),
                 splev_typ2chr (394-403)
  src/sp_lev.c   reset_xystart_size (205-212), mapfrag_fromstr
                 (226-253), mapfrag_free (255-263), mapfrag_get
                 (265-272), mapfrag_canmatch (274-278), mapfrag_error
                 (280-295), mapfrag_match (297-312), get_location
                 (1201-1269), set_ok_location_func (1273-1277),
                 is_ok_location (1279-1308), pm_good_location
                 (1310-1314), get_unpacked_coord (1316-1334),
                 get_location_coord (1336-1353), get_room_loc
                 (1359-1378), get_free_room_loc (1384-1404),
                 pm_to_humidity (1883-1899), cvt_to_abscoord
                 (4781-4798), cvt_to_relcoord (4802-4812)
  src/hacklib.c  str_lines_maxlen (251-272), stripdigits (520-531)
  src/dbridge.c  is_pool (45-59), is_lava (61-74) -- the port reads
                 core.types.is_pool / is_lava (the terrain test; C's
                 is_moat / drawbridge-mask arms wait for the drawbridge)
  src/decl.c     x_maze_max (840) = (COLNO - 1) & ~1, y_maze_max (853)
  src/cmd.c      isok() (4334-4338: column 0 is the off-limits border)
  include/sp_lev.h  MAP_X_LIM / MAP_Y_LIM (17-18), SP_COORD_IS_RANDOM
                 (66), DRY .. SPACELOC (69-75), SP_COORD_X /
                 SP_COORD_Y / SP_COORD_PACK / SP_COORD_PACK_RANDOM
                 (82-85), struct sp_coder (87-98), struct mapfragment
                 (203-206)

The four pieces:

  1. the legend -- ``CHAR2TYP`` and its two lookups ``splev_chr2typ`` /
     ``splev_typ2chr``, plus ``check_mapchr``;
  2. ``MapFragment`` -- ``mapfrag_fromstr`` (digit stripping, the
     width / height count), ``mapfrag_get``, ``mapfrag_canmatch`` (odd
     width AND height), ``mapfrag_error`` (C's three exact strings) and
     ``mapfrag_match`` (the centred fragment test over
     ``core.selection.match_maptyps``);
  3. the coordinate FRAME -- ``Frame``: C's gx.xstart / gy.ystart /
     gx.xsize / gy.ysize, gx.x_maze_max / gy.y_maze_max,
     gc.coder->croom and the is_ok_location_func hook, as ONE explicit
     value instead of globals -- with ``cvt_to_abscoord`` /
     ``cvt_to_relcoord``;
  4. the location family -- ``is_ok_location`` (the humidity flags),
     ``pm_to_humidity`` / ``pm_good_location``, ``get_unpacked_coord``
     (SP_COORD_PACK / SP_COORD_IS_RANDOM), ``get_location`` (the
     100-try random walk + the exhaustive fallback), ``get_location_coord``,
     ``get_room_loc`` and ``get_free_room_loc``.

Documented divergences (planned, not accidental):

  - the two ambient C hooks are Frame fields, not module globals:
    ``set_ok_location_func`` is ``Frame.ok_func`` (the explicit-parameter
    convention of ``core.selection``'s flood predicate) and
    ``sobj_at(BOULDER, x, y)`` is ``Frame.boulder_at`` (None = no boulder,
    matching ``core.place._boulder_at``'s STUB until Sokoban);
  - ``Is_waterlevel(&u.uz)`` in ``is_ok_location`` is the constant False:
    the port has no water level (same simplification as ``core.place``);
  - C's ``is_pool(x, y)`` / ``is_lava(x, y)`` helpers add the
    ``is_moat`` / DRAWBRIDGE_UP-mask arms on top of the terrain test;
    the port reads ``core.types.is_pool`` / ``is_lava`` (terrain only)
    until the drawbridge exists;
  - a SHORT mapfrag line: C's ``mapfrag_get`` indexes the raw data
    buffer at ``y * (wid + 1) + x``, so a ragged row reads across the
    '\\n' into the next row's characters; the port pads the ragged
    right edge with ' ' (STONE);
  - ``mapfrag_error`` FREES the fragment on error in C (the caller must
    not touch it again); the port returns the message and leaves the
    object to the GC;
  - C's panics (``mapfrag_get`` outside the fragment, ``get_room_loc`` /
    ``get_free_room_loc`` finding no square) raise ``IndexError`` /
    ``RuntimeError`` carrying C's message;
  - ``get_location``'s ``impossible()`` log is not ported (no impossible
    stream in the port);
  - ``get_location_coord``'s ``x`` / ``y`` out-parameters are inputs C
    ignores (they are overwritten from ``crd``), so the port takes no
    such arguments and returns the pair;
  - ``somexy()`` answering None (an empty irregular room) leaves C's
    ``tmpc`` uninitialized; the port falls back to the room's (lx, ly);
  - ``is_ok_location`` reads ``levl[x][y].typ`` unchecked in C; the
    port answers False for an out-of-map square (after the ok_func and
    ANY_LOC checks, which never read the tile).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Dict, List, Optional, Tuple

from .mondata import (
    amphibious,
    is_floater,
    is_flyer,
    is_swimmer,
    likes_fire,
    noncorporeal,
    passes_walls,
)
from .monst import S_EEL, PerMonst
from .mkroom import somexy
from .selection import match_maptyps
from .types import (
    Map,
    Room,
    TerrainType,
    is_lava,
    is_obstructed,
    is_pool,
    space_pos,
)

# C: sp_lev.h 17-18 -- the map-size limits.
MAP_X_LIM = 76
MAP_Y_LIM = 21

# C: sp_lev.h 66 -- the packed-coordinate random flag.
SP_COORD_IS_RANDOM = 0x01000000

# C: sp_lev.h 69-75 -- the humidity flags of the get_location family.
DRY = 0x01
WET = 0x02
HOT = 0x04
SOLID = 0x08
ANY_LOC = 0x10
NO_LOC_WARN = 0x20
SPACELOC = 0x40


# ------------------------------------------------------------
# The map-character legend (nhlua.c 334-403)
# ------------------------------------------------------------

# C: nhlua.c 337-373 -- char2typ[], in C's order (order matters: the
# lookups below take the FIRST match, so '-' answers HWALL).
CHAR2TYP: Tuple[Tuple[str, TerrainType], ...] = (
    (" ", TerrainType.STONE),
    ("#", TerrainType.CORR),
    (".", TerrainType.ROOM),
    ("-", TerrainType.HWALL),
    ("-", TerrainType.TLCORNER),
    ("-", TerrainType.TRCORNER),
    ("-", TerrainType.BLCORNER),
    ("-", TerrainType.BRCORNER),
    ("-", TerrainType.CROSSWALL),
    ("-", TerrainType.TUWALL),
    ("-", TerrainType.TDWALL),
    ("-", TerrainType.TLWALL),
    ("-", TerrainType.TRWALL),
    ("-", TerrainType.DBWALL),
    ("|", TerrainType.VWALL),
    ("+", TerrainType.DOOR),
    ("A", TerrainType.AIR),
    ("C", TerrainType.CLOUD),
    ("S", TerrainType.SDOOR),
    ("H", TerrainType.SCORR),
    ("{", TerrainType.FOUNTAIN),
    ("\\", TerrainType.THRONE),
    ("K", TerrainType.SINK),
    ("}", TerrainType.MOAT),
    ("P", TerrainType.POOL),
    ("L", TerrainType.LAVAPOOL),
    ("Z", TerrainType.LAVAWALL),
    ("I", TerrainType.ICE),
    ("W", TerrainType.WATER),
    ("T", TerrainType.TREE),
    ("F", TerrainType.IRONBARS),
    ("x", TerrainType.MAX_TYPE),  # "see-through"
    ("B", TerrainType.CROSSWALL),  # hack: boundary location
    ("w", TerrainType.MATCH_WALL),  # IS_STWALL()
)

_CHR2TYP: Dict[str, TerrainType] = {}
for _ch, _typ in CHAR2TYP:
    if _ch not in _CHR2TYP:
        _CHR2TYP[_ch] = _typ

_TYP2CHR: Dict[TerrainType, str] = {}
for _ch, _typ in CHAR2TYP:
    # C: splev_typ2chr's loop stops at the first typ >= MAX_TYPE
    if _typ < TerrainType.MAX_TYPE and _typ not in _TYP2CHR:
        _TYP2CHR[_typ] = _ch


def splev_chr2typ(c: str) -> TerrainType:
    """C: nhlua.c#splev_chr2typ (375-384) -- the FIRST legend entry whose
    char is ``c``, or ``INVALID_TYPE``."""
    return _CHR2TYP.get(c, TerrainType.INVALID_TYPE)


def check_mapchr(s: Optional[str]) -> TerrainType:
    """C: nhlua.c#check_mapchr (386-392) -- a one-character string's
    terrain, else ``INVALID_TYPE`` (None / a longer string too)."""
    if s is not None and len(s) == 1:
        return splev_chr2typ(s)
    return TerrainType.INVALID_TYPE


def splev_typ2chr(typ: TerrainType) -> str:
    """C: nhlua.c#splev_typ2chr (394-403) -- the character for ``typ``
    (the first entry below MAX_TYPE), 'x' when the table has none."""
    return _TYP2CHR.get(typ, "x")


# ------------------------------------------------------------
# The map fragment (sp_lev.c 226-312)
# ------------------------------------------------------------


@dataclass(frozen=True)
class MapFragment:
    """C: struct mapfragment (sp_lev.h 203-206) -- the parsed map string.

    ``rows`` are the '\\n'-separated lines of the digit-stripped string,
    ``wid`` the longest line (C's str_lines_maxlen) and ``hei`` the line
    count.  A line shorter than ``wid`` reads as ' ' (STONE) on the
    right -- see the divergence note in the module docstring.
    """

    wid: int
    hei: int
    rows: Tuple[str, ...]


def _stripdigits(s: str) -> str:
    """C: hacklib.c#stripdigits (520-531) -- drop every ASCII digit."""
    return "".join(ch for ch in s if not ("0" <= ch <= "9"))


def _str_lines_maxlen(data: str) -> int:
    """C: hacklib.c#str_lines_maxlen (251-272) -- the longest line."""
    max_len = 0
    for line in data.split("\n"):
        if len(line) > max_len:
            max_len = len(line)
    return max_len


def _split_lines(data: str) -> List[str]:
    """C's line walk in mapfrag_fromstr: the '\\n'-separated lines, with a
    trailing newline NOT making an extra empty line (and "" = no lines)."""
    if not data:
        return []
    lines = data.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def mapfrag_fromstr(string: str) -> Optional[MapFragment]:
    """C: sp_lev.c#mapfrag_fromstr (226-253) -- parse a map string.

    Returns None when the string is too tall (C returns NULL once the
    line count exceeds MAP_Y_LIM -- the check runs BEFORE the increment,
    so MAP_Y_LIM + 1 lines still parse: C's off-by-one, kept).
    """
    data = _stripdigits(string)
    wid = _str_lines_maxlen(data)
    lines = _split_lines(data)
    hei = 0
    for _line in lines:
        if hei > MAP_Y_LIM:
            return None
        hei += 1
    return MapFragment(wid=wid, hei=hei, rows=tuple(lines))


def mapfrag_get(mf: MapFragment, x: int, y: int) -> TerrainType:
    """C: sp_lev.c#mapfrag_get (265-272) -- the terrain at (x, y) of the
    fragment.  C panics outside the fragment; the port raises IndexError
    with C's message."""
    if y < 0 or x < 0 or y > mf.hei - 1 or x > mf.wid - 1:
        raise IndexError(
            "outside mapfrag (%i,%i), wanted (%i,%i)" % (mf.wid, mf.hei, x, y)
        )
    row = mf.rows[y]
    ch = row[x] if x < len(row) else " "
    return splev_chr2typ(ch)


def mapfrag_canmatch(mf: MapFragment) -> bool:
    """C: sp_lev.c#mapfrag_canmatch (274-278) -- odd width AND height."""
    return bool(mf.wid % 2 and mf.hei % 2)


def _typ_cannot_match(typ: TerrainType) -> bool:
    """C: sp_lev.c 203 -- TYP_CANNOT_MATCH: the two wildcards are not a
    usable centre (MATCH_WALL IS usable)."""
    return typ == TerrainType.MAX_TYPE or typ == TerrainType.INVALID_TYPE


def mapfrag_error(mf: Optional[MapFragment]) -> Optional[str]:
    """C: sp_lev.c#mapfrag_error (280-295) -- None when the fragment is
    usable, otherwise C's exact message."""
    if mf is None:
        return "mapfragment error"
    if not mapfrag_canmatch(mf):
        return "mapfragment needs to have odd height and width"
    if _typ_cannot_match(mapfrag_get(mf, mf.wid // 2, mf.hei // 2)):
        return "mapfragment center must be valid terrain"
    return None


def _isok_map(map_: Map, x: int, y: int) -> bool:
    """C: cmd.c#isok (4334-4338) -- column 0 is the off-limits border."""
    return 1 <= x < map_.width and 0 <= y < map_.height


def mapfrag_match(mf: MapFragment, map_: Map, x: int, y: int) -> bool:
    """C: sp_lev.c#mapfrag_match (297-312) -- does the fragment match the
    map with its CENTRE on (x, y)?

    A square outside the map reads as STONE (C's isok() test), and the
    comparison is ``core.selection.match_maptyps`` -- the same helper C
    reads (so 'w' matches any wall-or-stone, 'x' matches anything).
    """
    hw = mf.wid // 2
    hh = mf.hei // 2
    for rx in range(-hw, hw + 1):
        for ry in range(-hh, hh + 1):
            mapc = mapfrag_get(mf, rx + hw, ry + hh)
            if _isok_map(map_, x + rx, y + ry):
                levc = map_.tile_at((x + rx, y + ry)).typ
            else:
                levc = TerrainType.STONE
            if not match_maptyps(mapc, levc):
                return False
    return True


# ------------------------------------------------------------
# The coordinate frame (sp_lev.c 205-212, 4781-4812)
# ------------------------------------------------------------


@dataclass(frozen=True)
class Frame:
    """C: the special-level loader's coordinate frame.

    C keeps it in globals; the port makes it ONE explicit value:

      xstart / ystart / xsize / ysize   gx.xstart, gy.ystart, gx.xsize,
                                        gy.ysize (reset_xystart_size
                                        205-212)
      x_maze_max / y_maze_max           gx.x_maze_max, gy.y_maze_max
                                        (decl.c 840 / 853)
      room                              gc.coder->croom (sp_lev.h 87-98)
      ok_func                           is_ok_location_func (sp_lev.c 1271)
      boulder_at                        sobj_at(BOULDER, x, y) (1298)
    """

    xstart: int = 1
    ystart: int = 0
    xsize: int = 0
    ysize: int = 0
    x_maze_max: int = 0
    y_maze_max: int = 0
    room: Optional[Room] = None
    ok_func: Optional[Callable[[int, int], bool]] = None
    boulder_at: Optional[Callable[[int, int], bool]] = None


def level_frame(map_: Map, **overrides: Any) -> Frame:
    """C: reset_xystart_size() (sp_lev.c 205-212) + the decl.c maze
    bounds -- the whole-level frame: xstart 1 (column 0 is off limits),
    ystart 0, xsize COLNO-1, ysize ROWNO, x_maze_max (COLNO-1) & ~1,
    y_maze_max (ROWNO-1) & ~1."""
    frame = Frame(
        xstart=1,
        ystart=0,
        xsize=map_.width - 1,
        ysize=map_.height,
        x_maze_max=(map_.width - 1) & ~1,
        y_maze_max=(map_.height - 1) & ~1,
    )
    return replace(frame, **overrides) if overrides else frame


def cvt_to_abscoord(frame: Frame, x: int, y: int) -> Tuple[int, int]:
    """C: sp_lev.c#cvt_to_abscoord (4781-4798) -- a coordinate relative
    to the open room (or to the current map's xstart / ystart) becomes
    absolute."""
    if frame.room is not None:
        return (x + frame.room.lx, y + frame.room.ly)
    return (x + frame.xstart, y + frame.ystart)


def cvt_to_relcoord(frame: Frame, x: int, y: int) -> Tuple[int, int]:
    """C: sp_lev.c#cvt_to_relcoord (4802-4812) -- the inverse."""
    if frame.room is not None:
        return (x - frame.room.lx, y - frame.room.ly)
    return (x - frame.xstart, y - frame.ystart)


# ------------------------------------------------------------
# The location family (sp_lev.c 1201-1404)
# ------------------------------------------------------------


def is_ok_location(
    map_: Map,
    x: int,
    y: int,
    humidity: int,
    frame: Optional[Frame] = None,
) -> bool:
    """C: sp_lev.c#is_ok_location (1279-1308) -- may a location with the
    ``humidity`` flags be used?

    The checks are C's, in C's order: the ok_func hook, ANY_LOC, SOLID
    (obstructed), DRY / SPACELOC (a space-pos square, unless a boulder
    sits on it -- SOLID re-allows the boulder), WET (pool), HOT (lava).
    """
    if frame is not None and frame.ok_func is not None:
        return frame.ok_func(x, y)
    if humidity & ANY_LOC:
        return True
    if not (0 <= x < map_.width and 0 <= y < map_.height):
        # divergence: C reads levl[x][y] unchecked
        return False
    typ = map_.tile_at((x, y)).typ
    if (humidity & SOLID) and is_obstructed(typ):
        return True
    if (humidity & (DRY | SPACELOC)) and space_pos(typ):
        bould = bool(
            frame is not None
            and frame.boulder_at is not None
            and frame.boulder_at(x, y)
        )
        if not bould or (bould and (humidity & SOLID)):
            return True
    if (humidity & WET) and is_pool(typ):
        return True
    if (humidity & HOT) and is_lava(typ):
        return True
    return False


def pm_to_humidity(pm: Optional[PerMonst]) -> int:
    """C: sp_lev.c#pm_to_humidity (1883-1899) -- the humidity flags a
    monster species likes: swimmers want WET, flyers / floaters take
    HOT|WET, wall-walkers / noncorporeal SOLID, fire-likers HOT; a NULL
    species is plain DRY."""
    loc = DRY
    if pm is None:
        return loc
    if pm.mlet == S_EEL or amphibious(pm) or is_swimmer(pm):
        loc = WET
    if is_flyer(pm) or is_floater(pm):
        loc |= HOT | WET
    if passes_walls(pm) or noncorporeal(pm):
        loc |= SOLID
    if likes_fire(pm):
        loc |= HOT
    return loc


def pm_good_location(
    map_: Map,
    x: int,
    y: int,
    pm: Optional[PerMonst],
    frame: Optional[Frame] = None,
) -> bool:
    """C: sp_lev.c#pm_good_location (1310-1314)."""
    return is_ok_location(map_, x, y, pm_to_humidity(pm), frame)


@dataclass(frozen=True)
class UnpackedCoord:
    """C: unpacked_coord (sp_lev.h 106-110)."""

    is_random: int
    getloc_flags: int
    x: int
    y: int


def get_unpacked_coord(loc: int, defhumidity: int) -> UnpackedCoord:
    """C: sp_lev.c#get_unpacked_coord (1316-1334) -- unpack a packed
    coordinate: the RANDOM flag makes (-1, -1) with the low bits as the
    humidity (the default when none), else SP_COORD_X / SP_COORD_Y with
    the default humidity."""
    if loc & SP_COORD_IS_RANDOM:
        flags = loc & ~SP_COORD_IS_RANDOM
        if not flags:
            flags = defhumidity
        return UnpackedCoord(is_random=1, getloc_flags=flags, x=-1, y=-1)
    return UnpackedCoord(
        is_random=0,
        getloc_flags=defhumidity,
        x=loc & 0xFF,
        y=(loc >> 16) & 0xFF,
    )


def sp_coord_pack(x: int, y: int) -> int:
    """C: sp_lev.h 84 -- SP_COORD_PACK(x, y)."""
    return (x & 0xFF) + ((y & 0xFF) << 16)


def sp_coord_pack_random(flags: int = 0) -> int:
    """C: sp_lev.h 85 -- SP_COORD_PACK_RANDOM(f)."""
    return SP_COORD_IS_RANDOM | flags


def get_location(
    map_: Map,
    x: int,
    y: int,
    humidity: int,
    frame: Frame,
    rng: Any,
) -> Tuple[int, int]:
    """C: sp_lev.c#get_location (1201-1269) -- translate a special-level
    coordinate into an absolute one.

    A non-negative (x, y) is relative to the open room (or the map
    origin) and only translated; a negative coordinate is RANDOM: C's
    loop draws up to 100 candidates (somexy for a room, rn2 over the
    extent otherwise), each tested with is_ok_location, then falls back
    to an exhaustive scan of the extent.  C answers (-1, -1) when the
    scan fails and NO_LOC_WARN is set, else it leaves the last scanned
    square (the impossible() log is not ported).
    """
    croom = frame.room
    if croom is not None:
        mx = croom.lx
        my = croom.ly
        sx = croom.hx - mx + 1
        sy = croom.hy - my + 1
    else:
        mx = frame.xstart
        my = frame.ystart
        sx = frame.xsize
        sy = frame.ysize

    if x >= 0:  # normal locations
        x += mx
        y += my
    else:  # random location
        cpt = 0
        while True:
            if croom is not None:  # handle irregular areas
                pos = somexy(map_, croom, rng)
                if pos is None:
                    # divergence: C leaves tmpc uninitialized here
                    pos = (croom.lx, croom.ly)
                x, y = pos
            else:
                x = mx + rng.rn2(sx)
                y = my + rng.rn2(sy)
            if is_ok_location(map_, x, y, humidity, frame):
                break
            cpt += 1
            if cpt >= 100:
                break
        if cpt >= 100:
            # last try: an exhaustive scan of the extent
            found = False
            for xx in range(sx):
                for yy in range(sy):
                    x = mx + xx
                    y = my + yy
                    if is_ok_location(map_, x, y, humidity, frame):
                        found = True
                        break
                if found:
                    break
            if not found and (humidity & NO_LOC_WARN):
                x = y = -1

    if not (humidity & ANY_LOC) and not _isok_map(map_, x, y):
        if not (humidity & NO_LOC_WARN):
            x = frame.x_maze_max
            y = frame.y_maze_max
        else:
            x = y = -1
    return x, y


def get_location_coord(
    map_: Map,
    humidity: int,
    crd: int,
    frame: Frame,
    rng: Any,
) -> Tuple[int, int]:
    """C: sp_lev.c#get_location_coord (1336-1353) -- the packed-coordinate
    entry point: unpack, get_location (a RANDOM coordinate gets
    NO_LOC_WARN), and when that answers (-1, -1) for a random coordinate,
    retry with the caller's humidity (the loud fallback)."""
    c = get_unpacked_coord(crd, humidity)
    flags = c.getloc_flags | (NO_LOC_WARN if c.is_random else 0)
    x, y = get_location(map_, c.x, c.y, flags, frame, rng)
    if x == -1 and y == -1 and c.is_random:
        x, y = get_location(map_, x, y, humidity, frame, rng)
    return x, y


def get_room_loc(map_: Map, x: int, y: int, room: Room, rng: Any) -> Tuple[int, int]:
    """C: sp_lev.c#get_room_loc (1359-1378) -- a position inside a room.

    Both coordinates negative is somexy (the irregular-room aware one);
    one negative is rn2 over that axis; the room's lx / ly is added
    either way.  C panics when somexy fails; the port raises
    RuntimeError."""
    if x < 0 and y < 0:
        pos = somexy(map_, room, rng)
        if pos is None:
            raise RuntimeError("get_room_loc : can't find a place!")
        return pos
    if x < 0:
        x = rng.rn2(room.hx - room.lx + 1)
    if y < 0:
        y = rng.rn2(room.hy - room.ly + 1)
    return (x + room.lx, y + room.ly)


def get_free_room_loc(
    map_: Map,
    x: int,
    y: int,
    room: Room,
    pos: int,
    frame: Frame,
    rng: Any,
) -> Tuple[int, int]:
    """C: sp_lev.c#get_free_room_loc (1384-1404) -- a ROOM square inside
    the room: try the packed coordinate first, else retry get_room_loc
    (with the caller's relative x, y) up to 100 times."""
    try_x, try_y = get_location_coord(map_, DRY, pos, replace(frame, room=room), rng)
    if not _isok_map(map_, try_x, try_y) or (
        map_.tile_at((try_x, try_y)).typ != TerrainType.ROOM
    ):
        trycnt = 0
        while True:
            try_x, try_y = get_room_loc(map_, x, y, room, rng)
            if (
                _isok_map(map_, try_x, try_y)
                and map_.tile_at((try_x, try_y)).typ == TerrainType.ROOM
            ):
                break
            trycnt += 1
            if trycnt > 100:
                break
        if trycnt > 100:
            raise RuntimeError("get_free_room_loc:  can't find a place!")
    return (try_x, try_y)
