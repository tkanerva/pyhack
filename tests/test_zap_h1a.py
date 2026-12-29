"""PLAN-ITEMS phase H wave H1a -- the zap.c dispatch ends.

C ground truth (NetHack/src/zap.c, verified this session):
  zappable 2527-2536, learnwand 122-151, zapnodir 2552-2616,
  backfire 2618-2628, do_enlightenment_effect 2538-2546,
  zapsetup 3428-3432 / zapwrapup 3434-3441, skiprange 3592-3602,
  exclam 3560-3567 / hit 3569-3582 / miss 3584-3590,
  maybe_explode_trap 3607-3637, resist 6113-6172,
  ubuzz 4772-4776 / buzz 4778-4782, ubreatheu 3030-3036,
  boxlock_invent 2699-2716.  hack.h 1427-1428: WAND_BACKFIRE_CHANCE
  100, WAND_WREST_CHANCE 121.

Draw budget: exercise() draws ONE draw per call (attrib.py 791);
zappable's wrest draws only when spe == 0 (and not when spe < 0);
skiprange draws rnd(tr) only when tr > 0, then rnd(3) always;
resist draws rn2(100 + alev - dlev) once.
"""

from core.events import DamageEvent, MessageEvent
from core.mondata_data import PM_BABY_GRAY_DRAGON
from core.monst import MONS, PM_GOBLIN
from core.monst_defs import AD_FIRE
from core.objects import ObjClass, ObjType
from core.types import (
    Direction,
    Item,
    Monster,
    ObjectType,
    Trap,
    TrapType,
    WandType,
    you,
)
from core.zap import (
    ZapEffect,
    ZapSpec,
    backfire,
    boxlock_invent,
    buzz,
    do_enlightenment_effect,
    exclam,
    hit_line,
    learnwand,
    lightdamage,
    maybe_explode_trap,
    miss_line,
    resist,
    skiprange,
    ubreatheu,
    ubuzz,
    zapnodir,
    zappable,
    zapsetup,
    zapwrapup,
)
from conftest import SeqRng, make_hero, make_map, make_monster, make_world


def _wand(wand_type, spe=1, otyp=0, dknown=False, name="Wand"):
    return Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name=name,
        spe=spe,
        wand_type=wand_type,
        otyp=otyp,
        oclass=int(ObjClass.WAND),
        dknown=dknown,
        carrier="player",
    )


def _world(hero=None, monsters=(), traps=(), items=()):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
        monsters=list(monsters),
        traps=list(traps),
        items=list(items),
    )


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# zappable (2527-2536)
# ------------------------------------------------------------


def test_zappable_spends_a_charge():
    w = _world()
    wand = _wand(WandType.FIRE, spe=3)
    ok, events = zappable(w, wand, SeqRng())
    assert ok is True
    assert wand.spe == 2
    assert events == []


def test_zappable_wrest_from_empty_wand():
    w = _world()
    wand = _wand(WandType.FIRE, spe=0)
    # rn2(121) == 0: the wrest succeeds
    ok, events = zappable(w, wand, SeqRng(0))
    assert ok is True
    assert wand.spe == -1
    assert _texts(events) == ["You wrest one last charge from the worn-out wand."]


def test_zappable_wrest_failure_leaves_spe():
    w = _world()
    wand = _wand(WandType.FIRE, spe=0)
    # rn2(121) == 1: the wrest fails, no draw beyond it
    ok, events = zappable(w, wand, SeqRng(1))
    assert ok is False
    assert wand.spe == 0
    assert events == []


def test_zappable_negative_spe_fails_without_draw():
    w = _world()
    wand = _wand(WandType.FIRE, spe=-1)
    # C 2530: spe < 0 short-circuits before the rn2 draw
    ok, events = zappable(w, wand, SeqRng())
    assert ok is False
    assert wand.spe == -1
    assert events == []


# ------------------------------------------------------------
# learnwand (122-151)
# ------------------------------------------------------------


def test_learnwand_spellbook_suppressed():
    w = _world()
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name="Book",
        otyp=int(ObjType.SPE_MAGIC_MISSILE),
        oclass=int(ObjClass.SPBOOK),
    )
    learnwand(w, book)
    assert int(ObjType.SPE_MAGIC_MISSILE) not in w.obj_tables.name_known
    assert int(ObjType.SPE_MAGIC_MISSILE) not in w.obj_tables.encountered


def test_learnwand_discovers_known_item():
    w = _world()
    wand = _wand(WandType.FIRE, otyp=int(ObjType.WAN_FIRE), dknown=True)
    learnwand(w, wand)
    assert int(ObjType.WAN_FIRE) in w.obj_tables.name_known
    assert int(ObjType.WAN_FIRE) in w.obj_tables.encountered


def test_learnwand_unseen_item_only_observes():
    w = _world()
    wand = _wand(WandType.FIRE, otyp=int(ObjType.WAN_FIRE), dknown=False)
    learnwand(w, wand)
    assert int(ObjType.WAN_FIRE) not in w.obj_tables.name_known
    assert int(ObjType.WAN_FIRE) in w.obj_tables.encountered


def test_learnwand_blind_hero_does_not_observe():
    # C's learnwand (zap.c 140-148): a blind hero skips observe_object,
    # but makeknown(otyp) still runs on a dknown item -- and C's
    # makeknown is discover_object(otyp, TRUE, TRUE, TRUE) (hack.h
    # 1547), so the type is marked ENCOUNTERED too.
    hero = make_hero()
    hero.blind = 3
    w = _world(hero=hero)
    wand = _wand(WandType.FIRE, otyp=int(ObjType.WAN_FIRE), dknown=True)
    learnwand(w, wand)
    assert int(ObjType.WAN_FIRE) in w.obj_tables.name_known
    assert int(ObjType.WAN_FIRE) in w.obj_tables.encountered


def test_learnwand_already_discovered_marks_seen():
    w = _world()
    w.obj_tables.name_known.add(int(ObjType.WAN_FIRE))
    wand = _wand(WandType.FIRE, otyp=int(ObjType.WAN_FIRE), dknown=False)
    learnwand(w, wand)
    assert int(ObjType.WAN_FIRE) in w.obj_tables.encountered


# ------------------------------------------------------------
# zapsetup / zapwrapup (3428-3441)
# ------------------------------------------------------------


def test_zapsetup_clears_obj_zapped():
    w = _world()
    w.obj_zapped = True
    zapsetup(w)
    assert w.obj_zapped is False


def test_zapwrapup_announces_and_clears():
    w = _world()
    w.obj_zapped = True
    events = zapwrapup(w)
    assert _texts(events) == ["You feel shuddering vibrations."]
    assert w.obj_zapped is False


def test_zapwrapup_quiet_when_clear():
    w = _world()
    assert zapwrapup(w) == []
    assert w.obj_zapped is False


# ------------------------------------------------------------
# do_enlightenment_effect (2538-2546)
# ------------------------------------------------------------


def test_do_enlightenment_effect():
    w = _world()
    # exercise(A_WIS, TRUE) draws one draw; WIS 12 -> rn2(19) 5 is
    # not > 12, so no ability change -- the draw is still spent.
    events = do_enlightenment_effect(w, SeqRng(5))
    assert _texts(events) == [
        "You feel self-knowledgeable...",
        "The feeling subsides.",
    ]


# ------------------------------------------------------------
# backfire (2618-2628)
# ------------------------------------------------------------


def test_backfire_dice_and_useup():
    hero = make_hero()
    w = _world(hero=hero)
    wand = _wand(WandType.FIRE, spe=2, name="wand of fire")
    w.items["wand_0"] = wand
    hero.inventory.append(wand)
    # d(spe + 2, 6) = d(4, 6): four 3s = 12; exercise(A_STR, FALSE)
    # draws one draw (-rn2(2) == 0 when the draw is 0)
    events = backfire(w, "player", wand, SeqRng(3, 3, 3, 3, 0))
    assert _texts(events) == ["The wand of fire suddenly explodes!"]
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 12
    assert "wand_0" not in w.items
    assert wand not in hero.inventory


# ------------------------------------------------------------
# skiprange (3592-3602)
# ------------------------------------------------------------


def test_skiprange():
    # range 12: tr = 3, rnd(3) = 3 (SeqRng 2 -> _rn2+1) -> tmp = 9;
    # skipend = 9 - (9//4) * rnd(3) = 9 - 2 * 2 (SeqRng 1 -> 2) = 5
    assert skiprange(12, SeqRng(2, 1)) == (9, 5)


def test_skiprange_small_range_draws_only_rnd3():
    # range 3: tr = 0, no first draw; tmp = 3; skipend = 3 -
    # (3//4) * rnd(3) = 3 >= tmp -> clamped to 2
    assert skiprange(3, SeqRng(1)) == (3, 2)


# ------------------------------------------------------------
# exclam / hit / miss (3560-3590)
# ------------------------------------------------------------


def test_exclam_punctuation():
    assert exclam(-1) == "?"
    assert exclam(0) == "."
    assert exclam(4) == "."
    assert exclam(5) == "!"
    assert exclam(100) == "!"


def test_hit_and_miss_lines():
    assert (
        hit_line("bolt of fire", "goblin", "!") == "The bolt of fire hits the goblin!"
    )
    assert (
        hit_line("bolt of fire", "goblin", ".", verbose=False)
        == "The bolt of fire hits it."
    )
    assert miss_line("bolt of fire", "goblin") == "The bolt of fire misses the goblin."
    assert (
        miss_line("bolt of fire", "goblin", verbose=False)
        == "The bolt of fire misses it."
    )


# ------------------------------------------------------------
# zapnodir (2552-2616)
# ------------------------------------------------------------


def test_zapnodir_light():
    w = _world()
    wand = _wand(None, otyp=int(ObjType.WAN_LIGHT), dknown=True)
    events = zapnodir(w, wand, SeqRng())
    assert "A lit field surrounds you!" in _texts(events)
    assert int(ObjType.WAN_LIGHT) in w.obj_tables.name_known
    assert you(w.hero).urexp == 10  # more_experienced(0, 10): 4*0 + 10


def test_zapnodir_secret_door_detection():
    w = _world()
    wand = _wand(None, otyp=int(ObjType.WAN_SECRET_DOOR_DETECTION), dknown=True)
    events = zapnodir(w, wand, SeqRng())
    assert _texts(events) == ["You don't find anything."]


def test_zapnodir_stasis_keeps_longest():
    w = _world()
    w.turn = 100
    wand = _wand(None, otyp=int(ObjType.WAN_STASIS))
    zapnodir(w, wand, SeqRng(20))  # rn1(21, 10) = 30 -> until 130
    assert w.stasis_until == 130
    zapnodir(w, wand, SeqRng(0))  # rn1(21, 10) = 10 -> until 110, shorter
    assert w.stasis_until == 130


def test_zapnodir_create_monster():
    w = _world()
    wand = _wand(None, otyp=int(ObjType.WAN_CREATE_MONSTER), dknown=True)
    # makemon / enexto draw through rng.rn2 (the real Rng, not a
    # SeqRng) -- exercise the arm with a seeded game Rng.
    from core.rnd import Rng

    events = zapnodir(w, wand, Rng(b"h1a"))
    assert isinstance(events, list)
    assert len(w.actors) >= 1


def test_zapnodir_wishing_lucky_discovers():
    # C 2590-2598: Luck + rn2(5) >= 0 -> no message, known = dknown,
    # makewish (named skip, H3).  Seed luck >= 1 so any rn2(5) draw
    # keeps the sum >= 0 and the arm is deterministic.
    w = _world()
    you(w.hero).uluck = 1
    wand = _wand(None, otyp=int(ObjType.WAN_WISHING), dknown=True)
    events = zapnodir(w, wand, SeqRng(4))
    assert _texts(events) == []
    assert int(ObjType.WAN_WISHING) in w.obj_tables.name_known


def test_zapnodir_wishing_unlucky_nothing_happens():
    # C 2590-2592: Luck + rn2(5) < 0 -> the failure line, known = FALSE.
    # luck -5 + rn2(5) (max 4) is always < 0.
    w = _world()
    you(w.hero).uluck = -5
    wand = _wand(None, otyp=int(ObjType.WAN_WISHING), dknown=True)
    events = zapnodir(w, wand, SeqRng(4))
    assert _texts(events) == ["Unfortunately, nothing happens."]
    assert int(ObjType.WAN_WISHING) not in w.obj_tables.name_known


def test_zapnodir_enlightenment():
    w = _world()
    wand = _wand(None, otyp=int(ObjType.WAN_ENLIGHTENMENT), dknown=True)
    events = zapnodir(w, wand, SeqRng(5))  # exercise draw
    assert "You feel self-knowledgeable..." in _texts(events)
    assert int(ObjType.WAN_ENLIGHTENMENT) in w.obj_tables.name_known


def test_zapnodir_unknown_wand_does_nothing():
    w = _world()
    wand = _wand(None, otyp=int(ObjType.WAN_NOTHING))
    assert zapnodir(w, wand, SeqRng()) == []


# ------------------------------------------------------------
# resist (6113-6172)
# ------------------------------------------------------------


def test_resist_wand_alev_and_halving():
    gob = make_monster(kind="goblin", pos=(8, 4), mdata=MONS[PM_GOBLIN])
    gob.m_lev = 5
    gob.hp = 8
    w = _world(monsters=[gob])
    # alev 12 (wand), dlev 5: rn2(100 + 12 - 5) = rn2(107).  Drive
    # the draw to mr - 1 (resists) when the goblin's mr > 0, so the
    # halving arm is always exercised; otherwise drive it past mr.
    if MONS[PM_GOBLIN].mr > 0:
        resisted, events = resist(
            w, gob, ObjClass.WAND, 10, rng=SeqRng(MONS[PM_GOBLIN].mr - 1)
        )
        assert resisted is True
        assert events[0].amount == 5  # (10 + 1) // 2
    else:
        resisted, events = resist(w, gob, ObjClass.WAND, 10, rng=SeqRng(3))
        assert resisted is False
        assert events[0].amount == 10


def test_resist_spell_uses_hero_level():
    gob = make_monster(kind="goblin", pos=(8, 4), mdata=MONS[PM_GOBLIN])
    gob.m_lev = 1
    w = _world(monsters=[gob])
    you(w.hero).ulevel = 3
    # alev = hero level 3, dlev 1: rn2(100 + 3 - 1) = rn2(102);
    # the goblin's mr is in the table -- drive the draw to mr-1
    # (resists) when mr > 0, else to 0 and expect no resistance.
    if MONS[PM_GOBLIN].mr > 0:
        resisted, events = resist(
            w, gob, ObjClass.SPBOOK, 4, rng=SeqRng(MONS[PM_GOBLIN].mr - 1)
        )
        assert resisted is True
        assert events[0].amount == 2
    else:
        resisted, events = resist(w, gob, ObjClass.SPBOOK, 4, rng=SeqRng(0))
        assert resisted is False
        assert events[0].amount == 4


def test_resist_dlev_clamped_to_50():
    gob = make_monster(kind="goblin", pos=(8, 4), mdata=MONS[PM_GOBLIN])
    gob.m_lev = 80
    w = _world(monsters=[gob])
    # dlev clamped to 50: alev 12 (wand) -> rn2(100 + 12 - 50) =
    # rn2(62) = 61; 61 < mr is False for any mr <= 61
    resisted, events = resist(w, gob, ObjClass.WAND, 6, rng=SeqRng(61))
    assert resisted is False
    assert events[0].amount == 6


def test_resist_flat_stat_monster_never_resists():
    gob = make_monster(kind="goblin", pos=(8, 4))  # mdata None
    w = _world(monsters=[gob])
    resisted, events = resist(w, gob, ObjClass.WAND, 5, rng=SeqRng())
    assert resisted is False
    assert events[0].amount == 5


def test_resist_zero_damage_draws_but_emits_no_event():
    gob = make_monster(kind="goblin", pos=(8, 4), mdata=MONS[PM_GOBLIN])
    gob.m_lev = 1
    w = _world(monsters=[gob])
    # alev 12 (wand), dlev 1: rn2(111) = 0 -- resists iff mr > 0
    resisted, events = resist(w, gob, ObjClass.WAND, 0, rng=SeqRng(0))
    assert resisted == (MONS[PM_GOBLIN].mr > 0)
    assert events == []  # halved zero is still zero; no DamageEvent


def test_resist_damage_does_not_double_resist():
    # F7: C's resist() subtracts mhp DIRECTLY (zap.c 6162-6163) -- the
    # lottery result is the ONLY resistance test.  The port's choke
    # point re-tests resists() on every DamageEvent, so the emitted
    # event must NOT be typed MAGIC_MISSILE (a magic-resistant monster
    # would resist twice).  A baby gray dragon (mr > 0, resists_magm)
    # lottery-resists; the applied hp loss must be the halved damage,
    # not zero.
    from core.rules import process_events
    from core.types import DamageType

    baby = Monster(
        id="baby_0",
        name="baby gray dragon",
        pos=(8, 4),
        hp=20,
        max_hp=20,
        ac=2,
        mdata=MONS[PM_BABY_GRAY_DRAGON],
        m_lev=1,
    )
    w = _world(monsters=[baby])
    resisted, events = resist(w, baby, ObjClass.WAND, 10, rng=SeqRng(0))
    assert resisted is True
    assert events[0].damage_type is DamageType.MELEE
    process_events(w, events, SeqRng())
    assert baby.hp == 20 - 5  # (10 + 1) // 2, applied once


# ------------------------------------------------------------
# maybe_explode_trap (3607-3637)
# ------------------------------------------------------------


def test_maybe_explode_trap_undestroyable_reveals():
    trap = Trap(id="trap_0", trap_type=TrapType.MAGIC_PORTAL, pos=(5, 4))
    w = _world(traps=[trap])
    wand = _wand(WandType.CANCELLATION, otyp=int(ObjType.WAN_CANCELLATION))
    from core.vision import vision_recalc

    vision_recalc(w)  # the hero sees (5, 4) from (6, 4) on an open map
    events, learn_it = maybe_explode_trap(w, trap, wand, SeqRng())
    assert events == []
    assert learn_it is True  # C 3620-3623: cansee -> tseen + learn
    assert trap.seen is True
    assert "trap_0" in w.traps


def test_maybe_explode_trap_undestroyable_invisible_no_reveal():
    # F4 / C 3620: the reveal AND the learn flag are cansee-gated --
    # an invisible portal square reveals nothing and teaches nothing.
    import core.zap as zap_mod

    trap = Trap(id="trap_0", trap_type=TrapType.MAGIC_PORTAL, pos=(5, 4))
    w = _world(traps=[trap])
    wand = _wand(WandType.CANCELLATION, otyp=int(ObjType.WAN_CANCELLATION))
    original = zap_mod.can_see
    zap_mod.can_see = lambda world, pos: False
    try:
        events, learn_it = maybe_explode_trap(w, trap, wand, SeqRng())
    finally:
        zap_mod.can_see = original
    assert events == []
    assert learn_it is False
    assert trap.seen is False
    assert "trap_0" in w.traps


def test_maybe_explode_trap_non_cancellation_noop():
    trap = Trap(id="trap_0", trap_type=TrapType.MAGIC_TRAP, pos=(5, 4))
    w = _world(traps=[trap])
    wand = _wand(WandType.FIRE, otyp=int(ObjType.WAN_FIRE))
    events, learn_it = maybe_explode_trap(w, trap, wand, SeqRng())
    assert events == [] and learn_it is False
    assert "trap_0" in w.traps


def test_maybe_explode_trap_magical_explodes_and_deletes():
    trap = Trap(id="trap_0", trap_type=TrapType.MAGIC_TRAP, pos=(5, 4))
    w = _world(traps=[trap])
    wand = _wand(WandType.CANCELLATION, otyp=int(ObjType.WAN_CANCELLATION))
    from core.vision import vision_recalc

    vision_recalc(w)
    # damage = 20 + d(3, 6): three 2s = 26; explode_generic's
    # per-square resist draws only fire on monster squares (none
    # here) -- the hero is at (6, 4), caught in the 3x3.
    events, learn_it = maybe_explode_trap(w, trap, wand, SeqRng(2, 2, 2))
    assert learn_it is True
    assert "trap_0" not in w.traps
    assert "Boom!" in _texts(events)


def test_maybe_explode_trap_magical_invisible_explodes_but_unlearnt():
    # F4 / C 3626-3634: the explosion and the deltrap run REGARDLESS
    # of sight; only the learn flag is cansee-gated.
    import core.zap as zap_mod

    trap = Trap(id="trap_0", trap_type=TrapType.MAGIC_TRAP, pos=(5, 4))
    w = _world(traps=[trap])
    wand = _wand(WandType.CANCELLATION, otyp=int(ObjType.WAN_CANCELLATION))
    original = zap_mod.can_see
    zap_mod.can_see = lambda world, pos: False
    try:
        events, learn_it = maybe_explode_trap(w, trap, wand, SeqRng(2, 2, 2))
    finally:
        zap_mod.can_see = original
    assert learn_it is False
    assert "trap_0" not in w.traps
    assert "Boom!" in _texts(events)


def test_maybe_explode_trap_no_trap_noop():
    w = _world()
    wand = _wand(WandType.CANCELLATION, otyp=int(ObjType.WAN_CANCELLATION))
    assert maybe_explode_trap(w, None, wand, SeqRng()) == ([], False)


# ------------------------------------------------------------
# ubuzz / buzz / ubreatheu / boxlock_invent / lightdamage
# ------------------------------------------------------------


def test_ubuzz_from_hero_square():
    hero = make_hero()
    w = _world(hero=hero)
    spec = ZapSpec(effect=ZapEffect.FIRE)
    # range draw 0 -> range 7; the east walk hits the map edge
    # and bounces -- SeqRng runs dry unless the walk is draw-free
    # past the range, so budget a second draw for the bounce roll.
    events = ubuzz(w, "player", 1, 6, Direction.E, spec, SeqRng(0, 0))
    assert isinstance(events, list)
    assert isinstance(events, list)


def test_buzz_from_start_square():
    w = _world()
    from core.zap import ZapSpec, ZapEffect

    spec = ZapSpec(effect=ZapEffect.FIRE)
    events = buzz(w, "player", 1, 6, (6, 4), Direction.E, spec, SeqRng(0, 0))
    assert isinstance(events, list)


def test_ubreatheu_damage_type_offset():
    # ubreatheu(dtyp = 20 + AD_FIRE - 1) feeds zhitu with a breath
    # type.  The FIRE arm rolls d(nd, 6) (0 draws at nd=0), then
    # burnarmor's _rn2(5) walk: case 0 (helmet, none worn, re-roll),
    # case 1 (cloak/suit/shirt tier, none worn, returns True); then
    # the two !rn2(3) gates -- budget 4 draws.
    hero = make_hero()
    w = _world(hero=hero)
    events = ubreatheu(w, int(AD_FIRE), 0, SeqRng(0, 1, 1, 1))
    assert isinstance(events, list)


def test_boxlock_invent_stub():
    w = _world()
    wand = _wand(WandType.OPENING)
    assert boxlock_invent(w, wand) is None


def test_lightdamage_non_gremlin_noop():
    w = _world()
    wand = _wand(None, otyp=int(ObjType.WAN_LIGHT))
    dmg, events = lightdamage(w, wand, True, 5, SeqRng())
    assert dmg == 5 and events == []  # C 3049: the gremlin gate


def test_wand_type_has_no_nodir_members():
    # WandType (types.py) has no LIGHT / STASIS / CREATE_MONSTER /
    # WISHING / ENLIGHTENMENT members -- zapnodir keys off the fine
    # ObjType otyp (WAN_*), not the coarse WandType.
    for name in ("LIGHT", "STASIS", "CREATE_MONSTER", "WISHING", "ENLIGHTENMENT"):
        assert not hasattr(WandType, name), name
    assert hasattr(ObjType, "WAN_LIGHT")
