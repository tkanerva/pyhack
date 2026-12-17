"""The hero hits a monster (port of src/uhitm.c).

The mirror of ``core.mhitu`` (monster hits hero): the pipeline that runs
when the *hero* attacks a monster.  Written to the same pyhack event
model -- the functions here are **producers**: they decide what happened
and emit ``DamageEvent`` / ``MessageEvent`` *intents* without mutating
hit points.  ``rules.process_events`` (the pure functional core) applies
those intents through the state-mutation choke points (``apply_damage``
is the only place an actor loses HP).

Design notes (per the porting guidelines + architecture):

- The target is a runtime ``Monster`` that carries a ``PerMonst``
  (``mon.mdata``) -- its AC and special-attack data come from the
  ``core.monst`` / ``core.mondata`` port.  The hero is ``world.hero``
  (a ``Monster`` with ``is_hero=True``).  The hero attacks bare-handed
  (``damage`` = 1d``damage``), or -- when it wields a weapon -- with the
  demo's melee-weapon subset built on the committed ``core.weapon``
  functions (``hitval`` / ``weapon_hit_bonus`` / ``abon`` for to-hit,
  ``dmgval`` for damage).
- ``step`` routes a hero->monster hit here only when the *defender* has
  ``mdata is not None``; flat-stat demo monsters keep the simple
  ``rules.melee_attack`` path.  Symmetric with the mhitu hook.
- RNG: C's ``rnd(n)`` / ``d(n, x)`` are rolled via the runtime
  ``rng.randint`` duck-type (``_rnd`` / ``_dice``), keeping the module
  deterministic under the existing seeds.  The weapon path reaches
  ``core.weapon`` through the ``_RngLike`` adapter, which rolls over the
  same ``randint`` stream -- determinism is preserved.

Included (implemented and tested):

- ``uhitm`` -- the main entry: with a wielded weapon, the melee-weapon
  attack (below); otherwise the bare-hand attack (roll the to-hit and,
  on a hit, deal the hero's 1d``damage`` as a ``DamageEvent``); on a
  miss, a "You miss." message;
- ``known_hitum`` -- the bare-hand to-hit base (``20 - monster AC``;
  the weapon / skill / ability bonus is added on top by the weapon
  path);
- ``_weapon_attack`` / ``_weapon_hit_bonus`` -- the demo's
  melee-weapon subset: to-hit keeps the repo convention and direction
  (``threshold = 20 - ac + bonus``, hit if ``d20 <= threshold``; a
  positive bonus is easier to hit, as in C's ``find_roll_to_hit`` +
  ``tmp > dieroll`` in uhitm.c), damage is ``weapon.dmgval``;
- ``backstabbable`` -- the pure "can this monster be backstabbed?"
  predicate (the backstab *bonus* is not applied -- subset, below);
- ``hmonas`` -- "is the hero, as a monster, the same type as the
  target?" (always False until the hero can be polymorphed).

STUBs (raise ``NotImplementedError``; the fill-in replaces a stub, not a
call site -- the C API surface stays visible):

- ``hitum`` / ``hmon_hitmon`` and the ``hmon_hitmon_*`` family -- the
  full hit handler beyond the demo's melee-weapon subset (poison,
  silver, jousting, stagger, cleave, ...); the basic weapon hit now
  lives in ``_weapon_attack``;
- ``hitum_cleave`` -- cleaving to adjacent monsters; needs a weapon;
- ``double_punch`` -- two-weapon combat; needs the hero weapon slots;
- ``mhitm_really_poison`` / ``theft_petrifies`` -- poisoned /
  theft-petrify weapons; need the hero weapon;
- ``steal_it`` -- the hero's theft attack against a monster (uhitm.c
  2173-2278; NOT a monster stealing gold -- that is ``stealgold``,
  steal.c, with no port call site yet); needs the theft machinery;
- ``mhitm_mgc_atk_negated`` -- magical-attack negation by the target's
  armor; needs the equipment / ``magic_negation`` machinery;
- ``gulpum`` -- the monster swallows the hero (the hero-side of the
  swallow); needs the swallow machinery (paired with ``mhitu.gulpmu``);
- ``joust`` / ``start_engulf`` / ``end_engulf`` -- riding / engulfment;
  need the steed machinery;
- ``demonpet`` -- a demon pet is summoned; needs the pet machinery;
- ``nohandglow`` / ``mhurtle_to_doom`` / ``first_weapon_hit`` /
  ``shade_aware`` -- the per-instance monster / artifact hooks;
- ``dynamic_multi_reason`` -- the multi-strike reason string; needs the
  xN-attack system.

Named skips -- the deferred surface of the STUBs above (every span
verified against nethack_index/symbols/uhitm.json; the machinery a row
names lands in the wave that fills it, and the row goes with it):

SKIP: uhitm.c 125-185 -- needs prop-system -- erode_armor's full 5-way pick (the port lives in core.worn)
SKIP: uhitm.c 188-327 -- needs weapon-skill -- attack_checks' attack-type filters (the hero-side do_attack) and the two-weapon penalty
SKIP: uhitm.c 330-347 -- needs caitiff -- check_caitiff's cait-siff attack rejection (no caitiff in the subset)
SKIP: uhitm.c 350-359 -- needs paralysis -- mon_maybe_unparalyze's armor-eroded paralysis cure (no paralysis system)
SKIP: uhitm.c 364-427 -- needs weapon-skill -- find_roll_to_hit's weapon-skill roll penalty (the port's _weapon_hit_bonus is the bonus-only subset)
SKIP: uhitm.c 431-443 -- needs pet -- force_attack's hostile-pet attack override
SKIP: uhitm.c 447-583 -- needs attack-table -- do_attack's full attack-form loop (the port's step routes one attack form)
SKIP: uhitm.c 586-646 -- needs attack-table -- known_hitum's skill / weapon / shield roll adjustments (the port returns the 20-AC base only)
SKIP: uhitm.c 650-731 -- needs hero-weapon -- hitum_cleave's cleave damage roll and the adjacent-monster scan
SKIP: uhitm.c 735-754 -- needs hero-weapon -- double_punch's off-hand weapon pick and its hit roll
SKIP: uhitm.c 757-815 -- needs hero-weapon -- hitum's per-attack-form dispatch (the hero weapon port)
SKIP: uhitm.c 818-834 -- needs hero-weapon -- hmon's thrown / applied attack entry (the hero weapon port)
SKIP: uhitm.c 837-882 -- needs hero-weapon -- hmon_hitmon_barehands' damage and the silver-hands roll
SKIP: uhitm.c 884-917 -- needs hero-weapon -- hmon_hitmon_weapon_ranged's thrown-weapon damage
SKIP: uhitm.c 933-1067 -- needs hero-weapon -- hmon_hitmon_weapon_melee's backstab bonus / multi-strike / skill-training tails (the port's _weapon_attack is the subset)
SKIP: uhitm.c 1069-1092 -- needs hero-weapon -- hmon_hitmon_weapon's weapon / handedness dispatch
SKIP: uhitm.c 1094-1116 -- needs hero-weapon -- hmon_hitmon_potion's applied-potion effect
SKIP: uhitm.c 1118-1383 -- needs hero-weapon -- hmon_hitmon_misc_obj's per-object-type hit effects (the biggest single block of the family)
SKIP: uhitm.c 1386-1433 -- needs hero-weapon -- hmon_hitmon_do_hit's damage application and the monster death handling
SKIP: uhitm.c 1435-1507 -- needs hero-weapon -- hmon_hitmon_dmg_recalc's damage recomputation (the enrage / warning / no-damage branches)
SKIP: uhitm.c 1509-1538 -- needs hero-weapon -- hmon_hitmon_poison's poisoned-weapon application
SKIP: uhitm.c 1540-1567 -- needs hero-weapon -- hmon_hitmon_jousting's lance / piercing damage
SKIP: uhitm.c 1569-1585 -- needs hero-weapon -- hmon_hitmon_stagger's target stagger roll
SKIP: uhitm.c 1587-1601 -- needs pet -- hmon_hitmon_pet's hitting-a-pet branch
SKIP: uhitm.c 1603-1634 -- needs splitting -- hmon_hitmon_splitmon's hit-forks-the-monster branch
SKIP: uhitm.c 1636-1660 -- needs hero-weapon -- hmon_hitmon_msg_hit's per-attack-form hit message lines
SKIP: uhitm.c 1662-1699 -- needs hero-weapon -- hmon_hitmon_msg_silver's silver-hit / silver-hands message lines
SKIP: uhitm.c 1701-1730 -- needs hero-weapon -- hmon_hitmon_msg_lightobj's light-fountain / light-em branch
SKIP: uhitm.c 1753-1935 -- needs hero-weapon -- hmon_hitmon's guts: the hitmon-data setup and the whole hmon_hitmon_* family dispatch
SKIP: uhitm.c 1941-1958 -- needs per-instance-monster -- mhurtle_to_doom's hurl-to-doom roll
SKIP: uhitm.c 1962-1989 -- needs hero-weapon -- first_weapon_hit's first-hit bookkeeping (the skill-training flags)
SKIP: uhitm.c 1991-2011 -- needs corpse -- shade_aware's shade item-recognition test
SKIP: uhitm.c 2055-2093 -- needs mdefend -- m_slips_free's slip-free roll (the monster defensive reactions)
SKIP: uhitm.c 2097-2129 -- needs steed -- joust's mounted attack bonus and lance drop
SKIP: uhitm.c 2132-2145 -- needs pet -- demonpet's demon-pet summoning
SKIP: uhitm.c 2147-2165 -- needs hero-weapon -- theft_petrifies' theft-petrifying weapon test
SKIP: uhitm.c 2280-2335 -- needs mhitm-ad -- mhitm_ad_rust's armor-eroding attack
SKIP: uhitm.c 2337-2360 -- needs mhitm-ad -- mhitm_ad_corr's correlation-attack effect
SKIP: uhitm.c 2362-2415 -- needs mhitm-ad -- mhitm_ad_dcay's object-decaying attack
SKIP: uhitm.c 2417-2442 -- needs mhitm-ad -- mhitm_ad_dren's energy-drain attack
SKIP: uhitm.c 2444-2518 -- needs mhitm-ad -- mhitm_ad_drli's life-drain attack
SKIP: uhitm.c 2520-2623 -- needs mhitm-ad -- mhitm_ad_fire's fire attack (the biggest of the breath / touch family)
SKIP: uhitm.c 2625-2681 -- needs mhitm-ad -- mhitm_ad_cold's cold attack
SKIP: uhitm.c 2683-2739 -- needs mhitm-ad -- mhitm_ad_elec's lightning attack
SKIP: uhitm.c 2741-2786 -- needs mhitm-ad -- mhitm_ad_acid's acid attack
SKIP: uhitm.c 2789-2855 -- needs mhitm-ad -- mhitm_ad_sgld's gold-stealing attack (the stealgold path, steal.c)
SKIP: uhitm.c 2858-2955 -- needs mhitm-ad -- mhitm_ad_tlpt's telepor-ation attack
SKIP: uhitm.c 2957-3012 -- needs mhitm-ad -- mhitm_ad_blnd's blinding attack
SKIP: uhitm.c 3014-3096 -- needs mhitm-ad -- mhitm_ad_curs' curse attack
SKIP: uhitm.c 3103-3119 -- needs hero-weapon -- mhitm_really_poison's poisoned-weapon application (paired with hmon_hitmon_poison)
SKIP: uhitm.c 3121-3165 -- needs mhitm-ad -- mhitm_ad_drst's disintegration attack
SKIP: uhitm.c 3167-3303 -- needs mhitm-ad -- mhitm_ad_drin's life-force drain attack
SKIP: uhitm.c 3305-3334 -- needs mhitm-ad -- mhitm_ad_stck's striking attack
SKIP: uhitm.c 3336-3428 -- needs mhitm-ad -- mhitm_ad_wrap's entangling attack
SKIP: uhitm.c 3430-3476 -- needs mhitm-ad -- mhitm_ad_plys' paralysis attack
SKIP: uhitm.c 3478-3522 -- needs mhitm-ad -- mhitm_ad_slee' sleep attack
SKIP: uhitm.c 3525-3600 -- needs mhitm-ad -- mhitm_ad_slim' slime attack
SKIP: uhitm.c 3602-3649 -- needs mhitm-ad -- mhitm_ad_ench' enchantment attack
SKIP: uhitm.c 3651-3687 -- needs mhitm-ad -- mhitm_ad_slow' slow attack
SKIP: uhitm.c 3689-3726 -- needs mhitm-ad -- mhitm_ad_conf' confusion attack
SKIP: uhitm.c 3728-3774 -- needs mhitm-ad -- mhitm_ad_poly' polymorph attack
SKIP: uhitm.c 3776-3805 -- needs mhitm-ad -- mhitm_ad_famn' famine attack
SKIP: uhitm.c 3807-3834 -- needs mhitm-ad -- mhitm_ad_pest' pest attack
SKIP: uhitm.c 3836-3894 -- needs mhitm-ad -- mhitm_ad_deth' death attack
SKIP: uhitm.c 3896-3921 -- needs mhitm-ad -- mhitm_ad_halu' hallucination attack
SKIP: uhitm.c 3923-3942 -- needs mhitm-ad -- do_stone_u's hero stoneing (the medusa / gorgon glare)
SKIP: uhitm.c 3944-3978 -- needs mhitm-ad -- do_stone_mon's monster-side stoneing
SKIP: uhitm.c 3980-4200 -- needs mhitm-ad -- mhitm_ad_phys' physical damage (the biggest of the mhitm_ad_* family: the shade / kick / claw / hug / headbutt arms)
SKIP: uhitm.c 4202-4262 -- needs mhitm-ad -- mhitm_ad_ston' stoning attack
SKIP: uhitm.c 4264-4293 -- needs mhitm-ad -- mhitm_ad_were' wereblood / lycanthrope bite
SKIP: uhitm.c 4295-4385 -- needs mhitm-ad -- mhitm_ad_heal' monster healing attack
SKIP: uhitm.c 4387-4422 -- needs mhitm-ad -- mhitm_ad_stun' stunning attack
SKIP: uhitm.c 4424-4489 -- needs mhitm-ad -- mhitm_ad_legs' leg-wounding attack
SKIP: uhitm.c 4491-4567 -- needs mhitm-ad -- mhitm_ad_dgst' digestion attack
SKIP: uhitm.c 4569-4589 -- needs mhitm-ad -- mhitm_ad_samu' samurai-attack effect
SKIP: uhitm.c 4592-4619 -- needs mhitm-ad -- mhitm_ad_dise' disease attack
SKIP: uhitm.c 4622-4748 -- needs mhitm-ad -- mhitm_ad_sedu' seduction attack
SKIP: uhitm.c 4750-4779 -- needs mhitm-ad -- mhitm_ad_ssex' sex-change attack
SKIP: uhitm.c 4781-4832 -- needs mhitm-ad -- mhitm_adtyping' the attack-type dispatch table
SKIP: uhitm.c 4834-4884 -- needs hero-weapon -- damageum's hero damage application (the monster-hits-you side lives in core.mhitu)
SKIP: uhitm.c 4890-4928 -- needs hero-weapon -- explum's explosion-on-hit effect
SKIP: uhitm.c 4930-4946 -- needs steed -- start_engulf's engulf start (paired with end_engulf)
SKIP: uhitm.c 4948-4955 -- needs steed -- end_engulf's engulf end
SKIP: uhitm.c 4957-5195 -- needs swallow -- gulpum's swallow-the-hero machinery (the biggest of the uhitm.c STUBs, paired with core.mhitu.gulpmu)
SKIP: uhitm.c 5197-5214 -- needs hero-weapon -- missum's miss-handling (the missum message lines)
SKIP: uhitm.c 5217-5243 -- needs mdefend -- m_is_steadfast' steadfastness test (the knockback guard)
SKIP: uhitm.c 5246-5420 -- needs knockback -- mhitm_knockback's hero knockback from a monster hit
SKIP: uhitm.c 5423-5860 -- needs polymorph -- hmonas' full per-type hero-as-monster table (the port returns the pmidx equality only)
SKIP: uhitm.c 5864-6120 -- needs hero-weapon -- passive' the hero's passive defence (the largest single function in uhitm.c)
SKIP: uhitm.c 6126-6195 -- needs hero-weapon -- passive_obj' the object-side passive defences
SKIP: uhitm.c 6200-6276 -- needs mimic -- that_is_a_mimic' the mimic reveal on a hit
SKIP: uhitm.c 6281-6297 -- needs mimic -- stumble_onto_mimic' the mimic stumble
SKIP: uhitm.c 6314-6337 -- needs per-instance-monster -- nohandglow' the no-hand glow clear
SKIP: uhitm.c 6340-6422 -- needs per-instance-monster -- flash_hits_mon' the flash-hits-the-monster effect
SKIP: uhitm.c 6424-6445 -- needs per-instance-monster -- light_hits_gremlin' the gremlin light-drain effect

Simplifications (documented, not bugs):

- The hero attacks once, bare-handed or with the wielded weapon; the
  weapon path is the demo's subset: no backstab bonus, no multi-strike,
  cleave, double-punch, or weapon special effects (poison, silver,
  jousting, ... -- all deferred, above).
- The monster's defensive reactions (``mdefend``: resist, counter-attack,
  slip free) are not modelled here -- a hit simply deals damage.  Those
  come with the per-instance monster model (the mon.c port).
- Because damage is applied by the core *after* the turn's events are
  produced, the hero cannot react to the target dying mid-sequence the
  way C does; a single hero attack has no such sequence, so this is
  unobservable.
"""

from __future__ import annotations

from typing import List, Optional

from .events import DamageEvent, Event, MessageEvent
from .items import wielded_of
from .mondata import is_flyer
from .monst import (
    Attack,
    MZ_LARGE,
    PerMonst,
    S_BLOB,
    S_ELEMENTAL,
    S_EYE,
    S_FUNGUS,
    S_JELLY,
    S_LIGHT,
    S_VORTEX,
)
from .rules import current_ability
from .types import (
    DamageType,
    Monster,
    World,
    you,
)
from .weapon import Skills, abon, dmgval, hitval, weapon_hit_bonus

# ------------------------------------------------------------
# RNG adapters (C rnd/d over the runtime rng.randint duck-type)
# ------------------------------------------------------------


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return rng.randint(1, n)


def _dice(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides (1..x each)."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


class _RngLike:
    """Adapt the runtime ``randint``/``choice`` rng to ``core.weapon``'s
    ``RngLike`` protocol.

    Every draw falls through to the same underlying ``randint`` stream
    this module already rolls through (``rnd(n)`` = ``randint(1, n)``,
    ``d(n, x)`` = n draws of ``randint(1, x)`` -- the same as ``_dice``),
    so determinism under the existing seeds is preserved.
    """

    def __init__(self, rng):
        self._r = rng

    def rnd(self, n: int) -> int:
        return self._r.randint(1, n)

    def rn2(self, n: int) -> int:
        return self._r.randint(0, n - 1)

    def d(self, n: int, x: int) -> int:
        if n <= 0 or x <= 0:
            return 0
        return sum(self._r.randint(1, x) for _ in range(n))


# ------------------------------------------------------------
# To-hit (C: known_hitum)
# ------------------------------------------------------------


def known_hitum(mdat: PerMonst, hero: Monster) -> int:
    """The bare-hand to-hit base: the target number the hero must roll
    (d20) at or under to hit the monster of type ``mdat`` (C:
    known_hitum, uhitm.c 586-646; the port is the 20-AC base only --
    C's skill / weapon / shield roll adjustments are a ledger row).

    This is ``20 - monster AC`` -- the same convention the simple
    ``rules.melee_attack`` path uses.  When the hero wields a weapon,
    ``uhitm`` adds the weapon / skill / ability bonus on top (see
    ``_weapon_hit_bonus``).
    """
    return 20 - mdat.ac


# ------------------------------------------------------------
# Pure predicates
# ------------------------------------------------------------


def backstabbable(mon: Monster) -> bool:
    """True if the monster can be backstabbed (C: backstabbable, uhitm.c 920-931): it does
    not fly, is not large or bigger, and has a normal body (not an
    amorphous / eye / light / vortex form).

    The backstab *bonus* is not applied (demo subset); this predicate is
    provided for the full hero weapon port.
    """
    mdat: Optional[PerMonst] = mon.mdata
    if mdat is None:
        return False
    if is_flyer(mdat):
        return False
    if mdat.msize >= MZ_LARGE:
        return False
    if mdat.mlet in (S_BLOB, S_EYE, S_LIGHT, S_VORTEX, S_JELLY, S_FUNGUS, S_ELEMENTAL):
        return False
    return True


def hmonas(mon: Monster, hero: Monster) -> bool:
    """True if the hero, as a monster, is the same type as ``mon``
    (C: hmonas, uhitm.c 5423-5860; the port is the pmidx equality only
    -- C's full per-type table is a ledger row).

    The hero's type is `MONS[PM_HUMAN]` (worldgen._make_hero), so this
    is True only for a monster that is itself a human -- and the human
    row is G_NOGEN, so no generated monster ever is one.  It becomes
    interesting the day the hero can be polymorphed into something a
    monster already is.
    """
    return (
        hero.mdata is not None
        and mon.mdata is not None
        and hero.mdata.pmidx == mon.mdata.pmidx
    )


# ------------------------------------------------------------
# The melee-weapon path (the demo's weapon subset)
# ------------------------------------------------------------


def _weapon_hit_bonus(hero: Monster, weapon, mdat: PerMonst) -> int:
    """The hero's total to-hit bonus with ``weapon`` against the
    monster of type ``mdat``.

    The demo's subset of C's ``find_roll_to_hit``, as a sum of the
    committed ``core.weapon`` sources (all pure, no rng draws):

    - the weapon's own bonus (``hitval``: enchantment + the table's
      hitbon + the special weapon-vs-monster sources; 0 for the demo's
      plain short sword);
    - the skill bonus (``weapon_hit_bonus`` over ``you(hero).skills``);
    - the strength / dexterity / level bonus (``abon`` over the hero's
      fixed ``ustr`` / ``udex`` / ``ulevel``).

    The backstab bonus is NOT applied (subset; see the module
    docstring).
    """
    hero_skills = you(hero).skills
    skills = hero_skills if hero_skills is not None else Skills()
    # the strength / dexterity are the COMPUTED values (base + the spe of
    # any worn RIN_GAIN_STRENGTH / dexterity ring -- core.rules.
    # current_ability), not the raw base fields: a worn ability ring
    # feeds the to-hit bonus (C: abon(ACURR(A_STR), ACURR(A_DEX), ulev)).
    # A ring-less hero reads back its base, so the demo is unchanged.
    return (
        weapon_hit_bonus(skills, weapon)
        + abon(
            current_ability(hero, "str"), current_ability(hero, "dex"), you(hero).ulevel
        )
        + hitval(weapon, mdat, in_pool=False)
    )


def _weapon_attack(
    mdat: PerMonst, mon: Monster, hero: Monster, weapon, rng
) -> List[Event]:
    """The hero's melee weapon attack (C: the ``hmon_hitmon_weapon_melee``
    subset).

    To-hit keeps the repo convention and direction (cross-checked
    against NetHack's ``find_roll_to_hit`` + the ``tmp > dieroll`` test
    in uhitm.c: a positive bonus is easier to hit):
    ``threshold = 20 - mon.mdata.ac + bonus``, hit if ``d20 <=
    threshold``.  Damage is ``weapon.dmgval`` (one d``wsdam`` roll for
    the demo's short sword; its special-effect bonus sources do not
    apply to the plain starting weapon).  No backstab bonus and no
    weapon special effects (subset; see the module docstring).

    Like ``uhitm`` this is a producer: it returns the event *intents*
    and mutates nothing.
    """
    threshold = known_hitum(mdat, hero) + _weapon_hit_bonus(hero, weapon, mdat)
    roll = _rnd(rng, 20)
    if roll <= threshold:
        dmg = dmgval(weapon, mdat, _RngLike(rng))
        events: List[Event] = [
            MessageEvent(
                f"⚔️ You hit {mon.name} for {dmg} damage with " f"your {weapon.name}."
            )
        ]
        if dmg > 0:
            events.append(
                DamageEvent(
                    target=mon.id,
                    amount=dmg,
                    damage_type=DamageType.MELEE,
                    source="player",
                )
            )
        return events
    return [MessageEvent("🛡️ You miss.")]


# ------------------------------------------------------------
# The main entry point (C: uhitm)
# ------------------------------------------------------------


def uhitm(world: World, mon_id: str, rng) -> List[Event]:
    """The hero attacks the monster at ``mon_id`` (C: uhitm).

    With a wielded weapon the hero makes the melee-weapon attack
    (``_weapon_attack``); otherwise it rolls the bare-hand to-hit
    (``known_hitum``) and, on a hit, deals 1d``damage`` as a
    ``DamageEvent``.  On a miss, a "You miss." message.  Returns the
    list of event *intents* -- it does NOT mutate any state;
    ``rules.process_events`` applies them.  Targets without a
    ``PerMonst`` type (``mon.mdata is None``) are not handled here; they
    use the simple melee path in ``step``.
    """
    mon = world.actors[mon_id]
    hero = world.hero
    if mon.mdata is None or not mon.alive or not hero.alive:
        return []
    mdat = mon.mdata  # narrowed: the guard above guarantees it is set
    weapon = wielded_of(world, hero.id)
    if weapon is not None:
        return _weapon_attack(mdat, mon, hero, weapon, rng)

    threshold = known_hitum(mdat, hero)
    roll = _rnd(rng, 20)
    if roll <= threshold:
        dmg = _dice(rng, 1, hero.damage)
        events: List[Event] = [MessageEvent(f"⚔️ You hit {mon.name} for {dmg} damage.")]
        if dmg > 0:
            events.append(
                DamageEvent(
                    target=mon_id,
                    amount=dmg,
                    damage_type=DamageType.MELEE,
                    source="player",
                )
            )
        return events
    return [MessageEvent("🛡️ You miss.")]


# ------------------------------------------------------------
# STUBs -- the C API surface, filled by the named ports
# ------------------------------------------------------------


def hitum(mon: Monster, mattk: Attack) -> bool:
    """STUB (C: hitum, uhitm.c 757-815): the hero's full hit handler for one of the
    monster's attack forms.  Needs the hero weapon / equipment machinery
    -- the hero weapon port."""
    raise NotImplementedError("hitum: the hero weapon path is not ported yet")


def hmon_hitmon(mon: Monster, obj, hitbonus: int, dambonus: int) -> bool:
    """STUB (C: hmon_hitmon, uhitm.c 1753-1935): the hero hits a monster with ``obj`` (a
    weapon or thrown object).  The whole ``hmon_hitmon_*`` family
    (barehands / weapon_melee / weapon_ranged / potion / misc_obj /
    poison / jousting / stagger / cleave / silver / light) hangs off this
    and needs the hero weapon / equipment machinery -- the hero weapon
    port."""
    raise NotImplementedError("hmon_hitmon: the hero weapon path is not ported yet")


def hitum_cleave(mon: Monster, mattk: Attack) -> bool:
    """STUB (C: hitum_cleave, uhitm.c 650-731): cleaving the kill to adjacent monsters.
    Needs the hero weapon (two-handed cleave) and the adjacency scan --
    the hero weapon / mon.c ports."""
    raise NotImplementedError("hitum_cleave: cleaving is not ported yet")


def double_punch() -> bool:
    """STUB (C: double_punch, uhitm.c 735-754): the hero's two-weapon second attack.
    Needs the hero weapon slots -- the hero weapon port."""
    raise NotImplementedError("double_punch: two-weapon combat is not ported yet")


def mhitm_really_poison(mon: Monster, mattk: Attack, hero: Monster, mhm) -> None:
    """STUB (C: mhitm_really_poison, uhitm.c 3103-3119): apply a poisoned-weapon attack to
    the hero.  Needs the hero weapon (opoisoned) -- the hero weapon port."""
    raise NotImplementedError("mhitm_really_poison: weapon poison is not ported yet")


def theft_petrifies(obj) -> bool:
    """STUB (C: theft_petrifies, uhitm.c 2147-2165): whether a theft-petrifying weapon is in
    play.  Needs the hero weapon -- the hero weapon port."""
    raise NotImplementedError("theft_petrifies: the hero weapon is not ported yet")


def steal_it(mon: Monster, mattk: Attack) -> None:
    """STUB (C: steal_it, uhitm.c 2173-2278): the HERO uses its theft
    (seduction) attack against a monster and takes one of its carried
    objects -- all of them when the target wears body armor.  (An earlier
    docstring called this "a leprechaun steals your gold"; C's
    direction is reversed -- that path is ``stealgold``, steal.c 57-116,
    reached through mhitm's AD_SGLD attack, which has no port call site
    yet.)  Stays a stub: it needs hold_another_object /
    extract_from_minvent / possibly_unwield / mselftouch -- none ported."""
    raise NotImplementedError("steal_it: the theft machinery is not ported yet")


def mhitm_mgc_atk_negated(magr: Monster, mdef: Monster, verbosely: bool) -> bool:
    """STUB (C: mhitm_mgc_atk_negated, uhitm.c 74-99): whether the target's armor /
    protection negates a magical attack.  Needs the equipment /
    ``magic_negation`` machinery.  The do_wear / artifact ports."""
    raise NotImplementedError("mhitm_mgc_atk_negated: equipment is not ported yet")


def gulpum(mon: Monster, mattk: Attack) -> int:
    """STUB (C: gulpum, uhitm.c 4957-5195): the monster swallows the hero (the hero-side of
    the swallow, paired with ``mhitu.gulpmu``).  Needs the swallow
    machinery (the mon.c / swallow port)."""
    raise NotImplementedError("gulpum: swallowing is not ported yet")


def joust(mon: Monster, obj) -> int:
    """STUB (C: joust, uhitm.c 2097-2129): the hero jousts while riding.  Needs the steed
    machinery -- the steed port."""
    raise NotImplementedError("joust: riding is not ported yet")


def start_engulf(mon: Monster) -> None:
    """STUB (C: start_engulf, uhitm.c 4930-4946): begin engulfing the hero (on a steed).
    Needs the steed / swallow machinery."""
    raise NotImplementedError("start_engulf: the steed is not ported yet")


def end_engulf() -> None:
    """STUB (C: end_engulf, uhitm.c 4948-4955): finish engulfing the hero (on a steed)."""
    raise NotImplementedError("end_engulf: the steed is not ported yet")


def demonpet() -> None:
    """STUB (C: demonpet, uhitm.c 2132-2145): summon a demon pet for the hero.  Needs the
    pet machinery -- the pet port."""
    raise NotImplementedError("demonpet: pets are not ported yet")


def nohandglow(mon: Monster) -> None:
    """STUB (C: nohandglow, uhitm.c 6314-6337): clear the "no-hand" glow effect on a monster.
    Needs the per-instance monster model -- the mon.c port."""
    raise NotImplementedError("nohandglow: not ported yet")


def mhurtle_to_doom(mon: Monster, n, pdat) -> bool:
    """STUB (C: mhurtle_to_doom, uhitm.c 1941-1958): the hurl-to-doom special.  Needs the
    per-instance monster model -- the mon.c port."""
    raise NotImplementedError("mhurtle_to_doom: not ported yet")


def first_weapon_hit(obj) -> None:
    """STUB (C: first_weapon_hit, uhitm.c 1962-1989): bookkeeping for the hero's first hit
    with a weapon this turn.  Needs the hero weapon -- the hero weapon
    port."""
    raise NotImplementedError("first_weapon_hit: the hero weapon is not ported yet")


def shade_aware(obj) -> bool:
    """STUB (C: shade_aware, uhitm.c 1991-2011): whether the hero is aware they are holding a
    shade's item.  Needs the hero inventory / corpse machinery."""
    raise NotImplementedError("shade_aware: not ported yet")


def dynamic_multi_reason(mon: Monster, verb: str, by_gaze: bool) -> str:
    """STUB (C: dynamic_multi_reason, uhitm.c 103-123): build the multi-strike reason
    string.  Needs the xN-attack system -- the multi port."""
    raise NotImplementedError("dynamic_multi_reason: multi-strike is not ported yet")
