"""PLAN-ITEMS phase H wave H1b-2a -- zapyourself (zap.c 2718-3027).

C ground truth (NetHack/src/zap.c, re-read this session):
  zapyourself 2718-3027; the self-beam arms RETURN raw damage
  (dozap applies losehp(Maybe_Half_Phys)); the inline arms apply
  themselves (the death ray done(DIED), the fireball explode, the
  destroy_items / flashburn / lightdamage tails).

Draw budget (SeqRng pops RAW randint values; _rnd is _rn2+1):
  - striking / force bolt: d(2,12) or d(1+spe,6) -- one randint per die.
  - lightning / fire / cold: d(12,6) -- twelve randints; the resistance
    arm draws golemeffects' heal draw (a flesh golem) too.
  - magic missile: d(4,6) -- four randints.
  - heal: d(6,4) or d(6,8) -- six randints.
  - light / camera: d(spe,25) or d(6,4), then lightdamage's reduction
    draw, then rnd(25), then flashburn (no draw).
  - make invisible: rn1(15,31) -- one _rn2(15) + 31.
"""

from core.events import DamageEvent, MessageEvent
from core.monst import MONS
from core.objects import ObjClass, ObjType, Prop
from core.types import Item, ObjectType, you
from core.zap import zapyourself
from conftest import SeqRng, make_hero, make_map, make_world


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _world(hero=None):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
    )


def _wand(otyp, spe=1, oclass=int(ObjClass.WAND), name="Wand", dknown=False):
    return Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name=name,
        spe=spe,
        otyp=otyp,
        oclass=oclass,
        carrier="player",
        dknown=dknown,
    )


def _book(otyp, name="Book", dknown=False):
    return _wand(otyp, oclass=int(ObjClass.SPBOOK), name=name, dknown=dknown)


# ------------------------------------------------------------
# WAN_STRIKING / SPE_FORCE_BOLT (C 2726-2742)
# ------------------------------------------------------------


def test_striking_returns_raw_damage_and_bash_line():
    # C 2734-2736: ordinary -> "You bash yourself!" + d(2,12); the
    # damage is RETURNED (dozap applies losehp), NOT applied here.
    # The exercise(A_STR) tail draws one _rn2(2) (attrib.py 819).
    world = _world()
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_STRIKING)), True, SeqRng(5, 6, 0)
    )
    assert dmg == 11  # 5 + 6 (the raw randint values are the C draws)
    assert _texts(events) == ["You bash yourself!"]
    assert world.hero.hp == 25  # NOT applied


def test_striking_nonordinary_is_spe_d6():
    # C 2738: d(1 + spe, 6).  spe=2 -> 3 dice; SeqRng(2,3,4) -> 9.
    # Plus the exercise(A_STR) draw.
    world = _world()
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_STRIKING), spe=2), False, SeqRng(2, 3, 4, 0)
    )
    assert dmg == 9
    assert _texts(events) == []


def test_striking_antimagic_boings():
    # C 2729-2732: Antimagic -> "Boing!" + monstseesu, no damage.
    hero = make_hero()
    you(hero).intrinsics.add(Prop.ANTIMAGIC)
    world = _world(hero=hero)
    dmg, events = zapyourself(world, _wand(int(ObjType.WAN_STRIKING)), True, SeqRng())
    assert dmg == 0
    assert _texts(events) == ["Boing!"]


# ------------------------------------------------------------
# WAN_LIGHTNING (C 2744-2760)
# ------------------------------------------------------------


def test_lightning_shocks_and_returns_damage():
    # C 2746-2751: d(12,6) then "You shock yourself!" + the damage.
    # Budget: 12 dice + exercise(A_CON) _rn2(2) + destroy_items'
    # remainder roll (_rn2(10)) + flashburn's rnd(100) (_rnd(100)).
    world = _world()
    draws = [2] * 12 + [0, 0, 0]
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_LIGHTNING)), False, SeqRng(*draws)
    )
    # C's d(12,6) = 12 dice of d6; the port's roll() returns the RAW
    # SeqRng values (the SeqRng stand-in for random.Random), so the
    # sum is 12 * 2 = 24.
    assert dmg == 24
    assert "You shock yourself!" in _texts(events)
    assert world.hero.hp == 25  # returned, not applied


def test_lightning_shock_resistance_is_harmless():
    # C 2752-2757: Shock_resistance -> the unharmed line, no damage;
    # the destroy_items + flashburn tails STILL run.
    hero = make_hero()
    you(hero).intrinsics.add(Prop.SHOCK_RES)
    world = _world(hero=hero)
    # 12 dice + destroy_items' remainder roll + flashburn's rnd(100).
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_LIGHTNING)), False, SeqRng(*[0] * 14)
    )
    assert dmg == 0
    assert "You zap yourself, but seem unharmed." in _texts(events)


# ------------------------------------------------------------
# WAN_MAGIC_MISSILE / SPE_MAGIC_MISSILE (C 2804-2816)
# ------------------------------------------------------------


def test_magic_missile_self_hit():
    # C 2812-2814: d(4,6) + "Idiot!  You've shot yourself!".
    world = _world()
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_MAGIC_MISSILE)), False, SeqRng(1, 2, 3, 4)
    )
    assert dmg == 10  # 1+2+3+4
    assert "Idiot!  You've shot yourself!" in _texts(events)


def test_magic_missile_antimagic_bounces():
    hero = make_hero()
    you(hero).intrinsics.add(Prop.ANTIMAGIC)
    world = _world(hero=hero)
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_MAGIC_MISSILE)), False, SeqRng()
    )
    assert dmg == 0
    assert _texts(events) == ["The missiles bounce!"]


# ------------------------------------------------------------
# WAN_FIRE / FIRE_HORN (C 2766-2784)
# ------------------------------------------------------------


def test_fire_sets_yourself_afire():
    # Budget: 12 dice + burnarmor's capped walk (5 rolls, the hero
    # wears nothing so every case misses) + destroy_items' remainder
    # roll.  ignite_items draws nothing (no ignitable rows).
    world = _world()
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_FIRE)), False, SeqRng(*([1] * 12 + [0] * 6))
    )
    assert dmg == 12  # 12 dice, raw SeqRng values = 12 * 1
    assert "You've set yourself afire!" in _texts(events)


def test_fire_resistance_is_warm():
    hero = make_hero()
    you(hero).intrinsics.add(Prop.FIRE_RES)
    world = _world(hero=hero)
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_FIRE)), False, SeqRng(*([0] * 18))
    )
    assert dmg == 0
    assert "You feel rather warm." in _texts(events)


# ------------------------------------------------------------
# WAN_COLD / SPE_CONE_OF_COLD / FROST_HORN (C 2786-2802)
# ------------------------------------------------------------


def test_cold_imitates_a_popsicle():
    # Budget: 12 dice + destroy_items' remainder roll.
    world = _world()
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_COLD)), False, SeqRng(*([2] * 12 + [0]))
    )
    assert dmg == 24  # 12 dice, raw SeqRng values = 12 * 2
    assert "You imitate a popsicle!" in _texts(events)


def test_cold_resistance_is_a_chill():
    hero = make_hero()
    you(hero).intrinsics.add(Prop.COLD_RES)
    world = _world(hero=hero)
    dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_COLD)), False, SeqRng(*([0] * 13))
    )
    assert dmg == 0
    assert "You feel a little chill." in _texts(events)


# ------------------------------------------------------------
# WAN_DEATH / SPE_FINGER_OF_DEATH (C 2899-2916)
# ------------------------------------------------------------


def test_death_ray_is_lethal_for_a_fleshling():
    # C 2907-2915: a living hero DIES -- the lethal apply_damage.
    world = _world()
    dmg, events = zapyourself(world, _wand(int(ObjType.WAN_DEATH)), False, SeqRng())
    assert dmg == 0  # the inline arms apply themselves
    assert "You irradiate yourself with pure energy!" in _texts(events)
    assert "You die." in _texts(events)
    sources = [e.source for e in events if isinstance(e, DamageEvent)]
    assert sources == ["shot himself with a death ray"]
    assert world.hero.hp == 0


def test_death_ray_harmless_to_a_nonliving_form():
    # C 2901-2905: nonliving / demon -> the harmless-beam line, no death.
    from core.monst_defs import PM_IRON_GOLEM

    hero = make_hero()
    hero.mdata = MONS[PM_IRON_GOLEM]
    world = _world(hero=hero)
    dmg, events = zapyourself(world, _wand(int(ObjType.WAN_DEATH)), False, SeqRng())
    assert dmg == 0
    assert world.hero.hp == 25
    assert "The wand shoots an apparently harmless beam at you." in _texts(events)


def test_death_ray_spell_says_no_deader():
    # C 2902-2904: the SPE_FINGER_OF_DEATH variant of the harmless line.
    from core.monst_defs import PM_IRON_GOLEM

    hero = make_hero()
    hero.mdata = MONS[PM_IRON_GOLEM]
    world = _world(hero=hero)
    _dmg, events = zapyourself(
        world, _book(int(ObjType.SPE_FINGER_OF_DEATH)), False, SeqRng()
    )
    assert "You seem no deader than before." in _texts(events)


# ------------------------------------------------------------
# SPE_HEALING / SPE_EXTRA_HEALING (C 2922-2928)
# ------------------------------------------------------------


def test_healing_mends_and_says_better():
    # C 2925: healup(d(6,4), 0, FALSE, blessed) -- the heal caps at
    # max_hp (heal(nxtra=0) never raises the maximum).
    hero = make_hero(hp=10, max_hp=40)
    world = _world(hero=hero)
    dmg, events = zapyourself(
        world, _book(int(ObjType.SPE_HEALING)), False, SeqRng(*[3] * 6)
    )
    assert dmg == 0
    assert world.hero.hp == 28  # 10 + 6*3
    assert "You feel better." in _texts(events)


def test_extra_healing_says_much_better():
    hero = make_hero(hp=10, max_hp=40)
    world = _world(hero=hero)
    _dmg, events = zapyourself(
        world, _book(int(ObjType.SPE_EXTRA_HEALING)), False, SeqRng(*[3] * 6)
    )
    assert "You feel much better." in _texts(events)


# ------------------------------------------------------------
# WAN_MAKE_INVISIBLE (C 2839-2857)
# ------------------------------------------------------------


def test_make_invisible_sets_the_timeout_and_message():
    world = _world()
    _dmg, events = zapyourself(
        world, _wand(int(ObjType.WAN_MAKE_INVISIBLE)), False, SeqRng(4)
    )
    # C 2850: rn1(15, 31) -> SeqRng(4) is the _rn2(15) draw -> 4 + 31 = 35.
    from core.props import timeout_left

    assert timeout_left(world, world.hero, Prop.INVIS) == 35
    assert "Gee!  All of a sudden, you can't see yourself." in _texts(events)


def test_make_invisible_timeout_ticks_in_the_shared_map():
    """The zap writer and the generic property countdown share one entry.
    C's per-turn loop decrements HInvis once; it is not also hidden in a
    legacy potion field.
    """
    from core.props import tick_prop_timers, timeout_left

    world = _world()
    zapyourself(world, _wand(int(ObjType.WAN_MAKE_INVISIBLE)), False, SeqRng(4))
    assert timeout_left(world, world.hero, Prop.INVIS) == 35
    assert tick_prop_timers(world, world.hero) == []
    assert timeout_left(world, world.hero, Prop.INVIS) == 34
    assert you(world.hero).prop_timers == {Prop.INVIS: 34}


# ------------------------------------------------------------
# WAN_SLEEP / SPE_SLEEP (C 2865-2880)
# ------------------------------------------------------------


def test_sleep_makes_you_fall_asleep():
    world = _world()
    _dmg, events = zapyourself(world, _wand(int(ObjType.WAN_SLEEP)), False, SeqRng())
    assert "You fall asleep!" in _texts(events)
    assert world.hero.sleeping == 25


def test_sleep_resistance_stays_awake():
    hero = make_hero()
    you(hero).intrinsics.add(Prop.SLEEP_RES)
    world = _world(hero=hero)
    _dmg, events = zapyourself(world, _wand(int(ObjType.WAN_SLEEP)), False, SeqRng())
    assert "You don't feel sleepy!" in _texts(events)
    assert world.hero.sleeping == 0


# ------------------------------------------------------------
# SPE_DRAIN_LIFE (C 2831-2837)
# ------------------------------------------------------------


def test_drain_life_drains_a_level():
    hero = make_hero()
    you(hero).ulevel = 3
    you(hero).uexp = 0
    you(hero).uhpinc = [0, 2, 2, 2]  # C's uhpinc[level]
    world = _world(hero=hero)
    dmg, events = zapyourself(
        world, _book(int(ObjType.SPE_DRAIN_LIFE)), False, SeqRng()
    )
    assert dmg == 0
    assert you(hero).ulevel == 2


# ------------------------------------------------------------
# the no-op arms (C 2969-2973)
# ------------------------------------------------------------


def test_noop_arms_do_nothing():
    for otyp in (ObjType.WAN_DIGGING, ObjType.SPE_DIG, ObjType.WAN_NOTHING):
        world = _world()
        dmg, events = zapyourself(world, _wand(int(otyp)), False, SeqRng())
        assert dmg == 0
        assert events == []


# ------------------------------------------------------------
# the disclosure tail (C 3024-3025)
# ------------------------------------------------------------


def test_learn_it_discovers_the_wand():
    world = _world()
    item = _wand(int(ObjType.WAN_STRIKING), dknown=True)
    # 2 dice + the exercise(A_STR) draw.
    zapyourself(world, item, True, SeqRng(0, 0, 0))
    # learnwand discovers the otyp through world.obj_tables.
    assert int(ObjType.WAN_STRIKING) in world.obj_tables.name_known
