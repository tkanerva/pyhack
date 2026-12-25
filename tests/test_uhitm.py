"""Tests for the uhitm.c port (core.uhitm).

uhitm is the hero->monster mirror of mhitu: an *effect-yielding producer*
(PLAN-MHITM-PURE.md 4) driven by ``core.rules.run_effects``.  The
entry point ``uhitm(world, mon_id, rng)`` runs the generator and
returns the APPLIED event stream.

Ground truth (../NetHack): src/uhitm.c hitum 757-815 (the roll at
780-781), known_hitum 586-646, double_punch 735-754, backstabbable
920-931, hmon 818-834, hmon_hitmon 1753-1935, hmon_hitmon_barehands
837-882, hmon_hitmon_weapon_melee 933-1067, hmon_hitmon_dmg_recalc
1435-1507, hmon_hitmon_stagger 1569-1585, hmon_hitmon_msg_hit
1636-1660, missum 5197-5214, shade_aware 1991-2011, hmonas 5423-5860;
src/weapon.c abon 949-989, hitval 148-187, weapon_hit_bonus 1544-1630,
weapon_dam_bonus 1643-1712, dmgval 215-356; src/zap.c exclam 3560-3567;
src/mhitu.c mattacku 708-724 + 806/912; include/monsters.h goblin
727-733, bat 1269-1275, ogre 2052-2059.

Two PORT MODEL notes:

* the to-hit.  C's find_roll_to_hit returns ``tmp = 1 + abon() +
  find_mac(target) + u.uhitinc + Luck/3 + u_level (+ hitval(weapon) +
  weapon_hit_bonus(weapon))`` and hitum() hits when ``rnd(20) < tmp``
  -- STRICT (781).  The port's ``known_hitum`` answers an "easy to
  hit" threshold of ``20 - AC`` and ``_weapon_hit_bonus`` adds C's
  bonus tail (weapon hitval + weapon_hit_bonus + abon), compared with
  ``roll <= threshold``.  For this file's goblin (AC 10) that is 12
  bare-handed (weapon_hit_bonus(NULL) +1 for an unskilled bare hand +
  abon +1) and 13 with the skilled short sword; C's tmp is 13 and 15.
* the wording carries the port's emoji prefix with C's sentence:
  "You hit the goblin." / "You hit the goblin!" (exclam: the damage
  <= 4 tail is "."), the verb switch (bash / lash / smite / hit) and
  "You miss the goblin."  The line reads can_see(), so the fixtures
  run vision_recalc (the ``_sight`` helper).
"""

from core import MoveCommand, step
from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_BAT, PM_GOBLIN, PM_OGRE, PM_ZRUTY
from core.objects import ObjClass, ObjType, W_WEP
from core.types import (
    DamageType,
    Item,
    Monster,
    ObjectType,
    you,
)
from core.uhitm import backstabbable, hmonas, known_hitum, uhitm
from core.weapon import P_SKILLED, Skill, Skills
from conftest import SeqRng, make_hero, make_world


def _typed(pm: int, pos=(7, 4), hp=8, **kw) -> Monster:
    """A monster wired to its species row (C: mtmp->data = &mons[pm]).

    ``ac`` is the row's ``mons[].ac`` -- C's DESCENDING armour class
    (goblin 10, bat 8, ogre 5).  The port's ``20 - AC`` threshold is
    arithmetic on that same number, not a second, ascending field
    (``Monster.ac`` is documented in core/types.py as the base body
    class, and core.worn.uac puts the outfit on top of it).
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


def _sight(w):
    """The test map's sight (the test_mhitm _sight pattern):
    vision_recalc then every square clear -- the hit / miss lines read
    can_see()."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


# ------------------------------------------------------------
# known_hitum
# ------------------------------------------------------------


def test_known_hitum_is_twenty_minus_monster_ac():
    """PORT MODEL: core.uhitm.known_hitum answers the port's "easy to
    hit" threshold, ``20 - AC`` (compared with ``roll <=``).

    C's counterpart is find_roll_to_hit (uhitm.c 364-427), whose base is
    ``1 + abon() + find_mac(mon) + u_level`` -- find_mac is the
    monster's AC with its worn armour subtracted (worn.c 716-736).  For
    the bare level-1 STR 12 / DEX 12 hero here abon() = 1 (weapon.c
    962-988), so C's tmp is 13 against the goblin and 8 against the
    ogre, i.e. its last hitting roll is 12 and 7 (hitum needs
    ``rnd(20) < tmp``, 781).
    """
    g = _typed(PM_GOBLIN)  # ac 10 (monsters.h 728)
    o = _typed(PM_OGRE)  # ac 5 (monsters.h 2053)
    assert known_hitum(g, make_hero()) == 10
    assert known_hitum(o, make_hero()) == 15


# ------------------------------------------------------------
# backstabbable
# ------------------------------------------------------------


def test_backstabbable():
    """C: backstabbable (uhitm.c 920-931) -- ``!amorphous && !is_whirly
    && !noncorporeal && mlet != S_BLOB && mlet != S_EYE && mlet !=
    S_FUNGUS && canseemon(mon) && (mon->mflee || helpless(mon))``.

    So an ordinary goblin is NOT backstabbable, a fleeing goblin is, a
    sleeping (helpless) one is, and a fleeing BAT or OGRE is too (the
    C test says nothing about size or flying).  ``world`` feeds the
    canseemon() test (the hero's IN_SIGHT array); without one the
    visibility term is FALSE.
    """
    w = make_world()
    _sight(w)
    gob = _typed(PM_GOBLIN)
    w.actors[gob.id] = gob
    assert backstabbable(gob, w) is False  # seen, but neither fleeing nor helpless
    gob.mflee = True
    assert backstabbable(gob, w) is True  # fleeing
    gob.mflee = False
    gob.sleeping = 3
    assert backstabbable(gob, w) is True  # helpless (the port's sleep stand-in)
    gob.sleeping = 0
    for pm in (PM_BAT, PM_OGRE):
        m = _typed(pm)
        m.mflee = True
        w.actors[m.id] = m
        assert backstabbable(m, w) is True
    # no world -> the canseemon() term is FALSE
    bat = _typed(PM_BAT)
    bat.mflee = True
    assert backstabbable(bat) is False
    # no species row at all -- the port's flat-stat monster
    plain = Monster(id="p", name="p", pos=(0, 0), hp=1, max_hp=1, ac=0)
    assert backstabbable(plain, w) is False


# ------------------------------------------------------------
# hmonas
# ------------------------------------------------------------


def test_hmonas():
    """PORT MODEL: the port's ``hmonas(target, hero)`` is a predicate,
    "the hero is attacking *as* this species" (it compares the hero's
    polymorphed row with the target's).

    C's hmonas(mon) takes ONE argument: it is the polymorph half of
    do_attack (``if (Upolyd) hmonas(mtmp); else hitum(mtmp, ...)``,
    uhitm.c 565-568).
    """
    hero = make_hero()  # conftest's mdata is PM_HUMAN: not a goblin
    g = _typed(PM_GOBLIN)
    assert hmonas(g, hero) is False
    hero.mdata = MONS[PM_GOBLIN]  # hero "as" a goblin now (C: Upolyd)
    assert hmonas(g, hero) is True  # same type -> True
    assert hmonas(_typed(PM_ZRUTY), hero) is False


# ------------------------------------------------------------
# uhitm (a single hero attack) -- the effect-yielding producer
# ------------------------------------------------------------


def test_uhitm_hit_produces_damage():
    """One bare-hand hit: the d20, exercise(A_DEX), the rnd(2) damage
    die, the stagger rnd(100) and the flee rn2(25) -- C's draw order."""
    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    # threshold 20-10 + weapon_hit_bonus(NULL)=1 + abon=1 = 12; the
    # preset 5 hits.  bare-hand damage is rnd(!martial_bonus() ? 2 : 4)
    # (uhitm.c 847): this non-monk hero rolls 1d2 -> 2.  The trailing
    # preset is the Wave-273 passive live-half rn2(3) gate (the goblin's
    # passive slot is NO_ATK -- no damage, no effect; the draw is C's
    # 6019 rn2(3) on a live target).
    ev = uhitm(w, g.id, SeqRng(5, 0, 2, 99, 1, 3))
    assert g.hp == 6
    de = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(de) == 1
    assert de[0].target == g.id and de[0].amount == 2
    assert de[0].damage_type == DamageType.MELEE and de[0].source == "player"
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit the goblin." for e in ev
    )


def test_uhitm_miss():
    """A miss runs missum (uhitm.c 5197-5214): the line, plus the wake
    when the target was asleep.  Here the goblin is awake."""
    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    # threshold 12 ; the preset 15 misses and rolls no damage die; the
    # trailing preset is the Wave-273 passive live-half rn2(3) gate
    # (C 789 runs passive() on a MISS too -- malive carries it)
    ev = uhitm(w, g.id, SeqRng(15, 3))
    assert ev == [MessageEvent("🛡️ You miss the goblin.")]


def test_uhitm_ignores_flat_and_dead_targets():
    """Two pyhack-only guards, and neither may consume an rng draw.

    "flat" = a monster with no PerMonst row (the demo's flat-stat
    monster); in C every monster has ``mons[]`` data.  ``alive`` is
    port book-keeping: C's test is ``DEADMONSTER(mon)`` (``mhp < 1``)
    and it lives at the CALL sites -- ``!DEADMONSTER(mtmp)`` in
    do_attack's atk_done check (uhitm.c 577) and the
    ``if (DEADMONSTER(mon)) break;`` in hmonas (5848) -- never inside
    hmon().
    """
    w = make_world()
    flat = Monster(id="flat", name="goblin", pos=(7, 4), hp=8, max_hp=8, ac=7)
    w.actors[flat.id] = flat
    assert uhitm(w, flat.id, SeqRng()) == []
    dead = _typed(PM_GOBLIN, hp=1)
    dead.alive = False
    w.actors[dead.id] = dead
    assert uhitm(w, dead.id, SeqRng()) == []


def test_uhitm_applies_its_damage_through_the_driver():
    """The generator protocol: ``uhitm`` drives ``_hitum`` through
    ``core.rules.run_effects``, so the DamageEvent intent is applied by
    the choke point before the producer resumes (C: ``mon->mhp -=
    hmd.dmg``, uhitm.c 1845, then the death handling 1899-1910 and the
    ``wakeup(mon, TRUE)`` of a surviving victim 1926)."""
    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    ev = uhitm(w, g.id, SeqRng(5, 0, 2, 99, 1, 3))
    assert g.hp == 6
    assert any(isinstance(e, DamageEvent) and e.target == g.id for e in ev)


def test_uhitm_kill_spends_the_death_events():
    """A killing blow: the hit line first, then the death the choke
    point speaks (C: msg_hit 1870, then killed() 1908)."""
    w = make_world()
    g = _typed(PM_GOBLIN, hp=1)
    w.actors[g.id] = g
    _sight(w)
    ev = uhitm(w, g.id, SeqRng(5, 0, 2, 99, 3))
    assert not g.alive
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert texts[0] == "⚔️ You hit the goblin."
    assert any("dies" in t for t in texts)


# ------------------------------------------------------------
# the weapon path
# ------------------------------------------------------------


def _sword() -> Item:
    """The demo's starting weapon (same wiring as worldgen)."""
    return Item(
        id="sword_0",
        otype=ObjectType.WEAPON,
        name="short sword",
        otyp=ObjType.SHORT_SWORD.value,
        oclass=ObjClass.WEAPON.value,
    )


def _hero_with_sword(**kw):
    """The demo hero (worldgen's wiring): wields the short sword, is
    P_SKILLED with it, ulevel 1 / ustr 12 / udex 12.

    The C bonuses that apply (uhitm.c 413-424: hitval only while
    wielding a weapon, weapon_hit_bonus for any weapon attack,
    bare-handed included): weapon_hit_bonus(+2 at
    P_SKILLED, weapon.c 1571-1573) + abon(+1: STR 12 -> sbon 0, the
    ``u.ulevel < 3`` kludge +1, DEX 12 -> no further change, weapon.c
    962-988) + hitval(short sword)(0: spe 0 and oc_hitbon 0, weapon.c
    148-187) = +3.  PORT MODEL: known_hitum folds those +3 into
    ``20 - AC`` where C also has the leading ``1 + u_level``, so the
    port's threshold is 13 and C's tmp is 15.
    """
    hero = make_hero(**kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    skills = Skills()
    skills.skill[int(Skill.P_SHORT_SWORD)] = P_SKILLED
    skills.max_skill[int(Skill.P_SHORT_SWORD)] = P_SKILLED
    you(hero).skills = skills
    sword = _sword()
    sword.owornmask = W_WEP  # PLAN-DROP phase C: the bit is the wield
    hero.inventory.append(sword)
    return hero, sword


def test_uhitm_weapon_hit_rolls_the_weapon_path():
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    # threshold 20 - 10 + 3 = 13; roll 5 hits (C: tmp 15).
    # Damage: the short sword's small-monster die is 1d6 (objects.h
    # 244-246: sdam 6 / ldam 8), plus hmon_hitmon_dmg_recalc's
    # weapon_dam_bonus +1 at P_SKILLED (weapon.c 1669-1671): 3 + 1 = 4.
    # The trailing preset is the Wave-273 passive live-half rn2(3) gate.
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))
    assert g.hp == 4
    de = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(de) == 1
    assert de[0].target == g.id and de[0].amount == 4
    assert de[0].damage_type == DamageType.MELEE and de[0].source == "player"
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit the goblin." for e in ev
    )


def test_uhitm_weapon_threshold_includes_the_bonus():
    # PORT MODEL: a roll of 13 hits WITH the +3 bonus (the bare-hand
    # base of 10 would miss it), and a roll of 14 still misses.
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    ev = uhitm(w, g.id, SeqRng(13, 0, 2, 1, 3))
    assert any(isinstance(e, DamageEvent) and e.amount == 3 for e in ev)
    # ...and a roll of 14 still misses
    hero2, sword2 = _hero_with_sword()
    w2 = make_world(hero=hero2)
    w2.items[sword2.id] = sword2
    g2 = _typed(PM_GOBLIN)
    w2.actors[g2.id] = g2
    _sight(w2)
    ev = uhitm(w2, g2.id, SeqRng(14, 3))
    assert ev == [MessageEvent("🛡️ You miss the goblin.")]


def test_uhitm_weapon_miss():
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    # threshold 13 ; roll 20 -> miss (no damage roll is made).  A
    # natural 20 misses in C too: ``rnd(20) < tmp`` needs tmp > 20.
    # The trailing preset is the Wave-273 passive live-half rn2(3) gate.
    ev = uhitm(w, g.id, SeqRng(20, 3))
    assert ev == [MessageEvent("🛡️ You miss the goblin.")]


def test_uhitm_no_wielded_weapon_keeps_bare_hand_path():
    """A typed target + a hero without a wielded weapon stays on the
    bare-hand path (regression guard for the weapon wiring)."""
    w = make_world()  # plain hero, no weapon
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    # threshold 20 - 10 + weapon_hit_bonus(NULL)=1 + abon=1 = 12 ;
    # roll 5 -> hit ; 1d2 -> 2.  The trailing preset is the Wave-273
    # passive live-half rn2(3) gate.
    ev = uhitm(w, g.id, SeqRng(5, 0, 2, 99, 1, 3))
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit the goblin." for e in ev
    )


def test_uhitm_bare_hand_second_attack_is_the_double_punch():
    """C: double_punch (uhitm.c 735-754) -- a hero with no weapon and no
    shield whose bare-hand skill is above basic rolls
    ``(skl_lvl - P_BASIC) > rn2(5)`` for a second attack (the
    ``twohits`` flag)."""
    from core.weapon import P_EXPERT

    hero = make_hero()
    skills = Skills()
    skills.skill[int(Skill.P_BARE_HANDED_COMBAT)] = P_EXPERT
    skills.max_skill[int(Skill.P_BARE_HANDED_COMBAT)] = P_EXPERT
    you(hero).skills = skills
    w = make_world(hero=hero)
    g = _typed(PM_GOBLIN, hp=20)
    w.actors[g.id] = g
    _sight(w)
    # the double_punch rn2(5) = 0 -> True; then the two attacks each
    # draw the d20, the exercise rn2(19) and the rnd(2) die, plus the
    # stagger rnd(100) and the flee rn2(25) of each.  The bare-hand
    # damage is the rnd(2) die plus weapon_dam_bonus(P_EXPERT) +2 -> 3.
    ev = uhitm(w, g.id, SeqRng(0, 5, 0, 1, 99, 1, 3, 5, 0, 1, 99, 1, 3, 3))
    assert sum(1 for e in ev if isinstance(e, DamageEvent)) == 2
    assert g.hp == 14


def test_hmon_hitmon_msg_silver_wording():
    """C: hmon_hitmon_msg_silver (1662-1699) -- the sear line reads
    mon_nam() with the s_suffix(...) + " flesh" tail on a corporeal
    body (1694-1695)."""
    from core.uhitm import HitmonData, _hmon_hitmon_msg_silver

    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    hmd = HitmonData(mdat=g.mdata)
    events: list = []
    _hmon_hitmon_msg_silver(w, hmd, g, events)
    assert events[0].text == "⚔️ The silver sears the goblin's flesh!"
    # the unseen arm highc's "It"
    w2 = make_world()
    g2 = _typed(PM_GOBLIN)
    w2.actors[g2.id] = g2
    hmd2 = HitmonData(mdat=g2.mdata)
    events2: list = []
    _hmon_hitmon_msg_silver(w2, hmd2, g2, events2)
    assert events2[0].text == "⚔️ Its flesh is seared!"


def test_uhitm_rogue_backstab_bonus():
    """C: hmon_hitmon_weapon_melee 960-965 -- a Rogue's skilled melee hit
    on a backstabbable (fleeing) monster: the "strike from behind" line
    and rnd(u.ulevel) extra damage."""
    from core.role import PM_ROGUE, ROLES

    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.hero_role = next(i for i, r in enumerate(ROLES) if r.mnum == PM_ROGUE)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    g.mflee = 1
    w.actors[g.id] = g
    _sight(w)
    # d20=5 hit; exercise rn2(19); 1d6=3 + weapon_dam_bonus 1; the
    # backstab rnd(u.ulevel=1) = 1 -> 5; the flee rn2(25) = 1; the
    # trailing preset is the Wave-273 passive live-half rn2(3) gate
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 1, 1, 3))
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert "You strike the goblin from behind!" in texts
    assert any(isinstance(e, DamageEvent) and e.amount == 5 for e in ev)

    # a non-Rogue hero against the same fleeing goblin gets no bonus
    hero2, sword2 = _hero_with_sword()
    w2 = make_world(hero=hero2)
    w2.items[sword2.id] = sword2
    g2 = _typed(PM_GOBLIN)
    g2.mflee = 1
    w2.actors[g2.id] = g2
    _sight(w2)
    ev = uhitm(w2, g2.id, SeqRng(5, 0, 3, 1, 3))
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert "You strike the goblin from behind!" not in texts
    assert any(isinstance(e, DamageEvent) and e.amount == 4 for e in ev)


def test_uhitm_exclam_punctuation_follows_the_damage():
    """C: exclam (zap.c 3560-3567) -- "." up to 4 damage, "!" above."""
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN, hp=20)
    w.actors[g.id] = g
    _sight(w)
    # 1d6=6 + the P_SKILLED weapon_dam_bonus +1 = 7 -> "!"; the trailing
    # preset is the Wave-273 passive live-half rn2(3) gate
    ev = uhitm(w, g.id, SeqRng(5, 0, 6, 1, 3))
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit the goblin!" for e in ev
    )


def test_uhitm_badly_hurt_monster_may_flee():
    """C: known_hitum 625-633 -- a hit that leaves the monster below half
    hp draws rn2(25); on the 1-in-25 the monster flees (monflee, with a
    rnd(100) timer on the 1-in-3)."""
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN, hp=6)
    w.actors[g.id] = g
    _sight(w)
    # d20=5 hit; exercise rn2(19); 1d6=3 +1 = 4 -> hp 2 (below 6//2);
    # the flee rn2(25) = 0, the timer rn2(3) = 0, rnd(100) = 50; the
    # trailing preset is the Wave-273 passive live-half rn2(3) gate
    uhitm(w, g.id, SeqRng(5, 0, 3, 0, 0, 50, 3))
    assert g.hp == 2
    assert g.mflee and g.mfleetim == 50


# ------------------------------------------------------------
# the never-hit-with-wielded-weapon conduct (Wave 268)
# ------------------------------------------------------------


def test_first_weapon_hit_logs_the_first_wielded_hit():
    """C: known_hitum 616-617 increments ``u.uconduct.weaphit`` on a
    weapon hit; hmon_hitmon 1834-1844 calls ``first_weapon_hit`` when
    the counter is <= 1 and the hit lands (obj is the wielded weapon,
    melee, dmg > 0); first_weapon_hit 1962-1989 writes the livelog
    line.  The port records it in ``World.conduct_log``."""
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    assert you(hero).uconduct.weaphit == 0
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))
    assert g.hp == 4
    # C 616-617: the counter incremented on the hit
    assert you(hero).uconduct.weaphit == 1
    # C 1987-1988: the livelog line (the weapon's simpleonames name)
    assert w.conduct_log == [
        "hit with a wielded weapon (short sword) for the first time"
    ]
    # C 641-642's cutworm arm is unaffected; the stream is unchanged
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit the goblin." for e in ev
    )


def test_first_weapon_hit_logs_only_once():
    """The counter keeps growing; C 1843's ``weaphit <= 1`` test keeps
    the log to ONE line for the wielded-weapon conduct."""
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN, hp=40)
    w.actors[g.id] = g
    _sight(w)
    uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))  # first hit: weaphit 1
    uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))  # second: weaphit 2 (> 1)
    assert you(hero).uconduct.weaphit == 2
    assert len(w.conduct_log) == 1


def test_first_weapon_hit_skips_the_bare_hand():
    """C 616's ``weapon &&`` gate: a bare-hand hit never increments the
    counter and never logs."""
    w = make_world()  # plain hero, no weapon
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    uhitm(w, g.id, SeqRng(5, 0, 2, 99, 1, 3))
    assert you(w.hero).uconduct.weaphit == 0
    assert w.conduct_log == []


def test_first_weapon_hit_skips_the_miss():
    """C 609-610: a miss never reaches the counter (616-617) nor the
    log; the Vorpal-Blade restore (638-639) is the no-damage arm."""
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    uhitm(w, g.id, SeqRng(20, 3))  # miss
    assert you(hero).uconduct.weaphit == 0
    assert w.conduct_log == []


def test_first_weapon_hit_logs_a_cursed_weapon():
    """C 1970-1972: the "cursed " prefix when the curse is known
    (bknown); C 2461's plural when quan > 1."""
    hero, sword = _hero_with_sword()
    sword.cursed = True
    sword.bknown = True
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    _sight(w)
    uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))
    assert w.conduct_log == [
        "hit with a wielded weapon (cursed short sword) for the first time"
    ]


# ------------------------------------------------------------
# step() integration: the hero bumps a typed monster
# ------------------------------------------------------------


def test_step_hero_bumps_typed_monster_uses_uhitm():
    """One hero bump = the hero's uhitm attack, then the goblin's
    counter-attack."""
    g = _typed(PM_GOBLIN)
    w = make_world(monsters=[g])
    # hero attack: roll 5 (hit), exercise(A_DEX), 1d2=2 -> goblin 8->6,
    #   the stagger rnd(100), the flee rn2(25)
    # goblin counterattack (mhitu): roll 20 -> miss (no hero damage)
    # the trailing 0: the goblin's end-of-turn movement ration
    ev = step(w, MoveCommand(1, 0), SeqRng(5, 0, 2, 99, 1, 3, 20, 0))
    assert w.hero.pos == (6, 4)  # bumping does not move the hero
    assert g.hp == 6
    assert w.hero.hp == 25
    assert any(
        isinstance(e, MessageEvent) and "You hit the goblin" in e.text for e in ev
    )


def test_step_hero_bumps_flat_monster_keeps_simple_path():
    """The flat-stat fallback is pyhack-only -- C always attacks through
    attack_checks/mattacku/hitum, and every C monster has species data.
    The capitalised "Goblin" is this fixture's ``Monster.name``
    (conftest.make_monster), not a C naming rule: C's mon_nam() gives
    "the goblin".
    """
    flat = Monster(id="flat", name="Goblin", pos=(7, 4), hp=8, max_hp=8, ac=7)
    w = make_world(monsters=[flat])
    # hero: d20=2 (hits), 1d2=2; then the flat monster's counterattack
    # through the simple path: d20=20 > 20 - hero.ac(5) = 15 -> miss
    ev = step(w, MoveCommand(1, 0), SeqRng(2, 2, 20))
    assert flat.hp == 6
    assert any(
        isinstance(e, MessageEvent) and "You hit Goblin for 2 damage" in e.text
        for e in ev
    )
