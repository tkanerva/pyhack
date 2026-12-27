"""Tests for the discoveries listing (PLAN-ITEMS phase I; core.o_init).

Ground truth is src/o_init.c: dodiscovered() 763-873 (the ``\\``
listing -- the header, the relic pseudo-class 798-812, the class walk
816-855 over flags.inv_order + VENOM_CLASS, the sort orders 782-785
and 830-852, the "You haven't discovered anything yet..." arm 857),
doclassdisco()'s default arm 1079-1121 (the per-class listing under
"Discovered <class> in <order>", the empty arm 1105-1106), the sort
helpers discovered_cmp 552-564 / disco_output_sorted 740-760, the
relic formatter disco_fmt_uniq 724-737, the class-name helper
oclass_to_name 876-885 and get_sortdisco 1209-1220.  The uniq_objs
table is o_init.c 543-549.

The sortloot ('s') order is a NAMED SKIP (o_init.c 566-591, the
`sortloot` ledger token): sortloot_descr needs loot_classify, which
the port does not have, so the 's' order renders in discovery order
-- the pins assert that fallback, not a loot order.
"""

from conftest import make_world
from core.objects import ObjClass, ObjType, O
from core.o_init import (
    DISCO_ORDERS_DESCR,
    UNIQ_OBJS,
    ObjTables,
    discoveries_lines,
    disco_fmt_uniq,
    disco_sort,
    discover_object,
    get_sortdisco,
    oclass_to_name,
)
from core.rnd import Rng


def _world(**kw):
    w = make_world(**kw)
    return w


def _state(w):
    return w.obj_tables


def test_disco_sort_repairs_unset_and_invalid():
    """C: dodiscovered 775-776 -- an unset or invalid flags.discosort
    reads as 'o' (the port does not write the repair back)."""
    assert disco_sort("o") == "o"
    assert disco_sort("s") == "s"
    assert disco_sort("c") == "c"
    assert disco_sort("a") == "a"
    assert disco_sort("") == "o"
    assert disco_sort("z") == "o"


def test_get_sortdisco_letter_and_description():
    """C: get_sortdisco (o_init.c 1209-1220) -- the letter (cnf) or
    the full description; an invalid sort repairs to 'o'."""
    state = ObjTables(Rng(b"sortdisco"))
    assert get_sortdisco(state) == "o"
    assert get_sortdisco(state, cnf=False) == DISCO_ORDERS_DESCR[0]
    state.discosort = "a"
    assert get_sortdisco(state) == "a"
    assert get_sortdisco(state, cnf=False) == DISCO_ORDERS_DESCR[3]
    state.discosort = "q"
    assert get_sortdisco(state) == "o"


def test_oclass_to_name_is_the_lowered_class_name():
    """C: oclass_to_name (o_init.c 876-885) -- let_to_name, lowcased."""
    assert oclass_to_name(int(ObjClass.WEAPON)) == "weapons"
    assert oclass_to_name(int(ObjClass.SPBOOK)) == "spellbooks"
    assert oclass_to_name(int(ObjClass.VENOM)) == "venoms"


def test_the_empty_listing_is_c_s_line():
    """C: dodiscovered 856-857 -- nothing discovered at all."""
    w = _world()
    lines = discoveries_lines(w)
    assert lines == ["You haven't discovered anything yet..."]


def test_the_header_names_the_sort_order():
    """C: dodiscovered 788 -- "Discoveries, <descr>" with the current
    order's description."""
    w = _world()
    discover_object(_state(w), O.RIN_PROTECTION, True, True)
    lines = discoveries_lines(w)
    assert lines[0] == "Discoveries, " + DISCO_ORDERS_DESCR[0]
    assert lines[1] == ""
    _state(w).discosort = "a"
    lines = discoveries_lines(w)
    assert lines[0] == "Discoveries, " + DISCO_ORDERS_DESCR[3]


def test_the_full_listing_groups_by_class_with_a_header():
    """C: dodiscovered 816-855 -- the class walk in inv_order, each
    class under its let_to_name header, `* ` for known and `  ` for
    encountered-only types."""
    w = _world()
    state = _state(w)
    discover_object(state, O.RIN_PROTECTION, True, True)  # ring, known
    discover_object(state, O.POT_WATER, False, True)  # potion, encountered
    lines = discoveries_lines(w)
    # potions before rings in INV_ORDER (coins, amulet, weapon,
    # armor, food, scroll, spellbook, potion, ring, ...)
    assert "Rings" in lines and "Potions" in lines
    assert lines.index("Potions") < lines.index("Rings")
    assert "  protection" in lines
    assert "  " + (state.descr[O.POT_WATER.value] or "?") in lines


def test_the_alphabetical_orders_sort_and_drop_headers():
    """C: dodiscovered 782-785 / 830-852 -- 'c' alphabetizes within
    each class (headers stay), 'a' across all classes (one list, no
    per-class headers unless relics / artifacts showed)."""
    w = _world()
    state = _state(w)
    # discovery order is NON-alphabetical (warning, protection) so a
    # neutered sort cannot pass by luck (the masked-mutation rule)
    discover_object(state, O.RIN_WARNING, True, True)
    discover_object(state, O.RIN_PROTECTION, True, True)
    discover_object(state, O.POT_HEALING, True, True)
    state.discosort = "c"
    lines = discoveries_lines(w)
    assert lines.index("Potions") < lines.index("Rings")
    rings = [ln for ln in lines if ln.startswith(("* ", "  "))]
    # 'c' sorts WITHIN each class (C 831-835's per-class flush):
    # potions (healing) first by class order, the two rings
    # alphabetized inside theirs -- the mutation tripwire: a discovery-
    # order ('c' unsorted) listing keeps warning before protection
    assert rings == ["  healing", "  protection", "  warning"]
    state.discosort = "a"
    lines = discoveries_lines(w)
    assert "Rings" not in lines and "Potions" not in lines
    body = [ln for ln in lines[2:] if ln.startswith(("* ", "  "))]
    names = [ln[2:] for ln in body]
    assert names == ["healing", "protection", "warning"]


def test_the_sort_is_stable_and_ignores_the_prefix():
    """C: discovered_cmp (o_init.c 552-564) compares s + 2 -- the
    `* ` / `  ` prefix does not sort; equal keys keep discovery
    order (stable qsort substitute)."""
    w = _world()
    state = _state(w)
    # two encountered-only potions: same prefix, names sort
    discover_object(state, O.POT_WATER, False, True)
    discover_object(state, O.POT_BOOZE, False, True)
    state.discosort = "a"
    lines = discoveries_lines(w)
    body = [ln for ln in lines if ln.startswith("  ")]
    assert body[0].strip() == state.descr[O.POT_WATER.value]
    assert body[1].strip() == state.descr[O.POT_BOOZE.value]


def test_the_a_order_gains_the_discovered_items_header_with_relics():
    """C: dodiscovered 859-866 -- in the 'a' order the cross-class list
    normally has NO header, but when relics showed (uniq_ct) C prints
    "Discovered items" before the sorted lines.  (The port has no
    artifact.c half, so the pin drives uniq_ct only -- C's arti_ct is
    the documented wait-for-artifact.c divergence.)  The relic is the
    Amulet (its own class, so the class walk lists it exactly once);
    its name sorts after the potion's, so the sorted body must follow
    the header, not the relic section."""
    w = _world()
    state = _state(w)
    discover_object(state, O.AMULET_OF_YENDOR, True, True)  # relic, known
    discover_object(state, O.POT_WATER, False, True)  # potion, encountered
    state.discosort = "a"
    lines = discoveries_lines(w)
    assert "Unique items or Relics" in lines
    assert "Discovered items" in lines
    # the sorted block is what FOLLOWS the "Discovered items" header
    # (the relic section above repeats the Amulet -- C's own FIXME
    # 793-796: relics also show within their regular class)
    head = lines.index("Discovered items")
    tail_start = head + 1
    tail_lines = lines[tail_start:]
    body = [ln for ln in tail_lines if ln.startswith(("* ", "  "))]
    amulet_lines = [ln for ln in body if ln.strip() == "Amulet of Yendor"]
    assert len(amulet_lines) == 1, "the sorted block lists the relic once"
    # 'a' sorts ignoring the prefix (C 558): "Amulet of Yendor" <
    # the potion's lowercase descr, so the amulet leads
    assert body[0].strip() == "Amulet of Yendor"
    assert body[1].strip() == state.descr[O.POT_WATER.value]


def test_the_relic_section_lists_known_relics():
    """C: dodiscovered 798-812 -- the uniq_objs pseudo-class: the
    "Unique items or Relics" header, then one line per discovered
    relic (name known OR encountered-and-not-the-Amulet)."""
    w = _world()
    state = _state(w)
    assert discoveries_lines(w) == ["You haven't discovered anything yet..."]
    discover_object(state, O.BELL_OF_OPENING, True, True)
    lines = discoveries_lines(w)
    assert "Unique items or Relics" in lines
    assert "  Bell of Opening" in lines
    # the Amulet of Yendor: encountered-only does NOT count as a
    # RELIC (C's `uidx != AMULET_OF_YENDOR` disjunct, 804) -- but it
    # still lists in the Amulets class section (C 826-828's class
    # walk has no amulet exception)
    w2 = _world()
    st2 = _state(w2)
    discover_object(st2, O.AMULET_OF_YENDOR, False, True)
    lines2 = discoveries_lines(w2)
    assert "Unique items or Relics" not in lines2
    assert any("Amulet of Yendor" in ln for ln in lines2)
    # ... and a KNOWN amulet does count as a relic
    st2.name_known.add(O.AMULET_OF_YENDOR.value)
    lines3 = discoveries_lines(w2)
    assert "Unique items or Relics" in lines3
    assert any("Amulet of Yendor" in ln for ln in lines3)


def test_disco_fmt_uniq_spellbook_tail():
    """C: disco_fmt_uniq (o_init.c 724-737) -- an encountered but
    unknown Book of the Dead shows as "papyrus spellbook" (the
    uniques section's wording), not "spellbook (papyrus)"."""
    state = ObjTables(Rng(b"uniq"))
    uidx = O.SPE_BOOK_OF_THE_DEAD.value
    assert disco_fmt_uniq(state, uidx) == "  papyrus spellbook"
    discover_object(state, uidx, True, True)
    assert disco_fmt_uniq(state, uidx) == "  Book of the Dead"


def test_the_uniq_objs_table_is_c_s():
    """C: uniq_objs (o_init.c 543-549) -- the Amulet first, then the
    three major-oracular items in C's order."""
    assert UNIQ_OBJS == (
        ObjType.AMULET_OF_YENDOR,
        ObjType.BELL_OF_OPENING,
        ObjType.SPE_BOOK_OF_THE_DEAD,
        ObjType.CANDELABRUM_OF_INVOCATION,
    )


def test_the_class_listing_arms():
    """C: doclassdisco's default arm (1079-1121) -- the per-class
    listing under "Discovered <class> in <order>", and the empty
    arm's "You haven't discovered any <class> yet." line."""
    w = _world()
    state = _state(w)
    discover_object(state, O.RIN_PROTECTION, True, True)
    lines = discoveries_lines(w, lets="=")  # the ring glyph
    assert lines[0] == "Discovered Rings in order of discovery"
    assert "  protection" in lines
    # the empty class
    lines = discoveries_lines(w, lets="(")  # the tool glyph
    assert lines[0] == "Discovered Tools in order of discovery"
    assert lines[1] == "You haven't discovered any tools yet."
    # the alphabetized header wording (C: 1084-1087)
    state.discosort = "a"
    lines = discoveries_lines(w, lets="=")
    assert lines[0] == "Discovered Rings in alphabetical order"


def test_the_relic_class_listing():
    """C: doclassdisco's 'u' arm (1047-1063) -- the relics under
    their own header, with the empty arm's line."""
    w = _world()
    state = _state(w)
    lines = discoveries_lines(w, lets="u")
    assert lines == [
        "Unique items or Relics",
        "You haven't discovered any unique items or relics yet.",
    ]
    discover_object(state, O.CANDELABRUM_OF_INVOCATION, True, True)
    lines = discoveries_lines(w, lets="r")  # C's unseen synonym
    assert lines[0] == "Unique items or Relics"
    assert "  Candelabrum of Invocation" in lines


def test_the_lootsort_order_falls_back_to_discovery_order():
    """The NAMED SKIP (o_init.c 566-591, `sortloot`): the port has
    no loot_classify, so the 's' order renders in discovery order
    with the discovery-order header."""
    w = _world()
    state = _state(w)
    discover_object(state, O.RIN_WARNING, True, True)
    discover_object(state, O.RIN_PROTECTION, True, True)
    state.discosort = "s"
    lines = discoveries_lines(w)
    assert lines[0] == "Discoveries, " + DISCO_ORDERS_DESCR[1]
    rings = [ln for ln in lines if ln.startswith(("* ", "  "))]
    # discovery order: warning first, protection second
    assert rings == ["  warning", "  protection"]


def test_the_unnamed_class_glyph_is_refused():
    """C: doclassdisco 1082-1083's impossible() -- the port fails
    loudly on a non-class glyph (the data-error guard shape)."""
    import pytest

    w = _world()
    with pytest.raises(ValueError):
        discoveries_lines(w, lets="Z")
