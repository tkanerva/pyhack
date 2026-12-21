"""Role, race, gender and alignment selection (port of src/role.c).

The four tables role.c owns -- ``roles[]`` (13 character roles),
``races[]`` (5), ``genders[]`` (2 permitted + the hallucination slot)
and ``aligns[]`` (3 permitted + an A_NONE row) -- plus the predicates
and pickers the selection machinery runs on them: ``validrole`` /
``validrace`` / ``validgend`` / ``validalign``, the ``str2*`` parsers,
the ``ok_*`` feasibility tests, the ``pick_*`` / ``rand*`` choosers,
the role-filter bookkeeping (``setrolefilter`` / ``gotrolefilter`` /
``rolefilterstring`` / ``clearrolefilter``), the player-selection
prompt text (``root_plselection_prompt`` /
``build_plselection_prompt``), ``plnamesuffix``, ``role_init`` and the
two greeting tables (``Hello`` / ``Goodbye``).

State (``World``, C: the role.c globals):

- ``World.hero_role`` / ``World.hero_race`` -- C's ``gu.urole`` /
  ``gu.urace``: indices into ``ROLES`` / ``RACES`` (C copies the struct;
  the port stores the index).  ``role_if(world, mnum)`` is C's
  ``Role_if(X)`` macro (``gu.urole.mnum == X``) and ``race_if`` its
  ``Race_if`` twin.  The defaults are the demo hero's fixed Wizard /
  human selection (core.worldgen's ``_make_hero``) -- worldgen runs
  ``role_init`` with that same selection;
- ``World.role_state`` -- C's ``flags.initrole`` / ``initrace`` /
  ``initgend`` / ``initalign`` / ``pantheon``, ``svp.pl_character`` and
  the ``gr.`` scratch the prompt builders share (``gr.rfilter``,
  ``gr.role_pa``, ``gr.role_post_attribs``);
- the hero's gender is the hero Monster's ``female`` field (C:
  ``flags.female``) and the chosen alignment lands in
  ``World.hero_align`` (C: ``u.ualign.type``).

C provenance (src/role.c, 48 indexed functions; the spans are the
index's): validrole 712-716, randrole 718-728, randrole_filtered
730-744, str2role 746-775, validrace 777-784, randrace 786-810,
str2race 812-841, validgend 843-850, randgend 852-877, str2gend
879-904, validalign 906-913, randaalign 915-940, str2align 942-967,
ok_role 970-1009, pick_role 1014-1033, ok_race 1036-1075, pick_race
1080-1102, ok_gend 1106-1139, pick_gend 1145-1167, ok_align 1171-1204,
pick_align 1210-1232, rigid_role_checks 1234-1281, setrolefilter
1283-1300, gotrolefilter 1302-1313, rolefilterstring 1317-1355,
clearrolefilter 1357-1381, promptsep 1383-1396, role_gendercount
1398-1412, race_alignmentcount 1414-1428, root_plselection_prompt
1430-1580, build_plselection_prompt 1582-1656, plnamesuffix 1664-1721,
role_init 1979-2117, Hello 2119-2140, Goodbye 2142-2157,
character_race 2162-2171.  The C name of 915-940 is ``randalign``
(the symbol index spells it "randaalign").

Deferred (the player-selection UI layer -- the tty menus; the port
renders prompts in ui/, and the role-selection screen is not built):

  SKIP: role.c 1725-1812 — needs role-menu — role_selection_prolog (the selection menu's five status lines)
  SKIP: role.c 1815-1960 — needs role-menu — role_menu_extra (the "pick role / race / ..." menu entries)
  SKIP: role.c 2176-2185 — needs role-menu — genl_player_selection (the selection entry point)
  SKIP: role.c 2205-2725 — needs role-menu — genl_player_setup (the tty selection menu)
  SKIP: role.c 2727-2770 — needs role-menu — reset_role_filtering (the menu's filter reset)
  SKIP: role.c 2776-2802 — needs role-menu — maybe_skip_seps (the menu's separator skip)
  SKIP: role.c 2805-2845 — needs role-menu — plsel_startmenu (the menu window)
  SKIP: role.c 2853-2902 — needs role-menu — setup_rolemenu (the role menu entries)
  SKIP: role.c 2904-2940 — needs role-menu — setup_racemenu (the race menu entries)
  SKIP: role.c 2942-2976 — needs role-menu — setup_gendmenu (the gender menu entries)
  SKIP: role.c 2978-3012 — needs role-menu — setup_algnmenu (the alignment menu entries)
  SKIP: role.c 3016-3020 — needs role-menu — the non-tty genl_player_setup fallback (always answers 0)

The named skips inside the ported functions:

  SKIP: role.c 1671-1695 — needs plname — plnamesuffix's genericusers filter and the askname prompt
  SKIP: role.c 2028-2040 — needs quests — role_init's quest-leader fixup (the mons[] row writes, ldrgend)
  SKIP: role.c 2043-2047 — needs quests — role_init's quest-guardian fixup (the mons[] row writes)
  SKIP: role.c 2050-2061 — needs quests — role_init's quest-nemesis fixup (the mons[] row writes, nemgend)
  SKIP: role.c 2085 — needs quests — role_init's godgend (svq.quest_status.godgend)
  SKIP: role.c 2087-2088 — needs spells — role_init's Cleric SPE_LIGHT oc_skill write (the object rows are frozen)

Simplifications (documented, not bugs):

- ``randrole``'s ``for_display`` arm draws from C's display rng
  (``rn2_on_display_rng``); the port has one rng, so the flag is
  accepted and ignored.
- The ``str2*`` parsers use Python's case-folded prefix test for C's
  ``strncmpi(str, name, strlen(str))`` and ``strcmpi`` for the filecode
  check -- the same linear scan order, terminator omitted.
- ``role_init``'s ``gu.urole.lgod`` copy: C overwrites the ``gu.urole``
  copy with the pantheon role's three god names; the port's tables are
  frozen, so the pantheon read is ``hero_gods(world)`` (the same answer
  after C's copy).
- ``role_init`` does not call ``plnamesuffix``: the port has no
  ``plname`` (the ``plname`` token), so only C's ``str2role(
  pl_character)`` fallback runs -- ``RoleState.pl_character`` is the
  role-letter field.
- ``build_plselection_prompt``'s buffer-size arms (the ``buflen <
  QBUFSZ`` default prompt, the ``root_plselection_prompt`` overflow
  ``" character's"``) have no Python counterpart: the prompt is a
  returned string, not a fixed buffer.
- the ``role-menu`` rows above are the whole tty selection UI; the
  state they read (the ``RoleState`` fields, the filters) is live and
  pinned here, so the UI wave only has to render it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Optional, Tuple

from .hacklib_inflection import s_suffix
from .monst import PM_NAMES
from .monst_defs import (
    AM_CHAOTIC,
    AM_LAWFUL,
    AM_MASK,
    AM_NEUTRAL,
    A_CHAOTIC,
    A_LAWFUL,
    A_NEUTRAL,
    A_NONE,
    MH_DWARF,
    MH_ELF,
    MH_GNOME,
    MH_HUMAN,
    MH_ORC,
    NON_PM,
    S_ANT,
    S_BAT,
    S_CENTAUR,
    S_DOG,
    S_ELEMENTAL,
    S_GIANT,
    S_HUMANOID,
    S_IMP,
    S_JELLY,
    S_MUMMY,
    S_NAGA,
    S_NYMPH,
    S_OGRE,
    S_RODENT,
    S_SNAKE,
    S_SPIDER,
    S_TROLL,
    S_WRAITH,
    S_XORN,
    S_YETI,
    S_ZOMBIE,
)
from .objects import O

if TYPE_CHECKING:  # pragma: no cover
    from .monst_defs import PerMonst
    from .types import Monster, World

# ------------------------------------------------------------
# Constants (include/hack.h, include/you.h, include/winprocs.h)
# ------------------------------------------------------------

# C: hack.h 769-774 -- the table sizes.  C's arrays carry a terminator
# slot (NUM_ROLES + 1, NUM_RACES + 1); the port's tuples do not, so the
# loops run to NUM_* directly.
NUM_ROLES = 13
NUM_RACES = 5
# C: you.h 309 / 341 -- how many genders / alignments a player may have
# (genders[] also carries the hallucination "group" row; aligns[] the
# A_NONE "unaligned" row).
ROLE_GENDERS = 2
ROLE_ALIGNS = 3

# C: you.h 252-253 -- the "unspecified" / "pick randomly" sentinels.
ROLE_NONE = -1
ROLE_RANDOM = -2

# C: you.h 206-214 -- the allow bitmask fields of struct Role / Race /
# Gender / Align.
ROLE_RACEMASK = 0x0FF8
ROLE_GENDMASK = 0xF000
ROLE_MALE = 0x1000
ROLE_FEMALE = 0x2000
ROLE_NEUTER = 0x4000
ROLE_ALIGNMASK = AM_MASK
ROLE_LAWFUL = AM_LAWFUL
ROLE_NEUTRAL = AM_NEUTRAL
ROLE_CHAOTIC = AM_CHAOTIC

# C: hack.h 1317-1318 -- the pick_*() how-argument.
PICK_RANDOM = 0
PICK_RIGID = 1

# C: winprocs.h 314-320 -- the role-selection aspects (the ``which``
# argument of rolefilterstring / clearrolefilter / the menus).
RS_NAME = 0
RS_ROLE = 1
RS_RACE = 2
RS_GENDER = 3
RS_ALGNMNT = 4
RS_filter = 5


def rs_menu_arg(x: int) -> int:
    """C: winprocs.h 320 -- RS_menu_arg(x): 0..5 -> -3..-8."""
    return ROLE_RANDOM - (x + 1)


# C: hack.h 1082-1086 -- the selection prompt's post-attribute slots.
BP_ALIGN = 0
BP_GEND = 1
BP_RACE = 2
BP_ROLE = 3
NUM_BP = 4

# the aligns[] row indices: flags.initalign holds one of these (C:
# role.c 697-702).
ALIGN_LAWFUL = 0
ALIGN_NEUTRAL = 1
ALIGN_CHAOTIC = 2

# C: attrib.h 10-19 -- the six characteristic indices, in C order.
# Repeated (not imported from core.attrib) because core.attrib imports
# core.types, which imports this module: the tables' spelstat column
# needs the constants at import time.
A_STR, A_INT, A_WIS, A_DEX, A_CON, A_CHA = range(6)

# C: role.c 710 -- str2role / str2race / str2gend / str2align accept
# "random" (any prefix) as well as a one-character '*' or '@'.
RANDOMSTR = "random"

# C: global.h 410 -- sizeof svp.pl_character.
PL_CSIZ = 32

# the demo hero's role / race (C: gu.urole / gu.urace -- worldgen's
# pinned Wizard with the Wizard-role attributes; ROLE_WIZARD is the
# roles[] index, RACE_HUMAN the races[] index).
ROLE_WIZARD = 12
RACE_HUMAN = 0


# ------------------------------------------------------------
# The record types (C: struct Role / Race / Gender / Align, you.h)
# ------------------------------------------------------------


@dataclass(frozen=True)
class RoleName:
    """C: struct RoleName (you.h 18-21) -- a male / optional female
    name pair."""

    m: str
    f: Optional[str] = None


@dataclass(frozen=True)
class RoleAdvance:
    """C: struct RoleAdvance (you.h 23-28) -- the hp / energy growth
    table: init, then per level below / at-or-above the role's xlev."""

    infix: int
    inrnd: int
    lofix: int
    lornd: int
    hifix: int
    hirnd: int


@dataclass(frozen=True)
class Role:
    """C: struct Role (you.h 183-244) -- one character role."""

    name: RoleName
    rank: Tuple[RoleName, ...]  # the nine experience-level titles
    lgod: Optional[str]
    ngod: Optional[str]
    cgod: Optional[str]
    filecode: str
    homebase: str
    intermed: str
    mnum: int
    petnum: int
    ldrnum: int
    guardnum: int
    neminum: int
    enemy1num: int
    enemy2num: int
    enemy1sym: int
    enemy2sym: int
    # C: the ART_* index of the quest artifact.  The artifact table is
    # unported (the `artifacts` token), so the row keeps the C enum's
    # name as a string for the artifact wave to resolve.
    questarti: str
    allow: int
    attrbase: Tuple[int, ...]
    attrdist: Tuple[int, ...]
    hpadv: RoleAdvance
    enadv: RoleAdvance
    xlev: int
    initrecord: int
    spelbase: int
    spelheal: int
    spelshld: int
    spelarmr: int
    spelstat: int
    spelspec: int
    spelsbon: int


@dataclass(frozen=True)
class Race:
    """C: struct Race (you.h 257-294) -- one player race."""

    noun: str
    adj: str
    coll: str
    filecode: str
    # C: the {0, 0} pair (no individual noun) -> None
    individual: Optional[RoleName]
    mnum: int
    mummynum: int
    zombienum: int
    allow: int
    selfmask: int
    lovemask: int
    hatemask: int
    attrmin: Tuple[int, ...]
    attrmax: Tuple[int, ...]
    hpadv: RoleAdvance
    enadv: RoleAdvance


@dataclass(frozen=True)
class Gender:
    """C: struct Gender (you.h 301-308)."""

    adj: str
    he: str
    him: str
    his: str
    filecode: str
    allow: int


@dataclass(frozen=True)
class Align:
    """C: struct Align (you.h 334-340)."""

    noun: str
    adj: str
    filecode: str
    allow: int
    value: int


@dataclass
class RoleState:
    """C: the role-selection globals -- flags.initrole / initrace /
    initgend / initalign / pantheon (decl.h's flags), svp.pl_character
    and the gr. scratch (gr.rfilter, gr.role_pa, gr.role_post_attribs).

    ``role_pa`` is C's ``char role_pa[NUM_BP]``: 0 = not prompted for,
    else the slot's 1-based position in the post-attribute list that
    ``promptsep`` walks.
    """

    initrole: int = ROLE_NONE
    initrace: int = ROLE_NONE
    initgend: int = ROLE_NONE
    initalign: int = ROLE_NONE
    pantheon: int = -1
    pl_character: str = ""
    # C: gr.rfilter.roles[] / gr.rfilter.mask (struct role_filter)
    filter_roles: List[bool] = field(default_factory=lambda: [False] * NUM_ROLES)
    filter_mask: int = 0
    # C: gr.role_pa[] / gr.role_post_attribs
    role_pa: List[int] = field(default_factory=lambda: [0] * NUM_BP)
    role_post_attribs: int = 0


# ------------------------------------------------------------
# The tables
# ------------------------------------------------------------


def _rn(m: str, f: Optional[str] = None) -> RoleName:
    """A RoleName record (C: the { m, f } pairs of the tables)."""
    return RoleName(m, f)


def _adv(
    infix: int, inrnd: int, lofix: int, lornd: int, hifix: int, hirnd: int
) -> RoleAdvance:
    """A RoleAdvance record (C: the six fix/rnd fields)."""
    return RoleAdvance(infix, inrnd, lofix, lornd, hifix, hirnd)


# the PM anchors the tables name (each resolved from PM_NAMES at
# import time, so a renumbering breaks loudly)
def _pm(name: str) -> int:
    return PM_NAMES.index(name)


PM_ABBOT = _pm("abbot")
PM_ACOLYTE = _pm("acolyte")
PM_APPRENTICE = _pm("apprentice")
PM_ARCHEOLOGIST = _pm("archeologist")
PM_ARCH_PRIEST = _pm("Arch Priest")
PM_ASHIKAGA_TAKAUJI = _pm("Ashikaga Takauji")
PM_ATTENDANT = _pm("attendant")
PM_BARBARIAN = _pm("barbarian")
PM_BUGBEAR = _pm("bugbear")
PM_CAVE_DWELLER = _pm("cave dweller")
PM_CHIEFTAIN = _pm("chieftain")
PM_CHROMATIC_DRAGON = _pm("Chromatic Dragon")
PM_CLERIC = _pm("cleric")
PM_CYCLOPS = _pm("Cyclops")
PM_DARK_ONE = _pm("Dark One")
PM_DWARF = _pm("dwarf")
PM_DWARF_MUMMY = _pm("dwarf mummy")
PM_DWARF_ZOMBIE = _pm("dwarf zombie")
PM_EARTH_ELEMENTAL = _pm("earth elemental")
PM_ELF = _pm("elf")
PM_ELF_MUMMY = _pm("elf mummy")
PM_ELF_ZOMBIE = _pm("elf zombie")
PM_FIRE_ANT = _pm("fire ant")
PM_FIRE_GIANT = _pm("fire giant")
PM_FOREST_CENTAUR = _pm("forest centaur")
PM_GIANT_RAT = _pm("giant rat")
PM_GIANT_SPIDER = _pm("giant spider")
PM_GNOME = _pm("gnome")
PM_GNOME_MUMMY = _pm("gnome mummy")
PM_GNOME_ZOMBIE = _pm("gnome zombie")
PM_GRAND_MASTER = _pm("Grand Master")
PM_GUARDIAN_NAGA = _pm("guardian naga")
PM_GUIDE = _pm("guide")
PM_HEALER = _pm("healer")
PM_HILL_GIANT = _pm("hill giant")
PM_HIPPOCRATES = _pm("Hippocrates")
PM_HUMAN = _pm("human")
PM_HUMAN_MUMMY = _pm("human mummy")
PM_HUMAN_ZOMBIE = _pm("human zombie")
PM_HUNTER = _pm("hunter")
PM_IXOTH = _pm("Ixoth")
PM_KING_ARTHUR = _pm("King Arthur")
PM_KITTEN = _pm("kitten")
PM_KNIGHT = _pm("knight")
PM_LEPRECHAUN = _pm("leprechaun")
PM_LITTLE_DOG = _pm("little dog")
PM_LORD_CARNARVON = _pm("Lord Carnarvon")
PM_LORD_SATO = _pm("Lord Sato")
PM_LORD_SURTUR = _pm("Lord Surtur")
PM_MAIL_DAEMON = _pm("mail daemon")
PM_MASTER_ASSASSIN = _pm("Master Assassin")
PM_MASTER_KAEN = _pm("Master Kaen")
PM_MASTER_OF_THIEVES = _pm("Master of Thieves")
PM_MINION_OF_HUHETOTL = _pm("Minion of Huhetotl")
PM_MONK = _pm("monk")
PM_NALZOK = _pm("Nalzok")
PM_NEANDERTHAL = _pm("neanderthal")
PM_NEFERET_THE_GREEN = _pm("Neferet the Green")
PM_NINJA = _pm("ninja")
PM_NORN = _pm("Norn")
PM_OCHRE_JELLY = _pm("ochre jelly")
PM_OGRE = _pm("ogre")
PM_ORC = _pm("orc")
PM_ORC_MUMMY = _pm("orc mummy")
PM_ORC_ZOMBIE = _pm("orc zombie")
PM_ORION = _pm("Orion")
PM_PAGE = _pm("page")
PM_PELIAS = _pm("Pelias")
PM_PONY = _pm("pony")
PM_QUASIT = _pm("quasit")
PM_RANGER = _pm("ranger")
PM_ROGUE = _pm("rogue")
PM_ROSHI = _pm("roshi")
PM_SAMURAI = _pm("samurai")
PM_SCORPION = _pm("scorpion")
PM_SCORPIUS = _pm("Scorpius")
PM_SHAMAN_KARNOV = _pm("Shaman Karnov")
PM_SHOPKEEPER = _pm("shopkeeper")
PM_SNAKE = _pm("snake")
PM_STALKER = _pm("stalker")
PM_STUDENT = _pm("student")
PM_THOTH_AMON = _pm("Thoth Amon")
PM_THUG = _pm("thug")
PM_TOURIST = _pm("tourist")
PM_TROLL = _pm("troll")
PM_TWOFLOWER = _pm("Twoflower")
PM_VALKYRIE = _pm("valkyrie")
PM_VAMPIRE_BAT = _pm("vampire bat")
PM_WARRIOR = _pm("warrior")
PM_WIZARD = _pm("wizard")
PM_WOLF = _pm("wolf")
PM_WRAITH = _pm("wraith")
PM_XORN = _pm("xorn")


# C: role.c 30-576 -- the roles[] table, in C's order (Archeologist
# .. Wizard; Rogue precedes Ranger, C's own comment).
ROLES: Tuple[Role, ...] = (
    Role(
        name=_rn("Archeologist"),
        rank=(
            _rn("Digger"),
            _rn("Field Worker"),
            _rn("Investigator"),
            _rn("Exhumer"),
            _rn("Excavator"),
            _rn("Spelunker"),
            _rn("Speleologist"),
            _rn("Collector"),
            _rn("Curator"),
        ),
        lgod="Quetzalcoatl",
        ngod="Camaxtli",
        cgod="Huhetotl",
        filecode="Arc",
        homebase="the College of Archeology",
        intermed="the Tomb of the Toltec Kings",
        mnum=PM_ARCHEOLOGIST,
        petnum=NON_PM,
        ldrnum=PM_LORD_CARNARVON,
        guardnum=PM_STUDENT,
        neminum=PM_MINION_OF_HUHETOTL,
        enemy1num=NON_PM,
        enemy2num=PM_HUMAN_MUMMY,
        enemy1sym=S_SNAKE,
        enemy2sym=S_MUMMY,
        questarti="ART_ORB_OF_DETECTION",
        allow=MH_HUMAN
        | MH_DWARF
        | MH_GNOME
        | ROLE_MALE
        | ROLE_FEMALE
        | ROLE_LAWFUL
        | ROLE_NEUTRAL,
        attrbase=(7, 10, 10, 7, 7, 7),
        attrdist=(20, 20, 20, 10, 20, 10),
        hpadv=_adv(11, 0, 0, 8, 1, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=14,
        initrecord=10,
        spelbase=5,
        spelheal=0,
        spelshld=2,
        spelarmr=10,
        spelstat=A_INT,
        spelspec=O.SPE_MAGIC_MAPPING,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Barbarian"),
        rank=(
            _rn("Plunderer", "Plunderess"),
            _rn("Pillager"),
            _rn("Bandit"),
            _rn("Brigand"),
            _rn("Raider"),
            _rn("Reaver"),
            _rn("Slayer"),
            _rn("Chieftain", "Chieftainess"),
            _rn("Conqueror", "Conqueress"),
        ),
        lgod="Mitra",
        ngod="Crom",
        cgod="Set",
        filecode="Bar",
        homebase="the Camp of the Duali Tribe",
        intermed="the Duali Oasis",
        mnum=PM_BARBARIAN,
        petnum=NON_PM,
        ldrnum=PM_PELIAS,
        guardnum=PM_CHIEFTAIN,
        neminum=PM_THOTH_AMON,
        enemy1num=PM_OGRE,
        enemy2num=PM_TROLL,
        enemy1sym=S_OGRE,
        enemy2sym=S_TROLL,
        questarti="ART_HEART_OF_AHRIMAN",
        allow=MH_HUMAN | MH_ORC | ROLE_MALE | ROLE_FEMALE | ROLE_NEUTRAL | ROLE_CHAOTIC,
        attrbase=(16, 7, 7, 15, 16, 6),
        attrdist=(30, 6, 7, 20, 30, 7),
        hpadv=_adv(14, 0, 0, 10, 2, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=10,
        initrecord=10,
        spelbase=14,
        spelheal=0,
        spelshld=0,
        spelarmr=8,
        spelstat=A_INT,
        spelspec=O.SPE_HASTE_SELF,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Caveman", "Cavewoman"),
        rank=(
            _rn("Troglodyte"),
            _rn("Aborigine"),
            _rn("Wanderer"),
            _rn("Vagrant"),
            _rn("Wayfarer"),
            _rn("Roamer"),
            _rn("Nomad"),
            _rn("Rover"),
            _rn("Pioneer"),
        ),
        lgod="Anu",
        ngod="_Ishtar",
        cgod="Anshar",
        filecode="Cav",
        homebase="the Caves of the Ancestors",
        intermed="the Dragon's Lair",
        mnum=PM_CAVE_DWELLER,
        petnum=PM_LITTLE_DOG,
        ldrnum=PM_SHAMAN_KARNOV,
        guardnum=PM_NEANDERTHAL,
        neminum=PM_CHROMATIC_DRAGON,
        enemy1num=PM_BUGBEAR,
        enemy2num=PM_HILL_GIANT,
        enemy1sym=S_HUMANOID,
        enemy2sym=S_GIANT,
        questarti="ART_SCEPTRE_OF_MIGHT",
        allow=MH_HUMAN
        | MH_DWARF
        | MH_GNOME
        | ROLE_MALE
        | ROLE_FEMALE
        | ROLE_LAWFUL
        | ROLE_NEUTRAL,
        attrbase=(10, 7, 7, 7, 8, 6),
        attrdist=(30, 6, 7, 20, 30, 7),
        hpadv=_adv(14, 0, 0, 8, 2, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=10,
        initrecord=0,
        spelbase=12,
        spelheal=0,
        spelshld=1,
        spelarmr=8,
        spelstat=A_INT,
        spelspec=O.SPE_DIG,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Healer"),
        rank=(
            _rn("Rhizotomist"),
            _rn("Empiric"),
            _rn("Embalmer"),
            _rn("Dresser"),
            _rn("Medicus ossium", "Medica ossium"),
            _rn("Herbalist"),
            _rn("Magister", "Magistra"),
            _rn("Physician"),
            _rn("Chirurgeon"),
        ),
        lgod="_Athena",
        ngod="Hermes",
        cgod="Poseidon",
        filecode="Hea",
        homebase="the Temple of Epidaurus",
        intermed="the Temple of Coeus",
        mnum=PM_HEALER,
        petnum=NON_PM,
        ldrnum=PM_HIPPOCRATES,
        guardnum=PM_ATTENDANT,
        neminum=PM_CYCLOPS,
        enemy1num=PM_GIANT_RAT,
        enemy2num=PM_SNAKE,
        enemy1sym=S_RODENT,
        enemy2sym=S_YETI,
        questarti="ART_STAFF_OF_AESCULAPIUS",
        allow=MH_HUMAN | MH_GNOME | ROLE_MALE | ROLE_FEMALE | ROLE_NEUTRAL,
        attrbase=(7, 7, 13, 7, 11, 16),
        attrdist=(15, 20, 20, 15, 25, 5),
        hpadv=_adv(11, 0, 0, 8, 1, 0),
        enadv=_adv(1, 4, 0, 1, 0, 2),
        xlev=20,
        initrecord=10,
        spelbase=3,
        spelheal=-3,
        spelshld=2,
        spelarmr=10,
        spelstat=A_WIS,
        spelspec=O.SPE_CURE_SICKNESS,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Knight"),
        rank=(
            _rn("Gallant"),
            _rn("Esquire"),
            _rn("Bachelor"),
            _rn("Sergeant"),
            _rn("Knight"),
            _rn("Banneret"),
            _rn("Chevalier", "Chevaliere"),
            _rn("Seignieur", "Dame"),
            _rn("Paladin"),
        ),
        lgod="Lugh",
        ngod="_Brigit",
        cgod="Manannan Mac Lir",
        filecode="Kni",
        homebase="Camelot Castle",
        intermed="the Isle of Glass",
        mnum=PM_KNIGHT,
        petnum=PM_PONY,
        ldrnum=PM_KING_ARTHUR,
        guardnum=PM_PAGE,
        neminum=PM_IXOTH,
        enemy1num=PM_QUASIT,
        enemy2num=PM_OCHRE_JELLY,
        enemy1sym=S_IMP,
        enemy2sym=S_JELLY,
        questarti="ART_MAGIC_MIRROR_OF_MERLIN",
        allow=MH_HUMAN | ROLE_MALE | ROLE_FEMALE | ROLE_LAWFUL,
        attrbase=(13, 7, 14, 8, 10, 17),
        attrdist=(30, 15, 15, 10, 20, 10),
        hpadv=_adv(14, 0, 0, 8, 2, 0),
        enadv=_adv(1, 4, 0, 1, 0, 2),
        xlev=10,
        initrecord=10,
        spelbase=8,
        spelheal=-2,
        spelshld=0,
        spelarmr=9,
        spelstat=A_WIS,
        spelspec=O.SPE_TURN_UNDEAD,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Monk"),
        rank=(
            _rn("Candidate"),
            _rn("Novice"),
            _rn("Initiate"),
            _rn("Student of Stones"),
            _rn("Student of Waters"),
            _rn("Student of Metals"),
            _rn("Student of Winds"),
            _rn("Student of Fire"),
            _rn("Master"),
        ),
        lgod="Shan Lai Ching",
        ngod="Chih Sung-tzu",
        cgod="Huan Ti",
        filecode="Mon",
        homebase="the Monastery of Chan-Sune",
        intermed="the Monastery of the Earth-Lord",
        mnum=PM_MONK,
        petnum=NON_PM,
        ldrnum=PM_GRAND_MASTER,
        guardnum=PM_ABBOT,
        neminum=PM_MASTER_KAEN,
        enemy1num=PM_EARTH_ELEMENTAL,
        enemy2num=PM_XORN,
        enemy1sym=S_ELEMENTAL,
        enemy2sym=S_XORN,
        questarti="ART_EYES_OF_THE_OVERWORLD",
        allow=MH_HUMAN
        | ROLE_MALE
        | ROLE_FEMALE
        | ROLE_LAWFUL
        | ROLE_NEUTRAL
        | ROLE_CHAOTIC,
        attrbase=(10, 7, 8, 8, 7, 7),
        attrdist=(25, 10, 20, 20, 15, 10),
        hpadv=_adv(12, 0, 0, 8, 1, 0),
        enadv=_adv(2, 2, 0, 2, 0, 2),
        xlev=10,
        initrecord=10,
        spelbase=8,
        spelheal=-2,
        spelshld=2,
        spelarmr=20,
        spelstat=A_WIS,
        spelspec=O.SPE_RESTORE_ABILITY,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Priest", "Priestess"),
        rank=(
            _rn("Aspirant"),
            _rn("Acolyte"),
            _rn("Adept"),
            _rn("Priest", "Priestess"),
            _rn("Curate"),
            _rn("Canon", "Canoness"),
            _rn("Lama"),
            _rn("Patriarch", "Matriarch"),
            _rn("High Priest", "High Priestess"),
        ),
        lgod=None,
        ngod=None,
        cgod=None,
        filecode="Pri",
        homebase="the Great Temple",
        intermed="the Temple of Nalzok",
        mnum=PM_CLERIC,
        petnum=NON_PM,
        ldrnum=PM_ARCH_PRIEST,
        guardnum=PM_ACOLYTE,
        neminum=PM_NALZOK,
        enemy1num=PM_HUMAN_ZOMBIE,
        enemy2num=PM_WRAITH,
        enemy1sym=S_ZOMBIE,
        enemy2sym=S_WRAITH,
        questarti="ART_MITRE_OF_HOLINESS",
        allow=MH_HUMAN
        | MH_ELF
        | ROLE_MALE
        | ROLE_FEMALE
        | ROLE_LAWFUL
        | ROLE_NEUTRAL
        | ROLE_CHAOTIC,
        attrbase=(7, 7, 10, 7, 7, 7),
        attrdist=(15, 10, 30, 15, 20, 10),
        hpadv=_adv(12, 0, 0, 8, 1, 0),
        enadv=_adv(4, 3, 0, 2, 0, 2),
        xlev=10,
        initrecord=0,
        spelbase=3,
        spelheal=-2,
        spelshld=2,
        spelarmr=10,
        spelstat=A_WIS,
        spelspec=O.SPE_REMOVE_CURSE,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Rogue"),
        rank=(
            _rn("Footpad"),
            _rn("Cutpurse"),
            _rn("Rogue"),
            _rn("Pilferer"),
            _rn("Robber"),
            _rn("Burglar"),
            _rn("Filcher"),
            _rn("Magsman", "Magswoman"),
            _rn("Thief"),
        ),
        lgod="Issek",
        ngod="Mog",
        cgod="Kos",
        filecode="Rog",
        homebase="the Thieves' Guild Hall",
        intermed="the Assassins' Guild Hall",
        mnum=PM_ROGUE,
        petnum=NON_PM,
        ldrnum=PM_MASTER_OF_THIEVES,
        guardnum=PM_THUG,
        neminum=PM_MASTER_ASSASSIN,
        enemy1num=PM_LEPRECHAUN,
        enemy2num=PM_GUARDIAN_NAGA,
        enemy1sym=S_NYMPH,
        enemy2sym=S_NAGA,
        questarti="ART_MASTER_KEY_OF_THIEVERY",
        allow=MH_HUMAN | MH_ORC | ROLE_MALE | ROLE_FEMALE | ROLE_CHAOTIC,
        attrbase=(7, 7, 7, 10, 7, 6),
        attrdist=(20, 10, 10, 30, 20, 10),
        hpadv=_adv(10, 0, 0, 8, 1, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=11,
        initrecord=10,
        spelbase=8,
        spelheal=0,
        spelshld=1,
        spelarmr=9,
        spelstat=A_INT,
        spelspec=O.SPE_DETECT_TREASURE,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Ranger"),
        rank=(
            _rn("Tenderfoot"),
            _rn("Lookout"),
            _rn("Trailblazer"),
            _rn("Reconnoiterer", "Reconnoiteress"),
            _rn("Scout"),
            _rn("Arbalester"),
            _rn("Archer"),
            _rn("Sharpshooter"),
            _rn("Marksman", "Markswoman"),
        ),
        lgod="Mercury",
        ngod="_Venus",
        cgod="Mars",
        filecode="Ran",
        homebase="Orion's camp",
        intermed="the cave of the wumpus",
        mnum=PM_RANGER,
        petnum=PM_LITTLE_DOG,
        ldrnum=PM_ORION,
        guardnum=PM_HUNTER,
        neminum=PM_SCORPIUS,
        enemy1num=PM_FOREST_CENTAUR,
        enemy2num=PM_SCORPION,
        enemy1sym=S_CENTAUR,
        enemy2sym=S_SPIDER,
        questarti="ART_LONGBOW_OF_DIANA",
        allow=MH_HUMAN
        | MH_ELF
        | MH_GNOME
        | MH_ORC
        | ROLE_MALE
        | ROLE_FEMALE
        | ROLE_NEUTRAL
        | ROLE_CHAOTIC,
        attrbase=(13, 13, 13, 9, 13, 7),
        attrdist=(30, 10, 10, 20, 20, 10),
        hpadv=_adv(13, 0, 0, 6, 1, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=12,
        initrecord=10,
        spelbase=9,
        spelheal=2,
        spelshld=1,
        spelarmr=10,
        spelstat=A_INT,
        spelspec=O.SPE_INVISIBILITY,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Samurai"),
        rank=(
            _rn("Hatamoto"),
            _rn("Ronin"),
            _rn("Ninja", "Kunoichi"),
            _rn("Joshu"),
            _rn("Ryoshu"),
            _rn("Kokushu"),
            _rn("Daimyo"),
            _rn("Kuge"),
            _rn("Shogun"),
        ),
        lgod="_Amaterasu Omikami",
        ngod="Raijin",
        cgod="Susanowo",
        filecode="Sam",
        homebase="the Castle of the Taro Clan",
        intermed="the Shogun's Castle",
        mnum=PM_SAMURAI,
        petnum=PM_LITTLE_DOG,
        ldrnum=PM_LORD_SATO,
        guardnum=PM_ROSHI,
        neminum=PM_ASHIKAGA_TAKAUJI,
        enemy1num=PM_WOLF,
        enemy2num=PM_STALKER,
        enemy1sym=S_DOG,
        enemy2sym=S_ELEMENTAL,
        questarti="ART_TSURUGI_OF_MURAMASA",
        allow=MH_HUMAN | ROLE_MALE | ROLE_FEMALE | ROLE_LAWFUL,
        attrbase=(10, 8, 7, 10, 17, 6),
        attrdist=(30, 10, 8, 30, 14, 8),
        hpadv=_adv(13, 0, 0, 8, 1, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=11,
        initrecord=10,
        spelbase=10,
        spelheal=0,
        spelshld=0,
        spelarmr=8,
        spelstat=A_INT,
        spelspec=O.SPE_CLAIRVOYANCE,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Tourist"),
        rank=(
            _rn("Rambler"),
            _rn("Sightseer"),
            _rn("Excursionist"),
            _rn("Peregrinator", "Peregrinatrix"),
            _rn("Traveler"),
            _rn("Journeyer"),
            _rn("Voyager"),
            _rn("Explorer"),
            _rn("Adventurer"),
        ),
        lgod="Blind Io",
        ngod="_The Lady",
        cgod="Offler",
        filecode="Tou",
        homebase="Ankh-Morpork",
        intermed="the Thieves' Guild Hall",
        mnum=PM_TOURIST,
        petnum=NON_PM,
        ldrnum=PM_TWOFLOWER,
        guardnum=PM_GUIDE,
        neminum=PM_MASTER_OF_THIEVES,
        enemy1num=PM_GIANT_SPIDER,
        enemy2num=PM_FOREST_CENTAUR,
        enemy1sym=S_SPIDER,
        enemy2sym=S_CENTAUR,
        questarti="ART_YENDORIAN_EXPRESS_CARD",
        allow=MH_HUMAN | ROLE_MALE | ROLE_FEMALE | ROLE_NEUTRAL,
        attrbase=(7, 10, 6, 7, 7, 10),
        attrdist=(15, 10, 10, 15, 30, 20),
        hpadv=_adv(8, 0, 0, 8, 0, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=14,
        initrecord=0,
        spelbase=5,
        spelheal=1,
        spelshld=2,
        spelarmr=10,
        spelstat=A_INT,
        spelspec=O.SPE_CHARM_MONSTER,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Valkyrie"),
        rank=(
            _rn("Stripling"),
            _rn("Skirmisher"),
            _rn("Fighter"),
            _rn("Man-at-arms", "Woman-at-arms"),
            _rn("Warrior"),
            _rn("Swashbuckler"),
            _rn("Hero", "Heroine"),
            _rn("Champion"),
            _rn("Lord", "Lady"),
        ),
        lgod="Tyr",
        ngod="Odin",
        cgod="Loki",
        filecode="Val",
        homebase="the Shrine of Destiny",
        intermed="the cave of Surtur",
        mnum=PM_VALKYRIE,
        petnum=NON_PM,
        ldrnum=PM_NORN,
        guardnum=PM_WARRIOR,
        neminum=PM_LORD_SURTUR,
        enemy1num=PM_FIRE_ANT,
        enemy2num=PM_FIRE_GIANT,
        enemy1sym=S_ANT,
        enemy2sym=S_GIANT,
        questarti="ART_ORB_OF_FATE",
        allow=MH_HUMAN | MH_DWARF | ROLE_FEMALE | ROLE_LAWFUL | ROLE_NEUTRAL,
        attrbase=(10, 7, 7, 7, 10, 7),
        attrdist=(30, 6, 7, 20, 30, 7),
        hpadv=_adv(14, 0, 0, 8, 2, 0),
        enadv=_adv(1, 0, 0, 1, 0, 1),
        xlev=10,
        initrecord=0,
        spelbase=10,
        spelheal=-2,
        spelshld=0,
        spelarmr=9,
        spelstat=A_WIS,
        spelspec=O.SPE_CONE_OF_COLD,
        spelsbon=-4,
    ),
    Role(
        name=_rn("Wizard"),
        rank=(
            _rn("Evoker"),
            _rn("Conjurer"),
            _rn("Thaumaturge"),
            _rn("Magician"),
            _rn("Enchanter", "Enchantress"),
            _rn("Sorcerer", "Sorceress"),
            _rn("Necromancer"),
            _rn("Wizard"),
            _rn("Mage"),
        ),
        lgod="Ptah",
        ngod="Thoth",
        cgod="Anhur",
        filecode="Wiz",
        homebase="the Lonely Tower",
        intermed="the Tower of Darkness",
        mnum=PM_WIZARD,
        petnum=PM_KITTEN,
        ldrnum=PM_NEFERET_THE_GREEN,
        guardnum=PM_APPRENTICE,
        neminum=PM_DARK_ONE,
        enemy1num=PM_VAMPIRE_BAT,
        enemy2num=PM_XORN,
        enemy1sym=S_BAT,
        enemy2sym=S_WRAITH,
        questarti="ART_EYE_OF_THE_AETHIOPICA",
        allow=MH_HUMAN
        | MH_ELF
        | MH_GNOME
        | MH_ORC
        | ROLE_MALE
        | ROLE_FEMALE
        | ROLE_NEUTRAL
        | ROLE_CHAOTIC,
        attrbase=(7, 10, 7, 7, 7, 7),
        attrdist=(10, 30, 10, 20, 20, 10),
        hpadv=_adv(10, 0, 0, 8, 1, 0),
        enadv=_adv(4, 3, 0, 2, 0, 3),
        xlev=12,
        initrecord=0,
        spelbase=1,
        spelheal=0,
        spelshld=3,
        spelarmr=10,
        spelstat=A_INT,
        spelspec=O.SPE_MAGIC_MISSILE,
        spelsbon=-4,
    ),
)

# C: role.c 581-686 -- the races[] table.  The attrmax column holds
# C's STR18(100) / STR18(50) as the 118 / 68 encoding (core.attrib.STR18).
RACES: Tuple[Race, ...] = (
    Race(
        noun="human",
        adj="human",
        coll="humanity",
        filecode="Hum",
        individual=_rn("man", "woman"),
        mnum=PM_HUMAN,
        mummynum=PM_HUMAN_MUMMY,
        zombienum=PM_HUMAN_ZOMBIE,
        allow=MH_HUMAN
        | ROLE_MALE
        | ROLE_FEMALE
        | ROLE_LAWFUL
        | ROLE_NEUTRAL
        | ROLE_CHAOTIC,
        selfmask=MH_HUMAN,
        lovemask=0,
        hatemask=MH_GNOME | MH_ORC,
        attrmin=(3, 3, 3, 3, 3, 3),
        attrmax=(118, 18, 18, 18, 18, 18),
        hpadv=_adv(2, 0, 0, 2, 1, 0),
        enadv=_adv(1, 0, 2, 0, 2, 0),
    ),
    Race(
        noun="elf",
        adj="elven",
        coll="elvenkind",
        filecode="Elf",
        individual=_rn("None"),
        mnum=PM_ELF,
        mummynum=PM_ELF_MUMMY,
        zombienum=PM_ELF_ZOMBIE,
        allow=MH_ELF | ROLE_MALE | ROLE_FEMALE | ROLE_CHAOTIC,
        selfmask=MH_ELF,
        lovemask=MH_ELF,
        hatemask=MH_ORC,
        attrmin=(3, 3, 3, 3, 3, 3),
        attrmax=(18, 20, 20, 18, 16, 18),
        hpadv=_adv(1, 0, 0, 1, 1, 0),
        enadv=_adv(2, 0, 3, 0, 3, 0),
    ),
    Race(
        noun="dwarf",
        adj="dwarven",
        coll="dwarvenkind",
        filecode="Dwa",
        individual=_rn("None"),
        mnum=PM_DWARF,
        mummynum=PM_DWARF_MUMMY,
        zombienum=PM_DWARF_ZOMBIE,
        allow=MH_DWARF | ROLE_MALE | ROLE_FEMALE | ROLE_LAWFUL,
        selfmask=MH_DWARF,
        lovemask=MH_DWARF | MH_GNOME,
        hatemask=MH_ORC,
        attrmin=(3, 3, 3, 3, 3, 3),
        attrmax=(118, 16, 16, 20, 20, 16),
        hpadv=_adv(4, 0, 0, 3, 2, 0),
        enadv=_adv(0, 0, 0, 0, 0, 0),
    ),
    Race(
        noun="gnome",
        adj="gnomish",
        coll="gnomehood",
        filecode="Gno",
        individual=_rn("None"),
        mnum=PM_GNOME,
        mummynum=PM_GNOME_MUMMY,
        zombienum=PM_GNOME_ZOMBIE,
        allow=MH_GNOME | ROLE_MALE | ROLE_FEMALE | ROLE_NEUTRAL,
        selfmask=MH_GNOME,
        lovemask=MH_DWARF | MH_GNOME,
        hatemask=MH_HUMAN,
        attrmin=(3, 3, 3, 3, 3, 3),
        attrmax=(68, 19, 18, 18, 18, 18),
        hpadv=_adv(1, 0, 0, 1, 0, 0),
        enadv=_adv(2, 0, 2, 0, 2, 0),
    ),
    Race(
        noun="orc",
        adj="orcish",
        coll="orcdom",
        filecode="Orc",
        individual=_rn("None"),
        mnum=PM_ORC,
        mummynum=PM_ORC_MUMMY,
        zombienum=PM_ORC_ZOMBIE,
        allow=MH_ORC | ROLE_MALE | ROLE_FEMALE | ROLE_CHAOTIC,
        selfmask=MH_ORC,
        lovemask=0,
        hatemask=MH_HUMAN | MH_ELF | MH_DWARF,
        attrmin=(3, 3, 3, 3, 3, 3),
        attrmax=(68, 16, 16, 18, 18, 16),
        hpadv=_adv(1, 0, 0, 1, 0, 0),
        enadv=_adv(1, 0, 1, 0, 1, 0),
    ),
)

# C: role.c 688-694 -- the genders[] table (the last row is the
# hallucination "group" pronoun).
GENDERS: Tuple[Gender, ...] = (
    Gender(
        adj="male",
        he="he",
        him="him",
        his="his",
        filecode="Mal",
        allow=ROLE_MALE,
    ),
    Gender(
        adj="female",
        he="she",
        him="her",
        his="her",
        filecode="Fem",
        allow=ROLE_FEMALE,
    ),
    Gender(
        adj="neuter",
        he="it",
        him="it",
        his="its",
        filecode="Ntr",
        allow=ROLE_NEUTER,
    ),
    Gender(
        adj="group",
        he="they",
        him="them",
        his="their",
        filecode="Grp",
        allow=0,
    ),
)

# C: role.c 697-702 -- the aligns[] table (the last row is the
# A_NONE "unaligned" placeholder).
ALIGNS: Tuple[Align, ...] = (
    Align(
        noun="law",
        adj="lawful",
        filecode="Law",
        allow=ROLE_LAWFUL,
        value=A_LAWFUL,
    ),
    Align(
        noun="balance",
        adj="neutral",
        filecode="Neu",
        allow=ROLE_NEUTRAL,
        value=A_NEUTRAL,
    ),
    Align(
        noun="chaos",
        adj="chaotic",
        filecode="Cha",
        allow=ROLE_CHAOTIC,
        value=A_CHAOTIC,
    ),
    Align(
        noun="evil",
        adj="unaligned",
        filecode="Una",
        allow=0,
        value=A_NONE,
    ),
)


# ------------------------------------------------------------
# The RNG adapter (the port's 0-based house rule)
# ------------------------------------------------------------


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1."""
    return rng.randint(0, n - 1)


# ------------------------------------------------------------
# The validators and the name parsers (role.c 712-967)
# ------------------------------------------------------------


def validrole(rolenum: int) -> bool:
    """C: role.c 712-716 -- is rolenum a valid index into roles[]?"""
    return 0 <= rolenum < NUM_ROLES


def randrole(rng, for_display: bool = False) -> int:
    """C: role.c 718-728 -- a random role index: rn2(NUM_ROLES).

    C's ``for_display`` arm draws from the display rng
    (``rn2_on_display_rng``); the port has one rng (documented)."""
    del for_display
    return _rn2(rng, NUM_ROLES)


def randrole_filtered(world: World, rng) -> int:
    """C: role.c 730-744 -- a random role honoring every filter: the
    roles that pass the four ok_* tests are collected and one is drawn;
    no candidate falls back to ``randrole``."""
    choices = []
    for i in range(NUM_ROLES):
        if (
            ok_role(world, i, ROLE_NONE, ROLE_NONE, ROLE_NONE)
            and ok_race(world, i, ROLE_RANDOM, ROLE_NONE, ROLE_NONE)
            and ok_gend(world, i, ROLE_NONE, ROLE_RANDOM)
            and ok_align(world, i, ROLE_NONE, ROLE_RANDOM)
        ):
            choices.append(i)
    if choices:
        return choices[_rn2(rng, len(choices))]
    return randrole(rng)


def _prefix_match(s: str, name: str) -> bool:
    """C: ``strncmpi(s, name, strlen(s)) == 0`` -- s is a case-blind
    prefix of name (an over-long s never matches)."""
    return name.lower().startswith(s.lower())


def str2role(s: str) -> int:
    """C: role.c 746-775 -- parse a role name (case-blind prefix), a
    filecode, or "random" / "*" / "@" into a role index (ROLE_NONE
    when nothing matches)."""
    if not s:
        return ROLE_NONE
    for i, role in enumerate(ROLES):
        if _prefix_match(s, role.name.m):
            return i
        if role.name.f and _prefix_match(s, role.name.f):
            return i
        if s.lower() == role.filecode.lower():
            return i
    if (len(s) == 1 and s in ("*", "@")) or _prefix_match(s, RANDOMSTR):
        return ROLE_RANDOM
    return ROLE_NONE


def validrace(rolenum: int, racenum: int) -> bool:
    """C: role.c 777-784 -- is racenum a race this role allows?
    Assumes validrole."""
    if not 0 <= racenum < NUM_RACES:
        return False
    return bool(ROLES[rolenum].allow & RACES[racenum].allow & ROLE_RACEMASK)


def randrace(rolenum: int, rng) -> int:
    """C: role.c 786-810 -- a random race the role allows.  C's
    ``rn2(n * 100) / 100`` pick (the factor-of-100 guard against bad
    rngs) is kept verbatim."""
    n = 0
    for i in range(NUM_RACES):
        if ROLES[rolenum].allow & RACES[i].allow & ROLE_RACEMASK:
            n += 1
    if n:
        n = _rn2(rng, n * 100) // 100
    for i in range(NUM_RACES):
        if ROLES[rolenum].allow & RACES[i].allow & ROLE_RACEMASK:
            if n:
                n -= 1
            else:
                return i
    return _rn2(rng, NUM_RACES)


def str2race(s: str) -> int:
    """C: role.c 812-841 -- parse a race (noun / adjective prefix or
    filecode), or the random markers."""
    if not s:
        return ROLE_NONE
    for i, race in enumerate(RACES):
        if _prefix_match(s, race.noun):
            return i
        if race.adj and _prefix_match(s, race.adj):
            return i
        if s.lower() == race.filecode.lower():
            return i
    if (len(s) == 1 and s in ("*", "@")) or _prefix_match(s, RANDOMSTR):
        return ROLE_RANDOM
    return ROLE_NONE


def validgend(rolenum: int, racenum: int, gendnum: int) -> bool:
    """C: role.c 843-850 -- is gendnum a gender this role / race
    allows?  Assumes validrole and validrace."""
    return 0 <= gendnum < ROLE_GENDERS and bool(
        ROLES[rolenum].allow
        & RACES[racenum].allow
        & GENDERS[gendnum].allow
        & ROLE_GENDMASK
    )


def randgend(rolenum: int, racenum: int, rng) -> int:
    """C: role.c 852-877 -- a random gender the role / race allows."""
    n = 0
    for i in range(ROLE_GENDERS):
        if (
            ROLES[rolenum].allow
            & RACES[racenum].allow
            & GENDERS[i].allow
            & ROLE_GENDMASK
        ):
            n += 1
    if n:
        n = _rn2(rng, n)
    for i in range(ROLE_GENDERS):
        if (
            ROLES[rolenum].allow
            & RACES[racenum].allow
            & GENDERS[i].allow
            & ROLE_GENDMASK
        ):
            if n:
                n -= 1
            else:
                return i
    return _rn2(rng, ROLE_GENDERS)


def str2gend(s: str) -> int:
    """C: role.c 879-904 -- parse a gender adjective / filecode."""
    if not s:
        return ROLE_NONE
    for i in range(ROLE_GENDERS):
        if _prefix_match(s, GENDERS[i].adj):
            return i
        if s.lower() == GENDERS[i].filecode.lower():
            return i
    if (len(s) == 1 and s in ("*", "@")) or _prefix_match(s, RANDOMSTR):
        return ROLE_RANDOM
    return ROLE_NONE


def validalign(rolenum: int, racenum: int, alignnum: int) -> bool:
    """C: role.c 906-913 -- is alignnum an alignment this role / race
    allows?  Assumes validrole and validrace."""
    return 0 <= alignnum < ROLE_ALIGNS and bool(
        ROLES[rolenum].allow
        & RACES[racenum].allow
        & ALIGNS[alignnum].allow
        & ROLE_ALIGNMASK
    )


def randalign(rolenum: int, racenum: int, rng) -> int:
    """C: role.c 915-940 -- a random alignment the role / race allows."""
    n = 0
    for i in range(ROLE_ALIGNS):
        if (
            ROLES[rolenum].allow
            & RACES[racenum].allow
            & ALIGNS[i].allow
            & ROLE_ALIGNMASK
        ):
            n += 1
    if n:
        n = _rn2(rng, n)
    for i in range(ROLE_ALIGNS):
        if (
            ROLES[rolenum].allow
            & RACES[racenum].allow
            & ALIGNS[i].allow
            & ROLE_ALIGNMASK
        ):
            if n:
                n -= 1
            else:
                return i
    return _rn2(rng, ROLE_ALIGNS)


def str2align(s: str) -> int:
    """C: role.c 942-967 -- parse an alignment adjective / filecode."""
    if not s:
        return ROLE_NONE
    for i in range(ROLE_ALIGNS):
        if _prefix_match(s, ALIGNS[i].adj):
            return i
        if s.lower() == ALIGNS[i].filecode.lower():
            return i
    if (len(s) == 1 and s in ("*", "@")) or _prefix_match(s, RANDOMSTR):
        return ROLE_RANDOM
    return ROLE_NONE


# ------------------------------------------------------------
# The feasibility tests and the pickers (role.c 970-1232)
# ------------------------------------------------------------


def ok_role(
    world: World, rolenum: int, racenum: int, gendnum: int, alignnum: int
) -> bool:
    """C: role.c 970-1009 -- is rolenum compatible with the given
    race / gender / alignment constraints, and not filtered out?

    A rolenum that is not a valid index is C's "random" arm: TRUE when
    ANY (unfiltered) role satisfies the constraints.
    """
    state = world.role_state
    if validrole(rolenum):
        if state.filter_roles[rolenum]:
            return False
        allow = ROLES[rolenum].allow
        if 0 <= racenum < NUM_RACES and not (
            allow & RACES[racenum].allow & ROLE_RACEMASK
        ):
            return False
        if 0 <= gendnum < ROLE_GENDERS and not (
            allow & GENDERS[gendnum].allow & ROLE_GENDMASK
        ):
            return False
        if 0 <= alignnum < ROLE_ALIGNS and not (
            allow & ALIGNS[alignnum].allow & ROLE_ALIGNMASK
        ):
            return False
        return True
    for i in range(NUM_ROLES):
        if state.filter_roles[i]:
            continue
        allow = ROLES[i].allow
        if 0 <= racenum < NUM_RACES and not (
            allow & RACES[racenum].allow & ROLE_RACEMASK
        ):
            continue
        if 0 <= gendnum < ROLE_GENDERS and not (
            allow & GENDERS[gendnum].allow & ROLE_GENDMASK
        ):
            continue
        if 0 <= alignnum < ROLE_ALIGNS and not (
            allow & ALIGNS[alignnum].allow & ROLE_ALIGNMASK
        ):
            continue
        return True
    return False


def pick_role(
    world: World, racenum: int, gendnum: int, alignnum: int, pickhow: int, rng
) -> int:
    """C: role.c 1014-1033 -- a random role satisfying the constraints;
    PICK_RIGID answers only when exactly one role is possible."""
    choices = []
    for i in range(NUM_ROLES):
        if (
            ok_role(world, i, racenum, gendnum, alignnum)
            and ok_race(
                world, i, racenum if racenum >= 0 else ROLE_RANDOM, gendnum, alignnum
            )
            and ok_gend(world, i, racenum, gendnum if gendnum >= 0 else ROLE_RANDOM)
            and ok_align(world, i, racenum, alignnum if alignnum >= 0 else ROLE_RANDOM)
        ):
            choices.append(i)
    if not choices or (len(choices) > 1 and pickhow == PICK_RIGID):
        return ROLE_NONE
    return choices[_rn2(rng, len(choices))]


def ok_race(
    world: World, rolenum: int, racenum: int, gendnum: int, alignnum: int
) -> bool:
    """C: role.c 1036-1075 -- is racenum compatible with the role /
    gender / alignment constraints, and not filtered out?"""
    state = world.role_state
    if 0 <= racenum < NUM_RACES:
        if state.filter_mask & RACES[racenum].selfmask:
            return False
        allow = RACES[racenum].allow
        if validrole(rolenum) and not (allow & ROLES[rolenum].allow & ROLE_RACEMASK):
            return False
        if 0 <= gendnum < ROLE_GENDERS and not (
            allow & GENDERS[gendnum].allow & ROLE_GENDMASK
        ):
            return False
        if 0 <= alignnum < ROLE_ALIGNS and not (
            allow & ALIGNS[alignnum].allow & ROLE_ALIGNMASK
        ):
            return False
        return True
    for i in range(NUM_RACES):
        if state.filter_mask & RACES[i].selfmask:
            continue
        allow = RACES[i].allow
        if validrole(rolenum) and not (allow & ROLES[rolenum].allow & ROLE_RACEMASK):
            continue
        if 0 <= gendnum < ROLE_GENDERS and not (
            allow & GENDERS[gendnum].allow & ROLE_GENDMASK
        ):
            continue
        if 0 <= alignnum < ROLE_ALIGNS and not (
            allow & ALIGNS[alignnum].allow & ROLE_ALIGNMASK
        ):
            continue
        return True
    return False


def pick_race(
    world: World, rolenum: int, gendnum: int, alignnum: int, pickhow: int, rng
) -> int:
    """C: role.c 1080-1102 -- a random race satisfying the constraints;
    PICK_RIGID answers only when exactly one race is possible."""
    choices = [
        i for i in range(NUM_RACES) if ok_race(world, rolenum, i, gendnum, alignnum)
    ]
    if not choices or (len(choices) > 1 and pickhow == PICK_RIGID):
        return ROLE_NONE
    return choices[_rn2(rng, len(choices))]


def ok_gend(world: World, rolenum: int, racenum: int, gendnum: int) -> bool:
    """C: role.c 1106-1139 -- is gendnum compatible with the role /
    race constraints, and not filtered out?  (C's alignnum argument is
    UNUSED: gender and alignment are not comparable.)"""
    state = world.role_state
    if 0 <= gendnum < ROLE_GENDERS:
        if state.filter_mask & GENDERS[gendnum].allow:
            return False
        allow = GENDERS[gendnum].allow
        if validrole(rolenum) and not (allow & ROLES[rolenum].allow & ROLE_GENDMASK):
            return False
        if 0 <= racenum < NUM_RACES and not (
            allow & RACES[racenum].allow & ROLE_GENDMASK
        ):
            return False
        return True
    for i in range(ROLE_GENDERS):
        if state.filter_mask & GENDERS[i].allow:
            continue
        allow = GENDERS[i].allow
        if validrole(rolenum) and not (allow & ROLES[rolenum].allow & ROLE_GENDMASK):
            continue
        if 0 <= racenum < NUM_RACES and not (
            allow & RACES[racenum].allow & ROLE_GENDMASK
        ):
            continue
        return True
    return False


def pick_gend(
    world: World, rolenum: int, racenum: int, alignnum: int, pickhow: int, rng
) -> int:
    """C: role.c 1145-1167 -- a random gender satisfying the
    constraints; PICK_RIGID answers only when exactly one is possible.
    """
    choices = [i for i in range(ROLE_GENDERS) if ok_gend(world, rolenum, racenum, i)]
    if not choices or (len(choices) > 1 and pickhow == PICK_RIGID):
        return ROLE_NONE
    return choices[_rn2(rng, len(choices))]


def ok_align(world: World, rolenum: int, racenum: int, alignnum: int) -> bool:
    """C: role.c 1171-1204 -- is alignnum compatible with the role /
    race constraints, and not filtered out?  (C's gendnum argument is
    UNUSED.)"""
    state = world.role_state
    if 0 <= alignnum < ROLE_ALIGNS:
        if state.filter_mask & ALIGNS[alignnum].allow:
            return False
        allow = ALIGNS[alignnum].allow
        if validrole(rolenum) and not (allow & ROLES[rolenum].allow & ROLE_ALIGNMASK):
            return False
        if 0 <= racenum < NUM_RACES and not (
            allow & RACES[racenum].allow & ROLE_ALIGNMASK
        ):
            return False
        return True
    for i in range(ROLE_ALIGNS):
        if state.filter_mask & ALIGNS[i].allow:
            continue
        allow = ALIGNS[i].allow
        if validrole(rolenum) and not (allow & ROLES[rolenum].allow & ROLE_ALIGNMASK):
            continue
        if 0 <= racenum < NUM_RACES and not (
            allow & RACES[racenum].allow & ROLE_ALIGNMASK
        ):
            continue
        return True
    return False


def pick_align(
    world: World, rolenum: int, racenum: int, gendnum: int, pickhow: int, rng
) -> int:
    """C: role.c 1210-1232 -- a random alignment satisfying the
    constraints; PICK_RIGID answers only when exactly one is possible.
    """
    choices = [i for i in range(ROLE_ALIGNS) if ok_align(world, rolenum, racenum, i)]
    if not choices or (len(choices) > 1 and pickhow == PICK_RIGID):
        return ROLE_NONE
    return choices[_rn2(rng, len(choices))]


# ------------------------------------------------------------
# The pre-selection narrowing and the role filter (role.c 1234-1396)
# ------------------------------------------------------------


def rigid_role_checks(world: World, rng) -> None:
    """C: role.c 1234-1281 -- narrow an explicit "random" choice, then
    fill in the facets a chosen role forces (PICK_RIGID answers only a
    single possibility, so an ambiguous facet stays unspecified)."""
    state = world.role_state
    if state.initrole == ROLE_RANDOM:
        # C: pick the role now so the later choices narrow on it
        state.initrole = pick_role(
            world, state.initrace, state.initgend, state.initalign, PICK_RANDOM, rng
        )
        if state.initrole < 0:
            state.initrole = randrole_filtered(world, rng)
    if state.initrace == ROLE_RANDOM:
        tmp = pick_race(
            world, state.initrole, state.initgend, state.initalign, PICK_RANDOM, rng
        )
        if tmp != ROLE_NONE:
            state.initrace = tmp
    if state.initalign == ROLE_RANDOM:
        tmp = pick_align(
            world, state.initrole, state.initrace, state.initgend, PICK_RANDOM, rng
        )
        if tmp != ROLE_NONE:
            state.initalign = tmp
    if state.initgend == ROLE_RANDOM:
        tmp = pick_gend(
            world, state.initrole, state.initrace, state.initalign, PICK_RANDOM, rng
        )
        if tmp != ROLE_NONE:
            state.initgend = tmp

    if state.initrole != ROLE_NONE:
        if state.initrace == ROLE_NONE:
            state.initrace = pick_race(
                world, state.initrole, state.initgend, state.initalign, PICK_RIGID, rng
            )
        if state.initalign == ROLE_NONE:
            state.initalign = pick_align(
                world, state.initrole, state.initrace, state.initgend, PICK_RIGID, rng
            )
        if state.initgend == ROLE_NONE:
            state.initgend = pick_gend(
                world, state.initrole, state.initrace, state.initalign, PICK_RIGID, rng
            )


def setrolefilter(world: World, bufp: str) -> bool:
    """C: role.c 1283-1300 -- add bufp's role / race / gender /
    alignment to the filter.  FALSE when it names none of them."""
    state = world.role_state
    i = str2role(bufp)
    if i != ROLE_NONE and i != ROLE_RANDOM:
        state.filter_roles[i] = True
        return True
    i = str2race(bufp)
    if i != ROLE_NONE and i != ROLE_RANDOM:
        state.filter_mask |= RACES[i].selfmask
        return True
    i = str2gend(bufp)
    if i != ROLE_NONE and i != ROLE_RANDOM:
        state.filter_mask |= GENDERS[i].allow
        return True
    i = str2align(bufp)
    if i != ROLE_NONE and i != ROLE_RANDOM:
        state.filter_mask |= ALIGNS[i].allow
        return True
    return False


def gotrolefilter(world: World) -> bool:
    """C: role.c 1302-1313 -- is any role / race / gender / alignment
    filter set?"""
    state = world.role_state
    if state.filter_mask:
        return True
    return any(state.filter_roles)


def rolefilterstring(world: World, which: int) -> str:
    """C: role.c 1317-1355 -- the "#saveoptions" spelling of one filter
    aspect: "!Bar !Kni" (the role filecode-column form is the first
    three characters of the male name), "!human", "!chaotic"; "?" for a
    bad aspect (C's impossible())."""
    state = world.role_state
    parts: List[str] = []
    if which == RS_ROLE:
        for i in range(NUM_ROLES):
            if state.filter_roles[i]:
                parts.append(" !" + ROLES[i].name.m[:3])
    elif which == RS_RACE:
        for i in range(NUM_RACES):
            if state.filter_mask & RACES[i].selfmask:
                parts.append(" !" + RACES[i].noun)
    elif which == RS_GENDER:
        for i in range(len(GENDERS) - 1):
            if state.filter_mask & GENDERS[i].allow:
                parts.append(" !" + GENDERS[i].adj)
    elif which == RS_ALGNMNT:
        for i in range(len(ALIGNS) - 1):
            if state.filter_mask & ALIGNS[i].allow:
                parts.append(" !" + ALIGNS[i].adj)
    else:
        return "?"
    # C builds " !Bar !Kni" and returns &outbuf[1] -- the leading
    # space is dropped.
    return "".join(parts)[1:]


def clearrolefilter(world: World, which: int) -> None:
    """C: role.c 1357-1381 -- clear one filter aspect (RS_filter clears
    everything; C's switch falls through from RS_filter to RS_ROLE)."""
    state = world.role_state
    if which == RS_filter:
        state.filter_mask = 0
    if which == RS_filter or which == RS_ROLE:
        for i in range(NUM_ROLES):
            state.filter_roles[i] = False
    elif which == RS_RACE:
        state.filter_mask &= ~ROLE_RACEMASK
    elif which == RS_GENDER:
        state.filter_mask &= ~ROLE_GENDMASK
    elif which == RS_ALGNMNT:
        state.filter_mask &= ~ROLE_ALIGNMASK


def promptsep(world: World, buf: str, num_post_attribs: int) -> str:
    """C: role.c 1383-1396 -- the separator between the selection
    prompt's post-attribute words (", ", " and " on the last of two)."""
    state = world.role_state
    conjunct = "and "
    if (
        num_post_attribs > 1
        and state.role_post_attribs < num_post_attribs
        and state.role_post_attribs > 1
    ):
        buf += ","
    buf += " "
    state.role_post_attribs -= 1
    if not state.role_post_attribs and num_post_attribs > 1:
        buf += conjunct
    return buf


def role_gendercount(rolenum: int) -> int:
    """C: role.c 1398-1412 -- how many genders the role allows."""
    gendcount = 0
    if validrole(rolenum):
        allow = ROLES[rolenum].allow
        if allow & ROLE_MALE:
            gendcount += 1
        if allow & ROLE_FEMALE:
            gendcount += 1
        if allow & ROLE_NEUTER:
            gendcount += 1
    return gendcount


def race_alignmentcount(racenum: int) -> int:
    """C: role.c 1414-1428 -- how many alignments the race allows."""
    aligncount = 0
    if racenum != ROLE_NONE and racenum != ROLE_RANDOM:
        allow = RACES[racenum].allow
        if allow & ROLE_CHAOTIC:
            aligncount += 1
        if allow & ROLE_LAWFUL:
            aligncount += 1
        if allow & ROLE_NEUTRAL:
            aligncount += 1
    return aligncount


# ------------------------------------------------------------
# The player-selection prompt text (role.c 1430-1656)
# ------------------------------------------------------------


def root_plselection_prompt(
    world: World, rolenum: int, racenum: int, gendnum: int, alignnum: int
) -> str:
    """C: role.c 1430-1580 -- the "lawful female gnomish cavewoman"
    core of the selection prompt, and the post-attribute slots the
    caller still has to ask about (gr.role_pa[] / role_post_attribs)."""
    state = world.role_state
    buf = ""
    donefirst = False

    # C: initialize these static variables each time this is called
    state.role_post_attribs = 0
    for k in range(NUM_BP):
        state.role_pa[k] = 0

    aligncount = 0
    if racenum != ROLE_NONE and racenum != ROLE_RANDOM:
        aligncount = race_alignmentcount(racenum)

    if (
        alignnum != ROLE_NONE
        and alignnum != ROLE_RANDOM
        and ok_align(world, rolenum, racenum, alignnum)
    ):
        if donefirst:
            buf += " "
        buf += ALIGNS[alignnum].adj
        donefirst = True
    else:
        # C: in case we got here by failing the ok_align() test
        if alignnum != ROLE_RANDOM:
            alignnum = ROLE_NONE
        if (
            (racenum != ROLE_NONE and racenum != ROLE_RANDOM)
            and ok_race(world, rolenum, racenum, gendnum, alignnum)
            and aligncount > 1
        ) or (racenum == ROLE_NONE or racenum == ROLE_RANDOM):
            state.role_pa[BP_ALIGN] = 1
            state.role_post_attribs += 1

    gendercount = 0
    if validrole(rolenum):
        gendercount = role_gendercount(rolenum)

    if gendnum != ROLE_NONE and gendnum != ROLE_RANDOM:
        if validrole(rolenum):
            # C: multiple choices of gender, and the role's name does
            # not distinguish gender
            if gendercount > 1 and not ROLES[rolenum].name.f:
                if donefirst:
                    buf += " "
                buf += GENDERS[gendnum].adj
                donefirst = True
        else:
            if donefirst:
                buf += " "
            buf += GENDERS[gendnum].adj
            donefirst = True
    else:
        if (validrole(rolenum) and gendercount > 1) or not validrole(rolenum):
            state.role_pa[BP_GEND] = 1
            state.role_post_attribs += 1

    if racenum != ROLE_NONE and racenum != ROLE_RANDOM:
        if validrole(rolenum) and ok_race(world, rolenum, racenum, gendnum, alignnum):
            if donefirst:
                buf += " "
            buf += RACES[racenum].noun if rolenum == ROLE_NONE else RACES[racenum].adj
            donefirst = True
        elif not validrole(rolenum):
            if donefirst:
                buf += " "
            buf += RACES[racenum].noun
            donefirst = True
        else:
            state.role_pa[BP_RACE] = 1
            state.role_post_attribs += 1
    else:
        state.role_pa[BP_RACE] = 1
        state.role_post_attribs += 1

    if validrole(rolenum):
        if donefirst:
            buf += " "
        if gendnum != ROLE_NONE:
            if gendnum == 1 and ROLES[rolenum].name.f:
                buf += ROLES[rolenum].name.f or ""
            else:
                buf += ROLES[rolenum].name.m
        else:
            if ROLES[rolenum].name.f:
                buf += ROLES[rolenum].name.m + "/" + (ROLES[rolenum].name.f or "")
            else:
                buf += ROLES[rolenum].name.m
        donefirst = True
    elif rolenum == ROLE_NONE:
        state.role_pa[BP_ROLE] = 1
        state.role_post_attribs += 1

    if (racenum == ROLE_NONE or racenum == ROLE_RANDOM) and not validrole(rolenum):
        if donefirst:
            buf += " "
        buf += "character"

    return buf


def build_plselection_prompt(
    world: World, rolenum: int, racenum: int, gendnum: int, alignnum: int
) -> str:
    """C: role.c 1582-1656 -- the full "Shall I pick ... for you?
    [ynaq] " prompt."""
    state = world.role_state
    tmpbuf = "Shall I pick "
    if racenum != ROLE_NONE or validrole(rolenum):
        tmpbuf += "your "
    else:
        tmpbuf += "a "

    tmpbuf += root_plselection_prompt(world, rolenum, racenum, gendnum, alignnum)
    tmpbuf = tmpbuf.replace("pick a character", "pick character")
    buf = s_suffix(tmpbuf)
    # C: strstri(buf, "priest/priestess'") -- a case-BLIND match
    # (hacklib.c 740) whose hit must reach the end of the string; the
    # role name is capitalised ("Priest/Priestess"), so a case-sensitive
    # test would never see the row (Wave 208).
    if buf.lower().endswith("priest/priestess'"):
        buf += "s"

    num_post_attribs = state.role_post_attribs
    if not num_post_attribs:
        # C: some constraints might have been mutually exclusive, in
        # which case some prompting has to be appended after all
        if state.initrole == ROLE_NONE and not state.role_pa[BP_ROLE]:
            state.role_post_attribs += 1
            state.role_pa[BP_ROLE] = state.role_post_attribs
        if state.initrace == ROLE_NONE and not state.role_pa[BP_RACE]:
            state.role_post_attribs += 1
            state.role_pa[BP_RACE] = state.role_post_attribs
        if state.initalign == ROLE_NONE and not state.role_pa[BP_ALIGN]:
            state.role_post_attribs += 1
            state.role_pa[BP_ALIGN] = state.role_post_attribs
        if state.initgend == ROLE_NONE and not state.role_pa[BP_GEND]:
            state.role_post_attribs += 1
            state.role_pa[BP_GEND] = state.role_post_attribs
        num_post_attribs = state.role_post_attribs

    if num_post_attribs:
        if state.role_pa[BP_RACE]:
            buf = promptsep(world, buf, num_post_attribs)
            buf += "race"
        if state.role_pa[BP_ROLE]:
            buf = promptsep(world, buf, num_post_attribs)
            buf += "role"
        if state.role_pa[BP_GEND]:
            buf = promptsep(world, buf, num_post_attribs)
            buf += "gender"
        if state.role_pa[BP_ALIGN]:
            buf = promptsep(world, buf, num_post_attribs)
            buf += "alignment"
    buf += " for you? [ynaq] "
    return buf


# ------------------------------------------------------------
# The name suffix and the initialisation (role.c 1664-2117)
# ------------------------------------------------------------


def plnamesuffix(world: World, name: str) -> str:
    """C: role.c 1664-1721 -- strip a "-role-race-gender-alignment"
    suffix off the player name, recording the parts in the selection.

    The port has no player-name system (the ``plname`` token): the name
    is a parameter and the stripped name the result.  C's genericusers
    filter and its askname prompt are the named skip.
    """
    state = world.role_state
    if "-" in name:
        base, rest = name.split("-", 1)
    else:
        base, rest = name, None
    while rest is not None:
        if "-" in rest:
            tok, rest = rest.split("-", 1)
        else:
            tok, rest = rest, None
        i = str2role(tok)
        if i != ROLE_NONE:
            state.initrole = i
            continue
        i = str2race(tok)
        if i != ROLE_NONE:
            state.initrace = i
            continue
        i = str2gend(tok)
        if i != ROLE_NONE:
            state.initgend = i
            continue
        i = str2align(tok)
        if i != ROLE_NONE:
            state.initalign = i
            continue
    # C: commas in the name confuse the record file; convert to spaces
    return base.replace(",", " ")


def role_init(world: World, rng) -> None:
    """C: role.c 1979-2117 -- resolve the selection in ``world.
    role_state`` into the hero's role / race / gender / alignment.

    Writes ``World.hero_role`` / ``hero_race`` / ``hero_align`` (C:
    gu.urole / gu.urace / u.ualign.type), the hero's ``female`` (C:
    flags.female) and ``role_state.pl_character``.

    C's ``plnamesuffix()`` call is a no-op here (no plname): only the
    ``str2role(pl_character)`` fallback runs.
    """
    state = world.role_state
    hero = world.hero

    if not validrole(state.initrole):
        # C: try the player letter second
        state.initrole = str2role(state.pl_character)
        if state.initrole < 0:
            # None specified; pick a random role
            state.initrole = randrole_filtered(world, rng)

    # C: copy the role name back into the character buffer
    state.pl_character = ROLES[state.initrole].name.m[: PL_CSIZ - 1]

    if not validrace(state.initrole, state.initrace):
        state.initrace = randrace(state.initrole, rng)

    if state.pantheon == -1:  # new game
        if not validgend(state.initrole, state.initrace, 1 if hero.female else 0):
            hero.female = not hero.female
    if not validgend(state.initrole, state.initrace, state.initgend):
        # C: there is no way to check for an unspecified gender
        state.initgend = 1 if hero.female else 0

    if not validalign(state.initrole, state.initrace, state.initalign):
        state.initalign = randalign(state.initrole, state.initrace, rng)
    alignmnt = ALIGNS[state.initalign].value

    world.hero_role = state.initrole
    world.hero_race = state.initrace
    world.hero_align = alignmnt

    # (ledger row) role.c 2028-2040 — needs quests — the quest-leader
    # fixup (mos[ldrnum] msound / flags / maligntyp, ldrgend)
    # (ledger row) role.c 2043-2047 — needs quests — the quest-guardian
    # fixup (mons[guardnum] flags / maligntyp)
    # (ledger row) role.c 2050-2061 — needs quests — the quest-nemesis
    # fixup (mons[neminum] msound / flags / maligntyp, nemgend)

    # Fix up the god names: C's new-game pantheon lottery (the role's
    # own gods, or a random role that has some)
    if state.pantheon == -1:
        trycnt = 0
        state.pantheon = state.initrole
        while not ROLES[state.pantheon].lgod:
            trycnt += 1
            if trycnt >= 100:
                break
            state.pantheon = randrole(rng)
        if not ROLES[state.pantheon].lgod:
            for i in range(NUM_ROLES):
                if ROLES[i].lgod:
                    state.pantheon = i
                    break
    # C: gu.urole.lgod = roles[flags.pantheon].lgod when the role has
    # none -- hero_gods() reads the pantheon role (the tables are
    # frozen).

    # (ledger row) role.c 2085 — needs quests — the godgend write
    # (svq.quest_status.godgend)
    # (ledger row) role.c 2087-2088 — needs spells — the Cleric
    # SPE_LIGHT oc_skill = P_CLERIC_SPELL write (the object rows are
    # frozen)


def hero_gods(world: World) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """C: gu.urole's lgod / ngod / cgod after role_init's god fixup.

    C copies the pantheon role's three names into its gu.urole copy
    when the hero's own role has none (the Priest: the deities come
    from a randomly chosen role).  The port's tables are frozen, so the
    pantheon row is read instead."""
    role = ROLES[world.hero_role]
    if role.lgod:
        return role.lgod, role.ngod, role.cgod
    pantheon = ROLES[world.role_state.pantheon]
    return pantheon.lgod, pantheon.ngod, pantheon.cgod


# ------------------------------------------------------------
# The greetings and the race lookup (role.c 2119-2171)
# ------------------------------------------------------------


def Hello(world: World, mtmp: Optional[Monster] = None) -> str:
    """C: role.c 2119-2140 -- the hero's greeting (Role_switch)."""
    which = ROLES[world.hero_role].mnum
    if which == PM_KNIGHT:
        return "Salutations"
    if which == PM_SAMURAI:
        if mtmp is not None and mtmp.mnum == PM_SHOPKEEPER:
            return "Irasshaimase"
        return "Konnichi wa"
    if which == PM_TOURIST:
        return "Aloha"
    if which == PM_VALKYRIE:
        if mtmp is not None and mtmp.mnum == PM_MAIL_DAEMON:
            return "Hallo"
        return "Velkommen"
    return "Hello"


def Goodbye(world: World) -> str:
    """C: role.c 2142-2157 -- the hero's farewell (Role_switch)."""
    which = ROLES[world.hero_role].mnum
    if which == PM_KNIGHT:
        return "Fare thee well"
    if which == PM_SAMURAI:
        return "Sayonara"
    if which == PM_TOURIST:
        return "Aloha"
    if which == PM_VALKYRIE:
        return "Farvel"
    return "Goodbye"


def character_race(pmindex: int) -> Optional[Race]:
    """C: role.c 2162-2171 -- the races[] row of a player-race monster
    type, or None for any other monster."""
    for race in RACES:
        if race.mnum == pmindex:
            return race
    return None


# ------------------------------------------------------------
# The Role_if / Race_if macros (you.h 247, 297)
# ------------------------------------------------------------


def role_if(world: World, mnum: int) -> bool:
    """C: you.h 247 -- ``Role_if(X)``: (gu.urole.mnum == X)."""
    return ROLES[world.hero_role].mnum == mnum


def race_if(world: World, mnum: int) -> bool:
    """C: you.h 297 -- ``Race_if(X)``: (gu.urace.mnum == X)."""
    return RACES[world.hero_race].mnum == mnum


def your_race(world: World, ptr: "PerMonst") -> bool:
    """C: mondata.h 102 -- ``your_race(ptr)``: is this monster row one
    of the hero's own race?  The macro is the race record's
    ``selfmask`` against the row's ``mflags2`` (MH_* are the M2_* bits,
    core.monst_defs)."""
    return bool(ptr.mflags2 & RACES[world.hero_race].selfmask)


__all__ = [
    "NUM_ROLES",
    "NUM_RACES",
    "ROLE_GENDERS",
    "ROLE_ALIGNS",
    "ROLE_NONE",
    "ROLE_RANDOM",
    "ROLE_RACEMASK",
    "ROLE_GENDMASK",
    "ROLE_MALE",
    "ROLE_FEMALE",
    "ROLE_NEUTER",
    "ROLE_ALIGNMASK",
    "ROLE_LAWFUL",
    "ROLE_NEUTRAL",
    "ROLE_CHAOTIC",
    "PICK_RANDOM",
    "PICK_RIGID",
    "RS_NAME",
    "RS_ROLE",
    "RS_RACE",
    "RS_GENDER",
    "RS_ALGNMNT",
    "RS_filter",
    "rs_menu_arg",
    "BP_ALIGN",
    "BP_GEND",
    "BP_RACE",
    "BP_ROLE",
    "NUM_BP",
    "ALIGN_LAWFUL",
    "ALIGN_NEUTRAL",
    "ALIGN_CHAOTIC",
    "A_STR",
    "A_INT",
    "A_WIS",
    "A_DEX",
    "A_CON",
    "A_CHA",
    "RANDOMSTR",
    "PL_CSIZ",
    "ROLE_WIZARD",
    "RACE_HUMAN",
    "your_race",
    "RoleName",
    "RoleAdvance",
    "Role",
    "Race",
    "Gender",
    "Align",
    "RoleState",
    "ROLES",
    "RACES",
    "GENDERS",
    "ALIGNS",
    "validrole",
    "randrole",
    "randrole_filtered",
    "str2role",
    "validrace",
    "randrace",
    "str2race",
    "validgend",
    "randgend",
    "str2gend",
    "validalign",
    "randalign",
    "str2align",
    "ok_role",
    "pick_role",
    "ok_race",
    "pick_race",
    "ok_gend",
    "pick_gend",
    "ok_align",
    "pick_align",
    "rigid_role_checks",
    "setrolefilter",
    "gotrolefilter",
    "rolefilterstring",
    "clearrolefilter",
    "promptsep",
    "role_gendercount",
    "race_alignmentcount",
    "root_plselection_prompt",
    "build_plselection_prompt",
    "plnamesuffix",
    "role_init",
    "hero_gods",
    "Hello",
    "Goodbye",
    "character_race",
    "role_if",
    "race_if",
]
