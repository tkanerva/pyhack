"""PLAN-SPLEV phase 5: des.monster / des.object (core.des).

The pins for ``sp_lev.c``'s lspo_monster (3214-3401) + create_monster
(1924-2188) and lspo_object (3557-3765) + create_object (2193-2441),
over name_to_monplus (mondata.c 892-1085) and find_objtype
(3468-3537).  The rng stand-in is the constant one (these pins test
the wiring: what was built, where, with which fields); the shape
tripwires are C's exact error strings.
"""

from __future__ import annotations

import pytest

from conftest import make_map, make_world
from core import des as D
from core.makemon import STRAT_WAITFORU
from core.mondata import name_to_monplus, title_to_mon
from core.monst import FEMALE, MONS, NEUTRAL, PM_NAMES, def_char_to_monclass
from core.monst_defs import S_DRAGON, S_GIANT
from core.objects import OBJECTS, O, ObjClass, def_char_to_objclass
from core.role import PM_DWARF, PM_ELF, RACES


class _ZeroRng:
    """Every draw the low roll (the wiring pins -- no stream arithmetic)."""

    def rn2(self, x):
        return 0

    def rn1(self, x, y):
        return y

    def rnd(self, x):
        return 1

    def d(self, n, sides):
        return n

    def rne(self, x, y):
        return y

    def randint(self, a, b):
        return a


def _des(width=12, height=8):
    w = make_world(map=make_map(width, height))
    return D.Des(world=w, map=w.map, rng=_ZeroRng())


# ------------------------------------------------------------
# name_to_monplus (mondata.c 882-1085)
# ------------------------------------------------------------


def test_name_to_monplus_finds_a_species_and_strips_the_article():
    want = PM_NAMES.index("wood nymph")
    assert name_to_monplus("wood nymph")[0] == want
    assert name_to_monplus("a wood nymph")[0] == want
    assert name_to_monplus("an wood nymph")[0] == want
    assert name_to_monplus("the wood nymph")[0] == want


def test_name_to_monplus_singularizes_the_plurals():
    assert name_to_monplus("wood nymphs")[0] == PM_NAMES.index("wood nymph")
    assert name_to_monplus("wolves")[0] == PM_NAMES.index("wolf")
    assert name_to_monplus("dust vortices")[0] == PM_NAMES.index("dust vortex")
    # C's "zombies" exception: the -ies rule leaves it alone, and the
    # trailing "s" rule still matches the species
    assert name_to_monplus("kobold zombies")[0] == PM_NAMES.index("kobold zombie")


def test_name_to_monplus_uses_the_alt_table_and_its_gender():
    i, g = name_to_monplus("aligned priestess")
    assert i == PM_NAMES.index("aligned cleric")
    assert g == FEMALE
    assert name_to_monplus("grey dragon")[0] == PM_NAMES.index("gray dragon")
    assert name_to_monplus("mindflayer")[0] == PM_NAMES.index("mind flayer")
    assert name_to_monplus("halfling")[0] == PM_NAMES.index("hobbit")
    assert name_to_monplus("cavemen")[0] == PM_NAMES.index("cave dweller")
    # the human were-forms are their own rows, not the animal form
    assert name_to_monplus("human wererat")[0] == PM_NAMES.index("wererat", 200)


def test_name_to_monplus_answers_non_pm_for_an_unknown_name():
    assert name_to_monplus("zzz not a monster")[0] == -1


# ------------------------------------------------------------
# des.monster (lspo_monster 3214-3401, create_monster 1924-2188)
# ------------------------------------------------------------


def test_monster_creates_the_species_at_the_coordinate():
    d = _des()
    mon = D.monster(d, id="wood nymph", x=3, y=2)
    assert mon is not None
    assert mon.mnum == PM_NAMES.index("wood nymph")
    assert mon.pos == (4, 2)  # the frame adds xstart 1 (cvt_to_abscoord)
    assert mon.lev == d.world.lev
    assert d.world.actors[mon.id] is mon
    assert mon.female is True  # the nymph row is M2_FEMALE


def test_monster_class_glyph_draws_a_species_of_the_class():
    d = _des()
    mon = D.monster(d, id="D", x=3, y=2)
    assert mon is not None and mon.mdata is not None
    assert int(mon.mdata.mlet) == int(S_DRAGON)
    mon2 = D.monster(d, class_="H", x=5, y=2)
    assert mon2 is not None and mon2.mdata is not None
    assert int(mon2.mdata.mlet) == int(S_GIANT)


class _RollRng(_ZeroRng):
    """_ZeroRng, but rn2(3) answers 1 (the In_mines re-roll fires)."""

    def rn2(self, x):
        return 1 if x == 3 else 0


def _race_index(mnum):
    return next(i for i, r in enumerate(RACES) if r.mnum == mnum)


def test_monster_in_the_mines_rerolls_your_own_race():
    """C sp_lev.c 1959-1961: In_mines && your_race(pm) &&
    (Race_if(PM_DWARF) || Race_if(PM_GNOME)) && rn2(3) clears the
    species (a random monster instead).  The control: the same dwarf
    hero OUTSIDE the mines, and a non-dwarf hero inside them, both
    keep the dwarf."""
    # the control: a dwarf hero, not in the mines
    w = make_world(map=make_map(12, 8))
    w.hero_race = _race_index(PM_DWARF)
    d = D.Des(world=w, map=w.map, rng=_RollRng())
    mon = D.monster(d, id="dwarf", x=3, y=2)
    assert mon is not None and mon.mnum == PM_DWARF
    # a dwarf hero IN the mines, rn2(3) == 0: still a dwarf
    w = make_world(map=make_map(12, 8))
    w.hero_race = _race_index(PM_DWARF)
    w.mines_dnum = w.uz.dnum
    d = D.Des(world=w, map=w.map, rng=_ZeroRng())
    mon = D.monster(d, id="dwarf", x=3, y=2)
    assert mon is not None and mon.mnum == PM_DWARF
    # ...rn2(3) == 1: the species is cleared and a random monster comes
    w = make_world(map=make_map(12, 8))
    w.hero_race = _race_index(PM_DWARF)
    w.mines_dnum = w.uz.dnum
    d = D.Des(world=w, map=w.map, rng=_RollRng())
    mon = D.monster(d, id="dwarf", x=3, y=2)
    assert mon is None or mon.mnum != PM_DWARF
    # an ELF hero in the mines: your_race fails, so the dwarf stays
    w = make_world(map=make_map(12, 8))
    w.hero_race = _race_index(PM_ELF)
    w.mines_dnum = w.uz.dnum
    d = D.Des(world=w, map=w.map, rng=_RollRng())
    mon = D.monster(d, id="dwarf", x=3, y=2)
    assert mon is not None and mon.mnum == PM_DWARF


def test_monster_rejects_an_unknown_id_with_cs_message():
    d = _des()
    with pytest.raises(ValueError, match="Unknown monster id"):
        D.monster(d, id="not a monster at all", x=3, y=2)


def test_monster_rejects_an_unknown_class():
    d = _des()
    with pytest.raises(ValueError, match="create_monster: unknown monster class"):
        D.monster(d, class_="!", x=3, y=2)


def test_monster_sets_the_attribute_fields():
    d = _des()
    mon = D.monster(
        d,
        id="hill orc",
        x=3,
        y=2,
        peaceful=False,
        asleep=True,
        cancelled=True,
        revived=True,
        avenge=True,
        stunned=True,
        confused=True,
        fleeing=5,
        blinded=300,
        waiting=True,
    )
    assert mon is not None
    assert mon.mpeaceful is False
    assert mon.sleeping == 1
    assert mon.mcan is True
    assert mon.mrevived is True
    assert mon.mavenge is True
    assert mon.stunned == 1
    assert mon.confused == 1
    assert mon.mflee == 1
    assert mon.mfleetim == 5
    assert mon.blind == 300 % 127  # C: blinded % 127
    assert mon.mstrategy & STRAT_WAITFORU


def test_monster_invisible_sets_minvis_and_perminvis():
    """sp_lev.c 2146-2148: `if (m->invis) mtmp->minvis = mtmp->perminvis = 1;`
    -- the minvis state Wave 221 added, wired to des.monster's
    `invisible` attribute (Wave 226)."""
    d = _des()
    mon = D.monster(d, id="hill orc", x=3, y=2, invisible=True)
    assert mon is not None
    assert mon.minvis == 1 and mon.perminvis == 1
    # the default stays visible
    plain = D.monster(d, id="hill orc", x=5, y=2)
    assert plain is not None
    assert plain.minvis == 0 and plain.perminvis == 0


def test_monster_m_lev_adj_clamps_to_the_c_bounds():
    d = _des()
    hi = D.monster(d, id="hill orc", x=3, y=2, m_lev_adj=100)
    lo = D.monster(d, id="hill orc", x=5, y=2, m_lev_adj=-100)
    assert hi is not None and hi.m_lev == 49
    assert lo is not None and lo.m_lev == 0


def test_monster_appear_as_prefixes_and_the_unknown_arm():
    d = _des()
    # the appear_as arm is a named skip, but the parse is live: a bad
    # prefix still raises C's message
    with pytest.raises(ValueError, match="Unknown appear_as type"):
        D.monster(d, id="small mimic", x=3, y=2, appear_as="bogus:boulder")
    mon = D.monster(d, id="small mimic", x=3, y=2, appear_as="obj:boulder")
    assert mon is not None
    assert mon.mnum == PM_NAMES.index("small mimic")


def test_monster_inventory_callback_puts_the_objects_in_its_pack():
    d = _des()
    got = {}

    def inv(mon):
        got["mon"] = mon
        got["rock"] = D.object_(d, id="rock")

    mon = D.monster(d, id="hill orc", x=3, y=2, inventory=inv)
    assert mon is not None
    assert got["mon"] is mon
    assert got["rock"].carrier == mon.id
    assert [i.id for i in mon.inventory] == [got["rock"].id]
    assert d.invent_carrying_monster is None  # spo_end_moninvent cleared it


def test_monster_keep_default_invent_false_discards_the_kit():
    d = _des()
    mon = D.monster(d, id="hill orc", x=3, y=2, keep_default_invent=False)
    assert mon is not None
    assert mon.inventory == []


# ------------------------------------------------------------
# des.object (lspo_object 3557-3765, create_object 2193-2441)
# ------------------------------------------------------------


def test_object_places_the_named_object_at_the_square():
    d = _des()
    it = D.object_(d, id="boulder", x=3, y=2)
    assert it is not None
    assert it.otyp == int(O.BOULDER)
    assert it.pos == (4, 2)
    assert d.world.items[it.id] is it


def test_object_name_walk_strips_the_class_prefix():
    d = _des()
    it = D.object_(d, id="wand of striking", x=3, y=2)
    assert it is not None and it.otyp == int(O.WAN_STRIKING)
    it2 = D.object_(d, id="potion of healing", x=5, y=2)
    assert it2 is not None and it2.otyp == int(O.POT_HEALING)


def test_object_rejects_an_unknown_id_with_cs_message():
    d = _des()
    with pytest.raises(ValueError, match="Unknown object id"):
        D.object_(d, id="not an object at all", x=3, y=2)


def test_object_class_glyph_makes_a_random_object_of_the_class():
    d = _des()
    it = D.object_(d, class_="%", x=3, y=2)
    assert it is not None
    assert int(OBJECTS[it.otyp].oclass) == int(ObjClass.FOOD)


def test_object_quantity_merges_for_a_mergeable_object():
    d = _des()
    it = D.object_(d, id="wax candle", x=3, y=2, quantity=4)
    assert it is not None
    assert it.quan == 4  # C: the oc_merge arm keeps ONE stack


def test_object_quantity_creates_separate_objects_when_not_mergeable():
    d = _des()
    before = len(d.world.items)
    it = D.object_(d, id="boulder", x=3, y=2, quantity=3)
    assert it is not None
    assert len(d.world.items) - before == 3  # C: the quancnt loop
    assert it.otyp == int(O.BOULDER)


def test_object_sets_buc_and_spe():
    d = _des()
    wand = D.object_(d, id="wand of striking", x=1, y=1, buc="uncursed", spe=0)
    assert wand is not None
    assert wand.spe == 0
    assert not wand.blessed and not wand.cursed
    bl = D.object_(d, id="boulder", x=2, y=1, buc="blessed")
    assert bl is not None and bl.blessed
    cu = D.object_(d, id="boulder", x=3, y=1, buc="cursed")
    assert cu is not None and cu.cursed


def test_object_montype_sets_the_corpsenm():
    d = _des()
    it = D.object_(d, id="corpse", x=3, y=2, montype="shopkeeper")
    assert it is not None
    assert it.corpsenm == PM_NAMES.index("shopkeeper")
    it2 = D.object_(d, id="corpse", x=5, y=2, montype="aligned cleric")
    assert it2 is not None
    assert it2.corpsenm == PM_NAMES.index("aligned cleric")


def test_object_montype_unknown_raises_and_empty_tin_is_empty():
    d = _des()
    with pytest.raises(ValueError, match="Unknown montype"):
        D.object_(d, id="corpse", x=3, y=2, montype="zzz nobody")
    tin = D.object_(d, id="tin", x=5, y=2, montype="spinach")
    assert tin is not None
    assert tin.corpsenm == -1
    assert tin.spe == 1


def test_object_sets_eroded_locked_trapped_and_greased():
    d = _des()
    it = D.object_(d, id="chest", x=3, y=2, locked=True, trapped=True, greased=True)
    assert it is not None
    assert it.olocked is True
    assert it.otrapped is True
    assert it.greased is True
    er = D.object_(d, id="chest", x=5, y=2, eroded=6)
    assert er is not None
    assert er.oeroded == 6 % 4
    assert er.oeroded2 == (6 >> 2) % 4


def test_a_two_deep_container_chain_works():
    d = _des()
    got = {}

    def in_sack(sack):
        got["rock"] = D.object_(d, id="rock")

    def in_chest(chest):
        got["sack"] = D.object_(d, id="sack", contents=in_sack)

    chest = D.object_(d, id="chest", x=3, y=2, contents=in_chest)
    assert chest is not None
    sack = got["sack"]
    rock = got["rock"]
    assert chest.contents == [sack.id]
    assert sack.contents == [rock.id]
    assert rock.pos is None and rock.carrier is None
    assert d.container_stack == []  # spo_pop_container popped both


def test_def_char_class_tables():
    assert def_char_to_objclass("%") == int(ObjClass.FOOD)
    assert def_char_to_objclass("~") >= 18  # MAXOCLASSES: not a class glyph
    assert def_char_to_monclass("D") == int(S_DRAGON)
    assert def_char_to_monclass("!") == 61  # MAXMCLASSES


def test_title_to_mon_resolves_the_rank_titles():
    """C: botl.c 367-399 -- the rank-title fallback (the Wave-178
    port): the first hit wins, the female form is tested after the
    male, a NULL female form never matches, no hit answers NON_PM."""
    assert title_to_mon("Warrior")[0] == PM_NAMES.index("valkyrie")
    # the prefix walk (str_start_is): a partial title still hits
    assert title_to_mon("warriors")[0] == PM_NAMES.index("valkyrie")
    assert title_to_mon("CHAMPION")[0] == PM_NAMES.index("valkyrie")
    assert title_to_mon("Heroine")[0] == PM_NAMES.index("valkyrie")
    assert title_to_mon("Kunoichi")[0] == PM_NAMES.index("samurai")
    assert title_to_mon("Digger")[0] == PM_NAMES.index("archeologist")
    assert title_to_mon("Thief")[0] == PM_NAMES.index("rogue")
    assert title_to_mon("Shogun")[0] == PM_NAMES.index("samurai")
    assert title_to_mon("zzz not a title")[0] == -1


def test_name_to_monplus_falls_back_to_the_rank_titles():
    """C: mondata.c 1074-1075 -- the title_to_mon arm of
    name_to_monplus (the Wave-178 port; C's FIXME 1073: the gender
    does NOT propagate).

    "warrior" does NOT exercise the fallback: C's mons[] row 381 IS
    "warrior" (monsters.h 3897, NAM -> pmnames[NEUTRAL]), so the
    pmnames[] prefix loop answers it FIRST and the title arm never
    runs (the port's PM_NAMES carries the same row -- the same
    answer).  The fallback's own pin is a title that is NOT a species
    name (the Wave-178 measurement: "Warrior" -> 381, "Digger" ->
    the archeologist)."""
    i, g = name_to_monplus("warrior")
    assert i == PM_NAMES.index("warrior")  # C: 381, the pmnames arm
    assert g == NEUTRAL
    assert name_to_monplus("Digger")[0] == PM_NAMES.index("archeologist")
    assert name_to_monplus("zzz not a monster")[0] == -1


def test_monster_uses_the_mdata_row_of_the_named_species():
    d = _des()
    mon = D.monster(d, id="hill orc", x=3, y=2)
    assert mon is not None
    assert mon.mdata is MONS[PM_NAMES.index("hill orc")]
