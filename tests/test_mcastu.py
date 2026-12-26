"""Pins for core/mcastu.py -- the monster spellcasting port (Wave 198).

Ground truth: src/mcastu.c (the 26 functions), include/mcastu.h (the
spell table) and mhitu.c 926-931 (the AT_MAGC call site).

NOTE on the presets: ``conftest.SeqRng.rn2(n)`` is ``value % n``
(0-based), so a preset of 0 is C's ``rn2(n) == 0``.
"""

from __future__ import annotations

from core import mcastu
from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_KOBOLD_SHAMAN
from core.monst_defs import (
    AD_CLRC,
    AD_FIRE,
    AD_MAGM,
    AD_SPEL,
    AT_MAGC,
    S_ANT,
    S_SNAKE,
    Attack,
    G_GENOD,
)
from core.objects import ObjClass
from core.rnd import Rng
from core.types import Item, ObjectType
from conftest import equip
from core.objects_defs import Prop
from core.minion import monster_census
from core.rules import run_effects
from core.types import DamageType, Monster, you
from conftest import SeqRng, make_hero, make_monster, make_world


def _sight(w) -> None:
    """The fixture's sight (test_monmove._fill_sight shape): run the
    hero's vision and clear-terrain every square so ``can_see`` (the
    MCF_SIGHT gate) answers True."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _world(mon, hero_pos=(6, 4), mon_pos=(8, 4), sight=True):
    hero = make_hero(pos=hero_pos)
    m = make_monster(kind="goblin", pos=mon_pos, lev=1, **mon)
    w = make_world(hero=hero, monsters=[m])
    if sight:
        _sight(w)
    return w, m


def _drive(w, gen, rng):
    """Drive a mcastu generator through the driver; return (result, events)."""
    return run_effects(w, gen, rng)


# ------------------------------------------------------------
# The tables (include/mcastu.h)
# ------------------------------------------------------------


def test_mcast_data_levels_and_flags():
    assert len(mcastu.MCAST_DATA) == 20
    assert mcastu.MCAST_DATA[mcastu.MCAST_PSI_BOLT][0] == 0
    assert mcastu.MCAST_DATA[mcastu.MCAST_CURE_SELF] == (1, mcastu.MCF_INDIRECT)
    assert mcastu.MCAST_DATA[mcastu.MCAST_HASTE_SELF] == (2, mcastu.MCF_INDIRECT)
    assert mcastu.MCAST_DATA[mcastu.MCAST_DEATH_TOUCH][0] == 20
    assert mcastu.MCAST_DATA[mcastu.MCAST_GEYSER][0] == 13
    assert mcastu.MCAST_DATA[mcastu.MCAST_LIGHTNING][0] == 11
    assert mcastu.MCAST_DATA[mcastu.MCAST_INSECTS] == (
        8,
        mcastu.MCF_HOSTILE | mcastu.MCF_INDIRECT | mcastu.MCF_SIGHT,
    )
    assert mcastu.MCAST_DATA[mcastu.MCAST_AGGRAVATION][0] == 13


def test_the_caster_lists_are_ascending_and_complete():
    cleric = [mcastu.MCAST_DATA[s][0] for s in mcastu.MON_CLERIC_SPELLS]
    wizard = [mcastu.MCAST_DATA[s][0] for s in mcastu.MON_WIZARD_SPELLS]
    assert cleric == sorted(cleric)
    assert wizard == sorted(wizard)
    assert len(mcastu.MON_CLERIC_SPELLS) == 10
    assert len(mcastu.MON_WIZARD_SPELLS) == 12
    assert mcastu.MON_CLERIC_SPELLS[0] == mcastu.MCAST_OPEN_WOUNDS
    assert mcastu.MON_WIZARD_SPELLS[0] == mcastu.MCAST_PSI_BOLT
    assert mcastu.MON_WIZARD_SPELLS[-1] == mcastu.MCAST_DEATH_TOUCH


def test_is_undirected_spell_is_the_indirect_flag():
    for s in (
        mcastu.MCAST_CURE_SELF,
        mcastu.MCAST_HASTE_SELF,
        mcastu.MCAST_DISAPPEAR,
        mcastu.MCAST_INSECTS,
        mcastu.MCAST_AGGRAVATION,
        mcastu.MCAST_SUMMON_MONS,
        mcastu.MCAST_CLONE_WIZ,
    ):
        assert mcastu.is_undirected_spell(s) is True, s
    for s in (
        mcastu.MCAST_PSI_BOLT,
        mcastu.MCAST_OPEN_WOUNDS,
        mcastu.MCAST_DEATH_TOUCH,
        mcastu.MCAST_FIRE_PILLAR,
    ):
        assert mcastu.is_undirected_spell(s) is False, s


# ------------------------------------------------------------
# spell_would_be_useless (mcastu.c 908-985)
# ------------------------------------------------------------


def test_the_hostile_gate_refuses_a_peaceful_caster():
    w, mon = _world(dict(m_lev=10, mpeaceful=True))
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_PSI_BOLT, SeqRng())


def test_the_hidden_sight_gate_needs_the_heros_view():
    # no vision set up: can_see is False -> every MCF_SIGHT spell is
    # useless (C's couldsee(mx, my) of the caster's square)
    w, mon = _world(dict(m_lev=10), sight=False)
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_PSI_BOLT, SeqRng())
    w2, mon2 = _world(dict(m_lev=10), sight=True)
    assert not mcastu.spell_would_be_useless(w2, mon2, mcastu.MCAST_PSI_BOLT, SeqRng())


def test_the_geyser_rn2_5_draw():
    w, mon = _world(dict(m_lev=10))
    # rn2(5) == 0 -> the geyser is useless; nonzero -> it is not
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_GEYSER, SeqRng(0))
    assert not mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_GEYSER, SeqRng(4))


def test_cure_self_is_useless_at_full_hp():
    w, mon = _world(dict(m_lev=10))
    mon.hp = mon.max_hp
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_CURE_SELF, SeqRng())
    mon.hp = mon.max_hp - 1
    assert not mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_CURE_SELF, SeqRng())


def test_blind_you_is_useless_when_the_hero_is_already_blind():
    w, mon = _world(dict(m_lev=10))
    assert not mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_BLIND_YOU, SeqRng())
    w.hero.blind = 5
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_BLIND_YOU, SeqRng())


def test_the_death_touch_antimagic_draw():
    # Antimagic: rn2(2) == 0 -> useless, nonzero -> not
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.ANTIMAGIC)
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_DEATH_TOUCH, SeqRng(0))
    assert not mcastu.spell_would_be_useless(
        w, mon, mcastu.MCAST_DEATH_TOUCH, SeqRng(1)
    )


def test_clone_wiz_is_always_useless_in_the_port():
    # no iswiz field / no Wizard of Yendor: C's non-wizard answer
    w, mon = _world(dict(m_lev=10))
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_CLONE_WIZ, SeqRng())


# ------------------------------------------------------------
# choose_monster_spell (mcastu.c 88-123)
# ------------------------------------------------------------


def test_choose_monster_spell_wizard_walk():
    w, mon = _world(dict(m_lev=10))
    # rn2(10) == 9 -> the highest wizard spell whose level fits: the
    # DESTRY_ARMR at level 8 (DEATH_TOUCH 20 / CLONE_WIZ 18 /
    # SUMMON_MONS 15 / AGGRAVATION 13 / CURSE_ITEMS 10 are too high)
    got = mcastu.choose_monster_spell(w, mon, AD_SPEL, SeqRng(9))
    assert got == mcastu.MCAST_DESTRY_ARMR


def test_choose_monster_spell_cleric_walk():
    w, mon = _world(dict(m_lev=10))
    # cleric list top is GEYSER (13): rn2(10) == 7 -> the highest
    # cleric spell <= 7 is the BLIND_YOU (6)
    got = mcastu.choose_monster_spell(w, mon, AD_CLRC, SeqRng(7))
    assert got == mcastu.MCAST_BLIND_YOU


def test_choose_monster_spell_unknown_adtyp_is_psi_bolt():
    w, mon = _world(dict(m_lev=10))
    # no list -> the 104-105 fallback; NO draw is spent
    rng = SeqRng()
    assert mcastu.choose_monster_spell(w, mon, AD_FIRE, rng) == (mcastu.MCAST_PSI_BOLT)


def test_choose_monster_spell_level_retry_draws():
    w, mon = _world(dict(m_lev=30))
    # rn2(30)=25 > maxlev(20): rn2(20)=1 (nonzero) -> rn2(20)=18 ->
    # the walk then picks SUMMON_MONS (15) -- CLONE_WIZ (18) is useless
    got = mcastu.choose_monster_spell(w, mon, AD_SPEL, SeqRng(25, 1, 18))
    assert got == mcastu.MCAST_SUMMON_MONS


def test_choose_monster_spell_retry_short_circuit():
    w, mon = _world(dict(m_lev=30))
    # rn2(30)=25 > 20, then rn2(20)=0 -> NO second draw -> spellval stays 25
    got = mcastu.choose_monster_spell(w, mon, AD_SPEL, SeqRng(25, 0))
    # the highest wizard spell <= 25 that is not useless: DEATH_TOUCH is
    # 20 and not useless here (no Antimagic, no hallucination)
    assert got == mcastu.MCAST_DEATH_TOUCH


def test_choose_monster_spell_falls_back_to_the_first_spell():
    w, mon = _world(dict(m_lev=1, mpeaceful=True))
    # rn2(1) = 0: PSI_BOLT (0) is HOSTILE and the caster is peaceful,
    # so the whole list is useless -> the list's first entry (C 121-122)
    got = mcastu.choose_monster_spell(w, mon, AD_CLRC, SeqRng(0))
    assert got == mcastu.MON_CLERIC_SPELLS[0]


# ------------------------------------------------------------
# castmu -- the entry point
# ------------------------------------------------------------


def test_castmu_without_m_lev_curses():
    w, mon = _world(dict(m_lev=0))
    rng = SeqRng()
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_SPEL, 0, 0), True, True, rng), rng
    )
    assert result == 0  # M_ATTK_MISS
    assert any(isinstance(e, MessageEvent) for e in events)


def test_castmu_cancelled_monster_curses_and_misses():
    w, mon = _world(dict(m_lev=10))
    mon.mcan = True
    rng = SeqRng()
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 0
    assert any(
        "points at you, then curses" in e.text
        for e in events
        if isinstance(e, MessageEvent)
    )


def test_cursetxt_unseen_caster_mumbles_a_curse():
    """cursetxt 81-84: an unseen caster's curse is only heard; the
    rn2(4) is not spent while world.turn % 4 == 0 (C's short-circuit)."""
    w, mon = _world(dict(m_lev=10), sight=False)
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert [e.text for e in events] == ["You hear a mumbled curse."]


def test_cursetxt_invisible_hero_reads_the_general_direction():
    """mcastu.c 70-74: an INVISIBLE hero (core.props.hero_invis) that
    the caster cannot perceive (no M1_SEE_INVIS) and that stands where
    the caster does NOT think he is (the mux/muy memory, Wave 233)
    reads "and curses in your general direction".  With the memory ON
    the hero's square the caster still points "at you" (C's
    ``(mtmp->mux != u.ux || mtmp->muy != u.uy)`` term)."""
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.INVIS)
    mon.mux, mon.muy = w.hero.pos
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points at you, then curses.")
    # the caster's memory is one square off the hero
    mon.mux, mon.muy = (w.hero.pos[0] + 1, w.hero.pos[1])
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points and curses in your general direction.")
    # ... and a hero that is NOT invisible is aimed at as usual
    you(w.hero).intrinsics.discard(Prop.INVIS)
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points at you, then curses.")


def test_cursetxt_displaced_hero_reads_the_displaced_image():
    """mcastu.c 75-76: a DISPLACED hero (core.props.hero_displaced)
    whose mux/muy memory is NOT the hero's square reads "and curses
    at your displaced image".  With the memory ON the hero's square
    the caster still points "at you" (C's ``!=`` pair)."""
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.DISPLACED)
    mon.mux, mon.muy = w.hero.pos
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points at you, then curses.")
    # the caster's memory is one square off the hero
    mon.mux, mon.muy = (w.hero.pos[0] + 1, w.hero.pos[1])
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points and curses at your displaced image.")
    # ... and a hero that is NOT displaced is aimed at as usual
    you(w.hero).intrinsics.discard(Prop.DISPLACED)
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points at you, then curses.")


def test_cursetxt_disguised_hero_reads_the_general_direction():
    """mcastu.c 72-73: the hero-disguise disjunct of cursetxt (Wave
    287): ``is_obj_mappear(&gy.youmonst, STRANGE_OBJECT) ||
    u.uundetected`` reads "and curses in your general direction"
    REGARDLESS of the mux/muy memory -- unlike the Invis arm (70-71)
    the disguise arm has no memory test, so a hero whose memory IS on
    his square still misdirects.  Both disjuncts: the hiding hero
    (``You.uundetected``) and the strange-object disguise
    (``Monster.m_ap_type`` / ``mappearance``)."""
    from core.monst_defs import MapAppearance
    from core.objects_enum import ObjType

    w, mon = _world(dict(m_lev=10))
    mon.mux, mon.muy = w.hero.pos  # the memory IS the hero's square
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points at you, then curses.")
    # hiding (u.uundetected): the memory position no longer matters
    you(w.hero).uundetected = True
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points and curses in your general direction.")
    you(w.hero).uundetected = False
    # the strange-object disguise (M_AP_OBJECT / STRANGE_OBJECT)
    w.hero.m_ap_type = int(MapAppearance.M_AP_OBJECT)
    w.hero.mappearance = int(ObjType.STRANGE_OBJECT)
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points and curses in your general direction.")
    # a gold-piece disguise is not the STRANGE_OBJECT arm
    w.hero.mappearance = int(ObjType.GOLD_PIECE)
    events = mcastu.cursetxt(w, mon, False, SeqRng())
    assert events[0].text.endswith("points at you, then curses.")


def test_castmu_displaced_hero_off_the_memory_spell_at_the_displaced_image():
    """mcastu.c 223-224: the "casts a spell" suffix for a displaced
    hero whose mux/muy memory is NOT the hero's square is " at your
    displaced image" (the else arm is " at you")."""
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.DISPLACED)
    mon.mux, mon.muy = (w.hero.pos[0] + 1, w.hero.pos[1])
    # rn2(100) = 30 (no fumble), then 6d6 for the damage
    rng = SeqRng(30, 1, 1, 1, 1, 1, 1)
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 1
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert any(t.endswith("casts a spell at your displaced image!") for t in texts), texts


def test_castmu_invisible_hero_off_the_memory_spell_near_you():
    """mcastu.c 220-222: the "casts a spell" suffix for an invisible
    hero the caster cannot perceive whose mux/muy memory is NOT the
    hero's square is " at a spot near you" (the Displaced arm reads
    " at your displaced image", Wave 286; the else arm is " at you")."""
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.INVIS)
    mon.mux, mon.muy = (w.hero.pos[0] + 1, w.hero.pos[1])
    # rn2(100) = 30 (no fumble), then 6d6 for the damage
    rng = SeqRng(30, 1, 1, 1, 1, 1, 1)
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 1
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert any(t.endswith("casts a spell at a spot near you!") for t in texts), texts


def test_castmu_cooldown_is_set_for_a_spell_attack():
    w, mon = _world(dict(m_lev=10))
    rng = SeqRng(9, 50, 1, 1, 1, 1, 1, 1)
    # AD_SPEL with m_lev=10: choose -> DESTRY_ARMR (rn2(10)=9),
    # fumble roll rn2(100)=50 (no fumble), d((10//2)+1, 6) = 6d6 dice
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_SPEL, 0, 0), True, True, rng), rng
    )
    assert result == 1
    # C 185: mspec_used = (m_lev < 8) ? (10 - m_lev) : 2
    assert mon.mspec_used == 2


def test_castmu_fumble_roll_misses():
    w, mon = _world(dict(m_lev=10))
    # AD_FIRE skips the choose block; rn2(10*10)=5 < 20 -> the fumble
    rng = SeqRng(5)
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 0
    assert any("air crackles" in e.text for e in events if isinstance(e, MessageEvent))


def test_castmu_fire_arm_deals_fire_damage():
    w, mon = _world(dict(m_lev=10))
    # rn2(100)=50 (no fumble), d(6, 6) = six 1s -> 6 damage
    rng = SeqRng(50, 1, 1, 1, 1, 1, 1)
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 1  # M_ATTK_HIT
    assert any(
        "enveloped in flames" in e.text for e in events if isinstance(e, MessageEvent)
    )
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].damage_type is DamageType.FIRE
    assert dmg[0].amount == 6


def test_castmu_fire_arm_resisted_by_a_fire_resistant_hero():
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.FIRE_RES)
    rng = SeqRng(50, 1, 1, 1, 1, 1, 1)
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 1
    assert not [e for e in events if isinstance(e, DamageEvent)]
    # the seen-resistance intent is applied by the driver (monstseesu)
    assert mon.seen_resistance & mcastu.M_SEEN_FIRE


def test_castmu_directed_spell_at_thin_air_when_not_found():
    w, mon = _world(dict(m_lev=10))
    # thinks_it_foundyou=True but foundyou=False -> a DIRECTED spell
    # (DESTRY_ARMR, rn2(10)=9) fails with the "at thin air" line
    rng = SeqRng(9)
    result, events = _drive(
        w,
        mcastu.castmu(w, mon, Attack(AT_MAGC, AD_SPEL, 0, 0), True, False, rng),
        rng,
    )
    assert result == 0
    assert any("thin air" in e.text for e in events if isinstance(e, MessageEvent))


# ------------------------------------------------------------
# mcast_spell + the per-spell bodies
# ------------------------------------------------------------


def _cast(w, mon, spellnum, dmg, rng):
    return _drive(w, mcastu.mcast_spell(w, mon, dmg, spellnum, rng), rng)


def test_mcast_spell_psi_bolt_damage():
    w, mon = _world(dict(m_lev=10))
    result, events = _cast(w, mon, mcastu.MCAST_PSI_BOLT, 12, SeqRng())
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 12


def test_mcast_spell_psi_bolt_antimagic_halves():
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.ANTIMAGIC)
    result, events = _cast(w, mon, mcastu.MCAST_PSI_BOLT, 12, SeqRng())
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 6  # (12 + 1) // 2


def test_mcast_spell_open_wounds_damage():
    w, mon = _world(dict(m_lev=10))
    result, events = _cast(w, mon, mcastu.MCAST_OPEN_WOUNDS, 15, SeqRng())
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 15


def test_mcast_spell_geyser_draws_8d6():
    w, mon = _world(dict(m_lev=10))
    rng = SeqRng(1, 1, 1, 1, 1, 1, 1, 1)
    result, events = _cast(w, mon, mcastu.MCAST_GEYSER, 10, rng)
    assert any("geyser" in e.text for e in events if isinstance(e, MessageEvent))
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 8


# ------------------------------------------------------------
# nasty / pick_nasty (wizard.c 537-711) + the SUMMON_MONS arm
# (mcastu.c 420-447)
# ------------------------------------------------------------


def _nasty_world(summoner=True, hero_ulevel=1):
    """A shaman caster (or no caster) on a fresh 12x8 floor map."""
    hero = make_hero(pos=(6, 4), ulevel=hero_ulevel)
    monsters = []
    mon = None
    if summoner:
        mon = Monster(
            id="shaman_0",
            name="Kobold shaman",
            pos=(8, 4),
            hp=20,
            max_hp=20,
            ac=10,
            lev=1,
            mdata=MONS[PM_KOBOLD_SHAMAN],
            m_lev=6,
        )
        monsters.append(mon)
    w = make_world(hero=hero, monsters=monsters)
    _sight(w)
    return w, mon


def test_mcast_spell_confuse_you_sets_the_confusion():
    w, mon = _world(dict(m_lev=10))
    result, events = _cast(w, mon, mcastu.MCAST_CONFUSE_YOU, 10, SeqRng())
    assert w.hero.confused > 0
    assert any("confused" in e.text for e in events if isinstance(e, MessageEvent))


def test_mcast_spell_stun_you_sets_the_stun():
    w, mon = _world(dict(m_lev=10))
    # the stun dice: d(4, 4) since the hero's DEX is 12 -> four rolls
    rng = SeqRng(1, 1, 1, 1)
    result, events = _cast(w, mon, mcastu.MCAST_STUN_YOU, 10, rng)
    assert w.hero.stunned > 0


def test_mcast_spell_blind_you_blinds_the_hero():
    w, mon = _world(dict(m_lev=10))
    result, events = _cast(w, mon, mcastu.MCAST_BLIND_YOU, 10, SeqRng())
    assert w.hero.blind == 200


def test_mcast_spell_cure_self_heals_and_zeroes_the_dmg():
    w, mon = _world(dict(m_lev=10))
    mon.hp = mon.max_hp - 10
    rng = SeqRng(3, 3, 3)  # d(3, 6) = 9
    result, events = _cast(w, mon, mcastu.MCAST_CURE_SELF, 7, rng)
    assert mon.hp == mon.max_hp - 10 + 9
    assert not [e for e in events if isinstance(e, DamageEvent)]


def test_mcast_spell_blind_you_noop_when_already_blind():
    w, mon = _world(dict(m_lev=10))
    w.hero.blind = 5
    result, events = _cast(w, mon, mcastu.MCAST_BLIND_YOU, 10, SeqRng())
    assert w.hero.blind == 5


# ------------------------------------------------------------
# buzzmu (mcastu.c 988-1012) + the mhitu AT_MAGC wiring
# ------------------------------------------------------------


def test_buzzmu_rejects_a_non_beam_adtyp():
    w, mon = _world(dict(m_lev=10))
    rng = SeqRng()
    result, events = _drive(
        w, mcastu.buzzmu(w, mon, Attack(AT_MAGC, AD_SPEL, 6, 6), rng), rng
    )
    assert result == 0


def test_the_mhitu_at_magc_arm_casts_a_spell():
    """mhitu.c 926-931: an adjacent AT_MAGC monster calls castmu."""
    mon = Monster(
        id="shaman_0",
        name="Kobold shaman",
        pos=(7, 4),
        hp=20,
        max_hp=20,
        ac=10,
        lev=1,
        mdata=MONS[PM_KOBOLD_SHAMAN],
        m_lev=6,
    )
    w = make_world(hero=make_hero(pos=(6, 4)), monsters=[mon])
    _sight(w)
    # rn2(6)=5 -> DISAPPEAR (4); rn2(60)=30 (no fumble); d(4, 6)
    rng = SeqRng(5, 30, 1, 1, 1, 1)
    from core.mhitu import mattacku

    result, events = run_effects(w, mattacku(w, mon.id, rng), rng)
    assert any("casts a spell" in e.text for e in events if isinstance(e, MessageEvent))


# ------------------------------------------------------------
# mcast_insects (mcastu.c 644-726)
# ------------------------------------------------------------


def _insect_world(sighted=True):
    """A typed caster (a shaman) on a fresh 12x8 floor map."""
    mon = Monster(
        id="shaman_0",
        name="Kobold shaman",
        pos=(8, 4),
        hp=20,
        max_hp=20,
        ac=10,
        lev=1,
        mdata=MONS[PM_KOBOLD_SHAMAN],
        m_lev=6,
    )
    w = make_world(hero=make_hero(pos=(6, 4)), monsters=[mon])
    if sighted:
        _sight(w)
    return w, mon


def _genocide_class(w, cls) -> None:
    """Genocide every species of a monster class (the mvitals GENOD bit
    ``mkclass`` honours)."""
    for ptr in MONS:
        if ptr is not None and ptr.mlet == cls:
            w.mon_state.mvitals[ptr.pmidx].mvflags |= G_GENOD


def _new_actors(w, before):
    return [m for k, m in w.actors.items() if k not in before]


def test_mcast_insects_summons_ants_and_says_so():
    # C 661-671: quan + 1 iterations (quan = rnd(m_lev / 2), floored at
    # 3), each one an enexto square + mkclass(let) + makemon(ANGRY |
    # NOMSG); the new monsters are woken, made hostile and un-tamed.
    w, mon = _insect_world()
    before = set(w.actors)
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects"))
    summoned = _new_actors(w, before)
    assert summoned, "the insect spell should create ants"
    assert all(m.mdata is not None and m.mdata.mlet == S_ANT for m in summoned)
    assert len(summoned) <= 4  # i <= quan, quan == 3 for m_lev 6
    assert all(not m.mpeaceful and m.sleeping == 0 and m.mtame == 0 for m in summoned)
    assert [e.text for e in events] == ["the Kobold shaman summons insects!"]


def test_mcast_insects_displaced_hero_reads_the_displaced_image():
    """mcastu.c 716-717: a DISPLACED hero (core.props.hero_displaced)
    whose mux/muy memory is NOT the hero's square reads "summons
    <what> around your displaced image!" (the Invis arm reads
    "around a spot near you"; the else arm is the plain line)."""
    w, mon = _insect_world()
    you(w.hero).intrinsics.add(Prop.DISPLACED)
    mon.mux, mon.muy = (w.hero.pos[0] + 1, w.hero.pos[1])
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects-disp-0"))
    assert [e.text for e in events] == [
        "the Kobold shaman summons insects around your displaced image!"
    ]


def test_mcast_insects_quan_is_floored_at_three():
    # C 658-660: quan is 1 for a caster below level 2, else rnd(m_lev/2),
    # and the floor pushes it to 3.  The loop walks i = 0..quan (four
    # attempts); this seeded stream lands three ants.  Without the floor
    # quan stays 1: two attempts, at most two ants.
    w, mon = _insect_world()
    mon.m_lev = 1
    before = set(w.actors)
    mcastu._mcast_insects(w, mon, Rng(b"mcast-insects"))
    assert len(_new_actors(w, before)) == 3


def test_mcast_insects_falls_back_to_snakes_when_the_ants_are_gone():
    # C 649-651: mkclass(S_ANT) failing makes let S_SNAKE, and the
    # message ladder then says "transforms a clump of sticks into
    # snakes!" (the 711-712 arm).
    w, mon = _insect_world()
    _genocide_class(w, S_ANT)
    before = set(w.actors)
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects-snake"))
    summoned = _new_actors(w, before)
    assert all(m.mdata is not None and m.mdata.mlet == S_SNAKE for m in summoned)
    assert [e.text for e in events] == [
        "the Kobold shaman transforms a clump of sticks into snakes!"
    ]


def test_mcast_insects_with_nothing_left_casts_at_a_clump_of_sticks():
    # C 708-710: the caster is seen but every mkclass(let) fails.
    w, mon = _insect_world()
    _genocide_class(w, S_ANT)
    _genocide_class(w, S_SNAKE)
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects-none"))
    assert [e.text for e in events] == [
        "the Kobold shaman casts at a clump of sticks, but nothing happens."
    ]


def test_mcast_insects_an_unseen_caster_is_only_heard():
    # C 681-685: !seecaster and the spotted census did not grow ->
    # You_hear("someone summoning %s.", what).
    w, mon = _insect_world(sighted=False)
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects"))
    assert [e.text for e in events] == ["You hear someone summoning insects."]


def test_mcast_insects_an_unaware_hero_dreams_the_summoning():
    # C 682 + pline.c 446-447: Unaware turns the heard line into the
    # dream form.
    w, mon = _insect_world(sighted=False)
    w.hero.sleeping = 5
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects"))
    assert [e.text for e in events] == [
        "You dream that you hear someone summoning insects."
    ]


def _hide_caster(w, mon) -> None:
    """The caster's square is unseen while every other square stays in
    view (the seeded sight, with one square cleared)."""
    w.vision.could_see[mon.pos[1]][mon.pos[0]] = 0


def test_mcast_insects_a_hidden_caster_reports_the_seen_ants():
    # C 686-700: !seecaster but the spotted census grew -> the "someone
    # summoning something, and <arg> appears." line (Deaf: "X appears.").
    w, mon = _insect_world()
    _hide_caster(w, mon)
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects"))
    assert [e.text for e in events] == [
        "You hear someone summoning something, and insects appear."
    ]


def test_mcast_insects_a_deaf_hero_gets_the_bare_appear_line():
    # C 698-700: the Deaf caster branch is pline("%s %s.", upstart(arg),
    # vtense(arg, "appear")) -- no You_hear prefix.
    w, mon = _insect_world()
    _hide_caster(w, mon)
    you(w.hero).intrinsics.add(Prop.DEAF)
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects"))
    assert [e.text for e in events] == ["Insects appear."]


def test_mcast_insects_an_enexto_failure_ends_the_spell_silently():
    # C 662-663: !enexto(...) returns at once -- no swarm, no message.
    from core.types import Tile, TerrainType

    w, mon = _insect_world()
    # every square but the hero's is stone: no good position exists
    for y, row in enumerate(w.map.tiles):
        for x in range(len(row)):
            if (x, y) != w.hero.pos:
                row[x] = Tile(typ=TerrainType.STONE)
    before = set(w.actors)
    events = mcastu._mcast_insects(w, mon, Rng(b"mcast-insects"))
    assert events == []
    assert _new_actors(w, before) == []


# ------------------------------------------------------------
# aggravate (wizard.c 493-511) + the AGGRAVATION arm (mcastu.c 826-830)
# ------------------------------------------------------------


def test_mcast_spell_aggravation_wakes_the_level():
    from core.makemon import STRAT_APPEARMSG, STRAT_WAITFORU

    w, mon = _world(dict(m_lev=10))
    sleeper = make_monster(kind="orc", pos=(9, 4), id="orc_0", sleeping=5)
    waiter = make_monster(kind="orc", pos=(10, 4), id="orc_1")
    waiter.mstrategy = STRAT_WAITFORU | STRAT_APPEARMSG
    stuck = make_monster(kind="orc", pos=(9, 5), id="orc_2", stuck=3)
    w.actors[sleeper.id] = sleeper
    w.actors[waiter.id] = waiter
    w.actors[stuck.id] = stuck
    # the only rn2(5) draw is the stuck monster's wake-up roll
    result, events = _cast(w, mon, mcastu.MCAST_AGGRAVATION, 0, SeqRng(0))
    assert [e.text for e in events] == [
        "You feel that monsters are aware of your presence."
    ]
    assert sleeper.sleeping == 0
    assert waiter.mstrategy & (STRAT_WAITFORU | STRAT_APPEARMSG) == 0
    assert stuck.stuck == 0  # rn2(5) == 0 -> the freeze is shaken off


def test_aggravate_keeps_a_monster_that_cannot_shake_it_off():
    w, mon = _world(dict(m_lev=10))
    stuck = make_monster(kind="orc", pos=(9, 5), id="orc_2", stuck=3)
    w.actors[stuck.id] = stuck
    mcastu.aggravate(w, SeqRng(1))
    assert stuck.stuck == 3


def test_aggravate_leaves_monsters_on_other_levels_alone():
    w, mon = _world(dict(m_lev=10))
    far = make_monster(kind="orc", pos=(9, 5), id="orc_3", sleeping=5, lev=2)
    w.actors[far.id] = far
    mcastu.aggravate(w, SeqRng(0))
    assert far.sleeping == 5


# ------------------------------------------------------------
# rndcurse (sit.c 567-638) + the CURSE_ITEMS arm (mcastu.c 831-835)
# ------------------------------------------------------------


def _pack(id, name, **kw):
    """A pack item of the weapon class (the Coin class is the one
    rndcurse skips)."""
    return Item(
        id=id,
        otype=ObjectType.WEAPON,
        name=name,
        oclass=int(ObjClass.WEAPON),
        **kw,
    )


def _gold_item(id="gold_0"):
    return Item(
        id=id,
        otype=ObjectType.COIN,
        name="gold piece",
        oclass=int(ObjClass.COIN),
        quan=100,
    )


class _RecordingRng:
    """Answers the queued 0-based draws and records each randint's
    bounds (the test_steed._Rng shape)."""

    def __init__(self, *answers):
        self.calls = []
        self._answers = list(answers)

    def randint(self, a, b):
        self.calls.append((a, b))
        v = self._answers.pop(0) if self._answers else a
        return max(a, min(v, b))


def test_mcast_spell_curse_items_speaks_then_curses_an_item():
    w, mon = _world(dict(m_lev=10))
    sword = _pack("sword_0", "sword")
    equip(w, w.hero, sword)
    # cnt = rnd(6): preset 0 -> 1; onum = rnd(1): preset 0 -> 1
    result, events = _cast(w, mon, mcastu.MCAST_CURSE_ITEMS, 10, SeqRng(0, 0))
    assert [e.text for e in events] == [
        "You feel as if you need some help.",
        "You feel a malignant aura surround you.",
    ]
    assert sword.cursed and not sword.blessed


def test_rndcurse_unblesses_a_blessed_pick_instead_of_cursing_it():
    w, mon = _world(dict(m_lev=10))
    dagger = _pack("dagger_0", "dagger", blessed=True)
    equip(w, w.hero, dagger)
    mcastu.rndcurse(w, SeqRng(0, 0))
    assert not dagger.blessed and not dagger.cursed


def test_rndcurse_skips_a_cursed_pick():
    w, mon = _world(dict(m_lev=10))
    a = _pack("a_0", "dagger", cursed=True)
    b = _pack("b_0", "sword")
    equip(w, w.hero, a)
    equip(w, w.hero, b)
    # cnt = rnd(6) -> 1; onum = rnd(2) -> 1 -> the already-cursed dagger
    mcastu.rndcurse(w, SeqRng(0, 0))
    assert b.cursed is False


def test_rndcurse_counts_gold_out_of_the_nobj_tally():
    w, mon = _world(dict(m_lev=10))
    gold = _gold_item()
    dagger = _pack("dagger_0", "dagger")
    equip(w, w.hero, gold)
    equip(w, w.hero, dagger)
    # nobj is 1 (the coin is skipped): rnd(1) has the (0, 0) bounds
    rng = _RecordingRng(0, 0)
    mcastu.rndcurse(w, rng)
    assert rng.calls == [(0, 5), (0, 0)]  # rnd(6), then rnd(1)
    assert dagger.cursed


def test_rndcurse_halves_the_cnt_roll_under_antimagic_and_half_spell_damage():
    w, mon = _world(dict(m_lev=10))
    dagger = _pack("dagger_0", "dagger")
    equip(w, w.hero, dagger)
    you(w.hero).intrinsics.add(Prop.ANTIMAGIC)
    rng = _RecordingRng(0, 0)
    mcastu.rndcurse(w, rng)
    # 6 / (1 + 0 + 1) == 3 -> the rnd(3) bounds
    assert rng.calls[0] == (0, 2)
    you(w.hero).intrinsics.add(Prop.HALF_SPDAM)
    rng = _RecordingRng(0, 0)
    mcastu.rndcurse(w, rng)
    # 6 / (1 + 1 + 1) == 2 -> the rnd(2) bounds
    assert rng.calls[0] == (0, 1)


def test_rndcurse_curses_the_steeds_saddle_and_says_it_glows():
    from core.objects_defs import W_SADDLE

    pony = make_monster(kind="pony", pos=(6, 4), id="pony_0", hp=20, max_hp=20, ac=5)
    saddle = Item(
        id="saddle_0",
        otype=ObjectType.TOOL,
        name="saddle",
        owornmask=W_SADDLE,
        blessed=True,
    )
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony], items=[saddle])
    pony.inventory.append(saddle)
    # empty pack: no onum draw; cnt = rnd(6) -> 1; then rn2(4) -> 0
    events = mcastu.rndcurse(w, SeqRng(0, 0))
    assert not saddle.blessed and not saddle.cursed  # unblessed, not cursed
    assert [e.text for e in events][-1] == "The saddle glows."
    assert saddle.bknown is True


def test_rndcurse_a_blind_hero_is_not_told_the_saddle_glows():
    from core.objects_defs import W_SADDLE

    pony = make_monster(kind="pony", pos=(6, 4), id="pony_0", hp=20, max_hp=20, ac=5)
    saddle = Item(
        id="saddle_0", otype=ObjectType.TOOL, name="saddle", owornmask=W_SADDLE
    )
    hero = make_hero(pos=(6, 4), usteed=pony.id, blind=5)
    w = make_world(hero=hero, monsters=[pony], items=[saddle])
    pony.inventory.append(saddle)
    events = mcastu.rndcurse(w, SeqRng(0, 0))
    assert saddle.cursed
    assert [e.text for e in events] == ["You feel a malignant aura surround you."]
    assert saddle.bknown is False


def test_rndcurse_leaves_an_already_cursed_saddle_alone():
    from core.objects_defs import W_SADDLE

    pony = make_monster(kind="pony", pos=(6, 4), id="pony_0", hp=20, max_hp=20, ac=5)
    saddle = Item(
        id="saddle_0",
        otype=ObjectType.TOOL,
        name="saddle",
        owornmask=W_SADDLE,
        cursed=True,
    )
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony], items=[saddle])
    pony.inventory.append(saddle)
    events = mcastu.rndcurse(w, SeqRng(0, 0))
    assert [e.text for e in events] == ["You feel a malignant aura surround you."]


# ------------------------------------------------------------
# nasty / pick_nasty (wizard.c 537-711) + the SUMMON_MONS arm
# (mcastu.c 420-447)
# ------------------------------------------------------------


def test_the_nasties_table_is_the_44_c_entries():
    """wizard.c 31-50: 20 neutral, 14 chaotic, 10 lawful entries, in
    C's order, resolved through PM_NAMES by neutral name."""
    from core.monst import PM_NAMES

    assert len(mcastu.NASTIES) == 44
    assert len(set(mcastu.NASTIES)) == 44
    assert mcastu.NASTIES[0] == PM_NAMES.index("cockatrice")
    assert mcastu.NASTIES[19] == PM_NAMES.index("genetic engineer")
    assert mcastu.NASTIES[20] == PM_NAMES.index("black dragon")
    assert mcastu.NASTIES[33] == PM_NAMES.index("gremlin")
    assert mcastu.NASTIES[34] == PM_NAMES.index("silver dragon")
    assert mcastu.NASTIES[-1] == PM_NAMES.index("barbed devil")
    # the capitalised neutral names (HANDOFF: copy character-for-character)
    assert mcastu.NASTIES[28] == PM_NAMES.index("Olog-hai")
    assert mcastu.NASTIES[40] == PM_NAMES.index("Aleax")
    # every entry is a real PM_ row
    for idx in mcastu.NASTIES:
        assert MONS[idx] is not None


def _genocide(w, pmidx):
    w.mon_state.mvitals[pmidx].mvflags |= G_GENOD


def _pick_preset(w, pmidx, difcap=0):
    """A SeqRng that makes pick_nasty's first ROLL_FROM answer pmidx."""
    return mcastu.pick_nasty(w, difcap, SeqRng(mcastu.NASTIES.index(pmidx)))


def test_pick_nasty_answers_the_roll():
    w, mon = _nasty_world()
    assert _pick_preset(w, mcastu.NASTIES[0]) == mcastu.NASTIES[0]
    assert _pick_preset(w, mcastu.NASTIES[-1]) == mcastu.NASTIES[-1]


def test_pick_nasty_demotes_a_hell_only_arch_lich_outside_gehennom():
    """wizard.c 565-566 + 561-564: a G_HELL row outside Inhell is
    substituted by big_to_little -- arch-lich -> master lich."""
    w, mon = _nasty_world()
    assert _pick_preset(w, mcastu.NASTIES[22]) == mcastu.PM_NAMES.index("master lich")


def test_pick_nasty_keeps_a_hell_only_arch_lich_in_gehennom():
    from core.dungeon import init_dungeons

    w, mon = _nasty_world()
    init_dungeons(w, Rng(b"nasty-hell"))
    from core.types import DLevel

    w.uz = DLevel(next(i for i, d in enumerate(w.dungeons) if d.name == "Gehennom"), 1)
    assert _pick_preset(w, mcastu.NASTIES[22]) == mcastu.NASTIES[22]


def test_pick_nasty_demotes_a_genocided_master_mind_flayer():
    w, mon = _nasty_world()
    _genocide(w, mcastu.NASTIES[24])
    assert _pick_preset(w, mcastu.NASTIES[24]) == mcastu.PM_NAMES.index("mind flayer")


def test_pick_nasty_keeps_the_genocided_roll_when_the_substitute_is_gone():
    w, mon = _nasty_world()
    _genocide(w, mcastu.NASTIES[24])
    _genocide(w, mcastu.PM_NAMES.index("mind flayer"))
    # C 567: the alt is only used when it is NOT genocided itself
    assert _pick_preset(w, mcastu.NASTIES[24]) == mcastu.NASTIES[24]


def test_pick_nasty_demotes_a_too_difficult_pick():
    """wizard.c 560: difcap > 0 and difficulty >= difcap -> big_to_little
    (the master mind flayer is difficulty 19, so difcap 19 demotes it
    to mind flayer; difcap 20 keeps the roll)."""
    w, mon = _nasty_world()
    assert _pick_preset(w, mcastu.NASTIES[24], difcap=19) == mcastu.PM_NAMES.index(
        "mind flayer"
    )
    assert _pick_preset(w, mcastu.NASTIES[24], difcap=20) == mcastu.NASTIES[24]


def test_pick_nasty_refuses_a_juvenile_substitute():
    """wizard.c 571-577: only non-juveniles can become the alternate
    choice -- a 'baby ...' / '... hatchling' / '... pup' / '... cub'
    substitute is refused and the ORIGINAL roll stands.  Two arms: the
    juvenile arm (a genocided silver dragon's substitute is a 'baby ...',
    so the roll is KEPT) and the control (ogre tyrant -> ogre leader is
    not a juvenile, so the demotion lands)."""
    from core.mondata import big_to_little

    w, mon = _nasty_world()
    # the 'baby ...' arm: NASTIES[34] is the silver dragon
    baby = big_to_little(mcastu.NASTIES[34])
    assert baby != mcastu.NASTIES[34]
    assert mcastu.PM_NAMES[baby] == "baby silver dragon"
    _genocide(w, mcastu.NASTIES[34])
    assert _pick_preset(w, mcastu.NASTIES[34]) == mcastu.NASTIES[34]
    # the control: ogre tyrant's little form is ogre leader (not a
    # juvenile), so the demotion lands
    assert big_to_little(mcastu.NASTIES[31]) == mcastu.PM_NAMES.index("ogre leader")
    _genocide(w, mcastu.NASTIES[31])
    assert _pick_preset(w, mcastu.NASTIES[31]) == mcastu.PM_NAMES.index("ogre leader")


def test_pick_nasty_refuses_an_hatchling_substitute():
    """wizard.c 573-576: the `strrchr` last-word ladder -- a
    '... hatchling' substitute is refused too (guardian naga ->
    guardian naga hatchling, NASTIES[38]): the roll is kept."""
    from core.mondata import big_to_little

    w, mon = _nasty_world()
    little = big_to_little(mcastu.NASTIES[38])
    assert little != mcastu.NASTIES[38]
    assert mcastu.PM_NAMES[little] == "guardian naga hatchling"
    _genocide(w, mcastu.NASTIES[38])
    assert _pick_preset(w, mcastu.NASTIES[38]) == mcastu.NASTIES[38]


def test_caster_pick_spends_ten_tries_not_eleven():
    """wizard.c 643-652: ``trylimit = 10 + 1`` with C's decrement-THEN-
    -test do-while = EXACTLY 10 ``pick_nasty`` draws, then the
    ``goto nextj`` (None here).  Every roll is the Aleax (NASTIES[40],
    S_ANGEL) against an S_DEMON caster, so all ten are rejected; a
    SeqRng of exactly ten presets is the tripwire for an eleventh draw
    (the old off-by-one) -- and the same pick against a neutral caster
    is accepted on the first roll."""
    from core.monst_defs import S_DEMON, S_HUMAN

    w, mon = _nasty_world()
    aleax = mcastu.NASTIES.index(mcastu.PM_NAMES.index("Aleax"))
    assert aleax == 40
    assert mcastu._caster_pick(w, 0, S_DEMON, SeqRng(*([aleax] * 10))) is None
    # the accepted shape: a cockatrice (NASTIES[0]) is not an angel
    assert mcastu._caster_pick(w, 0, S_DEMON, SeqRng(0)) == mcastu.NASTIES[0]
    # a human caster takes the Aleax (no angel/demon clash to reject);
    # `_caster_pick` returns the PM index, not the NASTIES slot
    assert mcastu._caster_pick(w, 0, S_HUMAN, SeqRng(aleax)) == mcastu.PM_NAMES.index(
        "Aleax"
    )


def test_nasty_summons_hostile_awake_untamed_nasties():
    """wizard.c 659-663: a direct pick is makemon(MM_NOMSG), woken,
    hostile, un-tamed and set_malign'd; the count is the census delta."""
    w, mon = _nasty_world()
    before = set(w.actors)
    census0 = monster_census(w)
    count, events = mcastu.nasty(w, mon, Rng(b"nasty-probe"))
    summoned = _new_actors(w, before)
    assert count == len(summoned) == 3
    assert monster_census(w) == census0 + 3
    assert all(
        m.mdata is not None and m.mdata.pmidx in mcastu.NASTIES for m in summoned
    )
    assert all(not m.mpeaceful and m.sleeping == 0 and m.mtame == 0 for m in summoned)
    assert all(1 <= m.mspec_used <= 4 for m in summoned)  # C 695: rnd(4)
    assert events == []


def test_nasty_without_a_summoner_places_the_nasties_at_the_hero():
    """wizard.c 618-619 / 659: with no summoner, bypos is the hero's
    square (the wizgenesis shape)."""
    w, mon = _nasty_world(summoner=False)
    before = set(w.actors)
    count, events = mcastu.nasty(w, None, Rng(b"nasty-probe-none"))
    summoned = _new_actors(w, before)
    assert count == 1
    assert summoned[0].mdata.pmidx == mcastu.PM_NAMES.index("xorn")
    assert summoned[0].pos[0] in (5, 6, 7) and summoned[0].pos[1] in (3, 4, 5)


class _GateRng:
    """The FIRST `randint` answer is forced (the hell arm's rn2(10)
    gate); every later draw delegates to the seeded `Rng` it wraps."""

    def __init__(self, rng, first):
        self._rng = rng
        self._first = first

    def randint(self, a, b):
        value = self._first
        if value is not None:
            self._first = None
            return value
        return self._rng.randint(a, b)

    def __getattr__(self, name):
        return getattr(self._rng, name)


def test_nasty_in_hell_summons_through_msummon():
    """wizard.c 607-609: `!rn2(10) && Inhell` -> `msummon((struct
    monst *) 0)` -- ALWAYS a NULL summoner ("summons like WoY"), never
    the caster.  The gate is the first draw, so a `_GateRng` whose first
    presets is 0 on top of a seeded stream takes the hell arm and
    msummon really SUMMONS: the census grows (the count is that delta)."""
    from core.dungeon import init_dungeons
    from core.types import DLevel

    w, mon = _nasty_world()
    init_dungeons(w, Rng(b"nasty-hell"))
    w.uz = DLevel(next(i for i, d in enumerate(w.dungeons) if d.name == "Gehennom"), 1)
    before = set(w.actors)
    census0 = monster_census(w)
    count, events = mcastu.nasty(w, mon, _GateRng(Rng(b"nasty-hell-arm"), 0))
    summoned = _new_actors(w, before)
    assert count == monster_census(w) - census0
    assert count >= 1 and len(summoned) == count
    # C's msummon line (minion.c's "appears in a <cloud> of <what>!")
    assert any("appears" in e.text for e in events if isinstance(e, MessageEvent))


def test_nasty_outside_hell_never_takes_the_msummon_arm():
    """wizard.c 607: the hell arm needs BOTH rn2(10) == 0 and Inhell.
    Outside Gehennom the same zero draw falls through to the nasties
    path -- which returns NO events (the hell arm's msummon is the only
    event-producing arm) and summons nasties inside the table."""
    w, mon = _nasty_world()
    # a long zero stream: the nasty path consumes rn2(10), rnd(tmp)
    # and a pick_nasty roll per j, plus makemon / enexto draws; a
    # SeqRng that runs dry proves the hell arm was NOT taken (it would
    # return before the nasties loop), so use a generous zero stream
    before = set(w.actors)
    count, events = mcastu.nasty(w, mon, SeqRng(*([0] * 200)))
    assert events == []  # the nasties path returns no events
    assert count >= 1  # the nasties path did summon (not the hell arm)
    assert _new_actors(w, before)


def test_mcast_spell_summon_mons_speaks_the_plural_line():
    """mcastu.c 431-445: count > 1 -> "Monsters appear from nowhere!"."""
    w, mon = _nasty_world()
    result, events = _cast(w, mon, mcastu.MCAST_SUMMON_MONS, 0, Rng(b"nasty-probe"))
    assert [e.text for e in events] == ["Monsters appear from nowhere!"]


def test_mcast_spell_summon_mons_speaks_the_singular_line():
    """mcastu.c 431-434: count == 1 -> "A monster appears from nowhere!".
    Driven through nasty()'s no-summoner shape (the wizgenesis case).
    ONE rng instance serves both the producer and the driver (the
    applier draws nothing here; two same-seed objects would hide a
    draw that moved)."""
    w, _ = _nasty_world(summoner=False)
    # _mcast_summon_mons is a generator yielding event batches; drive it
    # through the driver (the mcast_spell SUMMON_MONS arm's shape)
    rng = Rng(b"nasty-probe-none")
    _, events = _drive(w, mcastu._mcast_summon_mons(w, None, rng), rng)
    assert [e.text for e in events] == ["A monster appears from nowhere!"]


def test_mcast_spell_summon_mons_displaced_hero_reads_the_displaced_image():
    """mcastu.c 441-443: a DISPLACED hero (core.props.hero_displaced)
    whose mux/muy memory is NOT the hero's square reads "A monster
    appears by your displaced image!" (count == 1: the "by" arm;
    count > 1 would read "around your displaced image")."""
    w, mon = _nasty_world()
    you(w.hero).intrinsics.add(Prop.DISPLACED)
    mon.mux, mon.muy = (w.hero.pos[0] + 1, w.hero.pos[1])
    rng = Rng(b"nasty-disp-0")
    _, events = _drive(w, mcastu._mcast_summon_mons(w, mon, rng), rng)
    assert [e.text for e in events] == [
        "A monster appears by your displaced image!"
    ]


def test_mcast_spell_summon_mons_is_silent_when_nothing_is_created():
    """mcastu.c 425-426: count == 0 -> no message."""
    w, mon = _nasty_world()
    # stone everywhere but the hero's square: enexto always fails
    from core.types import Tile, TerrainType

    for y, row in enumerate(w.map.tiles):
        for x in range(len(row)):
            if (x, y) != w.hero.pos:
                row[x] = Tile(typ=TerrainType.STONE)
    result, events = _cast(w, mon, mcastu.MCAST_SUMMON_MONS, 0, Rng(b"nasty-probe"))
    assert events == []


# ------------------------------------------------------------
# mcast_disappear / HASTE_SELF / mcast_paralyze (Wave 221)
# ------------------------------------------------------------


def _typed_world(
    permspeed=0,
    mspeed=0,
    minvis=0,
    perminvis=0,
    invis_blkd=0,
    hero_pos=(6, 4),
    mon_pos=(8, 4),
    sight=True,
    **mon_kw,
):
    """A world whose caster is a typed monster (a real PerMonst row,
    so mon_adjust_speed's mmove gate is live) with the given speed /
    invisibility state."""
    from core.monst import MONS
    from core.monst import PM_GOBLIN

    hero = make_hero(pos=hero_pos)
    m = make_monster(
        kind="goblin",
        pos=mon_pos,
        lev=1,
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
        m_lev=10,
        permspeed=permspeed,
        mspeed=mspeed,
        minvis=minvis,
        perminvis=perminvis,
        invis_blkd=invis_blkd,
        **mon_kw,
    )
    w = make_world(hero=hero, monsters=[m])
    if sight:
        _sight(w)
    return w, m


def test_mcast_disappear_makes_the_caster_invisible_and_says_so():
    w, mon = _typed_world()
    _, events = _cast(w, mon, mcastu.MCAST_DISAPPEAR, 0, SeqRng())
    assert mon.minvis == 1 and mon.perminvis == 1
    assert any(
        "suddenly disappears!" in e.text for e in events if isinstance(e, MessageEvent)
    )


def test_mcast_disappear_says_becomes_transparent_with_see_invisible():
    w, mon = _typed_world()
    you(w.hero).intrinsics.add(Prop.SEE_INVIS)
    _, events = _cast(w, mon, mcastu.MCAST_DISAPPEAR, 0, SeqRng())
    assert any(
        "becomes transparent!" in e.text for e in events if isinstance(e, MessageEvent)
    )
    assert mon.minvis == 1


def test_mcast_disappear_is_silent_when_the_caster_is_unseen():
    w, mon = _typed_world(sight=False)
    _, events = _cast(w, mon, mcastu.MCAST_DISAPPEAR, 0, SeqRng())
    assert events == []
    assert mon.minvis == 1


def test_mcast_disappear_is_a_noop_when_already_invisible():
    w, mon = _typed_world(minvis=1, perminvis=1)
    _, events = _cast(w, mon, mcastu.MCAST_DISAPPEAR, 0, SeqRng())
    assert events == []
    assert mon.minvis == 1


def test_mcast_disappear_is_a_noop_when_invisibility_is_blocked():
    w, mon = _typed_world(invis_blkd=1)
    _, events = _cast(w, mon, mcastu.MCAST_DISAPPEAR, 0, SeqRng())
    assert events == []
    assert mon.minvis == 0 and mon.perminvis == 0


def test_haste_self_speeds_the_caster_up_one_step():
    w, mon = _typed_world()
    _, events = _cast(w, mon, mcastu.MCAST_HASTE_SELF, 0, SeqRng())
    assert mon.permspeed == 2 and mon.mspeed == 2
    assert any(
        "suddenly moving faster." in e.text
        for e in events
        if isinstance(e, MessageEvent)
    )


def test_haste_self_from_slow_only_reaches_normal_speed():
    w, mon = _typed_world(permspeed=1, mspeed=1)
    _cast(w, mon, mcastu.MCAST_HASTE_SELF, 0, SeqRng())
    assert mon.permspeed == 0 and mon.mspeed == 0


def test_haste_self_is_useless_when_already_fast():
    w, mon = _typed_world(permspeed=2, mspeed=2)
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_HASTE_SELF, SeqRng())


def test_haste_self_is_not_useless_below_fast():
    w, mon = _typed_world(permspeed=0, mspeed=0)
    assert not mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_HASTE_SELF, SeqRng())


def test_disappear_is_useless_when_already_invisible_or_blocked():
    w, mon = _typed_world(minvis=1)
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_DISAPPEAR, SeqRng())
    w2, mon2 = _typed_world(invis_blkd=1)
    assert mcastu.spell_would_be_useless(w2, mon2, mcastu.MCAST_DISAPPEAR, SeqRng())
    w3, mon3 = _typed_world()
    assert not mcastu.spell_would_be_useless(w3, mon3, mcastu.MCAST_DISAPPEAR, SeqRng())


def test_disappear_is_useless_for_a_peaceful_caster_without_see_invisible():
    w, mon = _typed_world(mpeaceful=True)
    assert mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_DISAPPEAR, SeqRng())
    you(w.hero).intrinsics.add(Prop.SEE_INVIS)
    assert not mcastu.spell_would_be_useless(w, mon, mcastu.MCAST_DISAPPEAR, SeqRng())


def test_mcast_paralyze_freezes_the_hero_and_deals_damage():
    w, mon = _world(dict(m_lev=10))
    hero_hp = w.hero.hp
    _, events = _cast(w, mon, mcastu.MCAST_PARALYZE, 5, SeqRng())
    # C 764-766: nomul(-dmg) + multi_reason + the default nomovemsg.
    # Wave 230 re-grounded this pin from the old `stunned` borrow to
    # C's own state: the movement multiplier (World.multi == gm.multi).
    assert w.multi == -14  # 4 + m_lev
    assert w.multi_reason == "paralyzed by a monster"
    assert w.nomovemsg is None
    assert any(
        "frozen in place" in e.text for e in events if isinstance(e, MessageEvent)
    )
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 14
    assert w.hero.hp == hero_hp - 14


def test_mcast_paralyze_halves_under_half_spell_damage():
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.HALF_SPDAM)
    _, events = _cast(w, mon, mcastu.MCAST_PARALYZE, 5, SeqRng())
    assert w.multi == -7  # (14 + 1) // 2
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 7


def test_mcast_paralyze_under_antimagic_only_stiffens_briefly():
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.ANTIMAGIC)
    _, events = _cast(w, mon, mcastu.MCAST_PARALYZE, 5, SeqRng())
    assert w.multi == -1
    assert any(
        "stiffen briefly" in e.text for e in events if isinstance(e, MessageEvent)
    )
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 1


def test_mcast_paralyze_is_silent_while_the_hero_is_already_immobile():
    """C 753 / 757: both messages are gated on ``gm.multi >= 0`` -- a
    hero who is already immobile hears neither line, and nomul(-dmg)'s
    own guard (hack.c 4163 ``if (gm.multi < nval) return;``) leaves a
    deeper counter alone."""
    w, mon = _world(dict(m_lev=10))
    w.multi = -20  # deeper than the spell's -14
    _, events = _cast(w, mon, mcastu.MCAST_PARALYZE, 5, SeqRng())
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert "You are frozen in place!" not in texts
    assert w.multi == -20  # C 4163: the deeper counter survives


def test_mcast_paralyze_stays_silent_under_antimagic_when_immobile():
    """The Antimagic arm's ``gm.multi >= 0`` gate (C 753) -- same shape,
    and the nomul(-1) still lands when the deeper counter allows it."""
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.ANTIMAGIC)
    w.multi = -20
    _, events = _cast(w, mon, mcastu.MCAST_PARALYZE, 5, SeqRng())
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert "You stiffen briefly." not in texts
    assert w.multi == -20


# ------------------------------------------------------------
# Wave 222 -- the deferred mcastu arms: nomul(0), mon_spell_hits_spot,
# flashburn, the fire pillar / lightning producers
# ------------------------------------------------------------


def test_castmu_nomul_zero_leaves_a_sleeping_hero_asleep():
    """mcastu.c 207 calls nomul(0), and nomul's own guard comes first:
    hack.c 4163-4164 ``if (gm.multi < nval) return;``.  A SLEEPING
    hero's multi is negative, so the call returns at once and the sleep
    survives -- the Wave 222 pin had the cast wake the hero; re-grounded
    to C in Wave 227 (the port's ``sleeping`` counter is the gm.multi < 0
    stand-in).  The fumble roll rn2(100) == 50 misses the 20 threshold,
    so the fire arm still runs."""
    w, mon = _world(dict(m_lev=10))
    w.hero.sleeping = 3
    rng = SeqRng(50, 1, 1, 1, 1, 1, 1)
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 1
    assert w.hero.sleeping == 3  # C 4163: gm.multi < 0 -> the nomul returns


def test_castmu_nomul_zero_stops_an_awake_heros_occupation():
    """mcastu.c 207's live half: for an AWAKE hero C's ``end_running
    (TRUE)`` (hack.c 4171) is the port's ``stop_occupation`` -- the
    cast's nomul(0) stops a running task ("You stop eating.")."""
    from core.occupation import OccupationStopped, start_occupation

    w, mon = _world(dict(m_lev=10))

    def eating():
        try:
            while True:
                yield []
        except OccupationStopped:
            return [MessageEvent("cleanup")]

    gen = eating()
    next(gen)  # the protocol's prime point
    start_occupation(w, gen, "eating")
    rng = SeqRng(50, 1, 1, 1, 1, 1, 1)
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_FIRE, 0, 0), True, True, rng), rng
    )
    assert result == 1
    assert w.occupation is None
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert "cleanup" in texts and "You stop eating." in texts


def test_castmu_magm_arm_wipes_the_hero_engraving():
    """mcastu.c 294: the AD_MAGM arm calls mon_spell_hits_spot at the
    hero's square -- a DUST engraving there is scuffed by
    len(text) + d(6, 6) (six 1s -> 11 passes, the walk stream) and
    deleted, before the hero's damage lands."""
    from core import engrave

    w, mon = _world(dict(m_lev=10))
    engrave.make_engr_at(w.map, 6, 4, "Elber", engrave.E_DUST)
    rng = SeqRng(
        50,
        *([1] * 6),
        *([1] * 6),
        *([1] * 6),
        *(v for i in range(11) for v in (i % 5, 0)),
    )
    result, events = _drive(
        w, mcastu.castmu(w, mon, Attack(AT_MAGC, AD_MAGM, 0, 0), True, True, rng), rng
    )
    assert result == 1
    assert w.map.tile_at((6, 4)).engr is None
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert (
        dmg and dmg[0].amount == 6
    )  # the AD_MAGM re-roll d(ml//2 + 1, 6) = d(6, 6) -> six 1s (the initial roll is overwritten)


def test_mcast_spell_fire_pillar_draws_8d6():
    """mcastu.c 539-563: the pillar is 8d6 (fire-resisted -> 0), then
    burnarmor and mon_spell_hits_spot at the hero's square.  The
    generator RETURNS the damage (the _mcast_paralyze shape)."""
    w, mon = _world(dict(m_lev=10))
    # the eight d(8, 6) dice, then burnarmor's _rn2(5) draw (preset
    # 1, torso tier, TRUE), then destroy_items' remainder draw (preset
    # 0: dmg_in 8, 8 % 5 = 3 > 0 -> limit 2; the pack is empty)
    rng = SeqRng(1, 1, 1, 1, 1, 1, 1, 1, 1, 0)
    result, events = _cast(w, mon, mcastu.MCAST_FIRE_PILLAR, 10, rng)
    assert any(
        "pillar of fire" in e.text for e in events if isinstance(e, MessageEvent)
    )
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert (
        dmg and dmg[0].amount == 8
    )  # the mcast_spell trailing damage (the type is the None fallback, as for geyser)


def test_mcast_spell_fire_pillar_resisted():
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.FIRE_RES)
    rng = SeqRng(1, 1, 1, 1, 1, 1, 1, 1, 1, 0)
    result, events = _cast(w, mon, mcastu.MCAST_FIRE_PILLAR, 10, rng)
    assert not [e for e in events if isinstance(e, DamageEvent)]
    assert mon.seen_resistance & mcastu.M_SEEN_FIRE


def test_mcast_spell_lightning_draws_8d6_and_flashburns():
    """mcastu.c 565-598: the bolt is 8d6, then mon_spell_hits_spot and
    flashburn(rnd(100), TRUE) -- the rnd(100) draw is spent AFTER the
    eight dice (preset 41 -> duration 42), and the hero is blinded."""
    w, mon = _world(dict(m_lev=10))
    # eight dice, then destroy_items' remainder draw (preset 0:
    # dmg_in 8 -> limit 2, pack empty), then flashburn's rnd(100)
    rng = SeqRng(1, 1, 1, 1, 1, 1, 1, 1, 0, 41)
    result, events = _cast(w, mon, mcastu.MCAST_LIGHTNING, 10, rng)
    assert any(
        "bolt of lightning" in e.text for e in events if isinstance(e, MessageEvent)
    )
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 8
    assert w.hero.blind == 42
    assert any(
        "blinded by the flash" in e.text for e in events if isinstance(e, MessageEvent)
    )


def test_mcast_spell_lightning_resisted_still_flashburns():
    """mcastu.c 596: flashburn runs regardless of the shock-resistance
    gate (only the reflection arm returns early); the damage is 0 but
    the blind still lands."""
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.SHOCK_RES)
    rng = SeqRng(1, 1, 1, 1, 1, 1, 1, 1, 0, 41)
    result, events = _cast(w, mon, mcastu.MCAST_LIGHTNING, 10, rng)
    assert not [e for e in events if isinstance(e, DamageEvent)]
    assert w.hero.blind == 42


def test_mcast_spell_lightning_half_spell_damage():
    """mcastu.c 587-588: Half_spell_damage halves (dmg + 1) // 2 after
    the resistance gate; the flashburn draw still follows."""
    w, mon = _world(dict(m_lev=10))
    you(w.hero).intrinsics.add(Prop.HALF_SPDAM)
    # eight dice, then destroy_items' remainder draw (preset 0:
    # dmg_in 16, 16 % 5 = 1 > 0 -> limit 4, pack empty), then
    # flashburn's rnd(100)
    rng = SeqRng(2, 2, 2, 2, 2, 2, 2, 2, 0, 0)
    result, events = _cast(w, mon, mcastu.MCAST_LIGHTNING, 10, rng)
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 8  # (16 + 1) // 2
    assert w.hero.blind == 1


def test_buzzmu_nomul_zero_leaves_a_sleeping_hero_asleep():
    """mcastu.c 1001: nomul(0) before the beam.  C's guard (hack.c
    4163-4164 ``if (gm.multi < nval) return;``) sees a SLEEPING hero's
    negative multi and returns at once, so the sleep survives (the Wave
    222 pin had the cast wake the hero; re-grounded to C, Wave 227).
    The beam itself is a dobuzz walk from the goblin at (8, 4) west to
    the hero at (6, 4): the m_lined_up gate and the rn2(3) pass are the
    first two draws; the rest of the stream is the beam's."""
    from core.mthrowu import m_lined_up

    w, mon = _world(dict(m_lev=10))
    w.hero.sleeping = 3
    # lined up? probe with the same gate (it spends no draw)
    assert m_lined_up(w, mon, SeqRng())
    rng = SeqRng(1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)
    result, events = _drive(
        w, mcastu.buzzmu(w, mon, Attack(AT_MAGC, AD_FIRE, 6, 6), rng), rng
    )
    assert result == 1
    assert w.hero.sleeping == 3  # C 4163: gm.multi < 0 -> the nomul returns
    assert any(
        "zaps you with a" in e.text for e in events if isinstance(e, MessageEvent)
    )
