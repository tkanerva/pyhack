"""Core value types: map, entities, items, traps, and shared enums.

Everything in this module is plain data.  There is no I/O and no
gameplay logic here -- behaviour lives in core.rules, core.step and the
system modules (traps, zap, potions, spells, vision).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum, IntFlag, auto
from typing import TYPE_CHECKING, Callable, Dict, List, Optional, Tuple

from .glyph import GLYPH_UNEXPLORED
from .o_init import ObjTables
from .mondata import MonState
from .monst_defs import A_NEUTRAL, MapAppearance, NON_PM
from .role import RACE_HUMAN, ROLE_WIZARD, RoleState
from .rnd import Rng

if TYPE_CHECKING:  # annotation only -- no runtime import cycle
    from .light import LightSource
    from .monst import PerMonst
    from .options import OptionsState
    from .region import Region
    from .objects import Prop
    from .occupation import Occupation
    from .selection import Selection
    from .vision import HeroVision
    from .weapon import Skills

Pos = Tuple[int, int]


class TimerKind(IntEnum):
    """C: enum timer_type (include/timeout.h 12-18)."""

    NONE = 0
    LEVEL = 1
    GLOBAL = 2
    OBJECT = 3
    MONSTER = 4


class TimerFunc(IntEnum):
    """C: enum timeout_types (include/timeout.h 37-49), in C order."""

    ROT_ORGANIC = 0
    ROT_CORPSE = 1
    REVIVE_MON = 2
    ZOMBIFY_MON = 3
    BURN_OBJECT = 4
    HATCH_EGG = 5
    FIG_TRANSFORM = 6
    SHRINK_GLOB = 7
    MELT_ICE_AWAY = 8


@dataclass
class Timer:
    """One timer element; ``when`` is the absolute world turn (C timeout).

    Object and monster arguments are entity ids, not C pointers.  A level
    timer carries ``pos`` and ``lev``; the other kinds carry ``arg``.  C's
    needs_fixup pointer patching has no Python counterpart.
    """

    when: int
    tid: int
    kind: TimerKind
    func: TimerFunc
    arg: Optional[str] = None
    pos: Optional[Pos] = None
    lev: int = 1


# ============================================================
# Enums (single home for all of them -- previously duplicated across
# contracts.py, trap.py and zap.py)
# ============================================================


class TrapType(Enum):
    PIT = auto()
    SPIKED_PIT = auto()
    TRAPDOOR = auto()
    ARROW_TRAP = auto()
    DART_TRAP = auto()
    FIRE_TRAP = auto()
    SLEEPING_GAS = auto()
    TELEPORTATION = auto()
    ANTI_MAGIC = auto()
    WEB = auto()
    ROLLING_BOULDER = auto()
    MAGIC_PORTAL = auto()
    LEVEL_TELEPORTER = auto()
    # C: POLY_TRAP (trap.h 81) -- the polymorph trap.  Appended (auto()),
    # so no existing value shifts; the polymorph wave's phase-D caller
    # (PLAN-POLYMORPH.md §4 item 6, trap.c#trapeffect_poly_trap).
    POLY_TRAP = auto()
    # C: the sp_lev trap_names[] table's remaining types (trap.h 54-79),
    # appended with auto() so no existing value shifts.  The members make
    # the types REPRESENTABLE for core.des's des.trap by name; the
    # trigger arms (monmove's traparm / traps' TRAP_EFFECTS) stay
    # unported until their own waves (the ledger rows name them).
    ROCKTRAP = auto()  # C: ROCKTRAP -- the falling rock
    SQKY_BOARD = auto()  # C: SQKY_BOARD -- the squeaking board
    BEAR_TRAP = auto()  # C: BEAR_TRAP
    LANDMINE = auto()  # C: LANDMINE
    RUST_TRAP = auto()  # C: RUST_TRAP
    HOLE = auto()  # C: HOLE -- the infloor hole
    STATUE_TRAP = auto()  # C: STATUE_TRAP
    MAGIC_TRAP = auto()  # C: MAGIC_TRAP
    VIBRATING_SQUARE = auto()  # C: VIBRATING_SQUARE
    # C has no TT_STAIRS: stairs are STAIRS TERRAIN (Tile.typ +
    # Tile.stair_dir, PLAN-STAIRS.md decision 1) -- the old
    # STAIRS_DOWN / STAIRS_UP placeholders were the last two members
    # and are removed by the stairs port (no value shift).


class DamageType(Enum):
    MELEE = auto()  # new: plain physical damage (resisted by nobody)
    MAGIC_MISSILE = auto()
    FIRE = auto()
    COLD = auto()
    SLEEP = auto()
    DEATH = auto()
    LIGHTNING = auto()
    POISON = auto()
    ACID = auto()
    CANCELLATION = auto()
    STARVING = (
        auto()
    )  # new: C done(STARVING) / done(CHOKING) killers ("starvation" / "Choked on ..."); DeathEvent.by keeps them distinct


class ObjectType(Enum):
    WAND = auto()
    SCROLL = auto()
    POTION = auto()
    WEAPON = auto()
    ARMOR = auto()
    TOOL = auto()
    FOOD = auto()
    CORPSE = auto()
    EGG = auto()
    STATUE = auto()
    RING = auto()
    AMULET = auto()
    GEM = auto()
    BOULDER = auto()
    BOOK = auto()
    # a pile of gold (added with the object genesis: mkobj.mkgold makes
    # them by the hundred, and a coin pile is the one class the demo kit
    # never had)
    COIN = auto()


class WandType(Enum):
    STRIKING = auto()
    CANCELLATION = auto()
    TELEPORTATION = auto()
    MAKE_INVISIBLE = auto()
    POLYMORPH = auto()
    SLEEP = auto()
    SLOW_MONSTER = auto()
    SPEED_MONSTER = auto()
    UNDEAD_TURNING = auto()
    OPENING = auto()
    LOCKING = auto()
    PROBING = auto()
    FIRE = auto()
    COLD = auto()
    LIGHTNING = auto()
    DEATH = auto()
    DIGGING = auto()
    NOTHING = auto()


class PotionType(Enum):
    HEALING = auto()
    CONFUSION = auto()
    POLYMORPH = auto()
    SLEEPING_SICKNESS = auto()
    CANCELLATION = auto()
    INCREASE_AC = auto()
    # C: POT_OBJECT_DETECTION -- the potion of seeing (quaffed: dopotion
    # -> peffects's 1371-1375 arm -> peffect_object_detection,
    # potion.c 954-961; also read by SPE_DETECT_TREASURE's arm).  The
    # port's quaff dispatches it through core.detect.object_detect
    # (the all-class NULL-detector path, detect.c 602-789).
    SEEING = auto()


class ScrollType(Enum):
    """C: the SCR_* scroll types (objects.h).  All 22 types a non-MAIL
    build knows.  `read_scroll()` (core.scrolls) dispatches 16 of them --
    blank paper, enchant weapon, enchant armor, destroy armor, remove
    curse, confuse monster, scare monster, teleportation, light, create
    monster, fire, earth, punishment, charging, taming and identify; the
    remaining six (genocide, gold detection, food detection, magic
    mapping, amnesia, stinking cloud) raise NotImplementedError until
    their machinery is ported (the core.scrolls docstring says which).
    core.objects's table includes the mail scroll (SCR_MAIL, 364);
    the mail path is unported, so it has no ScrollType member."""

    ENCHANT_ARMOR = auto()
    DESTROY_ARMOR = auto()
    CONFUSE_MONSTER = auto()
    SCARE_MONSTER = auto()
    REMOVE_CURSE = auto()
    ENCHANT_WEAPON = auto()
    CREATE_MONSTER = auto()
    TAMING = auto()
    GENOCIDE = auto()
    LIGHT = auto()
    TELEPORTATION = auto()
    GOLD_DETECTION = auto()
    FOOD_DETECTION = auto()
    IDENTIFY = auto()
    MAGIC_MAPPING = auto()
    AMNESIA = auto()
    FIRE = auto()
    EARTH = auto()
    PUNISHMENT = auto()
    CHARGING = auto()
    STINKING_CLOUD = auto()
    BLANK_PAPER = auto()


class SpellType(Enum):
    MAGIC_MISSILE = auto()
    FIREBALL = auto()
    CONE_OF_COLD = auto()
    LIGHTNING = auto()
    SLEEP = auto()
    DEATH = auto()
    POLYMORPH = auto()
    CANCELLATION = auto()
    TELEPORT = auto()
    HEALING = auto()
    PROTECTION = auto()  # C: SPE_PROTECTION (spell.c 1103-1177)
    CHAIN_LIGHTNING = auto()  # C: SPE_CHAIN_LIGHTNING (spell.c 951-1100)


@dataclass
class SpellMem:
    """One memorised spell (C: struct spell, spell.h -- the
    svs.spl_book[] entry a spellbook's study_book fills).

    ``sp_id`` is the spell's cast axis (the port's SpellType); C's
    sp_id IS the spellbook otyp, which the port stores separately as
    ``sp_otyp`` (the menu's spell_skilltype / spellname lookups and
    the learn lines read it).  ``sp_lev`` is the spell's level as the
    book row carries it (C: sp_lev, objects[booktype].oc_level -- read
    by docast's Pw cost).  ``known`` is the know-state (C: sp_know,
    written by incrnknow / decrnknow): KEEN (20000) is full
    retention, 0 is forgotten; a fresh book study leaves it at
    KEEN + 1 (C's incrnknow(i, 1)), the hero-initialisation writers at
    KEEN + 0."""

    sp_id: "SpellType"
    sp_lev: int = 1
    sp_otyp: int = 0
    known: int = 0


class HungerState(IntEnum):
    """C: the hunger_state_types enum (include/hack.h, values kept
    exactly) -- the hero's hunger state `u.uhs`, computed by the
    thresholds in core.hunger.newuhs (src/eat.c) and shown on the
    status line (the HU_STAT texts, C botl.c)."""

    SATIATED = 0
    NOT_HUNGRY = 1
    HUNGRY = 2
    WEAK = 3
    FAINTING = 4
    FAINTED = 5
    STARVED = 6


class ZapEffect(Enum):
    """C: the shared zap effect ids -- the registry keys of the zap
    port (core.zap.ZAP_EFFECTS).

    In C NetHack, wands and spells share their effect code through one
    intermediate object: spelleffects() (src/spell.c) builds a temporary
    "pseudo" spellbook object (mksobj(spellid), quan 20 so useup() leaves
    it alone) and hands it to the SAME weffects() (src/zap.c) that dozap()
    uses for wands; weffects() then dispatches on the object type --
    bhitm()'s switch (WAN_STRIKING falls through into SPE_FORCE_BOLT: the
    wand of striking and the force bolt spell run ONE code path) and the
    dobuzz()/zhitm() damage switch for the ray wands and the zap spells.

    pyhack keeps that structure without the pseudo-object trick: this
    enum is the key space (C's zno / ZT_* damage types + the bhitm otyp
    cases) both WandType and SpellType map into, and core.zap.ZAP_EFFECTS
    maps each key to the one effect function wands and spells both call.
    The unported C zaps (opening, locking, probing, slow, speed, make
    invisible, light, ...) are absent by design: each lands with the
    machinery it needs (doors, monster speed, invisibility, ...).
    """

    FIRE = auto()  # C: ZT_FIRE (WAN_FIRE; no C spell -- fireball is area)
    COLD = auto()  # C: ZT_COLD (WAN_COLD + SPE_CONE_OF_COLD)
    LIGHTNING = auto()  # C: ZT_LIGHTNING (WAN_LIGHTNING + the 3.x lightning spell)
    MAGIC = auto()  # C: ZT_MAGIC_MISSILE (SPE_MAGIC_MISSILE + WAN_MAGIC_MISSILE)
    STRIKING = auto()  # C: bhitm WAN_STRIKING -> SPE_FORCE_BOLT (zap_punch, d(2,12))
    SLEEP = auto()  # C: ZT_SLEEP (WAN_SLEEP + SPE_SLEEP)
    DEATH = auto()  # C: ZT_DEATH (WAN_DEATH + SPE_FINGER_OF_DEATH)
    # C overloads ZT_DEATH with the black dragon's disintegration blast
    # (`abs(type) != ZT_BREATH(ZT_DEATH)` inside zhitm/zhitu); the effect
    # functions carry no beam type, so the split is its own key
    # (PLAN-BREATH.md decision 3).  dobuzz picks DEATH / DISINTEGRATE
    # from the beam type (phase B); no wand or spell reaches this key.
    DISINTEGRATE = auto()  # C: ZT_DEATH on a BREATH type (AD_DISN)
    POISON_GAS = auto()  # C: ZT_POISON_GAS (breath only; C leaves no gas cloud)
    ACID = auto()  # C: ZT_ACID (breath only; no C wand or spell)
    POLYMORPH = auto()  # C: bhitm WAN_POLYMORPH + SPE_POLYMORPH
    CANCELLATION = auto()  # C: bhitm WAN_CANCELLATION + SPE_CANCELLATION
    TELEPORT = auto()  # C: bhitm WAN_TELEPORTATION + SPE_TELEPORT_AWAY
    UNDEAD_TURNING = auto()  # C: bhitm WAN_UNDEAD_TURNING + SPE_TURN_UNDEAD


class Direction(Enum):
    N = (0, -1)
    S = (0, 1)
    E = (1, 0)
    W = (-1, 0)
    NE = (1, -1)
    NW = (-1, -1)
    SE = (1, 1)
    SW = (-1, 1)

    @property
    def delta(self) -> Pos:
        return self.value


# ============================================================
# The makemon() / goodpos() flag space (C: include/hack.h)
# ============================================================
#
# C keeps the MM_* flags that steer makemon() and the GP_* flags that
# steer goodpos() in ONE `mmflags_nht` bit space (hack.h) -- makemon
# simply passes a few of its own bits straight through.  The space is
# part of the model here too: core.makemon and core.place both read it,
# and neither owns it.  The C names are kept as module aliases so a call
# site reads like the C it came from.


class MmFlags(IntFlag):
    """Monster-creation / placement flags (C: the MM_* and GP_* bits)."""

    NO_MINVENT = 0x00000001  # suppress minvent when creating
    NOWAIT = 0x00000002  # don't set STRAT_WAITMASK flags
    NOCOUNTBIRTH = 0x00000004  # don't incr the born count (revival)
    IGNOREWATER = 0x00000008  # ignore water when positioning
    ADJACENTOK = 0x00000010  # an adjacent square is good enough
    ANGRY = 0x00000020  # created angry
    NONAME = 0x00000040  # not christened
    EGD = 0x00000080  # add egd structure
    EPRI = 0x00000100  # add epri structure
    ESHK = 0x00000200  # add eshk structure
    EMIN = 0x00000400  # add emin structure
    EDOG = 0x00000800  # add edog structure
    ASLEEP = 0x00001000  # generated asleep
    NOGRP = 0x00002000  # suppress monster groups
    NOTAIL = 0x00004000  # a long worm gets no tail
    MALE = 0x00008000  # male variation
    FEMALE = 0x00010000  # female variation
    NOMSG = 0x00020000  # no appear message
    NOEXCLAM = 0x00040000  # sedate "appears." message
    IGNORELAVA = 0x00080000  # ignore lava when positioning
    MINVIS = 0x00100000  # invisible (wizard mode)
    ALLOW_XY = 0x00200000  # GP_: enexto() may answer <x,y> itself
    ALLOW_U = 0x00400000  # GP_: don't reject the hero's square
    CHECKSCARY = 0x00800000  # GP_: check onscary()
    AVOID_MONPOS = 0x01000000  # GP_: never share a square with a monster


NO_MM_FLAGS = MmFlags(0)

MM_NOWAIT = MmFlags.NOWAIT
MM_NOCOUNTBIRTH = MmFlags.NOCOUNTBIRTH
MM_IGNOREWATER = MmFlags.IGNOREWATER
MM_ADJACENTOK = MmFlags.ADJACENTOK
MM_ANGRY = MmFlags.ANGRY
MM_ASLEEP = MmFlags.ASLEEP
MM_NOGRP = MmFlags.NOGRP
MM_NOTAIL = MmFlags.NOTAIL
MM_MALE = MmFlags.MALE
MM_FEMALE = MmFlags.FEMALE
MM_NOMSG = MmFlags.NOMSG
MM_EMIN = MmFlags.EMIN
MM_IGNORELAVA = MmFlags.IGNORELAVA

NO_MINVENT = MmFlags.NO_MINVENT

# the goodpos() half (C: the GP_* bits)
GP_ALLOW_XY = MmFlags.ALLOW_XY
GP_ALLOW_U = MmFlags.ALLOW_U
GP_CHECKSCARY = MmFlags.CHECKSCARY
GP_AVOID_MONPOS = MmFlags.AVOID_MONPOS


# ============================================================
# Map (C: levl[][] of struct rm, rm.h)
# ============================================================
#
# The dungeon is a rectangular grid of Tile -- one per level location,
# the port of C's levl[x][y] (struct rm).  pyhack keeps the row-major
# indexing it has always used (tiles[y][x], y = row), exactly like the
# (y,x) convention C's vision code works in.
#
# TerrainType keeps the C levl_typ_types VALUES, not auto numbers: the
# IS_* predicates below are range comparisons, just like the C macros,
# and must stay in the same order.
#
# Level *generation* is still the small demo generator (core/worldgen);
# the full mklev.c (rooms + corridors + doors + furniture) will later
# be ported onto this same grid.  Until then the demo level is: STONE
# boundary ring, ROOM floor, a few scattered STONE obstacles.


class TerrainType(IntEnum):
    """Level location types (C: levl_typ_types, rm.h)."""

    STONE = 0
    VWALL = 1
    HWALL = 2
    TLCORNER = 3
    TRCORNER = 4
    BLCORNER = 5
    BRCORNER = 6
    CROSSWALL = 7
    TUWALL = 8
    TDWALL = 9
    TLWALL = 10
    TRWALL = 11
    DBWALL = 12
    TREE = 13
    SDOOR = 14
    SCORR = 15
    POOL = 16
    MOAT = 17
    WATER = 18
    DRAWBRIDGE_UP = 19
    LAVAPOOL = 20
    LAVAWALL = 21
    IRONBARS = 22
    DOOR = 23
    CORR = 24
    ROOM = 25
    STAIRS = 26
    LADDER = 27
    FOUNTAIN = 28
    THRONE = 29
    SINK = 30
    GRAVE = 31
    ALTAR = 32
    ICE = 33
    DRAWBRIDGE_DOWN = 34
    AIR = 35
    CLOUD = 36
    # C: rm.h 94 -- the first type PAST the real ones: match_maptyps()
    # (core.selection) reads "typ < MAX_TYPE" as "a concrete terrain" and
    # anything above it (MAX_TYPE itself / INVALID_TYPE) as the
    # transparency wildcard.
    MAX_TYPE = 37
    # C: rm.h 96 -- "for special levels": the match_maptyps() wildcard
    # that matches any wall-or-stone square (des.map's `w` character).
    MATCH_WALL = 38
    # C: rm.h 109 -- the failed lookup value (splev_chr2typ's answer for
    # an unknown map character; also one of TYP_CANNOT_MATCH's two).
    INVALID_TYPE = 127
    # C also has the xFLOOR..xSEA status-feedback indices (39..46) --
    # not tile types; they come with the status-line work that needs
    # them.


class DoorMask(IntFlag):
    """Door state bits (C: rm.flags doormask overloads, rm.h)."""

    BROKEN = 0x1  # D_BROKEN
    ISOPEN = 0x2  # D_ISOPEN
    CLOSED = 0x4  # D_CLOSED
    LOCKED = 0x8  # D_LOCKED
    TRAPPED = 0x10  # D_TRAPPED
    # C: rm.h 240 -- D_SECRET (0x20), "only used by sp_lev.c, NOT in
    # rm-struct": the sel_set_door() input bit that turns the square
    # into an SDOOR (the port keeps it on the same mask value C passes
    # around, then strips it before the tile write).
    SECRET = 0x20  # D_SECRET


# C: rm.h 301-302 -- the wall_info property bits (the rm.h 176-215 wall
# flags table's diggable / passwall half).  Written by core.des's
# wall_property / non_diggable / non_passwall / solidify_map.
W_NONDIGGABLE = 0x08
W_NONPASSWALL = 0x10


# C: rm.h 282-286 -- the drawbridge directions (the DB_* values are the
# low bits of levl[x][y].drawbridgemask; DB_DIR is the direction mask).
DB_NORTH = 0
DB_SOUTH = 1
DB_EAST = 2
DB_WEST = 3
DB_DIR = 3

# C: rm.h 291-295 -- what is UNDER a drawbridge (the DB_UNDER mask).
DB_MOAT = 0
DB_LAVA = 4
DB_ICE = 8
DB_FLOOR = 16
DB_UNDER = 28


# C: dungeon.h 35-44 -- the level_region_types enum (the levregion /
# exclusion zone types).
class LevelRegionType(IntEnum):
    LR_DOWNSTAIR = 0
    LR_UPSTAIR = 1
    LR_PORTAL = 2
    LR_BRANCH = 3
    LR_TELE = 4
    LR_UPTELE = 5
    LR_DOWNTELE = 6
    LR_MONGEN = 7


@dataclass
class ExclusionZone:
    """C: struct exclusion_zone (dungeon.h 53-59) -- a teleportation
    (or other) exclusion rectangle on the level.  Written by
    core.des.exclusion; the readers (the teleport / makemon position
    searches) come with the phase-6 loader."""

    zonetype: int
    lx: int
    ly: int
    hx: int
    hy: int


@dataclass
class LevRegion:
    """C: lev_region (sp_lev.c's lregion parameter set; the gn.lregions
    array) -- one stair/portal/branch/teleport region description.
    Written by core.des.levregion / core.des.teleport_region; consumed
    by the phase-6 post passes (fixup_special)."""

    inarea: Tuple[int, int, int, int]
    delarea: Tuple[int, int, int, int]
    rtype: int
    padding: int = 0
    rname: Optional[str] = None
    in_islev: bool = False
    del_islev: bool = False


def is_wall(typ: TerrainType) -> bool:
    """C: IS_WALL -- a wall type (VWALL..DBWALL), stone excluded."""
    return typ != TerrainType.STONE and typ <= TerrainType.DBWALL


def is_stwall(typ: TerrainType) -> bool:
    """C: IS_STWALL -- stone or a wall type (STONE..DBWALL)."""
    return typ <= TerrainType.DBWALL


def is_obstructed(typ: TerrainType) -> bool:
    """C: IS_OBSTRUCTED -- absolutely non-accessible terrain
    (STONE..SCORR)."""
    return typ < TerrainType.POOL


def is_door(typ: TerrainType) -> bool:
    """C: IS_DOOR."""
    return typ == TerrainType.DOOR


def is_room(typ: TerrainType) -> bool:
    """C: IS_ROOM -- ROOM, STAIRS, furniture ... (everything from ROOM
    up; a DOOR or a CORR is *not* a room square)."""
    return typ >= TerrainType.ROOM


def space_pos(typ: TerrainType) -> bool:
    """C: SPACE_POS -- a square a monster can be placed on (everything
    strictly above DOOR: ROOM, CORR, ICE, ...)."""
    return typ > TerrainType.DOOR


def is_furniture(typ: TerrainType) -> bool:
    """C: IS_FURNITURE -- STAIRS..ALTAR (fountain, throne, sink, grave,
    altar)."""
    return TerrainType.STAIRS <= typ <= TerrainType.ALTAR


def is_throne(typ: TerrainType) -> bool:
    """C: IS_THRONE."""
    return typ == TerrainType.THRONE


def is_sdoor(typ: TerrainType) -> bool:
    """C: IS_SDOOR.  A secret door is part of the wall (IS_OBSTRUCTED),
    so it is never a position you can stand on."""
    return typ == TerrainType.SDOOR


def is_tree(typ: TerrainType) -> bool:
    """C: IS_TREE -- trees (and stone on arboreal levels; STUB: no
    arboreal levels yet)."""
    return typ == TerrainType.TREE


def accessible(typ: TerrainType) -> bool:
    """C: ACCESSIBLE -- a good position (DOOR and up)."""
    return typ >= TerrainType.DOOR


def is_pool(typ: TerrainType) -> bool:
    """C: IS_POOL."""
    return TerrainType.POOL <= typ <= TerrainType.DRAWBRIDGE_UP


def is_lava(typ: TerrainType) -> bool:
    """C: IS_LAVA -- a lava pool (LAVAPOOL is *not* a pool: C's IS_POOL
    stops at DRAWBRIDGE_UP, which is why the two are separate tests)."""
    return typ in (TerrainType.LAVAPOOL, TerrainType.LAVAWALL)


def is_ice(typ: TerrainType, drawbridgemask: int = 0) -> bool:
    """C: is_ice (src/dbridge.c 86-97) -- the square is ice: the ICE
    terrain, or a raised drawbridge whose ``drawbridgemask`` carries
    DB_ICE under the bridge.  The second argument is the tile's
    drawbridgemask (C reads levl[x][y]); a plain ICE query omits it."""
    if typ == TerrainType.ICE:
        return True
    return typ == TerrainType.DRAWBRIDGE_UP and (drawbridgemask & DB_UNDER) == DB_ICE


# C: rm.h -- the levl[x][y].ladder mask of a STAIRS tile: which way
# the staircase goes.  A STAIRS tile with stair_dir == 0 is a bug;
# worldgen always sets it (PLAN-STAIRS.md decision 1).
STAIR_UP = 1  # C: LA_UP
STAIR_DOWN = 2  # C: LA_DOWN


# ============================================================
# Rooms (C: include/mkroom.h)
# ============================================================
#
# A level keeps its room records next to its tiles (Map.rooms, C:
# svr.rooms[]), because the rooms are part of the level: they are
# parked with the Map in World.levels when the hero leaves
# (PLAN-STAIRS.md decision 3).  Tile.roomno is the back-pointer (C:
# the 6-bit rm.roomno bitfield), and the three magic values below are
# the C NO_ROOM / SHARED / ROOMOFFSET exactly as mkroom.h spells them.

NO_ROOM = 0  # C: NO_ROOM -- no room owns this square
SHARED = 1  # C: SHARED -- a boundary square two rooms share
ROOMOFFSET = 3  # roomno - ROOMOFFSET == the Map.rooms[] index

MAXNROFROOMS = 40  # C: global.h
MAX_SUBROOMS = 24  # C: global.h


# ============================================================
# The dungeon topology (C: include/dungeon.h)
# ============================================================
#
# The dungeon / level flag bits of dungeon.h 46-51 (the dat/dungeon.lua
# "flags" strings, read by get_dgn_flags, dungeon.c 743-778) and the
# D_ALIGN_* alignment codes (dungeon.h 130-136, get_dgn_align 780-794).
# The topology itself (DUNGEONS, init_dungeons, the predicates) lives in
# core.dungeon / core.dungeon_data (PLAN-SPLEV phase 8).

TOWN = 1  # C: TOWN (dungeon.h 46) -- a town level (minetn)
HELLISH = 2  # C: HELLISH (dungeon.h 47)
MAZELIKE = 4  # C: MAZELIKE (dungeon.h 48)
ROGUELIKE = 8  # C: ROGUELIKE (dungeon.h 49)
UNCONNECTED = 16  # C: UNCONNECTED (dungeon.h 50)

D_ALIGN_NONE = 0  # C: D_ALIGN_NONE (dungeon.h 130)
D_ALIGN_LAWFUL = 1  # C: D_ALIGN_LAWFUL (dungeon.h 131)
D_ALIGN_NEUTRAL = 2  # C: D_ALIGN_NEUTRAL (dungeon.h 132)
D_ALIGN_CHAOTIC = 3  # C: D_ALIGN_CHAOTIC (dungeon.h 133)

# C: MAXLEVEL (dungeon.h 33) -- the highest dlevel a dungeon may reach.
MAXLEVEL = 30


class RoomType(IntEnum):
    """Room types (C: mkroom.h roomtype_types, values kept exactly).

    SHOPBASE is the first shop type; the individual shop types
    (ARMORSHOP .. CANDLESHOP) only matter to the shop work (shk.c /
    shknam.c), which is not ported -- the demo generator never makes
    one (core.mkroom.do_mkroom is a STUB there).
    """

    OROOM = 0  # ordinary room
    THEMEROOM = 1  # like OROOM, but never converted to a special room
    COURT = 2  # contains a throne
    SWAMP = 3  # contains pools
    VAULT = 4  # detached room, usually reached by teleport
    BEEHIVE = 5  # killer bees and royal jelly
    MORGUE = 6  # corpses, undead, graves
    BARRACKS = 7  # soldiers and their gear
    ZOO = 8  # floor covered with treasure and monsters
    DELPHI = 9  # the Oracle and peripherals
    TEMPLE = 10  # a shrine (altar attended by a priest[ess])
    LEPREHALL = 11  # leprechaun hall
    COCKNEST = 12  # cockatrice nest
    ANTHOLE = 13  # ants
    SHOPBASE = 14  # everything from here up is a shop
    ARMORSHOP = 15
    SCROLLSHOP = 16
    POTIONSHOP = 17
    WEAPONSHOP = 18
    FOODSHOP = 19
    RINGSHOP = 20
    WANDSHOP = 21
    TOOLSHOP = 22
    BOOKSHOP = 23
    FODDERSHOP = 24
    CANDLESHOP = 25


# C: mkroom.h -- the two special arguments of search_special().
ANY_TYPE = -1
ANY_SHOP = -2

# C: mkroom.h -- the needfill values (struct mkroom.needfill).
FILL_NONE = 0  # do not fill this room with anything
FILL_NORMAL = 1  # fill it normally (see fill_special_room / fill_ordinary_room)


@dataclass(eq=False)
class Room:
    """One room record (C: struct mkroom, mkroom.h).

    Identity comparison only (``eq=False``): a room is a mutable piece
    of level state and Map.room_of() / Map.rooms.index() must find
    *this* room, not the first one with the same geometry.

    Geometry is inclusive: the room's *floor* runs lx..hx by ly..hy;
    the wall ring sits one square outside it (C: do_room_or_subroom).

    Deviations from the C struct, documented not accidental:

    - ``doors`` is a list of positions instead of C's
      ``doorct``/``fdoor`` slice of one level-wide ``svd.doors[]``
      array.  C shifts that array on every insertion to keep each
      room's slice contiguous; a per-room list is the same
      information without the shifting.  ``doorct`` and ``fdoor``
      remain available as read-only readings of it.
    - ``sbrooms`` holds *indices* into ``Map.subrooms`` instead of
      pointers (the pyhack rule: no object graphs inside the World).
    - ``needfill`` (mkroom.h) is carried, per PLAN-SPECIAL-ROOMS.md
      phase 2: ``mkzoo`` (and later the shop and the vault) set
      FILL_NORMAL so ``fill_special_room`` stocks the room at the end
      of makelevel; the temple sets none (C's mktemple stocks inline,
      so fill_special_room only carries its flag).  do_room_or_subroom
      resets it, because a room object is re-used on regeneration and
      a stale FILL_NORMAL would re-stock a stale room.
    """

    lx: int
    ly: int
    hx: int
    hy: int
    rtype: RoomType = RoomType.OROOM
    # C: orig_rtype -- rtype is zeroed once some room types have been
    # entered; the original value is kept here (mklev's
    # level_finalize_topology copies it).
    orig_rtype: RoomType = RoomType.OROOM
    rlit: bool = False
    needjoining: bool = True
    irregular: bool = False
    roomnoidx: int = 0
    doors: List[Pos] = field(default_factory=list)
    sbrooms: List[int] = field(default_factory=list)
    needfill: int = FILL_NONE
    # C: sroom->resident -- the monster that "lives" in this room, the
    # shopkeeper for a shop (PLAN-SPECIAL-ROOMS.md §2.9).  pyhack holds
    # the monster's id, not a pointer (the "no object graphs inside the
    # World" rule); core.shk.shop_keeper resolves it.  It is on the room
    # rather than only on the eshk extra so a revisited level (the Map
    # is parked in World.levels) still knows whose shop this is without
    # scanning the monster list.
    resident: Optional[str] = None

    # --- C-compatible readings of the door bookkeeping ---
    @property
    def doorct(self) -> int:
        """C: sroom->doorct."""
        return len(self.doors)

    @property
    def nsubrooms(self) -> int:
        """C: sroom->nsubrooms."""
        return len(self.sbrooms)

    def contains(self, pos: Pos) -> bool:
        """The room's floor rectangle, boundary walls excluded (C: the
        lowx..hix / lowy..hiy test; irregular rooms need Map-side
        roomno lookups instead, see core.mkroom.inside_room)."""
        x, y = pos
        return self.lx <= x <= self.hx and self.ly <= y <= self.hy


@dataclass
class LevelFlags:
    """The level-wide flags of C's ``svl.level.flags`` (struct level_flags,
    decl.h), reduced to the ones the ported generators and systems set.
    """

    nfountains: int = 0
    nsinks: int = 0
    has_shop: bool = False
    has_vault: bool = False
    has_zoo: bool = False
    has_court: bool = False
    has_morgue: bool = False
    graveyard: bool = False
    has_beehive: bool = False
    has_barracks: bool = False
    has_temple: bool = False
    has_swamp: bool = False
    # C: svl.level.flags.has_town (decl.h) -- fixup_special sets it for
    # the Mine Town levels (mkmaze.c 698-699: Is_special + sp->flags.town)
    has_town: bool = False
    noteleport: bool = False
    is_maze_lev: bool = False
    is_cavernous_lev: bool = False
    arboreal: bool = False
    corrmaze: bool = False
    # C: sv.level.flags.invald (decl.h) -- the mines.  dobuzz's
    # make_bounce reads it (zap.c 5018: a mines wall bounces at 1/20
    # instead of 1/75); worldgen's mines filler (PLAN-SPLEV) will set
    # it, and no generator today does.
    in_mines: bool = False
    # C: sv.level.flags.noautosearch (rm.h 465) -- "automatic searching
    # disabled"; allmain.c 343 gates the Searching intrinsic's dosearch0(1)
    # on it.  mklev.c 901 zeroes it on every generated level and nothing
    # sets it yet (the special-room des scripts could); the default is
    # the C default.
    noautosearch: bool = False
    # C: sv.level.flags.nommap (rm.h 466, "no magic mapping") -- the
    # scroll of magic mapping and the map-detection walks read it
    # (read.c 2113 / 2137, do_mapping's display half).  No generator
    # sets it today (the demo cave and the bare test maps never do), so
    # the default is the C default; PLAN-SPLEV's des.level_flags
    # completion carries it for the special levels.
    nommap: bool = False
    # --- the des.level_flags completion (PLAN-SPLEV.md §4's table,
    # decl.h's struct level_flags; Wave 151).  Nothing reads them yet
    # beyond the level programs that set them; the readers land with
    # their own systems (the notes name them).
    # C: hardfloor -- no digging through the floor (dig / passage).
    hardfloor: bool = False
    # C: shortsighted -- the monster-approach description arm
    # (monmove.c 1938-1940, the ledger's `shortsighted` row).
    shortsighted: bool = False
    # C: hero_memory -- the "shroud" flag (no map memory).
    hero_memory: bool = False
    # C: temperature -- -1 cold / 0 temperate / 1 hot (the fumaroles
    # arm reads > 0, mkmaze.c 1494).
    temperature: int = 0
    # C: rndmongen -- random monster generation on the level; C's
    # sp_level_coder_init sets it to 1 (sp_lev.c 6380), "nomongen"
    # clears it.
    rndmongen: bool = True
    # C: deathdrops -- dropped inventory on death; coder-init 1
    # (sp_lev.c 6381), "nodeathdrops" clears it.
    deathdrops: bool = True
    # C: fumaroles / stormy -- the hell weather flags (mkmaze.c
    # 1484-1514 reads temperature > 0; stormy is the display half).
    fumaroles: bool = False
    stormy: bool = False
    # C: sokoban_rules (decl.h) -- the "sokoban" level flag; no
    # sokoban level exists, the flag is carried for the level program.
    sokoban_rules: bool = False
    # C: sv.level.flags.premapped (decl.h) -- the "premapped" level flag
    # (the level's map is known when the hero arrives; Sokoban and the
    # wizard's tower).  Written by core.des.level_flags and read by
    # core.splev.premap_detect (PLAN-SPLEV phase 6); no generator sets
    # it yet.
    premapped: bool = False


@dataclass
class Engraving:
    """One floor engraving (C: struct engr, reduced to the minimal model).

    C keeps a level-wide linked list (head_engr) of engravings keyed by
    (engr_x, engr_y), each carrying three text copies (actual /
    remembered / pristine), a tool type, a time, and read / erased
    state.  This minimal model keeps the text and the tool type on the
    Tile itself (the (engr_x, engr_y) key becomes the Tile); the
    remembered / pristine copies, the time-based wear, and the Elbereth
    guard are not ported (PLAN-SPECIAL-ROOMS.md phase 0).
    """

    text: str
    # C: engr_type (engrave.h: DUST 1, ENGRAVE 2, BURN 3, MARK 4,
    # ENGR_BLOOD 5, HEADSTONE 6 -- the E_* constants in core.engrave)
    type: int = 0


@dataclass
class Tile:
    """One level location (C: struct rm, reduced).

    STUB: the remaining rm fields (icedpool, diggable) are not ported
    yet -- they come with the ice work.  door_mask is only meaningful
    for DOOR/SDOOR tiles; altarmask only for ALTAR tiles (the C
    `altarmask` overload of the flags field); stair_dir only for
    STAIRS tiles.
    """

    typ: TerrainType = TerrainType.ROOM
    door_mask: DoorMask = DoorMask(0)
    # the staircase direction of a STAIRS tile (C: levl[x][y].ladder,
    # LA_UP / LA_DOWN); 0 for every other terrain -- worldgen is the
    # only writer (PLAN-STAIRS.md decision 1)
    stair_dir: int = 0
    # the room this square belongs to (C: rm.h levl[x][y].roomno, a
    # 6-bit field): NO_ROOM (0) outside rooms, SHARED (1) on a boundary
    # square two rooms both claim, otherwise <room index> + ROOMOFFSET.
    # core.mklev.topologize / core.mkmap.flood_fill_rm are the writers.
    roomno: int = NO_ROOM
    # a boundary square of a room (C: levl[x][y].edge): the wall/door
    # ring flood_fill_rm and topologize mark, so an irregular room's
    # *inside* can be told from its edge.
    edge: bool = False
    # is the square lit (C: levl[x][y].lit)?  Set by the room generator
    # (do_room_or_subroom / topologize) and read by the display.
    lit: bool = False
    # wall/door orientation (C: rm.h levl[x][y].horizontal): True for
    # an east-west wall or a door in one.  Only meaningful for
    # HWALL/VWALL/DOOR/SDOOR; the door code reads it.
    horizontal: bool = False
    # --- the display memory (display.c; written by core.display) ---
    # what the HERO thinks is here (C: rm.h levl[x][y].glyph, "what the
    # hero remembers.  This will never be a monster").  It starts as
    # GLYPH_UNEXPLORED -- blank -- and only core.display.newsym()
    # replaces it, once the hero can actually see the square.
    glyph: int = GLYPH_UNEXPLORED
    # the octants the hero has seen this square from (C: rm.h
    # levl[x][y].seenv, the SV0..SV7 bits of core.display); 0 means
    # never seen -- which is how an unexplored wall still draws as
    # stone.  Never rewritten backwards (C: it is OR-ed, not set).
    seenv: int = 0
    # was the square lit when the hero last saw it (C: rm.h
    # levl[x][y].waslit, "remembered as lit")?  Written by newsym(),
    # read by back_to_glyph() for corridors.
    waslit: bool = False
    # which alignment an ALTAR answers to (C: the `altarmask` overload of
    # levl[x][y].flags, rm.h; the AM_* bits of align.h).  Written by the
    # altar generators (core.mklev.mkaltar / the temple work); 0 for
    # every non-altar tile.
    altarmask: int = 0
    # the floor engraving on this square, if any (C: the engr linked
    # list keyed by (x, y); see Engraving).  Written by core.engrave.
    engr: Optional[Engraving] = None
    # the wall property bits (C: levl[x][y].wall_info, rm.h's
    # W_NONDIGGABLE / W_NONPASSWALL half).  Written by core.des's
    # wall_property / non_diggable / non_passwall and solidify_map.
    wall_info: int = 0
    # C: levl[x][y].drawbridgemask (rm.h 279-295): the DB_* direction
    # bits (DB_NORTH..DB_WEST over DB_DIR) plus the DB_UNDER bits (what
    # is under the bridge: DB_MOAT / DB_LAVA / DB_ICE / DB_FLOOR).
    # Written by core.des.create_drawbridge (the des layer) and the
    # drawbridge raising/lowering systems; 0 for every other tile.
    drawbridgemask: int = 0

    def is_door_open(self) -> bool:
        """A door is passable unless closed/locked/trapped (C: the
        doormask tests in does_block() and the movement code)."""
        return not (
            self.door_mask & (DoorMask.CLOSED | DoorMask.LOCKED | DoorMask.TRAPPED)
        )


class Map:
    """Rectangular tile grid: tiles[y][x] is a Tile (C: levl[x][y]).

    Also owns the level-local sight data of core/vision.py (viz_clear
    + the left/right pointer rows).  The arrays are allocated here so
    they are never None; they hold zero/False placeholders until
    vision_reset() runs the row scan.  new_world() does that; a bare
    World built by tests is set up lazily on first vision use (see
    vision._ensure() and the vision_initialized flag).
    """

    def __init__(self, tiles: List[List[Tile]]):
        self.tiles = tiles
        # C: viz_clear[], left_ptrs[], right_ptrs[] (vision.c).  Allocated
        # up front (zeroed) so the arrays are never None; vision_reset()
        # fills them with the real row pointers.
        w = len(tiles[0]) if tiles else 0
        h = len(tiles)
        self.viz_clear: List[List[bool]] = [[False] * w for _ in range(h)]
        self.left_ptrs: List[List[int]] = [[0] * w for _ in range(h)]
        self.right_ptrs: List[List[int]] = [[0] * w for _ in range(h)]
        # True once vision_init()/vision_reset() have run; _ensure() uses
        # it to trigger the lazy setup for a bare World (tests) that
        # skipped new_world().
        self.vision_initialized: bool = False
        # --- rooms (C: svr.rooms[] / gs.subrooms[] / svd.doors[]) ---
        # The room records belong to the level, so they are parked and
        # taken back with the Map on a level change.  An empty list is a
        # level nobody has cut into rooms (the demo generator, the bare
        # test maps).
        self.rooms: List[Room] = []
        self.subrooms: List[Room] = []
        # C: svd.doors[] + gd.doorindex -- every door the generator made,
        # in creation order (rooms carry their own subset, see Room.doors).
        self.doors: List[Pos] = []
        # C: svl.level.flags (decl.h)
        self.flags = LevelFlags()
        # C: sve.exclusion_zones (the linked list dungeon.h 53-59)
        # and gn.lregions -- written by core.des.exclusion /
        # core.des.levregion / core.des.teleport_region; consumed by
        # the phase-6 post passes.
        self.exclusions: List[ExclusionZone] = []
        self.lregions: List[LevRegion] = []
        # C: svu.updest / svd.dndest (the save variables that carry a
        # teleport region's destination rectangles to goto_level);
        # written by core.splev.fixup_special (mkmaze.c 611-636) and
        # read by the level-change path.  (0, 0, 0, 0) is C's "none".
        self.updest: Tuple[int, int, int, int] = (0, 0, 0, 0)
        self.dndest: Tuple[int, int, int, int] = (0, 0, 0, 0)
        # C: the same two boxes' nlx..nhy fields (the levregion delarea):
        # the teleport region's NO-GO area, read by teleport.tele_jump_ok
        # (teleport.c 390-415).  (0, 0, 0, 0) is C's nlx == 0 "no box".
        self.updest_nogo: Tuple[int, int, int, int] = (0, 0, 0, 0)
        self.dndest_nogo: Tuple[int, int, int, int] = (0, 0, 0, 0)
        # C: svi.inv_pos -- the invocation level's vibrating square
        # (written by core.mkmaze.pick_vibrasquare_location, read by
        # core.mkmaze.invocation_pos).  (0, 0) is C's "not picked yet"
        # sentinel.
        self.inv_pos: Pos = (0, 0)

    @property
    def width(self) -> int:
        return len(self.tiles[0])

    @property
    def height(self) -> int:
        return len(self.tiles)

    def in_bounds(self, pos: Pos) -> bool:
        return 0 <= pos[0] < self.width and 0 <= pos[1] < self.height

    def tile_at(self, pos: Pos) -> Tile:
        return self.tiles[pos[1]][pos[0]]

    def is_wall(self, pos: Pos) -> bool:
        """Stone or wall at pos (the old 0/1 grid: 1 meant this)."""
        return is_stwall(self.tile_at(pos).typ)

    def is_walkable(self, pos: Pos) -> bool:
        """A good position: in bounds, accessible terrain, and (for a
        door) not closed/locked.  STUB: NetHack also lets you wade into
        pools, step onto ice, etc. -- that comes with the water work."""
        if not self.in_bounds(pos):
            return False
        tile = self.tile_at(pos)
        if not accessible(tile.typ):
            return False
        if is_door(tile.typ):
            return tile.is_door_open()
        return True

    def floor_tiles(self) -> List[Pos]:
        """All walkable positions (spawns, teleports)."""
        return [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if self.is_walkable((x, y))
        ]

    # --- rooms -------------------------------------------------

    def room_at(self, pos: Pos) -> Optional[Room]:
        """The room whose floor `pos` is, if any (C: the
        levl[x][y].roomno lookup; SHARED boundary squares belong to no
        single room)."""
        roomno = self.tile_at(pos).roomno
        idx = roomno - ROOMOFFSET
        if roomno < ROOMOFFSET or not 0 <= idx < len(self.rooms):
            return None
        return self.rooms[idx]

    def room_of(self, room: Room) -> int:
        """The Tile.roomno value of `room`'s inside squares (C: the
        (sroom - svr.rooms) + ROOMOFFSET idiom).

        The port splits C's flat svr.rooms[] into Map.rooms and
        Map.subrooms, so a SUBROOM falls back to its own index in
        Map.subrooms + ROOMOFFSET -- the same reading
        core.des._roomno_of carries (C's pointer subtraction on a
        gs.subrooms entry is a C wart; the port answers the subroom's
        own number, which is the value topologize stamps)."""
        try:
            return self.rooms.index(room) + ROOMOFFSET
        except ValueError:
            return self.subrooms.index(room) + ROOMOFFSET


@dataclass(frozen=True)
class DLevel:
    """C: struct d_level (dungeon.h 27-30) -- the (dnum, dlevel) pair
    that names a level inside the dungeon topology (core.dungeon_data).

    The port's pre-topology worlds keep ``DLevel(dnum=0)`` on every
    level: ``world.lev`` IS the dlevel of dungeon 0 (The Dungeons of
    Doom), so ``depth`` / ``ledger_no`` / the predicates all reduce to
    the linear ``world.lev +/- 1`` behaviour they replace.
    """

    dnum: int = 0
    dlevel: int = 1


@dataclass
class Dungeon:
    """C: struct dungeon (dungeon.h 100-125) -- one dungeon's topology
    row: the dat/dungeon.lua record (core.dungeon_data's DUNGEONS)
    plus the per-game numbers init_dungeons computes (num_dunlevs,
    ledger_start, depth_start, entry_lev, the ureached marker).
    """

    name: str
    bonetag: str = ""
    protofile: str = ""
    lvlfill: str = ""
    themerms: str = ""
    align: int = 0  # D_ALIGN_* (dungeon.h 130-136)
    flags: int = 0  # TOWN / HELLISH / MAZELIKE / ROGUELIKE / UNCONNECTED
    base: int = 0
    rand: int = 0
    chance: int = 100
    entry_lev: int = 1
    num_dunlevs: int = 1
    ledger_start: int = 0
    depth_start: int = 0
    # C: dunlev_ureached (dungeon.h 117) -- the deepest dlevel the hero
    # has reached in THIS dungeon (0 until he enters it; deepest_lev_reached
    # reads it).  The port updates it in core.dungeon.enter_dungeon.
    dunlev_ureached: int = 0

    @property
    def is_hellish(self) -> bool:
        return bool(self.flags & HELLISH)

    @property
    def is_maze_like(self) -> bool:
        return bool(self.flags & MAZELIKE)

    @property
    def is_rogue_like(self) -> bool:
        return bool(self.flags & ROGUELIKE)

    @property
    def is_unconnected(self) -> bool:
        return bool(self.flags & UNCONNECTED)


@dataclass
class TopoLevel:
    """C: struct s_level (dungeon.h 78-97) -- one special level of the
    topology: the dat/dungeon.lua "levels" record (proto = the level
    program stem, the level_plan key) plus the placed (dnum, dlevel)
    pair init_dungeons' place_level picked."""

    proto: str
    dnum: int = 0
    dlevel: int = 0
    boneid: str = ""
    flags: int = 0  # TOWN / HELLISH / MAZELIKE / ROGUELIKE (+ align in the high bits)
    rndlevs: int = 0  # the record's range (the C randc)
    # C: tmplevel's lev.base / lev.rand / chain (the level_range
    # inputs, dungeon.c 379-412): the record's base dlevel, range and
    # chainlevel name ("" when unset).
    base_dlevel: int = 1
    chain: str = ""
    chance: int = 100
    # C: s_level's town / hellish / maze_like / rogue_like flag bits
    # (init_level 584-591): the port reads them through these fields.
    town: bool = False
    hellish: bool = False
    maze_like: bool = False
    rogue_like: bool = False
    align: int = 0  # D_ALIGN_* (the level's own, else the dungeon's)


@dataclass
class Branch:
    """C: struct branch (dungeon.h 150-160) -- the connection between
    two dungeons: end1 lives in the PARENT dungeon, end2 in the branch
    dungeon; end1_up says which direction the branch builds.

    The port carries the branch records (init_dungeon_branches) but the
    BRANCH STAIRS / portals (place_branch, mklev's branch-stair half)
    are phase 8 part 2 -- the named skip at core.dungeon.place_branch.
    """

    name: str
    dnum1: int = 0  # the parent dungeon (end1's dnum)
    dnum2: int = 0  # the branch dungeon (end2's dnum)
    dlevel1: int = 1
    dlevel2: int = 1
    end1_up: bool = False
    btype: str = "stairs"  # "stairs" / "portal" / "no_down" / "no_up"
    chainlevel: str = ""  # the proto the base is relative to (level_range)
    # C: struct branch's id + type (dungeon.h 81-96, add_branch
    # 513-536): the id is the insertion order (branch_id++), the type
    # is the C-side BR_* code (core.dungeon's BR_STAIR / BR_NO_END1 /
    # BR_NO_END2 / BR_PORTAL -- correct_branch_type, dungeon.c
    # 438-454).  The port derives them from `btype` through
    # dungeon.branch_codes (the "no_down" / "no_up" direction pair
    # picks the NO_END code the way C's `tbr->up` does); the fields
    # exist so the records are C-shaped and the knox reposition
    # (mklev.c 2628-2663) can re-insert like C's insert_branch.
    id: int = 0
    brc: int = 0  # BR_* (core.dungeon, dungeon.h 91-96)


@dataclass(frozen=True)
class Stairway:
    """A staircase on the current level (C: one entry of the gs.stairs
    list of struct stairway, src/stairs.c; the sx / sy / up /
    u_traversed / isladder half, and the
    destination level is not stored: in the main dungeon it is
    ``world.lev +/- 1``, derivable from the direction, C: tolev).

    ``world.stairs`` holds ONLY the current level's stairways; it is
    rebuilt on every level entry by core.stairs.rebuild_stairs (which
    scans the map's STAIRS tiles -- the demo equivalent of the
    stairway_add calls in mkstairs / restore.c after the
    stairway_free_all of goto_level).  ``traversed`` is the C
    u_traversed, kept for C fidelity: it feeds C's
    stairs_description() branch text, which the demo doesn't have.
    """

    pos: Pos
    up: bool
    traversed: bool = False
    # C: stairway.isladder -- the ladder half of sp_lev.c's
    # l_create_stairway (des.ladder writes LADDER terrain and a ladder
    # stairway, PLAN-SPLEV phase 4).
    is_ladder: bool = False
    # C: stway->tolev (d_level) -- the DESTINATION of this staircase,
    # written by core.stairs.rebuild_stairs from the topology (C:
    # mkstairs' stairway_add + the branch-stair half of mklev).  None
    # while the topology is not consulted (the demo worlds keep the
    # linear ``world.lev +/- 1`` derivation -- the pre-phase-8 shape).
    tolev: Optional[DLevel] = None


# ============================================================
# Items
# ============================================================


@dataclass
class Item:
    """One object (C: struct obj, reduced).

    Three *mutually exclusive* where-states, by construction (C:
    obj->where; see PLAN-MKOBJ.md decisions 2-3):

    - on the floor: ``pos`` is set, ``carrier`` is None and no
      container lists it;
    - carried: ``carrier`` is the carrier's id and ``pos`` is None
      (C: OBJ_INVENT / OBJ_MINVENT);
    - contained: the parent's ``contents`` holds this id, and both
      ``pos`` and ``carrier`` are None (C: OBJ_CONTAINED).

    The field is named ``carrier``, not ``container``, because that is
    what it means -- the *containment* relation is ``Item.contents`` on
    the parent (the reader is core.mkobj.add_to_container, the only
    writer besides delete_contents).
    """

    id: str
    otype: ObjectType
    name: str
    # the inventory letter (C: obj->invlet): the a..z A..Z '#' slot the
    # item holds in its carrier's pack, assigned once by
    # core.invent.assigninvlet and kept while the item is held (the C
    # invlet_constant default, PLAN-INVENT.md decision 5); "" for an
    # item that never went through the allocator (hand-built test
    # items, floor kit before pickup)
    invlet: str = ""
    blessed: bool = False
    cursed: bool = False
    pos: Optional[Pos] = None  # where it lies on the floor, if anywhere
    carrier: Optional[str] = None  # id of the monster carrying it, if any
    # the dungeon level the item is on (see Monster.lev); a carried
    # item keeps its carrier's level
    lev: int = 1
    wand_type: Optional[WandType] = None
    potion_type: Optional[PotionType] = None
    spell_type: Optional[SpellType] = None
    scroll_type: Optional[ScrollType] = None
    # fine object identity (C: struct obj's otyp / oclass / spe): the
    # coarse `otype` above stays the class-level tag; these carry the
    # exact core.objects.OBJECTS row (0 = "not fine").  An Item with
    # them set is directly ObjLike-compatible for core.weapon (it has
    # otyp / oclass / spe / blessed).
    otyp: int = 0
    oclass: int = 0
    spe: int = 0
    # worn state (C: obj->owornmask, prop.h bitmask): the W_* slot bits
    # this item currently occupies (0 = not worn).  The slot occupant is
    # found by scanning the carrier's inventory (core.worn.which_armor /
    # setworn) -- one mechanism for hero and future monsters.
    owornmask: int = 0
    # greased (C: obj->greased): the item is coated with oil.  A greased
    # worn cloak / suit / shirt (or the helmet, against brain drain) sheds
    # hug / wrap attacks (core.mhitu.u_slip_free), and the grease wears off
    # 1/2 of the time it protects.
    greased: bool = False
    # object-identity knowledge (C: obj->dknown / obj->known): dknown is
    # "seen up close" (the ring is on the hand / in the inventory); known
    # is "the enchantment is revealed" (a charged ring whose type is
    # known).  Both are mutated ONLY by the core choke point
    # core.rules.apply_discovery (the DiscoveryEvent), never by the ring /
    # item modules (core.rings emits the intent, the core applies it).
    dknown: bool = False
    known: bool = False
    # bless/curse knowledge (C: obj->bknown), the display tallies'
    # reading (invent.count_buc / tally_BUCX, PLAN-INVENT phase F):
    # C writes it through the identification system (invent.fully_identify_obj
    # -> core.rules.apply_discovery, Wave 119), C's mkgold forces it for
    # gold (mkobj.c 2026-2027) and a priest(ess) hero reads it for free
    # (invent.count_buc / tally_bucx / allow_category, Wave 228); the
    # default False is C's freshly-made state.
    # (The BUC prefix in core.objnam still reads "always known" -- that
    # gate is the named skip in core.objnam._doname.)
    bknown: bool = False
    # C: obj->pickup_prev (obj.h 145) -- "was picked up previously": the
    # just-picked flag the menu filters read (the 'P' filter of
    # allow_category, pickup.c 588-589; dotypeinv's this_type_only, invent.c
    # 3844) and that tally_BUCX counts (invent.c 3642-3643, the jcp
    # out-parameter).  Writers: addinv sets it (invent.c 1142, the `added:`
    # label -- both the insert and the merge survivor), freeinv clears it
    # (1406), merged propagates it into a hero-pack survivor (847-848), a
    # split child is born clear (mkobj.c 478), reading a scroll clears it
    # (read.c 363) and reset_justpicked clears the whole pack
    # (pickup.c 616-632, called from the pickup path 781 / 814 / 883, the
    # new-game reset allmain.c 70 and the loot reset through
    # World.loot_reset_justpicked).  The default False is C's freshly-made
    # (mksobj) state.
    pickup_prev: bool = False
    # erosion-proof knowledge (C: obj->rknown): "the oerodeproof state of
    # this item is known".  Written by the identification system
    # (invent.fully_identify_obj -> core.rules.apply_discovery); read by
    # core.invent.not_fully_identified (C objnam.c 1836).  C's
    # add_erosion_words also gates the "rustproof" word on it -- the port
    # keeps that word always-known (core.objnam.add_erosion_words' note).
    rknown: bool = False
    # container-content knowledge (C: obj->cknown): "the contents of this
    # container are known" (set by looking inside / identifying).  Read by
    # the gold-in-a-container walks (invent.contained_gold /
    # hidden_gold, shk.c 3067-3083 / vault.c 1260-1272) and the shop's
    # contained_cost.  Writers: pickup.look_inside (Wave 37, C 1610 --
    # "we're looking at the contents" sets cknown; the #loot menus read
    # it) and invent.set_cknown_lknown (C's identifying path, Wave 119).
    # The C default from zeromonst is False.
    cknown: bool = False
    # box-lock knowledge (C: obj->lknown): "this box's lock state is
    # known".  C's set_cknown_lknown (invent.c 2618-2628) writes it
    # together with cknown for a container / statue; read by
    # core.invent.not_fully_identified (C objnam.c 1826).  Written by
    # core.rules.apply_discovery (the DiscoveryEvent's mark_cknown).
    lknown: bool = False
    # nutrition already eaten out of this food piece (C: obj->oeaten,
    # the eating-occupation meal bookkeeping, PLAN-OCCUPATION.md):
    # 0 for a full piece; on an interrupted meal the remainder stays
    # here so the item can be resumed with a reduced duration
    oeaten: int = 0
    # --- the struct obj fields the object genesis needs (PLAN-MKOBJ.md
    # §2; written by core.mkobj, read by weight() / the display) ---
    # how many of this type are in the stack (C: obj->quan).  A gold
    # pile, ten arrows and three daggers are each ONE Item.
    quan: int = 1
    # the monster type of a corpse / statue / egg / figurine / tin
    # (C: obj->corpsenm); NON_PM (-1) = not a monster-bearing object.
    # core.types does not import the PM table, so the C NON_PM value is
    # spelled out here (monst_defs.NON_PM is the same number).
    corpsenm: int = -1
    # the ids of the objects inside a container (C: obj->cobj, a list
    # of ids -- the pyhack rule: no object graphs inside the World).
    # core.mkobj.add_to_container / delete_contents are the only
    # writers.
    contents: List[str] = field(default_factory=list)
    # the item's weight in 1/100 lb (C: obj->owt), written by
    # core.mkobj.weight; 0 means "not computed yet" for the hand-built
    # demo kit (nothing reads it as a real weight yet).
    owt: int = 0
    # erosion counters (C: obj->oeroded / oeroded2): how many times the
    # item was damaged by fire / by acid or corrosion.  ARM_BONUS /
    # core.worn.uac read them on every query, never cache
    # (PLAN-ARMOR.md phase 4); core.worn.erode_obj is the writer, and
    # core.mkobj.mkobj_erosions seeds them at generation time.
    oeroded: int = 0
    oeroded2: int = 0
    # the item cannot erode at all (C: obj->oerodeproof, the
    # "rustproof" / "fireproof" gear `mkobj_erosions` generates and the
    # scroll of enchant armour can make); read by core.worn.erode_obj /
    # destroy_arm, written by core.mkobj.mkobj_erosions
    oerodeproof: bool = False
    # a container's state (C: obj->olocked / obj->otrapped / broken)
    olocked: bool = False
    otrapped: bool = False
    # C: obj->obroken -- a broken-open box (breakchestlock sets it
    # with olocked=0, lknown=1).
    obroken: bool = False
    broken: bool = False
    # C: obj->lamplit -- the item is currently burning (apply.c
    # use_lamp / use_candle / light_cocktail toggle it; the burn
    # timer callbacks remain a named skip; the port keeps the on/off state,
    # not the countdown).
    lamplit: bool = False
    # C: obj->age (a corpse's / egg's / lamp's clock; written where C writes it;
    # callback reads remain deferred) and
    # obj->recharged (the wand / ring recharge counter)
    age: int = 0
    recharged: int = 0
    # accepted and always 0: pyhack has no artifact system
    # (C: obj->oartifact)
    oartifact: int = 0
    # C: obj->opoisoned -- the weapon / ammo is coated with poison.
    # Writers: core.mkobj.mksobj_init (the 1-in-100 genesis roll),
    # core.makemon.initthrow (the orcish arrow), and the hero's own
    # poison application (core.uhitm._hmon_hitmon_poison clears it on
    # the consume roll).  Readers: core.uhitm's poison gates and
    # core.weapon.is_poisonable.  (Wave 260.)
    opoisoned: bool = False
    # C: obj->odiluted -- the potion was made water by a mix (the
    # "diluted" balance state): a diluted stack only ever has two
    # potions affected by a further mix (potion.c 2512 / 2521-2522),
    # the mix outcome is forced to water (2553), and the field is
    # written back as ``otyp != POT_WATER`` (2576).  The port's
    # potion_dip (PLAN-ITEMS phase B) is its only writer / reader.
    odiluted: bool = False
    # --- the shop billing state (C: obj->unpaid / obj->no_charge,
    # PLAN-SPECIAL-ROOMS.md phase 4b) ---
    # unpaid: the item is on a shopkeeper's bill (taken, not yet paid).
    # Written by core.shk.add_one_tobill (set) and sub_one_frombill /
    # do_pay (cleared on a purchase).
    unpaid: bool = False
    # no_charge: this floor item is NOT for sale (it belongs to someone
    # already -- the hero's own gear while inside a shop, set on entry
    # by core.shk and cleared on leave).  A no_charge item picked up in
    # a shop is not billed (core.shk.billable).
    no_charge: bool = False
    # norevive: the corpse / egg will not auto-revive (C: obj->norevive,
    # obj.h 214 -- the revive timer's refusal flag; written by
    # set_corpsenm's timer half, which the port does not have yet, and
    # CLEARED (then restored on failure) by the explicit revival of
    # unturn_dead / revive -- H2c).  The port writes it only there.
    norevive: bool = False
    # C: obj->globby (obj.h 141): pudding globs are always one item whose
    # aggregate weight, not their quantity, represents the amount of food.
    globby: bool = False
    # C: obj->timed -- the number of object timers attached to this item.
    # core.timeout maintains it; a freshly split child starts untimed.
    timed: int = 0


# ============================================================
# Monsters (the hero is just a monster with is_hero=True)
# ============================================================

# C: include/you.h -- the maximum character level.  Sizes the hero's
# ueninc[] bookkeeping array (core.energy) and the regen period
# (MAXULEV + 8 - ulevel).
MAXULEV = 30

# C: global.h / spell.h -- the hero's spell-memory size (C's
# svs.spl_book[] is MAXSPELL entries; You.spells keeps the same count).
MAXSPELL = 8


@dataclass
class Epri:
    """The temple priest extra (C: struct epri, mextra.h 95-106).

    Allocated by makemon()'s MM_EPRI (the C newepri() half) and filled
    by core.priest.priestini; every other monster has ``Monster.epri``
    None.  ``shroom`` is the temple's room number (C stores
    ``sroom - svr.rooms + ROOMOFFSET``); ``shrlevel`` is the level the
    shrine stands on (C's d_level reduced to a level number: pyhack
    has one dungeon).  The message-pacing timers and
    ``cheapskate_count`` are carried as fields and never ticked
    (PLAN-SPECIAL-ROOMS.md §5.2: the priest_talk / intemple pacing
    economy is not ported).
    """

    shralign: int = A_NEUTRAL  # the alignment of the priest's shrine
    shroom: int = NO_ROOM  # the temple room's room number
    shrpos: Pos = (0, 0)  # the shrine (the blessed altar) square
    shrlevel: int = 1  # the level the shrine stands on
    cheapskate_count: int = 0  # C: the cheapskate donations
    intone_time: int = 0  # C: entry-message pacing (never ticked)
    enter_time: int = 0  # C: entry-message pacing (never ticked)
    hostile_time: int = 0  # C: forbidding-feeling pacing (never)
    peaceful_time: int = 0  # C: sense-of-peace pacing (never)


@dataclass
class Emin:
    """The minion extra (C: struct emin, mextra.h 110-118).

    Allocated by makemon()'s MM_EMIN (the C newemin() half of
    core.minion), and by the default-emin arm of a randomly generated
    angel / cleric; every other monster has ``Monster.emin`` None.
    ``min_align`` is the minion's alignment +-1, 0 (see
    core.minion.mon_aligntyp); ``parentmid`` is the owner's monster id
    (C's newemin seed, a clobber-detection field the port records and
    does not read); ``renegade`` is a minion that is hostile although
    it shares the hero's alignment (the demon_talk / msummon flag).
    """

    min_align: int = A_NEUTRAL  # the minion's alignment
    parentmid: str = ""  # C: emin.parentmid -- the owner's monster id
    renegade: bool = False  # same alignment, but not peaceful


MAX_NUM_WORMS = 32  # C: monst.h 167 (the wormno bitfield's width)


@dataclass
class Wseg:
    """One tail segment of a long worm (C: struct wseg, worm.c 12-15).

    C's segments are a malloc'd singly linked list in the file-level
    ``wheads[]`` / ``wtails[]`` arrays; the port keeps the same chain
    shape because the list is SPLIT in place (core.worm.cutworm) and
    RELINKED in place (place_worm_tail_randomly), so a plain list of
    positions would not do.  ``wx`` / ``wy`` is the segment's square; 0
    means "not currently on the map" (C's own sentinel, worm.c 155 /
    722 / 766).  The LAST node of the chain is C's dummy "head"
    segment: it is co-located with the worm's own square and is not
    displayed (worm.c 46-56).
    """

    wx: int = 0
    wy: int = 0
    nseg: Optional["Wseg"] = None


@dataclass
class WormTail:
    """One wormno slot of C's worm.c registry (worm.c 77-79).

    C keeps three file-level arrays indexed by ``mon->wormno``
    (1 <= wnum < MAX_NUM_WORMS): ``wheads[wnum]`` (the END of the chain
    -- the dummy segment sharing the head's square), ``wtails[wnum]``
    (the START -- the real tail end) and ``wgrowtime[wnum]`` (when the
    worm next grows a segment).  ``head is None`` is C's NULL
    ``wheads[]`` slot: the test get_wormno() makes for a free slot.
    ``mon`` is the port's own addition -- C finds the worm through the
    level's monster grid (``level.monsters[x][y] == worm``); pyhack's
    monsters live in ``World.actors`` and a tail square is not an actor
    position, so the slot remembers whose chain it is.
    """

    tail: Optional[Wseg] = None  # C: wtails[wnum]
    head: Optional[Wseg] = None  # C: wheads[wnum]
    growtime: int = 0  # C: wgrowtime[wnum]
    mon: Optional["Monster"] = None  # the worm whose chain this is


@dataclass
class BillEntry:
    """One line of a shopkeeper's bill (C: struct bill_x, mextra.h).

    C stores ``struct bill_x {bo_id, useup, price, bquan}`` in a fixed
    ``bill[BILLSZ]`` array; here a bill is a ``dict`` keyed by item id
    (PLAN-SPECIAL-ROOMS.md §2.3) and each value is this entry.  ``name``
    is a pyhack model addition: C looks the object up by ``bo_id``, but a
    used-up entry's object is a deleted dummy and the pay message still
    needs the name, so the name is carried on the entry.
    """

    price: int  # the per-unit cost billed (C: bp->price)
    bquan: int  # the quantity billed (C: bp->bquan)
    useup: bool = False  # the billed item has been used up / deleted
    name: str = ""  # the item's name (the model addition, for messages)


@dataclass
class Edog:
    """The pet extra (C: struct edog, mextra.h 172-184).

    Allocated by makemon()'s MM_EDOG flag (core.makemon -- the C
    newedog() half) and by core.tame.tamedog's initedog half (C's
    initedog, dog.c 44-77); every other monster has ``Monster.edog``
    None.  ``hungrytime`` is the pet's hunger clock (C's svm.moves --
    the port reads ``world.turn``); ``mhpmax_penalty`` is the hunger's
    max-hp halving debt; ``apport`` is the fetch / drop skill;
    ``whistletime`` is the last whistle answer; ``ogoal`` is the
    remembered hero square (C's (-1, -1) "error if used before set"
    sentinel is the port's None); ``dropdist`` / ``droptime`` are the
    drop memory (C's svm.moves -- the port reads ``world.turn``).

    The C fields the port does not carry yet -- ``parentmid`` (make
    clobber-detection), ``abuse`` / ``revivals`` / ``killed_by_u``
    (the wary_dog / pet-kill halves) -- land with their readers.
    """

    hungrytime: int = 0  # the hunger clock (world.turn)
    mhpmax_penalty: int = 0  # the starvation max-hp halving debt
    apport: int = 0  # the fetch / drop skill (dog.c 60: ACURR(A_CHA))
    whistletime: int = 0  # the last whistle answer (C's svm.moves)
    ogoal: Optional[Pos] = None  # the remembered goal square (unset)
    dropdist: int = 10000  # the drop memory's distance (dog.c 59)
    droptime: int = 0  # the drop memory's turn (dog.c 58)


@dataclass
class Eshk:
    """The shopkeeper extra (C: struct eshk, mextra.h).

    Allocated by makemon()'s MM_ESHK (the C neweshk() half) and filled
    by core.shk.init; every other monster has ``Monster.eshk`` None.
    ``shoproom`` is the shop's room number (C stores ``sroom -
    svr.rooms + ROOMOFFSET``), ``shoptype`` the room type
    (SHOPBASE + the shop index), ``shd`` the shop door and ``shk`` the
    shopkeeper's own square (C duplicates mx/my here).

    What the *billing* half uses (PLAN-SPECIAL-ROOMS.md: phase 4a lands
    the stocked, robbable shop; 4b the prices / bill / Pay, 4c the
    police, 4d the dialogue): ``debit`` / ``credit`` / ``loan`` (C's
    eshk account, the customer's running total), ``robbed`` (the "you
    stole from me" amount, 4c), ``surcharge`` (alter_cost's 1/3 markup,
    4c) and ``following`` / ``dismiss_kops`` (the police half, 4c).  The
    bill is the ``bill`` dict below (C's ``struct bill_x bill[]``, a
    dict keyed by item id, §2.3), written by core.shk's bill functions
    (add_one_tobill / sub_one_frombill / do_pay).
    """

    parentmid: str = ""  # C: eshk.parentmid -- the owning monster's id
    shoproom: int = NO_ROOM  # the shop's room number
    shoptype: int = 0  # the shop's room type (SHOPBASE + index)
    shoplevel: int = 1  # C: shoplevel (a d_level, reduced to a number)
    shd: Pos = (0, 0)  # the shop door
    shk: Pos = (0, 0)  # the shopkeeper's square
    shknam: str = ""  # the shopkeeper's name (C: shknam[PL_NSIZ])
    robbed: int = 0  # the amount the hero stole (0 = nothing)
    debit: int = 0  # what the hero owes
    credit: int = 0  # the shopkeeper's credit to the hero (always 0)
    loan: int = 0  # a loan (always 0)
    following: bool = False  # C: the shopkeeper follows the hero out
    surcharge: bool = False  # C: the alter_cost markup
    dismiss_kops: bool = False  # C: the kops half
    billct: int = 0  # C: billct -- the number of billed items
    visitct: int = 0  # C: visitct -- the shop-visit counter
    customer: str = ""  # C: customer[] -- who is shopping here
    # the bill itself (C: struct bill_x bill[BILLSZ], the bill_p /
    # billct bookkeeping): a dict keyed by item id, so every dict
    # operation C does on the array is a dict op here (§2.3).  billct
    # is kept in sync as len(bill) by core.shk's bill writers.
    bill: "Dict[str, BillEntry]" = field(default_factory=dict)


@dataclass
class You:
    """The hero half of the hero Monster (C: struct you, include/you.h).

    PLAN-MONSTER-SPLIT.md Phase 2: C keeps the hero's `u.*` fields in
    the global `struct you` (the `u` in `u.ulevel`), separate from the
    `struct monst` every actor carries; the port composes the same
    split -- this dataclass is `Monster.you`, allocated for the hero
    only (core.worldgen's `_make_hero` / conftest.make_hero), and read
    through the `you(mon)` accessor below.  Every OTHER monster has
    ``Monster.you`` None: a hero-only read on a plain monster is an
    AttributeError (the type is the guard, the plan's whole point).

    The field names are C's: the XP block (`ulevel` `uexp` `urexp`
    `ulevelmax` `ulevelpeak` `uhpinc` `uen` `uenmax` `uenpeak`
    `ueninc`), the ability block (`ustr` `ucon` `udex` `uwis` `uint`
    `ucha`), the hunger state (`uhunger` `uhs` `fainted`), the
    confuse-monster charge (`umconf`), the two-weapon flag
    (`twoweap`), the per-hero weapon-skill table (`skills`) and the
    intrinsic-prop set (`intrinsics`).  C's u.uprops[] timeout half lives
    in prop_timers; the legacy C names hinvis, hsee_invisible, hfast,
    hlevitation and hdetect_monsters have no second stored representation.
    """

    ulevel: int = 1  # hero level (C: u.ulevel; the XP
    # system levels it up / losexp() drains it)
    uexp: int = 0  # XP toward the next level (C: u.uexp)
    urexp: int = 0  # XP for the score (C: u.urexp; the
    # 4*exper + rexp half of more_experienced; no score system yet)
    ulevelmax: int = 1  # highest level ever reached (C:
    # u.ulevelmax; the "back" half of the welcome message)
    ulevelpeak: int = 1  # highest level (C: u.ulevelpeak)
    ustr: int = 12  # strength (fixed; no STR18)
    ucon: int = 12  # constitution (C: A_CON base)
    udex: int = 12  # dexterity (neutral: no bonus swing)
    uwis: int = 12  # wisdom (fixed; C: the A_WIS half of
    # newpw() / regen_pw() in core.energy)
    uint: int = 15  # intelligence (fixed; C: the A_INT half;
    # the Wizard role's starting INT feeds the spell formulas in
    # core.spells)
    ucha: int = 12  # charisma (C: A_CHA base; the
    # RIN_ADORNMENT ring adjusts it -- core.rules.current_ability)
    # NOTE: the abilities a worn ring changes (RIN_GAIN_STRENGTH /
    # RIN_GAIN_CONSTITUTION / RIN_ADORNMENT) are COMPUTED, never cached:
    # core.rules.current_ability returns the base (ustr / ucon / ucha) plus
    # the spe of the worn ability ring, so don/doff changes the worn mask
    # and the next query agrees (the core.worn.uac style).  No per-ability
    # bonus is stored here.
    # spell power (C: you.h uen / uenmax / uenpeak / ueninc[MAXULEV]):
    # the demo default is 0/0/0 (the test heroes never cast); the demo
    # hero's Pw is set by energy.init_energy (C: u_init.c).  ueninc[]
    # is the per-level Pw INCREMENT (C: newpw() records
    # ueninc[old_level] on a gain, losexp() subtracts
    # ueninc[new_level]); ueninc[0] is the init record (as with
    # uhpinc[0]).  The regen period is NOT this array -- it is
    # computed from the level (C: regen_pw; core.energy.tick_energy)
    uen: int = 0
    uenmax: int = 0
    uenpeak: int = 0
    # the per-level Pw increment array (C: u.ueninc[MAXULEV])
    ueninc: List[int] = field(default_factory=lambda: [0] * MAXULEV)
    # the per-level HP increment (C: u.uhpinc[MAXULEV]); newhp() records
    # uhpinc[old_level] on a level-up and losexp() subtracts
    # uhpinc[new_level]; uhpinc[0] is the init record (PLAN-EXPERIENCE.md
    # risk 4)
    uhpinc: List[int] = field(default_factory=lambda: [0] * MAXULEV)
    # hunger (C: you.h u.uhunger / u.uhs -- src/eat.c).  The gauge is
    # 0..2000 (start 900, the init_uhunger value; negative = the
    # starving deficit); uhs is the computed HungerState.  fainted is
    # the C FAINTED state's unconsciousness counter (the nomul(-
    # duration) of the faint -- the Deaf half is dropped, pyhack has no
    # deafness); core.rules.tick_actor ticks it down, core.hunger.
    # newuhs sets it.
    uhunger: int = 900
    uhs: "HungerState" = HungerState.NOT_HUNGRY
    fainted: int = 0
    # C: u.umconf -- the confuse-monster scroll / spell hit-charge
    # counter (insight.c 1633: "a counter rather than a timeout").  Not
    # a status: the hero's melee hits confuse monsters while it is live
    # (uhitm.c 1911-1917 / nohandglow 6320-6337), and the scroll's
    # third arm only grows it (read.c 1427-1450: +3 for the scroll
    # class, +rnd(2) / +rn1(8,2), floored at 1 once >= 40).  The port's
    # only writer is core.scrolls._seffect_confuse_monster; the melee
    # drain lands with the combat wave.  Not ticked down per turn (C
    # never does).
    umconf: int = 0
    # C: u.uedibility -- the food-detection scroll / spell's "tingle"
    # state (you.h): 1 once the hero's nose has tingled from food
    # detection, so later readings say "continues" instead of "starts"
    # (detect.c 519-520 / 546 / 581-582).  NO writer in the port yet:
    # food_detect (the scroll of food detection's detect.c 478-594 half)
    # is the next wave's work and will be the only writer (C's spell
    # shares the function); the field is filed now so the wave adds no
    # shape.  Never reset within a level -- C clears it at new-game time.
    uedibility: int = 0
    # C: u.uspellprot (you.h) -- the SPE_PROTECTION armor bonus
    # (spell.c 1103-1177): find_ac subtracts it (core.worn.uac), and
    # cast_protection grows it by the diminishing-returns ladder.
    uspellprot: int = 0
    # C: u.uspmtime (you.h) -- the spell-protection duration the
    # last cast_protection set (10, or 20 when expert in the
    # protection school); uspmtime is the "refresh on recast" timer
    # C ticks down alongside usptime.
    uspmtime: int = 0
    # C: u.usptime (you.h) -- the spell-protection countdown: set
    # from uspmtime on the first cast, then ticked down per turn
    # (timeout.c).  0 = no live protection timer.
    usptime: int = 0
    # C: u.mtimedone -- the polymorph TIMER (polyself.c 813): turns
    # until rehumanize; rn1(500, 500) on every form change, prorated
    # by the level ratio.  Written by core.polymorph.polymon / polyman,
    # ticked down by core.polymorph.tick_polymorph (step's hero
    # upkeep; C: nh_timeout's timer half, timeout.c 641-648).  0 while
    # human (C's mtimedone is only live while Upolyd).
    polymorph_timer: int = 0
    # C: the form-death rehumanize flag (the polymorph wave's decision
    # 6): set by core.polymorph.rehumanize when a form-death rehumanizes
    # the hero at 1 hp.  The mhitu attack loop reads it as C's
    # mdamageu -> done_in_by "the round is over" signal -- a hero that
    # SURVIVES its form death (hp 1, alive) must not be clawed again
    # the same turn; a 0-hp hero is C's done(DIED) state either way.
    # Cleared by the next polymon / polyman (a fresh form change).
    rehumanized: bool = False
    # C: svs.spl_book[] -- the hero's spell memory (the memorised
    # spells a spellbook's study_book adds; spell.h's MAXSPELL slots).
    # The port keeps the list ON the You extra (C holds it in the
    # save-bag global, but the hero is the only reader: docast's
    # spell menu, the Pw cost of the cast).  Written by
    # core.scrolls.read_book (the doread study arm); read by
    # core.spells.cast_spell's memorised-spell menu (the 'Z' menu
    # wave).  The slot list starts all-empty.
    spells: List[Optional[SpellMem]] = field(default_factory=lambda: [None] * MAXSPELL)
    # two-weapon combat mode (C: u.twoweap): the hero attacks with the
    # alternate weapon as well.  Written by core.wield (set_twoweap /
    # dotwoweapon) and silently cleared by core.worn.setworn when the
    # primary or the alternate weapon leaves its slot (C: worn.c);
    # core.uhitm still swings one weapon -- the second attack is the
    # combat wave's (PLAN-DROP.md decision 10).
    twoweap: bool = False
    skills: Optional["Skills"] = None  # per-hero weapon-skill state
    # intrinsic properties (C: the u.uprops[] inherent / temp half,
    # mprops for monsters): the Prop set held without gear (species, spells,
    # potions).  The worn-gear contribution is computed, never stored
    # (core.props.worn_properties / has_property).
    intrinsics: "set[Prop]" = field(default_factory=set)
    # C: u.uprops[p].intrinsic's TIMEOUT half (prop.h 135, potion.c
    # 55-86) for every property, as a per-property counter.  This IS the
    # single timed-intrinsic representation: potion, spell and equipment
    # writers all use core.props.set_timeout / add_timeout, readers use
    # timeout_left / has_property, and tick_prop_timers counts each entry
    # once per turn.  The legacy C names are HInvis (INVIS), HSee_invisible
    # (SEE_INVIS), HFast (FAST), HLevitation (LEVITATION) and
    # HDetect_monsters (DETECT_MONSTERS); they do not have separate fields.
    # HLevitation's I_SPECIAL (descend-at-will) bit remains a deferred
    # levitation-system concern, not part of this timeout migration.
    prop_timers: "Dict[Prop, int]" = field(default_factory=dict)
    # C: u.ulycn -- the hero's were-beast form index: the ANIMAL-form
    # PM index lycanthropy turns the hero into (PM_WERERAT /
    # PM_WEREJACKAL / PM_WEREWOLF), NON_PM (-1) when the hero is not a
    # lycanthrope.  Written by core.were.set_ulycn (caught / cured);
    # read by you_were / you_unwere and the step's lycanthropy
    # lottery (were.c 191-237, Wave 199).
    ulycn: int = -1
    # C: u.usteed (you.h 492) -- the mounted monster's id, None when the
    # hero is not riding (C's ``Riding`` macro is ``u.usteed != NULL``).
    # Written by core.steed.mount_steed / dismount_steed (Wave 202); the
    # steed's Monster stays in World.actors, parked on the hero's square
    # (C removes it from level.monsters: the port has no monster grid).
    usteed: Optional[str] = None
    # C: u.urideturns (you.h 496) -- turns spent riding, for the riding
    # skill (core.steed.exercise_steed: every 100 turns advance P_RIDING)
    urideturns: int = 0
    # C: u.ugallop (you.h 495) -- turns the steed will run after being
    # kicked (core.steed.kick_steed: rn1(20, 30); cleared on dismount)
    ugallop: int = 0
    # C: the punishment ball & chain (src/ball.c).  uball / uchain are
    # C's GLOBAL pointers (you.h 508-509): the port holds the two
    # objects' ids in the World.items registry.  C's ``Punished`` macro
    # is ``uball != 0`` -- core.ball.punished reads these ids.  The
    # objects themselves live where C puts them: on the FLOOR under the
    # hero once placebc() runs (ball.c 120-144), in the pack while the
    # hero carries / wields the ball.  The W_BALL / W_CHAIN worn bits
    # still mark the two slots (C: the worn[] table, worn.c 32-33); the
    # ids are the globals C keeps beside them.  Written by
    # core.scrolls.punish / unpunish and core.ball (Wave 203).
    uball: Optional[str] = None
    uchain: Optional[str] = None
    # C: u.bc_order (you.h 436) -- the stacking of the pair while the
    # hero is blind: BCPOS_DIFFER / BCPOS_CHAIN / BCPOS_BALL
    # (core.ball's constants; the disabled-blind value 0 is
    # BCPOS_DIFFER too).
    bc_order: int = 0
    # C: u.bc_felt (you.h 438) -- which of the pair the blind hero
    # currently feels, the BC_BALL / BC_CHAIN bits of core.ball.
    bc_felt: int = 0
    # C: u.bglyph / u.cglyph (you.h 434-435) -- the glyphs that lay
    # under the ball / chain when the blind hero felt them.
    bglyph: int = 0
    cglyph: int = 0
    # ---- the attribute-modification state (src/attrib.c, Wave 205) ----
    # C: u.amax.a[] -- the PEAK value each characteristic has reached
    # (adjattrib's max-tracking: a loss that pushes the base below the
    # race minimum eats the peak instead).  The six defaults are the
    # demo hero's base values (ustr 12, uint 15, uwis 12, udex 12,
    # ucon 12, ucha 12) in C's A_STR..A_CHA order (init_attr sets
    # ABASE == AMAX).
    amax: List[int] = field(default_factory=lambda: [12, 15, 12, 12, 12, 12])
    # C: u.aexe.a[] -- the exercise / abuse accumulation (core.attrib's
    # exercise / exerper / exerchk "law of diminishing returns").
    aexe: List[int] = field(default_factory=lambda: [0] * 6)
    # C: u.atemp.a[] -- the TEMPORARY adjustment (hunger's -1 STR while
    # WEAK, wounded legs' -1 DEX); acurr() sums ABON + ATEMP + ABASE.
    atemp: List[int] = field(default_factory=lambda: [0] * 6)
    # C: u.atime.a[] -- the countdown of a temporary adjustment
    # (core.attrib.restore_attrib; 0 = none).
    atime: List[int] = field(default_factory=lambda: [0] * 6)
    # C: u.uhppeak -- the highest max HP ever reached (setuhpmax).
    uhppeak: int = 0
    # C: u.uluck / u.moreluck -- the luck counter and the luckstone
    # bonus (the Luck macro is their sum: core.attrib.luck).
    uluck: int = 0
    moreluck: int = 0
    # C: u.ualign.record / u.ualign.abuse -- the alignment record and
    # the abuse counter (core.attrib.adjalign; the archetype
    # u.ualign.type is World.hero_align).
    ualign_record: int = 0
    ualign_abuse: int = 0
    # C: u.umoney0 (you.h) -- the starting-gold accumulator
    # core.u_init's u_init_role writes for the Healer / Rogue /
    # Tourist, and ini_inv_adjust_obj's COIN_CLASS arm reads (the
    # coin row of a trobj table gets this quantity).
    umoney0: int = 0
    # C: u.uroleplay (struct u_roleplay, you.h) -- the roleplay
    # conducts core.u_init tests: pauper gets no items, nudist gets no
    # armor, blind starts permanently blind.
    uroleplay: "RolePlay" = field(default_factory=lambda: RolePlay())
    # C: u.uconduct (struct u_conduct, you.h 447) -- the conduct
    # counters (the Conduct dataclass below).  ``weaphit`` is the live
    # one (the never-hit-with-wielded-weapon conduct: known_hitum
    # increments it on every weapon hit, hmon_hitmon's first_weapon_hit
    # test reads it, uhitm.c 613-617 / 1841-1844).
    uconduct: "Conduct" = field(default_factory=lambda: Conduct())
    # C: u.ux0 / u.uy0 (you.h) -- the hero's PREVIOUS square, i.e. the
    # one the last move started from (hack.c 2780's `u.ux0 = u.ux`,
    # written by domove before the move).  Readers today: core.mthrowu's
    # URETREATING roll (mthrowu.c 18-19 + 1255-1259).  Wave 235.
    ux0: int = 0
    uy0: int = 0
    # ---- the swallow state (the swallow wave, Wave 250) ----
    # C: u.ustuck (you.h) -- the monster that is holding / swallowing the
    # hero (its id; None when nothing holds him).  Written by
    # core.monst.set_ustuck / unstuck; read by the grab / engulf gates.
    ustuck: Optional[str] = None
    # C: u.ustuck_mid -- the mid-swap marker of the gulpmm exchange
    # (mon.c 3436-3437); set_ustuck clears it (the port never enters the
    # swap, the field stays 0 -- filed so the clear has a home).
    ustuck_mid: int = 0
    # C: u.uswallow (you.h) -- the hero is INSIDE u.ustuck's gullet
    # (core.mhitu.gulpmu sets it; core.monst.unstuck clears it).
    uswallow: bool = False
    # C: u.uswldtim (you.h) -- the swallow countdown: turns until the
    # swallower regurgitates (gulpmu computes it, decrements it per
    # attack, and the 0 tail expels the hero).
    uswldtim: int = 0
    # C: u.uinwater (you.h 431) -- the hero is in water (the
    # Underwater macro, youprop.h 279).  No writer yet: the port
    # has no water levels / pool-entry state, so the field reads
    # False in every live world -- the PLAN-LIGHT phase E3 lighting
    # arms (use_lamp / light_cocktail's Underwater refusals) read
    # it through `you(hero).uinwater`.
    uinwater: bool = False
    # C: u.uundetected (you.h 433, Bitfield 1) -- the hero is hiding
    # (a hider / hides-under / eel form, polyself.c 1777's ``dohide``
    # sets it; a mimic hero instead wears the M_AP_OBJECT /
    # STRANGE_OBJECT disguise on ``Monster.m_ap_type`` /
    # ``mappearance``).  The three ``hero-disguise`` readers: mcastu.c
    # 72-73 (cursetxt's general-direction arm), monmove.c 1869-1870
    # (the approach reset) and mthrowu.c 1386-1387 (the Upolyd
    # concealment).  Filed with no writer yet -- dohide / #monster is
    # still unported; the readers read the field (Wave 287).
    uundetected: bool = False
    # C: svc.context.digging (include/context.h 31-37, struct dig_info)
    # -- the multi-turn dig state the pick-axe occupation reads: the
    # target square and whether the dig goes downward, the effort spent,
    # and the warned / quiet / chew flags.  PLAN-APPLY.md's phase-0
    # draft named this `u.utool` (and a `World.digting`); C has NO such
    # field -- the dig_info is a save-file context, and use_pick_axe2
    # (dig.c 1282-1356) reads and writes it directly.  The port keeps
    # it on the You extra (all-state-in-the-World; the hero is the only
    # digger).  `pos` is None when no dig is in progress (C's zeroed
    # struct); `down` is the dig.c 1337-1356 downward arm's flag.
    digging: "DigInfo" = field(default_factory=lambda: DigInfo())


@dataclass
class DigInfo:
    """C: struct dig_info (include/context.h 31-37) -- `svc.context.digging`.

    The multi-turn pick-axe state: `pos` is the target square (None when
    no dig is in progress), `down` marks a downward dig, `effort` is the
    work spent on the current target, `lastdigtime` is the move counter
    of the last dig tick, and `chew` / `warned` / `quiet` are the
    use_pick_axe2 / dig message flags (dig.c 1282-1356, 1288-1310).
    Written by PLAN-APPLY phase B (core/dig.py's use_pick_axe2 / dig
    occupation); filed now so the phase-0 dispatcher skeleton has a
    home for the state."""

    pos: Optional[Pos] = None
    down: bool = False
    effort: int = 0
    lastdigtime: int = 0
    chew: bool = False
    warned: bool = False
    quiet: bool = False


@dataclass
class RolePlay:
    """C: struct u_roleplay (include/you.h) -- the roleplay conducts.

    The three flags core.u_init reads (``pauper``: no starting items
    and no skills above unskilled; ``nudist``: no starting armor;
    ``blind``: permanent blindness).  C's ``reroll`` /
    ``numrerolls`` (the SYSCF reroll menu) stay unported -- there is
    no options system.
    """

    pauper: bool = False
    nudist: bool = False
    blind: bool = False


@dataclass
class Conduct:
    """C: struct u_conduct (include/you.h 147-167) -- the conduct
    counters, one ``long`` each (C's ``struct u_conduct uconduct`` at
    you.h 447).

    The port keeps the WHOLE struct here (the all-state-in-the-World
    rule: C's global ``u`` becomes ``Monster.you``), but only ``weaphit``
    is LIVE today -- the never-hit-with-wielded-weapon conduct
    (uhitm.c 613-617: known_hitum increments it on a weapon hit; 1841-
    1844: hmon_hitmon's first_weapon_hit test reads it; 638-639: the
    Vorpal-Blade no-damage miss restores the old value).  The other
    counters stay 0 until their systems land (the food / gnostic /
    literate / polypiles / polyselfs / wishes / pets conducts).
    """

    unvegetarian: int = 0
    unvegan: int = 0
    food: int = 0
    gnostic: int = 0
    weaphit: int = 0
    killer: int = 0
    literate: int = 0
    polypiles: int = 0
    polyselfs: int = 0
    wishes: int = 0
    wisharti: int = 0
    hf_reserved1: int = 0
    sokocheat: int = 0
    pets: int = 0
    reserved1: int = 0
    reserved2: int = 0
    reserved3: int = 0
    reserved4: int = 0


@dataclass
class UInitState:
    """C: the four ``gn.nocreate*`` globals (decl.c 229-232) -- the
    otyp slots core.u_init's ini_inv_mkobj_filter refuses to generate.

    C keeps them as globals; the port keeps them on the World (the
    all-state-in-the-World rule).  ``u_init_role`` resets all four to
    STRANGE_OBJECT (0); ``ini_inv`` fills them as the random items
    come out so the hero never gets a polymorph / polymorph-control
    pair or two of the same ring or spellbook.
    """

    nocreate: int = 0
    nocreate2: int = 0
    nocreate3: int = 0
    nocreate4: int = 0


@dataclass
class GetposState:
    """C: getpos.c's file-level statics -- the coordinate prompt's state
    (``World.getpos_state``, the all-state-in-the-World rule).

    ``getvalid`` / ``hilitefunc`` are C's two callback globals
    (getpos_getvalid / getpos_hilitefunc, getpos.c 27-29);
    ``hilite_state`` / ``default_hilite_state`` are the
    ``enum getposHiliteState`` pair (30-38); ``floodfill_match_glyph``
    and ``gloc_filter_map`` are the area filter's scratch (363-419);
    ``getposx`` / ``getposy`` are the cursor square (``gg.getposx`` /
    ``gg.getposy``, 848-849).

    The readers/writers are core.getpos; ``getvalid`` is the caller's
    "is this a legal target square?" callback (the scrolls' explosion
    centre, the teleport destination), which C installs through
    getpos_sethilite().

    The prompt loop's own state (getpos.c 859-1150) rides here too:
    ``gloc_lists`` / ``gloc_index`` are C's ``garr[]`` / ``gidx[]``
    gather caches and their cycle positions (one slot per ``GLOC_*``
    class), ``getloc_filter`` / ``getloc_usemenu`` / ``getloc_moveskip``
    / ``autodescribe`` are the ``iflags.*`` options the loop's toggle
    keys flip (the port has no option system), and ``rushrun`` is the
    pending run / rush prefix (C reads the next key inside the same
    pass; a key-at-a-time ladder remembers it instead)."""

    getvalid: Optional[Callable[[int, int], bool]] = None
    hilitefunc: Optional[Callable[[bool], None]] = None
    hilite_state: int = 0
    default_hilite_state: int = 0
    floodfill_match_glyph: int = 0
    gloc_filter_map: Optional["Selection"] = None
    getposx: int = 0
    getposy: int = 0
    gloc_lists: List[Optional[List[Pos]]] = field(default_factory=lambda: [None] * 6)
    gloc_index: List[int] = field(default_factory=lambda: [0] * 6)
    getloc_filter: int = 0
    getloc_usemenu: bool = False
    getloc_moveskip: bool = False
    autodescribe: bool = False
    rushrun: bool = False
    # C: display_spell_target_positions (spell.c 1627-1651) -- the
    # highlight set throwspell installs through getpos_sethilite:
    # the squares can_center_spell_location accepts, drawn as the
    # DISP_BEAM goodpos marker while the aim prompt is open.  The
    # port's display half (the glyphs) has no window layer; the SET
    # is the observable, so it lives here and the front-end draws it
    # from there (PLAN-ITEMS phase D2).
    spell_target_set: List[Pos] = field(default_factory=list)
    # C: display_stinking_cloud_positions (read.c 1088-1113) -- the
    # highlight set do_stinking_cloud installs through
    # getpos_sethilite while the cloud-centre prompt is open: the
    # squares within 6 of the hero that can_center_cloud accepts,
    # except the hero's own (the u_at skip).  The port's display half
    # (the glyphs) has no window layer; the SET is the observable, so
    # it lives here and the front-end draws it from there
    # (PLAN-ITEMS phase E).
    cloud_target_set: List[Pos] = field(default_factory=list)


@dataclass
class Monster:
    id: str
    name: str
    pos: Pos
    hp: int
    max_hp: int
    ac: int  # BASE (body) armor class (C: mons[].ac).
    # The effective AC is computed, never cached: core.worn.uac()
    # subtracts the worn gear (the find_ac computation, PLAN-ARMOR.md).
    damage: int = 2  # melee damage = 1d`damage`
    alive: bool = True
    is_hero: bool = False
    # the dungeon level the actor is on (C: the per-level monster
    # lists; pyhack keeps one flat list and discriminates by lev).
    # The hero's lev tracks World.lev (core.stairs.goto_level);
    # monsters on other levels are frozen (decision 3).
    lev: int = 1
    mdata: Optional["PerMonst"] = None  # permonst type (C: mtmp->data);
    # C: mtmp->mintrinsics / mtmp->mextrinsics (monst.h 124-125) --
    # the monster's intrinsic / extrinsic resistance masks (low 8 bits
    # mirror mons[].mresists; the high bits are the conveyance bits,
    # MR2_*).  Read through core.mondata.mon_resistancebits (the
    # monst.h 284-285 macro: mresists | mextrinsics | mintrinsics).
    # PLAN-EQUIPMENT phase A2; the writers are phase D's
    # update_mon_extrinsics (worn.c 578-712).  0 until then.
    mintrinsics: int = 0
    mextrinsics: int = 0
    # None for the flat-stat demo monsters (they use the simple melee
    # path); set for monsters that go through the C-port systems
    # (mhitu, ...)
    m_lev: int = 0  # the monster INSTANCE level (C: mtmp->m_lev):
    # pinned to mdata.mlevel at spawn (PLAN-EXPERIENCE.md decision 2; the
    # C adj_lev roll lands with the makemon port); the kill-XP formula's
    # 1 + m_lev^2 and the per-m_lev bonuses read it.  0 for the hero and
    # the flat-stat monsters.
    movement: int = 0  # C: mtmp->movement -- the movement accumulator:
    # C's allmain.c 235 refills it by ``mcalcmove(mon, TRUE)`` per round
    # and monmove.c 1239-1261 spends NORMAL_SPEED (12) per acting
    # monster.  core.monmove.refill_movement IS that refill (the speed
    # wave, mon.c 1126-1168): it runs at the end of every hero turn, so
    # a typed (mdata) monster accumulates and the readers --
    # m_move_aggress's return-attack gate (monmove.c 2105-2117) and
    # the future movemon_singlemon budget gate -- can fire.  Flat-stat
    # demo monsters (mdata None) are C-faithfully skipped: they have no
    # mons[] row to read a speed from and keep acting every turn (the
    # pinned demo draw streams stay untouched).  A C-freshly-created
    # monster is also zero at first (C's refill runs at the END of the
    # creation round), same as here.
    sleeping: int = 0  # turns of sleep remaining
    stuck: int = 0  # turns of stuck remaining (web / pit)
    poisoned: int = 0  # turns of poison remaining
    confused: int = 0  # turns of confusion remaining
    blind: int = 0  # turns of blindness remaining
    hallucinating: int = 0  # turns of hallucinating remaining
    # C: Sick / Slimed / Stoned / Vomiting / Deaf / Glib -- the status
    # timeouts PLAN-ITEMS phase A adds (the make_* family, potion.c
    # 88-468; C's u.usick_time / uslimedtime / u.deaftim / u.uglib and
    # the H* timeout fields).  Each is a turn count ticked down by
    # core.rules.tick_actor; the writers are core.potions' make_* and
    # the status arms that feed them.  (Stoned already existed above
    # with its stoned_killer companion; these five are new.)
    sick: int = 0  # C: Sick -- turns of sickness remaining
    slimed: int = 0  # C: Slimed -- turns until the slime takes hold
    deaf: int = 0  # C: Deaf -- turns of deafness remaining
    glib: int = 0  # C: Glib -- turns of slippery fingers remaining
    vomiting: int = 0  # C: Vomiting -- turns of nausea remaining
    # C: HStun -- the hero's stun timeout (make_stunned, potion.c
    # 106-131; the scroll port's cursed destroy-armor arm is the
    # first live writer).  A stunned actor acts no command: C's
    # nomul(-duration) occupation, read port-side as the step's
    # `was_asleep` gate (the same turn-skip as sleep / faint).  The
    # monster side (mstun) does not exist yet -- the subset's
    # monsters are never stunned.
    stunned: int = 0
    # C: Stoned -- the hero's petrification timeout (make_stoned,
    # potion.c 222-240).  A stoned hero cannot act (C's nomul(-3)
    # occupation from stoned_dialogue case 3, timeout.c 163-171; the
    # port reads it through the step's was_asleep gate like stunned) and
    # when the counter runs out the nh_timeout loop kills (timeout.c
    # 671-685 -- the delayed killer's name, else petrification).  The
    # live writer is core.rules.apply_stoned (the AD_STON mhitu arm's
    # do_stone_u); the per-turn upkeep (the stoned_dialogue ladder,
    # the exercise(A_DEX) abuse and the expiry death) is tick_actor.
    stoned: int = 0
    # C: the delayed_killer(STONED) record (potion.c 239) -- the killer
    # name the expiry death (rules._tick_stoned, timeout.c 671-685)
    # reads back; C stores the killer FORMAT + name pair, the port the
    # rendered name only (the death record's stand-in)
    stoned_killer: str = ""
    # C: mtmp->mflee / mtmp->mfleetim (monst.h 112-113): the flee flag
    # and its turn counter -- 0 fleetime is C's UNTIMED flee (the
    # scroll of scare monster's monflee(mtmp, 0, FALSE, FALSE); an
    # untimed flee lasts until the monster regains courage at full
    # health, monmove.c 758-760).  Written by core.scrolls.
    # _seffect_scare_monster (the only writer today); ticked down
    # per turn by core.rules.tick_actor (C: mon_regen, mon.c
    # 1205-1206) and read by the step monster loop's flee arm (C:
    # m_move's appr = -1, monmove.c 1859).  The port has no
    # mcanmove / mfrozen pair (a frozen monster is the stuck
    # stand-in, as in kick.ghitm), so C's confused/scursed wake arm
    # clears sleeping + stuck only.
    mflee: int = 0
    mfleetim: int = 0
    # C: mtmp->meating -- the in-progress meal counter (monst.h).  Written
    # by core.monmove.meatmetal (Wave 70, mon.c 1521: `owt / 2 + 1`),
    # ticked down by the step's per-monster mon_regen digest arm (C
    # monmove.c 313-318: `--meating`, finish_meating at 0) and by m_move's
    # own head (1747-1752 -- the eating monster stands still), and read by
    # m_move's head so a feeding monster skips its walk.
    meating: int = 0
    # C: mtmp->m_ap_type / mappearance / mcorpsenm -- the mimic disguise
    # state (monst.h 50-56 + mextra.h's MCORPSENM, which lives in the
    # mon extra; the port carries all three on the Monster).  Written by
    # core.makemon.set_mimic_sym (a freshly made S_MIMIC picks its
    # disguise), core.dogmove.quickmimic (a pet that ate a mimic corpse)
    # and cleared by finish_meating / core.monmove.seemimic; read by the
    # display / search code (is_lightblocker_mappear, m_search_items).
    # C: mtmp->m_ap_type -- what kind of thing the monster appears as
    # (M_AP_NOTHING = it appears as itself).
    m_ap_type: int = MapAppearance.M_AP_NOTHING
    # C: mtmp->mappearance -- the disguised form: a Cmap symbol
    # (M_AP_FURNITURE), an otyp (M_AP_OBJECT) or a PM index
    # (M_AP_MONSTER).
    mappearance: int = 0
    # C: MCORPSENM(mtmp) -- the monster type a disguise names (the
    # statue / figurine / corpse / egg / tin shape, the altar's
    # alignment); NON_PM means "no named shape" (mextra.h 234's
    # has_mcorpsenm tests this).
    mcorpsenm: int = NON_PM
    # C: mtmp->mlstmv -- the monster's move clock (C's svm.moves, the
    # port reads world.turn).  Stamped by core.monmove.set_mon_lastmove
    # on every monster move and by update_mlstmv when the hero leaves a
    # level; read by mon_catchup_elapsed_time (the catchup wave):
    # a monster that revisited its level catches up for the elapsed
    # time (the C restore.c 1238-1254 getlev loop).  The dataclass
    # default 0 is C's zeromonst seed.
    lastmove: int = 0
    is_undead: bool = False
    is_demon: bool = False
    is_golem: bool = False
    is_nonliving: bool = False
    is_flying: bool = False
    inventory: List[Item] = field(default_factory=list)
    # --- the makemon fields (PLAN-MAKEMON.md §3) ---
    # the mons[] index of the type (C: mtmp->mnum); -1 (NON_PM) for a
    # monster with no table row (the flat-stat demo monsters).
    # core.mondata.set_mon_data keeps it in step with mdata; vitals,
    # corpses, statues and genocide all key off it.
    mnum: int = -1
    # C: mtmp->female -- affects the name and corpse stacking
    female: bool = False
    # C: mtmp->mpeaceful.  The C zeromonst default is hostile (0), and
    # makemon's peace_minded() is what makes a placid one, so the
    # default here is the hostile one too.
    mpeaceful: bool = False
    # C: mtmp->malign -- the alignment score set_malign() computes for
    # the kill-alignment bookkeeping (no alignment system yet; the
    # value is recorded, nothing acts on it)
    malign: int = 0
    # C: mtmp->mavenge -- a peaceful monster that was attacked
    mavenge: bool = False
    # C: mtmp->mrevived -- "this monster was revived" (monst.h 111):
    # written by des.monster's revived= parameter (the special-level
    # loader, sp_lev.c 2138-2139) and by the zombie-revival paths in
    # C (zap.c 792 / 1117); C's readers are the revived-monster
    # experience (exper.c 143) and the priest/shopkeeper checks
    # (mon.c 3009-3010), neither ported yet.
    mrevived: bool = False
    # C: mtmp->mcan -- cancelled (blocks most special attacks)
    mcan: bool = False
    # C's mtmp->mcanmove / mfrozen (monst.h 106-107), mconf (108) and
    # mblinded / mcansee (109-110) have NO fields of their own: the
    # port folds each pair into the one stand-in every reader already
    # uses -- the freeze into the ``stuck`` counter (steed.py's
    # helpless: ``stuck == 0`` is mcanmove, a positive ``stuck`` is
    # mfrozen), the confusion into ``confused`` (the ``is_confused``
    # read) and the blindness into ``blind`` (``is_blind``).  The
    # potionhit arms (potion.c 1625-1903) and core.potions's
    # sleep_monst / paralyze_monst / mcureblindness write those.  (An
    # earlier wave added the five C-named fields; nothing outside
    # core.potions read them, so the state was write-only and a
    # potion-frozen monster read as "can move" to the rest of the
    # core.)
    # C: mtmp->minvis / mtmp->perminvis (monst.h 114-115) -- the
    # monster's current invisibility and its PERMANENT (species / potion)
    # half: minvis is what the hero sees (``minvis = invis_blkd ?
    # 0 : perminvis``), perminvis is what survives a block.  Written
    # by core.worn.mon_set_minvis (worn.c 473-485); the live readers are
    # core.mcastu's DISAPPEAR arm (mcastu.c 489-501), the
    # spell_would_be_useless DISAPPEAR gate (mcastu.c 960-963),
    # core.monmove.searches_for_item (muse.c 2721-2723) and
    # core.minion.demon_talk's demon-prince reveal (minion.c 287-296).
    minvis: int = 0
    perminvis: int = 0
    # C: mtmp->invis_blkd (monst.h 114) -- invisibility blocked by
    # a worn item (the ring of see invisible / the light-dark
    # pendant): mon_set_minvis leaves minvis at 0 while it is set.
    # No writer yet (the worn-property half is unported); the
    # spell_would_be_useless DISAPPEAR gate reads it.
    invis_blkd: int = 0
    # C: mtmp->permspeed / mtmp->mspeed (monst.h 211-214) -- the
    # monster's PERMANENT speed (0 normal, MSLOW 1, MFAST 2) and the
    # EFFECTIVE speed, which C recomputes from permspeed plus any
    # worn speed boots.  Written by core.worn.mon_adjust_speed
    # (worn.c 487-564); read by core.mcastu's HASTE_SELF arm, the
    # spell_would_be_useless HASTE_SELF gate, core.worn.extra_pref,
    # core.monmove.searches_for_item (a speed source is wanted until
    # MFAST) and -- since Wave 227 -- core.monmove.mcalcmove, whose
    # MSLOW / MFAST arms (mon.c 1138-1146) scale the movement budget.
    permspeed: int = 0
    mspeed: int = 0
    # C: mtmp->seen_resistance (monst.h 126) -- the M_SEEN_* mask of
    # hero resistances this monster has SEEN the hero shrug off; a
    # breather that has watched the hero resist fire does not waste the
    # breath (breamm, mthrowu.c 1113-1115).  Written by
    # core.mondata.m_setseenres / m_clearseenres through monstseesu /
    # monstunseesu.
    seen_resistance: int = 0
    # C: mtmp->mspec_used (monst.h 127) -- the monster's special-ability
    # attack timeout: breamm sets it to 8 + rn2(18) after a breath
    # (mthrowu.c 1132) and mon_regen decrements it once per turn for
    # EVERY monster, acting or not (monmove.c 311-312, via
    # mcalcdistress -- core.step's monster loop is the port's home).
    mspec_used: int = 0
    # C: mtmp->mstrategy -- the STRAT_WAITFORU / STRAT_CLOSE /
    # STRAT_APPEARMSG bits of the M3_* flags
    # C: mtmp->mtemplit (monst.h 169, a Bitfield(1)) -- "temporarily
    # seen; only valid during bhit()": core.light.show_transient_light
    # sets it on monsters within a flash's radius that canseemon(), and
    # transient_light_cleanup clears it (light.c 304-356, phase D).
    # The C default from zeromonst is 0.
    mtemplit: bool = False
    mstrategy: int = 0
    # C: mtmp->mtrack (monst.h 116-118, MTSZ = 4) -- the monster's
    # memory of the squares it recently stood on (newest FIRST), the
    # backtracking memory: mon_track_add shifts and stamps index 0,
    # mon_track_clear zeroes it, and the walk arms of m_move (1961-1967)
    # and dog_move (1248-1254) skip a candidate square the monster just
    # left (the rn2(4 * (cnt - j)) lottery).  Readers today: the two
    # walk arms (the tracking wave, PLAN-TRACK.md); C's migration
    # readers (dog.c 453-459 / 915-927 -- the mtrack-slot overload) stay
    # unported (no migrating monsters).  C's default is four zeroed
    # coords -- (0, 0) squares no live walk offers, so the port's empty
    # list is equivalent.
    mtrack: List[Pos] = field(default_factory=list)
    # C: mtmp->mgoal (monmove.c 1783-1784 reads it -- the covetous arm's
    # intruder head: a covetous monster attacks whatever monster stands
    # ON its remembered goal square).  The per-monster goal memory (the
    # gold a leprechaun covets); None = the hero's square (the standing
    # mux/muy stand-in, the mmove module docstring's divergence note).
    # No writer yet (the gold-search memory is a later wave).
    mgoal: Optional[Pos] = None
    # C: mtmp->mux / mtmp->muy (monst.h 96-97, coordxy) -- where the
    # monster THINKS the hero is standing.  The single writer is
    # core.monmove.set_apparxy (monmove.c 2199-2268, called from m_move
    # 1763): a pet / a grabber / a monster whose remembered square IS
    # the hero's square re-reads the hero, and an invisible (or
    # displaced) hero is only tracked with a 1-in-3 (1-in-4) chance --
    # otherwise the memory wanders to a near square the hero could not
    # be seen at.  The readers: m_move's `should_see` test (1863-1865),
    # its track rewrite (1882-1890), the ALLOW_U rewrite (2008-2011)
    # and the u_at gate's refresh (2013-2014).  C's zeromonst default
    # is (0, 0); set_apparxy runs BEFORE any of the readers in m_move,
    # so no port reader sees the default.
    mux: int = 0
    muy: int = 0
    # C: mtmp->mundetected -- a hider / hides-under monster / eel that is
    # currently NOT displaying (concealed).  restrap (mon.c 4670-4702,
    # the ROOM arm ported in core.step._monster_turn) is the only writer
    # today; the readers are core.detect (mfind0 / findone -- the search
    # halves) and C's own move gate (mon.c 1298: a detected hider does
    # not move, ported as the step._monster_turn early return).
    mundetected: bool = False
    # C: mtmp->mtrapseen (monst.h) -- the per-monster trap-knowledge
    # bitmap mon_knows_traps / mon_learns_traps (core.mondata) read;
    # bit (ttyp - 1), ~0 for ALL_TRAPS.  Writers (Wave 69):
    # core.traps.mons_see_trap (the watchers) and check_traps' trigger
    # arm (mon_learns_traps), so the m_search_items / mfndpos trap gates
    # fire for a monster that has seen a trap.  The C default from
    # zeromonst is 0.
    mtrapseen: int = 0
    # C: mtmp->mtame -- the tameness (a pet is > 0; C's edog->tame).
    # Writer: core.tame.tamedog (the scroll of taming, Wave 68 ->
    # mtame = 1; the already-tame rnd(10) lottery is there too) and the
    # pet's own dog_eat rise (dogmove.c 249-250, Wave 82).  Readers:
    # core.monmove (mpickstuff / can_carry / mon_would_take_item / the
    # pet arm of mmove), core.dogmove, and the scare scroll's laugh
    # counter.  The pet extra itself (hungrytime / mhpmax_penalty /
    # apport / whistletime / ogoal / dropdist / droptime) lives in
    # ``Monster.edog`` (the Edog dataclass, the C EDOG(mtmp) extra).
    mtame: int = 0
    # the pet extra (C: mextra->edog -- the port's plan: PLAN-MONSTER-
    # SPLIT.md Phase 1).  None for every monster that is not a pet;
    # allocated by makemon()'s MM_EDOG flag and by core.tame.tamedog's
    # initedog half.
    edog: Optional["Edog"] = None
    # the hero half (C: struct you -- the `u.*` fields; PLAN-MONSTER-
    # SPLIT.md Phase 2): allocated for the hero ONLY (core.worldgen's
    # _make_hero and conftest.make_hero); None for every other monster.
    # Read it through the you(mon) accessor below.
    you: Optional["You"] = None
    # C: mtmp->weapon_check (monst.h 28-35, the wpn_chk_flags enum):
    # which weapon the monster wants to wield next.  C's makemon
    # zeroes the whole struct (makemon.c 1235), so the C default is
    # NO_WEAPON_WANTED = 0; the port's default is NEED_WEAPON = 1,
    # the state thrwmu / mon_wield_item actually drive (PLAN-THROW.md
    # phase G: a fresh monster tries to wield on its first ranged
    # attack, exactly as C's NEED_WEAPON arm does -- the zeroed C
    # state would skip the wield and never arm a kit monster).
    # Read by core.mthrowu.thrwmu / mon_wield_item (weapon.c 559 /
    # 807); written only there.
    weapon_check: int = 1
    # --- the mextra halves (PLAN-SPECIAL-ROOMS.md §2.1) ---
    # the priest extra (C: mextra->epri via newepri): allocated by
    # makemon()'s MM_EPRI and filled by core.priest.priestini; None for
    # every monster that is not a priest candidate
    epri: Optional[Epri] = None
    # C: struct monst's ispriest / isshk booleans -- the flags the
    # naming, movement and shop code reads.  A monster can carry the
    # epri extra without being a priest yet: priestini() sets the flag
    # (C does the same, after the newepri of makemon)
    ispriest: bool = False
    isshk: bool = False
    # the shopkeeper extra (C: mextra->eshk via neweshk): allocated by
    # makemon()'s MM_ESHK and filled by core.shk.init; None for every
    # monster that is not a shopkeeper.  The flag above and this extra
    # are set together by shkinit (C does the same: makemon only
    # allocates, shkinit() decides).
    eshk: Optional[Eshk] = None
    # the minion extra (C: mextra->emin via newemin, core.minion):
    # allocated by makemon()'s MM_EMIN, and by the default-emin arm that
    # gives a random angel / cleric its own extra; set by core.minion's
    # msummon / summon_minion / mk_roamer.  None for every non-minion.
    emin: Optional[Emin] = None
    # C: struct monst's isminion boolean -- the monster is a minion (a
    # god-sent angel, a roaming cleric, an angel summoned by msummon).
    # Written by core.minion (newemin's callers) and cleared by
    # free_emin; read by the "not a minion" checks of the ported
    # callers (the standing `minions` token's rows).
    isminion: bool = False
    # C: mtmp->wormno (monst.h 168, a 5-bit bitfield) -- the slot of this
    # long worm's tail in the worm.c segment registry (World.worms).
    # 0 = no tail: C's get_wormno() failure, which still means "this is
    # a long worm", just one that can never grow a tail (worm.c 85-93).
    # Written by core.worm (get_wormno's callers: makemon's PM_LONG_WORM
    # arm and cutworm) and cleared by wormgone; read by the monmove
    # wiring (worm_move / worm_nomove / the not_special gate) and by the
    # monster_at() tail lookup (core.worm.worm_at).
    wormno: int = 0
    # the shop room the hero stands in (C: the u.ushops string of shop
    # rooms the hero is in, reduced to ONE int -- the hero occupies one
    # square, hence at most one shop room; PLAN-SPECIAL-ROOMS.md §5.6).
    # NO_ROOM when the hero is not in a shop.  Set on the hero by
    # core.step's room-entry hook (core.shk.track_shop) from
    # core.shk.inside_shop; only the hero's value is live (monsters
    # don't shop).
    in_shop: int = NO_ROOM


def you(mon: Monster) -> You:
    """C: the hero's `struct you` (the `u` in `u.ulevel`) -- the port's
    You extra on the hero's Monster.

    Allocated for the hero only (core.worldgen's `_make_hero` and
    conftest.make_hero); every other monster has ``Monster.you`` None
    (PLAN-MONSTER-SPLIT.md Phase 2).  Reaching here with a non-hero is
    the type error the split exists for: the assertion is the port's
    guard and the attribute would not exist on a plain monster.
    """
    assert mon.you is not None, f"{mon.name} has no You extra (not the hero)"
    return mon.you


# ============================================================
# Traps
# ============================================================


@dataclass
class Trap:
    id: str
    trap_type: TrapType
    pos: Pos
    # the dungeon level the trap is on (see Monster.lev)
    lev: int = 1
    triggered: bool = False
    disarmed: bool = False
    seen: bool = False
    # C: trap->madeby_u -- the hero's trap (the mintrap anger arm's
    # gate, trap.c 3825-3826).  The port's trap-arming systems do not
    # write it yet (the standing divergence at traps._trigger_trap),
    # so every trap reads FALSE today.
    madeby_u: bool = False
    # C: ttmp->dst (d_level, mkportal mkmaze.c 1463-1479) -- a magic
    # portal's DESTINATION: the trap's trigger moves the hero there
    # (the portal's destination is a d_level, not a depth).  None for
    # every non-portal trap (C's dst is zero-filled -- dnum 0 IS The
    # Dungeons of Doom, so the pair (0, 0) is C's "unset"; the port
    # keeps None so a real (0, 0) destination stays representable).
    dst: Optional[DLevel] = None


# ============================================================
# The scoreboard (C: topten.c / struct toptenentry)
# ============================================================


@dataclass
class TopTenEntry:
    """One record of the high-score table (C: ``struct toptenentry``,
    topten.c 38-55), reduced to the fields the ported readers use.

    ``tt_oname`` (topten.c 1422-1441) reads the name / the role
    filecode / the gender letter; ``points`` is the "this is a real
    record" test (C's ``tt->points == 0`` says the read ran off the end
    of the record file).

    A fresh game carries NO entries: C opens the record FILE and the
    port has no file, so ``World.toptens`` starts empty -- which is C's
    empty-scoreboard answer (get_rnd_toptenentry NULL, then
    mkobj.mk_tt_object's random player-type fallback).
    """

    points: int = 0
    name: str = ""
    # C: the record's plrole column -- a role filecode ("Arc" .. "Wiz")
    plrole: str = ""
    # C: the plgend column -- "F" / "M" (a one-letter string in the file)
    plgend: str = ""


# ============================================================
# World -- the single state object
# ============================================================


@dataclass
class Fruit:
    """C's struct fruit: a case-sensitive name and its persistent id."""

    fname: str
    fid: int


@dataclass
class World:
    map: Map
    # C: the livelog (livelog.c's livelog_printf) -- the port records
    # the conduct lines here as plain strings (the
    # ``hit with a wielded weapon (%s) for the first time`` line of
    # first_weapon_hit, uhitm.c 1987-1988 is the first writer).
    conduct_log: List[str] = field(default_factory=list)
    # non-CURRENT levels, keyed by level number (the getlev()
    # equivalent: a visited level's full state is kept in memory until
    # game over -- PLAN-STAIRS.md decision 3 / §4).  On a level change
    # the old world.map is parked here and the target's parked map (if
    # visited) is taken back into world.map; level 1 is parked too once
    # the hero leaves it.  world.map stays a plain field (every existing
    # system reads it unmodified).
    levels: "dict[int, Map]" = field(default_factory=dict)
    # current level number (C: u.uz.dlevel); max_lev is the bottom
    # level (C: num_dunlevs) -- reaching it wins (decision 4.8)
    lev: int = 1
    max_lev: int = 1
    # C: u.uz (the hero's dungeon + dlevel pair, dungeon.h 27-30) --
    # the topology's answer to "where am I?".  ``world.lev`` stays the
    # dlevel of ``uz.dnum`` (the port's one-level-in-memory model, C:
    # svl.level); the pair is what depth() / ledger_no() / the In_*
    # predicates read (core.dungeon, PLAN-SPLEV phase 8).  The demo
    # worlds keep DLevel(dnum=0): dnum 0 IS The Dungeons of Doom, so
    # every topology read reduces to the linear world.lev behaviour.
    uz: DLevel = field(default_factory=DLevel)
    # C: svn.n_dgns / svb.dungeons (the topology rows, dungeon.h
    # 100-125) -- one per dat/dungeon.lua dungeon, built by
    # core.dungeon.init_dungeons.  Empty until a topology-bearing world
    # is built (the demo / mklev worlds: worldgen fills it from the
    # default seed, core.dungeon.default_dungeons).
    dungeons: List[Dungeon] = field(default_factory=list)
    # C: svs.sp_levchn (the special-level chain, dungeon.h 78-97) --
    # every placed "levels" record of the topology (init_dungeons'
    # place_level output).  find_level / Is_special read it.
    sp_levchn: List[TopoLevel] = field(default_factory=list)
    # C: svb.branches (the branch chain, dungeon.h 150-160) -- the
    # dat/dungeon.lua "branches" records (init_dungeon_branches).  The
    # branch STAIRS themselves are phase 8 part 2 (the named skip at
    # core.dungeon.place_branch).
    branches: List[Branch] = field(default_factory=list)
    # C: gm.made_branch (decl.h 619, reset per mklev at mklev.c 919,
    # read by place_branch mklev.c 1709-1750) -- the generation scratch
    # "this level already got its branch stair / portal".  C keeps it on
    # the per-level generation state; the port's level generation is one
    # call, so the flag is a World field reset by core.mklev.makelevel
    # (C's own reset site) and read by core.mklev.place_branch.
    made_branch: bool = False
    # C: gr.ransacked (decl.h) -- check_ransacked sets it when the level
    # being loaded is the Orc town (mkmaze.c 706-711: the mines' minetn-1
    # "kludge"), and fixup_special reads it for the stolen-booty arm
    # (694-696).  Nothing sets it yet -- the orc-town wave does.
    ransacked: bool = False
    # C: the high-score table (topten.c) the tt_oname / tt_doppel
    # readers walk: the port has no record file, so the scoreboard is a
    # World list of TopTenEntry records, empty on a fresh game (C's
    # "empty scoreboard" path).  Readers: core.topten (Wave 197).
    toptens: List[TopTenEntry] = field(default_factory=list)
    # C: fixup_level_locations' dnum constants (dungeon.c 1175-1179:
    # quest_dnum / sokoban_dnum / mines_dnum / tower_dnum /
    # tutorial_dnum) -- resolved by core.dungeon.init_dungeons.  -1
    # answers False for every In_* predicate (the demo / mklev worlds
    # carry no topology: the linear world.lev behaviour).
    quest_dnum: int = -1
    sokoban_dnum: int = -1
    mines_dnum: int = -1
    tower_dnum: int = -1
    tutorial_dnum: int = -1
    # the midnight state (C: midnight(), calendar.c): main.py samples
    # the wall clock once per game and keeps it fixed for the whole
    # game (the deterministic rule); mattacku's undead double damage
    # reads it (C: hitmu)
    midnight: bool = False
    # the night state (C: night(), calendar.c 214-220): main.py samples
    # the wall clock once per game alongside midnight (the same rule);
    # core.were.were_change's moon gate reads it
    night: bool = False
    # the moon phase (C: flags.moonphase, calendar.c phase_of_the_moon:
    # 0 = NEW_MOON .. 4 = FULL_MOON): main.py samples it once at game
    # start (the midnight pattern); core.were.were_change's gate reads it
    moonphase: int = 0
    # C: gw.were_changes -- the "a were-creature changed form" counter
    # (were.c 19 / 43 / 208).  C's reader is allmain.c 348-351's
    # set_uasmon refresh; the port calls set_uasmon at the write sites,
    # so the counter is parity bookkeeping (and a test observable).
    were_changes: int = 0
    # C: ball.c 17's file-static ``bcrestriction`` -- the "the ball and
    # chain are in a restricted state" pin the covet / placebc calls
    # carry (core.ball's check_restriction, ball.c 180-189).  0 = free
    # (C's zeroed static); a nonzero value is the pin rnd(400) minted by
    # unplacebc_and_covet_placebc.  The port keeps it on the World (the
    # all-state-in-the-World rule).
    bcrestriction: int = 0
    # the game's birth time in epoch seconds (C: ubirthday, the hero's
    # birth time): antholemon() reads % 3 of it for the per-level ant
    # species (same species on a level, different ones between levels
    # and between games).  main.py samples getnow() once at game start
    # (the midnight pattern); tests leave the 0 default, so seeded
    # worlds keep their draw sequences.
    birth: int = 0
    # the CURRENT level's stairways (C: gs.stairs); rebuilt on every
    # level entry by core.stairs.rebuild_stairs
    stairs: "list[Stairway]" = field(default_factory=list)
    # the CURRENT level's gas clouds (C: gr.regions / svn.n_regions,
    # region.c -- the gas-cloud subset of the region machinery).
    # C's regions belong to the LEVEL (clear_regions on a level
    # change); the port's list is a World field like stairs, so a
    # level change must clear it (named skip -- no goto_level hook
    # yet).  Written by core.region (the Wave-131 gas-cloud wave),
    # aged by core.region.run_regions at the top of the hero's turn.
    regions: List["Region"] = field(default_factory=list)
    # C: gg.gas_cloud_diss_within / gg.gas_cloud_diss_seen (region.c
    # 419-421 / 1074-1079 / 460-470) -- the expiring cloud's messaging
    # flags: run_regions resets them at the top of the turn, the
    # expire walk sets them, and the tail reads them for the
    # dissipation lines.  Per-turn scratch, so the defaults are the
    # reset state.
    gas_cloud_diss_within: bool = False
    gas_cloud_diss_seen: int = 0
    actors: "dict[str, Monster]" = field(default_factory=dict)
    traps: "dict[str, Trap]" = field(default_factory=dict)
    items: "dict[str, Item]" = field(default_factory=dict)
    # C: gl.light_base (decl.h 542, struct light_source hack.h 614-621) --
    # the light-source list (PLAN-LIGHT phase A; core/light.py).  A plain
    # list (prepended at the head), so the pickle save carries it with no
    # save code; each entry stamps its own lev (the Item.lev convention),
    # so the list survives a level change and back.
    light_sources: List["LightSource"] = field(default_factory=list)
    turn: int = 0
    over: bool = False
    # the hero's current view (C: gv.viz_array + gv.viz_rmin/rmax);
    # built by core.vision (vision_recalc), None until first use
    vision: Optional["HeroVision"] = None
    # per-game object-table state (C: the svb / svd globals of o_init.c):
    # oc_name_known / oc_encountered / the description shuffle / the
    # discovery order.  One instance per World (the architecture: all
    # state in the World).  It owns its own deterministic rng stream so
    # the description shuffle does NOT perturb a seeded world's layout
    # draw sequence (the demo's pinned draws stay put).
    obj_tables: "ObjTables" = field(
        default_factory=lambda: ObjTables(Rng(b"pyhack-objtables"))
    )
    # the hero's running long-duration task (C: go.occupation +
    # go.occtxt, the set_occupation mechanism): a generator whose
    # frame holds the task state (PLAN-OCCUPATION.md); None when the
    # hero is not mid-task.  Advanced by core.occupation
    # (run_occupation) at the top of the hero's turn in step().
    occupation: Optional["Occupation"] = None
    # C: go.obj_zapped (decl.h / zap.c 3428-3441) -- "do_osshock()
    # set obj_zapped while polying": the polying flag zapwrapup
    # announces.  Per-zap scratch (zapsetup clears it, zapwrapup
    # consumes it); the port's zap path never sets it yet (poly is
    # H2), so it stays False in practice -- the flag exists so the
    # zapsetup / zapwrapup pair has a home.
    obj_zapped: bool = False
    # C: go.poly_zapped (decl.h / zap.c 1661-1668, 2479-2499) -- the
    # polymorph material do_osshock stamped while bhitpile walked a
    # pile: bhitpile resets it to -1 before the walk, do_osshock sets
    # it to the material when a roll succeeds, and bhitpile's tail
    # reads it >= 0 to spawn create_polymon.  -1 = unset.
    poly_zapped: int = -1
    # C: svl.level.flags.stasis_until (zap.c 2573-2581) -- the level's
    # stasis deadline: the wand of stasis keeps the longest duration
    # rather than the latest.  0 = unset (never zapped).  World-level
    # because the port keeps one level in memory (PLAN-STAIRS.md).
    stasis_until: int = 0
    # C: svc.context.current_fruit (context.h 150), the fruit id copied to
    # readobjnam_data.ftype.  options.c initializes "slime mold" and gives
    # it fid 1; custom fruit allocation remains a named parser dependency.
    current_fruit: int = 1
    # C: gf.ffruit.  options.c initializes the default "slime mold" fruit with
    # fid 1; custom fruitadd allocation remains a named parser dependency.
    fruits: List[Fruit] = field(default_factory=lambda: [Fruit("slime mold", 1)])
    # which level generator new_world()/worldgen.generate_level use
    # ("demo" = the pinned 40x20 cave every earlier session was built
    # on, "mklev" = the ported rooms+corridors+doors generator of
    # core.mklev -- see PLAN-MKLEV.md).  It lives in the World because
    # levels 2..N generate lazily, long after new_world() returned.
    generator: str = "demo"
    # the per-game monster-type status (C: svm: the mvitals[] array of
    # born / died / flags counters the genocide, extinction and
    # rndmonst machinery share).  One instance per World, the ObjTables
    # pattern.
    mon_state: "MonState" = field(default_factory=lambda: MonState())
    # the hero's alignment (C: u.ualign.type).  There is no alignment
    # system yet, so this is the constant the demo uses -- A_NEUTRAL,
    # so a neutral monster gets C's co-aligned peace chance and any
    # aligned monster is hostile (PLAN-MAKEMON.md divergence 1);
    # peace_minded() reads it.
    hero_align: int = A_NEUTRAL
    # the hero's role and race (C: gu.urole / gu.urace): indices into
    # core.role's ROLES / RACES (the port stores the index; C copies
    # the struct).  The defaults are the demo hero's fixed Wizard /
    # human selection (core.role.ROLE_WIZARD / RACE_HUMAN) --
    # worldgen runs core.role.role_init with that same selection.
    # Readers: core.role.role_if / race_if, the role's tables.
    hero_role: int = ROLE_WIZARD
    hero_race: int = RACE_HUMAN
    # C: the role-selection state -- flags.initrole / initrace /
    # initgend / initalign / pantheon, svp.pl_character and the gr.
    # scratch (gr.rfilter / role_pa / role_post_attribs): core.role.
    # RoleState (the role.c port, Wave 208).
    role_state: RoleState = field(default_factory=RoleState)
    # C: the gn.nocreate* globals core.u_init's ini_inv_mkobj_filter
    # reads (the "don't generate this otyp again" slots): UInitState.
    u_init: UInitState = field(default_factory=UInitState)
    # C: svc.context.next_attrib_check (allmain.c 793: the "arbitrary
    # first setting" 600L) -- the move number of the next exerchk
    # attribute test; core.attrib.exerchk bumps it by rn1(200, 800).
    next_attrib_check: int = 600
    # C: worm.c 77-79's wheads[] / wtails[] / wgrowtime[] -- the
    # long-worm segment registry, one slot per wormno (index 0 unused,
    # as in C).  The C arrays are file-level statics the comment at
    # worm.c 74-76 says need no per-game reinit because a game disposes
    # of its monsters properly; the port keeps them on the World (the
    # "all state in the World" rule).  A level change parks the map but
    # NOT these chains -- C's save/rest round-trip per level stays a
    # named skip (core.worm.save_worm / rest_worm).
    worms: List[WormTail] = field(
        default_factory=lambda: [WormTail() for _ in range(MAX_NUM_WORMS)]
    )
    # the id allocator (C: next_ident(), mkobj.c): one counter for
    # monsters, objects and traps.  The hand-formatted demo ids
    # ("goblin_2_1", "armor_0") are NOT produced through it -- they are
    # load-bearing for the pinned tests -- so it only serves the new
    # (generated) paths.
    ident: int = 0
    # the hero's last-assigned inventory-letter index (C: gl.lastinvnr):
    # core.invent.assigninvlet walks the a..z A..Z slots from here, so a
    # fresh letter comes out just after the one last used (the C
    # invlet_constant behaviour, PLAN-INVENT.md decision 5).  -1 before
    # the first assignment (C: reset_globals).
    lastinvnr: int = -1
    # C: utrack[] / utpnt (track.c 9-37) -- the HERO's footprint track:
    # every round the moveloop's settrack() (allmain.c 243) stamps the
    # hero's post-action square (gated on no ring of stealth).  The
    # port's list is newest-LAST (C's ring runs utpnt forward and
    # gettrack walks it backward); utpnt is C's own counter that keeps
    # counting past UTSZ (the port's list stays capped at UTSZ entries
    # -- C's index-UTSZ slot is written past the array and never read,
    # the PLAN-TRACK.md note).  Readers: gettrack / hastrack
    # (core.track -- the tracking wave, PLAN-TRACK.md): the m_move goal
    # rewrite (monmove.c 1882-1890) and the dog_goal follow arm
    # (dogmove.c 613-643).
    utrack: List[Pos] = field(default_factory=list)
    utpnt: int = 0
    # the hero's last-seen encumbrance level (C: go.oldcap, the global
    # encumber_msg compares against and updates, pickup.c 1981-2024):
    # core.pickup.encumber_msg reads it against near_capacity() and
    # prints the "movements are (now) burdened" pair on a crossing,
    # then writes the new level back here.  0 = unencumbered (C's
    # zeroed go struct at new-game time).
    hero_encumbrance: int = 0
    # C: u.umoved -- did the hero change position during the turn just
    # played?  The moveloop clears it before reading the next command
    # (allmain.c 514) and domove sets it when the step succeeds (hack.c
    # 2968).  core.rules.regen_hp's encumbrance gate reads it (allmain.c
    # 636: `wtcap < MOD_ENCUMBER || !u.umoved`): a hero who stood still
    # this turn heals even when heavily burdened.  core.step resets it
    # after the per-turn upkeep has read it; step._do_move (the hero's
    # successful walk) sets it.
    hero_moved: bool = False
    # C: flags.pickup -- the autopickup on/off switch.  C's default is
    # OFF (optlist.h 190: opt_in, Off) and core.options.init_options
    # writes that; the World default stays True so the hand-built demo
    # worlds (which never call init_options) keep autopicking
    # (PLAN-PICKUP §5.5).  core.pickup.autopick reads it on every
    # after-a-move / stair-landing hook (phase F, Wave 40).
    autopickup: bool = True
    # C: the flags / iflags / paranoia_bits state (options.c): the
    # wired option subset lives in core.options.OptionsState, hung
    # off the World here (None until core.options.init_options runs;
    # the lazy default is the optlist.h defaults).  The annotation
    # rides the TYPE_CHECKING block above to keep types.py free of an
    # options import (options imports World from here).
    options: Optional[OptionsState] = None
    # C: flags.pickup_types -- the class glyphs that autopickup takes,
    # default "$" (gold only; options.c's own default -- "all" would
    # be the empty string).  The match is C's `strchr(otypes,
    # def_oc_syms[oclass].sym)`, through objects_defs.class_glyph.
    pickup_types: str = "$"
    # the last stack split (C: svc.context.objsplit.parent_oid /
    # child_oid, mkobj.c): core.mkobj.splitobj records the pair and
    # unsplitobj() looks for it to put the stack back together.  C
    # remembers exactly one pair (the context is reset by
    # clear_splitobjs()); so does this.  None = no split yet.
    split_parent: Optional[str] = None
    split_child: Optional[str] = None
    # C: gl.loot_reset_justpicked (decl.h 563) -- the #loot wrapper's
    # "clear the just-picked flags before the next addinv" flag: doloot
    # sets it TRUE around its core (pickup.c 2174 / 2176) and addinv's head
    # consumes it (invent.c 1077-1080: reset_justpicked(gi.invent) then
    # clear).  It is a flag on the World because C's is a global; the
    # readers are core.pickup.doloot and core.invent.addinv.
    loot_reset_justpicked: bool = False
    # C: gm.multi (decl.h 595) -- the movement multiplier.  > 0 is the
    # repeated-command (run / travel / rhack repeat) count the port has
    # no state for; < 0 is the number of turns the hero is IMMOBILISED,
    # which is what C's ``nomul(-n)`` callers produce (the ball-drag
    # delay hack.c 2984-2987, the crystal-ball gaze detect.c 1313, the
    # terrified-of-a-ghost priest.c 533, the monster paralysis
    # mcastu.c 764).  The writers go through core.hack.nomul (hack.c
    # 4160-4173) and its cancel twin core.hack.nomul_zero; the countdown
    # runs in core.step (C allmain.c 381-388: ``++gm.multi == 0`` ->
    # unmul) and the "You can move again." line is core.hack.unmul
    # (hack.c 4175-4208).
    multi: int = 0
    # C: `wizard` (decl.h) -- the wizard-mode flag.  The port has no
    # wizard-mode entry point, so this is always False in the demo; it
    # exists so the wizard-only arms (create_particular_parse's `*` /
    # `random` answer, read.c 3209-3211) read a real World field
    # instead of a constant.  No front-end sets it.
    wizard: bool = False
    # C: program_state.wizkit_wishing marks startup wishes.  It disables
    # wizard terrain wishes, but C still applies the glob weight cap to
    # Wizkit wishes (objnam.c 5097-5100); it is not a blanket wish abuse
    # bypass.  No front-end sets it yet.
    wizkit_wishing: bool = False
    # C: gm.multi_reason (decl.h 596) -- WHY the hero is immobile
    # ("paralyzed by a monster", "dragging an iron ball", ...).  C's
    # botl.h 173-175 reads it for the status line's parlyz / asleep
    # verdict; the port keeps the write so the readers can follow.
    multi_reason: str = ""
    # C: gn.nomovemsg (decl.h 661) -- the line unmul() prints when the
    # counter runs out.  None is C's NULL (which falls back to "You can
    # move again."), "" is C's SILENT setting (the ball drag, hack.c
    # 2987, and the gaze, detect.c 1315).
    nomovemsg: Optional[str] = None
    # C: gm.mswallower (the swallow wave, Wave 250) -- the swallower
    # whose gullet holds the hero right now (the display scratch C
    # gulpmu / gulpmm / mdamageu set around the hero damage; the port
    # keeps it on World per the all-state-in-World rule).  The id of
    # the monster whose u.ustuck the hero is (None when not swallowed).
    mswallower: Optional[str] = None
    # The swallowed-AT_BOOM containment flag (Wave 252): C's
    # corpse_chance (mon.c 3214-3236) answers FALSE WITHOUT calling
    # mon_explodes when a spore dies inside an engulfer -- the blast is
    # CONTAINED.  The port's death hook (rules.apply_damage ->
    # scrolls.monster_death_effects) fires BEFORE the caller's
    # corpse_chance runs, so the containment has to ride a flag the
    # caller (the swallowed-arm driver) sets and the hook honours.
    # Set by core.adarms.corpse_chance's swallowed arm; the hook
    # (scrolls.monster_death_effects) reads and CLEARS it.
    suppress_boom: bool = False
    # C: zap.c 6235-6237's file-static wish ring.  Per-game state, with
    # the same 20 optional slots and next-write index as core.wish.
    wish_history: List[Optional[str]] = field(default_factory=lambda: [None] * 20)
    wish_history_idx: int = 0
    # C: getpos.c's file-level statics (the coordinate prompt's callbacks,
    # hilite state, area-filter selection and cursor square) -- GetposState,
    # the role_state / u_init pattern.  Read and written by core.getpos.
    getpos_state: GetposState = field(default_factory=GetposState)
    # C: disp.botl (decl.h) -- the status-line redraw request.  The port's
    # front-end paints the status line every frame, but the flag preserves
    # the C state write for readers and for the later display port.
    botl_refresh: bool = False
    # C: gt.timer_base, ordered by absolute timeout; equal deadlines are LIFO.
    timers: List[Timer] = field(default_factory=list)
    # C: svt.timer_id (decl.c initializes it to 1); ids are never reused.
    timer_id: int = 1

    def new_id(self, prefix: str = "obj") -> str:
        """Allocate a fresh unique id (C: next_ident())."""
        self.ident += 1
        return f"{prefix}_{self.ident}"

    def __getstate__(self) -> dict:
        """The pickle state: the instance ``__dict__`` with
        ``getpos_state`` scrubbed to a clean ``GetposState()``.

        The prompt-scoped callables (``getpos_state.getvalid`` /
        ``.hilitefunc``) are closures installed only for the duration
        of a coordinate prompt and cannot always be pickled; a save
        never happens inside a prompt, so the pickle carries a fresh
        ``GetposState()`` (both fields ``None``) instead.  The live
        world is not touched: the returned dict is a shallow copy
        whose ``getpos_state`` slot is replaced, so the caller's
        prompt callables survive the save (PLAN-SAVE-RESTORE phase A).
        """
        state = dict(self.__dict__)
        state["getpos_state"] = GetposState()
        return state

    @property
    def hero(self) -> Monster:
        return self.actors["player"]

    @property
    def hero_or_none(self) -> Optional[Monster]:
        """The hero, or None while the game has not placed one yet.

        C's equivalent is the u.ux / u.uy pair: level 1 is generated
        (mklev()) before u_on_upstairs() puts the hero on the map, so
        every "is the hero in the way?" test during generation reads
        (0, 0) and answers "no" -- the same answer None gives here.
        The genesis (core.makemon / core.place / core.mkobj) is the
        one caller family that runs on both sides of that line.
        """
        return self.actors.get("player")

    @property
    def hero_ulevel(self) -> int:
        """C's u.ulevel, with C's value before the hero exists: 1.

        C inits u.ulevel to 1 in u_init() -- before the first mklev(),
        which is why a level-1 monster's hit points and enchantment
        rolls already see a level-1 adventurer.  The genesis reads this
        instead of you(World.hero).ulevel so it works during
        generation.
        """
        hero = self.hero_or_none
        return 1 if hero is None else you(hero).ulevel

    def monster_at(self, pos: Pos) -> Optional[Monster]:
        """First living actor on THIS level standing on `pos`, if any.
        The lev filter keeps other levels' actors out (decision 3: a
        missed filter is a cross-level ghost monster)."""
        return self.monster_at_lev(self.lev, pos)

    def monster_at_lev(self, lev: int, pos: Pos) -> Optional[Monster]:
        """First living actor on level `lev` standing on `pos` (C:
        MON_AT).  The one place the level-membership filter lives;
        monster_at() is the current-level form.  The level generators
        need the parameterised form: they place monsters on a level
        the hero is not standing on (core.place.goodpos).

        A long worm's TAIL square answers with the worm's own Monster:
        C's place_worm_seg() writes the worm's ``struct monst`` into
        ``level.monsters[x][y]``, so ``m_at()`` on a tail finds the
        worm (rm.h 520-533, and the reason wseg_at's
        ``m_at(x, y) == worm`` test works).  core.worm.worm_at is that
        lookup; the import is local because core.worm imports this
        module."""
        for m in self.actors.values():
            if m.alive and m.lev == lev and m.pos == pos:
                return m
        from .worm import worm_at  # local import: worm imports this module

        return worm_at(self, lev, pos)

    def items_at(self, pos: Pos) -> List[Item]:
        """Items lying on `pos` on THIS level (C: the
        svl.level.objects[x][y] chain; the lev filter keeps other
        levels' floor items out)."""
        return [
            it for it in self.items.values() if it.lev == self.lev and it.pos == pos
        ]
