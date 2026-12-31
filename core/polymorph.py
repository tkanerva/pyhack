"""The polymorph system (C: src/polyself.c + mon.c#newcham).

PLAN-POLYMORPH.md's port.  The hero's form is a `mons[]` row: the
transformation writers (`polymon` / `polyman` / `rehumanize`) are the
form-change choke points -- the same way `rules.apply_damage` is the
HP choke point.  `Upolyd` is COMPUTED (`mnum != PM_HUMAN`), never
stored (decision 1); the form's HP IS the hero's `hp`/`max_hp`
(decision 3); AC is computed by `worn.uac()` from `mon.ac` (the base
body AC, decision 4).

Divergences (recorded, PLAN-POLYMORPH.md §5):
- the intrinsics are ONE set (decision 5): `set_uasmon` REPLACES
  `you(mon).intrinsics` from the form's row; C's FROMFORM/FROMOUTSIDE
  provenance halves are not read by any ported code.
- strength is the flat 18 cap (decision 8): no race tables, so the
  18/50-orc / 18/00-elf / live-giant 18/100 exceptions do not land.
- the form-death arm REHUMANIZES at 1 hp (decision 6) instead of C's
  done(DIED)-with-lifesaving; the first form-death survives.
- the console draws the hero as `@` regardless of form (decision 9).
- C's `u.mh` survives a monster->monster poly; the port has ONE hp
  field, so the human's numbers are recomputed, not restored.
- `newcham`'s random shape is the polyself-style flat band pick, not
  C's weighted `select_newcham_form` (the weighted pick is the spawn
  walk's).

Named skips (the C machinery the port does not have; every one is
named here, none is silent -- PLAN-POLYMORPH.md §5):
- the controlled poly path (getlin "Become what kind of monster?",
  the name_to_monclass pickers, the wizard-mode arms) -- C 590-650;
- the draconian dragon-armor merge / werecritter / vampire paths --
  C 700-760 (no dragon armor items, no roles);
- the mimic / M_AP_TYPE state, the steed arms, the engulf / u.ustuck
  arms, the egg knowledge -- C 760-910 (no mimic / steed / swallow);
- the strangling amulet, the glib state, the sick / slime / stoned
  state (the poly_when_stoned machinery stays -- no Stoned state to
  read) -- C 800-850;
- the genocided-self check -- C 234-247 (no find_delayed_killer);
- newcham's NC_NOMUL / NCFA_ flag machinery + the cham-field level
  bookkeeping (C 5290-5300 / 5485-5495) -- the port carries no `cham`
  field, so the flags that read it are not ported;
- the light source (emits_light / new_light_source) -- C 720-730;
- the conduct / livelog -- C 750-754;
- the attribute exercise (exercise A_CON/A_WIS/A_STR) -- C 758, 810,
  1172 (the CALL SITES are unwired: core.attrib.exercise landed in
  Wave 205, so the old "no exercise system" reason is obsolete);
- the race-table strength exceptions -- C 1076-1119 (decision 8);
- retouch_equipment / selftouch (the cockatrice corpse contact) --
  C 1021-1027;
- the #monster advice lines -- C 1029-1069 (no #monster command);
- the Polymorph_control / Unchanging / Stunned / Unaware arms --
  C 483-494 (no amulet of unchanging);
- the newman sex change (change_sex / poly_gender) -- C 360-362 (no
  gender mechanic beyond the name);
- the newman XP recompute (rndexp) -- C 367 (the XP stays);
- the newman attribute recompute (redist_attr / adjabil) -- C 364-370
  (the port's attributes are fixed);
- the hero breath weapon (ubreatheu, zap.c 3030) -- a FORM ability,
  it lands with the #monster wave;
- the spoteffects pit / pool arm -- the port has no spoteffects;
- the resists_drli weapon-suppressed arm -- the port has no DRAIN_RES
  reader for a form (C 72-79);
- the PM_STALKER STUNNED disjunct -- the port's table carries the bat
  arm (C 87).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional

from .events import Event, MessageEvent
from .hacklib import rounddiv
from .hacklib_inflection import an
from .mondata import (
    G_GENOD,
    MR,
    S_CENTAUR,
    S_DRAGON,
    S_FUNGUS,
    breakarm,
    can_teleport,
    cantwield,
    control_teleport,
    dmgtype,
    dmgtype_fromattack,
    haseyes,
    has_head,
    has_horns,
    infravision,
    is_bat,
    is_flyer,
    is_floater,
    is_placeholder,
    is_swimmer,
    is_were,
    nohands,
    passes_walls,
    perceives,
    pm_invisible,
    polyok,
    is_rider,
    regenerates,
    sliparm,
    slithy,
    strongmonst,
    telepathic,
    verysmall,
)
from .monst import (
    LOW_PM,
    MONS,
    PM_GRAY_DRAGON,
    PM_HUMAN,
    SPECIAL_PM,
    is_golem,
    monname,
    monsndx,
)
from .monst_defs import AtkType
from .monst_defs import DmgType as MonDmgType
from .objects_defs import Prop, W_TOOL
from .types import DamageType
from .types import you as you_of

# C: PM_SILVER_DRAGON (mon.c's enum monnums; monst_defs carries the
# neighbouring anchors -- gray dragon 143, stone golem 257 -- but not
# this one; the table row is monst_data.py's, verified there).
PM_SILVER_DRAGON = 145

# The hero-field accessor's alias (the bare-access scanner reads the
# literal `you(...)` call only -- a local alias keeps every access on
# the call's receiver; the scanner's alias arm accepts it).
you = you_of

if TYPE_CHECKING:  # pragma: no cover
    from .types import Monster, World
    from .monst_defs import PerMonst

# C: MAXULEV (include/you.h) -- the newman level clamp.
MAXULEV = 30


def _rn2(rng, n: int) -> int:
    """C: rn2 -- duck-typed (the demo cave's random.Random has no C
    rng family; core.rnd.Rng's rn2 IS C's).  The randint path is the
    house rule's: conftest.SeqRng answers randint(a, b) as a VERBATIM
    preset (the Wave-129 lesson -- a rn2-priority check would skip the
    presets and break the C-shape callers)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C: rnd -- 1..n."""
    return _rn2(rng, n) + 1


def _d(rng, ndice: int, sides: int) -> int:
    """C: d -- ndice dice of `sides` sides, summed.  The duck-typed
    path is the house rule's: conftest.SeqRng has NO `d`, and the
    per-die randint draws ARE C's draw order (the Wave-126/129
    stand-in lesson -- a `hasattr(rng, "d")` check would skip the
    presets silently)."""
    return sum(_rnd(rng, sides) for _ in range(ndice))


def _rn1(rng, n: int, off: int) -> int:
    """C: rn1 -- rn2(n) + off."""
    return _rn2(rng, n) + off


# ------------------------------------------------------------
# The state reads (decision 1/2: Upolyd is computed)
# ------------------------------------------------------------


def is_polymorphed(mon: Monster) -> bool:
    """C: Upolyd -- the hero is NOT in human form.  The read is the
    FORM ROW's identity (`mdata`, C's `gy.youmonst.data != &mons[PM_
    HUMAN]`), not `mnum`: a hand-built fixture (conftest.make_hero)
    carries mdata but leaves mnum at its -1 default, and an `mnum !=
    PM_HUMAN` read would call EVERY fixture hero polymorphed.  The
    writers (polymon / polyman) keep mnum in step with mdata."""
    return mon.is_hero and mon.mdata is not MONS[PM_HUMAN]


def can_polymorph(world: "World", mon: Monster) -> bool:
    """C: the callers' gate -- polyok (M2_NOPOLY) + not a placeholder
    + the species not genocided.  Replaces the demo's demon/golem
    placeholder (decision 7: C wins -- a stone golem IS a poly target;
    the M2_NOPOLY set is the placeholders, the quest-and-role rows and
    a few uniques)."""
    ptr = mon.mdata
    if ptr is None:
        return False
    if world.mon_state.mvitals[monsndx(ptr)].mvflags & G_GENOD:
        return False
    return polyok(ptr) and not is_placeholder(ptr)


def pick_random_form(world: "World", rng) -> Optional["PerMonst"]:
    """C: polyself's random pick (polyself.c 698-706): up to 200 tries
    of rn1(SPECIAL_PM - LOW_PM, LOW_PM) until polyok and not a
    placeholder.  NOT rndmonst_adj (that is the weighted spawn pick).
    Returns None if every try fails (C's tryct exhaustion)."""
    tryct = 200
    while tryct > 0:
        mndx = _rn1(rng, SPECIAL_PM - LOW_PM, LOW_PM)
        ptr = MONS[mndx]
        if ptr is not None and polyok(ptr) and not is_placeholder(ptr):
            return ptr
        tryct -= 1
    return None


# ------------------------------------------------------------
# The intrinsics (C: set_uasmon, polyself.c 37-127; decision 5)
# ------------------------------------------------------------

# C: PROPSET(FIRE_RES, mresists & MR_FIRE) ... -- the eight elemental
# resistances, read off the row's mresists bits.
_MON_RESISTS = (
    (MR.FIRE, Prop.FIRE_RES),
    (MR.COLD, Prop.COLD_RES),
    (MR.SLEEP, Prop.SLEEP_RES),
    (MR.DISINT, Prop.DISINT_RES),
    (MR.ELEC, Prop.SHOCK_RES),
    (MR.POISON, Prop.POISON_RES),
    (MR.ACID, Prop.ACID_RES),
    (MR.STONE, Prop.STONE_RES),
)


def set_uasmon(world: "World", mon: Monster) -> None:
    """C: set_uasmon -- recompute the form's intrinsics.  The port
    REPLACES `you(mon).intrinsics` from the row (decision 5: C's
    FROMFORM provenance half is not read by any ported code; the
    extrinsic half -- rings etc. -- is computed per query, so it
    survives a form change untouched).  Also sets the base body AC
    (C: find_ac's mons[].ac base, the decision-4 collapse)."""
    ptr = mon.mdata
    if ptr is None or mon.you is None:  # a plain monster: nothing to do
        return
    intr = you(mon).intrinsics
    intr.clear()
    for bit, prop in _MON_RESISTS:
        if ptr.mresists & bit:
            intr.add(prop)
    # C: resists_drli's wielded-weapon suppression is a named skip
    # (the port has no DRAIN_RES reader for a form).
    if dmgtype(ptr, MonDmgType.MAGM) or dmgtype(ptr, MonDmgType.RBRE):
        you(mon).intrinsics.add(Prop.ANTIMAGIC)
    if ptr.mlet == S_FUNGUS or ptr.pmnames[2] == "ghoul":
        you(mon).intrinsics.add(Prop.SICK_RES)
    if is_bat(ptr):
        # C also names PM_STALKER; the bat arm covers the port's table.
        you(mon).intrinsics.add(Prop.STUNNED)
    if dmgtype(ptr, MonDmgType.HALU):
        you(mon).intrinsics.add(Prop.HALLUC_RES)
    if perceives(ptr):
        you(mon).intrinsics.add(Prop.SEE_INVIS)
    if telepathic(ptr):
        you(mon).intrinsics.add(Prop.TELEPAT)
    if infravision(ptr):
        you(mon).intrinsics.add(Prop.INFRAVISION)
    if pm_invisible(ptr):
        you(mon).intrinsics.add(Prop.INVIS)
    if can_teleport(ptr):
        you(mon).intrinsics.add(Prop.TELEPORT_CONTROL)
    if control_teleport(ptr):
        you(mon).intrinsics.add(Prop.TELEPORT)
    if is_floater(ptr):
        you(mon).intrinsics.add(Prop.LEVITATION)
    if is_flyer(ptr) and not is_floater(ptr):
        you(mon).intrinsics.add(Prop.FLYING)
    if is_swimmer(ptr):
        you(mon).intrinsics.add(Prop.SWIMMING)
    if passes_walls(ptr):
        you(mon).intrinsics.add(Prop.PASSES_WALLS)
    if regenerates(ptr):
        you(mon).intrinsics.add(Prop.REGENERATION)
    # C: REFLECTING is the silver dragon alone.
    if mon.mnum == PM_SILVER_DRAGON:
        you(mon).intrinsics.add(Prop.REFLECTING)
    if not haseyes(ptr):
        you(mon).intrinsics.add(Prop.BLINDED)
    if dmgtype_fromattack(ptr, MonDmgType.BLND, AtkType.EXPL) or dmgtype_fromattack(
        ptr, MonDmgType.BLND, AtkType.GAZE
    ):
        you(mon).intrinsics.add(Prop.BLND_RES)
    # the form's base AC (C: find_ac reads mons[u.umonnum].ac).
    mon.ac = ptr.ac


# ------------------------------------------------------------
# Strength (C: uasmon_maxStr, polyself.c 1076-1119; decision 8)
# ------------------------------------------------------------


def uasmon_maxStr(mon: Monster) -> int:
    """C: uasmon_maxStr -- the flat 18 cap (decision 8: the port has no
    race tables, so the strongmonst forms get 18/100 and every other
    form's MAX is 18 with the current clamped down)."""
    return 18


# ------------------------------------------------------------
# The transformation (C: polymon, polyself.c 734-1071)
# ------------------------------------------------------------


def _store_timer(mon: Monster, timer: int) -> None:
    """The polymorph timer lives on the hero's `You` extra (C:
    u.mtimedone); a plain monster never carries one."""
    if mon.you is not None:
        you(mon).polymorph_timer = timer


def polymon(world: "World", mon_id: str, mntmp: "PerMonst", rng) -> List[Event]:
    """C: polymon(mntmp) -- the transformation into `mntmp` (a
    PerMonst row).  Returns events; mutates the hero (the form, the
    intrinsics, the HP, the AC, the timer, the armour via
    break_armor, the wielded weapon).  The single writer of a form
    change.  Returns the refusal line on the genocide arm (C's
    return 0)."""
    mon = world.actors[mon_id]
    if mon.you is not None:
        you(mon).rehumanized = False  # a fresh form change clears it
    mndx = monsndx(mntmp)

    # 1. the genocide check (C 743-748: G_GENOD refuses; G_EXTINCT is
    # allowed through).  exercise(A_WIS, TRUE) is a named skip.
    if world.mon_state.mvitals[mndx].mvflags & G_GENOD:
        return [MessageEvent(f"You feel rather {monname(mntmp)}-ish.")]

    # 2/3. the conduct + the exercise arms are named skips.

    # 4. save / restore the human stats (C 761-773).  The port's
    # attributes are fixed, so macurr/mamax have nothing to save; the
    # ulevelmax bookkeeping is the only live half.
    if not is_polymorphed(mon) and mon.you is not None:
        you(mon).ulevelmax = max(you(mon).ulevelmax, you(mon).ulevel)

    # 5/6. the mimic stop + the gender arms are named skips (no mimic,
    # no gender mechanic beyond the name).

    # 7. the message (C 798-805: "You turn into <an> <form>!" / "You
    # feel like a new <form>!" when the form index is unchanged).
    same = mon.mnum == mndx
    buf = "" if not same else "new "
    events: List[Event] = [
        MessageEvent(
            f"You {'feel like' if same else 'turn into'} {an(buf + monname(mntmp))}!"
        )
    ]

    # 8. the stone arm (C 807-811): Stoned && poly_when_stoned -- the
    # port carries no Stoned state, so the arm cannot fire (named
    # skip; the poly_when_stoned machinery stays for the mkobj wave).

    # 9. the timer (C 813: rn1(500, 500)).
    timer = _rn1(rng, 500, 500)

    # 10. the form + its intrinsics (C 814-815).
    mon.mdata = mntmp
    mon.mnum = mndx
    set_uasmon(world, mon)

    # 11. strength (C 820-832; decision 8's flat cap).
    if mon.you is not None:
        new_max = uasmon_maxStr(mon)
        if strongmonst(mntmp):
            you(mon).ustr = new_max
        else:
            you(mon).ustr = min(you(mon).ustr, new_max)

    # 12/13/14. the sick / slime / strangling / glib arms are named
    # skips (no such state).

    # 15. hit points (C 859-872: the form's mhmax -- dragons
    # 4*mlvl+d(mlvl,4) above PM_GRAY_DRAGON, golems golemhp (the port
    # rolls the golem table's HP), else rnd(4) at mlevel 0 else
    # d(mlvl,8); the home-elemental x3 is False in the port -- C's
    # main dungeon answers False too).  The form starts full.
    mlvl = mntmp.mlevel
    if mntmp.mlet == S_DRAGON and mndx >= PM_GRAY_DRAGON:
        mhmax = 4 * mlvl + _d(rng, mlvl, 4) if mlvl else 4
    elif is_golem(mntmp):
        from .makemon import golemhp

        mhmax = golemhp(mndx)
    else:
        mhmax = _rnd(rng, 4) if not mlvl else _d(rng, mlvl, 8)
    mon.max_hp = mhmax
    mon.hp = mhmax

    # 16. the level proration (C 874-884: a low-level hero wears a
    # high-level form for less time).
    if mon.you is not None and you(mon).ulevel < mlvl:
        timer = timer * you(mon).ulevel // mlvl

    # 17/18/19. the skinback (named skip) / break_armor / drop_weapon.
    events += break_armor(world, mon_id, rng)
    events += drop_weapon_poly(world, mon_id, True)

    # 20. find_ac: the base AC is set by set_uasmon (decision 4); the
    # effective AC is computed by worn.uac() per query.

    # 21. the trap / blind arms (C 896-902).  The port's stuck is the
    # pit stand-in: the stuck-timer reset arm is live (the draw is C's
    # rn1(6,2)); the blind cure is live (the form may have eyes where
    # the old form was blind).
    was_blind = mon.blind > 0
    # C 896-898: the pit-timer reset draw runs under `u.utrap &&
    # u.utraptype == TT_PIT` -- the port's stuck is the trap
    # stand-in, so the draw is gated on it (an ungated draw would
    # steal a preset from every SeqRng caller).
    if mon.stuck > 0:
        mon.stuck = _rn1(rng, 6, 2)
    if was_blind and mon.you is not None and Prop.BLINDED not in you(mon).intrinsics:
        mon.blind = 0

    # 22-28. the egg / engulf / stuck-holder / steed / spoteffects /
    # pass-walls trap / see_monsters / retouch / #monster arms: named
    # skips (PLAN-POLYMORPH.md §5).

    _store_timer(mon, timer)
    return events


# ------------------------------------------------------------
# The gear loss (C: break_armor, polyself.c 1156-1302)
# ------------------------------------------------------------


def _worn_item(mon: Monster, mask: int):
    from .worn import which_armor

    return which_armor(None, mon, mask)


def _drop_worn(world: "World", mon: Monster, item, rng) -> List[Event]:
    """Take a worn item off and drop it at the hero's feet (C: the
    dropp jacket, polyself.c 1122-1154, over dropx).  The slot bit is
    cleared first (C's Armor_gone / Cloak_off / ... run before dropp)."""
    from .drop import dropx
    from .worn import setnotworn

    setnotworn(mon, item)
    return dropx(world, mon, item, rng)


def break_armor(world: "World", mon_id: str, rng) -> List[Event]:
    """C: break_armor (polyself.c 1156-1302): the anatomy-driven gear
    loss.  breakarm destroys the suit + shreds the shirt + breaks the
    cloak's clasp; sliparm drops them; the horns drop the helm;
    nohands / verysmall drop the gloves + weapon + shield + helm;
    slithy / centaur drop the boots; !has_head drops the eyewear.
    Rings stay worn even with no hands (C 1301).

    Named skips: the donning-cancel arms (no donating), the mummy
    wrapping / alchemy smock arms (the port's cloak table has neither),
    the is_flimsy helm-pierce arm (no flimsy flag), the is_whirly
    cloak/boot variants (the port's whirly predicate reads the same
    rows -- the C lines collapse to the plain ones), the surface word
    ("the floor" is the port's standing surface)."""
    from .invent import useup
    from .worn import (
        W_ARMF,
        W_ARMG,
        W_ARMH,
        W_ARMC,
        W_ARMOR,
        W_ARMS,
        W_ARMU,
        setnotworn,
    )

    mon = world.actors[mon_id]
    ptr = mon.mdata
    if ptr is None:
        return []
    events: List[Event] = []

    if breakarm(ptr):
        armor_item = _worn_item(mon, W_ARMOR)
        if armor_item is not None:
            events.append(MessageEvent("You break out of your armor!"))
            setnotworn(mon, armor_item)
            useup(world, mon_id, armor_item)
        cloak = _worn_item(mon, W_ARMC)
        if cloak is not None:
            events.append(MessageEvent(f"The clasp on your {cloak.name} breaks open!"))
            events += _drop_worn(world, mon, cloak, rng)
        shirt = _worn_item(mon, W_ARMU)
        if shirt is not None:
            events.append(MessageEvent("Your shirt rips to shreds!"))
            setnotworn(mon, shirt)
            useup(world, mon_id, shirt)
    elif sliparm(ptr):
        armor_item = _worn_item(mon, W_ARMOR)
        if armor_item is not None:
            events.append(MessageEvent("Your armor falls around you!"))
            events += _drop_worn(world, mon, armor_item, rng)
        cloak = _worn_item(mon, W_ARMC)
        if cloak is not None:
            events.append(MessageEvent(f"You shrink out of your {cloak.name}!"))
            events += _drop_worn(world, mon, cloak, rng)
        shirt = _worn_item(mon, W_ARMU)
        if shirt is not None:
            events.append(MessageEvent("You become much too small for your shirt!"))
            events += _drop_worn(world, mon, shirt, rng)

    if has_horns(ptr):
        helm = _worn_item(mon, W_ARMH)
        if helm is not None:
            events.append(MessageEvent(f"Your {helm.name} falls to the floor!"))
            events += _drop_worn(world, mon, helm, rng)

    if nohands(ptr) or verysmall(ptr):
        gloves = _worn_item(mon, W_ARMG)
        if gloves is not None:
            # C drops the weapon along with the gloves (C 1252-1257);
            # the weapon arm below covers the wielded weapon.
            events.append(MessageEvent("You drop your gloves!"))
            events += _drop_worn(world, mon, gloves, rng)
        shield = _worn_item(mon, W_ARMS)
        if shield is not None:
            events.append(MessageEvent("You can no longer hold your shield!"))
            events += _drop_worn(world, mon, shield, rng)
        helm = _worn_item(mon, W_ARMH)
        if helm is not None:
            events.append(MessageEvent(f"Your {helm.name} falls to the floor!"))
            events += _drop_worn(world, mon, helm, rng)

    if nohands(ptr) or verysmall(ptr) or slithy(ptr) or ptr.mlet == S_CENTAUR:
        boots = _worn_item(mon, W_ARMF)
        if boots is not None:
            events.append(MessageEvent("Your boots slide off your feet!"))
            events += _drop_worn(world, mon, boots, rng)

    # the eyewear arm (C 1291-1300): !has_head drops the blindfold /
    # lenses / towel (the port's W_TOOL is C's eyewear slot).
    eyewear = _worn_item(mon, W_TOOL)
    if eyewear is not None and not has_head(ptr):
        events.append(MessageEvent(f"Your {eyewear.name} falls off!"))
        events += _drop_worn(world, mon, eyewear, rng)

    # rings stay worn even when no hands (C 1301).
    return events


def drop_weapon_poly(world: "World", mon_id: str, alone: bool) -> List[Event]:
    """C: drop_weapon(alone=1) (polyself.c 1304-1345): the wielded
    weapon drops unless the form cantwield (nohands).  The
    "You find you must drop <weapon>!" line is C's; the two-weapon end
    is silent (the port's setworn clears the twoweap flag -- free)."""
    from .worn import W_WEP

    mon = world.actors[mon_id]
    ptr = mon.mdata
    if ptr is None:
        return []
    wep = None
    for it in mon.inventory:
        if it.owornmask & W_WEP:
            wep = it
            break
    if wep is None:
        return []
    if cantwield(ptr):
        return []
    events: List[Event] = []
    if alone:
        events.append(MessageEvent(f"You find you must drop your {wep.name}!"))
    events += _drop_worn(world, mon, wep, None)
    return events


# ------------------------------------------------------------
# The human form (C: polyman, polyself.c 199-268)
# ------------------------------------------------------------


def _recompute_human_max_hp(mon: Monster) -> int:
    """The human's max hp recomputed from uhpinc[] (C: newman's
    recompute, polyself.c 386-397, minus the rn1(4,8) scale -- that is
    the newman draw, not the rehumanize one).  C's polyman does NOT
    recompute uhpmax; the port's one-HP-field collapse (decision 3)
    recomputes it the newman way so the human's numbers survive the
    form.  Documented divergence."""
    if mon.you is None:
        return mon.max_hp
    hpmax = 0
    for i in range(you(mon).ulevel):
        if i < len(you(mon).uhpinc):
            hpmax += you(mon).uhpinc[i]
    return max(hpmax, 1)


def polyman(world: "World", mon_id: str, fmt: str, arg: str) -> List[Event]:
    """C: polyman(fmt, arg) -- the human form (the rehumanize half).
    The single writer of the return-to-human.  Restores the form, the
    intrinsics, the timer (0), the HP clamp (decision 3: the port has
    ONE hp field -- hp = min(hp, recomputed max) is C's clamp; the
    exact-uhp-restore arm is a named divergence)."""
    mon = world.actors[mon_id]
    if mon.you is not None:
        you(mon).rehumanized = False  # a fresh form change clears it
    events: List[Event] = []

    if is_polymorphed(mon):
        # C 207-212: restore the human's saved abilities (the port's
        # attributes are fixed -- the save is a marker), the form and
        # the gender (named skip).
        mon.mdata = MONS[PM_HUMAN]
        mon.mnum = PM_HUMAN
    set_uasmon(world, mon)

    # C 215-216: mh = mhmax = 0, mtimedone = 0 -- the port's ONE hp
    # field: the human's max is recomputed from uhpinc[] (the
    # documented divergence); the clamp is C's setuhpmax(hpmax, TRUE).
    mon.max_hp = _recompute_human_max_hp(mon)
    mon.hp = min(mon.hp, mon.max_hp)
    _store_timer(mon, 0)

    # the mimic stop (named skip), the uundetected reset (no hide
    # state), the blind cure (live: the human always has eyes).
    mon.blind = 0

    # the message (C 232: urgent_pline(fmt, arg)).
    events.append(MessageEvent(fmt % arg if "%s" in fmt else fmt))

    # the genocided-self / mimic-blocking / twoweap / pit / strangling
    # / spoteffects / see_monsters arms: named skips (the twoweap end
    # is free via setworn).
    return events


# ------------------------------------------------------------
# The timer's answer (C: rehumanize, polyself.c 1366-1418)
# ------------------------------------------------------------


def rehumanize(world: "World", mon_id: str, rng=None) -> List[Event]:
    """C: rehumanize() -- the timer's answer.  polyman("You return to
    <race> form!") + the timer clear + the death arm (the port has no
    race table, so the form word is "human").  C's uhp < 1 death arm
    cannot fire (the port's one-HP-field collapse clamps hp in
    polyman); the form-death rehumanize lives in rules.apply_damage
    (decision 6)."""
    return polyman(world, mon_id, "You return to %s form!", "human")


def tick_polymorph(world: "World", mon_id: str, rng) -> List[Event]:
    """C: nh_timeout's timer half (timeout.c 641-648): every turn,
    `if (u.mtimedone && !--u.mtimedone) rehumanize()`.  Called from
    step's hero upkeep.  DRAW-FREE for a non-polymorphed hero (the
    empty-SeqRng tripwire, PLAN-POLYMORPH.md test 31)."""
    mon = world.actors[mon_id]
    if mon.you is None or not is_polymorphed(mon):
        return []
    if you(mon).polymorph_timer <= 0:
        return []
    you(mon).polymorph_timer -= 1
    if you(mon).polymorph_timer > 0:
        return []
    if mon.mdata is not None and is_were(mon.mdata):
        # C 644-645: a lycanthrope's timer expiry runs you_unwere(FALSE)
        # (the were-creature wave, core.were); an ordinary polymorph
        # rehumanizes.
        from .were import you_unwere

        return you_unwere(world, mon_id, False, rng)
    return rehumanize(world, mon_id, rng)


def _mark_rehumanized(mon: Monster) -> None:
    """The form-death rehumanize flag (C: the mdamageu -> done_in_by
    "the round is over" signal; the mhitu attack loop reads it).  The
    flag rides the `You` extra (a hand-built Monster fixture may carry
    no extra -- the guard)."""
    if mon.you is not None:
        you(mon).rehumanized = True


# ------------------------------------------------------------
# The entry point (C: polyself, polyself.c 468-731)
# ------------------------------------------------------------


def polyself(world: "World", mon_id: str, rng, *, force: bool = False) -> List[Event]:
    """C: polyself(POLY_NOFLAGS) -- the random-poly entry point (the
    potion / trap / ring callers use it).  The system shock, the
    random pick, the 1-in-5 newman failure.  force=True skips the
    shock (C's POLY_CONTROLLED / POLY_FORCECONTROL)."""
    mon = world.actors[mon_id]

    # 1. the Unchanging arm is a named skip (no amulet of unchanging).

    # 2. the system shock (C 488-494: !Polymorph_control &&
    # !forcecontrol && !draconian && !iswere && !isvamp ->
    # rn2(20) > ACURR(A_CON) -> "You shudder for a moment." +
    # losehp(rnd(30), "system shock")).  The draconian / were / vamp
    # disjuncts are named skips (no such forms).
    if not force:
        con = you(mon).ucon if mon.you is not None else 12
        if _rn2(rng, 20) > con:
            events: List[Event] = [MessageEvent("You shudder for a moment.")]
            from .rules import apply_damage

            events += apply_damage(
                world, mon_id, _rnd(rng, 30), DamageType.MELEE, "system shock"
            )
            return events

    # 3/4. the controlled / draconian / were / vampire paths are named
    # skips (no input in the core, no dragon armor, no roles).

    # 5. the random pick (C 698-706).
    mntmp = pick_random_form(world, rng)

    # 6. the failure roll (C 712-717: !polyok || (!forcecontrol &&
    # !rn2(5)) || your_race() -> newman; else polymon).  your_race is
    # a named skip (no race system).
    if mntmp is None or _rn2(rng, 5) == 0:
        return newman(world, mon_id, rng)
    return polymon(world, mon_id, mntmp, rng)


# ------------------------------------------------------------
# The new-human path (C: newman, polyself.c 335-466)
# ------------------------------------------------------------


def newman(world: "World", mon_id: str, rng) -> List[Event]:
    """C: newman() -- the new-human path: the level shuffle, the HP/Pw
    recompute, the hunger reset, the death arm.  The XP recompute
    (rndexp), the attribute recompute (redist_attr / adjabil) and the
    sex change are named skips (the port's attributes / XP / gender are
    fixed)."""
    from .rules import apply_damage

    mon = world.actors[mon_id]
    events: List[Event] = []
    if mon.you is None:
        return events

    oldlvl = you(mon).ulevel
    newlvl = oldlvl + _rn1(rng, 5, -2)  # C 342: rn1(5, -2)
    if newlvl > MAXULEV:
        newlvl = MAXULEV
    if newlvl < 1:
        # C 343-345: the level went below 1 -> the dead arm.
        events.append(
            MessageEvent("Your new form doesn't seem healthy enough to survive.")
        )
        events += apply_damage(
            world, mon_id, mon.hp + 1, DamageType.MELEE, "unsuccessful polymorph"
        )
        return events
    # C 354-357: a level-down drops the peak by the same amount.
    if newlvl < oldlvl:
        you(mon).ulevelmax -= oldlvl - newlvl
    if you(mon).ulevelmax < newlvl:
        you(mon).ulevelmax = newlvl
    you(mon).ulevel = newlvl

    # the HP recompute (C 386-397): strip the old level-gain HP, scale
    # by rn1(4,8)/10, re-add newhp() per new level, clamp to 1/level.
    hpmax = mon.max_hp
    for i in range(oldlvl):
        if i < len(you(mon).uhpinc):
            hpmax -= you(mon).uhpinc[i]
    hpmax = rounddiv(hpmax * _rn1(rng, 4, 8), 10)
    from .experience import newhp

    for _ in range(newlvl):
        hpmax += newhp(world)
    if hpmax < newlvl:
        hpmax = newlvl
    mon.hp = rounddiv(mon.hp * hpmax, mon.max_hp) if mon.max_hp > 0 else hpmax
    mon.max_hp = hpmax

    # the Pw recompute (C 401-411): same shape with ueninc[] / newpw.
    from .energy import newpw

    enmax = you(mon).uenmax
    for i in range(oldlvl):
        if i < len(you(mon).ueninc):
            enmax -= you(mon).ueninc[i]
    enmax = rounddiv(enmax * _rn1(rng, 4, 8), 10)
    for i in range(newlvl):
        enmax += newpw(i + 1, rng)
    if enmax < newlvl:
        enmax = newlvl
    you(mon).uen = rounddiv(
        you(mon).uen * enmax, you(mon).uenmax if you(mon).uenmax > 1 else 1
    )
    you(mon).uenmax = enmax

    # the hunger reset (C 414: uhunger = rn1(500, 500) -- PLAN-HUNGER
    # §5's named hand-off, live).
    you(mon).uhunger = _rn1(rng, 500, 500)

    # the sick / stoned cures are named skips (no such state).

    # the death arm (C 419-435): uhp <= 0 -> the unsuccessful-polymorph
    # death.  The Polymorph_control arm is a named skip.
    if mon.hp <= 0:
        events.append(
            MessageEvent("Your new form doesn't seem healthy enough to survive.")
        )
        events += apply_damage(
            world, mon_id, mon.hp + 1, DamageType.MELEE, "unsuccessful polymorph"
        )
        return events

    # the newuhs(FALSE) rehumanize (C 436-443: polyman("You feel like
    # a new %s!", newform)).  The port's race table is absent, so the
    # form word is "human".
    events += polyman(world, mon_id, "You feel like a new %s!", "human")
    return events


# ------------------------------------------------------------
# The monster polymorph (C: newcham, mon.c 5286-5545)
# ------------------------------------------------------------


def newcham(
    world: "World",
    mon_id: str,
    rng,
    mntmp: Optional["PerMonst"] = None,
    show_msg: bool = False,
) -> List[Event]:
    """C: newcham(mtmp, mdat, ncflags) -- the MONSTER polymorph (the
    wand / spell / thrown-potion / m_consume_obj target).  A mons[]
    swap + the HP fraction recompute + the message; refuses a
    genocided / same-form / rider target (C 5302-5352).  Distinct from
    the hero's polyself / polymon (the hero path is polyself.c's).
    The caller keeps the "cannot be polymorphed" line for a !polyok
    target (the port's can_polymorph gate).

    `mntmp` is C's second parameter (the polyfood slimer arm, mon.c
    1427-1431, passes &mons[PM_GREEN_SLIME]); NULL (the default) is
    C's random-shape request -- the select_newcham_form walk.
    `show_msg` is C's NC_SHOW_MSG flag bit; C's other callers
    (m_consume_obj's polyfood arm) pass NO_NC_FLAGS when the monster
    is NOT in sight and the message is then dropped at the END of
    newcham (C 5533-5545) -- the port answers it here: the refusal
    arms return BEFORE the message, the success tail carries it only
    when show_msg is set."""
    mon = world.actors[mon_id]
    olddata = mon.mdata
    if olddata is None:
        return []
    # the riders are immune (C 5302-5304).
    if is_rider(olddata):
        return []
    # mdat = 0 -> the caller wants a random shape (C 5331-5347: the
    # select_newcham_form walk; the port uses the polyself-style flat
    # band pick -- named divergence).
    if mntmp is None:
        mntmp = pick_random_form(world, rng)
    if mntmp is None:
        return []
    mndx = monsndx(mntmp)
    if world.mon_state.mvitals[mndx].mvflags & G_GENOD:
        return []
    if mntmp is olddata:
        return []

    # the HP fraction recompute (C 5379-5391): newmonhp then the same
    # fraction of max as before.
    from .makemon import newmonhp

    hpn = mon.hp
    hpd = mon.max_hp
    newmonhp(world, rng, mon, mndx)
    if hpd > 0:
        mon.hp = int((hpn * mon.max_hp) / hpd)
    if mon.hp < 0 or mon.hp > mon.max_hp:
        mon.hp = mon.max_hp
    if not mon.hp:
        mon.hp = 1

    # take on the new form (C 5394).
    mon.mdata = mntmp
    mon.mnum = mndx
    old_name = mon.name
    mon.name = monname(mntmp)
    # C 5318-5324 / 5406+: the "The <old> turns into a <new>!" line
    # (NC_SHOW_MSG).  The port's rendering: the old name + the new;
    # the NO_NC_FLAGS callers (m_consume_obj's !in_sight arm, mon.c
    # 1430) get the silence C's own message-drop tail gives them.
    events: List[Event] = []
    if show_msg:
        events.append(MessageEvent(f"The {old_name} turns into a {mon.name}!"))
    if you(world.hero).usteed == mon.id:
        # C 5527-5528: a steed that has polymorphed re-checks the
        # saddle (the dismount when the new shape cannot be ridden, the
        # saddle adjust otherwise; core.steed.poly_steed, Wave 212)
        from .steed import poly_steed  # local import: no cycle

        events += poly_steed(world, mon, olddata, rng)
    return events
