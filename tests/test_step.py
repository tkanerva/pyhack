"""Tests for step(): one command in, world + events out.

The C ground truth for this suite is the turn engine, in three pieces:

* the hero's own action -- ``domove()`` -> ``domove_core()`` (hack.c
  2695-2991) with ``test_move()`` (hack.c 991-1290) as its obstacle test,
  and ``do_attack()`` -> ``hmon()`` (uhitm.c 819) for a bump;
* the monsters' half of the turn -- ``movemon()`` (mon.c 1329-1355) ->
  ``dochug()`` (monmove.c 689) -> ``m_move()`` (monmove.c 1717-2077),
  with ``distfleeck()`` (monmove.c 532-567) and ``mfndpos()``
  (mon.c 2145-2385) as the "may I hit it / where may I step" pair;
* the wear / pickup / listing commands -- ``dowear()`` (do_wear.c
  2432-2450) -> ``canwearobj()`` / ``accessory_or_armor_on()``
  (2030-2428), ``dotakeoff()`` / ``armor_or_accessory_off()``
  (1771-1829, 1832-1855), ``find_ac()`` (2473-2524) and ``ddoinv()``
  (invent.c 3047 -> ``dispinv_with_action`` 3005-3043).

Three C facts this file has to work around, because pyhack models the
same thing differently.  They are *port models*, not C rules, and every
test that leans on one says so:

* **a C monster acts only when its movement budget is full.**
  ``movemon_singlemon`` skips a monster whose ``movement`` is below
  NORMAL_SPEED = 12 (mon.c 1256-1259), and the budget is re-issued by
  ``mcalcmove()``, which *rounds* a sub-12 speed: a speed-6 goblin
  (``LVL(0, 6, 10, 0, -3)``, monsters.h 728) gets 12 only when
  ``rn2(NORMAL_SPEED) < mmove_adj`` (mon.c 1162-1165).  A C goblin
  therefore acts in roughly half the turns and never on the turn it is
  created (the allotment runs at the *end* of a turn, allmain.c
  231-235).  pyhack gives every monster an action every turn, so each
  monster test below is a one-port-turn observation.
* **C's monster "sight" of the hero is not a line-of-sight test.**
  ``set_apparxy()`` (monmove.c 2199-2267) degrades the hero's position
  only for blindness / invisibility / displacement; ``appr`` in
  ``m_move`` (monmove.c 1859-1891) keys off the ``mcansee`` *flag*.
  A sighted monster with a wall or a closed door in between still heads
  straight for the hero's real square, and a hand-ed monster opens the
  door (``postmov``, monmove.c 1576-1592).  Two tests here pin pyhack's
  simpler "no line of sight -> wander" model and are named ``port_*``.
* **the C messages in this area do not carry the numbers the port's
  do.**  A monster-vs-hero hit is announced by ``hitmsg()`` ("The
  goblin hits!", mhitu.c 27-81) and the amount only reaches the status
  line (``showdamage``, mhitu.c 1912/1920); the port says "hits you for
  2 damage".  "You pick up the X." is likewise the port-wide pick-up
  rendering (C ends the pick-up in ``prinv`` -> ``xprname``, see
  ``test_pickup.py``).  Both are pinned by several suites, so they are
  documented here and not "fixed".
"""

import random

from core import (
    ListCommand,
    MoveCommand,
    PickupCommand,
    TakeOffCommand,
    WaitCommand,
    WearCommand,
    step,
)
from core.events import GameOverEvent, MessageEvent
from core.objects import ObjClass, ObjType, W_ARM
from core.types import (
    DoorMask,
    Item,
    ObjectType,
    Tile,
    TerrainType,
    you,
)
from core.vision import set_tile
from core.worn import uac
from conftest import (
    SeqRng,
    make_hero,
    make_hero_poly,
    make_map,
    make_monster,
    make_world,
)


class _LowRng:
    """An every-draw stand-in answering the LOW end of the range.

    The Wave-205 ``exerchk`` hook adds a periodic rn2(19) draw to the
    per-turn upkeep, so a long step loop is no longer a fixed-length
    SeqRng stream; a stand-in that always answers the low end keeps the
    pin (every roll hits) valid."""

    def randint(self, a, b):
        return a

    def choice(self, seq):
        return seq[0]

    def rn2(self, x):
        return 0


def test_cannot_move_into_wall():
    """C: ``test_move`` refuses an ``IS_OBSTRUCTED`` target (hack.c
    1011, 1048-1072) -- and with ``flags.mention_walls`` OFF, which is
    its default (optlist.h 440-441), it prints **nothing**.  Every
    message in that branch is conditional: a raised drawbridge
    (1050-1051), the Sokoban wall-resistance line (1052-1055), and
    ``pline_dir(dir, "It's %s.", "solid stone")`` under mention_walls
    (1056-1069); the only unconditional one, "There is an obstacle
    there.", is the Underwater arm (1016-1023).  The refusal also
    leaves ``svc.context.move`` 0
    (hack.c 2844-2847), so no time passes at all -- unlike the
    "Ouch!  You bump into a door." arm, which deliberately sets it TRUE
    (1119-1127).

    The port's "can't go" line is its own rendering; what this test
    pins is that the hero stayed put and was told why."""
    w = make_world(map=make_map(walls=((7, 4),)))
    ev = step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero.pos == (6, 4)
    assert any("can't go" in e.text for e in ev if isinstance(e, MessageEvent))


def test_bump_attacks_the_monster():
    """C: ``domove_core`` hands the bump to ``domove_attackmon_at`` ->
    ``do_attack`` -> ``hmon`` and returns TRUE, i.e. the hero's move is
    spent on the attack (hack.c 2787-2800, uhitm.c 819) -- the hero
    never steps into the monster's square, dead or alive.

    The port's ``1d2`` is C's bare-handed base ``rnd(2)`` (uhitm.c 847,
    before the strength and weapon-skill bonuses); the goblin's hp 8
    comes from conftest, not from monsters.h.  The goblin then gets its
    own action in the same turn (the state machine runs ``movemon()``
    after the hero's command, allmain.c 212-216) and misses."""
    w = make_world(monsters=[make_monster(pos=(7, 4))])
    # hero hits for 2 (d20=1, 1d2=2); goblin's counterattack misses (d20=20)
    step(w, MoveCommand(1, 0), SeqRng(1, 2, 20))
    assert w.actors["goblin_0"].hp == 6
    assert w.hero.hp == 25
    assert w.hero.pos == (6, 4)  # bumping does not move the hero


def test_bump_miss():
    """The hero's to-hit is C's ``mhit = (tmp > dieroll)`` with
    ``dieroll = rnd(20)`` (uhitm.c 804-805), so a roll of 20 is the
    always-miss case the port's inclusive ``d20 <= t`` renders as 20.

    The 3 points the goblin hits back for are legal: a goblin's single
    attack is ``ATTK(AT_WEAP, AD_PHYS, 1, 4)`` (monsters.h 729), so a
    bare-handed goblin's ``d(1, 4)`` spans 1..4."""
    w = make_world(monsters=[make_monster(pos=(7, 4))])
    # hero misses (d20=20); goblin hits back for 3 (d20=1, 1d4=3)
    step(w, MoveCommand(1, 0), SeqRng(20, 1, 3))
    assert w.actors["goblin_0"].hp == 8
    assert w.hero.hp == 22


def test_adjacent_monster_attacks_hero():
    """C: an adjacent hero is ``nearby`` -- ``distfleeck`` sets it from
    ``*inrange && monnear()`` (monmove.c 540-542), and the ``m_move``
    call in ``dochug`` is guarded by ``!nearby`` (882-887) -- so the
    goblin attacks instead of walking.  "hits you for 2 damage" is the
    port's wording (C: ``hitmsg`` prints "The goblin hits!",
    mhitu.c 70-77, and the number goes to the status line)."""
    w = make_world(monsters=[make_monster(pos=(7, 4))])
    ev = step(w, WaitCommand(), SeqRng(1, 2))  # goblin hits for 2
    assert w.hero.hp == 23
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert any("hits you for 2 damage" in t for t in texts)


def test_diagonally_adjacent_monster_attacks():
    """Monsters act on the 8-adjacent ring: C's adjacency test is
    ``monnear()`` = ``dist2() < 3`` (mon.c 2481-2487, hacklib.c 673),
    and ``dist2`` is squared Euclidean distance, so all four diagonals
    are 2 and count -- only ``NODIAG()`` monsters lose the diagonals
    (mon.c 2485-2486).  (This is not ``distmin == 1``.)"""
    w = make_world(monsters=[make_monster(pos=(7, 5))])
    ev = step(w, WaitCommand(), SeqRng(1, 2))  # goblin hits for 2
    assert w.hero.hp == 23
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert any("hits you for 2 damage" in t for t in texts)


# ------------------------------------------------------------
# monster movement: the appr block of m_move (monmove.c 1859-1891)
# ------------------------------------------------------------


def test_monster_pursues_visible_hero():
    """C: a sighted, hostile, non-confused goblin gets ``appr = 1``
    (monmove.c 1859, 1867-1874) and steps to the first *strictly*
    nearer candidate in ``mfndpos`` order -- the selection loop keeps a
    square only while ``dist2`` improves (1969-1982), so pursuit costs
    **no** random draw.  ``mfndpos`` enumerates the 3x3 box column-major
    (``for nx`` outside ``for ny``, mon.c 2212-2213), so C's own first
    nearer square from (8,4) toward a hero due west is the diagonal
    (7,3) (dist2 26 < 36); the port instead asks the rng for the
    direction, which is why this test presets one."""
    w = make_world(monsters=[make_monster(pos=(10, 4))])
    step(w, WaitCommand(), SeqRng((-1, 0)))
    assert w.actors["goblin_0"].pos == (9, 4)


def test_monster_pursuit_can_be_diagonal():
    """Monsters may move diagonally: ``mfndpos`` only drops a diagonal
    for ``NODIAG()`` species, an intact doorway on either square, or a
    long-worm squeeze (mon.c 2250-2260).  The hero may move diagonally
    too -- hack.c refuses a diagonal only *into* an intact doorway
    (1140-1150) and through a tight squeeze (1153-1171) -- so this is
    not a hero/monster difference."""
    w = make_world(monsters=[make_monster(pos=(10, 4))])
    step(w, WaitCommand(), SeqRng((-1, -1)))
    assert w.actors["goblin_0"].pos == (9, 3)


def test_blind_monster_wanders_instead_of_pursuing():
    """C-faithful: ``!mtmp->mcansee`` is the first clause that forces
    ``appr = 0`` (monmove.c 1867), i.e. "wander" -- and ``Monster.blind``
    is C's ``mblinded`` countdown (``Bitfield(mblinded, 7)``, monst.h
    151), whose expiry restores ``mcansee`` (mon.c 1200-1202).

    The orthogonal-only assertion is the *port's* random walk: C's
    ``appr == 0`` arm is a reservoir sample over every ``mfndpos``
    candidate, ``!rn2(++chcnt)`` (monmove.c 1972), diagonals included,
    so a real C goblin would step N, NE, E, SE, S or SW here."""
    w = make_world(monsters=[make_monster(pos=(8, 4), blind=3)])
    step(w, WaitCommand(), random.Random(1))
    m = w.actors["goblin_0"]
    assert abs(m.pos[0] - 8) + abs(m.pos[1] - 4) == 1
    assert w.map.is_walkable(m.pos)


def test_port_a_wall_between_monster_and_hero_means_wander():
    """PORT MODEL, not a C rule.  pyhack treats a wall between the
    monster and the hero as "cannot see the hero" and falls back to the
    random walk.  In C there is no such gate on the pursue decision:
    ``set_apparxy`` (monmove.c 2199-2267) only degrades the hero's
    position for blindness / invisibility / displacement, so
    ``mtmp->mux/muy`` stay on the hero's real square, ``appr`` is still
    1, and the goblin walks *around* the wall -- from (8,4) its first
    strictly-nearer ``mfndpos`` candidate is (7,3), dist2 2 < 4.  The
    only line-of-sight test in the whole pursuit path is the
    ``!m_canseeu(mtmp)`` early-out inside ``m_balks_at_approaching``
    (monmove.c 1195), which returns ``appr`` unchanged for a monster
    with no ranged attack."""
    w = make_world(map=make_map(walls=((7, 4),)), monsters=[make_monster(pos=(8, 4))])
    step(w, WaitCommand(), random.Random(1))
    m = w.actors["goblin_0"]
    assert abs(m.pos[0] - 8) + abs(m.pos[1] - 4) == 1


def test_monster_pursues_hero_through_open_door():
    """An open door is an ordinary walkable square: ``accessible()`` is
    ``ACCESSIBLE(typ) && !closed_door()`` (monmove.c 2189-2196) and
    ``closed_door()`` is exactly ``IS_DOOR && (D_LOCKED | D_CLOSED)``
    (2183-2187), so ``D_ISOPEN`` passes.  The doorway still forbids
    *diagonal* passage (mon.c 2250-2254)."""
    walls = [(5, y) for y in range(8) if y != 4]
    w = make_world(
        map=make_map(walls=walls),
        hero=make_hero(pos=(2, 4)),
        monsters=[make_monster(pos=(8, 4))],
    )
    set_tile(w, (5, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.ISOPEN))
    step(w, WaitCommand(), SeqRng((-1, 0)))
    assert w.actors["goblin_0"].pos == (7, 4)


def test_port_closed_door_blocks_pursuit():
    """PORT MODEL, not a C rule.  pyhack hides the hero behind a closed
    door and the goblin falls back to the random walk.

    C: a closed door is a *movement* obstacle, never a sight one.  The
    apparition position is set with no line-of-sight test (monmove.c
    2199-2267), so the goblin still heads for (2,4); and since
    ``can_open = !(nohands(ptr) || verysmall(ptr))`` (m_move, monmove.c
    1767) is true for a hand-ed goblin, ``mon_allowflags`` ORs in
    ``OPENDOOR`` (mon.c 2105-2106), ``mfndpos`` admits the
    ``D_CLOSED`` square (mon.c 2240-2242) and ``postmov`` opens it --
    "The goblin opens a door." (monmove.c 1576-1592).  So the C goblin
    walks to (6,4) and then opens the door."""
    walls = [(5, y) for y in range(8) if y != 4]
    w = make_world(
        map=make_map(walls=walls),
        hero=make_hero(pos=(2, 4)),
        monsters=[make_monster(pos=(8, 4))],
    )
    set_tile(w, (5, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED))
    step(w, WaitCommand(), random.Random(1))
    m = w.actors["goblin_0"]
    # the port's fallback: one orthogonal random-walk step
    assert abs(m.pos[0] - 8) + abs(m.pos[1] - 4) == 1


def test_monster_does_not_walk_onto_occupied_tile():
    """C: a square holding another monster is dropped from ``mfndpos``'s
    candidate list unless the mover may attack it (``mm_aggression``,
    mon.c 2304-2314) or displace it (``mm_displacement``, 2315-2321);
    an ordinary bat next to a goblin has neither, and with no candidate
    left ``m_move`` answers MMOVE_NOMOVES without moving (monmove.c
    1927-1932).

    The bat is therefore walled in on seven sides with a goblin on the
    eighth: whatever direction its wander roll picks, there is nowhere
    legal to go."""
    w = make_world(
        map=make_map(
            walls=(
                (6, 2),
                (7, 2),
                (8, 2),
                (6, 3),
                (8, 3),
                (6, 4),
                (8, 4),
            )
        ),
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="bat", pos=(7, 3)),
            make_monster(pos=(7, 4)),
        ],
    )
    step(w, WaitCommand(), random.Random(1))
    assert w.actors["bat_0"].pos == (7, 3)
    # and they never swap: the goblin cannot end up on the bat's square
    assert w.actors["goblin_0"].pos != (7, 3)


def test_sleeping_monster_loses_turns():
    """C-faithful in the rule, port-specific in the mechanism.  A
    sleeping monster is skipped: ``dochug`` returns 0 at once unless
    ``disturb()`` wakes it (monmove.c 727-731), and ``disturb`` rolls
    ``!rn2(7)`` for an ordinary nearby monster (monmove.c 341-355).

    C's ``msleeping`` is a single BIT -- ``Bitfield(msleeping, 1); /*
    asleep until woken */`` (monst.h 149) -- so there is no countdown to
    decrement: the monster stays asleep until a wake roll succeeds, an
    attacker hits it, or ``wake_msg`` fires.  ``Monster.sleeping`` as a
    per-turn counter is pyhack's model; the observable half (it loses
    its turns while asleep) is what is asserted here."""
    w = make_world(monsters=[make_monster(pos=(8, 4), sleeping=2)])
    step(w, WaitCommand(), random.Random(1))
    assert w.actors["goblin_0"].sleeping == 1
    assert w.actors["goblin_0"].pos == (8, 4)
    step(w, WaitCommand(), random.Random(2))
    assert w.actors["goblin_0"].sleeping == 0


# ------------------------------------------------------------
# the turn engine itself
# ------------------------------------------------------------


def test_asleep_hero_ignores_command():
    """C: a helpless hero never even *reads* the command.  ``moveloop``
    only reaches ``rhack()`` from the ``gm.multi == 0`` branch
    (allmain.c 516-538); while ``gm.multi < 0`` the turn ticks without a
    command (381-389), so an attempted move is dropped silently.
    Sleeping is ``fall_asleep()``: ``nomul(how_long)``,
    ``gm.multi_reason = "sleeping"``, ``u.usleep = svm.moves`` and
    ``nomovemsg = "You wake up."`` (timeout.c 950-974); the "You fall
    asleep." announcement belongs to the caller (timeout.c 788,
    potion.c 907, eat.c 2595, zap.c 2876).

    The port's "asleep" message is therefore its own wording for a
    state C announces elsewhere."""
    w = make_world(hero=make_hero(sleeping=1))
    ev = step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero.pos == (6, 4)
    assert any("asleep" in e.text for e in ev if isinstance(e, MessageEvent))


def test_hero_death_ends_game():
    """C: ``mdamageu`` calls ``done_in_by(mtmp, DIED)`` once
    ``u.uhp < 1`` (mhitu.c 1919-1925) and ``done()`` ends the game --
    the three C endings are ASCENDED / ESCAPED / DIED (end.c), and
    DIED is the non-victory one.

    The hero is POLYMORPHED (the polymorph wave's decision-6 arm
    rehumanizes a form-death at 1 hp instead of dying -- PLAN-
    POLYMORPH.md; the human death arm below is unchanged, and this
    test's hero carries a form so the death path stays pinned)."""
    w = make_world(
        hero=make_hero_poly(hp=25),
        monsters=[make_monster(pos=(7, 4), damage=25)],
    )
    # the goblin hits for 25; the form-death rehumanizes (decision 6).
    ev = step(w, WaitCommand(), SeqRng(1, 25))
    # the form-death rehumanized (decision 6): alive at 1 hp.
    assert w.hero.alive and w.hero.hp == 1
    assert any(
        "old form was not healthy enough" in e.text
        for e in ev
        if isinstance(e, MessageEvent)
    )
    assert not w.over


def test_no_victory_when_all_monsters_dead():
    """PORT RULE (the demo rule retired): C has no "you killed
    everything" ending: a game ends only by ``done(ASCENDED)`` (the
    Amulet out of the dungeon), ``done(ESCAPED)`` or ``done(DIED)``
    (end.c) -- killing the last monster just leaves an empty level.
    The port's demo rule used to end the game on an empty monster list
    (which made killing level 1's monsters "the ending"); it is gone:
    the ONLY victory is reaching the bottom level, which
    ``core.stairs.goto_level`` ends the game with.  An empty level is
    just an empty level."""
    w = make_world(monsters=[make_monster(pos=(7, 4), hp=1, max_hp=1)])
    ev = step(w, MoveCommand(1, 0), SeqRng(1, 1))  # hero hits for 1
    assert not w.over
    assert not any(isinstance(e, GameOverEvent) for e in ev)


def test_no_steps_after_game_over():
    """``done()`` does not return to the turn loop in C -- it builds the
    tombstone and exits (end.c), which is why the port's ``over`` flag
    simply refuses further commands (the hero dead here: the death is
    what ends the game, C's DIED)."""
    w = make_world(
        hero=make_hero(hp=1, max_hp=1),
        monsters=[make_monster(pos=(7, 4), damage=25)],
    )
    step(w, WaitCommand(), SeqRng(1, 25))  # the goblin hits for 25
    assert not w.hero.alive and w.over
    assert step(w, MoveCommand(1, 0), SeqRng()) == []


def test_same_seed_same_game():
    """Same seed + same commands => same game.  C gets the same property
    from one seeded CORE rng stream (``rnglist[CORE]``, rnd.c 24-29,
    seeded by ``init_random``, options.c 7182-7183); nothing in the turn
    engine may read an unseeded source."""
    from core.worldgen import new_world

    def play(seed):
        rng = random.Random(seed)
        w = new_world(rng)
        out = []
        for cmd in (
            MoveCommand(1, 0),
            MoveCommand(0, 1),
            WaitCommand(),
            MoveCommand(-1, 0),
            MoveCommand(0, -1),
            WaitCommand(),
        ):
            out.extend(step(w, cmd, rng))
        return (
            w.hero.hp,
            w.hero.pos,
            w.turn,
            [(type(e).__name__, getattr(e, "text", "")) for e in out],
        )

    assert play(42) == play(42)
    assert play(42) != play(1337)


# ------------------------------------------------------------
# wear / take off / pickup through step (PLAN-ARMOR.md Phase 2)
# ------------------------------------------------------------


def _kit_item(i: int, otyp: ObjType, name: str, **kw) -> Item:
    """A kit item with the fine identity of table row `otyp`, marked
    SEEN up close (Item.dknown, C: observe_object).  The TYPE's table
    state (oc_name_known) is the WORLD's, so `_kit_world` registers it
    there -- C's xname reads the REAL name only for a discovered type
    (an undiscovered armor piece is its description, objnam.c 690-717;
    an undiscovered ring the bare word "ring", 905-908), and the pins
    below quote C's names."""
    it = Item(
        id=f"kit_{i}",
        otype=ObjectType.ARMOR,
        name=name,
        otyp=otyp.value,
        oclass=ObjClass.ARMOR.value,
        dknown=True,
        bknown=True,
        **kw,
    )
    it.carrier = "player"
    return it


def _kit_world(items, **kw):
    """make_world PLUS the kit items' TYPE discovery (oc_name_known /
    oc_encountered, C: makeknown + observe_object -- the same
    bookkeeping apply_discovery does, written straight to the table
    because the items outlive the fixture call that made them)."""
    w = make_world(items=items, **kw)
    for it in items:
        if it.otyp:
            w.obj_tables.name_known.add(it.otyp)
            w.obj_tables.encountered.add(it.otyp)
    return w


def test_step_wear_command_wears_and_drops_ac():
    """C: ``find_ac`` starts from the hero's *form's* AC --
    ``uac = mons[u.umonnum].ac``, 10 for a human -- and subtracts
    ``ARM_BONUS`` of every worn piece (do_wear.c 2471-2510), where
    ``ARM_BONUS = a_ac + spe - erosion`` (hack.h 1543).  Chain mail's
    ``a_ac`` is 5 (``ARMOR("chain mail", ..., ac=5, ...)``,
    objects.h 577-579), so 10 -> 5.  ``uac()`` is that descending value,
    C's ``u.ac``.

    One port simplification: C's ``oc_delay`` for chain mail is 5, so
    ``accessory_or_armor_on`` calls ``nomul(-5)`` ("You finish your
    dressing maneuver.", do_wear.c 2395-2399) and the "You are now
    wearing" line comes from ``Armor_on`` only after that.  The port
    finishes the wear in the single ``step()``.

    The message itself is C's ``on_msg``: ``You("are now wearing %s%s.")``
    (do_wear.c 87-98, ``flags.verbose``-gated); the port's "the"
    article is its rendering."""
    mail = _kit_item(0, ObjType.CHAIN_MAIL, "chain mail")
    w = _kit_world([mail], hero=make_hero(ac=10))
    assert uac(w, w.hero) == 10
    ev = step(w, WearCommand(mail.id), SeqRng())
    assert mail.owornmask == W_ARM
    assert uac(w, w.hero) == 5
    assert any(
        isinstance(e, MessageEvent) and e.text == "You are now wearing the chain mail."
        for e in ev
    )


def test_step_takeoff_command():
    """C: ``armoroff`` refuses a cursed piece first (``cursed()``,
    do_wear.c 1891-1917: "You can't.  It is cursed."), then
    ``nomul(-oc_delay)`` -- again 5 turns for chain mail, "You finish
    taking off your mail." (1923-1972, ``suit_simple_name`` says "mail"
    for any name ending in " mail") -- and the removal runs through
    ``Armor_off`` -> ``off_msg``, ``You("were wearing %s.")``
    (do_wear.c 67-72).  ``off_msg`` deliberately runs *after* the item
    is unworn, so the name does not gain "(being worn)" (2002-2004).
    The phase C routing (PLAN-INVENT.md item 4) makes the name the
    FULL C doname -- the fixture's kit piece is BUC-known (bknown,
    doname's gate objnam.c 1320) but its enchantment is NOT (known
    clear), so C's implicit-uncursed condition fires (1341-1343: the
    ARMOR class takes "uncursed" EVEN when known) and the line reads
    "an uncursed chain mail" under the port's "the" article shape.

    The AC goes back to the bare 10 because ``find_ac`` now subtracts
    nothing."""
    mail = _kit_item(0, ObjType.CHAIN_MAIL, "chain mail", owornmask=W_ARM)
    w = _kit_world([mail], hero=make_hero(ac=10))
    assert uac(w, w.hero) == 5
    ev = step(w, TakeOffCommand(mail.id), SeqRng())
    assert mail.owornmask == 0
    assert uac(w, w.hero) == 10
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "You were wearing an uncursed chain mail."
        for e in ev
    )


def test_step_wear_refusal_consumes_no_state():
    """C: "already wearing" is a free refusal.  ``canwearobj`` answers
    0 after ``already_wearing(c_that_)`` (do_wear.c 2057-2060) and the
    accessory arms do the same (2319-2347), each returning ``ECMD_OK``
    -- so no turn is spent and nothing is worn twice.

    C's line is ``You("are already wearing %s%c", ...)`` with '!' for
    ``c_that_`` (do_wear.c 2010-2014): "You are already wearing that!".
    The port drops the bang; that ending is pinned here as the port's
    rendering."""
    mail = _kit_item(0, ObjType.CHAIN_MAIL, "chain mail", owornmask=W_ARM)
    w = _kit_world([mail], hero=make_hero(ac=10))
    before = (w.turn, uac(w, w.hero))
    # wearing the already-worn mail refuses
    ev = step(w, WearCommand(mail.id), SeqRng())
    assert any(
        isinstance(e, MessageEvent) and e.text == "You are already wearing that."
        for e in ev
    )
    assert (w.turn, uac(w, w.hero)) == before


def test_step_pickup_command():
    """C: the pick-up ends in ``pick_obj`` -> ``addinv`` (pickup.c
    1901-1938) and is reported with ``prinv``/``xprname``, never with
    "You pick up the X." (see ``test_pickup.py``) -- the port's line is
    a repo-wide rendering, so it is documented, not changed.

    The helm is ``HELM("elven leather helm", "leather hat", ..., ac=9,
    can=0, ...)`` (objects.h 445-447), so ``a_ac = 10 - 9 = 1`` and
    ``ARM_BONUS`` is 1: 10 (bare) -> 5 (chain mail in the earlier test's
    terms) -> 4 here.  ``W_ARMH`` is 4 (prop.h 103)."""
    helm = _kit_item(1, ObjType.ELVEN_LEATHER_HELM, "elven leather helm", pos=(6, 4))
    helm.carrier = None  # on the floor, not carried
    w = _kit_world([helm])
    ev = step(w, PickupCommand(), SeqRng())
    assert helm.pos is None and helm.carrier == "player"
    assert helm in w.hero.inventory
    assert any(
        isinstance(e, MessageEvent) and e.text == "You pick up the elven leather helm."
        for e in ev
    )
    # and the picked-up gear can be worn in the same turn sequence
    ev = step(w, WearCommand(helm.id), SeqRng())
    assert helm.owornmask == 4  # W_ARMH
    assert uac(w, w.hero) == 4  # 5 - the helm's bonus of 1
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "You are now wearing the elven leather helm."
        for e in ev
    )


def test_an_inventory_listing_costs_no_turn():
    """C: every listing command answers ``ECMD_OK``, so no time passes
    and the monsters get no turn -- ``ddoinv`` -> ``dispinv_with_action``,
    which is documented as "always returns 'ok'" (invent.c 3000-3043),
    ``dotypeinv`` (4074-4078), ``doprinuse`` (4792-4809) and
    ``doprgold`` (4555-4598) likewise.  That is the whole point of the
    test: the clock, the hunger gauge, the hero and the adjacent goblin
    must all be untouched, with no draw from the rng.

    pyhack answers a ``ListCommand`` with no events at all; C's listing
    does print (an empty pack gets "Not carrying anything." from
    ``display_pickinv``), but the rendering belongs to the console
    front-end, not to the turn engine."""
    w = make_world(monsters=[make_monster(pos=(7, 4))])
    before = (w.turn, you(w.hero).uhunger, w.hero.hp)
    assert step(w, ListCommand("i"), SeqRng()) == []
    assert (w.turn, you(w.hero).uhunger, w.hero.hp) == before
    assert w.actors["goblin_0"].pos == (7, 4)


# ------------------------------------------------------------
# the hero's per-turn hp regeneration (C: allmain.c 288-296 -> regen_hp)
# ------------------------------------------------------------


def test_step_regenerates_a_hurt_hero():
    """C: allmain.c 288-296 -- the moveloop's "maybe heal" block calls
    ``regen_hp(wtcap)`` every turn the hero is hurt (``u.uhp <
    u.uhpmax``, 291), so the hero recovers on his own: the roll is
    ``(u.ulevel + ACURR(A_CON)) > rn2(100)`` (666) -- 13% per turn at
    level 1 / CON 12 -- plus a regeneration ring's guaranteed +1.

    Regression pin: the per-turn upkeep ticked the statuses, Pw, the
    rings and the hunger but NEVER the hero's hit points, so a hurt
    hero healed nothing at all (not even after 200 turns).  A
    zero-answering rng makes every roll hit (0 < 13): one hp a turn.
    (Wave 205: the per-turn ``exerchk`` adds an rn2(19) draw every
    tenth move -- the stream is no longer a pure ``regen_hp`` stream,
    so the stand-in answers EVERY draw at the low end.)"""
    w = make_world(hero=make_hero(hp=25))
    w.hero.hp = 5
    for _ in range(20):
        step(w, WaitCommand(), _LowRng())
    assert w.hero.hp == 25  # capped at max_hp


def test_step_records_the_heros_previous_square():
    """C: hack.c 2780-2781 -- domove records ``u.ux0 = u.ux; u.uy0 =
    u.uy`` BEFORE the move (and before the attack arm).  The port's
    ``You.ux0`` / ``uy0`` (Wave 235) is what core.mthrowu's URETREATING
    roll reads."""
    w = make_world()
    assert (you(w.hero).ux0, you(w.hero).uy0) == (0, 0)  # C's zerou
    start = w.hero.pos
    step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero.pos == (start[0] + 1, start[1])
    assert (you(w.hero).ux0, you(w.hero).uy0) == start
    # a second move re-records it (the new previous square)
    here = w.hero.pos
    step(w, MoveCommand(1, 0), SeqRng())
    assert (you(w.hero).ux0, you(w.hero).uy0) == here


def test_step_sets_the_hero_moved_flag():
    """C: domove sets ``u.umoved`` when the hero's square changes
    (hack.c 2968) and the moveloop clears it before the next command is
    read (allmain.c 514) -- regen_hp's encumbrance gate reads it
    (636: ``wtcap < MOD_ENCUMBER || !u.umoved``)."""
    w = make_world()
    assert w.hero_moved is False
    step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero_moved is True  # this turn's successful step set it...
    step(w, WaitCommand(), SeqRng())
    assert w.hero_moved is False  # ...and the next upkeep cleared it


# ------------------------------------------------------------
# the movement multiplier's countdown (C: allmain.c 380-389)
# ------------------------------------------------------------


def test_immobile_hero_skips_turns_until_the_multiplier_runs_out():
    """C allmain.c 380-389: while ``gm.multi < 0`` the hero never reaches
    ``rhack`` -- the turn ticks, ``++gm.multi`` runs and ``unmul`` fires
    on the turn the counter reaches zero.  C's action gate is
    ``else if (gm.multi == 0) rhack(0)`` (533-537), so the hero ACTS on
    that same turn.

    multi = -2: one turn dropped (-2 -> -1), then the second turn
    unmmuls (-1 -> 0) and the move lands."""
    w = make_world()
    w.multi = -2
    ev = step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero.pos == (6, 4)  # C 533-537: the command was dropped
    assert w.multi == -1
    ev = step(w, MoveCommand(1, 0), SeqRng())
    assert w.multi == 0
    assert any(
        "You can move again." in e.text for e in ev if isinstance(e, MessageEvent)
    )
    assert w.hero.pos == (7, 4)  # ...and the hero acts on that turn


def test_the_multiplier_countdown_prints_the_stored_nomovemsg():
    """C 4183-4185: ``unmul`` prints ``gn.nomovemsg`` when it is set (the
    priest's ghost stores "You regain your composure."), and nothing at
    all for C's silent empty string."""
    w = make_world()
    w.multi = -1
    w.nomovemsg = "You regain your composure."
    ev = step(w, WaitCommand(), SeqRng())
    assert w.multi == 0
    assert any(
        "You regain your composure." in e.text
        for e in ev
        if isinstance(e, MessageEvent)
    )
    w2 = make_world()
    w2.multi = -1
    w2.nomovemsg = ""  # the ball drag's silent setting
    ev = step(w2, WaitCommand(), SeqRng())
    assert w2.multi == 0
    assert not any("move again" in e.text for e in ev if isinstance(e, MessageEvent))


def test_autosearch_is_gated_on_the_pre_countdown_multiplier():
    """C allmain.c 343-345: the Searching hook reads ``gm.multi >= 0``
    BEFORE the per-turn countdown (the hook is at 343, ``++gm.multi``
    at 381), so the turn the counter reaches zero still skips the
    search -- the next turn searches."""
    from core.objects import Prop

    w = make_world(map=make_map(walls=((7, 4),)))
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.CLOSED)
    you(w.hero).intrinsics.add(Prop.SEARCHING)
    w.multi = -1
    step(w, WaitCommand(), SeqRng())  # -1 -> 0: the hook saw -1
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR  # no search
    assert w.multi == 0
    # the next turn the hook reads 0 -> the search runs (rn2(7) == 0)
    step(w, WaitCommand(), SeqRng(0))
    assert w.map.tile_at((7, 4)).typ == TerrainType.DOOR


def test_a_paralysed_hero_loses_the_frozen_turns():
    """C's mcast_paralyze writes ``nomul(-dmg)`` (mcastu.c 764); the port
    now rides the real counter.  A -3 freeze drops two commands, and
    the third turn unmuls and the hero acts (multi == 0)."""
    w = make_world()
    w.multi = -3
    step(w, MoveCommand(1, 0), SeqRng())
    step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero.pos == (6, 4)
    assert w.multi == -1
    step(w, MoveCommand(1, 0), SeqRng())
    assert w.multi == 0
    assert w.hero.pos == (7, 4)
