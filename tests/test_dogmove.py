"""Tests for the pet movement wave (Wave 73): core.dogmove's dog_move /
dog_goal / dogfood (src/dogmove.c 979-1360, 485-649; src/dog.c
999-1059) and core.monmove.mmove's pet arm (monmove.c 1774-1777).

The fixtures carry the table rows (the test_monmove `_mon` shape); the
dog's row (monst_data.py 1293-1320) carries M1_CARNIVORE (the
dogfood corpse arm reads it) and MS_BARK.  Every dogfood call spends
ONE obj_resists die (C's `obj_resists(obj, 0, 95)` lottery, dog.c
1008); a preset of 99 does NOT resist (99 < 0 is false) so the food
arms run.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import dogmove, monmove
from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.types import Item, Monster, Trap, TrapType


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_monmove _mon shape)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _typed(w, i, otyp: int, pos, quan=1, corpsenm=None) -> Item:
    """A real-OBJECTS-row floor item (the test_monmove typed() shape)."""
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"d_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        quan=quan,
        pos=pos,
        lev=1,
        dknown=True,
        corpsenm=corpsenm if corpsenm is not None else -1,
    )
    w.items[it.id] = it
    return it


def _world(monsters=(), items=(), traps=(), hero=None, map_=None):
    w = make_world(
        map=map_ or make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
        traps=traps,
        items=items,
    )
    w.lev = 1
    return w


def _fill_sight(w) -> None:
    """The all-floor fixture's sight (the test_monmove pattern)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


class _WalkRng:
    """A counting rng for the dog_move selection loop (the test_meat
    _RockRng pattern).  Every draw returns the MAXIMUM of its range:
    rn2(1) -> 0 (the j == 0 arm's `!rn2(++chcnt)` keeps the first
    equal-distance candidate), rn2(n > 1) -> n-1 (the j > 0 arm's
    `!rn2(12)` / `!rn2(3)` are FALSE -- a farther candidate is NOT
    kept, so the nearest j < 0 selection stands), rn2(40) -> 39 (the
    trap-avoid coin SKIPS the seen-trap square), and rnd(d) / d(n, x)
    -> the top of the range.  The calls are counted so an unexpected
    draw is loud."""

    def __init__(self):
        self.calls = 0

    def randint(self, a, b):
        self.calls += 1
        return b

    def choice(self, seq):
        self.calls += 1
        return seq[-1]


# ------------------------------------------------------------
# dogfood (C: dog.c 999-1059)
# ------------------------------------------------------------


def test_dogfood_carrot_is_manfood_for_a_carnivore():
    """C 1101-1102 (RE-GROUNDED in the typed-food-rows wave): the
    carrot arm is `(herbi || mblind) ? DOGFOOD : starving ? ACCFOOD :
    MANFOOD` -- a plain CARNIVORE pet (the dog row, monst_data 1316:
    M1_ANIMAL | M1_NOHANDS | M1_CARNIVORE) ranks a carrot MANFOOD, NOT
    the Wave-73 stand-in's DOGFOOD.  A HERBIVORE (the human row's
    M1_OMNIVORE = CARNIVORE | HERBIVORE, monst_defs 475) gets DOGFOOD.
    The obj_resists(0, 95) lottery is C's: a roll of 0..94 RESISTS at
    the 95% chance -- preset 99 does NOT resist, so the food arms run."""
    w = _world()
    dog = _mon("dog", mtame=1)
    carrot = _typed(w, 1, int(O.CARROT), (8, 5))
    # the dog is M1_CARNIVORE, not blind, not starving: MANFOOD
    assert dogmove.dogfood(w, dog, carrot, SeqRng(99)) == dogmove.MANFOOD
    # a human (M1_OMNIVORE = CARNIVORE | HERBIVORE): DOGFOOD
    human = _mon("human", mtame=1)
    assert dogmove.dogfood(w, human, carrot, SeqRng(99)) == dogmove.DOGFOOD
    # a BLIND carnivore still eats the carrot (C 1041-1042's mblind arm)
    blind_dog = _mon("dog", mtame=1, blind=5)
    assert dogmove.dogfood(w, blind_dog, carrot, SeqRng(99)) == dogmove.DOGFOOD


def test_dogfood_rider_corpse_is_taboo():
    """C 1021-1022: a Rider corpse is TABU for every eater.  The port's
    obj_resists returns TRUE for a Rider corpse with NO lottery (the
    mkobj arm), so the CorpseOf-Death row never even reaches the
    oclass switch -- the TABU comes from the cursed arm of the
    obj_resists head (C 1009's `obj->cursed ? TABU : APPORT`)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    # the Rider rows keep C's capitalisation ("Death") -- the standing
    # Wave-70 note; is_rider reads the PM_DEATH / PM_FAMINE /
    # PM_PESTILENCE anchors (mondata 1074-1075)
    corpse = _typed(w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("Death"))
    # the obj_resists head: a Rider corpse returns TRUE (no lottery),
    # and the corpse is uncurseD -> APPORT (C 1009); CURSED -> TABU
    assert dogmove.dogfood(w, dog, corpse, SeqRng(99)) == dogmove.APPORT
    corpse.cursed = True
    assert dogmove.dogfood(w, dog, corpse, SeqRng(99)) == dogmove.TABU


def test_dogfood_cursed_food_for_a_carnivore_is_ranked():
    """C 1035-1036: the cursed-refusal arm is for the NON-carnivore /
    non-herbivore only; a carnivore's cursed carrot still takes the
    regular carrot arm (C's switch has no cursed arm for the carnivore)
    -- MANFOOD (the typed-food-rows wave's re-ground: the Wave-73
    stand-in's DOGFOOD was the reduction)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    carrot = _typed(w, 1, int(O.CARROT), (8, 5))
    carrot.cursed = True
    assert dogmove.dogfood(w, dog, carrot, SeqRng(99)) == dogmove.MANFOOD


def test_dogfood_gold_is_not_food():
    """C 1011: the oclass switch has no arm for a non-food row -- gold
    (a COIN-class row) falls through to the UNDEF tail.  The
    obj_resists head's lottery is spent first (the C 1008 order)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 5))
    assert dogmove.dogfood(w, dog, gold, SeqRng(99)) == dogmove.UNDEF


# ------------------------------------------------------------
# dog_goal (C: dogmove.c 485-649)
# ------------------------------------------------------------


def test_dog_goal_follows_the_hero():
    """C 568-608: with no food in the radius the goal IS the hero and
    appr is computed -- a far hero (udist >= 9) is approached (appr 1);
    a confused dog's appr is forced to 0 (C 609-610).  udist >= 9
    short-circuits the IS_ROOM / rn2(4) arm (C 576-580's gate)."""
    w = _world(map_=make_map(width=16), hero=make_hero(pos=(2, 4)))
    dog = _mon("dog", pos=(12, 4), mtame=1)
    w.actors[dog.id] = dog
    # udist = 10 >= 9 -> appr 1; the follow arm's udist > 1 gate runs
    # the IS_ROOM arm (the ROOM terrain passes C 577's gate -- NO draw)
    appr, goal = dogmove.dog_goal(w, dog, 0, 10, False, SeqRng())
    assert goal == (2, 4)
    assert appr == 1
    # a confused dog: appr forced to 0 (C 609-610)
    dog.confused = 1
    appr, goal = dogmove.dog_goal(w, dog, 0, 10, False, SeqRng())
    assert appr == 0


def test_dog_goal_food_beats_the_hero():
    """C 528-563: a food goal in the radius window replaces the hero
    goal (the lower dogfood rank wins); appr is 1 (C 608).  The
    dogfood scan spends one obj_resists die per food item (preset 99:
    no resist); the food goal is set, so the follow arm's IS_ROOM arm
    is NOT run (C 569's gate) -- the only draw is the lottery.
    RE-GROUNDED in the typed-food-rows wave: the fixture food is a
    MEATBALL (C 1059-1064: DOGFOOD for a carnivore) -- the carrot is
    MANFOOD for a plain carnivore now (C 1101-1102), and MANFOOD is
    NOT a goal rank (C 545's `otyp < MANFOOD` gate)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    _typed(w, 1, int(O.MEATBALL), (9, 4))
    # udist 6 < 9 -> appr 0; the food goal is found -> the follow arm
    # is skipped entirely (C 569's `gtyp == UNDEF` gate), so the only
    # draw is the dogfood lottery
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng(99))
    assert goal == (9, 4)  # the meatball's square
    assert appr == 1


def test_dog_goal_cursed_food_is_skipped():
    """C 538-540: a cursed item is not a goal (the starving arm is
    dead -- no edog mhpmax_penalty).  The cursed carrot's dogfood
    lottery is still spent (C 1008's order), then the goal stays the
    hero; the follow arm's rn2(4) draw is preset 0."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    carrot = _typed(w, 1, int(O.CARROT), (9, 4))
    carrot.cursed = True
    # the dogfood lottery (99: no resist) + the follow arm's rn2(4) (0)
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng(99, 0))
    assert goal == (2, 2)  # the cursed carrot is not a goal
    assert appr == 1


# ------------------------------------------------------------
# dog_move (C: dogmove.c 979-1360) + the mmove pet arm (1774-1777)
# ------------------------------------------------------------


def test_mmove_routes_a_pet_to_dog_move():
    """C 1774-1777: a TAMED monster runs dog_move, not the generic
    selection loop.  The pet's goal is the hero (no food), so it walks
    toward the hero and the postmov tail runs (the move reports
    MMOVE_MOVED).  The _WalkRng answers every draw at its maximum:
    the j > 0 arm's rn2(3) / rn2(12) are FALSE (a farther candidate is
    NOT kept), the j < 0 arm selects the nearest square draw-free, and
    the j == 0 arm's rn2(1) == 0 keeps the first equal-distance one.
    The dog closes in on the hero (the x arm).  RE-GROUNDED in Wave 80:
    the fixture carries an ANCIENT whistletime -- C's fresh-pet init
    (dog.c 61, whistletime = 0) makes whappr TRUE during the first 5
    turns of the game (the C quirk pinned in test_petmemory), and a
    whappr pet's j > 0 arm spends NO wander die at all (C 1258's
    `!whappr` guard) -- the walk would otherwise end draw-free."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, mpeaceful=True, whistletime=-100000)
    w.actors[dog.id] = dog
    _fill_sight(w)
    rng = _WalkRng()
    mmoved, events = monmove.mmove(w, dog, rng)
    assert mmoved == monmove.MMOVE_MOVED
    # the dog closed in on the hero (the x arm)
    assert dog.pos[0] < 8
    assert rng.calls > 0  # the selection loop ran


def test_dog_move_eats_food_on_its_square():
    """C 1033-1038's dog_invent eat arm: a pet standing on food eats
    it and spends its move.  RE-GROUNDED in Wave 79 against the C: C's
    j == 1 goes to `newdogpos` with nix/niy UNCHANGED (1029-1030), so
    the move arm is skipped and dog_move returns the PLAIN MMOVE_MOVED
    (1358) -- NOT MMOVE_DONE (the old pin's reading).  C's postmov
    gates its tail on MMOVE_MOVED (monmove.c 1472), so the eat path
    still gets the port's postmov shape (the walk arms carry it).
    The eat line is the cansee-gated shape; the consume is the Wave-70
    _m_consume_obj.  Draws: TWO dogfood lotteries (preset 99: no
    resist) -- the eat arm's own `dogfood` gate (C 437) and dog_eat's
    reward-arm `dogfood` (C 317, unconditional before the invlet test);
    the eat spends no further die.  RE-GROUNDED in the typed-food-rows
    wave: the fixture food is a MEATBALL (C 1059-1064: DOGFOOD for a
    carnivore) -- the carrot is MANFOOD for a plain carnivore now
    (C 1101-1102) and fails the eat arm's `edible <= CADAVER` gate."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, hp=5, max_hp=10)
    w.actors[dog.id] = dog
    _fill_sight(w)
    meatball = _typed(w, 1, int(O.MEATBALL), (8, 4))
    mmoved, events = monmove.mmove(w, dog, SeqRng(99, 99))
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos == (8, 4)  # no walk -- the eat spent the move
    assert any("eats" in t for t in _texts(events))
    # the meatball is gone (the consume deleted it)
    assert meatball.id not in w.items


def test_dog_move_walks_to_food_and_eats_it():
    """C 1216-1236's eat-and-move arm: a pet with food in its radius
    walks onto the food square and eats it (the `goto newdogpos`
    shape -- the eat is deferred to after the move, C 1320-1323).
    Draws: the dog_goal food-scan lottery, the eat-arm candidate scan's
    lottery and dog_eat's reward-arm lottery (all preset 99 through the
    _WalkRng's maximum: no resist), the follow arm is skipped (the food
    goal), the selection loop's j < 0 arm is draw-free.  The walk-onto
    check_traps spend NO die (no trap on the food square).  The
    _WalkRng's maximum draws make the j < 0 selection deterministic (the
    food square is the nearest toward the hero's side).  RE-GROUNDED in
    the typed-food-rows wave: the fixture food is a MEATBALL (C
    1059-1064: DOGFOOD for a carnivore) -- the carrot is MANFOOD for a
    plain carnivore now (C 1101-1102) and fails BOTH the goal rank
    (C 545's `otyp < MANFOOD`) and the eat-and-move arm's `otyp <
    MANFOOD` gate (C 1223)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    _fill_sight(w)
    meatball = _typed(w, 1, int(O.MEATBALL), (9, 4))
    mmoved, events = monmove.mmove(w, dog, _WalkRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos == (9, 4)  # the food square
    assert any("eats" in t for t in _texts(events))
    assert meatball.id not in w.items


def test_dog_move_attacks_a_monster_in_its_target_square():
    """C 1104-1172's ALLOW_M attack arm: a pet whose candidate square
    holds a monster attacks it (the balk weight: the pet's m_lev +
    HP-fraction term; the both-tame skip).  The attack reports
    MMOVE_DONE (C 1171).  Draws: the dogfood lottery is NOT spent (no
    food), the follow arm's IS_ROOM arm passes (the ROOM terrain --
    NO draw), the selection loop's j < 0 arm is draw-free, the
    mattackm to-hit dieroll (rnd(20) = 1: the pet's tmp 11 > 1 hits),
    the 1d6 damage die, then the dogmove return-attack gate's rn2(4)
    and the goblin's movement accumulator draw (the _WalkRng's maximum
    makes the gate's rn2(4) FALSE -- NO counter-attack; the gate
    short-circuits before the movement draw).
    """
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, m_lev=4, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    # a goblin in the dog's target square (the hero's square is the
    # goal; the goblin blocks the nearer square)
    goblin = _mon("goblin", pos=(7, 4), m_lev=1, hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    _fill_sight(w)
    # the balk: m_lev 4 + (5*12)//12 - 2 = 4 + 5 - 2 = 7; the goblin's
    # mlevel 1 < 7 -> the attack runs.  The _WalkRng's maximum dieroll
    # rnd(20) = 20 (tmp 11 > 20 is FALSE -- the pet MISSSES), so the
    # goblin is untouched and the attack still reports MMOVE_DONE
    # (C 1171: the attack ended the move either way).
    mmoved, events = monmove.mmove(w, dog, _WalkRng())
    assert mmoved == monmove.MMOVE_DONE
    assert dog.pos == (8, 4)  # no move -- the attack ended the turn


def test_dog_move_avoids_a_seen_trap():
    """C 1190-1212's trap-avoid arm: a pet avoids a SEEN trap square
    (the 1/40 step-on-anyway coin -- preset 99 does NOT step on it).
    The dog walks the other way (the goal is the hero at (2, 2)).
    Draws: the follow arm's IS_ROOM arm passes (NO draw), the
    selection loop's trap-avoid rn2(40) coin (the _WalkRng's maximum
    39: the seen-trap square is SKIPPED), then the j < 0 selection
    (draw-free)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(7, 4), lev=1, seen=True)
    w.traps[trap.id] = trap
    _fill_sight(w)
    # the rn2(40) coin: the _WalkRng's maximum -> the trap square is
    # skipped; the dog walks the other way
    mmoved, events = monmove.mmove(w, dog, _WalkRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos != (7, 4)  # the seen trap square was avoided
