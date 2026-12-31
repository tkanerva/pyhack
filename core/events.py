"""Events: the side effects a turn produces, returned as plain data.

The simulation never prints or broadcasts -- it returns a list of
Events.  The UI (or a test) consumes them.  This is what replaces the
old MessageRouter / world.broadcast machinery: same decoupling, but the
flow is visible in one return value and trivially assertable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

from .types import DamageType, TimerFunc, TimerKind, TrapType, ZapEffect, Pos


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
    # the intent's message flag: an effect that has already spoken its own
    # flavour line (the pit: "A pit hits you for N damage!") asks the
    # applier NOT to print the status setter's own line (C's message=FALSE
    # on the trapeffect arms).  The concrete StatusEvent the setter emits
    # carries the default -- the flag rides the INTENT only.
    message: bool = True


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
class DrainLifeEvent(Event):
    """Intent: the life-drain attack (C: mhitm_ad_drli, uhitm.c
    2444-2518) -- the target loses hit points AND monster level / max
    hit points.  ``damage`` is the drained amount (C's ``mhm->damage``,
    the ``d(2, 6)`` roll).  Applied by ``core.rules.apply_drain_life``
    (the max-hp reduction floored at ``m_lev + 1``, the ``m_lev``
    decrement, and the level-0 outright kill)."""

    target: str
    damage: int
    source: str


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
      ring whose type is now known;
    - ``mark_bknown`` / ``mark_rknown`` / ``mark_cknown``: the rest of
      C's fully_identify_obj (invent.c 2631-2642, Wave 119) -- BUC
      known, the erosion-proof state known, and set_cknown_lknown
      (the container contents / box lock state).
    """

    otyp: int
    item_id: Optional[str] = None
    mark_known: bool = False
    mark_encountered: bool = False
    reveal_spe: bool = False
    mark_bknown: bool = False
    mark_rknown: bool = False
    mark_cknown: bool = False


@dataclass(frozen=True)
class TrapTriggeredEvent(Event):
    """Intent: the trap went off.  Applied by ``core.rules.apply_trap_triggered``
    (the ``Trap.triggered`` flag write); passed through (the event is the
    record of the trigger, and the port's one-shot flag is what makes the
    old double-damage regression impossible to reintroduce)."""

    trap_id: str
    actor_id: str


@dataclass(frozen=True)
class TrapSeenEvent(Event):
    """Intent: the actor knows the trap at the square (C: ``tseen``).
    Applied by ``core.rules.apply_trap_seen`` (the ``Trap.seen`` flag
    write); passed through."""

    trap_id: str


@dataclass(frozen=True)
class TrapDestroyedEvent(Event):
    """Intent: the trap is removed from the level (C: ``deltrap`` -- the
    magical-trap blast's ``delfloortrap``).  Applied by
    ``core.rules.apply_trap_destroyed``; returns [] (the trap's removal is
    not itself an event)."""

    trap_id: str


@dataclass(frozen=True)
class TrapChangeEvent(Event):
    """Intent: the trap's type changes (C: ``trap->ttyp = PIT`` -- the
    metallivorous spiked-pit munch, mintrap 3784-3790).  Applied by
    ``core.rules.apply_trap_change``."""

    trap_id: str
    trap_type: TrapType


@dataclass(frozen=True)
class TrapKnowledgeEvent(Event):
    """Intent: the trap's type is LEARNED (C 3819-3820 -- the triggering
    actor's ``mon_learns_traps`` and every watching monster via
    ``mons_see_trap``).  Applied by ``core.rules.apply_trap_knowledge``;
    returns [] (the writers speak nothing)."""

    trap_id: str
    actor_id: str


@dataclass(frozen=True)
class BurnArmorEvent(Event):
    """Intent: one of the target's worn armour pieces is hit by fire (C:
    ``burnarmor``, trap.c 88-160 -- the fire trap's tail).  Applied by
    ``core.rules.apply_burn_armor`` -> ``worn.burnarmor``."""

    target: str


@dataclass(frozen=True)
class MeatingEvent(Event):
    """Intent: the actor's ``Monster.meating`` counter is set (C: the
    metallivorous spiked-pit munch's ``mtmp->meating = 5``, mintrap
    3789).  Applied by ``core.rules.apply_meating``."""

    target: str
    turns: int


@dataclass(frozen=True)
class ZapEvent(Event):
    """A beam was fired (wand zap or spell cast -- the shared engine
    emits it; the effect is the registry key, C: the zap type)."""

    caster: str
    effect: ZapEffect
    target: Optional[str]


@dataclass(frozen=True)
class PolymorphEvent(Event):
    """Intent: the target monster is polymorphed (C: bhitm's
    WAN_POLYMORPH arm -- the demo's name-only stub, no PerMonst swap).
    ``new_name`` is the new ``Monster.name``.  Applied by
    ``core.rules.apply_polymorph``."""

    target: str
    new_name: str


@dataclass(frozen=True)
class CancelItemsEvent(Event):
    """Intent: every charged item in the target's pack is cancelled
    (C: the anti-magic trap / potion-of-cancellation zeroing).
    Applied by ``core.rules.apply_cancel_items`` -> ``items.cancel_items``."""

    target: str


@dataclass(frozen=True)
class CancelMonstEvent(Event):
    """Intent: cancel a monster or the hero (C: cancel_monst, zap.c
    3163-3229 -- the resist lottery, the self-cancel head, the
    Upolyd / mcan arms).  Producer: ``core.zap._zap_cancellation``
    (C's bhitm WAN_CANCELLATION / SPE_CANCELLATION call sites pass
    ``youattack=TRUE, allow_cancel_kill=TRUE, self_cancel=FALSE``).
    Applied by ``core.rules.apply_cancel_monst`` -> ``items.cancel_monst``
    (the resist draw rides ``rng``, the ``apply_teleport`` precedent)."""

    target: str
    oclass: int = 11  # ObjClass.WAND (the module does not import objects_defs)
    youattack: bool = True
    allow_cancel_kill: bool = True
    self_cancel: bool = False
    rng: Any = None


@dataclass(frozen=True)
class UnturnDeadEvent(Event):
    """Intent: revive the carried corpses / eggs of a monster or the
    hero (C: unturn_dead, zap.c 1169-1236 -- the carried corpse / egg
    revival of the WAN_UNDEAD_TURNING / SPE_TURN_UNDEAD arm).
    Producer: ``core.zap.bhitm``'s undead-turning arm (C 243-262) and
    ``core.zap.zapyourself``'s arm (C 2917-2921, the unturn_you head).
    Applied by ``core.rules.apply_unturn_dead`` ->
    ``core.revive.unturn_dead`` (the walk is stateful -- the corpses
    go away -- so it rides the choke point like
    ``apply_cancel_monst``).  ``you`` selects the hero's pack (C's
    ``is_u``); ``by_hero`` is C's ``!svc.context.mon_moving`` (the
    shop-charge gate of revive)."""

    target: str
    you: bool = False
    by_hero: bool = True
    # the revival's rng (C's global rn2: the bag-of-holding / enexto
    # draws inside revive); None when the producer has no rng to
    # thread (the revival then draws nothing).
    rng: Any = None


@dataclass(frozen=True)
class TeleportEvent(Event):
    """Intent: the target is teleported to a random floor tile (C:
    bhitm's WAN_TELEPORTATION -> u_teleport_mon).  Applied by
    ``core.rules.apply_teleport`` -> ``rules.teleport_to_floor`` (the
    same writer the "teleport" status arm uses -- the move happens
    EXACTLY ONCE; the pre-producer ``_zap_teleport`` returned
    ``teleport_to_floor``'s list and ``process_events`` applied its
    StatusEvent a SECOND time, the double-teleport this intent ends).
    ``rng`` rides the intent: the move draws the destination."""

    target: str
    rng: Any = None


@dataclass(frozen=True)
class SeenResEvent(Event):
    """Intent: the seen-resistance bookkeeping (C: monstseesu /
    monstunseesu, mondata.c 1556-1582 -- every live monster that can
    see the hero LEARNS (``learn``) or FORGETS the hero's resistance to
    ``mask``).  Applied by ``core.rules.apply_seen_res``."""

    mask: int
    learn: bool


@dataclass(frozen=True)
class UnwornEvent(Event):
    """Intent: an item stops being worn (C: setnotworn -- zhitu's
    disintegration arms clear shield / suit / cloak / shirt, C 4479-4506).
    Applied by ``core.rules.apply_unworn`` -> ``worn.setnotworn``."""

    target: str
    item_id: str


@dataclass(frozen=True)
class SecretDoorEvent(Event):
    """Intent: the secret door at ``pos`` becomes a real, closed door
    (C: zap_over_floor 5412-5423 -> cvt_sdoor_to_door).  Applied by
    ``core.rules.apply_secret_door`` (the tile write +
    ``vision.recalc_block_point``)."""

    pos: tuple


@dataclass(frozen=True)
class DoorDestroyEvent(Event):
    """Intent: the closed door at ``pos`` faces the beam (C:
    zap_over_floor 5426-5501 -> destroy_door's destruction table).
    ``damgtype`` is the port DamageType the caller resolved (the
    breath-disintegration split happens at the producer).  Applied by
    ``core.rules.apply_door_destroy``."""

    pos: tuple
    damgtype: DamageType


@dataclass(frozen=True)
class EdogEvent(Event):
    """Intent: one write to the pet extra (C: the ``struct edog`` half
    of ``dog_hunger``, dogmove.c 368 / 374 -- ``edog->hungrytime`` /
    ``edog->mhpmax_penalty``; the other edog writers stay list-returning
    helpers: the ``dog_eat`` clock bookkeeping rides the item-movement
    channel).  Applied by ``core.rules.apply_edog`` through
    ``process_events``; returns [] (the writer speaks nothing --
    ``dog_hunger`` yields its own "confused from hunger." line).

    ``field`` names the ``core.types.Edog`` attribute (``"hungrytime"``
    or ``"mhpmax_penalty"``) and ``value`` the new value; the applier
    asserts the pet extra exists (C's ``edog`` parameter cannot be NULL).
    """

    target: str
    field: str
    value: int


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


@dataclass(frozen=True)
class TimerEvent(Event):
    """A timer expired (timeout.c 2221-2241).

    The queue phase returns this as data; the callback bodies belong to
    PLAN-STATE phases A/C and are deliberately not applied here.
    """

    tid: int
    when: int
    kind: TimerKind
    func: TimerFunc
    arg: Optional[str] = None
    pos: Optional[Pos] = None
    lev: int = 1
