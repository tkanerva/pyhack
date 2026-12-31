"""Pure rules: dice, hit chances, resistances, and the single
state-mutation choke points (apply_damage, heal, status setters).

Everything here takes an explicit `rng` (a random.Random instance, or
anything with randint/choice) so tests can be fully deterministic.
There is no `import random` anywhere in the core -- the world never
depends on the global RNG.
"""

from __future__ import annotations

from typing import Any, Dict, Generator, List, Optional, Tuple

from . import o_init
from .events import (
    BurnArmorEvent,
    CancelItemsEvent,
    CancelMonstEvent,
    CooldownEvent,
    DamageEvent,
    DeathEvent,
    DisplaceEvent,
    DiscoveryEvent,
    DoorDestroyEvent,
    DrainLifeEvent,
    EdogEvent,
    ErodeArmorEvent,
    Event,
    MeatingEvent,
    MessageEvent,
    MonsterStoneEvent,
    PolymorphEvent,
    SecretDoorEvent,
    SeenResEvent,
    StatusEvent,
    TeleportEvent,
    TrapChangeEvent,
    TrapDestroyedEvent,
    TrapKnowledgeEvent,
    TrapSeenEvent,
    TrapTriggeredEvent,
    UnturnDeadEvent,
    UnwornEvent,
    WieldEvent,
)
from .hacklib import (
    is_asleep,
    is_blind,
    is_confused,
    is_fainted,
    is_hallucinating,
    is_poisoned,
    is_stuck,
    is_stunned,
    is_stoned,
)
from .objects import FIRST_OBJECT
from .types import (
    DamageType,
    Direction,
    HungerState,
    Item,
    Monster,
    Pos,
    World,
    you,
)


def is_polymorphed(mon: Monster) -> bool:
    """C: Upolyd -- the hero is NOT in human form (the computed read,
    PLAN-POLYMORPH.md decision 1; core.polymorph's canonical copy).
    Local re-implementation: core.polymorph imports this module, so a
    top-level import would cycle (the grant_kill_xp precedent).  The
    read is the FORM ROW's identity (`mdata`, C's `gy.youmonst.data`
    -- the same shape as core.polymorph's copy; a hand-built fixture
    hero carries mdata but leaves mnum at -1).  The PM_HUMAN row is
    imported lazily (the value is monst_data's anchor, verified
    there)."""
    if not mon.is_hero:
        return False
    from .monst import MONS, PM_HUMAN

    return mon.mdata is not MONS[PM_HUMAN]


ORTHOGONAL: List[Pos] = [(0, 1), (0, -1), (1, 0), (-1, 0)]


def level_difficulty(world: World) -> int:
    """The current level's difficulty (C: dungeon.c#level_difficulty,
    2037-2095; the port lives in core.dungeon.level_difficulty).

    Every depth-sensitive rule reads depth through this helper
    (rndmonst_adj, mkclass, mkgold, the object genesis), so the day the
    dungeon grows a real topology -- branches, the Amulet's adjustment,
    the build-up on the way back up (PLAN-SPLEV.md) -- one edit moves
    them all.  The topology-bearing worlds (core.dungeon.init_dungeons
    ran) read the C formula through core.dungeon (depth(&u.uz) + the
    builds_up adjustment, 2053-2054); the pre-topology worlds keep the
    linear answer (world.lev -- dnum 0, depth_start 1, the demo shape).
    """
    if world.dungeons:
        from .dungeon import level_difficulty as _topo_difficulty

        return _topo_difficulty(world)
    return world.lev


def manhattan(a: Pos, b: Pos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ------------------------------------------------------------
# Dice
# ------------------------------------------------------------


def roll(rng, die: int, times: int = 1) -> int:
    """Roll `times` dice of `die` sides (1..die) and sum them."""
    if times == 1:
        return rng.randint(1, die)
    return sum(rng.randint(1, die) for _ in range(times))


def hit_chance(attacker: Monster, defender: Monster) -> int:
    """d20 hit chance: 20 - defender AC (same formula as the old demo).
    Can be <= 0 (always miss) or > 20 (always hit) -- kept as-is."""
    return 20 - defender.ac


def melee_attack(rng, attacker: Monster, defender: Monster) -> int:
    """Returns damage dealt, or 0 on a miss."""
    if rng.randint(1, 20) <= hit_chance(attacker, defender):
        return roll(rng, attacker.damage)
    return 0


# ------------------------------------------------------------
# Resistances (data-driven by monster flags; the old code scattered
# these across per-class resists() methods in three files)
# ------------------------------------------------------------


# C: mondata.c 128-197 (Resists_Elem) -- the damage-type -> property /
# mresists-bit map for the two halves of the port.  The port's
# DamageType has no MELEE counterpart in C's table (plain physical
# damage is resisted by nobody), and DEATH is C's DISINT_RES column
# for the monster half -- C's zhitm maps ZT_DEATH to resists_disint
# (zap.c 4346-4358, the disintegration branch), and the death RAY's
# undead / demon / golem "unaffected" set is the mdata-is-None
# fallback's job (the zap.py docstring's recorded mapping).
_MON_RESISTS: Dict[DamageType, str] = {
    DamageType.FIRE: "resists_fire",
    DamageType.COLD: "resists_cold",
    DamageType.SLEEP: "resists_sleep",
    DamageType.DEATH: "resists_disint",
    DamageType.LIGHTNING: "resists_elec",
    DamageType.POISON: "resists_poison",
    DamageType.ACID: "resists_acid",
    DamageType.MAGIC_MISSILE: "resists_magm",
}

# C: Resists_Elem's propindx switch -- the hero's half reads the same
# properties through core.props.has_property (the worn / intrinsics
# machinery; the extrinsic half of C 171-195).
_HERO_PROPS: Dict[DamageType, int] = {
    DamageType.FIRE: 1,  # FIRE_RES
    DamageType.COLD: 2,  # COLD_RES
    DamageType.SLEEP: 3,  # SLEEP_RES
    DamageType.DEATH: 4,  # DISINT_RES
    DamageType.LIGHTNING: 5,  # SHOCK_RES
    DamageType.POISON: 6,  # POISON_RES
    DamageType.ACID: 7,  # ACID_RES
    DamageType.MAGIC_MISSILE: 12,  # ANTIMAGIC (C: Resists_Elem -> resists_magm)
}


def resists(
    monster: Monster, dmg_type: DamageType, world: Optional[World] = None
) -> bool:
    """C: Resists_Elem / resists_* (mondata.c 128-244) at the port's
    choke point.  An actor that carries its table row (mdata) reads the
    typed mondata queries over mons[].mresists (PLAN-BREATH.md
    decision 9: the real resistance -- a fire elemental resists fire
    because it IS one); the HERO reads props.has_property (the
    computed-never-cached worn / intrinsics mechanism), which needs
    `world` -- the choke points that can hit the hero pass it.

    The four flat booleans (is_undead / is_demon / is_golem /
    is_nonliving) are the `mdata is None` fallback for the flat-stat
    demo monsters -- nothing in production sets them, and the demo
    kinds all carry mresists == 0, so nothing observable moves.

    Named skips: C's worn-gear / artifact arms of Resists_Elem on the
    MONSTER side (no artifact defends(); phase D's
    update_mon_extrinsics fills the masks).  The masks themselves
    (Monster.mintrinsics / mextrinsics, PLAN-EQUIPMENT phase A2) are
    read through mon_resistancebits.
    """
    if monster.mdata is not None:
        if monster.is_hero:
            from .objects_defs import Prop
            from .props import has_property

            idx = _HERO_PROPS.get(dmg_type)
            if idx is None or world is None:
                return False
            return has_property(world, monster, Prop(idx))
        from . import mondata

        name = _MON_RESISTS.get(dmg_type)
        if name is None:
            return False
        return bool(getattr(mondata, name)(monster))
    if monster.is_undead:
        return dmg_type in (
            DamageType.COLD,
            DamageType.LIGHTNING,
            DamageType.MAGIC_MISSILE,
            DamageType.POISON,
            DamageType.DEATH,
        )
    if monster.is_demon:
        return dmg_type in (DamageType.FIRE, DamageType.DEATH, DamageType.SLEEP)
    if monster.is_golem:
        return dmg_type in (DamageType.SLEEP, DamageType.DEATH, DamageType.ACID)
    if monster.is_nonliving:
        return dmg_type == DamageType.POISON
    return False


# ------------------------------------------------------------
# State mutation choke points
# ------------------------------------------------------------


def apply_damage(
    world: World,
    target_id: str,
    amount: int,
    dmg_type: DamageType,
    source: str,
    message: bool = True,
    rng=None,
) -> List[Event]:
    """The ONLY way an actor loses hit points.

    Returns events.  Callers may pass message=False and emit their own
    flavour text (e.g. "A pit hits you for 3 damage!") -- the mutation
    still happens here and only here.

    ``rng`` (the kill-XP hook, PLAN-EXPERIENCE.md decision 3): when a
    NON-HERO monster dies to the hero (``source == world.hero.id``) the
    kill XP is granted here (C: the ``mkill`` kill path, mon.c).  The
    only draw that can result is the level-up Pw on the FIRST (L1 -> L2)
    level-up, so the hero-kill call sites (``process_events``, the melee
    path, the zaps, the fireball) thread their rng in; the non-hero
    sources (traps, poison, starvation) pass None -- the hook is inert
    for them.
    """
    target = world.actors[target_id]
    if not target.alive or amount <= 0:
        return []
    if resists(target, dmg_type, world):
        if message:
            text = (
                "You resist the damage!"
                if target.is_hero
                else f"{target.name} resists {dmg_type.name.lower()}!"
            )
            return [MessageEvent(text)]
        return []
    target.hp = max(0, target.hp - amount)
    events: List[Event] = [
        DamageEvent(
            target=target_id, amount=amount, damage_type=dmg_type, source=source
        )
    ]
    if message:
        if target.is_hero:
            events.append(MessageEvent(f"⚠️ You take {amount} damage!"))
        else:
            events.append(MessageEvent(f"{target.name} takes {amount} damage!"))
    if target.hp <= 0:
        # The polymorph death arm (PLAN-POLYMORPH.md decision 6): a
        # POLYMORPHED hero whose form dies REHUMANIZES at 1 hp instead
        # of dying (C: mhitu.c's mh < 1 arm reaches rehumanize() only
        # through lifesaving or Polymorph_control -- without either,
        # mh <= 0 IS death; the port picks survivability for the demo,
        # the recorded divergence).  The first form-death survives;
        # the human form's death arm below is unchanged.
        if target.is_hero and is_polymorphed(target):
            from .polymorph import _mark_rehumanized, rehumanize

            target.alive = True
            # C's death bookkeeping rides the rehumanize: the killer
            # event (the source, C's done(DIED) killer) then the line.
            events.append(DeathEvent(target=target_id, by=source))
            events.append(MessageEvent("You die..."))
            events.append(
                MessageEvent("Your old form was not healthy enough to survive.")
            )
            events += rehumanize(world, target_id)
            # the flag is set AFTER the rehumanize on purpose: polyman
            # clears `rehumanized` at its head (a fresh form change),
            # so a mark placed before the call is wiped by the very
            # transformation that announces it -- the round-end gate
            # (mhitu's per-attack loop) would never see it.
            _mark_rehumanized(target)
            # the decision-6 floor: the port has no u.mh to die in, so
            # the first form-death rehumanizes at 1 hp (C's
            # lifesaved-after-done(DIED) state).
            target.hp = 1
            return events
        target.alive = False
        # C: mon.c 3139-3141 (mondead's head) -- the per-species kill
        # counter (C's svm.mvitals[mndx].died) increments for EVERY
        # monster death, whatever killed it, capped at 255 (the cap is
        # C's ``if (died < 255)`` guard).  The port's counter lives on
        # World.mon_state (core.mondata.MonState).  Pure bookkeeping:
        # no events, no draws.  (Wave 271: the reader is the Healer
        # anatomy bonus, uhitm.c 949-952.)
        if not target.is_hero and target.mdata is not None:
            from .monst import monsndx

            mndx = monsndx(target.mdata)
            if world.mon_state.mvitals[mndx].died < 255:
                world.mon_state.mvitals[mndx].died += 1
        if not target.is_hero and target.wormno:
            # C: mon.c 2791-2792 (m_detach) -- a dead long worm's tail
            # chain is freed and its wormno cleared (Wave 201, core.worm).
            # Local import: worm imports display/vision only at module
            # level, but the cycle guard here is the house rule.
            from .worm import wormgone

            wormgone(world, target)
        events.append(DeathEvent(target=target_id, by=source))
        events.append(
            MessageEvent(
                "💀 You are dead!" if target.is_hero else f"☠️ {target.name} dies!"
            )
        )
        # the kill-XP hook (C: the mkill kill path, mon.c): a hero-caused
        # kill of a non-hero monster grants XP (melee, wand and spell
        # alike -- the source is the caster id, PLAN-EXPERIENCE.md
        # decision 4).  The import is local on purpose: experience
        # imports worn, which imports this module, so a top-level import
        # would cycle.
        if not target.is_hero and source == world.hero.id:
            from .experience import grant_kill_xp

            events += grant_kill_xp(world, target, rng)
        # the death hook (C: mondied -> corpse_chance, mon.c
        # 3184-3268): a monster with an AT_BOOM attack (the gas spore)
        # explodes on death, whatever killed it.  Local import for the
        # same cycle reason (scrolls imports this module).  The hook is
        # an effect-yielding producer (PLAN-EXPLODE-PURE.md) and is
        # DRIVEN here (the entry point applies): a spore killed by
        # ANOTHER monster's blast explodes through the same driver --
        # the pre-wave list-on-list ``events +=`` would have leaked a
        # list into the stream the moment ``explode_monster`` became a
        # generator.
        if not target.is_hero:
            from .scrolls import monster_death_effects

            _value, hook_events = run_effects(
                world, monster_death_effects(world, target, rng), rng
            )
            events += hook_events
    return events


def heal(
    world: World, target_id: str, amount: int, message: bool = True, nxtra: int = 0
) -> List[Event]:
    """The ONLY way an actor regains hit points (the mirror of
    apply_damage).  ``message=False`` heals silently -- the per-turn
    regen_hp tick (core.rules.regen_hp) uses it, matching C's silent
    regen_hp() botl update.

    ``nxtra`` is C's healup nxtra (potion.c 1427-1458): a heal that
    overflows the current maximum permanently RAISES it by nxtra and
    sets hp to the new maximum -- the "drink a healing potion at full
    health" mechanic -- never capping at the old maximum.  With the
    default nxtra=0 the overflow is discarded (a plain cap, the shape
    rings / spells / the port's own tests pin).  The port tracks no
    uhppeak, so only the maximum moves on overflow."""
    target = world.actors[target_id]
    before = target.hp
    target.hp += amount
    if target.hp > target.max_hp:
        target.max_hp += nxtra
        target.hp = target.max_hp
    if target.hp == before:
        if message:
            text = (
                "You feel healthy."
                if target.is_hero
                else f"{target.name} is already healthy."
            )
            return [MessageEvent(text)]
        return []
    healed = target.hp - before
    if message:
        text = (
            "You feel better."
            if target.is_hero
            else f"{target.name} recovers {healed} HP."
        )
        return [MessageEvent(text)]
    return []


# ------------------------------------------------------------
# Statuses
# ------------------------------------------------------------


def healup(
    world: World,
    target_id: str,
    nhp: int,
    nxtra: int = 0,
    curesick: bool = False,
    cureblind: bool = False,
) -> List[Event]:
    """C: healup (potion.c 1427-1458) -- the potion / spell heal tail.

    C's shape: ``u.uhp += nhp`` with the overflow arm raising
    ``uhpmax`` by ``nxtra`` (the port's ``heal`` reproduces it exactly
    -- the maximum grows, never caps); then the ``cureblind`` half
    (C's ``u.ucreamed = 0`` + ``make_blinded(0L, TRUE)`` +
    ``make_deaf(0L, TRUE)``) and the ``curesick`` half (C's
    ``make_vomiting(0L, TRUE)`` + ``make_sick(0L, 0, TRUE, SICK_ALL)``).
    The port's ``ucreamed`` has no field (the named skip below); the
    deaf / sick / vomiting clears ride the phase-A make_* family."""
    events: List[Event] = []
    events += heal(world, target_id, nhp, message=False, nxtra=nxtra)
    if cureblind:
        # SKIP: potion.c 1447 — needs prop-system — healup's ``u.ucreamed = 0`` (no creamed state)
        events += apply_blind(world, target_id, 0)
        events += make_deaf(world, target_id, 0)
    if curesick:
        events += make_vomiting(world, target_id, 0)
        events += make_sick(world, target_id, 0)
    return events


def put_to_sleep(
    world: World, target_id: str, duration: int, message: bool = True
) -> List[Event]:
    t = world.actors[target_id]
    t.sleeping = max(t.sleeping, duration)
    events: List[Event] = [StatusEvent(target_id, "sleep", duration)]
    if message:
        events.append(
            MessageEvent(
                "🛌 You feel very sleepy!"
                if t.is_hero
                else f"😴 {t.name} falls asleep!"
            )
        )
    return events


def apply_stuck(
    world: World, target_id: str, duration: int, message: bool = True
) -> List[Event]:
    t = world.actors[target_id]
    t.stuck = max(t.stuck, duration)
    events: List[Event] = [StatusEvent(target_id, "stuck", duration)]
    if message:
        events.append(
            MessageEvent(
                "🕸️ You are stuck in a web!"
                if t.is_hero
                else f"🕸️ {t.name} is stuck in a web!"
            )
        )
    return events


def apply_poison(world: World, target_id: str, duration: int) -> List[Event]:
    t = world.actors[target_id]
    t.poisoned = max(t.poisoned, duration)
    events: List[Event] = [StatusEvent(target_id, "poison", duration)]
    events.append(
        MessageEvent(
            "☣️ You have been poisoned!"
            if t.is_hero
            else f"☣️ {t.name} has been poisoned!"
        )
    )
    return events


def apply_confusion(
    world: World, target_id: str, duration: int, talk: bool = True
) -> List[Event]:
    """Confuse the target (C: make_confused, potion.c 89-104 -- the
    HConfusion timeout).  C's set_itimeout semantics: a duration > 0
    ADDS (C's callers pass ``HConfusion + rnd(...)``, so the port's
    max() over the passed absolute duration reproduces the sum), and a
    duration <= 0 CLEARS.  C's talk line only rides the CLEARING arm
    (xtime == 0 with a live old counter: "You feel less confused
    now."); a new or refreshed confusion is SILENT in C, so a duration
    > 0 emits the StatusEvent intent alone.  ``talk`` is C's guard
    (phase A): the peffects' confusion / booze arms pass FALSE, the
    wake-family callers pass the default.
    SKIP: potion.c 93-94 — needs unaware — make_confused's Unaware gate (no Unaware state), the same as apply_stun's.
    """
    t = world.actors[target_id]
    old = t.confused
    if duration <= 0:
        # C: set_itimeout(&HConfusion, 0) -- the clear
        t.confused = 0
        events: List[Event] = []
        if old > 0 and talk:
            events.append(
                MessageEvent(
                    "You feel less confused now."
                    if t.is_hero
                    else f"{t.name} feels less confused now."
                )
            )
        return events
    t.confused = max(old, duration)
    return [StatusEvent(target_id, "confusion", duration)]


def apply_stun(
    world: World, target_id: str, duration: int, talk: bool = True
) -> List[Event]:
    """Stun the target (C: make_stunned, potion.c 106-131, the HStun
    timeout).  The C `talk` half is the caller's message (C prints its
    own "You stagger..." line through stagger(), and the port's line
    rides the StatusEvent's replacement here); ``talk`` is C's guard
    (phase A -- the Unaware gate stands in for it).
    SKIP: potion.c 111-112 — needs unaware — make_stunned's Unaware gate (no Unaware state).
    """
    t = world.actors[target_id]
    t.stunned = max(t.stunned, duration)
    events: List[Event] = [StatusEvent(target_id, "stun", duration)]
    if duration > 0 and talk:
        events.append(
            MessageEvent("You stagger..." if t.is_hero else f"{t.name} staggers...")
        )
    return events


def apply_stoned(
    world: World,
    target_id: str,
    duration: int,
    killer_name: Optional[str] = None,
) -> List[Event]:
    """Start or stop petrification (C: make_stoned, potion.c 222-240).

    C's order: ``set_itimeout(&Stoned, xtime)``; on a 0<->nonzero flip
    the status line prints (the port's ``killer_name`` IS C's ``msg``
    argument -- ``do_stone_u`` passes 0 today, so the flip is silent,
    the same as C's live call sites); and the delayed-killer
    bookkeeping (C's ``delayed_killer(STONED, killedby, killername)`` /
    ``dealloc_killer``) rides the port's death record instead: the killer
    name is read back by the expiry death in ``tick_actor`` (C's
    timeout.c 671-685 done_timeout(STONING) arm) and stored here, so
    ``do_stone_u``'s ``kname`` needs a home between the two.
    """
    t = world.actors[target_id]
    # C: set_itimeout(&Stoned, xtime) -- a 0 xtime CLEARS the counter (the
    # make_stoned(0L) cure, the same shape as apply_blind); a positive one SETS it.
    t.stoned = duration if duration > 0 else 0
    if killer_name is not None:
        t.stoned_killer = killer_name
    # the killer name rides the intent's ``message`` field (a str
    # where the flag is a bool -- the carrier the router reads back);
    # C's pline(msg) on the XOR flip prints C's ``msg`` ARGUMENT (C
    # 3937 passes 0 -- the flip is silent), which the port's carrier
    # does not duplicate (documented divergence)
    intent = StatusEvent(target_id, "stone", duration)
    if killer_name is not None:
        object.__setattr__(intent, "message", killer_name)  # type: ignore
    return [intent]


def apply_blind(
    world: World, target_id: str, duration: int, talk: bool = True
) -> List[Event]:
    """Blind the target (C: make_blinded, potion.c 260-331 -- the
    HBlinded timeout).  ``talk`` is C's guard: the clearing / setting
    flip lines print only when talk is set (phase A's peffects arm
    passes ``!Blind``).  C's own vision-toggle half (the Eyes of the
    Overworld probe, the toggle_blindness call) is the port's named
    skip -- the port has no vision recalculation to toggle."""
    t = world.actors[target_id]
    old = t.blind
    # C: set_itimeout(&HBlinded, xtime) -- a 0 xtime CLEARS the
    # counter (the make_blinded(0L, TRUE) cure), a positive one SETS
    # it; the port's max() would never clear.
    t.blind = duration if duration > 0 else 0
    events: List[Event] = [StatusEvent(target_id, "blind", duration)]
    if talk and duration > 0 and not old:
        # C 300-306: the losing-sight line (only on the flip)
        events.append(
            MessageEvent(
                "A cloud of darkness falls upon you."
                if t.is_hero
                else f"{t.name} is blinded!"
            )
        )
    elif talk and duration <= 0 and old:
        # C 277-283: the regaining-sight line (only on the flip)
        events.append(
            MessageEvent(
                "You can see again." if t.is_hero else f"{t.name} can see again."
            )
        )
    return events


def apply_hallucination(
    world: World, target_id: str, duration: int, talk: bool = True
) -> List[Event]:
    """Hallucinate the target (C: make_hallucinated, potion.c 368-438
    -- the HHallucination timeout).  ``talk`` is C's guard: the
    "Everything looks SO boring now." / "Oh wow!  Everything looks so
    cosmic!" line prints only when talk is set (phase A).  C's
    changed-flag vision recalculation (see_monsters / see_objects /
    see_traps / update_inventory) is the port's named skip -- the
    renderer repaints the whole frame."""
    t = world.actors[target_id]
    t.hallucinating = max(t.hallucinating, duration)
    events: List[Event] = [StatusEvent(target_id, "hallucination", duration)]
    if talk:
        events.append(
            MessageEvent(
                "🌀 You feel hallucinations!"
                if t.is_hero
                else f"🌀 {t.name} is hallucinating!"
            )
        )
    return events


def make_sick(
    world: World,
    target_id: str,
    xtime: int,
    talk: bool = True,
    sick_type: int = 0,
    rng=None,
) -> List[Event]:
    """C: make_sick (potion.c 136-192) -- the sickness timeout writer.

    C's ladder: a positive xtime sets the counter (the SICK_RES
    resistance gate returns early); a 0 xtime clears the type bit and
    either halves the counter (partly cured) or zeroes it (fully
    cured).  The delayed-killer bookkeeping (find_delayed_killer /
    delayed_killer / dealloc_killer) is the port's named skip (no
    delayed-killer machinery).  C 179-180's ``if (Sick)
    exercise(A_CON, FALSE)`` rides the STILL-SICK arm only: a cure
    leaves Sick at 0 and draws nothing, which is why ``rng`` stays
    optional for the cure callers (healup / the holy water arm).
    ``sick_type`` is C's u.usick_type bit mask (SICK_FOO / SICK_VOM /
    SICK_ALL); the port keeps it as a plain int on the Monster."""
    t = world.actors[target_id]
    from .props import has_property
    from .objects_defs import Prop

    if has_property(world, t, Prop.SICK_RES) and xtime > 0:
        return []  # C: Sick_resistance gate
    old = t.sick
    events: List[Event] = []
    if xtime > 0:
        if not old:
            if talk:
                events.append(
                    MessageEvent(
                        "You feel deathly sick."
                        if t.is_hero
                        else f"{t.name} feels deathly sick."
                    )
                )
        elif talk:
            events.append(
                MessageEvent(
                    f"You feel {'much' if xtime <= old // 2 else 'even'} worse."
                    if t.is_hero
                    else f"{t.name} feels worse."
                )
            )
        t.sick = xtime
    elif old:
        t.sick = 0
        if talk:
            events.append(
                MessageEvent(
                    "You feel cured.  What a relief!"
                    if t.is_hero
                    else f"{t.name} feels cured."
                )
            )
    if t.sick:
        # C 179-180: ``if (Sick) exercise(A_CON, FALSE);`` -- C runs the
        # exercise only while the hero is still sick, so the cure arm
        # above spends no draw.
        from .attrib import A_CON, exercise

        assert rng is not None, "make_sick's still-sick arm needs an rng"
        events += exercise(world, A_CON, False, rng)
    return events


def make_slimed(world: World, target_id: str, xtime: int, msg: str = "") -> List[Event]:
    """C: make_slimed (potion.c 194-218) -- the slime timeout writer.

    C's order: set_itimeout(&Slimed, xtime); on the 0<->nonzero flip
    the status line prints (C's ``msg`` argument); the delayed-killer
    dealloc + the green-slime disguise reset are the port's named
    skips (no delayed killer, no M_AP_MONSTER disguise state)."""
    t = world.actors[target_id]
    old = t.slimed
    t.slimed = xtime
    events: List[Event] = []
    if (xtime != 0) != (old != 0) and msg:
        events.append(MessageEvent(msg))
    return events


def make_vomiting(
    world: World, target_id: str, xtime: int, talk: bool = True
) -> List[Event]:
    """C: make_vomiting (potion.c 242-255) -- the vomiting timeout
    writer.  C's talk line only rides the CLEARING arm (xtime == 0
    with a live old counter: "You feel much less nauseated now.")."""
    t = world.actors[target_id]
    old = t.vomiting
    t.vomiting = xtime
    events: List[Event] = []
    if talk and not xtime and old:
        events.append(
            MessageEvent(
                "You feel much less nauseated now."
                if t.is_hero
                else f"{t.name} feels less nauseated."
            )
        )
    return events


def make_deaf(
    world: World, target_id: str, xtime: int, talk: bool = True
) -> List[Event]:
    """C: make_deaf (potion.c 442-457) -- the deafness timeout writer.

    C's order: set_itimeout(&HDeaf, xtime); on the 0<->nonzero flip
    the status line prints ("You are unable to hear anything." / "You
    can hear again.").  The Unaware gate (C 447-448) is the port's
    named skip (no Unaware state)."""
    t = world.actors[target_id]
    old = t.deaf
    t.deaf = xtime
    events: List[Event] = []
    if (xtime != 0) != (old != 0) and talk:
        if old and not xtime:
            events.append(
                MessageEvent(
                    "You can hear again." if t.is_hero else f"{t.name} can hear again."
                )
            )
        else:
            events.append(
                MessageEvent(
                    "You are unable to hear anything."
                    if t.is_hero
                    else f"{t.name} is unable to hear anything."
                )
            )
    return events


def make_glib(world: World, target_id: str, xtime: int) -> List[Event]:
    """C: make_glib (potion.c 460-468) -- the slippery-fingers timeout
    writer.  C's only observable is the disp.botl flag (the status
    line redraw); the port's renderer repaints every frame, so the
    write is silent."""
    t = world.actors[target_id]
    t.glib = xtime
    return []


def teleport_to_floor(world: World, target_id: str, rng) -> List[Event]:
    """The teleport applier: C's tele() for the hero and u_teleport_mon
    for a monster.

    The hero's random teleport is teleport.scrolltele -> safe_teleds
    (teleport.c 848-915 / 716-770); a monster's is u_teleport_mon
    (teleport.c 2261-2292, the rloc walk).  The two used to be the
    port's one "pick a random floor tile" stand-in (Wave 204 re-grounds
    them to C)."""
    from . import teleport as _teleport  # local import: cycle

    t = world.actors[target_id]
    if t.is_hero:
        return _teleport.tele(world, rng)
    ok, events = _teleport.u_teleport_mon(world, t, True, rng)
    if not ok and not events:
        return [MessageEvent("Nothing happens.")]
    return events


def tick_actor(world: World, actor_id: str, rng) -> List[Event]:
    """Per-turn status upkeep: every active status ticks down by one
    turn, and poison deals 1 damage per turn (NetHack simplification:
    poison does 1d4 every 4 rounds).

    Status reads go through the core.hacklib query functions (no raw
    `m.confused > 0` style checks); the decrements below are the only
    place a status counter is reduced.
    """
    a = world.actors[actor_id]
    if not a.alive:
        return []
    events: List[Event] = []
    if is_asleep(a):
        a.sleeping -= 1
        if a.is_hero:
            events.append(MessageEvent("💤 You are asleep."))
    if is_fainted(a):
        you(a).fainted -= 1
        if you(a).fainted == 0:
            # C: the faint's nomovemsg ("You regain consciousness.")
            # + unfaint()'s uhs fixup (the HDeaf cure is dropped --
            # no deafness in the port, PLAN-HUNGER.md decision 2)
            if a.is_hero:
                events.append(MessageEvent("You regain consciousness."))
            if int(you(a).uhs) > int(HungerState.FAINTING):
                you(a).uhs = HungerState.FAINTING
    if is_stuck(a):
        a.stuck -= 1
    if is_stunned(a):
        a.stunned -= 1
    if is_stoned(a):
        events += _tick_stoned(world, a, rng)
    if is_confused(a):
        a.confused -= 1
    if is_blind(a):
        a.blind -= 1
    if is_hallucinating(a):
        a.hallucinating -= 1
    # C: nh_timeout's countdown of the phase-A status family (the
    # timeout.c loop's `case HConfusion / HStun / HBlinded / ...`
    # decrements; the port keeps one decrement per field, the same
    # shape as the counters above).  The sick / slimed / deaf / glib /
    # vomiting counters have no expiry death in the port (C's done_
    # timeout arms need the delayed-killer machinery PLAN-ITEMS phase
    # A's named skips carry) -- they just run down.
    if a.sick:
        a.sick -= 1
    if a.slimed:
        a.slimed -= 1
    if a.deaf:
        a.deaf -= 1
    if a.glib:
        a.glib -= 1
    if a.vomiting:
        a.vomiting -= 1
    # C: mon_regen's flee timeout (mon.c 1205-1206): the mfleetim
    # counter runs down every monster turn; hitting 0 clears mflee.
    # The untimed scare-monster flee (mfleetim == 0) is NOT ticked --
    # C ends it through m_move's regain-courage arm instead (C
    # monmove.c 758-760, the combat wave's).
    if a.mfleetim:
        a.mfleetim -= 1
        if a.mfleetim == 0:
            a.mflee = 0
    if is_poisoned(a):
        a.poisoned -= 1
        events += apply_damage(
            world, actor_id, 1, DamageType.POISON, "poison", message=False
        )
        events.append(
            MessageEvent(
                "☣️ You feel poisoned." if a.is_hero else f"☣️ {a.name} is poisoned."
            )
        )
    return events


def _tick_stoned(world: World, a: Monster, rng) -> List[Event]:
    """The per-turn petrification upkeep (C: stoned_dialogue, timeout.c
    128-185, + the nh_timeout expiry arm 671-685), hero-only (the port
    has no monster Stoned state).

    C's order: the petrification dialogue ladder (``stoned_texts``
    indexed by ``5 - (Stoned & TIMEOUT)``, the limbs -> extremities
    substitution for a limbless form), the per-level switch (case 5
    clears Fast + cancels a positive multi; case 4 cancels one; case 3
    occupies the hero with ``nomul(-3)`` -- "getting stoned" /
    "You can move again."), then the ``exercise(A_DEX, FALSE)`` abuse
    draw.  When the counter runs out the hero DIES (C's done_timeout
    arm: the delayed killer's name when there is one, else
    "killed by petrification").

    Divergences (documented, not bugs): the port has no HFast state
    (case 5's ``HFast = 0`` is inert) and no Wounded_legs (case 3's
    heal_legs(2) arm is inert); the dialogue lines are C's verbatim
    (no urgent_pline urgency flag in the port).
    """
    from .attrib import A_DEX, exercise  # local import: cycle guard
    from .hack import nomul, nomul_zero
    from .monst import MONS, PM_NAMES
    from .occupation import stop_occupation

    i = a.stoned
    texts = (
        "You are slowing down.",
        "Your limbs are stiffening.",
        "Your limbs have turned to stone.",
        "You have turned to stone.",
        "You are a statue.",
    )
    events: List[Event] = []
    if 0 < i <= len(texts):
        line = texts[len(texts) - i]
        pd = a.mdata
        if "limbs" in line and pd is not None and MONS[PM_NAMES.index("lizard")] is pd:
            # C 145-146: the strstri/strsubst -- the port has no
            # generic nolimbs() yet; the subset's limbless row that
            # carries the "limbs" texts is the lizard (C's own
            # poly_when_stoned form)
            line = line.replace("limbs", "extremities")
        events.append(MessageEvent(line))
    if i == 5:
        # C 150-154: HFast = 0 (no Fast state in the port) + the
        # positive-multi cancel
        if world.multi > 0:
            events += nomul_zero(world)
    elif i == 4:
        # C 155-162: stop_occupation (the port's occupation stop)
        # + the positive-multi cancel
        events += stop_occupation(world)
        if world.multi > 0:
            events += nomul_zero(world)
    elif i == 3:
        # C 163-171: nomul(-3) + the reason + the nomovemsg
        events += stop_occupation(world)
        events += nomul(world, -3)
        world.multi_reason = "getting stoned"
        world.nomovemsg = "You can move again."
    elif i == 2:
        # C 172-180: the HDeaf tail is inert (no deaf state); the port
        # has no Vomiting / Slimed states to stop
        pass
    else:
        # C 184: exercise(A_DEX, FALSE) -- one abuse draw per stoned
        # turn (the timeout loop calls stoned_dialogue every turn while
        # Stoned & TIMEOUT)
        events += exercise(world, A_DEX, False, rng)
    a.stoned -= 1
    if a.stoned <= 0:
        # C 671-685: the Stoned timeout hits 0 -- done_timeout(STONING)
        # with the delayed killer's name, else petrification
        a.alive = False
        killer = a.stoned_killer or "killed by petrification"
        events.append(DeathEvent(target=a.id, by=killer))
        events.append(MessageEvent("💀 You are dead!"))
    return events


def regen_hp(world: World, rng) -> List[Event]:
    """C: regen_hp() (src/allmain.c 631-686) -- the hero's per-turn
    hit-point regeneration, called from the moveloop's "maybe heal"
    block (288-296) once per turn while the hero is hurt.

    The caller's gate is ``u.uhp < u.uhpmax`` (291) and the argument is
    ``mvl_wtcap``, the encumbrance level sampled after the monster phase
    (``near_capacity()``, 221) -- the port reads ``near_capacity(hero)``
    here.  The non-polymorphed branch (the port has no Upolyd):

        encumbrance_ok = (wtcap < MOD_ENCUMBER || !u.umoved);
        if (u.uhp < u.uhpmax && (encumbrance_ok || U_CAN_REGEN())) {
            heal = (u.ulevel + (int) ACURR(A_CON)) > rn2(100);
            if (U_CAN_REGEN())
                heal += 1;
            if (Sleepy && u.usleep)
                heal++;
            ...
            u.uhp += heal;
            if (u.uhp > u.uhpmax)
                u.uhp = u.uhpmax;
        }

    with ``U_CAN_REGEN()`` = ``Regeneration || (Sleepy && u.usleep)``
    (628).  Three facts fall out of that shape: the ``rn2(100)`` is
    drawn on EVERY hurt turn of an unencumbered hero (the roll is not
    the ring's); a worn ring of regeneration (the property) adds a
    GUARANTEED +1 to the same roll, so the ring heals 1 or 2 hp a
    turn, never 0; and a heavily burdened hero who MOVED this turn
    does not regenerate unless the property is there.

    The port reads:
    - ``ACURR(A_CON)`` -- ``current_ability(hero, "con")`` (the base
      plus a worn CON ring's spe);
    - ``Regeneration`` -- ``has_property(world, hero,
      Prop.REGENERATION)`` (intrinsic or worn ring);
    - ``Sleepy`` -- the SLEEPY property (the amulet of restful sleep)
      and ``u.usleep`` -- the port's ``Monster.sleeping`` counter;
    - ``u.umoved`` -- ``World.hero_moved`` (set by a successful hero
      move in step._do_move, cleared by step() after this tick).

    Silent: C sets only ``disp.botl`` (there is no botl here), so the
    heal rides the ``heal`` choke point with ``message=False``.

    C's ``reached_full`` tail (679 / 684-685) is live: a heal that
    fills the hero's hp to the maximum calls ``interrupt_multi``
    (allmain.c 1018-1026) with the "You are in full health." line.
    """
    hero = world.hero
    if not hero.alive or hero.hp >= hero.max_hp:
        return []
    # local imports: the property / capacity queries read no cycle
    from .invent import MOD_ENCUMBER, near_capacity
    from .objects import Prop
    from .props import has_property

    # C 628: U_CAN_REGEN() = Regeneration || (Sleepy && u.usleep)
    sleepy_asleep = has_property(world, hero, Prop.SLEEPY) and is_asleep(hero)
    can_regen = has_property(world, hero, Prop.REGENERATION) or sleepy_asleep
    # C 636: encumbrance_ok = (wtcap < MOD_ENCUMBER || !u.umoved)
    encumbrance_ok = near_capacity(hero) < MOD_ENCUMBER or not world.hero_moved
    if not (encumbrance_ok or can_regen):
        return []
    # C 666: heal = (u.ulevel + ACURR(A_CON)) > rn2(100) -- the die is
    # 0-based (rn2), so the port draws randint(0, 99)
    roll = rng.randint(0, 99)
    heal_amount = 1 if you(hero).ulevel + current_ability(hero, "con") > roll else 0
    if can_regen:
        heal_amount += 1  # C 668-669
    if sleepy_asleep:
        heal_amount += 1  # C 670-671: Sleepy && u.usleep
    if not heal_amount:
        return []
    events = heal(world, hero.id, heal_amount, message=False)
    # C 679 / 684-685: reached_full = (u.uhp == u.uhpmax) after the
    # clamped heal, then the interrupt_multi line.
    if hero.hp == hero.max_hp:
        events += interrupt_multi(world, "You are in full health.")
    return events


def interrupt_multi(world: World, msg: Optional[str] = None) -> List[Event]:
    """C: ``interrupt_multi(const char *msg)`` (allmain.c 1018-1026) --
    stop the hero's voluntary multi-turn action and say why.

    C's gate is ``gm.multi > 0 && !svc.context.travel &&
    !svc.context.run``: only a RUNNING (repeated-command) action is
    interrupted, never an immobile hero's negative counter.  The port
    has no run / travel state, so the gate is the ``multi > 0`` half
    and it stays C's shape: ``nomul(0)`` then the message."""
    from .hack import nomul

    if world.multi > 0:
        events = nomul(world, 0)
        if msg:
            events.append(MessageEvent(msg))
        return events
    return []


# ------------------------------------------------------------
# Abilities (C: ACURR -- the attrib.c acurr() port)
# ------------------------------------------------------------


def current_ability(mon: Monster, which: str, world: World | None = None) -> int:
    """The actor's current value of the ability ``which`` (C: ACURR).

    Thin string-keyed front door over ``core.attrib.acurr`` (the
    attrib.c port): the base (ustr / ucon / udex / uwis / uint / ucha)
    plus the worn ability rings' spe (the COMPUTED ABON) plus the
    temporary atemp adjustment, with C's special cases (gauntlets of
    power pin STR 125, a dunce cap pins Int / Wis 6, ...) and the
    3..25 / 3..125 clamps.

    Computed on every query and never cached (the core.worn.uac style):
    donning / doffing changes the worn mask (Item.owornmask) and the
    next query agrees, so no per-ability bonus is stored.  ``which`` is
    one of ``str`` / ``con`` / ``dex`` / ``wis`` / ``int`` / ``cha``.
    """
    from .attrib import ABILITY_INDEX, acurr

    key = which.lower()
    if key not in ABILITY_INDEX:
        raise ValueError(f"unknown ability: {which!r}")
    return acurr(mon, ABILITY_INDEX[key], world)


def find_target_in_line(
    world: World, start: Pos, direction: Direction, max_range: int = 7
):
    """Walk a straight line from `start`.  Returns
    (first monster encountered, whether a wall was hit first)."""
    x, y = start
    dx, dy = direction.delta
    for _ in range(max_range):
        x += dx
        y += dy
        pos = (x, y)
        if not world.map.in_bounds(pos) or world.map.is_wall(pos):
            return None, True
        m = world.monster_at(pos)
        if m is not None:
            return m, False
    return None, False


# ------------------------------------------------------------
# Event processing (the pure-core side of the event-producing systems)
# ------------------------------------------------------------


def apply_discovery(world: World, e: DiscoveryEvent) -> List[Event]:
    """Apply a DiscoveryEvent (C: the makeknown() / observe_object() calls
    of learnring, src/do_wear.c) -- the single place object-identity
    knowledge changes.

    Mutates the per-game object table (``world.obj_tables``: oc_name_known
    via discover_object, oc_encountered via observe_object) and the item
    (Item.dknown when seen, Item.known when the enchantment is revealed).
    Idempotent: re-applying a discovery is a no-op (discover_object /
    observe_object already guard, and the item flags are set, not
    incremented).  Returns [] -- a discovery produces no further events
    (C's makeknown updates the inventory window; there is no pline).
    """
    if e.otyp >= FIRST_OBJECT and world.obj_tables is not None:
        if e.mark_known:
            o_init.discover_object(world.obj_tables, e.otyp, True, False)
        if e.mark_encountered:
            o_init.observe_object(world.obj_tables, e.otyp)
    if e.item_id:
        item = world.items.get(e.item_id)
        if item is not None:
            if e.mark_known or e.mark_encountered:
                item.dknown = True
            if e.reveal_spe:
                item.known = True
            if e.mark_bknown:
                item.bknown = True
            if e.mark_rknown:
                item.rknown = True
            if e.mark_cknown:
                from .invent import set_cknown_lknown  # local: invent reads this

                set_cknown_lknown(item)
    return []


def apply_monstone(world: World, target_id: str, rng) -> List[Event]:
    """C: monstone (mon.c 3291-3378) -- drop a statue or a rock and
    remove the monster.  The live subset, in C's order:

    - the ``vamp_stone`` head (3300-3301):
      SKIP: mon.c 3300-3301 — needs poly — the vamp_stone head (no vampirshifter in the port), and with it the ``mhp = 0`` + ``lifesaved_monster`` head (3307-3310: the port has no lifesaving state -- the callers reach monstone only on a monster that is about to die);
    - ``mtrapped = 0`` (3312 -- the port's ``stuck`` stand-in);
    - the statue-vs-rock gate (3314-3315): ``msize > MZ_TINY`` OR the
      ``rn2(2 + (geno & G_FREQ) > 2)`` lottery (the frequency draw is
      C's own); else a rock at the feet;
    - the inventory loop (3320-3338): every pack item goes through
      ``obj_resists`` (the invocation tools / Rider corpses resist with
      no lottery) + the BOULDER arm -- those and a flooreffects loss
      fall to the floor, the rest chain into the statue's contents
      (C's oldminvent walk; the ``end_burn`` arm is dead -- no lit
      objects in packs);
    - the corpstatflags (3342-3348: female / ``!is_neuter`` -> male,
      ``G_UNIQ`` -> historic) and the ``mkcorpstat`` (3349 -- C's
      ``has_mgivenname`` oname arm is dead, no user names);
    - ``stackobj`` (3361; the 3363-3366 invisible-glyph / newsym
      display is §5.1's no-op), ``mondead`` (3371 -- the port's
      ``apply_damage`` of the full hp, the ``_explmm`` forced-kill
      shape) and the ``wasinside`` tail (3369-3376: the hero is never
      swallowed, dead).

    This is the applier of ``MonsterStoneEvent`` (the choke-point home
    of the Wave-67 ``core.mhitm.monstone``; PLAN-MHITM-PURE.md phase
    1).  It returns [] -- the forced kill's apply_damage events were
    dropped when the stoning heads called monstone directly, so the
    message stream is unchanged."""
    from . import mkobj as mkobj_mod  # local import: mkobj imports invent
    from .drop import flooreffects
    from .invent import freeinv, stackobj
    from .mondata import is_neuter
    from .monst import G_FREQ, G_UNIQ, MZ_TINY
    from .objects import ObjType

    mdef = world.actors[target_id]
    x, y = mdef.pos
    lev = mdef.lev
    mdef.stuck = 0  # C 3312: mtrapped = 0 (the port's stand-in)
    # C 3314-3315: the statue-vs-rock gate
    pd = mdef.mdata
    make_statue = pd is not None and (
        int(pd.msize) > int(MZ_TINY)
        or not rng.randint(0, 2 + int((pd.geno & G_FREQ) > 2) - 1)
    )
    if make_statue:
        # C 3320-3338: the pack splits -- the resistant / boulder items
        # fall to the floor, the rest go into the statue.  The port's
        # freeinv leaves the item on the monster's square (C's
        # extract_from_minvent frees it; the C loop re-places or
        # re-chains it right away), so flooreffects' free-item
        # precondition holds.
        floor_items: List[Item] = []
        statue_items: List[Item] = []
        for obj in list(mdef.inventory):
            freeinv(world, mdef.id, obj)
            if obj.otyp == int(ObjType.BOULDER) or mkobj_mod.obj_resists(
                world, obj, 0, 0, rng
            ):
                if flooreffects(world, obj, x, y, "fall"):
                    continue  # C: the item went away (the registry is empty)
                floor_items.append(obj)
            else:
                statue_items.append(obj)
        # C 3342-3348: the corpstatflags
        flags = mkobj_mod.CORPSTAT_NONE
        if mdef.female:
            flags |= mkobj_mod.CORPSTAT_FEMALE
        elif pd is not None and not is_neuter(pd):
            flags |= mkobj_mod.CORPSTAT_MALE
        if pd is not None and pd.geno & G_UNIQ:
            # C: G_UNIQ -- the archeologist arm
            flags |= mkobj_mod.CORPSTAT_HISTORIC
        statue = mkobj_mod.mkcorpstat(
            world, rng, int(ObjType.STATUE), mon=mdef, ptr=pd, pos=(x, y), spe=flags
        )
        for obj in statue_items:
            mkobj_mod.add_to_container(world, statue, obj, rng)
        statue.owt = mkobj_mod.weight(world, statue)
        for obj in floor_items:
            mkobj_mod.place_object(world, obj, (x, y), lev, rng)
        otmp = statue
    else:
        # C 3359: the rock at the feet
        otmp = mkobj_mod.mksobj_at(
            world, rng, int(ObjType.ROCK), (x, y), lev, True, False
        )
    stackobj(world, otmp)
    # C 3363-3366: the invisible-glyph unmap + newsym -- §5.1 display
    # no-ops (the port has no per-tile glyph state)
    # C 3369-3376: engulfing_u / the wasinside tail -- dead (the hero
    # is never swallowed by a monster in the port)
    # C 3371: mondead -- the port's forced-kill shape (_explmm's)
    if mdef.alive:
        apply_damage(world, mdef.id, mdef.hp, DamageType.MELEE, mdef.id, message=False)
    return []


def apply_erode_armor(world: World, target_id: str, kind: int, rng) -> List[Event]:
    """Apply an ``ErodeArmorEvent``: one of the target's worn armour
    pieces erodes (C: erode_armor, uhitm.c) -- the worn.py choke point
    is the writer; this applier hands the event its actor."""
    from .worn import erode_armor  # local import: worn imports this module

    return erode_armor(world, world.actors[target_id], kind, rng)


def apply_drain_life(world: World, e: DrainLifeEvent, rng) -> List[Event]:
    """Apply a ``DrainLifeEvent`` (C: mhitm_ad_drli, uhitm.c 2444-2518):
    the target loses hit points (the ``apply_damage`` choke point) AND
    monster level / max hit points -- C's max-hp reduction floored at
    ``m_lev + 1``, the ``m_lev`` decrement, and the level-0 outright
    kill (``mhm->damage = mdef->mhp``).  The producer emits the
    "becomes weaker!" line; the death rides ``apply_damage``'s
    DeathEvent + the "dies" tail."""
    target = world.actors[e.target]
    events: List[Event] = []
    # C 2501-2508: the max-hp reduction, floored at m_lev + 1
    if target.max_hp - e.damage > target.m_lev:
        target.max_hp -= e.damage
    elif target.max_hp > target.m_lev:
        target.max_hp = target.m_lev + 1
    # C 2509-2512: the level drain (a level-0 defender dies outright)
    if target.m_lev == 0:
        events += apply_damage(
            world, e.target, target.hp, DamageType.MELEE, e.source, rng=rng
        )
    else:
        target.m_lev -= 1
        events += apply_damage(
            world, e.target, e.damage, DamageType.MELEE, e.source, rng=rng
        )
    return events


def apply_displace(world: World, e: DisplaceEvent) -> List[Event]:
    """Apply a ``DisplaceEvent`` (C: mhitm.c 246-257) -- the two actors
    exchange squares (the port's actor.pos assignments; the map query
    ``World.monster_at`` scans the actors, so the swap is visible at
    once).  No events of its own: the mdisplacem line is the producer's."""
    actor = world.actors[e.actor]
    other = world.actors[e.other]
    actor.pos, other.pos = other.pos, actor.pos
    return []


def apply_cooldown(world: World, e: CooldownEvent) -> List[Event]:
    """Apply a ``CooldownEvent`` -- set the actor's special-ability
    cooldown (C: breamm's ``mspec_used``, mthrowu.c 1131-1134).  The
    counter is stepped down by the step's mon_regen tick; a
    NOT-in-world target is ignored (no error -- the reader is the step
    loop's ``if mon.mspec_used: mon.mspec_used -= 1``)."""
    target = world.actors.get(e.target)
    if target is not None:
        target.mspec_used = e.turns
    return []


def apply_wield(world: World, e: WieldEvent) -> List[Event]:
    """Apply a ``WieldEvent`` -- the mutation half of C's mon_wield_item
    (weapon.c 801-934): the ``W_WEP`` slot write (``wield.setuwep``,
    the single writer) and the ``weapon_check`` state.  The decision is
    ``core.mthrowu.decide_wield`` (pure); the ``item_id`` resolves
    against the target's pack (the fixtures keep their items there, not
    in the world registry)."""
    target = world.actors[e.target]
    if e.item_id is not None:
        item = next((it for it in target.inventory if it.id == e.item_id), None)
        if item is not None:
            from . import wield  # local import: wield reads types only

            wield.setuwep(world, target, item)
    target.weapon_check = e.weapon_check
    return []


def _apply_status_event(world: World, e: StatusEvent, rng) -> List[Event]:
    """Route one produced StatusEvent to its status setter (the single
    place a status changes).  Returns the concrete events the setter
    emits (its own StatusEvent + message), which replace the intent.
    The intent's ``message`` flag rides to the setter (the trap effects
    speak their own flavour line -- C's message=FALSE)."""
    if e.effect == "sleep":
        return put_to_sleep(world, e.target, e.duration, message=e.message)
    if e.effect == "stuck":
        return apply_stuck(world, e.target, e.duration, message=e.message)
    if e.effect == "stun":
        return apply_stun(world, e.target, e.duration)
    if e.effect == "stone":
        # the delayed-killer name rides the intent's ``message`` field
        # (a str where the flag is a bool -- the applier reads it as C's
        # make_stoned ``msg`` / killername pair)
        name = e.message if isinstance(e.message, str) else None
        return apply_stoned(world, e.target, e.duration, killer_name=name)
    if e.effect == "poison":
        return apply_poison(world, e.target, e.duration)
    if e.effect == "confusion":
        return apply_confusion(world, e.target, e.duration)
    if e.effect == "blind":
        return apply_blind(world, e.target, e.duration)
    if e.effect == "hallucination":
        return apply_hallucination(world, e.target, e.duration)
    if e.effect == "teleport":
        return teleport_to_floor(world, e.target, rng)
    if e.effect == "wake":
        # The wake intent (C: wakeup(mon, FALSE) in dothrow.c 2021 and
        # its other sleep-clear callers): the sleep counter clears.
        # C 4359's via_attack anger arm (mon.c 4344-4371) lives at the
        # HERO-ACTION call sites (kick.ghitm, Wave 144 -- C's own
        # ghitm calls setmangry directly); the choke point stays the
        # sleep-clear half (the Wave-143 wake_nearto family).
        target = world.actors.get(e.target)
        if target is not None:
            target.sleeping = 0
        return []
    if e.effect == "unstick":
        # omon_adj's 1/10 un-freeze (C: mcanmove = 1, mfrozen = 0,
        # dothrow.c 1982-1984): the stuck counter clears
        target = world.actors.get(e.target)
        if target is not None:
            target.stuck = 0
        return []
    if e.effect == "reveal":
        # the mundetected clear (C: mhitm.c 327-351 / 748 / 208-212):
        # the hidden state lifts.
        # SKIP: mhitm.c 331-349 — needs vision — the "notice it" message ladder (the port has no per-square visibility gate at the choke point; C 330's newsym rides the display no-op)
        target = world.actors.get(e.target)
        if target is not None:
            target.mundetected = False
        return []
    return [e]  # unknown effect: pass through untouched


def apply_trap_triggered(world: World, e: TrapTriggeredEvent) -> List[Event]:
    """Apply a ``TrapTriggeredEvent``: the trap's one-shot ``triggered``
    flag (the port model's spent-trap bit -- the old trap effect's inline
    ``trap.triggered = True``).  Passed through: the event is the record
    of the trigger and nothing renders it."""
    trap = world.traps.get(e.trap_id)
    if trap is not None:
        trap.triggered = True
    return [e]


def apply_trap_seen(world: World, e: TrapSeenEvent) -> List[Event]:
    """Apply a ``TrapSeenEvent``: the ``Trap.seen`` flag write (C:
    ``tseen``).  Passed through (the display layer reads ``Trap.seen``)."""
    trap = world.traps.get(e.trap_id)
    if trap is not None:
        trap.seen = True
    return [e]


def apply_trap_destroyed(world: World, e: TrapDestroyedEvent) -> List[Event]:
    """Apply a ``TrapDestroyedEvent``: the trap leaves the level (C:
    ``deltrap`` / ``delfloortrap``).  Returns [] -- the removal is not
    itself an event."""
    world.traps.pop(e.trap_id, None)
    return []


def apply_trap_change(world: World, e: TrapChangeEvent) -> List[Event]:
    """Apply a ``TrapChangeEvent``: the trap's type is rewritten (C:
    ``trap->ttyp = PIT`` -- the metallivorous spiked-pit munch)."""
    trap = world.traps.get(e.trap_id)
    if trap is not None:
        trap.trap_type = e.trap_type
    return []


def apply_trap_knowledge(world: World, e: TrapKnowledgeEvent) -> List[Event]:
    """Apply a ``TrapKnowledgeEvent``: C 3819-3820's two writers -- the
    triggering actor learns the trap's type (``mon_learns_traps``) and
    every watching monster does too (``traps.mons_see_trap``).  Returns []
    (neither writer speaks)."""
    trap = world.traps.get(e.trap_id)
    actor = world.actors.get(e.actor_id)
    if trap is None or actor is None:
        return []
    from .mondata import mon_learns_traps  # local import: mondata reads no cycle
    from .traps import TRAP_TTYPS, mons_see_trap

    bit = TRAP_TTYPS.get(trap.trap_type)
    if bit is not None and actor.mdata is not None:
        # C 3819 runs for ANY actor -- the hero included (his mtrapseen is
        # inert: the port's hero trap knowledge is the Trap.seen bit)
        mon_learns_traps(actor, bit)
    mons_see_trap(world, trap)
    return []


def apply_burn_armor(world: World, e: BurnArmorEvent, rng) -> List[Event]:
    """Apply a ``BurnArmorEvent``: the fire trap's ``burnarmor`` (C:
    trap.c 88-160) -- the worn.py choke point is the writer."""
    from .worn import burnarmor  # local import: worn imports this module

    events, _hit = burnarmor(world, world.actors[e.target], rng)
    return events


def apply_meating(world: World, e: MeatingEvent) -> List[Event]:
    """Apply a ``MeatingEvent``: the actor's ``Monster.meating`` counter
    (C: ``mtmp->meating = 5``, mintrap 3789)."""
    target = world.actors.get(e.target)
    if target is not None:
        target.meating = e.turns
    return []


# ------------------------------------------------------------
# The zap-pure appliers (PLAN-ZAP-PURE.md): the beam engine's writers
# ------------------------------------------------------------


def apply_polymorph(world: World, e: PolymorphEvent) -> List[Event]:
    """Apply a ``PolymorphEvent``: the name-only polymorph stub (C:
    bhitm's WAN_POLYMORPH arm -- the demo's ``target.name`` write;
    the PerMonst swap lands with the polymorph wave).  The producer
    (``core.zap._zap_polymorph``) made the DECISION (the
    ``can_polymorph`` gate and the new name); the write is here."""
    target = world.actors.get(e.target)
    if target is not None:
        target.name = e.new_name
    return []


def apply_cancel_items(world: World, e: CancelItemsEvent) -> List[Event]:
    """Apply a ``CancelItemsEvent``: ``items.cancel_items`` (C:
    cancel_monst's charged-item zeroing).  The writer speaks its own
    line ("Your magical items are cancelled!"), which rides the stream."""
    from .items import cancel_items  # local import: items reads no cycle

    target = world.actors.get(e.target)
    if target is None:
        return []
    return cancel_items(world, target)


def apply_cancel_monst(world: World, e: CancelMonstEvent, rng) -> List[Event]:
    """Apply a ``CancelMonstEvent``: ``items.cancel_monst`` (C:
    cancel_monst, zap.c 3163-3229 -- the resist lottery, the
    self-cancel head, the clay-golem / Upolyd arms).  The resist draw
    rides ``e.rng`` when the producer threaded one (the
    ``apply_teleport`` precedent); the driver's ``rng`` is the
    fallback.  The applier OWNS the death ride: cancel_monst's
    DamageEvent batches ride ``apply_damage`` (the choke point, the
    kill-XP hook), so the clay-golem kill actually lands here."""
    from .items import cancel_monst  # local import: items reads no cycle

    target = world.actors.get(e.target)
    if target is None:
        return []
    _res, events = cancel_monst(
        world,
        target,
        e.oclass,
        e.youattack,
        e.allow_cancel_kill,
        e.self_cancel,
        e.rng if e.rng is not None else rng,
    )
    out: List[Event] = []
    for ev in events:
        if isinstance(ev, DamageEvent):
            out += apply_damage(
                world,
                ev.target,
                ev.amount,
                ev.damage_type,
                ev.source,
                rng=e.rng if e.rng is not None else rng,
            )
        else:
            out.append(ev)
    return out


def apply_unturn_dead(world: World, e: UnturnDeadEvent, rng=None) -> List[Event]:
    """Apply an ``UnturnDeadEvent``: ``revive.unturn_dead`` (C:
    unturn_dead, zap.c 1169-1236 -- the carried corpse / egg revival
    walk).  The walk is stateful (the revived corpses leave the pack),
    so it rides the choke point like ``apply_cancel_monst``; the
    revival itself makes no further events (revive's lines are
    MessageEvents the walk returns).  The revival's rng (the bag of
    holding / enexto draws) rides ``e.rng`` when the producer
    threaded one (the ``apply_cancel_monst`` precedent); the
    driver's ``rng`` is the fallback."""
    from .revive import unturn_dead  # local import: revive reads no cycle

    target = world.actors.get(e.target)
    if target is None:
        return []
    return unturn_dead(
        world, target, e.you, e.by_hero, e.rng if e.rng is not None else rng
    )


def apply_teleport(world: World, e: TeleportEvent, rng) -> List[Event]:
    """Apply a ``TeleportEvent``: ``teleport_to_floor`` (C:
    u_teleport_mon).  The move happens EXACTLY ONCE -- the intent
    REPLACES the old ``_zap_teleport``'s returned list, whose
    StatusEvent("teleport") ``process_events`` applied a second time
    (the pre-wave double-teleport).  The intent's own ``rng`` rides
    when the producer threaded one (the destination draw); the driver's
    ``rng`` is the fallback."""
    return teleport_to_floor(world, e.target, e.rng if e.rng is not None else rng)


def apply_seen_res(world: World, e: SeenResEvent) -> List[Event]:
    """Apply a ``SeenResEvent``: ``mondata.monstseesu`` /
    ``monstunseesu`` (mondata.c 1556-1582 -- every seeing monster
    learns / forgets the hero's resistance to ``mask``).  Returns []
    (neither writer speaks)."""
    from .mondata import monstseesu, monstunseesu

    if e.learn:
        monstseesu(world, e.mask)
    else:
        monstunseesu(world, e.mask)
    return []


def apply_unworn(world: World, e: UnwornEvent) -> List[Event]:
    """Apply an ``UnwornEvent``: ``worn.setnotworn`` (C: setnotworn --
    the disintegration arms clear the slot; the inventory-removal half
    stays the item-destruction wave's).  Returns [] (silent)."""
    from .worn import setnotworn

    target = world.actors.get(e.target)
    if target is None:
        return []
    item = next((it for it in target.inventory if it.id == e.item_id), None)
    if item is not None:
        setnotworn(target, item)
    return []


def apply_secret_door(world: World, e: SecretDoorEvent) -> List[Event]:
    """Apply a ``SecretDoorEvent``: ``mklev.cvt_sdoor_to_door`` (C:
    zap_over_floor 5412-5423) + ``vision.recalc_block_point``.  Returns
    [] -- the producer spoke the reveal line."""
    from .mklev import cvt_sdoor_to_door
    from .vision import recalc_block_point

    cvt_sdoor_to_door(world.map, e.pos)
    recalc_block_point(world, e.pos)
    return []


def apply_door_destroy(world: World, e: DoorDestroyEvent) -> List[Event]:
    """Apply a ``DoorDestroyEvent``: ``doors.destroy_door`` (C:
    zap_over_floor 5426-5501's destruction table).  The writer speaks
    the door's line ("The door is consumed in flames!" ...), which
    rides the stream."""
    from .doors import destroy_door

    return destroy_door(world, e.pos, e.damgtype)


def apply_edog(world: World, e: EdogEvent) -> List[Event]:
    """Apply an ``EdogEvent``: one write to the pet's hunger book (C:
    dogmove.c 368 / 374-375's ``edog->hungrytime`` /
    ``edog->mhpmax_penalty`` / ``mtmp->mhpmax`` writes of
    ``dog_hunger``).  The applier owns the only ``field`` names the
    hunger producer may move; C's ``dog_hunger`` takes its
    ``struct edog *`` as a parameter, so an edog write on a pet without
    the extra is C's NULL deref -- the port's guard is the assertion.
    ``Monster.max_hp`` lives on the monster (the edog debt is its
    shadow), so the halving's mhpmax write rides the same intent."""
    target = world.actors[e.target]
    if e.field == "max_hp":
        target.max_hp = e.value
        return []
    assert target.edog is not None, f"{e.target} has no edog extra (C: EDOG(mtmp))"
    assert e.field in (
        "hungrytime",
        "mhpmax_penalty",
    ), f"unknown edog field {e.field!r}"
    setattr(target.edog, e.field, e.value)
    return []


def process_events(world: World, events: List[Event], rng) -> List[Event]:
    """Run produced events through the state-mutation choke points.

    This is the "pure functional core" half of the event-producing
    systems (``mhitu`` and friends): they emit ``DamageEvent`` /
    ``StatusEvent`` *intents* without touching state, and this function
    applies them.  A ``DamageEvent`` goes through ``apply_damage`` (the
    only way an actor loses HP -- called with ``message=False`` because
    the producer already emitted the specific flavour line); a
    ``StatusEvent`` goes through the status setters; everything else
    (messages, deaths, game-over) passes through.  Returns the final
    event list -- each intent is replaced by the concrete events the
    choke point emits, so nothing is double-counted.
    """
    out: List[Event] = []
    for e in events:
        if isinstance(e, DamageEvent):
            out += apply_damage(
                world,
                e.target,
                e.amount,
                e.damage_type,
                e.source,
                message=False,
                rng=rng,
            )
        elif isinstance(e, StatusEvent):
            out += _apply_status_event(world, e, rng)
        elif isinstance(e, DiscoveryEvent):
            out += apply_discovery(world, e)
        elif isinstance(e, MonsterStoneEvent):
            out += apply_monstone(world, e.target, rng)
        elif isinstance(e, ErodeArmorEvent):
            out += apply_erode_armor(world, e.target, e.kind, rng)
        elif isinstance(e, DrainLifeEvent):
            out += apply_drain_life(world, e, rng)
        elif isinstance(e, DisplaceEvent):
            out += apply_displace(world, e)
        elif isinstance(e, WieldEvent):
            out += apply_wield(world, e)
        elif isinstance(e, CooldownEvent):
            out += apply_cooldown(world, e)
        elif isinstance(e, TrapTriggeredEvent):
            out += apply_trap_triggered(world, e)
        elif isinstance(e, TrapSeenEvent):
            out += apply_trap_seen(world, e)
        elif isinstance(e, TrapDestroyedEvent):
            out += apply_trap_destroyed(world, e)
        elif isinstance(e, TrapChangeEvent):
            out += apply_trap_change(world, e)
        elif isinstance(e, TrapKnowledgeEvent):
            out += apply_trap_knowledge(world, e)
        elif isinstance(e, BurnArmorEvent):
            out += apply_burn_armor(world, e, rng)
        elif isinstance(e, MeatingEvent):
            out += apply_meating(world, e)
        elif isinstance(e, PolymorphEvent):
            out += apply_polymorph(world, e)
        elif isinstance(e, CancelItemsEvent):
            out += apply_cancel_items(world, e)
        elif isinstance(e, CancelMonstEvent):
            out += apply_cancel_monst(world, e, rng)
        elif isinstance(e, TeleportEvent):
            out += apply_teleport(world, e, rng)
        elif isinstance(e, SeenResEvent):
            out += apply_seen_res(world, e)
        elif isinstance(e, UnwornEvent):
            out += apply_unworn(world, e)
        elif isinstance(e, SecretDoorEvent):
            out += apply_secret_door(world, e)
        elif isinstance(e, DoorDestroyEvent):
            out += apply_door_destroy(world, e)
        elif isinstance(e, EdogEvent):
            out += apply_edog(world, e)
        elif isinstance(e, UnturnDeadEvent):
            out += apply_unturn_dead(world, e, rng)
        else:
            out.append(e)
    return out


def run_effects(
    world: World,
    gen: Generator[List[Event], List[Event], Any],
    rng,
) -> Tuple[Any, List[Event]]:
    """Drive an effect-yielding producer (the mhitm generator protocol,
    PLAN-MHITM-PURE.md §4).

    Every batch the producer yields is pumped through ``process_events``
    (the choke points) BEFORE the producer resumes, so the producer
    reads the applied world and never writes it.  Returns
    ``(producer_return_value, events)`` -- the ``StopIteration.value``
    (the M_ATTK_* bits) and the applied event stream in yield order,
    which is the same ``(result, events)`` shape the old direct calls
    returned.  The generator is always closed (the ``finally``), so an
    early return or a raising producer cannot leak a live generator."""
    out: List[Event] = []
    try:
        batch = next(gen)
        while True:
            applied = process_events(world, batch, rng)
            out += applied
            batch = gen.send(applied)
    except StopIteration as stop:
        return stop.value, out
    finally:
        gen.close()
