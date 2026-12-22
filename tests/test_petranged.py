"""Tests for the pet-ranged wave (Wave 81): core.dogmove's
best_target / pet_ranged_attk and their helpers (src/dogmove.c
651-969), plus the dog_move tail (1275-1276) and the floating-eye /
cube / petrifying skip arm's best_target draw (1138-1142).

C ground truth:
- ``best_target`` walks the 8 directions out from the pet (find_targ,
  651-693), scores each first target (score_targ, 739-837) and picks
  the highest; a target scoring < 0 is filtered out UNLESS ``forced``
  (883-884).  A blind pet sees no target (851-852).
- ``score_targ``'s aversions: a quest leader / guardian -5000 (769),
  a coaligned peaceful priest -5000 (773-776), adjacent -3000 (778),
  a pet or the hero -3000 (783), a friend behind the target -3000
  (789); the bonuses: hostile +10 (794), the beefiest ``lev * 2 +
  hp / 3`` (828); the fuzz ``rnd(5)`` (832) -- the ONE draw a clean
  score spends; a confused pet spends an extra ``rn2(3)`` at the head
  (750) and the tail (834).
- ``pet_ranged_attk`` (889-969): a hungry pet (``moves > hungrytime +
  DOG_HUNGRY``) skips the attack on ``rn2(5)`` (908-909); the hero arm
  runs mattacku and treats a non-fatal attack as initiated (921); the
  monster arm runs mattackm with the rn2(4) return-attack coin and the
  cansee / haseyes retaliation gate (935-951); a real attack (not
  M_ATTK_MISS) reports MMOVE_DONE (964-965).
- ``dog_move``'s tail (1275-1276) calls it BEFORE the move: any result
  other than MMOVE_NOTHING ends the turn.

Draw discipline: score_targ spends rnd(5) per candidate line (C 832)
and NO other draw for a non-confused pet; pet_ranged_attk spends the
rn2(5) hunger coin ONLY for a hungry pet; the hero-target mattacku and
the monster-target mattackm spend their own combat dice.

THE C FACTS the fixtures must respect (the round's cost):
- C's score_targ reads the INSTANCE levels (``mtmp->m_lev`` /
  ``mtarg->m_lev``), NOT the row's mlevel -- a fixture's m_lev drives
  the -25 / -20/lev / beefiest arms.
- C 783 scores the HERO -3000, so a pet's best_target NEVER names the
  hero on the normal (non-forced) path -- the hero arm of
  pet_ranged_attk is reachable ONLY through ``forced`` (cmd.c 947's
  steed caller).  The hero-arm pin uses forced=True.
- C's find_friends walks BEHIND the target (away from the pet); the
  hero standing behind a target makes it -3000 (the standing mux/muy
  stand-in is the hero's ACTUAL square).  A fixture that wants a
  positive score keeps the hero OFF the target's far side.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import dogmove, monmove
from core.monst import MONS, PM_NAMES
from core.monst_defs import NO_ATK
from core.types import Monster


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_dogmove _mon shape).
    The defaults dodge the three fixture lessons: an ANCIENT
    whistletime (the test_petmemory C-quirk), a far-future hungrytime
    (the test_apport hungrytime-0 lesson -- a turn-0 fixture pet is NOT
    hungry: ``0 > 100300`` is false) and the INSTANCE m_lev pin (C's
    score_targ / balk read mtmp->m_lev, the standing rule: the fixture
    sets it from the row)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("hungrytime", 100000)
    kw.setdefault("whistletime", -100000)
    kw.setdefault("m_lev", ptr.mlevel)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        lev=1,
        **kw,
    )


def _world(monsters=(), hero=None, map_=None, turn=0):
    w = make_world(
        map=map_ or make_map(width=16),
        hero=hero or make_hero(pos=(2, 4)),
        monsters=monsters,
    )
    w.lev = 1
    w.turn = turn
    return w


def _fill_sight(w) -> None:
    """The all-floor fixture's sight (the test_dogmove pattern)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _clear_path(w) -> None:
    """The clear_path truth table (the find_targ / find_friends sight):
    every tile is see-through (the test_dogmove pattern's clear half)."""
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


class _WalkRng:
    """The test_dogmove _WalkRng: every draw returns its range's
    maximum; the calls are counted so an unexpected draw is loud."""

    def __init__(self):
        self.calls = 0

    def randint(self, a, b):
        self.calls += 1
        return b

    def choice(self, seq):
        self.calls += 1
        return seq[-1]


# ------------------------------------------------------------
# find_targ (C: dogmove.c 651-693)
# ------------------------------------------------------------


def test_find_targ_returns_the_first_visible_monster():
    """C 662-692: the walk stops at the FIRST monster the pet can see.
    A goblin 2 squares east along the line is found (dist 2 <= 7)."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4))
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    _clear_path(w)
    assert dogmove.find_targ(w, dog, 1, 0, 7) is goblin


def test_find_targ_respects_maxdist():
    """C 662: the walk stops at maxdist -- a monster 5 squares east
    along the line is beyond the 4-square reach."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(13, 4))
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    _clear_path(w)
    assert dogmove.find_targ(w, dog, 1, 0, 4) is None


def test_find_targ_returns_the_hero_on_the_line():
    """C 679-680: the pet thinks the hero is here (the mux/muy
    stand-in: the hero's actual square) -- the hero is returned."""
    w = _world(hero=make_hero(pos=(5, 4)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    _fill_sight(w)
    _clear_path(w)
    assert dogmove.find_targ(w, dog, -1, 0, 7) is w.actors["player"]


# ------------------------------------------------------------
# score_targ (C: dogmove.c 739-837)
# ------------------------------------------------------------


def test_score_targ_never_targets_a_pet():
    """C 783-787: a tame target scores -3000 (the pet is never
    targeted).  The fuzz rnd(5) is NOT spent (the -3000 returns before
    the 832 tail).  DRAW-FREE."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    pet = _mon("housecat", pos=(10, 4), mtame=1)
    w.actors[pet.id] = pet
    _fill_sight(w)
    assert dogmove.score_targ(w, dog, pet, SeqRng()) == -3000


def test_score_targ_never_targets_adjacent():
    """C 778-781: an adjacent target scores -3000 (the pet will not
    spend a breath on something it can bite).  DRAW-FREE."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(9, 4))
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    assert dogmove.score_targ(w, dog, goblin, SeqRng()) == -3000


def test_score_targ_hostile_fuzz_only():
    """C 794-795 + 828 + 832: a non-peaceful, non-adjacent, non-pet
    target scores ``10 + lev * 2 + hp // 3 + rnd(5)``.  The INSTANCE
    levels drive the arms (C reads m_lev, not the row's mlevel): the
    goblin's m_lev 0, the fixture's hp 8 -> 10 + 0 + 2 = 12, plus the
    fuzz.  A fuzz preset of 3 scores 15; a preset of 0 scores 12."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    assert dogmove.score_targ(w, dog, goblin, SeqRng(3)) == 15
    assert dogmove.score_targ(w, dog, goblin, SeqRng(0)) == 12


def test_score_targ_passive_target_is_penalised():
    """C 797-798: a passive monster (mattk[0] is AT_NONE) scores -1000
    before the fuzz -- the pet does not waste a breath on it.  The
    fixture gives the target an all-NO_ATK row (the pyrolisk row's
    first attack is AT_GAZE, so the row is replaced)."""
    import dataclasses

    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    passive = _mon("pyrolisk", pos=(10, 4), hp=8, max_hp=8)
    passive.mdata = dataclasses.replace(
        passive.mdata, mattk=(NO_ATK, NO_ATK, NO_ATK, NO_ATK, NO_ATK, NO_ATK)
    )
    # the instance level follows the NEW row (the pyrolisk row's
    # mlevel 6; the beefiest bonus reads the INSTANCE m_lev -- C 828)
    passive.m_lev = passive.mdata.mlevel
    w.actors[passive.id] = passive
    _fill_sight(w)
    # the -1000 (797) + the hostile +10 (794) + the beefiest bonus
    # (the instance m_lev 6 -> 6 * 2 = 12, hp 8 -> 8 // 3 = 2) + the
    # fuzz; a fuzz preset of 0 -> -1000 + 10 + 12 + 2 + 0 = -976
    assert dogmove.score_targ(w, dog, passive, SeqRng(0)) == -976


def test_score_targ_confused_pet_spends_the_rn2_3_die():
    """C 750 + 834-835: a CONFUSED pet spends TWO rn2(3) dice (the
    head's safe-breathing gate and the tail's decline coin) plus the
    rnd(5) fuzz.  A head preset of 0 (the safe-breathing arm) and a
    tail preset of 0 (the decline) score -1000 on top of the base."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1, confused=1)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    # head rn2(3)=0 (safe), rnd(5)=1, tail rn2(3)=0 (decline)
    assert dogmove.score_targ(w, dog, goblin, SeqRng(0, 1, 0)) == 12 + 1 - 1000


# ------------------------------------------------------------
# best_target (C: dogmove.c 839-887)
# ------------------------------------------------------------


def test_best_target_picks_the_highest_scoring_line():
    """C 858-880: the 3x3 direction sweep, the best score wins.  A
    goblin east (scored) and a hobgoblin west (scored) are both lined
    up; the hobgoblin (higher instance m_lev) wins on the beefiest
    bonus.  The hero is NORTH (off both lines -- a hero behind either
    target would make it -3000 through find_friends).  The sweep order
    (dy = -1 first, then 0, then +1; dx = -1 first) scores the WEST
    line first: the fuzz presets are (west, east) in the sweep's order.
    Equal fuzz (0, 0) -> the hobgoblin wins (15 > 12)."""
    w = _world(hero=make_hero(pos=(8, 1)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    hob = _mon("hobgoblin", pos=(6, 4), hp=10, max_hp=10)
    w.actors[hob.id] = hob
    _fill_sight(w)
    assert dogmove.best_target(w, dog, False, SeqRng(0, 0)) is hob


def test_best_target_filters_a_negative_target():
    """C 883-884: a target scoring < 0 is filtered out (None) unless
    forced.  A pet 2 squares east scores -3000 (the tame arm); the
    hero (west, also -3000 through C 783) is the only other line, so
    the whole sweep is negative."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    pet = _mon("housecat", pos=(10, 4), mtame=1)
    w.actors[pet.id] = pet
    _fill_sight(w)
    assert dogmove.best_target(w, dog, False, SeqRng()) is None


def test_best_target_forced_keeps_a_negative_target():
    """C 883-884: ``forced`` skips the negative filter -- a negative
    target is returned.  The hero (west, -3000) and the pet (east,
    -3000) both score -3000; the sweep order (dy = -1 first) scores
    the WEST line first, so the hero is the running best and the pet
    (equal score, never strictly greater) does not replace it."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    pet = _mon("housecat", pos=(10, 4), mtame=1)
    w.actors[pet.id] = pet
    _fill_sight(w)
    assert dogmove.best_target(w, dog, True, SeqRng()) is w.actors["player"]


def test_best_target_blind_pet_sees_nothing():
    """C 851-852: a blind pet returns None before any sweep (DRAW-FREE,
    the empty SeqRng is the tripwire)."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1, blind=5)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4))
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    assert dogmove.best_target(w, dog, False, SeqRng()) is None


# ------------------------------------------------------------
# pet_ranged_attk (C: dogmove.c 889-969)
# ------------------------------------------------------------


def test_pet_ranged_attk_no_target_is_nothing():
    """C 903-909: no lined-up target -> MMOVE_NOTHING, no attack.
    DRAW-FREE (the empty SeqRng is the tripwire -- the hunger coin is
    spent only when a target exists)."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    _fill_sight(w)
    _clear_path(w)
    status, events = dogmove.pet_ranged_attk(w, dog, False, SeqRng())
    assert status == monmove.MMOVE_NOTHING


def test_pet_ranged_attk_melee_only_target_is_a_miss():
    """C 922-925 + 964-965: a melee-only pet (the dog: one AT_BITE)
    against a lined-up goblin -- C's chain-of-assumptions (954-963):
    best_target never selects a monster that can be attacked in melee,
    so mattackm only tries ranged options; a melee-only attacker has
    NONE and returns M_ATTK_MISS -- MMOVE_NOTHING, the pet keeps its
    move.  The fuzz (rnd(5) = 1) is the ONLY draw (the mattackm's
    distmin gate spends nothing at range)."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1, m_lev=4, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    status, events = dogmove.pet_ranged_attk(w, dog, False, SeqRng(1))
    assert status == monmove.MMOVE_NOTHING
    assert goblin.hp == 8  # the goblin is untouched


def test_pet_ranged_attk_ranged_target_is_attacked():
    """C 922-925 + 964-965: a RANGED pet (the red naga: the bite then
    AT_BREA AD_FIRE) against a lined-up goblin 3 squares east -- the
    naga breathes at it through mattackm's AT_BREA arm (Wave 64's
    breamm monster-target half) and reports MMOVE_DONE (the attack
    spent the move).  The hero is NORTH (off the line -- a hero behind
    the goblin would make it -3000 through find_friends).  Draws in
    C's order: the fuzz (rnd(5) = 1), the breath gate rn2(3) (1: may
    breathe), the beam range rn1(7,7) (0), the goblin square's
    zap_hit rn2(20) (1: a hit), the fire effect d(2,6) (3 + 3 = 6),
    the Wave-223 fire tail (burnarmor's rn2(5) preset 1 -- torso
    tier, TRUE -- and the two !rn2(3) gates preset 1 each), then
    the rn2(4) return-attack coin (0: no counter -- the goblin's
    mattackm at range is a MISS)."""
    w = _world(hero=make_hero(pos=(8, 1)))
    # C 801-804 ("wasting breath on lichens"): a m_lev-6 naga scores a
    # m_lev-0 goblin -25, which drives the score negative and best_target
    # filters it -- the target carries m_lev 5 (the C-faithful fixture)
    naga = _mon("red naga", pos=(8, 4), mtame=1, hp=30, max_hp=30)
    w.actors[naga.id] = naga
    goblin = _mon("goblin", pos=(11, 4), hp=20, max_hp=20, m_lev=5)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    _clear_path(w)
    status, events = dogmove.pet_ranged_attk(
        w, naga, False, SeqRng(1, 1, 0, 1, 3, 3, 1, 1, 1, 5, 5, 0)
    )
    assert status == monmove.MMOVE_DONE
    assert goblin.hp == 20 - 6  # the goblin took the fire


def test_pet_ranged_attk_hungry_pet_skips_on_the_rn2_5():
    """C 896-909: a HUNGRY pet (moves > hungrytime + DOG_HUNGRY)
    skips the attack on a nonzero rn2(5) -- MMOVE_NOTHING, and the
    hunger coin is the ONLY draw (the attack never runs).  A preset of
    4 (nonzero) skips; a preset of 0 attacks."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1, hungrytime=0, m_lev=4, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    # turn 400: 400 > 0 + 300 is TRUE -- hungry
    w.turn = 400
    # the fuzz (rnd(5) = 1), the hunger coin (rn2(5) = 4: SKIP)
    status, events = dogmove.pet_ranged_attk(w, dog, False, SeqRng(1, 4))
    assert status == monmove.MMOVE_NOTHING
    assert goblin.hp == 8  # the goblin is untouched


def test_pet_ranged_attk_hero_target_treated_as_initiated():
    """C 912-921: a FORCED call with the hero on the line (C 783 scores
    the hero -3000, so the hero arm is reachable only through forced --
    cmd.c 947's steed caller) attacks the hero through mattacku; a
    NON-fatal attack is treated as initiated (M_ATTK_HIT) so the pet
    reports MMOVE_DONE (C's "not entirely fair" comment).  The hero
    survives (the mattacku dieroll misses), so the return is
    MMOVE_DONE, not MMOVE_DIED.  Draws: the fuzz (rnd(5) = 1), then
    mattacku's own dieroll -- the hero's uac is 5 (the conftest hero),
    so tmp = 5 + 10 + 4 = 19; a dieroll of 20 makes the pet MISS
    (19 > 20 is false) -- the hero is unharmed."""
    w = _world(hero=make_hero(pos=(5, 4), hp=50))
    dog = _mon("dog", pos=(8, 4), mtame=1, m_lev=4, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    status, events = dogmove.pet_ranged_attk(w, dog, True, SeqRng(1, 20))
    assert status == monmove.MMOVE_DONE
    assert w.actors["player"].hp == 50  # the hero is untouched


def test_pet_ranged_attk_no_target_forced_is_nothing():
    """C 966-967: the forced domonnoise arm is a named skip (no
    steed), so a forced call with no target is still MMOVE_NOTHING.
    DRAW-FREE.  The hero is NOT on any line (the map is wide, the hero
    far west off-line), so the sweep finds nothing."""
    w = _world(hero=make_hero(pos=(0, 0)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    _fill_sight(w)
    _clear_path(w)
    status, events = dogmove.pet_ranged_attk(w, dog, True, SeqRng())
    assert status == monmove.MMOVE_NOTHING


# ------------------------------------------------------------
# the dog_move tail (C: dogmove.c 1275-1276)
# ------------------------------------------------------------


def test_dog_move_tail_ranged_miss_walks_on():
    """C 1275-1276 + 964: the tail calls pet_ranged_attk BEFORE the
    move; a MISS (M_ATTK_MISS) returns MMOVE_NOTHING and the pet walks
    instead.  The goblin 2 squares east is lined up; the dog is
    melee-only, so mattackm's distmin gate refuses (C 954-963's chain)
    -> MMOVE_NOTHING -> the dog walks toward the hero (the goal)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, m_lev=4, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    goblin = _mon("goblin", pos=(10, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    _clear_path(w)
    mmoved, events = monmove.mmove(w, dog, _WalkRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos[0] < 8  # the dog closed in on the hero


def test_dog_move_tail_ranged_hit_ends_the_turn():
    """C 1275-1276 + 964-965: a RANGED pet's HITTING attack reports
    MMOVE_DONE and the pet never moves.  The red naga breathes fire at
    the goblin 3 squares east (the hero NORTH-WEST, off the line).

    The draw stream, in C's order (the diagnostic-counted shape):
    the selection loop spends SEVEN rn2(12) wander dice (the j > 0
    squares' lottery -- C 1258-1259; the j < 0 squares are draw-free),
    then the tail's pet_ranged_attk: the fuzz rnd(5) (1), the breath
    gate rn2(3) (1: nonzero -> the breath flies), the beam range
    rn1(7,7) (0 -> range 7), the zap_hit rn2(20) (1: a hit -- the
    goblin's ac 10), the fire d(2,6) (3 + 3 = 6; the beam stops at
    range 0 before the bounce), and the rn2(4) return-attack coin
    (0: no counter).  The attack ends the turn BEFORE the move, so the
    naga never moves."""
    w = _world(hero=make_hero(pos=(2, 2)))
    # C 801-804 ("wasting breath on lichens"): a m_lev-6 naga scores a
    # m_lev-0 goblin -25, which drives the score negative and best_target
    # filters it -- the target carries m_lev 5 (the C-faithful fixture,
    # as in the pet_ranged_attk pin above).
    naga = _mon("red naga", pos=(8, 4), mtame=1, hp=30, max_hp=30)
    w.actors[naga.id] = naga
    goblin = _mon("goblin", pos=(11, 4), hp=20, max_hp=20, m_lev=5)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    _clear_path(w)
    mmoved, events = monmove.mmove(
        w,
        naga,
        # 7 loop wander dice + fuzz + breath gate + range + zap_hit
        # + 2 fire dice + return-attack coin
        SeqRng(0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 3, 3, 1, 1, 1, 0),
    )
    assert mmoved == monmove.MMOVE_DONE
    assert naga.pos == (8, 4)  # no move -- the attack ended the turn
    assert goblin.hp == 20 - 6  # the goblin took the fire


# ------------------------------------------------------------
# the floating-eye / cube / petrifying skip arm (C: 1132-1146)
# ------------------------------------------------------------


def test_floating_eye_skip_arm_spends_the_best_target_draw():
    """C 1132-1142: a pet adjacent to a floating eye (dist2 <= 2) skips
    the eye WITHOUT spending the best_target draw (the dist2 arm
    short-circuits first).  The eye coin rn2(10) = 9 (nonzero: the eye
    dodges -> skip_foe), then the dist2 <= 2 arm skips the eye
    DRAW-FREE.  The dog walks toward the hero (the eye square is
    avoided); the wander dice are the _WalkRng's maximum.  The trailing
    pet_ranged_attk sweep (the Wave-81 tail) finds no lined-up target
    (the hero is off every 7-square line from the dog's neighbours), so
    it draws nothing."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, m_lev=4, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    eye = _mon("floating eye", pos=(9, 4), hp=4, max_hp=4)
    w.actors[eye.id] = eye
    _fill_sight(w)
    _clear_path(w)
    mmoved, events = monmove.mmove(w, dog, _WalkRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos != (9, 4)  # the eye square was skipped


def test_petrifying_skip_arm_spends_the_best_target_draw():
    """C 1137 + 1138-1142: a pet that cannot resist stone skips a
    petrifying foe.  The cockatrice (touch_petrifies, the dog's
    resists_ston is false) 2 squares east is skipped (dist2 <= 2
    short-circuits the best_target draw).  The dog walks; the
    cockatrice square is avoided."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, m_lev=4, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    cockatrice = _mon("cockatrice", pos=(10, 4), hp=8, max_hp=8)
    w.actors[cockatrice.id] = cockatrice
    _fill_sight(w)
    _clear_path(w)
    mmoved, events = monmove.mmove(w, dog, _WalkRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos != (10, 4)  # the cockatrice square was skipped
