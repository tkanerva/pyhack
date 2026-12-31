"""PLAN-ITEMS phase H wave H3b-1: readobjnam input helpers.

C ground truth: objnam.c 3966-4271.  These tests pin only init, preparse and
charge parsing; postparse / object creation are separate named skips.
"""

from __future__ import annotations

from conftest import SeqRng, make_world
from core import objnam
from core.monst_defs import FEMALE, MALE, NEUTRAL, NON_PM


def _preparse(text, world=None, rng=None):
    w = world if world is not None else make_world()
    d = objnam.readobjnam_init(text, w)
    result = objnam.readobjnam_preparse(d, w, rng if rng is not None else SeqRng())
    return d, result


def test_init_matches_c_defaults_and_world_local_fruit():
    w = make_world()
    other = make_world()
    w.current_fruit = 7
    d = objnam.readobjnam_init("an uncursed greased sword", w)
    assert d.original == "an uncursed greased sword"
    assert d.remaining == d.original
    assert d.ftype == 7
    assert other.current_fruit == 1
    assert d.otmp is None
    assert (d.cnt, d.spe, d.spesgn, d.typ) == (0, 0, 0, 0)
    assert d.tvariety == objnam.RANDOM_TIN
    assert d.mntmp == NON_PM
    assert d.mgend == -1
    assert d.contents == objnam.TIN_UNDEFINED
    assert d.oclass == 0
    assert d.actualn is d.dn is d.un is d.name is None
    assert d.wetness == d.gsize == 0
    assert not d.zombify
    assert d.globbuf == d.fruitbuf == ""


def test_preparse_consumes_articles_counts_and_qualifiers_case_insensitively():
    d, result = _preparse("2 THOROUGHLY RUSTED uncursed greased partly eaten sword")
    assert not result
    assert d.remaining == "sword"
    assert d.cnt == 2
    assert d.very == 0
    assert d.eroded == 3
    assert d.uncursed == 1
    assert d.blessed == d.iscursed == 0
    assert d.isgreased == 1
    assert d.halfeaten == 1

    d, result = _preparse("an uncursed sword")
    assert not result
    assert d.cnt == 1
    assert d.remaining == "sword"

    # C's strcmp(bp, "0") only exempts the exact string "0".
    d, result = _preparse("0 sword")
    assert d.remaining == "sword"
    assert d.cnt == 0

    d, result = _preparse("0")
    assert d.remaining == "0"
    assert d.cnt == 0

    # C consumes the sign before its digit walk, even when no digits follow.
    d, result = _preparse("+foo")
    assert d.remaining == "foo"
    assert d.spe == 0
    d, result = _preparse("++3 sword")
    # The first sign is consumed; atoi at the second sign yields +3, while
    # the digit walk starts at that second sign and consumes no digits.
    # The next preparse iteration recognizes that second sign as another
    # qualifier, consumes its digits, and leaves "sword".
    assert d.remaining == "sword"
    assert d.cnt == 0
    assert d.spe == 3
    assert d.spesgn == 1

    d, result = _preparse("+150 sword")
    assert d.remaining == "sword"
    assert d.spe == 150
    assert d.spesgn == 1


def test_preparse_return_value_is_false_for_nonempty_qualifier_only_input():
    # C sets res = 0 before recognizing every nonempty token.  It does not
    # recompute res after the final consumed token.
    d, result = _preparse("blessed rustproof ")
    assert not result
    assert d.remaining == ""
    assert d.blessed == d.erodeproof == 1

    d, result = _preparse("")
    assert result
    assert d.remaining == ""


def test_bless_curse_and_erosion_proof_aliases_overwrite_states():
    d, _ = _preparse("holy unholy uncursed rustproof fireproof sword")
    # Later "uncursed" clears blessed/iscursed; all rustproof aliases agree.
    assert d.blessed == d.iscursed == 0
    assert d.uncursed == 1
    assert d.erodeproof == 1

    d, _ = _preparse("blessed cursed sword")
    assert d.iscursed == 1
    assert d.blessed == d.uncursed == 0


def test_wet_and_moist_draw_at_c_boundaries():
    d, _ = _preparse("wet towel", rng=SeqRng(2))
    assert d.wetness == 5  # 3 + rn2(3), SeqRng value 2
    assert d.remaining == "towel"


class _PresetRng:
    def __init__(self, rn2_values=(), rnd_values=()):
        self.rn2_values = list(rn2_values)
        self.rnd_values = list(rnd_values)

    def rn2(self, x):
        return self.rn2_values.pop(0) % x

    def rnd(self, x):
        return self.rnd_values.pop(0)


def test_moist_uses_rnd_not_rn2():
    d, _ = _preparse("moist towel", rng=_PresetRng(rnd_values=[2]))
    assert d.wetness == 2
    assert d.remaining == "towel"


def test_trap_lock_door_and_looted_states_match_c_wizard_gate():
    w = make_world()
    d, _ = _preparse("trapped locked sword", w)
    assert d.trapped == 0  # C reads wizard, not a new world flag elsewhere
    assert d.locked == d.closed == 1
    assert d.unlocked == d.broken == d.open == d.doorless == 0

    w.wizard = True
    d, _ = _preparse("trapped untrapped sword", w)
    assert d.trapped == 2

    d, _ = _preparse("disturbed doorless open sword", w)
    assert d.looted == 1
    # C's "open" arm clears doorless; it does not combine the two states.
    assert d.doorless == 0
    assert d.open == 1
    assert d.closed == d.locked == d.unlocked == d.broken == 0


def test_glob_size_guard_leaves_monster_or_object_names_untouched():
    d, _ = _preparse("small mimic corpse")
    assert d.remaining == "small mimic corpse"
    assert d.gsize == 0

    d, _ = _preparse("very large glob of mimic")
    assert d.remaining == "glob of mimic"
    assert d.very == 1
    assert d.gsize == 4

    d, _ = _preparse("medium glob")
    assert d.remaining == "glob"
    assert d.gsize == 2


def test_corpse_gender_backtracking_removes_gender_in_place():
    d, result = _preparse("statue of a female gnome ruler")
    assert not result
    assert d.mgend == FEMALE
    # C backtracks to "statue ..." after strsubst removes "female ".
    assert d.remaining == "statue of a gnome ruler"

    d, _ = _preparse("female statue of a gnome ruler")
    assert d.mgend == FEMALE
    assert d.remaining == "statue of a gnome ruler"

    d, _ = _preparse("corpse of the male goblin")
    assert d.mgend == MALE
    assert d.remaining == "corpse of the goblin"

    d, _ = _preparse("figurine of a neuter mimic")
    assert d.mgend == NEUTRAL
    assert d.remaining == "figurine of a mimic"


def test_charge_suffix_is_removed_with_trailing_text_preserved():
    d = objnam.readobjnam_init("wand of healing (3:5) labeled README", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.remaining == "wand of healing labeled README"
    assert d.spe == 5
    assert d.rechrg == 3
    assert d.spesgn == 1

    d = objnam.readobjnam_init("candle (3) trailing", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.remaining == "candle trailing"
    assert d.spe == 3

    # The preceding space only selects the NUL position; p still advances
    # past '(', and the (lit) arm advances past ')'.  Trailing text survives.
    d = objnam.readobjnam_init("candle (lit) trailing", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.remaining == "candle trailing"
    assert d.islit == 1

    d = objnam.readobjnam_init("candle(lit) trailing", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.remaining == "candle trailing"
    assert d.islit == 1


def test_charge_copy_preserves_raw_nul_and_pointer_offsets():
    d = objnam.readobjnam_init("wand of healing (3:5) labeled README", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.remaining == "wand of healing labeled README"
    # C's do/while increments p once more after copying the source NUL.
    assert d.p_idx == len("wand of healing (3:5) labeled README")
    assert d._text == "wand of healing labeled README\0EADME\0"
    assert d._text.count("\0") == 2
    assert d._text[d.p_idx] == "\0"


def test_malformed_charge_suffix_discards_tail_and_zeroes_values():
    d = objnam.readobjnam_init("wand (3:5oops) labeled README", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.remaining == "wand"
    assert d.spe == d.rechrg == 0

    # C atoi accepts the sign but the following digit walk does not:
    # "(-3)" therefore takes the malformed-parenthesis arm.
    d = objnam.readobjnam_init("wand (-3)", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.remaining == "wand"
    assert d.spe == d.rechrg == 0


def test_charge_caps_and_negative_prefix_normalization():
    w = make_world()
    d = objnam.readobjnam_init("+150 sword", w)
    objnam.readobjnam_preparse(d, w, SeqRng())
    objnam.readobjnam_parse_charges(d)
    assert d.spe == objnam.SPE_LIM
    assert d.spesgn == 1

    d = objnam.readobjnam_init("-12 sword", w)
    objnam.readobjnam_preparse(d, w, SeqRng())
    objnam.readobjnam_parse_charges(d)
    assert d.spe == 12
    assert d.spesgn == -1

    d = objnam.readobjnam_init("wand (5:12)", make_world())
    objnam.readobjnam_parse_charges(d)
    # C's (spe:recharge) notation stores the first number in rechrg and
    # the second in spe; only rechrg itself is capped to 7.
    assert d.spe == 12
    assert d.rechrg == 5

    d = objnam.readobjnam_init("wand (12:5)", make_world())
    objnam.readobjnam_parse_charges(d)
    assert d.spe == 5
    assert d.rechrg == 7
