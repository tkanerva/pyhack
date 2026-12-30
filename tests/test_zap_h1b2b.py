"""PLAN-ITEMS phase H wave H1b-2b -- bhitm / bhito / bhitpile.

C ground truth (NetHack/src/zap.c, re-read this session):
  bhitm     159-573  -- the monster-hit switch (returns ret: 1 only
                         for the SPE_KNOCK arm)
  bhito     2132-2438 -- the object-hit switch (returns res: non-zero
                         when the wand / spell had an effect)
  bhitpile  2441-2520 -- the pile walk over bhito

Draw budget (SeqRng pops RAW randint values; _rnd is _rn2+1):
  - striking / force bolt: the rnd(20) hit check draws ONE
    (_rnd(rng,20) = _rn2(20)+1), then d(2,12) draws TWO
    (roll(rng,12,2) = sum of two randint(1,12)).
  - heal: d(6,4) or d(6,8) -- SIX randints.
  - resist(): ONE _rn2(100 + alev - dlev) draw.
"""

from core.events import MessageEvent
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjClass, ObjType
from core.types import Item, Monster, ObjectType
from core.zap import bhitm, bhitpile, bhito
from conftest import SeqRng, make_hero, make_map, make_world


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _world(hero=None, monsters=(), items=()):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
        monsters=list(monsters),
        items=list(items),
    )


def _goblin(**kw):
    return Monster(
        id="goblin_0",
        name="Goblin",
        pos=(8, 4),
        hp=kw.pop("hp", 10),
        max_hp=kw.pop("max_hp", 10),
        ac=kw.pop("ac", 7),
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
        **kw,
    )


def _wand(otyp, spe=1, oclass=int(ObjClass.WAND), name="Wand"):
    return Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name=name,
        spe=spe,
        otyp=otyp,
        oclass=oclass,
        carrier="player",
    )


# ------------------------------------------------------------
# bhitm: WAN_STRIKING / SPE_FORCE_BOLT (C 189-217)
# ------------------------------------------------------------


def test_striking_hit_deals_d2_12():
    # C 202-211: rnd(20) < 10 + find_mac -> hit, d(2,12), resist(TELL).
    # find_mac of an unarmed goblin (ac 7) is 7; rnd(20) first draw =
    # 3 (a raw _rn2(20)+1 would be 4, but SeqRng returns the preset 3
    # which is < 17).  d(2,12): two randint(1,12) -> 5 + 6 = 11.
    # resist() draws ONE _rn2.
    mon = _goblin()
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.WAN_STRIKING))
    rng = SeqRng(3, 5, 6, 0)  # hit-check, d12, d12, resist lottery
    ret, events = bhitm(world, mon, item, rng)
    assert ret == 0
    texts = _texts(events)
    assert any("hits" in t for t in texts)
    # the goblin lost 11 hp (10 -> 0, dead) via the resist DamageEvent
    assert mon.hp == 0 or not mon.alive


def test_striking_misses_when_lottery_fails():
    # C 202: rnd(20) >= 10 + find_mac -> the miss arm (no damage).
    mon = _goblin(ac=7)  # find_mac 7 -> need >= 17 to miss
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.WAN_STRIKING))
    rng = SeqRng(19, 0)  # hit-check: 19 >= 17 -> miss; resist not drawn
    ret, events = bhitm(world, mon, item, rng)
    assert ret == 0
    texts = _texts(events)
    assert any("misses" in t for t in texts)
    assert mon.hp == 10


# ------------------------------------------------------------
# bhitm: WAN_MAKE_INVISIBLE (C 348-369)
# ------------------------------------------------------------


def test_make_invisible_sets_minvis():
    # C 357: mon_set_minvis(mtmp, FALSE) makes the monster invisible
    # (perminvis = 1, minvis = 1 when not blocked).
    mon = _goblin(minvis=0, perminvis=0)
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.WAN_MAKE_INVISIBLE))
    ret, events = bhitm(world, mon, item, SeqRng())
    assert ret == 0
    assert mon.perminvis == 1
    assert mon.minvis == 1


# ------------------------------------------------------------
# bhitm: SPE_HEALING (C 433-473)
# ------------------------------------------------------------


def test_healing_restores_hp():
    # C 435: healamt = d(6,4); C 442: healmon.  A damaged monster heals.
    mon = _goblin(hp=2, max_hp=10)
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.SPE_HEALING), oclass=int(ObjClass.SPBOOK))
    rng = SeqRng(3, 3, 3, 3, 3, 3)  # d(6,4) -> 4*3 = 12 (capped at 10)
    ret, events = bhitm(world, mon, item, rng)
    assert ret == 0
    assert mon.hp == 10  # capped at max_hp


def test_healing_extra_is_bigger_die():
    # C 435: SPE_EXTRA_HEALING uses d(6,8).
    mon = _goblin(hp=2, max_hp=10)
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.SPE_EXTRA_HEALING), oclass=int(ObjClass.SPBOOK))
    rng = SeqRng(5, 5, 5, 5, 5, 5)  # d(6,8) -> 6*5 = 30 (capped at 10)
    ret, events = bhitm(world, mon, item, rng)
    assert ret == 0
    assert mon.hp == 10


# ------------------------------------------------------------
# bhitm: WAN_NOTHING (C 545-547) + the wake tail (C 552-558)
# ------------------------------------------------------------


def test_nothing_is_a_noop_and_keeps_sleep():
    # C 545-547: WAN_NOTHING sets wake=FALSE; C 552 gates the wake.
    mon = _goblin(sleeping=5)
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.WAN_NOTHING))
    ret, events = bhitm(world, mon, item, SeqRng())
    assert ret == 0
    assert events == []
    assert mon.sleeping == 5  # wake=FALSE -> the sleeping monster stays


def test_wake_tail_clears_sleep_on_a_miss():
    # C 552: the strike arm leaves wake=TRUE, so a sleeping monster wakes.
    mon = _goblin(sleeping=5)
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.WAN_STRIKING))
    rng = SeqRng(19, 0)  # miss (19 >= 17)
    bhitm(world, mon, item, rng)
    assert mon.sleeping == 0


# ------------------------------------------------------------
# bhito (C 2132-2438)
# ------------------------------------------------------------


def test_bhito_self_is_noop():
    # C 2144: obj == otmp -> 0.
    obj = Item(
        id="a", otype=ObjectType.WAND, name="Wand", otyp=int(ObjType.WAN_STRIKING)
    )
    res, events = bhito(_world(), obj, obj, SeqRng())
    assert res == 0
    assert events == []


def test_bhito_teleport_rlocos():
    # C 2335-2343: WAN_TELEPORTATION -> rloco (the object moves).
    world = _world(
        items=[Item(id="rock", otype=ObjectType.BOULDER, name="rock", pos=(3, 3))]
    )
    obj = world.items["rock"]
    otmp = _wand(int(ObjType.WAN_TELEPORTATION))
    res, events = bhito(world, obj, otmp, SeqRng(0))
    assert res == 1  # C default: affected
    assert obj.id in world.items


def test_bhito_no_effect_arms_return_zero():
    # C 2418-2425: slow / speed / nothing / healing -> res = 0.
    obj = Item(id="a", otype=ObjectType.FOOD, name="food", pos=(3, 3))
    for otyp in (
        int(ObjType.WAN_SLOW_MONSTER),
        int(ObjType.WAN_NOTHING),
        int(ObjType.SPE_HEALING),
    ):
        otmp = _wand(otyp)
        res, events = bhito(_world(), obj, otmp, SeqRng())
        assert res == 0, otyp


def test_bhito_default_is_affected():
    # C 2135: res starts at 1; the poly arm now runs (H2b) -- it draws
    # the obj_unpolyable lottery + obj_shudders + the poly_obj draws
    # (mkobj's class walk needs the rnd / rn1 dice surface, so this pin
    # carries the test_zap_h2b _ScriptRng shape inline).
    class _R:
        def __init__(self, *v):
            self.v = list(v)

        def rnd(self, x):
            return 1 + self.v.pop(0) % x

        def rn2(self, x):
            return self.v.pop(0) % x

        def rn1(self, x, y):
            return y + self.v.pop(0) % x

        def rne(self, x, ulevel=1):
            utmp = max(5, ulevel // 3)
            tmp = 1
            while tmp < utmp and not self.rn2(x):
                tmp += 1
            return tmp

        def d(self, n, x):
            return n + sum(self.v.pop(0) % x for _ in range(n))

        def randint(self, a, b):
            return self.v.pop(0)

        def choice(self, seq):
            return self.v.pop(0)

    obj = Item(id="a", otype=ObjectType.FOOD, name="food", pos=(3, 3))
    otmp = _wand(int(ObjType.WAN_POLYMORPH))
    # preset 99 -> obj_unpolyable polyable; 2 -> obj_shudders miss;
    # the rest feed poly_obj's mkobj class walk + mksobj init.
    res, events = bhito(_world(), obj, otmp, _R(99, 2, *([0] * 40)))
    assert res == 1


# ------------------------------------------------------------
# bhitpile (C 2441-2520)
# ------------------------------------------------------------


def test_bhitpile_empty_square():
    # C 2452: no objects -> 0.
    hit, events = bhitpile(_world(), _wand(int(ObjType.WAN_NOTHING)), 3, 3, 0, SeqRng())
    assert hit == 0
    assert events == []


def test_bhitpile_accumulates_no_effect():
    # C 2495: hitanything += (*fhito)(otmp, obj).  Two food items,
    # each hit by a no-effect wand -> 0 + 0 = 0.
    obj1 = Item(id="f1", otype=ObjectType.FOOD, name="food", pos=(3, 3))
    obj2 = Item(id="f2", otype=ObjectType.FOOD, name="food", pos=(3, 3))
    world = _world(items=[obj1, obj2])
    hit, events = bhitpile(world, _wand(int(ObjType.WAN_NOTHING)), 3, 3, 0, SeqRng())
    assert hit == 0


def test_bhitpile_counts_effectful():
    # C 2495: a teleport wand affects each object -> res 1 each -> 2.
    obj1 = Item(id="r1", otype=ObjectType.BOULDER, name="rock", pos=(3, 3))
    obj2 = Item(id="r2", otype=ObjectType.BOULDER, name="rock", pos=(3, 3))
    world = _world(items=[obj1, obj2])
    otmp = _wand(int(ObjType.WAN_TELEPORTATION))
    hit, events = bhitpile(world, otmp, 3, 3, 0, SeqRng(0, 0))
    assert hit == 2


# ------------------------------------------------------------
# bhitm: SPE_DRAIN_LIFE (C 521-544) -- needs the real Rng (monhp_per_lvl
# calls rng.rnd)
# ------------------------------------------------------------


def test_drain_life_drains_level():
    # C 524-543: dmg = monhp_per_lvl; resist(NOTELL); mhp -= dmg;
    # mhpmax -= dmg; if mhpmax <= 0 or m_lev < 1 -> killed, else
    # m_lev-- and the "suddenly seems weaker!" line.
    from core.rnd import Rng

    mon = _goblin(hp=20, max_hp=20, m_lev=3)
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.SPE_DRAIN_LIFE), oclass=int(ObjClass.SPBOOK))
    ret, events = bhitm(world, mon, item, Rng(b"drain"))
    assert ret == 0
    # the level dropped (m_lev 3 -> 2) since max_hp stayed positive
    assert mon.m_lev == 2
    assert mon.max_hp < 20


def test_drain_life_kills_a_level_zero_monster():
    # C 536: m_lev < 1 -> killed.
    from core.rnd import Rng

    mon = _goblin(hp=20, max_hp=20, m_lev=0)
    world = _world(monsters=[mon])
    item = _wand(int(ObjType.SPE_DRAIN_LIFE), oclass=int(ObjClass.SPBOOK))
    ret, events = bhitm(world, mon, item, Rng(b"drain2"))
    assert ret == 0
    assert not mon.alive
