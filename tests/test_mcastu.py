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
    AD_SPEL,
    AT_MAGC,
    S_ANT,
    S_SNAKE,
    Attack,
    G_GENOD,
)
from core.rnd import Rng
from core.objects_defs import Prop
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
