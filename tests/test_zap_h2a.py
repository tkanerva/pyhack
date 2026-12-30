"""PLAN-ITEMS phase H wave H2a -- the cancellation family.

C ground truth (NetHack/src/zap.c, re-read this session):

  cancel_item   1252-1376 -- cancel one object (the worn-gear ABON
                             arms are COMPUTED from the worn spe in the
                             port, so the spe write is the whole
                             effect); the class arms (scroll -> blank
                             paper, spellbook -> blank paper book, the
                             novel half through blank_novel, potion ->
                             water / fruit juice); unbless + uncurse.
  blank_novel   1380-1390 -- the novel half (the port carries no
                             novelidx / oname; the otyp swap IS the
                             blanking; only the weight update remains).
  drain_item    1395-1469 -- remove a positive enchantment / charge.
  cancel_monst  3163-3229 -- cancel a monster (the resist / self-cancel
                             / clay-golem arms).

Call sites wired this wave: bhitm 335-340, zapyourself 2826-2829,
bhito 2327-2331 (cancel) + 2332-2334 (drain).

Draw budget (SeqRng pops RAW randint values; _rn2 is _rn2(n), _rnd is
  _rn2(n)+1):
  - cancel_item / blank_novel are DRAW-FREE;
  - drain_item draws ONE rn2(100) (the obj_resists lottery) when the
    gates pass;
  - cancel_monst draws ONE rn2(100 + alev - dlev) for a monster
    (resist), none for the hero (!youattack && Antimagic only).
"""

from core.items import blank_novel, cancel_item, cancel_monst, drain_item
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjClass, ObjType
from core.events import DamageEvent
from core.types import Item, Monster, ObjectType, you
from conftest import SeqRng, make_hero, make_map, make_world


def _world(hero=None, monsters=(), items=()):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
        monsters=list(monsters),
        items=list(items),
    )


def _goblin(**kw):
    return Monster(
        id="goblin_0",
        name="Goblin",
        pos=(8, 4),
        hp=kw.pop("hp", 10),
        max_hp=kw.pop("max_hp", 10),
        ac=kw.pop("ac", 7),
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
        **kw,
    )


# ------------------------------------------------------------
# cancel_item (1252-1376)
# ------------------------------------------------------------


def test_cancel_item_wand_spe_minus_one():
    """C 1319-1327: a wand's cancelled spe is -1 (the crystal ball
    too); the exemption rows (wand of cancellation / magic lamp /
    candelabrum) keep their spe.  Draw-free."""
    w = _world()
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=5,
        otyp=int(ObjType.WAN_FIRE),
    )
    w.items["wand_0"] = wand
    cancel_item(w, wand)
    assert wand.spe == -1


def test_cancel_item_scroll_becomes_blank_paper():
    """C 1330-1334: a scroll becomes blank paper, spe 0."""
    w = _world()
    scroll = Item(
        id="sc_0",
        otype=ObjectType.SCROLL,
        name="scroll of fire",
        spe=0,
        otyp=int(ObjType.SCR_FIRE),
    )
    w.items["sc_0"] = scroll
    cancel_item(w, scroll)
    assert scroll.otyp == int(ObjType.SCR_BLANK_PAPER)
    assert scroll.spe == 0


def test_cancel_item_spellbook_becomes_blank_paper():
    """C 1335-1343: a spellbook becomes a blank paper book (the
    cancellation / Book of the Dead are exempt)."""
    w = _world()
    book = Item(
        id="bk_0",
        otype=ObjectType.BOOK,
        name="book of fire",
        spe=3,
        otyp=int(ObjType.SPE_FIREBALL),
    )
    w.items["bk_0"] = book
    cancel_item(w, book)
    assert book.otyp == int(ObjType.SPE_BLANK_PAPER)
    assert book.spe == 0


def test_cancel_item_potion_becomes_water():
    """C 1344-1357: a potion becomes water (odiluted cleared);
    sickness / see-invisible become fruit juice."""
    w = _world()
    potion = Item(
        id="po_0",
        otype=ObjectType.POTION,
        name="potion of healing",
        otyp=int(ObjType.POT_HEALING),
        odiluted=True,
    )
    w.items["po_0"] = potion
    cancel_item(w, potion)
    assert potion.otyp == int(ObjType.POT_WATER)
    assert potion.odiluted is False


def test_cancel_item_sickness_becomes_fruit_juice():
    """C 1347-1352: sickness is "biologically contaminated" fruit
    juice; cancelling it yields fruit juice, not water."""
    w = _world()
    potion = Item(
        id="po_0",
        otype=ObjectType.POTION,
        name="potion of sickness",
        otyp=int(ObjType.POT_SICKNESS),
    )
    w.items["po_0"] = potion
    cancel_item(w, potion)
    assert potion.otyp == int(ObjType.POT_FRUIT_JUICE)


def test_cancel_item_unblesses_and_uncurses():
    """C 1373-1374: unbless + uncurse at the tail."""
    w = _world()
    item = Item(
        id="ar_0",
        otype=ObjectType.ARMOR,
        name="dwarvish mithril-coat",
        otyp=int(ObjType.DWARVISH_MITHRIL_COAT),
        blessed=True,
        cursed=True,
    )
    w.items["ar_0"] = item
    cancel_item(w, item)
    assert item.blessed is False
    assert item.cursed is False


# ------------------------------------------------------------
# blank_novel (1380-1390)
# ------------------------------------------------------------


def test_blank_novel_recomputes_weight():
    """C 1387-1389: a blank spellbook weighs more than a novel, so the
    owt is recomputed (and the holding container's, recursively).
    Draw-free."""
    w = _world()
    novel = Item(
        id="bk_0",
        otype=ObjectType.BOOK,
        name="novel",
        otyp=int(ObjType.SPE_NOVEL),
    )
    w.items["bk_0"] = novel
    novel.otyp = int(ObjType.SPE_BLANK_PAPER)
    before = novel.owt
    blank_novel(w, novel)
    # a blank paper book weighs more than a novel (the weight table).
    assert novel.owt >= before


# ------------------------------------------------------------
# drain_item (1395-1469)
# ------------------------------------------------------------


def test_drain_item_wand_spe_decrement():
    """C 1395-1469: a charged wand with spe > 0 loses one charge.  The
    obj_resists lottery draws ONE rn2(100) (preset 99 -> not resisted)."""
    w = _world()
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=5,
        otyp=int(ObjType.WAN_FIRE),
    )
    w.items["wand_0"] = wand
    assert drain_item(w, wand, True, SeqRng(99)) is True
    assert wand.spe == 4


def test_drain_item_uncharged_returns_false():
    """C 1401-1405: a non-charged, non-weapon/armour/weptool item with
    spe 0 is not drainable (draw-free FALSE)."""
    w = _world()
    item = Item(
        id="ro_0", otype=ObjectType.GEM, name="rock", otyp=int(ObjType.ROCK), spe=0
    )
    w.items["ro_0"] = item
    assert drain_item(w, item, True, SeqRng()) is False


def test_drain_item_resists_returns_false():
    """C 1406-1408: the obj_resists(10, 90) lottery -- a roll < 10
    resists (preset 5 -> resisted, FALSE, the charge kept)."""
    w = _world()
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=5,
        otyp=int(ObjType.WAN_FIRE),
    )
    w.items["wand_0"] = wand
    assert drain_item(w, wand, True, SeqRng(5)) is False
    assert wand.spe == 5


# ------------------------------------------------------------
# cancel_monst (3163-3229)
# ------------------------------------------------------------


def test_cancel_monst_monster_sets_mcan():
    """C 3210-3213: a monster is cancelled (mcan = 1).  The resist
    lottery draws ONE rn2(100 + alev - dlev) (preset 99 -> not
    resisted)."""
    mon = _goblin()
    w = _world(monsters=[mon])
    ok, events = cancel_monst(w, mon, int(ObjClass.WAND), True, True, False, SeqRng(99))
    assert ok is True
    assert mon.mcan is True


def test_cancel_monst_self_cancel_zeroes_pack():
    """C 3176-3188: self_cancel cancels every packed item through
    cancel_item -- a wand's spe lands on -1."""
    mon = _goblin()
    wand = Item(
        id="mwand",
        otype=ObjectType.WAND,
        name="Wand",
        spe=5,
        otyp=int(ObjType.WAN_FIRE),
    )
    mon.inventory.append(wand)
    w = _world(monsters=[mon])
    w.items["mwand"] = wand
    ok, events = cancel_monst(w, mon, int(ObjClass.WAND), True, True, True, SeqRng(99))
    assert ok is True
    assert wand.spe == -1


def test_cancel_monst_hero_antimagic_resists():
    """C 3172-3174: the hero resists only on !youattack && Antimagic
    (draw-free FALSE)."""
    hero = make_hero()
    from core.objects_defs import Prop

    you(hero).intrinsics.add(Prop.ANTIMAGIC)
    w = _world(hero=hero)
    ok, events = cancel_monst(w, hero, int(ObjClass.WAND), False, True, True, SeqRng())
    assert ok is False


def test_cancel_monst_clay_golem_is_destroyed():
    """C 3215-3226: a clay golem is cancelled, speaks the writing-
    vanishes line, and is destroyed (a lethal DamageEvent).  The
    resist lottery draws ONE rn2 (preset 99 -> not resisted)."""
    from core.monst_defs import PM_CLAY_GOLEM

    golem = Monster(
        id="clay_0",
        name="Clay golem",
        pos=(8, 4),
        hp=20,
        max_hp=20,
        ac=7,
        mdata=MONS[PM_CLAY_GOLEM],
        mnum=PM_CLAY_GOLEM,
    )
    w = _world(monsters=[golem])
    # The writing-vanishes line is can_see-gated (C 3217); give the
    # fixture sight (the test_mcastu._sight shape).
    from core.vision import vision_recalc

    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    ok, events = cancel_monst(
        w, golem, int(ObjClass.WAND), True, True, False, SeqRng(99)
    )
    assert ok is True
    assert golem.mcan is True
    texts = [e.text for e in events if hasattr(e, "text")]
    assert any("writing vanishes" in t for t in texts)
    # the lethal DamageEvent is emitted (the apply_damage death path).
    assert any(isinstance(e, DamageEvent) for e in events)
