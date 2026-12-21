"""Pins for core/were.py -- the were-creature system (Wave 199).

Ground truth: src/were.c (the 8 functions), mon.c 1198 (were_change's
caller), timeout.c 641-648 (you_unwere from the polymorph timer) and
allmain.c 328-330 (the hero's lycanthropy lottery).

NOTE on the presets: ``conftest.SeqRng.randint(a, b)`` is a VERBATIM
preset (not reduced modulo b+1), so a preset of 0 is C's rn2(n) == 0
and the gate pins below read directly.
"""

from __future__ import annotations

from core import were
from core.events import MessageEvent
from core.monst import MONS, PM_HUMAN, PM_NAMES
from core.monst_defs import NON_PM
from core.objects_defs import Prop
from core.rnd import Rng
from core.types import Monster, you
from conftest import SeqRng, make_hero, make_monster, make_world

from core.were import (
    FULL_MOON,
    NEW_MOON,
    PM_HUMAN_WEREJACKAL,
    PM_HUMAN_WERERAT,
    PM_HUMAN_WEREWOLF,
    PM_JACKAL,
    PM_WARG,
    PM_WEREJACKAL,
    PM_WERERAT,
    PM_WEREWOLF,
    PM_WINTER_WOLF,
    PM_WINTER_WOLF_CUB,
    PM_WOLF,
)

# ------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------


def _row(pm: int):
    ptr = MONS[pm]
    assert ptr is not None
    return ptr


def _mon(pm: int, pos=(8, 4), name=None, **kw) -> Monster:
    """A monster carrying its table row (the test_mhitm _mon shape)."""
    ptr = _row(pm)
    label = name if name is not None else ptr.pmnames[2]
    kw.setdefault("hp", 20)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", label.replace(" ", "_") + "_0")
    return make_monster(
        kind=label,
        pos=pos,
        name=label.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _world(monsters=(), hero=None, night=True, moonphase=FULL_MOON):
    w = make_world(hero=hero or make_hero(pos=(6, 4)), monsters=monsters)
    w.night = night
    w.moonphase = moonphase
    return w


def _sight(w) -> None:
    """The fixture's sight (the test_mhitm _sight shape): every square
    is clear, so ``can_see`` answers True."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


class _RecRng:
    """Records every ``randint(a, b)`` and answers the low bound (or the
    queued answers).  The gate pins read the recorded (a, b)."""

    def __init__(self, *answers):
        self.calls = []
        self._answers = list(answers)

    def randint(self, a, b):
        self.calls.append((a, b))
        if self._answers:
            return self._answers.pop(0)
        return a


# ------------------------------------------------------------
# The two pure tables (were.c 47-93)
# ------------------------------------------------------------


def test_counter_were_pairs_every_werebeast():
    assert were.counter_were(PM_WEREWOLF) == PM_HUMAN_WEREWOLF
    assert were.counter_were(PM_HUMAN_WEREWOLF) == PM_WEREWOLF
    assert were.counter_were(PM_WEREJACKAL) == PM_HUMAN_WEREJACKAL
    assert were.counter_were(PM_HUMAN_WEREJACKAL) == PM_WEREJACKAL
    assert were.counter_were(PM_WERERAT) == PM_HUMAN_WERERAT
    assert were.counter_were(PM_HUMAN_WERERAT) == PM_WERERAT


def test_counter_were_answers_non_pm_for_anything_else():
    assert were.counter_were(PM_JACKAL) == NON_PM
    assert were.counter_were(PM_WOLF) == NON_PM
    assert were.counter_were(PM_HUMAN) == NON_PM
    assert were.counter_were(NON_PM) == NON_PM


def test_were_beastie_maps_the_three_families():
    for pm in (
        PM_WERERAT,
        PM_NAMES.index("sewer rat"),
        PM_NAMES.index("giant rat"),
        PM_NAMES.index("rabid rat"),
    ):
        assert were.were_beastie(pm) == PM_WERERAT, pm
    for pm in (
        PM_WEREJACKAL,
        PM_JACKAL,
        PM_NAMES.index("fox"),
        PM_NAMES.index("coyote"),
    ):
        assert were.were_beastie(pm) == PM_WEREJACKAL, pm
    for pm in (PM_WEREWOLF, PM_WOLF, PM_WARG, PM_WINTER_WOLF, PM_WINTER_WOLF_CUB):
        assert were.were_beastie(pm) == PM_WEREWOLF, pm


def test_were_beastie_answers_non_pm_for_others():
    # C's switch does NOT list the human were-forms (were.c 72-88)
    assert were.were_beastie(PM_HUMAN_WEREWOLF) == NON_PM
    assert were.were_beastie(PM_HUMAN) == NON_PM
    assert were.were_beastie(NON_PM) == NON_PM


def test_the_anchors_are_the_were_rows():
    """The index anchors must name the right table rows: the animal
    forms are M2_WERE without M2_HUMAN; the human were-forms have both."""
    from core.mondata import is_human, is_were

    for beast in (PM_WERERAT, PM_WEREJACKAL, PM_WEREWOLF):
        assert is_were(_row(beast)) and not is_human(_row(beast)), beast
    for human in (PM_HUMAN_WERERAT, PM_HUMAN_WEREJACKAL, PM_HUMAN_WEREWOLF):
        assert is_were(_row(human)) and is_human(_row(human)), human
    assert PM_WERERAT < PM_HUMAN_WERERAT  # the two rows per family


# ------------------------------------------------------------
# were_change -- the moon gate (were.c 8-45)
# ------------------------------------------------------------


def test_were_change_a_non_were_spends_no_draw():
    w = _world(monsters=[_mon(PM_NAMES.index("kobold"), name="kobold")])
    assert were.were_change(w, "kobold_0", SeqRng()) == []
    assert w.were_changes == 0


def test_were_change_human_gate_is_the_moon_roll():
    """C 16-17: rn2(night ? (full ? 3 : 30) : (full ? 10 : 50)) -- the
    human-form werecreature's gate.  The recording rng answers 0 (the
    change), so the recorded bounds ARE the gate."""
    cases = [
        (True, FULL_MOON, (0, 2)),
        (True, NEW_MOON, (0, 29)),
        (False, FULL_MOON, (0, 9)),
        (False, NEW_MOON, (0, 49)),
    ]
    for night, moon, expected in cases:
        rng = _RecRng()
        w = _world(
            monsters=[_mon(PM_HUMAN_WEREWOLF, name="werewolf")],
            night=night,
            moonphase=moon,
        )
        were.were_change(w, "werewolf_0", rng)
        assert rng.calls == [expected], (night, moon, rng.calls)
        assert w.actors["werewolf_0"].mnum == PM_WEREWOLF
        assert w.were_changes == 1


def test_were_change_human_gate_misses_on_a_nonzero_roll():
    w = _world(monsters=[_mon(PM_HUMAN_WEREWOLF, name="werewolf")])
    were.were_change(w, "werewolf_0", SeqRng(1))  # rn2(3) = 1 -> stays
    assert w.actors["werewolf_0"].mnum == PM_HUMAN_WEREWOLF
    assert w.were_changes == 0


def test_were_change_protection_short_circuits_the_human_gate():
    """C 15: ``!Protection_from_shape_changers && !rn2(...)`` -- the
    protection term comes FIRST, so no draw is spent."""
    w = _world(monsters=[_mon(PM_HUMAN_WEREWOLF, name="werewolf")])
    you(w.hero).intrinsics.add(Prop.PROT_FROM_SHAPE_CHANGERS)
    rng = _RecRng()
    assert were.were_change(w, "werewolf_0", rng) == []
    assert rng.calls == []
    assert w.actors["werewolf_0"].mnum == PM_HUMAN_WEREWOLF


def test_were_change_beast_arm_always_draws_rn2_30():
    """C 41: ``!rn2(30) || Protection_from_shape_changers`` -- the
    draw is the LEFT operand, so it is spent even when protected."""
    w = _world(monsters=[_mon(PM_WEREWOLF, name="werewolf")])
    rng = _RecRng()
    were.were_change(w, "werewolf_0", rng)
    assert rng.calls == [(0, 29)]
    assert w.actors["werewolf_0"].mnum == PM_HUMAN_WEREWOLF
    assert w.were_changes == 1

    # a nonzero roll leaves the beast in beast form
    w2 = _world(monsters=[_mon(PM_WEREWOLF, name="werewolf")])
    were.were_change(w2, "werewolf_0", SeqRng(1))
    assert w2.actors["werewolf_0"].mnum == PM_WEREWOLF
    assert w2.were_changes == 0


def test_were_change_beast_arm_reverts_under_protection():
    w = _world(monsters=[_mon(PM_WEREWOLF, name="werewolf")])
    you(w.hero).intrinsics.add(Prop.PROT_FROM_SHAPE_CHANGERS)
    were.were_change(w, "werewolf_0", SeqRng(1))  # rn2(30)=1, but protected
    assert w.actors["werewolf_0"].mnum == PM_HUMAN_WEREWOLF


def test_were_change_howl_when_the_change_is_unseen():
    """C 20-39: an unseen wolf / jackal howls ("You hear a wolf howling
    at the moon.") and wakes the neighbourhood (4 * 4)."""
    w = _world(monsters=[_mon(PM_HUMAN_WEREWOLF, name="werewolf")])
    ev = were.were_change(w, "werewolf_0", SeqRng(0))
    assert "You hear a wolf howling at the moon." in _texts(ev)

    w2 = _world(monsters=[_mon(PM_HUMAN_WEREJACKAL, name="werejackal")])
    ev2 = were.were_change(w2, "werejackal_0", SeqRng(0))
    assert "You hear a jackal howling at the moon." in _texts(ev2)

    # a wererat has no howl (C's default: howler == NULL)
    w3 = _world(monsters=[_mon(PM_HUMAN_WERERAT, name="wererat")])
    ev3 = were.were_change(w3, "wererat_0", SeqRng(0))
    assert not any("howling" in t for t in _texts(ev3))


def test_were_change_seen_prints_the_change_line_not_the_howl():
    w = _world(monsters=[_mon(PM_HUMAN_WEREWOLF, name="werewolf")])
    _sight(w)
    ev = were.were_change(w, "werewolf_0", SeqRng(0))
    texts = _texts(ev)
    assert "the Werewolf changes into a wolf." in texts
    assert not any("howling" in t for t in texts)


# ------------------------------------------------------------
# new_were (were.c 95-138)
# ------------------------------------------------------------


def test_new_were_flips_the_pair_and_heals_a_quarter():
    mon = _mon(PM_HUMAN_WEREWOLF, name="werewolf", hp=10, max_hp=26)
    w = _world(monsters=[mon])
    were.new_were(w, "werewolf_0", SeqRng())
    got = w.actors["werewolf_0"]
    assert got.mnum == PM_WEREWOLF
    assert got.hp == 10 + (26 - 10) // 4  # C 127: (mhpmax - mhp) / 4
    assert got.sleeping == 0


def test_new_were_wakes_a_sleeping_werecreature():
    w = _world(monsters=[_mon(PM_HUMAN_WEREWOLF, name="werewolf", sleeping=25)])
    were.new_were(w, "werewolf_0", SeqRng())
    assert w.actors["werewolf_0"].sleeping == 0


def test_new_were_protection_blocks_only_the_beast_direction():
    """C 103-104: protection stops the human -> beast change; the
    beast -> human change always works."""
    w = _world(monsters=[_mon(PM_HUMAN_WEREWOLF, name="werewolf")])
    you(w.hero).intrinsics.add(Prop.PROT_FROM_SHAPE_CHANGERS)
    were.new_were(w, "werewolf_0", SeqRng())
    assert w.actors["werewolf_0"].mnum == PM_HUMAN_WEREWOLF

    w2 = _world(monsters=[_mon(PM_WEREWOLF, name="werewolf")])
    you(w2.hero).intrinsics.add(Prop.PROT_FROM_SHAPE_CHANGERS)
    were.new_were(w2, "werewolf_0", SeqRng())
    assert w2.actors["werewolf_0"].mnum == PM_HUMAN_WEREWOLF


def test_new_were_unknown_lycanthrope_is_a_silent_no_op():
    """C 107-111: counter_were answering NON_PM is C's impossible()."""
    w = _world(monsters=[_mon(PM_JACKAL, name="jackal")])
    assert were.new_were(w, "jackal_0", SeqRng()) == []
    assert w.actors["jackal_0"].mnum == PM_JACKAL


def test_new_were_beast_to_human_message():
    w = _world(monsters=[_mon(PM_WEREWOLF, name="wolf")])
    _sight(w)
    ev = were.new_were(w, "wolf_0", SeqRng())
    assert "the Wolf changes into a human." in _texts(ev)


# ------------------------------------------------------------
# were_summon (were.c 141-189)
# ------------------------------------------------------------


def test_were_summon_calls_a_wolf_family_horde():
    w = _world()
    _sight(w)
    res = were.were_summon(w, _row(PM_WEREWOLF), False, Rng(b"were-summon"))
    assert 1 <= res.total <= 5  # C: rnd(5) tries
    assert res.generic == "wolf"
    summoned = [m for m in w.actors.values() if not m.is_hero]
    assert len(summoned) == res.total
    names = {m.mdata.pmnames[2] for m in summoned}
    assert names <= {"wolf", "warg", "winter wolf"}, names
    assert res.visible == res.total  # every square is in sight


def test_were_summon_protection_blocks_it_without_a_draw():
    """C 153-154: Protection_from_shape_changers && !yours -> 0 (the
    roll is never reached)."""
    w = _world()
    you(w.hero).intrinsics.add(Prop.PROT_FROM_SHAPE_CHANGERS)
    res = were.were_summon(w, _row(PM_WEREWOLF), False, SeqRng())
    assert res.total == 0 and res.visible == 0
    assert res.generic == "creature"  # C's caller seed, untouched


def test_were_summon_an_unknown_type_spends_one_roll_and_stops():
    w = _world()
    # rnd(5) = 1 (preset 0); the unknown pm takes C's `continue`
    res = were.were_summon(w, _row(PM_NAMES.index("kobold")), False, SeqRng(0))
    assert res.total == 0
    assert res.generic == "creature"


def test_were_summon_yours_tames_the_horde():
    w = _world()
    _sight(w)
    res = were.were_summon(w, _row(PM_WEREWOLF), True, Rng(b"were-yours"))
    assert res.total >= 1
    summoned = [m for m in w.actors.values() if not m.is_hero]
    assert all(m.mtame >= 1 for m in summoned)
    assert all(m.mpeaceful for m in summoned)


# ------------------------------------------------------------
# you_were / you_unwere / set_ulycn (were.c 191-237)
# ------------------------------------------------------------


def test_you_were_is_a_no_op_for_a_non_lycanthrope():
    w = _world()
    assert were.you_were(w, "player", SeqRng()) == []
    assert w.were_changes == 0


def test_you_were_returns_early_when_already_in_beast_form():
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF, mdata=_row(PM_WEREWOLF))
    hero.mnum = PM_WEREWOLF
    w = _world(hero=hero)
    assert were.you_were(w, "player", SeqRng()) == []
    assert w.were_changes == 0


def test_you_were_unchanging_blocks_the_change():
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF)
    you(hero).intrinsics.add(Prop.UNCHANGING)
    w = _world(hero=hero)
    assert were.you_were(w, "player", SeqRng()) == []
    assert w.were_changes == 0


def test_you_were_a_nearby_monster_blocks_an_uncontrolled_change():
    """C 205-207: without polymorph control, monster_nearby() stops it."""
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF)
    w = _world(hero=hero, monsters=[_mon(PM_NAMES.index("kobold"), pos=(7, 4))])
    assert were.you_were(w, "player", SeqRng()) == []
    assert w.were_changes == 0


def test_you_were_polymorph_control_with_a_no_answer_cancels():
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF)
    you(hero).intrinsics.add(Prop.POLYMORPH_CONTROL)
    w = _world(hero=hero)
    assert were.you_were(w, "player", SeqRng(), confirm=False) == []
    assert w.were_changes == 0
    assert were.you_were_question(w, "player") == "Do you want to change into a wolf?"
    assert (
        were.you_were_question(_world(hero=make_hero(ulycn=PM_WEREWOLF)), "player")
        is None
    )


def test_you_were_changes_the_hero_into_the_beast():
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF)
    w = _world(hero=hero)
    ev = were.you_were(w, "player", Rng(b"you-were"))
    assert w.hero.mnum == PM_WEREWOLF
    assert w.hero.mdata is _row(PM_WEREWOLF)
    assert w.were_changes == 1
    assert any("turn into" in t for t in _texts(ev))


def test_you_unwere_purify_cures_the_lycanthropy():
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF)
    w = _world(hero=hero)
    ev = were.you_unwere(w, "player", True, SeqRng())
    assert "You feel purified." in _texts(ev)
    assert you(w.hero).ulycn == NON_PM


def test_you_unwere_rehumanizes_a_beast_with_no_one_near():
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF, mdata=_row(PM_WEREWOLF))
    hero.mnum = PM_WEREWOLF
    w = _world(hero=hero)
    ev = were.you_unwere(w, "player", False, Rng(b"you-unwere"))
    assert w.hero.mnum == PM_HUMAN
    assert any("return to human form" in t for t in _texts(ev))


def test_you_unwere_sets_the_timer_when_it_cannot_rehumanize():
    """C 226-227: is_were && !u.mtimedone -> u.mtimedone = rn1(200, 200)."""
    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF, mdata=_row(PM_WEREWOLF))
    hero.mnum = PM_WEREWOLF
    w = _world(hero=hero, monsters=[_mon(PM_NAMES.index("kobold"), pos=(7, 4))])
    assert you(w.hero).polymorph_timer == 0
    were.you_unwere(w, "player", False, SeqRng(0))
    assert you(w.hero).polymorph_timer == 200  # rn1(200, 200) with rn2 = 0
    assert w.hero.mnum == PM_WEREWOLF  # still a beast


def test_set_ulycn_writes_the_field_and_re_reads_the_form():
    hero = make_hero(pos=(6, 4))
    w = _world(hero=hero)
    you(w.hero).intrinsics.add(Prop.FIRE_RES)  # a stale intrinsic
    were.set_ulycn(w, "player", PM_WEREWOLF)
    assert you(w.hero).ulycn == PM_WEREWOLF
    # set_uasmon replaced the intrinsic set from the (human) form row
    assert Prop.FIRE_RES not in you(w.hero).intrinsics
    were.set_ulycn(w, "player", NON_PM)
    assert you(w.hero).ulycn == NON_PM


# ------------------------------------------------------------
# The wiring: the polymorph timer's were-arm + core.step
# ------------------------------------------------------------


def test_tick_polymorph_runs_you_unwere_for_a_were_form():
    """C: timeout.c 644-645 -- a lycanthrope's timer expiry asks
    you_unwere(FALSE) instead of rehumanize()."""
    from core.polymorph import tick_polymorph

    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF, mdata=_row(PM_WEREWOLF))
    hero.mnum = PM_WEREWOLF
    w = _world(hero=hero)
    you(w.hero).polymorph_timer = 1
    ev = tick_polymorph(w, "player", SeqRng())
    assert you(w.hero).polymorph_timer == 0
    assert w.hero.mnum == PM_HUMAN  # you_unwere's rehumanize ran
    assert any("return to human form" in t for t in _texts(ev))


def test_step_runs_were_change_for_the_monsters():
    """C: m_calcdistress (mon.c 1198) -- the step monster loop's
    were_change.  A sleeping werewolf (sleeping 2 -> 1 after the status
    tick) spends no move, so the moon gate's rn2(3) is the turn's only
    draw."""
    from core.commands import WaitCommand
    from core.step import step

    w = _world(
        monsters=[_mon(PM_HUMAN_WEREWOLF, pos=(8, 4), name="werewolf", sleeping=2)]
    )
    # the moon gate's rn2(3) is first (0 = the change); the second
    # preset is the end-of-round refill_movement draw (mcalcmove).
    step(w, WaitCommand(), SeqRng(0, 0))
    assert w.actors["werewolf_0"].mnum == PM_WEREWOLF
    assert w.were_changes == 1


def test_step_runs_the_hero_lycanthropy_lottery():
    """C: allmain.c 328-330 -- rn2(80 - 20 * night()) for a lycanthrope
    hero who is not polymorphed."""
    from core.commands import WaitCommand
    from core.step import step

    hero = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF)
    w = _world(hero=hero)
    # the lottery's randint(1, 60) answered 2 -> no change
    step(w, WaitCommand(), SeqRng(2))
    assert w.hero.mnum != PM_WEREWOLF
    assert w.were_changes == 0

    hero2 = make_hero(pos=(6, 4), ulycn=PM_WEREWOLF)
    w2 = _world(hero=hero2)
    # randint(1, 60) answered 1 -> the change (polymon draws: the timer
    # rn1(500, 500) then the werewolf form's d(mlvl, 8) dice -- all 0)
    step(w2, WaitCommand(), SeqRng(1, *([0] * 12)))
    assert w2.hero.mnum == PM_WEREWOLF
    assert w2.were_changes == 1
