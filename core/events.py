"""Events: the side effects a turn produces, returned as plain data.

The simulation never prints or broadcasts -- it returns a list of
Events.  The UI (or a test) consumes them.  This is what replaces the
old MessageRouter / world.broadcast machinery: same decoupling, but the
flow is visible in one return value and trivially assertable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .types import DamageType, ZapEffect


class Event:
    """Marker base class so consumers can type-check with isinstance."""


# The effect-yielding producer protocol (PLAN-MHITM-PURE.md): a
# producer that must REACT to its own effects (core.mhitm's mattackm /
# mdisplacem) is a generator that yields a batch of intent events
# (an ``Effect``) and gets the APPLIED events sent back; it reads the
# world after the send and never writes it.  ``core.rules.run_effects``
# is the driver that pumps a batch through ``process_events`` (the
# choke points) before resuming the producer.  The producer's return
# value (``StopIteration.value``) is its result bits.
Effect = List[Event]


@dataclass(frozen=True)
class MessageEvent(Event):
    """A line for the message log / player-facing text."""

    text: str


@dataclass(frozen=True)
class DamageEvent(Event):
    target: str
    amount: int
    damage_type: DamageType
    source: str  # actor id, "trap:trap_0", "zap:fire", "poison", ...


@dataclass(frozen=True)
class DeathEvent(Event):
    target: str
    by: str


@dataclass(frozen=True)
class StatusEvent(Event):
    target: str
    effect: str  # "sleep" | "stuck" | "poison" | "confusion" | "teleport"
    # | "wake" | "unstick" | "reveal"
    duration: int = 0


@dataclass(frozen=True)
class MonsterStoneEvent(Event):
    """Intent: the target monster is turned to stone (C: monstone,
    mon.c 3291-3378) -- its pack splits into the statue, the statue or
    a rock is placed and the monster is killed.  Applied by
    ``core.rules.apply_monstone`` through ``process_events``; the
    applier returns [] so the message stream stays what it was when the
    forced kill's events were dropped (the mhitm stoning heads)."""

    target: str


@dataclass(frozen=True)
class ErodeArmorEvent(Event):
    """Intent: one of the target's worn armour pieces erodes (C:
    erode_armor, uhitm.c).  ``kind`` is the ERODE_* code (ERODE_RUST /
    ERODE_CORRODE / ERODE_ROT).  Applied by
    ``core.rules.apply_erode_armor``."""

    target: str
    kind: int


@dataclass(frozen=True)
class DisplaceEvent(Event):
    """Intent: the displacement swap (C: mhitm.c 246-257) -- the two
    actors exchange squares.  Applied by ``core.rules.apply_displace``."""

    actor: str
    other: str


@dataclass(frozen=True)
class WieldEvent(Event):
    """Intent: a monster wields (or gives up on) a weapon -- the
    mutation half of C's mon_wield_item (weapon.c 801-934).  The
    DECISION is pure (``core.mthrowu.decide_wield``); this event
    carries its result: the item to wield (``item_id`` None for none)
    and the ``weapon_check`` state to store.  Applied by
    ``core.rules.apply_wield``."""

    target: str
    item_id: Optional[str]
    weapon_check: int


@dataclass(frozen=True)
class CooldownEvent(Event):
    """Intent: a monster's special-ability cooldown is set (C: breamm's
    ``mspec_used = 8 + rn2(18)``, mthrowu.c 1131-1134 -- the sleep-breath
    arm adds its ``rnd(20)``).  ``turns`` is the new counter value of
    ``Monster.mspec_used``; applied by ``core.rules.apply_cooldown``.
    The counter is stepped down once per round by the step's mon_regen
    tick (step.py), never here."""

    target: str
    turns: int


@dataclass(frozen=True)
class DiscoveryEvent(Event):
    """An object-identity discovery intent (C: the makeknown() /
    observe_object() calls of learnring in src/do_wear.c).

    The ring / item side (core.rings) only DECIDES what is discovered and
    emits this intent; the mutation is applied by the core choke point
    ``core.rules.apply_discovery`` through ``process_events`` -- exactly
    the DamageEvent / StatusEvent pattern.  This is what keeps the
    ``Item.dknown`` / ``Item.known`` and the per-game ``oc_name_known`` /
    ``oc_encountered`` mutations out of the ring module and in the core.

    Fields (what changes):
    - ``otyp``: the Object type -- the C objects[otyp] row whose
      oc_name_known / oc_encountered are updated;
    - ``item_id``: the specific Item to mark seen (Item.dknown);
    - ``mark_known``: set the type's oc_name_known (C: makeknown);
    - ``mark_encountered``: mark the type / item encountered (C:
      observe_object -- the item is dknown);
    - ``reveal_spe``: reveal the enchantment (Item.known) for a charged
      ring whose type is now known.
    """

    otyp: int
    item_id: Optional[str] = None
    mark_known: bool = False
    mark_encountered: bool = False
    reveal_spe: bool = False


@dataclass(frozen=True)
class TrapTriggeredEvent(Event):
    trap_id: str
    actor_id: str


@dataclass(frozen=True)
class TrapSeenEvent(Event):
    trap_id: str


@dataclass(frozen=True)
class ZapEvent(Event):
    """A beam was fired (wand zap or spell cast -- the shared engine
    emits it; the effect is the registry key, C: the zap type)."""

    caster: str
    effect: ZapEffect
    target: Optional[str]


@dataclass(frozen=True)
class LevelChangeEvent(Event):
    """The hero changed dungeon level (C: the goto_level transition).

    ``lev`` is the level now occupied (C: u.uz after the transition);
    ``first_visit`` is True when the level was generated for this
    entry (C: the mklev() vs getlev() branch of goto_level).
    """

    lev: int
    first_visit: bool


@dataclass(frozen=True)
class GameOverEvent(Event):
    victory: bool
    reason: str
