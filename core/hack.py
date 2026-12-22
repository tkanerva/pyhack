"""C: src/hack.c -- the hero-movement helpers (the home of ``nomul``).

C's ``hack.c`` is the hero's movement file.  The port splits most of it
next to the only caller (``domove``'s body is core.step, the
encumbrance group is core.invent, ``invocation_pos`` is core.mkmaze).
What several callers SHARE is the movement multiplier -- C's
``nomul`` (hack.c 4160-4173) and the countdown's completion ``unmul``
(hack.c 4175-4208) -- so those get a home of their own here, per the
"one home per C function" contract (ARCHITECTURE.md item 9).

``World.multi`` is C's ``gm.multi`` (decl.h 595): < 0 means "immobile
for -n turns", > 0 the run / travel repeat the port has no state for.
``world.multi_reason`` / ``world.nomovemsg`` are C's ``gm.multi_reason``
(decl.h 596) / ``gn.nomovemsg`` (decl.h 661).

The countdown is NOT here: C decrements the counter in the moveloop's
per-turn block (allmain.c 381-388: ``if (++gm.multi == 0) unmul(0);``)
so core.step runs it, and the hero's action gate reads the counter the
way C's ``else if (gm.multi == 0) rhack(0)`` (allmain.c 533-537) does.

The port's reading of C's writes, at the guard:

- C's ``if (gm.multi < nval) return;`` (4163-4164) is the whole guard;
  the port's sleep / faint / stun counters are C's OTHER negative-multi
  states (C's ``fall_asleep`` calls ``nomul(-n)``, timeout.c 951-974,
  and the port keeps that duration in ``Monster.sleeping``), so they
  answer the same "already immobile" first.
- ``u.uinvulnerable = FALSE`` (4166) has no port state.
- ``end_running(TRUE)`` (4171) is the run / travel teardown; the port's
  only multi-turn action is the occupation, so the call is
  ``core.occupation.stop_occupation``.
- ``cmdq_clear(CQ_CANNED)`` (4172) has no port state (no command queue).
- ``ga.afternmv`` (unmul 4200-4207) has no port state.

``nomul_zero`` stays as the name the call sites use for C's
``nomul(0)`` (the movement-cancel arm: mcastu 207 / buzzmu 1001,
mthrowu's four arms, zap's beam squares, ball's refusal, teleport).
"""

from __future__ import annotations

from typing import List, Optional

from .events import Event, MessageEvent, StatusEvent
from .types import World


def nomul(world: World, nval: int) -> List[Event]:
    """C: ``nomul(int nval)`` (hack.c 4160-4173) -- set the hero's
    movement multiplier.

    C's guard comes first: ``if (gm.multi < nval) return;`` (4163-4164)
    -- a counter already deeper than the requested one is left alone
    (the ab@unido bug fix), so ``nomul(-2)`` on a hero frozen at -14
    does nothing and ``nomul(0)`` on an immobile hero does not wake it.
    The port's sleep / faint / stun counters stand in for C's other
    negative-multi states and answer the same "already immobile".

    Then C's writes: ``u.usleep = 0`` (the ``StatusEvent("wake")``
    intent), ``gm.multi = nval``, the ``multi_reason`` clear on the zero
    arm (4170) and ``end_running(TRUE)`` (4171 -- the port's occupation
    stop)."""
    from .hacklib import is_asleep, is_fainted, is_stunned
    from .occupation import stop_occupation

    # C 4163-4164: `if (gm.multi < nval) return;`
    if world.multi < nval:
        return []
    hero = world.hero
    # the port's sleep / faint / stun stand-ins for C's negative multi
    if is_asleep(hero) or is_fainted(hero) or is_stunned(hero):
        return []
    # C 4167: u.usleep = 0 (the wake intent; a no-op for an awake hero).
    events: List[Event] = [StatusEvent(target=hero.id, effect="wake")]
    world.multi = nval
    if nval == 0:
        world.multi_reason = ""  # C 4169-4170
    # C 4171: end_running(TRUE) -> the port's only multi-turn action.
    events += stop_occupation(world)
    return events


def nomul_zero(world: World) -> List[Event]:
    """C: ``nomul(0)`` -- the movement-cancel arm every call site uses.

    A thin wrapper over ``nomul`` so the call sites keep one name and
    the home stays obvious (the "one name, one home" rule)."""
    return nomul(world, 0)


def unmul(world: World, msg_override: Optional[str] = None) -> List[Event]:
    """C: ``unmul(const char *msg_override)`` (hack.c 4175-4208) -- the
    movement counter ran out: clear it, print the ``nomovemsg`` and
    hand the turn back.

    C's order: ``gm.multi = 0``; the message pick (an override wins,
    else the stored ``gn.nomovemsg``, else ``You_can_move_again``);
    print it when non-empty (C's ``""`` is the silent setting the ball
    drag and the crystal-ball gaze use); clear ``gn.nomovemsg`` /
    ``u.usleep`` / ``gm.multi_reason``.  ``ga.afternmv`` (4200-4207)
    has no port state."""
    events: List[Event] = []
    world.multi = 0
    if msg_override is not None:
        world.nomovemsg = msg_override
    elif world.nomovemsg is None:
        world.nomovemsg = "You can move again."
    if world.nomovemsg:
        events.append(MessageEvent(world.nomovemsg))
    world.nomovemsg = None
    world.multi_reason = ""
    # C 4197: u.usleep = 0.
    events.append(StatusEvent(target=world.hero.id, effect="wake"))
    return events
