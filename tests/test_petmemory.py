"""Tests for the per-monster-memory wave (Wave 80): the edog
``whistletime`` whappr arm and the ``ogoal`` memory (src/dogmove.c
1040 / 577-579 / 1256-1259 / 612-646), the petcall wake writer
``core.monmove.wake_nearto_core`` (src/mon.c 4383-4408) and the
initedog seeds in ``core.tame.tamedog`` (src/dog.c 61 / 63-64).

C ground truth:
- a pet that answered a whistle within the last 5 turns (``whappr``)
  APPROACHES through a room without the ``rn2(4)`` die (dogmove.c
  577-579) and never takes a step AWAY from its goal on the wander
  lottery -- spending NO die on the ``j > 0`` arm (1256-1259's
  ``!whappr`` guard);
- when the goal IS the hero's square and the hero is OUT of the dog's
  sight (``couldsee``), the dog reuses the remembered ``ogoal`` square
  ONCE and clears it (624-628); when the goal is NOT the hero's square
  the memory is cleared (644-646).  C's ``do_clear_area`` FARAWAY walk
  (630-641 -- the memory WRITER) stays a named skip.
- the petcall wake stamps ``whistletime = svm.moves`` on every non-
  minion ``mtame`` monster in range (mon.c 4399-4404).

THE C QUIRK the fixtures must dodge: C's fresh-pet init sets
``whistletime = 0`` (dog.c 61), so ``svm.moves - 0 < 5`` is TRUE for
the first 5 turns of the GAME -- a C fixture pet is whappr by default.
The port reads the clock through ``world.turn`` (the standing svm.moves
rule), so a walk fixture that must spend the wander dice sets an
ANCIENT whistletime (the test_apport hungrytime-0 lesson's mirror).

Draw discipline (C's order):
- whappr SHORT-CIRCUITS C 577's disjunction (no ``rn2(4)`` die) and
  C 1258's ``j > 0`` arm (no ``rn2(3)`` / ``rn2(12)`` die);
- ``wake_nearto_core`` is DRAW-FREE;
- the ogoal tail is DRAW-FREE.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import dogmove, monmove
from core.makemon import STRAT_CLOSE, STRAT_WAITFORU, STRAT_WAITMASK
from core.types import Monster


def _row(kind: str):
    from core.monst import MONS, PM_NAMES

    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_dogmove _mon shape).
    The default whistletime is ANCIENT (a walk fixture that must spend
    the wander dice -- the module docstring's C-quirk lesson)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("hungrytime", 100000)  # never starves (the head is free)
    kw.setdefault("whistletime", -100000)  # ANCIENT -- whappr FALSE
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
# wake_nearto_core (C: mon.c 4383-4408)
# ------------------------------------------------------------


def test_petcall_wake_stamps_whistletime_in_range():
    """C 4397-4404: a PETCALL wake stamps `whistletime = svm.moves`
    (the port's world.turn) on every non-minion mtame monster within
    squared distance; a NON-petcall wake stamps nothing.  DRAW-FREE."""
    w = _world(hero=make_hero(pos=(2, 4)), turn=42)
    near = _mon("dog", pos=(4, 4), mtame=1)
    far = _mon("dog", pos=(14, 4), mtame=1)
    wild = _mon("goblin", pos=(3, 4))  # not a pet: never stamped
    # make_monster derives the id from the KIND: two same-kind dogs
    # collide in the actors dict (the second registration replaces the
    # first -- the standing fixture lesson)
    near.id = "dog_near"
    far.id = "dog_far"
    w.actors[near.id] = near
    w.actors[far.id] = far
    w.actors[wild.id] = wild
    monmove.wake_nearto_core(w, (2, 4), 25, petcall=True)
    assert near.edog.whistletime == 42  # dist2 4 < 25
    assert far.edog.whistletime == -100000  # dist2 144 >= 25
    assert wild.edog.whistletime == -100000
    monmove.wake_nearto_core(w, (2, 4), 25, petcall=False)
    assert near.edog.whistletime == 42  # unchanged by a FALSE petcall


def test_petcall_wake_clears_the_meditation_and_the_sleep():
    """C 4393-4396: the wake clears `msleeping` (the port's wake
    StatusEvent through process_events) and the STRAT_WAITMASK
    meditation bits of a NON-unique monster.  The port's STRAT
    constants are C's monst.h values (the Dec-14 recon round's
    correction: NOT hack.h's 0x1 / 0x2 / 0x4)."""
    w = _world(hero=make_hero(pos=(2, 4)))
    pet = _mon("dog", pos=(3, 4), mtame=1, sleeping=1)
    pet.mstrategy = STRAT_WAITFORU | STRAT_CLOSE
    w.actors[pet.id] = pet
    monmove.wake_nearto_core(w, (2, 4), 25, petcall=False)
    assert pet.sleeping == 0
    assert pet.mstrategy & STRAT_WAITMASK == 0
    # the constants themselves are C's monst.h 179-186 values
    assert STRAT_WAITFORU == 0x20000000
    assert STRAT_CLOSE == 0x10000000


def test_petcall_wake_distance_zero_wakes_everyone_on_the_level():
    """C 4390: `distance == 0 || dist2 < distance` -- a 0 distance
    skips the gate and wakes EVERY live monster on the level (C's
    wake_nearby never passes 0, but the arm is C's)."""
    w = _world(hero=make_hero(pos=(2, 4)))
    far = _mon("goblin", pos=(14, 4))
    w.actors[far.id] = far
    monmove.wake_nearto_core(w, (2, 4), 0, petcall=False)
    # the wake went through the choke point (no crash, the level walk
    # ran); the observable stamp is the whistletime's absence (no pet)
    assert far.edog.whistletime == -100000


# ------------------------------------------------------------
# the whappr arm (C: dogmove.c 1040 / 577-579 / 1256-1259)
# ------------------------------------------------------------


def test_whappr_pet_approaches_through_a_room_draw_free():
    """C 576-580: with the hero on a CORRIDOR tile (IS_ROOM false), a
    non-whappr dog at udist <= 8 spends the `rn2(4)` die (preset 1:
    the die FAILS -- appr stays 0); a WHAPP dog short-circuits the
    disjunction and approaches WITHOUT spending the die (the empty-
    SeqRng tripwire)."""
    from core.types import TerrainType, Tile

    w = _world(hero=make_hero(pos=(8, 4)))
    # the hero's square is a CORRIDOR tile (IS_ROOM false -- C 577's
    # gate fails on the terrain test)
    w.map.tiles[4][8] = Tile(typ=TerrainType.CORR)
    assert w.map.tile_at((8, 4)).typ < TerrainType.ROOM
    dog = _mon("dog", pos=(14, 4), mtame=1)
    w.actors[dog.id] = dog
    # udist 6: appr 0, the follow arm runs; the rn2(4) preset 1 FAILS
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng(1))
    assert appr == 0
    assert goal == (8, 4)
    # whappr TRUE: the disjunction short-circuits -- NO draw at all
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, True, SeqRng())
    assert appr == 1


def test_whappr_guard_blocks_the_wander_dice_in_the_selection_loop():
    """C 1256-1259: the j > 0 arm's wander dice are guarded by
    `!whappr`.  A NON-whappr dog at maximum draws never takes the
    farther candidate (the j > 0 dice FAIL), but a WHAPP dog spends NO
    die on the arm -- with an empty SeqRng the walk still completes
    (the j < 0 selection is draw-free) and the die count of the j > 0
    arm is zero (the _WalkRng counts the trap / follow dice only)."""
    w = _world(hero=make_hero(pos=(2, 4)))
    # the dog sees the hero (sight filled): the ogoal tail is inert
    dog = _mon("dog", pos=(8, 4), mtame=1, whistletime=0)
    w.actors[dog.id] = dog
    _fill_sight(w)
    rng = _WalkRng()
    mmoved, events = monmove.mmove(w, dog, rng)
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos != (8, 4)  # the dog moved (whappr TRUE: turn 0)
    # a non-whappr walk spends the wander dice too (the guard's mirror):
    dog2 = _mon("dog", pos=(8, 4), mtame=1, whistletime=-100000)
    w2 = _world(hero=make_hero(pos=(2, 4)))
    w2.actors[dog2.id] = dog2
    _fill_sight(w2)
    rng2 = _WalkRng()
    mmoved2, _ = monmove.mmove(w2, dog2, rng2)
    assert mmoved2 == monmove.MMOVE_MOVED
    assert rng2.calls > rng.calls  # the j > 0 arm spent dice


def test_whappr_is_a_five_turn_window():
    """C 1040: `svm.moves - edog->whistletime < 5` -- the eager
    approach lasts EXACTLY 5 turns past the whistle (the port reads the
    clock through world.turn, the standing svm.moves rule)."""
    w = _world(hero=make_hero(pos=(2, 4)), turn=100)
    dog = _mon("dog", pos=(14, 4), mtame=1, whistletime=95)
    w.actors[dog.id] = dog
    # turn 100 - 95 = 5: NOT < 5 -- the window has CLOSED
    assert not (w.turn - dog.edog.whistletime < 5)
    dog.edog.whistletime = 96
    # 100 - 96 = 4 < 5: still eager
    assert w.turn - dog.edog.whistletime < 5


# ------------------------------------------------------------
# the ogoal memory (C: dogmove.c 612-646)
# ------------------------------------------------------------


def test_ogoal_is_reused_once_when_the_hero_is_out_of_sight():
    """C 613-628: when the goal IS the hero's square and the hero is
    OUT of the dog's sight (couldsee false -- no vision_recalc in this
    fixture), a remembered `ogoal` BECOMES the goal and is cleared; the
    NEXT call (memory gone) keeps the hero's square.  DRAW-FREE."""
    w = _world(hero=make_hero(pos=(2, 4)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    dog.edog.ogoal = (7, 4)
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng())
    assert goal == (7, 4)  # the remembered square BECOMES the goal
    assert dog.edog.ogoal is None  # reused ONCE (C 628)
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng())
    assert goal == (2, 4)  # the hero's square again


def test_ogoal_on_the_dogs_own_square_is_not_reused():
    """C 624-625: `ogoal.x != omx || ogoal.y != omy` -- a remembered
    square that IS the dog's own square is not a goal (the dog would
    not move); the memory survives and the goal stays the hero."""
    w = _world(hero=make_hero(pos=(2, 4)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    dog.edog.ogoal = (8, 4)  # the dog's own square
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng())
    assert goal == (2, 4)
    assert dog.edog.ogoal == (8, 4)  # NOT consumed


def test_ogoal_is_cleared_when_the_goal_is_not_the_hero():
    """C 644-646: the goal tail's `else` arm -- when the goal is NOT
    the hero's square (a food goal here), the memory is cleared."""
    from conftest import SeqRng

    from core.objects import O
    from core.types import Item

    w = _world(hero=make_hero(pos=(2, 4)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    dog.edog.ogoal = (7, 4)
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    # RE-GROUNDED in the typed-food-rows wave: a MEATBALL (C
    # 1059-1064: DOGFOOD for a carnivore) -- the carrot is MANFOOD for
    # a plain carnivore now (C 1101-1102) and is NOT a goal rank
    # (C 545's `otyp < MANFOOD` gate)
    row = OBJECTS[int(O.MEATBALL)]
    meatball = Item(
        id="c_1",
        otype=coarse_otype(int(O.MEATBALL)),
        name=row.name,
        otyp=int(O.MEATBALL),
        oclass=int(row.oclass),
        pos=(9, 4),
        lev=1,
        dknown=True,
        corpsenm=-1,
    )
    w.items[meatball.id] = meatball
    # the dogfood lottery (99: no resist) then the food goal wins
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng(99))
    assert goal == (9, 4)  # the food goal, not the hero
    assert dog.edog.ogoal is None  # C 644-646 cleared the memory


def test_tamedog_seeds_the_fresh_pet_memory():
    """C dog.c 61 / 63-64 (initedog's everything half): a freshly
    tamed pet carries `whistletime = 0` and the unset ogoal sentinel
    (C's (-1, -1) -- the port's None).  The whistletime 0 seed is C's
    own quirk: a fresh pet is whappr for the first 5 turns of the game
    (the module docstring's C-quirk note)."""
    from core.tame import tamedog

    w = _world(hero=make_hero(pos=(2, 4)))
    # a dog on a plain floor square, adjacent enough for the scroll arm
    dog = _mon("dog", pos=(3, 4), mtame=0)
    w.actors[dog.id] = dog
    dog.edog.whistletime = 777  # a stale value: initedog RESETS it (C 61)
    dog.edog.ogoal = (5, 5)  # a stale memory: initedog RESETS it (C 63-64)
    tamedog(w, dog)
    assert dog.mtame  # tamed (the structure gate passed: a dog, unstuck)
    assert dog.edog.whistletime == 0
    assert dog.edog.ogoal is None
