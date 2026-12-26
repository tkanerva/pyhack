"""Wave 284: the `potionbreathe` vapour switch (potion.c 1932-2118).

The hero inhales the vapours of a broken potion (the potionhit tail
1906-1911, distance == 0) or of a destroyed pack potion (zap.c
5928-5932).  The draws are C's, in C's order: bottlename, the hero
crash's rnd(2), then the switch's own draws.
"""

from core.objects import ObjType
from core.objects_defs import W_TOOL
from core.potions import POTHIT_HERO_THROW, potionhit_events
from core.types import Item, ObjectType, you
from conftest import SeqRng, make_hero, make_world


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


def _hero_hit(otyp, seq, hero=None, **kw):
    """Run potionhit against the hero; return (world, events)."""
    w = make_world(hero=hero if hero is not None else make_hero(hp=20, max_hp=25))
    pot = _potion(otyp, **kw)
    w.items["pot_0"] = pot
    ev = potionhit_events(w, w.hero, pot, POTHIT_HERO_THROW, SeqRng(*seq))
    return w, ev


def test_hero_healing_vapour_heals_one_and_exercises():
    """C 1977-2006: the HEALING fallthrough -- +1 hp (the crash's
    rnd(2) took 2 first), then exercise(A_CON, TRUE).  Draws:
    bottlename (0), rnd(2) preset 1 -> 2 damage, exercise rn2(19)."""
    w, ev = _hero_hit(ObjType.POT_HEALING, (0, 1, 0))
    # 20 - 2 (crash) + 1 (vapour) = 19
    assert w.hero.hp == 19
    assert "pot_0" not in w.items  # obfree


def test_hero_sickness_vapour_drains_five():
    """C 2007-2022: the SICKNESS arm -- hp -= 5 (floor 1), then
    exercise(A_CON, FALSE) (rn2(2) draw).  Draws: bottlename (0),
    rnd(2) preset 1 -> 2 damage, exercise rn2(2) preset 0."""
    w, _ev = _hero_hit(ObjType.POT_SICKNESS, (0, 1, 0))
    # 20 - 2 (crash) - 5 (vapour) = 13
    assert w.hero.hp == 13


def test_sickness_vapour_floors_at_one():
    """C 2010-2013: the sickness arm floors at 1 (``u.uhp <= 5``) --
    a hero at 4 hp takes the crash (2) and the vapour, landing on 1,
    not 0 (which would be death).  Draws: bottlename (0), rnd(2) (1),
    exercise rn2(2) preset 0."""
    hero = make_hero(hp=4, max_hp=25)
    w, _ev = _hero_hit(ObjType.POT_SICKNESS, (0, 1, 0), hero=hero)
    assert w.hero.hp == 1
    assert w.hero.alive


def test_hero_confusion_vapour_confuses():
    """C 2027-2032: the CONFUSION arm -- "somewhat dizzy" (not yet
    confused) then make_confused(itimeout_incr(HConfusion, rnd(5))).
    Draws: bottlename (0), rnd(2) (1), rnd(5) preset 4 -> 5."""
    w, ev = _hero_hit(ObjType.POT_CONFUSION, (0, 1, 4))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You feel somewhat dizzy." in texts
    assert w.hero.confused == 5


def test_hero_paralysis_vapour_freezes():
    """C 2041-2051: the PARALYSIS arm -- nomul(-rnd(5)) with
    multi_reason "frozen by a potion", then exercise(A_DEX, FALSE).
    Draws: bottlename (0), rnd(2) (1), rnd(5) preset 4 -> 5,
    exercise rn2(2) preset 0."""
    w, ev = _hero_hit(ObjType.POT_PARALYSIS, (0, 1, 4, 0))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "Something seems to be holding you." in texts
    assert w.multi == -5
    assert w.multi_reason == "frozen by a potion"


def test_hero_sleeping_vapour_freezes():
    """C 2052-2064: the SLEEPING arm -- "rather tired", nomul(-rnd(5))
    with multi_reason "sleeping off a magical draught".  Draws:
    bottlename (0), rnd(2) (1), rnd(5) preset 4 -> 5, exercise rn2(2)
    preset 0."""
    w, ev = _hero_hit(ObjType.POT_SLEEPING, (0, 1, 4, 0))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You feel rather tired." in texts
    assert w.multi == -5
    assert w.multi_reason == "sleeping off a magical draught"


def test_confusion_vapour_on_already_confused_is_silent():
    """C 2029: the "somewhat dizzy" line only prints when !Confusion;
    the duration still refreshes (max(old, rnd(5))).  The fixture hero
    starts confused=3; preset 4 -> rnd(5) = 5."""
    hero = make_hero(hp=20, max_hp=25, confused=3)
    w, ev = _hero_hit(ObjType.POT_CONFUSION, (0, 1, 4), hero=hero)
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You feel somewhat dizzy." not in texts
    assert w.hero.confused == 5


def test_hero_hallucination_vapour_prints_vision():
    """C 2024-2026: the HALLUCINATION arm prints only.  Draws:
    bottlename (0), rnd(2) (1)."""
    _w, ev = _hero_hit(ObjType.POT_HALLUCINATION, (0, 1))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You have a momentary vision." in texts


def test_hero_speed_vapour_prints_flexible():
    """C 2065-2070: the SPEED arm prints the knees line (not already
    fast) and exercises DEX.  Draws: bottlename (0), rnd(2) (1),
    exercise rn2(19) preset 0."""
    _w, ev = _hero_hit(ObjType.POT_SPEED, (0, 1, 0))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "Your knees seem more flexible now." in texts


def test_hero_acid_vapour_exercises_con():
    """C 2092-2095: the ACID arm is exercise(A_CON, FALSE) only.
    Draws: bottlename (0), rnd(2) (1), exercise rn2(2) preset 0."""
    w, _ev = _hero_hit(ObjType.POT_ACID, (0, 1, 0))
    # crash only: 20 - 2 = 18 (the vapour itself deals no damage)
    assert w.hero.hp == 18


def test_ability_vapour_raises_one_ability():
    """C 1950-1976: uncursed -- i = rn2(A_MAX) walk, ABASE(i) < AMAX(i)
    raises, stopping on the first raise (not blessed).  The fixture
    hero's INT base (12) is below its peak (15) and its DEX base (10)
    below its peak (12); preset 1 picks index 1 (A_INT) -- INT rises
    and the walk STOPS (DEX untouched: the `isdone` gate)."""
    hero = make_hero(hp=20, max_hp=25, uint=12, udex=10)
    w, _ev = _hero_hit(ObjType.POT_GAIN_ABILITY, (0, 1, 1), hero=hero)
    assert you(w.hero).uint == 13
    assert you(w.hero).udex == 10  # the walk stopped at the first raise


def test_ability_vapour_cursed_smells():
    """C 1952-1962: cursed -- the human hero is not breathless, so the
    smell line prints.  Draws: bottlename (0), rnd(2) (1)."""
    _w, ev = _hero_hit(ObjType.POT_RESTORE_ABILITY, (0, 1), cursed=True)
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "Ulch!  That potion smells terrible!" in texts


def test_wet_towel_blocks_the_vapour():
    """C 1946-1949: Half_gas_damage ? TOWEL -- a wet towel worn as
    eyewear makes the vapour harmless.  Draws: bottlename (0),
    rnd(2) (1)."""
    hero = make_hero(hp=20, max_hp=25)
    w = make_world(hero=hero)
    towel = Item(
        id="towel_0",
        otype=ObjectType.TOOL,
        name="towel",
        otyp=int(ObjType.TOWEL),
        oclass=8,  # TOOL_CLASS
        carrier="player",
        owornmask=W_TOOL,
        spe=1,
    )
    w.items["towel_0"] = towel
    hero.inventory.append(towel)
    pot = _potion(ObjType.POT_CONFUSION)
    w.items["pot_0"] = pot
    ev = potionhit_events(w, hero, pot, POTHIT_HERO_THROW, SeqRng(0, 1))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "Some vapor passes harmlessly around you." in texts
    assert hero.confused == 0
