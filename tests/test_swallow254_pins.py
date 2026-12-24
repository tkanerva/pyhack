"""Wave 254 pins -- the swallowed-hero interactions, part 4.

C ground truth: teleport.c 2278-2283 (u_teleport_mon's engulfing_u arm
-- the engulfer that holds the hero is itself teleported away: the
"You are no longer inside the <name>!" feedback, ``unstuck(mtmp)``,
then ``rloc``; C's ``m_into_limbo`` fallback is the port's standing
no-limbo reduction -- the monster keeps its square).

Draw discipline: the arm itself is DRAW-FREE in C (the ``unstuck``
tail is the port's draw-free shape -- rng=None keeps the re-hold
cooldown die unspent); ``rloc``'s 50-draw random phase spends the
``rnd(COLNO-1)`` + ``rn2(ROWNO)`` pair per try, so the pins budget
exactly two presets (the first square is accepted; C's rloc_pos_ok
does NOT reject occupied squares, so a co-located blocker cannot
change the budget).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.monst import MONS, PM_NAMES
from core.teleport import u_teleport_mon
from core.types import you


def _engulfer(pos=(8, 4)):
    """An ochre jelly with its real AT_ENGL row (the swallow2 shape)."""
    ptr = MONS[PM_NAMES.index("ochre jelly")]
    assert ptr is not None
    return make_monster(
        kind="ochre jelly",
        pos=pos,
        name="Ochre jelly",
        mdata=ptr,
        mnum=ptr.pmidx,
        hp=20,
        max_hp=20,
        ac=ptr.ac or 5,
        id="ochre_jelly_0",
        lev=1,
    )


def _world(hero=None, monsters=()):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _msgs(events):
    return [e.text for e in events if type(e).__name__ == "MessageEvent"]


def _swallowed_by(w, mon):
    """C's u.uswallow + u.ustuck over ``mon`` (the set_ustuck state).
    The hero rides the swallower's square (the C gulpmu shape) and
    ``world.mswallower`` is filled (the Wave-250 writer) -- both reads
    of the state the arms below make."""
    hero = w.hero
    hero.pos = mon.pos
    you(hero).uswallow = True
    you(hero).ustuck = mon.id
    you(hero).ustuck_mid = 0
    w.mswallower = mon.id
    return hero


# ------------------------------------------------------------
# teleport.c 2278-2283 -- u_teleport_mon's engulfing_u arm
# ------------------------------------------------------------


def test_u_teleport_mon_swallowed_engulfer_is_teleported_away():
    """C 2278-2283: the engulfer holding the hero is itself teleported
    (on a noteleport level -- the arm's gate): the feedback line,
    ``unstuck`` (the hero is expelled), then ``rloc`` moves the
    engulfer away."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    w.map.flags.noteleport = True
    _swallowed_by(w, mon)
    ok, events = u_teleport_mon(w, mon, True, SeqRng(2, 1))
    assert ok is True
    # the hero is expelled: state cleared (the square stays -- C's
    # unstuck writes it BEFORE the engulfer relocates away)
    assert you(w.hero).uswallow is False
    assert you(w.hero).ustuck is None
    assert w.mswallower is None
    # the engulfer is relocated (rloc: rnd(COLNO-1) + 1, rn2(ROWNO))
    assert mon.pos == (3, 1)
    # C's RLOC_MSG: the hero (swallowed, inside the engulfer) sees the
    # engulfer appear next to them -- the rloc_to_core line rides too
    assert _msgs(events) == [
        "You are no longer inside the Ochre jelly!",
        "Ochre jelly appears close by!",
    ]


def test_u_teleport_mon_swallowed_engulfer_arm_is_silent_without_feedback():
    """C 2279: ``give_feedback == FALSE`` prints nothing, but the
    unstuck + rloc still run."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    w.map.flags.noteleport = True
    _swallowed_by(w, mon)
    ok, events = u_teleport_mon(w, mon, False, SeqRng(2, 1))
    assert ok is True
    # the FEEDBACK line is silent (C 2279); the rloc_to_core appear
    # line rides the rloc tail regardless (C passes RLOC_MSG)
    assert _msgs(events) == ["Ochre jelly appears close by!"]
    assert you(w.hero).uswallow is False
    assert mon.pos == (3, 1)


def test_u_teleport_mon_not_engulfing_takes_the_plain_rloc_arm():
    """C: the head only fires when ``u.ustuck == mtmp`` WHILE swallowed;
    a monster swallowed-by-another does NOT take the arm (no line, the
    state survives the plain rloc tail)."""
    mon = _engulfer(pos=(8, 4))
    other = make_monster("goblin", pos=(3, 3), lev=1)
    w = _world(monsters=[mon, other])
    # swallowed -- but by the OTHER monster
    _swallowed_by(w, other)
    ok, events = u_teleport_mon(w, mon, True, SeqRng(2, 1))
    assert ok is True
    assert _msgs(events) == []
    assert you(w.hero).uswallow is True  # the state survives the non-arm
    assert mon.pos == (3, 1)


def test_u_teleport_mon_swallowed_engulfer_on_a_normal_level_stays_inside():
    """C: the arm's gate is ``engulfing_u(mtmp) &&
    noteleport_level(mtmp)`` -- on an ORDINARY level the arm does NOT
    fire and the plain rloc tail runs instead (no line, the hero stays
    swallowed by the engulfer that teleports away).  The mutation this
    catches: dropping the ``noteleport_level`` disjunct fires the arm
    (the hero would be expelled)."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    ok, events = u_teleport_mon(w, mon, True, SeqRng(2, 1))
    assert ok is True
    assert _msgs(events) == []
    assert you(w.hero).uswallow is True  # no unstuck
    assert you(w.hero).ustuck == mon.id
    assert mon.pos == (3, 1)  # the plain rloc tail moved it
