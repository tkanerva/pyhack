"""Wave 223: the item-destruction wave (core/destroy.py).

C ground truth, span by span:

- destroyable (zap.c 5627-5664): artifacts and the in-use lone item
  never burn; fire takes potions / scrolls / spellbooks / slime (never
  fire-magic rows); cold takes non-oil potions; lightning takes rings
  and wands (never shock-magic rows).
- maybe_destroy_item (zap.c 5812-5968): per-type die, per-unit
  `!rn2(3)` loss loop, destruction line, useup / m_useup, hero
  collateral damage.
- destroy_items (zap.c 5979-6111): the reservoir walk, the limit
  math, the levitation deferral.
- inventory_resistance_check (zap.c 5724-5732) / obj_resists.
- ignite_items (trap.c 7164-7175): a documented no-op here.
- burn_floor_objects (zap.c 4612-4670): floor scrolls / spellbooks /
  slime lose a random third of their units.

Every SeqRng carries a comment PER DRAW POSITION (the §4 house
rule).  `SeqRng.rn2` / `randint` return presets VERBATIM.
"""

from core.destroy import (
    burn_floor_objects,
    destroy_items,
    destroyable,
    disintegrate_mon,
    fire_damage,
    ignite_items,
    inventory_resistance_check,
    maybe_destroy_item,
    obj_resists,
)
from core.events import DamageEvent, MessageEvent
from core.objects import OBJECTS, ObjClass, ObjType, Prop, W_AMUL
from core.rules import run_effects
from core.types import Item, ObjectType
from core.zap import bz_m_wand
from conftest import SeqRng, make_hero, make_monster, make_world

OT = ObjType  # (E741-safe alias for the C objects table rows)

_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.RING): ObjectType.RING,
    int(ObjClass.POTION): ObjectType.POTION,
    int(ObjClass.SCROLL): ObjectType.SCROLL,
    int(ObjClass.SPBOOK): ObjectType.BOOK,
    int(ObjClass.WAND): ObjectType.WAND,
    int(ObjClass.FOOD): ObjectType.FOOD,
}


def _carry(w, otyp, id, quan=1, owornmask=0, carrier=None, oartifact=0, spe=0):
    """A runtime Item with the fine identity of table row `otyp`,
    carried by `carrier` (default: the hero)."""
    o = OBJECTS[otyp.value]
    carrier = carrier if carrier is not None else w.hero.id
    it = Item(
        id=id,
        otype=_COARSE.get(int(o.oclass), ObjectType.BOOK),
        name=o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        quan=quan,
        owornmask=owornmask,
        carrier=carrier,
        oartifact=oartifact,
        spe=spe,
    )
    w.actors[carrier].inventory.append(it)
    w.items[it.id] = it
    return it


def _floor(w, otyp, id, pos, quan=1):
    o = OBJECTS[otyp.value]
    it = Item(
        id=id,
        otype=_COARSE.get(int(o.oclass), ObjectType.BOOK),
        name=o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        quan=quan,
        pos=pos,
    )
    w.items[it.id] = it
    return it


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# destroyable (zap.c 5627-5664)
# ------------------------------------------------------------


def test_destroyable_fire_matrix():
    w = make_world()
    assert destroyable(_carry(w, OT.SCR_FIRE, "a"), 2) is False
    assert destroyable(_carry(w, OT.SPE_FIREBALL, "b"), 2) is False
    assert destroyable(_carry(w, OT.SCR_ENCHANT_WEAPON, "c"), 2) is True
    assert destroyable(_carry(w, OT.SPE_FIREBALL, "d"), 2) is False
    assert destroyable(_carry(w, OT.POT_OIL, "e"), 2) is True  # oil burns
    assert destroyable(_carry(w, OT.POT_WATER, "f"), 2) is True
    assert destroyable(_carry(w, OT.GLOB_OF_GREEN_SLIME, "g"), 2) is True
    assert destroyable(_carry(w, OT.DAGGER, "h"), 2) is False


def test_destroyable_cold_matrix():
    w = make_world()
    assert destroyable(_carry(w, OT.POT_WATER, "a"), 3) is True
    assert destroyable(_carry(w, OT.POT_OIL, "b"), 3) is False  # oil is the exception
    assert destroyable(_carry(w, OT.SCR_ENCHANT_WEAPON, "c"), 3) is False


def test_destroyable_elec_matrix():
    w = make_world()
    assert destroyable(_carry(w, OT.RIN_SHOCK_RESISTANCE, "a"), 6) is False
    assert destroyable(_carry(w, OT.WAN_LIGHTNING, "b"), 6) is False
    assert destroyable(_carry(w, OT.RIN_FIRE_RESISTANCE, "c"), 6) is True
    assert destroyable(_carry(w, OT.WAN_FIRE, "d"), 6) is True
    assert destroyable(_carry(w, OT.POT_WATER, "e"), 6) is False


def test_destroyable_artifact_and_in_use_lone_item():
    w = make_world()
    assert destroyable(_carry(w, OT.SCR_ENCHANT_WEAPON, "a", oartifact=1), 2) is False
    # a worn lone item is "in use" (the worn-mask stand-in)
    assert (
        destroyable(_carry(w, OT.SCR_ENCHANT_WEAPON, "b", owornmask=0x100), 2) is False
    )
    # a worn stack of two is NOT the lone-item arm
    assert (
        destroyable(_carry(w, OT.SCR_ENCHANT_WEAPON, "c", quan=2, owornmask=0x100), 2)
        is True
    )


# ------------------------------------------------------------
# destroy_items limit math (zap.c 6011-6022)
# ------------------------------------------------------------


def test_destroy_items_below_scale_returns_zero_without_a_pack_walk():
    """dmg_in 4: 4 // 5 = 0, remainder 4 > rn2(5) preset 0 -> limit 1;
    use a failing remainder (preset 4: 4 > 4 is False) to pin the
    early return -- the pack is untouched and NO further draws."""
    w = make_world(hero=make_hero(hp=30))
    _carry(w, OT.SCR_ENCHANT_WEAPON, "s1")
    val, ev = run_effects(w, destroy_items(w, w.hero, 2, 4, SeqRng(4)), SeqRng())
    assert val == 0 and ev == []
    assert len(w.hero.inventory) == 1


def test_destroy_items_zero_damage_spends_the_remainder_draw():
    """dmg_in 0: limit 0, remainder 0 > rn2(5) preset 0 is False."""
    w = make_world(hero=make_hero(hp=30))
    _carry(w, OT.SCR_ENCHANT_WEAPON, "s1")
    val, _ev = run_effects(w, destroy_items(w, w.hero, 2, 0, SeqRng(0)), SeqRng())
    assert val == 0


def test_destroy_items_reservoir_second_pick_uses_rn2_of_elig_stacks():
    """Two eligible stacks, limit 1 (dmg_in 5, remainder draw 0):
    the first pick is slot 0 (elig < limit); the second pick is
    rn2(1) preset 0 -> slot 0 again, OVERWRITING the first pick
    (the reservoir's last write wins).  The second stack burns."""
    w = make_world(hero=make_hero(hp=30))
    _carry(w, OT.SCR_ENCHANT_WEAPON, "first")
    _carry(w, OT.SCR_ENCHANT_WEAPON, "second")
    # remainder 0; reservoir pick rn2(1) = 0; maybe_destroy: scroll
    # dmg 1; loss loop quan 1: rn2(3) = 0 (destroy); exercise rn2(2) = 1
    val, ev = run_effects(
        w, destroy_items(w, w.hero, 2, 5, SeqRng(0, 0, 0, 1)), SeqRng()
    )
    assert val == 1
    assert [i.id for i in w.hero.inventory] == ["first"]
    # the destroyed stack is "second" (the reservoir's last write wins);
    # cnt == 1 and quan == 1, so the line is the bare name (C's Yname2
    # 1-of-1 form), with the scroll verb
    assert any("catches fire and burns" in t for t in _texts(ev))


# ------------------------------------------------------------
# maybe_destroy_item (zap.c 5812-5968)
# ------------------------------------------------------------


def test_maybe_destroy_item_fire_scroll_partial_loss():
    """A stack of 2 scrolls: loss loop rn2(3) = 1 (keep), rn2(3) = 0
    (destroy) -> cnt 1 of 2 -> "One of ..." + one useup; collateral
    dmg 1 (scrolls have no die, dmg = 1) rides a DamageEvent."""
    w = make_world(hero=make_hero(hp=30))
    it = _carry(w, OT.SCR_ENCHANT_WEAPON, "s1", quan=2)
    val, ev = run_effects(
        w, maybe_destroy_item(w, w.hero, it, 2, SeqRng(1, 0, 1)), SeqRng()
    )
    assert val == 1
    assert it.quan == 1
    assert any("One of" in t for t in _texts(ev))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 1 and dmg[0].target == "player"


def test_maybe_destroy_item_cold_potion_returns_its_die():
    """Cold: rnd(4) preset 2 -> dmg 3; loss loop rn2(3) = 0 ->
    destroyed; the hero's collateral damage is the die."""
    w = make_world(hero=make_hero(hp=30))
    _carry(w, OT.POT_WATER, "p1")
    val, ev = run_effects(
        w,
        maybe_destroy_item(w, w.hero, w.hero.inventory[0], 3, SeqRng(2, 0, 1)),
        SeqRng(),
    )
    assert val == 3
    assert w.hero.inventory == []
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 3


def test_maybe_destroy_item_loss_loop_all_kept_returns_zero():
    """rn2(3) = 1 for every unit -> cnt 0 -> no destruction, no line."""
    w = make_world(hero=make_hero(hp=30))
    _carry(w, OT.SCR_ENCHANT_WEAPON, "s1", quan=2)
    val, ev = run_effects(
        w, maybe_destroy_item(w, w.hero, w.hero.inventory[0], 2, SeqRng(1, 1)), SeqRng()
    )
    assert val == 0 and ev == []
    assert w.hero.inventory[0].quan == 2


def test_maybe_destroy_item_elec_ring_charges_instead_of_destroying():
    """A charged ring (RIN_ADORNMENT, oc_charged), rn2(3) = 1
    (nonzero -> chargeit, C 5882) -> recharge (plain: spe +1, the
    port's recharge arm), no destruction.  Draws: the charge gate
    rn2(3) = 1, then recharge's destruction lottery _rn2(7) preset
    5 (spe 0 is not > 5, so the ring spins instead of exploding)."""
    w = make_world(hero=make_hero(hp=30))
    it = _carry(w, OT.RIN_ADORNMENT, "r1", spe=0)
    val, ev = run_effects(
        w, maybe_destroy_item(w, w.hero, it, 6, SeqRng(1, 5)), SeqRng()
    )
    assert val == 0
    assert it.spe == 1  # recharge raised it
    assert len(w.hero.inventory) == 1


def test_maybe_destroy_item_elec_ring_uncharged_shatters():
    """A ring with oc_charged False (fire resistance ring row is
    charged in C, so use a wand instead): wand rnd(10) preset 4 ->
    dmg 5, loss loop rn2(3) = 0 -> destroyed, collateral dmg 5."""
    w = make_world(hero=make_hero(hp=30))
    _carry(w, OT.WAN_FIRE, "w1", spe=2)
    val, ev = run_effects(
        w,
        maybe_destroy_item(w, w.hero, w.hero.inventory[0], 6, SeqRng(4, 0, 1)),
        SeqRng(),
    )
    assert val == 5
    assert w.hero.inventory == []


def test_zap_cold_gate_fires_and_folds_collateral_damage():
    """The zhitm ZT_COLD arm (zap.c 4303-4304): the `!rn2(3)` gate
    fires -> destroy_items(mon, AD_COLD, orig_dmg) runs and its
    collateral damage folds into the beam's DamageEvent.  Draws:
    (spec.range = 1, so no range draw), zap_hit rn2(20) = 2
    (3 - 2 = 1 < 7, hit), six
    d6 (preset 2 = 12), the
    gate rn2(3) = 0 (fires), then destroy_items: remainder rn2(5)
    = 0 (dmg 12 -> limit 2, the potion is the only stack), the cold
    potion's rnd(4) preset 1 (dmg 2), the loss loop rn2(3) = 0
    (destroyed).  The goblin takes 12 + 2 = 14."""
    from core.zap import ZT_COLD, ZapSpec, dobuzz
    from core.types import Direction, ZapEffect
    from core.rules import run_effects as _run

    w = make_world(hero=make_hero(hp=30))
    g = make_monster(kind="goblin", pos=(3, 4), hp=30, max_hp=30)
    w.actors[g.id] = g
    _carry(w, OT.POT_WATER, "p1", carrier=g.id)
    spec = ZapSpec(
        effect=ZapEffect.COLD, power=6, range=1
    )  # one square: the goblin only
    _value, ev = _run(
        w,
        dobuzz(
            w,
            bz_m_wand(ZT_COLD),
            6,
            (2, 4),
            Direction.E,
            spec,
            SeqRng(2, 2, 2, 2, 2, 2, 2, 0, 0, 1, 0),
            g.id,
        ),
        SeqRng(),
    )
    assert g.inventory == []
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 14
    # the destruction line needs `vis` (canseemon) -- the bare test
    # world has no vision matrix, so the line is suppressed, as in C


def test_zap_lightning_gate_folds_collateral_damage():
    """The zhitm ZT_LIGHTNING arm (zap.c 4377-4378): the `!rn2(3)`
    gate fires -> destroy_items(mon, AD_ELEC, orig_dmg) runs and its
    collateral damage folds into the beam's DamageEvent.  Draws
    (spec.range = 1, no range draw): zap_hit rn2(20) = 2 (hit),
    six d6 (preset 2 = 12), the gate rn2(3) = 0 (fires),
    destroy_items: remainder rn2(5) = 0 (dmg 12 -> limit 3), the
    wand's rnd(10) preset 4 (dmg 5 -- rnd is 1-based), the loss
    loop rn2(3) = 0 (destroyed).  The goblin takes 12 + 5 = 17."""
    from core.zap import ZT_LIGHTNING, ZapSpec, dobuzz
    from core.types import Direction, ZapEffect
    from core.rules import run_effects as _run

    w = make_world(hero=make_hero(hp=30))
    g = make_monster(kind="goblin", pos=(3, 4), hp=30, max_hp=30)
    w.actors[g.id] = g
    _carry(w, OT.WAN_FIRE, "w1", carrier=g.id, spe=2)
    spec = ZapSpec(effect=ZapEffect.LIGHTNING, power=6, range=1)
    _value, ev = _run(
        w,
        dobuzz(
            w,
            bz_m_wand(ZT_LIGHTNING),
            6,
            (2, 4),
            Direction.E,
            spec,
            SeqRng(2, 2, 2, 2, 2, 2, 2, 0, 0, 4, 0),
            g.id,
        ),
        SeqRng(),
    )
    assert g.inventory == []
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 17


def test_maybe_destroy_item_monster_carrier_returns_damage_not_event():
    """A monster victim: the collateral damage is RETURNED (the
    caller's mhp bookkeeping), not emitted as a hero DamageEvent."""
    w = make_world(hero=make_hero(hp=30))
    g = make_monster(kind="goblin", pos=(8, 4), hp=20, max_hp=20)
    w.actors[g.id] = g
    _carry(w, OT.POT_WATER, "p1", carrier=g.id)
    val, ev = run_effects(
        w, maybe_destroy_item(w, g, g.inventory[0], 3, SeqRng(2, 0)), SeqRng()
    )
    assert val == 3
    assert g.inventory == []
    assert not [e for e in ev if isinstance(e, DamageEvent)]


def test_maybe_destroy_item_book_of_the_dead_skips():
    """The Book of the Dead arm: skip = 1 (the glow line is a named
    display skip) -- no draws beyond the fire switch, no destruction."""
    w = make_world(hero=make_hero(hp=30))
    _carry(w, OT.SPE_BOOK_OF_THE_DEAD, "botd")
    val, ev = run_effects(
        w, maybe_destroy_item(w, w.hero, w.hero.inventory[0], 2, SeqRng()), SeqRng()
    )
    assert val == 0 and ev == []
    assert len(w.hero.inventory) == 1


# ------------------------------------------------------------
# inventory_resistance_check / obj_resists
# ------------------------------------------------------------


def test_inventory_resistance_check_99_percent_when_worn():
    """A fire-resistant hero (intrinsic): prob 99, rn2(100) preset
    50 < 99 -> protected; maybe_destroy_item returns 0 untouched."""
    w = make_world(hero=make_hero(hp=30, intrinsics={Prop.FIRE_RES}))
    it = _carry(w, OT.SCR_ENCHANT_WEAPON, "s1")
    val, ev = run_effects(w, maybe_destroy_item(w, w.hero, it, 2, SeqRng(50)), SeqRng())
    assert val == 0 and ev == []
    assert len(w.hero.inventory) == 1


def test_inventory_resistance_check_draws_only_when_prob_nonzero():
    """No resistance source: prob 0 -> NO draw (empty SeqRng pins it)."""
    w = make_world(hero=make_hero(hp=30))
    assert inventory_resistance_check(w, 2, SeqRng()) is False


def test_obj_resists_special_rows_always_true():
    w = make_world()
    assert obj_resists(w, _carry(w, OT.AMULET_OF_YENDOR, "a"), 2, 100, SeqRng()) is True
    assert (
        obj_resists(w, _carry(w, OT.SPE_BOOK_OF_THE_DEAD, "b"), 2, 100, SeqRng())
        is True
    )


def test_obj_resists_lottery():
    w = make_world()
    it = _carry(w, OT.SCR_ENCHANT_WEAPON, "a")
    assert obj_resists(w, it, 2, 100, SeqRng(1)) is True  # 1 < 2
    assert obj_resists(w, it, 2, 100, SeqRng(2)) is False  # 2 < 2 is False


# ------------------------------------------------------------
# ignite_items (trap.c 7164-7175)
# ------------------------------------------------------------


def test_ignite_items_is_a_draw_free_noop():
    """No Item.lamplit / ignitable rows: empty events, no draw
    (empty SeqRng is the tripwire)."""
    w = make_world()
    _carry(w, OT.SCR_ENCHANT_WEAPON, "s1")
    assert ignite_items(w, w.hero, SeqRng()) == []


# ------------------------------------------------------------
# burn_floor_objects (zap.c 4612-4670)
# ------------------------------------------------------------


def test_burn_floor_objects_partial_loss_with_feedback():
    """A floor stack of 3 scrolls: obj_resists rn2(100) preset 50
    (50 < 2 is False -> proceeds); loss loop rn2(3): 0, 1, 0 ->
    delquan 2 of 3 -> quan 1, feedback line "2 scrolls ... burn." """
    w = make_world()
    it = _floor(w, OT.SCR_ENCHANT_WEAPON, "f1", (6, 4), quan=3)
    val, ev = run_effects(
        w, burn_floor_objects(w, (6, 4), True, False, SeqRng(50, 0, 1, 0)), SeqRng()
    )
    assert val == 2
    assert it.quan == 1
    assert any("burn" in t for t in _texts(ev))


def test_burn_floor_objects_skips_fire_magic_and_resisting():
    w = make_world()
    _floor(w, OT.SCR_FIRE, "f1", (6, 4), quan=2)
    _floor(w, OT.SCR_ENCHANT_WEAPON, "f2", (6, 4), quan=1)
    # f1 skipped by otyp; f2's obj_resists preset 1 < 2 -> resists
    val, ev = run_effects(
        w, burn_floor_objects(w, (6, 4), True, False, SeqRng(1)), SeqRng()
    )
    assert val == 0 and ev == []
    assert w.items["f2"].quan == 1


def test_burn_floor_objects_whole_stack_deletes():
    """delquan == quan -> delobj removes the stack (C's else arm)."""
    w = make_world()
    _floor(w, OT.SCR_ENCHANT_WEAPON, "f1", (6, 4), quan=1)
    val, _ev = run_effects(
        w, burn_floor_objects(w, (6, 4), False, False, SeqRng(50, 0)), SeqRng()
    )
    assert val == 1
    assert "f1" not in w.items


# ------------------------------------------------------------
# disintegrate_mon (zap.c 4737-4770, Wave 224)
# ------------------------------------------------------------


def _victim(w):
    """A goblin carrier with no gear (the pack-walk fixture)."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=8, max_hp=8)
    w.actors[mon.id] = mon
    return mon


def test_disintegrate_mon_speaks_and_wipes_the_pack():
    """C 4744-4762: the "is disintegrated!" line, then the pack walk
    over `oresist_disintegration`.  Two ordinary items: each reaches
    `obj_resists(obj, 5, 50)`, whose rn2(100) preset 50 is not < 5, so
    both are extracted and freed (`invent.delobj`).  ONE draw per item,
    in pack order."""
    w = make_world(hero=make_hero(hp=30))
    mon = _victim(w)
    _carry(w, OT.FOOD_RATION, "ration", carrier=mon.id)
    _carry(w, OT.WAN_FIRE, "wand", carrier=mon.id)
    _val, ev = run_effects(w, disintegrate_mon(w, mon, SeqRng(50, 50)), SeqRng())
    assert mon.inventory == []
    assert "ration" not in w.items and "wand" not in w.items
    assert _texts(ev) == ["Goblin is disintegrated!"]


def test_disintegrate_mon_resists_the_lottery_row():
    """C's `obj_resists(obj, 5, 50)` disjunct: rn2(100) preset 4 IS
    < 5, so the item resists and stays (one draw)."""
    w = make_world(hero=make_hero(hp=30))
    mon = _victim(w)
    it = _carry(w, OT.FOOD_RATION, "ration", carrier=mon.id)
    run_effects(w, disintegrate_mon(w, mon, SeqRng(4)), SeqRng())
    assert it.id in w.items and mon.inventory == [it]


def test_disintegrate_mon_the_disint_res_row_never_draws():
    """C's FIRST disjunct: `objects[otyp].oc_oprop == DISINT_RES`
    (black dragon scales / scale mail) answers BEFORE obj_resists -- an
    EMPTY SeqRng is the tripwire: no rn2(100) is spent."""
    w = make_world(hero=make_hero(hp=30))
    mon = _victim(w)
    it = _carry(w, OT.BLACK_DRAGON_SCALES, "scales", carrier=mon.id)
    run_effects(w, disintegrate_mon(w, mon, SeqRng()), SeqRng())
    assert it.id in w.items


def test_disintegrate_mon_artifact_and_amulet_resist_after_the_roll():
    """C's LAST two disjuncts (`is_quest_artifact(obj)`, `obj ==
    m_amulet`) sit BEHIND obj_resists: both spend the rn2(100) (preset
    50: not an obj_resist) and are then preserved by their own gate.
    The trailing ration pins the ORDER -- the presets are [50
    (artifact), 50 (amulet), 4 (ration: 4 < 5 resists)]; a gate moved
    in front of obj_resists shifts the stream and destroys the ration.
    The amulet is the port's `mlifesaver` stand-in: the worn AMULET
    slot occupant."""
    w = make_world(hero=make_hero(hp=30))
    mon = _victim(w)
    art = _carry(w, OT.FOOD_RATION, "artifact", carrier=mon.id, oartifact=1)
    amulet = _carry(
        w, OT.AMULET_OF_LIFE_SAVING, "amulet", carrier=mon.id, owornmask=W_AMUL
    )
    ration = _carry(w, OT.FOOD_RATION, "ration", carrier=mon.id)
    run_effects(w, disintegrate_mon(w, mon, SeqRng(50, 50, 4)), SeqRng())
    assert art.id in w.items and amulet.id in w.items and ration.id in w.items


# ------------------------------------------------------------
# fire_damage (C: trap.c 4456-4545)
# ------------------------------------------------------------
#
# Draw discipline (from C): catch_lit spends at most one rn2(2)
# (the cursed oil / magic lamp lottery) -- only for ignitable,
# unlit items; the luck lottery spends one rn2(20) and only when
# force is False; scrolls / spellbooks / potions / the erode arm
# draw nothing.  SeqRng is fed one preset per draw position and
# raises IndexError if the code draws more than scripted.
# `fire_damage` is called at the hero's square; the fixture world
# has no vision state, so `could_see` reads the see-nothing view
# and the sight pins run `vision_recalc` first.


def _seen_world():
    """A bare world with the hero's view computed (lit ROOM map), so
    `could_see` at the hero's square is True (C's in_sight)."""
    from core.vision import vision_recalc

    w = make_world()
    vision_recalc(w)
    return w


def _fire_carried(w, otyp, id, quan=1, name=None, **kw):
    """A carried item with the fine identity of table row `otyp`
    (the `_carry` shape, with age / lamplit / oeroded knobs and a
    class-qualified `name` -- the row's own name is the adjective
    alone ("identify", "light"), not C's Yname2 line)."""
    it = _carry(
        w,
        otyp,
        id,
        quan=quan,
        **{
            k: v
            for k, v in kw.items()
            if k in ("owornmask", "carrier", "oartifact", "spe")
        },
    )
    for k, v in kw.items():
        if k not in ("owornmask", "carrier", "oartifact", "spe"):
            setattr(it, k, v)
    if name is not None:
        it.name = name
    return it


def test_fire_damage_scroll_of_fire_is_immune():
    """C 4518: a scroll of fire returns False untouched (no draw,
    force=True)."""
    w = _seen_world()
    it = _fire_carried(w, OT.SCR_FIRE, "f1")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is False
    assert events == []
    assert "f1" in w.items


def test_fire_damage_fireball_spellbook_is_immune():
    """C 4518: SPE_FIREBALL is the spellbook twin of SCR_FIRE."""
    w = _seen_world()
    it = _fire_carried(w, OT.SPE_FIREBALL, "f1")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is False
    assert events == []
    assert "f1" in w.items


def test_fire_damage_scroll_burns_with_destroy_string_3():
    """C 4525-4531: a plain scroll burns the whole stack with
    DESTROY_STRINGS[3][quan > 1] -- the singular line for quan 1."""
    w = _seen_world()
    it = _fire_carried(w, OT.SCR_IDENTIFY, "s1", name="scroll of identify")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True
    assert "s1" not in w.items
    assert _texts(events) == [
        "Your scroll of identify catches fire and burns."
    ], _texts(events)


def test_fire_damage_scroll_stack_burns_plural():
    """C 4528: ``destroy_strings[dindx][(obj->quan > 1L)]`` -- a stack
    of 3 scrolls takes the plural verb and the pluralized name."""
    w = _seen_world()
    it = _fire_carried(w, OT.SCR_IDENTIFY, "s1", quan=3, name="scroll of identify")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True
    assert "s1" not in w.items
    assert _texts(events) == ["Your scrolls of identify catch fire and burn."], _texts(
        events
    )


def test_fire_damage_spellbook_burns_with_destroy_string_4():
    """C 4525: a spellbook takes dindx 4 (DESTROY_STRINGS[4][0] --
    the singular "catches fire and burns"; the plural slot is
    empty in C's table)."""
    w = _seen_world()
    it = _fire_carried(w, OT.SPE_LIGHT, "b1", name="spellbook of light")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True
    assert "b1" not in w.items
    assert _texts(events) == [
        "Your spellbook of light catches fire and burns."
    ], _texts(events)


def test_fire_damage_book_of_the_dead_smokes_only():
    """C 4520-4524: SPE_BOOK_OF_THE_DEAD is never destroyed -- the
    "Smoke rises from ..." line (in sight) and False."""
    w = _seen_world()
    it = _fire_carried(w, OT.SPE_BOOK_OF_THE_DEAD, "b1")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is False
    assert "b1" in w.items
    assert _texts(events) == ["Smoke rises from the Book of the Dead."], _texts(events)


def test_fire_damage_potions_use_rows_1_and_2():
    """C 4533: a non-oil potion takes DESTROY_STRINGS[1]
    ("boils and explodes"); a potion of oil takes row 2
    ("ignites and explodes")."""
    w = _seen_world()
    healing = _fire_carried(w, OT.POT_HEALING, "p1", name="potion of healing")
    events, destroyed = fire_damage(w, healing, True, 6, 4, SeqRng())
    assert destroyed is True and "p1" not in w.items
    assert _texts(events) == ["Your potion of healing boils and explodes."], _texts(
        events
    )

    w = _seen_world()
    oil = _fire_carried(w, OT.POT_OIL, "p2", lamplit=True, name="potion of oil")
    events, destroyed = fire_damage(w, oil, True, 6, 4, SeqRng())
    assert destroyed is True and "p2" not in w.items
    assert _texts(events) == ["Your potion of oil ignites and explodes."], _texts(
        events
    )


def test_fire_damage_potion_stack_burns_plural():
    """C 4536: the potion arm's plural pick -- a stack of 2 healing
    potions takes DESTROY_STRINGS[1][1] and the plural name."""
    w = _seen_world()
    it = _fire_carried(w, OT.POT_HEALING, "p1", quan=2, name="potion of healing")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True and "p1" not in w.items
    assert _texts(events) == ["Your potions of healing boil and explode."], _texts(
        events
    )


def test_fire_damage_luck_lottery_draws_only_when_unforced():
    """C 4510: ``!force && (Luck + 5) > rn2(20)`` -- one rn2(20)
    draw, spent only when force is False.  Default luck is 0, so
    preset 4 (5 > 4) spares the scroll and preset 5 (5 > 5 is
    false) burns it; force=True with an empty SeqRng draws
    nothing."""
    w = _seen_world()
    it = _fire_carried(w, OT.SCR_IDENTIFY, "s1", name="scroll of identify")
    events, destroyed = fire_damage(w, it, False, 6, 4, SeqRng(4))
    assert destroyed is False and events == [] and "s1" in w.items

    w = _seen_world()
    it = _fire_carried(w, OT.SCR_IDENTIFY, "s1", name="scroll of identify")
    events, destroyed = fire_damage(w, it, False, 6, 4, SeqRng(5))
    assert destroyed is True and "s1" not in w.items
    assert _texts(events) == [
        "Your scroll of identify catches fire and burns."
    ], _texts(events)

    w = _seen_world()
    it = _fire_carried(w, OT.SCR_IDENTIFY, "s1", name="scroll of identify")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True and "s1" not in w.items


def test_fire_damage_sight_gate_blind_and_unseen():
    """C 4465: ``in_sight = !Blind && couldsee(x, y)`` -- a blind
    hero and an uncomputed vision both silence the destroy line,
    but the item still burns."""
    from core.vision import vision_recalc

    w = make_world(hero=make_hero(blind=5))
    vision_recalc(w)
    it = _fire_carried(w, OT.SCR_IDENTIFY, "s1", name="scroll of identify")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True and "s1" not in w.items
    assert events == [], events

    w = make_world()  # no vision_recalc: could_see reads see-nothing
    it = _fire_carried(w, OT.SCR_IDENTIFY, "s1", name="scroll of identify")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True and "s1" not in w.items
    assert events == [], events


def test_fire_damage_catch_lit_first_lights_an_oil_lamp():
    """C 4469: catch_lit runs first -- an unlit oil lamp merely
    lights (lamplit set, light source created) and fire_damage
    answers False, with no draw (uncursed)."""
    from core.vision import vision_recalc

    w = make_world()
    vision_recalc(w)
    it = _fire_carried(w, OT.OIL_LAMP, "lamp_0", age=100, name="oil lamp")
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is False
    assert it.lamplit is True
    assert [ls.id for ls in w.light_sources] == ["lamp_0"]
    assert _texts(events) == ["Your oil lamp catches light!"], _texts(events)


def test_fire_damage_container_and_statue_arms_are_immune():
    """C 4472-4476: the container / STATUE arm returns FALSE --
    the port's containers arm is a ledger row, but the immunity
    verdict is live (and draw-free with force=True)."""
    w = _seen_world()
    chest = _fire_carried(w, OT.CHEST, "c1")
    events, destroyed = fire_damage(w, chest, True, 6, 4, SeqRng())
    assert destroyed is False and events == [] and "c1" in w.items

    w = _seen_world()
    statue = _fire_carried(w, OT.STATUE, "st1")
    events, destroyed = fire_damage(w, statue, True, 6, 4, SeqRng())
    assert destroyed is False and events == [] and "st1" in w.items


def test_fire_damage_worn_scroll_setnotworn_before_delobj():
    """C 4529-4530: setnotworn then delobj -- a worn (in use) scroll
    is destroyed and leaves no worn bit behind."""
    from core.objects_defs import W_WEP

    w = _seen_world()
    it = _fire_carried(
        w, OT.SCR_IDENTIFY, "s1", owornmask=W_WEP, name="scroll of identify"
    )
    events, destroyed = fire_damage(w, it, True, 6, 4, SeqRng())
    assert destroyed is True
    assert "s1" not in w.items and w.hero.inventory == []
