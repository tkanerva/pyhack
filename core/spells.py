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
   the turn and HALF the energy (C: `u.uen -= *energy / 2`,
   spelleffects_check 1371-1378) and no book page (3.x: the page is
   used up after a successful cast)
3. the cast: the "you cast" line, the effect, the energy drain, the
   page

Simplifications (documented, not bugs):

- percent_success is lifted whole (PLAN-ITEMS phase D, spell.c
  2172-2292): the role table (core.role.ROLES[world.hero_role]), the
  ACURR stat, the gear arms (core.worn.which_armor /
  core.attrib._worn_otyp + is_metallic), the shield weight and the
  spell-skill term (You.skills).  skill_based_spellbook_id (863-906)
  and spell_skilltype (855-859) land with it; the fizzle spends HALF
  the energy (spell.c 1371-1378), not none.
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

  SKIP: spell.c 786-815 -- needs wizard -- dowizcast (the wizard-mode cast-any-spell menu)
  SKIP: spell.c 2020-2168 -- needs spell-menu -- dovspell / dospellmenu (the interactive cast menu; the port casts by book id)
  (percent_success + skill_based_spellbook_id landed -- PLAN-ITEMS phase D)
  (rejectcasting + docast + the 5.0 spells landed -- PLAN-ITEMS phase D;
   dowizcast stays a wizard-token skip: the #wizcast menu has no
   interactive equivalent in the port yet)
  (the aimed spells landed -- PLAN-ITEMS phase D2: spell_aim_step /
   can_center_spell_location / display_spell_target_positions /
   throwspell / tport_spell, over core.getpos; the fireball's skilled
   arm asks the COORD question and bursts at the picked square)
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from enum import IntEnum

import math
from .attrib import A_INT, A_WIS, exercise, _worn_otyp
from .energy import drain_energy, spell_lev_pw
from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .invent import consume_obj_charge, useup
from .objects import (
    Material,
    ObjClass,
    ObjType,
    Skill,
    W_ARMG,
    W_ARMH,
    W_ARMF,
    W_ARMS,
    object_type,
)
from .role import ROLES
from .hacklib import distmin
from .rules import current_ability, heal, process_events, roll, run_effects
from .types import (
    DamageType,
    Direction,
    DoorMask,
    Item,
    Monster,
    ObjectType,
    Pos,
    SpellMem,
    SpellType,
    TerrainType,
    is_stwall,
    ZapEffect,
    World,
    you,
)
from .weapon import (
    P_BASIC,
    P_EXPERT,
    P_GRAND_MASTER,
    P_ISRESTRICTED,
    P_MASTER,
    P_SKILLED,
    P_UNSKILLED,
    use_skill,
)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .getpos import GetposResult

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
    SpellType.PROTECTION: 1,  # C: the SPE_PROTECTION row (level 1)
    SpellType.CHAIN_LIGHTNING: 2,  # C: the SPE_CHAIN_LIGHTNING row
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
    SpellType.PROTECTION: int(ObjType.SPE_PROTECTION),
    SpellType.CHAIN_LIGHTNING: int(ObjType.SPE_CHAIN_LIGHTNING),
}


# C: spell.c 909-936 -- the chain lightning queue.  Directions are
# the C movementdirs order (hack.h 639-648, minus DIR_DOWN / DIR_UP):
# 0 W, 1 NW, 2 N, 3 NE, 4 E, 5 SE, 6 S, 7 SW.
CHAIN_LIGHTNING_LIMIT = 100
_CL_XDIR = (-1, -1, 0, 1, 1, 1, 0, -1)
_CL_YDIR = (0, -1, -1, -1, 0, 1, 1, 1)


def _cl_pos_ok(world: World, x: int, y: int) -> bool:
    """C: CHAIN_LIGHTNING_POS (spell.c 922-925): in bounds, and
    (SPACE_POS -- typ > DOOR -- or POOL / MOAT / DRAWBRIDGE_UP /
    LAVAPOOL), or a door that is neither closed nor locked."""
    if not world.map.in_bounds((x, y)):
        return False
    tile = world.map.tile_at((x, y))
    typ = int(tile.typ)
    if typ > int(TerrainType.DOOR) or typ in (
        int(TerrainType.POOL),
        int(TerrainType.MOAT),
        int(TerrainType.DRAWBRIDGE_UP),
        int(TerrainType.LAVAPOOL),
    ):
        return True
    if tile.typ == TerrainType.DOOR and not (
        tile.door_mask & (DoorMask.CLOSED | DoorMask.LOCKED)
    ):
        return True
    return False


def _cl_monster_at(world: World, x: int, y: int):
    """C: m_at(x, y) -- the monster on the square, hero excluded."""
    mon = world.monster_at((x, y))
    if mon is not None and mon.id == world.hero.id:
        return None
    return mon


def _cl_elec_resistant(world: World, mon) -> bool:
    """C: resists_elec(mon) || defended(mon, AD_ELEC) -- the port's
    resistance choke (rules.resists, DamageType.LIGHTNING) stands in
    for both (defended needs mon-worn-gear; named in zap.py)."""
    from .rules import resists

    return resists(mon, DamageType.LIGHTNING, world)


def _propagate_chain_lightning(world: World, queue, zap, rng, events):
    """C: propagate_chain_lightning (spell.c 951-1000) -- step one
    square forward, then enqueue unless the square is invalid, the
    monster is peaceful, the queue is full, or the zap is out of
    power; a vulnerable hit refuels strength to 3, a resistant hit
    zeroes it, and a last square with no monster and no strength is
    discarded.  The tmp_at() draw is display-only and dropped."""
    zap = list(zap)
    zap[1] += _CL_XDIR[zap[0]]
    zap[2] += _CL_YDIR[zap[0]]
    if len(queue) >= CHAIN_LIGHTNING_LIMIT:
        return
    if not _cl_pos_ok(world, zap[1], zap[2]):
        return
    mon = _cl_monster_at(world, zap[1], zap[2])
    if mon is not None and mon.mpeaceful:
        return
    if mon is not None and not _cl_elec_resistant(world, mon):
        zap[3] = 3
    elif mon is not None:
        zap[3] = 0
    if mon is None and not zap[3]:
        return
    for q in queue:
        if q[1] == zap[1] and q[2] == zap[2]:
            return
    queue.append(tuple(zap))


def cast_chain_lightning(world: World, caster: Monster, rng) -> List[Event]:
    """C: cast_chain_lightning (spell.c 1002-1100) -- seed the queue
    from the caster in all eight directions, then drain it: each zap
    damages its monster (zhitm AD_ELEC, 2 dice -- the port's
    _zap_lightning at power 2, C 1041), then propagates forward with
    one less strength, and left / right with strength capped by the
    hit-refuel rule.  Each propagation past a monster past strength
    2 spends one Pw (C 1086-1087).  The uswallow arm (damage the
    engulfer) is a named skip: the port returns no events."""
    # SKIP: spell.c 1009-1011 — needs swallow — cast_chain_lightning's uswallow arm (damage the engulfer)
    if you(caster).uswallow:
        return []
    from .zap import ZapSpec, _zap_lightning
    from .rules import run_effects

    events: List[Event] = []
    queue: List[tuple] = []
    for direction in range(8):
        _propagate_chain_lightning(
            world, queue, [direction, caster.pos[0], caster.pos[1], 2], rng, events
        )
    head = 0
    while head < len(queue):
        delay_tail = len(queue)
        while head < delay_tail:
            zap = list(queue[head])
            head += 1
            mon = _cl_monster_at(world, zap[1], zap[2])
            if mon is not None:
                spec = ZapSpec(effect=ZapEffect.LIGHTNING, power=2, damage_bonus=0)
                _value, effect_events = run_effects(
                    world, _zap_lightning(world, caster, mon, spec, rng), rng
                )
                events += effect_events
                events.append(StatusEvent(mon.id, "wake", 0))
            if not zap[3]:
                continue
            zap[3] -= 1
            _propagate_chain_lightning(world, queue, zap, rng, events)
            if zap[3] < 2:
                zap[3] = 0
            elif you(caster).uen > 0:
                you(caster).uen -= 1
            zap[0] = (zap[0] + 7) % 8  # DIR_LEFT
            _propagate_chain_lightning(world, queue, zap, rng, events)
            zap[0] = (zap[0] + 2) % 8  # DIR_RIGHT2
            _propagate_chain_lightning(world, queue, zap, rng, events)
    return events


def cast_protection(world: World, caster: Monster, rng) -> List[Event]:
    """C: cast_protection (spell.c 1103-1177) -- the SPE_PROTECTION
    AC bonus: ``gain = loglev - uspellprot / (4 - min(3, natac))``,
    where loglev is log2(ulevel)+1 and natac is the natural AC
    factored back out of uspellprot, scaled by (10 - natac) / 10.
    A positive gain adds to uspellprot, sets uspmtime (20 for an
    expert in the protection school, else 10) and seeds usptime when
    unset; a zero-or-negative gain is the "skin feels warm" arm.
    C's hcolor(NH_GOLDEN) shimmer line is the only display half --
    the port renders the atmosphere as a plain named skip, but the
    gain / timer arithmetic is whole."""
    from .worn import uac

    natac = uac(world, caster) + you(caster).uspellprot
    loglev = 0
    lvl = you(caster).ulevel
    while lvl:
        loglev += 1
        lvl //= 2
    natac = (10 - natac) // 10  # convert to positive and scale down
    gain = loglev - you(caster).uspellprot // (4 - min(3, natac))
    events: List[Event] = []
    if gain > 0:
        if not caster.blind:
            if you(caster).uspellprot:
                events.append(
                    MessageEvent("The golden haze around you becomes more dense.")
                )
            else:
                events.append(
                    MessageEvent(
                        "The air around you begins to shimmer with golden haze."
                    )
                )
        you(caster).uspellprot += gain
        prot_skill = _hero_skill(world, spell_skilltype(int(ObjType.SPE_PROTECTION)))
        you(caster).uspmtime = 20 if prot_skill == P_EXPERT else 10
        if not you(caster).usptime:
            you(caster).usptime = you(caster).uspmtime
    else:
        events.append(MessageEvent("Your skin feels warm for a moment."))
    return events


def spell_backfire(world: World, caster: Monster, spell_otyp: int, rng) -> List[Event]:
    """C: spell_backfire (spell.c 1180-1217) -- attempting to cast a
    forgotten spell: a rn2(10) lottery over confusion / stun splits,
    durations scaled by (spellev + 1) * 3 and added to the existing
    counters (C 1188-1193's 3.6.0 increase-instead-of-override rule).
    Returns the StatusEvent intents for the caller to process."""
    from .rules import apply_confusion, apply_stun

    duration = (object_type(spell_otyp).oc2 + 1) * 3
    old_stun = caster.stunned
    old_conf = caster.confused
    roll = _rn2(rng, 10)
    events: List[Event] = []
    if roll <= 3:
        events += apply_confusion(world, caster.id, old_conf + duration, talk=False)
    elif roll <= 6:
        events += apply_confusion(
            world, caster.id, old_conf + 2 * duration // 3, talk=False
        )
        events += apply_stun(world, caster.id, old_stun + duration // 3, talk=False)
    elif roll <= 8:
        events += apply_stun(world, caster.id, old_stun + 2 * duration // 3, talk=False)
        events += apply_confusion(
            world, caster.id, old_conf + duration // 3, talk=False
        )
    else:
        events += apply_stun(world, caster.id, old_stun + duration, talk=False)
    return events


def rejectcasting(world: World) -> Optional[str]:
    """C: rejectcasting (spell.c 686-708) -- the casting refusal
    before a spell is picked: Stunned, then (can_chant, a named
    skip -- the port has no chant state), then no free hand (and no
    quarterstaff).  Returns the refusal message, or None when casting
    may proceed (C's TRUE/FALSE)."""
    from .engrave import freehand
    from .objects import W_WEP

    hero = world.hero
    if hero.stunned > 0:
        return "You are too impaired to cast a spell."
    # SKIP: spell.c 693 — needs chant — can_chant(&gy.youmonst) (the port has no chant state)
    wep = _worn_otyp(hero, W_WEP)
    if not freehand(world) and wep != int(ObjType.QUARTERSTAFF):
        return "Your arms are not free to cast!"
    return None


def docast(world: World, rng) -> List[Event]:
    """C: docast (spell.c 818-829) -- the #cast command: pick a
    memorised spell out of svs.spl_book[] (the port's You.spells,
    via spell_idx / known_spells) and cast it (spelleffects
    FALSE/FALSE).  The interactive getspell menu is the spell-menu
    token's skip; this entry takes the first castable memorised
    spell, and the rejectcasting refusal comes first (C 726)."""
    refusal = rejectcasting(world)
    if refusal is not None:
        return [MessageEvent(refusal)]
    if num_spells(world) == 0:
        return [MessageEvent("You don't know any spells right now.")]
    for entry in you(world.hero).spells:
        if entry is not None and entry.known > 0:
            book_id = _find_memorised_book(world, entry.sp_otyp)
            if book_id is not None:
                return cast_spell(world, world.hero.id, book_id, None, rng)
            # no book in hand: the memorised cast has no book to spend
            return [MessageEvent("You don't have such a book.")]
    return [MessageEvent("You don't know any spells right now.")]


def _find_memorised_book(world: World, sp_otyp: int) -> Optional[str]:
    """The id of the spellbook otyp in the hero's pack, or None."""
    for item in world.hero.inventory:
        if item.otyp == sp_otyp and item.otype == ObjectType.BOOK:
            return item.id
    return None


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


def spell_skilltype(otyp: int) -> int:
    """C: spell_skilltype (spell.c 855-859) -- the spell's skill
    category (``objects[otyp].oc_skill``)."""
    return object_type(otyp).subtyp


def _hero_skill(world: World, skill: int) -> int:
    """C: P_SKILL(skill) -- the hero's skill level in the spell's
    category, read off You.skills (restricted when no skill state is
    present, the pre-skill_init state)."""
    skills = you(world.hero).skills
    if skills is None:
        return P_ISRESTRICTED
    return skills.skill[skill]


# C: spell.c 99-108 -- the metal small-armor interference bonuses.
UARMBON_H = 4  # Metal helmets interfere with the mind
UARMBON_G = 6  # Casting channels through the hands
UARMBON_F = 2  # All metal interferes to some degree


def percent_success(world: World, spell_otyp: int) -> int:
    """C: percent_success (spell.c 2172-2292) lifted whole -- the
    intrinsic ability (the role table + the gear arms) combined with
    the learned ability (ACURR of the role's stat, the level / skill
    difficulty, the shield weight).  ``spell_otyp`` is C's spellid(spell)
    (the spellbook otyp, not the memory slot).  The demo hero (Wizard,
    INT 15, level 1, no gear, no spell skill) lands at 24 for magic
    missile -- NOT the old demo collapse's 78 (the C role / difficulty
    arithmetic is the ground truth)."""
    from .objects import W_ARM, W_ARMC, W_WEP
    from .role import PM_KNIGHT, role_if

    hero = world.hero
    role = ROLES[world.hero_role]
    skilltype = spell_skilltype(spell_otyp)
    # Knights don't get metal armor penalty for clerical spells
    paladin_bonus = role_if(world, PM_KNIGHT) and skilltype == int(Skill.P_CLERIC_SPELL)

    # Calculate intrinsic ability (splcaster)
    splcaster = role.spelbase
    special = role.spelheal
    statused = current_ability(hero, "int" if role.spelstat == A_INT else "wis")

    def _worn(m: int) -> Optional[int]:
        return _worn_otyp(hero, m)

    def _metal(m: int) -> bool:
        from .worn import _row

        otyp = _worn(m)
        row = _row(object_type(otyp)) if otyp is not None else None
        return row is not None and Material.IRON <= row.material <= Material.MITHRIL

    cloak = _worn(W_ARMC)
    shield = _worn(W_ARMS)
    wep = _worn(W_WEP)

    if _metal(W_ARM) and not paladin_bonus:
        splcaster += role.spelarmr // 2 if cloak == int(ObjType.ROBE) else role.spelarmr
    elif cloak == int(ObjType.ROBE):
        splcaster -= role.spelarmr
    if shield is not None:
        splcaster += role.spelshld

    if wep == int(ObjType.QUARTERSTAFF):
        splcaster -= 3  # Small bonus

    if not paladin_bonus:
        if _metal(W_ARMH):
            splcaster += UARMBON_H
        if _metal(W_ARMG):
            splcaster += UARMBON_G
        if _metal(W_ARMF):
            splcaster += UARMBON_F

    if spell_otyp == role.spelspec:
        splcaster += role.spelsbon

    if spell_otyp in (
        int(ObjType.SPE_HEALING),
        int(ObjType.SPE_EXTRA_HEALING),
        int(ObjType.SPE_CURE_BLINDNESS),
        int(ObjType.SPE_CURE_SICKNESS),
        int(ObjType.SPE_RESTORE_ABILITY),
        int(ObjType.SPE_REMOVE_CURSE),
    ):
        splcaster += special

    if splcaster > 20:
        splcaster = 20

    # Calculate learned ability
    chance = 11 * statused // 2
    skill = max(_hero_skill(world, skilltype), P_UNSKILLED) - 1  # unskilled => 0
    spellev = object_type(spell_otyp).oc2
    difficulty = (spellev - 1) * 4 - (skill * 6 + you(hero).ulevel // 3 + 1)
    if difficulty > 0:
        chance -= math.isqrt(900 * difficulty + 2000)
    else:
        learning = 15 * -difficulty // spellev
        chance += min(20, learning)

    if chance < 0:
        chance = 0
    if chance > 120:
        chance = 120

    if (
        shield is not None
        and object_type(shield).weight > object_type(ObjType.SMALL_SHIELD).weight
    ):
        if spell_otyp == role.spelspec:
            chance //= 2
        else:
            chance //= 4

    chance = chance * (20 - splcaster) // 15 - splcaster
    return max(0, min(100, chance))


def skill_based_spellbook_id(world: World) -> None:
    """C: skill_based_spellbook_id (spell.c 863-906) -- wizards learn
    what spellbooks look like based on their skill in the spell's
    school: every SPBOOK row at or below the skill's known-up-to
    level is discovered (name half only -- no wisdom exercise, no
    encountered mark).  Paupers need more skill: unskilled maps to
    level 0 for them, 1 otherwise."""
    from .o_init import discover_object
    from .role import PM_WIZARD, role_if

    if not role_if(world, PM_WIZARD):
        return
    bases = world.obj_tables.bases
    spbook_class = int(ObjClass.SPBOOK)
    for booktype in range(bases[spbook_class], bases[spbook_class + 1]):
        skill = spell_skilltype(booktype)
        if skill == int(Skill.P_NONE):
            continue
        level = _hero_skill(world, skill)
        if level == P_BASIC:
            known_up_to_level = 3
        elif level == P_SKILLED:
            known_up_to_level = 5
        elif level in (P_EXPERT, P_MASTER, P_GRAND_MASTER):
            known_up_to_level = 7
        else:  # P_UNSKILLED / P_ISRESTRICTED
            known_up_to_level = 0 if you(world.hero).uroleplay.pauper else 1
        if object_type(booktype).oc2 <= known_up_to_level:
            discover_object(world.obj_tables, booktype, True, False, False)


# ------------------------------------------------------------
# The aimed spells (C: spell.c 1606-1757, PLAN-ITEMS phase D2)
# ------------------------------------------------------------
#
# C's throwspell is the getpos ask behind the fireball / cone-of-cold
# skilled arm (spelleffects 1422-1452): pick a square within 10 moves
# that can_center_spell_location accepts, walk the Bresenham path
# through spell_aim_step, and the blast drops at the square the walk
# reached (u.dx / u.dy -- the port's throwspell returns the drop
# square as data, and the caller carries it).  The port has no
# `uinwater` state (the standing `uinwater` token -- the two water
# gates collapse to the constant False, exactly the house precedent
# for the Is_waterlevel arm in zap.py) and no water levels, so both
# opening gates are unreachable here; the swallow / mind-lock / wall
# arms and the exercise(A_WIS, FALSE) abuse are live.
#
# display_spell_target_positions has no window layer to draw on, so
# its observable is the highlight SET (the squares
# can_center_spell_location accepts, minus the hero's own), kept on
# World.getpos_state.spell_target_set for the front-end to draw.
# throwspell installs it through getpos_sethilite exactly as C does,
# and getpos_refresh clears it (the DISP_END arm).


def _isok(world: World, x: int, y: int) -> bool:
    """C: isok (cmd.c 4334-4338) -- x is 1..COLNO-1 (column 0 is the
    never-drawn left edge), y is 0..ROWNO-1."""
    return 1 <= x <= world.map.width - 1 and 0 <= y <= world.map.height - 1


def spell_aim_step(world: World, x: int, y: int) -> bool:
    """C: spell_aim_step (spell.c 1606-1615) -- walk_path's callback
    for the aimed blast: the square must be isok and a ZAP_POS
    (typ >= POOL) square, or an open DOOR (the closed / locked / secret
    arms are !ZAP_POS and stop the walk)."""
    if not _isok(world, x, y):
        return False
    tile = world.map.tile_at((x, y))
    # C's IS_DOOR covers DOOR and SDOOR (both secret-door arms need
    # D_ISOPEN to pass; DOOR is ZAP_POS anyway, so the clause only
    # ever bites the SDOOR)
    return tile.typ >= TerrainType.POOL or (
        tile.typ in (TerrainType.DOOR, TerrainType.SDOOR)
        and bool(tile.door_mask & DoorMask.ISOPEN)
    )


def can_center_spell_location(world: World, pos: Pos) -> bool:
    """C: can_center_spell_location (spell.c 1618-1624) -- within 10
    moves of the hero, isok, visible, and not a stone / wall square."""
    from .vision import can_see

    return (
        distmin(world.hero.pos, pos) <= 10
        and _isok(world, pos[0], pos[1])
        and can_see(world, pos)
        and not is_stwall(world.map.tile_at(pos).typ)
    )


def display_spell_target_positions(world: World, on_off: bool) -> None:
    """C: display_spell_target_positions (spell.c 1626-1651) -- on:
    highlight every square within 10 of the hero that
    can_center_spell_location accepts, except the hero's own (the
    ``u_at`` skip, so the map stays readable); off: clear the set
    (C's ``tmp_at(DISP_END, 0)``).  The port's display half is the
    highlight SET (World.getpos_state.spell_target_set) -- the window
    layer draws it; the acceptance half is the C predicate whole."""
    if not on_off:
        world.getpos_state.spell_target_set = []
        return
    hx, hy = world.hero.pos
    world.getpos_state.spell_target_set = [
        (hx + dx, hy + dy)
        for dx in range(-10, 11)
        for dy in range(-10, 11)
        if (hx + dx, hy + dy) != (hx, hy)
        and can_center_spell_location(world, (hx + dx, hy + dy))
    ]


def cast_coord_prompt(world: World, book: Item) -> Optional[str]:
    """C: the skilled fireball / cone-of-cold arm's aim prompt
    (spell.c 1421-1422 / 1668, ``"Where do you want to cast the
    spell?"``), or None when this book does not ask.

    Only FIREBALL asks through throwspell in the port's current
    scope (cone-of-cold keeps its beam arm -- see the module
    docstring's simplification note); the gate is the same skill
    test cast_spell runs: the hero's fireball-school skill at
    P_SKILLED or above.  A PURE helper both front-ends call after
    getobj chose the book, so both ask the same line and the
    GetposResult rides CastCommand.coord (the
    ``scrolls.scroll_coord_prompt`` precedent)."""
    if book.spell_type != SpellType.FIREBALL:
        return None
    hero = world.hero
    if not hero.is_hero:
        return None
    if _hero_skill(world, spell_skilltype(SPELL_OTYP[SpellType.FIREBALL])) < P_SKILLED:
        return None
    return "Where do you want to cast the spell?"


def throwspell(
    world: World, coord: Optional["GetposResult"] = None, rng=None
) -> Tuple[List[Event], Optional[Pos]]:
    """C: throwspell (spell.c 1654-1702) -- choose the location where
    an aimed spell takes effect.  Returns ``(events, drop)``: ``drop``
    is the square the blast takes effect at (C's u.dx / u.dy), or None
    when the aim fails (C's return 0).

    The interactive half: the front-end asks the COORD question with
    the hilite callbacks installed (``getpos_sethilite``), so
    ``coord`` is the GetposResult the player answered -- the
    ``ReadCommand.coord`` precedent (the scrolls' explosion centre).
    A failed ask (``coord`` None, or its result < 0 -- C's ESC) is
    the silent return 0.  The opening water gates are the constant
    False (the port has no uinwater / water levels), so they do not
    appear here.

    The gates, in C's order, after the prompt: distmin > 10
    ("The spell dissipates over the distance!"), swallowed ("The
    spell is cut short!" + exercise(A_WIS, FALSE) -- the turn still
    counts, hence drop None but the caller knows the aim ran), the
    mind-lock arm (an unseen, unspotted square or a stone wall --
    "Your mind fails to lock onto that location!"), then walk_path
    through spell_aim_step, which may stop the blast short of the
    picked square (a wall the path crosses)."""
    from .getpos import getpos_sethilite
    from .throw import walk_path
    from .vision import can_see

    hero = world.hero
    hx, hy = hero.pos
    # C: getpos_sethilite(display_spell_target_positions,
    #                    can_center_spell_location)
    getpos_sethilite(
        world,
        lambda on_off: display_spell_target_positions(world, on_off),
        lambda x, y: can_center_spell_location(world, (x, y)),
    )
    if coord is None or not coord.ok:
        return [], None
    target = (coord.x, coord.y)
    if distmin(hero.pos, target) > 10:
        return [MessageEvent("The spell dissipates over the distance!")], None
    if you(hero).uswallow:
        events: List[Event] = [MessageEvent("The spell is cut short!")]
        events += exercise(world, A_WIS, False, rng)
        return events, None
    monster = world.monster_at(target) if _isok(world, target[0], target[1]) else None
    if (
        target != hero.pos
        and not can_see(world, target)
        and (monster is None or not _canspotmon(world, monster))
    ) or (
        _isok(world, target[0], target[1]) and is_stwall(world.map.tile_at(target).typ)
    ):
        return [MessageEvent("Your mind fails to lock onto that location!")], None
    drop = walk_path(hero.pos, target, lambda x, y: spell_aim_step(world, x, y))
    return [], drop


def _canspotmon(world: World, monster: Monster) -> bool:
    """C: canspotmon (monst.c) -- the hero can spot the monster: it is
    in sight (cansee) and not invisible-to-the-hero.  The port's
    visibility gate is can_see; the invisibility half has no live
    reader yet (the `invis` token), so the gate is the can_see half,
    documented, not the whole C predicate."""
    from .vision import can_see

    return can_see(world, monster.pos)


# C: teleport.c 996-1023 / spell.c 1706-1757 -- the wizard-mode ^T
# tport_spell hide / ADD pair.  The port's spell memory is
# You.spells (a list of Optional[SpellMem], empty slots None --
# C's spellid(i) == NO_SPELL); the saved hidden spell rides
# _tport_hideaway (the C file-static), and the return values are
# C's NOOP_SPELL / HIDE_SPELL / ADD_SPELL / UNHIDESPELL /
# REMOVESPELL constants.  The teleport-away book's level is
# SpellType.TELEPORT's SPELL_LEVELS row (the port's oc_level
# analogue; the object table's row is the same data).
NOOP_SPELL = 0
HIDE_SPELL = 1
ADD_SPELL = 2
UNHIDESPELL = 3
REMOVESPELL = 4

_tport_hideaway: Dict[str, object] = {"spell": None, "index": -1}


def tport_spell(world: World, what: int) -> int:
    """C: tport_spell (spell.c 1706-1757) -- add / hide / remove /
    unhide teleport-away on the hero's spell memory, on behalf of
    dotelecmd's wizard-mode menu.  The scan is C's: the first slot
    whose sp_id is teleport-away or empty (the ``MAXSPELL``-full
    impossible is unreachable while ``len(You.spells)`` is the
    MAXSPELL).  The hide stores the slot's SpellMem (with its
    retention) and blanks it; the ADD writes a KEEN teleport-away
    into an empty slot; remove / unhide restore the saved entry.
    The returned value is the operation needed to reverse the
    change (C's contract)."""
    hero = world.hero
    mem = you(hero).spells
    idx = -1
    for i, entry in enumerate(mem):
        if entry is None or entry.sp_id == SpellType.TELEPORT:
            idx = i
            break
    if idx < 0:
        return NOOP_SPELL  # C: impossible("tport_spell: spellbook full")
    entry = mem[idx]
    if entry is None:
        if what in (HIDE_SPELL, REMOVESPELL):
            _tport_hideaway["index"] = -1
        elif what == UNHIDESPELL:
            saved = _tport_hideaway["spell"]
            saved_idx = _tport_hideaway["index"]
            assert isinstance(saved, SpellMem) and isinstance(saved_idx, int)
            mem[saved_idx] = saved
            _tport_hideaway["index"] = -1
        elif what == ADD_SPELL:
            _tport_hideaway["spell"] = entry
            _tport_hideaway["index"] = idx
            mem[idx] = SpellMem(
                sp_id=SpellType.TELEPORT,
                sp_lev=SPELL_LEVELS[SpellType.TELEPORT],
                sp_otyp=SPELL_OTYP[SpellType.TELEPORT],
                known=KEEN,
            )
            return REMOVESPELL
    else:  # entry.sp_id == SpellType.TELEPORT
        if what in (ADD_SPELL, UNHIDESPELL):
            _tport_hideaway["index"] = -1
        elif what == REMOVESPELL:
            # the ADD arm saved the empty slot itself (None is the
            # port's NO_SPELL), so the restore writes it back verbatim
            saved = _tport_hideaway["spell"]
            assert saved is None or isinstance(saved, SpellMem)
            mem[idx] = saved
            _tport_hideaway["index"] = -1
        elif what == HIDE_SPELL:
            _tport_hideaway["spell"] = entry
            _tport_hideaway["index"] = idx
            mem[idx] = None
            return UNHIDESPELL
    return NOOP_SPELL


def _fireball(world: World, caster: Monster, rng) -> List[Event]:
    """The fireball's blast, centred on the caster's square (C: the
    SPE_FIREBALL explode reduced to the established simplification):
    everything adjacent to the caster takes 1d6 fire.  The dice are
    rolled per victim, in actor order.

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


def _fireball_burst(world: World, drop: Pos, rng) -> List[Event]:
    """C: the SPE_FIREBALL explode at the picked square (spell.c
    1426-1451, the throwspell arm): the blast walks ``rnd(8) + 1``
    centres, each offset ``rnd(3) - 2`` from the previous, bouncing
    back to the picked centre when the offset leaves the map / sight
    / a stone wall (or the hero is swallowed); the square under each
    centre takes 1d6 fire (the demo's flat die -- C's
    ``explode(... otyp - SPE_MAGIC_MISSILE + 10 ...)`` damage table
    is the fireball's own radius arm, out of the demo's scope; the
    blast's SHAPE -- the centre walk and its bounces -- is C's).

    PLAN-ZAP-PURE: DamageEvent INTENTS, applied once by the closing
    process_events."""
    from .vision import can_see

    events: List[Event] = []
    hit_anyone = False
    centre = drop
    steps = roll(rng, 8) + 1  # C: n = rnd(8) + 1 (spell.c 1425)
    for _ in range(steps):
        target = (centre[0] + roll(rng, 3) - 2, centre[1] + roll(rng, 3) - 2)
        if (
            not _isok(world, target[0], target[1])
            or not can_see(world, target)
            or is_stwall(world.map.tile_at(target).typ)
            or you(world.hero).uswallow
        ):
            target = centre
        hit = world.monster_at(target)
        if hit is not None and not hit.is_hero and hit.alive:
            events.append(
                DamageEvent(
                    target=hit.id,
                    amount=roll(rng, 6),
                    damage_type=DamageType.FIRE,
                    source="spell:fireball",
                )
            )
            hit_anyone = True
        centre = target
    if not hit_anyone:
        events.append(MessageEvent("The fireball bursts harmlessly."))
    return events


def cast_spell(
    world: World,
    caster_id: str,
    book_id: str,
    direction: Optional[Direction],
    rng,
    coord: Optional["GetposResult"] = None,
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
    # a fizzle costs the turn and HALF the energy (spelleffects_check
    # 1371-1378: `u.uen -= *energy / 2`), and no book page
    book_otyp = int(SPELL_OTYP.get(st, 0))
    chance = percent_success(world, book_otyp) if book_otyp else 100
    if rng.randint(1, 100) > chance:
        drain_energy(world, caster_id, cost // 2)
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
        # C: the SPE_FIREBALL skilled arm (spell.c 1421-1452) -- the
        # role skill at P_SKILLED or above asks throwspell for a drop
        # square and bursts there (the explode walk, _fireball_burst);
        # the unskilled arm falls through to the demo's adjacent
        # burst (_fireball).  The front-end asks the COORD question
        # (CastCommand.coord, the ReadCommand precedent) and the
        # cast_spell call carries the answer; a missing answer is
        # the silent ESC refusal.  The drop's blast rides `pending`
        # (intents, applied once by process_events).
        if (
            caster.is_hero
            and _hero_skill(world, spell_skilltype(book_otyp)) >= P_SKILLED
        ):
            aim_events, drop = throwspell(world, coord, rng)
            events += aim_events
            if drop is not None:
                pending += _fireball_burst(world, drop, rng)
            # else: C's throwspell returned 0 -- the aim ran and
            # named why (or the ESC silence); the energy / page
            # below still land, as C drains them after the effect
            # block
        else:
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
                spell_otyp=book_otyp,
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
    elif st == SpellType.PROTECTION:
        # C: SPE_PROTECTION -> cast_protection (spell.c 1103-1177) --
        # the diminishing-returns AC bonus; hero-only (the port's
        # cast_protection reads You), other casters get the else arm
        if caster.is_hero:
            pending += cast_protection(world, caster, rng)
        else:
            events.append(MessageEvent(f"The {spell_name} spell does nothing."))
    elif st == SpellType.CHAIN_LIGHTNING:
        # C: SPE_CHAIN_LIGHTNING -> cast_chain_lightning (951-1100) --
        # the omnidirectional queue walk (D3)
        pending += cast_chain_lightning(world, caster, rng)
    else:
        events.append(MessageEvent(f"The {spell_name} spell does nothing."))

    # the energy drain + the page (C: after the effect)
    drain_energy(world, caster_id, cost)
    # C: spelleffects 1597-1599 -- gain skill for a successful cast
    # (`use_skill(skill, spellev(spell))`; only for the hero, who
    # carries the skill state)
    if caster.is_hero and caster_id == world.hero.id:
        skills = you(caster).skills
        if skills is not None and book_otyp:
            use_skill(skills, spell_skilltype(book_otyp), lev)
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

    The precision follows the hero's skill in the spell's category
    (You.skills via _hero_skill, spell.c 2294-2336): expert 2%,
    skilled 5%, basic 10%, unskilled (and restricted) 25%."""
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
    # C: the precision ladder (2294-2336): expert 2%, skilled 5%,
    # basic 10%, unskilled / restricted 25%
    skill = max(_hero_skill(world, spell_skilltype(entry.sp_otyp)), P_UNSKILLED)
    accuracy = {P_EXPERT: 2, P_SKILLED: 5, P_BASIC: 10}.get(skill, 25)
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


def spell_menu_rows(world: World, mode: SortMode = SortMode.SORTBY_LETTER) -> List[str]:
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
        # C: the fail column is 100 - percent_success
        fail = 100 - percent_success(world, entry.sp_otyp)
        retention = spellretention(world, entry.sp_otyp)
        rows.append(
            f"{name:<20}  {level:2d}   {mnemonic:<12} {fail:3d}% {retention:>9}"
        )
    return rows
