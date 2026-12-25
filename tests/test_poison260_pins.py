"""Wave 260 pins -- the opoisoned state + the hero poison cluster.

C's ground truth: uhitm.c's hmon_hitmon_weapon_melee poison gates
(1048-1066), hmon_hitmon_poison (1509-1538) and the hmon_hitmon poison
message tails (1887-1921), over the new ``Item.opoisoned`` field, the
makemon orcish arrow (makemon.c 155-156) and the u_init kit clear
(u_init.c 1224-1225).

IMPORTANT C fact (why the pipeline pins drive ``_hmon_hitmon`` with
``thrown=HMON_THROWN`` and not ``uhitm()``): C's poison gate lives
INSIDE the ``hmd->thrown == HMON_THROWN && (is_ammo || is_missile)``
arm (uhitm.c 1048-1063) -- a MELEE weapon hit never sets ispoisoned,
so a hero swinging a poisoned dagger in melee does NOT poison in
NetHack.  The port mirrors that exactly.  The public ``uhitm()`` entry
always passes HMON_MELEE (``_known_hitum`` -> ``_hmon(..., HMON_MELEE)``),
and ``throw.py``'s thitmonst emits its own events and never calls hmon
-- so no PUBLIC entry reaches the poison gate yet (the throwing-wave
integration, noted in HANDOFF.md).  The pins therefore drive the real
``_hmon_hitmon`` generator through ``core.rules.run_effects`` with the
same arguments C's hmon_hitmon caller would pass on a thrown hit; the
world state, the event stream and the choke points are all real.

Draw budget: EVERY draw of the pipeline rides ONE ``randint`` stream
(``uhitm._RngLike`` adapts the weapon code's rnd/rn2/d to the runtime
rng's ``randint``), so the pins budget in C's order:
  - the melee arm: dmgval's weapon die;
  - the thrown ammo arm: dmgval's 1d6 (the ranged dispatch), then the
    consume lottery's ``rn2(nopoison)`` (owt 1 -> nopoison 10), then
    the ``rn2(10)`` poison roll, then the ``rnd(6)`` bonus on the
    non-deadly arm;
  - a KILL inside ``apply_damage`` spends its own death draws AFTER
    the producer's stream (the driver's pump), so the budget must not
    assume them.
"""

import dataclasses

from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjClass, ObjType, W_WEP
from core.role import PM_ELF, PM_SAMURAI, RACES, ROLES
from core.rules import run_effects
from core.types import Item, ObjectType, Monster, you
from core.uhitm import HMON_THROWN, _hmon_hitmon
from core.weapon import P_SKILLED, Skill, Skills
from conftest import SeqRng, make_hero, make_world


def _typed(pm: int, pos=(7, 4), hp=8, **kw) -> Monster:
    """The test_uhitm _typed shape (a monster wired to its species row)."""
    data = MONS[pm]
    assert data is not None
    return Monster(
        id=f"mon_{pm}",
        name=data.pmnames[2],
        pos=pos,
        hp=hp,
        max_hp=hp,
        ac=data.ac,
        mdata=data,
        **kw,
    )


def _sight(w):
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _arrow(poisoned: bool = True, name: str = "arrow") -> Item:
    """A hand-built arrow (the real OBJECTS row: ammo, P_BOW skill,
    1d6 small die).  ``owt`` is the TABLE unit weight (1) -- C's
    ``mksobj`` sets it; a hand-built item must set it too or the
    consume lottery's ``nopoison`` reads the default 0."""
    return Item(
        id="arrow_0",
        otype=ObjectType.WEAPON,
        name=name,
        otyp=ObjType.ARROW.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=poisoned,
        owt=1,
    )


def _bow() -> Item:
    """A hand-built bow (the real OBJECTS row: launcher, P_BOW)."""
    return Item(
        id="bow_0",
        otype=ObjectType.WEAPON,
        name="bow",
        otyp=ObjType.BOW.value,
        oclass=ObjClass.WEAPON.value,
        owt=30,
    )


def _skilled_hero(skill: int) -> Monster:
    """The demo wiring shape (test_uhitm._hero_with_sword): ulevel 1 /
    str 12 / dex 12, P_SKILLED in ``skill``."""
    hero = make_hero()
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    skills = Skills()
    skills.skill[int(skill)] = P_SKILLED
    skills.max_skill[int(skill)] = P_SKILLED
    you(hero).skills = skills
    return hero


def _wield(hero: Monster, item: Item) -> None:
    item.owornmask = W_WEP
    hero.inventory.append(item)


def _drive(w, hero, mon, obj, thrown, rng):
    """Run the real hmon_hitmon pipeline through the choke points (the
    uhitm() driver shape, minus the to-hit roll -- C's hmon_hitmon
    receives the rolled dieroll)."""
    events = []
    gen = _hmon_hitmon(w, hero, mon, obj, thrown, 5, 0, rng, events)
    _value, applied = run_effects(w, gen, rng)
    return applied


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _damage(events):
    return [e for e in events if isinstance(e, DamageEvent)]


# ------------------------------------------------------------
# the thrown-hit poison application (hmon_hitmon_poison, C 1509-1538)
# ------------------------------------------------------------


def test_thrown_poisoned_arrow_deals_poison_damage():
    """C 1061-1062 + 1534-1537: the thrown poisoned arrow sets
    ispoisoned; the rn2(10) non-zero arm lands the 1d6 poison bonus on
    top of the weapon damage.  Budget: the arrow's 1d6 weapon die, the
    consume rn2(10) = 5 (not consumed), the poison rn2(10) = 5 (not
    deadly), the rnd(6) bonus."""
    hero = _skilled_hero(Skill.P_BOW)
    bow = _bow()
    arrow = _arrow()
    _wield(hero, bow)
    w = make_world(hero=hero)
    w.items[bow.id] = bow
    w.items[arrow.id] = arrow
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    rng = SeqRng(1, 5, 5, 4)
    ev = _drive(w, hero, g, arrow, HMON_THROWN, rng)
    texts = _texts(ev)
    # RE-GROUNDED by Wave 262: the thrown hit line is C's now
    # (_hmon_hitmon_msg_hit's thrown arm): "The arrow hits the goblin!"
    # (the missile is the subject; the exclam is C's -- "!" above 4)
    assert any("hits the goblin" in t for t in texts)
    de = _damage(ev)
    assert len(de) == 1
    # the arrow 1d6 -> 1 + the P_SKILLED weapon_dam_bonus +1 + the
    # poison 1d6 -> 4 = 6
    assert de[0].amount == 6
    # the consume lottery ran on the arrow (owt 1 -> nopoison 10)
    assert arrow.opoisoned is True


def test_thrown_poisoned_arrow_kill_is_poiskilled():
    """C 1536-1537 + 1899-1903: the rn2(10) zero arm -- poiskilled; the
    "The poison was deadly..." line, then the death (the kill rides the
    DamageEvent / apply_damage, topped up to the monster's hp)."""
    hero = _skilled_hero(Skill.P_BOW)
    bow = _bow()
    arrow = _arrow()
    _wield(hero, bow)
    w = make_world(hero=hero)
    w.items[bow.id] = bow
    w.items[arrow.id] = arrow
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    # the 1d6 weapon die; consume rn2(10) = 5 (kept); poison rn2(10) =
    # 0 -> poiskilled -- the deadly line, then the death (the top-up
    # kill rides the DamageEvent; the death-hook draws ride the driver's
    # pump AFTER the producer's stream, so the budget stops here)
    rng = SeqRng(1, 5, 0)
    ev = _drive(w, hero, g, arrow, HMON_THROWN, rng)
    texts = _texts(ev)
    assert "The poison was deadly..." in texts
    assert not g.alive


def test_resists_poison_monster_gets_the_needpoismsg_line():
    """C 1532-1533: resists_poison -> needpoismsg; the tail (C 1897-1898)
    speaks "The poison doesn't seem to affect <mon>." and NO poison
    roll is spent (the stream stops after the consume lottery)."""
    from core.monst_defs import MR

    hero = _skilled_hero(Skill.P_BOW)
    bow = _bow()
    arrow = _arrow()
    _wield(hero, bow)
    w = make_world(hero=hero)
    w.items[bow.id] = bow
    w.items[arrow.id] = arrow
    goblin_row = MONS[PM_GOBLIN]
    assert goblin_row is not None
    resistant = dataclasses.replace(
        goblin_row, mresists=goblin_row.mresists | MR.POISON
    )
    g = Monster(
        id="mon_resist",
        name=resistant.pmnames[2],
        pos=(7, 4),
        hp=50,
        max_hp=50,
        ac=resistant.ac,
        mdata=resistant,
    )
    w.actors[g.id] = g
    _sight(w)
    rng = SeqRng(1, 5)  # the arrow's 1d6 + the consume lottery only
    ev = _drive(w, hero, g, arrow, HMON_THROWN, rng)
    texts = _texts(ev)
    assert "The poison doesn't seem to affect the goblin." in texts
    de = _damage(ev)
    assert len(de) == 1
    # the arrow's 1d6 weapon damage only -- no poison top-up
    assert de[0].amount <= 6


def test_consume_roll_clears_opoisoned_and_speaks_the_tail():
    """C 1526-1531 + 1919-1921: the consume roll (!rn2(nopoison)) clears
    obj.opoisoned and defers the "no longer poisoned" line; the tail
    speaks "Your <name> is no longer poisoned." (vtense)."""
    hero = _skilled_hero(Skill.P_BOW)
    bow = _bow()
    arrow = _arrow()
    _wield(hero, bow)
    w = make_world(hero=hero)
    w.items[bow.id] = bow
    w.items[arrow.id] = arrow
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    # the 1d6 weapon die; consume rn2(10) = 0 -> CLEARS opoisoned;
    # poison rn2(10) = 5 -> rnd(6) = 4
    rng = SeqRng(1, 0, 5, 4)
    ev = _drive(w, hero, g, arrow, HMON_THROWN, rng)
    assert arrow.opoisoned is False
    texts = _texts(ev)
    assert "Your arrow is no longer poisoned." in texts


def test_heavy_weapon_keeps_its_poison_longer():
    """C 1510-1513: nopoison = max(10 - owt//10, 2) -- the consume
    lottery's WIDTH is the weapon weight; a heavy weapon's lottery is
    narrow, so the same consume preset clears a light weapon but not a
    heavy one (the width is what the lottery reads)."""
    hero = _skilled_hero(Skill.P_BOW)
    bow = _bow()
    light = _arrow()
    heavy = _arrow()
    heavy.id = "arrow_1"
    heavy.owt = 80  # nopoison = max(10 - 8, 2) = 2
    light.owt = 0  # nopoison = 10
    _wield(hero, bow)
    w = make_world(hero=hero)
    w.items[bow.id] = bow
    w.items[light.id] = light
    w.items[heavy.id] = heavy
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    # the 1d6 weapon die; consume preset 1: 1 % 2 = 1 (heavy, kept),
    # then the poison roll + the bonus
    rng = SeqRng(1, 1, 5, 4)
    _drive(w, hero, g, heavy, HMON_THROWN, rng)
    assert heavy.opoisoned is True
    # consume preset 0: 0 % 10 = 0 (light, CLEARED)
    rng = SeqRng(1, 0, 5, 4)
    _drive(w, hero, g, light, HMON_THROWN, rng)
    assert light.opoisoned is False


def test_samurai_loses_alignment_using_a_poisoned_weapon():
    """C 1519-1521: the samurai arm -- "You dishonorably use a poisoned
    weapon!" + adjalign(-sgn(ualign.type))."""
    from core.monst_defs import A_LAWFUL

    hero = _skilled_hero(Skill.P_BOW)
    w = make_world(hero=hero)
    w.hero_role = next(i for i, r in enumerate(ROLES) if r.mnum == PM_SAMURAI)
    w.hero_align = A_LAWFUL
    bow = _bow()
    arrow = _arrow()
    _wield(hero, bow)
    w.items[bow.id] = bow
    w.items[arrow.id] = arrow
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    record_before = you(hero).ualign_record
    # the 1d6 weapon die; consume rn2(10) = 5; poison rn2(10) = 5 -> rnd(6) = 4
    rng = SeqRng(1, 5, 5, 4)
    ev = _drive(w, hero, g, arrow, HMON_THROWN, rng)
    texts = _texts(ev)
    assert "You dishonorably use a poisoned weapon!" in texts
    # adjalign(-1): the record drops by 1 (lawful: sgn(+1) = 1)
    assert you(hero).ualign_record == record_before - 1


def test_lawful_coward_arm():
    """C 1522-1525: the lawful-coward arm -- the "evil coward" feel line
    + adjalign(-1) (the record starts at 0, > -10)."""
    from core.monst_defs import A_LAWFUL

    hero = _skilled_hero(Skill.P_BOW)
    w = make_world(hero=hero)
    w.hero_align = A_LAWFUL
    bow = _bow()
    arrow = _arrow()
    _wield(hero, bow)
    w.items[bow.id] = bow
    w.items[arrow.id] = arrow
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    record_before = you(hero).ualign_record
    rng = SeqRng(1, 5, 5, 4)
    ev = _drive(w, hero, g, arrow, HMON_THROWN, rng)
    texts = _texts(ev)
    assert "You feel like an evil coward for using a poisoned weapon." in texts
    assert you(hero).ualign_record == record_before - 1


# ------------------------------------------------------------
# the melee poison gates (C 1048-1066)
# ------------------------------------------------------------


def test_melee_hit_never_poisons():
    """C 1048's gate: the poison arm is inside ``thrown == HMON_THROWN``
    -- a MELEE hit with a poisoned, poisonable weapon does NOT set
    ispoisoned and spends NO poison draw (the hmon_hitmon_poison
    lottery never runs)."""
    hero = _skilled_hero(Skill.P_DAGGER)
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=True,  # hand-set: the melee gate must still refuse it
    )
    _wield(hero, dagger)
    w = make_world(hero=hero)
    w.items[dagger.id] = dagger
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    # the dagger's 1d4 weapon damage + the P_SKILLED weapon_dam_bonus
    # +1; NO poison draw is spent (the stream stops after the die)
    rng = SeqRng(3)
    ev = _drive(w, hero, g, dagger, 0, rng)
    texts = _texts(ev)
    # RE-GROUNDED by Wave 262: this arm drives thrown=0 (HMON_MELEE),
    # so the hit line is the MELEE arm's (uhitm.c 1649-1660): "You hit
    # the goblin." -- the melee gate still refuses the poison
    assert any("hit the goblin" in t for t in texts)
    assert dagger.opoisoned is True
    de = _damage(ev)
    assert len(de) == 1
    assert de[0].amount == 4


def test_non_poisonable_weapon_never_poisons():
    """C 1061: the is_poisonable gate -- a short sword is NOT poisonable
    (its skill is outside the shuriken..bow band), so even a hand-set
    opoisoned thrown hit never reaches ispoisoned."""
    hero = _skilled_hero(Skill.P_SHORT_SWORD)
    sword = Item(
        id="sword_0",
        otype=ObjectType.WEAPON,
        name="short sword",
        otyp=ObjType.SHORT_SWORD.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=True,  # hand-set: the gate must still refuse it
    )
    _wield(hero, sword)
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    # a thrown short sword: not ammo / missile -> the poison gate is
    # skipped; no poison draw.  (The 1d6 die is the ranged-weapon
    # path's -- a thrown non-ammo weapon goes through weapon_ranged;
    # the P_SKILLED short-sword bonus +1 rides on top.)
    rng = SeqRng(3)
    ev = _drive(w, hero, g, sword, HMON_THROWN, rng)
    de = _damage(ev)
    assert len(de) == 1
    assert de[0].amount == 4
    assert sword.opoisoned is True  # untouched


def test_permapoisoned_gate_shape_is_live():
    """C 1064-1066: the permapoisoned(obj) && dieroll <= 5 gate.  The
    port's permapoisoned() is the Grimtooth artifact read (dead -- no
    artifacts), so the gate never fires; this pin locks the SHAPE: a
    plain weapon with a low dieroll does NOT poison (the gate is
    reachable but answers False)."""
    hero = _skilled_hero(Skill.P_DAGGER)
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=False,
    )
    _wield(hero, dagger)
    w = make_world(hero=hero)
    w.items[dagger.id] = dagger
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    # dieroll 5 (<= 5): the permapoisoned arm is the ONLY poison gate
    # left for a non-ammo weapon, and it answers False -> no poison
    rng = SeqRng(3)
    ev = _drive(w, hero, g, dagger, HMON_THROWN, rng)
    texts = _texts(ev)
    # RE-GROUNDED by Wave 262: C's thrown hit line (the missile is the
    # subject, uhitm.c 1646-1647)
    assert any("hits the goblin" in t for t in texts)
    assert "poison" not in " ".join(texts).lower()


# ------------------------------------------------------------
# the genesis + kit writers (mkobj / makemon / u_init)
# ------------------------------------------------------------


def test_makemon_orcish_arrow_is_poisoned():
    """C makemon.c 155-156: m_initthrow's orcish arrow carries the
    poison."""
    from core.makemon import initthrow
    from core.rnd import Rng

    w = make_world()
    mon = Monster(id="orc_0", name="orc", pos=(7, 4), hp=10, max_hp=10, ac=6)
    w.actors[mon.id] = mon

    initthrow(w, Rng(b"orc-arrow:1"), mon, int(ObjType.ORCISH_ARROW.value), 3)
    arrows = [it for it in w.items.values() if it.carrier == mon.id]
    assert arrows and all(it.opoisoned for it in arrows)


def test_mkobj_genesis_roll_is_spent_on_poisonable_weapons():
    """C mkobj.c 886-887, LIVE with Wave 261 (the throwing wave --
    this pin re-grounds the Wave-260 deferral): a freshly generated
    POISONABLE weapon (an arrow -- the shuriken..bow skill band; a
    dagger's positive subtyp is OUTSIDE the band and short-circuits
    C's &&, so the roll is never spent on one) carries the genesis
    coat when the 1-in-100 draw lands, and the roll is SPENT on every
    poisonable weapon (the draw stream gains the one rn2(100) at C's
    position -- a counting rng proves it, since the 1-in-100 opoisoned
    scan alone would miss it).  The CountingRng's 0 answer is C's
    ``!rn2(100)`` hit, so the arrow carries the coat."""
    from core.mkobj import mksobj

    class CountingRng:
        """Counts every draw (the deferral tripwire: the genesis roll
        would add one rn2(100) per poisonable weapon)."""

        def __init__(self):
            self.draws = 0

        def _draw(self):
            self.draws += 1
            return 0

        def rn1(self, x, y):
            return self._draw()

        def rn2(self, x):
            return self._draw()

        def rne(self, x, y):
            # C rne: the loop spends one rn2(x) per step up to
            # max(5, ulevel//3); the CountingRng's 0 keeps the loop
            # running (4 loop draws for the hero's ulevel 1)
            for _ in range(4):
                self._draw()
            return 0

        def rnd(self, x):
            return self._draw() + 1

    w = make_world()
    rng = CountingRng()
    item = mksobj(w, rng, int(ObjType.ARROW.value))
    assert item.opoisoned is True
    # the C stream: the multigen quan roll (rn1), the BUC ladder
    # (rn2(11) = 0 -> the first arm: rne's loop draws + the bless coin
    # rn2(2)) = 9 draws, THEN the genesis rn2(100) = 10 draws
    assert (
        rng.draws == 10
    ), f"the genesis roll is missing from the stream ({rng.draws} draws)"


def test_u_init_kit_clear_keeps_a_chaotic_heroes_poison():
    """C u_init.c 1224-1225: a non-chaotic hero's kit starts clean --
    the opoisoned clear.  The chaotic hero keeps the coat (the field
    and its gate are live; the kit itself needs newgame)."""
    from core.monst_defs import A_CHAOTIC, A_NEUTRAL
    from core.rnd import Rng
    from core.u_init import UNDEF_BLESS, UNDEF_SPE, TrObj, ini_inv_adjust_obj

    w = make_world()
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=True,
    )
    trop = TrObj(
        trotyp=int(ObjType.DAGGER.value),
        trspe=UNDEF_SPE,
        trclass=int(ObjClass.WEAPON),
        trquan_min=1,
        trquan_max=1,
        trbless=UNDEF_BLESS,
    )
    w.hero_align = A_NEUTRAL
    ini_inv_adjust_obj(w, Rng(b"kit:1"), trop, dagger)
    assert dagger.opoisoned is False

    dagger.opoisoned = True
    w.hero_align = A_CHAOTIC
    ini_inv_adjust_obj(w, Rng(b"kit:2"), trop, dagger)
    assert dagger.opoisoned is True


def test_samurai_race_ya_yumi_bonus_arm_is_live():
    """C 1053-1055: a Samurai with the YA (dwarvish mattock) + the
    YUMI (long bow) takes +1 damage on the thrown hit (the samurai arm
    of the poison-gate block's racial bonus).  Budget: the YA's 1d6
    weapon die, the consume rn2(10) = 5, the poison rn2(10) = 5 ->
    rnd(6) = 4; 1 + 1 (racial) + 4 (poison) = 6 (the YA is not
    poisonable-banded for the dam bonus, so no skill bonus)."""
    from core.role import PM_SAMURAI, ROLES

    hero = _skilled_hero(Skill.P_BOW)
    w = make_world(hero=hero)
    w.hero_role = next(i for i, r in enumerate(ROLES) if r.mnum == PM_SAMURAI)
    ya = Item(
        id="arrow_0",
        otype=ObjectType.WEAPON,
        name="dwarvish mattock",
        otyp=ObjType.YA.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=True,
        owt=1,
    )
    yumi = Item(
        id="bow_0",
        otype=ObjectType.WEAPON,
        name="long bow",
        otyp=ObjType.YUMI.value,
        oclass=ObjClass.WEAPON.value,
        owt=30,
    )
    _wield(hero, yumi)
    w.items[yumi.id] = yumi
    w.items[ya.id] = ya
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    rng = SeqRng(1, 5, 5, 4)
    ev = _drive(w, hero, g, ya, HMON_THROWN, rng)
    de = _damage(ev)
    assert len(de) == 1
    assert de[0].amount == 7


def test_elf_race_elven_arrow_bonus_arm_is_live():
    """C 1056-1058: an Elf with the elven arrow + elven bow takes +1
    damage on the thrown hit (the racial arm of the poison gate block).
    Budget: the arrow's 1d6 weapon die, consume rn2(10) = 5, poison
    rn2(10) = 5 -> rnd(6) = 4; 1 + 1 (racial) + 4 (poison) = 6."""
    hero = _skilled_hero(Skill.P_BOW)
    w = make_world(hero=hero)
    w.hero_race = next(i for i, r in enumerate(RACES) if r.mnum == PM_ELF)
    elven_arrow = Item(
        id="arrow_0",
        otype=ObjectType.WEAPON,
        name="runed arrow",
        otyp=ObjType.ELVEN_ARROW.value,
        oclass=ObjClass.WEAPON.value,
        opoisoned=True,
    )
    elven_bow = Item(
        id="bow_0",
        otype=ObjectType.WEAPON,
        name="runed bow",
        otyp=ObjType.ELVEN_BOW.value,
        oclass=ObjClass.WEAPON.value,
    )
    _wield(hero, elven_bow)
    w.items[elven_bow.id] = elven_bow
    w.items[elven_arrow.id] = elven_arrow
    g = _typed(PM_GOBLIN, hp=50)
    w.actors[g.id] = g
    _sight(w)
    rng = SeqRng(1, 5, 5, 4)
    ev = _drive(w, hero, g, elven_arrow, HMON_THROWN, rng)
    de = _damage(ev)
    assert len(de) == 1
    # the arrow 1d6 -> 1 + the racial +1 + the P_SKILLED bow
    # weapon_dam_bonus +1 + the poison 1d6 -> 4 = 7
    assert de[0].amount == 7
