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
                 lspo_drawbridge        5729-5773
                 lspo_mazewalk          5778-5879 (phase 9; the walker
                                                is core.mkmaze)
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

  phase 5 (monsters / objects):

  src/sp_lev.c   lspo_monster           3214-3401
                 create_monster         1924-2188
                 find_montype           3143-3165
                 get_table_montype      3167-3180
                 get_table_monclass     3131-3141
                 spo_end_moninvent      3032-3037
                 lspo_object            3557-3765
                 create_object          2193-2441
                 find_objtype           3468-3537
                 get_table_objtype      3539-3548
                 get_table_objclass     3455-3465
                 get_table_buc          3442-3453
                 get_table_int_or_random 3407-3438
                 spo_pop_container      3041-3047
  src/mondata.c  name_to_monplus        892-1085
                 name_to_mon            882-886
  src/drawing.c  def_char_to_objclass   91-99
                 def_char_to_monclass   108-116
  src/mkobj.c    discard_minvent        2538-2551
  src/steal.c    mdrop_special_objs     851-871

  src/engrave.c  make_grave (the grave's headstone half; the port's
                 core.mklev.make_grave carries the terrain write)
  src/dbridge.c  create_drawbridge      234-283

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
  - find_montype / find_objtype / create_monster / create_object are
    the phase-5 half; the deferred arms each carry a SKIP: row (the
    lspo_monster / lspo_object docstrings name the C span); the
    object name (oname), the lamp burn (begin_burn), the buried
    state and the achievement prize are named at their sites; the
    container stack is ``Des.container_stack`` (C's static
    container_obj[] / container_idx), the monster-inventory pointer
    ``Des.invent_carrying_monster``;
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
    HOT,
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
    pm_to_humidity,
    sp_coord_pack,
    sp_coord_pack_random,
    WET,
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
from .invent import addinv, delobj, freeinv, stackobj
from .makemon import (
    STRAT_WAITFORU,
    makemon,
    mkclass,
    set_malign,
)
from .mkroom import inside_room
from .mkmap import flood_fill_rm, litstate_rnd
from .mplayer import mk_mplayer
from .dungeon import in_mines
from .mkobj import (
    CORPSTAT_FEMALE,
    CORPSTAT_HISTORIC,
    CORPSTAT_MALE,
    RANDOM_CLASS,
    add_to_container,
    bless,
    blessorcurse,
    curse,
    delete_contents,
    mkobj_at,
    mkgold,
    mksobj_at,
    obj_resists,
    rndmonnum,
    set_corpsenm,
    unbless,
    uncurse,
    weight,
)
from .mondata import is_female, is_male, name_to_monplus
from .monst import (
    DEFCHARS,
    FEMALE,
    G_EXTINCT,
    G_GONE,
    G_IGNORE,
    G_NOGEN,
    G_UNIQ,
    LOW_PM,
    MALE,
    MONS,
    NEUTRAL,
    NON_PM,
    NUMMONS,
    PM_NAMES,
    MAXMCLASSES,
    def_char_to_monclass,
)
from .monst_defs import (
    AM_CHAOTIC,
    AM_LAWFUL,
    AM_MASK,
    AM_NEUTRAL,
    AM_NONE,
    align2amask,
)
from .objects import (
    DEF_OC_SYMS,
    MAXOCLASSES,
    OBJECTS,
    O,
    ObjClass,
    def_char_to_objclass,
)
from .place import enexto
from .priest import induced_align
from .role import PM_DWARF, PM_GNOME, race_if, your_race
from .selection import Selection
from .types import (
    DB_DIR,
    DB_EAST,
    DB_LAVA,
    DB_NORTH,
    DB_SOUTH,
    DB_WEST,
    MAXNROFROOMS,
    ROOMOFFSET,
    STAIR_DOWN,
    STAIR_UP,
    DoorMask,
    ExclusionZone,
    Item,
    LevRegion,
    Map,
    MmFlags,
    Monster,
    NO_MM_FLAGS,
    NO_ROOM,
    Room,
    RoomType,
    Stairway,
    TerrainType,
    Trap,
    TrapType,
    W_NONDIGGABLE,
    World,
    is_door,
    is_lava,
    is_obstructed,
    is_stwall,
    is_wall,
)
from .worn import m_dowear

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

# C: sp_lev.c 5732-5741 -- lspo_drawbridge's own tables (the dir and
# state names; "random" is C's -1 sentinel that draws rn2(2)).
_DB_DIRS: Dict[str, int] = {
    "north": DB_NORTH,
    "south": DB_SOUTH,
    "west": DB_WEST,
    "east": DB_EAST,
    "random": -1,
}
_DB_STATES: Dict[str, int] = {"open": 1, "closed": 0, "random": -1}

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
    # C: sp_lev.c 196-197 -- container_idx / container_obj[MAX_
    # CONTAINMENT]: the open containers a des.object contents callback
    # fills (des.object pushes a container, its callback's objects go
    # inside, spo_pop_container pops it).  The top is [-1].
    container_stack: List[Optional[Item]] = field(default_factory=list)
    # C: sp_lev.c 198 -- invent_carrying_monster: the monster whose
    # pack the next created object goes into (set by create_monster's
    # CUSTOM_INVENT arm, cleared by spo_end_moninvent).
    invent_carrying_monster: Optional[Monster] = None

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


def _cdiv(a: int, b: int) -> int:
    """C's integer division: truncates toward ZERO (Python's ``//``
    floors).  The distinction is live wherever the numerator can be
    negative -- lspo_map's centring arithmetic when a fragment is wider
    than ``x_maze_max - 2`` (C: 2 + ((78 - 2 - 77) / 2) = 2, the odd
    bump -> 3; Python's floor division answers 1 and the fragment sits
    two columns left -- the Wave-185 Mon-strt lesson)."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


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


def lvlfill_solid(des: Des, filling: str, lit: int) -> None:
    """C: lvlfill_solid (sp_lev.c 374-388) -- fill the playable level
    with one terrain type.

    The bounds are C's exactly: x = 2..gx.x_maze_max, y = 0..
    gy.y_maze_max (the port's level_frame computes both as
    (n-1) & ~1), and every square set_levltyp_lit accepts has its
    flags / horizontal / roomno / edge cleared (C's TODO-commented
    consolidation with lspo_map; the port writes the same four fields
    map_ does).  C's set_levltyp_lit returns FALSE when the terrain
    cannot be written (stairs / out of range) -- the port's
    set_levltyp_lit answers the same bool, so the ``continue`` is
    C's."""
    from .mapfrag import splev_chr2typ

    typ = splev_chr2typ(filling)
    for x in range(2, des.frame.x_maze_max + 1):
        for y in range(0, des.frame.y_maze_max + 1):
            if not set_levltyp_lit(des.map, x, y, typ, lit, des.rng):
                continue
            tile = des.map.tiles[y][x]
            tile.door_mask = DoorMask(0)
            tile.horizontal = False
            tile.roomno = NO_ROOM
            tile.edge = False


def lvlfill_swamp(des: Des, fg: str, bg: str, lit: int) -> None:
    """C: lvlfill_swamp (sp_lev.c 391-425) -- the level_init's swamp
    style: a solid bg fill, then Jamis Buck's "relaxed blockwise
    maze" walk (every other square of the 2-step grid becomes fg; a
    cell whose three neighbours are still bg draws rn2(3) and flips
    one of them to fg too).

    C's loop bounds: x = 2..min(x_maze_max, COLNO-2) step 2 and
    y = 0..min(y_maze_max, ROWNO-2) step 2 -- the min() matters: on
    the 80x21 map y_maze_max (20) is CLIPPED to ROWNO-2 (19), so the
    last y is 18.  ``set_levltyp_lit``'s return is ignored (C's
    ``(void)``)."""
    from .mapfrag import splev_chr2typ

    lvlfill_solid(des, bg, lit)
    fg_typ = splev_chr2typ(fg)
    bg_typ = splev_chr2typ(bg)
    xmax = min(des.frame.x_maze_max, des.map.width - 2)
    ymax = min(des.frame.y_maze_max, des.map.height - 2)
    for x in range(2, xmax + 1, 2):
        for y in range(0, ymax + 1, 2):
            c = 0
            set_levltyp_lit(des.map, x, y, fg_typ, lit, des.rng)
            if des.map.tiles[y][x + 1].typ == bg_typ:
                c += 1
            if des.map.tiles[y + 1][x].typ == bg_typ:
                c += 1
            if des.map.tiles[y + 1][x + 1].typ == bg_typ:
                c += 1
            if c == 3:
                k = des.rng.rn2(3)
                if k == 0:
                    set_levltyp_lit(des.map, x + 1, y, fg_typ, lit, des.rng)
                elif k == 1:
                    set_levltyp_lit(des.map, x, y + 1, fg_typ, lit, des.rng)
                elif k == 2:
                    set_levltyp_lit(des.map, x + 1, y + 1, fg_typ, lit, des.rng)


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

    The styles: SOLIDFILL / MINES / MAZEGRID / MAZE / SWAMP run here
    (MINES through core.mkmap, MAZEGRID / MAZE through core.mkmaze,
    SWAMP through lvlfill_swamp -- the Wave-194 port of sp_lev.c
    391-425); the rogue / NONE styles are the phase-0 gaps (each
    names its C at the raise).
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
        # C: splev_initlev 2991-2995 -- lit resolves with rn2(2) BEFORE
        # the fill (C's BOOL_RANDOM default).
        if lit == SET_LIT_RANDOM:
            lit = des.rng.rn2(2)
        lvlfill_solid(des, filling, lit)
        return
    if style == LVLINIT_MAZEGRID:
        # C: splev_initlev 2996-2998 -- lvlfill_maze_grid(2, 0,
        # gx.x_maze_max, gy.y_maze_max, linit->bg).
        from .mkmaze import lvlfill_maze_grid

        lvlfill_maze_grid(
            des.map, 2, 0, des.frame.x_maze_max, des.frame.y_maze_max, splev_chr2typ(bg)
        )
        return
    if style == LVLINIT_MAZE:
        # C: splev_initlev 2999-3001 -- create_maze(linit->corrwid,
        # linit->wallthick, linit->rm_deadends).  C's lspo_level_init
        # 3873-3875: corrwid / wallthick default -1, and
        # ``init_lev.rm_deadends = !get_table_boolean_opt(L,
        # "deadends", TRUE)`` -- the ``deadends`` table field is
        # NEGATED into rm_deadends (so the default leaves rm_deadends
        # FALSE -- Wave 187's C-fidelity fix: the port passed the field
        # straight through).
        from .mkmaze import create_maze

        create_maze(
            des.map,
            des.frame,
            des.rng,
            int(params.get("corrwid", -1)),
            int(params.get("wallthick", -1)),
            not bool(params.get("deadends", True)),
        )
        return
    if style == LVLINIT_SWAMP:
        # C: splev_initlev 3013-3016 -- the BOOL_RANDOM lit resolves
        # FIRST, then lvlfill_swamp(fg, bg, lit); fg defaults to ROOM
        # and bg to MOAT (the default above, C: 3879-3880).
        if lit == SET_LIT_RANDOM:
            lit = des.rng.rn2(2)
        lvlfill_swamp(des, fg, bg, lit)
        return
    raise NotImplementedError(
        f"level_init style '{params.get('style')}' is not ported "
        "(rogue / none: phase 0, PLAN-SPLEV.md §5)"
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
        else:
            # C: 5118-5119 -- no region AND no selection: the WHOLE
            # map is selected (selection_clear(sel, 1), 51-62)
            sel.clear(1)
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


def drawbridge(des: Des, **params: Any) -> None:
    """C: lspo_drawbridge (5729-5773) + create_drawbridge (dbridge.c
    234-283) -- a drawbridge at a coordinate.

    The parameter set: dir (north / south / east / west / random --
    C's -1 sentinel draws rn2(2) over the DB_DIR bits... actually
    C's mwdirs2i[-1] is -1 and -2, see below), state (open / closed /
    random -- C's random arm is `!rn2(2)`), x / y (or coord=).

    C's tables are literal: mwdirs2i = {0, 1, 3, 2, -1, -2} indexed by
    the name's table position, so dir="random" is -1 and an UNKNOWN
    name (position 5) is -2 -- create_drawbridge's `default:` arm
    treats both as DB_WEST (with an impossible() for -2).  The port's
    _table_option RAISES on an unknown name (the module's documented
    get_table_option divergence), so -2 is unreachable and the raise
    IS the loud typo; dir="random" (-1) keeps C's west fall-through
    (the impossible message dropped -- the port's raises are for the
    arm C itself refuses).

    create_drawbridge writes the pair: the bridge square (x, y) and
    the wall square one step in `dir` (x2, y2).  The wall square MUST
    be a wall (C's IS_WALL test, 265-266 -- the port's is_wall); an
    open square makes C answer FALSE + impossible("Cannot create
    drawbridge."), which the port raises (C's panics are ValueError
    with C's message text).  The open state lays DRAWBRIDGE_DOWN + a
    DOOR (D_NODOOR) on the pair; the closed state lays DRAWBRIDGE_UP +
    DBWALL (non-diggable).  Both squares' `horizontal` bits and the
    bridge square's drawbridgemask (dir + the DB_LAVA bit when the
    square was LAVAPOOL) are C's.  Finally C writes SpLev_Map[x][y] = 1
    (5770) -- the port's ``Des.splev_map``.
    """
    x, y = _xy_or_coord(params)
    direction = _table_option(params, "dir", "random", _DB_DIRS)
    db_open = _table_option(params, "state", "random", _DB_STATES)
    crd = des._pack(x, y)
    ax, ay = des._loc(x, y, DRY | WET | HOT, crd)
    if not (0 <= ax < des.map.width and 0 <= ay < des.map.height):
        raise ValueError("drawbridge coord not ok")  # C: nhl_error 5762
    if direction == -1:
        # C's dir -1 ("random") falls through the switch's `default:`
        # (impossible + DB_WEST); the port keeps the west write.
        direction = DB_WEST
    if db_open == -1:
        db_open = 1 if not des.rng.rn2(2) else 0
    _create_drawbridge(des, ax, ay, direction, bool(db_open))
    des.splev_map.add((ax, ay))


def _create_drawbridge(des: Des, x: int, y: int, dir_: int, flag: bool) -> None:
    """C: create_drawbridge (dbridge.c 234-283) -- the pair write."""
    map_ = des.map
    lava = map_.tile_at((x, y)).typ == TerrainType.LAVAPOOL  # C: 239
    x2, y2 = x, y
    horiz = False
    if dir_ == DB_NORTH:
        horiz = True
        y2 -= 1
    elif dir_ == DB_SOUTH:
        horiz = True
        y2 += 1
    elif dir_ == DB_EAST:
        horiz = False
        x2 += 1
    else:
        # C: `default:` (the impossible arm) falls through to DB_WEST
        horiz = False
        x2 -= 1
    if not is_wall(map_.tile_at((x2, y2)).typ):
        raise ValueError("Cannot create drawbridge.")  # C: impossible 5769
    if flag:
        map_.tile_at((x, y)).typ = TerrainType.DRAWBRIDGE_DOWN
        map_.tile_at((x2, y2)).typ = TerrainType.DOOR
        map_.tile_at((x2, y2)).door_mask = DoorMask(0)  # D_NODOOR
    else:
        map_.tile_at((x, y)).typ = TerrainType.DRAWBRIDGE_UP
        map_.tile_at((x2, y2)).typ = TerrainType.DBWALL
        # Drawbridges are non-diggable.
        map_.tile_at((x2, y2)).wall_info |= W_NONDIGGABLE
    map_.tile_at((x, y)).horizontal = not horiz
    map_.tile_at((x2, y2)).horizontal = horiz
    mask = dir_ & DB_DIR
    if lava:
        mask |= DB_LAVA  # C: drawbridgemask |= DB_LAVA (280-281)
    map_.tile_at((x, y)).drawbridgemask = mask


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
        # C: 6201-6235 -- the halign / valign arm (the divisions are
        # C's TRUNCATING ``/``: _cdiv, not Python's floor ``//``).
        if lr == SPLEV_LEFT:
            des.frame.xstart = 1 if des.init_present else 3
        elif lr == SPLEV_H_LEFT:
            des.frame.xstart = 2 + _cdiv(des.frame.x_maze_max - 2 - mf.wid, 4)
        elif lr == SPLEV_CENTER:
            des.frame.xstart = 2 + _cdiv(des.frame.x_maze_max - 2 - mf.wid, 2)
        elif lr == SPLEV_H_RIGHT:
            des.frame.xstart = 2 + _cdiv((des.frame.x_maze_max - 2 - mf.wid) * 3, 4)
        elif lr == SPLEV_RIGHT:
            des.frame.xstart = des.frame.x_maze_max - mf.wid - 1
        if tb == _TOP:
            des.frame.ystart = 3
        elif tb == SPLEV_CENTER:
            des.frame.ystart = 2 + _cdiv(des.frame.y_maze_max - 2 - mf.hei, 2)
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
# monster / object (lspo_monster 3214-3401, create_monster 1924-2188,
# find_montype 3143-3165, lspo_object 3557-3765, create_object
# 2193-2441, find_objtype 3468-3537)
# ------------------------------------------------------------

# C: sp_lev.h 78-80 -- the has_invent flags: the species' own kit,
# the level program's list, or nothing.
NO_INVENT = 0
CUSTOM_INVENT = 0x01
DEFAULT_INVENT = 0x02

# C: sp_lev.h 54-55 -- the object containment bits.
SP_OBJ_CONTENT = 0x1
SP_OBJ_CONTAINER = 0x2

# C: sp_lev.c 195 -- the deepest container nesting the loader allows.
MAX_CONTAINMENT = 10

# C: display.h -- the appear_as types (M_AP_NOTHING .. M_AP_MONSTER).
M_AP_NOTHING = 0
M_AP_FURNITURE = 1
M_AP_OBJECT = 2
M_AP_MONSTER = 3

_APPEAR_PREFIXES: Tuple[Tuple[str, int], ...] = (
    ("obj:", M_AP_OBJECT),
    ("mon:", M_AP_MONSTER),
    ("ter:", M_AP_FURNITURE),
)

# C: sp_lev.c 3445-3449 -- get_table_buc's bucs[] option table.
_BUC_OPTIONS: Dict[str, int] = {
    "random": 0,
    "blessed": 1,
    "uncursed": 2,
    "cursed": 3,
    "not-cursed": 4,
    "not-uncursed": 5,
    "not-blessed": 6,
}

# C: sp_lev.c 3483-3490 -- find_objtype's class prefixes.
_CLASS_PREFIXES: Tuple[Tuple[str, int], ...] = (
    ("ring of ", int(ObjClass.RING)),
    ("potion of ", int(ObjClass.POTION)),
    ("scroll of ", int(ObjClass.SCROLL)),
    ("spellbook of ", int(ObjClass.SPBOOK)),
    ("wand of ", int(ObjClass.WAND)),
)

# C: pm.h -- the player-type mons[] range (lspo_monster's mk_mplayer
# arm reads it).
_PM_ARCHEOLOGIST = PM_NAMES.index("archeologist")
_PM_WIZARD = PM_NAMES.index("wizard")

# C: the monster-bearing object types whose corpsenm / spe the
# montype / historic / male / female / laid_by_you fields set.
_MONPDF_OBJS = (
    int(O.STATUE),
    int(O.EGG),
    int(O.CORPSE),
    int(O.TIN),
    int(O.FIGURINE),
)


def _find_montype(des: Des, s: str) -> Tuple[int, int]:
    """C: find_montype (3143-3165) -- the mons[] index a des ``id``
    names, with the gender the name implies.

    C answers NON_PM for an unknown name (get_table_montype's
    nhl_error is the caller's, 3176-3177).  The gender is the
    species' own when it is one-gender, else the name's hint, else
    C's rn2(2) roll.
    """
    i, mgend = name_to_monplus(s, NEUTRAL)
    if LOW_PM <= i < NUMMONS:
        row = MONS[i]
        assert row is not None
        if is_male(row) or is_female(row):
            mgend = FEMALE if is_female(row) else MALE
        elif mgend not in (FEMALE, MALE):
            mgend = int(des.rng.rn2(2))  # C: rn2(2) -- 0 MALE, 1 FEMALE
        return i, int(mgend)
    return NON_PM, NEUTRAL


@dataclass
class MonsterSpec:
    """C: struct monster (sp_lev.h 138-152) -- lspo_monster's parameter
    table.  C's BOOL_RANDOM tri-state is None here (peaceful / asleep /
    female): None means "the field is left to makemon's own roll"."""

    id: int = NON_PM
    name: Optional[str] = None
    appear_as: Optional[str] = None
    appear: int = M_AP_NOTHING
    sp_amask: int = AM_SPLEV_RANDOM
    coord: int = 0
    class_: Optional[str] = None
    peaceful: Optional[bool] = None
    asleep: Optional[bool] = None
    female: Optional[bool] = None
    invis: bool = False
    cancelled: bool = False
    revived: bool = False
    avenge: bool = False
    fleeing: int = 0
    blinded: int = 0
    paralyzed: int = 0
    stunned: bool = False
    confused: bool = False
    waiting: bool = False
    m_lev_adj: int = 0
    seentraps: int = 0
    has_invent: int = DEFAULT_INVENT
    mm_flags: MmFlags = NO_MM_FLAGS


def monster(des: Des, **params: Any) -> Optional[Monster]:
    """C: lspo_monster (3214-3401) -- one monster.

    The Lua stack's overloads collapse into keyword arguments (the
    PLAN-SPLEV §3.1 convention): ``id`` is the species name or a
    one-character class glyph (C's monster("D")), ``x`` / ``y`` (or
    ``coord=``) the square, ``class_`` the class glyph (C's table key
    "class" is a Python keyword), and the rest of sp_lev.h's
    ``monster`` struct as the table's own field names: name, appear_as,
    align (C's get_table_align), peaceful, asleep, female, invisible,
    cancelled, revived, avenge, fleeing, blinded, paralyzed, stunned,
    confused, waiting, m_lev_adj, keep_default_invent, tail, group,
    adjacentok, ignorewater, countbirth, inventory (the contents
    callback).

    C's BOOL_RANDOM is ``None``: an absent boolean leaves the field to
    C's default (peaceful / asleep roll in makemon, the mm_flags
    booleans default to the C table's TRUE, female follows the name's
    gender hint).  The monster is created in ``des.frame.room`` (C's
    gc.coder->croom).
    """
    m = MonsterSpec()
    mgend: int = NEUTRAL
    ident = params.get("id")
    if ident is not None and len(str(ident)) == 1:
        m.class_ = str(ident)
        m.id = NON_PM
    elif ident is not None:
        m.id, mgend = _find_montype(des, str(ident))
        if m.id == NON_PM:
            raise ValueError("Unknown monster id")  # C: nhl_error 3177

    m.name = params.get("name")
    m.sp_amask = _table_align(params)
    m.female = params.get("female")
    m.invis = bool(params.get("invisible", False))
    m.cancelled = bool(params.get("cancelled", False))
    m.revived = bool(params.get("revived", False))
    m.avenge = bool(params.get("avenge", False))
    m.fleeing = int(params.get("fleeing", 0))
    m.blinded = int(params.get("blinded", 0))
    m.paralyzed = int(params.get("paralyzed", 0))
    m.stunned = bool(params.get("stunned", False))
    m.confused = bool(params.get("confused", False))
    m.waiting = bool(params.get("waiting", False))
    m.m_lev_adj = int(params.get("m_lev_adj", 0))
    m.peaceful = params.get("peaceful")
    m.asleep = params.get("asleep")
    m.seentraps = 0  # C: 3312 -- "TODO: list of trap names to bitfield"

    if not params.get("tail", True):
        m.mm_flags |= MmFlags.NOTAIL
    if not params.get("group", True):
        m.mm_flags |= MmFlags.NOGRP
    if params.get("adjacentok", False):
        m.mm_flags |= MmFlags.ADJACENTOK
    if params.get("ignorewater", False):
        m.mm_flags |= MmFlags.IGNOREWATER
    if not params.get("countbirth", True):
        m.mm_flags |= MmFlags.NOCOUNTBIRTH

    mappear = params.get("appear_as")
    if mappear is not None:
        for prefix, ap in _APPEAR_PREFIXES:
            if mappear.startswith(prefix):
                n = len(prefix)
                m.appear = ap
                m.appear_as = mappear[n:]
                break
        else:
            raise ValueError("Unknown appear_as type")  # C: nhl_error 3336

    x, y = _xy_or_coord(params)
    m.coord = des._pack(x, y)
    if "class_" in params:
        m.class_ = params["class_"]

    # C: 3350-3357 -- a gendered name overrides an unspecified female
    # (unless it is a one-gender species); the safety net makes an
    # unspecified female male.
    if mgend != NEUTRAL and (
        m.female is None
        or (
            m.id != NON_PM
            and MONS[m.id] is not None
            and (is_female(MONS[m.id]) or is_male(MONS[m.id]))  # type: ignore[arg-type]
        )
    ):
        m.female = mgend == FEMALE
    if m.female is None:
        m.female = False

    keep_default = params.get("keep_default_invent")
    inventory = params.get("inventory")
    if inventory is not None:
        # C: 3361-3369 -- an inventory table replaces the species' kit
        m.has_invent = CUSTOM_INVENT
        if keep_default is True:
            m.has_invent |= DEFAULT_INVENT
    elif keep_default is False:
        m.has_invent = NO_INVENT

    if m.id != NON_PM and m.class_ is None:
        row = MONS[m.id]
        assert row is not None
        m.class_ = DEFCHARS[row.mlet]  # C: monsym(&mons[id])

    mon = _create_monster(des, m)
    if (m.has_invent & CUSTOM_INVENT) and inventory is not None:
        if mon is not None:
            inventory(mon)
        _end_moninvent(des)
    return mon


def _create_monster(des: Des, m: MonsterSpec) -> Optional[Monster]:
    """C: create_monster (1924-2188) -- place one monster.

    The class gate (def_char_to_monclass), the genocide / extinction
    checks on an explicit id, mkclass for a class-only request, the
    humid location search (pm_to_humidity, then the DRY retreat), the
    enexto shuffle when the square is taken, the room gate, makemon --
    then C's attribute block (female / peaceful / asleep / seentraps /
    cancelled / revived / avenge / stunned / confused / blinded /
    fleeing / waiting / m_lev_adj / has_invent).

    The arms the port cannot honour, each named:

    SKIP: sp_lev.c 1983-1984 — needs alignment — mk_roamer (the non-random sp_amask arm)
    SKIP: sp_lev.c 1994-1995 — needs mon-nam — christen_monst (m->name.str; no monster personal-name field)
    SKIP: sp_lev.c 2002-2124 — needs mimic — the appear_as arm (M_AP_*; no m_ap_type / mappearance state)
    SKIP: sp_lev.c 2146-2148 — needs invisibility — the minvis arm (no minvis / perminvis field)
    SKIP: sp_lev.c 2153-2156 — needs mfrozen — the paralyzed arm (no mcanmove / mfrozen fields)
    SKIP: sp_lev.c 2166-2167 — needs poly — the waiting arm's vampshifter newcham
    """
    world = des.world
    lev = world.lev
    croom = des.frame.room

    cls = 0
    if m.class_ is not None:
        cls = def_char_to_monclass(m.class_)
    if cls == MAXMCLASSES:
        raise ValueError(f"create_monster: unknown monster class '{m.class_}'")
    if not cls:
        pm = None
    elif m.id != NON_PM:
        pm = MONS[m.id]
        assert pm is not None
        mvflags = world.mon_state.mvitals[m.id].mvflags
        if (pm.geno & G_UNIQ) and (mvflags & G_EXTINCT):
            return None
        if mvflags & G_GONE:
            pm = None  # C: 1952-1953 -- genocided or extinct: random
    else:
        pm = mkclass(world, des.rng, cls, G_NOGEN)
    # C: 1959-1961 -- In_mines: a dwarf or gnome hero's own kin are
    # re-rolled (a 1-in-3 chance of a random monster instead)
    if (
        pm is not None
        and in_mines(world)
        and your_race(world, pm)
        and (race_if(world, PM_DWARF) or race_if(world, PM_GNOME))
        and des.rng.rn2(3)
    ):
        pm = None

    if pm is not None:
        loc = pm_to_humidity(pm)
        x, y = get_location_coord(
            des.map, loc | NO_LOC_WARN, m.coord, des.frame, des.rng
        )
        if x == -1 and y == -1:
            loc |= DRY
            x, y = get_location_coord(des.map, loc, m.coord, des.frame, des.rng)
    else:
        x, y = get_location_coord(des.map, DRY, m.coord, des.frame, des.rng)

    # C: 1977-1978 -- try a close place when someone else is there
    if world.monster_at_lev(lev, (x, y)) is not None:
        cc = enexto(world, des.rng, des.map, lev, (x, y), pm)
        if cc is not None:
            x, y = cc
    if croom is not None and not inside_room(des.map, croom, (x, y)):
        return None

    if m.sp_amask != AM_SPLEV_RANDOM:
        raise NotImplementedError(
            "des.monster: a non-random align needs mk_roamer " "(C: sp_lev.c 1983-1984)"
        )
    if m.id != NON_PM and _PM_ARCHEOLOGIST <= m.id <= _PM_WIZARD and pm is not None:
        # C: 1985-1986 -- a player-type id goes through mk_mplayer (the
        # Wave-173 port, core/mplayer.py)
        mon = mk_mplayer(world, des.rng, pm, x, y, map_=des.map, lev=lev, in_mklev=True)
    else:
        mon = makemon(
            world, des.rng, pm, (x, y), m.mm_flags, map_=des.map, lev=lev, in_mklev=True
        )
    if mon is None:
        return None

    if m.name is not None:
        pass  # C: 1994-1995 christen_monst (named above)
    if m.appear_as is not None:
        pass  # C: 2002-2124 the appear_as arm (named above)
    mon.female = bool(m.female)
    if m.peaceful is not None:
        mon.mpeaceful = bool(m.peaceful)
        set_malign(world, mon)  # C: 2127-2131 -- reset malign
    if m.asleep is not None:
        mon.sleeping = 1 if m.asleep else 0
    if m.seentraps:
        mon.mtrapseen = m.seentraps
    if m.cancelled:
        mon.mcan = True
    if m.revived:
        mon.mrevived = True
    if m.avenge:
        mon.mavenge = True
    if m.stunned:
        mon.stunned = 1
    if m.confused:
        mon.confused = 1
    if m.invis:
        pass  # C: 2146-2148 minvis (named above)
    if m.blinded:
        mon.blind = m.blinded % 127  # C: 2149-2152 -- the blindness timer
    if m.paralyzed:
        pass  # C: 2153-2156 mcanmove / mfrozen (named above)
    if m.fleeing:
        mon.mflee = 1
        mon.mfleetim = m.fleeing % 127
    if m.waiting:
        mon.mstrategy |= STRAT_WAITFORU
        # C: 2166-2167 the vampshifter newcham (named above)
    if m.m_lev_adj:
        if mon.m_lev + m.m_lev_adj > 49:
            mon.m_lev = 49
        elif mon.m_lev + m.m_lev_adj < 0:
            mon.m_lev = 0
        else:
            mon.m_lev += m.m_lev_adj
    if not (m.has_invent & DEFAULT_INVENT):
        _mdrop_special_objs(des, mon)
        _discard_minvent(des, mon)
    if m.has_invent & CUSTOM_INVENT:
        des.invent_carrying_monster = mon
    return mon


def _discard_minvent(des: Des, mon: Monster) -> None:
    """C: discard_minvent (mkobj.c 2538-2551) -- throw away everything
    the monster carries (create_monster's has_invent arm); the port's
    delobj takes the contents of a container with it."""
    while mon.inventory:
        delobj(des.world, mon.inventory[0].id)


def _mdrop_special_objs(des: Des, mon: Monster) -> None:
    """C: mdrop_special_objs (steal.c 851-871) -- drop the objects that
    must not leave the level with a monster (the Amulet, the invocation
    tools, the Rider corpses).  C's obj_resists(item, 0, 0) is the
    gate; the port's obj_resists answers True for exactly those (its
    docstring), so the walk is live, and mdrop_obj's drop-on-the-square
    is the port's freeinv."""
    for item in list(mon.inventory):
        if item.carrier != mon.id:
            continue
        if obj_resists(des.world, item, 0, 0, des.rng):
            freeinv(des.world, mon.id, item)


def _end_moninvent(des: Des) -> None:
    """C: spo_end_moninvent (3032-3037) -- after a monster's inventory
    callback: it wears the best of what it got (m_dowear), then the
    carrying pointer clears."""
    mon = des.invent_carrying_monster
    if mon is not None:
        m_dowear(des.world, mon, True)
    des.invent_carrying_monster = None


def _pop_container(des: Des) -> None:
    """C: spo_pop_container (3041-3047) -- a container's contents
    callback is done: pop it off the stack."""
    if des.container_stack:
        des.container_stack.pop()


@dataclass
class ObjectSpec:
    """C: struct object (sp_lev.h 154-167) -- lspo_object's parameter
    table.  C's -1 sentinels are None (locked / trapped / trap_known)."""

    id: int = int(O.STRANGE_OBJECT)
    name: Optional[str] = None
    corpsenm: int = NON_PM
    spe: int = -127
    coord: int = 0
    class_: Optional[str] = None
    containment: int = 0
    curse_state: int = 0
    quan: int = -1
    buried: bool = False
    lit: bool = False
    eroded: int = 0
    locked: Optional[bool] = None
    trapped: Optional[bool] = None
    tknown: Optional[bool] = None
    recharged: int = 0
    greased: bool = False
    broken: bool = False
    achievement: bool = False


def _int_or_random(params: Dict[str, Any], key: str, default: int) -> int:
    """C: get_table_int_or_random (3407-3438) -- an integer, or the
    string "random" / an absent key answering `default`; anything else
    raises C's message."""
    if key not in params:
        return default
    val = params[key]
    if isinstance(val, bool) or isinstance(val, int):
        return int(val)
    if isinstance(val, str) and val.lower() == "random":
        return default
    txt = f'"{val}"' if isinstance(val, str) else "<Null>"
    raise ValueError(f'Expected integer or "random" for "{key}", got {txt}')


def _find_objtype(s: Optional[str], oclass: Optional[str]) -> int:
    """C: find_objtype (3468-3537) -- the object type a des ``id``
    names: the class-prefix strip ("ring of " / "potion of " ...),
    then the exact name walk (class-filtered), then the description
    walk; "Unknown object id" raises, and an empty id answers
    STRANGE_OBJECT."""
    if not s:
        return int(O.STRANGE_OBJECT)
    cls = def_char_to_objclass(oclass)
    if cls == MAXOCLASSES:
        cls = 0
    low = s.lower()
    if " of " in low:
        for prefix, pcls in _CLASS_PREFIXES:
            if low.startswith(prefix):
                cls = pcls
                n = len(prefix)
                s = s[n:]
                low = s.lower()
                break
    for i, row in enumerate(OBJECTS):
        if (not cls or cls == int(row.oclass)) and row.name and low == row.name.lower():
            return i
    for i, row in enumerate(OBJECTS):
        if row.descr is not None and low == row.descr.lower():
            return i
    raise ValueError("Unknown object id")  # C: nhl_error 3534


def _get_table_objtype(params: Dict[str, Any]) -> int:
    """C: get_table_objtype (3539-3548) -- the ``id`` string through
    find_objtype with the table's ``class`` hint."""
    return _find_objtype(params.get("id"), params.get("class_"))


# ------------------------------------------------------------
# mazewalk (lspo_mazewalk 5778-5879; the walker is core.mkmaze)
# ------------------------------------------------------------


# C: sp_lev.c 5781-5786 -- the mwdirs / mwdirs2i tables (the Lua name
# -> the W_* bit; "random" is W_RANDOM, the sentinel the walker turns
# into a random_wdir draw).
_MAZE_WALK_DIRS: Dict[str, int] = {
    "north": W_NORTH,
    "south": W_SOUTH,
    "east": W_EAST,
    "west": W_WEST,
    "random": W_RANDOM,
}


def mazewalk(des: Des, *args: Any, **params: Any) -> None:
    """C: lspo_mazewalk (5778-5879) -- carve a corridor walk into a
    maze / solid level and stock it.

    The Lua overloads collapse: the 3-arg positional form
    ``mazewalk(x, y, dir)`` and the table form ``mazewalk(des,
    x=, y=, coord=, typ=, stocked=, dir=)``.  C's defaults: typ ROOM
    (a value < 1 resolves to corrmaze ? CORR : ROOM), stocked 1 (TRUE;
    a Lua 0 / false is stocked=0), dir "random".

    C's shape, kept: the SP_COORD_PACK + get_location_coord(ANY_LOC)
    arm (an out-of-bounds answer raises -- C's nhl_error), the W_RANDOM
    -> random_wdir draw, the ONE step in the direction, the
    IS_DOOR-guarded write, the PARITY bumps (x even -> +1 iff EAST else
    -1 WITH a write; y even -> +-1 WITHOUT a write), walkfrom, then
    fill_empty_maze when stocked.
    """
    from . import mkmaze
    from .selection import random_wdir

    if len(args) == 3:
        x, y = int(args[0]), int(args[1])
        params.setdefault("dir", str(args[2]).lower())
    else:
        x, y = _xy_or_coord(params)
    dir_ = _table_option(params, "dir", "random", _MAZE_WALK_DIRS)
    ftyp = int(params.get("typ", int(TerrainType.ROOM)))
    stocked = bool(params.get("stocked", True))

    crd = des._pack(x, y)
    ax, ay = get_location_coord(des.map, ANY_LOC, crd, des.frame, des.rng)
    if not (1 <= ax < des.map.width and 0 <= ay < des.map.height):
        raise ValueError("mazewalk coord not ok")  # C: nhl_error 5816

    if ftyp < 1:
        ftyp = int(TerrainType.CORR if des.map.flags.corrmaze else TerrainType.ROOM)

    if dir_ == W_RANDOM:
        dir_ = random_wdir(des.rng)

    # don't use move() - it doesn't use W_NORTH, etc.
    if dir_ == W_NORTH:
        ay -= 1
    elif dir_ == W_SOUTH:
        ay += 1
    elif dir_ == W_EAST:
        ax += 1
    elif dir_ == W_WEST:
        ax -= 1
    else:
        raise ValueError("mazewalk: Bad direction")  # C: impossible

    if not is_door(des.map.tile_at((ax, ay)).typ):
        des.map.tile_at((ax, ay)).typ = TerrainType(ftyp)
        # C: levl[x][y].flags = 0 -- the port's Tile has no generic
        # flags field (core.mkmaze._write's named divergence)

    # the parity of walkfrom's start must be odd, accounting for dir
    if not (ax % 2):
        ax = ax + 1 if dir_ == W_EAST else ax - 1
        # no need for IS_DOOR check; out of map bounds
        des.map.tile_at((ax, ay)).typ = TerrainType(ftyp)
    if not (ay % 2):
        ay = ay + 1 if dir_ == W_SOUTH else ay - 1

    mkmaze.walkfrom(des.map, des.frame, des.rng, ax, ay, ftyp)
    if stocked:
        mkmaze.fill_empty_maze(des)


def object_(des: Des, **params: Any) -> Optional[Item]:
    """C: lspo_object (3557-3765) -- one object (a stack, or a
    container with contents).

    The Lua overloads collapse to keyword arguments: ``id`` (the object
    name), ``class_`` (a class glyph -- C's table key "class"), ``x`` /
    ``y`` (or ``coord=``), and the rest of sp_lev.h's ``object``
    struct: name, montype, quantity, spe, buc, eroded, locked, trapped,
    trap_known, recharged, buried, lit, greased, broken, achievement,
    historic, male, female, laid_by_you, and ``contents`` (the
    callback that fills a container).

    A non-merging object is created `quantity` times (C's quancnt
    loop, 3744-3748); a container's ``contents`` callback runs with the
    new container on top of ``Des.container_stack``, so a nested
    des.object inside it becomes a content (two-deep containers work).

    Named at their sites: the object personal name (C's oname -- the
    port has no object-name field), the lit lamp (begin_burn), the
    buried state and the achievement prize.
    """
    o = ObjectSpec()
    o.spe = _int_or_random(params, "spe", -127)
    o.curse_state = _table_option(params, "buc", "random", _BUC_OPTIONS)
    o.name = params.get("name")
    o.quan = _int_or_random(params, "quantity", -1)
    o.buried = bool(params.get("buried", False))
    o.lit = bool(params.get("lit", False))
    o.eroded = int(params.get("eroded", 0))
    o.locked = params.get("locked")
    o.trapped = params.get("trapped")
    o.tknown = params.get("trap_known")
    o.recharged = int(params.get("recharged", 0))
    o.greased = bool(params.get("greased", False))
    o.broken = bool(params.get("broken", False))
    o.achievement = bool(params.get("achievement", False))

    x, y = _xy_or_coord(params)
    o.coord = des._pack(x, y)
    ident = params.get("id")
    if ident is not None and len(str(ident)) == 1:
        # C: 3598-3604 / 3625-3631 -- a 1-char id IS the class glyph
        # (the lspo_object arm; id STRANGE_OBJECT, class = the glyph)
        o.class_ = str(ident)
        o.id = int(O.STRANGE_OBJECT)
    else:
        o.id = _get_table_objtype(params)
        o.class_ = params.get("class_")

    # C: 3663-3666 -- the class <-> id cross-fill
    if o.class_ is None and o.id > int(O.STRANGE_OBJECT):
        o.class_ = DEF_OC_SYMS[int(OBJECTS[o.id].oclass)].sym
    elif o.class_ is not None and o.id == int(O.STRANGE_OBJECT):
        o.id = -1

    if o.id in _MONPDF_OBJS:  # C: 3668-3731
        o.corpsenm, o.spe = _montype_fields(des, o, params)

    quancnt = o.quan if o.id > int(O.STRANGE_OBJECT) else 0

    if des.container_stack:
        o.containment |= SP_OBJ_CONTENT  # C: 3735-3736
    contents = params.get("contents")
    if contents is not None:
        # C: 3738-3742 -- ANY non-nil contents (a function OR the Lua's
        # "explicit contents forces them to be empty" 0) sets the
        # container flag; only a FUNCTION is invoked (3750-3755).
        o.containment |= SP_OBJ_CONTAINER

    otmp: Optional[Item] = None
    while True:
        otmp = _create_object(des, o)
        quancnt -= 1
        if not (
            quancnt > 0 and o.id > int(O.STRANGE_OBJECT) and not OBJECTS[o.id].merge
        ):
            break

    if callable(contents):
        contents(otmp)
    if o.containment & SP_OBJ_CONTAINER:
        _pop_container(des)
    return otmp


def _montype_fields(des: Des, o: ObjectSpec, params: Dict[str, Any]) -> Tuple[int, int]:
    """C: lspo_object's statue / egg / corpse / tin / figurine block
    (3668-3731) -- the montype name (or class glyph) to a monster type,
    plus the historic / male / female / laid_by_you ``spe`` flags."""
    montype = params.get("montype")
    lflags = 0
    nonpmobj = False
    pm = None
    corpsenm = NON_PM
    spe = o.spe

    if montype is not None:
        mt = str(montype)
        low = mt.lower()
        if (o.id == int(O.TIN) and low in ("spinach", "empty")) or (
            o.id == int(O.EGG) and low == "empty"
        ):
            corpsenm = NON_PM
            spe = 1 if low == "spinach" else 0
            nonpmobj = True
        elif len(mt) == 1 and def_char_to_monclass(mt) != MAXMCLASSES:
            pm = mkclass(
                des.world, des.rng, def_char_to_monclass(mt), G_NOGEN | G_IGNORE
            )
        else:
            for i in range(LOW_PM, NUMMONS):
                row = MONS[i]
                if row is None:
                    continue
                pn = row.pmnames
                nem, mal, fem = pn[NEUTRAL], pn[MALE], pn[FEMALE]
                if nem is not None and nem.lower() == low:
                    pm = row
                    spe = 0
                    break
                if mal is not None and mal.lower() == low:
                    lflags |= CORPSTAT_MALE
                    pm = row
                    break
                if fem is not None and fem.lower() == low:
                    lflags |= CORPSTAT_FEMALE
                    pm = row
                    break
        if pm is not None:
            corpsenm = pm.pmidx
        elif not nonpmobj:
            raise ValueError("Unknown montype")  # C: nhl_error 3713

    if o.id in (int(O.STATUE), int(O.FIGURINE), int(O.CORPSE)):
        if params.get("historic", False):
            lflags |= CORPSTAT_HISTORIC
        if params.get("male", False):
            lflags |= CORPSTAT_MALE
        if params.get("female", False):
            lflags |= CORPSTAT_FEMALE
        if lflags != 0:
            spe = lflags
    elif o.id == int(O.EGG):
        spe = 1 if params.get("laid_by_you", False) else 0
    elif not nonpmobj:
        spe = 0
    return corpsenm, spe


def _create_object(des: Des, o: ObjectSpec) -> Optional[Item]:
    """C: create_object (2193-2441) -- make one object and put it
    where the containment says.

    The floor path is C's (mkobj_at / mksobj_at / mkgold by class),
    then the spe / BUC / corpsenm / erosion / lock / trap / grease /
    quantity fixups, then the containment: a SP_OBJ_CONTENT object (or
    one created inside a monster's inventory callback) goes into the
    open container or the monster's pack, and a SP_OBJ_CONTAINER object
    is pushed on the container stack.  The remaining floor objects
    stack (C's stackobj).

    Named at their sites (C's oname, begin_burn, bury_an_obj, the
    achievement prize; the Medusa statue special case needs a u.uz):

    SKIP: sp_lev.c 2267-2273 — needs objname — oname (the object personal name; no Item field)
    SKIP: sp_lev.c 2392-2421 — needs achievement — the achievement prize record
    SKIP: sp_lev.c 2426-2427 — needs lamp-state — begin_burn (the lit= flag)
    SKIP: sp_lev.c 2429-2438 — needs buried-obj — bury_an_obj (the buried= flag)
    """
    world = des.world
    lev = world.lev
    named = o.name is not None

    x, y = get_location_coord(des.map, DRY, o.coord, des.frame, des.rng)

    c = o.class_
    if not c:
        otmp = mkobj_at(world, des.rng, RANDOM_CLASS, (x, y), lev, not named)
    elif o.id != -1:
        otmp = mksobj_at(world, des.rng, o.id, (x, y), lev, True, not named)
    else:
        oclass = def_char_to_objclass(c)
        if oclass == MAXOCLASSES:
            raise ValueError(f"create_object:  unexpected object class '{c}'")
        if oclass == int(ObjClass.COIN):
            otmp = mkgold(world, des.rng, 0, (x, y), lev)
        else:
            otmp = mkobj_at(world, des.rng, oclass, (x, y), lev, not named)

    if o.spe != -127:  # C: 2231 -- "not RANDOM"
        otmp.spe = o.spe

    if o.curse_state == 1:
        bless(otmp)
    elif o.curse_state == 2:
        unbless(otmp)
        uncurse(otmp)
    elif o.curse_state == 3:
        curse(otmp)
    elif o.curse_state == 4:
        uncurse(otmp)
    elif o.curse_state == 5:
        blessorcurse(des.rng, otmp, 1)
    elif o.curse_state == 6:
        unbless(otmp)

    if o.corpsenm != NON_PM:  # C: 2259-2264
        if o.corpsenm == NON_PM - 1:
            set_corpsenm(world, otmp, rndmonnum(world, des.rng))
        else:
            set_corpsenm(world, otmp, o.corpsenm)

    if named:
        pass  # C: 2267-2273 oname (named above)

    if o.eroded:
        if o.eroded < 0:
            otmp.oerodeproof = True
        else:
            otmp.oeroded = o.eroded % 4
            otmp.oeroded2 = (o.eroded >> 2) % 4
    else:
        otmp.oeroded = otmp.oeroded2 = 0
        otmp.oerodeproof = False
    if o.recharged:
        otmp.recharged = o.recharged % 8
    if o.locked is not None:  # C: 2287-2292
        otmp.olocked = bool(o.locked)
    elif o.broken:
        otmp.broken = True
        otmp.olocked = False
    if o.trapped is not None:  # C: 2293-2294
        otmp.otrapped = bool(o.trapped)
    # C: 2295-2296 -- otmp->tknown: the port's Item has no such field
    # (core.detect's walking note names the same gap)
    otmp.greased = bool(o.greased)

    if o.quan > 0 and OBJECTS[otmp.otyp].merge:  # C: 2299-2302
        otmp.quan = o.quan
        otmp.owt = weight(world, otmp)

    if (o.containment & SP_OBJ_CONTENT) or des.invent_carrying_monster is not None:
        if not des.container_stack:
            if des.invent_carrying_monster is not None:
                # C: 2317-2323 -- remove_object + mpickobj; the saddle
                # arm is not ported (no saddles in the port)
                addinv(world, des.invent_carrying_monster.id, otmp)
        else:
            cobj = des.container_stack[-1]
            if cobj is not None:
                otmp = add_to_container(world, cobj, otmp)
            else:
                delobj(world, otmp.id)  # C: 2332-2339 obfree
                return None

    if o.containment & SP_OBJ_CONTAINER:  # C: 2344-2351
        delete_contents(world, otmp)
        if len(des.container_stack) < MAX_CONTAINMENT:
            des.container_stack.append(otmp)
        else:
            raise ValueError("create_object: too deeply nested containers.")

    if o.achievement:
        pass  # C: 2392-2421 the prize record (named above)
    if o.id == int(O.STATUE):
        pass  # C: 2357-2390 the Medusa statue case (named above)

    if not (o.containment & SP_OBJ_CONTENT):
        stackobj(world, otmp)
        if o.lit:
            pass  # C: 2426-2427 begin_burn (named above)
        if o.buried:
            pass  # C: 2429-2438 bury_an_obj (named above)
    return otmp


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
    (count_level_features, level_finalize_topology, fill_special_room);
    the rest are the phase-6 loader's rows (link_doors_rooms /
    remove_boundary_syms / ensure_way_out / map_cleanup /
    wallification / flip_level_rnd / solidify_map / fixup_special /
    premap_detect).  The fill_special_room tail landed with PLAN-SPLEV
    row 5 (the Gnomish Mines town): C runs it for EVERY level -- its
    makelevel tail (mklev.c 1417-1421, "regardless of whether this is a
    special level, proto level, or ordinary level") and lspo_finalize_level's own loop (6067-6069) -- so the end-of-level shop stocking the town programs create is what stocks it.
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
    # C: 6067-6069 -- fill_special_room(&svr.rooms[i]): the
    # end-of-level stocking loop (PLAN-SPLEV row 5).  C's makelevel
    # tail (mklev.c 1417-1421) runs the SAME loop after load_special;
    # the port's makelevel carries it for ordinary levels
    # (core.mklev.makelevel step 9), this is the proto-level half.
    from .mkroom import fill_special_room

    traps = [t for t in des.world.traps.values() if t.lev == des.world.lev]
    for room in list(des.map.rooms):
        fill_special_room(des.world, des.rng, des.map, traps, room, des.world.lev)
    # C: 6071-6072 -- makemap_prepost(FALSE) / iflags.lua_testing (the
    # test harness's save/restore; named skip above)
