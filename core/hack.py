"""C: src/hack.c -- the hero-movement helpers (the home of ``nomul``).

C's ``hack.c`` is the hero's movement file.  The port splits most of it
next to the only caller (``domove``'s body is core.step, the
encumbrance group is core.invent, ``invocation_pos`` is core.mkmaze).
What several callers SHARE is the movement-multiplier cancel -- C's
``nomul(0)`` (hack.c 4161-4173) -- so that one gets a home of its own
here, per the "one home per C function" contract (ARCHITECTURE.md item
9).

Why it moved (Wave 227): ``core.mcastu`` carried a private
``_nomul_zero`` (Wave 222) and mthrowu / ball / zap / teleport /
minion each carried a ``movement-multipliers`` ledger row saying they
waited for the same machinery.  One name, one home: ``nomul_zero``.

The port has no ``gm.multi`` (the movement multiplier itself), so C's
``nomul(nval)`` is carried for the arm the multiplier's absence leaves
live -- ``nval == 0``.  Its two observable halves:

- ``u.usleep = 0`` -- the ``StatusEvent("wake")`` intent (the
  core.rules choke point);
- ``end_running(TRUE)`` -- the hero's mid-task occupation stops
  (``core.occupation.stop_occupation``; C's run/travel modes have no
  port state, the occupation is the port's only multi-turn action).

C's ``gm.multi = 0`` / ``gm.multi_reason`` / ``cmdq_clear(CQ_CANNED)``
halves have no port state: a documented divergence, not a ledger row
(the Wave 222 reading).  ``u.usleep`` (C's "fell asleep at move N"
marker, timeout.c 972) is fused with the sleep DURATION into the
port's ``Monster.sleeping``, so the ``u.usleep = 0`` write is the
``StatusEvent("wake")`` intent -- a no-op for an awake hero, the
standing hook for the C write.

C's GUARD comes first: ``if (gm.multi < nval) return;`` (4163-4164).
For ``nval == 0`` that is ``gm.multi < 0`` -- the port's three
``gm.multi < 0`` stand-ins are asleep / fainted / paralysed (the
step's ``was_asleep`` trio), so a nomul(0) does NOT wake a sleeping
hero: the sleep a breath just dealt survives the call, as in C.

The ``nomul(-n)`` arms (the involuntary-immobility writes: hack.c
2984-2987's "dragging an iron ball", mcastu.c 764's paralysis) are NOT
here: the port reads that state as the hero's ``stunned`` counter
(types.py's HStun note, the Wave 221 reading), so their rows do not
wait on this module.
"""

from __future__ import annotations

from typing import List

from .events import Event, StatusEvent
from .types import World


def nomul_zero(world: World) -> List[Event]:
    """C: ``nomul(0)`` (hack.c 4161-4173) -- cancel the movement
    multiplier and end the run.

    C's guard first: a hero whose multi is already negative -- the
    port's asleep / fainted / paralysed trio -- is not woken (C 4163).

    Then the two observable halves the port can state: the ``u.usleep
    = 0`` write (the ``StatusEvent("wake")`` intent, the core.rules
    choke point) and a mid-task occupation stops
    (``end_running(TRUE)`` -> ``stop_occupation``, a direct call: the
    caller runs at this stream position and the cleanup events ride
    the returned list -- the ``_buzz_hero`` / ``m_throw`` precedent)."""
    from .hacklib import is_asleep, is_fainted, is_stunned
    from .occupation import stop_occupation

    hero = world.hero
    # C 4163-4164: `if (gm.multi < nval) return;`
    if is_asleep(hero) or is_fainted(hero) or is_stunned(hero):
        return []
    return [StatusEvent(target=hero.id, effect="wake")] + stop_occupation(world)
