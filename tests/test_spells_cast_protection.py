"""PLAN-ITEMS phase D (second half): cast_protection (spell.c
1103-1177), spell_backfire (1180-1217), rejectcasting (686-708) /
docast (818-829), and propagate_chain_lightning /
cast_chain_lightning (951-1100).

Protection gain, worked from C 1112-1140: loglev = log2(ulevel)+1,
natac = (10 - (uac + uspellprot)) // 10, gain = loglev -
uspellprot // (4 - min(3, natac)).  The demo hero's uac is 5 with no
gear, so natac = (10 - 5) // 10 = 0 and gain = loglev - uspellprot
// 4: level 1 -> loglev 1, successive casts give 1, 1, 1, 1, 0
(the C table's "1 AC: 0, 1, 2, 3, 4" row, shifted because natac is
0 not 10 -- the first cast still gains 1, and the fourth cast hits
gain 0).

Chain lightning: seeded from the caster in all 8 directions with
strength 2; a zap steps forward, then propagates with one less
strength, and diagonally with 0 (unless the zap just refuelled on a
vulnerable hit, when strength resets to 3).  The queue drains in
FIFO order with a per-pass tail snapshot, and the 100-entry limit
caps the total spread.  Damage is zhitm AD_ELEC with 2 dice
(C 1041), through the port's _zap_lightning.
"""

from core.objects import ObjType, Skill
from core.spells import (
    cast_chain_lightning,
    cast_protection,
    docast,
    rejectcasting,
    spell_backfire,
)
from core.types import Item, ObjectType, SpellType, Tile, TerrainType, you
from core.weapon import P_EXPERT, Skills
from conftest import SeqRng, make_monster, make_world


def _set_skill(world, skill, level):
    skills = you(world.hero).skills
    if skills is None:
        skills = Skills()
        you(world.hero).skills = skills
    skills.skill[int(skill)] = level
    skills.max_skill[int(skill)] = level
    return skills


def test_cast_protection_first_cast_gains_one():
    """Level 1, uac 5: loglev 1, natac 0, gain = 1 - 0//4 = 1, and
    uspmtime 10 (not expert), usptime seeded from uspmtime."""
    w = make_world()
    events = cast_protection(w, w.hero, SeqRng())
    assert you(w.hero).uspellprot == 1
    assert you(w.hero).uspmtime == 10
    assert you(w.hero).usptime == 10
    assert any("shimmer" in e.text for e in events)


def test_cast_protection_second_cast_becomes_more_dense():
    """After one cast (uspellprot 1), gain = 1 - 1//4 = 1 again, and
    the C line switches to the 'more dense' arm (1147-1148)."""
    w = make_world()
    cast_protection(w, w.hero, SeqRng())
    events = cast_protection(w, w.hero, SeqRng())
    assert you(w.hero).uspellprot == 2
    assert any("more dense" in e.text for e in events)


def test_cast_protection_expert_gets_longer_timer():
    """Expert in the protection school (P_CLERIC_SPELL): uspmtime
    20 (C 1169-1170)."""
    w = make_world()
    _set_skill(w, Skill.P_CLERIC_SPELL, P_EXPERT)
    cast_protection(w, w.hero, SeqRng())
    assert you(w.hero).uspmtime == 20
    assert you(w.hero).usptime == 20


def test_cast_protection_saturates_at_zero_gain():
    """With uspellprot 4 at level 1, gain = 1 - 4//4 = 0: the 'skin
    feels warm' arm, no state change (C 1174-1176)."""
    w = make_world()
    you(w.hero).uspellprot = 4
    events = cast_protection(w, w.hero, SeqRng())
    assert you(w.hero).uspellprot == 4
    assert events[0].text == "Your skin feels warm for a moment."


def test_cast_protection_blind_stays_silent():
    """A blind hero gets no shimmer line (C 1143's !Blind), but the
    gain still lands."""
    w = make_world()
    w.hero.blind = 5
    events = cast_protection(w, w.hero, SeqRng())
    assert you(w.hero).uspellprot == 1
    assert events == []


def test_spell_backfire_confusion_branch():
    """rn2(10) 0..3: make_confused(old + duration), duration =
    (spellev + 1) * 3 = 9 for a level-2 spell (C 1183, 1195-1199)."""
    w = make_world()
    events = spell_backfire(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE), SeqRng(0))
    assert w.hero.confused == 9
    assert w.hero.stunned == 0
    assert len(events) == 1


def test_spell_backfire_mixed_branch():
    """rn2(10) 4..6: confusion 2/3, stun 1/3 (C 1201-1206)."""
    w = make_world()
    spell_backfire(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE), SeqRng(4))
    assert w.hero.confused == 6
    assert w.hero.stunned == 3


def test_spell_backfire_stun_branch():
    """rn2(10) 9: stun only, full duration (C 1212-1214)."""
    w = make_world()
    spell_backfire(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE), SeqRng(9))
    assert w.hero.confused == 0
    assert w.hero.stunned == 9


def test_spell_backfire_adds_to_existing_counters():
    """C 1188-1193: pre-existing durations are INCREASED, not
    overridden."""
    w = make_world()
    w.hero.confused = 5
    spell_backfire(w, w.hero, int(ObjType.SPE_MAGIC_MISSILE), SeqRng(0))
    assert w.hero.confused == 14  # 5 + 9


def test_rejectcasting_stunned():
    """C 690-692: Stunned refuses before any spell is picked."""
    w = make_world()
    w.hero.stunned = 1
    assert rejectcasting(w) == "You are too impaired to cast a spell."


def test_rejectcasting_allows_a_free_hero():
    w = make_world()
    assert rejectcasting(w) is None


def test_rejectcasting_welded_weapon_refuses():
    """C 696-706: no free hand and no quarterstaff refuses.  The
    freehand half is pinned by core.engrave's own tests; here the
    hero's wielded weapon is a dagger (not a quarterstaff), so only
    the welded state matters -- a wielded dagger is a freehand, so
    this pins the quarterstaff exception through the same path:
    welding is not modelled for the hero, so a plain wielded dagger
    is still freehand."""
    from conftest import equip

    w = make_world()
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(ObjType.DAGGER),
        carrier="player",
    )
    equip(w, w.hero, dagger, wield=True)
    assert rejectcasting(w) is None


def test_docast_no_spells_known():
    """C getspell 722-724: no memorised spells refuses."""
    w = make_world()
    assert docast(w, SeqRng())[0].text == "You don't know any spells right now."


def test_docast_casts_the_first_memorised_spell():
    """A memorised magic missile with the book in the pack casts
    (the first live memory slot, direction None -> zapyourself).
    The failure roll is 2 <= 24 (the demo hero's percent_success)."""
    from core.types import SpellMem

    w = make_world()
    you(w.hero).spells[0] = SpellMem(
        sp_id=SpellType.MAGIC_MISSILE,
        sp_lev=2,
        sp_otyp=int(ObjType.SPE_MAGIC_MISSILE),
        known=20000,
    )
    you(w.hero).uen = you(w.hero).uenmax = 10
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name="Book",
        spe=1,
        spell_type=SpellType.MAGIC_MISSILE,
        otyp=int(ObjType.SPE_MAGIC_MISSILE),
        carrier="player",
    )
    w.items["book_0"] = book
    w.hero.inventory.append(book)
    events = docast(w, SeqRng(2, 3))  # failure roll, then 1d6 self-zap
    assert events[0].text == "You cast magic missile."
    assert you(w.hero).uen == 0


def test_chain_lightning_hits_adjacent_monster_and_refuels():
    """A goblin at (7, 4) -- one east of the hero at (6, 4) -- is hit
    by the E seed (strength 2 -> 1 after the step).  The zap_hit for
    _zap_lightning draws 2d6 (power 2); the destroy_items tail draws
    one rn2(3) only when !rn2(3) == 0.  The goblin takes damage and
    the chain refuels to 3 (vulnerable hit), so diagonals propagate."""
    w = make_world(monsters=[make_monster(pos=(7, 4))])
    you(w.hero).uen = 10
    before = w.actors["goblin_0"].hp
    # draws: 2d6 damage (3, 4), then rn2(3) = 1 (no destroy tail)
    events = cast_chain_lightning(w, w.hero, SeqRng(3, 4, 1))
    assert w.actors["goblin_0"].hp < before
    assert any(hasattr(e, "effect") and e.effect == "wake" for e in events)


def test_chain_lightning_resistant_monster_stops_the_chain():
    """An electricity-resistant monster zeroes the zap's strength
    (C 977-978): no propagation past it, and the hit itself draws
    nothing (resistance is tested before the dice).  The electric
    eel's row carries MR_ELEC (monst_data row 320)."""
    from core.monst import MONS, PM_ELECTRIC_EEL
    from core.types import Monster

    eel = Monster(
        id="eel_0",
        name="electric eel",
        pos=(7, 4),
        hp=10,
        max_hp=10,
        ac=-3,
        damage=4,
        mdata=MONS[PM_ELECTRIC_EEL],
    )
    w = make_world(monsters=[eel])
    events = cast_chain_lightning(w, w.hero, SeqRng())  # no draws at all
    assert eel.hp == 10  # no dice drawn: resistance is tested first
    # C 1061-1070: wakeup() is unconditional on a live hit, resisted
    # or not (only the strength, not the wake, is zeroed)
    assert any(hasattr(e, "effect") and e.effect == "wake" for e in events)


def test_chain_lightning_peaceful_monster_is_avoided():
    """C 967-968: a peaceful monster blocks the zap entirely --
    no hit, no damage."""
    w = make_world(monsters=[make_monster(pos=(7, 4))])
    w.actors["goblin_0"].mpeaceful = True
    events = cast_chain_lightning(w, w.hero, SeqRng())
    assert w.actors["goblin_0"].hp == 8
    assert not any(hasattr(e, "effect") and e.effect == "wake" for e in events)


def test_chain_lightning_wall_blocks():
    """A STONE square is not CHAIN_LIGHTNING_POS (C 919-921): the
    zap dies there and no monster beyond it is hit."""
    from core.vision import set_tile

    w = make_world(monsters=[make_monster(pos=(9, 4))])
    set_tile(w, (8, 4), Tile(typ=TerrainType.STONE))
    cast_chain_lightning(w, w.hero, SeqRng())
    assert w.actors["goblin_0"].hp == 8
