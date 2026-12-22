"""Tests for core.hack -- C's src/hack.c helpers (Wave 227).

The one function the port carries is the movement-multiplier cancel,
C's ``nomul`` (hack.c 4161-4173), as ``nomul_zero`` (the ``nval == 0``
arm).  C's guard comes first: ``if (gm.multi < nval) return;``
(4163-4164) reads the port's three ``gm.multi < 0`` stand-ins -- asleep
/ fainted / paralysed (the step's ``was_asleep`` trio).
"""

from core.events import MessageEvent, StatusEvent
from core.hack import nomul_zero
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
    """The other two ``gm.multi < 0`` stand-ins: fainted (``You.fainted``,
    the hunger port) and paralysed (the ``stunned`` counter, the
    mcastu.c 764 reading)."""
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
