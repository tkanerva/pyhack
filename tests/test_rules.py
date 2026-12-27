"""Unit tests for the pure rules in core.rules.

This is the turn-engine's helper layer, not a port of one C file.  Each
function's C ancestor is listed here; where pyhack deliberately
simplifies, the docstring says so and names what it dropped.

| port symbol         | C ground truth                                    |
|---------------------|---------------------------------------------------|
| `roll(rng, x, n)`   | `d(n, x)`               rnd.c 174-188              |
| `hit_chance`        | no C function -- see the note below               |
| `melee_attack`      | the flat-stat stand-in for `hitum`/`mattacku`     |
| `resists`           | `resists_*` == `Resists_Elem`  mondata.c 128-197  |
| `apply_damage`      | `mdef->mhp -= dmg`      mhitm.c 1073-1074         |
| `heal`              | `healup(nhp, nxtra=0, ...)` potion.c 1427-1458    |
| `tick_actor`        | `nh_timeout()`          timeout.c 587-948         |
| `regen_hp`          | `regen_hp()`            allmain.c 631-686         |
| `teleport_to_floor` | `safe_teleds`           teleport.c 716-770        |

Two things a reader must not take away from this file:

1. **C's to-hit test is strict.**  `hitum` rolls `dieroll = rnd(20)` and
   hits when `tmp > dieroll` (uhitm.c 780-781); `mattacku` rolls
   `rnd(20 + i)` for attack number i and hits when `tmp > j`
   (mhitu.c 806, 912).  The port's flat melee tests `d20 <=
   hit_chance`, i.e. *inclusive*, so port threshold T is the same
   probability as C threshold T + 1.
2. **"20 - AC" is neither of C's formulas.**  Hero vs monster is
   `1 + abon + find_mac(defender) + uhitinc + sgn(Luck)*((abs(Luck)+2)/3)
   + ulevel` plus the weapon bonuses (uhitm.c 376-378, 418-424), and
   monster vs hero is `AC_VALUE(u.uac) + 10 + m_lev` (mhitu.c 708-718,
   `AC_VALUE` = hack.h 1555).  "20 - ac" matches the second only at
   ac == 5, and it *falls* where C's *rises*: the port's `Monster.ac`
   reads as an ascending defence score here, while core.worn's
   find_mac/find_ac read the same field in C's descending convention.
"""

import random

from core.events import DamageEvent, DeathEvent, MessageEvent
from core.hacklib import is_blind, is_hallucinating
from core.objects import Prop
from core.rules import (
    apply_damage,
    heal,
    hit_chance,
    interrupt_multi,
    melee_attack,
    regen_hp,
    resists,
    roll,
    tick_actor,
    teleport_to_floor,
)
from core.types import DamageType, Item, ObjectType, you
from conftest import SeqRng, make_hero, make_monster, make_world


def test_roll_sums_dice():
    """C: `d(n, x)` is `tmp = n; while (n--) tmp += RND(x);` with
    `RND(x)` == `Rand() % x` (rnd.c 79, 174-188).  The die is 0-BASED,
    which is exactly why the base n sits inside the sum: the answer lies
    in n..n*x, and n == 0 costs no draws at all (d(0, x) == 0).

    The port spells the same thing `roll(rng, x, n=1)` -- sides first,
    count second -- drawing one `randint(1, x)` per die, so each call
    consumes exactly n presets.  `randint(1, x)` is distributionally
    C's `RND(x) + 1`: 2d6 with the presets 3 and 5 is 8, the same 8 C's
    d(2, 6) gives for rn2(6) draws of 2 and 4 (2 + 2 + 4)."""
    rng = SeqRng(3, 5)
    assert roll(rng, 6, 2) == 8
    assert rng._values == []  # exactly one draw per die, no more
    rng = SeqRng(6)
    assert roll(rng, 6) == 6  # the count defaults to a single die
    assert rng._values == []


def test_hit_chance_port_model_is_twenty_minus_ac():
    """The *port's* flat-melee threshold, `20 - defender.ac`.  C has no
    such function: `hit_chance` is the simplified stand-in for the two
    real to-hit formulas (see the module docstring), and "20 - ac" is
    not either of them.

    The 15 below is also C's number for this case by coincidence: a
    goblin's `m_lev` is 0 (monsters.h 728 `LVL(0, ...)`) and the
    mattacku threshold is `AC_VALUE(u.uac) + 10 + m_lev` (mhitu.c
    709-710), i.e. uac 5 -> 15, the one AC where `10 + ac` and
    `20 - ac` agree.  With the port's inclusive test that is 15 of 20
    rolls, C's strict `rnd(20) < 15` is 14 of 20."""
    hero = make_hero()  # ac 5
    assert hit_chance(make_monster(), hero) == 15  # 20 - 5
    # the ATTACKER's own AC is in neither formula: C reads the
    # defender's find_mac() (uhitm.c 376) or the hero's u.uac
    # (mhitu.c 709), never `mon->data->ac` of the attacker.
    assert hit_chance(make_monster(ac=0), hero) == 15
    assert hit_chance(make_monster(ac=9), hero) == 15
    # ac 25 -> -5, below every possible d20 (1..20): "always misses".
    # C floors a non-positive threshold at 1 (mhitu.c 717-718) and
    # `rnd(20) < 1` is never true either -- but C's uac 25 is tmp 35,
    # i.e. always HIT, so the slope is the port's, not C's.
    assert hit_chance(make_monster(), make_hero(ac=25)) == -5


def test_melee_miss_then_hit():
    """C: `mattacku`/`hitmu` roll `d(mattk->damn, mattk->damd)` for the
    damage only *after* the hit roll has landed (mhitu.c 1187), so a
    miss spends one random number and a hit two.  The scripts below pin
    that: one preset on the miss, two on the hit.

    The port's flat-stat path models only threshold / d20 / one damage
    die.  C also widens the roll to `rnd(20 + i)` for attack i of the
    round (later attacks are easier, mhitu.c 806/912), doubles an
    undead attacker's damage at midnight (1188-1189), and lets a
    negative hero AC *soak* damage instead of blocking the hit
    (`mhm.damage -= rnd(-u.uac)`, floored at 1, 1208-1212)."""
    hero = make_hero(ac=19)  # the port's threshold: 20 - 19 = 1
    mon = make_monster(damage=2)
    # one preset only: a miss must not roll a damage die
    assert melee_attack(SeqRng(2), mon, hero) == 0  # d20 = 2 > 1
    assert melee_attack(SeqRng(1, 2), mon, hero) == 2  # d20 = 1, 1d2 = 2


def test_resistance_flags():
    """C: resistances are per-ROW table data, not species predicates.
    The `resists_*` macros are `Resists_Elem(mon, FIRE_RES)` etc.
    (monst.h 286-293), whose first test is
    `mon_resistancebits(mon)` ==
    `data->mresists | mextrinsics | mintrinsics` (monst.h 284-285)
    against that property's MR_* bit (monflag.h 62-69, `res_to_mr`
    prop.h 25-26).  Every MON() row spells its own `mresists` argument.

    The flat `is_undead` / `is_demon` / `is_golem` flags are the port's
    stand-in for that table, so each pin below is the *rule of thumb*
    of the C rows -- and every one has an exception worth knowing:

    * COLD: every M2_UNDEAD row carries MR_COLD except the vampires
      (vampire monsters.h 2285, vampire lord 2295, Vlad 2317 -- all
      `MR_SLEEP | MR_POISON` only).  That is why this suite may not
      claim "undead resist cold" as a C rule.
    * DEATH: C has no `resists_death`; the death-magic paths refuse
      `nonliving(ptr) || is_demon(ptr)` (zap.c 4322 for monsters, 2901
      and 4507 for the hero), and `nonliving(ptr)` is
      `is_undead || PM_MANES || is_golem || mlet == S_VORTEX`
      (mondata.h 218-220) -- so undead and golems are death-immune for
      the same reason.
    * FIRE: all 23 rows with M2_DEMON carry MR_FIRE; the imps are not
      M2_DEMON at all (the imp row's mresists is 0, monsters.h 563).
      No golem row has MR_FIRE *except* the flesh golem (2558) and the
      iron golem (2591), so `is_golem => not fire resistant` is the
      majority case, not the C rule.
    * SLEEP: every S_GOLEM row carries MR_SLEEP, and the sleep-gas trap
      asks for `!breathless()` as well (trap.c 1585, 2832), which the
      M1_BREATHLESS golems satisfy twice over.
    * physical damage has no resistance bit at all: MR_* is the eight
      elements fire..stone (monflag.h 62-69), so DamageType.MELEE is
      resisted by nobody (not asserted here -- apply_damage's MELEE
      cases in test_apply_damage_* already prove it lands).

    Two C follow-ups the port does not model: a resisted element still
    runs `golemeffects` (fire HEALS an iron golem, mon.c 5765-5766, and
    slows a flesh golem, 5760-5761) and the attacker's items still burn
    (`destroy_items`/`ignite_items` sit outside the resist branch,
    uhitm.c 2552-2560); and resistance is also a *vulnerability* --
    `if (resists_cold(mon)) tmp += 7` on a fire zap and
    `if (resists_fire(mon)) tmp += d(nd, 3)` on a cold one
    (zap.c 4283-4284, 4301-4302)."""
    # a plain goblin has no resistances at all (monsters.h 731: `0, 0`)
    assert not resists(make_monster(), DamageType.FIRE)
    assert resists(make_monster(is_undead=True), DamageType.COLD)
    assert resists(make_monster(is_undead=True), DamageType.DEATH)
    assert resists(make_monster(is_demon=True), DamageType.FIRE)
    assert resists(make_monster(is_golem=True), DamageType.SLEEP)
    assert not resists(make_monster(is_golem=True), DamageType.FIRE)


def test_apply_damage_single_path_and_death():
    """C: the damage lands as `mdef->mhp -= mhm.damage; if (mdef->mhp <
    1) ...` (mhitm.c 1073-1080; `DEADMONSTER(mon)` is `mhp < 1`), and a
    resisted element zeroes `mhm.damage` *before* that line, so the
    early-out at 1070-1071 returns without touching hp.  C spreads the
    same statement over a dozen functions (hmon_hitmon, mdamageu,
    zhitm, ...); pyhack funnels all of them through apply_damage, which
    is why one call is one DamageEvent, plus the DeathEvent once the
    target is at 0 or below."""
    w = make_world(monsters=[make_monster(pos=(8, 4))])  # 8 hp
    ev = apply_damage(w, "goblin_0", 3, DamageType.MELEE, "player")
    assert w.actors["goblin_0"].hp == 5
    assert isinstance(ev[0], DamageEvent)

    # 5 -> 0, i.e. the `mhp < 1` boundary: 1 hp left would still be alive
    ev2 = apply_damage(w, "goblin_0", 5, DamageType.MELEE, "player")
    assert not w.actors["goblin_0"].alive
    assert any(isinstance(e, DeathEvent) for e in ev2)


def test_resisted_damage_deals_nothing():
    """C: a resisted element zeroes the damage before it is applied, so
    the target's hp does not move:

        if (resists_cold(mdef) || defended(mdef, AD_COLD)) {
            shieldeff(...);
            pline_The("frost doesn't chill %s!", mon_nam(mdef));
            golemeffects(mdef, AD_COLD, mhm->damage);
            mhm->damage = 0;
        }

    (uhitm.c 2640-2645; the fire twin is 2552-2558.)  Note the
    follow-ups C keeps: `golemeffects` (an iron golem is *healed* by the
    fire it resists, mon.c 5765-5766) and, for fire,
    `destroy_items`/`ignite_items`, which run even on a resist
    (uhitm.c 2559-2560).  Neither is ported."""
    w = make_world(monsters=[make_monster(is_undead=True, pos=(8, 4))])
    apply_damage(w, "goblin_0", 4, DamageType.COLD, "zap:cold")
    assert w.actors["goblin_0"].hp == 8


def test_heal_without_max_gain_caps_at_max_hp():
    """C: `healup(nhp, nxtra, ...)` is

        u.uhp += nhp;
        if (u.uhp > u.uhpmax) {
            u.uhp = (u.uhpmax += nxtra);
            ...
        }

    (potion.c 1436-1441).  With nxtra == 0 -- the port's `heal()`, which
    has no nxtra argument -- the overflow is discarded, so this *looks*
    like a plain cap.  It is not one: the healing potion passes
    nxtra > 0 and permanently RAISES the maximum instead, which is the
    whole "quaff at full health for more hp" mechanic (see
    test_potions.py).  A port that hard-capped here would delete it."""
    w = make_world()  # hero: 25 hp of 25
    w.hero.hp = 20
    heal(w, "player", 12)  # 32 > 25 -> 25, max unchanged
    assert w.hero.hp == 25
    assert w.hero.max_hp == 25
    heal(w, "player", 12)  # already full: nothing to do
    assert w.hero.hp == 25
    assert w.hero.max_hp == 25


def test_teleport_lands_on_a_floor_tile():
    """C: the hero's random teleport is `safe_teleds()`
    (teleport.c 716-770): 40 tries of `nux = rnd(COLNO - 1);
    nuy = rn2(ROWNO)` accepted by `teleok(nux, nuy, FALSE)`, then a
    shuffled candidate list drawn in rings around the hero, and only if
    nothing else is free a trap square (761-767).

    `teleok` (419-444) is: not a trap (the vibrating square, and a pit
    or hole while levitating/flying, are the exceptions) AND
    `goodpos(x, y, &gy.youmonst, 0)` -- which rejects the hero's own
    square because GP_ALLOW_U is not set -- AND tele_jump_ok() AND
    in_out_region().  So both assertions are C rules: the destination
    is never the square the hero already occupies, and it is always a
    square he could stand on.  The trap half is what this test does not
    check (and `teleds` is what prints "You materialize in a different
    location!", 545-547)."""
    w = make_world()
    old = w.hero.pos
    teleport_to_floor(w, "player", random.Random(1))
    assert w.hero.pos != old
    assert w.map.is_walkable(w.hero.pos)


def test_tick_actor_poison_deals_one_damage():
    """The pyhack MODEL, not C.

    C's poison has no per-turn countdown at all: attrib.c `poisoned()`
    (316-408) rolls `i = !fatal ? 1 : rn2(fatal + ...)` ONCE and then
    either kills outright (i == 0: `loss = 6 + d(4, 6)`), takes
    `rn1(10, 6)` = 6..15 hp (i > 5) or drains an attribute -- leaving
    nothing behind to tick.  pyhack keeps a `poisoned` counter and bills
    1 hp per turn from core.rules.tick_actor instead, which is the same
    model test_mhitu.py's StatusEvent pins.

    Regeneration is a separate call in C's moveloop -- `if (u.uhp <
    u.uhpmax) regen_hp(...)` (allmain.c 291-296, drawing one
    `rn2(100)` on every hurt turn, 665-669), NOT part of `nh_timeout`.
    The port's regen_hp is its own tick in step (core.rules.regen_hp),
    so tick_actor alone still spends no draw: that is why the hp here is
    exactly 24 and the value-less SeqRng() survives."""
    w = make_world()
    w.hero.poisoned = 2
    events = tick_actor(w, "player", SeqRng())
    assert w.hero.hp == 24
    assert w.hero.poisoned == 1
    assert any(
        isinstance(e, DamageEvent) and e.damage_type == DamageType.POISON
        for e in events
    )


def test_tick_actor_blindness_and_hallucination_decrement():
    """C: both are timed `u.uprops[]` properties, and both are driven by
    the *same* loop.  `nh_timeout()` runs once per turn -- it sits in
    moveloop_core's "once-per-turn things go here" block (allmain.c
    266-274) -- and its

        if ((upp->intrinsic & TIMEOUT) && !(--upp->intrinsic & TIMEOUT))

    (timeout.c 670-671) takes exactly 1 off every timed property, so
    BLINDED and HALLUC cannot drift out of step.  Reaching 0 runs
    BLINDED's `make_blinded(0L, TRUE)` (743-751) or HALLUC's
    `make_hallucinated(0L, TRUE, 0L)` (778-783), each of which also
    calls `stop_occupation()` -- a multi-turn occupation is interrupted
    by recovering.  The port has no occupation on this path.

    Blindness has a second, separate clock in C: `u.ucreamed` (cream
    pie) is decremented outside the property loop (649-650) and the
    `Blind` macro reads both; pyhack folds them into Monster.blind."""
    w = make_world()
    w.hero.blind = 2
    w.hero.hallucinating = 2
    tick_actor(w, "player", SeqRng())
    assert w.hero.blind == 1
    assert w.hero.hallucinating == 1
    assert is_blind(w.hero)
    assert is_hallucinating(w.hero)
    tick_actor(w, "player", SeqRng())
    assert not is_blind(w.hero)
    assert not is_hallucinating(w.hero)


# ------------------------------------------------------------
# the Stoned state (Wave 244: C stoned_dialogue, timeout.c 128-185,
# + the expiry arm 671-685; the applier is rules.apply_stoned,
# potion.c 222-240)
# ------------------------------------------------------------


def test_tick_actor_stoned_dialogue_ladder_and_nomul():
    """C 128-185: every stoned turn speaks its petrification line
    (the ``stoned_texts`` ladder, index ``5 - Stoned``) and case 3
    occupies the hero with ``nomul(-3)`` + the reason + the nomovemsg;
    the counter runs down once per turn."""
    w = make_world()
    w.hero.stoned = 5
    ev = tick_actor(w, "player", SeqRng(0, 0, 0, 0, 0))
    assert w.hero.stoned == 4
    msgs = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert "You are slowing down." in msgs
    # C 150-154: case 5 cancels a positive multi (none here)
    assert w.multi == 0
    # turn 2 (i == 4): the stiffening line
    tick_actor(w, "player", SeqRng(0))
    assert w.hero.stoned == 3
    # turn 3 (i == 3): the limbs line + the nomul(-3) occupation
    ev = tick_actor(w, "player", SeqRng(0))
    msgs = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert "Your limbs have turned to stone." in msgs
    assert w.multi == -3
    assert w.multi_reason == "getting stoned"
    assert w.nomovemsg == "You can move again."
    assert w.hero.stoned == 2


def test_tick_actor_stoned_expiry_kills_with_the_delayed_killer():
    """C 671-685: when the Stoned counter runs out the hero DIES --
    the delayed killer's name (make_stoned's bookkeeping, potion.c
    239) when there is one, else "killed by petrification"."""
    w = make_world()
    w.hero.stoned = 1
    w.hero.stoned_killer = "Medusa"
    ev = tick_actor(w, "player", SeqRng(0))
    assert not w.hero.alive
    deaths = [e for e in ev if isinstance(e, DeathEvent)]
    assert len(deaths) == 1
    assert deaths[0].by == "Medusa"
    assert any("You are a statue." in e.text for e in ev if isinstance(e, MessageEvent))


def test_tick_actor_stoned_expiry_without_a_killer_is_petrification():
    """C 680: no delayed killer -> "killed by petrification"."""
    w = make_world()
    w.hero.stoned = 1
    ev = tick_actor(w, "player", SeqRng(0))
    assert not w.hero.alive
    deaths = [e for e in ev if isinstance(e, DeathEvent)]
    assert deaths[0].by == "killed by petrification"


def test_step_stoned_hero_takes_no_action():
    """The step gate: a petrifying hero is immobile (C's stoned_
    dialogue case 3 nomul(-3) occupation, timeout.c 163-171 -- the
    port reads it through the was_asleep gate like sleep / faint /
    stun)."""
    from core import MoveCommand, step

    w = make_world()
    w.hero.stoned = 5
    # the move command is IGNORED: the hero stays put while the
    # petrification counter ticks down
    step(w, MoveCommand(1, 0), SeqRng(0))
    assert w.hero.pos == (6, 4)
    assert w.hero.stoned == 4


def test_apply_stoned_sets_the_state_and_the_killer_record():
    """C 222-240 (make_stoned) + potion.c 74-79 (set_itimeout): the
    counter is SET to the new duration (C's set_itimeout assigns, not
    max), the killer name rides the death record, and the flip is
    SILENT when the msg argument is 0 (do_stone_u's live call -- C
    3937 passes (char *)0)."""
    from core.events import StatusEvent
    from core.rules import apply_stoned

    w = make_world()
    ev = apply_stoned(w, "player", 5, killer_name="Medusa")
    assert w.hero.stoned == 5
    assert w.hero.stoned_killer == "Medusa"
    # C 3937 passes msg = 0: the flip is SILENT (the carrier str is
    # the killer record, not a message -- no MessageEvent)
    assert not any(isinstance(e, MessageEvent) for e in ev)
    assert any(isinstance(e, StatusEvent) for e in ev)
    # a refresh (old > 0) SETS the new duration (C's set_itimeout) and
    # is silent too (C 231's XOR flip)
    ev = apply_stoned(w, "player", 3, killer_name="Medusa")
    assert w.hero.stoned == 3
    assert not any(isinstance(e, MessageEvent) for e in ev)
    # a 0 duration CLEARS (the make_stoned(0L) cure, set_itimeout(0))
    ev = apply_stoned(w, "player", 0)
    assert w.hero.stoned == 0


# ------------------------------------------------------------
# regen_hp (C: allmain.c regen_hp -- the hero's per-turn healing)
# ------------------------------------------------------------


def test_regen_hp_rolls_rn2_100_while_hurt():
    """C: regen_hp 665-671 -- a hurt, unencumbered hero heals when
    ``u.ulevel + ACURR(A_CON) > rn2(100)``.

    The fixture hero is level 1 with CON 12, so the threshold is 13: a
    roll of 12 heals 1, a roll of 13 misses (``>``, not ``>=``).  The
    roll is spent on EVERY hurt turn -- the draw is not the ring's --
    and the heal is silent (C sets only ``disp.botl``, there is no botl
    here).
    """
    w = make_world()
    hero = w.hero
    hero.hp = 10
    hero.max_hp = 12
    rng = SeqRng(12)
    assert regen_hp(w, rng) == []
    assert hero.hp == 11
    assert rng._values == []  # exactly one rn2(100) draw
    rng = SeqRng(13)
    assert regen_hp(w, rng) == []
    assert hero.hp == 11  # 1 + 12 == 13 is not > 13
    assert rng._values == []


def test_regen_hp_at_full_hp_costs_no_draw():
    """C's caller only enters while the hero is hurt (``u.uhp <
    u.uhpmax``, allmain.c 291-296): a full-health hero costs no
    ``rn2(100)`` draw and nothing happens (the value-less SeqRng
    proves the draw was skipped)."""
    w = make_world()  # hp == max_hp == 25
    assert regen_hp(w, SeqRng()) == []
    assert w.hero.hp == 25


def test_regen_hp_threshold_is_level_plus_con():
    """C 666: the threshold is ``u.ulevel + ACURR(A_CON)`` -- the port
    reads ``you(hero).ulevel`` plus ``current_ability(hero, "con")``
    (the base CON plus a worn CON ring's spe, the ACURR-style query)."""
    w = make_world()
    hero = w.hero
    hero.hp = 5
    you(hero).ulevel = 10  # 10 + 12 = 22
    assert regen_hp(w, SeqRng(21)) == []
    assert hero.hp == 6
    you(hero).ulevel = 1
    you(hero).ucon = 20  # 1 + 20 = 21
    assert regen_hp(w, SeqRng(20)) == []
    assert hero.hp == 7
    assert regen_hp(w, SeqRng(21)) == []
    assert hero.hp == 7


def test_regen_hp_regeneration_property_adds_a_guaranteed_point():
    """C 668-669: ``if (U_CAN_REGEN()) heal += 1;`` with U_CAN_REGEN()
    = ``Regeneration || (Sleepy && u.usleep)`` (628).  So the property
    turns the chance-based point into a GUARANTEED +1: a missed roll
    still heals 1, a made roll heals 2.  The ring of regeneration is
    the ``Regeneration`` half (core.rings no longer ticks it)."""
    w = make_world()
    hero = w.hero
    hero.hp = 5
    you(hero).intrinsics = {Prop.REGENERATION}
    assert regen_hp(w, SeqRng(99)) == []  # the roll misses
    assert hero.hp == 6  # ...but the property's +1 lands
    assert regen_hp(w, SeqRng(0)) == []  # the roll hits
    assert hero.hp == 8  # ...for 1 (roll) + 1 (property)


def test_regen_hp_encumbrance_gate_reads_hero_moved():
    """C 636: ``encumbrance_ok = (wtcap < MOD_ENCUMBER || !u.umoved)``,
    and the heal block is gated on ``encumbrance_ok || U_CAN_REGEN()``
    (665).  A hero loaded to MOD_ENCUMBER (Stressed) does NOT heal on a
    turn he MOVED -- and the roll is not spent; one who stood still
    (u.umoved false: waiting, or any non-move action) still heals."""
    w = make_world()
    hero = w.hero
    hero.hp = 5
    hero.inventory.append(
        Item(
            id="lump", otype=ObjectType.FOOD, name="lump", owt=100000, carrier="player"
        )
    )
    w.items["lump"] = hero.inventory[-1]
    from core.invent import near_capacity

    assert near_capacity(hero) >= 2  # MOD_ENCUMBER or worse
    w.hero_moved = True
    assert regen_hp(w, SeqRng()) == []  # no draw, no heal
    assert hero.hp == 5
    w.hero_moved = False
    assert regen_hp(w, SeqRng(0)) == []  # the standing-turn roll hits
    assert hero.hp == 6


def test_regen_hp_sleepy_and_asleep_adds_a_second_point():
    """C 670-671: ``if (Sleepy && u.usleep) heal++;`` -- a second extra
    point on top of U_CAN_REGEN()'s +1 (which the same condition
    already arms, 628).  The port reads Sleepy as the SLEEPY property
    (the amulet of restful sleep) and u.usleep as Monster.sleeping, so
    the condition needs BOTH halves."""
    w = make_world()
    hero = w.hero
    hero.hp = 5
    you(hero).intrinsics = {Prop.SLEEPY}
    # Sleepy but awake: no u.usleep -> the macro's AND fails
    assert regen_hp(w, SeqRng(99)) == []
    assert hero.hp == 5
    hero.sleeping = 3
    assert regen_hp(w, SeqRng(99)) == []
    assert hero.hp == 7  # U_CAN_REGEN +1 AND the (Sleepy && usleep) +1


# ------------------------------------------------------------
# interrupt_multi (C: allmain.c 1018-1026) -- the reached_full tail
# ------------------------------------------------------------


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def test_interrupt_multi_stops_a_positive_multiplier_and_speaks():
    """C 1021-1024: the gate is ``gm.multi > 0`` (a RUNNING action, not
    an immobile hero) -- nomul(0) then the message."""
    w = make_world()
    w.multi = 4
    events = interrupt_multi(w, "You are in full health.")
    assert w.multi == 0
    assert _texts(events) == ["You are in full health."]


def test_interrupt_multi_is_a_noop_below_a_positive_multiplier():
    """The gate: an idle (0) or immobile (< 0) hero is NOT interrupted
    and hears nothing -- C's ``gm.multi > 0`` disjunct."""
    w = make_world()
    assert interrupt_multi(w, "You are in full health.") == []
    w.multi = -2
    assert interrupt_multi(w, "You are in full health.") == []
    assert w.multi == -2


def test_regen_hp_reaching_full_interrupts_a_running_multi():
    """C 679 / 684-685: ``reached_full = (u.uhp == u.uhpmax)`` after the
    clamped heal, then ``interrupt_multi("You are in full health.")``.
    The message only comes out for the gm.multi > 0 (running) arm."""
    w = make_world()
    hero = w.hero
    hero.hp = 24
    hero.max_hp = 25
    w.multi = 3
    events = regen_hp(w, SeqRng(0))  # the roll hits: 1 + 12 > 0
    assert hero.hp == 25
    assert _texts(events) == ["You are in full health."]
    assert w.multi == 0


def test_regen_hp_reaching_full_is_silent_without_a_running_multi():
    """The same heal on an idle (or immobile) hero: reached_full is set
    but interrupt_multi's gate holds, so C prints nothing."""
    w = make_world()
    hero = w.hero
    hero.hp = 24
    hero.max_hp = 25
    assert regen_hp(w, SeqRng(0)) == []
    assert hero.hp == 25
    assert w.multi == 0
    hero.hp = 24
    w.multi = -2
    assert regen_hp(w, SeqRng(0)) == []
    assert hero.hp == 25
    assert w.multi == -2
