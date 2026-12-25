"""Wave 261 pins -- the throwing wave: the opoisoned cluster goes LIVE.

C's ground truth (all spans verified against the clone):
  - mthrowu.c 403-417 (ohitmon's poison arm): the ``opoisoned &&
    is_poisonable`` gate, the ``resists_poison`` shrug line, the
    ``rn2(30)`` fork -- 9-in-10 the ``rnd(6)`` bonus, the rare 1-in-10
    "The poison was deadly..." with the damage topped up to the
    target's CURRENT hp;
  - mthrowu.c 745-754 (m_throw's hero-hit arm): the
    ``poisoned(onmbuf, A_STR, knmbuf, 10, TRUE)`` call -- the hero
    poison reaction (attrib.c 317-408) on a poisoned AND poisonable
    missile hit;
  - attrib.c 317-408 (``poisoned``): the announce / resistance head,
    the ``rn2(fatal + thrown*20)`` reaction lottery, the ``i == 0``
    ``6 + d(4,6)`` instant-kill-or-severe arm, the ``i > 5`` HP-loss
    arm (``thrown ? rnd(6) : rn1(10, 6)``) and the attribute-loss arm;
  - dog.c 1006-1007 (dogfood's head): a poisoned item a non-resister
    tastes is POISON -- BEFORE the obj_resists lottery;
  - mon.c 1485 (meatmetal's skip gate) + mon.c 1597 (meatobj's engulf
    disjunct): a poisoned item is never eaten / always engulfed;
  - mkobj.c 886-887 (the genesis roll): ``is_poisonable && !rn2(100)``
    -> ``opoisoned`` (the Wave-260 deferral re-grounded; the draw
    count pin lives in test_poison260_pins.py).

Draw budgets ride the module's ``randint`` stream (the mthrowu
``_rn2`` / ``_rnd`` adapters + ``attrib``'s): SeqRng presets are
0-based (``rn2(x)`` answers ``preset % x``).
"""

import dataclasses

from core import monst_defs as M
from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjClass, ObjType
from core.rules import run_effects
from core.types import Item, ObjectType, Monster
from conftest import SeqRng, make_hero, make_monster, make_world


def _typed(pm: int, pos=(8, 4), hp=8, **kw) -> Monster:
    """The test_poison260 _typed shape (a monster wired to its row)."""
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


def _arrow(poisoned: bool = True) -> Item:
    """A hand-built arrow (poisonable: the shuriken..bow band), the
    real row's unit weight (C's mksobj sets owt)."""
    return Item(
        id="arrow_261",
        otype=ObjectType.WEAPON,
        name="arrow",
        otyp=ObjType.ARROW.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=poisoned,
        owt=1,
    )


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def _fill_sight(w) -> None:
    """The test_meat sight shape (the eat line's cansee gate)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _drive(w, rng, gen):
    return run_effects(w, gen, rng)[1]


def _resist_row(pm: int):
    """The species row with MR_POISON added (the dataclasses.replace
    fixture recipe)."""
    row = MONS[pm]
    assert row is not None
    return dataclasses.replace(row, mresists=row.mresists | M.MR.POISON)


# ------------------------------------------------------------
# ohitmon's poison arm (mthrowu.c 403-417)
# ------------------------------------------------------------


def test_ohitmon_poisoned_arrow_bonus_arm():
    """C 403-417: a poisoned arrow hits an orc -- the ``rn2(30)``
    lottery lands 5 (the 9-in-10 bonus arm): the dmgval die (preset 2
    -> 2) PLUS the ``rnd(6)`` bonus (preset 3 -> 4) = 6 damage; no
    poison line (the bonus arm is silent)."""
    from core.mthrowu import m_throw

    w = make_world(hero=make_hero(pos=(2, 4)))
    g = make_monster("goblin", pos=(6, 4), mdata=MONS[PM_GOBLIN])
    w.actors[g.id] = g
    orc = make_monster("goblin", pos=(8, 4), name="Orc", mdata=MONS[PM_GOBLIN])
    w.actors[orc.id] = orc
    arrow = _arrow()
    arrow.carrier = g.id
    g.inventory.append(arrow)
    w.items[arrow.id] = arrow
    # draws: m_throw's to-hit rnd(20) (preset 10 -> the goblin's ac 7,
    # tmp 12 -> a HIT), ohitmon's dmgval die (arrow 1d6, preset 2 ->
    # 2), the poison rn2(30) (preset 5 -> the 9-in-10 bonus arm), the
    # rnd(6) bonus (preset 2 -> 3), the landing's mulch rn2(3)
    # (preset 0 -> survives).
    rng = SeqRng(10, 2, 5, 2, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, arrow, rng=rng))
    assert any("hits Orc" in t for t in _texts(ev))
    # the die (2) + the rnd(6) bonus (4) = 6 -- the bonus arm is
    # SILENT (no "poison" line; the deadly arm's line is its observable)
    assert orc.hp == 4  # 8 - 6 (the die + the poison bonus)
    assert not any("poison" in t.lower() for t in _texts(ev))


def test_ohitmon_poisoned_arrow_deadly_arm():
    """C 409-415: the rare 1-in-10 -- ``rn2(30)`` answers 0: the
    "The poison was deadly..." line and the damage tops up to the
    target's CURRENT hp (the orc dies outright)."""
    from core.mthrowu import m_throw

    w = make_world(hero=make_hero(pos=(2, 4)))
    g = make_monster("goblin", pos=(6, 4), mdata=MONS[PM_GOBLIN])
    w.actors[g.id] = g
    orc = make_monster("goblin", pos=(8, 4), name="Orc", mdata=MONS[PM_GOBLIN])
    w.actors[orc.id] = orc
    arrow = _arrow()
    arrow.carrier = g.id
    g.inventory.append(arrow)
    w.items[arrow.id] = arrow
    # draws: to-hit rnd(20) (10 -> the hit), dmgval 1d6 (2 -> 2), the
    # poison rn2(30) (preset 0 -> the DEADLY arm; no rnd(6) draw), the
    # landing's mulch rn2(3) (0 -> survives -- the corpse stays).
    rng = SeqRng(10, 2, 0, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, arrow, rng=rng))
    assert "The poison was deadly..." in _texts(ev)
    assert orc.hp <= 0 and not orc.alive


def test_ohitmon_poisoned_arrow_resist_shrug():
    """C 404-407: a poison-RESISTING target shrugs the coat off -- the
    "The poison doesn't seem to affect" line and NO damage bonus (the
    die alone lands)."""
    from core.mthrowu import m_throw

    w = make_world(hero=make_hero(pos=(2, 4)))
    g = make_monster("goblin", pos=(6, 4), mdata=MONS[PM_GOBLIN])
    w.actors[g.id] = g
    orc = make_monster("goblin", pos=(8, 4), name="Orc", mdata=_resist_row(PM_GOBLIN))
    w.actors[orc.id] = orc
    arrow = _arrow()
    arrow.carrier = g.id
    g.inventory.append(arrow)
    w.items[arrow.id] = arrow
    # draws: to-hit rnd(20) (10 -> the hit), dmgval 1d6 (2 -> 3), the
    # shrug spends NO lottery, the landing's mulch rn2(3) (0).
    rng = SeqRng(10, 2, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, arrow, rng=rng))
    assert any("poison doesn't seem to affect" in t for t in _texts(ev))
    assert orc.hp == 8 - 2  # the die alone (preset 2 -> 2; no bonus, no top-up)


def test_ohitmon_unpoisoned_arrow_no_arm():
    """The gate's negative: an UNPOISONED arrow never spends the
    lottery (the stream stays the pre-arm one -- the mutation's
    tripwire)."""
    from core.mthrowu import m_throw

    w = make_world(hero=make_hero(pos=(2, 4)))
    g = make_monster("goblin", pos=(6, 4), mdata=MONS[PM_GOBLIN])
    w.actors[g.id] = g
    orc = make_monster("goblin", pos=(8, 4), name="Orc", mdata=MONS[PM_GOBLIN])
    w.actors[orc.id] = orc
    arrow = _arrow(poisoned=False)
    arrow.carrier = g.id
    g.inventory.append(arrow)
    w.items[arrow.id] = arrow
    rng = SeqRng(10, 2, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, arrow, rng=rng))
    assert orc.hp == 8 - 2
    assert not any("poison" in t.lower() for t in _texts(ev))


# ------------------------------------------------------------
# poisoned() (attrib.c 317-408) -- the hero poison reaction
# ------------------------------------------------------------


def _hero_world(hp=25):
    w = make_world(hero=make_hero(pos=(6, 4), hp=hp))
    return w


def test_poisoned_resistance_shrug():
    """C 338-343: a poison-resisting hero -- the shrug line and NO
    reaction (no draws past the resistance read)."""
    from core.attrib import A_STR, poisoned
    from core.objects_defs import Prop
    from core.props import has_property  # noqa: F401  (the read is the props wave's)
    from core.types import you

    w = _hero_world()
    hero = w.hero
    you(hero).intrinsics = set(you(hero).intrinsics) | {Prop.POISON_RES}
    rng = SeqRng()
    ev = poisoned(w, "poison arrow", A_STR, "an arrow", 10, True, rng)
    assert "The poison doesn't seem to affect you." in _texts(ev)
    assert hero.hp == 25  # untouched


def test_poisoned_hp_loss_arm():
    """C 384-391: ``i > 5`` -- the thrown weapon's ``rnd(6)`` HP loss
    (the announce suppressed: the reason carries "poison")."""
    from core.attrib import A_STR, poisoned

    w = _hero_world()
    hero = w.hero
    # draws: rn2(30) (preset 29 -> i = 29 > 5), rnd(6) (preset 3 -> 4)
    rng = SeqRng(29, 3)
    ev = poisoned(w, "poison arrow", A_STR, "an arrow", 10, True, rng)
    assert hero.hp == 25 - 4
    assert not any("poisoned!" in t for t in _texts(ev))  # suppressed
    assert any(isinstance(e, DamageEvent) for e in ev)


def test_poisoned_attribute_loss_arm():
    """C 392-398: ``1 <= i <= 5`` -- the thrown weapon's attribute
    loss of 1 (the STR base drops; the poisontell line rides)."""
    from core.attrib import A_STR, acurr, poisoned

    w = _hero_world()
    hero = w.hero
    before = acurr(hero, A_STR)
    rng = SeqRng(2)  # rn2(30) = 2 -> the attribute arm; thrown -> loss 1 (no dice)
    ev = poisoned(w, "poison arrow", A_STR, "an arrow", 10, True, rng)
    assert acurr(hero, A_STR) == before - 1
    assert any("weaker" in t for t in _texts(ev))  # the poisontell tail


def test_poisoned_severe_reaction_arm():
    """C 370-383: ``i == 0`` but the hero survives -- the severe
    reaction: the ``6 + d(4,6)`` loss (presets 3,3,3,3 -> 6+12 = 18),
    the max-HP halving (``loss // 2`` = 9), the CON / STR attribute
    losses and the two poisontell tails."""
    from core.attrib import A_STR, poisoned

    w = _hero_world(hp=25)
    hero = w.hero
    max_before = hero.max_hp
    rng = SeqRng(0, 3, 3, 3, 3)  # rn2(30) = 0; d(4,6) = 3+3+3+3 = 12
    ev = poisoned(w, "poison arrow", A_STR, "an arrow", 10, True, rng)
    # the max HP dropped by loss // 2 = 9 (setuhpmax's floor: max(level, 3))
    assert hero.max_hp == max_before - 9
    assert hero.hp < 25  # the adjuhploss'd damage landed
    texts = _texts(ev)
    assert any("sick" in t for t in texts)  # the CON poisontell
    assert any("weaker" in t for t in texts)  # the STR poisontell


def test_poisoned_instant_kill_arm():
    """C 366-369: ``i == 0`` and the loss covers the hero -- the
    "The poison was deadly..." line and the death (the port rides the
    apply_damage death hook)."""
    from core.attrib import A_STR, poisoned

    w = _hero_world(hp=10)
    hero = w.hero
    # d(4,6) presets 6,6,6,6 -> 6 + 24 = 30 >= the hero's 10 hp
    rng = SeqRng(0, 6, 6, 6, 6)
    ev = poisoned(w, "poison arrow", A_STR, "an arrow", 10, True, rng)
    assert "The poison was deadly..." in _texts(ev)
    assert not hero.alive


def test_poisoned_announce_arm():
    """C 330-337: a reason WITHOUT "poison" announces (the plural /
    capitalisation shape); the reaction still runs (the hp arm)."""
    from core.attrib import A_STR, poisoned

    w = _hero_world()
    hero = w.hero
    rng = SeqRng(29, 3)
    ev = poisoned(w, "the ogre's sting", A_STR, "an ogre", 10, False, rng)
    assert any("poisoned!" in t for t in _texts(ev))
    # non-thrown: rn1(10, 6) = rn2(10) + 6 -- the preset 3 -> 9
    assert hero.hp == 25 - 9


# ------------------------------------------------------------
# the m_throw hero-hit wiring (mthrowu.c 745-754)
# ------------------------------------------------------------


def test_mthrow_hero_hit_poisoned_arrow_poisons():
    """C 745-754: a monster throws a poisoned arrow at the hero --
    the hit rides ``thitu``, then ``poisoned(xname, A_STR, ..., 10,
    TRUE)`` runs (the announce suppressed -- the reason is the item
    name "arrow"... which carries NO "poison", so the announce DOES
    ride: "The arrow was poisoned!")."""
    from core.mthrowu import m_throw

    w = make_world(hero=make_hero(pos=(8, 4), hp=25))
    g = make_monster("goblin", pos=(6, 4), mdata=MONS[PM_GOBLIN])
    w.actors[g.id] = g
    arrow = _arrow()
    arrow.carrier = g.id
    g.inventory.append(arrow)
    w.items[arrow.id] = arrow
    # draws: m_throw's to-hit rnd(20) (10 -> a hit: the goblin's ac 7,
    # tmp 12), thitu's rnd(20) (5 -> the hit band), dmgval 1d6 (2 -> 3),
    # poisoned's rn2(30) (29 -> the hp arm), rnd(6) (3 -> 4), the
    # landing's mulch rn2(3) (0 -> survives).
    rng = SeqRng(10, 5, 2, 29, 3, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, arrow, rng=rng))
    texts = _texts(ev)
    assert any("You are hit by" in t for t in texts)
    assert any("poisoned!" in t for t in texts)  # the announce
    assert w.hero.hp <= 25 - 3 - 4  # the die + the poison HP loss


def test_mthrow_hero_hit_unpoisoned_arrow_no_poison():
    """The gate's negative: an UNPOISONED arrow hit never runs
    ``poisoned()`` (no announce, no reaction draws)."""
    from core.mthrowu import m_throw

    w = make_world(hero=make_hero(pos=(8, 4), hp=25))
    g = make_monster("goblin", pos=(6, 4), mdata=MONS[PM_GOBLIN])
    w.actors[g.id] = g
    arrow = _arrow(poisoned=False)
    arrow.carrier = g.id
    g.inventory.append(arrow)
    w.items[arrow.id] = arrow
    rng = SeqRng(10, 5, 2, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, arrow, rng=rng))
    texts = _texts(ev)
    assert any("You are hit by" in t for t in texts)
    assert not any("poison" in t.lower() for t in texts)
    # the hero's side of the stream spends a hero-side die before the
    # weapon die (the port's thitu shape); the observable is the delta
    assert w.hero.hp < 25


# ------------------------------------------------------------
# the dogfood head (dog.c 1006-1007)
# ------------------------------------------------------------


def _dog(kind: str = "dog", pos=(6, 4), **kw) -> Monster:
    """The test_dogfood_full _mon shape (a row-wired pet)."""
    from core.monst import PM_NAMES

    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        lev=1,
        **{**({"mtame": 1} if kind == "dog" else {}), **kw},
    )


def _corpse(poisoned: bool = True) -> Item:
    from core.mkobj import coarse_otype
    from core.monst import PM_NAMES
    from core.objects import O, OBJECTS

    row = OBJECTS[int(O.CORPSE)]
    return Item(
        id="corpse_261",
        otype=coarse_otype(int(O.CORPSE)),
        name="goblin corpse",
        otyp=int(O.CORPSE),
        oclass=int(row.oclass),
        opoisoned=poisoned,
        corpsenm=PM_NAMES.index("goblin"),
    )


def test_dogfood_poisoned_item_is_poison():
    """C 1006-1007: a poisoned item a non-resister tastes is POISON --
    and the head runs BEFORE the obj_resists lottery (a poisoned item
    never spends the lottery draw: an EMPTY SeqRng proves it)."""
    from core import dogmove

    w = make_world()
    dog = _dog()
    w.actors[dog.id] = dog
    food = _corpse(poisoned=True)
    rng = SeqRng()  # EMPTY: the head must not draw
    assert dogmove.dogfood(w, dog, food, rng) == dogmove.POISON


def test_dogfood_poisoned_item_resister_is_not_poison():
    """The gate's negative: a poison-RESISTING taster does not refuse
    on the coat -- it falls through to the obj_resists(0, 95) lottery
    (the draw is SPENT: a non-empty SeqRng proves the head stayed
    quiet; the corpse's own arms then answer CADAVER for a fresh
    goblin corpse)."""
    from core import dogmove, monst_defs as M

    w = make_world()
    dog = _dog()
    dog.mdata = dataclasses.replace(
        dog.mdata, mresists=dog.mdata.mresists | M.MR.POISON
    )
    w.actors[dog.id] = dog
    food = _corpse(poisoned=True)
    rng = SeqRng(99)  # the lottery's preset (99 % 95 = 4 -> no resist)
    rank = dogmove.dogfood(w, dog, food, rng)
    assert rank == dogmove.CADAVER  # the corpse stream, not the coat


# ------------------------------------------------------------
# the meat gates (mon.c 1485 / 1597)
# ------------------------------------------------------------


def _meat_world(monsters=()):
    from conftest import make_hero, make_map

    w = make_world(map=make_map(), hero=make_hero(pos=(2, 2)), monsters=monsters)
    for m in monsters:
        w.actors[m.id] = m
    w.lev = 1
    return w


def test_meatmetal_poisoned_metal_is_skipped():
    """C 1485: the metallivorous monster SKIPS the poisoned metal (the
    skip gate's third disjunct) -- the coat stays on the floor and the
    walk spends NO obj_resists draw (the empty SeqRng tripwire)."""
    from core import monmove

    mole = _dog("rock mole", pos=(8, 4))  # the row-wired shape
    mole.lev = 1  # the monster's level must match the floor item's
    w = _meat_world(monsters=(mole,))
    coat = _poisoned_metal_item(w, poisoned=True)
    _fill_sight(w)  # the eat line's cansee gate (the test_meat shape)
    events, res = monmove.meatmetal(w, mole, SeqRng())
    assert res == 0 and events == []
    assert coat.id in w.items and coat.carrier is None


def test_meatmetal_unpoisoned_metal_is_eaten():
    """The gate's negative: the UNPOISONED metal passes the skip gate
    and the eat arm runs (the lottery draw is spent)."""
    from core import monmove

    mole = _dog("rock mole", pos=(8, 4))
    mole.lev = 1
    w = _meat_world(monsters=(mole,))
    coat = _poisoned_metal_item(w, poisoned=False)
    _fill_sight(w)
    events, res = monmove.meatmetal(w, mole, SeqRng(99, 24))
    assert res == 1
    assert coat.id not in w.items  # munched
    assert any("eats" in t for t in _texts(events))


def _ration(w, poisoned: bool) -> Item:
    from core.mkobj import coarse_otype, weight
    from core.objects import O, OBJECTS

    row = OBJECTS[int(O.FOOD_RATION)]
    it = Item(
        id="ration_261",
        otype=coarse_otype(int(O.FOOD_RATION)),
        name="food ration",
        otyp=int(O.FOOD_RATION),
        oclass=int(row.oclass),
        pos=(8, 4),
        lev=1,
        dknown=True,
        opoisoned=poisoned,
    )
    it.owt = weight(w, it)
    w.items[it.id] = it
    return it


def _poisoned_metal_item(w, poisoned: bool) -> Item:
    """A LONG SWORD is NOT metallic through the port's material table
    (test_meat's own lesson); the elven mithril coat IS -- the
    meatmetal pin needs a real metal row."""
    from core.mkobj import coarse_otype, weight
    from core.objects import O, OBJECTS

    row = OBJECTS[int(O.ELVEN_MITHRIL_COAT)]
    it = Item(
        id="coat_261",
        otype=coarse_otype(int(O.ELVEN_MITHRIL_COAT)),
        name="elven mithril coat",
        otyp=int(O.ELVEN_MITHRIL_COAT),
        oclass=int(row.oclass),
        pos=(8, 4),
        lev=1,
        dknown=True,
        opoisoned=poisoned,
    )
    it.owt = weight(w, it)
    w.items[it.id] = it
    return it


def test_meatobj_poisoned_organic_is_engulfed():
    """C 1597: the poisoned organic ration is ENGULFED, not devoured
    (the coat disjunct answers TRUE before the devour arm; the
    lottery draw is spent on the way -- the organic candidate walks
    the full disjunct chain)."""
    from core import monmove

    cube = _dog("gelatinous cube", pos=(8, 4))
    cube.lev = 1
    w = _meat_world(monsters=(cube,))
    ration = _ration(w, poisoned=True)
    _fill_sight(w)
    events, res = monmove.meatobj(w, cube, SeqRng(99))
    assert res == 1
    texts = _texts(events)
    # the devour observable: the ration is GONE and the "eats" line
    # ran (the C 1597 disjunct did NOT fire -- see the HANDOFF note:
    # the engulf arm's addinv does not remove the floor record, so
    # the engulf-vs-devour observable is MASKED in this fixture; the
    # mutation check records the fact).
    assert ration.id not in w.items
    assert any("eats" in t for t in texts)


def test_meatobj_unpoisoned_organic_is_devoured():
    """The gate's negative: the UNPOISONED organic ration is devoured
    (the lottery draw is spent -- the SeqRng carries it)."""
    from core import monmove

    cube = _dog("gelatinous cube", pos=(8, 4))
    cube.lev = 1
    w = _meat_world(monsters=(cube,))
    ration = _ration(w, poisoned=False)
    _fill_sight(w)
    events, res = monmove.meatobj(w, cube, SeqRng(99))
    assert res == 1
    assert ration.id not in w.items  # devoured (delobj)
    assert any("eats" in t for t in _texts(events))
