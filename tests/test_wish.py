"""PLAN-ITEMS phase H3a: the pure wish helpers (zap.c 6178-6323)."""

from __future__ import annotations

from conftest import make_world
from core import options, wish


def test_history_add_is_wizard_gated_and_world_local():
    w = make_world()
    other = make_world()
    wish.wish_history_add(w, "potion of healing")
    assert wish.wish_history_entries(w) == []
    assert wish.wish_history_entries(other) == []
    assert w.wish_history_idx == 0

    w.wizard = True
    wish.wish_history_add(w, "potion of healing")
    assert wish.wish_history_entries(w) == ["potion of healing"]
    assert w.wish_history[0] == "potion of healing"
    assert w.wish_history_idx == 1
    assert other.wish_history[0] is None


def test_history_add_uses_c_prefix_comparison_not_exact_equality():
    w = make_world()
    w.wizard = True
    wish.wish_history_add(w, "potion of healing")
    # C strncmpi(existing, new, strlen(existing)): an existing prefix
    # suppresses a longer, differently-cased new wish.
    wish.wish_history_add(w, "POTION OF HEALING +1")
    assert wish.wish_history_entries(w) == ["potion of healing"]
    # The reverse direction is not a duplicate: the existing entry is longer.
    wish.wish_history_add(w, "potion")
    assert wish.wish_history_entries(w) == ["potion", "potion of healing"]


def test_history_ring_wraps_and_menu_is_newest_first():
    w = make_world()
    w.wizard = True
    for i in range(wish.MAX_WISH_HISTORY + 1):
        wish.wish_history_add(w, "wish %02d" % i)
    assert w.wish_history_idx == 1
    assert w.wish_history[0] == "wish 20"
    assert wish.wish_history_entries(w) == ["wish %02d" % i for i in range(20, 0, -1)]
    # C's menu a_int values run from 20 (newest) to 1 (oldest).
    assert wish.wish_history_menu(w, 20) == "wish 20"
    assert wish.wish_history_menu(w, 1) == "wish 01"
    assert wish.wish_history_menu(w, None) is None


def test_history_flush_clears_every_slot_even_outside_wizard_mode():
    w = make_world()
    w.wizard = True
    wish.wish_history_add(w, "elven mithril-coat")
    w.wizard = False
    wish.wish_history_flush(w)
    assert w.wish_history == [None] * wish.MAX_WISH_HISTORY
    assert w.wish_history_idx == 0
    assert wish.wish_history_entries(w) == []


def test_wishcmdassist_exact_retry_text_and_wishless_line():
    w = make_world()
    lines = wish.wishcmdassist(w, 1)
    assert lines[0] == "Wish details:"
    assert lines[-6:] == [
        "Doing so will preserve 'wishless' conduct.",
        "",
        "If you specify an unrecognized object name one more time,",
        "a randomly chosen item will be granted.",
        "",
        "(Suppress this assistance with !cmdassist in your config file.)",
    ]


def test_wishcmdassist_cardinal_boundaries_and_conduct():
    w = make_world()
    assert (
        "If you specify an unrecognized object name five times,"
        in wish.wishcmdassist(w, 5)
    )
    assert (
        "If you specify an unrecognized object name too many times,"
        in wish.wishcmdassist(w, 6)
    )
    from core.types import you

    you(w.hero).uconduct.wishes = 1
    assert "preserve 'wishless'" not in "\n".join(wish.wishcmdassist(w, 1))


def test_wishcmdassist_honours_cmdassist_option():
    w = make_world()
    options.set_option(w, "cmdassist", False)
    lines = wish.wishcmdassist(w, 1)
    assert not any("Suppress this assistance" in line for line in lines)
    options.set_option(w, "cmdassist", True)
    assert any("Suppress this assistance" in line for line in wish.wishcmdassist(w, 1))
