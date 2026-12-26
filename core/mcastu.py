"""C: src/mcastu.c -- the monster spellcasting system (Wave 198).

``mcastu.c`` is the source group 8 ("Ranged & spellcasting") file the
port did not have: the monster-wizard / monster-cleric spells a
spellcasting monster (an ``AT_MAGC`` attack, ``AD_SPEL`` / ``AD_CLRC``
damage type) casts at the hero.  The C file's 26 functions:

  cursetxt                62-85     the "points at you, then curses" line
  choose_monster_spell    88-123    the spell-list pick
  castmu                 129-305    the entry point (mhitu.c 926-931)
  m_cure_self            307-318
  touch_of_death         322-354
  death_inflicted_by     357-382
  mcast_death_touch      388-408
  mcast_clone_wiz        410-418
  mcast_summon_mons      420-447
  mcast_destroy_armor    449-463
  mcast_weaken_you       465-487
  mcast_disappear        489-501
  mcast_stun_you         503-520
  mcast_geyser           522-537
  mcast_fire_pillar      539-563
  mcast_lightning        565-598
  mcast_psi_bolt         600-621
  mcast_open_wounds      623-642
  mcast_insects          644-726
  mcast_blind_you        728-743
  mcast_paralyze         745-768
  mcast_confuse_you      770-790
  mcast_spell            800-897    the dispatch
  is_undirected_spell    899-905
  spell_would_be_useless 908-985
  buzzmu                 988-1012   the ranged beam spell (mhitu.c 927-928)

The tables (include/mcastu.h) are transcribed: ``MCastSpell`` is the
``enum mcast_spells`` numbering, ``MCAST_DATA`` the ``mcast_data[]``
level / flag pairs, and ``MON_CLERIC_SPELLS`` / ``MON_WIZARD_SPELLS``
the two caster lists (mcastu.c 27-36).

Two shapes to know:

- ``castmu`` / ``mcast_spell`` / ``buzzmu`` are EFFECT-YIELDING
  PRODUCERS (generators yielding ``List[Event]``) -- the
  ``mhitu.mattacku`` driver pumps them with ``rules.run_effects``.
  ``castmu`` and ``buzzmu`` RETURN C's ``sum[i]`` (``M_ATTK_HIT`` /
  ``M_ATTK_MISS``); the state C writes inline rides intents: the
  cooldown is a ``CooldownEvent``, the seen-resistance bookkeeping a
  ``SeenResEvent``, the hero's damage a ``DamageEvent`` and a status a
  ``StatusEvent``.
- the movement multiplier (C's ``gm.multi``) landed in Wave 230, so
  ``nomul(0)``'s halves ride ``core.hack.nomul_zero`` (the hero's
  sleep clears, the occupation stops, the counter zeroes) and
  ``mcast_paralyze``'s ``nomul(-dmg)`` / ``multi_reason`` / the
  default ``nomovemsg`` are the real ``World.multi`` writes:
  core.step's per-turn countdown runs the frozen turns down.  The
  ``minvis`` / ``permspeed`` / ``mspeed``
  state landed in Wave 221 (``core.worn.mon_set_minvis`` /
  ``mon_adjust_speed``), so ``mcast_disappear``, the HASTE_SELF arm
  and ``mcast_paralyze``'s ``dmg`` are live.

The message-state disjuncts of ``cursetxt`` / ``castmu`` /
``mcast_insects`` / ``mcast_summon_mons`` are LIVE, one per state:
the hero's INVISIBILITY (``core.props.hero_invis``, Wave 234) and
DISPLACEMENT (``core.props.hero_displaced``, Wave 286) through
``_invis_misdirected`` / ``_displaced_misdirected`` -- each the
state query AND the ``mtmp->mux != u.ux || mtmp->muy != u.uy``
memory test -- and the hero's disguise (``You.uundetected`` /
``is_obj_mappear(STRANGE_OBJECT)``, Wave 287) through
``_disguise_misdirected``, which has no memory test (C folds it into
the same ``else if`` as the Invis arm).  What is still deferred is
named per function (the ``SKIP:`` rows below: water / slime /
reflection / ironbars / hallucination / rogue-level, plus the
artifact / display halves of rndcurse); the ``iswiz`` arm is a named
divergence (no port monster is the Wizard).

Named divergences (the port's standing rules, not ledger rows): a
monster's hit points are ``Monster.hp`` /
``max_hp`` (C's ``mhp`` / ``mhpmax``) and its level ``Monster.m_lev``
(C's ``m_lev``); the C ``MCAST_CLONE_WIZ`` spell needs the Wizard of
Yendor (``iswiz``) which no port monster carries, so the arm is
unreachable (``spell_would_be_useless`` answers TRUE, as C does for a
non-wizard); the port has no telepathy sensing, so ``mcast_insects``'s
``seecaster`` is ``canseemon()`` / the DETECT_MONSTERS property only
(C's ``tp_sensemon()`` disjunct is dropped, the detect.py reading).
"""

from __future__ import annotations

from enum import IntEnum
from typing import TYPE_CHECKING, Generator, List, Optional, Tuple

from .events import (
    CooldownEvent,
    DamageEvent,
    Event,
    MessageEvent,
    SeenResEvent,
)
from .hack import nomul_zero
from .hacklib import is_asleep, is_blind, is_fainted, is_hallucinating, sgn
from .mhitu import M_ATTK_HIT, M_ATTK_MISS
from .mondata import (
    M_SEEN_COLD,
    M_SEEN_ELEC,
    M_SEEN_FIRE,
    M_SEEN_MAGR,
    attacktype,
    big_to_little,
    cvt_adtyp_to_mseenres,
    m_seenres,
)
from .monst import MONS, PM_NAMES
from .monst_defs import (
    AD_CLRC,
    AD_COLD,
    AD_ELEC,
    AD_FIRE,
    AD_MAGM,
    AD_SPEL,
    AT_MAGC,
    Attack,
    DmgType,
    G_GENOD,
    G_HELL,
    G_NOHELL,
    MFAST,
    S_ANGEL,
    S_DEMON,
)
from .objects_defs import Prop
from .types import DamageType

if TYPE_CHECKING:  # pragma: no cover
    from .types import Monster, World

__all__ = [
    "MCF_NONE",
    "MCF_INDIRECT",
    "MCF_SIGHT",
    "MCF_HOSTILE",
    "MCastSpell",
    "MCAST_PSI_BOLT",
    "MCAST_OPEN_WOUNDS",
    "MCAST_CURE_SELF",
    "MCAST_HASTE_SELF",
    "MCAST_CONFUSE_YOU",
    "MCAST_STUN_YOU",
    "MCAST_DISAPPEAR",
    "MCAST_PARALYZE",
    "MCAST_BLIND_YOU",
    "MCAST_WEAKEN_YOU",
    "MCAST_DESTRY_ARMR",
    "MCAST_INSECTS",
    "MCAST_CURSE_ITEMS",
    "MCAST_LIGHTNING",
    "MCAST_FIRE_PILLAR",
    "MCAST_GEYSER",
    "MCAST_AGGRAVATION",
    "MCAST_SUMMON_MONS",
    "MCAST_CLONE_WIZ",
    "MCAST_DEATH_TOUCH",
    "MCAST_DATA",
    "MON_CLERIC_SPELLS",
    "MON_WIZARD_SPELLS",
    "is_undirected_spell",
    "spell_would_be_useless",
    "choose_monster_spell",
    "cursetxt",
    "castmu",
    "mcast_spell",
    "buzzmu",
    "NASTIES",
    "MAXNASTIES",
    "pick_nasty",
    "nasty",
    "has_aggravatables",
    "aggravate",
    "rndcurse",
]


# ------------------------------------------------------------
# C: include/mcastu.h -- the spell table
# ------------------------------------------------------------

MCF_NONE = 0x0000
MCF_INDIRECT = 0x0001  # untargeted / indirect spell
MCF_SIGHT = 0x0002  # the monster needs to see the hero
MCF_HOSTILE = 0x0004  # cast by hostile monsters only


class MCastSpell(IntEnum):
    """C: include/mcastu.h ``enum mcast_spells`` -- the spell numbering.

    The order IS the C ``mcast_data[]`` index order (mcastu.c 20-22
    includes the same header for both), so ``MCAST_DATA[spellnum]`` is
    C's ``mcast_data[spellnum]``.
    """

    PSI_BOLT = 0
    OPEN_WOUNDS = 1
    CURE_SELF = 2
    HASTE_SELF = 3
    CONFUSE_YOU = 4
    STUN_YOU = 5
    DISAPPEAR = 6
    PARALYZE = 7
    BLIND_YOU = 8
    WEAKEN_YOU = 9
    DESTRY_ARMR = 10
    INSECTS = 11
    CURSE_ITEMS = 12
    LIGHTNING = 13
    FIRE_PILLAR = 14
    GEYSER = 15
    AGGRAVATION = 16
    SUMMON_MONS = 17
    CLONE_WIZ = 18
    DEATH_TOUCH = 19


# the C-style aliases the transcribed code reads by name
MCAST_PSI_BOLT = MCastSpell.PSI_BOLT
MCAST_OPEN_WOUNDS = MCastSpell.OPEN_WOUNDS
MCAST_CURE_SELF = MCastSpell.CURE_SELF
MCAST_HASTE_SELF = MCastSpell.HASTE_SELF
MCAST_CONFUSE_YOU = MCastSpell.CONFUSE_YOU
MCAST_STUN_YOU = MCastSpell.STUN_YOU
MCAST_DISAPPEAR = MCastSpell.DISAPPEAR
MCAST_PARALYZE = MCastSpell.PARALYZE
MCAST_BLIND_YOU = MCastSpell.BLIND_YOU
MCAST_WEAKEN_YOU = MCastSpell.WEAKEN_YOU
MCAST_DESTRY_ARMR = MCastSpell.DESTRY_ARMR
MCAST_INSECTS = MCastSpell.INSECTS
MCAST_CURSE_ITEMS = MCastSpell.CURSE_ITEMS
MCAST_LIGHTNING = MCastSpell.LIGHTNING
MCAST_FIRE_PILLAR = MCastSpell.FIRE_PILLAR
MCAST_GEYSER = MCastSpell.GEYSER
MCAST_AGGRAVATION = MCastSpell.AGGRAVATION
MCAST_SUMMON_MONS = MCastSpell.SUMMON_MONS
MCAST_CLONE_WIZ = MCastSpell.CLONE_WIZ
MCAST_DEATH_TOUCH = MCastSpell.DEATH_TOUCH

# C: mcastu.c 20-22 -- the mcast_data[] table (level, flags) in the
# enum order of include/mcastu.h 18-37
MCAST_DATA: Tuple[Tuple[int, int], ...] = (
    (0, MCF_HOSTILE | MCF_SIGHT),  # PSI_BOLT
    (0, MCF_HOSTILE | MCF_SIGHT),  # OPEN_WOUNDS
    (1, MCF_INDIRECT),  # CURE_SELF
    (2, MCF_INDIRECT),  # HASTE_SELF
    (2, MCF_HOSTILE | MCF_SIGHT),  # CONFUSE_YOU
    (3, MCF_HOSTILE | MCF_SIGHT),  # STUN_YOU
    (4, MCF_INDIRECT),  # DISAPPEAR
    (4, MCF_HOSTILE | MCF_SIGHT),  # PARALYZE
    (6, MCF_HOSTILE | MCF_SIGHT),  # BLIND_YOU
    (6, MCF_HOSTILE | MCF_SIGHT),  # WEAKEN_YOU
    (8, MCF_HOSTILE | MCF_SIGHT),  # DESTRY_ARMR
    (8, MCF_HOSTILE | MCF_INDIRECT | MCF_SIGHT),  # INSECTS
    (10, MCF_HOSTILE | MCF_SIGHT),  # CURSE_ITEMS
    (11, MCF_HOSTILE | MCF_SIGHT),  # LIGHTNING
    (12, MCF_HOSTILE | MCF_SIGHT),  # FIRE_PILLAR
    (13, MCF_HOSTILE | MCF_SIGHT),  # GEYSER
    (13, MCF_INDIRECT | MCF_HOSTILE | MCF_SIGHT),  # AGGRAVATION
    (15, MCF_HOSTILE | MCF_INDIRECT | MCF_SIGHT),  # SUMMON_MONS
    (18, MCF_HOSTILE | MCF_INDIRECT | MCF_SIGHT),  # CLONE_WIZ
    (20, MCF_HOSTILE | MCF_SIGHT),  # DEATH_TOUCH
)

# C: mcastu.c 27-31 -- the cleric list (ascending level order)
MON_CLERIC_SPELLS: Tuple[int, ...] = (
    MCAST_OPEN_WOUNDS,
    MCAST_CURE_SELF,
    MCAST_CONFUSE_YOU,
    MCAST_PARALYZE,
    MCAST_BLIND_YOU,
    MCAST_INSECTS,
    MCAST_CURSE_ITEMS,
    MCAST_LIGHTNING,
    MCAST_FIRE_PILLAR,
    MCAST_GEYSER,
)

# C: mcastu.c 32-36 -- the wizard list
MON_WIZARD_SPELLS: Tuple[int, ...] = (
    MCAST_PSI_BOLT,
    MCAST_CURE_SELF,
    MCAST_HASTE_SELF,
    MCAST_STUN_YOU,
    MCAST_DISAPPEAR,
    MCAST_WEAKEN_YOU,
    MCAST_DESTRY_ARMR,
    MCAST_CURSE_ITEMS,
    MCAST_AGGRAVATION,
    MCAST_SUMMON_MONS,
    MCAST_CLONE_WIZ,
    MCAST_DEATH_TOUCH,
)


# ------------------------------------------------------------
# Small helpers (the RNG adapters + the name / property queries)
# ------------------------------------------------------------


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1 (the port's 0-based convention)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return _rn2(rng, n) + 1


def _dice(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


def _monnam(mon: "Monster") -> str:
    """C: Monnam(m) -- "the <name>" for a wild monster (the mhitm
    precedent; the port has no per-monster knowledge state)."""
    if mon.is_hero:
        return "you"
    return f"the {mon.name}"


def _hero_has(world: "World", prop: Prop) -> bool:
    """C: the hero's ``hasprop()`` (the u.uprops[] query half)."""
    from .props import has_property

    return has_property(world, world.hero, prop)


def _invis_misdirected(world: "World", mon: "Monster") -> bool:
    """C: the Invis disjunct of cursetxt (mcastu.c 70-71) and castmu
    (mcastu.c 220-221) --

        Invis && !perceives(mtmp->data) && (mtmp->mux != u.ux || mtmp->muy != u.uy)

    an INVISIBLE hero (core.props.hero_invis) this monster cannot
    perceive, standing where the monster does NOT think he is (the
    mux/muy memory, Wave 233 -- set_apparxy's).  Exact equality (C's
    ``!=`` pair, one term while the memory IS the hero's square)."""  # noqa: E501
    from .mondata import perceives
    from .props import hero_invis

    if not hero_invis(world):
        return False
    if mon.mdata is not None and perceives(mon.mdata):
        return False
    return (mon.mux, mon.muy) != world.hero.pos


def _disguise_misdirected(world: "World", mon: "Monster") -> bool:
    """C: the hero-disguise disjunct of cursetxt (mcastu.c 72-73) --

        is_obj_mappear(&gy.youmonst, STRANGE_OBJECT) || u.uundetected

    a hero hiding (``You.uundetected``) or disguised as a strange
    object (``Monster.m_ap_type`` / ``mappearance`` -- the mimic-hero
    disguise dohide writes, polyself.c 1865-1868) reads as a general
    direction, regardless of the mux/muy memory (the arm is the
    second disjunct of C's ``else if`` chain, after the Invis one).
    Draw-free: no ``rn2`` in the arm."""
    from .glyph import is_obj_mappear
    from .objects_enum import ObjType
    from .types import you

    hero = world.hero
    return (
        is_obj_mappear(hero.m_ap_type, hero.mappearance, int(ObjType.STRANGE_OBJECT))
        or you(hero).uundetected
    )


def _displaced_misdirected(world: "World", mon: "Monster") -> bool:
    """C: the Displaced disjunct of cursetxt (mcastu.c 75) and castmu
    (mcastu.c 223) --

        Displaced && (mtmp->mux != u.ux || mtmp->muy != u.uy)

    a displaced hero (core.props.hero_displaced) whose remembered
    square (mux/muy) is not the hero's actual square -- the monster
    aims at the displaced image instead of the hero."""
    from .props import hero_displaced

    return hero_displaced(world) and (mon.mux, mon.muy) != world.hero.pos


def _canseemon(world: "World", mon: "Monster") -> bool:
    """C: canseemon(mon) -- the hero can see the monster.

    The port's view model is core.vision's hero-view ``can_see`` of
    the monster's square (the stand-in the monmove / mthrowu lines
    use; C's canseemon also tests the hero's blindness, which the
    port's vision walk already applies)."""
    from .vision import can_see as vision_can_see

    return vision_can_see(world, mon.pos)


def _unaware(world: "World") -> bool:
    """C: Unaware (youprop.h 399: ``multi < 0 && (unconscious() ||
    is_fainted())``) -- the hero's unconsciousness stand-in (the
    were._unaware / hunger.py reading: asleep or fainted)."""
    hero = world.hero
    return is_asleep(hero) or is_fainted(hero)


def _you_hear(world: "World", text: str) -> Optional[MessageEvent]:
    """C: pline.c#You_hear (436-452) -- the "You hear ..." prefix ladder.

    A deaf hero hears nothing (C's ``(Deaf && !Unaware) ||
    !flags.acoustics``; the port has no acoustics flag); an unaware
    hero's line is the dream form.  C's Underwater arm ("You barely
    hear ") is a named skip -- the port has no underwater state.
    """
    unaware = _unaware(world)
    if _hero_has(world, Prop.DEAF) and not unaware:
        return None
    prefix = "You dream that you hear " if unaware else "You hear "
    return MessageEvent(prefix + text)


# ------------------------------------------------------------
# The predicates (mcastu.c 899-985)
# ------------------------------------------------------------


def is_undirected_spell(spellnum: int) -> bool:
    """C: mcastu.c#is_undirected_spell (899-905) -- the MCF_INDIRECT
    flag: a spell the monster may cast without a target (cure self,
    haste self, disappear)."""
    return bool(MCAST_DATA[spellnum][1] & MCF_INDIRECT)


def spell_would_be_useless(world: "World", mon: "Monster", spellnum: int, rng) -> bool:
    """C: mcastu.c#spell_would_be_useless (908-985) -- would this spell
    be wasted on the current situation?

    C's order, draw for draw: the MCF_HOSTILE gate (a peaceful caster
    never picks a hostile spell), the MCF_SIGHT gate (the caster's
    square must be in the hero's view -- C's ``couldsee(mx, my)``),
    then the per-spell tests.  The ``rn2`` draws of the DEATH_TOUCH,
    GEYSER and AGGRAVATION arms are C's and are spent in C's order.

    """
    flags = MCAST_DATA[spellnum][1]
    if flags & MCF_HOSTILE and mon.mpeaceful:
        return True
    if flags & MCF_SIGHT:
        from .vision import can_see as vision_can_see

        # C: couldsee(mtmp->mx, mtmp->my) -- the HERO'S view of the
        # caster's square
        if not vision_can_see(world, mon.pos):
            return True

    hero = world.hero
    # C's switch (spellnum): the per-spell tests, arm for arm.
    match spellnum:
        case MCastSpell.DEATH_TOUCH:
            if (
                _hero_has(world, Prop.ANTIMAGIC) or is_hallucinating(hero)
            ) and not _rn2(rng, 2):
                return True
        case MCastSpell.GEYSER:
            if not _rn2(rng, 5):
                return True
        case MCastSpell.CLONE_WIZ:
            # C: only the Wizard may clone himself.  The port has no iswiz
            # field and no Wizard of Yendor, so the arm is unreachable (a
            # named divergence, the module docstring).
            return True
        case MCastSpell.AGGRAVATION:
            if not has_aggravatables(world, mon):
                return bool(_rn2(rng, 100))
        case MCastSpell.HASTE_SELF:
            # C 955-959: haste self when already fast (Wave 221: permspeed)
            if mon.permspeed == MFAST:
                return True
        case MCastSpell.DISAPPEAR:
            # C 960-963: invisibility when already invisible (Wave 221:
            # the minvis / invis_blkd fields landed)
            if mon.minvis or mon.invis_blkd:
                return True
            if mon.mpeaceful and not _hero_has(world, Prop.SEE_INVIS):
                return True
        case MCastSpell.CURE_SELF:
            if mon.hp == mon.max_hp:
                return True
        case MCastSpell.BLIND_YOU:
            if is_blind(hero):
                return True
    return False


def has_aggravatables(world: "World", mon: "Monster") -> bool:
    """C: wizard.c#has_aggravatables (474-491) -- is there any monster
    this caster could aggravate?

    The live half: a live monster that is waiting for the hero
    (``STRAT_WAITFORU``) or is helpless (C's ``msleeping || !mcanmove``;
    the port's frozen stand-in is the ``stuck`` counter).  C's
    ``In_W_tower`` locale tests are dead -- the port has no tower
    levels."""
    from .makemon import STRAT_WAITFORU

    for other in world.actors.values():
        if other.is_hero or not other.alive:
            continue
        if other.mstrategy & STRAT_WAITFORU or is_asleep(other) or other.stuck > 0:
            return True
    return False


def aggravate(world: "World", rng) -> None:
    """C: wizard.c#aggravate (493-511) -- wake the whole level.

    Every live monster on the hero's level (C's fmon) has its wait /
    appear-message strategy bits cleared and is woken; a monster that
    cannot move (the port's ``stuck`` stand-in for C's ``!mcanmove``)
    shakes it off on a ``!rn2(5)`` roll.

    C's ``In_W_tower()`` locale filter is dead: the port has no tower
    levels (the has_aggravatables reading).
    """
    from .makemon import STRAT_APPEARMSG, STRAT_WAITFORU

    for other in world.actors.values():
        if other.is_hero or not other.alive or other.lev != world.lev:
            continue
        other.mstrategy &= ~(STRAT_WAITFORU | STRAT_APPEARMSG)
        other.sleeping = 0
        if other.stuck > 0 and not _rn2(rng, 5):
            other.stuck = 0


# ------------------------------------------------------------
# nasty / pick_nasty -- the summon-nasties spell (wizard.c)
# ------------------------------------------------------------

# C: wizard.c 31-50 -- nasties[]: 20 neutral, 14 chaotic, 10 lawful.
# The port has PM_ anchors for only 108 of 383 rows, so each entry is
# resolved through PM_NAMES by its NEUTRAL name (the standing
# anchor-recipe lesson -- the names are copied character-for-character
# from wizard.c: "Olog-hai" and "Aleax" are capitalised in the table).
NASTIES: Tuple[int, ...] = (
    # neutral
    PM_NAMES.index("cockatrice"),
    PM_NAMES.index("ettin"),
    PM_NAMES.index("stalker"),
    PM_NAMES.index("minotaur"),
    PM_NAMES.index("owlbear"),
    PM_NAMES.index("purple worm"),
    PM_NAMES.index("xan"),
    PM_NAMES.index("umber hulk"),
    PM_NAMES.index("xorn"),
    PM_NAMES.index("zruty"),
    PM_NAMES.index("leocrotta"),
    PM_NAMES.index("baluchitherium"),
    PM_NAMES.index("carnivorous ape"),
    PM_NAMES.index("fire elemental"),
    PM_NAMES.index("jabberwock"),
    PM_NAMES.index("iron golem"),
    PM_NAMES.index("ochre jelly"),
    PM_NAMES.index("green slime"),
    PM_NAMES.index("displacer beast"),
    PM_NAMES.index("genetic engineer"),
    # chaotic
    PM_NAMES.index("black dragon"),
    PM_NAMES.index("red dragon"),
    PM_NAMES.index("arch-lich"),
    PM_NAMES.index("vampire leader"),
    PM_NAMES.index("master mind flayer"),
    PM_NAMES.index("disenchanter"),
    PM_NAMES.index("winged gargoyle"),
    PM_NAMES.index("storm giant"),
    PM_NAMES.index("Olog-hai"),
    PM_NAMES.index("elf-noble"),
    PM_NAMES.index("elven monarch"),
    PM_NAMES.index("ogre tyrant"),
    PM_NAMES.index("captain"),
    PM_NAMES.index("gremlin"),
    # lawful
    PM_NAMES.index("silver dragon"),
    PM_NAMES.index("orange dragon"),
    PM_NAMES.index("green dragon"),
    PM_NAMES.index("yellow dragon"),
    PM_NAMES.index("guardian naga"),
    PM_NAMES.index("fire giant"),
    PM_NAMES.index("Aleax"),
    PM_NAMES.index("couatl"),
    PM_NAMES.index("horned devil"),
    PM_NAMES.index("barbed devil"),
)

_PM_ARCH_LICH = PM_NAMES.index("arch-lich")
_PM_ARCHON = PM_NAMES.index("Archon")

MAXNASTIES = 10  # wizard.c 601: "more than this can be created"


def pick_nasty(world: "World", difcap: int, rng) -> int:
    """C: wizard.c#pick_nasty (537-581) -- one nasties[] entry, with
    the substitution half (genocided / too difficult / out of place ->
    ``big_to_little``, unless the substitute is itself genocided or a
    juvenile).

    The rogue-level re-roll is a named skip: the port has no rogue
    level (``Is_rogue_level`` is the standing ``rogue-level`` token's
    gate; ``monsym`` is the row's class display char -- ``defch``).

    SKIP: wizard.c 549-551 — needs rogue-level — the ``Is_rogue_level`` uppercase-symbol re-roll (no rogue level)
    """
    from .dungeon import in_hell

    res = NASTIES[_rn2(rng, len(NASTIES))]
    row = MONS[res]
    assert row is not None  # every NASTIES entry is a real PM_ row
    alt = res
    if (
        (world.mon_state.mvitals[res].mvflags & G_GENOD) != 0
        or (difcap > 0 and row.difficulty >= difcap)
        or (row.geno & (G_NOHELL if in_hell(world) else G_HELL)) != 0
    ):
        alt = big_to_little(res)
    if alt != res and (world.mon_state.mvitals[alt].mvflags & G_GENOD) == 0:
        alt_row = MONS[alt]
        assert alt_row is not None
        mnam = alt_row.pmnames[2]  # C: pmnames[NEUTRAL] (the neutral name)
        # C 572-577: only non-juveniles can become the alternate choice --
        # `strncmp(mnam, "baby ", 5)` and the `strrchr` last-word
        # `strcmp(lastspace, " hatchling")` / " pup" / " cub" ladder
        # (a name with no space passes: `!lastspace` is TRUE in C)
        if not mnam.startswith("baby ") and not mnam.endswith(
            (" hatchling", " pup", " cub")
        ):
            res = alt
    return res


def _caster_pick(world: "World", difcap: int, s_cls: int, rng) -> Optional[int]:
    """C: nasty()'s do-while pick (wizard.c 643-652) -- at most 10
    ``pick_nasty`` draws (``trylimit = 10 + 1`` with C's
    decrement-THEN-test: the 11th test is the ``goto nextj``) until one
    is not rejected as a too-difficult spellcaster or a demon<->angel
    clash.  None is C's ``goto nextj`` (the ``continue`` of the j loop).
    """
    for _ in range(10):
        makeindex = pick_nasty(world, difcap, rng)
        prow = MONS[makeindex]
        assert prow is not None  # pick_nasty answers a NASTIES index
        m_cls: int = prow.mlet
        if not (
            (difcap > 0 and prow.difficulty >= difcap and attacktype(prow, AT_MAGC))
            or (s_cls == S_DEMON and m_cls == S_ANGEL)
            or (s_cls == S_ANGEL and m_cls == S_DEMON)
        ):
            return makeindex
    return None


def nasty(
    world: "World", summoner: Optional["Monster"], rng
) -> Tuple[int, List[Event]]:
    """C: wizard.c#nasty (590-711) -- summon a crowd of nasties.

    Returns ``(count, events)``: the census delta (the count of
    monsters actually created -- group spawns make the makemon count
    inadequate) and the event list of the hell arm's ``msummon`` call
    (the port's msummon returns events, not a count).

    C's draw order, faithfully: the hell arm's ``rn2(10)`` gate, then
    ``rnd(tmp)`` outer iterations of up to 20 ``j`` iterations, each
    picking a nasty through ``pick_nasty`` (10 tries, rejecting a
    too-difficult spellcaster / a demon<->angel clash), the ``enexto``
    square, ``makemon`` (``MM_NOMSG`` when there is a summoner,
    ``NO_MM_FLAGS`` without one -- the wizgenesis caller is
    unported; nasty()'s only live caller is mcast_summon_mons), the
    substitute arm for a genocided selection, the arch-lich / Archon
    difficulty cap, and the ``mspec_used`` delay.  The loop breaks when
    the count hits MAXNASTIES or the new monster's alignment is neutral
    or matches the caster's (``sgn``).

    Divergences (named, not ledger rows): the port's ``enexto``
    answers None for "no square" (C's boolean + coord out-param), and
    the port has no ``mux`` / ``muy`` "spot the summoner thinks she is
    at" -- ``enexto`` walks from the summoner's own square.  The
    ``sleeping`` / ``mpeaceful`` / ``mtame`` trio on a direct pick is
    MASKED (makemon's own MM_ANGRY handling leaves the new monster
    hostile, awake and untamed -- the mcast_insects reading).  The
    trio / set_malign touch only the makemon RETURNED head, as in C;
    group members makemon spawns internally keep their own state.

    """
    from .dungeon import in_endgame, in_hell
    from .makemon import NO_MM_FLAGS, makemon, set_malign, unmakemon
    from .minion import monster_census, msummon
    from .place import enexto
    from .types import MmFlags

    census = monster_census(world)
    if not _rn2(rng, 10) and in_hell(world):
        # C 609: `count = msummon((struct monst *) 0)` -- ALWAYS a NULL
        # summoner (`summons like WoY`); the caster's own ladder is not
        # consulted.  Passing the caster here would select the caster's
        # minion ladder and do nothing for an ordinary AT_MAGC caster.
        events = msummon(world, None, rng)
        count = monster_census(world) - census
        return count, events

    count = 0
    mmflags = MmFlags.NOMSG if summoner is not None else NO_MM_FLAGS
    if summoner is not None and summoner.mdata is not None:
        s_cls: int = summoner.mdata.mlet
        difcap = summoner.mdata.difficulty
        castalign = sgn(summoner.mdata.maligntyp)
    else:
        s_cls = 0  # C: no summoner -> class 0, which matches no S_* gate
        difcap = 0
        castalign = 0
    tmp = world.hero_ulevel // 3 if world.hero_ulevel > 3 else 1
    for _i in range(_rnd(rng, tmp)):
        if count >= MAXNASTIES:
            break
        for _j in range(20):
            makeindex = _caster_pick(world, difcap, s_cls, rng)
            if makeindex is None:
                continue  # C's `goto nextj` -- the next j iteration
            if summoner is not None:
                bypos = enexto(
                    world, rng, world.map, world.lev, summoner.pos, MONS[makeindex]
                )
                if bypos is None:
                    continue
            else:
                bypos = world.hero.pos
            mtmp = makemon(world, rng, MONS[makeindex], bypos, mmflags)
            if mtmp is not None:
                mtmp.sleeping = 0
                mtmp.mpeaceful = False
                mtmp.mtame = 0
                set_malign(world, mtmp)
            else:
                # random monster to substitute for a genocided selection
                mtmp = makemon(world, rng, None, bypos, mmflags)
                if mtmp is not None:
                    m_cls = mtmp.mdata.mlet if mtmp.mdata is not None else 0
                    if mtmp.mdata is not None and (
                        (
                            difcap > 0
                            and mtmp.mdata.difficulty >= difcap
                            and _rn2(rng, 3 if in_endgame(world) else 7)
                            and attacktype(mtmp.mdata, AT_MAGC)
                        )
                        or (s_cls == S_DEMON and m_cls == S_ANGEL)
                        or (s_cls == S_ANGEL and m_cls == S_DEMON)
                    ):
                        unmakemon(world, mtmp, NO_MM_FLAGS)
                        mtmp = None
            if mtmp is not None:
                if mtmp.mdata is not None and (
                    mtmp.mdata.pmidx == _PM_ARCH_LICH or mtmp.mdata.pmidx == _PM_ARCHON
                ):
                    archon = MONS[_PM_ARCHON]
                    arch_lich = MONS[_PM_ARCH_LICH]
                    assert archon is not None and arch_lich is not None
                    tmp = min(archon.difficulty, arch_lich.difficulty)
                    if not difcap or difcap > tmp:
                        difcap = tmp
                mtmp.mspec_used = _rnd(rng, 4)
                count += 1
                if (
                    count >= MAXNASTIES
                    or mtmp.mdata is None
                    or mtmp.mdata.maligntyp == 0
                    or sgn(mtmp.mdata.maligntyp) == castalign
                ):
                    break
    if count:
        count = monster_census(world) - census
    return count, []


def choose_monster_spell(world: "World", mon: "Monster", adtyp: DmgType, rng) -> int:
    """C: mcastu.c#choose_monster_spell (88-123) -- pick a spell.

    The list is chosen by the attack's damage type: AD_SPEL the wizard
    list, AD_CLRC the cleric list; anything else is C's 104-105
    fallback ``MCAST_PSI_BOLT``.

    C's draws, in order: ``rn2(mtmp->m_lev)`` for the spell level; if
    that exceeds the list's top level and ``rn2(maxlev)`` is nonzero, a
    second (and third) ``rn2(maxlev)``.  The walk then takes the HIGHEST
    spell in the list whose level fits and which is not useless, else
    the list's first entry (C 116-122).

    C reaches this only with ``ml != 0`` (castmu 152's ``&& ml``), so
    the ``rn2(0)`` shape is not guarded here (as in C).
    """
    if adtyp == AD_SPEL:
        spells: Tuple[int, ...] = MON_WIZARD_SPELLS
    elif adtyp == AD_CLRC:
        spells = MON_CLERIC_SPELLS
    else:
        spells = ()
    if not spells:
        return int(MCAST_PSI_BOLT)

    maxlev = MCAST_DATA[spells[-1]][0]
    spellval = _rn2(rng, mon.m_lev)
    if spellval > maxlev and _rn2(rng, maxlev):
        spellval = _rn2(rng, maxlev)

    for i in range(len(spells) - 1, -1, -1):
        if MCAST_DATA[spells[i]][0] <= spellval and not spell_would_be_useless(
            world, mon, spells[i], rng
        ):
            return int(spells[i])
    return int(spells[0])


# ------------------------------------------------------------
# castmu -- the entry point (mcastu.c 129-305)
# ------------------------------------------------------------


def cursetxt(world: "World", mon: "Monster", undirected: bool, rng) -> List[Event]:
    """C: mcastu.c#cursetxt (62-85) -- the frustrated caster's line.

    The hero sees the caster: "<Monnam> points at you, then curses."
    (the undirected arm: "all around, then curses").  Otherwise C
    sometimes murmurs a curse the hero only hears (``!Deaf``), on the
    ``!(svm.moves % 4) || !rn2(4)`` gate -- the ``rn2(4)`` is spent
    only when the moves test fails (C's short-circuit).

    The hero-disguise disjunct (C 72-73) is live (Wave 287): a hiding
    hero (``You.uundetected``) or a strange-object disguise reads
    "and curses in your general direction" whatever the mux/muy
    memory says.
    """
    hero = world.hero
    if _canseemon(world, mon):
        if undirected:
            point_msg = "all around, then curses"
        elif _invis_misdirected(world, mon) or _disguise_misdirected(world, mon):
            # C 70-71 + 74: an invisible hero the monster cannot see,
            # standing away from the mux/muy memory it aims at
            point_msg = "and curses in your general direction"
        elif _displaced_misdirected(world, mon):
            # C 75-76: a displaced hero the monster aims at its image
            point_msg = "and curses at your displaced image"
        else:
            point_msg = "at you, then curses"
        return [MessageEvent(f"{_monnam(mon)} points {point_msg}.")]
    if not world.turn % 4 or not _rn2(rng, 4):
        if not _hero_has(world, Prop.DEAF):
            return [MessageEvent("You hear a mumbled curse.")]
    _ = hero
    return []


def castmu(
    world: "World",
    mon: "Monster",
    mattk: Attack,
    thinks_it_foundyou: bool,
    foundyou: bool,
    rng,
) -> Generator[List[Event], List[Event], int]:
    """C: mcastu.c#castmu (129-305) -- a monster casts a spell at the
    hero.  Returns C's ``sum[i]``: ``M_ATTK_HIT`` / ``M_ATTK_MISS``.

    The three C cases (comment 140-151): the monster is attacking the
    hero (search for a useful spell); it thinks it is (same, but a
    directed spell then fails with cursetxt); it is not trying to
    attack (one pick, undirected only).

    C's draw order, faithfully: the choose loop's ``choose_monster_spell``
    draws (up to 40 tries, the ``--cnt > 0 &&`` pre-decrement in the
    condition), the ``m_seenres`` short-circuit (no draw), the cooldown
    write (``mspec_used = 10 - m_lev`` / 2 -- a ``CooldownEvent``), the
    "at thin air" arm, the fumble ``rn2(ml * 10)`` against 20 (100 when
    confused), the damage dice ``d(m_lev/2 + damn, damd)`` or
    ``d(m_lev/2 + 1, 6)``, the ``Half_spell_damage`` halving, then the
    damage-type switch.

    SKIP: mcastu.c 202-203 — needs water — the ``is_waterwall`` "empty water" arm (no water-wall terrain)
    SKIP: mcastu.c 263 — needs slime — ``burn_away_slime()`` of the AD_FIRE arm (the port has no slimed state; timeout.c 448-453 is a no-op here)
    SKIP: mcastu.c 280 — needs water — ``mon_spell_hits_spot(mtmp, AD_COLD, ...)``'s ``zap_over_floor`` terrain half (the water / lava freeze is the ``water`` row in zap_over_floor)
    SKIP: mcastu.c 294 — needs water — ``mon_spell_hits_spot(mtmp, AD_MAGM, ...)``'s ``zap_over_floor`` terrain half (the engraving wipe is ported, Wave 222)
    """
    ml = mon.m_lev
    spellnum = 0
    if mattk.adtyp in (AD_SPEL, AD_CLRC) and ml:
        cnt = 40
        while True:
            spellnum = choose_monster_spell(world, mon, mattk.adtyp, rng)
            # not trying to attack?  don't allow directed spells
            if not thinks_it_foundyou:
                if not is_undirected_spell(spellnum) or spell_would_be_useless(
                    world, mon, spellnum, rng
                ):
                    return M_ATTK_MISS
                break
            cnt -= 1
            if not (cnt > 0 and spell_would_be_useless(world, mon, spellnum, rng)):
                break
        if cnt == 0:
            return M_ATTK_MISS

    # monster unable to cast spells?
    if (
        mon.mcan
        or mon.mspec_used
        or not ml
        or m_seenres(mon, cvt_adtyp_to_mseenres(mattk.adtyp))
    ):
        yield cursetxt(world, mon, is_undirected_spell(spellnum), rng)
        return M_ATTK_MISS

    if mattk.adtyp in (AD_SPEL, AD_CLRC):
        # C 185: mtmp->mspec_used = (m_lev < 8) ? (10 - m_lev) : 2
        cooldown = (10 - ml) if ml < 8 else 2
        yield [CooldownEvent(target=mon.id, turns=cooldown)]

    # a directed spell at the wrong place
    if not foundyou and thinks_it_foundyou and not is_undirected_spell(spellnum):
        yield [
            MessageEvent(
                "%s casts a spell at thin air!"
                % (_monnam(mon) if _canseemon(world, mon) else "Something")
            )
        ]
        return M_ATTK_MISS

    # C 207: nomul(0) -- the hero's sleep clears and any occupation
    # stops (core.hack.nomul_zero, the one home; the gm.multi half has
    # no port state)
    yield nomul_zero(world)
    if _rn2(rng, ml * 10) < (100 if mon.confused else 20):
        # the fumbled attack (C 208-215)
        if _canseemon(world, mon):
            yield [MessageEvent(f"The air crackles around {_monnam(mon)}.")]
        return M_ATTK_MISS

    if _canseemon(world, mon) or not is_undirected_spell(spellnum):
        if is_undirected_spell(spellnum):
            suffix = ""
        elif _invis_misdirected(world, mon):
            # C 220-222: the invisible hero is not where the caster aims
            suffix = " at a spot near you"
        elif _displaced_misdirected(world, mon):
            # C 223-224: the displaced hero is not where the caster aims
            suffix = " at your displaced image"
        else:
            suffix = " at you"
        yield [
            MessageEvent(
                "%s casts a spell%s!"
                % (
                    _monnam(mon) if _canseemon(world, mon) else "Something",
                    suffix,
                )
            )
        ]

    # the damage dice (C 232-245)
    if not foundyou:
        dmg = 0
        if mattk.adtyp not in (AD_SPEL, AD_CLRC):
            # C's impossible() arm -- only a spell may be cast without
            # the target
            return M_ATTK_MISS
    elif mattk.damd:
        dmg = _dice(rng, (ml // 2) + mattk.damn, mattk.damd)
    else:
        dmg = _dice(rng, (ml // 2) + 1, 6)
    if _hero_has(world, Prop.HALF_SPDAM):
        dmg = (dmg + 1) // 2

    # C's switch (mattk->adtyp), mcastu.c 248-300.
    match mattk.adtyp:
        case DmgType.FIRE:
            yield [MessageEvent("You're enveloped in flames.")]
            if _hero_has(world, Prop.FIRE_RES):
                yield [MessageEvent("But you resist the effects.")]
                yield [SeenResEvent(mask=M_SEEN_FIRE, learn=True)]
                dmg = 0
            else:
                yield [SeenResEvent(mask=M_SEEN_FIRE, learn=False)]
            # C 263-265: burn_away_slime() (no slimed state in the port,
            # the docstring row) then mon_spell_hits_spot at the hero's
            # square -- the engraving / terrain half (Wave 222)
            yield from _mon_spell_hits_spot(world, mattk.adtyp, rng)
        case DmgType.COLD:
            yield [MessageEvent("You're covered in frost.")]
            if _hero_has(world, Prop.COLD_RES):
                yield [MessageEvent("But you resist the effects.")]
                yield [SeenResEvent(mask=M_SEEN_COLD, learn=True)]
                dmg = 0
            else:
                yield [SeenResEvent(mask=M_SEEN_COLD, learn=False)]
            # C 280: mon_spell_hits_spot at the hero's square (Wave 222)
            yield from _mon_spell_hits_spot(world, mattk.adtyp, rng)
        case DmgType.MAGM:
            yield [MessageEvent("You are hit by a shower of missiles!")]
            if _hero_has(world, Prop.ANTIMAGIC):
                yield [MessageEvent("The missiles bounce off!")]
                yield [SeenResEvent(mask=M_SEEN_MAGR, learn=True)]
                dmg = 0
            else:
                dmg = _dice(rng, ml // 2 + 1, 6)
                yield [SeenResEvent(mask=M_SEEN_MAGR, learn=False)]
            # C 294: mon_spell_hits_spot at the hero's square (Wave 222)
            yield from _mon_spell_hits_spot(world, mattk.adtyp, rng)
        case DmgType.SPEL | DmgType.CLRC:
            yield from mcast_spell(world, mon, dmg, spellnum, rng)
            dmg = 0
    if dmg:
        yield [_hero_damage(world, mon, dmg, mattk.adtyp)]
    return M_ATTK_HIT


def _mon_spell_hits_spot(world: "World", adtyp, rng):
    """C: ``mon_spell_hits_spot(mtmp, adtyp, u.ux, u.uy)`` (zap.c
    5514-5547) -- the hero-square tail of the AD_FIRE / AD_COLD /
    AD_MAGM arms (mcastu.c 265 / 280 / 294 and the fire pillar's
    561 / lightning's 594).  The port's home is
    ``zap.mon_spell_hits_spot`` (the engraving wipe + the
    ``zap_over_floor`` call); this thin wrapper passes the hero's
    square and forwards the generator.  The ``zap_over_floor`` call
    is a no-op on a plain floor square today, so the only observable
    half is the engraving wipe -- the pins live in test_zap.py."""
    from .zap import mon_spell_hits_spot

    yield from mon_spell_hits_spot(world, world.hero.pos, adtyp, rng)


_AD_DAMAGE_TYPE = {
    AD_MAGM: DamageType.MAGIC_MISSILE,
    AD_FIRE: DamageType.FIRE,
    AD_COLD: DamageType.COLD,
}


def _hero_damage(world: "World", mon: "Monster", dmg: int, adtyp) -> DamageEvent:
    """C: mdamageu(mtmp, dmg) -- the hero's raw spell damage (the
    DamageEvent intent; mhitu.adtyp_to_damage's table is the type for
    the spell-damage arms)."""
    from .mhitu import adtyp_to_damage

    return DamageEvent(
        target=world.hero.id,
        amount=dmg,
        damage_type=_AD_DAMAGE_TYPE.get(adtyp, adtyp_to_damage(adtyp)),
        source=mon.id,
    )


# ------------------------------------------------------------
# mcast_spell + the per-spell bodies (mcastu.c 307-897)
# ------------------------------------------------------------


def mcast_spell(
    world: "World", mon: "Monster", dmg: int, spellnum: int, rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_spell (800-897) -- cast one wizard / cleric
    spell.  C's dispatch switch, arm for arm; the spells whose
    machinery is not in the tree are the SKIP rows below (C's
    ``dmg = 0`` arms yield nothing here).

    """
    if dmg < 0:
        # C: impossible() arm
        return
    if dmg == 0 and not is_undirected_spell(spellnum):
        # C: impossible() arm -- a directed spell needs a target
        return

    # C's dispatch switch (mcastu.c 800-897), arm for arm.
    match spellnum:
        case MCastSpell.DEATH_TOUCH:
            yield from _mcast_death_touch(world, mon, rng)
            dmg = 0
        case MCastSpell.CLONE_WIZ:
            dmg = 0
        case MCastSpell.SUMMON_MONS:
            yield from _mcast_summon_mons(world, mon, rng)
            dmg = 0
        case MCastSpell.AGGRAVATION:
            yield [MessageEvent("You feel that monsters are aware of your presence.")]
            aggravate(world, rng)
            dmg = 0
        case MCastSpell.CURSE_ITEMS:
            yield [MessageEvent("You feel as if you need some help.")]
            yield rndcurse(world, rng)
            dmg = 0
        case MCastSpell.DESTRY_ARMR:
            yield from _mcast_destroy_armor(world, rng)
            dmg = 0
        case MCastSpell.WEAKEN_YOU:
            yield from _mcast_weaken_you(world, mon, rng)
            dmg = 0
        case MCastSpell.DISAPPEAR:
            yield from _mcast_disappear(world, mon)
            dmg = 0
        case MCastSpell.STUN_YOU:
            yield from _mcast_stun_you(world, mon, dmg, rng)
            dmg = 0
        case MCastSpell.HASTE_SELF:
            yield _mcast_haste_self(world, mon)
            dmg = 0
        case MCastSpell.CURE_SELF:
            dmg, events = _m_cure_self(world, mon, dmg, rng)
            yield events
        case MCastSpell.PSI_BOLT:
            dmg, events = _mcast_psi_bolt(world, dmg)
            yield events
        case MCastSpell.GEYSER:
            dmg, events = _mcast_geyser(world, dmg, rng)
            yield events
        case MCastSpell.FIRE_PILLAR:
            dmg = yield from _mcast_fire_pillar(world, dmg, rng)
        case MCastSpell.LIGHTNING:
            dmg = yield from _mcast_lightning(world, dmg, rng)
        case MCastSpell.INSECTS:
            yield from _mcast_insects(world, mon, rng)
            dmg = 0
        case MCastSpell.BLIND_YOU:
            yield from _mcast_blind_you(world, rng)
            dmg = 0
        case MCastSpell.PARALYZE:
            dmg = yield from _mcast_paralyze(world, mon)
        case MCastSpell.CONFUSE_YOU:
            yield from _mcast_confuse_you(world, mon, rng)
            dmg = 0
        case MCastSpell.OPEN_WOUNDS:
            dmg, events = _mcast_open_wounds(world, dmg)
            yield events
        case _:
            # C 889-892: impossible() arm
            dmg = 0

    if dmg:
        yield [_hero_damage(world, mon, dmg, None)]


def _m_cure_self(world: "World", mon: "Monster", dmg: int, rng):
    """C: mcastu.c#m_cure_self (307-318) -- heal the caster 3d6.

    Returns ``(dmg, events)``: ``dmg`` is zeroed when the heal happened
    (C sets ``dmg = 0``); an undamaged caster leaves it alone."""
    events: List[Event] = []
    if mon.hp < mon.max_hp:
        if _canseemon(world, mon):
            events.append(MessageEvent(f"{_monnam(mon)} looks better."))
        amount = _dice(rng, 3, 6)
        from .rules import heal

        events += heal(world, mon.id, amount, message=False)
        dmg = 0
    return dmg, events


def _mcast_psi_bolt(world: "World", dmg: int):
    """C: mcastu.c#mcast_psi_bolt (600-621) -- the mental blast."""
    events: List[Event] = []
    if _hero_has(world, Prop.ANTIMAGIC):
        events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=True))
        dmg = (dmg + 1) // 2
    else:
        events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=False))
    if dmg <= 5:
        events.append(MessageEvent("You get a slight headache."))
    elif dmg <= 10:
        events.append(MessageEvent("Your brain is on fire!"))
    elif dmg <= 20:
        events.append(MessageEvent("Your head suddenly aches painfully!"))
    else:
        events.append(MessageEvent("Your head suddenly aches very painfully!"))
    return dmg, events


def _mcast_open_wounds(world: "World", dmg: int):
    """C: mcastu.c#mcast_open_wounds (623-642)."""
    events: List[Event] = []
    if _hero_has(world, Prop.ANTIMAGIC):
        events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=True))
        dmg = (dmg + 1) // 2
    else:
        events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=False))
    if dmg <= 5:
        events.append(MessageEvent("Your skin itches badly for a moment."))
    elif dmg <= 10:
        events.append(MessageEvent("Wounds appear on your body!"))
    elif dmg <= 20:
        events.append(MessageEvent("Severe wounds appear on your body!"))
    else:
        events.append(MessageEvent("Your body is covered with painful wounds!"))
    return dmg, events


def _mcast_geyser(world: "World", dmg: int, rng):
    """C: mcastu.c#mcast_geyser (522-537) -- the geyser: 8d6 physical
    (C's own comment: force, not heat; Half_physical_damage halves it)."""
    events: List[Event] = [MessageEvent("A sudden geyser slams into you from nowhere!")]
    dmg = _dice(rng, 8, 6)
    if _hero_has(world, Prop.HALF_PHDAM):
        dmg = (dmg + 1) // 2
    return dmg, events


def _mcast_fire_pillar(
    world: "World", dmg: int, rng
) -> Generator[List[Event], List[Event], int]:
    """C: mcastu.c#mcast_fire_pillar (539-563) -- the pillar of fire.

    An EFFECT-YIELDING PRODUCER (Wave 222): the C order is the
    pillar line, ``d(8, 6)``, the fire-resistance gate, the
    ``Half_spell_damage`` halving, ``burn_away_slime()``,
    ``burnarmor``, ``destroy_items`` + ``ignite_items``, then
    ``mon_spell_hits_spot`` at the hero's square.  The first three
    halves and the ``mon_spell_hits_spot`` (via
    ``_mon_spell_hits_spot``) are live; ``destroy_items`` /
    ``ignite_items`` (the hero's pack burn, ``core.destroy``,
    Wave 223) run after ``burnarmor`` in C's order (557-561).
    ``burn_away_slime`` stays a ``slime`` row (no slimed state).
    Returns C's ``dmg`` (the generator RETURN, as ``_mcast_paralyze``).

    SKIP: mcastu.c 555 — needs slime — ``burn_away_slime()`` (the port has no slimed state; timeout.c 448-453 is a no-op here)
    """
    from .destroy import destroy_items, ignite_items
    from .worn import burnarmor

    yield [MessageEvent("A pillar of fire strikes all around you!")]
    orig_dmg = dmg = _dice(rng, 8, 6)
    if _hero_has(world, Prop.FIRE_RES):
        yield [SeenResEvent(mask=M_SEEN_FIRE, learn=True)]
        dmg = 0
    else:
        yield [SeenResEvent(mask=M_SEEN_FIRE, learn=False)]
    if _hero_has(world, Prop.HALF_SPDAM):
        dmg = (dmg + 1) // 2
    _burn_events, _burn_hit = burnarmor(world, world.hero, rng)
    yield _burn_events
    yield from destroy_items(world, world.hero, AD_FIRE, orig_dmg, rng)
    ignite_items(world, world.hero, rng)
    yield from _mon_spell_hits_spot(world, AD_FIRE, rng)
    return dmg


def _mcast_lightning(
    world: "World", dmg: int, rng
) -> Generator[List[Event], List[Event], int]:
    """C: mcastu.c#mcast_lightning (565-598) -- the bolt from above.

    An EFFECT-YIELDING PRODUCER (Wave 222): the bolt line,
    ``d(8, 6)``, the shock-resistance gate, the ``Half_spell_damage``
    halving, then ``destroy_items(AD_ELEC, orig_dmg)``,
    ``mon_spell_hits_spot`` at the hero's square and
    ``flashburn(rnd(100), TRUE)``.  The resistance / halving halves,
    the ``mon_spell_hits_spot`` and the ``flashburn`` (via
    ``zap.flashburn``, the ``rnd(100)`` draw is the port's
    ``_rnd(rng, 100)``) are live; ``destroy_items`` (the pack burn,
    ``core.destroy``, Wave 223) runs before the spot call in C's
    order (589); the ``ureflects`` reflection arm stays a named
    skip.  Returns C's ``dmg`` (the generator RETURN, as
    ``_mcast_paralyze``).

    SKIP: mcastu.c 573-581 — needs reflection — ``ureflects`` / the reflection arm (no reflected bolt in the port)
    SKIP: mcastu.c 594 — needs ironbars — ``mon_spell_hits_spot(mtmp, AD_ELEC, ...)``'s ``zap_over_floor`` terrain half (the iron-bars melt is the ``ironbars`` row in zap_over_floor)
    """
    from .destroy import destroy_items
    from .zap import flashburn

    yield [MessageEvent("A bolt of lightning strikes down at you from above!")]
    orig_dmg = dmg = _dice(rng, 8, 6)
    if _hero_has(world, Prop.SHOCK_RES):
        yield [SeenResEvent(mask=M_SEEN_ELEC, learn=True)]
        dmg = 0
    else:
        yield [SeenResEvent(mask=M_SEEN_ELEC, learn=False)]
    if _hero_has(world, Prop.HALF_SPDAM):
        dmg = (dmg + 1) // 2
    yield from destroy_items(world, world.hero, AD_ELEC, orig_dmg, rng)
    yield from _mon_spell_hits_spot(world, AD_ELEC, rng)
    yield flashburn(world, _rnd(rng, 100))
    return dmg


def _mcast_confuse_you(
    world: "World", mon: "Monster", rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_confuse_you (770-790)."""
    if _hero_has(world, Prop.ANTIMAGIC):
        yield [MessageEvent("You feel momentarily dizzy.")]
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=True)]
        return
    hero = world.hero
    oldprop = hero.confused > 0
    dmg = mon.m_lev
    if _hero_has(world, Prop.HALF_SPDAM):
        dmg = (dmg + 1) // 2
    from .rules import apply_confusion

    yield apply_confusion(world, hero.id, (hero.confused or 0) + dmg)
    if is_hallucinating(hero):
        feel = "trippier" if oldprop else "trippy"
        yield [MessageEvent(f"You feel {feel}!")]
    else:
        yield [MessageEvent(f"You feel {'more ' if oldprop else ''}confused!")]
    yield [SeenResEvent(mask=M_SEEN_MAGR, learn=False)]


def _mcast_stun_you(
    world: "World", mon: "Monster", dmg: int, rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_stun_you (503-520)."""
    hero = world.hero
    from .rules import apply_stun, current_ability

    if _hero_has(world, Prop.ANTIMAGIC) or _hero_has(world, Prop.FREE_ACTION):
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=True)]
        if hero.stunned <= 0:
            yield [MessageEvent("You feel momentarily disoriented.")]
        yield apply_stun(world, hero.id, 1)
        return
    yield [
        MessageEvent(
            "You struggle to keep your balance." if hero.stunned > 0 else "You reel..."
        )
    ]
    dmg = _dice(rng, 6 if current_ability(hero, "dex") < 12 else 4, 4)
    if _hero_has(world, Prop.HALF_SPDAM):
        dmg = (dmg + 1) // 2
    yield apply_stun(world, hero.id, hero.stunned + dmg)
    yield [SeenResEvent(mask=M_SEEN_MAGR, learn=False)]


def _mcast_blind_you(world: "World", rng) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_blind_you (728-743)."""
    hero = world.hero
    if hero.blind > 0:
        return  # C: impossible() arm
    yield [MessageEvent("Scales cover your eyes!")]
    duration = 100 if _hero_has(world, Prop.HALF_SPDAM) else 200
    from .rules import apply_blind

    yield apply_blind(world, hero.id, duration)


def _mcast_insects(world: "World", mon: "Monster", rng):
    """C: mcastu.c#mcast_insects (644-726) -- the insect swarm.

    Ants first (``mkclass(S_ANT)``); when none are left the caster
    "sticks to" snakes.  C's loop is ``i <= quan`` (``quan`` is
    ``rnd(m_lev / 2)`` for a caster of level 2+, floored at 3): an
    ``enexto`` failure ends the function with no message (C's
    ``return``), otherwise a fresh ``mkclass(let)`` +
    ``makemon(MM_ANGRY | MM_NOMSG)`` per iteration -- each one woken,
    made hostile, un-tamed and ``set_malign``'d.  (The sleep / peace /
    tame trio is MASKED: makemon's own MM_ANGRY already leaves the new
    monster hostile, awake and untamed -- a mutation check confirmed it.)


    The message ladder is C's.  An unseen caster's line is heard (the
    ``You_hear`` prefix rules of ``_you_hear``): the plain "someone
    summoning <what>." when the census did not grow (or the hero is
    unaware -- the dream form), else "someone summoning something, and
    <arg> appears." with the ``Deaf`` "X appears." form.  A seen caster
    gets the sticks / snakes / summons lines.

    SKIP: mcastu.c 677-678 — needs hallucination — the ``bogusmon()`` name shuffle of the insect word
    """
    from .hacklib_inflection import an, makesingular, upstart, vtense
    from .makemon import makemon, mkclass, set_malign
    from .minion import monster_census
    from .monst_defs import S_ANT, S_SNAKE
    from .place import enexto
    from .types import MmFlags

    events: List[Event] = []
    pm = mkclass(world, rng, S_ANT)
    let = S_ANT if pm is not None else S_SNAKE
    oldseen = monster_census(world, True)
    quan = 1 if mon.m_lev < 2 else _rnd(rng, mon.m_lev // 2)
    if quan < 3:
        quan = 3
    success = False
    for _ in range(quan + 1):
        bypos = enexto(world, rng, world.map, world.lev, mon.pos, mon.mdata)
        if bypos is None:
            return events
        pm = mkclass(world, rng, let)
        if pm is None:
            continue
        mtmp2 = makemon(world, rng, pm, bypos, MmFlags.ANGRY | MmFlags.NOMSG)
        if mtmp2 is not None:
            success = True
            mtmp2.sleeping = 0
            mtmp2.mpeaceful = False
            mtmp2.mtame = 0
            set_malign(world, mtmp2)
    newseen = monster_census(world, True)

    seecaster = _canseemon(world, mon) or _hero_has(world, Prop.DETECT_MONSTERS)
    what = "snakes" if let == S_SNAKE else "insects"
    if not seecaster:
        if newseen <= oldseen or _unaware(world):
            heard = _you_hear(world, f"someone summoning {what}.")
            if heard is not None:
                events.append(heard)
        else:
            arg = an(makesingular(what)) if newseen == oldseen + 1 else what
            if not _hero_has(world, Prop.DEAF):
                heard = _you_hear(
                    world,
                    f"someone summoning something, and {arg} "
                    f"{vtense(arg, 'appear')}.",
                )
                if heard is not None:
                    events.append(heard)
            else:
                events.append(MessageEvent(f"{upstart(arg)} {vtense(arg, 'appear')}."))
    elif not success:
        events.append(
            MessageEvent(
                f"{_monnam(mon)} casts at a clump of sticks, but nothing happens."
            )
        )
    elif let == S_SNAKE:
        events.append(
            MessageEvent(f"{_monnam(mon)} transforms a clump of sticks into {what}!")
        )
    elif _invis_misdirected(world, mon):
        # C 713-715: an invisible hero the caster does not aim at
        events.append(
            MessageEvent(f"{_monnam(mon)} summons {what} around a spot near you!")
        )
    elif _displaced_misdirected(world, mon):
        # C 716-717: a displaced hero the caster does not aim at
        events.append(
            MessageEvent(f"{_monnam(mon)} summons {what} around your displaced image!")
        )
    else:
        events.append(MessageEvent(f"{_monnam(mon)} summons {what}!"))
    return events


def rndcurse(world: "World", rng) -> List[Event]:
    """C: sit.c#rndcurse (567-638) -- curse a few inventory items at
    random.

    The hero's own pack first: ``cnt = rnd(6 / (!!Antimagic +
    !!Half_spell_damage + 1))`` draws, each one ``rnd(nobj)`` over the
    non-gold items; an already-cursed pick is skipped, a blessed one
    unblessed, anything else cursed.  Then (C 623-637) the steed's
    saddle as "extended inventory": an ``rn2(4)`` gate, the same
    curse/unbless, the glow line (the hcolor colour word dropped, the
    port's rule) and the ``bknown`` write.

    C's ``otmp->cursed`` skip is MASKED here (a mutation check
    confirmed): the port's ``curse()`` is the flag flip only, so
    re-cursing an already-cursed item is a no-op -- in C it guards the
    artifact "resists" message and the curse() side effects (welded
    weapon / luckstone / figurine timer), none of which the port has.

    SKIP: sit.c 576-579 — needs artifact — the ``u_wield_art(ART_MAGICBANE)`` refusal
    SKIP: sit.c 581-583 — needs display — the Antimagic ``shieldeff(u.ux, u.uy)`` flash
    SKIP: sit.c 609-613 — needs artifact — the ``SPFX_INTEL`` artifact "resists" arm
    SKIP: sit.c 620 — needs display — ``update_inventory()`` (the renderer redraws every frame)
    SKIP: sit.c 630-633 — needs display — the ``hcolor()`` colour word of the saddle glow line
    """
    from .mkobj import curse, unbless
    from .objects import ObjClass
    from .objects_defs import W_SADDLE
    from .steed import current_steed
    from .worn import which_armor

    hero = world.hero
    events: List[Event] = []
    antimagic = _hero_has(world, Prop.ANTIMAGIC)
    half_spdam = _hero_has(world, Prop.HALF_SPDAM)
    events.append(MessageEvent("You feel a malignant aura surround you."))
    inv = list(hero.inventory)
    nobj = sum(1 for it in inv if it.oclass != int(ObjClass.COIN))
    cnt = _rnd(rng, 6 // ((1 if antimagic else 0) + (1 if half_spdam else 0) + 1))
    if nobj:
        for _ in range(cnt):
            onum = _rnd(rng, nobj)
            target = None
            for it in inv:
                if it.oclass == int(ObjClass.COIN):
                    continue
                onum -= 1
                if onum == 0:
                    target = it
                    break
            if target is None or target.cursed:
                continue
            if target.blessed:
                unbless(target)
            else:
                curse(target)
    steed = current_steed(world)
    if steed is not None and not _rn2(rng, 4):
        saddle = which_armor(world, steed, W_SADDLE)
        if saddle is not None and not saddle.cursed:
            if saddle.blessed:
                unbless(saddle)
            else:
                curse(saddle)
            if not is_blind(hero):
                events.append(MessageEvent("The saddle glows."))
                saddle.bknown = not is_hallucinating(hero)
            else:
                saddle.bknown = False
    return events


def _mcast_summon_mons(
    world: "World", mon: "Monster", rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_summon_mons (420-447) -- the summon-nasties
    message ladder.

    ``nasty()`` returns the census delta; zero means nothing was
    created (no message).  C's ``iswiz`` arm (the verbalized
    "Destroy the thief, my pet%s!" order) is unreachable in the port
    (no iswiz field -- the CLONE_WIZ precedent, a named divergence).
    The message ladder (C 437-445): an invisible hero the caster
    cannot perceive and does not aim at gets "at a spot near you" /
    "around a spot near you"; a displaced hero not aimed at gets
    "by your displaced image" / "around your displaced image"; else
    the plain "from nowhere!" line.
    """
    count, events = nasty(world, mon, rng)
    yield events
    if not count:
        return
    one = count == 1
    mappear = "A monster appears" if one else "Monsters appear"
    if _invis_misdirected(world, mon):
        yield [MessageEvent(f"{mappear} {'at' if one else 'around'} a spot near you!")]
    elif _displaced_misdirected(world, mon):
        yield [
            MessageEvent(f"{mappear} {'by' if one else 'around'} your displaced image!")
        ]
    else:
        yield [MessageEvent(f"{mappear} from nowhere!")]


def _mcast_disappear(
    world: "World", mon: "Monster"
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_disappear (489-501) -- the caster turns
    invisible.

    When the caster is neither invisible nor invisibility-blocked,
    ``mon_set_minvis(mtmp, FALSE)`` makes it permanently invisible
    (Wave 221); the hero sees it disappear (or, with See_invisible,
    become transparent) when the caster is visible.  C's
    ``map_invisible`` tail is display-only: the port derives the
    glyph from the state, so the write is the only observable.  The
    else arm is C's ``impossible()`` (a useless spell -- the
    spell_would_be_useless DISAPPEAR gate now refuses it), so it
    yields nothing.
    """
    if not mon.minvis and not mon.invis_blkd:
        from .worn import mon_set_minvis

        if _canseemon(world, mon):
            verb = (
                "becomes transparent"
                if _hero_has(world, Prop.SEE_INVIS)
                else "disappears"
            )
            yield [MessageEvent(f"{_monnam(mon)} suddenly {verb}!")]
        mon_set_minvis(mon, cursed_potion=False)


def _mcast_haste_self(world: "World", mon: "Monster") -> List[Event]:
    """C: mcastu.c#mcast_spell 852-855 -- the HASTE_SELF arm is one
    ``mon_adjust_speed(mtmp, 1, 0)`` call (worn.c 487-564, Wave 221):
    one step faster (slow -> normal, else fast), with the "suddenly
    moving faster" line when the hero sees it."""
    from .worn import mon_adjust_speed

    return mon_adjust_speed(world, mon, 1)


def _mcast_paralyze(
    world: "World", mon: "Monster"
) -> Generator[List[Event], List[Event], int]:
    """C: mcastu.c#mcast_paralyze (745-768) -- the paralysis spell.

    Antimagic / Free_action shields it: "You stiffen briefly." and a
    ``dmg`` of 1 (C's comment: "to produce nomul(-1), not actual
    damage"); otherwise "You are frozen in place!" and
    ``dmg = 4 + m_lev`` (halved by Half_spell_damage), with C's
    ``nomul(-dmg)`` / ``multi_reason`` / ``nomovemsg`` tail.  The two
    messages are gated on C's ``gm.multi >= 0`` (753 / 757: no line
    while the hero is already immobile).

    The multiplier is the real one now (Wave 230): ``core.hack.nomul``
    writes ``World.multi`` and core.step's per-turn countdown runs it
    down (allmain.c 381-388), so the frozen turns are the port's own
    ``multi < 0`` state rather than the ``stunned`` borrow.  ``dmg`` is
    still the return value for the dispatch's trailing ``mdamageu``
    (C's return value, the one damage the spell deals).

    C's ``gm.multi_reason`` / ``gn.nomovemsg`` writes (765-766) are the
    World fields (the reason string, and C's NULL nomovemsg = the
    default "You can move again.").  C's order is the seen-resistance
    bookkeeping (762) BEFORE the nomul (764); the yields follow it.
    """
    from .hack import nomul

    if _hero_has(world, Prop.ANTIMAGIC) or _hero_has(world, Prop.FREE_ACTION):
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=True)]
        if world.multi >= 0:
            yield [MessageEvent("You stiffen briefly.")]
        dmg = 1
    else:
        if world.multi >= 0:
            yield [MessageEvent("You are frozen in place!")]
        dmg = 4 + mon.m_lev
        if _hero_has(world, Prop.HALF_SPDAM):
            dmg = (dmg + 1) // 2
        # C 762: monstunseesu(M_SEEN_MAGR) BEFORE the nomul(-dmg)
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=False)]
    # C 764-766: nomul(-dmg), the reason, and the default nomovemsg.
    yield nomul(world, -dmg)
    world.multi_reason = "paralyzed by a monster"
    world.nomovemsg = None
    return dmg


def _mcast_destroy_armor(
    world: "World", rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_destroy_armor (449-463)."""
    if _hero_has(world, Prop.ANTIMAGIC):
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=True)]
        yield [MessageEvent("A field of force surrounds you!")]
        return
    from .worn import destroy_arm

    events = destroy_arm(world, "player", rng)
    if not events:
        yield [MessageEvent("Your skin itches.")]
        return
    yield events
    yield [SeenResEvent(mask=M_SEEN_MAGR, learn=False)]


def _mcast_death_touch(
    world: "World", mon: "Monster", rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_death_touch (388-408) -- the touch of death.

    The gates are the nonliving / demon immunity and the Antimagic /
    rn2(m_lev) roll; the drain itself is ``_touch_of_death`` (mcastu.c
    322-354).
    """
    from .mondata import is_demon, nonliving

    hero = world.hero
    yield [MessageEvent(f"Oh no, {mon.name}'s using the touch of death!")]
    if hero.mdata is not None and (nonliving(hero.mdata) or is_demon(hero.mdata)):
        yield [MessageEvent("You seem no deader than before.")]
        return
    if not _hero_has(world, Prop.ANTIMAGIC) and _rn2(rng, mon.m_lev) > 12:
        if is_hallucinating(hero):
            yield [MessageEvent("You have an out of body experience.")]
        else:
            yield from _touch_of_death(world, mon, rng)
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=False)]
        return
    if _hero_has(world, Prop.ANTIMAGIC):
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=True)]
    yield [MessageEvent("Lucky for you, it didn't work!")]


def _touch_of_death(
    world: "World", mon: "Monster", rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#touch_of_death (322-354) -- the touch-of-death drain.

    ``dmg = 50 + d(8, 6)``, ``drain = dmg / 2``: a polymorphed hero drops
    to 0 (rehumanize); a hero whose max HP is at or below ``drain``
    dies; otherwise the max HP drops by ``drain`` (floored at
    ``minuhpmax(3)``), the pending loss is adjusted (``adjuhploss``)
    and then applied (C's losehp).

    The hp change goes through ``rules.apply_damage`` directly (C's
    losehp lives inside the function) -- the DamageEvent it returns is
    already applied, so only the other events ride the yield
    (``run_effects`` would apply a yielded DamageEvent a second time).
    """
    from .attrib import adjuhploss, minuhpmax, setuhpmax
    from .events import DamageEvent
    from .rules import apply_damage, is_polymorphed

    hero = world.hero
    yield [MessageEvent("You feel drained...")]
    dmg = 50 + _dice(rng, 8, 6)
    drain = dmg // 2
    kbuf = "the touch of death"
    if is_polymorphed(hero):
        # C: u.mh = 0; rehumanize() -- fatal iff Unchanging
        hero.hp = 0
        from .polymorph import rehumanize

        yield rehumanize(world, hero.id)
        return
    if drain >= hero.max_hp:
        # C: done(DIED) -- the death bookkeeping is apply_damage's
        yield [
            e
            for e in apply_damage(
                world, hero.id, hero.hp, DamageType.DEATH, kbuf, message=False
            )
            if not isinstance(e, DamageEvent)
        ]
        return
    olduhp = hero.hp
    uhpmin = minuhpmax(hero, 3)
    setuhpmax(world, hero, max(hero.max_hp - drain, uhpmin), False)
    dmg = adjuhploss(world, hero, dmg, olduhp)
    yield [
        e
        for e in apply_damage(
            world, hero.id, dmg, DamageType.DEATH, kbuf, message=False
        )
        if not isinstance(e, DamageEvent)
    ]


def _mcast_weaken_you(
    world: "World", mon: "Monster", rng
) -> Generator[List[Event], List[Event], None]:
    """C: mcastu.c#mcast_weaken_you (465-487) -- the weakening spell.

    Antimagic shields it; otherwise ``dmg = m_lev - 6`` (floored at 1,
    halved by Half_spell_damage) and ``losestr(rnd(dmg), ...)`` (C:
    attrib.c 220-270).  ``losestr`` applies its own hp damage through
    ``rules.apply_damage`` (C's losehp sits inside losestr), so the
    DamageEvent that returns is dropped from the yield.
    """
    from .attrib import losestr
    from .events import DamageEvent

    if _hero_has(world, Prop.ANTIMAGIC):
        yield [SeenResEvent(mask=M_SEEN_MAGR, learn=True)]
        yield [MessageEvent("You feel momentarily weakened.")]
        return
    yield [MessageEvent("You suddenly feel weaker!")]
    dmg = mon.m_lev - 6
    if dmg < 1:
        dmg = 1
    if _hero_has(world, Prop.HALF_SPDAM):
        dmg = (dmg + 1) // 2
    events = losestr(world, _rnd(rng, dmg), "strength loss", 0, rng)
    yield [e for e in events if not isinstance(e, DamageEvent)]
    yield [SeenResEvent(mask=M_SEEN_MAGR, learn=False)]


# ------------------------------------------------------------
# buzzmu -- the ranged spell (mcastu.c 988-1012)
# ------------------------------------------------------------


def buzzmu(
    world: "World", mon: "Monster", mattk: Attack, rng
) -> Generator[List[Event], List[Event], int]:
    """C: mcastu.c#buzzmu (988-1012) -- the monster's ranged beam spell
    (``mhitu.mattacku``'s AT_MAGC arm at range 2+).

    C's gates: ``BZ_VALID_ADTYP(mattk->adtyp)`` (an AD_FIRE / AD_COLD /
    AD_MAGM beam; an AD_SPEL / AD_CLRC attack is not a beam -> MISS),
    the cancelled / seen-resistance short-circuit (cursetxt), then
    ``lined_up(mtmp) && rn2(3)``: the "X zaps you with a <flash>!" line
    and ``buzz(BZ_M_SPELL(BZ_OFS_AD(adtyp)), mattk->damn, ...)`` --
    the port's ``zap.dobuzz`` (the beam engine).

    C's ``gb.buzzer`` is the port's ``caster_id``; the direction is
    ``sgn(hero - mon)`` through the mthrowu ``_DIRECTIONS`` map.

    C's ``canseemon`` gate (1002) is live: the "zaps you with a" line
    is only spoken when the hero can see the caster (the
    ``_canseemon`` check above, the Wave-198 shape).  The
    ``flash_str(BZ_OFS_AD(adtyp), FALSE)`` name stays folded to the
    port's "bolt" line (a named divergence: the port's
    ``zap.flash_str`` is hero-facing, C's buzzmu line is the
    caster-facing flash name).
    """
    from .mthrowu import _BREATH_EFFECTS, _DIRECTIONS, m_lined_up
    from .zap import ZapSpec, bz_m_spell, bz_ofs_ad, bz_valid_adtyp, dobuzz

    if not bz_valid_adtyp(mattk.adtyp):
        return M_ATTK_MISS
    if mon.mcan or m_seenres(mon, cvt_adtyp_to_mseenres(mattk.adtyp)):
        yield cursetxt(world, mon, False, rng)
        return M_ATTK_MISS
    if m_lined_up(world, mon, rng) and _rn2(rng, 3):
        # C 1001: nomul(0) -- the hero's sleep clears and any
        # occupation stops (core.hack.nomul_zero; the gm.multi half has
        # no port state)
        yield nomul_zero(world)
        if _canseemon(world, mon):
            yield [MessageEvent(f"{_monnam(mon)} zaps you with a bolt!")]
        hero = world.hero
        direction = _DIRECTIONS[
            (
                sgn(hero.pos[0] - mon.pos[0]),
                sgn(hero.pos[1] - mon.pos[1]),
            )
        ]
        yield from dobuzz(
            world,
            bz_m_spell(bz_ofs_ad(mattk.adtyp)),
            mattk.damn,
            mon.pos,
            direction,
            ZapSpec(effect=_BREATH_EFFECTS[mattk.adtyp], power=mattk.damn),
            rng,
            caster_id=mon.id,
        )
        return M_ATTK_HIT
    return M_ATTK_MISS
