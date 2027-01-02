"""PLAN-APPLY phase D pins: the tin opener + lighting arms.

`use_tin_opener` / `start_tin` (eat.c 3102 / 1727), `use_candle` /
`use_lamp` (apply.c 1389 / 1630), `light_cocktail` (apply.c 1705).
"""

from core import apply
from core.events import MessageEvent
from core.objects import OBJECTS, O
from core.types import Item, ObjectType
from conftest import SeqRng, equip, make_hero, make_world


def _item(otyp, hero_id="player", **kw):
    return Item(
        id=f"it_{otyp}",
        otype=ObjectType.TOOL,
        name=f"item {otyp}",
        otyp=int(otyp),
        oclass=int(OBJECTS[int(otyp)].oclass),
        carrier=hero_id,
        **kw,
    )


def _world_with(hero, items):
    w = make_world(hero=hero, items=items)
    return w


def test_tin_opener_no_tin():
    hero = make_hero()
    opener = _item(O.TIN_OPENER)
    w = make_world(hero=hero, items=[opener])
    equip(w, hero, opener)
    events, spent = apply.use_tin_opener(w, "player", opener.id, rng=SeqRng())
    assert spent is False
    assert events == [MessageEvent("You have no tin to open.")]


def test_tin_opener_blessed_tin_immediate():
    hero = make_hero()
    opener = _item(O.TIN_OPENER)
    tin = _item(O.TIN, blessed=True)
    w = make_world(hero=hero, items=[opener, tin])
    equip(w, hero, opener)
    equip(w, hero, tin)
    # blessed tin: rn2(2) == 0 -> "opens like magic", reqtime 0
    events, spent = apply.use_tin_opener(w, "player", opener.id, rng=SeqRng(0))
    assert spent is True
    assert events == [MessageEvent("The tin opens like magic!")]


def test_tin_opener_blessed_tin_delayed():
    hero = make_hero()
    opener = _item(O.TIN_OPENER)
    tin = _item(O.TIN, blessed=True)
    w = make_world(hero=hero, items=[opener, tin])
    equip(w, hero, opener)
    equip(w, hero, tin)
    events, spent = apply.use_tin_opener(w, "player", opener.id, rng=SeqRng(1))
    assert spent is True
    assert events == [MessageEvent("The tin seems easy to open.")]


def test_use_lamp_on_off():
    hero = make_hero()
    lamp = _item(O.OIL_LAMP, age=5)
    w = make_world(hero=hero, items=[lamp])
    equip(w, hero, lamp)
    events, spent = apply.use_lamp(w, "player", lamp.id, rng=SeqRng())
    assert spent is True
    assert lamp.lamplit is True
    assert events == [MessageEvent("Your lamp is now on.")]
    events, spent = apply.use_lamp(w, "player", lamp.id, rng=SeqRng())
    assert spent is True
    assert lamp.lamplit is False
    assert events == [MessageEvent("Your lamp is now off.")]


def test_use_lamp_no_oil():
    hero = make_hero()
    lamp = _item(O.OIL_LAMP, age=0)
    w = make_world(hero=hero, items=[lamp])
    equip(w, hero, lamp)
    events, spent = apply.use_lamp(w, "player", lamp.id, rng=SeqRng())
    assert spent is True
    assert lamp.lamplit is False
    assert events == [MessageEvent(f"This {lamp.name} has no oil.")]


def test_light_cocktail_toggle():
    hero = make_hero()
    # age > 0: C potions carry fuel in age and begin_burn no-ops
    # at age == 0 (timeout.c 1718), so the stub's age-0 fixture
    # cannot light (PLAN-LIGHT phase E3 re-grounding).
    oil = _item(O.POT_OIL, age=10)
    w = make_world(hero=hero, items=[oil])
    equip(w, hero, oil)
    events, spent = apply.light_cocktail(w, "player", oil.id, rng=SeqRng())
    assert spent is True
    assert oil.lamplit is True
    # C 1741: "You light %spotion." with shk_your's "your " prefix
    # (PLAN-LIGHT phase E3 re-grounding of the stub's bare line).
    assert events == [MessageEvent("You light your potion.  It gives off a dim light.")]
    events, spent = apply.light_cocktail(w, "player", oil.id, rng=SeqRng())
    assert spent is True
    assert oil.lamplit is False
    assert events == [MessageEvent("You snuff the lit potion.")]


def test_doapply_routes_tin_opener_and_lamp():
    hero = make_hero()
    opener = _item(O.TIN_OPENER)
    tin = _item(O.TIN, blessed=True)
    lamp = _item(O.OIL_LAMP, age=5)
    w = make_world(hero=hero, items=[opener, tin, lamp])
    equip(w, hero, opener)
    equip(w, hero, tin)
    equip(w, hero, lamp)
    events, spent = apply.doapply(w, "player", opener.id, rng=SeqRng(0))
    assert spent is True
    assert events == [MessageEvent("The tin opens like magic!")]
    events, spent = apply.doapply(w, "player", lamp.id, rng=SeqRng())
    assert spent is True
    assert lamp.lamplit is True
    assert events == [MessageEvent("Your lamp is now on.")]
