"""Wave 253 pins -- the swallowed-hero interactions, part 3 + the
steed heads.

C ground truth: ball.c 149-161 (unplacebc_core's swallowed head -- the
pair is never unplaced while swallowed; the water-level extraction is
the constant-False gate), ball.c 387 (set_bc's ``already_blind ||
u.uswallow`` disjunct), dogmove.c 497-498 (dog_goal's steed head -- a
steed does not move of its own will), dogmove.c 1018-1027 (dog_move's
steed head / swallowed-monster head), monmove.c 1860 (the
``engulfing_u`` disjunct of the appr-0 arm), monmove.c 2213 (the
``mtmp == u.ustuck`` grabber disjunct of set_apparxy's pet/grabber
head) and mon.c 2036-2037 (can_carry's steed arm -- steeds do not pick
up stuff).

Draw discipline: every arm below is DRAW-FREE in C; an empty SeqRng is
the tripwire for that fact.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world
from dataclasses import replace

from core import ball, dogmove, monmove
from core.monst import MONS, PM_NAMES
from core.objects import O, Prop
from core.types import Item, ObjectType, you


def _row(kind: str, **repl):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    if repl:
        ptr = replace(ptr, **repl)
    return ptr


def _mon(kind: str, pos=(8, 4), **kw):
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    if "max_hp" not in kw:
        kw["max_hp"] = kw["hp"]
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    return make_monster(kind=kind, pos=pos, name=name, mdata=ptr, mnum=ptr.pmidx, **kw)


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _swallowed_hero(w, stuck_id: str):
    """C's u.uswallow + u.ustuck (the set_ustuck writer's state)."""
    hero = w.hero
    you(hero).uswallow = True
    you(hero).ustuck = stuck_id
    you(hero).ustuck_mid = 0
    return hero


# ------------------------------------------------------------
# 1. ball.c 149-161 / 387 -- the swallowed pair
# ------------------------------------------------------------


def _punished_world():
    """The test_ball._punished shape (the fixture stays local: this
    pin file is standalone)."""
    hero = make_hero(pos=(6, 4))
    w = make_world(map=make_map(), hero=hero)
    b = Item(
        id="ball_0",
        otype=ObjectType.TOOL,
        name="heavy iron ball",
        otyp=int(O.HEAVY_IRON_BALL),
        pos=hero.pos,
        lev=w.lev,
    )
    c = Item(
        id="chain_0",
        otype=ObjectType.TOOL,
        name="iron chain",
        otyp=int(O.IRON_CHAIN),
        pos=hero.pos,
        lev=w.lev,
    )
    w.items[b.id] = b
    w.items[c.id] = c
    you(hero).uball = b.id
    you(hero).uchain = c.id
    return w, b, c


def test_unplacebc_core_is_a_noop_while_swallowed():
    """C 149-161: the pair is NOT unplaced while the hero is swallowed
    (the water-level extraction is the constant-False gate -- the port's
    bare early return): both objects STAY on the floor and bc_felt is
    not touched."""
    w, b, c = _punished_world()
    you(w.hero).bc_felt = ball.BC_BALL | ball.BC_CHAIN
    _swallowed_hero(w, "purple_worm_0")
    ball.unplacebc(w)
    assert b.pos == w.hero.pos and c.pos == w.hero.pos
    assert you(w.hero).bc_felt == (ball.BC_BALL | ball.BC_CHAIN)


def test_unplacebc_core_normal_hero_is_unchanged():
    """The gate's other side (the mutation tripwire): a normal hero's
    unplace still takes the pair off the floor."""
    w, b, c = _punished_world()
    ball.unplacebc(w)
    assert b.pos is None and c.pos is None


def test_set_bc_swallowed_reads_the_hero_square_without_removing():
    """C 387: the ``already_blind || u.uswallow`` arm -- the glyphs are
    read from the hero's own square and the pair is NEVER lifted off
    the floor.  The mutation tripwire: the sighted remove/restore walk
    would still read the same glyph, so the pin ALSO asserts the felt
    state AND that the pair was never lifted (the mutation: the sighted
    walk lifts the pair -- when the pair is NOT on the hero's square the
    two arms read DIFFERENT tiles, so the pin moves the pair away and
    reads the hero's own tile: C 388 reads levl[u.ux][u.uy], the
    sighted walk would read the pair's square).
    """
    w, b, c = _punished_world()  # the default map is 12x8; (10, 6) is in bounds
    w.map.tile_at(w.hero.pos).glyph = 4242
    w.map.tile_at((10, 6)).glyph = 9999
    b.pos = (10, 6)  # the pair is NOT on the hero's square
    c.pos = (10, 6)
    _swallowed_hero(w, "purple_worm_0")
    ball.set_bc(w, False)
    # C 387-390: the swallowed arm reads the HERO's square, not the
    # pair's -- the mutation (the sighted walk) would read 9999
    assert you(w.hero).bglyph == 4242 and you(w.hero).cglyph == 4242
    assert you(w.hero).bc_felt == (ball.BC_BALL | ball.BC_CHAIN)
    # and the pair was never lifted off the floor
    assert b.pos == (10, 6) and c.pos == (10, 6)


# ------------------------------------------------------------
# 2. dogmove.c 497-498 / 1018-1027 -- the steed + swallowed heads
# ------------------------------------------------------------


def test_dog_goal_steed_answers_minus2():
    """C 497-498: "Steeds don't move on their own will" -- the goal call
    aborts with -2 (the caller answers MMOVE_NOTHING).  DRAW-FREE."""
    w = _world()
    pony = _mon("pony", pos=(6, 4), mtame=3)
    w.actors[pony.id] = pony
    you(w.hero).usteed = pony.id
    w.hero.pos = pony.pos  # the steed parks on the hero's square
    appr, goal = dogmove.dog_goal(w, pony, 0, 1, False, SeqRng())
    assert appr == -2
    assert goal == w.hero.pos


def test_dog_move_steed_udist_is_one():
    """C 1018-1023: the steed head forces ``udist = 1`` -- a steed on
    the hero's square does NOT take the swallowed-monster early return
    (udist 0); it runs its turn like any other pet (the goal call
    answers -2, so dog_move itself reports MMOVE_NOTHING -- but the
    hunger head ran and the turn completed draw-free).  The pin drives
    the FULL mmove route: a steed's dog_move never walks (the goal
    abort) and never takes the udist-0 arm."""
    w = _world(hero=make_hero(pos=(6, 4)))
    pony = _mon("pony", pos=(6, 4), mtame=3, whistletime=-100000)
    w.actors[pony.id] = pony
    you(w.hero).usteed = pony.id
    mmoved, events = dogmove.dog_move(w, pony, SeqRng(), 0)
    # the steed's goal aborts (-2) -> MMOVE_NOTHING, but via the GOAL
    # head, NOT the udist-0 head: with the udist head neutered the pet
    # walks its selection loop instead (the empty SeqRng then raises --
    # the mutation's own signature), so this pin only passes when the
    # udist=1 assignment runs BEFORE the goal call
    assert mmoved == monmove.MMOVE_NOTHING
    assert pony.pos == (6, 4)


def test_dog_move_swallowed_shared_square_stays_put():
    """C 1024-1027 ("maybe we tamed him while being swallowed"): a pet
    sharing the swallowed hero's square has udist 0 and returns
    MMOVE_NOTHING -- no move, no draw (the goal head would need the
    hero's sight of the pet's square; the udist-0 arm fires FIRST).
    The empty SeqRng is the tripwire for the draw-free path."""
    w = _world(hero=make_hero(pos=(6, 4)))
    _swallowed_hero(w, "purple_worm_0")
    dog = _mon("dog", pos=(6, 4), mtame=1)
    w.actors[dog.id] = dog
    mmoved, events = dogmove.dog_move(w, dog, SeqRng(), 0)
    assert mmoved == monmove.MMOVE_NOTHING
    assert dog.pos == (6, 4)


# ------------------------------------------------------------
# 3. monmove.c 1860 -- the engulfing_u disjunct of appr
# ------------------------------------------------------------


def test_appr_computation_engulfer_of_hero_is_zero():
    """C 1860: an engulfer HOLDING the hero (uswallow + ustuck == mon)
    answers appr 0 -- it keeps its meal and does not chase.  DRAW-FREE
    (the whole should_see / draw block is skipped); the empty SeqRng is
    the tripwire."""
    w = _world()
    worm = _mon("purple worm", pos=(3, 2))
    w.actors[worm.id] = worm
    _swallowed_hero(w, "purple_worm_0")
    worm.mux, worm.muy = w.hero.pos
    appr, should_see = monmove._appr_computation(w, worm, SeqRng())
    assert appr == 0
    assert not should_see


def test_appr_computation_other_engulfer_is_not_the_arm():
    """The gate's other side: a DIFFERENT engulfer (the hero swallowed
    by someone else) does not get the appr-0 arm -- the block runs.
    The hero is NOT invisible on this fixture, so the invisible-hero
    die is not spent; the stalker / bat arm is not spent either (an orc
    row), so the whole block stays draw-free."""
    w = _world()
    orc = _mon("orc", pos=(3, 2))
    w.actors[orc.id] = orc
    _swallowed_hero(w, "trapper_0")  # someone else holds the hero
    orc.mux, orc.muy = w.hero.pos
    appr, should_see = monmove._appr_computation(w, orc, SeqRng())
    assert appr == 1


# ------------------------------------------------------------
# 4. monmove.c 2213 -- the grabber disjunct of set_apparxy
# ------------------------------------------------------------


def test_set_apparxy_grabber_knows_your_smell():
    """C 2213: ``mtmp == u.ustuck`` -- the monster still holding the
    hero re-reads the hero's ACTUAL square even when its memory is
    stale AND the hero is INVISIBLE.  The invisibility is what makes
    the head observable: without the grabber disjunct an invisible hero
    drives the notseen ladder (displ 1 -> the gotu / do-while draws),
    which the EMPTY SeqRng cannot answer -- the mutation's own
    signature is the IndexError, the clean pass is the head.  (The
    stale-memory-only variant is masked: a seeing monster's displ-0
    arm stores the hero's square draw-free, the same answer.)"""
    w = _world()
    trapper = _mon("trapper", pos=(3, 2))
    w.actors[trapper.id] = trapper
    _swallowed_hero(w, "trapper_0")
    you(w.hero).intrinsics.add(Prop.INVIS)  # C's Invis (the props query)
    trapper.mux, trapper.muy = (20, 20)
    monmove.set_apparxy(w, trapper, SeqRng())
    assert (trapper.mux, trapper.muy) == w.hero.pos


def test_set_apparxy_non_grabber_with_invis_runs_the_ladder():
    """The gate's other side: an INVISIBLE hero and a monster NOT
    holding him run the notseen ladder -- the do-while draws (the empty
    SeqRng raises: the mutation tripwire that the grabber pin's
    invisibility also guards).  With the gotu preset 0 (not rn2(3) ->
    1 -> gotu TRUE) the memory is the hero's square, draw-free after
    the gotu roll."""
    w = _world()
    orc = _mon("orc", pos=(3, 2))
    w.actors[orc.id] = orc
    you(w.hero).intrinsics.add(Prop.INVIS)
    orc.mux, orc.muy = (20, 20)
    monmove.set_apparxy(w, orc, SeqRng(0))  # gotu = not rn2(3) -> 1
    assert (orc.mux, orc.muy) == w.hero.pos


# ------------------------------------------------------------
# 5. mon.c 2036-2037 -- can_carry's steed arm
# ------------------------------------------------------------


def test_can_carry_a_steed_takes_nothing():
    """C 2036-2037: "steeds don't pick up stuff (to avoid shop abuse)"
    -- the mounted steed answers 0 even for a normally-takeable item."""
    w = _world()
    pony = _mon("pony", pos=(6, 4), mtame=3)
    w.actors[pony.id] = pony
    you(w.hero).usteed = pony.id
    meat = Item(
        id="meat_0",
        otype=ObjectType.FOOD,
        name="meatball",
        otyp=int(O.MEATBALL),
        pos=(6, 4),
        lev=1,
        quan=1,
    )
    w.items[meat.id] = meat
    assert monmove.can_carry(pony, meat, w) == 0


def test_can_carry_an_unmounted_pet_is_unchanged():
    """The gate's other side: a pet that is NOT the steed still takes
    its food (the mutation tripwire)."""
    w = _world()
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    meat = Item(
        id="meat_0",
        otype=ObjectType.FOOD,
        name="meatball",
        otyp=int(O.MEATBALL),
        pos=(8, 4),
        lev=1,
        quan=1,
    )
    w.items[meat.id] = meat
    assert monmove.can_carry(dog, meat, w) == 1
