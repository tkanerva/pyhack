"""PLAN-ITEMS phase H wave H1b-1 -- the self-contained beam ends.

C ground truth (NetHack/src/zap.c, verified this session):
  lightdamage 3039-3070, release_hold 577-609,
  zap_steed 3100-3155, boomhit 4161-4247.
  hack.h 658-662: DIR_LEFT/DIR_RIGHT/DIR_CLAMP; you.h 564-565:
  URIGHTY/ULEFTY (no handedness field in the port -- counterclockwise
  defaults to True, named skip).

Draw budget (SeqRng pops RAW randint values; _rn2 returns them
as-is, _rnd is _rn2+1):
  - lightdamage: one _rnd(amt) draw; a second _rnd(dmg-10) only
    when the first draw exceeds 10 (C 3051-3053).
  - release_hold: the swallowed arm drives expels (mhitu.c) and
    unstuck's rnd(2) cooldown -- budget one draw per rng'd unstuck.
  - boomhit: the catch lottery draws _rn2(20) once, only when the
    flight lands on the hero's square; dmgval draws only for a
    boomerang's wldam/wsdam (boomerangs carry none -- budget 0).
  - zap_steed: tele() draws its own teleport stream (teleport.py);
    the learnwand gate itself is draw-free.
"""

from core.events import DamageEvent, MessageEvent
from core.monst import MONS
from core.mondata_data import PM_GREMLIN
from core.monst_defs import PM_GOBLIN
from core.objects import O, ObjClass, ObjType, Prop
from core.types import Item, ObjectType, you
from core.zap import (
    boomhit,
    lightdamage,
    release_hold,
    zap_steed,
)
from conftest import SeqRng, make_hero, make_map, make_monster, make_world


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _world(hero=None, monsters=(), items=()):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
        monsters=list(monsters),
        items=list(items),
    )


def _gremlin_hero(hp=25):
    hero = make_hero(hp=hp)
    hero.mdata = MONS[PM_GREMLIN]
    return hero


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


# ------------------------------------------------------------
# lightdamage (zap.c 3039-3070)
# ------------------------------------------------------------


def test_lightdamage_non_gremlin_takes_nothing():
    # C 3049: the PM_GREMLIN gate -- a human hero draws nothing.
    world = _world()
    dmg, events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 5, SeqRng())
    assert dmg == 5
    assert events == []
    assert world.hero.hp == 25


def test_lightdamage_zero_amt_draws_nothing():
    # C 3049: dmg == 0 short-circuits the gate (no draw, no message).
    world = _world(hero=_gremlin_hero())
    dmg, events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 0, SeqRng())
    assert dmg == 0 and events == []


def test_lightdamage_gremlin_plain_roll():
    # C 3051: rnd(5) -> SeqRng(3) is _rnd(5) = 3+1 = 4?  No -- SeqRng
    # pops the raw randint value, so SeqRng(3) IS the draw (rnd(5)
    # returns 3+1 in C's _rnd adapter... the port's _rnd is
    # _rn2(n)+1, so SeqRng(3) -> dmg 4).
    world = _world(hero=_gremlin_hero())
    dmg, events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 5, SeqRng(3))
    assert dmg == 4
    assert _texts(events) == ["Ow, that light hurts!"]
    assert world.hero.hp == 25 - 4


def test_lightdamage_period_when_small_and_healthy():
    # C 3056: dmg <= 2 and u.mh > 5 -> "." not "!".
    world = _world(hero=_gremlin_hero(hp=25))
    dmg, events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 5, SeqRng(1))
    assert dmg == 2
    assert _texts(events) == ["Ow, that light hurts."]


def test_lightdamage_exclamation_when_near_death():
    # C 3056: u.mh <= 5 forces "!" even for dmg <= 2.
    world = _world(hero=_gremlin_hero(hp=5))
    dmg, events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 5, SeqRng(1))
    assert dmg == 2
    assert _texts(events) == ["Ow, that light hurts!"]


def test_lightdamage_high_roll_two_draws_and_cap():
    # C 3051-3055: rnd(30) -> 25, then 10 + rnd(15) -> 10 + 5 = 15
    # (SeqRng values are the raw _rn2 draws: 25 -> _rnd(30) is 26,
    # then _rnd(16) = 5+1 = 6 -> 10+6 = 16; capped only above 20).
    world = _world(hero=_gremlin_hero(hp=50))
    dmg, events = lightdamage(
        world, _wand(int(ObjType.WAN_LIGHT)), True, 30, SeqRng(24, 5)
    )
    assert dmg == 16
    assert world.hero.hp == 50 - 16


def test_lightdamage_cap_at_twenty():
    # C 3054-3055: the second draw cannot push dmg above 20.
    world = _world(hero=_gremlin_hero(hp=50))
    dmg, _events = lightdamage(
        world, _wand(int(ObjType.WAN_LIGHT)), True, 30, SeqRng(29, 20)
    )
    # rnd(30) = 30 -> 10 + rnd(20) = 10 + 21 -> capped to 20.
    assert dmg == 20
    assert world.hero.hp == 50 - 20


def test_lightdamage_scroll_says_blasted():
    # C 3059: a scroll / spellbook source is not "ordinary" -- the
    # reason composes as "blasted ...".  (The DamageEvent source
    # carries the reason; lightdamage returns no event text for it.)
    world = _world(hero=_gremlin_hero())
    item = _wand(int(ObjType.SPE_LIGHT), oclass=int(ObjClass.SPBOOK), name="Book")
    _dmg, events = lightdamage(world, item, True, 5, SeqRng(3))
    sources = [e.source for e in events if isinstance(e, DamageEvent)]
    assert sources == ["blasted himself with spell of light"]


def test_lightdamage_half_phys_halves():
    # C: losehp(Maybe_Half_Phys(dmg)) -- the HALF_PHDAM prop halves.
    hero = _gremlin_hero()
    you(hero).intrinsics.add(Prop.HALF_PHDAM)
    world = _world(hero=hero)
    dmg, _events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 5, SeqRng(3))
    assert dmg == 4
    assert world.hero.hp == 25 - 2


def test_lightdamage_half_phys_rounds_up_on_odd_damage():
    # F1 / hack.h 1252: Maybe_Half_Phys is (dmg + 1) / 2 -- odd damage
    # rounds UP.  SeqRng(4) -> dmg 5 -> 3 applied (the old floor-halving
    # would have applied 2).
    hero = _gremlin_hero()
    you(hero).intrinsics.add(Prop.HALF_PHDAM)
    world = _world(hero=hero)
    dmg, _events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 5, SeqRng(4))
    assert dmg == 5
    assert world.hero.hp == 25 - 3


def test_lightdamage_pronoun_is_the_hero_gender_not_the_species():
    # F1 / you.h 315: C's uhim() reads flags.female -- the hero's
    # PERSONAL gender.  A female hero in a (male-coded) gremlin form
    # still says "herself".
    hero = _gremlin_hero()
    hero.female = True
    world = _world(hero=hero)
    _dmg, events = lightdamage(world, _wand(int(ObjType.WAN_LIGHT)), True, 5, SeqRng(3))
    sources = [e.source for e in events if isinstance(e, DamageEvent)]
    assert sources == ["zapped herself with Wand"]


# ------------------------------------------------------------
# release_hold (zap.c 577-609)
# ------------------------------------------------------------


def test_release_hold_not_held_is_quiet():
    world = _world()
    assert release_hold(world, SeqRng()) == []


def test_release_hold_sticks_form_releases():
    # C 593: the hero's own form sticks -> set_ustuck(None) FIRST,
    # then "You release the X."  The large mimic (AD_STCK) is the
    # sticks fixture; a goblin holder with hands.
    from core.monst_defs import PM_LARGE_MIMIC

    holder = make_monster("goblin", pos=(7, 4))
    holder.mdata = MONS[PM_GOBLIN]
    hero = make_hero()
    hero.mdata = MONS[PM_LARGE_MIMIC]
    world = _world(hero=hero, monsters=[holder])
    you(hero).ustuck = holder.id
    events = release_hold(world, SeqRng())
    assert _texts(events) == ["You release the Goblin."]
    assert you(hero).ustuck is None


def test_release_hold_plain_held_grasp_line():
    # C 599-607: not swallowed, hero form does not stick -> unstuck
    # + "from the X's grasp" (the goblin has hands).
    holder = make_monster("goblin", pos=(7, 4))
    holder.mdata = MONS[PM_GOBLIN]
    hero = make_hero()
    world = _world(hero=hero, monsters=[holder])
    you(hero).ustuck = holder.id
    events = release_hold(world, SeqRng(1))
    assert _texts(events) == ["You are released from the Goblin's grasp."]
    assert you(hero).ustuck is None


# ------------------------------------------------------------
# zap_steed (zap.c 3100-3155)
# ------------------------------------------------------------


def test_zap_steed_no_steed():
    world = _world()
    hit, events = zap_steed(world, _wand(int(ObjType.WAN_TELEPORTATION)), SeqRng())
    assert hit is False and events == []


def test_zap_steed_default_is_not_hit():
    # C 3150-3152: a wand outside the allowed set returns FALSE.
    steed = make_monster("orc", pos=(7, 4))
    hero = make_hero()
    you(hero).usteed = steed.id
    world = _world(hero=hero, monsters=[steed])
    hit, events = zap_steed(world, _wand(int(ObjType.WAN_FIRE)), SeqRng())
    assert hit is False and events == []


def test_zap_steed_teleport_learns_when_old_square_unseen():
    # F3 / C 3123: the observability gate reads couldsee (LOS ignoring
    # light), not cansee.  The port's light stub makes can_see and
    # could_see identical for a sighted hero, so the pin drives the
    # gate the way the plan specifies: monkeypatch core.zap.could_see
    # to False (a dark-but-LOS old square), Teleport_control absent,
    # the teleport short (distu < 16) -- learnwand must still fire
    # through the !couldsee arm.  With the pre-fix can_see read the
    # arm would NOT fire (the hero "sees" the old square).
    import core.zap as zap_mod

    steed = make_monster("orc", pos=(7, 4))
    hero = make_hero(pos=(6, 4))
    you(hero).usteed = steed.id
    world = _world(hero=hero, monsters=[steed])
    # dknown=True: learnwand's discover_object arm (the makeknown half
    # of C's learnwand, zap.c 140-148) only runs on a dknown item.
    wand = _wand(int(ObjType.WAN_TELEPORTATION), dknown=True)
    original = zap_mod.could_see
    zap_mod.could_see = lambda world_, pos: False
    try:
        hit, _events = zap_steed(world, wand, SeqRng(1, 1, 1, 1, 1, 1))
    finally:
        zap_mod.could_see = original
    assert hit is True
    assert int(ObjType.WAN_TELEPORTATION) in world.obj_tables.name_known


def test_zap_steed_probing_is_named_skip():
    # C 3113-3116: PROBING probes (H2's location probes) -- the
    # H1b-1 port answers False, not the steedhit=True the probe
    # would give, until probe_monster lands.
    steed = make_monster("orc", pos=(7, 4))
    hero = make_hero()
    you(hero).usteed = steed.id
    world = _world(hero=hero, monsters=[steed])
    hit, _events = zap_steed(world, _wand(int(ObjType.WAN_PROBING)), SeqRng())
    assert hit is False


# ------------------------------------------------------------
# boomhit (zap.c 4161-4247)
# ------------------------------------------------------------


def test_boomhit_flight_lands_back_on_hero():
    # A clear flight from the hero's square on an open map: the
    # walk turns back toward the hero and lands on the hero's
    # square on ct 9 (C 4216, "ct == 9") -- the catch lottery
    # fires (the seeded Rng covers dmgval's wsdam draw, which
    # SeqRng has no rnd() for).  Either outcome is a hero-square
    # landing: a catch returns the hero, a failed catch hits
    # him and returns None.
    from core.rnd import Rng

    hero = make_hero(pos=(6, 4))
    world = _world(hero=hero)
    item = _wand(int(O.BOOMERANG), spe=0, name="Boomerang")
    hit, events = boomhit(world, item, 1, 0, Rng(seed=b"boomhit"))
    assert hit is hero or hit is None
    assert any(
        "catch the boomerang" in text or "You are hit by" in text
        for text in _texts(events)
    )


def test_boomhit_catches_on_hero_square():
    # C 4216-4228: landing back on the hero with rn2(20) < DEX
    # catches.  The flight returns to the hero's square on ct 9;
    # the catch draws _rn2(20) once.  Budget the draw as 0 (below
    # any DEX clamp).
    hero = make_hero(pos=(6, 4))
    world = _world(hero=hero)
    item = _wand(int(O.BOOMERANG), spe=0, name="Boomerang")
    hit, events = boomhit(world, item, 1, 0, SeqRng(0))
    assert hit is hero
    assert "You skillfully catch the boomerang." in _texts(events)


def test_boomhit_self_hit_on_failed_catch():
    from core.rnd import Rng

    # C 4217-4222: rn2(20) >= ACURR(A_DEX) hits the hero with
    # thitu(10 + spe, dmgval) and the flight returns None.  The
    # seeded Rng covers dmgval's wsdam draw (SeqRng has no
    # rnd()); the assertion is the observable hit line, not the
    # draw.
    hero = make_hero(pos=(6, 4))
    world = _world(hero=hero)
    item = _wand(int(O.BOOMERANG), spe=0, name="Boomerang")
    hit, events = boomhit(world, item, 1, 0, Rng(seed=b"boomhit"))
    assert hit is None
    assert any("You are hit by" in text for text in _texts(events))


def test_boomhit_self_hit_halves_with_half_phys():
    # F2 / zap.c 4221: thitu(10 + spe, Maybe_Half_Phys(dam)).  The
    # fixture is the boomerang row patched to oclass WEAPON (the
    # frozen Object table stays untouched; only the Item's oclass is
    # patched for the call): dmgval then reads wsdam 1 as a draw and
    # the spe as the weapon bonus.  With HALF_PHDAM the applied damage
    # must be (dam + 1) // 2 -- the unhalved path would apply dam.
    from core.objects import ObjClass as _OC
    from core.rnd import Rng

    hero = make_hero(pos=(6, 4), udex=3)
    you(hero).intrinsics.add(Prop.HALF_PHDAM)
    world = _world(hero=hero)
    item = _wand(int(O.BOOMERANG), spe=3, name="Boomerang")
    saved_oclass = item.oclass
    item.oclass = int(_OC.WEAPON)
    try:
        hit, events = boomhit(world, item, 1, 0, Rng(seed=b"boomhit-half"))
    finally:
        item.oclass = saved_oclass
    assert hit is None  # the failed catch (rn2(20) >= ACURR(DEX))
    dmgs = [e for e in events if isinstance(e, DamageEvent)]
    assert dmgs, "the failed catch must emit the thitu DamageEvent"
    dam = dmgs[0].amount
    # boomhit is a producer: the halved damage rides the event's amount
    # and the CHOKE POINT applies it -- drive the events like the game
    # does, then check the hp delta (Maybe_Half_Phys, rounded UP).
    from core.rules import process_events

    process_events(world, events, Rng(seed=b"boomhit-apply"))
    # boomhit is a producer: the halved damage rides the event's
    # amount; the choke point applies it 1:1 (the halving already
    # happened above, so hp loses exactly the event's amount).
    assert hero.hp == 25 - dam

    # Mutation gate for the halving itself: the SAME seed with the
    # property removed draws the identical stream (the lottery and the
    # dmgval draw both happen BEFORE the property read), so the halved
    # run's amount must be exactly Maybe_Half_Phys of the raw run's:
    # (raw + 1) // 2 -- rounding UP on odd damage (hack.h 1252).  With
    # the halving dropped (the pre-fix behaviour) the amounts would be
    # equal and this pin dies.
    hero2 = make_hero(pos=(6, 4), udex=3)
    world2 = _world(hero=hero2)
    item2 = _wand(int(O.BOOMERANG), spe=3, name="Boomerang")
    saved_oclass2 = item2.oclass
    item2.oclass = int(_OC.WEAPON)
    try:
        hit2, events2 = boomhit(world2, item2, 1, 0, Rng(seed=b"boomhit-half"))
    finally:
        item2.oclass = saved_oclass2
    assert hit2 is None
    raw = [e for e in events2 if isinstance(e, DamageEvent)][0].amount
    assert raw >= 4  # rnd(9) + spe 3
    assert dam == (raw + 1) // 2


def test_boomhit_stops_at_wall():
    # C 4210-4215: a non-ZAP_POS square steps back and breaks.
    world = make_world(
        map=make_map(width=12, height=8, walls=[(7, 4)]),
        hero=make_hero(pos=(6, 4)),
    )
    item = _wand(int(O.BOOMERANG), spe=0, name="Boomerang")
    hit, _events = boomhit(world, item, 1, 0, SeqRng())
    assert hit is None
