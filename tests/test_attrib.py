"""Pins for core.attrib (the src/attrib.c port, Wave 205).

C ground truth: src/attrib.c (the 34-function attribute module).  The
suite pins the ported half -- adjattrib / acurr / acurrstr /
extremeattr / gainstr / losestr / poison_strdmg / poisontell /
change_luck / stone_luck / set_moreluck / restore_attrib / exercise /
exerper / exerchk / redist_attr / vary_init_attr / minuhpmax /
setuhpmax / adjuhploss / adjalign -- plus the step() wiring (C:
allmain.c 357's exerchk in the per-turn block).
"""

from __future__ import annotations

import itertools

from core import WaitCommand, step
from core.attrib import (
    A_CHA,
    A_CON,
    A_DEX,
    A_INT,
    A_MAX,
    A_STR,
    A_WIS,
    ATTRMAX,
    ATTRMIN,
    AVAL,
    FROMEXPER,
    FROMRACE,
    LUCKADD,
    LUCKMAX,
    LUCKMIN,
    MON_ABIL,
    ROG_ABIL,
    STR18,
    STR19,
    WIZ_ABIL,
    acurr,
    acurrstr,
    adjabil,
    adjalign,
    adjattrib,
    adjuhploss,
    alignlim,
    change_luck,
    check_innate_abil,
    exercise,
    exerchk,
    exerper,
    extremeattr,
    gainstr,
    losestr,
    luck,
    minuhpmax,
    poison_strdmg,
    poisontell,
    redist_attr,
    restore_attrib,
    role_abil,
    set_moreluck,
    setuhpmax,
    stone_luck,
    vary_init_attr,
)
from core.events import MessageEvent
from core.experience import losexp, newuexp, pluslvl
from core.objects import ObjType, Prop, W_ARMG, W_ARMH, W_RING
from core.role import (
    PM_ELF,
    PM_HUMAN,
    PM_MONK,
    PM_ROGUE,
    PM_WIZARD,
    RACES,
    ROLES,
)
from core.types import HungerState, Item, ObjectType, you
from core.weapon import Skills
from conftest import SeqRng, make_hero, make_world

_ids = itertools.count()


def _item(otyp, *, spe=0, owornmask=0, blessed=False, cursed=False, quan=1) -> Item:
    """A carried runtime item with the fine otyp the attribute queries
    read (the worn mask / the BUC state / the quantity)."""
    return Item(
        id=f"attrib_{next(_ids)}",
        otype=ObjectType.RING,
        name="item",
        otyp=int(otyp),
        oclass=0,
        spe=spe,
        owornmask=owornmask,
        blessed=blessed,
        cursed=cursed,
        quan=quan,
    )


def _carry(w, item: Item) -> Item:
    """Put ``item`` in the hero's pack (the carried where-state)."""
    item.carrier = w.hero.id
    w.hero.inventory.append(item)
    w.items[item.id] = item
    return item


def _world():
    return make_world(hero=make_hero())


class _HighRng:
    """An every-draw stand-in answering the TOP of the range (the
    step-wiring pin: rn2(n) -> n-1, so an exercise gain always lands)."""

    def randint(self, a, b):
        return b

    def choice(self, seq):
        return seq[-1]


# ------------------------------------------------------------
# acurr / acurrstr / extremeattr
# ------------------------------------------------------------


def test_acurr_reads_the_base_and_clamps():
    w = _world()
    hero = w.hero
    assert acurr(hero, A_STR) == 12
    assert acurr(hero, A_INT) == 15
    you(hero).ustr = 1
    assert acurr(hero, A_STR) == 3  # the low clamp
    you(hero).ustr = 40
    # STR is the 3..125 encoding: acurr answers the value itself
    # (C's `max(tmp, 3)` is the only STR special case below 125)
    assert acurr(hero, A_STR) == 40
    you(hero).ustr = STR18(0)
    assert acurr(hero, A_STR) == 18
    you(hero).udex = 40
    assert acurr(hero, A_DEX) == 25  # the five non-STR stats clamp at 25


def test_acurr_adds_the_worn_ring_bonus_and_atemp():
    w = _world()
    hero = w.hero
    ring = _carry(w, _item(ObjType.RIN_GAIN_STRENGTH, spe=2, owornmask=W_RING))
    assert acurr(hero, A_STR) == 14  # the computed ABON, never cached
    ring.owornmask = 0  # doff
    assert acurr(hero, A_STR) == 12
    you(hero).atemp[A_STR] = -1  # hunger's temporary STR penalty
    assert acurr(hero, A_STR) == 11


def test_acurr_gauntlets_of_power_pin_strength_at_125():
    w = _world()
    hero = w.hero
    _carry(w, _item(ObjType.GAUNTLETS_OF_POWER, owornmask=W_ARMG))
    assert acurr(hero, A_STR) == STR19(25) == 125


def test_acurr_dunce_cap_pins_int_and_wis_at_6():
    w = _world()
    hero = w.hero
    _carry(w, _item(ObjType.DUNCE_CAP, owornmask=W_ARMH))
    assert acurr(hero, A_INT) == 6
    assert acurr(hero, A_WIS) == 6
    assert acurr(hero, A_CHA) == 12  # the other four are untouched


def test_acurrstr_condenses_the_18_xx_encoding():
    w = _world()
    hero = w.hero
    you(hero).ustr = 18
    assert acurrstr(hero) == 18
    you(hero).ustr = 118  # 18/100
    assert acurrstr(hero) == 19 + 118 // 50 == 21
    you(hero).ustr = STR19(22)
    assert acurrstr(hero) == 22
    you(hero).ustr = 125
    assert acurrstr(hero) == 25


def test_extremeattr_matches_the_limits():
    w = _world()
    hero = w.hero
    you(hero).udex = 25  # the 25 cap
    assert extremeattr(hero, A_DEX) is True
    you(hero).udex = 3
    assert extremeattr(hero, A_DEX) is True
    you(hero).udex = 12
    assert extremeattr(hero, A_DEX) is False
    # the gauntlets' STR: the value pinned AT the max equals lolimit
    _carry(w, _item(ObjType.GAUNTLETS_OF_POWER, owornmask=W_ARMG))
    assert extremeattr(hero, A_STR) is True


# ------------------------------------------------------------
# adjattrib
# ------------------------------------------------------------


def test_adjattrib_gain_sets_base_peak_and_message():
    w = _world()
    hero = w.hero
    changed, events = adjattrib(w, A_STR, 2, 0, SeqRng())
    assert changed is True
    assert you(hero).ustr == 14
    assert you(hero).amax[A_STR] == 14
    assert events == [MessageEvent("You feel very strong!")]


def test_adjattrib_msgflg_positive_is_silent():
    w = _world()
    changed, events = adjattrib(w, A_DEX, 1, 1, SeqRng())
    assert changed is True
    assert events == []  # msgflg > 0 -> no message


def test_adjattrib_caps_at_the_race_maximum():
    w = _world()
    hero = w.hero
    you(hero).ustr = 17
    you(hero).amax[A_STR] = 17
    changed, events = adjattrib(w, A_STR, 5, 0, SeqRng())
    assert changed is True
    assert you(hero).ustr == ATTRMAX == 18
    assert you(hero).amax[A_STR] == 18
    # already at the cap: the "as you can get" line, C's msgflg == 0 arm
    changed, events = adjattrib(w, A_STR, 1, 0, SeqRng())
    assert changed is False
    assert events == [MessageEvent("You're already as strong as you can get.")]


def test_adjattrib_loss_below_minimum_eats_the_peak():
    w = _world()
    hero = w.hero
    you(hero).ustr = 3
    you(hero).amax[A_STR] = 3
    # C: decr = rn2(ATTRMIN - ABASE + 1) -- base 1 after the -2, so rn2(3)
    changed, _ = adjattrib(w, A_STR, -2, 1, SeqRng(2))
    assert changed is False  # 3 -> the minimum: the effective value is 3
    assert you(hero).ustr == ATTRMIN
    assert you(hero).amax[A_STR] == 3  # 3 - decr -> clamped at the minimum
    you(hero).amax[A_STR] = 18
    changed, _ = adjattrib(w, A_STR, -1, 1, SeqRng(0))
    # the base is already at the minimum: 1 more loss, decr = rn2(1) = 0
    assert you(hero).ustr == ATTRMIN
    assert you(hero).amax[A_STR] == 18


def test_adjattrib_resets_the_exercise_accumulation():
    w = _world()
    hero = w.hero
    you(hero).aexe[A_STR] = 30
    changed, _ = adjattrib(w, A_STR, 1, 1, SeqRng())
    assert changed is True
    assert you(hero).aexe[A_STR] == 0


def test_adjattrib_dunce_cap_refuses_int_and_wis():
    w = _world()
    hero = w.hero
    _carry(w, _item(ObjType.DUNCE_CAP, owornmask=W_ARMH))
    changed, events = adjattrib(w, A_INT, 1, 0, SeqRng())
    assert changed is False
    assert events == [MessageEvent("Your cap constricts briefly, then relaxes again.")]
    assert you(hero).uint == 15  # untouched


def test_adjattrib_fixed_ability_is_refused():
    w = _world()
    hero = w.hero
    from core.objects import Prop

    you(hero).intrinsics.add(Prop.FIXED_ABIL)
    changed, events = adjattrib(w, A_STR, 1, 0, SeqRng())
    assert changed is False
    assert events == []


# ------------------------------------------------------------
# gainstr / losestr / poison_strdmg / poisontell
# ------------------------------------------------------------


def test_gainstr_draws_the_amount_below_18():
    w = _world()
    hero = w.hero
    # C: num = rn2(4) ? 1 : rnd(6) -- the rn2(4) non-zero means +1
    events = gainstr(w, None, 0, True, SeqRng(1))
    assert you(hero).ustr == 13
    assert events == [MessageEvent("You feel strong!")]
    # rn2(4) == 0 -> rnd(6) (the preset 2 -> rnd = 3)
    gainstr(w, None, 0, False, SeqRng(0, 2))
    assert you(hero).ustr == 16


def test_gainstr_cursed_object_flips_the_sign():
    w = _world()
    hero = w.hero
    cursed = _item(ObjType.RIN_GAIN_STRENGTH, cursed=True)
    gainstr(w, cursed, 2, False, SeqRng())
    assert you(hero).ustr == 10


def test_losestr_above_the_minimum_is_damage_free():
    w = _world()
    hero = w.hero
    events = losestr(w, 2, "poison", 0, SeqRng())
    assert you(hero).ustr == 10
    assert hero.hp == 25  # no draw, no damage
    assert events == []


def test_losestr_below_the_minimum_costs_hp_and_max_hp():
    w = _world()
    hero = w.hero
    you(hero).ustr = 3
    # ustr = 3 - 2 = 1 -> two loop turns, each rn1(4, 3) = rn2(4) + 3
    events = losestr(w, 2, "poison", 0, SeqRng(1, 1))  # 4 + 4 = 8 damage
    assert hero.hp == 17
    assert hero.max_hp == 17  # setuhpmax(max(25 - 8, minuhpmax(1)))
    assert you(hero).ustr == 3  # adjattrib could not lower the base
    assert any(isinstance(e, MessageEvent) is False for e in events)


def test_poison_strdmg_combines_loss_and_damage():
    w = _world()
    hero = w.hero
    you(hero).ustr = 3
    # ustr = 3 - 3 = 0 -> the loop pays 3 rn1(4, 3) = 9 damage, then
    # the poison's own 5.  max_hp drops by the 9 (setuhpmax).
    poison_strdmg(w, 3, 5, "poison", 0, SeqRng(0, 0, 0))
    assert hero.max_hp == 16
    assert hero.hp == 25 - 9 - 5 == 11


def test_poisontell_phrasings():
    w = _world()
    hero = w.hero
    assert poisontell(w, A_STR, True) == [MessageEvent("You feel weaker!")]
    assert poisontell(w, A_INT, False) == [MessageEvent("Your brain is on fire.")]
    you(hero).ustr = STR19(25)  # the pinned strength can't get weaker
    assert poisontell(w, A_STR, True) == [MessageEvent("You feel innately weaker!")]


# ------------------------------------------------------------
# Luck
# ------------------------------------------------------------


def test_change_luck_clamps_to_the_bounds():
    w = _world()
    hero = w.hero
    change_luck(hero, 100)
    assert you(hero).uluck == LUCKMAX == 10
    change_luck(hero, -100)
    assert you(hero).uluck == LUCKMIN == -10


def test_stone_luck_and_set_moreluck():
    w = _world()
    hero = w.hero
    assert stone_luck(hero) == 0
    assert luck(hero) == 0
    set_moreluck(hero)
    assert you(hero).moreluck == 0
    _carry(w, _item(ObjType.LUCKSTONE, blessed=True))
    assert stone_luck(hero) == 1
    set_moreluck(hero)
    assert you(hero).moreluck == LUCKADD == 3
    assert luck(hero) == 3
    # a cursed stone outweighs the blessed one -> -LUCKADD
    _carry(w, _item(ObjType.LUCKSTONE, cursed=True, quan=2))
    assert stone_luck(hero) == -1
    set_moreluck(hero)
    assert you(hero).moreluck == -LUCKADD


# ------------------------------------------------------------
# The exercise system
# ------------------------------------------------------------


def test_exercise_gain_rolls_rn2_19_against_acurr():
    w = _world()
    hero = w.hero
    # rn2(19) = 18 > ACURR(CON) 12 -> +1 in the accumulation
    exercise(w, A_CON, True, SeqRng(18))
    assert you(hero).aexe[A_CON] == 1
    # rn2(19) = 0 is not > 12 -> no change
    exercise(w, A_CON, True, SeqRng(0))
    assert you(hero).aexe[A_CON] == 1
    # abuse: -rn2(2)
    exercise(w, A_DEX, False, SeqRng(1))
    assert you(hero).aexe[A_DEX] == -1


def test_exercise_skips_int_cha_and_polymorph():
    w = _world()
    hero = w.hero
    exercise(w, A_INT, True, SeqRng())  # no draw at all
    exercise(w, A_CHA, True, SeqRng())
    assert you(hero).aexe[A_INT] == 0
    assert you(hero).aexe[A_CHA] == 0
    from core.rules import is_polymorphed

    hero.mdata = None  # not PM_HUMAN -> Upolyd (the computed read)
    assert is_polymorphed(hero)
    exercise(w, A_STR, True, SeqRng())  # no draw
    assert you(hero).aexe[A_STR] == 0
    exercise(w, A_WIS, True, SeqRng(18))  # Wis IS allowed
    assert you(hero).aexe[A_WIS] == 1


def test_exercise_stops_accumulating_at_aval():
    w = _world()
    hero = w.hero
    you(hero).aexe[A_CON] = AVAL
    exercise(w, A_CON, True, SeqRng())  # no draw: the cap
    assert you(hero).aexe[A_CON] == AVAL


def test_exerper_hunger_check_every_tenth_move():
    w = _world()
    hero = w.hero
    you(hero).uhunger = 900  # NOT_HUNGRY -> exercise(A_CON, TRUE)
    w.turn = 8  # the move being played is 9: no hunger check
    assert exerper(w, SeqRng()) == []
    assert you(hero).aexe[A_CON] == 0
    w.turn = 9  # move 10: the check runs (one draw)
    exerper(w, SeqRng(18))
    assert you(hero).aexe[A_CON] == 1
    # SATIATED exercises DEX down; WEAK exercises STR down
    you(hero).uhunger = 1200
    w.turn = 19
    exerper(w, SeqRng(1))
    assert you(hero).aexe[A_DEX] == -1
    you(hero).uhunger = 40  # WEAK: exercise(A_STR, FALSE)
    w.turn = 29
    exerper(w, SeqRng(1))
    assert you(hero).aexe[A_STR] == -1


def test_exerper_status_checks_every_fifth_move():
    w = _world()
    hero = w.hero
    you(hero).uhunger = 900
    from core.objects import Prop

    you(hero).intrinsics.add(Prop.REGENERATION)
    w.turn = 4  # move 5: the status check runs (STR exercise)
    exerper(w, SeqRng(18))
    assert you(hero).aexe[A_STR] == 1
    you(hero).confused = 3  # Confusion -> exercise(A_WIS, FALSE)
    w.turn = 9  # move 10: both blocks run; the hunger block draws first
    exerper(w, SeqRng(18, 18, 0))
    assert you(hero).aexe[A_WIS] == 0  # rn2(2) = 0 -> -0


def test_exerchk_waits_for_next_attrib_check():
    w = _world()
    hero = w.hero
    you(hero).uhunger = 900
    w.next_attrib_check = 600
    you(hero).aexe[A_STR] = 10
    w.turn = 0  # move 1 < 600: exerper only, no test roll
    assert exerchk(w, SeqRng()) == []
    assert you(hero).aexe[A_STR] == 10


def test_exerchk_test_roll_changes_and_messages():
    w = _world()
    hero = w.hero
    you(hero).uhunger = 900
    you(hero).aexe[A_STR] = 10
    w.next_attrib_check = 0
    # rn2(AVAL) = 0 <= abs(10) * 2 / 3 = 6 -> adjattrib(+1) -> change;
    # then the next-check draw rn1(200, 800) = rn2(200) + 800
    events = exerchk(w, SeqRng(0, 0))
    assert you(hero).ustr == 13
    assert any(
        e == MessageEvent("You must have been exercising diligently.") for e in events
    )
    assert you(hero).aexe[A_STR] == 0  # a successful change zeroes it
    assert w.next_attrib_check == 0 + 800


def test_exerchk_skip_halves_the_accumulation():
    w = _world()
    hero = w.hero
    you(hero).uhunger = 900
    you(hero).aexe[A_STR] = 10
    w.next_attrib_check = 0
    # rn2(AVAL) = 49 > 6 -> no change; AEXE = (10 / 2) * 1 = 5
    events = exerchk(w, SeqRng(49, 0))
    assert you(hero).ustr == 12
    assert you(hero).aexe[A_STR] == 5
    assert [e for e in events if isinstance(e, MessageEvent)] == []


def test_exerchk_abuse_halves_with_the_sign():
    w = _world()
    hero = w.hero
    you(hero).uhunger = 900
    you(hero).aexe[A_STR] = -7
    w.next_attrib_check = 0
    exerchk(w, SeqRng(49, 0))  # skip -> (7 / 2) * -1 = -3
    assert you(hero).aexe[A_STR] == -3


def test_step_calls_exerchk_every_tenth_move():
    """The wiring pin (C: allmain.c 357): step()'s per-turn block runs
    exerchk, so an unencumbered, NOT_HUNGRY hero exercises CON on the
    10th, 20th, ... move."""
    w = _world()
    hero = w.hero
    w.turn = 8  # the move being played is 9 -- no tenth-move check
    step(w, WaitCommand(), _HighRng())
    assert you(hero).aexe[A_CON] == 0
    w.turn = 9  # the move being played is 10
    step(w, WaitCommand(), _HighRng())
    assert you(hero).aexe[A_CON] == 1


# ------------------------------------------------------------
# redist_attr / vary_init_attr / restore_attrib
# ------------------------------------------------------------


def test_redist_attr_moves_the_peaks_and_scales_the_base():
    w = _world()
    hero = w.hero
    # rn2(5) - 2 = 0 for every non-Int/Wis attribute with a 2 preset
    redist_attr(w, SeqRng(2, 2, 2, 2))
    assert you(hero).amax[A_STR] == 12
    assert you(hero).ustr == 12
    # +1 to STR's peak with a 3 preset: the base follows proportionally
    redist_attr(w, SeqRng(3, 2, 2, 2))
    assert you(hero).amax[A_STR] == 13
    assert you(hero).ustr == 12 * 13 // 12 == 13
    assert you(hero).amax[A_INT] == 15  # Int / Wis untouched


def test_vary_init_attr_draws_the_1_in_20_roll():
    w = _world()
    hero = w.hero
    # rn2(20) = 0 for the first attribute -> xd = rn2(7) - 2: preset 2 -> 0
    vary_init_attr(w, SeqRng(0, 2, 1, 1, 1, 1, 1))
    assert you(hero).ustr == 12
    # a 3 preset on the second attribute's 1-in-20 -> xd = rn2(7) - 2 = 1
    vary_init_attr(w, SeqRng(1, 0, 3, 1, 1, 1, 1))
    assert you(hero).uint == 16


def test_restore_attrib_counts_the_temp_down():
    w = _world()
    hero = w.hero
    you(hero).atemp[A_DEX] = -1
    you(hero).atime[A_DEX] = 2
    restore_attrib(w, SeqRng())
    assert you(hero).atime[A_DEX] == 1
    assert you(hero).atemp[A_DEX] == -1
    restore_attrib(w, SeqRng())
    assert you(hero).atemp[A_DEX] == 0  # the countdown hit 0
    # a non-equilibrium temp that still has time left just ticks
    you(hero).atemp[A_STR] = -1
    you(hero).atime[A_STR] = 5
    restore_attrib(w, SeqRng())
    assert you(hero).atime[A_STR] == 4


# ------------------------------------------------------------
# The hp-max family
# ------------------------------------------------------------


def test_minuhpmax_is_the_level_or_the_altmin():
    w = _world()
    hero = w.hero
    assert minuhpmax(hero, 1) == 1  # level 1
    assert minuhpmax(hero, 10) == 10  # life saving
    you(hero).ulevel = 7
    assert minuhpmax(hero, 1) == 7
    assert minuhpmax(hero, 10) == 10


def test_setuhpmax_clamps_hp_and_tracks_the_peak():
    w = _world()
    hero = w.hero
    hero.max_hp = 30
    hero.hp = 30
    you(hero).uhppeak = 30  # C: u_init.c 996's u.uhppeak = newhp()
    setuhpmax(w, hero, 20, False)
    assert hero.max_hp == 20
    assert hero.hp == 20
    assert you(hero).uhppeak == 30  # the highest max HP reached
    setuhpmax(w, hero, 25, False)
    assert you(hero).uhppeak == 30
    assert hero.max_hp == 25


def test_adjuhploss_subtracts_what_the_clamp_already_took():
    w = _world()
    hero = w.hero
    hero.max_hp = 25
    hero.hp = 25
    olduhp = hero.hp
    setuhpmax(w, hero, 20, False)  # the clamp cuts hp 25 -> 20
    assert adjuhploss(w, hero, 8, olduhp) == 3  # 8 - (25 - 20)
    assert adjuhploss(w, hero, 1, olduhp) == 1  # never below 1


# ------------------------------------------------------------
# adjalign
# ------------------------------------------------------------


def test_adjalign_moves_the_record_and_the_abuse():
    w = _world()
    hero = w.hero
    adjalign(w, 4)
    assert you(hero).ualign_record == 4
    adjalign(w, -2)
    assert you(hero).ualign_record == 2
    assert you(hero).ualign_abuse == 2
    # the record is bounded above by ALIGNLIM (10 + moves / 200)
    adjalign(w, 100)
    assert you(hero).ualign_record == alignlim(w) == 10
    w.turn = 199  # move 200 -> 10 + 1
    adjalign(w, 100)
    assert you(hero).ualign_record == 11


def test_the_attribute_tables_are_in_c_order():
    assert A_MAX == 6
    assert (A_STR, A_INT, A_WIS, A_DEX, A_CON, A_CHA) == (0, 1, 2, 3, 4, 5)
    assert you(_world().hero).amax == [12, 15, 12, 12, 12, 12]
    assert you(_world().hero).aexe == [0] * 6
    assert you(_world().hero).atemp == [0] * 6
    assert you(_world().hero).atime == [0] * 6


def test_hunger_weak_state_sets_the_atemp_strength_penalty():
    """The hunger module's deferred ATEMP(A_STR) half (C eat.c
    2112-2113): entering WEAK sets atemp[A_STR] = -1, leaving it clears
    it -- the acurr read then reports the -1."""
    from core.hunger import tick_hunger

    w = _world()
    hero = w.hero
    you(hero).uhunger = 51  # HUNGRY
    you(hero).uhs = HungerState.HUNGRY
    tick_hunger(w, "player", SeqRng(0))
    assert you(hero).uhs == HungerState.WEAK
    assert you(hero).atemp[A_STR] == -1
    assert acurr(hero, A_STR) == 11
    you(hero).uhunger = 200  # back to NOT_HUNGRY
    tick_hunger(w, "player", SeqRng(0))
    assert you(hero).atemp[A_STR] == 0
    assert acurr(hero, A_STR) == 12


# ------------------------------------------------------------
# The innate abilities (C: attrib.c 23-105, 788-815, 817-851, 1005-1074)
# ------------------------------------------------------------


def _role_world(role_mnum: int, race_mnum: int = PM_HUMAN):
    """A world whose hero is of that role / race (the demo hero is the
    Wizard / human role_init picked)."""
    w = _world()
    w.hero_role = [r.mnum for r in ROLES].index(role_mnum)
    w.hero_race = [r.mnum for r in RACES].index(race_mnum)
    return w


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def test_role_abil_is_the_roles_innate_table():
    """C: role_abil (attrib.c 788-815) -- the roleabils[] lookup."""
    assert role_abil(PM_WIZARD) is WIZ_ABIL
    assert role_abil(PM_ROGUE) is ROG_ABIL
    assert role_abil(PM_MONK) is MON_ABIL
    # C's terminating { 0, 0 } row: anything that is no role gets the
    # empty table (PM_HUMAN is a race, not a role)
    assert role_abil(PM_HUMAN) == ()


def test_the_innate_tables_are_the_c_rows():
    """C: attrib.c 27-105 -- spot-check the table data both ways."""
    assert [(r.ulevel, r.ability) for r in WIZ_ABIL] == [
        (15, Prop.WARNING),
        (17, Prop.TELEPORT_CONTROL),
    ]
    assert WIZ_ABIL[0].gainstr == "sensitive"
    assert WIZ_ABIL[1].losestr == "uncontrolled"
    # the monk's long table carries the "perceptive" / "unaware" pair
    mon = {(r.ulevel, r.ability): (r.gainstr, r.losestr) for r in MON_ABIL}
    assert mon[(9, Prop.SEARCHING)] == ("perceptive", "unaware")
    assert mon[(1, Prop.SLEEP_RES)] == ("", "")


def test_the_wizard_gains_warning_at_level_15():
    """C: adjabil (attrib.c 1039-1053) -- the role row at the level the
    hero reaches; the gain line is the row's gainstr."""
    w = _role_world(PM_WIZARD)
    you(w.hero).ulevel = 15
    ev = adjabil(w, 14, 15)
    assert Prop.WARNING in you(w.hero).intrinsics
    assert _texts(ev) == ["You feel sensitive!"]


def test_a_level_one_ability_is_granted_silently():
    """The rogue's STEALTH row (ulevel 1, no gainstr word): the ability
    lands, nothing is printed (C 1051-1052 prints only a word)."""
    w = _role_world(PM_ROGUE)
    you(w.hero).ulevel = 1
    ev = adjabil(w, 0, 1)
    assert Prop.STEALTH in you(w.hero).intrinsics
    assert ev == []


def test_adjabil_loss_prints_the_losestr_word():
    """C: attrib.c 1054-1061 -- the loss clears the ability and prints
    the row's losestr word; the level-15 row stays."""
    w = _role_world(PM_WIZARD)
    you(w.hero).ulevel = 16
    you(w.hero).intrinsics.update({Prop.WARNING, Prop.TELEPORT_CONTROL})
    ev = adjabil(w, 17, 16)
    assert Prop.TELEPORT_CONTROL not in you(w.hero).intrinsics
    assert Prop.WARNING in you(w.hero).intrinsics
    assert _texts(ev) == ["You feel uncontrolled!"]


def test_adjabil_loss_without_losestr_says_less_gainstr():
    """C 1059-1060: a row with no losestr word prints "less <gainstr>!"."""
    w = _role_world(PM_ROGUE)
    you(w.hero).ulevel = 9
    you(w.hero).intrinsics.add(Prop.SEARCHING)
    ev = adjabil(w, 10, 9)
    assert Prop.SEARCHING not in you(w.hero).intrinsics
    assert _texts(ev) == ["You feel less perceptive!"]


def test_a_second_row_keeps_an_ability_on_level_loss():
    """C 1056's own INTRINSIC test: an elf monk has SLEEP_RES from the
    role's level-1 row AND the elf's level-4 row, so losing level 4
    clears only the race source -- the ability stays and nothing is
    printed."""
    w = _role_world(PM_MONK, PM_ELF)
    you(w.hero).ulevel = 4
    you(w.hero).intrinsics.add(Prop.SLEEP_RES)
    ev = adjabil(w, 4, 3)
    assert Prop.SLEEP_RES in you(w.hero).intrinsics
    assert ev == []


def test_a_second_row_grants_an_already_innate_ability_silently():
    """The gain side of the same test (C 1050: the message needs NO
    other intrinsic bit): the elf's level-4 row adds nothing new."""
    w = _role_world(PM_MONK, PM_ELF)
    you(w.hero).ulevel = 4
    you(w.hero).intrinsics.add(Prop.SLEEP_RES)
    ev = adjabil(w, 3, 4)
    assert ev == []
    assert Prop.SLEEP_RES in you(w.hero).intrinsics


def test_check_innate_abil_reads_the_heroes_level_and_tables():
    """C: check_innate_abil (attrib.c 817-851) -- the role table for
    FROMEXPER, the race table for FROMRACE, gated on u.ulevel."""
    w = _role_world(PM_WIZARD)
    you(w.hero).ulevel = 14
    assert check_innate_abil(w, Prop.WARNING, FROMEXPER) is None
    you(w.hero).ulevel = 15
    row = check_innate_abil(w, Prop.WARNING, FROMEXPER)
    assert row is not None and row.ulevel == 15
    # a human has no race table row at all (hum_abil is empty)
    assert check_innate_abil(w, Prop.INFRAVISION, FROMRACE) is None
    # an elf gets SLEEP_RES from the race table at level 4
    w2 = _role_world(PM_WIZARD, PM_ELF)
    you(w2.hero).ulevel = 4
    elf_row = check_innate_abil(w2, Prop.SLEEP_RES, FROMRACE)
    assert elf_row is not None and elf_row.ulevel == 4
    # a source that is neither table reads nothing
    assert check_innate_abil(w, Prop.WARNING, 0) is None


def test_adjabil_feeds_the_weapon_skill_slots():
    """C 1068-1073: the level delta is the weapon-skill delta when the
    hero has the skill state."""
    w = _role_world(PM_WIZARD)
    you(w.hero).skills = Skills()
    you(w.hero).ulevel = 15
    adjabil(w, 14, 15)
    assert you(w.hero).skills is not None
    assert you(w.hero).skills.weapon_slots == 2  # the one starting slot + 1
    adjabil(w, 15, 14)
    assert you(w.hero).skills.weapon_slots == 1


def test_pluslvl_runs_adjabil():
    """The pluslvl call site (C: exper.c 356) -- the level-up reaches
    the innate tables."""
    w = _role_world(PM_WIZARD)
    you(w.hero).ulevel = 14
    you(w.hero).uexp = newuexp(14)
    ev = pluslvl(w, True, SeqRng())
    assert you(w.hero).ulevel == 15
    assert Prop.WARNING in you(w.hero).intrinsics
    assert "You feel sensitive!" in _texts(ev)


def test_losexp_runs_adjabil():
    """The losexp call site (C: exper.c 230) -- the drained level takes
    its intrinsics."""
    w = _role_world(PM_WIZARD)
    you(w.hero).ulevel = 17  # the Wizard's TELEPORT_CONTROL row is 17
    you(w.hero).intrinsics.update({Prop.WARNING, Prop.TELEPORT_CONTROL})
    ev = losexp(w, "drained by a wraith")
    assert you(w.hero).ulevel == 16
    assert Prop.TELEPORT_CONTROL not in you(w.hero).intrinsics
    assert Prop.WARNING in you(w.hero).intrinsics  # the level-15 row stays
    assert "You feel uncontrolled!" in _texts(ev)
