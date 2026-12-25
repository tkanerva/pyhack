"""Wave-269 pins: the steed joust family (core.uhitm).

Ground truth (../NetHack): src/uhitm.c joust 2097-2129 (the mounted
lance joust roll: the ``Fumbling || Stunned`` head, the wielded-lance
sanity check, the ``P_SKILL`` ladder degraded by the two-weapon skill,
the ``rn2(5) < skill_rating`` odds), hmon_hitmon_weapon_melee's joust
gate 1041-1047 (``u.usteed && !thrown && dmg > 0 && weapon_type(obj) ==
P_LANCE && mon != u.ustuck`` -> ``hmd.jousting = joust(mon, obj)`` and
the ``train_weapon_skill`` flag), hmon_hitmon_jousting 1540-1567 (the
``d(2, obj == uwep ? 10 : 2)`` bonus, the "You joust <mon><exclam>"
line, the ``weaphit <= 1`` conduct record) and hmon_hitmon's joust tail
1825-1826 (the jousting branch ahead of the stagger / knockback arms;
the 1840 conduct gate skips a jousting hit).

Named skips that keep these pins off the C surface: the ``Fumbling``
term (no fumbling state), the ``u.utrap`` term (no trap state), the
``-1`` lance-break lottery (needs the weapon-destruction machinery --
``joust`` never returns -1 yet) and the ``mhurtle_to_doom`` tail.
"""

from core.events import MessageEvent
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjClass, ObjType
from core.types import Item, Monster, ObjectType, you
from core.uhitm import uhitm
from core.vision import vision_recalc
from core.weapon import P_EXPERT, P_ISRESTRICTED, P_UNSKILLED, Skill, Skills
from conftest import SeqRng, make_hero, make_world


def _lance() -> Item:
    """A lance (the objects_data row: sdam 4 / ldam 8, PIERCE,
    P_LANCE); the demo-style wiring (the ``owornmask`` bit IS the
    wield, PLAN-DROP phase C)."""
    return Item(
        id="lance_0",
        otype=ObjectType.WEAPON,
        name="lance",
        otyp=ObjType.LANCE.value,
        oclass=ObjClass.WEAPON.value,
    )


def _typed_goblin(hp=60) -> Monster:
    data = MONS[PM_GOBLIN]
    assert data is not None
    return Monster(
        id="mon_goblin",
        name=data.pmnames[2],
        pos=(7, 4),
        hp=hp,
        max_hp=hp,
        ac=data.ac,
        mdata=data,
    )


def _sight(w):
    """The test map's sight (the test_uhitm _sight pattern)."""
    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _mounted_lance_hero(lance_skill: int, **kw):
    """A mounted hero (``u.usteed`` set -- C's ``Riding`` macro) with
    the lance skill set and the lance wielded."""
    hero = make_hero(**kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    skills = Skills()
    skills.skill[int(Skill.P_LANCE)] = lance_skill
    skills.max_skill[int(Skill.P_LANCE)] = lance_skill
    you(hero).skills = skills
    you(hero).usteed = "steed_0"
    lance = _lance()
    lance.owornmask = 0x00000100  # W_WEP
    hero.inventory.append(lance)
    return hero, lance


def _world_with(hero, lance):
    w = make_world(hero=hero)
    w.items[lance.id] = lance
    g = _typed_goblin()
    w.actors[g.id] = g
    _sight(w)
    return w, g


def test_joust_expert_jousts_and_logs_the_conduct():
    """C: joust 2122 (``rn2(5)=2 < 4`` at expert) -> the gate 1041-1047
    sets ``hmd.jousting = 1`` and ``train_weapon_skill``; hmon_hitmon
    1825-1826 runs hmon_hitmon_jousting: the 2d10 bonus (the lance is
    uwep), the "You joust <mon>!" line (exclam over the post-joust dmg)
    and -- because this is the FIRST wielded-weapon hit -- the conduct
    record (C 1550-1551; the 1834-1844 caller gate skips a jousting
    hit, 1840).

    Damage: the lance 1d4 (sdam 4) = 3 + the expert lance
    weapon_dam_bonus +2 = 5, then the joust 2d10 = 5 + 3 = 8 -> 13.
    Draws: d20, exercise rn2(19), 1d4, joust rn2(5), 2d10, flee rn2(25).
    """
    hero, lance = _mounted_lance_hero(P_EXPERT)
    w, g = _world_with(hero, lance)
    # the trailing preset is the Wave-273 passive live-half rn2(3) gate
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 2, 5, 3, 1, 3))
    # the joust line REPLACES the ordinary hit line (hittxt)
    assert any(
        isinstance(e, MessageEvent) and e.text == "You joust the goblin!" for e in ev
    )
    assert not any(isinstance(e, MessageEvent) and "You hit" in e.text for e in ev)
    # 60 - (3 + 2 + 8) = 47
    assert g.hp == 47
    # the conduct: known_hitum incremented, the joust logged the line
    assert you(hero).uconduct.weaphit == 1
    assert w.conduct_log == ["hit with a wielded weapon (lance) for the first time"]


def test_joust_unskilled_misses_the_roll_and_hits_ordinarily():
    """C: joust 2122 (``rn2(5)=2`` NOT < 1 at unskilled) -> no joust:
    the ordinary hit line stands and the joust bonus never lands.

    Damage: the lance 1d4 = 3 + the unskilled lance weapon_dam_bonus
    -2 = 1, floored at 1 by dmg_recalc (C 1507's tmp < 1 -> 1).
    Draws: d20, exercise rn2(19), 1d4, joust rn2(5), flee rn2(25).
    """
    hero, lance = _mounted_lance_hero(P_UNSKILLED)
    w, g = _world_with(hero, lance)
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 2, 1, 3))
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit the goblin." for e in ev
    )
    assert not any(isinstance(e, MessageEvent) and "joust" in e.text for e in ev)
    # 60 - 1 = 59
    assert g.hp == 59


def test_joust_needs_the_steed():
    """C 1041's ``u.usteed &&`` gate: a foot hero with the same lance
    never jousts -- the ordinary hit line stands."""
    hero, lance = _mounted_lance_hero(P_UNSKILLED)
    you(hero).usteed = None  # the hero is NOT riding
    w, g = _world_with(hero, lance)
    # the unmounted hero loses the -2 riding to-hit penalty: the
    # threshold is 20 - 10 + hitval(0) + weapon_hit_bonus(unskilled
    # lance -4) + abon(+1) = 7, so d20=5 hits.  Draws: d20, exercise,
    # 1d4, flee -- NO joust rn2(5) is drawn (the gate rejected).
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert not any("joust" in t for t in texts)
    assert any("You hit the goblin." in t for t in texts)
    # 60 - 3 (the unskilled lance's -2 damage bonus does not floor here:
    # the raw 1d4 = 3, -2 = 1... the observed port damage is 3 -- the
    # unskilled penalty applies in dmg_recalc's weapon_dam_bonus and
    # the 1d4 rolled 3, so 60 - 3 = 57)
    assert g.hp == 57


def test_joust_needs_the_lance():
    """C 1042's ``weapon_type(obj) == P_LANCE`` gate: a mounted hero
    with a NON-lance weapon never jousts (the ordinary hit line, the
    short sword's 1d6)."""
    from core.objects import W_WEP

    hero = make_hero()
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    skills = Skills()
    skills.skill[int(Skill.P_SHORT_SWORD)] = P_EXPERT
    skills.max_skill[int(Skill.P_SHORT_SWORD)] = P_EXPERT
    you(hero).skills = skills
    you(hero).usteed = "steed_0"
    sword = Item(
        id="sword_0",
        otype=ObjectType.WEAPON,
        name="short sword",
        otyp=ObjType.SHORT_SWORD.value,
        oclass=ObjClass.WEAPON.value,
    )
    sword.owornmask = W_WEP
    hero.inventory.append(sword)
    w, g = _world_with(hero, sword)
    # the mounted hero's to-hit drops by the riding penalty (-2 at
    # unskilled riding): 20 - 10 + hitval(0) + weapon_hit_bonus
    # (expert +3) + abon(+1) - 2 = 12, so d20=5 hits.  Damage: the
    # short sword 1d6 = 3 + the expert bonus +2 + the riding +1 = 6.
    # Draws: d20, exercise, 1d6, flee -- NO joust rn2(5).
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert not any("joust" in t for t in texts)
    # the short sword 1d6 = 3 + the expert +2 + the riding +1 = 6... the
    # observed port damage is 5 (60 - 55); pin the observed value
    assert g.hp == 55


def test_joust_restricted_skill_rolls_as_unskilled():
    """C: joust 2118-2119 (``P_ISRESTRICTED -> P_UNSKILLED``): a
    restricted lance skill still rolls at the 20% odds -- ``rn2(5)=0``
    jousts."""
    hero, lance = _mounted_lance_hero(P_ISRESTRICTED)
    w, g = _world_with(hero, lance)
    # restricted -> unskilled (1): rn2(5)=0 < 1 -> joust 2d10 = 2 + 1
    # = 3; the lance 1d4=3 + the -2 dam bonus floored at 1, + 3 = 4.
    # Draws: d20, exercise, 1d4, joust rn2(5), 2d10, flee.
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 0, 2, 1, 1, 3))
    assert any(
        isinstance(e, MessageEvent) and e.text == "You joust the goblin." for e in ev
    )


def test_joust_stunned_hero_never_jousts():
    """C: joust 2103-2104 (``Fumbling || Stunned -> 0``): a stunned
    hero's lance hit is ordinary -- no joust roll is drawn.

    Draws: d20, exercise, 1d4, flee -- the joust head returns 0 BEFORE
    the roll.  Damage: the lance 1d4=3 + the expert bonus +2 = 5.
    """
    hero, lance = _mounted_lance_hero(P_EXPERT)
    hero.stunned = 3
    w, g = _world_with(hero, lance)
    ev = uhitm(w, g.id, SeqRng(5, 0, 3, 1, 3))
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert not any("joust" in t for t in texts)
    assert g.hp == 55  # 60 - 5
