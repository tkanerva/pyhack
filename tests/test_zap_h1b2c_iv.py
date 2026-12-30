"""PLAN-ITEMS phase H wave H1b-2c-iv -- zap_updown (zap.c 3232-3425).

C ground truth (NetHack/src/zap.c, re-read this session):

  zap_updown 3232-3425 -- the up/down arm of weffects (the wand / spell
    zapped at the ceiling, u.dz < 0, or down through the floor,
    u.dz > 0):
    WAN_PROBING (3250-3276): the up line "You probe towards the %s."
      + the early return; the down arm's bhitpile + zap_map + "You
      probe beneath %s." + "Your probe reveals nothing.";
    WAN_OPENING / SPE_KNOCK (3277-3303): the named-skip skeleton;
    WAN_STRIKING / SPE_FORCE_BOLT (fall-through) + WAN_LOCKING /
      SPE_WIZARD_LOCK (3304-3368): the striking + dz < 0 falling-rock
      arm (the rn2(3) gate + rnd(hard_helmet ? 2 : 6) + losehp +
      mksobj_at(ROCK) + the dknown write + stackobj); the dz > 0 trap
      arm -- striking + TRAPDOOR -> HOLE (the three shatter lines +
      tseen + dotrap), locking + HOLE -> TRAPDOOR (the two swirls
      lines + tseen);
    SPE_STONE_TO_FLESH (3369-3391): the "Blood drips on your face."
      (up) + the "Blood %ss %s your %s." (down, the engrave / pool /
      lava / Levitation arms);
    the tails (3396-3422): dz > 0 -> bhitpile + zap_map.

REACHABILITY: C's plain getdir (dozap 2667) binds only the 8 movement
  keys, so u.dz is 0 for a zap and zap_updown is dead code in stock C;
  the port threads the dz axis anyway (the recorded reachability
  divergence in core.zap.zap_updown's docstring).  The pins drive
  zap_updown directly (the entry point), as the other H1b suites do.

Draw budget (SeqRng pops RAW randint values; _rn2 is _rn2(n), _rnd is
  _rn2(n)+1):
  - the probing / trapdoor / stone-to-flesh arms are DRAW-FREE;
  - the falling-rock arm draws ONE rn2(3) (the gate) + ONE rnd(6) (the
    damage; the rock's mksobj init is draw-free -- a MINERAL rock is
    not may_generate_eroded).
"""

from core.events import MessageEvent
from core.objects import ObjClass, ObjType
from core.types import (
    Item,
    ObjectType,
    TerrainType,
    TrapType,
    WandType,
)
from core.zap import zap_updown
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


def _wand(wand_type, otyp, spe=1, name="Wand"):
    return Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name=name,
        spe=spe,
        wand_type=wand_type,
        otyp=otyp,
        oclass=int(ObjClass.WAND),
        carrier="player",
    )


# ------------------------------------------------------------
# WAN_PROBING (3250-3276)
# ------------------------------------------------------------


def test_probe_up_names_the_ceiling():
    """C 3252-3253: u.dz < 0 -> "You probe towards the %s." with
    ceiling(x, y) -- the hero's square is ROOM, so "ceiling".  The arm
    early-returns TRUE; draw-free."""
    w = _world()
    item = _wand(WandType.PROBING, int(ObjType.WAN_PROBING))
    disclose, ev = zap_updown(w, item, -1, SeqRng())
    assert disclose is True
    assert "You probe towards the ceiling." in _texts(ev)


def test_probe_down_probes_and_says_nothing_found():
    """C 3254-3275: the down arm -- bhitpile + zap_map + "You probe
    beneath %s." (surface) + "Your probe reveals nothing." when the
    pile and the trap both come up empty.  Draw-free (an empty floor,
    no trap)."""
    w = _world()
    item = _wand(WandType.PROBING, int(ObjType.WAN_PROBING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is True
    texts = _texts(ev)
    assert any(t.startswith("You probe beneath ") for t in texts)
    assert "Your probe reveals nothing." in texts


def test_probe_down_reveals_a_trap():
    """C 3258-3275: a trap under the probed square is revealed by the
    zap_map call (the "You find a pit." line) -- but C's ``ptmp`` counts
    only the bhitpile hits + the ICE / furniture lastseentyp diff +
    display_binventory, and the trap reveal feeds NEITHER, so the
    "Your probe reveals nothing." line prints TOO (C's own quirk).
    Draw-free (a pit is not hallucinated, not a vibrating square)."""
    w = _world(traps=[make_trap(TrapType.PIT, pos=(6, 4))])
    item = _wand(WandType.PROBING, int(ObjType.WAN_PROBING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is True
    texts = _texts(ev)
    assert "You find a pit." in texts
    assert "Your probe reveals nothing." in texts
    assert w.traps["trap_0"].seen


# ------------------------------------------------------------
# WAN_STRIKING / WAN_LOCKING trap arm (3335-3367)
# ------------------------------------------------------------


def test_striking_down_shatters_a_trapdoor_into_a_hole():
    """C 3338-3350: striking + u.dz > 0 + a TRAPDOOR underfoot -> the
    trap becomes a HOLE, tseen = 1, the "The trapdoor beneath you
    shatters." line (the hero sees it) and disclose.  Draw-free."""
    from core.types import Trap

    trap = Trap(id="trap_0", trap_type=TrapType.TRAPDOOR, pos=(6, 4), seen=True)
    w = _world(traps=[trap])
    item = _wand(WandType.STRIKING, int(ObjType.WAN_STRIKING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is True
    assert trap.trap_type == TrapType.HOLE
    assert trap.seen
    assert "The trapdoor beneath you shatters." in _texts(ev)


def test_striking_down_unseen_trapdoor_shatters_quietly():
    """C 3340-3347: an UNSEEN trapdoor takes the "There's a trapdoor
    beneath you; it shatters." line and does NOT disclose.  Draw-free."""
    from core.types import Trap

    trap = Trap(id="trap_0", trap_type=TrapType.TRAPDOOR, pos=(6, 4), seen=False)
    w = _world(traps=[trap])
    item = _wand(WandType.STRIKING, int(ObjType.WAN_STRIKING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is False
    assert trap.trap_type == TrapType.HOLE
    assert "There's a trapdoor beneath you; it shatters." in _texts(ev)


def test_locking_down_turns_a_hole_into_a_trapdoor():
    """C 3353-3364: locking + u.dz > 0 + a SEEN HOLE underfoot -> the
    trap becomes a TRAPDOOR, tseen stays 1, "A trapdoor appears beneath
    you." + disclose (C 3359-3363: the disclose branch is the SEEN one).
    Draw-free."""
    from core.types import Trap

    trap = Trap(id="trap_0", trap_type=TrapType.HOLE, pos=(6, 4), seen=True)
    w = _world(traps=[trap])
    item = _wand(WandType.LOCKING, int(ObjType.WAN_LOCKING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is True
    assert trap.trap_type == TrapType.TRAPDOOR
    assert trap.seen
    assert "A trapdoor appears beneath you." in _texts(ev)


def test_locking_down_unseen_hole_swirls_dust():
    """C 3356-3359: an UNSEEN hole takes the "Some dust swirls beneath
    you." line (a ROOM square is not ice) and does NOT disclose.
    Draw-free."""
    from core.types import Trap

    trap = Trap(id="trap_0", trap_type=TrapType.HOLE, pos=(6, 4), seen=False)
    w = _world(traps=[trap])
    item = _wand(WandType.LOCKING, int(ObjType.WAN_LOCKING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is False
    assert trap.trap_type == TrapType.TRAPDOOR
    assert "Some dust swirls beneath you." in _texts(ev)


def test_striking_down_on_a_hole_does_nothing():
    """C 3338: the striking arm keys off TRAPDOOR only -- a HOLE under
    a striking zap is untouched.  Draw-free."""
    from core.types import Trap

    trap = Trap(id="trap_0", trap_type=TrapType.HOLE, pos=(6, 4), seen=True)
    w = _world(traps=[trap])
    item = _wand(WandType.STRIKING, int(ObjType.WAN_STRIKING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is False
    assert trap.trap_type == TrapType.HOLE


# ------------------------------------------------------------
# the striking + dz < 0 falling-rock arm (3321-3334)
# ------------------------------------------------------------


def test_striking_up_drops_a_falling_rock():
    """C 3321-3334: striking + u.dz < 0 + the rn2(3) gate firing -> the
    "A rock is dislodged from the ceiling and falls on your head." line,
    rnd(6) damage (no hard helmet), and a ROCK created at the hero's
    square (dknown).  Draw budget: the rn2(3) gate (1) + the rnd(6)
    damage (1); the rock's mksobj init is draw-free (a MINERAL rock is
    not may_generate_eroded)."""
    w = _world()
    item = _wand(WandType.STRIKING, int(ObjType.WAN_STRIKING))
    # SeqRng pops RAW values: the gate is _rn2(3) (0..2), the damage is
    # _rnd(6) = _rn2(6)+1 (1..6).  Gate = 2 (fires), damage roll = 3 -> 4.
    disclose, ev = zap_updown(w, item, -1, SeqRng(2, 3))
    assert disclose is False
    texts = _texts(ev)
    assert "A rock is dislodged from the ceiling and falls on your head." in texts
    # the damage: hp dropped by the rnd(6) result (3 + 1 = 4)
    assert w.hero.hp == 25 - 4
    # the rock landed at the hero's square, dknown
    rocks = [it for it in w.items.values() if it.otyp == int(ObjType.ROCK)]
    assert len(rocks) == 1
    assert rocks[0].pos == (6, 4)
    assert rocks[0].dknown


def test_striking_up_the_gate_silences_the_rock():
    """C 3321: the rn2(3) gate -- when it answers 0 the rock does NOT
    fall.  Draw budget: the gate (1) only."""
    w = _world()
    item = _wand(WandType.STRIKING, int(ObjType.WAN_STRIKING))
    disclose, ev = zap_updown(w, item, -1, SeqRng(0))
    assert disclose is False
    assert _texts(ev) == []
    assert w.hero.hp == 25
    rocks = [it for it in w.items.values() if it.otyp == int(ObjType.ROCK)]
    assert not rocks


# ------------------------------------------------------------
# SPE_STONE_TO_FLESH (3369-3391)
# ------------------------------------------------------------


def _spell(otyp, name):
    return Item(
        id="spell_0",
        otype=ObjectType.BOOK,
        name=name,
        spe=1,
        otyp=otyp,
        oclass=int(ObjClass.SPBOOK),
        carrier="player",
    )


def test_stone_to_flesh_up_drips_on_the_face():
    """C 3373-3374: u.dz < 0 -> "Blood drips on your face."  Draw-free."""
    w = _world()
    item = _spell(int(ObjType.SPE_STONE_TO_FLESH), "stone to flesh")
    disclose, ev = zap_updown(w, item, -1, SeqRng())
    assert disclose is False
    assert "Blood drips on your face." in _texts(ev)


def test_stone_to_flesh_down_pools_at_the_feet():
    """C 3375-3389: u.dz > 0 on an empty ROOM square -> "Blood pools at
    your feet." (no lava, not levitating).  Draw-free."""
    w = _world()
    item = _spell(int(ObjType.SPE_STONE_TO_FLESH), "stone to flesh")
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is False
    assert "Blood pools at your feet." in _texts(ev)


def test_stone_to_flesh_down_on_an_engraving_is_silent():
    """C 3380-3381: an ENGRAVE square underfoot SUPPRESSES the blood line
    -- but the dz > 0 tail (3396-3404) still runs zap_map, whose
    SPE_STONE_TO_FLESH arm erodes the engraving (the d(2,4) draw + the
    wipe roll + the wipeout characters) and speaks its own "edges on the
    floor get smoother." line.  The pin asserts the BLOOD line's absence
    and budgets the tail's draws."""
    from core.engrave import E_ENGRAVE, make_engr_at

    w = _world()
    make_engr_at(w.map, 6, 4, "Elbereth", E_ENGRAVE)
    item = _spell(int(ObjType.SPE_STONE_TO_FLESH), "stone to flesh")
    # the tail's zap_map draws: d(2,4) (two randint(1,4)) + the wipe roll
    # + up to 8 wipeout characters -- a generous budget
    disclose, ev = zap_updown(w, item, 1, SeqRng(*([4] * 2 + [1] * 12)))
    assert disclose is False
    assert not any("Blood" in t for t in _texts(ev))


def test_stone_to_flesh_down_on_a_pool_is_nothing():
    """C 3382-3383: a pool (or ice) square answers "Nothing happens."
    Draw-free."""
    w = _world()
    w.map.tiles[4][6].typ = TerrainType.POOL
    item = _spell(int(ObjType.SPE_STONE_TO_FLESH), "stone to flesh")
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is False
    assert "Nothing happens." in _texts(ev)


def test_stone_to_flesh_down_over_lava_boils():
    """C 3385-3388: a lava square takes "boils" (is_lava).  Draw-free."""
    w = _world()
    w.map.tiles[4][6].typ = TerrainType.LAVAPOOL
    item = _spell(int(ObjType.SPE_STONE_TO_FLESH), "stone to flesh")
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    assert disclose is False
    assert "Blood boils at your feet." in _texts(ev)


# ------------------------------------------------------------
# the dz > 0 tail (3396-3404)
# ------------------------------------------------------------


def test_striking_down_runs_the_map_tail():
    """C 3396-3404: u.dz > 0 runs the bhitpile + zap_map tail.  With a
    pit underfoot the zap_map probing reveal does NOT fire for striking
    (the reveal is the probing wand's), but the walk runs without
    error.  Draw-free (an empty floor, the trap is not probed)."""
    w = _world(traps=[make_trap(TrapType.PIT, pos=(6, 4))])
    item = _wand(WandType.STRIKING, int(ObjType.WAN_STRIKING))
    disclose, ev = zap_updown(w, item, 1, SeqRng())
    # the trap is untouched by striking (the trapdoor arm keys off
    # TRAPDOOR / HOLE only) and never revealed
    assert w.traps["trap_0"].trap_type == TrapType.PIT
    assert not w.traps["trap_0"].seen
