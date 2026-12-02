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
