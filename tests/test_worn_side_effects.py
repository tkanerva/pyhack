"""Pins for PLAN-EQUIPMENT phase B wave B1: the do_wear.c
``<Type>_on`` / ``<Type>_off`` side-effect switch (do_wear.c
59-1189, 1222-1458) in core.worn.

The fixtures mirror tests/test_worn.py's ``_item`` / ``_add``
(real core.objects rows, seen + BUC-known, type discovered in the
world under test).  The don/doff paths go through ``dowear`` /
``dotakeoff`` so the ``_type_on`` / ``_type_off`` dispatch and the
``process_events`` application of the DiscoveryEvent intents are
exercised end to end.
"""

import itertools

from core.objects import OBJECTS, ObjClass, ObjType, Prop
from core.props import has_property, timeout_left
from core.rules import current_ability
from core.types import Item, ObjectType, you
from core.worn import (
    Armor_gone,
    dotakeoff,
    dowear,
    dragon_armor_handling,
    fingers_or_gloves,
)
from conftest import make_hero, make_world


class _Rng:
    """SeqRng + rnd (C's rnd(n) = 1..n inclusive)."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, a, b):
        return self._values.pop(0)

    def rnd(self, n):
        return self._values.pop(0)

    def rn2(self, x):
        return self._values.pop(0) % x


_ids = itertools.count()


def _item(otyp, name=None, spe=0, cursed=False, owornmask=0):
    o = OBJECTS[otyp.value]
    return Item(
        id=f"it_{next(_ids)}",
        otype={
            int(ObjClass.ARMOR): ObjectType.ARMOR,
            int(ObjClass.AMULET): ObjectType.AMULET,
        }.get(int(o.oclass), ObjectType.ARMOR),
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        spe=spe,
        cursed=cursed,
        owornmask=owornmask,
        dknown=True,
        bknown=True,
    )


def _add(w, mon, item):
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    if item.otyp:
        w.obj_tables.name_known.add(item.otyp)
        w.obj_tables.encountered.add(item.otyp)
    return item


def _texts(events):
    return [getattr(e, "text", None) for e in events if getattr(e, "text", None)]


def _world():
    hero = make_hero()
    return make_world(hero=hero), hero


# ------------------------------------------------------------
# The toggles
# ------------------------------------------------------------


def test_toggle_stealth_on_elven_boots():
    w, hero = _world()
    boots = _add(w, hero, _item(ObjType.ELVEN_BOOTS))
    ev = dowear(w, "player", boots.id, _Rng())
    assert "You walk very quietly." in _texts(ev)
    assert w.obj_tables.name_known.__contains__(boots.otyp)
    ev = dotakeoff(w, "player", boots.id, _Rng())
    assert "Sure are noisy." in _texts(ev)


def test_toggle_stealth_silent_when_intrinsic():
    w, hero = _world()
    from core.objects import Prop

    you(hero).intrinsics.add(Prop.STEALTH)
    boots = _add(w, hero, _item(ObjType.ELVEN_BOOTS))
    ev = dowear(w, "player", boots.id, _Rng())
    assert "You walk very quietly." not in _texts(ev)


def test_toggle_stealth_silent_when_other_worn_source():
    # C's oldprop gate: a second worn source of STEALTH (elven
    # boots already on) silences the cloak's toggle -- the state
    # was already stealthy
    w, hero = _world()
    boots = _add(w, hero, _item(ObjType.ELVEN_BOOTS))
    assert "You walk very quietly." in _texts(dowear(w, "player", boots.id, _Rng()))
    cloak = _add(w, hero, _item(ObjType.ELVEN_CLOAK))
    assert "You move very quietly." not in _texts(dowear(w, "player", cloak.id, _Rng()))


def test_toggle_displacement_gate():
    w, hero = _world()
    cloak = _add(w, hero, _item(ObjType.CLOAK_OF_DISPLACEMENT))
    ev = dowear(w, "player", cloak.id, _Rng())
    assert (
        "You feel that monsters have difficulty pinpointing your location."
        in _texts(ev)
    )
    ev = dotakeoff(w, "player", cloak.id, _Rng())
    assert (
        "You feel that monsters no longer have difficulty pinpointing your location."
        in _texts(ev)
    )


def test_toggle_displacement_blind_silent():
    w, hero = _world()
    hero.blind = 5
    cloak = _add(w, hero, _item(ObjType.CLOAK_OF_DISPLACEMENT))
    ev = dowear(w, "player", cloak.id, _Rng())
    assert "pinpointing" not in " ".join(_texts(ev))


# ------------------------------------------------------------
# Boots
# ------------------------------------------------------------


def test_speed_boots_on_off():
    w, hero = _world()
    boots = _add(w, hero, _item(ObjType.SPEED_BOOTS))
    assert "You feel yourself speed up." in _texts(
        dowear(w, "player", boots.id, _Rng())
    )
    assert has_property(
        w, hero, __import__("core.objects", fromlist=["Prop"]).Prop.FAST
    )
    assert "You feel yourself slow down." in _texts(
        dotakeoff(w, "player", boots.id, _Rng())
    )


def test_speed_boots_silent_when_timed_fast():
    w, hero = _world()
    from core.props import set_timeout

    set_timeout(w, hero, Prop.FAST, 30)
    boots = _add(w, hero, _item(ObjType.SPEED_BOOTS))
    assert "You feel yourself speed up." not in _texts(
        dowear(w, "player", boots.id, _Rng())
    )


def test_fumble_boots_timer():
    w, hero = _world()
    boots = _add(w, hero, _item(ObjType.FUMBLE_BOOTS))
    dowear(w, "player", boots.id, _Rng(12))
    from core.objects import Prop

    assert timeout_left(w, hero, Prop.FUMBLING) == 12
    dotakeoff(w, "player", boots.id, _Rng())
    assert timeout_left(w, hero, Prop.FUMBLING) == 0


def test_fumble_boots_no_double_start():
    w, hero = _world()
    boots = _add(w, hero, _item(ObjType.FUMBLE_BOOTS))
    from core.objects import Prop

    from core.props import add_timeout

    add_timeout(w, hero, Prop.FUMBLING, 7)
    dowear(w, "player", boots.id, _Rng(20))
    # C's guard masks the TIMEOUT bits out: a live timed fumbling
    # does NOT block the don, and incr_itimeout ADDS the rnd(20)
    assert timeout_left(w, hero, Prop.FUMBLING) == 27


def test_fumble_boots_blocked_by_intrinsic_source():
    # C's HFumbling & ~TIMEOUT: an untimed (FROMOUTSIDE) fumbling
    # source blocks the boots' timed start entirely
    w, hero = _world()
    from core.objects import Prop

    you(hero).intrinsics.add(Prop.FUMBLING)
    boots = _add(w, hero, _item(ObjType.FUMBLE_BOOTS))
    dowear(w, "player", boots.id, _Rng(20))
    assert timeout_left(w, hero, Prop.FUMBLING) == 0


def test_levitation_boots_transition():
    w, hero = _world()
    boots = _add(w, hero, _item(ObjType.LEVITATION_BOOTS))
    assert "You suddenly start floating!" in _texts(
        dowear(w, "player", boots.id, _Rng())
    )
    assert "You descend to the floor." in _texts(
        dotakeoff(w, "player", boots.id, _Rng())
    )


def test_bare_boots_known_tail():
    w, hero = _world()
    boots = _add(w, hero, _item(ObjType.LOW_BOOTS))
    assert boots.known is False
    dowear(w, "player", boots.id, _Rng())
    assert boots.known is True


# ------------------------------------------------------------
# Cloak
# ------------------------------------------------------------


def test_invisibility_cloak_lines():
    w, hero = _world()
    cloak = _add(w, hero, _item(ObjType.CLOAK_OF_INVISIBILITY))
    assert "Suddenly you cannot see yourself." in _texts(
        dowear(w, "player", cloak.id, _Rng())
    )
    assert "Suddenly you can see yourself." in _texts(
        dotakeoff(w, "player", cloak.id, _Rng())
    )


def test_mummy_wrapping_line():
    w, hero = _world()
    from core.objects import Prop

    you(hero).intrinsics.add(Prop.INVIS)
    cloak = _add(w, hero, _item(ObjType.MUMMY_WRAPPING))
    assert "You can see yourself!" in _texts(dowear(w, "player", cloak.id, _Rng()))


def test_oilskin_fits_line():
    w, hero = _world()
    cloak = _add(w, hero, _item(ObjType.OILSKIN_CLOAK))
    ev = dowear(w, "player", cloak.id, _Rng())
    assert any("fits very tightly" in t for t in _texts(ev))


# ------------------------------------------------------------
# Helmet
# ------------------------------------------------------------


def test_fedora_luck_archeologist_only():
    from core.role import PM_ARCHEOLOGIST, ROLES

    w, hero = _world()
    w.hero_role = next(i for i, r in enumerate(ROLES) if r.mnum == PM_ARCHEOLOGIST)
    fedora = _add(w, hero, _item(ObjType.FEDORA))
    dowear(w, "player", fedora.id, _Rng())
    assert you(hero).uluck == 1
    dotakeoff(w, "player", fedora.id, _Rng())
    assert you(hero).uluck == 0


def test_fedora_no_luck_for_wizard():
    w, hero = _world()  # hero_role defaults to the Wizard
    fedora = _add(w, hero, _item(ObjType.FEDORA))
    dowear(w, "player", fedora.id, _Rng())
    assert you(hero).uluck == 0


def test_brilliance_and_dexterity_spe():
    w, hero = _world()
    helm = _add(w, hero, _item(ObjType.HELM_OF_BRILLIANCE, spe=2))
    dowear(w, "player", helm.id, _Rng())
    assert current_ability(hero, "int", w) == 17
    dotakeoff(w, "player", helm.id, _Rng())
    assert current_ability(hero, "int", w) == 15
    gloves = _add(w, hero, _item(ObjType.GAUNTLETS_OF_DEXTERITY, spe=3))
    dowear(w, "player", gloves.id, _Rng())
    assert current_ability(hero, "dex", w) == 15
    dotakeoff(w, "player", gloves.id, _Rng())
    assert current_ability(hero, "dex", w) == 12


def test_cornuthaum_cha_wizard():
    w, hero = _world()  # hero_role defaults to the Wizard
    hat = _add(w, hero, _item(ObjType.CORNUTHAUM))
    dowear(w, "player", hat.id, _Rng())
    assert current_ability(hero, "cha", w) == 13
    dotakeoff(w, "player", hat.id, _Rng())
    assert current_ability(hero, "cha", w) == 12


def test_cornuthaum_cha_non_wizard():
    from core.role import PM_BARBARIAN, ROLES

    w, hero = _world()
    w.hero_role = next(i for i, r in enumerate(ROLES) if r.mnum == PM_BARBARIAN)
    hat = _add(w, hero, _item(ObjType.CORNUTHAUM))
    dowear(w, "player", hat.id, _Rng())
    assert current_ability(hero, "cha", w) == 11


def test_dunce_cap_curses():
    w, hero = _world()
    cap = _add(w, hero, _item(ObjType.DUNCE_CAP))
    ev = dowear(w, "player", cap.id, _Rng())
    assert cap.cursed is True
    assert any("glows black" in t for t in _texts(ev))
    assert "You feel like sitting in a corner." in _texts(ev)


def test_dunce_cap_hallucination():
    w, hero = _world()
    hero.hallucinating = 10
    cap = _add(w, hero, _item(ObjType.DUNCE_CAP))
    assert "My brain hurts!" in _texts(dowear(w, "player", cap.id, _Rng()))


def test_power_gauntlets_discovery():
    w, hero = _world()
    gloves = _add(w, hero, _item(ObjType.GAUNTLETS_OF_POWER))
    dowear(w, "player", gloves.id, _Rng())
    # C's Gloves_on: makeknown + the !known tail -- both the type
    # and the item end up known
    assert gloves.known is True
    assert gloves.otyp in w.obj_tables.name_known


# ------------------------------------------------------------
# Armor / dragon scales / amulets
# ------------------------------------------------------------


def test_blue_dragon_scales_speed():
    w, hero = _world()
    scales = _add(w, hero, _item(ObjType.BLUE_DRAGON_SCALES))
    assert "You speed up." in _texts(dowear(w, "player", scales.id, _Rng()))
    assert "You slow down." in _texts(dotakeoff(w, "player", scales.id, _Rng()))


def test_dragon_armor_handling_direct():
    w, hero = _world()
    scales = _add(w, hero, _item(ObjType.BLUE_DRAGON_SCALE_MAIL))
    assert dragon_armor_handling(w, hero, scales, True) == [
        __import__("core.events", fromlist=["MessageEvent"]).MessageEvent(
            "You speed up."
        )
    ]
    assert dragon_armor_handling(w, hero, scales, False) == [
        __import__("core.events", fromlist=["MessageEvent"]).MessageEvent(
            "You slow down."
        )
    ]
    assert (
        dragon_armor_handling(
            w, hero, _add(w, hero, _item(ObjType.GRAY_DRAGON_SCALES)), True
        )
        == []
    )


def test_armor_gone_off():
    w, hero = _world()
    scales = _add(w, hero, _item(ObjType.BLUE_DRAGON_SCALES))
    dowear(w, "player", scales.id, _Rng())
    assert "You slow down." in _texts(Armor_gone(w, hero, scales, _Rng()))


def test_restful_sleep_timer():
    w, hero = _world()
    amul = _add(w, hero, _item(ObjType.AMULET_OF_RESTFUL_SLEEP))
    dowear(w, "player", amul.id, _Rng(10))  # rnd(98) = 10 -> newnap 12
    from core.objects import Prop

    assert timeout_left(w, hero, Prop.SLEEPY) == 12
    dotakeoff(w, "player", amul.id, _Rng())
    assert timeout_left(w, hero, Prop.SLEEPY) == 0


def test_guarding_discovery():
    from core.events import DiscoveryEvent
    from core.worn import Amulet_on

    w, hero = _world()
    amul = _item(ObjType.AMULET_OF_GUARDING)
    hero.inventory.append(amul)
    w.items[amul.id] = amul
    assert amul.otyp not in w.obj_tables.name_known
    ev = Amulet_on(w, hero, amul, _Rng())
    assert any(
        isinstance(e, DiscoveryEvent) and e.otyp == amul.otyp and e.mark_known
        for e in ev
    )


def test_flying_transition():
    w, hero = _world()
    amul = _add(w, hero, _item(ObjType.AMULET_OF_FLYING))
    assert "You are now in flight." in _texts(dowear(w, "player", amul.id, _Rng()))
    assert "You land." in _texts(dotakeoff(w, "player", amul.id, _Rng()))


def test_fingers_or_gloves():
    w, hero = _world()
    assert fingers_or_gloves(w, hero) == "fingers"
    gloves = _add(w, hero, _item(ObjType.LEATHER_GLOVES, owornmask=0))
    gloves.owornmask = 0x10
    assert fingers_or_gloves(w, hero) == "gloves"
    power = _add(w, hero, _item(ObjType.GAUNTLETS_OF_POWER))
    power.owornmask = 0x10
    # the first scan hit is still the leather gloves; both are "worn"
    # in this fixture -- the predicate reads the first match, so a
    # gauntlet-only hero answers "gauntlets"
    hero.inventory.remove(gloves)
    assert fingers_or_gloves(w, hero) == "gauntlets"


def test_welded_predicate():
    from core.worn import welded

    assert welded(_item(ObjType.DAGGER, cursed=True, owornmask=0x100)) is True
    assert welded(_item(ObjType.DAGGER, cursed=False, owornmask=0x100)) is False
    assert welded(None) is False


# ------------------------------------------------------------
# B2: the blindfold slot + the ring stealth / invisibility tails
# ------------------------------------------------------------


def test_blindfold_on_off_via_apply():
    from core.apply import doapply
    from core.objects import W_TOOL

    w, hero = _world()
    fold = _add(w, hero, _item(ObjType.BLINDFOLD))
    ev, spent = doapply(w, "player", fold.id)
    assert spent is True
    assert fold.owornmask & W_TOOL
    assert "You can't see any more." in _texts(ev)
    ev, spent = doapply(w, "player", fold.id)
    assert fold.owornmask & W_TOOL == 0
    assert "You can see again." in _texts(ev)


def test_lenses_doff_while_blind_from_potion_is_silent():
    # F5 / do_wear.c 1497-1530: C reads was_blind = Blind BEFORE the
    # slot clear.  Hero blind from a potion (the timed counter, NOT the
    # worn piece) removes LENSES -> Blind true, was_blind true, otyp ==
    # LENSES -> C prints NOTHING about vision.  The pre-fix port printed
    # "You can't see anything now!" (its LENSES branch fired exactly in
    # C's silent case); dropping the was_blind capture re-opens that bug.
    from core.apply import doapply
    from core.objects import W_TOOL

    w, hero = _world()
    hero.blind = 5  # potion blindness: the timed counter
    # worn state first (the _add fixture does not set owornmask): the
    # hero already WEARS the lenses -- the potion blinded him, he did
    # not put the lenses on for the blindness.
    lenses = _add(w, hero, _item(ObjType.LENSES))
    doapply(w, "player", lenses.id)  # on: no blindness line for LENSES
    assert lenses.owornmask & W_TOOL
    # the timed potion blindness survives the don -- it is a different
    # source from the (non-blinding) lenses.
    ev, spent = doapply(w, "player", lenses.id)  # off while potion-blind
    assert spent is True
    assert lenses.owornmask & W_TOOL == 0
    assert hero.blind == 5  # the potion blindness is untouched
    assert "You can't see anything now!" not in _texts(ev)
    assert "You can see again." not in _texts(ev)
    assert "You still cannot see." not in _texts(ev)


def test_blindfold_doff_while_blind_from_potion_sees_again():
    # F5 / do_wear.c 1525-1529: was_blind true (the timed counter),
    # blind false after the clear -> "You can see again."
    from core.apply import doapply
    from core.objects import W_TOOL

    w, hero = _world()
    hero.blind = 5  # potion blindness: the timed counter
    fold = _add(w, hero, _item(ObjType.BLINDFOLD))
    ev, spent = doapply(w, "player", fold.id)  # on: the blindfold blinds
    assert fold.owornmask & W_TOOL
    ev, spent = doapply(w, "player", fold.id)  # off
    assert fold.owornmask & W_TOOL == 0
    # the timed potion blindness SURVIVES the blindfold doff (it is a
    # different source), so C stays blind -- but was_blind was true and
    # blind_now is true -> the "still cannot see" arm is LENSES-only:
    # a blindfold doff says "You still cannot see."
    assert hero.blind == 5
    assert "You still cannot see." in _texts(ev)


def test_lenses_on_off_no_blindness():
    from core.apply import doapply
    from core.objects import W_TOOL

    w, hero = _world()
    lenses = _add(w, hero, _item(ObjType.LENSES))
    ev, spent = doapply(w, "player", lenses.id)
    assert lenses.owornmask & W_TOOL
    assert "You can't see any more." not in _texts(ev)
    ev, spent = doapply(w, "player", lenses.id)
    assert lenses.owornmask & W_TOOL == 0


def test_blindfold_refuses_second_eyewear():
    from core.apply import doapply

    w, hero = _world()
    _add(w, hero, _item(ObjType.BLINDFOLD))
    lenses = _add(w, hero, _item(ObjType.LENSES))
    doapply(w, "player", _add(w, hero, _item(ObjType.BLINDFOLD)).id)
    ev, spent = doapply(w, "player", lenses.id)
    assert spent is False
    assert "You are already wearing a blindfold." in _texts(ev)


def test_cursed_blindfold_refuses_doff():
    from core.apply import doapply

    w, hero = _world()
    fold = _add(w, hero, _item(ObjType.BLINDFOLD, cursed=True))
    doapply(w, "player", fold.id)
    ev, spent = doapply(w, "player", fold.id)
    assert spent is False
    assert "You can't. It is cursed." in _texts(ev)


def test_blindfold_dowear_direct():
    from core.objects import W_TOOL

    w, hero = _world()
    fold = _add(w, hero, _item(ObjType.BLINDFOLD))
    dowear(w, "player", fold.id, _Rng())
    assert fold.owornmask & W_TOOL
    dotakeoff(w, "player", fold.id, _Rng())


def test_ring_of_stealth_toggle():
    from core.rings import ring_on, ring_off
    from core.objects import ObjType as _OT

    w, hero = _world()
    ring = _add(w, hero, _item(_OT.RIN_STEALTH))
    ring.owornmask = 0x20000
    assert "You move very quietly." in _texts(ring_on(w, hero, ring))
    ring.owornmask = 0
    assert "Sure are noisy." in _texts(ring_off(w, hero, ring))


def test_ring_of_invisibility_transparent():
    from core.rings import ring_on, ring_off

    w, hero = _world()
    ring = _add(w, hero, _item(ObjType.RIN_INVISIBILITY))
    ring.owornmask = 0x20000
    assert "Suddenly you are transparent, but there!" in _texts(ring_on(w, hero, ring))
    ring.owornmask = 0
    assert "Your body seems to unfade.." in _texts(ring_off(w, hero, ring))


def test_ring_of_see_invisible_while_invisible():
    from core.objects import Prop
    from core.props import has_property
    from core.rings import ring_on

    w, hero = _world()
    invis = _add(w, hero, _item(ObjType.RIN_INVISIBILITY))
    invis.owornmask = 0x20000
    assert has_property(w, hero, Prop.INVIS)
    ring = _add(w, hero, _item(ObjType.RIN_SEE_INVISIBLE))
    ring.owornmask = 0x40000
    assert "Suddenly you are transparent, but there!" in _texts(ring_on(w, hero, ring))
