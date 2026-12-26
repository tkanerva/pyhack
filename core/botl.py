"""The status line: the field / condition tables and the tty status lines
(port of src/botl.c).

C's botl.c has two halves and the port takes them in this order:

- the **data model** -- the ``BL_*`` field ids (botl.h 43-61), the 27
  ``initblstats[]`` field definitions, the 30 ``conditions[]`` rows with
  their ``BL_MASK_*`` bits and the ``condition_aliases[]`` groups, the
  ``condtests[]`` table, the ``terrain_descr[]`` names, and the pure
  helpers that read them (``get_strength_str``, ``xlev_to_rank`` /
  ``rank_to_xlev`` / ``rank_of``, ``percentage`` / ``exp_percentage``,
  ``bl_idx_to_fldname`` / ``fldname_to_bl_indx``, ``repad_with_dashes``,
  ``conditionbitmask2str`` / ``match_str2conditionbitmask`` /
  ``str2conditionbitmask``, ``botl_score``, ``describe_level``);
- the **status lines** -- ``do_statusline1`` (the hero's name, rank, the
  six characteristics, the alignment and, with the option, the score) and
  ``do_statusline2`` (the dungeon level and gold, HP / Pw / AC, the
  experience, the move counter and the status conditions).  These are
  the two lines ``ui/console.py`` paints under the map (C's tty status).

Tables the port homes elsewhere (one home per table, the C file named at
the site): ``enc_stat[]`` is ``core.invent.ENC_STAT`` (PLAN-INVENT),
``hu_stat[]`` is ``core.hunger.HU_STAT`` (eat.c, the C table is a
different file's), and ``title_to_mon`` is ``core.mondata.title_to_mon``
(the botl.c 367-399 function the earlier wave homed there).

The options C reads -- ``flags.showscore`` / ``showexp`` / ``time``
(and ``showvers``, whose arm is a ledger row below) -- are keyword
arguments with the tty's defaults: the port has no option system yet
(the ``options`` token), and parameters keep the two lines a pure
function of (world, flags).

The demo world carries no dungeon topology (core.worldgen's demo cave):
``depth()`` / ``deepest_lev_reached()`` have no answer there, so
``_depth`` / ``_deepest_reached`` fall back to the linear ``world.lev``
(the ``core.teleport._depth`` convention -- dnum 0 IS the main dungeon).

The ledger rows for the deferred half (the windowport status update and
the option-driven hilite machinery):

  SKIP: botl.c 39-45 — needs map-display — check_gold_symbol (the display's gold symbol set; the port's status line prints '$')
  SKIP: botl.c 252-294 — needs status-updates — bot / timebot (the disp.botl / iflags.status_updates redraw request; the port paints the status line every frame)
  SKIP: botl.c 480-615 — needs windowport — weapon_status / armor_status landed (the BL_WEAPON / BL_ARMOR strings); the windowport blstats double buffer that consumes them is the 961-1279 row
  SKIP: botl.c 961-1279 — needs status-hilite — bot_via_windowport (the windowport status update: the blstats double buffer, the condition mask, the hilite evaluation)
  SKIP: botl.c 1284-1454 — needs menu — stat_update_time / condopt / cond_cmp / menualpha_cmp / parse_cond_option / cond_menu (the condition menu)
  SKIP: botl.c 1459-1788 — needs status-hilite — opt_next_cond / eval_notify_windowport_field / evaluate_and_notify_windowport / status_initialize / status_finish / init_blstats (the blstats buffers)
  SKIP: botl.c 1808-1972 — needs status-hilite — compare_blstats / anything_to_s / s_to_anything (the hilite value diff and the anything formatter)
  SKIP: botl.c 2089-2125 — needs status-hilite — exp_percent_changing (the XP hilite rule re-check)
  SKIP: botl.c 2256-2570 — needs status-hilite — hilite_reset_needed / status_eval_next_unhilite / reset_status_hilites / noneoftheabove / get_hilite
  SKIP: botl.c 2575-3106 — needs status-hilite — split_clridx / parse_status_hl1 / is_ltgt_percentnumber / has_ltgt_percentnumber / is_fld_arrayvalues / query_arrayvalue / status_hilite_add_threshold / parse_status_hl2
  SKIP: botl.c 3108-3138 — needs menu — query_conditions (the condition picker menu)
  SKIP: botl.c 3232-3669 — needs status-hilite — parse_condition / clear_status_hilites / hlattr2attrname / the status_hilite_linestr gathers / status_hilite2str
  SKIP: botl.c 3671-4582 — needs menu — the status_hilite_menu_* entries / status_hilite_remove / status_hilites_viewall / all_options_statushilites / status_hilite_menu

Simplifications (documented, not bugs):

- ``do_statusline2``'s gold prefix is C's plain ``$``: the
  ``encglyph(objnum_to_glyph(GOLD_PIECE))`` branch (which the tty prints
  only via ``in_dumplog || invis_goldsym``) is the window-port encoding,
  which the port's display does not have yet (the ``map-display``
  token) -- so ``dx`` (the 9-char ``\\G`` overhang) is always 0;
- the ``svp.plname`` the first line starts with is the hero Monster's
  name (``_plname``): the port has no player-name system (the ``plname``
  token);
- ``describe_level``'s C int return is dropped -- every 5.0 caller
  discards it;
- the ``panic("bot2: second status line exceeds MAXCO")`` buffer guard
  has no counterpart (a Python string has no fixed width);
- ``botl_score``'s ``nowrap_add`` overflow wrap is a no-op for Python
  ints.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import List, Optional, Tuple

from .attrib import A_CHA, A_CON, A_DEX, A_INT, A_STR, A_WIS, STR18, acurr
from .dungeon import (
    deepest_lev_reached,
    endgamelevelname,
    in_endgame,
    in_quest,
    in_tutorial,
    is_knox,
)
from .experience import newuexp
from .hacklib import fuzzymatch, mungspaces
from .hunger import HU_STAT
from .invent import ENC_STAT, UNENCUMBERED, hidden_gold, money_cnt, near_capacity
from .monst import monname
from .monst_defs import A_CHAOTIC, A_NEUTRAL, MGender
from .objects import Prop
from .props import has_property
from .role import ROLES
from .rules import is_polymorphed
from .types import DLevel, HungerState, Monster, World, you
from .worn import hard_helmet, uac, which_armor

# ------------------------------------------------------------
# Constants (include/botl.h, global.h)
# ------------------------------------------------------------

# C: global.h -- the map's width; the status line's layout test reads
# COLNO because the tty status sits under the map (the port's maps are
# smaller, the terminal is still 80 columns wide).
COLNO = 80

# C: botl.h 36 -- the player-name length cap of the first status line.
BOTL_NSIZ = 16

# C: botl.h 261 -- the value buffer for a status field (title, level).
MAXVALWIDTH = 80


class BlField(IntEnum):
    """C: enum statusfields (botl.h 43-61) -- the status field ids.

    The three negative members are C's control values (the
    ``BL_CHARACTERISTICS`` alias of BL_STR..BL_CH, the reset / flush
    sentinels); ``MAXBLSTATS`` is the count, i.e. the table's length.
    """

    CHARACTERISTICS = -3
    RESET = -2
    FLUSH = -1
    TITLE = 0
    STR = 1
    DX = 2
    CO = 3
    IN = 4
    WI = 5
    CH = 6
    ALIGN = 7
    SCORE = 8
    CAP = 9
    GOLD = 10
    ENE = 11
    ENEMAX = 12
    XP = 13
    AC = 14
    HD = 15
    TIME = 16
    HUNGER = 17
    HP = 18
    HPMAX = 19
    LEVELDESC = 20
    EXP = 21
    CONDITION = 22
    WEAPON = 23
    ARMOR = 24
    TERRAIN = 25
    VERS = 26
    MAXBLSTATS = 27


MAXBLSTATS = int(BlField.MAXBLSTATS)


class AnyType(IntEnum):
    """C: enum any_types (wintype.h 43-64) -- what an ``anything`` slot
    holds.  The port keeps the ids because the table rows carry them."""

    VOID = 1
    OBJ = 2
    MONST = 3
    INT = 4
    CHAR = 5
    UCHAR = 6
    SCHAR = 7
    UINT = 8
    LONG = 9
    ULONG = 10
    IPTR = 11
    UPTR = 12
    LPTR = 13
    ULPTR = 14
    STR = 15
    NFUNC = 16
    MASK32 = 17
    INT16 = 18
    INVALID = 19


class BlCondition(IntEnum):
    """C: enum blconditions (botl.h 69-102) -- the condition ids, the
    index into CONDITIONS / CONDTESTS."""

    BAREH = 0
    BLIND = 1
    BUSY = 2
    CONF = 3
    DEAF = 4
    ELF_IRON = 5
    FLY = 6
    FOODPOIS = 7
    GLOWHANDS = 8
    GRAB = 9
    HALLU = 10
    HELD = 11
    ICY = 12
    INLAVA = 13
    LEV = 14
    PARLYZ = 15
    RIDE = 16
    SLEEPING = 17
    SLIME = 18
    SLIPPERY = 19
    STONE = 20
    STRNGL = 21
    STUN = 22
    SUBMERGED = 23
    TERMILL = 24
    TETHERED = 25
    TRAPPED = 26
    UNCONSC = 27
    WOUNDEDL = 28
    HOLDING = 29
    CONDITION_COUNT = 30


CONDITION_COUNT = int(BlCondition.CONDITION_COUNT)

# C: botl.h 107-136 -- the condition mask bits (one per blconditions id,
# in the same order).
BL_MASK_BAREH = 0x00000001
BL_MASK_BLIND = 0x00000002
BL_MASK_BUSY = 0x00000004
BL_MASK_CONF = 0x00000008
BL_MASK_DEAF = 0x00000010
BL_MASK_ELF_IRON = 0x00000020
BL_MASK_FLY = 0x00000040
BL_MASK_FOODPOIS = 0x00000080
BL_MASK_GLOWHANDS = 0x00000100
BL_MASK_GRAB = 0x00000200
BL_MASK_HALLU = 0x00000400
BL_MASK_HELD = 0x00000800
BL_MASK_ICY = 0x00001000
BL_MASK_INLAVA = 0x00002000
BL_MASK_LEV = 0x00004000
BL_MASK_PARLYZ = 0x00008000
BL_MASK_RIDE = 0x00010000
BL_MASK_SLEEPING = 0x00020000
BL_MASK_SLIME = 0x00040000
BL_MASK_SLIPPERY = 0x00080000
BL_MASK_STONE = 0x00100000
BL_MASK_STRNGL = 0x00200000
BL_MASK_STUN = 0x00400000
BL_MASK_SUBMERGED = 0x00800000
BL_MASK_TERMILL = 0x01000000
BL_MASK_TETHERED = 0x02000000
BL_MASK_TRAPPED = 0x04000000
BL_MASK_UNCONSC = 0x08000000
BL_MASK_WOUNDEDL = 0x10000000
BL_MASK_HOLDING = 0x20000000


# ------------------------------------------------------------
# The tables (botl.c 703-916)
# ------------------------------------------------------------


@dataclass(frozen=True)
class Condition:
    """C: struct conditions_t (botl.h 140-145) -- one status condition:
    its display ranking, its BL_MASK_* bit, the blconditions id and the
    three text widths (full / short / two-letter)."""

    ranking: int
    mask: int
    c: BlCondition
    text: Tuple[str, str, str]


CONDITIONS: Tuple[Condition, ...] = (
    Condition(20, BL_MASK_BAREH, BlCondition.BAREH, ("Bare", "Bar", "Bh")),
    Condition(10, BL_MASK_BLIND, BlCondition.BLIND, ("Blind", "Blnd", "Bl")),
    Condition(20, BL_MASK_BUSY, BlCondition.BUSY, ("Busy", "Bsy", "By")),
    Condition(10, BL_MASK_CONF, BlCondition.CONF, ("Conf", "Cnf", "Cf")),
    Condition(10, BL_MASK_DEAF, BlCondition.DEAF, ("Deaf", "Def", "Df")),
    Condition(15, BL_MASK_ELF_IRON, BlCondition.ELF_IRON, ("Iron", "Irn", "Fe")),
    Condition(10, BL_MASK_FLY, BlCondition.FLY, ("Fly", "Fly", "Fl")),
    Condition(6, BL_MASK_FOODPOIS, BlCondition.FOODPOIS, ("FoodPois", "Fpois", "Poi")),
    Condition(20, BL_MASK_GLOWHANDS, BlCondition.GLOWHANDS, ("Glow", "Glo", "Gl")),
    Condition(2, BL_MASK_GRAB, BlCondition.GRAB, ("Grab", "Grb", "Gr")),
    Condition(10, BL_MASK_HALLU, BlCondition.HALLU, ("Hallu", "Hal", "Hl")),
    Condition(20, BL_MASK_HELD, BlCondition.HELD, ("Held", "Hld", "Hd")),
    Condition(20, BL_MASK_ICY, BlCondition.ICY, ("Icy", "Icy", "Ic")),
    Condition(8, BL_MASK_INLAVA, BlCondition.INLAVA, ("InLava", "Lav", "La")),
    Condition(10, BL_MASK_LEV, BlCondition.LEV, ("Lev", "Lev", "Lv")),
    Condition(20, BL_MASK_PARLYZ, BlCondition.PARLYZ, ("Parlyz", "Para", "Par")),
    Condition(10, BL_MASK_RIDE, BlCondition.RIDE, ("Ride", "Rid", "Rd")),
    Condition(20, BL_MASK_SLEEPING, BlCondition.SLEEPING, ("Zzz", "Zzz", "Zz")),
    Condition(6, BL_MASK_SLIME, BlCondition.SLIME, ("Slime", "Slim", "Slm")),
    Condition(20, BL_MASK_SLIPPERY, BlCondition.SLIPPERY, ("Slip", "Slp", "Sl")),
    Condition(6, BL_MASK_STONE, BlCondition.STONE, ("Stone", "Ston", "Sto")),
    Condition(4, BL_MASK_STRNGL, BlCondition.STRNGL, ("Strngl", "Stngl", "Str")),
    Condition(10, BL_MASK_STUN, BlCondition.STUN, ("Stun", "Stun", "St")),
    Condition(15, BL_MASK_SUBMERGED, BlCondition.SUBMERGED, ("Submrg", "Subm", "Sm")),
    Condition(6, BL_MASK_TERMILL, BlCondition.TERMILL, ("TermIll", "Ill", "Ill")),
    Condition(20, BL_MASK_TETHERED, BlCondition.TETHERED, ("Teth", "Tth", "Te")),
    Condition(20, BL_MASK_TRAPPED, BlCondition.TRAPPED, ("Trap", "Trp", "Tr")),
    Condition(20, BL_MASK_UNCONSC, BlCondition.UNCONSC, ("Out", "Out", "KO")),
    Condition(20, BL_MASK_WOUNDEDL, BlCondition.WOUNDEDL, ("WLegs", "Leg", "Lg")),
    Condition(20, BL_MASK_HOLDING, BlCondition.HOLDING, ("UHold", "UHld", "UHd")),
)

# C: condition_aliases[] (botl.c 749-776) -- the named condition groups.
# Row 0 ("strangled") is a synonym for the "Strngl" condition text;
# conditionbitmask2str skips row 0 on purpose (C's loop starts at 1).
CONDITION_ALIASES: Tuple[Tuple[str, int], ...] = (
    ("strangled", BL_MASK_STRNGL),
    (
        "all",
        BL_MASK_BAREH
        | BL_MASK_BLIND
        | BL_MASK_BUSY
        | BL_MASK_CONF
        | BL_MASK_DEAF
        | BL_MASK_ELF_IRON
        | BL_MASK_FLY
        | BL_MASK_FOODPOIS
        | BL_MASK_GLOWHANDS
        | BL_MASK_GRAB
        | BL_MASK_HALLU
        | BL_MASK_HELD
        | BL_MASK_ICY
        | BL_MASK_INLAVA
        | BL_MASK_LEV
        | BL_MASK_PARLYZ
        | BL_MASK_RIDE
        | BL_MASK_SLEEPING
        | BL_MASK_SLIME
        | BL_MASK_SLIPPERY
        | BL_MASK_STONE
        | BL_MASK_STRNGL
        | BL_MASK_STUN
        | BL_MASK_SUBMERGED
        | BL_MASK_TERMILL
        | BL_MASK_TETHERED
        | BL_MASK_TRAPPED
        | BL_MASK_UNCONSC
        | BL_MASK_WOUNDEDL
        | BL_MASK_HOLDING,
    ),
    (
        "major_troubles",
        BL_MASK_FOODPOIS
        | BL_MASK_GRAB
        | BL_MASK_INLAVA
        | BL_MASK_SLIME
        | BL_MASK_STONE
        | BL_MASK_STRNGL
        | BL_MASK_TERMILL,
    ),
    (
        "minor_troubles",
        BL_MASK_BLIND
        | BL_MASK_CONF
        | BL_MASK_DEAF
        | BL_MASK_HALLU
        | BL_MASK_PARLYZ
        | BL_MASK_SUBMERGED
        | BL_MASK_STUN,
    ),
    ("movement", BL_MASK_LEV | BL_MASK_FLY | BL_MASK_RIDE),
    (
        "opt_in",
        BL_MASK_BAREH
        | BL_MASK_BUSY
        | BL_MASK_GLOWHANDS
        | BL_MASK_HELD
        | BL_MASK_ICY
        | BL_MASK_PARLYZ
        | BL_MASK_SLEEPING
        | BL_MASK_SLIPPERY
        | BL_MASK_SUBMERGED
        | BL_MASK_TETHERED
        | BL_MASK_TRAPPED
        | BL_MASK_UNCONSC
        | BL_MASK_WOUNDEDL
        | BL_MASK_HOLDING,
    ),
)


@dataclass(frozen=True)
class CondTest:
    """C: struct condtests_t (botl.h 148-155) -- one condition's option
    row: the blconditions id, the option name and whether the option is
    opt-in (C's ``enabled`` starts at ``not opt_in`` and the options
    change it; the runtime ``choice`` / ``test`` scratch is the options
    system's, unported)."""

    c: BlCondition
    useropt: str
    opt_in: bool


CONDTESTS: Tuple[CondTest, ...] = (
    CondTest(BlCondition.BAREH, "barehanded", True),
    CondTest(BlCondition.BLIND, "blind", False),
    CondTest(BlCondition.BUSY, "busy", True),
    CondTest(BlCondition.CONF, "conf", False),
    CondTest(BlCondition.DEAF, "deaf", False),
    CondTest(BlCondition.ELF_IRON, "iron", False),
    CondTest(BlCondition.FLY, "fly", False),
    CondTest(BlCondition.FOODPOIS, "foodPois", False),
    CondTest(BlCondition.GLOWHANDS, "glowhands", True),
    CondTest(BlCondition.GRAB, "grab", False),
    CondTest(BlCondition.HALLU, "hallucinat", False),
    CondTest(BlCondition.HELD, "held", True),
    CondTest(BlCondition.ICY, "ice", True),
    CondTest(BlCondition.INLAVA, "lava", False),
    CondTest(BlCondition.LEV, "levitate", False),
    CondTest(BlCondition.PARLYZ, "paralyzed", True),
    CondTest(BlCondition.RIDE, "ride", False),
    CondTest(BlCondition.SLEEPING, "sleep", True),
    CondTest(BlCondition.SLIME, "slime", False),
    CondTest(BlCondition.SLIPPERY, "slip", True),
    CondTest(BlCondition.STONE, "stone", False),
    CondTest(BlCondition.STRNGL, "strngl", False),
    CondTest(BlCondition.STUN, "stun", False),
    CondTest(BlCondition.SUBMERGED, "submerged", True),
    CondTest(BlCondition.TERMILL, "termIll", False),
    CondTest(BlCondition.TETHERED, "tethered", True),
    CondTest(BlCondition.TRAPPED, "trap", True),
    CondTest(BlCondition.UNCONSC, "unconscious", True),
    CondTest(BlCondition.WOUNDEDL, "woundedlegs", True),
    CondTest(BlCondition.HOLDING, "holding", True),
)


@dataclass(frozen=True)
class IstatDef:
    """C: one ``initblstats[]`` row (botl.c 703-741) -- the field's
    name, its printf format, the ``anything`` type, the value width, the
    ``idxmax`` (the max field it pairs with, BL_FLUSH when none) and the
    BL_* id.  C's runtime ``struct istat_s`` adds the value slots and the
    hilite pointers (the blstats buffers -- ledger row above)."""

    fldname: str
    fldfmt: str
    anytype: AnyType
    valwidth: int
    fld: BlField
    idxmax: BlField = BlField.FLUSH


BLSTATS: Tuple[IstatDef, ...] = (
    IstatDef("title", "%s", AnyType.STR, MAXVALWIDTH, BlField.TITLE),
    IstatDef("strength", " St:%s", AnyType.INT, 10, BlField.STR),
    IstatDef("dexterity", " Dx:%s", AnyType.INT, 10, BlField.DX),
    IstatDef("constitution", " Co:%s", AnyType.INT, 10, BlField.CO),
    IstatDef("intelligence", " In:%s", AnyType.INT, 10, BlField.IN),
    IstatDef("wisdom", " Wi:%s", AnyType.INT, 10, BlField.WI),
    IstatDef("charisma", " Ch:%s", AnyType.INT, 10, BlField.CH),
    IstatDef("alignment", " %s", AnyType.STR, 20, BlField.ALIGN),
    IstatDef("score", " S:%s", AnyType.LONG, 30, BlField.SCORE),
    IstatDef("carrying-capacity", " %s", AnyType.INT, 20, BlField.CAP),
    IstatDef("gold", " %s", AnyType.LONG, 40, BlField.GOLD),
    IstatDef("power", " Pw:%s", AnyType.INT, 10, BlField.ENE, BlField.ENEMAX),
    IstatDef("power-max", "(%s)", AnyType.INT, 10, BlField.ENEMAX),
    IstatDef("experience-level", " Xp:%s", AnyType.INT, 10, BlField.XP, BlField.XP),
    IstatDef("armor-class", " AC:%s", AnyType.INT, 10, BlField.AC),
    IstatDef("HD", " HD:%s", AnyType.INT, 10, BlField.HD),
    IstatDef("time", " T:%s", AnyType.LONG, 30, BlField.TIME),
    IstatDef("hunger", " %s", AnyType.INT, 20, BlField.HUNGER),
    IstatDef("hitpoints", " HP:%s", AnyType.INT, 10, BlField.HP, BlField.HPMAX),
    IstatDef("hitpoints-max", "(%s)", AnyType.INT, 10, BlField.HPMAX),
    IstatDef("dungeon-level", "%s", AnyType.STR, MAXVALWIDTH, BlField.LEVELDESC),
    IstatDef("experience", "/%s", AnyType.LONG, 30, BlField.EXP, BlField.EXP),
    IstatDef("condition", "%s", AnyType.MASK32, 0, BlField.CONDITION),
    IstatDef("version", " %s", AnyType.STR, MAXVALWIDTH, BlField.VERS),
    IstatDef("weapon", " %s", AnyType.STR, 20, BlField.WEAPON),
    IstatDef("armor", " %s", AnyType.STR, 20, BlField.ARMOR),
    IstatDef("terrain", " %s", AnyType.STR, 20, BlField.TERRAIN),
)

# C: fieldids_alias[] (botl.c 2186-2212) -- the option's field-name
# aliases (the status hilite option reads them through
# fldname_to_bl_indx).
FIELDIDS_ALIAS: Tuple[Tuple[str, BlField], ...] = (
    ("characteristics", BlField.CHARACTERISTICS),
    ("encumbrance", BlField.CAP),
    ("experience-points", BlField.EXP),
    ("dx", BlField.DX),
    ("co", BlField.CO),
    ("con", BlField.CO),
    ("points", BlField.SCORE),
    ("cap", BlField.CAP),
    ("pw", BlField.ENE),
    ("pw-max", BlField.ENEMAX),
    ("xl", BlField.XP),
    ("xplvl", BlField.XP),
    ("ac", BlField.AC),
    ("hit-dice", BlField.HD),
    ("turns", BlField.TIME),
    ("hp", BlField.HP),
    ("hp-max", BlField.HPMAX),
    ("dgn", BlField.LEVELDESC),
    ("xp", BlField.EXP),
    ("exp", BlField.EXP),
    ("flags", BlField.CONDITION),
)

# C: terrain_descr[] (botl.c 863-916) -- indexed by iflags.terrain_typ
# (the windowport BL_TERRAIN field's text).
TERRAIN_DESCR: Tuple[str, ...] = (
    "Stone",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Wall",
    "Portcullis",
    "Tree",
    "Wall",
    "Stone",
    "Pool",
    "Moat",
    "Water",
    "(gap)",
    "Lava",
    "LavaWall",
    "Bars",
    "Doorway",
    "Corridor",
    "Room",
    "Stairs",
    "Ladder",
    "Fountain",
    "Throne",
    "Sink",
    "Grave",
    "Altar",
    "Ice",
    "Bridge",
    "Air",
    "Cloud",
    "",
    "Wall",
    "Floor",
    "Ground",
    "Open-door",
    "Shut-door",
    "Swamp",
    "Submerged",
    "Sea",
    "WaterWall",
)


# ------------------------------------------------------------
# The characteristic / rank helpers (botl.c 20-415)
# ------------------------------------------------------------


def get_strength_str(mon: Monster) -> str:
    """C: get_strength_str (botl.c 20-37) -- the strength text the first
    status line prints: a plain number up to 18, "18/xx" in the 18/xx
    band, "18/**" at 18/100 and the 19..25 raw number above it."""
    st = acurr(mon, A_STR)
    if st > 18:
        if st > STR18(100):
            return f"{st - 100:2d}"
        if st < STR18(100):
            return f"18/{st - 18:02d}"
        return "18/**"
    return f"{st}"


def xlev_to_rank(xlev: int) -> int:
    """C: xlev_to_rank (botl.c 297-311) -- experience level 1..30 to the
    rank index 0..8 (1..2 => 0, 3..5 => 1, 6..9 => 2, ... 30 => 8)."""
    if xlev <= 2:
        return 0
    if xlev <= 30:
        return (xlev + 2) // 4
    return 8


def rank_to_xlev(rank: int) -> int:
    """C: rank_to_xlev (botl.c 313-329) -- the rank index 0..8 to the
    LOW end of its experience-level band (0 => 1, 1 => 3, 2 => 6, ...)."""
    if rank < 1:
        return 1
    if rank < 2:
        return 3
    if rank < 8:
        return rank * 4 - 2
    return 30


def rank_of(world: World, lev: int, monnum: int, female: bool) -> str:
    """C: rank_of (botl.c 331-358) -- the rank title of experience level
    ``lev`` for the role whose ``mnum`` is ``monnum`` (the hero's role
    when no role matches, C's ``&gu.urole``).

    The walk is C's: from ``xlev_to_rank(lev)`` down to 0, the female
    form first when ``female`` (a role's ``rank[i].f`` is None when the
    title has no female spelling), then the male; then the role's name.
    """
    role = None
    for r in ROLES:
        if r.mnum == monnum:
            role = r
            break
    if role is None:
        role = ROLES[world.hero_role]
    i = xlev_to_rank(lev)
    while i >= 0:
        title = role.rank[i]
        if female and title.f is not None:
            return title.f
        if title.m:
            return title.m
        i -= 1
    if female and role.name.f is not None:
        return role.name.f
    if role.name.m:
        return role.name.m
    return "Player"


def hero_rank(world: World) -> str:
    """C: rank() (botl.c 360-364) -- the hero's own rank title:
    ``rank_of(u.ulevel, Role_switch, flags.female)``."""
    hero = world.hero
    return rank_of(world, you(hero).ulevel, ROLES[world.hero_role].mnum, hero.female)


def max_rank_sz(world: World) -> int:
    """C: max_rank_sz (botl.c 401-415) -- the longest rank title of the
    hero's role (C caches it in ``gm.mrank_sz``; the port computes it,
    the table is nine rows)."""
    role = ROLES[world.hero_role]
    longest = 0
    for r in role.rank[:9]:
        if r.m and len(r.m) > longest:
            longest = len(r.m)
        if r.f and len(r.f) > longest:
            longest = len(r.f)
    return longest


# ------------------------------------------------------------
# The percentage helpers (botl.c 1975-2085)
# ------------------------------------------------------------


def _cdiv(a: int, b: int) -> int:
    """C integer division: truncates toward zero (Python's ``//``
    floors, which differs for a negative numerator)."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def percentage(value: int, maxval: int) -> int:
    """C: percentage (botl.c 1976-2047) -- the integer percentage
    ``100 * value / maxval``, with C's "no zero from a non-zero input"
    rule (the truncating division of an integer percentage must not read
    as 0% while the value is still alive)."""
    result = 0
    if maxval:
        result = _cdiv(100 * value, maxval)
        if result == 0 and value != 0:
            result = 1
    return result


def exp_percentage(world: World) -> int:
    """C: exp_percentage (botl.c 2051-2085) -- the experience percentage
    within the current level band (``uexp - newuexp(ulevel - 1)`` over
    the band's width), 0 at level 30 and 100 at one short of the next
    threshold (C's special case: the state a level drain leaves)."""
    hero = world.hero
    ulev = you(hero).ulevel
    if ulev >= 30:
        return 0
    curlvlstart = newuexp(ulev - 1)
    exp_val = you(hero).uexp - curlvlstart
    nxt_exp_val = newuexp(ulev) - curlvlstart
    if exp_val == nxt_exp_val - 1:
        return 100
    return percentage(exp_val, nxt_exp_val)


def stat_cap_indx(world: World) -> int:
    """C: stat_cap_indx (botl.c 2130-2141) -- the encumbrance index the
    interface reads (C's blstats BL_CAP slot; the port's is the computed
    ``near_capacity``, C's non-hilite arm)."""
    return near_capacity(world.hero)


def stat_hunger_indx(world: World) -> int:
    """C: stat_hunger_indx (botl.c 2145-2156) -- the hunger index the
    interface reads (C's blstats BL_HUNGER slot; the port's is the
    computed ``u.uhs``, C's non-hilite arm)."""
    return int(you(world.hero).uhs)


# ------------------------------------------------------------
# The field-name / condition-name helpers (botl.c 2158-2254, 3140-3230)
# ------------------------------------------------------------


def bl_idx_to_fldname(idx: int) -> Optional[str]:
    """C: bl_idx_to_fldname (botl.c 2159-2165) -- the field name of a
    BL_* index, None out of range."""
    if 0 <= idx < MAXBLSTATS:
        return BLSTATS[idx].fldname
    return None


def fldname_to_bl_indx(name: str) -> BlField:
    """C: fldname_to_bl_indx (botl.c 2220-2254) -- a field name (or
    alias, or an unambiguous prefix) to its BL_* id; BL_FLUSH when there
    is no single match (C's ``nmatches == 1`` gate)."""
    fld = BlField.FLUSH
    nmatches = 0
    if name:
        for row in BLSTATS:
            if fuzzymatch(row.fldname, name, " -_", True):
                fld = row.fld
                nmatches += 1
        if not nmatches:
            for alias, alias_fld in FIELDIDS_ALIAS:
                if fuzzymatch(alias, name, " -_", True):
                    fld = alias_fld
                    nmatches += 1
        if not nmatches:
            n = len(name)
            for row in BLSTATS:
                if row.fldname[:n].lower() == name.lower():
                    fld = row.fld
                    nmatches += 1
    return fld if nmatches == 1 else BlField.FLUSH


def repad_with_dashes(inoutbuf: str) -> str:
    """C: repad_with_dashes (botl.c 2169-2178) -- the hitpointbar's
    padding fix: every pair of trailing spaces becomes space+dash,
    walking in twos from the end."""
    buf = list(inoutbuf)
    p = len(buf)
    while p >= 2 and buf[p - 1] == " " and buf[p - 2] == " ":
        buf[p - 1] = "-"
        p -= 2
    return "".join(buf)


def conditionbitmask2str(mask: int) -> str:
    """C: conditionbitmask2str (botl.c 3140-3168) -- a BL_MASK_* bitmask
    to its text: the alias name when the mask is exactly an alias group
    (C's loop skips row 0, "strangled"), else the condition texts joined
    with '+', else "" for no bits."""
    if not mask:
        return ""
    alias = None
    for alias_id, alias_mask in CONDITION_ALIASES[1:]:
        if alias_mask == mask:
            alias = alias_id
    parts = [cond.text[0] for cond in CONDITIONS if cond.mask & mask]
    if not parts:
        return ""
    if alias is not None:
        return alias
    return "+".join(parts)


def match_str2conditionbitmask(text: str) -> int:
    """C: match_str2conditionbitmask (botl.c 3170-3206) -- one condition
    name to its mask: the canonical texts first (fuzzymatch, ignoring
    ' ', '-' and '_', case-blind), then the alias ids, then a prefix of
    an alias id (strncmpi).  0 for no match (C also returns the mask it
    has accumulated -- 0)."""
    mask = 0
    if text:
        nmatches = 0
        for cond in CONDITIONS:
            if fuzzymatch(cond.text[0], text, " -_", True):
                mask |= cond.mask
                nmatches += 1
        if not nmatches:
            for alias_id, alias_mask in CONDITION_ALIASES:
                if fuzzymatch(alias_id, text, " -_", True):
                    mask |= alias_mask
                    nmatches += 1
        if not nmatches:
            n = len(text)
            for alias_id, alias_mask in CONDITION_ALIASES:
                if alias_id[:n].lower() == text.lower():
                    mask |= alias_mask
                    nmatches += 1
    return mask


_MAX_SUBFIELDS = 16


def _splitsubfields(text: str, maxsf: int = 0) -> Optional[List[str]]:
    """C: splitsubfields (botl.c 2687-2727) -- split on '+' or '&', at
    most MAX_SUBFIELDS pieces; None when C answers -1 (over the cap)."""
    if text is None:
        return []
    limit = _MAX_SUBFIELDS if maxsf == 0 else min(maxsf, _MAX_SUBFIELDS)
    if "+" not in text and "&" not in text:
        return [text]
    parts: List[str] = []
    start = 0
    sf = 0
    c = 0
    while c < len(text) and sf < limit:
        if text[c] in "&+":
            parts.append(text[start:c])
            start = c + 1
            sf += 1
        c += 1
    if sf >= limit - 1:
        return None
    if c == len(text) and c != start:
        parts.append(text[start:])
    return parts


def str2conditionbitmask(text: str) -> int:
    """C: str2conditionbitmask (botl.c 3208-3230) -- a '+'-separated
    condition list ("stone+slime+foodPois") to a mask; 0 when any piece
    is unknown (C also config_error_add()s the text)."""
    subfields = _splitsubfields(text, len(CONDITIONS))
    if not subfields:
        return 0
    mask = 0
    for sf in subfields:
        bm = match_str2conditionbitmask(sf)
        if not bm:
            return 0
        mask |= bm
    return mask


# ------------------------------------------------------------
# The score and the level name (botl.c 417-476)
# ------------------------------------------------------------


def _depth(world: World, lev: DLevel) -> int:
    """C: depth(&lev) with the port's topology-less fallback: a world
    without a topology (the demo cave) is dungeon 0's linear stack, so
    the dlevel IS the depth (the core.teleport._depth convention)."""
    if world.dungeons and 0 <= lev.dnum < len(world.dungeons):
        return world.dungeons[lev.dnum].depth_start + lev.dlevel - 1
    return lev.dlevel


def _deepest_reached(world: World) -> int:
    """C: deepest_lev_reached(FALSE), with the port's topology-less
    fallback: the demo cave keeps no ``dunlev_ureached`` (it has no
    topology rows at all), so the hero's own depth stands in."""
    if not world.dungeons:
        return _depth(world, world.uz)
    return deepest_lev_reached(world, False)


def _dname(world: World, dnum: int) -> str:
    """C: svd.dungeons[dnum].dname -- "" for a world without a topology."""
    if 0 <= dnum < len(world.dungeons):
        return world.dungeons[dnum].name
    return ""


def botl_score(world: World) -> int:
    """C: botl_score (botl.c 418-436) -- the SCORE_ON_BOTL number:
    ``urexp`` plus the carried gold net of the starting purse
    (``umoney0``, floored at 0) plus the depth bonus (50 per level, a
    1000-per-level kick past depth 20 and a flat 10000 past 30).

    C's ``nowrap_add`` overflow wrap is a no-op for Python ints."""
    hero = world.hero
    deepest = _deepest_reached(world)
    umoney = money_cnt(hero) + hidden_gold(world, hero, False)
    umoney -= you(hero).umoney0
    if umoney < 0:
        umoney = 0
    if deepest > 30:
        depthbonus = 50 * (deepest - 1) + 10000
    elif deepest > 20:
        depthbonus = 50 * (deepest - 1) + 1000 * (deepest - 20)
    else:
        depthbonus = 50 * (deepest - 1)
    return you(hero).urexp + umoney + depthbonus


def weapon_status(world: World) -> str:
    """C: weapon_status (botl.c 481-555) -- the BL_WEAPON status
    string for the windowport status: no weapon is "Empty-hnd"
    (gloves), "Bare-hnds" (a humanoid hero) or "No-weapon"; two-
    weapon combat is "Dual-weps" ("Dual+joust" when mounted with a
    lance); a mounted lance is "joust"; an aklys is "aklys"; a
    sword is "sword"; the P_QUARTERSTAFF / P_MORNING_STAR /
    P_POLEARMS / P_UNICORN_HORN skills shorten to staff / mrng-star
    / pole / unihorn, everything else goes through ``weapon_descr``
    (with the cream-pie ``food`` -> ``pie`` fix).  A bimanual weapon
    or weptool gets the ``2H-`` prefix (not for a ``2``-leading or
    ``two``-leading name), then the first letter is capitalised and
    embedded spaces become dashes.  The ``u.usteed`` / ``humanoid``
    reads are the port's ``you(hero).usteed`` / ``mondata.humanoid``
    (a hero with no ``mdata`` row is not humanoid -- the port's
    demo hero is a bare Monster, so the "No-weapon" arm answers).

    The ``2H-`` prefix test reads the *res* string, exactly as C
    does (``*res != '2' && strncmpi(res, "two", 3)``); the space
    substitution runs last, so a ``2H-`` prefix is never itself
    rewritten."""
    from .hacklib_inflection import upstart
    from .mondata import humanoid
    from .objects import ObjClass, ObjType
    from .objects_defs import Skill
    from .objects_defs import W_ARMG, W_SWAPWEP, W_WEP
    from .weapon import bimanual, is_sword, is_weptool, weapon_descr, weapon_type

    hero = world.hero
    uwep = which_armor(world, hero, W_WEP)
    if uwep is None:
        if which_armor(world, hero, W_ARMG) is not None:
            return "Empty-hnd"
        if hero.mdata is not None and humanoid(hero.mdata):
            return "Bare-hnds"
        return "No-weapon"
    if you(hero).twoweap:
        res = "Dual-weps"
        uswapwep = which_armor(world, hero, W_SWAPWEP)
        if you(hero).usteed and (
            weapon_type(uwep) == int(Skill.P_LANCE)
            or (uswapwep is not None and weapon_type(uswapwep) == int(Skill.P_LANCE))
        ):
            res = "Dual+joust"
        return res
    skill = weapon_type(uwep)
    if you(hero).usteed and skill == int(Skill.P_LANCE):
        res = "joust"
    elif uwep.otyp == int(ObjType.AKLYS):
        res = "aklys"
    elif is_sword(uwep):
        res = "sword"
    else:
        if skill == int(Skill.P_QUARTERSTAFF):
            res = "staff"
        elif skill == int(Skill.P_MORNING_STAR):
            res = "mrng-star"
        elif skill == int(Skill.P_POLEARMS):
            res = "pole"
        elif skill == int(Skill.P_UNICORN_HORN):
            res = "unihorn"
        else:
            res = weapon_descr(uwep)
            if res.lower() == "food" and uwep.otyp == int(ObjType.CREAM_PIE):
                res = "pie"
    if (
        (uwep.oclass == int(ObjClass.WEAPON) or is_weptool(uwep))
        and bimanual(uwep)
        and res[0] != "2"
        and not res.lower().startswith("two")
    ):
        # C 544-548: Strcat(outbuf, "2H-"), then highc on the first
        # letter of the name itself (p = eos(outbuf) points past the
        # prefix), then the space substitution over the whole string.
        res = "2H-" + upstart(res)
    else:
        res = upstart(res)
    return res.replace(" ", "-")


def armor_status(world: World) -> str:
    """C: armor_status (botl.c 559-615) -- the BL_ARMOR status
    string: ``naked`` when nothing is worn; with exactly one piece,
    the spelled-out name (gloves / cloak / suit / shirt /
    ``helm_simple_name`` for a hat or helm / boots / shield); with
    more than one, the single-letter code in C's order (G gloves,
    C cloak, A suit, U shirt, H hat/helm, B boots, S shield).
    Then the MC hint: a ``+`` is appended when a ring of protection,
    an amulet of guarding, a cloak of protection, the Mitre of
    Holiness or the Tsurugi of Muramasa is worn (the artifact half
    is a named skip -- the port has no artifacts), and the result
    is ``upstart``-ed.

    The single helm is a hat or a helm by ``helm_simple_name`` (C 574),
    which is ``hard_helmet``'s answer -- ``!hard_helmet(helmet) ? "hat"
    : "helm"`` (objnam.c 5547-5562), the same helper the port already
    uses elsewhere (core.worn.hard_helmet); the item's NAME is not the
    test (an elven leather helm is a "hat" to C, a dwarvish iron helm a
    "helm")."""
    from .hacklib_inflection import upstart
    from .objects_defs import W_ARM, W_ARMC, W_ARMF, W_ARMG, W_ARMH, W_ARMS, W_ARMU

    hero = world.hero
    slots = (
        (W_ARMG, "gloves", "G"),
        (W_ARMC, "cloak", "C"),
        (W_ARM, "suit", "A"),
        (W_ARMU, "shirt", "U"),
        (W_ARMH, "hat", "H"),
        (W_ARMF, "boots", "B"),
        (W_ARMS, "shield", "S"),
    )
    worn = [
        (mask, name, code)
        for mask, name, code in slots
        if which_armor(world, hero, mask) is not None
    ]
    if not worn:
        res = "naked"
    elif len(worn) == 1:
        _mask, name, _code = worn[0]
        if _mask == W_ARMH:
            # C 574: helm_simple_name(uarmh) -- hat vs helm is
            # hard_helmet's verdict, not the item's name.
            hat = which_armor(world, hero, W_ARMH)
            name = "helm" if hard_helmet(hat) else "hat"
        res = name
    else:
        res = "".join(code for _mask, _name, code in worn)
    if _mc_augmented(world, hero):
        res += "+"
    return upstart(res)


def _mc_augmented(world: World, hero) -> bool:
    """C: armor_status's MC hint (botl.c 606-612) -- a ring of
    protection (either hand), an amulet of guarding, a cloak of
    protection, the Mitre of Holiness or the Tsurugi of Muramasa.
    The artifact half is a named skip (the port has no artifacts);
    the otyp half reads the worn items.  C tests ``uright`` and
    ``uleft`` separately (two rings; both slots must be read), so the
    scan is per-slot rather than over the combined W_RING mask."""
    from .objects import ObjType
    from .objects_defs import W_AMUL, W_ARMC, W_RINGL, W_RINGR

    for mask in (W_RINGL, W_RINGR):
        item = which_armor(world, hero, mask)
        if item is not None and item.otyp == int(ObjType.RIN_PROTECTION):
            return True
    item = which_armor(world, hero, W_AMUL)
    if item is not None and item.otyp == int(ObjType.AMULET_OF_GUARDING):
        return True
    item = which_armor(world, hero, W_ARMC)
    if item is not None and item.otyp == int(ObjType.CLOAK_OF_PROTECTION):
        return True
    return False


def describe_level(world: World, dflgs: int = 0) -> str:
    """C: describe_level (botl.c 440-476) -- the name of the level:
    "Dlvl:n" (the status line), "Home n" on the Quest, the plane's name
    in the endgame, the dungeon's name on Knox; ``dflgs`` 1 appends a
    trailing space and 2 names the branch the livelog way ("level n,
    <dungeon>").  The C int return is dropped (every caller discards
    it)."""
    addspace = (dflgs & 1) != 0
    addbranch = (dflgs & 2) != 0
    uz = world.uz
    if is_knox(world):
        buf = _dname(world, uz.dnum)
        addbranch = False
    elif in_quest(world):
        buf = f"Home {uz.dlevel}"
    elif in_endgame(world):
        buf = endgamelevelname(_depth(world, uz))
        if not addbranch:
            buf = buf.replace("Plane of ", "", 1)
        addbranch = False
    else:
        if not addbranch:
            buf = (
                f"{'Tutorial' if in_tutorial(world) else 'Dlvl'}:{_depth(world, uz):<2}"
            )
        else:
            buf = f"level {_depth(world, uz)}"
    if addbranch:
        buf += f", {_dname(world, uz.dnum)}"
        buf = buf.replace("The ", "the ", 1)
    if addspace:
        buf += " "
    return buf


# ------------------------------------------------------------
# The two tty status lines (botl.c 47-250)
# ------------------------------------------------------------


def _plname(world: World) -> str:
    """C: svp.plname, the player's name.  The port has no player-name
    system (the ``plname`` token), so the hero Monster's own name is the
    stand-in -- the demo's "Hero"."""
    return world.hero.name


def do_statusline1(world: World, showscore: bool = False) -> str:
    """C: do_statusline1 (botl.c 47-98) -- the first status line: the
    hero's name and rank (or the polymorphed form's name), padded to the
    role's longest rank title + 15, then the six characteristics, the
    alignment and (with ``showscore``) the score.

    Simplifications: C's ``suppress_map_output()`` early-out (the empty
    line while saving) has no port counterpart, and the leading
    ``svp.plname`` is the hero's Monster name (see ``_plname``)."""
    hero = world.hero
    name = _plname(world)
    if name and "a" <= name[0] <= "z":
        name = name[0].upper() + name[1:]
    name = name[:BOTL_NSIZ]
    buf = name + " the "
    if is_polymorphed(hero):
        # C: pmname(&mons[u.umonnum], Ugender) then a first-letter
        # capitalisation of every word
        form_row = hero.mdata
        assert form_row is not None, "polymorphed hero without a form row"
        form = monname(form_row, MGender.FEMALE if hero.female else MGender.MALE)
        buf += " ".join(w[:1].upper() + w[1:] for w in form.split(" "))
    else:
        buf += hero_rank(world)
    buf += "  "
    pad = max_rank_sz(world) + 15 - len(buf)
    if pad > 0:
        buf += " " * pad
    buf += (
        f"St:{get_strength_str(hero)} Dx:{acurr(hero, A_DEX)}"
        f" Co:{acurr(hero, A_CON)} In:{acurr(hero, A_INT)}"
        f" Wi:{acurr(hero, A_WIS)} Ch:{acurr(hero, A_CHA)}"
    )
    if world.hero_align == A_CHAOTIC:
        buf += "  Chaotic"
    elif world.hero_align == A_NEUTRAL:
        buf += "  Neutral"
    else:
        buf += "  Lawful"
    if showscore:
        buf += f" S:{botl_score(world)}"
    return buf


def do_statusline2(world: World, showexp: bool = False, showtime: bool = True) -> str:
    """C: do_statusline2 (botl.c 100-250) -- the second status line: the
    dungeon level and gold, HP / Pw / AC, the experience (HD for a
    polymorphed hero), the move counter and the status conditions,
    worst-first.

    The width-driven reordering is C's: when the whole line does not fit
    in COLNO the least important pieces move to the end (and the line
    gets C's mungspaces squeeze).  ``showexp`` / ``showtime`` are the C
    flags; the ``showvers`` arm is a ledger row (no version string)."""
    hero = world.hero
    # SKIP: botl.c 179-184 — needs poison — do_statusline2's Sick texts (C's u.usick_type split into SICK_VOMITABLE / SICK_NONVOMITABLE; the port has Prop.SICK only)
    # SKIP: botl.c 209-213 — needs version — do_statusline2's showvers arm (status_version; the port has no version string)
    dloc = describe_level(world, 1)  # includes at least one trailing space
    money = money_cnt(hero)
    if money < 0:
        money = 0
    # C: the gold glyph is '$' when in_dumplog / invis_goldsym, else the
    # encoded glyph (the window-port form the port has not got)
    dloc += f"$:{min(money, 999999):<2}"

    hp = hero.hp
    hpmax = hero.max_hp
    if hp < 0:
        hp = 0
    hlth = (
        f"HP:{min(hp, 9999)}({min(hpmax, 9999)})"
        f" Pw:{min(you(hero).uen, 9999)}({min(you(hero).uenmax, 9999)})"
        f" AC:{uac(world, hero):<2}"
    )

    if is_polymorphed(hero):
        form_row = hero.mdata
        assert form_row is not None, "polymorphed hero without a form row"
        expr = f"HD:{form_row.mlevel}"
    elif showexp:
        expr = f"Xp:{you(hero).ulevel}/{you(hero).uexp}"
    else:
        expr = f"Xp:{you(hero).ulevel}"

    tmmv = f"T:{world.turn}" if showtime else ""

    cond = ""
    if has_property(world, hero, Prop.STONED):
        cond += " Stone"
    if has_property(world, hero, Prop.SLIMED):
        cond += " Slime"
    if has_property(world, hero, Prop.STRANGLED):
        cond += " Strngl"
    if has_property(world, hero, Prop.SICK):
        # C splits on u.usick_type (SICK_VOMITABLE "FoodPois" /
        # SICK_NONVOMITABLE "TermIll"): the port has no such field yet
        # (ledger row above)
        pass
    if you(hero).uhs != HungerState.NOT_HUNGRY:
        cond += f" {HU_STAT[int(you(hero).uhs)]}"
    cap = near_capacity(hero)
    if cap > UNENCUMBERED:
        cond += f" {ENC_STAT[cap]}"
    if has_property(world, hero, Prop.BLINDED):
        cond += " Blind"
    if has_property(world, hero, Prop.DEAF):
        cond += " Deaf"
    if has_property(world, hero, Prop.STUNNED):
        cond += " Stun"
    if has_property(world, hero, Prop.CONFUSION):
        cond += " Conf"
    if has_property(world, hero, Prop.HALLUC):
        cond += " Hallu"
    # levitation and flying are mutually exclusive; riding is not
    if has_property(world, hero, Prop.LEVITATION):
        cond += " Lev"
    if has_property(world, hero, Prop.FLYING):
        cond += " Fly"
    if you(hero).usteed:
        cond += " Ride"

    dln, hln, xln, tln, cln = len(dloc), len(hlth), len(expr), len(tmmv), len(cond)
    if dln + 1 + hln + 1 + xln + 1 + tln + 1 + cln <= COLNO:
        return f"{dloc} {hlth} {expr} {tmmv} {cond}"
    if dln + 1 + hln + 1 + xln + 1 + cln <= COLNO:
        line = f"{dloc} {hlth} {expr} {cond} {tmmv}"
    elif dln + 1 + hln + 1 + cln <= COLNO:
        line = f"{dloc} {hlth} {cond} {expr} {tmmv}"
    else:
        line = f"{hlth} {cond} {dloc} {expr} {tmmv}"
    # only two or three consecutive spaces available to squeeze out
    return mungspaces(line)


__all__ = [
    "BlField",
    "AnyType",
    "BlCondition",
    "MAXBLSTATS",
    "CONDITION_COUNT",
    "Condition",
    "CONDITIONS",
    "CONDITION_ALIASES",
    "CondTest",
    "CONDTESTS",
    "IstatDef",
    "BLSTATS",
    "FIELDIDS_ALIAS",
    "TERRAIN_DESCR",
    "COLNO",
    "BOTL_NSIZ",
    "MAXVALWIDTH",
    "get_strength_str",
    "xlev_to_rank",
    "rank_to_xlev",
    "rank_of",
    "hero_rank",
    "max_rank_sz",
    "percentage",
    "exp_percentage",
    "stat_cap_indx",
    "stat_hunger_indx",
    "bl_idx_to_fldname",
    "fldname_to_bl_indx",
    "repad_with_dashes",
    "conditionbitmask2str",
    "match_str2conditionbitmask",
    "str2conditionbitmask",
    "botl_score",
    "describe_level",
    "do_statusline1",
    "do_statusline2",
]
