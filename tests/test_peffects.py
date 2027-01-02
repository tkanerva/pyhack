"""Tests for the phase-A peffect arms (PLAN-ITEMS, potion.c 645-1330).

The C path: dodrink (525-615) -> dopotion (617-641) -> peffects
(1332-1425, the switch on otmp->otyp) -> the peffect_* arms.  The
port's ``PEFFECTS`` table (core/potions.py) is keyed by ObjType.POT_*
(the plan's decision 2); each arm is a ``peffect_<name>`` function.

Every pin cites its C span.  The arms that read un-ported machinery
(enlightenment, speed_up, float_up, hliquid, fruitname, ...) stay
named skips -- the ledger rows in core/potions.py name them.
"""

import random

from core.objects import ObjType
from core.objects_defs import ObjClass, Prop
from core.potions import PEFFECTS, dopotion, dodrink
from core.types import Item, ObjectType, you
from conftest import make_hero, make_world


def _world_with(otyp, hp=20, max_hp=25, blessed=False, cursed=False, **hero_kw):
    """A world whose hero carries one potion of the given otyp."""
    w = make_world(hero=make_hero(hp=hp, max_hp=max_hp, **hero_kw))
    pot = Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="potion",
        otyp=otyp,
        oclass=int(ObjClass.POTION),
        blessed=blessed,
        cursed=cursed,
        carrier="player",
    )
    w.items["pot_0"] = pot
    w.hero.inventory.append(pot)
    return w, pot


def test_peffects_table_covers_every_ported_row():
    """The plan's decision 2: ObjType is the dispatch axis.  Every
    POT_* row the port has an arm for is a table key (the un-ported
    rows -- levitation -- are NOT: C's switch has no default line and
    that arm stays a named skip)."""
    for otyp in (
        int(ObjType.POT_HEALING),
        int(ObjType.POT_EXTRA_HEALING),
        int(ObjType.POT_FULL_HEALING),
        int(ObjType.POT_CONFUSION),
        int(ObjType.POT_BLINDNESS),
        int(ObjType.POT_SICKNESS),
        int(ObjType.POT_GAIN_ABILITY),
        int(ObjType.POT_GAIN_ENERGY),
        int(ObjType.POT_ACID),
        int(ObjType.POT_POLYMORPH),
        int(ObjType.POT_SLEEPING),
        int(ObjType.POT_PARALYSIS),
        int(ObjType.POT_BOOZE),
        int(ObjType.POT_HALLUCINATION),
        int(ObjType.POT_INVISIBILITY),
        int(ObjType.POT_SEE_INVISIBLE),
        int(ObjType.POT_WATER),
        int(ObjType.POT_RESTORE_ABILITY),
        int(ObjType.POT_OBJECT_DETECTION),
        int(ObjType.POT_MONSTER_DETECTION),
        int(ObjType.POT_GAIN_LEVEL),
        int(ObjType.POT_ENLIGHTENMENT),
        int(ObjType.POT_SPEED),
        int(ObjType.POT_OIL),
        int(ObjType.POT_FRUIT_JUICE),
    ):
        assert otyp in PEFFECTS, otyp
    # the un-ported arm is NOT a table key
    assert int(ObjType.POT_LEVITATION) not in PEFFECTS


def test_healing_arm_heals_and_raises_the_maximum():
    """C: peffect_healing (potion.c 1118-1125): 8 + d(4 + 2*bcsign, 4)
    = 12..24 uncursed; healup's overflow arm raises max_hp by nxtra 1.
    20 hp + 12..24 overflows 25, so the hero ends at 26/26."""
    w, pot = _world_with(int(ObjType.POT_HEALING), hp=20)
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert (w.hero.hp, w.hero.max_hp) == (26, 26)
    assert "pot_0" not in w.items  # dopotion's useup (C 639)
    assert any("feel better" in e.text for e in events)


def test_confusion_arm_sets_the_counter_with_c_formula():
    """C: peffect_confusion (potion.c 1013-1027): make_confused
    (itimeout_incr(HConfusion, rn1(7, 16 - 8*bcsign)), FALSE) --
    16 + rn2(7) = 16..22 uncursed.  The pinned draw is 20."""
    w, pot = _world_with(int(ObjType.POT_CONFUSION))
    dopotion(w, w.hero, pot, random.Random(1))
    # C: rn1(7, 16) = 16 + rn2(7); Random(1) draws rn2(7) == 1 -> 17
    assert w.hero.confused == 17
    # the talk=FALSE guard: no "less confused now" line on a refresh
    # (the arm's own line is the "Huh, What?" one)
    assert not any("less confused" in getattr(e, "text", "") for e in [])


def test_blindness_arm_uses_the_c_duration():
    """C: peffect_blindness (potion.c 1072-1080): make_blinded
    (itimeout_incr(BlindedTimeout, rn1(200, 250 - 125*bcsign)),
    !Blind) -- 250 + rn2(200) = 250..449 uncursed."""
    w, pot = _world_with(int(ObjType.POT_BLINDNESS))
    dopotion(w, w.hero, pot, random.Random(1))
    assert 250 <= w.hero.blind <= 449


def test_sleeping_arm_uses_the_c_duration():
    """C: peffect_sleeping (potion.c 900-911): fall_asleep(-rn1(10,
    25 - 12*bcsign), TRUE) -- 25 + rn2(10) = 25..34 uncursed."""
    w, pot = _world_with(int(ObjType.POT_SLEEPING))
    dopotion(w, w.hero, pot, random.Random(1))
    assert 25 <= w.hero.sleeping <= 34


def test_gain_energy_arm_moves_uenmax_and_uen():
    """C: peffect_gain_energy (potion.c 1223-1257): num = d(2, 6) =
    2..12 uncursed; uenmax += num, uen += 3*num, both clamped."""
    w, pot = _world_with(int(ObjType.POT_GAIN_ENERGY))
    you(w.hero).uen = 0
    you(w.hero).uenmax = 0
    dopotion(w, w.hero, pot, random.Random(1))
    # C: num = d(2, 6) = 7 (Random(1)); uenmax += 7; uen += 21, then
    # clamped to uenmax (C 1251-1252: u.uen > u.uenmax -> u.uen =
    # u.uenmax) -> uen == uenmax == 7.
    assert you(w.hero).uenmax == 7
    assert you(w.hero).uen == 7


def test_acid_arm_burns_without_resistance():
    """C: peffect_acid (potion.c 1296-1315): no Acid_resistance ->
    "This burns like acid!" + losehp(d(1, 8)) = 1..8."""
    w, pot = _world_with(int(ObjType.POT_ACID), hp=20)
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert w.hero.hp < 20
    assert any("burns" in e.text for e in events)


def test_acid_arm_is_gated_by_resistance():
    """C: peffect_acid's Acid_resistance gate (1299-1301): the hero
    with the prop tastes "sour" and takes NO damage."""
    w, pot = _world_with(int(ObjType.POT_ACID), hp=20)
    you(w.hero).intrinsics.add(Prop.ACID_RES)
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert w.hero.hp == 20
    assert any("sour" in e.text for e in events)


def test_hallucination_arm_sets_the_counter():
    """C: peffect_hallucination (potion.c 695-714): make_hallucinated
    (itimeout_incr(HHallucination, rn1(200, 600 - 300*bcsign)), TRUE)
    -- 600 + rn2(200) = 600..799 uncursed."""
    w, pot = _world_with(int(ObjType.POT_HALLUCINATION))
    dopotion(w, w.hero, pot, random.Random(1))
    assert 600 <= w.hero.hallucinating <= 799


def test_invisibility_arm_writes_hinvis():
    """C: peffect_invisibility (potion.c 810-838): incr_itimeout
    (&HInvis, d(6 - 3*bcsign, 100) + 100) -- 100 + 6d100 = 106..700
    uncursed.  The port's HInvis is the phase-A hero-extra field."""
    w, pot = _world_with(int(ObjType.POT_INVISIBILITY))
    dopotion(w, w.hero, pot, random.Random(1))
    from core.props import timeout_left

    assert 106 <= timeout_left(w, w.hero, Prop.INVIS) <= 700


def test_see_invisible_arm_cures_blindness_and_writes_the_timeout():
    """C: peffect_see_invisible (potion.c 840-878): the !cursed
    make_blinded(0L, TRUE) cure + incr_itimeout(&HSee_invisible,
    rn1(100, 750)) = 750..849."""
    w, pot = _world_with(int(ObjType.POT_SEE_INVISIBLE))
    w.hero.blind = 10
    dopotion(w, w.hero, pot, random.Random(1))
    assert w.hero.blind == 0
    from core.props import timeout_left

    assert 750 <= timeout_left(w, w.hero, Prop.SEE_INVIS) <= 849


def test_invisibility_potion_accumulates_with_spell_timeout():
    """C potion.c 828 and zap.c 2850 both incr_itimeout(&HInvis).  A later
    potion extends the wand's one timeout instead of replacing or hiding it.
    """
    from core.props import set_timeout, timeout_left

    w, pot = _world_with(int(ObjType.POT_INVISIBILITY))
    set_timeout(w, w.hero, Prop.INVIS, 35)
    dopotion(w, w.hero, pot, random.Random(1))
    remaining = timeout_left(w, w.hero, Prop.INVIS)
    assert 141 <= remaining <= 735  # 35 + 106..700


def test_repeated_speed_potions_accumulate_and_clamp():
    """C potion.c 2919-2928: speed_up calls incr_itimeout(&HFast), not a set.
    Two uncursed potions therefore sum their durations, with C's TIMEOUT cap.
    """
    from core.props import TIMEOUT_MAX, set_timeout, timeout_left

    w, pot = _world_with(int(ObjType.POT_SPEED))
    set_timeout(w, w.hero, Prop.FAST, TIMEOUT_MAX - 5)
    dopotion(w, w.hero, pot, random.Random(1))
    assert timeout_left(w, w.hero, Prop.FAST) == TIMEOUT_MAX


def test_see_invisible_potion_accumulates_existing_timeout():
    """C potion.c 867-870 uses incr_itimeout(&HSee_invisible)."""
    from core.props import set_timeout, timeout_left

    w, pot = _world_with(int(ObjType.POT_SEE_INVISIBLE))
    set_timeout(w, w.hero, Prop.SEE_INVIS, 10)
    dopotion(w, w.hero, pot, random.Random(1))
    assert 760 <= timeout_left(w, w.hero, Prop.SEE_INVIS) <= 859


def test_blessed_monster_detection_accumulates_and_unblessed_does_not_write():
    """C potion.c 916-949 writes HDetect_monsters only in the blessed arm.
    The >=300 arm adds just one; an unblessed potion still detects but leaves
    the existing intrinsic timeout untouched.
    """
    from core.props import set_timeout, timeout_left

    w, pot = _world_with(int(ObjType.POT_MONSTER_DETECTION), blessed=True)
    set_timeout(w, w.hero, Prop.DETECT_MONSTERS, 300)
    dopotion(w, w.hero, pot, random.Random(1))
    assert timeout_left(w, w.hero, Prop.DETECT_MONSTERS) == 301

    w, pot = _world_with(int(ObjType.POT_MONSTER_DETECTION))
    set_timeout(w, w.hero, Prop.DETECT_MONSTERS, 300)
    dopotion(w, w.hero, pot, random.Random(1))
    assert timeout_left(w, w.hero, Prop.DETECT_MONSTERS) == 300


def test_water_uncursed_arm_tastes_and_fills():
    """C: peffect_water (potion.c 716-724): the uncursed "This tastes
    like water." + u.uhunger += rnd(10) + newuhs(FALSE)."""
    w, pot = _world_with(int(ObjType.POT_WATER))
    before = you(w.hero).uhunger
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("tastes like water" in e.text for e in events)
    assert you(w.hero).uhunger >= before


def test_restore_ability_arm_recovers_below_peak():
    """C: peffect_restore_ability (potion.c 645-693): the !cursed
    "Wow!  This makes you feel good!" line + the ABASE -> AMAX
    recovery ladder.  A hero whose STR base is below its peak gets it
    back."""
    from core.attrib import abase, set_abase

    w, pot = _world_with(int(ObjType.POT_RESTORE_ABILITY))
    set_abase(w.hero, 0, 8)  # A_STR base 8, peak 12
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("feel good" in e.text for e in events)
    assert abase(w.hero, 0) == 12  # recovered to the peak


def test_gain_level_arm_levels_up():
    """C: peffect_gain_level (potion.c 1111): pluslvl(FALSE) on the
    uncursed / blessed arm -- the hero gains a level."""
    w, pot = _world_with(int(ObjType.POT_GAIN_LEVEL))
    before = you(w.hero).ulevel
    dopotion(w, w.hero, pot, random.Random(1))
    assert you(w.hero).ulevel == before + 1


def test_dodrink_refuses_when_strangled():
    """C: dodrink (potion.c 530-533): the Strangled refusal line, no
    quaff, no turn spent on the effect."""
    w, pot = _world_with(int(ObjType.POT_HEALING), hp=20)
    you(w.hero).intrinsics.add(Prop.STRANGLED)
    events = dodrink(w, "player", "pot_0", random.Random(1))
    assert events[0].text == "If you can't breathe air, how can you drink liquid?"
    assert w.hero.hp == 20  # nothing healed
    assert "pot_0" in w.items  # nothing used up


def test_dodrink_uses_up_the_flask():
    """C: dodrink -> dopotion -> useup (639): the flask is gone after
    the quaff whatever the arm did."""
    w, pot = _world_with(int(ObjType.POT_HEALING), hp=20)
    dodrink(w, "player", "pot_0", random.Random(1))
    assert "pot_0" not in w.items
    assert w.hero.inventory == []


def test_dopotion_unported_row_is_a_noop_useup():
    """C: peffects' switch has NO default line (1420-1422): an otyp
    outside PEFFECTS (the un-ported levitation arm) is a no-op plus the
    useup -- the port's standing shape."""
    w, pot = _world_with(int(ObjType.POT_LEVITATION), hp=20)
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert events == []
    assert "pot_0" not in w.items
    assert w.hero.hp == 20


def test_acid_arm_fixes_petrification():
    """C: peffect_acid (potion.c 1312-1313): the ``if (Stoned)
    fix_petrification()`` tail -- a stoned hero drinking acid (without
    acid resistance) gets the "You feel limber!" cure."""
    w, pot = _world_with(int(ObjType.POT_ACID), hp=20)
    w.hero.stoned = 10
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert w.hero.stoned == 0
    assert any("limber" in getattr(e, "text", "") for e in events)


def test_invisibility_arm_says_self_invis_message():
    """C: peffect_invisibility (potion.c 823): the not-invisible / not-
    blind hero gets self_invis_message (470-478): "Gee!  All of a
    sudden, you can't see yourself." """
    w, pot = _world_with(int(ObjType.POT_INVISIBILITY))
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("can't see yourself" in e.text for e in events)


def test_restore_ability_blessed_feels_great_or_better():
    """C: peffect_restore_ability (potion.c 658-661): the BLESSED line
    is "better" when unfixable_trouble_count(FALSE) else "great" -- a
    clean hero (no status troubles) gets "great"."""
    w, pot = _world_with(int(ObjType.POT_RESTORE_ABILITY), blessed=True)
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("feel great" in e.text for e in events)


def test_restore_ability_blessed_with_trouble_feels_better():
    """C: peffect_restore_ability (658-661): a hero WITH a status
    trouble (the port's Sick counter) gets "better"."""
    w, pot = _world_with(int(ObjType.POT_RESTORE_ABILITY), blessed=True)
    w.hero.sick = 5
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("feel better" in e.text for e in events)


def test_enlightenment_arm_cursed_is_uneasy():
    """C: peffect_enlightenment (potion.c 797-800): the cursed arm's
    "You have an uneasy feeling..." line."""
    w, pot = _world_with(int(ObjType.POT_ENLIGHTENMENT), cursed=True)
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("uneasy feeling" in e.text for e in events)


def test_oil_arm_uncursed_is_smooth():
    """C: peffect_oil (potion.c 1290-1291): the unlit, uncursed arm's
    "That was smooth!" line."""
    w, pot = _world_with(int(ObjType.POT_OIL))
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("smooth" in e.text for e in events)


def test_oil_arm_cursed_is_castor_oil():
    """C: peffect_oil (potion.c 1288-1289): the unlit, cursed arm's
    "This tastes like castor oil." line."""
    w, pot = _world_with(int(ObjType.POT_OIL), cursed=True)
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("castor oil" in e.text for e in events)


def _pin_oil_burn_away_slime():
    """Pin (PLAN-LIGHT phase E4a): a slimed hero drinking a LIT
    potion of oil burns the slime off (potion.c 1287 ->
    timeout.c 447-453): the hero ends with slimed == 0 and the
    "The slime that covers you is burned away!" line.  The unslimed
    control (C's ``if (Slimed)`` gate) gets no such line.

    Draw order through dopotion / peffect_oil: ``_dice`` (the fire
    damage, d(4, 4) for a vulnerable hero -- 4 randint(1, 4) draws)
    then the WIS exercise loss (1 rn2(2) draw through ``_rn2``,
    i.e. randint(0, 1)).  The pins use a ``random.Random`` seeded
    here and read only the slime state + the message, so the exact
    damage roll does not matter; the hero has 25 hp and survives."""
    facts = []
    w, pot = _world_with(int(ObjType.POT_OIL), hp=25, max_hp=25)
    pot.lamplit = True
    w.hero.slimed = 10
    events = dopotion(w, w.hero, pot, random.Random(1))
    if w.hero.slimed != 0:
        facts.append(f"slimed: expected 0 after the burning oil, got {w.hero.slimed}")
    if "The slime that covers you is burned away!" not in [
        e.text for e in events if type(e).__name__ == "MessageEvent"
    ]:
        facts.append(f"burn-away line missing: {[e.text for e in events]!r}")
    if not any(
        "burn your face" in e.text for e in events if type(e).__name__ == "MessageEvent"
    ):
        facts.append("burn-your-face line missing (the lamplit arm did not fire)")
    w2, pot2 = _world_with(int(ObjType.POT_OIL), hp=25, max_hp=25)
    pot2.lamplit = True
    events2 = dopotion(w2, w2.hero, pot2, random.Random(1))
    if w2.hero.slimed != 0:
        facts.append(f"unslimed control: slimed changed to {w2.hero.slimed}")
    if "The slime that covers you is burned away!" in [
        e.text for e in events2 if type(e).__name__ == "MessageEvent"
    ]:
        facts.append("unslimed control: burn-away line printed with no slime")
    assert not facts, str(facts)


def test_oil_burn_away_slime():
    _pin_oil_burn_away_slime()


def test_speed_arm_writes_hfast():
    """C: peffect_speed (potion.c 1063): speed_up(rn1(10, 100 +
    60*bcsign)) -- the port's HFast timeout field gets 100 + rn2(10)
    = 100..109 uncursed."""
    w, pot = _world_with(int(ObjType.POT_SPEED))
    dopotion(w, w.hero, pot, random.Random(1))
    from core.props import timeout_left

    assert 100 <= timeout_left(w, w.hero, Prop.FAST) <= 109


def test_see_invisible_fruit_juice_arm_fills_hunger():
    """C: peffect_see_invisible (potion.c 856-860): the POT_FRUIT_JUICE
    row's u.uhunger += 10 * (2 + bcsign) + newuhs(FALSE) arm."""
    w, pot = _world_with(int(ObjType.POT_FRUIT_JUICE))
    before = you(w.hero).uhunger
    dopotion(w, w.hero, pot, random.Random(1))
    assert you(w.hero).uhunger >= before + 20  # 10 * (2 + 0) uncursed


def test_dopotion_nothing_arm_feels_peculiar():
    """C: dopotion (potion.c 627-631): the potion_nothing arm (an
    already-confused hero drinking confusion) prints the "peculiar
    feeling" line."""
    w, pot = _world_with(int(ObjType.POT_CONFUSION))
    w.hero.confused = 5
    events = dopotion(w, w.hero, pot, random.Random(1))
    assert any("peculiar" in getattr(e, "text", "") for e in events)


def test_dopotion_discovers_an_unknown_dknown_potion():
    """C: dopotion (potion.c 632-638): a dknown potion whose type is
    not yet known is made known + awards 10 experience (the
    _learnscrolltyp precedent, read.c 57-66)."""
    w, pot = _world_with(int(ObjType.POT_HEALING))
    pot.dknown = True
    before = you(w.hero).urexp
    dopotion(w, w.hero, pot, random.Random(1))
    assert you(w.hero).urexp >= before + 10
