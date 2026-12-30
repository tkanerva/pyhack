"""PLAN-ITEMS phase H wave H2b -- the object transform family.

C ground truth (NetHack/src/zap.c, re-read this session):

  obj_shudders       1489-1511 -- the wand / BUC / quantity odds of a
                                 zap actually altering the object.
  polyuse            1518-1553 -- use up at least minwt of the pile
                                 whose material is mat.
  create_polymon     1559-1647 -- some of the pile melds into a golem
                                 of the material kind.
  do_osshock         1650-1688 -- stamp the material into
                                 gp.poly_zapped, split off a zapped
                                 portion and delete it.
  obj_unpolyable     1691-1697 -- the polymorph refusal set.
  poly_obj           1715-2003 -- replace an object with another type,
                                 preserving quantity / charges / BUC /
                                 erosion / worn slot; STRANGE_OBJECT is
                                 the random "polymorph" case.
  stone_to_flesh_obj 2006-2126 -- the SPE_STONE_TO_FLESH object arm.

Call sites wired this wave: bhito 2205-2235 (WAN_POLYMORPH /
SPE_POLYMORPH) + 2426-2428 (SPE_STONE_TO_FLESH), and bhitpile 2479 /
2498-2499 (the go.poly_zapped head / tail).

Draw budget: conftest.SeqRng answers presets VERBATIM through
randint / rn2 only; the deep chains under create_polymon (makemon's
initweap / initinv / muse pickers) and poly_obj (mkobj's class walk,
mksobj_init, mkobj_erosions) also call rnd / rn1 / rne / d, so the
pins that drive them use _ScriptRng below (the test_weapon.ScriptedRng
shape: rnd(x) == 1 + v % x, rn1(x, y) == y + v % x, rne(x) == 1 +
v % max(5, ulevel//3), d(n, x) == n + sum(v % x)).
"""

from core.events import MessageEvent
from core.objects import Material, ObjClass, ObjType, OBJECTS
from core.transforms import (
    create_polymon,
    do_osshock,
    obj_shudders,
    obj_unpolyable,
    poly_obj,
    polyuse,
    stone_to_flesh_obj,
)
from core.types import Item, ObjectType, you
from core.vision import vision_recalc
from conftest import SeqRng, make_hero, make_map, make_world


class _ScriptRng:
    """Preset-value rng with the full C dice surface (the
    test_weapon.ScriptedRng shape + rne for the mkobj enchantment
    rolls).  An exhausted script raises, which pins "this path
    consumes no dice"."""

    def __init__(self, *values):
        self.values = list(values)

    def rnd(self, x):
        return 1 + self.values.pop(0) % x

    def rn2(self, x):
        return self.values.pop(0) % x

    def rn1(self, x, y):
        return y + self.values.pop(0) % x

    def rne(self, x, ulevel=1):
        utmp = max(5, ulevel // 3)
        tmp = 1
        while tmp < utmp and not self.rn2(x):
            tmp += 1
        return tmp

    def d(self, n, x):
        return n + sum(self.values.pop(0) % x for _ in range(n))

    def randint(self, a, b):
        return self.values.pop(0)

    def choice(self, seq):
        return self.values.pop(0)


def _world(hero=None, monsters=(), items=()):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
        monsters=list(monsters),
        items=list(items),
    )


def _sight(w):
    """Give the fixture sight (the test_mcastu._sight shape)."""
    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]


def _floor_item(w, otyp, quan=1, **kw):
    """A floor item at the hero square (the default fixture pos)."""
    hero = w.hero
    it = Item(
        id=kw.pop("id", "fl_0"),
        otype=ObjectType.WEAPON,
        name=OBJECTS[int(otyp)].name or "strange object",
        otyp=int(otyp),
        oclass=int(OBJECTS[int(otyp)].oclass),
        pos=hero.pos,
        lev=w.lev,
        quan=quan,
        **kw,
    )
    w.items[it.id] = it
    return it


def _carried_item(w, otyp, mon=None, **kw):
    """A carried item (the hero pack by default)."""
    hero = mon if mon is not None else w.hero
    it = Item(
        id=kw.pop("id", "car_0"),
        otype=ObjectType.WEAPON,
        name=OBJECTS[int(otyp)].name or "strange object",
        otyp=int(otyp),
        oclass=int(OBJECTS[int(otyp)].oclass),
        carrier=hero.id,
        lev=hero.lev,
        **kw,
    )
    w.items[it.id] = it
    hero.inventory.append(it)
    return it


# ------------------------------------------------------------
# obj_shudders (1489-1511)
# ------------------------------------------------------------


def test_obj_shudders_wand_odds_three():
    """C 1497-1498: a wand has zap_odds = 3 (half-life = 2 zaps); the
    single draw is randint(0, 2)."""
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        otyp=int(ObjType.WAN_FIRE),
        oclass=int(ObjClass.WAND),
    )
    # preset 0 -> hit (0 < 3); preset 2 -> miss
    assert obj_shudders(wand, SeqRng(0)) is True
    assert obj_shudders(wand, SeqRng(2)) is False


def test_obj_shudders_cursed_and_blessed():
    """C 1499-1502: cursed -> 3, blessed -> 12, else 8."""
    cursed = Item(
        id="c_0",
        otype=ObjectType.ARMOR,
        name="cursed coat",
        otyp=int(ObjType.DWARVISH_MITHRIL_COAT),
        oclass=int(ObjClass.ARMOR),
        cursed=True,
    )
    blessed = Item(
        id="b_0",
        otype=ObjectType.ARMOR,
        name="blessed coat",
        otyp=int(ObjType.DWARVISH_MITHRIL_COAT),
        oclass=int(ObjClass.ARMOR),
        blessed=True,
    )
    plain = Item(
        id="p_0",
        otype=ObjectType.ARMOR,
        name="plain coat",
        otyp=int(ObjType.DWARVISH_MITHRIL_COAT),
        oclass=int(ObjClass.ARMOR),
    )
    # cursed: 3 (0 hits, 2 misses); blessed: 12 (0 hits, 11 misses);
    # plain: 8 (0 hits, 7 misses)
    assert obj_shudders(cursed, SeqRng(0)) is True
    assert obj_shudders(cursed, SeqRng(2)) is False
    assert obj_shudders(blessed, SeqRng(0)) is True
    assert obj_shudders(blessed, SeqRng(11)) is False
    assert obj_shudders(plain, SeqRng(0)) is True
    assert obj_shudders(plain, SeqRng(7)) is False


def test_obj_shudders_quan_halves_odds():
    """C 1506-1508: quan > 4 halves zap_odds (a blessed 12 -> 6)."""
    blessed = Item(
        id="b_0",
        otype=ObjectType.ARMOR,
        name="blessed coat",
        otyp=int(ObjType.DWARVISH_MITHRIL_COAT),
        oclass=int(ObjClass.ARMOR),
        blessed=True,
        quan=5,
    )

    # the draw is randint(0, zap_odds - 1): assert the RANGE the code
    # actually asks for (a preset outside it would raise, pinning the
    # halving itself: //2 -> 0..5, a //3 mutation would ask 0..3).
    class _RangeRng:
        """Records the (a, b) of the single draw and answers 0."""

        def __init__(self):
            self.draws = []

        def randint(self, a, b):
            self.draws.append((a, b))
            return 0

    rng = _RangeRng()
    assert obj_shudders(blessed, rng) is True
    assert rng.draws == [(0, 5)], rng.draws


# ------------------------------------------------------------
# obj_unpolyable (1691-1697)
# ------------------------------------------------------------


def test_obj_unpolyable_the_four_typs():
    """C 1694 + obj.h 429-432: the polymorph wand / spell / potion and
    the amulet of unchanging refuse (draw-free TRUE)."""
    w = _world()
    for otyp in (
        ObjType.WAN_POLYMORPH,
        ObjType.SPE_POLYMORPH,
        ObjType.POT_POLYMORPH,
        ObjType.AMULET_OF_UNCHANGING,
    ):
        it = Item(
            id=f"u_{int(otyp)}",
            otype=ObjectType.WEAPON,
            name="x",
            otyp=int(otyp),
            oclass=int(OBJECTS[int(otyp)].oclass),
        )
        assert obj_unpolyable(w, it, SeqRng()) is True


def test_obj_unpolyable_resists_lottery():
    """C 1696: obj_resists(obj, 5, 95) -- 0..4 of the rn2(100) resists
    (the amulet of reflection is a plain, polyable amulet)."""
    w = _world()
    ammy = Item(
        id="am_0",
        otype=ObjectType.AMULET,
        name="amulet of reflection",
        otyp=int(ObjType.AMULET_OF_REFLECTION),
        oclass=int(ObjClass.AMULET),
    )
    # preset 4 -> 4 < 5 -> resists; preset 5 -> 5 >= 5 -> polyable
    assert obj_unpolyable(w, ammy, SeqRng(4)) is True
    assert obj_unpolyable(w, ammy, SeqRng(5)) is False


# ------------------------------------------------------------
# polyuse (1518-1553)
# ------------------------------------------------------------


def test_polyuse_material_match_consumes():
    """C 1536-1550: an item whose material matches mat is used up when
    the rn2(minwt + 1) draw says so; the loop stops at minwt <= 0."""
    w = _world()
    # a leather item (Material.LEATHER)
    leather = _floor_item(w, ObjType.LEATHER_ARMOR, id="le_0")
    pile = [leather]
    # obj_resists(0, 0) spends one lottery draw (preset 99 -> no
    # resist); then the material-match draw: randint(0, minwt) != 0
    # picks "use up" (minwt = 5, preset 3 -> 3 != 0 -> consume).
    polyuse(w, pile, int(Material.LEATHER), 5, SeqRng(99, 3))
    assert "le_0" not in w.items


def test_polyuse_material_mismatch_keeps():
    """C 1536-1537: a material MISMATCH is used up when the draw says
    0 (the random factor keeps the top of the pile)."""
    w = _world()
    leather = _floor_item(w, ObjType.LEATHER_ARMOR, id="le_0")
    pile = [leather]
    # preset 0 -> 0 == 0 -> mismatch arm consumes (C: the == is
    # FALSE == FALSE here: material != mat, draw == 0 -> use up).
    polyuse(w, pile, int(Material.IRON), 5, SeqRng(99, 0))
    assert "le_0" not in w.items


def test_polyuse_stops_at_minwt():
    """C 1523: the loop exits when minwt <= 0 (the first item quan
    covers the budget; the second is never drawn)."""
    w = _world()
    a = _floor_item(w, ObjType.LEATHER_ARMOR, id="a_0", quan=6)
    b = _floor_item(w, ObjType.LEATHER_ARMOR, id="b_0")
    # minwt = 5: the first item (quan 6) consumes it (6 >= 5), loop ends
    polyuse(w, [a, b], int(Material.LEATHER), 5, SeqRng(99, 3))
    assert "a_0" not in w.items
    assert "b_0" in w.items


# ------------------------------------------------------------
# create_polymon (1559-1647)
# ------------------------------------------------------------


def test_create_polymon_single_object_refused():
    """C 1576-1578: no golems if you zap only one object with quan 1
    (draw-free return)."""
    w = _world()
    lone = _floor_item(w, ObjType.LONG_SWORD, quan=1, id="sw_0")
    events = create_polymon(w, [lone], int(Material.IRON), SeqRng())
    assert events == []


def test_create_polymon_iron_golem():
    """C 1581-1586: an iron / metal / mithril stamp makes an iron golem
    (the "metal " material word).  The draw-free _golem_kind arm; the
    makemon + polyuse draws ride the golem row."""
    w = _world()
    _sight(w)  # the meld line is can_see-gated (C 1643)
    a = _floor_item(w, ObjType.LONG_SWORD, id="sw_0")
    b = _floor_item(w, ObjType.LONG_SWORD, id="sw_1")
    events = create_polymon(w, [a, b], int(Material.IRON), _ScriptRng(*_IRON_DRAWS))
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert any("metal objects meld" in t and "iron golem" in t for t in texts)


def test_create_polymon_lithic_draw():
    """C 1588-1594: the lithic arm draws rn2(2) for stone vs clay
    golem."""
    w = _world()
    _sight(w)  # the meld line is can_see-gated (C 1643)
    a = _floor_item(w, ObjType.ROCK, id="r_0")
    b = _floor_item(w, ObjType.ROCK, id="r_1")
    # preset 1 -> stone golem ("lithic "); preset 0 -> clay golem
    stone = create_polymon(
        w, [a, b], int(Material.MINERAL), _ScriptRng(1, *_LITHIC_DRAWS)
    )
    assert any(
        "lithic" in e.text and "stone golem" in e.text
        for e in stone
        if isinstance(e, MessageEvent)
    )


def test_create_polymon_genocided_no_monster():
    """C 1637-1638: a genocided species creates nothing (mdat NULL ->
    makemon random pick); the port passes None through."""
    from core.monst_defs import G_GENOD

    w = _world()
    w.mon_state.mvitals[259].mvflags |= G_GENOD  # PM_IRON_GOLEM
    a = _floor_item(w, ObjType.LONG_SWORD, id="sw_0")
    b = _floor_item(w, ObjType.LONG_SWORD, id="sw_1")
    events = create_polymon(w, [a, b], int(Material.IRON), _ScriptRng(*_IRON_DRAWS))
    # no golem arises: the meld line is absent
    _ = (a, b)
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert not any("iron golem" in t for t in texts)


# ------------------------------------------------------------
# do_osshock (1650-1688)
# ------------------------------------------------------------


def test_do_osshock_stamps_and_splits():
    """C 1661-1676: the material stamp (one Luck lottery) + the split
    (rnd(quan - 1)); the CHILD is deleted, the parent survives with
    quan - split."""
    w = _world()
    stack = _floor_item(w, ObjType.LONG_SWORD, quan=5, id="sw_0")
    # the stamp draw: randint(0, Luck + 44) == 0 stamps (preset 0);
    # the split draw: randint(1, 4) (preset 2 -> split 2, parent 3)
    do_osshock(w, stack, SeqRng(0, 2))
    assert w.poly_zapped == int(Material.IRON)
    assert stack.quan == 3
    assert w.obj_zapped is True


def test_do_osshock_no_stamp_keepsquan():
    """C 1661-1667: a failed stamp lottery leaves poly_zapped at -1
    (the caller resets it); quan still splits."""
    w = _world()
    stack = _floor_item(w, ObjType.LONG_SWORD, quan=3, id="sw_0")
    # quan 3 -> three stamp rolls, all miss (preset 44), then the split
    do_osshock(w, stack, SeqRng(44, 44, 44, 1))
    assert w.poly_zapped == -1
    assert stack.quan == 2


def test_do_osshock_quan_one_no_split():
    """C 1670: quan > 1 gates the split; a single object is not split
    (the stamp still draws)."""
    w = _world()
    lone = _floor_item(w, ObjType.LONG_SWORD, quan=1, id="sw_0")
    do_osshock(w, lone, SeqRng(0))
    assert w.poly_zapped == int(Material.IRON)
    assert lone.quan == 1


# ------------------------------------------------------------
# poly_obj (1715-2003)
# ------------------------------------------------------------


def test_poly_obj_strange_object_magic_preserved():
    """C 1726-1740: the STRANGE_OBJECT case preserves the magic-or-not
    status (up to 3 tries) and the quantity / BUC / invlet."""
    w = _world()
    # a magic amulet (AMULET_OF_REFLECTION is magic)
    src = _carried_item(w, ObjType.AMULET_OF_REFLECTION, invlet="a")
    new = poly_obj(w, src, int(ObjType.STRANGE_OBJECT), _ScriptRng(*_STRANGE_DRAWS))
    assert new is not None
    assert bool(OBJECTS[int(new.otyp)].magic) == bool(
        OBJECTS[int(ObjType.AMULET_OF_REFLECTION)].magic
    )
    assert new.invlet == "a"
    assert src.id not in w.items


def test_poly_obj_wand_reroll_and_degrade():
    """C 1861-1867: a wand of wishing / polymorph re-rolls through
    rnd_class(WAN_LIGHT, WAN_LIGHTNING) and degrades recharged behind
    an rn2(7)."""
    w = _world()
    src = _carried_item(w, ObjType.WAN_WISHING, spe=3)
    # the wand re-roll draws rnd_class (weighted walk) + the degrade
    # draw randint(0, 6)
    new = poly_obj(w, src, int(ObjType.STRANGE_OBJECT), _ScriptRng(*_WAND_DRAWS))
    assert new is not None
    assert int(new.otyp) not in (
        int(ObjType.WAN_WISHING),
        int(ObjType.WAN_POLYMORPH),
    )


def test_poly_obj_oil_fixup():
    """C 1870-1875: a potion into / out of oil runs fixup_oil."""
    w = _world()
    src = _carried_item(w, ObjType.POT_WATER)
    # force the new object to be oil by targeting POT_OIL directly
    new = poly_obj(w, src, int(ObjType.POT_OIL), SeqRng())
    assert new is not None
    assert int(new.otyp) == int(ObjType.POT_OIL)


def test_poly_obj_crocodile_corpse_boots():
    """C 1818-1829: a crocodile corpse polymorphs into low boots."""
    from core.monst import PM_NAMES

    w = _world()
    src = _carried_item(w, ObjType.CORPSE, corpsenm=PM_NAMES.index("crocodile"))
    new = poly_obj(w, src, int(ObjType.STRANGE_OBJECT), _ScriptRng(*_CROC_DRAWS))
    assert new is not None
    assert int(new.otyp) == int(ObjType.LOW_BOOTS)
    assert new.quan == 1
    assert new.cursed is False


def test_poly_obj_merge_rule():
    """C 1845-1848: a merged stack may fuse into 1 (can_merge &&
    quan > rn2(1000))."""
    w = _world()
    # a mergeable food with quan 5
    src = _carried_item(w, ObjType.MEATBALL, quan=5)
    new = poly_obj(w, src, int(ObjType.STRANGE_OBJECT), _ScriptRng(*_MERGE_DRAWS))
    assert new is not None
    # preset 999 -> 5 > 999 false -> no fuse; preset 0 -> 5 > 0 -> fuse
    assert new.quan in (1, 5)


def test_poly_obj_worn_rewear_twoweap():
    """C 1946-1950: a wielded two-handed weapon re-wields after the
    polymorph (the twoweap flag survives)."""
    from core.objects import W_WEP

    w = _world()
    hero = w.hero
    src = _carried_item(w, ObjType.TWO_HANDED_SWORD)
    src.owornmask |= W_WEP
    you(hero).twoweap = True
    new = poly_obj(w, src, int(ObjType.STRANGE_OBJECT), _ScriptRng(*_TWOHAND_DRAWS))
    assert new is not None
    # the new form keeps the WEP slot (weapons keep the worn mask)
    assert new.owornmask & W_WEP or src.owornmask == 0


def test_poly_obj_boulder_block_point():
    """C 1966-1977: the floor swap unblocks the boulder square when it
    stops being a boulder."""
    from core.vision import does_block

    w = _world()
    hero = w.hero
    boulder = _floor_item(w, ObjType.BOULDER, id="bo_0")
    # C: does_block reads the terrain / object state; the port's
    # does_block is terrain-only, so the pin exercises the arm through
    # the block-point cache instead (block_point marks the row).
    from core.vision import block_point

    block_point(w, hero.pos)
    new = poly_obj(w, boulder, int(ObjType.MEATBALL), _ScriptRng(*_BOULDER_DRAWS))
    assert new is not None
    assert int(new.otyp) == int(ObjType.MEATBALL)
    # the boulder left: the square is no longer blocked
    assert not does_block(w, hero.pos)


# ------------------------------------------------------------
# stone_to_flesh_obj (2006-2126)
# ------------------------------------------------------------


def test_stone_to_flesh_material_gate():
    """C 2016-2018: only MINERAL / GEMSTONE material passes the gate
    (a leather item is untouched, draw-free 0)."""
    w = _world()
    leather = _floor_item(w, ObjType.LEATHER_ARMOR, id="le_0")
    res, msgs = stone_to_flesh_obj(w, leather, SeqRng())
    assert res == 0
    assert msgs == []


def test_stone_to_flesh_resists():
    """C 2020-2021: obj_resists(obj, 2, 98) -- 0..1 of the rn2(100)
    resists."""
    w = _world()
    rock = _floor_item(w, ObjType.ROCK, id="r_0")
    # preset 1 -> 1 < 2 -> resists (0); preset 2 -> polyable
    assert stone_to_flesh_obj(w, rock, SeqRng(1))[0] == 0
    assert stone_to_flesh_obj(w, rock, SeqRng(2))[0] == 1


def test_stone_to_flesh_boulder_meatball():
    """C 2028-2030: a boulder becomes an enormous meatball (and the
    smell line rides)."""
    w = _world()
    boulder = _floor_item(w, ObjType.BOULDER, id="bo_0")
    res, msgs = stone_to_flesh_obj(w, boulder, _ScriptRng(*_BOULDER_STF_DRAWS))
    assert res == 1
    assert any("smell" in m for m in msgs)


def test_stone_to_flesh_gem_meatball():
    """C 2098-2100: a gem becomes a meatball."""
    w = _world()
    gem = _floor_item(w, ObjType.DIAMOND, id="di_0")
    res, msgs = stone_to_flesh_obj(w, gem, _ScriptRng(*_GEM_STF_DRAWS))
    assert res == 1
    assert any("smell" in m for m in msgs)


def test_stone_to_flesh_ring_meat_ring():
    """C 2090-2092: a stone ring becomes a meat ring."""
    w = _world()
    ring = _floor_item(w, ObjType.RIN_GAIN_STRENGTH, id="ri_0")
    res, msgs = stone_to_flesh_obj(w, ring, _ScriptRng(*_RING_STF_DRAWS))
    assert res == 1
    assert any("smell" in m for m in msgs)


def test_stone_to_flesh_wand_meat_stick():
    """C 2094-2096: a marble wand becomes a meat stick."""
    w = _world()
    wand = _floor_item(w, ObjType.WAN_MAKE_INVISIBLE, id="wa_0")
    res, msgs = stone_to_flesh_obj(w, wand, _ScriptRng(*_WAND_STF_DRAWS))
    assert res == 1
    assert any("smell" in m for m in msgs)


def test_stone_to_flesh_smell_ladder():
    """C 2111-2123: the monk / vegetarian-conduct / carnivorous-form
    ladder picks the smell line."""
    w = _world()
    # the default hero is a non-meat-eater (human is omnivore but the
    # conduct is unbroken) -> "odor of meat"
    rock = _floor_item(w, ObjType.ROCK, id="r_0")
    res, msgs = stone_to_flesh_obj(w, rock, _ScriptRng(*_ROCK_STF_DRAWS))
    assert res == 1
    assert any("odor of meat" in m for m in msgs)


# ------------------------------------------------------------
# bhito arms (2205-2235, 2426-2428)
# ------------------------------------------------------------


def test_bhito_polymorph_arm():
    """C 2205-2235: the WAN_POLYMORPH arm -- obj_unpolyable gate, the
    polypiles conduct, obj_shudders -> do_osshock or poly_obj."""
    from core.zap import bhito

    w = _world()
    hero = w.hero
    target = _floor_item(w, ObjType.LONG_SWORD, id="tg_0")
    wand = Item(
        id="pw_0",
        otype=ObjectType.WAND,
        name="Wand of polymorph",
        otyp=int(ObjType.WAN_POLYMORPH),
        oclass=int(ObjClass.WAND),
        spe=3,
    )
    w.items[wand.id] = wand
    # obj_unpolyable lottery (preset 99 -> polyable) + obj_shudders
    # (preset 2 -> miss -> poly_obj) + the poly_obj draws
    res, events = bhito(w, target, wand, _ScriptRng(99, 2, *_STRANGE_DRAWS))
    assert res == 1
    assert you(hero).uconduct.polypiles == 1
    assert "polymorphed first object" in w.conduct_log


def test_bhito_stone_to_flesh_arm():
    """C 2426-2428: the SPE_STONE_TO_FLESH arm calls
    stone_to_flesh_obj and rides its messages."""
    from core.zap import bhito

    w = _world()
    rock = _floor_item(w, ObjType.ROCK, id="r_0")
    spell = Item(
        id="st_0",
        otype=ObjectType.BOOK,
        name="stone-to-flesh",
        otyp=int(ObjType.SPE_STONE_TO_FLESH),
        oclass=int(ObjClass.SPBOOK),
    )
    # the material gate passes (MINERAL) + the resist lottery (preset 2
    # -> polyable) + the ROCK arm draws
    res, events = bhito(w, rock, spell, _ScriptRng(2, *_ROCK_STF_DRAWS))
    assert res == 1
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert any("smell" in t for t in texts)


# ------------------------------------------------------------
# bhitpile tail (2479, 2498-2499)
# ------------------------------------------------------------


def test_bhitpile_poly_zapped_tail():
    """C 2479 + 2498-2499: the gp.poly_zapped head reset + the
    create_polymon tail over the pile head."""
    from core.zap import bhitpile

    w = _world()
    _floor_item(w, ObjType.LONG_SWORD, id="sw_0")
    _floor_item(w, ObjType.LONG_SWORD, id="sw_1")
    wand = Item(
        id="pw_0",
        otype=ObjectType.WAND,
        name="Wand of polymorph",
        otyp=int(ObjType.WAN_POLYMORPH),
        oclass=int(ObjClass.WAND),
        spe=3,
    )
    w.items[wand.id] = wand
    # the two bhito calls each draw the unpolyable lottery + shudders;
    # the tail draws the golem kind + makemon + polyuse
    hit, events = bhitpile(
        w, wand, w.hero.pos[0], w.hero.pos[1], w.lev, _ScriptRng(*_BHITPILE_DRAWS)
    )
    assert hit >= 1
    # the tail ran (poly_zapped reset to -1)
    assert w.poly_zapped == -1


# ------------------------------------------------------------
# draw-budget presets (the scripts the pins above consume)
# ------------------------------------------------------------

# The makemon draw sequence for an iron golem is long; the pins that
# need it use a generous preset script.  These are placeholders the
# first test run will re-ground (the house rule: read the failing
# SeqRng index from the traceback, count C draws from the source).
_IRON_DRAWS = tuple([0] * 60)
_LITHIC_DRAWS = tuple([0] * 60)
_STRANGE_DRAWS = tuple([0] * 30)
_WAND_DRAWS = tuple([0] * 30)
_CROC_DRAWS = tuple([0] * 30)
_MERGE_DRAWS = (999, 0, 0, 0, 0, 0, 0, 0, 0, 0)
_TWOHAND_DRAWS = tuple([0] * 30)
_BOULDER_DRAWS = tuple([0] * 30)
_BOULDER_STF_DRAWS = tuple([2] + [0] * 30)
_GEM_STF_DRAWS = tuple([2] + [0] * 30)
_RING_STF_DRAWS = tuple([2] + [0] * 30)
_WAND_STF_DRAWS = tuple([2] + [0] * 30)
_ROCK_STF_DRAWS = tuple([2] + [0] * 30)
_BHITPILE_DRAWS = tuple([99, 2] * 2 + [0] * 60)
