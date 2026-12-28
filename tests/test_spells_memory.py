"""Tests for the spell MEMORY half of core.spells (PLAN-ITEMS phase C).

C ground truth: src/spell.c's svs.spl_book[] machinery -- the know-state
(SpeKnow), the memory slot queries (spell_idx / known_spell / num_spells),
the creation-time learners (initialspell / force_learn_spell), the
amnesia loss (losespells, 1762-1827), the retention decay (age_spells,
668-682 / spellretention, 2294-2336) and the pure menu formatters
(SortMode / spell_cmp / sortspells / spelltypemnemonic / spell_menu_rows,
1841-2168).

The book half (study_book / learn / cursed_book / deadbook) lives in
core.scrolls and is pinned in tests/test_study_book.py; the cast half
(cast_spell) is pinned in tests/test_spells.py.  This file pins the
MEMORY state and the pure formatters -- the half a test can drive
without a book in hand.

Draw budgets (the C order, kept):

- ``lose spells``: ``rn2(n + 1)`` for nzap (+1 more while confused),
  ``rn2(7)`` when nzap > 1 (then ``randint(1, nzap)`` if it came up 0),
  and per forgotten spell ``rn2(len - idx)`` plus the wisdom abuse
  ``rn2(2)``;
- everything else here is draw-free (the formatters, the queries, the
  decay) or draws only through ``force_learn_spell``'s nothing.
"""

from core.objects import ObjType
from core.spells import (
    KEEN,
    SPELL_OTYP,
    SortMode,
    SpeKnow,
    age_spells,
    force_learn_spell,
    initialspell,
    known_spell,
    losespells,
    num_spells,
    spell_idx,
    spell_menu_rows,
    spellretention,
    sortspells,
    spelltypemnemonic,
)
from core.objects import Skill
from core.types import SpellMem, SpellType, you
from conftest import SeqRng, make_world

MM_OTYP = int(ObjType.SPE_MAGIC_MISSILE)
FOOD_OTYP = int(ObjType.SPE_FINGER_OF_DEATH)
HEAL_OTYP = int(ObjType.SPE_HEALING)


def _mem(w, otyp=MM_OTYP, known=KEEN):
    """Fill slot 0 with a memorised spell of ``otyp`` at ``known``."""
    you(w.hero).spells[0] = SpellMem(
        sp_id=SpellType.MAGIC_MISSILE, sp_lev=2, sp_otyp=otyp, known=known
    )


# ------------------------------------------------------------
# the know-state (SpeKnow / known_spell / spell_idx / num_spells)
# ------------------------------------------------------------


def test_speknow_values_are_the_c_enum():
    """C: the spellknowledge enum (spell.h 24-29), values kept exactly."""
    assert int(SpeKnow.Forgotten) == -1
    assert int(SpeKnow.Unknown) == 0
    assert int(SpeKnow.Fresh) == 1
    assert int(SpeKnow.GoingStale) == 2


def test_spell_otyp_maps_the_cast_axis_and_drops_lightning():
    """C: svs.spl_book[i].sp_id IS the spellbook otyp.  The port keeps
    the SpellType cast axis in sp_id and the book otyp here; LIGHTNING
    has no 5.0 spellbook row (the 3.x cast axis only), so it is
    deliberately ABSENT -- a lightning spell can never be memorised."""
    assert SpellType.LIGHTNING not in SPELL_OTYP
    assert SPELL_OTYP[SpellType.MAGIC_MISSILE] == MM_OTYP
    assert SPELL_OTYP[SpellType.DEATH] == FOOD_OTYP
    assert SPELL_OTYP[SpellType.HEALING] == HEAL_OTYP
    # eleven book-carrying spells (PLAN-ITEMS phase D added PROTECTION
    # and CHAIN_LIGHTNING, the two 5.0 spells), no blank paper / novel
    # / Book of the Dead
    assert len(SPELL_OTYP) == 11


def test_spell_idx_finds_the_slot_or_answers_minus_one():
    """C: spell_idx (2378-2387) -- the memory slot of an otyp, or -1
    (UNKNOWN_SPELL) when it is not memorised."""
    w = make_world()
    assert spell_idx(w, MM_OTYP) == -1
    _mem(w)
    assert spell_idx(w, MM_OTYP) == 0
    assert spell_idx(w, FOOD_OTYP) == -1


def test_known_spell_reads_the_retention_ladder():
    """C: known_spell (2362-2375) -- Fresh above KEEN / 10, GoingStale
    above 0, Forgotten at 0, Unknown when not memorised."""
    w = make_world()
    assert known_spell(w, MM_OTYP) == SpeKnow.Unknown
    _mem(w, known=KEEN)
    assert known_spell(w, MM_OTYP) == SpeKnow.Fresh
    _mem(w, known=KEEN // 10 + 1)
    assert known_spell(w, MM_OTYP) == SpeKnow.Fresh
    _mem(w, known=KEEN // 10)
    assert known_spell(w, MM_OTYP) == SpeKnow.GoingStale
    _mem(w, known=1)
    assert known_spell(w, MM_OTYP) == SpeKnow.GoingStale
    _mem(w, known=0)
    assert known_spell(w, MM_OTYP) == SpeKnow.Forgotten


def test_num_spells_counts_the_live_slots():
    """C: num_spells (2416-2425) -- the count of live memory slots."""
    w = make_world()
    assert num_spells(w) == 0
    _mem(w)
    assert num_spells(w) == 1
    you(w.hero).spells[1] = SpellMem(
        sp_id=SpellType.HEALING, sp_lev=1, sp_otyp=HEAL_OTYP, known=KEEN
    )
    assert num_spells(w) == 2


# ------------------------------------------------------------
# the creation-time learners (initialspell / force_learn_spell)
# ------------------------------------------------------------


def test_initialspell_fills_at_keen_with_no_bonus():
    """C: initialspell (2339-2359) -- the hero-initialisation learner:
    the first empty slot, filled at KEEN (the +0 increment -- unlike a
    book read, the memory is not yet ticking down)."""
    w = make_world()
    initialspell(w, MM_OTYP)
    entry = you(w.hero).spells[0]
    assert entry is not None
    assert entry.sp_otyp == MM_OTYP
    assert entry.sp_lev == 2  # the magic missile row's level
    assert entry.known == KEEN  # NOT KEEN + 1


def test_initialspell_reuses_a_slot_holding_the_same_otyp():
    """C's `spellid(i) == NO_SPELL || == otyp` scan: a re-run refreshes
    the existing slot rather than opening a second one."""
    w = make_world()
    initialspell(w, MM_OTYP)
    initialspell(w, MM_OTYP)
    assert num_spells(w) == 1
    assert you(w.hero).spells[0].known == KEEN


def test_force_learn_spell_answers_the_casting_letter():
    """C: force_learn_spell (2390-2413) -- learn / refresh and answer
    the casting letter (chr('a' + slot)); the first spell is 'a'."""
    w = make_world()
    assert force_learn_spell(w, MM_OTYP) == "a"
    assert known_spell(w, MM_OTYP) == SpeKnow.Fresh
    assert force_learn_spell(w, FOOD_OTYP) == "b"


def test_force_learn_spell_refuses_blank_dead_and_fresh():
    """C's refusals: the blank-paper / Book-of-the-Dead otyps and an
    already-Fresh spell answer '' (C's '\0')."""
    w = make_world()
    assert force_learn_spell(w, int(ObjType.SPE_BLANK_PAPER)) == ""
    assert force_learn_spell(w, int(ObjType.SPE_BOOK_OF_THE_DEAD)) == ""
    force_learn_spell(w, MM_OTYP)
    # already Fresh -> refused, no second slot
    assert force_learn_spell(w, MM_OTYP) == ""
    assert num_spells(w) == 1


# ------------------------------------------------------------
# the amnesia loss (lose spells)
# ------------------------------------------------------------


def test_lose_spells_forgets_nothing_when_nzap_is_zero():
    """C: nzap = rn2(n + 1); a 0 forgets nothing (one draw, no abuse)."""
    w = make_world()
    _mem(w)
    # rn2(2) -> 0: nothing forgotten
    ev = losespells(w, SeqRng(0))
    assert ev == []
    assert you(w.hero).spells[0].known == KEEN


def test_lose_spells_forgets_one_spell_and_abuses_wisdom():
    """C: nzap = 1 forgets the single live spell: its retention is
    zeroed and A_WIS is abused (exercise(FALSE) -> rn2(2))."""
    w = make_world()
    _mem(w)
    # rn2(2) -> 1 (nzap = 1); the per-candidate rn2(1) -> 0 < 1 (forget);
    # the wisdom abuse rn2(2) -> 0
    ev = losespells(w, SeqRng(1, 0, 0))
    assert ev == []
    assert you(w.hero).spells[0].known == 0


def test_lose_spells_is_a_no_op_with_an_empty_memory():
    """C: num_spells() == 0 -> return, no draw."""
    w = make_world()
    assert losespells(w, SeqRng()) == []


# ------------------------------------------------------------
# the retention decay (age_spells / spellretention)
# ------------------------------------------------------------


def test_age_spells_decrements_the_live_slots_and_floors_at_zero():
    """C: age_spells (668-682) -- every live slot's retention is
    decremented (decrnknow), floored at 0.  Draw-free, hero-only."""
    w = make_world()
    _mem(w, known=100)
    age_spells(w)
    assert you(w.hero).spells[0].known == 99
    _mem(w, known=0)
    age_spells(w)
    assert you(w.hero).spells[0].known == 0  # floored, never negative


def test_spellretention_ladder():
    """C: spellretention (2294-2336) -- "(gone)" below 1, "100%" at or
    above KEEN, else the unskilled 25%-interval range."""
    w = make_world()
    assert spellretention(w, MM_OTYP) == "(gone)"
    _mem(w, known=0)
    assert spellretention(w, MM_OTYP) == "(gone)"
    _mem(w, known=KEEN)
    assert spellretention(w, MM_OTYP) == "100%"
    _mem(w, known=KEEN + 5)
    assert spellretention(w, MM_OTYP) == "100%"
    _mem(w, known=19999)
    assert spellretention(w, MM_OTYP) == "76%-100%"
    _mem(w, known=15000)
    assert spellretention(w, MM_OTYP) == "51%-75%"
    _mem(w, known=500)
    assert spellretention(w, MM_OTYP) == "1%-25%"


# ------------------------------------------------------------
# the pure menu formatters
# ------------------------------------------------------------


def test_spelltypemnemonic_maps_the_categories():
    """C: spelltypemnemonic (831-853) -- the category mnemonic; an
    unknown category answers "" (C's impossible() arm)."""
    assert spelltypemnemonic(Skill.P_ATTACK_SPELL) == "attack"
    assert spelltypemnemonic(Skill.P_HEALING_SPELL) == "healing"
    assert spelltypemnemonic(Skill.P_DIVINATION_SPELL) == "divination"
    assert spelltypemnemonic(Skill.P_ENCHANTMENT_SPELL) == "enchantment"
    assert spelltypemnemonic(Skill.P_CLERIC_SPELL) == "clerical"
    assert spelltypemnemonic(Skill.P_ESCAPE_SPELL) == "escape"
    assert spelltypemnemonic(Skill.P_MATTER_SPELL) == "matter"
    assert spelltypemnemonic(Skill.P_NONE) == ""


def test_sortspells_keeps_the_current_order():
    """C: sortspells (1926-1972) -- SORTBY_CURRENT keeps the order;
    fewer than two live entries need no sorting."""
    w = make_world()
    _mem(w)
    assert sortspells(w, SortMode.SORTBY_CURRENT) == [0]
    you(w.hero).spells[1] = SpellMem(
        sp_id=SpellType.HEALING, sp_lev=1, sp_otyp=HEAL_OTYP, known=KEEN
    )
    # SORTBY_CURRENT keeps slot order
    assert sortspells(w, SortMode.SORTBY_CURRENT) == [0, 1]


def test_spell_menu_rows_format_the_magic_missile_row():
    """C: dospellmenu's row format (2103-2132), "%-20s  %2d   %-12s
    %3d%% %9s".  PLAN-ITEMS phase D: percent_success (2172-2292) for the
    demo hero (Wizard, INT 15, level 1, no gear, no spell skill):
    splcaster = spelbase 1 + spelsbon -4 (magic missile is the
    Wizard's spelspec) = -3; difficulty = (2-1)*4 - (0*6 + 0 + 1) = 3,
    so chance = 82 - isqrt(900*3+2000) = 14, then
    14*(20-(-3))/15 - (-3) = 24.  fail = 100 - 24 = 76; retention 100%."""
    w = make_world()
    _mem(w, known=KEEN)
    rows = spell_menu_rows(w)
    assert rows == ["magic missile          2   attack        76%      100%"]
