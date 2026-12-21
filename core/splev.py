"""The special-level loader: the `load_special` post passes (PLAN-SPLEV
phase 6).

Port of ``src/sp_lev.c``'s ``load_special`` (6463-6512) and the passes it
calls, plus the two passes the port's own ``core.des.finalize_level``
names and delegates here.

C provenance (spans verified against nethack_index/symbols):

  src/sp_lev.c   load_special           6463-6512
                 create_des_coder       6453-6458
                 sp_level_coder_init    6345-6386
                 lspo_finalize_level    6023-6074 (the ORDER the port's
                                    core.des.finalize_level names)
                 link_doors_rooms       1121-1142
                 set_door_orientation   1041-1085
                 shared_with_room       1088-1106
                 maybe_add_door         1109-1118
                 remove_boundary_syms   1015-1038
                 map_cleanup            327-356
                 solidify_map           314-323
                 flip_level             532-922
                 flip_level_rnd         966-982
                 flip_dbridge_vertical  441-453
                 flip_dbridge_horizontal 427-439
                 flip_encoded_dir_bits  498-514
                 flip_visuals           457-495
                 generate_way_out_method 5155-5224
                 ensure_way_out         5226-5265
  src/mkmaze.c   iswall                 44-55
                 iswall_or_stone        58-66
                 is_solid               69-73
                 extend_spine           165-194
                 wall_cleanup           197-225
                 fix_wall_spines        228-287
                 wallification          289-294
                 get_level_extends      1353-1427
                 fixup_special          569-704
  src/mklev.c    count_level_features   827-842
  src/detect.c   premap_detect          2133-2159
  include/rm.h   IS_DOORJOIN            122

The port's shape (PLAN-SPLEV.md §9 -- "the coder must be a value"):

  - ``load_special`` takes the ``Des`` the caller built (the port's
    equivalent of C's ``create_des_coder``: the coder is an explicit
    value, never an ambient global) and runs the passes in C's order.
    There is no Lua here: the "run the program" half is the caller's
    (phase 7's level programs call ``core.des`` directly), so this
    module owns the passes AROUND it.
  - C's globals become the explicit state they already have: ``svr.rooms``
    is ``Map.rooms``, ``svd.doors[]`` is ``Map.doors``, ``svl.level.flags``
    is ``Map.flags``, ``gl.lregions`` is ``Map.lregions``,
    ``sve.exclusion_zones`` is ``Map.exclusions``, ``SpLev_Map`` is
    ``Des.splev_map``, ``gs.stairs`` is ``World.stairs``, ``gf.ftrap`` /
    ``fobj`` / ``fmon`` / ``head_engr`` / ``gr.regions`` are the World's
    per-level dicts and lists.
  - ``flip_level``'s ``extras`` argument (C's ``#wizfliplevel`` half:
    the ball and chain, the migrating monsters, the hero's own
    position, ``flip_visuals``, ``vision_reset``) is NOT ported -- level
    creation is the only caller in this wave, so ``extras`` is False
    throughout and the ``extras``-only arms carry SKIP: rows.
  - ``fixup_special``'s level-identity half reads C's ``u.uz`` through
    the topology (``world.uz`` + core.dungeon's predicates, Wave 196):
    the ``Is_stronghold`` graveyard flag, the Baalzebub arm
    (core.mkmaze.baalz_fixup) and the Mine Town ``has_town`` flag are
    LIVE, and Wave 197 added the medusa level's scoreboard statues
    (``_medusa_statues`` -> ``mkobj.mk_tt_object`` -> ``core.topten``).
    The arms that still wait carry SKIP rows: the water / air level's
    ``setup_waterlevel`` (the Elemental Planes), the quest cleric's
    graveyard flag (no role selection) and the ransacked Mines'
    ``stolen_booty`` (the orc gang).  The ``place_lregion`` /
    ``place_branch`` machinery the LR_BRANCH / LR_PORTAL / LR_UPSTAIR /
    LR_DOWNSTAIR arms call is phase 8 (the branch stairs).
  - ``gb.bughack`` (the two Baalzebub boxes the wall passes read) is
    the one C global the port keeps as a module-level value
    (``BUGHACK``, C's decl.c 227-229 initial value): baalz_fixup
    installs the boxes, runs the wallification and resets them.

Divergences (planned, not accidental):

  - C's ``wallification(1, 0, COLNO - 1, ROWNO - 1)`` covers the whole
    80x21 map; the port's map is the level's own size, so the pass
    covers ``(1, 0, map.width - 1, map.height - 1)``.
  - C's ``wall_cleanup`` / ``fix_wall_spines`` panic on out-of-range
    bounds; the port CLAMPS them to the map instead (a smaller map is
    the port's own shape, not a caller bug).
  - ``ensure_way_out``'s ``Can_fall_thru`` gate is always TRUE here (the
    hero can always fall through), and its escape-item list
    (ROLL_FROM of six) is reduced to the port's random object; the arms
    that need unported machinery carry a SKIP: row.
  - ``flip_level`` flips the level's OWN records (items / traps /
    monsters / stairs / engravings / regions / rooms / doors) and the
    map; C's per-square ``svl.level.objects[x][y]`` /
    ``monsters[x][y]`` arrays are the port's ``World.items`` /
    ``World.actors`` dicts filtered by position, so the swap is a
    position swap on the records (the C chain-swap has no port
    equivalent -- the dict IS the chain).
"""

from __future__ import annotations

import dataclasses
from typing import Any, List, Tuple

from .engrave import del_engr_at, engr_at
from .hacklib import swapbits
from .mklev import add_door, count_level_features, mktrap
from .selection import Selection, floodfillchk_match_accessible
from .types import (
    W_NONDIGGABLE,
    W_NONPASSWALL,
    Map,
    Pos,
    Room,
    Stairway,
    TerrainType,
    Trap,
    TrapType,
    World,
    accessible,
    is_door,
    is_lava,
    is_obstructed,
    is_pool,
    is_stwall,
    is_wall,
)

__all__ = [
    "link_doors_rooms",
    "set_door_orientation",
    "shared_with_room",
    "maybe_add_door",
    "remove_boundary_syms",
    "map_cleanup",
    "solidify_map",
    "iswall",
    "iswall_or_stone",
    "is_solid",
    "extend_spine",
    "BugHack",
    "BUGHACK",
    "within_bounded_area",
    "wall_cleanup",
    "fix_wall_spines",
    "wallification",
    "get_level_extends",
    "flip_level",
    "flip_level_rnd",
    "flip_encoded_dir_bits",
    "ensure_way_out",
    "generate_way_out_method",
    "fixup_special",
    "premap_detect",
    "load_special",
]


# ------------------------------------------------------------
# the map readers the wall passes share
# ------------------------------------------------------------


def _in_bounds(map_: Map, x: int, y: int) -> bool:
    return 0 <= x < map_.width and 0 <= y < map_.height


def _typ(map_: Map, x: int, y: int) -> TerrainType:
    """The tile's terrain, or STONE out of bounds (C reads levl[x][y]
    unchecked over COLNO x ROWNO; the port's map is the level's own
    size, so a square outside it is bare rock)."""
    if not _in_bounds(map_, x, y):
        return TerrainType.STONE
    return map_.tile_at((x, y)).typ


# ------------------------------------------------------------
# link_doors_rooms / set_door_orientation (1121-1142, 1041-1085)
# ------------------------------------------------------------


def _is_wall_or_door(typ: TerrainType) -> bool:
    """C's neighbour test at 1064-1075:
    ``IS_WALL(typ) || IS_DOOR(typ) || typ == SDOOR``.  Note it reads
    IS_WALL TOO -- a plain wall answers it (which is what makes a
    secret door in a corridor horizontal); IRONBARS does NOT (only the
    out-of-bounds fallback's IS_DOORJOIN reads those)."""
    return is_wall(typ) or is_door(typ) or typ == TerrainType.SDOOR


def is_doorjoin(typ: TerrainType) -> bool:
    """C: IS_DOORJOIN (rm.h 122) -- ``IS_OBSTRUCTED(typ) || typ ==
    IRONBARS``: the terrain family a secret door counts as an implicit
    wall against."""
    return is_obstructed(typ) or typ == TerrainType.IRONBARS


def set_door_orientation(map_: Map, x: int, y: int) -> None:
    """C: set_door_orientation (1041-1085) -- the secret door's
    orientation: horizontal when a wall or a door sits to the left or
    the right and NOT both above and below.  The four-neighbour test
    first; the out-of-bounds-is-an-implicit-wall fallback only when no
    neighbour is a wall / door / sdoor at all (C 1076-1083)."""
    wleft = _is_wall_or_door(_typ(map_, x - 1, y))
    wright = _is_wall_or_door(_typ(map_, x + 1, y))
    wup = _is_wall_or_door(_typ(map_, x, y - 1))
    wdown = _is_wall_or_door(_typ(map_, x, y + 1))
    if not (wleft or wright or wup or wdown):
        wleft = not _in_bounds(map_, x - 1, y) or is_doorjoin(_typ(map_, x - 1, y))
        wright = not _in_bounds(map_, x + 1, y) or is_doorjoin(_typ(map_, x + 1, y))
        wup = not _in_bounds(map_, x, y - 1) or is_doorjoin(_typ(map_, x, y - 1))
        wdown = not _in_bounds(map_, x, y + 1) or is_doorjoin(_typ(map_, x, y + 1))
    # C 1084: horizontal when the left-or-right pair answers and the
    # up-and-down pair does not BOTH answer
    map_.tile_at((x, y)).horizontal = bool((wleft or wright) and not (wup and wdown))


def shared_with_room(map_: Map, x: int, y: int, droom: Room) -> bool:
    """C: shared_with_room (1088-1106) -- is (x, y) right next to
    `droom` (a room square adjacent to it on the far side of its own
    rectangle edge)?"""
    rmno = map_.room_of(droom)
    if not _in_bounds(map_, x, y):
        return False
    if map_.tile_at((x, y)).roomno == rmno and not map_.tile_at((x, y)).edge:
        return False
    if _in_bounds(map_, x - 1, y) and map_.tile_at((x - 1, y)).roomno == rmno:
        if x - 1 <= droom.hx:
            return True
    if _in_bounds(map_, x + 1, y) and map_.tile_at((x + 1, y)).roomno == rmno:
        if x + 1 >= droom.lx:
            return True
    if _in_bounds(map_, x, y - 1) and map_.tile_at((x, y - 1)).roomno == rmno:
        if y - 1 <= droom.hy:
            return True
    if _in_bounds(map_, x, y + 1) and map_.tile_at((x, y + 1)).roomno == rmno:
        if y + 1 >= droom.ly:
            return True
    return False


def maybe_add_door(map_: Map, x: int, y: int, droom: Room) -> None:
    """C: maybe_add_door (1109-1118) -- add the door at (x, y) to
    `droom` when the square is inside it, carries its number, or shares
    with it."""
    if droom.hx < 0:
        return
    tile = map_.tile_at((x, y))
    inside = (not droom.irregular) and _inside_room(droom, x, y)
    if (
        inside
        or tile.roomno == map_.room_of(droom)
        or shared_with_room(map_, x, y, droom)
    ):
        add_door(map_, x, y, droom)


def _inside_room(room: Room, x: int, y: int) -> bool:
    """C: inside_room (mkroom.c) -- is (x, y) in the room?  C tests the
    rectangle including the wall ring; the port's Room carries no
    rectangle helper, so the four bounds are read here (an irregular
    room never reaches this: maybe_add_door gates on `not irregular`).
    """
    return room.lx - 1 <= x <= room.hx + 1 and room.ly - 1 <= y <= room.hy + 1


def link_doors_rooms(map_: Map) -> None:
    """C: link_doors_rooms (1121-1142) -- link every door in the map to
    its room(s), setting the secret door's orientation on the way (a
    door the MAP...ENDMAP section wrote without an explicit DOOR
    directive still gets its horizontal bit)."""
    for y in range(map_.height):
        for x in range(map_.width):
            if not _is_wall_or_door(map_.tile_at((x, y)).typ):
                continue
            set_door_orientation(map_, x, y)
            for room in map_.rooms:
                maybe_add_door(map_, x, y, room)
                for sidx in room.sbrooms:
                    maybe_add_door(map_, x, y, map_.subrooms[sidx])


# ------------------------------------------------------------
# remove_boundary_syms (1015-1038)
# ------------------------------------------------------------


def remove_boundary_syms(map_: Map, splev_map: set) -> None:
    """C: remove_boundary_syms (1015-1038) -- a CROSSWALL the des layer
    wrote becomes ROOM once the regions are laid out (the invisible
    boundary the door syms would look bad on).

    C's search loop is over ``gx.x_maze_max`` / ``gy.y_maze_max`` (the
    maze bounds, 0 on an ordinary level), so the whole map is the port's
    reading of it."""
    has_bounds = any(
        map_.tile_at((x, y)).typ == TerrainType.CROSSWALL
        for y in range(map_.height)
        for x in range(map_.width)
    )
    if not has_bounds:
        return
    for y in range(map_.height):
        for x in range(map_.width):
            if (
                map_.tile_at((x, y)).typ == TerrainType.CROSSWALL
                and (x, y) in splev_map
            ):
                map_.tile_at((x, y)).typ = TerrainType.ROOM


# ------------------------------------------------------------
# map_cleanup / solidify_map (327-356, 314-323)
# ------------------------------------------------------------


def _is_undestroyable_trap(trap: Trap) -> bool:
    """C: undestroyable_trap (trap.c) -- the trap kinds a wand of
    digging / a kick cannot destroy.  The port's subset: the magical
    traps (no digging / kicking arm exists for them in the port's trap
    table)."""
    return trap.trap_type in (
        TrapType.MAGIC_PORTAL,
        TrapType.VIBRATING_SQUARE,
        TrapType.MAGIC_TRAP,
    )


def map_cleanup(world: World, map_: Map) -> None:
    """C: map_cleanup (327-356) -- the post-level-creation cleanup: a
    boulder, a trap or an engraving on lava or in a pool goes.

    The boulder arm is table-dead: the port generates no boulders
    (``needs boulders``), so the walk is written but never fires; C's
    ``obfree`` is the port's ``invent.delobj``.
    """
    from .invent import delobj  # local import: invent reads no cycle

    lev = world.lev
    for y in range(map_.height):
        for x in range(map_.width):
            typ = map_.tile_at((x, y)).typ
            if not (is_lava(typ) or is_pool(typ)):
                continue
            pos: Pos = (x, y)
            # C: the boulders on liquid (the port has none -- named above)
            for item in list(world.items.values()):
                if item.lev == lev and item.pos == pos:
                    delobj(world, item.id)
            # C: traps on liquid (an undestroyable trap stays)
            for tid, trap in list(world.traps.items()):
                if (
                    trap.lev == lev
                    and trap.pos == pos
                    and not _is_undestroyable_trap(trap)
                ):
                    del world.traps[tid]
            # C: engravings on liquid
            if engr_at(map_, x, y) is not None:
                del_engr_at(map_, x, y)


def solidify_map(map_: Map, splev_map: set) -> None:
    """C: solidify_map (314-323) -- every stone square the des layer did
    NOT write becomes non-diggable / non-passwall (the `solidify` level
    flag)."""
    for y in range(map_.height):
        for x in range(map_.width):
            if is_stwall(map_.tile_at((x, y)).typ) and (x, y) not in splev_map:
                tile = map_.tile_at((x, y))
                tile.wall_info |= W_NONDIGGABLE | W_NONPASSWALL


# ------------------------------------------------------------
# wallification (mkmaze.c 165-294)
# ------------------------------------------------------------


def iswall(map_: Map, x: int, y: int) -> bool:
    """C: iswall (mkmaze.c 44-55) -- can a wall spine join here?  (a
    wall, a door, lavawall, water, a secret door or iron bars; out of
    bounds is NOT a wall)."""
    if not _in_bounds(map_, x, y):
        return False
    typ = map_.tile_at((x, y)).typ
    return (
        is_wall(typ)
        or is_door(typ)
        or typ
        in (
            TerrainType.LAVAWALL,
            TerrainType.WATER,
            TerrainType.SDOOR,
            TerrainType.IRONBARS,
        )
    )


def iswall_or_stone(map_: Map, x: int, y: int) -> bool:
    """C: iswall_or_stone (mkmaze.c 58-66) -- iswall, or stone, or out
    of bounds (out of bounds IS stone)."""
    if not _in_bounds(map_, x, y):
        return True
    return _typ(map_, x, y) == TerrainType.STONE or iswall(map_, x, y)


def is_solid(map_: Map, x: int, y: int) -> bool:
    """C: is_solid (mkmaze.c 69-73) -- out of bounds, a wall or rock."""
    return not _in_bounds(map_, x, y) or is_stwall(_typ(map_, x, y))


def extend_spine(locale: List[List[bool]], wall_there: bool, dx: int, dy: int) -> int:
    """C: extend_spine (mkmaze.c 165-194) -- extend a wall spine in the
    (dx, dy) direction?  C's ``locale[3][3]`` is indexed ``[x][y]`` (the
    first index is the COLUMN), so the EW test reads the left and right
    columns and the NS test reads the top and bottom rows."""
    nx = 1 + dx
    ny = 1 + dy
    if not wall_there:
        return 0
    if dx:
        # EW are wall/stone and the diagonals are wall/stone
        if locale[1][0] and locale[1][2] and locale[nx][0] and locale[nx][2]:
            return 0
        return 1
    # NS are wall/stone and the diagonals are wall/stone
    if locale[0][1] and locale[2][1] and locale[0][ny] and locale[2][ny]:
        return 0
    return 1


# C: mkmaze.c 243-246's spine_array[16] -- the wall type a connected
# wall becomes, indexed by the four NSEW extension bits.  Value 0 is a
# free-standing wall and is LEFT ALONE (C 284's `if (bits)`).
_SPINE_ARRAY = (
    TerrainType.VWALL,  # 0: free-standing (never read -- C's `if (bits)`)
    TerrainType.HWALL,  # 1: north
    TerrainType.HWALL,  # 2: west
    TerrainType.HWALL,  # 3: west+north
    TerrainType.VWALL,  # 4: east
    TerrainType.TRCORNER,  # 5: east+north
    TerrainType.TLCORNER,  # 6: east+west
    TerrainType.TUWALL,  # 7: east+west+north
    TerrainType.VWALL,  # 8: south
    TerrainType.BRCORNER,  # 9: south+north
    TerrainType.BLCORNER,  # 10: south+west
    TerrainType.TDWALL,  # 11: south+west+north
    TerrainType.VWALL,  # 12: south+east
    TerrainType.TLWALL,  # 13: south+east+north
    TerrainType.TRWALL,  # 14: south+east+west
    TerrainType.CROSSWALL,  # 15: all four
)


# C: gb.bughack (decl.h 210, decl.c 227-229) -- the two boxes
# baalz_fixup (core.mkmaze) installs around Baalzebub's "beetle" so that
# the wall passes leave its legs alone: wall_cleanup skips the box and
# fix_wall_spines reads iswall (not iswall_or_stone) inside it.  C's
# initial value is the "no box" rectangle {COLNO, ROWNO, 0, 0} (its low
# corner is past the map, so within_bounded_area fails on the first
# test) -- the same pair baalz_fixup resets them to (mkmaze.c 559-565).
# The port keeps the pair as one module-level value: the box is read
# three frames down inside the wall passes, and a parameter would be a
# lie about C's own shape (the one place a C global IS the right shape).
@dataclasses.dataclass
class BugHack:
    """C: gb.bughack (mkmaze.c 474-566's two boxes)."""

    inarea: Tuple[int, int, int, int] = (80, 21, 0, 0)
    delarea: Tuple[int, int, int, int] = (80, 21, 0, 0)


BUGHACK = BugHack()


def within_bounded_area(x: int, y: int, box: Tuple[int, int, int, int]) -> bool:
    """C: within_bounded_area (dungeon.h 144-145) -- the box test the
    baalz bughack box and the exclusion zones both read."""
    x1, y1, x2, y2 = box
    return x1 <= x <= x2 and y1 <= y <= y2


def wall_cleanup(map_: Map, x1: int, y1: int, x2: int, y2: int) -> None:
    """C: wall_cleanup (mkmaze.c 197-225) -- a wall totally surrounded
    by rock becomes rock."""
    x1 = max(x1, 0)
    y1 = max(y1, 0)
    x2 = min(x2, map_.width - 1)
    y2 = min(y2, map_.height - 1)
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            # C 211-214: the baalz "insect" box is protected from cleanup
            if within_bounded_area(x, y, BUGHACK.inarea):
                continue
            typ = map_.tile_at((x, y)).typ
            if not is_wall(typ) or typ == TerrainType.DBWALL:
                continue
            if (
                is_solid(map_, x - 1, y - 1)
                and is_solid(map_, x - 1, y)
                and is_solid(map_, x - 1, y + 1)
                and is_solid(map_, x, y - 1)
                and is_solid(map_, x, y + 1)
                and is_solid(map_, x + 1, y - 1)
                and is_solid(map_, x + 1, y)
                and is_solid(map_, x + 1, y + 1)
            ):
                map_.tile_at((x, y)).typ = TerrainType.STONE


def fix_wall_spines(map_: Map, x1: int, y1: int, x2: int, y2: int) -> None:
    """C: fix_wall_spines (mkmaze.c 228-287) -- correct the wall types
    so they extend and connect to each other.

    C's ``loc_f`` (261-265): inside the ``gb.bughack.inarea`` box (the
    Baalzebub insect legs) the location predicate is ``iswall`` -- rock
    does not count as a wall there, so the beetle's legs keep their
    shape -- and ``iswall_or_stone`` everywhere else.  ``locale[3][3]``
    is indexed ``[column][row]`` (C 266-275), the same order
    ``extend_spine`` reads.
    """
    x1 = max(x1, 0)
    y1 = max(y1, 0)
    x2 = min(x2, map_.width - 1)
    y2 = min(y2, map_.height - 1)
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            typ = map_.tile_at((x, y)).typ
            if not is_wall(typ) or typ == TerrainType.DBWALL:
                continue
            loc_f = (
                iswall if within_bounded_area(x, y, BUGHACK.inarea) else iswall_or_stone
            )
            # C's locale[3][3] is indexed [column][row] (mkmaze.c 266-275)
            locale: List[List[bool]] = [
                [
                    loc_f(map_, x - 1, y - 1),
                    loc_f(map_, x - 1, y),
                    loc_f(map_, x - 1, y + 1),
                ],
                [
                    loc_f(map_, x, y - 1),
                    False,
                    loc_f(map_, x, y + 1),
                ],
                [
                    loc_f(map_, x + 1, y - 1),
                    loc_f(map_, x + 1, y),
                    loc_f(map_, x + 1, y + 1),
                ],
            ]
            bits = (
                (extend_spine(locale, iswall(map_, x, y - 1), 0, -1) << 3)
                | (extend_spine(locale, iswall(map_, x, y + 1), 0, 1) << 2)
                | (extend_spine(locale, iswall(map_, x + 1, y), 1, 0) << 1)
                | extend_spine(locale, iswall(map_, x - 1, y), -1, 0)
            )
            # C 284: don't change the type of a free-standing wall
            if bits:
                map_.tile_at((x, y)).typ = _SPINE_ARRAY[bits]


def wallification(map_: Map, x1: int, y1: int, x2: int, y2: int) -> None:
    """C: wallification (mkmaze.c 289-294) -- the two wall passes, in
    C's order."""
    wall_cleanup(map_, x1, y1, x2, y2)
    fix_wall_spines(map_, x1, y1, x2, y2)


# ------------------------------------------------------------
# flip_level (532-922) / flip_level_rnd (966-982)
# ------------------------------------------------------------


def _flipx(x: int, minx: int, maxx: int) -> int:
    """C: FlipX(val) -- ((maxx - val) + minx)."""
    return (maxx - x) + minx


def _flipy(y: int, miny: int, maxy: int) -> int:
    """C: FlipY(val) -- ((maxy - val) + miny)."""
    return (maxy - y) + miny


def _in_flip_area(x: int, y: int, minx: int, miny: int, maxx: int, maxy: int) -> bool:
    """C: inFlipArea(x, y)."""
    return minx <= x <= maxx and miny <= y <= maxy


def _flip_coord(pos: Pos, flp: int, minx: int, miny: int, maxx: int, maxy: int) -> Pos:
    """C: Flip_coord(cc) -- a coordinate inside the flip area flips."""
    x, y = pos
    if not x:
        # C: Flip_coord refuses the (0, 0) sentinel -- an unset record
        return pos
    if not _in_flip_area(x, y, minx, miny, maxx, maxy):
        return pos
    if flp & 1:
        y = _flipy(y, miny, maxy)
    if flp & 2:
        x = _flipx(x, minx, maxx)
    return (x, y)


def flip_encoded_dir_bits(flp: int, val: int) -> int:
    """C: flip_encoded_dir_bits (sp_lev.c 498-514) -- transpose an
    encoded direction (the conjoined-pit arm of the trap walk)."""
    if flp & 1:
        val = swapbits(val, 1, 7)
        val = swapbits(val, 2, 6)
        val = swapbits(val, 3, 5)
    if flp & 2:
        val = swapbits(val, 1, 3)
        val = swapbits(val, 0, 4)
        val = swapbits(val, 7, 5)
    return val


def get_level_extends(
    map_: Map,
) -> Tuple[int, int, int, int]:
    """C: get_level_extends (mkmaze.c 1353-1427) -- the bounding box of
    the level's non-stone terrain, widened by 2 (C's ``nonwall ||
    !is_maze_lev`` arm is TRUE for every ordinary level, so the +2 is
    unconditional here).

    C walks four edges of the whole 80x21 map and answers -1,-1 ..
    COLNO,ROWNO when nothing is found; the port walks the whole map and
    answers an EMPTY box (min > max) when it is all stone -- `flip_level`
    clamps, so the empty box flips nothing."""
    widen = 2  # C: (nonwall || !svl.level.flags.is_maze_lev) ? 2 : 1

    def _first_nonstone_vertical(x: int, step: int, limit: int) -> Tuple[bool, bool]:
        """(found, nonwall) scanning one column / row for non-stone."""
        found = False
        nonwall = False
        for i in range(limit):
            pos = (x, i) if step == 1 else (i, x)
            if not _in_bounds(map_, pos[0], pos[1]):
                continue
            typ = map_.tile_at(pos).typ
            if typ != TerrainType.STONE:
                found = True
                if not is_wall(typ):
                    nonwall = True
        return found, nonwall

    found = False
    minx = 0
    while not found and minx < map_.width:
        found, nonwall = _first_nonstone_vertical(minx, 1, map_.height)
        minx += 1
    minx = max(minx - widen, 0)

    found = False
    maxx = map_.width - 1
    while not found and maxx >= 0:
        found, nonwall = _first_nonstone_vertical(maxx, 1, map_.height)
        maxx -= 1
    maxx = min(maxx + widen, map_.width - 1)

    found = False
    miny = 0
    while not found and miny < map_.height:
        found, nonwall = _first_nonstone_vertical(miny, 2, map_.width)
        miny += 1
    miny = max(miny - widen, 0)

    found = False
    maxy = map_.height - 1
    while not found and maxy >= 0:
        found, nonwall = _first_nonstone_vertical(maxy, 2, map_.width)
        maxy -= 1
    maxy = min(maxy + widen, map_.height - 1)

    return (minx, miny, maxx, maxy)


def flip_level(world: World, map_: Map, flp: int, extras: bool = False) -> None:
    """C: flip_level (sp_lev.c 532-922) -- transpose the level top with
    bottom (flp & 1) or left with right (flp & 2) or both.

    `extras` is C's ``#wizfliplevel`` half (the ball and chain, the
    migrating monsters, the hero's own position, ``flip_visuals``,
    ``vision_reset``); the port's only caller is level creation, so it
    is False and the ``extras``-only arms are named skips below.  C's
    per-square ``svl.level.objects[x][y]`` / ``monsters[x][y]`` chain
    swaps have no port equivalent -- the World's dicts ARE the chains, so
    the item and monster records keep their identity and only their
    positions move.
    """
    if not (flp & 3):
        return

    minx, miny, maxx, maxy = get_level_extends(map_)
    # C 557-564: the bounds are clamped (an empty box stays empty)
    minx = max(minx, 1)
    miny = max(miny, 0)
    maxx = min(maxx, map_.width - 1)
    maxy = min(maxy, map_.height - 1)
    lev = world.lev

    # C: 586-592 -- stairs and ladders (no inFlipArea test in C: the
    # level's stairways are always inside the area).  The port's
    # Stairway is a FROZEN dataclass (C's stairway is a mutable list
    # node), so the flip rebuilds the list with replaced rows -- the
    # world-level state is the same either way.
    if world.stairs:
        flipped: List[Stairway] = []
        for stway in world.stairs:
            x, y = stway.pos
            if flp & 1:
                y = _flipy(y, miny, maxy)
            if flp & 2:
                x = _flipx(x, minx, maxx)
            flipped.append(dataclasses.replace(stway, pos=(x, y)))
        world.stairs = flipped

    # C: 594-616 -- traps (the rolling-boulder launch / conjoined-pit
    # arms are named skips: the port's Trap carries no launch record)
    for trap in world.traps.values():
        if trap.lev != lev:
            continue
        if not _in_flip_area(trap.pos[0], trap.pos[1], minx, miny, maxx, maxy):
            continue
        if flp & 1:
            trap.pos = (trap.pos[0], _flipy(trap.pos[1], miny, maxy))
        if flp & 2:
            trap.pos = (_flipx(trap.pos[0], minx, maxx), trap.pos[1])

    # C: 618-626 -- objects
    for item in world.items.values():
        if item.lev != lev or item.pos is None:
            continue
        if not _in_flip_area(item.pos[0], item.pos[1], minx, miny, maxx, maxy):
            continue
        if flp & 1:
            item.pos = (item.pos[0], _flipy(item.pos[1], miny, maxy))
        if flp & 2:
            item.pos = (_flipx(item.pos[0], minx, maxx), item.pos[1])

    # C: 638-673 -- monsters (the isgd / ispriest / isshk / wormno arms
    # are named skips: no vault guards, no migrating monsters, no worms)
    for mon in world.actors.values():
        if mon.lev != lev or mon.is_hero:
            continue
        if not _in_flip_area(mon.pos[0], mon.pos[1], minx, miny, maxx, maxy):
            continue
        if flp & 1:
            mon.pos = (mon.pos[0], _flipy(mon.pos[1], miny, maxy))
        if flp & 2:
            mon.pos = (_flipx(mon.pos[0], minx, maxx), mon.pos[1])

    # C: 689-695 -- engravings.  C flips the engraving's own (x, y) key
    # because its engr list is keyed by coordinates; the port's
    # engraving IS the Tile's field, and the tile walk below moves it
    # with its square, so there is nothing to do here.

    # C: 697-733 -- level (teleport) regions
    for lreg in map_.lregions:
        ix1, iy1, ix2, iy2 = lreg.inarea
        dx1, dy1, dx2, dy2 = lreg.delarea
        if flp & 1:
            ny1, ny2 = _flipy(iy1, miny, maxy), _flipy(iy2, miny, maxy)
            dny1, dny2 = _flipy(dy1, miny, maxy), _flipy(dy2, miny, maxy)
            lreg.inarea = (ix1, min(ny1, ny2), ix2, max(ny1, ny2))
            lreg.delarea = (dx1, min(dny1, dny2), dx2, max(dny1, dny2))
        if flp & 2:
            nx1, nx2 = _flipx(ix1, minx, maxx), _flipx(ix2, minx, maxx)
            dnx1, dnx2 = _flipx(dx1, minx, maxx), _flipx(dx2, minx, maxx)
            lreg.inarea = (
                min(nx1, nx2),
                lreg.inarea[1],
                max(nx1, nx2),
                lreg.inarea[3],
            )
            lreg.delarea = (
                min(dnx1, dnx2),
                lreg.delarea[1],
                max(dnx1, dnx2),
                lreg.delarea[3],
            )

    # C: 735-762 -- regions (the gas clouds): C flips a bounding box and
    # rebuilds the rect list; the port's Region IS its square set, so
    # the squares move instead
    for reg in world.regions:
        moved = set()
        for pos in reg.squares:
            x, y = pos
            if flp & 1:
                y = _flipy(y, miny, maxy)
            if flp & 2:
                x = _flipx(x, minx, maxx)
            moved.add((x, y))
        reg.squares = frozenset(moved)

    # C: 764-811 -- rooms (and their subrooms)
    for room in list(map_.rooms) + list(map_.subrooms):
        lx, ly, hx, hy = room.lx, room.ly, room.hx, room.hy
        if flp & 1:
            ly, hy = _flipy(ly, miny, maxy), _flipy(hy, miny, maxy)
        if flp & 2:
            lx, hx = _flipx(lx, minx, maxx), _flipx(hx, minx, maxx)
        room.lx, room.hx = min(lx, hx), max(lx, hx)
        room.ly, room.hy = min(ly, hy), max(ly, hy)

    # C: 813-816 -- doors
    for i, pos in enumerate(map_.doors):
        map_.doors[i] = _flip_coord(pos, flp, minx, miny, maxx, maxy)

    # C: 818-860 -- the map (the tiles swap; the drawbridge arms are
    # named skips -- the port's Tile carries no drawbridgemask)
    if flp & 1:
        for x in range(minx, maxx + 1):
            for y in range(miny, miny + ((maxy - miny + 1) // 2)):
                ny = _flipy(y, miny, maxy)
                map_.tiles[y][x], map_.tiles[ny][x] = (
                    map_.tiles[ny][x],
                    map_.tiles[y][x],
                )
    if flp & 2:
        for x in range(minx, minx + ((maxx - minx + 1) // 2)):
            nx = _flipx(x, minx, maxx)
            for y in range(miny, maxy + 1):
                map_.tiles[y][x], map_.tiles[y][nx] = (
                    map_.tiles[y][nx],
                    map_.tiles[y][x],
                )

    # C: 862-874 -- the timed effects (the MELT_ICE_AWAY timer): no ice
    # in the port, so the walk has nothing to find
    # C: 876-896 -- exclusion zones
    for ez in map_.exclusions:
        ly, hy = ez.ly, ez.hy
        lx, hx = ez.lx, ez.hx
        if flp & 1:
            ly, hy = _flipy(ly, miny, maxy), _flipy(hy, miny, maxy)
        if flp & 2:
            lx, hx = _flipx(lx, minx, maxx), _flipx(hx, minx, maxx)
        ez.ly, ez.hy = min(ly, hy), max(ly, hy)
        ez.lx, ez.hx = min(lx, hx), max(lx, hx)

    # C: 915 -- fix_wall_spines over the whole map
    fix_wall_spines(map_, 1, 0, map_.width - 1, map_.height - 1)
    # C: 916-921 -- the extras half (set_wall_state + flip_visuals +
    # vision_reset) is a named skip (the port renders straight from the
    # terrain; there is no remembered wall state to re-glyph)
    # SKIP: sp_lev.c 916-921 -- needs display -- the extras half of flip_level (set_wall_state + flip_visuals + vision_reset) is not ported: the port renders straight from the terrain, so a flipped level's remembered walls are never re-glyphed (#wizfliplevel only; level creation passes extras=False)


def flip_level_rnd(world: World, map_: Map, flp: int, rng: Any) -> None:
    """C: flip_level_rnd (sp_lev.c 966-982) -- randomly transpose top
    with bottom or left with right or both, `flp` saying which are
    allowed (C's two ``rn2(2)`` rolls, in C's order)."""
    c = 0
    if (flp & 1) and rng.rn2(2):
        c |= 1
    if (flp & 2) and rng.rn2(2):
        c |= 2
    if c:
        flip_level(world, map_, c)


# ------------------------------------------------------------
# ensure_way_out (5155-5265)
# ------------------------------------------------------------


def generate_way_out_method(
    world: World,
    map_: Map,
    rng: Any,
    nx: int,
    ny: int,
    ov: Selection,
) -> bool:
    """C: generate_way_out_method (sp_lev.c 5155-5224) -- open a way out
    of the sealed region containing (nx, ny): a secret door through the
    wall, else a hole / trapdoor, else an escape item on the floor.

    C's four neighbour arms are C's four literal blocks; the port folds
    them into one loop over the same four offsets IN THE SAME ORDER.
    C's ``Can_fall_thru`` gate is TRUE for the port (the hero can always
    fall through) and its ROLL_FROM(escapeitems) list is reduced to the
    port's random object; the escape-item arm's fidelity is a named
    divergence (the module docstring).
    """
    from .mkobj import mksobj_at  # local import: mkobj reads no cycle

    ov2 = Selection(map_.width, map_.height).floodfill(
        map_, nx, ny, True, floodfillchk_match_accessible(map_)
    )
    ov3 = ov2.clone()

    # C: 5171-5201 -- try to make a secret door
    while True:
        pick = ov3.rndcoord(rng, True)
        if pick is None:
            break
        x, y = pick
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            wx, wy = x + dx, y + dy
            ox, oy = x + 2 * dx, y + 2 * dy
            if not _in_bounds(map_, wx, wy) or not _in_bounds(map_, ox, oy):
                continue
            if ov.getpoint(wx, wy):
                continue
            if not is_wall(_typ(map_, wx, wy)):
                continue
            if not ov.getpoint(ox, oy):
                continue
            if not accessible(_typ(map_, ox, oy)):
                continue
            map_.tile_at((wx, wy)).typ = TerrainType.SDOOR
            return True

    # C: 5203-5211 -- try to make a hole or a trapdoor
    ov3 = ov2.clone()
    while True:
        pick = ov3.rndcoord(rng, True)
        if pick is None:
            break
        x, y = pick
        kind = TrapType.HOLE if rng.rn2(2) else TrapType.TRAPDOOR
        if _maketrap(world, rng, map_, x, y, kind):
            return True

    # C: 5213-5217 -- generate one of the escape items
    pick = ov2.rndcoord(rng, False)
    if pick is not None:
        mksobj_at(world, rng, 0, pick, world.lev, True, False)
        return True
    return False


def _maketrap(
    world: World, rng: Any, map_: Map, x: int, y: int, kind: TrapType
) -> bool:
    """The port's ``maketrap`` (mklev.c) -- C's ``maketrap(x, y, typ)``
    of generate_way_out_method.  C refuses a trap on a stair or a door;
    the port's trap maker does not gate, so the gate is here."""
    typ = map_.tile_at((x, y)).typ
    if typ in (
        TerrainType.STAIRS,
        TerrainType.LADDER,
        TerrainType.DOOR,
        TerrainType.SDOOR,
    ):
        return False
    mktrap(world, rng, world.lev, 0, (x, y), kind)
    return True


def ensure_way_out(world: World, map_: Map, rng: Any) -> None:
    """C: ensure_way_out (sp_lev.c 5226-5265) -- every accessible square
    the level's stairs and undestroyable / hole traps do NOT reach gets a
    way out (PLAN-SPLEV.md §8 divergence 6: the simpler search is
    allowed, the invariant is what is pinned).

    C's flood predicate is ``floodfillchk_match_accessible``; C seeds the
    region from the level's stairs (the ones on THIS dungeon level) and
    from its undestroyable / hole traps, then walks the map looking for
    an accessible square outside the region and calls
    ``generate_way_out_method`` on it until nothing is left.  C's
    ``do { } while (!ret)`` restarts the WHOLE scan after every fix; the
    port's loop is the same restart.

    C's ``selection_floodfill(ov, ...)`` ADDS to the caller's selection;
    the port's ``Selection.floodfill`` returns a NEW one, so every seed
    and every fix is merged back into ``ov`` through ``_merge_region``
    (dropping the result would leave the region empty and the scan would
    never terminate -- the port's own first run hung on exactly that).
    The merge is the explicit point copy, NOT ``Selection.__or__``:
    C's operator reads the CACHED ``bounds`` (selvar.c's stale-box
    contract) and an empty ``ov`` carries the whole-map box, so the OR
    would scan 96 squares and still work, but the copy is what C's
    ``sel_flood_havepoint`` walk actually is.
    """
    ov = Selection(map_.width, map_.height)
    check = floodfillchk_match_accessible(map_)
    for stway in world.stairs:
        _merge_region(ov, ov.floodfill(map_, stway.pos[0], stway.pos[1], True, check))
    for trap in world.traps.values():
        if trap.lev != world.lev:
            continue
        if not (_is_undestroyable_trap(trap) or trap.trap_type == TrapType.HOLE):
            continue
        if ov.getpoint(trap.pos[0], trap.pos[1]):
            continue
        _merge_region(ov, ov.floodfill(map_, trap.pos[0], trap.pos[1], True, check))

    while True:
        ret = True
        found = False
        for x in range(1, map_.width):
            for y in range(map_.height):
                if found:
                    break
                if not accessible(_typ(map_, x, y)):
                    continue
                if ov.getpoint(x, y):
                    continue
                if generate_way_out_method(world, map_, rng, x, y, ov):
                    _merge_region(ov, ov.floodfill(map_, x, y, True, check))
                ret = False
                found = True
        if ret:
            return


def _merge_region(dst: Selection, src: Selection) -> None:
    """C: what ``selection_floodfill`` does to the caller's selection --
    the flooded square set joins the region.  The port's floodfill
    returns a new selection, so the caller merges it explicitly (see
    ``ensure_way_out``'s note on why this is not ``dst | src``)."""
    for pos in src.iterate():
        dst.setpoint(pos[0], pos[1], 1)


# ------------------------------------------------------------
# fixup_special (mkmaze.c 569-704)
# ------------------------------------------------------------


def fixup_special(world: World, map_: Map, rng: Any) -> None:
    """C: fixup_special (mkmaze.c 569-704) -- the post-pass fixups the
    level compiler cannot do: the levregion walk, then the level-identity
    arms (which read the level's place in the dungeon topology).

    PORTED (Wave 196): the levregion walk (585-641: the teleport
    destinations, the port's ``Map.updest`` / ``Map.dndest``); the
    ``Is_stronghold`` graveyard flag (689-690); the Baalzebub arm
    (691-693 -> core.mkmaze.baalz_fixup); the Mine Town ``has_town``
    flag (698-699).  PORTED (Wave 197): the medusa level's scoreboard
    statues (649-685 -> ``_medusa_statues``, through
    ``mkobj.mk_tt_object`` and ``core.topten.tt_oname``).

    The identity is C's ``u.uz``: ``world.uz`` (the topology's
    (dnum, dlevel) pair), read through core.dungeon's predicates --
    ``Is_medusa_level`` / ``Is_stronghold`` / ``Is_baal_level`` are
    Lcheck on the level_map proto (core.dungeon.on_special_proto), and
    ``Is_special`` is the placed sp_levchn record.

    STILL NAMED SKIPS (each carries its ledger row below): the water /
    air level's ``setup_waterlevel`` (the Elemental Planes are out of
    scope); the quest cleric's graveyard flag (no role selection); the
    ransacked Mines' ``stolen_booty`` (the orc gang + migration); the
    ``place_lregion`` / ``place_branch`` machinery the LR_BRANCH /
    LR_PORTAL / LR_UPSTAIR / LR_DOWNSTAIR arms call is phase 8 (the
    branch stairs).

    ``rng`` is C's ``rnd()`` source for the arms that draw (the medusa
    statues; the baalz arm's ``rloc``).
    """
    from . import dungeon
    from .mkmaze import baalz_fixup  # local: mkmaze imports this module

    # C 579-584: the water / air level -- hero_memory = 0 plus
    # setup_waterlevel() before place_lregions.
    # SKIP: mkmaze.c 579-584 — needs sanctum-endgame — the water / air level arm (hero_memory = 0 + setup_waterlevel before place_lregions; the Elemental Planes are PLAN-SPLEV §6 row 13)
    # C 585-641: the levregion walk.  LR_BRANCH / LR_PORTAL /
    # LR_UPSTAIR / LR_DOWNSTAIR call place_lregion (phase 8, the branch
    # stairs); LR_TELE / LR_UPTELE / LR_DOWNTELE record svu.updest /
    # svd.dndest for goto_level -- the port keeps the pair on the level
    # itself (Map.updest / Map.dndest).
    for lreg in map_.lregions:
        if lreg.rtype in (4, 5):  # LR_TELE / LR_UPTELE
            map_.updest = lreg.inarea
            map_.updest_nogo = lreg.delarea  # C's svu.updest nl* box
        elif lreg.rtype in (4, 6):  # LR_TELE / LR_DOWNTELE
            map_.dndest = lreg.inarea
            map_.dndest_nogo = lreg.delarea  # C's svd.dndest nl* box (Wave 204)
    # C 643-646: place a dungeon branch if not placed above (phase 8)
    # C 648-696: the level-identity chain -- C's if / else if order.
    if dungeon.is_medusa_level(world):
        # C 649-685: the leaderboard statues in the first room defined
        # on the medusa level (the dat files' own "fixup_special hack")
        _medusa_statues(world, map_, rng)
    elif _role_is_cleric(world) and dungeon.in_quest(world):
        # C 686-688: less chance for undead corpses (lured from lower
        # morgues) -- Role_if(PM_CLERIC) && In_quest.
        # SKIP: mkmaze.c 686-688 — needs roles — the quest cleric's graveyard flag (Role_if(PM_CLERIC) && In_quest; no role selection)
        pass
    elif dungeon.is_stronghold(world):
        # C 689-690: the castle's graveyard flag
        map_.flags.graveyard = True
    elif dungeon.is_baal_level(world):
        # C 691-693: custom wallify the "beetle" portion of the level
        baalz_fixup(world, map_, rng)
    elif world.uz.dnum == world.mines_dnum and world.ransacked:
        # C 694-696: the Orc town's stolen booty (gr.ransacked is
        # check_ransacked's "this level is minetn-1")
        # SKIP: mkmaze.c 694-696 — needs towns — the ransacked Mines' stolen_booty (the orc gang names, migr_booty_item's migration, the orc captain + shiny_orc_stuff)
        pass
    # C 698-699: the Mine Town flag
    sp = dungeon.is_special(world, world.uz)
    if sp is not None and sp.town:
        map_.flags.has_town = True
    map_.lregions = []


def _medusa_statues(world: World, map_: Map, rng: Any) -> None:
    """C: mkmaze.c 649-685 -- the medusa level's scoreboard statues.

    ``croom`` is C's ``svr.rooms[0]``: the FIRST room defined on the
    medusa level (the dat files' own comment: the arrival-room / the
    ``irregular = 1`` region row is there to force one).  The count is
    ``rnd(4)`` statues -- each placed at somex / somey, skipped by
    goodpos, and then REROLLED while its subject could not be a statue
    (C's ``poly_when_stoned`` / ``MR_STONE`` pair, at most 99 tries:
    ``while (++tryct2 < 100 && ...)``) -- and then ONE more, which is a
    scoreboard statue when ``rn2(2)`` says so and C's plain
    ``mkcorpstat`` otherwise (its comment: "Medusa statues don't
    contain books"), rerolled by the same 99-try loop (C's
    ``while (++tryct < 100 && ...)``).

    The subject is ``mkobj.mk_tt_object`` -> ``core.topten.tt_oname``;
    a fresh game's scoreboard (``World.toptens``) is empty, so C's own
    fallback applies: a random player-type subject.

    ``goodpos(x, y, (struct monst *) 0, 0)`` is the port's goodpos with
    no mdat (C's "for an object" shape) and no flags.
    """
    from .mkobj import mk_tt_object, mkcorpstat, rndmonnum, set_corpsenm
    from .mkroom import somex, somey
    from .mondata import pm_resistance, poly_when_stoned
    from .monst import MONS
    from .monst_defs import MR_STONE
    from .objects import ObjType
    from .place import goodpos

    croom = map_.rooms[0]
    lev = world.lev
    statute = int(ObjType.STATUE)

    def _unfit(item: Any) -> bool:
        """C's subject test: a golem that would turn to stone, or a
        species that resists stoning, cannot be a statue.  (C writes
        the two disjuncts in opposite orders in the two loops; both are
        pure, so the order is not observable.)"""
        ptr = MONS[item.corpsenm]
        return poly_when_stoned(ptr, world.mon_state) or pm_resistance(ptr, MR_STONE)

    for _ in range(rng.rnd(4)):
        x = somex(croom, rng)
        y = somey(croom, rng)
        if not goodpos(world, rng, map_, lev, (x, y)):
            continue
        tryct2 = 0
        otmp = mk_tt_object(world, rng, statute, (x, y), lev)
        while True:
            tryct2 += 1  # C: ++tryct2 in the condition
            if tryct2 >= 100 or not _unfit(otmp):
                break
            set_corpsenm(world, otmp, rndmonnum(world, rng))

    if rng.rn2(2):
        otmp = mk_tt_object(
            world,
            rng,
            statute,
            (somex(croom, rng), somey(croom, rng)),
            lev,
        )
    else:
        # C: mkcorpstat(STATUE, 0, 0, somex(croom), somey(croom),
        # CORPSTAT_NONE) -- no mtmp / ptr, and CORPSTAT_NONE means
        # init FALSE (no contents) and spe 0
        otmp = mkcorpstat(
            world,
            rng,
            statute,
            None,
            None,
            (somex(croom, rng), somey(croom, rng)),
            lev,
            init=False,
        )
    tryct = 0
    while True:
        tryct += 1  # C: ++tryct in the condition
        if tryct >= 100 or not _unfit(otmp):
            break
        set_corpsenm(world, otmp, rndmonnum(world, rng))


def _role_is_cleric(world: World) -> bool:
    """C: Role_if(PM_CLERIC) -- the hero's role is the Cleric.

    The port has no role selection yet (the demo hero is a Wizard-
    flavoured human), so the answer is False -- the named skip at
    fixup_special's quest-cleric row (mkmaze.c 686-688).  The helper
    exists so the arm's shape is the C one once the role lands."""
    del world
    return False


# ------------------------------------------------------------
# premap_detect (detect.c 2133-2159)
# ------------------------------------------------------------


def premap_detect(world: World, map_: Map) -> None:
    """C: premap_detect (detect.c 2133-2159) -- the `premapped` level
    flag's pass (Sokoban and the wizard's tower): the hero starts with
    the whole level mapped.

    C's ``skip_premap_detect`` head (the level's own "do not premap this
    square" test) has no port equivalent, so every square is mapped.
    """
    from .display import SVALL, map_background, map_trap

    for x in range(1, map_.width):
        for y in range(map_.height):
            pos: Pos = (x, y)
            tile = map_.tile_at(pos)
            # C 2145-2146: the square becomes fully seen
            tile.seenv = SVALL
            tile.waslit = True
            if tile.typ == TerrainType.SDOOR:
                # C 2148: rm.h -- a secret door's wall_info is the
                # doormask overload, so a premapped secret door loses it
                tile.wall_info = 0
            # C 2149: map_background -- the real background becomes the
            # memory
            map_background(world, pos)
            # C 2150-2151: the boulder on the square (map_object; the
            # port generates no boulders, so the arm is table-dead)
    for trap in world.traps.values():
        if trap.lev != world.lev:
            continue
        # C 2155-2157: tseen = 1, then map_trap draws it over the
        # background (the port's memory holds seen traps only)
        trap.seen = True
        map_trap(world, trap.pos, trap)


# ------------------------------------------------------------
# load_special (6463-6512)
# ------------------------------------------------------------


def load_special(world: World, map_: Map, rng: Any, des: Any) -> None:
    """C: load_special (sp_lev.c 6463-6512) -- the post passes, in C's
    order, over the ``Des`` the caller built.

    C's ``create_des_coder`` is the caller's job here: the port's coder
    is an explicit value (PLAN-SPLEV.md §9), so ``des`` arrives ready to
    run the level program against.  C's ``load_lua(name)`` is the "run
    the program" half, which phase 7's level programs replace with
    direct ``core.des`` calls -- so this module owns the passes AROUND
    it, and ``des`` is the coder they read.

    The order is C's exactly: link_doors_rooms, remove_boundary_syms,
    ensure_way_out (if check_inaccessibles), map_cleanup, wallification
    (unless corrmaze), flip_level_rnd (allow_flips), count_level_features,
    solidify_map (if solidify), fixup_special, premap_detect (if
    premapped).
    """
    from .des import finalize_level  # local import: des reads no cycle

    link_doors_rooms(map_)
    remove_boundary_syms(map_, des.splev_map)
    if des.check_inaccessibles:
        ensure_way_out(world, map_, rng)
    map_cleanup(world, map_)
    if not map_.flags.corrmaze:
        wallification(map_, 1, 0, map_.width - 1, map_.height - 1)
    flip_level_rnd(world, map_, des.allow_flips, rng)
    count_level_features(map_)
    if des.solidify:
        solidify_map(map_, des.splev_map)
    fixup_special(world, map_, rng)
    if des.premapped:
        premap_detect(world, map_)
    # C: lspo_finalize_level's own tail (the level_finalize_topology
    # call, mklev.c 1554) -- the passes above are the ones C's
    # load_special owns; the topology is the des layer's
    finalize_level(des)
