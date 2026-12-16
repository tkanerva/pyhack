"""PLAN-MHITM-PURE.md phase 1: the effect-yielding driver and the new
intent appliers.

``core.rules.run_effects`` is the driver of the mhitm generator
protocol: a producer yields a batch of intent events, the driver pumps
it through ``process_events`` (the existing choke points) BEFORE the
producer resumes, sends the applied events back, and returns
``(producer_return_value, applied_events)``.

The appliers this wave added to the choke point:

  - ``StatusEvent(effect="reveal")``  -> ``mundetected = False``
  - ``MonsterStoneEvent``             -> ``rules.apply_monstone``
    (the Wave-67 ``mhitm.monstone`` body, moved)
  - ``ErodeArmorEvent``               -> ``rules.apply_erode_armor``
  - ``DisplaceEvent``                 -> ``rules.apply_displace``
  - ``WieldEvent``                    -> ``rules.apply_wield``
"""

from __future__ import annotations

import pytest

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import rules
from core.events import (
    BurnArmorEvent,
    DamageEvent,
    DisplaceEvent,
    ErodeArmorEvent,
    MeatingEvent,
    MessageEvent,
    MonsterStoneEvent,
    StatusEvent,
    TrapChangeEvent,
    TrapDestroyedEvent,
    TrapKnowledgeEvent,
    TrapSeenEvent,
    TrapTriggeredEvent,
    WieldEvent,
)
from core.monst import MONS, PM_NAMES
from core.objects import ObjClass, ObjType, W_WEP
from core.types import DamageType, Item, Monster, ObjectType, Trap, TrapType


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(7, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_mhitm ``_mon``
    helper's shape)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
    )
    w.lev = 1
    return w


class _StatRng:
    """The statue-path rng (the test_mhitm ``_StatRng`` pattern): the
    presets ride the head's own draws, the mkcorpstat reservoir tail
    answers ``rn2(n) = 0``."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, a, b):
        if self._values:
            return self._values.pop(0)
        return a

    def rn2(self, n):
        return 0


# ------------------------------------------------------------
# run_effects: the driver
# ------------------------------------------------------------


def test_run_effects_applies_the_batch_before_the_producer_resumes():
    """The point of the protocol: the producer reads the APPLIED world
    after the yield (the death-reactive loop's contract)."""
    w = _world([_mon("goblin", hp=20, max_hp=20)])
    goblin = w.actors["goblin_0"]
    seen = []

    def producer():
        yield [
            DamageEvent(
                target="goblin_0",
                amount=5,
                damage_type=DamageType.MELEE,
                source="orc_0",
            )
        ]
        seen.append(goblin.hp)
        yield [MessageEvent("after the hit")]
        seen.append(goblin.hp)
        return 42

    result, events = rules.run_effects(w, producer(), SeqRng())
    assert result == 42
    assert seen == [15, 15]
    assert goblin.hp == 15
    assert [e.text for e in events if isinstance(e, MessageEvent)] == ["after the hit"]
    # the applied DamageEvent is in the returned stream
    assert any(isinstance(e, DamageEvent) for e in events)


def test_run_effects_sends_the_applied_events_back():
    """``gen.send(applied)`` carries the CONCRETE events the batch was
    replaced by: the producer sees the DamageEvent / DeathEvent, not
    the bare intent."""
    w = _world([_mon("goblin", hp=3, max_hp=3)])
    got = []

    def producer():
        applied = yield [
            DamageEvent(
                target="goblin_0",
                amount=5,
                damage_type=DamageType.MELEE,
                source="orc_0",
            )
        ]
        got.append(applied)
        return 0

    result, events = rules.run_effects(w, producer(), SeqRng())
    assert result == 0
    assert not w.actors["goblin_0"].alive
    assert len(got) == 1
    assert any(e.__class__.__name__ == "DeathEvent" for e in got[0])
    assert "dies" in " ".join(e.text for e in got[0] if isinstance(e, MessageEvent))


def test_run_effects_returns_the_value_of_a_producer_that_never_yields():
    """The early-exit heads (a helpless attacker, a bad target) return
    before the first yield -- the driver must still hand the value
    back."""
    w = _world([_mon("goblin")])

    def producer():
        if True:
            return 7  # a bare return: StopIteration.value == 7
        yield []  # pragma: no cover -- makes this a generator

    result, events = rules.run_effects(w, producer(), SeqRng())
    assert result == 7
    assert events == []


def test_run_effects_closes_the_generator_when_the_producer_raises():
    w = _world([_mon("goblin")])

    def producer():
        yield [MessageEvent("before")]
        raise ValueError("boom")

    gen = producer()
    with pytest.raises(ValueError):
        rules.run_effects(w, gen, SeqRng())
    assert gen.gi_frame is None  # closed by the finally


def test_run_effects_preserves_yield_order():
    w = _world([_mon("goblin")])

    def producer():
        yield [MessageEvent("one"), MessageEvent("two")]
        yield [MessageEvent("three")]
        return None

    _result, events = rules.run_effects(w, producer(), SeqRng())
    assert [e.text for e in events] == ["one", "two", "three"]


# ------------------------------------------------------------
# The new intent appliers (the process_events choke point)
# ------------------------------------------------------------


def test_status_reveal_clears_mundetected():
    w = _world([_mon("goblin")])
    goblin = w.actors["goblin_0"]
    goblin.mundetected = True
    out = rules.process_events(
        w, [StatusEvent(target="goblin_0", effect="reveal")], SeqRng()
    )
    assert out == []  # the intent produces no output event
    assert goblin.mundetected is False


def test_monster_stone_event_kills_and_places_a_statue():
    """The moved monstone body: the target dies, a statue lands on its
    square, and the applier returns [] (the forced kill's events stay
    dropped, exactly as the direct monstone call did)."""
    w = _world([_mon("goblin", pos=(7, 4))])
    goblin = w.actors["goblin_0"]
    out = rules.process_events(w, [MonsterStoneEvent(target="goblin_0")], _StatRng())
    assert out == []
    assert not goblin.alive
    statues = [it for it in w.items.values() if it.otyp == int(ObjType.STATUE)]
    assert len(statues) == 1
    assert statues[0].pos == (7, 4)


def test_displace_event_swaps_the_two_actors():
    w = _world([_mon("goblin", pos=(7, 4)), _mon("orc", pos=(8, 4))])
    goblin = w.actors["goblin_0"]
    orc = w.actors["orc_0"]
    out = rules.process_events(
        w, [DisplaceEvent(actor="orc_0", other="goblin_0")], SeqRng()
    )
    assert out == []
    assert orc.pos == (7, 4)
    assert goblin.pos == (8, 4)


def test_erode_armor_event_routes_to_the_worn_choke_point():
    """A bare monster has no worn armour: the applier is the worn.py
    ``erode_armor`` and it no-ops (no draw -- the SeqRng is empty)."""
    w = _world([_mon("orc")])
    out = rules.process_events(w, [ErodeArmorEvent(target="orc_0", kind=0)], SeqRng())
    assert out == []


def test_wield_event_writes_the_slot_and_the_check_state():
    w = _world([_mon("orc")])
    orc = w.actors["orc_0"]
    club = Item(
        id="w_club",
        otype=ObjectType.WEAPON,
        name="club",
        otyp=int(ObjType.CLUB),
        oclass=int(ObjClass.WEAPON),
        quan=1,
        carrier="orc_0",
    )
    orc.inventory.append(club)
    orc.weapon_check = 3
    out = rules.process_events(
        w, [WieldEvent(target="orc_0", item_id="w_club", weapon_check=1)], SeqRng()
    )
    assert out == []
    assert club.owornmask & W_WEP
    assert orc.weapon_check == 1


def test_wield_event_with_no_item_only_stores_the_check_state():
    w = _world([_mon("orc")])
    orc = w.actors["orc_0"]
    orc.weapon_check = 3
    out = rules.process_events(
        w, [WieldEvent(target="orc_0", item_id=None, weapon_check=1)], SeqRng()
    )
    assert out == []
    assert orc.weapon_check == 1


# ------------------------------------------------------------
# PLAN-TRAP-PURE.md: the trap-chain intents and their appliers
# ------------------------------------------------------------


def _trap_world(trap_type=TrapType.PIT, trap_id="trap_0"):
    w = _world([_mon("goblin")])
    w.traps[trap_id] = Trap(id=trap_id, trap_type=trap_type, pos=(7, 4))
    return w


def test_trap_triggered_event_writes_the_flag_and_passes_through():
    """``TrapTriggeredEvent`` is an INTENT now: the applier writes
    ``Trap.triggered`` (the old ``trap.triggered = True`` inline) and
    the event stays in the stream (the trigger's record)."""
    w = _trap_world()
    trap = w.traps["trap_0"]
    out = rules.process_events(w, [TrapTriggeredEvent("trap_0", "goblin_0")], SeqRng())
    assert trap.triggered
    assert out == [TrapTriggeredEvent("trap_0", "goblin_0")]


def test_trap_seen_event_writes_the_seen_flag_and_passes_through():
    w = _trap_world()
    trap = w.traps["trap_0"]
    out = rules.process_events(w, [TrapSeenEvent("trap_0")], SeqRng())
    assert trap.seen
    assert out == [TrapSeenEvent("trap_0")]


def test_trap_destroyed_event_removes_the_trap():
    """C's deltrap: the magical-trap blast deletes its trap (the old
    ``delfloortrap`` call)."""
    w = _trap_world(TrapType.ANTI_MAGIC)
    out = rules.process_events(w, [TrapDestroyedEvent("trap_0")], SeqRng())
    assert out == []
    assert "trap_0" not in w.traps


def test_trap_change_event_downgrades_the_trap_type():
    """C 3788's ``trap->ttyp = PIT`` -- the metallivorous spiked-pit munch."""
    w = _trap_world(TrapType.SPIKED_PIT)
    out = rules.process_events(w, [TrapChangeEvent("trap_0", TrapType.PIT)], SeqRng())
    assert out == []
    assert w.traps["trap_0"].trap_type == TrapType.PIT


def test_trap_knowledge_event_runs_both_writers():
    """C 3819-3820: the triggering actor's ``mon_learns_traps`` and the
    watcher walk (``mons_see_trap``).  The goblin is on the trap's square,
    the watcher (a kobold) sees it from the clear all-floor map."""
    w = _trap_world(TrapType.PIT)
    watcher = _mon("kobold", pos=(5, 4))
    watcher.id = "kobold_0"
    watcher.mtrapseen = 0
    w.actors["kobold_0"] = watcher
    goblin = w.actors["goblin_0"]
    goblin.pos = (7, 4)
    from core.vision import vision_recalc

    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    out = rules.process_events(w, [TrapKnowledgeEvent("trap_0", "goblin_0")], SeqRng())
    assert out == []
    bit = 1 << (1 - 1)  # TRAP_TTYPS[PIT] == 1
    assert goblin.mtrapseen == bit
    assert watcher.mtrapseen == bit


def test_burn_armor_event_routes_to_the_worn_choke_point():
    """A bare monster wears nothing: ``worn.burnarmor`` spends its 5-way
    slot pick (1 = the torso tier) and finds no piece, so the applier is a
    no-op with no event."""
    w = _world([_mon("orc")])
    out = rules.process_events(w, [BurnArmorEvent(target="orc_0")], SeqRng(1))
    assert out == []


def test_meating_event_sets_the_counter():
    w = _world([_mon("orc")])
    out = rules.process_events(w, [MeatingEvent("orc_0", 5)], SeqRng())
    assert out == []
    assert w.actors["orc_0"].meating == 5


def test_status_stuck_intent_can_suppress_the_setter_message():
    """The trap effects speak their own flavour line: the pit's
    ``StatusEvent(..., message=False)`` must NOT print the web's
    "is stuck in a web!" line (C's message=FALSE on the trapeffect arm)."""
    w = _world([_mon("goblin")])
    goblin = w.actors["goblin_0"]
    quiet = rules.process_events(
        w, [StatusEvent("goblin_0", "stuck", 10, message=False)], SeqRng()
    )
    assert goblin.stuck == 10
    assert not any(isinstance(e, MessageEvent) for e in quiet)
    loud = rules.process_events(w, [StatusEvent("goblin_0", "stuck", 10)], SeqRng())
    assert any("stuck in a web" in e.text for e in loud if isinstance(e, MessageEvent))


def test_run_effects_drives_a_trap_producer_before_the_resume():
    """The trap-chain contract: the producer sees the APPLIED trap flag
    when it resumes (the driver pumped the batch through the appliers)."""
    w = _trap_world()
    trap = w.traps["trap_0"]
    seen = []

    def producer():
        yield [TrapTriggeredEvent("trap_0", "goblin_0")]
        seen.append(trap.triggered)
        return None

    result, events = rules.run_effects(w, producer(), SeqRng())
    assert result is None
    assert seen == [True]
    assert trap.triggered
    assert events == [TrapTriggeredEvent("trap_0", "goblin_0")]
