"""PLAN-ITEMS H3b-3a: top-level readobjnam dispatch and creation."""

from conftest import make_world
from core import objnam
from core.objects import ObjType, Skill


class FullRng:
    """Full C dice surface; defaults make each roll deterministic."""

    def __init__(self, *values):
        self.values = list(values)
        self.bounds = []

    def rn2(self, x):
        self.bounds.append(("rn2", x))
        return self.values.pop(0) % x if self.values else 0

    def rnd(self, x):
        self.bounds.append(("rnd", x))
        return x if not self.values else 1 + (self.values.pop(0) % x)

    def rn1(self, x, y):
        self.bounds.append(("rn1", x, y))
        return y + (self.values.pop(0) % x if self.values else 0)

    def rne(self, x, ulevel=1):
        self.bounds.append(("rne", x, ulevel))
        return max(5, ulevel // 3)

    def d(self, n, x):
        return n + sum(self.rn2(x) for _ in range(n))

    def randint(self, a, b):
        self.bounds.append(("randint", a, b))
        return self.values.pop(0) if self.values else a

    def choice(self, seq):
        return self.values.pop(0) if self.values else seq[0]


def _wish(text, world=None, rng=None):
    w = world if world is not None else make_world()
    rng = rng if rng is not None else FullRng()
    return objnam.readobjnam(text, w, rng), w, rng


def test_nothing_and_failed_match_return_without_creating():
    marker = object()
    assert objnam.readobjnam("  NOTHING  ", make_world(), FullRng(), marker) is marker
    assert objnam.readobjnam("nil", make_world(), FullRng(), marker) is marker
    assert objnam.readobjnam("none", make_world(), FullRng(), marker) is marker
    item, _, rng = _wish("splash of acid venom")
    assert item is None
    assert rng.bounds == [("rn2", 501)]


def test_explicit_item_and_count_are_created_but_not_placed():
    item, w, rng = _wish("  3   healing   potions ")
    assert item is not None
    assert item.otyp == int(ObjType.POT_HEALING)
    assert item.quan == 3
    assert item.owt == 60
    assert item.pos is None and item.carrier is None
    assert item.id in w.items
    assert rng.bounds == [("rn2", 116), ("rn2", 4), ("rn2", 2), ("rnd", 6)]


def test_quantity_limit_for_non_merge_ammo_and_missiles():
    item, _, _ = _wish("20 daggers")
    assert item is not None and item.quan == 1
    item, _, _ = _wish("20 arrows")
    assert item is not None and item.quan == 20 and item.owt == 20
    item, _, _ = _wish("20 rocks")
    assert item is not None and item.quan == 20 and item.owt == 200


def test_glob_sizes_are_weight_not_quantity():
    expected = (
        ("glob of gray ooze", 20),
        ("2 glob of gray ooze", 40),
        ("medium glob of gray ooze", 120),
        ("large glob of gray ooze", 320),
        ("very large glob of gray ooze", 520),
    )
    for text, weight in expected:
        item, _, _ = _wish(text)
        assert item is not None
        assert item.otyp == int(ObjType.GLOB_OF_GRAY_OOZE)
        assert item.globby and item.quan == 1
        assert item.owt == weight, (text, item.owt)
        assert item.corpsenm == objnam.PM_GRAY_OOZE


def test_pudding_corpse_request_becomes_corresponding_glob():
    item, _, _ = _wish("corpse of black pudding")
    assert item is not None
    assert item.otyp == int(ObjType.GLOB_OF_BLACK_PUDDING)
    assert item.globby and item.quan == 1 and item.owt == 20


def test_heavy_ball_and_towel_special_spe_and_weight():
    item, _, _ = _wish("very heavy iron ball")
    assert item is not None and item.otyp == int(ObjType.HEAVY_IRON_BALL)
    assert item.owt == 640
    item, _, rng = _wish("wet towel")
    assert item is not None and item.spe == 3
    assert rng.bounds[0] == ("rn2", 3)
    item, _, rng = _wish("moist towel")
    assert item is not None and item.spe == 2
    assert rng.bounds[0] == ("rnd", 2)


def test_buc_erosion_recharge_and_dilution_state():
    item, _, _ = _wish("cursed rusty dagger")
    assert item is not None
    assert item.cursed and not item.blessed
    assert item.oeroded == 1
    item, _, _ = _wish("unholy corroded corrodeproof dagger")
    assert item is not None
    assert item.cursed and item.oeroded2 == 1 and item.oerodeproof
    item, _, _ = _wish("wand of cancellation (5:2)")
    assert item is not None
    assert item.spe == 2 and item.recharged == 5
    item, _, _ = _wish("diluted healing potion")
    assert item is not None and item.odiluted
    item, _, _ = _wish("diluted water")
    assert item is not None and not item.odiluted


def test_box_lock_trap_and_empty_container_state():
    item, _, _ = _wish("locked trapped chest")
    assert item is not None and item.olocked and item.otrapped and not item.obroken
    item, _, _ = _wish("broken trapped chest")
    assert item is not None and item.obroken and not item.olocked and not item.otrapped
    item, _, _ = _wish("unlocked chest")
    assert item is not None and not item.olocked and not item.obroken
    item, _, _ = _wish("empty large box")
    assert item is not None and item.contents == []
    item, _, _ = _wish("empty bag of tricks")
    assert item is not None and item.spe == 0 and item.contents == []


def test_non_wizard_special_object_substitutions_and_wizard_gate():
    substitutions = (
        ("Amulet of Yendor", ObjType.AMULET_OF_YENDOR, ObjType.FAKE_AMULET_OF_YENDOR),
        ("Bell of Opening", ObjType.BELL_OF_OPENING, ObjType.BELL),
        ("Book of the Dead", ObjType.SPE_BOOK_OF_THE_DEAD, ObjType.SPE_BLANK_PAPER),
        ("Magic Lamp", ObjType.MAGIC_LAMP, ObjType.OIL_LAMP),
    )
    for text, original, substitute in substitutions:
        item, _, _ = _wish(text)
        assert item is not None and item.otyp == int(substitute), text
    # The parser spends its rn2(1) roll before rnd_class's rnd(25).
    item, _, rng = _wish("Candelabrum of Invocation", rng=FullRng(0, 0))
    assert item is not None and item.otyp == int(ObjType.TALLOW_CANDLE)
    assert ("rnd", 25) in rng.bounds

    w = make_world()
    w.wizard = True
    for text, original, _substitute in substitutions:
        item, _, _ = _wish(text, w)
        assert item is not None and item.otyp == int(original), text
    item, _, _ = _wish("splash of acid venom", w)
    assert item is not None and item.spe == 1


def test_polearm_hammer_and_random_class_fallback():
    item, _, rng = _wish("polearm")
    assert item is not None and objnam.OBJECTS[item.otyp].subtyp == int(
        Skill.P_POLEARMS
    )
    assert rng.bounds[0] == ("rn2", 12)
    item, _, rng = _wish("hammer")
    assert item is not None and objnam.OBJECTS[item.otyp].subtyp == int(Skill.P_HAMMER)
    assert rng.bounds[0] == ("rn2", 1)
    item, _, rng = _wish(None)
    assert item is not None
    assert rng.bounds[0] == ("rn2", len(objnam.WRPSYM))


def test_spinach_empty_tin_and_fruit_special_state():
    item, _, _ = _wish("tin of spinach")
    assert item is not None and item.spe == 1 and item.corpsenm == -1
    item, _, _ = _wish("empty tin")
    assert item is not None and item.spe == 0 and item.corpsenm == -1
    item, _, _ = _wish("slime mold")
    assert item is not None and item.spe == 1
    item, _, _ = _wish("2 slime molds")
    assert item is not None and item.quan == 2 and item.spe == 1


def test_wpnskill_selection_uses_candidates_in_object_order():
    rng = FullRng(0, 1, 2)
    first = objnam.rnd_otyp_by_wpnskill(make_world(), rng, int(Skill.P_POLEARMS))
    assert objnam.OBJECTS[first].subtyp == int(Skill.P_POLEARMS)
    assert rng.bounds == [("rn2", 12)]
    assert rng.values == [1, 2]


def test_glob_weight_limit_and_wizkit_override():
    w = make_world()
    # C rn1(5, 2) with zero selects 2; a request for 20 globs is capped to 2.
    item, _, _ = _wish("20 glob of gray ooze", w)
    assert item is not None and item.owt == 40 and item.quan == 1

    # C caps Wizkit wishes too: its condition is
    # !wizard || wizkit_wishing || y_n(...) != 'y'.
    w.wizkit_wishing = True
    item, _, _ = _wish("20 glob of gray ooze", w)
    assert item is not None and item.owt == 40 and item.quan == 1

    # An ordinary wizard wish needs the prompt; an explicit yes overrides it.
    w.wizkit_wishing = False
    w.wizard = True
    item, _, _ = _wish("20 glob of gray ooze", w)
    assert item is not None and item.owt == 40
    item = objnam.readobjnam(
        "20 glob of gray ooze", w, FullRng(), glob_weight_override=True
    )
    assert item is not None and item.owt == 400


def test_preparse_distinguishes_large_and_very_large_glob():
    for text, size in (
        ("large glob of gray ooze", 3),
        ("very large glob of gray ooze", 4),
    ):
        w = make_world()
        d = objnam.readobjnam_init(text, w)
        assert not objnam.readobjnam_preparse(d, w, FullRng())
        assert d.gsize == size, (text, d.gsize)


def test_top_level_label_flow_retry_and_glob_sizes():
    # postparse3's result 6 returns to postparse2; these explicit retry
    # examples resolve plate mail and yellow dragon scale mail (not a random
    # armor fallback).
    for text, otyp in (
        ("plate armor", ObjType.PLATE_MAIL),
        # C strips "armor" and the yellow dragon scale prefix, leaving
        # "scale mail"; its weighted candidate lookup selects that item.
        ("yellow dragon scale armor", ObjType.SCALE_MAIL),
    ):
        item, _, _ = _wish(text)
        assert item is not None and item.otyp == int(otyp), text

    # postparse1's glob result 1 goes directly to srch.  These also pin the
    # preparse distinction between large and very large (objnam.c 4151-4158).
    for text, weight in (
        ("large glob of gray ooze", 320),
        ("very large glob of gray ooze", 520),
    ):
        item, _, _ = _wish(text)
        assert item is not None and item.owt == weight

    # C rnd(n) is 1..n.  With probabilities 20 and 5, rnd(25) == 1 selects
    # TALLOW_CANDLE and rnd(25) == 21 selects WAX_CANDLE.
    # The parser spends one rn2(1) draw before rnd_class's rnd(25).
    item, _, rng = _wish("Candelabrum of Invocation", rng=FullRng(0, 0))
    assert item is not None and item.otyp == int(ObjType.TALLOW_CANDLE)
    assert ("rnd", 25) in rng.bounds
    item, _, rng = _wish("Candelabrum of Invocation", rng=FullRng(0, 20))
    assert item is not None and item.otyp == int(ObjType.WAX_CANDLE)
    assert ("rnd", 25) in rng.bounds


# ------------------------------------------------------------
# the readobjnam state's own invariants (the review-fix round 1)
# ------------------------------------------------------------


def test_name_fields_are_pointer_views_and_refuse_a_string_assignment():
    """C's ``actualn`` / ``dn`` / ``un`` / ``name`` are ``char *``
    pointers into the input allocation, not string copies: postparse3's
    ``d->dn != d->actualn`` / ``d->origbp != d->actualn`` comparisons
    (4785-4792) are POINTER comparisons.  The port reads the text back
    through the ref; assigning a string is refused instead of silently
    rebinding the field to the current bp (the old setter did that)."""
    import pytest

    w = make_world()
    d = objnam.readobjnam_init("healing potion", w)
    with pytest.raises(AttributeError):
        d.actualn = "anything"
    with pytest.raises(AttributeError):
        d.name = "anything"

    d.bind_name("actualn", d.bp_ref)
    assert d.actualn == "healing potion"
    # the view follows the buffer: a later NUL write shortens it, exactly
    # as C's pointer read would
    d.write_at(d.bp_ref, "\0")
    assert d.actualn == ""

    with pytest.raises(ValueError):
        d.bind_name("oclass", d.bp_ref)


def test_p_ref_is_always_in_the_input_allocation():
    """C sets d->p from the INPUT string and never from the glob buffer:
    the glob branch (4377-4402) stores the pointer and returns before
    C's ``d->p = eos(d->bp)`` (4522) can run on the switched bp."""
    w = make_world()
    d = objnam.readobjnam_init("glob of gray ooze", w)
    d.bp_is_globbuf = True  # as postparse1's glob branch leaves it
    d.p_idx = 3
    ref = d.p_ref
    assert ref is not None
    assert ref.buffer == objnam._INPUT
    assert objnam._INPUT == "input" and objnam._GLOB == "glob"


def test_stage_ladder_matches_c_switch_blocks():
    """C's three ``switch (readobjnam_postparseN(&d))`` blocks
    (4980-5001) share cases 1-5 and differ only in the fall-through of
    an unlisted code."""
    # shared cases
    for stage in ("post1", "retry", "srch"):
        assert objnam._stage_after(stage, 1) == "srch"
        assert objnam._stage_after(stage, 2) == "typfnd"
        assert objnam._stage_after(stage, 4) == "any"
        assert objnam._stage_after(stage, 5) == "wiztrap"
        assert objnam._stage_after(stage, 3) is None  # return d.otmp
    # postparse3's own case 6 is the one back-edge
    assert objnam._stage_after("srch", 6) == "retry"
    # an unlisted code hits C's ``default: case 0: break`` -- the label
    # directly below that switch
    assert objnam._stage_after("post1", 0) == "retry"
    assert objnam._stage_after("retry", 0) == "srch"
    assert objnam._stage_after("srch", 0) == "wiztrap"
    # ... and an unlisted 6 is unlisted for the two earlier switches
    assert objnam._stage_after("post1", 6) == "retry"
    assert objnam._stage_after("retry", 6) == "srch"
