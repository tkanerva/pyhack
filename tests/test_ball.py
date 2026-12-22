"""Wave 203: core/ball.py -- the ball & chain (src/ball.c).

The pins for every entry point of the port: the pair's floor placement
(placebc / placebc_core / unplacebc / unplacebc_core / the covet pin),
the stacking and "felt" state (bc_order / set_bc / move_bc), the drag
rules of a hero step (drag_ball), the pull (drop_ball), the drag-down
litter (litter / drag_down), the release / fall pair (ballrelease /
ballfall) and the wizard self-check (bc_sanity_check) -- plus the
wiring into core.step._do_move and core.scrolls.unpunish.
"""

from __future__ import annotations

from core import ball, invent
from core.ball import bc_order as pile_order
from core.ball import (
    BC_BALL,
    BC_CHAIN,
    BCPOS_BALL,
    BCPOS_CHAIN,
    BCPOS_DIFFER,
)
from core.commands import MoveCommand
from core.events import MessageEvent
from core.objects import O, ObjClass
from core.objects_defs import W_BALL, W_CHAIN, W_WEP
from core.rnd import Rng
from core.step import step
from core.types import (
    Item,
    ObjectType,
    TerrainType,
    Tile,
    you,
)
from conftest import (
    SeqRng,
    assert_item_locations,
    make_hero,
    make_map,
    make_world,
)


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _chain(item_id="chain_0", **kw):
    item = Item(
        id=item_id,
        otype=ObjectType.TOOL,
        name="iron chain",
        otyp=int(O.IRON_CHAIN),
        oclass=int(ObjClass.BALL),
        owt=120,
    )
    item.owornmask = W_CHAIN
    for key, value in kw.items():
        setattr(item, key, value)
    return item


def _ball(item_id="ball_0", **kw):
    item = Item(
        id=item_id,
        otype=ObjectType.TOOL,
        name="heavy iron ball",
        otyp=int(O.HEAVY_IRON_BALL),
        oclass=int(ObjClass.BALL),
        owt=480,
    )
    item.owornmask = W_BALL
    for key, value in kw.items():
        setattr(item, key, value)
    return item


def _punished(walls=(), hero_kw=None):
    """A world whose hero IS punished: C's placebc state -- both objects
    on the hero's square, the slot bits set, the two globals in You."""
    hero = make_hero(**(hero_kw or {}))
    world = make_world(map=make_map(walls=walls), hero=hero)
    chain = _chain(pos=hero.pos, lev=world.lev)
    ball_obj = _ball(pos=hero.pos, lev=world.lev)
    # the placebc order: the ball first, then the chain (chain on top)
    world.items[ball_obj.id] = ball_obj
    world.items[chain.id] = chain
    you(hero).uchain = chain.id
    you(hero).uball = ball_obj.id
    return world, ball_obj, chain


# ------------------------------------------------------------
# the state readers + placebc / unplacebc (ball.c 119-254)
# ------------------------------------------------------------


def test_punished_reads_the_uball_global():
    """C: Punished (youprop.h 77) is ``uball != 0``."""
    w, _b, _c = _punished()
    assert ball.punished(w) is True
    assert ball.current_ball(w) is w.items["ball_0"]
    assert ball.current_chain(w) is w.items["chain_0"]
    assert ball.punished(make_world(hero=make_hero())) is False


def test_placebc_core_puts_both_under_the_hero():
    """C: placebc_core (120-144) -- the chain always, the ball when the
    hero is not carrying it, both glyphs remembered, bc_order set."""
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    b = _ball()
    c = _chain()
    w.items[b.id] = b
    w.items[c.id] = c
    you(hero).uball = b.id
    you(hero).uchain = c.id
    glyph = w.map.tile_at(hero.pos).glyph
    ball.placebc(w)
    assert b.pos == hero.pos and c.pos == hero.pos
    assert you(hero).bc_order == BCPOS_CHAIN
    assert you(hero).bglyph == glyph and you(hero).cglyph == glyph
    assert_item_locations(w)


def test_placebc_core_with_a_carried_ball_is_bcpos_differ():
    """C 129-136: a carried ball is not placed -- the stacking is
    BCPOS_DIFFER and only the chain goes down."""
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    b = _ball(carrier="player")
    c = _chain()
    w.items[b.id] = b
    w.items[c.id] = c
    hero.inventory.append(b)
    you(hero).uball = b.id
    you(hero).uchain = c.id
    ball.placebc_core(w)
    assert b.pos is None and c.pos == hero.pos
    assert you(hero).bc_order == BCPOS_DIFFER
    assert_item_locations(w)


def test_unplacebc_core_takes_them_off_the_floor():
    """C: unplacebc_core (147-177) -- both unlinked, bc_felt cleared."""
    w, b, c = _punished()
    you(w.hero).bc_felt = BC_BALL | BC_CHAIN
    ball.unplacebc(w)
    assert b.pos is None and c.pos is None
    assert you(w.hero).bc_felt == 0
    # ... and placebc puts them back
    ball.placebc(w)
    assert b.pos == w.hero.pos and c.pos == w.hero.pos
    assert_item_locations(w)


def test_a_live_restriction_denies_placebc_and_unplacebc():
    """C: check_restriction (180-189) -- a nonzero pin denies the plain
    placebc and unplacebc (the covet window)."""
    w, b, c = _punished()
    w.bcrestriction = 7
    ball.unplacebc(w)
    assert b.pos == w.hero.pos  # denied: the pair stays put
    b.pos = None
    c.pos = None
    ball.placebc(w)
    assert b.pos is None and c.pos is None  # denied
    assert ball.check_restriction(w, 0) is False
    assert ball.check_restriction(w, 7) is True
    assert ball.check_restriction(w, ball.OVERRIDE_RESTRICTION) is True


def test_the_covet_pin_round_trip():
    """C: unplacebc_and_covet_placebc (222-233) mints rnd(400) and takes
    the pair off the floor; lift_covet_and_placebc (236-254) only
    accepts that same pin."""
    w, b, c = _punished()
    pin = ball.unplacebc_and_covet_placebc(w, SeqRng(41))
    assert pin == 42 and w.bcrestriction == 42
    assert b.pos is None and c.pos is None
    ball.lift_covet_and_placebc(w, pin + 1)  # the wrong pin
    assert b.pos is None
    ball.lift_covet_and_placebc(w, pin)
    assert b.pos == w.hero.pos and c.pos == w.hero.pos
    assert w.bcrestriction == 0  # placebc_core clears the pin
    assert_item_locations(w)


# ------------------------------------------------------------
# the stacking / blind state (ball.c 354-556)
# ------------------------------------------------------------


def test_bc_order_names_the_top_of_the_pile():
    """C: bc_order (354-371) -- the pile walk answers which is on top."""
    w, b, c = _punished()
    assert pile_order(w) == BCPOS_CHAIN  # chain inserted last = on top
    del w.items[b.id]
    w.items[b.id] = b  # re-registered: the ball is now the newest
    assert pile_order(w) == BCPOS_BALL
    b.pos = None
    assert pile_order(w) == BCPOS_DIFFER


def test_set_bc_marks_both_felt_when_the_ball_is_down():
    """C: set_bc (380-424) -- bc_felt is BC_BALL|BC_CHAIN while the ball
    is on the floor, BC_CHAIN alone when the hero carries it."""
    w, b, c = _punished()
    ball.set_bc(w, True)
    assert you(w.hero).bc_order == BCPOS_CHAIN
    assert you(w.hero).bc_felt == (BC_BALL | BC_CHAIN)
    glyph = w.map.tile_at(w.hero.pos).glyph
    assert you(w.hero).bglyph == glyph and you(w.hero).cglyph == glyph


def test_set_bc_with_a_carried_ball_feels_the_chain_only():
    w, b, c = _punished()
    b.pos = None
    b.carrier = w.hero.id
    w.hero.inventory.append(b)
    ball.set_bc(w, True)
    assert you(w.hero).bc_felt == BC_CHAIN
    assert you(w.hero).bc_order == BCPOS_DIFFER


def test_set_bc_sighted_reads_the_glyph_under_the_pair():
    """C 392-423: a sighted hero's set_bc takes the pair off the map for
    an instant to read the glyph beneath them, then puts them back."""
    w, b, c = _punished()
    w.map.tile_at(w.hero.pos).glyph = 777
    ball.set_bc(w, False)
    assert you(w.hero).bglyph == 777 and you(w.hero).cglyph == 777
    assert b.pos == w.hero.pos and c.pos == w.hero.pos
    assert_item_locations(w)


def test_move_bc_picks_up_and_puts_down():
    """C: move_bc (437-556) -- before=1 takes the pair off the floor,
    before=0 puts them down at the given squares."""
    w, b, c = _punished()
    # the sighted branch removes both when the ball is on the floor
    ball.move_bc(w, 1, BC_CHAIN, w.hero.pos, w.hero.pos)
    assert b.pos is None and c.pos is None
    ball.move_bc(w, 0, BC_CHAIN, (6, 4), (7, 4))
    assert b.pos == (6, 4) and c.pos == (7, 4)
    assert_item_locations(w)


def test_move_bc_zero_control_keeps_the_stacking():
    """C 518-526: with no control the stacking is remembered (bc_order)
    and the chain is put back on top when it was on top."""
    w, b, c = _punished()
    you(w.hero).bc_order = BCPOS_CHAIN
    ball.move_bc(w, 1, 0, w.hero.pos, w.hero.pos)
    ball.move_bc(w, 0, 0, (6, 4), (6, 4))
    assert b.pos == (6, 4) and c.pos == (6, 4)
    # the chain was placed last (on top)
    assert pile_order(w) == BCPOS_CHAIN


# ------------------------------------------------------------
# drag_ball (ball.c 558-874)
# ------------------------------------------------------------


def test_drag_ball_nothing_moved():
    """C 588-591: the destination is within reach of the chain -- no
    control bits, the pair is only picked up."""
    w, b, c = _punished()
    events, drag = ball.drag_ball(w, 7, 4, SeqRng())
    assert drag.keep_going is True
    assert drag.control == 0
    assert drag.ball == w.hero.pos and drag.chain == w.hero.pos
    assert drag.cause_delay is False
    assert events == []


def test_drag_ball_moves_the_chain_only():
    """C 593-772: the ball is within reach of the destination, so only
    the chain needs to move (control = BC_CHAIN).  The chain has to be
    out of reach of the destination for the branch to fire at all."""
    w, b, c = _punished()
    c.pos = (5, 4)  # dist2((7,4), chain) == 4 > 2
    b.pos = (6, 3)  # distmin((7,4), ball) == 1 -- the ball is in reach
    events, drag = ball.drag_ball(w, 7, 4, SeqRng())
    assert drag.keep_going is True
    assert drag.control == BC_CHAIN
    assert drag.ball == (6, 3)
    assert drag.chain == (6, 4)  # C 735-744: the diagonal step-the-middle case
    assert drag.cause_delay is False


def test_drag_ball_drags_the_ball_when_it_is_out_of_reach():
    """C 832-873: the ball is too far away, so both come along -- the
    ball to the chain's old square and the chain to the hero's old one,
    and the drag costs time (cause_delay)."""
    w, b, c = _punished()
    c.pos = (5, 4)
    b.pos = (3, 4)
    events, drag = ball.drag_ball(w, 7, 4, SeqRng())
    assert drag.keep_going is True
    assert drag.control == (BC_BALL | BC_CHAIN)
    assert drag.ball == (5, 4) and drag.chain == w.hero.pos
    assert drag.cause_delay is True
    assert events == []


def test_drag_ball_never_drags_the_chain_into_rock():
    """C 608-628: a chain target that is solid rock sends the drag down
    the SKIP_TO_DRAG path -- the full drag replaces the chain move."""
    # (4, 4) is the middle square between the ball (3,3) and (5,5)
    w, b, c = _punished(walls=[(4, 4)])
    c.pos = (3, 4)  # out of reach of (5,5)
    b.pos = (3, 3)
    events, drag = ball.drag_ball(w, 5, 5, SeqRng())
    assert drag.control == (BC_BALL | BC_CHAIN)
    assert drag.cause_delay is True
    # the open-floor twin: the chain alone moves to the middle
    w2, b2, c2 = _punished()
    c2.pos = (3, 4)
    b2.pos = (3, 3)
    _, drag2 = ball.drag_ball(w2, 5, 5, SeqRng())
    assert drag2.control == BC_CHAIN
    assert drag2.chain == (4, 4)
    assert drag2.cause_delay is False


def test_drag_ball_refuses_when_the_hero_is_too_burdened():
    """C 776-781: ``near_capacity() > SLT_ENCUMBER`` refuses the drag."""
    w, b, c = _punished()
    c.pos = (5, 4)  # the chain must move, so the drag section is reached
    b.pos = (3, 4)
    heavy = Item(
        id="heavy_0",
        otype=ObjectType.TOOL,
        name="boulder",
        owt=2 * invent.weight_cap(w.hero),
        carrier="player",
    )
    w.hero.inventory.append(heavy)
    w.items[heavy.id] = heavy
    assert invent.near_capacity(w.hero) > invent.SLT_ENCUMBER
    events, drag = ball.drag_ball(w, 7, 4, SeqRng())
    assert drag.keep_going is False
    assert _texts(events) == [
        "You cannot carry all that and also drag the heavy iron ball."
    ]


def test_drag_ball_with_a_carried_ball_moves_the_chain_only():
    """C 599-606: when the hero carries the ball only the chain is
    dragged (and only when it is more than one square away)."""
    w, b, c = _punished()
    b.pos = None
    b.carrier = w.hero.id
    w.hero.inventory.append(b)
    c.pos = (6, 4)
    _, drag = ball.drag_ball(w, 8, 4, SeqRng())
    assert drag.control == BC_CHAIN
    assert drag.chain == w.hero.pos  # C 601-604: moved to the hero's square


# ------------------------------------------------------------
# drop_ball / ballrelease / ballfall (ball.c 22-67, 876-966)
# ------------------------------------------------------------


def test_drop_ball_pulls_the_hero_onto_a_pools_square():
    """C 935-946: the ball lands in a pool, so the hero follows it and
    the chain is moved onto the hero's new square."""
    w, b, c = _punished()
    w.map.tiles[4][8] = Tile(typ=TerrainType.POOL)
    b.pos = (8, 4)
    ball.drop_ball(w, 8, 4)
    assert w.hero.pos == (8, 4)
    assert c.pos == (8, 4)
    assert_item_locations(w)


def test_drop_ball_leaves_the_hero_when_the_landing_is_plain():
    """C 943-945: a plain floor square is not a landing -- the hero
    stays where she was (the chain follows her)."""
    w, b, c = _punished()
    b.pos = (8, 4)
    ball.drop_ball(w, 8, 4)
    assert w.hero.pos == (6, 4)
    assert c.pos == w.hero.pos


def test_ballrelease_drops_the_carried_ball():
    """C: ballrelease (23-39) -- the carried ball leaves the pack with
    the "Startled" line and lands on the hero's square."""
    w, b, c = _punished()
    b.pos = None
    b.carrier = w.hero.id
    w.hero.inventory.append(b)
    events = ball.ballrelease(w, True)
    assert _texts(events)[0] == "Startled, you drop the iron ball."
    assert b.carrier is None and b.pos == w.hero.pos


def test_ballrelease_clears_the_weapon_slot():
    """C 28-33: the wielded / alternate / quivered ball is unwielded."""
    w, b, c = _punished()
    b.pos = None
    b.carrier = w.hero.id
    b.owornmask |= W_WEP
    w.hero.inventory.append(b)
    ball.ballrelease(w, False)
    assert not (b.owornmask & W_WEP)


def test_ballfall_hits_the_hero_when_the_ball_is_elsewhere():
    """C: ballfall (43-67) -- the rn2(5) lottery then rn1(7, 25) damage
    (a hard helmet clamps it to 3)."""
    w, b, c = _punished(hero_kw={"hp": 60})
    b.pos = (7, 4)
    events = ball.ballfall(w, SeqRng(1, 3))
    assert "The iron ball falls on your head." in _texts(events)
    assert w.hero.hp == 60 - (25 + 3)


def test_ballfall_misses_when_the_lottery_says_so():
    w, b, c = _punished(hero_kw={"hp": 60})
    b.pos = (7, 4)
    events = ball.ballfall(w, SeqRng(0))
    assert "The iron ball falls on your head." not in _texts(events)
    assert w.hero.hp == 60


# ------------------------------------------------------------
# litter / drag_down / bc_sanity_check (ball.c 968-1107)
# ------------------------------------------------------------


def test_litter_drops_the_heavy_stuff():
    """C: litter (970-988) -- rnd(weight_cap) <= owt loses the item."""
    w, b, c = _punished()
    dagger = Item(
        id="dag_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(O.DAGGER),
        oclass=int(ObjClass.WEAPON),
        owt=10,
        carrier="player",
    )
    w.hero.inventory.append(dagger)
    w.items[dagger.id] = dagger
    events = ball.litter(w, SeqRng(1, 0, 0, 0, 0, 0, 0, 0))
    assert "You drop your dagger and it falls down the stairs with you." in _texts(
        events
    )
    assert dagger.carrier is None
    assert_item_locations(w)


def test_drag_down_forward_drags_the_hero_downstairs():
    """C: drag_down (991-1036) -- a carried ball with no weapon in hand
    falls forward (``!uwep`` short-circuits the rn2(3)), then the rn2(6)
    lottery drags the hero down."""
    w, b, c = _punished(hero_kw={"hp": 60})
    b.pos = None
    b.carrier = w.hero.id
    w.hero.inventory.append(b)
    events = ball.drag_down(w, SeqRng(1, 5))
    assert "You lose your grip on the iron ball." in _texts(events)
    assert "The iron ball drags you downstairs!" in _texts(events)
    assert w.hero.hp == 60 - (5 + 1)


def test_drag_down_backwards_smacks_the_hero():
    """C 1019-1034: a ball on the floor (not carried) is the backwards
    arm: the rn2(2) smack then the rnd(6) drag chance."""
    w, b, c = _punished(hero_kw={"hp": 60})
    # the draws: rn2(2) smack 1, rnd(20) 5, the exercise rn2(2) 0,
    # rnd(6) 0, rnd(3) 0, the drag's exercise rn2(2) 0
    events = ball.drag_down(w, SeqRng(1, 5, 0, 0, 0, 0))
    assert "The iron ball smacks into you!" in _texts(events)
    assert "The iron ball drags you downstairs!" in _texts(events)
    assert w.hero.hp == 60 - (5 + 1) - 1


def test_bc_sanity_check_is_clean_for_a_healthy_pair():
    """C: bc_sanity_check (1039-1107) -- an empty answer is the healthy
    state (C's impossible() has no home; the findings are strings)."""
    w, b, c = _punished()
    assert ball.bc_sanity_check(w) == []


def test_bc_sanity_check_reports_a_ball_without_a_punishment():
    w, b, c = _punished()
    you(w.hero).uball = None  # the global cleared, the objects left behind
    problems = ball.bc_sanity_check(w)
    assert problems and "without being Punished" in problems[0]


# ------------------------------------------------------------
# the wiring: step's hero move, and the scroll's unpunish
# ------------------------------------------------------------


def test_do_move_drags_the_ball_and_chain():
    """C: hack.c 2860-2864 + 2976-2977 -- a hero step drags the pair,
    and the drag puts it down again (core.step._do_move)."""
    w, b, c = _punished()
    c.pos = (5, 4)  # the chain lags behind: the drag drags both
    b.pos = (3, 4)
    step(w, MoveCommand(1, 0), Rng(b"ball-wiring"))
    assert w.hero.pos == (7, 4)
    assert b.pos == (5, 4) and c.pos == (6, 4)
    assert_item_locations(w)


def test_do_move_drags_the_ball_and_charges_the_nomul_delay():
    """C: hack.c 2982-2987 -- the drag's ``cause_delay`` gate calls
    ``nomul(-2)`` with ``gm.multi_reason = "dragging an iron ball"``
    and the silent ``gn.nomovemsg = ""``.  Wave 230 put the real
    ``World.multi`` counter behind it."""
    w, b, c = _punished()
    c.pos = (5, 4)
    b.pos = (3, 4)
    step(w, MoveCommand(1, 0), Rng(b"ball-wiring"))
    assert w.multi == -2
    assert w.multi_reason == "dragging an iron ball"
    assert w.nomovemsg == ""


def test_a_drag_that_moves_nothing_charges_no_delay():
    """The gate is the drag's ``cause_delay`` (hack.c 2982-2987): when
    the chain is already within reach of the destination (ball.c
    588-591's nothing-moved arm) drag_ball answers ``cause_delay``
    FALSE and no nomul(-2) is charged -- the hero keeps the next turn."""
    w, b, c = _punished()
    c.pos = (7, 4)  # the chain already sits on the destination
    step(w, MoveCommand(1, 0), Rng(b"ball-wiring"))
    assert w.hero.pos == (7, 4)
    assert w.multi == 0
    assert w.multi_reason == ""


def test_a_plain_step_charges_no_ball_delay():
    """The gate is ``cause_delay``: a step that does not drag the pair
    (an unpushed chain) leaves the multiplier at 0 -- no delay, and the
    hero keeps the next turn."""
    w = make_world()
    step(w, MoveCommand(1, 0), Rng(b"ball-wiring"))
    assert w.hero.pos == (7, 4)
    assert w.multi == 0
    assert w.multi_reason == ""


def test_unpunish_takes_the_chain_and_leaves_the_ball():
    """C: unpunish (read.c 3066-3078) -- the chain is destroyed, the
    ball persists with its slot bit cleared."""
    from core.scrolls import unpunish

    w, b, c = _punished()
    unpunish(w, w.hero)
    assert you(w.hero).uball is None and you(w.hero).uchain is None
    assert c.id not in w.items
    assert b.id in w.items and not (b.owornmask & W_BALL)
    assert_item_locations(w)
