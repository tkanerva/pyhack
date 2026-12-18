"""The special-level coder: the `des` API, no rooms (PLAN-SPLEV phase 3).

Port of the "no rooms" half of ``src/sp_lev.c``'s ``lspo_*`` table --
the methods a level program may call WITHOUT ``des.room`` /
``des.corridor`` (those are phase 4).  C's ``gc.coder`` (struct
sp_coder, sp_lev.h 87-98) and the ``lev_init`` parameter set
(sp_lev.h 112-123) become the ``Des`` dataclass; the Lua stack
argument shapes (``des.trap("hole", 3, 4)`` / ``des.trap({type=...,
x=..., y=...})``) collapse into Python keyword arguments -- the
documented port convention (PLAN-SPLEV.md §3.1: "every des method
takes plain Python values", never a Lua table).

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
  - lspo_door's no-coord arm (the room-wall door, create_door 1713-
    1806 + search_door 2492-2541) is phase 4 -- raises here;
  - lspo_stair / lspo_ladder (l_create_stairway 4157-4230) are phase
    4 -- raise here;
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
    get_location_coord,
    level_frame,
    mapfrag_error,
    mapfrag_fromstr,
    mapfrag_get,
    mapfrag_match,
    sp_coord_pack,
    sp_coord_pack_random,
)
from .mklev import count_level_features, set_levltyp, set_levltyp_lit, wallify_map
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
    DoorMask,
    ExclusionZone,
    LevRegion,
    Map,
    NO_ROOM,
    TerrainType,
    Trap,
    TrapType,
    World,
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
    coord=).  The "random" state draws rnddoor (1148-1153: the 5-state
    roll).  C's no-coord arm (the room-wall door, create_door 1713-
    1806 + search_door 2492-2541) is phase 4 and raises here.

    The write is C's sel_set_door (4657-4672): the DOOR / SDOOR
    terrain (the D_SECRET bit picks SDOOR), the doormask, and the
    orientation (C's set_door_orientation -- the port reads the
    neighbours' wall / horizontal, the same walk).
    """
    state = _table_option(params, "state", "random", _DOOR_STATES)
    x, y = _xy_or_coord(params)
    if x == -1 and y == -1:
        raise NotImplementedError(
            "des.door without coordinates needs create_door "
            "(C: src/sp_lev.c 1713-1806 + search_door 2492-2541; phase 4)"
        )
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
# stair / ladder (lspo_stair 4232-4236, lspo_ladder 4241-4245)
# ------------------------------------------------------------


def stair(des: Des, **params: Any) -> None:
    """C: lspo_stair (4232-4236 -> l_create_stairway 4157-4230).

    SKIP: sp_lev.c 4157-4230 — needs create-stairway — l_create_stairway (des.stair / des.ladder; the stairway_add + the level-flag readers consume it)
    """
    raise NotImplementedError(
        "des.stair needs l_create_stairway (C: src/sp_lev.c "
        "4157-4230; phase 4, PLAN-SPLEV.md §5)"
    )


def ladder(des: Des, **params: Any) -> None:
    """C: lspo_ladder (4241-4245 -> l_create_stairway).  See stair().

    SKIP: sp_lev.c 4157-4230 — needs create-stairway — l_create_stairway (the ladder arm of des.stair)
    """
    raise NotImplementedError(
        "des.ladder needs l_create_stairway (C: src/sp_lev.c "
        "4157-4230; phase 4, PLAN-SPLEV.md §5)"
    )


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
