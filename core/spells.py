"""Spell system: cast_spell() -- the caster half of the zap port.

C sources: src/spell.c (`spelleffects()` / `spelleffects_check()` --
the hero cast pipeline) + the shared machinery in core/zap.py (see
there for the C provenance of the whole design).

In C, spelleffects() builds a temporary pseudo spellbook object
(mksobj(spellid), quan 20 so useup() leaves it alone) and hands it to
the SAME weffects() the wands use.  pyhack replaces the pseudo object
with a `ZapSpec`: the caster-side differences -- the Pw cost
(SPELL_LEV_PW), the failure roll (`rnd(100) > percent_success`), the
spell power (`u.ulevel / 2 + 1` dice) and the spell damage bonus
(spell_damage_bonus, the INT/level bonus) -- are computed HERE and
carried as VALUES in the spec; the effect code itself lives in
core.zap.ZAP_EFFECTS, which the wands call with their own specs.

C check order (spelleffects_check -> spelleffects), kept:

1. the energy check (`u.uen < SPELL_LEV_PW(lev)`) -- no time, no draw,
   no charge
2. the failure roll (`rnd(100) > percent_success`) -- a fizzle costs
   the turn but NOT the energy (C: the drain is in spelleffects, after
   the check) and no book page (3.x: the page is used up after a
   successful cast)
3. the cast: the "you cast" line, the effect, the energy drain, the
   page

Simplifications (documented, not bugs):

- percent_success is reduced to the demo: the INT base (C:
  11 * INT / 2) minus the unskilled-caster difficulty growth
  (C: (spellev - 1) * 4), clamped to a percentile -- C's role skill
  tables, encumbrance penalties and spell-specific machinery are
  dropped (the demo hero has no role skill state)
- spell_damage_bonus: the INT/level bonus of C zap.c
  spell_damage_bonus, with the INT <= 9 "never reduce below 1" floor
  dropped (unreachable: the demo hero's INT is fixed)
- the fireball is the demo's documented simplification (everything
  adjacent to the caster, C 5.0's explode() at a distant point has no
  demo equivalent); the C 5.0 cone-of-cold-as-explosion is kept in its
  C 3.x beam form ("a cold stream") so it shares the wand of cold's
  ZapEffect.COLD

PLAN-ITEMS phase C landed the spell MEMORY (the svs.spl_book[] half):
KEEN / SpeKnow / SPELL_OTYP / spell_idx / known_spell / num_spells /
initialspell / force_learn_spell / losespells / spellretention /
age_spells, and the pure menu formatters (SortMode / spell_cmp /
sortspells / spelltypemnemonic / spell_menu_rows).  The book half
(study_book / learn / cursed_book / confused_book / deadbook) lives in
core.scrolls.  What the port's `cast_spell` still does NOT carry: the
interactive cast menu / the cast path / the 5.0 spells / the
aimed-spell targeting.

  SKIP: spell.c 2020-2168 -- needs spell-menu -- dovspell / dospellmenu (the interactive cast menu; the port casts by book id)
  SKIP: spell.c 2172-2292 -- needs spell-skill -- percent_success (the full success ladder; the port's spell_success_chance is the reduced demo form)
  SKIP: spell.c 863-906 -- needs spell-skill -- skill_based_spellbook_id (the role skill table; no role skill state)
  SKIP: spell.c 686-708 -- needs spells -- rejectcasting (the casting refusal; no book state)
  SKIP: spell.c 786-829 -- needs wizard -- dowizcast / docast (the wizard cast; wizard mode only)
  SKIP: spell.c 951-1217 -- needs spells -- propagate_chain_lightning / cast_chain_lightning / cast_protection / spell_backfire (the 5.0 spells; the port's beam spells are the 3.x forms)
  SKIP: spell.c 1606-1757 -- needs spell-targeting -- spell_aim_step / can_center_spell_location / display_spell_target_positions / throwspell / tport_spell (the aimed-spell targeting; the port casts straight)
"""

from __future__ import annotations

from typing import Dict, List, Optional

from enum import IntEnum

from .energy import drain_energy, spell_lev_pw
from .events import DamageEvent, Event, MessageEvent
from .invent import consume_obj_charge, useup
from .objects import ObjType, Skill, object_type
from .rules import heal, process_events, roll, run_effects
from .types import (
    DamageType,
    Direction,
    Item,
    Monster,
    ObjectType,
    SpellMem,
    SpellType,
    ZapEffect,
    World,
    you,
)
from .zap import ZAP_EFFECTS, ZapSpec, zap

HEALING_POWER = 12  # the demo's flat healing (C: the healing spell's rnd)

# C: the spell levels of the objects table (core/objects_data.py, the
# SPELL(name, descr, skill, prob, delay, LEVEL, ...) rows).  The Pw
# cost is level * 5 (energy.spell_lev_pw, C SPELL_LEV_PW).
# TELEPORT is the 3.x self-teleport level (the 5.0 row is the
# targeted SPE_TELEPORT_AWAY); LIGHTNING has no 5.0 row (3.x level).
SPELL_LEVELS: Dict[SpellType, int] = {
    SpellType.MAGIC_MISSILE: 2,
    SpellType.FIREBALL: 4,
    SpellType.CONE_OF_COLD: 4,
    SpellType.LIGHTNING: 4,
    SpellType.SLEEP: 3,
    SpellType.DEATH: 7,
    SpellType.POLYMORPH: 6,
    SpellType.CANCELLATION: 7,
    SpellType.TELEPORT: 3,
    SpellType.HEALING: 1,
}

# C: the spelleffects() "these spells are all duplicates of wand
# effects" group -- the beam spells dispatch onto the SAME ZapEffect
# the wands use (the wand of cold and the cone of cold book are one
# effect, C ZT_COLD / "a cold stream"; the magic missile book runs the
# wand of magic missile's ZT_MAGIC_MISSILE, the striking wand's cousin)
SPELL_ZAPS: Dict[SpellType, ZapEffect] = {
    SpellType.MAGIC_MISSILE: ZapEffect.MAGIC,
    SpellType.CONE_OF_COLD: ZapEffect.COLD,
    SpellType.LIGHTNING: ZapEffect.LIGHTNING,
    SpellType.SLEEP: ZapEffect.SLEEP,
    SpellType.DEATH: ZapEffect.DEATH,
    SpellType.POLYMORPH: ZapEffect.POLYMORPH,
}

# C: the self-targeted spell effects (the spelleffects atme /
# zapyourself paths): the same registry functions, invoked without a
# beam -- the caster is the target (the cancellation spell cancels
# YOUR items, the teleport spell moves YOU)
SELF_ZAPS: Dict[SpellType, ZapEffect] = {
    SpellType.TELEPORT: ZapEffect.TELEPORT,
    SpellType.CANCELLATION: ZapEffect.CANCELLATION,
}

# C: spell.c 17 -- the spell retention period, in turns.  At 10% of
# this value the hero becomes eligible to re-read the spellbook and
# regain 100% retention.
KEEN = 20000


class SpeKnow(IntEnum):
    """C: the spellknowledge enum (include/spell.h 24-29, values
    kept exactly) -- the know-state a spell's retention maps to.

    C's ``known_spell`` answers this from the raw ``spellknow`` count:
    ``k > KEEN / 10`` is Fresh, ``k > 0`` GoingStale, else Forgotten;
    an otyp that is not in memory at all is Unknown."""

    Forgotten = -1  # known but no longer castable
    Unknown = 0  # not yet known
    Fresh = 1  # castable if the various casting criteria are met
    GoingStale = 2  # still castable but nearly forgotten


# C: the spell-memory otyp map -- C's svs.spl_book[i].sp_id IS the
# spellbook otyp (objects[booktype]); the port keeps ``SpellMem.sp_id``
# as the SpellType cast axis and stores the book otyp here for the
# menu's spell_skilltype / spellname lookups and the learn lines.
# LIGHTNING has no 5.0 spellbook row (the 3.x cast axis only), so it
# is deliberately absent -- a lightning spell can never be memorised
# from a book in the port.
SPELL_OTYP: Dict[SpellType, int] = {
    SpellType.MAGIC_MISSILE: int(ObjType.SPE_MAGIC_MISSILE),
    SpellType.FIREBALL: int(ObjType.SPE_FIREBALL),
    SpellType.CONE_OF_COLD: int(ObjType.SPE_CONE_OF_COLD),
    SpellType.SLEEP: int(ObjType.SPE_SLEEP),
    SpellType.DEATH: int(ObjType.SPE_FINGER_OF_DEATH),
    SpellType.POLYMORPH: int(ObjType.SPE_POLYMORPH),
    SpellType.CANCELLATION: int(ObjType.SPE_CANCELLATION),
    SpellType.TELEPORT: int(ObjType.SPE_TELEPORT_AWAY),
    SpellType.HEALING: int(ObjType.SPE_HEALING),
}


def _find_book(world: World, caster_id: str, book_id: str) -> Optional[Item]:
    item = world.items.get(book_id)
    if item is None or item.otype != ObjectType.BOOK or item.carrier != caster_id:
        return None
    return item


def spell_damage_bonus(caster: Monster) -> int:
    """C: spell_damage_bonus (src/zap.c) -- the INT/level damage bonus
    the SPELL side adds to its rolled damage (wands add nothing):

        INT <= 9               -3  (C floors the total at 1 -- the
                                    demo's fixed INT never hits it)
        INT <= 13, or level < 5   0
        INT <= 18               +1
        INT <= 24, or level < 14 +2
        above                   +3
    """
    i, lvl = you(caster).uint, you(caster).ulevel
    if i <= 9:
        return -3
    if i <= 13 or lvl < 5:
        return 0
    if i <= 18:
        return 1
    if i <= 24 or lvl < 14:
        return 2
    return 3


def spell_success_chance(caster: Monster, spell_level: int) -> int:
    """C: percent_success (src/spell.c) reduced to the demo: the INT
    base (C: 11 * INT / 2) minus the difficulty growth of an unskilled
    caster (C: (spellev - 1) * 4, the skill/level terms of C's
    difficulty formula at the demo's fixed values), clamped to a
    percentile.  C's role skill tables, the encumbrance penalties and
    the spell-specific machinery are dropped (the demo hero has no
    role skill state)."""
    chance = you(caster).uint * 11 // 2 - (spell_level - 1) * 4
    return max(0, min(100, chance))


def _fireball(world: World, caster: Monster, rng) -> List[Event]:
    """The demo's fireball (C: the SPE_FIREBALL explode reduced to the
    established simplification): everything adjacent to the caster
    takes 1d6 fire.  The dice are rolled per victim, in actor order.

    PLAN-ZAP-PURE: the damage leaves as DamageEvent INTENTS (the
    closing ``process_events`` applies them exactly once -- the old
    direct ``apply_damage`` call returned an applied DamageEvent that
    the closing pass re-applied, a latent double-damage)."""
    events: List[Event] = []
    hit_anyone = False
    for m in world.actors.values():
        if m.is_hero or not m.alive or m.pos == caster.pos:
            continue
        if abs(m.pos[0] - caster.pos[0]) <= 1 and abs(m.pos[1] - caster.pos[1]) <= 1:
            dmg = roll(rng, 6)
            events.append(
                DamageEvent(
                    target=m.id,
                    amount=dmg,
                    damage_type=DamageType.FIRE,
                    source="spell:fireball",
                )
            )
            hit_anyone = True
    if not hit_anyone:
        events.append(MessageEvent("The fireball bursts harmlessly."))
    return events


def cast_spell(
    world: World, caster_id: str, book_id: str, direction: Optional[Direction], rng
) -> List[Event]:
    """C: the spelleffects() pipeline (see the module docstring for
    the check order): find the book, check the Pw, roll the failure
    check, cast (the effect through the shared ZAP_EFFECTS registry,
    the wand's counterpart), drain the Pw, use a page."""
    book = _find_book(world, caster_id, book_id)
    if book is None:
        return [MessageEvent("You don't have such a book.")]
    if book.spe <= 0:
        return [MessageEvent("The book is blank.")]

    caster = world.actors[caster_id]
    st = book.spell_type or SpellType.MAGIC_MISSILE
    spell_name = st.name.lower().replace("_", " ")
    lev = SPELL_LEVELS.get(st, 1)
    cost = spell_lev_pw(lev)

    # 1. C: spelleffects_check -- `if (*energy > u.uen)` -- no time,
    # no draw, no charge
    if you(caster).uen < cost:
        return [
            MessageEvent(
                "You don't have enough energy to cast that!"
                if caster.is_hero
                else f"{caster.name} doesn't have enough energy!"
            )
        ]

    # C: spelleffects_check -- `if (u.uhunger <= 10)` (the hunger
    # port; the SPE_DETECT_FOOD exception is irrelevant, the demo
    # books carry no such spell) -- no time, no draw, no page
    if you(caster).uhunger <= 10:
        return [
            MessageEvent(
                "You are too hungry to cast that spell."
                if caster.is_hero
                else f"{caster.name} is too hungry to cast that spell."
            )
        ]

    # 2. C: the failure roll -- `rnd(100) > percent_success(spell)` --
    # a fizzle costs the turn, NOT the energy (the drain in C is in
    # spelleffects, after the check) and no book page
    chance = spell_success_chance(caster, lev)
    if rng.randint(1, 100) > chance:
        return [
            MessageEvent(
                "You fail to cast the spell correctly."
                if caster.is_hero
                else f"{caster.name} fails to cast the spell correctly."
            )
        ]

    # 3. the cast.  PLAN-ZAP-PURE: the beam / self paths DRIVE their
    # producers with run_effects and their APPLIED stream rides the
    # final list directly; `pending` carries only the intents the
    # closing process_events still applies (the fireball's damage,
    # the heal).  Feeding an APPLIED DamageEvent back through
    # process_events would apply it a SECOND time (the double-apply
    # this split ends).
    events: List[Event] = [
        MessageEvent(
            f"You cast {spell_name}."
            if caster.is_hero
            else f"{caster.name} casts {spell_name}."
        )
    ]
    pending: List[Event] = []

    if st == SpellType.FIREBALL:
        # area effect (C: the SPE_FIREBALL explode; no direction --
        # the demo's adjacent burst ignores it)
        pending += _fireball(world, caster, rng)
    elif st in SPELL_ZAPS:
        # the beam spells (C: ubuzz(BZ_U_SPELL(...), u.ulevel / 2 + 1)):
        # the power is the caster's level / 2 + 1 dice, the damage
        # bonus the INT/level spell_damage_bonus -- both computed
        # HERE (the caster side), carried in the spec, applied by the
        # shared effect the wands use too
        effect = SPELL_ZAPS[st]
        spec = ZapSpec(
            effect=effect,
            power=you(caster).ulevel // 2 + 1,
            damage_bonus=spell_damage_bonus(caster),
            source=book,
        )
        if direction is None:
            # C: the zapyourself path -- a directional spell cast
            # without a direction hits the caster.  The registry entry
            # is an effect-yielding producer (PLAN-ZAP-PURE): drive it
            # with run_effects and append the APPLIED stream
            spec = ZapSpec(
                effect=effect,
                power=you(caster).ulevel // 2 + 1,
                damage_bonus=spell_damage_bonus(caster),
                source=book,
                noun="spell",
            )
            _value, effect_events = run_effects(
                world, ZAP_EFFECTS[effect](world, caster, caster, spec, rng), rng
            )
            events += effect_events  # applied: rides the stream as-is
        else:
            noun = "ray" if st in (SpellType.SLEEP, SpellType.POLYMORPH) else "spell"
            spec = ZapSpec(
                effect=effect,
                power=you(caster).ulevel // 2 + 1,
                damage_bonus=spell_damage_bonus(caster),
                source=book,
                noun=noun,
            )
            events += zap(world, caster_id, direction, spec, rng)
    elif st in SELF_ZAPS:
        # C: the atme path -- the self effects invoke the shared
        # registry functions directly, the caster as the target.  The
        # registry entries are producers (PLAN-ZAP-PURE): driven with
        # run_effects, the applied stream rides the cast
        effect = SELF_ZAPS[st]
        spec = ZapSpec(effect=effect, source=book)
        _value, effect_events = run_effects(
            world, ZAP_EFFECTS[effect](world, caster, caster, spec, rng), rng
        )
        events += effect_events  # applied: rides the stream as-is
    elif st == SpellType.HEALING:
        # C: the SPE_HEALING potion-effect family (no wand counterpart:
        # caster-side only)
        pending += heal(world, caster_id, HEALING_POWER)
    else:
        events.append(MessageEvent(f"The {spell_name} spell does nothing."))

    # the energy drain + the page (C: after the effect)
    drain_energy(world, caster_id, cost)
    consume_obj_charge(world, caster_id, book)
    if book.spe <= 0:
        useup(world, caster_id, book)
    # PLAN-BREATH decision 5 / PLAN-ZAP-PURE: the registry entries and
    # the walk are PRODUCERS (intents); cast_spell is one of the two
    # hero-side entry points -- it DRIVES them with run_effects (the
    # beam / self paths above, whose APPLIED stream rides `events`
    # untouched) and processes only `pending` (the fireball's damage,
    # the heal) -- exactly once, never the applied stream.
    return events + process_events(world, pending, rng)


# C: docast (spell.c 818-829) picks a *memorised* spell out of
# svs.spl_book[] -- the port's You.spells, written by
# core.scrolls.read_book (the doread study arm).  The hero-side menu
# (`C` / 'c' over the memorised list, C's getspell) is the next wave's
# work; the reader below is the menu's whole data source and is the
# pin's observable that the study landed.
def known_spells(world: World) -> List[SpellType]:
    """C: docast's svs.spl_book[] walk -- the hero's memorised spells,
    in slot order (empty slots skipped; C's spellid(i) == NO_SPELL
    test)."""
    hero = world.hero
    # the walk reads the memory through the accessor (the shape
    # scanner's bare-access rule: a .spells read must sit on a literal
    # you(...) call, never an alias)
    return [m.sp_id for m in you(hero).spells if m is not None]


# ------------------------------------------------------------
# The spell memory (C: svs.spl_book[], spell.c 1762-1827 / 2294-2425)
# ------------------------------------------------------------
#
# C's svs.spl_book[] is a MAXSPELL-slot array of `struct spell`
# (sp_id / sp_lev / sp_know).  The port keeps the same array as
# `You.spells` (a list of Optional[SpellMem], empty slots None);
# C's spellid(i) == NO_SPELL test is the port's `entry is None` test.
# The know-state (C's sp_know, written by incrnknow / decrnknow) is
# SpellMem.known; KEEN (20000) is the full-retention value.


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house rng duck-type)."""
    return rng.rn2(n) if hasattr(rng, "rn2") else rng.randint(0, n - 1)


def _spell_type_of(otyp: int) -> Optional[SpellType]:
    """The SpellType cast axis of a spellbook otyp (the inverse of
    SPELL_OTYP); None when the otyp has no cast axis (the novel, the
    Book of the Dead, blank paper)."""
    for st, o in SPELL_OTYP.items():
        if o == otyp:
            return st
    return None


def spell_idx(world: World, otyp: int) -> int:
    """C: spell_idx (spell.c 2378-2387) -- the memory slot index of
    spell otyp, or -1 (C's UNKNOWN_SPELL) when it is not memorised."""
    mem = you(world.hero).spells
    for i, entry in enumerate(mem):
        if entry is not None and entry.sp_otyp == otyp:
            return i
    return -1


def known_spell(world: World, otyp: int) -> SpeKnow:
    """C: known_spell (spell.c 2362-2375) -- the know-state of spell
    otyp: Fresh while the retention is above KEEN / 10, GoingStale
    while it is above 0, Forgotten at 0, Unknown when not memorised."""
    for entry in you(world.hero).spells:
        if entry is not None and entry.sp_otyp == otyp:
            k = entry.known
            if k > KEEN // 10:
                return SpeKnow.Fresh
            return SpeKnow.GoingStale if k > 0 else SpeKnow.Forgotten
    return SpeKnow.Unknown


def num_spells(world: World) -> int:
    """C: num_spells (spell.c 2416-2425) -- how many spells the hero
    knows (the count of live memory slots)."""
    return sum(1 for entry in you(world.hero).spells if entry is not None)


def initialspell(world: World, otyp: int) -> None:
    """C: initialspell (spell.c 2339-2359) -- learn a spell during
    creation of the initial inventory: the first slot that is empty or
    already this otyp (C's `spellid(i) == NO_SPELL || == otyp` scan),
    filled at KEEN (the hero-initialisation increment; unlike a book
    read, no +1 -- the memory is not yet ticking down)."""
    mem = you(world.hero).spells
    row = object_type(otyp)
    for i, entry in enumerate(mem):
        if entry is None or entry.sp_otyp == otyp:
            st = _spell_type_of(otyp)
            assert st is not None  # the otyp is a real spellbook (it has a cast axis)
            mem[i] = SpellMem(sp_id=st, sp_lev=row.oc2, sp_otyp=otyp, known=KEEN)
            return
    # C: impossible("Too many spells memorized!") -- unreachable while
    # MAXSPELL == len(You.spells)


def force_learn_spell(world: World, otyp: int) -> str:
    """C: force_learn_spell (spell.c 2390-2413) -- learn or refresh
    spell otyp if feasible; return the casting letter or "" (C's
    '\\0').  A blank-paper / Book-of-the-Dead otyp or an already-Fresh
    spell is refused; otherwise the slot is filled (or refreshed) at
    KEEN and the letter answers."""
    if otyp == int(ObjType.SPE_BLANK_PAPER) or otyp == int(
        ObjType.SPE_BOOK_OF_THE_DEAD
    ):
        return ""
    if known_spell(world, otyp) == SpeKnow.Fresh:
        return ""
    mem = you(world.hero).spells
    row = object_type(otyp)
    for i, entry in enumerate(mem):
        if entry is None or entry.sp_otyp == otyp:
            st = _spell_type_of(otyp)
            assert st is not None  # the otyp is a real spellbook (it has a cast axis)
            mem[i] = SpellMem(sp_id=st, sp_lev=row.oc2, sp_otyp=otyp, known=KEEN)
            return chr(ord("a") + i)
    return ""


def losespells(world: World, rng) -> List[Event]:
    """C: losespells (spell.c 1762-1827) -- the scroll-of-amnesia
    spell loss: forget anywhere from zero to all known spells (the
    worse of two draws while confused), a 1-in-7 chance ameliorating a
    multi-spell loss, each forgotten spell's retention zeroed and its
    wisdom abused.  Returns the (empty) event list -- C's losespells
    prints nothing itself; the amnesia scroll's own lines are the
    caller's."""
    from .attrib import A_WIS, exercise

    mem = you(world.hero).spells
    n = num_spells(world)
    if n == 0:
        return []
    # C: nzap = rn2(n + 1); confused -> the worse of two draws
    nzap = _rn2(rng, n + 1)
    hero = world.hero
    if hero.confused > 0:
        i = _rn2(rng, n + 1)
        if i > nzap:
            nzap = i
    # C: `nzap > 1 && !rnl(7)` -- a 1-in-7 chance to ameliorate
    # (the C comment mentions Luck but the code reads none)
    if nzap > 1 and _rn2(rng, 7) == 0:
        nzap = roll(rng, nzap)
    # C: forget nzap of n spells -- the per-candidate chance grows as
    # the candidate pool shrinks; exactly nzap entries are affected
    live = [e for e in mem if e is not None]
    for idx, entry in enumerate(live):
        if nzap <= 0:
            break
        if _rn2(rng, len(live) - idx) < nzap:
            entry.known = 0
            exercise(world, A_WIS, False, rng)  # C: abuse wisdom
            nzap -= 1
    return []


def spellretention(world: World, otyp: int) -> str:
    """C: spellretention (spell.c 2294-2336) -- the spell's retention
    as the menu displays it: "(gone)" below 1 turn, "100%" at or above
    KEEN, else a percentage RANGE whose precision follows the hero's
    skill in the spell's category (expert 2%, skilled 5%, basic 10%,
    unskilled 25%).  Pure formatter (C writes into an outbuf).

    The port has no per-spell skill state yet, so the skill reads
    P_UNSKILLED (the demo's fixed value -- the 25%-interval ladder);
    the skill-dependent precision is the phase-D (percent_success)
    work."""
    entry_slot = spell_idx(world, otyp)
    if entry_slot < 0:
        return "(gone)"
    entry = you(world.hero).spells[entry_slot]
    assert entry is not None
    turnsleft = entry.known
    if turnsleft < 1:
        return "(gone)"
    if turnsleft >= KEEN:
        return "100%"
    # C: percent = (turnsleft - 1) / (KEEN / 100) + 1
    percent = (turnsleft - 1) // (KEEN // 100) + 1
    # C: the unskilled ladder is 25% intervals
    accuracy = 25
    # C: round up to the high end of this range
    percent = accuracy * ((percent - 1) // accuracy + 1)
    return f"{percent - accuracy + 1}%-{percent}%"


def age_spells(world: World) -> None:
    """C: age_spells (spell.c 668-682) -- the per-turn spell-knowledge
    decay: every live slot's retention is decremented (C's decrnknow).
    Called from the hero's moveloop only (the C comment at 672-677:
    the hero's speed / rest / conscious status does not alter the
    loss), so this is hero-only -- core.step's per-turn block calls
    it between tick_hunger and exerchk (the C allmain.c 355-357
    order).  Draw-free."""
    for entry in you(world.hero).spells:
        if entry is not None and entry.known > 0:
            entry.known -= 1


# ------------------------------------------------------------
# The spell menu formatters (C: spell.c 1841-2168, the pure half)
# ------------------------------------------------------------
#
# C's spell menu is an interactive windowport menu (dospellmenu /
# dovspell / spellsortmenu); the port lands the PURE data half -- the
# sort modes, the comparison, the sort and the row formatter -- and
# leaves the interactive menu itself a named skip (the `menu` token's
# standing rows).  The row formatter is the invent.display_inventory
# pattern: a pure function the front-ends render.


class SortMode(IntEnum):
    """C: the spl_sort_types enum (spell.c 1841-1853, values kept
    exactly) -- the spell-menu's sort choices.  SORTRETAINORDER is a
    menu choice rather than a sort (it re-sorts the memory itself)."""

    SORTBY_LETTER = 0
    SORTBY_ALPHA = 1
    SORTBY_LVL_LO = 2
    SORTBY_LVL_HI = 3
    SORTBY_SKL_AL = 4
    SORTBY_SKL_LO = 5
    SORTBY_SKL_HI = 6
    SORTBY_CURRENT = 7
    SORTRETAINORDER = 8


# C: the spl_sortchoices[] menu strings (spell.c 1855-1866)
SPL_SORTCHOICES = (
    "by casting letter",
    "alphabetically",
    "by level, low to high",
    "by level, high to low",
    "by skill group, alphabetized within each group",
    "by skill group, low to high level within group",
    "by skill group, high to low level within group",
    "maintain current ordering",
    "reassign casting letters to retain current order",
)


def spelltypemnemonic(skill: int) -> str:
    """C: spelltypemnemonic (spell.c 831-853) -- the spell category's
    menu mnemonic (attack / healing / divination / enchantment /
    clerical / escape / matter); an unknown category answers "" (C's
    impossible() arm)."""
    return {
        int(Skill.P_ATTACK_SPELL): "attack",
        int(Skill.P_HEALING_SPELL): "healing",
        int(Skill.P_DIVINATION_SPELL): "divination",
        int(Skill.P_ENCHANTMENT_SPELL): "enchantment",
        int(Skill.P_CLERIC_SPELL): "clerical",
        int(Skill.P_ESCAPE_SPELL): "escape",
        int(Skill.P_MATTER_SPELL): "matter",
    }.get(skill, "")


def spell_cmp(world: World, i: int, j: int, mode: SortMode) -> int:
    """C: spell_cmp (spell.c 1869-1921) -- the qsort callback: the
    sort comparison of two memory slots (the spl_orderindx entries)
    under ``mode``.  Returns a negative / zero / positive int like C's
    comparator.  The alphabetical tie-break is C's strcmpi on the
    spell names -- the port has no case-insensitive strcmp, so it
    compares the casefolded names (a documented divergence; the demo
    names are already lower-case, so the two agree on every real
    row)."""
    mem = you(world.hero).spells
    a, b = mem[i], mem[j]
    assert a is not None and b is not None
    rowa = object_type(a.sp_otyp)
    rowb = object_type(b.sp_otyp)
    levl1, levl2 = rowa.oc2, rowb.oc2
    skil1, skil2 = rowa.subtyp, rowb.subtyp
    if mode == SortMode.SORTBY_LETTER:
        return i - j
    if mode == SortMode.SORTBY_LVL_LO:
        if levl1 != levl2:
            return levl1 - levl2
    elif mode == SortMode.SORTBY_LVL_HI:
        if levl1 != levl2:
            return levl2 - levl1
    elif mode == SortMode.SORTBY_SKL_AL:
        if skil1 != skil2:
            return skil1 - skil2
    elif mode == SortMode.SORTBY_SKL_LO:
        if skil1 != skil2:
            return skil1 - skil2
        if levl1 != levl2:
            return levl1 - levl2
    elif mode == SortMode.SORTBY_SKL_HI:
        if skil1 != skil2:
            return skil1 - skil2
        if levl1 != levl2:
            return levl2 - levl1
    elif mode == SortMode.SORTBY_CURRENT:
        return -1 if i < j else (1 if i > j else 0)
    # C: the tie-breaker for most sorts -- alphabetical by spell name
    namea = rowa.name.casefold()
    nameb = rowb.name.casefold()
    return (namea > nameb) - (namea < nameb)


def sortspells(world: World, mode: SortMode) -> List[int]:
    """C: sortspells (spell.c 1926-1972) -- the display order of the
    memorised spells under ``mode``: the sorted list of memory-slot
    indices (C's gs.spl_orderindx).  Pure: it returns the new order
    and does not mutate the memory (C's SORTRETAINORDER half -- which
    re-sorts svs.spl_book[] itself -- is the interactive menu's, a
    named skip).  C's early-outs: SORTBY_CURRENT keeps the order, and
    fewer than two live entries need no sorting."""
    import functools

    mem = you(world.hero).spells
    live = [i for i, e in enumerate(mem) if e is not None]
    if mode == SortMode.SORTBY_CURRENT or len(live) < 2:
        return live

    def _cmp(a: int, b: int) -> int:
        return spell_cmp(world, a, b, mode)

    return sorted(live, key=functools.cmp_to_key(_cmp))


def spell_menu_rows(
    world: World, mode: SortMode = SortMode.SORTBY_LETTER
) -> List[str]:
    """C: dospellmenu's row format (spell.c 2103-2132) -- the spell
    list as the menu / the #showspells dump renders it: one row per
    live memory slot, in ``mode``'s order.  The row is C's
    ``"%-20s  %2d   %-12s %3d%% %9s"`` (the name, the level, the
    category mnemonic, the failure percentage -- C's
    ``100 - percent_success`` -- and the retention).  Pure formatter
    (the invent.display_inventory pattern); the interactive menu is a
    named skip."""
    mem = you(world.hero).spells
    order = sortspells(world, mode)
    rows: List[str] = []
    for slot in order:
        entry = mem[slot]
        assert entry is not None
        row = object_type(entry.sp_otyp)
        name = row.name
        level = row.oc2
        mnemonic = spelltypemnemonic(row.subtyp)
        # C: the fail column is 100 - percent_success; the port's
        # success chance is the reduced demo form
        st = entry.sp_id
        fail = 0 if st is None else 100 - _demo_success_chance(world, st, level)
        retention = spellretention(world, entry.sp_otyp)
        rows.append(
            f"{name:<20}  {level:2d}   {mnemonic:<12} {fail:3d}% {retention:>9}"
        )
    return rows


def _demo_success_chance(world: World, st: SpellType, lev: int) -> int:
    """The demo's success chance (the same formula as
    spell_success_chance, read off the SpellType + level)."""
    chance = you(world.hero).uint * 11 // 2 - (lev - 1) * 4
    return max(0, min(100, chance))
