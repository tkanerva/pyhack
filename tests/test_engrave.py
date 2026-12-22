"""Tests for the minimal engraving model (core.engrave) -- the create /
look-up / delete half of the NetHack engraving system.

Ground truth: src/engrave.c -- `engr_at` (231-242), `make_engr_at`
(408-458), `del_engr_at` (461-468) and the `del_engr` it calls
(1666-1685) -- plus the `engr_type` values of include/engrave.h
(DUST 1 .. HEADSTONE 6, N_ENGRAVE 6, 26-32).

C keeps one level-wide linked list (`head_engr`, decl.h 65) of
`struct engr` nodes keyed by (engr_x, engr_y); pyhack turns that key
into the Tile itself, so an engraving is `Tile.engr` (see
core/types.py `Engraving`, which also drops the remembered/pristine
text copies and the time).  The two ported callers are the swamp
pools of `mkswamp` (src/mkroom.c 555: `del_engr_at` before the square
becomes a POOL) and the shop's "Closed for inventory" door sign
(src/shknam.c 762 in `stock_room`: `make_engr_at(..., DUST)`).

What must hold: make_engr_at writes the text + tool type on the Tile,
engr_at reads it back, del_engr_at clears it, make_engr_at replaces an
existing engraving, and out-of-bounds squares are refused (no write,
no crash).
"""

from core import engrave
from conftest import SeqRng
from core.mklev import blank_map
from core.types import Engraving

W, H = 40, 20


def test_make_engr_at_writes_text_and_type():
    m = blank_map(W, H)
    engraving = engrave.make_engr_at(m, 5, 5, "Elbereth", engrave.E_HEADSTONE)
    assert isinstance(engraving, Engraving)
    assert engraving.text == "Elbereth"
    assert engraving.type == engrave.E_HEADSTONE
    # it is on the tile (the C (engr_x, engr_y) key becomes the Tile)
    assert m.tile_at((5, 5)).engr is engraving


def test_engr_at_reads_back_and_none_elsewhere():
    """C: `engr_at` (engrave.c 231-242) walks head_engr and answers the
    node whose engr_x/engr_y match, NULL when no node does.

    Note the call passes no type: C's `ep->engr_type = (e_type > 0) ?
    e_type : rnd(N_ENGRAVE - 1)` (line 453) would roll one, and the roll
    is rnd(5), i.e. DUST..ENGR_BLOOD -- a *random* engraving is never a
    HEADSTONE.  The port's default (0, "no type") is a divergence, so the
    type is deliberately not pinned here; only the text is C truth.
    """
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "no trespassing")
    assert m.tile_at((5, 5)).engr is not None
    assert engrave.engr_at(m, 5, 5).text == "no trespassing"
    # a neighbouring square has no engraving
    assert engrave.engr_at(m, 6, 5) is None


def test_each_square_keeps_its_own_engraving():
    """The C model is a *list*, one node per (engr_x, engr_y) and many
    nodes per level; each `make_engr_at` pushes a new node onto head_engr
    (432-433).  So two squares hold two independent engravings, and
    deleting one leaves the other alone (del_engr only unlinks the node
    it is given, 1669-1683)."""
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "first", engrave.E_DUST)
    engrave.make_engr_at(m, 7, 5, "second", engrave.E_BURN)
    assert engrave.engr_at(m, 5, 5).text == "first"
    assert engrave.engr_at(m, 7, 5).text == "second"
    engrave.del_engr_at(m, 5, 5)
    assert engrave.engr_at(m, 5, 5) is None
    assert engrave.engr_at(m, 7, 5).text == "second"


def test_del_engr_at_clears_the_square():
    """C: del_engr_at (461-468) is `ep = engr_at(x, y); if (ep)
    del_engr(ep);` -- so deleting an empty square is a silent no-op
    (the if (ep) guard), and the square stays empty."""
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "Elbereth")
    assert engrave.engr_at(m, 5, 5) is not None
    engrave.del_engr_at(m, 5, 5)
    assert engrave.engr_at(m, 5, 5) is None
    # deleting an empty square is a no-op (C: the if (ep) guard)
    engrave.del_engr_at(m, 5, 5)
    assert engrave.engr_at(m, 5, 5) is None


def test_make_engr_at_replaces_the_existing_one():
    """C: make_engr_at first does `if ((ep = engr_at(x, y)) != 0)
    del_engr(ep);` (427-428) and then builds a fresh node, so a square
    can never hold two engravings and the OLD text and type are gone
    (not merged, not stacked)."""
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "old", engrave.E_DUST)
    engrave.make_engr_at(m, 5, 5, "new", engrave.E_BURN)
    assert m.tile_at((5, 5)).engr.text == "new"
    assert m.tile_at((5, 5)).engr.type == engrave.E_BURN


def test_the_engraving_types_are_this_nethacks():
    """The E_* values are engrave.h's (26-32: DUST 1, ENGRAVE 2,
    BURN 3, MARK 4, ENGR_BLOOD 5, HEADSTONE 6, N_ENGRAVE 6).  There is
    no other engraving-type set in NetHack: nothing named
    E_PLAIN / E_PEN / E_SABER exists anywhere in this tree, so a module
    carrying those would simply be wrong."""
    assert (
        engrave.E_DUST,
        engrave.E_ENGRAVE,
        engrave.E_BURN,
        engrave.E_MARK,
        engrave.E_ENGR_BLOOD,
        engrave.E_HEADSTONE,
    ) == (1, 2, 3, 4, 5, 6)
    assert engrave.N_ENGRAVE == 6


def test_out_of_bounds_is_refused():
    """A port-level guard, not a C rule: C's engr_at/make_engr_at do no
    bounds check at all (the nodes live in a heap list, not in a grid),
    they simply rely on every caller passing an isok() square.  The
    port's engraving lives in the Tile grid, so the edges have to be
    checked somewhere -- the engrave module does it, and answers
    None/"no-op" instead of blowing up on an index error.  The point of
    the test is that nothing is written and nothing crashes."""
    m = blank_map(W, H)
    assert engrave.make_engr_at(m, W, 0, "nope") is None
    assert engrave.engr_at(m, W, 0) is None
    engrave.del_engr_at(m, W, 0)  # a no-op, no crash
    assert m.tile_at((W - 1, 0)).engr is None


# ------------------------------------------------------------
# wipe_engr_at / wipeout_text (Wave 222 -- engrave.c 272-291, 121-184)
# ------------------------------------------------------------


def test_wipe_engr_at_erodes_a_dust_engraving():
    """C 279: a DUST engraving is not BURN, so the magical gate is
    bypassed (no rn2(2) draw) and the erosion runs with the full cnt:
    the SeqRng stream is exactly two draws per degraded character --
    rn2(lth) then rn2(4).  Preset 0 -> index 0, use_rubout=0 -> '?';
    the second preset pair repeats at index 0 (already '?', a
    punctuation hit -> space), and the leading-space strip then
    removes it, leaving "Elbereth"[1:] == "lbereth"."""
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "Elbereth", engrave.E_DUST)
    engrave.wipe_engr_at(m, 5, 5, 2, SeqRng(0, 0, 0, 0))
    assert m.tile_at((5, 5)).engr.text == "lbereth"


def test_wipe_engr_at_headstone_is_indelible():
    """C 277: HEADSTONE engravings are never wiped (no draw at all)."""
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "RIP", engrave.E_HEADSTONE)
    engrave.wipe_engr_at(m, 5, 5, 3, SeqRng())
    assert m.tile_at((5, 5)).engr.text == "RIP"


def test_wipe_engr_at_burn_needs_the_magical_roll():
    """C 279: a BURN engraving erodes only when ``magical && !rn2(2)``.
    A non-magical call is a no-op with no draw; a magical call spends
    one rn2(2) draw and only erodes on 0."""
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "burned", engrave.E_BURN)
    engrave.wipe_engr_at(m, 5, 5, 1, SeqRng())  # magical=False
    assert m.tile_at((5, 5)).engr.text == "burned"
    # rn2(2) == 1 -> no erosion (a dropped gate would spend the 1 at
    # the cnt-collapse draw and erode with the following 0s)
    engrave.wipe_engr_at(m, 5, 5, 1, SeqRng(1, 0, 0, 0), magical=True)
    assert m.tile_at((5, 5)).engr.text == "burned"
    # rn2(2) == 0 -> erode; then the BURN cnt-collapse draw
    # rn2(1 + 50 // 2) == rn2(26) -> 0 -> eff_cnt 1, then the
    # wipeout_text draws (index 0, use_rubout 0 -> '?') and the
    # C strips only leading SPACES (engrave.c 285-286), so '?' stays: "?urned".
    engrave.wipe_engr_at(m, 5, 5, 1, SeqRng(0, 0, 0, 0), magical=True)
    assert m.tile_at((5, 5)).engr.text == "?urned"


def test_wipe_engr_at_non_dust_collapses_the_cnt():
    """C 281: for ENGRAVE / MARK / ENGR_BLOOD the effective cnt is
    ``rn2(1 + 50 // (cnt + 1)) ? 0 : 1`` -- a cnt of 5 spends one
    rn2(11) draw; a non-zero answer means NO erosion at all."""
    m = blank_map(W, H)
    engrave.make_engr_at(m, 5, 5, "scratched", engrave.E_ENGRAVE)
    engrave.wipe_engr_at(m, 5, 5, 5, SeqRng(3))  # rn2(11) == 3 -> cnt 0
    assert m.tile_at((5, 5)).engr.text == "scratched"
    engrave.wipe_engr_at(m, 5, 5, 5, SeqRng(0, 0, 0))  # cnt 1, degrade 's' -> '?'
    assert m.tile_at((5, 5)).engr.text == "?cratched"


def test_wipeout_text_rubout_substitutes():
    """C 155-172: with use_rubout != 0 the character is replaced by a
    random character of the matching rubout's wipeto (``E`` -> one of
    ``|FL[_``; the rn2(len(wipeto)) draw picks it), and with
    use_rubout == 0 it becomes ``?``."""
    assert engrave.wipeout_text("E", 1, SeqRng(0, 1, 1)) == "F"
    assert engrave.wipeout_text("E", 1, SeqRng(0, 0)) == "?"
    # an unmatched character with use_rubout still falls to '?'
    assert engrave.wipeout_text("S", 1, SeqRng(0, 2)) == "?"
    # spaces are skipped and the pass is spent (no degradation)
    assert engrave.wipeout_text("a b", 1, SeqRng(1, 0)) == "a b"
    # unreadable punctuation becomes a space, then the trailing trim
    assert engrave.wipeout_text("ab.", 1, SeqRng(2, 0)) == "ab"


def test_wipe_engr_at_out_of_bounds_is_a_noop():
    m = blank_map(W, H)
    engrave.wipe_engr_at(m, W, 0, 3, SeqRng())
    assert m.tile_at((W - 1, 0)).engr is None
