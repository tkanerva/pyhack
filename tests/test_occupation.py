"""Tests for the occupation system (core/occupation.py) and the eating
occupation (core/hunger.py: eat_food / _meal, the C eatfood port).

House conventions: table-driven over the C branches, SeqRng presets
the exact dice -- 0-based, see conftest.SeqRng -- and every test
asserts world state *and* the event list.  A meal makes only one kind
of draw, choke()'s `!rn2(20)` survive roll (eat.c 258), plus the
fainted hero's per-turn hunger roll (eat.c 3179).

C provenance (NetHack 5.0, local clone at ../NetHack): the
occupation mechanism -- src/cmd.c (reset_occupations, cmd.c:195-200;
set_occupation, cmd.c:206-216), src/allmain.c (the moveloop
`if (gm.multi >= 0 && go.occupation)` block, allmain.c:486-512;
stop_occupation, allmain.c:691-703), src/hack.c (unmul's
gn.nomovemsg print, hack.c:4177-4208; monster_nearby, hack.c:4106-4127;
rounddiv, hack.c:4551-4572), src/eat.c (eatfood eat.c:524-546, bite
eat.c:3138-3164, the doeat reqtime / nmod math eat.c:3054-3082,
start_eating's first bite eat.c:2029-2079, done_eating eat.c:549-578,
reset_eat eat.c:309-319, consume_oeaten eat.c:3813-3877); PLAN-
OCCUPATION.md has the full survey of the C candidate tasks.

Two port conventions this file pins, both of which C answers
differently (the individual tests say where):

* **`oeaten` counts the nutrition EATEN, not the nutrition left.**
  C stores the remainder (`oeaten = obj_nutrition(otmp)` on the first
  touch, then consume_oeaten() subtracting from it) and the piece is
  used up from the "one bite left" value 1; the port grows oeaten
  from 0 to `nutrition`, so 0 is untouched and `oeaten == nutrition`
  stands in for C's `oeaten == 1`.
* **The port's meal ends on the round of the last bite.**  C's
  eatfood spends one more round (`++usedtime <= reqtime` bites, ELSE
  done_eating, eat.c 538-545): the round that prints "You finish
  eating ..." and `useup`s the piece, as consume_oeaten's long
  comment spells out (eat.c 3841-3857).  A C food ration therefore
  costs 6 turns, the port's 5.
"""

from core import EatCommand, MoveCommand, WaitCommand, step
from core.events import MessageEvent
from core.hacklib import rounddiv
from core.hunger import eat_food
from core.objects import ObjClass, ObjType, object_type
from core.occupation import (
    OccupationStopped,
    run_occupation,
    start_occupation,
    stop_occupation,
)
from core.types import (
    Item,
    ObjectType,
    you,
)
from conftest import SeqRng, make_hero_poly, make_monster, make_world

OT = ObjType  # (E741-safe alias for the C objects table rows)
SATIATED = 0  # HungerState.SATIATED (C enum value)


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def make_food(otyp, id="food_0", **kw):
    it = Item(
        id=id,
        otype=ObjectType.FOOD,
        name=object_type(otyp).name,
        otyp=otyp.value,
        oclass=ObjClass.FOOD.value,
        **kw,
    )
    return it


def add_food(w, it):
    it.carrier = "player"
    w.items[it.id] = it
    w.hero.inventory.append(it)
    return it


def set_hunger(w, h, uhs):
    you(w.hero).uhunger = h
    you(w.hero).uhs = uhs


# ------------------------------------------------------------
# the C rounddiv helper (src/hack.c)
# ------------------------------------------------------------


def test_rounddiv_is_the_c_formula():
    """C: rounddiv (hack.c 4551-4572) -- absolute values first, then
    `2 * m >= y` rounds up, then the sign of x * y is re-applied.  A
    zero divisor is `panic("division by zero in rounddiv")` in C and a
    ZeroDivisionError in the port."""
    assert rounddiv(800, 5) == 160
    assert rounddiv(50, 1) == 50
    assert rounddiv(5, 3) == 2  # 1.67 -> 2
    assert rounddiv(1, 2) == 1  # 0.5  -> 1
    assert rounddiv(101, 3) == 34  # 33.67 -> 34
    assert rounddiv(-800, 5) == -160
    assert rounddiv(800, -5) == -160
    try:
        rounddiv(1, 0)
        assert False, "expected ZeroDivisionError"
    except ZeroDivisionError:
        pass


# ------------------------------------------------------------
# the framework: the generator protocol
# ------------------------------------------------------------


def counter(n, cleanup=None):
    """A dummy occupation (the protocol in core/occupation's
    docstring): ticks `n` rounds, the except clause records the tick
    count it was stopped on."""
    ev = []
    k = 0
    try:
        while True:
            rng = yield ev  # noqa: F841  (the protocol's rng slot)
            k += 1
            if k >= n:
                return [MessageEvent(f"done after {k}")]
            ev = [MessageEvent(f"tick {k}")]
    except OccupationStopped:
        if cleanup is not None:
            cleanup.append(k)
        return [MessageEvent("cleanup")]


def test_framework_run_and_complete():
    """The generator RETURN value is the completion events; the
    occupation clears itself."""
    w = make_world()
    start_occupation(w, counter(3), "testing")
    assert texts(run_occupation(w, SeqRng())) == ["tick 1"]
    assert w.occupation is not None
    assert texts(run_occupation(w, SeqRng())) == ["tick 2"]
    assert texts(run_occupation(w, SeqRng())) == ["done after 3"]
    assert w.occupation is None
    assert run_occupation(w, SeqRng()) == []  # nothing running


def test_framework_stop_throws_into_the_generator():
    """The cleanup runs (the except clause), and the framework
    appends the C stop_occupation line "You stop <occtxt>."
    (allmain.c 693-696).  C suppresses that line only through
    maybe_finished_meal(), i.e. for a meal with no bites left, which
    finishes instead of stopping (eat.c 3881-3894)."""
    w = make_world()
    cleanup = []
    start_occupation(w, counter(10, cleanup), "testing")
    run_occupation(w, SeqRng())
    ev = stop_occupation(w)
    assert texts(ev) == ["cleanup", "You stop testing."]
    assert cleanup == [1]  # stopped after tick 1
    assert w.occupation is None
    assert stop_occupation(w) == []  # nothing running


def test_framework_prime_is_degenerate_when_the_generator_returns():
    """A generator that RETURNs before its first round (no prime
    yield) completes on the prime next(), no game round consumed."""
    w = make_world()

    def instant():
        return [MessageEvent("instant")]
        yield  # unreachable -- makes this a generator

    start_occupation(w, instant(), "instant")
    assert texts(run_occupation(w, SeqRng())) == ["instant"]
    assert w.occupation is None


# ------------------------------------------------------------
# eating: the one-turn foods are unchanged
# ------------------------------------------------------------


def test_apple_is_one_turn_unchanged():
    """The delay-1 apple (nutrition 50, objects.h 1080): fprefx is the
    whole feedback (doeat calls it before start_eating, eat.c 3043),
    and the single bite is the whole piece -- reqtime collapses to
    rounddiv(1 * 50, 50) = 1, so `++usedtime >= reqtime` finishes it
    inside start_eating.  done_eating(FALSE) means no "You finish"
    line for a one-bite meal that was not already partly eaten
    (eat.c 2070-2074), and no occupation is ever set."""
    w = make_world()
    ap = add_food(w, make_food(OT.APPLE))
    ev = eat_food(w, "player", ap.id, SeqRng())
    assert texts(ev) == ["This apple is delicious!"]
    assert you(w.hero).uhunger == 950
    assert ap not in w.hero.inventory
    assert w.occupation is None


# ------------------------------------------------------------
# eating: the multi-turn meal (the C eatfood occupation)
# ------------------------------------------------------------


def test_ration_meal_timeline():
    """C: the food ration (nutrition 800, oc_delay 5, objects.h 1110):
    nmod = -800/5, so the first bite (160) lands on the command turn
    (start_eating's bite, eat.c 2054) and one bite per round follows
    (eatfood -> bite), 5 bites and 800 nutrition in all.

    C then spends one more round on done_eating -- the last eatfood
    only answers "still busy" (eat.c 538-545, consume_oeaten
    3841-3857) -- while the port prints "You finish eating ..." on
    the round of the fifth bite.  Until it is used up the piece's
    `oeaten` is the PORT's eaten-so-far counter (C keeps the
    remainder there), hence 160 after the first bite and 800 at the
    end."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION))
    set_hunger(w, 200, hunger_state(200))
    ev = eat_food(w, "player", r.id, SeqRng())
    assert texts(ev) == ["This food really hits the spot!"]
    assert you(w.hero).uhunger == 360  # 200 + 160
    assert r.oeaten == 160
    assert w.occupation is not None
    assert w.occupation.text == "eating the food ration"
    for expected in (520, 680, 840):
        ev = run_occupation(w, SeqRng())
        assert texts(ev) == []
        assert you(w.hero).uhunger == expected
    ev = run_occupation(w, SeqRng())
    assert texts(ev) == ["You finish eating the food ration."]
    assert you(w.hero).uhunger == 1000  # 200 + 5 * 160
    assert r not in w.hero.inventory
    assert r.oeaten == 800
    assert w.occupation is None


def test_ration_interrupted_by_nearby_monster():
    """C: the moveloop's monster_nearby() check runs AFTER the tick
    (allmain.c 499-509), so the round's bite still lands; then
    stop_occupation ("You stop eating ...", allmain.c 695) and
    reset_eat (allmain.c 508).  monster_nearby() (hack.c 4106-4127)
    scans the 3x3 ring around the hero and needs a spot-able, hostile,
    non-helpless monster, which is why the goblin only interrupts once
    it has stepped adjacent.  reset_eat only flags `doreset` -- the
    piece keeps its oeaten bookkeeping until do_reset_eat runs
    touchfood (eat.c 309-319, 427-452) -- and the resume takes C's
    already_partly_eaten path (eat.c 3047-3051) for the reduced
    duration (the rounddiv recompute)."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION))
    g = make_monster("goblin", pos=(9, 4))
    w.actors[g.id] = g
    set_hunger(w, 200, hunger_state(200))
    eat_food(w, "player", r.id, SeqRng())
    assert you(w.hero).uhunger == 360  # first bite
    run_occupation(w, SeqRng())  # no monster nearby
    assert you(w.hero).uhunger == 520
    assert w.occupation is not None
    g.pos = (7, 4)  # adjacent
    ev = run_occupation(w, SeqRng())
    assert texts(ev) == ["You stop eating the food ration."]
    assert you(w.hero).uhunger == 680  # the tick still landed
    assert r.oeaten == 480
    assert w.occupation is None
    assert r in w.hero.inventory
    # the resume: left 320 -> reqtime rounddiv(5*320, 800) = 2
    ev = eat_food(w, "player", r.id, SeqRng())
    assert texts(ev) == ["You begin eating the food ration."]
    assert you(w.hero).uhunger == 840
    assert r.oeaten == 640
    ev = run_occupation(w, SeqRng())
    assert texts(ev) == ["You finish eating the food ration."]
    assert you(w.hero).uhunger == 1000  # all 800 nutrition
    assert r not in w.hero.inventory


def test_resume_plan_is_the_c_rounddiv_recompute():
    """C: the doeat reqtime / nmod math (eat.c 3054-3082) --
    `reqtime = rounddiv(oc_delay * oeaten, obj_nutrition)` and
    `nmod = -oeaten / reqtime` (C's oeaten is what is LEFT, so its nmod
    is negative; the port hands back the bite as a positive number).
    The port's `oeaten` is what was already EATEN, so 480 of 800 eaten
    leaves 320, and rounddiv(5 * 320, 800) = 2 turns of 160."""
    from core.hunger import _meal_plan

    r = make_food(OT.FOOD_RATION)  # nutrition 800, delay 5
    assert _meal_plan(r, False) == (5, 160)
    r.oeaten = 480
    assert _meal_plan(r, True) == (2, 160)  # left 320 over 2 turns
    r.oeaten = 800
    assert _meal_plan(r, True) is None  # fully eaten
    ap = make_food(OT.APPLE)  # nutrition 50, delay 1
    assert _meal_plan(ap, False) == (1, 50)


def test_busy_refuses_a_second_meal():
    """A port-only guard.  C cannot reach this state -- while an
    occupation runs the moveloop returns before rhack() (allmain.c
    511), so a second #eat is never issued -- and C's doeat has no
    busy check and no such message (no "already busy" line exists in
    the tree); a direct second call would just clobber
    svc.context.victual.  The port refuses instead."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION, id="food_r"))
    ap = add_food(w, make_food(OT.APPLE, id="food_a"))
    set_hunger(w, 200, hunger_state(200))
    eat_food(w, "player", r.id, SeqRng())
    assert w.occupation is not None
    ev = eat_food(w, "player", ap.id, SeqRng())
    assert texts(ev) == ["You are already busy."]
    assert ap in w.hero.inventory


def test_fully_eaten_item_is_the_c_used_up_branch():
    """The port's "nothing left" guard: with `oeaten` counting the
    nutrition already eaten, `oeaten == nutrition` has no bites left,
    so the meal plan answers None and eat_food consumes the piece
    silently (C: the zero_victual reset of done_eating, eat.c 577).

    C never holds such a piece in the pack: its "no bites left"
    marker is `oeaten == 1`, set by consume_oeaten (eat.c 3872-3876)
    and only ever transiently.  Feeding one to C's doeat would print
    "You begin eating ..." (already_partly_eaten TRUE, eat.c
    3047-3051), collapse reqtime to rounddiv(5 * 1, 800) = 0 with nmod
    0 -- no nutrition at all -- and then finish + useup on the same
    turn (eat.c 2070-2074).  So this is the port's message list, not
    C's."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION, oeaten=800))
    set_hunger(w, 200, hunger_state(200))
    ev = eat_food(w, "player", r.id, SeqRng())
    assert texts(ev) == []
    assert r not in w.hero.inventory
    assert w.occupation is None


# ------------------------------------------------------------
# eating: the choke end (C: bite() returning 1)
# ------------------------------------------------------------


def test_choke_vomit_ends_the_meal_and_keeps_the_piece():
    """C: the gauge crossing 2000 during a meal that began SATIATED
    (`canchoke`, eat.c 3082/3302): the survived choke -- `Breathless ||
    Hunger || !rn2(20)`, i.e. a ZERO draw (eat.c 258) -- vomits and
    ends the meal, because bite() returns 1 and start_eating only
    resumes with the leftover-bites check (eat.c 2054-2068).  The
    piece stays for a later resume."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION))
    set_hunger(w, 1950, hunger_state(1950))  # SATIATED -> canchoke
    ev = eat_food(w, "player", r.id, SeqRng(0))  # rn2(20) == 0: survive
    assert texts(ev) == ["You stuff yourself and then vomit voluminously."]
    assert you(w.hero).uhunger == 1110  # 1950 + 160 - 1000
    assert w.occupation is None  # the meal ended
    assert r.oeaten == 160
    assert r in w.hero.inventory  # the piece stays


def test_choke_death_during_a_meal_tick():
    """C: the 19/20 choke death on a meal tick (any NONZERO rn2(20),
    here 13 -- eat.c 258-287).  The piece stays, partly eaten.

    The meal has to BEGAN satiated: `victual.canchoke` snapshots
    `u.uhs == SATIATED` once, in doeat (eat.c 3082), and lesshungry
    only reaches choke() when it is set (eat.c 3301-3305) -- a hero who
    starts at 200 can never choke, whatever his state becomes
    mid-meal.  So the gauge starts at 1800 (SATIATED, canchoke TRUE):
    the first bite (1960) only crosses the 1500 full-warning line
    (eat.c 3315-3319), the next one crosses 2000 and choke() kills.

    C also puts its "Continue eating?" prompt on that first bite
    (`canchoke && reqtime - usedtime > 1`, eat.c 3325-3333, and
    paranoid_query asks even with the option off); the port prints the
    warning only, i.e. it answers yes.

    The hero is POLYMORPHED: the polymorph wave's decision-6 arm
    rehumanizes a form-death at 1 hp, so the human death path is
    pinned through the form (PLAN-POLYMORPH.md)."""
    from core.hunger import hunger_state

    w = make_world(hero=make_hero_poly(hp=25))
    r = add_food(w, make_food(OT.FOOD_RATION))
    set_hunger(w, 1800, hunger_state(1800))
    assert you(w.hero).uhs == SATIATED  # the canchoke snapshot, eat.c 3082
    eat_food(w, "player", r.id, SeqRng())
    assert you(w.hero).uhunger == 1960  # 1800 + 160: no choke yet
    assert w.occupation is not None
    ev = run_occupation(w, SeqRng(13))
    assert "You choke over your food." in texts(ev)
    # the form-death rehumanizes (decision 6): alive at 1 hp.
    assert w.hero.alive and w.hero.hp == 1
    assert w.occupation is None
    assert r in w.hero.inventory


# ------------------------------------------------------------
# the step() wiring
# ------------------------------------------------------------


def test_step_full_ration_meal():
    """The whole meal through step(): the hunger tick lands before
    each bite (gethungry sits in the pre-occupation block, allmain.c
    355 vs 486), 200 - 5 + 800 = 995.  Five turns here against C's
    six: the port's finishing round is the one with the last bite."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION))
    set_hunger(w, 200, hunger_state(200))
    ev = step(w, EatCommand(r.id), SeqRng())
    assert texts(ev) == ["This food really hits the spot!"]
    assert you(w.hero).uhunger == 359  # 200 - 1 + 160
    assert w.occupation is not None
    for _ in range(3):
        ev = step(w, WaitCommand(), SeqRng())
        assert texts(ev) == []
    ev = step(w, WaitCommand(), SeqRng())
    assert texts(ev) == ["You finish eating the food ration."]
    assert you(w.hero).uhunger == 995
    assert r not in w.hero.inventory
    assert w.occupation is None
    assert w.turn == 5


def test_step_ignores_commands_during_the_meal():
    """C: the moveloop's occupation block consumes the turn and
    `return`s before rhack() (allmain.c 486-511), so the command is
    not merely ignored, it is never read (the hero neither moves nor
    acts)."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION))
    set_hunger(w, 200, hunger_state(200))
    step(w, EatCommand(r.id), SeqRng())
    pos = w.hero.pos
    step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero.pos == pos  # not moved
    assert you(w.hero).uhunger == 518  # 359 - 1 + 160
    assert w.occupation is not None
    step(w, WaitCommand(), SeqRng())
    assert w.occupation is not None
    # the meal is still running when the monster phase runs; the
    # conftest world has no monsters, so nothing interrupts
    assert you(w.hero).uhunger == 677


def test_step_fainted_hero_suspends_the_meal():
    """C: the `gm.multi >= 0` half of the moveloop guard (allmain.c
    486) -- a fainted hero (gm.multi == -duration) neither advances
    nor stops the occupation.  The hunger tick still runs (gethungry
    is in the "actual time passed" block above it, allmain.c 355),
    but a fainted hero is `Unaware` (youprop.h 399), so the
    `(!Unaware || !rn2(10))` gate (eat.c 3179) needs a ZERO draw to
    cost a point: the nonzero SeqRng 1 blocks the decrement."""
    from core.hunger import hunger_state

    w = make_world()
    r = add_food(w, make_food(OT.FOOD_RATION))
    set_hunger(w, 200, hunger_state(200))
    eat_food(w, "player", r.id, SeqRng())
    assert r.oeaten == 160
    you(w.hero).fainted = 5
    ev = step(w, MoveCommand(1, 0), SeqRng(1))
    assert texts(ev) == []
    assert w.occupation is not None  # suspended, not stopped
    assert r.oeaten == 160  # no bite while fainted
    assert you(w.hero).uhunger == 360  # unaware: no metabolism point
    assert you(w.hero).fainted == 4
