"""The special-level coder: the `des` API (PLAN-SPLEV phases 3 + 4).

Port of ``src/sp_lev.c``'s ``lspo_*`` table: the phase-3 "no rooms"
half and the phase-4 room / corridor / region / stairway half.  C's
``gc.coder`` (struct sp_coder, sp_lev.h 87-98) and the ``lev_init``
parameter set (sp_lev.h 112-123) become the ``Des`` dataclass; the Lua
stack argument shapes (``des.trap("hole", 3, 4)`` /
``des.trap({type=..., x=..., y=...})``) collapse into Python keyword
arguments -- the documented port convention (PLAN-SPLEV.md §3.1:
"every des method takes plain Python values", never a Lua table).

C provenance (spans verified against nethack_index/symbols/sp_lev.json):

  src/sp_lev.c   lspo_message           3076-3110
                 lspo_level_flags       3768-3841
                 lspo_level_init        3846-3885
                 splev_initlev          2982-3019
                 lspo_engraving         3890-3946
                 lspo_grave             4252-4288
                 lspo_altar             4292-4328
                 create_altar           2447-2487
                 get_table_align        3114-3129
                 sp_amask_to_amask      1907-1922
                 noncoalignment         1852-1860
                 lspo_trap              4406-4480
                 get_table_traptype_opt 4359-4374
                 rndtrap                1159-1188
                 rnddoor                1148-1153
                 lspo_gold              4489-4532
                 lspo_door              4680-4744
                 sel_set_door           4657-4672
                 set_door_orientation   ~1040 (the door orientation walk)
                 lspo_feature           4853-4933
                 sel_set_feature        4643-4654
                 lspo_terrain           4987-5048
                 sel_set_ter            4619-4640
                 lspo_replace_terrain   5060-5153
                 lspo_wallify           5974-5999
                 lspo_wall_property     5885-5918
                 set_wallprop_in_selection 5920-5942
                 lspo_non_diggable      5946-5951
                 lspo_non_passwall      5955-5960
                 lspo_levregion         5481-5504
                 lspo_teleport_region   5452-5470
                 levregion_add          5380-5412
                 l_get_lregion          5419-5446
                 lspo_exclusion         5507-5542
                 lspo_map               6084-6329
                 reset_xystart_size     205-212 (via core.mapfrag)

  phase 4 (rooms / corridors / regions / stairways):

  src/sp_lev.c   lspo_room              4037-4126
                 spo_endroom            4128-4144
                 update_croom           6333-6343
                 build_room             2807-2834
                 maybe_add_door         1110-1118
                 shared_with_room       1089-1105
                 add_doors_to_room      5553-5565
                 lspo_region            5593-5725
                 light_region           2840-2863
                 lspo_corridor          4538-4564
                 lspo_random_corridors  4567-4584
                 create_corridor        2671-2726
                 search_door            2492-2541
                 create_door            1713-1806
                 l_create_stairway      4156-4223
                 good_stair_loc         4148-4154

  src/engrave.c  make_grave (the grave's headstone half; the port's
                 core.mklev.make_grave carries the terrain write)

The level programs' parameter sets are sp_lev.h's structs (monster
138-152, object 154-167, altar 169-174, region 176-179, terrain
181-183, spltrap 129-136).

The frame: C's gx.xstart / ystart / xsize / ysize live in globals the
loader mutates (lspo_map 6153-6235 writes them directly); the port
keeps them as the ``Des.frame`` value (core.mapfrag.Frame) and every
method threads it -- PLAN-SPLEV.md §9: "the coder must be a value ...
or passed through, or two levels in a row will mix coders".

Documented divergences (planned, not accidental):

  - the Lua stack's overloads collapse to one keyword-argument shape
    per method; the get_table_xy_or_coord x=/y=/coord= trio becomes
    the ``_xy_or_coord`` helper (x / y keywords, or a coord pair;
    (-1, -1) when neither is given -- C's random arm);
  - lspo_message appends to C's gl.lev_message string; the port
    appends to ``Des.messages`` (the level log PLAN-SPLEV.md §3.1
    wants);
  - lspo_map's themed-room arms (gi.in_mk_themerooms / the
    themeroom_failed retry loop, 6117 / 6156-6177 / 6237-6285) are not
    ported (no themerms.lua); the contents callback is a plain Python
    callable taking (width, height) -- C's l_push_wid_hei_table;
  - lspo_map's in-room placement arm (6181-6188: gx.xstart = x +
    croom->lx ...) needs an open room -- phase 4 (named at the site);
  - lspo_door's no-coord arm is C's create_door (1713-1806) over the
    open room (frame.room); C's wall="random" is W_ANY there (lspo_door
    4718-4722) while the corridor's is W_RANDOM (4555);
  - l_create_stairway's SpLev_Map write is ``Des.splev_map`` (a set of
    squares; C's char array) -- the maze walkers read it;
  - des.room / des.region's ``contents`` is a plain Python callable
    taking the Room (C's l_push_mkroom_table + a Lua function);
  - build_room skips C's topologize call for a SUBROOM (C's roomno
    arithmetic on a gs.subrooms pointer is a C wart; the port's
    core.mklev.topologize numbers Map.rooms only);
  - lspo_region sets needfill / needjoining AFTER add_room (C writes
    them before, but the port's do_room_or_subroom resets needfill to
    FILL_NONE -- the C struct is not reset there);
  - lspo_trap's spider_on_web / seen / victim / launchfrom / teledest
    fields are C's create_trap (1812-1846) parameter set (phase 4);
    the port's trap record carries what core.traps reads today and
    the spltrap's rest goes to ``Des.last_trap`` for the phase-4
    consumer;
  - lspo_reset_level's iflags.lua_testing / makemap_prepost halves and
    lspo_finalize_level's oinit / makemap_prepost halves are named
    skips (the port has no lua_testing flag; the prepost is a
    save/restore the test harness owns);
  - lspo_feature's per-furniture flag table (4911-4930: looted /
    warned / pudding / dishwasher / ring / swarm) has no Tile field
    yet in the port -- the flags are stored-and-ignored (a named
    divergence at the site);
  - find_montype / find_objtype (the name_to_monplus / objtype-name
    resolution, mondata.c 893+ / nhlobj.c) are phase 5 (des.monster /
    des.object) and are NOT in this module;
  - C's panics (nhl_error) raise ValueError with C's message text.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from . import mkmap
from .engrave import (
    E_BURN,
    E_DUST,
    E_ENGRAVE,
    E_HEADSTONE,
    E_MARK,
    E_ENGR_BLOOD,
    make_engr_at,
)
from .mapfrag import (
    ANY_LOC,
    DRY,
    NO_LOC_WARN,
    Frame,
    MapFragment,
    cvt_to_abscoord,
    get_location,
    get_location_coord,
    level_frame,
    mapfrag_error,
    mapfrag_fromstr,
    mapfrag_get,
    mapfrag_match,
    sp_coord_pack,
    sp_coord_pack_random,
)
from .mklev import (
    RectManager,
    add_door,
    add_room,
    count_level_features,
    create_room,
    create_subroom,
    dig_corridor,
    makecorridors,
    mkstairs,
    okdoor,
    set_levltyp,
    set_levltyp_lit,
    topologize,
    wallify_map,
)
from .mkmap import flood_fill_rm, litstate_rnd
from .mkobj import mkgold
from .monst_defs import (
    AM_CHAOTIC,
    AM_LAWFUL,
    AM_MASK,
    AM_NEUTRAL,
    AM_NONE,
    align2amask,
)
from .priest import induced_align
from .selection import Selection
from .types import (
    MAXNROFROOMS,
    ROOMOFFSET,
    STAIR_DOWN,
    STAIR_UP,
    DoorMask,
    ExclusionZone,
    LevRegion,
    Map,
    NO_ROOM,
    Room,
    RoomType,
    Stairway,
    TerrainType,
    Trap,
    TrapType,
    World,
    is_door,
    is_lava,
    is_obstructed,
    is_stwall,
)

# C: rm.h 317-318 -- the set_levltyp_lit light tri-state.  mklev keeps
# its own private copies (_SET_LIT_RANDOM / _SET_LIT_NOCHANGE); the des
# layer re-spells them here so a level program's ``lit=`` argument has
# a public home (the values are C's).
SET_LIT_RANDOM = -1
SET_LIT_NOCHANGE = -2

# C: align.h 42-44 -- the sp_lev-only alignment flags (the splev amask
# extras; sp_amask_to_amask reads them).  monst_defs carries the rm.h
# AM_* mask bits; these three live in the align.h block above AM_MASK.
AM_SPLEV_CO = 0x20
AM_SPLEV_NONCO = 0x40
AM_SPLEV_RANDOM = 0x80

# C: sp_lev.c 3849-3855 -- the level-init styles (LVLINIT_*).
LVLINIT_NONE = 0
LVLINIT_SOLIDFILL = 1
LVLINIT_MAZEGRID = 2
LVLINIT_MAZE = 3
LVLINIT_ROGUE = 4
LVLINIT_MINES = 5
LVLINIT_SWAMP = 6

_INIT_STYLES: Dict[str, int] = {
    "solidfill": LVLINIT_SOLIDFILL,
    "mazegrid": LVLINIT_MAZEGRID,
    "maze": LVLINIT_MAZE,
    "rogue": LVLINIT_ROGUE,
    "mines": LVLINIT_MINES,
    "swamp": LVLINIT_SWAMP,
}

# C: sp_lev.c 3893-3897 -- the engraving types (engrave.h's DUST ..
# ENGR_BLOOD; core.engrave's E_* constants).
_ENG_TYPES: Dict[str, int] = {
    "dust": E_DUST,
    "engrave": E_ENGRAVE,
    "burn": E_BURN,
    "mark": E_MARK,
    "blood": E_ENGR_BLOOD,
}

# C: sp_lev.c 4295-4298 -- the altar types (altar / shrine / sanctum).
_SHRINES: Dict[str, int] = {"altar": 0, "shrine": 1, "sanctum": 2}

# C: sp_lev.c 4683-4689 -- the door states (the D_* masks; "random" is
# C's -1 sentinel that draws rnddoor()).
_DOOR_STATES: Dict[str, int] = {
    "random": -1,
    "open": int(DoorMask.ISOPEN),
    "closed": int(DoorMask.CLOSED),
    "locked": int(DoorMask.LOCKED),
    "nodoor": 0,
    "broken": int(DoorMask.BROKEN),
    "secret": int(DoorMask.SECRET),
}

# C: sp_lev.c 4333-4357 -- the Lua-facing trap names.  The port's
# TRAP_NAMES (core.traps) carries the game's longer names for the rows
# the enum already had; this is the sp_lev table's own wording (the
# short forms), which is what the dat/*.lua corpus uses.
_SPLEV_TRAP_NAMES: Dict[str, TrapType] = {
    "arrow": TrapType.ARROW_TRAP,
    "dart": TrapType.DART_TRAP,
    "falling rock": TrapType.ROCKTRAP,
    "board": TrapType.SQKY_BOARD,
    "bear": TrapType.BEAR_TRAP,
    "land mine": TrapType.LANDMINE,
    "rolling boulder": TrapType.ROLLING_BOULDER,
    "sleep gas": TrapType.SLEEPING_GAS,
    "rust": TrapType.RUST_TRAP,
    "fire": TrapType.FIRE_TRAP,
    "pit": TrapType.PIT,
    "spiked pit": TrapType.SPIKED_PIT,
    "hole": TrapType.HOLE,
    "trap door": TrapType.TRAPDOOR,
    "teleport": TrapType.TELEPORTATION,
    "level teleport": TrapType.LEVEL_TELEPORTER,
    "magic portal": TrapType.MAGIC_PORTAL,
    "web": TrapType.WEB,
    "statue": TrapType.STATUE_TRAP,
    "magic": TrapType.MAGIC_TRAP,
    "anti magic": TrapType.ANTI_MAGIC,
    "polymorph": TrapType.POLY_TRAP,
    "vibrating square": TrapType.VIBRATING_SQUARE,
}

# C: sp_lev.c 5484-5491 -- the levregion types (the LR_* values are
# types.LevelRegionType's).
_REGION_TYPES: Dict[str, int] = {
    "stair-down": 0,  # LR_DOWNSTAIR
    "stair-up": 1,  # LR_UPSTAIR
    "portal": 2,  # LR_PORTAL
    "branch": 3,  # LR_BRANCH
    "teleport": 4,  # LR_TELE
    "teleport-up": 5,  # LR_UPTELE
    "teleport-down": 6,  # LR_DOWNTELE
}

# C: sp_lev.c 5455-5456 -- the teleport_region dirs.
_TELE_DIRS: Dict[str, int] = {"both": 4, "down": 6, "up": 5}

# C: sp_lev.c 5510-5514 -- the exclusion types.
_EZ_TYPES: Dict[str, int] = {
    "teleport": 4,
    "teleport-up": 5,
    "teleport-down": 6,
    "monster-generation": 7,
}

# C: sp_lev.c 6093-6103 -- the map alignment tables.  SPLEV_CENTER is
# core.selection's SEL_GRADIENT_SQUARE value (2) only by coincidence;
# the loader's own enum (decl.h) is spelled out here.
SPLEV_LEFT = 0
SPLEV_H_LEFT = 1
SPLEV_CENTER = 2
SPLEV_H_RIGHT = 3
SPLEV_RIGHT = 4

_LEFT_OR_RIGHT: Dict[str, int] = {
    "left": SPLEV_LEFT,
    "half-left": SPLEV_H_LEFT,
    "center": SPLEV_CENTER,
    "half-right": SPLEV_H_RIGHT,
    "right": SPLEV_RIGHT,
    "none": -1,
}

# C: sp_lev.c 6100-6103 -- the vertical positions (decl.h's TOP /
# BOTTOM; "none" is the -1 sentinel).
_TOP = 0
_BOTTOM = 21
_TOP_OR_BOT: Dict[str, int] = {
    "top": _TOP,
    "center": SPLEV_CENTER,
    "bottom": _BOTTOM,
    "none": -1,
}

# C: sp_lev.h 49 -- gc.coder->tmproomlist / failed_room are the
# [MAX_NESTED_ROOMS + 1] arrays.
MAX_NESTED_ROOMS = 5

# C: sp_lev.c 4050-4062 -- lspo_room's xalign / yalign tables (the
# "random" name is C's -1 sentinel, which create_room reads as "a
# random alignment").
_ROOM_XALIGN: Dict[str, int] = {
    "left": SPLEV_LEFT,
    "half-left": SPLEV_H_LEFT,
    "center": SPLEV_CENTER,
    "half-right": SPLEV_H_RIGHT,
    "right": SPLEV_RIGHT,
    "none": -1,
    "random": -1,
}
_ROOM_YALIGN: Dict[str, int] = {
    "top": _TOP,
    "center": SPLEV_CENTER,
    "bottom": _BOTTOM,
    "none": -1,
    "random": -1,
}

# C: sp_lev.c 3970-3998 -- get_table_roomtype_opt's room_types[].
_ROOM_TYPES: Dict[str, RoomType] = {
    "ordinary": RoomType.OROOM,
    "themed": RoomType.THEMEROOM,
    "throne": RoomType.COURT,
    "swamp": RoomType.SWAMP,
    "vault": RoomType.VAULT,
    "beehive": RoomType.BEEHIVE,
    "morgue": RoomType.MORGUE,
    "barracks": RoomType.BARRACKS,
    "zoo": RoomType.ZOO,
    "delphi": RoomType.DELPHI,
    "temple": RoomType.TEMPLE,
    "anthole": RoomType.ANTHOLE,
    "cocknest": RoomType.COCKNEST,
    "leprehall": RoomType.LEPREHALL,
    "shop": RoomType.SHOPBASE,
    "armor shop": RoomType.ARMORSHOP,
    "scroll shop": RoomType.SCROLLSHOP,
    "potion shop": RoomType.POTIONSHOP,
    "weapon shop": RoomType.WEAPONSHOP,
    "food shop": RoomType.FOODSHOP,
    "ring shop": RoomType.RINGSHOP,
    "wand shop": RoomType.WANDSHOP,
    "tool shop": RoomType.TOOLSHOP,
    "book shop": RoomType.BOOKSHOP,
    "health food shop": RoomType.FODDERSHOP,
    "candle shop": RoomType.CANDLESHOP,
}

# C: sp_lev.h 9-14 -- the wall-direction bits (the corridor's
# srcwall / destwall and lspo_door's wall).
W_RANDOM = -1
W_NORTH = 1
W_SOUTH = 2
W_EAST = 4
W_WEST = 8
W_ANY = W_NORTH | W_SOUTH | W_EAST | W_WEST

_WALL_DIRS: Dict[str, int] = {
    "all": W_ANY,
    "random": W_RANDOM,
    "north": W_NORTH,
    "west": W_WEST,
    "east": W_EAST,
    "south": W_SOUTH,
}

# C: sp_lev.c 4715-4722 -- lspo_door's own table: C spells "random" as
# W_ANY there ("create_door just wants a mask of acceptable walls").
_DOOR_WALL_DIRS: Dict[str, int] = dict(_WALL_DIRS, random=W_ANY)

# C: sp_lev.c 4159-4160 -- the stair / ladder direction table.
_STAIR_DIRS: Dict[str, int] = {"down": 0, "up": 1}


# ------------------------------------------------------------
# The coder state (C: struct sp_coder + the des-layer globals)
# ------------------------------------------------------------


@dataclass
class Des:
    """The special-level coder (C: ``gc.coder``, struct sp_coder,
    sp_lev.h 87-98, plus the des-layer globals the "no rooms" API
    touches: svl.level.flags / gl.lev_message / icedpools / Sokoban /
    the gx frame).

    C keeps these in globals; the port makes them ONE explicit value
    (PLAN-SPLEV.md §9), so two levels in a row never mix coders.  The
    room stack (tmproomlist / room_stack / failed_room / n_subroom /
    croom) is phase 4 and is NOT carried -- ``frame.room`` stays None
    (the whole-level frame).
    """

    world: World
    map: Map
    rng: Any
    # C: gx.xstart / gy.ystart / gx.xsize / gy.ysize + the maze bounds
    # (reset_xystart_size 205-212; level_frame builds the whole-level
    # frame from the map)
    frame: Frame = field(default_factory=lambda: Frame())
    # C: splev_init_present (lspo_level_init 3862 sets it; lspo_map's
    # SPLEV_LEFT arm 6205 reads it)
    init_present: bool = False
    # C: gl.lev_message -- the level's message log (lspo_message)
    messages: List[str] = field(default_factory=list)
    # C: gc.coder->premapped / ->solidify / ->check_inaccessibles /
    # ->allow_flips / ->lvl_is_joined (the lspo_level_flags writers)
    premapped: bool = False
    solidify: bool = False
    check_inaccessibles: bool = False
    allow_flips: int = 3  # C: sp_level_coder_init's default (both axes)
    lvl_is_joined: bool = False
    # C: icedpools (the level_flags "icedpools" writer, 3798-3799;
    # splev_initlev's MINES arm 3010 reads it back)
    icedpools: bool = False
    # C: Sokoban (the level_flags "sokoban" writer, 3806-3807)
    sokoban: bool = False
    # the last trap's spltrap parameter set (the phase-4 create_trap
    # consumer reads it; see the module docstring)
    last_trap: Optional[Trap] = None
    # --- the room stack (C: gc.coder->tmproomlist / failed_room /
    # n_subroom / room_stack, sp_lev.h 92-94, sp_level_coder_init
    # 6356-6368).  The OPEN room (C: ->croom) is frame.room.
    tmproomlist: List[Optional[Room]] = field(
        default_factory=lambda: [None] * (MAX_NESTED_ROOMS + 1)
    )
    failed_room: List[bool] = field(
        default_factory=lambda: [False] * (MAX_NESTED_ROOMS + 1)
    )
    n_subroom: int = 1
    room_stack: int = 0
    # C: the level's free-rectangle list (rect.c's static rect[]); the
    # des layer owns no such list, so build_room makes one on demand
    rects: Optional[RectManager] = None
    # C: SpLev_Map[][] -- the squares the des layer wrote (lspo_map,
    # l_create_stairway, sel_set_door); the maze walkers read it.
    splev_map: set = field(default_factory=set)

    def __post_init__(self) -> None:
        if self.frame.xstart == 1 and self.frame.xsize == 0:
            # a fresh Des: the whole-level frame (C: reset_xystart_size)
            self.frame = level_frame(self.map)

    def abs(self, x: int, y: int) -> Tuple[int, int]:
        """C: cvt_to_abscoord (4781-4798) -- a room-relative
        coordinate becomes absolute."""
        return cvt_to_abscoord(self.frame, x, y)

    def _loc(
        self, x: int, y: int, humidity: int, crd: Optional[int] = None
    ) -> Tuple[int, int]:
        """The des layer's one coordinate entry: C's get_location_coord
        (1336-1353) -- unpack the packed coordinate, run get_location,
        answer the ABSOLUTE pair.  ``crd`` defaults to packing (x, y).
        """
        if crd is None:
            crd = sp_coord_pack(x, y)
        return get_location_coord(self.map, humidity, crd, self.frame, self.rng)

    def _pack(self, x: int, y: int) -> int:
        """C's (x == -1 && y == -1) ? SP_COORD_PACK_RANDOM(0) :
        SP_COORD_PACK(x, y) -- the random-coordinate packing every
        lspo_* coordinate arm opens with."""
        if x == -1 and y == -1:
            return sp_coord_pack_random(0)
        return sp_coord_pack(x, y)


def _xy_or_coord(params: Dict[str, Any]) -> Tuple[int, int]:
    """C: get_table_xy_or_coord (3188-3205) -- the x= / y= pair, or a
    coord= pair; (-1, -1) when neither is given (the random arm)."""
    mx = params.get("x", -1)
    my = params.get("y", -1)
    if mx == -1 and my == -1:
        coord = params.get("coord")
        if coord is not None:
            mx, my = int(coord[0]), int(coord[1])
    return mx, my


def _table_option(
    params: Dict[str, Any], key: str, default: str, table: Dict[str, Any]
) -> Any:
    """C: get_table_option -- a named option against a {name: value}
    table.  C answers the DEFAULT for an unknown name (luaL_checkoption
    semantics differ per call site); the port raises, so a typo in a
    level program is loud (a named divergence: C's "Unknown level
    flag" error arm 3832-3837 IS the raise, for level_flags)."""
    val = params.get(key, default)
    if val not in table:
        raise ValueError(f"Unknown {key} '{val}'")
    return table[val]


# ------------------------------------------------------------
# message / level_flags / level_init
# (lspo_message 3076-3110, lspo_level_flags 3768-3841,
# lspo_level_init 3846-3885, splev_initlev 2982-3019)
# ------------------------------------------------------------


def message(des: Des, msg: str) -> None:
    """C: lspo_message (3076-3110) -- append a line to the level's
    message log (C's gl.lev_message, newline-joined; the port's list
    is the same log)."""
    des.messages.append(msg)


def level_flags(des: Des, *flags: str) -> None:
    """C: lspo_level_flags (3768-3841) -- set the level flags by name.

    The names are C's, one per string argument; an unknown name raises
    C's "Unknown level flag <s>" message (3832-3837).  The coder
    fields (premapped / solidify / inaccessibles / the noflip* arms)
    and the icedpools / Sokoban globals go on the Des; the rest are
    svl.level.flags (the port's Map.flags).
    """
    f = des.map.flags
    for s in flags:
        low = s.lower()
        if low == "noteleport":
            f.noteleport = True
        elif low == "hardfloor":
            f.hardfloor = True
        elif low == "nommap":
            f.nommap = True
        elif low == "shortsighted":
            f.shortsighted = True
        elif low == "arboreal":
            f.arboreal = True
        elif low == "mazelevel":
            f.is_maze_lev = True
        elif low == "shroud":
            f.hero_memory = True
        elif low == "graveyard":
            f.graveyard = True
        elif low == "icedpools":
            des.icedpools = True
        elif low == "corrmaze":
            f.corrmaze = True
        elif low == "premapped":
            des.premapped = True
        elif low == "solidify":
            des.solidify = True
        elif low == "sokoban":
            des.sokoban = True
            f.sokoban_rules = True
        elif low == "inaccessibles":
            des.check_inaccessibles = True
        elif low == "noflipx":
            des.allow_flips &= ~2
        elif low == "noflipy":
            des.allow_flips &= ~1
        elif low == "noflip":
            des.allow_flips = 0
        elif low == "temperate":
            f.temperature = 0
        elif low == "hot":
            f.temperature = 1
        elif low == "cold":
            f.temperature = -1
        elif low == "nomongen":
            f.rndmongen = False
        elif low == "nodeathdrops":
            f.deathdrops = False
        elif low == "noautosearch":
            f.noautosearch = True
        elif low == "fumaroles":
            f.fumaroles = True
        elif low == "stormy":
            f.stormy = True
        else:
            raise ValueError(f"Unknown level flag {s}")


def level_init(des: Des, **params: Any) -> None:
    """C: lspo_level_init (3846-3885) + splev_initlev (2982-3019) --
    the level's initial fill.

    The parameter set is sp_lev.h's ``lev_init`` (112-123): style /
    fg / bg / filling / smoothed / joined / lit / walled / corrwid /
    wallthick / deadends.  C's defaults are C's (fg ".", bg
    INVALID_TYPE -> STONE / MOAT for the swamp, lit BOOL_RANDOM,
    filling = fg, corrwid / wallthick -1, deadends TRUE).

    The styles: SOLIDFILL and MINES run here (MINES through
    core.mkmap, whose keyword set IS the lev_init collapse); the maze
    / rogue / swamp / mazegrid / NONE styles are the phase-0 / phase-9
    gaps (each names its C at the raise).
    """
    from .mapfrag import splev_chr2typ

    des.init_present = True
    style = _table_option(params, "style", "solidfill", _INIT_STYLES)
    fg = params.get("fg", ".")
    bg = params.get("bg")
    filling = params.get("filling", fg)
    smoothed = bool(params.get("smoothed", False))
    joined = bool(params.get("joined", False))
    lit = params.get("lit", SET_LIT_RANDOM)  # C: BOOL_RANDOM
    walled = bool(params.get("walled", False))
    des.lvl_is_joined = joined

    if bg is None:
        # C: 3879-3880 -- the swamp's default bg is MOAT, else STONE
        bg = "}" if style == LVLINIT_SWAMP else " "

    if style == LVLINIT_MINES:
        # C: splev_initlev 3005-3012 -- the mines: lvlfill_solid when
        # filling > -1 (phase-0 gap, named below), then mkmap(linit).
        if lit == SET_LIT_RANDOM:
            lit = des.rng.rn2(2)
        # C: linit->icedpools = icedpools (the level flag's writer)
        mkmap.mkmap(
            des.map,
            des.rng,
            depth=1,
            bg_typ=splev_chr2typ(bg),
            fg_typ=splev_chr2typ(filling),
            smoothed=smoothed,
            joined=joined,
            lit=lit,
            walled=walled,
            icedpools=des.icedpools,
        )
        return
    if style == LVLINIT_SOLIDFILL:
        # C: splev_initlev 2991-2995 -- lvlfill_solid(filling, lit)
        # (mkmaze.c 77-122).  Phase-0 gap: the port has no
        # lvlfill_solid yet.
        raise NotImplementedError(
            "level_init style 'solidfill' needs lvlfill_solid "
            "(C: src/mkmaze.c 77-122; phase-0 gap, PLAN-SPLEV.md §5)"
        )
    raise NotImplementedError(
        f"level_init style '{params.get('style')}' is not ported "
        "(maze / rogue / swamp / mazegrid: phase 0 / phase 9, "
        "PLAN-SPLEV.md §5)"
    )


# ------------------------------------------------------------
# engraving (lspo_engraving 3890-3946)
# ------------------------------------------------------------


def engraving(des: Des, **params: Any) -> None:
    """C: lspo_engraving (3890-3946) -- an engraving at a coordinate.

    The parameter set: x / y (or coord=), type (dust / engrave / burn /
    mark / blood, default engrave), text, degrade (C's wipeout flag),
    guardobjects.  C's (-1, -1) arm packs a random coordinate
    (SP_COORD_PACK_RANDOM) and runs it through get_location_coord with
    DRY; the port's make_engr_at (core.engrave) is the write.  C's
    ep->guardobjects / ep->nowipeout flags have no field on the port's
    Engraving (the engrave.c subset core.engrave names them) --
    stored-and-ignored, a named divergence.
    """
    x, y = _xy_or_coord(params)
    etyp = _table_option(params, "type", "engrave", _ENG_TYPES)
    txt = params.get("text")
    if txt is None:
        raise ValueError("engraving needs a text")
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, DRY, crd)
    make_engr_at(des.map, ax, ay, txt, etyp)


# ------------------------------------------------------------
# grave (lspo_grave 4252-4288)
# ------------------------------------------------------------


def grave(des: Des, **params: Any) -> None:
    """C: lspo_grave (4252-4288) -- a grave at a coordinate.

    C's isok + !t_at gate (a trap blocks the grave), then the GRAVE
    terrain and make_grave (the text may be None -- C's make_grave(x,
    y, (char *) 0)).  The port's core.mklev.make_grave carries the
    terrain write + the trap test; the headstone engraving (C's
    make_grave's txt half, engrave.c) is written here when the caller
    gave one (the random-epitaph arm stays core.mklev's named skip).
    """
    from .mklev import make_grave as _make_grave

    x, y = _xy_or_coord(params)
    txt = params.get("text")
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, DRY, crd)
    if not (1 <= ax < des.map.width and 0 <= ay < des.map.height):
        return  # C: isok(x, y)
    traps = list(des.world.traps.values())
    if any(t.pos == (ax, ay) and not t.disarmed for t in traps):
        return  # C: !t_at(x, y)
    _make_grave(des.world, des.map, traps, (ax, ay))
    if txt is not None:
        make_engr_at(des.map, ax, ay, txt, E_HEADSTONE)


# ------------------------------------------------------------
# altar (lspo_altar 4292-4328, create_altar 2447-2487,
# sp_amask_to_amask 1907-1922, noncoalignment 1852-1860)
# ------------------------------------------------------------


def altar(des: Des, **params: Any) -> None:
    """C: lspo_altar (4292-4328) + create_altar (2447-2487) -- an
    altar with an alignment.

    The parameter set: x / y (or coord=), align (noalign / law /
    neutral / chaos / coaligned / noncoaligned / random -- C's
    get_table_align 3114-3129), type (altar / shrine / sanctum).

    create_altar's set_levltyp(ALTAR) gate runs first; the alignment
    goes through sp_amask_to_amask.  The shrine half (2474-2486: the
    priestini call, the AM_SHRINE / AM_SANCTUM bits, the has_temple
    flag) needs the room's temple status (C's in_rooms(x, y, TEMPLE));
    with no room open the port cannot answer it -- named skip (the
    phase-4 des.room consumer carries croom).
    """
    x, y = _xy_or_coord(params)
    align = _table_align(params)
    shrine = _table_option(params, "type", "altar", _SHRINES)
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, DRY, crd)

    if not set_levltyp(des.map, ax, ay, TerrainType.ALTAR):
        return  # C: create_altar 2466-2468
    des.map.tile_at((ax, ay)).altarmask = sp_amask_to_amask(des, align)
    # C: the shrine half (2474-2486) needs croom's temple status
    # (in_rooms / svr.rooms); no room is open -- named skip.
    del shrine


def sp_amask_to_amask(des: Des, sp_amask: int) -> int:
    """C: sp_amask_to_amask (1907-1922) -- the splev alignment flag to
    a plain altar mask.

    CO -> the hero's alignment (C reads u.ualignbase[A_ORIGINAL]; the
    port's World.hero_align is the same read), NONCO -> C's
    noncoalignment (1852-1860: the rn2(2) flip -- neutral stays
    neutral, chaotic <-> lawful), RANDOM -> C's induced_align(80) (the
    port's priest.induced_align is the one-draw stand-in: C's
    dungeon-alignment arms are zero-flagged, the same simplification
    core.priest names), else the mask bits.
    """
    if sp_amask == AM_SPLEV_CO:
        return align2amask(des.world.hero_align)
    if sp_amask == AM_SPLEV_NONCO:
        k = des.rng.rn2(2)  # C: noncoalignment's rn2(2)
        al = des.world.hero_align
        if not al:
            return align2amask(-1 if k else 1)
        return align2amask(-al if k else 0)
    if sp_amask == AM_SPLEV_RANDOM:
        return induced_align(des.rng)
    return sp_amask & AM_MASK


def _table_align(params: Dict[str, Any]) -> int:
    """C: get_table_align (3114-3129) -- the align option to its splev
    amask (the default is random, C's)."""
    aligns: Dict[str, int] = {
        "noalign": AM_NONE,
        "law": AM_LAWFUL,
        "neutral": AM_NEUTRAL,
        "chaos": AM_CHAOTIC,
        "coaligned": AM_SPLEV_CO,
        "noncoaligned": AM_SPLEV_NONCO,
        "random": AM_SPLEV_RANDOM,
    }
    return _table_option(params, "align", "random", aligns)


# ------------------------------------------------------------
# trap / gold (lspo_trap 4406-4480, get_table_traptype_opt
# 4359-4374, rndtrap 1159-1188, lspo_gold 4489-4532)
# ------------------------------------------------------------


def trap(des: Des, **params: Any) -> None:
    """C: lspo_trap (4406-4480) -- a trap at a coordinate.

    The parameter set: type (the sp_lev trap name, or "random" /
    absent), x / y (or coord=), seen / spider_on_web / victim /
    launchfrom / teledest (C's create_trap 1812-1846 parameter set --
    phase 4).  C's create_trap re-draws while the square is a stair
    (up to 100 tries) and then mktraps; the port's trap record carries
    what core.traps reads today (type / pos / lev / seen) and the rest
    of the spltrap goes to ``Des.last_trap`` for the phase-4 consumer.
    """
    ttype = params.get("type")
    x, y = _xy_or_coord(params)
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, DRY, crd)

    kind: TrapType
    if ttype is None or str(ttype).lower() == "random":
        kind = rndtrap(des)
    else:
        looked = _SPLEV_TRAP_NAMES.get(str(ttype).lower())
        if looked is None:
            raise ValueError("Unknown trap type")  # C: nhl_error 4469
        kind = looked
    trap_rec = Trap(
        id=des.world.new_id("trap"),
        trap_type=kind,
        pos=(ax, ay),
        lev=des.world.lev,
        seen=bool(params.get("seen", False)),
    )
    des.world.traps[trap_rec.id] = trap_rec
    des.last_trap = trap_rec


def rndtrap(des: Des) -> TrapType:
    """C: rndtrap (1159-1188) -- a random trap type, with C's
    exclusions: no random holes / vibrating squares / magic portals on
    special levels, no trapdoor where digging is refused, no level /
    teleport traps when noteleport, no boulder / rock traps in the
    endgame.  C's rnd(TRAPNUM - 1) draws over trap.h's enum; the port
    draws over its TrapType enum (the same width, no NO_TRAP row).

    The port's exclusions read the level flags (noteleport) and stop
    there: Can_dig_down / In_endgame have no port gate yet (both are
    table-dead on a level-1 special level -- named at the arms).
    """
    n = len(TrapType)  # C: TRAPNUM - 1
    while True:
        # C: rnd(TRAPNUM - 1) -- 1-BASED (the house 0-based rule is for
        # randint callers); the enum's values start at 1.
        roll = 1 + des.rng.rn2(n)
        kind = TrapType(roll)
        if kind in (TrapType.HOLE, TrapType.VIBRATING_SQUARE, TrapType.MAGIC_PORTAL):
            continue  # C: no random holes / vibrating squares / portals
        if kind == TrapType.TRAPDOOR:
            pass  # C: Can_dig_down(&u.uz) -- no port gate (named)
        if kind in (TrapType.LEVEL_TELEPORTER, TrapType.TELEPORTATION):
            if des.map.flags.noteleport:
                continue
        # C: ROLLING_BOULDER / ROCKTRAP in the endgame -- no endgame
        return kind


def gold(des: Des, **params: Any) -> None:
    """C: lspo_gold (4489-4532) -- a pile of gold at a coordinate.

    The parameter set: amount (or absent / -1 for C's rnd(200)), x / y
    (or coord=).  C's rnd(200) is 1..200; the port's mkgold takes an
    explicit amount, so the die is drawn here (C's shape).  C's
    mkgold(amount, x, y) stacks onto an existing pile -- the port's
    mkgold does the same (its gold_at arm).
    """
    amount = params.get("amount", -1)
    x, y = _xy_or_coord(params)
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, DRY, crd)
    if amount is None or amount < 0:
        # C: rnd(200) = 1..200 (the house 0-based adapter: randint(1, 200))
        amount = des.rng.randint(1, 200)
    mkgold(des.world, des.rng, amount, (ax, ay), des.world.lev)


# ------------------------------------------------------------
# door (lspo_door 4680-4744, sel_set_door 4657-4672)
# ------------------------------------------------------------


def door(des: Des, **params: Any) -> None:
    """C: lspo_door (4680-4744) -- a door at a coordinate.

    The parameter set: state (random / open / closed / locked / nodoor
    / broken / secret -- C's doorstates table 4683-4689), x / y (or
    coord=), and for the no-coordinate arm wall (C's walldirs table
    4715-4722, where "random" IS W_ANY) and pos.  The "random" state
    draws rnddoor (1148-1153: the 5-state roll).  The no-coordinate arm
    is C's create_door (1713-1806): a door in the open room's wall.

    The write is C's sel_set_door (4657-4672): the DOOR / SDOOR
    terrain (the D_SECRET bit picks SDOOR), the doormask, and the
    orientation (C's set_door_orientation -- the port reads the
    neighbours' wall / horizontal, the same walk).
    """
    state = _table_option(params, "state", "random", _DOOR_STATES)
    x, y = _xy_or_coord(params)
    if x == -1 and y == -1:
        # C: 4714-4730 -- a door in the open room's wall
        create_door(
            des,
            pos=int(params.get("pos", -1)),
            wall=_table_option(params, "wall", "all", _DOOR_WALL_DIRS),
            mask=state,
            secret=1 if state == int(DoorMask.SECRET) else 0,
        )
        return
    if state == -1:
        # C: rnddoor() (1148-1153) -- the 5-state roll
        states = (
            0,
            int(DoorMask.BROKEN),
            int(DoorMask.ISOPEN),
            int(DoorMask.CLOSED),
            int(DoorMask.LOCKED),
        )
        state = states[des.rng.rn2(5)]
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, ANY_LOC, crd)
    if not (1 <= ax < des.map.width and 0 <= ay < des.map.height):
        raise ValueError("door coord not ok")  # C: nhl_error 4736
    _set_door(des.map, ax, ay, state)


def _set_door(map_: Map, x: int, y: int, mask: int) -> None:
    """C: sel_set_door (4657-4672) -- the single-square door write:
    the DOOR / SDOOR terrain (the D_SECRET bit), the doormask, and the
    orientation.  C's set_door_orientation (~1040) sets .horizontal
    from the neighbours (a wall above / below, or a horizontal
    neighbour); the port reads the same four squares."""
    tile = map_.tile_at((x, y))
    secret = bool(mask & int(DoorMask.SECRET))
    if secret:
        mask &= ~int(DoorMask.SECRET)
        if mask < int(DoorMask.CLOSED):
            mask = int(DoorMask.CLOSED)  # C: 4664-4668
    if tile.typ not in (TerrainType.DOOR, TerrainType.SDOOR):
        tile.typ = TerrainType.SDOOR if secret else TerrainType.DOOR
    tile.door_mask = DoorMask(mask)
    # C: set_door_orientation -- .horizontal when a wall or a
    # horizontal door sits to the side / above / below
    horiz = False
    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        if map_.in_bounds((nx, ny)):
            nt = map_.tile_at((nx, ny))
            if is_stwall(nt.typ) or nt.horizontal:
                horiz = True
                break
    tile.horizontal = horiz


# ------------------------------------------------------------
# stair / ladder (lspo_stair 4232-4236, lspo_ladder 4241-4245,
# l_create_stairway 4156-4223, good_stair_loc 4148-4154)
# ------------------------------------------------------------


def good_stair_loc(map_: Map, x: int, y: int) -> bool:
    """C: good_stair_loc (4148-4154) -- a RANDOM staircase only goes on
    ROOM / CORR / ICE (the is_ok_location hook l_create_stairway sets)."""
    if not map_.in_bounds((x, y)):
        return False
    return map_.tile_at((x, y)).typ in (
        TerrainType.ROOM,
        TerrainType.CORR,
        TerrainType.ICE,
    )


def _create_stairway(des: Des, params: Dict[str, Any], using_ladder: bool) -> None:
    """C: l_create_stairway (4156-4223) -- des.stair / des.ladder.

    ``dir`` is C's stairdirs[] ("down" by default, "up"); the
    coordinate trio is x / y (or coord=), with (-1, -1) meaning a
    random square drawn under good_stair_loc.  A trap on the square is
    removed (C: 4197-4198) and the square joins ``Des.splev_map`` (C's
    SpLev_Map write, 4199).  A ladder writes LADDER terrain and a
    ladder stairway; a stair runs mkstairs (C's force argument is "the
    coordinate was EXPLICIT", 4219-4220).
    """
    up = _table_option(params, "dir", "down", _STAIR_DIRS)
    x, y = _xy_or_coord(params)
    random_xy = x == -1 and y == -1
    if random_xy:
        des.frame.ok_func = lambda sx, sy: good_stair_loc(des.map, sx, sy)
        crd = sp_coord_pack_random(0)
    else:
        crd = sp_coord_pack(x, y)
    ax, ay = get_location_coord(des.map, DRY, crd, des.frame, des.rng)
    des.frame.ok_func = None
    for tid in [t for t, tr in des.world.traps.items() if tr.pos == (ax, ay)]:
        del des.world.traps[tid]
    des.splev_map.add((ax, ay))
    if using_ladder:
        tile = des.map.tile_at((ax, ay))
        tile.typ = TerrainType.LADDER
        tile.stair_dir = STAIR_UP if up else STAIR_DOWN
        des.world.stairs.append(Stairway(pos=(ax, ay), up=bool(up), is_ladder=True))
    else:
        mkstairs(des.map, des.world.stairs, ax, ay, bool(up), force=not random_xy)


def stair(des: Des, **params: Any) -> None:
    """C: lspo_stair (4232-4236) -- l_create_stairway, a staircase.

    The parameter set: dir ("down" / "up"), x / y (or coord=) -- and
    no coordinate at all for a random square.
    """
    _create_stairway(des, params, using_ladder=False)


def ladder(des: Des, **params: Any) -> None:
    """C: lspo_ladder (4241-4245) -- l_create_stairway, a ladder (the
    wizard's tower: the same draws, LADDER terrain)."""
    _create_stairway(des, params, using_ladder=True)


# ------------------------------------------------------------
# terrain / replace_terrain / feature
# (lspo_terrain 4987-5048, sel_set_ter 4619-4640,
# lspo_replace_terrain 5060-5153, lspo_feature 4853-4933,
# sel_set_feature 4643-4654)
# ------------------------------------------------------------


def terrain(des: Des, target: Any = None, *args: Any, **params: Any) -> None:
    """C: lspo_terrain (4987-5048) -- set terrain on a selection or a
    square.

    The port's shapes (C's stack overloads collapse):
      terrain(des, sel, typ)              -- every square of a selection
      terrain(des, x, y, typ)             -- one square
      terrain(des, x=..., y=..., typ=...) -- the table form
    ``typ`` is a one-character map string (C's check_mapchr) or a
    TerrainType; ``lit`` is the set_levltyp_lit tri-state.  C's
    sel_set_ter (4619-4640) is the single-square write: set_levltyp_lit
    plus the door / SDOOR / wall / ice / cloud follow-through -- the
    port's set_levltyp_lit carries the terrain + light half; the
    door-orientation follow-through is C's set_door_orientation's job
    (the port's _set_door reads it, named at the site).
    """
    sel: Optional[Selection] = None
    x = y = 0
    if isinstance(target, Selection):
        sel = target
        typ = _as_terrain(args[0] if args else params.get("typ"))
    elif isinstance(target, int):
        x = target
        y = int(args[0]) if args else int(params.get("y", 0))
        typ = _as_terrain(args[1] if len(args) > 1 else params.get("typ"))
    else:
        params = target if isinstance(target, dict) else params
        x, y = _xy_or_coord(params)
        if x == -1 and y == -1:
            sel = params.get("selection")
        typ = _as_terrain(params.get("typ"))
    if typ == TerrainType.INVALID_TYPE:
        raise ValueError("Erroneous map char")  # C: nhl_error 5032
    lit = int(params.get("lit", SET_LIT_NOCHANGE))
    if sel is not None:
        for sx, sy in sel.iterate():
            set_levltyp_lit(des.map, sx, sy, typ, lit, des.rng)
        return
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, ANY_LOC, crd)
    if not (1 <= ax < des.map.width and 0 <= ay < des.map.height):
        raise ValueError("terrain coord not ok")  # C: nhl_error 5040
    set_levltyp_lit(des.map, ax, ay, typ, lit, des.rng)


def _as_terrain(val: Any) -> TerrainType:
    """A one-character map string or a TerrainType (C's check_mapchr
    answers INVALID_TYPE for anything else)."""
    if isinstance(val, TerrainType):
        return val
    from .mapfrag import check_mapchr

    return check_mapchr(val)


def replace_terrain(des: Des, **params: Any) -> None:
    """C: lspo_replace_terrain (5060-5153) -- replace terrain in a
    region / selection / map-fragment area.

    The parameter set: fromterrain / toterrain (map chars), lit, chance
    (the rn2(100) gate), x1 / y1 / x2 / y2 (or region=), or a
    selection=, or a mapfragment= (the fromterrain arm's fragment
    match, 5136-5138).  C's bounds walk is selection_getbounds + the
    setpoint test (5131-5145); the port reads the same through
    core.selection.  C's totyp >= MAX_TYPE early return (5079-5080) is
    kept (a no-op).
    """
    totyp = _as_terrain(params.get("toterrain"))
    if totyp >= TerrainType.MAX_TYPE:
        return  # C: 5079-5080
    fromtyp = (
        _as_terrain(params["fromterrain"])
        if params.get("fromterrain")
        else TerrainType.INVALID_TYPE
    )
    mf: Optional[MapFragment] = None
    if fromtyp == TerrainType.INVALID_TYPE:
        frag_str = params.get("mapfragment")
        if frag_str is not None:
            mf = mapfrag_fromstr(frag_str)
            err = mapfrag_error(mf)
            if err is not None:
                raise ValueError(err)  # C: nhl_error 5091
    chance = int(params.get("chance", 100))
    tolit = int(params.get("lit", SET_LIT_NOCHANGE))
    x1 = int(params.get("x1", -1))
    y1 = int(params.get("y1", -1))
    x2 = int(params.get("x2", -1))
    y2 = int(params.get("y2", -1))
    if x1 == -1 and y1 == -1 and x2 == -1 and y2 == -1:
        region = params.get("region")
        if region is not None:
            x1, y1, x2, y2 = (
                int(region[0]),
                int(region[1]),
                int(region[2]),
                int(region[3]),
            )
    sel = params.get("selection")
    if sel is None:
        sel = Selection(des.map.width, des.map.height)
        if not (x1 == -1 and y1 == -1 and x2 == -1 and y2 == -1):
            # C: 5121-5128 -- the region's corners go through
            # get_location(ANY_LOC), then the clamped rect is set
            rx1, ry1 = des._loc(x1, y1, ANY_LOC)
            rx2, ry2 = des._loc(x2, y2, ANY_LOC)
            for x in range(max(rx1, 0), min(rx2, des.map.width - 1) + 1):
                for y in range(max(ry1, 0), min(ry2, des.map.height - 1) + 1):
                    sel.setpoint(x, y, 1)
    rect = sel.getbounds()
    for x in range(max(1, rect.lx), rect.hx + 1):
        for y in range(rect.ly, rect.hy + 1):
            if not sel.getpoint(x, y):
                continue
            if mf is not None:
                if mapfrag_match(mf, des.map, x, y) and des.rng.rn2(100) < chance:
                    set_levltyp_lit(des.map, x, y, totyp, tolit, des.rng)
            else:
                typ = des.map.tile_at((x, y)).typ
                if (
                    fromtyp == TerrainType.MATCH_WALL and is_stwall(typ)
                ) or typ == fromtyp:
                    if des.rng.rn2(100) < chance:
                        set_levltyp_lit(des.map, x, y, totyp, tolit, des.rng)


def feature(des: Des, **params: Any) -> None:
    """C: lspo_feature (4853-4933) -- a furniture feature.

    The parameter set: type (fountain / sink / pool / throne / tree),
    x / y (or coord=).  C's humidity: a random coordinate is DRY (a
    regular space, no rock or other furniture), an explicit one ANY_LOC
    (the author knows what they're doing, 4893-4900).  The write is
    C's sel_set_feature (4643-4654): the furniture terrain, gated on
    IS_FURNITURE (the port's set_levltyp gate covers the stair refusal;
    the IS_FURNITURE test reads the same terrain range).

    C's per-furniture flag table (4911-4930: looted / warned / pudding
    / dishwasher / ring / swarm) has no Tile field yet in the port --
    the flags are stored-and-ignored (a named divergence; the
    furniture systems own them).  The fountain's blessed bit IS
    readable (Tile.horizontal, core.mklev's mkfount writes it), so the
    "looted" flag of a fountain is honoured through it.
    """
    typ_name = params.get("type")
    if typ_name is None:
        raise ValueError("feature needs a type")
    feats: Dict[str, TerrainType] = {
        "fountain": TerrainType.FOUNTAIN,
        "sink": TerrainType.SINK,
        "pool": TerrainType.POOL,
        "throne": TerrainType.THRONE,
        "tree": TerrainType.TREE,
    }
    if typ_name not in feats:
        raise ValueError(f"feature has unknown type '{typ_name}'")
    typ = feats[typ_name]
    x, y = _xy_or_coord(params)
    if x == -1 and y == -1:
        crd = des._pack(x, y)
        humidity = DRY
    else:
        crd = des._pack(x, y)
        humidity = ANY_LOC
    ax, ay = des._loc(x, y, humidity, crd)
    if not set_levltyp(des.map, ax, ay, typ):
        return
    # C's flag table (4911-4930): stored-and-ignored (named above)
    if typ == TerrainType.FOUNTAIN and params.get("looted"):
        des.map.tile_at((ax, ay)).horizontal = False  # C: the blessed bit
    del typ_name


# ------------------------------------------------------------
# wallify / wall_property / non_diggable / non_passwall
# (lspo_wallify 5974-5999, lspo_wall_property 5885-5918,
# set_wallprop_in_selection 5920-5942, lspo_non_diggable 5946-5951,
# lspo_non_passwall 5955-5960)
# ------------------------------------------------------------


def wallify(des: Des, **params: Any) -> None:
    """C: lspo_wallify (5974-5999) -- wallify a region (the whole map
    when no coordinates are given).  C's wallify_map (the port's
    core.mklev.wallify_map) is the write."""
    dx1 = int(params.get("x1", -1))
    dy1 = int(params.get("y1", -1))
    dx2 = int(params.get("x2", -1))
    dy2 = int(params.get("y2", -1))
    if dx1 < 0:
        dx1 = des.frame.xstart - 1
    if dy1 < 0:
        dy1 = des.frame.ystart - 1
    if dx2 < 0:
        dx2 = des.frame.xstart + des.frame.xsize + 1
    if dy2 < 0:
        dy2 = des.frame.ystart + des.frame.ysize + 1
    wallify_map(des.map, dx1, dy1, dx2, dy2)


def wall_property(des: Des, **params: Any) -> None:
    """C: lspo_wall_property (5885-5918) -- set a wall property over a
    region (the whole map when no coordinates are given).  C's
    get_location(ANY_LOC, no room) runs on both corners (5912-5913);
    the port's _loc does the same."""
    from .types import W_NONDIGGABLE, W_NONPASSWALL

    props: Dict[str, int] = {"nondiggable": W_NONDIGGABLE, "nonpasswall": W_NONPASSWALL}
    wprop = _table_option(params, "property", "nondiggable", props)
    dx1 = int(params.get("x1", -1))
    dy1 = int(params.get("y1", -1))
    dx2 = int(params.get("x2", -1))
    dy2 = int(params.get("y2", -1))
    region = params.get("region")
    if region is not None:
        dx1, dy1, dx2, dy2 = (
            int(region[0]),
            int(region[1]),
            int(region[2]),
            int(region[3]),
        )
    if dx1 == -1:
        dx1 = des.frame.xstart - 1
    if dy1 == -1:
        dy1 = des.frame.ystart - 1
    if dx2 == -1:
        dx2 = des.frame.xstart + des.frame.xsize + 1
    if dy2 == -1:
        dy2 = des.frame.ystart + des.frame.ysize + 1
    dx1, dy1 = des._loc(dx1, dy1, ANY_LOC)
    dx2, dy2 = des._loc(dx2, dy2, ANY_LOC)
    for y in range(dy1, dy2 + 1):
        for x in range(dx1, dx2 + 1):
            if des.map.in_bounds((x, y)):
                des.map.tile_at((x, y)).wall_info |= wprop


def non_diggable(des: Des, sel: Optional[Selection] = None) -> None:
    """C: lspo_non_diggable (5946-5951 -> set_wallprop_in_selection
    5920-5942) -- mark a selection's squares non-diggable."""
    from .types import W_NONDIGGABLE

    _set_wallprop_in_selection(des, sel, W_NONDIGGABLE)


def non_passwall(des: Des, sel: Optional[Selection] = None) -> None:
    """C: lspo_non_passwall (5955-5960).  See non_diggable()."""
    from .types import W_NONPASSWALL

    _set_wallprop_in_selection(des, sel, W_NONPASSWALL)


def _set_wallprop_in_selection(des: Des, sel: Optional[Selection], prop: int) -> None:
    """C: set_wallprop_in_selection (5920-5942) -- the property write
    over a selection (the whole map when none is given: C's
    selection_new + selection_clear(sel, 1) sets EVERY square)."""
    if sel is None:
        sel = Selection(des.map.width, des.map.height)
        for x in range(des.map.width):
            for y in range(des.map.height):
                sel.setpoint(x, y, 1)
    for x, y in sel.iterate():
        if des.map.in_bounds((x, y)):
            des.map.tile_at((x, y)).wall_info |= prop


# ------------------------------------------------------------
# teleport_region / levregion / exclusion
# (lspo_levregion 5481-5504, lspo_teleport_region 5452-5470,
# levregion_add 5380-5412, l_get_lregion 5419-5446,
# lspo_exclusion 5507-5542)
# ------------------------------------------------------------


def levregion(des: Des, **params: Any) -> None:
    """C: lspo_levregion (5481-5504) + levregion_add (5380-5412) +
    l_get_lregion (5419-5446) -- a stair / portal / branch / teleport
    region description.

    The parameter set: region (the in-area), exclude (the del-area),
    type (stair-down / stair-up / portal / branch / teleport /
    teleport-up / teleport-down), padding, name, region_islev /
    exclude_islev.  C's levregion_add runs each corner through
    get_location(ANY_LOC) unless the *_islev flag says the coordinates
    are already level coordinates; the missing-exclude arm forces
    del_islev TRUE so the (-1, -1, -1, -1) rectangle is safely off the
    map (5440-5445).
    """
    region = params.get("region")
    if region is None:
        raise ValueError("levregion needs a region")
    exclude = params.get("exclude")
    in_islev = bool(params.get("region_islev", False))
    del_islev = bool(params.get("exclude_islev", False))
    if exclude is None:
        del_islev = True  # C: l_get_lregion 5444-5445
        exclude = (-1, -1, -1, -1)
    rtype = _table_option(params, "type", "stair-down", _REGION_TYPES)
    padding = int(params.get("padding", 0))
    rname = params.get("name")
    if not in_islev:
        x1, y1 = des._loc(int(region[0]), int(region[1]), ANY_LOC)
        x2, y2 = des._loc(int(region[2]), int(region[3]), ANY_LOC)
        region = (x1, y1, x2, y2)
    if not del_islev:
        x1, y1 = des._loc(int(exclude[0]), int(exclude[1]), ANY_LOC)
        x2, y2 = des._loc(int(exclude[2]), int(exclude[3]), ANY_LOC)
        exclude = (x1, y1, x2, y2)
    des.map.lregions.append(
        LevRegion(
            inarea=region,  # type: ignore[arg-type]
            delarea=exclude,  # type: ignore[arg-type]
            rtype=rtype,
            padding=padding,
            rname=rname,
            in_islev=in_islev,
            del_islev=del_islev,
        )
    )


def teleport_region(des: Des, **params: Any) -> None:
    """C: lspo_teleport_region (5452-5470) -- a teleport region.

    The parameter set: region, exclude, dir (both / down / up).  The
    rtype is the LR_TELE family; padding / name are forced off (C's
    tmplregion.padding = 0 / rname.str = NULL, 5464-5465).
    """
    rtype = _table_option(params, "dir", "both", _TELE_DIRS)
    params = dict(params)
    params["type"] = {4: "teleport", 5: "teleport-up", 6: "teleport-down"}[rtype]
    params["padding"] = 0
    params["name"] = None
    levregion(des, **params)


def exclusion(des: Des, **params: Any) -> None:
    """C: lspo_exclusion (5507-5542) -- an exclusion rectangle.

    The parameter set: type (teleport / teleport-up / teleport-down /
    monster-generation), region.  C's two corners go through
    get_location_coord(ANY_LOC | NO_LOC_WARN) (5529-5532) -- the port's
    _loc with the same flags.  C prepends to sve.exclusion_zones (the
    linked list); the port's Map.exclusions list is the same record.
    """
    ztype = _table_option(params, "type", "teleport", _EZ_TYPES)
    region = params.get("region")
    if region is None:
        raise ValueError("exclusion needs a region")
    x1, y1 = des._loc(int(region[0]), int(region[1]), ANY_LOC | NO_LOC_WARN)
    x2, y2 = des._loc(int(region[2]), int(region[3]), ANY_LOC | NO_LOC_WARN)
    des.map.exclusions.append(ExclusionZone(zonetype=ztype, lx=x1, ly=y1, hx=x2, hy=y2))


# ------------------------------------------------------------
# map (lspo_map 6084-6329)
# ------------------------------------------------------------


def map_(des: Des, *args: Any, **params: Any) -> Selection:
    """C: lspo_map (6084-6329) -- load a map fragment onto the level.

    The port's shapes (C's stack overloads collapse):
      map_(des, "www\\n...")              -- the string form, centred
      map_(des, map="...", x=..., y=...)  -- the table form
      map_(des, map="...", halign=..., valign=...)
    Returns the Selection of the squares the map was laid over (C's
    return value, 6324-6326).  The themed-room arms (gi.in_mk_themerooms)
    are not ported; the contents callback (a plain Python callable
    taking (width, height)) runs with the frame's extent, C's
    l_push_wid_hei_table (6318-6322).

    C's frame writes (6153-6235): the fragment's wid / hei become the
    frame's xsize / ysize; the x,y arm places the map's TOP-LEFT at
    (x, y) (the room arm 6181-6188 is phase 4); the halign / valign arm
    computes the start from the maze bounds and forces odd starts; the
    y-start overflow arm (6237-6248) moves the start by 2 and clamps.
    """
    data: Optional[str] = None
    if args and isinstance(args[0], str):
        data = args[0]
        lr = tb = SPLEV_CENTER
        x = y = -1
        lit = False
        contents = None
    else:
        params = args[0] if args and isinstance(args[0], dict) else params
        data = params.get("map")
        lr = _table_option(params, "halign", "none", _LEFT_OR_RIGHT)
        tb = _table_option(params, "valign", "none", _TOP_OR_BOT)
        x, y = _xy_or_coord(params)
        lit = bool(params.get("lit", False))
        contents = params.get("contents")
    if data is None:
        raise ValueError("Map data error")  # C: nhl_error 6144
    mf = mapfrag_fromstr(str(data))
    if mf is None:
        raise ValueError("Map data error")

    sel = Selection(des.map.width, des.map.height)
    # C: 6153-6154 -- the fragment's extent becomes the frame's extent
    des.frame.xsize = mf.wid
    des.frame.ysize = mf.hei
    if lr == -1 and tb == -1:
        # C: 6179-6200 -- x,y given: place the map starting at (x, y).
        # The in-room arm (6181-6188) needs croom -- phase 4.
        if not (1 <= x < des.map.width and 0 <= y < des.map.height):
            raise ValueError("Map requires either x,y or halign,valign params")
        des.frame.xstart = x
        des.frame.ystart = y
        des.frame.xsize = mf.wid
        des.frame.ysize = mf.hei
    else:
        # C: 6201-6235 -- the halign / valign arm
        if lr == SPLEV_LEFT:
            des.frame.xstart = 1 if des.init_present else 3
        elif lr == SPLEV_H_LEFT:
            des.frame.xstart = 2 + ((des.frame.x_maze_max - 2 - mf.wid) // 4)
        elif lr == SPLEV_CENTER:
            des.frame.xstart = 2 + ((des.frame.x_maze_max - 2 - mf.wid) // 2)
        elif lr == SPLEV_H_RIGHT:
            des.frame.xstart = 2 + ((des.frame.x_maze_max - 2 - mf.wid) * 3 // 4)
        elif lr == SPLEV_RIGHT:
            des.frame.xstart = des.frame.x_maze_max - mf.wid - 1
        if tb == _TOP:
            des.frame.ystart = 3
        elif tb == SPLEV_CENTER:
            des.frame.ystart = 2 + ((des.frame.y_maze_max - 2 - mf.hei) // 2)
        elif tb == _BOTTOM:
            des.frame.ystart = des.frame.y_maze_max - mf.hei - 1
        if not (des.frame.xstart % 2):
            des.frame.xstart += 1
        if not (des.frame.ystart % 2):
            des.frame.ystart += 1

    if des.frame.ystart < 0 or des.frame.ystart + des.frame.ysize > des.map.height:
        # C: 6237-6248 -- the y-start overflow arm
        des.frame.ystart += -2 if des.frame.ystart > 0 else 2
        if des.frame.ysize == des.map.height:
            des.frame.ystart = 0
        if des.frame.ystart < 0 or des.frame.ystart + des.frame.ysize > des.map.height:
            des.frame.ystart = 0

    if des.frame.xsize <= 1 and des.frame.ysize <= 1:
        # C: 6249-6250 -- a 1x1 fragment resets the frame
        des.frame = level_frame(des.map)
    else:
        # C: 6287-6307 -- load the map: every square's flags / roomno
        # / edge are cleared, the selection point set, the terrain
        # written (C's sel_set_ter; the port's set_levltyp carries the
        # terrain + the IS_LAVA forced-lit half).
        for y in range(
            des.frame.ystart, min(des.map.height, des.frame.ystart + des.frame.ysize)
        ):
            for x in range(
                des.frame.xstart, min(des.map.width, des.frame.xstart + des.frame.xsize)
            ):
                mptyp = mapfrag_get(mf, x - des.frame.xstart, y - des.frame.ystart)
                if mptyp == TerrainType.INVALID_TYPE:
                    continue
                if mptyp >= TerrainType.MAX_TYPE:
                    continue
                tile = des.map.tile_at((x, y))
                tile.door_mask = DoorMask(0)
                tile.horizontal = False
                tile.roomno = NO_ROOM
                tile.edge = False
                sel.setpoint(x, y, 1)
                set_levltyp(des.map, x, y, mptyp)
                if lit:
                    tile.lit = True
    if contents is not None:
        contents(des.frame.xsize, des.frame.ysize)
        des.frame = level_frame(des.map)  # C: 6321 reset_xystart_size
    return sel


# ------------------------------------------------------------
# rooms: the Des room stack, des.room, des.region
# (lspo_room 4037-4126, spo_endroom 4128-4144, update_croom 6333-6343,
#  build_room 2807-2834, maybe_add_door 1110-1118, shared_with_room
#  1089-1105, add_doors_to_room 5553-5565, lspo_region 5593-5725,
#  light_region 2840-2863, sel_set_lit 5545-5550)
# ------------------------------------------------------------


def _isok(map_: Map, x: int, y: int) -> bool:
    """C's isok() -- inside the level's drawable area (column 0 is
    outside, C: isok's x >= 1 test)."""
    return 1 <= x < map_.width and 0 <= y < map_.height


def update_croom(des: Des) -> None:
    """C: update_croom (6333-6343) -- the open room (C's
    gc.coder->croom) is the top of the des room stack.  The port keeps
    it on the frame, which core.mapfrag's cvt_to_abscoord reads."""
    if des.n_subroom:
        des.frame.room = des.tmproomlist[des.n_subroom - 1]
    else:
        des.frame.room = None


def spo_endroom(des: Des) -> None:
    """C: spo_endroom (4128-4144) -- close the innermost room.

    With no subroom left, C calls reset_xystart_size() so that a level
    program which never called des.map still has a sane frame; the
    port takes the four whole-level numbers from core.mapfrag."""
    if des.n_subroom > 1:
        des.n_subroom -= 1
        des.tmproomlist[des.n_subroom] = None
        des.failed_room[des.n_subroom] = True
    elif des.frame.xsize <= 1 and des.frame.ysize <= 1:
        whole = level_frame(des.map)
        des.frame.xstart = whole.xstart
        des.frame.ystart = whole.ystart
        des.frame.xsize = whole.xsize
        des.frame.ysize = whole.ysize
    update_croom(des)


def build_room(
    des: Des,
    x: int,
    y: int,
    w: int,
    h: int,
    xalign: int,
    yalign: int,
    rtype: RoomType,
    chance: int,
    rlit: int,
    needfill: int,
    joined: bool,
) -> Optional[Room]:
    """C: build_room (2807-2834) -- create the room (a subroom of the
    open room, otherwise a top-level room) and carry the level
    program's flags onto it.  `chance` is C's coin flip: a failed roll
    turns the requested type into an ordinary room."""
    depth = des.world.lev
    rt = rtype if (not chance or des.rng.rn2(100) < chance) else RoomType.OROOM
    parent = des.frame.room
    if parent is not None:
        aroom = create_subroom(
            des.map, parent, des.rng, depth, x, y, w, h, int(rt), rlit
        )
    else:
        if des.rects is None:
            des.rects = RectManager(des.map)
        aroom = create_room(
            des.map,
            des.rects,
            des.rng,
            depth,
            x,
            y,
            w,
            h,
            xalign,
            yalign,
            int(rt),
            rlit,
        )
    if aroom is None:
        return None
    if parent is None:
        # C: 2825-2827 -- topologize(aroom) (a no-op when create_room
        # already numbered the room).  A SUBROOM is skipped: C's
        # roomno arithmetic on a gs.subrooms pointer is a C wart, the
        # port's topologize numbers Map.rooms only (named in the
        # module docstring).
        topologize(des.map, aroom)
    aroom.needfill = needfill
    aroom.needjoining = joined
    return aroom


def room(des: Des, **params: Any) -> Optional[Room]:
    """C: lspo_room (4037-4126) -- open a room (a subroom when a room
    is already open).

    The parameter set: x / y (or coord=) and w / h (both or neither),
    xalign / yalign (C's left_or_right / top_or_bot tables), type (the
    room_types[] names), chance, lit, filled, joined, contents (a
    Python callable taking the Room -- C's l_push_mkroom_table).
    """
    if des.n_subroom > MAX_NESTED_ROOMS:
        raise ValueError("Too deeply nested rooms?!")  # C: panic 4048
    x, y = _xy_or_coord(params)
    if (x == -1 or y == -1) and x != y:
        raise ValueError("Room must have both x and y")  # C: nhl_error 4070
    w = int(params.get("w", -1))
    h = int(params.get("h", -1))
    if (w == -1 or h == -1) and w != h:
        raise ValueError("Room must have both w and h")  # C: nhl_error 4076
    xalign = _table_option(params, "xalign", "random", _ROOM_XALIGN)
    yalign = _table_option(params, "yalign", "random", _ROOM_YALIGN)
    rtype = _table_option(params, "type", "ordinary", _ROOM_TYPES)
    chance = int(params.get("chance", 100))
    rlit = int(params.get("lit", -1))
    needfill = int(params.get("filled", 1))  # C: 4086-4087
    joined = bool(params.get("joined", True))

    if not des.failed_room[des.n_subroom - 1]:
        tmpcr = build_room(
            des, x, y, w, h, xalign, yalign, rtype, chance, rlit, needfill, joined
        )
        if tmpcr is not None:
            n = des.n_subroom
            des.tmproomlist[n] = tmpcr
            des.failed_room[n] = False
            # C: 4098-4099 -- a subroom makes its parent irregular
            parent = des.tmproomlist[n - 1]
            if parent is not None:
                parent.irregular = True
            des.n_subroom += 1
            update_croom(des)
            contents = params.get("contents")
            if callable(contents):
                contents(tmpcr)
            spo_endroom(des)
            add_doors_to_room(des, tmpcr)
            return tmpcr
    # failed to create the room (or the parent): mark the slot failed
    des.tmproomlist[des.n_subroom] = None
    des.failed_room[des.n_subroom] = True
    des.n_subroom += 1
    update_croom(des)
    spo_endroom(des)
    return None


def _roomno_of(map_: Map, room: Room) -> int:
    """C's ``(croom - svr.rooms) + ROOMOFFSET`` -- the room's index +
    ROOMOFFSET.  A subroom lives in Map.subrooms, not Map.rooms: C's
    pointer subtraction is arithmetic on the wrong array there (a C
    wart), the port answers the subroom's own index + ROOMOFFSET."""
    if room in map_.rooms:
        return map_.rooms.index(room) + ROOMOFFSET
    return map_.subrooms.index(room) + ROOMOFFSET


def shared_with_room(des: Des, x: int, y: int, droom: Room) -> bool:
    """C: shared_with_room (1089-1105) -- is (x, y) right next to
    `droom`'s squares?"""
    if not _isok(des.map, x, y):
        return False
    rmno = _roomno_of(des.map, droom)
    tile = des.map.tile_at((x, y))
    if tile.roomno == rmno and not tile.edge:
        return False
    for nx, ny, lim in (
        (x - 1, y, droom.hx),
        (x + 1, y, droom.lx),
        (x, y - 1, droom.hy),
        (x, y + 1, droom.ly),
    ):
        if not _isok(des.map, nx, ny):
            continue
        if des.map.tile_at((nx, ny)).roomno == rmno:
            if (nx <= lim) if nx != x else (ny <= lim):
                return True
    return False


def maybe_add_door(des: Des, x: int, y: int, droom: Room) -> None:
    """C: maybe_add_door (1110-1118) -- record the door for the room
    when the square is in it, next to it, or shares a boundary."""
    if droom.hx < 0:
        return
    from .mkroom import inside_room

    if (
        (not droom.irregular and inside_room(des.map, droom, (x, y)))
        or des.map.tile_at((x, y)).roomno == _roomno_of(des.map, droom)
        or shared_with_room(des, x, y, droom)
    ):
        add_door(des.map, x, y, droom)


def add_doors_to_room(des: Des, croom: Room) -> None:
    """C: add_doors_to_room (5553-5565) -- a room owns every door on or
    around its wall ring (recursing into its subrooms)."""
    for x in range(croom.lx - 1, croom.hx + 2):
        for y in range(croom.ly - 1, croom.hy + 2):
            if not des.map.in_bounds((x, y)):
                continue
            tile = des.map.tile_at((x, y))
            if is_door(tile.typ) or tile.typ == TerrainType.SDOOR:
                maybe_add_door(des, x, y, croom)
    for sidx in croom.sbrooms:
        add_doors_to_room(des, des.map.subrooms[sidx])


def light_region(des: Des, x1: int, y1: int, x2: int, y2: int, rlit: bool) -> None:
    """C: light_region (2840-2863) -- the lit flag over a region that
    does not become a room: a lit region is widened by one square (the
    wall ring) and lava is always lit."""
    lowx, lowy, hix, hiy = x1, y1, x2, y2
    if rlit:
        lowx = max(lowx - 1, 1)
        hix = min(hix + 1, des.map.width - 1)
        lowy = max(lowy - 1, 0)
        hiy = min(hiy + 1, des.map.height - 1)
    for x in range(lowx, hix + 1):
        for y in range(lowy, hiy + 1):
            tile = des.map.tile_at((x, y))
            tile.lit = is_lava(tile.typ) or bool(rlit)


def _sel_set_lit(des: Des, x: int, y: int, lit: int) -> None:
    """C: sel_set_lit (5545-5550) -- the selection_iterate writer of
    region(selection, "lit")."""
    tile = des.map.tile_at((x, y))
    tile.lit = is_lava(tile.typ) or bool(lit)


def region(des: Des, *args: Any, **params: Any) -> Optional[Room]:
    """C: lspo_region (5593-5725) -- light (and maybe record, when the
    region needs a room) a rectangle.

    Two shapes (C's stack overloads collapse):
      region(des, sel, "lit" | "unlit")  -- C's argc-2 arm: grow the
          selection by one square and set the lit flag on it;
      region(des, x1=..., y1=..., x2=..., y2=..., region=(...),
             lit=..., type=..., filled=..., irregular=...,
             joined=..., arrival_room=..., contents=...)  -- the table.
    """
    if args and isinstance(args[0], Selection):
        sel = args[0].clone()
        lit = 1 if (len(args) > 1 and str(args[1]) == "lit") else 0
        if lit:
            sel.grow(des.rng)
        for sx, sy in sel.iterate():
            _sel_set_lit(des, sx, sy, lit)
        return None

    needfill = int(params.get("filled", 0))
    irregular = bool(params.get("irregular", False))
    joined = bool(params.get("joined", True))
    do_arrival_room = bool(params.get("arrival_room", False))
    rtype = _table_option(params, "type", "ordinary", _ROOM_TYPES)
    rlit = int(params.get("lit", -1))
    dx1 = int(params.get("x1", -1))
    dy1 = int(params.get("y1", -1))
    dx2 = int(params.get("x2", -1))
    dy2 = int(params.get("y2", -1))
    if dx1 == -1 and dy1 == -1 and dx2 == -1 and dy2 == -1:
        reg = params.get("region")
        if reg is not None:
            dx1, dy1, dx2, dy2 = (int(v) for v in reg)
    if dx1 == -1 and dy1 == -1 and dx2 == -1 and dy2 == -1:
        raise ValueError("region needs region")  # C: nhl_error 5620

    lit = litstate_rnd(des.rng, rlit, des.world.lev)
    dx1, dy1 = get_location(des.map, dx1, dy1, ANY_LOC, des.frame, des.rng)
    dx2, dy2 = get_location(des.map, dx2, dy2, ANY_LOC, des.frame, des.rng)

    room_not_needed = rtype == RoomType.OROOM and not irregular and not do_arrival_room
    if room_not_needed or len(des.map.rooms) >= MAXNROFROOMS:
        if not room_not_needed:
            # C: impossible("Too many rooms on new level!") 5667
            raise ValueError("Too many rooms on new level!")
        light_region(des, dx1, dy1, dx2, dy2, lit)
        return None

    if irregular:
        filled = flood_fill_rm(
            des.map, dx1, dy1, len(des.map.rooms) + ROOMOFFSET, lit, True
        )
        troom = add_room(
            des.map,
            filled.min_rx,
            filled.min_ry,
            filled.max_rx,
            filled.max_ry,
            False,
            rtype,
            True,
        )
        troom.rlit = lit
        troom.irregular = True
    else:
        troom = add_room(des.map, dx1, dy1, dx2, dy2, lit, rtype, True)
        topologize(des.map, troom)
    # C: 5681-5683 -- the flags (written after add_room: the port's
    # do_room_or_subroom resets needfill, see the module docstring)
    troom.needfill = needfill
    troom.needjoining = joined
    if des.n_subroom > 1:
        raise ValueError("region as subroom")  # C: impossible 5705
    des.tmproomlist[des.n_subroom] = troom
    des.failed_room[des.n_subroom] = False
    des.n_subroom += 1
    update_croom(des)
    contents = params.get("contents")
    if callable(contents):
        contents(troom)
    spo_endroom(des)
    add_doors_to_room(des, troom)
    return troom


# ------------------------------------------------------------
# doors in a room wall and corridors
# (create_door 1713-1806, search_door 2492-2541, lspo_corridor
#  4538-4564, lspo_random_corridors 4567-4584, create_corridor
#  2671-2726)
# ------------------------------------------------------------


def create_door(des: Des, pos: int, wall: int, mask: int, secret: int) -> None:
    """C: create_door (1713-1806) -- a door on the open room's wall.

    `wall` is C's W_* mask (W_ANY = any wall), `pos` the offset along
    that wall (-1 for a random one), `mask` the door state (-1 = C's
    state lottery, 1726-1748) and `secret` 0 / 1.  C's impossible() on
    a failed 100-try search is a silent return here (the level program
    gets no door, exactly as in C).
    """
    broom = des.frame.room
    if broom is None:
        raise ValueError("create_door: no open room")
    if mask == -1:
        if not secret:
            if not des.rng.rn2(3):
                if not des.rng.rn2(5):
                    mask = int(DoorMask.ISOPEN)
                elif not des.rng.rn2(6):
                    mask = int(DoorMask.LOCKED)
                else:
                    mask = int(DoorMask.CLOSED)
                if mask != int(DoorMask.ISOPEN) and not des.rng.rn2(25):
                    mask |= int(DoorMask.TRAPPED)
            else:
                mask = 0  # C: D_NODOOR
        else:
            if not des.rng.rn2(5):
                mask = int(DoorMask.LOCKED)
            else:
                mask = int(DoorMask.CLOSED)
            if not des.rng.rn2(20):
                mask |= int(DoorMask.TRAPPED)

    dwall = W_ANY if wall == W_RANDOM else wall
    x = y = 0
    trycnt = 0
    placed = False
    while trycnt < 100:
        trycnt += 1
        roll = des.rng.rn2(4)
        if roll == 0:
            if not (dwall & W_NORTH):
                continue
            y = broom.ly - 1
            x = broom.lx + (des.rng.rn2(1 + broom.hx - broom.lx) if pos == -1 else pos)
            if not _isok(des.map, x, y - 1) or is_obstructed(
                des.map.tile_at((x, y - 1)).typ
            ):
                continue
        elif roll == 1:
            if not (dwall & W_SOUTH):
                continue
            y = broom.hy + 1
            x = broom.lx + (des.rng.rn2(1 + broom.hx - broom.lx) if pos == -1 else pos)
            if not _isok(des.map, x, y + 1) or is_obstructed(
                des.map.tile_at((x, y + 1)).typ
            ):
                continue
        elif roll == 2:
            if not (dwall & W_WEST):
                continue
            x = broom.lx - 1
            y = broom.ly + (des.rng.rn2(1 + broom.hy - broom.ly) if pos == -1 else pos)
            if not _isok(des.map, x - 1, y) or is_obstructed(
                des.map.tile_at((x - 1, y)).typ
            ):
                continue
        else:
            if not (dwall & W_EAST):
                continue
            x = broom.hx + 1
            y = broom.ly + (des.rng.rn2(1 + broom.hy - broom.ly) if pos == -1 else pos)
            if not _isok(des.map, x + 1, y) or is_obstructed(
                des.map.tile_at((x + 1, y)).typ
            ):
                continue
        if okdoor(des.map, x, y):
            placed = True
            break
    if not placed:
        return  # C: impossible("create_door: Can't find a proper place!")
    if not set_levltyp(
        des.map, x, y, TerrainType.SDOOR if secret else TerrainType.DOOR
    ):
        return
    des.map.tile_at((x, y)).door_mask = DoorMask(mask)
    des.splev_map.add((x, y))


def search_door(
    map_: Map, croom: Room, wall: int, cnt: int
) -> Optional[Tuple[int, int]]:
    """C: search_door (2492-2541) -- the cnt-th door along `wall` of
    `croom` (C's x / y out-parameters become the answer)."""
    if wall == W_SOUTH:
        dx, dy, xx, yy = 1, 0, croom.lx, croom.hy + 1
    elif wall == W_NORTH:
        dx, dy, xx, yy = 1, 0, croom.lx, croom.ly - 1
    elif wall == W_EAST:
        dx, dy, xx, yy = 0, 1, croom.hx + 1, croom.ly
    elif wall == W_WEST:
        dx, dy, xx, yy = 0, 1, croom.lx - 1, croom.ly
    else:
        raise ValueError("search_door: Bad wall!")  # C: panic 2527
    while xx <= croom.hx + 1 and yy <= croom.hy + 1:
        if 0 <= xx < map_.width and 0 <= yy < map_.height:
            tile = map_.tile_at((xx, yy))
            if is_door(tile.typ) or tile.typ == TerrainType.SDOOR:
                if cnt <= 0:  # C: if (cnt-- <= 0) return TRUE
                    return (xx, yy)
                cnt -= 1
        xx += dx
        yy += dy
    return None


_STEP_OUT: Dict[int, Tuple[int, int]] = {
    W_NORTH: (0, -1),
    W_SOUTH: (0, 1),
    W_WEST: (-1, 0),
    W_EAST: (1, 0),
}


def _create_corridor(
    des: Des, src: Tuple[int, int, int], dest: Tuple[int, int, int]
) -> None:
    """C: create_corridor (2671-2726) -- dig between two rooms' doors.

    A srcroom of -1 is C's random-corridors arm (makecorridors).  The
    port hands makecorridors a fresh smeq list (every room its own
    component): the level's rooms came from des.room, which does not
    carry C's gs.smeq[] (a named divergence).
    """
    if src[0] == -1:
        makecorridors(des.map, des.rng, des.world.lev, list(range(len(des.map.rooms))))
        return
    if src[2] in (W_ANY, W_RANDOM) or dest[2] in (W_ANY, W_RANDOM):
        raise ValueError("create_corridor to/from a random wall")  # C: 2686
    if not 0 <= src[0] < len(des.map.rooms):
        raise ValueError("create_corridor: no such room")  # C: bad index
    org = search_door(des.map, des.map.rooms[src[0]], src[2], src[1])
    if org is None:
        return
    if dest[0] != -1:
        if not 0 <= dest[0] < len(des.map.rooms):
            raise ValueError("create_corridor: no such room")
        destp = search_door(des.map, des.map.rooms[dest[0]], dest[2], dest[1])
        if destp is None:
            return
        ox, oy = _STEP_OUT[src[2]]
        dxo, dyo = _STEP_OUT[dest[2]]
        org = (org[0] + ox, org[1] + oy)
        destp = (destp[0] + dxo, destp[1] + dyo)
        dig_corridor(
            des.map,
            des.rng,
            des.world.lev,
            org,
            destp,
            False,
            TerrainType.CORR,
            TerrainType.STONE,
        )


def _corridor_end(params: Dict[str, Any], prefix: str) -> Tuple[int, int, int]:
    """One end of C's corridor struct (room / door / wall)."""
    room_key, door_key = prefix + "room", prefix + "door"
    if room_key not in params or door_key not in params:
        raise ValueError(f"des.corridor needs {room_key} and {door_key}")
    return (
        int(params[room_key]),
        int(params[door_key]),
        _table_option(params, prefix + "wall", "all", _WALL_DIRS),
    )


def corridor(des: Des, **params: Any) -> None:
    """C: lspo_corridor (4538-4564) -- dig a corridor between two
    rooms: srcroom / srcdoor / srcwall and destroom / destdoor /
    destwall (C's walldirs table; "all" is the default)."""
    _create_corridor(des, _corridor_end(params, "src"), _corridor_end(params, "dest"))


def random_corridors(des: Des) -> None:
    """C: lspo_random_corridors (4567-4584) -- C's makecorridors()
    over every room the level program made (the -1 corridor)."""
    _create_corridor(des, (-1, -1, -1), (-1, -1, -1))


# ------------------------------------------------------------
# reset_level / finalize_level
# (lspo_reset_level 6002-6020, lspo_finalize_level 6023-6074)
# ------------------------------------------------------------


def reset_level(des: Des) -> None:
    """C: lspo_reset_level (6002-6020) -- the test-only reset.

    The port's subset: the map is wiped back to bare rock (C's
    clear_level_structures; the port's core.mklev carries it, the
    level's items / traps / monsters included) and the level's object
    probabilities are re-assigned (C's oinit, core.o_init.init_objects).
    The iflags.lua_testing / makemap_prepost halves are named skips
    (the port has no lua_testing flag; the prepost is a save/restore
    the test harness owns).
    """
    from .mklev import clear_level_structures

    clear_level_structures(des.world, des.map, des.world.lev)
    # C: oinit() -- the level-dependent object probabilities.  The
    # port's o_init.init_objects(state, rng) needs the world's ObjTables
    # (worldgen owns it); the des layer has no ObjTables, so the oinit
    # half is a named skip until the loader wires one (PLAN-SPLEV phase
    # 6 -- load_special owns the oinit call).


def finalize_level(des: Des) -> None:
    """C: lspo_finalize_level (6023-6074) -- the post passes, in C's
    order.

    The port carries the ORDER and runs the passes that exist
    (count_level_features, level_finalize_topology); the rest are the
    phase-6 loader's rows (link_doors_rooms / remove_boundary_syms /
    ensure_way_out / map_cleanup / wallification / flip_level_rnd /
    solidify_map / fixup_special / premap_detect / fill_special_room).
    """
    # C: 6032-6033 -- link_doors_rooms() / remove_boundary_syms()
    # (phase 6; no rooms yet)
    # C: 6036-6037 -- ensure_way_out() (check_inaccessibles; phase 6)
    # C: 6039 -- map_cleanup() (phase 6)
    # C: 6047-6048 -- wallification(1, 0, COLNO-1, ROWNO-1) unless
    # corrmaze (phase 6; the port's wallify_map is the single-square
    # pass, not C's wallification)
    # C: 6050-6051 -- flip_level_rnd(allow_flips, FALSE) (phase 6)
    count_level_features(des.map)
    # C: 6055-6056 -- solidify_map() (the solidify flag; phase 6)
    # C: 6060 -- fixup_special() (mkmaze.c 570; phase 6)
    # C: 6062-6063 -- premap_detect() (the premapped flag; phase 6)
    from .mklev import level_finalize_topology

    level_finalize_topology(des.map)
    # C: 6067-6069 -- fill_special_room(&svr.rooms[i]) (phase 4; no
    # rooms yet)
    # C: 6071-6072 -- makemap_prepost(FALSE) / iflags.lua_testing (the
    # test harness's save/restore; named skip above)
