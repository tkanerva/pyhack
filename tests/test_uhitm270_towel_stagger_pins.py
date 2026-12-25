"""Wave-270 pins: the wet-towel damage bonus and the stagger verb.

Ground truth (../NetHack): src/uhitm.c hmon_hitmon_misc_obj's
``is_wet_towel`` arm 1358-1373 (the ``spe``-based bonus beyond the
weight damage, the iron-golem doubling, the UNcapped re-roll
``rnd(dmg)`` and the ``dryit`` lottery ``rn2(obj->spe + 1) > 0``),
hmon_hitmon's dryit tail 1872-1875 (``dry_a_towel(obj, -1, TRUE)``
after the hit message) and hmon_hitmon_stagger 1569-1585's verb line
1578-1580 (``makeplural(stagger(mon->data, "stagger"))``); the
``stagger()`` / ``locomotion()`` verb tables themselves are
src/mondata.c 1366-1407.

Named skips that keep these pins off the C surface: the towel's
per-object-type arms (uhitm.c 1130-1340, the ``hero-weapon`` row) and
the ``mhurtle_to_doom`` stagger tail (1581-1582).

Draw notes: the port's ``_rnd`` / ``_rn2`` read ``randint`` through
the SeqRng VERBATIM (a preset IS the roll), and the flee roll
``rn2(25)`` of _known_hitum draws unconditionally on a live target.
"""

from core.events import MessageEvent
from core.monst import MONS, PM_FLOATING_EYE, PM_GOBLIN, PM_IRON_GOLEM, PM_SNAKE
from core.monst_defs import M1, MSize, MonsterClass, NO_ATK, PerMonst
from core.objects import ObjClass, ObjType
from core.types import Item, Monster, ObjectType, you
from core.uhitm import uhitm
from core.vision import vision_recalc
from core.weapon import P_BASIC, Skill, Skills
from conftest import SeqRng, make_hero, make_world


class TracingRng:
    """The Wave-263 tracer: a SeqRng stand-in that records every
    ``(a, b)`` draw width next to the verbatim preset.  The wet-towel
    re-roll's WIDTH is the doubling's observable (SeqRng returns the
    preset regardless of the range, so a width-blind rng would mask
    the ``spe * 2`` mutation)."""

    def __init__(self, *values):
        self._values = list(values)
        self.calls: list = []

    def randint(self, a, b):
        self.calls.append((a, b))
        return self._values.pop(0)

    def choice(self, seq):
        return self._values.pop(0)


def _typed(pm: int, pos=(7, 4), hp=40) -> Monster:
    """A monster wired to its species row (the test_uhitm _typed)."""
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
    )


def _custom(
    pmidx: int,
    name: str,
    mlet: MonsterClass,
    msize: MSize,
    mflags1: M1,
    mmove: int = 12,
) -> PerMonst:
    """A synthetic species row (the frozen-PerMonst fixture recipe:
    every field named, the table's shape kept)."""
    base = MONS[PM_FLOATING_EYE]
    assert base is not None
    return PerMonst(
        pmnames=(None, None, name),
        pmidx=pmidx,
        mlet=mlet,
        mlevel=3,
        mmove=mmove,
        ac=0,
        mr=0,
        maligntyp=0,
        geno=0,
        mattk=(NO_ATK,) * 6,
        cwt=0,
        cnutrit=0,
        msound=base.msound,
        msize=msize,
        mresists=base.mresists,
        mconveys=base.mconveys,
        mflags1=mflags1,
        mflags2=base.mflags2,
        mflags3=base.mflags3,
        difficulty=5,
        mcolor=base.mcolor,
    )


def _sight(w):
    """The test map's sight (the test_uhitm _sight pattern)."""
    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _towel(spe: int) -> Item:
    """A wet towel (spe = the wetness; a TOOL with subtyp P_NONE, so
    is_weptool is False and the hit routes to misc_obj)."""
    return Item(
        id="towel_0",
        otype=ObjectType.TOOL,
        name="towel",
        otyp=ObjType.TOWEL.value,
        oclass=ObjClass.TOOL.value,
        spe=spe,
        owt=5,
    )


def _hero_with_towel(towel: Item, **kw):
    """The demo hero WIELDING the towel (the wield is the owornmask
    bit, PLAN-DROP phase C) -- a wielded wet towel still hits through
    misc_obj (the towel is not a weptool)."""
    hero = make_hero(**kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    towel.owornmask = 0x00000100  # W_WEP
    hero.inventory.append(towel)
    return hero


def _world_with(hero, towel, mon):
    w = make_world(hero=hero)
    w.items[towel.id] = towel
    w.actors[mon.id] = mon
    _sight(w)
    return w


def _bare_hero(bare_skill: int, **kw):
    """An unarmed hero with the bare-handed skill set (the stagger
    roll's gate) and no weapon / shield (the unarmed path)."""
    hero = make_hero(**kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    skills = Skills()
    skills.skill[int(Skill.P_BARE_HANDED_COMBAT)] = bare_skill
    skills.max_skill[int(Skill.P_BARE_HANDED_COMBAT)] = bare_skill
    you(hero).skills = skills
    return hero


# ------------------------------------------------------------
# the wet towel (C: uhitm.c 1358-1373 + 1872-1875)
# ------------------------------------------------------------


def test_wet_towel_bonus_and_dryit_tail():
    """C 1358-1373: the towel's weight damage (owt 5 ->
    ``(5 + 99) // 100 = 1``, no draw) plus ``spe * 1``, the UNcapped
    re-roll ``rnd(dmg)`` and the ``dryit`` lottery ``rn2(spe + 1) >
    0``; C 1872-1875: the towel dries (``dry_a_towel(obj, -1, TRUE)``
    -> the port's "Your towel dries." at spe 3 -> 2) AFTER the hit
    line.

    Damage: 1 + spe 3 = 4, rnd(4) preset 3 -> 3; dbon(STR 12) = 0
    (no weapon in hand: the bimanual / twohits arms do not apply);
    the towel's skill category is P_NONE (not a weptool) so
    weapon_dam_bonus adds 0 and use_weapon_skill stays False.  Total
    3 -> hp 40 - 3 = 37.

    Draws: d20 (the to-hit), exercise rn2(19), rnd(4) (the towel),
    rn2(4) (the dryit lottery, preset 1 > 0), rn2(25) (the flee roll,
    drawn unconditionally on a live target).
    """
    towel = _towel(spe=3)
    hero = _hero_with_towel(towel)
    g = _typed(PM_GOBLIN)
    w = _world_with(hero, towel, g)
    # the trailing preset is the Wave-273 passive live-half rn2(3) gate
    rng = TracingRng(5, 0, 3, 1, 1, 3)
    ev = uhitm(w, g.id, rng)
    # the draw widths are C's: rnd(1 + spe * 1) and rn2(spe + 1)
    # (randint(0, spe) -- the 0-based house convention)
    assert (1, 4) in rng.calls
    assert (0, 3) in rng.calls
    # the lash line (the wet towel's verb) + the dry tail
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You lash the goblin." for e in ev
    )
    assert any(
        isinstance(e, MessageEvent) and e.text == "Your towel dries." for e in ev
    )
    assert g.hp == 37
    # the towel lost its wetness (C 1874: dry_a_towel(obj, -1, TRUE))
    assert towel.spe == 2


def test_wet_towel_iron_golem_doubling():
    """C 1361: ``doubld = (mon->data == &mons[PM_IRON_GOLEM])`` -- the
    wet towel's bonus is ``spe * 2`` against an iron golem, and the
    re-roll stays uncapped at 6.

    Damage: 1 + 3 * 2 = 7, the re-roll's width IS the observable
    (rnd(7), preset 7 -> 7, and 7 > 6 survives -- the wet-towel re-roll
    is NOT capped) -> hp 40 - 7 = 33.
    Draws: d20, exercise rn2(19), rnd(7), rn2(4) (dryit, preset 1),
    rn2(25).
    """
    towel = _towel(spe=3)
    hero = _hero_with_towel(towel)
    g = _typed(PM_IRON_GOLEM)
    w = _world_with(hero, towel, g)
    rng = TracingRng(5, 0, 7, 1, 1, 3)
    uhitm(w, g.id, rng)
    # C 1368: the bonus is spe * 2 -> the re-roll spans 1..7 (a
    # goblin's would span 1..4 -- see test_wet_towel_bonus_and_dryit_tail)
    assert (1, 7) in rng.calls
    # the uncapped re-roll: 7 > 6 lands (a re-cap mutation would make
    # it 6)
    assert g.hp == 33
    assert towel.spe == 2


def test_wet_towel_dryit_lottery_can_miss():
    """C 1372: ``hmd->dryit = (rn2(obj->spe + 1) > 0)`` -- the lottery
    is 1-in-(spe+1); a preset of 0 leaves the towel wet and prints no
    dry tail."""
    towel = _towel(spe=3)
    hero = _hero_with_towel(towel)
    g = _typed(PM_GOBLIN)
    w = _world_with(hero, towel, g)
    ev = uhitm(w, g.id, TracingRng(5, 0, 3, 0, 1, 3))
    assert not any(isinstance(e, MessageEvent) and "towel dries" in e.text for e in ev)
    assert towel.spe == 3
    assert g.hp == 37


def test_dry_towel_no_bonus():
    """C 1360's ``is_wet_towel`` gate: a DRY towel (spe 0) takes the
    plain weight arm -- no bonus, no re-roll, no dryit lottery (two
    fewer draws than the wet arm) and the plain "hit" verb."""
    towel = _towel(spe=0)
    hero = _hero_with_towel(towel)
    g = _typed(PM_GOBLIN)
    w = _world_with(hero, towel, g)
    # draws: d20, exercise rn2(19), (weight 5 -> dmg 1, no draw),
    # rn2(25) flee
    rng = TracingRng(5, 0, 1, 3)
    ev = uhitm(w, g.id, rng)
    # no towel draw at all (the is_wet_towel gate)
    assert not any(a == 0 and b in (3, 4) for a, b in rng.calls)
    assert any(
        isinstance(e, MessageEvent) and e.text == "⚔️ You hit the goblin." for e in ev
    )
    assert g.hp == 39
    assert towel.spe == 0


# ------------------------------------------------------------
# the stagger verb (C: uhitm.c 1578-1580 + mondata.c 1394-1407)
# ------------------------------------------------------------


def _stagger_world(hero, mon):
    w = make_world(hero=hero)
    w.actors[mon.id] = mon
    _sight(w)
    return w


def _stagger_draws(mon=None):
    """The bare-hand P_BASIC draw budget: d20, exercise rn2(19),
    rnd(2) (preset 2 -> the die lands above the ``dmg > 1`` stagger
    gate; +1 from the P_BASIC weapon_dam_bonus), the stagger
    ``rnd(100)`` (preset 0 < 2 -> the line fires; P_BASIC needs no
    double_punch draw), the flee rn2(25), then the Wave-273 passive
    live-half rn2(3) gate -- and for a monster whose first AT_NONE
    slot carries dice (the floating eye's 0/70), the passive damage
    roll's draws (C 5888: d(m_lev + 1, damd)) ahead of the gate."""
    if mon is not None and mon.mdata is not None:
        for atk in mon.mdata.mattk:
            if atk.aatyp == 0 and atk.damd:
                n = mon.mdata.mlevel + 1 if not atk.damn else atk.damn
                return SeqRng(5, 0, 2, 0, 1, *(0 for _ in range(n)), 3)
    return SeqRng(5, 0, 2, 0, 1, 3)


def test_stagger_floater_wobbles():
    """C 1578-1580: ``makeplural(stagger(mon->data, "stagger"))`` -- a
    floater (S_EYE) wobbles, pluralised: "The floating eye wobbles
    ...".  The ordinary hit line is REPLACED (hmd.hittxt)."""
    hero = _bare_hero(P_BASIC)
    g = _typed(PM_FLOATING_EYE)
    w = _stagger_world(hero, g)
    ev = uhitm(w, g.id, _stagger_draws(g))
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "The floating eye wobbles from your powerful strike!"
        for e in ev
    )
    assert not any(isinstance(e, MessageEvent) and "You hit" in e.text for e in ev)


def test_stagger_slithy_falters():
    """The slithy arm of the ladder (mondata.c 1402): a snake falters."""
    hero = _bare_hero(P_BASIC)
    g = _typed(PM_SNAKE)
    w = _stagger_world(hero, g)
    ev = uhitm(w, g.id, _stagger_draws(g))
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "The snake falters from your powerful strike!"
        for e in ev
    )


def test_stagger_default_staggers():
    """The no-category default: the verb stays "stagger" (a goblin is
    none of floater / flyer / slithy / amorphous / immobile /
    nolimbs)."""
    hero = _bare_hero(P_BASIC)
    g = _typed(PM_GOBLIN)
    w = _stagger_world(hero, g)
    ev = uhitm(w, g.id, _stagger_draws())
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "The goblin staggers from your powerful strike!"
        for e in ev
    )


def test_stagger_verbs_follow_the_locomotion_table():
    """The pure table (mondata.c 1394-1407) directly: the -ing column
    for every category and the default pass-through."""
    from core.mondata import stagger

    eye = MONS[PM_FLOATING_EYE]
    assert eye is not None
    assert stagger(eye, "stagger") == "wobble"
    snake = MONS[PM_SNAKE]
    assert snake is not None
    assert stagger(snake, "stagger") == "falter"
    # a small flyer flutters, a big one staggers, an immobile one
    # pulsates, a limbless one falters, everything else staggers
    small_flyer = _custom(900, "bat-thing", MonsterClass.BAT, MSize.SMALL, M1.FLY)
    big_flyer = _custom(
        901, "gargoyle-thing", MonsterClass.HUMANOID, MSize.LARGE, M1.FLY
    )
    immobile = _custom(
        902, "statue-thing", MonsterClass.HUMANOID, MSize.MEDIUM, M1(0), mmove=0
    )
    limbless = _custom(903, "blob-thing", MonsterClass.JELLY, MSize.SMALL, M1.NOLIMBS)
    plain = _custom(904, "man-thing", MonsterClass.HUMANOID, MSize.MEDIUM, M1(0))
    assert stagger(small_flyer, "stagger") == "flutter"
    assert stagger(big_flyer, "stagger") == "stagger"
    assert stagger(immobile, "stagger") == "pulsate"
    assert stagger(limbless, "stagger") == "falter"
    assert stagger(plain, "stagger") == "stagger"
    # the Capitalised default picks the Capitalised column
    assert stagger(eye, "Stagger") == "Wobble"
