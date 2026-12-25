"""Monster genesis (port of src/makemon.c).

`makemon()` is one function, but it is a funnel: a dozen helpers decide
*which* monster, *where*, *how strong* and *in what mood*.  This module
is the funnel and its helpers; the placement half (`goodpos` / `enexto`)
lives in core.place because teleportation and the level change need it
too, and the per-type vitals live on `World.mon_state`
(core.mondata.MonState).

C provenance (all src/makemon.c unless noted):

  makemon()                      the funnel
  makemon_rnd_goodpos()          rnd_goodpos()
  rndmonst() / rndmonst_adj()    the weighted reservoir sample
  uncommon()                     the "rare species" filter
  align_shift() / temperature_shift()
                                 the two level-flavour weight adjustments
  mk_gen_ok()                    gen_ok()
  init_mongen_order() / cmp_init_mongen_order() / mclass_maxf[]
                                 MongenOrder
  mkclass() / mkclass_aligned()  the per-class weighted pick
  adj_lev()                      the instance level
  newmonhp() / monhp_per_lvl() / golemhp()
                                 the hit points
  mbirth_limit()                 the population cap
  propagate()                    World.mon_state.propagate() (core.mondata)
  peace_minded() / set_malign()  the mood
  mongets() / mkmonmoney()       the monster's pocket
  initweap() / initinv() / initthrow()
                                 the species kits (m_initweap /
                                 m_initinv / m_initthrow)
  goodpos() / enexto()           core.place (src/teleport.c)

Draw order (PLAN-MAKEMON.md decision 4): position first (when the caller
asked for "anywhere"), then the type, then the hit points, then the
gender, then the mood, then the inventory.  The level's rng stream is
shared with the generator, so a reordering silently reshuffles every
later draw of the level -- keep C's order.

What the caller gets back is C's `struct monst *` or NULL: `makemon()`
returns `Optional[Monster]`, and C None (no monster) is a *normal*
result -- a level with no legal square for the requested type, a
genocided species, a population that has gone extinct -- so it never
raises (PLAN-MAKEMON.md decision 1).

STUBs (announced here, each with the C it waits for):

  - ``m_dowear()`` (C: worn.c 756-796) LANDED with Wave 147: the
    funnel calls ``core.worn.m_dowear(world, mon, True)`` right after
    ``m_initinv`` (C 1445), so the kit ``initweap()`` / ``initinv()``
    made is WORN -- a soldier's mail now lowers its ``find_mac``.
  - ``m_initgrp()`` / ``m_initsgrp()`` / ``m_initlgrp()`` LANDED with
    Wave 146 (makemon.c 78-145 + the 1430-1439 gate) -- ``initgrp`` and
    the funnel's group hook ``_init_groups``.  The C 103-120
    HP-UX/DG-UX ``#ifdef`` debug arms stay unported (compiler-specific
    diagnostics).
  - ``set_mimic_sym()`` LANDED with Wave 258 (the mimic disguise --
    C makemon.c 2392-2550: the OBJ_AT / door-wall / maze-statue /
    BOULDER / ZOO+VAULT gold / DELPHI / TEMPLE altar / SHOP arms, the
    syms[] roll, the statue / figurine / corpse / egg / tin shape
    (mcorpsenm), the altar alignment and the does_block -> block_point
    tail).  Its ``current_fruit`` SLIME_MOLD arm keeps a ledger row (no
    fruit system).  ``hideunder()`` (a spider / eel under a wall) still
    needs concealment.
  - ``clone_mon()`` (makemon.c 836-944) and ``unmakemon()``
    (1513-1539) LANDED with Wave 146, each with a named divergence
    (see the functions' docstrings: the `u.uluck` clone lottery and the
    discard_minvent half of unmakemon).  ``grow_up()`` LANDED
    with Wave 145 (the growth_tables machinery -- makemon.c 2050-2178;
    the ``cham`` update arm is a NAMED DIVERGENCE, no `cham` field).
    ``create_critters()`` landed with the create-monster scroll
    (read.c's ``seffect_create_monster``, the wand / spell callers
    share it).
  - ``split_mon()``'s monster arm (potion.c 2899-2913, the split
    potion / gelatinous cube / mold) is DEFERRED: its caller
    (``apply_hit``'s split-potion arm) is unported, so the wave's
    ``clone_mon`` has no live in-game caller yet (the tests are).
    The hero form (``cloneu()``) is a separate divergence.
  - ``christen_monst()`` and the "A kobold appears!" message: there is
    no monster message layer yet, so MM_NOMSG is effectively always on.
  - the ``mtmp->cham`` (shapechanger) and ``iswiz`` halves: no
    polymorph, no quest.
  - the ``mextra`` half: ``MM_EPRI`` allocates the priest extra
    (``Monster.epri``, the C newepri) and core.priest.priestini fills
    it (PLAN-SPECIAL-ROOMS.md phase 1); ``MM_ESHK`` allocates the
    shopkeeper extra (``Monster.eshk``, the C neweshk) and
    core.shk.init fills it (phase 4a); ``MM_EDOG`` allocates the pet
    extra (``Monster.edog``, the C newedog), filled (or left zeroed)
    by core.tame.tamedog's initedog half.  MM_EMIN / MM_EGD are still
    accepted and ignored (their systems land with the minion work).  C's "a cleric made without MM_EPRI gets an emin
    instead" tail (the roaming-priest half) is not ported: pyhack has
    no emin.

Deliberate divergences (documented, not bugs):

  - ``World.hero_align`` is A_NEUTRAL and there is no alignment system,
    so ``peace_minded()`` keeps C's shape but its inputs are constant
    (PLAN-MAKEMON.md divergence 1): an aligned monster is hostile to the
    neutral hero, a neutral one gets C's co-aligned chance.
  - no Inhell / In_sokoban / quest / endgame level predicates exist:
    every such branch keeps the temperate-dungeon default and says so.
  - a long worm is one monster (no segments), so MM_NOTAIL is accepted
    and ignored (divergence 3).
  - the sparse monster table is a *filter*: a row that is not
    implemented (MONS[mndx] is None) is skipped by rndmonst_adj() and
    mkclass(), because the species effectively does not exist yet
    (PLAN-MAKEMON.md §7, "the sparse table").
"""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, List, Optional, Tuple

from . import rules
from .events import Event, MessageEvent
from .hacklib import sgn
from .hacklib_inflection import an
from .mondata import (
    always_hostile,
    always_peaceful,
    extra_nasty,
    genus,
    humanoid,
    is_armed,
    is_demon,
    is_dwarf,
    is_elf,
    is_female,
    is_giant,
    is_lord,
    is_male,
    is_mercenary,
    is_minion,
    is_neuter,
    is_mplayer,
    is_placeholder,
    is_prince,
    is_rider,
    little_to_big,
    likes_gold,
    nonliving,
    set_mon_data,
    strongmonst,
)
from .monst import (
    A_NONE,
    G_FREQ,
    G_GENOD,
    G_EXTINCT,
    G_GONE,
    G_HELL,
    G_NOGEN,
    G_SGROUP,
    G_LGROUP,
    G_UNIQ,
    LOW_PM,
    M2_LORD,
    M2_PRINCE,
    M3_CLOSE,
    M3_COVETOUS,
    M3_WAITFORU,
    M3_WAITMASK,
    MAXMCLASSES,
    MONS,
    MS_GUARDIAN,
    MS_LEADER,
    MS_NEMESIS,
    MS_PRIEST,
    PM_ELVEN_MONARCH,
    PM_ERINYS,
    PM_GRAY_DRAGON,
    PM_IRON_GOLEM,
    PM_KILLER_BEE,
    PM_MORDOR_ORC,
    PM_NAMES,
    PM_NAZGUL,
    PM_ORC_CAPTAIN,
    PM_ORC_SHAMAN,
    PM_QUEEN_BEE,
    PM_STONE_GOLEM,
    PM_URUK_HAI,
    PM_WIZARD_OF_YENDOR,
    S_ANGEL,
    S_BAT,
    S_CENTAUR,
    S_DEMON,
    S_EEL,
    S_ELEMENTAL,
    S_GIANT,
    S_GNOME,
    S_HUMAN,
    S_HUMANOID,
    S_JABBERWOCK,
    S_KOBOLD,
    S_KOP,
    S_LEPRECHAUN,
    S_LICH,
    S_LIGHT,
    S_LIZARD,
    S_MIMIC,
    S_MUMMY,
    S_NYMPH,
    S_OGRE,
    S_ORC,
    S_QUANTMECH,
    S_SNAKE,
    S_SPIDER,
    S_TROLL,
    S_UNICORN,
    S_WRAITH,
    S_ZOMBIE,
    SPECIAL_PM,
    PerMonst,
    is_golem,
    monname,
    monsndx,
)
from .glyph import Cmap
from .monst_defs import (
    AM_NONE,
    G_NOCORPSE,
    MapAppearance,
    NON_PM,
    S_MIMIC_DEF,
    align2amask,
)
from .objects import OBJECTS, ObjClass, ObjType, Skill
from .objects_enum import ObjType as OType
from .place import enexto, enexto_core, enexto_gpflags, goodpos
from .vision import can_see
from .types import (
    ROOMOFFSET,
    Edog,
    Emin,
    Epri,
    Eshk,
    GP_AVOID_MONPOS,
    GP_CHECKSCARY,
    Item,
    MM_IGNOREWATER,
    Map,
    MmFlags,
    Monster,
    NO_MM_FLAGS,
    Pos,
    RoomType,
    TerrainType,
    World,
    is_wall,
)

# C: makemon.c 113 -- the egg-hatchability gate (the port reads it from
# core.mondata; a local import keeps the genesis module out of the
# mondata import order).
from .mondata import can_be_hatched  # noqa: E402  (import-after-use order)

O = ObjType  # noqa: E741 -- the house alias for the object table

# C: global.h MAXMONNO -- how many of one species may be born before it
# goes extinct (see mbirth_limit / MonState.propagate).
MAXMONNO = 120

# C: monst.h 179-186 STRAT_* -- the strategy bits a monster's M3_
# flags set (the Dec-14 recon round had recorded these as hack.h 0x1 /
# 0x2 / 0x4; that was WRONG -- hack.h only MENTIONS the names in the
# MM_NOWAIT / RLOC_NOMSG comments, the values live in monst.h).  C's
# values are the high-bit form; the port keeps C's EXACT numbers (a
# STRAT reader compares bits, never magnitudes).
STRAT_NONE = 0x0
STRAT_APPEARMSG = 0x80000000
STRAT_WAITFORU = 0x20000000
STRAT_CLOSE = 0x10000000
STRAT_WAITMASK = STRAT_CLOSE | STRAT_WAITFORU


# ------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------


def _mons(mndx: int) -> Optional[PerMonst]:
    """mons[mndx], or None for a table row the port has not filled in."""
    return MONS[mndx]


def _pm(name: str) -> int:
    """The ``mons[]`` index of a species by its neutral name (C: the
    PM_ constant spelled out).  ``PM_NAMES`` is the complete C ordering,
    so this resolves the species the PM_ anchors core.monst re-exports
    do not cover."""
    return PM_NAMES.index(name)


#: C: the quest guardians whose kit m_initweap's MS_GUARDIAN branch
#: groups together: the scholars (a dagger, light armour, boots, a
#: healing potion) and the fighters (a sword, mail, boots, a cloak).
#: Resolved at import time, so a mistyped species name fails the import
#: instead of a mid-level makemon.
_SCHOLAR_GUARDIANS = frozenset(
    _pm(n) for n in ("student", "attendant", "abbot", "acolyte", "guide", "apprentice")
)
_FIGHTER_GUARDIANS = frozenset(
    _pm(n) for n in ("chieftain", "page", "roshi", "warrior")
)

#: every other species the starting kits name, resolved (and therefore
#: validated) at import time -- see _SCHOLAR_GUARDIANS.
_KIT_SPECIES = tuple(
    _pm(n)
    for n in (
        "ettin",
        "watchman",
        "soldier",
        "sergeant",
        "lieutenant",
        "captain",
        "watch captain",
        "guard",
        "shopkeeper",
        "ninja",
        "cleric",
        "monk",
        "hobbit",
        "salamander",
        "balrog",
        "Orcus",
        "horned devil",
        "Dispater",
        "Yeenoghu",
        "ice devil",
        "Asmodeus",
        "housecat",
        "quantum mechanic",
        "master lich",
        "arch-lich",
        "minotaur",
        "ogre tyrant",
        "ogre leader",
        "forest centaur",
        "hunter",
        "thug",
        "neanderthal",
    )
)


def monmin_difficulty(levdif: int) -> int:
    """C: monst.h -- the weakest monster a level may generate."""
    return levdif // 6


def monmax_difficulty(levdif: int, ulevel: int) -> int:
    """C: monst.h -- the strongest monster a level may generate."""
    return (levdif + ulevel) // 2


def is_home_elemental(ptr: PerMonst) -> bool:
    """C: is_home_elemental -- an elemental on its own plane.  pyhack has
    no elemental planes and no In_endgame(), so this is False (which is
    what the C main dungeon answers too)."""
    del ptr
    return False


# ------------------------------------------------------------
# Which monster: the selection half (C: uncommon .. mkclass_aligned)
# ------------------------------------------------------------


def uncommon(world: World, mndx: int) -> bool:
    """Is this species excluded from random creation (C: uncommon)?

    Never-generated and unique species, species that are genocided or
    extinct (G_GONE), and the hell-only ones on a temperate level.  C's
    Inhell half of the test has no pyhack counterpart -- there is no
    Gehennom -- so the temperate-dungeon answer is the whole answer.
    """
    ptr = MONS[mndx]
    if ptr is None:
        return True
    if ptr.geno & (G_NOGEN | G_UNIQ):
        return True
    if world.mon_state.mvitals[mndx].mvflags & G_GONE:
        return True
    return (ptr.geno & G_HELL) != 0


def align_shift(ptr: PerMonst) -> int:
    """C: align_shift -- the level-alignment contribution to a species'
    creation weight.  STUB: the number is computed from the *dungeon's*
    alignment (AM_NONE in the unported dungeon topology), which is 0;
    the C formula is kept in the comment so the fill-in is arithmetic.

        AM_LAWFUL:  (ptr->maligntyp + 20) / (2 * ALIGNWEIGHT)
        AM_NEUTRAL: (20 - abs(ptr->maligntyp)) / ALIGNWEIGHT
        AM_CHAOTIC: (-(ptr->maligntyp - 20)) / (2 * ALIGNWEIGHT)
    """
    del ptr
    return 0


def temperature_shift(world: World, ptr: PerMonst) -> int:
    """C: temperature_shift -- a species that resists the level's
    temperature is generated more often.  STUB: levels have no
    temperature flag yet (svl.level.flags.temperature), so 0."""
    del world, ptr
    return 0


def rndmonst(world: World, rng) -> Optional[PerMonst]:
    """A random common monster (C: rndmonst)."""
    return rndmonst_adj(world, rng, 0, 0)


def rndmonst_adj(world: World, rng, minadj: int, maxadj: int) -> Optional[PerMonst]:
    """A random monster for this level, its difficulty band widened by
    minadj / maxadj (C: makemon.c#rndmonst_adj).

    The weighted reservoir sample is C's, draw for draw: for every
    candidate species, `rn2(totalweight) < weight` decides whether it
    replaces the current pick, so the earlier species' better odds are
    exactly cancelled by the later ones' chances to steal the slot.

    Returns None when nothing is eligible -- C's "no monster", which the
    callers treat as a normal outcome.
    """
    zlevel = rules.level_difficulty(world)
    minmlev = monmin_difficulty(zlevel) + minadj
    maxmlev = monmax_difficulty(zlevel, world.hero_ulevel) + maxadj

    totalweight = 0
    selected_mndx = -1
    for mndx in range(LOW_PM, SPECIAL_PM):
        ptr = MONS[mndx]
        if ptr is None:
            continue  # a row the port lacks yet
        if ptr.difficulty < minmlev or ptr.difficulty > maxmlev:
            continue
        if uncommon(world, mndx):
            continue
        weight = (ptr.geno & G_FREQ) + align_shift(ptr) + temperature_shift(world, ptr)
        if weight < 0 or weight > 127:
            weight = 0  # C: impossible("bad weight")
        if weight > 0:
            totalweight += weight
            if rng.rn2(totalweight) < weight:
                selected_mndx = mndx

    if selected_mndx < 0 or uncommon(world, selected_mndx):
        return None
    return MONS[selected_mndx]


class MongenOrder:
    """C: mongen_order[] + mclass_maxf[] (makemon.c init_mongen_order).

    Every implemented species ordered by (mlet, difficulty), so that
    mkclass() can find one class's species as a contiguous run (C's
    "Rule #1: monsters of a given class are contiguous"), plus the
    highest G_FREQ of each class -- 0 means "this class has no
    generatable species", which is what mkclass() uses to know whether
    the whole class must borrow a frequency of 1.

    Two documented divergences: only implemented rows are sorted (a
    missing row has no difficulty to sort by; it is skipped by
    mkclass() anyway), and the sort is Python's stable one where C uses
    qsort -- the same rule as core.mklev.sort_rooms.
    """

    def __init__(self) -> None:
        order: List[int] = [i for i in range(LOW_PM, SPECIAL_PM) if MONS[i] is not None]
        maxf = [0] * MAXMCLASSES
        for mndx in order:
            ptr = MONS[mndx]
            assert ptr is not None  # narrowed by the comprehension
            freq = ptr.geno & G_FREQ
            if freq > maxf[ptr.mlet]:
                maxf[ptr.mlet] = freq
        # C: (mons[i].difficulty | mons[i].mlet << 8) -- the class in
        # the high byte, the difficulty in the low one
        order.sort(key=lambda i: _order_key(MONS[i]))
        self.order = order
        self.maxf = maxf


def _order_key(ptr: Optional[PerMonst]) -> int:
    assert ptr is not None
    return ptr.difficulty | (int(ptr.mlet) << 8)


_MONGEN_ORDER: Optional[MongenOrder] = None


def mongen_order() -> MongenOrder:
    """The (lazily built, never mutated) generation order.

    C builds it once into a file-static array behind a boolean; pyhack
    keeps it in a module-level cache for the same reason -- it is a pure
    function of the frozen monster table, so it is table data, not game
    state (the same argument as DEFCHARS).
    """
    global _MONGEN_ORDER
    if _MONGEN_ORDER is None:
        _MONGEN_ORDER = MongenOrder()
    return _MONGEN_ORDER


def gen_ok(world: World, mndx: int, mvflagsmask: int, genomask: int) -> bool:
    """May mkclass() consider this species (C: mk_gen_ok)?

    Rejects the genocided / extinct ones (the mvflags mask), the ones
    whose geno bits collide with the caller's mask (unique, never
    generated, hell-only, ...), and the placeholders.
    """
    ptr = MONS[mndx]
    if ptr is None:
        return False
    if world.mon_state.mvitals[mndx].mvflags & mvflagsmask:
        return False
    if ptr.geno & genomask:
        return False
    if is_placeholder(ptr):
        return False
    # C: MAIL_STRUCTURES -- "special levels might ask for a random
    # demon type; reject this one"
    return not _is_mail_daemon(ptr)


def _is_mail_daemon(ptr: PerMonst) -> bool:
    """C: `ptr == &mons[PM_MAIL_DAEMON]` (the mail daemon is a joke
    monster that must never be a random pick)."""
    return ptr.pmnames[2] == "mail daemon"


def mkclass(world: World, rng, mclass: int, spc: int = 0) -> Optional[PerMonst]:
    """A random species of monster class `mclass` (C: mkclass), or None.

    `spc` is C's "special mons[].geno handling": the geno bits to ignore
    (G_NOGEN | G_UNIQ by default), plus G_IGNORE to also accept the
    genocided / extinct species.
    """
    return mkclass_aligned(world, rng, mclass, spc, A_NONE)


def mkclass_aligned(
    world: World, rng, mclass: int, spc: int, atyp: int
) -> Optional[PerMonst]:
    """mkclass() with an alignment restriction (C: mkclass_aligned).

    C's three assumptions, kept: a class is a contiguous run of the
    generation order; the run is in ascending difficulty; and a species
    past the level's difficulty is only accepted when nothing has been
    picked yet or the difficulty did not go up (so a class that starts
    above the level's band still yields its weakest members).  The
    weights skew towards the lower end at low experience levels: a
    species whose adjusted level exceeds twice the hero's gets one less
    chance than its frequency says.
    """
    mo = mongen_order()
    maxmlev = rules.level_difficulty(world) >> 1
    if mclass < 1 or mclass >= MAXMCLASSES:
        return None  # C: impossible("bad class")
    zero_freq_for_entire_class = mo.maxf[mclass] == 0

    order = mo.order
    first = 0
    while first < len(order):
        row = MONS[order[first]]
        assert row is not None  # order holds implemented rows
        if row.mlet == mclass:
            break
        first += 1
    if first == len(order):
        return None  # C: no such class implemented

    mv_mask: int = int(G_GONE)
    if spc & 0x8000:  # C: G_IGNORE
        mv_mask = 0
        spc &= ~0x8000

    nums: Dict[int, int] = {}
    num = 0
    last = first
    while last < len(order):
        mndx = order[last]
        ptr = MONS[mndx]
        assert ptr is not None  # order holds implemented rows
        if ptr.mlet != mclass:
            break
        last += 1
        if atyp != A_NONE and sgn(ptr.maligntyp) != sgn(atyp):
            continue
        # C: traditionally ignored hell-only / never-in-hell; now mostly
        # honoured, but not for one species in nine (and always for the
        # liches).  There is no Gehennom here, so the temperate half of
        # the mask is the one that can apply.
        gn_mask = G_NOGEN | G_UNIQ
        if rng.rn2(9) or mclass == S_LICH:
            gn_mask |= G_HELL
        gn_mask &= ~spc
        if not gen_ok(world, mndx, mv_mask, gn_mask):
            continue
        # don't reject a too-strong monster if we have nothing yet, or
        # if it is no stronger than the previous candidate
        if num and ptr.difficulty > maxmlev:
            prev = MONS[order[last - 2]]
            assert prev is not None
            if ptr.difficulty > prev.difficulty and rng.rn2(2):
                break
        k = ptr.geno & G_FREQ
        if k == 0 and zero_freq_for_entire_class:
            k = 1
        if k > 0:
            too_high = adj_lev(world, ptr) > (world.hero_ulevel * 2)
            nums[mndx] = k + 1 - (1 if too_high else 0)
            num += nums[mndx]

    if not num:
        return None

    # C: for (num = rnd(num); first < last; first++)
    #        if ((num -= nums[MONSi(first)]) <= 0) break;
    num = rng.rnd(num)
    while first < last:
        mndx = order[first]
        num -= nums.get(mndx, 0)
        if num <= 0:
            break
        first += 1
    if first >= last or not nums.get(order[first], 0):
        return None
    return MONS[order[first]]


def ndemon(world: World, rng, atyp: int) -> Optional[int]:
    """A random major demon, as a mons[] index (C: minion.c#ndemon),
    or None (C: NON_PM).  `atyp` is the alignment restriction; A_NONE
    means any alignment.

    C's one-try contract, kept: mkclass_aligned() picks the species in
    one draw and is_ndemon() rejects the lords and princes -- a failed
    pick answers None, it does not retry (the C comment: the old 20-try
    loop is gone).
    """
    ptr = mkclass_aligned(world, rng, S_DEMON, 0, atyp)
    if ptr is not None and _is_ndemon(ptr):
        return monsndx(ptr)
    return None


# ------------------------------------------------------------
# How strong: adj_lev / newmonhp / golemhp
# ------------------------------------------------------------


def adj_lev(world: World, ptr: PerMonst) -> int:
    """The monster's *actual* level on this level (C: makemon.c#adj_lev).

    Not to be confused with `ptr.mlevel`, the table value: adj_lev grows
    a species with the dungeon depth and with the hero's level, which is
    why a depth-12 goblin is worth more than a depth-1 one.  The result
    is stored on the instance as `Monster.m_lev`; never re-derive it
    from the table (PLAN-MAKEMON.md §7).
    """
    if ptr.pmidx == PM_WIZARD_OF_YENDOR:
        tmp = ptr.mlevel + world.mon_state.mvitals[ptr.pmidx].died
        return min(tmp, 49)
    if ptr.mlevel > 49:
        return 50  # "special" demons / devils
    tmp = ptr.mlevel
    tmp2 = rules.level_difficulty(world) - tmp
    if tmp2 < 0:
        tmp -= 1  # weaker than the level: drop one
    else:
        tmp += tmp2 // 5  # one per five of difference
    tmp2 = world.hero_ulevel - ptr.mlevel
    if tmp2 > 0:
        tmp += tmp2 // 4  # and one per four of hero level
    tmp2 = (3 * ptr.mlevel) // 2  # crude upper limit
    if tmp2 > 49:
        tmp2 = 49
    if tmp > tmp2:
        tmp = tmp2
    return tmp if tmp > 0 else 0


def golemhp(mndx: int) -> int:
    """A golem's fixed hit points (C: makemon.c#golemhp)."""
    table = {
        249: 20,  # C: PM_STRAW_GOLEM
        250: 20,  # C: PM_PAPER_GOLEM
        251: 30,  # C: PM_ROPE_GOLEM
        252: 60,  # C: PM_GOLD_GOLEM
        253: 40,  # C: PM_LEATHER_GOLEM
        254: 50,  # C: PM_WOOD_GOLEM
        255: 40,  # C: PM_FLESH_GOLEM
        256: 70,  # C: PM_CLAY_GOLEM
        PM_STONE_GOLEM: 100,
        258: 80,  # C: PM_GLASS_GOLEM
        PM_IRON_GOLEM: 120,
    }
    return table.get(mndx, 0)


def monhp_per_lvl(mon: Monster, rng) -> int:
    """How much HP one level of gain is worth to this monster (the
    level-drain / Stormbringer amount; C: makemon.c#monhp_per_lvl).

    Like newmonhp, but the home elementals are ignored and the riders
    use the plain d8.  No live call site yet: it lands with the mhitu
    AD_DRLI port (PLAN-EXPERIENCE.md / core.experience.losexp).
    """
    ptr = mon.mdata
    assert ptr is not None
    hp = rng.rnd(8)  # default is d8
    if is_golem(ptr):
        mlev = ptr.mlevel or 1
        hp = golemhp(monsndx(ptr)) // mlev
    elif ptr.mlevel > 49:
        hp = 4 + rng.rnd(4)  # 5..8, arbitrary
    elif ptr.mlet == 30 and monsndx(ptr) >= PM_GRAY_DRAGON:
        # C: S_DRAGON; adult dragons roll 4..8 here
        hp = 4 + rng.rn2(5)
    elif not mon.m_lev:
        hp = rng.rnd(4)  # level 0 monsters use 1d4
    return hp


def _rn2(rng, n: int) -> int:
    """C: rn2 -- duck-typed (the demo cave's random.Random and the
    test stand-ins have no C rng family; core.rnd.Rng's rn2 IS C's).
    The polymorph wave's newcham caller runs on conftest.SeqRng, which
    answers randint(a, b) as a VERBATIM preset (the Wave-129 lesson --
    a rn2-priority check would skip the presets)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C: rnd -- 1..n."""
    return _rn2(rng, n) + 1


def _d(rng, ndice: int, sides: int) -> int:
    """C: d -- ndice dice of `sides` sides, summed."""
    return sum(_rnd(rng, sides) for _ in range(ndice))


def newmonhp(world: World, rng, mon: Monster, mndx: int) -> None:
    """Set a new monster's instance level and hit points (C:
    makemon.c#newmonhp; newcham() uses it too).

    The order of the C tests matters: a golem's HP is a constant per
    species, a rider gets a deliberately low d(10,8) behind a high
    `m_lev`, a "special" monster (mlevel > 49) encodes its HP in the
    table level, an adult dragon rolls N*(4+d4), and everything else
    rolls N d8 with a floor of 2 (the "all ones" boost at the end).
    """
    ptr = MONS[mndx]
    assert ptr is not None
    basehp = 0

    mon.m_lev = adj_lev(world, ptr)
    if is_golem(ptr):
        mon.max_hp = mon.hp = golemhp(mndx)
    elif is_rider(ptr):
        # low HP but a high m_lev so they can attack well
        basehp = 10
        mon.max_hp = mon.hp = _d(rng, basehp, 8)
    elif ptr.mlevel > 49:
        # "special" fixed-HP monster: the hit points are encoded in the
        # mlevel column (2 * (mlevel - 6))
        mon.max_hp = mon.hp = 2 * (ptr.mlevel - 6)
        mon.m_lev = mon.hp // 4  # approximation
    elif ptr.mlet == 30 and mndx >= PM_GRAY_DRAGON:
        # C: S_DRAGON; adult dragons roll N*(4+d4) (N*8 in the endgame,
        # which is not modelled)
        basehp = mon.m_lev
        mon.max_hp = mon.hp = 4 * basehp + _d(rng, basehp, 4)
    elif not mon.m_lev:
        basehp = 1  # minimum is 1, raised to 2 below
        mon.max_hp = mon.hp = _rnd(rng, 4)
    else:
        basehp = mon.m_lev  # at least one per level
        mon.max_hp = mon.hp = _d(rng, basehp, 8)
        if is_home_elemental(ptr):
            mon.max_hp = mon.hp = mon.hp * 3

    # if d(X,8) rolled a 1 all X times, give a boost (most useful for
    # level 0 and 1 monsters, and it is what makes the floor 2)
    if mon.max_hp == basehp:
        mon.max_hp += 1
        mon.hp = mon.max_hp


def mbirth_limit(mndx: int) -> int:
    """The population cap for a species (C: makemon.c#mbirth_limit).

    C notes the four-slot limit for "high priest of <deity>" is implicit
    but left at the default, because an aligned priest can grow into one.
    """
    return 9 if mndx == PM_NAZGUL else 3 if mndx == PM_ERINYS else MAXMONNO


# ------------------------------------------------------------
# Mood: peace_minded / set_malign
# ------------------------------------------------------------


def peace_minded(world: World, ptr: PerMonst, rng) -> bool:
    """Is this monster created peaceful?  (C: makemon.c#peace_minded.)

    C's order: the always-peaceful / always-hostile flags, the quest
    leader / nemesis sounds, the Erinys special case, the race tests,
    the alignment comparison, the minion test, and finally a chance roll
    for a co-aligned monster.  Divergences (PLAN-MAKEMON.md §6): there
    is no hero race (race_peaceful / race_hostile are 0), no Amulet, no
    alignment record, and `world.hero_align` is the constant A_NEUTRAL.
    """
    mal = ptr.maligntyp
    ual = world.hero_align

    if always_peaceful(ptr):
        return True
    if always_hostile(ptr):
        return False
    if ptr.msound in (MS_LEADER, MS_GUARDIAN):
        return True
    if ptr.msound == MS_NEMESIS:
        return False
    if ptr.pmidx == PM_ERINYS:
        return True  # C: !u.ualign.abuse (no record)

    # race_peaceful() / race_hostile(): the hero's race is not ported
    # (always the "human" default), so both are False.

    # hostile if the monster's alignment differs from the hero's
    if sgn(mal) != sgn(ual):
        return False

    # C: `mal < A_NEUTRAL && u.uhave.amulet` -- no Amulet tracking yet

    # minions are hostile to heroes that have strayed at all
    if is_minion(ptr):
        return True  # C: u.ualign.record >= 0

    # last case: a chance of a co-aligned monster being hostile, greater
    # if the hero has strayed (no record here) and if the monster is not
    # strongly aligned
    return bool(rng.rn2(16)) and bool(rng.rn2(2 + abs(mal)))


def set_malign(world: World, mon: Monster) -> None:
    """Set the monster's alignment score (C: makemon.c#set_malign).

    Negative means "bad to kill" (a peaceful or always-peaceful
    monster), positive means "good to kill".  There is no alignment
    system to spend the score on yet (no alignment record, no
    ualign.hitinc), so this records the C value and nothing acts on it;
    the priest / minion halves wait for their mextra structures.
    """
    ptr = mon.mdata
    assert ptr is not None
    mal = ptr.maligntyp

    coaligned = sgn(mal) == sgn(world.hero_align)
    if ptr.msound == MS_LEADER:
        mon.malign = -20
    elif mal == A_NONE:
        mon.malign = 0 if mon.mpeaceful else 20
    elif always_peaceful(ptr):
        absmal = abs(mal)
        mon.malign = (
            -3 * max(5, absmal) if mon.mpeaceful else 3 * max(5, absmal)
        )  # renegade
    elif always_hostile(ptr):
        mon.malign = 0 if coaligned else max(5, abs(mal))
    elif coaligned:
        absmal = abs(mal)
        mon.malign = (
            -3 * max(3, absmal) if mon.mpeaceful else max(3, absmal)
        )  # renegade
    else:
        mon.malign = abs(mal)  # not coaligned, therefore hostile


# ------------------------------------------------------------
# Where: a random legal square (C: makemon_rnd_goodpos)
# ------------------------------------------------------------


def rnd_goodpos(
    world: World, rng, map_: Map, lev: int, mdat: Optional[PerMonst], gpflags: int = 0
) -> Optional[Pos]:
    """A random good square (C: makemon.c#makemon_rnd_goodpos).

    50 random tries, then -- if the level is too full for luck -- one
    pass over the whole map in C's rotated order (`(dx + xofs) %
    (COLNO - 1) + 1`), which is what keeps a small or crowded level from
    failing to place anything.  Returns None only when the map has no
    legal square at all (C's "mass drowning on the medusa level" case,
    here a level that is all water for a land monster).

    C's two-pass form (first pass skipping the hero's line of sight,
    second pass dropping GP_CHECKSCARY) becomes one pass: there are no
    appear messages, so "out of the hero's sight" means nothing yet
    (PLAN-MAKEMON.md divergence 6).
    """
    gpflags |= GP_AVOID_MONPOS
    tryct = 0
    nx = ny = 0
    while True:
        nx = rng.rn1(map_.width - 2, 2)  # C: rn1(COLNO - 3, 2)
        ny = rng.rn2(map_.height)  # C: rn2(ROWNO)
        if goodpos(world, rng, map_, lev, (nx, ny), mdat, gpflags):
            return (nx, ny)
        tryct += 1
        if tryct >= 50:
            break

    # C: "else go through all map positions ... first round ignoring
    # positions in sight, and pick first good one"
    xofs, yofs = nx, ny
    for dx in range(map_.width):
        for dy in range(map_.height):
            px = ((dx + xofs) % (map_.width - 1)) + 1
            py = ((dy + yofs) % (map_.height - 1)) + 1
            if goodpos(world, rng, map_, lev, (px, py), mdat, gpflags):
                return (px, py)
    return None


# ------------------------------------------------------------
# With what: the monster's pocket (C: mongets / mkmonmoney)
# ------------------------------------------------------------


def mongets(world: World, rng, mon: Monster, otyp: int) -> Optional[str]:
    """Give a monster one object of type `otyp` (C: makemon.c#mongets).

    The subset of C's body that this port can honour: make the object
    with mksobj() and put it in the monster's inventory through
    core.invent.addinv -- the pack half of the PLAN-INVENT.md
    single-writer rule (a monster's pack carries no letters, so
    addinv's letter half is a hero-only no-op).  C's extra fixups (a
    corpse's corpsenm, the erosion rolls, the "the monster wields it"
    bookkeeping for an AT_WEAP species) ride on mksobj / m_dowear --
    the latter landed with Wave 147.  Returns the id of the stack the object
    ended up in, or None if there is nothing to make.

    That is the *survivor*'s id, not the new object's: a monster's pack
    merges (C: addinv -> mpickobj -> add_to_minv -> merged), so a second
    dagger joins the one already there and the freshly made object is
    deleted.  C's mongets answers the object it built, which after a
    merge is a dangling pointer -- this port answers the stack that
    holds it, which is what m_initinv's `otmp = mongets(...)` idiom
    (mongets_item below) has to read.
    """
    from .invent import addinv  # local import: the makemon <- mkobj cycle
    from .mkobj import mksobj  # local import: mkobj imports this module

    if not otyp:
        return None
    item = mksobj(world, rng, otyp)
    return addinv(world, mon.id, item).id


def mkmonmoney(world: World, rng, mon: Monster, amount: int) -> None:
    """Give a monster a purse of `amount` gold (C: makemon.c#mkmonmoney).

    A gold pile is one object whose `quan` is the amount, so this is
    mkgold() with the monster as the destination instead of the floor.
    """
    from .invent import addinv  # local import: the makemon <- mkobj cycle
    from .mkobj import mksobj, weight  # local import: mkobj imports this

    from .objects import ObjType

    if amount <= 0:
        return
    gold = mksobj(world, rng, ObjType.GOLD_PIECE.value, init=False)
    gold.quan = amount
    gold.owt = weight(world, gold)
    addinv(world, mon.id, gold)


# ------------------------------------------------------------
# makemon -- the funnel
# ------------------------------------------------------------


def makemon(
    world: World,
    rng,
    ptr: Optional[PerMonst] = None,
    pos: Pos = (0, 0),
    mmflags: MmFlags = NO_MM_FLAGS,
    map_: Optional[Map] = None,
    lev: Optional[int] = None,
    in_mklev: bool = False,
) -> Optional[Monster]:
    """Create a monster and put it on the map (C: makemon()).

    `ptr` is the type to create, or None for "whatever is appropriate
    here".  `pos` is where to put it, or (0, 0) for "anywhere legal".
    `map_` / `lev` say which level is being stocked: they default to the
    current one, and the level generator passes the level it is building
    (which may not be the level the hero is standing on).  `in_mklev` is
    C's `gi.in_mklev`, made explicit (PLAN-MAKEMON.md decision 8): it
    changes six things inside the funnel, all of them "this monster is
    part of a new level" rather than "this monster just appeared".

    Returns None for C's NULL: no legal square, a genocided species, or
    an extinct population.  Adding the monster to `world.actors` happens
    before the inventory is filled, exactly where C links it into fmon,
    so a nested call (a group member) sees it.

    `world.hero_or_none` (not `world.hero`) is the hero read: level 1 is
    generated before the hero is placed on the map, and C's `byyou`
    (`u_at(x, y)`) is false then too -- it compares against an unplaced
    (0, 0).
    """
    map_ = world.map if map_ is None else map_
    lev = world.lev if lev is None else lev

    anymon = ptr is None
    hero = world.hero_or_none
    byyou = hero is not None and lev == hero.lev and pos == hero.pos
    allow_minvent = not (mmflags & MmFlags.NO_MINVENT)
    countbirth = not (mmflags & MmFlags.NOCOUNTBIRTH)

    gpflags = GP_CHECKSCARY | GP_AVOID_MONPOS
    if mmflags & MM_IGNOREWATER:
        gpflags |= MM_IGNOREWATER

    x, y = pos

    # --- if the caller wants a random location, do it here ---
    if x == 0 and y == 0:
        got = rnd_goodpos(world, rng, map_, lev, ptr, gpflags)
        if got is None:
            return None
        x, y = got
    elif byyou and not in_mklev:
        # [u.ux,u.uy] means "near the hero"
        near = enexto_core(world, rng, map_, lev, (x, y), ptr, gpflags)
        if near is None:
            near = enexto_core(
                world, rng, map_, lev, (x, y), ptr, gpflags & ~GP_CHECKSCARY
            )
        if near is None:
            return None
        x, y = near

    if not map_.in_bounds((x, y)):
        return None  # C: impossible("bad position")

    # --- does a monster already exist at the position? ---
    if world.monster_at_lev(lev, (x, y)) is not None:
        if not (mmflags & MmFlags.ADJACENTOK):
            return None
        near = enexto_core(world, rng, map_, lev, (x, y), ptr, gpflags)
        if near is None:
            return None
        x, y = near

    if ptr is not None:
        mndx = monsndx(ptr)
        # a specific monster that has already been genocided: no
        if world.mon_state.mvitals[mndx].mvflags & G_GENOD:
            return None
    else:
        # make a random (common) monster that can survive here: the
        # special levels ask for random monsters at specific positions,
        # which is what causes C's "mass drowning" if unchecked
        tryct = 0
        while True:
            nxt = rndmonst(world, rng)
            if nxt is None:
                return None  # no more monsters
            ptr = nxt
            tryct += 1
            if tryct > 50 or goodpos(world, rng, map_, lev, (x, y), ptr, gpflags):
                break
        mndx = monsndx(ptr)

    world.mon_state.propagate(mndx, countbirth, False, mbirth_limit(mndx))

    mon = Monster(
        id=world.new_id("mon"),
        name=monname(ptr),
        pos=(x, y),
        hp=0,
        max_hp=0,
        ac=ptr.ac,
        lev=lev,
        mdata=ptr,
        mnum=mndx,
    )
    set_mon_data(mon, ptr, 0)
    # C links the monster into fmon here, before the inventory exists
    world.actors[mon.id] = mon
    # C: the mextra allocation half of the MM_* flags (the newepri /
    # neweshk / newedog block, makemon.c): MM_EPRI allocates the priest extra
    # here and priestini() fills it afterwards (PLAN-SPECIAL-ROOMS.md
    # phase 1); MM_ESHK allocates the shopkeeper extra and
    # core.shk.init() fills it (phase 4a); MM_EDOG allocates the pet
    # extra (core.tame.tamedog's initedog half fills it); the other
    # extras wait for their systems (module docstring)
    if mmflags & MmFlags.EPRI:
        mon.epri = Epri()
    if mmflags & MmFlags.ESHK:
        # C: neweshk() -- a zeroed struct with the owner recorded
        mon.eshk = Eshk(parentmid=mon.id)
    if mmflags & MmFlags.EDOG:
        # C: newedog() -- a zeroed struct; the parentmid is the C
        # clobber-detection field, which the port does not carry yet
        mon.edog = Edog()
    if mmflags & MmFlags.EMIN:
        # C: newemin() (minion.c 17-26) -- a zeroed struct whose
        # parentmid is the owner's id; the caller fills min_align /
        # renegade (core.minion's msummon / summon_minion / mk_roamer)
        mon.emin = Emin(parentmid=mon.id)

    newmonhp(world, rng, mon, mndx)

    # --- gender ---
    femaleok = not is_male(ptr) and not is_neuter(ptr)
    maleok = not is_female(ptr) and not is_neuter(ptr)
    if is_female(ptr) or ((mmflags & MmFlags.FEMALE) and femaleok):
        mon.female = True
    elif is_male(ptr) or ((mmflags & MmFlags.MALE) and maleok):
        mon.female = False
    else:
        # a neuter monster keeps female = False; the rest roll
        # (C: "female used to be set randomly even for neuters ... but
        # after corpses retain gender it matters")
        mon.female = bool(rng.rn2(2)) if femaleok else False

    if mmflags & MmFlags.ASLEEP:
        mon.sleeping = 1

    mon.mpeaceful = (
        False if (mmflags & MmFlags.ANGRY) else peace_minded(world, ptr, rng)
    )

    # --- per-class fixups (C: the switch on ptr->mlet) ---
    _class_fixups(world, rng, mon, ptr, mndx, lev, x, y, in_mklev)

    # C 1405-1409: a long worm gets its tail -- get_wormno(), then
    # initworm with a 0..4 segment count (MM_NOTAIL suppresses the
    # tail: C's allowtail), then the tail laid out behind the head.
    # Wave 201: the worm system (core.worm).
    if mndx == _pm("long worm"):
        from .worm import (  # local import: worm imports this module
            count_wsegs,
            get_wormno,
            initworm,
            place_worm_tail_randomly,
        )

        mon.wormno = get_wormno(world)
        if mon.wormno:
            allowtail = not (mmflags & MmFlags.NOTAIL)
            initworm(world, mon, rng.rn2(5) if allowtail else 0)
            if count_wsegs(world, mon):
                place_worm_tail_randomly(world, mon, x, y, rng)

    set_malign(world, mon)

    # --- groups (C: `if (anymon && !(mmflags & MM_NOGRP))`, 1430-1439) ---
    # Wave 146: the gate is live; the MM_NOGRP callers (initgrp's own
    # members, the generator) keep the flag honoured by not drawing the
    # group rolls at all.
    if anymon and not (mmflags & MmFlags.NOGRP):
        _init_groups(world, rng, mon, ptr, mmflags, lev)

    if allow_minvent:
        # C 1441-1445: m_initweap (if is_armed), m_initinv, m_dowear.
        # m_dowear (worn.c 756-796) is the armouring half -- Wave 147:
        # the best piece of each armour category the kit made is now
        # WORN (core.worn.m_dowear), so ``find_mac`` reads the gear.
        # C 1447-1452's saddle lottery is not ported (no saddles).
        if is_armed(ptr):
            initweap(world, rng, mon)
        initinv(world, rng, mon)
        from .worn import m_dowear  # local import: worn imports invent

        m_dowear(world, mon, True)
    else:
        # no initial inventory is allowed
        mon.inventory = []

    if ptr.mflags3 and not (mmflags & MmFlags.NOWAIT):
        if ptr.mflags3 & M3_WAITFORU:
            mon.mstrategy |= STRAT_WAITFORU
        if ptr.mflags3 & M3_CLOSE:
            mon.mstrategy |= STRAT_CLOSE
        if ptr.mflags3 & (M3_WAITMASK | M3_COVETOUS):
            mon.mstrategy |= STRAT_APPEARMSG

    # C: the appear message (in_mklev has none, and there is no monster
    # message layer yet -- PLAN-MAKEMON.md divergence 6)
    del anymon, map_
    return mon


def _class_fixups(
    world: World,
    rng,
    mon: Monster,
    ptr: PerMonst,
    mndx: int,
    lev: int,
    x: int,
    y: int,
    in_mklev: bool,
) -> None:
    """The `switch (ptr->mlet)` block of makemon().

    Kept as its own function so the funnel reads like the C: a mimic's
    disguise (STUB), a spider's or a snake's hidden object, the invisible
    lights, the sleeping leprechaun, the jabberwock / nymph nap, the
    peaceful co-aligned unicorn.
    """
    del mndx
    if ptr.mlet == S_MIMIC:
        # C 1303-1306: a freshly made mimic picks its disguise.
        set_mimic_sym(world, rng, mon)
    elif ptr.mlet in (S_SPIDER, S_SNAKE):
        if in_mklev:
            if x and y:
                from .mkobj import mkobj_at  # local import: cycle

                mkobj_at(world, rng, 0, (x, y), lev)  # RANDOM_CLASS = 0
            # C: (void) hideunder(mtmp) -- needs concealment
    elif ptr.mlet in (S_LIGHT, S_ELEMENTAL):
        # C: a stalker / black light is permanently invisible; there is
        # no invisibility in the runtime yet (mhitu docstring)
        pass
    elif ptr.mlet == S_EEL:
        pass  # C: hideunder() when in_mklev
    elif ptr.mlet == S_LEPRECHAUN:
        mon.sleeping = 1
    elif ptr.mlet in (S_JABBERWOCK, S_NYMPH):
        # C: `if (rn2(5) && !u.uhave.amulet) mtmp->msleeping = 1;`
        if rng.rn2(5):
            mon.sleeping = 1
    elif ptr.mlet == S_ORC:
        # C: `if (Race_if(PM_ELF)) mtmp->mpeaceful = FALSE;` -- the hero
        # has no race yet
        pass
    elif ptr.mlet == S_UNICORN:
        if sgn(world.hero_align) == sgn(ptr.maligntyp):
            mon.mpeaceful = True
    elif ptr.mlet == S_BAT:
        # C: an extra 2 points of speed for a bat in Gehennom
        pass

    if in_mklev:
        # C 1386-1390: a demon / wumpus / long worm / giant eel in a
        # generated level sleeps 4 times in 5 (they lie in wait).
        # NOTE (Wave 201): only the ndemon disjunct is ported -- C's
        # PM_WUMPUS / PM_LONG_WORM / PM_GIANT_EEL disjuncts and the
        # `!u.uhave.amulet` gate are still unported (HANDOFF.md §5's
        # follow-up hook; a ledger row is due when makemon.c is next
        # swept -- adding the draws shifts every level-gen pin).
        if _is_ndemon(ptr) and rng.rn2(5):
            mon.sleeping = 1


def _is_ndemon(ptr: PerMonst) -> bool:
    """C: is_ndemon -- a major demon (a demon that is not a lord or a
    prince)."""
    return ptr.mlet == S_DEMON and not (ptr.mflags2 & (M2_LORD | M2_PRINCE))


def initweap(world: World, rng, mon: Monster) -> None:
    """Equip an armed monster with weapons, armour and thrown ammo (C:
    makemon.c#m_initweap, 160-572).

    C's 413 lines are one ``switch (ptr->mlet)``: a handful of species
    get a bespoke kit (a giant's boulder, a soldier's polearm, an elf's
    elven gear, an orc's scimitar) and everything else falls through to
    the *general case* -- ``rnd(14 - 2*bias)`` against a six-row table
    of weapons, ``bias`` being ``is_lord + 2*is_prince +
    extra_nasty``.  This is that switch, with C's draw order kept draw
    for draw (including the ``do { } while`` that re-rolls the soldier's
    polearm until it is really a polearm, and the short-circuited
    ``rn2()`` calls).

    Skipped, each for a system that does not exist here (the branches
    are named so nobody re-decides them):

    - ``Is_rogue_level()``'s early return (no rogue level);
    - the angel's ``oname()`` artifact promotion -- the ``rn2(20)`` roll
      is still taken so the sequence stays put (no artifacts);
    - ``gi.in_mklev && Is_earthlevel()`` in the elven-monarch and
      minotaur branches (no Gehennom);
    - the poison on an orcish arrow (``Item`` has no ``opoisoned``);
    - C's tail ``mongets(rnd_offensive_item(mtmp))`` (C 570-571) lands
      through core.muse.rnd_offensive_item -- the ``rn2(75)`` gate is
      still this file's own roll.
    """
    from . import muse  # local import: muse reads worn / props
    from .invent import addinv  # local import: the makemon <- mkobj cycle
    from .mkobj import bless, curse, mksobj  # local import: cycle

    ptr = mon.mdata
    assert ptr is not None  # makemon always sets it
    mm = ptr.pmidx

    if ptr.mlet == S_GIANT:
        # a giant's boulder (an ettin's club) and sometimes a big weapon
        if rng.rn2(2):
            mongets(
                world, rng, mon, int(O.CLUB) if mm == _pm("ettin") else int(O.BOULDER)
            )
        if mm != _pm("ettin") and not rng.rn2(5):
            mongets(
                world,
                rng,
                mon,
                int(O.TWO_HANDED_SWORD) if rng.rn2(2) else int(O.BATTLE_AXE),
            )
    elif ptr.mlet == S_HUMAN:
        if is_mercenary(ptr):
            w1 = w2 = 0
            if mm in (_pm("watchman"), _pm("soldier")):
                if not rng.rn2(3):
                    # a random polearm -- the rn1 range holds the lance
                    # and the dwarvish mattock, which use other skills
                    while True:
                        w1 = rng.rn1(
                            int(O.BEC_DE_CORBIN) - int(O.PARTISAN) + 1,
                            int(O.PARTISAN),
                        )
                        if OBJECTS[w1].subtyp == Skill.P_POLEARMS:
                            break
                    w2 = int(O.DAGGER) if rng.rn2(2) else int(O.KNIFE)
                else:
                    w1 = int(O.SPEAR) if rng.rn2(2) else int(O.SHORT_SWORD)
            elif mm == _pm("sergeant"):
                w1 = int(O.FLAIL) if rng.rn2(2) else int(O.MACE)
            elif mm == _pm("lieutenant"):
                w1 = int(O.BROADSWORD) if rng.rn2(2) else int(O.LONG_SWORD)
            elif mm in (_pm("captain"), _pm("watch captain")):
                w1 = int(O.LONG_SWORD) if rng.rn2(2) else int(O.SILVER_SABER)
            else:
                if not rng.rn2(4):
                    w1 = int(O.DAGGER)
                if not rng.rn2(7):
                    w2 = int(O.SPEAR)
            if w1:
                mongets(world, rng, mon, w1)
            if not w2 and w1 != int(O.DAGGER) and not rng.rn2(4):
                w2 = int(O.KNIFE)
            if w2:
                mongets(world, rng, mon, w2)
        elif is_elf(ptr):
            if rng.rn2(2):
                mongets(
                    world,
                    rng,
                    mon,
                    int(O.ELVEN_MITHRIL_COAT) if rng.rn2(2) else int(O.ELVEN_CLOAK),
                )
            if rng.rn2(2):
                mongets(world, rng, mon, int(O.ELVEN_LEATHER_HELM))
            elif not rng.rn2(4):
                mongets(world, rng, mon, int(O.ELVEN_BOOTS))
            if rng.rn2(2):
                mongets(world, rng, mon, int(O.ELVEN_DAGGER))
            kit = rng.rn2(3)
            if kit == 0:
                if not rng.rn2(4):
                    mongets(world, rng, mon, int(O.ELVEN_SHIELD))
                if rng.rn2(3):
                    mongets(world, rng, mon, int(O.ELVEN_SHORT_SWORD))
                mongets(world, rng, mon, int(O.ELVEN_BOW))
                initthrow(world, rng, mon, int(O.ELVEN_ARROW), 12)
            elif kit == 1:
                mongets(world, rng, mon, int(O.ELVEN_BROADSWORD))
                if rng.rn2(2):
                    mongets(world, rng, mon, int(O.ELVEN_SHIELD))
            else:
                if rng.rn2(2):
                    mongets(world, rng, mon, int(O.ELVEN_SPEAR))
                    mongets(world, rng, mon, int(O.ELVEN_SHIELD))
            if mm == PM_ELVEN_MONARCH:
                if rng.rn2(3):
                    mongets(world, rng, mon, int(O.PICK_AXE))
                if not rng.rn2(50):
                    mongets(world, rng, mon, int(O.CRYSTAL_BALL))
        elif ptr.msound == MS_PRIEST or _quest_role(ptr) == _pm("cleric"):
            # C: mace of random enchantment, half of them cursed
            mace = mksobj(world, rng, int(O.MACE), False, False)
            mace.spe = rng.rnd(3)
            if not rng.rn2(2):
                curse(mace)
            addinv(world, mon.id, mace)
        elif mm == _pm("ninja"):
            mongets(
                world,
                rng,
                mon,
                int(O.SHURIKEN) if rng.rn2(4) else int(O.DART),
            )
            mongets(
                world,
                rng,
                mon,
                int(O.SHORT_SWORD) if rng.rn2(4) else int(O.AXE),
            )
        elif ptr.msound == MS_GUARDIAN:
            _quest_guardian_kit(world, rng, mon, mm)
    elif ptr.mlet == S_ANGEL:
        if humanoid(ptr):
            # C: "create minion stuff; bypass mongets"
            typ = int(O.LONG_SWORD) if rng.rn2(3) else int(O.SILVER_MACE)
            weapon = mksobj(world, rng, typ, False, False)
            # C: `(!rn2(20) || is_lord(ptr)) && sgn(maligntyp) ==
            # A_LAWFUL` -> oname(otmp, "Sunsword"/"Demonbane"); no
            # artifacts here, but the roll stays in the sequence
            rng.rn2(20)
            bless(weapon)
            weapon.oerodeproof = True
            weapon.spe = rng.rn2(4)
            if typ == int(O.SILVER_MACE):
                weapon.spe += 3
            addinv(world, mon.id, weapon)
            shield = mksobj(
                world,
                rng,
                int(O.SHIELD_OF_REFLECTION) if not rng.rn2(4) else int(O.LARGE_SHIELD),
                False,
                False,
            )
            shield.oerodeproof = True
            shield.spe = 0
            addinv(world, mon.id, shield)
    elif ptr.mlet == S_HUMANOID:
        if mm == _pm("hobbit"):
            kit = rng.rn2(3)
            if kit == 0:
                mongets(world, rng, mon, int(O.DAGGER))
            elif kit == 1:
                mongets(world, rng, mon, int(O.ELVEN_DAGGER))
            else:
                mongets(world, rng, mon, int(O.SLING))
                initthrow(
                    world,
                    rng,
                    mon,
                    int(O.FLINT) if not rng.rn2(4) else int(O.ROCK),
                    6,
                )
            if not rng.rn2(10):
                mongets(world, rng, mon, int(O.ELVEN_MITHRIL_COAT))
            if not rng.rn2(10):
                mongets(world, rng, mon, int(O.DWARVISH_CLOAK))
        elif is_dwarf(ptr):
            if rng.rn2(7):
                mongets(world, rng, mon, int(O.DWARVISH_CLOAK))
            if rng.rn2(7):
                mongets(world, rng, mon, int(O.IRON_SHOES))
            if not rng.rn2(4):
                mongets(world, rng, mon, int(O.DWARVISH_SHORT_SWORD))
                if rng.rn2(2):
                    mongets(world, rng, mon, int(O.DWARVISH_MATTOCK))
                else:
                    mongets(
                        world,
                        rng,
                        mon,
                        int(O.AXE) if rng.rn2(2) else int(O.DWARVISH_SPEAR),
                    )
                    mongets(world, rng, mon, int(O.DWARVISH_ROUNDSHIELD))
                mongets(world, rng, mon, int(O.DWARVISH_IRON_HELM))
                if not rng.rn2(3):
                    mongets(world, rng, mon, int(O.DWARVISH_MITHRIL_COAT))
            else:
                mongets(
                    world,
                    rng,
                    mon,
                    int(O.PICK_AXE) if not rng.rn2(3) else int(O.DAGGER),
                )
    elif ptr.mlet == S_KOP:
        # C: Keystone Kops with cream pies to throw [MRS]
        if not rng.rn2(4):
            initthrow(world, rng, mon, int(O.CREAM_PIE), 2)
        if not rng.rn2(3):
            mongets(world, rng, mon, int(O.CLUB) if rng.rn2(2) else int(O.RUBBER_HOSE))
    elif ptr.mlet == S_ORC:
        if rng.rn2(2):
            mongets(world, rng, mon, int(O.ORCISH_HELM))
        kind = (
            mm
            if mm != PM_ORC_CAPTAIN
            else (PM_MORDOR_ORC if rng.rn2(2) else PM_URUK_HAI)
        )
        if kind == PM_MORDOR_ORC:
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.SCIMITAR))
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.ORCISH_SHIELD))
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.KNIFE))
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.ORCISH_CHAIN_MAIL))
        elif kind == PM_URUK_HAI:
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.ORCISH_CLOAK))
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.ORCISH_SHORT_SWORD))
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.IRON_SHOES))
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.ORCISH_BOW))
                initthrow(world, rng, mon, int(O.ORCISH_ARROW), 12)
            if not rng.rn2(3):
                mongets(world, rng, mon, int(O.URUK_HAI_SHIELD))
        else:
            if mm != PM_ORC_SHAMAN and rng.rn2(2):
                mongets(
                    world,
                    rng,
                    mon,
                    (
                        int(O.ORCISH_DAGGER)
                        if mm == _pm("goblin") or rng.rn2(2) == 0
                        else int(O.SCIMITAR)
                    ),
                )
    elif ptr.mlet == S_OGRE:
        # a tyrant is likelier to have the axe than a plain ogre
        chance = (
            3 if mm == _pm("ogre tyrant") else 6 if mm == _pm("ogre leader") else 12
        )
        if not rng.rn2(chance):
            mongets(world, rng, mon, int(O.BATTLE_AXE))
        else:
            mongets(world, rng, mon, int(O.CLUB))
    elif ptr.mlet == S_TROLL:
        if not rng.rn2(2):
            polearm = rng.rn2(4)
            mongets(
                world,
                rng,
                mon,
                (
                    int(O.RANSEUR),
                    int(O.PARTISAN),
                    int(O.GLAIVE),
                    int(O.SPETUM),
                )[polearm],
            )
    elif ptr.mlet == S_KOBOLD:
        if not rng.rn2(4):
            initthrow(world, rng, mon, int(O.DART), 12)
    elif ptr.mlet == S_CENTAUR:
        if rng.rn2(2):
            if ptr.pmnames[2] == "forest centaur":
                mongets(world, rng, mon, int(O.BOW))
                initthrow(world, rng, mon, int(O.ARROW), 12)
            else:
                mongets(world, rng, mon, int(O.CROSSBOW))
                initthrow(world, rng, mon, int(O.CROSSBOW_BOLT), 12)
    elif ptr.mlet == S_WRAITH:
        mongets(world, rng, mon, int(O.KNIFE))
        mongets(world, rng, mon, int(O.LONG_SWORD))
    elif ptr.mlet == S_ZOMBIE:
        if not rng.rn2(4):
            mongets(world, rng, mon, int(O.LEATHER_ARMOR))
        if not rng.rn2(4):
            mongets(world, rng, mon, int(O.KNIFE) if rng.rn2(3) else int(O.SHORT_SWORD))
    elif ptr.mlet == S_LIZARD:
        if mm == _pm("salamander"):
            mongets(
                world,
                rng,
                mon,
                (
                    int(O.SPEAR)
                    if rng.rn2(7)
                    else (int(O.TRIDENT) if rng.rn2(3) else int(O.STILETTO))
                ),
            )
    elif ptr.mlet == S_DEMON:
        if mm == _pm("balrog"):
            mongets(world, rng, mon, int(O.BULLWHIP))
            mongets(world, rng, mon, int(O.BROADSWORD))
        elif mm == _pm("Orcus"):
            mongets(world, rng, mon, int(O.WAN_DEATH))  # the Wand of Orcus
        elif mm == _pm("horned devil"):
            mongets(world, rng, mon, int(O.TRIDENT) if rng.rn2(4) else int(O.BULLWHIP))
        elif mm == _pm("Dispater"):
            mongets(world, rng, mon, int(O.WAN_STRIKING))
        elif mm == _pm("Yeenoghu"):
            mongets(world, rng, mon, int(O.FLAIL))
        # C: "prevent djinn and mail daemons from leaving objects when
        # they vanish" -- a real demon falls through to the general case
        if is_demon(ptr):
            _general_weapon(world, rng, mon, ptr)
    else:
        _general_weapon(world, rng, mon, ptr)

    # C 570-571: `if ((int) mtmp->m_lev > rn2(75)) (void) mongets(mtmp,
    # rnd_offensive_item(mtmp));` -- the gate roll comes first, then the
    # picker's own draws (core.muse), then mongets (which ignores the
    # picker's 0 = "nothing" answer).
    if mon.m_lev > rng.rn2(75):
        mongets(world, rng, mon, muse.rnd_offensive_item(world, rng, mon))


def _general_weapon(world: World, rng, mon: Monster, ptr: PerMonst) -> None:
    """C: m_initweap's ``default:`` case -- "some chance of getting
    some type of weapon for normal monsters": ``rnd(14 - 2*bias)``
    against the six-row table, with strong monsters getting the heavy
    version of each row and weak ones the thrown version.
    """
    bias = (1 if is_lord(ptr) else 0) + 2 * (1 if is_prince(ptr) else 0)
    bias += 1 if extra_nasty(ptr) else 0
    roll = rng.rnd(14 - 2 * bias)
    strong = strongmonst(ptr)
    if roll == 1:
        if strong:
            mongets(world, rng, mon, int(O.BATTLE_AXE))
        else:
            initthrow(world, rng, mon, int(O.DART), 12)
    elif roll == 2:
        if strong:
            mongets(world, rng, mon, int(O.TWO_HANDED_SWORD))
        else:
            mongets(world, rng, mon, int(O.CROSSBOW))
            initthrow(world, rng, mon, int(O.CROSSBOW_BOLT), 12)
    elif roll == 3:
        mongets(world, rng, mon, int(O.BOW))
        initthrow(world, rng, mon, int(O.ARROW), 12)
    elif roll == 4:
        if strong:
            mongets(world, rng, mon, int(O.LONG_SWORD))
        else:
            initthrow(world, rng, mon, int(O.DAGGER), 3)
    elif roll == 5:
        if strong:
            mongets(world, rng, mon, int(O.LUCERN_HAMMER))
        else:
            mongets(world, rng, mon, int(O.AKLYS))


def _quest_guardian_kit(world: World, rng, mon: Monster, mm: int) -> None:
    """C: m_initweap's ``MS_GUARDIAN`` half -- the quest guardians'
    starting kits.  The ``switch`` groups are kept as C has them: the
    three scholarly guardians (a dagger, light armour, boots, a healing
    potion), the four fighters (a sword, mail, boots, a cloak and
    sometimes a bow) and the three one-off kits.
    """
    scholar = _SCHOLAR_GUARDIANS
    fighter = _FIGHTER_GUARDIANS
    if mm in scholar:
        if rng.rn2(2):
            mongets(world, rng, mon, int(O.DAGGER) if rng.rn2(3) else int(O.KNIFE))
        if rng.rn2(5):
            mongets(
                world,
                rng,
                mon,
                int(O.LEATHER_JACKET) if rng.rn2(3) else int(O.LEATHER_CLOAK),
            )
        if rng.rn2(3):
            mongets(
                world, rng, mon, int(O.LOW_BOOTS) if rng.rn2(3) else int(O.HIGH_BOOTS)
            )
        if rng.rn2(3):
            mongets(world, rng, mon, int(O.POT_HEALING))
    elif mm in fighter:
        mongets(
            world, rng, mon, int(O.LONG_SWORD) if rng.rn2(3) else int(O.SHORT_SWORD)
        )
        mongets(
            world, rng, mon, int(O.CHAIN_MAIL) if rng.rn2(3) else int(O.LEATHER_ARMOR)
        )
        if rng.rn2(2):
            mongets(
                world, rng, mon, int(O.LOW_BOOTS) if rng.rn2(2) else int(O.HIGH_BOOTS)
            )
        if not rng.rn2(3):
            mongets(world, rng, mon, int(O.LEATHER_CLOAK))
        if not rng.rn2(3):
            mongets(world, rng, mon, int(O.BOW))
            initthrow(world, rng, mon, int(O.ARROW), 12)
    elif mm == _pm("hunter"):
        mongets(world, rng, mon, int(O.SHORT_SWORD) if rng.rn2(3) else int(O.DAGGER))
        if rng.rn2(2):
            mongets(
                world,
                rng,
                mon,
                int(O.LEATHER_JACKET) if rng.rn2(2) else int(O.LEATHER_ARMOR),
            )
        mongets(world, rng, mon, int(O.BOW))
        initthrow(world, rng, mon, int(O.ARROW), 12)
    elif mm == _pm("thug"):
        mongets(world, rng, mon, int(O.CLUB))
        mongets(world, rng, mon, int(O.DAGGER) if rng.rn2(3) else int(O.KNIFE))
        if rng.rn2(2):
            mongets(world, rng, mon, int(O.LEATHER_GLOVES))
        mongets(
            world,
            rng,
            mon,
            int(O.LEATHER_JACKET) if rng.rn2(2) else int(O.LEATHER_ARMOR),
        )
    elif mm == _pm("neanderthal"):
        mongets(world, rng, mon, int(O.CLUB))
        mongets(world, rng, mon, int(O.LEATHER_ARMOR))


def initthrow(world: World, rng, mon: Monster, otyp: int, oquan: int) -> None:
    """Give a monster a bundle of ammo (C: makemon.c#m_initthrow):
    ``rn1(oquan, 3)`` of them, in one stack."""
    from .invent import addinv  # local import: the makemon <- mkobj cycle
    from .mkobj import mksobj, weight  # local import: the mkobj cycle

    item = mksobj(world, rng, otyp, True, False)
    item.quan = rng.rn1(oquan, 3)
    item.owt = weight(world, item)
    # C makemon.c 155-156: an orcish arrow is poisoned
    if otyp == int(OType.ORCISH_ARROW.value):
        item.opoisoned = True
    addinv(world, mon.id, item)


def initinv(world: World, rng, mon: Monster) -> None:
    """The class-specific extras on top of the weapon kit (C:
    makemon.c#m_initinv, 588-833): a soldier's armour (aimed at the AC
    the species is supposed to have), a shopkeeper's key and stock, a
    priest's robe and purse, a nymp's mirror, a giant's gems, a
    leprechaun's gold, a gnome's candle.

    The same C order and the same draws.  Skipped (each named):
    ``Is_rogue_level()``; the quantmech's Schroedinger box's rot timer
    (the box and its cat are built, the corpse simply never rots); the
    gnome's ``begin_burn`` (no lamp system).  The two muse.c tails
    (``rnd_defensive_item`` / ``rnd_misc_item``, C 826-829) land
    through core.muse.
    """
    from . import muse  # local import: muse reads worn / props
    from .invent import addinv  # local import: the makemon <- mkobj cycle
    from .mkobj import (  # local import: the mkobj cycle
        add_to_container,
        curse,
        mksobj,
        set_corpsenm,
        weight,
    )
    from .worn import arm_bonus  # local import: worn imports invent

    ptr = mon.mdata
    assert ptr is not None
    mm = ptr.pmidx

    if ptr.mlet == S_HUMAN:
        if is_mercenary(ptr):
            # C: the armour is chosen to approximate the species' AC
            mac = {
                _pm("guard"): -1,
                _pm("soldier"): 3,
                _pm("sergeant"): 0,
                _pm("lieutenant"): -2,
                _pm("captain"): -3,
                _pm("watchman"): 3,
                _pm("watch captain"): -2,
            }.get(mm, 0)

            def add_ac(item: Optional[Item]) -> None:
                nonlocal mac
                if item is not None:
                    mac += arm_bonus(item)

            # round 1: body armour
            if mac < -1 and rng.rn2(5):
                add_ac(
                    mongets_item(
                        world,
                        rng,
                        mon,
                        int(O.PLATE_MAIL) if rng.rn2(5) else int(O.CRYSTAL_PLATE_MAIL),
                    )
                )
            elif mac < 3 and rng.rn2(5):
                add_ac(
                    mongets_item(
                        world,
                        rng,
                        mon,
                        int(O.SPLINT_MAIL) if rng.rn2(3) else int(O.BANDED_MAIL),
                    )
                )
            elif rng.rn2(5):
                add_ac(
                    mongets_item(
                        world,
                        rng,
                        mon,
                        int(O.RING_MAIL) if rng.rn2(3) else int(O.STUDED_LEATHER_ARMOR),
                    )
                )
            else:
                add_ac(mongets_item(world, rng, mon, int(O.LEATHER_ARMOR)))
            # round 2: helmets
            if mac < 10 and rng.rn2(3):
                add_ac(mongets_item(world, rng, mon, int(O.HELMET)))
            elif mac < 10 and rng.rn2(2):
                add_ac(mongets_item(world, rng, mon, int(O.DENTED_POT)))
            # round 3: shields
            if mac < 10 and rng.rn2(3):
                add_ac(mongets_item(world, rng, mon, int(O.SMALL_SHIELD)))
            elif mac < 10 and rng.rn2(2):
                add_ac(mongets_item(world, rng, mon, int(O.LARGE_SHIELD)))
            # round 4: boots
            if mac < 10 and rng.rn2(3):
                add_ac(mongets_item(world, rng, mon, int(O.LOW_BOOTS)))
            elif mac < 10 and rng.rn2(2):
                add_ac(mongets_item(world, rng, mon, int(O.HIGH_BOOTS)))
            # round 5: gloves or a cloak
            if mac < 10 and rng.rn2(3):
                add_ac(mongets_item(world, rng, mon, int(O.LEATHER_GLOVES)))
            elif mac < 10 and rng.rn2(2):
                add_ac(mongets_item(world, rng, mon, int(O.LEATHER_CLOAK)))

            if mm == _pm("watch captain"):
                pass  # C: "better weapon rather than extra gear here"
            elif mm == _pm("watchman"):
                if rng.rn2(3):  # most watchmen carry a whistle
                    mongets(world, rng, mon, int(O.TIN_WHISTLE))
            elif mm == _pm("guard"):
                # C: the vault guard's whistle is cursed
                whistle = mksobj(world, rng, int(O.TIN_WHISTLE), True, False)
                curse(whistle)
                addinv(world, mon.id, whistle)
            else:  # soldiers and their officers
                if not rng.rn2(3):
                    mongets(world, rng, mon, int(O.K_RATION))
                if not rng.rn2(2):
                    mongets(world, rng, mon, int(O.C_RATION))
                if mm != _pm("soldier") and not rng.rn2(3):
                    mongets(world, rng, mon, int(O.BUGLE))
        elif mm == _pm("shopkeeper"):
            mongets(world, rng, mon, int(O.SKELETON_KEY))
            # C: a fall-through ladder -- the deeper the case, the more
            purse = rng.rn2(4)
            if purse == 0:
                mongets(world, rng, mon, int(O.WAN_MAGIC_MISSILE))
            if purse <= 1:
                mongets(world, rng, mon, int(O.POT_EXTRA_HEALING))
            if purse <= 2:
                mongets(world, rng, mon, int(O.POT_HEALING))
            mongets(world, rng, mon, int(O.WAN_STRIKING))
        elif ptr.msound == MS_PRIEST or _quest_role(ptr) == _pm("cleric"):
            mongets(
                world,
                rng,
                mon,
                (
                    int(O.ROBE)
                    if rng.rn2(7)
                    else (
                        int(O.CLOAK_OF_PROTECTION)
                        if rng.rn2(3)
                        else int(O.CLOAK_OF_MAGIC_RESISTANCE)
                    )
                ),
            )
            mongets(world, rng, mon, int(O.SMALL_SHIELD))
            mkmonmoney(world, rng, mon, rng.rn1(10, 20))
        elif _quest_role(ptr) == _pm("monk"):
            mongets(
                world,
                rng,
                mon,
                int(O.ROBE) if rng.rn2(11) else int(O.CLOAK_OF_MAGIC_RESISTANCE),
            )
    elif ptr.mlet == S_NYMPH:
        if not rng.rn2(2):
            mongets(world, rng, mon, int(O.MIRROR))
        if not rng.rn2(2):
            mongets(world, rng, mon, int(O.POT_OBJECT_DETECTION))
    elif ptr.mlet == S_GIANT:
        if mm == _pm("minotaur"):
            if not rng.rn2(8):
                mongets(world, rng, mon, int(O.WAN_DIGGING))
        elif is_giant(ptr):
            # a giant's purse of gems, one stack per point of half level
            for _ in range(rng.rn2(mon.m_lev // 2)):
                gems = mksobj(
                    world,
                    rng,
                    rnd_class_int(
                        world,
                        rng,
                        int(O.DILITHIUM_CRYSTAL),
                        int(O.LUCKSTONE) - 1,
                    ),
                    False,
                    False,
                )
                gems.quan = rng.rn1(2, 3)
                gems.owt = weight(world, gems)
                addinv(world, mon.id, gems)
    elif ptr.mlet == S_WRAITH:
        if mm == PM_NAZGUL:
            ring = mksobj(world, rng, int(O.RIN_INVISIBILITY), False, False)
            curse(ring)
            addinv(world, mon.id, ring)
    elif ptr.mlet == S_LICH:
        if mm == _pm("master lich") and not rng.rn2(13):
            mongets(
                world,
                rng,
                mon,
                int(O.ATHAME) if rng.rn2(7) else int(O.WAN_NOTHING),
            )
        elif mm == _pm("arch-lich") and not rng.rn2(3):
            staff = mksobj(
                world,
                rng,
                int(O.ATHAME) if rng.rn2(3) else int(O.QUARTERSTAFF),
                True,
                not rng.rn2(13),  # C: artif = rn2(13) == 0
            )
            if staff.spe < 2:
                staff.spe = rng.rnd(3)
            if not rng.rn2(4):
                staff.oerodeproof = True
            addinv(world, mon.id, staff)
    elif ptr.mlet == S_MUMMY:
        if rng.rn2(7):
            mongets(world, rng, mon, int(O.MUMMY_WRAPPING))
    elif ptr.mlet == S_QUANTMECH:
        if not rng.rn2(20) and mm == _pm("quantum mechanic"):
            # C: Schroedinger's box -- a large box with a house cat
            # corpse in it (the rot timer is the timeout system's)
            box = mksobj(world, rng, int(O.LARGE_BOX), False, False)
            cat = mksobj(world, rng, int(O.CORPSE), True, False)
            box.spe = 1  # the flag for a special Schroedinger's box
            set_corpsenm(world, cat, _pm("housecat"))
            add_to_container(world, box, cat, rng)
            box.owt = weight(world, box)
            addinv(world, mon.id, box)
    elif ptr.mlet == S_LEPRECHAUN:
        mkmonmoney(world, rng, mon, rng.d(rules.level_difficulty(world), 30))
    elif ptr.mlet == S_DEMON:
        # C: these don't have AT_WEAP, so m_initweap is never called
        if mm == _pm("ice devil") and not rng.rn2(4):
            mongets(world, rng, mon, int(O.SPEAR))
        elif mm == _pm("Asmodeus"):
            mongets(world, rng, mon, int(O.WAN_COLD))
            mongets(world, rng, mon, int(O.WAN_FIRE))
    elif ptr.mlet == S_GNOME:
        if not rng.rn2(60):
            candle = mksobj(
                world,
                rng,
                int(O.TALLOW_CANDLE) if rng.rn2(4) else int(O.WAX_CANDLE),
                True,
                False,
            )
            candle.quan = 1
            candle.owt = weight(world, candle)
            addinv(world, mon.id, candle)
            # C: begin_burn(candle) when the square is unlit -- no lamp
            # system yet

    # C: ordinary soldiers rarely have access to magic (or gold :-)
    if mm == _pm("soldier") and rng.rn2(13):
        return

    # C 826-829: the two muse.c tails -- `if (m_lev > rn2(50)) mongets(
    # rnd_defensive_item)` and `if (m_lev > rn2(100)) mongets(
    # rnd_misc_item)`.  The gate roll comes first, then the picker's own
    # draws (core.muse), then mongets.
    if mon.m_lev > rng.rn2(50):
        mongets(world, rng, mon, muse.rnd_defensive_item(world, rng, mon))
    if mon.m_lev > rng.rn2(100):
        mongets(world, rng, mon, muse.rnd_misc_item(world, rng, mon))
    if likes_gold(ptr) and not _has_gold(mon) and not rng.rn2(5):
        mkmonmoney(
            world,
            rng,
            mon,
            rng.d(rules.level_difficulty(world), 5 if mon.inventory else 10),
        )


def _has_gold(mon: Monster) -> bool:
    """C: findgold(mon->minvent) -- does the pack hold any coins?"""
    return any(it.oclass == int(ObjClass.COIN) for it in mon.inventory)


def _quest_role(ptr: PerMonst) -> int:
    """C: quest_mon_represents_role(ptr, pm) -- does this quest guardian
    stand in for that role's character class?  ``genus(mode=1)`` is
    exactly that mapping (mondata._GENUS_MAP plus the species rule), so
    the test is ``genus(ptr) == pm``.
    """
    return genus(ptr.pmidx, 1)


def mongets_item(world: World, rng, mon: Monster, otyp: int) -> Optional[Item]:
    """``mongets`` that answers the item (C: m_initinv's ``otmp =
    mongets(...)`` idiom -- the mercenary's ``add_ac(otmp)`` macro reads
    the armour's AC bonus as soon as it is made)."""
    item_id = mongets(world, rng, mon, otyp)
    if item_id is None:
        return None
    item = world.items.get(item_id)
    if item is None:
        return None
    return item


def rnd_class_int(world: World, rng, o_low: int, o_high: int) -> int:
    """C: rnd_class(o_low, o_high) -- re-exported from core.mkobj so a
    monster kit can pick a random object type (C calls it from
    m_initinv)."""
    from .mkobj import rnd_class  # local import: the mkobj cycle

    return rnd_class(world, rng, o_low, o_high)


def create_critters(
    world: World,
    rng,
    cnt: int,
    mptr: Optional[PerMonst] = None,
    neverask: bool = False,
) -> bool:
    """Make up to `cnt` monsters at the hero's feet (C:
    makemon.c#create_critters, 1553-1590 -- "used for wand/scroll/
    spell of create monster").

    Answers C's ``known``: TRUE once a created monster is visible to
    the hero (C: ``canseemon(mon) && (M_AP_TYPE == M_AP_NOTHING ||
    M_AP_TYPE == M_AP_MONSTER)`` -- a non-mimic -- or the sensemon
    arm).
    SKIP: makemon.c 1568-1574 — needs wizard — the create_particular() prompting loop (no wizard mode; `neverask` is accepted and ignored)

    SKIP: makemon.c 1576-1579 — needs underwater — the u.uinwater aquatic-detour arm (find a square for a giant eel and start from there; the port has no underwater state) -- so every critter asks makemon for the hero's own square, and makemon's byyou enexto moves it to an adjacent one (the Wave-49 light fact).

    The per-critter ``known`` gate reads the port's canspotmon
    stand-in (``display.mon_visible`` -- scrolls' and detect's
    pattern; imported lazily because the display layer reads the
    vision matrix).  C's M_AP_TYPE mimic check is moot: the port has
    no mimics."""
    from .display import mon_visible  # local import: display reads vision

    known = False
    hero = world.hero_or_none
    if hero is None:
        return False
    for _ in range(cnt):
        mon = makemon(world, rng, mptr, hero.pos, NO_MM_FLAGS)
        if mon is None:
            continue  # C: the makemon NULL -- "try again"
        if mon_visible(world, mon):
            known = True
    return known


def grow_up(
    world: World,
    mon: Monster,
    victim: Optional[Monster] = None,
    rng=None,
) -> Tuple[Optional[PerMonst], List[Event]]:
    """C: makemon.c#grow_up (2050-2178) -- a monster earned experience
    and gains hit points; it may also grow into a bigger monster (baby
    to adult, soldier to sergeant).  Returns ``(ptr, events)`` -- C's
    ``struct permonst *`` (NULL when the monster dies of the growth,
    C 2132) and the port's event list (the C 2127-2129 / 2133-2152
    pline stream -- the producer→event convention, the
    ``_m_consume_obj`` shape: the caller walks the events).

    `victim` is C's second parameter: the monster the eater KILLED (the
    growth-from-a-kill arm) or None (the wraith-corpse / royal-jelly arm
    -- C's ``grow_up(mtmp, (struct monst *)0)``).

    The draws stay at C's call sites (C 2095-2103): the victim arm
    spends ``rnd(victim.m_lev + 1)`` then ``rn2(max_increase)`` (the
    latter only when max_increase > 1); the corpse / jelly arm spends
    ``rnd(8)``.  A no-rng caller on a draw path raises (the standing
    SeqRng tripwire convention).

    NAMED DIVERGENCE (C 2154-2155): the ``mtmp->cham == oldtype &&
    is_shapeshifter`` arm (the vampire growing into a vampire lord keeps
    its weak form) is NOT ported -- the port has no per-monster `cham`
    field (the standing cham-field divergence, monst.h 228-230).  C's
    ``newsym`` (2156) and ``update_inventory`` (2161-2162) are display /
    window no-ops in the port (the standing convention).  C's 2125-2132
    G_GENOD death arm marks the grower dead directly (the port has no
    forced-kill death hook; the mstoning arm's shape is the precedent).
    """
    events: List[Event] = []
    ptr = mon.mdata
    if ptr is None:
        # C: a flat-stat demo monster has no mons[] row to grow from --
        # C's grow_up always reads a real row; the port answers C's
        # NULL (the demo's standing no-row rule).
        return None, events
    # C 2059-2060: DEADMONSTER -- the monster died after the kill but
    # before this call (the gas-spore arm); no growth.
    if not mon.alive:
        return None, events
    # C 2065-2067: the new type -- the royal-jelly arm (a killer bee
    # with NO victim becomes a queen) or the table's next form.
    oldtype = monsndx(ptr)
    if oldtype == PM_KILLER_BEE and victim is None:
        newtype = PM_QUEEN_BEE
    else:
        newtype = little_to_big(oldtype)
    newrow = MONS[newtype]
    assert newrow is not None
    # C 2074-2106: the growth limits (the victim arm vs the corpse arm)
    if victim is not None:
        # C 2082-2088: the HP threshold
        hp_threshold = mon.m_lev * 8
        if not mon.m_lev:
            hp_threshold = 4
        elif is_golem(ptr):
            hp_threshold = ((mon.max_hp // 10) + 1) * 10 - 1
        elif is_home_elemental(ptr):
            hp_threshold *= 3
        # C 2089-2092: the level limit (adj_lev's shape + the grow-up
        # row's level)
        lev_limit = 3 * ptr.mlevel // 2
        if oldtype != newtype and newrow.mlevel > lev_limit:
            lev_limit = newrow.mlevel
        # C 2095-2098: the hit-point gain (the victim's level die)
        max_increase = _rnd(rng, victim.m_lev + 1)
        if mon.max_hp + max_increase > hp_threshold + 1:
            max_increase = max(hp_threshold + 1 - mon.max_hp, 0)
        cur_increase = _rn2(rng, max_increase) if max_increase > 1 else 0
    else:
        # C 2103-2105: the wraith-corpse / royal-jelly arm -- always up
        # a level unless already at the cap (rnd(8), no threshold)
        max_increase = cur_increase = _rnd(rng, 8)
        hp_threshold = 0
        lev_limit = 50

    # C 2108-2111: the hit points move; the level only if the threshold
    # was passed.
    mon.max_hp += max_increase
    mon.hp += cur_increase
    if mon.max_hp <= hp_threshold:
        return ptr, events

    # C 2113-2118: the level-limit floors
    if is_mplayer(ptr):
        lev_limit = 30
    elif lev_limit < 5:
        lev_limit = 5
    elif lev_limit > 49:
        lev_limit = 50 if ptr.mlevel > 49 else 49

    # C 2120-2163: the level-up and the possible form change
    mon.m_lev += 1
    if mon.m_lev >= newrow.mlevel and newtype != oldtype:
        ptr = newrow
        # C 2123: the new form may force a gender change
        fem = False if is_male(ptr) else True if is_female(ptr) else mon.female
        if world.mon_state.mvitals[newtype].mvflags & G_GENOD:
            # C 2125-2132: a genocided growth form KILLS the grower
            # (G_EXTINCT is allowed -- C's own comment).  C's
            # canspotmon-gated "expires / dies" line runs here too
            # (the standing canspotmon == can_see reading); the port
            # marks the grower dead directly (no forced-kill hook).
            if can_see(world, mon.pos):
                word = "expires" if nonliving(ptr) else "dies"
                events.append(
                    MessageEvent(
                        f"As {mon.name} grows up into {an(monname(ptr))}, "
                        f"it {word}!"
                    )
                )
            mon.mdata = ptr  # C 2130: set_mon_data (keeps mvitals true)
            mon.mnum = newtype
            mon.name = monname(ptr)
            mon.alive = False  # C 2131: mondied -> the port's direct mark
            return None, events
        if can_see(world, mon.pos):
            # C 2133-2152: the growth line.  The port's rendering: the
            # old name + the new (the standing pline_mon / YMonnam
            # divergence); the verb is C's (changes into / becomes /
            # grows up into).  C's buf / gender word ("male ") rides
            # `an()`'s article of the new name -- a documented
            # simplification of C's Sprintf.
            old_name = mon.name
            if fem != mon.female:
                verb = "changes into"
            elif humanoid(ptr):
                verb = "becomes"
            else:
                verb = "grows up into"
            events.append(MessageEvent(f"The {old_name} {verb} {an(monname(ptr))}!"))
        # C 2154-2155: the cham arm -- NAMED DIVERGENCE (no cham field)
        # C 2156: newsym -- display no-op
        # C 2157: lev_limit = m_lev (never undo the increment)
        lev_limit = mon.m_lev
        # C 2159: the gender write (C 2161-2162's leash window update is
        # a window no-op in the port)
        mon.female = fem

    # C 2165-2175: the sanity checks
    if mon.m_lev > lev_limit:
        mon.m_lev -= 1
        if mon.max_hp == hp_threshold + 1:
            mon.max_hp -= 1
    if mon.max_hp > 50 * 8:
        mon.max_hp = 50 * 8
    if mon.hp > mon.max_hp:
        mon.hp = mon.max_hp

    # C 2153: set_mon_data -- the port writes mdata / mnum directly
    # (set_mon_data prorates movement, which grow_up does not touch).
    mon.mdata = ptr
    mon.mnum = monsndx(ptr)
    mon.name = monname(ptr)
    return ptr, events


# ------------------------------------------------------------
# groups, cloning, un-creation (PLAN-MAKEMON.md phase F, Wave 146)
# ------------------------------------------------------------


def _init_groups(
    world: World,
    rng,
    mon: Monster,
    ptr: PerMonst,
    mmflags: MmFlags,
    lev: int,
) -> None:
    """The funnel's group gate (C: makemon.c 1430-1439):

    - G_SGROUP + ``rn2(2)``  -> the small group (C's m_initsgrp, n=3);
    - G_LGROUP: ``rn2(3)`` -> the large group (m_initlgrp, n=10),
      otherwise the small one.

    The two dice are spent in C's order, and the group members' own
    makemon calls pass MM_NOGRP so a nested group never spawns.
    """
    if ptr.geno & G_SGROUP and _rn2(rng, 2):
        initgrp(world, rng, mon, mon.pos, 3, mmflags, lev)
    elif ptr.geno & G_LGROUP:
        if _rn2(rng, 3):
            initgrp(world, rng, mon, mon.pos, 10, mmflags, lev)
        else:
            initgrp(world, rng, mon, mon.pos, 3, mmflags, lev)


def initgrp(
    world: World,
    rng,
    mon: Monster,
    pos: Pos,
    n: int,
    mmflags: MmFlags,
    lev: Optional[int] = None,
) -> None:
    """C: makemon.c#m_initgrp (78-145) -- make a group just like `mon`.

    `pos` is C's (x, y) origin; the C 29-30 macros m_initsgrp (n=3) /
    m_initlgrp (n=10) are the port's ``n`` argument.  The group count
    is ``rnd(n)`` (1-based), cut by the hero's level (C 106's tuning:
    /4 below level 3, /2 below 5) with a floor of 1 (C 113-114).  The
    C 103-120 HP-UX/DG-UX ``#ifdef`` debug arms are compiler-specific
    diagnostics and stay unported.

    Draws per member: ``enexto_gpflags``'s placement lottery, then the
    member's own ``makemon`` stream.  The peace_minded gate (C 125) is
    drawn for EVERY iteration (C's ``continue`` skips the placement,
    not the draw -- the SeqRng tripwire counts the draws); a
    peaceful-sounding row therefore never spawns a group.  The members
    are forced hostile (C 135-137: mpeaceful = FALSE / mavenge = 0 /
    set_malign; the port's mavenge is already False at spawn).

    The member's makemon runs on the CURRENT level (`lev` defaults to
    ``world.lev`` -- C's makemon has no level parameter); a group
    spawn during level GENERATION on a not-yet-current level is the
    generator's concern and passes MM_NOGRP.
    """
    cnt = _rnd(rng, n)
    # C 106: Tuning: cut down on swarming at low character levels [mrs]
    cnt //= 4 if world.hero_ulevel < 3 else (2 if world.hero_ulevel < 5 else 1)
    if not cnt:
        cnt += 1
    ptr = mon.mdata
    assert ptr is not None, "initgrp needs a table row (C: mtmp->data)"
    lev = world.lev if lev is None else lev
    for _ in range(cnt):
        # C 125-131: no groups of peaceful monsters -- the die is drawn
        # per iteration (the continue skips the placement, not the draw)
        if peace_minded(world, ptr, rng):
            continue
        spot = enexto_gpflags(world, rng, world.map, lev, pos, ptr, GP_AVOID_MONPOS)
        if spot is not None:
            member = makemon(world, rng, ptr, spot, mmflags | MmFlags.NOGRP, lev=lev)
            if member is not None:
                member.mpeaceful = False  # C 135
                # C 136: mon->mavenge = 0 -- the port's default is False
                # (a fresh monster never carries mavenge)
                set_malign(world, member)  # C 137


def clone_mon(
    world: World,
    mon: Monster,
    rng=None,
    pos: Optional[Pos] = None,
) -> Optional[Monster]:
    """C: makemon.c#clone_mon (836-944) -- split a monster in two.

    The C 845-847 population-control gate (``mhp <= 1`` or G_EXTINCT),
    the isok paranoia (856-860), the MON_AT / enexto adjacency (861-864),
    the struct copy (``replace(mon)`` -- the mextra extras do NOT clone:
    epri / eshk / edog are reset to None, the C 868's mextra = 0), the
    fresh id, the halved hit points (885-887: the clone keeps
    ``mhp // 2`` and the ORIGINAL keeps the odd point), the cleared
    mundetected / mtrapped / mleashed (the port has no mtrapped / mleashed
    field), the mon_track_clear (896), the place_monster (898 -- the port
    sets pos at construction; no separate map placement), the light
    source (899-901 -- no light-source machinery) and the christen arm
    (903-907 -- no given names yet) are all named in the code below.

    DIVERGENCES (each named at its site):

    - C 910-915's player-caused peaceful/tame lottery reads ``u.uluck``,
      which the port does not carry yet; the roll degenerates to a flat
      ``rn2(2)`` (C's ``max(2 + u.uluck, 2)`` is 2 for an unluckless
      hero -- the port's only reachable shape today).
    - C 916-939's isminion (emin) / tamedog (edog copy) arms: no emin
      field and the clone's edog is reset, so a pet clone arrives
      untamed (C's re-tame path needs the thrown-food obj the port does
      not carry); the pet lottery at 911-912 still runs (it is the
      observable that decides whether the clone stays tame at all).
    - C 941's newsym is a display no-op in the port.

    DRAW-FREE when the parent is not peaceful (C's 910 gate); the
    lottery die is spent only on a peaceful parent the hero caused.
    """
    # C 845-847: may be too weak or have been extinguished for population
    # control
    mndx = monsndx(mon.mdata) if mon.mdata is not None else -1
    if mon.hp <= 1 or (
        mon.mdata is not None and (world.mon_state.mvitals[mndx].mvflags & G_EXTINCT)
    ):
        return None
    # C 849-855: the preferred location, or the parent's own square
    if pos is None:
        pos = mon.pos
    # C 856-860: the isok paranoia -- the port's impossible() is a bare
    # out-of-bounds None (no impossible machinery)
    if not world.map.in_bounds(pos):
        return None
    # C 861-864: MON_AT is always true for the default square (the
    # parent stands on it); enexto moves the clone to a good adjacent
    # square.  C's enexto carries no gpflags -- the port's enexto() is
    # the no-flags form (GP_CHECKSCARY first, then without).
    # NAMED DIVERGENCE: the port's enexto never returns an OCCUPIED
    # square (its goodpos gate reads monster_at), so C's post-enexto
    # MON_AT re-check is vacuous here.
    if world.monster_at_lev(mon.lev, pos) is not None:
        near = enexto(world, rng, world.map, mon.lev, pos, mon.mdata)
        if near is None:
            return None
        pos = near
    # C 866-873: the struct copy + the fresh id.  The mextra extras are
    # reset (C 868: m2->mextra = 0) -- a clone is not a priest / shop /
    # pet extra carrier.
    clone = replace(mon, id=world.new_id("mon"), pos=pos, alive=True)
    clone.epri = None
    clone.eshk = None
    clone.edog = None
    # C 875-879: the per-monster state a clone does not carry
    clone.mundetected = False
    clone.mavenge = False
    clone.inventory = []  # C 878: objects don't clone
    # C 885-887: max HP the same, current HP halved; the ORIGINAL keeps
    # the odd point (the parent is guaranteed hp > 1 above, so both end
    # up with at least 1)
    clone.hp = mon.hp // 2
    mon.hp -= clone.hp
    # C 896: the clone shouldn't be reluctant to move on spots the
    # parent just moved on.  Local import: monmove imports makemon at
    # module level (the standing circular-import rule -- monmove's own
    # grow_up edge is a local import too).
    from .monmove import mon_track_clear

    mon_track_clear(clone)  # C: mon_track_clear(m2)
    world.actors[clone.id] = clone  # C 869-870: linked into fmon
    # C 898: place_monster -- the port's pos at construction IS the
    # placement.  C 899-901: the light source needs the light machinery.
    # C 902-907: the christen arm -- no given names yet.
    # C 910: svc.context.mon_moving -- the port has no svc context; the
    # lottery always runs (every clone in the port is player-caused
    # today -- the split potion / cube arms).
    if mon.mpeaceful:
        # C 910-915: not all clones caused by the player are tame or
        # peaceful.  DIVERGENCE: C reads u.uluck (max(2 + u.uluck, 2));
        # the port has no uluck, so the lottery is a flat rn2(2) (the
        # unluckless-hero shape).
        if clone.mtame:
            clone.mtame = clone.mtame if _rn2(rng, 2) else 0
        elif clone.mpeaceful:
            clone.mpeaceful = bool(_rn2(rng, 2))
    # C 916-939: the isminion / tamedog arms -- no emin field; the pet
    # clone arrives untamed (the edog was reset at the copy).
    # C 940: set_malign(m2)
    set_malign(world, clone)
    # C 941: newsym -- display no-op in the port
    return clone


def unmakemon(world: World, mon: Monster, mmflags: MmFlags = NO_MM_FLAGS) -> None:
    """C: makemon.c#unmakemon (1513-1539) -- the caller rejects
    makemon()'s result; ALWAYS returns None (C's NULL).

    The born-count decrement (1525-1527, the 255-suppression comment's
    reading) and the G_UNIQ extinction clear (1528-1529) are C's; the
    port's ``mon.mhp = 0`` mark (1531) and the mongone (1537 -- the
    port's direct ``alive = False`` mark, the same shape grow_up's
    G_GENOD arm uses) ride here.

    DIVERGENCE: C 1535's ``discard_minvent(mon, TRUE)`` -- un-creating
    any artifact the monster carried -- is NOT ported (no
    discard_minvent hook; the port has no artifacts).  A rejected
    monster keeps its pack in the port; the caller handles special items
    (C's own comment: the Amulet is not protected here).
    """
    if mon.mdata is None:
        return  # C: monsndx(mon->data) -- no row, no vitals
    countbirth = not (mmflags & MmFlags.NOCOUNTBIRTH)
    mndx = monsndx(mon.mdata)
    # C 1521-1527: if the count has reached the limit of 255, assume the
    # threshold had already been reached (further increments suppressed)
    if countbirth and 0 < world.mon_state.mvitals[mndx].born < 255:
        world.mon_state.mvitals[mndx].born -= 1
    # C 1528-1529: a unique's rejection clears its extinction
    if mon.mdata.geno & G_UNIQ:
        world.mon_state.mvitals[mndx].mvflags &= ~G_EXTINCT
    mon.hp = 0  # C 1531: let discard_minvent() know mon isn't kept
    # C 1532-1535: discard_minvent(mon, TRUE) -- NAMED DIVERGENCE (no
    # discard_minvent hook; the port has no artifacts)
    mon.alive = False  # C 1537: mongone(mon)
    if mon.wormno:
        from .worm import wormgone  # local import: worm imports this module

        wormgone(world, mon)  # C: m_detach's wormgone (mon.c 2791-2792)
    # C 1538: return (struct monst *) 0 -- the port returns None


# ------------------------------------------------------------
# set_mimic_sym (C: makemon.c 2392-2550) -- the mimic disguise
# ------------------------------------------------------------


def freemcorpsenm(mon: Monster) -> None:
    """C: freemcorpsenm (makemon.c 2378-2383) -- clear the named shape
    (the port has no mextra, so mcorpsenm always exists; has_mcorpsenm
    is the ``!= NON_PM`` test, mextra.h 234)."""
    if has_mcorpsenm(mon):
        mon.mcorpsenm = NON_PM


def has_mcorpsenm(mon: Monster) -> bool:
    """C: has_mcorpsenm (mextra.h 234) -- the monster's disguise names a
    shape (its MCORPSENM is not NON_PM)."""
    return mon.mcorpsenm != NON_PM


# C: makemon.c 2385-2390 -- the syms[] class table the default roll
# picks from (MAXOCLASSES twice = "a random class", then the per-class
# symbols, then the two S_MIMIC_DEF sentinels).
_SYMS = (
    int(ObjClass.RANDOM),
    int(ObjClass.RANDOM),
    int(ObjClass.RING),
    int(ObjClass.WAND),
    int(ObjClass.WEAPON),
    int(ObjClass.FOOD),
    int(ObjClass.COIN),
    int(ObjClass.SCROLL),
    int(ObjClass.POTION),
    int(ObjClass.ARMOR),
    int(ObjClass.AMULET),
    int(ObjClass.TOOL),
    int(ObjClass.ROCK),
    int(ObjClass.GEM),
    int(ObjClass.SPBOOK),
    int(S_MIMIC_DEF),
    int(S_MIMIC_DEF),
)

# C: makemon.c 2491-2494 -- the furnsyms[] table behind the
# MAXOCLASSES (random-class) roll.
_FURNSYMS = (
    int(Cmap.S_upstair),
    int(Cmap.S_upstair),
    int(Cmap.S_dnstair),
    int(Cmap.S_dnstair),
    int(Cmap.S_altar),
    int(Cmap.S_grave),
    int(Cmap.S_throne),
    int(Cmap.S_sink),
)


def set_mimic_sym(world: World, rng, mtmp: Monster) -> None:
    """C: makemon.c#set_mimic_sym (2392-2550) -- pick the disguise of a
    mimic (or of a pet that just ate one -- its other caller is
    dogmove.quickmimic's shape).  Writes m_ap_type / mappearance /
    mcorpsenm and re-blocks the square when the disguise blocks light.

    The arms in C's order: an object on the square (M_AP_OBJECT), a
    door / wall / secret square (M_AP_FURNITURE -- a horizontal closed
    door when a wall connects to the left, else a vertical one), a
    maze level (a statue), a boulder square outside a room, a ZOO or
    VAULT room (gold), the Oracle (a statue or a fountain), a temple
    room (an altar), a shop room (the shop's stock, or the health food
    store's royal jelly / slime mold), and the default syms[] roll (a
    furniture symbol or a random object of the class).

    Named divergences (each a ledger row or a documented no-op):

    - the ``Is_rogue_level`` wall / door arm is dead (pyhack has no
      rogue level -- level_init's rogue style stays a named gap);
    - the maze arm's ``!(In_mines && in_town)`` disjunct is dead (the
      town lives on the mines level in C; pyhack has no mines town);
    - the SPECIALIZATION ``IS_ROOM`` fallback (2410-2413) is dead
      (C's own #ifdef); the port answers C's plain ``rt = 0``;
    - the SLIME_MOLD ``current_fruit`` mcorpsenm arm is dead (no fruit
      system -- the port has no svc.context.current_fruit);
    - the ``flags.made_fruit`` write rides with that arm;
    - the ``Protection_from_shape_changers`` head reads the HERO's
      property (the were._protected precedent).
    """
    from .dungeon import in_hell, in_sokoban
    from .props import Prop, has_property
    from .shk import get_shop_item
    from .traps import t_at
    from .vision import block_point, does_block

    if mtmp is None:
        return
    # C 2401 reads the HERO's Protection_from_shape_changers; a
    # generation-time world with no hero yet (the mklev / shop stock
    # fixtures) has no property to read -- C's own makemon() is only
    # reached through lspo_monster, which always has a hero, so the
    # no-hero arm is the port's stand-in for the same invariant.
    hero = world.hero_or_none
    if hero is not None and has_property(world, hero, Prop.PROT_FROM_SHAPE_CHANGERS):
        return
    mx, my = mtmp.pos
    map_ = world.map
    typ = map_.tile_at(mtmp.pos).typ
    room = map_.room_at(mtmp.pos)
    roomno = map_.tile_at(mtmp.pos).roomno - ROOMOFFSET
    rt = room.rtype if room is not None else 0

    # C 2417: OBJ_AT(mx, my) -- the svl.level.objects chain (the port's
    # World.items_at is the lev-filtered floor-item scan).
    items = world.items_at(mtmp.pos)
    ap_type: int = MapAppearance.M_AP_NOTHING
    appear: int = 0
    if items:
        # C 2417-2419: OBJ_AT -- the topmost floor object's otyp.
        ap_type = MapAppearance.M_AP_OBJECT
        appear = int(items[-1].otyp)
    elif _is_door_wall(map_, mtmp.pos, typ):
        # C 2420-2438: a door / wall / secret / corridor square
        ap_type = MapAppearance.M_AP_FURNITURE
        if mx != 0 and map_.tile_at((mx - 1, my)).typ in _LEFT_WALL_TYPES:
            appear = int(Cmap.S_hcdoor)
        else:
            appear = int(Cmap.S_vcdoor)
    elif (
        map_.flags.is_maze_lev and not in_sokoban(world) and _rn2(rng, 2) == 0
    ):  # restored
        # C 2439-2443: a maze level -- a statue (the rn2(2) gate)
        ap_type = MapAppearance.M_AP_OBJECT
        appear = int(OType.STATUE)
    elif roomno < 0 and t_at(world, mtmp.pos) is None:
        # C 2444-2446: outside a room, no trap -- a boulder
        ap_type = MapAppearance.M_AP_OBJECT
        appear = int(OType.BOULDER)
    elif rt == int(RoomType.ZOO) or rt == int(RoomType.VAULT):
        # C 2447-2449: a zoo or vault -- gold
        ap_type = MapAppearance.M_AP_OBJECT
        appear = int(OType.GOLD_PIECE)
    elif rt == int(RoomType.DELPHI):
        # C 2450-2457: the Oracle -- a statue or a fountain
        if _rn2(rng, 2) == 0:
            ap_type = MapAppearance.M_AP_OBJECT
            appear = int(OType.STATUE)
        else:
            ap_type = MapAppearance.M_AP_FURNITURE
            appear = int(Cmap.S_fountain)
    elif rt == int(RoomType.TEMPLE):
        # C 2458-2460: a temple room -- an altar
        ap_type = MapAppearance.M_AP_FURNITURE
        appear = int(Cmap.S_altar)
    elif rt >= int(RoomType.SHOPBASE):
        # C 2467-2486: a shop room -- the shop's stock.  C 2468 reads
        # depth(&u.uz); the pre-topology worlds (empty world.dungeons)
        # keep the linear world.lev answer (the rules.level_difficulty
        # precedent -- the shop arm's gate is the same shape).
        if _rn2(rng, 10) >= _shop_depth(world):
            s_sym = int(S_MIMIC_DEF)  # -> STRANGE_OBJECT
        else:
            s_sym = get_shop_item(rng, rt - int(RoomType.SHOPBASE))
            if s_sym < 0:
                ap_type = MapAppearance.M_AP_OBJECT
                appear = -s_sym
            elif rt == int(RoomType.FODDERSHOP) and s_sym > int(ObjClass.RANDOM):
                # C 2476-2481: the health food store's vegetarian
                # pseudo-class (MAXOCLASSES+1 = VEGETARIAN_CLASS):
                # royal jelly or a slime mold.
                ap_type = MapAppearance.M_AP_OBJECT
                appear = (
                    int(OType.LUMP_OF_ROYAL_JELLY)
                    if _rn2(rng, 2) == 0
                    else int(OType.SLIME_MOLD)
                )
            else:
                if s_sym == int(ObjClass.RANDOM) or s_sym >= int(ObjClass.RANDOM):
                    # C 2484: syms[rn2(SIZE(syms) - 2) + 2] -- the
                    # per-class entries only (the two RANDOM rows are
                    # excluded).
                    s_sym = _SYMS[_rn2(rng, len(_SYMS) - 2) + 2]
                ap_type, appear = _assign_sym(world, rng, s_sym)
    else:
        # C 2488: the default roll
        s_sym = _SYMS[_rn2(rng, len(_SYMS))]
        ap_type, appear = _assign_sym(world, rng, s_sym)

    mtmp.m_ap_type = int(ap_type)
    mtmp.mappearance = int(appear)
    # C 2514-2546: the shape / altar / stale-mcorpsenm tail
    if ap_type == MapAppearance.M_AP_OBJECT and (
        appear == int(OType.STATUE)
        or appear == int(OType.FIGURINE)
        or appear == int(OType.CORPSE)
        or appear == int(OType.EGG)
        or appear == int(OType.TIN)
    ):
        from .mkobj import _PM_ARCHEOLOGIST, _PM_WIZARD, rndmonnum

        mndx = rndmonnum(world, rng)
        nocorpse_ndx = bool(world.mon_state.mvitals[mndx].mvflags & G_NOCORPSE)
        if appear == int(OType.CORPSE) and nocorpse_ndx:
            # C 2522: rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1, PM_ARCHEOLOGIST)
            mndx = rng.randint(0, _PM_WIZARD - _PM_ARCHEOLOGIST) + _PM_ARCHEOLOGIST
        elif (appear == int(OType.EGG) and not can_be_hatched(mndx, rng)) or (
            appear == int(OType.TIN) and nocorpse_ndx
        ):
            # C 2523-2525: a non-hatchable egg or a no-corpse tin
            # reverts to the generic form
            mndx = NON_PM
        freemcorpsenm(mtmp)
        mtmp.mcorpsenm = mndx
    elif ap_type == MapAppearance.M_AP_OBJECT and appear == int(OType.SLIME_MOLD):
        # C 2529-2537: the slime-mold arm -- the port has no fruit
        # system, so svc.context.current_fruit has no stand-in; C's
        # newmcorpsenm + current_fruit + flags.made_fruit are a named
        # divergence (the disguise still stands, just unnamed).
        freemcorpsenm(mtmp)
    elif ap_type == MapAppearance.M_AP_FURNITURE and appear == int(Cmap.S_altar):
        # C 2538-2542: an altar -- a random alignment, or none in hell
        algn = _rn2(rng, 3) - 1  # -1 (A_Cha) / 0 (A_Neu) / +1 (A_Law)
        freemcorpsenm(mtmp)
        mtmp.mcorpsenm = (
            AM_NONE if (in_hell(world) and _rn2(rng, 3) == 0) else align2amask(algn)
        )
    elif has_mcorpsenm(mtmp):
        # C 2543-2545: do not retain a stale shape
        mtmp.mcorpsenm = NON_PM

    if does_block(world, mtmp.pos):
        block_point(world, mtmp.pos)


# C: makemon.c 2429-2435 -- the seven left-side wall types that make a
# door horizontal (HWALL, TLCORNER, TRWALL, BLCORNER, TDWALL, CROSSWALL,
# TUWALL).
_LEFT_WALL_TYPES = (
    TerrainType.HWALL,
    TerrainType.TLCORNER,
    TerrainType.TRWALL,
    TerrainType.BLCORNER,
    TerrainType.TDWALL,
    TerrainType.CROSSWALL,
    TerrainType.TUWALL,
)


def _shop_depth(world: World) -> int:
    """C's ``depth(&u.uz)`` (makemon.c 2468) with the port's
    pre-topology fallback: a world whose ``dungeons`` rows were never
    built (the demo / mklev / shop fixtures) answers the linear
    ``world.lev`` (the rules.level_difficulty shape -- dnum 0, depth
    1)."""
    if world.dungeons and 0 <= world.uz.dnum < len(world.dungeons):
        from .dungeon import depth  # local import: dungeon reads no cycle

        return depth(world, world.uz)
    return world.lev


def _is_door_wall(map_: Map, pos: Pos, typ: TerrainType) -> bool:
    """C's ``IS_DOOR(typ) || IS_WALL(typ) || typ == SDOOR || typ ==
    SCORR`` (makemon.c 2420) -- a door, a wall, a secret door or a
    secret corridor square."""
    return (
        typ == TerrainType.DOOR
        or typ == TerrainType.SDOOR
        or typ == TerrainType.SCORR
        or is_wall(typ)
    )


def _assign_sym(world: World, rng, s_sym: int) -> Tuple[int, int]:
    """C's ``assign_sym:`` label (makemon.c 2489-2510) -- turn the rolled
    class symbol into an ``(ap_type, appear)`` pair.  MAXOCLASSES is a
    furniture roll (furnsyms[]); S_MIMIC_DEF is STRANGE_OBJECT; COIN is
    GOLD_PIECE; anything else is a random object of the class, made
    uninitialised just to read its otyp (C's mkobj + obfree)."""
    from .mkobj import mkobj

    if s_sym == int(ObjClass.RANDOM):
        return (
            int(MapAppearance.M_AP_FURNITURE),
            _FURNSYMS[_rn2(rng, len(_FURNSYMS))],
        )
    if s_sym == int(S_MIMIC_DEF):
        return int(MapAppearance.M_AP_OBJECT), int(OType.STRANGE_OBJECT)
    if s_sym == int(ObjClass.COIN):
        return int(MapAppearance.M_AP_OBJECT), int(OType.GOLD_PIECE)
    # C 2505-2508: mkobj(cls, FALSE) -> otyp, then obfree.  The port's
    # mkobj registers the object in World.items (C's newobj links it
    # into the free list too), so the dummy MUST be freed -- a ghost
    # with no where-state fails assert_item_locations.
    from .invent import delobj  # local import: invent reads no cycle

    otmp = mkobj(world, rng, s_sym, False, False)
    delobj(world, otmp.id)
    return int(MapAppearance.M_AP_OBJECT), int(otmp.otyp)


__all__ = [
    "MAXMONNO",
    "MongenOrder",
    "STRAT_APPEARMSG",
    "STRAT_CLOSE",
    "STRAT_NONE",
    "STRAT_WAITFORU",
    "STRAT_WAITMASK",
    "adj_lev",
    "align_shift",
    "clone_mon",
    "create_critters",
    "grow_up",
    "golemhp",
    "gen_ok",
    "initgrp",
    "initinv",
    "initthrow",
    "initweap",
    "is_home_elemental",
    "makemon",
    "mbirth_limit",
    "mkclass",
    "mkclass_aligned",
    "mkmonmoney",
    "monhp_per_lvl",
    "mongen_order",
    "mongets",
    "monmax_difficulty",
    "monmin_difficulty",
    "ndemon",
    "newmonhp",
    "peace_minded",
    "rnd_goodpos",
    "rndmonst",
    "rndmonst_adj",
    "set_malign",
    "temperature_shift",
    "unmakemon",
    "uncommon",
]
