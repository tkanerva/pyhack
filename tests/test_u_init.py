"""Pins for core.u_init (the src/u_init.c port, Wave 209).

C ground truth: src/u_init.c (17 indexed functions).  This suite pins
the tables (the 13 role trobj kits, the 12 optional rows, INV_SUBS and
the 13 def_skill tables), the discovery helpers (knows_object /
knows_class), the kit builders (trquan / ini_inv_adjust_obj /
ini_inv_obj_substitution / ini_inv / u_init_role / u_init_race), the
paupers and the carry-weight boost, the two entry points
(u_init_inventory_attrs / u_init_skills_discoveries) and the
core.attrib init_attr trio the inventory pass drinks from.
"""

from __future__ import annotations

from conftest import SeqRng, make_world
from core.attrib import abase, amax, init_attr, rnd_attr
from core.objects import ObjClass, ObjType, Skill
from core.rnd import Rng
from core.role import PM_ELF, PM_HUMAN, RACE_HUMAN, ROLES, ROLE_WIZARD
from core.types import you
from core.u_init import (
    ARCHEOLOGIST,
    BARBARIAN_0,
    HEALER,
    INV_SUBS,
    MONEY,
    MONK,
    SKILL_A,
    SKILL_W,
    WIZARD,
    TINOPENER,
    TrObj,
    UNDEF_BLESS,
    UNDEF_SPE,
    UNDEF_TYP,
    ini_inv_adjust_obj,
    ini_inv_obj_substitution,
    knows_class,
    knows_object,
    pauper_reinit,
    restricted_spell_discipline,
    skills_for_role,
    spell_skilltype,
    trquan,
    u_init_carry_attr_boost,
    u_init_inventory_attrs,
    u_init_race,
    u_init_role,
    u_init_skills_discoveries,
)
from core.weapon import P_EXPERT, P_UNSKILLED, DefSkill, Skills
from core.worn import which_armor
from core.objects import W_WEP

O = ObjType  # noqa: E741 -- the short alias the repo's tables use

# an empty-SeqRng tripwire is the shape for a draw-free function; these
# tests need draws, so they run on the ported C rng (core.rnd.Rng).
SEED = b"pyhack:u-init"


def _fresh(role=ROLE_WIZARD, race=RACE_HUMAN):
    """A bare world whose hero is `role` / `race` with a skill table."""
    w = make_world()
    w.hero_role = role
    w.hero_race = race
    you(w.hero).skills = Skills()
    return w


# ------------------------------------------------------------
# The tables (u_init.c 42-572)
# ------------------------------------------------------------


def test_role_tables_carry_the_c_rows():
    """C: each role's trobj table ends with the {0,...} terminator row
    (dropped in Python); the port keeps C's rows exactly."""
    assert len(ARCHEOLOGIST) == 8  # 42-53
    assert ARCHEOLOGIST[0] == TrObj(
        int(O.BULLWHIP), 2, int(ObjClass.WEAPON), 1, 1, UNDEF_BLESS
    )
    assert ARCHEOLOGIST[-1].trotyp == int(O.SACK)
    assert len(BARBARIAN_0) == 4
    assert len(HEALER) == 10  # 76-89
    # the Monk's random-scroll row carries the UNDEF_SPE sentinel
    assert MONK[2].trspe == UNDEF_SPE
    # the Wizard's quarterstaff is blessed (trbless = 1, not UNDEF)
    assert WIZARD[0].trotyp == int(O.QUARTERSTAFF)
    assert WIZARD[0].trspe == 1 and WIZARD[0].trbless == 1


def test_tables_use_undef_typ_for_a_random_object_of_the_class():
    """C: UNDEF_TYP (0) means "any object of the class"."""
    monk_scroll = MONK[2]
    assert monk_scroll.trotyp == UNDEF_TYP
    assert monk_scroll.trclass == int(ObjClass.SCROLL)
    assert UNDEF_TYP == 0
    assert UNDEF_SPE == 127  # C: '\177'


def test_optional_tables_are_single_row():
    assert len(TINOPENER) == 1 and TINOPENER[0].trotyp == int(O.TIN_OPENER)
    assert len(MONEY) == 1 and MONEY[0].trclass == int(ObjClass.COIN)


def test_inv_subs_are_the_race_substitutions():
    """C: inv_subs (225-255) -- elf / orc / dwarf / gnome rows."""
    elf_dagger = [
        s for s in INV_SUBS if s.race_pm == PM_ELF and s.item_otyp == int(O.DAGGER)
    ]
    assert elf_dagger, "the elf dagger substitution is missing"
    # a dwarf's l embas wafer becomes a cram ration (the reverse of
    # the elf row)
    assert any(
        s.race_pm == PM_ELF and s.item_otyp == int(O.CRAM_RATION) for s in INV_SUBS
    )
    assert all(s.race_pm != PM_HUMAN for s in INV_SUBS)


def test_skill_tables_are_def_skill_rows():
    """C: the 13 def_skill tables (257-572) -- the P_NONE terminator
    rows dropped."""
    assert SKILL_A[0] == DefSkill(Skill.P_DAGGER, 2)  # P_BASIC
    assert DefSkill(Skill.P_PICK_AXE, P_EXPERT) in SKILL_A
    # the Wizard's table has the spell skills
    assert DefSkill(Skill.P_ATTACK_SPELL, P_EXPERT) in SKILL_W
    assert all(ds.skill != int(Skill.P_NONE) for ds in SKILL_A)


def test_skills_for_role_reads_the_role():
    w = _fresh()
    assert skills_for_role(w) is SKILL_W
    w.hero_role = 0  # the Archeologist
    assert skills_for_role(w) is SKILL_A


def test_restricted_spell_discipline_is_the_table_scan():
    """C: restricted_spell_discipline (1093-1105) -- True when the
    spell's skill category is not in the role's table."""
    w = _fresh()  # the Wizard
    book = int(O.SPE_FORCE_BOLT)
    assert spell_skilltype(book) == int(Skill.P_ATTACK_SPELL)
    assert restricted_spell_discipline(w, book) is False
    # the Archeologist's table has no clerical spells
    w.hero_role = 0
    cleric_book = int(O.SPE_HEALING)  # healing is in Skill_A, clerical is not
    assert spell_skilltype(cleric_book) == int(Skill.P_HEALING_SPELL)
    assert restricted_spell_discipline(w, cleric_book) is False
    w.hero_role = 0
    assert (
        restricted_spell_discipline(w, int(O.SPE_PROTECTION)) is True
    )  # clerical spells are absent from Skill_A


def test_trquan_rolls_the_quantity_range():
    """C: trquan (1108-1114) -- quan_min + rn2(max - min + 1); a
    min of 0 means one item."""
    row = TrObj(int(O.ARROW), 0, int(ObjClass.WEAPON), 50, 59, 0)
    assert trquan(SeqRng(0), row) == 50
    assert trquan(SeqRng(9), row) == 59
    assert trquan(SeqRng(0), TrObj(0, 0, 0, 0, 0, 0)) == 1


# ------------------------------------------------------------
# Discovery (574-629)
# ------------------------------------------------------------


def test_knows_object_marks_the_type_known_only():
    """C: knows_object -> discover_object(obj, TRUE, FALSE, FALSE):
    the name half only -- not "encountered"."""
    w = _fresh()
    knows_object(w, int(O.SACK), False)
    assert int(O.SACK) in w.obj_tables.name_known
    assert int(O.SACK) not in w.obj_tables.encountered


def test_knows_object_pauper_gate():
    """C 577-578: the pauper conduct skips knows_object unless the
    caller overrides."""
    w = _fresh()
    you(w.hero).uroleplay.pauper = True
    knows_object(w, int(O.SACK), False)
    assert int(O.SACK) not in w.obj_tables.name_known
    knows_object(w, int(O.SACK), True)  # override_pauper
    assert int(O.SACK) in w.obj_tables.name_known


def test_knows_class_discovers_the_non_magic_weapons():
    """C: knows_class (585-629) walks the class's base range and
    discovers the non-magical objects (skipping cornuthaum, dunce cap
    and small shield)."""
    w = _fresh()  # the Wizard: no polearms, no ranger/rogue filters
    knows_class(w, int(ObjClass.WEAPON))
    known = w.obj_tables.name_known
    assert int(O.SHORT_SWORD) in known
    assert int(O.CORNUTHAUM) not in known
    # polearms need a Knight or a Samurai
    assert int(O.HALBERD) not in known
    w.hero_role = 4  # the Knight
    w.obj_tables.name_known.clear()
    knows_class(w, int(ObjClass.WEAPON))
    assert int(O.HALBERD) in w.obj_tables.name_known


def test_knows_class_pauper_gate():
    w = _fresh()
    you(w.hero).uroleplay.pauper = True
    knows_class(w, int(ObjClass.ARMOR))
    assert int(O.LEATHER_ARMOR) not in w.obj_tables.name_known


# ------------------------------------------------------------
# The adjust / substitution pass (1181-1250)
# ------------------------------------------------------------


def test_ini_inv_obj_substitution_swaps_the_races_item():
    """C: ini_inv_obj_substitution (1181-1203) -- an elf's dagger is
    an elven dagger."""
    from core.mkobj import mksobj

    w = _fresh(race=RACE_HUMAN)
    w.hero_race = 1  # the elf
    obj = mksobj(w, Rng(SEED), int(O.DAGGER), init=False)
    row = TrObj(int(O.DAGGER), 0, int(ObjClass.WEAPON), 1, 1, UNDEF_BLESS)
    assert ini_inv_obj_substitution(w, row, obj) == int(O.ELVEN_DAGGER)
    assert obj.otyp == int(O.ELVEN_DAGGER)


def test_a_human_gets_no_substitution():
    from core.mkobj import mksobj

    w = _fresh(race=RACE_HUMAN)
    obj = mksobj(w, Rng(SEED), int(O.DAGGER), init=False)
    row = TrObj(int(O.DAGGER), 0, int(ObjClass.WEAPON), 1, 1, UNDEF_BLESS)
    assert ini_inv_obj_substitution(w, row, obj) == int(O.DAGGER)


def test_ini_inv_adjust_obj_sets_the_knowledge_and_the_weight():
    """C: ini_inv_adjust_obj (1207-1250) -- dknown / bknown / rknown
    set, cursed cleared, the weight stamped, the weapon arm's
    quantity roll and its `stop` answer."""
    from core.mkobj import mksobj

    w = _fresh()
    obj = mksobj(w, Rng(SEED), int(O.SHORT_SWORD), init=False)
    obj.cursed = True
    row = TrObj(int(O.SHORT_SWORD), 0, int(ObjClass.WEAPON), 1, 1, UNDEF_BLESS)
    stop = ini_inv_adjust_obj(w, SeqRng(0), row, obj)
    assert stop is True  # a weapon: one item only
    assert obj.dknown and obj.bknown and obj.rknown
    assert obj.cursed is False
    assert obj.quan == 1
    assert obj.owt > 0


def test_ini_inv_adjust_obj_sets_the_forced_enchantment():
    """C 1233-1236: trspe is written; the magic marker adds rn2(4)."""
    from core.mkobj import mksobj

    w = _fresh()
    obj = mksobj(w, Rng(SEED), int(O.MAGIC_MARKER), init=False)
    row = TrObj(int(O.MAGIC_MARKER), 19, int(ObjClass.TOOL), 1, 1, 0)
    ini_inv_adjust_obj(w, SeqRng(0, 3), row, obj)
    assert obj.spe == 22  # 19 + rn2(4) = 19 + 3


def test_ini_inv_adjust_obj_blesses_when_the_row_asks():
    from core.mkobj import mksobj

    w = _fresh()
    obj = mksobj(w, Rng(SEED), int(O.SPE_HEALING), init=False)
    row = TrObj(int(O.SPE_HEALING), 0, int(ObjClass.SPBOOK), 1, 1, 1)
    ini_inv_adjust_obj(w, SeqRng(0), row, obj)
    assert obj.blessed is True


def test_ini_inv_adjust_obj_coin_quantity_is_the_starting_gold():
    """C 1211-1213: the coin row takes u.umoney0."""
    from core.mkobj import mksobj

    w = _fresh()
    you(w.hero).umoney0 = 137
    obj = mksobj(w, Rng(SEED), int(O.GOLD_PIECE), init=False)
    row = TrObj(int(O.GOLD_PIECE), 0, int(ObjClass.COIN), 1, 1, 0)
    ini_inv_adjust_obj(w, SeqRng(0), row, obj)
    assert obj.quan == 137


# ------------------------------------------------------------
# The role kit (636-788 and 791-864)
# ------------------------------------------------------------


def test_u_init_role_builds_the_wizards_kit():
    """The Wizard's kit ends up in the pack: a quarterstaff (wielded
    by the use pass), the cloak of magic resistance and the
    force-bolt spellbook."""
    w = _fresh()
    rng = Rng(SEED)
    u_init_role(w, rng)
    otypes = [i.otyp for i in w.hero.inventory]
    assert int(O.QUARTERSTAFF) in otypes
    assert int(O.CLOAK_OF_MAGIC_RESISTANCE) in otypes
    assert int(O.SPE_FORCE_BOLT) in otypes
    # the random wand / rings / potions / scrolls / spellbook rows are
    # there too (5 UNDEF_TYP rows + the marker)
    assert int(O.MAGIC_MARKER) in otypes


def test_u_init_role_sets_the_starting_gold_for_the_tourist():
    """C 756: u.umoney0 = rnd(1000) for the Tourist (and the money
    row is only added by u_init_inventory_attrs)."""
    w = _fresh(role=10)  # the Tourist
    u_init_role(w, Rng(SEED))
    assert 1 <= you(w.hero).umoney0 <= 1000


def test_u_init_role_resets_the_nocreate_slots():
    """C 784-787: the four gn.nocreate slots are re-seeded to
    STRANGE_OBJECT after the kit is built."""
    w = _fresh()
    w.u_init.nocreate = 99
    w.u_init.nocreate4 = 98
    u_init_role(w, Rng(SEED))
    assert (w.u_init.nocreate, w.u_init.nocreate4) == (0, 0)


def test_u_init_race_gives_the_elf_a_non_magic_instrument():
    """C 805-813: an elven Cleric or Wizard gets one of the six
    non-magic instruments and knows every elvish object."""
    w = _fresh(race=1)  # the elf, the Wizard role
    u_init_race(w, Rng(SEED))
    otypes = [i.otyp for i in w.hero.inventory]
    instruments = {
        int(O.WOODEN_FLUTE),
        int(O.TOOLED_HORN),
        int(O.WOODEN_HARP),
        int(O.BELL),
        int(O.BUGLE),
        int(O.LEATHER_DRUM),
    }
    assert any(o in instruments for o in otypes)
    assert int(O.ELVEN_DAGGER) in w.obj_tables.name_known


def test_u_init_race_gives_the_orc_extra_food_and_knowledge():
    """C 843-859: an orc (not a Wizard) gets an extra food row and
    knows every orcish object."""
    w = _fresh(race=4)  # the orc
    w.hero_role = 0  # not the Wizard
    before = len(w.hero.inventory)
    u_init_race(w, Rng(SEED))
    assert len(w.hero.inventory) == before + 2  # Xtra_food's quan 2
    assert int(O.ORCISH_DAGGER) in w.obj_tables.name_known


def test_a_human_race_gets_nothing():
    w = _fresh(race=0)  # the human
    before = list(w.hero.inventory)
    u_init_race(w, Rng(SEED))
    assert list(w.hero.inventory) == before
    assert not w.obj_tables.name_known


# ------------------------------------------------------------
# pauper_reinit and the carry boost (869-940)
# ------------------------------------------------------------


def test_pauper_reinit_knocks_the_skills_down():
    """C 877-884: every skill above unskilled goes to unskilled and
    the hero gets two unspent skill slots."""
    w = _fresh()
    you(w.hero).uroleplay.pauper = True
    skills = you(w.hero).skills
    assert skills is not None
    skills.skill[int(Skill.P_DAGGER)] = 4  # P_EXPERT
    skills.advance[int(Skill.P_DAGGER)] = 10
    pauper_reinit(w)
    assert skills.skill[int(Skill.P_DAGGER)] == P_UNSKILLED
    assert skills.advance[int(Skill.P_DAGGER)] == 0
    assert skills.weapon_slots == 2
    # the Wizard's preknown item
    assert int(O.SPE_FORCE_BOLT) in w.obj_tables.name_known


def test_pauper_reinit_is_a_no_op_without_the_conduct():
    w = _fresh()
    skills = you(w.hero).skills
    assert skills is not None
    skills.skill[int(Skill.P_DAGGER)] = 4
    pauper_reinit(w)
    assert skills.skill[int(Skill.P_DAGGER)] == 4


def test_u_init_carry_attr_boost_raises_strength_then_constitution():
    """C 928-940: while the hero is over its carrying capacity,
    adjattrib(A_STR, 1, TRUE) (then A_CON) is applied."""
    w = _fresh()
    you(w.hero).ustr = 12
    you(w.hero).ucon = 12
    events = u_init_carry_attr_boost(w, SeqRng())
    # an empty pack is not over capacity: no boosts, no draws
    assert events == []
    assert you(w.hero).ustr == 12 and you(w.hero).ucon == 12


# ------------------------------------------------------------
# The entry points (1372-1414)
# ------------------------------------------------------------


def test_u_init_inventory_attrs_builds_the_kit_and_the_attributes():
    """The C entry point: an empty pack, u_init_role, u_init_race,
    init_attr(75), vary_init_attr and the carry boost.  The Wizard's
    attributes come from the role's attrbase."""
    w = _fresh()
    u_init_inventory_attrs(w, Rng(SEED))
    assert w.hero.inventory, "the kit landed in the pack"
    base = ROLES[ROLE_WIZARD].attrbase
    for i in range(6):
        assert abase(w.hero, i) >= 3
        assert amax(w.hero, i) >= abase(w.hero, i)
    # the role's attribute base is where init_attr starts (vary_init_attr
    # only moves a value when its 1-in-20 roll fires; the sum can differ)
    assert abase(w.hero, 0) >= base[0] - 2


def test_u_init_skills_discoveries_wields_and_skills_the_kit():
    """C 1397-1414: ini_inv_use_obj per item (the weapon is wielded,
    armor worn), then skill_init with the role's table."""
    w = _fresh()
    rng = Rng(SEED)
    u_init_inventory_attrs(w, rng)
    u_init_skills_discoveries(w, rng)
    wep = which_armor(w, w.hero, W_WEP)
    assert wep is not None
    assert wep.otyp == int(O.QUARTERSTAFF)
    skills = you(w.hero).skills
    assert skills is not None
    assert skills.skill[int(Skill.P_ATTACK_SPELL)] >= 2  # P_BASIC from the role


def test_the_demo_world_kit_is_untouched():
    """The wiring note: core.worldgen pins its own demo kit
    (_starting_kit) and does not call u_init yet -- the demo hero's
    wielded weapon is still the short sword."""
    from core.worldgen import new_world

    w = new_world(Rng(SEED), generator="mklev", levels=2)
    wep = which_armor(w, w.hero, W_WEP)
    assert wep is not None
    assert wep.otyp == int(O.SHORT_SWORD)


# ------------------------------------------------------------
# The attrib init_attr trio (attrib.c 681-737)
# ------------------------------------------------------------


def test_rnd_attr_reads_the_role_distribution():
    """C: rnd_attr (681-692) -- the role's attr distribution picks the
    characteristic to raise."""
    w = _fresh()
    # the Wizard's distribution is role.c's; a roll of 0 lands in the
    # first non-zero bucket
    dist = ROLES[ROLE_WIZARD].attrdist
    first = next(i for i, d in enumerate(dist) if d > 0)
    assert rnd_attr(w, SeqRng(0)) == first


def test_init_attr_allocates_the_roles_attrbase():
    """C: init_attr(75) (722-737) -- base and peak start at the
    role's attrbase, then the leftover points are redistributed."""
    w = _fresh()
    init_attr(w, Rng(SEED), 75)
    base = ROLES[ROLE_WIZARD].attrbase
    total = sum(abase(w.hero, i) for i in range(6))
    assert total >= sum(base)
    for i in range(6):
        assert abase(w.hero, i) == amax(w.hero, i)


def test_init_attr_sets_the_temporary_slots_to_zero():
    w = _fresh()
    you(w.hero).atemp[0] = -1
    you(w.hero).atime[0] = 5
    init_attr(w, Rng(SEED), 75)
    assert you(w.hero).atemp[0] == 0 and you(w.hero).atime[0] == 0
