"""PLAN-BREATH phase C -- `dobuzz` part 2: the hero victim (`zhitu`,
C zap.c 4414-4605; the hero square of the walk, C 4971-5006).

| port symbol       | C ground truth                              |
|-------------------|---------------------------------------------|
| `zhitu`           | zap.c 4414-4605 (the eleven cases)         |
| `_buzz_hero`      | zap.c 4971-5006 (the hero square)          |
| disintegration    | zap.c 4479-4506 (shield -> suit -> death,  |
|                   | NOT the scroll's order)                    |
| `Prop.REFLECTING` | zap.c 4980-4990 (the reversal)             |

Geometry: the hero is at (6, 4); every walk test fires from a MONSTER
square west of the hero eastward (the monster-beam call shape, C's
`dobuzz` from `muse`/`breamm`).  The CASTER stands at (2, 4): C's
walk steps from the NEXT square (4845), so squares (3, 4) and
(4, 4) are empty, the hero is the third step, and the caster's own
square is never re-stepped (the one-square gap keeps the caster out
of the reversed beam's path too).

Every SeqRng below carries a comment PER DRAW POSITION (the §6 house
rule).  `SeqRng.rn2`/`randint(a, b)` return presets VERBATIM, so a
`rn2(20)` reads the raw preset and an `rnd(10)` reads a 1..10 value.
"""

from core import Direction, ZapEffect
from core.events import DamageEvent, MessageEvent
from core.hacklib import is_blind
from core.hunger import eat_food
from core.mondata import M_SEEN_MAGR, m_seenres
from core.monst import MONS, PM_BLACK_DRAGON
from core.monst_data import PM_NAMES
from core.monst_defs import AD_DISN
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    Prop,
    W_ARMC,
    W_ARMS,
    W_ARM,
    W_ARMU,
)
from core.rules import run_effects
from core.vision import vision_recalc
from core.types import (
    Item,
    ObjectType,
    WandType,
    you,
)
from core.zap import (
    ZT_BREATH,
    ZT_DEATH,
    ZT_FIRE,
    ZT_LIGHTNING,
    ZapSpec,
    bz_m_breath,
    bz_m_wand,
    bz_ofs_ad,
    bz_u_wand,
    dobuzz,
    use_wand,
    zhitu,
)
from conftest import SeqRng, make_hero, make_hero_poly, make_monster, make_world

OT = ObjType  # (E741-safe alias for the C objects table rows)

# fine oclass -> coarse ObjectType for the Item field (test_worn.py)
_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.RING): ObjectType.RING,
}


def _wear(w, otyp: ObjType, mask: int, id: str, carrier: str = "player") -> Item:
    """A runtime Item with the fine identity of table row `otyp`,
    worn in slot `mask` (the props fixture pattern, test_props.py)."""
    o = OBJECTS[otyp.value]
    oclass = int(o.oclass)
    it = Item(
        id=id,
        otype=_COARSE[oclass],
        name=o.name,
        otyp=otyp.value,
        oclass=oclass,
        owornmask=mask,
        carrier=carrier,
    )
    w.actors[carrier].inventory.append(it)
    w.items[it.id] = it
    return it


def _wand_world(wand_type):
    w = make_world()
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=1,
        wand_type=wand_type,
        carrier="player",
    )
    w.items["wand_0"] = wand
    w.hero.inventory.append(wand)
    return w


def _cast_at_hero(w, caster_id, btype, nd, spec, rng):
    """A monster beam (the muse / breath call shape): fired FROM the
    monster's own square eastward, DRIVEN with run_effects
    (PLAN-ZAP-PURE: dobuzz is an effect-yielding producer now; the
    driver applies every batch before the walk resumes).  The caster
    stands at (2, 4), the hero at (6, 4): C's walk steps from the NEXT
    square (4845), so (3, 4) / (4, 4) / (5, 4) are empty and the hero
    is the fourth step; the caster's own square is never re-stepped on
    the way out."""
    _value, ev = run_effects(
        w,
        dobuzz(
            w,
            btype,
            nd,
            w.actors[caster_id].pos,
            Direction.E,
            spec,
            rng,
            caster_id,
        ),
        rng,
    )
    return ev


def _caster(w, hp=12):
    g = make_monster(pos=(2, 4), hp=hp, max_hp=hp)
    w.actors[g.id] = g
    return g


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _shield_of_reflection():
    from core.objects_enum import ObjType as OE

    return OE.SHIELD_OF_REFLECTION


# ------------------------------------------------------------
# the walk: the hero square (C dobuzz 4971-5006)
# ------------------------------------------------------------


def test_fire_beam_at_the_hero_hits_and_interrupts_a_meal():
    """C 4971-5006: a monster wand zap (`BZ_M_WAND`) that reaches the
    hero rolls `zap_hit(u.uac, 0)` -- the COMPUTED AC -- and on a hit
    prints "hits you!", runs `zhitu` and calls `stop_occupation`
    (5004).  The hero is eating a food ration; the beam stops the
    meal ("You stop eating ...", the port's interruption line).
    Draws: range 4 (the hero is the fourth square: (3,4) / (4,4) /
    (5,4) are empty), zap_hit chance 1 (uac 5: 3 - 1 = 2 < 5 ->
    hit), then zhitu's fire d(6,6): six dice of preset 2 = 12, then
    the Wave-223 pack burn: burnarmor's ``rn2(5)`` preset 1 (the
    torso tier -- the hero wears nothing, so it exits TRUE), then
    the two ``!rn2(3)`` gates preset 1 each (skip destroy_items /
    ignite_items; the ration is not destroyable anyway)."""
    from core.hunger import hunger_state

    w = make_world(hero=make_hero(hp=100))
    you(w.hero).uhunger = 200
    you(w.hero).uhs = hunger_state(200)
    food = Item(
        id="food_0",
        otype=ObjectType.FOOD,
        name="food ration",
        otyp=OT.FOOD_RATION.value,
        oclass=ObjClass.FOOD.value,
        carrier="player",
    )
    w.items["food_0"] = food
    w.hero.inventory.append(food)
    eat_food(w, "player", food.id, SeqRng())
    assert w.occupation is not None
    # the occupation protocol: the generator must be PRIMED before
    # stop_occupation can throw into its suspension point (the
    # occupation module's prime point; test_mthrowu's meal test does
    # the same)
    from core.occupation import run_occupation

    run_occupation(w, SeqRng())
    assert w.occupation is not None
    g = _caster(w)
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_wand(ZT_FIRE),  # -31: a monster's fire bolt
        6,
        spec,
        SeqRng(4, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1),
    )
    assert w.hero.hp == 88  # 100 - 12
    assert w.occupation is None
    texts = _texts(ev)
    assert any("hits you!" in t for t in texts)
    assert any(t.startswith("You stop eating") for t in texts)


def test_fire_resistant_hero_takes_no_damage_and_says_so():
    """C 4435-4452: the fire arm rolls d(nd,6) FIRST (4436) and THEN
    tests the resistance; a fire-resistant hero says "You don't feel
    hot!" and takes nothing (the dice are still SPENT -- C's orig_dam
    draw precedes the check; the empty-SeqRng tripwire pins the
    count).  Draws: range 4, chance 1 (hit), six dice (preset 5s)
    (the hero is the fourth square -- see the module header).  The
    Wave-223 pack burn appends burnarmor's ``rn2(5)`` (preset 1,
    torso tier, exits TRUE on the gearless hero) and the two
    ``!rn2(3)`` gates (preset 1 each, skipping the pack burn)."""
    w = make_world(hero=make_hero(hp=30, intrinsics={Prop.FIRE_RES}))
    g = _caster(w)
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_wand(ZT_FIRE),
        6,
        spec,
        SeqRng(4, 1, 5, 5, 5, 5, 5, 5, 5, 1, 1, 1),
    )
    assert w.hero.hp == 30
    texts = _texts(ev)
    assert any("don't feel hot" in t for t in texts)
    assert not any("take" in t for t in texts)  # no damage line


def test_reflecting_hero_reverses_the_beam_and_it_hits_the_caster():
    """C 4980-4990: `Reflecting` -> "But the <flash> reflects from your
    shield!" + `monstseesu(M_SEEN_REFL)` + dx/dy reversed -- the beam
    keeps walking from the hero's square in the NEW direction.  The
    hero wears a shield of reflection; the caster stands WEST, so
    after the flip the reversed beam walks back and hits it (C 4987:
    the walk CONTINUES from the hero's square in the new direction).
    Draws: range 4, zap_hit chance 1 (hit at the hero -- no zhitu: the
    reflection precedes it), `range -= 2` (C 4977), then the reversed
    walk steps (5, 4) [empty] and (4, 4) [empty] and (3, 4) [the
    caster's square, 4 steps back]: chance 1, then its d(6,6): six
    dice = 12, then the Wave-223 zhitm tail: burnarmor's ``rn2(5)``
    preset 1 (torso tier, TRUE on the gearless caster) and the two
    ``!rn2(3)`` gates preset 1 each.  The hero takes NOTHING and the
    caster learns M_SEEN_REFL (0x0100)."""
    w = make_world()
    _wear(w, _shield_of_reflection(), W_ARMS, "shield")
    g = _caster(w, hp=20)
    # monstseesu writes only seeing monsters: the could-see matrix
    # m_can_see_u reads (test_breath0's pattern)
    from core.vision import vision_recalc

    vision_recalc(w)
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    # Draws: range 6, chance 1 (hit at the hero), range -= 2 (C 4977)
    # -> 4 left, the reversed walk westward: (5,4) [4->3], (4,4)
    # [3->2], (3,4) [2->1], (2,4) the caster [1->0]: chance 1, then
    # the caster's d(6,6): six dice of 2 = 12.
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_wand(ZT_FIRE),
        6,
        spec,
        SeqRng(6, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1),
    )
    assert w.hero.hp == 25  # untouched
    texts = _texts(ev)
    assert any("reflects from your shield" in t for t in texts)
    assert w.actors[g.id].hp == 8  # 20 - 12: the reversed beam hit it
    assert g.seen_resistance & 0x0100  # M_SEEN_REFL


def test_blind_hero_hears_the_lightning_tingle_instead_of_the_miss_line():
    """C 4997-5001: the miss line is `!Blind`; a BLIND hero instead
    gets "Your arm tingles." for lightning.  C 5002-5003 takes the
    flashburn d(nd,50) draw EVEN ON A MISS (the draw-order rule: the
    port keeps the die although flashburn itself is not ported).
    Draws: range 4, chance 0 (the duck arm), rnd(10) 8 (8 < 5 false
    -> miss), then the flashburn die (preset 40 -- the die is SPENT)."""
    w = make_world(hero=make_hero(blind=10))
    g = _caster(w)
    spec = ZapSpec(effect=ZapEffect.LIGHTNING, power=6)
    # the flashburn die is d(nd, 50) -- SIX dice (C 5003)
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_wand(ZT_LIGHTNING),
        6,
        spec,
        SeqRng(4, 0, 8, 40, 40, 40, 40, 40, 40),
    )
    assert w.hero.hp == 25
    assert is_blind(w.hero)
    texts = _texts(ev)
    assert any("tingles" in t for t in texts)
    assert not any("whizzes" in t for t in texts)


def test_sighted_hero_miss_sees_the_whizzes_line():
    """C 4997-4998: a sighted hero whose beam misses reads "The bolt
    of fire whizzes by you!".  Draws: range 4, chance 0 (the duck
    arm), rnd(10) 8 (8 < 5 false -> miss).  The rng is EMPTY after:
    a fire beam takes no flashburn draw."""
    w = make_world()
    g = _caster(w)
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    ev = _cast_at_hero(w, g.id, bz_m_wand(ZT_FIRE), 6, spec, SeqRng(4, 0, 8))
    assert w.hero.hp == 25
    texts = _texts(ev)
    assert any("whizzes by you!" in t for t in texts)


# ------------------------------------------------------------
# the disintegration order (C 4479-4506) -- phase C item 2
# ------------------------------------------------------------


def _disint_spec():
    return ZapSpec(effect=ZapEffect.DISINTEGRATE, power=1)


def test_black_dragon_blast_takes_the_shield_first():
    """C 4490-4493: `if (uarms) { disintegrate_arm(uarms); break; }`
    -- the shield goes and the hero and the REST OF THE GEAR are
    safe.  The test calls `dobuzz` with a black dragon's flavour
    (`BZ_M_BREATH(BZ_OFS_AD(AD_DISN))`, the plan §4 phase-C item 5:
    the engine takes any flavour; the mattacku dispatch waits for
    phase E).  Draws: range 4, chance 1 (hit; the hero's uac is 5,
    positive, so ac_value draws NOTHING).  No dice: the
    disintegration arms take none."""
    from core.objects_enum import ObjType as OE

    w = make_world(hero=make_hero(hp=50))
    shield = _wear(w, OE.SMALL_SHIELD, W_ARMS, "shield")
    cloak = _wear(w, OE.DWARVISH_CLOAK, W_ARMC, "cloak")
    g = _caster(w)
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_breath(bz_ofs_ad(AD_DISN)),
        1,
        _disint_spec(),
        SeqRng(4, 1),
    )
    assert w.hero.hp == 50  # alive: the shield ate the blast
    # Wave 224: the shield is DESTROYED (C's disintegrate_arm ->
    # wornarm_destroyed): the slot clears AND the item leaves the
    # pack (invent.delobj).
    assert not shield.owornmask  # no longer worn -- "destroyed"
    assert shield.id not in w.items  # the item itself is gone
    assert cloak.owornmask  # the cloak is safe
    # C's disintegrate_arm message: "Your small shield crumbles
    # away!" (do_wear.c 3243's shield_simple_name row)
    assert any("crumbles away" in t for t in _texts(ev))


def test_disintegration_takes_the_suit_and_cloak_but_the_hero_lives():
    """C 4494-4499: no shield -> the suit goes, and IF PRESENT the
    cloak goes with it (4496-4498), then `break` -- the beam stops
    there and `dam` stays 0, so the hero SURVIVES a suit + cloak
    blast (the plan §4 phase-C item 2's "two orders, two callers"
    family: the scroll's order would take the cloak FIRST).  Draws:
    range 4, chance 1."""
    from core.objects_enum import ObjType as OE

    w = make_world(hero=make_hero(hp=50, ac=15))
    suit = _wear(w, OE.DWARVISH_MITHRIL_COAT, W_ARM, "suit")
    cloak = _wear(w, OE.DWARVISH_CLOAK, W_ARMC, "cloak")
    g = _caster(w)
    # Draws: range 4, chance 1 (hit).  The hero's body ac is raised
    # to 15 so the fine-otyp mithril coat's arm_bonus leaves uac
    # POSITIVE (one draw -- a negative uac would spend ac_value's
    # -rnd and the duck arm can never hit it; the PLAN-BREATH §6
    # trap).  No dice: the disintegration arms take none.
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_breath(bz_ofs_ad(AD_DISN)),
        1,
        _disint_spec(),
        SeqRng(4, 1),
    )
    assert w.hero.hp == 50  # the suit arm is survivable (dam == 0)
    assert not suit.owornmask  # destroyed (the slot clears)
    assert not cloak.owornmask  # the cloak goes too (C 4496)
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert any("dust" in t or "apart" in t for t in _texts(ev))


def test_disintegration_with_no_armour_kills():
    """C 4501-4506 + 4522: no shield, no suit -- the cloak and the
    shirt are wiped FIRST ("in case of life-saving or bones") and the
    hero DIES (done(DIED)).  The port kills through the DamageEvent
    path: apply_damage's kill path, the lethal amount being the
    hero's current hp (no life-saving exists in the subset).
    The hero is POLYMORPHED: the polymorph wave's decision-6 arm
    rehumanizes a form-death at 1 hp, so the death path is pinned
    through the form (PLAN-POLYMORPH.md).
    Draws: range 4, chance 1."""
    from core.objects_enum import ObjType as OE

    w = make_world(hero=make_hero_poly(hp=40))
    cloak = _wear(w, OE.DWARVISH_CLOAK, W_ARMC, "cloak")
    shirt = _wear(w, OE.CLOAK_OF_DISPLACEMENT, W_ARMU, "shirt")
    g = _caster(w)
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_breath(bz_ofs_ad(AD_DISN)),
        1,
        _disint_spec(),
        SeqRng(4, 1),
    )
    # the form-death rehumanized (decision 6): alive at 1 hp.
    assert w.hero.alive and w.hero.hp == 1
    assert not cloak.owornmask  # wiped (in case of life-saving)
    assert not shirt.owornmask
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 40  # lethal
    assert "exhaled" in dmg[0].source  # C's breath verb (4583)


def test_disint_resistance_says_not_disintegrated():
    """C 4482-4485: `Disint_resistance` -> "You are not disintegrated."
    + monstseesu(M_SEEN_DISINT) (the amulet of resistance conveys it
    in C; the intrinsics set stands in).  Draws: range 4, chance 1,
    then the 4480 `inventory_resistance_check(AD_DISN)`'s `rn2(100)`
    -- the hero's DISINT_RES percentage is 99 (the intrinsic), so
    the check DRAWS (zap.c 5724-5732: prob non-zero -> the roll);
    preset 99 makes the check TRUE, but C tests Disint_resistance
    FIRST (4482) and breaks -- the check's answer is never read, and
    the line is C's own."""
    w = make_world(hero=make_hero(hp=50, intrinsics={Prop.DISINT_RES}))
    shield = _wear(w, OE_SHIELD(), W_ARMS, "shield")
    g = _caster(w)
    ev = _cast_at_hero(
        w,
        g.id,
        bz_m_breath(bz_ofs_ad(AD_DISN)),
        1,
        _disint_spec(),
        SeqRng(4, 1, 99),
    )
    assert w.hero.hp == 50
    assert shield.owornmask  # untouched
    texts = _texts(ev)
    assert any("not disintegrated" in t for t in texts)


# ------------------------------------------------------------
# the monster victim: zhitm's ZT_DEATH-on-a-BREATH arm (C 4329-4352)
# and dobuzz's tail (C 4927-4958) -- Wave 224
# ------------------------------------------------------------


def _cast_monster_breath(w, caster_id, spec, rng):
    """A disintegration breath fired EAST from the caster's square (the
    dobuzz call shape `_cast_at_hero` uses): the caller puts the VICTIM
    in the beam's path and the hero out of it."""
    _value, ev = run_effects(
        w,
        dobuzz(
            w,
            bz_m_breath(bz_ofs_ad(AD_DISN)),
            1,
            w.actors[caster_id].pos,
            Direction.E,
            spec,
            rng,
            caster_id,
        ),
        rng,
    )
    return ev


def _victim_world(kind="orc", **kw):
    """A goblin caster at (2, 4) aiming east at a victim at (5, 4); the
    hero is parked at (1, 1), out of the walk's line (a hero on the
    beam's path would take the blast too -- the walk continues THROUGH a
    hit monster, C 4965)."""
    victim = make_monster(kind=kind, pos=(5, 4), hp=8, max_hp=8, **kw)
    w = make_world(hero=make_hero(pos=(1, 1), hp=50), monsters=[victim])
    return w, victim, _caster(w)


def test_monster_disintegration_takes_the_shield_and_spares_the_victim():
    """C 4334-4336 + 4952-4957: a monster wearing a shield loses the
    shield -- "<mon>'s <shield> is disintegrated!" and `m_useup` --
    and SURVIVES (the breath did no damage).  Draws: range 4 (7 + 4 =
    11), zap_hit chance 1 (3 - 1 < the orc's find_mac 5: a hit).  The
    shield arm takes no dice and no rn2."""
    from core.objects_enum import ObjType as OE

    w, victim, g = _victim_world()
    shield = _wear(w, OE.SMALL_SHIELD, W_ARMS, "shield", carrier=victim.id)
    cloak = _wear(w, OE.DWARVISH_CLOAK, W_ARMC, "cloak", carrier=victim.id)
    ev = _cast_monster_breath(w, g.id, _disint_spec(), SeqRng(4, 1))
    assert w.actors[victim.id].hp == 8  # alive: the shield ate the blast
    assert shield.id not in w.items  # m_useup (C 4957)
    assert cloak.owornmask  # untouched
    assert "Orc's small shield is disintegrated!" in _texts(ev)


def test_monster_disintegration_takes_the_suit_and_cloak_but_the_victim_lives():
    """C 4337-4341: no shield -> the cloak (if present) is m_useup'd
    first, then the SUIT is the returned otmp: its line, then its
    m_useup (4952-4957).  The victim survives.  Draws: range 4, chance
    1 (as above).  The victim's ac is raised to 15 so the mithril
    coat's arm_bonus leaves find_mac POSITIVE (a negative find_mac
    would spend ac_value's -rnd draw -- the PLAN-BREATH §6 trap)."""
    from core.objects_enum import ObjType as OE

    w, victim, g = _victim_world(ac=15)
    suit = _wear(w, OE.DWARVISH_MITHRIL_COAT, W_ARM, "suit", carrier=victim.id)
    cloak = _wear(w, OE.DWARVISH_CLOAK, W_ARMC, "cloak", carrier=victim.id)
    ev = _cast_monster_breath(w, g.id, _disint_spec(), SeqRng(4, 1))
    assert w.actors[victim.id].hp == 8
    assert suit.id not in w.items and cloak.id not in w.items
    assert "Orc's dwarvish mithril-coat is disintegrated!" in _texts(ev)


def test_monster_disintegration_with_no_armour_wipes_the_pack_and_kills():
    """C 4342-4350 + 4737-4770: no shield, no suit -> the cloak and the
    shirt are m_useup'd first, then `disintegrate_mon` speaks the line
    and wipes the pack behind `oresist_disintegration` (each rn2(100)
    preset 50 is not < 5: destroyed), then the lethal DamageEvent kills
    the victim.  Draws: range 4, zap_hit chance 1, one rn2(100) per
    remaining pack item (the two rings)."""
    from core.objects_enum import ObjType as OE

    w, victim, g = _victim_world()
    cloak = _wear(w, OE.DWARVISH_CLOAK, W_ARMC, "cloak", carrier=victim.id)
    shirt = _wear(w, OE.CLOAK_OF_DISPLACEMENT, W_ARMU, "shirt", carrier=victim.id)
    ring = _wear(w, OE.RIN_TELEPORTATION, 0, "ring", carrier=victim.id)
    ring2 = _wear(w, OE.RIN_PROTECTION, 0, "ring2", carrier=victim.id)
    ev = _cast_monster_breath(w, g.id, _disint_spec(), SeqRng(4, 1, 50, 50))
    assert not w.actors[victim.id].alive
    assert cloak.id not in w.items and shirt.id not in w.items
    assert ring.id not in w.items and ring2.id not in w.items
    assert "Orc is disintegrated!" in _texts(ev)


def test_monster_disintegration_is_resisted_by_an_undead():
    """C 4332-4333: `resists_disint(mon) || defended(mon, AD_DISN)` ->
    the shield effect (the port's "is unaffected." line, the standing
    display divergence); the pack is untouched and no dice are rolled.
    Draws: range 4, zap_hit chance 1 only."""
    w, victim, g = _victim_world(kind="zombie", is_undead=True, ac=10)
    ev = _cast_monster_breath(w, g.id, _disint_spec(), SeqRng(4, 1))
    assert w.actors[victim.id].hp == 8 and w.actors[victim.id].alive
    assert "Zombie is unaffected." in _texts(ev)


def OE_SHIELD():
    from core.objects_enum import ObjType as OE

    return OE.SMALL_SHIELD


# ------------------------------------------------------------
# zhitu direct (C 4414-4605)
# ------------------------------------------------------------


def test_death_ray_at_the_hero_is_instant():
    """C 4478 + 4507-4523: the RAY arm (abstyp != ZT_BREATH(ZT_DEATH))
    -- the kobold form is neither nonliving nor a demon (4507; the
    Wave-135 form-immunity arm reads the form row) and has no
    Antimagic (4511), so done(DIED): instant death, NO dice (the
    empty-SeqRng tripwire pins "no draws").  The port routes the kill
    through the DamageEvent INTENT; process_events applies it
    (decision 5 -- zhitu never mutates by itself).  The hero is
    POLYMORPHED: the decision-6 arm rehumanizes a form-death at 1 hp
    (PLAN-POLYMORPH.md)."""
    w = make_world(hero=make_hero_poly(hp=17))
    _value, ev = run_effects(
        w, zhitu(w, bz_u_wand(ZT_DEATH), 6, None, SeqRng()), SeqRng()
    )
    # the form-death rehumanized (decision 6): alive at 1 hp.
    assert w.hero.alive and w.hero.hp == 1
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 17


def test_death_ray_against_antimagic_says_arent_affected():
    """C 4511-4515: the ray arm's Antimagic gate -- "You aren't
    affected." and monstseesu(M_SEEN_MAGR); the hero lives, no dice."""
    w = make_world(hero=make_hero(hp=17, intrinsics={Prop.ANTIMAGIC}))
    _value, ev = run_effects(
        w, zhitu(w, bz_u_wand(ZT_DEATH), 6, None, SeqRng()), SeqRng()
    )
    assert w.hero.alive
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert any("aren't affected" in t for t in _texts(ev))


def test_death_ray_against_a_demon_form_says_seem_unaffected():
    """C 4507-4510 (the polymorph per-module arm, Wave 135): the RAY
    arm's first gate -- `nonliving(form) || is_demon(form)` -- the
    water-demon form (M2_DEMON) survives the death ray with C's own
    "You seem unaffected." line.  C's `Upolyd &&` gate needs no port:
    the form row answers it (a human hero's row is neither predicate).
    C 4508's shieldeff is the module's standing display named skip.
    NO draws (the empty-SeqRng tripwire pins "no dice"); and the
    seen-res bookkeeping at C 4517 (`monstunseesu(M_SEEN_MAGR)`) does
    NOT run -- it is AFTER the arm's break.  The pin makes that
    OBSERVABLE: the observer monster starts KNOWING the magic
    resistance, and the bit must SURVIVE the beam (a mutation that
    emits a SeenResEvent from this arm clears it).  An event-list
    assert is masked -- the driver applies the intent silently and
    apply_seen_res speaks nothing (this wave's mutation check found
    both masks)."""
    demon = PM_NAMES.index("water demon")
    w = make_world(hero=make_hero_poly(hp=23, mnum=demon))
    g = _caster(w)  # the observer: a monster that CAN see the hero
    # (the bare fixture has no vision matrix -- the test_monmove.
    # _fill_sight recipe: recalc, then every square clear, so
    # m_can_see_u reads TRUE for the observer)
    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    g.seen_resistance |= M_SEEN_MAGR  # the observer KNOWS the resistance
    _value, ev = run_effects(
        w, zhitu(w, bz_u_wand(ZT_DEATH), 6, None, SeqRng()), SeqRng()
    )
    assert w.hero.alive and w.hero.hp == 23  # the ray never lands
    assert not any(isinstance(e, DamageEvent) for e in ev)
    # C 4517 is AFTER the arm's break: the monstunseesu that would
    # clear the observer's bit NEVER runs, so the bit SURVIVES.
    assert m_seenres(g, M_SEEN_MAGR)
    texts = _texts(ev)
    assert any("seem unaffected" in t for t in texts)
    assert not any("aren't affected" in t for t in texts)  # C's own line


def test_death_ray_against_an_undead_form_says_seem_unaffected():
    """The `nonliving(...)` disjunct (C 4507, mondata.h 219: undead /
    golem / vortex / mane): a ghoul form (M2_UNDEAD) survives too --
    the pin anchors the disjunct the demon row cannot reach."""
    ghoul = PM_NAMES.index("ghoul")
    w = make_world(hero=make_hero_poly(hp=21, mnum=ghoul))
    _value, ev = run_effects(
        w, zhitu(w, bz_u_wand(ZT_DEATH), 6, None, SeqRng()), SeqRng()
    )
    assert w.hero.alive and w.hero.hp == 21
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert any("seem unaffected" in t for t in _texts(ev))


def test_half_spell_damage_halves_wand_beams_only():
    """C 4600-4601: `dam && Half_spell_damage && abstyp < 20` halves
    the damage ((dam + 1) / 2 -- odd rounds UP); BREATH attacks
    (abstyp >= 20) take FULL damage.  No subset item conveys
    HALF_SPDAM (PLAN-BREATH §5.10), so the test sets the intrinsic.
    Draws: one d6 (preset 6) per call, then the Wave-223 fire tail:
    burnarmor's ``rn2(5)`` preset 1 (torso tier, TRUE) and the two
    ``!rn2(3)`` gates preset 1 each."""
    w = make_world(hero=make_hero(hp=100, intrinsics={Prop.HALF_SPDAM}))
    _value, ev = run_effects(
        w, zhitu(w, bz_u_wand(ZT_FIRE), 1, None, SeqRng(6, 1, 1, 1)), SeqRng()
    )
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 3  # (6 + 1) // 2, C's integer math
    w2 = make_world(hero=make_hero(hp=100, intrinsics={Prop.HALF_SPDAM}))
    _value, ev2 = run_effects(
        w2, zhitu(w2, bz_m_breath(ZT_FIRE), 1, None, SeqRng(6, 1, 1, 1)), SeqRng()
    )
    dmg2 = [e for e in ev2 if isinstance(e, DamageEvent)]
    assert dmg2 and dmg2[0].amount == 6  # breath: full damage


def test_acid_breath_burns_and_the_corrosion_roll_fires():
    """C 4542-4560: the acid arm -- "The acid burns!" + d(nd,6), then
    the 1-in-6 `!rn2(6)` corrosion roll (4558) -> erode_armor
    (ERODE_CORRODE).  The corrosion preset is 0 (fires); the erode
    walk then draws its slot pick.  The hero wears an IRON suit (the
    mithril coat is not corrodeable) so the erosion lands.  Draws: d6
    (preset 4), the acid arm's exercise(A_STR, FALSE) rn2(2) (preset 0,
    C 4550 / Wave 206), the corrosion roll (0), then erode_armor's slot
    die (1 -> the torso tier: the suit)."""
    from core.objects_enum import ObjType as OE

    w = make_world(hero=make_hero(hp=100))
    suit = _wear(w, OE.PLATE_MAIL, W_ARM, "suit")
    # ONE rng threaded through producer AND driver (PLAN-ZAP-PURE:
    # the ErodeArmorEvent's slot walk draws from the driver's rng --
    # the same stream position the old inline erode_armor call had)
    rng = SeqRng(4, 0, 0, 1)
    _value, ev = run_effects(w, zhitu(w, bz_m_breath(7), 1, None, rng), rng)
    texts = _texts(ev)
    assert any("acid burns" in t for t in texts)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 4
    # the corrosion roll fired: the iron suit has corroded (oeroded2,
    # C's secondary counter) and is still carried (not destroyed)
    assert suit in w.hero.inventory
    assert suit.oeroded2 == 1  # the corrosion counter moved (C's oeroded2)
    assert any("corrodes" in t for t in texts)


def test_lightning_breath_abuses_the_constitution():
    """C 4524-4538: the lightning arm -- Shock_resistance says "You
    aren't affected.", else d(nd, 6) + exercise(A_CON, FALSE) (4533,
    Wave 206), then the Wave-223 ``!rn2(3)`` destroy_items gate
    (4536-4537).  Draws: d6 (preset 5), the exercise rn2(2) (preset 1
    -> the aexe penalty counts down by one), then the gate preset 1
    (skip the pack burn).  The resistant arm still draws the gate
    (C's destroy_items call is unconditional on the resistance)."""
    from core.attrib import A_CON

    w = make_world(hero=make_hero(hp=100))
    rng = SeqRng(5, 1, 1)
    _value, ev = run_effects(w, zhitu(w, bz_u_wand(ZT_LIGHTNING), 1, None, rng), rng)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 5
    assert you(w.hero).aexe[A_CON] == -1
    # the resistant arm takes NO exercise draw
    w2 = make_world(hero=make_hero(hp=100, intrinsics={Prop.SHOCK_RES}))
    _value2, ev2 = run_effects(
        w2, zhitu(w2, bz_u_wand(ZT_LIGHTNING), 1, None, SeqRng(5, 1)), SeqRng()
    )
    assert any("aren't affected" in t for t in _texts(ev2))
    assert you(w2.hero).aexe[A_CON] == 0


def test_killer_text_carries_the_verb_ladder():
    """C 4575-4603: the kbuf -- the verb is the beam family's (wand
    -> zapped, spell -> cast, breath -> exhaled) and the attribution
    names the caster (C's death_inflicted_by + the strsubst'ed verb);
    the hero's own rebound is a named skip.  Draws: one d6 each."""
    g = make_monster(pos=(2, 4), hp=12, max_hp=12)
    w = make_world(monsters=[g])
    _value, ev = run_effects(
        w, zhitu(w, bz_m_breath(ZT_FIRE), 1, g, SeqRng(4, 1, 1, 1)), SeqRng()
    )
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and "exhaled by" in dmg[0].source
    # no caster: C's "zapped by yourself" family -- the port keeps
    # the bare flash text (the rebound attribution is phase D's)
    _value, ev2 = run_effects(
        w, zhitu(w, bz_u_wand(ZT_FIRE), 1, None, SeqRng(4, 1, 1, 1)), SeqRng()
    )
    dmg2 = [e for e in ev2 if isinstance(e, DamageEvent)]
    assert dmg2 and "zapped by" not in dmg2[0].source


def test_sleep_breath_status():
    """C 4468-4477: the sleep arm -- `fall_asleep(-d(nd,25))`; the
    port's flat 25 (the established Simplification, no draw).  zhitu
    produces the StatusEvent intent; process_events applies it (the
    decision-5 wiring -- the sleep only lands through the choke
    point).  Draws: none inside zhitu."""
    w = make_world(hero=make_hero(hp=25))
    _value, ev = run_effects(w, zhitu(w, bz_m_breath(3), 6, None, SeqRng()), SeqRng())
    assert w.hero.sleeping == 25
    assert not any(isinstance(e, DamageEvent) for e in ev)


# ------------------------------------------------------------
# the use_wand path end-to-end (the hero as a beam victim)
# ------------------------------------------------------------


def test_no_target_fire_wand_still_consumes_the_charge():
    """The demo regression: a fire wand fired into empty space (the
    walk meets nobody) spends the range draw and nothing else (the
    empty-SeqRng tripwire) and the charge is consumed."""
    w = _wand_world(WandType.FIRE)
    # a 1-charge wand: the walk meets nobody (the range is spent),
    # the discharge consumes the LAST charge and the wand goes with
    # it (C: useup in dozap) -- the empty-SeqRng tripwire is that
    # nothing else drew
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=1,
        wand_type=WandType.FIRE,
        carrier="player",
    )
    w.items["wand_0"] = wand
    w.hero.inventory.append(wand)
    use_wand(w, "player", WandType.FIRE, Direction.N, SeqRng(0, 2))
    assert "wand_0" not in w.items  # spent: charge AND wand consumed


def test_breath_encoding_roundtrip_for_the_death_flavour():
    """The phase-A encoding: a black dragon's disintegration breath is
    BZ_M_BREATH(BZ_OFS_AD(AD_DISN)); the hero-side inverse
    -btype is ZT_BREATH(ZT_DEATH) = 24 -- the exact test C's zhitu
    reads at 4479."""
    assert bz_ofs_ad(AD_DISN) == 4
    assert -bz_m_breath(bz_ofs_ad(AD_DISN)) == ZT_BREATH(ZT_DEATH) == 24
    assert MONS[PM_BLACK_DRAGON] is not None
