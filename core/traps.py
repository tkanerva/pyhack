"""Trap system.

Traps are data (core.types.Trap).  Triggering is one function:
check_traps() rolls the 30% chance (same as the old demo) and dispatches
to a per-type effect function in TRAP_EFFECTS.  Adding a trap type now
means adding one function and one registry entry -- no more 200-line
if/elif in TrapActor._apply_trap_effect.

THE TRAP CHAIN IS AN EFFECT-YIELDING PRODUCER (PLAN-TRAP-PURE.md -- the
same protocol PLAN-MHITM-PURE.md gave core.mhitm): `check_traps`,
`mintrap`, `_trigger_trap` and every `TRAP_EFFECTS` entry are GENERATORS
that YIELD intent batches; `core.rules.run_effects` pumps each batch
through `process_events` (the choke points) before the producer
resumes.  The reaction is the caller's: `monmove.mmove`'s trapped head
calls `mintrap` and then immediately reads `mon.alive` and `is_stuck(mon)`
to choose MMOVE_DIED vs MMOVE_NOTHING -- the applied state is live
because the driver applied it before the generator returned.  Nothing
in the chain WRITES: the trap flags / the trap's removal / the type
downgrade / the trap-knowledge writers / the meating counter are intents
(`TrapTriggeredEvent`, `TrapSeenEvent`, `TrapDestroyedEvent`,
`TrapChangeEvent`, `TrapKnowledgeEvent`, `MeatingEvent`), and the
effects' damage / status / armour-burn are the existing `DamageEvent` /
`StatusEvent` / `BurnArmorEvent` intents.  `tests/test_traps_purity.py`
is the gate.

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
    BurnArmorEvent,
    DamageEvent,
    Event,
    MeatingEvent,
    MessageEvent,
    MonsterStoneEvent,
    StatusEvent,
    TrapChangeEvent,
    TrapDestroyedEvent,
    TrapKnowledgeEvent,
    TrapSeenEvent,
    TrapTriggeredEvent,
)
from .mondata import haseyes, is_animal, metallivorous, mindless, mon_learns_traps
from .mondata_data import PM_BAT
from .polymorph import can_polymorph, newcham, polyself
from .rules import resists, roll
from .types import DamageType, Monster, Trap, TrapType, World


def _explode_generic(
    world, trap, actor_id, rng
) -> Generator[List[Event], List[Event], None]:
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
    yield from explode_generic(
        world,
        trap.pos,
        dam,
        "explosion",
        "caught yourself in a magical explosion",
        DamageType.MAGIC_MISSILE,
        rng,
    )


TrapEffect = Callable[
    [World, Trap, str, object], Generator[List[Event], List[Event], None]
]


def _pit_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    a = world.actors[actor_id]
    dmg = roll(rng, 6)
    flavor = (
        f"⚡ A pit hits you for {dmg} damage!"
        if a.is_hero
        else f"⚡ {a.name} triggers a pit and takes {dmg} damage!"
    )
    # the flavour line replaces the status setter's own stuck message
    # (C's message=FALSE on this arm); the batch applies in list order:
    # damage first (its death cascade rides it), then the stuck counter
    yield [
        MessageEvent(flavor),
        DamageEvent(
            target=actor_id,
            amount=dmg,
            damage_type=DamageType.MELEE,
            source=f"trap:{trap.id}",
        ),
        StatusEvent(actor_id, "stuck", 10, message=False),
    ]


def _spiked_pit_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    a = world.actors[actor_id]
    dmg = roll(rng, 12)
    flavor = (
        f"⚡ A spiked pit hits you for {dmg} damage!"
        if a.is_hero
        else f"⚡ {a.name} triggers a spiked pit and takes {dmg} damage!"
    )
    yield [
        MessageEvent(flavor),
        DamageEvent(
            target=actor_id,
            amount=dmg,
            damage_type=DamageType.MELEE,
            source=f"trap:{trap.id}",
        ),
        StatusEvent(actor_id, "stuck", 10, message=False),
    ]


def _fire_trap_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    a = world.actors[actor_id]
    if resists(a, DamageType.FIRE, world):
        text = (
            "You resist the fire trap."
            if a.is_hero
            else f"{a.name} resists the fire trap."
        )
        yield [MessageEvent(text)]
        return
    dmg = roll(rng, 6)
    flavor = (
        f"🔥 A fire trap hits you for {dmg} damage!"
        if a.is_hero
        else f"🔥 {a.name} is hit by a fire trap for {dmg} damage!"
    )
    # C: dofiretrap -> burnarmor: the fire also chews at the worn
    # armour (the trap.c 5-way pick; a no-op for bare monsters)
    yield [
        MessageEvent(flavor),
        DamageEvent(
            target=actor_id,
            amount=dmg,
            damage_type=DamageType.FIRE,
            source=f"trap:{trap.id}",
        ),
        BurnArmorEvent(actor_id),
    ]


def _ranged_trap_effect(
    world: World, trap: Trap, actor_id: str, rng, projectile: str
) -> Generator[List[Event], List[Event], None]:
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
        yield [
            MessageEvent(flavor),
            DamageEvent(
                target=actor_id,
                amount=dmg,
                damage_type=DamageType.ACID,
                source=f"trap:{trap.id}",
            ),
        ]
        return
    if a.is_hero:
        yield [MessageEvent(f"🏹 The {projectile} trap misses you.")]
    else:
        yield [MessageEvent(f"🏹 The {projectile} trap misses {a.name}.")]


def _sleeping_gas_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    yield [StatusEvent(actor_id, "sleep", 25)]


def _teleport_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    """C: trap.c#trapeffect_telep_trap (2072-2088) -- the walk-onto
    teleportation trap (Wave 204).

    The hero arm: teleport.tele_trap (the "wrenching sensation"
    refusal, then the random teleport).  The monster arm:
    teleport.mtele_trap (C's mtele_trap; the port has no trap->teledest
    / trap->once -- the named skips there).

    (Before Wave 204 this was the demo's StatusEvent("teleport") --
    the port's magical-trap-blast stand-in; C's trapeffect_selector
    DOES have a TELEP_TRAP arm (trap.c 2972-2973), so the trap now
    answers with the C effect.)"""
    from .teleport import mtele_trap, tele_trap  # local import: cycle

    a = world.actors[actor_id]
    if a.is_hero:
        yield list(tele_trap(world, trap, rng))
    else:
        from .vision import can_see  # local import: the vision edge

        yield list(mtele_trap(world, a, trap, can_see(world, a.pos), rng))


def _level_teleporter_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    """C: trap.c#trapeffect_level_telep (2090-2106) -- the walk-onto
    level teleporter (Wave 204).

    The hero arm: teleport.level_tele_trap (the step line, the trap's
    destruction, level_tele, the confusion tail).  The monster arm is
    C's mlevel_tele_trap -- the monster level-change through the
    migration machinery the port has not got.

    SKIP: teleport.c 2004-2098 -- needs migration -- mlevel_tele_trap (the monster level teleport: migrate_to_level / MIGR_RANDOM)
    """
    from .teleport import level_tele_trap  # local import: cycle

    a = world.actors[actor_id]
    if a.is_hero:
        yield list(level_tele_trap(world, trap, rng))


def _magic_portal_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    """C: trap.c#trapeffect_magic_portal (2712-2725) -- the walk-onto
    magic portal (Wave 204).

    The hero arm: teleport.domagicportal (the "You activated a magic
    portal!" line, the 3-turn stun and the jump to the portal's dst).
    The monster arm is the same mlevel_tele_trap (a named skip -- see
    _level_teleporter_effect)."""
    from .teleport import domagicportal  # local import: cycle

    a = world.actors[actor_id]
    if a.is_hero:
        yield list(domagicportal(world, trap, rng))


def _poly_trap_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    """C: trapeffect_poly_trap (trap.c 2456-2528).

    The hero arm (2461-2499): C's ``seetrap`` (the port's trigger tail
    already wrote the knowledge), the verbbuf line -- "step onto" on
    foot, "lead {The X} onto" while riding (the steed arm, Wave 281;
    the port has no given-name / Hallucination state, so the article is
    always THE and SUPPRESS_SADDLE is a display no-op), then the
    three-arm ladder -- the iron-shoes arm (no iron
    shoes in the port, a NAMED SKIP), the ``Antimagic || Unchanging``
    arm ("You feel momentarily different."; the trap is NOT removed --
    the port's Antimagic reads ``Prop.ANTIMAGIC`` through the worn /
    intrinsics query; Unchanging stays a named skip, no amulet of
    unchanging), else "You feel a change coming over you." + C's
    deltrap-BEFORE-polyself order (2495-2498) + ``polyself(0)``.

    The monster arm (2500-2526): the iron-shoes arm (named skip), the
    ``resists_magm`` shield arm, the ``resist(mtmp, WAND_CLASS, 0,
    NOTELL)`` gate (the port's ``resists(mon, DamageType.MAGIC_MISSILE)``
    -- no monster carries the WAND resistance bit, so the query
    collapses to the magic half, a documented approximation), then
    ``newcham(mtmp, NULL, NC_SHOW_MSG)`` with C's ``in_sight``
    ``seetrap`` (the port's ``can_see``).

    The port's ``can_polymorph`` gate (the plan's §1.7 contract -- C's
    newcham refuses a !polyok target) answers BOTH arms; a refusal on
    the hero arm skips the deltrap, so the trap stays (documented --
    C's deltrap is unconditional inside the else).

    NAMED SKIPS with their C spans:
    SKIP: trap.c 2481-2488 -- needs iron-shoes -- the hero's iron-shoes arm (no iron shoes / kicking boots in the port)
    SKIP: trap.c 2503-2518 -- needs iron-shoes -- the monster's iron-shoes re-equip arm
    SKIP: trap.c 2472-2473 -- needs sit -- the VIASITTING verbbuf arm (dosit sets the flag; sit.c is unported)
    """
    a = world.actors[actor_id]
    if a.is_hero:
        if resists(a, DamageType.MAGIC_MISSILE, world):
            # C 2489's Antimagic arm (the Unchanging disjunct is a
            # named skip -- no amulet of unchanging): the trap stays
            yield [MessageEvent("You feel momentarily different.")]
            return
        if not can_polymorph(world, a):
            # the plan's §1.7 gate (C's polyself picks polyok rows only;
            # a hand-built fixture hero carries a !polyok row)
            return
        # C 2474-2479: the verbbuf -- riding leads the steed onto the
        # trap, on foot the hero steps onto it
        from .types import you  # local import: the rider state

        steed_id = you(a).usteed
        if steed_id is not None:
            steed = world.actors[steed_id]
            yield [MessageEvent(f"You lead the {steed.name} onto a polymorph trap!")]
        else:
            yield [MessageEvent("You step onto a polymorph trap!")]
        # C 2493-2499: the deltrap BEFORE the poly, polyself
        yield [TrapDestroyedEvent(trap.id)]
        yield [MessageEvent("You feel a change coming over you.")]
        yield list(polyself(world, actor_id, rng))
    else:
        if resists(a, DamageType.MAGIC_MISSILE):
            return
        if not can_polymorph(world, a):
            return
        from .vision import can_see  # local import: the vision edge

        in_sight = can_see(world, a.pos)
        # C 2522's NC_SHOW_MSG (the port's show_msg: the transformation
        # line; the in_sight voice line below is C's 2523-2524 seetrap)
        yield list(newcham(world, actor_id, rng, show_msg=True))
        if in_sight:
            # C 2523-2524's in_sight seetrap: the port's voice stand-in
            yield [MessageEvent(f"{a.name} steps onto a polymorph trap!")]


def _trapdoor_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    a = world.actors[actor_id]
    flavor = (
        "🕳️ You fall through a trap door!"
        if a.is_hero
        else f"🕳️ {a.name} falls through a trap door!"
    )
    yield [MessageEvent(flavor), StatusEvent(actor_id, "teleport", 0)]


def _web_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    yield [StatusEvent(actor_id, "stuck", 10)]


def _boulder_effect(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    a = world.actors[actor_id]
    dmg = rng.randint(4, 20)
    flavor = (
        f"💥 A rolling boulder hits you for {dmg} damage!"
        if a.is_hero
        else f"💥 {a.name} is crushed by a rolling boulder!"
    )
    yield [
        MessageEvent(flavor),
        DamageEvent(
            target=actor_id,
            amount=dmg,
            damage_type=DamageType.MELEE,
            source=f"trap:{trap.id}",
        ),
    ]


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
# the polymorph wave's phase D landed it as TrapType.POLY_TRAP, but the
# port keeps it OUT of this set (the note on the set below -- the
# walk-onto trigger is the port's only trigger); ANTI_MAGIC is here (the port's
# TrapType.ANTI_MAGIC IS C's ANTI_MAGIC, trap.h's MAGIC_TRAP is C's
# separate anti-magic -- the port has both names, one member each).
# The port's only trigger of this set today is check_traps (the hero
# walks onto a magical trap and the blast goes off under him).
# SKIP: zap.c 5040-5041 -- needs zap-explode -- the cancellation-zap caller (PLAN-BREATH §5.5/§5.7)
MAGICAL_TRAP_TYPES = frozenset(
    {
        TrapType.TELEPORTATION,
        TrapType.LEVEL_TELEPORTER,
        TrapType.MAGIC_PORTAL,
        TrapType.ANTI_MAGIC,
        # C: POLY_TRAP is a magical trap (trap.h 118-122), so C's
        # dighole / cancellation blast path includes it; the port keeps
        # it OUT of this set -- the walk-onto trigger (the 30% roll) is
        # the only trigger the port has, and a magical member here would
        # answer the walk with the blast and never reach
        # TRAP_EFFECTS[POLY_TRAP] (the plan's phase-D wiring).  The
        # dig / cancel destruction callers stay named skips, so the
        # divergence is invisible today.
        # the dighole magical-trap blast (dig.c 918-921) is live in
        # core/dig.py's dighole (PLAN-APPLY phase A); the destruction
        # caller reads the full C set (dig.is_magical_trap, POLY_TRAP
        # included) through the walk-onto stand-in.
    }
)

# The magical traps the port's WALK-ONTO trigger still answers with
# the dighole blast (the destruction-trigger stand-in): C's
# is_magical_trap set minus the three teleport types whose
# trapeffect_selector arms landed in Wave 204 (their TRAP_EFFECTS rows
# are now the C effects).
WALK_BLAST_TRAPS = MAGICAL_TRAP_TYPES - frozenset(
    {TrapType.TELEPORTATION, TrapType.LEVEL_TELEPORTER, TrapType.MAGIC_PORTAL}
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
    # C's trap.h ttyp (POLY_TRAP = 22) would need bit 22; the port's
    # ttyp space is the port's OWN order (its comment above), so POLY
    # takes the next free bit, 14 (C's gap-free numbering is not the
    # port's -- the bit only has to be unique per type).
    TrapType.POLY_TRAP: 14,
}

# C: sp_lev.c#trap_types (4333-4357) -- the Lua-facing trap names, which
# coincide with C's own names for the same types; the rows the port's
# enum already carried keep their original (longer) wording.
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
    TrapType.POLY_TRAP: "polymorph trap",
    # the sp_lev representable types (Wave 151's model prerequisites):
    # C's trap_types[] names -- the trigger arms stay unported
    TrapType.ROCKTRAP: "falling rock",
    TrapType.SQKY_BOARD: "board",
    TrapType.BEAR_TRAP: "bear",
    TrapType.LANDMINE: "land mine",
    TrapType.RUST_TRAP: "rust",
    TrapType.HOLE: "hole",
    TrapType.STATUE_TRAP: "statue",
    TrapType.MAGIC_TRAP: "magic",
    TrapType.VIBRATING_SQUARE: "vibrating square",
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
    # Wave 204: the three teleport traps answer their own
    # trapeffect_selector arms (trap.c 2968-2973: trapeffect_telep_trap
    # / trapeffect_level_telep / trapeffect_magic_portal).  ANTI_MAGIC
    # keeps the port's blast stand-in (C's trapeffect_anti_magic is
    # a named skip); the blasted-on-walk set is WALK_BLAST_TRAPS.
    TrapType.TELEPORTATION: _teleport_effect,
    TrapType.LEVEL_TELEPORTER: _level_teleporter_effect,
    TrapType.MAGIC_PORTAL: _magic_portal_effect,
    TrapType.ANTI_MAGIC: _explode_generic,
    TrapType.SPIKED_PIT: _spiked_pit_effect,
    TrapType.FIRE_TRAP: _fire_trap_effect,
    TrapType.ARROW_TRAP: lambda w, t, a, r: _ranged_trap_effect(w, t, a, r, "arrow"),
    TrapType.DART_TRAP: lambda w, t, a, r: _ranged_trap_effect(w, t, a, r, "dart"),
    TrapType.SLEEPING_GAS: _sleeping_gas_effect,
    TrapType.WEB: _web_effect,
    TrapType.ROLLING_BOULDER: _boulder_effect,
    TrapType.TRAPDOOR: _trapdoor_effect,
    # C's POLY_TRAP is a magical trap, but the port's walk-onto trigger
    # is the only trigger it has (MAGICAL_TRAP_TYPES' note), so the
    # trapeffect_poly_trap port answers the 30% roll here.
    TrapType.POLY_TRAP: _poly_trap_effect,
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


def _trigger_trap(
    world: World, trap: Trap, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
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
    cannot).

    Yields intent batches: the ``TrapTriggeredEvent`` (the triggered
    flag), the ``TrapKnowledgeEvent`` (the two writers) and whatever
    the registry effect yields."""
    if trap.trap_type in WALK_BLAST_TRAPS:
        # C: dighole's magical-trap arm -- the blast, then deltrap.
        # (``check_traps`` answers the magical types BEFORE this
        # helper, so the arm is the ``mintrap`` head's; the head
        # spends NO roll die either -- C's magical trap explodes on
        # the walk with no gate.)
        yield from _explode_generic(world, trap, actor_id, rng)
        yield [TrapDestroyedEvent(trap.id)]
        return
    yield [TrapTriggeredEvent(trap.id, actor_id)]
    # C 3819-3820 (mintrap, the trap's tail after its already_seen /
    # forcetrap gates): the triggering actor REMEMBERS the trap type
    # and every watching monster learns it too.  The port's 30% stand-in
    # IS the trigger (the module docstring), so both writers run here.
    actor = world.actors[actor_id]
    # C 3825-3826: the madeby_u anger arm (Wave 144).  The port's
    # trap-arming systems do not write `madeby_u` yet (the standing
    # divergence at types.Trap), so the gate reads FALSE and C's
    # rnl(5) die is NEVER drawn here (C draws it only inside the gate
    # -- `madeby_u && rnl(5)`, so a fixture that sets the field is the
    # draw tripwire).
    if trap.madeby_u:
        from .monmove import setmangry  # local import: cycle breaker

        if rng.randint(0, 4):  # C 3825: rnl(5) == 0
            yield setmangry(world, actor, via_attack=False, rng=rng)
    yield [TrapKnowledgeEvent(trap.id, actor_id)]
    effect = TRAP_EFFECTS.get(trap.trap_type)
    if effect is not None:
        yield from effect(world, trap, actor_id, rng)


def check_traps(
    world: World, actor_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    """Called after an actor moves: 30% chance to trigger each trap under
    their feet (same roll as the old demo); otherwise the trap is seen.

    A MAGICAL trap (C: trap.h's is_magical_trap -- the port's
    MAGICAL_TRAP_TYPES set) is the port's named divergence here: C has
    NO walk-onto trapeffect for it (trap.c's trapeffect_selector has no
    arm), so the port's 30% roll stands for C's destruction trigger --
    the blast (dighole's, dig.c 918-921) goes off under the actor and
    the trap is DELETED (C's deltrap, 920), not merely triggered.

    An EFFECT-YIELDING PRODUCER (PLAN-TRAP-PURE.md): yields intent
    batches, applies nothing; the caller drives it with
    ``core.rules.run_effects``."""
    actor = world.actors[actor_id]
    # snapshot: the magical-trap arm DELETES its trap (C's deltrap),
    # and a dict may not change size mid-iteration
    for trap in list(world.traps.values()):
        if trap.lev != world.lev:
            # other level: frozen (PLAN-STAIRS.md decision 3)
            continue
        if trap.pos != actor.pos or trap.triggered or trap.disarmed:
            continue
        if trap.trap_type in WALK_BLAST_TRAPS:
            # C: dighole's magical-trap arm -- the blast, then deltrap.
            # BEFORE the 30% roll (the wave-59 order: a magical trap
            # explodes on the walk with NO roll die -- the pinned draw
            # budget of the magical-trap tests)
            yield from _explode_generic(world, trap, actor_id, rng)
            yield [TrapDestroyedEvent(trap.id)]
            continue
        if rng.randint(1, 100) <= 30:
            # C 1509 / 3819's mintrap tail (the writers + the effect)
            yield from _trigger_trap(world, trap, actor_id, rng)
        elif not trap.seen:
            yield [
                TrapSeenEvent(trap.id),
                MessageEvent(
                    "👣 You feel something underfoot but don't trigger it."
                    if actor.is_hero
                    else f"👣 {actor.name} feels something underfoot."
                ),
            ]


def mintrap(
    world: World, mon: Monster, rng
) -> Generator[List[Event], List[Event], None]:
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

    An EFFECT-YIELDING PRODUCER (PLAN-TRAP-PURE.md): its caller
    (``monmove.mmove``'s trapped head) drives it with ``run_effects``
    and only THEN reads ``mon.alive`` / ``is_stuck(mon)`` -- the
    reaction the driver exists for.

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
                yield [
                    MessageEvent(f"{mon.name} munches on some spikes!"),
                    TrapChangeEvent(trap.id, TrapType.PIT),
                    MeatingEvent(mon.id, 5),
                ]
                continue
        if rng.randint(1, 100) <= 30:
            # the port's trigger stand-in (the check_traps roll): C's
            # head has no roll -- the trap already holds the monster
            # (mtrapped) and the escape lottery (3754) is the counter
            # model's business; the port's un-triggered + stuck shape
            # flails the trap instead
            yield from _trigger_trap(world, trap, mon.id, rng)
        break  # C's t_at answers ONE trap; the walk follows the outcome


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
    C's ``mon_adjust_speed(mon, -3, ...)`` head (3872-3874) is live
    since Wave 227 -- the -3 petrify arm of core.worn.mon_adjust_speed:
    an intrinsically fast monster drops to normal speed and the hero
    sees "<mon> is slowing down." before the stone line.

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
    # C 3872-3874: the "<mon> is slowing down." line and the intrinsic
    # speed drop -- the -3 petrify arm of worn.mon_adjust_speed
    from .worn import mon_adjust_speed  # local import: cycle-free at call time

    events += mon_adjust_speed(world, mon, -3)
    # C 3876-3877: pline_mon(mon, "%s turns to stone.", Monnam(mon)) --
    # the Monnam article is part of the sentence (Wave 227)
    if can_see(world, mon.pos):
        events.append(MessageEvent(f"The {mon.name} turns to stone."))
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


def mselftouch(
    world: World, mon: Monster, arg: Optional[str], byplayer: bool, rng
) -> Generator[List[Event], List[Event], None]:
    """C: mselftouch (trap.c 3916-3936) -- the monster touches ITSELF
    with a petrifying corpse it is wielding (the seducer's stolen
    cockatrice corpse; Wave 248's ``mhitm_ad_sedu`` mhitm half is its
    caller).

    The live subset is the whole function: the wielded-CORPSE +
    ``touch_petrifies`` + ``!resists_ston`` gate (3923-3924 -- C's
    ``resists_ston(mon)`` reads the TOUCHER's row, not the corpse's);
    the
    cansee-gated "<mon> touches the <corpse>." line (3925-3929 -- C's
    ``corpse_xname(mwep, NULL, CXN_PFX_THE)`` reads the port's
    ``corpse_xname(item, article=False)`` + ``the()``; the CXN_PFX_THE
    flag has no port equivalent, the article rides ``the()``);
    ``minstapetrify(mon, byplayer)`` (3930, ``yield from``ed); and the
    life-saved tail (3932-3934) -> ``core.mthrowu.mwepgone`` (local
    import -- mthrowu's own traps import is local too, so neither edge
    is a module cycle).  C's second ``resists_ston`` read in the tail
    (3933) is the SAME query as the head gate (no state between the
    two), so it is inert here -- the port carries the head gate alone.

    An EFFECT-YIELDING PRODUCER (the mhitm generator protocol): it
    yields the line batch first (so the driver applies the line before
    the petrification lands), then ``yield from``s ``minstapetrify``'s
    own batch; the life-saved tail reads ``mon.alive`` AFTER that
    batch is applied (the ``_apply_now`` idiom)."""
    from .mondata import resists_ston, touch_petrifies
    from .monst import MONS
    from .objnam import corpse_xname, the
    from .objects import O, W_ARMG, W_WEP
    from .vision import can_see
    from .worn import which_armor

    mwep = which_armor(world, mon, W_WEP)  # C 3921: MON_WEP(mon)
    if mwep is None or int(mwep.otyp) != int(O.CORPSE):
        return
    pm = MONS[mwep.corpsenm] if 0 <= mwep.corpsenm < len(MONS) else None
    if pm is None or not touch_petrifies(pm):
        return
    if mon.mdata is not None and resists_ston(mon.mdata):
        return  # C 3924: !resists_ston(mon) -- the TOUCHER's resistance
    events: List[Event] = []
    if can_see(world, mon.pos):  # C 3925
        corpse = the(corpse_xname(mwep, article=False))
        if arg:
            events.append(MessageEvent(f"{arg} {mon.name} touches {corpse}."))
        else:
            events.append(MessageEvent(f"The {mon.name} touches {corpse}."))
    yield events  # C 3925-3929: the line lands before the stone
    yield from minstapetrify(world, mon, byplayer, rng)  # C 3930
    if mon.alive and which_armor(world, mon, W_ARMG) is None:  # C 3932-3934
        # C 3933's !resists_ston(mon) is inert (same query as the head
        # gate; nothing between the two changes stone resistance)
        from .mthrowu import mwepgone

        mwepgone(world, mon)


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
