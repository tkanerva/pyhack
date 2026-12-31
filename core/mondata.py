"""Monster data accessors and per-game monster status (port of
src/mondata.c + include/mondata.h).

The pure permonst predicates (mondata.h macros) and the type-level
queries (attacktype, dmgtype, noattacks, zombie_form, genus, ...) take
a PerMonst from core.monst.  The per-game state lives in one
`MonState` object (C: svm -- struct monst_vars with the mvitals[]
array plus the global move counter), per the pyhack architecture of no
globals.

The PM_ anchor table (one constant per monster type the name-specific
predicates refer to) lives in mondata_data.py so this module stays
readable; it is imported back below, resolved from PM_NAMES at import
time so a renumbering would break loudly.

Dropped / deferred (documented, not bugs):

- name_to_mon / name_to_monplus / name_to_monclass: need the title
  system and the completed monster table; ported with cmd.c.
- defended / can_blnd / max_passive_dmg: need the object/equipment
  machinery (artifacts' defends()).  Resists_Elem / resists_* landed
  for the MONSTER side in the PLAN-BREATH phase 0 (the mresists bit
  test; the worn-gear / artifact arms and the hero's props half stay
  named -- rules.resists reads the hero through its own fallback).
- can_blow / can_chant / can_be_strangled: need hero state (Strangled);
  the type-level halves are trivial and come with those systems.
- mstrength: developer-only (makedefs / #mondifficulty).
- The C sv* functions (svinit/svcount/svdestroyed/svflags/svflags_free)
  are not in 5.0's mondata.c (relocated); MonState implements the long
  standing sv* contract -- mvitals[mndx] with mvflags (G_KNOWN /
  G_GENOD / G_EXTINCT / MV_KNOWS_EGG), mvcount (living population) and
  mvlastseen (last move the type was seen).  A diff against the 5.0
  implementation in mon.c is due with the mon.c port.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from .monst_defs import MONSYMS_EXPLAIN, MonsterClass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .types import Monster
from .monst import (  # noqa: F401 -- the header's constant set, kept
    PerMonst,
    PM_OWLBEAR,
    PM_ROTHE,
    Attack,
    DmgType,
    MONS,
    PM_NAMES,
    NUMMONS,
    NON_PM,
    LOW_PM,
    MALE,
    FEMALE,
    NEUTRAL,
    SPECIAL_PM,
    G_KNOWN,
    G_GENOD,
    G_EXTINCT,
    G_GONE,
    MV_KNOWS_EGG,
    S_ANT,
    S_BLOB,
    S_COCKATRICE,
    S_DOG,
    S_EYE,
    S_FELINE,
    S_GREMLIN,
    S_HUMANOID,
    S_IMP,
    S_JELLY,
    S_KOBOLD,
    S_LEPRECHAUN,
    S_MIMIC,
    S_NYMPH,
    S_ORC,
    S_PIERCER,
    S_QUADRUPED,
    S_RODENT,
    S_SPIDER,
    S_TRAPPER,
    S_UNICORN,
    S_VORTEX,
    S_WORM,
    S_XAN,
    S_LIGHT,
    S_ZRUTY,
    S_ANGEL,
    S_BAT,
    S_CENTAUR,
    S_DRAGON,
    S_ELEMENTAL,
    S_FUNGUS,
    S_GNOME,
    S_GIANT,
    S_INVISIBLE,
    S_JABBERWOCK,
    S_KOP,
    S_LICH,
    S_MUMMY,
    S_NAGA,
    S_OGRE,
    S_PUDDING,
    S_QUANTMECH,
    S_RUSTMONST,
    S_SNAKE,
    S_TROLL,
    S_UMBER,
    S_VAMPIRE,
    S_WRAITH,
    S_XORN,
    S_YETI,
    S_ZOMBIE,
    S_HUMAN,
    S_GHOST,
    S_GOLEM,
    S_DEMON,
    S_EEL,
    S_LIZARD,
    S_WORM_TAIL,
    S_MIMIC_DEF,
    MAXMCLASSES,
    AT_ANY,
    AT_NONE,
    AT_CLAW,
    AT_BITE,
    AT_KICK,
    AT_BUTT,
    AT_TUCH,
    AT_STNG,
    AT_HUGS,
    AT_SPIT,
    AT_ENGL,
    AT_BREA,
    AT_EXPL,
    AT_BOOM,
    AT_GAZE,
    AT_TENT,
    AT_WEAP,
    AT_MAGC,
    NATTK,
    distance_atk_type,
    AD_ANY,
    AD_PHYS,
    AD_MAGM,
    AD_FIRE,
    AD_COLD,
    AD_SLEE,
    AD_DISN,
    AD_ELEC,
    AD_DRST,
    AD_ACID,
    AD_BLND,
    AD_STUN,
    AD_SLOW,
    AD_PLYS,
    AD_DRLI,
    AD_DREN,
    AD_LEGS,
    AD_STON,
    AD_STCK,
    AD_SGLD,
    AD_SITM,
    AD_SEDU,
    AD_TLPT,
    AD_RUST,
    AD_CONF,
    AD_DGST,
    AD_HEAL,
    AD_WRAP,
    AD_WERE,
    AD_DRDX,
    AD_DRCO,
    AD_DRIN,
    AD_DISE,
    AD_DCAY,
    AD_SSEX,
    AD_HALU,
    AD_DETH,
    AD_PEST,
    AD_FAMN,
    AD_SLIM,
    AD_ENCH,
    AD_CORR,
    AD_POLY,
    AD_CLRC,
    AD_SPEL,
    AD_RBRE,
    AD_SAMU,
    AD_CURS,
    MR,
    M1_FLY,
    M1_SWIM,
    M1_AMORPHOUS,
    M1_WALLWALK,
    M1_CLING,
    M1_TUNNEL,
    M1_NEEDPICK,
    M1_CONCEAL,
    M1_HIDE,
    M1_AMPHIBIOUS,
    M1_BREATHLESS,
    M1_NOTAKE,
    M1_NOEYES,
    M1_NOHANDS,
    M1_NOLIMBS,
    M1_NOHEAD,
    M1_MINDLESS,
    M1_HUMANOID,
    M1_ANIMAL,
    M1_SLITHY,
    M1_UNSOLID,
    M1_THICK_HIDE,
    M1_OVIPAROUS,
    M1_REGEN,
    M1_SEE_INVIS,
    M1_TPORT,
    M1_TPORT_CNTRL,
    M1_ACID,
    M1_POIS,
    M1_CARNIVORE,
    M1_HERBIVORE,
    M1_OMNIVORE,
    M1_METALLIVORE,
    M2_NOPOLY,
    M2_UNDEAD,
    M2_WERE,
    M2_HUMAN,
    M2_ELF,
    M2_DWARF,
    M2_GNOME,
    M2_ORC,
    M2_DEMON,
    M2_MERC,
    M2_LORD,
    M2_PRINCE,
    M2_MINION,
    M2_GIANT,
    M2_SHAPESHIFTER,
    M2_MALE,
    M2_FEMALE,
    M2_NEUTER,
    M2_PNAME,
    M2_HOSTILE,
    M2_PEACEFUL,
    M2_DOMESTIC,
    M2_WANDER,
    M2_STALK,
    M2_NASTY,
    M2_STRONG,
    M2_ROCKTHROW,
    M2_GREEDY,
    M2_JEWELS,
    M2_COLLECT,
    M2_MAGIC,
    M3_WANTSAMUL,
    M3_WANTSBELL,
    M3_WANTSBOOK,
    M3_WANTSCAND,
    M3_WANTSARTI,
    M3_WANTSALL,
    M3_WAITFORU,
    M3_CLOSE,
    M3_COVETOUS,
    M3_WAITMASK,
    M3_INFRAVISION,
    M3_INFRAVISIBLE,
    M3_DISPLACES,
    MZ_SMALL,
    MZ_LARGE,
    MS_SILENT,
    MS_BUZZ,
    MS_BURBLE,
    G_UNIQ,
    G_NOGEN,
    G_FREQ,
    PM_HIGH_CLERIC,
    monsndx,
    monclass,
    monname,
    is_golem,
    is_dragon,
)

# ------------------------------------------------------------
# PM_ anchors referenced by name-specific predicates below.  The
# table itself lives in mondata_data.py (extracted for readability);
# the constants are resolved from PM_NAMES at import time so a
# renumbering would break loudly.
from .mondata_data import (  # noqa: E402,F401 -- the PM_ anchor set
    PM_AIR_ELEMENTAL,
    PM_WATER_ELEMENTAL,
    PM_FOG_CLOUD,
    PM_STEAM_VORTEX,
    PM_ICE_VORTEX,
    PM_GLASS_GOLEM,
    PM_STONE_GOLEM,
    PM_CLAY_GOLEM,
    PM_EARTH_ELEMENTAL,
    PM_DUST_VORTEX,
    PM_ENERGY_VORTEX,
    PM_BABY_GOLD_DRAGON,
    PM_BABY_LONG_WORM,
    PM_BABY_PURPLE_WORM,
    PM_BLACK_LIGHT,
    PM_BLACK_PUDDING,
    PM_BLACK_UNICORN,
    PM_CHICKATRICE,
    PM_CYCLOPS,
    PM_DEATH,
    PM_DWARF,
    PM_ELF,
    PM_FAMINE,
    PM_PESTILENCE,
    PM_FIRE_ELEMENTAL,
    PM_FIRE_VORTEX,
    PM_FLAMING_SPHERE,
    PM_FLOATING_EYE,
    PM_GOLD_DRAGON,
    PM_GOLD_GOLEM,
    PM_HORNED_DEVIL,
    PM_HUMAN,
    PM_KI_RIN,
    PM_LEATHER_GOLEM,
    PM_LONG_WORM,
    PM_MASTER_MIND_FLAYER,
    PM_MEDUSA,
    PM_MIND_FLAYER,
    PM_MINOTAUR,
    PM_MANES,
    PM_BALROG,
    PM_ASMODEUS,
    PM_GREMLIN,
    PM_HORSE,
    PM_WARHORSE,
    PM_PONY,
    PM_PIRANHA,
    PM_PURPLE_WORM,
    PM_ROCK_MOLE,
    PM_WOODCHUCK,
    PM_RAVEN,
    PM_SALAMANDER,
    PM_SHADE,
    PM_SHOCKING_SPHERE,
    PM_STALKER,
    PM_STRAW_GOLEM,
    PM_PAPER_GOLEM,
    PM_WOOD_GOLEM,
    PM_IRON_GOLEM,
    PM_FLESH_GOLEM,
    PM_GHOUL,
    PM_GARGOYLE,
    PM_WINGED_GARGOYLE,
    PM_KILLER_BEE,
    PM_SCORPIUS,
    PM_SCORPION,
    PM_LIZARD,
    PM_LICHEN,
    PM_PYROLISK,
    PM_QUEEN_BEE,
    PM_SKELETON,
    PM_TENGU,
    PM_VAMPIRE_BAT,
    PM_WHITE_UNICORN,
    PM_GRAY_UNICORN,
    PM_GIANT,
    PM_ORC,
    PM_ETTIN,
    PM_GNOME,
    PM_KOBOLD,
    PM_KOBOLD_ZOMBIE,
    PM_KOBOLD_MUMMY,
    PM_DWARF_ZOMBIE,
    PM_DWARF_MUMMY,
    PM_GNOME_ZOMBIE,
    PM_GNOME_MUMMY,
    PM_ORC_ZOMBIE,
    PM_ORC_MUMMY,
    PM_ELF_ZOMBIE,
    PM_ELF_MUMMY,
    PM_HUMAN_ZOMBIE,
    PM_HUMAN_MUMMY,
    PM_ETTIN_ZOMBIE,
    PM_ETTIN_MUMMY,
    PM_GIANT_ZOMBIE,
    PM_GIANT_MUMMY,
    PM_WATCHMAN,
    PM_WATCH_CAPTAIN,
    PM_ARCHEOLOGIST,
    PM_WIZARD,
    PM_BAT,
    PM_GIANT_BAT,
    PM_VAMPIRE,
    PM_VAMPIRE_LEADER,
    PM_COCKATRICE,
    PM_BABY_GRAY_DRAGON,
    # the mbodypart ladder's anchors (Wave 256)
    PM_AMOROUS_DEMON,
    PM_JELLYFISH,
    PM_KRAKEN,
    PM_MASTODON,
    PM_MUMAK,
    PM_SHARK,
)

# resists_magm's baby-gray-dragon arm needs its own anchor (C:
# mondata.c 223, `ptr == &mons[PM_BABY_GRAY_DRAGON]`) -- the table
# above stops short of it.


def _pm(name: str) -> int:
    return PM_NAMES.index(name)


def mons(pm: int) -> Optional[PerMonst]:
    """mons[pm] (C: mons[] array; None for not-yet-implemented types)."""
    return MONS[pm]


# ------------------------------------------------------------
# Per-game monster status (C: svm / struct monst_vars, sv* contract)
# ------------------------------------------------------------


@dataclass
class MonVitals:
    """One type's population state (C: struct mvitals, hack.h).

    ``born`` / ``died`` are the 5.0 columns (propagate() bumps `born`,
    mondead() bumps `died`, and the pair drives extinction); the
    3.6-era pair ``mvcount`` / ``mvlastseen`` (living population and
    last move the type was seen) is kept alongside them for the sv*
    contract the port wrote before the 5.0 diff -- the makemon port
    uses born / died, nothing reads mvcount yet.
    """

    mvflags: int = 0
    mvcount: int = 0
    mvlastseen: int = 0
    born: int = 0
    died: int = 0


class MonState:
    """C: svm -- per-game monster type status + the move counter."""

    def __init__(self) -> None:
        self.mvitals: list[MonVitals] = [MonVitals() for _ in range(NUMMONS)]
        self.moves: int = 0

    # C: svinit
    def svinit(self) -> None:
        self.mvitals = [MonVitals() for _ in range(NUMMONS)]

    # C: svcount
    def svcount(self, pm: int, delta: int) -> None:
        if pm > SPECIAL_PM:
            return
        v = self.mvitals[pm]
        v.mvcount += delta
        v.mvlastseen = self.moves
        if delta < 0:
            if v.mvcount < 0:
                raise ValueError(f"svcount went negative on {pm}")
            if v.mvcount == 0 and v.mvflags & G_KNOWN:
                v.mvflags |= G_EXTINCT  # population control: no more

    # C: svdestroyed (last of the type died)
    def svdestroyed(self, pm: int) -> None:
        if pm > SPECIAL_PM:
            return
        self.mvitals[pm].mvflags |= G_EXTINCT

    # C: svflags
    def svflags(self, pm: int, flags: int, add: bool) -> None:
        if add:
            self.mvitals[pm].mvflags |= flags
        else:
            self.mvitals[pm].mvflags &= ~flags

    # C: svflags_free
    def svflags_free(self, pm: int, flags: int) -> None:
        self.svflags(pm, flags, False)

    # C: propagate (makemon.c 957-982)
    def propagate(self, mndx: int, tally: bool, ghostly: bool, limit: int) -> bool:
        """Record one birth of type `mndx`; return whether another may
        still be created (C: makemon.c#propagate).

        The species is made extinct once `limit` of them have been
        born (mbirth_limit: MAXMONNO, or 9 for a Nazgul / 3 for an
        Erinys), at which point rndmonst() stops picking it.  A unique
        monster is extinct the moment it is created, except for the
        high priest (whose four slots are real).  `ghostly` is C's
        "a ghost of a dead adventurer": such a birth only counts when
        the creation is going to succeed anyway.

        The C wizard-mode debugpline is not ported (no wizard mode).
        """
        gone = (self.mvitals[mndx].mvflags & G_GONE) != 0
        result = self.mvitals[mndx].born < limit and not gone
        row = MONS[mndx]
        uniq = row is not None and (row.geno & G_UNIQ) != 0
        nogen = row is not None and (row.geno & G_NOGEN) != 0

        # C: if it's unique, don't ever make it again
        if uniq and mndx != PM_HIGH_CLERIC:
            self.mvitals[mndx].mvflags |= G_EXTINCT

        if self.mvitals[mndx].born < 255 and tally:
            if not ghostly or result:
                self.mvitals[mndx].born += 1
        if (
            self.mvitals[mndx].born >= limit
            and not nogen
            and not (self.mvitals[mndx].mvflags & G_EXTINCT)
        ):
            self.mvitals[mndx].mvflags |= G_EXTINCT
        return result


# ------------------------------------------------------------
# set_mon_data (C: set_mon_data)
# ------------------------------------------------------------


def set_mon_data(mon, data: PerMonst, movement: int) -> int:
    """Set a monster's base type (initial creation, shapechange) and
    prorate its unused movement if the new form is slower (C:
    set_mon_data).

    `mon` is duck-typed: it gets `.mdata` (PerMonst) and `.mnum`
    (mons index) attributes.  Returns the movement points to store
    (mon.movement / u.umovement).
    """
    old_speed = mon.mdata.mmove if getattr(mon, "mdata", None) is not None else 0
    new_speed = data.mmove
    if movement:
        if new_speed < old_speed:
            # prorate unused movement if new form is slower so that it
            # doesn't get extra moves leftover from the previous form;
            # if the new form is faster, leave unused movement as is
            movement = movement * new_speed
            if old_speed > 0:
                movement //= old_speed
    mon.mdata = data
    mon.mnum = monsndx(data)
    return movement


# ------------------------------------------------------------
# The growth tables (C: mondata.c grownups[], 1228-1326)
# ------------------------------------------------------------

# C: mondata.c 1228-1300's grownups[][2] -- the little -> big adjacency
# of every growing species.  Resolved from PM_NAMES at import time (the
# standing anchor-recipe lesson: the PM_ anchor set stops short of most
# of these rows), the DEFERRED shimmering-dragon pair (C 1266-1268's
# #if 0) excluded, the NON_PM sentinel dropped.  C's rows carry DUPLICATE
# little forms (every orc sub-breed grows into the orc captain; four
# elves into the elf noble) -- C's lookups take the FIRST match, so the
# dict below keeps the first too (`dict()` keeps the LAST; this loop does
# not).
_GROWNUPS_ROWS: Tuple[Tuple[str, str], ...] = (
    ("chickatrice", "cockatrice"),
    ("little dog", "dog"),
    ("dog", "large dog"),
    ("hell hound pup", "hell hound"),
    ("winter wolf cub", "winter wolf"),
    ("kitten", "housecat"),
    ("housecat", "large cat"),
    ("pony", "horse"),
    ("horse", "warhorse"),
    ("kobold", "large kobold"),
    ("large kobold", "kobold leader"),
    (
        "gnome",
        "gnome leader",
    ),  # C: (GNOME, GNOME_LEADER) -- the table's neutral name is "gnome leader"
    ("gnome leader", "gnome ruler"),
    (
        "dwarf",
        "dwarf leader",
    ),  # C: (DWARF, DWARF_LEADER) -- the table's neutral name is "dwarf leader"
    ("dwarf leader", "dwarf ruler"),
    ("mind flayer", "master mind flayer"),
    (
        "orc",
        "orc-captain",
    ),  # C: (ORC, ORC_CAPTAIN) -- the table's neutral name is "orc-captain"
    ("hill orc", "orc-captain"),
    ("Mordor orc", "orc-captain"),
    ("Uruk-hai", "orc-captain"),
    ("sewer rat", "giant rat"),
    ("cave spider", "giant spider"),
    (
        "ogre",
        "ogre leader",
    ),  # C: (OGRE, OGRE_LEADER) -- the table's neutral name is "ogre leader"
    ("ogre leader", "ogre tyrant"),
    ("elf", "elf-noble"),
    ("Woodland-elf", "elf-noble"),
    ("Green-elf", "elf-noble"),
    ("Grey-elf", "elf-noble"),
    ("elf-noble", "elven monarch"),
    ("lich", "demilich"),
    ("demilich", "master lich"),
    ("master lich", "arch-lich"),
    (
        "vampire",
        "vampire leader",
    ),  # C: (VAMPIRE, VAMPIRE_LEADER) -- the table's neutral name is "vampire leader"
    ("bat", "giant bat"),
    ("baby gray dragon", "gray dragon"),
    ("baby gold dragon", "gold dragon"),
    ("baby silver dragon", "silver dragon"),
    ("baby red dragon", "red dragon"),
    ("baby white dragon", "white dragon"),
    ("baby orange dragon", "orange dragon"),
    ("baby black dragon", "black dragon"),
    ("baby blue dragon", "blue dragon"),
    ("baby green dragon", "green dragon"),
    ("baby yellow dragon", "yellow dragon"),
    ("red naga hatchling", "red naga"),
    ("black naga hatchling", "black naga"),
    ("golden naga hatchling", "golden naga"),
    ("guardian naga hatchling", "guardian naga"),
    ("small mimic", "large mimic"),
    ("large mimic", "giant mimic"),
    ("baby long worm", "long worm"),
    ("baby purple worm", "purple worm"),
    ("baby crocodile", "crocodile"),
    ("soldier", "sergeant"),
    ("sergeant", "lieutenant"),
    ("lieutenant", "captain"),
    ("watchman", "watch captain"),
    ("aligned cleric", "high cleric"),
    ("student", "archeologist"),
    ("attendant", "healer"),
    ("page", "knight"),
    ("acolyte", "cleric"),
    ("apprentice", "Wizard of Yendor"),  # C: (APPRENTICE, WIZARD)
    ("manes", "lemure"),
    # C 1296-1298: the kops (PM_KEYSTONE_KOP -> PM_KOP_SERGEANT ->
    # PM_KOP_LIEUTENANT -> PM_KOP_KAPTAIN) stay UNPORTED -- the table
    # carries no kop row (the standing sparse-table rule: a missing row
    # is a species that does not exist yet).
)


def _grownups() -> Dict[int, int]:
    """little -> big as a dict, keeping the FIRST occurrence of each
    little form (C's linear-scan semantics).  Raises at import time on a
    name that is not in PM_NAMES -- the table is C's, the names are
    checked once (the kops were dropped above, not silently skipped)."""
    out: Dict[int, int] = {}
    for little, big in _GROWNUPS_ROWS:
        li = PM_NAMES.index(little)
        bi = PM_NAMES.index(big)
        if li not in out:
            out[li] = bi
    return out


_GROWNUPS: Dict[int, int] = _grownups()


def little_to_big(montype: int) -> int:
    """C: mondata.c#little_to_big (1302-1313) -- the next growth form of
    a species (identity when the species has none)."""
    return _GROWNUPS.get(montype, montype)


def can_be_hatched(montype: int, rng) -> int:
    """C: mon.c#can_be_hatched (5618-5638) -- the species of an egg
    (or the hatchable form behind a mnum), or NON_PM when the species
    cannot lay a hatchable egg.

    C's BREEDER_EGG (`!rn2(77)`) is a DRAW at C's call site, so this
    function draws exactly when the gate reaches it: the port's
    duck-typed ``rng.randint(0, n - 1)`` is C's ``rn2(n)`` (the house
    rule), and the 0-based preset 0 answers C's `!rn2(77)`."""
    from .monst_defs import (
        NON_PM,
    )  # local import: mondata keeps monst_defs out of its header

    # the ranger quest nemesis carries the oviparous bit, so its egg is
    # an ordinary scorpion's
    if montype == PM_SCORPIUS:
        montype = PM_SCORPION
    montype = little_to_big(montype)
    # Queen bees lay killer bee eggs (usually), but killer bees never
    # grow into queen bees; ditto the [winged-]gargoyles.
    if montype == PM_KILLER_BEE or montype == PM_GARGOYLE:
        return montype
    row = MONS[montype]
    if row is not None and lays_eggs(row):
        if rng.randint(0, 76) == 0:  # C: BREEDER_EGG -- !rn2(77)
            return montype
        if montype != PM_QUEEN_BEE and montype != PM_WINGED_GARGOYLE:
            return montype
    return NON_PM


def big_to_little(montype: int) -> int:
    """C: mondata.c#big_to_little (1315-1326) -- the previous growth form
    of a species (identity when it has none).  The table's duplicate
    little forms mean two bigs can share a little (C's scan takes the
    FIRST row whose second column matches)."""
    for little, big in _GROWNUPS_ROWS:
        if PM_NAMES.index(big) == montype:
            return PM_NAMES.index(little)
    return montype


# ------------------------------------------------------------
# Attack/damage queries (C: mondata.c)
# ------------------------------------------------------------


def attacktype_fordmg(ptr: PerMonst, atyp: int, dtyp: int) -> Optional[Attack]:
    """The first attack of type `atyp` doing damage `dtyp`, or None
    (C: attacktype_fordmg)."""
    for a in ptr.mattk:
        if a.aatyp == atyp and (dtyp == AD_ANY or a.adtyp == dtyp):
            return a
    return None


def attacktype(ptr: PerMonst, atyp: int) -> bool:
    return attacktype_fordmg(ptr, atyp, AD_ANY) is not None


def dmgtype_fromattack(ptr: PerMonst, dtyp: int, atyp: int) -> Optional[Attack]:
    """The first attack of type `atyp` doing damage `dtyp`, or None
    (C: dmgtype_fromattack)."""
    for a in ptr.mattk:
        if a.adtyp == dtyp and (atyp == AT_ANY or a.aatyp == atyp):
            return a
    return None


def dmgtype(ptr: PerMonst, dtyp: int) -> bool:
    return dmgtype_fromattack(ptr, dtyp, AT_ANY) is not None


def noattacks(ptr: PerMonst) -> bool:
    """True if the monster has no attacks (C: noattacks).  AT_BOOM
    (passive death explosion) doesn't count."""
    for a in ptr.mattk:
        if a.aatyp == AT_BOOM:
            continue
        if a.aatyp:
            return False
    return True


def ranged_attk(ptr: PerMonst) -> bool:
    """True if the monster can attack at range (C: ranged_attk)."""
    return any(distance_atk_type(a.aatyp) for a in ptr.mattk)


def sticks(ptr: PerMonst) -> bool:
    """The creature sticks other creatures it hits (C: sticks)."""
    return (
        dmgtype(ptr, AD_STCK)
        or (dmgtype(ptr, AD_WRAP) and not attacktype(ptr, AT_ENGL))
        or attacktype(ptr, AT_HUGS)
    )


def is_armed(ptr: PerMonst) -> bool:
    return attacktype(ptr, AT_WEAP)


def can_breathe(ptr: PerMonst) -> bool:
    return attacktype(ptr, AT_BREA)


def could_twoweap(ptr: PerMonst) -> bool:
    """Multiple weapon attacks -> two-weapon combat (C: could_twoweap)."""
    n = sum(1 for a in ptr.mattk[:3] if a.aatyp == AT_WEAP)
    return n > 1


# ------------------------------------------------------------
# mondata.h predicates (pure functions of a PerMonst)
# ------------------------------------------------------------


def verysmall(ptr: PerMonst) -> bool:
    return ptr.msize < MZ_SMALL


def bigmonst(ptr: PerMonst) -> bool:
    return ptr.msize >= MZ_LARGE


# C: mondata.c 1366-1407 -- the locomotion / stagger verb tables (the
# wave-270 port).  Each row is (lower, Lower, -ing, -ING): the first
# pair is locomotion's, the second stagger's.
_LOCOVERBS = {
    "levitate": ("float", "Float", "wobble", "Wobble"),
    "flys": ("fly", "Fly", "flutter", "Flutter"),
    "flyl": ("fly", "Fly", "stagger", "Stagger"),
    "slither": ("slither", "Slither", "falter", "Falter"),
    # C comments out "swim": "we lack sufficient information to know
    # whether water is involved"
    "ooze": ("ooze", "Ooze", "tremble", "Tremble"),
    "immobile": ("wiggle", "Wiggle", "pulsate", "Pulsate"),
    "crawl": ("crawl", "Crawl", "falter", "Falter"),
}


def _loco_verb(ptr: PerMonst, dflt: str, upper: bool) -> str:
    """C: locomotion / stagger's shared ladder -- the first matching
    category's verb (index 1/3 when the caller passed a Capitalised
    default, 0/2 otherwise); the default itself when the monster matches
    no category.  (C's parameter is ``def`` -- a Python keyword here,
    so the port reads it as ``dflt``.)"""
    i = 1 if upper else 0
    if is_floater(ptr):
        table = _LOCOVERBS["levitate"]
    elif is_flyer(ptr) and ptr.msize <= MZ_SMALL:
        table = _LOCOVERBS["flys"]
    elif is_flyer(ptr) and ptr.msize > MZ_SMALL:
        table = _LOCOVERBS["flyl"]
    elif slithy(ptr):
        table = _LOCOVERBS["slither"]
    elif amorphous(ptr):
        table = _LOCOVERBS["ooze"]
    elif not ptr.mmove:
        table = _LOCOVERBS["immobile"]
    elif nolimbs(ptr):
        table = _LOCOVERBS["crawl"]
    else:
        return dflt
    return table[i + 2]


def locomotion(ptr: PerMonst, dflt: str) -> str:
    """C: locomotion (mondata.c 1379-1392) -- the verb describing how
    the monster moves ("float" / "fly" / "slither" / ...), the default
    when no category matches.  The case of the default picks the plain
    or Capitalised form."""
    return _loco_verb(ptr, dflt, dflt[:1].isupper())


def stagger(ptr: PerMonst, dflt: str) -> str:
    """C: stagger (mondata.c 1394-1407) -- the same ladder as
    ``locomotion`` but the STAGGER column of the verbs ("wobble" /
    "flutter" / "stagger" / "falter" / "tremble" / "pulsate" /
    "falter"), the default when no category matches."""
    return _loco_verb(ptr, dflt, dflt[:1].isupper())


def pm_resistance(ptr: PerMonst, typ: int) -> bool:
    return bool(ptr.mresists & typ)


# C: mondata.c 128-197 (Resists_Elem), 213-244 (resists_magm).  The
# monster half of the elemental bit test, through
# `mon_resistancebits(mon) & rsstmask` (monst.h 284-285: mresists |
# mextrinsics | mintrinsics; the low 8 bits are the mresists
# resistances, prop.h's res_to_mr).  PLAN-EQUIPMENT phase A2: the
# queries take C's `struct monst *mon` signature (monst.h 286-293),
# not the PerMonst row -- the row is read through mon.mdata, and a
# monster with no row (a flat-stat demo monster) answers False.
# The hero half reads core.props.has_property at the rules.resists
# choke point (C's is_you u_resist branch).
# SKIP: mondata.c 173-195 — needs artifacts — the worn / carried resistance arms of Resists_Elem (no artifact defends())


def mon_resistancebits(mon: "Monster") -> int:
    """C: mon_resistancebits (monst.h 284-285) -- the monster's
    resistance bitmask: the row's ``mresists`` ORed with the
    instance's ``mextrinsics`` and ``mintrinsics`` (monst.h 124-125).
    Phase D's update_mon_extrinsics writes the masks; today they are
    0, so a bare monster reads its row only.  A monster with no row
    answers 0."""
    if mon.mdata is None:
        return 0
    return int(mon.mdata.mresists) | mon.mextrinsics | mon.mintrinsics


def resists_fire(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.FIRE)


def resists_cold(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.COLD)


def resists_sleep(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.SLEEP)


def resists_disint(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.DISINT)


def resists_elec(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.ELEC)


def resists_poison(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.POISON)


def resists_acid(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.ACID)


def resists_ston(mon: "Monster") -> bool:
    return bool(mon_resistancebits(mon) & MR.STONE)


def resists_magm(mon: "Monster") -> bool:
    """C: resists_magm (mondata.c 213-244) -- NOT a bit test: magic
    resistance is the attack-type test (a monster that breathes or hits
    with AD_MAGM / AD_RBRE), the baby gray dragon, or the ANTIMAGIC
    prop (the hero's half reads props at the rules.resists choke
    point; no artifact defends() in the port)."""
    if mon.mdata is None:
        return False
    ptr = mon.mdata
    return (
        dmgtype(ptr, AD_MAGM)
        or ptr.pmidx == PM_BABY_GRAY_DRAGON
        or dmgtype(ptr, AD_RBRE)
    )


def is_flyer(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_FLY)


def is_floater(ptr: PerMonst) -> bool:
    return ptr.mlet in (S_EYE, S_LIGHT)


def is_clinger(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_CLING)


def grounded(ptr: PerMonst, has_ceiling: bool) -> bool:
    """C: grounded -- the level-ceiling bit is an explicit parameter."""
    return (
        not is_flyer(ptr)
        and not is_floater(ptr)
        and (not is_clinger(ptr) or not has_ceiling)
    )


def is_swimmer(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_SWIM)


def breathless(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_BREATHLESS)


def amphibious(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_AMPHIBIOUS)


def cant_drown(ptr: PerMonst) -> bool:
    return is_swimmer(ptr) or amphibious(ptr) or breathless(ptr)


def passes_walls(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_WALLWALK)


def amorphous(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_AMORPHOUS)


def noncorporeal(ptr: PerMonst) -> bool:
    return ptr.mlet == S_GHOST


def tunnels(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_TUNNEL)


def needspick(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_NEEDPICK)


def hides_under(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_CONCEAL)


def is_hider(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_HIDE)


def ceiling_hider(ptr: PerMonst) -> bool:
    return is_hider(ptr) and (
        (is_clinger(ptr) and ptr.mlet != S_MIMIC) or is_flyer(ptr)
    )


def haseyes(ptr: PerMonst) -> bool:
    """C: mondata.h 46 -- the M1_NOEYES FLAG test, NOT an eyecount test
    (the floating eye carries the flag clear: eyecount 1 but haseyes
    TRUE -- the one-eyed species LEARN in C's mons_see_trap too)."""
    return not (ptr.mflags1 & M1_NOEYES)


def eyecount(ptr: PerMonst) -> int:
    if not haseyes(ptr):
        return 0
    if ptr.pmidx in (PM_CYCLOPS, PM_FLOATING_EYE):
        return 1
    return 2


def nohands(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_NOHANDS)


def nolimbs(ptr: PerMonst) -> bool:
    return (ptr.mflags1 & M1_NOLIMBS) == M1_NOLIMBS


def notake(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_NOTAKE)


def has_head(ptr: PerMonst) -> bool:
    return not (ptr.mflags1 & M1_NOHEAD)


def has_horns(ptr: PerMonst) -> bool:
    return num_horns(ptr) > 0


def is_whirly(ptr: PerMonst) -> bool:
    return ptr.mlet == S_VORTEX or ptr.pmidx == PM_AIR_ELEMENTAL


def flaming(ptr: PerMonst) -> bool:
    return ptr.pmidx in (
        PM_FIRE_VORTEX,
        PM_FLAMING_SPHERE,
        PM_FIRE_ELEMENTAL,
        PM_SALAMANDER,
    )


def is_silent(ptr: PerMonst) -> bool:
    return ptr.msound == MS_SILENT


def unsolid(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_UNSOLID)


def mindless(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_MINDLESS)


def humanoid(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_HUMANOID)


def is_animal(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_ANIMAL)


def slithy(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_SLITHY)


def is_wooden(ptr: PerMonst) -> bool:
    return ptr.pmidx == PM_WOOD_GOLEM


def thick_skinned(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_THICK_HIDE)


def hug_throttles(ptr: PerMonst) -> bool:
    # rope golem
    return ptr.pmidx == _pm("rope golem")


def digests(ptr: PerMonst) -> bool:
    return dmgtype_fromattack(ptr, AD_DGST, AT_ENGL) is not None


def enfolds(ptr: PerMonst) -> bool:
    return dmgtype_fromattack(ptr, AD_WRAP, AT_ENGL) is not None


# ------------------------------------------------------------
# mbodypart (polyself.c 1971-2140) -- the part-name ladder
# ------------------------------------------------------------

# C: the 13 part-name tables (polyself.c 1974-2047).  Index order is
# the bodypart_types enum (hack.h 129-150: ARM 0 .. STOMACH 18).
_HUMANOID_PARTS = (
    "arm",
    "eye",
    "face",
    "finger",
    "fingertip",
    "foot",
    "hand",
    "handed",
    "head",
    "leg",
    "light headed",
    "neck",
    "spine",
    "toe",
    "hair",
    "blood",
    "lung",
    "nose",
    "stomach",
)
_JELLY_PARTS = (
    "pseudopod",
    "dark spot",
    "front",
    "pseudopod extension",
    "pseudopod extremity",
    "pseudopod root",
    "grasp",
    "grasped",
    "cerebral area",
    "lower pseudopod",
    "viscous",
    "middle",
    "surface",
    "pseudopod extremity",
    "ripples",
    "juices",
    "surface",
    "sensor",
    "stomach",
)
_ANIMAL_PARTS = (
    "forelimb",
    "eye",
    "face",
    "foreclaw",
    "claw tip",
    "rear claw",
    "foreclaw",
    "clawed",
    "head",
    "rear limb",
    "light headed",
    "neck",
    "spine",
    "rear claw tip",
    "fur",
    "blood",
    "lung",
    "nose",
    "stomach",
)
_BIRD_PARTS = (
    "wing",
    "eye",
    "face",
    "wing",
    "wing tip",
    "foot",
    "wing",
    "winged",
    "head",
    "leg",
    "light headed",
    "neck",
    "spine",
    "toe",
    "feathers",
    "blood",
    "lung",
    "bill",
    "stomach",
)
_HORSE_PARTS = (
    "foreleg",
    "eye",
    "face",
    "forehoof",
    "hoof tip",
    "rear hoof",
    "forehoof",
    "hooved",
    "head",
    "rear leg",
    "light headed",
    "neck",
    "backbone",
    "rear hoof tip",
    "mane",
    "blood",
    "lung",
    "nose",
    "stomach",
)
_SPHERE_PARTS = (
    "appendage",
    "optic nerve",
    "body",
    "tentacle",
    "tentacle tip",
    "lower appendage",
    "tentacle",
    "tentacled",
    "body",
    "lower tentacle",
    "rotational",
    "equator",
    "body",
    "lower tentacle tip",
    "cilia",
    "life force",
    "retina",
    "olfactory nerve",
    "interior",
)
_FUNGUS_PARTS = (
    "mycelium",
    "visual area",
    "front",
    "hypha",
    "hypha",
    "root",
    "strand",
    "stranded",
    "cap area",
    "rhizome",
    "sporulated",
    "stalk",
    "root",
    "rhizome tip",
    "spores",
    "juices",
    "gill",
    "gill",
    "interior",
)
_VORTEX_PARTS = (
    "region",
    "eye",
    "front",
    "minor current",
    "minor current",
    "lower current",
    "swirl",
    "swirled",
    "central core",
    "lower current",
    "addled",
    "center",
    "currents",
    "edge",
    "currents",
    "life force",
    "center",
    "leading edge",
    "interior",
)
_SNAKE_PARTS = (
    "vestigial limb",
    "eye",
    "face",
    "large scale",
    "large scale tip",
    "rear region",
    "scale gap",
    "scale gapped",
    "head",
    "rear region",
    "light headed",
    "neck",
    "length",
    "rear scale",
    "scales",
    "blood",
    "lung",
    "forked tongue",
    "stomach",
)
_WORM_PARTS = (
    "anterior segment",
    "light sensitive cell",
    "clitellum",
    "setae",
    "setae",
    "posterior segment",
    "segment",
    "segmented",
    "anterior segment",
    "posterior",
    "over stretched",
    "clitellum",
    "length",
    "posterior setae",
    "setae",
    "blood",
    "skin",
    "prostomium",
    "stomach",
)
_SPIDER_PARTS = (
    "pedipalp",
    "eye",
    "face",
    "pedipalp",
    "tarsus",
    "claw",
    "pedipalp",
    "palped",
    "cephalothorax",
    "leg",
    "spun out",
    "cephalothorax",
    "abdomen",
    "claw",
    "hair",
    "hemolymph",
    "book lung",
    "labrum",
    "digestive tract",
)
_FISH_PARTS = (
    "fin",
    "eye",
    "premaxillary",
    "pelvic axillary",
    "pelvic fin",
    "anal fin",
    "pectoral fin",
    "finned",
    "head",
    "peduncle",
    "played out",
    "gills",
    "dorsal fin",
    "caudal fin",
    "scales",
    "blood",
    "gill",
    "nostril",
    "stomach",
)

# C: the not_claws string (polyself.c 2050-2054) -- the monster classes
# whose claw attacks should still read as hands, not claws.
_NOT_CLAWS = (
    S_HUMAN,
    S_MUMMY,
    S_ZOMBIE,
    S_ANGEL,
    S_NYMPH,
    S_LEPRECHAUN,
    S_QUANTMECH,
    S_VAMPIRE,
    S_ORC,
    S_GIANT,
)


def mbodypart(ptr: PerMonst, part: int) -> str:
    """C: mbodypart (polyself.c 1971-2140) -- the name of a monster's
    body part for the message ladder.  ``part`` is the bodypart_types
    index (hack.h 129-150); the ladder is C's special-case chain over
    the 13 part-name tables above.

    The port's divergence: C's ``impossible("mbodypart: bad part")``
    arm (2057-2060) answers "mystery part" -- the port keeps that
    answer (no impossible log)."""
    from .monst_defs import BodyPart

    if part <= int(BodyPart.NO_PART):
        return "mystery part"  # C 2057-2060's impossible arm
    part = int(part)
    mlet = ptr.mlet
    # C 2063-2077: the dog / feline / rodent / owlbear paw arms
    if mlet in (S_DOG, S_FELINE, S_RODENT) or ptr.pmidx == PM_OWLBEAR:
        if part == int(BodyPart.HAND):
            return "paw"
        if part == int(BodyPart.HANDED):
            return "pawed"
        if part == int(BodyPart.FOOT):
            return "rear paw"
        if part in (int(BodyPart.ARM), int(BodyPart.LEG)):
            return _HORSE_PARTS[part]  # "foreleg", "rear leg"
        # other parts fall through to the animal table below
    elif mlet == S_YETI:
        # C 2078-2081: opposable thumbs -- yeti / sasquatch, monkey / ape
        return _HUMANOID_PARTS[part]
    # C 2082-2086: the claw attacks overload -- a clawed humanoid that
    # is not one of the not_claws classes reads its hand as a claw
    if part in (int(BodyPart.HAND), int(BodyPart.HANDED)) and (
        humanoid(ptr)
        and attacktype(ptr, AT_CLAW)
        and mlet not in _NOT_CLAWS
        and ptr.pmidx != PM_STONE_GOLEM
        and ptr.pmidx != PM_AMOROUS_DEMON
    ):
        return "claw" if part == int(BodyPart.HAND) else "clawed"
    # C 2087-2097: the special cases (the trunk, the shark skin, the
    # jellyfish / kraken tentacle, the floating eye's cornea)
    if ptr.pmidx in (PM_MUMAK, PM_MASTODON) and part == int(BodyPart.NOSE):
        return "trunk"
    if ptr.pmidx == PM_SHARK and part == int(BodyPart.HAIR):
        return "skin"  # sharks don't have scales
    if ptr.pmidx in (PM_JELLYFISH, PM_KRAKEN) and part in (
        int(BodyPart.ARM),
        int(BodyPart.FINGER),
        int(BodyPart.HAND),
        int(BodyPart.FOOT),
        int(BodyPart.TOE),
    ):
        return "tentacle"
    if ptr.pmidx == PM_FLOATING_EYE and part == int(BodyPart.EYE):
        return "cornea"
    # C 2098-2139: the class ladder
    if humanoid(ptr) and part in (
        int(BodyPart.ARM),
        int(BodyPart.FINGER),
        int(BodyPart.FINGERTIP),
        int(BodyPart.HAND),
        int(BodyPart.HANDED),
    ):
        return _HUMANOID_PARTS[part]
    if mlet == S_COCKATRICE:
        return _SNAKE_PARTS[part] if part == int(BodyPart.HAIR) else _BIRD_PARTS[part]
    if ptr.pmidx == PM_RAVEN:
        return _BIRD_PARTS[part]
    if (
        mlet in (S_CENTAUR, S_UNICORN)
        or ptr.pmidx == PM_KI_RIN
        or (ptr.pmidx == PM_ROTHE and part != int(BodyPart.HAIR))
    ):
        return _HORSE_PARTS[part]
    if mlet == S_LIGHT:
        if part == int(BodyPart.HANDED):
            return "rayed"
        if part in (
            int(BodyPart.ARM),
            int(BodyPart.FINGER),
            int(BodyPart.FINGERTIP),
            int(BodyPart.HAND),
        ):
            return "ray"
        return "beam"
    if ptr.pmidx == PM_STALKER and part == int(BodyPart.HEAD):
        return "head"
    if mlet == S_EEL and ptr.pmidx != PM_JELLYFISH:
        return _FISH_PARTS[part]
    if mlet == S_WORM:
        return _WORM_PARTS[part]
    if mlet == S_SPIDER:
        return _SPIDER_PARTS[part]
    if slithy(ptr) or (mlet == S_DRAGON and part == int(BodyPart.HAIR)):
        return _SNAKE_PARTS[part]
    if mlet == S_EYE:
        return _SPHERE_PARTS[part]
    if mlet in (S_JELLY, S_PUDDING, S_BLOB) or ptr.pmidx == PM_JELLYFISH:
        return _JELLY_PARTS[part]
    if mlet in (S_VORTEX, S_ELEMENTAL):
        return _VORTEX_PARTS[part]
    if mlet == S_FUNGUS:
        return _FUNGUS_PARTS[part]
    if humanoid(ptr):
        return _HUMANOID_PARTS[part]
    return _ANIMAL_PARTS[part]


def slimeproof(ptr: PerMonst) -> bool:
    return ptr.pmidx == _pm("green slime") or flaming(ptr) or noncorporeal(ptr)


def lays_eggs(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_OVIPAROUS)


def eggs_in_water(ptr: PerMonst) -> bool:
    return lays_eggs(ptr) and ptr.mlet == S_EEL and is_swimmer(ptr)


def regenerates(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_REGEN)


def perceives(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_SEE_INVIS)


def can_teleport(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_TPORT)


def control_teleport(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_TPORT_CNTRL)


def telepathic(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_FLOATING_EYE, PM_MIND_FLAYER, PM_MASTER_MIND_FLAYER)


def acidic(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_ACID)


def poisonous(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_POIS)


def carnivorous(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_CARNIVORE)


def herbivorous(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_HERBIVORE)


def metallivorous(ptr: PerMonst) -> bool:
    return bool(ptr.mflags1 & M1_METALLIVORE)


def polyok(ptr: PerMonst) -> bool:
    return not (ptr.mflags2 & M2_NOPOLY)


def is_shapeshifter(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_SHAPESHIFTER)


def is_undead(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_UNDEAD)


def is_were(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_WERE)


def is_elf(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_ELF)


def is_dwarf(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_DWARF)


def is_gnome(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_GNOME)


def is_orc(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_ORC)


def is_human(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_HUMAN)


def is_bat(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_BAT, PM_GIANT_BAT, PM_VAMPIRE_BAT)


def is_bird(ptr: PerMonst) -> bool:
    return ptr.mlet == S_BAT and not is_bat(ptr)


def is_giant(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_GIANT)


def is_domestic(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_DOMESTIC)


def is_demon(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_DEMON)


def is_mercenary(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_MERC)


def is_male(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_MALE)


def is_female(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_FEMALE)


def is_neuter(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_NEUTER)


def is_wanderer(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_WANDER)


def always_hostile(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_HOSTILE)


def always_peaceful(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_PEACEFUL)


def extra_nasty(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_NASTY)


def strongmonst(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_STRONG)


def cantwield(ptr: PerMonst) -> bool:
    return nohands(ptr) or verysmall(ptr)


def sliparm(ptr: PerMonst) -> bool:
    return is_whirly(ptr) or ptr.msize <= MZ_SMALL or noncorporeal(ptr)


def breakarm(ptr: PerMonst) -> bool:
    if sliparm(ptr):
        return False
    return (
        bigmonst(ptr)
        or (ptr.msize > MZ_SMALL and not humanoid(ptr))
        or ptr.pmidx == _pm("marilith")
        or ptr.pmidx == _pm("winged gargoyle")
    )


def cantweararm(ptr: PerMonst) -> bool:
    return breakarm(ptr) or sliparm(ptr)


def throws_rocks(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_ROCKTHROW)


def type_is_pname(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_PNAME)


def is_lord(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_LORD)


def is_prince(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_PRINCE)


def is_ndemon(ptr: PerMonst) -> bool:
    return is_demon(ptr) and not (ptr.mflags2 & (M2_LORD | M2_PRINCE))


def is_dlord(ptr: PerMonst) -> bool:
    return is_demon(ptr) and is_lord(ptr)


def is_dprince(ptr: PerMonst) -> bool:
    return is_demon(ptr) and is_prince(ptr)


def is_minion(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_MINION)


def likes_gold(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_GREEDY)


def likes_gems(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_JEWELS)


def likes_objs(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_COLLECT) or is_armed(ptr)


def likes_magic(ptr: PerMonst) -> bool:
    return bool(ptr.mflags2 & M2_MAGIC)


def webmaker(ptr: PerMonst) -> bool:
    return ptr.pmidx in (_pm("cave spider"), _pm("giant spider"))


def is_unicorn(ptr: PerMonst) -> bool:
    return ptr.mlet == S_UNICORN and likes_gems(ptr)


def is_longworm(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_BABY_LONG_WORM, PM_LONG_WORM, _pm("long worm tail"))


def is_covetous(ptr: PerMonst) -> bool:
    return bool(ptr.mflags3 & M3_COVETOUS)


def infravision(ptr: PerMonst) -> bool:
    return bool(ptr.mflags3 & M3_INFRAVISION)


def infravisible(ptr: PerMonst) -> bool:
    return bool(ptr.mflags3 & M3_INFRAVISIBLE)


def is_displacer(ptr: PerMonst) -> bool:
    return bool(ptr.mflags3 & M3_DISPLACES)


def is_mplayer(ptr: PerMonst) -> bool:
    return PM_ARCHEOLOGIST <= ptr.pmidx <= PM_WIZARD


def is_watch(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_WATCHMAN, PM_WATCH_CAPTAIN)


def is_rider(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_DEATH, PM_FAMINE, PM_PESTILENCE)


def same_race(pm1: PerMonst, pm2: PerMonst) -> bool:
    """C: mondata.c#same_race (771-871) -- do two monster types belong
    to the same species?

    The live subset, in C's order: the exact-match head, the player-
    race predicates (human / elf / dwarf / gnome / orc), the giant /
    golem / mind-flayer arms, the kobold / kobold-zombie / kobold-mummy
    group, the ogre / nymph / centaur / unicorn / dragon / naga
    mlet arms, the rider / minion arms, the tengu-vs-imp pair (C's
    `PM_TENGU` disjunct), the imp / demon arms, the undead mlet arms
    (zombie / mummy / vampire / lich / wraith / ghost), the gargoyle
    pair, the killer-bee / queen-bee pair and the long-worm group (the
    C `is_longworm` arm handles the tail).

    The big_to_little / little_to_big growth-table walk (843-857) is
    LIVE (Wave 145, the growth_tables machinery): a same-mlet pair that
    is a genuine little/big pair matches through the walk.  The port's
    `GROWNUPS` is the complete C table, so the walk's answers are C's;
    the explicit gargoyle / bee / long-worm arms below still run FIRST
    (C's own order -- the walk is C's 843-857 tail)."""
    let1 = pm1.mlet
    let2 = pm2.mlet
    if pm1 is pm2 or pm1.pmidx == pm2.pmidx:
        # C 775-776: exact match
        return True
    # C 777-787: the player races have their own predicates
    if is_human(pm1):
        return is_human(pm2)
    if is_elf(pm1):
        return is_elf(pm2)
    if is_dwarf(pm1):
        return is_dwarf(pm2)
    if is_gnome(pm1):
        return is_gnome(pm2)
    if is_orc(pm1):
        return is_orc(pm2)
    # C 788-794: the less precise type arms
    if is_giant(pm1):
        return is_giant(pm2)
    if is_golem(pm1):
        return is_golem(pm2)
    if is_mind_flayer(pm1):
        return is_mind_flayer(pm2)
    # C 795-798: the kobold group (the zombie / mummy rows carry the
    # S_KOBOLD mlet in C, so the mlet test alone covers them -- the
    # explicit pmidx tests stay for the placeholder rows)
    if let1 == S_KOBOLD or pm1.pmidx in (PM_KOBOLD_ZOMBIE, PM_KOBOLD_MUMMY):
        return let2 == S_KOBOLD or pm2.pmidx in (PM_KOBOLD_ZOMBIE, PM_KOBOLD_MUMMY)
    # C 799-810: the mlet arms
    if let1 == S_OGRE:
        return let2 == S_OGRE
    if let1 == S_NYMPH:
        return let2 == S_NYMPH
    if let1 == S_CENTAUR:
        return let2 == S_CENTAUR
    if is_unicorn(pm1):
        return is_unicorn(pm2)
    if let1 == S_DRAGON:
        return let2 == S_DRAGON
    if let1 == S_NAGA:
        return let2 == S_NAGA
    # C 811-815: the rider / minion arms
    if is_rider(pm1):
        return is_rider(pm2)
    if is_minion(pm1):
        return is_minion(pm2)
    # C 816-825: the tengu / imp / demon arms
    if pm1.pmidx == PM_TENGU or pm2.pmidx == PM_TENGU:
        return False
    if let1 == S_IMP:
        return let2 == S_IMP
    if let2 == S_IMP:
        return False
    if is_demon(pm1):
        return is_demon(pm2)
    # C 826-840: the undead arms
    if is_undead(pm1):
        if let1 == S_ZOMBIE:
            return let2 == S_ZOMBIE
        if let1 == S_MUMMY:
            return let2 == S_MUMMY
        if let1 == S_VAMPIRE:
            return let2 == S_VAMPIRE
        if let1 == S_LICH:
            return let2 == S_LICH
        if let1 == S_WRAITH:
            return let2 == S_WRAITH
        if let1 == S_GHOST:
            return let2 == S_GHOST
    elif is_undead(pm2):
        return False
    # C 843-857: the growth-table walk (Wave 145, the growth_tables
    # machinery) -- a same-mlet pair that is a genuine little/big pair
    # matches; the loop stops when the walk returns to its own row
    if let1 == let2:
        prv = pm1.pmidx
        nxt = big_to_little(prv)
        while nxt != prv:
            if nxt == pm2.pmidx:
                return True
            prv, nxt = nxt, big_to_little(nxt)
        prv = pm1.pmidx
        nxt = little_to_big(prv)
        while nxt != prv:
            if nxt == pm2.pmidx:
                return True
            prv, nxt = nxt, little_to_big(nxt)
    # C 859-861: the gargoyle pair (C's own explicit arm -- the walk
    # above already covers the pair; C's order stands)
    if pm1.pmidx in (PM_GARGOYLE, PM_WINGED_GARGOYLE):
        return pm2.pmidx in (PM_GARGOYLE, PM_WINGED_GARGOYLE)
    # C 862-863: the bee pair
    if pm1.pmidx in (PM_KILLER_BEE, PM_QUEEN_BEE):
        return pm2.pmidx in (PM_KILLER_BEE, PM_QUEEN_BEE)
    # C 865-866: the long-worm group (handles the tail)
    if is_longworm(pm1):
        return is_longworm(pm2)
    # C 869-870: did not match
    return False


def is_placeholder(ptr: PerMonst) -> bool:
    """Placeholder monsters used for corpses of zombies/mummies."""
    return ptr.pmidx in (PM_ORC, PM_GIANT, PM_ELF, PM_HUMAN)


def is_reviver(ptr: PerMonst) -> bool:
    return is_rider(ptr) or ptr.mlet == S_TROLL


def unique_corpstat(ptr: PerMonst) -> bool:
    return bool(ptr.geno & 0x1000)  # G_UNIQ


def emits_light(ptr: PerMonst) -> int:
    """Light range (1) or 0 (C: emits_light)."""
    if ptr.mlet == S_LIGHT or ptr.pmidx in (
        PM_FLAMING_SPHERE,
        PM_SHOCKING_SPHERE,
        PM_BABY_GOLD_DRAGON,
        PM_FIRE_VORTEX,
    ):
        return 1
    if ptr.pmidx in (PM_FIRE_ELEMENTAL, PM_GOLD_DRAGON):
        return 1
    return 0


def pm_invisible(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_STALKER, PM_BLACK_LIGHT)


def likes_lava(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_FIRE_ELEMENTAL, PM_SALAMANDER)


def likes_fire(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_FIRE_VORTEX, PM_FLAMING_SPHERE) or likes_lava(ptr)


def touch_petrifies(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_COCKATRICE, PM_CHICKATRICE)


def flesh_petrifies(ptr: PerMonst) -> bool:
    """Medusa doesn't pass touch_petrifies() but petrifies if eaten."""
    return touch_petrifies(ptr) or ptr.pmidx == PM_MEDUSA


def passes_rocks(ptr: PerMonst) -> bool:
    return passes_walls(ptr) and not unsolid(ptr)


def is_mind_flayer(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_MIND_FLAYER, PM_MASTER_MIND_FLAYER)


def is_vampire(ptr: PerMonst) -> bool:
    return ptr.mlet == S_VAMPIRE


def hates_light(ptr: PerMonst) -> bool:
    return ptr.pmidx == PM_GREMLIN


def weirdnonliving(ptr: PerMonst) -> bool:
    return is_golem(ptr) or ptr.mlet == S_VORTEX


def nonliving(ptr: PerMonst) -> bool:
    return is_undead(ptr) or ptr.pmidx == PM_MANES or weirdnonliving(ptr)


def completelyburns(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_PAPER_GOLEM, PM_STRAW_GOLEM)


def on_fire(ptr: PerMonst, mattk: Attack) -> str:
    """C: on_fire (mondata.c 1411-1445) -- the phrase for a monster
    caught by a fire attack: the fire forms are already burning, the
    water / steam forms boil, ice / glass melts, stone / clay / gold /
    earth heats up; a hug attack is "being roasted", else "on fire"."""
    if ptr.pmidx in (
        PM_FLAMING_SPHERE,
        PM_FIRE_VORTEX,
        PM_FIRE_ELEMENTAL,
        PM_SALAMANDER,
    ):
        return "already on fire"
    if ptr.pmidx in (PM_WATER_ELEMENTAL, PM_FOG_CLOUD, PM_STEAM_VORTEX):
        return "boiling"
    if ptr.pmidx in (PM_ICE_VORTEX, PM_GLASS_GOLEM):
        return "melting"
    if ptr.pmidx in (
        PM_STONE_GOLEM,
        PM_CLAY_GOLEM,
        PM_GOLD_GOLEM,
        PM_AIR_ELEMENTAL,
        PM_EARTH_ELEMENTAL,
        PM_DUST_VORTEX,
        PM_ENERGY_VORTEX,
    ):
        return "heating up"
    if mattk.aatyp == AT_HUGS:
        return "being roasted"
    return "on fire"


def completelyrots(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_WOOD_GOLEM, PM_LEATHER_GOLEM)


def completelyrusts(ptr: PerMonst) -> bool:
    return ptr.pmidx == PM_IRON_GOLEM


def vegan(ptr: PerMonst) -> bool:
    if ptr.mlet in (S_BLOB, S_JELLY, S_FUNGUS, S_VORTEX, S_LIGHT):
        return True
    if ptr.mlet == S_ELEMENTAL and ptr.pmidx != PM_STALKER:
        return True
    if ptr.mlet == S_GOLEM and ptr.pmidx not in (PM_FLESH_GOLEM, PM_LEATHER_GOLEM):
        return True
    return noncorporeal(ptr)


def vegetarian(ptr: PerMonst) -> bool:
    return vegan(ptr) or (ptr.mlet == S_PUDDING and ptr.pmidx != PM_BLACK_PUDDING)


def corpse_eater(ptr: PerMonst) -> bool:
    return ptr.pmidx in (PM_PURPLE_WORM, PM_BABY_PURPLE_WORM, PM_GHOUL, PM_PIRANHA)


def cantvomit(ptr: PerMonst) -> bool:
    if ptr.mlet == S_RODENT and ptr.pmidx not in (PM_ROCK_MOLE, PM_WOODCHUCK):
        return True
    return ptr.pmidx in (PM_WARHORSE, PM_HORSE, PM_PONY)


def num_horns(ptr: PerMonst) -> int:
    if ptr.pmidx in (PM_HORNED_DEVIL, PM_MINOTAUR, PM_ASMODEUS, PM_BALROG):
        return 2
    if ptr.pmidx in (PM_WHITE_UNICORN, PM_GRAY_UNICORN, PM_BLACK_UNICORN, PM_KI_RIN):
        return 1
    return 0


def hates_silver(ptr: PerMonst) -> bool:
    return (
        is_were(ptr)
        or ptr.mlet == S_VAMPIRE
        or is_demon(ptr)
        or ptr.pmidx == PM_SHADE
        or (ptr.mlet == S_IMP and ptr.pmidx != PM_TENGU)
    )


def hates_blessings(ptr: PerMonst) -> bool:
    return is_undead(ptr) or is_demon(ptr)


def passes_bars(ptr: PerMonst) -> bool:
    return (
        passes_walls(ptr)
        or amorphous(ptr)
        or unsolid(ptr)
        or is_whirly(ptr)
        or verysmall(ptr)
        or dmgtype(ptr, AD_RUST)
        or dmgtype(ptr, AD_CORR)
        or metallivorous(ptr)
        or (slithy(ptr) and not bigmonst(ptr))
    )


def olfaction(ptr: PerMonst) -> bool:
    """Presumed sense of smell (C: olfaction)."""
    if is_golem(ptr) or ptr.mlet in (
        S_EYE,
        S_JELLY,
        S_BLOB,
        S_VORTEX,
        S_ELEMENTAL,
        S_FUNGUS,
        S_LIGHT,
    ):
        return False
    return True


# ------------------------------------------------------------
# Zombie/undead type mapping (C: zombie_maker, zombie_form,
# undead_to_corpse, genus, pm_to_cham)
# ------------------------------------------------------------


def zombie_maker(mon) -> bool:
    """True if mon can turn others into zombies (C: zombie_maker)."""
    pm = mon.mdata
    if getattr(mon, "mcan", 0):
        return False
    if pm.mlet == S_ZOMBIE:
        # Z-class monsters that aren't actually zombies go here
        if pm.pmidx in (PM_GHOUL, PM_SKELETON):
            return False
        return True
    if pm.mlet == S_LICH:
        return True
    return False


def zombie_form(pm: PerMonst) -> int:
    """Zombie counterpart of pm, or -1 (NON_PM) (C: zombie_form)."""
    if pm.mlet == S_ZOMBIE:
        return -1  # already a zombie/ghoul/skeleton: stays as is
    if pm.mlet == S_KOBOLD:
        return PM_KOBOLD_ZOMBIE
    if pm.mlet == S_ORC:
        return PM_ORC_ZOMBIE
    if pm.mlet == S_GIANT:
        if pm.pmidx == PM_ETTIN:
            return PM_ETTIN_ZOMBIE
        return PM_GIANT_ZOMBIE
    if pm.mlet in (S_HUMAN, S_KOP):
        if is_elf(pm):
            return PM_ELF_ZOMBIE
        return PM_HUMAN_ZOMBIE
    if pm.mlet == S_HUMANOID:
        if is_dwarf(pm):
            return PM_DWARF_ZOMBIE
        return -1
    if pm.mlet == S_GNOME:
        return PM_GNOME_ZOMBIE
    return -1


def undead_to_corpse(mndx: int) -> int:
    """Living counterpart of an undead (C: undead_to_corpse)."""
    mapping = {
        PM_KOBOLD_ZOMBIE: PM_KOBOLD,
        PM_KOBOLD_MUMMY: PM_KOBOLD,
        PM_DWARF_ZOMBIE: PM_DWARF,
        PM_DWARF_MUMMY: PM_DWARF,
        PM_GNOME_ZOMBIE: PM_GNOME,
        PM_GNOME_MUMMY: PM_GNOME,
        PM_ORC_ZOMBIE: PM_ORC,
        PM_ORC_MUMMY: PM_ORC,
        PM_ELF_ZOMBIE: PM_ELF,
        PM_ELF_MUMMY: PM_ELF,
        PM_VAMPIRE: PM_HUMAN,
        PM_VAMPIRE_LEADER: PM_HUMAN,
        PM_HUMAN_ZOMBIE: PM_HUMAN,
        PM_HUMAN_MUMMY: PM_HUMAN,
        PM_GIANT_ZOMBIE: PM_GIANT,
        PM_GIANT_MUMMY: PM_GIANT,
        PM_ETTIN_ZOMBIE: PM_ETTIN,
        PM_ETTIN_MUMMY: PM_ETTIN,
    }
    return mapping.get(mndx, mndx)


def genus(mndx: int, mode: int = 0) -> int:
    """Quest guardians -> their generic species (C: genus).

    mode 1: return the character-class monster instead of the species.
    """
    if mndx in _GENUS_MAP:
        species, player = _GENUS_MAP[mndx]
        return player if mode else species
    if 0 <= mndx < NUMMONS:
        ptr = MONS[mndx]
        if ptr is not None:
            if is_human(ptr):
                return PM_HUMAN
            if is_elf(ptr):
                return PM_ELF
            if is_dwarf(ptr):
                return PM_DWARF
            if is_gnome(ptr):
                return PM_GNOME
            if is_orc(ptr):
                return PM_ORC
    return mndx


# quest guardian -> (species, player-class monster) (C: genus)
_GENUS_MAP = {
    _pm("student"): (PM_HUMAN, PM_ARCHEOLOGIST),
    _pm("chieftain"): (PM_HUMAN, _pm("barbarian")),
    _pm("neanderthal"): (PM_HUMAN, _pm("cave dweller")),
    _pm("attendant"): (PM_HUMAN, _pm("healer")),
    _pm("page"): (PM_HUMAN, _pm("knight")),
    _pm("abbot"): (PM_HUMAN, _pm("monk")),
    _pm("acolyte"): (PM_HUMAN, _pm("cleric")),
    _pm("hunter"): (PM_HUMAN, _pm("ranger")),
    _pm("thug"): (PM_HUMAN, _pm("rogue")),
    _pm("roshi"): (PM_HUMAN, _pm("samurai")),
    _pm("guide"): (PM_HUMAN, _pm("tourist")),
    _pm("apprentice"): (PM_HUMAN, PM_WIZARD),
    _pm("warrior"): (PM_HUMAN, _pm("valkyrie")),
}


def pm_to_cham(mndx: int) -> int:
    """mndx if chameleon (shapeshifter), else -1 (C: pm_to_cham)."""
    if 0 <= mndx < NUMMONS:
        ptr = MONS[mndx]
        if ptr is not None and is_shapeshifter(ptr):
            return mndx
    return -1


# ------------------------------------------------------------
# Resistances seen by monsters (C: M_SEEN_*, cvt_*, monstseesu)
# ------------------------------------------------------------

M_SEEN_NOTHING = 0x0000
M_SEEN_MAGR = 0x0001
M_SEEN_FIRE = 0x0002
M_SEEN_COLD = 0x0004
M_SEEN_SLEEP = 0x0008
M_SEEN_DISINT = 0x0010
M_SEEN_ELEC = 0x0020
M_SEEN_POISON = 0x0040
M_SEEN_ACID = 0x0080
M_SEEN_REFL = 0x0100


def cvt_adtyp_to_mseenres(adtyp: DmgType) -> int:
    table = {
        AD_MAGM: M_SEEN_MAGR,
        AD_FIRE: M_SEEN_FIRE,
        AD_COLD: M_SEEN_COLD,
        AD_SLEE: M_SEEN_SLEEP,
        AD_DISN: M_SEEN_DISINT,
        AD_ELEC: M_SEEN_ELEC,
        AD_DRST: M_SEEN_POISON,
        AD_ACID: M_SEEN_ACID,
    }
    return table.get(adtyp, M_SEEN_NOTHING)


def cvt_prop_to_mseenres(prop: int) -> int:
    table = {
        1: M_SEEN_MAGR,  # ANTIMAGIC
        2: M_SEEN_FIRE,  # FIRE_RES
        3: M_SEEN_COLD,  # COLD_RES
        4: M_SEEN_SLEEP,  # SLEEP_RES
        5: M_SEEN_DISINT,  # DISINT_RES
        6: M_SEEN_POISON,  # POISON_RES
        7: M_SEEN_ELEC,  # SHOCK_RES
        8: M_SEEN_ACID,  # ACID_RES
        9: M_SEEN_REFL,  # REFLECTING
    }
    return table.get(prop, M_SEEN_NOTHING)


# ------------------------------------------------------------
# Trap knowledge (C: mon_knows_traps / mon_learns_traps) -- pure over
# the monster's mtrapseen bitmap.
# ------------------------------------------------------------

NO_TRAP = 0
ALL_TRAPS = -1


def mon_knows_traps(mon, ttyp: int) -> bool:
    if ttyp == ALL_TRAPS:
        return bool(mon.mtrapseen)
    if ttyp == NO_TRAP:
        return not mon.mtrapseen
    return bool(mon.mtrapseen & (1 << (ttyp - 1)))


def mon_learns_traps(mon, ttyp: int) -> None:
    if ttyp == ALL_TRAPS:
        mon.mtrapseen = ~0
    elif ttyp == NO_TRAP:
        mon.mtrapseen = 0
    else:
        mon.mtrapseen |= 1 << (ttyp - 1)


# ------------------------------------------------------------
# Breath damage randomization (C: get_atkdam_type)
# ------------------------------------------------------------

_RND_BREATH_TYP = (
    AD_MAGM,
    AD_FIRE,
    AD_COLD,
    AD_SLEE,
    AD_DISN,
    AD_ELEC,
    AD_DRST,
    AD_ACID,
)


def get_atkdam_type(adtyp: int, rng) -> int:
    """AD_RBRE rolls one of the real breath types (C: get_atkdam_type)."""
    if adtyp == AD_RBRE:
        return _RND_BREATH_TYP[rng.rn2(len(_RND_BREATH_TYP))]
    return adtyp


# ------------------------------------------------------------
# seen-resistance writers (C: monst.h 96-98, mondata.c 1556-1582)
# ------------------------------------------------------------


def m_seenres(mon, mask: int) -> bool:
    """C: the m_seenres macro (monst.h 96) -- does the monster already
    know the hero resists `mask`?"""
    return bool(mon.seen_resistance & mask)


def m_setseenres(mon, mask: int) -> None:
    """C: the m_setseenres macro (monst.h 97)."""
    mon.seen_resistance |= mask


def m_clearseenres(mon, mask: int) -> None:
    """C: the m_clearseenres macro (monst.h 98)."""
    mon.seen_resistance &= ~mask


def monstseesu(world, seenres: int) -> None:
    """C: monstseesu (mondata.c 1556-1568) -- every live monster that
    can see the hero learns the hero's resistance `seenres`.  C's
    `u.uswallow` early-out (1562) is LIVE since Wave 251: a swallowed
    hero teaches nobody (the monsters cannot see him).
    """
    if seenres == M_SEEN_NOTHING:
        return
    from .types import you  # local import: mondata keeps types out of its header

    if you(world.hero).uswallow:
        return
    from .vision import m_can_see_u

    for mon in world.actors.values():
        if mon.is_hero or not mon.alive or mon.lev != world.lev:
            continue
        if m_can_see_u(world, mon):
            m_setseenres(mon, seenres)


def monstunseesu(world, seenres: int) -> None:
    """C: monstunseesu (mondata.c 1570-1582) -- the mirror: every
    seeing monster FORGETS the hero's resistance to `seenres`.  C's
    `u.uswallow` early-out (1576) is LIVE since Wave 251."""
    if seenres == M_SEEN_NOTHING:
        return
    from .types import you  # local import: the monstseesu shape

    if you(world.hero).uswallow:
        return
    from .vision import m_can_see_u

    for mon in world.actors.values():
        if mon.is_hero or not mon.alive or mon.lev != world.lev:
            continue
        if m_can_see_u(world, mon):
            m_clearseenres(mon, seenres)


# ------------------------------------------------------------
# poly_when_stoned (C: poly_when_stoned)
# ------------------------------------------------------------


def poly_when_stoned(ptr: PerMonst, state: MonState) -> bool:
    """Non-stone golems turn into stone golems unless the latter are
    genocided (C: poly_when_stoned)."""
    return (
        is_golem(ptr)
        and ptr.pmidx != _pm("stone golem")
        and not (state.mvitals[_pm("stone golem")].mvflags & G_GENOD)
    )


# ------------------------------------------------------------
# name_to_mon / name_to_monplus (C: mondata.c 882-1085)
# ------------------------------------------------------------

# C: mondata.c 946-1021 -- the alternate-spelling table (alt_spl
# names[]).  The C rows name PM_* enum constants; the port resolves
# each through PM_NAMES, which carries the row's NEUTRAL name.  The
# three human were-forms share their neutral name with the animal
# form, so those rows carry the row INDEX (PM_HUMAN_WERERAT = 261,
# PM_HUMAN_WEREJACKAL = 262, PM_HUMAN_WEREWOLF = 263 -- `.index(name,
# 200)` picks the human-form row).
_ALT_NAMES: Tuple[Tuple[str, int, int], ...] = (
    ("grey dragon", PM_NAMES.index("gray dragon"), NEUTRAL),
    ("baby grey dragon", PM_NAMES.index("baby gray dragon"), NEUTRAL),
    ("grey unicorn", PM_NAMES.index("gray unicorn"), NEUTRAL),
    ("grey ooze", PM_NAMES.index("gray ooze"), NEUTRAL),
    ("gray-elf", PM_NAMES.index("Grey-elf"), NEUTRAL),
    ("mindflayer", PM_NAMES.index("mind flayer"), NEUTRAL),
    ("master mindflayer", PM_NAMES.index("master mind flayer"), NEUTRAL),
    # priest and priestess are separate monster types, but the
    # {aligned,high} priests are one row with a gendered name
    ("aligned priest", PM_NAMES.index("aligned cleric"), MALE),
    ("aligned priestess", PM_NAMES.index("aligned cleric"), FEMALE),
    ("high priest", PM_NAMES.index("high cleric"), MALE),
    ("high priestess", PM_NAMES.index("high cleric"), FEMALE),
    # Inappropriate singularization by the -ves check above
    ("master of thief", PM_NAMES.index("Master of Thieves"), NEUTRAL),
    # misspellings that must not fall back to the rank-title prefix
    ("master thief", PM_NAMES.index("Master of Thieves"), NEUTRAL),
    ("master of assassin", PM_NAMES.index("Master Assassin"), NEUTRAL),
    ("master-lich", PM_NAMES.index("master lich"), NEUTRAL),
    ("masterlich", PM_NAMES.index("master lich"), NEUTRAL),
    # outdated names
    ("invisible stalker", PM_NAMES.index("stalker"), NEUTRAL),
    ("high-elf", PM_NAMES.index("elven monarch"), NEUTRAL),
    # other misspellings or incorrect words
    ("wood-elf", PM_NAMES.index("Woodland-elf"), NEUTRAL),
    ("wood elf", PM_NAMES.index("Woodland-elf"), NEUTRAL),
    ("woodland nymph", PM_NAMES.index("wood nymph"), NEUTRAL),
    ("halfling", PM_NAMES.index("hobbit"), NEUTRAL),
    ("genie", PM_NAMES.index("djinni"), NEUTRAL),
    # the prefix used to work around duplicate names for the were-forms
    ("human wererat", PM_NAMES.index("wererat", 200), NEUTRAL),
    ("human werejackal", PM_NAMES.index("werejackal", 200), NEUTRAL),
    ("human werewolf", PM_NAMES.index("werewolf", 200), NEUTRAL),
    ("rat wererat", PM_NAMES.index("wererat"), NEUTRAL),
    ("jackal werejackal", PM_NAMES.index("werejackal"), NEUTRAL),
    ("wolf werewolf", PM_NAMES.index("werewolf"), NEUTRAL),
    # hyphenated names
    ("ki rin", PM_NAMES.index("ki-rin"), NEUTRAL),
    ("kirin", PM_NAMES.index("ki-rin"), NEUTRAL),
    ("uruk hai", PM_NAMES.index("Uruk-hai"), NEUTRAL),
    ("orc captain", PM_NAMES.index("orc-captain"), NEUTRAL),
    ("woodland elf", PM_NAMES.index("Woodland-elf"), NEUTRAL),
    ("green elf", PM_NAMES.index("Green-elf"), NEUTRAL),
    ("grey elf", PM_NAMES.index("Grey-elf"), NEUTRAL),
    ("gray elf", PM_NAMES.index("Grey-elf"), NEUTRAL),
    ("elf lady", PM_NAMES.index("elf-noble"), FEMALE),
    ("elf lord", PM_NAMES.index("elf-noble"), MALE),
    ("elf noble", PM_NAMES.index("elf-noble"), NEUTRAL),
    ("olog hai", PM_NAMES.index("Olog-hai"), NEUTRAL),
    ("arch lich", PM_NAMES.index("arch-lich"), NEUTRAL),
    ("archlich", PM_NAMES.index("arch-lich"), NEUTRAL),
    # irregular plurals
    ("incubi", PM_NAMES.index("amorous demon"), MALE),
    ("succubi", PM_NAMES.index("amorous demon"), FEMALE),
    ("violet fungi", PM_NAMES.index("violet fungus"), NEUTRAL),
    ("homunculi", PM_NAMES.index("homunculus"), NEUTRAL),
    ("baluchitheria", PM_NAMES.index("baluchitherium"), NEUTRAL),
    ("lurkers above", PM_NAMES.index("lurker above"), NEUTRAL),
    ("cavemen", PM_NAMES.index("cave dweller"), MALE),
    ("cavewomen", PM_NAMES.index("cave dweller"), FEMALE),
    ("watchmen", PM_NAMES.index("watchman"), NEUTRAL),
    ("djinn", PM_NAMES.index("djinni"), NEUTRAL),
    ("mumakil", PM_NAMES.index("mumak"), NEUTRAL),
    ("erinyes", PM_NAMES.index("erinys"), NEUTRAL),
)


def _singular_plural(s: str) -> str:
    """C: mondata.c 933-941 -- the three plural fixups name_to_monplus
    applies to the input buffer ("vortices" -> "vortex", a trailing
    "-ies" -> "-y" except "zombies", a trailing "-ves" -> "-f")."""
    low = s.lower()
    at = low.find("vortices")
    if at >= 0:
        # C: Strcpy(s + 4, "ex") -- the copy ends the string there
        return s[:at] + "vortex"
    if len(s) > 3 and low.endswith("ies") and not low.endswith("zombies"):
        return s[:-3] + "y"
    if len(s) > 3 and low.endswith("ves"):
        return s[:-3] + "f"
    return s


# C: botl.c#title_to_mon (367-399) reads the roles[] rank-title table
# (role.c 30-576): every role's nine rank titles, each with an optional
# female form.  The port keeps the TABLE (the title -> mnum pairs, in
# C's role order -- Rogue precedes Ranger, C's own comment) and the
# walk; the rest of roles[] (the role selection, the deities, the
# quest / monster arms) stays unported -- the rank-title half is the
# only piece name_to_monplus's fallback needs (the Wave-178 port).
_RoleTitles = Tuple[Tuple[str, str], ...]
_ROLE_RANK_TITLES: Tuple[Tuple[_RoleTitles, int], ...] = (
    (
        (
            ("Digger", ""),
            ("Field Worker", ""),
            ("Investigator", ""),
            ("Exhumer", ""),
            ("Excavator", ""),
            ("Spelunker", ""),
            ("Speleologist", ""),
            ("Collector", ""),
            ("Curator", ""),
        ),
        PM_NAMES.index("archeologist"),
    ),
    (
        (
            ("Plunderer", "Plunderess"),
            ("Pillager", ""),
            ("Bandit", ""),
            ("Brigand", ""),
            ("Raider", ""),
            ("Reaver", ""),
            ("Slayer", ""),
            ("Chieftain", "Chieftainess"),
            ("Conqueror", "Conqueress"),
        ),
        PM_NAMES.index("barbarian"),
    ),
    (
        (
            ("Troglodyte", ""),
            ("Aborigine", ""),
            ("Wanderer", ""),
            ("Vagrant", ""),
            ("Wayfarer", ""),
            ("Roamer", ""),
            ("Nomad", ""),
            ("Rover", ""),
            ("Pioneer", ""),
        ),
        PM_NAMES.index("cave dweller"),
    ),
    (
        (
            ("Rhizotomist", ""),
            ("Empiric", ""),
            ("Embalmer", ""),
            ("Dresser", ""),
            ("Medicus ossium", "Medica ossium"),
            ("Herbalist", ""),
            ("Magister", "Magistra"),
            ("Physician", ""),
            ("Chirurgeon", ""),
        ),
        PM_NAMES.index("healer"),
    ),
    (
        (
            ("Gallant", ""),
            ("Esquire", ""),
            ("Bachelor", ""),
            ("Sergeant", ""),
            ("Knight", ""),
            ("Banneret", ""),
            ("Chevalier", "Chevaliere"),
            ("Seignieur", "Dame"),
            ("Paladin", ""),
        ),
        PM_NAMES.index("knight"),
    ),
    (
        (
            ("Candidate", ""),
            ("Novice", ""),
            ("Initiate", ""),
            ("Student of Stones", ""),
            ("Student of Waters", ""),
            ("Student of Metals", ""),
            ("Student of Winds", ""),
            ("Student of Fire", ""),
            ("Master", ""),
        ),
        PM_NAMES.index("monk"),
    ),
    (
        (
            ("Aspirant", ""),
            ("Acolyte", ""),
            ("Adept", ""),
            ("Priest", "Priestess"),
            ("Curate", ""),
            ("Canon", "Canoness"),
            ("Lama", ""),
            ("Patriarch", "Matriarch"),
            ("High Priest", "High Priestess"),
        ),
        PM_NAMES.index("cleric"),  # C: PM_CLERIC
    ),
    (
        (
            ("Footpad", ""),
            ("Cutpurse", ""),
            ("Rogue", ""),
            ("Pilferer", ""),
            ("Robber", ""),
            ("Burglar", ""),
            ("Filcher", ""),
            ("Magsman", "Magswoman"),
            ("Thief", ""),
        ),
        PM_NAMES.index("rogue"),
    ),
    (
        (
            ("Tenderfoot", ""),
            ("Lookout", ""),
            ("Trailblazer", ""),
            ("Reconnoiterer", "Reconnoiteress"),
            ("Scout", ""),
            ("Arbalester", ""),
            ("Archer", ""),
            ("Sharpshooter", ""),
            ("Marksman", "Markswoman"),
        ),
        PM_NAMES.index("ranger"),
    ),
    (
        (
            ("Hatamoto", ""),
            ("Ronin", ""),
            ("Ninja", "Kunoichi"),
            ("Joshu", ""),
            ("Ryoshu", ""),
            ("Kokushu", ""),
            ("Daimyo", ""),
            ("Kuge", ""),
            ("Shogun", ""),
        ),
        PM_NAMES.index("samurai"),
    ),
    (
        (
            ("Rambler", ""),
            ("Sightseer", ""),
            ("Excursionist", ""),
            ("Peregrinator", "Peregrinatrix"),
            ("Traveler", ""),
            ("Journeyer", ""),
            ("Voyager", ""),
            ("Explorer", ""),
            ("Adventurer", ""),
        ),
        PM_NAMES.index("tourist"),
    ),
    (
        (
            ("Stripling", ""),
            ("Skirmisher", ""),
            ("Fighter", ""),
            ("Man-at-arms", "Woman-at-arms"),
            ("Warrior", ""),
            ("Swashbuckler", ""),
            ("Hero", "Heroine"),
            ("Champion", ""),
            ("Lord", "Lady"),
        ),
        PM_NAMES.index("valkyrie"),
    ),
    (
        (
            ("Evoker", ""),
            ("Conjurer", ""),
            ("Thaumaturge", ""),
            ("Magician", ""),
            ("Enchanter", "Enchantress"),
            ("Sorcerer", "Sorceress"),
            ("Necromancer", ""),
            ("Wizard", ""),
            ("Mage", ""),
        ),
        PM_NAMES.index("wizard"),
    ),
)


def title_to_mon(s: str) -> Tuple[int, int]:
    """C: botl.c#title_to_mon (367-399) -- the mons[] index a rank
    title names, plus the title's length (C's *title_length out-param;
    0 for no match).

    C's walk is C's: every role in order, the nine rank titles in
    order, the MALE form tested first (``rank[j].m``) then the female
    (``rank[j].f`` -- a NULL female form never matches), each through
    ``str_start_is(str, title, TRUE)`` (hacklib.c 213-237: a
    case-blind prefix test that ALSO matches an EMPTY string -- C's
    ``!*chkstr`` arm answers TRUE, so a NULL-form title is skipped by
    C's own ``if (rank[j].f)`` guard before the call).  The first hit
    wins; no hit answers NON_PM + 0.

    C's FIXME (mondata.c 1073): the gender is NOT propagated -- the
    answer carries NEUTRAL like C's caller sees.
    """
    low = s.lower()
    for titles, mnum in _ROLE_RANK_TITLES:
        for male, female in titles:
            for title in (male, female):
                if not title:
                    continue  # C: the NULL-form guard (role.c's 0)
                if low.startswith(title.lower()):
                    # C: title_length = Strlen(rank[j].m) -- the FULL
                    # title's length, even for a partial (prefix) hit
                    # (the remainder_p callers rely on it).
                    return mnum, len(title)
    return NON_PM, 0


def name_to_mon_details(
    in_str: str, gender_name_var: int = NEUTRAL
) -> Tuple[int, int, Optional[int]]:
    """C: name_to_monplus (mondata.c 892-1085), including remainder_p.

    Returns ``(mntmp, gender, remainder_offset)``.  ``remainder_offset`` is
    C's ``remainder_p - in_str``: None when C leaves the pointer NULL, and
    otherwise the offset in the ORIGINAL input (not the article-stripped or
    plural-rewritten local string).  The public two-value helper below keeps
    all existing callers unchanged.
    """
    s = in_str
    article = 0
    if s.startswith("a "):
        article = 2
        s = s[2:]
    elif s.startswith("an "):
        article = 3
        s = s[3:]
    elif s.startswith("the "):
        article = 4
        s = s[4:]
    s = _singular_plural(s)
    slen = len(s)
    low = s.lower()

    for aname, pm_val, gend in _ALT_NAMES:
        n = len(aname)
        if low.startswith(aname) and (slen == n or s[n] in " '"):
            # C sets remainder_p before returning, even on an exact match.
            return pm_val, gend, article + n

    mntmp = NON_PM
    matchlen = 0
    matchgend = -1
    exact = False
    for i in range(LOW_PM, NUMMONS):
        row = MONS[i]
        if row is None:
            continue
        for mgend in (MALE, FEMALE, NEUTRAL):
            nm = row.pmnames[mgend]
            if not nm:
                continue
            n = len(nm)
            if n <= matchlen or slen < n or nm.lower() != low[:n]:
                continue
            if slen == n:
                mntmp, matchlen, matchgend, exact = i, n, mgend, True
                break
            rest = low[n:]
            if (
                s[n] == " "
                or rest == "s"
                or rest.startswith("s ")
                or rest == "'"
                or rest.startswith("' ")
                or rest == "'s"
                or rest.startswith("'s ")
                or rest == "es"
                or rest.startswith("es ")
            ):
                mntmp, matchlen, matchgend = i, n, mgend
        if exact:
            break

    if mntmp == NON_PM:
        # C: 1074-1075 -- the rank-title fallback.  Its length, unlike the
        # old port's discarded value, is C's *title_length and therefore the
        # remainder offset needed by postparse1.
        mntmp, matchlen = title_to_mon(s)

    remainder = article + matchlen if matchlen else None
    if matchgend != -1:
        # C: 1081 -- a neuter name match must not override a gender the
        # caller already named (the -1 sentinel is C's "unspecified").
        if gender_name_var == -1 or matchgend != NEUTRAL:
            gender_name_var = matchgend
    return mntmp, gender_name_var, remainder


def name_to_monplus(in_str: str, gender_name_var: int = NEUTRAL) -> Tuple[int, int]:
    """C: mondata.c#name_to_monplus (892-1085) -- the monster type a
    user-supplied string names, plus the gender the name hints at.

    C's int answer and its *gender_name_var pointer come back as the
    tuple ``(mntmp, gender)``; NON_PM is C's "no such monster".  The
    order is C's: strip a leading article, singularize a plural, try
    the alternate-spelling table, then the longest pmnames[] prefix
    (the trailing "s" / "'s" / "es" rules included), then
    title_to_mon (botl.c 367-399 -- the roles[] rank-title fallback,
    ported in Wave 178; C's FIXME 1073: the gender is NOT
    propagated).

    C also has a remainder_p out-parameter.  Callers that need it use
    ``name_to_mon_details``; this API deliberately retains the established
    two-value result so existing des / level-generation callers do not move.
    """
    mntmp, gender, _remainder = name_to_mon_details(in_str, gender_name_var)
    return mntmp, gender


def name_to_mon(in_str: str, gender_name_var: int = NEUTRAL) -> Tuple[int, int]:
    """C: mondata.c#name_to_mon (882-886) -- name_to_monplus with the
    remainder pointer dropped (the port carries no remainder)."""
    return name_to_monplus(in_str, gender_name_var)


def def_char_to_monclass(ch: str) -> int:
    """C: drawing.c#def_char_to_monclass (107-118) -- the first class
    whose sym is ``ch`` (scanning from index 1), MAXMCLASSES when none
    matches."""
    from .monst_defs import DEFCHARS

    for idx in range(1, MAXMCLASSES):
        if DEFCHARS.get(MonsterClass(idx)) == ch:
            return idx
    return MAXMCLASSES


def name_to_monclass(in_str: str, mndx_p: int = NON_PM) -> Tuple[int, int]:
    """C: mondata.c#name_to_monclass (1090-1176) -- the monster class a
    user-supplied string names, plus an optional specific monster.

    Returns ``(mclass, mndx)``: ``mclass`` is the S_* class index (0 =
    no match, MAXMCLASSES the `I`-special case below), ``mndx`` is the
    specific monster a `mndx_p` answer carried (NON_PM when none).

    The walk is C's: empty -> 0; single character -> `def_char_to_monclass`
    with the `]` -> mimic, `~` -> worm + PM_LONG_WORM, and `I` ->
    S_invisible adjustments; multi-character -> "long" alone rejected,
    `makesingular`, the falsematch / truematch tables, then the
    `def_monsyms[].explain` word-boundary scan, then the `name_to_mon`
    species fallback (which answers the class of the species).
    """
    from .hacklib_inflection import makesingular
    from .monst_defs import PM_LONG_WORM

    if not in_str:
        return 0, NON_PM
    if len(in_str) == 1:
        idx = def_char_to_monclass(in_str)
        if idx == S_MIMIC_DEF:
            return S_MIMIC, NON_PM
        if idx == S_WORM_TAIL:
            return S_WORM, PM_LONG_WORM
        if idx == MAXMCLASSES:
            return (S_INVISIBLE if in_str == "I" else 0), NON_PM
        return idx, NON_PM
    if in_str.lower() == "long":
        return 0, NON_PM
    singular = makesingular(in_str)
    falsematch = ("an", "the", "or", "other", "or other")
    if singular.lower() in falsematch:
        return 0, NON_PM
    # C's truematch[] (mondata.c 1105-1118): positive pm_val => a specific
    # monster (mndx carried), negative => a class only.
    truematch = (
        ("long worm", PM_LONG_WORM),
        ("demon", -S_DEMON),
        ("devil", -S_DEMON),
        ("bug", -S_XAN),
        ("fish", -S_EEL),
    )
    for name, pm_val in truematch:
        if singular.lower() == name:
            if pm_val < 0:
                return -pm_val, NON_PM
            row = MONS[pm_val]
            return (row.mlet if row is not None else 0), pm_val
    lowered = singular.lower()
    for idx in range(1, MAXMCLASSES):
        explain = MONSYMS_EXPLAIN.get(MonsterClass(idx))
        if not explain:
            continue
        start = explain.lower().find(lowered)
        while start != -1:
            end = start + len(lowered)
            if (start == 0 or explain[start - 1] == " ") and (
                end == len(explain) or explain[end] == " "
            ):
                return idx, NON_PM
            start = explain.lower().find(lowered, start + 1)
    mndx = name_to_mon(singular, NON_PM)[0]
    if mndx != NON_PM:
        row = MONS[mndx]
        if row is not None:
            return row.mlet, mndx
    return 0, NON_PM


__all__ = [
    "name_to_mon",
    "name_to_monclass",
    "def_char_to_monclass",
    "name_to_monplus",
    "name_to_mon_details",
    "title_to_mon",
    "MonVitals",
    "MonState",
    "mons",
    "set_mon_data",
    "attacktype_fordmg",
    "attacktype",
    "dmgtype_fromattack",
    "dmgtype",
    "noattacks",
    "ranged_attk",
    "sticks",
    "is_armed",
    "can_breathe",
    "could_twoweap",
    "verysmall",
    "bigmonst",
    "pm_resistance",
    "resists_fire",
    "resists_cold",
    "resists_sleep",
    "resists_disint",
    "resists_elec",
    "resists_poison",
    "resists_acid",
    "resists_ston",
    "resists_magm",
    "is_flyer",
    "is_floater",
    "is_clinger",
    "grounded",
    "is_swimmer",
    "breathless",
    "amphibious",
    "cant_drown",
    "passes_walls",
    "amorphous",
    "noncorporeal",
    "tunnels",
    "needspick",
    "hides_under",
    "is_hider",
    "ceiling_hider",
    "haseyes",
    "eyecount",
    "nohands",
    "nolimbs",
    "notake",
    "has_head",
    "has_horns",
    "is_whirly",
    "flaming",
    "is_silent",
    "unsolid",
    "mindless",
    "humanoid",
    "is_animal",
    "slithy",
    "is_wooden",
    "thick_skinned",
    "hug_throttles",
    "digests",
    "enfolds",
    "slimeproof",
    "lays_eggs",
    "eggs_in_water",
    "regenerates",
    "perceives",
    "can_teleport",
    "control_teleport",
    "telepathic",
    "acidic",
    "poisonous",
    "carnivorous",
    "herbivorous",
    "metallivorous",
    "polyok",
    "is_shapeshifter",
    "is_undead",
    "is_were",
    "is_elf",
    "is_dwarf",
    "is_gnome",
    "is_orc",
    "is_human",
    "is_bat",
    "is_bird",
    "is_giant",
    "is_domestic",
    "is_demon",
    "is_mercenary",
    "is_male",
    "is_female",
    "is_neuter",
    "is_wanderer",
    "always_hostile",
    "always_peaceful",
    "extra_nasty",
    "strongmonst",
    "cantwield",
    "sliparm",
    "breakarm",
    "cantweararm",
    "throws_rocks",
    "type_is_pname",
    "is_lord",
    "is_prince",
    "is_ndemon",
    "is_dlord",
    "is_dprince",
    "is_minion",
    "likes_gold",
    "likes_gems",
    "likes_objs",
    "likes_magic",
    "webmaker",
    "is_unicorn",
    "is_longworm",
    "is_covetous",
    "infravision",
    "infravisible",
    "is_displacer",
    "is_mplayer",
    "is_watch",
    "is_rider",
    "same_race",
    "is_placeholder",
    "is_reviver",
    "unique_corpstat",
    "emits_light",
    "pm_invisible",
    "likes_lava",
    "likes_fire",
    "touch_petrifies",
    "flesh_petrifies",
    "passes_rocks",
    "is_mind_flayer",
    "is_vampire",
    "hates_light",
    "weirdnonliving",
    "nonliving",
    "completelyburns",
    "on_fire",
    "completelyrots",
    "completelyrusts",
    "vegan",
    "vegetarian",
    "corpse_eater",
    "cantvomit",
    "num_horns",
    "hates_silver",
    "hates_blessings",
    "passes_bars",
    "olfaction",
    "zombie_maker",
    "zombie_form",
    "undead_to_corpse",
    "genus",
    "pm_to_cham",
    "M_SEEN_NOTHING",
    "M_SEEN_MAGR",
    "M_SEEN_FIRE",
    "M_SEEN_COLD",
    "M_SEEN_SLEEP",
    "M_SEEN_DISINT",
    "M_SEEN_ELEC",
    "M_SEEN_POISON",
    "M_SEEN_ACID",
    "M_SEEN_REFL",
    "cvt_adtyp_to_mseenres",
    "cvt_prop_to_mseenres",
    "m_seenres",
    "m_setseenres",
    "m_clearseenres",
    "monstseesu",
    "monstunseesu",
    "NO_TRAP",
    "ALL_TRAPS",
    "mon_knows_traps",
    "mon_learns_traps",
    "get_atkdam_type",
    "poly_when_stoned",
    "msummon_environ",
]


# C: msummon_environ (mondata.c 1449-1495) -- the "cloud of <what>" a
# summoned creature is announced in.  The table is keyed by the mons[]
# index the function resolves (any 'A'-class reads as PM_ANGEL, any
# 'y'-class as PM_YELLOW_LIGHT); the value is (what, cloud).
_MSUMMON_ENVIRON = {
    _pm("Angel"): ("light", "flash"),
    _pm("yellow light"): ("light", "flash"),
    _pm("water demon"): ("vapor", "cloud"),
    _pm("air elemental"): ("vapor", "cloud"),
    _pm("water elemental"): ("vapor", "cloud"),
    _pm("fog cloud"): ("vapor", "cloud"),
    _pm("ice vortex"): ("vapor", "cloud"),
    _pm("freezing sphere"): ("vapor", "cloud"),
    _pm("steam vortex"): ("steam", "cloud"),
    _pm("energy vortex"): ("sparks", "shower"),
    _pm("shocking sphere"): ("sparks", "shower"),
    _pm("earth elemental"): ("dust", "cloud"),
    _pm("dust vortex"): ("dust", "cloud"),
    _pm("fire elemental"): ("flame", "ball"),
    _pm("fire vortex"): ("flame", "ball"),
    _pm("flaming sphere"): ("flame", "ball"),
}


def msummon_environ(mptr: PerMonst) -> "tuple[str, str]":
    """C: msummon_environ (mondata.c 1449-1495) -- what a summoned
    creature appears in: returns (what, cloud), C's return value plus
    the string the out-pointer carries ("cloud" is the default)."""
    mndx = (
        _pm("Angel")
        if mptr.mlet == S_ANGEL
        else _pm("yellow light") if mptr.mlet == S_LIGHT else monsndx(mptr)
    )
    return _MSUMMON_ENVIRON.get(mndx, ("smoke", "cloud"))
