"""Monsters that throw (port of src/mthrowu.c; PLAN-THROW.md phase G).

The monster half of the throwing wave: `thrwmu` decides, `monshoot`
announces and loops, `monmulti` counts the volley, `m_throw` flies the
missile square by square, `thitu` resolves the hit on the hero and
`drop_throw` lands the missile.

  SKIP: mthrowu.c 180-181 — needs shop-shipobj — the ``ship_object`` down-gate of the landing (the shop's ship half is unported)
  SKIP: mthrowu.c 188-190 — needs passive-objects — the ``passive_obj`` landing call (no passive-object effects)

Function map (the C spans are mthrowu.c's; the eleven deferred
functions of PLAN-THROW.md §1.2 name their owning waves):

- ``thitu`` (74-155): the hero is hit -- ``u.uac + tlev <= rnd(20)``
  the differential, the miss / "almost hit" / hit lines, ``losehp`` as
  a DamageEvent;
- ``drop_throw`` (161-196): the landing -- the pie / venom / hit-egg /
  mulch breakage, flooreffects, place_object, stackobj;
- ``monmulti`` (200-258): the volley count (lord / prince / mplayer,
  elven gear, the launcher spe, ``rnd(multishot)``);
- ``monshoot`` (261-314): the "The Goblin throws a dagger!" line and
  the volley loop;
  SKIP: mthrowu.c 277-291 — needs vision — the ``canseemon`` gate of the announce line + the ``gm.m_shot`` bookkeeping (the module's no-vision-gating rule: the line is always spoken);
- ``m_throw`` (571-845): the flight -- the pack removal / split, the
  cursed / greased slip (622-637, phase H item 4), the per-tile
  ``ohitmon`` stop (Wave 66), the hero branch, ``thitu``, ``drop_throw``;
- ``ohitmon`` (320-502), Wave 66: the monster-target missile stop --
  the ``5 + find_mac + omon_adj`` to-hit (the marcher-gated m_lev
  bonus and artifact ``spec_abon`` rows below), the miss / potion /
  damage arms, the ``rnd(20)`` die, the venom wake, the silver and
  acid-venom lines, the poison / petrification / blinding arms (rows
  below), the death line, and the ``drop_throw`` landing (the
  ``range == -1`` re-free arm is the rolling-boulder dead code);
- ``m_useup`` / ``m_useupall`` (1161-1170 / 1153-1158): the pack
  consumption;
- ``m_carrying`` (1404-1414): does this monster carry that otyp?;
- ``m_has_launcher_and_ammo`` (57-70);
- ``spitmu`` (1267-1271) / ``spitmm`` (1015-1077), phase H item 1 (+
  the Wave-66 monster-target half): the spit -- the venom build, the
  ``rn2(BOLT_LIM - dist)`` gate and ``m_throw``; the ``mtarg`` arm
  (C's ``gm.mtarget``, the mhitm AT_SPIT caller) aims at the monster
  and the flight stops at it through ``ohitmon``;
- ``return_from_mtoss`` (849-965), phase H item 3: the monster's
  tethered-aklys return flight -- the ``rn2(100)`` journey, the catch
  / miss-return arms (the ``rn2(2)`` + ``rnd(3)`` self-damage), the
  loud-snap fail arm and the notcaught floor chain;
- ``linedup`` (1329-1373) and ``m_lined_up`` / ``lined_up``
  (1375-1401) -- including the Upolyd-concealment arm (1385-1389,
  Wave 140: the polymorphed hero is NOT lined up on a 24/25 roll;
  ``u.uundetected`` / ``U_AP_TYPE`` stay named skips -- no hero
  disguise / undetect state in the port);
  the ``linedup_callback`` predicate (1294-1327) and
  the ``blocking_terrain`` predicate (1281-1288) live in
  ``core.bhit`` -- the one home (phase A item 3, C has it twice);
- ``thrwmu`` (1173-1264): the decision -- wield if needed,
  ``select_rwep``, the polearm thrust, the throw-and-return range,
  ``lined_up``, ``monshoot``;
- ``breamm`` (1092-1150) / ``breamu`` (1274-1278), PLAN-BREATH phase
  E (+ the Wave 64 monster-target half): the breath decision --
  ``m_lined_up`` -> ``mcan`` (the cough
  line, ``Deaf``-gated: no deaf state in the port, the cough is
  always spoken) -> the seen-resistance short-circuit (returns
  ``M_ATTK_HIT`` WITHOUT breathing -- C 1113-1115 -- and C-gated on
  ``utarget``: a monster-target breath NEVER checks it) ->
  ``!mspec_used and rn2(3)`` -> ``BZ_VALID_ADTYP`` -> the "X breathes
  <name>!" line (``canseemon``-gated in C; the module's no-vision-
  gating rule speaks it) -> ``dobuzz(bz_m_breath(...), mattk.damn,
  ...)`` -> ``nomul(0)`` (``core.hack.nomul_zero``, Wave 227) ->
  ``mspec_used = 8 + rn2(18)``, ``+rnd(20)`` for sleep breath at the
  hero (C 1131-1134's ``!utarget`` arm short-circuits: a
  monster-target breath spends NO cooldown draw and sets no cooldown);
  the pet-hunger arm (1138-1144) is the Wave-94 arm (SKIP_AUDIT §1 #4,
  now landed) and the ``impossible`` arm (1145) is unreachable (every
  ``Attack`` the table holds passes ``BZ_VALID_ADTYP``);
- ``select_rwep`` (weapon.c 533-676) and ``mon_wield_item``
  (weapon.c 801-934): the two fill-ins of core.weapon's stubs, here
  because their only callers are in this file (PLAN-THROW.md §3.10);
  ``Monster.weapon_check`` is the C field they read and write.

Deferred, named (PLAN-THROW.md §1.2 / §5; Wave 100 marked every span
against C -- ``mwepgone`` is weapon.c 938 and ``possibly_unwield`` is
weapon.c 747, NOT mon.c as the prose claimed):

  SKIP: mthrowu.c 968-1012 — needs monster-targets — ``thrwmm``, the monster-target decision of mhitm.c 396 (the flight itself now stops at the target through ``ohitmon``; the decision needs ``select_rwep`` / ``lined_up`` against a MONSTER target, the mhitm wave)
  SKIP: mthrowu.c 505-529 — needs poly — ``ucatchgem`` (the hero cannot catch, §5.9: the unicorn polyform gate)
  SKIP: mthrowu.c 532-550 — needs hero-catch — ``u_catch_thrown_obj`` (the hero cannot catch, §5.9: no freehand / catch-chance state)
  SKIP: mthrowu.c 1416-1495 — needs ironbars — ``hit_bars`` (no IRONBARS terrain, §5.10)
  SKIP: mthrowu.c 1498-1559 — needs ironbars — ``hits_bars`` (the MT_FLIGHTCHECK 562-566 arm is dead with it, and with it m_throw's 798 ``forcehit`` die)
  (Wave 248: ``mwepgone`` (weapon.c 938-946) and ``possibly_unwield``
  (weapon.c 746-795) LANDED here -- next to ``setmnotwielded``, the
  one home of the wielded-slot writers.  ``possibly_unwield``'s
  ``!AT_WEAP`` drop arm (weapon.c 761-777) stays a row: it needs
  ``distant_name`` / ``bypass_obj``; its own docstring carries the
  ``SKIP: weapon.c 761-777`` marker.  C's arm 2 (the stolen-weapon
  case) is unrepresentable -- the wielded state IS the ``W_WEP`` scan.)

(``setmnotwielded`` is PORTED -- the module's own helper (mthrowu.c
607's call site) rides ``wield.setuwep``; the prose's "mon.c wave" list
was stale for it.  ``breamm`` / ``breamu`` LANDED with PLAN-BREATH
phase E, above;
``select_hwep`` LANDED with Wave 65 and ``ohitmon`` / the
monster-target ``spitmm`` half with Wave 66, below.)

The two mutation channels (PLAN-THROW.md decision 5), exactly as
core.throw uses them: item movement (splitobj / freeinv / useup /
place_object / stackobj) through core.invent + core.mkobj, the single
writers; hit-points and statuses out as DamageEvent / StatusEvent
intents, applied by rules.process_events (step routes the monster turn
through it -- the mhitu producer pattern).

PLAN-MHITM-PURE.md phase 4: the ranged producers -- ``breamm`` /
``breamu``, ``spitmm`` / ``spitmu``, ``m_throw``, ``ohitmon``,
``monshoot``, ``thrwmu`` and ``return_from_mtoss`` -- are
EFFECT-YIELDING GENERATORS (the mhitm generator protocol): they yield
intent batches (messages, DamageEvent, StatusEvent, CooldownEvent,
WieldEvent, MonsterStoneEvent) and the driver
(``core.rules.run_effects``) applies each batch before the producer
resumes.  ``mhitm.mattackm`` delegating with ``yield from`` is the
same protocol.  The item-movement channel above (freeinv / splitobj /
delobj / place_object / stackobj / addinv / setuwep, the venom's
``mksobj``) stays a direct write through the single writers -- the one
remaining write of the arm, named.

Deliberate divergences (PLAN-THROW.md §5 + phase G's own):

- **The flight walks here, not on ``core.bhit``.**  C's ``m_throw`` is
  its own loop (673-826): the per-tile monster branch calls ``ohitmon``
  (Wave 66 -- the stop is live), the hero branch resolves in place,
  and the stop test is C's ``MT_FLIGHTCHECK`` macro (552-569: edge /
  wall / closed door / bars / sink), not ``bhit``'s ZAP_POS walk.  The
  two walkers agree on the wall / door / edge stops and differ on
  monsters and sinks by design.
- **Monster-vs-monster landed (Wave 66).**  A monster's missile stops
  at another monster through ``ohitmon`` (C 679-686: a nonzero return
  ends the flight, a FALSE return -- the miss with range left -- keeps
  it going); the hero branch is unchanged.
  SKIP: mthrowu.c 680-683 — needs shades — the ``shade_miss`` pass-through (no shade rows in the subset).
- **The tether landed** (§5.8, phase H item 3): a monster's WIELDED
  aklys flies home through ``return_from_mtoss`` (the throw-and-return
  RANGE gate of thrwmu 1241-1246 was already ported); an UNWIELDED
  ARWEP weapon is thrown and stays thrown (C's own ``tethered_weapon``
  gate: ``obj == MON_WEP(mon)``).  The tether's display flight
  (``tmp_at(DISP_TETHER, …)`` / BACKTRACK, 650-671) is §5.1's no-op.
- **The slip landed** (622-637, phase H item 4): a cursed or greased
  missile rolls ``rn2(7)`` once per ``m_throw`` call -- the verbose
  slip line (C gates it on ``canseemon`` AND ``flags.verbose``; the
  port speaks it unconditionally, the module's no-vision-gating rule
  -- ``monshoot``'s own line has no gate either), the ``rn2(3) - 1``
  pair, and the (0, 0) pair landing at the monster's feet via
  ``drop_throw``.  The hero's ``throwit`` has the same roll at
  dothrow.c 1528-1549 (the two spans differ: the hero's mutates
  ``u.dx/dy/dz`` and sets ``impaired``; the monster's re-aims and
  may land at once -- neither is a shared helper in C, so neither
  is one here).
- **No vision gating on the lines** (C's ``canseemon`` / ``cansee`` /
  ``mesg_given`` display state): the monster is assumed to see the
  hero when ``lined_up`` says the line is clear -- the runtime has no
  per-monster sight beyond ``m_can_see_u``.  ``monshoot``'s line is
  therefore always spoken (C gates it on ``canseemon``).
- **The ``nomul(0)`` calls are live** (C 688-689, 1058, 1127, 1263):
  `core.hack.nomul_zero` (the wake intent + the occupation stop +
  the counter zero; the real `World.multi` landed in Wave 230).
- **The remembered hero position**: the monster's ``mux`` / ``muy``
  (Monster.mux / Monster.muy, Wave 233) is the real memory now, and
  the URETREATING roll (mthrowu.c 1255-1259, Wave 235) reads it with
  the hero's previous square (``u.ux0`` / ``u.uy0``).  The other
  mthrowu ``mux``/``muy`` reads (1242 the autoreturn range, the
  ``lined_up`` shape) still read ``hero.pos`` -- the standing
  divergence.  The Upolyd-concealment arm's hero-disguise disjuncts
  (1386-1387) landed with the ``hero-disguise`` state, Wave 287.
- **``thitu``'s specials reduce**: the acid-resistance and
  silver-sears lines (no resistances yet -- the damage itself still
  applies), the ``potionhit`` arm (live -- a potion thrown at the hero
  is consumed), the stone-egg petrification (no
  stoning), the poison arm (``Item`` has no ``opoisoned``) -- all
  named, never silent.
  SKIP: mthrowu.c 123 — needs resistances — the acid-resistance "doesn't seem to hurt" line + ``monstseesu`` (the damage itself still applies)
  SKIP: mthrowu.c 126-131 — needs rock-throwers — the ``stone_missile`` + ``passes_rocks`` harmless-pass-through line (no rock throwers in the subset)
  (the ``potionhit`` arm, mthrowu.c 133-135, is live -- the scatter
  case: a potion propelled by an explosion hits the hero)
  SKIP: mthrowu.c 137-142 — needs resistances — the silver-sears line + ``exercise`` (no Hate_silver read; the damage itself still applies)
  The blinding-venom arm (m_throw 755-778:
  the ``rnd(25)`` blindinc + the StatusEvent) landed with phase H
  (spit); the can_blnd visor / blindfold reads reduce to the hero
  (the props wave).
- **``passive_obj`` / ``ship_object`` / ``Maybe_Half_Phys``** are
  named skips (no passive-object effects; ``shk.c``'s ship_object is
  still unported although the shop itself landed with Wave 5's 4a-4d;
  no half-damage rounding); C's ``stone_missile`` rock-passes arm
  keeps C's shape with the port's ``passes_rocks`` question answered
  False (no rock throwers in the demo).
"""

from __future__ import annotations

from typing import Dict, Generator, List, Optional, Tuple

from . import invent, mkobj, wield, weapon
from .bhit import blocking_terrain  # C has it twice; one home (bhit.py)
from .events import (
    CooldownEvent,
    DamageEvent,
    EdogEvent,
    Event,
    MessageEvent,
    StatusEvent,
    WieldEvent,
)
from .hack import nomul_zero
from .hacklib import dist2, distmin, is_blind, sgn
from .hacklib_inflection import an, makeplural
from .rules import is_polymorphed  # C: Upolyd (the computed form-row read)
from .mondata import (
    M_SEEN_REFL,
    attacktype,
    bigmonst,
    cvt_adtyp_to_mseenres,
    hates_silver,
    is_animal,
    is_elf,
    is_giant,
    is_gnome,
    is_lord,
    is_mplayer,
    is_orc,
    is_prince,
    m_seenres,
    mindless,
    resists_ston,
    strongmonst,
    throws_rocks,
    touch_petrifies,
)
from .mondata import (  # ohitmon's named-skip / live arms (Wave 66)
    passes_rocks,
    resists_acid,
    resists_poison,
)
from .mondata_data import PM_BALROG
from .monst_defs import (
    AD_ACID,
    AD_COLD,
    AD_DISN,
    AD_DRST,
    AD_ELEC,
    AD_FIRE,
    AD_MAGM,
    AD_SLEE,
    AT_WEAP,
    DmgType,
    MapAppearance,
    S_KOP,
    PerMonst,
)
from .objects import OBJECTS, Material, ObjClass, ObjType, Skill, W_ARMS, W_ARMG, W_WEP
from .types import (  # noqa: F401  (DamageType is ohitmon's arm key)
    DamageType,
    Direction,
    Item,
    Monster,
    Pos,
    TerrainType,
    World,
    ZapEffect,
    is_obstructed,
)
from .vision import clear_path
from .worn import find_mac, which_armor, uac
from .zap import ZapSpec, breath_name, bz_m_breath, bz_ofs_ad, bz_valid_adtyp, dobuzz

O = ObjType  # noqa: E741 -- short alias for table lookups

# C: M_ATTK_HIT / M_ATTK_MISS (mhitu.c's sum[i] results; the breamm
# return contract).  core.mhitu owns the names for the melee side --
# imported locally there, the constants are spelled out here (same
# values, no import cycle: mhitu imports this module lazily).
M_ATTK_MISS = 0
M_ATTK_HIT = 1


# ------------------------------------------------------------
# The C roll shapes (the throw.py adapter pattern)
# ------------------------------------------------------------


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return rng.randint(1, n)


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1."""
    return rng.randint(0, n - 1)


class _RngLike:
    """Adapt the runtime ``randint`` rng to ``core.weapon``'s RngLike
    (dmgval's base die) -- every draw falls through to the same stream
    the module already rolls."""

    def __init__(self, rng):
        self._r = rng

    def rnd(self, n: int) -> int:
        return self._r.randint(1, n)

    def rn2(self, n: int) -> int:
        return self._r.randint(0, n - 1)

    def d(self, n: int, x: int) -> int:
        return sum(self._r.randint(1, x) for _ in range(n))


class _NoDrawRng:
    """C: mksobj(otyp, TRUE, FALSE) rolls nothing (init=False; the
    venom rows are VENOM_CLASS with no init arm), so the build takes a
    stand-in that ASSERTS the no-draw rule: any draw here means a C
    divergence nobody documented."""

    def rn1(self, x: int, y: int) -> int:
        raise AssertionError("the venom build must not draw")

    def rn2(self, x: int) -> int:
        raise AssertionError("the venom build must not draw")

    def rnd(self, x: int) -> int:
        raise AssertionError("the venom build must not draw")


def mon_wielded(world: World, mon: Monster) -> Optional[Item]:
    """C: MON_WEP(mtmp) -- the wielded weapon: the ``W_WEP`` inventory
    scan (PLAN-DROP.md decision 2 -- one mechanism for hero and
    monsters; ``which_armor`` IS C's MON_WEP over the pack)."""
    return which_armor(world, mon, W_WEP)


def mwelded(world: World, mon: Monster, item: Item) -> bool:
    """C: mwelded -- the wielded weapon is welded to the hand;
    ``wield.welded`` is the port's one home for the predicate."""
    return wield.welded(world, mon, item)


def setmnotwielded(world: World, mon: Monster, item: Item) -> None:
    """C: setmnotwielded -- the monster stops wielding ``item`` (its
    ``W_WEP`` bit clears; the slot empties by construction)."""
    if item is not None and item.owornmask & W_WEP:
        wield.setuwep(world, mon, None)


def possibly_unwield(world: World, mon: Monster, polyspot: bool = False) -> None:
    """C: possibly_unwield (weapon.c 746-795) -- called after a monster
    is robbed / polymorphed / its weapon stolen.  The live subset:
    arm 1 (no weapon -> return), arm 2 (the weapon left the pack ->
    clear the slot + ``NEED_WEAPON``) and the C 792-793 tail (the
    weapon is fine but the monster may still want a different one).

    C's arm 2 (``MON_NOWEP`` + ``NEED_WEAPON`` when the wielded object
    is no longer in ``minvent``) is UNREPRESENTABLE in the port: the
    wielded state IS the ``W_WEP`` inventory scan (``mon_wielded``), so
    an object that left the pack is simply not wielded -- the scan
    finds nothing and arm 1 answers.  The arm is kept as a comment.

    C's arm 3 (the ``!AT_WEAP`` drop ladder, weapon.c 761-777: drop the
    weapon on the floor with the "drops" line) is a NAMED SKIP -- it
    needs ``distant_name`` / ``bypass_obj``, neither of which exists in
    the port yet.
    SKIP: weapon.c 761-777 — needs unwield-states — ``possibly_unwield``'s ``!AT_WEAP`` drop arm (the floor-drop ladder needs ``distant_name`` / ``bypass_obj``)
    """
    mw_tmp = mon_wielded(world, mon)  # C 751: MON_WEP(mon)
    if mw_tmp is None:
        return  # C 751-752: arm 1
    # C 753-760: the minvent scan + arm 2 -- unrepresentable (see above)
    if mon.mdata is not None and not attacktype(mon.mdata, AT_WEAP):
        # C 761-777: arm 3 -- the !AT_WEAP drop ladder -- NAMED SKIP
        return
    # C 792-793: the tail
    if not (
        mwelded(world, mon, mw_tmp) and mon.weapon_check == weapon.NO_WEAPON_WANTED
    ):
        mon.weapon_check = weapon.NEED_WEAPON


def mwepgone(world: World, mon: Monster) -> None:
    """C: mwepgone (weapon.c 938-946) -- force a monster to stop
    wielding its current weapon: ``setmnotwielded`` + ``NEED_WEAPON``.
    The port's live subset is the whole function (no artifacts, no
    vision gate)."""
    mwep = mon_wielded(world, mon)  # C 940: MON_WEP(mon)
    if mwep is not None:
        setmnotwielded(world, mon, mwep)  # C 943
        mon.weapon_check = weapon.NEED_WEAPON  # C 944


# ------------------------------------------------------------
# The pack helpers (C: mthrowu.c 1153-1170, 1404-1414)
# ------------------------------------------------------------


def m_carrying(mon: Monster, otyp: int) -> Optional[Item]:
    """C: m_carrying (mthrowu.c 1404-1414): the first item of type
    ``otyp`` in the pack, or None."""
    for it in mon.inventory:
        if int(it.otyp) == otyp:
            return it
    return None


def m_useup(world: World, mon: Monster, obj: Item) -> None:
    """C: m_useup (mthrowu.c 1161-1170): one instance off the pack --
    a stack loses one (and its weight), a lone item goes whole."""
    if obj.quan > 1:
        obj.quan -= 1
        obj.owt = mkobj.weight(world, obj)
    else:
        m_useupall(world, mon, obj)


def m_useupall(world: World, mon: Monster, obj: Item) -> None:
    """C: m_useupall (mthrowu.c 1153-1158): remove from the pack and
    free -- pyhack's ``invent.delobj`` carries both halves (the
    setnotworn + freeinv + obfree chain, PLAN-INVENT A)."""
    invent.delobj(world, obj.id)


def m_has_launcher_and_ammo(world: World, mon: Monster) -> bool:
    """C: m_has_launcher_and_ammo (mthrowu.c 57-70): the wielded
    weapon is a launcher AND the pack holds matching ammo."""
    mwep = mon_wielded(world, mon)
    if mwep is not None and weapon.is_launcher(mwep):
        for it in mon.inventory:
            if weapon.ammo_and_launcher(it, mwep):
                return True
    return False


# ------------------------------------------------------------
# The line test (C: mthrowu.c 1329-1401)
# ------------------------------------------------------------


def linedup(world: World, from_pos: Pos, to_pos: Pos) -> bool:
    """C: linedup (mthrowu.c 1329-1373), the hero-target shape: is
    ``to_pos`` on a straight / diagonal line from ``from_pos`` within
    BOLT_LIM, with a clear line of sight (the ``u_at(ax, ay) ?
    couldsee(bx, by)`` arm -- C's couldsee of the TARGET square; the
    runtime's raw line-of-sight query is ``clear_path``).

    The boulder-handling arms (1354-1370) and C's couldsee-of-the-
    target arm (1351-1352) are named skips below; no boulders lie on
    the generated floor, and the ``rn2(2 + boulderspots)`` draw they
    would spend never fires.
    SKIP: mthrowu.c 1356-1370 — needs boulders — the boulder-handling arms (no boulders on the generated floor; the ``rn2(2 + boulderspots)`` draw never fires)
    SKIP: mthrowu.c 1351-1352 — needs vision — C's couldsee-of-the-target arm of the sight test (the port's ``clear_path`` covers every shape; no per-actor knowledge state)
    ``blocking_terrain`` is C's own
    (1281-1288) and ``core.bhit`` owns its one home."""
    tbx = to_pos[0] - from_pos[0]
    tby = to_pos[1] - from_pos[1]
    if not tbx and not tby:
        # C 1345-1346: a monster "thinks" the hero is on its own
        # square -- no throw
        return False
    # C 1349-1350: straight line, orthogonal or diagonal, within
    # BOLT_LIM (C's distmin of the delta vs the origin)
    if (not tbx or not tby or abs(tbx) == abs(tby)) and distmin(
        (tbx, tby), (0, 0)
    ) < weapon.BOLT_LIM:
        return clear_path(world, from_pos, to_pos)
    return False


def _uretreating(world: World, mon: Monster) -> bool:
    """C: URETREATING(x, y) (mthrowu.c 18-19) --
    ``distmin(u.ux, u.uy, x, y) > distmin(u.ux0, u.uy0, x, y)``: the
    hero is FARTHER from the monster than he was before his last move.
    ``u.ux0``/``u.uy0`` are the hero's previous square (core.types.You,
    written by core.step._do_move -- C's hack.c 2780).  DRAW-FREE."""
    from .types import you

    hero = world.hero
    prev = (you(hero).ux0, you(hero).uy0)
    return distmin(hero.pos, mon.pos) > distmin(prev, mon.pos)


def _hero_concealed(world: World) -> bool:
    """C: mthrowu.c 1386-1387 -- the Upolyd-concealment disjunct tail:

        u.uundetected || (U_AP_TYPE != M_AP_NOTHING
                          && U_AP_TYPE != M_AP_MONSTER)

    a hiding hero, or a hero disguised as something that is not a
    monster (the mimic-hero object / furniture disguise), is
    concealed.  Draw-free; evaluated only on the ``rn2(25) == 0``
    roll (C's ``&&`` chain)."""
    from .types import you

    hero = world.hero
    return you(hero).uundetected or hero.m_ap_type not in (
        int(MapAppearance.M_AP_NOTHING),
        int(MapAppearance.M_AP_MONSTER),
    )


def m_lined_up(world: World, mon: Monster, rng=None) -> bool:
    """C: lined_up (mthrowu.c 1397-1401) over the
    staticfn ``m_lined_up`` 1375-1393: is this monster in position to
    use a ranged attack on the hero?  The ``mux`` / ``muy`` read is the
    LIVE hero position (§5.13).  The Upolyd-concealment arm (C
    1384-1388, Wave 140): a POLYMORPHED hero is NOT lined up on a
    ``rn2(25)`` roll -- the hero concealment "trumps monst awareness".
    The ``rng`` parameter carries that die; a caller WITHOUT an rng
    (the draw-free search hook, monmove's ``_in_line``) answers the
    arm FALSE (always lined up -- the no-die reading).  The hero-
    disguise disjuncts (C 1386-1387, Wave 287) are live: a hiding
    hero (``You.uundetected``) or a non-monster disguise
    (``Monster.m_ap_type`` != M_AP_NOTHING / M_AP_MONSTER) conceals
    the hero on the ``rn2(25) == 0`` roll.
    SKIP: mthrowu.c 1380-1383 — needs boulders — the ``ignore_boulders`` head (the throws_rocks / WAN_STRIKING pack test; no rock throwers in the subset)
    """
    if world.hero.is_hero and is_polymorphed(world.hero):
        # C 1385: `utarget && Upolyd && rn2(25)` -- Python's `and`
        # short-circuits the same way: the die is spent ONLY on a
        # polymorphed hero.  C's disjunct tail is `u.uundetected ||
        # (U_AP_TYPE != M_AP_NOTHING && U_AP_TYPE != M_AP_MONSTER)`.
        if rng is not None and not _rn2(rng, 25) and _hero_concealed(world):
            return False
    return linedup(world, mon.pos, world.hero.pos)


def m_lined_up_mon(world: World, mon: Monster, mtarg: Monster) -> bool:
    """C: m_lined_up(mtarg, mtmp) (mthrowu.c 1375-1393) -- the
    monster-target shape (Wave 64): the line from the breather to its
    monster target, C's ``lined_up(mtarg, mtmp)`` argument order
    flipped for the port (from = mon, to = mtarg).  C's
    Upolyd-concealment and boulder-ignoring arms are the same named
    skips as ``m_lined_up``."""
    return linedup(world, mon.pos, mtarg.pos)


# ------------------------------------------------------------
# The monster-target missile stop (C: ohitmon, mthrowu.c 320-502,
# Wave 66 -- the m_throw per-tile branch of 679-686)
# ------------------------------------------------------------


def ohitmon(
    world: World,
    mtmp: Monster,
    otmp: Item,
    range_: int,
    thrower: Monster,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Generator[List[Event], List[Event], bool]:
    """C: ohitmon (mthrowu.c 320-502): an object launched by someone
      other than the player attacks a monster; RETURNS C's boolean --
      1 when the object has STOPPED (hit, or its range used up and it
      dropped at the monster's square), 0 when it keeps going (a miss
      with range left).

      An EFFECT-YIELDING PRODUCER (the mhitm generator protocol,
      PLAN-MHITM-PURE.md phase 4): it yields the line/state-change intent
      batches and the driver (``core.rules.run_effects``) applies them
      before the producer resumes -- so the ``mtmp.alive`` reads below a
      damage yield see the applied state.  The item movement
      (``drop_throw``'s delobj / place_object / stackobj) stays a direct
      write through the single writers: the module's item-movement
      channel, named in the module docstring.

      The live subset, in C's order:

      - the to-hit (340-350): ``5 + find_mac(mtmp) + omon_adj(mtmp,
        otmp, FALSE)``.  ``thrower`` is the missile's owner (C's
        ``mon`` at the m_throw call site) -- the landing's level reader
        and the damage source.
        SKIP: mthrowu.c 331 — needs marcher — the ``mon_launcher`` read (the ``gm.marcher`` global of the hero's own throwing path; the port has no marcher state)
        SKIP: mthrowu.c 334-338 — needs vision — the ``gn.notonhead`` / ``ismimic`` / ``vis`` / ``observe_object`` heads (no worms, no mimic, no per-actor knowledge state -- the module's vision divergence)
        SKIP: mthrowu.c 344-346 — needs marcher — the m_lev to-hit bonus (the ``gm.mtarget``-gated marcher arm; dead -- the monster-target callers never set it)
        SKIP: mthrowu.c 347-348 — needs artifacts — the launcher ``spec_abon`` bonus (the same marcher arm)
      - the miss arm (350-360): the miss line (352-355: C's
        ``distant_name`` + ``miss`` shape -- "The dagger misses the
        Goblin."; C's ``gm.mesg_given`` once-per-flight gate reduces to
        always-speaking, the module's message-state divergence); a
        ``!range`` landing drops
        the missile at the monster's square (357-360) and returns 1.
        SKIP: mthrowu.c 355-356 — needs vision — the ``verbose && !gm.mtarget`` miss arm (the port's ``verbose`` is C's flags.verbose and the mtarget shape always speaks through the seen arm);
      - the potion arm (361-368): ``potionhit`` (POTHIT_OTHER_THROW)
        consumes the potion (the thitu docstring's rule, live).
        (the potion-hit arm, mthrowu.c 361-368, is live -- ``potionhit``
    consumes the potion)
      - the damage arm (369-500): the ``dmgval`` (373), the ACID_VENOM
        resistance zero (374-375), the wake (382), the splat / hit lines
        (384-401 -- C's ``hit(distant_name(...))`` shape; the EGG / the
        ``exclam`` punctuation ride the port's plain hit line), the
        silver-sear line
        (418-432, the flesh shape through the standing "its" reduction),
        the ACID_VENOM "burns" line (433-443), the damage application
        (452-466: the choke
        point's ``apply_damage`` -- C's own death line is the port's
        "☠️ <name> dies!" tail), the blinding arm (470-489: the
        ``can_blnd`` reduces to the target's own blind state, the
        ``rnd(25) + 20`` blindinc rides the StatusEvent, the 127 clamp
        is the choke point's), and the landing (494-500:
        ``drop_throw`` at the monster's square).
        SKIP: mthrowu.c 370-371 — needs rock-throwers — the ``harmless`` rock gate (``stone_missile`` + ``passes_rocks``; no rock throwers in the subset, the gate reads dead)
        SKIP: mthrowu.c 383 — needs sound-effects — the ``Soundeffect(se_splat_egg)`` (§5.1's no-op)
        SKIP: mthrowu.c 444-449 — needs stoning — the petrifying-egg arm (no stoning machinery, the thitu docstring's rule)
        SKIP: mthrowu.c 495-498 — needs rolling-boulders — the ``range == -1`` re-free arm (the rolling-boulder dead code -- the port always returns 1).

      The ``Soundeffect`` (383) is §5.1's no-op.

      ``shot`` / ``shots`` are the volley numbers of C's ``gm.m_shot``
      global (§5.12's value rule), read by ``mshot_xname``."""
    assert mtmp.mdata is not None, (
        "ohitmon: the target has no PerMonst row (the flat-stat demo "
        "monsters never carry a missile path)"
    )
    # C 335: a disguised (non-monster-shaped) target -- the miss line
    # stays silent and the damage arm un-mimics it (Wave 259)
    ismimic = bool(mtmp.m_ap_type) and mtmp.m_ap_type != int(MapAppearance.M_AP_MONSTER)
    # C 340: the to-hit differential (the marcher terms are dead);
    # the omon_adj half is core.throw's port (the hero-throw twin,
    # mon_notices = C's FALSE -- the unstick draw stays dead)
    from .throw import omon_adj

    adj, adj_events = omon_adj(world, mtmp, otmp, False, rng)
    if adj_events:
        yield adj_events
    tmp = 5 + find_mac(world, mtmp) + adj
    dieroll = _rnd(rng, 20)
    if tmp < dieroll:
        # C 350-356: the miss -- the seen line (the module's vision
        # divergence: always spoken; C gates on cansee).  The article
        # shape is the m_throw end-of-path line's (C's The(mshot_xname)
        # -- the ordinal name already carries "the ").  C 351: a
        # disguised target does not get the miss line (Wave 259).
        if not ismimic:
            onm = invent.mshot_xname(otmp, shot, shots)
            subject = "The " + onm[4:] if onm.startswith("the ") else f"The {onm}"
            yield [MessageEvent(f"{subject} misses {mtmp.name}.")]
        if not range_:
            # C 357-359: the last position -- the missile drops at the
            # monster's square
            drop_throw(world, thrower, otmp, False, mtmp.pos[0], mtmp.pos[1], rng)
            return True
        return False
    if otmp.oclass == int(ObjClass.POTION):
        # C 361-368: the potion arm -- potionhit (POTHIT_OTHER_THROW)
        # consumes the potion; the venom / damage arms below never see
        # one.  C's ``mtmp->msleeping = 0`` rides potionhit's wake tail.
        from .potions import POTHIT_OTHER_THROW, potionhit_events

        yield potionhit_events(world, mtmp, otmp, POTHIT_OTHER_THROW, rng)
        return True
    # C 369-500: the damage arm
    otyp = int(otmp.otyp)
    harmless = otyp == int(O.ROCK) and passes_rocks(mtmp.mdata)
    damage = weapon.dmgval(otmp, mtmp.mdata, _RngLike(rng))
    if otyp == int(O.ACID_VENOM) and resists_acid(mtmp):
        damage = 0
    # C 380-381: a disguised target is un-mimicked by the hit (the
    # potion arm's C 362-363 head rides the deferred potionhit skip)
    if ismimic:
        from .monmove import seemimic  # local import: monmove reads no cycle

        seemimic(world, mtmp)
    # C 382: the venom / missile wakes the target (the wake intent)
    yield [StatusEvent(target=mtmp.id, effect="wake")]
    if not harmless:
        # C 384-401: the hit line (C's hit() shape -- The(mshot_xname)
        # "hits <target>"; the port's plain name, the "Splat!" /
        # exclam punctuation are the named display skips)
        onm = invent.mshot_xname(otmp, shot, shots)
        subject = "The " + onm[4:] if onm.startswith("the ") else f"The {onm}"
        yield [MessageEvent(f"{subject} hits {mtmp.name}.")]
    # C 403-417: the poison arm (LIVE, Wave 261) -- a poisoned AND
    # poisonable missile: a poison-resisting target shrugs it off with
    # the line; otherwise the rn2(30) fork -- 9-in-10 the rnd(6) bonus,
    # the rare 1-in-10 "poison was deadly..." and the damage tops up to
    # the target's CURRENT hp (the same lethal shape as uhitm's
    # poiskilled arm)
    if otmp.opoisoned and weapon.is_poisonable(otmp):
        if mtmp.mdata is not None and resists_poison(mtmp):
            yield [MessageEvent(f"The poison doesn't seem to affect {mtmp.name}.")]
        else:
            if _rn2(rng, 30):
                damage += _rnd(rng, 6)
            else:
                yield [MessageEvent("The poison was deadly...")]
                damage = mtmp.hp
    if (
        OBJECTS[otyp].material == Material.SILVER
        and mtmp.mdata is not None
        and hates_silver(mtmp.mdata)
    ):
        # C 418-432: the silver-sear line (the flesh shape through the
        # standing "its" reduction; C's vis gate is the module's
        # vision divergence -- always spoken)
        yield [MessageEvent(f"The silver sears {mtmp.name}!")]
    if otyp == int(O.ACID_VENOM) and mtmp.mdata is not None:
        if resists_acid(mtmp):
            yield [MessageEvent(f"{mtmp.name} is unaffected.")]
        else:
            yield [MessageEvent(f"The acid burns {mtmp.name}!")]
    if otyp == int(O.EGG) and mtmp.mdata is not None:
        # C 444-449: the petrifying-egg arm (Wave 67) -- a petrifying
        # species' egg stuns the target to stone.  C's
        # ``!munstone(mtmp, FALSE)`` head reduces to the bare call
        # (no stoned monsters exist -- munstone's un-stone path is
        # dead); ``minstapetrify`` early-returns on stone resistance
        # (trap.c 3863-3864), so C's own ``resists_ston -> damage = 0``
        # (447-448) reads the same resistance -- the port keeps C's
        # explicit zero for the stream's shape.  ``minstapetrify`` is
        # an effect-yielding producer (phase 4): its batch is applied
        # before the ``mtmp.alive`` read below.
        from .monst import MONS  # local import: the table query
        from .traps import minstapetrify  # local import: traps imports nothing cyclic

        ptr = MONS[otmp.corpsenm] if 0 <= otmp.corpsenm < len(MONS) else None
        if ptr is not None and touch_petrifies(ptr):
            yield from minstapetrify(world, mtmp, False, rng)
        if resists_ston(mtmp):
            damage = 0
    if not harmless and mtmp.alive and damage > 0:
        # C 452-466: the damage -- an intent the driver applies before
        # the ``mtmp.alive`` reads below (the driver's applied stream
        # carries the DamageEvent / death tail in yield order)
        dmg_type = DamageType.ACID if otyp == int(O.ACID_VENOM) else DamageType.MELEE
        yield [
            DamageEvent(
                target=mtmp.id,
                amount=damage,
                damage_type=dmg_type,
                source=thrower.id,
            )
        ]
    if mtmp.alive and otyp == int(O.BLINDING_VENOM):
        # C 470-489: the blinding arm -- can_blnd((struct monst *) 0,
        # mtmp, AT_SPIT, otmp) reduces to the target's own blind state
        # (the hero-props read is the props wave; a monster's own
        # MR_POISON is NOT a blind resistance), the rnd(25) blindinc +
        # 20 rides the StatusEvent (the choke point applies it)
        if not is_blind(mtmp):
            blindinc = _rnd(rng, 25) + 20
            yield [
                MessageEvent(f"{mtmp.name} is blinded by the venom."),
                StatusEvent(target=mtmp.id, effect="blind", duration=blindinc),
            ]
    # C 491-492: setmangry (Wave 144; C's !svc.context.mon_moving
    # filter is FALSE at every hero-action site) -- after the damage
    # arm's death test, at C's position before the landing
    from .monmove import setmangry  # local import: monmove imports this module lazily

    if mtmp.alive:
        yield setmangry(world, mtmp, via_attack=True, rng=rng)
    # C 494-499: the landing at the monster's square (the range == -1
    # re-free arm is the rolling-boulder dead code -- always 1)
    drop_throw(world, thrower, otmp, True, mtmp.pos[0], mtmp.pos[1], rng)
    return True


# ------------------------------------------------------------
# The spit (C: spitmu / spitmm, mthrowu.c 1267-1271 / 1015-1077,
# PLAN-THROW.md phase H item 1 + the Wave-66 monster-target half)
# ------------------------------------------------------------


def spitmu(
    world: World, mon: Monster, mattk, rng
) -> Generator[List[Event], List[Event], None]:
    """C: spitmu (mthrowu.c 1267-1271): ``spitmm(mtmp, mattk,
    &youmonst)`` -- the whole body is this one call, the hero-target
    shape.  ``mattk`` is C's ``struct attack`` (the port's ``Attack``
    from core.monst_defs): its ``adtyp`` picks the venom.  A generator
    wrapper: it ``yield from``s ``spitmm`` and returns its (absent)
    value."""
    return (yield from spitmm(world, mon, mattk, rng))


def spitmm(
    world: World,
    mon: Monster,
    mattk,
    rng,
    mtarg: Optional[Monster] = None,
) -> Generator[List[Event], List[Event], None]:
    """C: spitmm (mthrowu.c 1015-1077): the monster spits venom.
    ``mtarg`` is C's ``struct monst *mtarg`` -- ``None`` means the
    hero (C's ``mtarg == &youmonst``, the ``utarget`` flag); the
    monster-target shape (Wave 66, the mhitm AT_SPIT caller) aims the
    venom at ``mtarg``, so ``ohitmon`` resolves the stop at the flight's
    per-tile branch.  C's ``gm.mtarget`` global (1053-1057) is DEAD in
    the port: its only readers are ohitmon's m_lev bonus (344-346,
    marcher-gated) and the ``verbose && !gm.mtarget`` message arms
    (354 / 399 / 429 / 435 / 440 / 455) -- all named skips above.

    The order is C's: the cancelled-attack dry rattle (1020-1031 --
    NAMED skip: pyhack monsters have no ``mcan`` cancellation state
    and no sound effects), the ``m_lined_up`` gate (1032 -- the
    module's divergence: the clear line IS the sight), the venom build
    (1037-1049: AD_BLND / AD_DRST make BLINDING_VENOM, AD_ACID makes
    ACID_VENOM; C's ``impossible`` default falls through to the acid
    arm, which the port reproduces), C's ``rn2(BOLT_LIM - dist)``
    miss gate (1050 -- SPENT here, at C's call site: a miss costs one
    draw and frees the venom, C 1072-1073), the "X spits venom!"
    line (1052, the module's vision divergence: always spoken), the
    ``m_throw`` (1055-1056: C's ``sgn(gt.tbx/tby)`` is the
    ``sgn(hero - mon)`` one-liner of the ``thrwmu`` call site),
    C's ``nomul(0)`` (1058 -- ``core.hack.nomul_zero``, Wave 227) and
    the pet-hunger arm (1060-1068 -- ``mtame`` / ``edog().hungrytime``
    landed in Waves 68 / 78; the ``-5`` rides the ``EdogEvent`` intent
    exactly as ``breamm``'s ``-10`` does).
    SKIP: mthrowu.c 1019-1030 — needs cancellation — the cancelled-attack dry rattle (no ``mcan`` state on the spit path; C's Deaf / canspotmon gates are the module's vision divergence)
    SKIP: mthrowu.c 1051-1052 — needs vision — the ``canseemon`` gate of the "spits venom!" line (always spoken)
    """
    # C 1033: ``utarget = (mtarg == &youmonst)`` -- the port reads the
    # None-ness through ``tgt`` so mypy narrows (the breamm pattern)
    tgt = mtarg if mtarg is not None else world.hero
    if not (
        m_lined_up(world, mon, rng)
        if mtarg is None
        else m_lined_up_mon(world, mon, tgt)
    ):
        return
    # C 1037-1049: the adtyp picks the venom; C's default arm (the
    # "bad attack type" impossible) falls through to the acid one
    from .monst_defs import AD_BLND, AD_DRST

    if mattk.adtyp in (AD_BLND, AD_DRST):
        otmp = mkobj.mksobj(world, _NoDrawRng(), int(O.BLINDING_VENOM), init=False)
    else:
        otmp = mkobj.mksobj(world, _NoDrawRng(), int(O.ACID_VENOM), init=False)
    dist = distmin(mon.pos, tgt.pos)
    if not _rn2(rng, weapon.BOLT_LIM - dist):
        # SKIP: mthrowu.c 1051-1052 — needs vision — the canseemon gate of the spit line (always spoken)
        yield [MessageEvent(f"The {mon.name} spits venom!")]
        yield from m_throw(
            world,
            mon,
            mon.pos[0],
            mon.pos[1],
            sgn(tgt.pos[0] - mon.pos[0]),
            sgn(tgt.pos[1] - mon.pos[1]),
            dist,
            otmp,
            rng=rng,
        )
        # C 1058: nomul(0) -- the spit cancels the hero's multi-turn
        # action (core.hack.nomul_zero: the wake + the occupation stop)
        yield nomul_zero(world)
        # C 1060-1068: "If this is a pet, it'll get hungry. Minions and
        # spell beings won't hunger" -- the -5 the breamm arm's -10
        # twin; C's gate is `> 1` (a starving pet is left alone) and
        # the isminion half is the port's always-false (no minion state).
        from .dogmove import edog, has_edog  # local: dogmove imports mthrowu

        if mon.mtame and has_edog(mon) and edog(mon).hungrytime > 1:
            yield [
                EdogEvent(
                    target=mon.id, field="hungrytime", value=edog(mon).hungrytime - 5
                )
            ]
        return
    # C 1071-1074: the miss -- the venom is freed (it was never in a
    # pack: mksobj registered it, delobj unregisters it).  The venom
    # item's creation / deletion is the arm's one REGISTRY write (the
    # module docstring's item-movement channel; named, not eventified).
    invent.delobj(world, otmp.id)
    return


# ------------------------------------------------------------
# The breath (C: breamm / breamu, mthrowu.c 1092-1150 / 1274-1278,
# PLAN-BREATH.md phase E -- the hero-target half only)
# ------------------------------------------------------------


def breamu(
    world: World, mon: Monster, mattk, rng
) -> Generator[List[Event], List[Event], int]:
    """C: breamu (mthrowu.c 1274-1278): ``breamm(mtmp, mattk,
    &youmonst)`` -- the whole body is this one call, the hero-target
    shape (the port's ``utarget`` is therefore always True).  Returns
    C's ``sum[i]``: M_ATTK_HIT when the monster "counts as having
    attacked" (lined up, or the breath flew, or the seen-resistance
    skip), M_ATTK_MISS when it coughs or the cooldown roll fails.  A
    generator wrapper: it ``yield from``s ``breamm`` and returns its
    result bits."""
    return (yield from breamm(world, mon, mattk, rng))


def breamm(
    world: World,
    mon: Monster,
    mattk,
    rng,
    mtarg: Optional[Monster] = None,
) -> Generator[List[Event], List[Event], int]:
    """C: breamm (mthrowu.c 1092-1150): the breath decision.  The port
    RETURNS C's ``M_ATTK_HIT`` / ``M_ATTK_MISS`` (mhitu.c's ``sum[i]``
    contract -- the generator's ``StopIteration.value``) and YIELDS its
    intent batches: the cough line, the "breathes <name>!" line plus
    dobuzz's beam intents, and the cooldown ``CooldownEvent``.  An
    EFFECT-YIELDING PRODUCER like ``mattackm`` (PLAN-MHITM-PURE.md
    phase 4): ``core.rules.run_effects`` applies each batch before the
    producer resumes; the applied stream is the caller's event stream
    (the old direct ``process_events`` inside breamm dropped it).

    C's order, exactly:

    - ``typ = get_atkdam_type(mattk.adtyp)`` -- the AD_RBRE roll (the
      port's mondata function is the exact C function; no re-roll);
    - the ``m_lined_up`` gate (1098 -- the module's divergence: the
      clear line IS the sight); NOT lined up -> M_ATTK_HIT (C falls
      through to the tail return);
    - ``mcan`` (1099-1108): the cancelled breather COUGHS -- "The
      <monster> coughs." (C gates on ``!Deaf`` + ``canseemon``;
      neither state exists in the port, the line is always spoken,
      the module's no-vision-gating rule) and returns M_ATTK_MISS;
    - the seen-resistance short-circuit (1113-1115): the monster has
      SEEN the hero resist this type (or reflect) -- it does not waste
      the breath, but C returns M_ATTK_HIT (the §6 trap: a cancelled
      attack still counts as the monster's action);
    - ``!mspec_used and rn2(3)`` (1117 -- TWO draws: the cooldown
      check is free, the ``rn2(3)`` is spent ONLY when the cooldown
      is free; a NONZERO roll is the "may breathe" arm);
    - ``BZ_VALID_ADTYP(typ)`` (1118) guards the breath (the ``else
      impossible`` arm at 1145 is unreachable -- every ``Attack`` the
      port's table holds is in range, so the port keeps the guard and
      the guard never fires);
    - the "X breathes <name>!" line (1119-1121; C's ``canseemon``
      gate is the module's vision divergence -- always spoken) and
      ``dobuzz(BZ_M_BREATH(BZ_OFS_AD(typ)), mattk.damn, ...)``
      (1122-1125: C's ``gb.buzzer`` is the port's ``caster_id``
      parameter, C's ``sgn(gt.tbx/tby)`` is the ``sgn(hero - mon)``
      one-liner, and C's ``sayhit`` / ``saymiss`` = ``utarget`` are
      the no-op display gates -- the port's lines are always spoken);
    - ``nomul(0)`` (1127 -- ``core.hack.nomul_zero``, live since Wave
      227: the hero's wake intent + occupation stop + the counter
      zero; the real ``World.multi`` landed in Wave 230);
    - the cooldown (1131-1134): ``if (!utarget || !rn2(3))
      mspec_used = 8 + rn2(18)`` -- C's "don't breathe if the target
      fell asleep" cunning; the ``!utarget`` arm SHORT-CIRCUITS (a
      monster-vs-monster breath never spends the draw), the port's
      hero-target breath ALWAYS spends the ``rn2(3)`` and the
      ``8 + rn2(18)`` (a failed ``rn2(3)`` simply skips the set);
      sleep breath at the hero adds ``rnd(20)`` unless the hero has
      ``Sleep_resistance`` (C's ``!Sleep_resistance``; the port reads
      it through ``props.has_property``);
    - the pet-hunger arm (1138-1144): ``mtmp->mtame && !isminion``
      then ``hungrytime -= 10`` (gated ``>= 10`` -- C's own floor,
      NOT the audit table's "floored at 10" shorthand) -- LANDED in
      Wave 94 (SKIP_AUDIT §1 #4): the write rides the ``EdogEvent``
      intent (the Wave-88 hunger intent, applied by
      ``core.rules.apply_edog``).  The arm sits OUTSIDE the cooldown
      block in C (1138 is a sibling of the 1131 block, inside the
      BZ_VALID_ADTYP arm), so it runs on BOTH target shapes; the
      isminion half is the port's always-false -- no minion state.

    Wave 64 (the monster-target half, mhitm.c 538-564's caller):
    ``mtarg`` is C's ``struct monst *mtarg`` -- ``None`` means the
    hero (C's ``mtarg == &youmonst``, the ``utarget`` flag).  The
    monster-target shape differs at exactly C's three ``utarget``
    gates: the ``m_lined_up`` target (the monster's square), the
    seen-resistance short-circuit is DEAD (1113's ``utarget &&`` --
    a breather never checks a monster's seen-resistance), and the
    cooldown (1131-1134) SHORT-CIRCUITS (a monster-target breath
    spends NO ``rn2(3)`` draw and sets NO cooldown -- the sleep
    breath's ``rnd(20)`` arm (1133) is ``utarget``-gated too).  The
    beam's direction is ``sgn(mdef - mon)`` through the
    ``_DIRECTIONS`` map; C's ``sgn(gt.tbx/tby)`` is the same one-
    liner.  The hero-target path's draw streams stay byte-identical.
    """
    from .mondata import get_atkdam_type
    from .objects_defs import Prop
    from .props import has_property

    # C 1096: ``utarget = (mtarg == &youmonst)`` -- the port reads
    # the None-ness through ``tgt`` so mypy narrows (an ``is None``
    # test on ``mtarg`` itself does not narrow inside a conditional
    # expression)
    tgt = mtarg if mtarg is not None else world.hero
    utarget = mtarg is None
    hero = world.hero
    typ = get_atkdam_type(mattk.adtyp, rng)
    lined = m_lined_up(world, mon, rng) if utarget else m_lined_up_mon(world, mon, tgt)
    if not lined:
        return M_ATTK_HIT  # C: not lined up -> the tail return
    if mon.mcan:
        # SKIP: mthrowu.c 1100-1107 — needs vision — the Deaf / canseemon arms of the cough (no deaf state, no sight gating in the port; the line is always spoken)
        yield [MessageEvent(f"The {mon.name} coughs.")]
        return M_ATTK_MISS
    # C 1113-1115: the monster has seen the hero resist this type (or
    # reflect) -- don't waste the breath, but the attack still counts
    # (returns M_ATTK_HIT, the §6 trap).  C's ``utarget &&`` gate:
    # the short-circuit is hero-target-only (Wave 64)
    if utarget and (
        m_seenres(mon, cvt_adtyp_to_mseenres(DmgType(typ)))
        or m_seenres(mon, M_SEEN_REFL)
    ):
        return M_ATTK_HIT
    if not mon.mspec_used and _rn2(rng, 3):
        # C 1117: the cooldown is free AND the rn2(3) is nonzero ->
        # the "may breathe" arm; otherwise (1146-1147) M_ATTK_MISS
        # and NOTHING else draws
        if not bz_valid_adtyp(typ):
            # C 1145's impossible arm -- unreachable for every table
            # Attack (AD_MAGM..AD_SPC2 all pass BZ_VALID_ADTYP); kept
            # as the guard so the port never silently breathes a
            # nonsense type
            return M_ATTK_MISS
        events: List[Event] = [
            MessageEvent(
                f"The {mon.name} breathes {breath_name(typ, world.hero, rng)}!"
            )
        ]
        # C 1124: sgn(gt.tbx), sgn(gt.tby) -- the live target's
        # position (§5.13: the hero, or the monster target in Wave
        # 64); a (0, 0) pair would mean the breather "thinks" the
        # target is on its own square (m_lined_up already returned
        # False for that), so the direction is always one of the eight
        ddx = sgn(tgt.pos[0] - mon.pos[0])
        ddy = sgn(tgt.pos[1] - mon.pos[1])
        direction = _DIRECTIONS[(ddx, ddy)]
        # the breath's line first (C plines it before the beam), then
        # the walk itself: dobuzz is an effect-yielding producer
        # (PLAN-ZAP-PURE) and breamm `yield from`s it -- the driver
        # applies every batch before the cooldown below
        yield events
        yield from dobuzz(
            world,
            bz_m_breath(bz_ofs_ad(typ)),
            mattk.damn,
            mon.pos,
            direction,
            ZapSpec(effect=_BREATH_EFFECTS[DmgType(typ)], power=mattk.damn),
            rng,
            mon.id,
        )
        # C 1127: nomul(0) -- the breath cancels the hero's multi-turn
        # action (core.hack.nomul_zero: the wake + the occupation stop)
        yield nomul_zero(world)
        # C 1131-1134: the cooldown -- the ``!utarget`` arm
        # SHORT-CIRCUITS: a monster-target breath spends no draw and
        # sets no cooldown (C's "cunning: don't breathe if the target
        # fell asleep" is hero-only); the hero breath spends the
        # rn2(3) draw and the 8 + rn2(18) set when it passes.  The
        # write is the CooldownEvent intent (the driver applies it).
        # The Wave-94 correction: C's early-out is the 1131 block
        # ALONE -- the 1138 hunger arm below is a SIBLING and runs on
        # both target shapes, so the port gates the block, not the
        # tail (the old `if not utarget: return` skipped it).
        if utarget and _rn2(rng, 3):
            turns = 8 + _rnd(rng, 18)
            if typ == AD_SLEE and not has_property(world, hero, Prop.SLEEP_RES):
                turns += _rnd(rng, 20)
            yield [CooldownEvent(target=mon.id, turns=turns)]
        # C 1138-1144: "If this is a pet, it'll get hungry. Minions
        # and spell beings won't hunger" -- the arm is a SIBLING of
        # the cooldown block above (1138 sits outside it, inside the
        # BZ_VALID_ADTYP arm), so it runs on both target shapes and
        # after the cooldown intents.  C's gate is `>= 10` with the
        # `-= 10` inside (the port's audit-table "floored at 10"
        # shorthand means the same end state: a hungrytime below 10
        # is left ALONE, not clamped to 10).  The isminion half is
        # the port's always-false (no minion state).  The write is
        # the EdogEvent intent (the Wave-88 hunger intent; the
        # applier asserts the pet extra -- C's EDOG cannot be NULL
        # for a tame monster).
        from .dogmove import edog, has_edog  # local: dogmove imports mthrowu

        if mon.mtame and has_edog(mon) and edog(mon).hungrytime >= 10:
            yield [
                EdogEvent(
                    target=mon.id, field="hungrytime", value=edog(mon).hungrytime - 10
                )
            ]
        return M_ATTK_HIT
    return M_ATTK_MISS  # C 1146-1147: the cooldown roll failed


# C: the breamm call site passes sgn(gt.tbx/tby) -- the port's dobuzz
# takes a Direction (or None for the vertical bolt).  The eight-delta
# lookup; the (0, 0) pair is C's dx == dy == 0 vertical bolt (the
# caller maps it to None).
_DIRECTIONS: Dict[Pos, Direction] = {
    (0, -1): Direction.N,
    (0, 1): Direction.S,
    (1, 0): Direction.E,
    (-1, 0): Direction.W,
    (1, -1): Direction.NE,
    (-1, -1): Direction.NW,
    (1, 1): Direction.SE,
    (-1, 1): Direction.SW,
}

# C: breamm's beam-type -> ZAP_EFFECTS map -- the breath flavours the
# dobuzz registry knows.  Keyed by the AD_* value (the same key space
# as C's breathwep[] table); the spec's `power` is mattk.damn at the
# call site (the dice COUNT; the effect rolls d(power, 6)).
_BREATH_EFFECTS = {
    AD_MAGM: ZapEffect.MAGIC,
    AD_FIRE: ZapEffect.FIRE,
    AD_COLD: ZapEffect.COLD,
    AD_SLEE: ZapEffect.SLEEP,
    AD_DISN: ZapEffect.DISINTEGRATE,
    AD_ELEC: ZapEffect.LIGHTNING,
    AD_DRST: ZapEffect.POISON_GAS,
    AD_ACID: ZapEffect.ACID,
}


# ------------------------------------------------------------
# The hero is hit (C: thitu, mthrowu.c 74-155)
# ------------------------------------------------------------


def thitu(
    world: World,
    mon: Monster,
    tlev: int,
    dam: int,
    obj: Item,
    rng,
    damage_type: DamageType = DamageType.MELEE,
) -> Tuple[List[Event], bool]:
    """C: thitu (mthrowu.c 74-155): the hero is hit by a missile.

    The differential is C's 106: ``u.uac + tlev <= rnd(20)`` is the
    MISS band -- the effective AC is the computed ``worn.uac`` (the
    PLAN-THROW.md §6 trap: not the raw ``hero.ac``), and ``tlev``
    carries the distance and the launcher terms the caller computed.
    The miss lines have C's three shapes (108-115: "It misses." when
    blind -- dead, no blind gating; "X misses you." on a 2+-point
    differential; "You are almost hit by X." on 1-2), the hit line
    (118-121) is C's "You are hit by X!".  ``losehp`` (150) goes out
    as a DamageEvent (the producer pattern -- the choke point applies
    it).
    SKIP: mthrowu.c 107 — needs message-gating — C's ``gm.mesg_given`` once-per-flight gate of the miss line (the port always speaks; the module's message-state divergence)
    SKIP: mthrowu.c 146-149 — needs resistances — the acid-venom "It burns!" line + ``monstunseesu`` (the damage itself still applies -- the row pair with the 123 acid-resistance row)

    Returns ``(events, hitu)``: ``hitu`` is C's return value -- the
    caller reads it to decide whether the missile lands at the hero's
    square (789) or keeps flying.  The named skips are in the module
    docstring (the acid / silver / potion / stoning / poison /
    blinding arms)."""
    hero = world.hero
    onm = an(obj.name)
    subject = onm[0].upper() + onm[1:]
    ac = uac(world, hero)
    dieroll = _rnd(rng, 20)
    if ac + tlev <= dieroll:
        # C 108-115: the miss band
        if ac + tlev <= dieroll - 2:
            events: List[Event] = [MessageEvent(f"{subject} misses you.")]
        else:
            events = [MessageEvent(f"You are almost hit by {onm}.")]
        return events, False
    # C 118-121 + 150: the hit -- "You are hit by X!" then losehp.
    # ``damage_type`` is the caller's reduction of C's kill-type
    # bookkeeping (the acid venom's losehp is acid damage in C;
    # thitu itself does not branch on the otyp -- m_throw's venom arm
    # passes ACID, the mhitu AD_ACID -> ACID mapping's precedent)
    events = [MessageEvent(f"You are hit by {onm}!")]
    if dam > 0:
        events.append(
            DamageEvent(
                target=hero.id,
                amount=dam,
                damage_type=damage_type,
                source=mon.id,
            )
        )
    return events, True


# ------------------------------------------------------------
# The landing (C: drop_throw, mthrowu.c 161-196)
# ------------------------------------------------------------


def drop_throw(
    world: World, mon: Monster, obj: Item, ohit: bool, x: int, y: int, rng
) -> Tuple[List[Event], bool]:
    """C: drop_throw (mthrowu.c 161-196): the missile lands.

    The breakage first (170-175): a cream pie, any venom, or an egg
    that HIT always breaks; otherwise the mulch roll
    (``should_mulch_missile`` -- the hero's own phase F function, the
    same rule).  A broken missile is deleted (C 178: ``delobj``).  A
    landed one goes through the floor chain (184-190): flooreffects
    (the registry may eat it), ``place_object`` (the floor writer,
    with the thrower's level), then ``stackobj`` -- the hero's
    ``throwit`` landing shape.  C's ``passive_obj`` (189) and the
    ``ship_object`` down-gate (180-181) are named skips.

    Returns ``(events, broken)``: ``broken`` is C's return -- the
    missile is gone and the caller must not touch it again."""
    from .drop import flooreffects
    from .throw import should_mulch_missile

    otyp = int(obj.otyp)
    if (
        otyp == int(O.CREAM_PIE)
        or obj.oclass == int(ObjClass.VENOM)
        or (ohit and otyp == int(O.EGG))
    ):
        broken = True
    else:
        broken = ohit and should_mulch_missile(world, obj, rng)
    if broken:
        invent.delobj(world, obj.id)
        return [], True
    if flooreffects(world, obj, x, y, "fall"):
        return [], True
    mkobj.place_object(world, obj, (x, y), mon.lev, rng)
    invent.stackobj(world, obj)
    return [], False


# ------------------------------------------------------------
# The volley count (C: monmulti, mthrowu.c 200-258)
# ------------------------------------------------------------


def monmulti(world: World, mon: Monster, otmp: Item, mwep: Optional[Item], rng) -> int:
    """C: monmulti (mthrowu.c 200-258): the monster's volley count.

    The entry gate (207-213) is C's: a stack, and (ammo with its
    matching launcher wielded, or any weapon-class stack), and not
    confused.  The bonuses (214-250) are C's order: prince +2 / lord
    +1 / mplayer +1, the elven-arrow and elven-bow +1s, the launcher
    ``spe`` third (C's ``rounddiv(spe, 3)``), then C's
    ``rnd(multishot)`` draw -- SPENT here, at C's call site, so the
    SeqRng suites count it -- and the clamps (253-256).
    After the draw, C adds the class bonus (241) --
    ``throw.multishot_class_bonus(monsndx(mtmp->data), otmp, mwep)``
    -- and the racial +1 (244-250: an elf with an elven arrow and
    elven bow, an orc with an orcish pair, a gnome with a
    crossbow bolt and crossbow).  The racial arm overlaps the
    elven-arrow / elven-bow arms above, as C's own comment notes.
    """
    multishot = 1
    if (
        otmp.quan > 1
        and (
            weapon.matching_launcher(otmp, mwep)
            if weapon.is_ammo(otmp)
            else int(otmp.oclass) == int(ObjClass.WEAPON)
        )
        and not (mon.confused > 0)
    ):
        if mon.mdata is not None:
            if is_prince(mon.mdata):
                multishot += 2
            elif is_lord(mon.mdata):
                multishot += 1
            elif is_mplayer(mon.mdata):
                multishot += 1
        if int(otmp.otyp) == int(O.ELVEN_ARROW) and not otmp.cursed:
            multishot += 1
        if (
            mwep is not None
            and int(mwep.otyp) == int(O.ELVEN_BOW)
            and weapon.ammo_and_launcher(otmp, mwep)
            and not mwep.cursed
        ):
            multishot += 1
        if mwep is not None and weapon.ammo_and_launcher(otmp, mwep) and mwep.spe > 1:
            # C 236: rounddiv(spe, 3) -- the spe third, rounded to
            # nearest ((2*spe + 3) // 6 is C's integer form)
            multishot += (mwep.spe * 2 + 3) // 6
        multishot = _rnd(rng, multishot)
        # C 241: the class bonus (the draw came first, as in C)
        from .throw import multishot_class_bonus  # local: throw's module scope

        if mon.mdata is not None:
            multishot += multishot_class_bonus(mon.mdata.pmidx, otmp, mwep)
            # C 244-250: the racial bonus
            if (
                (
                    is_elf(mon.mdata)
                    and int(otmp.otyp) == int(O.ELVEN_ARROW)
                    and mwep is not None
                    and int(mwep.otyp) == int(O.ELVEN_BOW)
                )
                or (
                    is_orc(mon.mdata)
                    and int(otmp.otyp) == int(O.ORCISH_ARROW)
                    and mwep is not None
                    and int(mwep.otyp) == int(O.ORCISH_BOW)
                )
                or (
                    is_gnome(mon.mdata)
                    and int(otmp.otyp) == int(O.CROSSBOW_BOLT)
                    and mwep is not None
                    and int(mwep.otyp) == int(O.CROSSBOW)
                )
            ):
                multishot += 1
    if otmp.quan < multishot:
        multishot = otmp.quan
    if multishot < 1:
        multishot = 1
    return multishot


# ------------------------------------------------------------
# The flight (C: m_throw, mthrowu.c 571-845)
# ------------------------------------------------------------


def _flight_blocked(world: World, pos: Pos, dx: int, dy: int) -> bool:
    """C: MT_FLIGHTCHECK (mthrowu.c 552-569), the per-step stop test
    on the NEXT square: the map edge, an obstructed square
    (``IS_OBSTRUCTED``), a closed door, or the iron bars.
    SKIP: mthrowu.c 562-566 — needs ironbars — the IRONBARS arm (no generator makes IRONBARS -- C's ``hits_bars`` arm is dead, and with it the walk's 798 ``forcehit`` die, which has no reader here).  C's ``pre`` arm (the sink under the missile, 568)
    is the port's ``core.bhit.blocking_terrain``-adjacent sink test in
    the WALK below -- a sink stops the flight ON the square it is on
    (C's ``bhitpos`` never enters it)."""
    nx, ny = pos[0] + dx, pos[1] + dy
    if not world.map.in_bounds((nx, ny)):
        return True
    typ = world.map.tile_at((nx, ny)).typ
    if is_obstructed(typ) or blocking_terrain(world, (nx, ny)):
        return True
    return False


def m_throw(
    world: World,
    mon: Monster,
    x: int,
    y: int,
    dx: int,
    dy: int,
    range_: int,
    obj: Item,
    shot: int = 0,
    shots: int = 0,
    rng=None,
) -> Generator[List[Event], List[Event], None]:
    """C: m_throw (mthrowu.c 571-845): the flight of a monster's
    missile, walked here (the module docstring's divergence: C's loop
    is NOT ``bhit`` -- the per-tile monster branch skips, the hero
    branch resolves in place).

    The pack half comes first (593-616): a lone missile leaves the
    pack (C's ``obj_extract_self`` -- the infamous 2^32-1 dagger bug
    guard; ``invent.freeinv`` composes it with the where-state write,
    and the wielded slot clears with the pack scan -- a wielded weapon
    IS the pack item, so freeing it empties the hands by construction;
    C's explicit ``setmnotwielded`` at 606-607 is the same operation),
    a stack splits (``mkobj.splitobj``; the child is free and maskless
    -- the owornmask trap of PLAN-THROW.md §6 is already satisfied).
    The venom objects (phase H's ``spitmm``) are not in any pack:
    C's "VENOM is not in minvent" comment (600-602) is the rule --
    the lone branch's removal is a no-op for them and ``drop_throw``
    frees them.  The venom's blinding arm (755-778) and the
    acid-resistance reduction of the thitu docstring are phase H's;
    the flight itself is shared with every other missile.

    SKIP: mthrowu.c 620-621 — needs vision — the ``clear_dknown`` head (no dknown state to clear)
    SKIP: mthrowu.c 689-693 — needs poly — the GEM_CLASS ``ucatchgem`` arm (the hero cannot catch; the unicorn polyform gate)
    SKIP: mthrowu.c 695-696 — needs hero-catch — the ``u_catch_thrown_obj`` arm (the hero cannot catch, §5.9)
    (the POTION_CLASS ``potionhit`` arm, mthrowu.c 698-701, is live --
    ``potionhit`` on the hero, POTHIT_MONST_THROW)
    SKIP: mthrowu.c 741 — needs half-damage — ``Maybe_Half_Phys(dam)`` (no half-damage rounding; the acid venom's damage already is the wldam die)
    SKIP: mthrowu.c 772-775 — needs potions — the CREAM_PIE "Yecch! / sticky" line (the port speaks the venom line for both)
    SKIP: mthrowu.c 779-785 — needs stoning — the hit EGG's ``make_stoned`` arm (no stoning machinery)
    SKIP: mthrowu.c 819-820 — needs display — the per-step ``tmp_at`` flight animation (§5.1's no-op)
    SKIP: mthrowu.c 824-845 — needs vision — the closing ``blindinc`` / ``ucreamed`` / ``make_blinded`` tail's display halves (the rnd(25) blindinc rides the StatusEvent at the hit site instead)
    SKIP: mthrowu.c 651-653 — needs display — the per-step ``tmp_at`` flight glyph (the module's display no-op)
    SKIP: mthrowu.c 676-677 — needs vision — the per-step ``observe_object`` head (no per-actor object-knowledge state)

    The walk (673-826): per square, a monster other than the thrower
    resolves through ``ohitmon`` (Wave 66 -- a hit or a range-used-up
    landing STOPS the flight, C 685-686's break; a miss with range
    left falls through to the forcehit / flightcheck tail below), the
    hero's square resolves through
    ``thitu`` -- the egg / pie / venom arm's ``tlev`` 8 (704-717), or
    the damage arm's ``3 - distmin`` clamped at -4 with the elven /
    bigmonst / ``8 + spe`` bonuses (718-743) -- and the flight ends at
    the hero per ``thitu``'s verdict (787-795: a hit lands the missile
    at the hero's square, a miss keeps it flying).  C's
    ``stop_occupation()`` (786, after the hit resolution and before
    the landing) IS ported -- the helper's events ride the generator
    when ``world.occupation`` is set (the phase G test pins the
    path).  The end of the
    path (799-823)
    drops the missile where it stands -- the volley-2+ miss line
    ("The 2nd arrow misses.", 808-813) is C's, with the port's plain
    name for a single throw.  C's sink line (804-807) rides the sink
    stop below.

    ``shot`` / ``shots`` ride to the miss line (C's ``gm.m_shot``
    global, §5.12's value).  The cursed / greased slip (622-637)
    landed with phase H item 4 (the module docstring's divergence
    entry); the ``tmp_at`` animation rows above are the module's
    display no-ops (the hero branch's ``stop_occupation`` IS ported --
    the meal keeps running when no occupation is set).
    The tether (584-587, 787-833, phase H item 3): a WIELDED aklys sets
    ``return_flightpath`` instead of landing (hit or end-of-path), and
    the tail (829-830) flies it home through ``return_from_mtoss``;
    an untethered ARWEP weapon lands like any missile (C's own
    ``!tethered_weapon`` arms).

    An EFFECT-YIELDING PRODUCER (the mhitm generator protocol,
    PLAN-MHITM-PURE.md phase 4): every intent (the slip line, ohitmon's
    batch, thitu's hit, the blinding, the occupying stop, the landing
    line, the tether's return) is YIELDED and the driver
    (``core.rules.run_effects``) applies it before the flight resumes --
    so ``ohitmon``'s ``mtmp.alive`` reads see applied state.  The item
    movement (freeinv / splitobj / drop_throw's delobj / place_object /
    stackobj) stays a direct write through the single writers -- the
    module docstring's item-movement channel."""
    start = (x, y)
    hero = world.hero
    # C 584-587: the tethered question, read BEFORE the pack removal
    arw = weapon.autoreturn_weapon(obj)
    tethered = bool(arw is not None and arw.tethered and obj is mon_wielded(world, mon))
    return_flightpath = False  # C 587
    if obj.quan == 1:
        # C 593-610: remove the lone missile from the pack now
        if obj.carrier == mon.id:
            if obj.owornmask & W_WEP:
                setmnotwielded(world, mon, obj)
            invent.freeinv(world, mon.id, obj)
        flyer = obj
    else:
        flyer = mkobj.splitobj(world, obj, 1)
    # C 622-637 (phase H item 4): the cursed / greased slip.  One
    # ``rn2(7)`` per m_throw call (i.e. per shot of a volley), the die
    # spent only when the missile is cursed or greased AND the throw
    # has a horizontal component (C's ``&&`` order short-circuits).
    # The verbose line: C gates it on canseemon AND flags.verbose --
    # the port speaks it unconditionally (the module's no-vision-
    # gating rule; monshoot's own line has no gate either).  C's
    # Misfire-vs-slip verb choice reduces to the slip (the ammo arm's
    # message is "X misfires!" -- the message names a misfire, the
    # direction re-rolls the same as the slip arm's, and the
    # monster's ammo is never cursed or greased in the port's kit
    # data, so the misfire line stays named -- the tests pin the slip
    # half only).
    if (flyer.cursed or flyer.greased) and (dx or dy):
        if not _rn2(rng, 7):
            from .throw import _tobjnam

            yield [
                MessageEvent(f"{_tobjnam(mon, flyer)} slips as {mon.name} throws it!")
            ]
            dx, dy = _rn2(rng, 3) - 1, _rn2(rng, 3) - 1
            if not dx and not dy:
                # C 633-635: the (0, 0) pair -- the missile drops at
                # the thrower's feet (drop_throw with bhitpos = start)
                drop_throw(world, mon, flyer, False, start[0], start[1], rng)
                return
    pos = start
    remaining = range_
    while True:
        # C 673-675: one step (the loop is always exited by break)
        pos = (pos[0] + dx, pos[1] + dy)
        remaining -= 1
        if not world.map.in_bounds(pos):
            break
        occupant = world.monster_at(pos)
        if occupant is not None and not occupant.is_hero:
            # C 679-686: ohitmon -- the missile stops at the monster
            # (Wave 66); a FALSE return (the miss with range left)
            # keeps it flying, and C's flow falls THROUGH to the
            # forcehit draw + the flightcheck below (798-799) -- no
            # `continue`: the miss square still runs the sink / end-of-
            # path checks.  C's shade_miss pass-through (680) is the
            # named skip (no shade rows in the subset).
            stopped = yield from ohitmon(
                world,
                occupant,
                flyer,
                remaining,
                mon,
                rng,
                shot=shot,
                shots=shots,
            )
            if stopped:
                break
        if occupant is not None and occupant.is_hero:
            # C 687-795: the hero branch
            # C 688-689: `if (gm.multi) nomul(0);` -- the missile
            # interrupts the hero's multi-turn action.  The port's
            # multi-turn action IS the occupation, so C's gm.multi gate
            # reads `world.occupation is not None` (the same gate the
            # 786 stop_occupation below takes).
            if world.occupation is not None:
                yield nomul_zero(world)
            otyp = int(flyer.otyp)
            if flyer.oclass == int(ObjClass.POTION):
                # C 698-701: the potion arm -- potionhit on the hero,
                # POTHIT_MONST_THROW, then break (the potion is used up)
                from .potions import POTHIT_MONST_THROW, potionhit_events

                yield potionhit_events(world, hero, flyer, POTHIT_MONST_THROW, rng)
                break
            if otyp in (int(O.EGG), int(O.CREAM_PIE), int(O.BLINDING_VENOM)):
                # C 704-717: the egg / pie / blinding-venom arm --
                # tlev 8, no damage (phase H added the venom otyp)
                hit_events, hitu = thitu(world, mon, 8, 0, flyer, rng)
            else:
                # C 718-743: the damage arm
                assert hero.mdata is not None, (
                    "m_throw: the hero has no PerMonst row (conftest."
                    "make_hero / worldgen._make_hero both set it)"
                )
                dam = weapon.dmgval(flyer, hero.mdata, _RngLike(rng))
                hitv = 3 - distmin(hero.pos, mon.pos)
                if hitv < -4:
                    hitv = -4
                # C 726-734: the elven shooting bonus
                if mon.mdata is not None and is_elf(mon.mdata):
                    if OBJECTS[otyp].subtyp == -int(Skill.P_BOW):
                        hitv += 1
                        mwep = mon_wielded(world, mon)
                        if mwep is not None and int(mwep.otyp) == int(O.ELVEN_BOW):
                            hitv += 1
                        if otyp == int(O.ELVEN_ARROW):
                            dam += 1
                # C 735-736: a big hero is a harder target to miss
                if hero.mdata is not None and bigmonst(hero.mdata):
                    hitv += 1
                hitv += 8 + flyer.spe
                if dam < 1:
                    dam = 1
                # SKIP: mthrowu.c 740-741 — needs half-damage — Maybe_Half_Phys (the acid venom's damage already is the wldam die); C's losehp kill-type for the acid venom is acid damage
                hit_events, hitu = thitu(
                    world,
                    mon,
                    hitv,
                    dam,
                    flyer,
                    rng,
                    damage_type=(
                        DamageType.ACID
                        if otyp == int(O.ACID_VENOM)
                        else DamageType.MELEE
                    ),
                )
            yield hit_events
            # C 745-754: the hero-hit poison arm (LIVE, Wave 261) -- a
            # hit with a poisoned AND poisonable missile poisons the
            # hero (A_STR; the life-fatal draw is capped at 0 when the
            # weapon damage triggered life-saving -- the port has no
            # umortality counter, so ``fatal`` stays 10, the named
            # divergence; C's onmbuf / knmbuf xname pair reduces to the
            # item name -- the DeathEvent source is C's pkiller shape)
            if hitu and flyer.opoisoned and weapon.is_poisonable(flyer):
                from .attrib import A_STR, poisoned
                from .objnam import xname

                yield poisoned(
                    world, xname(world, flyer), A_STR, flyer.name, 10, True, rng
                )
            # C 755-778: the blinding venoms blind on a hit --
            # can_blnd(NULL, you, AT_SPIT, obj) reduces to the hero
            # (no visor / blindfold / resistance read: the props wave),
            # the rnd(25) blindinc draw stays at C's call site and
            # rides the StatusEvent (the throw.py toss_up pattern)
            if hitu and int(flyer.otyp) == int(O.BLINDING_VENOM):
                blindinc = _rnd(rng, 25)
                if blindinc:
                    yield [
                        MessageEvent("The venom blinds you."),
                        StatusEvent(target=hero.id, effect="blind", duration=blindinc),
                    ]
            # C 786: stop_occupation() -- the missile interrupts the
            # hero's running meal (the helper's events ride out with
            # the rest; the choke point applies what they carry)
            if world.occupation is not None:
                from .occupation import stop_occupation

                yield stop_occupation(world)
            if hitu:
                # C 787-795: the missile lands at the hero's square --
                # unless it is the tethered aklys, which is ready for
                # the return journey instead (phase H item 3)
                if tethered:
                    return_flightpath = True
                else:
                    drop_throw(world, mon, flyer, True, hero.pos[0], hero.pos[1], rng)
                break
            # a miss keeps the missile flying (C's loop continues)
        typ = world.map.tile_at(pos).typ
        if typ == TerrainType.SINK:
            # C 568 / 804-807: a thrown object "sinks" -- it stops ON
            # the sink square (the sink line is C's, with the port's
            # plain name)
            from .throw import _doname2

            yield [MessageEvent(f"{_doname2(mon, flyer)} drops onto the sink.")]
            # C 814-820 (the sink is a MT_FLIGHTCHECK stop): the
            # tethered aklys is ready for the return journey
            if tethered:
                return_flightpath = True
            else:
                drop_throw(world, mon, flyer, False, pos[0], pos[1], rng)
            break
        # SKIP: mthrowu.c 798 — needs ironbars — the forcehit die (``!rn2(5)``, spent on EVERY walked square): its only reader is the IRONBARS arm of MT_FLIGHTCHECK (562-566) and no generator makes IRONBARS (§5.10) -- spending it would shift every pinned draw stream for a dead value.
        if remaining <= 0 or _flight_blocked(world, pos, dx, dy):
            # C 799-823: the end of the path or a blocked square --
            # the missile lands where it stands (C's bhitpos is the
            # square BEFORE the blocked one: the macro tests the NEXT
            # square, so the landing is the current one)
            if shots > 1 and shot > 0:
                name = invent.mshot_xname(flyer, shot, shots)
                subject = (
                    "The " + name[4:] if name.startswith("the ") else f"The {name}"
                )
                yield [MessageEvent(f"{subject} misses.")]
            # C 814-820: the end of the path or a blocked square --
            # the tethered aklys flies home, everything else lands
            if tethered:
                return_flightpath = True
            else:
                drop_throw(world, mon, flyer, False, pos[0], pos[1], rng)
            break
    # C 829-833: the return journey (mon could be DEADMONSTER now --
    # the port's DamageEvent / run_effects pattern covers the death)
    if arw is not None and return_flightpath:
        yield from return_from_mtoss(world, mon, flyer, tethered, pos, rng)
    return


def return_from_mtoss(
    world: World,
    mon: Monster,
    otmp: Item,
    tethered: bool,
    pos: Pos,
    rng,
) -> Generator[List[Event], List[Event], None]:
    """C: return_from_mtoss (mthrowu.c 849-965): the monster's
    tethered-aklys return flight -- the thrower-side twin of
    ``throw.throwit``'s return branch.

    The shape is C's: ``rn2(100)`` for the journey home (858); on
    arrival, ``rn2(100)`` for the catch (881, gated on
    ``!impaired`` -- C's ``mconf || mstun || mblinded``; the port has
    no stun field, so the two live terms are read): a catch is
    ``add_to_minv`` + the re-wield for the tethered weapon (891-895),
    a miss is ``rn2(2)`` -- 0 lands at the thrower's feet, 1 hits the
    arm for ``dmg + rnd(3)`` (902-923).  A missile that did NOT make
    it back (858's 0) snaps its tether: "You hear a loud snap!" and
    the weapon lands where it stopped (930-931).  The notcaught
    landing (941-961) is the floor chain (flooreffects ->
    place_object -> stackobj) plus C's water / lava splash lines; C's
    942 ``snuff_candle`` (PLAN-LIGHT phase E2) snuffs a lit candle or
    candelabrum before the chain, its line riding the yielded batch
    ahead of the landing's splash lines.

    The named skips, each with its C span:
    SKIP: mthrowu.c 883-889 — needs annoyance-throttle — the ``do_not_annoy`` throttle of the catch line (C's static state; the port speaks every time)
    SKIP: mthrowu.c 943 — needs shop-shipobj — ``ship_object`` (the landing's shop gate, §5.3)
    SKIP: mthrowu.c 909-911 — needs vision — the ``You_hear`` / deaf variant of the feet line (the module's vision divergence: the seen form is always spoken)
    SKIP: mthrowu.c 918-921 — needs vision — the ``You_hear`` / deaf variant of the arm line (the same divergence)
    SKIP: mthrowu.c 935-936 — needs artifacts — ``artifact_hit`` (no artifacts)
    SKIP: mthrowu.c 959-960 — needs vision — ``obj_sheds_light`` (the ``gv.vision_full_recalc`` writer; no light-source vision)
    SKIP: mthrowu.c 963-964 — needs display — the closing ``newsym`` (§5.1)
    SKIP: mthrowu.c 896-897 — needs vision — the tether-securing line (C gates it inside the canseemon arm; the wield is observable through the slot)
    C's gendered ``mhis`` (907, 916) reduces to "its" (no
    gender bookkeeping).  The thrower's own damage (937-939:
    ``mhp -= dmg`` + ``monkilled``) rides a DamageEvent against the
    thrower (the producer pattern; the choke point applies it and the
    death).

    An EFFECT-YIELDING PRODUCER (the mhitm generator protocol): each
    line / DamageEvent is yielded and the driver applies it before the
    landing below (C's order: the damage, then the notcaught landing).
    The item movement (addinv / setuwep / place_object / stackobj)
    stays a direct write through the single writers."""
    from .throw import _doname2

    subject = _doname2(mon, otmp)
    impaired = mon.confused > 0 or mon.blind > 0
    made_it_back = _rn2(rng, 100) != 0  # C 858
    lands_at = pos
    if made_it_back:
        # C 879-880: the arrival square is the thrower's (the display
        # flight around it is §5.1's no-op)
        lands_at = mon.pos
        if not impaired and _rn2(rng, 100):  # C 881: the catch
            # C 886-889: "The aklys returns to the Goblin's hand!"
            # (the throttle is the named skip above)
            yield [MessageEvent(f"{subject} returns to the {mon.name}'s hand!")]
            back = invent.addinv(world, mon.id, otmp)  # C 891
            if tethered:
                # C 892-895: magr->mw = otmp + the W_WEP bit
                wield.setuwep(world, mon, back)
        else:
            # C 899-925: the miss-return
            dmg = _rn2(rng, 2)
            if not dmg:
                # C 903-911: "... returns back to the Goblin, landing
                # at its feet." (the canseemon gate is the vision
                # divergence; C's gendered mhis reduces to "its")
                yield [
                    MessageEvent(
                        f"{subject} returns back to the {mon.name}, "
                        "landing at its feet."
                    )
                ]
            else:
                # C 912-923: dmg += rnd(3), "... flies back toward the
                # Goblin, hitting its arm!"
                # SKIP: mthrowu.c 924 — needs vision — the couldsee gate of the arm line (the module's vision divergence; always spoken)
                dmg += _rnd(rng, 3)
                # C 933-940: magr->mhp -= dmg (+ monkilled) -- the
                # producer pattern (the artifact_hit arm is named)
                yield [
                    MessageEvent(
                        f"{subject} flies back toward the {mon.name}, "
                        "hitting its arm!"
                    ),
                    DamageEvent(
                        target=mon.id,
                        amount=dmg,
                        damage_type=DamageType.MELEE,
                        source=mon.id,
                    ),
                ]
            # C 941-961: the notcaught landing below
            land = _land_returned(world, mon, otmp, lands_at, rng)
            if land:
                yield land
    else:
        # C 926-932: it didn't make it back -- the loud snap, and the
        # weapon lands where it stopped
        yield [MessageEvent("You hear a loud snap!")]
        land = _land_returned(world, mon, otmp, lands_at, rng)
        if land:
            yield land
    return


def _land_returned(
    world: World,
    mon: Monster,
    otmp: Item,
    pos: Pos,
    rng,
) -> List[Event]:
    """C: return_from_mtoss's notcaught landing (mthrowu.c 941-961):
    the floor chain -- flooreffects (the registry may eat the item),
    place_object (the thrower's level), stackobj -- plus C's water /
    lava splash lines (952-958; the ``!Deaf && !Underwater`` gate is
    the module's named skip pair).  This is drop_throw's chain WITHOUT
    its breakage half: C's return path never breaks the missile.
    The local imports are the module's existing edges (``drop_throw``
    imports flooreffects and should_mulch_missile the same way).
    C 942 (PLAN-LIGHT phase E2): ``snuff_candle`` snuffs a lit candle
    or candelabrum BEFORE the floor chain -- its line rides the
    returned batch ahead of the splash lines."""
    from .apply import snuff_candle as _snuff_candle
    from .drop import flooreffects
    from .throw import _splash_lines

    snuff_events, _snuffed = _snuff_candle(world, otmp)
    if flooreffects(world, otmp, pos[0], pos[1], "drop"):
        # C 944-948: the item is gone; the 942 snuff line already
        # printed (it precedes the chain in C's order)
        return snuff_events
    mkobj.place_object(world, otmp, pos, mon.lev, rng)
    invent.stackobj(world, otmp)
    splash: List[Event] = list(_splash_lines(world, otmp, pos[0], pos[1]))
    return snuff_events + splash


# ------------------------------------------------------------
# The volley (C: monshoot, mthrowu.c 261-314)
# ------------------------------------------------------------


def monshoot(
    world: World,
    mon: Monster,
    otmp: Item,
    mwep: Optional[Item],
    dx: int,
    dy: int,
    rng,
) -> Generator[List[Event], List[Event], None]:
    """C: monshoot (mthrowu.c 261-314): the announcement line and the
    volley loop.

    The line (274-294) is C's: "The Goblin throws a dagger!" /
    "shoots" when the launcher is wielded, the volley count in the
    name for a multishot (C's ``xname`` plural form; the port reads
    ``Item.name``).  C's ``canseemon`` gate (274) and the
    ``set_msg_xy`` / ``m_shot`` bookkeeping are the module's named
    vision / global divergences.  The loop (299-309) throws
    ``multishot`` missiles, one ``m_throw`` each, and C's own abort
    (305-308: the thrower dies mid-volley -- its inventory may be
    gone) is kept: after a shot the stack may have shrunk to nothing
    (the whole-object arm), so the loop re-reads the pack.

    An EFFECT-YIELDING PRODUCER (the mhitm generator protocol): the
    announcement line is yielded and each ``m_throw`` is ``yield
    from``ed -- so the ``mon.alive`` read after a shot sees the applied
    damage."""
    multishot = monmulti(world, mon, otmp, mwep, rng)
    dist = distmin(mon.pos, world.hero.pos)
    shooting = weapon.ammo_and_launcher(otmp, mwep)
    if multishot > 1:
        # C 278-282: "N arrows" -- multishot > 1 implies quan > 1,
        # so the count sits on the plural form already
        onm = f"{multishot} {makeplural(otmp.name)}"
    else:
        onm = an(otmp.name)
    verb = "shoots" if shooting else "throws"
    yield [MessageEvent(f"The {mon.name} {verb} {onm} at you!")]
    # C 299-309: the volley loop
    for shot in range(1, multishot + 1):
        if otmp not in mon.inventory:
            # C 305-308: the pack went away mid-volley (the thrower
            # died, or the stack was consumed whole by the last shot)
            break
        yield from m_throw(
            world,
            mon,
            mon.pos[0],
            mon.pos[1],
            dx,
            dy,
            dist,
            otmp,
            shot=shot,
            shots=multishot,
            rng=rng,
        )
        if not mon.alive and shot < multishot:
            break
    return


# ------------------------------------------------------------
# The decision (C: thrwmu, mthrowu.c 1173-1264)
# ------------------------------------------------------------


def thrwmu(
    world: World, mon: Monster, rng
) -> Generator[List[Event], List[Event], None]:
    """C: thrwmu (mthrowu.c 1173-1264): the monster's ranged-attack
    decision.

    The order is C's: wield if needed (1184-1189 -- the
    ``weapon_check`` state machine; the pure ``decide_wield`` computes
    the WieldEvent the driver applies), ``select_rwep`` (1192-1194: no
    weapon, no throw -- the ZERO-DRAW path the demo's unarmed goblins
    take, §6.2's tripwire), the
    polearm thrust (1196-1240: the MON_POLE_DIST gate -- C's
    ``dist2 <= 5``, the knight's-move range -- the wielded-only rule,
    the ``dmgval`` / ``thitu`` with C's own to-hit), the
    throw-and-return range gate (1241-1246: the aklys; the tether
    itself landed with phase H item 3, §5.8), ``lined_up`` (1255-1259 -- the
    URETREATING roll needs the remembered position (§5.13), so a
    lined-up monster always throws), and ``monshoot`` (1262).

    An EFFECT-YIELDING PRODUCER (the mhitm generator protocol,
    PLAN-MHITM-PURE.md phase 4): the wield gate yields its
    ``WieldEvent`` (the driver applies it before the ``mon_wielded``
    read), the thrust yields its line + thitu's hit intents, and
    ``monshoot`` is ``yield from``ed.

    ``mswings_verb``'s "thrusts / swings / bashes" wording reduces to
    C's line shape with the port's name; C's ``couldsee`` gate on the
    monster's own square is the module's named vision divergence
    (``lined_up``'s clear_path already answers the line)."""
    mwep = mon_wielded(world, mon)
    if mon.weapon_check == weapon.NEED_WEAPON or mwep is None:
        # C 1184-1189: the wield gate -- the decision is pure
        # (``decide_wield``) and the two writes ride a WieldEvent the
        # driver applies before the read below
        obj, after_check, spent = decide_wield(world, mon, weapon.NEED_RANGED_WEAPON)
        yield [
            WieldEvent(
                target=mon.id,
                item_id=obj.id if obj is not None else None,
                weapon_check=after_check,
            )
        ]
        if spent:
            # C 1187-1188: the monster spent its action wielding
            return
    otmp = select_rwep(world, mon)
    if otmp is None:
        return
    hero = world.hero
    if weapon.is_pole(otmp):
        # C 1196-1240: the polearm thrust
        if otmp is not mwep:
            return  # C 1199-1200: a polearm must be wielded
        rang = dist2(mon.pos, hero.pos)
        # SKIP: mthrowu.c 1216-1217 — needs vision — the couldsee(mtmp) disjunct of the polearm range gate (no per-monster sight; the dist2 test stands alone)
        if rang > 5:
            return  # C 1216-1218: MON_POLE_DIST
        assert hero.mdata is not None, "m_throw: the hero has a PerMonst row"
        dam = weapon.dmgval(otmp, hero.mdata, _RngLike(rng))
        hitv = 3 - distmin(hero.pos, mon.pos)
        if hitv < -4:
            hitv = -4
        if hero.mdata is not None and bigmonst(hero.mdata):
            hitv += 1
        hitv += 8 + otmp.spe
        if dam < 1:
            dam = 1
        hit_events, _hitu = thitu(world, mon, hitv, dam, otmp, rng)
        yield [
            MessageEvent(f"The {mon.name} thrusts {an(otmp.name)} at you!")
        ] + hit_events
        return
    always_toss = False
    arw = weapon.autoreturn_weapon(otmp)
    if arw is not None:
        # C 1241-1246: the throw-and-return range gate (dist2 units);
        # the return flight itself is phase H (§5.8)
        # SKIP: mthrowu.c 1244 — needs vision — the couldsee(mtmp) disjunct of the aklys range gate (no per-monster sight; the dist2 test stands alone)
        if dist2(mon.pos, hero.pos) > arw.range:
            return
        always_toss = True  # C 1245
    # C 1255's `lined_up(mtmp)` gate spends the Upolyd-concealment
    # die (Wave 140)
    if not m_lined_up(world, mon, rng):
        return
    if not always_toss and _uretreating(world, mon):
        # C 1256-1258: a hero who is moving AWAY from the monster
        # (URETREATING) is only sometimes worth a shot --
        # `rn2(BOLT_LIM - distmin(x, y, mtmp->mux, mtmp->muy))`, the
        # mux/muy memory (Wave 233).  The autoreturn arm's
        # `always_toss` short-circuits the whole term.
        roll = weapon.BOLT_LIM - distmin(mon.pos, (mon.mux, mon.muy))
        if roll > 0 and _rn2(rng, roll):
            return
    mwep = mon_wielded(world, mon)  # C 1261: re-read (the wield may
    # have changed hands above)
    yield from monshoot(
        world,
        mon,
        otmp,
        mwep,
        sgn(hero.pos[0] - mon.pos[0]),
        sgn(hero.pos[1] - mon.pos[1]),
        rng,
    )
    # C 1263: the closing nomul(0) -- the shot cancels the hero's
    # multi-turn action (core.hack.nomul_zero)
    yield nomul_zero(world)
    return


# ------------------------------------------------------------
# The weapon selection (C: weapon.c select_rwep / mon_wield_item,
# the fill-ins of core.weapon's stubs -- PLAN-THROW.md §3.10 / §4 G3)
# ------------------------------------------------------------


def _oselect(mon: Monster, otyp: int) -> Optional[Item]:
    """C: oselect(mtmp, otyp) -- the first pack item of type ``otyp``
    (C's Oselect macro over the minvent chain)."""
    return m_carrying(mon, otyp)


def select_rwep(world: World, mon: Monster) -> Optional[Item]:
    """C: select_rwep (weapon.c 532-676): pick the monster's ranged
    weapon -- the kop's pie and the giant's boulder first, then the
    polearms (within dist2 13 and a clear line), then the
    throw-and-return weapons, then the RWERP table in order with the
    launcher (propellor) rule for the ammo rows.  Returns the item;
    None when the monster has nothing to throw.  Pure: NO path draws.

    The named skips: C's gem-sling arm (617-625) is
    subsumed (row below); the cursed weapon-in-hand gate's artifact
    half (663) and the loadstone scan's cursed-check (666-670) reduce
    to the port's bare cursed / pack scans.
    SKIP: weapon.c 617-625 — needs likes-gems — the gem-sling arm (the port's RWERP gem rows ride the P_SLING launcher rule below -- subsumed, no separate arm)
    SKIP: weapon.c 561 — needs vision — the couldsee head of the polearm gate (the port's ``clear_path`` line test stands in; the module's vision divergence)
    SKIP: weapon.c 594 — needs vision — the couldsee head of the throw-and-return gate (the same divergence)
    SKIP: weapon.c 663 — needs artifacts — the artifact half of the cursed weapon-in-hand gate (the port reads the bare cursed bit)
    SKIP: weapon.c 666-670 — needs loadstone-awareness — the loadstone scan's ``!otmp->cursed`` per-instance check (the port's ``_oselect`` returns the first pack item of the type)
    SKIP: weapon.c 544 — needs artifacts — the cockatrice-egg propellor preset (no artifacts)
    SKIP: weapon.c 559 — needs unwield-states — the ``mweponly`` weld guard (the port reads the same bit through ``mwelded`` and simply does not re-select a welded weapon-in-hand)
    SKIP: weapon.c 576 — needs silver-haters — the boulder ``mon_hates_silver`` disjunct (no silver-hating monsters in the subset)
    SKIP: weapon.c 598 — needs silver-haters — the RWERP ``mon_hates_silver`` disjunct (the same)
    SKIP: weapon.c 617-618 — needs likes_gems — the dart ``likes_gems`` guard (every stone in RWERP is sling ammo anyway)
    SKIP: weapon.c 628-650 — needs propellor — the ``gp.propellor`` bookkeeping itself (§5.12's value rule: the port returns the AMMO, and the caller reads the wielded launcher)
    """
    mdata: Optional[PerMonst] = mon.mdata
    hero = world.hero
    # C 543-547: the cockatrice egg's Oselect (543) is a propellor
    # preset only -- no selection arm -- so nothing to do; the kop's
    # pie comes first, then the giant's boulder
    if mdata is not None and mdata.mlet == S_KOP:
        otmp = _oselect(mon, int(O.CREAM_PIE))
        if otmp is not None:
            return otmp
    if mdata is not None and throws_rocks(mdata):
        otmp = _oselect(mon, int(O.BOULDER))
        if otmp is not None:
            return otmp
    # C 549-584: the polearms first, within the polearm range and a
    # clear line (C's couldsee of the monster's own square -- the
    # module's named vision divergence; the line test stands in)
    if dist2(mon.pos, hero.pos) <= 13 and clear_path(world, mon.pos, hero.pos):
        for pwep_otyp in weapon.PWERP:
            if not (
                (mdata is not None and strongmonst(mdata)) or not OBJECTS[pwep_otyp].big
            ):
                continue
            otmp = _oselect(mon, pwep_otyp)
            if otmp is not None:
                return otmp
    # C 585-606: the throw-and-return weapons (the aklys), within
    # their range and a clear line
    for arw in weapon.ARWEP:
        if (
            mdata is not None
            and not mindless(mdata)
            and not is_animal(mdata)
            and dist2(mon.pos, hero.pos) <= arw.range
            and clear_path(world, mon.pos, hero.pos)
        ):
            otmp = _oselect(mon, arw.otyp)
            if otmp is not None:
                return otmp
    # C 608-672: the RWERP table in order; the negative-skills rows
    # (the ammo) need their launcher carried (C's propellor oselect)
    mwep = mon_wielded(world, mon)
    for rwep_otyp in weapon.RWERP:
        otmp = _oselect(mon, rwep_otyp)
        if otmp is None:
            continue
        prop = OBJECTS[rwep_otyp].subtyp
        if prop < 0 and _launcher_for(mon, prop) is None:
            # C 656: a propellor was needed and the monster has none
            continue
        # C 661-665: a cursed weapon-in-hand is not thrown (the
        # artifact arm is dead -- no artifacts)
        if otmp.cursed and otmp is mwep:
            continue
        return otmp
    return None


def select_hwep(world: World, mon: Monster) -> Optional[Item]:
    """C: select_hwep (weapon.c 704-741): pick the monster's hand-to-hand
    weapon -- then the giant / balrog preferences (721-724: a giant loves a club;
    a balrog facing the hero's wielded weapon loves a bullwhip), then
    the HWEP table in order with C's three gates: the CORPSE row needs
    bare hands (no W_ARMG) and no stone resistance (730-732), the
    bimanual gate ``(strong && !wearing_shield) || !big`` (733), and the
    silver gate ``material != SILVER || !hates_silver`` (734-735).
    Returns the first pack hit (C's Oselect returns immediately --
    weapon.c 469-473); None when the monster has nothing to wield.
    Pure: NO path draws.
    SKIP: weapon.c 713-719 — needs artifacts — the artifact loop (no artifacts in the subset)

    ``wearing_shield`` is C's ``misc_worn_check & W_ARMS`` read live
    through ``which_armor``; the balrog arm reads the HERO's wielded
    weapon through ``mon_wielded(world, hero)`` (C's ``uwep``)."""
    mdata: Optional[PerMonst] = mon.mdata
    strong = mdata is not None and strongmonst(mdata)
    wearing_shield = which_armor(world, mon, W_ARMS) is not None
    # C 721-724: giants just love to use clubs; a balrog facing the
    # hero's wielded weapon loves a bullwhip
    if mdata is not None and is_giant(mdata):
        otmp = _oselect(mon, int(O.CLUB))
        if otmp is not None:
            return otmp
    elif (
        mdata is not None
        and mdata.pmidx == PM_BALROG
        and mon_wielded(world, world.hero) is not None
    ):
        otmp = _oselect(mon, int(O.BULLWHIP))
        if otmp is not None:
            return otmp
    # C 729-737: the HWEP table in preference order; the first pack
    # hit wins (Oselect returns)
    for hwep_otyp in weapon.HWEP:
        row = OBJECTS[hwep_otyp]
        if hwep_otyp == int(O.CORPSE):
            # C 730-732: gloves (or a stone resister) rule out the corpse
            if which_armor(world, mon, W_ARMG) is not None:
                continue
            if resists_ston(mon):
                continue
        if not ((strong and not wearing_shield) or not row.big):
            continue  # C 733: only strong monsters wield big weapons
        if (
            row.material == Material.SILVER
            and mdata is not None
            and hates_silver(mdata)
        ):
            continue  # C 734-735
        otmp = _oselect(mon, hwep_otyp)
        if otmp is not None:
            return otmp
    # C 739-740: failure
    return None


def _launcher_for(mon: Monster, skill: int) -> Optional[Item]:
    """C's propellor oselect chain for an ammo row (weapon.c 631-647):
    the bows in C's order (yumi, elven, plain, orcish) for P_BOW, the
    sling for P_SLING, the crossbow for P_CROSSBOW."""
    if skill == -int(Skill.P_BOW):
        for bow in (O.YUMI, O.ELVEN_BOW, O.BOW, O.ORCISH_BOW):
            otmp = _oselect(mon, int(bow.value))
            if otmp is not None:
                return otmp
        return None
    if skill == -int(Skill.P_SLING):
        return _oselect(mon, int(O.SLING.value))
    if skill == -int(Skill.P_CROSSBOW):
        return _oselect(mon, int(O.CROSSBOW.value))
    return None


def decide_wield(
    world: World, mon: Monster, check: Optional[int] = None
) -> Tuple[Optional[Item], int, bool]:
    """The PURE decision half of C's mon_wield_item (weapon.c 800-934):
    returns ``(item_to_wield, weapon_check_state, spent)`` and writes
    nothing (the mhitm generator protocol -- PLAN-MHITM-PURE.md §4.3;
    ``core.rules.apply_wield`` is the applier of its ``WieldEvent``).

    ``check`` overrides ``mon.weapon_check`` for the ask (the mhitm
    AT_WEAP arm sets NEED_HTH_WEAPON first, C mhitm.c 406-411).  The
    three outcomes are C's: no candidate (NEED_WEAPON, spent False),
    the same otyp already wielded (NEED_WEAPON, spent False), a welded
    current weapon (NO_WEAPON_WANTED, spent True) and the wield itself
    (the item, NEED_WEAPON, spent True).  The pick / axe states raise:
    they need digging machinery the port does not have (named, not
    silent).  C's welded-current-weapon give-up arm (weapon.c
    861-884, its "isn't necessary" comment at 856-860) is REPRODUCED
    by the port's NO_WEAPON_WANTED return -- only its canseemon lines
    are skipped (the ``mon_wield_item`` rows below)."""
    if check is None:
        check = mon.weapon_check
    if check == weapon.NO_WEAPON_WANTED:
        # C 807-808: already tried and failed
        return None, check, False
    if check == weapon.NEED_RANGED_WEAPON:
        obj = select_rwep(world, mon)
    elif check == weapon.NEED_HTH_WEAPON:
        obj = select_hwep(world, mon)
    else:
        raise NotImplementedError(
            "mon_wield_item: the pick / axe weapon_check states need "
            "digging machinery (the mon.c wave)"
        )
    if obj is None:
        return None, weapon.NEED_WEAPON, False
    mw_tmp = mon_wielded(world, mon)
    if mw_tmp is not None and int(mw_tmp.otyp) == int(obj.otyp):
        # C 851-855: already wielding it
        return None, weapon.NEED_WEAPON, False
    if mw_tmp is not None and mwelded(world, mon, mw_tmp):
        # C 861-884: the current weapon is welded -- give up
        return None, weapon.NO_WEAPON_WANTED, True
    return obj, weapon.NEED_WEAPON, True


def mon_wield_item(world: World, mon: Monster) -> bool:
    """C: mon_wield_item (weapon.c 800-934): wield the weapon the
    ``weapon_check`` state asks for; returns C's 1 ("the monster took
    time to wield -- its attack slot is spent").

    The NEED_RANGED_WEAPON case is C's (813-815): run ``select_rwep``
    and wield its answer (C's propellor).  The already-wielded check
    (851-855: same otyp -- C compares ``mw_tmp->otyp == obj->otyp``)
    resets ``weapon_check`` to NEED_WEAPON and returns 0.  The
    welded-current-weapon arm (861-884) gives up (NO_WEAPON_WANTED,
    C's 1).  The wield itself (885-930) is ``mon->mw = obj`` -- the
    ``W_WEP`` slot, ``wield.setuwep`` the single writer (the old
    weapon loses its bit through ``setworn``'s displacement, C's
    ``setmnotwielded``).  C's "<monster> wields the X!" line (892)
    is NOT emitted: C gates it on ``canseemon``, the module's named
    vision divergence -- the wield is observable through the slot.
    The artifact-light and ``bknown`` halves are dead (no artifacts,
    no belief bookkeeping).
    SKIP: weapon.c 895-897 — needs vision — the tether-securing line (C gates it inside the canseemon arm; the same row as ``return_from_mtoss``'s)
    SKIP: weapon.c 912-916 — needs vision — the newly-welded line + ``bknown`` (the module's message-state divergence; no belief bookkeeping)
    SKIP: weapon.c 918-928 — needs artifacts — the ``artifact_light`` / ``begin_burn`` half (no artifacts)

    The NEED_HTH_WEAPON case is C's (810-812): run ``select_hwep`` and
    wield its answer (Wave 65 -- the AT_WEAP wield arm of mhitm).  The
    remaining states (the pick / axe cases) still raise: they need
    digging machinery the port does not have (named, not silent).

    The decision is ``decide_wield`` (pure); this function adds the two
    writes (the ``weapon_check`` state and ``wield.setuwep``).  The
    mhitm generator does NOT call this -- it yields a ``WieldEvent``
    built from ``decide_wield`` and the choke point
    (``core.rules.apply_wield``) does the same two writes."""
    obj, check, spent = decide_wield(world, mon)
    if obj is not None:
        wield.setuwep(world, mon, obj)
    mon.weapon_check = check
    return spent


__all__ = [
    "thitu",
    "ohitmon",
    "spitmu",
    "spitmm",
    "breamm",
    "breamu",
    "drop_throw",
    "monmulti",
    "monshoot",
    "m_throw",
    "thrwmu",
    "m_carrying",
    "m_useup",
    "m_useupall",
    "m_has_launcher_and_ammo",
    "linedup",
    "m_lined_up",
    "select_rwep",
    "select_hwep",
    "decide_wield",
    "mon_wield_item",
    "mon_wielded",
    "mwelded",
    "setmnotwielded",
    "possibly_unwield",
    "mwepgone",
]
