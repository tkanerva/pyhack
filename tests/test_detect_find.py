"""PLAN-KICK phase C -- the detect.c remainder: `findit()` (the
detection sweep), `mfind0()` (the hidden-monster scan) and the
autosearch intrinsic (`dosearch0(1)` + the Searching property hook),
plus `restrap` (the hider's hide-again gate, the only writer of
`Monster.mundetected`).

| port symbol          | C ground truth                                |
|----------------------|-----------------------------------------------|
| `detect.findit`      | detect.c 1791-1898 (the message ladder)      |
| `detect._findone`    | detect.c 1639-1726 (the per-square callback) |
| `detect.DETECT_LIM`  | hack.h 48 (BOLT_LIM, 8 -- NOT the weapon's)  |
| `detect.mfind0`      | detect.c 1965-2013                           |
| `detect.autosearch`  | allmain.c 343-345                            |
| `detect.dosearch0` aflag | detect.c 2016-2093 (the mfind0 gate +    |
|                      | the mfres > 0 early return)                  |
| `step.restrap`       | mon.c 4670-4702 (the ROOM arm) + the        |
|                      | movemon_singlemon gate, mon.c 1291-1299     |
| `LevelFlags.noautosearch` | rm.h 465 + mklev.c 901 (zeroed)        |
| `Monster.mundetected`| monst.h (the concealment flag)               |
"""

from core import display
from core.commands import WaitCommand
from core.detect import DETECT_LIM, autosearch, dosearch, dosearch0, findit, mfind0
from core.events import MessageEvent
from core.monst import MONS, PM_CAVE_SPIDER, PM_GOBLIN, PM_ROCK_PIERCER
from core.objects import ObjType, W_RINGL
from core.step import restrap, step
from core.types import (
    Item,
    ObjectType,
    Tile,
    TerrainType,
    Trap,
    TrapType,
    you,
)
from core.vision import vision_recalc
from conftest import SeqRng, make_hero, make_map, make_monster, make_world

# a hider-kind monster (PM_CAVE_SPIDER: M1_CONCEAL -- hides_under)
SPIDER = MONS[PM_CAVE_SPIDER]
# a plain monster (PM_GOBLIN: no hide flags)
GOBLIN = MONS[PM_GOBLIN]


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def _spider(pos, **kw):
    return make_monster(
        "cave spider",
        pos=pos,
        hp=7,
        max_hp=7,
        ac=3,
        damage=2,
        mdata=SPIDER,
        **kw,
    )


# ============================================================
# mfind0: the hidden-monster scan (C 1965-2013)
# ============================================================


def test_mfind0_a_visible_plain_monster_is_nothing():
    """C: found_something = !canspotmon; a hider-less, seen monster is
    not a find (and costs nothing)."""
    w = make_world(monsters=[make_monster("goblin", pos=(8, 4), mdata=GOBLIN)])
    display.docrt(w)  # the hero sees the square
    ev, res = mfind0(w, w.actors["goblin_0"])
    assert (ev, res) == ([], 0)


def test_mfind0_an_unseen_monster_is_feeling():
    """C: the !canspotmon arm -- "You feel an unseen monster!" (the
    map_invisible half is a named skip)."""
    w = make_world(monsters=[make_monster("goblin", pos=(8, 4), mdata=GOBLIN)])
    # no docrt: the square is unexplored, so the hero cannot see it
    ev, res = mfind0(w, w.actors["goblin_0"])
    assert res == 1
    assert texts(ev) == ["You feel an unseen monster!"]


def test_mfind0_a_concealed_hider_is_found_and_unconceals():
    """C: the mundetected arm -- a concealer kind that is concealed is
    found (mundetected = 0) whatever the hero's sight; the spotted
    form is C's "You find %s." line."""
    w = make_world(monsters=[_spider((8, 4), mundetected=True)])
    display.docrt(w)
    mon = w.actors["cave spider_0"]
    ev, res = mfind0(w, mon)
    assert res == 1
    assert mon.mundetected is False
    assert texts(ev) == ["You find a cave spider."]


def test_mfind0_a_non_concealer_does_not_read_mundetected():
    """C: the mundetected arm is gated on is_hider / hides_under /
    S_EEL -- a goblin with the flag set (nothing sets it on one, but
    the gate is the type's) is NOT uncovered by it."""
    w = make_world(monsters=[make_monster("goblin", pos=(8, 4), mdata=GOBLIN)])
    display.docrt(w)
    mon = w.actors["goblin_0"]
    mon.mundetected = True
    ev, res = mfind0(w, mon)
    assert (ev, res) == ([], 0)
    assert mon.mundetected is True  # untouched


# ============================================================
# dosearch0's aflag: the mfind0 gate + the early return
# ============================================================


def test_explicit_search_scans_the_monster_half():
    """C: `if ((mtmp = m_at(x, y)) != 0 && !aflag) mfind0(...)` --
    the explicit search ('s') runs it."""
    w = make_world(monsters=[make_monster("goblin", pos=(7, 4), mdata=GOBLIN)])
    events = dosearch(w, SeqRng())
    assert texts(events) == ["You feel an unseen monster!"]


def test_autosearch_does_not_scan_the_monster_half():
    """C: aflag == 1 skips mfind0 -- the intrinsic does NOT find
    monsters (it finds terrain and traps only)."""
    w = make_world(monsters=[make_monster("goblin", pos=(7, 4), mdata=GOBLIN)])
    events = dosearch0(w, SeqRng(), True)
    assert events == []


def test_the_ring_walk_stops_at_the_first_monster_found():
    """C: `else if (mfres > 0) return mfres;` -- the walk RETURNS at
    the first found monster, so a trap BEHIND it in the ring is not
    searched (and its draw is not spent: empty SeqRng tripwire)."""
    w = make_world(monsters=[make_monster("goblin", pos=(7, 4), mdata=GOBLIN)])
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(5, 4))
    w.traps[trap.id] = trap
    # C's order is x outer / y inner: (5,4) comes BEFORE (7,4), so the
    # trap is found first and the walk continues to the monster, which
    # ends it.  Swap the roles: monster at (5,4), trap at (7,4).
    w.actors["goblin_0"].pos = (5, 4)
    trap.pos = (7, 4)
    events = dosearch(w, SeqRng())  # the trap roll is drawn, the
    # monster's square ends the walk before (7,4) is searched
    assert texts(events) == [
        "You feel an unseen monster!",  # (5, 4): the monster
    ]
    assert trap.seen is False  # (7, 4): never searched -- the walk stopped


# ============================================================
# findit: the detection sweep (C 1791-1898)
# ============================================================


def _sweep_world():
    """A hero at (6, 4) in the open (the whole radius-8 octagon is in
    the could-see map -- do_clear_area's fast path)."""
    return make_world(map=make_map(), hero=make_hero(pos=(6, 4)))


def test_findit_in_an_empty_level_finds_nothing():
    w = _sweep_world()
    assert texts(findit(w)) == ["You don't find anything."]


def test_findit_reveals_a_secret_door():
    w = _sweep_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    events = findit(w)
    assert w.map.tile_at((7, 4)).typ == TerrainType.DOOR
    assert texts(events) == ["You reveal a secret door!"]


def test_findit_reveals_a_secret_corridor():
    w = _sweep_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.SCORR)
    events = findit(w)
    assert w.map.tile_at((7, 4)).typ == TerrainType.CORR
    assert texts(events) == ["You reveal a secret corridor!"]


def test_findit_reveals_an_unseen_trap():
    w = _sweep_world()
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(7, 4))
    w.traps[trap.id] = trap
    events = findit(w)
    assert trap.seen is True
    assert texts(events) == ["You reveal a trap!"]


def test_findit_punctuation_two_kinds_and():
    """C: k == 2 -- "a secret door and a trap" (1830-1831 / 1841-1842)."""
    w = _sweep_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(6, 3))
    w.traps[trap.id] = trap
    events = findit(w)
    assert texts(events) == ["You reveal a secret door and a trap!"]


def test_findit_punctuation_three_kinds_no_mons():
    """C: k == 3 and no monsters -- "doors, corrs, and traps" (the
    `k == 3 && !num_mons` special case, 1841)."""
    w = _sweep_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    w.map.tiles[4][5] = Tile(typ=TerrainType.SCORR)
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(6, 3))
    w.traps[trap.id] = trap
    events = findit(w)
    assert texts(events) == ["You reveal a secret door, a secret corridor, and a trap!"]


def test_findit_punctuation_with_monsters():
    """C: k == 3 WITH a hidden monster -- the ", and " special case
    does NOT fire (1841: `k == 3 && !found.num_mons`), so the trap
    joins with ", " and the monster with ", and " (1857: k > 2)."""
    w = _sweep_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(6, 3))
    w.traps[trap.id] = trap
    w.actors["cave spider_0"] = _spider((5, 4), mundetected=True)
    events = findit(w)
    assert texts(events) == ["You reveal a secret door, a trap, and a hidden monster!"]


def test_findit_plural_counts():
    """C: "%d secret doors" / "%d traps" / "%d hidden monsters" --
    the plural forms and the count in the line."""
    w = _sweep_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    w.map.tiles[3][7] = Tile(typ=TerrainType.SDOOR)  # the second door
    for i, pos in enumerate([(6, 3), (6, 5), (5, 4)]):
        t = Trap(id=f"trap_{i}", trap_type=TrapType.PIT, pos=pos)
        w.traps[t.id] = t
    w.actors["cave spider_0"] = _spider((5, 5), mundetected=True)
    events = findit(w)
    assert texts(events) == [
        "You reveal 2 secret doors, 3 traps, and a hidden monster!"
    ]


def test_findit_a_concealed_hider_counts():
    """C: the findone monster arm -- a concealed hider kind is
    num_mons++ and stops hiding (mundetected = 0)."""
    w = _sweep_world()
    w.actors["cave spider_0"] = _spider((7, 4), mundetected=True)
    events = findit(w)
    assert w.actors["cave spider_0"].mundetected is False
    assert texts(events) == ["You reveal a hidden monster!"]


def test_findit_sweep_is_the_radius_8_octagon():
    """C: do_clear_area(u.ux, u.uy, BOLT_LIM=8, ...) -- a secret door
    8 squares away is in the sweep; 9 is not (the map is 12 wide, so
    the far side clips, but (6-8, 4) = (-2) is off-map: use the east
    side instead)."""
    w = _sweep_world()
    # a door at distance 8: (6+8) is off the 12-wide map, so test the
    # boundary from the west edge of the sweep with a hero at (8, 4)
    w.hero.pos = (8, 4)
    vision_recalc(w)
    w.map.tiles[4][0] = Tile(typ=TerrainType.SDOOR)  # distance 8
    assert texts(findit(w)) == ["You reveal a secret door!"]
    # and one square past the radius is NOT swept (distance 9 would be
    # x = -1: off-map).  Instead pin the constant itself:
    assert DETECT_LIM == 8


# ============================================================
# autosearch: the Searching intrinsic (allmain.c 343-345)
# ============================================================


def _ring(hero):
    ring = Item(
        id="ring_0",
        otype=ObjectType.ARMOR,
        name="ring of searching",
        otyp=ObjType.RIN_SEARCHING.value,
        owornmask=W_RINGL,
    )
    hero.inventory.append(ring)
    return ring


def test_autosearch_runs_with_the_property():
    """C: `if (Searching && !noautosearch && gm.multi >= 0)
    dosearch0(1);` -- the worn ring of searching conveys the prop, so
    the sweep runs (and finds the secret door; aflag does NOT gate the
    terrain arms)."""
    w = _sweep_world()
    _ring(w.hero)
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    events = autosearch(w, SeqRng(0))  # the door's rnl(7 - fund) draw
    assert w.map.tile_at((7, 4)).typ == TerrainType.DOOR
    assert texts(events) == ["You find a hidden door."]


def test_autosearch_is_silent_without_the_property():
    w = _sweep_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    assert autosearch(w, SeqRng()) == []
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR


def test_autosearch_respects_noautosearch():
    """C: `!svl.level.flags.noautosearch` -- the level flag suppresses
    the intrinsic even with the property (rm.h 465)."""
    w = _sweep_world()
    _ring(w.hero)
    w.map.flags.noautosearch = True
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    assert autosearch(w, SeqRng()) == []
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR


def test_step_runs_the_hook_per_turn():
    """The wiring: the hero wears the ring, a secret door is in the
    ring, and the NEXT turn's step (a wait) runs the sweep before the
    monster phase."""
    w = _sweep_world()
    _ring(w.hero)
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    # the turn draws in C's order: the per-turn upkeep (none here),
    # the autosearch door roll, the monster phase's walk shuffle
    step(w, WaitCommand(), _TurnRng(0, 0, 0))
    assert w.map.tile_at((7, 4)).typ == TerrainType.DOOR


def test_step_skips_the_hook_while_occupied():
    """C's gm.multi >= 0 half, the port's reading: an occupation (the
    meal) suspends the hook -- the meal turn changes nothing else."""
    from core.commands import EatCommand
    from core.hunger import hunger_state
    from core.objects import ObjType

    w = _sweep_world()
    _ring(w.hero)
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    ration = Item(
        id="food_0",
        otype=ObjectType.FOOD,
        name="food ration",
        otyp=ObjType.FOOD_RATION.value,
        oclass=7,  # ObjClass.FOOD (the eat_food edibility gate)
    )
    w.items[ration.id] = ration
    ration.carrier = "player"
    w.hero.inventory.append(ration)
    you(w.hero).uhunger = 200
    you(w.hero).uhs = hunger_state(200)
    # the hunger tick draws (metabolism + the accessory die); the eat
    # itself starts the occupation
    step(w, EatCommand(ration.id), _TurnRng(0, 0, 0))
    assert w.occupation is not None
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR  # not swept


def test_step_skips_the_hook_while_asleep():
    """C's gm.multi >= 0 half, the other face: a fainted hero is
    multi-acting (the port's was_asleep gate)."""
    w = _sweep_world()
    _ring(w.hero)
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR)
    you(w.hero).fainted = 3
    # the fainted hero's hunger tick draws (C: !rn2(10) metabolism +
    # the accessory die); the hook itself must NOT draw -- the preset
    # covers the hunger draws only
    step(w, WaitCommand(), _TurnRng(0, 0, 0))
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR  # not swept


# ============================================================
# restrap: the hider's hide-again gate (mon.c 4670-4702)
# ============================================================


def _piercer(pos):
    return make_monster(
        "rock piercer",
        pos=pos,
        hp=10,
        max_hp=10,
        ac=3,
        damage=8,
        mdata=MONS[PM_ROCK_PIERCER],
    )


def _hidden_world(mon_pos=(8, 4), kind="spider"):
    """A world whose hero CANNOT see `mon_pos` while the monster can
    still see the hero: the hero stands behind a wall (C's cansee is
    the line-of-sight IN_SIGHT bit), and the wall is one step from the
    monster, so `m_can_see_u` (the port's sensemon && m_next2u
    stand-in) stays False for the far square.

    `kind="piercer"` builds the M1_HIDE monster the step tests need:
    C's restrap is only reached from `if (is_hider(mtmp->data))`
    (mon.c 1291), and the cave spider is hides_under (M1_CONCEAL),
    NOT a hider -- the direct restrap() tests don't care (the gate is
    the caller's in C too)."""
    w = make_world(
        map=make_map(walls=((4, 3), (4, 4), (4, 5))), hero=make_hero(pos=(1, 4))
    )
    mon = _piercer(mon_pos) if kind == "piercer" else _spider(mon_pos)
    w.actors[mon.id] = mon
    display.docrt(w)
    return w


def test_restrap_hides_an_unwatched_hider_on_room_terrain():
    """C: the ROOM arm -- cansee false, rn2(3) zero, not adjacent:
    mundetected = 1 and the monster stands still."""
    w = _hidden_world()
    mon = w.actors["cave spider_0"]
    hidden = restrap(w, mon, SeqRng(0))
    assert hidden is True
    assert mon.mundetected is True


def test_restrap_refuses_a_watched_hider():
    """C: cansee(mx, my) -> FALSE -- the hero sees the square: the
    hero stands in the OPEN (no wall), so the monster's square is in
    the could-see / IN_SIGHT map."""
    w = make_world(map=make_map(), hero=make_hero(pos=(1, 4)))
    w.actors["cave spider_0"] = _spider((8, 4))
    display.docrt(w)
    mon = w.actors["cave spider_0"]
    assert restrap(w, mon, SeqRng(0)) is False
    assert mon.mundetected is False


def test_restrap_spends_the_rn2_3_draw():
    """C: `|| rn2(3)` -- a non-zero draw refuses the hide; the draw IS
    spent (the empty-SeqRng discipline)."""
    w = _hidden_world()
    mon = w.actors["cave spider_0"]
    assert restrap(w, mon, SeqRng(1)) is False  # 1 % 3 != 0
    assert mon.mundetected is False


def test_restrap_refuses_a_cancelled_hider():
    w = _hidden_world()
    mon = w.actors["cave spider_0"]
    mon.mcan = True
    assert restrap(w, mon, SeqRng()) is False  # no draw: short-circuit


def test_restrap_refuses_a_trapped_hider_outside_a_pit():
    """C: mtrapped && !is_pit -> FALSE -- the port's stand-in is the
    `stuck` counter (the web / pit state)."""
    w = _hidden_world()
    mon = w.actors["cave spider_0"]
    mon.stuck = 3
    web = Trap(id="trap_0", trap_type=TrapType.WEB, pos=mon.pos)
    w.traps[web.id] = web
    assert restrap(w, mon, SeqRng()) is False


def test_restrap_allows_a_pit_trapped_hider():
    """C: the pit exemption (trap.h 113's is_pit)."""
    w = _hidden_world()
    mon = w.actors["cave spider_0"]
    mon.stuck = 3
    pit = Trap(id="trap_0", trap_type=TrapType.PIT, pos=mon.pos)
    w.traps[pit.id] = pit
    assert restrap(w, mon, SeqRng(0)) is True


def test_restrap_refuses_a_monster_that_sees_the_hero():
    """C: sensemon && m_next2u -> FALSE -- the port's stand-in is
    m_can_see_u (no telepathy; the adjacency gate is the live half).
    The monster at (3,4) is one step from the hero (1,4) with the wall
    at (4,*) behind IT, so it sees the hero and cannot hide."""
    w = _hidden_world(mon_pos=(3, 4))
    mon = w.actors["cave spider_0"]
    assert restrap(w, mon, SeqRng(0)) is False
    assert mon.mundetected is False


class _TurnRng(SeqRng):
    """SeqRng plus the port's `shuffle` (the random-walk fallback):
    the turn's draws come first (the autosearch door roll, the
    fainted hunger die), the shuffle reverses the direction list so a
    walk tries (0,1) first."""

    def shuffle(self, seq):
        seq.reverse()


def test_step_a_hidden_hider_does_not_move():
    """C: `if (restrap(mtmp)) return FALSE;` (mon.c 1293) -- the hider
    spends the turn standing still (and hides again).  The monster is
    a rock piercer: C only reaches restrap from the is_hider gate, and
    the spider is a concealer, not a hider."""
    w = _hidden_world(kind="piercer")
    mon = w.actors["rock piercer_0"]
    pos = mon.pos
    # the restrap draw is 0 (-> hides); the rest covers the per-turn
    # upkeep (the hunger tick's dies), anything else the turn draws
    # and the end-of-turn movement ration (Wave 63: the piercer's
    # speed-9 row rounds on one rn2(12) draw -- the trailing 0)
    step(w, WaitCommand(), _TurnRng(0, 0, 0, 0, 0, 0, 0))
    assert mon.pos == pos
    assert mon.mundetected is True


def test_step_a_detected_hider_does_not_move():
    """C: `if (mtmp->mundetected) return FALSE;` (mon.c 1298) -- a
    hider that was found stays put (it does not run off).  C still
    CALLS restrap first (it may re-hide: mundetected stays set either
    way), so the turn draws the rn2(3) and the monster does not move."""
    w = _hidden_world(kind="piercer")
    mon = w.actors["rock piercer_0"]
    mon.mundetected = True
    pos = mon.pos
    # the restrap rn2(3), the hunger tick's dies, the end-of-turn
    # movement ration die (Wave 63)
    step(w, WaitCommand(), _TurnRng(0, 0, 0, 0, 0, 0, 0))
    assert mon.pos == pos


def test_step_a_plain_monster_is_unperturbed():
    """The demo monsters (goblins / orcs / bats -- no M1_HIDE) never
    reach restrap: the move still happens.  The goblin sees the hero
    and runs the FULL mmove walk (monmove.c 1716-2077 -- the wave-61
    re-grounding): it steps toward the hero (the selection loop's
    nearer arm), and the turn draws NOTHING (the hostile search gate
    short-circuits; the approach computation's bat/stalker/light draw
    is not this kind) -- the restrap gate drew NOTHING either (a hider
    would have drawn its rn2(3) first).  The ONE-draw SeqRng is the
    tripwire for both facts: the turn's only draw is the end-of-turn
    movement ration (Wave 63, allmain.c 235) -- the goblin's speed-6
    row rounds on the rn2(12) (preset 0: the ration lands), nothing
    else may draw."""
    w = make_world(
        map=make_map(),
        hero=make_hero(pos=(1, 4)),
        monsters=[make_monster("goblin", pos=(8, 4), mdata=GOBLIN)],
    )
    mon = w.actors["goblin_0"]
    step(w, WaitCommand(), _TurnRng(0))
    assert mon.pos == (7, 4)  # one step toward the hero (x 8 -> 7)
