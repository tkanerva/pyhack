"""PLAN-ITEMS phase H wave H2c -- the revival family.

C ground truth (NetHack/src/zap.c, re-read this session):

  probe_objchain       611-623   probe_monster       625-640
  get_obj_location     653-689   get_mon_location    691-709
  montraits            712-827   get_container_location 840-859
  zombie_can_dig       862-875   revive              883-1154
  revive_egg           1156-1166 unturn_dead         1169-1236
  unturn_you           1238-1249 corpse_revive_type  mkobj.c 2143-2155

Call sites wired this wave: bhitm 243-262 (the registry arm yields
UnturnDeadEvent then the rnd(8) resist), bhito 2346-2406 (the
resurrected / disappears / appears / reviving ladder), zapyourself
2917-2921 (unturn_you).  The old registry pin in test_zap_intents.py
("turned and flees" / "is unaffected") was re-grounded: C prints
NEITHER line (the flee call is the named skip zap.c 259).
"""

from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.monst_defs import PM_HUMAN_ZOMBIE, PM_KOBOLD_ZOMBIE
from core.objects import ObjType
from core.objects_defs import ObjClass
from core.revive import (
    corpse_revive_type,
    get_container_location,
    get_mon_location,
    get_obj_location,
    montraits,
    revive,
    revive_egg,
    unturn_dead,
    unturn_you,
    zombie_can_dig,
)
from core.types import Item, ObjectType, TerrainType, you
from core.vision import vision_recalc
from conftest import SeqRng, make_hero, make_map, make_monster, make_world


def _world(hero=None, monsters=(), items=()):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
        monsters=list(monsters),
        items=list(items),
    )


def _sight(w):
    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]


def _corpse(w, corpsenm, pos=None, carrier=None, quan=1, **kw):
    it = Item(
        id=kw.pop("id", "corp_0"),
        otype=ObjectType.FOOD,
        name="corpse",
        otyp=int(ObjType.CORPSE),
        oclass=int(ObjClass.FOOD),
        quan=quan,
        corpsenm=corpsenm,
        pos=pos,
        carrier=carrier,
        lev=w.lev,
        **kw,
    )
    w.items[it.id] = it
    if carrier is not None:
        w.actors[carrier].inventory.append(it)
    return it


# ------------------------------------------------------------
# the location probes (653-709, 840-859)
# ------------------------------------------------------------


def test_get_obj_location_floor_and_pack():
    """C 653-689: a floor corpse answers its own square; a carried
    one answers the carrier's; a hero-pack item answers the hero's."""
    w = _world()
    hero = w.hero
    floor = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="f_0")
    assert get_obj_location(w, floor) == (True, 3, 2)
    carried = _corpse(w, PM_KOBOLD_ZOMBIE, carrier=hero.id, id="c_0")
    assert get_obj_location(w, carried) == (True, hero.pos[0], hero.pos[1])


def test_get_obj_location_free():
    """C 663-665: an unplaced corpse (OBJ_FREE) is not locatable --
    (False, 0, 0), not an exception."""
    w = _world()
    loose = _corpse(w, PM_KOBOLD_ZOMBIE, id="l_0")
    assert get_obj_location(w, loose) == (False, 0, 0)


def test_get_mon_location_hero_and_steed():
    """C 691-709: the hero and the hero's steed answer the hero's
    square; a plain monster answers its own."""
    w = _world()
    hero = w.hero
    assert get_mon_location(w, hero) == (True, hero.pos[0], hero.pos[1])
    mon = make_monster(pos=(7, 3))
    w.actors[mon.id] = mon
    assert get_mon_location(w, mon) == (True, 7, 3)
    # the steed arm: mount it on the hero, then the steed answers the
    # hero's square
    you(hero).usteed = mon.id
    assert get_mon_location(w, mon) == (True, hero.pos[0], hero.pos[1])


def test_get_container_location_outermost():
    """C 840-859: the walk climbs to the OUTERMOST container; a
    floor box answers (None, OBJ_FLOOR)."""
    from core.revive import OBJ_FLOOR

    w = _world()
    box = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(4, 4), id="box_0")
    box.otyp = int(ObjType.LARGE_BOX)
    inner = _corpse(w, PM_KOBOLD_ZOMBIE, id="in_0")
    inner.contents = []
    box.contents = [inner.id]
    _carrier, loc = get_container_location(w, inner)
    assert loc == OBJ_FLOOR
    assert _carrier is None


def test_zombie_can_dig_terrain():
    """C 862-875: a plain floor square is diggable; a non-ROOM / CORR
    / GRAVE square is not."""
    w = _world()
    assert zombie_can_dig(w, 5, 3) is True
    w.map.tiles[0][0].typ = TerrainType.STONE
    assert zombie_can_dig(w, 0, 0) is False


# ------------------------------------------------------------
# corpse_revive_type / montraits (the no-omonst divergence)
# ------------------------------------------------------------


def test_corpse_revive_type_is_corpsenm():
    """C mkobj.c 2143-2155: without an omonst the answer is the
    corpse's own corpsenm."""
    w = _world()
    c = _corpse(w, PM_KOBOLD_ZOMBIE, id="crt_0")
    assert corpse_revive_type(c) == PM_KOBOLD_ZOMBIE


def test_montraits_always_none():
    """C 712-827: no saved-mtraits state, so the arm always answers
    None (the named skip revival-traits)."""
    w = _world()
    c = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="mt_0")
    assert montraits(w, c, (3, 2)) is None


# ------------------------------------------------------------
# revive (883-1154)
# ------------------------------------------------------------


def test_revive_plain_makemon_arm():
    """C 986-1013 + 1119-1151: a kobold-zombie corpse on the floor
    revives through the plain makemon arm (NOCOUNTBIRTH); the corpse
    is deleted (delobj, force) and the monster stands on the square
    with mrevived set."""
    w = _world()
    _sight(w)
    c = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="r_0")
    mtmp, events = revive(w, c, True, SeqRng(0, 0, 0, 0))
    assert mtmp is not None
    assert mtmp.mdata is MONS[PM_KOBOLD_ZOMBIE]
    assert mtmp.mrevived is True
    assert mtmp.pos == (3, 2)
    assert "r_0" not in w.items  # delobj removed the corpse
    assert events == []  # revive itself stays silent


def test_revive_non_corpse_refused():
    """C 900-903: the impossible() arm -- a non-corpse revives
    nothing."""
    w = _world()
    notcorpse = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="n_0")
    notcorpse.otyp = int(ObjType.EGG)
    mtmp, events = revive(w, notcorpse, True, SeqRng())
    assert mtmp is None
    assert events == []


def test_revive_norevive_twitches():
    """C 971-977: a norevive corpse twitches feebly (cansee-gated) and
    revives nothing."""
    w = _world()
    _sight(w)
    c = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="nr_0", norevive=True)
    mtmp, events = revive(w, c, True, SeqRng())
    assert mtmp is None
    assert any("twitches feebly" in e.text for e in events)
    assert "nr_0" in w.items  # the corpse survives


def test_revive_locked_container_refused():
    """C 947-959: a locked container refuses the revival."""
    w = _world()
    box = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="lb_0")
    box.otyp = int(ObjType.LARGE_BOX)
    box.olocked = True
    c = _corpse(w, PM_KOBOLD_ZOMBIE, id="lc_0")
    box.contents = [c.id]
    mtmp, events = revive(w, c, True, SeqRng())
    assert mtmp is None
    assert events == []


def test_revive_zombie_arm_hp100():
    """C 986-1003: cant_revive turns the GUARD into a human zombie;
    the zombie arm sets hp = hpmax = 100 and adjusts speed +2."""
    from core.monst_data import PM_NAMES as NAMES

    w = _world()
    _sight(w)
    guard_idx = NAMES.index("guard")
    c = _corpse(w, guard_idx, pos=(3, 2), id="gz_0")
    mtmp, events = revive(w, c, True, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    assert mtmp is not None
    assert mtmp.mdata is MONS[PM_HUMAN_ZOMBIE]
    assert mtmp.hp == 100 and mtmp.max_hp == 100


def test_revive_stack_splits_one_off():
    """C 1025-1027: a stack of 2 corpses revives one and the other
    survives with quan 1."""
    w = _world()
    _sight(w)
    c = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="st_0", quan=2)
    mtmp, events = revive(w, c, True, SeqRng(0, 0, 0, 0))
    assert mtmp is not None
    assert "st_0" in w.items  # splitobj kept one of two
    assert w.items["st_0"].quan == 1


# ------------------------------------------------------------
# revive_egg (1156-1166)
# ------------------------------------------------------------


def test_revive_egg_gates():
    """C 1162-1165: only an EGG with a real (non-extinct) corpsenm
    would hatch; the hatch timer itself is the named skip (timers),
    so the call is draw-free for every input."""
    w = _world()
    egg = _corpse(w, PM_KOBOLD_ZOMBIE, id="eg_0")
    egg.otyp = int(ObjType.EGG)
    revive_egg(w, egg)  # no raise, no draws
    notegg = _corpse(w, PM_KOBOLD_ZOMBIE, id="ne_0")
    revive_egg(w, notegg)  # the otyp gate


# ------------------------------------------------------------
# unturn_dead (1169-1236) / unturn_you (1238-1249)
# ------------------------------------------------------------


def test_unturn_dead_revives_carried_corpse():
    """C 1169-1236: the carried corpse revives (norevive cleared,
    restored only on failure) and the "suddenly comes alive" line
    rides when the pack is seen."""
    w = _world()
    _sight(w)
    hero = w.hero
    c = _corpse(w, PM_KOBOLD_ZOMBIE, carrier=hero.id, id="ud_0", norevive=True)
    events = unturn_dead(w, hero, you=True, by_hero=True, rng=SeqRng(0, 0, 0, 0))
    assert "ud_0" not in w.items
    # C 1220-1224: the verb is nonliving(mtmp2->data) ? "reanimates"
    # : "comes alive" -- a kobold zombie IS undead, so the line reads
    # "suddenly reanimates".
    assert any("suddenly reanimates" in e.text for e in events)
    # the norevive override: the flag was CLEARED before the revival
    # and restored ONLY on failure (C 1202-1204 / 1229) -- the
    # revival succeeded, so it stays cleared.
    assert c.norevive is False


def test_unturn_dead_norevive_restored_on_failure():
    """C 1202-1204 + 1229: a FAILED revival restores the saved
    norevive flag (the corpse is intact)."""
    w = _world()
    hero = w.hero
    c = _corpse(w, PM_KOBOLD_ZOMBIE, carrier=hero.id, id="nf_0", norevive=True)
    # make the revival fail: genocide the corpse's species --
    # makemon refuses it (the G_GENOD gate) and mtmp stays NULL, the
    # one reliable post-enexto failure (a norevive corpse would be
    # refused EARLIER, but unturn_dead clears the flag first).
    from core.monst_defs import G_GENOD

    w.mon_state.mvitals[PM_KOBOLD_ZOMBIE].mvflags |= G_GENOD
    # the corpse is at the hero's square, so MON_AT fires and enexto
    # draws (a good-square walk, one rn2 per candidate batch) before
    # makemon refuses the genocided species.
    unturn_dead(w, hero, you=True, by_hero=True, rng=SeqRng(*[0] * 12))
    assert "nf_0" in w.items  # the corpse survived
    assert c.norevive is True  # restored on failure


def test_unturn_you_live_hero_shudders():
    """C 1238-1249: a living hero zapping undead turning at himself
    hears "You shudder in dread." and revives nothing extra."""
    w = _world()
    _sight(w)
    hero = w.hero
    hero.mdata = MONS[PM_NAMES.index("human")]
    events = unturn_you(w, SeqRng())
    assert any("shudder in dread" in e.text for e in events)
    assert hero.stunned == 0


def test_unturn_you_undead_hero_stunned():
    """C 1243-1245: an undead hero feels "frightened and stunned"
    and is stunned for (HStun & TIMEOUT) + rnd(30)."""
    w = _world()
    _sight(w)
    hero = w.hero
    hero.mdata = MONS[PM_NAMES.index("skeleton")]
    hero.stunned = 5
    events = unturn_you(w, SeqRng(29))
    assert any("frightened and even more stunned" in e.text for e in events)
    # C 1245: make_stunned((HStun & TIMEOUT) + rnd(30)) -- the port's
    # roll(rng, 30) is randint(1, 30); preset 29 -> 29, so 5 + 29.
    assert hero.stunned == 5 + 29


# ------------------------------------------------------------
# the call sites: bhitm 243-262 / bhito 2346-2406 / zapyourself
# 2917-2921
# ------------------------------------------------------------


def _wand(otyp, spe=1):
    return Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=spe,
        otyp=otyp,
        oclass=int(ObjClass.WAND),
        carrier="player",
    )


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def test_bhitm_undead_turning_arm_revives_then_hurts():
    """C 243-262: the bhitm inline arm -- unturn_dead first (a
    carried corpse revives, the "suddenly reanimates" line rides),
    then the undead's rnd(8) through resist(NOTELL).  Draws: the
    makemon chain (4 presets, the probe's shape), then rnd(8), then
    the resist lottery."""
    from core.monst import MONS
    from core.monst_defs import PM_KOBOLD_ZOMBIE
    from core.zap import bhitm

    w = _world()
    _sight(w)
    # the target carries its row (is_undead reads mflags2, the
    # mondata query -- a flat monster would take the resist() early
    # return and never draw the lottery); a goblin zombie is undead.
    # C 246 revives the HIT monster's own pack, so the corpse rides
    # the target, not the hero.
    from core.monst_defs import PM_KOBOLD_ZOMBIE as _KZ

    target = make_monster(pos=(8, 4), hp=8, max_hp=8, mdata=MONS[_KZ], mnum=_KZ)
    w.actors[target.id] = target
    _corpse(w, PM_KOBOLD_ZOMBIE, carrier=target.id, id="bm_0")
    item = _wand(int(ObjType.WAN_UNDEAD_TURNING))
    # draws (measured with a counting rng): the revival's makemon
    # chain draws THREE (randint 0,7 x3 -- NO_MINVENT|NOWAIT|NOMSG
    # suppresses the rest), then rnd(8) -- SeqRng answers presets
    # VERBATIM, so preset 4 IS the damage (4) -- then the resist
    # lottery (preset 0, mr 0: no resist).
    rng = SeqRng(0, 0, 0, 4, 0)
    ret, events = bhitm(w, target, item, rng)
    assert "bm_0" not in w.items  # the carried corpse revived
    # C 1179: youseeit = is_u ? TRUE : canseemon(mon) -- with sight
    # (the _sight fixture) the hero sees the target, so the seen
    # shape rides: "a kobold zombie corpse suddenly reanimates!".
    assert any("suddenly reanimates" in t for t in _texts(events))
    # C 251: rnd(8) = 4 damage (the verbatim preset); C prints NO
    # line for the hit itself (resist NOTELL), so no "turned and
    # flees" text:
    assert target.hp == 4


def test_bhito_undead_turning_resurrects():
    """C 2346-2406: the bhito arm -- a floor corpse revives through
    revive() (the plain makemon arm) and the "is resurrected!" line
    rides (the hero sees both the corpse's square and the monster).
    Draws: the makemon chain only."""
    from core.zap import bhito

    w = _world()
    _sight(w)
    c = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="bo_0")
    wand = _wand(int(ObjType.WAN_UNDEAD_TURNING))
    rng = SeqRng(0, 0, 0, 0)
    res, events = bhito(w, c, wand, rng)
    assert res == 1  # C 2135: affected by default
    assert "bo_0" not in w.items
    texts = _texts(events)
    assert any("is resurrected!" in t for t in texts)


def test_bhito_undead_turning_egg_noop():
    """C 2348-2349: an egg hitting the wand calls revive_egg (the
    hatch timer is the named skip) -- res stays 1, no monster."""
    from core.zap import bhito

    w = _world()
    egg = _corpse(w, PM_KOBOLD_ZOMBIE, pos=(3, 2), id="bg_0")
    egg.otyp = int(ObjType.EGG)
    wand = _wand(int(ObjType.WAN_UNDEAD_TURNING))
    res, events = bhito(w, egg, wand, SeqRng())
    assert res == 1
    assert "bg_0" in w.items  # eggs do not vanish
    assert _texts(events) == []


def test_zapyourself_undead_turning_shudders():
    """C 2917-2921: the hero zaps himself -- learn_it, then
    unturn_you: a living hero hears "You shudder in dread." and the
    disclosure tail discovers the wand."""
    from core.zap import zapyourself

    w = _world()
    _sight(w)
    hero = w.hero
    wand = _wand(int(ObjType.WAN_UNDEAD_TURNING))
    hero.inventory.append(wand)
    w.items[wand.id] = wand
    damage, events = zapyourself(w, wand, True, SeqRng())
    assert damage == 0
    assert any("shudder in dread" in t for t in _texts(events))


# ------------------------------------------------------------
# the probes (611-640)
# ------------------------------------------------------------


def test_probe_monster_empty_pack():
    """C 625-640: a monster with an empty pack answers "the <name> is
    not carrying anything."."""
    from core.revive import probe_monster

    w = _world()
    mon = make_monster(pos=(8, 4))
    w.actors[mon.id] = mon
    events = probe_monster(w, mon)
    assert any("is not carrying anything" in e.text for e in events)


def test_probe_objchain_marks_known():
    """C 611-623: the carried chain is observed; a tin gets ``known``,
    a box / statue gets ``lknown`` + ``cknown``."""
    from core.revive import probe_objchain

    w = _world()
    hero = w.hero
    tin = _corpse(w, PM_KOBOLD_ZOMBIE, carrier=hero.id, id="tin_0")
    tin.otyp = int(ObjType.TIN)
    probe_objchain(w, tin)
    assert tin.known is True
    box = _corpse(w, PM_KOBOLD_ZOMBIE, carrier=hero.id, id="box_1")
    box.otyp = int(ObjType.LARGE_BOX)
    probe_objchain(w, box)
    assert box.lknown is True and box.cknown is True


def test_probe_monster_with_pack_walks_chain():
    """C 627-633: a monster WITH a pack walks the carried chain
    (observe_object every link); the minventory display half is the
    named skip, so no "not carrying" line rides."""
    from core.revive import probe_monster

    w = _world()
    mon = make_monster(pos=(8, 4))
    w.actors[mon.id] = mon
    it = _corpse(w, PM_KOBOLD_ZOMBIE, carrier=mon.id, id="pc_0")
    events = probe_monster(w, mon)
    assert events == []  # the pack path is display-only (named skip)
    assert it.known is False  # a corpse is not a tin / box / statue
