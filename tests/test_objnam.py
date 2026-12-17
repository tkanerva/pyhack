"""PLAN-INVENT phase C: the naming slice (core/objnam.py).

The exit criterion of the phase: a table test over otyps x (BUC x
spe x erosion x quan) renders exactly the C strings, the existing
exact-message tests stay pinned, mypy clean.  Every expectation
carries its C span.
"""

from conftest import make_world

from core import objnam
from core.objects import ObjType
from core.types import Item, World, ObjectType

O = ObjType  # noqa: E741 -- the house alias for ObjType


def _world() -> World:
    return make_world()


def _item(world: World, otyp: int, **kw) -> Item:
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    item = Item(
        id=f"obj_{otyp}_{len(world.items)}",
        otype=ObjectType(row.oclass),
        name=row.name if row.name is not None else "strange object",
        otyp=otyp,
        oclass=int(row.oclass),
    )
    world.items[item.id] = item
    for k, v in kw.items():
        setattr(item, k, v)
    return item


def _known(world: World, item: Item) -> Item:
    """Mark the item's type discovered (C: oc_name_known) and the
    item seen up close (dknown) and identified (known) -- the state
    every "identified" expectation below starts from."""
    world.obj_tables.name_known.add(item.otyp)
    item.dknown = True
    item.known = True
    return item


# ------------------------------------------------------------
# just_an / an / the (C: objnam.c 2137-2269)
# ------------------------------------------------------------


def test_just_an_vowels():
    assert objnam.just_an("arrow") == "an "
    assert objnam.just_an("short sword") == "a "
    assert objnam.just_an("one-eye") == "a "  # C: 'wun' exception
    assert objnam.just_an("x") == "an "  # single letter
    assert objnam.just_an("the stairs") == ""  # C: no article


def test_the_idempotent():
    assert objnam.the("arrow trap") == "the arrow trap"
    assert objnam.the("the arrow trap") == "the arrow trap"  # C 2210-2213
    assert objnam.the("Medusa") == "Medusa"  # a proper name, no article
    assert objnam.The("long worm tail") == "The long worm tail"


# ------------------------------------------------------------
# xname: the class switch (C: objnam.c 580-1029)
# ------------------------------------------------------------


def test_xname_classes_identified():
    w = _world()
    # potion (C 832-853): "potion of healing"
    pot = _known(w, _item(w, O.POT_HEALING))
    assert objnam.xname(w, pot) == "potion of healing"
    # scroll (C 854-870): "scroll of fire"
    scr = _known(w, _item(w, O.SCR_FIRE))
    assert objnam.xname(w, scr) == "scroll of fire"
    # ring (C 904-913): "ring of protection"
    rng = _known(w, _item(w, O.RIN_PROTECTION))
    assert objnam.xname(w, rng) == "ring of protection"
    # wand (C 871-880): "wand of striking"
    wand = _known(w, _item(w, O.WAN_STRIKING))
    assert objnam.xname(w, wand) == "wand of striking"
    # weapon (C 685-718): "short sword"
    sw = _known(w, _item(w, O.SHORT_SWORD))
    assert objnam.xname(w, sw) == "short sword"
    # coin (C 796-799): "gold piece"
    gold = _item(w, O.GOLD_PIECE)
    assert objnam.xname(w, gold) == "gold piece"


def test_xname_unknown_classes():
    w = _world()
    # an UNdiscovered potion reads as the bare class word (C 835-838:
    # `Strcat(buf, "potion"); if (!dknown) break;`); the "<descr>
    # potion" arm (849-852) is the dknown-but-unknown-type case
    pot = _item(w, O.POT_HEALING)
    assert objnam.xname(w, pot) == "potion"
    pot.dknown = True
    d = w.obj_tables.descr[O.POT_HEALING]
    assert objnam.xname(w, pot) == f"{d} potion"
    # an undiscovered magic scroll reads just "scroll" (C 855-857);
    # "scroll labeled <descr>" (863-865) is the dknown case
    scr = _item(w, O.SCR_FIRE)
    assert objnam.xname(w, scr) == "scroll"
    scr.dknown = True
    d2 = w.obj_tables.descr[O.SCR_FIRE]
    assert objnam.xname(w, scr) == f"scroll labeled {d2}"


def test_xname_plural():
    w = _world()
    arrows = _known(w, _item(w, O.ARROW, quan=3))
    assert objnam.xname(w, arrows) == "arrows"  # C 951-959
    one = _known(w, _item(w, O.ARROW))
    assert objnam.xname(w, one) == "arrow"


def test_xname_armor_pair_of():
    w = _world()
    boots = _known(w, _item(w, O.LOW_BOOTS))
    assert objnam.xname(w, boots) == "pair of low boots"  # C 724-725
    gloves = _known(w, _item(w, O.LEATHER_GLOVES))
    assert objnam.xname(w, gloves) == "pair of leather gloves"


def test_xname_worn_suffix():
    from core.objects import W_ARMOR, W_WEP

    w = _world()
    mail = _known(w, _item(w, O.CHAIN_MAIL, owornmask=W_ARMOR))
    assert objnam.xname(w, mail) == "chain mail (being worn)"
    sw = _known(w, _item(w, O.SHORT_SWORD, owornmask=W_WEP))
    assert objnam.xname(w, sw) == "short sword (wielded)"


# ------------------------------------------------------------
# doname: the prefix assembly (C: objnam.c 1223-1761)
# ------------------------------------------------------------


def test_doname_article_and_buc():
    w = _world()
    # C 1424-1426: a known weapon carries its +N in the prefix; the
    # BUC word needs bknown (C 1320 -- the appearance layer landed:
    # doname reads Item.bknown, and an identified weapon prints no
    # "uncursed" through C's implicit-uncursed condition)
    sw = _known(w, _item(w, O.SHORT_SWORD, bknown=True))
    assert objnam.doname(w, sw) == "a +0 short sword"
    cursed = _known(w, _item(w, O.DAGGER, cursed=True, bknown=True))
    assert objnam.doname(w, cursed) == "a cursed +0 dagger"  # C 1326-1327
    blessed = _known(w, _item(w, O.DAGGER, blessed=True, bknown=True))
    assert objnam.doname(w, blessed) == "a blessed +0 dagger"
    # an unidentified weapon: no +N and NO BUC word at all -- the
    # bknown gate (C 1320) keeps the curse state unknown out of the
    # name entirely
    sw2 = _item(w, O.SHORT_SWORD)
    sw2.dknown = True
    w.obj_tables.name_known.add(O.SHORT_SWORD)
    assert objnam.doname(w, sw2) == "a short sword"
    # the same weapon WITH bknown: no +N (known clear), but the
    # implicit-uncursed word fires (not known, WEAPON class)
    sw3 = _item(w, O.SHORT_SWORD, bknown=True)
    sw3.dknown = True
    w.obj_tables.name_known.add(O.SHORT_SWORD)
    assert objnam.doname(w, sw3) == "an uncursed short sword"


def test_doname_buc_gate_closes_over_bknown():
    """C 1320: ``if (bknown && obj->oclass != COIN_CLASS ...)`` -- the
    whole BUC arm is gated on the item's OWN bknown flag.  A blessed
    but bknown-CLEAR item prints no BUC word (the curse state is
    unknown); the same item with bknown set says "blessed".  This is
    the appearance layer's gate pin (the ident system's bknown write
    -- core.rules.apply_discovery's mark_bknown -- is the writer)."""
    w = _world()
    cloak = _known(w, _item(w, O.LEATHER_CLOAK, blessed=True))
    assert objnam.doname(w, cloak) == "a leather cloak"
    cloak.bknown = True
    assert objnam.doname(w, cloak) == "a blessed leather cloak"
    # a bknown-CLEAR cursed weapon: the curse word is hidden too
    dag = _item(w, O.DAGGER, cursed=True)
    dag.dknown = True
    w.obj_tables.name_known.add(O.DAGGER)
    assert objnam.doname(w, dag) == "a dagger"


def test_doname_uncursed_only_when_needed():
    w = _world()
    # C 1330-1350: an ARMOR whose enchantment is known prints no
    # "uncursed" (an identified non-blessed non-cursed item must be
    # uncursed); a seen-but-unidentified armor does (the curse state
    # is unknown).
    # C 1341-1343: the ARMOR / RING classes take "uncursed" EVEN
    # when known (their BUC state is always worth printing) --
    # "an uncursed chain mail", exactly what NetHack prints
    mail = _known(w, _item(w, O.CHAIN_MAIL, bknown=True))
    assert objnam.doname(w, mail) == "an uncursed chain mail"
    mail2 = _item(w, O.CHAIN_MAIL, bknown=True)
    mail2.dknown = True
    assert objnam.doname(w, mail2).startswith("an uncursed ")
    # without bknown the ARMOR / RING carve-out never reaches C 1341:
    # the bknown gate (1320) keeps the whole arm out
    mail3 = _item(w, O.CHAIN_MAIL)
    mail3.dknown = True
    assert objnam.doname(w, mail3) == "a chain mail"


def test_doname_count():
    w = _world()
    # C 1285-1287: the count replaces the article; C 1424-1426 still
    # adds the known +N.  A bknown-CLEAR stack carries no BUC word
    # (the 1320 gate; C's fresh boulder line "a boulder", read.c
    # 2310's mksobj(BOULDER, FALSE, FALSE) under implicit_uncursed)
    arrows = _known(w, _item(w, O.ARROW, quan=3))
    assert objnam.doname(w, arrows) == "3 +0 arrows"
    gold = _item(w, O.GOLD_PIECE, quan=25)
    assert objnam.doname(w, gold) == "25 gold pieces"


def test_doname_spe_known():
    w = _world()
    sw = _known(w, _item(w, O.SHORT_SWORD, spe=2, bknown=True))
    assert objnam.doname(w, sw) == "a +2 short sword"  # C 1424-1426


def test_doname_erosion_words():
    w = _world()
    sw = _known(w, _item(w, O.SHORT_SWORD, oeroded=1, bknown=True))
    assert objnam.doname(w, sw) == "a rusty +0 short sword"  # C 1156-1168
    sw2 = _known(w, _item(w, O.SHORT_SWORD, oeroded=3, bknown=True))
    assert objnam.doname(w, sw2) == "a thoroughly rusty +0 short sword"
    # a crysknife never takes the erosion words (C 1145-1156) -- but
    # the known +N arm still does (C 1424-1426)
    crys = _known(w, _item(w, O.CRYSKNIFE, oeroded=1, bknown=True))
    assert objnam.doname(w, crys) == "a +0 crysknife"


def test_doname_greased():
    w = _world()
    cloak = _known(w, _item(w, O.LEATHER_CLOAK, greased=True, bknown=True))
    # C 1372-1373: "greased"; the BUC arm (C 1330-1350) adds
    # "uncursed" for an unidentified armor (the bknown gate 1320)
    assert objnam.doname(w, cloak) == "an uncursed greased leather cloak"


def test_doname_corpse():
    from core.monst import PM_HUMAN

    w = _world()
    # C 1509-1533: the corpse arm folds the BUC prefix into the
    # monster name ("an uncursed human corpse" is NetHack's own line
    # for an unidentified corpse); the count replaces the article
    # (C 1285-1287) and the plural rides the food name (xname).
    corpse = _item(w, O.CORPSE, corpsenm=PM_HUMAN, dknown=True, bknown=True)
    assert objnam.doname(w, corpse) == "an uncursed human corpse"
    two = _item(w, O.CORPSE, corpsenm=PM_HUMAN, quan=2, dknown=True, bknown=True)
    assert objnam.doname(w, two) == "2 uncursed human corpses"
    # bknown clear: NO BUC word folds into the corpse name
    fresh = _item(w, O.CORPSE, corpsenm=PM_HUMAN, dknown=True)
    assert objnam.doname(w, fresh) == "a human corpse"
    # C 1341-1343: a corpse is FOOD-class, NOT charged and NOT
    # armor/ring, so `!known` alone keeps the "uncursed" word even
    # when fully identified -- NetHack prints "an uncursed corpse"
    # for a known one too (the curse state is what `known` reveals,
    # and a corpse's is never revealed).
    idd = _known(w, _item(w, O.CORPSE, corpsenm=PM_HUMAN, bknown=True))
    assert objnam.doname(w, idd) == "an uncursed human corpse"


def test_xname_statue_of_unique():
    # C 800-826: a statue of a unique monster reads "statue of the
    # <unique>"; the Chromatic Dragon (Neferet) is one (G_UNIQ, not a
    # pname).
    from core.monst import PM_NAMES

    w = _world()
    idx = PM_NAMES.index("Chromatic Dragon")
    statue = _item(w, O.STATUE, corpsenm=idx, dknown=True)
    assert objnam.xname(w, statue) == ("statue of the Chromatic Dragon")


# ------------------------------------------------------------
# obj_typename / simple_typename (C: objnam.c 200-330)
# ------------------------------------------------------------


def test_obj_typename():
    w = _world()
    # C 200-293: obj_typename ALWAYS appends the description paren
    # when the row has one (C 274-276 -- this is NOT xname, whose
    # class switch drops the description once known)
    w.obj_tables.name_known.add(O.POT_HEALING)
    assert objnam.obj_typename(w, O.POT_HEALING) == "potion of healing (yellow)"
    assert objnam.obj_typename(w, O.GOLD_PIECE) == "gold piece"
    w.obj_tables.name_known.discard(O.RIN_PROTECTION)
    t = objnam.obj_typename(w, O.RIN_PROTECTION)
    # C 279-291: the unknown arm reads "ring (engagement)" -- the
    # class word first, the description in the paren (NOT xname's
    # "engagement ring" arm, C 912)
    d = w.obj_tables.descr[O.RIN_PROTECTION]
    assert d is not None
    assert t == f"ring ({d})"


def test_simple_typename_strips_description():
    w = _world()
    w.obj_tables.name_known.add(O.RIN_PROTECTION)
    full = objnam.obj_typename(w, O.RIN_PROTECTION)
    simple = objnam.simple_typename(w, O.RIN_PROTECTION)
    assert simple == full.split(" (")[0]


# ------------------------------------------------------------
# the demo bargain (PLAN-INVENT decision 8)
# ------------------------------------------------------------


def test_demo_items_keep_their_names():
    w = _world()
    demo = Item(id="demo", otype=0, name="odd rock", otyp=0)
    assert objnam.xname(w, demo) == "odd rock"
    assert objnam.doname(w, demo) == "odd rock"
    demo.quan = 3
    assert objnam.doname(w, demo) == "3 odd rocks"


# ------------------------------------------------------------
# currency (C: invent.c 1545-1554)
# ------------------------------------------------------------


def test_currency():
    assert objnam.currency(1) == "zorkmid"
    assert objnam.currency(0) == "zorkmids"
    assert objnam.currency(123) == "zorkmids"
