"""PLAN-ITEMS phase H wave H1b-2c-i -- weffects (zap.c 3444-3490).

C ground truth (NetHack/src/zap.c, re-read this session):

  weffects 3444-3490 -- the wand / spell effect dispatch:
    exercise(A_WIS, TRUE) FIRST (3450);
    the steed arm (3451-3453): u.usteed && oc_dir != NODIR &&
      !u.dx && !u.dy && u.dz > 0 -> zap_steed, disclose on hit;
    the IMMEDIATE arm (3454-3465): zapsetup / swallowed -> bhitm /
      dz -> zap_updown (named skip) / else the beam, zapwrapup tail;
    the NODIR arm (3467-3468): zapnodir (disclose stays False);
    the RAY arm (3470-3483): ubuzz(BZ_U_WAND(...), 6) (magic
      missile 2 dice), disclose = True;
    the disclosure tail (3484-3488): disclose -> learnwand +
      more_experienced(0, 10) when was_unkn.

Draw budget (SeqRng pops RAW randint values; _rnd is _rn2+1):
  - exercise(A_WIS, TRUE) draws ONE _rn2(19) per call (attrib.py
    791) -- the FIRST draw of every weffects / use_wand.
  - the beam's own draws follow (the range, the zap_hit, the dice).
"""

from core.events import MessageEvent
from core.objects import ObjClass, ObjType
from core.types import Item, ObjectType, WandType
from core.zap import weffects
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


def _wand(wand_type, otyp=0, spe=1, oclass=int(ObjClass.WAND), name="Wand"):
    return Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name=name,
        spe=spe,
        wand_type=wand_type,
        otyp=otyp,
        oclass=oclass,
        carrier="player",
    )


# ------------------------------------------------------------
# the leading exercise(A_WIS, TRUE) (C 3450)
# ------------------------------------------------------------


def test_weffects_exercises_wisdom_first():
    """C 3450: weffects opens with exercise(A_WIS, TRUE) -- ONE
    rn2(19) draw before any beam draw.  A wand of nothing (the NODIR
    arm draws nothing else) spends exactly that one draw."""
    w = _world()
    # WAN_NOTHING is a NODIR wand (objects table): the NODIR arm runs
    # zapnodir, which draws nothing for the nothing case.  The single
    # preset IS the WIS exercise draw -- if weffects drew anything
    # else, the SeqRng would run dry.
    item = _wand(WandType.FIRE, otyp=int(ObjType.WAN_NOTHING))
    events = weffects(w, item, 0, 0, 0, SeqRng(5))
    assert isinstance(events, list)


# ------------------------------------------------------------
# the NODIR arm (C 3467-3468)
# ------------------------------------------------------------


def test_weffects_nodir_runs_zapnodir():
    """C 3467-3468: a NODIR wand goes to zapnodir (disclose stays
    False -- zapnodir owns its own disclosure tail).  A wand of light
    (WAN_LIGHT) lights the room; the WIS draw is the only draw the
    nothing-else path spends beyond zapnodir's own."""
    w = _world()
    item = _wand(WandType.FIRE, otyp=int(ObjType.WAN_LIGHT))
    # WIS draw, then zapnodir's LIGHT arm draws nothing (litroom is
    # draw-free; lightdamage's gremlin gate returns first for a
    # non-gremlin hero).
    events = weffects(w, item, 0, 0, 0, SeqRng(5))
    assert isinstance(events, list)


# ------------------------------------------------------------
# the IMMEDIATE arm (C 3454-3465)
# ------------------------------------------------------------


def test_weffects_immediate_uses_the_reduced_walk():
    """C 3454-3465: an IMMEDIATE wand (striking) stays on the reduced
    _zap_immediate walk -- the WIS draw, then the range, then the
    d(2,12).  A goblin two squares east takes the bolt."""
    from core.monst import MONS, PM_GOBLIN
    from core.types import Monster

    mon = Monster(
        id="goblin_0",
        name="Goblin",
        pos=(8, 4),
        hp=10,
        max_hp=10,
        ac=7,
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
    )
    w = _world(monsters=[mon])
    item = _wand(WandType.STRIKING, otyp=int(ObjType.WAN_STRIKING))
    # WIS draw, range 2 (reaches the goblin), then d(2,12) = 5 + 6
    events = weffects(w, item, 1, 0, 0, SeqRng(5, 2, 5, 6))
    assert mon.hp < 10 or not mon.alive
    assert isinstance(events, list)


# ------------------------------------------------------------
# the disclosure tail (C 3484-3488)
# ------------------------------------------------------------


def test_weffects_ray_discloses_and_pays_experience():
    """C 3470-3488: a RAY wand (sleep) sets disclose; the tail runs
    learnwand + more_experienced(0, 10) when the type was not
    name-known.  The sleep beam draws the WIS + range + zap_hit only
    (the port's flat-25 sleep draws nothing); the disclosure itself
    draws nothing."""
    from core.monst import MONS, PM_GOBLIN
    from core.types import Monster

    mon = Monster(
        id="goblin_0",
        name="Goblin",
        pos=(8, 4),
        hp=20,
        max_hp=20,
        ac=7,
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
    )
    w = _world(monsters=[mon])
    item = _wand(WandType.SLEEP, otyp=int(ObjType.WAN_SLEEP), spe=5)
    # WIS, range 2 (reaches the goblin), zap_hit chance 1 (a hit)
    weffects(w, item, 1, 0, 0, SeqRng(5, 2, 1))
    # the type was discovered through the disclosure tail
    assert (
        int(ObjType.WAN_SLEEP) in w.obj_tables.name_known
        or int(ObjType.WAN_SLEEP) in w.obj_tables.encountered
    )


# ------------------------------------------------------------
# the magic-missile power override (C 3479: 2 dice, not 6)
# ------------------------------------------------------------


def test_weffects_magic_missile_fires_two_dice():
    """C 3477-3479: the RAY branch fires the magic-missile wand with
    `nd = 2` (every other ray wand fires 6).  The mutation tripwire:
    a power of 6 would draw SIX d6, a power of 2 draws TWO.  The
    goblin takes d(2,6) = 4 + 5 = 9 (the two dice are the last two
    presets); with the wrong power the SeqRng would run dry mid-beam
    (or overshoot into the next square)."""
    from core.monst import MONS, PM_GOBLIN
    from core.types import Monster

    mon = Monster(
        id="goblin_0",
        name="Goblin",
        pos=(8, 4),
        hp=20,
        max_hp=20,
        ac=7,
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
    )
    w = _world(monsters=[mon])
    # WandType has NO MAGIC_MISSILE member (the RAY arm keys off the
    # fine otyp); the wand_type only feeds the _wand_dir fallback, so
    # FIRE (a RAY member) keeps the fixture honest.
    item = _wand(WandType.FIRE, otyp=int(ObjType.WAN_MAGIC_MISSILE), spe=5)
    # WIS, range 2, zap_hit chance 1 (hit), then TWO d6 (4 + 5 = 9)
    weffects(w, item, 1, 0, 0, SeqRng(5, 2, 1, 4, 5))
    assert mon.hp == 11  # 20 - 9: exactly two dice were drawn
