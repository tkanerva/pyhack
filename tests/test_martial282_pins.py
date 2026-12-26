"""Wave 282 -- the `martial` rows (dokick.c 616 / 657 / 665).

The comes-loose branch (615-647) and the box arm (650-676) landed:
the dexterity roll's martial rescue, the box-lock break bonus and
the lid-slam bonus, with `container_impact_dmg` and `breakchestlock`
(the !destroyit arm).  The pins are the mutation gates: each bonus
roll's martial term must fail the suite when neutered, and the
`martial()` short-circuits (`!martial() &&`, `|| (martial() &&
!rn2(2))`) must draw in C's order.

Fixtures: a hero at (6, 4) kicking east at a floor item on (7, 4);
the martial hero wears kicking boots (the W_ARMF slot).  Draw
budgets are SeqRng presets (0-based: `_rnl(rng, n)` answers the
preset verbatim).
"""

from conftest import SeqRng, make_hero, make_map, make_world
from core.events import MessageEvent
from core.kick import dokick
from core.objects import ObjClass, ObjType, W_ARMF
from core.types import Item, ObjectType, Tile, TerrainType


def _world(hero=None, items=(), tiles=None):
    m = make_map(width=12, height=8)
    for (x, y), tile in (tiles or {}).items():
        m.tiles[y][x] = tile
    return make_world(
        map=m,
        hero=hero if hero is not None else make_hero(pos=(6, 4)),
        items=list(items),
    )


def _messages(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _boots_hero():
    """A hero wearing kicking boots (the martial() third term)."""
    hero = make_hero(pos=(6, 4))
    boots = Item(
        id="boot_0",
        otype=ObjectType.ARMOR,
        name="pair of kicking boots",
        otyp=ObjType.KICKING_BOOTS.value,
        owt=20,
    )
    boots.carrier = hero.id
    boots.owornmask = W_ARMF
    hero.inventory.append(boots)
    return hero


def _floor_item(id, name, otyp, oclass, pos=(7, 4), owt=10, **kw):
    return Item(
        id=id,
        otype=ObjectType.WEAPON,
        name=name,
        otyp=otyp,
        oclass=oclass,
        quan=1,
        owt=owt,
        pos=pos,
        lev=1,
        **kw,
    )


def _chest(id="chest_0", olocked=True, owt=10, contents=()):
    """A floor chest at (7, 4) with the given lock state."""
    chest = _floor_item(
        id, "chest", ObjType.CHEST.value, ObjClass.TOOL.value, owt=owt
    )
    chest.olocked = olocked
    chest.contents = list(contents)
    return chest


# ------------------------------------------------------------
# the comes-loose branch (dokick.c 615-647)
# ------------------------------------------------------------


def test_comes_loose_fails_on_a_bad_dex_roll():
    """C 616: `(!martial() && rn2(20) > ACURR(A_DEX))` -- the demo
    hero's DEX is 12, so a 19 fails: "The dagger doesn't come
    loose." and the `(!rn2(3) || martial())` return (preset 0) is
    res 1 -- the item stays put."""
    dagger = _floor_item("dagger_0", "dagger", ObjType.DAGGER.value,
                         ObjClass.WEAPON.value)
    w = _world(items=[dagger], tiles={(7, 4): Tile(typ=TerrainType.STONE)})
    events = dokick(w, "player", 1, 0, SeqRng(19, 0))
    assert _messages(events) == [
        "You kick the dagger.",
        "The dagger doesn't come loose.",
    ]
    assert dagger.pos == (7, 4)


def test_comes_loose_succeeds_on_a_good_dex_roll():
    """C 616: a 0 dexterity roll beats ACURR(A_DEX) 12 -- the item
    comes loose and lands on the hero's square."""
    dagger = _floor_item("dagger_0", "dagger", ObjType.DAGGER.value,
                         ObjClass.WEAPON.value)
    w = _world(items=[dagger], tiles={(7, 4): Tile(typ=TerrainType.STONE)})
    events = dokick(w, "player", 1, 0, SeqRng(0, 0, 0, 0))
    assert _messages(events) == [
        "You kick the dagger.",
        "The dagger comes loose.",
    ]
    assert dagger.pos == (6, 4)


def test_comes_loose_martial_skips_the_dex_draw():
    """C 616: the `!martial()` short-circuit -- a martial hero draws
    NO rn2(20): the range bonus eats the first preset (0), the next
    preset (19, which would fail a non-martial hero's dex roll) is
    never consumed, and the branch succeeds."""
    dagger = _floor_item("dagger_0", "dagger", ObjType.DAGGER.value,
                         ObjClass.WEAPON.value)
    w = _world(hero=_boots_hero(), items=[dagger],
               tiles={(7, 4): Tile(typ=TerrainType.STONE)})
    events = dokick(w, "player", 1, 0, SeqRng(0, 19, 0, 0))
    assert _messages(events) == [
        "You kick the dagger.",
        "The dagger comes loose.",
    ]
    assert dagger.pos == (6, 4)


# ------------------------------------------------------------
# the box arm (dokick.c 650-676)
# ------------------------------------------------------------


def test_locked_chest_breaks_open_on_the_plain_roll():
    """C 657: `!rn2(5)` -- a 0 breaks the lock: "You break open the
    lock!", and breakchestlock(!destroyit) clears olocked and sets
    obroken + lknown."""
    chest = _chest(olocked=True)
    w = _world(items=[chest])
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == [
        "You kick the chest.",
        "You break open the lock!",
    ]
    assert chest.olocked is False
    assert chest.obroken is True
    assert chest.lknown is True


def test_locked_chest_martial_bonus_breaks_a_missed_roll():
    """C 657: `!rn2(5) || (martial() && !rn2(2))` -- the range bonus
    eats the first preset (0), a missed plain roll (4) still breaks
    for a martial hero on the bonus die (0)."""
    chest = _chest(olocked=True)
    w = _world(hero=_boots_hero(), items=[chest])
    events = dokick(w, "player", 1, 0, SeqRng(0, 4, 0))
    assert _messages(events) == [
        "You kick the chest.",
        "You break open the lock!",
    ]
    assert chest.olocked is False


def test_locked_chest_heavy_thud_and_range_return():
    """C 653-674: range < 2 prints "THUD!", the lock roll is still
    spent (a 4 misses for a non-martial hero), and the range < 2
    return stops the fall-through."""
    chest = _chest(olocked=True, owt=300)
    w = _world(items=[chest])
    events = dokick(w, "player", 1, 0, SeqRng(4))
    assert _messages(events) == ["You kick the chest.", "THUD!"]
    assert chest.olocked is True


def test_unlocked_chest_lid_slams_on_the_plain_roll():
    """C 665: `!rn2(3)` -- a 0 slams the lid open and shut, and the
    lock state becomes known."""
    chest = _chest(olocked=False)
    w = _world(items=[chest])
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == [
        "You kick the chest.",
        "The lid slams open, then falls shut.",
    ]
    assert chest.lknown is True


def test_unlocked_chest_martial_bonus_slams_a_missed_roll():
    """C 665: `!rn2(3) || (martial() && !rn2(2))` -- the range bonus
    eats the first preset (0), a missed plain roll (2) still slams
    for a martial hero on the bonus die (0)."""
    chest = _chest(olocked=False)
    w = _world(hero=_boots_hero(), items=[chest])
    events = dokick(w, "player", 1, 0, SeqRng(0, 2, 0))
    assert _messages(events) == [
        "You kick the chest.",
        "The lid slams open, then falls shut.",
    ]
    assert chest.lknown is True


def test_container_impact_dmg_cracks_an_egg():
    """C 444-456: an egg inside a kicked box cracks on `!rn2(3)` --
    "You hear a muffled cracking." -- and leaves the box (the heavy
    chest's range < 2 return keeps the lid roll from firing)."""
    egg = _floor_item("egg_0", "egg", ObjType.EGG.value,
                      ObjClass.FOOD.value, pos=None)
    chest = _chest(olocked=False, owt=300, contents=["egg_0"])
    w = _world(items=[chest, egg])
    events = dokick(w, "player", 1, 0, SeqRng(0, 2))
    assert _messages(events) == [
        "You kick the chest.",
        "THUD!",
        "You hear a muffled cracking.",
    ]
    assert "egg_0" not in w.items
    assert chest.contents == []
    assert chest.cknown is False
