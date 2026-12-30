"""Wand zaps and the shared zap engine (C: zap.c).

In C NetHack, wands and spells share their effect code through one
intermediate object: spelleffects() (src/spell.c) builds a temporary
"pseudo" spellbook object (mksobj(spellid), quan 20 so useup() leaves
it alone) and hands it to the SAME weffects() (src/zap.c) that dozap()
uses for wands; weffects() then dispatches on the object type -- bhitm()'
switch (WAN_STRIKING falls through into SPE_FORCE_BOLT: the wand of
striking and the force bolt spell run ONE code path) and the
dobuzz()/zhitm() damage switch for the ray wands and the zap spells,
with the beam traversal in bhit() / dobuzz().

pyhack keeps that structure without the pseudo-object trick:

- `ZAP_EFFECTS` -- the registry keyed by `ZapEffect` (C's zno / ZT_*
  damage types + the bhitm otyp cases).  Each entry is an effect
  function `effect(world, caster, target, spec, rng) -> [Event]` --
  the (caster, power_source) pair the design calls for, with the beam
  direction already resolved into `target` by the engine.  Wands and
  spells call the SAME functions: `use_wand()` and `cast_spell()`
  (core.spells) build a `ZapSpec` and hand it to `zap()` (the beam
  engine, C: the dobuzz()/bhit() traversal -- the C `7 + rnd(7)` beam
  range, the first-monster stop, the wall / astray lines), or invoke
  the registry directly for the self-targeted spell effects (C: the
  atme / zapyourself paths).
- the caster-side differences STAY in the caster: the wand's power
  (C weffects: `ubuzz(BZ_U_WAND(...), 6)` -- six d6 dice) and the
  consume-a-charge-even-when-you-miss behaviour in `use_wand()`; the
  spell's power (C: `u.ulevel / 2 + 1` dice), its spell damage bonus
  (zap.c spell_damage_bonus, the INT/level bonus) and its failure roll
  (spelleffects_check: `rnd(100) > percent_success`) in
  `cast_spell()`.  The spec carries only the VALUES the caster
  computed (power, damage_bonus) -- never the decision.

The ported subset (the ZAP_EFFECTS table); the remaining C zaps
(opening, locking, probing, slow, speed, make invisible, light, ...)
land with the machinery they need (doors, monster speed,
invisibility, ...).

Phase-0 "needs" list for PLAN-BREATH (audited by grep, Dec 10 --
verified, do not redo):

- `occupation.stop_occupation` -- LANDED (core/occupation.py:158;
  pinned by tests/test_occupation.py's interrupted-meal test).
- `m_lined_up` -- LANDED (core/mthrowu.py, C mthrowu.c 1375-1401).
- `core.bhit.bhit` -- LANDED (core/bhit.py:172).
- `conftest.equip` -- LANDED (conftest.py:87).
- `Monster.mcan` -- EXISTED already (core/types.py; PLAN-BREATH.md
  §1.5 wrongly listed it as missing).
- `Monster.mspec_used` / `Monster.seen_resistance` + the `step`
  decrement -- LANDED with the phase-0 substrate.
- `mondata`'s eight `resists_<type>` queries + `m_seenres` /
  `m_setseenres` / `m_clearseenres` / `monstseesu` / `monstunseesu`
  -- LANDED (C mondata.c 128-244, 1556-1582; monst.h 96-98).
- `doors.destroy_door` / `traps.t_at` / `traps.delfloortrap` /
  `traps.burn_web` -- LANDED (C zap.c 5426-5501, trap.c 6505-6515,
  6671-6693, 5177-5186).
- `get_atkdam_type` -- existed (mondata.py; the exact C function).
- `vision.m_can_see_u` / `recalc_block_point` -- existed.

The engine (PLAN-BREATH phase B, `dobuzz` part 1):

- `dobuzz()` (C zap.c 4793-5051) is the REAL walk now: the `rn1(7,7)`
  range, the per-square step, the off-map / STONE stop, the monster
  victim through `zap_hit` (4718-4734) and `ZAP_EFFECTS`, `range -= 2`
  on a hit with the walk CONTINUING THROUGH the monster (C 4965).
- Phase C (PLAN-BREATH, `dobuzz` part 2) made the hero square REAL
  (C 4971-5006): `zap_hit(uac(hero), 0)` -- the computed AC
  (`worn.uac`, never the body `hero.ac`) -- the "hits you!" /
  "whizzes by you!" lines (`Blind` reads the tingle arm, C
  4997-5001), the `Prop.REFLECTING` reversal (C 4980-4990:
  `monstseesu(M_SEEN_REFL)`, the direction reversed, the beam keeps
  walking), and `zhitu` (C 4414-4605) for the hit.  The
  `stop_occupation` (5004) and the lightning `flashburn` draw
  (5002-5003, taken EVEN ON A MISS) stayed where phase B put them.
- `zap()` is the thin wrapper (decision 1): it folds the spec into C's
  beam-type integer (the phase-A encoding) and calls `dobuzz`.
- PLAN-ZAP-PURE (Wave 86): the WHOLE engine is effect-yielding --
  `dobuzz` / `zap_over_floor` (it RETURNS C's rangemod) / `zhitu` /
  `_buzz_hero` (it RETURNS `(hero_hit, reversed)`) and every
  `ZAP_EFFECTS` entry are GENERATORS that yield intent batches (the
  mhitm / traps protocol); the entry points (`zap`, `use_wand`,
  `_zap_immediate`, `cast_spell`) and `mthrowu.breamm` DRIVE them
  with `core.rules.run_effects` and return the applied stream, so a
  later square's reads see the applied world and no path applies an
  intent twice.  The seven intents the conversion added live in
  `core/events.py` (`PolymorphEvent`, `CancelItemsEvent`,
   `CancelMonstEvent`,
  `TeleportEvent`, `SeenResEvent`, `UnwornEvent`, `SecretDoorEvent`,
  `DoorDestroyEvent`) with their appliers in `core/rules.py`; the
  gate is `tests/test_zap_purity.py`.
- `use_wand` dispatches on `OBJECTS[otyp].dir` (decision 7, C's own
  `weffects` split): the five RAY wands run on `dobuzz`, the five
  IMMEDIATE wands stay on the old reduced walk (`_zap_immediate`,
  byte-identical behaviour).
- Phase D (PLAN-BREATH, `dobuzz` part 3) landed the TERRAIN and the
  BOUNCE: `bounce_dir` (C 4677-4715), the `make_bounce` block (C
  5012-5037, the 10/20/75 chances and the "The <flash> bounces!"
  line) and `zap_over_floor` (C 5154-5511) reduced to the
  `TERRAIN_ZAPS` table -- the burning web, the secret-door reveal and
  the closed-door destruction table are implemented; ice / water / lava
  / trees / fountains / sinks / iron bars / walls are named empty rows
  with their C spans; the return value is C's `rangemod` and the walk
  applies it (`-1000` is how a door stops a beam).

The three traversals of C's missile code, and which one this is:
`bhit()` (the IMMEDIATE wands, apply.c's light / invis beams, and
thrown objects -- `core/bhit.py`, PLAN-THROW's), `dobuzz()` (rays,
spells, BREATH: this file -- it owns the bounce), and `m_throw()`'s own
loop (`core/mthrowu.py`).  They must not fork: C's nine `dobuzz` call
sites, spread over seven files, are the proof (PLAN-BREATH decision 1).

Simplifications (documented, not bugs; each entry names its owner):

- the beam range IS the C roll: `7 + rnd(7)` (C: rn1(7, 7) in dobuzz,
  4837) -- one randint per beam, auditable with SeqRng
- the bounce's air-level arm (5022-5027) and the fireball arms
  (5028-5031, 5040-5041) are named skips (no air levels; the fireball
  keeps spells.py's own reduced area burst) -- the fireball's real
  `explode()` (5040-5041) is the `explode.c` wave
- no `wakeup` tail on `zap_over_floor` (5508-5509): dobuzz's ONLY call
  site passes `ignoremon = TRUE` (4872); the FALSE-passing callers are
  `explode()`'s -- the `explode.c` wave
  (`SKIP: zap.c 5508-5509`, row above)
- no `pay_for_damage` / shop billing on a destroyed door -- the shop
  landed with Wave 5's 4a-4d, but the shop's charge-for-damage record
  is not ported (`SKIP: zap.c 5042-5049` / `5480-5486`, rows above)
- `destroy_items` / `ignite_items` (5979-6111 / trap.c 7164) are
  live (`core.destroy`, Wave 223): the fire / cold / lightning
  beams and spells burn the victim's pack (the reservoir walk,
  `maybe_destroy_item`'s per-stack loss loop and collateral damage),
  and `zap_over_floor`'s fire tail burns floor objects
- `Half_spell_damage` CONVEYS nothing in the subset (no artifacts) --
  the `abstyp < 20` test is written and pinned anyway, it is where the
  future prop goes (the artifact wave; `SKIP: zap.c 4600-4601`)
- the six UNWIRED `dobuzz` call sites stay unwired, each with its
  owner: `mcastu.c`'s `buzz(BZ_M_SPELL(...))` (1006, the mcastu.c
  wave), the priest's divine lightning (`priest.c` 870), the
  thunderstorm (`timeout.c` 1872, the Plane of Air), the fire / frost
  horns (`music.c` 634), the monster wand zaps (`muse.c` 1817,
  `forcemiss=TRUE`, the muse.c wave) and the polymorphed hero's own
  breath (`ubreatheu` 3030-3036, the polyself wave); the encoding's
  sign / `forcemiss` / `sayhit` / `saymiss` / `BZ_U_BREATH` holes stay
  open for them
- no monster reflection / `defended(mon, AD_x)`: nothing in the subset
  wears anything (PLAN-BREATH §5.4); the hero's `Prop.REFLECTING`
  landed with phase C (the walk's reversal arm).  A bounce off the far
  wall DOES still hit the caster through `m_at` (decision 13)
- no `spell_hit_bonus` (C zap.c 3523-3558): the port's spell books
  carry no skill state, so the beam's spell bonus is 0 (the
  `spell_bonus` parameter of `zap_hit` is the future's hook)
- the sleep ray sleeps for a flat 25 turns (C: d(nd, 25)) -- no draw,
  the demo's established value
- the fire / cold extra damage vs the opposite resistance, the armor
  burn / destroy (burnarmor / destroy_items), the force bolt's
  `rnd(20) < 10 + mac` hit check and the polymorph system shock (1/25
  death) are dropped -- the demo monsters carry no gear; the force
  bolt's hit check is bhitm's
  own (the reduced _zap_immediate walk has none -- find_mac itself IS
  live); the turning flee is deferred only at the call (the rows
  `SKIP: zap.c 259` / `246`), monflee itself lives in scrolls.py
- the death ray: C's nonliving / demon / magic-resist "unaffected" set
  maps onto rules.resists(DEATH) (undead / demon / golem); the old
  demo's "undead absorb the death ray" heal is dropped (C heals only
  the Death monster itself, which the demo has no); the Rider /
  PM_DEATH special cases (4901-4925) are named skips (no Riders in
  the subset)

STUBs / named skips (the ``SKIP:`` ledger, ARCHITECTURE.md -- each row
verified against the C clone; the prose above and the function
docstrings point at them):

  SKIP: zap.c 5022-5027 — needs air-levels — dobuzz's air-level arm (the "vanishes into the aether!" line + the fireball's type downgrade)
  SKIP: zap.c 5028-5031 — needs zap-explode — dobuzz's fireball-explodes-before-the-obstacle arm
  SKIP: zap.c 5040-5041 — needs zap-explode — dobuzz's fireball ``explode(sx, sy, type, d(12, 6), 0, EXPL_FIERY)`` (spells.py keeps its own reduced area burst)
  SKIP: zap.c 5508-5509 — needs zap-explode — zap_over_floor's ``wakeup(mon, ...)`` tail (dobuzz's only call passes ignoremon=TRUE at 4872; the FALSE callers are explode()'s)
  SKIP: zap.c 5480-5486 — needs shop-billing — the closed-door shop damage record (add_damage / *shopdamage)
  SKIP: zap.c 5042-5049 — needs shop-billing — dobuzz's ``pay_for_damage`` tail (the shop's charge for damage)
  SKIP: zap.c 4887-4896 — needs mon-worn-gear — the monster reflection arm (``mon_reflects``: the reflect line, the reversal, gas_hit = FALSE); nothing in the subset wears anything
  SKIP: zap.c 4266 — needs mon-worn-gear — the ``defended(mon, AD_x)`` disjuncts of zhitm's resistance tests (4266, 4275, 4293, 4332, 4361, 4381, 4388)
  SKIP: zap.c 202 — needs bhit — the force bolt's own ``rnd(20) < 10 + find_mac(mtmp)`` hit check (bhitm's WAN_STRIKING arm; the _zap_beam walk has no hit test)
  LANDED: zap.c 1169-1236 (H2c) -- unturn_dead (the carried corpse / egg revival of WAN_UNDEAD_TURNING; core/revive.py; the shop-owner naming is reduced, the shk_your / Shk_Your owner prefix is a named skip).
  LANDED: zap.c 3444-3490 (H1b-2c-i) -- weffects (the wand / spell dispatch; use_wand routes through it).  The zap_updown (3459-3460) + zap_dig (3473-3474) call sites stay named skips inside it (see the function's rows).
  SKIP: priest.c 870 — needs priest-ranged — the priest's divine lightning ``buzz(BZ_M_SPELL(BZ_OFS_AD(AD_ELEC)), 6, ...)``
  SKIP: timeout.c 1872 — needs air-levels — the Plane of Air thunderstorm ``buzz(...)``
  SKIP: music.c 634 — needs instruments — the fire / frost horns' ``ubuzz(BZ_U_WAND(type), rn1(6, 6))``
  SKIP: muse.c 1817 — needs muse — the monster wand zap ``dobuzz(..., forcemiss=TRUE)``

PLAN-ITEMS phase 0 (the group's to-do list; every span verified
against nethack_index/symbols/zap.json) -- the ends of the beams the
port's `zap()` / `use_wand` do not carry (PLAN-ITEMS phases H1-H3):

  SKIP: zap.c 2132-2520 -- needs weffects -- bhito / bhitpile (the object-hit tail; no object-hit machinery)
  SKIP: zap.c 4251-4412 -- needs bhit -- zhitm (the explosion / monster-hit tail; boomhit landed in H1b-1)
  SKIP: zap.c 159-573 -- needs bhitm -- bhitm (the hero-hit tail; the hero-side props wait on PLAN-EQUIPMENT phase A)
  LANDED: zap.c 577-609 (H1b-1) -- release_hold.  LANDED (part): zap.c 3100-3155 (H1b-1) -- zap_steed's teleport arm; the PROBING and bhitm default blocks stay named skips inside it.
  LANDED: zap.c 2718-3027 (H1b-2a) -- zapyourself (the self-zap tail; the cancellation / speed / revival / trap / probe / petrification arms stay named skips inside it).
  LANDED: zap.c 2552-2628 (H1a) -- zapnodir / backfire / zappable / learnwand (the WISHING arm stays a named skip at 2589-2599).
  SKIP: zap.c 2640-2697 -- needs weffects -- dozap (the ``z`` command: getobj / getdir / shop halves; zappable / backfire / zapyourself land in H1a/H1b)
  LANDED (part): zap.c 3428-3441 (H1a) -- zapsetup / zapwrapup (World.obj_zapped).  LANDED: zap.c 3444-3490 (H1b-2c-i) -- weffects (the wand / spell dispatch; use_wand routes through it; the zap_updown / zap_dig call sites stay named skips inside it).
  LANDED: zap.c 3641-3815 (H1b-2c-iii) -- zap_map (the per-square map effects: the cancellation head + the engraving subset + the WAN_PROBING reveal + the learn_it tail; the drawbridge / map-mem / map-terrain / force_decor arms are named skips inside it)
  LANDED: zap.c 3232-3425 (H1b-2c-iv) -- zap_updown (the up/down arm: the probing / striking-falling-rock / trapdoor-hole / stone-to-flesh arms; the drawbridge / openholding / closeholding / dotrap-fall / hides_under / map-terrain / quest arms are named skips inside it)
  LANDED (part): zap.c 1252-1469 (H2a) -- cancel_item / blank_novel / drain_item (the cancellation family; the worn-gear ABON arms are computed from the worn spe, the costly_alteration shop-billing + the corpse revive-timer arms are named skips)
  LANDED (part): zap.c 3163-3229 (H2a) -- cancel_monst (the resist / self-cancel / clay-golem arms; normal_shape's cham field is a named skip)
  LANDED (part): zap.c 1489-2126 (H2b) -- obj_shudders / polyuse / create_polymon / do_osshock / obj_unpolyable / poly_obj / stone_to_flesh_obj (the transform family; core/transforms.py; the bypass / mail / sokoban / shop-billing / timer / spbestudied / animate_statue / leash arms are named skips inside it)
  LANDED (part): zap.c 883-1249 (H2c) -- revive / revive_egg / unturn_dead / unturn_you (the revival family; core/revive.py; the saved-mtraits / ghost / oname / oeaten / shop-billing / hatch-timer arms are named skips inside it)
  LANDED (part): zap.c 611-875 (H2c) -- probe_objchain / probe_monster / get_obj_location / get_mon_location / montraits / get_container_location / zombie_can_dig (the revival's location probes; core/revive.py; the montraits saved-traits body and the minventory display are named skips inside it)
  SKIP: zap.c 5053-5146 -- needs melt-ice -- melt_ice / start_melt_ice_timeout / melt_ice_away (the ice-melt tail; the `melt-ice` token's rows)
  SKIP: zap.c 5550-5619 -- needs boulders -- fracture_rock / break_statue (the rock / statue breakage; no boulders state)
  LANDED: zap.c 6113-6172 (H1a) -- resist (the alev/dlev lottery; the port's rules.resists is the typed-subset query).
  SKIP: zap.c 2700-2716 -- needs boxlock -- boxlock_invent (carried-box locking; no boxlock mechanics in lock.py)
  SKIP: zap.c 5667-5777 -- needs prop-system -- adtyp_to_prop / item_what (the prop / item-what ladders; no prop-system write half)
  LANDED: zap.c 2538-2546 (H1a) -- do_enlightenment_effect (the enlightenment display stays a named skip at 2542-2543).
  LANDED (part): zap.c 6178-6323 (H3a) -- wishcmdassist / wish_history_add / wish_history_flush / wish_history_menu (core/wish.py; C window I/O returned as data)
  SKIP: zap.c 6327-6436 -- needs objname -- makewish (the readobjnam / hold-another-object / livelog / artifact / corpse / terrain arms; H3b)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Generator, List, Optional, Tuple, cast

from . import hacklib
from .attrib import A_CON, A_STR, A_WIS, exercise, luck
from .doors import closed_door
from .objnam import the
from .events import (
    CancelMonstEvent,
    DamageEvent,
    DoorDestroyEvent,
    ErodeArmorEvent,
    Event,
    MessageEvent,
    SecretDoorEvent,
    SeenResEvent,
    StatusEvent,
    TeleportEvent,
    TrapDestroyedEvent,
    UnturnDeadEvent,
)
from .hack import nomul_zero
from .monst_defs import (
    AD_ACID,
    AD_BLND,
    AD_COLD,
    AD_ELEC,
    AD_FIRE,
    AD_MAGM,
    AD_SPC2,
    AT_EXPL,
    MapAppearance,
    S_MIMIC,
)
from .mondata import (
    M_SEEN_ACID,
    M_SEEN_COLD,
    M_SEEN_DISINT,
    M_SEEN_ELEC,
    M_SEEN_FIRE,
    M_SEEN_MAGR,
    M_SEEN_REFL,
    M_SEEN_SLEEP,
    PM_PESTILENCE,
    dmgtype_fromattack,
    is_demon,
    is_whirly,
    nonliving,
    resists_magm,
)
from .objects import ObjClass, ObjType, W_ARM, W_ARMC, W_ARMS, W_ARMU, Prop
from .invent import consume_obj_charge, useup
from .props import has_property
from .polymorph import can_polymorph, newcham
from .rules import (
    resists,
    roll,
    run_effects,
)
from .types import (
    DB_ICE,
    DB_UNDER,
    NO_ROOM,
    DamageType,
    Direction,
    Item,
    Monster,
    ObjectType,
    Pos,
    TerrainType,
    Tile,
    Trap,
    W_NONDIGGABLE,
    WandType,
    ZapEffect,
    World,
    is_door,
    is_lava,
    is_obstructed,
    is_pool,
    is_room,
    is_sdoor,
    is_wall,
    you,
)
from .vision import can_see, could_see, recalc_block_point
from .worn import (
    ERODE_CORRODE,
    ac_value,
    find_mac,
    uac,
    which_armor,
)


def _rn2(rng, n: int) -> int:
    """C's rn2(n) for a duck-typed rng (the demo cave's random.Random
    has no rn2; §4's house rule -- same adapter as throw.py)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C's rnd(n): 1..n (the 0-based adapter: ``_rn2(n) + 1``)."""
    return _rn2(rng, n) + 1


# C: dobuzz's `range = rn1(7, 7)` (3.x: `7 + rnd(7)`) -- 8..14
BEAM_RANGE_BASE = 7
BEAM_RANGE_RND = 7


# ------------------------------------------------------------
# The dobuzz type encoding (PLAN-BREATH.md phase A)
# ------------------------------------------------------------

# C: zap.c 45-57 -- the ZT_* damage types are the AD_* values minus 1,
# so the encoding carries the damage type in its last digit; 8 and 9 are
# unassigned in C.
ZT_MAGIC_MISSILE = 0  # C: AD_MAGM - 1
ZT_FIRE = 1  # C: AD_FIRE - 1
ZT_COLD = 2  # C: AD_COLD - 1
ZT_SLEEP = 3  # C: AD_SLEE - 1
ZT_DEATH = 4  # C: AD_DISN - 1 (or disintegration -- see below)
ZT_LIGHTNING = 5  # C: AD_ELEC - 1
ZT_POISON_GAS = 6  # C: AD_DRST - 1
ZT_ACID = 7  # C: AD_ACID - 1


# C: zap.c 55-57 -- the flavour family the type is encoded in.
def ZT_WAND(x: int) -> int:
    """C: #define ZT_WAND(x) (x) -- the hero's wand zaps are 0..9."""
    return x


def ZT_SPELL(x: int) -> int:
    """C: #define ZT_SPELL(x) (10 + (x)) -- spell equivalents 10..19."""
    return 10 + x


def ZT_BREATH(x: int) -> int:
    """C: #define ZT_BREATH(x) (20 + (x)) -- breath equivalents 20..29."""
    return 20 + x


# The eight AD_* breath types are a CONTIGUOUS run in C (monattk.h
# 43-52: AD_MAGM 1 .. AD_SPC2 10, "for extension of buzz()"); the port
# mirrors them as `core.monst_defs.DmgType` members with the same
# numbers, imported above.


# C: hack.h 1491-1507 -- the macros for dobuzz()'s type argument.
# Positive = the hero zapping/casting/breathing; negative = a monster.
def bz_valid_adtyp(adtyp: int) -> bool:
    """C: BZ_VALID_ADTYP -- AD_MAGM <= adtyp <= AD_SPC2."""
    return AD_MAGM <= adtyp <= AD_SPC2


def bz_ofs_ad(adtyp: int) -> int:
    """C: BZ_OFS_AD -- `abs(adtyp - AD_MAGM) % 10`, the index into the
    breath-name table (an out-of-range adtyp folds back through abs and
    the modulo exactly as C's macro does)."""
    return abs(adtyp - AD_MAGM) % 10


def bz_u_wand(bztyp: int) -> int:
    """C: BZ_U_WAND -- the hero zapping a wand: 0..9."""
    return 0 + bztyp


def bz_u_spell(bztyp: int) -> int:
    """C: BZ_U_SPELL -- the hero casting a spell: 10..19."""
    return 10 + bztyp


def bz_u_breath(bztyp: int) -> int:
    """C: BZ_U_BREATH -- the hero breathing as a monster: 20..29."""
    return 20 + bztyp


def bz_m_spell(bztyp: int) -> int:
    """C: BZ_M_SPELL -- a monster casting a spell: -19..-10."""
    return -10 - bztyp


def bz_m_breath(bztyp: int) -> int:
    """C: BZ_M_BREATH -- a monster breathing: -29..-20."""
    return -20 - bztyp


def bz_m_wand(bztyp: int) -> int:
    """C: BZ_M_WAND -- a monster zapping a wand: -39..-30 (not -9..0:
    -0 is ambiguous)."""
    return -30 - bztyp


def zaptype(type_: int) -> int:
    """C: zaptype (zap.c 88-96) -- fold the monster sign back out.
    A monster wand zap (-39..-30) is shifted +30 FIRST so abs() yields
    the hero-wand range 0..9; everything else is just abs()."""
    if -39 <= type_ <= -30:
        type_ += 30
    return abs(type_)


def is_hero_spell(type_: int) -> bool:
    """C: zap.c 59 -- `type >= 10 && type < 20` (the spell-damage-bonus
    gate; phase B's zhitu reads it)."""
    return 10 <= type_ < 20


# C: zap.c 71-85 -- the flash strings, indexed by zaptype().  The
# empty strings are C's own (offsets 8/9 and the spell-block tails are
# unassigned; "there is no spell, used for retribution").
FLASH_TYPES: Tuple[str, ...] = (
    # Wands must be 0-9
    "magic missile",
    "bolt of fire",
    "bolt of cold",
    "sleep ray",
    "death ray",
    "bolt of lightning",
    "",
    "",
    "",
    "",
    # Spell equivalents must be 10-19
    "magic missile",
    "fireball",
    "cone of cold",
    "sleep ray",
    "finger of death",
    "bolt of lightning",
    "",
    "",
    "",
    "",
    # Dragon breath equivalents 20-29
    "blast of missiles",
    "blast of fire",
    "blast of frost",
    "blast of sleep gas",
    "blast of disintegration",
    "blast of lightning",
    "blast of poison gas",
    "blast of acid",
    "",
    "",
)

# C: mthrowu.c 24-28 -- the breath names, indexed by BZ_OFS_AD(adtyp).
# "Keep consistent with breath weapons in zap.c, and AD_* in
# monattk.h" (C's comment on the table).
BREATH_NAMES: Tuple[str, ...] = (
    "fragments",
    "fire",
    "frost",
    "sleep gas",
    "a disintegration blast",
    "lightning",
    "poison gas",
    "acid",
    "strange breath #8",
    "strange breath #9",
)

# C: mthrowu.c 31-48 -- the 96 hallucinatory ray types, used by BOTH
# flash_str() (zap.c) and breathwep_name() (mthrowu.c).
HALLU_BLASTS: Tuple[str, ...] = (
    "asteroids",
    "beads",
    "bubbles",
    "butterflies",
    "champagne",
    "chaos",
    "coins",
    "cotton candy",
    "crumbs",
    "dark matter",
    "darkness",
    "data",
    "dust specks",
    "emoticons",
    "emotions",
    "entropy",
    "flowers",
    "foam",
    "fog",
    "gamma rays",
    "gelatin",
    "gemstones",
    "ghosts",
    "glass shards",
    "glitter",
    "good vibes",
    "gravel",
    "gravity",
    "gravy",
    "grawlixes",
    "holy light",
    "hornets",
    "hot air",
    "hyphens",
    "hypnosis",
    "infrared",
    "insects",
    "jargon",
    "laser beams",
    "leaves",
    "lightening",
    "logic gates",
    "magma",
    "marbles",
    "mathematics",
    "megabytes",
    "metal shavings",
    "metapatterns",
    "meteors",
    "mist",
    "mud",
    "music",
    "nanites",
    "needles",
    "noise",
    "nostalgia",
    "oil",
    "paint",
    "photons",
    "pixels",
    "plasma",
    "polarity",
    "powder",
    "powerups",
    "prismatic light",
    "pure logic",
    "purple",
    "radio waves",
    "rainbows",
    "rock music",
    "rocket fuel",
    "rope",
    "sadness",
    "salt",
    "sand",
    "scrolls",
    "sludge",
    "smileys",
    "snowflakes",
    "sparkles",
    "specularity",
    "spores",
    "stars",
    "steam",
    "tetrahedrons",
    "text",
    "the past",
    "tornadoes",
    "toxic waste",
    "ultraviolet light",
    "viruses",
    "water",
    "waveforms",
    "wind",
    "X-rays",
    "zorkmids",
)


def rnd_hallublast(rng) -> str:
    """C: rnd_hallublast (mthrowu.c 51-55) -- ROLL_FROM(hallublasts):
    ONE `rn2(96)` draw (hack.h 1510), not a choice() -- the draw pattern
    is pinned by SeqRng (PLAN-BREATH.md §6)."""
    return HALLU_BLASTS[rng.randint(0, len(HALLU_BLASTS) - 1)]


def flash_str(typ: int, hero: Monster, rng: Any = None, nohallu: bool = False) -> str:
    """C: flash_str (zap.c 6442-6459) -- the flash name for a beam of
    type `typ`: FLASH_TYPES[zaptype(typ)], or "blast of <hallucination>"
    while the HERO hallucinates (the hero's perception renames a
    monster's message too; `nohallu` suppresses it for death reasons).
    C builds "blast of %s" from the random name in BOTH cases -- a
    hallucinating hero watching a fire bolt reads "blast of zorkmids",
    NOT "bolt of fire" (the C text, not the plan §1.3 gloss).
    `rng` is the level rng C draws from implicitly; it is only touched
    on the hallucination path, so a non-hallucinating flash is
    draw-free (an empty SeqRng is still the tripwire)."""
    typ = zaptype(typ)
    if hacklib.is_hallucinating(hero) and not nohallu:
        assert rng is not None, "the hallucination path needs the rng"
        return f"blast of {rnd_hallublast(rng)}"
    return FLASH_TYPES[typ]


def breath_name(typ: int, hero: Monster, rng: Any = None) -> str:
    """C: breathwep_name (mthrowu.c 1082-1089) -- the breath weapon's
    name: a hallucinating hero sees a random hallublast, otherwise
    BREATH_NAMES[BZ_OFS_AD(adtyp)].  `typ` is AD_MAGM, AD_FIRE, ...;
    `rng` is touched only on the hallucination path (C's implicit
    game rng)."""
    if hacklib.is_hallucinating(hero):
        assert rng is not None, "the hallucination path needs the rng"
        return rnd_hallublast(rng)
    return BREATH_NAMES[bz_ofs_ad(typ)]


@dataclass(frozen=True)
class ZapSpec:
    """One zap: the shared intermediate the caster builds (C: the
    `struct zap` of 3.x / the pseudo spellbook object of 5.0).

    `power` is the number of d6 damage dice (C: the `nd` of
    dobuzz()/zhitm()); the damage effects roll `d(power, 6)`.
    `damage_bonus` is the caster's post-roll damage bonus (C:
    spell_damage_bonus -- the INT/level bonus the SPELL side adds;
    wands pass 0).  STRIKING ignores both (C's force bolt is a fixed
    d(2,12)); SLEEP and the non-damage effects ignore them too.
    `source` is the power source (C: the otmp -- the wand, or the book
    for a spell) carried for provenance; the effect code never reads
    it (the caster-side differences stay in the caster).  The beam
    flavour (C's `type` integer, the phase-A encoding) is dobuzz's
    PARAMETER, not the spec's: `zap()` derives it from `effect`, and a
    direct caller (phase E's breath) passes bz_m_breath(...) itself.
    The `flash_str` name is rolled in the walk per line (C rolls its
    hallucination `hdmgtype` draw ONCE at 4811 -- a named draw-pattern
    divergence, harmless while the demo never hallucinates a beam;
    phase E's breamm may pin it).
    """

    effect: ZapEffect
    power: int = 0
    damage_bonus: int = 0
    range: int = 0  # 0 = the C 7 + rnd(7) roll (in zap())
    noun: str = "bolt"  # beam noun for the miss lines (C: zap_str)
    source: Optional[Item] = None
    # the spellbook otyp of the cast (C: the pseudo object's otyp) --
    # zap() folds it into the BZ_U_SPELL beam type; 0 for wands.
    spell_otyp: int = 0


# effect(world, caster, target, spec, rng) -> generator of intent batches
EffectFn = Callable[
    [World, Monster, Monster, ZapSpec, Any], Generator[List[Event], List[Event], None]
]


# ------------------------------------------------------------
# The effect functions (C: the bhitm() otyp cases + the zhitm()
# damage cases -- one function per ZapEffect, wands and spells both
# dispatch here).  All of them are EFFECT-YIELDING PRODUCERS
# (PLAN-ZAP-PURE.md, the PLAN-MHITM-PURE protocol): damage leaves as
# DamageEvent intents and every state write leaves as an intent --
# the walk (``dobuzz``) yields the batch through its driver and the
# beam reads the APPLIED world.  The hero-side entry points (use_wand,
# cast_spell) drive with ``run_effects`` and return the applied stream;
# the monster side (breamm) already rides a driver of its own.
# ------------------------------------------------------------


def _emit_damage(
    world: World,
    target: Monster,
    spec: ZapSpec,
    rng,
    dmg_type: DamageType,
    source: str,
    sleep_duration: int = 0,
) -> Tuple[List[Event], int, bool]:
    """C: the zhitm() damage cases (d(nd, 6) + the spell bonus), as
    intents.  The resists() pre-check comes BEFORE the roll, as in C
    (resistance is tested before d(nd,6) is drawn) -- a resisted zap
    draws no dice.  `sleep_duration` > 0 turns the intent into a sleep
    StatusEvent instead of a DamageEvent (C: zhitm ZT_SLEEP ->
    sleep_monst, which takes NO damage -- the port keeps that shape:
    sleep OR damage, never both).  The sleep draw (d(nd, 25) in C) is
    NOT taken -- the demo's flat duration (see the Simplifications).

    Returns ``(events, dmg, resisted)``: the fire / cold / lightning
    arms need the damage and the resistance answer to run C's
    destroy_items tail (4285-4290 / 4303-4304 / 4377-4378) and fold
    its collateral damage into the DamageEvent."""
    if resists(target, dmg_type, world):
        return [MessageEvent(f"{target.name} is unaffected.")], 0, True
    if sleep_duration > 0:
        return [StatusEvent(target.id, "sleep", sleep_duration)], 0, False
    dmg = roll(rng, 6, spec.power) + spec.damage_bonus
    # source = the caster id (PLAN-EXPERIENCE.md decision 4): a zap kill
    # flows through the same XP gate as a melee kill (C: every hero-caused
    # kill grants XP); the rng is threaded for the level-up draw
    return (
        [
            DamageEvent(
                target=target.id, amount=dmg, damage_type=dmg_type, source=source
            )
        ],
        dmg,
        False,
    )


def _zap_fire(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_FIRE (WAN_FIRE).

    SKIP: zap.c 4283-4284 — needs resistances — the ``resists_cold(mon)`` +7 arm (extra damage vs the opposite resistance)
    """
    from .destroy import destroy_items, ignite_items
    from .worn import burnarmor as _burnarmor

    # the caster id (decision 4)
    events, dmg, resisted = _emit_damage(
        world, target, spec, rng, DamageType.FIRE, caster.id
    )
    if resisted:
        yield events
        return
    # C 4285-4290: burnarmor gates the pack burn -- only when the
    # armour walk affected something does the !rn2(3) destroy_items /
    # ignite_items pair run.  The port's burnarmor returns its
    # message events; "affected" is a non-empty list (the torso tier
    # always exits after its attempt, empty only when nothing was
    # worn -- the capped walk gives up empty too).
    burn_events, burn_hit = _burnarmor(world, target, rng)
    if burn_events:
        yield burn_events
    if burn_hit:
        if not _rn2(rng, 3):
            extra = yield from destroy_items(world, target, 2, dmg, rng)  # AD_FIRE
            if extra:
                # C: tmp += destroy_items(...) -- fold the collateral
                # damage into the (already drawn) DamageEvent, which
                # the driver applies only after this yield returns.
                events[-1] = DamageEvent(
                    target=target.id,
                    amount=dmg + extra,
                    damage_type=DamageType.FIRE,
                    source=caster.id,
                )
        if not _rn2(rng, 3):
            ignite_items(world, target, rng)
    yield events


def _zap_cold(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_COLD (WAN_COLD + SPE_CONE_OF_COLD -- one effect,
    C 3.x's "a cold stream").

    SKIP: zap.c 4301-4302 — needs resistances — the ``resists_fire(mon)`` ``d(nd, 3)`` extra-damage arm
    """
    from .destroy import destroy_items

    # the caster id (decision 4)
    events, dmg, resisted = _emit_damage(
        world, target, spec, rng, DamageType.COLD, caster.id
    )
    if resisted:
        yield events
        return
    # C 4303-4304: the !rn2(3) destroy_items(mon, AD_COLD, orig_dmg)
    # arm; the collateral damage folds into the DamageEvent.
    if not _rn2(rng, 3):
        extra = yield from destroy_items(world, target, 3, dmg, rng)  # AD_COLD
        if extra:
            events[-1] = DamageEvent(
                target=target.id,
                amount=dmg + extra,
                damage_type=DamageType.COLD,
                source=caster.id,
            )
    yield events


def _zap_lightning(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_LIGHTNING (WAN_LIGHTNING + the lightning spell).

    SKIP: zap.c 4366-4376 — needs monster-blind — the ``nd > 2`` blinding arm (``mon->mcansee = 0`` / ``mon->mblinded += rnd(50)``)
    """
    from .destroy import destroy_items

    # the caster id (decision 4)
    events, dmg, resisted = _emit_damage(
        world, target, spec, rng, DamageType.LIGHTNING, caster.id
    )
    if resisted:
        yield events
        return
    # C 4377-4378: the !rn2(3) destroy_items(mon, AD_ELEC, orig_dmg)
    # arm; the collateral damage folds into the DamageEvent.
    if not _rn2(rng, 3):
        extra = yield from destroy_items(world, target, 6, dmg, rng)  # AD_ELEC
        if extra:
            events[-1] = DamageEvent(
                target=target.id,
                amount=dmg + extra,
                damage_type=DamageType.LIGHTNING,
                source=caster.id,
            )
    yield events


def _zap_poison_gas(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_POISON_GAS (zap.c 4380-4386 -- breath only, no C
    wand or spell): resists_poison / defended break BEFORE d(nd,6),
    then plain d(nd, 6) damage.  C's 1x1 gas cloud (dobuzz's
    deferred gas arm) is a named divergence -- PLAN-BREATH.md §5.5.
    (The `zap_over_floor` ZT_POISON_GAS arm's own 1x1 cloud, zap.c
    5350-5356, is LIVE in `zap_over_floor`.)
    """
    # the caster id (decision 4)
    events, _dmg, _res = _emit_damage(
        world, target, spec, rng, DamageType.POISON, caster.id
    )
    yield events


def _zap_acid(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_ACID (zap.c 4387-4397 -- breath only): resists_acid
    / defended break BEFORE d(nd,6), then d(nd, 6) plus the two 1-in-6
    corrosion rolls (`!rn2(6)` -> acid_damage / erode_armor).  The port
    keeps the dice but NOT the two corrosion rolls: they need a
    monster's worn gear, which no subset monster carries (the same
    deferral as the existing zap effects -- §5.4).

    SKIP: zap.c 4393-4394 — needs monster-items — ``acid_damage(MON_WEP(mon))`` (the monster's weapon corrosion)
    SKIP: zap.c 4395-4396 — needs mon-worn-gear — ``erode_armor(mon, ERODE_CORRODE)`` (the monster's armour corrosion)
    """
    # the caster id (decision 4)
    events, _dmg, _res = _emit_damage(
        world, target, spec, rng, DamageType.ACID, caster.id
    )
    yield events


def _zap_disintegrate(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm's ZT_DEATH-on-a-BREATH arm (zap.c 4329-4352) -- the
    MONSTER victim.  C walks the victim's worn armour (shield -> the
    returned otmp, else suit + cloak -> m_useup, else MAGIC_COOKIE ->
    the death), then dobuzz's tail (4927-4958) either calls
    `disintegrate_mon` (the MAGIC_COOKIE / no-suit death, Wave 224)
    or speaks "%s %s is disintegrated!" + `m_useup(otmp)` for the
    returned shield / suit (the non-fatal armour destruction; C's
    distant_name reads the port's item name).

    The gear reads go through `worn.which_armor` over the victim's
    owornmask scan -- monster gear is live since the m_dowear wave
    (the §5.4 "no subset monster wears anything" premise is retired).
    The resistance gate reads `resists_disint` (C's
    `resists_disint(mon) || defended(mon, AD_DISN)`; the port's
    `resists(DEATH)` is the resists_disint column, rules.py 144-167).

    C's split (zhitm RETURNS the chosen otmp; dobuzz's tail 4952-4957
    speaks its line and m_useup's it) is folded into the arm: the
    registry dispatch has no otmp out-param, so the line and the
    m_useup leave in C's order -- event first, then the useup.

    Standing divergence: the port's `dobuzz` appends its `_hit_line`
    after EVERY hit (1983); C prints the hit line only in the
    non-fatal else arm (4949-4950), so a fatal disintegration reads
    both "is disintegrated!" and the "hits the <mon>!" line.

    The hero victim's blast arm lives in `zhitu` (phase C, C
    4479-4506) -- the two victims keep C's two code paths.

    SKIP: zap.c 4315-4321 — needs riders — the ``PM_DEATH`` ``healmon`` arm (the ray case; the breath case's PM_DEATH absorb lives at dobuzz 4916-4925, the standing riders row)
    """
    from .destroy import disintegrate_mon
    from .mthrowu import m_useup

    if resists(target, DamageType.DEATH, world):
        yield [MessageEvent(f"{target.name} is unaffected.")]
        return
    shield = which_armor(world, target, W_ARMS)
    suit = which_armor(world, target, W_ARM)
    if shield is not None:
        # C 4334-4336: the shield is the returned otmp; dobuzz's tail
        # (4952-4957) speaks the line and m_useup's it.  The port
        # folds both here (the same event order C produces).
        yield [MessageEvent(f"{target.name}'s {shield.name} is disintegrated!")]
        m_useup(world, target, shield)
        return
    if suit is not None:
        # C 4337-4341: the cloak (if present) is m_useup'd INSIDE
        # zhitm; the suit is the returned otmp, so dobuzz's tail then
        # speaks ITS line and m_useups it (C's order: cloak, line,
        # suit).
        cloak = which_armor(world, target, W_ARMC)
        if cloak is not None:
            m_useup(world, target, cloak)
        yield [MessageEvent(f"{target.name}'s {suit.name} is disintegrated!")]
        m_useup(world, target, suit)
        return
    # C 4342-4350: no suit -- the victim dies (MAGIC_COOKIE); the
    # cloak + shirt are consumed first "in case target gets
    # life-saved", then disintegrate_mon runs (dobuzz 4927-4928) and
    # the lethal DamageEvent below is C's tmp = mhp + 1 / xkilled
    # kill.
    cloak = which_armor(world, target, W_ARMC)
    if cloak is not None:
        m_useup(world, target, cloak)
    shirt = which_armor(world, target, W_ARMU)
    if shirt is not None:
        m_useup(world, target, shirt)
    yield from disintegrate_mon(world, target, rng)
    yield [
        DamageEvent(
            target=target.id,
            amount=target.hp,
            damage_type=DamageType.DEATH,
            source=caster.id,
        )
    ]


def _zap_magic(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_MAGIC_MISSILE (SPE_MAGIC_MISSILE + WAN_MAGIC_MISSILE;
    the demo's undead-resist table stands in for C's magic
    resistance)."""
    # the caster id (decision 4)
    events, _dmg, _res = _emit_damage(
        world, target, spec, rng, DamageType.MAGIC_MISSILE, caster.id
    )
    yield events


def _zap_striking(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: bhitm WAN_STRIKING -> SPE_FORCE_BOLT (zap_punch) -- the
    force bolt / striking bolt, a fixed d(2,12) for BOTH the wand and
    the spell (C: `dmg = d(2, 12)`; the spell adds its bonus, which
    the spec carries).

    SKIP: zap.c 202 — needs bhit — the force bolt's own ``rnd(20) < 10 + find_mac(mtmp)`` hit check (bhitm's WAN_STRIKING arm; the _zap_beam walk has no hit test)
    SKIP: zap.c 196-200 — needs display — the ``resists_magm`` arm's ``shieldeff`` + "Boing!" line (the port speaks "is unaffected.")
    """
    if resists(target, DamageType.MAGIC_MISSILE, world):
        yield [MessageEvent(f"{target.name} is unaffected.")]
        return
    dmg = roll(rng, 12, 2) + spec.damage_bonus
    # the caster id (decision 4)
    yield [
        DamageEvent(
            target=target.id,
            amount=dmg,
            damage_type=DamageType.MAGIC_MISSILE,
            source=caster.id,
        )
    ]


def _zap_sleep(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_SLEEP -> sleep_monst (WAN_SLEEP + SPE_SLEEP).  The
    demo's flat 25-turn sleep (C: d(nd, 25)) is kept.

    SKIP: zap.c 4310-4311 — needs sleep-duration — the sleep draw ``d(nd, 25)`` (the port's flat 25)
    """
    if resists(target, DamageType.SLEEP, world):
        yield [MessageEvent(f"{target.name} resists sleep!")]
        return
    yield [StatusEvent(target.id, "sleep", 25)]


def _zap_death(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zhitm ZT_DEATH (WAN_DEATH + SPE_FINGER_OF_DEATH).  C's
    nonliving / demon / magic-resist unaffected set is the demo's
    resists(DEATH) table (undead / demon / golem).

    SKIP: zap.c 4315-4321 — needs riders — the ``PM_DEATH`` ``healmon`` arm (the death ray heals the Death monster, capped at MAGIC_COOKIE)
    """
    # the caster id (decision 4)
    events, _dmg, _res = _emit_damage(
        world, target, spec, rng, DamageType.DEATH, caster.id
    )
    yield events


def _zap_polymorph(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: bhitm WAN_POLYMORPH + SPE_POLYMORPH (+ POT_POLYMORPH).  The
    system shock (C: 1/25 death) is dropped -- no corpse system.  The
    name write is the ``PolymorphEvent`` intent (PLAN-ZAP-PURE:
    ``rules.apply_polymorph`` is the writer); the line is the port's
    rendering of C's "<mon> shudders momentarily" (the name the line
    carries is the NEW one the intent will have applied).

    SKIP: zap.c 290-297 — needs corpses — the system-shock arm (``mtmp->cham == NON_PM && !rn2(25)`` -> ``xkilled(..., XKILL_NOCORPSE)``)
    """
    # C: bhitm's WAN_POLYMORPH arm calls newcham(mtmp, NULL, ncflags)
    # on the TARGET -- the MONSTER polymorph (mon.c#newcham), NOT the
    # hero's polyself; a hero target is impossible (the wand cannot hit
    # its caster).  The "cannot be polymorphed" line is the port's
    # can_polymorph gate answering C's !polyok refusal (PLAN-POLYMORPH
    # .md decision 7; the old PolymorphEvent name stub is re-grounded
    # per the fidelity rule).
    if not can_polymorph(world, target):
        yield [MessageEvent(f"{target.name} cannot be polymorphed!")]
        return
    # C's ncflags carry NC_SHOW_MSG (the wand always shows the
    # transformation line; the port's show_msg answers it)
    yield list(newcham(world, target.id, rng, show_msg=True))


def _zap_cancellation(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: bhitm WAN_CANCELLATION + SPE_CANCELLATION -> cancel_monst
    (zap.c 335-340: ``cancel_monst(mtmp, otmp, TRUE, TRUE, FALSE)``).
    The wand cancels the TARGET; the spell cancels the CASTER (the
    caster side picks the actor).  The full cancellation -- the resist
    lottery, the self-cancel head, the clay-golem / Upolyd arms -- is
    the ``CancelMonstEvent`` intent (``rules.apply_cancel_monst`` ->
    ``items.cancel_monst``; the resist draw rides ``rng`` through the
    driver, the ``apply_teleport`` precedent).  The producer stays
    pure: C's own call passes ``youattack=TRUE, allow_cancel_kill=
    TRUE, self_cancel=FALSE`` and the SOURCE class of the wand."""
    source = spec.source
    oclass = int(source.oclass) if source is not None else 11  # ObjClass.WAND
    yield [
        CancelMonstEvent(
            target=target.id,
            oclass=oclass,
            youattack=True,
            allow_cancel_kill=True,
            self_cancel=False,
            rng=rng,
        )
    ]


def _zap_teleport(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: bhitm WAN_TELEPORTATION + SPE_TELEPORT_AWAY ->
    u_teleport_mon.  The wand teleports the TARGET; the spell
    teleports the CASTER (the caster side picks the actor).  The move
    is the ``TeleportEvent`` intent (``rules.apply_teleport`` ->
    ``teleport_to_floor``; the intent ends the pre-wave double-apply:
    the old code returned ``teleport_to_floor``'s list and the driver
    applied its StatusEvent("teleport") a second time)."""
    yield [TeleportEvent(target=target.id, rng=rng)]


def _zap_undead_turning(
    world: World, caster: Monster, target: Monster, spec: ZapSpec, rng
) -> Generator[List[Event], List[Event], None]:
    """C: bhitm WAN_UNDEAD_TURNING + SPE_TURN_UNDEAD (243-262):
    ``unturn_dead(mtmp)`` first (the carried corpse / egg revival --
    the ``UnturnDeadEvent`` intent, ``rules.apply_unturn_dead`` ->
    ``revive.unturn_dead``), then the undead arm: ``dmg = rnd(8)``,
    doubled for a knight (dbldam), + the spell bonus on the SPE side,
    through ``resist`` (NOTELL).  The old port model ("the living are
    unaffected" + "is turned and flees!") was re-grounded to C's
    shapes: the undead take the damage; the LIVING get NO line at all
    (C prints nothing for a non-undead target).

    SKIP: zap.c 259 — needs monflee — the ``monflee(mtmp, 0, FALSE, TRUE)`` flee call (monflee itself lives in scrolls.py's subset: SKIP: monmove.c 461-530, there)
    """
    # C 246-247: unturn_dead first; its wake / reveal arms ride C's
    # own tail flags (the registry path keeps the wake default).
    yield [UnturnDeadEvent(target=target.id, you=False, by_hero=True, rng=rng)]
    if not target.is_undead:
        return
    dmg = roll(rng, 8, 1)
    # C 252-255: the knight double-damage gate (dbldam stays False --
    # no quest-art state) then the SPE spell bonus (the spec carries
    # it; wands pass 0).
    if spec.damage_bonus:
        dmg += spec.damage_bonus
    oclass = ObjClass(spec.source.oclass) if spec.source is not None else ObjClass.WAND
    _res, _rev = resist(world, target, oclass, dmg, False, rng)
    yield _rev


# ------------------------------------------------------------
# The registry (C: the bhitm()/zhitm() dispatch on the object type)
# ------------------------------------------------------------

ZAP_EFFECTS: Dict[ZapEffect, EffectFn] = {
    ZapEffect.FIRE: _zap_fire,
    ZapEffect.COLD: _zap_cold,
    ZapEffect.LIGHTNING: _zap_lightning,
    ZapEffect.MAGIC: _zap_magic,
    ZapEffect.STRIKING: _zap_striking,
    ZapEffect.SLEEP: _zap_sleep,
    ZapEffect.DEATH: _zap_death,
    ZapEffect.POISON_GAS: _zap_poison_gas,
    ZapEffect.ACID: _zap_acid,
    # the MONSTER-victim disintegration half (phase E; Wave 224 made
    # the gear arms real): a black dragon's breath that reaches a
    # monster runs C's zhitm disintegration arm (4329-4352) -- the
    # shield, else suit (+ cloak), else the no-suit death -- and
    # dobuzz's disintegrate_mon tail (4737-4770).
    ZapEffect.DISINTEGRATE: _zap_disintegrate,
    ZapEffect.POLYMORPH: _zap_polymorph,
    ZapEffect.CANCELLATION: _zap_cancellation,
    ZapEffect.TELEPORT: _zap_teleport,
    ZapEffect.UNDEAD_TURNING: _zap_undead_turning,
}


# ------------------------------------------------------------
# The beam engine (C: dobuzz, zap.c 4793-5051 -- PLAN-BREATH phase B)
# ------------------------------------------------------------


def spell_hit_bonus(world: World, caster: Monster, spell_otyp: int) -> int:
    """C: spell_hit_bonus (zap.c 3523-3558) -- the hero's to-hit bonus
    for a spell: the skill in the spell's school (restricted /
    unskilled -4, basic 0, skilled +2, expert +3) plus the DEX
    ladder (-3 below 4, -2 below 6, -1 below 8, 0 below 14, +dex-14
    above).  ``spell_otyp`` is C's ``type`` (the spellbook otyp:
    zap.c 4814 ``SPE_MAGIC_MISSILE + damgtype``)."""
    from .rules import current_ability
    from .spells import spell_skilltype
    from .weapon import P_BASIC, P_EXPERT, P_ISRESTRICTED, P_SKILLED, P_UNSKILLED

    skills = you(caster).skills
    skill = (
        skills.skill[spell_skilltype(spell_otyp)]
        if skills is not None
        else P_ISRESTRICTED
    )
    hit_bon = {
        P_ISRESTRICTED: -4,
        P_UNSKILLED: -4,
        P_BASIC: 0,
        P_SKILLED: 2,
        P_EXPERT: 3,
    }.get(
        skill, 0
    )  # P_MASTER / P_GRAND_MASTER: no case in C (hit_bon 0)
    dex = current_ability(caster, "dex")
    if dex < 4:
        hit_bon -= 3
    elif dex < 6:
        hit_bon -= 2
    elif dex < 8:
        hit_bon -= 1
    elif dex >= 14:
        hit_bon += dex - 14
    return hit_bon


def zap_hit(ac: int, spell_bonus: int, rng) -> bool:
    """C: zap_hit (zap.c 4718-4734) -- will a zap/spell/breath attack
    score a hit against armor class `ac`?  `spell_bonus` is C's
    `spell_hit_bonus(type)` (3523-3558), computed by the caller
    (dobuzz, from the beam's spell otyp); 0 for wands, breath and the
    hero square (C 4976 passes 0 unconditionally).

    Draw pattern (the SeqRng budget, §6):
    - ONE `rn2(20)` always;
    - when it returns 0 (the 1-in-20 "naked target ducks" arm): ONE
      `rnd(10)` and the hit test is `rnd(10) < ac + spell_bonus`;
    - otherwise the hit test is `3 - chance < ac_value(ac) + bonus`,
      and `ac_value` draws `-rnd(-ac)` ONLY when ac < 0 (the
      PLAN-ARMOR determinism note) -- so a hero with negative AC and a
      non-zero chance spends TWO draws here."""
    chance = rng.randint(0, 19)  # C: rn2(20)
    if chance == 0:
        # small chance for a naked target to avoid being hit
        return rng.randint(1, 10) < ac + spell_bonus
    # very high armor protection does not achieve invulnerability
    ac = ac_value(ac, rng)
    return 3 - chance < ac + spell_bonus


def _hit_line(world: World, caster: Monster, target: Monster, btype: int, rng) -> Event:
    """C: `hit(flash_str(fltyp, FALSE), mon, exclam(tmp))` (dobuzz
    4949-4950 -> zap.c 3569-3582) -- the "The bolt of fire hits the
    goblin!" line.  The port's rendering (the flash_str name is C's;
    the sentence shape is the port's, like every other hit line).
    C's `sayhit` (4799; breamm passes utarget) gates the line on the
    event being OUT of the viewer's sight -- a no-op in the port, whose
    lines are always spoken (the module's vision divergence, recorded
    here so phase E's caller does not re-add the parameter)."""
    return MessageEvent(
        f"The {flash_str(btype, world.hero, rng)} hits the {target.name.lower()}!"
    )


def _miss_line(world: World, btype: int, mon: Monster, rng) -> Event:
    """C: `miss(flash_str(fltyp, FALSE), mon)` (dobuzz 4966-4970 ->
    miss, zap.c 3559-3568) -- "The bolt of fire misses the goblin!".
    Port rendering of C's "%s %smisses %s!" with the article folded.
    C's `saymiss` (4799) is the `sayhit` no-op, same as `_hit_line`."""
    return MessageEvent(
        f"The {flash_str(btype, world.hero, rng)} misses the " f"{mon.name.lower()}!"
    )


# ------------------------------------------------------------
# The terrain (C: zap_over_floor, zap.c 5154-5511 -- PLAN-BREATH
# phase D) and the bounce (C: bounce_dir 4677-4715 + the make_bounce
# block 5012-5037)
# ------------------------------------------------------------


# C: zap.c 5393-5400 -- the door text's verb ladder: a wand zap says
# "bolt", a spell says "spell", a breath (or anything else) says
# "blast".
def _zap_verb(btype: int) -> str:
    ztype = zaptype(btype)
    if ztype < ZT_SPELL(0):
        return "bolt"
    if ztype < ZT_BREATH(0):
        return "spell"
    return "blast"


# C: zap_over_floor's damgtype switch (5176-5388) -- the terrain the
# beam crosses, per damage type.  The three IMPLEMENTED rows are the
# ones the port's terrain can hold today (PLAN-BREATH §2.9):
#   - fire's burning-web arm (5177-5186) -- `traps.burn_web`;
#   - the secret-door reveal (5412-5423) -- handled in
#     `zap_over_floor` itself (it feeds the door block below);
#   - the closed-door destruction table (5426-5501) -- handled in
#     `zap_over_floor` through `doors.destroy_door`.
# Every other row C's switch owns is named here with its C span and
# its owner; an empty row means the terrain that fires it is not
# generated by any ported level generator yet, and the beam passes
# over it unchanged (the row exists so the hole is a DATA row, not a
# silent omission).
TERRAIN_ZAPS: Dict[int, str] = {
    # damgtype digit (fltyp % 10) -> the named deferral
    ZT_FIRE: (
        "LIVE (Wave 285): ice melt (5187-5188), pool evaporation -> "
        "pit with rangemod -3 + the rnd(5) steam cloud (5189-5242), "
        "fountain steam with rangemod -1 + the rnd(3) cloud "
        "(5243-5249) -- the melt_ice / dryup tails are named skips "
        "(melt-ice / waterlevel)"
    ),
    ZT_COLD: (
        "LIVE (Wave 285): pool / lava / lavawall freezing with the "
        "chance roll (5252-5336) -- the melt-ice timer tail is a "
        "named skip"
    ),
    ZT_POISON_GAS: (
        "LIVE (Wave 285): the 1x1 gas cloud placement (5350-5356, "
        "create_gas_cloud) on a ZAP_POS square"
    ),
    ZT_LIGHTNING: (
        "LIVE (Wave 285): iron bars melting with the 9/10 pass roll "
        "(5358-5364, 5366-5383) -- the dissolve_bars tail is a named "
        "skip (ironbars)"
    ),
    ZT_ACID: "LIVE (Wave 285): iron bars corroding (5361-5383)",
}


def _is_ice_tile(tile: Tile) -> bool:
    """C: is_ice (dbridge.c 86-97) -- ICE, or a DRAWBRIDGE_UP whose
    ``drawbridgemask`` carries DB_ICE under the bridge."""
    if tile.typ == TerrainType.ICE:
        return True
    return (
        tile.typ == TerrainType.DRAWBRIDGE_UP
        and (tile.drawbridgemask & DB_UNDER) == DB_ICE
    )


def zap_over_floor(
    world: World, pos: Pos, btype: int, rng
) -> Generator[List[Event], List[Event], int]:
    """C: zap_over_floor (zap.c 5154-5511) -- the terrain effects of a
    beam crossing one square.  An EFFECT-YIELDING PRODUCER
    (PLAN-ZAP-PURE): the terrain writes leave as intents (the burning
    web's ``TrapDestroyedEvent``, the secret door's ``SecretDoorEvent``,
    the closed door's ``DoorDestroyEvent``) and the generator RETURNS
    C's ``rangemod`` -- the amount the walk's remaining range moves
    (negative; the closed-door stop is -1000), and the walk MUST apply
    it (§6's trap: dropping it lets a bolt pass through a closed door).

    The implemented rows (PLAN-BREATH §4 phase-D item 2):

    - the burning web (5177-5186): fire over a WEB trap --
      "A web bursts into flames!" through `traps.burn_web`; C's
      see_it gate drops out (no display; the port voices the line);
    - the secret-door reveal (5412-5423): SDOOR -> DOOR through
      `mklev.cvt_sdoor_to_door` + `recalc_block_point`, "<Your/the>
      <bolt|spell|blast> reveals a secret door." (C's verb ladder,
      `_zap_verb`); the rogue-level draft arm is a named skip;
    - the closed-door block (5426-5501): rangemod = -1000 ALWAYS
      (the door stops the beam, destroyed or not), the destruction
      table through `doors.destroy_door` -- fire / cold / the breath
      disintegration -> D_NODOOR, lightning -> D_BROKEN, anything
      else absorbs.  The death RAY (C's `abs(type) !=
      ZT_BREATH(ZT_DEATH)` arm at 5444, "the door absorbs" via
      def_case) is split HERE: a non-breath ZT_DEATH arrives at
      destroy_door as a non-DEATH type (its own docstring names this
      contract).  The shop billing / exploding-wand / sense / hear
      texts / picking_at arms are the named skips `doors.destroy_door`
      records.

    The named-empty rows (TERRAIN_ZAPS above): ice / water / lava /
    fountains / sinks / iron bars / trees -- not generated today.
    The fire tail (`burn_floor_objects`, 5503-5507) is live
    (`core.destroy.burn_floor_objects`); the `wakeup(mon, ...)` tail
    (5508-5509) is a NAMED skip -- C's wakeup tail is gated on
    `!ignoremon`, and
    dobuzz's ONLY call site passes `ignoremon = TRUE` (4872), so a beam
    never wakes a monster from this function; the FALSE-passing callers
    are explode()'s (the explode.c wave).  The port does not wake
    either (the same dead half, recorded).

    SKIP: zap.c 5421-5422 — needs rogue-level — the secret-door reveal's ``else if (Is_rogue_level(&u.uz)) draft_message(FALSE)`` arm
    SKIP: zap.c 5392-5409 — needs exploding-wands — the ``yourzap`` / ``exploding_wand_typ`` zapverb block (the port's ``_zap_verb`` holds the ladder only)
    SKIP: zap.c 5457-5465 — needs exploding-wands — the def_case exploding-wand (``WAN_STRIKING``) door hint
    SKIP: zap.c 5466-5476 — needs display — the see_it "door absorbs %s %s" / ``You_feel("vibrations.")`` text arms (the port speaks one folded line)
    SKIP: zap.c 5489-5495 — needs display — the see / sense / hear text arms of the door destruction (no Deaf-gated You_hear in the port)
    SKIP: zap.c 5496-5499 — needs occupation-interrupt — the ``picking_at(x, y)`` stop_occupation / reset_pick arm
    SKIP: zap.c 5508-5509 — needs zap-explode — the ``wakeup(mon, ...)`` tail (dobuzz's only call passes ignoremon=TRUE)
    SKIP: zap.c 5187-5188 — needs melt-ice — the fire arm's ``melt_ice`` tail (``trap_ice_effects`` / ``obj_ice_effects`` / boulder / ``minliquid``; the ICE -> POOL/MOAT write is live)
    SKIP: zap.c 5205-5218 — needs waterlevel — the fire arm's non-POOL ``is_pool`` arm (MOAT / DRAWBRIDGE_UP / WATER: the ``Is_waterlevel`` gate is constant False, so only POOL is reachable)
    SKIP: zap.c 5223-5241 — needs waterlevel — the fire arm's post-evaporation swimmer-unhide / pit-trigger tail (the pool -> PIT ``maketrap`` + ``dotrap`` / ``mintrap``)
    SKIP: zap.c 5252-5336 — needs melt-ice — the cold arm's freezing tail (``start_melt_ice_timeout`` / ``obj_ice_effects`` / the ``u.uinwater`` + ``utrap`` arms; the POOL/LAVAPOOL -> ICE/ROOM write and the ``chance`` gate are live)
    SKIP: zap.c 5338-5347 — needs melt-ice — the cold arm's existing-ice firm-up arm (``spot_time_left`` / ``spot_stop_timers`` / ``start_melt_ice_timeout``)
    SKIP: zap.c 5362-5383 — needs ironbars — the lightning / acid arm's iron-bars melt / corrode tail (``dissolve_bars``'s DOOR/CORR choice + the shop damage record; the ``rn2(10)`` pass roll and the W_NONDIGGABLE arm are live)
    """
    rangemod = 0
    if not world.map.in_bounds(pos):
        return rangemod
    tile = world.map.tile_at(pos)
    damgtype = zaptype(btype) % 10

    # C 5176-5388: the damage-type switch.  The fire / cold / poison-gas /
    # lightning-acid arms mutate the tile in place (C's ``lev->typ = ...``
    # writes), then ``vision.recalc_block_point`` refreshes the sight row
    # the change may have moved (the same choke point ``set_tile`` uses).
    # The hero's ``cansee`` gate is the port's ``vision.can_see``.
    if damgtype == ZT_FIRE:
        # C 5177-5186: fire over a burning web (traps.burn_web's body:
        # the WEB trap is deleted -- the TrapDestroyedEvent intent, the
        # line the producer speaks)
        from .traps import t_at  # local import: traps imports nothing of zap
        from .types import TrapType

        web = t_at(world, pos)
        if web is not None and web.trap_type == TrapType.WEB:
            yield [
                TrapDestroyedEvent(trap_id=web.id),
                MessageEvent("A web bursts into flames!"),
            ]
        # C 5187-5188: fire over ice melts it (melt_ice; the timer /
        # boulder / minliquid tail is the melt-ice row above)
        if _is_ice_tile(tile):
            tile.typ = TerrainType.POOL
            recalc_block_point(world, pos)
            yield [MessageEvent("The ice crackles and melts.")]
        # C 5189-5242: fire over water evaporates it (POOL -> pit,
        # rangemod -3).  C's `create_gas_cloud(x, y, rnd(5), 0)` steam
        # cloud is LIVE (`rnd(5)` = 1..5 squares, no damage); the
        # pit-trigger tail below stays the waterlevel row.
        elif is_pool(tile.typ):
            from .region import create_gas_cloud

            _, cloud_events = create_gas_cloud(
                world, pos[0], pos[1], _rnd(rng, 5), 0, rng
            )
            if cloud_events:
                yield cloud_events
            tile.typ = TerrainType.ROOM
            recalc_block_point(world, pos)
            rangemod -= 3
            yield [MessageEvent("The water evaporates.")]
        # C 5243-5249: fire over a fountain makes steam and dries it up
        # (`create_gas_cloud(x, y, rnd(3), 0)` = 1..3 squares, no
        # damage; rangemod -1; the dryup() rn2(3) gate is a named skip)
        elif tile.typ == TerrainType.FOUNTAIN:
            from .region import create_gas_cloud

            _, cloud_events = create_gas_cloud(
                world, pos[0], pos[1], _rnd(rng, 3), 0, rng
            )
            if cloud_events:
                yield cloud_events
            tile.typ = TerrainType.ROOM
            recalc_block_point(world, pos)
            rangemod -= 1
            yield [MessageEvent("Steam billows from the fountain.")]

    if damgtype == ZT_COLD and (
        is_pool(tile.typ) or is_lava(tile.typ) or tile.typ == TerrainType.LAVAWALL
    ):
        # C 5252-5258: the freezing gate -- WATERWALL freezes always;
        # a lavawall freezes on the chance roll (``chance = max(2, 5 +
        # temperature * 10)``; Is_waterlevel is constant False here).
        lavawall = tile.typ == TerrainType.LAVAWALL
        chance = max(2, 5 + world.map.flags.temperature * 10)
        if tile.typ == TerrainType.WATER or (lavawall and _rn2(rng, chance)):
            rangemod -= 1000  # stop
        else:
            # C 5272-5291: the freeze write -- a pool becomes ICE, lava
            # becomes ROOM (a drawbridge / lavawall write is the named
            # melt-ice tail); rangemod -3.
            if tile.typ == TerrainType.DRAWBRIDGE_UP:
                tile.drawbridgemask &= ~DB_UNDER
                tile.drawbridgemask |= DB_ICE
            elif lavawall:
                tile.typ = TerrainType.ROOM
            elif is_lava(tile.typ):
                tile.typ = TerrainType.ROOM
            else:
                tile.typ = TerrainType.ICE
            recalc_block_point(world, pos)
            rangemod -= 3
            yield [MessageEvent("The water freezes.")]

    if damgtype == ZT_POISON_GAS:
        # C 5350-5356: a 1x1 gas cloud (``create_gas_cloud(x, y, 1, 8)``)
        # on a ZAP_POS square (``typ >= POOL``)
        if tile.typ >= TerrainType.POOL:
            from .region import create_gas_cloud

            _, cloud_events = create_gas_cloud(world, pos[0], pos[1], 1, 8, rng)
            if cloud_events:
                yield cloud_events

    if damgtype in (ZT_LIGHTNING, ZT_ACID) and tile.typ == TerrainType.IRONBARS:
        # C 5362-5383: lightning passes 9/10 of the time (``rn2(10)``);
        # the bars melt (lightning) or corrode (acid), rangemod -3.
        # The W_NONDIGGABLE arm leaves them intact.
        if damgtype == ZT_LIGHTNING and _rn2(rng, 10):
            pass  # the 9/10 pass roll: nothing happens
        elif tile.wall_info & W_NONDIGGABLE:
            verb = "corrode" if damgtype == ZT_ACID else "melt"
            yield [MessageEvent(f"The iron bars {verb} somewhat but remain intact.")]
        else:
            rangemod -= 3
            tile.typ = TerrainType.ROOM
            recalc_block_point(world, pos)
            verb = "corrode away" if damgtype == ZT_ACID else "melt"
            yield [MessageEvent(f"The iron bars {verb}.")]

    # C 5412-5423: a secret door is revealed (and becomes a REAL,
    # closed door -- which the block below then treats as one, exactly
    # C's comment at 5415-5416).  C's ORDER: the reveal writes the
    # tile and the door block below reads it in the SAME pass, so the
    # reveal is applied BEFORE the door test reads the tile -- the
    # driver's apply-before-resume is what makes the read see it.
    if is_sdoor(tile.typ):
        yield [
            SecretDoorEvent(pos=pos),
            MessageEvent(
                f"{'Your' if btype >= 0 else 'The'} {_zap_verb(btype)} "
                "reveals a secret door."
            ),
        ]
        # C 5415-5416: the revealed door is closed -- the block below
        # treats it as one (the tile write has been applied by the
        # driver between the yield and this resume)

    # C 5426-5501: a closed door absorbs the blast's remaining range
    if closed_door(world, pos):
        rangemod = -1000
        # C 5431-5477's switch, mapped onto destroy_door's contract:
        # fire -> FIRE, cold -> COLD, lightning -> LIGHTNING; the
        # ZT_DEATH arm fires ONLY for the breath (C 5442-5449: the ray
        # falls to def_case -- the absorb); every other type is the
        # absorb arm too (a non-destroying type).
        if damgtype == ZT_FIRE:
            door_dam = DamageType.FIRE
        elif damgtype == ZT_COLD:
            door_dam = DamageType.COLD
        elif damgtype == ZT_LIGHTNING:
            door_dam = DamageType.LIGHTNING
        elif damgtype == ZT_DEATH and zaptype(btype) == ZT_BREATH(ZT_DEATH):
            door_dam = DamageType.DEATH
        else:
            door_dam = DamageType.MAGIC_MISSILE  # def_case: the absorb
        yield [DoorDestroyEvent(pos=pos, damgtype=door_dam)]

    # C 5503-5507: the fire arm's burn_floor_objects tail (the
    # fire beam burns scrolls / spellbooks / slime on the square,
    # then ignite_items).  u_caused is C's `type >= 0` (the hero's
    # beam); the monster's spell encoding is negative.
    if damgtype == ZT_FIRE:
        from .destroy import burn_floor_objects

        yield from burn_floor_objects(world, pos, True, btype >= 0, rng)

    return rangemod


def flashburn(world: World, duration: int) -> List[Event]:
    """C: zap.c#flashburn (3074-3094) -- light[ning] causes blindness.

    The hero is blinded by ``duration`` turns unless ``resists_blnd``
    answers TRUE (C's mondata.c 248-272, reduced: the hero is already
    blind (``Blind``), ``Unaware`` (sleeping / fainted), carries an
    AD_BLND attack (the Archon / dust vortex / cobra / raven half), or
    has the ``Prop.BLINDED`` property -- the port's blind-resistance
    stand-in, the detect.py reading).  The ``resists_blnd_by_arti``
    (Sunsword) half and its ``!via_lightning`` sparkle arm are a named
    skip: no artifact state exists yet, and every port call site is a
    lightning one (C's ``via_lightning`` is TRUE at all of them), so
    the parameter is not carried -- it returns with the artifact arm.

    SKIP: zap.c 3089-3092 — needs artifact — ``resists_blnd_by_arti`` / the ``!via_lightning`` sparkle arm (no artifact state)

    On a successful blind the line is C's ``You(are_blinded_by_the_flash)``
    (zap.c 63: "are blinded by the flash!") and the duration rides a
    ``StatusEvent("blind")`` intent -- the same choke point
    ``rules.apply_blind`` owns.  ``make_blinded``'s "Your vision
    clears." half (potion.c 300-320) only fires when the hero was
    already blind, and ``resists_blnd`` already short-circuits that
    case, so it is not reachable here.  Returns the events (empty
    when resisted); C's boolean is ``bool(events)``.
    """
    hero = world.hero
    if (
        hacklib.is_blind(hero)
        or hacklib.is_asleep(hero)
        or hacklib.is_fainted(hero)
        or has_property(world, hero, Prop.BLINDED)
        or (hero.mdata is not None and dmgtype_fromattack(hero.mdata, AD_BLND, AT_EXPL))
    ):
        return []
    return [
        MessageEvent("You are blinded by the flash!"),
        StatusEvent(target=hero.id, effect="blind", duration=duration),
    ]


def mon_spell_hits_spot(
    world: World, pos: Pos, adtyp: int, rng
) -> Generator[List[Event], List[Event], None]:
    """C: zap.c#mon_spell_hits_spot (5514-5547) -- a monster has cast
    flames or frost (or a shower of missiles) at ``pos``; so far only
    the hero's square is ever passed (mcastu.c 265 / 280 / 294 / 561 /
    594).  The caster is UNUSED in C and stays out of the signature.

    Two halves, in C's order: the AD_MAGM / AD_ACID engraving wipe --
    ``wipe_engr_at(x, y, strlen(etext) + d(6, 6), TRUE)`` (the port's
    single text copy is the ``actual_text``), then the ``zap_over_floor``
    call with C's exact encoding (``zt_typ = adtyp - 1``,
    ``zapdmgtyp = -ZT_SPELL(zt_typ)`` -- the negative sign is what
    makes the walk read it as a monster's spell; ``shopdamage`` and
    the ``ignoremon`` flag are folded away: the port's
    ``zap_over_floor`` has no shop-damage record and the hero's own
    square carries no monster to wake).  The ``adtyp`` range gate
    (``AD_MAGM <= adtyp <= AD_ACID``) is kept as a guard; C's
    ``impossible`` arm outside it is a no-op here.

    SKIP: zap.c 5528 — needs water — ``wipe_engr_at``'s ``is_ice`` half (no ice terrain; the magical half is ported)
    """
    from .engrave import engr_at, wipe_engr_at

    if adtyp in (AD_MAGM, AD_ACID):
        ep = engr_at(world.map, pos[0], pos[1])
        if ep is not None and ep.text:
            wipe_engr_at(
                world.map,
                pos[0],
                pos[1],
                len(ep.text) + _dice(rng, 6, 6),
                rng,
                magical=True,
            )
    if AD_MAGM <= adtyp <= AD_ACID:
        yield from zap_over_floor(world, pos, -ZT_SPELL(adtyp - 1), rng)


def _dice(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


def bounce_dir(
    world: World, sx: int, sy: int, dx: int, dy: int, bounceback: int, rng
) -> Tuple[int, int]:
    """C: bounce_dir (zap.c 4677-4715) -- which direction a ray
    bounces from a bouncing location ((sx, sy), direction (dx, dy); the
    caller guarantees the square is !ZAP_POS or a closed door).
    `bounceback` is C's 1/n chance of bouncing straight back.

    A zero delta on either axis reverses with NO draw (C's
    `!*ddx || !*ddy` short-circuit at 4682 -- any straight N/S/E/W zap
    simply reverses); otherwise the 1/bounceback back-roll is spent,
    and on the non-reverse the perpendicular open squares are probed
    in C's order (the y-axis square first, then the x-axis one, with
    the `rn2(2)` tie-break at 4700): bounce 1 reflects the y axis,
    bounce 2 reflects the x axis, bounce 0 reverses BOTH.

    C's IS_ROOM clause (4693/4698) reads `IS_ROOM(rmn)` -- ROOM and up
    -- and the port's `is_room` is that test.  The air-level and
    fireball arms of the CALLER are named skips (no air levels; the
    fireball keeps its own burst)."""
    if not dx or not dy or (bounceback > 0 and not _rn2(rng, bounceback)):
        return -dx, -dy
    lsy = sy - dy
    lsx = sx - dx
    bounce = 0
    if world.map.in_bounds((sx, lsy)):
        rmn = world.map.tile_at((sx, lsy)).typ
        if (
            rmn >= TerrainType.POOL
            and not closed_door(world, (sx, lsy))
            and (
                is_room(rmn)
                or (
                    world.map.in_bounds((sx + dx, lsy))
                    and world.map.tile_at((sx + dx, lsy)).typ >= TerrainType.POOL
                )
            )
        ):
            bounce = 1
    if world.map.in_bounds((lsx, sy)):
        rmn = world.map.tile_at((lsx, sy)).typ
        if (
            rmn >= TerrainType.POOL
            and not closed_door(world, (lsx, sy))
            and (
                is_room(rmn)
                or (
                    world.map.in_bounds((lsx, sy + dy))
                    and world.map.tile_at((lsx, sy + dy)).typ >= TerrainType.POOL
                )
            )
        ):
            if not bounce or not _rn2(rng, 2):
                bounce = 2
    if bounce == 0:
        return -dx, -dy
    if bounce == 1:
        return dx, -dy
    return -dx, dy


# ------------------------------------------------------------
# The hero victim (C: zhitu, zap.c 4414-4605 -- PLAN-BREATH phase C)
# ------------------------------------------------------------


def _killer_text(fltxt: str, caster: Optional[Monster], btype: int) -> str:
    """C: zhitu's kbuf (4575-4603) -- the death attribution.  C's verb
    ladder is the beam type's family (`abstyp < 10` wand -> "zapped"
    /"played", `< 20` spell -> "cast", `< 30` breath -> "exhaled",
    else "imagined"); `death_inflicted_by` builds "X inflicted by
    <mon>" for a monster beam and strsubst swaps "inflicted" for the
    verb.  The port keeps the shape with the caster threaded in
    (phase B's dobuzz takes `caster_id`; C reads the gb.buzzer
    global).  The hero's own rebound (`"%sself"`, 4593-4596) is a
    named skip -- phase D's bounce can produce it.

    SKIP: zap.c 4593-4596 — needs rebound — the "%s %s by %sself" hero self-kill text (C's own FIXME; phase D's bounce can produce a self-hit)
    SKIP: zap.c 4579-4581 — needs instruments — the "played" verb arm (the fire / frost horn; music.c 634 is its caller)
    """
    abstyp = zaptype(btype)
    if abstyp < 10:
        verb = "zapped"
    elif abstyp < 20:
        verb = "cast"
    elif abstyp < 30:
        verb = "exhaled"
    else:
        verb = "imagined"  # should never happen
    if caster is not None:
        return f"{fltxt} {verb} by the {caster.name.lower()}"
    return fltxt


def _damage_type_for(abstyp: int) -> DamageType:
    """The zhitm/zhitu damage-type mapping (the phase-A encoding's
    `fltyp % 10` digit back onto the port's DamageType): 0 magic
    missile, 1 fire, 2 cold, 4 death, 5 lightning, 7 acid.  3 (sleep)
    and 6 (poison gas) are statuses here and never reach
    apply_damage as damage at all."""
    table = {
        0: DamageType.MAGIC_MISSILE,
        1: DamageType.FIRE,
        2: DamageType.COLD,
        5: DamageType.LIGHTNING,
        7: DamageType.ACID,
        # C 4522's done(DIED): the death / disintegration arms kill
        # through apply_damage's kill path, so the event must carry
        # DEATH -- C's own krt_death flavour, not an element
        4: DamageType.DEATH,
    }
    return table[abstyp % 10]


def zhitu(
    world: World,
    btype: int,
    nd: int,
    caster: Optional[Monster],
    rng,
) -> Generator[List[Event], List[Event], None]:
    """C: zhitu (zap.c 4414-4605) -- the hero is hit by a beam.

    An EFFECT-YIELDING PRODUCER (PLAN-ZAP-PURE): the seen-resistance
    bookkeeping leaves as ``SeenResEvent`` intents and the acid arm's
    corrosion as an ``ErodeArmorEvent``; the disintegration arms
    destroy the armour inline through ``worn.disintegrate_arm``
    (Wave 224: C's ``disintegrate_arm`` -> ``wornarm_destroyed``).
    The driver applies each batch before the walk resumes (C applies
    every write inline too).

    The eleven-case switch on `zaptype(type) % 10`, reduced to what
    exists (PLAN-BREATH §5.2/§5.3):

    - `Antimagic` (magic missile) / `Fire_resistance` (fire) /
      `Cold_resistance` / `Sleep_resistance` / `Disint_resistance` /
      `Shock_resistance` / `Acid_resistance` all read
      `props.has_property` (decision 10); the `monstseesu` /
      `monstunseesu` seen-resistance bookkeeping (the dragons that
      LEARN) happens per arm, in C's order -- the fire / cold /
      lightning arms roll the dice FIRST, even when resisted (C's
      `orig_dam = d(nd, 6)` precedes the resistance test); the
      `exercise()` calls are wired (Wave 206: the magic-missile 4431,
      the lightning 4533 and the acid 4550 arms); the
      `ugolemeffects`, `burn_away_slime` and `shieldeff` are named
      skips (§5.2/§5.3); the `destroy_items` / `ignite_items` halves
      are live (`core.destroy`, Wave 223);
    - sleep: the port's sleep StatusEvent, duration C's `d(nd, 25)`
      shape -- the demo's flat 25 (no draw, the established
      Simplification; `SKIP: zap.c 4475`);
    - death / disintegration: the breath arm (`abstyp == ZT_BREATH(
      ZT_DEATH)`, C 4479) walks the disintegration order
      **shield, else suit (+ cloak), else cloak + shirt then death**
      -- NOT `worn.disintegrate_arm`'s scroll order (cloak first; the
      plan §4 phase-C item 2's two-orders rule).  C's
      `inventory_resistance_check(AD_DISN)` (4480) IS wired (Wave
      224: the `core.destroy` module owns it) -- draw order: the
      Disint_resistance check FIRST (no draw), then the check's
      `rn2(100)` ONLY when the hero's resistance percentage is
      non-zero (black dragon scales / an artifact).  Each arm's
      `disintegrate_arm(uarmX)` is C's TARGETED call: the slot is
      read from the worn scan (`which_armor`) and passed as `atmp`,
      so C's own cloak / suit / shirt cascade does NOT run inside
      it (the breath's order IS the cascade); the item itself is
      destroyed (the `item-destruction` row 4492 CLOSED, Wave 224).
      The ray arm's
      nonliving / is_demon immunity (C 4507-4510, "You seem
      unaffected.") reads the hero's form row -- the polymorph
      per-module arm (Wave 135): a form that is undead / a golem /
      a vortex / a mane or a demon survives the death ray; C's
      `Upolyd &&` gate needs no port, the row answers it (the
      Wave-133 can_wear reading -- a human hero's row is neither).
      Then the hero's "aren't affected" (`Antimagic`, C 4511) and the
      lethal `DamageEvent` DEATH (C's `done(DIED)` -- apply_damage's
      kill path); the `ugrave_arise` no-corpse marker is a named skip
      (no graves in the subset);
    - poison gas: the port's poison StatusEvent (15 turns is C's
      `poisoned("blast", A_DEX, "poisoned blast", 15)`, 4540); C's
      1-in-3 strength drain inside `poisoned` is a named skip;
    - acid: `Acid_resistance` -> "The acid doesn't hurt." (dam 0) else
      "The acid burns!" + d(nd, 6) + the 1-in-6
      `erode_armor(ERODE_CORRODE)` (C 4558-4559); C's `acid_damage(uwep)`
      erodes the hero's WEAPON, not the hero, and the twoweap rolls
      need two weapons -- named skips;
    - the tail (4575-4603): `Half_spell_damage` halves the damage for
      wand / spell beams only (`abstyp < 20`, C 4600-4601); no subset
      item conveys `Prop.HALF_SPDAM` (§5.10) -- the test is written
      anyway (`SKIP: zap.c 4600-4601`).  The killer text carries C's verb ladder through
      `_killer_text`.  Damage leaves as a `DamageEvent` (decision 5):
      `dobuzz` returns intents, the caller processes them.
      `apply_damage`'s own resistance re-check is a no-op here -- the
      hero's DEATH resistance was tested in the switch, and the other
      types' damage only arrives unresisted.

    SKIP: zap.c 4441 — needs ugolemeffects — the fire arm's ``ugolemeffects(AD_FIRE, orig_dam)`` (the cold / lightning arms 4460 / 4530 are the same call)
    SKIP: zap.c 4446 — needs slime — ``burn_away_slime()`` in the fire arm (the port has no slimed state; timeout.c 448-453 is a no-op here)
    SKIP: zap.c 4426 — needs display — the ``shieldeff(sx, sy)`` flash (the shielded arms 4438, 4457, 4470, 4508, 4512, 4527)
    SKIP: zap.c 4480 — needs artifacts — ``inventory_resistance_check(AD_DISN)`` (the artifact armour; the 4486-4487 ``disn_prot`` arm dies with it)
    SKIP: zap.c 4521 — needs corpses — the ``u.ugrave_arise`` no-corpse marker of the disintegration death (no graves in the subset)
    SKIP: zap.c 4475 — needs sleep-duration — the ``fall_asleep(-d(nd, 25), TRUE)`` sleep draw (the port's flat 25 StatusEvent)
    SKIP: zap.c 4540 — needs poison — C's 1-in-3 strength drain inside ``poisoned("blast", A_DEX, "poisoned blast", 15)``
    SKIP: zap.c 4554-4555 — needs acid-damage — the ``acid_damage(uwep)`` roll (the hero's weapon corrosion)
    SKIP: zap.c 4556-4557 — needs acid-damage — the ``u.twoweap`` second ``acid_damage(uswapwep)`` arm (the ``twoweap`` flag exists; ``acid_damage`` does not)
    SKIP: zap.c 4600-4601 — needs artifacts — the ``Half_spell_damage`` halving of wand / spell beams (no subset item conveys the prop; the test is written and pinned anyway)
    """
    hero = world.hero
    abstyp = zaptype(btype)
    dam = 0
    events: List[Event] = []
    case = abstyp % 10
    if case == ZT_MAGIC_MISSILE:
        if has_property(world, hero, Prop.ANTIMAGIC):
            events.append(MessageEvent("The missiles bounce off!"))
            events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=True))
        else:
            dam = roll(rng, 6, nd)
            events += exercise(world, A_STR, False, rng)  # C: 4431
            events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=False))
    elif case == ZT_FIRE:
        dam = roll(rng, 6, nd)  # C 4436: the roll PRECEDES the check
        if has_property(world, hero, Prop.FIRE_RES):
            events.append(MessageEvent("You don't feel hot!"))
            events.append(SeenResEvent(mask=M_SEEN_FIRE, learn=True))
        else:
            events.append(SeenResEvent(mask=M_SEEN_FIRE, learn=False))
        # C 4447-4452: flush the accumulated batch (the driver applies
        # the SeenRes before the pack burn runs, as C applies every
        # write inline), then burnarmor gates destroy_items +
        # ignite_items.  burnarmor returns its message events; a
        # non-empty list is C's TRUE (something was hit).
        yield events
        events = []
        from .destroy import destroy_items, ignite_items
        from .worn import burnarmor

        _burn_events, burn_hit = burnarmor(world, hero, rng)
        if _burn_events:
            yield _burn_events
        if burn_hit:
            if not _rn2(rng, 3):
                yield from destroy_items(world, hero, 2, dam, rng)  # AD_FIRE
            if not _rn2(rng, 3):
                ignite_items(world, hero, rng)
    elif case == ZT_COLD:
        dam = roll(rng, 6, nd)  # C 4455: as above
        if has_property(world, hero, Prop.COLD_RES):
            events.append(MessageEvent("You don't feel cold."))
            events.append(SeenResEvent(mask=M_SEEN_COLD, learn=True))
        else:
            events.append(SeenResEvent(mask=M_SEEN_COLD, learn=False))
        # C 4465-4466: flush, then the !rn2(3) destroy_items(AD_COLD,
        # orig_dam) arm.
        yield events
        events = []
        from .destroy import destroy_items

        if not _rn2(rng, 3):
            yield from destroy_items(world, hero, 3, dam, rng)  # AD_COLD
    elif case == ZT_SLEEP:
        if has_property(world, hero, Prop.SLEEP_RES):
            events.append(MessageEvent("You don't feel sleepy."))
            events.append(SeenResEvent(mask=M_SEEN_SLEEP, learn=True))
        else:
            events.append(SeenResEvent(mask=M_SEEN_SLEEP, learn=False))
            # SKIP: zap.c 4475 — needs sleep-duration — the ``fall_asleep(-d(nd, 25), TRUE)`` draw (the port's flat 25)
            events.append(StatusEvent(hero.id, "sleep", 25))
    elif case == ZT_DEATH:
        if abstyp == ZT_BREATH(ZT_DEATH):
            # C 4479-4506: the disintegration order -- shield, else
            # suit (+ cloak), else cloak + shirt then death
            from .destroy import inventory_resistance_check
            from .worn import disintegrate_arm

            # C 4480: the check is drawn FIRST (its rn2(100) only
            # when the hero's DISINT_RES percentage is non-zero)
            disn_prot = inventory_resistance_check(world, 5, rng)
            if has_property(world, hero, Prop.DISINT_RES):
                events.append(MessageEvent("You are not disintegrated."))
                events.append(SeenResEvent(mask=M_SEEN_DISINT, learn=True))
                yield events
                return
            if disn_prot:
                # C 4486-4487: the armor protected; silent break
                yield events
                return
            events.append(SeenResEvent(mask=M_SEEN_DISINT, learn=False))
            yield events
            events = []
            shield = which_armor(world, hero, W_ARMS)
            suit = which_armor(world, hero, W_ARM)
            cloak = which_armor(world, hero, W_ARMC)
            shirt = which_armor(world, hero, W_ARMU)
            if shield is not None:
                # destroy shield; other possessions are safe (C
                # 4490-4493): the TARGETED disintegrate_arm(atmp)
                # destroys the shield and nothing else
                yield disintegrate_arm(world, hero.id, rng, target=shield)
                return
            if suit is not None:
                # destroy suit; if present, cloak goes too (C
                # 4494-4499) -- two TARGETED calls, the cloak first
                if cloak is not None:
                    events += disintegrate_arm(world, hero.id, rng, target=cloak)
                events += disintegrate_arm(world, hero.id, rng, target=suit)
                yield events
                return
            # no shield or suit: you're dead; wipe out cloak and/or
            # shirt in case of life-saving (C 4501-4506)
            if cloak is not None:
                events += disintegrate_arm(world, hero.id, rng, target=cloak)
            if shirt is not None:
                events += disintegrate_arm(world, hero.id, rng, target=shirt)
            yield events
            # C: done(DIED) -- the blast is LETHAL, not nd damage; the
            # port kills through apply_damage's kill path (no life-saving
            # exists, so the hero's current hp IS the lethal amount)
            dam = hero.hp
        else:
            # C 4507-4510: the ray arm's form immunity -- a nonliving
            # or demon form shrugs the death ray off (the polymorph
            # per-module arm, Wave 135; C's Upolyd && gate needs no
            # port, the row answers it)
            fdat = hero.mdata
            if fdat is not None and (nonliving(fdat) or is_demon(fdat)):
                # (C 4508's shieldeff rides the module's standing
                # zap.c 4426 -- needs display -- named skip)
                events.append(MessageEvent("You seem unaffected."))
                yield events
                return
            if has_property(world, hero, Prop.ANTIMAGIC):
                events.append(MessageEvent("You aren't affected."))
                events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=True))
                yield events
                return
            events.append(SeenResEvent(mask=M_SEEN_MAGR, learn=False))
            # C: done(DIED) -- instant; lethal through apply_damage
            dam = hero.hp
    elif case == ZT_LIGHTNING:
        dam = roll(rng, 6, nd)  # C 4525: as above
        if has_property(world, hero, Prop.SHOCK_RES):
            events.append(MessageEvent("You aren't affected."))
            events.append(SeenResEvent(mask=M_SEEN_ELEC, learn=True))
        else:
            events += exercise(world, A_CON, False, rng)  # C: 4533
            events.append(SeenResEvent(mask=M_SEEN_ELEC, learn=False))
        # C 4536-4537: flush, then the !rn2(3) destroy_items(AD_ELEC,
        # orig_dam) arm.
        yield events
        events = []
        from .destroy import destroy_items

        if not _rn2(rng, 3):
            yield from destroy_items(world, hero, 6, dam, rng)  # AD_ELEC
    elif case == ZT_POISON_GAS:
        # C 4540: poisoned("blast", A_DEX, "poisoned blast", 15)
        events.append(StatusEvent(hero.id, "poison", 15))
    elif case == ZT_ACID:
        if has_property(world, hero, Prop.ACID_RES):
            events.append(MessageEvent("The acid doesn't hurt."))
            events.append(SeenResEvent(mask=M_SEEN_ACID, learn=True))
        else:
            events.append(MessageEvent("The acid burns!"))
            dam = roll(rng, 6, nd)
            events += exercise(world, A_STR, False, rng)  # C: 4550
            events.append(SeenResEvent(mask=M_SEEN_ACID, learn=False))
            if rng.randint(0, 5) == 0:
                # C 4558: `!rn2(6)` -> erode_armor(ERODE_CORRODE) -- the
                # ErodeArmorEvent intent (the driver applies it through
                # the worn choke point, the same stream position as the
                # old inline call)
                events.append(ErodeArmorEvent(target=hero.id, kind=ERODE_CORRODE))
    if dam > 0:
        # C 4600-4601: Half_spell_damage halves wand / spell beams
        # (abstyp < 20); breath takes full damage
        if has_property(world, hero, Prop.HALF_SPDAM) and abstyp < 20:
            dam = (dam + 1) // 2
        events.append(
            DamageEvent(
                target=hero.id,
                amount=dam,
                damage_type=_damage_type_for(abstyp),
                source=_killer_text(
                    flash_str(btype, hero, nohallu=True), caster, btype
                ),
            )
        )
    yield events


def _buzz_hero(
    world: World,
    caster: Monster,
    btype: int,
    spec: ZapSpec,
    rng,
    forcemiss: bool = False,
) -> Generator[List[Event], List[Event], Tuple[bool, bool]]:
    """The hero square of the walk (C: dobuzz 4971-5006), COMPLETE
    (phase C).  An EFFECT-YIELDING PRODUCER (PLAN-ZAP-PURE) that
    RETURNS (hero_hit, reversed): `hero_hit` is C's 4976 roll result
    -- the caller spends the `range -= 2` (C 4977, taken BEFORE the
    reflection check); `reversed` is C's 4987-4988 direction flip --
    the caller flips dx/dy and the beam keeps walking from the hero's
    square.

    - the steed intercept (C 4973-4975, Wave 280) is LIVE: a mounted
      hero's steed takes the hit through the monster path (the `!rn2(3)`
      coin; `mon_reflects` is never ported, so no reflection gate);
    - `zap_hit(uac(hero), 0)` -- the COMPUTED AC (worn.uac, never the
      body `hero.ac`; the PLAN-BREATH §6 trap).  C's roll is
      UNCONDITIONAL on the hero's square (4976: `!forcemiss &&
      zap_hit((int) u.uac, 0)` -- the spell_hit_bonus gate is the
      MONSTER square's only, so the bonus is 0 here by C's own rule);
    - on a hit `range -= 2` (the caller's loop, C 4977) and the
      "The <flash> hits you!" line (C 4978-4979, the port's sentence
      shape); `Prop.REFLECTING` -> "But the <flash> reflects from your
      shield!" (C's ureflects text), `monstseesu(M_SEEN_REFL)`, the
      reversal -- the Blind "For some reason..." arm is a named skip
      (C's `!Blind` guard); else `zhitu` (the flash_str with
      `nohallu=True` -- C's killer-only suppression, 4992-4994);
    - a miss: "The <flash> whizzes by you!" (`!Blind`, C 4997-4998),
      else the lightning tingle (C 4999-5001);
    - the lightning `flashburn(d(nd, 50))` draw (C 5002-5003, taken
      EVEN ON A MISS) and `stop_occupation` (C 5004) stay unconditional
      at the end of the square: the die is rolled at C's call site and
      handed to `zap.flashburn`, which blinds the hero (Wave 222).

    SKIP: zap.c 4984-4985 — needs display — the Blind "For some reason you are not affected." reflection line
    """
    events: List[Event] = []
    hero = world.hero
    # C 4972: nomul(0) -- the beam's hero square cancels the hero's
    # multi-turn action (core.hack.nomul_zero).  C repeats the call at
    # 5005 after stop_occupation; the port does both, as C's stream
    # order has them.
    yield nomul_zero(world)
    # C 4973-4975 (Wave 280): the steed intercept -- a mounted hero's
    # steed takes the hit through `goto buzzmonst` (the monster path:
    # zap_hit(find_mac(steed)) + ZAP_EFFECTS + the _hit_line, range -= 2
    # through the monster).  C's `mon_reflects(u.usteed, (char *) 0)`
    # gate is never ported (no monster reflection), so the intercept is
    # the `!rn2(3)` coin alone; the `hit` answer is True (the beam
    # passes through, C 4977's range -= 2 rides the caller's hit arm).
    steed_id = you(hero).usteed
    if steed_id is not None and not _rn2(rng, 3):
        steed = world.actors.get(steed_id)
        if steed is not None and not steed.is_hero:
            if not forcemiss and zap_hit(find_mac(world, steed), 0, rng):
                yield from ZAP_EFFECTS[spec.effect](world, caster, steed, spec, rng)
                yield [_hit_line(world, caster, steed, btype, rng)]
            else:
                yield [_miss_line(world, btype, steed, rng)]
            # C 5004-5005: stop_occupation + the closing nomul(0) run
            # on every hero square of the beam (the intercept keeps them)
            if world.occupation is not None:
                from .occupation import stop_occupation

                yield stop_occupation(world)
            yield nomul_zero(world)
            return True, False
    hit = not forcemiss and zap_hit(uac(world, hero), 0, rng)
    if hit:
        events.append(MessageEvent(f"The {flash_str(btype, hero, rng)} hits you!"))
        if has_property(world, hero, Prop.REFLECTING):
            events.append(
                MessageEvent(
                    f"But the {flash_str(btype, hero, rng)} reflects from your shield!"
                )
            )
            events.append(SeenResEvent(mask=M_SEEN_REFL, learn=True))
            yield events
            return hit, True
        # C applies zhitu's writes inline before the walk steps on; the
        # driver does the same between the two yields
        yield events
        yield from zhitu(world, btype, spec.power, caster, rng)
        yield [SeenResEvent(mask=M_SEEN_REFL, learn=False)]
    elif not hacklib.is_blind(hero):
        events.append(
            MessageEvent(f"The {flash_str(btype, hero, rng)} whizzes by you!")
        )
        yield events
    elif btype % 10 == ZT_LIGHTNING:
        events.append(MessageEvent("Your arm tingles."))
        yield events
    if btype % 10 == ZT_LIGHTNING:
        # C: flashburn((long) d(nd, 50), TRUE) -- the draw is kept
        # (d(nd, 50), the power dice) and flashburn now blinds
        # (Wave 222); the flashburn home is above, next to
        # mon_spell_hits_spot.
        yield flashburn(world, roll(rng, 50, spec.power if spec.power > 0 else 1))
    # C calls stop_occupation() unconditionally on every hero square
    # of the beam (5004); the port call is a no-op with no task (the
    # events ride the stream when something IS running -- the
    # m_throw 786 pattern)
    if world.occupation is not None:
        from .occupation import stop_occupation  # local import: occupation

        # reads types only; the throw into the primed generator runs
        # at this stream position, as in C

        yield stop_occupation(world)
    # C 5005: the closing nomul(0) of the hero square
    yield nomul_zero(world)
    return hit, False


def dobuzz(
    world: World,
    btype: int,
    nd: int,
    start,
    direction: Optional[Direction],
    spec: ZapSpec,
    rng,
    caster_id: Optional[str] = None,
    forcemiss: bool = False,
) -> Generator[List[Event], List[Event], None]:
    """C: dobuzz (zap.c 4793-5051) part 1 -- the beam walk.

    An EFFECT-YIELDING PRODUCER (PLAN-ZAP-PURE): every square's
    intents (the terrain, the victim's effect, the lines) are yielded
    and the driver (``core.rules.run_effects``) applies them BEFORE
    the walk steps on, so a later square's reads (``monster_at``, the
    tiles, the hero's hp) see the applied world -- C's shape, where
    every effect completes before the walk moves.

    `btype` is the C beam-type integer (the phase-A encoding:
    bz_u_wand / bz_u_spell / bz_m_breath / ...); `nd` is the damage
    dice count (C's `nd`).  `direction` is None for the vertical bolt
    (C: dx == dy == 0 -> range = 1, 4838-4839).  The walk:

    - range = rn1(7, 7) -- ONE draw -- unless spec.range overrides it
      (the port's fixture hook; C has no override);
    - per square: off-map or STONE -> C jumps to `make_bounce`
      (4848-4849); every other square runs `zap_over_floor` FIRST
      (4871-4876 -- the port calls it for EVERY type: the port's
      dobuzz has no fireball, and the poison-gas deferral exists only
      for the cloud the port does not leave, §5.5) and the walk
      applies its rangemod (`range += ...`); C's post-terrain
      `m_at` re-read (4875, the melt-ice drown) is moot -- no ported
      terrain effect moves a monster;
    - a monster on the square -- NOT the hero's own square (C 4851's
      `m_at` never returns the hero; the port's `monster_at` does
      scan the actor map, so the skip is explicit) --: `zap_hit(find_mac(mon),
      spell_bonus)` (unless forcemiss), the registry dispatch, then
      `range -= 2` and the walk CONTINUES THROUGH the monster (C 4965);
    - a miss: the "misses" line (C 4966-4970);
    - the hero's square: `_buzz_hero` (C 4971-5006, complete since
      phase C -- the to-hit against `worn.uac`, the hit/miss lines,
      the `Prop.REFLECTING` reversal which flips dx/dy and the walk
      continues, `zhitu`, the occupation interrupt and the lightning
      flashburn draw);
    - the end-of-square bounce check (C 5012-5037): `!ZAP_POS(typ)`
      (the port: typ < POOL -- walls, trees, anything the top's STONE
      test missed) OR a closed door with range still >= 0 (the
      gas-deferral case; the port never defers, so the clause is
      dead-but-kept) -> `make_bounce`: the 10/20/75 `bchance`, the
      "The <flash> bounces!" line behind `--range > 0 && cansee(lsx,
      lsy)` (C's extra range decrement happens EVEN when the line is
      suppressed), and `bounce_dir`'s new direction.  The air-level
      "vanishes into the aether" arm (5022-5027) and the fireball
      arms are named skips.
    - the gas-cloud trail (5007-5010) and the fireball explode
      (5040-5041) are named skips (PLAN-BREATH §5.5 / §5.7).

    The effect functions are producers (decision 5): this YIELDS
    intents; the caller drives with ``run_effects`` (the entry points
    ``zap`` / ``use_wand`` / ``cast_spell`` / ``breamm`` do).

    SKIP: zap.c 4835-4836 — needs display — the ``if (type < 0) newsym(u.ux, u.uy)`` refresh
    SKIP: zap.c 4852-4862 — needs display — the ``cansee`` reveal / ``tmp_at`` beam animation of the square
    SKIP: zap.c 4866-4871 — needs gas-clouds — the ``gas_hit`` / ``fireball`` deferral of ``zap_over_floor`` (the port calls it for every type)
    SKIP: zap.c 4882 — needs strategy — the ``mon->mstrategy &= ~STRAT_WAITMASK`` of the struck monster
    SKIP: zap.c 4901-4915 — needs riders — the ``is_rider`` disintegration-reintegrates arm
    SKIP: zap.c 4916-4925 — needs riders — the ``PM_DEATH`` absorbs-the-deadly-ray arm
    SKIP: zap.c 4959-4960 — needs grab — ``slept_monst(mon)`` (the sleeping grabber's grip relaxes)
    SKIP: zap.c 4961-4962 — needs wake — the ``wakeup(mon, type >= 0)`` after a non-lethal non-sleep hit
    SKIP: zap.c 5007-5010 — needs gas-clouds — the gas-cloud trail (the deferred ``zap_over_floor`` call for a poison-gas hit)
    """
    caster = world.actors[caster_id if caster_id is not None else "player"]
    # C 4816-4834: the swallowed head -- the hero's OWN zap (btype >= 0;
    # a monster's breath, type < 0, never reaches the engulfer -- C's
    # `if (type < 0) return`) hits u.ustuck through the ZAP_EFFECTS
    # registry, then the "rips into" line over mon_nam + exclam, the
    # MAGIC_COOKIE no-suit death (the Wave-255 killed-engulfer pattern:
    # the head scans the yielded events for the lethal DamageEvent) and
    # C's `killed()` tail (the port's death rides apply_damage's path,
    # so a dead engulfer needs no extra call).
    if you(world.hero).uswallow:
        if btype < 0:
            return
        ustuck_id = you(world.hero).ustuck
        ustuck = world.actors.get(ustuck_id) if ustuck_id is not None else None
        if ustuck is None:
            # C 4822-4823: zhitm returned no monster -- the swallow
            # state clears
            you(world.hero).uswallow = False
            return
        # C 4825-4826: "%s rips into %s%s" over The(flash_str) +
        # mon_nam(ustuck) + exclam(tmp); the port's zhitm arm yields no
        # force value, so the exclam reads C's hit form ("!").  The
        # effect's batch yields FIRST (C's zhitm runs before the
        # pline), then the line.
        from .steed import _mon_nam  # local import: cycle breaker

        yield from ZAP_EFFECTS[spec.effect](world, caster, ustuck, spec, rng)
        fltxt = the(flash_str(btype, world.hero, rng))
        yield [MessageEvent(f"{fltxt} rips into {_mon_nam(ustuck)}!")]
        # C 4828-4831: the MAGIC_COOKIE no-suit death (the port's
        # _zap_disintegrate arm yields its lethal DamageEvent -- the
        # driver applies it) and C's `killed()` tail (the port's death
        # rides apply_damage's death path -- no extra call).
    # fltyp / damgtype (C 4802: zaptype(type), fltyp % 10) are phase C's
    # (zhitu reads them); the hero square's lightning arm reads the
    # flash_str / % 10 of btype directly
    # C: spell_type = is_hero_spell(type) ? SPE_MAGIC_MISSILE +
    # damgtype : 0 (zap.c 4814), damgtype = zaptype(type) % 10 =
    # btype % 10 for a hero spell.  The five RAY spellbook rows are
    # contiguous from SPE_MAGIC_MISSILE (objects.h 1296-1307:
    # "magic missile ... finger of death must be in this order; see
    # buzz()"), so SPE_MAGIC_MISSILE + digit IS the spell's otyp.
    spell_type = (
        int(ObjType.SPE_MAGIC_MISSILE) + (btype % 10) if is_hero_spell(btype) else 0
    )

    if direction is None:
        # C: called with dx = dy = 0 for vertical bolts -- range 1
        range_ = 1
        dx = dy = 0
    else:
        range_ = spec.range if spec.range > 0 else 0
        if range_ == 0:
            # C: range = rn1(7, 7) -- rn1(x, y) is rn2(x) + y
            range_ = BEAM_RANGE_BASE + rng.randint(1, BEAM_RANGE_RND)
        dx, dy = direction.delta

    sx, sy = start
    lsx, lsy = start  # C: lsx/lsy -- the square BEFORE the current one
    while range_ > 0:
        range_ -= 1
        lsx, lsy = sx, sy
        sx += dx
        sy += dy
        pos = (sx, sy)
        on_map = world.map.in_bounds(pos)
        stone = on_map and world.map.tile_at(pos).typ == TerrainType.STONE
        if not on_map or stone:
            # C 4848-4849: !isok(sx, sy) || typ == STONE -> make_bounce
            # (the square body is skipped entirely -- no monster or
            # hero check, no floor effects)
            make_bounce = True
        else:
            make_bounce = False
            # C 4871-4876: the terrain FIRST, and the walk applies the
            # rangemod (-1000 is how a closed door stops a beam).  The
            # driver applies the square's terrain intents BEFORE the
            # generator resumes, so the door read below (C's order: the
            # revealed door IS the closed door, 5415-5416) and the
            # monster re-read see the applied tile.
            rangemod = yield from zap_over_floor(world, pos, btype, rng)
            range_ += rangemod
            mon = world.monster_at(pos)
            if mon is not None and mon.id == world.hero.id:
                # C: m_at() never reports the hero on the caster's own
                # square (4851 -> u_at()); without the skip the beam
                # would zap_hit its own caster and range -= 2 before
                # ever reaching the hero
                mon = None
            if mon is not None:
                # SKIP: muse.c 1817 — needs muse — forcemiss is muse.c's monster-wand-flavour skip (no call site sets it yet)
                # (the forcemiss gate is C's `!forcemiss`, 4886;
                # forcemiss is muse.c's monster-wand-flavour skip -- no
                # call site sets it yet)
                spell_bonus = (
                    spell_hit_bonus(world, caster, spell_type) if spell_type else 0
                )
                if not forcemiss and zap_hit(find_mac(world, mon), spell_bonus, rng):
                    yield from ZAP_EFFECTS[spec.effect](world, caster, mon, spec, rng)
                    yield [_hit_line(world, caster, mon, btype, rng)]
                    range_ -= 2  # C 4965: THROUGH the monster
                else:
                    yield [_miss_line(world, btype, mon, rng)]
            elif world.hero.pos == pos:
                hero_hit, reversed_dir = yield from _buzz_hero(
                    world, caster, btype, spec, rng, forcemiss
                )
                if hero_hit:
                    range_ -= 2  # C 4977: THROUGH the hero
                if reversed_dir:
                    # C 4987-4988: the beam keeps walking from the
                    # hero's square in the new direction
                    dx, dy = -dx, -dy
            # C 5012-5013: !ZAP_POS(typ) (the port: typ < POOL) or a
            # closed door with range still >= 0 (the gas-deferral case;
            # dead in the port, kept for the shape)
            tile = world.map.tile_at(pos)
            if tile.typ < TerrainType.POOL or (closed_door(world, pos) and range_ >= 0):
                make_bounce = True
        if make_bounce:
            # SKIP: zap.c 5022-5027 — needs air-levels — the air-level arm of make_bounce
            # SKIP: zap.c 5028-5031 — needs zap-explode — the fireball-breaks arm of make_bounce
            # C 5016-5036: make_bounce -- the 10/20/75 chances, the
            # "bounces!" line behind C's extra --range, bounce_dir.
            # The air-level arm (5022-5027) and the fireball arms
            # (5028-5031) are named skips.
            bchance = (
                10
                if (not on_map or stone)
                else (
                    20
                    if (
                        world.map.flags.in_mines and is_wall(world.map.tile_at(pos).typ)
                    )
                    else 75
                )
            )
            range_ -= 1  # C 5020: the --range happens EVEN when the
            # line is suppressed (the draw-order discipline)
            if (
                range_ > 0
                and world.map.in_bounds((lsx, lsy))
                and can_see(world, (lsx, lsy))
            ):
                yield [
                    MessageEvent(f"The {flash_str(btype, world.hero, rng)} bounces!")
                ]
            dx, dy = bounce_dir(world, sx, sy, dx, dy, bchance, rng)


def zap(
    world: World, caster_id: str, direction: Direction, spec: ZapSpec, rng
) -> List[Event]:
    """The wrapper (PLAN-BREATH decision 1): fold the spec into C's
    beam type (bz_u_wand / bz_u_spell by the effect) and DRIVE
    `dobuzz` with ``run_effects`` (PLAN-ZAP-PURE: the walk is an
    effect-yielding producer; the entry point returns the applied
    stream).  C's own entry is weffects(); the port keeps `zap()`'s
    name so the existing callers do not move.  `spec.range` > 0 is the
    port's fixture override of the `rn1(7, 7)` roll (C has no such
    hook)."""
    # The non-damage effects (polymorph, cancellation, ...) have no
    # ZT digit in C (8 and 9 are unassigned, zap.c 53) -- digit 8
    # falls to `default` in every switch.  A cast (spec.spell_otyp)
    # folds into BZ_U_SPELL (10..19), a wand into BZ_U_WAND (0..9).
    digit = _ZT_DIGIT.get(spec.effect, 8)
    btype = bz_u_spell(digit) if spec.spell_otyp else bz_u_wand(digit)
    _value, events = run_effects(
        world,
        dobuzz(
            world,
            btype,
            spec.power,
            world.actors[caster_id].pos,
            direction,
            spec,
            rng,
            caster_id,
        ),
        rng,
    )
    return events


# ------------------------------------------------------------
# The H1a dispatch ends (PLAN-ITEMS phase H wave H1a): the
# zapnodir / backfire / zappable / learnwand / zapsetup /
# zapwrapup / do_enlightenment_effect / skiprange / exclam /
# hit / miss / maybe_explode_trap / resist / ubuzz / buzz /
# ubreatheu / boxlock_invent family.  All C spans verified
# against NetHack/src/zap.c this session (see the docstrings).
# ------------------------------------------------------------

# C: hack.h 1427-1428 -- the wand constants.
WAND_BACKFIRE_CHANCE = 100
WAND_WREST_CHANCE = 121


def zappable(world: World, item: Item, rng) -> Tuple[bool, List[Event]]:
    """C: zappable (zap.c 2527-2536) -- spend one charge on `item`.

    Returns ``(ok, events)``: ``spe < 0`` or an empty wand that fails
    the ``rn2(WAND_WREST_CHANCE)`` wrest fails (ok False, no charge
    spent); a successful wrest from an empty wand answers "You wrest
    one last charge from the worn-out wand." and decrements ``spe``;
    a positive-charge wand decrements ``spe`` and returns True.  The
    ``world`` parameter is the choke point's (C's ``You()`` line is a
    plain event in the port)."""
    if item.spe < 0 or (item.spe == 0 and _rn2(rng, WAND_WREST_CHANCE)):
        return False, []
    events: List[Event] = []
    if item.spe == 0:
        # C 2533: the wrest succeeded (the rn2 draw above returned 0)
        events.append(MessageEvent("You wrest one last charge from the worn-out wand."))
    item.spe -= 1
    return True, events


def learnwand(world: World, item: Item) -> None:
    """C: learnwand (zap.c 122-151) -- discover a zapped wand.

    Spellbooks (``oclass == SPBOOK``) are suppressed (C 133: casting
    a spell must not re-discover its forgotten book).  An already
    discovered type marks the item seen through ``observe_object``;
    an undiscovered one is observed when the hero is not blind and
    discovered through ``discover_object`` when the item itself is
    known (``dknown``).  The port's ``ObjTables`` on the World is
    the ``objects[]`` table C indexes: ``name_known`` is
    ``oc_name_known``, ``discover_object(mark_as_known=True,
    mark_as_encountered=True)`` is ``makeknown(otyp)`` (hack.h 1547;
    ``credit_hero`` stays False -- the WIS exercise rides weffects'
    disclosure arm here, not makeknown)."""
    if item.otyp and item.oclass == int(ObjClass.SPBOOK):
        return
    if not item.otyp:
        return
    state = world.obj_tables
    if item.otyp in state.name_known:
        from .o_init import observe_object

        observe_object(state, item.otyp)
    else:
        from .o_init import discover_object, observe_object

        if not hacklib.is_blind(world.hero):
            observe_object(state, item.otyp)
        if item.dknown:
            # C's makeknown(otyp) is discover_object(otyp, TRUE, TRUE,
            # TRUE) (hack.h 1547): mark_as_known AND mark_as_encountered.
            # credit_hero stays False BY DESIGN -- the port's learnwand
            # routes the WIS exercise through weffects' disclosure arm;
            # C's exercise-inside-makeknown would double-tick here.
            discover_object(state, item.otyp, True, True)


def _otyp_name(item: Item) -> Optional[str]:
    """The fine ``ObjType`` NAME of ``item.otyp`` (C keys the wand /
    spell switches off ``obj->otyp``), or None when the item carries no
    fine type or the value is not a table member.  The single home of
    the try/except conversion -- zapnodir / zap_steed / the
    cancellation key all read through it."""
    if not item.otyp:
        return None
    try:
        return ObjType(item.otyp).name
    except ValueError:
        return None


def _zapnodir_known(world: World, item: Item) -> bool:
    """C: zapnodir's ``known`` flag (2555) -- whether the effect was
    observable enough to discover the wand."""
    return bool(item.dknown) and not hacklib.is_blind(world.hero)


def zapnodir(world: World, item: Item, rng) -> List[Event]:
    """C: zapnodir (zap.c 2552-2616) -- zaps a NODIR wand / spell.

    The port keys the arms off the fine ``Item.otyp`` (``ObjType``
    WAN_*/SPE_* names, as C keys off ``obj->otyp``); the port's
    ``WandType`` has no LIGHT / STASIS / CREATE_MONSTER / WISHING /
    ENLIGHTENMENT members, so the otyp is the dispatch key.  The
    otyp only matters for the disclosure half too
    (``learnwand`` / ``more_experienced``).

    - LIGHT (WAN_LIGHT / SPE_LIGHT): ``litroom`` + ``lightdamage``
      (the gremlin-only damage arm, H1b-1); ``known`` requires
      ``dknown`` and sight.
    - SECRET_DOOR_DETECTION (WAN_SECRET_DOOR_DETECTION /
      SPE_DETECT_UNSEEN): ``detect.findit``; ``known`` is just
      ``dknown`` (findit gives feedback even when blind).
    - STASIS: ``World.stasis_until`` keeps the longest duration
      (``rn1(21, 10)``); no message (C 2576-2578).
    - CREATE_MONSTER: ``makemon.create_critters``; ``known`` when
      a critter appeared visibly.
    - WISHING (WAN_WISHING): C 2590's ``Luck + rn2(5) < 0`` roll --
      bad luck prints the failure line; lucky luck discovers the wand
      (``dknown``) and would prompt ``makewish`` (named skip, H3).
    - ENLIGHTENMENT: ``do_enlightenment_effect``.

    The disclosure tail (2609-2615): when ``known`` and the type
    was not name-known, ``more_experienced(0, 10)`` then
    ``learnwand``."""
    events: List[Event] = []
    known = False
    was_unkn = bool(item.otyp) and item.otyp not in world.obj_tables.name_known
    # C keys the switch off obj->otyp (WAN_*/SPE_*); the port's
    # WandType has no LIGHT / STASIS / CREATE_MONSTER / WISHING /
    # ENLIGHTENMENT members, so the fine otyp is the dispatch key.
    _otyp = _otyp_name(item)
    if _otyp in ("WAN_LIGHT", "SPE_LIGHT"):
        known = _zapnodir_known(world, item)
        from .scrolls import litroom

        events.extend(litroom(world, world.hero, True, item))
        _dmg, _events = lightdamage(world, item, True, 5, rng)
        events.extend(_events)
    elif _otyp in ("WAN_SECRET_DOOR_DETECTION", "SPE_DETECT_UNSEEN"):
        known = bool(item.dknown)
        from .detect import findit

        events.extend(findit(world))
    elif _otyp == "WAN_STASIS":
        until = world.turn + _rn2(rng, 21) + 10
        if until > world.stasis_until:
            world.stasis_until = until
    elif _otyp == "WAN_CREATE_MONSTER":
        from .makemon import create_critters

        if create_critters(world, rng, 1 if _rn2(rng, 23) else _rn2(rng, 7) + 2):
            known = bool(item.dknown)
    elif _otyp == "WAN_WISHING":
        # C 2590-2598: the failure line fires ONLY on the bad-luck roll
        # (Luck + rn2(5) < 0); the lucky arm sets known = !!dknown and
        # asks the player what to wish for.
        if luck(world.hero) + _rn2(rng, 5) < 0:
            events.append(MessageEvent("Unfortunately, nothing happens."))
            known = False
        else:
            known = bool(item.dknown)
            # SKIP: zap.c 2597 -- needs wizard -- the makewish() prompt of the lucky WAN_WISHING arm (phase H3)
    elif _otyp in ("WAN_ENLIGHTENMENT", "SPE_ENLIGHTENMENT"):
        known = bool(item.dknown)
        events.extend(do_enlightenment_effect(world, rng))
    if known:
        if was_unkn:
            from .experience import more_experienced

            more_experienced(world, 0, 10)
        learnwand(world, item)
    return events


def zapsetup(world: World) -> None:
    """C: zapsetup (zap.c 3428-3432) -- reset ``go.obj_zapped``."""
    world.obj_zapped = False


def zapwrapup(world: World) -> List[Event]:
    """C: zapwrapup (zap.c 3434-3441) -- announce a polying
    ``obj_zapped`` and clear the flag."""
    if world.obj_zapped:
        world.obj_zapped = False
        return [MessageEvent("You feel shuddering vibrations.")]
    world.obj_zapped = False
    return []


def do_enlightenment_effect(world: World, rng) -> List[Event]:
    """C: do_enlightenment_effect (zap.c 2538-2546) -- the wand of
    enlightenment: the self-knowledge line, the enlightenment
    display (named skip -- no enlightenment state), the "feeling
    subsides" line and the ``exercise(A_WIS, TRUE)`` tick."""
    events: List[Event] = [
        MessageEvent("You feel self-knowledgeable..."),
        MessageEvent("The feeling subsides."),
    ]
    # SKIP: zap.c 2542-2543 -- needs display -- the enlightenment display (enlightenment(MAGICENLIGHTENMENT, ENL_GAMEINPROGRESS); no enlightenment state)
    events.extend(exercise(world, A_WIS, True, rng))
    return events


def backfire(world: World, caster_id: str, item: Item, rng) -> List[Event]:
    """C: backfire (zap.c 2618-2628) -- a cursed wand explodes in
    the hero's face: ``d(spe + 2, 6)`` damage, halved for physical
    damage (no ``Half_physical_damage`` flag in the port -- C's
    macro is the identity for the port's damage model, the
    ``zhitu`` HALF_SPDAM precedent), the wand is consumed
    (``useupall``) and the hero exercises STR downward (C 2663).
    Damage rides a ``DamageEvent`` (the PLAN-ZAP-PURE choke point);
    the caller drives with ``process_events``."""
    from .invent import useupall

    events: List[Event] = [MessageEvent(f"The {item.name} suddenly explodes!")]
    dmg = _dice(rng, item.spe + 2, 6)
    events.append(
        DamageEvent(
            target=caster_id,
            amount=dmg,
            damage_type=DamageType.MELEE,
            source="exploding wand",
        )
    )
    useupall(world, caster_id, item)
    events.extend(exercise(world, A_STR, False, rng))
    return events


def lightdamage(
    world: World, item: Item, ordinary: bool, amt: int, rng
) -> Tuple[int, List[Event]]:
    """C: lightdamage (zap.c 3039-3070) -- light damages the hero in
    gremlin form.

    Only a gremlin-form hero (``hero.mdata.pmidx == PM_GREMLIN``,
    C's ``gy.youmonst.data == &mons[PM_GREMLIN]``) takes it; the
    reduction ladder (``rnd(dmg)``, then ``10 + rnd(dmg - 10)`` above
    10, capped at 20) is the draw budget -- one ``_rnd`` when
    ``amt > 0``, a second only when the first draw exceeds 10.
    The ``"Ow, that light hurts"`` line takes ``!`` when
    ``dmg > 2 or u.mh <= 5`` (C 3056).  ``losehp(Maybe_Half_Phys(dmg))``
    rides ``rules.apply_damage`` with the HALF_PHDAM halving (C's
    Maybe_Half_Phys gate; the damage type is plain physical -- light
    has no DamageType row), and the kill reason is the composed
    ``"<zapped|blasted> <himself|herself> with <how>"`` line (the
    NO_KILLER_PREFIX form: the reason rides the source, not a
    "killed by" prefix).

    Returns ``(dmg, events)``: C's return value is the (possibly
    reduced) damage, which ``zapyourself`` (H1b-2) reads for its own
    bookkeeping.  The damage is applied DIRECTLY through
    ``rules.apply_damage`` (not as a ``DamageEvent`` intent) -- it
    matches C's inline ``losehp`` and ``zapnodir`` is not a generator;
    H1b-2's ``zapyourself`` must keep the same choice (the recorded
    house divergence from the producer convention).  The rehumanize tail (3066) stays a named skip --
    a fatal light hit on an Unchanging gremlin rehumanizes in C;
    the port's death path does not."""
    from .mondata_data import PM_GREMLIN

    hero = world.hero
    dmg = amt
    events: List[Event] = []
    if dmg and hero.mdata is not None and hero.mdata.pmidx == PM_GREMLIN:
        dmg = _rnd(rng, dmg)
        if dmg > 10:
            dmg = 10 + _rnd(rng, dmg - 10)
        if dmg > 20:
            dmg = 20
        events.append(
            MessageEvent(
                f"Ow, that light hurts{'!' if dmg > 2 or hero.hp <= 5 else '.'}"
            )
        )
        from .objects import ObjClass

        if item.oclass in (int(ObjClass.SCROLL), int(ObjClass.SPBOOK)):
            ordinary = False  # C 3059: blasted rather than zapped
        if item.oclass == int(ObjClass.SPBOOK):
            how = "spell of light"
        else:
            # C 3062-3063: ansimpleoname(obj) / bare_artifactname(obj)
            # -- the port has no artifact names (Item.oartifact is
            # always 0), so the plain name rides for both arms.
            how = item.name
        # C 3065: uhim() -- the hero's PERSONAL gender (flags.female,
        # you.h 315), not the species row's is_female.
        pronoun = "herself" if hero.female else "himself"
        reason = f"{'zapped' if ordinary else 'blasted'} {pronoun} with {how}"
        from .rules import apply_damage

        # C 3067: losehp(Maybe_Half_Phys(dmg)) -- hack.h 1252: the halve
        # ROUNDS UP on odd damage ((dmg + 1) / 2); dmg >= 1 inside the
        # gate, so no floor clamp is needed.
        events += apply_damage(
            world,
            hero.id,
            (dmg + 1) // 2 if has_property(world, hero, Prop.HALF_PHDAM) else dmg,
            DamageType.MELEE,
            reason,
            message=False,
            rng=rng,
        )
        # SKIP: zap.c 3066-3067 -- needs rehumanize -- the Unchanging-gremlin rehumanize tail of a fatal light hit (the port's death path does not rehumanize)
    return dmg, events


def skiprange(range_: int, rng) -> Tuple[int, int]:
    """C: skiprange (zap.c 3592-3602) -- the (skipstart, skipend)
    window the explode walk skips over: ``skipstart = range -
    rnd(range/4)`` when ``range/4 > 0``, ``skipend = skipstart -
    (skipstart/4) * rnd(3)`` (clamped below skipstart)."""
    tr = range_ // 4
    tmp = range_ - (_rnd(rng, tr) if tr > 0 else 0)
    skipend = tmp - ((tmp // 4) * _rnd(rng, 3))
    if skipend >= tmp:
        skipend = tmp - 1
    return tmp, skipend


def exclam(force: int) -> str:
    """C: exclam (zap.c 3560-3567) -- the hit punctuation: ``?``
    for negative force, ``.`` for force <= 4, ``!`` above."""
    if force < 0:
        return "?"
    if force <= 4:
        return "."
    return "!"


def hit_line(str_name: str, target_name: str, force: str, verbose: bool = True) -> str:
    """C: hit (zap.c 3569-3582) -- the hit line's sentence shape:
    ``The <str> hit(s) <name>.`` / ``... it.``.  The port's
    ``_hit_line`` / ``_miss_line`` renderers keep their own
    beam-specific shapes; this is the missile / wand flavour for
    H1b's ``bhito`` arms -- H1b-2's ``bhito`` MUST use these
    C-shaped renderers (C's ``miss()`` ends with "."; the beam
    ``_miss_line``'s "!" is the recorded divergence, not the shape
    ``bhito`` wants).  Folding the two renderer pairs is a later
    named row."""
    if verbose:
        return f"The {str_name} hits the {target_name}{force}"
    return f"The {str_name} hits it{force}"


def miss_line(str_name: str, target_name: str, verbose: bool = True) -> str:
    """C: miss (zap.c 3584-3590) -- the miss line: ``The <str>
    miss(es) <name>.`` / ``... it.``."""
    if verbose:
        return f"The {str_name} misses the {target_name}."
    return f"The {str_name} misses it."


def maybe_explode_trap(
    world: World, trap: Optional[Trap], item: Item, rng
) -> Tuple[List[Event], bool]:
    """C: maybe_explode_trap (zap.c 3607-3637) -- a cancellation
    beam hitting a trap.  Returns ``(events, learn_it)``.

    Undestroyable traps flash and reveal themselves (``seen``) --
    but ONLY when the hero can see the square (C 3620's ``cansee``);
    magical traps explode through ``scrolls.explode_generic``
    (driven here with ``run_effects``, damage ``20 + d(3, 6)``) and
    are deleted regardless of sight, while their ``learn_it`` is
    gated on ``cansee`` too (C 3626 / 3633-3634).  Other traps /
    non-cancellation sources do nothing.  The ``shieldeff`` / ``newsym`` display halves are
    named skips; the state writes are live."""
    from .dig import deltrap, is_magical_trap, undestroyable_trap

    if trap is None:
        return [], False
    # C 3615 keys off the fine otyp (WAN_CANCELLATION / SPE_CANCELLATION),
    # like zapnodir -- not the coarse WandType / SpellType.
    if _otyp_name(item) not in ("WAN_CANCELLATION", "SPE_CANCELLATION"):
        return [], False
    # C 3620 / 3626: BOTH the reveal and the learn flag are gated on
    # cansee(x, y); the explosion and the deltrap are NOT.
    seeit = can_see(world, trap.pos)
    if undestroyable_trap(trap.trap_type):
        if seeit:
            trap.seen = True
            # SKIP: zap.c 3619-3622 -- needs display -- the shieldeff flash + newsym refresh of the undestroyable trap
        return [], seeit
    if is_magical_trap(trap.trap_type):
        dam = 20 + _dice(rng, 3, 6)
        from .scrolls import explode_generic

        _value, events = run_effects(
            world,
            explode_generic(
                world,
                trap.pos,
                dam,
                "explosion",
                "trap explosion",
                DamageType.CANCELLATION,
                rng,
            ),
            rng,
        )
        deltrap(world, trap)
        return events, seeit
    return [], False


def resist(
    world: World,
    mon: Monster,
    oclass: ObjClass,
    damage: int,
    tell: bool = False,
    rng=None,
) -> Tuple[bool, List[Event]]:
    """C: resist (zap.c 6113-6172) -- the magic-resistance lottery.

    ``oclass`` is the source class (C's ``char oclass`` -- the class
    number), keyed here by the ``ObjClass`` enum: ``WAND`` (alev 12),
    ``TOOL`` (10), ``WEAPON`` (10), ``SCROLL`` (9), ``POTION`` (6),
    ``RING`` (5); anything else (spells) uses the hero's level
    (``world.hero_ulevel``).  ``dlev`` is the monster's level,
    clamped 1..50 (a fake-player monster with level < 1 uses the
    hero's level).  ``rn2(100 + alev - dlev) < mr`` resists; a
    resisted hit halves the damage (``(damage + 1) // 2``) and,
    with ``tell``, flashes (named skip -- display).

    The damage rides a ``DamageEvent`` typed ``DamageType.MELEE`` --
    C's ``resist()`` subtracts ``mhp`` DIRECTLY (6162-6163), with no
    second resistance test, and the port's choke point
    (``rules.apply_damage``) re-tests ``resists()`` on every event;
    ``MAGIC_MISSILE`` would let a magic-resistant monster resist
    TWICE (the lottery here, then the choke point).  ``MELEE`` is the
    port's "resisted by nobody" type (types.py), so the lottery result
    is the only resistance applied; the magic flavour rides the
    ``source`` string.  The caller drives with ``process_events``.  A
    monster with no ``mdata`` row has no ``mr`` and never resists (the
    flat-stat demo pattern)."""
    if mon.mdata is None:
        return False, (
            [
                DamageEvent(
                    target=mon.id,
                    amount=damage,
                    damage_type=DamageType.MELEE,
                    source="resist (magic)",
                )
            ]
            if damage
            else []
        )
    # C 6121-6122: fake players always pass the Conflict ring test
    from .mondata import is_mplayer

    oclass = ObjClass(oclass)
    if oclass is ObjClass.RING and not damage and not tell and is_mplayer(mon.mdata):
        return True, []
    alev = {
        ObjClass.WAND: 12,
        ObjClass.TOOL: 10,
        ObjClass.WEAPON: 10,
        ObjClass.SCROLL: 9,
        ObjClass.POTION: 6,
        ObjClass.RING: 5,
    }.get(oclass, world.hero_ulevel)
    dlev = mon.m_lev
    if dlev > 50:
        dlev = 50
    elif dlev < 1:
        dlev = world.hero_ulevel if is_mplayer(mon.mdata) else 1
    resisted = _rn2(rng, 100 + alev - dlev) < mon.mdata.mr
    if resisted:
        # SKIP: zap.c 6158 -- needs display -- the shieldeff_mon flash (tell)
        damage = (damage + 1) // 2
    events: List[Event] = []
    if damage:
        events.append(
            DamageEvent(
                target=mon.id,
                amount=damage,
                damage_type=DamageType.MELEE,
                source="resist (magic)",
            )
        )
    return resisted, events


def ubuzz(
    world: World,
    caster_id: str,
    btype: int,
    nd: int,
    direction: Optional[Direction],
    spec: ZapSpec,
    rng,
) -> List[Event]:
    """C: ubuzz (zap.c 4772-4776) -- the hero's zap of a wand /
    spell / breath at his own square: ``dobuzz`` from the hero's
    position, driven with ``run_effects``."""
    _value, events = run_effects(
        world,
        dobuzz(
            world,
            btype,
            nd,
            world.actors[caster_id].pos,
            direction,
            spec,
            rng,
            caster_id,
        ),
        rng,
    )
    return events


def buzz(
    world: World,
    caster_id: str,
    btype: int,
    nd: int,
    start,
    direction: Optional[Direction],
    spec: ZapSpec,
    rng,
) -> List[Event]:
    """C: buzz (zap.c 4778-4782) -- the same walk from an arbitrary
    start square (the priest's divine lightning / the Plane of Air
    thunderstorm callers stay named skips)."""
    _value, events = run_effects(
        world,
        dobuzz(world, btype, nd, start, direction, spec, rng, caster_id),
        rng,
    )
    return events


def ubreatheu(world: World, adtyp: int, damn: int, rng) -> List[Event]:
    """C: ubreatheu (zap.c 3030-3036) -- a polymorph'd hero
    breathing against himself: ``dtyp = 20 + adtyp - 1`` and
    ``zhitu`` over the hero's square (the ``flash_str`` line)."""
    dtyp = 20 + adtyp - 1
    _value, events = run_effects(
        world,
        zhitu(world, dtyp, damn, world.actors.get("player"), rng),
        rng,
    )
    return events


def boxlock_invent(world: World, item: Item) -> None:
    """C: boxlock_invent (zap.c 2699-2716) -- lock or unlock every
    carried box.  The port has no ``boxlock`` mechanics (the
    ``lock.py`` pick path is door / floor-box only), so this is a
    named-skip stub that identifies the carried boxes and does
    nothing to them yet; the inventory refresh is a display arm.
    # SKIP: zap.c 2709-2712 -- needs boxlock -- the boxlock(otmp, obj) walk over carried Is_box items (no boxlock mechanics in lock.py)
    """
    return None


# ------------------------------------------------------------
# The H1b-1 beam ends (PLAN-ITEMS phase H wave H1b-1): the
# self-contained ends -- release_hold / zap_steed / boomhit.
# (lightdamage lives with the H1a dispatch ends above.)
# ------------------------------------------------------------


def _mon_nam(mon: Monster) -> str:
    """C: mon_nam(m) -- "the <name>" (the mthrowu / throw shape)."""
    return f"the {mon.name}"


def release_hold(world: World, rng) -> List[Event]:
    """C: release_hold (zap.c 577-609) -- free the hero from a
    holder / swallower.

    Three arms, in C's order:

    - swallowed (``you.uswallow``): if the swallower ``digests``,
      the mouth line (``%s opens its mouth!`` -- blind: "You feel a
      sudden rush of air!"), then ``expels`` (mhitu.c) releases the
      hero; expels is a generator, driven here through
      ``run_effects``.
    - the hero's own form ``sticks`` (C 593): ``set_ustuck(None)``
      first (order matters: the flag clears before the message),
      then "You release <mon>."
    - held but not swallowed: ``unstuck``, then "You are released
      from <name>'s grasp." (hands) or "by <name>." (``nohands``).

    ``u.ustuck is None`` is C's ``impossible`` -- the port answers
    with a named skip and no events (no such caller exists yet).

    Recorded divergence: the local ``_mon_nam`` ("the <name>") is not
    C's ``mon_nam`` -> ``x_monnam(ARTICLE_THE)`` shape (a wild monster
    answers "it" there, and C's mouth line uses ``Monnam`` -- the
    capitalised form).  ``release_hold`` has no callers yet; reconcile
    when the first caller (H1b-2 ``zapyourself``) lands.
    """
    from .mondata import digests, nohands, sticks

    hero = world.hero
    holder_id = you(hero).ustuck
    if holder_id is None:
        # SKIP: zap.c 582-583 -- needs display -- the impossible("release_hold when not held?") debug line (no caller passes a released hero)
        return []
    holder = world.actors[holder_id]
    events: List[Event] = []
    if you(hero).uswallow:
        if holder.mdata is not None and digests(holder.mdata):
            if hacklib.is_blind(hero):
                events.append(MessageEvent("You feel a sudden rush of air!"))
            else:
                events.append(MessageEvent(f"{_mon_nam(holder)} opens its mouth!"))
        from .mhitu import expels

        _value, expelled = run_effects(world, expels(world, holder, rng), rng)
        events.extend(expelled)
    elif hero.mdata is not None and sticks(hero.mdata):
        from .steed import set_ustuck

        set_ustuck(world, None)
        events.append(MessageEvent(f"You release {_mon_nam(holder)}."))
    else:
        from .steed import unstuck

        unstuck(world, holder, rng)
        if holder.mdata is not None and not nohands(holder.mdata):
            relbuf = f"from {_mon_nam(holder)}'s grasp"
        else:
            relbuf = f"by {_mon_nam(holder)}"
        events.append(MessageEvent(f"You are released {relbuf}."))
    return events


def zap_steed(world: World, item: Item, rng) -> Tuple[bool, List[Event]]:
    """C: zap_steed (zap.c 3100-3155) -- a wand / spell aimed at the
    hero's steed.

    Only the two arms that do not need ``bhitm`` are live:

    - WAN_TELEPORTATION / SPE_TELEPORT_AWAY: ``tele()`` (the hero
      goes with the steed), then ``learnwand`` when the teleport was
      observable (``Teleport_control and not Stunned`` / the old
      square unseen / ``distu >= 16`` -- the port reads
      ``has_property(Prop.TELEPORT_CONTROL)``, ``could_see`` (C's
      ``couldsee``, line of sight ignoring light), and the Chebyshev
      distance from the pre-teleport square).
    - every other allowed wand: the ``bhitm(u.usteed, obj)`` default
      block (cure sickness / make invisible / cancellation /
      polymorph / striking / slow / speed / healing / drain life /
      opening / knock) stays a named skip -- ``bhitm`` is H1b-2.

    WAN_PROBING stays a named skip too: ``probe_monster`` is
    H2's location-probe family (zap.c 611-640).  ``default``
    returns False.  The steed's square is the caller's ``bhitpos``
    (H1b-2's ``zapyourself`` walk); ``steedhit`` is the return."""
    hero = world.hero
    steed_id = you(hero).usteed
    if steed_id is None or steed_id not in world.actors:
        return False, []
    _otyp = _otyp_name(item)
    events: List[Event] = []
    if _otyp in ("WAN_TELEPORTATION", "SPE_TELEPORT_AWAY"):
        old_pos = hero.pos
        from .teleport import tele

        events.extend(tele(world, rng))
        from .hacklib import is_stunned

        # C 3123: !couldsee(u.ux0, u.uy0) -- line of sight IGNORING
        # light (vision.h 29), not cansee.
        if (
            (has_property(world, hero, Prop.TELEPORT_CONTROL) and not is_stunned(hero))
            or not could_see(world, old_pos)
            or (max(abs(hero.pos[0] - old_pos[0]), abs(hero.pos[1] - old_pos[1])) >= 16)
        ):
            learnwand(world, item)
        return True, events
    # SKIP: zap.c 3113-3116 -- needs probe-monster -- the WAN_PROBING arm (probe_monster / probe_objchain, H2's location probes)
    # SKIP: zap.c 3130-3148 -- needs bhitm -- the bhitm(u.usteed, obj) default block (cure sickness / make invisible / cancellation / polymorph / striking / slow / speed / healing / drain life / opening / knock)
    return False, events


def boomhit(
    world: World, item: Item, dx: int, dy: int, rng
) -> Tuple[Optional[Monster], List[Event]]:
    """C: boomhit (zap.c 4161-4247) -- the boomerang's circular flight.

    ``nhits = max(1, spe + 1)``: the flight walks up to 10 squares in
    a spiral around the hero (counterclockwise for a right-handed
    hero, clockwise for a left-handed one), toggling the flash
    glyph each step, turning left (counterclockwise) or right every
    step except ``ct % 5 == 0`` (ct 0 re-uses the initial delta,
    ct 5 undoes the first one).  The walk stops off-map, on a
    non-``ZAP_POS`` square / closed door (stepping back), on a
    monster (``nhits-- < 0`` returns the monster; otherwise
    ``throwit_mon_hit`` -- a consumed missile breaks the flight),
    or on the hero's own square (the catch / self-hit lottery).

    The self-hit arm (C 4216-4228): ``rn2(20) >= ACURR(A_DEX)`` (or
    ``Fumbling``, a named skip) misses the catch and ``thitu``s
    the hero for ``dmgval(item, &gy.youmonst)`` at ``tlev 10 + spe``;
    a catch answers "You skillfully catch the boomerang." and
    returns the hero.  The monster arm's ``m_respond`` and the
    sink arm's ``Klonk!`` / ``wake_nearto`` are named skips (no
    m_respond / Deaf plumbing in zap.py yet); the sink still stops
    the flight.  The glyph ``tmp_at`` display is a display no-op.

    Returns ``(hit, events)``: C's return is the monster hit (or the
    hero on a catch), ``None`` when the flight ends without one.
    """
    # SKIP: zap.c 4167 -- needs handedness -- the URIGHTY / ULEFTY handedness read (the port has no u.uhandedness field; counterclockwise defaults to True)
    counterclockwise = True
    hero = world.hero
    nhits = max(1, item.spe + 1)
    from .getpos import XDIR, YDIR, xytodir

    i = xytodir(dx, dy)
    pos = hero.pos
    events: List[Event] = []
    for ct in range(10):
        i = (i + 8) % 8  # DIR_CLAMP
        dx = XDIR[i]
        dy = YDIR[i]
        nxt = (pos[0] + dx, pos[1] + dy)
        if not world.map.in_bounds(nxt):
            break
        pos = nxt
        mon = world.monster_at(pos)
        if mon is not None and mon.id != hero.id:
            # SKIP: zap.c 4202 -- needs m-respond -- the m_respond(mtmp) wake of the monster the boomerang passes
            if nhits < 0:
                return mon, events
            nhits -= 1
            from .throw import throwit_mon_hit

            _hit_events, gone = throwit_mon_hit(world, hero, item, mon, rng)
            events.extend(_hit_events)
            if gone:
                break
            continue
        if world.map.tile_at(pos).typ < TerrainType.POOL or closed_door(world, pos):
            break
        if pos == hero.pos:
            # C 4216-4228: the catch / self-hit lottery.  The Fumbling
            # term is a named skip (no Fumbling state in the port).
            # SKIP: zap.c 4217 -- needs fumbling -- the Fumbling term of the catch lottery
            from .rules import current_ability

            if _rn2(rng, 20) >= current_ability(hero, "dex", world):
                from .mthrowu import thitu
                from .weapon import dmgval

                dam = dmgval(item, hero.mdata, rng) if hero.mdata is not None else 0
                # C 4221: thitu(10 + spe, Maybe_Half_Phys(dam), ...)
                # (hack.h 1252 -- the halve rounds up on odd damage).
                if has_property(world, hero, Prop.HALF_PHDAM):
                    dam = (dam + 1) // 2
                events.extend(
                    thitu(
                        world,
                        hero,
                        10 + item.spe,
                        dam,
                        item,
                        rng,
                    )[0]
                )
                # SKIP: zap.c 4223 -- needs multishot -- the endmultishot(TRUE) tail of a self-hit (the port's throw.endmultishot takes (shot, multishot, shooting) -- no live multishot state on the flight)
                break
            events.append(MessageEvent("You skillfully catch the boomerang."))
            return hero, events
        if world.map.tile_at(pos).typ == TerrainType.SINK:
            # SKIP: zap.c 4233-4238 -- needs display -- the Klonk! soundeffect / Deaf gate and the wake_nearto(20) of the sink arm (the flight still stops)
            break
        if ct % 5 != 0:
            i = (i + 7) % 8 if counterclockwise else (i + 1) % 8  # DIR_LEFT / DIR_RIGHT
    return None, events


def zapyourself(
    world: World, item: Item, ordinary: bool, rng
) -> Tuple[int, List[Event]]:
    """C: zapyourself (zap.c 2718-3027) -- the hero zaps himself with
    a wand / spell (the self-targeted beam; C's dozap -> zapyourself).

    A LIST-RETURNING ENTRY POINT, not a beam producer: it calls
    apply_damage / monstseesu / monstunseesu / lightdamage /
    destroy_items / burnarmor / explode_generic directly, exactly C's
    inline losehp / monstunseesu / destroy_items -- the purity gate
    scans only PRODUCERS (PLAN-ZAP-PURE), so this stays outside it,
    like lightdamage / use_wand.  C returns the raw SELF-BEAM damage;
    dozap applies ``losehp(Maybe_Half_Phys(damage))`` (C 2689).  The
    port keeps that split: the self-beam arms (WAN_STRIKING /
    SPE_FORCE_BOLT, WAN_LIGHTNING, WAN_FIRE / FIRE_HORN, WAN_COLD /
    SPE_CONE_OF_COLD / FROST_HORN, WAN_MAGIC_MISSILE /
    SPE_MAGIC_MISSILE) RETURN the raw damage and do NOT apply it; the
    inline arms (the death ray, the fireball explode, the
    destroy_items / flashburn / lightdamage tails, sleep / heal / poly
    / tele / losexp) apply themselves and return 0.

    The dispatch keys off the fine ``Item.otyp`` (C keys off
    ``obj->otyp``) through ``_otyp_name``, like zapnodir / zap_steed.
    The disclosure tail (C 3024-3025): when ``learn_it`` the type is
    discovered through ``learnwand``.

    Recorded divergences (the docstrings of the landed helpers own
    the detail): the death ray's killer text is C's "shot <him|
    herself> with a death ray" (NO_KILLER_PREFIX); the teleport gate
    reads ``dist2(old_pos, hero.pos) >= 16`` -- C's distu is SQUARED
    Euclidean, while the landed zap_steed gate reads Chebyshev >= 16
    (a divergence to reconcile; zapyourself stays C-faithful); the
    fireball explode rides ``explode_generic`` with C's WAND_CLASS /
    EXPL_FIERY stand-in strings ("fireball", killer "a wand"); the
    self_invis_message's See_invisible half rides the potions helper's
    existing scope.

    LANDED (part): zap.c 2826-2829 (H2a) -- the WAN_CANCELLATION / SPE_CANCELLATION arm (cancel_monst, self_cancel).
    SKIP: zap.c 2859-2863 -- needs speed-system -- the WAN_SPEED_MONSTER arm (speed_up, no speed state)
    SKIP: zap.c 2882-2888 -- needs speed-system -- the WAN_SLOW_MONSTER / SPE_SLOW_MONSTER arm (u_slow_down)
    LANDED (part): zap.c 2917-2921 (H2c) -- the WAN_UNDEAD_TURNING / SPE_TURN_UNDEAD arm (unturn_you, core/revive.py).
    SKIP: zap.c 2943-2968 -- needs trap-type -- the WAN_OPENING / SPE_KNOCK + WAN_LOCKING / SPE_WIZARD_LOCK arms (the trap-holding / boxlock machinery)
    SKIP: zap.c 2974-2979 -- needs probe-monster -- the WAN_PROBING arm (probe_objchain, H2's location probes)
    SKIP: zap.c 2980-3017 -- needs petrification -- the SPE_STONE_TO_FLESH arm (fix_petrification + the bhito inventory loop)
    """
    from .mondata import (
        M_SEEN_COLD,
        M_SEEN_ELEC,
        M_SEEN_FIRE,
        M_SEEN_MAGR,
        M_SEEN_SLEEP,
        monstseesu,
        monstunseesu,
    )
    from .monmove import golemeffects
    from .props import hero_invis
    from .worn import burnarmor

    hero = world.hero
    learn_it = False
    damage = 0
    orig_dmg = 0  # for passing to destroy_items()
    _otyp = _otyp_name(item)
    events: List[Event] = []

    if _otyp in ("WAN_STRIKING", "SPE_FORCE_BOLT"):
        learn_it = True
        if has_property(world, hero, Prop.ANTIMAGIC):
            # SKIP: zap.c 2730 -- needs display -- the shieldeff(u.ux, u.uy) glyph of the Antimagic arm
            events.append(MessageEvent("Boing!"))
            monstseesu(world, M_SEEN_MAGR)
        else:
            if ordinary:
                events.append(MessageEvent("You bash yourself!"))
                damage = roll(rng, 12, 2)  # C 2736: d(2, 12)
            else:
                damage = roll(rng, 6, 1 + item.spe)  # C 2738: d(1 + spe, 6)
            events += exercise(world, A_STR, False, rng)
            monstunseesu(world, M_SEEN_MAGR)
    elif _otyp == "WAN_LIGHTNING":
        learn_it = True
        orig_dmg = roll(rng, 6, 12)  # C 2746: d(12, 6)
        if not has_property(world, hero, Prop.SHOCK_RES):
            events.append(MessageEvent("You shock yourself!"))
            damage = orig_dmg
            events += exercise(world, A_CON, False, rng)
            monstunseesu(world, M_SEEN_ELEC)
        else:
            # SKIP: zap.c 2753 -- needs display -- the shieldeff(u.ux, u.uy) glyph of the Shock_resistance arm
            events.append(MessageEvent("You zap yourself, but seem unharmed."))
            monstseesu(world, M_SEEN_ELEC)
            events += golemeffects(world, hero, AD_ELEC, orig_dmg)
        from .destroy import destroy_items

        _value, _events = run_effects(
            world, destroy_items(world, hero, AD_ELEC, orig_dmg, rng), rng
        )
        events += _events
        events += flashburn(world, _rnd(rng, 100))
    elif _otyp == "SPE_FIREBALL":
        events.append(MessageEvent("You explode a fireball on top of yourself!"))
        from .scrolls import explode_generic

        _value, _events = run_effects(
            world,
            explode_generic(
                world,
                hero.pos,
                roll(rng, 6, 6),  # C 2764: d(6, 6)
                "fireball",
                "a wand",
                DamageType.FIRE,
                rng,
            ),
            rng,
        )
        events += _events
    elif _otyp in ("WAN_FIRE", "FIRE_HORN"):
        learn_it = True
        orig_dmg = roll(rng, 6, 12)  # C 2769: d(12, 6)
        if has_property(world, hero, Prop.FIRE_RES):
            # SKIP: zap.c 2771 -- needs display -- the shieldeff(u.ux, u.uy) glyph of the Fire_resistance arm
            events.append(MessageEvent("You feel rather warm."))
            monstseesu(world, M_SEEN_FIRE)
            events += golemeffects(world, hero, AD_FIRE, orig_dmg)
        else:
            events.append(MessageEvent("You've set yourself afire!"))
            damage = orig_dmg
            monstunseesu(world, M_SEEN_FIRE)
        # SKIP: zap.c 2780 -- needs slime -- the burn_away_slime() call of the fire arm (no slimed state)
        _burn_events, _burn_hit = burnarmor(world, hero, rng)
        events += _burn_events
        from .destroy import destroy_items, ignite_items

        _value, _events = run_effects(
            world, destroy_items(world, hero, AD_FIRE, orig_dmg, rng), rng
        )
        events += _events
        events += ignite_items(world, hero, rng)
    elif _otyp in ("WAN_COLD", "SPE_CONE_OF_COLD", "FROST_HORN"):
        learn_it = True
        orig_dmg = roll(rng, 6, 12)  # C 2790: d(12, 6)
        if has_property(world, hero, Prop.COLD_RES):
            # SKIP: zap.c 2792 -- needs display -- the shieldeff(u.ux, u.uy) glyph of the Cold_resistance arm
            events.append(MessageEvent("You feel a little chill."))
            monstseesu(world, M_SEEN_COLD)
            events += golemeffects(world, hero, AD_COLD, orig_dmg)
        else:
            events.append(MessageEvent("You imitate a popsicle!"))
            damage = orig_dmg
            monstunseesu(world, M_SEEN_COLD)
        from .destroy import destroy_items

        _value, _events = run_effects(
            world, destroy_items(world, hero, AD_COLD, orig_dmg, rng), rng
        )
        events += _events
    elif _otyp in ("WAN_MAGIC_MISSILE", "SPE_MAGIC_MISSILE"):
        learn_it = True
        if has_property(world, hero, Prop.ANTIMAGIC):
            # SKIP: zap.c 2808 -- needs display -- the shieldeff(u.ux, u.uy) glyph of the Antimagic arm
            events.append(MessageEvent("The missiles bounce!"))
            monstseesu(world, M_SEEN_MAGR)
        else:
            damage = roll(rng, 6, 4)  # C 2812: d(4, 6)
            events.append(MessageEvent("Idiot!  You've shot yourself!"))
            monstunseesu(world, M_SEEN_MAGR)
    elif _otyp in ("WAN_POLYMORPH", "SPE_POLYMORPH"):
        if not has_property(world, hero, Prop.UNCHANGING):
            learn_it = True
            from .polymorph import polyself

            events += polyself(world, hero.id, rng)
    elif _otyp in ("WAN_CANCELLATION", "SPE_CANCELLATION"):
        # C 2826-2829: cancel_monst(&gy.youmonst, obj, TRUE, TRUE, TRUE)
        # -- the SELF-cancel arm (self_cancel cancels the pack first).
        from .items import cancel_monst

        _res, _cev = cancel_monst(world, hero, item.oclass, True, True, True, rng)
        events += _cev
    elif _otyp == "SPE_DRAIN_LIFE":
        if not has_property(world, hero, Prop.DRAIN_RES):
            learn_it = True  # (no effect for spells...)
            from .experience import losexp

            events += losexp(world, "life drainage")
        damage = 0  # No additional damage
    elif _otyp == "WAN_MAKE_INVISIBLE":
        # C 2839-2857: have to test before changing HInvis but must
        # change HInvis before doing newsym().
        msg = not hero_invis(world) and not hero.blind
        # SKIP: zap.c 2845-2849 -- needs mummy-wrapping-block -- the BInvis + MUMMY_WRAPPING absorb arm (no BInvis state; the port's quaff is the potion path only)
        _rn1 = _rn2(rng, 15) + 31  # C 2850: rn1(15, 31)
        from .props import add_timeout

        add_timeout(world, hero, Prop.INVIS, _rn1)
        if msg:
            learn_it = True
            # SKIP: zap.c 2853 -- needs display -- the newsym(u.ux, u.uy) refresh of the make-invisible arm
            from .potions import _self_invis_message

            events.append(_self_invis_message(world))
    elif _otyp in ("WAN_SLEEP", "SPE_SLEEP"):
        learn_it = True
        if has_property(world, hero, Prop.SLEEP_RES):
            # SKIP: zap.c 2869 -- needs display -- the shieldeff(u.ux, u.uy) glyph of the Sleep_resistance arm
            events.append(MessageEvent("You don't feel sleepy!"))
            monstseesu(world, M_SEEN_SLEEP)
        else:
            if ordinary:
                events.append(MessageEvent("The sleep ray hits you!"))
            else:
                events.append(MessageEvent("You fall asleep!"))
            monstunseesu(world, M_SEEN_SLEEP)
            # SKIP: zap.c 2878 -- needs sleep-duration -- the fall_asleep(-rnd(50), TRUE) draw (the port's flat 25)
            from .rules import put_to_sleep

            events += put_to_sleep(world, hero.id, 25)
    elif _otyp in ("WAN_TELEPORTATION", "SPE_TELEPORT_AWAY"):
        from .teleport import tele

        events += tele(world, rng)
        old_pos = hero.pos
        # C 2894-2896: same criteria as when mounted (zap_steed).
        from .hacklib import is_stunned

        # C's distu is SQUARED Euclidean (hack.h 855); the landed
        # zap_steed gate reads Chebyshev -- a recorded divergence,
        # zapyourself stays C-faithful.
        if (
            (has_property(world, hero, Prop.TELEPORT_CONTROL) and not is_stunned(hero))
            or not could_see(world, old_pos)
            or ((hero.pos[0] - old_pos[0]) ** 2 + (hero.pos[1] - old_pos[1]) ** 2 >= 16)
        ):
            learn_it = True
    elif _otyp in ("WAN_DEATH", "SPE_FINGER_OF_DEATH"):
        if hero.mdata is not None and (nonliving(hero.mdata) or is_demon(hero.mdata)):
            events.append(
                MessageEvent(
                    "The wand shoots an apparently harmless beam at you."
                    if _otyp == "WAN_DEATH"
                    else "You seem no deader than before."
                )
            )
        else:
            learn_it = True
            from .rules import apply_damage

            # C 2908: Sprintf(svk.killer.name, "shot %sself with a death ray", uhim())
            pronoun = "herself" if hero.female else "himself"
            events.append(MessageEvent("You irradiate yourself with pure energy!"))
            events.append(MessageEvent("You die."))
            # C 2915: done(DIED) -- lethal.  MELEE is the "resisted by
            # nobody" type (the F7 convention), so the choke point does
            # not re-test C's unconditional done(DIED).
            events += apply_damage(
                world,
                hero.id,
                hero.hp,
                DamageType.MELEE,
                f"shot {pronoun} with a death ray",
                message=False,
                rng=rng,
            )
    elif _otyp in ("WAN_UNDEAD_TURNING", "SPE_TURN_UNDEAD"):
        # C 2917-2921: unturn_you -- the carried corpse / egg revival
        # walk + the undead-feel / stun arm or "You shudder in dread."
        from .revive import unturn_you

        learn_it = True  # C 2919
        events += unturn_you(world, rng)
    elif _otyp in ("SPE_HEALING", "SPE_EXTRA_HEALING"):
        learn_it = True  # (no effect for spells...)
        from .rules import healup

        events += healup(
            world,
            hero.id,
            roll(rng, 8 if _otyp == "SPE_EXTRA_HEALING" else 4, 6),
            0,
            item.blessed or _otyp == "SPE_EXTRA_HEALING",
        )
        events.append(
            MessageEvent(
                "You feel much better."
                if _otyp == "SPE_EXTRA_HEALING"
                else "You feel better."
            )
        )
    elif _otyp in ("WAN_LIGHT", "EXPENSIVE_CAMERA"):
        if _otyp == "WAN_LIGHT":
            damage = roll(rng, 25, item.spe)  # C 2931: d(spe, 25)
        if not damage:
            damage = 5
        damage, _events = lightdamage(world, item, ordinary, damage, rng)
        events += _events
        damage += _rnd(rng, 25)  # C 2938: damage += rnd(25)
        flash_events = flashburn(world, damage)
        if flash_events:
            learn_it = True
        events += flash_events
        damage = 0  # C 2941: reset
    elif _otyp in ("WAN_DIGGING", "SPE_DIG", "SPE_DETECT_UNSEEN", "WAN_NOTHING"):
        pass  # C 2969-2973: the no-op arms

    if learn_it:
        learnwand(world, item)
    return damage, events


# ------------------------------------------------------------
# The H1b-2b beam-hit switches (PLAN-ITEMS phase H wave H1b-2b):
# bhitm / bhito / bhitpile -- the monster-hit / object-hit / pile
# tails of the wand + spell beams.  All three are LIST-RETURNING
# ENTRY POINTS (not beam producers): they apply their own effects
# inline, exactly C's inline resist / mon_adjust_speed / _rloco --
# the purity gate scans only PRODUCERS (PLAN-ZAP-PURE), so they stay
# outside it, like zapyourself / lightdamage / use_wand.
# ------------------------------------------------------------


def _knowninvisible(world: World, mon: Monster) -> bool:
    """C: knowninvisible (display.c 208-211, the display.h 146-151
    macro) -- the hero KNOWS a monster is invisible: it is currently
    invisible AND either (the square is seen AND the hero has see-
    invisible / detect-monsters) OR (the hero is not blind AND has
    telepathy within bolt range).  The port reads the hero's prop set
    (``has_property``); the mdistu bolt-range term rides C's own gate
    (a telepathic hero is in range of a nearby square)."""
    if not mon.minvis:
        return False
    hero = world.hero
    if can_see(world, mon.pos) and (
        has_property(world, hero, Prop.SEE_INVIS)
        or has_property(world, hero, Prop.DETECT_MONSTERS)
    ):
        return True
    if not hacklib.is_blind(hero) and has_property(world, hero, Prop.TELEPAT):
        return True
    return False


def _disguised_as_mon(mon: Monster) -> bool:
    """C: disguised_as_mon (uhitm.c 6308-6312) -- the mimic's
    disguise is a MONSTER (M_AP_MONSTER)."""
    return mon.m_ap_type == MapAppearance.M_AP_MONSTER


def bhitm(world: World, mon: Monster, item: Item, rng) -> Tuple[int, List[Event]]:
    """C: bhitm (zap.c 159-573) -- monster ``mon`` was hit by the
    effect of wand / spell ``item``.

    A LIST-RETURNING ENTRY POINT, not a beam producer (the same shape
    as ``zapyourself``): it applies its own effects inline (the
    ``resist`` lottery, ``mon_adjust_speed``, ``_healmon``, the
    drain-life mhp / m_lev writes) -- the purity gate scans only
    PRODUCERS, so this stays outside it.  C returns ``ret``: 1 ONLY
    for the SPE_KNOCK arm (the knock-back); everything else returns
    0 (the named-skip arms keep C's ``ret = 0``).

    The dispatch keys off the fine ``Item.otyp`` through ``_otyp_name``
    (C keys off ``obj->otyp``), like zapnodir / zap_steed /
    zapyourself.  C's ``gb.bhitpos`` (the landing square) has no port
    global: the monster's own square is the hit square (the callers --
    ``_zap_immediate`` / the broken-wand walk -- land the beam ON the
    target).

    The knight double-damage gate (``Role_if(PM_KNIGHT) &&
    u.uhave.questart``) reads ``role_if(world, PM_KNIGHT)``; the
    quest-artifact possession itself is a named skip (no quest-art
    state), so ``dbldam`` is always False.

    LANDED (part): zap.c 243-262 (H2c) -- the WAN_UNDEAD_TURNING / SPE_TURN_UNDEAD arm (unturn_dead + the rnd(8) undead damage through resist; the is_vampshifter disjunct + the svc.context.bypasses + the monflee flee are named skips).
    SKIP: zap.c 263-334 -- needs polymorph -- the WAN_POLYMORPH / SPE_POLYMORPH / POT_POLYMORPH arm (system shock + newmcorpsenm + bypass; the poly itself is the landed _zap_polymorph path)
    LANDED (part): zap.c 335-340 (H2a) -- the WAN_CANCELLATION / SPE_CANCELLATION arm (cancel_monst).
    SKIP: zap.c 370-432 -- needs trap-type -- the WAN_LOCKING / SPE_WIZARD_LOCK + WAN_OPENING / SPE_KNOCK arms (the trap-holding / boxlock / saddle machinery)
    SKIP: zap.c 376-381 -- needs probe-monster -- the WAN_PROBING arm (probe_monster, H2)
    SKIP: zap.c 490-520 -- needs petrification -- the SPE_STONE_TO_FLESH arm (stone-to-flesh)
    """
    from .monmove import seemimic

    hero = world.hero
    learn_it = False
    reveal_invis = False
    wake = True  # C 163: most 'zaps' should wake monster
    ret = 0
    zap_type_text = "spell"  # C 168
    _otyp = _otyp_name(item)
    events: List[Event] = []

    # C 165: the knight double-damage gate.  The quest-art possession
    # is a named skip (no quest-art state), so dbldam stays False.
    # SKIP: zap.c 165 -- needs quest-art -- the ``u.uhave.questart`` half of the knight double-damage gate (role_if is live; no quest-art possession state)
    dbldam = False
    skilled_spell = item.otype == ObjectType.BOOK and item.blessed

    # C 170-171: the disguised mimic (a mimic whose appearance is set).
    disguised_mimic = (
        mon.mdata is not None
        and mon.mdata.mlet == S_MIMIC
        and mon.m_ap_type != MapAppearance.M_AP_NOTHING
    )

    if _otyp in ("WAN_STRIKING", "SPE_FORCE_BOLT"):
        zap_type_text = "wand"
        reveal_invis = True
        learn_it = can_see(world, mon.pos)
        if resists_magm(mon):  # C 196: match effect on player
            if disguised_mimic and not _disguised_as_mon(mon):
                seemimic(world, mon)
            # SKIP: zap.c 199 -- needs display -- the shieldeff(mtmp->mx, mtmp->my) glyph of the resists_magm arm
            events.append(MessageEvent("Boing!"))
        elif you(hero).uswallow or _rnd(rng, 20) < 10 + find_mac(world, mon):
            if disguised_mimic:
                seemimic(world, mon)
            dmg = roll(rng, 12, 2)  # C 205: d(2, 12)
            if dbldam:
                dmg *= 2
            if _otyp == "SPE_FORCE_BOLT":
                from .spells import spell_damage_bonus

                dmg += spell_damage_bonus(hero)
            events.append(MessageEvent(hit_line(zap_type_text, mon.name, exclam(dmg))))
            _res, _rev = resist(world, mon, ObjClass(item.oclass), dmg, True, rng)
            events += _rev
        else:
            if not disguised_mimic:
                events.append(MessageEvent(miss_line(zap_type_text, mon.name)))
            learn_it = False
    elif _otyp in ("WAN_SLOW_MONSTER", "SPE_SLOW_MONSTER"):
        from .monmove import _engulfing_u
        from .worn import mon_adjust_speed

        _res, _rev = resist(world, mon, ObjClass(item.oclass), 0, False, rng)
        events += _rev
        if not _res:
            if disguised_mimic:
                seemimic(world, mon)
            events += mon_adjust_speed(world, mon, -1)
            if (
                _engulfing_u(world, mon)
                and mon.mdata is not None
                and is_whirly(mon.mdata)
            ):
                events.append(MessageEvent(f"You disrupt {mon.name}!"))
                events.append(MessageEvent("A huge hole opens up..."))
                from .mhitu import expels

                _value, _exp = run_effects(world, expels(world, mon, rng), rng)
                events += _exp
    elif _otyp in ("WAN_TELEPORTATION", "SPE_TELEPORT_AWAY"):
        from .teleport import u_teleport_mon

        if disguised_mimic:
            seemimic(world, mon)
        from .display import mon_visible

        _ok, _tev = u_teleport_mon(world, mon, True, rng)
        events += _tev
        reveal_invis = not _ok
        learn_it = mon_visible(world, mon)
    elif _otyp == "WAN_MAKE_INVISIBLE":
        from .worn import mon_set_minvis

        oldinvis = mon.minvis
        couldsee = can_see(world, mon.pos)
        name = _mon_nam(mon)  # C 356: format before altering visibility
        mon_set_minvis(mon, cursed_potion=False)
        if not oldinvis and _knowninvisible(world, mon):
            events.append(MessageEvent(f"{name} turns transparent!"))
            reveal_invis = True
            learn_it = True
        elif couldsee and not can_see(world, mon.pos):
            events.append(MessageEvent(f"{name} vanishes!"))
    elif _otyp in ("SPE_HEALING", "SPE_EXTRA_HEALING"):
        from .monst import monsndx
        from .potions import _healmon, _mcureblindness
        from .role import PM_HEALER, role_if

        healamt = roll(rng, 8 if _otyp == "SPE_EXTRA_HEALING" else 4, 6)  # C 435
        reveal_invis = True
        if mon.mdata is None or monsndx(mon.mdata) != PM_PESTILENCE:
            delta = mon.max_hp - mon.hp
            wake = False  # C 441: wakeup() makes the target angry
            _healmon(world, mon, healamt, 0)
            if skilled_spell or _otyp == "SPE_EXTRA_HEALING":
                _mcureblindness(mon)
            if can_see(world, mon.pos):
                if disguised_mimic:
                    # SKIP: zap.c 450-456 -- needs mimic-reveal -- the disguised-mimic set_mimic_sym / mimic_hit_msg arms (no mimic-hit machinery)
                    pass
                else:
                    events.append(
                        MessageEvent(
                            f"{_mon_nam(mon)} looks"
                            + (" much" if _otyp == "SPE_EXTRA_HEALING" else "")
                            + " better."
                        )
                    )
            from .attrib import adjalign
            from .experience import more_experienced, newexplevel

            if mon.mtame and role_if(world, PM_HEALER) and delta > 0:
                more_experienced(world, min(delta, healamt), 0)
                events += newexplevel(world, rng)
            if mon.mtame or mon.mpeaceful:
                adjalign(world, 1 if role_if(world, PM_HEALER) else 0)
        else:
            # C 468-471: Pestilence always resists; damage is half of healamt/2
            _res, _rev = resist(
                world, mon, ObjClass(item.oclass), healamt // 2, True, rng
            )
            events += _rev
    elif _otyp in ("WAN_UNDEAD_TURNING", "SPE_TURN_UNDEAD"):
        # C 243-262: the undead-turning arm.  unturn_dead first; then
        # the undead arm's rnd(8) (+ the knight dbldam gate, which
        # stays False) + the SPE spell bonus, through resist(NOTELL).
        # C's wake / reveal_invis head (245, 249-250) rides the
        # arm's own flags.
        from .mondata import is_undead
        from .revive import unturn_dead

        wake = False  # C 245
        # C 1206's ``revive(otmp, !svc.context.mon_moving)``: the
        # guard is FALSE at every hero-action site (the mthrowu 749
        # precedent), so by_hero is always True.  C's unturn_dead
        # pline()s the revival lines through the GLOBAL stream; the
        # port's returns them, so the arm folds them into its own.
        _rev_events = unturn_dead(world, mon, False, True, rng)
        # C 246-247: ``if (unturn_dead(mtmp)) wake = TRUE`` -- C's
        # unturn_dead returns the revival COUNT.  The port's returns
        # the MESSAGE list, so wake rides "any revival line"; a
        # revival that yields no line (youseeit false AND the revived
        # monster unseen) would leave wake FALSE -- a recorded
        # divergence, unreachable in the pinned shapes (the _sight
        # fixture makes youseeit true).
        if _rev_events:
            wake = True
        events += _rev_events
        # C 248's is_vampshifter disjunct is dead (no vampshifter in
        # the port -- the standing divergence, monmove 2124's shape).
        if mon.mdata is not None and is_undead(mon.mdata):
            reveal_invis = True  # C 249
            wake = True  # C 250
            dmg = roll(rng, 8, 1)  # C 251: rnd(8)
            if dbldam:
                dmg *= 2  # C 252-253
            if _otyp == "SPE_TURN_UNDEAD":
                from .spells import spell_damage_bonus

                # C 3492-3516: the port's spell_damage_bonus RETURNS
                # the bonus (bhp's 3668 adds it); C's takes the base
                # dmg -- so the SPE arm adds the returned bonus.
                dmg += spell_damage_bonus(hero)
            # C 256: svc.context.bypasses -- no port state (named skip)
            # SKIP: zap.c 256 -- needs svc-bypass -- the ``svc.context.bypasses = TRUE`` (make_corpse's no-corpsenm guard; no svc context state)
            _res, _rev = resist(world, mon, ObjClass(item.oclass), dmg, False, rng)
            events += _rev
            # C 258-260: the monflee flee -- named skip (below).
            # SKIP: zap.c 259 — needs monflee — the ``monflee(mtmp, 0, FALSE, TRUE)`` flee call (monflee itself lives in scrolls.py's subset: SKIP: monmove.c 461-530, there)
    elif _otyp == "WAN_SLEEP":
        from .potions import _sleep_monst

        reveal_invis = True
        if _sleep_monst(mon, roll(rng, 12, 1 + item.spe), int(ObjClass.WAND), rng):
            # C 486: slept_monst -- the sleeping grabber's grip relaxes.
            # SKIP: zap.c 486 -- needs grab -- the slept_monst(mtmp) call (the sleeping grabber's grip relaxes)
            pass
        if not hacklib.is_blind(hero):
            learn_it = True
    elif _otyp == "SPE_DRAIN_LIFE":
        from .adarms import _drli_resisted
        from .makemon import monhp_per_lvl
        from .spells import spell_damage_bonus

        if disguised_mimic:
            seemimic(world, mon)
        dmg = monhp_per_lvl(mon, rng)
        if dbldam:
            dmg *= 2
        if _otyp == "SPE_DRAIN_LIFE":
            dmg += spell_damage_bonus(hero)
        if _drli_resisted(mon):
            # SKIP: zap.c 530 -- needs display -- the shieldeff_mon(mtmp) glyph of the drain-life-resisted arm
            pass
        else:
            _res, _rev = resist(world, mon, ObjClass(item.oclass), dmg, False, rng)
            events += _rev
            if not _res and mon.alive:
                mon.hp -= dmg
                mon.max_hp -= dmg
                if mon.hp <= 0 or mon.max_hp <= 0 or mon.m_lev < 1:
                    from .rules import apply_damage

                    events += apply_damage(
                        world, mon.id, mon.hp, DamageType.MELEE, "a drain life", rng=rng
                    )
                else:
                    mon.m_lev -= 1
                    if can_see(world, mon.pos):
                        events.append(
                            MessageEvent(f"{_mon_nam(mon)} suddenly seems weaker!")
                        )
    elif _otyp in ("WAN_CANCELLATION", "SPE_CANCELLATION"):
        # C 335-340: cancel_monst(mtmp, otmp, TRUE, TRUE, FALSE).
        from .items import cancel_monst

        if disguised_mimic:
            seemimic(world, mon)
        # C leaves `wake` at its TRUE initial for this arm (339's
        # cancel_monst does not clear it), so the 552-558 wake tail
        # wakes the target -- the port keeps C's order.
        _res, _cev = cancel_monst(world, mon, item.oclass, True, True, False, rng)
        events += _cev
    elif _otyp == "WAN_NOTHING":
        wake = False
    # the named-skip arms (revival / polymorph / trap / probe /
    # petrification) fall through with wake / ret untouched, exactly
    # C's default arm leaving them at their initial values.

    # C 552-558: the wake tail.
    if wake and mon.alive:
        from .potions import _wakeup

        _wakeup(mon, True)
        # SKIP: zap.c 555 -- needs m-respond -- the m_respond(mtmp) call (the monster's response to being woken)
        if mon.isshk and world.hero.in_shop == NO_ROOM:
            from .shk import hot_pursuit

            hot_pursuit(world, mon)
    # C 563-566: the reveal_invis tail (the map_invisible glyph).
    if reveal_invis and mon.alive:
        # SKIP: zap.c 563-566 -- needs display -- the map_invisible(gb.bhitpos.x, gb.bhitpos.y) reveal glyph (no per-square invisibility map state)
        pass
    # C 569-570: the learn_it disclosure tail.
    if learn_it:
        learnwand(world, item)
    # The resist / drain-life arms emit DamageEvents; drive them
    # through the choke point so the mutation lands (the entry point
    # owns its effects, like the inline arms of zapyourself).
    from .rules import process_events

    events = process_events(world, events, rng)
    return ret, events


def bhito(world: World, obj: Item, otmp: Item, rng) -> Tuple[int, List[Event]]:
    """C: bhito (zap.c 2132-2438) -- object ``obj`` was hit by the
    effect of the wand / spell ``otmp``.  Returns C's ``res``: non-zero
    if the wand / spell had any effect (C's "affected object by
    default" starts at 1).

    A LIST-RETURNING ENTRY POINT (the same shape as ``bhitm`` /
    ``zapyourself``); the purity gate scans only PRODUCERS.  C keys
    the switch off ``otmp->otyp``; the port keys off ``_otyp_name``.

    The live arms are the self-contained ones: the obj==otmp guard,
    the SPE_DRAIN_LIFE drain stand-in, the WAN_TELEPORTATION /
    SPE_TELEPORT_AWAY ``_rloco``, the WAN_MAKE_INVISIBLE no-op, and
    the slow / speed / nothing / healing ``res = 0`` arms.  The
    transform / revival / probe / boulder / cancel / boxlock /
    stone-to-flesh arms are named skips (their machinery is absent).

    LANDED (part): zap.c 2205-2235 (H2b) -- the WAN_POLYMORPH / SPE_POLYMORPH arm (obj_unpolyable / obj_shudders / do_osshock / poly_obj; the polypiles conduct + the boxlock / cover / newsym arms are named skips).
    SKIP: zap.c 2236-2288 -- needs probe-monster -- the WAN_PROBING arm (the container / egg / tin / statue probe, H2)
    SKIP: zap.c 2289-2326 -- needs boulders -- the WAN_STRIKING / SPE_FORCE_BOLT arm (the boulder / statue fracture, H2)
    LANDED (part): zap.c 2327-2331 (H2a) -- the WAN_CANCELLATION / SPE_CANCELLATION arm (cancel_item; the newsym colour refresh is a named skip).
    LANDED (part): zap.c 2346-2406 (H2c) -- the WAN_UNDEAD_TURNING / SPE_TURN_UNDEAD arm (revive / revive_egg + the resurrected / disappears / appears / reviving ladder; the mtame YMonnam naming + the Schroedinger / display_cinventory arms are named skips).
    SKIP: zap.c 2407-2417 -- needs boxlock -- the WAN_OPENING / SPE_KNOCK / WAN_LOCKING / SPE_WIZARD_LOCK arm (boxlock, H2)
    LANDED (part): zap.c 2426-2428 (H2b) -- the SPE_STONE_TO_FLESH arm (stone_to_flesh_obj; the STATUE / animate_statue arm is a named skip).
    """
    res = 1  # C 2135: affected object by default
    learn_it = False
    events: List[Event] = []

    # C 2144: a wand effect hitting itself does nothing.
    if obj is otmp:
        return 0, events
    # C 2147-2185: the bypass bit (the dropped-inventory / corpse /
    # statue-contents guard).  The port has no per-item bypass bit and
    # the poly-drop / revival-corpse callers are named skips, so this
    # is unreachable -- recorded as a divergence.
    # C 2195-2202: the uball / uchain arms (no punishment ball in the
    # port -- dead, like monmove's).

    _otyp = _otyp_name(otmp)
    if _otyp in ("WAN_TELEPORTATION", "SPE_TELEPORT_AWAY"):
        from .mkobj import _rloco

        _rloco(world, rng, obj, obj.lev)
        # C 2341: maybe_unhide_at(ox, oy) -- no hiding-under state
    elif _otyp in ("WAN_CANCELLATION", "SPE_CANCELLATION"):
        # C 2327-2331: cancel_item(obj) + newsym (the colour change is
        # a display redraw -- a named divergence).
        from .items import cancel_item

        cancel_item(world, obj)
        # SKIP: zap.c 2330 -- needs display -- the newsym(obj->ox, obj->oy) refresh
    elif _otyp == "SPE_DRAIN_LIFE":
        # C 2332-2334: drain_item(obj, TRUE).
        from .items import drain_item

        drain_item(world, obj, True, rng)
    elif _otyp == "WAN_MAKE_INVISIBLE":
        pass  # C 2344-2345: no effect on objects
    elif _otyp in (
        "WAN_SLOW_MONSTER",
        "SPE_SLOW_MONSTER",
        "WAN_NOTHING",
        "SPE_HEALING",
        "SPE_EXTRA_HEALING",
    ):
        res = 0  # C 2418-2425: no effect on objects
    elif _otyp in ("WAN_POLYMORPH", "SPE_POLYMORPH"):
        # C 2205-2235: the polymorph arm.
        from .transforms import do_osshock, obj_shudders, obj_unpolyable, poly_obj

        if obj_unpolyable(world, obj, rng):
            res = 0
        else:
            # C 2211-2214: the polypiles conduct (the first object).
            hero = world.hero
            if not you(hero).uconduct.polypiles:
                world.conduct_log.append("polymorphed first object")
            you(hero).uconduct.polypiles += 1
            # C 2216-2218: boxlock(obj, otmp) -- named skip (no boxlock).
            if obj_shudders(obj, rng):
                # C 2220-2231: the cover arm (hides_under) is a named
                # skip; do_osshock zaps the stack.
                if can_see(world, obj.pos or (0, 0)):
                    learn_it = True
                do_osshock(world, obj, rng)
            else:
                poly_obj(world, obj, int(ObjType.STRANGE_OBJECT), rng)
                # C 2234: newsym -- the display redraw no-op.
    elif _otyp in ("WAN_UNDEAD_TURNING", "SPE_TURN_UNDEAD"):
        # C 2346-2406: the revival arm.  An egg hatches (the timer is
        # a named skip); a corpse revives through revive() with the
        # explicit-magic norevive override (save / clear / restore on
        # failure), then C's resurrected / disappears / appears /
        # reviving-healer message ladder.
        from .attrib import A_WIS, exercise
        from .display import mon_visible
        from .hacklib import is_hallucinating
        from .mondata import mons, nonliving, type_is_pname
        from .monst_defs import NON_PM
        from .objnam import The, an, corpse_xname
        from .revive import corpse_revive_type, get_obj_location, revive, revive_egg
        from .role import PM_HEALER, role_if

        if obj.otyp == int(ObjType.EGG):
            revive_egg(world, obj)
        elif obj.otyp == int(ObjType.CORPSE):
            by_u = True  # C 2354: !svc.context.mon_moving -- FALSE at every hero-action site
            corpsenm = corpse_revive_type(obj)
            corpsname = corpse_xname(obj, article=False)
            # C 2358-2360: the corpse's location BEFORE revive() uses
            # it up (the "won't happen" fallback reads the port's own
            # position field).
            _ok, ox, oy = get_obj_location(world, obj, 0)
            if not _ok:
                ox, oy = obj.pos or (0, 0)
            # C 2362-2364: explicit revival magic overrides the
            # timer-based no-revive flag.
            save_norevive = obj.norevive
            obj.norevive = False
            mtmp, _rev_events = revive(world, obj, True, rng)
            if mtmp is None:
                obj.norevive = save_norevive
                res = 0  # C 2369: no monster implies the corpse survived
            else:
                hero = world.hero
                row = mons(corpsenm) if corpsenm != NON_PM else None
                learn_it = False
                if can_see(world, (ox, oy)):
                    if mon_visible(world, mtmp):
                        # C 2373-2375: mtame ? YMonnam : Monnam -- the
                        # port has no tame naming ladder at this site,
                        # so the plain Monnam rides.
                        events.append(MessageEvent(f"the {mtmp.name} is resurrected!"))
                        learn_it = by_u  # C 2375
                    else:
                        # C 2377-2383: saw the corpse but not the
                        # monster -- "The <name> corpse disappears."
                        if row is not None and not type_is_pname(row):
                            corpsname = The(corpsname)
                        events.append(MessageEvent(f"{corpsname} disappears."))
                else:
                    # C 2384-2395: could not see the corpse's location
                    if (
                        role_if(world, PM_HEALER)
                        and hero.deaf == 0
                        and row is not None
                        and not nonliving(row)
                    ):
                        if not type_is_pname(row):
                            corpsname = an(corpsname)
                        if not is_hallucinating(hero):
                            events.append(
                                MessageEvent(f"You hear {corpsname} reviving.")
                            )
                        else:
                            events.append(MessageEvent("You hear a defibrillator."))
                        learn_it = by_u  # C 2394
                    if mon_visible(world, mtmp):
                        # C 2396-2401: unseen corpse but seen monster
                        events.append(MessageEvent(f"the {mtmp.name} appears."))
                if learn_it:
                    # C 2402-2403: exercise(A_WIS, TRUE) -- the port's
                    # attrib.exercise is event-returning.
                    events += exercise(world, A_WIS, True, rng)
    elif _otyp == "SPE_STONE_TO_FLESH":
        # C 2426-2428: the stone-to-flesh arm.
        from .transforms import stone_to_flesh_obj

        res, msgs = stone_to_flesh_obj(world, obj, rng)
        for m in msgs:
            events.append(MessageEvent(m))
    # the named-skip arms (probe / striking / turning / knock) fall
    # through with res left at C's default.

    if learn_it:
        learnwand(world, otmp)
    from .rules import process_events

    events = process_events(world, events, rng)
    return res, events


def bhitpile(
    world: World, otmp: Item, tx: int, ty: int, zz: int, rng
) -> Tuple[int, List[Event]]:
    """C: bhitpile (zap.c 2441-2520) -- the pile walk: for each floor
    object on the square (tx, ty) call ``bhito`` and accumulate C's
    ``hitanything``.  Returns ``(hitanything, events)``.

    The ``hidingunder`` skip logic, the statue-trap arm, the
    boulder-restack / fill_pit tails are named skips (their machinery
    is absent); the walk + the go.poly_zapped head / create_polymon
    tail (C 2479, 2498-2499) are live (H2b).  C's ``fhito`` callback
    parameter is fixed to ``bhito`` here (C's other callers pass
    ``mbhito`` / the muse half, which is out of scope).
    """
    pos = (tx, ty)
    pile = world.items_at(pos)
    if not pile:
        return 0, []
    hitanything = 0
    events: List[Event] = []
    # C 2479: gp.poly_zapped = -1 (the do_osshock stamp reset before
    # the walk; the tail reads it >= 0).
    world.poly_zapped = -1
    for obj in pile:
        # C 2493: the where / ox / oy guard (the port's items_at is
        # already the lev-filtered floor chain at this square).
        _res, _ev = bhito(world, obj, otmp, rng)
        events += _ev
        hitanything += _res
    # C 2498-2499: if gp.poly_zapped >= 0, create_polymon over the
    # pile's head (the port's "head" is the LAST items_at element --
    # the recorded divergence).
    if world.poly_zapped >= 0:
        from .transforms import create_polymon

        events += create_polymon(world, pile, world.poly_zapped, rng)
        world.poly_zapped = -1
    # C 2501-2512: the boulder re-stack (recreate_pile_at) -- named
    # skip (no boulders state).
    # C 2514-2515: the hidingunder maybe_unhide_at -- named skip.
    # C 2517: fill_pit(tx, ty) -- named skip (no pit state).
    from .rules import process_events

    events = process_events(world, events, rng)
    return hitanything, events


# ------------------------------------------------------------
# The wand side (C: dozap() -> zappable() -> weffects())
# ------------------------------------------------------------

# C's ZT_* damage digits (zap.c 71-85, hack.h): the ``ZapEffect`` enum
# values are declaration order, NOT the ZT digits, so the beam-type
# encoders must translate (the sleep wand is digit 3, not 6).
_ZT_DIGIT = {
    ZapEffect.MAGIC: ZT_MAGIC_MISSILE,
    ZapEffect.FIRE: ZT_FIRE,
    ZapEffect.COLD: ZT_COLD,
    ZapEffect.SLEEP: ZT_SLEEP,
    ZapEffect.DEATH: ZT_DEATH,
    ZapEffect.LIGHTNING: ZT_LIGHTNING,
    ZapEffect.POISON_GAS: ZT_POISON_GAS,
    ZapEffect.ACID: ZT_ACID,
}


# C: weffects() -- the wand -> (ZapEffect, d6 dice count) table.  The
# ray wands are `ubuzz(BZ_U_WAND(...), 6)` (six d6 dice, C's `nd`);
# the striking wand's d(2,12) is fixed in the effect (C bhitm
# WAN_STRIKING -> SPE_FORCE_BOLT), so it carries power 0.  The
# unported wands (make invisible, slow, speed, opening, locking,
# probing, digging, nothing) are absent: they land with their
# machinery (the C weffects() cases stay the provenance list).
# (H1b-2c-i: weffects itself LANDED -- this table is its RAY /
# IMMEDIATE dispatch source; the absent wand cases keep their
# individual named-skip rows in bhitm / bhitpile / zapnodir.)
WAND_ZAPS: Dict[WandType, Tuple[ZapEffect, int]] = {
    WandType.FIRE: (ZapEffect.FIRE, 6),
    WandType.COLD: (ZapEffect.COLD, 6),
    WandType.LIGHTNING: (ZapEffect.LIGHTNING, 6),
    WandType.SLEEP: (ZapEffect.SLEEP, 6),
    WandType.DEATH: (ZapEffect.DEATH, 6),
    WandType.STRIKING: (ZapEffect.STRIKING, 0),
    WandType.CANCELLATION: (ZapEffect.CANCELLATION, 0),
    WandType.TELEPORTATION: (ZapEffect.TELEPORT, 0),
    WandType.POLYMORPH: (ZapEffect.POLYMORPH, 0),
    WandType.UNDEAD_TURNING: (ZapEffect.UNDEAD_TURNING, 0),
}

# C: the IMMEDIATE wands whose weffects walk has NO monster-arm effect
# of its own -- opening / locking / striking / knock / wizard lock /
# force bolt act through bhit's DOOR arm (4070-4089 -> lock.c
# doorlock), not through bhitm (whose opening / locking / knock arms
# are the trap-holding / boxlock / saddle machinery, H2 named skips).
# The port keeps the same split: these coarse members walk with a
# NONE sentinel effect (the registry has no key for them yet) and
# reach the door arm through ``_zap_beam``.  (C's objects table:
# opening / locking / striking are all oc_dir IMMEDIATE; striking
# KEEPS its WAND_ZAPS registry effect -- C's bhitm WAN_STRIKING arm
# is the force bolt, d(2,12) -- so it is NOT in this set.)
DOOR_WANDS = frozenset({WandType.OPENING, WandType.LOCKING})

# C's objects table marks probing IMMEDIATE (objects.h 1484), and its
# whole weffects half is bhit's ZAPPED_WAND walk -- the per-square
# zap_map (3933-3938) plus the terrain stop; there is no registry
# monster-arm effect for a probe (bhitm's WAN_PROBING arm is the
# container / egg / tin / statue probe, H2's location probes).  So the
# probing wand walks with the NONE sentinel like the door wands, and
# its zap_map half does the revealing.  (H1b-2c-iii.)
NONE_WANDS = DOOR_WANDS | frozenset({WandType.PROBING})


class _NoneEffect:
    """The ZapSpec.effect stand-in of the door-only wands (a private
    sentinel -- NOT a ZapEffect member, so the registry can never
    resolve it and a stray lookup is a loud KeyError)."""

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return "<none-effect>"


NONE_EFFECT = _NoneEffect()

# C: weffects' own split, decided by the objects table (PLAN-BREATH
# decision 7): the RAY rows go to ubuzz/dobuzz (the real walk); the
# IMMEDIATE rows go to bhit (the reduced walk -- the port keeps the
# pre-phase-B line walk for them, byte-identical behaviour).  The five
# ray wands' rows are RAY (objects_data.py: fire / cold / sleep /
# death / lightning, oc_dir = RAY); striking / cancellation /
# teleportation / polymorph / undead turning are IMMEDIATE.
RAY_WANDS = frozenset(
    {
        WandType.FIRE,
        WandType.COLD,
        WandType.LIGHTNING,
        WandType.SLEEP,
        WandType.DEATH,
    }
)

# C: weffects' RAY branch keys off the fine otyp (zap.c 3477-3479:
# `otyp >= WAN_MAGIC_MISSILE && otyp <= WAN_LIGHTNING`), NOT the coarse
# WandType -- and the magic-missile wand fires 2 dice while every
# other ray wand fires 6.  WandType has no MAGIC_MISSILE member, so
# the RAY dispatch reads this otyp-keyed table (the effect + the dice
# count); the fixture fallback (no otyp) stays on WAND_ZAPS / RAY_WANDS.
WAND_RAY_ZAPS: Dict[int, Tuple[ZapEffect, int]] = {
    int(ObjType.WAN_MAGIC_MISSILE): (ZapEffect.MAGIC, 2),
    int(ObjType.WAN_FIRE): (ZapEffect.FIRE, 6),
    int(ObjType.WAN_COLD): (ZapEffect.COLD, 6),
    int(ObjType.WAN_SLEEP): (ZapEffect.SLEEP, 6),
    int(ObjType.WAN_DEATH): (ZapEffect.DEATH, 6),
    int(ObjType.WAN_LIGHTNING): (ZapEffect.LIGHTNING, 6),
}


def _find_wand(caster: Monster, wand_type: WandType) -> Optional[Item]:
    for item in caster.inventory:
        if (
            item.otype == ObjectType.WAND
            and item.wand_type == wand_type
            and item.spe > 0
        ):
            return item
    return None


def _apply(world: World, events: List[Event], rng) -> List[Event]:
    """The entry point's one ``process_events`` (the choke points apply
    the intents; PLAN-ZAP-PURE keeps the entry points list-returning --
    C's dozap / spelleffects apply, the walk is pure)."""
    from .rules import process_events  # local import: rules imports no cycle

    return process_events(world, events, rng)


def _zap_beam(
    world: World, caster_id: str, direction: Direction, spec: ZapSpec, rng, dz: int = 0
) -> List[Event]:
    """The IMMEDIATE-wand beam walk (C: weffects -> bhit with the
    ZAPPED_WAND flag, zap.c 3933-3938 / 4008-4094).

    The C-shaped walk, square by square (the port's answer to C's
    `bhit(ux, uy, rn1(8, 6), ZAPPED_WAND, bhitm, bhito, &obj)`):

    - the range is C's `rn1(8, 6)` -- `_rnd(rng, 8) + 5` (6..13), ONE
      draw (the old reduced walk's `7 + rnd(7)` was dobuzz's formula);
    - the map edge backs the beam up one square and stops (3893-3897);
    - a wall of water / lava wall does NOT stop it (3909-3912: only
      THROWN / KICKED break there -- the beam flies over);
    - the per-square `zap_map` call (3933-3938) is LIVE (H1b-2c-iii):
      the map-wand family runs per square, the terrain re-read (3937)
      follows it, and the `learn_it` flag rides the (events, learn_it)
      pair back to the `learnwand` tail (C 3812-3813 / 4080);
    - the monster arm (4008-4051): the registry effect (PLAN-BREATH
      decision 7 -- `ZAP_EFFECTS[spec.effect]`, NOT `bhitm`, which
      dispatches off the fine otyp the fixture wands do not carry).
      C's `bhitm` returns 0 for every otyp except SPE_KNOCK (zap.c
      403), so the beam STOPS on the first monster for the five
      IMMEDIATE wands; the `range -= 3` pass-through at 4050 is
      unreachable for them and the constant is written anyway (C
      wins);
    - the per-square `bhitpile` arm (4059-4061, `fhito` = the landed
      `bhito`): a pile that "hit" spends one range (4061);
    - the door arm (4070-4089): the six door otyps through the landed
      `lock.doorlock`, with the `learnwand` tail (4079-4080) and the
      shop-door damage tail (a named skip);
    - the terrain stop (4090-4094): `!ZAP_POS(typ) || closed_door(x,
      y)` -- back up one square and stop.

    The hero is never the target (C's `m_at` walks `fmon`, which does
    not contain `&gy.youmonst` -- the same guard `core.bhit` keeps).
    The `ZapEvent` / wall-astray lines the old reduced walk spoke are
    GONE: C's weffects beam emits no event of its own (the monster
    arm's lines are the effect's), so the port drops them too.

    SKIP: zap.c 4052-4057 -- needs invisible-state -- the WAN_PROBING probing-invisible-object arm (glyph_is_invisible; no invisible map glyphs -- the probing wand itself landed in H1b-2c-iii)
    """
    caster = world.actors[caster_id]
    from .lock import doorlock

    range_ = _rnd(rng, 8) + 5  # C: rn1(8, 6) at weffects 3462 (6..13)
    dx, dy = direction.delta
    pos = caster.pos
    events: List[Event] = []
    while range_ > 0:
        range_ -= 1
        pos = (pos[0] + dx, pos[1] + dy)
        if not world.map.in_bounds(pos):
            # C 3893-3897: back up one square and stop
            pos = (pos[0] - dx, pos[1] - dy)
            break
        typ = world.map.tile_at(pos).typ
        # C 3909-3912: a wall of water / lava stops only THROWN /
        # KICKED -- a ZAPPED_WAND flies over (no arm here).
        # C 3918-3927 (iron bars) is THROWN / KICKED only -- no arm.
        # C 3933-3938: the per-square zap_map call + the terrain
        # re-read (the terrain might have changed -- an exposed secret
        # door / corridor).  H1b-2c-iii: the call is LIVE.
        if spec.source is not None:
            events += zap_map(world, pos, spec.source, dz, rng)
        typ = world.map.tile_at(pos).typ
        monster = world.monster_at(pos)
        if monster is not None and not monster.is_hero:
            # C 4008-4051: the monster arm.  The opening / locking /
            # striking wands carry effect None (their weffects half is
            # the DOOR arm below, not a registry effect); C's bhitm
            # would answer them through its trap / boxlock arms (H2
            # named skips) and return 0 either way, so the beam still
            # stops on the monster.
            if spec.effect is not NONE_EFFECT:
                _value, effect_events = run_effects(
                    world,
                    ZAP_EFFECTS[spec.effect](world, caster, monster, spec, rng),
                    rng,
                )
                events += effect_events
            # C 4046-4050: `if ((*fhitm)(mtmp, obj)) { result = mtmp;
            # goto bhit_done; } range -= 3;` -- C's bhitm returns 1
            # ONLY for SPE_KNOCK (403), so the beam stops on the first
            # monster for every IMMEDIATE wand; the pass-through
            # constant is written anyway (C wins).
            range_ -= 3
            break
        # C 4052-4057: the probing invisible-object arm (named skip).
        # C 4059-4061: the bhitpile arm (fhito = bhito); weffects
        # always passes the wand (C's &obj), so the source is never
        # None on this path.
        if spec.source is not None:
            _hit, _pEvents = bhitpile(world, spec.source, pos[0], pos[1], 0, rng)
            if _hit:
                range_ -= 1
            events += _pEvents
        # C 4070-4089: the door arm.
        if is_door(typ) or typ == TerrainType.SDOOR:
            if spec.source is not None and _otyp_name(spec.source) in (
                "WAN_OPENING",
                "WAN_LOCKING",
                "WAN_STRIKING",
                "SPE_KNOCK",
                "SPE_WIZARD_LOCK",
                "SPE_FORCE_BOLT",
            ):
                _dres, _devts = doorlock(world, spec.source, pos)
                events += _devts
                if _dres:
                    # C 4079-4080: the learnwand tail (the Deaf gate of
                    # the striking arm is unported -- no Deaf state).
                    learnwand(world, spec.source)
                    # SKIP: zap.c 4081-4085 -- needs shop-billing -- the shop-door add_damage(SHOP_DOOR_COST) tail
        if is_obstructed(typ) or closed_door(world, pos):
            # C 4090-4094: !ZAP_POS(typ) || closed_door(x, y) -- back
            # up one square and stop in front of it.
            pos = (pos[0] - dx, pos[1] - dy)
            break
    # C 4139-4141: no tmp_at cleanup for ZAPPED_WAND.  The stream is
    # ALREADY applied (run_effects / bhitpile each pumped their batches
    # through process_events -- the entry-point rule), so there is no
    # second _apply: re-applying the concrete DamageEvents would double
    # every hit.
    return events


def _wand_dir(item: Item, otyp: Optional[str]) -> int:
    """C: ``objects[otyp].oc_dir`` (the NODIR / IMMEDIATE / RAY dispatch
    key of weffects).  The port reads the real table row when the item
    carries a fine ``otyp`` (the generated-world case); a hand-built
    fixture wand (no ``otyp``, only the coarse ``wand_type``) falls back
    to the port's own RAY / IMMEDIATE tables (``RAY_WANDS`` /
    ``WAND_ZAPS``) -- the same split ``use_wand``'s pre-weffects form
    made, so the engine choice is identical for both shapes."""
    from .objects import IMMEDIATE, NODIR, RAY, object_type

    if item.otyp:
        return object_type(item.otyp).dir
    if item.wand_type in RAY_WANDS:
        return RAY
    if item.wand_type in WAND_ZAPS:
        return IMMEDIATE
    return NODIR


def zap_map(world: World, pos: Pos, item: Item, dz: int = 0, rng=None) -> List[Event]:
    """C: zap_map (zap.c 3641-3815) -- the per-square map effects of a
    ZAPPED_WAND / cast spell, run by the bhit walk BEFORE the monster
    and object arms (3933-3938) and BEFORE the door / terrain stop.

    A LIST-RETURNING ENTRY POINT (like weffects / zapyourself: it
    writes state directly and returns the lines; the purity gate scans
    only PRODUCERS).  C's ``learn_it`` flag and its ``learnwand`` tail
    (3812-3813) live INSIDE zap_map; the port keeps that exact shape --
    the flag is local and the tail runs here, the return is the event
    list alone.

    The arms, in C's order:

    - the cancellation head (3656-3657): ``maybe_explode_trap`` +
      the trap re-read (a trap the explosion removed is gone from the
      probing tail's ``ttmp``);
    - the zapping-down engraving subset (3659-3697): only reachable
      through ``zap_updown`` (H1b-2c-iv) -- the lateral ``_zap_beam``
      never passes ``dz > 0``, so the arm is live-but-dormant here.
      The wand half is keyed off the fine otyp (C's ``obj->otyp``);
      the spell half (SPE_POLYMORPH / SPE_CANCELLATION /
      SPE_TELEPORT_AWAY / SPE_STONE_TO_FLESH) has no caster on this
      path yet;
    - the drawbridge arms (3699-3732): named skips (no drawbridge
      machinery -- the standing ``drawbridge`` token; C's
      ``find_drawbridge`` never fires on the port's levels anyway);
    - the WAN_PROBING reveal (3734-3810): the SDOOR -> DOOR convert
      + the cansee-gated line + the rogue-level draft (named skip),
      the SCORR -> CORR convert + line, the trap reveal (``tseen = 1``
      + the ``You find %s%c`` lottery: the vibrating square takes
      "the" on the invocation level, a hallucinating hero rolls
      ``rn2(4)`` for "the" and never learns).  The map-terrain half
      (``lastseentyp`` / ``glyph_at`` / ``show_map_spot`` /
      ``force_decor``) is a NAMED SKIP -- the port has no per-square
      last-seen record (the ``map-mem`` token) and no furniture
      description;
    - the ``learn_it`` -> ``learnwand`` tail (3812-3813), exactly as
      C (the caller reads the flag; the tail is NOT here).

    LANDED: zap.c 3659-3697 (H1b-2c-iv) -- the zapping-down engraving arms (the dz path landed with zap_updown; the subset was written dormant in H1b-2c-iii and is now reachable -- the random_engraving text stays the namegen skip below)
    SKIP: zap.c 3669-3670 -- needs namegen -- the WAN_POLYMORPH arm's random_engraving text (the engrave / rumors text files; the port deletes + rewrites nothing -- named skip)
    SKIP: zap.c 3699-3732 -- needs drawbridge -- the find_drawbridge open / close / destroy arms (no drawbridge machinery)
    SKIP: zap.c 3741-3749 -- needs mapseen -- the probing map-terrain half (svl.lastseentyp diff, show_map_spot, the TODO message)
    SKIP: zap.c 3759-3761 -- needs rogue-level -- the SDOOR arm's !cansee draft_message tail
    SKIP: zap.c 3775-3780 -- needs mapseen -- the ICE / furniture arm (force_decor; no decor description, no furniture terrain)
    """
    from .display import trap_at
    from .dungeon import invocation_lev
    from .engrave import (
        E_ENGRAVE,
        E_HEADSTONE,
        del_engr_at,
        engr_at,
        wipe_engr_at,
    )
    from .hacklib_inflection import an
    from .objnam import the
    from .traps import trapname
    from .types import TrapType

    hero = world.hero
    events: List[Event] = []
    learn_it = False
    _otyp = _otyp_name(item)

    # C 3656-3657: the cancellation head + the trap re-read (maybe_explode_trap
    # may explode / delete the trap; the probing tail re-reads below).
    ttmp = trap_at(world, pos)
    _explode_events, _explode_learn = maybe_explode_trap(world, ttmp, item, rng)
    events += _explode_events
    learn_it = learn_it or _explode_learn
    ttmp = trap_at(world, pos)  # C 3657: refresh in case the trap is gone

    # C 3659-3697: the zapping-down engraving subset.  The lateral beam
    # never passes dz > 0 (only zap_updown does -- H1b-2c-iv), so this
    # arm is dormant on the _zap_beam path; it is written for the
    # updown wave that lands on top of it.
    if dz > 0:
        ep = engr_at(world.map, pos[0], pos[1])
        if ep is not None and ep.type != E_HEADSTONE:
            if _otyp in ("WAN_POLYMORPH", "SPE_POLYMORPH"):
                # C 3666-3671: del_engr + random_engraving + make_engr_at
                del_engr_at(world.map, pos[0], pos[1])
                # (the random_engraving re-etch text: the named skip
                # row in the docstring, needs namegen -- the rumors /
                # engrave text files; the deletion above stays.)
            elif _otyp in (
                "WAN_CANCELLATION",
                "SPE_CANCELLATION",
                "WAN_MAKE_INVISIBLE",
            ):
                # C 3672-3676: the vanish arm
                del_engr_at(world.map, pos[0], pos[1])
            elif _otyp in ("WAN_TELEPORTATION", "SPE_TELEPORT_AWAY"):
                # C 3677-3680: rloc_engr -- move the engraving away.
                # The port has no rloc_engr (the standing skip); C's
                # teleport-warded move deletes it here as the nearest
                # live equivalent.
                del_engr_at(world.map, pos[0], pos[1])
            elif _otyp == "SPE_STONE_TO_FLESH":
                if ep.type == E_ENGRAVE:
                    events.append(
                        MessageEvent(
                            "floor runs like butter!"
                            if hacklib.is_hallucinating(hero)
                            else "edges on the floor get smoother."
                        )
                    )
                    wipe_engr_at(world.map, pos[0], pos[1], _dice(rng, 2, 4), rng, True)
            elif _otyp in ("WAN_STRIKING", "SPE_FORCE_BOLT"):
                # C 3690-3693: the force bolt erodes the engraving
                wipe_engr_at(world.map, pos[0], pos[1], _dice(rng, 2, 4), rng, True)

    # C 3699-3732: the !u.dz drawbridge arms -- named skips (the
    # find_drawbridge machinery; the port generates no drawbridges the
    # beam could find).

    # C 3734-3810: the WAN_PROBING reveal (either up/down or lateral).
    if _otyp == "WAN_PROBING":
        # C 3741-3749: the map-terrain half (lastseentyp diff +
        # show_map_spot + force_decor) -- named skips (no per-square
        # last-seen record; the map-mem token).
        typ = world.map.tile_at(pos).typ
        # C 3752-3761: the SDOOR arm -- a secret door is revealed and
        # converted into a regular (closed) door.
        if typ == TerrainType.SDOOR:
            from .mklev import cvt_sdoor_to_door

            cvt_sdoor_to_door(world.map, pos)
            recalc_block_point(world, pos)
            from .display import newsym

            newsym(world, pos)
            if can_see(world, pos):
                events.append(MessageEvent("Probing reveals a secret door."))
                learn_it = True
            # C 3759-3761: the !cansee rogue-level draft tail -- named
            # skip (no rogue level; the standing token).
        # C 3766-3771: the SCORR arm -- a secret corridor is exposed.
        elif typ == TerrainType.SCORR:
            from .vision import unblock_point

            world.map.tile_at(pos).typ = TerrainType.CORR
            unblock_point(world, pos)
            from .display import newsym

            newsym(world, pos)
            events.append(MessageEvent("Probing exposes a secret corridor."))
            learn_it = True
        # C 3775-3780: the ICE / furniture arm (force_decor) -- named
        # skip (no decor description; the map-mem / display token).
        # C 3787-3809: the trap reveal -- an undiscovered trap under
        # the probed square becomes known.
        if ttmp is not None:
            t_already_seen = ttmp.seen
            hallu = hacklib.is_hallucinating(hero)
            ttmp.seen = True
            from .display import newsym

            newsym(world, pos)
            if not t_already_seen or hallu:
                ttmpname = trapname(ttmp.trap_type)
                use_the = (
                    not hallu
                    and ttmp.trap_type == TrapType.VIBRATING_SQUARE
                    and invocation_lev(world)
                ) or (hallu and not _rn2(rng, 4))
                events.append(
                    MessageEvent(
                        f"You find {(the(ttmpname) if use_the else an(ttmpname))}"
                        f"{chr(33) if use_the else chr(46)}"
                    )
                )
                # C 3807: learn_it = !hallu
                learn_it = learn_it or (not hallu)
    # C 3812-3813: the learn_it -> learnwand tail (inside zap_map, as
    # in C -- the bhit walk does NOT re-call learnwand here).
    if learn_it:
        learnwand(world, item)
    return events


def zap_updown(world: World, item: Item, dz: int, rng) -> Tuple[bool, List[Event]]:
    """C: zap_updown (zap.c 3232-3425) -- the up/down arm of weffects:
    the wand / spell zapped at the ceiling (``dz < 0``) or down through
    the floor (``dz > 0``) rather than sideways.

    A LIST-RETURNING ENTRY POINT (like zap_map / weffects / zapyourself:
    it writes state directly and returns the lines; the purity gate scans
    only PRODUCERS).  Returns ``(disclose, events)`` -- C's ``boolean``
    return is the disclosure flag weffects feeds to its learnwand tail.

    REACHABILITY (a C-fidelity fact, recorded not papered over): C's
    plain ``getdir`` (dozap 2667) binds only the 8 movement keys
    (``N_DIRS``, cmd.c 3470), so ``u.dz`` is 0 for a zap and zap_updown
    is DEAD CODE in stock C NetHack (its live callers are the up-down-
    aware ``getdir_up_down``, ``use_pick_axe2`` and the throw).  The port
    nonetheless lands it faithfully and threads a ``dz`` axis
    (ZapCommand.dz + use_wand's kwarg + step.py) so the arms are
    reachable and pinnable -- a deliberate, written divergence (the
    player-facing reach is WIDER than C's); C's semantics for every
    branch that IS reached stay byte-faithful.

    The arms, in C's order (keyed off the fine otyp through
    ``_otyp_name``, as C keys off ``obj->otyp``):

    - WAN_PROBING (3250-3276): the up arm says "You probe towards the
      %s." (``ceiling``) and early-returns; the down arm runs the
      ``bhitpile`` + ``zap_map`` pair (the landed walks; ``zap_map``
      owns the probing reveal + its learn_it tail) + "You probe beneath
      %s." (``surface``) + "Your probe reveals nothing." when nothing
      was found.
    - WAN_OPENING / SPE_KNOCK (3277-3303): a dormant skeleton (the named
      skip row below).
    - WAN_STRIKING / SPE_FORCE_BOLT (fall-through) + WAN_LOCKING /
      SPE_WIZARD_LOCK (3304-3368): the ``dz < 0`` striking falling-rock
      arm is LIVE (the ``rn2(3)`` gate + ``rnd(hard_helmet ? 2 : 6)``
      + ``losehp(Maybe_Half_Phys)`` + ``mksobj_at(ROCK)`` + the dknown
      write + ``stackobj``); the ``dz > 0`` trap arm is LIVE: striking +
      TRAPDOOR -> HOLE (the three shatter lines + ``tseen`` + ``dotrap``
      through ``traps._trigger_trap``), locking + HOLE -> TRAPDOOR (the
      two swirls lines + ``tseen``).
    - SPE_STONE_TO_FLESH (3369-3391): the "Blood drips on your %s." (up)
      + the "Blood %ss %s your %s." (down, the engrave / pool / lava /
      Levitation arms) -- LIVE.
    - the tails (3396-3422): ``dz > 0`` -> ``bhitpile`` + ``zap_map``
      (the ``map_zapped`` guard is C's own); the ``dz < 0`` hides_under
      arm is a named skip.

    SKIP: zap.c 3256-3273 -- needs mapseen -- the probing down arm's map-terrain half (update_mapseen_for / lastseentyp diff) + the display_binventory line (no inventory-display machinery)
    SKIP: zap.c 3279-3302 -- needs hole-trap -- the WAN_OPENING / SPE_KNOCK arm's openholdingtrap / openfallingtrap + stairway-walk + quest-ripple arms (the trap-holding machinery is unported)
    SKIP: zap.c 3312-3320 -- needs drawbridge -- the striking / locking drawbridge open / close / destroy arms
    SKIP: zap.c 3336-3337 -- needs utrap-type -- the closeholdingtrap arm (the port's stuck counter omits WHICH trap held him)
    SKIP: zap.c 3352 -- needs hole-trap -- the dotrap fall-through tail (the port's TRAP_EFFECTS has no HOLE fall; no Can_fall_thru / fall_through)
    SKIP: zap.c 3371 -- needs quests -- the Is_qstart disjunct of the stone-to-flesh gate (no quest levels; the air / water / Underwater gates read constantly FALSE -- the port has none)
    SKIP: zap.c 3411-3421 -- needs hiding -- the dz < 0 hides_under upward arm (no hideunder writer; the hero never hides under)
    """
    from .engrave import E_ENGRAVE, engr_at
    from .hacklib import is_blind
    from .types import TrapType, is_ice

    hero = world.hero
    pos = hero.pos
    events: List[Event] = []
    disclose = False
    map_zapped = False
    _otyp = _otyp_name(item)

    if _otyp == "WAN_PROBING":
        # C 3250-3276: the probing wand up / down.
        if dz < 0:
            from .throw import ceiling

            events.append(
                MessageEvent(
                    f"You probe towards the {ceiling(world.map.tile_at(pos).typ)}."
                )
            )
            return True, events
        # C 3258-3272: the down arm -- bhitpile first, then zap_map.
        from .throw import surface

        ptmp, _pEvents = bhitpile(world, item, pos[0], pos[1], dz, rng)
        events += _pEvents
        # C 3262: zap_map runs the map / probing reveal (the landed
        # entry point owns the learn_it tail); the update_mapseen_for /
        # lastseentyp diff (3256) + display_binventory (3272) are the
        # mapseen named skip.
        events += zap_map(world, pos, item, dz, rng)
        map_zapped = True
        events.append(MessageEvent(f"You probe beneath {surface(world, pos)}."))
        if not ptmp:
            events.append(MessageEvent("Your probe reveals nothing."))
        return True, events

    if _otyp in ("WAN_OPENING", "SPE_KNOCK"):
        # C 3277-3303: the knock / opening arm -- a skeleton (the named
        # skip row in the docstring): the stairway walk + the quest
        # ripple + openholdingtrap / openfallingtrap are unported, and
        # the port never asks a vertical direction for a zap.
        pass

    if _otyp in ("WAN_STRIKING", "SPE_FORCE_BOLT", "WAN_LOCKING", "SPE_WIZARD_LOCK"):
        striking = _otyp in ("WAN_STRIKING", "SPE_FORCE_BOLT")
        # C 3312-3320: the drawbridge arms -- named skips (the port
        # generates no drawbridges the arms could find).
        if striking and dz < 0 and _rn2(rng, 3):
            # C 3321-3334: the falling-rock arm.  The Is_airlevel /
            # Is_waterlevel / Underwater gates (3321-3323) read
            # constantly FALSE here (the port has no air / water levels
            # and is never underwater); the Is_qstart disjunct is the
            # quests named skip.
            from .display import newsym
            from .events import DiscoveryEvent
            from .invent import stackobj
            from .mkobj import mksobj_at
            from .objects import W_ARMH
            from .rules import apply_damage, apply_discovery
            from .throw import ceiling
            from .worn import hard_helmet, which_armor

            uarmh = which_armor(world, hero, W_ARMH)
            dmg = _rnd(rng, 2 if hard_helmet(uarmh) else 6)
            events.append(
                MessageEvent(
                    f"A rock is dislodged from the {ceiling(world.map.tile_at(pos).typ)}"
                    " and falls on your head."
                )
            )
            # C 3329: losehp(Maybe_Half_Phys(dmg), "falling rock", ...)
            # -- hack.h 1252's halve ROUNDS UP on odd damage.
            half = has_property(world, hero, Prop.HALF_PHDAM)
            events += apply_damage(
                world,
                hero.id,
                (dmg + 1) // 2 if half else dmg,
                DamageType.MELEE,
                "falling rock",
                rng=rng,
            )
            # C 3330-3332: mksobj_at(ROCK, init=FALSE) + xname (the dknown
            # side effect) + stackobj.  The port's xname is pure, so the
            # discovery rides the choke point directly (apply_discovery
            # is the single dknown writer and is idempotent).
            otmp = mksobj_at(
                world, rng, int(ObjType.ROCK), pos, world.lev, False, False
            )
            apply_discovery(
                world,
                DiscoveryEvent(
                    otyp=int(ObjType.ROCK),
                    item_id=otmp.id,
                    mark_known=True,
                    mark_encountered=True,
                ),
            )
            stackobj(world, otmp)
            newsym(world, pos)
        elif dz > 0:
            from .display import trap_at

            ttmp = trap_at(world, pos)
            if ttmp is not None:
                if striking and ttmp.trap_type == TrapType.TRAPDOOR:
                    # C 3338-3352: striking transforms a trapdoor into a
                    # hole.  (The closeholdingtrap arm above it, 3336, is
                    # the utrap-type named skip.)
                    if is_blind(hero) and not ttmp.seen:
                        events.append(MessageEvent("Something beneath you shatters."))
                    elif not ttmp.seen:
                        events.append(
                            MessageEvent("There's a trapdoor beneath you; it shatters.")
                        )
                    else:
                        events.append(
                            MessageEvent("The trapdoor beneath you shatters.")
                        )
                        disclose = True
                    # C 3348-3350: the conversion + tseen -- the entry
                    # point writes state directly, as zap_map does.
                    ttmp.trap_type = TrapType.HOLE
                    ttmp.seen = True
                    # C 3352: dotrap -- the hero might fall down the
                    # hole.  The port's trigger driver runs the trap's
                    # tail; TRAP_EFFECTS has no HOLE fall (no
                    # Can_fall_thru / fall_through -- the named skip).
                    from .rules import run_effects
                    from .traps import _trigger_trap

                    _v, _trEvents = run_effects(
                        world, _trigger_trap(world, ttmp, hero.id, rng), rng
                    )
                    events += _trEvents
                    from .display import newsym

                    newsym(world, pos)
                elif not striking and ttmp.trap_type == TrapType.HOLE:
                    # C 3353-3366: locking transforms a hole into a
                    # trapdoor.
                    ttmp.trap_type = TrapType.TRAPDOOR
                    if is_blind(hero) or not ttmp.seen:
                        events.append(
                            MessageEvent(
                                "Some {} swirls beneath you.".format(
                                    "frost"
                                    if is_ice(world.map.tile_at(pos).typ)
                                    else "dust"
                                )
                            )
                        )
                    else:
                        ttmp.seen = True
                        from .display import newsym

                        newsym(world, pos)
                        events.append(MessageEvent("A trapdoor appears beneath you."))
                        disclose = True

    if _otyp == "SPE_STONE_TO_FLESH":
        # C 3369-3391: the blood lines.  The Is_airlevel / Is_waterlevel
        # / Underwater gates read constantly FALSE (no air / water
        # levels, never underwater); the Is_qstart disjunct is the
        # quests named skip.
        if dz < 0:
            events.append(MessageEvent("Blood drips on your face."))
        elif dz > 0 and not world.items_at(pos):
            # C 3375: !OBJ_AT -- the engraving check (3380-3381): a
            # plain ENGRAVE square suppresses the line.
            ep = engr_at(world.map, pos[0], pos[1])
            if not (ep is not None and ep.type == E_ENGRAVE):
                typ = world.map.tile_at(pos).typ
                if is_pool(typ) or is_ice(typ):
                    events.append(MessageEvent("Nothing happens."))
                else:
                    # C 3385-3388: makeplural(body_part(FOOT)) is always
                    # "feet" (the human hero).
                    events.append(
                        MessageEvent(
                            "Blood {} {} your feet.".format(
                                "boils" if is_lava(typ) else "pools",
                                (
                                    "beneath"
                                    if has_property(world, hero, Prop.LEVITATION)
                                    else "at"
                                ),
                            )
                        )
                    )

    # C 3396-3422: the tails.
    if dz > 0:
        _hit, _tEvents = bhitpile(world, item, pos[0], pos[1], dz, rng)
        events += _tEvents
        if not map_zapped:
            events += zap_map(world, pos, item, dz, rng)
    # C 3405-3422: the dz < 0 hides_under upward arm -- named skip (the
    # hiding row; no hideunder writer, the hero never hides under).

    return disclose, events


def weffects(
    world: World, item: Item, dx: int, dy: int, dz: int = 0, rng=None
) -> List[Event]:
    """C: weffects (zap.c 3444-3490) -- the wand / spell effect dispatch.

    A LIST-RETURNING ENTRY POINT (like zapyourself / bhitm / use_wand;
    the purity gate scans only PRODUCERS, so this stays outside it).
    C keys the dispatch off ``objects[otyp].oc_dir``; the port reads
    the same table row through ``object_type(item.otyp).dir`` (the
    NODIR / IMMEDIATE / RAY constants of core.objects).

    Dispatch, in C's order:

    1. ``exercise(A_WIS, True)`` FIRST (C 3450) -- one rn2(19) draw per
       call (the AVAL cap / the polymorph gate may return first).
    2. the steed arm (C 3451-3453): ``u.usteed`` and the row is not
       NODIR and ``dx == dy == 0`` and ``dz > 0`` -> ``zap_steed``;
       its True result sets ``disclose``.  (``dz`` rides the
       ``ZapCommand.dz`` field since H1b-2c-iv.)
    3. the IMMEDIATE arm (C 3454-3465): ``zapsetup()``; swallowed ->
       ``bhitm(ustuck)``; ``dz`` -> ``zap_updown`` (LANDED, H1b-2c-iv);
       else the beam.  The beam half stays the
       C-shaped ``_zap_beam`` walk (H1b-2c-ii: the full ``bhit``
       ZAPPED_WAND walk); ``zapwrapup()`` rides the tail.
    4. the NODIR arm (C 3467-3468): ``zapnodir(item)`` -- ``disclose``
       stays False (zapnodir owns its own disclosure tail).
    5. the RAY arm (C 3470-3483): ``ubuzz(BZ_U_WAND(...), 6)`` (the
       magic-missile wand fires 2 dice); ``disclose = True``.  (SPE_DIG
       -> ``zap_dig`` stays a named skip; the SPELL branch
       ``ubuzz(BZ_U_SPELL(...), ulevel/2 + 1)`` stays in spells.py --
       C's spelleffects builds a pseudo-object and calls weffects, the
       port keeps the split.)

    The disclosure tail (C 3484-3488): ``disclose`` -> ``learnwand``
    plus ``more_experienced(0, 10)`` when ``was_unkn`` (C's
    ``!objects[otyp].oc_name_known``; the port reads
    ``item.otyp not in world.obj_tables.name_known``).

    SKIP: zap.c 3473-3474 -- needs zap-dig -- the WAN_DIGGING / SPE_DIG arm's zap_dig call (the digging beam; dig.py has no zap_dig)
    """
    from .objects import IMMEDIATE, NODIR

    caster = world.hero
    events: List[Event] = []
    was_unkn = bool(item.otyp) and item.otyp not in world.obj_tables.name_known
    disclose = False

    # C 3450: every zap exercises wisdom (one rn2(19) draw per call).
    events.extend(exercise(world, A_WIS, True, rng))

    _otyp = _otyp_name(item)
    odir = _wand_dir(item, _otyp)

    if (
        you(caster).usteed is not None
        and odir != NODIR
        and dx == 0
        and dy == 0
        and dz > 0
    ):
        # C 3451-3453: the steed arm.
        _steedhit, _sev = zap_steed(world, item, rng)
        events.extend(_sev)
        disclose = _steedhit
    elif odir == IMMEDIATE:
        # C 3454-3465: the IMMEDIATE arm.
        zapsetup(world)
        if you(caster).uswallow:
            ustuck_id = you(caster).ustuck
            ustuck = world.actors.get(ustuck_id) if ustuck_id else None
            if ustuck is not None:
                _ret, _bev = bhitm(world, ustuck, item, rng)
                events.extend(_bev)
        elif dz:
            # C 3459-3460: the up/down arm (H1b-2c-iv: zap_updown is
            # LANDED; the port threads dz so the arm is reachable --
            # C's plain getdir never sets it, the reachability note in
            # zap_updown's docstring).
            _disclose, _updownEv = zap_updown(world, item, dz, rng)
            events.extend(_updownEv)
            disclose = disclose or _disclose
        else:
            _wt = item.wand_type
            _dir = _direction(dx, dy)
            if _wt in NONE_WANDS and _dir is not None:
                # C: opening / locking / probing walk with no registry
                # effect of their own -- opening / locking's whole
                # weffects half is bhit's DOOR arm (4070-4089 ->
                # lock.doorlock) and probing's is the per-square
                # zap_map (3933-3938) inside the walk (bhitm's opening
                # / locking / knock / probing arms are the trap-holding
                # / boxlock / saddle / container machinery, H2 named
                # skips).  The effect is None: _zap_beam guards the
                # registry call.
                spec = ZapSpec(
                    effect=cast(ZapEffect, NONE_EFFECT),
                    power=0,
                    source=item,
                    noun="bolt",
                )
                events.extend(_zap_beam(world, caster.id, _dir, spec, rng))
            elif _wt in WAND_ZAPS and _dir is not None:
                effect, power = WAND_ZAPS[_wt]
                spec = ZapSpec(effect=effect, power=power, source=item, noun="bolt")
                events.extend(_zap_beam(world, caster.id, _dir, spec, rng))
        events.extend(zapwrapup(world))
    elif odir == NODIR:
        # C 3467-3468: the NODIR arm (zapnodir owns its disclosure).
        events.extend(zapnodir(world, item, rng))
    else:
        # C 3470-3483: the RAY arm.
        if _otyp in ("WAN_DIGGING", "SPE_DIG"):
            # SKIP: zap.c 3473-3474 -- needs zap-dig -- the zap_dig call (the digging beam)
            pass
        else:
            if item.otyp in WAND_RAY_ZAPS:
                # C 3477-3479: the fine-otyp dispatch (the magic-missile
                # wand fires 2 dice, every other ray wand 6).
                effect, power = WAND_RAY_ZAPS[item.otyp]
            elif item.wand_type in WAND_ZAPS:
                effect, power = WAND_ZAPS[item.wand_type]
            else:
                effect, power = None, 0
            if effect is not None:
                spec = ZapSpec(effect=effect, power=power, source=item, noun="bolt")
                events.extend(
                    ubuzz(
                        world,
                        caster.id,
                        bz_u_wand(_ZT_DIGIT.get(effect, 8)),
                        power,
                        _direction(dx, dy) if (dx or dy) else None,
                        spec,
                        rng,
                    )
                )
        disclose = True

    # C 3484-3488: the disclosure tail.
    if disclose:
        learnwand(world, item)
        if was_unkn:
            from .experience import more_experienced

            more_experienced(world, 0, 10)
    return events


def _direction(dx: int, dy: int) -> Optional[Direction]:
    """The Direction whose delta is (dx, dy), or None when no member
    matches (C's u.dx / u.dy pair -> the port's Direction enum)."""
    for direction in Direction:
        if direction.delta == (dx, dy):
            return direction
    return None


def use_wand(
    world: World,
    caster_id: str,
    wand_type: WandType,
    direction: Direction,
    rng,
    dz: int = 0,
) -> List[Event]:
    """C: dozap() -> zappable() -> weffects(): fire a wand of
    `wand_type` in `direction` and return the events.

    Caster-side differences (kept here, not in the effect): the wand's
    power (C weffects: `ubuzz(BZ_U_WAND(...), 6)` -- six d6 dice, the
    WAND_ZAPS table) and the discharge consuming a charge even when
    the bolt hits a wall (C: useup in dozap after weffects).

    The beam itself now runs through ``weffects`` (H1b-2c-i): the
    leading ``exercise(A_WIS, True)`` draw + the disclosure tail
    (``learnwand`` + ``more_experienced``) are C's, so every use_wand
    pin re-grounds with one extra leading draw (the WIS exercise).
    The engine split stays C's own (decision 7): a RAY wand runs on
    ``dobuzz`` (the real walk, an effect-yielding producer PLAN-ZAP-
    PURE drives with ``run_effects``); an IMMEDIATE wand stays on the
    reduced ``_zap_immediate`` walk, byte-identical to the pre-phase-B
    beam."""
    caster = world.actors[caster_id]
    wand = _find_wand(caster, wand_type)
    if wand is None:
        name = wand_type.name.lower().replace("_", " ")
        return [MessageEvent(f"You don't have a charged {name} wand.")]

    # C: the discharge happens -- a charge is consumed even when the
    # bolt hits a wall (C: consume_obj_charge), and the last charge
    # takes the wand with it (C: useup)
    consume_obj_charge(world, caster_id, wand)
    if wand.spe <= 0:
        useup(world, caster_id, wand)

    if wand_type not in WAND_ZAPS and wand_type not in NONE_WANDS:
        # The wand's case has no ported effect yet (C: the remaining
        # weffects() / bhitm() cases -- make invisible / slow / speed /
        # probing / digging / nothing); each stays a named skip in the
        # module it lands with (bhitm / zapnodir).  The opening /
        # locking / striking wands DO walk (H1b-2c-ii: bhit's door arm
        # through _zap_beam).
        name = wand_type.name.lower().replace("_", " ")
        return [MessageEvent(f"The {name} wand does nothing.")]

    dx, dy = direction.delta
    return weffects(world, wand, dx, dy, dz, rng)
