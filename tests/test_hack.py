"""Tests for core.hack -- C's src/hack.c movement-multiplier helpers.

The port carries C's ``nomul`` (hack.c 4160-4173), its countdown's
completion ``unmul`` (hack.c 4175-4208) and the ``nomul_zero`` name the
call sites use for the ``nval == 0`` arm (Wave 227; the ``World.multi``
state itself landed in Wave 230).

C's guard comes first: ``if (gm.multi < nval) return;`` (4163-4164).
The port's three sleep / faint / stun counters are C's OTHER
negative-multi states (C's ``fall_asleep`` calls ``nomul(-n)``), so
they answer "already immobile" too.
"""

from core.events import MessageEvent, StatusEvent
from core.hack import nomul, nomul_zero, unmul
from core.occupation import OccupationStopped, start_occupation
from core.types import you
from conftest import make_world


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def _running(text="eating"):
    """A primed dummy occupation (the core.occupation protocol): it
    RETURNs its cleanup events when the stop throws into it."""

    def gen():
        try:
            while True:
                yield []
        except OccupationStopped:
            return [MessageEvent("cleanup")]

    g = gen()
    next(g)  # the protocol's prime point
    return g, text


def test_nomul_zero_stops_a_running_occupation():
    """C 4171: ``end_running(TRUE)`` is the port's ``stop_occupation``
    -- the task stops, its cleanup runs, the C stop line is spoken and
    the ``u.usleep = 0`` write rides the ``StatusEvent("wake")`` intent."""
    w = make_world()
    start_occupation(w, *_running())
    events = nomul_zero(w)
    assert w.occupation is None
    assert _texts(events) == ["cleanup", "You stop eating."]
    assert StatusEvent(target=w.hero.id, effect="wake") in events


def test_nomul_zero_leaves_a_sleeping_hero_asleep():
    """C 4163-4164: ``if (gm.multi < nval) return;``.  For ``nomul(0)``
    that is ``gm.multi < 0`` -- the port's ``sleeping`` counter -- so the
    call returns at once: no wake intent, and the occupation is NOT
    stopped (the sleep a breath just dealt survives the call)."""
    w = make_world()
    w.hero.sleeping = 3
    start_occupation(w, *_running())
    assert nomul_zero(w) == []
    assert w.hero.sleeping == 3
    assert w.occupation is not None


def test_nomul_zero_guard_covers_the_fainted_and_paralysed_heroes():
    """The other two C negative-multi stand-ins: fainted
    (``You.fainted``, the hunger port) and the port's ``stunned``
    counter."""
    w = make_world()
    you(w.hero).fainted = 2
    assert nomul_zero(w) == []
    you(w.hero).fainted = 0
    w.hero.stunned = 2
    assert nomul_zero(w) == []


def test_nomul_zero_with_nothing_running_returns_the_wake_intent_only():
    """An awake hero with no occupation: C's ``u.usleep = 0`` write is
    the only observable (the port's sleep DURATION is a different field,
    so the intent is a no-op for an awake hero -- a documented
    divergence, the hack.py docstring)."""
    w = make_world()
    assert nomul_zero(w) == [StatusEvent(target=w.hero.id, effect="wake")]


# ------------------------------------------------------------
# Wave 230 -- the real movement multiplier (C's gm.multi)
# ------------------------------------------------------------


def test_nomul_sets_the_negative_multiplier():
    """C 4168: ``gm.multi = nval``.  The ball drag's nomul(-2) is the
    canonical arm: the counter goes negative and the wake intent rides
    the returned events."""
    w = make_world()
    events = nomul(w, -2)
    assert w.multi == -2
    assert events == [StatusEvent(target=w.hero.id, effect="wake")]


def test_nomul_guard_leaves_a_deeper_counter_alone():
    """C 4163-4164: ``if (gm.multi < nval) return;`` -- the ab@unido
    bug fix: a hero frozen for -14 is not OVERWRITTEN by a -2 call, and
    the call answers no events at all."""
    w = make_world()
    w.multi = -14
    assert nomul(w, -2) == []
    assert w.multi == -14
    # the zero arm is the same guard: gm.multi < 0 -> the call returns
    assert nomul_zero(w) == []
    assert w.multi == -14


def test_nomul_zero_clears_the_multi_reason_only_on_the_zero_arm():
    """C 4169-4170: ``if (nval == 0) gm.multi_reason = NULL``.  A
    nomul(-n) leaves the caller's reason write to follow (the callers
    set it AFTER the call, C's own order); the zero arm clears it --
    and the guard (4163: ``gm.multi < nval``) means that only happens
    while gm.multi >= 0 (nomul(0) on an immobile hero returns first)."""
    w = make_world()
    nomul(w, -2)
    w.multi_reason = "dragging an iron ball"
    assert nomul(w, 0) == []  # guard: gm.multi < 0 -> returns
    assert w.multi_reason == "dragging an iron ball"
    w.multi = 0  # an awake, idle hero: the zero arm is live
    nomul(w, 0)
    assert w.multi_reason == ""
    assert w.multi == 0


def test_nomul_zero_clears_a_positive_multiplier():
    """The repeat-command arm (gm.multi > 0) has no port driver, but
    C's ``if (gm.multi < nval)`` guard lets nomul(0) zero it -- and
    the wake intent is all that comes back for an idle hero."""
    w = make_world()
    w.multi = 3
    assert nomul(w, 0) == [StatusEvent(target=w.hero.id, effect="wake")]
    assert w.multi == 0


def test_unmul_prints_the_default_nomovemsg():
    """C 4175-4208: the counter ran out -- ``gm.multi = 0`` and the
    default line ``You can move again.`` (You_can_move_again) when no
    nomovemsg is stored."""
    w = make_world()
    w.multi = -1
    events = unmul(w)
    assert w.multi == 0
    assert _texts(events) == ["You can move again."]
    assert w.nomovemsg is None  # cleared after the print
    assert w.multi_reason == ""
    assert StatusEvent(target=w.hero.id, effect="wake") in events


def test_unmul_prints_the_stored_nomovemsg():
    """The priest's ghost (priest.c 535) stores its own line."""
    w = make_world()
    w.multi = -1
    w.nomovemsg = "You regain your composure."
    assert _texts(unmul(w)) == ["You regain your composure."]
    assert w.nomovemsg is None


def test_unmul_is_silent_for_the_empty_nomovemsg():
    """C's ``gn.nomovemsg = ""`` is the SILENT setting: the ball drag
    (hack.c 2987) and the crystal-ball gaze (detect.c 1315) use it, so
    ``if (*gn.nomovemsg) pline(...)`` prints nothing."""
    w = make_world()
    w.multi = -1
    w.nomovemsg = ""
    events = unmul(w)
    assert _texts(events) == []
    assert StatusEvent(target=w.hero.id, effect="wake") in events


def test_unmul_override_wins_over_the_stored_message():
    """C 4181-4182: ``if (msg_override) gn.nomovemsg = msg_override``."""
    w = make_world()
    w.multi = -1
    w.nomovemsg = "You regain your composure."
    assert _texts(unmul(w, "You can move again.")) == ["You can move again."]
