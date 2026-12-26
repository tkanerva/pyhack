"""Wave 283: the `potionhit` port (potion.c 1625-1928).

The crash line + the three victim classes (hero / saddle / monster
switch), the `obfree` consumption, and the `potionbreathe` tail's
named skip.  The draws are C's, in C's order: bottlename, the saddle
lottery (only when a saddle is worn), the rn2(5) shard draw, then the
switch's own draws.

The monster-side fixtures carry a PerMonst row (`_goblin`): the
potionhit monster arms read `mdata` (`resists_acid` / `resists_sleep` /
`haseyes` and the `mr` the resist lottery compares), so a flat-stat
fixture skips the whole arm -- and the pin passes for the wrong reason.

(`SeqRng` presets are 0-based and returned verbatim: `_rn2(rng, 5)`
answers the preset itself, so 0 is C's ``rn2(5) == 0`` and 1..4 is
the shard-hits arm.)
"""

from core.events import DeathEvent
from core.hacklib import is_confused
from core.monst import MONS
from core.monst_defs import PM_GOBLIN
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


def _goblin(**kw):
    """A goblin WITH its PerMonst row (the monster switch reads it).

    ``MONS[PM_GOBLIN]`` carries mr 0 (monsters.h's MON field), so the
    ``_resist`` lottery never resists -- but it still DRAWS, which is
    part of every budget below."""
    return make_monster(kind="goblin", pos=(8, 4), mdata=MONS[PM_GOBLIN], **kw)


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
    mhpmax, 0) when below max, cureblind from the BUC state.  Draws:
    bottlename (0), the shard rn2(5) (0 -> no shard)."""
    mon = _goblin(hp=3, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_HEALING)
    w.items["pot_0"] = pot
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 0))
    assert mon.hp == 10  # healmon to max
    assert "pot_0" not in w.items


def test_monster_acid_arm_damages_and_kills():
    """C 1870-1883: the ACID arm -- the resists_acid + resist gates,
    then d(1, 8) (uncursed) as a DamageEvent, and the death rides
    apply_damage (C's ``killed``: your_fault, so the intent's source is
    the hero and the kill is the hero's).

    Draws: bottlename (0), the shard rn2(5) (0 -> no shard), the resist
    lottery (0 -- the goblin's mr is 0, so rn2(106) < 0 is False), then
    the d(1, 8) die (preset 8 -> 8 damage on a 2-hp goblin).
    """
    mon = _goblin(hp=2, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_ACID)
    w.items["pot_0"] = pot
    ev = potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 0, 0, 8))
    assert mon.hp == 0
    assert mon.alive is False
    # the death is apply_damage's, not a bare field write: the stream
    # carries its DeathEvent
    assert any(isinstance(e, DeathEvent) for e in ev)
    assert "pot_0" not in w.items


def test_monster_confusion_arm_confuses():
    """C 1778-1782: the CONFUSION arm -- the resist() gate, then C's
    bare ``mconf = TRUE`` (the port's ``confused`` counter, the one
    ``hacklib.is_confused`` reads).

    Draws: bottlename (0), shard rn2(5) (0 -> no), the resist lottery
    (0 -- the goblin's mr is 0)."""
    mon = _goblin(hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_CONFUSION)
    w.items["pot_0"] = pot
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 0, 0))
    assert mon.confused == 1
    assert is_confused(mon)


def test_monster_paralysis_arm_freezes():
    """C 1809-1815: the PARALYSIS arm -- C's ``mon->mcanmove`` gate,
    then paralyze_monst(mon, rnd(25)) -- the port's ``stuck`` counter.

    Draws: bottlename (0), shard (0 -> no), rnd(25) preset 24 -> 25."""
    mon = _goblin(hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_PARALYSIS)
    w.items["pot_0"] = pot
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 0, 24))
    assert mon.stuck == 25
    # the mcanmove gate: an already-frozen monster is untouched (no
    # rnd(25) draw -- the SeqRng holds only the two pre-arm draws)
    mon2 = _goblin(hp=10, max_hp=10, stuck=7)
    w2 = make_world(monsters=[mon2])
    pot2 = _potion(ObjType.POT_PARALYSIS)
    w2.items["pot_0"] = pot2
    potionhit_events(w2, mon2, pot2, POTHIT_HERO_THROW, SeqRng(0, 0))
    assert mon2.stuck == 7


def test_monster_sleeping_arm_freezes():
    """C 1802-1807: the SLEEPING arm -- sleep_monst(mon, rnd(12),
    POTION_CLASS) sets the freeze (the port's ``stuck`` counter).

    Draws: bottlename (0), shard (0 -> no), rnd(12) preset 11 -> 12,
    then sleep_monst's resist lottery (0 -- the goblin's mr is 0)."""
    mon = _goblin(hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_SLEEPING)
    w.items["pot_0"] = pot
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 0, 11, 0))
    assert mon.stuck == 12


def test_monster_blindness_arm_sets_the_blind_counter():
    """C 1821-1830: the BLINDNESS arm -- haseyes, then
    ``btmp = 64 + rn2(32) + rn2(32) * !resist(...)`` into the port's
    one ``blind`` counter (C's ``mblinded`` / ``mcansee`` pair).

    Draws: bottlename (0), shard (0 -> no), the two rn2(32) dice
    (31 and 31 -> 64 + 31 + 31 = 126), then the resist lottery (0 --
    the goblin's mr is 0, so the second die is kept)."""
    mon = _goblin(hp=10, max_hp=10)
    w = make_world(monsters=[mon])
    pot = _potion(ObjType.POT_BLINDNESS)
    w.items["pot_0"] = pot
    potionhit_events(w, mon, pot, POTHIT_HERO_THROW, SeqRng(0, 0, 31, 31, 0))
    assert mon.blind == 126


def test_potionhit_consumes_the_bottle():
    """C 1927: obfree -- the potion is used up whatever the arm."""
    mon = _goblin(hp=10, max_hp=10)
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
