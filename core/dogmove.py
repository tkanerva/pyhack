"""Pet movement: dog_move (src/dogmove.c 979-1360) and its goal /
food helpers.

Wave 73: the dog_move pet arm of C's ``m_move()`` (monmove.c 1774-1777)
-- a TAMED monster (``mtmp->mtame``) gets special treatment and runs
``dog_move`` instead of the generic selection loop.  ``mmove`` (core.
monmove) routes here; the returned ``(mmoved, events)`` is C's
``postmov(mtmp, ptr, omx, omy, dog_move(mtmp, after), ...)`` shape --
the port's postmov tail (the door arm + the pickup tail, monmove.c
1509-1690) runs on the result, and the walk arms carry C's postmov
mintrap (1509) themselves (the port's ``check_traps``, Wave 72's
model).

C provenance (the spans this module owns, verified against the clone):

  src/dogmove.c dog_move() 979-1360, dog_goal() 485-649
  src/dog.c     dogfood() 999-1138 (the FULL switch, the typed-food-
                rows wave)
  src/monmove.c the pet arm 1774-1777

The PORT MODEL (the standing rule: C is the ground truth for the
player-observable behaviour; the internal C structures get Pythonic
stand-ins):

  - C's ``edog`` structure (mextra.h 172-184: hungrytime /
    mhpmax_penalty / apport / whistletime / ogoal / dropdist /
    droptime) is the port's ``Edog`` dataclass behind ``Monster.edog``
    (PLAN-MONSTER-SPLIT.md Phase 1; the ``edog(mon)`` / ``has_edog(mon)``
    accessors below are C's EDOG / has_edog macros).  It carries the
    hunger half (Wave 78: ``Edog.hungrytime`` + ``Edog.mhpmax_penalty``
    -- ``dog_hunger`` / ``dog_starve`` (364-396 / 349-360) and the
    ``dog_move`` head (1013-1014), with the eat side ``dog_eat``
    230-250 -- the FULL function, Wave 82).  Wave 88 made
    ``dog_hunger`` / ``dog_starve`` EFFECT-YIELDING GENERATORS (the
    tree's last L1 producers): their writes are ``EdogEvent`` /
    ``StatusEvent`` / ``DamageEvent`` intents and the ``dog_move``
    head drives them with ``run_effects`` and the apport field
    (Wave 79: ``Edog.apport`` -- ``dog_invent`` (402-480) and its
    ``droppables`` helper (28-136), seeded by ``core.tame.tamedog``'s
    initedog half (dog.c 60)) and the memory half (Wave 80:
    ``Edog.whistletime`` + ``Edog.ogoal`` -- the whappr arm (1040,
    577-579, 1256-1259) and the goal tail (612-646), the whistletime
    written by the petcall wake ``core.monmove.wake_nearto_core``
    (mon.c 4397-4404) and both seeded by ``core.tame.tamedog``'s
    initedog half (dog.c 61, 63-64)).  The REST of the edog has NO
    port state: the ogoal FARAWAY walk (630-641 -- the memory writer)
    stays a named skip (the ``dog_goal`` docstring carries the row).  (Wave 82: C's ``dropdist`` / ``droptime`` DID
    land -- ``Edog.dropdist`` / ``Edog.droptime``, the dataclass
    defaults ARE initedog's seeds (dog.c 58-59); dog_invent's drop arm
    writes them and dog_eat's DOGFOOD reward arm (320-321) reads
    them.)
  - C's ``mtrack`` backtracking arm (1248-1254) is dead (no tracking
    state); the leash arms (1095, 1201-1203, 1239, 1283-1286, 1324-
    1357) are dead (no leash); the steed arms (1018-1023, 497-498) are
    dead (no steeds).  The rows:
    SKIP: dogmove.c 1248-1254 — needs track — the ``mtrack`` backtracking disjunct (no tracking state; the live ``gettrack`` head is the PLAN-TRACK arm above)
    SKIP: dogmove.c 1095 — needs leash — the leash head of the selection loop (dead, no leash)
    SKIP: dogmove.c 1239 — needs leash — the leashed-pet stay-close arm (dead, no leash)
  - C's ``dog_eat`` (dogmove.c 217-347) LANDED in Wave 82 as
    ``dog_eat``: the hungrytime floor, the nutrit, the clock / confusion
    / penalty / fleetime / mtame bookkeeping (230-250), the newsym pair
    (251-254), the food-stack split (262-263), the pool arm + the
    cansee message ladder with the tunnels "digs in" variant (266-297),
    the rust-monster oerodeproof spit-out arm (302-313 -- the item
    SURVIVES, the consume is in the ELSE), the DOGFOOD reward arm (the
    ``apport += 200 / (dropdist + moves - droptime)`` with C's
    ``<= 0 -> 1`` clamp) and the Wave-70 ``_m_consume_obj``.  Named
    skips (each with its marker line below; spans verified against
    the clone):
    SKIP: dogmove.c 234-239 — needs throw-food — the ``devour`` halving (the only TRUE caller is the unported thrown-food path, dog.c 1269)
    SKIP: dogmove.c 255-259 — needs growth_tables — the killer-bee royal-jelly ``bee_eat_jelly`` arm (no grow_up machinery)
    SKIP: dogmove.c 264-265 — needs shop-billing — the suppress_price head of the unpaid stack
    SKIP: dogmove.c 298-301 — needs shop-billing — the unpaid objnambuf / xname pre-call
    SKIP: dogmove.c 304-305 — needs shop-billing — the spit-out arm's costly_alteration(COST_DEGRD) head
    SKIP: dogmove.c 307 — needs mon-stun — the spit-out arm's ``mstun = 1`` write (no monster-stun field, the standing meatmetal note)
    SKIP: dogmove.c 334-342 — needs shop-billing — the unpaid "will cost you" bill tail (m_consume_obj -> delobj -> obfree carries the rest)
    SKIP: dogmove.c 293-295 — needs vision — the "It eats ..." arm (the standing vision divergence: C's ``sawpet`` needs the pet unsensed while its food square is seen; the port folds ``mon_visible`` / ``canspotmon`` into one ``can_see`` of the SAME square, so the arm is unreachable)
  - C's ``best_target`` / ``pet_ranged_attk`` arms (1139-1146, 1275)
    are LIVE (Wave 81): ``find_targ`` / ``find_friends`` / ``score_targ``
    / ``best_target`` / ``pet_ranged_attk`` (dogmove.c 651-969).  The
    port's reductions, each with its C span: the ``mux`` / ``muy``
    reads are the standing mux/muy stand-in (the hero's actual square);
    the ``isminion`` / ``ispriest`` alignment heads (755-766) keep the
    port's ``Monster.epri.shralign`` for the priest half and are
    FALSE for a minion (no emin -- a minion's ``faith1`` is FALSE,
    the 760 arm; C's minion alignment needs no emin state here);
    ``is_vampshifter`` (811-820) is dead -- a NAMED DIVERGENCE: the
    polymorph system is ported, but the per-monster ``cham`` field
    (the pre-polymorph identity the macro reads, monst.h 228-230) is
    not in the port's table, and the port never cham's a pet into a
    vampirshifter's weak forms, so the arm is unreachable;
    ``Is_qstart`` (750) is dead (no quest levels);
    ``max_passive_dmg`` stays dead (the Wave-73 skip; no passive-damage machinery -- C 1125's disjunct);
    ``mon_reflects`` disjunct of the 1132-1135 floating-eye arm is
    dead (no reflection model); ``domonnoise`` (967) is a named skip
    (the forced caller -- cmd.c 947's steed -- is dead).
      SKIP: mondata.c 719-767 — needs passive-dmg — the ``max_passive_dmg`` helper itself (no passive-damage machinery; its only dogmove call site is C 1125's disjunct, the best_target score)
      SKIP: dogmove.c 755-766 — needs minions — the isminion alignment heads (the port's ``epri.shralign`` carries the priest half; a minion is FALSE, no emin)
      SKIP: dogmove.c 750 — needs quests — the ``Is_qstart(&u.uz)`` safe-breathing disjunct (no quest levels)
      (dogmove.c 811-820's ``is_vampshifter`` level upgrade is a NAMED
      DIVERGENCE -- the per-monster ``cham`` field is not ported; the
      Wave-142 closure recorded in CHANGES.md.)
      SKIP: dogmove.c 1132-1135 — needs reflection — the floating-eye arm's ``mon_reflects`` disjunct (no reflection model)
      SKIP: sounds.c 678-1244 — needs setvoice — ``domonnoise`` itself (sounds.c's whole speech / noise family; the port has no sound library and no SetVoice)
    The ``score_targ`` arms read the INSTANCE levels
    (``mtmp->m_lev`` / ``mtarg->m_lev``, NOT the row's mlevel -- the
    standing rule; C's 801-804 "wasting breath on lichens" arm and the
    823-824 vastly-stronger arm are live, the 828 beefiest bonus reads
    ``mtarg->mhp / 3``).
  - C's steed head of dog_move (1018-1023) and dog_goal (497-498) LANDED
    in Wave 253 (the riding system is live, ``You.usteed``): a steed
    under a riding hero is thrown off in Conflict (the Conflict arm
    itself stays dead -- no conflict state), otherwise ``udist = 1``;
    a steed never runs its own goal (dog_goal answers -2).  C's
    ``u.uswallow`` head (1024-1027 -- "maybe we tamed him while being
    swallowed": a pet sharing the swallowed hero's square stays put)
    is the SAME ``not udist`` early return, now reachable through the
    shared square.
  - The unported helpers at the file's tail (their rows; the ``dog_move``
    selection loop never calls them):
    SKIP: dogmove.c 1363-1371 — needs reachability — ``could_reach_item`` itself (the port reads ``could_reach_item`` through its own reachability; C's also walks the map)
    SKIP: dogmove.c 1419-1429 — needs vision — ``wantdoor`` (the do_clear_area callback of the 630-641 FARAWAY walk the port skips -- the memory writer)
    The mimic family LANDED with Wave 258: ``finish_meating`` (1449-1459,
    the disguise reset), ``mnum_leashable`` (1463-1471 -- the helper is
    live, but the ``was_leashed`` arm of ``quickmimic`` stays dead, no
    leash state) and ``quickmimic`` (1473-1543, the pet's disguise pick;
    its call site is mon.c 1452 / ``m_consume_obj``).
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from . import weapon
from .events import DamageEvent, EdogEvent, Event, MessageEvent, StatusEvent
from .hacklib import dist2, distmin, is_blind, is_hallucinating, sgn
from .mondata import (
    acidic,
    attacktype,
    carnivorous,
    flesh_petrifies,
    hates_silver,
    haseyes,
    herbivorous,
    humanoid,
    is_animal,
    is_elf,
    is_minion,
    is_rider,
    is_undead,
    is_vampire,
    likes_fire,
    metallivorous,
    mindless,
    nohands,
    poisonous,
    resists_acid,
    resists_poison,
    resists_ston,
    same_race,
    slimeproof,
    touch_petrifies,
    tunnels,
    needspick,
    vegan,
    verysmall,
)
from .mondata_data import (
    PM_GHOUL,
    PM_KILLER_BEE,
    PM_LICHEN,
    PM_LIZARD,
    PM_PYROLISK,
    PM_QUEEN_BEE,
)
from .glyph import Cmap
from .monst import (
    M1_SEE_INVIS,
    MONS,
    MS_GUARDIAN,
    MS_LEADER,
    PM_NAMES,
    S_DOG,
    S_FUNGUS,
    S_KOBOLD,
    S_OGRE,
    S_ORC,
    S_YETI,
    monsndx,
)
from .monst_defs import A_NONE, AT_NONE, AT_WEAP, MapAppearance, S_MIMIC
from .objects import O, Material, ObjClass, W_ARMS, W_WEP
from .objects_enum import ObjType as OType
from .place import could_reach_item
from .types import (
    DamageType,
    Edog,
    Item,
    Monster,
    Pos,
    TerrainType,
    World,
    is_pool,
    you,
)
from .apply import is_pick_axe
from .weapon import is_pick

# C: dogmove.c 10-12 -- the starvation constants (dog_hunger's arms).
DOG_HUNGRY = 300
DOG_WEAK = 500
DOG_STARVE = 750

# C: dogmove.c 512 -- the goal-search radius (the same SQSRCHRADIUS as
# m_search_items; core.monmove owns its copy, this is dog_goal's own).
SQSRCHRADIUS = 5

# C: mextra.h 161-170 -- the dogfood quality ranking (the lower the
# better).  The port's dogfood returns these ranks.  C's UNDEF is 6
# (NOT -1): a non-food item ranks WORSE than TABU, so dog_goal's
# `otyp > gg.gtyp || otyp == UNDEF` skip (535) rejects it -- the port
# keeps C's ordering exactly (the first draft's UNDEF = -1 made a
# TABU / POISON item the goal; the C-faithful reading is this table).
DOGFOOD = 0
CADAVER = 1
ACCFOOD = 2
MANFOOD = 3
APPORT = 4
POISON = 5
UNDEF = 6
TABU = 7

# C: dogmove.c 1132 / 1136 -- the floating-eye / cube pmidx tests (the
# anchor set stops short of them; the house idiom resolves them from
# the recorded C ordering).
PM_FLOATING_EYE = PM_NAMES.index("floating eye")
PM_GELATINOUS_CUBE = PM_NAMES.index("gelatinous cube")
# C: dogmove.c 302 -- the rust-monster oerodeproof spit-out test (the
# same house idiom; monmove.py carries its own copy for meatmetal).
PM_RUST_MONSTER = PM_NAMES.index("rust monster")
# C: obj.h 315-317 -- the stale-egg horizon (2 * MAX_EGG_HATCH_TIME).
MAX_EGG_HATCH_TIME = 200

# C: monst_defs NORMAL_SPEED (the return-attack accumulator's spend
# unit, monmove.c 2105-2117) -- the dogmove return-attack arm reads it.
from .monst_defs import NORMAL_SPEED  # noqa: E402  (import-after-use order)


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C rnd(n): a roll in 1..n (the house duck-typed adapter; the
    mhitm _rnd convention)."""
    return rng.randint(1, n)


def has_edog(mon: Monster) -> bool:
    """C: has_edog(mtmp) (mextra.h 232) -- the pet extra exists."""
    return mon.edog is not None


def edog(mon: Monster) -> Edog:
    """C: EDOG(mtmp) (mextra.h 223) -- the pet extra (struct edog).

    Allocated by makemon()'s MM_EDOG flag (core.makemon) and by
    core.tame.tamedog's initedog half; a pet always has one
    (PLAN-MONSTER-SPLIT.md Phase 1).  Reaching here without one is C's
    NULL deref -- the assertion is the port's guard (the type is the
    guard: no silent zero).
    """
    assert (
        mon.edog is not None
    ), f"{mon.name} has no edog extra (C: EDOG(mtmp) on a non-pet)"
    return mon.edog


def _is_priest_mon(mon: Monster) -> bool:
    """C: mtmp->ispriest (monmove.c's score_targ reads it through
    EPRI(mtmp)->shralign).  The port's Monster.ispriest flag."""
    return mon.ispriest


def _is_minion_mon(mon: Monster) -> bool:
    """C: mtmp->isminion (score_targ 755).  The port reads the row's
    M2_MINION flag (mondata.is_minion); the port's Monster has no
    isminion boolean (no emin -- a minion's align head falls to the
    faith1 = FALSE arm, the 760 reading)."""
    ptr = mon.mdata
    return ptr is not None and is_minion(ptr)


def _shralign(mon: Monster) -> int:
    """C: EPRI(mtmp)->shralign -- the port's Monster.epri.shralign
    (the A_NONE default when the extra is absent)."""
    if mon.epri is not None:
        return mon.epri.shralign
    return A_NONE  # the row's no-alignment default (monst_defs A_NONE)


def _is_qstart(world: World) -> bool:
    """C: Is_qstart(&u.uz) (score_targ 750) -- dead: pyhack has no
    quest levels (the standing rule)."""
    return False


def find_targ(
    world: World, mon: Monster, dx: int, dy: int, maxdist: int
) -> Optional[Monster]:
    """C: dogmove.c#find_targ (651-693) -- walk outwards from the pet
    along (dx, dy) and return the first monster (or the hero) the pet
    can see, within `maxdist` squares.  The hero test reads the
    standing mux/muy stand-in (the hero's actual square -- the port
    has no per-monster hero memory); C's `m_at` filter is the port's
    `monster_at` + the is_hero test (the standing lesson: C's
    svl.level.monsters[] never holds the player).  The invisible /
    mundetected / long-worm-tail filters read the port's per-monster
    state (no minvis field: the arm is fixture-reachable only by the
    mundetected / tail tests; the standing unrepresented-row rule)."""
    from .vision import m_can_see  # local import: vision reads no cycle

    curx, cury = mon.pos
    hero = world.hero
    for _dist in range(maxdist):
        curx += dx
        cury += dy
        if not world.map.in_bounds((curx, cury)):
            break
        # C 676-677: the pet can't see up to here -- forget it
        if not m_can_see(world, mon, (curx, cury)):
            break
        # C 679-680: the pet thinks the hero is here (mux/muy)
        if (curx, cury) == hero.pos:
            return hero
        targ = world.monster_at((curx, cury))
        if targ is not None and not targ.is_hero:
            # C 682-687: visible to the pet, not undetected, and the
            # head square (no long-worm tail in the port)
            if not targ.mundetected and targ.pos == (curx, cury):
                return targ
            # C 688-689: the pet can't see it -- assume it ain't there
            targ = None
    return None


def find_friends(world: World, mon: Monster, mtarg: Monster, maxdist: int) -> bool:
    """C: dogmove.c#find_friends (695-737) -- is the pet (or a friendly
    pet / quest leader) standing BEHIND `mtarg` along the pet->target
    line, within `maxdist` squares?  The hero test reads the standing
    mux/muy stand-in; C's `m_at` filter is the port's `monster_at` +
    the is_hero test.  The invisible-pet arm reads the port's
    `mundetected` (no minvis field -- the standing rule)."""
    from .vision import m_can_see  # local import

    hero = world.hero
    dx = sgn(mtarg.pos[0] - mon.pos[0])
    dy = sgn(mtarg.pos[1] - mon.pos[1])
    curx, cury = mtarg.pos
    dist = distmin(mtarg.pos, mon.pos)
    while dist <= maxdist:
        curx += dx
        cury += dy
        if not world.map.in_bounds((curx, cury)):
            return False
        if not m_can_see(world, mon, (curx, cury)):
            return False
        # C 717-719: the pet thinks the hero is here
        if (curx, cury) == hero.pos:
            return True
        pal = world.monster_at((curx, cury))
        if pal is not None and not pal.is_hero:
            if pal.mtame:
                # C 724-727: a pet (the invisible-pet arm is dead --
                # no minvis field)
                return True
            ptr = pal.mdata
            if ptr is not None and (
                ptr.msound == MS_LEADER or ptr.msound == MS_GUARDIAN
            ):
                # C 729-732: a quest leader / guardian is always seen
                return True
        dist += 1
    return False


def score_targ(world: World, mon: Monster, mtarg: Monster, rng) -> int:
    """C: dogmove.c#score_targ (739-837) -- how attractive `mtarg` is
    as a ranged target for the pet `mon`.  Higher is better; the
    negative scores are the pet's aversions.

    The live subset, in C's order: the confused `!rn2(3)` safe-breathing
    gate (750 -- the quest arm dead); the alignment / faith heads
    (755-766 -- the port reads `Monster.epri.shralign` for a priest and
    treats a minion as faithless, the 760 arm; no emin); the quest-
    friendly -5000 (769-771); the coaligned-peaceful -5000 (773-776);
    the adjacent -3000 (778-781); the tame / hero -3000 (783-787);
    the find_friends -3000 (789-792); the hostile +10 (794-795); the
    passive -1000 (797-798); the weak-pet / low-level -25 (801-804);
    the vampshifter lev bump (811-820 -- DEAD: a named divergence, no
    cham field);
    the vastly-stronger -20/lev (823-824); the beefiest bonus
    (828); the rnd(5) fuzz (832); the confused -1000 (834-835).

    The clock is `world.turn` (C's svm.moves)."""
    score = 0
    hero = world.hero
    tptr = mtarg.mdata
    # C 750: the safe-breathing gate -- a confused pet still gets 1 die
    # in 3 (the quest arm is dead)
    if not mon.confused or not _rn2(rng, 3) or _is_qstart(world):
        # C 755-766: the alignment / faith heads.  The port reads the
        # priest's shralign through Monster.epri; a minion is faithless
        # (the 760 arm -- no emin).
        if _is_minion_mon(mon):
            faith1 = False
            align1 = 0
        elif _is_priest_mon(mon):
            faith1 = True
            align1 = _shralign(mon)
        else:
            faith1 = False
            align1 = 0
        if _is_minion_mon(mtarg):
            faith2 = False
            align2 = 0
        elif _is_priest_mon(mtarg):
            faith2 = True
            align2 = _shralign(mtarg)
        else:
            faith2 = False
            align2 = 0
        # C 769-771: never target a quest friend
        if tptr is not None and (
            tptr.msound == MS_LEADER or tptr.msound == MS_GUARDIAN
        ):
            return -5000
        # C 773-776: coaligned peaceful angelic beings
        if faith1 and faith2 and align1 == align2 and mtarg.mpeaceful:
            return -5000
        # C 778-781: adjacent
        if distmin(mon.pos, mtarg.pos) <= 1:
            return -3000
        # C 783-787: a pet or the hero is never targeted
        if mtarg.mtame or mtarg.is_hero:
            return -3000
        # C 789-792: the pet / master is behind the target
        if find_friends(world, mon, mtarg, 15):
            return -3000
        # C 794-795: hostiles are preferred
        if not mtarg.mpeaceful:
            score += 10
        # C 797-798: a passive monster is not worth the energy
        if tptr is not None and tptr.mattk and tptr.mattk[0].aatyp == AT_NONE:
            score -= 1000
        # C 801-804: weak pets / low-level targets.  C reads the
        # INSTANCE levels (``mtmp->m_lev`` / ``mtarg->m_lev``), NOT the
        # row's mlevel -- the port's Monster.m_lev is the instance level
        # (the standing rule; a fixture sets it by hand).
        m_lev = mon.m_lev
        t_lev = mtarg.m_lev
        u_lev = you(hero).ulevel if hero is not None else 1
        if (t_lev < 2 and m_lev > 5) or (
            m_lev > 12 and t_lev < m_lev - 9 and u_lev > 8 and t_lev < u_lev - 7
        ):
            score -= 25
        # C 811-820: the vampshifter lev bump -- DEAD (named divergence:
        # the per-monster cham field is not ported)
        # C 823-824: a pet hesitates before a vastly stronger foe
        if t_lev > m_lev + 4:
            score -= (t_lev - m_lev) * 20
        # C 828: the beefiest target wins ties
        score += t_lev * 2 + mtarg.hp // 3
    # C 832: the fuzz factor
    score += _rnd(rng, 5)
    # C 834-835: a confused pet may decline a ranged attack
    if mon.confused and not _rn2(rng, 3):
        score -= 1000
    return score


def best_target(world: World, mon: Monster, forced: bool, rng) -> Optional[Monster]:
    """C: dogmove.c#best_target (839-887) -- the highest-scoring target
    lined up with the pet within 7 squares, or None.  `forced` (C's
    boolean) skips the negative-score filter (the 883-884 arm).

    The search is C's: the 3x3 direction sweep (dy / dx from -1 to 1,
    skipping the pet's own square), `find_targ` down each line, the
    best score wins.  A blind pet sees no target (851-852)."""
    if mon is None:
        return None  # C 847-848: the help head
    if is_blind(mon):
        return None  # C 851-852: a blind pet sees no target
    best_targ: Optional[Monster] = None
    bestscore = -40000
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not dx and not dy:
                continue
            temp_targ = find_targ(world, mon, dx, dy, 7)
            if temp_targ is None:
                continue
            currscore = score_targ(world, mon, temp_targ, rng)
            if currscore > bestscore:
                bestscore = currscore
                best_targ = temp_targ
    # C 883-884: filter out targets the pet doesn't like
    if not forced and bestscore < 0:
        best_targ = None
    return best_targ


def pet_ranged_attk(
    world: World, mon: Monster, forced: bool, rng
) -> Tuple[int, List[Event]]:
    """C: dogmove.c#pet_ranged_attk (889-969) -- the pet considers and
    maybe executes a ranged attack; returns ``(mstatus, events)`` (C's
    MMOVE_* code + the combat's messages).

    The live subset, in C's order: the hunger head (896-901 -- the
    minion arm is dead, no emin; the port reads `Edog.hungrytime`
    (``Monster.edog``) and ``DOG_HUNGRY``); the `best_target` call (903-906); the
    hungry-pet `!rn2(5)` breath-skip (908-909); the hero arm
    (912-921 -- ``mattacku`` through ``process_events``, then the
    C's "treat as initiated" M_ATTK_HIT); the monster arm (922-952 --
    ``mattackm``, the AGR_DIED exit, the return-attack arm with C's
    `rn2(4)` and the cansee / haseyes gate); and the MMOVE_DONE tail
    (964-965 -- the pet spent its move).  The `forced` domonnoise arm
    (966-967) is a named skip (the forced caller -- cmd.c 947's steed --
    is dead; domonnoise itself is the module docstring's ``needs
    setvoice`` row).

    The clock is `world.turn` (C's svm.moves)."""
    from .monmove import MMOVE_DIED, MMOVE_DONE, MMOVE_NOTHING  # local
    from .mhitm import mattackm  # local import: mhitm reads no cycle
    from .mhitu import M_ATTK_AGR_DIED, M_ATTK_DEF_DIED, M_ATTK_HIT, M_ATTK_MISS
    from .mhitu import mattacku  # local import
    from .rules import run_effects  # local import

    events: List[Event] = []
    # C 896-901: the hunger head -- a minion is never hungry (dead,
    # no emin); the port reads the edog hungrytime
    hungry = world.turn > edog(mon).hungrytime + DOG_HUNGRY
    # C 903-906: the best target in a straight line
    mtarg = best_target(world, mon, forced, rng)
    if mtarg is not None and (not hungry or not _rn2(rng, 5)):
        mstatus = M_ATTK_MISS
        if mtarg.is_hero:
            # C 912-921: the pet attacks the hero -- mattacku through
            # the event choke point; a death is MMOVE_DIED.  C treats a
            # non-fatal ranged attack as initiated (M_ATTK_HIT) so the
            # pet loses its move.
            _value, attack_events = run_effects(
                world, mattacku(world, mon.id, rng), rng
            )
            events += attack_events
            if not mtarg.alive:
                return MMOVE_DIED, events
            mstatus = M_ATTK_HIT
        else:
            # C 922-925: the pet attacks another monster
            mstatus, atk_events = run_effects(
                world, mattackm(world, mon, mtarg, rng), rng
            )
            events += atk_events
            # C 927-929: the aggressor died
            if mstatus & M_ATTK_AGR_DIED:
                return MMOVE_DIED, events
            # C 931-952: the targeted nasty strikes back (the rn2(4)
            # coin, the cansee / haseyes gate)
            if (
                (mstatus & M_ATTK_HIT)
                and not (mstatus & M_ATTK_DEF_DIED)
                and _rn2(rng, 4)
                and not mtarg.is_hero
            ):
                mptr = mtarg.mdata
                if not is_blind(mtarg) and mptr is not None and haseyes(mptr):
                    resp_status, resp_events = run_effects(
                        world, mattackm(world, mtarg, mon, rng), rng
                    )
                    events += resp_events
                    # C 949-950: the pet (the original aggressor) died
                    if resp_status & M_ATTK_DEF_DIED:
                        return MMOVE_DIED, events
        # C 964-965: the pet made a ranged attack -- it loses the rest
        # of its move
        if mstatus != M_ATTK_MISS:
            return MMOVE_DONE, events
    # SKIP: dogmove.c 966-967 — needs setvoice — the forced domonnoise arm
    # (the forced caller, cmd.c 947's steed, is dead; domonnoise itself is
    # the sounds.c 678-1244 row above)
    return MMOVE_NOTHING, events


def dogfood(world: World, mon: Monster, item: Item, rng) -> int:
    """C: dog.c#dogfood (999-1138) -- the quality rank of an item of
    food for this monster; the LOWER the better.  Returns the rank
    (UNDEF = not food, APPORT = carry-worthy, TABU / POISON = refuse).

    The FULL switch (the typed-food-rows wave), in C's order: the
    ``opoisoned`` head (1006 -- LIVE, Wave 261), the
    ``obj_resists(obj, 0, 95)``
    lottery (1008-1009; the is_quest_artifact disjunct is dead, no
    artifacts), the FOOD_CLASS head (the fx / fptr resolution -- the
    port's MONS table is a list with real rows and ``fptr is None``
    for a NON_PM corpsenm, C's NUMMONS sentinel reads None-equivalent),
    the Rider / flesh-petrifies heads (1021-1026), the killer-bee
    royal-jelly arm (1027-1034 -- the find_pmmonst half is LIVE), the
    carnivore / herbivore gate (1035-1036), the starving / mblind heads
    (1038-1042 -- LIVE now: the per-otyp switch reads both), the ghoul
    arm (1047-1056 -- LIVE), and the full per-otyp switch (1058-1114:
    the meat rows, EGG with the pyrolisk arm, CORPSE with the
    aged / acidic / poisonous POISON arm + the polyfood MANFOOD arm
    (Wave 139: LIVE through ``monmove._polyfood`` -- the arm reads
    the predicate only; the cham itself lands inside the
    ``_m_consume_obj`` delegate of ``dog_eat``'s consume arm, C
    mon.c 1421 / 1427-1431) + the humanoid-cannibal TABU arm,
    GLOB_OF_GREEN_SLIME, CLOVE_OF_GARLIC
    with the vampshifter arm dead, TIN, APPLE, CARROT, BANANA and the
    ``> SLIME_MOLD`` default with the starving ACCFOOD upgrade).
    The non-food default tail (1115-1137): the strangulation-amulett /
    slow-digestion TABU, the silver arm (mon_hates_silver -- C's own
    mondata.c function, the hates_silver row predicate), the cube's
    organic arm, the metallivorous metallic arm (the port reads
    ``Item.oerodeproof``), the APPORT tail and the ROCK -> UNDEF.

    Named skips (each with its marker line below; spans verified
    against the clone):
    SKIP: dog.c 1008 — needs quest-artifacts — the is_quest_artifact disjunct (the obj_resists half IS C's and is live)
    The royal-jelly arm (1027-1033): the queen-bee TEST is live and the
    ``grow_up`` half LANDED with Wave 145 (the growth_tables machinery
    -- the jelly is not mlevelgain, so the grow rides the dog_eat
    consume arm's ``_m_consume_obj`` delegate, makemon.grow_up's
    bee-into-queen arm).
    (dog.c 1093-1096's garlic ``is_vampshifter`` disjunct is a NAMED
    DIVERGENCE -- the per-monster ``cham`` field is not ported; the
    ``is_undead`` half is live through the row predicate.)
    C's ``peek_at_iced_corpse_age`` reduces to ``Item.age`` (no ice:
    the port never ices a corpse), and ``stale_egg`` reads
    ``world.turn - item.age`` (obj.h 316-317).

    ``starving`` (C 1039-1040) reads ``Edog.mhpmax_penalty`` and
    ``Edog.hungrytime``'s pet gate (``mtame && !isminion``); ``mblind``
    reads the pet's own blind counter (the port's per-monster
    blindness, C's ``!mon->mcansee``).
    """
    ptr = mon.mdata
    assert ptr is not None
    # C 1006-1007: the opoisoned head -- a poisoned item a non-resister
    # tastes is POISON (Wave 261; C's head runs BEFORE the obj_resists
    # lottery, so a poisoned item never spends the lottery draw)
    if item.opoisoned and not resists_poison(ptr):
        return POISON
    # C 1008-1009: the artifact / obj_resists head -- no artifacts; the
    # obj_resists(0, 95) lottery is C's
    from .mkobj import obj_resists  # local import: mkobj reads no cycle

    if obj_resists(world, item, 0, 95, rng):
        return TABU if item.cursed else APPORT
    # C 1011: the oclass switch -- the port reads the row's class
    from .objects import OBJECTS  # local import: objects reads no cycle
    from .worn import is_metallic, is_rustprone  # local import: C obj.h macros

    row = OBJECTS[item.otyp] if item.otyp else None
    if row is None or int(row.oclass) != int(ObjClass.FOOD):
        # C 1115-1137: the non-food default tail (before the ROCK arm)
        if item.otyp in (
            int(O.AMULET_OF_STRANGULATION),
            int(O.RIN_SLOW_DIGESTION),
        ):
            return TABU
        if hates_silver(ptr) and row is not None and row.material == Material.SILVER:
            return TABU
        if (
            ptr.pmidx == PM_GELATINOUS_CUBE
            and row is not None
            and row.material <= int(Material.WOOD)
        ):
            # C 1121-1122: is_organic(obj) (objclass.h 193: <= WOOD)
            return ACCFOOD
        if (
            metallivorous(ptr)
            and is_metallic(item)
            and (is_rustprone(item) or ptr.pmidx != PM_RUST_MONSTER)
        ):
            # C 1123-1128: the port's rust-monster arm -- a
            # NON-rustproof ferrous metal is DOGFOOD, the rest ACCFOOD
            return DOGFOOD if is_rustprone(item) and not item.oerodeproof else ACCFOOD
        # C 1129-1136: the APPORT tail, then the ROCK arm -- the port's
        # cursed / BALL / CHAIN / ROCK fall to UNDEF (C's fallthrough)
        return UNDEF
    fx = item.corpsenm if item.otyp in (int(O.CORPSE), int(O.TIN), int(O.EGG)) else -1
    fptr = MONS[fx] if 0 <= fx < len(MONS) else None
    # C 1021-1022: a Rider corpse is taboo
    if item.otyp == int(O.CORPSE) and fptr is not None and is_rider(fptr):
        return TABU
    # C 1023-1026: a petrifying corpse / egg poisons a non-resister
    if (
        item.otyp in (int(O.CORPSE), int(O.EGG))
        and fptr is not None
        and flesh_petrifies(fptr)
        and not resists_ston(ptr)
    ):
        return POISON
    # C 1027-1034: the killer-bee royal-jelly arm -- the queen-bee
    # TEST is live (find_pmmonst: the port's world scan); the grow-half
    # (Wave 145) rides the dog_eat consume arm's _m_consume_obj
    # delegate -- grow_up's bee-into-queen arm (the jelly is not
    # mlevelgain, mon.c 1432's gate stays FALSE for it).
    if item.otyp == int(O.LUMP_OF_ROYAL_JELLY) and ptr.pmidx == PM_KILLER_BEE:
        return TABU if _find_monster(world, PM_QUEEN_BEE) else DOGFOOD
    # C 1035-1036: a non-carnivore / non-herbivore eats food as APPORT
    # (or refuses a cursed one)
    carni = carnivorous(ptr)
    herbi = herbivorous(ptr)
    if not carni and not herbi:
        return UNDEF if item.cursed else APPORT
    # C 1038-1042: the starving / blind heads -- LIVE now
    ed = edog(mon) if mon.edog is not None else None
    starving = (
        bool(mon.mtame)
        and not _is_minion_mon(mon)
        and ed is not None
        and ed.mhpmax_penalty > 0
    )
    mblind = is_blind(mon) and haseyes(ptr)
    # C 1044-1056: the ghoul arm -- ghouls prefer old corpses and
    # unhatchable eggs
    if ptr.pmidx == PM_GHOUL:
        if item.otyp == int(O.CORPSE):
            if world.turn - item.age >= 50 and fx not in (PM_LIZARD, PM_LICHEN):
                return DOGFOOD
            return (
                ACCFOOD if starving and fptr is not None and not vegan(fptr) else POISON
            )
        if item.otyp == int(O.EGG):
            if world.turn - item.age > 2 * MAX_EGG_HATCH_TIME:
                return CADAVER
            return ACCFOOD if starving else POISON
        return TABU
    # C 1058-1114: the per-otyp switch
    if item.otyp in (
        int(O.TRIPE_RATION),
        int(O.MEATBALL),
        int(O.MEAT_RING),
        int(O.MEAT_STICK),
        int(O.ENORMOUS_MEATBALL),
    ):
        return DOGFOOD if carni else MANFOOD
    if item.otyp == int(O.EGG):
        if fx == PM_PYROLISK and not likes_fire(ptr):
            return POISON
        return CADAVER if carni else MANFOOD
    if item.otyp == int(O.CORPSE):
        # C 1070-1075: the POISON arms -- an aged (non-lizard / lichen,
        # non-fungus) corpse, an acidic corpse the pet does not resist,
        # a poisonous corpse the pet does not resist
        if (
            (
                world.turn - item.age >= 50
                and fx not in (PM_LIZARD, PM_LICHEN)
                and ptr.mlet != S_FUNGUS
            )
            or (fptr is not None and acidic(fptr) and not resists_acid(ptr))
            or (fptr is not None and poisonous(fptr) and not resists_poison(ptr))
        ):
            return POISON
        # C 1076-1079: the polyfood MANFOOD arm (Wave 139): a polyfood
        # corpse a non-starving pet (mtame > 1) still CONSIDERS -- the
        # port reads monmove._polyfood (the same AD_POLY-row predicate
        # mon.c 1421's consume arm cham's on; the cham itself lands
        # inside _m_consume_obj, C 1427-1431)
        from .monmove import _polyfood  # local import: monmove reads no cycle

        if _polyfood(item) and mon.mtame > 1 and not starving:
            return MANFOOD
        # C 1080-1081: a vegan corpse
        if fptr is not None and vegan(fptr):
            return CADAVER if herbi else MANFOOD
        # C 1082-1087: the humanoid-cannibalism arm
        if (
            humanoid(ptr)
            and fptr is not None
            and same_race(ptr, fptr)
            and (
                not is_undead(ptr)
                and fptr.mlet != S_KOBOLD
                and fptr.mlet != S_ORC
                and fptr.mlet != S_OGRE
            )
        ):
            return ACCFOOD if starving and carni and not is_elf(ptr) else TABU
        # C 1088-1089: the generic corpse
        return CADAVER if carni else MANFOOD
    if item.otyp == int(O.GLOB_OF_GREEN_SLIME):
        # C 1090-1092: turning into slime is preferable to starvation
        return ACCFOOD if starving or slimeproof(ptr) else POISON
    if item.otyp == int(O.CLOVE_OF_GARLIC):
        # C 1093-1096's is_vampshifter disjunct is a NAMED DIVERGENCE:
        # the polymorph system is ported, but the per-monster `cham`
        # field (the pre-polymorph identity the macro reads, monst.h
        # 228-230) is not in the port's table, and the port never cham's
        # a pet into a vampirshifter's weak forms -- the disjunct is
        # unreachable.  The is_undead half reads the row.
        # NOTE: the TABU arm is a DOCUMENTED MASKED GATE -- C 1035's
        # diet gate runs first and no ported undead row carries a diet
        # flag, so no fixture can reach it (the unrepresented-row rule)
        if is_undead(ptr) or (fptr is not None and is_vampire(fptr)):
            return TABU
        return ACCFOOD if herbi or starving else MANFOOD
    if item.otyp == int(O.TIN):
        return ACCFOOD if metallivorous(ptr) else MANFOOD
    if item.otyp == int(O.APPLE):
        return DOGFOOD if herbi else (ACCFOOD if starving else MANFOOD)
    if item.otyp == int(O.CARROT):
        return DOGFOOD if herbi or mblind else (ACCFOOD if starving else MANFOOD)
    if item.otyp == int(O.BANANA):
        return (
            DOGFOOD
            if ptr.mlet == S_YETI and herbi
            else (ACCFOOD if herbi or starving else MANFOOD)
        )
    # C 1109-1113: the default -- a starving pet upgrades to ACCFOOD;
    # the otyp > SLIME_MOLD split (C's objects.h ordering: the food
    # rows AFTER slime mold -- the pancake, the rations, the lump --
    # take the carnivore side, the ones BEFORE take the herbivore side;
    # the port's objects_enum keeps C's order, so the int compare is
    # C's.  The Wave-73 PANCAKE DOGFOOD stand-in dies here: C has no
    # pancake arm at all)
    if starving:
        return ACCFOOD
    if item.otyp > int(O.SLIME_MOLD):
        return ACCFOOD if carni else MANFOOD
    return ACCFOOD if herbi else MANFOOD


def _find_monster(world: World, pmidx: int) -> bool:
    """C: find_pmmonst(midx) -- is a live monster of that type on the
    level?  The port's world scan (the is_hero filter is C's m_at
    standing lesson)."""
    for mon in world.actors.values():
        if mon.alive and not mon.is_hero and mon.mdata is not None:
            if mon.mdata.pmidx == pmidx:
                return True
    return False


# C: dogmove.c 138-139 -- the nofetch classes (strchr(nofetch,
# obj->oclass)): a pet never fetches a boulder, a chain or a rock.
NOFETCH_CLASSES = (ObjClass.BALL, ObjClass.CHAIN, ObjClass.ROCK)


def droppables(mon: Monster) -> Optional[Item]:
    """C: dogmove.c#droppables (28-136) -- pick ONE carried item for
    the pet to drop; None when nothing should go.

    C's keep-one-of-each rule, ported exactly: the pet hangs on to at
    most ONE digging tool (pick-axe / mattock), ONE unicorn horn and
    ONE unlocking tool (skeleton key / lock pick / credit card) -- the
    preference arms (mattock over pick, key over lock-pick, key over
    credit card; C's fallthroughs 71-125) decide which of the two
    candidates is dropped FIRST, the artifact preference is dead (no
    artifacts), and the wielded weapon is always kept (C's `wep`);
    the animal / mindless head (50-52) makes the pet act as if it
    already holds a pick / horn / key, so a pack copy of one of those
    is an ordinary droppable; the non-animal head (54-59) keeps the
    tool only when the species can actually use it (tunnels +
    needspick for the pick, hands + size for the key).

    The tail (131-132) is C's: the first pack item with no worn mask
    and not the wielded weapon is the droppable.

    SKIP: dogmove.c 77-125 — needs artifacts — the oartifact preference disjuncts of the keep-one-of-each arms (no artifacts: the kept choice never flips, the markers ride the arms below)
    """
    from .worn import which_armor  # local import: worn reads no cycle

    ptr = mon.mdata
    wep = which_armor(None, mon, W_WEP)  # C: MON_WEP(mon)
    # C's `static struct obj dummy` sentinel (41-46): "the pet already
    # holds one of these" -- a real Item would never be returned (C's
    # &dummy is never returned either), so a sentinel object stands in
    # (C's dummy carries GOLD_PIECE / oartifact = 1; the port's Item
    # has no artifact field, the gold otyp is inert here)
    from .mkobj import coarse_otype

    dummy = Item(
        id="__dummy__",
        name="dummy",
        otype=coarse_otype(int(O.GOLD_PIECE)),
        otyp=int(O.GOLD_PIECE),
    )
    pickaxe: Optional[Item] = None
    unihorn: Optional[Item] = None
    key: Optional[Item] = None
    if ptr is not None and (is_animal(ptr) or mindless(ptr)):
        # C 50-52: act as if already holding the special tools
        pickaxe = unihorn = key = dummy
    elif ptr is not None:
        # C 54-59: don't hang on to a tool the species cannot use
        if not (tunnels(ptr) and needspick(ptr)):
            pickaxe = dummy
        if nohands(ptr) or verysmall(ptr):
            key = dummy
    if wep is not None:
        # C 61-67: the wielded tool IS the kept one
        if is_pick(wep):
            pickaxe = wep
        if wep.otyp == int(O.UNICORN_HORN):
            unihorn = wep
    for obj in mon.inventory:
        otyp = int(obj.otyp)
        if is_pick_axe(obj):
            # C 71-89: the mattock arm's shield gate + the pick arm
            # (the two otyp literals are core.apply.is_pick_axe's
            # verdict, PLAN-APPLY phase 0: is_pick || is_axe)
            if otyp == int(O.DWARVISH_MATTOCK):
                from .worn import which_armor  # local import: worn reads no cycle

                if which_armor(None, mon, W_ARMS) is not None:
                    # C 73-74: a shielded pet cannot wield the mattock
                    # -- it falls to the ordinary droppable tail
                    if not obj.owornmask and obj is not wep:
                        return obj
                    continue
            if pickaxe is not None and pickaxe is not dummy:
                # C 77-88: a tool is already kept -- drop THIS one
                # (the artifact preference arms are dead: no artifacts,
                # so C's `pickaxe->otyp == PICK_AXE` re-test never
                # flips the kept choice)
                return pickaxe
            if pickaxe is None or pickaxe is dummy:
                pickaxe = obj  # C 86: keep this digging tool
                continue
        if otyp == int(O.UNICORN_HORN):
            # C 91-102: reject a cursed horn, keep the first ordinary one
            if not obj.cursed:
                if unihorn is None or unihorn is dummy:
                    unihorn = obj
                    continue
                return unihorn
        if otyp in (int(O.SKELETON_KEY), int(O.LOCK_PICK), int(O.CREDIT_CARD)):
            # C 104-125: the unlocking-tool preference chain (the
            # artifact arms are dead -- no artifacts)
            if key is not None and key is not dummy:
                return key
            if key is None or key is dummy:
                key = obj
                continue
        # C 131-132: the first unpacked, unwielded item is the droppable
        if not obj.owornmask and obj is not wep:
            return obj
    return None


def mdrop_obj(world: World, mon: Monster, item: Item, verbosely: bool) -> List[Event]:
    """C: steal.c#mdrop_obj (814-846) -- drop ONE object taken from a
    monster's inventory: extract -> the optional "drops" line ->
    flooreffects -> place_object -> stackobj.

    The port's freeinv composes C's extract + the floor placement (the
    drop module's documented shape), so the chain here is
    freeinv (the where-state) -> flooreffects -> place_object ->
    stackobj, in C's order.  C's saddle-billing arm (828-833) is a
    named skip (the row below); the `update_mon_extrinsics` tail
    (844-845) is dead (droppables never returns a worn item, C 131).
    SKIP: steal.c 844-845 — needs worn-gear — the ``update_mon_extrinsics`` tail (dead: ``droppables`` never returns a worn item, C 131)
    The `distant_name` pre-call (823) is the standing doname
    divergence -- the port reads the item's own name.

    SKIP: steal.c 828-833 — needs shop-billing — the saddle-billing no_charge arm (worn W_SADDLE + tame + !unpaid + costly_spot + the hero in the same shop: no in_rooms helper yet)
    """
    from .drop import flooreffects
    from .invent import freeinv, stackobj
    from .mkobj import place_object
    from .vision import can_see

    omx, omy = mon.pos
    events: List[Event] = []
    # C 823: distant_name BEFORE the extract (the artifact side-effect;
    # dead -- no artifacts); the port reads the item's name
    name = item.name
    freeinv(world, mon.id, item)  # C 825: extract_from_minvent
    if verbosely and can_see(world, (omx, omy)):
        # C 835-836: pline_mon(mon, "%s drops %s.", Monnam(mon), name)
        events.append(MessageEvent(f"The {mon.name} drops {name}."))
    if not flooreffects(world, item, omx, omy, "fall"):
        # C 837-840: the plain landing
        place_object(world, item, (omx, omy), mon.lev)
        stackobj(world, item)
    return events


def dog_invent(world: World, mon: Monster, udist: int, rng) -> Tuple[int, List[Event]]:
    """C: dogmove.c#dog_invent (402-480) -- do something with an object
    at the pet's own position (drop, pick up, eat).  Returns
    ``(j, events)`` -- C's 0 (nothing), 1 (ate; counts as the dog's
    move) or 2 (died).

    The live subset, in C's order: the helpless / meating head (408-
    409 -- the port's helpless stand-in is the stuck / asleep pair,
    the monster_pickup_hook convention); the DROP arm (418-427: the
    `!rn2(udist + 1) || !rn2(apport)` gate, then the `rn2(10) <
    apport` coin, then C's `relobj(mtmp, minvis, TRUE)` -- the port's
    relobj is the droppables loop over mdrop_obj (the isgd gold arm is
    dead, no guards; the show / newsym tail folds into the drop
    module's own display); the `apport > 1 -> apport--` debt; C's
    dropdist / droptime writes (425-426) ARE recorded in the port --
    ``Edog.dropdist`` / ``Edog.droptime``, Wave 82, dog_eat's
    reward arm reads them)); and the FETCH arm (428-477: the topmost
    floor object -- the nofetch classes skipped (C's nofetch table
    138-139: BALL / CHAIN / ROCK; the SCR_MAIL / mines / sokoban
    disjuncts are dead), the dogfood eat arm (437-443 -- the
    `edible <= CADAVER` row or a starving pet's ACCFOOD upgrade,
    through the port's `dog_eat`), the can_carry / not-
    cursed / could_reach gates, the `rn2(20) < apport + 3` lottery,
    the `rn2(udist) || !rn2(apport)` gate, the partial-stack split,
    the cansee "picks up" line, the extract + addinv (C's mpickobj /
    obj_extract_self -- the port's freeinv-free addinv), and the
    AT_WEAP re-wield tail (468-472); C's `check_gear_next_turn` (473)
    is a named skip -- no misc_worn_check machinery; the marker rides
    the code site below).
    SKIP: dogmove.c 473 — needs mon-worn-gear — ``check_gear_next_turn`` (the marker rides the code site below)

    SKIP: dogmove.c 431-436 — needs sokoban — the SCR_MAIL / mines-prize / sokoban-prize fetch exclusions (no sokoban levels, no mail)
    """
    from .hacklib import is_asleep, is_stuck

    events: List[Event] = []
    # C 408-409: a helpless or feeding pet does nothing
    if is_stuck(mon) or is_asleep(mon) or mon.meating:
        return 0, events
    ed = edog(mon)  # C's `struct edog *edog` parameter (MONS edog extra)
    omx, omy = mon.pos
    # C 414-427: the DROP arm -- the pet carrying something drops it
    drop = droppables(mon)
    if drop is not None:
        # C 419: assert(edog->apport > 0) -- the port reads the field;
        # a fixture pet with apport 0 fails the coins below (the
        # hungrytime-0 fixture lesson's mirror)
        # C 420: the drop gate -- `!rn2(udist + 1) || !rn2(apport)`
        if not _rn2(rng, udist + 1) or not _rn2(rng, max(ed.apport, 1)):
            # C 421: the `rn2(10) < apport` coin
            if _rn2(rng, 10) < ed.apport:
                # C 422: relobj(mtmp, minvis, TRUE) -- the pet keeps its
                # wielded / worn items and drops ONE droppable.  C's
                # show / newsym tail (steal.c 896-897) is the port's
                # newsym on the square (the display module's own
                # cansee gate makes it a no-op out of sight)
                events += mdrop_obj(world, mon, drop, verbosely=False)
                from .display import newsym

                newsym(world, (omx, omy))
                # C 423-424: the apport debt
                if ed.apport > 1:
                    ed.apport -= 1
                # C 425-426: the drop memory (Wave 82 -- dog_eat's
                # DOGFOOD reward arm reads it)
                ed.dropdist = udist
                ed.droptime = world.turn
    else:
        # C 428-477: the FETCH arm -- the topmost floor object
        floor = world.items_at((omx, omy))
        if not floor:
            return 0, events
        obj = floor[0]  # C: svl.level.objects[omx][omy] -- the pile top
        # C 430: the nofetch classes (a pet never fetches these)
        if int(obj.oclass) in (int(c) for c in NOFETCH_CLASSES):
            return 0, events
        # C 431-436: the SCR_MAIL / mines / sokoban disjuncts -- dead
        # (no mail, no mines, no sokoban)
        edible = dogfood(world, mon, obj, rng)
        # C 439-443: the eat arm -- an edible row, or a starving pet's
        # ACCFOOD upgrade, within reach
        if (
            edible <= CADAVER or (ed.mhpmax_penalty and edible == ACCFOOD)
        ) and could_reach_item(world, mon, (omx, omy)):
            eat_events, died = dog_eat(world, mon, obj, omx, omy, rng)
            events += eat_events
            return (2 if died else 1), events
        from .monmove import can_carry  # local import: the cycle breaks here

        carryamt = can_carry(mon, obj, world)
        # C 446-447: carryable, not cursed, within reach
        if carryamt > 0 and not obj.cursed and could_reach_item(world, mon, (omx, omy)):
            # C 448: the fetch lottery -- `rn2(20) < apport + 3`
            if _rn2(rng, 20) < ed.apport + 3:
                # C 449: `rn2(udist) || !rn2(apport)` -- the steed head
                # forces udist = 1 in C (1023), so the dogmove caller
                # can never hand a 0 here; the port's udist comes from
                # distmin and the head's `not udist` gate already
                # returned, but the clamp keeps the C's die shape
                # (rn2(1) == 0 always) for a direct caller.
                if _rn2(rng, max(udist, 1)) or not _rn2(rng, max(ed.apport, 1)):
                    # C 450-452: the partial-stack split (C's carryamt
                    # is the count to KEEP; the port's splitobj keeps
                    # the child's count, so the child is the taken half
                    # -- the mpickstuff 1893 convention)
                    otmp = obj
                    if carryamt != obj.quan:
                        from .mkobj import splitobj

                        otmp = splitobj(world, obj, carryamt)
                    from .vision import can_see

                    if can_see(world, (omx, omy)):
                        # C 453-464: the cansee "picks up" line (C's
                        # distant_name pre-call is the standing doname
                        # divergence -- the port reads the name)
                        events.append(
                            MessageEvent(f"The {mon.name} picks up {otmp.name}.")
                        )
                    # C 465-467: extract + pickup (the port's addinv
                    # composes obj_extract_self + mpickobj)
                    from .invent import addinv

                    addinv(world, mon.id, otmp)
                    # C 468-472: the AT_WEAP re-wield tail
                    if (
                        mon.mdata is not None
                        and attacktype(mon.mdata, AT_WEAP)
                        and mon.weapon_check == weapon.NEED_WEAPON
                    ):
                        from .mthrowu import mon_wield_item

                        mon.weapon_check = weapon.NEED_HTH_WEAPON
                        mon_wield_item(world, mon)
                    # SKIP: dogmove.c 473 — needs mon-worn-gear —
                    # check_gear_next_turn (no misc_worn_check machinery)
    return 0, events


def dog_goal(
    world: World, mon: Monster, after: int, udist: int, whappr: bool, rng
) -> Tuple[int, Pos]:
    """C: dogmove.c#dog_goal (485-649) -- the dog's goal and its
    desire to approach the hero.  Returns ``(appr, goal)`` -- C's
    ``gg.gtyp / gg.gx / gg.gy`` globals become the returned goal and
    C's return value becomes `appr`.

    The live subset: the food scan (the SQSRCHRADIUS window, the
    dogfood rank, the cursed skip, the could_reach_item gate), the
    follow-player arm (the udist / mflee / confused arms, the stairs /
    dog-food-in-pack closers, the IS_ROOM / rn2(4) / whappr /
    dog_has_minvent arm -- Wave 80), the ``mconf -> appr = 0`` tail
    and the goal tail (612-646: the ``ogoal`` reuse / clear arms, the
    ``in_masters_sight`` read).

    The named skips (each with its marker line below):
    SKIP: dogmove.c 630-641 — needs vision — the ``do_clear_area`` FARAWAY walk (the memory WRITER: the port's vision caps its radius at MAX_RADIUS, C asks for 9, and the walk would read the port's sight model where C reads door / corridor reachability; the memory is never WRITTEN here, the reuse / clear arms of a memory set by other means stay live)
    SKIP: dogmove.c 506-510 — needs leash — the !edog / mleashed APPORT head (no leashes)
    SKIP: dogmove.c 538-540 — needs hunger-goal — the cursed-item skip's starving disjunct (``mhpmax_penalty && otyp < MANFOOD``: the port skips a cursed goal unconditionally, the starving pet eats cursed food in C)
    SKIP: dogmove.c 543 — needs region — the ``can_reach_location`` room-reachability half (the port reads ``could_reach_item`` only)
    SKIP: dogmove.c 552-561 — needs shop-billing — the APPORT goal arm (the port's ``dog_has_minvent`` IS live, but the food rows it ranks APPORT are unported)
    SKIP: dogmove.c 570 — needs hunger-goal — the follow-arm's ``svm.moves < edog->hungrytime`` hungry disjunct (the port's hunger clock does not steer the goal)
    SKIP: dogmove.c 594-604 — needs portal — the magic-portal closer (no magic portals)

    The tracking wave (PLAN-TRACK.md) landed the ``gettrack`` head
    (613-643): a hero track near the dog's own square replaces the
    hero goal and clears ``ogoal``; the miss falls through to the
    Wave-80 reuse arm (C's own order).  DRAW-FREE.
    """
    hero = world.hero
    # C 497-498 (Wave 253, LIVE -- the riding system): a steed does not
    # move on its own will -- the -2 aborts the caller's move
    if not mon.is_hero and you(hero).usteed == mon.id:
        return -2, hero.pos
    ed = edog(mon)  # C's `struct edog *edog` parameter (MONS edog extra)
    # C 503: in_masters_sight -- couldsee() reads the HERO's vision of
    # the dog's own square (the port's could_see on the monster's pos)
    from .vision import could_see  # local import: vision reads no cycle

    in_masters_sight = could_see(world, mon.pos)
    # C 504: dog_has_minvent -- the port's droppables (Wave 79) is the
    # live test
    dog_has_minvent = droppables(mon) is not None
    goal: Pos = hero.pos  # C's gg.gx / gg.gy default: the hero
    # C 516-517: gg.gtyp = UNDEF -- "no goal as yet"; a real food rank
    # (0..5) beats it, UNDEF (6) / TABU (7) never do (C 535's skip).
    best_rank = UNDEF
    x, y = mon.pos
    min_x = max(1, x - SQSRCHRADIUS)
    max_x = min(world.map.width - 1, x + SQSRCHRADIUS)
    min_y = max(0, y - SQSRCHRADIUS)
    max_y = min(world.map.height - 1, y + SQSRCHRADIUS)
    for item in world.items.values():
        if item.pos is None or item.lev != world.lev:
            continue
        nx, ny = item.pos
        if not (min_x <= nx <= max_x and min_y <= ny <= max_y):
            continue
        otyp = dogfood(world, mon, item, rng)
        # C 535: skip inferior goals (an UNDEF / TABU item is never a
        # goal; the cursed skip below rejects a cursed food)
        if otyp > best_rank or otyp == UNDEF:
            continue
        # C 538-540: avoid cursed items (the port skips unconditionally)
        # SKIP: dogmove.c 538-540 — needs hunger-goal — C's starving arm (a starving pet will eat cursed food; the docstring's marker)
        if item.cursed:
            continue
        # C 542-544: skip unreachable goals
        if not could_reach_item(world, mon, (nx, ny)):
            continue
        # C 545-551: a real food goal replaces the running best
        if otyp < MANFOOD:
            if otyp < best_rank or dist2((nx, ny), (x, y)) < dist2(goal, (x, y)):
                goal = (nx, ny)
                best_rank = otyp
    # C 568-608: the follow-player arm -- when no food goal was set
    # (gtyp == UNDEF) or the goal is not DOGFOOD / APPORT, the goal IS
    # the hero and appr is computed.
    # SKIP: dogmove.c 570 — needs hunger-goal — C's hungry-pet disjunct (`edog->hungrytime <= svm.moves`; the dog's own hunger clock does not steer its goal in the port yet)
    if best_rank == UNDEF or (best_rank != DOGFOOD and best_rank != APPORT):
        goal = hero.pos
        if after and udist <= 4:
            # C 573-574: the `u_at(gg.gx, gg.gy)` abort -- the hero is
            # on the goal square and the dog is close: abort the move
            return -2, goal
        # C 575: appr = (udist >= 9) ? 1 : (mflee) ? -1 : 0
        appr = 1 if udist >= 9 else (-1 if mon.mflee else 0)
        if udist > 1:
            # C 576-580: the IS_ROOM / rn2(4) / whappr / apport arm --
            # C's IS_ROOM(typ) is the TERRAIN test `(typ) >= ROOM`
            # (rm.h 126: ROOM, STAIRS, furniture..), NOT the roomno
            # field; the port reads the hero's square's terrain.  C's
            # `||` order is kept: a whappr pet approaches through a
            # room WITHOUT spending the rn2(4) die, and the apport die
            # (`rn2(edog->apport)`) is spent ONLY when the pet carries
            # something (the `&&` short-circuit); C's `dog_has_minvent`
            # read is the port's droppables (Wave 79).
            tile = world.map.tile_at(hero.pos)
            if (
                tile.typ >= TerrainType.ROOM
                or whappr
                or (dog_has_minvent and not _rn2(rng, max(ed.apport, 1)))
                or not _rn2(rng, 4)
            ):
                appr = 1
        # C 584-606: the stairs / dog-food-in-pack closers -- the
        # stairs arm reads the hero's tile (C's On_stairs: a STAIRS
        # terrain), the dog-food arm reads the hero's pack (the port's
        # inventory), the portal arm is dead (no magic portals)
        if appr == 0:
            if world.map.tile_at(hero.pos).typ == TerrainType.STAIRS:
                appr = 1
            else:
                for it in hero.inventory:
                    if dogfood(world, mon, it, rng) == DOGFOOD:
                        appr = 1
                        break
    else:
        appr = 1  # C 608: gtyp != UNDEF -- a food goal is approached
    # C 609-610: the confused tail
    if mon.confused:
        appr = 0
    # C 612-646: the goal tail -- when the goal IS the hero's square and
    # the hero is OUT of the dog's sight, the dog tracks the hero's
    # FOOTPRINTS (the gettrack head, 613-621 -- the tracking wave,
    # PLAN-TRACK.md); on a miss it assumes its master has not moved far
    # and reuses the remembered square (`ogoal`), once (Wave 80).
    # The `do_clear_area` FARAWAY walk (630-641 -- the memory writer)
    # is the docstring's vision marker, so the fallback is C
    # 635-637's own: the goal stays the hero's square.
    if goal == hero.pos and not in_masters_sight:
        from .track import gettrack  # local import: track reads no cycle

        omx, omy = mon.pos  # C 616's gettrack(omx, omy)
        cp = gettrack(world, omx, omy)
        if cp is not None:
            # C 617-621: the track square becomes the goal and the
            # remembered square is dropped
            goal = cp
            ed.ogoal = None
        elif ed.ogoal is not None and ed.ogoal != mon.pos:
            # C 624-628: reuse the remembered square, then clear it
            goal = ed.ogoal
            ed.ogoal = None
        # C 635-637: the walk's fallback -- gg.gx = u.ux (the goal is
        # already the hero); C 638-640's memory write is dead with the
        # walk (the docstring's vision marker)
    elif ed.ogoal is not None:
        # C 644-646: the goal is NOT the hero's square -- clear the memory
        ed.ogoal = None
    return appr, goal


def dog_move(
    world: World, mon: Monster, rng, after: int = 0
) -> Tuple[int, List[Event]]:
    """C: dogmove.c#dog_move (979-1360) -- the pet's turn.  Returns
    ``(mmoved, events)`` -- C's MMOVE_* return code and the collected
    messages.  The caller (``mmove``) runs the postmov tail on the
    result.

    The live subset (the named skips are in the module docstring):
    the dog_hunger head (1013-1014 -- Wave 78), the udist head
    (1016-1027 -- the steed / swallowed arms dead), the dog_invent eat
    head (1033-1038 -- the eat half is live, the apport half a named
    skip), the dog_goal call (1044-1046), the allowflags /
    mfndpos scan (1064-1065), the uncursedcnt pre-count (1071-1080),
    the should_displace pre-compute (1082-1083), the selection loop
    (1089-1269 -- the ALLOW_M attack arm with C's balk weight, the
    floating-eye / cube / petrifying skips, the ALLOW_MDISP
    displacement arm, the trap-avoid arm, the dogfood eat-and-move
    arm, the cursed-item avoid arm, the C 1256-1266 selection
    disjunction), and the newdogpos move (1278-1323 -- the ALLOW_U
    attack, the move + the do_eat tail + the postmov tail).
    """
    from .monmove import (  # local import: monmove imports this lazily
        ALLOW_M,
        ALLOW_MDISP,
        ALLOW_TRAPS,
        ALLOW_U,
        MMOVE_DIED,
        MMOVE_DONE,
        MMOVE_MOVED,
        MMOVE_NOTHING,
        MTSZ,
        _postmov_door,
        _should_displace,
        _undesirable_disp,
        mfndpos,
        mon_allowflags,
        mon_track_add,
        monster_pickup_hook,
    )
    from .mhitm import mattackm  # local import: mhitm reads no cycle
    from .mhitu import M_ATTK_AGR_DIED, M_ATTK_DEF_DIED, M_ATTK_HIT
    from .rules import run_effects  # the generator driver
    from .traps import check_traps, t_at  # local import: traps reads no cycle

    hero = world.hero
    events: List[Event] = []
    # C 1006-1009: the non-pet head -- the caller gates on mtame, so
    # this is unreachable for the port (the impossible() arm)
    # C 1011-1014: the dog_hunger starvation head -- a starving pet
    # reports MMOVE_DIED (Wave 78).  dog_hunger is an EFFECT-YIELDING
    # PRODUCER (the pet-hunger purity wave) and is DRIVEN here: the
    # driver applies the halving / clamp / kill batches before the
    # alive re-read, so the pet dies for real (C's DEADMONSTER shape).
    _hunger_value, hunger_events = run_effects(world, dog_hunger(world, mon), rng)
    events += hunger_events
    if not mon.alive:
        return MMOVE_DIED, events
    omx, omy = mon.pos
    udist = distmin(mon.pos, hero.pos)
    if not mon.is_hero and you(hero).usteed == mon.id:
        # C 1018-1023 (Wave 253): the steed head -- the Conflict throw-off
        # arm stays dead (no conflict state), so the whole arm reduces to
        # `udist = 1` (the steed always "is" at the hero's distance)
        udist = 1
    if not udist:
        # C 1024-1027 (Wave 253, LIVE): the swallowed-monster arm -- a
        # pet tamed while the hero was swallowed shares his square
        # (udist 0) and stays put (no draw, no move)
        return MMOVE_NOTHING, events
    # C 1033-1038: the dog_invent head (Wave 79 -- the FULL function:
    # the drop arm, the fetch arm and the eat arm).  C's j == 2 (the
    # eat killed the pet) -> DEADMONSTER -> MMOVE_DIED; C's mon_offmap
    # disjunct is dead (nothing moves a pet off the level).  C's j == 1
    # (the pet ATE on its square) -> `goto newdogpos` with nix/niy
    # UNCHANGED (1029-1030): the move arm is skipped and the tail
    # returns MMOVE_MOVED -- the eat spent the move, the postmov tail
    # (the port's check_traps / door / pickup) does NOT run (C's
    # postmov gates its tail on MMOVE_MOVED, monmove.c 1472).
    j, inv_events = dog_invent(world, mon, udist, rng)
    events += inv_events
    if j == 2 or not mon.alive:
        return MMOVE_DIED, events
    if j == 1:
        # C: goto newdogpos with no move -- the tail's `nix != omx` is
        # false, so this is the plain MMOVE_MOVED return (1358)
        return MMOVE_MOVED, events
    # C 1040-1042: the whappr arm (Wave 80) -- a pet that answered a
    # whistle within the last 5 turns (the petcall wake wrote
    # `whistletime = world.turn`, mon.c 4401) approaches eagerly
    whappr = world.turn - edog(mon).whistletime < 5
    # C 1044-1046: the dog_goal call
    appr, goal = dog_goal(world, mon, after, udist, whappr, rng)
    if appr == -2:
        return MMOVE_NOTHING, events
    # SKIP: dogmove.c 1048-1056 — needs conflict — the Conflict arm (dead, no conflict; the guardian-angel half needs minions too)
    # C 1064-1065: the allowflags + candidate scan
    allowflags = mon_allowflags(world, mon)
    poss, info = mfndpos(world, mon, allowflags)
    # C 1071-1080: the uncursedcnt pre-count -- the cursed-item avoid
    # arm's denominator (the port counts the uncursed, non-monster
    # squares; the monster-square skip mirrors C 1075-1076)
    uncursedcnt = 0
    for i, pos in enumerate(poss):
        blocker = world.monster_at(pos)
        if (
            blocker is not None
            and not blocker.is_hero
            and not (info[i] & ALLOW_M or info[i] & ALLOW_MDISP)
        ):
            continue
        if _cursed_object_at(world, pos):
            continue
        uncursedcnt += 1
    # C 1082-1083: the should_displace pre-compute
    better_with_displacing = _should_displace(world, mon, poss, info, goal)
    # C 1085-1269: the selection loop
    chcnt = 0  # C 1085
    chi = -1  # C 1086
    nix, niy = omx, omy  # C 1029-1030 (the newdogpos init)
    nidist = dist2((nix, niy), goal)  # C 1087's GDIST(nix, niy)
    do_eat = False
    eat_item: Optional[Item] = None
    for i, pos in enumerate(poss):
        # SKIP: dogmove.c 1094-1096 — needs leash — the drag-along arm (dead, no leash)
        # SKIP: dogmove.c 1098-1100 — needs minions — the guardian-angel stay-close arm (dead, no minions)
        # C 1102: the ranged_only flag (C's FIXME 1144-1146 makes it a
        # no-op `continue` anyway -- the flag's only live trace is the
        # best_target draw stream, kept faithful below)
        blocker = world.monster_at(pos)
        if blocker is not None and not blocker.is_hero and info[i] & ALLOW_M:
            # C 1104-1172: the ALLOW_M attack arm
            mtmp2 = blocker
            # C 1121: the balk weight -- the pet's audacity based on its
            # fraction of max HP
            ptr = mon.mdata
            assert ptr is not None
            balk = mon.m_lev + ((5 * mon.hp) // mon.max_hp) - 2
            mdef_ptr = mtmp2.mdata
            mdef_lev = mdef_ptr.mlevel if mdef_ptr is not None else 0
            if mdef_lev >= balk or mtmp2.mtame:
                # C 1123-1124: the level / both-tame skips (Conflict dead)
                continue
            # C 1126-1129: the low-HP / guardian / leader peaceful skip
            # (the max_passive_dmg arm is dead -- no passive damage
            # model; the MS_GUARDIAN / MS_LEADER arms read the row)
            if (
                (mon.hp * 4 < mon.max_hp)
                or (mdef_ptr is not None and mdef_ptr.msound == MS_GUARDIAN)
                or (mdef_ptr is not None and mdef_ptr.msound == MS_LEADER)
            ) and mtmp2.mpeaceful:
                continue
            # C 1132-1143: the floating-eye / cube / petrifying skips
            # (C's three-way disjunction; each rn2(10) die is spent only
            # when its own species test passes -- C's short-circuit).
            # C's common arm (1138-1142): the foe is skipped UNLESS a
            # ranged attack on it is viable (dist2 > 2 AND best_target
            # names THIS foe -- the best_target draw stream is spent on
            # the far squares only).  C's FIXME (1144-1146) then makes
            # `ranged_only` a full `continue` anyway, so the skip is a
            # full skip either way -- the die stream is the only
            # observable (the port keeps C's order verbatim).
            skip_foe = False
            if (
                mdef_ptr is not None
                and mdef_ptr.pmidx == PM_FLOATING_EYE
                and _rn2(rng, 10)
                and not is_blind(mon)
                and haseyes(ptr)
                and not is_blind(mtmp2)
                and not bool(mdef_ptr.mflags1 & M1_SEE_INVIS)
            ):
                skip_foe = True
            if (
                mdef_ptr is not None
                and mdef_ptr.pmidx == PM_GELATINOUS_CUBE
                and _rn2(rng, 10)
            ):
                skip_foe = True
            if (
                mdef_ptr is not None
                and touch_petrifies(mdef_ptr)
                and not resists_ston(ptr)
            ):
                skip_foe = True
            if skip_foe:
                # C 1138-1141: the foe is skipped unless a ranged attack
                # on it is viable (dist2 > 2 AND best_target names THIS
                # foe); C 1144-1146's FIXME then makes `ranged_only` a
                # full skip anyway, so the skip is a full skip either
                # way -- the best_target draw stream (the far squares
                # only) is the arm's only observable
                if dist2(mon.pos, mtmp2.pos) <= 2 or (
                    best_target(world, mon, False, rng) is not mtmp2
                ):
                    continue
            # C 1148-1149: the `after` arm -- the port's `after` is 0
            # (the dochug caller's shape), so this never fires
            if after:
                return MMOVE_NOTHING, events
            # C 1151-1153: the attack (gb.bhitpos / gn.notonhead are
            # dead -- no long worms; the target is the monster's square)
            mstatus, atk_events = run_effects(
                world, mattackm(world, mon, mtmp2, rng), rng
            )
            events += atk_events
            # C 1156-1157: the aggressor died
            if mstatus & M_ATTK_AGR_DIED:
                return MMOVE_DIED, events
            # C 1159-1170: the return attack -- the port's m_move_aggress
            # shape (the movement accumulator gate); C's gate here is
            # `rn2(4) && mtmp2->mlstmv != svm.moves && !onscary &&
            # monnear` (the mlstmv / onscary / monnear arms are dead /
            # the port's accumulator gate stands in)
            if (
                (mstatus & (M_ATTK_HIT | M_ATTK_DEF_DIED)) == M_ATTK_HIT
                and _rn2(rng, 4)
                and mtmp2.movement > _rn2(rng, NORMAL_SPEED)
            ):
                if mtmp2.movement > NORMAL_SPEED:
                    mtmp2.movement -= NORMAL_SPEED
                else:
                    mtmp2.movement = 0
                ret_status, ret_events = run_effects(
                    world, mattackm(world, mtmp2, mon, rng), rng
                )
                events += ret_events
                # C 1168-1169: the defender (the original aggressor) died
                if ret_status & M_ATTK_DEF_DIED:
                    return MMOVE_DIED, events
            # C 1171: the attack ended the move
            return MMOVE_DONE, events
        if blocker is not None and not blocker.is_hero and info[i] & ALLOW_MDISP:
            # C 1173-1182: the ALLOW_MDISP displacement arm
            if better_with_displacing and not _undesirable_disp(world, mon, pos):
                from .mhitm import mdisplacem  # local import

                mstatus, disp_events = run_effects(
                    world, mdisplacem(world, mon, blocker, False, rng), rng
                )
                events += disp_events
                if mstatus & M_ATTK_DEF_DIED:
                    return MMOVE_DIED, events
                return MMOVE_NOTHING, events
        # SKIP: dogmove.c 1184-1188 — needs kicked-location — the m_avoid_kicked_loc / m_avoid_soko_push_loc arms (dead: no kicked-monster state, no sokoban)
        # C 1190-1212: the trap-avoid arm -- a pet avoids a SEEN trap
        # square (the 1/40 step-on-anyway coin is C's `rn2(40)`; the
        # port keeps it).
        # SKIP: dogmove.c 1201-1203 — needs leash — the whimper arm (dead, no leash)
        trap = t_at(world, pos)
        if trap is not None and info[i] & ALLOW_TRAPS and trap.seen:
            if _rn2(rng, 40):
                continue
        # C 1216-1236: the dogfood eat-and-move arm -- a pet walks onto
        # a food square and eats it (the `goto newdogpos` shape: the eat
        # is deferred to after the move, C 1320-1323)
        food_item = _dog_food_candidate(world, mon, pos, rng)
        if food_item is not None:
            nix, niy = pos
            chi = i
            do_eat = True
            eat_item = food_item
            # C 1233: the `goto newdogpos` -- break out of the scan with
            # the food square as the target
            break
        # C 1239-1241: the cursed-item avoid arm -- a pet keeps looking
        # when it saw a cursed item and has an uncursed alternative
        if _cursed_object_at(world, pos) and uncursedcnt > 0 and _rn2(rng, 13):
            continue
        # C 1243-1254: the mtrack backtracking arm -- a candidate the
        # pet just left is skipped by the `rn2(MTSZ * (k - j))`
        # lottery (the tracking wave, PLAN-TRACK.md).  C's gate is
        # `!mleashed && distmin(mon, hero) > 5` (the leash arm dead);
        # `k` is the edog pet's uncursedcnt else cnt (the port's
        # len(poss)); C's own walk guard `j < MTSZ && j < k - 1` --
        # the edog-pet variant can stop at ONE memory slot when
        # uncursedcnt is 1.  The die is spent ONLY on a remembered
        # square (C's nested if); a zero roll falls through.
        if distmin(mon.pos, hero.pos) > 5:
            k = uncursedcnt if mon.edog is not None else len(poss)
            skip_sq = False
            for j in range(min(MTSZ, k - 1)):
                if j >= len(mon.mtrack):
                    # C's zeroed slots never match a live square
                    break
                if pos == mon.mtrack[j] and _rn2(rng, MTSZ * (k - j)):
                    skip_sq = True
                    break
            if skip_sq:
                continue  # C 1253: nxti -- the candidate is skipped
        # C 1256-1266: the selection disjunction -- the j > 0 arm's
        # wander dice are guarded by `!whappr` (C 1258, Wave 80): a
        # freshly-whistled pet never takes a step AWAY from its goal on
        # a lottery win, and spends NO die on the arm
        ndist = dist2(pos, goal)
        j = (ndist - nidist) * appr
        if (
            (j == 0 and not _rn2(rng, chcnt + 1))
            or j < 0
            or (
                j > 0
                and not whappr
                and (
                    (omx == nix and omy == niy and not _rn2(rng, 3))
                    or not _rn2(rng, 12)
                )
            )
        ):
            nix, niy = pos
            nidist = ndist
            if j < 0:
                chcnt = 0
            chi = i
    # C 1275-1276: the pet_ranged_attk tail (Wave 81) -- the pet
    # considers a ranged attack before it moves; any result other than
    # MMOVE_NOTHING ends the turn (MMOVE_DONE / MMOVE_DIED)
    ranged_status, ranged_events = pet_ranged_attk(world, mon, False, rng)
    events += ranged_events
    if ranged_status != MMOVE_NOTHING:
        return ranged_status, events
    # C 1278-1358: the newdogpos tail
    if nix != omx or niy != omy:
        # C 1282-1290: the ALLOW_U attack arm -- the pet attacks the hero
        if chi >= 0 and info[chi] & ALLOW_U:
            # SKIP: dogmove.c 1283-1286 — needs leash — the break-loose arm (dead, no leash)
            from .mhitu import mattacku  # local import: mhitu reads no cycle
            from .rules import run_effects

            _value, attack_events = run_effects(
                world, mattacku(world, mon.id, rng), rng
            )
            events += attack_events
            return MMOVE_DONE, events
        # SKIP: dogmove.c 1291-1294 — needs region — the m_in_out_region / m_digweapon_check arms (dead: no regions, no dig weapons)
        # C 1296-1323: the move (remove_monster / place_monster are the
        # port's actor.pos assignment); the cursemsg line is dead (the
        # port's cursed avoid has no reluctant-step message); C 1297's
        # `wasseen = canseemon(mtmp)` pre-read fed the cursemsg line --
        # dead with it (dog_eat's own ladder reads the sight itself)
        mon.pos = (nix, niy)
        # C 1315: the tracking memory -- the square the pet just left
        mon_track_add(mon, (omx, omy))
        if do_eat and eat_item is not None:
            # C 1320-1323: the deferred eat -- the pet eats the food it
            # walked onto (C's dog_eat with the OLD square as <x, y> --
            # the moved & ate on the same turn shape, 1321)
            eat_events, died = dog_eat(world, mon, eat_item, omx, omy, rng)
            events += eat_events
            if died:
                return MMOVE_DIED, events
        # C 1358: the move tail -- the postmov mintrap (C 1509) IS the
        # port's check_traps; the door arm + the pickup tail follow
        # (C's postmov order).  check_traps is an EFFECT-YIELDING
        # PRODUCER (PLAN-TRAP-PURE.md) -- the driver applies its
        # batches here.
        _, trap_events = run_effects(world, check_traps(world, mon.id, rng), rng)
        events += trap_events
        events += _postmov_door(world, mon, rng)
        tail_events, tail_status = monster_pickup_hook(world, mon, rng)
        events += tail_events
        if tail_status:
            return MMOVE_DIED, events
        return MMOVE_MOVED, events
    # SKIP: dogmove.c 1324-1357 — needs leash — the leash kludge arm (dead, no leash)
    return MMOVE_MOVED, events


def dog_starve(world: World, mon: Monster):
    """C: dogmove.c#dog_starve (349-360) -- the pet starved to death.
    An EFFECT-YIELDING GENERATOR (the pet-hunger purity wave): the
    message ladder's line is yielded, then the forced-kill ``DamageEvent``
    rides its own batch so the driver applies it before the producer
    resumes -- C's ``mondied`` (359) runs the death hook (the AT_BOOM
    spore chain applies through ``process_events``).

    The message ladder: the leash arm (352-353) is dead (no leash), so
    the live shape is the cansee "<name> starves." line or the
    hallucinated / plain "You feel (bummed|sad) for a moment." line,
    then C's ``mondied`` -- the port's forced-kill shape (the
    ``_explmm`` / ``monstone`` idiom: a ``DamageEvent`` of the monster's
    full hp, message suppressed; the death hook still runs).
    SKIP: dogmove.c 352-353 — needs leash — the "leash goes slack" arm (dead, no leash)

    C's `Hallucination` read is the HERO's hallucination counter (the
    standing per-actor-state rule).
    """
    from .vision import can_see  # local import: vision reads no cycle

    if can_see(world, mon.pos):
        # C 354-355: pline_mon(mtmp, "%s starves.", Monnam(mtmp))
        yield [MessageEvent(f"The {mon.name} starves.")]
    else:
        # C 356-358: You_feel("%s for a moment.", Hallucination ? "bummed"
        # : "sad")
        mood = "bummed" if is_hallucinating(world.hero) else "sad"
        yield [MessageEvent(f"You feel {mood} for a moment.")]
    # C 359: mondied(mtmp) -- the port's forced-kill shape (the driver
    # applies the DamageEvent through apply_damage: message suppressed,
    # the death hook runs for a spore victim)
    if mon.alive:
        yield [
            DamageEvent(
                target=mon.id,
                amount=mon.hp,
                damage_type=DamageType.MELEE,
                source=mon.id,
            )
        ]


def dog_hunger(world: World, mon: Monster):
    """C: dogmove.c#dog_hunger (364-396) -- the pet's hunger, an
    EFFECT-YIELDING GENERATOR (the pet-hunger purity wave, the tree's
    last L1 producer): every state write is an intent the driver
    ``core.rules.run_effects`` applies BEFORE the producer resumes, so
    the DEADMONSTER re-read (378-381) sees the APPLIED world -- C's
    shape.  C's TRUE-on-starvation return has NO port counterpart (the
    caller reads the death through the alive re-read, as before).
    The clock is ``world.turn`` (C's ``svm.moves``).

    The live subset, in C's order: the ``moves > hungrytime + DOG_WEAK``
    head (366); the non-carnivore / non-herbivore arm (367-369: the
    clock simply resets -- C's comment "but not too high; it might
    polymorph" is the polymorph wave's); the starving arm (370-388:
    the ``mhpmax / 3`` halving with the penalty book, the confusion,
    the hp clamp, the DEADMONSTER re-read -> dog_starve, the seen
    "confused from hunger." line, the couldsee ``beg()`` line and the
    worried line, then ``stop_occupation``); and the starvation arm
    (389-393: ``moves > hungrytime + DOG_STARVE`` or dead).

    The intent set: the edog clock / penalty writes are ``EdogEvent``
    intents (``core.rules.apply_edog``), the ``mconf = 1`` is a
    ``StatusEvent(effect="confusion")`` intent (``apply_confusion`` --
    C's bare ``mconf = 1`` is the port's confusion setter; the setter
    speaks NOTHING on a >0 duration), the hp clamp is a ``DamageEvent``
    intent (the driver's apply clamps to 0 on death, the same end state
    C's clamp leaves a dead pet), and the forced kill yields
    ``dog_starve``'s batches (``yield from``).

    The named skips: C's ``couldsee -> beg(mtmp)`` arm and
    ``stop_occupation`` (388) -- each with its marker line below.
    SKIP: dogmove.c 384-385 — needs beg — the ``beg(mtmp)`` arm (beg is not ported, no beg message; the port's vision has no lit-radius model, so the couldsee half of the ladder folds into the cansee test and the blind hero reads the worried line)
    SKIP: dogmove.c 388 — needs occupation-interrupt — ``stop_occupation`` (the call WRITES ``world.occupation`` and a producer may not write; the hunger wave's own pins never carried an occupation and C's observable here is only the "You stop eating." line of a meal the port's own framework prints on ITS tick)
    """
    ed = edog(mon)  # C's `struct edog *edog` parameter (MONS edog extra)
    if world.turn <= ed.hungrytime + DOG_WEAK:
        return  # C 366: not (yet) hungry enough to matter
    ptr = mon.mdata
    if ptr is not None and not (carnivorous(ptr) or herbivorous(ptr)):
        # C 367-369: a non-carnivore / non-herbivore just resets the clock
        yield [
            EdogEvent(target=mon.id, field="hungrytime", value=world.turn + DOG_WEAK)
        ]
        return
    if not ed.mhpmax_penalty:
        # C 370-377: the starving pet's max HP is cut to a third
        # ("starving pets are limited in healing")
        newmhpmax = mon.max_hp // 3
        # C 373-375: mconf = 1, the penalty book and the max-HP halving
        # ride ONE batch -- the driver applies them all (in C's order)
        # before the producer resumes, so the clamp and the
        # DEADMONSTER re-read below see the APPLIED world (C's shape)
        yield [
            StatusEvent(target=mon.id, effect="confusion", duration=1, message=False),
            EdogEvent(
                target=mon.id,
                field="mhpmax_penalty",
                value=mon.max_hp - newmhpmax,
            ),
            EdogEvent(target=mon.id, field="max_hp", value=newmhpmax),
        ]
        if mon.hp > mon.max_hp:
            # C 376-377: the hp clamp -- the port's shape is a
            # DamageEvent of the overshoot (the driver's apply clamps
            # to 0; a dead pet ends dead either way, and the death hook
            # runs through the applied damage)
            yield [
                DamageEvent(
                    target=mon.id,
                    amount=mon.hp - mon.max_hp,
                    damage_type=DamageType.MELEE,
                    source=mon.id,
                )
            ]
        if not mon.alive:
            # C 378-381: DEADMONSTER(mtmp) -> dog_starve, return TRUE
            yield from dog_starve(world, mon)
            return
        from .vision import can_see, could_see  # local import

        if can_see(world, mon.pos):
            # C 382-383: pline_mon(mtmp, "%s is confused from hunger.",
            # Monnam(mtmp))
            yield [MessageEvent(f"The {mon.name} is confused from hunger.")]
        elif could_see(world, mon.pos):
            # SKIP: dogmove.c 384-385 — needs beg — beg(mtmp) (not ported; no message, no draw)
            pass
        else:
            # C 386-387: You_feel("worried about %s.", y_monnam(mtmp))
            yield [MessageEvent(f"You feel worried about the {mon.name}.")]
        # SKIP: dogmove.c 388 — needs occupation-interrupt — stop_occupation (the call writes world.occupation; the producer may not write)
    elif world.turn > ed.hungrytime + DOG_STARVE or not mon.alive:
        # C 389-393: the starvation arm
        yield from dog_starve(world, mon)


def _cursed_object_at(world: World, pos: Pos) -> bool:
    """C: cursed_object_at(nx, ny) -- is there a cursed object on the
    floor at `pos`?  The port scans the floor pile."""
    for item in world.items_at(pos):
        if item.cursed:
            return True
    return False


def _dog_food_candidate(world: World, mon: Monster, pos: Pos, rng) -> Optional[Item]:
    """C 1216-1236's dogfood test for a candidate square: the best
    food-grade item the pet could eat there (the lower the rank the
    better; the cursed-concealing food is still eaten -- C's comment).
    Returns None when no food is on the square."""
    best: Optional[Item] = None
    best_rank = MANFOOD + 1
    for item in world.items_at(pos):
        rank = dogfood(world, mon, item, rng)
        if rank < best_rank and rank < MANFOOD:
            best = item
            best_rank = rank
    return best


def dog_nutrition(world: World, mon: Monster, item: Item) -> int:
    """C: dogmove.c#dog_nutrition (155-214) -- the nutritional value a
    pet gets from `item`, and the ``meating`` counter it sets (C
    writes ``mtmp->meating`` here; the port keeps the write and
    returns the nutrit).

    The live subset: the FOOD_CLASS arms (the CORPSE row reads the
    species' cnutrit and ``3 + (cwt >> 6)`` for the meal counter, every
    other food the row's nutrition / delay) and the msize multiplier
    table (172-192: TINY x8 / SMALL x6 / MEDIUM x5 / LARGE x4 / HUGE
    x3 / GIGANTIC x2).  The COIN_CLASS arm (197-203) is live (the
    quan / 20 table; the pet's gold eating).  The generic arm (204-212,
    the cube eating odd stuff) is live too (``owt / 2 + 1``).
    ``oeaten``'s eaten_stat halving (193-196) is a named skip -- the
    marker is the code site below (the row below records it).
    SKIP: dogmove.c 193-196 — needs eaten-food-tables — the ``eaten_stat`` halving (a partially eaten piece: the port's Item.oeaten halves the HERO's value only; C's eaten_stat needs the eaten food's own table)
    """
    from .mkobj import weight as _weight  # local import
    from .objects import OBJECTS, ObjClass

    row = OBJECTS[item.otyp] if item.otyp else None
    if row is not None and int(row.oclass) == int(ObjClass.FOOD):
        if item.otyp == int(O.CORPSE) and item.corpsenm >= 0:
            ptr = MONS[item.corpsenm]
            assert ptr is not None
            mon.meating = 3 + (ptr.cwt >> 6)
            nutrit = ptr.cnutrit
        else:
            mon.meating = row.delay
            nutrit = row.nutrition
        # SKIP: dogmove.c 193-196 — needs eaten-food-tables — the oeaten eaten_stat halving (the docstring's marker)
        if mon.mdata is not None:
            size = mon.mdata.msize
            if size == 0:  # MZ_TINY
                nutrit *= 8
            elif size == 1:  # MZ_SMALL
                nutrit *= 6
            elif size == 2:  # MZ_MEDIUM
                nutrit *= 5
            elif size == 3:  # MZ_LARGE
                nutrit *= 4
            elif size == 4:  # MZ_HUGE
                nutrit *= 3
            elif size == 7:  # MZ_GIGANTIC
                nutrit *= 2
        return nutrit
    if row is not None and int(row.oclass) == int(ObjClass.COIN):
        # C 197-203: gold -- meating = quan / 2000 + 1, nutrit = quan / 20
        mon.meating = item.quan // 2000 + 1
        if mon.meating < 0:
            mon.meating = 1
        nutrit = item.quan // 20
        if nutrit < 0:
            nutrit = 0
        return nutrit
    # C 204-212: the generic arm -- meating = owt / 20 + 1, nutrit =
    # 5 * the row's nutrition (the port reads the weight through
    # mkobj.weight, the meatmetal convention: a fixture's owt may be
    # stale)
    mon.meating = _weight(world, item) // 20 + 1
    return 5 * (row.nutrition if row is not None else 0)


def dog_eat(
    world: World, mon: Monster, item: Item, x: int, y: int, rng
) -> Tuple[List[Event], bool]:
    """C: dogmove.c#dog_eat (216-347) -- the pet eats an object.
    Returns ``(events, died)`` -- C's `2 if DEADMONSTER(mtmp) else 1`
    re-read (346) as the port's bool; the callers translate it (C's
    `== 2` tests are dog_invent's return and dog_move's tail).

    The live subset, in C's order: the hungrytime floor (230-231), the
    nutrit (232, which also writes ``mon.meating``), ``hungrytime +=
    nutrit`` (240), ``mconf = 0`` (241), the penalty restoration
    (242-246), the FLEETIME halving (247-248 -- LIVE: C's own arm,
    the port reads ``mon.mflee`` / ``mon.mfleetim``), the ``mtame++``
    below 20 (249-250 -- the port keeps the Wave-78 ``mon.mtame`` truthy
    guard: an UNTAMED monster never grows in C either, the eat sites
    are pet-only), the newsym pair (251-254 -- the port's display
    no-op, the newsym convention), the food-stack split (262-263: a
    food stack is eaten ONE at a time), the pool arm (266-268 -- no
    message on water, the C's own TODO), the cansee message ladder
    (274-297: the tunnels "digs in" variant or the "eats" line with the
    C's own shape, the pool-suppressed square reads ``is_pool`` of the
    pet's CURRENT square), the rust-monster oerodeproof spit-out arm
    (302-313: the item SURVIVES -- the consume is in the ELSE, C's
    own shape), the DOGFOOD reward arm (315-333: a dogfood-
    ranked item with an invlet -- the hero dropped / threw it -- raises
    ``apport += 200 // (dropdist + moves - droptime)`` with C's
    ``<= 0 -> 1`` clamp) and the Wave-70 ``_m_consume_obj`` (343).
    ``devour``'s absence keeps C's devour-worded lines out too.

    The named skips are the module docstring's marker block (the
    devour halving, the shop-billing arms, the royal-jelly arm, the
    mstun write and the unreachable "It eats ..." arm -- spans
    verified against the clone there); the spit-out arm's ``mstun = 1``
    write gets a row here too:
    SKIP: dogmove.c 307 — needs mon-stun — the spit-out arm's ``mstun = 1`` write (no monster-stun field; the module docstring carries the rest)
    """
    from .monmove import _m_consume_obj  # local import: same module family
    from .vision import can_see  # local import: vision reads no cycle

    events: List[Event] = []
    ed = edog(mon)  # C's `struct edog *edog` parameter (MONS edog extra)
    # C 230-232: the hungrytime floor, then the nutrit (which also
    # writes mon.meating)
    if ed.hungrytime < world.turn:
        ed.hungrytime = world.turn
    nutrit = dog_nutrition(world, mon, item)
    # SKIP: dogmove.c 234-239 — needs throw-food — the devour halving (no TRUE caller; the module docstring's marker)
    # C 240-246: the clock moves, the confusion clears, the starvation
    # debt is repaid
    ed.hungrytime += nutrit
    mon.confused = 0
    if ed.mhpmax_penalty:
        mon.max_hp += ed.mhpmax_penalty
        ed.mhpmax_penalty = 0
    # C 247-248: the flee timer halves (a fed pet stops running away)
    if mon.mflee and mon.mfleetim > 1:
        mon.mfleetim //= 2
    # C 249-250: the tameness grows with every meal (a fed pet loves
    # its master); the port keeps the Wave-78 truthy guard (the eat
    # sites are pet-only in C, so the guard is unobservable there)
    if mon.mtame and mon.mtame < 20:
        mon.mtame += 1
    # C 251-254: the newsym pair (moved & ate on the same turn) -- the
    # port's display no-op (the newsym convention)
    # C 262-263: a food stack is eaten ONE at a time
    if item.quan > 1 and int(item.oclass) == int(ObjClass.FOOD):
        from .mkobj import splitobj  # local import: mkobj reads no cycle

        item = splitobj(world, item, 1)
    # SKIP: dogmove.c 264-265 — needs shop-billing — the suppress_price head (the module docstring carries the 298-301 / 334-342 rows)
    if is_pool(world.map.tile_at(mon.pos).typ):
        # C 266-268: don't print the object (the C's own TODO: the sea
        # monster reveal)
        pass
    elif can_see(world, mon.pos):
        # C 274-297: the message ladder.  The port folds C's `sawpet`
        # (cansee(x, y) && mon_visible) and `seeobj` (cansee(mx, my))
        # into the single cansee of the pet's square (the standing
        # vision divergence); the tunnels arm (286-287) is C's.
        if mon.mdata is not None and tunnels(mon.mdata):
            # C 287: pline_mon(mtmp, "%s digs in.", noit_Monnam(mtmp))
            events.append(MessageEvent(f"The {mon.name} digs in."))
        else:
            # C 289-292: pline_mon(mtmp, "%s eats %s.", noit_Monnam,
            # obj_name) -- the port's own item name (the standing
            # doname divergence)
            events.append(MessageEvent(f"The {mon.name} eats {item.name}."))
    # C 302-344: the spit-out arm vs the consume arm
    if (
        mon.mdata is not None
        and mon.mdata.pmidx == PM_RUST_MONSTER
        and item.oerodeproof
    ):
        # C 302-313: the rustproofing is gone (the item SURVIVES --
        # C's consume is in the ELSE); the "spits ... out in disgust"
        # line is verbose-gated in C (the standing verbose-always-on
        # convention).  The deferred arms are the markers below.
        # SKIP: dogmove.c 304-305 — needs shop-billing — the costly_alteration(COST_DEGRD) head of the unpaid spit-out arm
        # SKIP: dogmove.c 307 — needs mon-stun — the mstun = 1 write (no monster-stun field)
        item.oerodeproof = False
        if can_see(world, mon.pos):
            events.append(
                MessageEvent(f"The {mon.name} spits {item.name} out in disgust!")
            )
    else:
        # C 315-333: the DOGFOOD reward arm -- a dogfood-ranked item
        # the HERO dropped or threw (C's invlet test) raises the pet's
        # fetch skill
        if dogfood(world, mon, item, rng) == DOGFOOD and item.invlet:
            ed.apport += 200 // (ed.dropdist + world.turn - ed.droptime)
            if ed.apport <= 0:
                # C 322-332: the impossible() arm -- the port clamps
                # like C does (the unreachable-in-C fiction stays)
                ed.apport = 1
        consume_events, died = _m_consume_obj(world, mon, item, rng)
        events += consume_events
        # C 346: the DEADMONSTER re-read
        return events, not mon.alive
    # C 346: the spit-out arm's re-read (the pet never died)
    return events, not mon.alive


# ------------------------------------------------------------
# The mimic family (C: dogmove.c 1431-1543) -- the pet's quick
# disguise (Wave 258)
# ------------------------------------------------------------


# C: dogmove.c 1431-1447 -- the qm[] choice table (a pet-species pair
# that thinks about another species, the sink furniture row and the
# tripe-ration default at the end).  The PM anchors resolve through
# PM_NAMES per the house idiom; S_DOG / S_sink / TRIPE_RATION are the
# C constants the table's rows name.
def _qm_table() -> List[Tuple[int, int, int, int]]:
    """The qm[] rows: (mndx, mlet, mappearance, m_ap_type).  mndx 0 /
    mlet 0 mean "any"; the last row is the default (the tripe ration)."""
    return [
        (PM_LITTLE_DOG, 0, PM_KITTEN, int(MapAppearance.M_AP_MONSTER)),
        (PM_DOG, 0, PM_HOUSECAT, int(MapAppearance.M_AP_MONSTER)),
        (PM_LARGE_DOG, 0, PM_LARGE_CAT, int(MapAppearance.M_AP_MONSTER)),
        (PM_KITTEN, 0, PM_LITTLE_DOG, int(MapAppearance.M_AP_MONSTER)),
        (PM_HOUSECAT, 0, PM_DOG, int(MapAppearance.M_AP_MONSTER)),
        (PM_LARGE_CAT, 0, PM_LARGE_DOG, int(MapAppearance.M_AP_MONSTER)),
        (PM_HOUSECAT, 0, PM_GIANT_RAT, int(MapAppearance.M_AP_MONSTER)),
        # C 1445: the sink-furniture row (S_DOG is a monster class, the
        # sink is a Cmap furniture symbol -- glyph.Cmap, not monst_defs).
        (0, int(S_DOG), int(Cmap.S_sink), int(MapAppearance.M_AP_FURNITURE)),
        (0, 0, int(OType.TRIPE_RATION), int(MapAppearance.M_AP_OBJECT)),
    ]


# C: dogmove.c 1438-1444's PM anchors (the house idiom: resolved from
# the recorded C ordering, the PM_NAMES table).
PM_LITTLE_DOG = PM_NAMES.index("little dog")
PM_DOG = PM_NAMES.index("dog")
PM_LARGE_DOG = PM_NAMES.index("large dog")
PM_KITTEN = PM_NAMES.index("kitten")
PM_HOUSECAT = PM_NAMES.index("housecat")
PM_LARGE_CAT = PM_NAMES.index("large cat")
PM_GIANT_RAT = PM_NAMES.index("giant rat")


def finish_meating(world: World, mtmp: Monster) -> None:
    """C: dogmove.c#finish_meating (1449-1459) -- the meal counter ends:
    clear ``meating``, and when the monster was disguised (a mimic it
    ate) and is NOT itself a mimic, reset the disguise and repaint the
    square."""
    from .display import newsym  # local import: display reads no cycle

    mtmp.meating = 0
    if mtmp.m_ap_type != int(MapAppearance.M_AP_NOTHING) and (
        mtmp.mdata is None or mtmp.mdata.mlet != S_MIMIC
    ):  # restored
        # was eating a mimic and now the appearance needs resetting
        mtmp.m_ap_type = int(MapAppearance.M_AP_NOTHING)
        mtmp.mappearance = 0
        newsym(world, mtmp.pos)


def mnum_leashable(mnum: int) -> bool:
    """C: dogmove.c#mnum_leashable (1463-1471) -- a variation of
    leashable() that takes a PM_ index (the helper is live; the port has
    no leash state, so only quickmimic's was_leashed arm would read it)."""
    from .mondata import has_head, nolimbs, unsolid
    from .monst_defs import HIGH_PM, LOW_PM, PM_LONG_WORM

    if mnum < LOW_PM or mnum > HIGH_PM:
        return False
    if mnum == PM_LONG_WORM:
        return False
    row = MONS[mnum]
    if row is None or unsolid(row):
        return False
    # C 1468: ``!nolimbs(&mons[mnum]) || has_head(&mons[mnum])``.
    return not nolimbs(row) or has_head(row)


def quickmimic(world: World, mtmp: Monster, rng) -> List[Event]:
    """C: dogmove.c#quickmimic (1473-1543) -- a pet that just ate a
    mimic corpse takes on a quick disguise: pick a qm[] row, set the
    disguise state and (when the hero can spot it) say what it now
    looks like.  Returns the ``You sense ...`` message(s) (the
    producer->events pattern; the caller appends them).

    Named divergences:

    - the ``was_leashed`` arm (1477 / 1527-1532) is dead -- the port has
      no ``mleashed`` field (the standing ``leash`` token);
    - C's ``glyph_at`` change test (1533) always answers "no change"
      (the port's glyph_at is a constant sentinel), so the message is
      always the "feels rather ...-ish." arm (C's else arm);
    - C's ``y_monnam`` / ``pmname`` / ``OBJ_DESCR`` / ``OBJ_NAME``
      ``what`` ladder reduces to the port's name helpers (the standing
      ``objname`` / ``mon-nam`` divergences).
    """
    from .display import newsym
    from .props import Prop, has_property
    from .steed import DISMOUNT_POLY, current_steed, dismount_steed
    from .vision import can_see

    events: List[Event] = []
    if has_property(world, world.hero, Prop.PROT_FROM_SHAPE_CHANGERS) or (
        not mtmp.meating
    ):
        return events

    # C 1483-1490: the steed head -- a steed that mimics is dismounted
    # (DISMOUNT_POLY) BEFORE the shape changes, so the dismount refers
    # to the original shape.
    steed = current_steed(world)
    if steed is not None and steed.id == mtmp.id:
        events += dismount_steed(world, DISMOUNT_POLY, rng)

    # C 1492-1502: the qm[] pick -- a do/while that BREAKS on a match
    # and falls through to the default row (SIZE(qm) - 1) when trycnt
    # runs out.  C's ``while (--trycnt > 0)`` spends 5 rolls on a miss.
    qm = _qm_table()
    idx = 0
    trycnt = 5
    while True:
        idx = _rn2(rng, len(qm))
        row = qm[idx]
        if row[0] != 0 and mtmp.mdata is not None and monsndx(mtmp.mdata) == row[0]:
            break
        if row[1] != 0 and mtmp.mdata is not None and mtmp.mdata.mlet == row[1]:
            break
        if row[0] == 0 and row[1] == 0:
            break
        trycnt -= 1
        if trycnt == 0:
            break
    if trycnt == 0:
        idx = len(qm) - 1

    buf = _y_monnam(mtmp)  # C 1504: y_monnam(mtmp)
    spotted = _canspotmon(world, mtmp)
    seeloc = can_see(world, mtmp.pos)

    mtmp.m_ap_type = qm[idx][3]
    mtmp.mappearance = qm[idx][2]

    if spotted or seeloc or _canspotmon(world, mtmp):
        what = _mimic_what(world, mtmp)
        newsym(world, mtmp.pos)
        # C 1527-1532: the leash-slack arm -- dead (no mleashed field)
        # C 1533-1539: the glyph-change test always answers "no change"
        # (the port's glyph_at is a constant sentinel), so the message
        # is always the "feels rather ...-ish." arm.
        events.append(MessageEvent(f"You sense that {buf} feels rather {what}."))
    return events


def _y_monnam(mon: Monster) -> str:
    """C: y_monnam(mtmp) -- "your <pet>" / "the <mon>" / "Fido" (the
    steed._y_monnam precedent; the port has no per-monster name)."""
    if mon.mtame:
        return f"your {mon.name}"
    return f"the {mon.name}"


def _canspotmon(world: World, mon: Monster) -> bool:
    """C: canspotmon(mon) -- the tame._canspotmon stand-in (the monster
    is on the current level and the hero can see it)."""
    from .vision import can_see

    return mon.lev == world.lev and can_see(world, mon.pos)


def _mimic_what(world: World, mon: Monster) -> str:
    """C's ``what`` ladder (dogmove.c 1513-1524): the furniture
    explanation, the object's description / name, the monster's name, or
    "something".  The port reduces it to the name helpers (the standing
    objname / mon-nam divergences); the furniture arm reads the sink
    explanation (the sole furniture row in qm[])."""
    from .monst import monname
    from .objects import OBJECTS
    from .uhitm import _mgender

    if mon.m_ap_type == int(MapAppearance.M_AP_FURNITURE):
        if mon.mappearance == int(Cmap.S_sink):
            return "a sink"
        return "something"
    if mon.m_ap_type == int(MapAppearance.M_AP_OBJECT):
        descr = world.obj_tables.descr_of(mon.mappearance)
        if descr:
            return descr
        name = OBJECTS[mon.mappearance].name
        if name:
            return name
        return "something"
    if mon.m_ap_type == int(MapAppearance.M_AP_MONSTER):
        row = MONS[mon.mappearance]
        if row is not None:
            return monname(row, _mgender(mon))
        return "something"
    return "something"
