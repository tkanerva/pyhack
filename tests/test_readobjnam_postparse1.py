"""PLAN-ITEMS H3b-2b: readobjnam postparse1 (objnam.c 4273-4697)."""

from __future__ import annotations

from conftest import SeqRng, make_world
from core import objnam
from core.eat import tin_variety_txt
from core.mondata import name_to_mon_details
from core.monst_data import PM_NAMES
from core.monst_defs import NON_PM
from core.objects import ObjClass, ObjType


def _parse(text, world=None, rng=None):
    w = world if world is not None else make_world()
    d = objnam.readobjnam_init(text, w)
    rng = rng if rng is not None else SeqRng()
    # This is the top-level stage order: preparse, charges, postparse1.
    objnam.readobjnam_preparse(d, w, rng)
    if not d.cnt:
        d.cnt = 1  # top-level readobjnam default before charges/postparse
    objnam.readobjnam_parse_charges(d)
    result = objnam.readobjnam_postparse1(d, w, rng)
    return d, result, w


def test_named_called_and_labelled_tails_are_removed():
    d, result, _ = _parse("heavy iron ball named hoei")
    assert result == 0
    assert d.name == "hoei"
    assert d.remaining == "heavy iron ball"

    d, result, _ = _parse("helm called telepathy")
    assert result == 1
    assert d.un == "telepathy"
    assert d.oclass == int(ObjClass.ARMOR)
    assert d.remaining == "helm"

    d, result, _ = _parse("scroll labeled QWERTY")
    # After the label is removed, C's class-word loop recognizes "scroll".
    assert result == 1
    assert d.dn == "QWERTY"
    assert d.remaining == ""
    assert d.oclass == int(ObjClass.SCROLL)


def test_amulet_real_fake_and_partial_fake_spellings():
    d, result, _ = _parse("Amulet of Yendor")
    assert result == 2
    assert d.typ == int(ObjType.AMULET_OF_YENDOR)
    assert d.real == 1 and d.fake == 0

    d, result, _ = _parse("cheap plastic imitation of the Amulet of Yendor")
    assert result == 2
    assert d.typ == int(ObjType.FAKE_AMULET_OF_YENDOR)
    assert d.real == 0 and d.fake == 1

    d, result, _ = _parse("plastic Amulet of Yendor")
    assert result == 2
    assert d.typ == int(ObjType.FAKE_AMULET_OF_YENDOR)


def test_pair_and_set_prefixes_update_count_and_remainder():
    d, result, _ = _parse("3 pair of boots")
    assert result == 0
    assert d.cnt == 6
    assert d.remaining == "boots"

    d, result, _ = _parse("pairs of boots")
    assert result == 0
    assert d.cnt == 1  # top-level default; pairs only doubles counts > 1
    assert d.remaining == "boots"

    d, result, _ = _parse("sets of boots")
    assert result == 0
    assert d.cnt == 1
    assert d.remaining == "boots"


def test_glob_canonicalizes_and_preserves_c_random_bound():
    d, result, _ = _parse("glob of gray ooze")
    assert result == 1
    assert d.remaining == "glob of gray ooze"
    assert d.globbuf == "glob of gray ooze"
    assert d.actualn == d.globbuf
    assert d.dn is None
    assert d.mntmp == NON_PM
    assert d.oclass == int(ObjClass.FOOD)

    # C: rn1(PM_BLACK_PUDDING - PM_GRAY_OOZE, PM_GRAY_OOZE).
    gray = PM_NAMES.index("gray ooze")
    black = PM_NAMES.index("black pudding")
    rng = SeqRng(black - gray - 1)
    d, result, _ = _parse("mystery glob", rng=rng)
    assert result == 1
    assert d.globbuf == "glob of green slime"  # rn2(3)=2, gray+2=green slime


def test_glob_switch_keeps_origbp_on_the_input_allocation():
    d, result, _ = _parse("glob of gray ooze")
    assert result == 1
    assert d.bp_is_globbuf
    assert d.bp_ref.buffer == "glob"
    assert d.actualn_ref.buffer == "glob"
    assert d.dn_ref is None
    assert d.origbp_ref.buffer == "input"
    assert not objnam._refs_equal(d.origbp_ref, d.actualn_ref)
    assert d.origbp_text == "glob of gray ooze"
    assert d.remaining == d.actualn == d.globbuf == "glob of gray ooze"
    assert d._orig_text == "glob of gray ooze\0"


def test_tin_variety_and_spinach_are_parsed_before_type_return():
    assert tin_variety_txt("rotten orc") == (7, 0)
    assert tin_variety_txt("soup made from orc") == (15, 2)
    assert tin_variety_txt("orc") == (0, -1)
    assert tin_variety_txt("rotten") == (0, -1)

    d, result, _ = _parse("tin of rotten orc")
    assert result == 2, (d.remaining, d.tmp, d.tvariety, d.mntmp)
    assert d.typ == int(ObjType.TIN)
    assert d.tmp == 7 and d.tvariety == 0
    assert d.mntmp == PM_NAMES.index("orc")

    d, result, _ = _parse("tin of spinach")
    # C's earlier " of spinach" strsubst removes that tail and leaves "tin".
    assert result == 0
    assert d.contents == objnam.TIN_SPINACH
    assert d.remaining == "tin"
    assert d.mntmp == NON_PM


def test_monster_remainder_strips_corpse_suffix_and_possessive_forms():
    d, result, _ = _parse("red dragon scales")
    assert result == 2
    assert d.typ == int(ObjType.GRAY_DRAGON_SCALES) + PM_NAMES.index(
        "red dragon"
    ) - PM_NAMES.index("gray dragon")
    assert d.mntmp == NON_PM

    d, result, _ = _parse("ettin zombie corpse")
    assert result == 0
    assert d.mntmp == PM_NAMES.index("ettin zombie")
    assert d.remaining == "corpse"

    d, result, _ = _parse("kobold zombies")
    assert result == 0
    # C's remainder points at the final "s"; makesingular("s") drops it
    # because p == bp + 1 satisfies C's suffix-removal guard.
    assert d.remaining == ""


def test_alternate_spelling_armour_and_special_food_names():
    d, result, _ = _parse("pickax")
    assert result == 2 and d.typ == int(ObjType.PICK_AXE)

    d, result, _ = _parse("silver armour")
    assert result == 1
    assert d.remaining == "silver"
    assert d.oclass == int(ObjClass.ARMOR)

    d, result, _ = _parse("paperback")
    assert result == 2 and d.typ == int(ObjType.SPE_NOVEL)

    d, result, _ = _parse("paperback spellbook")
    assert result == 3 and d.otmp is None

    d, result, _ = _parse("orange")
    assert result == 2 and d.typ == int(ObjType.ORANGE)

    d, result, _ = _parse("potion of holy water")
    assert result == 2 and d.typ == int(ObjType.POT_WATER)
    assert d.blessed == 1 and d.iscursed == 0

    d, result, _ = _parse("potion of unholy water")
    assert result == 2 and d.typ == int(ObjType.POT_WATER)
    assert d.iscursed == 1 and d.blessed == 0


def test_gold_creates_item_and_requests_status_refresh():
    d, result, w = _parse("6000 zorkmids")
    assert result == 3
    assert d.cnt == 5000
    assert d.otmp is not None
    assert d.otmp.otyp == int(ObjType.GOLD_PIECE)
    assert d.otmp.quan == 5000
    assert d.otmp.owt == 50
    assert w.botl_refresh is True

    d, result, w = _parse("gold")
    assert result == 3 and d.cnt == 1
    assert d.otmp is not None and d.otmp.quan == 1


def test_single_character_and_class_words_use_c_order():
    d, result, _ = _parse("/")
    assert result == 4 and d.oclass == int(ObjClass.WAND)

    d, result, _ = _parse("potion of healing")
    assert result == 1
    assert d.oclass == int(ObjClass.POTION)
    assert d.remaining == " of healing"
    assert d.actualn == "healing"

    d, result, _ = _parse("healing potion")
    assert result == 1
    assert d.oclass == int(ObjClass.POTION)
    assert d.remaining == "healing"
    assert d.actualn == d.dn == "healing"


def test_wizard_trap_objects_and_armed_trap_stage():
    w = make_world()
    w.wizard = True
    d, result, _ = _parse("bear trap object", w)
    assert result == 2 and d.typ == int(ObjType.BEARTRAP)

    d, result, _ = _parse("land mine object", w)
    assert result == 2 and d.typ == int(ObjType.LAND_MINE)

    d, result, _ = _parse("trapped bear trap", w)
    assert result == 5
    assert d.remaining == "bear trap"

    w.wizard = False
    d, result, _ = _parse("bear trap", w)
    assert result == 0


def test_monster_details_returns_original_input_remainder_offset():
    monster, gender, rest = name_to_mon_details("kobold zombies")
    assert monster == PM_NAMES.index("kobold zombie")
    assert rest == len("kobold zombie")


def test_name_to_mon_details_matches_c_plural_buffer_offsets():
    # C rewrites trailing plural spellings in its local buffer before computing
    # remainder_p; the offset is relative to the original input.
    assert name_to_mon_details("wolves")[2] == len("wolf")
    assert name_to_mon_details("dust vortices")[2] == len("dust vortex")
    assert name_to_mon_details("a grey dragon")[2] == len("a grey dragon")


def test_glob_buffer_switch_and_exact_monster_reset_are_explicit():
    d, result, _ = _parse("gray ooze glob")
    assert result == 1
    assert d.bp_is_globbuf is True
    assert d.remaining == "glob of gray ooze"

    d, result, _ = _parse("kobold zombie")
    assert result == 0
    assert d.mntmp == NON_PM
    assert d.remaining == "kobold zombie"


def test_glob_short_circuit_and_original_bp_state_match_c():
    d, result, _ = _parse("glob", rng=SeqRng(0))
    assert result == 1
    assert d.p_idx is None  # basic glob short-circuits before glob-of searches
    assert d.origbp_text == "glob"
    assert d.remaining == "glob of gray ooze"

    d, result, _ = _parse("glob of gray ooze")
    assert result == 1
    assert d.p_idx == 0
    assert d.origbp_text == "glob of gray ooze"


def test_eos_pointer_is_recorded_for_later_postparse_stages():
    d, result, _ = _parse("silver armour")
    assert result == 1
    # C subtracts "armor" from eos(bp), writes the preceding space to NUL,
    # and leaves p pointing one past the new eos (not at eos itself).
    assert d.p_idx == len("silver") + 1
    assert d.remaining == "silver"

    d, result, _ = _parse("healing potion")
    assert result == 1
    assert d.p_idx == len("healing") + 1
    assert d.remaining == "healing"


def test_single_character_plural_suffix_is_dropped_like_c():
    from core.hacklib_inflection import makesingular

    assert makesingular("s") == ""  # C: p == bp + 1 satisfies the guard
    d, result, _ = _parse("s")
    assert result == 0
    assert d.remaining == ""
