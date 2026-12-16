"""Tests for the uhitm.c port (core.uhitm).

uhitm is the hero->monster mirror of mhitu: a *producer* that emits
DamageEvent / MessageEvent intents, applied by
``rules.process_events``.  These tests assert on the produced intents
AND on the resulting world state after processing / stepping.

Ground truth (../NetHack): src/uhitm.c find_roll_to_hit 364-427,
hitum 757-815 (the roll at 780-781), known_hitum 586-646, double_punch
735-754, backstabbable 919-931, hmon_hitmon_barehands 837-882,
hmon_hitmon_weapon_melee 933-1067, hmon_hitmon_dmg_recalc 1435-1507,
hmon_hitmon_msg_hit 1636-1660, hmon_hitmon's ``mon->mhp -= hmd.dmg``
(1845), missum 5197-5214, hmonas 5423-5860; src/weapon.c abon 949-989,
hitval 148-187, weapon_hit_bonus 1544-1630, weapon_dam_bonus 1643-1712,
dmgval 215-356; src/zap.c exclam 3560-3567; src/mhitu.c mattacku
708-724 + 806/912; include/monsters.h goblin 727-733, bat 1269-1275,
ogre 2052-2059.

Two things in this file are the PORT's model, labelled "PORT MODEL"
where they appear:

* the to-hit.  C's find_roll_to_hit returns ``tmp = 1 + abon() +
  find_mac(target) + u.uhitinc + Luck/3 + u_level (+ hitval(weapon) +
  weapon_hit_bonus(weapon))`` and hitum() hits when ``rnd(20) < tmp``
  -- STRICT (781).  The port's ``known_hitum`` answers an "easy to
  hit" threshold of ``20 - AC + bonuses`` compared with ``roll <=``.
  For this file's goblin (AC 10) that is 10 bare-handed and 13 with
  the skilled short sword; C's tmp is 13 and 15, so C's last hitting
  roll is 12 bare-handed and 14 armed.
* the wording.  C prints "You hit the goblin." / "You miss the
  goblin." -- the article comes from mon_nam(), and exclam() adds only
  a punctuation mark ("." for damage <= 4, "!" above, zap.c
  3560-3567), never a number.  The port's "⚔️ You hit goblin for 2
  damage." / "🛡️ You miss." rendering is pinned repo-wide
  (tests/test_demo.py:82, tests/test_rings.py:608), so it is
  documented here and not "fixed" in this suite.
"""

from core import MoveCommand, step
from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_BAT, PM_GOBLIN, PM_OGRE, PM_ZRUTY
from core.objects import ObjClass, ObjType, W_WEP
from core.rules import process_events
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
    class, and core.worn.uac puts the outfit on top of it).  The name
    is ``pmnames[2]``, which is NEUTRAL because ``enum mgender { MALE,
    FEMALE, NEUTRAL }`` (monflag.h 214-215); all three species used
    here carry one NAM() name anyway.

    ``m_lev`` keeps its dataclass default 0: that coincides with the
    goblin's LVL(0, ...) (monsters.h 728) but not with the ogre's 5,
    which is why the monster-vs-hero fixture below is a goblin.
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
# known_hitum
# ------------------------------------------------------------


def test_known_hitum_is_twenty_minus_monster_ac():
    """PORT MODEL: core.uhitm.known_hitum answers the port's "easy to
    hit" threshold, ``20 - AC`` (compared with ``roll <=``).

    C's counterpart is find_roll_to_hit (uhitm.c 364-427), whose base is
    ``1 + abon() + find_mac(mon) + u_level`` -- find_mac is the
    monster's AC with its worn armour subtracted (worn.c 716-736).  For
    the bare level-1 STR 12 / DEX 12 hero here abon() = 1 (weapon.c
    962-988) plus weapon_hit_bonus(NULL) = 0 (weapon.c 1601-1614), so
    C's tmp is 13 against the goblin and 8 against the ogre, i.e. its
    last hitting roll is 12 and 7 (hitum needs ``rnd(20) < tmp``, 781).
    """
    g = _typed(PM_GOBLIN)  # ac 10 (monsters.h 728)
    o = _typed(PM_OGRE)  # ac 5 (monsters.h 2053)
    assert known_hitum(g, make_hero()) == 10
    assert known_hitum(o, make_hero()) == 15


# ------------------------------------------------------------
# backstabbable
# ------------------------------------------------------------


def test_backstabbable():
    """PORT MODEL: the port answers "is this species stab-in-the-back
    material?" from the species row -- a small, ground-bound body.

    C's backstabbable (uhitm.c 919-931) is narrower and says nothing
    about size or flying: ``!amorphous && !is_whirly && !noncorporeal
    && mlet != S_BLOB && mlet != S_EYE && mlet != S_FUNGUS &&
    canseemon(mon) && (mon->mflee || helpless(mon))``.  So in C an
    ordinary goblin (not fleeing, not helpless) is NOT backstabbable,
    while a fleeing bat (M1_FLY is not on the list) or a fleeing ogre
    (MZ_LARGE is not either) is.  Its one caller is the rogue's bonus
    damage in hmon_hitmon_weapon_melee (960-965: ``dmg += rnd(u.ulevel)``).

    Note the fixture sets only ``mdata``: bat's M1_FLY / ogre's
    MZ_LARGE live on the PerMonst row (monsters.h 1274 / 2056), and
    ``Monster.is_flying`` (which ``_typed`` leaves False) is a
    different, per-instance bit.
    """
    assert backstabbable(_typed(PM_GOBLIN)) is True  # MZ_SMALL, no M1_FLY
    assert backstabbable(_typed(PM_BAT)) is False  # M1_FLY (1274)
    assert backstabbable(_typed(PM_OGRE)) is False  # MZ_LARGE (2056)
    # no species row at all -- the port's flat-stat monster (C always
    # has mons[] data)
    plain = Monster(id="p", name="p", pos=(0, 0), hp=1, max_hp=1, ac=0)
    assert backstabbable(plain) is False


# ------------------------------------------------------------
# hmonas
# ------------------------------------------------------------


def test_hmonas():
    """PORT MODEL: the port's ``hmonas(target, hero)`` is a predicate,
    "the hero is attacking *as* this species" (it compares the hero's
    polymorphed row with the target's).

    C's hmonas(mon) takes ONE argument: it is the polymorph half of
    do_attack (``if (Upolyd) hmonas(mtmp); else hitum(mtmp, ...)``,
    uhitm.c 565-568), it runs the hero's own monster attack loop
    (getmattk over gy.youmonst's six slots) and returns
    ``!DEADMONSTER(mon)`` -- "the return value isn't used, but make it
    match hitum()'s" (5858-5859).  Nothing in C compares two species.
    """
    hero = make_hero()  # conftest's mdata is PM_HUMAN: not a goblin
    g = _typed(PM_GOBLIN)
    assert hmonas(g, hero) is False
    hero.mdata = MONS[PM_GOBLIN]  # hero "as" a goblin now (C: Upolyd)
    assert hmonas(g, hero) is True  # same type -> True
    assert hmonas(_typed(PM_ZRUTY), hero) is False


# ------------------------------------------------------------
# uhitm (a single hero attack) -- producer, no mutation
# ------------------------------------------------------------


def test_uhitm_hit_produces_damage():
    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    # PORT MODEL threshold 20 - 10 = 10; the preset roll 5 hits (C's
    # tmp is 13 bare-handed, so roll 5 hits there too).
    # Damage: C's bare-hand base is rnd(!martial_bonus() ? 2 : 4)
    # (uhitm.c 847) -- 1d2 for this non-monk hero -- plus dbon() 0 at
    # STR 12 (weapon.c 1000-1003) and weapon_dam_bonus(NULL) 0 for an
    # unskilled bare hand (weapon.c 1696-1712).  The preset 2 is the
    # top of that die.
    ev = uhitm(w, g.id, SeqRng(5, 2))
    assert g.hp == 8 and w.hero.hp == 25  # producer mutates nothing
    de = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(de) == 1
    assert de[0].target == g.id and de[0].amount == 2
    assert de[0].damage_type == DamageType.MELEE and de[0].source == "player"
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit goblin for 2 damage."
        for e in ev
    )


def test_uhitm_miss():
    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    # PORT MODEL: roll 15 > threshold 10 -> miss (C: 15 < tmp 13 is
    # false as well).  A miss rolls no damage die: C only calls hmon()
    # for a hit (known_hitum 609-622), the alternative being missum()
    # -> "You miss the goblin." + wakeup (5197-5214).
    ev = uhitm(w, g.id, SeqRng(15))
    assert ev == [MessageEvent("🛡️ You miss.")]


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


def test_process_events_applies_uhitm_damage():
    """The intent/apply split is the PORT's architecture: C does the
    subtraction inside the producer (``mon->mhp -= hmd.dmg``,
    uhitm.c 1845) and follows it with the death handling
    (killed/xkilled, 1899-1910) and a ``wakeup(mon, TRUE)`` for a
    surviving victim (1926)."""
    w = make_world()
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    ev = uhitm(w, g.id, SeqRng(5, 2))
    out = process_events(w, ev, SeqRng())
    assert g.hp == 6
    assert any(isinstance(e, DamageEvent) and e.target == g.id for e in out)


# ------------------------------------------------------------
# the weapon path (the demo's melee-weapon subset)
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
    # PORT MODEL threshold 20 - 10 + 3 = 13; roll 5 hits (C: tmp 15).
    # Damage: the short sword's small-monster die is 1d6
    # (objects.h 244-246: sdam 6 / ldam 8, and the MZ_SMALL goblin is
    # not bigmonst, so dmgval picks sdam, weapon.c 215-356).  dbon() is
    # 0 at STR 12, but C would also add weapon_dam_bonus +1 at
    # P_SKILLED (weapon.c 1669-1671) in hmon_hitmon_dmg_recalc
    # (1484-1503), so the same d6 of 4 deals 5 in C; the port reports
    # the bare d6.
    ev = uhitm(w, g.id, SeqRng(5, 4))
    assert g.hp == 8 and w.hero.hp == 25  # producer mutates nothing
    de = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(de) == 1
    assert de[0].target == g.id and de[0].amount == 4
    assert de[0].damage_type == DamageType.MELEE and de[0].source == "player"
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "⚔️ You hit goblin for 4 damage with " "your short sword."
        for e in ev
    )


def test_uhitm_weapon_threshold_includes_the_bonus():
    # PORT MODEL: a roll of 13 hits WITH the +3 bonus (the bare-hand
    # base of 10 would miss it), and a roll of 14 still misses.  C's
    # tmp is 15 there, so C hits on a 14 as well: the port's armed
    # threshold is one below C's armed last roll (14), and its
    # bare-hand threshold (10) is two below C's bare-handed 12.
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    ev = uhitm(w, g.id, SeqRng(13, 2))
    assert any(isinstance(e, DamageEvent) and e.amount == 2 for e in ev)
    # ...and a roll of 14 still misses
    ev = uhitm(w, g.id, SeqRng(14))
    assert ev == [MessageEvent("🛡️ You miss.")]


def test_uhitm_weapon_miss():
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    # threshold 13 ; roll 20 -> miss (no damage roll is made).  A
    # natural 20 misses in C too: ``rnd(20) < tmp`` needs tmp > 20.
    ev = uhitm(w, g.id, SeqRng(20))
    assert ev == [MessageEvent("🛡️ You miss.")]


def test_uhitm_no_wielded_weapon_keeps_bare_hand_path():
    """A typed target + a hero without a wielded weapon stays on the
    bare-hand path (regression guard for the weapon wiring).

    That is C's shape too: the AT_WEAP/AT_CLAW branch adds ``hitval``
    only ``if (weapon)`` and then adds ``weapon_hit_bonus(weapon)``,
    which for a NULL weapon is the bare-handed skill bonus -- 0 when
    unskilled (uhitm.c 418-424, weapon.c 1601-1614).  So no weapon
    means no hitval and no weapon-skill hit bonus, and the hit message
    has no "with ..." clause (C's hmon_hitmon_msg_hit picks only the
    verb/`mon_nam`/`exclam`, 1650-1658).
    """
    w = make_world()  # plain hero, no weapon
    g = _typed(PM_GOBLIN)
    w.actors[g.id] = g
    # PORT MODEL threshold 20 - 10 = 10 ; roll 5 -> hit ; 1d2 -> 2
    ev = uhitm(w, g.id, SeqRng(5, 2))
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit goblin for 2 damage."
        for e in ev
    )
    assert all("with your" not in e.text for e in ev if isinstance(e, MessageEvent))


# ------------------------------------------------------------
# step() integration: the hero bumps a typed monster
# ------------------------------------------------------------


def test_step_hero_bumps_typed_monster_uses_uhitm():
    """One hero bump = the hero's uhitm attack, then the goblin's
    counter-attack.

    The counter direction is mhitu's, not uhitm's: mattacku builds
    ``tmp = AC_VALUE(u.uac) + 10 + mtmp->m_lev`` (mhitu.c 709-710; the
    port hero's flat AC is 5 and the goblin's level is 0, monsters.h
    728) and hits only on ``tmp > rnd(20 + i)`` (806/912), so a preset
    of 20 can never hit.  C runs that attack in the monster's own
    turn, out of a movement budget (``movement < NORMAL_SPEED`` skips
    it, mon.c 1256-1259); "the adjacent monster answers inside the
    same hero turn" is the port's turn model.
    """
    g = _typed(PM_GOBLIN)
    w = make_world(monsters=[g])
    # hero attack: roll 5 (hit, 1d2=2 -> goblin 8->6)
    # goblin counterattack (mhitu): roll 20 -> miss (no hero damage)
    # the trailing 0: the goblin's end-of-turn movement ration (the
    # speed-6 row's rounding die, Wave 63, allmain.c 235)
    ev = step(w, MoveCommand(1, 0), SeqRng(5, 2, 20, 0))
    assert w.hero.pos == (6, 4)  # bumping does not move the hero
    assert g.hp == 6
    assert w.hero.hp == 25
    assert any(isinstance(e, MessageEvent) and "You hit goblin" in e.text for e in ev)


def test_step_hero_bumps_flat_monster_keeps_simple_path():
    """The flat-stat fallback is pyhack-only -- C always attacks through
    attack_checks/mattacku/hitum, and every C monster has species data.
    The capitalised "Goblin" is this fixture's ``Monster.name``
    (conftest.make_monster), not a C naming rule: C's mon_nam() gives
    "the goblin"."""
    from conftest import make_monster

    g = make_monster(pos=(7, 4))  # no mdata
    w = make_world(monsters=[g])
    # simple path: hero d20=1 (hit), 1d2=2 ; goblin counter d20=20 (miss)
    ev = step(w, MoveCommand(1, 0), SeqRng(1, 2, 20))
    assert g.hp == 6
    assert w.hero.hp == 25
    assert any(
        isinstance(e, MessageEvent) and "You hit Goblin for 2 damage" in e.text
        for e in ev
    )
