"""PLAN-SPLEV phase 9 -- the maze machinery (C: src/mkmaze.c + the
sp_lev.c maze walkers).

Ported spans (C ground truth, re-derived from the symbol index):

  src/mkmaze.c  mz_move               32-41  (the 0/1/2/3 direction
                                              macro: N = y-1, E = x+1,
                                              S = y+1, W = x-1 -- NOT
                                              the W_* bits)
                okay                  296-305
                maze0xy               308-314
                maze_inbounds         893-901
                maze_remove_deadends  903-944
                create_maze           949-1039
                pick_vibrasquare_location 1041-1093
                populate_maze         1096-1124
                makemaz               1126-1223
                walkfrom              1231-1275 (the MICRO arm -- the
                                                 iterative stack; the
                                                 port's explicit stack
                                                 is the same)
                mazexy                1315-1350
  src/sp_lev.c  lvlfill_maze_grid     358-371
                maze1xy               2900-2917
                fill_empty_maze       2926-2980
                lspo_mazewalk         5778-5879 (the des.mazewalk arm
                                                 lives in core.des; the
                                                 walker is this module)
  src/mklev.c   mktrap                2039-2158 (the demo subset in
                                                 core.mklev; the
                                                 MKTRAP_MAZEFLAG /
                                                 mazexy arm is
                                                 mktrap_maze here)

The C globals this module's functions read become explicit parameters
(PLAN-SPLEV.md §9 -- two levels in a row must not mix state):

  - ``gx.x_maze_max`` / ``gy.y_maze_max`` are C's GLOBALS that
    create_maze temporarily OVERWRITES (989-991) and restores
    (1000-1002).  The port carries them on the ``Frame``
    (``Frame.x_maze_max`` / ``Frame.y_maze_max``); create_maze saves
    and restores them exactly as C does, so a walkfrom / mazexy /
    populate_maze called between the overwrite and the restore sees the
    scaled bounds (the same shape).
  - ``svl.level.flags.corrmaze`` is ``map_.flags.corrmaze``.
  - ``SpLev_Map[][]`` is ``Des.splev_map`` (a set of squares).
  - ``svi.inv_pos`` is ``map_.inv_pos`` (pick_vibrasquare_location,
    1041-1093).  ``invocation_pos`` (hack.c 981-986) lives beside
    the writer; makemaz's Invocation_lev arm (1211-1217) lays the
    VIBRATING_SQUARE trap there instead of the down staircase.
  - ``u.uz`` / Is_special / rndlevs / the SPLEVTYPE env var / the
    protofile registry: makemaz's protofile half (1129-1195) is a named
    skip -- the port has no proto-level registry, so makemaz always
    takes the "make a maze" tail (the C load_special-failure arm's
    behaviour: impossible() + fall through).

makemaz's branch placement (1220) goes through core.mklev.place_branch;
on a maze level (no rooms) C's find_branch_room answers the mazexy
square, so makemaz pre-picks one and passes it as the explicit (x, y).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from . import mklev
from .mapfrag import DRY, Frame, _isok_map, is_ok_location
from .types import (
    NO_MM_FLAGS,
    W_NONDIGGABLE,
    Pos,
    TerrainType,
    Trap,
    TrapType,
    accessible,
    is_door,
)

if TYPE_CHECKING:  # pragma: no cover
    from .des import Des
    from .types import Map, World


# C: mkmaze.c 32-41 -- mz_move: a coordinate one step in direction
# ``dir`` (0 = N / y-1, 1 = E / x+1, 2 = S / y+1, 3 = W / x-1).  The
# encoding is LOCAL to the maze walkers and is NOT the W_* bit set.
MZ_N, MZ_E, MZ_S, MZ_W = 0, 1, 2, 3

# The four directions in C's order (okay / walkfrom / maze_remove_deadends).
_MZ_DIRS: Tuple[int, ...] = (MZ_N, MZ_E, MZ_S, MZ_W)

# C: walkfrom's CELLS = (ROWNO * COLNO) / 4 -- the port's map is not
# COLNO x ROWNO, so the stack cap scales with the map (the overflow
# panic is unreachable on any real map; the cap only bounds the walk).
_CELLS_DIV = 4


def mz_move(x: int, y: int, d: int) -> Tuple[int, int]:
    """C's mz_move macro as a pure function (the C macro mutates its
    arguments; the port answers the new pair)."""
    if d == MZ_N:
        return (x, y - 1)
    if d == MZ_E:
        return (x + 1, y)
    if d == MZ_S:
        return (x, y + 1)
    if d == MZ_W:
        return (x - 1, y)
    raise ValueError(f"mz_move: bad direction {d}")  # C: panic


def _typ(map_: "Map", x: int, y: int) -> TerrainType:
    """C's levl[x][y].typ with the port's [y][x] storage."""
    return map_.tile_at((x, y)).typ


def _set_typ(map_: "Map", x: int, y: int, typ: TerrainType) -> None:
    """C's levl[x][y].typ = typ (the direct write)."""
    map_.tile_at((x, y)).typ = typ


def _write(map_: "Map", x: int, y: int, typ: TerrainType) -> None:
    """C's ``levl[x][y].typ = typ; levl[x][y].flags = 0`` pair.

    The port's Tile has no generic ``flags`` field (C's rm.flags is the
    altarmask / wall_info overload; the port splits them into Tile
    .altarmask / .wallprop), and the maze walkers only ever need the
    typ write -- the flags zeroing is unobservable on the port's Tile
    (the named divergence at the site).

    The out-of-bounds guard is the port's: C reads levl[x][y] unchecked
    (the map's border columns are the padding), but the port's map can
    be SMALLER than COLNO x ROWNO, so a walk that steps off the edge
    would IndexError -- the guard pops the stack instead (the named
    divergence; on C's 80x21 map the guard never fires).
    """
    if not (0 <= x < map_.width and 0 <= y < map_.height):
        return
    map_.tile_at((x, y)).typ = typ


def _allowed_typ(map_: "Map") -> TerrainType:
    """C's ``svl.level.flags.corrmaze ? CORR : ROOM``."""
    return TerrainType.CORR if map_.flags.corrmaze else TerrainType.ROOM


# ------------------------------------------------------------
# okay / maze0xy / maze_inbounds / maze_remove_deadends
# ------------------------------------------------------------


def okay(map_: "Map", frame: Frame, x: int, y: int, d: int) -> Tuple[bool, int, int]:
    """C: okay (mkmaze.c 296-305) -- after a DOUBLE mz_move in direction
    ``d``, is the square inside the maze bounds and still STONE?

    Returns (ok, new_x, new_y): C's okay mutates x / y through the
    macro, so the port answers the moved pair (walkfrom /
    maze_remove_deadends both copy their loop variables before calling,
    so the moved pair is only read by callers that want it).
    """
    x, y = mz_move(x, y, d)
    x, y = mz_move(x, y, d)
    if x < 3 or y < 3:
        return (False, x, y)
    if x > frame.x_maze_max or y > frame.y_maze_max:
        return (False, x, y)
    if _typ(map_, x, y) != TerrainType.STONE:
        return (False, x, y)
    return (True, x, y)


def maze0xy(map_: "Map", frame: Frame, rng: Any) -> Tuple[int, int]:
    """C: maze0xy (mkmaze.c 308-314) -- a random odd starting point for
    maze generation inside the (possibly scaled) maze bounds."""
    x = 3 + 2 * rng.rn2((frame.x_maze_max >> 1) - 1)
    y = 3 + 2 * rng.rn2((frame.y_maze_max >> 1) - 1)
    return (x, y)


def maze_inbounds(map_: "Map", frame: Frame, x: int, y: int) -> bool:
    """C: maze_inbounds (mkmaze.c 893-901)."""
    return (
        2 <= x
        and 2 <= y
        and x < frame.x_maze_max
        and y < frame.y_maze_max
        and _isok_map(map_, x, y)
    )


def maze_remove_deadends(map_: "Map", frame: Frame, rng: Any, typ: TerrainType) -> None:
    """C: maze_remove_deadends (mkmaze.c 903-944) -- wall up one side of
    every dead-end cell (a cell with 3+ in-bounds neighbours but only
    one open direction)."""
    for x in range(2, frame.x_maze_max):
        for y in range(2, frame.y_maze_max):
            if not (accessible(_typ(map_, x, y)) and (x % 2) and (y % 2)):
                continue
            dirok: List[int] = []
            idx2 = 0
            for d in _MZ_DIRS:
                # C's note: mz_move modifies dx / dy -- the port copies.
                dx, dy = mz_move(x, y, d)
                if not maze_inbounds(map_, frame, dx, dy):
                    idx2 += 1
                    continue
                dx, dy = mz_move(dx, dy, d)
                dx2, dy2 = mz_move(dx, dy, d)
                if not maze_inbounds(map_, frame, dx2, dy2):
                    idx2 += 1
                    continue
                if not accessible(_typ(map_, dx, dy)) and accessible(
                    _typ(map_, dx2, dy2)
                ):
                    dirok.append(d)
                    idx2 += 1
            if idx2 >= 3 and dirok:
                d = dirok[rng.rn2(len(dirok))]
                dx, dy = mz_move(x, y, d)
                _set_typ(map_, dx, dy, typ)


# ------------------------------------------------------------
# create_maze
# ------------------------------------------------------------


def create_maze(
    map_: "Map",
    frame: Frame,
    rng: Any,
    corrwid: int = -1,
    wallthick: int = -1,
    rmdeadends: bool = True,
) -> None:
    """C: create_maze (mkmaze.c 949-1039) -- the maze generator.

    C's shape, kept:

      - the two -1 draws (960-964: ``rnd(4)`` each, the second minus
        corrwid); the wallthick clamp to 1..5 and the corrwid clamp to
        1..5 (966-974);
      - ``scale = corrwid + wallthick``; rdx / rdy are the maze extent
        divided by scale (976-978);
      - the fill (980-987): a corrmaze gets all-STONE over
        2..rdx*2 (exclusive), else HWALL with STONE at the odd/odd
        cells over 2..rdx*2 (inclusive);
      - the maze bounds are OVERWRITTEN to rdx*2 / rdy*2 (989-991) so
        maze0xy / walkfrom work on the scaled maze, then RESTORED
        (1000-1002) -- the port keeps the save/restore on the Frame;
      - maze0xy + walkfrom (993-995), then maze_remove_deadends when
        asked (997-998) with the corrmaze ? CORR : ROOM type;
      - the scale-up (1004-1038): when scale > 2 the small maze is
        backed up into tmpmap and blown up cell-by-cell -- an odd cell
        becomes corrwid squares, an even cell 1 (at the 2 / rdx*2
        border) or wallthick squares.  C's ``break`` only breaks the
        inner dy loop (the rx+dx clamp), which the port reproduces with
        the same break shape.
    """
    tmp_xmax = frame.x_maze_max
    tmp_ymax = frame.y_maze_max

    if corrwid == -1:
        corrwid = rng.rnd(4)  # C: rnd(4) = 1..4
    if wallthick == -1:
        wallthick = rng.rnd(4) - corrwid
    if wallthick < 1:
        wallthick = 1
    elif wallthick > 5:
        wallthick = 5
    if corrwid < 1:
        corrwid = 1
    elif corrwid > 5:
        corrwid = 5

    scale = corrwid + wallthick
    rdx = frame.x_maze_max // scale
    rdy = frame.y_maze_max // scale

    if map_.flags.corrmaze:
        for x in range(2, rdx * 2):
            for y in range(2, rdy * 2):
                _set_typ(map_, x, y, TerrainType.STONE)
    else:
        for x in range(2, rdx * 2 + 1):
            for y in range(2, rdy * 2 + 1):
                _set_typ(
                    map_,
                    x,
                    y,
                    TerrainType.STONE if ((x % 2) and (y % 2)) else TerrainType.HWALL,
                )

    # set upper bounds for maze0xy and walkfrom
    frame.x_maze_max = rdx * 2
    frame.y_maze_max = rdy * 2

    # create maze
    mmx, mmy = maze0xy(map_, frame, rng)
    walkfrom(map_, frame, rng, mmx, mmy, 0)

    if rmdeadends:
        maze_remove_deadends(map_, frame, rng, _allowed_typ(map_))

    # restore bounds
    frame.x_maze_max = tmp_xmax
    frame.y_maze_max = tmp_ymax

    # scale maze up if needed
    if scale > 2:
        tmpmap: List[List[TerrainType]] = [
            [TerrainType.STONE] * map_.height for _ in range(map_.width)
        ]
        for x in range(1, frame.x_maze_max):
            for y in range(1, frame.y_maze_max):
                tmpmap[x][y] = _typ(map_, x, y)

        rx = x = 2
        while rx < frame.x_maze_max:
            mx = corrwid if (x % 2) else (1 if (x == 2 or x == rdx * 2) else wallthick)
            ry = y = 2
            while ry < frame.y_maze_max:
                my = (
                    corrwid
                    if (y % 2)
                    else (1 if (y == 2 or y == rdy * 2) else wallthick)
                )
                overflow = False
                for dx in range(mx):
                    for dy in range(my):
                        if rx + dx >= frame.x_maze_max or ry + dy >= frame.y_maze_max:
                            overflow = True
                            break
                        _set_typ(map_, rx + dx, ry + dy, tmpmap[x][y])
                    if overflow:
                        break
                ry += my
                y += 1
            rx += mx
            x += 1


# ------------------------------------------------------------
# walkfrom / mazexy
# ------------------------------------------------------------


def walkfrom(map_: "Map", frame: Frame, rng: Any, x: int, y: int, typ: int) -> None:
    """C: walkfrom (mkmaze.c 1231-1275, the MICRO arm) -- the random
    depth-first maze walk.  ``typ`` 0 means "the level's corrmaze
    choice" (CORR or ROOM); the walk carves the maze one cell (4
    squares) at a time, never writing over a door square.

    C's explicit char stack (CELLS = ROWNO*COLNO/4 cells) becomes a
    Python list; the overflow panic is unreachable on the port's map.
    """
    cells = (map_.width * map_.height) // _CELLS_DIV
    if typ == 0:
        typ = int(_allowed_typ(map_))
    ftyp = TerrainType(typ)

    mazex: List[int] = [0] * (cells + 2)
    mazey: List[int] = [0] * (cells + 2)
    pos = 1
    mazex[pos] = x
    mazey[pos] = y
    while pos:
        x = mazex[pos]
        y = mazey[pos]
        if not is_door(_typ(map_, x, y)):
            # might still be on edge of MAP, so don't overwrite
            _write(map_, x, y, ftyp)
        if not (0 <= x < map_.width and 0 <= y < map_.height):
            # divergence guard: C reads levl unchecked; a stack square
            # off the port's smaller map pops (see _write's note)
            pos -= 1
            continue
        dirs: List[int] = []
        for d in _MZ_DIRS:
            ok, _, _ = okay(map_, frame, x, y, d)
            if ok:
                dirs.append(d)
        if not dirs:
            pos -= 1
        else:
            d = dirs[rng.rn2(len(dirs))]
            x, y = mz_move(x, y, d)
            if 0 <= x < map_.width and 0 <= y < map_.height:
                _set_typ(map_, x, y, ftyp)
            x, y = mz_move(x, y, d)
            pos += 1
            if pos > cells:
                raise RuntimeError("Overflow in walkfrom")  # C: panic
            mazex[pos] = x
            mazey[pos] = y


def mazexy(map_: "Map", frame: Frame, rng: Any) -> Tuple[int, int]:
    """C: mazexy (mkmaze.c 1315-1350) -- a random square of the maze's
    allowed terrain: up to 100 rnd(max) attempts, then a systematic
    scan of 1..max on both axes."""
    allowedtyp = _allowed_typ(map_)
    cpt = 0
    while True:
        x = rng.rnd(frame.x_maze_max)
        y = rng.rnd(frame.y_maze_max)
        if _typ(map_, x, y) == allowedtyp:
            return (x, y)
        cpt += 1
        if cpt >= 100:
            break
    # 100 random attempts failed; systematically try every possibility
    for x in range(1, frame.x_maze_max + 1):
        for y in range(1, frame.y_maze_max + 1):
            if _typ(map_, x, y) == allowedtyp:
                return (x, y)
    raise RuntimeError("mazexy: can't find a place!")  # C: panic


# ------------------------------------------------------------
# the sp_lev.c maze fillers / walkers (used by des.mazewalk)
# ------------------------------------------------------------


def lvlfill_maze_grid(
    map_: "Map", x1: int, y1: int, x2: int, y2: int, filling: TerrainType
) -> None:
    """C: lvlfill_maze_grid (sp_lev.c 358-371) -- the mazegrid init:
    a corrmaze is all-STONE; else STONE at y < 2 and at the odd/odd
    cells, ``filling`` elsewhere."""
    for x in range(x1, x2 + 1):
        for y in range(y1, y2 + 1):
            if map_.flags.corrmaze:
                _set_typ(map_, x, y, TerrainType.STONE)
            else:
                t = TerrainType.STONE if (y < 2 or ((x % 2) and (y % 2))) else filling
                _set_typ(map_, x, y, t)


def maze1xy(des: "Des", humidity: int) -> Tuple[int, int]:
    """C: maze1xy (sp_lev.c 2900-2917) -- a random odd square not yet
    used by the special level (SpLev_Map) and ok at the humidity, up to
    2000 tries (then it gives up and answers the last draw)."""
    frame = des.frame
    rng = des.rng
    x = y = 0
    tryct = 2000
    while True:
        # C: rn1(x_maze_max - 3, 3) = 3..x_maze_max-1
        x = rng.rn1(frame.x_maze_max - 3, 3)
        y = rng.rn1(frame.y_maze_max - 3, 3)
        tryct -= 1
        if tryct < 0:
            break  # give up
        if (
            (x % 2)
            and (y % 2)
            and (x, y) not in des.splev_map
            and is_ok_location(des.map, x, y, humidity, frame)
        ):
            break
    return (x, y)


def trap_at_pos(world: "World", pos: Pos) -> Optional[Trap]:
    """The (first) trap record on ``pos`` for the level being built, or
    None (C's t_at)."""
    for t in world.traps.values():
        if t.pos == pos and not t.disarmed:
            return t
    return None


def maketrap_at(des: "Des", pos: Pos, kind: TrapType) -> None:
    """C's maketrap (the mklev.c maker): refuse a trap on a stair /
    door, else record the trap (the port's trap maker does not gate --
    the same shape as core.splev._maketrap)."""
    x, y = pos
    typ = des.map.tile_at(pos).typ
    if typ in (
        TerrainType.STAIRS,
        TerrainType.LADDER,
        TerrainType.DOOR,
        TerrainType.SDOOR,
    ):
        return
    trap = Trap(id=des.world.new_id("trap"), trap_type=kind, pos=pos, lev=des.world.lev)
    des.world.traps[trap.id] = trap


def fill_empty_maze(des: "Des") -> None:
    """C: fill_empty_maze (sp_lev.c 2926-2980) -- stock the unused part
    of a maze level proportionally (gems / boulders / minotaurs /
    random monsters / gold / traps)."""
    from .makemon import makemon
    from .mkobj import RANDOM_CLASS, mkgold, mkobj_at, mksobj_at, sobj_at
    from .monst import MONS, PM_NAMES
    from .objects import O, ObjClass

    world = des.world
    map_ = des.map
    rng = des.rng
    lev = world.lev

    # C reads the GLOBAL gx.x_maze_max / gy.y_maze_max (decl.c 840/853:
    # (COLNO-1) & ~1 / (ROWNO-1) & ~1), NOT the des frame's maze bounds
    # (lspo_map's fragment placement does NOT touch them) -- on a small
    # test map the frame's would make mapfact huge and the stock loops
    # run forever; the global bounds are the C truth.
    mapcountmax = ((map_.width - 1) & ~1) - 2
    mapcountmax *= ((map_.height - 1) & ~1) - 2
    mapcount = mapcountmax
    mapcountmax = mapcountmax // 2

    x_maze_max = (map_.width - 1) & ~1
    y_maze_max = (map_.height - 1) & ~1
    for x in range(2, x_maze_max):
        for y in range(0, y_maze_max):
            if (x, y) in des.splev_map:
                mapcount -= 1

    if not (mapcount > (mapcountmax // 10)):
        return

    mapfact = (mapcount * 100) // mapcountmax

    # gems / random objects
    for _ in range(rng.rnd((20 * mapfact) // 100)):
        mmx, mmy = maze1xy(des, DRY)
        mkobj_at(
            world,
            rng,
            int(ObjClass.GEM) if rng.rn2(2) else RANDOM_CLASS,
            (mmx, mmy),
            lev,
        )
    # boulders (skip a square that already has a pit / hole trap)
    for _ in range(rng.rnd((12 * mapfact) // 100)):
        mmx, mmy = maze1xy(des, DRY)
        t = trap_at_pos(world, (mmx, mmy))
        if t is not None and t.trap_type in (
            TrapType.PIT,
            TrapType.SPIKED_PIT,
            TrapType.HOLE,
        ):
            continue
        mksobj_at(world, rng, int(O.BOULDER), (mmx, mmy), lev)
    # minotaurs
    minotaur = MONS[PM_NAMES.index("minotaur")]
    assert minotaur is not None
    for _ in range(rng.rn2(2)):
        mmx, mmy = maze1xy(des, DRY)
        makemon(world, rng, minotaur, (mmx, mmy), NO_MM_FLAGS, map_=map_, lev=lev)
    # random monsters
    for _ in range(rng.rnd((12 * mapfact) // 100)):
        mmx, mmy = maze1xy(des, DRY)
        makemon(world, rng, None, (mmx, mmy), NO_MM_FLAGS, map_=map_, lev=lev)
    # gold
    for _ in range(rng.rn2((15 * mapfact) // 100)):
        mmx, mmy = maze1xy(des, DRY)
        mkgold(world, rng, 0, (mmx, mmy), lev)
    # traps
    for _ in range(rng.rn2((15 * mapfact) // 100)):
        mmx, mmy = maze1xy(des, DRY)
        from .des import rndtrap

        trytrap = rndtrap(des)
        if sobj_at(world, int(O.BOULDER), lev, (mmx, mmy)) is not None:
            while trytrap in (TrapType.PIT, TrapType.SPIKED_PIT, TrapType.HOLE):
                trytrap = rndtrap(des)
        maketrap_at(des, (mmx, mmy), trytrap)


# ------------------------------------------------------------
# mktrap_maze (C: mklev.c mktrap's MKTRAP_MAZEFLAG arm) + populate_maze
# ------------------------------------------------------------


def mktrap_maze(des: "Des", rng: Any) -> None:
    """C: mktrap(0, MKTRAP_MAZEFLAG, NULL, NULL) -- a random trap in a
    maze corridor (mklev.c 2078-2103's mazexy arm + the occupied /
    boulder-avoid walk + the hole -> ROCKTRAP fallback).

    The port's traptype_rnd() depth table is the demo subset, so the
    kind comes from des.rndtrap (C's traptype_rnd with the sp_lev
    exclusions); the hole -> ROCKTRAP fallback (Can_fall_thru is always
    true on a special level -- no port gate) and the occupied / boulder
    walk are C's.
    """
    from .des import rndtrap
    from .mkobj import sobj_at
    from .objects import O

    world = des.world
    kind = rndtrap(des)
    if kind == TrapType.HOLE:
        kind = TrapType.ROCKTRAP  # C: is_hole && !Can_fall_thru -> ROCKTRAP
    avoid_boulder = kind in (TrapType.PIT, TrapType.SPIKED_PIT, TrapType.HOLE)
    tryct = 0
    while True:
        tryct += 1
        if tryct > 200:
            return
        mmx, mmy = mazexy(world.map, des.frame, rng)
        if trap_at_pos(world, (mmx, mmy)) is not None:
            continue
        if avoid_boulder and sobj_at(world, int(O.BOULDER), world.lev, (mmx, mmy)):
            continue
        maketrap_at(des, (mmx, mmy), kind)
        return


def populate_maze(des: "Des") -> None:
    """C: populate_maze (mkmaze.c 1096-1124) -- stock a generated maze
    level: gems / random objects, boulders, minotaurs, random monsters,
    gold, and MKTRAP_MAZEFLAG traps."""
    from .makemon import makemon
    from .mkobj import RANDOM_CLASS, mkgold, mkobj_at, mksobj_at
    from .monst import MONS, PM_NAMES
    from .objects import O, ObjClass

    world = des.world
    map_ = des.map
    rng = des.rng
    lev = world.lev

    # C: for (i = rn1(8, 11); i; i--) -- 11..18 gems / random objects
    for _ in range(rng.rn1(8, 11)):
        mmx, mmy = mazexy(map_, des.frame, rng)
        mkobj_at(
            world,
            rng,
            int(ObjClass.GEM) if rng.rn2(2) else RANDOM_CLASS,
            (mmx, mmy),
            lev,
        )
    # C: rn1(10, 2) -- 2..11 boulders
    for _ in range(rng.rn1(10, 2)):
        mmx, mmy = mazexy(map_, des.frame, rng)
        mksobj_at(world, rng, int(O.BOULDER), (mmx, mmy), lev)
    # C: rn2(3) -- 0..2 minotaurs
    minotaur = MONS[PM_NAMES.index("minotaur")]
    assert minotaur is not None
    for _ in range(rng.rn2(3)):
        mmx, mmy = mazexy(map_, des.frame, rng)
        makemon(world, rng, minotaur, (mmx, mmy), NO_MM_FLAGS, map_=map_, lev=lev)
    # C: rn1(5, 7) -- 7..11 random monsters
    for _ in range(rng.rn1(5, 7)):
        mmx, mmy = mazexy(map_, des.frame, rng)
        makemon(world, rng, None, (mmx, mmy), NO_MM_FLAGS, map_=map_, lev=lev)
    # C: rn1(6, 7) -- 7..12 gold piles
    for _ in range(rng.rn1(6, 7)):
        mmx, mmy = mazexy(map_, des.frame, rng)
        mkgold(world, rng, 0, (mmx, mmy), lev)
    # C: rn1(6, 7) -- 7..12 maze traps
    for _ in range(rng.rn1(6, 7)):
        mktrap_maze(des, rng)


# ------------------------------------------------------------
# pick_vibrasquare_location (C: mkmaze.c 1041-1093) -- the vibrating
# square of the invocation level
# ------------------------------------------------------------


def pick_vibrasquare_location(
    world: "World", map_: "Map", frame: Frame, rng: Any
) -> Pos:
    """C: pick_vibrasquare_location (mkmaze.c 1041-1093) -- choose the
    square where the stairs down to Moloch's Sanctum will ultimately be
    created (the invocation level's "vibrating square").

    The answer lands in ``map_.inv_pos`` (C: svi.inv_pos).  C's do/while
    draws a candidate in the margins (ran1(x_range, x_maze_min +
    INVPOS_X_MARGIN + 1) = 7.. on the standard 80x21 map), gives up
    after 1000 tries (keeping the last draw), and loops while the
    CANDIDATE is bad: on the up staircase's row / column / diagonal,
    within INVPOS_DISTANCE (11) of it, on terrain that is not SPACE_POS,
    or already ``occupied`` (a trap / furniture / pool / lava).  With no
    up staircase at all the while reads false on its first test -- the
    FIRST draw is the answer.

    The position is picked BEFORE the down staircase would be made (C
    1214-1217), so the pick cannot see the stairs down.

    C's "maze is too small!" debugpline (1068-1072) is not reprinted (a
    debug line: no observable).
    """
    from .hacklib import distmin
    from .mkroom import occupied
    from .stairs import stairway_find_dir
    from .types import space_pos

    x_maze_min = 2  # C: 1049
    y_maze_min = 2  # C: 1050
    invpos_x_margin = 6 - 2  # C: 1062
    invpos_y_margin = 5 - 2  # C: 1063
    invpos_distance = 11  # C: 1064
    x_range = frame.x_maze_max - x_maze_min - 2 * invpos_x_margin - 1
    y_range = frame.y_maze_max - y_maze_min - 2 * invpos_y_margin - 1

    map_.inv_pos = (0, 0)  # C: 1073
    traps = [t for t in world.traps.values() if t.lev == world.lev]
    trycnt = 0
    x = y = 0
    while True:
        x = rng.rn1(x_range, x_maze_min + invpos_x_margin + 1)  # C: 1075
        y = rng.rn1(y_range, y_maze_min + invpos_y_margin + 1)  # C: 1076
        trycnt += 1
        if trycnt > 1000:  # C: 1079-1080
            break
        stway = stairway_find_dir(world.stairs, True)  # C: 1081
        if stway is None:
            break
        sx, sy = stway.pos
        if not (
            x == sx  # C: 1082 -- the direct line
            or y == sy
            or abs(x - sx) == abs(y - sy)
            or distmin((x, y), (sx, sy)) <= invpos_distance
            or not space_pos(map_.tile_at((x, y)).typ)
            or occupied(map_, traps, (x, y))
        ):
            break
    map_.inv_pos = (x, y)  # C: 1086-1087
    return (x, y)


def invocation_pos(world: "World", map_: "Map", pos: Pos) -> bool:
    """C: invocation_pos (hack.c 981-986) -- is ``pos`` the vibrating
    square on the invocation LEVEL?

    C's two globals (Invocation_lev(&u.uz) and svi.inv_pos) become the
    explicit world + map pair.  C's callers (apply.c 1212 / 1364,
    spell.c 241, hack.c 3067, artifact.c 2516, getpos.c 427) are
    unported; the port's home is beside the writer.
    """
    from .dungeon import invocation_lev

    return invocation_lev(world) and pos == map_.inv_pos


# ------------------------------------------------------------
# makemaz (C: mkmaze.c 1126-1223) -- the maze-level generator tail
# ------------------------------------------------------------


def makemaz(world: "World", map_: "Map", frame: Frame, rng: Any, lev: int) -> None:
    """C: makemaz (mkmaze.c 1126-1223) -- generate a maze level.

    The protofile NAMING half (1129-1195: Is_special / rndlevs /
    svd.dungeons[].proto / the SPLEVTYPE env var / load_special) is a
    NAMED SKIP -- the port has no proto-level registry, so the function
    always takes the "make a maze" tail (C's load_special-failure arm).

    SKIP: mkmaze.c 1129-1195 — needs proto-registry — the protofile naming / load_special arm (no proto-level registry yet)

    The rest is C's verbatim:

      - is_maze_lev = 1; corrmaze = !rn2(3) (1197-1198);
      - create_maze(-1, -1, !rn2(5)) unless Invocation_lev (then
        create_maze(1, 1, FALSE)) (1200-1204);
      - wallification(2, 2, x_maze_max, y_maze_max) when NOT a corrmaze
        (1206-1207);
      - an up staircase at a mazexy square; then a down staircase at
        another -- or, ON the invocation level, pick_vibrasquare_location
        + the VIBRATING_SQUARE trap instead (1209-1217);
      - place_branch (1220) through core.mklev.place_branch -- the
        maze-level find_branch_room arm (no rooms) is C's mazexy
        square, pre-picked here and passed as the explicit (x, y);
      - populate_maze (1222).
    """
    from .dungeon import invocation_lev, is_branchlev
    from .splev import wallification
    from .types import DLevel

    # C's u.uz is the level being BUILT; the port passes the level in
    # hand (the hero may still stand on another level), so every
    # u.uz-reading predicate takes the DLevel pair the callers build.
    dlev = DLevel(dnum=world.uz.dnum, dlevel=lev)
    inv = invocation_lev(world, dlev)

    map_.flags.is_maze_lev = True
    map_.flags.corrmaze = bool(rng.rn2(3) == 0)  # C: !rn2(3)

    # C: 1200-1204: ``if (!Invocation_lev(&u.uz) && rn2(2))
    # create_maze(-1, -1, !rn2(5)); else create_maze(1, 1, FALSE);``.
    # The rn2(2) gate and the ``!rn2(5)`` were both missing in the
    # Wave-184 port (Wave 187 fix).
    if not inv and rng.rn2(2):
        create_maze(map_, frame, rng, -1, -1, rng.rn2(5) == 0)
    else:
        create_maze(map_, frame, rng, 1, 1, False)

    if not map_.flags.corrmaze:
        wallification(map_, 2, 2, frame.x_maze_max, frame.y_maze_max)

    # C: 1209-1217 -- an up staircase at a mazexy square; on the
    # invocation level the down staircase is replaced by the vibrating
    # square (pick_vibrasquare_location + the VIBRATING_SQUARE trap).
    mmx, mmy = mazexy(map_, frame, rng)
    mklev.mkstairs(map_, world.stairs, mmx, mmy, True)
    if not inv:
        mmx, mmy = mazexy(map_, frame, rng)
        mklev.mkstairs(map_, world.stairs, mmx, mmy, False)
    else:
        pick_vibrasquare_location(world, map_, frame, rng)
        mklev.mktrap(world, rng, lev, 0, map_.inv_pos, TrapType.VIBRATING_SQUARE)

    # C: place_branch(Is_branchlev(&u.uz), 0, 0) -- the maze-level
    # find_branch_room arm (no rooms) picks a mazexy square.
    from .mklev import place_branch

    if is_branchlev(world, dlev) is not None:
        mmx, mmy = mazexy(map_, frame, rng)
        place_branch(
            world, map_, world.stairs, list(world.traps.values()), rng, lev, mmx, mmy
        )

    populate_maze_from_map(world, map_, frame, rng)


# ------------------------------------------------------------
# baalz_fixup (mkmaze.c 474-566)
# ------------------------------------------------------------


def baalz_fixup(world: "World", map_: "Map", rng: Any) -> None:
    """C: baalz_fixup (mkmaze.c 474-566) -- fix up Baalzebub's lair, which
    depicts a level-sized beetle whose legs are walls within solid rock
    (regular wallification would classify them as superfluous and get
    rid of them).

    Called from fixup_special's level-identity arm (mkmaze.c 691-693)
    when the level being fixed up IS Baalzebub's.  C's two ``gb.bughack``
    boxes (core.splev.BUGHACK) are the whole point: the ``inarea`` box
    is the rectangle the wall passes must leave alone (wall_cleanup
    skips it, fix_wall_spines reads iswall instead of iswall_or_stone
    inside), and the two ``delarea`` corners are the squares the two
    temporary POOL marks sat on -- they get the "separated legs" corner
    fixup after the wallification.

    C's order, verbatim:

      1. inarea.x1 / x2 from the W_NONDIGGABLE walls on the middle row
         (ROWNO / 2); inarea.y1 / y2 from the column inarea.x1 (492-508);
      2. the two POOLs become HWALL (the delarea corners), the IRONBARS
         "eyes" lose the W_NONDIGGABLE in front of them (510-531);
      3. wallification over the box padded by 2 (533-536) -- with the
         box installed, so the legs survive;
      4. the two corner fixups (541-557): a TLWALL / TRWALL above a
         TUWALL (and below a TDWALL) becomes BRCORNER / BLCORNER (and
         TRCORNER / TLCORNER) with the square below / above turned into
         HWALL, and a monster caught on the temporary pool square is
         relocated (C's rloc);
      5. the boxes are reset to C's "no box" value (559-565).

    C's ``gb.bughack`` pair is reset by this function's own tail (C
    559-565), so a level built after Baalzebub's sees the empty box --
    the port does the same through core.splev.BUGHACK.
    """
    from . import splev
    from .teleport import rloc

    rowno = map_.height
    colno = map_.width

    # C 491-499: the low and high x of the to-be-wallified portion.
    # C's `if (!lastx)` is its "first hit" sentinel (a hit at x == 0
    # re-arms it -- C's own quirk, kept).
    y = rowno // 2
    lastx = 0
    x1 = colno
    for x in range(colno):
        if map_.tile_at((x, y)).wall_info & W_NONDIGGABLE:
            if not lastx:
                x1 = x + 1
            lastx = x
    # C: ((lastx > inarea.x1) ? lastx : x) - 1, with x == COLNO after the loop
    x2 = (lastx if lastx > x1 else colno) - 1

    # C 500-508: the low and high y from the column inarea.x1.  A level
    # with NO nondiggable square on its middle row leaves x1 == COLNO --
    # C then reads levl[COLNO][*] (its array has the slack); the port
    # skips the scan and keeps the empty box (the same answer).
    y1 = rowno
    y2 = 0
    if x1 < colno:
        lasty = 0
        for y in range(rowno):
            if map_.tile_at((x1, y)).wall_info & W_NONDIGGABLE:
                if not lasty:
                    y1 = y + 1
                lasty = y
        y2 = (lasty if lasty > y1 else rowno) - 1

    splev.BUGHACK.inarea = (x1, y1, x2, y2)

    # C 509-531: the two temporary pools (and the iron-bar "eyes").
    # delarea starts at C's reset value -- its x1 == COLNO is the
    # "unset" sentinel (the port re-seeds it here because its maps are
    # not always 80x21, so the module default cannot carry C's value).
    delarea = [colno, rowno, 0, 0]
    for x in range(x1, x2 + 1):
        for y in range(y1, y2 + 1):
            tile = map_.tile_at((x, y))
            if tile.typ == TerrainType.POOL:
                tile.typ = TerrainType.HWALL
                if delarea[0] == colno:
                    delarea[0], delarea[1] = x, y
                else:
                    delarea[2], delarea[3] = x, y
            elif tile.typ == TerrainType.IRONBARS:
                # C 518-531: the novelty "eyes" -- allow digging in
                # front of the bars (the nondiggable bit is cleared)
                if _isok_map(map_, x - 1, y) and (
                    map_.tile_at((x - 1, y)).wall_info & W_NONDIGGABLE
                ):
                    map_.tile_at((x - 1, y)).wall_info &= ~W_NONDIGGABLE
                    if _isok_map(map_, x - 2, y):
                        map_.tile_at((x - 2, y)).wall_info &= ~W_NONDIGGABLE
                elif _isok_map(map_, x + 1, y) and (
                    map_.tile_at((x + 1, y)).wall_info & W_NONDIGGABLE
                ):
                    map_.tile_at((x + 1, y)).wall_info &= ~W_NONDIGGABLE
                    if _isok_map(map_, x + 2, y):
                        map_.tile_at((x + 2, y)).wall_info &= ~W_NONDIGGABLE
    splev.BUGHACK.delarea = (delarea[0], delarea[1], delarea[2], delarea[3])

    # C 533-536: the wallification of the padded box (inside the bughack
    # box, so the legs are protected)
    splev.wallification(
        map_,
        max(x1 - 2, 1),
        max(y1 - 2, 0),
        min(x2 + 2, colno - 1),
        min(y2 + 2, rowno - 1),
    )

    # C 538-557: the "rear-most legs" fixup -- the first joint on the top
    # and on the bottom got a bogus extra connection to the room area.
    dx1, dy1 = delarea[0], delarea[1]
    if _isok_map(map_, dx1, dy1) and map_.tile_at((dx1, dy1)).typ in (
        TerrainType.TLWALL,
        TerrainType.TRWALL,
    ):
        if _isok_map(map_, dx1, dy1 + 1) and (
            map_.tile_at((dx1, dy1 + 1)).typ == TerrainType.TUWALL
        ):
            map_.tile_at((dx1, dy1)).typ = (
                TerrainType.BRCORNER
                if map_.tile_at((dx1, dy1)).typ == TerrainType.TLWALL
                else TerrainType.BLCORNER
            )
            map_.tile_at((dx1, dy1 + 1)).typ = TerrainType.HWALL
            mon = world.monster_at((dx1, dy1))
            if mon is not None and not mon.is_hero:  # C: m_at (no hero)
                rloc(world, mon, rng, msg=False)

    dx2, dy2 = delarea[2], delarea[3]
    if _isok_map(map_, dx2, dy2) and map_.tile_at((dx2, dy2)).typ in (
        TerrainType.TLWALL,
        TerrainType.TRWALL,
    ):
        if _isok_map(map_, dx2, dy2 - 1) and (
            map_.tile_at((dx2, dy2 - 1)).typ == TerrainType.TDWALL
        ):
            map_.tile_at((dx2, dy2)).typ = (
                TerrainType.TRCORNER
                if map_.tile_at((dx2, dy2)).typ == TerrainType.TLWALL
                else TerrainType.TLCORNER
            )
            map_.tile_at((dx2, dy2 - 1)).typ = TerrainType.HWALL
            mon = world.monster_at((dx2, dy2))
            if mon is not None and not mon.is_hero:  # C: m_at (no hero)
                rloc(world, mon, rng, msg=False)

    # C 559-565: reset the boxes (C's "no box" value, the low corner
    # past the map so within_bounded_area fails on its first test)
    splev.BUGHACK.inarea = (colno, rowno, 0, 0)
    splev.BUGHACK.delarea = (colno, rowno, 0, 0)


def populate_maze_from_map(world: "World", map_: "Map", frame: Frame, rng: Any) -> None:
    """populate_maze for the makemaz path (no Des yet -- the maze-level
    generator builds the map before the special-level coder runs).
    Wraps the level in a throwaway Des so populate_maze's shape stays
    ONE implementation."""
    from .des import Des

    des = Des(world=world, map=map_, rng=rng, frame=frame)
    populate_maze(des)
