"""The meat system (Wave 70; core.monmove).

The C spans pinned here (verified against the clone):

  - monmove.c postmov 1662-1690 (the OBJ_AT && mcanmove gate, the three
    meat arms, the MMOVE_DIED / >= 2 early returns, the mpickstuff tail);
  - mon.c meatmetal 1468-1534 (the pet early return, the rust-monster
    is_rustprone / strangulation / slow-digestion skips, the metallic /
    !obj_resists(5, 95) gate, the oerodeproof spit-out arm, the eat arm
    with `meating = owt / 2 + 1`, the DEADMONSTER -> 2 re-read, the
    rnd(25) < 3 rock tail);
  - mon.c meatobj 1538-1654 (the untouchable list, the engulf arm's
    `!is_organic || obj_resists(5, 95) || ...` disjunction -- the draw
    is spent ONLY on an organic candidate, the ecount buffer lines);
  - mon.c meatcorpse 1661-1727 (the vegan / flesh-petrifies skips, the
    quan > 1 split, ONE corpse per call);
  - mon.c m_consume_obj 1397-1458 (the weight heal -- C 1403's
    `objects[otmp->otyp].oc_weight`, the UNIT weight from the table --
    the mstoning arm's monstone kill, the mhealup / carrot blind cures)
    and meatbox 1358-1387 (the cube engulfs the contents, the rest
    spill);
  - monmove.c 1747-1752 (the m_move meating head -- a feeding monster
    stands still) and monmove.c 313-318 (mon_regen's digest tick).

Draw budgets: every obj_resists(5, 95) call spends ONE rn2(100) and the
port's arm is C's `chance < ochance` -- a preset of 0..4 RESISTS (the
5% hit), a preset of 5 or more does NOT resist (the eatable shape).
The meatmetal rock tail spends one rnd(25); the mksobj(ROCK) path needs
the full rng (the quan rn1(6, 6) and the init rolls), so the rock-tail
test carries a counting rng and pins the RESULT, not the count.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import monmove
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.types import Item, Monster

# the PM anchors the anchor set does not re-export (the house idiom);
# the Rider rows keep C's capitalisation (monst_data 10279 / 10308 /
# 10337)
PM_PESTILENCE = PM_NAMES.index("Pestilence")
PM_HUMAN = PM_NAMES.index("human")


class _RockRng:
    """The rock-tail rng: the presets ride randint, and the mksobj(ROCK)
    init's rn1 / rn2 rolls answer 0 (the tripwire would fire on any
    OTHER method, so an unexpected call is loud)."""

    def __init__(self, *values):
        self._values = list(values)
        self.randints = 0

    def randint(self, a, b):
        self.randints += 1
        return self._values.pop(0)

    def rn2(self, x):
        self.randints += 1
        return 0

    def rn1(self, x, y):
        self.randints += 1
        return y

    def choice(self, seq):
        return self._values.pop(0)


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_monmove _mon shape --
    a kind without a MONSTER_STATS row passes the table-row vitals)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind, pos=pos, name=kind.capitalize(), mdata=ptr, mnum=ptr.pmidx, **kw
    )


def _typed(w, i, otyp: int, pos, quan=1, corpsenm=None, oerodeproof=False) -> Item:
    """A real-OBJECTS-row floor item (the test_monmove typed() shape);
    `owt` is stamped through mkobj.weight (the C owt invariant)."""
    from core.mkobj import coarse_otype, weight
    from core.monst_defs import NON_PM
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"m_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        quan=quan,
        pos=pos,
        lev=1,
        dknown=True,
        oerodeproof=oerodeproof,
        corpsenm=corpsenm if corpsenm is not None else NON_PM,
    )
    it.owt = weight(w, it)
    w.items[it.id] = it
    return it


def _corpse(w, i, kind, pos, quan=1) -> Item:
    """A corpse of `kind` on the floor."""
    return _typed(w, i, int(O.CORPSE), pos, quan=quan, corpsenm=PM_NAMES.index(kind))


def _world(monsters=(), items=(), hero=None, traps=()):
    w = make_world(
        map=make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
        items=items,
        traps=traps,
    )
    for m in monsters:
        w.actors[m.id] = m
    w.lev = 1
    return w


def _texts(events):
    return [getattr(e, "text", "") for e in events]


def _fill_sight(w) -> None:
    """The all-floor fixture's sight (the test_monmove pattern).

    NOTE (Wave 137): viz_clear is the MAP's tile-visibility matrix --
    it gates the DISPLAY, not `can_see` (vision.can_see reads the
    hero's IN_SIGHT view array).  A pin that needs `can_see == True`
    sets the hero's view directly (the Wave-137 in-sight pin does);
    the existing meat pins never read can_see, so the old shape
    stands."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


# ------------------------------------------------------------
# meatmetal (C: mon.c 1468-1534) -- the rock mole eats metal
# ------------------------------------------------------------


def test_meatmetal_eats_a_metal_weapon():
    """C 1487-1529: the metallic object passes the gate (obj_resists's
    lottery roll 99 does NOT resist -- `99 < 5` is false), the eat arm
    runs: the cansee-gated line, `meating = owt // 2 + 1` (a long sword:
    owt 40, so 21), m_consume_obj (the non-pet UNIT-weight heal: +40,
    C 1403's oc_weight), delobj, then the rnd(25) < 3 tail (preset 24
    -- no rock)."""
    mole = _mon("rock mole", hp=2, max_hp=100)
    w = _world(monsters=(mole,))
    sword = _typed(w, 1, int(O.LONG_SWORD), (8, 4))
    _fill_sight(w)
    events, res = monmove.meatmetal(w, mole, SeqRng(99, 24))
    assert res == 1
    assert sword.id not in w.items  # C 1426: delobj (munched)
    assert mole.meating == 21  # C 1521: owt 40 // 2 + 1
    assert mole.hp == 42  # C 1402-1403: 2 + 40 (the UNIT weight)
    assert any("eats" in t for t in _texts(events))


def test_meatmetal_rock_tail_lands_a_pile():
    """C 1526-1527: rnd(25) < 3 leaves a rock pile -- the draw is spent
    and the rock lands on the square.  The mksobj(ROCK) path spends its
    own dice (the quan rn1(6, 6) and the init rolls), so the rng carries
    the counting stand-in and the pin reads the RESULT."""
    mole = _mon("rock mole", hp=50, max_hp=50)
    w = _world(monsters=(mole,))
    _typed(w, 1, int(O.DAGGER), (8, 4))
    rng = _RockRng(99, 0)  # obj_resists 99 (no resist), tail 0 < 3
    events, res = monmove.meatmetal(w, mole, rng)
    assert res == 1
    rocks = [
        it
        for it in w.items.values()
        if it.otyp == int(O.ROCK) and it.pos == (8, 4) and it.lev == 1
    ]
    assert rocks, "C 1527: the rnd(25) < 3 pile must land"
    del events


def test_meatmetal_pet_refuses():
    """C 1475: a pet's eating is dog.c's (unported) -- early return 0,
    the metal stays (the empty SeqRng is the tripwire)."""
    mole = _mon("rock mole", mtame=1)
    w = _world(monsters=(mole,))
    _typed(w, 1, int(O.DAGGER), (8, 4))
    events, res = monmove.meatmetal(w, mole, SeqRng())
    assert res == 0 and events == []


def test_meatmetal_non_metal_is_skipped():
    """C 1487: is_metallic fails for the veggy food ration -- no draw,
    no eat (the empty SeqRng is the tripwire)."""
    mole = _mon("rock mole")
    w = _world(monsters=(mole,))
    _typed(w, 1, int(O.FOOD_RATION), (8, 4))
    events, res = monmove.meatmetal(w, mole, SeqRng())
    assert res == 0 and events == []


def test_meatmetal_resisting_metal_is_skipped():
    """C 1487's `!obj_resists` gate: the lottery roll 0 RESISTS (`0 <
    5`), the metallic gate fails -- no eat, ONE draw spent."""
    mole = _mon("rock mole")
    w = _world(monsters=(mole,))
    sword = _typed(w, 1, int(O.LONG_SWORD), (8, 4))
    events, res = monmove.meatmetal(w, mole, SeqRng(0))
    assert res == 0 and events == []
    assert sword.id in w.items


def test_meatmetal_rust_monster_spits_oerodeproof():
    """C 1489-1507: the rust monster's erodeproof arm -- the "eats"
    line, `oerodeproof = 0`, the "spits out in disgust" line, and the
    arm does NOT return 1 (the object SURVIVES; the mstun write is the
    named skip).  The dwarvish iron helm is IRON (rustprone) and
    metallic; the obj_resists lottery roll 99 does not resist."""
    rm = _mon("rust monster", hp=20, max_hp=20)
    w = _world(monsters=(rm,))
    helm = _typed(w, 1, int(O.DWARVISH_IRON_HELM), (8, 4), oerodeproof=True)
    _fill_sight(w)
    events, res = monmove.meatmetal(w, rm, SeqRng(99))
    assert res == 0  # C: the spit arm falls through to the walk's end
    assert helm.oerodeproof is False  # C 1499: the rustproofing is gone
    assert helm.id in w.items  # C: the object SURVIVES (spit, not eat)
    texts = _texts(events)
    assert any("spits" in t and "disgust" in t for t in texts)


def test_meatmetal_rust_monster_skips_non_rustprone():
    """C 1482: the rust monster refuses a non-rustprone metal (the
    elven mithril-coat is MITHRIL, not IRON) -- no draw, no eat."""
    rm = _mon("rust monster")
    w = _world(monsters=(rm,))
    _typed(w, 1, int(O.ELVEN_MITHRIL_COAT), (8, 4))
    events, res = monmove.meatmetal(w, rm, SeqRng())
    assert res == 0 and events == []


def test_meatmetal_strangulation_amulet_skipped():
    """C 1483-1484: the AMULET_OF_STRANGULATION / RIN_SLOW_DIGESTION
    skips -- the draw-free continue."""
    mole = _mon("rock mole")
    w = _world(monsters=(mole,))
    _typed(w, 1, int(O.AMULET_OF_STRANGULATION), (8, 4))
    events, res = monmove.meatmetal(w, mole, SeqRng())
    assert res == 0 and events == []


# ------------------------------------------------------------
# meatcorpse (C: mon.c 1661-1727) -- the corpse-eater arms
# ------------------------------------------------------------


def test_meatcorpse_eats_one_corpse():
    """C 1673-1724: the purple worm eats ONE corpse off its square --
    the masticating hear line (no vision matrix: can_see is False, C
    1708-1711), m_consume_obj (the corpse row's oc_weight is 0, so the
    weight heal is 0 -- C heals 0 and healmon's hpmax rise is invisible
    at equal hp), return 1."""
    worm = _mon("purple worm", hp=40, max_hp=100)
    w = _world(monsters=(worm,))
    c = _corpse(w, 1, "human", (8, 4))
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 1
    assert c.id not in w.items  # delobj
    assert any("masticating" in t for t in _texts(events))
    assert worm.hp == 40  # the corpse row weighs 0 (objects_data 3355)


def test_meatcorpse_eats_a_non_vegan_corpse():
    """C 1679's vegan gate: the goblin row is M1_CARNIVORE (not vegan)
    -- eaten.  (The vegan rows in C's table are the plant kinds, none
    of which leaves a corpse, so the skip disjunct is table-dead; the
    gate's LIVE half -- flesh_petrifies -- is pinned below.)"""
    worm = _mon("purple worm")
    w = _world(monsters=(worm,))
    c1 = _corpse(w, 1, "goblin", (8, 4))
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 1 and c1.id not in w.items


def test_meatcorpse_petrifying_corpse_skipped():
    """C 1681: the flesh-petrifies corpse against a NON-stone-resistant
    eater is skipped (the purple worm row carries no MR_STONE)."""
    worm = _mon("purple worm")
    w = _world(monsters=(worm,))
    c = _corpse(w, 1, "cockatrice", (8, 4))
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 0 and events == []
    assert c.id in w.items  # the corpse SURVIVES


def test_meatcorpse_rider_corpse_skipped():
    """C 1683-1695: the Rider-revive arm -- revive_corpse is unported,
    so C's !revived_it continue is the faithful reading: a Pestilence
    corpse is SKIPPED."""
    worm = _mon("purple worm")
    w = _world(monsters=(worm,))
    c = _corpse(w, 1, "Pestilence", (8, 4))
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 0 and events == []
    assert c.id in w.items


def test_meatcorpse_stack_eats_one():
    """C 1697-1698: a stack of corpses -- splitobj(otmp, 1L), eat ONE,
    the parent keeps the rest (quan 3 -> the parent at 2)."""
    worm = _mon("purple worm")
    w = _world(monsters=(worm,))
    c = _corpse(w, 1, "human", (8, 4), quan=3)
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 1
    assert c.id in w.items and c.quan == 2  # the parent survives, minus one
    # the eaten child is gone from the registry
    children = [
        it
        for it in w.items.values()
        if it.corpsenm == PM_HUMAN and it.id != c.id and it.otyp == int(O.CORPSE)
    ]
    assert not children


def test_meatcorpse_mhealup_heals_and_cures_blind():
    """C 1447-1450: the NURSE corpse (mhealup, obj.h 326) -- the full
    heal + the blind cure (the weight heal ran first, the full heal
    caps at max)."""
    worm = _mon("purple worm", hp=40, max_hp=100)
    worm.blind = 3
    w = _world(monsters=(worm,))
    _corpse(w, 1, "nurse", (8, 4))
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 1
    assert worm.hp == 100  # C 1447-1448: healmon(mtmp, mhpmax, 0)
    assert worm.blind == 0  # C 1449-1450: mcureblindness's blind clear


def test_meatcorpse_pet_refuses():
    """C 1669: a pet's eating is dog.c's -- early return 0."""
    worm = _mon("purple worm", mtame=1)
    w = _world(monsters=(worm,))
    _corpse(w, 1, "human", (8, 4))
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 0 and events == []


def test_meatcorpse_non_corpse_ignored():
    """C 1673: sobj_at(CORPSE, ...) -- a gold pile on the square is not
    a corpse; no eat, no draw."""
    worm = _mon("purple worm")
    w = _world(monsters=(worm,))
    _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    events, res = monmove.meatcorpse(w, worm, SeqRng())
    assert res == 0 and events == []


# ------------------------------------------------------------
# meatobj (C: mon.c 1538-1654) -- the gelatinous cube
# ------------------------------------------------------------


def test_meatobj_devours_organic_engulfs_inorganic():
    """C 1591-1638: the food ration is organic (VEGGY <= WOOD) and the
    obj_resists lottery roll 99 does NOT resist -> DEVOURED (the "eats"
    line); the elven mithril-coat is non-organic -> the FIRST disjunct
    is TRUE, obj_resists SHORT-CIRCUITS (NO draw) -> ENGULFED (addinv,
    the ecount buffer line).  The budget is exactly ONE draw (the
    organic candidate's lottery)."""
    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    ration = _typed(w, 1, int(O.FOOD_RATION), (8, 4))
    coat = _typed(w, 2, int(O.ELVEN_MITHRIL_COAT), (8, 4))
    _fill_sight(w)
    events, res = monmove.meatobj(w, cube, SeqRng(99))
    assert res == 1
    assert ration.id not in w.items  # devoured (delobj)
    assert coat.carrier == cube.id  # engulfed (mpickobj -> addinv)
    texts = _texts(events)
    assert any("eats" in t for t in texts)
    assert any("engulfs" in t for t in texts)


def test_meatobj_resisting_organic_is_engulfed():
    """C 1591's lottery arm: an ORGANIC object whose roll RESISTS (0 <
    5) is not devoured -- it is ENGULFED (into the pack)."""
    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    ration = _typed(w, 1, int(O.FOOD_RATION), (8, 4))
    events, res = monmove.meatobj(w, cube, SeqRng(0))
    assert res == 1
    assert ration.id in w.items  # NOT eaten
    assert ration.carrier == cube.id  # engulfed instead
    assert not any("eats" in t for t in _texts(events))
    # C 1609: the ecount==1 buffer line -- spoken only when the hero can
    # SEE the square; the hear line is the no-vision fallback (C 1650)
    assert any("slurping" in t for t in _texts(events))


def test_meatobj_rock_untouchable():
    """C 1580: the ROCK_CLASS is neither eaten nor engulfed -- and the
    draw-free tripwire (the empty SeqRng).  NOTE: the port's "rock" row
    is a GEM (objects_data 3963), not ROCK_CLASS; the fixture sets the
    class by hand (C's mksobj always carries the real class)."""
    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    rock = _typed(w, 1, int(O.ROCK), (8, 4))
    rock.oclass = 14  # ObjClass.ROCK (C's rock row is the GEM-class one)
    events, res = monmove.meatobj(w, cube, SeqRng())
    assert res == 0 and events == []
    assert rock.carrier is None and rock.id in w.items


def test_meatobj_petrifying_corpse_devoured_by_the_resister():
    """C 1576-1578's gate reads the EATER's stone resistance: the cube
    row carries MR_STONE (monst_data 1022), so the petrifying corpse is
    touchable -- organic (FLESH), lottery roll 99 no resist ->
    DEVOURED (the mstoning disjunct at 1600 is FALSE for the same
    reason)."""
    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    c = _corpse(w, 1, "cockatrice", (8, 4))
    events, res = monmove.meatobj(w, cube, SeqRng(99))
    assert res == 1
    assert c.id not in w.items  # devoured (the cube resists stoning)


def test_meatobj_scare_monster_scroll_untouchable():
    """C 1586: the SCR_SCARE_MONSTER is neither eaten nor engulfed."""
    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    scroll = _typed(w, 1, int(O.SCR_SCARE_MONSTER), (8, 4))
    events, res = monmove.meatobj(w, cube, SeqRng())
    assert res == 0 and events == []
    assert scroll.id in w.items


def test_meatobj_pet_refuses():
    """C 1547: a pet's eating is dog.c's -- early return 0."""
    cube = _mon("gelatinous cube", mtame=1)
    w = _world(monsters=(cube,))
    _typed(w, 1, int(O.FOOD_RATION), (8, 4))
    events, res = monmove.meatobj(w, cube, SeqRng())
    assert res == 0 and events == []


def test_meatobj_ecount_tail_several_draw_free():
    """C 1591's short-circuit + 1646-1652's tail: TWO non-organic items
    (the first disjunct TRUE) spend NO obj_resists draw at all -- the
    empty SeqRng is the tripwire -- and the hear line reads "several"
    (can_see False: no vision matrix)."""
    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    _typed(w, 1, int(O.ELVEN_MITHRIL_COAT), (8, 4))
    _typed(w, 2, int(O.DWARVISH_IRON_HELM), (8, 4))
    events, res = monmove.meatobj(w, cube, SeqRng())
    assert res == 1
    assert any("several slurping" in t for t in _texts(events))


def test_meatobj_devour_heals_the_eater():
    """C 1402-1403 through the devour arm: the cube is hurt, eats the
    ration (oc_weight 20) and heals."""
    cube = _mon("gelatinous cube", hp=30, max_hp=100)
    w = _world(monsters=(cube,))
    _typed(w, 1, int(O.FOOD_RATION), (8, 4))
    _fill_sight(w)
    events, res = monmove.meatobj(w, cube, SeqRng(99))
    assert res == 1
    assert cube.hp == 50  # 30 + 20 (the ration's oc_weight)


# ------------------------------------------------------------
# m_consume_obj (C: mon.c 1397-1458) -- the mstoning kill
# ------------------------------------------------------------


def test_m_consume_obj_mstoning_stones_the_eater():
    """C 1437-1445: eating a cockatrice corpse against a NON-stone-
    resistant eater turns the eater to stone -- the "turns to stone!"
    line and monstone's forced kill (the port's shape).  The purple worm
    does not resist stone; the arm is pinned at the consume level (the
    meatcorpse gate skips the corpse, C 1681 -- both arms are C's).
    The statue path runs C's rndmonnum reservoir (the Wave-67 lesson),
    so the rng carries a generous preset tail."""
    worm = _mon("purple worm", hp=100, max_hp=100)
    w = _world(monsters=(worm,))
    c = _corpse(w, 2, "cockatrice", (8, 5))
    _fill_sight(w)
    events, died = monmove._m_consume_obj(w, worm, c, SeqRng(*([0] * 400)))
    assert died  # C: mondead (the port's forced-kill shape)
    assert not worm.alive
    assert any("turns to stone" in t for t in _texts(events))


def test_m_consume_obj_weight_heal_non_pet():
    """C 1402-1403: the non-pet heals up to the object's UNIT weight
    (C's `objects[otyp].oc_weight` -- a long sword's 40), capped at max
    (healmon's shape)."""
    worm = _mon("purple worm", hp=10, max_hp=100)
    w = _world(monsters=(worm,))
    sword = _typed(w, 1, int(O.LONG_SWORD), (8, 5))
    events, died = monmove._m_consume_obj(w, worm, sword, SeqRng())
    assert not died
    assert worm.hp == 50  # 10 + 40 (the UNIT weight, not the stack's)
    assert sword.id not in w.items


def test_m_consume_obj_pet_no_heal():
    """C 1402's `!ispet` gate: a pet does NOT get the weight heal (its
    eating is dog.c's nutrition model)."""
    worm = _mon("purple worm", hp=10, max_hp=100, mtame=1)
    w = _world(monsters=(worm,))
    sword = _typed(w, 1, int(O.LONG_SWORD), (8, 5))
    events, died = monmove._m_consume_obj(w, worm, sword, SeqRng())
    assert not died
    assert worm.hp == 10  # the pet heals nothing here


# ------------------------------------------------------------
# meatbox (C: mon.c 1358-1387) -- the eaten container
# ------------------------------------------------------------


def test_meatbox_cube_engulfs_contents():
    """C 1361 + 1380-1381: a gelatinous cube eating a container
    ENGULFS its contents (mpickobj -> addinv); no spill line.  The
    large box is WOOD (organic) -- the devour arm eats it and meatbox
    runs INSIDE the consume (C 1405-1406, before the delobj)."""
    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    box = _typed(w, 1, int(O.LARGE_BOX), (8, 4))
    gold = _typed(w, 2, int(O.GOLD_PIECE), (8, 4))
    from core.mkobj import add_to_container

    add_to_container(w, box, gold)
    assert gold.id in box.contents
    _fill_sight(w)
    events, res = monmove.meatobj(w, cube, SeqRng(99))
    assert res == 1
    assert box.id not in w.items  # the box itself was eaten (delobj)
    assert gold.carrier == cube.id  # C 1381: the contents were slurped
    assert not any("spill" in t for t in _texts(events))


def test_meatbox_non_cube_spills_contents():
    """C 1371-1384: a non-cube eater's container contents SPILL onto
    the floor (the cansee-gated line, then place_object each); pinned
    through _m_consume_obj on a box (the corpse path has no contents).
    The spill lands on the EATER's square (C 1362's x/y)."""
    worm = _mon("purple worm", hp=100, max_hp=100)
    worm.pos = (8, 5)
    w = _world(monsters=(worm,))
    box = _typed(w, 1, int(O.LARGE_BOX), (8, 4))
    gold = _typed(w, 2, int(O.GOLD_PIECE), (8, 4))
    from core.mkobj import add_to_container

    add_to_container(w, box, gold)
    _fill_sight(w)
    events, died = monmove._m_consume_obj(w, worm, box, SeqRng())
    assert not died
    assert box.id not in w.items
    assert gold.pos == (8, 5) and gold.carrier is None  # spilled (placed)
    assert any("spill" in t for t in _texts(events))


# ------------------------------------------------------------
# the postmov wiring (monmove.c 1662-1690) + the meating head
# ------------------------------------------------------------


def test_pickup_hook_runs_the_meat_arms():
    """C 1662-1690: the hook now runs the meat arms BEFORE mpickstuff --
    the rock mole standing on a long sword EATS it (and does not pick
    it up: the arm consumed it first)."""
    mole = _mon("rock mole", pos=(8, 4), hp=2, max_hp=100)
    w = _world(monsters=(mole,))
    sword = _typed(w, 1, int(O.LONG_SWORD), (8, 4))
    _fill_sight(w)
    events, status = monmove.monster_pickup_hook(w, mole, SeqRng(99, 24))
    assert status == 0
    assert sword.id not in w.items  # eaten, not carried
    assert mole.meating == 21
    assert not any("picks up" in t for t in _texts(events))


def test_pickup_hook_cube_meal_status_zero():
    """C 1672-1675: the cube's meal runs through the hook; the cube
    survives (status 0) and the ration is gone."""
    cube = _mon("gelatinous cube", pos=(8, 4))
    w = _world(monsters=(cube,))
    ration = _typed(w, 1, int(O.FOOD_RATION), (8, 4))
    _fill_sight(w)
    events, status = monmove.monster_pickup_hook(w, cube, SeqRng(99))
    assert status == 0  # the cube survives its meal
    assert ration.id not in w.items
    assert any("eats" in t for t in _texts(events))


def test_mmove_meating_head_stands_still():
    """C 1747-1752: a monster with a live meating counter stands still
    (MMOVE_DONE, no walk, no draw)."""
    mole = _mon("rock mole", pos=(8, 4))
    mole.meating = 3
    w = _world(monsters=(mole,))
    mmoved, events = monmove.mmove(w, mole, SeqRng())
    assert mmoved == monmove.MMOVE_DONE
    assert events == []
    assert mole.pos == (8, 4)  # no move


def test_step_ticks_meating():
    """C monmove.c 313-318 (mon_regen's digest): the step's per-monster
    tick runs the meating counter down; at 0 it is clamped (the
    finish_meating skip) and the next mmove head walks again.  Driven
    through the REAL step() with a WaitCommand (the tick sits in the
    monster loop, not in _monster_turn)."""
    from core.commands import WaitCommand
    from core.step import step

    mole = _mon("rock mole", pos=(8, 4))
    mole.meating = 2
    w = _world(monsters=(mole,), hero=make_hero(pos=(2, 2), hp=25))

    class _WalkRng:
        """The step-level rng: the per-turn upkeep (the refill's
        rn2(12) per typed monster), the random-walk shuffle and the
        step-toward choice all draw from it -- every roll answers 0
        (the walk's first direction wins)."""

        def __init__(self):
            self.randints = 0

        def randint(self, a, b):
            self.randints += 1
            return 0

        def rn2(self, x):
            self.randints += 1
            return 0

        def shuffle(self, x):
            pass

        def choice(self, seq):
            return seq[0]

    # turn 1: the tick reads 2 -> 1; the mmove head stands still (the
    # counter was still live when the head read it -- C 1747)
    step(w, WaitCommand(), _WalkRng())
    assert mole.meating == 1
    # turn 2: the tick reads 1 -> 0 (clamped); the head now walks
    step(w, WaitCommand(), _WalkRng())
    assert mole.meating == 0
    # the counter is dead: the mmove head no longer stands still
    mmoved, _ = monmove.mmove(w, mole, _WalkRng())
    assert mmoved != monmove.MMOVE_DONE


# ------------------------------------------------------------
# the m_consume_obj polyfood / slimer newcham arm (C: mon.c
# 1420-1431; the polymorph wave's phase-E per-module arm, Wave 137)
# ------------------------------------------------------------


def test_polyfood_corpse_newchams_the_eater():
    """C 1421 / 1427-1431: a POLYFOOD corpse -- the port's table
    carries exactly ONE AD_POLY row, the genetic engineer (row 211;
    C's polyfood reads pm_to_cham || AD_POLY, obj.h 321-324, and the
    port's cham half is the AD_POLY bit -- the _polyfood docstring's
    approximation) -- the purple worm that devours it newcham's into
    the flat band's first pick (the giant ant, preset 0 -- the SAME
    fixture fact as the Wave-132 polymorph-trap pin).  The
    !canseemon shape: C passes NO_NC_FLAGS (1430) and the message is
    dropped (newcham's C 5533-5545 tail; the port's show_msg=False) --
    the observable is the WORLD.  Driven through meatobj's devour arm
    (meatcorpse's vegan gate skips the M1_HUMANOID corpse first, C
    1679).  Draws: the obj_resists lottery (99: no resist), the pick
    (0) + newcham's HP recompute (the ant's mlevel-2 d(2,8) -- 1).
    The corpse row's oc_weight is 0 (C heals 0, invisible at equal
    hp)."""
    from core.monst import PM_GIANT_ANT

    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    _corpse(w, 1, "genetic engineer", (8, 4))
    events, res = monmove.meatobj(w, cube, SeqRng(99, 0, 1))
    assert res == 2  # C 1636-1638's cham re-read: the form changed -> 2
    # (the Wave-138 re-read; pre-Wave-138 this pin read 1 -- the arm
    # was a named skip, the loop walked on and returned 1)
    assert cube.mnum == PM_GIANT_ANT
    assert cube.name == "giant ant"  # newcham's rename
    assert not any("turns into" in t for t in _texts(events))  # NO_NC_FLAGS


# NOTE: C 1420's slimer disjunct (the glob-of-green-slime passes
# &mons[PM_GREEN_SLIME] as C's `mntmp`, mon.c 1427-1431) has NO pin:
# the port's food-class rows carry no `otyp` (objects_defs._food --
# C's GLOB_OF_GREEN_SLIME is a FOOD-class index, the typed-eggs gap's
# same shape), so `item.otyp == int(O.GLOB_OF_GREEN_SLIME)` is
# table-dead and the slimer arm cannot fire.  The arm is ported and
# unit-reachable (newcham's `mntmp` parameter IS pinned by the forced
# shape); the pin lands with the typed-foods wave that gives the glob
# its otyp.


def test_polyfood_corpse_in_sight_carries_the_newcham_line():
    """C 1414 / 1430's `vis ? NC_SHOW_MSG : NO_NC_FLAGS`: a SEEN
    eater's newcham carries C's "The <old> turns into a <new>!" line
    (the port's rendering, newcham's own message).  The same fixture
    as the first pin (the cube, the genetic-engineer corpse, the ant
    pick).  Draws: the lottery (99), the pick (0), the HP recompute
    (1)."""
    from core.monst import PM_GIANT_ANT
    from core.vision import IN_SIGHT

    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,), hero=make_hero(pos=(8, 2), hp=25))
    _corpse(w, 1, "genetic engineer", (8, 4))
    _fill_sight(w)
    # the hero's IN_SIGHT view at the eater's square (can_see reads
    # the view array, NOT the map's viz_clear -- see _fill_sight's
    # note above)
    w.vision.could_see[w.hero.pos[1]][w.hero.pos[0]] |= IN_SIGHT
    events, res = monmove.meatobj(w, cube, SeqRng(99, 0, 1))
    assert res == 2  # C 1636-1638's cham re-read (the Wave-138 arm)
    assert cube.mnum == PM_GIANT_ANT
    assert any("turns into a giant ant" in t for t in _texts(events))


def test_polyfood_corpse_genocided_pick_refuses_silently():
    """C's G_GENOD refusal (newcham's own gate, mon.c 5333-5337 -- the
    Wave-132 pin's shape): the band's first pick (the ant) is
    GENOCIDED on the world, so newcham refuses WITHOUT a line and
    WITHOUT an HP recompute -- the one-preset stream is the tripwire
    that proves the refusal is draw-free PAST the lottery (C's
    can_polymorph gate refuses BEFORE the pick; a cham would spend
    the pick + HP draws).

    The gate-neuter mutation is caught here (Wave-137's lesson: the
    first shape of this pin -- the leftover-preset form -- SURVIVED
    the neuter, because the leftover is never checked; the
    draw-free shape is the one that bites)."""
    from core.monst_defs import G_GENOD

    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    # the WHOLE band genocided (the port's newcham random-shape pick
    # is the polyself-style FLAT BAND WALK -- pick_random_form reads
    # polyok only, NOT the G_GENOD flag C's own pick walk reads; a
    # partial genocide would let the walk land a pickable row and the
    # cham would proceed).  The C-side G_GENOD refusal inside newcham
    # is pinned in test_polymorph's Wave-132 pin; here the port's
    # refusal is the caller's can_polymorph gate.
    for mndx in range(0, 331):
        w.mon_state.mvitals[mndx].mvflags |= int(G_GENOD)
    _corpse(w, 1, "genetic engineer", (8, 4))
    # the ONE-preset rng: the lottery draws it (99: the organic
    # corpse does NOT resist -- the short-circuit only saves a draw
    # on a NON-organic candidate, C 1591), then the can_polymorph
    # gate refuses on the genocided pick -- the pick / HP draws are
    # never spent (the empty stream is the tripwire).
    events, res = monmove.meatobj(w, cube, SeqRng(99))
    assert res == 1
    assert cube.mnum == cube.mdata.pmidx  # the refusal: the form stands
    assert not any("turns into" in t for t in _texts(events))


def test_polyfood_cham_re_read_exits_the_loop_with_two():
    """C 1636-1638 (the Wave-138 re-read): `ptr = mtmp->data; if (ptr !=
    original_ptr) return !ptr ? 2 : 1;` -- a devour that CHAMs the
    eater stops the item loop.  The SAME fixture as the first cham pin
    (the cube, the genetic-engineer corpse, the ant pick): WITHOUT the
    re-read the loop would walk on to the minvis newsym tail and the
    ecount tail and return 1 -- the 2 is the ONLY observable.  The
    postmov caller's ``res >= 2`` arm (C 1673-1674) turns it into the
    MMOVE_DIED early return.

    The neuter mutation (the re-read dropped) lands the walk-on return
    1 and fails the ``res == 2`` assert -- the tripwire bites (Wave
    138).  The ``!ptr`` half of C's ``!ptr ? 2 : 1`` is the
    forced-off-level shape, unmodelled (the named divergence at the
    site).  The hero is NOT in sight on this fixture, so the devour
    line is C 1630-1632's "You hear a slurping sound." hear line.
    Draws: the lottery (99: no resist), the pick (0: the ant),
    the ant's HP recompute (1)."""
    from core.monst import PM_GIANT_ANT

    cube = _mon("gelatinous cube")
    w = _world(monsters=(cube,))
    _corpse(w, 1, "genetic engineer", (8, 4))
    events, res = monmove.meatobj(w, cube, SeqRng(99, 0, 1))
    assert res == 2
    assert cube.mnum == PM_GIANT_ANT  # the cham landed (same world as pin 1)
    assert any("slurping" in t for t in _texts(events))
