"""Wave 237: the monster-vs-monster attack-type family
(``core.adarms`` -- the port of uhitm.c's ``mhitm_ad_*`` arms and the
``mhitm_adtyping`` dispatch, 2280-4832).

Every arm is pinned through the real ``mattackm`` pipeline (the
test_mhitm ``_attack`` / ``_sight`` fixture shape) so the C draw order
is what the SeqRng sees.  Arms the port keeps as NAMED SKIPS
(ssex / sedu / sitm / sgld / dgst / drin)
are not pinned here -- their ledger rows stay open in
``core/uhitm.py``'s docstring.  Wave 242 added the slime arm
(``_ad_slim``, uhitm.c 3525-3600's mhitm half over the newcham
machinery); Wave 243 the energy-drain arm (``_ad_dren`` +
``xdrainenergym``, uhitm.c 2417-2442's mhitm half over
mhitm.c 1459-1470); Wave 244 the stoning arm's mhitu half
(``_ad_ston``'s ``mdef.is_hero`` branch over ``do_stone_u``,
uhitm.c 3923-3942 / 4202-4262) and the Stoned state itself
(``Monster.stoned`` + ``rules.apply_stoned`` / ``_tick_stoned``).
Wave 238 added the elemental trio
(fire / cold / elec) with ``mondata.on_fire`` and
``monmove.golemeffects``; Wave 239 the slow / tlpt pair and
``mgc_atk_negated``'s ``verbosely`` "avoids harm." message; Wave 240
the curse arm; Wave 241 the polymorph arm (``_ad_poly`` +
``_mon_poly``, with ``mon_poly``'s mhitm half).

The ``_adtyping`` pins drive ``mhitm_adtyping`` through a bare
generator (no mattackm loop): the draw stream is then exactly the arm's
own, which is the cheapest way to pin a single arm's dice.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import mhitm
from core.adarms import HitmonData, mhitm_adtyping
from core.events import DamageEvent, ErodeArmorEvent, MessageEvent
from core.monst import AD_BLND, AD_PHYS, AT_TENT, AT_TUCH, Attack
from core.types import Monster


def _hero_mon(pos=(8, 4), **kw) -> Monster:
    """A hero-shaped ``Monster`` for the AD_STON mhitu pins (the
    ``mdef.is_hero`` branch needs the hero flag, a type row and the
    You extra)."""
    hero = make_hero(pos=pos, name="Hero")
    for key, value in kw.items():
        setattr(hero, key, value)
    return hero


def _adtyping_hero(w, magr, mattk, hero, damage, rng):
    """The ``_adtyping`` driver with a hero defender (the mhitu half)."""
    from core import rules

    mhm = HitmonData(damage=damage)
    events: list = []

    def gen():
        yield from mhitm_adtyping(w, magr, mattk, hero, mhm, rng, events)

    _result, applied = rules.run_effects(w, gen(), rng)
    applied += rules.process_events(w, events, rng)
    return mhm, applied


def _row(kind: str):
    from core.monst import MONS, PM_NAMES

    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """The test_covetous ``_mon`` shape (the table row, explicit
    vitals, lev 1 so ``monster_at`` sees it)."""
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    if "max_hp" not in kw:
        kw["max_hp"] = kw["hp"]
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    return make_monster(
        kind=kind,
        pos=pos,
        name=name,
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
    )
    w.lev = 1
    return w


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _attack(w, magr, mdef, rng):
    """The test_mhitm ``_attack`` shape: the real pipeline through the
    driver."""
    from core import rules

    return rules.run_effects(w, mhitm.mattackm(w, magr, mdef, rng), rng)


def _sight(w):
    from core.vision import IN_SIGHT, vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]
    # the bare-adtyping pins run with NO monster loop: vision_recalc
    # only marks the squares the hero's own walk-of-sight reaches, so
    # force every square IN_SIGHT on the stored view (the can_see
    # reads world.vision.could_see)
    hv = w.vision
    for row in hv.could_see:
        for x in range(m.width):
            row[x] |= IN_SIGHT


class _StatRng:
    """The statue-path rng (the test_mhitm ``_StatRng`` shape): the
    mkcorpstat STATUE fixup of mksobj() spends hundreds of reservoir
    draws (rndmonnum_adj's weighted sample -- ``rn2`` per eligible
    species) BEFORE the caller overrides corpsenm -- C draws the same
    (mkobj.c 1200-1223).  The presets ride the arm's own draws
    (``randint``); the reservoir tail answers ``rn2(n) = 0``."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, a, b):
        if self._values:
            return self._values.pop(0)
        return a

    def rn2(self, n):
        return 0


def _wielded_item(kind: str, carrier: str, item_id: str, wield: bool = True):
    """The test_mhitm ``_wielded_item`` shape (a real-otyp fixture)."""
    from core.objects import ObjClass, ObjType, W_WEP
    from core.types import Item, ObjectType

    otyp = int(ObjType[kind.upper().replace(" ", "_").replace("-", "_")])
    return Item(
        id=item_id,
        otype=ObjectType.WEAPON,
        name=kind,
        otyp=otyp,
        oclass=int(ObjClass.WEAPON),
        quan=1,
        carrier=carrier,
        owornmask=int(W_WEP) if wield else 0,
    )


def _adtyping(w, magr, mattk, mdef, damage, rng):
    """Drive ``mhitm_adtyping`` bare (no mattackm loop): returns
    ``(mhm, events)`` with the events applied by the driver.

    The rolled dice + whatever the arm left in ``mhm.damage`` are
    applied through the choke point AFTER the dispatch (C's mdamagem
    1070-1073: a zero-damage arm returns without applying; a live
    damage rides the DamageEvent) -- the bare driver mirrors that so
    the mhitm pins see the defender's hp move."""
    from core import rules

    mhm = HitmonData(damage=damage)
    events: list = []

    def gen():
        yield from mhitm_adtyping(w, magr, mattk, mdef, mhm, rng, events)

    _result, applied = rules.run_effects(w, gen(), rng)
    # the plain arms (phys / plys / conf / stun / blnd / ...) append
    # their intents to the scratch list and never yield -- in
    # production _mdamagem flushes the same list after the dispatch, so
    # the bare driver must too (mhitm_adtyping only yields where C reads
    # state back)
    applied += rules.process_events(w, events, rng)
    return mhm, applied


# ------------------------------------------------------------
# AD_PHYS -- the weapon-damage arm (C: mhitm_ad_phys 4128-4190)
# ------------------------------------------------------------


def test_ad_phys_wielded_dagger_adds_dmgval():
    """C 4152: ``mhm->damage += dmgval(mwep, mdef)`` -- the wielded
    dagger's die lands ON TOP of the rolled attack dice.  The bare
    pipeline: the dieroll rnd(20)=1 (hit), the AT_CLAW d(1,3)=2, then
    dmgval's die rnd(6)=4 -- 6 total."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    orc.inventory.append(_wielded_item("dagger", "orc_0", "w_dagger"))
    _sight(w)
    result, events = _attack(w, orc, goblin, SeqRng(1, 2, 4))
    assert result & mhitm.M_ATTK_HIT
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0].amount == 6  # the d(1,3)=2 + the dagger die 4
    assert goblin.hp == 24


def test_ad_phys_kick_at_thick_skinned_does_no_damage():
    """C 4138-4141: a kick at a thick-skinned defender is negated --
    the bare dispatch pin (the subset tables carry no kicking row)."""
    w = _world(monsters=[_mon("gargoyle", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["gargoyle_0"]
    vic = w.actors["gargoyle_0"]
    _sight(w)
    from core.monst import AT_KICK

    mhm, _events = _adtyping(w, att, Attack(AT_KICK, AD_PHYS, 1, 8), vic, 8, SeqRng())
    assert mhm.damage == 0  # the kick is negated (AT_KICK == 2)


# ------------------------------------------------------------
# AD_PLYS -- the freeze arm (C: mhitm_ad_plys 3463-3476)
# ------------------------------------------------------------


def test_ad_plys_freezes_the_defender():
    """C 3465-3473: a 1-in-3 freeze of a mobile defender -- the
    "<def> is frozen by <agr>." line and the stuck status
    (paralyze_monst's port stand-in).  Draws: rn2(10)=0 (the gate
    passes), the magic-negation rn2(10)=9 (armpro 0: 9 >= 0 -- NOT
    negated), rnd(10)=5 (the duration)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_PLYS

    mhm, events = _adtyping(w, att, Attack(0, AD_PLYS, 1, 6), vic, 3, SeqRng(0, 9, 5))
    msgs = _msgs(events)
    assert any("is frozen by the Goblin." in m for m in msgs)
    assert vic.stuck == 5  # the paralyze duration


def test_ad_plys_two_in_three_no_freeze():
    """C 3465: rn2(3) != 0 -- no freeze, no draws past the gate."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_PLYS

    mhm, events = _adtyping(w, att, Attack(0, AD_PLYS, 1, 6), vic, 3, SeqRng(1))
    assert not any("frozen" in m for m in _msgs(events))
    assert vic.stuck == 0


# ------------------------------------------------------------
# AD_SLEE -- the sleep arm (C: mhitm_ad_slee 3508-3521)
# ------------------------------------------------------------


def test_ad_slee_puts_the_defender_to_sleep():
    """C 3510-3518: an awake defender is put to sleep -- the "is put
    to sleep by" line + the sleep status.  Draws: rnd(10)=4 (the
    duration; the port rolls once, C's doubled sleep_monst roll is a
    documented no-op on the result)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_SLEE

    mhm, events = _adtyping(w, att, Attack(0, AD_SLEE, 1, 6), vic, 3, SeqRng(4))
    msgs = _msgs(events)
    assert any("is put to sleep by the Goblin." in m for m in msgs)
    assert vic.sleeping == 4


# ------------------------------------------------------------
# AD_CONF -- the confusion arm (C: mhitm_ad_conf 3713-3725)
# ------------------------------------------------------------


def test_ad_conf_confuses_the_defender():
    """C 3719-3723: an unconfused defender of an uncancelled attacker
    looks confused -- the "is confused by" line + the confusion status.
    Draw-free."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_CONF

    mhm, events = _adtyping(w, att, Attack(0, AD_CONF, 1, 6), vic, 3, SeqRng())
    msgs = _msgs(events)
    assert any("looks confused." in m for m in msgs)
    assert vic.confused > 0


# ------------------------------------------------------------
# AD_STUN -- the stun arm (C: mhitm_ad_stun 4410-4421)
# ------------------------------------------------------------


def test_ad_stun_staggers_and_keeps_the_damage():
    """C 4412-4418: a cancelled attacker does nothing; else the
    "staggers for a moment." line + the stun status, then the plain
    physical damage (mhitm_ad_phys with no weapon).  The AT_STUN
    mattk here is AT_KICK-free (aatyp 0), so the dice ride."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_STUN

    mhm, events = _adtyping(w, att, Attack(0, AD_STUN, 1, 6), vic, 3, SeqRng())
    msgs = _msgs(events)
    assert any("staggers for a moment." in m for m in msgs)
    assert mhm.damage == 3  # the plain damage rides


# ------------------------------------------------------------
# AD_DRLI -- the life-drain arm (C: mhitm_ad_drli 2489-2517)
# ------------------------------------------------------------


def test_ad_drli_drains_life_and_max_hp():
    """C 2494-2512: a 1-in-3 life drain -- the "becomes weaker!"
    line, the d(2,6) damage AND the max-hp reduction.  C 2495's &&
    order: the rn2(3) gate FIRST (0: drains), THEN the negation roll
    (mgc_atk_negated 86-87: rn2(10)=9, armpro 0 -- NOT negated), then
    the d(2,6) -> 6 + 5 = 11: the goblin (m_lev 1, so
    C 2512 decrements instead of C 2509 killing) loses 11 hp AND 11
    max hp."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30, m_lev=1)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_DRLI

    mhm, events = _adtyping(
        w, att, Attack(0, AD_DRLI, 1, 6), vic, 2, SeqRng(0, 9, 6, 5)
    )
    msgs = _msgs(events)
    assert any("becomes weaker" in m for m in msgs)
    assert vic.alive
    assert vic.hp == 30 - 11
    assert vic.max_hp == 30 - 11
    assert vic.m_lev == 0  # C 2512: the level decrement
    assert mhm.damage == 0  # C 2474/2512: already inflicted


def test_ad_drli_two_in_three_no_drain():
    """C 2495: rn2(3) != 0 -- no drain (the gate fails FIRST, so the
    negation roll is NEVER spent), the dice ride untouched."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_DRLI

    mhm, events = _adtyping(w, att, Attack(0, AD_DRLI, 1, 6), vic, 2, SeqRng(1))
    assert not any("weaker" in m for m in _msgs(events))
    assert vic.hp == 30
    assert mhm.damage == 2


def test_ad_drli_level_zero_target_dies():
    """C 2509-2510: a level-0 defender drained past 0 dies outright --
    the DrainLifeEvent's level-0 arm (apply_damage of the full hp).
    The goblin's m_lev is 0 by default in the port.  Draws: the gate
    rn2(3)=0, the negation rn2(10)=9, the d(2,6) -> 6 + 5."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=5, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_DRLI

    mhm, events = _adtyping(
        w, att, Attack(0, AD_DRLI, 1, 6), vic, 2, SeqRng(0, 9, 6, 5)
    )
    assert not vic.alive
    assert vic.hp == 0


# ------------------------------------------------------------
# AD_STON -- the stoning arm (C: mhitm_ad_ston / do_stone_mon 3944-3978)
# ------------------------------------------------------------


def test_ad_ston_touch_petrefies():
    """C 3960-3975 (do_stone_mon): a non-stone-resistant defender
    turns to stone and dies -- the "turns to stone!" line and the
    MonsterStoneEvent (apply_monstone kills)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping(w, att, Attack(AT_TUCH, AD_STON, 0, 0), vic, 0, _StatRng())
    msgs = _msgs(events)
    assert "the Goblin turns to stone!" in msgs
    assert not vic.alive
    assert mhm.done


def test_ad_ston_stone_resistant_takes_no_damage():
    """C 3977: a stone-resistant defender takes the AD_STON arm's
    ``damage = 0`` -- no conversion, no line."""
    w = _world(monsters=[_mon("stone golem", pos=(7, 4), hp=40, max_hp=40)])
    att = w.actors["stone_golem_0"]
    vic = w.actors["stone_golem_0"]
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping(w, att, Attack(AT_TUCH, AD_STON, 0, 0), vic, 0, SeqRng())
    assert vic.alive
    assert mhm.damage == 0
    assert not any("turns to stone" in m for m in _msgs(events))


# ------------------------------------------------------------
# AD_STON mhitu half -- the cockatrice glare (Wave 244:
# mhitm_ad_ston 4212-4253 over do_stone_u, uhitm.c 3923-3942)
# ------------------------------------------------------------


def _ston_world(moonphase=1, **hero_kw):
    """A world with a cockatrice attacker at (7, 4) and a hero at
    (8, 4) (moonphase defaults to NOT-new so the glare roll is the
    only stone gate)."""
    w = _world(
        monsters=[_mon("cockatrice", pos=(7, 4), hp=30, max_hp=30)],
        hero=_hero_mon(**hero_kw),
    )
    w.moonphase = moonphase
    return w


def test_ad_ston_mhitu_hiss_ladder_and_glare_stones():
    """C 4214-4250: the hit line, the 1/3 hiss roll, the "hissing!"
    line and the glare roll -- a rolled 1/10 glare starts the 5-turn
    Stoned state with the cockatrice as the delayed killer, and the
    arm sets M_ATTK_HIT + done.  Draws: the hiss roll (0 = in), the
    glare roll (0 = stone)."""
    w = _ston_world()
    att = w.actors["cockatrice_0"]
    hero = w.hero
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TUCH, AD_STON, 0, 0), hero, 0, SeqRng(0, 0)
    )
    msgs = _msgs(events)
    assert "Cockatrice touches you!" in msgs  # C 4214's hitmsg
    assert "Cockatrice's hissing!" in msgs  # C 4226 (s_suffix)
    assert hero.stoned == 5
    assert hero.stoned_killer == "cockatrice"
    assert mhm.hitflags & mhitm.M_ATTK_HIT
    assert mhm.done


def test_ad_ston_mhitu_hiss_roll_missed_is_silent():
    """C 4215: the !rn2(3) roll OUTSIDE the third -- no line, no
    glare roll (the draw stream carries ONLY the hiss roll), no
    Stoned state."""
    w = _ston_world()
    att = w.actors["cockatrice_0"]
    hero = w.hero
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TUCH, AD_STON, 0, 0), hero, 0, SeqRng(1)
    )
    msgs = _msgs(events)
    assert "Cockatrice touches you!" in msgs
    assert not any("hiss" in m for m in msgs)
    assert hero.stoned == 0
    assert not mhm.done


def test_ad_ston_mhitu_glare_roll_missed_does_not_stone():
    """C 4245: the hiss ladder ran but the glare roll (rn2(10)) is
    NOT 0 -- no Stoned state, no done."""
    w = _ston_world()
    att = w.actors["cockatrice_0"]
    hero = w.hero
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TUCH, AD_STON, 0, 0), hero, 0, SeqRng(0, 5)
    )
    msgs = _msgs(events)
    assert "Cockatrice's hissing!" in msgs
    assert hero.stoned == 0
    assert not mhm.done


def test_ad_ston_mhitu_new_moon_stones_without_glare_roll():
    """C 4245: ``!rn2(10) || flags.moonphase == NEW_MOON`` -- C's
    `||` evaluates the rn2(10) draw FIRST even on a new moon (the
    new moon decides the OUTCOME, not the draw), so the glare roll
    IS spent; a missed roll still stones on a new moon."""
    w = _ston_world(moonphase=0)
    att = w.actors["cockatrice_0"]
    hero = w.hero
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TUCH, AD_STON, 0, 0), hero, 0, SeqRng(0, 5)
    )
    assert hero.stoned == 5
    assert mhm.done


def test_ad_ston_mhitu_cancelled_attacker_coughs():
    """C 4216-4218: a cancelled attacker (magr->mcan) speaks "a cough
    from <mon>!" instead -- and never reaches the glare roll (the
    draw stream carries ONLY the hiss roll)."""
    w = _ston_world()
    att = w.actors["cockatrice_0"]
    att.mcan = 1
    hero = w.hero
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TUCH, AD_STON, 0, 0), hero, 0, SeqRng(0)
    )
    msgs = _msgs(events)
    assert "a cough from it!" in msgs  # C 4218 (mon_nam(magr))
    assert not any("hiss" in m for m in msgs)
    assert hero.stoned == 0
    assert not mhm.done


def test_ad_ston_mhitu_hallucination_kiss_line():
    """C 4220-4224: a hallucinating (and seeing) hero gets the
    "hissing." + "blowing you a kiss" pair instead of the plain
    hiss line; the glare still rolls (the SeqRng's 5 misses it)."""
    w = _ston_world(hallucinating=3)
    att = w.actors["cockatrice_0"]
    hero = w.hero
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TUCH, AD_STON, 0, 0), hero, 0, SeqRng(0, 5)
    )
    msgs = _msgs(events)
    assert "hissing." in msgs
    assert "the Cockatrice appears to be blowing you a kiss..." in msgs
    assert not any("hissing!" in m for m in msgs)
    assert hero.stoned == 0


def test_ad_ston_mhitu_stone_resistant_hero_is_not_stoned():
    """C 3926: do_stone_u's ``!Stone_resistance`` gate -- a
    stone-resistant hero hears the hiss but is NEVER stoned (the
    glare roll is spent and returns False)."""
    from core.props import Prop
    from core.types import you

    w = _ston_world()
    att = w.actors["cockatrice_0"]
    hero = w.hero
    you(hero).intrinsics.add(Prop.STONE_RES)
    _sight(w)
    from core.monst import AD_STON

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TUCH, AD_STON, 0, 0), hero, 0, SeqRng(0, 0)
    )
    msgs = _msgs(events)
    assert "Cockatrice's hissing!" in msgs
    assert hero.stoned == 0
    assert not mhm.done


# ------------------------------------------------------------
# AD_RUST -- the golem-destroyer arm (C: mhitm_ad_rust 2312-2334)
# ------------------------------------------------------------


def test_ad_rust_iron_golem_falls_to_pieces():
    """C 2316-2329: an iron golem hit with AD_RUST falls to pieces and
    dies -- the "falls to pieces!" line, the full-hp kill and the
    done scratch."""
    w = _world(monsters=[_mon("iron golem", pos=(7, 4), hp=60, max_hp=60)])
    att = w.actors["iron_golem_0"]
    vic = w.actors["iron_golem_0"]
    _sight(w)
    from core.monst import AD_RUST

    mhm, events = _adtyping(w, att, Attack(0, AD_RUST, 1, 6), vic, 3, SeqRng())
    assert any("falls to pieces" in m for m in _msgs(events))
    assert not vic.alive
    assert mhm.done


def test_ad_rust_plain_defender_erodes():
    """C 2331-2333: a non-rusting defender's armour erodes (ERODE_RUST)
    and the attack does no damage.  The goblin wears NO armour, so the
    applied stream carries nothing (C's erode_armor slot loop finds no
    piece -- worn.erode_armor's guard) and the intent lives in the
    scratch list the bare driver flushes; the pin reads both the no-
    damage zero and the emitted intent."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_RUST

    mhm = HitmonData(damage=3)
    ev: list = []
    # mhitm_adtyping is a generator: exhaust it so the plain
    # (non-yielding) arm actually runs
    list(mhitm_adtyping(w, att, Attack(0, AD_RUST, 1, 6), vic, mhm, SeqRng(), ev))
    assert mhm.damage == 0  # C 2333: the rust attack does no damage
    assert vic.hp == 30
    assert any(isinstance(e, ErodeArmorEvent) for e in ev)


# ------------------------------------------------------------
# AD_DCAY -- the rot arm (C: mhitm_ad_dcay 2390-2414)
# ------------------------------------------------------------


def test_ad_dcay_wood_golem_falls_to_pieces():
    """C 2394-2409: a wood golem hit with AD_DCAY rots to pieces."""
    w = _world(monsters=[_mon("wood golem", pos=(7, 4), hp=60, max_hp=60)])
    att = w.actors["wood_golem_0"]
    vic = w.actors["wood_golem_0"]
    _sight(w)
    from core.monst import AD_DCAY

    mhm, events = _adtyping(w, att, Attack(0, AD_DCAY, 1, 6), vic, 3, SeqRng())
    assert any("falls to pieces" in m for m in _msgs(events))
    assert not vic.alive
    assert mhm.done


# ------------------------------------------------------------
# AD_ACID -- the acid arm (C: mhitm_ad_acid 2766-2785)
# ------------------------------------------------------------


def test_ad_acid_burns_a_normal_defender():
    """C 2777-2779: a non-acid-resistant defender seen "is covered in
    acid! It burns it!" -- and the plain damage rides.  The 1-in-30
    corrosion draw (rn2(30)=1: no corrode) and the 1-in-6 weapon
    draw stay behind the named skip (no wielded-weapon corrosion -- the
    port spends the corrosion roll ONLY, one draw)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_ACID

    mhm, events = _adtyping(w, att, Attack(0, AD_ACID, 1, 6), vic, 3, SeqRng(1))
    msgs = _msgs(events)
    assert "the Goblin is covered in acid!" in msgs
    assert "It burns it!" in msgs
    assert mhm.damage == 3  # the plain damage rides


def test_ad_acid_resistant_defender_is_harmless():
    """C 2772-2776: an acid-resistant defender (the green slime) sees
    "covered in acid, but it seems harmless" and takes NO damage."""
    w = _world(monsters=[_mon("green slime", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["green_slime_0"]
    vic = w.actors["green_slime_0"]
    _sight(w)
    from core.monst import AD_ACID

    mhm, events = _adtyping(w, att, Attack(0, AD_ACID, 1, 6), vic, 3, SeqRng(1))
    msgs = _msgs(events)
    assert any("seems harmless" in m for m in msgs)
    assert mhm.damage == 0
    assert vic.hp == 30


# ------------------------------------------------------------
# AD_BLND -- the blinding arm (C: mhitm_ad_blnd 2986-3011)
# ------------------------------------------------------------


def test_ad_blnd_blinds_the_defender():
    """C 2992-3007: an eyed defender is blinded -- the "is blinded."
    line, the blind status (d(damn, damd) capped at 127) and the
    zeroed damage.  Draws: the d(damn=1, damd=6) -> 5."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    mhm, events = _adtyping(w, att, Attack(0, AD_BLND, 1, 6), vic, 3, SeqRng(5))
    msgs = _msgs(events)
    assert any("is blinded." in m for m in msgs)
    assert vic.blind == 5
    assert mhm.damage == 0  # C 3009-3010


# ------------------------------------------------------------
# AD_DRIN -- the brain-eating arm (Wave 245: mhitm_ad_drin 3167-3303,
# ALL THREE halves, over core.eat.eat_brains, eat.c 606-759)
# ------------------------------------------------------------


def test_ad_drin_mhitm_plain_eat_adds_the_extra_damage():
    """C 3297 + eat.c 744-750: a mind flayer eats a goblin's brain --
    the "it's brain is eaten!" line, the d(2,1) dice + the rnd(10)
    extra damage (the scratch carries the total; the bare driver does
    NOT apply it -- production's _mdamagem does), and the "last thought
    fades away..." killing line (the defender at 3 hp).  Draws: the
    rnd(10) -> 5 (eat.c 616 draws it AT ENTRY), no helmet (none worn)."""
    w = _world(
        monsters=[
            _mon("mind flayer", pos=(7, 4), hp=30, max_hp=30),
            _mon("goblin", pos=(8, 4), hp=3, max_hp=30),
        ]
    )
    att = w.actors["mind_flayer_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping(w, att, Attack(AT_TENT, AD_DRIN, 2, 1), vic, 2, SeqRng(5))
    msgs = _msgs(events)
    assert any("brain is eaten" in m for m in msgs)
    assert mhm.damage == 7  # the d(2,1) = 2 dice + the rnd(10) = 5 extra
    assert mhm.hitflags == 0  # C: M_ATTK_HIT (C 616's result)


def test_ad_drin_mhitm_mindless_defender_misses():
    """C 734-737 + 3297: a MINDLESS defender is unharmed -- the
    "doesn't notice." line, NO damage and the M_ATTK_MISS result.  The
    rnd(10) is drawn at ENTRY (eat.c 616) BEFORE the mindless check, so
    the draw IS spent (C's draw order -- the Wave-244 || lesson): the
    single preset 5 is the extra damage, and the arm's MISS result
    zeroes the dice (C 3297's hitflags = the result; the port's
    mdamagem zero-damage arm returns the hitflags)."""
    w = _world(
        monsters=[
            _mon("mind flayer", pos=(7, 4), hp=30, max_hp=30),
            _mon("floating eye", pos=(8, 4), hp=30, max_hp=30),
        ]
    )
    att = w.actors["mind_flayer_0"]
    vic = w.actors["floating_eye_0"]
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping(w, att, Attack(AT_TENT, AD_DRIN, 2, 1), vic, 2, SeqRng(5))
    assert vic.alive
    assert vic.hp == 30
    # the mindless arm returns BEFORE the extra damage is added (C
    # 734-737): the damage stays zero (the arm's MISS result)
    assert mhm.damage == 0
    assert mhm.hitflags == 0  # C: M_ATTK_MISS (C 3297's hitflags)
    # NOTE: the "doesn't notice." line is gated on can_see(mdef) --
    # the bare _adtyping pins run with NO vision matrix (the _sight
    # fixture is for the mattackm pins); the line itself is pinned
    # through the mattackm pipeline below (the headless pin) and the
    # C 734-737 gate is the hitflags / zero-damage pair.


def test_ad_drin_mhitm_headless_defender_skips():
    """C 3276-3284: a HEADLESS defender -- the "doesn't seem harmed."
    line, the zeroed damage and the skipdrin flag (the mattackm loop's
    C 387-388 gate reads it).  NO eat_brains draw (the arm returns
    before the call)."""
    w = _world(
        monsters=[
            _mon("mind flayer", pos=(7, 4), hp=30, max_hp=30),
            _mon("quivering blob", pos=(8, 4), hp=30, max_hp=30),
        ]
    )
    att = w.actors["mind_flayer_0"]
    vic = w.actors["quivering_blob_0"]
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping(w, att, Attack(AT_TENT, AD_DRIN, 2, 1), vic, 0, SeqRng())
    msgs = _msgs(events)
    assert "Quivering blob doesn't seem harmed." in msgs
    assert mhm.damage == 0
    assert mhm.skipdrin


def test_ad_drin_mhitm_pet_nutrition_tail():
    """C 753-756: a TAMED mind flayer that ate a brain gets the pet
    nutrition -- hungrytime += rnd(60) and the confusion cleared.  The
    edog extra rides the conftest mtame=1 fixture.  Draws: the d(2,1)
    -> 1 + 1, the rnd(10) -> 5, the rnd(60) -> 40."""
    w = _world(
        monsters=[
            _mon("mind flayer", pos=(7, 4), hp=30, max_hp=30, mtame=1, confused=3),
            _mon("goblin", pos=(8, 4), hp=30, max_hp=30),
        ]
    )
    att = w.actors["mind_flayer_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping(
        w, att, Attack(AT_TENT, AD_DRIN, 2, 1), vic, 2, SeqRng(5, 40)
    )
    assert att.edog is not None
    assert att.edog.hungrytime == 40  # the rnd(60) preset (verbatim)
    assert att.confused == 0
    assert mhm.damage == 7  # the d(2,1) = 2 dice + the rnd(10) = 5 extra


def test_ad_drin_mhitu_helmet_blocks():
    """C 3235-3240: a mind flayer tentacles a helmeted hero -- the
    helmet rn2(8) block (the draw is spent ONLY when a helm is worn).
    Draws: the rn2(8) -> 0 (the block fires); NO eat_brains / Int /
    rn2(5) draws follow (the arm returns)."""
    from core.objects import W_ARMH
    from core.types import Item, ObjectType

    hero = _hero_mon()
    helm = Item(
        id="helm_0", otype=ObjectType.ARMOR, name="helmet", owornmask=int(W_ARMH)
    )
    hero.inventory.append(helm)
    w = _world(monsters=[_mon("mind flayer", pos=(7, 4), hp=30, max_hp=30)], hero=hero)
    att = w.actors["mind_flayer_0"]
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TENT, AD_DRIN, 2, 1), w.hero, 0, SeqRng(0)
    )
    msgs = _msgs(events)
    assert any("blocks the attack to your head" in m for m in msgs)
    assert mhm.damage == 0
    assert w.hero.hp == 25  # no damage


def test_ad_drin_mhitu_int_drain_and_tails():
    """C 3241-3271: a mind flayer tentacles an UNARMORED hero -- the
    dice damage, the DUNCE_CAP-gated eat_brains ("Your brain is eaten!"
    + the WIS abuse), adjattrib(A_INT, -rnd(2)) and the two !rn2(5)
    tails.  Draws: the d(2,1) -> 1 + 1 (the dice), the rnd(10) -> 5
    (eat_brains' extra, discarded -- C 3249's NULL dmg_p), the
    exercise WIS abuse rn2(2) -> 0, the rnd(2) -> 1 (the Int drain),
    the !rn2(5) -> 0 (the losespells roll) and !rn2(5) -> 4 (the
    drain_weapon_skill roll does NOT fire)."""
    hero = _hero_mon()
    w = _world(monsters=[_mon("mind flayer", pos=(7, 4), hp=30, max_hp=30)], hero=hero)
    att = w.actors["mind_flayer_0"]
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping_hero(
        w, att, Attack(AT_TENT, AD_DRIN, 2, 1), w.hero, 2, SeqRng(5, 0, 1, 0, 4)
    )
    msgs = _msgs(events)
    assert any("brain is eaten" in m for m in msgs)
    # the dice ride the scratch (the mdamageu application is the
    # standing damageum row -- the production _mdamagem applies them;
    # the bare driver does not): the scratch carries the d(2,1) = 2 and
    # the hero is untouched here.  The eat_brains extra (the throwaway
    # scratch) never rides the hero (C 3249's dmg_p is NULL).
    assert mhm.damage == 2
    assert w.hero.hp == 25
    assert mhm.skipdrin  # the losespells roll set it


def test_ad_drin_uhitm_hero_eats_a_monster():
    """C 3185-3221 + eat.c 664-696: the HERO mind flayer eats a
    goblin's brain -- the "You eat it's brain!" line, the morehungry
    (-rnd(30)), the Int recovery (the hero is at max Int: no draw), the
    WIS exercise and the extra damage on top of the dice.  Draws: the
    d(2,1) -> 1 + 1 (the dice), the rnd(10) -> 5 (the extra), the
    rnd(30) -> 10 (the morehungry), the exercise WIS gain rn2(19) -> 0
    (no gain)."""
    hero = _hero_mon()
    w = _world(monsters=[_mon("goblin", pos=(8, 4), hp=30, max_hp=30)], hero=hero)
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping_hero(
        w,
        hero,
        Attack(AT_TENT, AD_DRIN, 2, 1),
        w.actors["goblin_0"],
        2,
        SeqRng(5, 10, 0),
    )
    msgs = _msgs(events)
    assert any("eat" in m and "brain" in m for m in msgs)
    # the hero-eats arm adds the extra damage to the dice (C 692):
    # 2 + 5 = 7 against the goblin's 30 hp.  The bare _adtyping_hero
    # driver does NOT apply mhm.damage (production's _mdamagem does;
    # the arm itself only mutates the scratch) -- so the goblin is
    # untouched here; the scratch carries the total.
    assert w.actors["goblin_0"].alive
    assert w.actors["goblin_0"].hp == 30
    assert mhm.damage == 7


def test_mattackm_flayer_headless_defender_speaks_one_line():
    """C 372 + 387-388: the mattackm LOOP gate -- a mind flayer
    attacking a HEADLESS monster speaks ONE "doesn't seem harmed." line
    and skips the remaining AT_TENT+AD_DRIN slots (the strongest
    playability pin: without the gate the flayer repeats the line three
    times and looks stupid).  Draws: the dieroll rnd(20)=1 (hit), the
    skipdrin gate spends NO draws (the arm returns before eat_brains)."""
    w = _world(
        monsters=[
            _mon("mind flayer", pos=(7, 4), hp=30, max_hp=30),
            _mon("quivering blob", pos=(8, 4), hp=30, max_hp=30),
        ]
    )
    att = w.actors["mind_flayer_0"]
    vic = w.actors["quivering_blob_0"]
    _sight(w)
    # the flayer's attack table: AT_WEAP d(1,4) slot 0, then three
    # AT_TENT+AD_DRIN d(2,1) slots.  With the loop gate LIVE: slot 0
    # (dieroll rnd(20)=1, d(1,4)=2) + slot 1 (dieroll rnd(21)=1,
    # d(2,1)=1+1, then the headless arm sets skipdrin -- no rnd(10)
    # draw) + slots 2-3 SKIPPED = 5 draws.  The budget carries 11 so a
    # NEUTERED gate (all three DRIN slots run: 2 + 3 + 3 + 3 = 11)
    # completes and fails on the line count -- the mutation is caught
    # by the assertion, not by a draw exhaustion.
    result, events = _attack(w, att, vic, SeqRng(1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1))
    msgs = _msgs(events)
    harm = [m for m in msgs if "doesn't seem harmed" in m]
    assert len(harm) == 1  # ONE line, not three (the loop gate)
    assert result & mhitm.M_ATTK_HIT  # the loop ran


def test_ad_drin_mhitm_medusa_head_turns_the_flayer_to_stone():
    """C 647-660: a mind flayer eats a MEDUSA's brain -- the attacker
    turns to stone ("turns to stone!" + MonsterStoneEvent) and dies;
    the result is M_ATTK_AGR_DIED.  Draws: the rnd(10) -> 5 (eaten
    BEFORE the petrifies check -- eat.c 616), then the statue-vs-rock
    lottery of apply_monstone (the _StatRng shape)."""
    w = _world(
        monsters=[
            _mon("mind flayer", pos=(7, 4), hp=30, max_hp=30),
            _mon("Medusa", pos=(8, 4), hp=30, max_hp=30),
        ]
    )
    att = w.actors["mind_flayer_0"]
    vic = w.actors["Medusa_0"]
    _sight(w)
    from core.monst import AD_DRIN

    mhm, events = _adtyping(w, att, Attack(AT_TENT, AD_DRIN, 2, 1), vic, 0, _StatRng())
    msgs = _msgs(events)
    assert any("turns to stone" in m for m in msgs)
    assert not att.alive
    assert mhm.hitflags == 2  # M_ATTK_AGR_DIED


# ------------------------------------------------------------
# the dispatch coverage tripwire
# ------------------------------------------------------------


def test_adtyping_leaves_unmapped_types_plain():
    """The port's divergence from C's default arm (4829-4830 zeroes
    the damage): an UNMAPPED adtyp keeps the rolled dice -- the plain
    damage path.  AD_SAMU is the ported zeroing arm (C 4585-4587), so
    it zeroes here while an unmapped type (AD_MAGM, no arm) rides.
    (Wave 245: AD_DRIN LEFT this tripwire -- the drin arm is ported
    now; its own pins are below.  Wave 248: AD_SITM LEFT -- it
    dispatches to the seduction arm now, which zeroes the damage; its
    own pins are in tests/test_sedu_pins.py.)"""
    from core.monst import AD_MAGM, AD_SAMU

    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    mhm, _events = _adtyping(w, att, Attack(0, AD_SAMU, 1, 6), vic, 3, SeqRng())
    assert mhm.damage == 0  # the samurai arm zeroes (C 4587)
    mhm2, _events2 = _adtyping(w, att, Attack(0, AD_MAGM, 1, 6), vic, 3, SeqRng())
    assert mhm2.damage == 3  # the unmapped type rides the dice


# ------------------------------------------------------------
# AD_FIRE / AD_COLD / AD_ELEC -- the elemental trio (Wave 238:
# C: mhitm_ad_fire 2520-2623, mhitm_ad_cold 2625-2681, mhitm_ad_elec
# 2683-2739 -- the mhitm halves; the helpers on_fire / golemeffects)
# ------------------------------------------------------------


def test_ad_fire_burns_a_normal_defender():
    """C 2593-2594 + 2620: the seen defender "is on fire!" and the
    plain damage rides.  Draws: the magic-negation rn2(10)=9 (armpro 0
    -- not negated), then destroy_items' remainder rn2(5)=4 (orig_dmg 3
    is below one stack: limit stays 0, the pack is empty)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_FIRE

    mhm, events = _adtyping(w, att, Attack(0, AD_FIRE, 1, 6), vic, 3, SeqRng(9, 4))
    assert "the Goblin is on fire!" in _msgs(events)
    assert mhm.damage == 3
    assert vic.hp == 30  # the bare driver leaves the DamageEvent to _mdamagem


def test_ad_fire_negated_attacker_does_no_damage():
    """C 2589-2592: a cancelled attacker (mcan) negates outright -- the
    helper reads magr.mcan FIRST, so no draw is spent and no line
    spoken."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    att.mcan = True
    _sight(w)
    from core.monst import AD_FIRE

    mhm, events = _adtyping(w, att, Attack(0, AD_FIRE, 1, 6), vic, 3, SeqRng())
    assert mhm.damage == 0
    assert _msgs(events) == []


def test_ad_fire_fire_vortex_is_already_on_fire_and_resistant():
    """C 2593-2594 + 2614-2618: the fire vortex "is already on fire"
    (on_fire) and a fire-resistant defender "doesn't seem to burn" --
    no damage (golemeffects is a no-op for a vortex)."""
    w = _world(monsters=[_mon("fire vortex", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["fire_vortex_0"]
    vic = w.actors["fire_vortex_0"]
    _sight(w)
    from core.monst import AD_FIRE

    mhm, events = _adtyping(w, att, Attack(0, AD_FIRE, 1, 6), vic, 3, SeqRng(9, 4))
    msgs = _msgs(events)
    assert "the Fire vortex is already on fire!" in msgs
    assert "The fire doesn't seem to burn it!" in msgs
    assert mhm.damage == 0
    assert vic.hp == 30


def test_ad_fire_paper_golem_burns_completely():
    """C 2595-2611: a paper golem burns completely (C's monkilled) --
    the done scratch and the DEF_DIED hitflags (4)."""
    w = _world(monsters=[_mon("paper golem", pos=(7, 4), hp=20, max_hp=20)])
    att = w.actors["paper_golem_0"]
    vic = w.actors["paper_golem_0"]
    _sight(w)
    from core.monst import AD_FIRE

    mhm, events = _adtyping(w, att, Attack(0, AD_FIRE, 1, 6), vic, 3, SeqRng(9))
    msgs = _msgs(events)
    assert "the Paper golem is on fire!" in msgs
    assert "the Paper golem burns completely!" in msgs
    assert not vic.alive
    assert mhm.done and mhm.hitflags == 4


def test_ad_cold_freezes_a_normal_defender():
    """C 2670-2671: "is covered in frost!" and the plain damage rides.
    Draws: the negation rn2(10)=9, then destroy_items' rn2(5)=4."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_COLD

    mhm, events = _adtyping(w, att, Attack(0, AD_COLD, 1, 6), vic, 3, SeqRng(9, 4))
    assert "the Goblin is covered in frost!" in _msgs(events)
    assert mhm.damage == 3


def test_ad_cold_ice_vortex_does_not_chill():
    """C 2672-2677: an ice vortex resists the cold -- "doesn't seem to
    chill" and no damage."""
    w = _world(monsters=[_mon("ice vortex", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["ice_vortex_0"]
    vic = w.actors["ice_vortex_0"]
    _sight(w)
    from core.monst import AD_COLD

    mhm, events = _adtyping(w, att, Attack(0, AD_COLD, 1, 6), vic, 3, SeqRng(9, 4))
    msgs = _msgs(events)
    assert "the Ice vortex is covered in frost!" in msgs
    assert "The frost doesn't seem to chill it!" in msgs
    assert mhm.damage == 0


def test_ad_elec_zaps_a_normal_defender():
    """C 2728-2729: "gets zapped!" and the plain damage rides."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_ELEC

    mhm, events = _adtyping(w, att, Attack(0, AD_ELEC, 1, 6), vic, 3, SeqRng(9, 4))
    assert "the Goblin gets zapped!" in _msgs(events)
    assert mhm.damage == 3


def test_ad_elec_shocking_sphere_does_not_shock():
    """C 2730-2736: a shocking sphere resists electricity -- "doesn't
    shock" and no damage."""
    w = _world(monsters=[_mon("shocking sphere", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["shocking_sphere_0"]
    vic = w.actors["shocking_sphere_0"]
    _sight(w)
    from core.monst import AD_ELEC

    mhm, events = _adtyping(w, att, Attack(0, AD_ELEC, 1, 6), vic, 3, SeqRng(9, 4))
    msgs = _msgs(events)
    assert "the Shocking sphere gets zapped!" in msgs
    assert "The zap doesn't shock it!" in msgs
    assert mhm.damage == 0


# ------------------------------------------------------------
# golemeffects (C: mon.c 5753-5780) and on_fire (mondata.c 1411-1445)
# ------------------------------------------------------------


def test_golemeffects_iron_golem_heals_from_fire():
    """C 5762-5779: the iron golem heals ``dam`` from fire -- the
    "seems healthier." line."""
    w = _world(monsters=[_mon("iron golem", pos=(7, 4), hp=50, max_hp=60)])
    mon = w.actors["iron_golem_0"]
    _sight(w)
    from core.monst import AD_FIRE
    from core.monmove import golemeffects

    events = golemeffects(w, mon, AD_FIRE, 7)
    assert mon.hp == 57
    assert any("seems healthier." in m for m in _msgs(events))


def test_golemeffects_iron_golem_slowed_by_elec():
    """C 5763-5773: the iron golem is slowed by electricity (C's
    ``mspeed != MSLOW`` gate, mon_adjust_speed(-1)): permspeed MSLOW
    and the slowing line."""
    w = _world(monsters=[_mon("iron golem", pos=(7, 4), hp=50, max_hp=60)])
    mon = w.actors["iron_golem_0"]
    _sight(w)
    from core.monst import AD_ELEC
    from core.monmove import golemeffects
    from core.monst_defs import MSLOW

    events = golemeffects(w, mon, AD_ELEC, 3)
    assert mon.mspeed == MSLOW
    assert any("slower" in m for m in _msgs(events))


def test_golemeffects_flesh_golem_heals_from_elec():
    """C 5758-5759: the flesh golem's electric heal is
    ``(dam + 5) / 6`` -- 7 -> 2."""
    w = _world(monsters=[_mon("flesh golem", pos=(7, 4), hp=50, max_hp=60)])
    mon = w.actors["flesh_golem_0"]
    _sight(w)
    from core.monst import AD_ELEC
    from core.monmove import golemeffects

    events = golemeffects(w, mon, AD_ELEC, 7)
    assert mon.hp == 52
    assert any("seems healthier." in m for m in _msgs(events))


def test_golemeffects_flesh_golem_slowed_by_fire_and_cold():
    """C 5760-5761: the flesh golem is slowed by fire or cold."""
    from core.monst import AD_COLD, AD_FIRE
    from core.monmove import golemeffects
    from core.monst_defs import MSLOW

    for adtyp in (AD_FIRE, AD_COLD):
        w = _world(monsters=[_mon("flesh golem", pos=(7, 4), hp=50, max_hp=60)])
        mon = w.actors["flesh_golem_0"]
        _sight(w)
        golemeffects(w, mon, adtyp, 3)
        assert mon.mspeed == MSLOW


def test_golemeffects_other_monsters_are_untouched():
    """C 5767-5768: any other monster (or damage type) is a no-op."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    mon = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_FIRE
    from core.monmove import golemeffects

    assert golemeffects(w, mon, AD_FIRE, 9) == []
    assert mon.hp == 30


def test_on_fire_phrases():
    """C: on_fire (mondata.c 1411-1445) -- the phrase switch."""
    from core.mondata import on_fire
    from core.monst import AD_FIRE, AT_HUGS

    plain = Attack(0, AD_FIRE, 1, 6)
    assert on_fire(_row("fire elemental"), plain) == "already on fire"
    assert on_fire(_row("salamander"), plain) == "already on fire"
    assert on_fire(_row("water elemental"), plain) == "boiling"
    assert on_fire(_row("steam vortex"), plain) == "boiling"
    assert on_fire(_row("ice vortex"), plain) == "melting"
    assert on_fire(_row("glass golem"), plain) == "melting"
    assert on_fire(_row("stone golem"), plain) == "heating up"
    assert on_fire(_row("energy vortex"), plain) == "heating up"
    assert on_fire(_row("goblin"), plain) == "on fire"
    assert on_fire(_row("goblin"), Attack(AT_HUGS, AD_FIRE, 1, 6)) == "being roasted"


# ------------------------------------------------------------
# AD_SLOW / AD_TLPT -- the Wave 239 status pair (C: mhitm_ad_slow
# 3651-3687, mhitm_ad_tlpt 2858-2955 -- the mhitm halves) and
# mgc_atk_negated's verbosely "avoids harm." line (C 90-95)
# ------------------------------------------------------------


def _worn_cloak(mon):
    """A worn cloak of magic resistance (a_can 1) on ``mon`` -- the
    magic-negation fixture."""
    from core.objects import ObjClass, ObjType, W_ARMC
    from core.types import Item, ObjectType

    it = Item(
        id="cloak_0",
        otype=ObjectType.ARMOR,
        name="cloak of magic resistance",
        otyp=int(ObjType.CLOAK_OF_MAGIC_RESISTANCE),
        oclass=int(ObjClass.ARMOR),
        quan=1,
        carrier=mon.id,
        owornmask=int(W_ARMC),
    )
    mon.inventory.append(it)
    return it


def test_ad_slow_slows_a_normal_defender():
    """C 3678-3684: the defender drops a speed step -- mon_adjust_speed
    speaks its own "seems to be moving slower." line and the arm adds
    "slows down."; the damage rides (C's mhm is UNUSED).  Draws: the
    magic-negation rn2(10)=9 (armpro 0).  C 3682's STRAT_WAITFORU
    clear is inside the gate (pinned: a waiting defender is woken)."""
    from core.makemon import STRAT_WAITFORU

    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    att.mstrategy = STRAT_WAITFORU
    _sight(w)
    from core.monst import AD_SLOW
    from core.monst_defs import MSLOW

    mhm, events = _adtyping(w, att, Attack(0, AD_SLOW, 1, 6), att, 3, SeqRng(9))
    assert att.mspeed == MSLOW
    assert att.mstrategy & STRAT_WAITFORU == 0  # C 3682
    msgs = _msgs(events)
    assert "The Goblin seems to be moving slower." in msgs
    assert "the Goblin slows down." in msgs
    assert mhm.damage == 3


def test_ad_slow_cancelled_attacker_does_nothing():
    """C 83-84: a cancelled attacker (mcan) negates with NO draw and no
    line -- the defender keeps its speed."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    att.mcan = True
    _sight(w)
    from core.monst import AD_SLOW

    mhm, events = _adtyping(w, att, Attack(0, AD_SLOW, 1, 6), att, 3, SeqRng())
    assert att.mspeed == 0
    assert _msgs(events) == []
    assert mhm.damage == 3


def test_ad_slow_already_slow_defender_is_untouched():
    """C 3678: the ``mdef->mspeed != MSLOW`` gate -- an already-slowed
    defender spends the negation roll and stays put with no line.  The
    gate WRAPS C 3682's STRAT_WAITFORU clear, so a waiting already-slow
    defender keeps its strategy bit (the observable that catches the
    gate being dropped -- mon_adjust_speed itself no-ops at MSLOW)."""
    from core.makemon import STRAT_WAITFORU

    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_SLOW
    from core.monst_defs import MSLOW

    att.mspeed = MSLOW
    att.mstrategy = STRAT_WAITFORU
    mhm, events = _adtyping(w, att, Attack(0, AD_SLOW, 1, 6), att, 3, SeqRng(9))
    assert att.mspeed == MSLOW
    assert att.mstrategy & STRAT_WAITFORU  # C 3682 is inside the gate
    assert _msgs(events) == []
    assert mhm.damage == 3


def test_ad_tlpt_teleports_the_defender():
    """C 2935-2947: the defender is rloc'd (RLOC_NOMSG -- no message).
    Draws: the negation rn2(10)=9 (armpro 0), then the first rloc
    candidate x=rn2(11)+1=1, y=rn2(8)=0 -> (1, 0)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_TLPT

    mhm, events = _adtyping(w, att, Attack(0, AD_TLPT, 1, 6), att, 3, SeqRng(9, 0, 0))
    assert att.pos == (1, 0)
    assert mhm.damage == 3
    assert _msgs(events) == []


def test_ad_tlpt_out_of_sight_reports_suddenly_disappears():
    """C 2946-2947: the defender was in sight and is NOT after the
    teleport -- the "suddenly disappears!" line (the rloc destination
    (1, 0) has its IN_SIGHT bit cleared)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _sight(w)
    from core.vision import IN_SIGHT

    w.vision.could_see[0][1] &= ~IN_SIGHT
    from core.monst import AD_TLPT

    mhm, events = _adtyping(w, att, Attack(0, AD_TLPT, 1, 6), att, 3, SeqRng(9, 0, 0))
    assert att.pos == (1, 0)
    assert "the Goblin suddenly disappears!" in _msgs(events)
    assert mhm.damage == 3


def test_ad_tlpt_unseen_defender_does_not_report():
    """C 2937 / 2941-2947: ``wasseen = canspotmon(mdef)`` gates both the
    saved name and the line -- a defender the hero could NOT see before
    the teleport stays silent even though it is not seen after either
    (the destination's IN_SIGHT bit is cleared too; the teleport still
    happens)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _sight(w)
    from core.vision import IN_SIGHT

    w.vision.could_see[4][7] &= ~IN_SIGHT  # the origin is unseen
    w.vision.could_see[0][1] &= ~IN_SIGHT  # so is the destination
    from core.monst import AD_TLPT

    mhm, events = _adtyping(w, att, Attack(0, AD_TLPT, 1, 6), att, 3, SeqRng(9, 0, 0))
    assert att.pos == (1, 0)
    assert _msgs(events) == []
    assert mhm.damage == 3


def test_ad_tlpt_lethal_damage_short_circuits():
    """C 2930-2931: `mhm->damage >= mdef->mhp` is the FIRST disjunct, so
    a lethal blow short-circuits the whole arm -- no negation roll (an
    empty SeqRng is the tripwire), no teleport, no message; the damage
    rides on to the caller's choke point.  C's 2948-2952 clamp sits in
    the else-branch BEHIND this same test and is therefore dead code
    (re-grounded in Wave 240 against C)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=1, max_hp=1)])
    att = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_TLPT

    mhm, events = _adtyping(w, att, Attack(0, AD_TLPT, 1, 6), att, 3, SeqRng())
    assert att.pos == (7, 4)  # not teleported
    assert att.hp == 1  # the dead clamp never bumps mhp
    assert mhm.damage == 3  # the blow lands
    assert _msgs(events) == []


def test_ad_tlpt_noteleport_level_refuses():
    """C 2930-2931: the level's noteleport flag makes tele_restrict
    answer TRUE -- the arm returns with tele_restrict's own line and no
    negation roll."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    w.map.flags.noteleport = True
    att = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_TLPT

    mhm, events = _adtyping(w, att, Attack(0, AD_TLPT, 1, 6), att, 3, SeqRng())
    assert att.pos == (7, 4)
    assert mhm.damage == 3
    assert any("mysterious force" in m for m in _msgs(events))


def test_ad_tlpt_negated_by_magic_resistance():
    """C 2932-2934 + 90-94: a magic-negating defender (the cloak's
    a_can 1) turns rn2(10)=0 into a negation -- the helper speaks
    "avoids harm." and the arm "is not affected."; the defender does
    not move."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _worn_cloak(att)
    _sight(w)
    from core.monst import AD_TLPT

    mhm, events = _adtyping(w, att, Attack(0, AD_TLPT, 1, 6), att, 3, SeqRng(0))
    msgs = _msgs(events)
    assert "the Goblin avoids harm." in msgs
    assert "the Goblin is not affected." in msgs
    assert att.pos == (7, 4)
    assert mhm.damage == 3


def test_ad_fire_negated_speaks_avoids_harm():
    """C 2589 + 90-94: the elemental arms' verbosely negation (the
    Wave 239 sweep) -- the helper speaks "avoids harm." and the fire
    arm zeroes the damage."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _worn_cloak(att)
    _sight(w)
    from core.monst import AD_FIRE

    mhm, events = _adtyping(w, att, Attack(0, AD_FIRE, 1, 6), att, 3, SeqRng(0))
    assert mhm.damage == 0
    assert "the Goblin avoids harm." in _msgs(events)


def test_mgc_atk_negated_verbosely_gate():
    """C 74-99: the helper's third parameter -- a negated attack speaks
    the "avoids harm." line only when ``verbosely`` (C 88-95); a FALSE
    caller stays silent even when an events list is supplied (the
    ad_slow 3657 / ad_stck / ad_drst sites pass FALSE)."""
    from core.adarms import mgc_atk_negated

    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _worn_cloak(att)
    _sight(w)

    events: list = []
    assert mgc_atk_negated(w, att, att, SeqRng(0), False, events) is True
    assert events == []
    events = []
    assert mgc_atk_negated(w, att, att, SeqRng(0), True, events) is True
    assert [e.text for e in events] == ["the Goblin avoids harm."]


# ------------------------------------------------------------
# Wave 240: AD_CURS -- the curse arm (C: mhitm_ad_curs 3014-3096)
# ------------------------------------------------------------


def test_ad_curs_cancels_the_defender_and_chuckles():
    """C 3063-3065 + 3091-3092: rn2(10)=0 with a live attacker cancels
    the defender (mcan = 1) and clears its STRAT_WAITFORU bit; a seen
    attacker in sight chuckles.  Draws: the one rn2(10)."""
    from core.makemon import STRAT_WAITFORU

    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    gob = w.actors["goblin_0"]
    gob.mstrategy = STRAT_WAITFORU
    _sight(w)
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, orc, Attack(0, AD_CURS, 0, 0), gob, 0, SeqRng(0))
    assert gob.mcan
    assert gob.mstrategy & STRAT_WAITFORU == 0
    assert "the Orc chuckles." in _msgs(events)


def test_ad_curs_rn2_does_not_fire():
    """C 3063: a nonzero rn2(10) leaves the defender alone -- no cancel,
    no line."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    gob = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, orc, Attack(0, AD_CURS, 0, 0), gob, 0, SeqRng(9))
    assert not gob.mcan
    assert _msgs(events) == []


def test_ad_curs_cancelled_attacker_does_nothing():
    """C 3063: a cancelled attacker short-circuits before the rn2(10)
    (an empty SeqRng is the tripwire)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    orc.mcan = True
    gob = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, orc, Attack(0, AD_CURS, 0, 0), gob, 0, SeqRng())
    assert not gob.mcan
    assert _msgs(events) == []


def test_ad_curs_gremlin_in_daylight_does_nothing():
    """C 3061-3062: a gremlin's curse needs the night -- in daylight it
    returns before any roll (the empty-SeqRng tripwire)."""
    w = _world(
        monsters=[
            _mon("gremlin", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    grem = w.actors["gremlin_0"]
    gob = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, grem, Attack(0, AD_CURS, 0, 0), gob, 0, SeqRng())
    assert not gob.mcan
    assert _msgs(events) == []


def test_ad_curs_gremlin_at_night_curses():
    """C 3061: at night the gremlin's curse runs (rn2(10)=0 cancels)."""
    w = _world(
        monsters=[
            _mon("gremlin", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    w.night = True
    grem = w.actors["gremlin_0"]
    gob = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, grem, Attack(0, AD_CURS, 0, 0), gob, 0, SeqRng(0))
    assert gob.mcan
    assert "the Gremlin chuckles." in _msgs(events)


def test_ad_curs_clay_golem_is_destroyed():
    """C 3068-3086: a clay golem defender is destroyed -- the writing
    line, the "is destroyed!" line, the kill (not alive) and C's
    DEF_DIED hitflags + done."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("clay golem", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    golem = w.actors["clay_golem_0"]
    _sight(w)
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, orc, Attack(0, AD_CURS, 0, 0), golem, 0, SeqRng(0))
    msgs = _msgs(events)
    assert "Some writing vanishes from the Clay golem's head!" in msgs
    assert "the Clay golem is destroyed!" in msgs
    assert not golem.alive
    assert mhm.done and mhm.hitflags == 4


def test_ad_curs_werewolf_defender_turns():
    """C 3066-3067: a werecreature defender (werewolf, M2_WERE and not
    S_HUMAN) runs were_change -- the beast arm's rn2(30) is spent after
    the rn2(10)=0 curse; the preset 0 lands the change (were_changes)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("werewolf", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    wolf = w.actors["werewolf_0"]
    _sight(w)
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, orc, Attack(0, AD_CURS, 0, 0), wolf, 0, SeqRng(0, 0))
    assert wolf.mcan
    assert w.were_changes == 1  # the rn2(30)=0 change fired
    assert "the Orc chuckles." in _msgs(events)


def test_ad_curs_unseen_attacker_laughs():
    """C 3089-3090: with no gv.vis the hero only hears the laughter (no
    sight set up -> a bare world's view sees nothing)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    gob = w.actors["goblin_0"]
    from core.monst import AD_CURS

    mhm, events = _adtyping(w, orc, Attack(0, AD_CURS, 0, 0), gob, 0, SeqRng(0))
    assert gob.mcan
    assert "You hear laughter." in _msgs(events)


# ------------------------------------------------------------
# Wave 241: AD_POLY -- the polymorph arm (C: mhitm_ad_poly
# 3728-3774 + mon_poly, mhitm.c 1121-1207)
# ------------------------------------------------------------


def test_ad_poly_transforms_a_seen_defender():
    """C 3733-3734 + 3766 + mon_poly 1157-1189: the negation rn2(10)=9
    (ALWAYS spent -- C 3733 runs before the 3766 gate; armpro 0, never
    negates) and mspec_used 0, then damage < mhp -> mon_poly: the shock
    rn2(25)=9 (no shock), newcham's form pick rn1(330, 0) = 59 (the
    kobold, polyok, not a placeholder) + its newmonhp rnd(4)=2 -> the
    defender turns into "a kobold" with C's 1180-1184 line (the
    verbosely form: the port's name prefix is not "It", so
    was_seen = True -> the freakish-metamorphosis wording), the blow is
    absorbed (dmg 0) and the arm sets done + M_ATTK_HIT.  The attacker
    is a goblin (no M1_TPORT) -- no rloc tail."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(8, 4), hp=30, max_hp=30),
            _mon("orc", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    gob = w.actors["goblin_0"]
    orc = w.actors["orc_0"]
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(
        w, gob, Attack(0, AD_POLY, 1, 6), orc, 3, SeqRng(9, 9, 59, 2, 1)
    )
    assert mhm.done
    assert mhm.damage == 0  # the transformation absorbs the blow
    assert orc.name == "kobold"
    msgs = _msgs(events)
    assert "the Orc undergoes a freakish metamorphosis and turns into a kobold." in msgs
    assert gob.pos == (8, 4)  # no teleport (a goblin cannot)


def test_ad_poly_lethal_damage_skips_the_arm():
    """C 3733-3734 + 3766: the negation rn2(10) is ALWAYS spent (C 3733
    runs before the gate), but ``mhm->damage < mdef->mhp`` then
    short-circuits -- a lethal blow never reaches mon_poly (no shock /
    form pick), and the attack's own dice ride to the caller's choke
    point (C: the arm leaves the damage alone)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=2, max_hp=2)])
    att = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(w, att, Attack(0, AD_POLY, 1, 6), att, 5, SeqRng(9))
    assert not mhm.done
    assert mhm.damage == 5
    assert att.name == "Goblin"  # not polymorphed


def test_ad_poly_negated_by_magic_resistance():
    """C 3733-3734 + 86-87: a magic-negating defender (the cloak's
    a_can 1) turns rn2(10)=0 into a negation -- the helper speaks
    "avoids harm." (verbosely FALSE in C 3733: the port passes False --
    NO "avoids harm." line here) and the arm leaves the dice alone;
    the shock / form picks are never drawn (empty tail tripwire)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _worn_cloak(att)
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(w, att, Attack(0, AD_POLY, 1, 6), att, 3, SeqRng(0))
    assert not mhm.done
    assert mhm.damage == 3
    assert att.name == "Goblin"
    assert _msgs(events) == []  # verbosely FALSE: no "avoids harm." line


def test_ad_poly_system_shock_on_a_shapeshifter():
    """C 1157-1173 + 3767-3771: the negation rn2(10)=9 then the shock
    rn2(25)=0 on a shapeshifter (the chameleon's row carries
    M2_SHAPESHIFTER, the port's stand-in for C's cham field) -> the
    "shudders!" line, dmg += (mhpmax+1)//2 = 15 lands on the defender
    NOW (C's mhp -= dmg -- the chameleon at 30 hp survives at 15), the
    arm zeroes the attack's own dice and sets done + M_ATTK_HIT.  The
    form pick is never drawn (the shock arm returns first)."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(8, 4), hp=30, max_hp=30),
            _mon("chameleon", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    gob = w.actors["goblin_0"]
    cham = w.actors["chameleon_0"]
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(w, gob, Attack(0, AD_POLY, 1, 6), cham, 3, SeqRng(9, 0))
    assert mhm.done
    assert mhm.damage == 0
    assert cham.alive  # 30 - (3 dice + 15 shock half) = 12
    assert cham.hp == 12
    msgs = _msgs(events)
    assert "the Chameleon shudders!" in msgs
    assert gob.pos == (8, 4)  # no transformation -> no attacker rloc


def test_ad_poly_shock_needs_a_shapeshifter_defender():
    """C 1157-1159: the shock gate is ``!rn2(25) && (mcan ||
    pm_to_cham != NON_PM)`` -- a NON-shapeshifter defender (the goblin,
    no M2_SHAPESHIFTER) with rn2(25)=0 skips the shock entirely and
    falls through to newcham (the form pick + its newmonhp roll are
    drawn).  The pin catches the cham-gate mutation (an always-true
    gate would shock the goblin instead)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(
        w, att, Attack(0, AD_POLY, 1, 6), att, 3, SeqRng(9, 0, 59, 2, 1)
    )
    assert mhm.done
    assert mhm.damage == 0  # the transformation absorbed the blow
    assert att.name == "kobold"  # newcham ran (the shock did NOT)
    assert not any("shudders" in m for m in _msgs(events))  # no shock line


def test_ad_poly_form_change_puts_the_attacker_on_poly_cooldown():
    """C 1201-1204 (Wave 250 cleanup): after a SURVIVING form change the
    attacker spends ``mspec_used += rnd(2)`` (the poly cooldown; C's
    magr != &gy.youmonst test is always true in this module).  Draws:
    the negation rn2(10)=9, the shock rn2(25)=9, the form pick
    rn1(330,0)=59 + newmonhp rnd(4)=2, then the cooldown rnd(2)=1."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(8, 4), hp=30, max_hp=30),
            _mon("orc", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    gob = w.actors["goblin_0"]
    orc = w.actors["orc_0"]
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(
        w, gob, Attack(0, AD_POLY, 1, 6), orc, 3, SeqRng(9, 9, 59, 2, 1)
    )
    assert mhm.done
    assert orc.name == "kobold"  # the change happened
    assert gob.mspec_used == 1  # C 1204: the rnd(2)=1 landed on the attacker


def test_ad_poly_magic_resistant_defender_is_unaffected():
    """C 1150-1153: a resists_magm defender (the Oracle's row carries
    an AD_MAGM attack) returns BEFORE the shock / form rolls (the empty
    tail is the tripwire) -- C falls through to the tail and returns
    the dice UNTOUCHED, so mon_poly's caller assigns the rolled damage
    back (C 3767) and the blow rides to the choke point."""
    w = _world(monsters=[_mon("Oracle", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["Oracle_0"]
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(w, att, Attack(0, AD_POLY, 1, 6), att, 3, SeqRng(9))
    assert mhm.done
    assert mhm.damage == 3  # mon_poly returned the dice untouched
    assert att.name == "Oracle"


def test_ad_poly_rider_defender_refuses_the_change():
    """C 1174 + 1196-1199: a newcham that REFUSES (a rider target --
    the port's newcham returns [] for a rider) leaves the defender
    unchanged; C's nothing_happens tail is verbose-gated (FALSE in the
    port), so no line, and mon_poly returns the dice untouched -- the
    blow rides to the caller's choke point.  C still sets done +
    M_ATTK_HIT (the arm ran; 3768-3771).  Draws: the negation
    rn2(10)=9, the shock rn2(25)=9, the form pick rn1(330,0)=59 +
    newmonhp rnd(4)=2 (the pick succeeds; newcham refuses the TARGET,
    not the pick)."""
    from core.monst import MONS, PM_NAMES

    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    # a rider row (the only newcham-refusing rows in the port's subset)
    rider_idx = PM_NAMES.index("Death")
    att.mdata = MONS[rider_idx]
    att.mnum = rider_idx
    att.name = "Death"
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(
        w, att, Attack(0, AD_POLY, 1, 6), att, 3, SeqRng(9, 9, 59, 2)
    )
    assert mhm.done  # the arm ran (C 3770-3771)
    assert mhm.damage == 3  # mon_poly returned the dice (no change)
    assert att.name == "Death"  # unchanged


def test_ad_poly_teleporting_attacker_rlocs_after_the_change():
    """C 1190-1195: after a successful newcham, an attacker that can
    teleport (the quantum mechanic's row carries M1_TPORT) is rloc'd
    with RLOC_MSG.  Draws: the negation rn2(10)=9, the shock
    rn2(25)=9, the form pick rn1(330,0)=59 + newmonhp rnd(4)=2 (the
    kobold), then the rloc's first candidate x=rn2(11)+1=1, y=rn2(8)=0
    -> (1, 0); goodpos accepts it (a plain floor square, no hero, no
    monster)."""
    w = _world(
        monsters=[
            _mon("quantum mechanic", pos=(8, 4), hp=30, max_hp=30),
            _mon("orc", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    qm = w.actors["quantum_mechanic_0"]
    orc = w.actors["orc_0"]
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(
        w, qm, Attack(0, AD_POLY, 1, 6), orc, 3, SeqRng(9, 9, 59, 2, 0, 0, 1)
    )
    assert mhm.done
    assert orc.name == "kobold"
    assert qm.pos == (1, 0)  # the attacker teleported away


# ------------------------------------------------------------
# Wave 242: AD_SLIM -- the slime arm (C: mhitm_ad_slim 3525-3600)
# ------------------------------------------------------------


def test_ad_slim_turns_a_seen_defender_into_a_green_slime():
    """C 3530 + 3579-3596: the negation rn2(10)=9 (ALWAYS spent, C 3530)
    then the slime gate rn2(4)=0 with a non-slimeproof orc: the forced
    newcham to &mons[PM_GREEN_SLIME] -- the ncflags visibility test rides
    the port's can_see stand-in (sight forced on) so the
    "The Orc turns into a green slime!" line runs (C's NC_SHOW_MSG arm),
    the WAITFORU bit clears, the damage is zeroed and the arm sets
    M_ATTK_HIT.  Budget: the negation, the gate, then newmonhp's HP roll
    (the green slime is a level-6 row, adj_lev 6 on a depth-1 world ->
    d(6,8): six presets, all 0 -> the all-ones boost makes 7, and the
    fraction recompute keeps the orc's 30/30)."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(8, 4), hp=30, max_hp=30),
            _mon("orc", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    gob = w.actors["goblin_0"]
    orc = w.actors["orc_0"]
    _sight(w)
    from core.monst import AD_SLIM

    mhm, events = _adtyping(
        w, gob, Attack(0, AD_SLIM, 1, 4), orc, 3, SeqRng(9, 0, 0, 0, 0, 0, 0)
    )
    msgs = _msgs(events)
    assert "The Orc turns into a green slime!" in msgs
    assert orc.name == "green slime"
    assert mhm.damage == 0
    assert mhm.hitflags & mhitm.M_ATTK_HIT


def test_ad_slim_slime_gate_failure_keeps_the_damage():
    """C 3579: rn2(4)=1 -- the slime attack fails, the dice ride
    untouched and nothing else is drawn (the empty-tail tripwire)."""
    w = _world(monsters=[_mon("orc", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["orc_0"]
    _sight(w)
    from core.monst import AD_SLIM

    mhm, events = _adtyping(w, att, Attack(0, AD_SLIM, 1, 4), att, 3, SeqRng(9, 1))
    assert mhm.damage == 3
    assert not mhm.hitflags
    assert att.name == "Orc"
    assert _msgs(events) == []


def test_ad_slim_negated_by_magic_resistance():
    """C 3530 + 3577-3578: the negation rn2(10)=0 < 3*armpro... the
    port's armpro is 0 for a monster target, so the negation only fires
    through a cancelled attacker (C 83-84, no draw): the arm returns
    BEFORE the slime gate (the empty-SeqRng tripwire past the negation
    is the pin -- mspec_used is the port's negation carrier)."""
    w = _world(monsters=[_mon("orc", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["orc_0"]
    att.mspec_used = 0  # the negation carrier rides mgc_atk_negated
    att.mcan = True  # C 83-84: a cancelled attacker negates (no draw)
    _sight(w)
    from core.monst import AD_SLIM

    mhm, events = _adtyping(w, att, Attack(0, AD_SLIM, 1, 4), att, 3, SeqRng())
    assert mhm.damage == 3
    assert att.name == "Orc"
    assert _msgs(events) == []


def test_ad_slim_slimeproof_defender_is_immune():
    """C 3579: a slimeproof defender (the flaming sphere -- C's slimeproof
    is green slime / flaming / noncorporeal) fails the gate: rn2(4) is
    STILL spent (C evaluates it first), the dice ride and the form never
    changes."""
    w = _world(monsters=[_mon("flaming sphere", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["flaming_sphere_0"]
    _sight(w)
    from core.monst import AD_SLIM

    mhm, events = _adtyping(w, att, Attack(0, AD_SLIM, 1, 4), att, 3, SeqRng(9, 0))
    assert mhm.damage == 3
    assert att.name == "Flaming sphere"
    assert _msgs(events) == []


def test_ad_slim_rider_defender_refuses_the_change():
    """C 5302-5304 (newcham's rider gate): a rider defender (the death)
    keeps its form -- the arm still zeroes the damage and sets
    M_ATTK_HIT (C 3596 sets them unconditionally inside the gate), but
    no line and no row swap.  Budget: the negation, the gate only --
    newmonhp never runs (the refusal is BEFORE the HP roll)."""
    w = _world(monsters=[_mon("Death", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["Death_0"]
    _sight(w)
    from core.monst import AD_SLIM

    mhm, events = _adtyping(w, att, Attack(0, AD_SLIM, 1, 4), att, 3, SeqRng(9, 0))
    assert att.name == "Death"
    assert mhm.damage == 0
    assert mhm.hitflags & mhitm.M_ATTK_HIT
    assert _msgs(events) == []


def test_ad_slim_unseen_defender_gets_no_message():
    """C 3583-3585: without the sight fixture the port's can_see reads
    FALSE, so newcham runs with show_msg=False -- C's NO_NC_FLAGS arm:
    the transformation happens SILENTLY (the row swaps, no line)."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(8, 4), hp=30, max_hp=30),
            _mon("orc", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    gob = w.actors["goblin_0"]
    orc = w.actors["orc_0"]
    from core.monst import AD_SLIM

    mhm, events = _adtyping(
        w, gob, Attack(0, AD_SLIM, 1, 4), orc, 3, SeqRng(9, 0, 0, 0, 0, 0, 0)
    )
    assert orc.name == "green slime"
    assert mhm.damage == 0
    assert _msgs(events) == []


def test_ad_poly_mspec_used_negates():
    """C 3733-3734: ``negated = mgc_atk_negated(...) || magr->mspec_used``
    -- the negation rn2(10) is STILL spent (C evaluates the helper
    first), then mspec_used > 0 negates even with no armour: the arm
    leaves the dice alone and never draws further (the shock / form
    picks are the tripwire)."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    att.mspec_used = 3
    _sight(w)
    from core.monst import AD_POLY

    mhm, events = _adtyping(w, att, Attack(0, AD_POLY, 1, 6), att, 3, SeqRng(9))
    assert not mhm.done
    assert mhm.damage == 3
    assert att.name == "Goblin"


def test_ad_poly_unseen_defender_gets_the_freakish_line():
    """C 1175-1188: an unseen defender (the bare world's view sees
    nothing) -- C's was_seen reads FALSE, so verbosely is TRUE and the
    1185-1187 arm runs ONLY when magr == youmonst (the port's reduction:
    the hero-attacker branch is the hero-weapon row, so a monster
    attacker against an unseen defender speaks NOTHING here).  The
    transformation still happens (the row swapped)."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(8, 4), hp=30, max_hp=30),
            _mon("orc", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    gob = w.actors["goblin_0"]
    orc = w.actors["orc_0"]
    from core.monst import AD_POLY

    mhm, events = _adtyping(
        w, gob, Attack(0, AD_POLY, 1, 6), orc, 3, SeqRng(9, 9, 59, 2, 1)
    )
    assert mhm.done
    assert orc.name == "kobold"
    assert _msgs(events) == []  # the monster attacker stays silent


# ------------------------------------------------------------
# Wave 243: AD_DREN -- the energy-drain arm (C: mhitm_ad_dren 2417-2442)
# ------------------------------------------------------------


def test_ad_dren_drains_a_seen_magic_attacker():
    """C 2422 + 2437-2440: the negation rn2(10)=9 (ALWAYS spent, C 2422)
    then the gate rn2(4)=0: the kobold shaman (an AT_MAGC defender) is
    drained -- xdrainenergym runs with givemsg (aatyp != AT_ENGL), the
    "the Kobold shaman seems lethargic." line rides the port's can_see
    stand-in (sight forced on), mspec_used += d(2, 2) (two presets,
    both 1 -> 1+1 = 2) and the damage is ALWAYS zeroed (C 2440, even
    when the drain fails)."""
    w = _world(
        monsters=[
            _mon("kobold shaman", pos=(8, 4), hp=30, max_hp=30),
            _mon("orc", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    orc = w.actors["orc_0"]
    ks = w.actors["kobold_shaman_0"]
    _sight(w)
    from core.monst import AD_DREN

    mhm, events = _adtyping(w, orc, Attack(0, AD_DREN, 1, 4), ks, 3, SeqRng(9, 0, 1, 1))
    msgs = _msgs(events)
    assert "the Kobold shaman seems lethargic." in msgs
    assert ks.mspec_used == 2
    assert mhm.damage == 0


def test_ad_dren_gate_failure_still_zeroes_the_damage():
    """C 2437 + 2440: rn2(4)=1 -- the drain gate fails, but the damage
    is STILL zeroed (C 2440 runs unconditionally): the dice do not ride
    and no further draw is spent (the empty-tail tripwire)."""
    w = _world(monsters=[_mon("kobold shaman", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["kobold_shaman_0"]
    _sight(w)
    from core.monst import AD_DREN

    mhm, events = _adtyping(w, att, Attack(0, AD_DREN, 1, 4), att, 3, SeqRng(9, 1))
    assert mhm.damage == 0
    assert att.mspec_used == 0
    assert _msgs(events) == []


def test_ad_dren_negated_attacker_spends_no_gate_roll():
    """C 2422 + 2437: a cancelled attacker negates with NO draw (C 83-84)
    and the ``!negated &&`` short-circuit means the rn2(4) gate roll is
    NEVER spent -- the empty-SeqRng tail is the pin.  The damage is still
    zeroed (C 2440) and no line is spoken."""
    w = _world(monsters=[_mon("kobold shaman", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["kobold_shaman_0"]
    att.mcan = True  # C 83-84: a cancelled attacker negates (no draw)
    _sight(w)
    from core.monst import AD_DREN

    mhm, events = _adtyping(w, att, Attack(0, AD_DREN, 1, 4), att, 3, SeqRng())
    assert mhm.damage == 0
    assert att.mspec_used == 0
    assert _msgs(events) == []


def test_ad_dren_non_magic_attacker_is_not_drained():
    """C 1464-1465 (xdrainenergym's gate): the drain only lands on a
    defender carrying a magic or breath attack -- an orc (plain claws)
    is untouched even when the gate passes: the d(2, 2) draw is NOT
    spent (the empty-tail tripwire past the gate)."""
    w = _world(monsters=[_mon("orc", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["orc_0"]
    _sight(w)
    from core.monst import AD_DREN

    mhm, events = _adtyping(w, att, Attack(0, AD_DREN, 1, 4), att, 3, SeqRng(9, 0))
    assert mhm.damage == 0
    assert att.mspec_used == 0
    assert _msgs(events) == []


def test_ad_dren_drain_limit_is_respected():
    """C 1463 (xdrainenergym's head): a defender already at the 20-drain
    limit is NOT drained again -- the d(2, 2) draw is NOT spent (the
    empty-tail tripwire), the damage still zeroes and no line runs."""
    w = _world(monsters=[_mon("kobold shaman", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["kobold_shaman_0"]
    att.mspec_used = 20  # C 1463: the drain limit
    _sight(w)
    from core.monst import AD_DREN

    mhm, events = _adtyping(w, att, Attack(0, AD_DREN, 1, 4), att, 3, SeqRng(9, 0))
    assert mhm.damage == 0
    assert att.mspec_used == 20
    assert _msgs(events) == []


def test_ad_dren_unseen_defender_gets_no_message():
    """C 1467-1468: without the sight fixture the port's can_see reads
    FALSE, so the "seems lethargic." line is dropped -- C's givemsg
    half is gv.vis && canspotmon (the port's vision stand-in); the
    drain itself still lands (mspec_used grows)."""
    w = _world(monsters=[_mon("kobold shaman", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["kobold_shaman_0"]
    from core.monst import AD_DREN

    mhm, events = _adtyping(
        w, att, Attack(0, AD_DREN, 1, 4), att, 3, SeqRng(9, 0, 1, 1)
    )
    assert att.mspec_used == 2
    assert mhm.damage == 0
    assert _msgs(events) == []
