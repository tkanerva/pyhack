"""Tests for the object type table (core.objects).

The table is a mechanical transcription of include/objects.h; these
tests pin the C numbering (so any future reordering fails loudly),
the macro expansions for representative rows, and the class ranges.

The numbering pinned here is the one the C compiler produces, which
means the ``SCROLL("mail", ...)`` row is *in* it.  global.h 438
defines ``MAIL_STRUCTURES`` unconditionally -- "so that the underlying
structures are consistent, whether MAIL is defined or not" -- so
objects.h 1262-1264 is compiled.  The scroll class is therefore 43
rows: 21 magic scrolls (1187-1228), the 20 extra ``SC01..SC20`` labels
that get shuffled into use at the start of a new game (1236-1259),
mail (1263) and blank paper (1265).  Every id from SCR_BLANK_PAPER
(365) through ACID_VENOM (480) is consequently one *higher* than it
would be in a table built by filtering that ``#ifdef`` out, and
NUM_OBJECTS is 481, not 480.

C's ``objects[]`` array is declared ``NUM_OBJECTS + 1`` long
(objclass.h 187) because objects.h 1645-1649 appends a "deadly Array
Terminator" fencepost row (carrying no enum name) in the INIT and
DESCR passes only.  The fencepost is storage, not an object: the
table under test holds the 481 real rows, and appending a 482nd row
would be wrong.
"""

from core.objects import (
    ObjClass,
    OBJECTS,
    BASES,
    NUM_OBJECTS,
    FIRST_AMULET,
    LAST_AMULET,
    FIRST_SPELL,
    LAST_SPELL,
    FIRST_REAL_GEM,
    LAST_REAL_GEM,
    FIRST_GLASS_GEM,
    LAST_GLASS_GEM,
    MAXOCLASSES,
    O,
    DEF_OC_SYMS,
    class_glyph,
    GOLD_SYM,
    SPBOOK_SYM,
    WEAPON_SYM,
)


def test_table_length():
    assert len(OBJECTS) == NUM_OBJECTS
    # objects.h 1637-1642 ends the real rows with the two venom types;
    # objclass.h 172-177 makes NUM_OBJECTS the enum value one past
    # ACID_VENOM, so 480 + 1.
    assert NUM_OBJECTS == 481


def test_c_numbering():
    # 0 = the real "strange object"; [1]..[17] are the GENERIC class
    # dummies (objects.h 78-102), so FIRST_OBJECT is 18 (104-111).
    assert O.STRANGE_OBJECT == 0
    assert O.GENERIC_VENOM == 17
    assert O.ARROW == 18
    # weapons 18..88 (71 rows), armour 89..172 (84 rows: 12 helmets,
    # 10 dragon mails + 10 dragon scales -- the shimmering ones are
    # #if 0 -- 15 suits, 2 shirts, 12 cloaks, 9 shields, 4 gloves,
    # 10 boots).
    assert O.CROSSBOW == 88
    assert O.ELVEN_LEATHER_HELM == 89
    assert O.LEVITATION_BOOTS == 172
    # 28 rings 173..200 (objects.h 741-827)
    assert O.RIN_ADORNMENT == 173
    assert O.RIN_PROTECTION_FROM_SHAPE_CHAN == 200
    # 13 amulets 201..213 (objects.h 835-875)
    assert O.AMULET_OF_ESP == FIRST_AMULET == 201
    assert O.AMULET_OF_YENDOR == LAST_AMULET == 213
    # 50 tools 214..263 (objects.h 899-1028)
    assert O.LARGE_BOX == 214
    assert O.BELL_OF_OPENING == 263
    # 33 foods 264..296 (objects.h 1048-1117)
    assert O.TRIPE_RATION == 264
    assert O.TIN == 296
    # 26 potions 297..322 (objects.h 1125-1178)
    assert O.POT_WATER == 322
    # 43 scrolls 323..365: 21 magic + 20 extra labels + mail + blank
    # paper (objects.h 1187-1265)
    assert O.SCR_ENCHANT_ARMOR == 323
    assert O.SCR_STINKING_CLOUD == 343
    assert O.SC01 == 344
    assert O.SC10 == 353
    assert O.SC20 == 363
    assert O.SCR_MAIL == 364
    assert O.SCR_BLANK_PAPER == 365
    # 44 SPBOOK_CLASS rows 366..409: the 41 SPELL() rows (objects.h
    # 1293-1411), blank paper (1425), the novel (1433) and the Book of
    # the Dead (1438).  FIRST/LAST_SPELL bracket only the 41 that hold
    # a spell, because MAXSPELL keeps blank paper as the unused
    # terminator (objclass.h 182-184).
    assert O.SPE_DIG == FIRST_SPELL == 366
    assert O.SPE_CHAIN_LIGHTNING == 406
    assert O.SPE_BLANK_PAPER == LAST_SPELL == 407
    assert O.SPE_NOVEL == 408
    assert O.SPE_BOOK_OF_THE_DEAD == 409
    # 25 wands 410..434 + the 3 description-only WAN1..WAN3 rows
    assert O.WAN_LIGHT == 410
    assert O.WAN3 == 437
    # coins 438, gems 439..469 (22 real + 9 glass), gray stones
    # 470..474, then the five misc rows
    assert O.GOLD_PIECE == 438
    assert O.DILITHIUM_CRYSTAL == FIRST_REAL_GEM == 439
    assert O.JADE == LAST_REAL_GEM == 460
    assert O.WORTHLESS_WHITE_GLASS == FIRST_GLASS_GEM == 461
    assert O.WORTHLESS_VIOLET_GLASS == LAST_GLASS_GEM == 469
    assert O.LUCKSTONE == 470
    assert O.ROCK == 474
    assert O.BOULDER == 475
    assert O.STATUE == 476
    assert O.HEAVY_IRON_BALL == 477
    assert O.IRON_CHAIN == 478
    assert O.BLINDING_VENOM == 479
    assert O.ACID_VENOM == NUM_OBJECTS - 1 == 480


def test_derived_counts():
    # the two counts objclass.h 179-185 derives from the MARKERs
    assert LAST_REAL_GEM - FIRST_REAL_GEM + 1 == 22  # NUM_REAL_GEMS
    assert LAST_GLASS_GEM - FIRST_GLASS_GEM + 1 == 9  # NUM_GLASS_GEMS
    assert LAST_SPELL - FIRST_SPELL + 1 == 42  # MAXSPELL
    assert LAST_AMULET - FIRST_AMULET + 1 == 13


def test_class_bases():
    # init_objects() (o_init.c 168-208) walks objects[] from
    # MAXOCLASSES (18) up, recording in bases[] the first row of each
    # class it meets.  The walk never visits the strange object or the
    # 17 generic slots, so bases[ILLOBJ_CLASS] is left 0 and the
    # downward gap-fill loop (206-208) copies bases[WEAPON_CLASS] into
    # it: the ILLOBJ range is bases[ILLOBJ] .. bases[WEAPON]-1, i.e.
    # EMPTY (18..17).  bases[RANDOM_CLASS] gets the same value.
    assert BASES[ObjClass.ILLOBJ] == O.ARROW
    assert BASES[ObjClass.WEAPON] == O.ARROW
    assert BASES[ObjClass.ARMOR] == O.ELVEN_LEATHER_HELM
    assert BASES[ObjClass.RING] == O.RIN_ADORNMENT
    assert BASES[ObjClass.AMULET] == O.AMULET_OF_ESP
    assert BASES[ObjClass.TOOL] == O.LARGE_BOX
    assert BASES[ObjClass.FOOD] == O.TRIPE_RATION
    assert BASES[ObjClass.POTION] == O.POT_GAIN_ABILITY
    assert BASES[ObjClass.SCROLL] == O.SCR_ENCHANT_ARMOR
    assert BASES[ObjClass.SPBOOK] == O.SPE_DIG
    assert BASES[ObjClass.WAND] == O.WAN_LIGHT
    assert BASES[ObjClass.COIN] == O.GOLD_PIECE
    assert BASES[ObjClass.GEM] == O.DILITHIUM_CRYSTAL
    # the gray stones live in GEM_CLASS, so ROCK_CLASS starts at the
    # boulder (objects.h 1598-1622)
    assert BASES[ObjClass.ROCK] == O.BOULDER
    assert BASES[ObjClass.VENOM] == O.BLINDING_VENOM
    # bases[MAXOCLASSES] = bases[MAXOCLASSES + 1] = NUM_OBJECTS
    # (o_init.c 202) is what makes bases[class]..bases[class+1]-1 the
    # class's range
    assert BASES[MAXOCLASSES] == NUM_OBJECTS
    # each base really is the FIRST row of its class -- the property
    # init_objects panics over (o_init.c 179-185)
    for cls in range(ObjClass.WEAPON, MAXOCLASSES):
        first_row = BASES[cls]
        assert OBJECTS[first_row].oclass == cls
        assert OBJECTS[first_row - 1].oclass != cls


def test_class_glyphs_match_defsym():
    """DEF_OC_SYMS is the transcription of defsym.h's OBJCLASS table
    (the C 5.0 object-class glyphs): the character is the C glyph, the
    index the oclass, slot 0 the RANDOM placeholder (drawing.c 25 --
    C's def_oc_syms[0] is {'\\0', "", ""})."""
    assert len(DEF_OC_SYMS) == MAXOCLASSES
    assert DEF_OC_SYMS[0].sym == ""
    assert DEF_OC_SYMS[ObjClass.ILLOBJ].sym == "]"
    assert DEF_OC_SYMS[ObjClass.WEAPON].sym == ")"
    assert DEF_OC_SYMS[ObjClass.ARMOR].sym == "["
    assert DEF_OC_SYMS[ObjClass.RING].sym == "="
    assert DEF_OC_SYMS[ObjClass.AMULET].sym == '"'
    assert DEF_OC_SYMS[ObjClass.TOOL].sym == "("
    assert DEF_OC_SYMS[ObjClass.FOOD].sym == "%"
    assert DEF_OC_SYMS[ObjClass.POTION].sym == "!"
    assert DEF_OC_SYMS[ObjClass.SCROLL].sym == "?"
    assert DEF_OC_SYMS[ObjClass.SPBOOK].sym == "+"
    assert DEF_OC_SYMS[ObjClass.WAND].sym == "/"
    assert DEF_OC_SYMS[ObjClass.COIN].sym == "$"
    assert DEF_OC_SYMS[ObjClass.GEM].sym == "*"
    assert DEF_OC_SYMS[ObjClass.ROCK].sym == "`"
    assert DEF_OC_SYMS[ObjClass.BALL].sym == "0"
    assert DEF_OC_SYMS[ObjClass.CHAIN].sym == "_"
    assert DEF_OC_SYMS[ObjClass.VENOM].sym == "."
    # the <CLASS>_SYM constants (enum objclass_defchars, defsym.h
    # 409-413) agree with the table; COIN's row is the OBJCLASS2 entry
    # whose defchar enum name is GOLD_SYM, not COIN_SYM (defsym.h 446-448,
    # 479)
    assert WEAPON_SYM == DEF_OC_SYMS[ObjClass.WEAPON].sym
    assert SPBOOK_SYM == DEF_OC_SYMS[ObjClass.SPBOOK].sym
    assert GOLD_SYM == DEF_OC_SYMS[ObjClass.COIN].sym
    # the renderer's lookup (C: def_oc_syms[oclass].sym)
    assert class_glyph(ObjClass.WAND) == "/"
    assert class_glyph(0) == ""
    # out of range: a port-side guard only -- C indexes a
    # MAXOCLASSES-long table and has no such query
    assert class_glyph(99) == ""


def test_generic_slots():
    # GENERIC (objects.h 72-75) passes BITS(0,0,0,0,0,0,0,1,...), i.e.
    # nil for everything except `nwsh`; the generics are
    # NOT-wishable, not unique.  init_objects panics if
    # objects[i].oc_class != i for 1..MAXOCLASSES-1 (o_init.c 156-162).
    for i in range(1, MAXOCLASSES):
        assert OBJECTS[i].oclass == i
        assert not OBJECTS[i].unique
        assert OBJECTS[i].nowish
        assert OBJECTS[i].prob == 0
        assert OBJECTS[i].name == f"generic {OBJECTS[i].descr}"


def test_weapon_rows():
    arrow = OBJECTS[O.ARROW]
    assert arrow.oclass == ObjClass.WEAPON
    assert arrow.subtyp == -20  # -P_BOW (skills.h 43)
    assert arrow.oc1 == 0  # no hit bonus
    assert arrow.wsdam == 6 and arrow.wldam == 6
    # PROJECTILE passes BITS(kn,1,1,...) with chrg = 1
    assert arrow.merge and arrow.uses_known and arrow.charged
    assert arrow.material == 11  # IRON
    assert arrow.nutrition == arrow.weight == 1  # weapons eat their wt
    # ammo/launcher pairing
    assert OBJECTS[O.ARROW].subtyp == -OBJECTS[O.BOW].subtyp
    assert OBJECTS[O.CROSSBOW_BOLT].subtyp == -OBJECTS[O.CROSSBOW].subtyp
    assert OBJECTS[O.DART].subtyp == -23  # -P_DART (skills.h 46)
    assert OBJECTS[O.SHURIKEN].subtyp == -24  # -P_SHURIKEN (skills.h 47)
    # bow: sdam=ldam=2, no hit bonus, mergeable bit is 0
    bow = OBJECTS[O.BOW]
    assert bow.wsdam == 2 and bow.wldam == 2
    assert not bow.merge
    assert OBJECTS[O.SLING].subtyp == 21  # P_SLING
    assert OBJECTS[O.KATANA].oc1 == 1
    assert OBJECTS[O.TWO_HANDED_SWORD].big
    assert OBJECTS[O.DWARVISH_MATTOCK].oc1 == -1


def test_armor_rows():
    plate = OBJECTS[O.PLATE_MAIL]
    assert plate.armor_ac == 7  # 10 - ac(3)
    assert plate.oc2 == 2  # a_can
    assert plate.subtyp == 0  # ARM_SUIT
    assert plate.big  # the ARMOR `blk` argument lands in oc_big
    helm = OBJECTS[O.ELVEN_LEATHER_HELM]
    assert helm.subtyp == 2  # ARM_HELM
    assert helm.armor_ac == 1  # 10 - 9
    shield = OBJECTS[O.SMALL_SHIELD]
    assert shield.subtyp == 1  # ARM_SHIELD
    cloak = OBJECTS[O.CLOAK_OF_PROTECTION]
    assert cloak.subtyp == 5  # ARM_CLOAK
    assert cloak.oprop == 59  # PROTECTION (prop.h 82)
    boots = OBJECTS[O.SPEED_BOOTS]
    assert boots.subtyp == 4  # ARM_BOOTS
    assert boots.oprop == 64  # FAST (prop.h 87)
    gloves = OBJECTS[O.GAUNTLETS_OF_POWER]
    assert gloves.subtyp == 3  # ARM_GLOVES
    # dragon gear order matches the dragons (mail 101..110, scales
    # 111..120); the shimmering rows are #if 0 (objects.h 509-512,
    # 536-539) which is what keeps this run contiguous
    assert O.GRAY_DRAGON_SCALE_MAIL == 101
    assert O.YELLOW_DRAGON_SCALE_MAIL == 110
    assert O.GRAY_DRAGON_SCALES == 111
    assert O.YELLOW_DRAGON_SCALES == 120
    assert OBJECTS[O.RED_DRAGON_SCALE_MAIL].oprop == 1  # FIRE_RES


def test_ring_rows():
    ring = OBJECTS[O.RIN_PROTECTION]
    assert ring.oprop == 59  # PROTECTION
    assert ring.weight == 3 and ring.nutrition == 15  # RING macro
    # the RING macro feeds its `spec` flag to BOTH uses_known and
    # charged (objects.h 736-740)
    assert ring.uses_known and ring.charged
    assert OBJECTS[O.RIN_ADORNMENT].oprop == 39  # ADORNED
    assert not OBJECTS[O.RIN_ADORNMENT].tough  # mohs 2 < 8 (HARDGEM)
    assert OBJECTS[O.RIN_WARNING].tough  # diamond, mohs 10


def test_amulet_rows():
    amulet = OBJECTS[O.AMULET_OF_YENDOR]
    assert amulet.unique and amulet.nowish and amulet.magic
    assert amulet.cost == 30000
    fake = OBJECTS[O.FAKE_AMULET_OF_YENDOR]
    assert not fake.magic and not fake.unique
    assert fake.descr == "Amulet of Yendor"
    assert OBJECTS[O.AMULET_OF_FLYING].oprop == 49  # FLYING


def test_tool_rows():
    assert OBJECTS[O.LARGE_BOX].oclass == ObjClass.TOOL
    assert OBJECTS[O.BAG_OF_HOLDING].magic
    assert OBJECTS[O.TIN_OPENER].weight == 4
    # WEPTOOL's oc1 carries the strike mode / hit bonus, PIERCE = 1
    assert OBJECTS[O.UNICORN_HORN].oc1 == 1
    assert OBJECTS[O.UNICORN_HORN].subtyp == 27  # P_UNICORN_HORN
    assert OBJECTS[O.CANDELABRUM_OF_INVOCATION].unique
    assert OBJECTS[O.BELL_OF_OPENING].charged


def test_food_rows():
    assert OBJECTS[O.TRIPE_RATION].nutrition == 200
    assert OBJECTS[O.TRIPE_RATION].delay == 2
    assert OBJECTS[O.LEMBAS_WAFER].nutrition == 800
    assert OBJECTS[O.CORPSE].prob == 0
    assert OBJECTS[O.EGG].uses_known  # FOOD's `unk` argument
    assert not OBJECTS[O.MEAT_RING].merge  # "special case ... not mergeable"
    assert OBJECTS[O.FOOD_RATION].cost == 45  # 800/20 + 5
    assert OBJECTS[O.TIN].prob == 75


def test_potion_rows():
    assert OBJECTS[O.POT_HEALING].prob == 115
    assert OBJECTS[O.POT_HEALING].descr == "purple-red"
    assert not OBJECTS[O.POT_WATER].magic
    assert OBJECTS[O.POT_CONFUSION].oprop == 14  # CONFUSION
    assert OBJECTS[O.POT_SPEED].oprop == 64  # FAST
    assert OBJECTS[O.POT_LEVITATION].weight == 20
    assert OBJECTS[O.POT_LEVITATION].nutrition == 10


def test_scroll_rows():
    # scrolls are paper, mergeable, never a container, 5 weight, and
    # worth nutrition 6 (the SCROLL macro, objects.h 1182-1186)
    ident = OBJECTS[O.SCR_IDENTIFY]
    assert ident.prob == 180
    assert ident.material == 5  # PAPER
    assert ident.weight == 5 and ident.nutrition == 6
    assert OBJECTS[O.SCR_STINKING_CLOUD].descr == "VELOX NEB"
    # the 20 extra labels carry a description and NO name (NoDes);
    # they are `magic` with prob 0 so that obj_shuffle_range's
    # "first non-magic row" scan runs past them to SCR_MAIL
    # (objects.h 1236-1259, o_init.c 268-318)
    assert OBJECTS[O.SC10].descr == "ASHPD SODALG"
    assert OBJECTS[O.SC10].name is None
    assert OBJECTS[O.SC10].prob == 0
    assert OBJECTS[O.SC10].magic
    # ... and the mail row is the non-magic row that stops that scan
    mail = OBJECTS[O.SCR_MAIL]
    assert not mail.magic
    assert mail.descr == "stamped" and mail.prob == 0
    assert not OBJECTS[O.SCR_BLANK_PAPER].magic
    assert OBJECTS[O.SCR_BLANK_PAPER].prob == 28
    assert OBJECTS[O.SCR_BLANK_PAPER].cost == 60


def test_spellbook_rows():
    dig = OBJECTS[O.SPE_DIG]
    assert dig.spell_level == 5  # SPELL's `level` -> oc_level (oc_oc2)
    # #define PAPER LEATHER (objects.h 1292) covers exactly the two
    # books whose descriptions speak of pages rather than covers:
    # dig ("parchment") and magic missile ("vellum"); the #undef at
    # 1299 puts every later book back to PAPER
    assert dig.material == 7  # LEATHER
    assert OBJECTS[O.SPE_MAGIC_MISSILE].material == 7
    assert OBJECTS[O.SPE_FIREBALL].material == 5  # PAPER
    assert dig.cost == 500  # level * 100
    fod = OBJECTS[O.SPE_FINGER_OF_DEATH]
    assert fod.spell_level == 7
    assert OBJECTS[O.SPE_BLANK_PAPER].subtyp == 0  # P_NONE
    assert not OBJECTS[O.SPE_BLANK_PAPER].magic
    assert OBJECTS[O.SPE_NOVEL].uses_known
    dead = OBJECTS[O.SPE_BOOK_OF_THE_DEAD]
    assert dead.unique and dead.nowish
    assert dead.spell_level == 7
    assert dead.cost == 10000


def test_wand_rows():
    assert OBJECTS[O.WAN_LIGHT].dir == 1  # NODIR
    assert OBJECTS[O.WAN_DIGGING].dir == 3  # RAY
    assert OBJECTS[O.WAN_STRIKING].dir == 2  # IMMEDIATE
    assert OBJECTS[O.WAN_WISHING].prob == 5
    # WAND's first argument is the type/description, which the three
    # extra label rows have and the real wands do not (objects.h
    # 1502-1504)
    assert OBJECTS[O.WAN1].name is None
    assert OBJECTS[O.WAN1].descr == "forked"
    assert not OBJECTS[O.WAN_NOTHING].magic  # 0, not False: plain int


def test_coin_gem_rows():
    coin = OBJECTS[O.GOLD_PIECE]
    assert coin.prob == 1000 and coin.cost == 1
    assert coin.weight == 1
    dia = OBJECTS[O.DIAMOND]
    assert dia.cost == 4000 and dia.tough  # mohs 10
    assert dia.subtyp == -21  # the GEM macro's -P_SLING
    glass = OBJECTS[O.WORTHLESS_BLUE_GLASS]
    assert not glass.tough  # mohs 5
    assert glass.material == 19  # GLASS
    rock = OBJECTS[O.ROCK]
    assert rock.name_known and rock.prob == 100
    assert rock.wsdam == 3 and rock.wldam == 3
    assert not rock.magic
    assert OBJECTS[O.LUCKSTONE].magic  # ROCK's mgc argument


def test_misc_rows():
    boulder = OBJECTS[O.BOULDER]
    assert boulder.big and boulder.weight == 6000
    assert boulder.wsdam == 20 and boulder.nutrition == 2000
    assert OBJECTS[O.STATUE].oclass == ObjClass.ROCK
    ball = OBJECTS[O.HEAVY_IRON_BALL]
    assert ball.dir == 4  # WHACK
    assert ball.oclass == ObjClass.BALL
    venom = OBJECTS[O.ACID_VENOM]
    assert venom.oclass == ObjClass.VENOM
    assert venom.wsdam == 6 and venom.nowish
