"""PLAN-ITEMS H3b-2c: readobjnam postparse2/3 (objnam.c 4699-4933)."""

from __future__ import annotations

from conftest import make_world
from core import objnam
from core.objects import FIRST_GLASS_GEM, ObjClass, ObjType


class ProbeRng:
    """The C roll adapter needed by rnd_class and the parser."""

    def __init__(self, *values):
        self.values = list(values)
        self.bounds = []

    def rn2(self, x):
        self.bounds.append(("rn2", x))
        value = self.values.pop(0) if self.values else 0
        return value % x

    def rnd(self, x):
        self.bounds.append(("rnd", x))
        value = self.values.pop(0) if self.values else 0
        return value % x + 1


def _through_postparse1(text, world=None, rng=None):
    w = world if world is not None else make_world()
    rng = rng if rng is not None else ProbeRng()
    d = objnam.readobjnam_init(text, w)
    d.fruitbuf = text  # C's top-level readobjnam copy after mungspaces
    objnam.readobjnam_preparse(d, w, rng)
    if not d.cnt:
        d.cnt = 1
    objnam.readobjnam_parse_charges(d)
    first = objnam.readobjnam_postparse1(d, w, rng)
    return d, first, w, rng


def _parse(text, world=None, rng=None):
    d, first, w, rng = _through_postparse1(text, world, rng)
    assert first == 0, (text, first, d.remaining)
    second = objnam.readobjnam_postparse2(d, w, rng)
    result = second
    if second == 6:
        # C's retry label returns to postparse2, then srch/postparse3.
        second = objnam.readobjnam_postparse2(d, w, rng)
        result = second
    if second in (0, 1):
        result = objnam.readobjnam_postparse3(d, w, rng)
    return d, result, w, rng


def test_postparse2_range_uses_rnd_class_and_exact_glass_bound():
    rng = ProbeRng(0)
    d, result, w, rng = _parse("gray stone", rng=rng)
    assert result == 2
    assert d.typ == int(ObjType.LUCKSTONE)
    lo = int(ObjType.LUCKSTONE)
    hi = int(ObjType.FLINT)
    probability_end = hi + 1
    assert rng.bounds[0] == ("rnd", sum(w.obj_tables.prob[lo:probability_end]))

    rng = ProbeRng(8)
    d, result, _, rng = _parse("glass", rng=rng)
    assert result == 2
    assert d.typ == FIRST_GLASS_GEM + 8
    assert rng.bounds == [("rn2", 9)]


def test_stone_gem_truncation_and_broken_glass_return_codes():
    d, result, _, _ = _parse("red stone")
    assert result == 2
    assert d.oclass == int(ObjClass.GEM)
    assert d.remaining == "red"
    assert d.actualn == d.dn == "red"
    assert objnam._refs_equal(d.actualn_ref, d.dn_ref)

    d, first, w, rng = _through_postparse1("red gem")
    assert first == 1
    result = objnam.readobjnam_postparse3(d, w, rng)
    assert result == 2
    assert d.oclass == int(ObjClass.GEM)
    assert d.remaining == "red"

    d, result, _, _ = _parse("broken glass")
    assert result == 3
    assert d.otmp is None


def test_glass_canonicalization_handles_c_prefixes_and_look_glass_exception():
    for text in (
        "worthless piece of red glass",
        "red glass",
        "colored red glass",
        "coloured red glass",
    ):
        d, result, _, _ = _parse(text)
        assert result == 2
        assert d.remaining == "worthless piece of red glass"
        assert d.typ == int(ObjType.WORTHLESS_RED_GLASS)

    d, result, _, _ = _parse("looking glass")
    assert result == 2
    assert d.remaining == "looking glass"
    assert d.actualn == d.dn == "looking glass"


def test_real_gem_tin_japanese_and_spinach_recognition_order():
    for text, otyp in (
        ("jade", ObjType.JADE),
        ("tin", ObjType.TIN),
        ("spinach", ObjType.TIN),
        ("wakizashi", ObjType.SHORT_SWORD),
        ("ninja-to", ObjType.BROADSWORD),
        ("sake", ObjType.POT_BOOZE),
    ):
        d, result, _, _ = _parse(text)
        assert result == 2, (text, result, d.remaining, d.typ)
        assert d.typ == int(otyp), (text, d.typ, int(otyp))

    d, result, _, _ = _parse("tin of spinach")
    # postparse1 strips " of spinach" and leaves "tin"; postparse3 then sees spinach.
    assert result == 2
    assert d.contents == objnam.TIN_SPINACH
    assert d.typ == int(ObjType.TIN)


def test_armor_mail_retry_appends_text_and_preserves_pointer_identity():
    d, first, w, rng = _through_postparse1("silver armour")
    assert first == 1
    result = objnam.readobjnam_postparse3(d, w, rng)
    assert result == 6
    assert d.remaining == "silver mail"
    assert d.actualn == "silver mail"
    assert d.dn == "silver mail"
    assert objnam._refs_equal(d.actualn_ref, d.dn_ref)

    second = objnam.readobjnam_postparse2(d, w, rng)
    assert second == 0
    result = objnam.readobjnam_postparse3(d, w, rng)
    assert result in (0, 2)


def test_default_fruit_is_last_and_preserves_case_counts_and_flags():
    w = make_world()
    assert [(f.fname, f.fid) for f in w.fruits] == [("slime mold", 1)]
    assert w.obj_tables.names[int(ObjType.SLIME_MOLD)] == "fruit"

    for text, count, flags in (
        ("slime molds", 2, (0, 0, 0, 0)),
        ("2 slime molds", 2, (0, 0, 0, 0)),
        ("3 partly eaten slime molds", 3, (0, 0, 0, 1)),
        ("blessed 4 uncursed partially eaten slime molds", 4, (1, 0, 1, 1)),
    ):
        d, result, _, _ = _parse(text, w)
        assert result == 2, (text, result, d.remaining, d.typ)
        assert d.typ == int(ObjType.SLIME_MOLD)
        assert d.cnt == count, (text, d.cnt)
        assert (d.blessed, d.iscursed, d.uncursed, d.halfeaten) == flags
        assert d.ftype == 1

    d, first, w, rng = _through_postparse1("slime mold", w)
    assert first == 0
    assert objnam.readobjnam_postparse2(d, w, rng) == 0
    # Top-level readobjnam supplies cnt = 1 before postparse1/3.
    d.cnt = 1
    assert objnam.readobjnam_postparse3(d, w, rng) == 2
    assert d.typ == int(ObjType.SLIME_MOLD)
    assert d.cnt == 0 and d.ftype == 1  # exact fruit: C assigns cntf (zero)

    # C's fruit comparisons are case-sensitive, unlike object-name matching.
    d, result, _, _ = _parse("Slime mold", w)
    assert result == 0
    assert d.typ == 0


def test_postparse3_uses_distinct_dn_but_not_equal_actualn_pointer():
    d, first, w, rng = _through_postparse1("healing potion")
    assert first == 1
    assert d.actualn == d.dn == "healing"
    assert objnam._refs_equal(d.actualn_ref, d.dn_ref)
    result = objnam.readobjnam_postparse3(d, w, rng)
    assert result == 2
    assert d.typ == int(ObjType.POT_HEALING)

    d, first, w, rng = _through_postparse1("healing potion labeled whisky")
    assert first == 1
    # C's class-word branch assigns actualn = dn = bp, overwriting the earlier
    # label pointer when it reaches this path.
    assert d.dn == "healing"
    assert objnam._refs_equal(d.actualn_ref, d.dn_ref)
    result = objnam.readobjnam_postparse3(d, w, rng)
    assert result in (0, 2)


def test_postparse3_real_gem_names_come_from_live_obj_descr():
    w = make_world()
    otyp = int(ObjType.LUCKSTONE)
    assert objnam.OBJECTS[otyp].name == "luckstone"
    w.obj_tables.names[otyp] = "custom gem"

    d = objnam.readobjnam_init("luckstone", w)
    d.bind_name("actualn", d.bp_ref)
    d.bind_name("dn", d.bp_ref)
    assert objnam.readobjnam_postparse3(d, w, ProbeRng()) == 0
    assert d.typ == 0

    d = objnam.readobjnam_init("custom gem", w)
    d.bind_name("actualn", d.bp_ref)
    d.bind_name("dn", d.bp_ref)
    assert objnam.readobjnam_postparse3(d, w, ProbeRng()) == 2
    assert d.typ == otyp


def test_postparse3_alternate_spelling_requires_matching_class():
    d, first, w, rng = _through_postparse1("silver armour")
    assert first == 1
    result = objnam.readobjnam_postparse3(d, w, rng)
    assert result == 6  # mail retry precedes the alternate-spelling tail

    # postparse1 already lands pickax; pin the class guard through a direct
    # state.  actualn/dn are bound at bp (C's class-word branch does the same,
    # 4753) -- they are NOT a stored copy: binding a string is refused.
    d = objnam.readobjnam_init("pickax", w)
    d.oclass = int(ObjClass.TOOL)
    d.bind_name("actualn", d.bp_ref)
    d.bind_name("dn", d.bp_ref)
    # The namedesc ladder cannot match "pickax" at all, so the answer has to
    # come from the alternate-spelling tail the class guard gates.
    assert objnam.rnd_otyp_by_namedesc(w, "pickax", d.oclass, 1, rng) == int(
        ObjType.STRANGE_OBJECT
    )
    result = objnam.readobjnam_postparse3(d, w, rng)
    assert result == 2
    assert d.typ == int(ObjType.PICK_AXE)
