"""Trap system.

Traps are data (core.types.Trap).  Triggering is one function:
check_traps() rolls the 30% chance (same as the old demo) and dispatches
to a per-type effect function in TRAP_EFFECTS.  Adding a trap type now
means adding one function and one registry entry -- no more 200-line
if/elif in TrapActor._apply_trap_effect.

C's own trigger model is narrower than this registry: a trap's effect
runs when the hero / monster steps onto it (dotrap / mintrap,
trap.c 2998+ / 3736+), and the MAGICAL traps (trap.h's
is_magical_trap -- the port's MAGICAL_TRAP_TYPES) have NO walk-onto
effect at all: they explode only when DESTROYED (digging them up,
dighole, dig.c 918-921; a cancellation zap, zap.c 3625).  The port
keeps its 30% roll as the named stand-in for that destruction trigger
and routes the magical traps to the generic blast walk
(scrolls.explode_generic, the TRAP_EXPLODE / AD_MAGM subset -- C's
dig.c caller: ``20 + d(3, 6)`` magical damage, the "explosion" str,
the trap DELETED after the blast, C's deltrap).
"""

from __future__ import annotations

from typing import Callable, Generator, List, Optional

from .events import (
    DamageEvent,
    Event,
    MessageEvent,
    MonsterStoneEvent,
    TrapSeenEvent,
    TrapTriggeredEvent,
)
from .mondata import haseyes, is_animal, metallivorous, mindless, mon_learns_traps
from .mondata_data import PM_BAT
from .rules import (
    apply_damage,
    apply_stuck,
    put_to_sleep,
    resists,
    roll,
    teleport_to_floor,
)
from .types import DamageType, Monster, Trap, TrapType, World
from .worn import burnarmor


def _explode_generic(world, trap, actor_id, rng):
    """C: explode(x, y, 0, 20 + d(3, 6), TRAP_EXPLODE, EXPL_MAGICAL)
    (dig.c 918-921) -- the magical-trap caller of the generic blast
    walk (scrolls.explode_generic, the TRAP_EXPLODE / AD_MAGM subset).

    Local import for the cycle reason (scrolls imports this module's
    burn_web; the death hook in rules imports scrolls too).

    Named skips (the scrolls module docstring lists them): the glyph
    display (``tmp_at`` / ``show_glyph``), ``zap_over_floor`` (the
    terrain half), ``destroy_items`` / ``ignite_items`` / ``golemeffects``
    (no item-destruction machinery), the engulf / grab / steed arms,
    the hallucination name shuffle (``do_hallu``), the
    ``engulfer_explosion_msg`` arms, the shop billing and C's
    ``monstseesu_ad`` seen-resistance bookkeeping on the hero's hurt
    arm (the port's apply_damage choke point does not carry it)."""
    from .scrolls import explode_generic

    dam = 20 + roll(rng, 6, 3)  # C: 20 + d(3, 6)
    # C 440-442: olet == TRAP_EXPLODE -> str = "explosion", generic;
    # C 655-659's death killer text is "caught yourself in a
    # magical explosion" (uhim() is "yourself", the port's hero)
    return explode_generic(
        world,
        trap.pos,
        dam,
        "explosion",
        "caught yourself in a magical explosion",
        DamageType.MAGIC_MISSILE,
        rng,
    )


TrapEffect = Callable[[World, Trap, str, object], List[Event]]


def _pit_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    a = world.actors[actor_id]
    dmg = roll(rng, 6)
    flavor = (
        f"⚡ A pit hits you for {dmg} damage!"
        if a.is_hero
        else f"⚡ {a.name} triggers a pit and takes {dmg} damage!"
    )
    events: List[Event] = [MessageEvent(flavor)]
    events += apply_damage(
        world, actor_id, dmg, DamageType.MELEE, f"trap:{trap.id}", message=False
    )
    events += apply_stuck(world, actor_id, 10, message=False)
    return events


def _spiked_pit_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    a = world.actors[actor_id]
    dmg = roll(rng, 12)
    flavor = (
        f"⚡ A spiked pit hits you for {dmg} damage!"
        if a.is_hero
        else f"⚡ {a.name} triggers a spiked pit and takes {dmg} damage!"
    )
    events: List[Event] = [MessageEvent(flavor)]
    events += apply_damage(
        world, actor_id, dmg, DamageType.MELEE, f"trap:{trap.id}", message=False
    )
    events += apply_stuck(world, actor_id, 10, message=False)
    return events


def _fire_trap_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    a = world.actors[actor_id]
    if resists(a, DamageType.FIRE, world):
        text = (
            "You resist the fire trap."
            if a.is_hero
            else f"{a.name} resists the fire trap."
        )
        return [MessageEvent(text)]
    dmg = roll(rng, 6)
    flavor = (
        f"🔥 A fire trap hits you for {dmg} damage!"
        if a.is_hero
        else f"🔥 {a.name} is hit by a fire trap for {dmg} damage!"
    )
    events: List[Event] = [MessageEvent(flavor)]
    events += apply_damage(
        world, actor_id, dmg, DamageType.FIRE, f"trap:{trap.id}", message=False
    )
    # C: dofiretrap -> burnarmor: the fire also chews at the worn
    # armour (the trap.c 5-way pick; a no-op for bare monsters)
    events += burnarmor(world, a, rng)
    return events


def _ranged_trap_effect(
    world: World, trap: Trap, actor_id: str, rng, projectile: str
) -> List[Event]:
    """Arrow / dart trap with an AC-based hit check (old trap_hit())."""
    a = world.actors[actor_id]
    die = 6 if projectile == "arrow" else 4
    hit_chance = max(5, 20 - a.ac)
    if rng.randint(1, 20) <= hit_chance:
        dmg = roll(rng, die)
        flavor = (
            f"🏹 A {projectile} trap hits you for {dmg} damage!"
            if a.is_hero
            else f"🏹 A {projectile} trap hits {a.name} for {dmg} damage!"
        )
        events: List[Event] = [MessageEvent(flavor)]
        events += apply_damage(
            world, actor_id, dmg, DamageType.ACID, f"trap:{trap.id}", message=False
        )
        return events
    if a.is_hero:
        return [MessageEvent(f"🏹 The {projectile} trap misses you.")]
    return [MessageEvent(f"🏹 The {projectile} trap misses {a.name}.")]


def _sleeping_gas_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    return put_to_sleep(world, actor_id, 25)


def _teleport_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    return teleport_to_floor(world, actor_id, rng)


def _trapdoor_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    a = world.actors[actor_id]
    flavor = (
        "🕳️ You fall through a trap door!"
        if a.is_hero
        else f"🕳️ {a.name} falls through a trap door!"
    )
    events: List[Event] = [MessageEvent(flavor)]
    events += teleport_to_floor(world, actor_id, rng)
    return events


def _web_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    return apply_stuck(world, actor_id, 10)


def _boulder_effect(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    a = world.actors[actor_id]
    dmg = rng.randint(4, 20)
    flavor = (
        f"💥 A rolling boulder hits you for {dmg} damage!"
        if a.is_hero
        else f"💥 {a.name} is crushed by a rolling boulder!"
    )
    events: List[Event] = [MessageEvent(flavor)]
    events += apply_damage(
        world, actor_id, dmg, DamageType.MELEE, f"trap:{trap.id}", message=False
    )
    return events


# C: trap.c#trapname -- the game's name for a trap type, taken from the
# `explanation` column of its S_* defsym.h row (the S_pit "pit", the
# S_arrow_trap "arrow trap", ...).  C's Hallucination branch (a random
# fake trap name out of halu_trapnames[]) is a STUB: the port has no
# halu_trapnames and no display-name shuffling, so every call site gets
# the true name.
# C: trap.h 118-122 -- is_magical_trap: the trap types whose
# destruction (digging them up, C's dighole; or a cancellation zap,
# zap.c 3625) SETS THEM OFF -- a generic magical explosion centred on
# the trap's square (explode(x, y, 0, 20 + d(3, 6), TRAP_EXPLODE,
# EXPL_MAGICAL), dig.c 918-921).  C's list also carries POLY_TRAP --
# the port's TrapType has no POLY member yet (PLAN-POLYMORPH.md), so
# it lands with that wave; ANTI_MAGIC is here (the port's
# TrapType.ANTI_MAGIC IS C's ANTI_MAGIC, trap.h's MAGIC_TRAP is C's
# separate anti-magic -- the port has both names, one member each).
# The port's only trigger of this set today is check_traps (the hero
# walks onto a magical trap and the blast goes off under him); C's
# digging / cancellation-zap callers stay named skips.
MAGICAL_TRAP_TYPES = frozenset(
    {
        TrapType.TELEPORTATION,
        TrapType.LEVEL_TELEPORTER,
        TrapType.MAGIC_PORTAL,
        TrapType.ANTI_MAGIC,
    }
)

# C: the ttyp bit space (mon_knows_traps / mon_learns_traps' `1 <<
# (ttyp - 1)`): the port's TrapType members in C's trap.h order, 1-based.
# Lives HERE (not in monmove) so the trap writers (mons_see_trap /
# check_traps' learn arm) can read it without a monmove import edge;
# monmove re-exports it for its own three gates.  A trap type the port
# lacks simply has no bit (its gate never fires).
TRAP_TTYPS: "dict[TrapType, int]" = {
    TrapType.PIT: 1,
    TrapType.SPIKED_PIT: 2,
    TrapType.TRAPDOOR: 3,
    TrapType.ARROW_TRAP: 4,
    TrapType.DART_TRAP: 5,
    TrapType.FIRE_TRAP: 6,
    TrapType.SLEEPING_GAS: 7,
    TrapType.TELEPORTATION: 8,
    TrapType.ANTI_MAGIC: 9,
    TrapType.WEB: 10,
    TrapType.ROLLING_BOULDER: 11,
    TrapType.MAGIC_PORTAL: 12,
    TrapType.LEVEL_TELEPORTER: 13,
}

TRAP_NAMES: "dict[TrapType, str]" = {
    TrapType.PIT: "pit",
    TrapType.SPIKED_PIT: "spiked pit",
    TrapType.TRAPDOOR: "trap door",
    TrapType.ARROW_TRAP: "arrow trap",
    TrapType.DART_TRAP: "dart trap",
    TrapType.FIRE_TRAP: "fire trap",
    TrapType.SLEEPING_GAS: "sleeping gas trap",
    TrapType.TELEPORTATION: "teleportation trap",
    TrapType.ANTI_MAGIC: "anti magic trap",
    TrapType.WEB: "web",
    TrapType.ROLLING_BOULDER: "rolling boulder trap",
    TrapType.MAGIC_PORTAL: "magic portal",
    TrapType.LEVEL_TELEPORTER: "level teleporter",
}


def trapname(trap_type: TrapType) -> str:
    """C: trap.c#trapname -- the game's name for a trap type.

    C's `trapname(ttyp, override)` also takes an override flag for the
    Hallucination branch; there is nothing to override here (see
    TRAP_NAMES), so the flag has no port.  The fallback is C's for a
    TRAPNUM out of range, which cannot happen through the enum.
    """
    return TRAP_NAMES.get(trap_type, "trap")


TRAP_EFFECTS: "dict[TrapType, TrapEffect]" = {
    TrapType.PIT: _pit_effect,
    # C's magical traps have NO trapeffect_* entry (trap.c's
    # trapeffect_selector has no arm for them) -- their explosion is
    # the destruction path's (dighole, dig.c 918-921); the port
    # answers the walk-onto trigger with the same blast (the
    # check_traps MAGICAL_TRAP_TYPES arm), so the registry entry IS
    # that caller.
    TrapType.TELEPORTATION: _explode_generic,
    TrapType.LEVEL_TELEPORTER: _explode_generic,
    TrapType.MAGIC_PORTAL: _explode_generic,
    TrapType.ANTI_MAGIC: _explode_generic,
    TrapType.SPIKED_PIT: _spiked_pit_effect,
    TrapType.FIRE_TRAP: _fire_trap_effect,
    TrapType.ARROW_TRAP: lambda w, t, a, r: _ranged_trap_effect(w, t, a, r, "arrow"),
    TrapType.DART_TRAP: lambda w, t, a, r: _ranged_trap_effect(w, t, a, r, "dart"),
    TrapType.SLEEPING_GAS: _sleeping_gas_effect,
    TrapType.WEB: _web_effect,
    TrapType.ROLLING_BOULDER: _boulder_effect,
    TrapType.TRAPDOOR: _trapdoor_effect,
}


def mons_see_trap(world: World, trap: Trap) -> None:
    """C: mons_see_trap (mondata.c 1641-1655) -- the OTHER monsters
    watch a trap go off and remember its type.

    The live subset: the fmon walk (the port's world.actors values, the
    hero skipped -- C's fmon never holds the player), the
    is_animal / mindless / !haseyes skip and the ``m_cansee`` gate (the
    port's ``m_can_see`` reads the blindness check at the choke point,
    as C's ``m_cansee`` does not).  Two C gates are NAMED SKIPS with
    their spans: the lit-radius walk (``maxdist = lit ? 7*7 : 2`` --
    the port's vision has no light-source STUB, so a radius model would
    invent signal; the m_cansee line-of-sight gate is the live half)
    and the ``dist2 > maxdist`` cutoff itself (it rides the same
    radius).  The walk order is insertion order (C's nmon list is the
    same shape)."""
    from .vision import m_can_see  # local import: the vision edge

    for mon in world.actors.values():
        if mon.is_hero or mon.mdata is None:
            # C's fmon holds monsters only; a flat-stat demo monster
            # has no data row for the gates to read
            continue
        if is_animal(mon.mdata) or mindless(mon.mdata) or not haseyes(mon.mdata):
            continue
        if mon.mdata.pmidx == PM_BAT:
            # C: the bat's mcansee is its own blindsight, not the
            # clear_path line (vision.c's bat arm) -- the port has no
            # bat-sight state, so the gate is skipped (a named divergence)
            pass
        elif not m_can_see(world, mon, trap.pos):
            continue
        mon_learns_traps(mon, TRAP_TTYPS[trap.trap_type])


def _trigger_trap(world: World, trap: Trap, actor_id: str, rng) -> List[Event]:
    """The trigger half of ``check_traps`` -- C's ``mintrap`` TAIL, the
    part C 3819-3839 runs once a trap goes off: the flag write, the
    TrapTriggeredEvent, the two trap-knowledge writers (C 3819-3820)
    and the registry effect.

    Shared by ``check_traps`` (the walk-onto trigger, C's dotrap /
    postmov 1509 mintrap) and ``mintrap`` (the monster-head trigger,
    C's m_move 1735-1744 -- Wave 72).  The port's ``TrapSeenEvent`` /
    "feels something underfoot" arm stays in ``check_traps`` (the 30%
    walk model's own miss branch); ``mintrap`` never speaks it -- C's
    ``seetrap`` on the head is gated on the HERO seeing the monster in
    a pit / bear trap / hole / web (3745-3752, the port's vision model
    cannot)."""
    actor = world.actors[actor_id]
    events: List[Event] = []
    if trap.trap_type in MAGICAL_TRAP_TYPES:
        # C: dighole's magical-trap arm -- the blast, then deltrap.
        # (``check_traps`` answers the magical types BEFORE this
        # helper, so the arm is the ``mintrap`` head's; the head
        # spends NO roll die either -- C's magical trap explodes on
        # the walk with no gate.)
        events.extend(_explode_generic(world, trap, actor_id, rng))
        delfloortrap(world, trap)
        return events
    trap.triggered = True
    events.append(TrapTriggeredEvent(trap.id, actor_id))
    # C 3819-3820 (mintrap, the trap's tail after its already_seen /
    # forcetrap gates): the triggering actor REMEMBERS the trap type
    # and every watching monster learns it too.  The port's 30% stand-in
    # IS the trigger (the module docstring), so both writers run here;
    # the madeby_u setmangry anger arm (3825-3826) is a named skip
    # (no anger bookkeeping -- the standing skip of the kick / throw /
    # taming waves).
    if actor.mdata is not None:
        # C 3819 runs for ANY actor -- the hero included (his mtrapseen
        # is inert: the port has no hero trap knowledge, the dotrap
        # already_seen arm reads the port's own ``seen`` bit instead)
        mon_learns_traps(actor, TRAP_TTYPS[trap.trap_type])
    mons_see_trap(world, trap)
    effect = TRAP_EFFECTS.get(trap.trap_type)
    if effect is not None:
        events.extend(effect(world, trap, actor_id, rng))
    return events


def check_traps(world: World, actor_id: str, rng) -> List[Event]:
    """Called after an actor moves: 30% chance to trigger each trap under
    their feet (same roll as the old demo); otherwise the trap is seen.

    A MAGICAL trap (C: trap.h's is_magical_trap -- the port's
    MAGICAL_TRAP_TYPES set) is the port's named divergence here: C has
    NO walk-onto trapeffect for it (trap.c's trapeffect_selector has no
    arm), so the port's 30% roll stands for C's destruction trigger --
    the blast (dighole's, dig.c 918-921) goes off under the actor and
    the trap is DELETED (C's deltrap, 920), not merely triggered.
    """
    actor = world.actors[actor_id]
    events: List[Event] = []
    # snapshot: the magical-trap arm DELETES its trap (C's deltrap),
    # and a dict may not change size mid-iteration
    for trap in list(world.traps.values()):
        if trap.lev != world.lev:
            # other level: frozen (PLAN-STAIRS.md decision 3)
            continue
        if trap.pos != actor.pos or trap.triggered or trap.disarmed:
            continue
        if trap.trap_type in MAGICAL_TRAP_TYPES:
            # C: dighole's magical-trap arm -- the blast, then deltrap.
            # BEFORE the 30% roll (the wave-59 order: a magical trap
            # explodes on the walk with NO roll die -- the pinned draw
            # budget of the magical-trap tests)
            events.extend(_explode_generic(world, trap, actor_id, rng))
            delfloortrap(world, trap)
            continue
        if rng.randint(1, 100) <= 30:
            # C 1509 / 3819's mintrap tail (the writers + the effect)
            events.extend(_trigger_trap(world, trap, actor_id, rng))
        elif not trap.seen:
            trap.seen = True
            events.append(TrapSeenEvent(trap.id))
            if actor.is_hero:
                events.append(
                    MessageEvent(
                        "👣 You feel something underfoot but don't trigger it."
                    )
                )
            else:
                events.append(
                    MessageEvent(f"👣 {actor.name} feels something underfoot.")
                )
    return events


def mintrap(world: World, mon: Monster, rng) -> List[Event]:
    """C: trap.c#mintrap (3736-3843) -- the trapped-monster head of
    ``m_move`` (monmove.c 1735-1744, Wave 72) and C's postmov mintrap
    (1509).

    The PORT SHAPE differs from C's and is the documented model:
    C's ``mtrapped`` is a persistent flag (a pit / web holds the
    monster until the 1/40 escape draw at 3754), while the port's
    ``Monster.stuck`` is a COUNTER that ticks down every turn (the
    rules' status tick).  The head therefore fires ONLY while the
    monster is still stuck (the port's ``mtrapped`` stand-in, the
    standing ``stuck`` rule), the escape is the counter itself -- no
    ``rn2(40)`` draw -- and the trigger roll is the port's 30% stand-in
    (``_trigger_trap``; C's escape draw has no port die).  C's caller
    maps the port's "still in the trap" outcome to MMOVE_NOTHING (its
    ``Trap_Caught_Mon`` arm, 1742-1743) and a death to MMOVE_DIED
    (1738-1740); C's ``Trap_Moved_Mon`` (the teleport traps) needs no
    head arm -- the port's teleport effect moves the monster and the
    walk follows.

    The live subset: the ``t_at`` head with the ``!trap`` arm (C 3742-3743
    -- the port has no persistent mtrapped, so there is nothing to
    clear), the ``metallivorous`` arm's spiked-pit half (C 3784-3790 --
    the spikes are MUNCHED, the trap DOWNGRADES to a pit
    (C 3788's ``trap->ttyp = PIT``) with the munch line and
    ``meating = 5``, the port's standing counter), the
    already-triggered / disarmed skips (the port's trap state), the
    trigger roll itself (the port's 30% stand-in -- C's head has NO
    roll, the trap already holds the monster; a MISS leaves the
    un-triggered trap alone and the walk follows, the port's shape for
    C's escape-lottery miss) and C 3819-3820's knowledge writers +
    the registry effect (through ``_trigger_trap``; C's
    ``already_seen``/``rn2(4)`` skip is the port's stand-in's
    business, like ``check_traps``).

    NAMED SKIPS with their C spans: the ``!rn2(40)`` / ``m_easy_escape_pit``
    escape lottery (3754-3775 -- the counter model replaces it, the
    "climbs out of the pit" / "pulls free" lines included), the
    ``m_easy_escape_pit`` helper (3727-3733 -- its readers are all in
    the dead lottery), the ``seetrap`` display arm (3745-3752 -- the
    port's vision has no light-source STUB), the steed arm (3806-3807,
    no steeds), the Sokoban arm (3808-3810, no sokoban), the forcetrap /
    forcebungle / ``fixed_tele_trap`` arms (3795-3817 -- NO_TRAP_FLAGS
    at both call sites), the floor_trigger / check_in_air skip (3812-3813
    -- no flying) and the madeby_u setmangry anger arm (3825-3826, the
    standing anger skip) plus the maybe_unhide tail (3834-3840 -- no
    hiding state)."""
    events: List[Event] = []
    for trap in list(world.traps.values()):
        if trap.lev != world.lev or trap.pos != mon.pos:
            continue
        if trap.triggered or trap.disarmed:
            # C: a spent trap holds nobody (the port's flag state)
            continue
        if mon.mdata is not None and metallivorous(mon.mdata):
            # C 3776-3791.  The port's TrapType lacks C's BEAR_TRAP
            # (no trap type on the floor answers it -- the standing
            # unrepresented-row rule), so C's "eats a bear trap!"
            # arm (3777-3783) is DEAD for the port, not approximated.
            if trap.trap_type == TrapType.SPIKED_PIT:
                # C 3784-3790: the spikes are MUNCHED -- the trap
                # downgrades to a pit, meating = 5
                events.append(MessageEvent(f"{mon.name} munches on some spikes!"))
                trap.trap_type = TrapType.PIT
                mon.meating = 5
                continue
        if rng.randint(1, 100) <= 30:
            # the port's trigger stand-in (the check_traps roll): C's
            # head has no roll -- the trap already holds the monster
            # (mtrapped) and the escape lottery (3754) is the counter
            # model's business; the port's un-triggered + stuck shape
            # flails the trap instead
            events.extend(_trigger_trap(world, trap, mon.id, rng))
        break  # C's t_at answers ONE trap; the walk follows the outcome
    return events


def t_at(world: World, pos) -> Optional[Trap]:
    """C: trap.c#t_at (6505-6515) -- the trap at a location on the
    current level, or None."""
    for trap in world.traps.values():
        if trap.lev == world.lev and trap.pos == pos:
            return trap
    return None


def delfloortrap(world: World, trap: Optional[Trap]) -> bool:
    """C: trap.c#delfloortrap (6671-6693) -- remove a trap the terrain
    machinery destroys (a burning web, a filled hole).

    C's trap-type whitelist (SQKY_BOARD / BEAR_TRAP / LANDMINE /
    FIRE_TRAP / pits / holes / TELEP_TRAP / LEVEL_TELEP / WEB /
    MAGIC_TRAP / ANTI_MAGIC) covers every trap type the port has, so
    the list is vacuous; the `u_at` / `m_at` un-stuck / un-trap
    bookkeeping is the caller's (the port's statuses are counters on
    the actor, cleared where the effect lands).
    """
    if trap is None:
        return False
    world.traps.pop(trap.id, None)
    return True


def burn_web(world: World, pos) -> List[Event]:
    """C: zap_over_floor's burning-web arm (zap.c 5177-5186) -- a web
    caught by a ZT_FIRE beam bursts into flames and is removed.  The
    see_it gate drops out (no display; the port voices the line)."""
    trap = t_at(world, pos)
    if trap is not None and trap.trap_type == TrapType.WEB:
        delfloortrap(world, trap)
        return [MessageEvent("A web bursts into flames!")]
    return []


def minstapetrify(
    world: World, mon, byplayer: bool, rng
) -> Generator[List[Event], List[Event], None]:
    """C: minstapetrify (trap.c 3861-3883) -- the stone-egg
    petrification (Wave 67; ohitmon's C 444-449 caller).

    The live subset: the ``resists_ston`` early return (3863-3864),
    the ``poly_when_stoned`` arm (3865-3868 -- NAMED skip: no
    polymorph machinery), the C ``vamp_stone`` head (3869-3870 --
    DEAD: no vampirshifter), the "turns to stone." line (3876-3877 --
    C's cansee gate reads the port's ``can_see``) and the two tails:
    the ``byplayer`` arm's ``xkilled(mon, XKILL_NOMSG)`` (the port's
    forced-kill shape -- C's ``gs.stoned`` write is the hero-state
    display, §5.1) and the FALSE arm's ``monstone`` (the
    ``MonsterStoneEvent`` intent -> core.rules.apply_monstone).
    C's ``mon_adjust_speed(mon, -3, ...)`` head is a
    NAMED skip (no ``Monster.mspeed`` state -- the same skip as
    mcalcmove's MSLOW/MFAST arms).

    An EFFECT-YIELDING PRODUCER (the mhitm generator protocol,
    PLAN-MHITM-PURE.md phase 4): it yields one intent batch -- the
    line, then either the forced-kill ``DamageEvent`` (the byplayer
    arm) or the ``MonsterStoneEvent`` -- and returns nothing.  Its only
    caller is ``core.mthrowu.ohitmon`` (the petrifying-egg arm), which
    ``yield from``s it; the driver (``core.rules.run_effects``) applies
    the batch before ohitmon resumes."""
    from .mondata import resists_ston  # local import: mondata imports nothing cyclic
    from .vision import can_see

    if mon.mdata is None or resists_ston(mon.mdata):
        return
    events: List[Event] = []
    # SKIP: trap.c 3865-3868 — needs poly — the poly_when_stoned arm
    # SKIP: trap.c 3874 — needs mspeed — mon_adjust_speed(mon, -3)
    if can_see(world, mon.pos):
        events.append(MessageEvent(f"{mon.name} turns to stone."))
    if byplayer:
        # C 3878-3880: xkilled(mon, XKILL_NOMSG) -- the port's
        # forced-kill shape (the _explmm / monstone idiom); C's
        # ``gs.stoned = TRUE`` is the hero-state display (§5.1)
        if mon.alive:
            events.append(
                DamageEvent(
                    target=mon.id,
                    amount=mon.hp,
                    damage_type=DamageType.MELEE,
                    source=mon.id,
                )
            )
    else:
        # C: monstone(mon) -- the MonsterStoneEvent intent, applied by
        # the core choke point (core.rules.apply_monstone; the home
        # moved out of core.mhitm with PLAN-MHITM-PURE.md phase 1)
        events.append(MonsterStoneEvent(target=mon.id))
    yield events


def disarm_trap(world: World, trap_id: str, source_id: str) -> List[Event]:
    trap = world.traps.get(trap_id)
    if trap is None:
        return [MessageEvent("You fail to find a way to disarm the trap.")]
    trap.disarmed = True
    source = world.actors.get(source_id)
    if source is not None and source.is_hero:
        return [MessageEvent("You disarm the trap.")]
    return [
        MessageEvent(
            f"{source.name} disarms the trap." if source else "The trap is disarmed."
        )
    ]
