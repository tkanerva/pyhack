"""Tests for the mhitu.c port (core.mhitu) and its event processor.

The attack producers (``hitmu`` / ``mattacku`` / ``explmu``) are pure:
they emit DamageEvent / StatusEvent / MessageEvent intents and mutate
nothing, so ``rules.process_events`` is the core half that applies those
intents through the choke points.  ``mattacku`` is an effect-yielding
GENERATOR now (PLAN-MHITM-PURE.md phase 4): the tests drive it through
the ``_attacku`` helper (``rules.run_effects``), which applies each
batch before the loop resumes, and assert on the applied stream AND on
the resulting world state.  The one exception is ``u_slip_free``, which
writes the grease flag back -- as C does (mhitu.c 1077-1081).

Ground truth: src/mhitu.c -- ``missmu`` 85, ``getmattk`` 310,
``mattacku`` 491, ``u_slip_free`` 1047, ``magic_negation`` 1089,
``hitmu`` 1144, ``explmu`` 1591, ``could_seduce`` 1934, ``passiveum``
2435 -- plus the per-adtyp handlers in src/uhitm.c (``mhitm_adtyping``
4782) and the attack tables in include/monsters.h.

C's to-hit rule: ``tmp = AC_VALUE(u.uac) + 10 + mtmp->m_lev`` (708-718)
and the attack lands when ``tmp > (j = rnd(20 + i))`` (806 / 848 / 912),
so a roll of exactly ``tmp`` is the "just misses" case (814).

NOTE on the presets below: ``conftest.SeqRng.rn2(n)`` is ``value % n``
(**0-based**), so a preset of 0 is C's ``rn2(n) == 0``.  Every preset
here states the roll it feeds.
"""

import itertools

from core import WaitCommand, step
from core.events import DamageEvent, DeathEvent, MessageEvent, StatusEvent
from core.mhitu import (
    adtyp_to_damage,
    could_seduce,
    explmu,
    getmattk,
    hitmu,
    mattacku,
    magic_negation,
    missmu,
    u_slip_free,
)
from core.monst import (
    AD_ACID,
    AD_DISE,
    AD_DRIN,
    AD_DRST,
    AD_FIRE,
    AD_PHYS,
    AD_SEDU,
    AD_SLEE,
    AD_WRAP,
    MONS,
    PM_CENTIPEDE,
    PM_GOBLIN,
    PM_WOOD_NYMPH,
    PM_WRAITH,
    PM_YELLOW_LIGHT,
    PM_ZRUTY,
    Attack,
    AT_BITE,
    AT_CLAW,
    AT_ENGL,
    AT_EXPL,
    AT_HUGS,
    AT_TENT,
    AD_BLND,
)
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    W_AMUL,
    W_ARM,
    W_ARMC,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMS,
    W_ARMU,
    W_RINGL,
)
from core.rules import process_events, run_effects
from core.types import DamageType, Item, Monster, ObjectType
from core.worn import uac
from conftest import SeqRng, make_hero, make_hero_poly, make_world


def _attacku(w, mon_id: str, rng):
    """Drive the ``mattacku`` effect-yielding generator (PLAN-MHITM-PURE
    .md phase 4) and return the applied event stream -- the list the
    plain producer used to return.  ``rng`` is the producer's own
    stream (the driver's appliers draw from it too)."""
    return run_effects(w, mattacku(w, mon_id, rng), rng)[1]


def _typed(pm: int, pos=(7, 4), hp=8, **kw) -> Monster:
    """A runtime Monster carrying a PerMonst type (the mhitu path).

    Only the fields mhitu actually reads are filled in; in particular
    ``m_lev`` keeps its ``Monster`` default of 0 -- C's makemon pins
    ``mtmp->m_lev`` to the species level (adj_lev), so a test that needs
    the species level in the to-hit differential has to pass
    ``m_lev=...`` itself.
    """
    data = MONS[pm]
    assert data is not None
    return Monster(
        id=f"mon_{pm}",
        name=data.pmnames[2],
        pos=pos,
        hp=hp,
        max_hp=hp,
        ac=data.ac,
        mdata=data,
        **kw,
    )


# ------------------------------------------------------------
# adtyp_to_damage
# ------------------------------------------------------------


def test_adtyp_to_damage_mapping():
    """pyhack's DamageType has no DISEASE member, so this table is the
    port's own projection of include/monattk.h's AD_* list onto the
    damage types the turn engine uses."""
    assert adtyp_to_damage(AD_PHYS) == DamageType.MELEE
    assert adtyp_to_damage(AD_FIRE) == DamageType.FIRE
    # AD_DRST / AD_DRDX / AD_DRCO all run C's single poison handler
    # mhitm_ad_drst (uhitm.c 3122-3165)
    assert adtyp_to_damage(AD_DRST) == DamageType.POISON
    # AD_DISE (mhitm_ad_dise, uhitm.c 4593) makes the hero sick in C;
    # the closest port type is POISON (no disease status exists)
    assert adtyp_to_damage(AD_DISE) == DamageType.POISON
    assert adtyp_to_damage(AD_SLEE) == DamageType.SLEEP
    # acid has its own type and its own handler (mhitm_ad_acid, 2742)
    assert adtyp_to_damage(AD_ACID) == DamageType.ACID


# ------------------------------------------------------------
# getmattk
# ------------------------------------------------------------


class _Attacker:
    """Stand-in exposing just the ``.mdata.mattk`` shape getmattk reads."""

    def __init__(self, mattk):
        class _PM:
            pass

        pm = _PM()
        pm.mattk = tuple(mattk)
        self.mdata = pm


def test_getmattk_returns_the_indexed_attack():
    """C: getmattk (mhitu.c 310-316) starts at ``&mptr->mattk[indx]``;
    the port's 3-argument form drops only the substitutions that need a
    monster/hero (the SEDUCE=0 S_* table 320-335 and the AD_DREN scaling
    by Pw, 349-366)."""
    a = Attack(AT_CLAW, AD_PHYS, 1, 4)
    b = Attack(AT_BITE, AD_PHYS, 1, 6)
    mon = _Attacker(
        [
            a,
            b,
            Attack(AT_CLAW, AD_PHYS, 1, 4),
            Attack(0, 0, 0, 0),
            Attack(0, 0, 0, 0),
            Attack(0, 0, 0, 0),
        ]
    )
    assert getmattk(mon.mdata, 0, [0] * 6) is a
    assert getmattk(mon.mdata, 1, [0] * 6) is b


def test_getmattk_substitutes_repeated_disease_with_stun():
    """C: mhitu.c 337-347 -- ``indx > 0 && prev_result[indx - 1] >
    M_ATTK_MISS && adtyp == mptr->mattk[indx - 1].adtyp`` turns the second
    of two consecutive disease attacks into AD_STUN, so the hero cannot be
    diseased twice in one turn.  M_ATTK_MISS is 0 (include/monattk.h 108),
    so "the first attack already hit" is any nonzero result.

    C also substitutes for AD_PEST / AD_FAMN and demands that the previous
    slot carry the *same* adtyp; the port's subset only ships AD_DISE.
    The substitute goes into the caller's ``alt_attk_buf`` copy
    (344-346), never into the species table, so ``d2`` must stay AD_DISE.
    """
    from core.monst import AD_STUN

    d1 = Attack(AT_BITE, AD_DISE, 1, 4)
    d2 = Attack(AT_BITE, AD_DISE, 1, 4)
    mon = _Attacker(
        [
            d1,
            d2,
            Attack(0, 0, 0, 0),
            Attack(0, 0, 0, 0),
            Attack(0, 0, 0, 0),
            Attack(0, 0, 0, 0),
        ]
    )
    # first attack already hit -> the second disease becomes a stun
    sub = getmattk(mon.mdata, 1, [1, 0, 0, 0, 0, 0])
    assert sub.adtyp == AD_STUN
    assert d2.adtyp == AD_DISE  # the species table is never written
    # first attack missed -> no substitution (the very same Attack comes
    # back, which is only meaningful because of the line above)
    assert getmattk(mon.mdata, 1, [0, 0, 0, 0, 0, 0]) is d2


# ------------------------------------------------------------
# hitmu (a successful hit) -- produces events, no mutation
# ------------------------------------------------------------


def test_hitmu_produces_damage_event_and_message():
    """C: hitmu (mhitu.c 1144) rolls the base damage itself
    (``d(mattk->damn, mattk->damd)``, 1187), lets mhitm_adtyping add its
    bit (1191) and finally ``mdamageu()``s the hero (1258).  AD_PHYS goes
    through mhitm_ad_phys (uhitm.c 4122-4126) -> hitmsg, whose AT_BITE
    verb is "bites" (mhitu.c 44-46).  The DamageEvent is the port's
    intent form of mdamageu: the hero is untouched until process_events
    runs."""
    w = make_world()
    mon = _typed(PM_GOBLIN, pos=(7, 4))
    w.actors[mon.id] = mon
    mattk = Attack(AT_BITE, AD_PHYS, 1, 6)
    events, dmg = hitmu(w, mon.mdata, mon, w.hero, mattk, SeqRng(4))
    assert dmg == 4
    assert w.hero.alive and w.hero.hp == 25  # mhitu never mutates the hero
    de = [e for e in events if isinstance(e, DamageEvent)]
    assert len(de) == 1
    assert de[0].target == "player" and de[0].amount == 4
    assert de[0].damage_type == DamageType.MELEE and de[0].source == mon.id
    assert any(
        isinstance(e, MessageEvent) and e.text == "goblin bites!" for e in events
    )


def test_hitmu_disease_bite_adds_a_poison_status():
    """C: AD_DRST runs mhitm_ad_drst (uhitm.c 3143-3158): hitmsg first,
    then -- only on ``!rn2(8)`` -- ``poisoned(buf, A_STR, <species>,
    30, FALSE)``.  ``poisoned()`` (attrib.c 317) has no duration at all:
    it rolls ``rn2(fatal)`` (= rn2(30) here) into instant death / hp
    damage / attribute loss.  pyhack models poison as the timed
    ``Monster.poisoned`` counter instead (core.rules.tick_actor deals
    1 hp per turn -- see test_rules.py), so the port emits a timered
    StatusEvent: d(1,3) -> 2 damage, then the duration rnd(20) -> 7.
    The 1-in-8 chance and the STR loss are not modelled, and the two
    presets are exactly the port's two draws."""
    w = make_world()
    mon = _typed(PM_CENTIPEDE, pos=(7, 4))
    w.actors[mon.id] = mon
    mattk = Attack(AT_BITE, AD_DRST, 1, 3)
    # d(1,3) -> 2 ; poison duration rnd(20) -> 7
    events, dmg = hitmu(w, mon.mdata, mon, w.hero, mattk, SeqRng(2, 7))
    assert dmg == 2
    de = [e for e in events if isinstance(e, DamageEvent)][0]
    assert de.damage_type == DamageType.POISON
    se = [e for e in events if isinstance(e, StatusEvent)]
    assert len(se) == 1 and se[0].effect == "poison" and se[0].duration == 7


def test_hitmu_negative_ac_reduces_damage():
    """C: mhitu.c 1205-1212 -- ``if (mhm.damage && u.uac < 0) mhm.damage
    -= rnd(-u.uac)``, floored at 1.  A negative AC soaks damage instead
    of blocking the hit, and the draw comes AFTER the damage roll."""
    w = make_world(hero=make_hero(ac=-3))
    mon = _typed(PM_GOBLIN, pos=(7, 4))
    w.actors[mon.id] = mon
    mattk = Attack(AT_BITE, AD_PHYS, 1, 6)
    # d(1,6)=6 ; negative-AC reduction rnd(3)=3 -> 6-3=3
    events, dmg = hitmu(w, mon.mdata, mon, w.hero, mattk, SeqRng(6, 3))
    assert dmg == 3


# ------------------------------------------------------------
# missmu
# ------------------------------------------------------------


def test_missmu_plain_and_near_miss():
    """C: missmu (mhitu.c 85-100) prints ``"%s %smisses!"`` and prefixes
    "just " only when ``nearmiss && flags.verbose``; mattacku passes
    ``nearmiss = (tmp == j)`` (814), i.e. an exact tie with the d20 roll.

    pyhack's wording carries the "🛡️ " prefix and a "you"; C's
    could_seduce branch ("pretends to be friendly", 93-94) is not
    ported, so a nymph's miss is the plain message.
    """
    mon = _typed(PM_GOBLIN)
    ev = missmu(mon, Attack(AT_BITE, AD_PHYS, 1, 3))
    assert ev[0].text == "🛡️ goblin misses you!"
    ev = missmu(mon, Attack(AT_BITE, AD_PHYS, 1, 3), nearmiss=True)
    assert ev[0].text == "🛡️ goblin just misses you!"


# ------------------------------------------------------------
# explmu (an exploder detonates)
# ------------------------------------------------------------


def test_explmu_blinds_and_self_damages():
    """C: explmu (mhitu.c 1591).  ``tmp = d(damn, damd)`` (1603) is both
    the explosion's power and the blindness duration.  The AD_BLND arm
    (1623-1635) gates on ``resists_blnd``, then on the *visible*
    short-circuit ``mon_visible(mtmp) || (rnd(tmp /= 2) > u.ulevel)`` -- a
    yellow light is visible, so no extra draw -- and calls
    ``make_blinded(tmp, FALSE)`` for 10 turns.

    An AD_BLND exploder then just dies: ``if (kill_agr &&
    !DEADMONSTER(mtmp)) mondead(mtmp)`` (1660-1661).  C has no self-damage
    roll here (only the AD_COLD/FIRE/ELEC arm goes through mon_explodes);
    pyhack expresses the death as a self-directed DamageEvent carrying the
    power, which process_events turns into the DeathEvent.
    """
    w = make_world()
    yl = _typed(PM_YELLOW_LIGHT, pos=(7, 4), hp=1)
    w.actors[yl.id] = yl
    mattk = Attack(AT_EXPL, AD_BLND, 10, 20)
    # power = 10 dice of 1 = 10
    events = explmu(w, yl, w.hero, mattk, SeqRng(*([1] * 10)))
    blind = [e for e in events if isinstance(e, StatusEvent) and e.effect == "blind"]
    assert len(blind) == 1 and blind[0].duration == 10
    selfdmg = [e for e in events if isinstance(e, DamageEvent) and e.target == yl.id]
    assert len(selfdmg) == 1 and selfdmg[0].amount == 10
    # process_events turns the self-damage into the exploder's death
    out = process_events(w, events, SeqRng())
    assert not w.actors[yl.id].alive
    assert any(isinstance(e, DeathEvent) and e.target == yl.id for e in out)


# ------------------------------------------------------------
# could_seduce
# ------------------------------------------------------------


def test_could_seduce():
    """C: could_seduce (mhitu.c 1934-1981).  Returns 0 / 1 / 2: an
    animal attacker never qualifies (1943), the attacker must be S_NYMPH
    (or the amorous demon) and the attack an AD_SEDU / AD_SSEX / AD_SITM
    one (1976-1978), and then ``genagr == 1 - gendef`` decides between 1
    ("fine") and -- for a nymph only -- 2 ("wrong gender for nymph").
    Wood nymphs are M2_FEMALE (monsters.h 707), so the answer depends on
    the defender's gender: these cases use the port's male default.
    """
    nymph = _typed(PM_WOOD_NYMPH)
    goblin = _typed(PM_GOBLIN)
    hero = make_hero()  # the hero is MONS[PM_HUMAN] -- a seducible human
    sed = Attack(AT_CLAW, AD_SEDU, 0, 0)
    assert could_seduce(nymph, hero, sed) == 1
    # not a nymph species -> 0 whatever the gender
    assert could_seduce(goblin, hero, sed) == 0
    victim = _typed(PM_GOBLIN)  # a typed victim exercises the positive branch
    assert could_seduce(nymph, victim, sed) == 1
    assert could_seduce(goblin, victim, sed) == 0
    # an UNTYPED defender is never seducible (C: every monst has a
    # permonst, so this is the port's None guard)
    plain = Monster(id="bare", name="bare", pos=(0, 0), hp=1, max_hp=1, ac=0)
    assert could_seduce(nymph, plain, sed) == 0


# ------------------------------------------------------------
# mattacku (the main loop)
# ------------------------------------------------------------


def test_mattacku_goblin_hit_and_miss():
    """C: mattacku (mhitu.c 491).  The goblin is LVL(0, 6, 10, 0, -3) with
    AT_WEAP/AD_PHYS 1d4 (monsters.h 727-733), so the to-hit threshold is
    ``AC_VALUE(5) + 10 + m_lev(0) = 15`` and the roll is ``rnd(20 + 0)``:
    a hit needs tmp > roll (806), a tie is the near miss (814)."""
    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    rng = SeqRng(10, 3)  # roll 10 < 15 -> hit; d(1,4)=3
    hit = _attacku(w, g.id, rng)
    assert any(isinstance(e, DamageEvent) and e.amount == 3 for e in hit)
    assert any(isinstance(e, MessageEvent) and e.text == "goblin hits!" for e in hit)
    rng = SeqRng(20)  # roll 20 > 15 -> miss, not near
    miss = _attacku(w, g.id, rng)
    assert any(
        isinstance(e, MessageEvent) and "misses you" in e.text and "just" not in e.text
        for e in miss
    )
    rng = SeqRng(15)  # roll 15 == tmp -> near miss
    near = _attacku(w, g.id, rng)
    assert any("just misses" in e.text for e in near if isinstance(e, MessageEvent))


def test_mattacku_stops_when_hero_falls():
    """C: the attack loop (768-930) has no "hero died" test because
    mdamageu() -> done_in_by() never returns, so a fatal first claw ends
    the round.  The zruty is LVL(9, 8, 3, 0, 0) with 3d4/3d4/3d6
    (monsters.h 1195-1202), i.e. tmp = AC 5 + 10 + its level (9 in C; the
    port's ``_typed`` leaves m_lev 0, giving 15) -- a roll of 5 hits
    either way -- and a 3d4 of 1,1,1 = 3 damage kills the 2-hp hero.

    The second and third attacks would roll rnd(21) / rnd(22) and are
    never reached, so the presets stop after the first damage roll.

    The hero is POLYMORPHED: the polymorph wave's decision-6 arm
    rehumanizes a form-death at 1 hp, so the death path is pinned
    through the form (PLAN-POLYMORPH.md).  The rehumanize (and the
    whole polyman path) is DRAW-FREE in the port -- the C pit-timer
    reset of polymon does not ride the rehumanize -- so the preset
    stream is unchanged.  The `rehumanized` flag (set by the
    decision-6 arm, read by the loop's per-attack gate) ends the
    round after the fatal claw.
    """
    w = make_world(hero=make_hero_poly(hp=2, stuck=10))
    z = _typed(PM_ZRUTY)  # 3 melee attacks (3d4 / 3d4 / 3d6)
    w.actors[z.id] = z
    # roll 5 -> hit; the first claw's 3d4 = 1+1+1 = 3 kills the 2-hp
    # hero, so only ONE attack's worth of events is produced.  The
    # driver (run_effects) applies the hit at the yield point: the
    # applied stream carries the DamageEvent plus the death tail (the
    # driver's apply_damage message=False: the DeathEvent and the
    # death line), and the rehumanize's "the round is over" flag ends
    # the attack loop (the mhitu per-attack gate).
    # 5 -> the hit roll; 1,1,1 -> the 3d4 claw (= 3, the lethal hit);
    # the rehumanize is draw-free, so nothing follows.
    rng = SeqRng(5, 1, 1, 1)
    ev = _attacku(w, z.id, rng)
    assert sum(1 for e in ev if isinstance(e, DamageEvent)) == 1
    assert any(isinstance(e, DeathEvent) for e in ev)
    # the form-death rehumanized (decision 6): alive at 1 hp.
    assert w.hero.alive and w.hero.hp == 1


def test_mattacku_reads_the_live_hero_hp_not_a_shadow_projection():
    """The attack loop's stop decision reads the APPLIED ``hero.hp`` (the
    driver applied the last batch at the yield point), not a local
    projection.

    The old ``hero_hp -= dmg`` ledger subtracted the RAW damage even when
    ``apply_damage`` answered a resistance and swallowed the DamageEvent
    (the same shadow-simulation PLAN-MHITM-PURE.md section 2 rejected): a
    fire-resistant hero would have been treated as dead after one 18-point
    fire bite and the second attack would never have been produced.  Here
    the two-attack fire monster's bites both land (j = 5 < tmp), both are
    resisted (the FIRE_RES intrinsic), the hero keeps all 5 hp and the
    loop MUST run the second attack -- two hit lines.

    Draws: j = 5 and the 3d6 (6+6+6) per attack.
    """
    from dataclasses import replace

    from core.monst import NO_ATK
    from core.objects import Prop
    from core.types import you

    fire_biter = replace(
        MONS[PM_ZRUTY],
        mattk=(
            Attack(AT_BITE, AD_FIRE, 3, 6),
            Attack(AT_CLAW, AD_FIRE, 3, 6),
            NO_ATK,
            NO_ATK,
            NO_ATK,
            NO_ATK,
        ),
    )
    w = make_world(hero=make_hero(hp=5))
    you(w.hero).intrinsics.add(Prop.FIRE_RES)
    z = Monster(
        id="fire_biter_0",
        name="fire biter",
        pos=(7, 4),
        hp=8,
        max_hp=8,
        ac=fire_biter.ac,
        mdata=fire_biter,
    )
    w.actors[z.id] = z
    ev = _attacku(w, z.id, SeqRng(5, 6, 6, 6, 5, 6, 6, 6))
    hits = [
        e for e in ev if isinstance(e, MessageEvent) and e.text.startswith("fire biter")
    ]
    assert len(hits) == 2  # the loop continued after the resisted bite
    assert w.hero.hp == 5  # both bites resisted
    assert w.hero.alive
    assert not any(isinstance(e, DamageEvent) for e in ev)


def test_mattacku_ignores_monsters_without_mdata():
    """Port guard: C's every monst has a permonst, so mattacku indexes
    ``mtmp->data->mattk`` unconditionally (495 / 786)."""
    w = make_world()
    g = Monster(
        id="plain", name="goblin", pos=(7, 4), hp=8, max_hp=8, ac=10, mdata=None
    )
    w.actors[g.id] = g
    rng = SeqRng()
    assert _attacku(w, g.id, rng) == []


# ------------------------------------------------------------
# process_events (the pure core applies the intents)
# ------------------------------------------------------------


def test_process_events_applies_damage_and_status():
    """The choke points: damage goes through apply_damage, the StatusEvent
    through the (port-only) timed-property writer.  C's poison is instant
    -- ``poisoned()`` (attrib.c 317) rolls rn2(fatal) into hp/attribute
    loss and leaves nothing behind -- so the countdown here is the
    pyhack model (core.rules.tick_actor bills 1 hp per turn), not a C
    field."""
    w = make_world()
    produced = [
        MessageEvent("goblin bites!"),
        DamageEvent(
            target="player", amount=3, damage_type=DamageType.MELEE, source="mon_70"
        ),
        StatusEvent("player", "poison", 7),
    ]
    out = process_events(w, produced, SeqRng())
    assert w.hero.hp == 22
    assert w.hero.poisoned == 7
    # the produced intents are replaced, not duplicated
    assert sum(1 for e in out if isinstance(e, DamageEvent)) == 1
    assert any(isinstance(e, MessageEvent) and "poison" in e.text for e in out)


def test_process_events_lethal_damage_kills_the_hero():
    """C: mdamageu() -> done_in_by() -> done(DIED) once u.uhp < 1
    (uhitm.c 1918-1926).  The port turns that into a DeathEvent.
    The hero is POLYMORPHED: the decision-6 arm rehumanizes a
    form-death at 1 hp instead (PLAN-POLYMORPH.md -- the human death
    arm is unchanged and pinned by the starvation suites)."""
    w = make_world(hero=make_hero_poly(hp=2))
    w.hero.hp = 2
    out = process_events(
        w,
        [
            DamageEvent(
                target="player", amount=5, damage_type=DamageType.MELEE, source="mon_70"
            )
        ],
        SeqRng(),
    )
    # the form-death rehumanized (decision 6): alive at 1 hp, the
    # DeathEvent bookkeeping rides (C's done(DIED) killer).
    assert w.hero.alive and w.hero.hp == 1
    assert any(isinstance(e, DeathEvent) and e.target == "player" for e in out)
    assert any(
        "old form was not healthy enough" in e.text
        for e in out
        if isinstance(e, MessageEvent)
    )


# ------------------------------------------------------------
# step() integration: a typed monster attacks through mhitu
# ------------------------------------------------------------


def test_step_typed_monster_uses_mhitu_path():
    """A monster with a permonst goes through mattacku, so the to-hit
    differential is C's (roll 10 < 15 -> hit, d(1,4) = 3)."""
    g = _typed(PM_GOBLIN)
    w = make_world(monsters=[g])
    # goblin hits for 3; the trailing 0 is the end-of-turn movement
    # ration's rounding die (Wave 63, allmain.c 235)
    ev = step(w, WaitCommand(), SeqRng(10, 3, 0))
    assert w.hero.hp == 22
    assert any(isinstance(e, MessageEvent) and e.text == "goblin hits!" for e in ev)


def test_step_flat_monster_keeps_simple_path():
    """The flat-stat demo monsters have no permonst, so step falls back to
    rules.melee_attack -- pyhack's pre-mhitu path (hit when
    ``d20 <= 20 - ac``, damage = 1d``Monster.damage``).  C has no such
    path: every monst carries a permonst and attacks through mattacku."""
    from conftest import make_monster

    g = make_monster(pos=(7, 4))  # no mdata
    w = make_world(monsters=[g])
    ev = step(w, WaitCommand(), SeqRng(1, 2))  # simple: d20=1 hit, 1d2=2
    assert w.hero.hp == 23
    assert any(
        isinstance(e, MessageEvent) and "hits you for 2 damage" in e.text for e in ev
    )


# ------------------------------------------------------------
# defence integration (PLAN-ARMOR.md): the hit differential reads the
# COMPUTED effective AC (core.worn.uac), and AC_VALUE draws only when
# it is negative
# ------------------------------------------------------------


def _add_gear(w, otyp: ObjType, mask: int, name: str, spe: int = 0) -> Item:
    """Carry a fine-identity gear item on the hero, pre-worn with
    `mask`."""
    it = Item(
        id=f"gear_{otyp.name}",
        otype=ObjectType.ARMOR,
        name=name,
        otyp=otyp.value,
        oclass=int(OBJECTS[otyp.value].oclass),
        spe=spe,
        owornmask=mask,
        carrier="player",
    )
    w.hero.inventory.append(it)
    w.items[it.id] = it
    return it


def test_mattacku_geared_hero_uses_effective_ac():
    """Chain-mail hero (base 10, effective 5 -- the demo hero's flat AC)
    vs the goblin (mlevel 0): threshold 15, but computed through uac
    (C: find_ac, do_wear.c 2478-2491, feeds u.uac, which mattacku 709
    reads; the raw ``hero.ac`` would have given 20)."""
    w = make_world(hero=make_hero(ac=10))
    _add_gear(w, ObjType.CHAIN_MAIL, W_ARM, "chain mail")
    assert uac(w, w.hero) == 5
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    rng = SeqRng(14, 3)  # roll 14 -> hit; d(1,4)=3
    hit = _attacku(w, g.id, rng)
    assert any(isinstance(e, DamageEvent) and e.amount == 3 for e in hit)
    assert any(isinstance(e, MessageEvent) and e.text == "goblin hits!" for e in hit)
    rng = SeqRng(15)  # roll 15 == tmp -> near miss
    near = _attacku(w, g.id, rng)
    assert any(isinstance(e, MessageEvent) and "just misses" in e.text for e in near)
    rng = SeqRng(16)  # roll 16 -> miss
    miss = _attacku(w, g.id, rng)
    assert any(
        isinstance(e, MessageEvent) and "misses you" in e.text and "just" not in e.text
        for e in miss
    )


def test_mattacku_undead_at_midnight_deals_double_damage():
    """The wraith is the subset's undead (M2_UNDEAD, monsters.h 2343):
    C's hitmu rolls the base damage and then, for
    ``is_undead(mdat) || is_vampshifter(mtmp)`` at ``midnight()``, rolls
    the same ``d(damn, damd)`` a second time (mhitu.c 1187-1189) -- the
    two are added into ONE damage figure.  ``midnight()`` is
    ``getlt()->tm_hour == 0`` (calendar.c 222-226); pyhack samples it
    once per world into World.midnight.

    The wraith is LVL(6, 12, 4, 15, -6) with AT_TUCH/AD_DRLI 1d6, so the
    midnight case is 4 + 4 = 8.  (C then also gives AD_DRLI a 1-in-3
    ``losexp`` chance -- uhitm.c 2482-2484 -- which does not change the
    damage and is not modelled.)
    """
    w = make_world()
    z = _typed(PM_WRAITH, pos=(7, 4), hp=10)
    w.actors[z.id] = z
    w.midnight = True
    rng = SeqRng(1, 4, 4)  # hit 1; die 4; +die 4
    ev = _attacku(w, z.id, rng)
    amts = [e.amount for e in ev if isinstance(e, DamageEvent) and e.target == "player"]
    assert amts == [8]

    w2 = make_world()
    z2 = _typed(PM_WRAITH, pos=(7, 4), hp=10)
    w2.actors[z2.id] = z2
    w2.midnight = False
    rng2 = SeqRng(1, 4)  # hit 1; die 4
    ev2 = _attacku(w2, z2.id, rng2)
    amts2 = [
        e.amount for e in ev2 if isinstance(e, DamageEvent) and e.target == "player"
    ]
    assert amts2 == [4]


def test_mattacku_negative_ac_rolls_ac_value_first():
    """Full gear + a +2 ring pushes the hero to effective AC -2: the
    AC_VALUE draw precedes the d(20) hit roll, and hitmu's damage
    reduction reads that same computed AC.

    C: ``AC_VALUE(AC) = (AC) >= 0 ? (AC) : -rnd(-(AC))`` (hack.h 1555),
    evaluated at mhitu.c 709 -- so a non-negative AC costs no draw and a
    negative one consumes rnd(|AC|) before the hit roll.  The gear ACs
    (include/objects.h): chain mail 5, elven cloak 1, helmet 1, small
    shield 1, leather gloves 1, low boots 1, and find_ac subtracts a
    worn ring of protection's spe (do_wear.c 2492-2495), giving
    10 - 10 - 2 = -2.
    """
    w = make_world(hero=make_hero(ac=10))
    for mask, otyp, name in (
        (W_ARM, ObjType.CHAIN_MAIL, "chain mail"),  # 5
        (W_ARMC, ObjType.ELVEN_CLOAK, "elven cloak"),  # 1
        (W_ARMH, ObjType.HELMET, "helmet"),  # 1
        (W_ARMS, ObjType.SMALL_SHIELD, "small shield"),  # 1
        (W_ARMG, ObjType.LEATHER_GLOVES, "leather gloves"),  # 1
        (W_ARMF, ObjType.LOW_BOOTS, "low boots"),  # 1
    ):
        _add_gear(w, otyp, mask, name)
    _add_gear(
        w, ObjType.RIN_PROTECTION, W_RINGL, "ring of protection", spe=2
    )  # effective AC: 10 - 10 - 2 = -2
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    # draws: ac_value(-2) = -rnd(2) -> 2 (so -2); d20 roll 7 <= tmp 8
    # -> hit; d(1,4) = 4; reduction rnd(2) = 1 -> 3
    rng = SeqRng(2, 7, 4, 1)
    ev = _attacku(w, g.id, rng)
    assert any(isinstance(e, DamageEvent) and e.amount == 3 for e in ev)
    assert any(isinstance(e, MessageEvent) and e.text == "goblin hits!" for e in ev)
    # a miss: only the AC_VALUE + hit draws happen
    rng = SeqRng(2, 16, 99, 99)
    ev = _attacku(w, g.id, rng)
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert rng._values == [99, 99]


# ------------------------------------------------------------
# Phase 3 of PLAN-ARMOR.md: the mhitu.c defence details
# (magic_negation + u_slip_free) -- implemented, tested, with no
# live call site in pyhack yet.  C's call sites, for when they land:
#   u_slip_free   -- mhitm_ad_drin (uhitm.c 3232, the AT_TENT/AD_DRIN
#                    brain drain), mhitm_ad_stck (3380, the grab) and
#                    mhitm_ad_phys's AT_HUGS branch (4025)
#   magic_negation -- mhitm_mgc_atk_negated (uhitm.c 86), where
#                    ``negated = !(rn2(10) >= 3 * armpro)``, and
#                    gaze resistance (insight.c 1800)
# ------------------------------------------------------------

_worn_ids = itertools.count()
# fine oclass -> coarse ObjectType for the Item field
_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.RING): ObjectType.RING,
    int(ObjClass.AMULET): ObjectType.AMULET,
    int(ObjClass.WEAPON): ObjectType.WEAPON,
}


def _wear(
    w,
    otyp: ObjType,
    mask: int,
    name: str | None = None,
    spe=0,
    cursed=False,
    greased=False,
) -> Item:
    """Carry a fine-identity item on the hero, pre-worn with ``mask``
    (0 = carried, not worn)."""
    o = OBJECTS[otyp.value]
    it = Item(
        id=f"ph3_{next(_worn_ids)}",
        otype=_COARSE[int(o.oclass)],
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        spe=spe,
        cursed=cursed,
        greased=greased,
        owornmask=mask,
        carrier="player",
    )
    w.hero.inventory.append(it)
    w.items[it.id] = it
    return it


def _attacker(name="angler") -> Monster:
    """A bare attacker stand-in (only its name matters here)."""
    return Monster(id=f"atk_{name}", name=name, pos=(7, 4), hp=5, max_hp=5, ac=5)


# magic_negation (C: mhitu.c) -------------------------------------------


def test_magic_negation_table():
    """C: magic_negation (mhitu.c 1089-1137).  mc is the MAX of the worn
    armor slots' ``a_can`` (1102-1105), never a sum; extrinsic Protection
    (EProtection -- the amulet of guarding) then adds 2 instead of 1 and
    the total is capped at 3 (1121-1126).  Nothing worn answers 0 unless
    the hero has *intrinsic* Protection (HProtection && u.ublessed, or
    uspellprot, 1127-1135), which pyhack does not model.

    a_can values (include/objects.h, the ``can`` field): leather jacket 0,
    leather armor 1, chain mail 1, plate mail 2, oilskin cloak 2.
    """
    # nothing worn -> 0
    w = make_world()
    assert magic_negation(w.hero) == 0

    # the plan's "leather 0": the leather JACKET has a_can 0
    w = make_world()
    _wear(w, ObjType.LEATHER_JACKET, W_ARM)
    assert magic_negation(w.hero) == 0
    # (correction vs the plan's arithmetic, as in its status note: worn
    # LEATHER_ARMOR has a_can 1)
    w = make_world()
    _wear(w, ObjType.LEATHER_ARMOR, W_ARM)
    assert magic_negation(w.hero) == 1

    # plate (a_can 2)
    w = make_world()
    _wear(w, ObjType.PLATE_MAIL, W_ARM)
    assert magic_negation(w.hero) == 2

    # the MAX over the worn slots, not a sum (chain 1 + oilskin 2 -> 2)
    w = make_world()
    _wear(w, ObjType.CHAIN_MAIL, W_ARM)
    _wear(w, ObjType.OILSKIN_CLOAK, W_ARMC)
    assert magic_negation(w.hero) == 2

    # plate + amulet of guarding -> 2 + 2 = 4 -> capped at 3
    w = make_world()
    _wear(w, ObjType.PLATE_MAIL, W_ARM)
    _wear(w, ObjType.AMULET_OF_GUARDING, W_AMUL)
    assert magic_negation(w.hero) == 3

    # amulet of guarding alone -> 2 (the plan's Phase-3 semantics: with no
    # other Protection source in the subset, the worn amulet IS the
    # protection source)
    w = make_world()
    _wear(w, ObjType.AMULET_OF_GUARDING, W_AMUL)
    assert magic_negation(w.hero) == 2

    # an UNWORN amulet gives nothing; a non-guarding amulet neither
    w = make_world()
    _wear(w, ObjType.AMULET_OF_GUARDING, 0)
    assert magic_negation(w.hero) == 0
    w = make_world()
    _wear(w, ObjType.AMULET_OF_ESP, W_AMUL)
    assert magic_negation(w.hero) == 0


# u_slip_free (C: mhitu.c) ----------------------------------------------


def test_u_slip_free_greased_cloak_sheds_a_hug():
    """C: u_slip_free (mhitu.c 1047-1085) -- ``obj = uarmc ? uarmc : uarm``
    (1057), then uarmu (1058-1059); a greased or OILSKIN_CLOAK piece makes
    the monster slip.  The message is ``"%s %s your %s %s!"`` (1067) with
    the "grabs you, but cannot hold onto" verb for anything but AD_WRAP.

    The grease roll is ``if (obj->greased && !rn2(2))`` (1077), so a preset
    of 0 wears the grease off and adds one more message; preset 1 keeps
    it.
    """
    w = make_world()
    cloak = _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True)
    mon = _attacker()
    mattk = Attack(AT_HUGS, AD_PHYS, 0, 0)
    # not cursed: the rn2(3) refusal draw is short-circuited away;
    # grease roll preset 1 -> rn2(2) == 1 -> the grease stays
    slipped, events = u_slip_free(w, mon, mattk, SeqRng(1))
    assert slipped is True
    assert cloak.greased is True
    assert [e.text for e in events] == [
        "angler grabs you, but cannot hold onto your greased " "leather cloak!"
    ]


def test_u_slip_free_engulf_never_slips():
    """C: 1053-1055 -- ``if (mattk->aatyp == AT_ENGL) return FALSE`` before
    any gear is read: greased armor does not protect against being
    swallowed."""
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True)
    # AT_ENGL is excluded before any gear is read: no rng draw
    slipped, events = u_slip_free(
        w, _attacker(), Attack(AT_ENGL, AD_WRAP, 1, 6), SeqRng()
    )
    assert slipped is False
    assert events == []


def test_u_slip_free_no_gear_does_not_slip():
    """C: with uarmc/uarm/uarmu all NULL, ``obj`` is NULL, the protection
    test is false and no rng is touched (1065-1066)."""
    w = make_world()
    slipped, events = u_slip_free(
        w, _attacker(), Attack(AT_HUGS, AD_PHYS, 0, 0), SeqRng()
    )
    assert slipped is False
    assert events == []


def test_u_slip_free_cloak_suit_shirt_fallback():
    """C: 1057-1059 -- the fallback chain is ``uarmc`` (cloak), else
    ``uarm`` (suit), else ``uarmu`` (shirt); only the first one found is
    tested, so a bare suit/shirt can protect too.  Every case keeps the
    grease (preset 1 -> rn2(2) == 1), so exactly one message is
    produced."""
    mon = _attacker()
    hug = Attack(AT_HUGS, AD_PHYS, 0, 0)
    # no cloak: the greased suit protects
    w = make_world()
    _wear(w, ObjType.CHAIN_MAIL, W_ARM, greased=True)
    slipped, _ = u_slip_free(w, mon, hug, SeqRng(1))
    assert slipped is True
    # no cloak / suit: the greased shirt protects
    w = make_world()
    _wear(w, ObjType.HAWAIIAN_SHIRT, W_ARMU, greased=True)
    slipped, _ = u_slip_free(w, mon, hug, SeqRng(1))
    assert slipped is True
    # with both, the cloak wins the message
    w = make_world()
    _wear(w, ObjType.CHAIN_MAIL, W_ARM, greased=True)
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True)
    slipped, events = u_slip_free(w, mon, hug, SeqRng(1))
    assert slipped is True
    assert [e.text for e in events] == [
        "angler grabs you, but cannot hold onto your greased " "leather cloak!"
    ]


def test_u_slip_free_brain_drain_is_parried_by_the_helmet():
    """C: 1060-1061 -- ``if (mattk->adtyp == AD_DRIN) obj = uarmh``
    *overrides* the cloak/suit/shirt choice (a mind flayer's tentacles go
    for the head), and it overrides it with uarmh alone: a bare helmet
    means nothing protects, even under a greased cloak."""
    mon = _attacker("mind flayer")
    drain = Attack(AT_TENT, AD_DRIN, 0, 0)
    # a worn greased cloak is ignored for AD_DRIN; the greased helmet
    # protects
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True)
    _wear(w, ObjType.HELMET, W_ARMH, greased=True)
    slipped, events = u_slip_free(w, mon, drain, SeqRng(1))
    assert slipped is True
    assert [e.text for e in events] == [
        "mind flayer grabs you, but cannot hold onto your greased " "helmet!"
    ]
    # a non-greased helmet does NOT protect, even with a greased cloak
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True)
    _wear(w, ObjType.HELMET, W_ARMH)
    slipped, events = u_slip_free(w, mon, drain, SeqRng())
    assert slipped is False
    assert events == []


def test_u_slip_free_oilskin_cloak():
    """C: 1065 -- ``obj->greased || obj->otyp == OILSKIN_CLOAK``: an
    oilskin cloak is slippery without grease.  The adjective
    (``obj->greased ? "greased" : "slippery"``) and the AD_WRAP verb
    ("slips off of") both come from 1067-1070.

    C names the piece with ``(obj->greased ||
    objects[obj->otyp].oc_name_known) ? xname(obj) :
    cloak_simple_name(obj)`` (1073-1075) -- an *unidentified* oilskin
    cloak reads "slippery cloak", not "slippery oilskin cloak".  pyhack
    has no name knowledge yet, so the test pins the identified wording.
    """
    w = make_world()
    cloak = _wear(w, ObjType.OILSKIN_CLOAK, W_ARMC)  # slippery, not greased
    mon = _attacker()
    # the AD_WRAP verb is "slips off of"; nothing is drawn (not cursed,
    # not greased)
    slipped, events = u_slip_free(w, mon, Attack(AT_HUGS, AD_WRAP, 0, 0), SeqRng())
    assert slipped is True
    assert cloak.greased is False
    assert [e.text for e in events] == [
        "angler slips off of your slippery oilskin cloak!"
    ]


def test_u_slip_free_cursed_gear_fails_one_third():
    """C: 1064-1066 -- ``(!obj->cursed || rn2(3))``: a cursed piece still
    protects 2 times in 3.  The rn2(3) is drawn only when the piece is
    cursed (short-circuit), and the grease roll only when the protection
    actually fires."""
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True, cursed=True)
    mon = _attacker()
    hug = Attack(AT_HUGS, AD_PHYS, 0, 0)
    # cursed: the protection fails when rn2(3) == 0 (preset 0 -> 0)
    rng = SeqRng(0)
    slipped, events = u_slip_free(w, mon, hug, rng)
    assert slipped is False
    assert events == []
    assert rng._values == []  # exactly the one cursed draw
    # ...and it holds when the roll is nonzero (preset 2 -> rn2(3) == 2);
    # the grease roll (preset 1 -> rn2(2) == 1) keeps the grease
    w = make_world()
    cloak = _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True, cursed=True)
    rng = SeqRng(2, 1)
    slipped, events = u_slip_free(w, mon, hug, rng)
    assert slipped is True
    assert cloak.greased is True
    assert rng._values == []  # both draws consumed


def test_u_slip_free_grease_wears_off():
    """C: 1077-1081 -- ``if (obj->greased && !rn2(2))``: half the time the
    successful slip costs the grease ("The grease wears off.",
    ``obj->greased = 0``, update_inventory()).  Preset 0 -> rn2(2) == 0 ->
    wears off; the piece is not cursed, so no rn2(3) is drawn."""
    w = make_world()
    cloak = _wear(w, ObjType.LEATHER_CLOAK, W_ARMC, greased=True)
    mon = _attacker()
    slipped, events = u_slip_free(w, mon, Attack(AT_HUGS, AD_PHYS, 0, 0), SeqRng(0))
    assert slipped is True
    assert cloak.greased is False
    assert [e.text for e in events] == [
        "angler grabs you, but cannot hold onto your greased " "leather cloak!",
        "The grease wears off.",
    ]
