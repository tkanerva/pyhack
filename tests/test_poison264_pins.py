"""Wave 264 pins -- the PUBLIC-API poisoned-throw wiring proof.

C's ground truth: the ``hmon(mon, obj, hmode, dieroll)`` calls of
dothrow.c 2263 / 2297 / 2309 / 2317 land in uhitm.c's hmon_hitmon, and
the poison gates live inside the ``thrown == HMON_THROWN`` arm
(uhitm.c 1048-1063) plus hmon_hitmon_poison (1509-1538) and the poison
message tails (1887-1921).

Wave 260 pinned the poison cluster through the PRIVATE
``_hmon_hitmon`` generator only -- no public entry reached the gate
(its docstring records exactly that).  Wave 262 wired the real
uhitm pipeline into ``thitmonst``'s hit arms and Wave 263 recovered
the driver conversion (the step.py double-apply fix + the
``_thitmonst`` event merge).  THIS wave pins the wiring from the
public API: a poisoned arrow thrown at a goblin through ``dothrow``
runs the whole real chain --

    dothrow -> throw_obj -> throwit -> thitmonst -> _hmon_thrown
      -> uhitm._hmon -> _hmon_hitmon -> the poison cluster

and the observable is C's: the consume lottery (nopoison = 10 for the
arrow's owt 1), the rn2(10) fork (the 1d6 bonus on the 9-in-10, the
poiskilled kill on the rare 1-in-10) and the "The poison was deadly..."
tail.

Draw budget (the tracer-measured shape, C's order):

  - the dieroll rnd(20) -- C 2208;
  - the weapon die rnd(6) -- the bow is WIELDED, so the thrown arrow
    takes the ammo_and_launcher arm and dmgval reads its wsdam 1d6
    (uhitm.c 1069-1092's dispatch: thrown WITH its launcher is the
    melee path; the 1d2 ranged arm is the without-launcher one);
  - the consume lottery rn2(nopoison=10) -- C 1520-1523;
  - the poison fork rn2(10) -- C 1534;
  - the rnd(6) poison bonus on the non-deadly arm -- C 1535;
  - the exercise(A_DEX) gain die rn2(19) -- C 2267 (it runs BEFORE
    the mulch arm -- the port reads C's line order);
  - the should_mulch_missile chance rn2(3) -- C 2278-2283.

The poiskilled kill's death-hook draws (the kill-XP level-up's newpw)
ride the driver's pump AFTER the producer's stream (the standing
Wave-260 note), so a kill pin's budget stops at the producer's last
draw.
"""

from core.commands import ThrowCommand
from core.events import DamageEvent
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjType, Skill
from core.step import step
from core.throw import dothrow
from conftest import (
    SeqRng,
    assert_item_locations,
    equip,
    make_map,
    make_monster,
    make_world,
)
from test_throw import _basic_skill, _item, _texts


def _poisoned_arrow_fixture(hero_skill: Skill = Skill.P_BOW):
    """The public-API poisoned-arrow fixture: a P_BASIC-bow hero at
    (6, 4), a wielded bow, a carried POISONED arrow, one sleeping
    goblin (8 hp) at (7, 4), the wall at (10, 4).

    The fixture shape is test_a_hit_arrow_is_used_up_by_should_mulch_
    missile's (the real command chain: dothrow -> throw_obj ->
    freeinv, so the arrow is out of the pack when thitmonst runs).
    """
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrow = equip(w, w.hero, _item(ObjType.ARROW))
    arrow.opoisoned = True  # hand-set: the genesis roll is deferred (Wave 260)
    _basic_skill(w.hero, hero_skill)
    return w, arrow


def test_a_public_poisoned_arrow_throw_lands_the_poison_cluster():
    """The choke-point proof (the Wave-263 pick (a)): the PUBLIC
    ``dothrow`` on a poisoned arrow reaches the uhitm poison cluster.

    The to-hit for this fixture is 16 (C's order: -1 base + level 1 +
    find_mac 10 = 10; the dex 12 ladder adds nothing; the distance
    3 - 1 adds +2; omon_adj +3 -- the small target -1, the sleep +2,
    the arrow's table hit bonus +2; the wielded-launcher skill term
    weapon_hit_bonus(P_BASIC) 0).  A die of 12 hits (the tracer's
    measured preset).

    The MEASURED stream (the Wave-263 Tracer, the draw order C's):
    dieroll 12, the weapon die 2 (the arrow's 1d6 -- the wielded
    launcher's melee-path dmgval), the consume
    lottery rn2(10) = 6 (kept -- ``opoisoned`` stays True), the poison
    fork rn2(10) = 8 (the 9-in-10 arm), the rnd(6) bonus 4, the
    exercise rn2(19) = 0, the mulch chance rn2(3) = 1 (BREAKS -- the
    arrow is used up, C 2281-2282).

    The applied amount: the arrow's 1d6 (2) + weapon_dam_bonus(P_BASIC)
    0 + the poison 1d6 (4) = 6.  C says "The arrow hits the Goblin"
    with exclam's "." (dmg <= 4) -- here 6, so the port renders the
    damage tail (the module docstring's standing note).

    The woken goblin is ADJACENT (the hero threw from the next square),
    so the monster phase runs mattacku before the end-of-turn refill
    ration (the Wave-263 pin shape) -- the presets continue: the
    to-hit die rnd(20+i) 0 (a HIT), the 1d4 claw 3, the ration rn2(12)
    0.
    """
    w, arrow = _poisoned_arrow_fixture()
    goblin = w.actors["goblin_0"]
    ev = dothrow(w, "player", arrow.id, 1, 0, 0, SeqRng(12, 2, 6, 8, 4, 0, 1))
    texts = _texts(ev)
    assert any("The arrow hits the Goblin" in t for t in texts)
    dmg = [e for e in ev if isinstance(e, DamageEvent) and e.target == "goblin_0"]
    assert len(dmg) == 1
    assert dmg[0].amount == 6  # 1d6(2) + 1d6 poison(4) + 0 skill bonus
    assert goblin.hp == 8 - 6
    # the consume lottery kept the poison (preset 6 of rn2(10))
    assert arrow.opoisoned is True
    # the mulch chance broke the arrow (rn2(3) = 1): C's obfree -- the
    # arrow is out of the pack and out of world.items (the standing
    # gone-flag contract of the mulch pin)
    assert arrow.id not in w.items
    assert_item_locations(w)

    # the step() wiring half: one turn through the command, the same
    # measured stream (the Wave-263 driver contract -- step appends the
    # driver's output directly, never re-wrapping it)
    w2, arrow2 = _poisoned_arrow_fixture()
    goblin2 = w2.actors["goblin_0"]
    ev2 = step(
        w2,
        ThrowCommand(arrow2.id, 1, 0, 0),
        SeqRng(12, 2, 6, 8, 4, 0, 1, 0, 3, 0),
    )
    assert any("The arrow hits the Goblin" in t for t in _texts(ev2))
    dmg2 = [e for e in ev2 if isinstance(e, DamageEvent) and e.target == "goblin_0"]
    assert len(dmg2) == 1 and dmg2[0].amount == 6
    assert goblin2.hp == 8 - 6
    assert arrow2.opoisoned is True
    assert w2.hero.hp == 25 - 3  # the woken adjacent goblin's claw
    assert_item_locations(w2)


def test_a_public_poisoned_arrow_kill_is_poiskilled():
    """The rare 1-in-10 arm through the public API (C 1536-1537 +
    1899-1903): the poison fork's ZERO sets poiskilled; the
    "The poison was deadly..." line rides the tail, and the kill tops
    the damage up to the monster's hp -- the goblin (8 hp) dies
    OUTRIGHT even though the weapon die alone (1) would not land.

    The MEASURED-shape budget: dieroll 12 (the hit), the weapon die 1,
    the consume rn2(10) = 5 (kept), the poison fork rn2(10) = 0 ->
    poiskilled (NO bonus draw), then the exercise die rn2(19) = 0
    (C 2267 runs even on a kill), then the mulch chance rn2(3) = 0
    (survives -- the arrow lands on the target's square).

    The goblin is ADJACENT and DEAD, so the monster phase never runs
    (a dead monster does not act).
    """
    w, arrow = _poisoned_arrow_fixture()
    goblin = w.actors["goblin_0"]
    ev = dothrow(w, "player", arrow.id, 1, 0, 0, SeqRng(12, 1, 5, 0, 0, 0))
    texts = _texts(ev)
    assert "The poison was deadly..." in texts
    assert not goblin.alive
    assert goblin.hp == 0
    dmg = [e for e in ev if isinstance(e, DamageEvent) and e.target == "goblin_0"]
    assert len(dmg) == 1
    assert dmg[0].amount == 8  # the top-up to the monster's hp (C 1902)
    # the consume lottery kept the poison (preset 5 of rn2(10)); the
    # mulch chance survived (preset 0) -- the arrow lands on the target
    assert arrow.opoisoned is True
    assert_item_locations(w)
