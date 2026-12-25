"""Pins for core/steed.py -- the riding system (Wave 202).

Ground truth: src/steed.c (the 15 functions), plus the two wiring
points: hack.c 2879-2884 (the steed follows the hero and
``exercise_steed`` runs) and mon.c 273-275 (the steed is in fmon but
not on the map -- it takes no monster turn of its own).
"""

from __future__ import annotations

from core import steed
from core.commands import RideCommand
from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.objects_defs import W_SADDLE, Skill
from core.rnd import Rng
from core.steed import DISMOUNT_BYCHOICE, DISMOUNT_FELL, DISMOUNT_THROWN
from core.step import step
from core.types import Item, ObjectType, you
from core.weapon import P_UNSKILLED, Skills
from conftest import make_hero, make_monster, make_world

# ------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------


def _pm(name: str) -> int:
    return PM_NAMES.index(name)


def _row(name: str):
    ptr = MONS[_pm(name)]
    assert ptr is not None
    return ptr


def _mon(name: str, pos=(7, 4), **kw):
    """A monster carrying its table row (the test_worm _mon shape)."""
    ptr = _row(name)
    kw.setdefault("hp", 20)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=name.replace(" ", "_"),
        pos=pos,
        name=name,
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _saddle(mon, **kw):
    """The saddle item worn by ``mon`` (W_SADDLE on the item)."""
    return Item(
        id="saddle_0",
        otype=ObjectType.TOOL,
        name="saddle",
        otyp=int(O.SADDLE),
        owornmask=W_SADDLE,
        carrier=mon.id,
        **kw,
    )


def _world(hero=None, monsters=(), items=()):
    hero = hero if hero is not None else make_hero(pos=(6, 4))
    return make_world(hero=hero, monsters=monsters, items=items)


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


class _Rng:
    """A recording rng for the port's 0-based ``randint(0, n - 1)``
    adapters: each call records its bounds and answers the next queued
    value (clipped into range; the low bound when the queue is empty).
    ``_rnd(n)`` is ``_rn2(n) + 1`` -- a queued v answers rnd(n) as v+1."""

    def __init__(self, *answers):
        self.calls = []
        self._answers = list(answers)

    def randint(self, a, b):
        self.calls.append((a, b))
        v = self._answers.pop(0) if self._answers else a
        return max(a, min(v, b))


def _fill_sight(w) -> None:
    """vision_recalc + all-clear: the hero's can_see gate (the
    tests/test_monmove.py shape; a bare World sees nothing)."""
    from core.vision import IN_SIGHT, vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]
    if w.vision is not None:
        for j in range(len(w.vision.could_see)):
            row = w.vision.could_see[j]
            for i in range(len(row)):
                row[i] |= IN_SIGHT


# ------------------------------------------------------------
# can_saddle / can_ride
# ------------------------------------------------------------


def test_can_saddle_accepts_a_pony_and_rejects_a_kobold():
    assert steed.can_saddle(_mon("pony"))
    assert steed.can_saddle(_mon("warhorse"))  # S_UNICORN, large
    assert not steed.can_saddle(_mon("kobold"))
    assert not steed.can_saddle(_mon("giant ant"))
    # a big, solid, non-humanoid non-steed class: only the mlet -> STEEDS
    # term rejects this one (the other terms all pass)
    assert not steed.can_saddle(_mon("giant spider"))
    assert not steed.can_saddle(_mon("long worm"))


def test_can_saddle_allows_the_humanoid_centaur_exception():
    # C: (!humanoid(ptr) || ptr->mlet == S_CENTAUR)
    assert steed.can_saddle(_mon("plains centaur"))


def test_can_ride_needs_a_tame_steed_and_a_humanoid_hero():
    pony = _mon("pony", mtame=1)
    w = _world(monsters=[pony])
    assert steed.can_ride(w, pony)
    pony.mtame = 0
    assert not steed.can_ride(w, pony)


def test_can_ride_rejects_a_hero_too_big_for_the_saddle():
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), mdata=_row("giant"))
    w = _world(hero=hero, monsters=[pony])
    assert not steed.can_ride(w, pony)


# ------------------------------------------------------------
# current_steed / rider_cant_reach
# ------------------------------------------------------------


def test_current_steed_answers_none_unless_usteed_is_set():
    pony = _mon("pony", mtame=1)
    w = _world(monsters=[pony])
    assert steed.current_steed(w) is None
    you(w.hero).usteed = pony.id
    assert steed.current_steed(w) is pony


def test_rider_cant_reach_speaks_of_your_steed():
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    assert _texts(steed.rider_cant_reach(w)) == [
        "You aren't skilled enough to reach from your pony."
    ]


# ------------------------------------------------------------
# maybewakesteed
# ------------------------------------------------------------


def test_maybewakesteed_clears_sleeping_and_meating():
    pony = _mon("pony", mtame=1, sleeping=5, meating=3)
    w = _world(monsters=[pony])
    events = steed.maybewakesteed(w, pony, _Rng())
    assert pony.sleeping == 0 and pony.meating == 0
    assert _texts(events) == ["The pony wakes up."]


def test_maybewakesteed_is_silent_for_an_awake_steed():
    pony = _mon("pony", mtame=1)
    w = _world(monsters=[pony])
    assert steed.maybewakesteed(w, pony, _Rng()) == []


# ------------------------------------------------------------
# mount_steed
# ------------------------------------------------------------


def test_mount_steed_refuses_an_unsaddled_monster():
    pony = _mon("pony", mtame=3)
    w = _world(monsters=[pony])
    events = steed.mount_steed(w, pony, True, _Rng())
    assert _texts(events) == ["The pony is not saddled."]
    assert you(w.hero).usteed is None


def test_mount_steed_refuses_a_wild_monster():
    pony = _mon("pony", mtame=0)
    saddle = _saddle(pony)
    w = _world(monsters=[pony], items=[saddle])
    events = steed.mount_steed(w, pony, True, _Rng())
    assert _texts(events) == ["I think the pony would mind."]
    assert you(w.hero).usteed is None


def test_mount_steed_success_sets_usteed_and_moves_the_hero():
    pony = _mon("pony", pos=(7, 4), mtame=3)
    saddle = _saddle(pony)
    w = _world(monsters=[pony], items=[saddle])
    events = steed.mount_steed(w, pony, False, _Rng(), dest=(7, 4))
    assert you(w.hero).usteed == pony.id
    assert w.hero.pos == pony.pos == (7, 4)
    assert pony.mtame == 2  # C: --mtmp->mtame on a non-forced mount
    assert "You mount the pony." in _texts(events)


def test_mount_steed_tame_decrement_resists_when_the_last_tameness_goes():
    pony = _mon("pony", pos=(7, 4), mtame=1)
    saddle = _saddle(pony)
    w = _world(monsters=[pony], items=[saddle])
    events = steed.mount_steed(w, pony, False, _Rng(), dest=(7, 4))
    assert pony.mtame == 0
    assert _texts(events) == ["The pony resists!"]
    assert you(w.hero).usteed is None


def test_mount_steed_already_riding_refuses():
    pony = _mon("pony", mtame=3)
    saddle = _saddle(pony)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony], items=[saddle])
    events = steed.mount_steed(w, pony, True, _Rng())
    assert _texts(events) == ["You are already riding the pony."]


def test_mount_steed_slip_gate_boundary_is_the_rnd_20_die():
    """C 341: ``u.ulevel + mtmp->mtame < rnd(MAXULEV / 2 + 5)`` -- a
    level-1 hero with a tame-2 pony loses a point of tameness first
    (ulevel + mtame == 2) and so slips when the die is 3, not when it
    is 2."""
    for answer, slips in ((1, False), (2, True)):
        pony = _mon("pony", pos=(7, 4), mtame=2)
        saddle = _saddle(pony)
        w = _world(monsters=[pony], items=[saddle])
        # the queued value answers rn2(20); rnd(20) is rn2(20) + 1
        events = steed.mount_steed(w, pony, False, _Rng(answer, 0), dest=(7, 4))
        texts = _texts(events)
        if slips:
            assert "You slip while trying to get on the pony." in texts
            assert you(w.hero).usteed is None
            assert any(isinstance(e, DamageEvent) for e in events)
        else:
            assert "You mount the pony." in texts
            assert you(w.hero).usteed == pony.id


def test_mount_steed_slip_damage_is_rn1_5_10():
    pony = _mon("pony", pos=(7, 4), mtame=2)
    saddle = _saddle(pony)
    hero = make_hero(pos=(6, 4), confused=1)  # short-circuits the rnd draw
    w = make_world(hero=hero, monsters=[pony], items=[saddle])
    events = steed.mount_steed(w, pony, False, _Rng(4), dest=(7, 4))
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0].amount == 10 + 4  # rn1(5, 10) = rn2(5) + 10
    assert dmg[0].source == "slipped while mounting"
    assert "You slip while trying to get on the pony." in _texts(events)


def test_mount_steed_refuses_a_long_worm_tail_square():
    # the worm's own square is the head; a tail square answers the worm
    # (World.monster_at falls through to worm_at) but its pos differs
    worm = _mon("long worm", pos=(9, 4), mtame=3)
    saddle = _saddle(worm)
    w = _world(monsters=[worm], items=[saddle])
    events = steed.mount_steed(w, worm, True, _Rng(), dest=(7, 4))
    assert _texts(events) == ["You couldn't ride a long worm, let alone its tail."]
    assert you(w.hero).usteed is None


def test_mount_steed_refuses_an_encumbered_hero():
    pony = _mon("pony", pos=(7, 4), mtame=3)
    saddle = _saddle(pony)
    w = _world(monsters=[pony], items=[saddle])
    w.hero.inventory.append(_heavy())
    events = steed.mount_steed(w, pony, False, _Rng(), dest=(7, 4))
    assert _texts(events) == ["You can't do that while carrying so much stuff."]


def _heavy():
    """A carried boulder: great enough weight that near_capacity() is
    past SLT_ENCUMBER for the 12/12/12 hero (weight_cap 1000)."""
    return Item(
        id="boulder_0",
        otype=ObjectType.BOULDER,
        name="boulder",
        otyp=int(O.BOULDER),
        owornmask=0,
        carrier="player",
        owt=1200,
        quan=1,
    )


# ------------------------------------------------------------
# doride / the RideCommand
# ------------------------------------------------------------


def test_doride_mounts_the_adjacent_monster_and_dismounts_again():
    pony = _mon("pony", pos=(7, 4), mtame=3)
    saddle = _saddle(pony)
    w = _world(monsters=[pony], items=[saddle])
    rng = _Rng(*([0] * 20))
    steed.doride(w, 1, 0, rng, force=True)
    assert you(w.hero).usteed == pony.id
    steed.doride(w, 0, 0, rng)
    assert you(w.hero).usteed is None


def test_doride_with_no_direction_and_no_steed_is_a_noop():
    pony = _mon("pony", pos=(7, 4), mtame=3)
    w = _world(monsters=[pony])
    assert steed.doride(w, 0, 0, _Rng()) == []
    assert you(w.hero).usteed is None


def test_step_dispatches_ridecommand_and_the_steed_takes_no_monster_turn():
    pony = _mon("pony", pos=(7, 4), mtame=3)
    saddle = _saddle(pony)
    w = _world(monsters=[pony], items=[saddle])
    step(w, RideCommand(1, 0), _Rng(*([0] * 60)))
    assert you(w.hero).usteed == pony.id
    # the steed is in fmon but not on the map: it stands with the hero
    assert pony.pos == w.hero.pos == (7, 4)


def test_the_ride_question_is_a_direction():
    """ui.prompts: '#ride' is C's getdir (doride, src/steed.c 177-193;
    the Wave 212 binding) -- the vi keys answer, a non-direction is C's
    refusal, ESC is Never_mind, and the answer is a RideCommand."""
    from ui import prompts

    w = _world()
    q = prompts.ask("#ride")
    assert q is not None and q.want == prompts.DIRECTION
    assert prompts.answer(w, q, "l") == RideCommand(1, 0)
    assert prompts.answer(w, q, "n") == RideCommand(1, 1)  # vi n = SE
    refusal = prompts.answer(w, q, "x")
    assert isinstance(refusal, prompts.Refusal)
    assert refusal.text == prompts.STRANGE_DIRECTION
    assert prompts.answer(w, q, "Escape") is None
    assert prompts.reply(w, q, "h").command == RideCommand(-1, 0)


# ------------------------------------------------------------
# exercise_steed
# ------------------------------------------------------------


def test_exercise_steed_counts_one_hundred_turns_to_a_skill_advance():
    skills = Skills()
    skills.skill[int(Skill.P_RIDING)] = P_UNSKILLED
    skills.max_skill[int(Skill.P_RIDING)] = 2
    hero = make_hero(pos=(6, 4), usteed="pony_0", skills=skills)
    w = make_world(hero=hero)
    for _ in range(99):
        assert steed.exercise_steed(w, _Rng()) == []
    assert you(hero).urideturns == 99
    steed.exercise_steed(w, _Rng())
    assert you(hero).urideturns == 0
    assert skills.advance[int(Skill.P_RIDING)] == 1


def test_exercise_steed_is_a_noop_without_a_steed():
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    assert steed.exercise_steed(w, _Rng()) == []
    assert you(hero).urideturns == 0


# ------------------------------------------------------------
# kick_steed
# ------------------------------------------------------------


def test_kick_steed_gallops_and_sets_ugallop():
    pony = _mon("pony", mtame=3)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    events = steed.kick_steed(w, _Rng(0, 7))
    assert _texts(events) == ["The pony gallops!"]
    assert you(hero).ugallop == 37  # rn1(20, 30) with draw 7
    assert pony.mtame == 2


def test_kick_steed_throws_the_hero_when_the_die_says_so():
    """C 440-444: `ulevel + mtame < rnd(MAXULEV / 2 + 5)` dismounts
    (DISMOUNT_THROWN)."""
    pony = _mon("pony", mtame=2)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    hero.pos = pony.pos = (6, 4)
    w = make_world(hero=hero, monsters=[pony])
    events = steed.kick_steed(w, _Rng(5))
    assert you(hero).usteed is None
    assert any("are thrown off of the pony!" in t for t in _texts(events))


def test_kick_steed_rousing_a_sleeping_steed_needs_the_rn2_2_roll():
    for answer, expected in ((0, "He rouses himself!"), (1, "He does not respond.")):
        pony = _mon("pony", mtame=3, sleeping=3)
        hero = make_hero(pos=(6, 4), usteed=pony.id)
        w = make_world(hero=hero, monsters=[pony])
        events = steed.kick_steed(w, _Rng(answer))
        assert _texts(events) == [expected]
        assert you(hero).usteed == pony.id


# ------------------------------------------------------------
# landing_spot
# ------------------------------------------------------------


def test_landing_spot_picks_the_first_viable_square_when_no_tie_breaks():
    """The 1-in-viable tie-break coin does NOT fire (the port's
    0-based draw answers 1 = C's rn2(viable) == 1-1 = 0), so the first
    viable square stands.  (Wave 276 re-grounded: the coin's polarity
    was fixed to C's `!rn2(viable)` and the feeds swapped.)"""
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    spot = steed.landing_spot(w, DISMOUNT_BYCHOICE, False, _Rng(*([0] * 12)))
    assert spot == (5, 4)  # C's direction order starts at W


def test_landing_spot_tie_break_substitutes_on_a_zero_rn2_viable():
    """C's tie-break (steed.c 543): `distance == min_distance &&
    !rn2(viable)` -- C's rn2 is 1-BASED, so the substitution fires
    when rn2(viable) == 1 (the 1-in-viable coin); the port's 0-based
    draw answers == 0 for the same event.  (Wave 276 re-grounded this
    pin: the first draft fed 0s -- the coin that does NOT substitute --
    and the inverted port read it as a substitution.)"""
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    spot = steed.landing_spot(w, DISMOUNT_BYCHOICE, False, _Rng(*([1] * 12)))
    # C's tie-break only fires against an EQUAL distance: the
    # orthogonal spots (distu 1) substitute, the diagonals (distu 2)
    # never do -- the last orthogonal square is S
    assert spot == (6, 5)


def test_landing_spot_avoids_a_seen_trap_on_the_first_pass():
    """The known trap on the W square is skipped on pass 0; the coin
    does NOT fire (the 0-based draw answers 1), so the first
    non-trap viable square (N) stands.  (Wave 276 re-ground: the coin
    feed swapped with the polarity fix.)"""
    from core.types import Trap, TrapType

    hero = make_hero(pos=(6, 4))
    trap = Trap(id="trap_0", trap_type=TrapType.BEAR_TRAP, pos=(5, 4), seen=True)
    w = make_world(hero=hero, traps=[trap])
    spot = steed.landing_spot(w, DISMOUNT_BYCHOICE, False, _Rng(*([0] * 12)))
    assert spot == (6, 3)  # N: the W square is the known trap, NW is farther


# ------------------------------------------------------------
# dismount_steed
# ------------------------------------------------------------


def test_dismount_bychoice_refuses_a_cursed_saddle():
    pony = _mon("pony", mtame=1)
    saddle = _saddle(pony)
    saddle.cursed = True
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony], items=[saddle])
    events = steed.dismount_steed(w, DISMOUNT_BYCHOICE, _Rng(*([1] * 12)))
    assert _texts(events) == ["You can't.  The saddle seems to be cursed."]
    assert you(hero).usteed == pony.id
    assert saddle.bknown is True


def test_dismount_bychoice_steps_the_hero_off_and_clears_the_state():
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), usteed=pony.id, ugallop=7)
    hero.pos = pony.pos = (6, 4)
    w = make_world(hero=hero, monsters=[pony])
    events = steed.dismount_steed(w, DISMOUNT_BYCHOICE, _Rng(*([0] * 12)))
    assert you(hero).usteed is None
    assert you(hero).ugallop == 0
    assert hero.pos == (5, 4)  # landing_spot's first pick
    assert pony.pos == (6, 4)  # the steed stays on the hero's old square
    assert "You've been through the dungeon on a pony with no name." in _texts(events)


def test_dismount_without_a_usable_spot_refuses():
    # a 3x3 island of ROOM surrounded by STONE: no adjacent square
    from conftest import make_map

    walls = [(x, y) for y in range(8) for x in range(12) if (x, y) != (6, 4)]
    m = make_map(12, 8, walls=walls)
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    hero.pos = pony.pos = (6, 4)
    w = make_world(map=m, hero=hero, monsters=[pony])
    events = steed.dismount_steed(w, DISMOUNT_BYCHOICE, _Rng(*([1] * 12)))
    assert _texts(events) == ["You can't.  There isn't anywhere for you to stand."]
    assert you(hero).usteed == pony.id


def test_dismount_fell_charges_the_riding_accident_damage():
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    hero.pos = pony.pos = (6, 4)
    w = make_world(hero=hero, monsters=[pony])
    events = steed.dismount_steed(w, DISMOUNT_FELL, _Rng(*([1] * 20)))
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].source == "riding accident"
    assert 10 <= dmg[0].amount <= 19  # rn1(10, 10)
    assert "You fall off of the pony!" in _texts(events)
    assert you(hero).usteed is None


def test_dismount_thrown_is_the_thrown_verb():
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    hero.pos = pony.pos = (6, 4)
    w = make_world(hero=hero, monsters=[pony])
    events = steed.dismount_steed(w, DISMOUNT_THROWN, _Rng(*([1] * 20)))
    assert "You are thrown off of the pony!" in _texts(events)


# ------------------------------------------------------------
# poly_steed / stucksteed / place_monster
# ------------------------------------------------------------


def test_poly_steed_into_a_saddlable_shape_adjusts_the_saddle():
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    events = steed.poly_steed(w, pony, _row("pony"), _Rng())
    assert _texts(events) == ["You adjust yourself in the saddle on your pony."]
    # a changed shape earns the "your new" wording
    events = steed.poly_steed(w, pony, _row("kobold"), _Rng())
    assert _texts(events) == ["You adjust yourself in the saddle on your new pony."]


def test_poly_steed_into_an_unridable_shape_dismounts():
    pony = _mon("pony", mtame=1)
    pony.mdata = _row("kobold")  # no longer saddlable
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    hero.pos = pony.pos = (6, 4)
    w = make_world(hero=hero, monsters=[pony])
    events = steed.poly_steed(w, pony, _row("pony"), _Rng(*([1] * 20)))
    # C: poly_steed falls into dismount_steed(DISMOUNT_FELL)
    assert "You fall off of the pony!" in _texts(events)
    assert you(hero).usteed is None


def test_newcham_on_the_steed_rechecks_the_saddle():
    """C: mon.c 5527-5528 -- a monster that polymorphed while it was the
    hero's steed calls poly_steed (the Wave 212 wiring): the ridable new
    shape keeps the saddle, and the adjust line follows the turn-into
    line (C prints the turn-into message at 5481, poly_steed at 5528)."""
    from core import polymorph

    pony = _mon("pony", pos=(6, 4), mtame=3)
    saddle = _saddle(pony)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony], items=[saddle])
    events = polymorph.newcham(
        w, pony.id, _Rng(*([0] * 40)), _row("horse"), show_msg=True
    )
    assert pony.mdata is _row("horse")
    texts = _texts(events)
    assert "The pony turns into a horse!" in texts
    assert "You adjust yourself in the saddle on your new horse." in texts
    assert you(w.hero).usteed == pony.id


def test_dismount_poly_says_the_hero_can_no_longer_ride():
    pony = _mon("pony", mtame=1)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    hero.pos = pony.pos = (6, 4)
    w = make_world(hero=hero, monsters=[pony])
    # DISMOUNT_POLY skips the known-trap filter passes (start = 2)
    events = steed.dismount_steed(w, steed.DISMOUNT_POLY, _Rng(*([1] * 20)))
    assert "You can no longer ride the pony." in _texts(events)
    assert you(hero).usteed is None


def test_stucksteed_reports_a_sleeping_steed_and_a_feeding_one():
    pony = _mon("pony", mtame=1, sleeping=2)
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    stuck, events = steed.stucksteed(w, False)
    assert stuck is True
    assert _texts(events) == ["Your pony won't move!"]

    pony.sleeping = 0
    pony.meating = 3
    stuck, events = steed.stucksteed(w, False)
    assert stuck is False and events == []
    stuck, events = steed.stucksteed(w, True)
    assert stuck is True
    assert _texts(events) == ["Your pony is still eating."]


def test_stucksteed_is_false_without_a_steed():
    w = make_world(hero=make_hero(pos=(6, 4)))
    assert steed.stucksteed(w, True) == (False, [])


def test_place_monster_sets_the_actor_position():
    pony = _mon("pony", pos=(1, 1))
    w = _world(monsters=[pony])
    steed.place_monster(w, pony, 3, 5)
    assert pony.pos == (3, 5)


# ------------------------------------------------------------
# use_saddle / put_saddle_on_mon
# ------------------------------------------------------------


def test_use_saddle_chance_die_boundary_is_24_for_the_bare_hero():
    """dex 12 + cha 12/2 + 2*3 tame + 1 level * 20 - 20 (unskilled) = 24:
    ``rn2(100) < chance`` succeeds at 23 and resists at 24."""
    for answer, ok in ((23, True), (24, False)):
        pony = _mon("pony", pos=(7, 4), mtame=3)
        saddle_item = Item(
            id="saddle_hero",
            otype=ObjectType.TOOL,
            name="saddle",
            otyp=int(O.SADDLE),
            carrier="player",
        )
        w = _world(monsters=[pony], items=[saddle_item])
        _fill_sight(w)
        events = steed.use_saddle(w, saddle_item, 1, 0, _Rng(answer))
        texts = _texts(events)
        if ok:
            assert "You put the saddle on the pony." in texts
            assert saddle_item.owornmask == W_SADDLE
            assert saddle_item.carrier == pony.id
            assert any(it is saddle_item for it in pony.inventory)
        else:
            assert texts == ["The pony resists!"]
            assert saddle_item.carrier == "player"


def test_use_saddle_refuses_without_a_direction_or_a_target():
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    _fill_sight(w)
    assert _texts(steed.use_saddle(w, None, 0, 0, _Rng())) == [
        "Saddle yourself?  Very funny..."
    ]
    assert _texts(steed.use_saddle(w, None, 1, 0, _Rng())) == ["I see nobody there."]


def test_use_saddle_reports_a_monster_that_already_wears_one():
    pony = _mon("pony", pos=(7, 4), mtame=3)
    saddle_item = _saddle(pony)
    w = _world(monsters=[pony], items=[saddle_item])
    _fill_sight(w)
    events = steed.use_saddle(w, None, 1, 0, _Rng())
    assert _texts(events) == ["The pony doesn't need another one."]


def test_put_saddle_on_mon_makes_a_fresh_saddle_when_none_is_given():
    pony = _mon("pony")
    w = _world(monsters=[pony])
    saddle = steed.put_saddle_on_mon(w, None, pony, Rng(b"steed-test"))
    assert saddle is not None
    assert saddle.owornmask == W_SADDLE
    assert saddle.carrier == pony.id
