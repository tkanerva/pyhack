"""Wave 266 pins -- the thrown-DAGGER poison premise + the +2 to-hit.

The HANDOFF §5 pick (a): the non-ammo side of the Wave-264 wiring.

C's ground truth, both halves:

- the poison gate is inside the ``thrown == HMON_THROWN`` arm of
  ``hmon_hitmon_weapon_melee`` (uhitm.c 1048-1063): ``is_ammo(obj) ||
  is_missile(obj)`` must ALSO hold -- a dagger (a positive-subtyp
  blade) is neither ammo nor a missile, so even a THROWN poisoned
  dagger never sets ``ispoisoned``; the melee swing never reaches the
  gate at all (its ``hmd.thrown`` is HMON_MELEE).  The Wave-260 fact:
  ``is_poisonable``'s band is the shuriken..bow SKILL band (the
  thrown / launched weapons); the dagger is OUTSIDE it, so C's ``&&``
  short-circuits and even a hand-set ``opoisoned`` stays unspent.
- the +2: ``thitmonst``'s thrown non-ammo arm (dothrow.c 2239-2249):
  ``else if (throwing_weapon(obj)) tmp += 2`` -- a weapon MEANT to be
  thrown.  The dagger qualifies (a blade that is not a sword and
  whose ``oc_dir`` has the PIERCE bit); a wielded boulder does not
  (the ``obj == gt.thrownobj`` -2 arm, C 2244).  The +2 is observable
  through the dieroll: the throw at the sleeping goblin lands at
  threshold 14 (base -1 + level 1 + find_mac 10, the dex 12 ladder
  adds nothing, the distance 3 - 1 adds +2, omon_adj +3 -- the small
  target -1, the sleep +2, the dagger's table hit bonus +2; the +2
  throwing arm; weapon_hit_bonus(P_DAGGER) 0), so a dieroll of 15
  MISSES with the +2 and would HIT without it -- the mutation the pin
  catches.

Draw budgets (the tracer-measured shape, C's order):

- the throw: the dieroll rnd(20), the weapon die rnd(4) (the dagger's
  1d4 -- thrown WITHOUT its launcher, so hmon_hitmon_weapon's dispatch
  routes the dagger to the MELEE arm: dmgval reads wsdam 1d4), the
  exercise(A_DEX) rn2(19) (C 2267), the mulch chance rn2(4) -- C
  2046: ``chance = 3 + greatest_erosion - spe`` = 4 for a fresh
  dagger, and a dagger is NEITHER ammo NOR a missile, so
  ``should_mulch_missile`` returns FALSE WITHOUT THE DRAW (C 2038-2041
  -- the port's early return agrees): the dagger lands intact.
- the melee swing (the negative half): the dieroll rnd(20), the
  weapon die rnd(4), the exercise rn2(19), and the maybe-flee roll
  rn2(25) (C 625 -- preset 99: no flee; the goblin survives at 8 hp
  after the 1-damage hit, so the flee arm is read).
"""

from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjType, Skill
from core.throw import dothrow
from core.uhitm import uhitm
from conftest import (
    SeqRng,
    assert_item_locations,
    equip,
    make_map,
    make_monster,
    make_world,
)
from test_throw import _basic_skill, _item


def _poisoned_dagger_fixture():
    """The Wave-264 arrow fixture minus the launcher: a P_BASIC-dagger
    hero at (6, 4), a carried POISONED dagger (nothing wielded), one
    sleeping goblin (8 hp) at (7, 4), the wall at (10, 4)."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    dagger.opoisoned = True  # hand-set: the genesis roll is deferred (Wave 260)
    _basic_skill(w.hero, Skill.P_DAGGER)
    return w, dagger


def _wielded_poisoned_dagger_fixture():
    """The melee-swing half: the same hero, but the poisoned dagger is
    WIELDED and the goblin is AWAKE (a melee swing does not wake it)."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN]),),
    )
    dagger = equip(w, w.hero, _item(ObjType.DAGGER), wield=True)
    dagger.opoisoned = True
    _basic_skill(w.hero, Skill.P_DAGGER)
    return w, dagger


def test_a_thrown_poisoned_dagger_never_poisons():
    """THE NEGATIVE PROOF (the pick's premise): a thrown, hand-set-
    poisoned dagger hits for its bare 1d4 and the poison stays
    UNSPENT -- no consume lottery, no poison fork, no poison damage,
    ``opoisoned`` still True afterwards.

    The gate never opens: C 1048's ``thrown == HMON_THROWN`` IS true
    (the throw pipeline), but the same line's ``is_ammo(obj) ||
    is_missile(obj)`` is FALSE for a dagger (the Wave-260 fact: the
    poisonable band is the shuriken..bow skill band), so
    ``hmd.ispoisoned`` is never set and ``_hmon_hitmon_poison`` does
    not run.  Had the gate fired, the consume lottery rn2(10) would
    have drawn -- the budget below stops at the mulch arm and the
    leftover-probe would differ.

    The +2 to-hit (dothrow.c 2242-2243) rides the threshold: the
    dieroll 15 lands exactly ON the threshold 14 + 1 -- a HIT with the
    +2 (threshold 16, ``tmp >= dieroll``), a MISS without it (14 <
    15).  The mutation check: remove the +2 arm -> this test fails on
    the missing hit line.
    """
    w, dagger = _poisoned_dagger_fixture()
    goblin = w.actors["goblin_0"]
    rng = SeqRng(15, 1, 0, 1)
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, rng)
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert any("The dagger hits the Goblin" in t for t in texts), texts
    dmg = [
        (e.target, e.amount)
        for e in ev
        if isinstance(e, DamageEvent) and e.target == "goblin_0"
    ]
    assert len(dmg) == 1 and dmg[0][1] == 1  # the bare 1d4, NO poison bonus
    assert goblin.hp == 8 - 1
    # the poison is untouched: no consume lottery ran (C 1048-1063's
    # disjunct), opoisoned stays True
    assert dagger.opoisoned is True
    # the dagger is NOT ammo / missile -> should_mulch_missile's
    # FALSE comes WITHOUT the rn2(4) draw (C 2038-2041): the dagger
    # lands intact on the target's square
    assert dagger.id in w.items
    assert dagger.pos == (7, 4)
    assert_item_locations(w)


def test_a_melee_poisoned_dagger_swing_never_poisons():
    """The other side of C's ``thrown == HMON_THROWN`` conjunct: the
    MELEE swing of the SAME wielded poisoned dagger never even READS
    the poison gate (its ``hmd.thrown`` is HMON_MELEE) -- no poison
    damage, no consume lottery, ``opoisoned`` still True.

    The budget: the dieroll 12 (the hit: threshold 20 - 10 + 1 + 2 =
    13), the weapon die rnd(4) = 1, the exercise rn2(19) = 0, the
    maybe-flee rn2(25) = 99 (no flee; the goblin survives at 7 hp).
    The hit line is the port's melee verb shape ("You hit"), not the
    thrown "The dagger hits" shape -- the thrown / melee message arms
    agree with C (uhitm.c 1636-1660 vs zap.c 3570-3582).
    """
    w, dagger = _wielded_poisoned_dagger_fixture()
    goblin = w.actors["goblin_0"]
    # the trailing preset is the Wave-273 passive live-half rn2(3) gate
    ev = uhitm(w, "goblin_0", SeqRng(12, 1, 0, 99, 3))
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert any("You hit the Goblin" in t for t in texts), texts
    dmg = [
        (e.target, e.amount)
        for e in ev
        if isinstance(e, DamageEvent) and e.target == "goblin_0"
    ]
    assert len(dmg) == 1 and dmg[0][1] == 1  # the bare 1d4, NO poison bonus
    assert goblin.hp == 8 - 1
    assert dagger.opoisoned is True  # the consume lottery never ran
    assert_item_locations(w)
