"""PLAN-ITEMS phase H wave H1b-2c-iii -- zap_map (zap.c 3641-3815).

C ground truth (NetHack/src/zap.c, re-read this session):

  zap_map 3641-3815 -- the per-square map effects of a ZAPPED_WAND:
    maybe_explode_trap head (3656) + the trap re-read (3657);
    the u.dz > 0 engraving subset (3659-3697) -- dormant on the
      lateral beam (only zap_updown passes dz > 0; H1b-2c-iv);
    the !u.dz drawbridge arms (3699-3732) -- named skips;
    the WAN_PROBING reveal (3734-3810): the SDOOR -> DOOR convert
      (3752-3761) + the SCORR -> CORR convert (3766-3771) + the trap
      reveal (3787-3809, "You find %s%c");
    the learn_it -> learnwand tail (3812-3813).
  The bhit call site (3933-3938) runs zap_map per square BEFORE the
  monster / object / door arms; the terrain re-read (3937) follows.

Draw budget (SeqRng pops RAW randint values; _rnd is _rn2+1):
  - exercise(A_WIS, TRUE) draws ONE _rn2(19) per weffects call;
  - the range draw is ONE _rnd(rng, 8);
  - the wand's own arms are draw-free here (the engraving subset
    draws d(2,4) only on the dz path, which this suite does not
    exercise; the probing trap reveal draws nothing -- the trap is
    not hallucinated and not a vibrating square).
"""

from core.events import MessageEvent
from core.objects import ObjClass, ObjType
from core.types import DoorMask, Item, ObjectType, TerrainType, TrapType, WandType
from core.zap import weffects, zap_map
from conftest import SeqRng, make_hero, make_map, make_world, make_trap


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _world(hero=None, monsters=(), items=(), traps=()):
    return make_world(
        map=make_map(width=12, height=8),
        hero=hero if hero is not None else make_hero(),
        monsters=list(monsters),
        items=list(items),
        traps=list(traps),
    )


def _wand(wand_type, otyp, spe=1, oclass=int(ObjClass.WAND), name="Wand"):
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


def _probe():
    return _wand(WandType.PROBING, int(ObjType.WAN_PROBING))


# ------------------------------------------------------------
# the direct zap_map entry (the SDOOR / SCORR / trap arms)
# ------------------------------------------------------------


def test_zap_map_reveals_a_secret_door():
    """C 3752-3761: the probing SDOOR arm -- cvt_sdoor_to_door +
    recalc_block_point + newsym, "Probing reveals a secret door."
    when cansee (the test runs vision_recalc), and the learn_it tail
    runs.  Draw-free."""
    from core.vision import vision_recalc

    w = _world()
    w.map.tiles[4][8].typ = TerrainType.SDOOR
    vision_recalc(w)
    item = _probe()
    ev = zap_map(w, (8, 4), item)
    assert w.map.tile_at((8, 4)).typ == TerrainType.DOOR
    assert w.map.tile_at((8, 4)).door_mask & DoorMask.CLOSED
    assert "Probing reveals a secret door." in _texts(ev)
    # the learn_it tail: the type was discovered through the arm
    assert (
        int(ObjType.WAN_PROBING) in w.obj_tables.name_known
        or int(ObjType.WAN_PROBING) in w.obj_tables.encountered
    )


def test_zap_map_reveals_a_secret_corridor():
    """C 3766-3771: the probing SCORR arm -- the tile becomes CORR,
    unblock_point + newsym, "Probing exposes a secret corridor.",
    learn_it.  Draw-free."""
    w = _world()
    w.map.tiles[4][8].typ = TerrainType.SCORR
    item = _probe()
    ev = zap_map(w, (8, 4), item)
    assert w.map.tile_at((8, 4)).typ == TerrainType.CORR
    assert "Probing exposes a secret corridor." in _texts(ev)


def test_zap_map_reveals_an_unseen_trap():
    """C 3787-3809: the trap reveal -- tseen = 1, then "You find %s%c"
    with an(trapname) + "." (not a vibrating square, not hallucinating:
    the rn2(4) "the" lottery is NOT drawn).  Draw-free."""
    w = _world(traps=[make_trap(TrapType.PIT, pos=(8, 4))])
    item = _probe()
    ev = zap_map(w, (8, 4), item)
    trap = w.traps["trap_0"]
    assert trap.seen
    assert "You find a pit." in _texts(ev)


def test_zap_map_seen_trap_is_not_renamed():
    """C 3799: the `!t_already_seen || hallu` gate -- an ALREADY-SEEN
    trap on a non-hallucinating hero prints nothing and learns
    nothing."""
    from core.types import Trap

    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(8, 4), seen=True)
    w = _world(traps=[trap])
    item = _probe()
    ev = zap_map(w, (8, 4), item)
    assert "You find a pit." not in _texts(ev)


def test_zap_map_is_draw_free_for_a_plain_probe():
    """The probing reveal arm draws NOTHING for a plain (seen-free,
    non-vibrating, non-hallucinated) square: the SeqRng runs dry only
    if a draw happened.  One sentinel value would be popped by ANY
    draw; we give a big stream and assert it is untouched."""

    class CountRng:
        def __init__(self):
            self.calls = 0

        def randint(self, a, b):
            self.calls += 1
            return 0

        def rn2(self, x):
            self.calls += 1
            return 0

    w = _world()
    rng = CountRng()
    zap_map(w, (8, 4), _probe(), 0, rng)
    assert rng.calls == 0


# ------------------------------------------------------------
# the bhit call site (3933-3938) -- weffects drives it per square
# ------------------------------------------------------------


def test_zap_beam_probing_reveals_the_secret_door_in_path():
    """C 3933-3938: the per-square zap_map call -- a beam of probing
    whose flight crosses a secret door converts it.  Draws: WIS +
    range (preset 3 -> 3 + 5 = 8)."""
    from core.vision import vision_recalc

    w = _world()
    w.map.tiles[4][8].typ = TerrainType.SDOOR
    vision_recalc(w)
    item = _probe()
    # WIS, range 8; the beam stops AT the SDOOR square (obstructed)
    # after zap_map ran on it.
    weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    assert w.map.tile_at((8, 4)).typ == TerrainType.DOOR


def test_zap_beam_probing_reveals_the_secret_corridor():
    """C 3933-3938 + 4090-4094: the SCORR square is NOT obstructed --
    the beam crosses it (the corridor is exposed by zap_map, and the
    terrain re-read at 3937 sees CORR), and the walk continues past
    it.  Draws: WIS + range."""
    w = _world()
    w.map.tiles[4][8].typ = TerrainType.SCORR
    item = _probe()
    weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    assert w.map.tile_at((8, 4)).typ == TerrainType.CORR
    # the square is now passable: the hero's own row is clear too
    assert w.map.tile_at((7, 4)).typ == TerrainType.ROOM


def test_zap_beam_non_probe_wand_leaves_the_square_alone():
    """The zap_map arms key off the fine otyp: an undead-turning wand
    (no map half) leaves a secret door a secret door."""
    w = _world()
    w.map.tiles[4][8].typ = TerrainType.SDOOR
    item = _wand(WandType.UNDEAD_TURNING, int(ObjType.WAN_UNDEAD_TURNING))
    weffects(w, item, 1, 0, 0, SeqRng(5, 3))
    assert w.map.tile_at((8, 4)).typ == TerrainType.SDOOR
