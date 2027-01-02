"""The hero hits a monster (port of src/uhitm.c).

The mirror of ``core.mhitu`` (monster hits hero): the hero's attack
pipeline.  Written to the port's effect-yielding producer pattern
(PLAN-MHITM-PURE.md 4, the mhitu / mhitm idiom): ``core.rules.
run_effects`` drives the generator and pumps every intent batch through
``process_events`` (the state-mutation choke points) BEFORE the
producer resumes -- the producer reads the applied world and never
writes it.

C provenance (src/uhitm.c): hitum 757-815, known_hitum 586-646, hmon
818-834, hmon_hitmon 1753-1935 and its family (below), double_punch
735-754, backstabbable 920-931, missum 5197-5214, shade_aware
1991-2011, first_weapon_hit 1962-1989.

The to-hit is the PORT MODEL of ``tests/test_uhitm.py``: the threshold
``known_hitum(mdat, hero)`` (``20 - AC``) plus ``_weapon_hit_bonus``
(weapon hitval + skill + abon -- C's find_roll_to_hit tail) compared
with ``rnd(20) <= threshold``.  C's find_roll_to_hit + ``tmp >
rnd(20)`` is the standing weapon-skill / attack-table ledger.

Included (implemented and tested):

- ``hitum`` -- the hero's attack on one monster: the to-hit roll, the
  ``exercise(A_DEX)``, ``known_hitum`` (miss -> ``missum``; hit ->
  ``hmon``), the two-weapon / double-punch second attack, and the
  Wave-273 ``passive`` / ``passive_obj`` counter-attack call sites;
- ``known_hitum`` -- the port's to-hit threshold (C: find_roll_to_hit's
  abon/find_mac base; the port folds the 20-AC arithmetic into a
  threshold);
- ``hmon`` / ``hmon_hitmon`` -- the damage pipeline: ``do_hit`` (the
  bare-hand / weapon / potion / misc-object dispatch), ``dmg_recalc``
  (the strength + weapon-skill damage bonus and the skill training),
  ``stagger`` (the bare-hand stun roll), the hit and silver / light
  message tails, the damage intent and the wake;
- ``hmon_hitmon_barehands`` / ``hmon_hitmon_weapon_ranged`` /
  ``hmon_hitmon_weapon_melee`` / ``hmon_hitmon_weapon`` -- the per-form
  damage rolls (the backstab bonus, the silver / light / artifact
  gates, the ranged-weapon 1d2, the mounted lance joust gate);
- the wet-towel damage bonus (Wave 270: C 1358-1373's ``is_wet_towel``
  arm of hmon_hitmon_misc_obj -- the spe-based bonus, the iron-golem
  doubling, the uncapped re-roll and the ``dryit`` flag) and the C
  1872-1875 dryit tail (``dry_a_towel(obj, -1, TRUE)``'s message
  after the hit line);
- ``joust`` / ``hmon_hitmon_jousting`` -- the mounted lance joust
  (Wave 269: the skill ladder and the rn2(5) odds, the 2d(10|2) bonus
  damage and the "You joust ..." line);
- ``double_punch`` -- the bare-hand second attack roll;
- ``backstabbable`` / ``shade_aware`` -- the pure predicates;
- ``hmonas`` -- the polymorphed-hero predicate (pmidx equality only).

STUBs (raise ``NotImplementedError``; the fill-in replaces a stub, not a
call site -- the C API surface stays visible):

- ``hitum_cleave`` -- cleaving to adjacent monsters (the Cleaver);
- ``hmon_hitmon_potion`` / ``hmon_hitmon_misc_obj``'s per-object arms --
  the applied-potion and per-object-type hit effects;
- ``mhitm_really_poison`` / ``theft_petrifies`` -- the poisoned /
  theft-petrifying weapon tests (the monster-side poison weapon state;
  the hero-side ``opoisoned`` cluster landed in Wave 260);
- ``steal_it`` -- the hero's theft attack against a monster (uhitm.c
  2173-2278; NOT a monster stealing gold -- that is ``stealgold``,
  steal.c, with no port call site yet);
- ``gulpum`` -- the monster swallows the hero (paired with ``mhitu.gulpmu``);
- ``start_engulf`` / ``end_engulf`` -- engulfment;
- ``demonpet`` -- a demon pet is summoned;
- ``nohandglow`` / ``mhurtle_to_doom`` -- the per-instance monster
  hooks;
- ``dynamic_multi_reason`` -- the multi-strike reason string;
- ``damageum`` / ``explum`` -- the monster-hits-you side (the hero's
  passive defences landed in Wave 273: ``passive`` / ``passive_obj``).

Named skips -- the deferred surface (every span verified against
nethack_index/symbols/uhitm.json; the machinery a row names lands in
the wave that fills it, and the row goes with it):

SKIP: uhitm.c 125-185 -- needs prop-system -- erode_armor's full 5-way pick (the port lives in core.worn)
SKIP: uhitm.c 188-327 -- needs weapon-skill -- attack_checks' attack-type filters (the hero-side do_attack) and the two-weapon penalty
SKIP: uhitm.c 330-347 -- needs caitiff -- check_caitiff's cait-siff attack rejection (no caitiff in the subset)
SKIP: uhitm.c 350-359 -- needs paralysis -- mon_maybe_unparalyze's armor-eroded paralysis cure (no paralysis system)
SKIP: uhitm.c 364-427 -- needs weapon-skill -- find_roll_to_hit's weapon-skill roll penalty (the port's _weapon_hit_bonus is the bonus-only subset)
SKIP: uhitm.c 431-443 -- needs pet -- force_attack's hostile-pet attack override
SKIP: uhitm.c 447-583 -- needs attack-table -- do_attack's full attack-form loop (the port's step routes one attack form)
SKIP: uhitm.c 650-731 -- needs hero-weapon -- hitum_cleave's cleave damage roll and the adjacent-monster scan
SKIP: uhitm.c 769-771 -- needs artifact -- hitum's Cleaver cleave dispatch
SKIP: uhitm.c 797-799 -- needs hero-weapon -- hitum's second-attack gates (override_confirmation / gm.multi / u.umortality)
SKIP: uhitm.c 826-832 -- needs hero-weapon -- hmon's priest / shopkeeper / guard anger arm (ghod_hitsu, angry_guards)
SKIP: uhitm.c 858-881 -- needs prop-system -- hmon_hitmon_barehands' gloves / silver-ring special_dmgval and the barehand_silver_rings mask
SKIP: uhitm.c 901-916 -- needs boomerang -- hmon_hitmon_weapon_ranged's BOOMERANG splinter arm
SKIP: uhitm.c 955-958 -- needs hero-weapon -- hmon_hitmon_weapon_melee's ustuck / twoweap / ART_CLEAVER special-attack gates
SKIP: uhitm.c 966-1013 -- needs mon-worn-gear -- hmon_hitmon_weapon_melee's two-handed weapon-shatter arm
SKIP: uhitm.c 1015-1034 -- needs artifact -- hmon_hitmon_weapon_melee's artifact_hit arm
SKIP: uhitm.c 1038-1040 -- needs artifact -- hmon_hitmon_weapon_melee's artifact_light mon_hates_light gate
(uhitm.c 1094-1116: hmon_hitmon_potion's applied-potion effect -- live)
SKIP: uhitm.c 1142-1150 -- needs hero-weapon -- hmon_hitmon_misc_obj's EXPENSIVE_CAMERA arm (release_camera_demon unported)
SKIP: uhitm.c 1186-1258 -- needs hero-weapon -- hmon_hitmon_misc_obj's EGG arm (stale_egg unported; the PM_PYROLISK explode tail is entangled)
SKIP: uhitm.c 1399-1407 -- needs hero-weapon -- hmon_hitmon_do_hit's stone-missile passes_rocks arm
SKIP: uhitm.c 1450 -- needs udaminc -- hmon_hitmon_dmg_recalc's u.udaminc ring-of-increase-damage bonus
SKIP: uhitm.c 1553-1563 -- needs item-destruction -- hmon_hitmon_jousting's broken-lance (jousting < 0) shatter tail
SKIP: uhitm.c 1564-1565 -- needs per-instance-monster -- hmon_hitmon_jousting's mhurtle_to_doom tail
SKIP: uhitm.c 1581-1582 -- needs hero-weapon -- hmon_hitmon_stagger's mhurtle_to_doom tail
SKIP: uhitm.c 1587-1601 -- needs pet -- hmon_hitmon_pet's hitting-a-pet branch
SKIP: uhitm.c 1603-1634 -- needs splitting -- hmon_hitmon_splitmon's hit-forks-the-monster branch
SKIP: uhitm.c 1818-1822 -- needs shade -- hmon_hitmon's shade_miss feedback
SKIP: uhitm.c 1829-1832 -- needs knockback -- hmon_hitmon's maybe_knockback gate
SKIP: uhitm.c 1915 -- needs mon-stun -- hmon_hitmon's confusion-line ``!mon->mstun`` term (no monster-stun field; the port's sleep stand-in rides the term)
SKIP: uhitm.c 1923-1932 -- needs knockback -- hmon_hitmon's mhitm_knockback tail
SKIP: uhitm.c 1941-1958 -- needs per-instance-monster -- mhurtle_to_doom's hurl-to-doom roll
SKIP: uhitm.c 2055-2093 -- needs mdefend -- m_slips_free's slip-free roll (the monster defensive reactions)
SKIP: uhitm.c 2103-2104 -- needs fumbling -- joust's Fumbling term (no fumbling state)
SKIP: uhitm.c 2111-2112 -- needs utrap-type -- joust's u.utrap term (no trap state on the hero)
SKIP: uhitm.c 2123-2125 -- needs item-destruction -- joust's lance-break -1 lottery
SKIP: uhitm.c 2132-2145 -- needs pet -- demonpet's demon-pet summoning
SKIP: uhitm.c 2147-2165 -- needs hero-weapon -- theft_petrifies' theft-petrifying weapon test
  (Wave 237 landed the mhitm-ad family -- core/adarms.py: the 25
  ported mhitm_ad_* arms + the mhitm_adtyping dispatch +
  mhitm_mgc_atk_negated, spans 2280-4832; Wave 238 added the
  elemental trio fire / cold / elec; Wave 239 the status pair
  tlpt / slow plus mgc_atk_negated's verbosely "avoids harm." line;
  Wave 240 the curse arm curs; Wave 241 the polymorph arm poly (with
  mon_poly, mhitm.c 1121-1207); Wave 242 the slime arm slim; Wave 243
  the energy-drain arm dren (with xdrainenergym, mhitm.c 1459-1470).
  Wave 244 landed do_stone_u (3923-3942, below) and closed its row.
  Wave 245 landed the drin arm (3167-3303, ALL THREE halves, over the
  new core/eat.py eat_brains, eat.c 606-759) and closed its row.
  Wave 246 landed the sgld arm (2789-2855, ALL THREE halves, over the
  new core/steal.py stealgold / somegold, steal.c 13-116) and closed
  its row.
  Wave 247 landed the dgst arm (4491-4567, ALL THREE halves, over the
  local corpse_chance, mon.c 3184-3254) and the mdamagem post-death
  chain (mhitm.c 1096-1116, core/adarms._digestion_tail); both rows
  closed.  Wave 248 landed the sedu / ssex arms (4622-4779, the mhitm
  half fully live over the new core/traps.mselftouch + the mthrowu
  possibly_unwield / mwepgone; the uhitm / mhitu halves are the
  steal()-machinery skips, re-tokened `seduction` in core/adarms.py,
  and the ssex row closes entirely -- its mhitm / uhitm halves are the
  sedu delegation).  The `mhitm-ad` token RETIRES here (its last two
  rows closed).  The pinned test is tests/test_adarms.py.)
SKIP: uhitm.c 3103-3119 -- needs hero-weapon -- mhitm_really_poison's poisoned-weapon application (paired with hmon_hitmon_poison)
SKIP: uhitm.c 4834-4884 -- needs hero-weapon -- damageum's hero damage application (the monster-hits-you side lives in core.mhitu)
SKIP: uhitm.c 4890-4928 -- needs hero-weapon -- explum's explosion-on-hit effect
SKIP: uhitm.c 4930-4946 -- needs display -- start_engulf's tmp_at display half (the message half landed with gulpum, Wave 250)
SKIP: uhitm.c 4948-4955 -- needs display -- end_engulf's tmp_at display half (paired with start_engulf)
SKIP: uhitm.c 4989-5008 -- needs cham -- gulpum's vampshifter newcham arm (the port carries no per-monster cham field)
SKIP: uhitm.c 5016-5017 -- needs conduct -- gulpum's eating_conducts call (the port has no conduct system)
SKIP: uhitm.c 5052-5054 -- needs lifesaving -- gulpum's mlifesaver read (the port has no lifesaving state)
SKIP: uhitm.c 5091-5092 -- needs polymorph -- gulpum's corpsenm_digested / afternmv writes (no afternmv machinery)
SKIP: uhitm.c 5098-5100 -- needs slime -- gulpum's make_slimed call (the port has no slimed state)
SKIP: uhitm.c 5217-5243 -- needs mdefend -- m_is_steadfast' steadfastness test (the knockback guard)
SKIP: uhitm.c 5246-5420 -- needs knockback -- mhitm_knockback's hero knockback from a monster hit
SKIP: uhitm.c 5423-5860 -- needs polymorph -- hmonas' full per-type hero-as-monster table (the port returns the pmidx equality only)
SKIP: uhitm.c 5915-5916 -- needs paralysis -- passive' AD_STON's done_in_by(mon, STONING) (the killer attribution of the death)
SKIP: uhitm.c 5983-5985 -- needs reflection -- passive' AD_MAGM's Antimagic shieldeff arm (the port's do_stone_u shape: the magic-missile damage still lands)
SKIP: uhitm.c 6027-6029 -- needs reflection -- passive' AD_PLYS's ureflects gaze arm (the floating-eye gaze is not reflected)
SKIP: uhitm.c 6034-6036 -- needs paralysis -- passive' AD_PLYS's Hallucination reaction line
SKIP: uhitm.c 6037-6039 -- needs paralysis -- passive' AD_PLYS's Free_action stiffen arm
SKIP: uhitm.c 6041-6046 -- needs paralysis -- passive' AD_PLYS's eye-gaze freeze (no paralysis; nomul + multi_reason stay out)
SKIP: uhitm.c 6054-6055 -- needs paralysis -- passive' AD_PLYS's cube Free_action stiffen arm
SKIP: uhitm.c 6056-6063 -- needs paralysis -- passive' AD_PLYS's cube freeze arm (nomul + multi_reason; the port deals plain damage, the mhitm passivemm precedent)
SKIP: uhitm.c 6072-6072 -- needs ugolemeffects -- passive' AD_COLD's cold-resist ugolemeffects call
SKIP: uhitm.c 6079-6082 -- needs monster-spawn -- passive' AD_COLD's healmon + split_mon reproduction tail
SKIP: uhitm.c 6095-6095 -- needs ugolemeffects -- passive' AD_FIRE's fire-resist ugolemeffects call
SKIP: uhitm.c 6108-6108 -- needs ugolemeffects -- passive' AD_ELEC's shock-resist ugolemeffects call
SKIP: uhitm.c 6158-6162 -- needs mon-worn-gear -- passive_obj's AD_FIRE steam-vortex / mon->mcan gates (the port erodes the hero's item)
SKIP: uhitm.c 6165-6167 -- needs mon-worn-gear -- passive_obj's AD_ACID mon->mcan gate (the port erodes the hero's item)
SKIP: uhitm.c 6170-6172 -- needs mon-worn-gear -- passive_obj's AD_RUST mon->mcan gate
SKIP: uhitm.c 6175-6177 -- needs mon-worn-gear -- passive_obj's AD_CORR mon->mcan gate
SKIP: uhitm.c 6181-6186 -- needs item-drain -- passive_obj's AD_ENCH drain_item arm (no drain_item in the port)
SKIP: uhitm.c 6340-6422 -- needs per-instance-monster -- flash_hits_mon' the flash-hits-the-monster effect
SKIP: uhitm.c 6424-6445 -- needs per-instance-monster -- light_hits_gremlin' the gremlin light-drain effect

Simplifications (documented, not bugs):

- The hero attacks ONCE (plus C's second two-weapon / double-punch
  attack); the weapon path has no cleave, backstab (the Rogue bonus
  IS ported -- hmon_hitmon_weapon_melee), or the object-type special
  effects (deferred above).
- The monster's defensive reactions (``mdefend``: resist, counter-attack,
  slip free) are not modelled here -- a hit simply deals damage.
- The wording keeps the port's emoji prefix (the repo's message
  convention) with C's sentence: "You hit the goblin." / "!" (C's
  exclam(): the damage <= 4 tail is "."), and the verb switch
  (bash / lash / smite / hit).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generator, List, Optional

from .attrib import A_DEX, A_STR, exercise
from .events import DamageEvent, DiscoveryEvent, Event, MessageEvent, StatusEvent
from .hacklib_inflection import s_suffix
from .invent import mshot_xname
from .items import wielded_of
from .mondata import (
    M_SEEN_ACID,
    M_SEEN_COLD,
    M_SEEN_ELEC,
    M_SEEN_FIRE,
    M_SEEN_MAGR,
    monstseesu,
    monstunseesu,
    amphibious,
    amorphous,
    attacktype_fordmg,
    bigmonst,
    breathless,
    digests,
    dmgtype,
    enfolds,
    flaming,
    haseyes,
    hates_blessings,
    hates_light,
    hates_silver,
    is_animal,
    is_rider,
    is_undead,
    is_whirly,
    noncorporeal,
    poly_when_stoned,
    resists_acid,
    resists_cold,
    resists_elec,
    resists_fire,
    resists_poison,
    resists_ston,
    stagger,
    sticks,
    thick_skinned,
    touch_petrifies,
    type_is_pname,
)
from .monmove import monflee
from .monst import (
    A_LAWFUL,
    AD_ACID,
    AD_ANY,
    AD_BLND,
    AD_COLD,
    AD_CORR,
    AD_DREN,
    AD_DGST,
    AD_ELEC,
    AD_ENCH,
    AD_FIRE,
    AD_MAGM,
    AD_PHYS,
    AD_PLYS,
    AD_RUST,
    AD_STCK,
    AD_STON,
    AD_STUN,
    AT_BUTT,
    AT_CLAW,
    AT_ENGL,
    AT_KICK,
    AT_MAGC,
    AT_NONE,
    AT_STNG,
    AT_TUCH,
    AT_WEAP,
    Attack,
    FEMALE,
    G_UNIQ,
    MONS,
    NEUTRAL,
    PerMonst,
    PM_IRON_GOLEM,
    PM_NAMES,
    PM_STONE_GOLEM,
    S_BLOB,
    S_EYE,
    S_FUNGUS,
    S_MIMIC,
    S_MUMMY,
    S_ZOMBIE,
    monname,
    monsndx,
)
from .mhitu import (
    M_ATTK_AGR_DIED,
    M_ATTK_DEF_DIED,
    M_ATTK_MISS,
)
from .mhitm import attk_protection, failed_grab
from .hacklib import is_asleep, is_blind, is_confused, is_stoned, is_stunned, sgn
from .hacklib_inflection import makeplural, vtense
from .objects import OBJECTS, Material, ObjClass, ObjType
from .objects_defs import W_ARMC, W_ARMF, W_ARMG, W_ARMH, Prop
from .objnam import corpse_xname, cxname, simpleonames, the
from .props import has_property, hero_invis
from .rules import apply_stun, current_ability, run_effects
from .types import DamageType, Item, Monster, World, you
from .vision import can_see
from .monst_defs import MapAppearance, PM_FLOATING_EYE
from .worn import (
    EF_GREASE,
    EF_VERBOSE,
    ERODE_BURN,
    ERODE_CORRODE,
    ERODE_RUST,
    erode_armor,
    erode_obj,
)
from .weapon import (
    P_BASIC,
    P_ISRESTRICTED,
    P_UNSKILLED,
    Skill,
    Skills,
    _shade_glare,
    abon,
    ammo_and_launcher,
    bimanual,
    dbon,
    dry_a_towel,
    dmgval,
    hitval,
    is_ammo,
    is_axe,
    is_blade,
    is_launcher,
    is_missile,
    is_pole,
    is_poisonable,
    is_wet_towel,
    is_weptool,
    permapoisoned,
    use_skill,
    uwep_skill_type,
    weapon_dam_bonus,
    weapon_hit_bonus,
    weapon_type,
)
from .role import race_if, role_if
from .worn import is_shield, which_armor

# ------------------------------------------------------------
# do_stone_u (C: uhitm.c 3923-3942) -- the hero's petrification
# ------------------------------------------------------------


def _mgender(m: Monster):
    """C: Mgender(m) -- the monster's gender bit; the port reads the
    ``Monster.female`` flag (the name only rides the death record)."""
    return FEMALE if m.female else NEUTRAL


def do_stone_u(world: World, mtmp: Monster, events: List[Event], rng=None) -> bool:
    """C: do_stone_u (3923-3942) -- the medusa / gorgon glare lands:
    unless the hero is already Stoned, stone-resistant, or polymorphed
    into a poly_when_stoned form that becomes a stone golem, start the
    5-turn petrification (make_stoned, potion.c 222-240 -- the state
    and the delayed-killer bookkeeping ride the ``StatusEvent`` /
    ``DeathEvent`` appliers in core.rules).  Returns C's 1/0.

    C's gate reads ``gy.youmonst.data``; the port reads ``hero.mdata``
    (the same row).  C's ``Mgender(mtmp)`` reads the attacker's gender
    bit; the port's ``Monster.female`` is the stand-in (the name only
    rides the death record)."""
    from .polymorph import polymon
    from .props import Prop, has_property
    from .rules import is_polymorphed

    hero = world.hero
    # C 3926: !Stoned && !Stone_resistance
    if is_stoned(hero) or has_property(world, hero, Prop.STONE_RES):
        return False
    pd = hero.mdata
    # C 3927-3928: a poly_when_stoned form CONVERTS to a stone golem
    # instead of petrifying (the port's polymon; the human row never
    # carries the bit, so is_polymorphed guards the read)
    if (
        pd is not None
        and is_polymorphed(hero)
        and poly_when_stoned(pd, world.mon_state)
    ):
        golem = MONS[PM_STONE_GOLEM]
        assert golem is not None
        events += polymon(world, hero.id, golem, rng)
        return False
    mdat = mtmp.mdata
    assert mdat is not None
    # C 3929-3936: the killer name + the G_UNIQ article / format pair
    kname = monname(mdat, _mgender(mtmp))
    if mdat.geno & G_UNIQ and not type_is_pname(mdat):
        kname = the(kname)
    # C 3937: make_stoned(5L, (char *)0, kformat, kname) -- the msg
    # argument is 0 (the flip is silent); the kname rides as the
    # delayed killer the expiry death reads back
    # the killer name rides the intent's ``message`` field (a str
    # where the flag is a bool -- apply_stoned's documented carrier)
    intent = StatusEvent(hero.id, "stone", 5)
    object.__setattr__(intent, "message", kname)  # type: ignore[attr-defined]
    events.append(intent)
    return True


# ------------------------------------------------------------
# C's attack-mode constants (hack.h 556-560)
# ------------------------------------------------------------

HMON_MELEE = 0  # hand-to-hand
HMON_THROWN = 1  # normal ranged (or spitting while poly'd)
HMON_KICKED = 2  # alternate ranged
HMON_APPLIED = 3  # polearm, treated as ranged
HMON_DRAGGED = 4  # attached iron ball, pulled into mon

# C: enum monnums anchors (PM_NAMES indices -- the house idiom)
PM_SHADE = PM_NAMES.index("shade")
PM_HEALER = PM_NAMES.index("healer")
PM_ROGUE = PM_NAMES.index("rogue")
PM_SAMURAI = PM_NAMES.index("samurai")
PM_BARBARIAN = PM_NAMES.index("barbarian")
PM_MONK = PM_NAMES.index("monk")
PM_ELF = PM_NAMES.index("elf")

# C: the W_* masks the hero's equipment reads
W_ARM = 0x00000001
W_ARMS = 0x00000008
W_SWAPWEP = 0x00000400


# ------------------------------------------------------------
# RNG adapters (C rnd/d over the runtime rng.randint duck-type)
# ------------------------------------------------------------


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return rng.randint(1, n)


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1."""
    return rng.randint(0, n - 1)


def _dice(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides (1..x each)."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


class _RngLike:
    """Adapt the runtime ``randint``/``choice`` rng to ``core.weapon``'s
    ``RngLike`` protocol."""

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


def _apply_now(events: List[Event]) -> Generator[List[Event], List[Event], None]:
    """Flush the pending intent batch to the driver (the mhitm idiom).

    Yields the batch (the ``events`` scratch list, cleared) and resumes
    only after ``core.rules.run_effects`` has pumped it through
    ``process_events`` -- so the read that follows a ``yield from
    _apply_now(events)`` sees the applied world.  An empty scratch list
    yields nothing.
    """
    if not events:
        return
    batch = list(events)
    events.clear()
    yield batch


# ------------------------------------------------------------
# The naming / punctuation helpers (C: mon_nam / Monnam / exclam)
# ------------------------------------------------------------


def _mon_nam(mon: Monster) -> str:
    """C: mon_nam(mon) -- "the goblin" (C's ARTICLE_THE form).  The port
    has no per-monster invisibility knowledge state, so C's "it"
    reduction does not arise (the mhitm / mthrowu precedent)."""
    return f"the {mon.name}"


def _Monnam(mon: Monster) -> str:
    """C: Monnam(mon) -- the capitalised "The goblin"."""
    return f"The {mon.name}"


def _exclam(force: int) -> str:
    """C: exclam (zap.c 3560-3567) -- the hit punctuation: "?" for a
    negative force, "." up to 4, "!" above."""
    if force < 0:
        return "?"
    return "." if force <= 4 else "!"


# ------------------------------------------------------------
# To-hit (C: known_hitum's base + find_roll_to_hit's bonus tail)
# ------------------------------------------------------------


def martial_bonus(world: World) -> bool:
    """C: martial_bonus() (skills.h 81) -- the Samurai / Monk
    unarmed-damage bonus."""
    from .role import role_if

    return role_if(world, PM_SAMURAI) or role_if(world, PM_MONK)


def known_hitum(mdat: PerMonst, hero: Monster) -> int:
    """The bare-hand to-hit base: the target number the hero must roll
    (d20) at or under to hit the monster of type ``mdat`` (C:
    known_hitum, uhitm.c 586-646; the port is the 20-AC base only --
    C's skill / weapon / shield roll adjustments are a ledger row).

    This is ``20 - monster AC`` -- the same convention the simple
    ``rules.melee_attack`` path uses.  When the hero wields a weapon,
    ``hitum`` adds the weapon / skill / ability bonus on top (see
    ``_weapon_hit_bonus``).
    """
    return 20 - mdat.ac


def _weapon_hit_bonus(world: World, hero: Monster, weapon, mdat: PerMonst) -> int:
    """The hero's total to-hit bonus against the monster of type ``mdat``
    (C: find_roll_to_hit's weapon / skill / ability tail, uhitm.c
    418-424 + abon).

    ``weapon`` may be None (bare hands): C adds ``weapon_hit_bonus(NULL)``
    (the bare-hand skill bonus) and skips ``hitval``.
    """
    hero_skills = you(hero).skills
    skills = hero_skills if hero_skills is not None else Skills()
    bonus = weapon_hit_bonus(
        skills,
        weapon,
        twoweap=you(hero).twoweap,
        in_hands=weapon is not None,
        mounted=you(hero).usteed is not None,
        martial=martial_bonus(world),
    )
    bonus += abon(
        current_ability(hero, "str"), current_ability(hero, "dex"), you(hero).ulevel
    )
    if weapon is not None:
        bonus += hitval(weapon, mdat, in_pool=False)
    return bonus


# ------------------------------------------------------------
# Pure predicates
# ------------------------------------------------------------


def backstabbable(mon: Monster, world: Optional[World] = None) -> bool:
    """True if the monster can be backstabbed (C: backstabbable,
    uhitm.c 920-931): not amorphous, not whirly, not noncorporeal, not
    a blob / eye / fungus, the hero can see it, and it is fleeing or
    helpless.

    ``world`` feeds the canseemon() test (the hero's IN_SIGHT array);
    without one the visibility term is FALSE (the C canseemon).
    """
    mdat: Optional[PerMonst] = mon.mdata
    if mdat is None:
        return False
    if amorphous(mdat) or is_whirly(mdat) or noncorporeal(mdat):
        return False
    if mdat.mlet in (S_BLOB, S_EYE, S_FUNGUS):
        return False
    if world is None or not can_see(world, mon.pos):
        return False
    return bool(mon.mflee or mon.sleeping)


def hmonas(mon: Monster, hero: Monster) -> bool:
    """True if the hero, as a monster, is the same type as ``mon``
    (C: hmonas, uhitm.c 5423-5860; the port is the pmidx equality only
    -- C's full per-type table is a ledger row)."""
    return (
        hero.mdata is not None
        and mon.mdata is not None
        and hero.mdata.pmidx == mon.mdata.pmidx
    )


def shade_aware(obj) -> bool:
    """C: shade_aware (uhitm.c 1991-2011) -- the objects that either
    affect a shade or are dealt with properly by the other routines."""
    if obj is None:
        return False
    otyp = int(obj.otyp)
    from .objects_enum import ObjType as OT

    if otyp in (
        OT.BOULDER.value,
        OT.HEAVY_IRON_BALL.value,
        OT.IRON_CHAIN.value,
        OT.MIRROR.value,
        OT.CLOVE_OF_GARLIC.value,
    ):
        return True
    return int(OBJECTS[otyp].material) == int(Material.SILVER)


# ------------------------------------------------------------
# The hitmon-data scratch (C: struct _hitmon_data, you.h)
# ------------------------------------------------------------


@dataclass
class HitmonData:
    """C: struct _hitmon_data -- the hero-hit scratch passed through the
    hmon_hitmon_* family."""

    dmg: int = 0
    thrown: int = HMON_MELEE
    twohits: int = 0  # 0: 1 of 1; 1: 1 of 2; 2: 2 of 2
    dieroll: int = 0
    mdat: Optional[PerMonst] = None
    use_weapon_skill: bool = False
    train_weapon_skill: bool = False
    barehand_silver_rings: int = 0
    silvermsg: bool = False
    silverobj: bool = False
    lightobj: bool = False
    material: int = int(Material.NO_MATERIAL)
    jousting: int = 0
    hittxt: bool = False
    get_dmg_bonus: bool = True
    unarmed: bool = False
    hand_to_hand: bool = False
    ispoisoned: bool = False
    unpoisonmsg: bool = False
    needpoismsg: bool = False
    poiskilled: bool = False
    already_killed: bool = False
    offmap: bool = False
    destroyed: bool = False
    # C: the caller's incremented u.uconduct.weaphit -- the
    # first_weapon_hit test reads it (uhitm.c 1841-1844)
    weaphit: int = 0
    dryit: bool = False
    doreturn: bool = False
    retval: bool = False
    saved_oname: str = ""
    # C: gm.m_shot.i / .n -- the volley ordinal the thrown hit line's
    # mshot_xname reads (the port passes the pair as values, §5.12's
    # value rule; 0 / <=1 means "no volley": the plain name)
    shot: int = 0
    shots: int = 0


# ------------------------------------------------------------
# The hmon_hitmon_* family (C: uhitm.c 837-1730)
# ------------------------------------------------------------


def _hmon_hitmon_barehands(
    world: World, hero: Monster, hmd: HitmonData, mon: Monster, rng
) -> None:
    """C: hmon_hitmon_barehands (837-882) -- the bare-hand damage roll.

    The base is ``rnd(!martial_bonus() ? 2 : 4)``; a minimal hit does
    not train the skill.  The gloves / silver-ring
    ``special_dmgval`` arm is the prop-system ledger row.
    """
    if hmd.mdat is not None and hmd.mdat.pmidx == PM_SHADE:
        hmd.dmg = 0
    else:
        hmd.dmg = _rnd(rng, 4 if martial_bonus(world) else 2)
        hmd.use_weapon_skill = True
        hmd.train_weapon_skill = hmd.dmg > 1
    # (ledger row) uhitm.c 858-881 -- needs prop-system -- hmon_hitmon_barehands' gloves / silver-ring special_dmgval and the barehand_silver_rings mask


def _hmon_hitmon_weapon_ranged(
    world: World, hero: Monster, hmd: HitmonData, mon: Monster, obj, rng
) -> None:
    """C: hmon_hitmon_weapon_ranged (884-917) -- a non-melee weapon hit
    (1d2, no skill use; silver and the boomerang splinter)."""
    if hmd.mdat is not None and hmd.mdat.pmidx == PM_SHADE and not _shade_glare(obj):
        hmd.dmg = 0
    else:
        hmd.dmg = _rnd(rng, 2)
    if hmd.material == int(Material.SILVER) and _mon_hates_silver(mon):
        hmd.silvermsg = hmd.silverobj = True
        # if it will already inflict dmg, make it worse
        hmd.dmg += _rnd(rng, 20 if hmd.dmg else 10)
    # (ledger row) uhitm.c 901-916 -- needs boomerang -- hmon_hitmon_weapon_ranged's BOOMERANG splinter arm


def _mon_hates_silver(mon: Monster) -> bool:
    """C: mon_hates_silver(mon) -- the species silver-hating bit."""
    return mon.mdata is not None and hates_silver(mon.mdata)


def _mon_hates_light(mon: Monster) -> bool:
    """C: mon_hates_light(mon) -- the species light-hating bit."""
    return mon.mdata is not None and hates_light(mon.mdata)


def _hmon_hitmon_weapon_melee(
    world: World,
    hero: Monster,
    hmd: HitmonData,
    mon: Monster,
    obj,
    rng,
    events: List[Event],
) -> None:
    """C: hmon_hitmon_weapon_melee (933-1067) -- the melee weapon hit:
    ``dmgval``, the backstab bonus, the silver / light gates and the
    skill-training flag."""
    hmd.use_weapon_skill = True
    mdat = hmd.mdat
    assert mdat is not None
    hmd.dmg = dmgval(obj, mdat, _RngLike(rng))
    hmd.train_weapon_skill = hmd.dmg > 1

    # C 949-952: the Healer anatomy bonus -- the kill count of the
    # target's species feeds a capped bonus (the counter's writer is the
    # monster-death arm of rules.apply_damage, C: mondead, mon.c
    # 3139-3141).  Pure compute: no draws, no message.
    if (
        role_if(world, PM_HEALER)
        and hmd.hand_to_hand
        and int(obj.oclass) == int(ObjClass.WEAPON)
        and OBJECTS[int(obj.otyp)].subtyp == int(Skill.P_KNIFE)
    ):
        hmd.dmg += min(3, world.mon_state.mvitals[monsndx(mdat)].died // 6)
    # (ledger row) uhitm.c 955-958 -- needs hero-weapon -- the ustuck / twoweap / ART_CLEAVER special-attack gates

    # special attack actions
    if (
        hmd.train_weapon_skill
        and not you(hero).twoweap
        and role_if(world, PM_ROGUE)
        and hmd.hand_to_hand
        and backstabbable(mon, world)
        and not _upolyd(hero)
    ):
        # C: 960-965 -- the rogue backstab: the line, the level-dice bonus
        events.append(MessageEvent(f"You strike {_mon_nam(mon)} from behind!"))
        hmd.dmg += _rnd(rng, you(hero).ulevel)
        hmd.hittxt = True

    # (ledger row) uhitm.c 966-1013 -- needs mon-worn-gear -- the two-handed weapon-shatter arm
    # (ledger row) uhitm.c 1015-1034 -- needs artifact -- the artifact_hit arm
    if hmd.material == int(Material.SILVER) and _mon_hates_silver(mon):
        hmd.silvermsg = hmd.silverobj = True
    # (ledger row) uhitm.c 1038-1040 -- needs artifact -- the artifact_light mon_hates_light gate
    # C 1041-1047: the mounted lance joust gate -- the hero rides, the
    # attack is not thrown, the hit lands, the weapon is a lance and the
    # target is not the monster holding the hero; a joust also trains the
    # skill even on a minimal hit (the Fumbling term is a ledger row --
    # no fumbling state)
    if (
        you(hero).usteed is not None
        and hmd.thrown != HMON_THROWN
        and hmd.dmg > 0
        and obj is not None
        and weapon_type(obj) == int(Skill.P_LANCE)
        and mon.id != you(hero).ustuck
    ):
        hmd.jousting = joust(world, hero, mon, obj, rng)
        # exercise skill even for minimal damage hits
        if hmd.jousting:
            hmd.train_weapon_skill = True
    # C 1048-1063: the thrown ammo / missile poison + racial bonus
    if hmd.thrown == HMON_THROWN and (is_ammo(obj) or is_missile(obj)):
        uwep = wielded_of(world, hero.id)
        if ammo_and_launcher(obj, uwep):
            # elves and samurai do extra damage using their own
            # bows with their own arrows; they're highly trained
            if (
                role_if(world, PM_SAMURAI)
                and int(obj.otyp) == _otyp("YA")
                and uwep is not None
                and int(uwep.otyp) == _otyp("YUMI")
            ):
                hmd.dmg += 1
            elif (
                race_if(world, PM_ELF)
                and int(obj.otyp) == _otyp("ELVEN_ARROW")
                and uwep is not None
                and int(uwep.otyp) == _otyp("ELVEN_BOW")
            ):
                hmd.dmg += 1
            hmd.train_weapon_skill = hmd.dmg > 0
        if obj.opoisoned and is_poisonable(obj):
            hmd.ispoisoned = True
    # C 1064-1066: permapoisoned is non-ammo/missile, limit the poison
    # (permapoisoned() is the Grimtooth artifact read -- dead in the
    # no-artifact port, so this gate never fires; the shape stays)
    if permapoisoned(obj) and hmd.dieroll <= 5:
        hmd.ispoisoned = True


def _upolyd(hero: Monster) -> bool:
    """C: Upolyd -- the hero is in a polymorph form (the port's rule is
    the mdata/pmidx read, core.rules.is_polymorphed)."""
    from .rules import is_polymorphed

    return is_polymorphed(hero)


def _hmon_hitmon_weapon(
    world: World,
    hero: Monster,
    hmd: HitmonData,
    mon: Monster,
    obj,
    rng,
    events: List[Event],
) -> None:
    """C: hmon_hitmon_weapon (1069-1092) -- the melee-or-ranged weapon
    dispatch: a launcher, a hand-held missile / ammo, or a pole at short
    range is a ``weapon_ranged`` hit, everything else is melee."""
    uwep = wielded_of(world, hero.id)
    if (
        is_launcher(obj)
        or (not hmd.thrown and (is_missile(obj) or is_ammo(obj)))
        or (not hmd.thrown and you(hero).usteed is None and is_pole(obj))
        or (
            is_ammo(obj)
            and (hmd.thrown != HMON_THROWN or not ammo_and_launcher(obj, uwep))
        )
    ):
        _hmon_hitmon_weapon_ranged(world, hero, hmd, mon, obj, rng)
    else:
        _hmon_hitmon_weapon_melee(world, hero, hmd, mon, obj, rng, events)


def _hmon_hitmon_misc_obj(
    world: World, hero: Monster, hmd: HitmonData, mon: Monster, obj, rng, events
) -> Generator[List[Event], List[Event], None]:
    """C: hmon_hitmon_misc_obj (1118-1383) -- the non-weapon object hit.

    The port keeps the three ``dmgval`` cases (a boulder / heavy iron
    ball / iron chain), the per-object arms that landed with Wave 272
    (the mirror / corpse / garlic / pie / venom), and the DEFAULT
    weight-based arm (1341-1382); the camera and egg arms are the
    ledger rows.

    An effect-yielding producer (the phase-4 pattern): it yields the
    intent batch and resumes with the applied world, so the CORPSE
    arm's ``DEADMONSTER(mon)`` read (C 1166) sees the ``minstapetrify``
    forced kill applied.
    """
    from .monmove import setmangry  # local import: monmove imports nothing cyclic
    from .throw import breaktest  # local import: throw imports nothing cyclic
    from .traps import minstapetrify  # local import: traps imports nothing cyclic

    OT = ObjType  # the objects_enum alias the C switch reads
    otyp = int(obj.otyp)
    mdat = hmd.mdat
    assert mdat is not None
    if otyp in (OT.BOULDER.value, OT.HEAVY_IRON_BALL.value, OT.IRON_CHAIN.value):
        hmd.dmg = dmgval(obj, mdat, _RngLike(rng))
        return
    # C 1130-1141: a mirror shatters -- the bad-luck line, the -2 luck,
    # the mirror goes, and the hit is spoken by the arm's own line
    # (hittxt) with a nominal 1 damage
    if otyp == OT.MIRROR.value:
        if breaktest(obj):
            from .invent import useup  # local import: invent imports nothing cyclic

            events.append(
                MessageEvent(f"You break {simpleonames(obj)}.  That's bad luck!")
            )
            from .attrib import (
                change_luck,
            )  # local import: attrib imports nothing cyclic

            change_luck(hero, -2)
            # C 1134: useup(obj) -- C wins (the stacked-mirror case
            # decrements, it does not consume the whole stack)
            useup(world, hero.id, obj)
            # C: obj = 0 (the mirror is gone); the flags keep the
            # "obj==0 confusion" away
            hmd.unarmed = False
            hmd.get_dmg_bonus = False
            hmd.hittxt = True
        hmd.dmg = 1
        return
    # (ledger row) uhitm.c 1142-1150 -- needs hero-weapon -- the EXPENSIVE_CAMERA arm (release_camera_demon unported)
    # C 1151-1176: a petrifying corpse's touch turns the target to stone
    if otyp == OT.CORPSE.value:
        from .monst import MONS  # local import: the table query

        ptr = MONS[obj.corpsenm] if 0 <= obj.corpsenm < len(MONS) else None
        if ptr is not None and touch_petrifies(ptr):
            hmd.dmg = 1
            hmd.hittxt = True
            # C 1155-1158: the arm's own hit line (the corpse's name,
            # CXN_PFX_THE when dknown else CXN_ARTICLE -- the port's
            # corpse_xname default carries the article for quan 1)
            events.append(
                MessageEvent(f"You hit {_mon_nam(mon)} with {corpse_xname(obj)}.")
            )
            # C 1159: observe_object(obj) -- the DiscoveryEvent intent
            # (the core choke point applies it; rules.py 902)
            events.append(
                DiscoveryEvent(otyp=otyp, item_id=obj.id, mark_encountered=True)
            )
            # C 1160-1161: the !munstone(mon, TRUE) head reduces to the
            # bare minstapetrify call (no stoned monsters exist -- the
            # mthrowu.ohitmon precedent, 682-683); minstapetrify is an
            # effect-yielding producer -- its forced kill is applied
            # before the DEADMONSTER read below
            yield from minstapetrify(world, mon, True, rng)
            if resists_ston(mon):
                # C 1162-1163: the ``break`` -- fall through with dmg 1
                # (the pipeline's nominal-1 floor) under the arm's own
                # hit line; NOT doreturn (C's break reaches the damage
                # application, the early return does not)
                return
            # C 1165-1166: note: hp may be <= 0 even if munstoned==TRUE
            hmd.doreturn = True
            hmd.retval = mon.alive
            return
        # C 1174-1175: the corpse's size + 1 (0 for a non-monster)
        hmd.dmg = (ptr.msize if ptr is not None else 0) + 1
        return
    # (ledger row) uhitm.c 1186-1258 -- needs hero-weapon -- the EGG arm (stale_egg unported; the PM_PYROLISK explode tail is entangled)
    # C 1259-1264: garlic -- an undead (or vampshifter) target flees
    # (is_vampshifter is a named skip: no vampshifter in the port);
    # monflee answers the u.ustuck release generator when the hero is
    # stuck in the fleeing monster
    if otyp == OT.CLOVE_OF_GARLIC.value:
        if is_undead(mdat):
            release = monflee(mon, _dice(rng, 2, 4), False, True, world=world, rng=rng)
            if release is not None:
                yield from release
        hmd.dmg = 1
        return
    # C 1265-1318: the cream pie / blinding venom arms -- the target is
    # woken, blinded (rnd(25) + 20 through the StatusEvent applier, the
    # mthrowu.ohitmon precedent at its blind-venom arm), made angry and
    # the object goes; the final dmg is 0 (C 1317 overwrites the
    # blindinc roll)
    if otyp in (OT.CREAM_PIE.value, OT.BLINDING_VENOM.value):
        mon.sleeping = 0  # C 1267
        # C 1268-1272: can_blnd(&gy.youmonst, ...) reduces to the
        # target's own blind state (the mthrowu.ohitmon precedent:
        # the hero-props read is the props wave)
        if not is_blind(mon):
            if is_blind(hero):
                # C 1273-1275: a blind hero gets the bare splat / splash
                events.append(
                    MessageEvent("Splat!" if otyp == OT.CREAM_PIE.value else "Splash!")
                )
            else:
                # C 1276-1292: the venom's "blinds" line, the pie's
                # "splashes over <mon>'s face" line (the haseyes arm --
                # the floating eye keeps the plain mon_nam)
                from .mondata import mbodypart
                from .monst_defs import BodyPart

                if otyp == OT.BLINDING_VENOM.value:
                    events.append(MessageEvent(f"The venom blinds {_mon_nam(mon)}!"))
                else:
                    whom = _mon_nam(mon)
                    if haseyes(mdat) and mdat.pmidx != PM_FLOATING_EYE:
                        whom = f"{s_suffix(whom)} {mbodypart(mdat, int(BodyPart.FACE))}"
                    # C 1281-1284: The(xname) -- but a stacked, melee
                    # pie reads An(singular(obj, xname))
                    if not hmd.thrown and obj.quan > 1:
                        from .objnam import singular
                        from .hacklib_inflection import an

                        what = an(singular(world, obj))
                    else:
                        what = f"the {OBJECTS[otyp].name}"
                    events.append(
                        MessageEvent(f"{what} {vtense(what, 'splash')} over {whom}!")
                    )
        events += setmangry(world, mon, via_attack=True, rng=rng)
        blindinc = _rnd(rng, 25) + 20
        events.append(StatusEvent(target=mon.id, effect="blind", duration=blindinc))
        # C 1304-1314: the object goes away (thrown -> obfree, melee ->
        # useup); the port's useup covers both (a lone item takes the
        # useupall / delobj path, C's obfree shape)
        from .invent import useup  # local import: invent imports nothing cyclic

        more_than_1 = obj.quan > 1
        useup(world, hero.id, obj)
        if not more_than_1:
            obj = None
        hmd.hittxt = True
        hmd.get_dmg_bonus = False
        hmd.dmg = 0
        return
    # C 1319-1340: the acid venom -- the acid-resistant target shrugs it
    # off, the venom burns otherwise (dmgval); the object goes (C 1327-1337)
    if otyp == OT.ACID_VENOM.value:
        if resists_acid(mon):
            events.append(MessageEvent(f"Your venom hits {_mon_nam(mon)} harmlessly."))
            hmd.dmg = 0
        else:
            events.append(MessageEvent(f"Your venom burns {_mon_nam(mon)}!"))
            hmd.dmg = dmgval(obj, mdat, _RngLike(rng))
        from .invent import useup  # local import: invent imports nothing cyclic

        more_than_1 = obj.quan > 1
        useup(world, hero.id, obj)
        if not more_than_1:
            obj = None
        hmd.hittxt = True
        hmd.get_dmg_bonus = False
        return
    material = int(OBJECTS[otyp].material)
    oclass = int(obj.oclass)
    if material in (int(Material.VEGGY), int(Material.PAPER)) and oclass != int(
        ObjClass.SPBOOK
    ):
        # vegetables (and paper except books) do no damage
        hmd.dmg = 0
        hmd.get_dmg_bonus = False
        return
    # non-weapons can damage because of their weight (but not too much)
    hmd.dmg = (int(obj.owt) + 99) // 100
    hmd.dmg = 1 if hmd.dmg <= 1 else _rnd(rng, hmd.dmg)
    if hmd.dmg > 6:
        hmd.dmg = 6
    # C 1358-1373 (Wave 270): a wet towel has a modest damage bonus
    # beyond its weight, based on its wetness
    if is_wet_towel(obj):
        # a wielded wet towel should probably use whip skill (but NOT by
        # setting TOWEL's oc_skill to P_WHIP -- that would turn the
        # towel into a weptool); due to the low weight and the 1..7
        # wetness, obj.spe is 1..7 here
        doubld = mdat.pmidx == PM_IRON_GOLEM
        hmd.dmg += int(obj.spe) * (2 if doubld else 1)
        # wet towel damage is NOT capped at 6
        hmd.dmg = _rnd(rng, hmd.dmg)
        # usually lose some wetness, deferred until after the hit message
        hmd.dryit = _rn2(rng, int(obj.spe) + 1) > 0
    if hmd.material == int(Material.SILVER) and _mon_hates_silver(mon):
        hmd.dmg += _rnd(rng, 20)
        hmd.silvermsg = hmd.silverobj = True
    if obj.blessed and mon.mdata is not None and hates_blessings(mon.mdata):
        hmd.dmg += _rnd(rng, 4)


def _hmon_hitmon_do_hit(
    world: World,
    hero: Monster,
    hmd: HitmonData,
    mon: Monster,
    obj,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: hmon_hitmon_do_hit (1386-1433) -- the attack-form dispatch.

    An effect-yielding producer (Wave 272): the misc-object arm yields
    its own intents (the corpse petrification, the pie / venom anger),
    so the dispatch passes them through."""
    if obj is None:  # attack with bare hands
        _hmon_hitmon_barehands(world, hero, hmd, mon, rng)
        return
    # (ledger row) uhitm.c 1399-1407 -- needs hero-weapon -- the stone-missile passes_rocks arm
    hmd.saved_oname = cxname(obj)
    oclass = int(obj.oclass)
    if oclass == int(ObjClass.WEAPON) or is_weptool(obj) or oclass == int(ObjClass.GEM):
        _hmon_hitmon_weapon(world, hero, hmd, mon, obj, rng, events)
    elif oclass == int(ObjClass.POTION):
        yield from _hmon_hitmon_potion(world, hero, hmd, mon, obj, rng)
    else:
        if hmd.mdat is not None and hmd.mdat.pmidx == PM_SHADE and not shade_aware(obj):
            hmd.dmg = 0
        else:
            yield from _hmon_hitmon_misc_obj(world, hero, hmd, mon, obj, rng, events)


def _hmon_hitmon_dmg_recalc(
    world: World, hero: Monster, hmd: HitmonData, obj, rng, events: List[Event]
) -> None:
    """C: hmon_hitmon_dmg_recalc (1435-1507) -- the strength (dbon) and
    weapon-skill (weapon_dam_bonus) damage bonuses, and the skill
    training (``use_skill``)."""
    dmgbonus = 0
    uwep = wielded_of(world, hero.id)
    if hmd.get_dmg_bonus:
        # (ledger row) uhitm.c 1450 -- needs udaminc -- the u.udaminc ring-of-increase-damage bonus
        if (
            hmd.thrown != HMON_THROWN
            or obj is None
            or uwep is None
            or not ammo_and_launcher(obj, uwep)
        ):
            strbonus = dbon(current_ability(hero, "str"))
            absbonus = abs(strbonus)
            sign = (strbonus > 0) - (strbonus < 0)
            if hmd.twohits:
                strbonus = ((3 * absbonus + 2) // 4) * sign
            elif hmd.thrown == HMON_MELEE and uwep is not None and bimanual(uwep):
                strbonus = ((3 * absbonus + 1) // 2) * sign
            dmgbonus += strbonus

    if hmd.use_weapon_skill:
        skillwep = obj
        if obj is not None and _projectile(obj) and ammo_and_launcher(obj, uwep):
            skillwep = uwep
        skills = you(hero).skills
        if skills is None:
            skills = Skills()
        dmgbonus += weapon_dam_bonus(
            skills,
            skillwep,
            twoweap=you(hero).twoweap,
            in_hands=skillwep is not None,
            mounted=you(hero).usteed is not None,
            martial=martial_bonus(world),
        )
        if hmd.train_weapon_skill:
            if hmd.thrown:
                wtype = weapon_type(skillwep)
            else:
                wtype = uwep_skill_type(you(hero).twoweap, uwep)
            if wtype != int(Skill.P_NONE):
                msg = use_skill(skills, wtype, 1)
                if msg:
                    events.append(MessageEvent(msg))

    hmd.dmg += dmgbonus
    if hmd.dmg < 1:
        hmd.dmg = 1


def _projectile(obj) -> bool:
    """C: PROJECTILE(obj) -- is_ammo || is_missile."""
    return is_ammo(obj) or is_missile(obj)


def _hmon_hitmon_poison(
    world: World, hero: Monster, hmd: HitmonData, mon: Monster, obj, rng, events
) -> None:
    """C: hmon_hitmon_poison (1509-1538) -- the poisoned-weapon
    application (Wave 260, over the new ``Item.opoisoned``).

    C's shape: the consume lottery ``nopoison = max(10 - owt//10, 2)``
    (a heavy weapon keeps its poison longer); the samurai "dishonorably
    use a poisoned weapon!" line + ``adjalign(-sgn)``; the lawful-coward
    arm; the consume roll clears ``obj.opoisoned`` (a direct Item write
    -- the house rule: an Item's state is not an event-choke-point
    field, the ``set_corpsenm`` / ``curse`` precedent) and defers the
    "no longer poisoned" line to the tail; ``resists_poison`` -> the
    needpoismsg tail; else ``rn2(10)`` -> the 1d6 poison bonus, or the
    poiskilled tail (the lethal kill rides the pipeline's DamageEvent /
    apply_damage, which speaks the death -- the standing row note)."""
    from .attrib import adjalign  # local import: cycle guard

    nopoison = 10 - (int(obj.owt) // 10)
    if nopoison < 2:
        nopoison = 2
    if role_if(world, PM_SAMURAI):
        events.append(MessageEvent("You dishonorably use a poisoned weapon!"))
        adjalign(world, -sgn(_align_type(world)))
    elif _align_type(world) == A_LAWFUL and you(hero).ualign_record > -10:
        events.append(
            MessageEvent("You feel like an evil coward for using a poisoned weapon.")
        )
        adjalign(world, -1)
    if not permapoisoned(obj) and not _rn2(rng, nopoison):
        # remove poison now in case obj ends up in a bones file
        obj.opoisoned = False
        # defer "obj is no longer poisoned" until after hit message
        hmd.unpoisonmsg = True
    if mon.mdata is not None and resists_poison(mon):
        hmd.needpoismsg = True
    elif _rn2(rng, 10):
        # C 1534-1535: rn2(10) NON-zero (the 9-in-10) -> the 1d6 bonus
        hmd.dmg += _rnd(rng, 6)
    else:
        # C 1536-1537: the rare 1-in-10 -> the deadly poison
        hmd.poiskilled = True


def _align_type(world: World) -> int:
    """C: u.ualign.type -- the port's ``World.hero_align`` (the demo's
    constant until the alignment system lands; the role's initial
    alignment is the writer, core.role)."""
    return world.hero_align


def _hmon_hitmon_jousting(
    world: World, hero: Monster, hmd: HitmonData, mon: Monster, obj, rng, events
) -> None:
    """C: hmon_hitmon_jousting (1540-1567) -- the mounted lance joust.

    The joust bonus is C's ``d(2, obj == uwep ? 10 : 2)`` (the lance's
    2d10 when wielded, 2d2 when not -- [was in dmgval()]) and the line
    is C's ``You("joust %s%s", mon_nam(mon), exclam(dmg) | ".")``.
    The joust hit that just broke the never-hit-with-wielded-weapon
    conduct (``weaphit <= 1``) gets its livelog line HERE (C's caller
    gate at 1834-1844 skips a jousting hit, 1840); the port records it
    in ``World.conduct_log`` (the Wave-268 record).  The
    ``jousting < 0`` lance-break tail (needs the weapon-destruction
    machinery) and the ``mhurtle_to_doom`` tail are ledger rows."""
    uwep = wielded_of(world, hero.id)
    # C 1546: d(2, (obj == uwep) ? 10 : 2) -- [was in dmgval()]
    hmd.dmg += _dice(rng, 2, 10 if obj is uwep else 2)
    # C 1547: You("joust %s%s", ...) -- exclam(dmg) when seen
    tail = _exclam(hmd.dmg) if can_see(world, mon.pos) else "."
    events.append(MessageEvent(f"You joust {_mon_nam(mon)}{tail}"))
    # C 1550-1551: the conduct's first hit -- the caller's gate skips a
    # jousting hit (1840), so the log line happens here
    if hmd.weaphit <= 1:
        first_weapon_hit(world, hero, obj)
    # (ledger row) uhitm.c 1553-1563 -- needs item-destruction -- hmon_hitmon_jousting's broken-lance (jousting < 0) shatter tail
    # (ledger row) uhitm.c 1564-1565 -- needs per-instance-monster -- hmon_hitmon_jousting's mhurtle_to_doom tail
    hmd.hittxt = True


def _hmon_hitmon_stagger(
    world: World, hero: Monster, hmd: HitmonData, mon: Monster, rng, events
) -> None:
    """C: hmon_hitmon_stagger (1569-1585) -- the bare-hand stagger roll.

    ``rnd(100) < P_SKILL(P_BARE_HANDED_COMBAT)`` on a not-big,
    not-thick-skinned target; the line's verb is the monster's
    stagger() flavour (Wave 270, mondata.c 1394-1407).  The
    mhurtle_to_doom tail is the ledger row.
    """
    skills = you(hero).skills
    if skills is None:
        skills = Skills()
    skl = skills.skill[int(Skill.P_BARE_HANDED_COMBAT)]
    if _rnd(rng, 100) < skl and hmd.mdat is not None and not bigmonst(hmd.mdat):
        if thick_skinned(hmd.mdat):
            return
        if can_see(world, mon.pos):
            # C 1578-1580 (Wave 270): makeplural(stagger(mon->data,
            # "stagger")) -- the verb follows the monster's locomotion
            # category
            verb = makeplural(stagger(hmd.mdat, "stagger"))
            events.append(
                MessageEvent(f"{_Monnam(mon)} {verb} from your powerful strike!")
            )
        # (ledger row) uhitm.c 1581-1582 -- needs hero-weapon -- the mhurtle_to_doom tail
        hmd.hittxt = True


# ------------------------------------------------------------
# The message tails (C: uhitm.c 1636-1730)
# ------------------------------------------------------------


def _hmon_hitmon_msg_hit(
    world: World, hmd: HitmonData, mon: Monster, obj, events: List[Event]
) -> None:
    """C: hmon_hitmon_msg_hit (1636-1660) -- the hit line.

    The thrown arm is C's ``hit(mshot_xname(obj), mon, exclam(dmg))``
    (1646-1647, zap.c 3570-3582): ``The(<name>) hits
    <mon_nam><exclam>`` -- the missile is the subject, NOT the hero
    (the volley ordinal rides ``mshot_xname`` through ``hmd.shot`` /
    ``hmd.shots``).  The melee verb switch is C's (bash for a shield or
    heavy iron ball, lash for a whip or wet towel, smite for a
    Barbarian, else hit); the sentence is C's ``You <verb>
    <mon_nam><exclam>`` under the port's emoji prefix.
    """
    if hmd.hittxt:
        return
    if hmd.thrown:
        # C's hit() shape: The(mshot_xname(obj)) hits mon_nam(mon)
        name = mshot_xname(obj, hmd.shot, hmd.shots)
        subject = "The " + name[4:] if name.startswith("the ") else f"The {name}"
        tail = _exclam(hmd.dmg) if can_see(world, mon.pos) else "."
        events.append(MessageEvent(f"{subject} hits {_mon_nam(mon)}{tail}"))
        return
    if obj is not None and (
        is_shield(obj) or int(obj.otyp) == _otyp("HEAVY_IRON_BALL")
    ):
        verb = "bash"
    elif obj is not None and (
        OBJECTS[int(obj.otyp)].subtyp == int(Skill.P_WHIP) or is_wet_towel(obj)
    ):
        verb = "lash"
    elif role_if(world, PM_BARBARIAN):
        verb = "smite"
    else:
        verb = "hit"
    tail = _exclam(hmd.dmg) if can_see(world, mon.pos) else "."
    events.append(MessageEvent(f"⚔️ You {verb} {_mon_nam(mon)}{tail}"))


def _otyp(name: str) -> int:
    """The ObjType value by name (the enum lookup helper)."""
    from .objects_enum import ObjType as OT

    return int(OT[name].value)


def _sear_whom(world: World, hmd: HitmonData, mon: Monster) -> str:
    """C: the silver / light message's ``whom``: ``mon_nam(mon)`` (the
    highc'd "It" when the hero cannot see), with the ``s_suffix(...) +
    " flesh"`` tail on a corporeal body (uhitm.c 1694-1695 / 1725-1726)."""
    whom = _mon_nam(mon) if can_see(world, mon.pos) else "It"
    if hmd.mdat is not None and not noncorporeal(hmd.mdat) and not amorphous(hmd.mdat):
        whom = s_suffix(whom) + " flesh"
    return whom


def _hmon_hitmon_msg_silver(
    world: World, hmd: HitmonData, mon: Monster, events: List[Event]
) -> None:
    """C: hmon_hitmon_msg_silver (1662-1699) -- the silver-sear line."""
    whom = _sear_whom(world, hmd, mon)
    if can_see(world, mon.pos):
        if hmd.barehand_silver_rings == 1:
            text = f"Your silver ring sears {whom}!"
        elif hmd.barehand_silver_rings == 2:
            text = f"Your silver rings sear {whom}!"
        elif hmd.silverobj and hmd.saved_oname:
            silver = "" if "silver" in hmd.saved_oname.lower() else "silver "
            text = f"Your {silver}{hmd.saved_oname} sears {whom}!"
        else:
            text = f"The silver sears {whom}!"
    else:
        text = f"{whom} is seared!"
    events.append(MessageEvent("⚔️ " + text))


def _hmon_hitmon_msg_lightobj(
    world: World, hmd: HitmonData, mon: Monster, events: List[Event]
) -> None:
    """C: hmon_hitmon_msg_lightobj (1701-1730) -- the light-sear line."""
    whom = _sear_whom(world, hmd, mon)
    if can_see(world, mon.pos):
        if hmd.saved_oname:
            text = f"{s_suffix(hmd.saved_oname)} radiance penetrates deep into {whom}!"
        else:
            text = f"The light sears {whom}!"
    else:
        text = f"{whom} is seared!"
    events.append(MessageEvent("⚔️ " + text))


# ------------------------------------------------------------
# nohandglow (C: uhitm.c 6314-6337) -- the umconf melee drain
# ------------------------------------------------------------


def _nohandglow(world: World, hero: Monster, mon: Monster, events: List[Event]) -> None:
    """C: nohandglow (6314-6337) -- the confuse-monster scroll's hit
    charge drains on a hand-to-hand hit.

    C's gates: ``!u.umconf || mon->mconf`` returns -- a charge only
    drains while the hero IS charged AND the target is NOT already
    confused (an already-confused target is a no-op: no message, no
    decrement, and the caller's confusion arm below re-tests the same
    flag).  The message ladder is C's: umconf == 1 is the "stop"
    rung, above it the "lessens" rung; ``altfeedback = Blind ||
    Invisible`` swaps the red-glow words for the tingling words (the
    port's ``hero_invis`` is C's Invis, the ``!See_invis`` term folded
    in -- the vision.py precedent).  C's ``hcolor(NH_RED)`` is the
    literal "red" (the scrolls.py charge-arm precedent); ``hands`` is
    C's ``makeplural(body_part(HAND))`` -- the hero always has two
    hands in the subset, so "hands" verbatim (the scrolls.py shape).
    The decrement is a direct write (C's ``u.umconf--``; there is no
    umconf intent -- the charge is the hero's own counter, the
    scrolls.py writer's shape).
    """
    if not you(hero).umconf or is_confused(mon):
        return
    altfeedback = is_blind(hero) or hero_invis(world)
    if you(hero).umconf == 1:
        if altfeedback:
            events.append(MessageEvent("Your hands stop tingling."))
        else:
            events.append(MessageEvent("Your hands stop glowing red."))
    else:
        if altfeedback:
            events.append(MessageEvent("The tingling in your hands lessens."))
        else:
            events.append(MessageEvent("Your hands no longer glow so brightly red."))
    you(hero).umconf -= 1


def _resists_spbook(world: World, mon: Monster, rng) -> bool:
    """C: resist(mon, SPBOOK_CLASS, 0, NOTELL) (zap.c 6114-6172) --
    the magic-resistance lottery at the SPBOOK_CLASS attack level.

    C's SPBOOK_CLASS hits the ``default:`` arm (zap.c 6144-6146):
    ``alev = u.ulevel`` (the spell level, not the scroll's 9); dlev is
    the monster's level clamped to 1..50; ``resisted =
    rn2(100 + alev - dlev) < mtmp->data->mr``.  The draw is spent
    whenever the target carries a table row (C's data is never NULL);
    a flat-stat demo monster has no mr and never resists (the
    scrolls._resists_magic_blast precedent -- same C function, same
    reduction).  damage == 0 and tell == 0, so C's mhp bookkeeping and
    the shieldeff flash are dead here.
    """
    if mon.mdata is None:
        return False
    alev = world.hero_ulevel  # C: u.ulevel (the default arm)
    dlev = min(50, max(1, mon.m_lev))
    return _rn2(rng, 100 + alev - dlev) < mon.mdata.mr


# ------------------------------------------------------------
# hmon_hitmon (C: uhitm.c 1753-1935) -- the guts
# ------------------------------------------------------------


def _hmon_hitmon(
    world: World,
    hero: Monster,
    mon: Monster,
    obj,
    thrown: int,
    dieroll: int,
    twohits: int,
    rng,
    events: List[Event],
    shot: int = 0,
    shots: int = 0,
) -> Generator[List[Event], List[Event], bool]:
    """C: hmon_hitmon (1753-1935) -- the hero's damage pipeline.

    The generator yields the pending intents (the hit message first, then
    the DamageEvent intent) and resumes with the applied world: the
    target's ``alive`` is the ``DEADMONSTER(mon)`` the C body reads.
    Returns C's boolean (does the monster survive?).

    ``shot`` / ``shots`` are C's ``gm.m_shot.i`` / ``.n`` -- the volley
    ordinal the thrown hit line's ``mshot_xname`` reads (C reads the
    global; §5.12 makes it a value).  The melee path (``_hmon``) passes
    the defaults (no volley).
    """
    hmd = HitmonData()
    hmd.thrown = thrown
    hmd.twohits = 0 if thrown else twohits
    hmd.dieroll = dieroll
    hmd.shot = shot
    hmd.shots = shots
    hmd.mdat = mon.mdata
    hmd.weaphit = you(hero).uconduct.weaphit
    hmd.material = (
        int(OBJECTS[int(obj.otyp)].material)
        if obj is not None
        else int(Material.NO_MATERIAL)
    )
    hmd.get_dmg_bonus = True
    uwep = wielded_of(world, hero.id)
    hmd.unarmed = (
        uwep is None
        and which_armor(world, hero, W_ARM) is None
        and which_armor(world, hero, W_ARMS) is None
    )
    hmd.hand_to_hand = thrown == HMON_MELEE or (
        thrown == HMON_APPLIED and uwep is not None and is_pole(uwep)
    )

    yield from _hmon_hitmon_do_hit(world, hero, hmd, mon, obj, rng, events)
    if hmd.doreturn:
        yield from _apply_now(events)
        return hmd.retval

    if hmd.dmg > 0:
        _hmon_hitmon_dmg_recalc(world, hero, hmd, obj, rng, events)

    if hmd.ispoisoned:
        _hmon_hitmon_poison(world, hero, hmd, mon, obj, rng, events)

    if hmd.dmg < 1:
        mon_is_shade = hmd.mdat is not None and hmd.mdat.pmidx == PM_SHADE
        # a negative damage adjustment must not boost the victim's hp
        hmd.dmg = 1 if (hmd.get_dmg_bonus and not mon_is_shade) else 0
        # (ledger row) uhitm.c 1818-1822 -- needs shade -- the shade_miss feedback (core.bhit.shade_miss is not ported)

    # C 1825-1826: the joust tail -- a jousting hit lands its bonus
    # damage and its own "You joust ..." line (hittxt suppresses the
    # ordinary hit line)
    if hmd.jousting:
        _hmon_hitmon_jousting(world, hero, hmd, mon, obj, rng, events)
    elif (
        hmd.unarmed and hmd.dmg > 1 and not thrown and obj is None and not _upolyd(hero)
    ):
        _hmon_hitmon_stagger(world, hero, hmd, mon, rng, events)
    elif (
        not hmd.unarmed
        and hmd.dmg > 1
        and not thrown
        and not _upolyd(hero)
        and not you(hero).twoweap
        and uwep is not None
    ):
        # (ledger row) uhitm.c 1829-1832 -- needs knockback -- the maybe_knockback gate
        pass

    # C 1834-1844: the never-hit-with-wielded-weapon conduct's first
    # hit -- the livelog line (the port records it on the World);
    # logged BEFORE the hp subtraction so a kill lands after it
    uswapwep = which_armor(world, hero, W_SWAPWEP) if you(hero).twoweap else None
    if (
        not hmd.already_killed
        and obj is not None
        and (obj == uwep or (obj == uswapwep and you(hero).twoweap))
        # known_hitum's 'what counts as a weapon' criteria (616-617)
        and (int(obj.oclass) == int(ObjClass.WEAPON) or is_weptool(obj))
        and thrown in (HMON_MELEE, HMON_APPLIED)
        # if jousting, the hit was already logged
        and not hmd.jousting
        # the caller already incremented u.uconduct.weaphit, so C
        # tests for <= 1 (0 cannot happen here)
        and hmd.dmg > 0
        and hmd.weaphit <= 1
    ):
        first_weapon_hit(world, hero, obj)

    # the hit message (C prints it after the hp subtraction but before
    # killed()); the damage intent follows so the death line lands after
    # the hit line (the event stream is applied in order)
    _hmon_hitmon_msg_hit(world, hmd, mon, obj, events)
    # C 1872-1875 (Wave 270): dryit implies a wet towel, so obj is still
    # intact -- the towel dries after the hit message
    if hmd.dryit and obj is not None:
        drymsg = dry_a_towel(obj, -1, True)
        if drymsg:
            events.append(MessageEvent(drymsg))
    if hmd.silvermsg:
        _hmon_hitmon_msg_silver(world, hmd, mon, events)
    if hmd.lightobj:
        _hmon_hitmon_msg_lightobj(world, hmd, mon, events)

    # C 1887-1890: the "no longer poisoned" tail reformat -- the name
    # is saved while obj is still accessible (obj may go away during
    # the kill)
    if hmd.unpoisonmsg and obj is not None:
        hmd.saved_oname = cxname(obj)
    # C 1897-1921: the poison message tails, in C's order (the death
    # line rides the DamageEvent's apply_damage, so the whole stream is
    # ONE batch: hit line -> [deadly...] -> death -> [no longer poisoned.])
    if hmd.needpoismsg:
        events.append(
            MessageEvent(f"The poison doesn't seem to affect {_mon_nam(mon)}.")
        )
    if hmd.poiskilled:
        events.append(MessageEvent("The poison was deadly..."))
    # C 1845: mon->mhp -= hmd.dmg -- the port rides the DamageEvent
    # (apply_damage is the only HP writer); the poison kill (C 1902's
    # xkilled) dies OUTRIGHT even when the weapon damage alone would
    # not land, so the amount is topped up to the monster's hp
    amount = hmd.dmg
    if hmd.poiskilled and mon.alive and mon.hp > amount:
        amount = mon.hp
    if amount > 0:
        events.append(
            DamageEvent(
                target=mon.id,
                amount=amount,
                damage_type=DamageType.MELEE,
                source=hero.id,
            )
        )
    if hmd.unpoisonmsg:
        # C 1919-1921: Your("%s %s no longer poisoned.", saved_oname,
        # vtense(saved_oname, "are")) -- C's LAST word
        events.append(
            MessageEvent(
                f"Your {hmd.saved_oname} "
                f"{vtense(hmd.saved_oname, 'are')} no longer poisoned."
            )
        )
    yield from _apply_now(events)

    # C 1863-1864: DEADMONSTER(mon) -- read after the damage batch;
    # C 1902-1903: the poison kill sets destroyed outright
    hmd.destroyed = hmd.poiskilled or not mon.alive

    # C 1911-1918 (Wave 274): the umconf melee drain -- a charged
    # hand-to-hand hit drains one umconf charge (nohandglow) and, when
    # the target was not already confused, confuses it for a turn.
    # C's arm is the ``else if`` of the poiskilled / destroyed chain
    # (1899-1918), so a destroyed target does NOT drain (the
    # ``not hmd.destroyed`` guard).
    if not hmd.destroyed and you(hero).umconf and hmd.hand_to_hand:
        _nohandglow(world, hero, mon, events)
        if not is_confused(mon):
            # C's resist(mon, SPBOOK_CLASS, 0, NOTELL) -- the mr lottery
            # (the port's scrolls._resists_magic_blast shape)
            if not _resists_spbook(world, mon, rng):
                # C's bare ``mon->mconf = 1``: the silent setter (the
                # apply_confusion >0-duration arm speaks nothing)
                events.append(
                    StatusEvent(
                        target=mon.id, effect="confusion", duration=1, message=False
                    )
                )
                # C's own line (apply_confusion is silent here).  C's
                # ``!mon->mstun && !helpless(mon)`` gate: the port has no
                # monster-stun field, so the sleep stand-in carries the
                # term (the mon-stun ledger row)
                # (ledger row) uhitm.c 1915 -- needs mon-stun -- the ``!mon->mstun`` term of the confusion line
                if not is_asleep(mon) and can_see(world, mon.pos):
                    events.append(MessageEvent(f"{_Monnam(mon)} appears confused."))
        yield from _apply_now(events)

    if hmd.destroyed or hmd.offmap:
        return False

    # C: 1923-1932 -- the wakeup(mon, TRUE) tail
    events.append(StatusEvent(target=mon.id, effect="wake", duration=0))
    # (ledger row) uhitm.c 1927-1932 -- needs knockback -- the mhitm_knockback tail
    yield from _apply_now(events)
    return True


# ------------------------------------------------------------
# hmon (C: uhitm.c 818-834) -- the entry with the anger hooks
# ------------------------------------------------------------


def _hmon(
    world: World,
    hero: Monster,
    mon: Monster,
    obj,
    thrown: int,
    dieroll: int,
    twohits: int,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], bool]:
    """C: hmon (818-834) -- the ``hmon_hitmon`` entry plus the priest /
    shopkeeper / guard anger hooks."""
    # (ledger row) uhitm.c 826-832 -- needs hero-weapon -- the priest / shopkeeper / guard anger arm (ghod_hitsu, angry_guards)
    return (
        yield from _hmon_hitmon(
            world, hero, mon, obj, thrown, dieroll, twohits, rng, events
        )
    )


# ------------------------------------------------------------
# missum (C: uhitm.c 5197-5214)
# ------------------------------------------------------------


def _missum(world: World, mon: Monster) -> List[Event]:
    """C: missum (5197-5214) -- the miss line plus the wake.

    The could_seduce "pretend to be friendly" arm and the monk's
    cumbersome-armor line (wouldhavehit) are the ledger rows; the line
    is C's ``You miss <mon_nam>.``.
    """
    # (ledger row) uhitm.c 5206-5207 -- needs seduce -- the could_seduce "pretend to be friendly" arm
    if can_see(world, mon.pos):
        text = f"🛡️ You miss {_mon_nam(mon)}."
    else:
        text = "🛡️ You miss it."
    events: List[Event] = [MessageEvent(text)]
    if mon.sleeping > 0:
        events.append(StatusEvent(target=mon.id, effect="wake", duration=0))
    return events


# ------------------------------------------------------------
# known_hitum (C: uhitm.c 586-646) -- the hit / miss resolution
# ------------------------------------------------------------


def _known_hitum(
    world: World,
    hero: Monster,
    mon: Monster,
    weapon,
    mhit: bool,
    dieroll: int,
    twohits: int,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], bool]:
    """C: known_hitum (586-646) -- resolve the rolled attack.

    On a miss: ``missum``.  On a hit: ``hmon``; a surviving monster
    gets C's 1-in-25 flee roll on a badly hurt target, an unchanged hp
    turns the hit into a miss (the Vorpal Blade arm) and a long worm's
    tail is cut.  Returns C's ``malive``.
    """
    if not mhit:
        events += _missum(world, mon)
        yield from _apply_now(events)
        return mon.alive

    old_hp = mon.hp
    # C 612-613: the old conduct value -- the Vorpal-Blade restore
    oldweaphit = you(hero).uconduct.weaphit
    # C 616-617: the never-hit-with-wielded-weapon conduct counter --
    # every weapon (or weptool) hit increments it (hmon_hitmon's
    # first_weapon_hit test at 1841-1844 reads the new value)
    if weapon is not None and (
        int(weapon.oclass) == int(ObjClass.WEAPON) or is_weptool(weapon)
    ):
        you(hero).uconduct.weaphit += 1
    slice_or_chop = weapon is not None and (is_blade(weapon) or is_axe(weapon))
    malive = yield from _hmon(
        world, hero, mon, weapon, HMON_MELEE, dieroll, twohits, rng, events
    )
    if malive and mon.alive:
        # C: 625-633 -- the maybe-flee roll (the draw comes first);
        # C 626's ``!engulfing_u(mon)`` gate: a swallowed engulfer
        # never flees (the hero is INSIDE it -- Wave 256)
        from .monmove import _engulfing_u  # local import: cycle breaker
        from .steed import set_ustuck  # local import: cycle breaker

        if (
            _rn2(rng, 25) == 0
            and mon.hp < mon.max_hp // 2
            and not _engulfing_u(world, mon)
        ):
            release = monflee(
                mon,
                _rnd(rng, 100) if _rn2(rng, 3) == 0 else 0,
                False,
                True,
                world=world,
            )
            if release is not None:
                # C's release_hero events (the Wave-256 ustuck head)
                yield from release
            # C 630-632: the second release -- a stuck (not swallowed,
            # not sticking) holder lets go outright
            if (
                you(world.hero).ustuck == mon.id
                and not you(world.hero).uswallow
                and world.hero.mdata is not None
                and not sticks(world.hero.mdata)
            ):
                set_ustuck(world, None)
        # C: 636-640 -- a hit that left the monster's hp unchanged is a
        # miss (the Vorpal-Blade arm) and does NOT break the conduct
        if mon.hp == old_hp:
            mhit = False
            you(hero).uconduct.weaphit = oldweaphit
        if mon.wormno and mhit:
            events += _cutworm(world, mon, slice_or_chop, rng)
            yield from _apply_now(events)
    return malive


# ------------------------------------------------------------
# passive / passive_obj (C: uhitm.c 5864-6195) -- the hero's passive
# defences: the counter-attacks a monster's ATTATT table carries that
# fire when the hero hits it (acid blood, rust touch, the gaze freeze,
# ...) and the object-side erosion they deal to the attacking weapon.
# ------------------------------------------------------------


def _passive_find_attack(mdat: PerMonst) -> Optional[Attack]:
    """C's ``for (i...) if (ptr->mattk[i].aatyp == AT_NONE) break`` scan
    (5878-5883 / 6147-6153): the first AT_NONE slot of the monster's
    attack table (C's passive attack), or None when the table has no
    such slot (C: ``i >= NATTK``)."""
    for atk in mdat.mattk:
        if atk.aatyp == AT_NONE:
            return atk
    return None


def _passive_roll_damage(mon: Monster, mdat: PerMonst, mattk: Attack, rng) -> int:
    """C 5885-5890: the passive damage roll -- ``damn`` dice of ``damd``
    when the attack names its own dice, else ``m_lev + 1`` dice of
    ``damd``, else 0 (C: ``d(mond->m_lev + 1, damd)``)."""
    if mattk.damn:
        return _dice(rng, mattk.damn, mattk.damd)
    if mattk.damd:
        # C 5888: d(mond->m_lev + 1, damd) -- the port's Monster has no
        # m_lev; the species row's level stands in (the fixture shapes
        # carry both)
        return _dice(rng, mdat.mlevel + 1, mattk.damd)
    return 0


def _passive_obj_events(
    world: World, mon: Monster, obj, mattk: Attack, rng
) -> List[Event]:
    """C: passive_obj (6126-6195) -- the object-side passive defences:
    the erosion / disenchantment the attacking object takes.  The port
    only ever receives a NON-null obj (the C 6137-6143 null-object
    fallback is dead there too -- C's own comment says so), so the
    uwep/uswapwep/uarmg pick stays out; the mattk is always supplied
    (the C 6146-6154 internal scan stays out with it).

    C's ``mon->mcan`` gates on the FIRE / ACID arms are named skips
    (the port erodes unconditionally -- the mon-worn-gear rows); the
    steam-vortex exception (6158-6160) stays a named skip too (the
    port has no monster gear to spare).

    C 6193-6194's ``update_inventory()`` is the port's standing
    no-op (the inventory needs no refresh -- the worn.py erode_obj
    precedent)."""
    events: List[Event] = []
    adtyp = mattk.adtyp
    if adtyp == AD_FIRE:
        if not _rn2(rng, 6):
            ev, _code = erode_obj(world, obj, None, ERODE_BURN, 0, rng)
            events += ev
    elif adtyp == AD_ACID:
        if not _rn2(rng, 6):
            ev, _code = erode_obj(world, obj, None, ERODE_CORRODE, EF_GREASE, rng)
            events += ev
    elif adtyp == AD_RUST:
        ev, _code = erode_obj(world, obj, None, ERODE_RUST, EF_GREASE, rng)
        events += ev
    elif adtyp == AD_CORR:
        ev, _code = erode_obj(world, obj, None, ERODE_CORRODE, EF_GREASE, rng)
        events += ev
    elif adtyp == AD_ENCH:
        # C 6181-6186: drain_item's disenchant arm -- a named skip (the
        # item-drain row); C's FALLTHROUGH to default is a no-op too.
        pass
    return events


def _passive_events(
    world: World,
    mon: Monster,
    weapon,
    mhit: bool,
    malive: bool,
    aatyp: int,
    wep_was_destroyed: bool,
    rng,
) -> List[Event]:
    """C: passive (5864-6120) -- the hero's passive defence: the
    counter-attacks the monster's ATTATT table carries that fire when
    the hero hits it.  Returns the event INTENTS (the caller flushes
    them through ``_apply_now`` -- the producer pattern; the draws stay
    at C's call sites).

    The port's shaped subset (the named skips are the module
    docstring's rows):

    - the AD_STON arm's ``done_in_by`` (the killer attribution) is a
      skip -- the petrification itself rides ``do_stone_u`` (the
      Wave-244 shape);
    - the AD_MAGM Antimagic shieldeff arm is a skip -- the magic-
      missile damage always lands (the port's no-reflection shape);
    - the AD_PLYS freeze arms deal NO paralysis (the port has no
      paralysis state -- the mhitm ``passivemm`` precedent): the
      floating-eye gaze arm keeps its cansee / mcansee gates and the
      line, the cube arm keeps its line + ``exercise(A_DEX)``;
    - the resist halves of the cold / fire / elec arms keep the
      ``You feel a mild ...`` lines; the ``ugolemeffects`` calls are
      skips (the golem reaction rows);
    - the cold arm's ``healmon`` / ``split_mon`` reproduction tail is
      a skip (the monster-spawn rows); the ``monnear`` tests ride the
      house ``distmin <= 1`` adjacency idiom;
    - the AD_ELEC arm's ``Shock_resistance`` gate reads the hero's
      prop table (``has_property``), the port's resistance choke
      point; the acid / stone arms read the same way.

    C's ``mon->mcan`` gates on the FIRE / RUST / CORR object arms are
    kept (the flag exists on the port's Monster); the passive_obj
    arms' own mcan gates are the named skips (they erode the hero's
    item, whose carrier is the hero, not the cancelled monster)."""
    mdat = mon.mdata
    if mdat is None:
        return []
    hero = world.hero
    mattk = _passive_find_attack(mdat)
    if mattk is None:
        return []
    tmp = _passive_roll_damage(mon, mdat, mattk, rng)
    events: List[Event] = []
    mhitb = bool(mhit)
    # C 5892-6015: these affect you even if they just died.
    adtyp = mattk.adtyp
    if adtyp == AD_FIRE:
        if mhitb and not mon.mcan and weapon is not None:
            if aatyp == AT_KICK:
                boots = which_armor(world, hero, W_ARMF)
                if boots is not None and not _rn2(rng, 6):
                    ev, _code = erode_obj(
                        world,
                        boots,
                        boots.name,
                        ERODE_BURN,
                        EF_GREASE | EF_VERBOSE,
                        rng,
                    )
                    events += ev
            elif aatyp in (AT_WEAP, AT_CLAW, AT_MAGC, AT_TUCH):
                events += _passive_obj_events(world, mon, weapon, mattk, rng)
    elif adtyp == AD_ACID:
        if mhitb and _rn2(rng, 2) == 0:
            # C 5908-5912: the splash line -- s_suffix(mon_nam) + the
            # liquid name (the port's hliquid stand-in: the plain noun)
            events.append(
                MessageEvent(f"You are splashed by {s_suffix(mon.name)} acid!")
            )
            if not has_property(world, hero, Prop.ACID_RES):
                # C 5915: mdamageu -- the typed intent rides the pump
                # (the Gulpmu precedent; ACID through the port map)
                events.append(
                    DamageEvent(
                        target=hero.id,
                        amount=tmp,
                        damage_type=DamageType.ACID,
                        source=mon.id,
                    )
                )
                monstunseesu(world, M_SEEN_ACID)
            else:
                monstseesu(world, M_SEEN_ACID)
            if not _rn2(rng, 30):
                events += erode_armor(world, hero, ERODE_CORRODE, rng)
        if mhitb and weapon is not None:
            if aatyp == AT_KICK:
                boots = which_armor(world, hero, W_ARMF)
                if boots is not None and not _rn2(rng, 6):
                    ev, _code = erode_obj(
                        world,
                        boots,
                        boots.name,
                        ERODE_CORRODE,
                        EF_GREASE | EF_VERBOSE,
                        rng,
                    )
                    events += ev
            elif aatyp in (AT_WEAP, AT_CLAW, AT_MAGC, AT_TUCH):
                events += _passive_obj_events(world, mon, weapon, mattk, rng)
        events += exercise(world, A_STR, False, rng)
    elif adtyp == AD_STON:
        if mhitb:  # C 5935: successful attack
            protector = attk_protection(int(aatyp))
            # C 5940-5941: a hero using a monster's AT_MAGC attack hits
            # hand to hand -- the gloves protect
            if aatyp == AT_MAGC:
                protector = W_ARMG
            unprotected = (
                protector == 0
                or (
                    protector == W_ARMG
                    and which_armor(world, hero, W_ARMG) is None
                    and weapon is None
                    and not wep_was_destroyed
                )
                or (protector == W_ARMF and which_armor(world, hero, W_ARMF) is None)
                or (protector == W_ARMH and which_armor(world, hero, W_ARMH) is None)
                or (
                    protector == (W_ARMC | W_ARMG)
                    and (
                        which_armor(world, hero, W_ARMC) is None
                        or which_armor(world, hero, W_ARMG) is None
                    )
                )
            )
            if unprotected and not has_property(world, hero, Prop.STONE_RES):
                # C 5952: done_in_by(mon, STONING) -- the killer
                # attribution is a named skip; the petrification
                # itself is the Wave-244 do_stone_u shape (it appends
                # the stone StatusEvent into the SAME scratch list)
                do_stone_u(world, mon, events, rng)
                # C 5953: the M_ATTK_DEF_DIED return -- the caller's
                # malive stays as-is (the port's _hitum has no early
                # exit on it; the death rides the delayed killer)
    elif adtyp == AD_RUST:
        if mhitb and not mon.mcan and weapon is not None:
            if aatyp == AT_KICK:
                boots = which_armor(world, hero, W_ARMF)
                if boots is not None:
                    ev, _code = erode_obj(
                        world,
                        boots,
                        boots.name,
                        ERODE_RUST,
                        EF_GREASE | EF_VERBOSE,
                        rng,
                    )
                    events += ev
            elif aatyp in (AT_WEAP, AT_CLAW, AT_MAGC, AT_TUCH):
                events += _passive_obj_events(world, mon, weapon, mattk, rng)
    elif adtyp == AD_CORR:
        if mhitb and not mon.mcan and weapon is not None:
            if aatyp == AT_KICK:
                boots = which_armor(world, hero, W_ARMF)
                if boots is not None:
                    ev, _code = erode_obj(
                        world,
                        boots,
                        boots.name,
                        ERODE_CORRODE,
                        EF_GREASE | EF_VERBOSE,
                        rng,
                    )
                    events += ev
            elif aatyp in (AT_WEAP, AT_CLAW, AT_MAGC, AT_TUCH):
                events += _passive_obj_events(world, mon, weapon, mattk, rng)
    elif adtyp == AD_MAGM:
        # C 5980-5991: the Antimagic shieldeff arm is a named skip (the
        # reflection row) -- the magic-missile damage always lands
        events.append(
            MessageEvent("You are hit by magic missiles appearing from thin air!")
        )
        # C 5988: mdamageu(mon, tmp) -- the typed intent rides the
        # driver's pump (the Gulpmu precedent; MAGIC_MISSILE through
        # the port map)
        events.append(
            DamageEvent(
                target=hero.id,
                amount=tmp,
                damage_type=DamageType.MAGIC_MISSILE,
                source=mon.id,
            )
        )
        # C 5989: monstunseesu(M_SEEN_MAGR)
        monstunseesu(world, M_SEEN_MAGR)
    elif adtyp == AD_ENCH:
        if mhitb:
            if aatyp == AT_KICK:
                if weapon is not None:
                    events += _passive_obj_events(world, mon, weapon, mattk, rng)
            elif aatyp == AT_BUTT or (AT_STNG <= int(aatyp) < int(AT_WEAP)):
                pass  # C 5997-5999: no object involved
            else:
                events += _passive_obj_events(world, mon, weapon, mattk, rng)
    # C 6017-6118: these only affect you if they still live.
    if malive and not mon.mcan and _rn2(rng, 3) == 0:
        if adtyp == AD_PLYS:
            if mdat.pmidx == PM_FLOATING_EYE:
                if not can_see(world, mon.pos):
                    pass  # C 6023-6025: no gaze without line of sight
                elif not is_blind(mon):
                    # C 6027-6047: the ureflects / Hallucination /
                    # Free_action / freeze arms are named skips (the
                    # paralysis + reflection rows) -- the port has no
                    # paralysis state, so the gaze deals no freeze;
                    # the observable that survives is the cansee gate
                    pass
                else:
                    # C 6048-6053: the blind-monster arm -- the port
                    # has no Adjmonnam, so the plain name carries the
                    # line (the documented rendering divergence)
                    events.append(MessageEvent(f"{mon.name} cannot defend itself."))
                    if not _rn2(rng, 500):
                        # C 6052: change_luck(-1)
                        events.append(StatusEvent(hero.id, "luck", -1))
                        # SKIP: uhitm.c 6051-6052 -- needs luck -- the blind eye's change_luck(-1) (the port has no luck counter; the draw + the intent survive, the uluck write waits for the luck system)
            else:
                # C 6056-6063: the gelatinous-cube freeze arm -- the
                # nomul / multi_reason halves are named skips; the
                # exercise(A_DEX) survives (C 6063)
                events.append(MessageEvent(f"You are frozen by {mon.name}!"))
                events += exercise(world, A_DEX, False, rng)
        elif adtyp == AD_COLD:
            if _adjacent(hero, mon):
                if has_property(world, hero, Prop.COLD_RES):
                    events.append(MessageEvent("You feel a mild chill."))
                    monstseesu(world, M_SEEN_COLD)
                else:
                    monstunseesu(world, M_SEEN_COLD)
                    events.append(MessageEvent("You are suddenly very cold!"))
                    # C 6077: mdamageu -- the typed intent rides the pump
                    events.append(
                        DamageEvent(
                            target=hero.id,
                            amount=tmp,
                            damage_type=DamageType.COLD,
                            source=mon.id,
                        )
                    )
                    # C 6079-6082: the healmon / split_mon reproduction
                    # tail is a named skip (the monster-spawn rows)
        elif adtyp == AD_STUN:
            if not is_stunned(hero):
                events += apply_stun(world, hero.id, tmp)
        elif adtyp == AD_FIRE:
            if _adjacent(hero, mon):
                if has_property(world, hero, Prop.FIRE_RES):
                    events.append(MessageEvent("You feel mildly warm."))
                    monstseesu(world, M_SEEN_FIRE)
                else:
                    monstunseesu(world, M_SEEN_FIRE)
                    events.append(MessageEvent("You are suddenly very hot!"))
                    # C 6100: mdamageu -- the typed intent rides the pump
                    events.append(
                        DamageEvent(
                            target=hero.id,
                            amount=tmp,
                            damage_type=DamageType.FIRE,
                            source=mon.id,
                        )
                    )
        elif adtyp == AD_ELEC:
            if has_property(world, hero, Prop.SHOCK_RES):
                events.append(MessageEvent("You feel a mild tingle."))
                monstseesu(world, M_SEEN_ELEC)
            else:
                monstunseesu(world, M_SEEN_ELEC)
                events.append(MessageEvent("You are jolted with electricity!"))
                # C 6113: mdamageu -- the typed intent rides the pump
                events.append(
                    DamageEvent(
                        target=hero.id,
                        amount=tmp,
                        damage_type=DamageType.LIGHTNING,
                        source=mon.id,
                    )
                )
    return events


def _adjacent(hero: Monster, mon: Monster) -> bool:
    """C's ``monnear(mon, u.ux, u.uy)`` test -- the house ``distmin
    <= 1`` adjacency idiom (the stumble_onto_mimic precedent)."""
    from .hacklib import distmin  # local import: cycle breaker

    return distmin(hero.pos, mon.pos) <= 1


def _cutworm(world: World, mon: Monster, slice_or_chop: bool, rng) -> List[Event]:
    """C: cutworm (worm.c 372-477) at the hero's hit site."""
    from .worm import cutworm

    return cutworm(world, mon, mon.pos[0], mon.pos[1], slice_or_chop, rng)


# ------------------------------------------------------------
# double_punch (C: uhitm.c 735-754)
# ------------------------------------------------------------


def double_punch(world: World, hero: Monster, rng) -> bool:
    """C: double_punch (735-754) -- does the bare-handed hero get a
    second attack?  Only with no weapon and no shield and a skill level
    above basic: ``(skl_lvl - P_BASIC) > rn2(5)``."""
    skills = you(hero).skills
    if skills is None:
        skills = Skills()
    skl_lvl = skills.skill[int(Skill.P_BARE_HANDED_COMBAT)]
    if (
        wielded_of(world, hero.id) is None
        and which_armor(world, hero, W_ARMS) is None
        and skl_lvl > P_BASIC
    ):
        return (skl_lvl - P_BASIC) > _rn2(rng, 5)
    return False


# ------------------------------------------------------------
# The hero's engulf attack (C: uhitm.c 5769-5794 dispatch, 4957-5195
# gulpum) -- the hero swallows a monster.  Wave 250 (the swallow
# system's hero-facing half).
# ------------------------------------------------------------


def _hero_engulf_attack(mdata: Optional[PerMonst]) -> Optional[Attack]:
    """C: the AT_ENGL arm of hitum's mattk switch (5769): the FIRST
    engulf attack the hero's form carries, or None (the human hero and
    every non-engulfer form -- the normal weapon pipeline).  C reads
    the mattk table through the attack-type walk; the port's
    ``attacktype_fordmg`` is the same query (the AD_ANY form)."""
    if mdata is None:
        return None
    return attacktype_fordmg(mdata, AT_ENGL, AD_ANY)


# the row indices the adtyp arms read (C's PM_FOG_CLOUD / PM_GREEN_SLIME
# / PM_MEDUSA reads; the PM_NAMES.index house idiom)
_PM_FOG_CLOUD = PM_NAMES.index("fog cloud")
_PM_GREEN_SLIME = PM_NAMES.index("green slime")
_PM_MEDUSA = PM_NAMES.index("Medusa")


def _fatal_gulp(world: World, hero: Monster, mon: Monster, mattk: Attack) -> bool:
    """C: fatal_gulp (5010-5014) -- the petrify-on-touch or the
    digest-a-rider / digest-a-medusa death: TRUE when swallowing this
    monster would kill the hero.  The stone-resistance read is the
    standing ``prop-system`` query (the Wave-244 ``do_stone_u``
    precedent)."""
    pd = mon.mdata
    assert pd is not None
    from .objects_defs import Prop
    from .props import has_property

    stone_res = has_property(world, hero, Prop.STONE_RES)
    if touch_petrifies(pd) and not stone_res:
        return True
    if mattk.adtyp == AD_DGST and is_rider(pd):
        return True
    if mattk.adtyp == AD_DGST and pd.pmidx == _PM_MEDUSA and not stone_res:
        return True
    return False


def gulpum(
    world: World,
    hero: Monster,
    mon: Monster,
    mattk: Attack,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], int]:
    """C: gulpum (uhitm.c 4957-5195) -- the hero swallows (or digests)
    a monster: the hero-facing half of the swallow system, paired with
    ``core.mhitu.gulpmu`` (the monster-facing half).

    An effect-yielding generator (the mhitu idiom): it YIELDS the event
    intents and the driver (``rules.run_effects``) applies each batch
    before the generator resumes, so the state-dependent reads see the
    applied world.  Returns C's ``M_ATTK_*`` bits (a normal gulp
    returns MISS -- C's fallthrough at 5194; only the digest death and
    the petrify kill return DEF_DIED / AGR_DIED).

    Named skips (the standing tokens, one row each in the module
    docstring): the vampshifter newcham arm (4989-5008 -- no cham
    field), the mlifesaver read (5052-5054 -- no lifesaving state),
    the eating_conducts call (5016-5017 -- no conduct system), the
    corpsenm_digested / afternmv writes (5091-5092), the make_slimed
    call (5099 -- no slime state) and the start/end_engulf display
    halves (4930-4955 -- no map display).  The snuff_lit loop
    (4984-4987, PLAN-LIGHT phase E2) is LIVE: a non-flaming hero
    snuffs the swallowed monster's pack through ``apply.snuff_lit``
    (``flaming(gy.youmonst.data)`` is the gate)."""
    pd = mon.mdata
    assert pd is not None
    # C 4962: the entry draw comes FIRST (the mhitu gulpmu precedent)
    dam = _dice(rng, mattk.damn, mattk.damd)
    hpd = hero.mdata
    u_digest = hpd is not None and digests(hpd)
    u_enfold = hpd is not None and enfolds(hpd)
    expel_verb = "regurgitate" if u_digest else "release" if u_enfold else "expel"

    # C 4980-4981: the engulf_target gate (the hero is the aggressor).
    # C 811-813: the defender-on-the-AGGRESSOR's-square disjunct -- the
    # engulfer already shares the hero's square (the port's distmin 0
    # read; the same stand-in as mattacku's range2), so the C gate is
    # passed WITHOUT the terrain walk (the Wave-265 REVIEW companion).
    from .mhitm import _engulf_target
    from .hacklib import distmin

    if distmin(hero.pos, mon.pos) != 0 and not _engulf_target(world, hero, mon):
        return M_ATTK_MISS

    # C 4983: the head gate -- ``!(u_digest && uhunger >= 1500) &&
    # !uswallow``: a SATIATED digesting hero does NOT run the head (it
    # is already inside its prey); everyone else (and a hungry
    # digesting hero) runs the head unless the hero is ALREADY
    # swallowed (the per-attack arm).
    if (not (u_digest and you(hero).uhunger >= 1500)) and not you(hero).uswallow:
        # C 4984-4987: the snuff_lit loop (PLAN-LIGHT phase E2) -- a
        # flaming hero does not snuff; otherwise every lit object in
        # the swallowed monster's pack snuffs through apply.snuff_lit.
        # The loop walks a snapshot of the pack: snuffing never
        # removes the item, but the read must see the pack as it was
        # (C's chain walk is likewise read-then-advance).
        if hpd is not None and not flaming(hpd):
            from .apply import snuff_lit as _snuff_lit

            for _obj in list(mon.inventory):
                _ev, _snuffed = _snuff_lit(world, _obj)
                if _snuffed:
                    events += _ev
        # C 4989-5008: the vampshifter newcham arm -- NAMED SKIP (the
        # port carries no per-monster cham field; the standing `cham` row)
        # C 5010-5014: fatal_gulp
        fatal = _fatal_gulp(world, hero, mon, mattk)
        # C 5016-5017: eating_conducts -- NAMED SKIP (no conduct system)
        if fatal and not is_rider(pd):  # C 5019-5031: the petrify arm
            mnam = monname(pd, _mgender(mon))
            if not type_is_pname(pd):
                from .hacklib_inflection import an

                mnam = an(mnam)
            events.append(
                MessageEvent(f"You {'englut' if u_digest else 'engulf'} {mnam}.")
            )
            # C 5031: instapetrify(kbuf) -- the port's do_stone_u (the
            # HERO petrifies; the kbuf killer name rides the intent's
            # message field, the Wave-244 carrier)
            do_stone_u(world, mon, events, rng)
            yield from _apply_now(events)
            return M_ATTK_AGR_DIED if not mon.alive else M_ATTK_MISS
        # C 5032-5034: start_engulf (the message-only port; the tmp_at
        # display is the named skip) + the adtyp switch
        if u_digest:
            events.append(MessageEvent(f"You swallow {_mon_nam(mon)} whole!"))
        elif u_enfold:
            events.append(MessageEvent(f"You enclose {_mon_nam(mon)}!"))
        else:
            events.append(MessageEvent(f"You engulf {_mon_nam(mon)}!"))
        if mattk.adtyp == AD_DGST:
            # C 5037-5045: the rider arm -- a rider in the AD_DGST
            # switch kills the HERO ("digesting any of it is fatal" +
            # done(DIED)); C's 5019 `fatal_gulp && !is_rider` sends the
            # rider PAST the petrify head into this arm (the Wave-265
            # REVIEW fix -- the port used to fall into the forced-kill
            # arm and kill the rider instead).
            if is_rider(pd):
                events.append(
                    MessageEvent("Unfortunately, digesting any of it is fatal.")
                )
                # C 5039: end_engulf (the display end is the named skip)
                # C 5040-5043: svk.killer.name + done(DIED) -- the hero's
                # death rides apply_damage directly (the _touch_of_death
                # idiom: the DamageEvent it returns is already applied)
                from .rules import apply_damage

                kbuf = f"unwisely tried to eat {monname(pd, _mgender(mon))}"
                yield from _apply_now(events)
                yield [
                    e
                    for e in apply_damage(
                        world, hero.id, hero.hp, DamageType.DEATH, kbuf, message=False
                    )
                    if not isinstance(e, DamageEvent)
                ]
                return M_ATTK_MISS  # C 5044 (the lifesaved shape)
            # C 5047-5050: Slow_digestion -- named skip (no prop read)
            # C 5052-5054: the mlifesaver read -- NAMED SKIP
            # C 5056: newuhs(FALSE)
            from .hunger import newuhs

            events += newuhs(world, hero.id, False, rng)
            # C 5063-5064: gm.mswallower = &gy.youmonst; xkilled(mdef,
            # XKILL_GIVEMSG | XKILL_NOCORPSE) -- the forced kill rides
            # the INTENT (the _ad_curs idiom: apply_damage's returned
            # DamageEvent would be re-applied by the driver's pump)
            world.mswallower = hero.id
            # C 5063-5064: the mswallower window.  A swallowed victim's
            # death is CONTAINED (C's xkilled computes wasinside and the
            # corpse_chance funnel answers FALSE WITHOUT mon_explodes for
            # an AT_BOOM spore, mon.c 3214-3236); the port's death hook
            # fires inside the forced kill, so World.suppress_boom rides
            # the window and the hook honours it (scrolls.
            # monster_death_effects reads + clears it).
            world.suppress_boom = True
            events.append(
                DamageEvent(
                    target=mon.id,
                    amount=mon.hp,
                    damage_type=DamageType.MELEE,
                    source=hero.id,
                )
            )
            yield from _apply_now(events)
            # the hook consumed the containment (or there was no AT_BOOM);
            # clear unconditionally so the flag cannot linger past the window
            world.suppress_boom = False
            if not mon.alive:
                # C 5068-5103: the total-digestion arm
                tmp = 1 + (pd.cwt >> 8)
                from .adarms import corpse_chance

                # C 5070: corpse_chance(mdef, &gy.youmonst, TRUE) -- the
                # hero is the explicit killer + was_swallowed
                has_corpse, cc_events = corpse_chance(
                    world, mon, hero, rng, was_swallowed=True
                )
                events += cc_events
                from .monst import G_NOCORPSE

                if has_corpse and not (
                    world.mon_state.mvitals[monsndx(pd)].mvflags & G_NOCORPSE
                ):
                    # C 5073: nutrition only if there can be a corpse
                    you(hero).uhunger += (pd.cnutrit + 1) // 2
                else:
                    tmp = 0
                # C 5077-5094: msgbuf "You totally digest %s." prints in
                # BOTH arms; the "You digest %s." line + the nomul ride
                # the tmp != 0 arm only (else just the one line)
                digest_msg = f"You totally digest {_mon_nam(mon)}."
                events.append(MessageEvent(digest_msg))
                if tmp != 0:
                    events.append(MessageEvent(f"You digest {_mon_nam(mon)}."))
                    # C 5085-5086: Slow_digestion doubles tmp -- named skip
                    from .hack import nomul

                    events += nomul(world, -tmp)
                    world.multi_reason = "digesting something"  # C 5088
                    world.nomovemsg = digest_msg  # C 5089
                    # C 5091-5092: the corpsenm_digested / afternmv writes
                    # -- NAMED SKIP (no afternmv machinery)
                # C 5095-5102: the green-slime / exercise tail
                if pd.pmidx == _PM_GREEN_SLIME:
                    events.append(
                        MessageEvent(
                            f"{the(monname(pd, _mgender(mon)))} isn't sitting well with you."
                        )
                    )
                    # C 5098: make_slimed(5L, ...) -- NAMED SKIP (no slime state)
                else:
                    from .attrib import A_CON

                    events += exercise(world, A_CON, True, rng)
                world.mswallower = None  # C 5104
                # C 5105: end_engulf -- the display end is the named skip
                yield from _apply_now(events)
                return M_ATTK_DEF_DIED  # C 5106
            # C 5065-5067: the monster lifesaved -- the hurried
            # regurgitate line (the port has no lifesaving state, so
            # this arm is dead; kept for shape).  C 5104's mswallower
            # clear rides this branch too (the REVIEW fix -- the dead
            # branch used to leave gm.mswallower set).
            events.append(
                MessageEvent("You hurriedly regurgitate the sizzling in your stomach.")
            )
            world.mswallower = None
            yield from _apply_now(events)
            return M_ATTK_DEF_DIED
        elif mattk.adtyp == AD_PHYS:
            # C 5107-5119: the fog-cloud / squashed / pummeled arms.
            # C 5108: the fog-cloud test reads the HERO's form
            # (gy.youmonst.data); the breathless / amphibious / flaming
            # reads (5110) read the VICTIM's row (pd) -- the Wave-265
            # REVIEW fix (the port tested both on the victim).
            if hpd is not None and hpd.pmidx == _PM_FOG_CLOUD:
                events.append(
                    MessageEvent(f"{_Monnam(mon)} is laden with your moisture.")
                )
                if (breathless(pd) or amphibious(pd)) and not flaming(pd):
                    dam = 0
                    events.append(MessageEvent(f"{_Monnam(mon)} seems unharmed."))
            else:
                events.append(
                    MessageEvent(
                        f"{_Monnam(mon)} is {'being squashed' if u_enfold else 'pummeled with your debris'}!"
                    )
                )
        elif mattk.adtyp == AD_ACID:
            # C 5120-5126: the goo arm
            events.append(MessageEvent(f"{_Monnam(mon)} is covered with your goo!"))
            if resists_acid(mon):
                events.append(MessageEvent(f"It seems harmless to {_mon_nam(mon)}."))
                dam = 0
        elif mattk.adtyp == AD_BLND:
            # C 5127-5139: the blindness arm (the port's can_blnd
            # reduction: haseyes + not-already-blind, the _ad_blnd
            # precedent; C's mcansee line reads the port's blind state)
            from .rules import apply_blind

            if haseyes(pd) and mon.blind <= 0:
                events.append(MessageEvent(f"{_Monnam(mon)} can't see in there!"))
                newdam = dam + mon.blind
                if newdam > 127:
                    newdam = 127
                events += apply_blind(world, mon.id, newdam)
            dam = 0
        elif mattk.adtyp == AD_ELEC:
            # C 5140-5151: the electricity arm
            if _rn2(rng, 2) == 0:
                events.append(
                    MessageEvent(
                        f"The air around {_mon_nam(mon)} crackles with electricity."
                    )
                )
                if resists_elec(mon):
                    events.append(MessageEvent(f"{_Monnam(mon)} seems unhurt."))
                    dam = 0
                from .monmove import golemeffects

                events += golemeffects(world, mon, AD_ELEC, dam)
            else:
                dam = 0
        elif mattk.adtyp == AD_COLD:
            # C 5152-5162: the cold arm
            if _rn2(rng, 2) == 0:
                if resists_cold(mon):
                    events.append(MessageEvent(f"{_Monnam(mon)} seems mildly chilly."))
                    dam = 0
                else:
                    events.append(MessageEvent(f"{_Monnam(mon)} is freezing to death!"))
                from .monmove import golemeffects

                events += golemeffects(world, mon, AD_COLD, dam)
            else:
                dam = 0
        elif mattk.adtyp == AD_FIRE:
            # C 5163-5173: the fire arm
            if _rn2(rng, 2) == 0:
                if resists_fire(mon):
                    events.append(MessageEvent(f"{_Monnam(mon)} seems mildly hot."))
                    dam = 0
                else:
                    events.append(
                        MessageEvent(f"{_Monnam(mon)} is burning to a crisp!")
                    )
                from .monmove import golemeffects

                events += golemeffects(world, mon, AD_FIRE, dam)
            else:
                dam = 0
        elif mattk.adtyp == AD_DREN:
            # C 5174-5178: the energy-drain arm
            if _rn2(rng, 4) == 0:
                from .adarms import _xdrainenergym

                _xdrainenergym(world, mon, True, rng, events)
            dam = 0
        # C 5180-5186: end_engulf (display named skip) + the damage
        # application
        from .mhitu import adtyp_to_damage

        # C 5181: the damage rides the intent (the _ad_curs / _ad_tlpt
        # idiom -- apply_damage's returned DamageEvent would be
        # RE-APPLIED by the driver's run_effects pump, doubling the hit)
        events.append(
            DamageEvent(
                target=mon.id,
                amount=dam,
                damage_type=adtyp_to_damage(mattk.adtyp),
                source=hero.id,
            )
        )
        yield from _apply_now(events)
        if not mon.alive:  # C 5182-5185: DEADMONSTER -> killed -> DEF_DIED
            return M_ATTK_DEF_DIED
        # C 5187-5191: the expel line + the animal-taste tail
        events.append(MessageEvent(f"You {expel_verb} {_mon_nam(mon)}!"))
        if u_digest and hpd is not None and is_animal(hpd):
            events.append(
                MessageEvent(
                    f"Obviously, you didn't like {s_suffix(_mon_nam(mon))} taste."
                )
            )
        yield from _apply_now(events)
        return M_ATTK_MISS  # C 5194: the fallthrough (a normal gulp)
    yield from _apply_now(events)
    return M_ATTK_MISS


# ------------------------------------------------------------
# the mimic reveal helpers (C: uhitm.c 6200-6297, Wave 259)
# ------------------------------------------------------------


def that_is_a_mimic(
    world: World,
    mon: Monster,
    events: List[Event],
    reveal: bool = True,
    omit_wait: bool = False,
) -> None:
    """C: that_is_a_mimic (6200-6276) -- the "Wait!  That's %s!"
    reveal line for a disguised monster, then the optional ``seemimic``.

    The port's NAME-ARM reductions (C's glyph / defsyms / object-from-map
    machinery has no port home -- the named display skips):

    - Blind: C reads the generic "a monster" (the Blind_telepat arms
      are dead -- no blind-telepathy state);
    - the glyph-shape formats (the furniture / object / monster glyph
      lines) all reduce to the ``a_monnam`` tail below -- the port has
      no glyph_at / defsyms.explanation;
    - ``minvis && !See_invisible``: the generic "a monster";
    - ``M_AP_MONSTER``: ``an(mon.name)`` (C's x_monnam EXACT_NAME);
    - a sleeping (or stuck -- the port's mfrozen stand-in) OBJECT- or
      FURNITURE-shaped mimic: ``an("sleeping " + mon.name)`` (C's
      x_monnam "sleeping" arm -- C's own BUG comment about a paralyzed
      mimic rides along);
    - otherwise: ``an(mon.name)`` (C's ``a_monnam(mtmp)``).

    ``omit_wait`` drops the "Wait!  " prefix (C's MIM_OMIT_WAIT)."""
    from .hacklib import is_blind
    from .hacklib_inflection import an

    if is_blind(world.hero):
        what = "a monster"
        fmt = "Wait!  That's %s!"
    elif mon.minvis and not _see_invisible(world, mon):
        what = "a monster"
        fmt = "Wait!  That's %s!"
    elif mon.m_ap_type == int(MapAppearance.M_AP_MONSTER):
        what = an(mon.name)
        fmt = "Wait!  That's %s!"
    elif (
        mon.mdata is not None
        and mon.mdata.mlet == S_MIMIC
        and mon.m_ap_type
        in (int(MapAppearance.M_AP_OBJECT), int(MapAppearance.M_AP_FURNITURE))
        # C's mfrozen has no port field -- the stuck stand-in (the
        # types.py mcanmove/mfrozen note; C's own BUG comment about a
        # paralyzed mimic riding the sleeping arm is the same reduction)
        and (mon.sleeping or mon.stuck)
    ):
        what = an(f"sleeping {mon.name}")
        fmt = "Wait!  That's %s!"
    else:
        what = an(mon.name)
        fmt = "Wait!  That's %s!"
    text = fmt.replace("%s", what)
    if omit_wait:
        text = text.removeprefix("Wait!  ")
    events.append(MessageEvent(text))
    if reveal:
        from .monmove import seemimic  # local import: monmove imports uhitm lazily

        seemimic(world, mon)


def _see_invisible(world: World, mon: Monster) -> bool:
    """C: See_invisible -- the hero's see-invisible state.  The port
    has no per-hero intrinsic table yet; the stand-in is the hero's own
    ``minvis``-shaped query (always False for a normal hero -- the
    generic arm then reads, which is C's Blind-equivalent answer).
    Documented reduction; the ledger row is the module docstring's
    ``that_is_a_mimic`` note."""
    return False


def stumble_onto_mimic(world: World, mon: Monster, events: List[Event]) -> None:
    """C: stumble_onto_mimic (6281-6297) -- the hero blunders onto a
    disguised monster: the reveal line (MIM_REVEAL), the stuck arm and
    the wake.

    C's ``m_next2u(mtmp)`` (the adjacent-square test) reduces to the
    port's ``distmin <= 1`` (the hero-adjacency stand-in, the house
    idiom); C's ``wakeup(mtmp, FALSE)`` rides the ``wake`` StatusEvent
    (the rules choke point); C's trailing ``map_invisible`` is the
    standing display no-op."""
    from .hacklib import distmin

    that_is_a_mimic(world, mon, events, reveal=True)
    hero = world.hero
    if (
        you(hero).ustuck is None
        and not mon.mflee
        and mon.mdata is not None
        and dmgtype(mon.mdata, AD_STCK)
        and distmin(hero.pos, mon.pos) <= 1
    ):
        from .steed import set_ustuck  # local import: steed reads no cycle

        set_ustuck(world, mon)
    events.append(StatusEvent(target=mon.id, effect="wake"))


# ------------------------------------------------------------
# hitum (C: uhitm.c 757-815) -- the hero's attack on one monster
# ------------------------------------------------------------


def _hitum(
    world: World,
    hero: Monster,
    mon: Monster,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], bool]:
    """C: hitum (757-815) -- the hero's attack on ``mon``.

    The to-hit is the port's ``known_hitum`` threshold model (see the
    module docstring); the hit then resolves through ``_known_hitum``.
    The two-weapon / double-punch second attack rides C's ``twohits``
    flag.
    NOTE (the Wave-265 REVIEW doc line): C's AT_ENGL intercept (5769)
    lives in ``hmonas`` -- the polymorphed-hero loop over ALL attacks --
    and C's double_punch draw (735) runs BEFORE it; the port grafts the
    intercept into this single-attack pipeline, so an unarmed poly'd
    hero spends the double_punch draw and a second engulf attack of the
    same form is never seen (the documented house simplification).  C's attack_checks stumble head (254-266) runs FIRST
    (Wave 259): a disguised, un-sensed target is stumbled onto --
    the reveal consumes the attack and the weapon pipeline does not
    run.  C's ``sensemon`` / ``glyph_is_warning`` / ``glyph_is_invisible``
    / ``Protection_from_shape_changers`` terms are named skips (no
    monster-sense / warning-glyph / shape-change-protection state).
    """
    # C 254-266: the stumble head -- a disguised target is revealed
    # and the attack is consumed (no to-hit roll)
    if (
        mon.m_ap_type
        and mon.m_ap_type != int(MapAppearance.M_AP_NOTHING)
        and not can_see(world, mon.pos)
    ):
        stumble_onto_mimic(world, mon, events)
        yield from _apply_now(events)
        return mon.alive
    mdat = mon.mdata
    assert mdat is not None
    weapon = wielded_of(world, hero.id)
    twoweap = you(hero).twoweap
    secondwep = which_armor(world, hero, W_SWAPWEP) if twoweap else None

    # (ledger row) uhitm.c 769-771 -- needs artifact -- the Cleaver cleave dispatch (hitum_cleave)
    if weapon is not None:
        twohits = 1 if twoweap else 0
    else:
        twohits = 1 if double_punch(world, hero, rng) else 0

    # C 5769-5794: the AT_ENGL dispatch -- when the HERO's form carries
    # an engulfer attack, the hit routes to gulpum (the hero swallows
    # the monster) instead of the weapon pipeline.  C's mattk switch
    # reads the ATTACKER's form (gy.youmonst.data->mattk), so the port
    # reads the hero's own form row here.
    hero_atk = _hero_engulf_attack(hero.mdata)
    if hero_atk is not None:
        threshold = known_hitum(mdat, hero) + _weapon_hit_bonus(
            world, hero, weapon, mdat
        )
        dieroll = _rnd(rng, 20)
        mhit = dieroll <= threshold
        if mhit:
            events += exercise(world, A_DEX, True, rng)
        if mhit:
            # C 5776-5790: the shade arm + the failed_grab gate, then
            # gulpum
            if mdat.pmidx == PM_SHADE:
                # C 5776-5778: the shade arm -- the message IS the whole
                # attack (C's break at 5794 exits hitum; the weapon
                # pipeline must NOT run)
                events.append(
                    MessageEvent(f"Your attempt to surround {mon.name} is harmless.")
                )
                yield from _apply_now(events)
                return mon.alive
            elif failed_grab(hero, mon, hero_atk):
                # C 5779-5780: the non-shade miss (the message was given
                # inside failed_grab; C's break at 5794 exits hitum)
                yield from _apply_now(events)
                return mon.alive
            else:
                result = yield from gulpum(world, hero, mon, hero_atk, rng, events)
                yield from _apply_now(events)
                # C 5783-5789: the zombie / mummy sickness tail
                if (
                    result == M_ATTK_DEF_DIED
                    and mdat.mlet in (S_ZOMBIE, S_MUMMY)
                    and _rn2(rng, 5)
                ):
                    # C 5784-5787: make_sick(10L, ...) -- NAMED SKIP (no
                    # sick state; the port has no Sick status yet).  C
                    # 5788: mdamageu(mon, rnd(8)) -- the damage rides
                    # the INTENT (apply_damage's returned DamageEvent
                    # would be re-applied by the driver's pump); the
                    # "You feel sick." line is dropped with the state
                    # (the botl.py:1004 sick-row wording).
                    events.append(MessageEvent("You feel sick."))
                    events.append(
                        DamageEvent(
                            target=hero.id,
                            amount=_rnd(rng, 8),
                            damage_type=DamageType.MELEE,
                            source=mon.id,
                        )
                    )
                yield from _apply_now(events)
                return mon.alive
        else:
            events += _missum(world, mon)
            yield from _apply_now(events)
            return mon.alive

    threshold = known_hitum(mdat, hero) + _weapon_hit_bonus(world, hero, weapon, mdat)
    dieroll = _rnd(rng, 20)
    mhit = dieroll <= threshold
    if mhit:
        events += exercise(world, A_DEX, True, rng)

    malive = yield from _known_hitum(
        world, hero, mon, weapon, mhit, dieroll, twohits, rng, events
    )
    # C 787-789: the weapon-destroyed flag + the passive counter-attack
    wep_was_destroyed = weapon is not None and wielded_of(world, hero.id) is None
    events += _passive_events(
        world, mon, weapon, mhit, bool(malive), AT_WEAP, wep_was_destroyed, rng
    )
    yield from _apply_now(events)

    # C: 797-812 -- the second attack (two-weapon combat or double punch)
    if twohits and malive and mon.alive:
        # (ledger row) uhitm.c 797-799 -- needs hero-weapon -- the second-attack gates (override_confirmation / gm.multi / u.umortality)
        threshold2 = known_hitum(mdat, hero) + _weapon_hit_bonus(
            world, hero, secondwep, mdat
        )
        dieroll2 = _rnd(rng, 20)
        mhit2 = dieroll2 <= threshold2
        if mhit2:
            events += exercise(world, A_DEX, True, rng)
        malive = yield from _known_hitum(
            world, hero, mon, secondwep, mhit2, dieroll2, 2, rng, events
        )
        # C 808-811: the second passive counter-attack only occurs if
        # the second attack hits
        if mhit2:
            events += _passive_events(
                world,
                mon,
                secondwep,
                mhit2,
                bool(malive),
                AT_WEAP,
                secondwep is not None and wielded_of(world, hero.id) is None,
                rng,
            )
            yield from _apply_now(events)

    return malive


# ------------------------------------------------------------
# The main entry point (C: do_attack's hero attack tail + hitum)
# ------------------------------------------------------------


def uhitm(world: World, mon_id: str, rng) -> List[Event]:
    """The hero attacks the monster at ``mon_id`` (C: do_attack's hero
    attack tail, uhitm.c 564-582 -> hitum 757-815).

    The effect-yielding producer (``_hitum``) is driven here through
    ``core.rules.run_effects``: every emitted intent batch is applied
    through the choke points before the producer resumes.  Returns the
    applied event stream.  Targets without a ``PerMonst`` type
    (``mon.mdata is None``) are not handled here; they use the simple
    melee path in ``step``.
    """
    mon = world.actors[mon_id]
    hero = world.hero
    if mon.mdata is None or not mon.alive or not hero.alive:
        return []
    events: List[Event] = []
    _value, applied = run_effects(world, _hitum(world, hero, mon, rng, events), rng)
    return applied


# ------------------------------------------------------------
# STUBs -- the C API surface, filled by the named ports
# ------------------------------------------------------------


def hitum(mon: Monster, mattk: Attack) -> bool:
    """STUB (C: hitum, uhitm.c 757-815): the hero's full hit handler for one of the
    monster's attack forms.  The live port is the ``uhitm`` entry point
    (the ``_hitum`` generator); this C-shaped signature is the stub the
    remaining attack-form callers will use."""
    raise NotImplementedError("hitum: the C-shaped entry is not ported yet")


def hmon_hitmon(mon: Monster, obj, hitbonus: int, dambonus: int) -> bool:
    """STUB (C: hmon_hitmon, uhitm.c 1753-1935): the C-shaped
    ``hmon_hitmon(mon, obj, thrown, dieroll)`` entry.  The live port is
    the ``_hmon_hitmon`` generator."""
    raise NotImplementedError("hmon_hitmon: the C-shaped entry is not ported yet")


def hitum_cleave(mon: Monster, mattk: Attack) -> bool:
    """STUB (C: hitum_cleave, uhitm.c 650-731): cleaving the kill to adjacent monsters.
    Needs the hero weapon (two-handed cleave) and the adjacency scan --
    the hero weapon / mon.c ports."""
    raise NotImplementedError("hitum_cleave: cleaving is not ported yet")


def _hmon_hitmon_potion(
    world: World, hero: Monster, hmd: HitmonData, mon: Monster, obj: Item, rng
) -> Generator[List[Event], List[Event], None]:
    """C: hmon_hitmon_potion (uhitm.c 1094-1116): the applied-potion
    arm of hmon_hitmon_do_hit -- a wielded potion bashing a monster.

    The split / freeinv / potionhit sequence is C's (1100-1106):
    a stack splits off one, a lone potion leaves the hand, then
    ``potionhit(mon, obj, hmd->hand_to_hand ? POTHIT_HERO_BASH :
    POTHIT_HERO_THROW)``.  The death read sets ``doreturn`` /
    ``retval`` (1107-1110); the ``hittxt`` / ``mdat`` / ``dmg = 1``
    tail (1112-1115) is the port's HitmonData shape.

    ``potionhit`` is YIELDED FROM, not driven through
    ``potionhit_events``: the arm sits inside a producer, so its
    intents leave through the caller's driver like every other arm of
    ``_hmon_hitmon_do_hit`` -- the crash line, the damage and the
    death reach the event stream, and the ``mon.alive`` read below
    sees the applied kill."""
    from .invent import freeinv
    from .mkobj import splitobj
    from .potions import POTHIT_HERO_BASH, POTHIT_HERO_THROW, potionhit
    from .wield import setuwep

    if obj.quan > 1:
        obj = splitobj(world, obj, 1)
    else:
        setuwep(world, hero, None)
    freeinv(world, hero.id, obj)
    yield from potionhit(
        world,
        mon,
        obj,
        POTHIT_HERO_BASH if hmd.hand_to_hand else POTHIT_HERO_THROW,
        rng,
    )
    if not mon.alive:
        hmd.doreturn = True
        hmd.retval = False
        return
    hmd.hittxt = True
    hmd.mdat = mon.mdata
    hmd.dmg = 0 if (mon.mdata is not None and mon.mdata.pmidx == PM_SHADE) else 1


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
    objects -- all of them when the target wears body armor."""
    raise NotImplementedError("steal_it: the theft machinery is not ported yet")


def mhitm_mgc_atk_negated(magr: Monster, mdef: Monster, verbosely: bool) -> bool:
    """STUB (C: mhitm_mgc_atk_negated, uhitm.c 74-99): whether the target's armor /
    protection negates a magical attack.  Needs the equipment /
    ``magic_negation`` machinery.  The do_wear / artifact ports."""
    raise NotImplementedError("mhitm_mgc_atk_negated: equipment is not ported yet")


def joust(world: World, hero: Monster, mon: Monster, obj, rng) -> int:
    """C: joust (uhitm.c 2097-2129) -- the mounted lance joust roll.

    Returns C's triple: 1 a joust hit, 0 an ordinary hit, -1 a joust
    that breaks the lance.  The roll is C's ``rn2(5) < skill_rating``
    (the expert:80% / skilled:60% / basic:40% / unskilled:20% odds);
    the skill is the lance skill, degraded by the two-weapon skill when
    two-weapon fighting, and restricted counts as unskilled.

    The ``Fumbling || Stunned`` term keeps only the ``Stunned`` half
    (no fumbling state -- a ledger row); the ``u.utrap`` sanity term is
    a ledger row (no trap state on the hero); the ``-1`` lance-break
    lottery (``rnl(50) == 49 && !unsolid && !obj_resists``) is a ledger
    row (needs the weapon-destruction machinery), so this function
    never returns -1 yet."""
    # (ledger row) uhitm.c 2103-2104 -- needs fumbling -- joust's Fumbling term (no fumbling state)
    if is_stunned(hero):
        return 0
    # C 2106: sanity -- the lance must be wielded to joust
    uwep = wielded_of(world, hero.id)
    uswapwep = which_armor(world, hero, W_SWAPWEP) if you(hero).twoweap else None
    if obj != uwep and (obj != uswapwep or not you(hero).twoweap):
        return 0
    # (ledger row) uhitm.c 2111-2112 -- needs utrap-type -- joust's u.utrap term (no trap state on the hero)
    skills = you(hero).skills
    if skills is None:
        skills = Skills()
    # C 2115-2119: the lance skill, worse of the two-weapon skill
    skill_rating = skills.skill[int(Skill.P_LANCE)]
    if you(hero).twoweap and (
        skills.skill[int(Skill.P_TWO_WEAPON_COMBAT)] < skill_rating
    ):
        skill_rating = skills.skill[int(Skill.P_TWO_WEAPON_COMBAT)]
    if skill_rating == P_ISRESTRICTED:
        skill_rating = P_UNSKILLED
    # C 2122: the odds -- expert:80%, skilled:60%, basic:40%, unskilled:20%
    joust_dieroll = _rn2(rng, 5)
    if joust_dieroll < skill_rating:
        # (ledger row) uhitm.c 2123-2125 -- needs item-destruction -- joust's lance-break -1 lottery
        return 1  # successful joust (the -1 lottery never fires yet)
    return 0  # no joust bonus; revert to ordinary attack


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


def first_weapon_hit(world: World, hero: Monster, weapon) -> None:
    """C: first_weapon_hit (uhitm.c 1962-1989) -- the gamelog record for
    the hero's FIRST hit with a wielded weapon (the never-hit-with-
    wielded-weapon conduct; the counter is ``u.uconduct.weaphit``,
    incremented by known_hitum 616-617 and tested by the caller at
    1841-1844).

    C builds the weapon's short name (the "cursed " prefix when known,
    ``simpleonames`` otherwise, the " named <artifact>" tail when
    known-and-identified) and writes it to the livelog (LL_CONDUCT).
    The port keeps the counter in ``You.uconduct`` and the record in
    ``World.conduct_log`` (the all-state-in-the-World rule: C's global
    ``u`` and the livelog file become fields).

    The name is C's buf assembly, minimised for the port's no-artifact
    state: ``obj_is_pname`` / ``ONAME`` / ``bare_artifactname`` stay
    dead (no personal names / artifacts exist), so the live arms are
    the cursed prefix and ``simpleonames`` (the port's minimal_xname
    stand-in; the " named <artifact>" tail needs oartifact, always 0)."""
    buf = ""
    # C 1970-1972: "cursed " when the curse is known (blessed never is)
    if weapon.cursed and weapon.bknown:
        buf += "cursed "
    # C 1973-1979: the pname / artifact arms are dead in the
    # no-artifact port; the simpleonames arm is live
    buf += simpleonames(weapon)
    # C 1987-1988: the livelog line
    world.conduct_log.append(f"hit with a wielded weapon ({buf}) for the first time")


def dynamic_multi_reason(mon: Monster, verb: str, by_gaze: bool) -> str:
    """STUB (C: dynamic_multi_reason, uhitm.c 103-123): build the multi-strike reason
    string.  Needs the xN-attack system -- the multi port."""
    raise NotImplementedError("dynamic_multi_reason: multi-strike is not ported yet")


def damageum(mon: Monster, mattk: Attack) -> None:
    """STUB (C: damageum, uhitm.c 4834-4884): the hero's damage application."""
    raise NotImplementedError("damageum: not ported yet")


def explum(mon: Monster, mattk: Attack) -> None:
    """STUB (C: explum, uhitm.c 4890-4928): the explosion-on-hit effect."""
    raise NotImplementedError("explum: not ported yet")


def passive(
    mon: Monster, obj, mhit: bool, malive: bool, aatyp: int, wep_was_destroyed: bool
) -> None:
    """STUB (C: passive, uhitm.c 5864-6120): the hero's passive defence."""
    raise NotImplementedError("passive: not ported yet")


def passive_obj(mon: Monster, obj, mattk: Attack) -> None:
    """STUB (C: passive_obj, uhitm.c 6126-6195): the object-side passive defences."""
    raise NotImplementedError("passive_obj: not ported yet")
