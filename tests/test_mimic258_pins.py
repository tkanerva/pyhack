"""Wave 258 pins -- the mimic disguise family (the ``mimic`` token's
first rows).

C ground truth:

- makemon.c 2392-2550 (set_mimic_sym): the OBJ_AT / door-wall / maze /
  boulder / ZOO+VAULT gold / DELPHI / TEMPLE altar / SHOP arms, the
  syms[] default roll, the statue / figurine / corpse / egg / tin
  shape tail (mcorpsenm), the altar alignment and the does_block ->
  block_point tail;
- dogmove.c 1431-1543 (the qm[] table, finish_meating,
  mnum_leashable, quickmimic): a pet that ate a mimic corpse takes on
  a quick disguise; finish_meating resets the disguise when the meal
  ends and the eater is not itself a mimic;
- mon.c 1417-1419 / 1451-1452 (m_consume_obj): the deadmimic
  predicate + the pet's quickmimic tail;
- mon.c 4417-4436 (seemimic): a discovered disguise is cleared, its
  named shape freed and its light-blocking undone;
- monmove.c 1386 (m_search_items): the ``mappearance && !iswiz``
  under-object gate (a disguised monster is never circled);
- monmove.c 317 (mon_regen): finish_meating at 0 (the meal tick in
  core.step's digest arm).

Draw budgets:

- quickmimic's qm[] pick spends ONE ``rn2(9)`` when the first row
  already matches (the dog pet: row 1 is the housecat disguise); a
  non-matching first row costs 5 rolls and falls through to the
  default row (C's ``while (--trycnt > 0)``);
- the m_consume_obj deadmimic pin spends NOTHING extra: the small
  mimic corpse is not polyfood (no AD_POLY), not mlevelgain /
  mhealup / mstoning / CARROT, so the eat arm is draw-free;
- finish_meating / seemimic / mnum_leashable are DRAW-FREE (the
  port's newsym reads the vision matrix, no rng);
- the set_mimic_sym statue tail's rndmonnum is the weighted
  reservoir walk (~300 draws -- NOT pinned; the tail is pinned
  through the mcorpsenm write only where the walk is short).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.events import MessageEvent
from core.glyph import Cmap
from core.monst import MONS, PM_NAMES
from core.monst_defs import MapAppearance, NON_PM
from core.objects import ObjClass
from core.objects_enum import ObjType
from core.types import Item, Monster, ObjectType, Room, RoomType, TerrainType, Tile, you


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """The test_dgst_pins ``_mon`` shape."""
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    if "max_hp" not in kw:
        kw["max_hp"] = kw["hp"]
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    return make_monster(kind=kind, pos=pos, name=name, mdata=ptr, mnum=ptr.pmidx, **kw)


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _sight(w):
    from core.vision import IN_SIGHT, vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]
    hv = w.vision
    for row in hv.could_see:
        for x in range(m.width):
            row[x] |= IN_SIGHT


class _ZeroRng:
    """The Wave-248 FixedRng shape: every roll answers 0, so the
    draw-fragile paths (the rndmonnum reservoir walk's ~300 draws,
    the step's movement refill) never run dry.  C's rn2(2) gate reads
    0 -- the first arm of every coin-flip."""

    def randint(self, a, b):
        return 0

    def rn2(self, x):
        return 0

    def rn1(self, x, y):
        return 0

    def rnd(self, x):
        return 0

    def rne(self, x, ulevel=1):
        return 0

    def choice(self, seq):
        return seq[0]


def _corpse(kind: str, id="corpse_0") -> Item:
    """A hand-built corpse of ``kind`` (the _ofood / deadmimic shape)."""
    return Item(
        id=id,
        otype=ObjectType.FOOD,
        name=f"corpse of {kind}",
        otyp=int(ObjType.CORPSE),
        oclass=int(ObjClass.FOOD),
        quan=1,
        corpsenm=PM_NAMES.index(kind),
        lev=1,
    )


# ------------------------------------------------------------
# m_consume_obj's deadmimic tail (mon.c 1417-1419 / 1451-1452)
# ------------------------------------------------------------


def test_m_consume_obj_pet_eating_mimic_corpse_disguises():
    """C 1451-1452: ``ispet && deadmimic`` -> quickmimic(mtmp).  A
    TAMED dog eats a small-mimic corpse: the corpse is consumed
    (delobj), the quickmimic gate passes (meating is set) and the dog
    takes the qm[] disguise.  Draws: the qm[] pick (preset 1 -> row 1,
    the housecat monster disguise -- the dog's own row).  The message
    rides the producer's event list (the port's pattern)."""
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=8)
    w = _world(monsters=[dog])
    _sight(w)
    corpse = _corpse("small mimic")
    w.items[corpse.id] = corpse
    from core.monmove import _m_consume_obj

    events, died = _m_consume_obj(w, dog, corpse, SeqRng(1))
    assert not died
    assert corpse.id not in w.items  # delobj consumed it
    assert dog.m_ap_type == int(MapAppearance.M_AP_MONSTER)
    assert dog.mappearance == PM_NAMES.index("housecat")
    assert any("feels rather" in m for m in _msgs(events))


def test_m_consume_obj_nonpet_eating_mimic_corpse_stays_plain():
    """The control: C's gate is ``ispet && deadmimic`` -- a WILD dog
    eats the same corpse and takes NO disguise (no draw, no message)."""
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, meating=8)
    w = _world(monsters=[dog])
    _sight(w)
    corpse = _corpse("small mimic")
    w.items[corpse.id] = corpse
    from core.monmove import _m_consume_obj

    events, died = _m_consume_obj(w, dog, corpse, SeqRng())
    assert not died
    assert dog.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert dog.mappearance == 0
    assert not any("feels rather" in m for m in _msgs(events))


def test_m_consume_obj_pet_eating_plain_corpse_stays_plain():
    """The second control: a pet eating a NON-mimic corpse (the goblin)
    does not disguise (the deadmimic predicate reads the corpsenm)."""
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=8)
    w = _world(monsters=[dog])
    _sight(w)
    corpse = _corpse("goblin")
    w.items[corpse.id] = corpse
    from core.monmove import _m_consume_obj

    events, died = _m_consume_obj(w, dog, corpse, SeqRng())
    assert not died
    assert dog.m_ap_type == int(MapAppearance.M_AP_NOTHING)


# ------------------------------------------------------------
# quickmimic (dogmove.c 1473-1543)
# ------------------------------------------------------------


def test_quickmimic_protected_hero_gate():
    """C 1480: ``Protection_from_shape_changers`` -> return (the port
    reads the HERO's property, the were._protected precedent).  The
    pet is mid-meal but nothing changes and no draw is spent."""
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=8)
    w = _world(monsters=[dog])
    _sight(w)
    from core.objects_defs import Prop

    you(w.hero).intrinsics.add(Prop.PROT_FROM_SHAPE_CHANGERS)
    from core.dogmove import quickmimic

    events = quickmimic(w, dog, SeqRng())
    assert events == []
    assert dog.m_ap_type == int(MapAppearance.M_AP_NOTHING)


def test_quickmimic_not_meating_gate():
    """C 1480's second disjunct: ``!mtmp->meating`` -> return (the
    quickmimic shape only runs for a pet that JUST ate)."""
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=0)
    w = _world(monsters=[dog])
    from core.dogmove import quickmimic

    events = quickmimic(w, dog, SeqRng())
    assert events == []
    assert dog.m_ap_type == int(MapAppearance.M_AP_NOTHING)


def test_quickmimic_default_row_after_five_misses():
    """C 1492-1502: a pet whose qm[] rows never match (a goblin: no
    row names it) spends 5 rolls (all presets miss) and falls through
    to the DEFAULT row (SIZE(qm) - 1: the tripe ration, M_AP_OBJECT).
    The message names the ration through the object-name ladder."""
    gob = _mon("goblin", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=8)
    w = _world(monsters=[gob])
    _sight(w)
    from core.dogmove import quickmimic

    # preset 3 = row 3 (the kitten disguise -- a goblin is neither),
    # so all 5 rolls miss; the default row answers.
    events = quickmimic(w, gob, SeqRng(3, 3, 3, 3, 3))
    assert gob.m_ap_type == int(MapAppearance.M_AP_OBJECT)
    assert gob.mappearance == int(ObjType.TRIPE_RATION)
    msgs = _msgs(events)
    assert any("feels rather" in m and "tripe" in m for m in msgs)


def test_quickmimic_monster_row_message_names_the_disguise():
    """C 1511-1539's message arm: the hero spots the pet, the
    glyph-change test always answers "no change" (the port's named
    divergence), so the line is always ``You sense that <buf> feels
    rather <what>.`` -- and for a MONSTER disguise ``what`` is the
    disguised form's name (C's pmname ladder)."""
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=8)
    w = _world(monsters=[dog])
    _sight(w)
    from core.dogmove import quickmimic

    # preset 1 -> row 1: the dog thinks about a housecat.
    events = quickmimic(w, dog, SeqRng(1))
    assert dog.m_ap_type == int(MapAppearance.M_AP_MONSTER)
    assert dog.mappearance == PM_NAMES.index("housecat")
    msgs = _msgs(events)
    assert any("feels rather" in m and "housecat" in m for m in msgs)
    assert any("your Dog" in m for m in msgs)  # y_monnam's "your <pet>"


def test_quickmimic_steed_is_dismounted():
    """C 1489-1490: ``mtmp == u.usteed`` -> dismount_steed(DISMOUNT_POLY)
    BEFORE the shape changes (the dismount refers to the original
    shape).  The pet is the hero's steed: the dismount line rides the
    events and the disguise still lands."""
    # C: the steed rides WITH the hero (the same square -- mon.c
    # 273-275 keeps it off the map); landing_spot walks the 8 squares
    # around the hero, so the DISMOUNT_POLY arm spends one tie draw
    # per further viable square (7) before the qm[] pick.
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=8)
    hero = make_hero(pos=(8, 4), usteed=dog.id)
    w = _world(monsters=[dog], hero=hero)
    _sight(w)
    from core.dogmove import quickmimic

    events = quickmimic(w, dog, SeqRng(0, 0, 0, 0, 0, 0, 0, 1))
    msgs = _msgs(events)
    assert any("no longer ride" in m for m in msgs)
    assert dog.m_ap_type == int(MapAppearance.M_AP_MONSTER)


# ------------------------------------------------------------
# finish_meating (dogmove.c 1449-1459) + the step.py meal tick
# ------------------------------------------------------------


def test_finish_meating_resets_a_non_mimic_disguise():
    """C 1452-1458: the meal ends, the monster was disguised and is
    NOT itself a mimic -> the disguise state clears and the square is
    repainted (the port's newsym is draw-free)."""
    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1)
    dog.m_ap_type = int(MapAppearance.M_AP_MONSTER)
    dog.mappearance = PM_NAMES.index("housecat")
    w = _world(monsters=[dog])
    _sight(w)
    from core.dogmove import finish_meating

    finish_meating(w, dog)
    assert dog.meating == 0
    assert dog.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert dog.mappearance == 0


def test_finish_meating_keeps_a_mimics_disguise():
    """C 1453's ``mtmp->data->mlet != S_MIMIC`` gate: a mimic that ate
    keeps its disguise when its meal ends (the reset is for the
    NON-mimic eaters only)."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    mimic.m_ap_type = int(MapAppearance.M_AP_OBJECT)
    mimic.mappearance = int(ObjType.BOULDER)
    w = _world(monsters=[mimic])
    _sight(w)
    from core.dogmove import finish_meating

    finish_meating(w, mimic)
    assert mimic.meating == 0
    assert mimic.m_ap_type == int(MapAppearance.M_AP_OBJECT)
    assert mimic.mappearance == int(ObjType.BOULDER)


def test_step_meal_tick_runs_finish_meating_at_zero():
    """C monmove.c 313-318 (the mon_regen digest arm, ticked in
    core.step's monster loop): the meating counter runs down every
    monster turn and finish_meating fires at 0 -- the disguised pet's
    disguise clears on the tick that empties the counter."""
    from core.commands import WaitCommand
    from core.step import step

    dog = _mon("dog", pos=(8, 4), hp=30, max_hp=30, mtame=1, meating=1)
    dog.m_ap_type = int(MapAppearance.M_AP_MONSTER)
    dog.mappearance = PM_NAMES.index("housecat")
    w = _world(monsters=[dog])
    _sight(w)
    # the whole turn runs (the meal tick + the monster's own move /
    # the movement refill): the zero rng never runs dry.
    step(w, WaitCommand(), _ZeroRng())
    assert dog.meating == 0
    assert dog.m_ap_type == int(MapAppearance.M_AP_NOTHING)


# ------------------------------------------------------------
# seemimic (mon.c 4417-4436)
# ------------------------------------------------------------


def test_seemimic_clears_a_monster_disguise():
    """C 4417-4436: the disguise is DISCOVERED -- the state clears,
    the named shape is freed and (when the disguise blocked light)
    the square unblocks.  A monster disguise does not block light, so
    the arm is the state clear alone."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    mimic.m_ap_type = int(MapAppearance.M_AP_MONSTER)
    mimic.mappearance = PM_NAMES.index("housecat")
    w = _world(monsters=[mimic])
    _sight(w)
    from core.monmove import seemimic

    seemimic(w, mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert mimic.mappearance == 0


def test_seemimic_unblocks_a_boulder_disguise():
    """C 4431-4433: a disguise that blocked light (the boulder:
    is_lightblocker_mappear) is UNBLOCKED on discovery -- the
    ``does_block`` arm's inverse.  The pin grounds the arm RUNS (the
    state clears, the rescan executes without raising); its OBSERVABLE
    light effect is gated by the port's ``does_block`` STUB (vision.py
    328: "mimics mimicking a door or boulder block light -- mimic
    handling is not ported yet" -- does_block does not read m_ap_type),
    so a neutered-unblock mutation SURVIVES on this fixture.  That is a
    MASKED GATE -- a fact, recorded here and in HANDOFF; the arm itself
    is a faithful port of C and goes observable the day does_block reads
    the disguise state."""
    from core.vision import does_block

    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    mimic.m_ap_type = int(MapAppearance.M_AP_OBJECT)
    mimic.mappearance = int(ObjType.BOULDER)
    w = _world(monsters=[mimic])
    _sight(w)
    # the port's does_block does NOT read the disguise (the STUB), so
    # the square is not blocked by the disguise alone -- the arm is
    # exercised (and its effect recorded as masked), not observable.
    assert does_block(w, mimic.pos) == 0
    from core.monmove import seemimic

    seemimic(w, mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert mimic.mappearance == 0


def test_seemimic_frees_the_named_shape():
    """C 4424-4426: has_mcorpsenm -> freemcorpsenm (the statue /
    figurine / altar disguise's named shape is released on
    discovery)."""
    from core.makemon import has_mcorpsenm

    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    mimic.m_ap_type = int(MapAppearance.M_AP_OBJECT)
    mimic.mappearance = int(ObjType.STATUE)
    mimic.mcorpsenm = PM_NAMES.index("kitten")
    w = _world(monsters=[mimic])
    _sight(w)
    assert has_mcorpsenm(mimic)
    from core.monmove import seemimic

    seemimic(w, mimic)
    assert not has_mcorpsenm(mimic)
    assert mimic.mcorpsenm == NON_PM


# ------------------------------------------------------------
# mnum_leashable (dogmove.c 1463-1471)
# ------------------------------------------------------------


def test_mnum_leashable_ladder():
    """C 1466-1470: in [LOW_PM, HIGH_PM], not PM_LONG_WORM, solid,
    and (!nolimbs || has_head).  The dog (limbs + head) is leashable;
    the long worm is not (the explicit arm); a jelly (no limbs, no
    head) is not; a rock piercer (no limbs, HAS a head) IS (the
    has_head arm)."""
    from core.dogmove import mnum_leashable

    assert mnum_leashable(PM_NAMES.index("dog"))
    assert not mnum_leashable(PM_NAMES.index("long worm"))
    assert not mnum_leashable(PM_NAMES.index("gelatinous cube"))
    assert mnum_leashable(PM_NAMES.index("rock piercer"))
    assert not mnum_leashable(NON_PM)  # the range guard


# ------------------------------------------------------------
# the m_search_items disguised-monster gate (monmove.c 1386)
# ------------------------------------------------------------


def test_search_gate_skips_a_disguised_monster():
    """C 1384-1388: ``mtoo->mappearance && !iswiz`` -- a disguised
    monster standing on the object's square stops the walk there (the
    square is skipped, the goal stays the incoming one).  The control
    (the next pin) removes the disguise and the SAME world finds the
    object -- so the disjunct is the difference, not the fixture."""
    from core.monmove import m_search_items

    def _search(disguised: bool):
        gob = _mon("goblin", pos=(8, 4), hp=30, max_hp=30)
        if disguised:
            gob.m_ap_type = int(MapAppearance.M_AP_OBJECT)
            gob.mappearance = int(ObjType.BOULDER)
        w = _world(monsters=[gob])
        _sight(w)
        # a dagger on the goblin's own square (a boulder would fail
        # could_reach_item -- the non-thrower cannot reach past it)
        dagger = Item(
            id="dagger_0",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=int(ObjType.DAGGER),
            oclass=int(ObjClass.WEAPON),
            quan=1,
            pos=(8, 4),
            lev=1,
        )
        w.items[dagger.id] = dagger
        done, goal, _appr = m_search_items(w, SeqRng(), gob, goal=(2, 2))
        return done, goal

    # the disguised goblin never circles its own square: the walk is
    # skipped and the goal stays the incoming hero square
    done, goal = _search(disguised=True)
    assert not done
    assert goal == (2, 2)
    # the control: without the disguise the SAME walk finds the boulder
    # under the goblin (C 1430's own-square hit -> done)
    done, goal = _search(disguised=False)
    assert done
    assert goal == (8, 4)


# ------------------------------------------------------------
# set_mimic_sym (makemon.c 2392-2550) -- the draw-free arms
# ------------------------------------------------------------


def test_set_mimic_sym_object_on_the_square():
    """C 2417-2419: OBJ_AT -> M_AP_OBJECT over the topmost floor
    object's otyp (the DRAW-FREE arm)."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _world(monsters=[mimic])
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(ObjType.DAGGER),
        oclass=int(ObjClass.WEAPON),
        quan=1,
        pos=(8, 4),
        lev=1,
    )
    w.items[dagger.id] = dagger
    from core.makemon import set_mimic_sym

    set_mimic_sym(w, SeqRng(), mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_OBJECT)
    assert mimic.mappearance == int(ObjType.DAGGER)


def test_set_mimic_sym_door_wall_vertical():
    """C 2420-2438: a wall / door / secret square -> M_AP_FURNITURE;
    the horizontal door needs a left-side wall type (C 2429-2435), so
    a plain STONE wall on the right answers the VERTICAL door
    (S_vcdoor) -- DRAW-FREE."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _world(monsters=[mimic])
    # C's IS_WALL excludes STONE (types.is_wall: VWALL..DBWALL);
    # a VWALL square answers the door / wall / secret arm.
    w.map.tiles[4][8] = Tile(typ=TerrainType.VWALL)
    from core.makemon import set_mimic_sym

    set_mimic_sym(w, SeqRng(), mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_FURNITURE)
    assert mimic.mappearance == int(Cmap.S_vcdoor)


def test_set_mimic_sym_boulder_outside_a_room():
    """C 2444-2446: roomno < 0 (outside a room) and no trap -> the
    BOULDER disguise (the default fixture square: DRAW-FREE)."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _world(monsters=[mimic])
    from core.makemon import set_mimic_sym

    set_mimic_sym(w, SeqRng(), mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_OBJECT)
    assert mimic.mappearance == int(ObjType.BOULDER)


def _room_world(mimic, rtype: RoomType):
    """The fixture: a one-room map whose room is ``rtype``, the mimic
    on its floor square."""
    m = make_map(width=12, height=8)
    room = Room(rtype=rtype, lx=4, hx=10, ly=2, hy=6)
    m.rooms.append(room)
    for y in range(2, 7):
        for x in range(4, 11):
            m.tiles[y][x] = Tile(typ=TerrainType.ROOM, roomno=3)  # ROOMOFFSET = 3
    w = make_world(map=m, hero=make_hero(pos=(2, 2)), monsters=[mimic])
    w.lev = 1
    return w


def test_set_mimic_sym_zoo_gold():
    """C 2447-2449: a ZOO room -> GOLD_PIECE (DRAW-FREE)."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _room_world(mimic, RoomType.ZOO)
    from core.makemon import set_mimic_sym

    set_mimic_sym(w, SeqRng(), mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_OBJECT)
    assert mimic.mappearance == int(ObjType.GOLD_PIECE)


def test_set_mimic_sym_vault_gold():
    """C 2447-2449's second disjunct: a VAULT room -> GOLD_PIECE too."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _room_world(mimic, RoomType.VAULT)
    from core.makemon import set_mimic_sym

    set_mimic_sym(w, SeqRng(), mimic)
    assert mimic.mappearance == int(ObjType.GOLD_PIECE)


def test_set_mimic_sym_temple_altar():
    """C 2458-2460 + 2538-2542: a TEMPLE room -> the altar disguise
    and the altar's named shape is the random alignment (the arm's
    own draw: preset 0 -> algn -1, chaotic; the AM_NONE roll is the
    in-hell disjunct, dead on the main dungeon)."""
    from core.monst_defs import align2amask

    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _room_world(mimic, RoomType.TEMPLE)
    from core.makemon import set_mimic_sym

    set_mimic_sym(w, SeqRng(0), mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_FURNITURE)
    assert mimic.mappearance == int(Cmap.S_altar)
    assert mimic.mcorpsenm == align2amask(-1)


def test_set_mimic_sym_delphi_statue_or_fountain():
    """C 2450-2457: the Oracle room -> a statue (rn2(2) == 0) or a
    fountain.  The preset 0 arm is the statue (the arm's own draw)."""
    # the statue tail's rndmonnum is the ~300-draw reservoir walk --
    # the zero rng answers its rn2 gates 0 (the statue arm) and never
    # runs dry through the walk.
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _room_world(mimic, RoomType.DELPHI)
    from core.makemon import set_mimic_sym

    set_mimic_sym(w, _ZeroRng(), mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_OBJECT)
    assert mimic.mappearance == int(ObjType.STATUE)


def test_set_mimic_sym_maze_statue():
    """C 2439-2443: a maze level (not Sokoban) -> the rn2(2) gate
    picks a statue; preset 0 answers the statue (the arm's own draw)."""
    mimic = _mon("small mimic", pos=(8, 4), hp=20, max_hp=20)
    w = _world(monsters=[mimic])
    w.map.flags.is_maze_lev = True
    from core.makemon import set_mimic_sym

    # the rn2(2) gate reads 0 (the statue) and the statue tail's
    # rndmonnum walk never runs dry through the zero rng.
    set_mimic_sym(w, _ZeroRng(), mimic)
    assert mimic.m_ap_type == int(MapAppearance.M_AP_OBJECT)
    assert mimic.mappearance == int(ObjType.STATUE)
