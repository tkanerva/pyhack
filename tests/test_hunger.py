"""Tests for the hunger system (core/hunger.py, the eat.c port).

House conventions: table-driven over the C branches, SeqRng presets
the exact dice (the draws are the commented C rn2 / rnd sites in
core/hunger.py, in C order), and every test asserts world state
*and* the event list.

C provenance (NetHack 5.0, local clone at ../NetHack): src/eat.c
(gethungry 3168-3282, newuhs 3367-3518, unfaint 3341-3349, is_fainted
3352-3355, lesshungry 3294-3338, morehungry 3286-3290, choke 245-288,
doeat 2822-3089, start_eating 2027-2079, eatfood 524-546, done_eating
548-578, fprefx 2104-2222, rottenfood 1818-1856, init_uhunger 126-135,
hu_stat 70-73), src/botl.c (the bottom-line text), src/spell.c
(spelleffects_check 1271-1278 and its casting hunger 1321-1368),
include/hack.h 564-572 (the hunger_state_types enum) and
include/objects.h (the FOOD() nutrition / delay columns).

SeqRng is 0-BASED (conftest): `SeqRng(v)` makes `rn2(n)` answer
`v % n`, so a `!rn2(n)` site fires on 0, a `rn2(n) == k` site on k and
C's `rn2(n) >= k` on any of k..n-1.  Every preset below is therefore
the value the C draw itself returns: gethungry's `accessorytime` 4
(the even ring turn) is `SeqRng(4)`, not `SeqRng(5)`.  Earlier
revisions of this file were written for a 1-based preset convention
and were off by one on most presses; they have been re-derived from
eat.c.
"""

import pytest

from core import EatCommand, HungerState, MoveCommand, SpellType, step
from core.events import DeathEvent, MessageEvent
from core.hunger import (
    HU_STAT,
    choke,
    eat_food,
    hunger_state,
    init_uhunger,
    lesshungry,
    morehungry,
    newuhs,
    tick_hunger,
)
from core.objects import (
    ObjClass,
    ObjType,
    Prop,
    W_AMUL,
    W_RINGL,
    W_RINGR,
    W_TOOL,
    object_type,
)
from core.rules import current_ability, tick_actor
from core.spells import cast_spell
from core.types import (
    Item,
    ObjectType,
    you,
)
from conftest import (
    SeqRng,
    assert_item_locations,
    make_hero_poly,
    make_world,
)

O = ObjType  # noqa: E741 -- the house alias for the object table
SATIATED = HungerState.SATIATED
NOT_HUNGRY = HungerState.NOT_HUNGRY
HUNGRY = HungerState.HUNGRY
WEAK = HungerState.WEAK
FAINTING = HungerState.FAINTING
FAINTED = HungerState.FAINTED
STARVED = HungerState.STARVED


# ------------------------------------------------------------
# helpers
# ------------------------------------------------------------


def make_food(otyp, id="food_0", cursed=False, blessed=False, **kw):
    it = Item(
        id=id,
        otype=ObjectType.FOOD,
        name=object_type(otyp).name,
        otyp=otyp.value,
        oclass=ObjClass.FOOD.value,
        cursed=cursed,
        blessed=blessed,
        **kw,
    )
    return it


def add_food(w, it):
    it.carrier = "player"
    w.items[it.id] = it
    w.hero.inventory.append(it)
    return it


def make_ring(otyp, spe=0, mask=W_RINGL, id="ring_0", **kw):
    it = Item(
        id=id,
        otype=ObjectType.RING,
        name=object_type(otyp).name,
        otyp=otyp.value,
        oclass=ObjClass.RING.value,
        spe=spe,
        **kw,
    )
    it.owornmask = mask
    return it


def make_amulet(otyp, mask=W_AMUL, id="amul_0"):
    it = Item(
        id=id,
        otype=ObjectType.AMULET,
        name=object_type(otyp).name,
        otyp=otyp.value,
        oclass=ObjClass.AMULET.value,
    )
    it.owornmask = mask
    return it


def wear(w, it):
    it.carrier = "player"
    w.items[it.id] = it
    w.hero.inventory.append(it)
    return it


def sword():
    sw = Item(
        id="sword_0",
        otype=ObjectType.WEAPON,
        name="short sword",
        otyp=O.SHORT_SWORD.value,
        oclass=ObjClass.WEAPON.value,
    )
    return sw


def set_hunger(w, h, uhs=None, fainted=0):
    you(w.hero).uhunger = h
    you(w.hero).uhs = uhs if uhs is not None else hunger_state(h)
    you(w.hero).fainted = fainted


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the data: the C enum values and the botl texts
# ------------------------------------------------------------


def test_hunger_state_enum_keeps_the_c_values():
    """C: the hunger_state_types enum (include/hack.h)."""
    assert (SATIATED, NOT_HUNGRY, HUNGRY, WEAK, FAINTING, FAINTED, STARVED) == (
        0,
        1,
        2,
        3,
        4,
        5,
        6,
    )


def test_hu_stat_is_the_c_table():
    """C: the hu_stat[] texts of eat.c (printed by botl.c when
    uhs != NOT_HUNGRY), padding and all."""
    assert HU_STAT == (
        "Satiated",
        "        ",
        "Hungry  ",
        "Weak    ",
        "Fainting",
        "Fainted ",
        "Starved ",
    )


def test_monster_defaults_are_the_c_start():
    """C: init_uhunger (eat.c 126-135) -- u.uhunger = 900, u.uhs =
    NOT_HUNGRY; src/u_init.c calls it for the hero, and life saving /
    the prayer results call it again."""
    w = make_world()
    assert you(w.hero).uhunger == 900
    assert you(w.hero).uhs == NOT_HUNGRY
    assert you(w.hero).fainted == 0


# ------------------------------------------------------------
# hunger_state (the newuhs threshold step)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "h,expected",
    [
        (2000, SATIATED),
        (1001, SATIATED),  # C: h > 1000 -> SATIATED
        (1000, NOT_HUNGRY),
        (151, NOT_HUNGRY),  # C: h > 150 -> NOT_HUNGRY
        (150, HUNGRY),
        (51, HUNGRY),  # C: h > 50 -> HUNGRY
        (50, WEAK),
        (1, WEAK),  # C: h > 0 -> WEAK
        (0, FAINTING),
        (-50, FAINTING),  # C: else FAINTING
    ],
)
def test_hunger_state_thresholds(h, expected):
    """C: newuhs' newhs ladder (eat.c 3374-3377): `h > 1000` SATIATED,
    `h > 150` NOT_HUNGRY, `h > 50` HUNGRY, `h > 0` WEAK, else
    FAINTING.  Every boundary is strict, so 1000 / 150 / 50 / 0 fall to
    the LOWer band."""
    assert hunger_state(h) == expected


# ------------------------------------------------------------
# init_uhunger
# ------------------------------------------------------------


def test_init_uhunger_restores_the_gauge():
    """C: init_uhunger (eat.c 126-135): 900 / NOT_HUNGRY plus a status
    refresh, and it also zeroes ATEMP(A_STR) if the hunger penalty left
    it negative.  It does NOT touch the faint timer -- that is the
    separate nomul()/gm.multi pair -- so only the gauge and the state
    are pinned here."""
    w = make_world()
    set_hunger(w, -50, uhs=FAINTED, fainted=10)
    init_uhunger(w, "player")
    assert you(w.hero).uhunger == 900
    assert you(w.hero).uhs == NOT_HUNGRY


# ------------------------------------------------------------
# newuhs: the state-change messages (the <145 / <45 splits)
# ------------------------------------------------------------


def test_newuhs_hungry_messages():
    """C: the HUNGRY arm of newuhs' switch (eat.c 3474-3486):
    `You("%s.")` with "are beginning to feel hungry" at h >= 145 and
    "feel hungry" below it, while the rising case (incr FALSE) always
    says "only feel hungry now".  No dice on this path."""
    w = make_world()
    # entering HUNGRY while the gauge falls (incr=True):
    set_hunger(w, 145, uhs=NOT_HUNGRY)
    assert texts(newuhs(w, "player", True, SeqRng())) == [
        "You are beginning to feel hungry."
    ]
    assert you(w.hero).uhs == HUNGRY
    set_hunger(w, 144, uhs=NOT_HUNGRY)
    assert texts(newuhs(w, "player", True, SeqRng())) == ["You feel hungry."]
    # entering HUNGRY while the gauge rises (incr=False):
    set_hunger(w, 100, uhs=WEAK)
    assert texts(newuhs(w, "player", False, SeqRng())) == ["You only feel hungry now."]
    assert you(w.hero).uhs == HUNGRY


def test_newuhs_weak_messages():
    """C: the WEAK arm (eat.c 3487-3505): "are beginning to feel weak"
    at h >= 45, "feel weak" below it, "are still weak" when the gauge
    rises.  C checks the role FIRST -- a Wizard, Elf or Valkyrie hero
    gets "Wizard needs food, badly!" instead (3491-3496); pyhack's hero
    carries no role, so the generic branch is the only one."""
    w = make_world()
    set_hunger(w, 50, uhs=HUNGRY)
    assert texts(newuhs(w, "player", True, SeqRng())) == [
        "You are beginning to feel weak."
    ]
    assert you(w.hero).uhs == WEAK
    set_hunger(w, 44, uhs=HUNGRY)
    assert texts(newuhs(w, "player", True, SeqRng())) == ["You feel weak."]
    set_hunger(w, 44, uhs=HUNGRY)
    assert texts(newuhs(w, "player", False, SeqRng())) == ["You are still weak."]


def test_newuhs_no_message_without_state_change():
    """C: only the HUNGRY and WEAK arms of the switch speak (eat.c
    3473-3506), so a move inside one band (160 -> still NOT_HUNGRY)
    and the jump across 1000 (-> SATIATED) are silent."""
    w = make_world()
    set_hunger(w, 160, uhs=NOT_HUNGRY)
    assert newuhs(w, "player", True, SeqRng()) == []
    set_hunger(w, 1000, uhs=NOT_HUNGRY)
    assert texts(newuhs(w, "player", False, SeqRng())) == []
    assert you(w.hero).uhs == NOT_HUNGRY  # 1000 is not > 1000
    set_hunger(w, 1001, uhs=NOT_HUNGRY)
    assert texts(newuhs(w, "player", False, SeqRng())) == []
    assert you(w.hero).uhs == SATIATED


# ------------------------------------------------------------
# newuhs: the faint (C: the FAINTING branch)
# ------------------------------------------------------------


def test_newuhs_first_faint_needs_no_roll():
    """C: `if (u.uhs <= WEAK || rn2(20 - div) >= 19)` (eat.c 3421) --
    the left half fires the faint with no draw at all; div =
    sgn(h)*((abs(h)+5)/10) is 0 at h 0, so the duration is the full
    10 turns.  The faint block itself is gated on `!is_fainted() &&
    gm.multi >= 0`."""
    w = make_world()
    set_hunger(w, 0, uhs=WEAK)
    ev = newuhs(w, "player", True, SeqRng())
    assert texts(ev) == ["You faint from lack of food."]
    assert you(w.hero).uhs == FAINTED
    assert you(w.hero).fainted == 10


def test_newuhs_faint_duration_grows_with_the_deficit():
    """C: div = sgn(h) * ((abs(h) + 5) / 10) (eat.c 3417) -- negative
    for h < 0, so the deeper the deficit the LONGER the faint
    (duration = 10 - div, nomul(-duration))."""
    w = make_world()
    set_hunger(w, -50, uhs=WEAK)  # div = -5 -> 10 - (-5) = 15
    newuhs(w, "player", True, SeqRng())
    assert you(w.hero).fainted == 15
    assert you(w.hero).uhs == FAINTED


def test_newuhs_faint_roll_path():
    """C: `rn2(20 - div) >= 19` (eat.c 3421).  div -2 widens the roll
    to rn2(22), whose 19/20/21 all faint -- 3 chances in 22, not 1.
    SeqRng(19) is rn2(22) == 19; anything below 19 falls through to the
    starvation elif, which does not fire at h -20."""
    w = make_world()
    set_hunger(w, -20, uhs=FAINTING)  # div -2 -> rn2(22)
    newuhs(w, "player", True, SeqRng(19))
    assert you(w.hero).uhs == FAINTED
    assert you(w.hero).fainted == 12  # 10 - (-2)
    set_hunger(w, -20, uhs=FAINTING)
    assert newuhs(w, "player", True, SeqRng(18)) == []
    assert you(w.hero).uhs == FAINTING
    assert you(w.hero).fainted == 0


def test_newuhs_fainted_stays_fainted():
    """C: is_fainted() forces newhs = FAINTED (eat.c 3419-3420) and the
    faint block below is then skipped by its own `!is_fainted()` guard,
    so even a SUCCEEDING roll (SeqRng(19) is rn2(22) == 19) neither
    re-messages nor extends the counter."""
    w = make_world()
    set_hunger(w, -20, uhs=FAINTED, fainted=7)
    assert newuhs(w, "player", True, SeqRng(19)) == []
    assert you(w.hero).uhs == FAINTED
    assert you(w.hero).fainted == 7


def test_newuhs_starvation():
    """C: `else if (u.uhunger < -(100 + 10 * ACURR(A_CON)))` -- the
    ELIF of the faint condition (eat.c 3442-3452): u.uhs = STARVED,
    "You die from starvation.", done(STARVING) with killer
    "starvation".  CON 12 -> floor -220 (strict <), so -221 dies -- but
    only after the faint roll failed (rn2(42) == 1 here)."""
    # the hero is POLYMORPHED: the polymorph wave's decision-6 arm
    # rehumanizes a form-death at 1 hp, so the human death path is
    # pinned through the form (PLAN-POLYMORPH.md).
    w = make_world(hero=make_hero_poly(hp=25))
    set_hunger(w, -221, uhs=FAINTING)  # div -22 -> rn2(42)
    ev = newuhs(w, "player", True, SeqRng(1))
    # the form-death rehumanizes (decision 6): the starvation line
    # rides, then the rehumanize's two lines; the hero survives at 1.
    assert texts(ev) == [
        "You die from starvation.",
        "You die...",
        "Your old form was not healthy enough to survive.",
        "You return to human form!",
    ]
    assert you(w.hero).uhs == STARVED
    assert w.hero.alive and w.hero.hp == 1
    deaths = [e for e in ev if isinstance(e, DeathEvent)]
    assert len(deaths) == 1 and deaths[0].by == "starvation"


def test_newuhs_starvation_floor_reads_the_current_con():
    """C: ACURR(A_CON) -- a worn +1 constitution ring moves the floor
    from -220 to -230, so -221 no longer kills."""
    w = make_world()
    wear(w, make_ring(O.RIN_GAIN_CONSTITUTION, spe=1))
    assert current_ability(w.hero, "con") == 13
    set_hunger(w, -221, uhs=FAINTING)
    assert newuhs(w, "player", True, SeqRng(1)) == []
    assert w.hero.alive
    assert you(w.hero).uhs == FAINTING


def test_newuhs_exhaustion_guard():
    """C: after a state change, `if ((Upolyd ? u.mh : u.uhp) < 1)` ->
    "You die from hunger and exhaustion.", killer "exhaustion",
    done(STARVING) (eat.c 3510-3516).  The hero only reaches it here on
    an inconsistent hp 0; the port records the death as STARVED."""
    w = make_world()
    set_hunger(w, 44, uhs=HUNGRY)
    w.hero.hp = 0  # inconsistent state, for the guard
    ev = newuhs(w, "player", True, SeqRng())
    assert texts(ev) == ["You feel weak.", "You die from hunger and exhaustion."]
    assert you(w.hero).uhs == STARVED  # the port's death bookkeeping


# ------------------------------------------------------------
# the faint countdown (rules.tick_actor + the step gate)
# ------------------------------------------------------------


def test_tick_actor_faint_countdown():
    """The faint countdown (C: nomul(-duration) plus gn.nomovemsg =
    "You regain consciousness." and ga.afternmv = unfaint, eat.c
    3428-3434): when the counter runs out the line is printed and
    unfaint() runs `if (u.uhs > FAINTING) u.uhs = FAINTING` -- a
    deep-deficit FAINTED hero drops only to FAINTING, and the next
    newuhs re-faints him if the rolls say so."""
    w = make_world()
    set_hunger(w, 0, uhs=FAINTED, fainted=2)
    assert tick_actor(w, "player", SeqRng()) == []
    assert you(w.hero).fainted == 1
    assert you(w.hero).uhs == FAINTED
    ev = tick_actor(w, "player", SeqRng())
    assert texts(ev) == ["You regain consciousness."]
    assert you(w.hero).fainted == 0
    # C: unfaint() -- if (u.uhs > FAINTING) u.uhs = FAINTING
    assert you(w.hero).uhs == FAINTING


def test_step_fainted_hero_takes_no_action():
    w = make_world()
    set_hunger(w, 0, uhs=FAINTED, fainted=5)
    # the fainted metabolism draw (rn2(10) = 9: nonzero, so the
    # slow-metabolism decrement is skipped), then newuhs' faint roll
    # (rn2(20) = 1: below 19, so no re-faint).  No accessorytime draw:
    # the bare hero has nothing that could burn (a port decision -- C
    # rolls rn2(20) unconditionally, eat.c 3196).  The bare hero has no
    # monsters, so the end-of-turn movement ration (Wave 63) draws
    # NOTHING.
    ev = step(w, MoveCommand(1, 0), SeqRng(9, 1))
    assert w.hero.pos == (6, 4)
    assert you(w.hero).fainted == 4  # the tick, not the action, moved it
    assert you(w.hero).uhunger == 0
    assert ev == []


def test_step_fainted_hero_recovers_and_acts():
    """C: the faint's nomul ends DURING the round (afternmv) -- the
    recovery round is a no-action round, the action resumes the round
    after (the gate is computed before the tick)."""
    w = make_world()
    set_hunger(w, 0, uhs=FAINTED, fainted=1)
    # the faint roll (1: the faint does not re-fire) -- the counter
    # hit 0 in tick_actor, so the metabolism draw is not made
    ev = step(w, MoveCommand(1, 0), SeqRng(1))
    assert texts(ev) == ["You regain consciousness."]
    assert w.hero.pos == (6, 4)  # the recovery round is a pass
    assert you(w.hero).uhs == FAINTING
    assert you(w.hero).uhunger == -1  # the ticker ran this round
    ev = step(w, MoveCommand(1, 0), SeqRng(1))
    assert w.hero.pos == (7, 4)  # the gate opened
    assert you(w.hero).uhunger == -2


# ------------------------------------------------------------
# tick_hunger (C: gethungry) -- the main decrement
# ------------------------------------------------------------


def test_tick_hunger_bare_hero_costs_one_and_no_draws():
    """The house zero-draw path (PLAN-HUNGER.md decision 4): no
    intrinsics, no worn ring / amulet, no carried real Amulet -> the
    accessory draw is skipped; the bare SeqRng proves it.  C's
    gethungry rolls `accessorytime = rn2(20)` unconditionally
    (eat.c 3196) and then finds nothing to burn; the port draws only
    when something can burn."""
    w = make_world()
    set_hunger(w, 900)
    assert tick_hunger(w, "player", SeqRng()) == []
    assert you(w.hero).uhunger == 899


def test_tick_hunger_dead_hero_is_skipped():
    """C's own early-outs are `u.uinvulnerable || iflags.debug_hunger`
    (eat.c 3172); a dead hero never reaches gethungry because the main
    loop has already ended the game.  The alive check is the port's
    equivalent guard."""
    w = make_world()
    set_hunger(w, 900)
    w.hero.alive = False
    assert tick_hunger(w, "player", SeqRng()) == []
    assert you(w.hero).uhunger == 900


def test_tick_hunger_fainted_slow_metabolism():
    """C: `(!Unaware || !rn2(10))` (eat.c 3179) -- Unaware needs
    gm.multi < 0, so the rn2(10) is drawn only while fainted/asleep,
    and only a ZERO draw lets the decrement through (1 turn in 10)."""
    w = make_world()
    set_hunger(w, 900, fainted=5)
    tick_hunger(w, "player", SeqRng(0))
    assert you(w.hero).uhunger == 899
    set_hunger(w, 900, fainted=5)
    tick_hunger(w, "player", SeqRng(9))
    assert you(w.hero).uhunger == 900


# ------------------------------------------------------------
# tick_hunger -- the accessory branches (the even cases 0/4/8/12/16)
# ------------------------------------------------------------


def test_tick_hunger_odd_regeneration():
    """C: accessorytime = rn2(20) and the ODD half burns the
    REGENERATION property (eat.c 3197-3203); the even half does not
    look at it at all."""
    w = make_world()
    you(w.hero).intrinsics = {Prop.REGENERATION}
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(1))  # accessorytime 1 (odd)
    assert you(w.hero).uhunger == 898
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(4))  # accessorytime 4 (even)
    assert you(w.hero).uhunger == 899


def test_tick_hunger_odd_encumbrance_burn():
    """C: the odd half ALSO burns when the hero is burdened --
    `near_capacity() > SLT_ENCUMBER` (eat.c 3202-3203), a SEPARATE
    decrement from the regeneration one (PLAN-INVENT D closed the
    "no encumbrance" simplification).  Overloaded (level 5) on an odd
    accessorytime: the ordinary decrement plus the encumbered burn."""
    w = make_world()
    w.hero.inventory.append(
        Item(
            id="lump",
            otype=ObjectType.FOOD,
            name="lump",
            owt=100000,
            carrier="player",
        )
    )
    w.items["lump"] = w.hero.inventory[-1]
    from core.invent import near_capacity

    assert near_capacity(w.hero) > 1  # the fixture is overloaded
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(1))  # accessorytime 1 (odd)
    assert you(w.hero).uhunger == 898  # ordinary -1, encumbered -1
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(4))  # accessorytime 4 (even): no burn
    assert you(w.hero).uhunger == 899


def test_tick_hunger_even_hunger_property():
    """C: the even half burns the Hunger property (dragon skins,
    eat.c 3205-3206) -- the ported intrinsics-only read
    (PLAN-HUNGER.md 5.2)."""
    w = make_world()
    you(w.hero).intrinsics = {Prop.HUNGER}
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(4))  # accessorytime 4 (even)
    assert you(w.hero).uhunger == 898
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(1))  # accessorytime 1 (odd)
    assert you(w.hero).uhunger == 899


def test_tick_hunger_even_conflict_property():
    """C: Conflict burns in the even half BEFORE the case switch
    (eat.c 3207-3209), so any even accessorytime costs a point -- 6
    lands on the switch's `default:` arm, which does nothing."""
    w = make_world()
    you(w.hero).intrinsics = {Prop.CONFLICT}
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(6))  # accessorytime 6 (even)
    assert you(w.hero).uhunger == 898


def test_tick_hunger_case0_slow_digestion_armor():
    """C case 0 (eat.c 3229-3241): slow digestion that does NOT come
    from a ring of slow digestion (worn white dragon scales / mail)
    burns the turn.  Slow_digestion also suppresses the ORDINARY
    decrement (eat.c 3183), so the intrinsic case loses exactly one
    point (the armor-case burn) and not two."""
    w = make_world()
    you(w.hero).intrinsics = {Prop.SLOW_DIGESTION}
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(0))  # accessorytime 0
    assert you(w.hero).uhunger == 899
    # the ring of slow digestion suppresses the armor case AND the
    # ordinary decrement (C: the uleft / uright RIN_SLOW_DIGESTION
    # check at 3238-3239 and Slow_digestion at 3183), so nothing at all
    # is burnt this turn
    you(w.hero).intrinsics = set()
    wear(w, make_ring(O.RIN_SLOW_DIGESTION, mask=W_RINGL))
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(0))
    assert you(w.hero).uhunger == 900


def test_tick_hunger_case4_left_ring():
    """C case 4 (eat.c 3242-3260): the worn left ring burns if its spe
    is nonzero, or its type is not oc_charged, or it is the hero's only
    source of protection; MEAT_RING is excepted.

    The last clause is a port simplification (PLAN-HUNGER.md 4): C also
    charges a lone +0 RIN_PROTECTION (`(EProtection & ~W_RINGL) == 0`),
    which a hero with no other protection source always satisfies."""
    w = make_world()
    wear(w, make_ring(O.RIN_PROTECTION, spe=1, mask=W_RINGL))
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(4))  # accessorytime 4
    assert you(w.hero).uhunger == 898
    # a +0 charged ring does nothing (the ported condition; C would
    # charge it as the only protection source)
    w = make_world()
    wear(w, make_ring(O.RIN_PROTECTION, spe=0, mask=W_RINGL))
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(4))
    assert you(w.hero).uhunger == 899
    # a worn meat ring never burns (5.0: no hunger penalty)
    w = make_world()
    wear(w, make_ring(O.MEAT_RING, mask=W_RINGL))
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(4))
    assert you(w.hero).uhunger == 899


def test_tick_hunger_case8_worn_amulet():
    """C case 8 (eat.c 3261-3264): the worn amulet burns, a FAKE amulet
    never (5.0: a worn cheap plastic imitation is free)."""
    w = make_world()
    wear(w, make_amulet(O.AMULET_OF_YENDOR, mask=W_AMUL))
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(8))  # accessorytime 8
    assert you(w.hero).uhunger == 898
    w = make_world()
    wear(w, make_amulet(O.FAKE_AMULET_OF_YENDOR, mask=W_AMUL))
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(8))
    assert you(w.hero).uhunger == 899


def test_tick_hunger_case12_right_ring():
    """C case 12 (eat.c 3265-3272): the right hand's mirror of case 4
    (MEAT_RING excepted, the lone +0 RIN_PROTECTION clause dropped like
    the left hand's)."""
    w = make_world()
    wear(w, make_ring(O.RIN_PROTECTION, spe=1, mask=W_RINGR))
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(12))  # accessorytime 12
    assert you(w.hero).uhunger == 898


def test_tick_hunger_case16_carried_real_amulet():
    """C case 16 (eat.c 3273-3276): `u.uhave.amulet` -- POSSESSING the
    real Amulet burns on top of wearing one (case 8), which is why C's
    comment speaks of a double penalty."""
    w = make_world()
    am = make_amulet(O.AMULET_OF_YENDOR, mask=0)
    am.carrier = "player"
    w.items[am.id] = am
    w.hero.inventory.append(am)
    set_hunger(w, 900)
    tick_hunger(w, "player", SeqRng(16))  # accessorytime 16
    assert you(w.hero).uhunger == 898


# ------------------------------------------------------------
# lesshungry / morehungry / choke
# ------------------------------------------------------------


def test_lesshungry_rises_the_gauge():
    """C: lesshungry(num) (eat.c 3294-3338) adds num, then chokes at
    2000 or warns at 1500 else; the newuhs(FALSE) at the end reports a
    whole-meal verdict, and NOT_HUNGRY is silent."""
    w = make_world()
    set_hunger(w, 150, uhs=HUNGRY)
    ev = lesshungry(w, "player", 100, SeqRng())
    assert texts(ev) == []  # HUNGRY->NOT_HUNGRY: no line
    assert you(w.hero).uhunger == 250
    assert you(w.hero).uhs == NOT_HUNGRY


def test_lesshungry_fullwarn_line():
    """C: the `u.uhunger >= 1500 && !Hunger` line (eat.c 3315-3335),
    once per meal (victual.fullwarn); it also sets gn.nomovemsg =
    "You're finally finished." and, when the hero is not mid-meal,
    gm.multi = -2 -- so a 1500-line stops the character for a round.
    The Hunger property suppresses it entirely."""
    w = make_world()
    set_hunger(w, 1400)
    ev = lesshungry(w, "player", 300, SeqRng())
    assert texts(ev) == ["You're having a hard time getting all of it down."]
    assert you(w.hero).uhunger == 1700
    you(w.hero).intrinsics = {Prop.HUNGER}
    set_hunger(w, 1400)
    assert texts(lesshungry(w, "player", 300, SeqRng())) == []


def test_lesshungry_choke_survives_one_in_twenty():
    """C: >=2000 chokes when the pre-meal state was SATIATED; the
    `!rn2(20)` survive roll is 1 in 20 (a ZERO draw) -- vomit +
    morehungry(1000).  With the Hunger property C skips the roll
    altogether and drops the gauge to 60 instead (morehungry(Hunger ?
    u.uhunger - 60 : 1000))."""
    w = make_world()
    set_hunger(w, 1950, uhs=SATIATED)
    ev = lesshungry(w, "player", 50, SeqRng(0))
    assert texts(ev) == ["You stuff yourself and then vomit voluminously."]
    assert you(w.hero).uhunger == 1000  # 2000 - 1000
    assert you(w.hero).uhs == NOT_HUNGRY  # 1000 is not > 1000
    assert w.hero.alive


def test_lesshungry_choke_dies_nineteen_in_twenty():
    """C: the else branch (eat.c 267-287) -- any NONZERO rn2(20) chokes,
    so choking is fatal 19 times in 20 unless the hero is Breathless or
    has the Hunger property."""
    w = make_world(hero=make_hero_poly(hp=25))
    set_hunger(w, 1950, uhs=SATIATED)
    ev = lesshungry(w, "player", 50, SeqRng(2))
    # C: choke(0) -- no food pointer -> "You choke over it."; the
    # form-death rehumanizes (decision 6) after the death lines.
    assert texts(ev) == [
        "You choke over it.",
        "You die...",
        "You die...",
        "Your old form was not healthy enough to survive.",
        "You return to human form!",
    ]
    assert w.hero.alive and w.hero.hp == 1
    assert you(w.hero).uhs == SATIATED


def test_choke_needs_the_satiated_pre_meal_state():
    """C: two gates.  lesshungry only calls choke() when the meal began
    SATIATED (`victual.canchoke`, eat.c 3082/3302), and choke() itself
    returns early on `u.uhs != SATIATED` (eat.c 248-250) -- a
    NOT_HUNGRY hero at 2000 is merely satiated, not choking."""
    w = make_world()
    set_hunger(w, 1950, uhs=NOT_HUNGRY)
    ev = lesshungry(w, "player", 50, SeqRng())
    assert ev == []
    assert you(w.hero).uhunger == 2000
    assert you(w.hero).uhs == SATIATED


def test_morehungry_drops_the_gauge():
    """C: morehungry(num) -- after vomiting / feats of magic.  The
    fall from 200 to -800 is a first faint (uhs NOT_HUNGRY <= WEAK,
    no roll); div = sgn(-800) * ((800 + 5) / 10) = -80 -> 90 turns."""
    w = make_world()
    set_hunger(w, 200)
    ev = morehungry(w, "player", 1000, SeqRng())
    assert texts(ev) == ["You faint from lack of food."]
    assert you(w.hero).uhunger == -800
    assert you(w.hero).uhs == FAINTED
    assert you(w.hero).fainted == 90


# ------------------------------------------------------------
# eat_food (C: the doeat food subset)
# ------------------------------------------------------------


def test_eat_food_not_carried():
    """The command names the item, like ReadCommand, so a missing id is
    simply refused.  (C has no such message: doeat -> floorfood() either
    offers the floor and pack items through getobj or says "You don't
    have anything to eat.", so the wording here is the port's.)"""
    w = make_world()
    ev = eat_food(w, "player", "nope", SeqRng())
    assert texts(ev) == ["You don't have such food."]


def test_eat_food_floor_item_rejected():
    """C: floorfood() selection is unported (the command names the
    item, like ReadCommand); a floor item is simply not found."""
    w = make_world()
    ap = make_food(O.APPLE)
    ap.carrier = None
    ap.pos = (3, 3)
    w.items[ap.id] = ap
    ev = eat_food(w, "player", ap.id, SeqRng())
    assert texts(ev) == ["You don't have such food."]
    assert ap.pos == (3, 3)  # untouched


def test_eat_nonfood_refused():
    """C: is_edible() -> "You cannot eat that!" (the fixed-human
    subset: the FOOD_CLASS test)."""
    w = make_world()
    sw = sword()
    sw.carrier = "player"
    w.items[sw.id] = sw
    w.hero.inventory.append(sw)
    ev = eat_food(w, "player", sw.id, SeqRng())
    assert texts(ev) == ["You cannot eat that!"]
    assert sw in w.hero.inventory


def test_eat_worn_item_refused():
    """C: the worn-food refusal, `(otmp->owornmask & (W_ARMOR | W_TOOL |
    W_AMUL | W_SADDLE)) != 0` -> "You can't eat something you're
    wearing." (eat.c 2872-2876).  C checks is_edible() FIRST, so only an
    edible worn thing gets this line; rings (W_RING) are deliberately
    let through -- pyhack has no saddles, so W_SADDLE is the one bit the
    port drops."""
    w = make_world()
    ap = make_food(O.APPLE, owornmask=W_TOOL)
    add_food(w, ap)
    ev = eat_food(w, "player", ap.id, SeqRng())
    assert texts(ev) == ["You can't eat something you're wearing."]
    assert ap in w.hero.inventory
    assert you(w.hero).uhunger == 900


def test_eat_apple_delicious():
    """C: the give_feedback default (eat.c 2209-2217) -- the whole item,
    full nutrition (apple 50, oc_delay 1), one turn (the one-turn meal,
    PLAN-HUNGER.md decision 5).

    Note that the UNIX build of C never reaches give_feedback for a
    plain apple or pear: `#ifdef UNIX` prints the "Core dumped." easter
    egg first (eat.c 2192-2207).  The port keeps the rule-relevant
    give_feedback line instead."""
    w = make_world()
    ap = add_food(w, make_food(O.APPLE))
    ev = eat_food(w, "player", ap.id, SeqRng())
    assert texts(ev) == ["This apple is delicious!"]
    assert you(w.hero).uhunger == 950
    assert ap not in w.hero.inventory
    assert w.items.get(ap.id) is None
    assert_item_locations(w)


def test_eat_cursed_food_terrible():
    """C: the cursed half of give_feedback ("This %s is terrible!").

    Doeat never lets a cursed food get there, though: `otmp->cursed ||`
    is the first half of the rotten-food test (eat.c 3032-3041), so a
    cursed apple is eaten as ROTTEN food -- "Blecch!  Rotten food!",
    three reaction rolls (rn2(4) dizziness / rn2(4) blindness / rn2(3)
    unconsciousness), oeaten halved by consume_oeaten, and no meal
    starts that turn.  Only a cursed FORTUNE_COOKIE skips the rotten
    path and reaches this line.  pyhack does not model rotten food, so
    it takes give_feedback directly, at the full nutrition."""
    w = make_world()
    ap = add_food(w, make_food(O.APPLE, cursed=True))
    ev = eat_food(w, "player", ap.id, SeqRng())
    assert texts(ev) == ["This apple is terrible!"]
    assert you(w.hero).uhunger == 950


def test_eat_bland_rations():
    """C: the CRAM / K / C ration half of give_feedback, the meal as
    the C occupation (PLAN-OCCUPATION.md): the K / C rations are the
    delay 1 one-bite pieces (unchanged behaviour); the CRAM ration
    (delay 3, nutrition 600) eats its first bite (200) on the command
    turn and the rest runs as the occupation."""
    for otyp in (O.CRAM_RATION, O.K_RATION, O.C_RATION):
        w = make_world()
        r = add_food(w, make_food(otyp))
        set_hunger(w, 200)
        ev = eat_food(w, "player", r.id, SeqRng())
        assert texts(ev) == [f"This {object_type(otyp).name} is bland."], otyp
        if otyp == O.CRAM_RATION:
            assert you(w.hero).uhunger == 400  # 200 + 600/3
            assert r.oeaten == 200
            assert w.occupation is not None
        else:
            assert you(w.hero).uhunger == 200 + object_type(otyp).nutrition
            assert r not in w.hero.inventory
            assert w.occupation is None


def test_eat_food_ration_tiers():
    """C: the FOOD_RATION cases of fprefx (nutrition 800, eat.c
    2124-2135): the <= 200 / < 700 / else split, on the pre-meal
    gauge.  The meal is the C occupation: reqtime = oc_delay 5,
    nmod = -800/5, so the first bite is 160 on the command turn and
    the rest one per round -- the fullwarning line (>= 1500) is
    crossed only by the LAST bite of the 800-start meal.

    C spends one more round than this test does: eatfood()'s last bite
    (`usedtime <= reqtime`) only returns "still busy", and the
    "You finish eating ..." line comes on the round after
    (eat.c 538-545).  The port finishes on the final bite."""
    from core.occupation import run_occupation

    w = make_world()
    r = add_food(w, make_food(O.FOOD_RATION))
    set_hunger(w, 200)
    ev = eat_food(w, "player", r.id, SeqRng())
    assert texts(ev) == ["This food really hits the spot!"]
    assert you(w.hero).uhunger == 360  # 200 + 160
    w = make_world()
    r = add_food(w, make_food(O.FOOD_RATION))
    set_hunger(w, 500)
    ev = eat_food(w, "player", r.id, SeqRng())
    assert texts(ev) == ["This satiates your stomach!"]
    assert you(w.hero).uhunger == 660  # 500 + 160
    w = make_world()
    r = add_food(w, make_food(O.FOOD_RATION))
    set_hunger(w, 800)
    ev = eat_food(w, "player", r.id, SeqRng())
    # above 700: no fprefx feedback; the first bite lands at 960
    assert texts(ev) == []
    assert you(w.hero).uhunger == 960
    for _ in range(3):
        ev = run_occupation(w, SeqRng())
        assert texts(ev) == []
    ev = run_occupation(w, SeqRng())
    # the last bite (1440 -> 1600) crosses the 1500 fullwarning line
    assert texts(ev) == [
        "You're having a hard time getting all of it down.",
        "You finish eating the food ration.",
    ]
    assert you(w.hero).uhunger == 1600


def test_eat_tripe_ration():
    """C: the human (non-carnivorous, humanoid) branch of fprefx
    (eat.c 2142-2151) -- "Yak - dog food!", a free more_experienced(1,
    0), and then `if (rn2(2) && !CANNIBAL_ALLOWED())` a bout of
    vomiting.  The tripe ration (delay 2, nutrition 200) is the first
    multi-bite piece of the demo kit: first bite 100 on the command
    turn, the rest as the occupation.  The port draws nothing here, so
    the vomiting roll is not modelled."""
    from core.occupation import run_occupation

    w = make_world()
    t = add_food(w, make_food(O.TRIPE_RATION))
    ev = eat_food(w, "player", t.id, SeqRng())
    assert texts(ev) == ["Yak - dog food!"]
    assert you(w.hero).uhunger == 1000  # 900 + 100
    assert t.oeaten == 100
    assert w.occupation is not None
    ev = run_occupation(w, SeqRng())
    assert texts(ev) == ["You finish eating the tripe ration."]
    assert you(w.hero).uhunger == 1100  # 900 + 200


def test_eat_melon_nutrition():
    w = make_world()
    m = add_food(w, make_food(O.MELON))
    eat_food(w, "player", m.id, SeqRng())
    assert you(w.hero).uhunger == 1000  # 900 + 100


def test_eat_food_choke_says_food():
    """C: choke() with the food -- "choke over your <foodword>", and
    foodword is the flat class word "food" for every FOOD_CLASS item
    (not the food's name)."""
    w = make_world(hero=make_hero_poly(hp=25))
    ap = add_food(w, make_food(O.APPLE))
    set_hunger(w, 1950, uhs=SATIATED)
    ev = eat_food(w, "player", ap.id, SeqRng(2))
    # the form-death rehumanizes (decision 6) after the death lines.
    assert texts(ev) == [
        "This apple is delicious!",
        "You choke over your food.",
        "You die...",
        "You die...",
        "Your old form was not healthy enough to survive.",
        "You return to human form!",
    ]
    assert w.hero.alive and w.hero.hp == 1


# ------------------------------------------------------------
# the spell-casting gate (C: spelleffects_check)
# ------------------------------------------------------------


def _book_world():
    w = make_world()
    you(w.hero).uen = 20
    you(w.hero).uenmax = 20
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name="book of healing",
        otyp=O.SPE_HEALING.value,
        oclass=ObjClass.SPBOOK.value,
        spe=5,
        spell_type=SpellType.HEALING,
        carrier="player",
    )
    w.items[book.id] = book
    w.hero.inventory.append(book)
    return w, book


def test_cast_too_hungry_refused():
    """C: `u.uhunger <= 10` -> the refusal, no time, no draw, no
    energy, no page (the SPE_DETECT_FOOD exception is irrelevant)."""
    w, book = _book_world()
    you(w.hero).uhunger = 10
    ev = cast_spell(w, "player", book.id, None, SeqRng())
    assert texts(ev) == ["You are too hungry to cast that spell."]
    assert book.spe == 5
    assert you(w.hero).uen == 20


def test_cast_at_11_hunger_is_allowed():
    """The gate is C's `u.uhunger <= 10` (spell.c 1271), so 11 casts.

    C then CHARGES the cast: `hungr = energy * 2`, halved for a Wizard
    with INT 15, floored at `u.uhunger - 3`, and spent through
    morehungry() (spell.c 1321-1368) -- 11 would become 6 here.  The
    port does not model the casting hunger yet, which is why the gauge
    is asserted unchanged (a known gap, not a rule)."""
    w, book = _book_world()
    you(w.hero).uhunger = 11
    ev = cast_spell(w, "player", book.id, None, SeqRng(1))  # success
    assert texts(ev)[0] == "You cast healing."
    assert book.spe == 4
    assert you(w.hero).uen == 15
    assert you(w.hero).uhunger == 11


# ------------------------------------------------------------
# the step() wiring
# ------------------------------------------------------------


def test_step_wires_eat_command():
    """The tick runs before the action (the hero phase order), so the
    meal lands on 899, not 900."""
    w = make_world()
    ap = add_food(w, make_food(O.APPLE))
    ev = step(w, EatCommand(ap.id), SeqRng())
    assert you(w.hero).uhunger == 949
    assert ap not in w.hero.inventory
    assert w.items.get(ap.id) is None
    assert w.turn == 1
    assert any(
        isinstance(e, MessageEvent) and e.text == "This apple is delicious!" for e in ev
    )


def test_step_ticks_hunger_every_turn():
    """C: gethungry() from the main loop -- once per round, in the
    hero phase, zero draws for the bare hero (the seeded suite stays
    put)."""
    w = make_world()
    set_hunger(w, 900)
    step(w, EatCommand("nope"), SeqRng())
    assert you(w.hero).uhunger == 899
    assert you(w.hero).uhs == NOT_HUNGRY


def test_step_fainted_hero_starves_if_not_fed():
    """The faint deepens while fainted (the ticker runs under the
    gate): the CON 12 floor is -220 (the C strict <), the metabolism
    rolls succeed (a ZERO draw each round), the faint rolls fail (1)."""
    w = make_world(hero=make_hero_poly(hp=25))
    set_hunger(w, -219, uhs=FAINTED, fainted=100)
    # metabolism (rn2(10) = 0: decrement) + the faint roll (1: fail);
    # -220 is not < -220, so the hero survives this round
    ev = step(w, MoveCommand(1, 0), SeqRng(0, 1))
    assert w.hero.alive
    assert you(w.hero).uhunger == -220
    assert texts(ev) == []
    # one point deeper: -221 < -220, the starvation elif fires
    ev = step(w, MoveCommand(1, 0), SeqRng(0, 1))
    # the form-death rehumanizes (decision 6) after the death lines.
    assert texts(ev) == [
        "You die from starvation.",
        "You die...",
        "Your old form was not healthy enough to survive.",
        "You return to human form!",
    ]
    assert w.hero.alive and w.hero.hp == 1
    assert you(w.hero).uhs == STARVED


# ------------------------------------------------------------
# choke() directly (the C function with the food name)
# ------------------------------------------------------------


def test_choke_direct_survive_and_die():
    """C choke() with the food (eat.c 245-288): the `u.uhs != SATIATED`
    gate, the 1/20 survive roll (`!rn2(20)`, a ZERO draw) which calls
    morehungry(1000) -- the meal's own nutrition is not part of
    choke() -- and the death otherwise, whose killer is the food's
    killer_xname ("Choked on <the apple>") and whose message is
    "You choke over your food." (foodword() is the flat class word for
    every FOOD_CLASS item)."""
    w = make_world(hero=make_hero_poly(hp=25))
    set_hunger(w, 1950, uhs=SATIATED)
    ap = make_food(O.APPLE)
    ev = choke(w, "player", ap, SeqRng(0))
    assert texts(ev) == ["You stuff yourself and then vomit voluminously."]
    assert you(w.hero).uhunger == 950  # 1950 - 1000
    assert you(w.hero).uhs == NOT_HUNGRY
    w = make_world(hero=make_hero_poly(hp=25))
    set_hunger(w, 1950, uhs=SATIATED)
    ev = choke(w, "player", ap, SeqRng(13))
    # the form-death rehumanizes (decision 6) after the death lines.
    assert texts(ev) == [
        "You choke over your food.",
        "You die...",
        "You die...",
        "Your old form was not healthy enough to survive.",
        "You return to human form!",
    ]
    assert w.hero.alive and w.hero.hp == 1
