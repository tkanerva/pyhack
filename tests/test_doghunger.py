"""Tests for the pet-hunger wave (Wave 78): core.dogmove's dog_hunger /
dog_starve / dog_nutrition (src/dogmove.c 364-396 / 349-360 / 155-214),
the dog_move starvation head (1013-1014) and the dog_eat hunger
bookkeeping the eat rides (230-250, in `dog_eat` -- the FULL function
landed in Wave 82), plus the
initedog hungrytime writer in core.tame.tamedog (dog.c 44-77).

C ground truth: a pet whose hunger clock (`Edog.hungrytime` behind
`Monster.edog`, C's edog hungrytime; the port reads `world.turn` as
C's `svm.moves`) runs
past DOG_WEAK (500) turns gets its max HP cut to a third with the
debt kept in `mhpmax_penalty`; past DOG_STARVE (750) it STARVES --
the cansee "<name> starves." line (or the "You feel sad for a
moment." arm), then C's `mondied` (the port's forced-kill shape).
Every eat moves the clock forward (`hungrytime += nutrit`, the
msize-multiplied row nutrition), clears the confusion and repays the
penalty; taming raises the clock to `turn + 1000`.

Draw discipline: dog_hunger / dog_starve / dog_nutrition / the eat
bookkeeping are DRAW-FREE (C draws nothing between 364-396 / 349-360 /
155-214 / 230-250) -- every test here runs on an EMPTY SeqRng as the
tripwire; the only die a wave test spends is the dogfood obj_resists
lottery of the walk-onto-eat path (preset 99: no resist).
"""

import dataclasses

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import dogmove, monst_defs, monmove, rules
from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.tame import tamedog
from core.types import Item, Monster


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_dogmove _mon shape)."""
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
        lev=1,
        **kw,
    )


def _typed(w, i, otyp: int, pos, quan=1, corpsenm=None) -> Item:
    """A real-OBJECTS-row floor item (the test_dogmove typed() shape)."""
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"h_{i}",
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
    """The all-floor fixture's sight (the test_dogmove pattern)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def _hunger(w, mon):
    """Drive the dog_hunger producer (the Wave-88 protocol: the
    generator's batches are applied by the driver before it resumes --
    the producer reads the applied world).  Returns the applied
    stream; the generator's return value has no port counterpart
    (C's TRUE-on-starvation is the caller's alive re-read)."""
    _value, events = rules.run_effects(w, dogmove.dog_hunger(w, mon), SeqRng())
    return events


# ------------------------------------------------------------
# dog_hunger (C: dogmove.c 364-396)
# ------------------------------------------------------------


def test_dog_hunger_not_yet_hungry_is_a_noop():
    """C 366: the head gate is `moves > hungrytime + DOG_WEAK` -- at
    or below the line NOTHING happens: no halving, no confusion, no
    message, no clock move."""
    w = _world()
    dog = _mon("dog", mtame=1)
    w.actors[dog.id] = dog
    w.turn = 400
    dog.edog.hungrytime = 400  # 400 > 400 + 500 is false
    events = _hunger(w, dog)
    assert events == []
    assert dog.max_hp == dog.hp  # untouched
    assert dog.confused == 0
    assert dog.edog.hungrytime == 400


def test_dog_hunger_starving_halves_max_hp_and_confuses():
    """C 370-377: past the DOG_WEAK line with no penalty yet, a
    carnivore's mhpmax is cut to mhpmax / 3, the debt is kept in
    mhpmax_penalty, mconf = 1 and the hp clamps to the new max.  The
    seen line is C 382-383's "<name> is confused from hunger." and
    C 388's stop_occupation runs (the fixture has no occupation --
    the events are collected and dropped).  DRAW-FREE (an empty rng).
    """
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mtame=1, hp=12, max_hp=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 1000
    dog.edog.hungrytime = 400  # 1000 > 900: hungry
    events = _hunger(w, dog)
    # the dog row: MZ_MEDIUM (monst_data 1313) -- but the halving is
    # the raw mhpmax / 3, no msize term
    assert dog.max_hp == 4  # 12 // 3
    assert dog.edog.mhpmax_penalty == 8  # 12 - 4
    assert dog.hp == 4  # clamped from 12
    assert dog.confused == 1
    assert any("confused from hunger" in t for t in _texts(events))


def test_dog_hunger_second_pass_starves_the_pet():
    """C 389-393: once the penalty is held, the NEXT hungry turn past
    DOG_STARVE (750) starves the pet -- the cansee "<name> starves."
    line (C 354-355) and the mondied forced kill (C 359; the port's
    apply_damage-of-full-hp shape, message suppressed).  The pet is
    dead and dog_hunger's caller reads it through the alive re-read.
    """
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mtame=1, hp=4, max_hp=4, hungrytime=100, mhpmax_penalty=2)
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 900  # 900 > 100 + 750: the starvation arm
    events = _hunger(w, dog)
    assert not dog.alive
    assert any("starves" in t for t in _texts(events))
    # the death hook still ran (the port's kill shape) -- the damage
    # event / death line are suppressed but alive is the pin


def test_dog_hunger_starve_unseen_reads_the_sad_line():
    """C 356-358: the unseen pet's starvation reads
    You_feel("%s for a moment.", Hallucination ? "bummed" : "sad") --
    the plain hero's line is "You feel sad for a moment."  (the
    hallucinated "bummed" arm reads the HERO's counter)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mtame=1, hp=4, max_hp=4, hungrytime=100, mhpmax_penalty=2)
    w.actors[dog.id] = dog
    # NO vision_recalc: the hero sees nothing -> the couldsee arm is
    # dead, the worried / sad lines read
    w.turn = 900
    events = _hunger(w, dog)
    assert not dog.alive
    assert "You feel sad for a moment." in _texts(events)
    # the hallucinated hero reads "bummed" (C 357-358)
    w.hero.hallucinating = 1
    dog.alive = True
    dog.hp = 4
    events = _hunger(w, dog)
    assert "You feel bummed for a moment." in _texts(events)


def test_dog_hunger_non_carnivore_only_resets_the_clock():
    """C 367-369: a non-carnivore / non-herbivore pet's hungry turn
    simply resets the clock to `moves + DOG_WEAK` -- no halving, no
    confusion, no message.  NO ported row carries neither flag (the
    omnivore rows carry M1_OMNIVORE = CARNIVORE | HERBIVORE, the
    standing flag-algebra lesson), so the fixture clears the row's
    flags -- the C arm's own algebra is what the test pins."""
    w = _world()
    cube = _mon("gelatinous cube", mtame=1)
    w.actors[cube.id] = cube
    cube.mdata = dataclasses.replace(
        cube.mdata,
        mflags1=cube.mdata.mflags1
        & ~(monst_defs.M1.CARNIVORE | monst_defs.M1.HERBIVORE),
    )
    w.turn = 1000
    cube.edog.hungrytime = 400  # 1000 > 900
    events = _hunger(w, cube)
    assert events == []
    assert cube.edog.hungrytime == 1000 + dogmove.DOG_WEAK  # the reset
    assert cube.edog.mhpmax_penalty == 0  # no halving
    assert cube.confused == 0


# ------------------------------------------------------------
# the dog_move head (C: dogmove.c 1013-1014) + mmove's pet arm
# ------------------------------------------------------------


def test_mmove_starving_pet_reports_mmove_died():
    """C 1013-1014: `if (edog && dog_hunger(mtmp, edog)) return
    MMOVE_DIED;` -- a pet that starves on its turn reports the death
    to the caller (the port reads it through the alive re-read) and
    the walk NEVER runs (the pet never moves)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon(
        "dog", pos=(8, 4), mtame=1, hp=4, max_hp=4, hungrytime=100, mhpmax_penalty=2
    )
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 900
    mmoved, events = monmove.mmove(w, dog, SeqRng())
    assert mmoved == monmove.MMOVE_DIED
    assert not dog.alive
    assert dog.pos == (8, 4)  # the starved pet never moved
    assert any("starves" in t for t in _texts(events))


def test_mmove_hungry_pet_still_walks():
    """The DOG_WEAK halving turn is NOT a death: the pet halves and
    stays alive, and the move proceeds through the normal dog_move
    body (the head returns FALSE).  The walk runs on the Wave-73
    shape; the only pins here are the halving and the survival."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, hp=12, max_hp=12, hungrytime=400)
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 1000

    class _ZeroRng:
        """Every draw 0: the walk's j == 0 arm keeps the FIRST
        equal-distance candidate; the count pins the loop ran."""

        def __init__(self):
            self.calls = 0

        def randint(self, a, b):
            self.calls += 1
            return 0

        def choice(self, seq):
            self.calls += 1
            return seq[0]

    rng = _ZeroRng()
    mmoved, events = monmove.mmove(w, dog, rng)
    assert mmoved != monmove.MMOVE_DIED
    assert dog.alive
    assert dog.max_hp == 4  # the halving ran inside the head
    assert rng.calls > 0  # the walk proceeded


# ------------------------------------------------------------
# dog_nutrition (C: dogmove.c 155-214)
# ------------------------------------------------------------


def test_dog_nutrition_carrot_the_msize_table():
    """C 164-192: a non-corpse food's nutrit is the row's nutrition
    times the msize multiplier; the dog row is MZ_MEDIUM (x5), the
    carrot's row nutrition is 50 (objects_data 3386) -> 250.  The
    meal counter is the row's delay (C 169: oc_delay = 1)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    carrot = _typed(w, 1, int(O.CARROT), (8, 5))
    assert dogmove.dog_nutrition(w, dog, carrot) == 250
    assert dog.meating == 1  # the carrot's oc_delay


def test_dog_nutrition_corpse_reads_the_species():
    """C 165-168: a corpse's nutrit is the species' cnutrit and its
    meal counter is `3 + (cwt >> 6)`.  The dog itself (cwt 400,
    cnutrit 200, monst_data 1310-1311): meal 3 + 6 = 9, nutrit
    200 * 5 (MZ_MEDIUM) = 1000."""
    w = _world()
    dog = _mon("dog", mtame=1)
    corpse = _typed(w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("dog"))
    assert dogmove.dog_nutrition(w, dog, corpse) == 1000
    assert dog.meating == 9


def test_dog_nutrition_gold_the_coin_arm():
    """C 197-203: gold's nutrit is quan / 20 and its meal counter
    quan / 2000 + 1 (floored at 1).  100 coins -> 5 nutrit, 1 meal."""
    w = _world()
    dog = _mon("dog", mtame=1)
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 5), quan=100)
    assert dogmove.dog_nutrition(w, dog, gold) == 5
    assert dog.meating == 1


# ------------------------------------------------------------
# the eat side (C: dog_eat 230-250, in dog_eat -- Wave 82)
# ------------------------------------------------------------


def test_eat_moves_the_clock_clears_confusion_and_repays():
    """C 230-246: the eat floors the clock at `moves`, adds the
    nutrit, clears mconf and repays the mhpmax_penalty (the max HP
    comes back, the debt goes to 0).  C 249-250: the tameness grows
    below 20.  DRAW-FREE."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mtame=5, hp=4, max_hp=4, confused=1, mhpmax_penalty=8)
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 100
    dog.edog.hungrytime = 50  # the floor lifts it to 100
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    # the dog_eat reward arm's dogfood lottery (C 317, unconditional
    # before the invlet test; preset 99: no resist)
    events, died = dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert not died
    # the clock: floor 100, + the carrot's 250 (50 * 5)
    assert dog.edog.hungrytime == 350
    assert dog.confused == 0
    # the penalty repaid: 4 + 8 = 12
    assert dog.max_hp == 12
    assert dog.edog.mhpmax_penalty == 0
    assert dog.mtame == 6  # C 249-250: the meal grew the tameness
    assert any("eats" in t for t in _texts(events))


def test_eat_tameness_caps_at_twenty():
    """C 249-250: `if (mtmp->mtame < 20) mtmp->mtame++;` -- a tame 20
    pet's meal does NOT grow it further."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mtame=20, hp=4, max_hp=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert dog.mtame == 20


def test_eat_then_feed_extends_the_clock_past_starvation():
    """The full loop through dog_move: a hungry pet (past DOG_WEAK,
    penalty held) that walks onto a carrot EATS it -- the eat repays
    the penalty and pushes the clock forward, so the NEXT hungry turn
    is no longer past DOG_STARVE and the pet survives.  Draws: the
    dogfood lotteries (the eat-on-square scan + the goal scan +
    dog_eat's reward arm; preset 99: no resist)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon(
        "dog",
        pos=(8, 4),
        mtame=1,
        hp=4,
        max_hp=4,
        hungrytime=100,
        mhpmax_penalty=2,
    )
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 800  # 800 > 100 + 500 (hungry), 800 <= 100 + 750 (not yet starved)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    # the dog_invent eat arm runs FIRST (C 1033-1038): the pet eats
    # the carrot under its feet and spends the move.  RE-GROUNDED in
    # Wave 79: C's j == 1 -> newdogpos with no move -> the plain
    # MMOVE_MOVED (dogmove.c 1358), not MMOVE_DONE.  The three
    # dogfood lotteries (the eat arm's gate, the goal scan, dog_eat's
    # reward arm) all read preset 99 (no resist).
    mmoved, events = monmove.mmove(w, dog, SeqRng(99, 99, 99))
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.alive
    assert dog.edog.mhpmax_penalty == 0  # the meal repaid the debt
    assert dog.max_hp == 6  # 4 + 2
    assert dog.edog.hungrytime == 800 + 250  # the floor (800) + the carrot
    assert carrot.id not in w.items


# ------------------------------------------------------------
# the initedog writer (C: dog.c 44-77, through tamedog)
# ------------------------------------------------------------


def test_taming_raises_the_hunger_clock():
    """C: initedog's edog half (dog.c 48 / 73-76): `hungrytime =
    max(hungrytime, moves + 1000)` -- a freshly tamed pet's clock is
    at least turn + 1000 (it cannot starve for 1000 turns), and an
    ALREADY-higher clock (an earlier taming) survives."""
    w = _world(monsters=())
    w.turn = 50
    ant = _mon("giant ant", pos=(6, 3))
    w.actors[ant.id] = ant
    assert tamedog(w, ant, rng=SeqRng()) is True
    assert ant.edog.hungrytime == 1050  # 50 + 1000
    # the already-higher clock survives the max
    ant2 = _mon("giant ant", pos=(6, 4), hungrytime=9999)
    w.actors[ant2.id] = ant2
    tamedog(w, ant2, rng=SeqRng())
    assert ant2.edog.hungrytime == 9999
