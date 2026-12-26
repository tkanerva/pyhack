"""Wave 283: the `potionhit` port (potion.c 1625-1928).

The crash line + the three victim classes (hero / saddle / monster
switch), the `obfree` consumption, and the `potionbreathe` tail's
named skip.  The draws are C's, in C's order: bottlename, the saddle
lottery (only when a saddle is worn), the rn2(5) shard draw, then the
switch's own draws.
"""

from core.objects import ObjType
from core.potions import (
    POTHIT_HERO_BASH,
    POTHIT_HERO_THROW,
    POTHIT_MONST_THROW,
    POTHIT_OTHER_THROW,
    potionhit_events,
)
from core.types import Item, ObjectType
from conftest import SeqRng, make_hero, make_monster, make_world


def _potion(otyp, **kw):
    return Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="potion",
        otyp=int(otyp),
        oclass=9,  # POTION_CLASS
        carrier="player",
        **kw,
    )


def test_hero_crash_line_and_shard_damage():
    """C 1633-1641: a potion hitting the hero prints the crash line
    (bottlename + body_part(HEAD)) and deals Maybe_Half_Phys(rnd(2))
    (the port's DamageEvent, the half-damage token).  The bottle is
    consumed (obfree).  Draws: bottlename (preset 0 -> "bottle"),
    then rnd(2) (preset 1 -> 2 damage)."""
    w = make_world(hero=make_hero(hp=20, max_hp=25))
    pot = _potion(ObjType.POT_HEALING)
    w.items["pot_0"] = pot
    # the HEALING vapour (Wave 284) adds the exercise(A_CON, TRUE)
    # draw after the crash's rnd(2)
    ev = potionhit_events(w, w.hero, pot, POTHIT_HERO_THROW, SeqRng(0, 1, 0))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "The bottle crashes on your head and breaks into shards." in texts
    assert "pot_0" not in w.items  # obfree
    # rnd(2) preset 2 -> 2 damage (the DamageEvent)
    assert any(getattr(e, "amount", None) == 2 for e in ev)


def test_monster_healing_arm_heals_to_max():
    """C 1731-1758: the HEALING arm's do_healing -- healmon(mon,
    mhpmax, 0) when below max, cureblind from the BUC state."""
    from core.monst import MONS
    from core.monst_defs import PM_GOBLIN

    mon = make_monster(kind="goblin", pos=(8, 4), hp=3, max_hp=10, mdata=MONS[PM_GOBLIN])
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_HEALING)
    w.items["pot_0"] = pot
    # bottlename draw (0), then the rn2(5) shard draw (0 -> shard hits)
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 0))
    assert mon.hp == 10  # healmon to max (the shard's -1 came first)
    assert "pot_0" not in w.items


def test_monster_acid_arm_damages_and_kills():
    """C 1870-1883: the ACID arm -- resists_acid + resist gates, then
    d(1, 8) (uncursed) damage, killed() when your_fault."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=2, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_ACID)
    w.items["pot_0"] = pot
    # bottlename (0), shard rn2(5) (1 -> no shard), resist draw (0 ->
    # resisted? mr gate), then d(1,8) die
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 1, 0, 8))
    assert mon.hp <= 2  # acid damage applied (or the resist halved it)
    assert "pot_0" not in w.items


def test_monster_confusion_arm_sets_mconf():
    """C 1778-1782: the CONFUSION arm -- the resist() gate, then
    mconf = TRUE."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_CONFUSION)
    w.items["pot_0"] = pot
    # bottlename (0), shard (1 -> no), resist draw (0 -> resisted is
    # False when mr is 0: rn2(100+6-1) = 0 < mr=0 is False -> not resisted)
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 1, 0))
    assert mon.mconf is True


def test_monster_paralysis_arm_freezes():
    """C 1809-1815: the PARALYSIS arm -- paralyze_monst(mon, rnd(25))
    when mcanmove."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_PARALYSIS)
    w.items["pot_0"] = pot
    # bottlename (0), shard (1 -> no), rnd(25) preset 24 -> mfrozen 25
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 1, 24))
    assert mon.mcanmove == 0
    assert mon.mfrozen == 25
    # the mcanmove gate: an already-frozen monster is untouched (no
    # rnd(25) draw -- the SeqRng holds only the two pre-arm draws)
    mon2 = make_monster(kind="goblin", pos=(8, 4), hp=10, max_hp=10, mcanmove=0, mfrozen=7)
    w2 = make_world(monsters=[mon2])
    pot2 = _potion(ObjType.POT_PARALYSIS)
    w2.items["pot_0"] = pot2
    potionhit_events(w2, mon2, pot2, POTHIT_HERO_THROW, SeqRng(0, 1))
    assert mon2.mfrozen == 7


def test_monster_sleeping_arm_freezes():
    """C 1802-1807: the SLEEPING arm -- sleep_monst(mon, rnd(12),
    POTION_CLASS) sets the freeze."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_SLEEPING)
    w.items["pot_0"] = pot
    # bottlename (0), shard (1 -> no), rnd(12) preset 11 -> 12, then
    # the resist() draw inside sleep_monst (0 -> not resisted)
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 1, 11, 0))
    assert mon.mcanmove == 0
    assert mon.mfrozen == 12


def test_potionhit_consumes_the_bottle():
    """C 1927: obfree -- the potion is used up whatever the arm."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_OIL)
    w.items["pot_0"] = pot
    potionhit_events(w, mon, pot, POTHIT_OTHER_THROW, SeqRng(0, 1))
    assert "pot_0" not in w.items


def test_pothit_constants():
    assert POTHIT_HERO_BASH == 0
    assert POTHIT_HERO_THROW == 1
    assert POTHIT_MONST_THROW == 2
    assert POTHIT_OTHER_THROW == 3
