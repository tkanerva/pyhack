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


# ------------------------------------------------------------
# H1b-2c-ii: the C-shaped _zap_beam walk (bhit ZAPPED_WAND)
# ------------------------------------------------------------


def test_zap_beam_water_does_not_stop_the_wand():
    """C 3909-3912: a wall of water / lava stops only THROWN / KICKED
    -- a ZAPPED_WAND flies over it.  A wall of water two squares east
    of the hero does not stop the beam; the goblin BEHIND it is still
    standing (unharmed: a NON-undead target takes no damage and C
    prints NO line for it -- the old port "unaffected." model was
    re-grounded away in H2c).  Draws: WIS, range (preset 3 -> 3 + 5 =
    8, plenty); the undead-turning arm draws NOTHING more for a
    non-undead target."""
    from core.monst import MONS, PM_GOBLIN
    from core.types import Monster, TerrainType

    mon = Monster(
        id="goblin_0",
        name="Goblin",
        pos=(9, 4),
        hp=20,
        max_hp=20,
        ac=7,
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
    )
    w = _world(monsters=[mon])
    w.map.tiles[4][8].typ = TerrainType.WATER
    item = _wand(WandType.UNDEAD_TURNING, otyp=int(ObjType.WAN_UNDEAD_TURNING))
    # WIS, range 8; the goblin is NOT undead, so the arm draws nothing
    # more and prints nothing.
    weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    assert w.map.tile_at((8, 4)).typ == TerrainType.WATER
    assert mon.hp == 20  # the beam flew over the water and hit nothing


def test_zap_beam_stops_at_a_closed_door():
    """C 4090-4094: !ZAP_POS(typ) || closed_door(x, y) -- back up one
    square and stop.  A closed door two squares east stops the beam
    in front of it; the goblin BEHIND the door is untouched."""
    from core.monst import MONS, PM_GOBLIN
    from core.types import DoorMask, Monster, TerrainType

    mon = Monster(
        id="goblin_0",
        name="Goblin",
        pos=(9, 4),
        hp=20,
        max_hp=20,
        ac=7,
        mdata=MONS[PM_GOBLIN],
        mnum=PM_GOBLIN,
    )
    w = _world(monsters=[mon])
    w.map.tiles[4][8].typ = TerrainType.DOOR
    w.map.tile_at((8, 4)).door_mask = DoorMask.CLOSED
    item = _wand(WandType.UNDEAD_TURNING, otyp=int(ObjType.WAN_UNDEAD_TURNING))
    # WIS, range 8 -- the walk spends the range against the door stop
    weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    assert w.actors[mon.id].hp == 20  # untouched: the door stopped it
    assert w.map.tile_at((8, 4)).door_mask & DoorMask.CLOSED


def test_zap_beam_opening_wand_unlocks_a_door():
    """C 4070-4089 + lock.c doorlock: a wand of opening reaching a
    LOCKED door unlocks it (D_CLOSED | D_TRAPPED) and the learnwand
    tail runs.  Draws: WIS + the range only (doorlock is draw-free)."""
    from core.types import DoorMask, TerrainType

    w = _world()
    w.map.tiles[4][8].typ = TerrainType.DOOR
    w.map.tile_at((8, 4)).door_mask = DoorMask.LOCKED
    item = _wand(WandType.OPENING, otyp=int(ObjType.WAN_OPENING))
    # WIS, range 8 (the door is at distance 2, well inside)
    weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    mask = w.map.tile_at((8, 4)).door_mask
    assert mask & DoorMask.LOCKED == 0  # unlocked
    assert mask & DoorMask.CLOSED  # ... and closed
    # the learnwand tail: the type was discovered through the walk
    assert (
        int(ObjType.WAN_OPENING) in w.obj_tables.name_known
        or int(ObjType.WAN_OPENING) in w.obj_tables.encountered
    )


def test_zap_beam_locking_wand_locks_a_door():
    """C 4070-4089 + lock.c doorlock (1171-1191): a wand of locking
    reaching an open door locks it ("The door swings shut, and locks!"
    -- C's doormask switch; the msg arm is cansee-gated like C's 1258,
    so the test runs vision_recalc first).  Draws: WIS + the range
    only (doorlock is draw-free)."""
    from core.types import DoorMask, TerrainType
    from core.vision import vision_recalc

    w = _world()
    w.map.tiles[4][8].typ = TerrainType.DOOR
    w.map.tile_at((8, 4)).door_mask = DoorMask.ISOPEN
    vision_recalc(w)
    item = _wand(WandType.LOCKING, otyp=int(ObjType.WAN_LOCKING))
    ev = weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    mask = w.map.tile_at((8, 4)).door_mask
    assert mask & DoorMask.LOCKED
    assert any("swings shut" in e.text for e in ev if isinstance(e, MessageEvent))


def test_zap_beam_terrain_re_read_after_the_wand_square():
    """C 3937: the terrain re-read after the (skipped) zap_map -- the
    beam reads typ once and the stop test uses it.  A secret door
    (SDOOR, obstructed) stops the beam in front of it like any other
    obstructed square (the SDOOR head of doorlock is only reached for
    the six door otyps; the terrain stop is 4090-4094).  Draws: WIS +
    range only."""
    from core.types import TerrainType

    w = _world()
    w.map.tiles[4][8].typ = TerrainType.SDOOR
    item = _wand(WandType.UNDEAD_TURNING, otyp=int(ObjType.WAN_UNDEAD_TURNING))
    weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    # the SDOOR square is untouched by a non-door otyp
    assert w.map.tile_at((8, 4)).typ == TerrainType.SDOOR
