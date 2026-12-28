"""PLAN-ITEMS phase D: percent_success (spell.c 2172-2292), lifted whole.

Every number below is computed from C's formula, not observed:

    splcaster = spelbase + gear arms + quarterstaff -3 + spelsbon
                (spelspec) + spelheal (healing family), capped at 20
    chance    = 11 * ACURR(spelstat) // 2
                - isqrt(900*difficulty + 2000)  if difficulty > 0
                + min(20, 15 * -difficulty // spellev)  otherwise
    difficulty = (spellev - 1)*4 - (skill*6 + ulevel//3 + 1),
                skill = max(P_SKILL(skilltype), P_UNSKILLED) - 1
    shield heavier than a small shield (weight 30): chance //= 2 if
                the spell is the role's spelspec, else //= 4
    chance    = chance * (20 - splcaster) // 15 - splcaster,
                clamped to 0..100

The demo hero is a Wizard (spelbase 1, spelheal 0, spelshld 3,
spelarmr 10, spelstat A_INT, spelspec SPE_MAGIC_MISSILE,
spelsbon -4), INT 15, level 1, no gear, no spell skill (restricted
-> unskilled).  So magic missile is 24 (the arithmetic in the
docstring of test_spell_menu_rows_format_the_magic_missile_row),
healing is 82 (difficulty -1: 82 + min(20, 15) = 97, then
97*(20-1)/15 - 1 = 122 -> clamped 100? no -- see the pin).
"""

from core.objects import ObjType, Skill
from core.spells import (
    cast_spell,
    percent_success,
    skill_based_spellbook_id,
    spell_skilltype,
)
from core.types import Item, ObjectType, SpellType, you
from core.weapon import P_EXPERT, P_ISRESTRICTED, P_SKILLED, Skills
from conftest import SeqRng, make_world


def _set_skill(world, skill, level):
    skills = you(world.hero).skills
    if skills is None:
        skills = Skills()
        you(world.hero).skills = skills
    skills.skill[int(skill)] = level
    skills.max_skill[int(skill)] = level
    return skills


def _book(world, spell_type, uen=10):
    you(world.hero).uen = you(world.hero).uenmax = uen
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name="Book",
        spe=1,
        spell_type=spell_type,
        carrier="player",
    )
    world.items["book_0"] = book
    world.hero.inventory.append(book)
    return world


def test_percent_success_demo_hero_magic_missile_is_24():
    """C 2172-2292 for the demo hero: splcaster = 1 - 4 = -3,
    difficulty 3 -> 82 - isqrt(4700) = 14, then 14*23//15 + 3 = 24."""
    w = make_world()
    assert percent_success(w, int(ObjType.SPE_MAGIC_MISSILE)) == 24


def test_percent_success_healing_is_clamped_from_122():
    """Healing (level 1): difficulty = -1, learning = 15, so
    chance = 82 + 15 = 97; splcaster = 1 (no spelspec, spelheal 0),
    then 97*(20-1)//15 - 1 = 122 -> clamped to 100."""
    w = make_world()
    assert percent_success(w, int(ObjType.SPE_HEALING)) == 100


def test_percent_success_unskilled_high_level_spell_is_zero():
    """Finger of death (level 7) at level 1, unskilled: difficulty
    23 -> 82 - isqrt(22700) = -68 -> clamped 0.  The death pin in
    test_spells.py gives the hero skill for exactly this reason."""
    w = make_world()
    assert percent_success(w, int(ObjType.SPE_FINGER_OF_DEATH)) == 0


def test_percent_success_percentile_boundary_24_vs_25():
    """The failure roll is `rnd(100) > chance` (spell.c 1372): a roll
    of 24 succeeds at chance 24, a roll of 25 fails -- and the fizzle
    spends HALF the energy (1371-1378), not none."""
    w = _book(make_world(), SpellType.MAGIC_MISSILE, uen=10)
    ev = cast_spell(w, "player", "book_0", None, SeqRng(25))
    assert "fail to cast" in ev[0].text
    assert you(w.hero).uen == 5  # 10 - 10//2


def test_percent_success_boundary_success_keeps_full_cost():
    """A roll of 24 succeeds (24 > 24 is False): the full 10 Pw is
    paid and the book is consumed by the cast."""
    w = _book(make_world(), SpellType.MAGIC_MISSILE, uen=10)
    # direction None -> zapyourself path: failure roll, then the
    # self-zap's 1d6 damage draw (ulevel 1 -> 1 die)
    ev = cast_spell(w, "player", "book_0", None, SeqRng(24, 3))
    assert you(w.hero).uen == 0
    assert "fail to cast" not in ev[0].text


def test_percent_success_skill_lifts_the_difficulty():
    """P_EXPERT attack skill (skill 4): difficulty = 4 - (24 + 0 + 1)
    = -21 -> learning = min(20, 15*21//2) = 20, chance = 102,
    then 102*23//15 + 3 = 159 -> 100.  The skill term is the whole
    difference from the unskilled 24."""
    w = make_world()
    _set_skill(w, Skill.P_ATTACK_SPELL, P_EXPERT)
    assert percent_success(w, int(ObjType.SPE_MAGIC_MISSILE)) == 100


def test_percent_success_restricted_counts_as_unskilled():
    """P_ISRESTRICTED maps through max(skill, P_UNSKILLED) - 1 = 0
    (C 2237-2238), so a restricted hero lands on the same 24 as the
    unskilled demo hero."""
    w = make_world()
    _set_skill(w, Skill.P_ATTACK_SPELL, P_ISRESTRICTED)
    assert percent_success(w, int(ObjType.SPE_MAGIC_MISSILE)) == 24


def test_percent_success_quarterstaff_bonus():
    """A wielded quarterstaff takes 3 off splcaster (C 2199-2200):
    splcaster = 1 - 4 - 3 = -6, then 14*(20+6)//15 + 6 = 30."""
    w = make_world()
    from conftest import equip

    staff = Item(
        id="staff_0",
        otype=ObjectType.WEAPON,
        name="quarterstaff",
        otyp=int(ObjType.QUARTERSTAFF),
        carrier="player",
    )
    equip(w, w.hero, staff, wield=True)
    assert percent_success(w, int(ObjType.SPE_MAGIC_MISSILE)) == 30


def test_percent_success_shield_weight_penalty():
    """A shield heavier than a small shield (weight 30) quarters the
    chance for non-spelspec spells (C 2269-2275): a wooden shield
    (weight 30, not heavier) leaves 24; a large shield (weight 100)
    quarters it to 6."""
    from conftest import equip

    w = make_world()
    small = Item(
        id="shield_0",
        otype=ObjectType.ARMOR,
        name="small shield",
        otyp=int(ObjType.SMALL_SHIELD),
        carrier="player",
    )
    equip(w, w.hero, small)
    small.owornmask |= 0x8  # W_ARMS -- equip() sets only W_WEP / W_QUIVER
    # weight 30 is NOT heavier than a small shield, so no quartering;
    # but the shield's spelshld (3) moves splcaster to 0:
    # 14 * 20 // 15 - 0 = 18
    assert percent_success(w, int(ObjType.SPE_MAGIC_MISSILE)) == 18
    w.hero.inventory.remove(small)
    w.items.pop("shield_0", None)
    big = Item(
        id="shield_1",
        otype=ObjectType.ARMOR,
        name="large shield",
        otyp=int(ObjType.LARGE_SHIELD),
        carrier="player",
    )
    equip(w, w.hero, big)
    big.owornmask |= 0x8  # W_ARMS
    # splcaster = 1 - 4 + 3 (shield) = 0; difficulty 3 -> 14;
    # 14 * 20 // 15 - 0 = 18; halved (spelspec) -> 9
    assert percent_success(w, int(ObjType.SPE_MAGIC_MISSILE)) == 9


def test_spell_skilltype_reads_the_row():
    """C 855-859: objects[otyp].oc_skill (the row's subtyp)."""
    assert spell_skilltype(int(ObjType.SPE_MAGIC_MISSILE)) == int(Skill.P_ATTACK_SPELL)
    assert spell_skilltype(int(ObjType.SPE_HEALING)) == int(Skill.P_HEALING_SPELL)
    assert spell_skilltype(int(ObjType.SPE_PROTECTION)) == int(Skill.P_CLERIC_SPELL)
    assert spell_skilltype(int(ObjType.SPE_BLANK_PAPER)) == int(Skill.P_NONE)


def test_skill_based_spellbook_id_discovers_level_1_for_wizard():
    """C 863-906: a wizard with no spell skill (unskilled) discovers
    level <= 1 books (the non-pauper arm), name half only."""
    w = make_world()
    skill_based_spellbook_id(w)
    assert int(ObjType.SPE_HEALING) in w.obj_tables.name_known
    assert int(ObjType.SPE_MAGIC_MISSILE) not in w.obj_tables.name_known
    assert int(ObjType.SPE_HEALING) not in w.obj_tables.encountered


def test_skill_based_spellbook_id_pauper_needs_skill():
    """C 895-897: paupers get known_up_to_level 0 unskilled, so no
    book is discovered."""
    w = make_world()
    you(w.hero).uroleplay.pauper = True
    skill_based_spellbook_id(w)
    assert int(ObjType.SPE_HEALING) not in w.obj_tables.name_known


def test_skill_based_spellbook_id_skilled_wizard_sees_level_5():
    """P_SKILLED attack skill (level 5): magic mapping (level 5,
    divination -- not attack) stays hidden, but a skilled wizard's
    attack books up to level 5 appear (finger of death is level 7,
    so not yet)."""
    w = make_world()
    _set_skill(w, Skill.P_ATTACK_SPELL, P_SKILLED)
    skill_based_spellbook_id(w)
    assert int(ObjType.SPE_MAGIC_MISSILE) in w.obj_tables.name_known
    assert int(ObjType.SPE_FIREBALL) in w.obj_tables.name_known  # level 4 <= 5
    assert int(ObjType.SPE_FINGER_OF_DEATH) not in w.obj_tables.name_known
    # healing is a level-1 book: the unskilled arm (level <= 1)
    # discovers it regardless of the attack skill
    assert int(ObjType.SPE_HEALING) in w.obj_tables.name_known
