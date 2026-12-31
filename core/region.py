"""Gas clouds: the port's first home for C's region machinery.

C: src/region.c (the gas-cloud subset) + read.c's do_stinking_cloud
/ seffect_stinking_cloud (Wave 131).

This wave lands the GAS-CLOUD slice of region.c and nothing else:

- ``create_gas_cloud`` (region.c 1213-1309): the breadth-first
  growth from the centre square -- C's primitive Fisher-Yates-
  Knuth direction shuffle (1253-1260), the already-picked
  de-duplication, the open-space ``nvalid == 4 && !rn2(2)``
  disruption (1279-1280) and the ``rn1(3, 4)`` ttl scaled by the
  constrained-space bonus ``(ttl * cloudsize) // newidx`` (1303-
  1305);
- ``make_gas_cloud`` (1181-1205, folded into the creation): the
  region's setup and the "You are enveloped in a cloud of noxious
  gas / steam!" line -- C's ``!gi.in_mklev && !svc.context.
  mon_moving`` gates read as "the hero created it" (the port's
  only caller family is the scroll; the monster-side clouds land
  with their own waves);
- ``valid_cloud_pos`` (read.c 1069-1075): the terrain gate a
  cloud square must pass (ACCESSIBLE / pool / lava);
- ``expire_gas_cloud`` (region.c 1046-1087): the thick-cloud
  dissipate step (damage /= 2, ttl reset to 2, "still there") and
  the two-pass unblock walk -- the port's vision is recomputed
  from scratch (``vision_recalc``), so the unblock IS the recalc
  and the seen-square tally feeds the dissipation summary;
- ``inside_gas_cloud`` (1091-1165): the per-turn effect on an
  actor standing in a damaging cloud -- the hero's poison /
  blindness / damage ladder and the monster's cough / anger /
  blind / damage ladder;
- ``run_regions`` (413-458): the per-turn driver -- the backward
  expire pass, the ttl ageing, the hero-in-cloud call, the
  monster walk (C keeps a per-region monster list; the port scans
  the cloud's squares instead -- a monster that moves into or out
  of a cloud needs no bookkeeping then), and the dissipation
  lines.

The port's region model is deliberately minimal: a ``Region`` is
the square set (the port has no C rect-merge machinery -- C's
``add_rect_to_reg`` is an optimisation over the same squares),
the bounding box, a ttl and the damage arg.

Named skips (ledger rows below):
- C's ``create_region`` / ``add_rect_to_reg`` rect machinery
  (region.c 100-345) -- the square set IS the region here;
- the region MONSTER list (``add_mon_to_reg`` /
  ``remove_mon_from_reg``): the port scans the cloud's squares
  every turn instead (membership follows position for free);
- the vision-block / unblock half (``does_block`` /
  ``unblock_point``): the port recomputes vision from scratch;
- the fog-cloud ttl maintenance (1104-1105 -- no fog cloud);
- the ``Half_gas_damage`` worn-towel halving (1123-1124 -- no
  towel-wearing state);
- C's ``set_heros_fault`` (the anger bookkeeping): the port has no
  fault flag -- its only creator family is the scroll (the hero's
  fault), so the monster arm's ``heros_fault`` gate reads always-TRUE
  (Wave 144 wires the anger through setmangry); C's full fault
  tracking (the scroll left behind, level faults) is not ported;
- ``region_dialogue`` (timeout.c 554-570) is landed in
  core.timeout; it reads the timed magical-breathing property and
  the current gas-cloud danger state.

The ``monstunseesu(M_SEEN_POISON)`` / ``monstseesu(M_SEEN_POISON)``
bookkeeping LANDED (the SeenResEvent choke point, mondata.c
1556-1582 -- the monstseesu machinery exists).

SKIP: region.c 100-345 -- needs region-rects -- create_region / add_rect_to_reg / clone_region (the port's Region is the square set itself)
SKIP: region.c 1104-1105 -- needs fog-cloud -- the fog-cloud ttl maintenance arm (no fog cloud exists)
SKIP: region.c 1123-1124 -- needs towel-state -- the Half_gas_damage worn-towel damage halving
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .hacklib import dist2
from .mondata import breathless, is_silent, nonliving, resists_poison
from .objects_defs import Prop
from .props import has_property, worn_properties
from .rules import process_events
from .types import Pos, World, accessible, is_lava, is_pool, you

MAX_CLOUD_SIZE = 150  # C: region.c 1211 (the visited-coord arrays)


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1.

    SeqRng / Rng provide rn2 directly; the demo's random.Random does
    not, so the fallback is the 0-based duck-typed randint the port
    uses everywhere (core.scrolls._rn2 and friends)."""
    return rng.rn2(n) if hasattr(rng, "rn2") else rng.randint(0, n - 1)


# ============================================================
# The region model
# ============================================================


@dataclass
class Region:
    """C: struct region, gas-cloud subset.

    C carries a bounding box plus a merged rect list and tests
    membership with ``inside_region``; the port keeps the square set
    itself (the rects are an optimisation over the same squares), so
    membership is a set test and the bounding box is derived from it.
    ``ttl == 0`` means "expired" -- ``run_regions`` runs the expire
    pass on those regions.
    """

    squares: frozenset
    # C: reg->arg.a_int -- the cloud's damage (0 = harmless vapor)
    damage: int = 0
    # C: reg->ttl -- turns left; run_regions decrements it and runs
    # expire_gas_cloud when it hits 0
    ttl: int = 0
    # C: reg->visible (the display's cloud glyph); the port has no
    # region glyph yet (the display's own row) -- carried for the
    # future newsym pass
    visible: bool = True

    def contains(self, pos: Pos) -> bool:
        return pos in self.squares

    @property
    def bounding_box(self) -> Tuple[int, int, int, int]:
        """(lx, hx, ly, hy) -- C: reg->bounding_box (the expire walk's
        iteration bounds)."""
        xs = [p[0] for p in self.squares]
        ys = [p[1] for p in self.squares]
        return (min(xs), max(xs), min(ys), max(ys))


@dataclass
class GasCloud(Region):
    """A gas cloud: C's INSIDE_GAS_CLOUD / EXPIRE_GAS_CLOUD region.

    ``dissipated`` is the port's fold of C's thick-cloud step (C
    halves the damage and resets the ttl ONCE, then returns "still
    there"; the port marks the cloud so a second expire pass cannot
    halve again).  C keeps the per-region monster list here; the port
    scans the squares instead, so the field does not exist."""

    dissipated: bool = False


# ============================================================
# Creation (C: create_gas_cloud + make_gas_cloud)
# ============================================================


def valid_cloud_pos(world: World, x: int, y: int) -> bool:
    """C: valid_cloud_pos (read.c 1069-1075) -- can a gas cloud
    physically exist here?  (NOT the same test as can_center_cloud:
    this one carries no sight / distance gate.)"""
    if not world.map.in_bounds((x, y)):
        return False
    typ = world.map.tile_at((x, y)).typ
    return accessible(typ) or is_pool(typ) or is_lava(typ)


def create_gas_cloud(
    world: World, x: int, y: int, cloudsize: int, damage: int, rng
) -> Tuple[GasCloud, List[Event]]:
    """C: create_gas_cloud (region.c 1213-1309) + make_gas_cloud
    (1181-1205) -- a gas cloud that starts at (x, y) and grows
    outward breadth-first.

    ``cloudsize`` is the number of squares the cloud attempts to fill
    (C caps it at MAX_CLOUD_SIZE with an ``impossible()`` -- the port
    just caps; the impossible log is not ported).  ``damage`` is how
    much the cloud deals to afflicted creatures (0 = harmless vapor,
    the "steam" line).  Returns the cloud and the enveloped line (the
    C 1197-1204 arm fires only when the hero was NOT already inside a
    gas cloud before this one formed).

    C's draw order, auditable with SeqRng: per visited square, four
    ``rn2(i)`` shuffle draws, then per direction an ``!rn2(2)``
    disruption draw (open squares only, AFTER the valid + unpicked
    checks); then the ``rn1(3, 4)`` ttl draw.  The port's shuffle is
    the same Fisher-Yates-Knuth loop over the same four directions in
    C's order.

    C's single-point-on-hero no-message arm (1233-1236) needs the
    monster-move context and the poison-gas-ok check; the port's
    inside-cloud test is the hero-in-cloud scan alone (the arm's
    other half -- the polyed natural cause -- lands with the
    monster-side clouds).
    """
    xcoords: List[int] = [x]
    ycoords: List[int] = [y]
    newidx = 1  # the initial spot is already taken
    inside_cloud = hero_inside_gas_cloud(world)

    if cloudsize > MAX_CLOUD_SIZE:
        cloudsize = MAX_CLOUD_SIZE

    curridx = 0
    while curridx < newidx:
        if newidx >= cloudsize:
            break
        xx = xcoords[curridx]
        yy = ycoords[curridx]
        # C 1253-1260: the primitive Fisher-Yates-Knuth shuffle --
        # randomize the order of the four cardinal directions
        dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]
        for i in range(4, 0, -1):
            swapidx = _rn2(rng, i)
            dirs[swapidx], dirs[i - 1] = dirs[i - 1], dirs[swapidx]
        nvalid = 0  # the number of valid adjacent spots
        for dx, dy in dirs:
            nx, ny = xx + dx, yy + dy
            isunpicked = True
            if valid_cloud_pos(world, nx, ny):
                nvalid += 1
                # C 1269-1275: don't pick a location already picked
                if any(xcoords[j] == nx and ycoords[j] == ny for j in range(newidx)):
                    isunpicked = False
                # C 1276-1280: randomly disrupt the natural
                # breadth-first search (open squares only)
                if nvalid == 4 and not _rn2(rng, 2):
                    continue
                if isunpicked:
                    xcoords.append(nx)
                    ycoords.append(ny)
                    newidx += 1
            if newidx >= cloudsize:
                # C 1288-1291: don't try further directions
                break
        curridx += 1

    squares = frozenset(zip(xcoords[:newidx], ycoords[:newidx]))
    cloud = GasCloud(squares=squares)
    # C 1303-1305: the ttl -- rn1(3, 4) turns, scaled up when the
    # cloud was constrained in a small space
    ttl = _rn2(rng, 3) + 4  # C: rn1(3, 4) == rn2(3) + 4
    cloud.ttl = (ttl * cloudsize) // newidx
    cloud.damage = damage
    # C: make_gas_cloud -- the region setup.  C's set_heros_fault gate
    # reads "not mklev, not a monster move" == the hero created it:
    # the port's only caller family is the scroll, so the anger
    # bookkeeping is the named-skip row above.
    cloud.visible = True
    # C: add_region (1195) -- the region joins the level FIRST, so the
    # enveloped test below (C 1197) sees the cloud it just made
    world.regions.append(cloud)
    # C 1197-1204: the enveloped line (C's FIXME note -- "steam" for
    # the harmless cloud -- kept verbatim)
    cloud_events: List[Event] = []
    if not inside_cloud and hero_inside_gas_cloud(world):
        cloud_events.append(
            MessageEvent(
                "You are enveloped in a cloud of "
                + ("noxious gas!" if damage else "steam!")
            )
        )
    return cloud, cloud_events


# ============================================================
# Queries (C: is_hero_inside_gas_cloud / hero_inside)
# ============================================================


def hero_inside_gas_cloud(world: World) -> bool:
    """C: is_hero_inside_gas_cloud (region.c 1167-1177) -- is the hero
    standing inside any gas-cloud region?"""
    hero = world.hero
    return any(reg.contains(hero.pos) for reg in world.regions)


def region_danger(world: World, *, ignore_breathing_timeout: bool = False) -> bool:
    """C: region_danger (region.c 1341-1362) -- is the hero in danger?

    Only a gas cloud containing the hero counts.  Nonliving or breathless
    forms, Breathless itself, and poison resistance are safe.  The optional
    flag is used by region_dialogue: C temporarily clears the timed
    HMagical_breathing bit before asking this question, while other sources
    of Breathless still apply.
    """
    hero = world.hero
    if hero.mdata is not None and (nonliving(hero.mdata) or breathless(hero.mdata)):
        return False
    if has_property(world, hero, Prop.POISON_RES):
        return False
    if ignore_breathing_timeout:
        breathing = Prop.MAGICAL_BREATHING in you(
            hero
        ).intrinsics or Prop.MAGICAL_BREATHING in worn_properties(hero)
    else:
        breathing = has_property(world, hero, Prop.MAGICAL_BREATHING)
    if breathing:
        return False
    return any(
        isinstance(reg, GasCloud) and reg.contains(hero.pos) for reg in world.regions
    )


# ============================================================
# The per-turn effect (C: inside_gas_cloud)
# ============================================================


def _hero_poisongas_bad(world: World) -> bool:
    """C: m_poisongas_ok(&gy.youmonst) (mon.c 330-358), the hero's
    half: the nonliving / breathless / vampire / gas-immune rows and
    the eel / water-level pool arm cannot be the human hero, and C's
    M_POISONGAS_MINOR (poison_res) still takes the FULL ladder with
    halved damage -- the port's hero read is the BAD answer only; the
    resistance is answered by the apply_damage choke point's own
    resist line."""
    return not has_property(world, world.hero, Prop.POISON_RES)


def _monster_poisongas_ok(mon) -> bool:
    """C: m_poisongas_ok(mtmp) != M_POISONGAS_OK (mon.c 330-358), the
    monster half: the nonliving / breathless rows are unharmed (and
    the port's flat-stat demo monsters, whose mdata is None -- C's
    rows always exist, the port's may not)."""
    if mon.mdata is None:
        return True
    return nonliving(mon.mdata) or breathless(mon.mdata)


def _damage_intent(target: str, amount: int) -> DamageEvent:
    """The gas-cloud damage intent (C: losehp(dam, "gas cloud",
    KILLED_BY_AN) / mtmp->mhp -= ... through the DEADMONSTER check --
    the port's DamageEvent arm of process_events IS apply_damage, the
    choke point; the source string is C's killer string)."""
    from .types import DamageType

    return DamageEvent(
        target=target,
        amount=amount,
        damage_type=DamageType.POISON,
        source="gas cloud",
    )


def inside_gas_cloud(world: World, reg: GasCloud, mon_id: str, rng) -> List[Event]:
    """C: inside_gas_cloud (region.c 1091-1165) -- one turn of a cloud
    on one actor.  ``mon_id`` is the hero's id for the hero arm; the
    monster arm is the per-turn cough / anger / blind / damage ladder.

    C's draw order: the hero's ``rnd(dam) + 5`` and the monster's
    ``rnd(dam) + 5`` are the only draws (after the gates).

    Named skips: the fog-cloud ttl arm (1104-1105), the towel halving
    (1123-1124) and the M_SEEN_POISON bookkeeping (1126 / 1131) --
    the ledger rows above."""
    hero = world.hero
    events: List[Event] = []
    dam = reg.damage
    if dam < 1:
        # C 1107-1108: harmless vapor -- nothing to do
        return events

    if mon_id == hero.id:
        # --- the hero arm (C 1110-1133; the hero is C's NULL p2) ---
        if not _hero_poisongas_bad(world):
            return events  # C: M_POISONGAS_OK / MINOR handled above
        # C 1113-1116: the eyes sting and go bad for a turn (C's
        # make_blinded(1L) -- the port's blind status; C's own "You
        # are blinded!" setter line rides the intent's message flag
        # -- a documented rendering divergence, the standing blind
        # status family)
        events += process_events(
            world, [StatusEvent(hero.id, "blind", 1, message=False)], rng
        )
        # C 1126: monstunseesu(M_SEEN_POISON) -- the sighting log
        # (the SeenResEvent choke point)
        from .events import SeenResEvent
        from .mondata import M_SEEN_POISON

        events += process_events(
            world, [SeenResEvent(learn=False, mask=M_SEEN_POISON)], rng
        )
        # C 1117-1127: the burning-lungs ladder
        events.append(MessageEvent("Something is burning your lungs!"))
        events.append(MessageEvent("You cough and spit blood!"))
        from .monmove import wake_nearto_core

        events += wake_nearto_core(world, hero.pos, 2 * 2)
        # C 1122: Maybe_Half_Phys(rnd(dam) + 5) -- the port has no
        # half-physical-damage state, so the full roll
        dam = _rn2(rng, dam) + 5  # C: rnd(dam) + 5
        events += process_events(world, [_damage_intent(hero.id, dam)], rng)
        return events

    # --- the monster arm (C 1134-1162) ---
    mon = world.actors[mon_id]
    if _monster_poisongas_ok(mon):
        return events  # C: M_POISONGAS_OK -- unharmed
    # C: is_silent(mtmp->data) -- a flat-stat monster without a row is
    # not silent (C's rows always exist; the port's stand-in answers
    # the loud side)
    if mon.mdata is None or not is_silent(mon.mdata):
        from .vision import can_see

        if can_see(world, mon.pos) or dist2(hero.pos, mon.pos) < 8 * 8:
            events.append(MessageEvent(f"{mon.name} coughs!"))
        from .monmove import wake_nearto_core

        events += wake_nearto_core(world, mon.pos, 2 * 2)
    # C 1144-1145: setmangry (Wave 144).  C's heros_fault(reg) reads
    # the cloud's REG_NOT_HEROS flag, which the port does not model --
    # its only creator family is the scroll (the hero's fault), so the
    # gate is always TRUE here (the divergence the module docstring
    # records).  C 1143's wake_nearto already cleared msleeping, so C
    # 4344's was_sleeping growl never fires on this path.
    from .monmove import setmangry

    events += setmangry(world, mon, via_attack=True, rng=rng)
    # C 1146-1149: the eyes go bad (C's mblinded = 1 / mcansee = 0 --
    # the port's blind status, set silently: C's write carries no line)
    events += process_events(
        world, [StatusEvent(mon.id, "blind", 1, message=False)], rng
    )
    if mon.mdata is not None and resists_poison(mon):
        return events  # C 1150-1151: resistant -- no damage
    # C 1131: monstseesu(M_SEEN_POISON) -- the sighting log
    from .events import SeenResEvent
    from .mondata import M_SEEN_POISON

    events += process_events(world, [SeenResEvent(learn=True, mask=M_SEEN_POISON)], rng)
    # C 1152-1160: rnd(dam) + 5 through the damage choke point
    dam = _rn2(rng, dam) + 5
    events += process_events(world, [_damage_intent(mon.id, dam)], rng)
    return events


# ============================================================
# The expiry (C: expire_gas_cloud)
# ============================================================


def expire_gas_cloud(world: World, reg: GasCloud) -> bool:
    """C: expire_gas_cloud (region.c 1046-1087) -- the cloud's last
    turn.  A thick cloud (damage >= 5) dissipates a LITTLE first: the
    damage halves, the ttl resets to 2 and the cloud stays (C returns
    "still there", FALSE); the port marks ``dissipated`` so the step
    runs once.  Returns C's answer: True = the cloud is GONE (the
    caller removes it), False = it stays.

    The gone cloud's two-pass unblock walk collapses to the vision
    recalc (the port recomputes vision from scratch); the seen-square
    tally it produces rides the gg.gas_cloud_diss_* flags C's
    run_regions tail (460-470) reads -- the port returns them through
    ``run_regions``'s own tail instead."""
    if reg.damage >= 5 and not reg.dissipated:
        # C 1055-1062: dissipate a little first
        reg.damage //= 2
        reg.ttl = 2
        reg.dissipated = True
        return False  # "still there" -- C returns FALSE
    # C 1064-1084: the unblock passes collapse to the recalc; the
    # seen tally feeds run_regions' dissipation summary
    from .vision import can_see, vision_recalc

    hero = world.hero
    for pos in sorted(reg.squares):
        if pos == hero.pos:
            world.gas_cloud_diss_within = True
        elif can_see(world, pos):
            world.gas_cloud_diss_seen += 1
    vision_recalc(world)
    return True  # it's gone -- the caller frees it


# ============================================================
# The per-turn driver (C: run_regions)
# ============================================================


def run_regions(world: World, rng) -> List[Event]:
    """C: run_regions (region.c 413-458 + the dissipation summary
    tail 460-470) -- the per-turn upkeep of every region on the level.

    The port's order: the gg.gas_cloud_diss_* flag reset (C 419-421),
    the backward expire pass (C 425-431, ttl == 0), then the ageing +
    effect pass (C 433-458): the ttl decrements, the hero-in-cloud
    call, and the monster walk -- C iterates its per-region monster
    list; the port scans the cloud's squares for live non-hero actors
    instead (membership follows position for free, the named skip
    above).  ``rng`` is threaded for the cloud dice.  A hero who dies
    in the cloud stops the walk (C's moveloop ends the turn the same
    way).  The tail is C's dissipation summary (460-470): the
    within-line for the hero's own cloud, else the seen-count line
    (C's count-plural vtense family -- the standing approximation: one
    line, no number)."""
    events: List[Event] = []
    # C 419-421: reset the messaging variables
    world.gas_cloud_diss_within = False
    world.gas_cloud_diss_seen = 0
    # the expire pass (C does it backward because the array shrinks)
    for reg in reversed(list(world.regions)):
        if reg.ttl == 0:
            gone = True
            if isinstance(reg, GasCloud):
                gone = expire_gas_cloud(world, reg)
            if gone:
                world.regions.remove(reg)
    # the ageing + effect pass.  C 436: `if (ttl > 0) ttl--;` -- the
    # ageing pass DOES decrement a ttl the expire pass just reset to 2
    # (C's "here's the trick" reset survives one turn less than it
    # reads); the port keeps C's arithmetic exactly.
    for reg in list(world.regions):
        if reg.ttl > 0:
            reg.ttl -= 1
        if not isinstance(reg, GasCloud):
            # C's non-gas region kinds (the force fields and friends)
            # are unported; a hand-built plain Region only ages
            continue
        hero = world.hero
        if hero.alive and reg.contains(hero.pos):
            events += inside_gas_cloud(world, reg, hero.id, rng)
        if not hero.alive:
            continue
        for pos in sorted(reg.squares):
            mon = world.monster_at(pos)
            if mon is None or mon.is_hero or not mon.alive:
                continue
            events += inside_gas_cloud(world, reg, mon.id, rng)
    # C 460-470: the dissipation summary
    if world.gas_cloud_diss_within:
        events.append(MessageEvent("The gas cloud around you dissipates."))
    elif world.gas_cloud_diss_seen:
        events.append(MessageEvent("A gas cloud dissipates."))
    return events
