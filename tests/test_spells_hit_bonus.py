"""PLAN-ITEMS phase D: spell_hit_bonus (zap.c 3523-3558) wired into
dobuzz's monster squares.

C's ladder: skill (restricted / unskilled -4, basic 0, skilled +2,
expert +3) plus DEX (-3 below 4, -2 below 6, -1 below 8, 0 below
14, +dex-14 above).  The hero square passes 0 (zap.c 4976) and wands
pass 0 (type 0) -- only the hero spell's monster squares get the
bonus, computed from SPE_MAGIC_MISSILE + damgtype (zap.c 4814).
"""

from core import Direction
from core.objects import ObjType, Skill
from core.spells import cast_spell
from core.types import Item, ObjectType, SpellType, you
from core.weapon import P_BASIC, P_EXPERT, P_SKILLED, P_UNSKILLED, Skills
from core.zap import spell_hit_bonus
from conftest import SeqRng, make_monster, make_world


def _set(world, skill, level, dex=None):
    skills = you(world.hero).skills
    if skills is None:
        skills = Skills()
        you(world.hero).skills = skills
    skills.skill[int(skill)] = level
    skills.max_skill[int(skill)] = level
    if dex is not None:
        you(world.hero).udex = dex
    return skills


def _book(world, uen=10):
    you(world.hero).uen = you(world.hero).uenmax = uen
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name="Book",
        spe=1,
        spell_type=SpellType.MAGIC_MISSILE,
        carrier="player",
    )
    world.items["book_0"] = book
    world.hero.inventory.append(book)
    return world


def test_spell_hit_bonus_unskilled_dex12_is_minus_4():
    """C 3529-3531: unskilled (or restricted) -4; DEX 12 is in the
    8..13 band (0).  The demo hero's default."""
    w = make_world()
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == -4


def test_spell_hit_bonus_skill_ladder():
    """Basic 0, skilled +2, expert +3 (C 3533-3541), DEX 12 fixed."""
    w = make_world()
    _set(w, Skill.P_ATTACK_SPELL, P_BASIC)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == 0
    _set(w, Skill.P_ATTACK_SPELL, P_SKILLED)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == 2
    _set(w, Skill.P_ATTACK_SPELL, P_EXPERT)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == 3


def test_spell_hit_bonus_dex_ladder():
    """DEX below 4 / 6 / 8 subtracts 3 / 2 / 1 (C 3544-3549); DEX 14+
    adds dex - 14 (C 3550-3555).  Unskilled skill (-4) throughout."""
    w = make_world()
    _set(w, Skill.P_ATTACK_SPELL, P_UNSKILLED, dex=3)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == -7
    _set(w, Skill.P_ATTACK_SPELL, P_UNSKILLED, dex=5)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == -6
    _set(w, Skill.P_ATTACK_SPELL, P_UNSKILLED, dex=7)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == -5
    _set(w, Skill.P_ATTACK_SPELL, P_UNSKILLED, dex=12)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == -4
    _set(w, Skill.P_ATTACK_SPELL, P_UNSKILLED, dex=16)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == -2


def test_spell_hit_bonus_reads_the_spell_school():
    """The skill is the SPELL's school (C: spell_skilltype(skill)):
    skilled enchantment does not help a magic missile (attack)."""
    w = make_world()
    _set(w, Skill.P_ENCHANTMENT_SPELL, P_SKILLED)
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE)) == -4
    assert spell_hit_bonus(w, w.hero, int(ObjType.SPE_SLEEP)) == 2


def test_spell_hit_bonus_changes_the_hit_test():
    """The bonus is wired: an orc (ac 5) at distance 2 with zap_hit
    chance 1 is hit at bonus 0 (3 - 1 < 5) but missed at -4
    (3 - 1 < 5 - 4 is False).  The failure roll (2 <= 24) and the
    range draw (4) precede it in both runs."""
    w = _book(make_world(monsters=[make_monster(kind="orc", pos=(8, 4))]))
    _set(w, Skill.P_ATTACK_SPELL, P_BASIC)
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 4, 1, 5))
    assert w.actors["orc_0"].hp == 15 - 5

    w = _book(make_world(monsters=[make_monster(kind="orc", pos=(8, 4))]))
    # unskilled: percent_success is still 24, the failure roll passes,
    # but the hit test misses (bonus -4).  The walk then bounces off
    # the east edge and re-tests the orc (a second chance draw).
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 4, 1, 1))
    assert w.actors["orc_0"].hp == 15
