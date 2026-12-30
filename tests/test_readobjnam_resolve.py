"""PLAN-ITEMS H3b-2a: readobjnam object-name resolution.

C ground truth: objnam.c 3271-3367 and 3369-3563.  These tests pin only
wishymatch, the C spelling tables, and rnd_otyp_by_namedesc; postparse and
item creation remain separate named skips.
"""

from __future__ import annotations

from conftest import SeqRng, make_world
from core import objnam
from core.objects import OBJECTS, ObjClass, ObjType


def test_wishymatch_matches_fuzzy_spelling_and_of_inversion():
    assert objnam.wishymatch("PICK axe", "pick-axe", True)
    assert objnam.wishymatch("speed boots", "boots of speed", True)
    assert objnam.wishymatch("boots of speed", "speed boots", True)
    assert not objnam.wishymatch("speed boots", "boots of speed", False)
    assert not objnam.wishymatch("potion of healing", "potion of cure", True)


def test_wishymatch_ports_the_ordered_special_cases():
    assert objnam.wishymatch("dwarven mattock", "dwarvish mattock", True)
    assert objnam.wishymatch("elvish cloak", "elven cloak", True)
    assert objnam.wishymatch("elfin cloak", "elven cloak", True)
    assert objnam.wishymatch("helmet of telepathy", "helm of telepathy", True)
    assert objnam.wishymatch("gloves of power", "gauntlets of power", True)
    assert objnam.wishymatch("monster detection", "detect monsters", True)
    assert objnam.wishymatch("detect monsters", "monster detection", True)
    assert objnam.wishymatch("potion of gain abilities", "potion of gain ability", True)
    # C's aluminum special case expects the wand suffix to have been stripped.
    assert objnam.wishymatch("aluminium", "aluminum", True)
    # strsubst is case-sensitive; this guard avoids C's pathological recursion.
    assert not objnam.wishymatch("HELMET of telepathy", "helm of telepathy", True)


def test_c_spelling_tables_cover_every_declared_row():
    assert len(objnam.O_RANGES) == 19
    assert len(objnam.ALT_SPELLINGS) == 51
    assert objnam.O_RANGES[-2:] == (
        ("gray stone", int(ObjClass.GEM), int(ObjType.LUCKSTONE), int(ObjType.FLINT)),
        ("grey stone", int(ObjClass.GEM), int(ObjType.LUCKSTONE), int(ObjType.FLINT)),
    )
    assert ("pickax", int(ObjType.PICK_AXE)) in objnam.ALT_SPELLINGS
    assert ("flintstone", int(ObjType.FLINT)) in objnam.ALT_SPELLINGS
    assert all(OBJECTS[otyp].name for _, otyp in objnam.ALT_SPELLINGS)


def test_namedesc_returns_strange_without_candidates_or_draw():
    world = make_world()
    rng = SeqRng(0)
    for name in (None, "", "zzz no such object"):
        assert objnam.rnd_otyp_by_namedesc(world, name, 0, 1, rng) == int(
            ObjType.STRANGE_OBJECT
        )
    assert rng._values == [0]


def test_namedesc_matches_real_name_in_the_requested_class():
    world = make_world()
    otyp = int(ObjType.POT_HEALING)
    world.obj_tables.descr[otyp] = "green potion"
    result = objnam.rnd_otyp_by_namedesc(
        world, "healing", int(ObjClass.POTION), 1, SeqRng(0)
    )
    assert result == otyp


def test_namedesc_uses_live_descriptions_and_partial_of_names():
    world = make_world()
    otyp = int(ObjType.POT_HEALING)
    for i in range(len(OBJECTS)):
        world.obj_tables.descr[i] = None
    world.obj_tables.descr[otyp] = "red"
    result = objnam.rnd_otyp_by_namedesc(
        world, "red", int(ObjClass.POTION), 1, SeqRng(0)
    )
    assert result == otyp

    # "tricks" matches the tail of "bag of tricks" but not bell of opening.
    world = make_world()
    result = objnam.rnd_otyp_by_namedesc(
        world, "tricks", int(ObjClass.TOOL), 1, SeqRng(0)
    )
    assert result == int(ObjType.BAG_OF_TRICKS)


def test_namedesc_uses_player_assigned_names():
    world = make_world()
    otyp = int(ObjType.POT_HEALING)
    world.obj_tables.uname[otyp] = "whisky"
    result = objnam.rnd_otyp_by_namedesc(
        world, "whisky", int(ObjClass.POTION), 1, SeqRng(0)
    )
    assert result == otyp


def test_namedesc_zero_probability_candidates_need_xtra_probability():
    world = make_world()
    otyp = int(ObjType.POT_HEALING)
    world.obj_tables.prob[otyp] = 0
    assert objnam.rnd_otyp_by_namedesc(
        world, "healing", int(ObjClass.POTION), 0, SeqRng(0)
    ) == int(ObjType.STRANGE_OBJECT)
    result = objnam.rnd_otyp_by_namedesc(
        world, "healing", int(ObjClass.POTION), 1, SeqRng(0)
    )
    assert result == otyp


def test_namedesc_weighted_draw_and_candidate_order():
    world = make_world()
    first = int(ObjType.POT_HEALING)
    second = int(ObjType.POT_EXTRA_HEALING)
    # Make exactly these two rows candidates: the first by real name, the
    # second through its live description.  All other descriptions are empty.
    for i in range(len(OBJECTS)):
        world.obj_tables.descr[i] = None
        world.obj_tables.prob[i] = 0
    world.obj_tables.descr[second] = "healing"
    world.obj_tables.prob[first] = 2
    world.obj_tables.prob[second] = 3
    bounds = []

    class TracingRng:
        def __init__(self, value):
            self.value = value

        def rn2(self, x):
            bounds.append(x)
            return self.value

    # A negative remainder selects the first candidate; a nonnegative
    # remainder after the penultimate candidate selects the last one.
    for draw, want in ((1, first), (4, second)):
        result = objnam.rnd_otyp_by_namedesc(
            world, "healing", int(ObjClass.POTION), 0, TracingRng(draw)
        )
        assert result == want
    assert bounds == [5, 5]
