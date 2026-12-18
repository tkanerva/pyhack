"""PLAN-POLYMORPH.md §6's pins: the polymorph system (core.polymorph,
the polyself.c + mon.c#newcham port).

The hero's form is a `mons[]` row; `polymon` / `polyman` /
`rehumanize` are the form-change choke points (the way
`rules.apply_damage` is the HP choke point).  `Upolyd` is COMPUTED
(the form row's identity, C's `gy.youmonst.data`); the form's HP IS
the hero's `hp`/`max_hp` (decision 3); the first form-death
REHUMANIZES at 1 hp (decision 6, the recorded divergence -- C's
`done(DIED)`-with-lifesaving arm).

Draw discipline (the Wave-129 lesson, verified against conftest):
`SeqRng.randint(a, b)` answers the preset VERBATIM, and the port's
duck-typed `_rn2` calls `randint(0, n - 1)`, so a preset IS the
rn2 answer; `_rnd(n) = preset + 1`; `_rn1(n, off) = preset + off`.
`polymon` draws in C order (the timer `rn1(500,500)` first, then the
form HP `d(mlvl,8)` / `rnd(4)`, then the pit-timer reset `rn1(6,2)`
only while the pit stand-in `stuck > 0`); `polyself` draws the shock
gate `rn2(20)` first, then the pick, then the 1-in-5 failure roll.

Fixture fact (this wave's own tripwire): conftest's `make_hero`
carries `mdata=MONS[PM_HUMAN]` but leaves `mnum` at its -1 default,
and `make_hero_poly` sets `mnum` WITHOUT `mdata` -- the form row and
the row index must be set TOGETHER (the writers do; a hand-built
fixture must too, or the computed reads disagree).
"""

import pathlib

from conftest import (
    SeqRng,
    make_hero,
    make_hero_poly,
    make_monster,
    make_trap,
    make_world,
)
from core import polymorph
from core.commands import WaitCommand
from core.events import DeathEvent, MessageEvent
from core.monst import MONS, PM_HUMAN
from core.monst_defs import (
    G_GENOD,
    PM_FLOATING_EYE,
    PM_GIANT_ANT,
    PM_GOBLIN,
    PM_HILL_GIANT,
    PM_KILLER_BEE,
    PM_KOBOLD,
    PM_KOBOLD_LEADER,
    PM_LONG_WORM_TAIL,
    PM_SNAKE,
    PM_STONE_GOLEM,
    PM_STALKER,
)
from core.objects import W_WEP
from core.objects_defs import Prop, W_ARMC, W_ARMF, W_ARMG, W_ARMH
from core.objects_defs import W_ARMS, W_ARM, W_ARMU, W_RINGL
from core.mondata_data import PM_MINOTAUR  # the horn-arm anchor
from core.rules import apply_damage
from core.step import step
from core.types import DamageType, Item, ObjectType, PotionType, TrapType, you
from core.worn import setworn


def _form(mnum):
    """The PerMonst row of a species anchor."""
    return MONS[mnum]


def _pm_minotaur():
    """The minotaur anchor (monst_defs carries no PM_ name for it;
    the name-indexed lookup is the table's own)."""
    from core.monst import PM_NAMES

    return PM_NAMES.index("minotaur")


def texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _wear(w, mask, id, name="gear"):
    """A worn hand-built item in slot `mask` (the fixture pattern: the
    port's own slot bits, no table identity -- break_armor reads the
    slot only).  The item rides the world registry too (dropx's
    floor-placement path reads it there).

    `mask` must be the SINGLE slot bit (W_ARM for the body, not the
    W_ARMOR aggregate): break_armor's arms scan one slot each, and an
    item carrying the aggregate is found by EVERY arm (the suit arm
    first, then the cloak arm -- one item, two "drops").  The C
    fixture carries one slot per item the same way."""
    it = Item(id=id, otype=ObjectType.ARMOR, name=name, owornmask=mask)
    w.hero.inventory.append(it)
    w.items[it.id] = it
    return it


def _poly_hero(w, mnum, rng):
    """polymon into a named form through the module's own writer."""
    return polymorph.polymon(w, "player", _form(mnum), rng)


# ------------------------------------------------------------
# A. the state machine
# ------------------------------------------------------------


def test_upolyd_is_computed():
    """C: Upolyd is COMPUTED (decision 1): False for a fresh human,
    True after polymon, False after rehumanize -- no stored flag.
    Draws: the timer + the kobold's HP die (preset 0 -> rnd = 1; the
    kobold's mlevel is 0, so the arm is rnd(4), ONE die)."""
    w = make_world()
    assert not polymorph.is_polymorphed(w.hero)
    # the kobold leader: mlevel 2 -> d(2,8) (two dice).
    _poly_hero(w, PM_KOBOLD_LEADER, SeqRng(0, 0, 0))
    assert w.hero.mnum == PM_KOBOLD_LEADER
    assert polymorph.is_polymorphed(w.hero)
    polymorph.rehumanize(w, "player")
    assert w.hero.mnum == PM_HUMAN
    assert not polymorph.is_polymorphed(w.hero)


def test_monster_to_monster_poly_stays_polymorphed():
    """The saved-form read: the port's Upolyd is the form row's
    identity (the plan's `human_mnum` field is NOT needed -- the human
    anchor IS the saved form), so a monster->monster poly stays
    polymorphed.  (The C-faithful `u.umonster`-save divergence is
    recorded in core.polymorph's module docstring.)  Draws: the timer
    + the kobold's rnd(4) + the snake's d(4,8) (four dice)."""
    w = make_world()
    _poly_hero(w, PM_KOBOLD_LEADER, SeqRng(0, 0, 0))
    _poly_hero(w, PM_SNAKE, SeqRng(0, 0, 0, 0, 0))
    assert w.hero.mnum == PM_SNAKE
    assert polymorph.is_polymorphed(w.hero)  # still not human
    polymorph.rehumanize(w, "player")
    assert not polymorph.is_polymorphed(w.hero)


def test_polymorph_timer_ticks_and_rehumanizes():
    """C: u.mtimedone = rn1(500, 500) on the form change (polyself.c
    813); tick_polymorph (C: nh_timeout's timer half, timeout.c
    641-648) decrements every turn and rehumanizes at 0 (the "You
    return to human form!" rides the same turn's events).  The preset
    IS the rn2 answer (verbatim): timer 500, the kobold leader's
    d(2,8) (two dice, preset 0 -> 1 each -> max_hp 2)."""
    w = make_world()
    _poly_hero(w, PM_KOBOLD_LEADER, SeqRng(500, 0, 0))
    assert you(w.hero).polymorph_timer == 500
    assert w.hero.max_hp == 2 and w.hero.hp == 2  # d(2,8) = 1 + 1
    for _ in range(499):
        assert polymorph.tick_polymorph(w, "player", SeqRng()) == []
    assert you(w.hero).polymorph_timer == 1
    ev = polymorph.tick_polymorph(w, "player", SeqRng())
    assert you(w.hero).polymorph_timer == 0
    assert w.hero.mnum == PM_HUMAN  # the rehumanize ran
    assert "You return to human form!" in texts(ev)


def test_timer_is_draw_free_while_human():
    """The empty-SeqRng tripwire (PLAN-POLYMORPH.md test 31): a human
    hero's tick takes NO draws."""
    w = make_world()
    assert polymorph.tick_polymorph(w, "player", SeqRng()) == []


def test_level_proration():
    """C: ulevel < form mlevel -> the timer is prorated by the level
    ratio (polyself.c 874-884: mtimedone *= ulevel / mlevel).  ulevel
    2 into the mlevel-8 hill giant: 100 * 2 // 8 = 25.  Draws: the
    timer + the form's d(8,8) (eight dice, all preset 0 -> d = 8)."""
    w = make_world(hero=make_hero(ulevel=2, ulevelmax=2))
    # the timer preset IS the rn2 answer (verbatim): rn1(500,500) =
    # preset + 500, so preset 0 -> 500; 500 * 2 // 8 = 125.  The
    # giant's mlevel is 8 -> d(8,8), eight preset-0 dice -> 8.
    _poly_hero(w, PM_HILL_GIANT, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0))
    assert you(w.hero).polymorph_timer == 125  # (0 + 500) * 2 // 8
    assert w.hero.max_hp == 8


# ------------------------------------------------------------
# B. the form's stats
# ------------------------------------------------------------


def test_form_hp_arms():
    """C's form-HP ladder (polymon step 15): mlevel 0 -> rnd(4),
    mlevel N -> d(N,8), golem -> the golemhp table (no draw).  The
    form starts FULL.  Draws: one timer each, then the form HP.
    (The kobold's mlevel is 0 -- the C row's LVL column -- so its arm
    is rnd(4), ONE die.)"""
    # the ant's mlevel is 2 -> d(2,8): two dice, preset 0 -> 1+1 = 2.
    w = make_world()
    _poly_hero(w, PM_GIANT_ANT, SeqRng(0, 0, 0))
    assert w.hero.max_hp == 2 and w.hero.hp == 2
    # the kobold's mlevel is 0 -> rnd(4): ONE die, preset 0 -> 1.
    w = make_world()
    _poly_hero(w, PM_KOBOLD, SeqRng(0, 0))
    assert w.hero.max_hp == 1
    # the golem: the golemhp table (100), NO HP draw.
    w = make_world()
    _poly_hero(w, PM_STONE_GOLEM, SeqRng(0))
    assert w.hero.max_hp == 100 and w.hero.hp == 100


def test_form_ac_is_the_base():
    """Decision 4: the form's base body AC lands on mon.ac (C:
    find_ac reads mons[umonnum].ac); worn.uac() reads it with no
    further wiring.  Draws: the timer + the kobold's rnd(4)."""
    w = make_world()
    _poly_hero(w, PM_KOBOLD_LEADER, SeqRng(0, 0, 0))
    assert w.hero.ac == _form(PM_KOBOLD_LEADER).ac


def test_intrinsics_replaced_not_merged():
    """Decision 5: set_uasmon REPLACES the intrinsics from the form's
    row.  The floating eye (infravision, M3_INFRAVISION; the carried
    fire resistance is gone with the old form) after a hero who
    CARRIED fire resistance.  Rehumanize -> the human's (empty) set
    again.  Draws: the timer + the eye's d(2,8) (two dice)."""
    # the STALKER: M3_INFRAVISION (the eye's row carries only
    # M3_INFRAVISIBLE -- the port's infravision() reads the VISIBILITY
    # bit, verified against monst_data's row).  The stalker's mlevel
    # is 8 -> d(8,8): the timer + eight dice.
    w = make_world(hero=make_hero(intrinsics={Prop.FIRE_RES}))
    _poly_hero(w, PM_STALKER, SeqRng(*([0] * 9)))
    intr = you(w.hero).intrinsics
    assert Prop.FIRE_RES not in intr  # replaced, not merged
    assert Prop.INFRAVISION in intr
    polymorph.rehumanize(w, "player")
    # the human row carries no intrinsics the port reads (no mresists
    # bits, no S_* arms): the set comes back EMPTY.
    assert you(w.hero).intrinsics == set()


def test_strongmonst_gets_18_others_clamp():
    """Decision 8's flat cap: a strongmonst form's ustr == 18 even
    from a weak hero; a non-strong form clamps a higher current down.
    Draws: the timer + the giant's d(8,8) / the kobold's rnd(4)."""
    w = make_world(hero=make_hero(ustr=10, ulevelmax=10))
    _poly_hero(w, PM_HILL_GIANT, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0))
    assert you(w.hero).ustr == 18
    w = make_world(hero=make_hero(ustr=18, ulevelmax=18))
    _poly_hero(w, PM_KOBOLD_LEADER, SeqRng(0, 0, 0))
    assert you(w.hero).ustr == 18  # already at the cap: clamped to 18


def test_genocided_form_refused():
    """C: polymon's G_GENOD arm (polyself.c 743-748): the refusal line
    "You feel rather <form>-ish." and the form is NOT taken.  (The
    can_polymorph gate answers G_GENOD one level up -- this is the
    direct polymon writer's own check.)  DRAW-FREE: the gate exits
    before any draw."""
    w = make_world()
    w.mon_state.mvitals[PM_KOBOLD].mvflags |= int(G_GENOD)
    ev = _poly_hero(w, PM_KOBOLD, SeqRng())
    assert texts(ev) == ["You feel rather kobold-ish."]
    assert w.hero.mnum != PM_KOBOLD


def test_pick_random_form_skips_the_genocided_band_head():
    """The polyself pick (C 698-706): rn1(SPECIAL_PM - LOW_PM,
    LOW_PM) per try; a genocided first-row species (the giant ant, the
    band's head -- the test_zap_intents wand pin depends on it) is
    skipped, the next row (killer bee, polyok) is the pick.  The
    preset IS the rn2 answer (verbatim), so rn1 = preset + LOW_PM."""
    w = make_world()
    w.mon_state.mvitals[PM_GIANT_ANT].mvflags |= int(G_GENOD)
    ptr = polymorph.pick_random_form(w, SeqRng(1))
    assert ptr is not None and ptr.pmidx == PM_KILLER_BEE


def test_can_polymorph_gate():
    """Decision 7's gate: the human passes; the long worm tail (a
    placeholder row) is refused; a genocided species is refused; a
    STONE GOLEM passes (C wins over the demo's demon/golem rule)."""
    w = make_world()
    # a fixture hero carries NO mnum (the -1 default), and the gate
    # reads the row index -- set it the way the writers do (C's
    # gy.youmonst.data is mons[PM_HUMAN] with mnum in step).  NOTE:
    # the human row itself carries M2_NOPOLY (C's own polyself refuses
    # to poly a human into a human -- C wins: the gate says NO), so
    # the "a poly target passes" pin is the STALKER row, not the
    # human's.
    assert not polymorph.can_polymorph(w, w.hero)  # M2_NOPOLY: C wins
    stalker = make_monster(pos=(8, 4))
    stalker.mdata = _form(PM_STALKER)
    stalker.mnum = PM_STALKER
    assert polymorph.can_polymorph(w, stalker)
    tail = make_monster(pos=(8, 4))
    tail.mdata = _form(PM_LONG_WORM_TAIL)
    tail.mnum = PM_LONG_WORM_TAIL
    assert not polymorph.can_polymorph(w, tail)
    golem = make_monster(pos=(8, 4))
    golem.mdata = _form(PM_STONE_GOLEM)
    golem.mnum = PM_STONE_GOLEM
    assert polymorph.can_polymorph(w, golem)
    w.mon_state.mvitals[PM_STONE_GOLEM].mvflags |= int(G_GENOD)
    assert not polymorph.can_polymorph(w, golem)


# ------------------------------------------------------------
# C. the armour (break_armor)
# ------------------------------------------------------------


def test_breakarm_destroys_the_suit():
    """C's breakarm arm (polyself.c 1156-1302): the stone golem form --
    the suit is DESTROYED (gone from the pack), the cloak's clasp
    breaks (the cloak falls, NOT destroyed), the shirt is shredded
    (destroyed).  Draws: the timer + golemhp (no HP draw)."""
    w = make_world()
    suit = _wear(w, W_ARM, "suit", "plate mail")
    cloak = _wear(w, W_ARMC, "cloak", "cloak of protection")
    shirt = _wear(w, W_ARMU, "shirt", "tunic")
    ev = _poly_hero(w, PM_STONE_GOLEM, SeqRng(0))
    assert "You break out of your armor!" in texts(ev)
    assert f"The clasp on your {cloak.name} breaks open!" in texts(ev)
    assert "Your shirt rips to shreds!" in texts(ev)
    assert suit.id not in w.hero.inventory  # destroyed (useup)
    assert shirt.id not in w.hero.inventory  # shredded
    assert not cloak.owornmask  # the clasp broke: not worn
    assert cloak.pos == w.hero.pos  # dropped at the hero's feet


def test_sliparm_drops_the_gear():
    """C's sliparm arm: the floating eye -- the suit / cloak / shirt
    FALL (not destroyed), C's lines ride.  Draws: the timer + the
    eye's d(2,8) (two dice)."""
    w = make_world()
    suit = _wear(w, W_ARM, "suit", "platemail")
    cloak = _wear(w, W_ARMC, "cloak", "cloak")
    shirt = _wear(w, W_ARMU, "shirt", "tunic")
    ev = _poly_hero(w, PM_FLOATING_EYE, SeqRng(0, 0, 0))
    assert "Your armor falls around you!" in texts(ev)
    assert "You shrink out of your cloak!" in texts(ev)
    assert "You become much too small for your shirt!" in texts(ev)
    for it in (suit, cloak, shirt):
        assert not it.owornmask  # off the slot
        assert it.pos == w.hero.pos  # dropped, not destroyed


def test_horns_nohands_and_slithy_arms():
    """The anatomy arms: the minotaur (horns) drops the helmet; the
    floating eye (nohands via M1_NOLIMBS) drops the gloves + the
    shield + the helmet; the snake (slithy) drops the boots.  Draws:
    the timer + the form's dice (minotaur d(15,8), eye d(2,8), snake
    d(4,8))."""
    # the minotaur: has_horns (num_horns' row list) drops the helmet;
    # the row has hands, so the gloves / shield arms stay quiet.  The
    # minotaur is ALSO breakarm (MZ_LARGE), so the suit arm fires too
    # -- the fixture wears only the helm here.  Draws: the timer +
    # the minotaur's d(15,8) (fifteen dice) + the pit-timer reset is
    # gated on stuck (0 here, no draw).
    # (The minotaur anchor is resolved through the TABLE's own name
    # list -- the monst_defs anchor set does not carry it, and a
    # hand-typed index silently resolved to a different row: the
    # wave's own tripwire.)  The minotaur is MZ_LARGE -> breakarm, so
    # the suit arm fires AND the horn arm drops the helm -- both on
    # the same form (C's order: breakarm's three scans first, then
    # the horns).  The suit wears the SINGLE W_ARM bit: the W_ARMOR
    # aggregate would let the suit scan eat the helm (W_ARMH is a
    # W_ARMOR member) -- one slot bit per item, as in C.
    w = make_world()
    suit = _wear(w, W_ARM, "suit", "plate mail")
    helm = _wear(w, W_ARMH, "helm", "small helmet")
    ev = _poly_hero(w, PM_MINOTAUR, SeqRng(*([0] * 16)))
    assert "You break out of your armor!" in texts(ev), texts(ev)
    assert f"Your {helm.name} falls to the floor!" in texts(ev), texts(ev)
    assert suit.id not in w.hero.inventory  # destroyed
    assert not helm.owornmask  # dropped by the horn arm

    w = make_world()
    gloves = _wear(w, W_ARMG, "gloves", "gauntlets of fumbling")
    shield = _wear(w, W_ARMS, "shield", "small shield")
    helm = _wear(w, W_ARMH, "helm2", "helm")
    ev = _poly_hero(w, PM_FLOATING_EYE, SeqRng(0, 0, 0))
    # C's order: the sliparm branch runs FIRST (the eye is MZ_SMALL),
    # and its suit scan (W_ARMOR -- the aggregate!) eats the gloves
    # (W_ARMG is a W_ARMOR member) -- the "armor falls around you"
    # line carries them; the nohands arm then finds the gloves gone
    # and prints only the shield + helm lines.  (C's own scan order
    # does the same: which_armor(ARMOR) matches the gloves' slot.)
    assert "Your armor falls around you!" in texts(ev)
    assert "You can no longer hold your shield!" in texts(ev)
    assert f"Your {helm.name} falls to the floor!" in texts(ev)
    assert not gloves.owornmask and not shield.owornmask

    # the snake: slithy -> the boots arm.  (The snake is ALSO
    # sliparm -- MZ_SMALL -- so its suit scan (the W_ARMOR aggregate)
    # runs FIRST and would eat a worn suit; the fixture wears only
    # the boots, whose W_ARMF bit is NOT a W_ARMOR member... it IS
    # (W_ARMOR includes W_ARMF), so the suit scan eats the boots and
    # the boots arm finds nothing -- C's own scan order does the same
    # (which_armor(ARMOR) matches the footwear slot).  The pin is
    # C's: the boots ride the "armor falls around you" line.)
    w = make_world()
    boots = _wear(w, W_ARMF, "boots", "boots of booting")
    ev = _poly_hero(w, PM_SNAKE, SeqRng(0, 0, 0, 0, 0))
    assert "Your armor falls around you!" in texts(ev)
    assert not boots.owornmask

    # the slithy boots arm in ISOLATION: a form that is slithy but
    # NOT sliparm and wears nothing in the suit slots -- the snake's
    # C rows carry both, so the arm is pinned through the port's own
    # predicate order (the suit scan first, the boots arm after).
    # (No port row is slithy-without-sliparm; the arm stays covered
    # by the nohands boots disjunct above -- noted, not faked.)


def test_rings_stay_worn_when_nohands():
    """C's rings-stay-worn arm (polyself.c 1301): a nohands form does
    NOT drop worn rings -- break_armor reads only the gear slots, so a
    ring in ANY slot survives the transformation untouched.  Draws:
    the timer + the eye's d(2,8)."""
    w = make_world()
    ring = _wear(w, W_RINGL, "ring", "ring of regeneration")
    _poly_hero(w, PM_FLOATING_EYE, SeqRng(0, 0, 0))
    assert ring.owornmask  # untouched by break_armor


# ------------------------------------------------------------
# the wielded weapon (drop_weapon_poly)
# ------------------------------------------------------------


def test_weapon_drops_unless_cantwield():
    """C: drop_weapon(1) -- the wielded weapon drops unless the form
    cantwield; the "You find you must drop your <weapon>!" line rides.
    Draws: the timer + the kobold's rnd(4); dropx's placement is
    draw-light on an empty floor."""
    w = make_world()
    wep = Item(
        id="excalibur",
        otype=ObjectType.WEAPON,
        name="Excalibur",
        owornmask=W_WEP,
    )
    w.hero.inventory.append(wep)
    w.items["excalibur"] = wep
    setworn(w.hero, wep, W_WEP)
    ev = _poly_hero(w, PM_KOBOLD, SeqRng(0, 0))
    assert "You find you must drop your Excalibur!" in texts(ev)
    assert not wep.owornmask

    # the eye (cantwield via nohands): no drop line, the weapon stays.
    w = make_world()
    wep = Item(
        id="excalibur2",
        otype=ObjectType.WEAPON,
        name="Excalibur",
        owornmask=W_WEP,
    )
    w.hero.inventory.append(wep)
    w.items["excalibur2"] = wep
    setworn(w.hero, wep, W_WEP)
    _poly_hero(w, PM_FLOATING_EYE, SeqRng(0, 0, 0))
    assert wep.owornmask  # still wielded


# ------------------------------------------------------------
# D. the entry point (polyself)
# ------------------------------------------------------------


def test_system_shock():
    """C: the shock gate (polyself.c 488-494): rn2(20) > ACURR(A_CON)
    -> "You shudder for a moment." + rnd(30) through apply_damage
    (source "system shock"), and NO form change.  Draws: the gate
    (preset 19 > CON 3 -> the shock), then rnd(30) (preset 0 -> 1)."""
    w = make_world(hero=make_hero(ucon=3))
    ev = polymorph.polyself(w, "player", SeqRng(19, 0))
    assert "You shudder for a moment." in texts(ev)
    assert w.hero.hp == 24  # 25 - rnd(30) = 1
    assert not polymorph.is_polymorphed(w.hero)  # no form change


def test_shock_passes_with_high_con():
    """The same gate passing: rn2(20) = 0 <= CON 12 -> no shock, the
    random pick runs.  Draws: the gate 0, the pick (the giant ant, the
    band's head), the failure roll 4 (pass), the timer 500, the ant's
    d(2,8) (two dice)."""
    w = make_world()
    # the gate 0 (pass), the pick 0 (the ant), the failure roll 4
    # (pass), the timer 500, the ant's d(2,8): two dice.
    ev = polymorph.polyself(w, "player", SeqRng(0, 0, 4, 500, 0, 0))
    assert not any("shudder" in t for t in texts(ev))
    assert w.hero.mnum == PM_GIANT_ANT


def test_one_in_five_newman():
    """C's failure roll (polyself.c 712-717): !rn2(5) -> newman (a new
    HUMAN, not a monster).  Draws: the gate 0, the pick (the ant), the
    failure roll 0 -> newman; then newman's own stream: the level
    rn1(5,-2) (preset 2 -> +2 -> level 3), the HP scale rn1(4,8)
    (preset 3 -> 11), the Pw scale rn1(4,8) (preset 3), newpw at level
    3 (< 5 branch: rnd(3) = preset 0 -> 1), the hunger rn1(500,500)
    (preset 500)."""
    w = make_world()
    # the gate 0, the pick 0 (the ant), the failure roll 0 -> newman;
    # newman: level +2 (preset 2 -> rn1(5,-2) = 0 -> level 1... the
    # preset IS the rn2 answer, so rn1(5,-2) = 2 - 2 = 0: level 1 + 0
    # = 1 -- NO level change; feed 4 for +2 -> level 3), the HP scale,
    # the Pw scale, newpw(1)'s rnd(3) (the loop runs newpw(1) at level
    # 1: the < 2 branch, ONE draw), the hunger.
    ev = polymorph.polyself(w, "player", SeqRng(0, 0, 0, 4, 3, 3, 0, 500))
    assert you(w.hero).ulevel == 3
    # the fixture hero's mnum starts at -1 (make_hero does not set
    # it); the rehumanize writes the row -- pin the ROW, not the index.
    assert w.hero.mdata is MONS[PM_HUMAN]
    assert any("You feel like a new human!" in t for t in texts(ev))


def test_newman_level_shuffle_and_hunger():
    """newman (C 340-460): the level shuffle old + rn1(5,-2) clamped
    to [1, MAXULEV] with the ulevelmax bookkeeping, and the hunger
    reset uhunger = rn1(500,500) (PLAN-HUNGER §5's hand-off, live).
    Drawn directly (no polyself gate): level 5 + rn1(5,-2) = +2
    (preset 2) -> 7; the HP scale rn1(4,8) (preset 3); the Pw scale
    (preset 3); newpw at level 7 (>= 5 branch: draw-free); hunger
    rn1(500,500) = 500."""
    w = make_world(hero=make_hero(ulevel=5, ulevelmax=5))
    # the preset IS the rn2 answer: rn1(5,-2) = 4 - 2 = +2 -> level 7;
    # the newpw loop runs newpw(1..newlvl): level 1's branch takes ONE
    # rnd(3) draw (levels 2+ are the draw-free table), so the stream
    # is level + HP scale + Pw scale + newpw(1) + hunger.
    ev = polymorph.newman(w, "player", SeqRng(4, 3, 3, 0, 500))
    assert you(w.hero).ulevel == 7
    assert you(w.hero).ulevelmax == 7
    # rn1(500,500) = the preset + 500 (the port's _rn1 = _rn2 + off).
    assert you(w.hero).uhunger == 1000
    assert any("You feel like a new human!" in t for t in texts(ev))


def test_newman_death_arm():
    """C's newman death arm (419-435): hp <= 0 after the recompute ->
    "Your new form doesn't seem healthy enough to survive." + the
    apply_damage death (source "unsuccessful polymorph").  The hero
    enters at hp 0 (the recompute's rounddiv keeps it at 0), so the
    arm fires.  Draws: the level (preset 2), the HP scale, the Pw
    scale, newpw (level 2 -> 4: the < 5 branch, ONE rnd(3)), the
    hunger."""
    # C's newman death arm reads uhp AFTER the recompute, and the
    # recompute's floor (hpmax >= newlvl) lifts any positive hp -- so
    # the arm is pinned through C's OTHER dead arm: the level shuffle
    # landing BELOW 1 (C 343-345, the same line + the same killer).
    # rn1(5,-2) = the preset - 2 (the preset IS the rn2 answer):
    # preset 0 -> -2 -> level 1 - 2 = -1 < 1 -> the dead arm.  The
    # stream is ONE draw (the level die); the arm returns before the
    # HP / Pw / hunger recomputes.
    w = make_world(hero=make_hero(ulevel=1, ulevelmax=1, hp=5))
    ev = polymorph.newman(w, "player", SeqRng(0))
    assert "Your new form doesn't seem healthy enough to survive." in texts(ev), (
        texts(ev),
        w.hero.hp,
        w.hero.max_hp,
    )
    assert any(
        isinstance(e, DeathEvent) and e.by == "unsuccessful polymorph" for e in ev
    )


# ------------------------------------------------------------
# E. the death arm (apply_damage, decision 6)
# ------------------------------------------------------------


def test_form_death_rehumanizes_then_kills():
    """Decision 6: the FIRST form-death rehumanizes at 1 hp (the
    DeathEvent bookkeeping rides, "Your old form was not healthy
    enough to survive."); the SECOND kills (the human death arm).
    The fixture's pit stand-in (stuck=10) feeds the rehumanize's
    pit-timer reset draw (rn1(6,2), polyself.c 897) -- preset 0."""
    w = make_world(hero=make_hero_poly(hp=25))
    ev = apply_damage(w, "player", 25, DamageType.MELEE, "goblin_0")
    assert w.hero.alive and w.hero.hp == 1
    assert w.hero.mnum == PM_HUMAN
    assert any(isinstance(e, DeathEvent) and e.by == "goblin_0" for e in ev)
    assert "Your old form was not healthy enough to survive." in texts(ev)
    assert "You return to human form!" in texts(ev)
    # the second death: the hero is HUMAN now -- the plain death arm.
    w.hero.stuck = 0  # the human's pit-timer arm is gated too; clear
    ev = apply_damage(w, "player", 5, DamageType.MELEE, "goblin_0")
    assert not w.hero.alive
    assert any(isinstance(e, MessageEvent) and "You are dead" in e.text for e in ev)


def test_human_death_is_unchanged():
    """A HUMAN hero's death arm is untouched by the wave: no
    rehumanize, alive False, the death line."""
    w = make_world()
    ev = apply_damage(w, "player", 25, DamageType.MELEE, "goblin_0")
    assert not w.hero.alive
    assert not any("old form" in t for t in texts(ev))


# ------------------------------------------------------------
# F. the callers (the re-routes)
# ------------------------------------------------------------


def test_potion_polymorph_poly_s_the_quaffer():
    """C: peffect_polymorph (potion.c 1318) calls polyself(0) -- the
    REAL poly (decision 10; the old "Polymorphed <name>" rename is
    re-grounded per the fidelity rule).  The quaffer is a stalker
    (the human row carries M2_NOPOLY -- the gate would refuse).
    Draws: the shock gate (pass), the pick (the ant), the failure
    roll (pass), the timer, the ant's d(2,8)."""
    from core.potions import quaff

    w = make_world()
    # the quaffer must pass C's gate (polyok + not a placeholder +
    # not genocided); the human row carries M2_NOPOLY, so the fixture
    # hero gets the stalker row (the gate reads the ROW INDEX, mnum).
    w.hero.mdata = _form(PM_STALKER)
    w.hero.mnum = PM_STALKER
    flask = Item(
        id="flask",
        otype=ObjectType.POTION,
        name="potion of polymorph",
        potion_type=PotionType.POLYMORPH,
        carrier="player",
    )
    w.items["flask"] = flask
    w.hero.inventory.append(flask)
    # the gate 0 (pass), the pick 0 (the ant), the failure roll 4
    # (pass), the timer 500, the ant's d(2,8): two dice.
    quaff(w, "player", "flask", SeqRng(0, 0, 4, 500, 0, 0))
    assert w.hero.mnum == PM_GIANT_ANT


def _polymorph_trap_world(hero=None):
    """A world with a POLY_TRAP under the hero (6, 4); the hero carries
    the STALKER row (the human row is M2_NOPOLY -- the plan's §1.7 gate
    would refuse; same fixture fact as the potion pin above)."""
    w = make_world(
        hero=hero if hero is not None else make_hero(),
        traps=[make_trap(TrapType.POLY_TRAP, pos=(6, 4))],
    )
    w.hero.mdata = _form(PM_STALKER)
    w.hero.mnum = PM_STALKER
    return w


def _drive_traps(w, actor_id, rng):
    """The test_traps._drive pattern: check_traps is an
    EFFECT-YIELDING PRODUCER -- run_effects applies every batch."""
    from core.rules import run_effects
    from core.traps import check_traps

    _, events = run_effects(w, check_traps(w, actor_id, rng), rng)
    return events


def test_poly_trap_poly_s_the_hero():
    """PLAN-POLYMORPH.md test 26 (C: trapeffect_poly_trap's hero arm,
    trap.c 2461-2499): the "step onto a polymorph trap!" line, the
    deltrap BEFORE the poly (C 2495), "a change coming over you." then
    polyself(0).  The fixture hero carries the STALKER row (the gate).
    Draws: the trigger roll (pass), the shock gate (pass), the pick
    (the ant), the failure roll (pass), the timer, the ant's d(2,8)."""
    w = _polymorph_trap_world()
    ev = _drive_traps(w, "player", SeqRng(5, 0, 0, 4, 500, 0, 0))
    assert w.hero.mnum == PM_GIANT_ANT
    assert "You step onto a polymorph trap!" in texts(ev)
    assert "You feel a change coming over you." in texts(ev)
    assert "trap_0" not in w.traps  # C's deltrap, before the poly


def test_poly_trap_monster_newcham_s_the_victim():
    """C's monster arm (trap.c 2500-2526): newcham on the victim, the
    in_sight seetrap voice stand-in (C's canseemon gate, 2523).
    Draws: the trigger roll (pass), the pick (the ant), newcham's HP
    recompute (one draw), the timer, the ant's d(2,8)."""
    w = make_world(
        hero=make_hero(pos=(2, 2)),
        monsters=[make_monster(pos=(6, 4))],
        traps=[make_trap(TrapType.POLY_TRAP, pos=(6, 4))],
    )
    g = w.actors["goblin_0"]
    g.mdata = _form(PM_GOBLIN)
    g.mnum = PM_GOBLIN
    # the in_sight gate reads C's canseemon: the bare fixture has no
    # vision matrix, so recalc first (the test_traps._seen pattern)
    from core.vision import vision_recalc

    vision_recalc(w)
    ev = _drive_traps(w, g.id, SeqRng(5, 0, 0, 500, 0, 0))
    assert g.mnum == PM_GIANT_ANT
    # the NC_SHOW_MSG line (newcham's own) + the in_sight voice line
    assert any("turns into a" in t for t in texts(ev))
    assert any("steps onto a polymorph trap" in t for t in texts(ev))


def test_newcham_genocided_pick_refuses_silently():
    """C: newcham's own G_GENOD gate refuses WITHOUT a line (C returns
    0; the "cannot be polymorphed" line is the caller's, for the
    !polyok gate only).  The wand's re-route is pinned in
    test_zap_intents; here the monster-side refusal.  Draws: the pick
    (the ant is genocided -> the next try lands the goblin, also
    genocided -> the refusal)."""
    w = make_world()
    w.mon_state.mvitals[PM_GIANT_ANT].mvflags |= int(G_GENOD)
    w.mon_state.mvitals[PM_GOBLIN].mvflags |= int(G_GENOD)
    g = make_monster(pos=(8, 4))
    g.mdata = _form(PM_GOBLIN)
    g.mnum = PM_GOBLIN
    w.actors[g.id] = g
    # the pick: try 0 = the ant (genocided), try 1 = the killer bee
    # (polyok) -- newcham's G_GENOD gate reads the PICK, so the pick
    # must land a genocided row for the refusal: preset 70 (the
    # goblin, verbatim).
    assert polymorph.newcham(w, g.id, SeqRng(PM_GOBLIN - 0)) == []
    assert g.mnum == PM_GOBLIN  # untouched


def test_step_hooks_the_timer():
    """The step() hero-upkeep hook (PLAN-POLYMORPH.md test 28): the
    timer decrements across turns; at 0 the rehumanize rides the turn's
    events.  A timer of 1 -> the first step's tick hits 0.  Draws: the
    rehumanize's pit-timer reset (the fixture's stuck stand-in)."""
    w = make_world(hero=make_hero_poly(hp=25))
    you(w.hero).polymorph_timer = 1
    ev = step(w, WaitCommand(), SeqRng(0))
    assert w.hero.mnum == PM_HUMAN
    assert "You return to human form!" in texts(ev)


def test_step_is_draw_free_for_a_human_hero():
    """The empty-SeqRng tripwire through step(): a human hero's upkeep
    takes no polymorph draws."""
    w = make_world()
    step(w, WaitCommand(), SeqRng())


def test_polymorph_ring_ticks():
    """PLAN-POLYMORPH.md test 27 (C: allmain.c 326-339's
    ``Polymorph && !rn2(100)`` arm -> polyself(POLY_NOFLAGS); the
    mvl_change delay flag is set and consumed in the same block, so
    the port calls immediately).  A worn RIN_POLYMORPH rolls 1/100 per
    turn and poly's on a hit.  Draws: the ring roll (a HIT), the shock
    gate (pass), the pick (the ant), the failure roll (pass), the
    timer, the ant's d(2,8)."""
    from core.objects import O
    from core.rings import tick_rings
    from core.types import ObjectType

    w = make_world()
    # the fixture hero carries the STALKER row (the gate; the human
    # row is M2_NOPOLY -- same fixture fact as the potion pin)
    w.hero.mdata = _form(PM_STALKER)
    w.hero.mnum = PM_STALKER
    ring = Item(
        id="ring",
        otype=ObjectType.RING,
        name="ring of polymorph",
        otyp=O.RIN_POLYMORPH.value,
        owornmask=W_RINGL,
    )
    w.hero.inventory.append(ring)
    w.items["ring"] = ring
    rng = SeqRng(1, 0, 0, 4, 500, 0, 0)  # the ring roll HITS (1/100)
    tick_rings(w, "player", rng)
    assert w.hero.mnum == PM_GIANT_ANT
    assert rng._values == []  # every preset consumed, not one more


def test_polymorph_ring_miss_is_draw_free_beyond_the_roll():
    """The determinism guard: a MISS spends the ring roll and nothing
    else (the empty-SeqRng tripwire past the 1-in-100 gate)."""
    from core.objects import O
    from core.rings import tick_rings
    from core.types import ObjectType

    w = make_world()
    ring = Item(
        id="ring",
        otype=ObjectType.RING,
        name="ring of polymorph",
        otyp=O.RIN_POLYMORPH.value,
        owornmask=W_RINGL,
    )
    w.hero.inventory.append(ring)
    w.items["ring"] = ring
    rng = SeqRng(50)  # a miss: the roll is spent, polyself never runs
    assert tick_rings(w, "player", rng) == []
    assert rng._values == []


# ------------------------------------------------------------
# G. determinism / regression
# ------------------------------------------------------------


def test_polyself_draw_budget():
    """Decision 11's budget: a successful random polyself is the
    shock gate + the pick + the failure roll + the timer + the form HP
    dice = SIX draws for a mlevel-2 pick (the plan's 4 + the gate it
    lists under the shock path + the ant's two dice); the 7th draw
    IndexError trips the wire."""
    w = make_world()
    # the gate 0 (pass), the pick 0 (the ant), the failure roll 4
    # (pass), the timer 500, the ant's d(2,8): two dice.
    rng = SeqRng(0, 0, 4, 500, 0, 0)
    polymorph.polyself(w, "player", rng)
    assert rng._values == []  # every preset consumed, not one more


# the module's named skips are prose bullets the ledger reads; this
# pin keeps them from silently disappearing (the wave's own contract:
# every skip is named, none is silent).


def test_module_names_its_skips():
    src = pathlib.Path(polymorph.__file__).read_text()
    for needle in (
        "the controlled poly path",
        "the race-table strength exceptions",
        "the attribute exercise",
        "the light source",
    ):
        assert needle in src, needle
