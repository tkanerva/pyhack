"""Wave 281 pins: the `steed` sweep, part 2 (the groups 3-8 queue,
PLAN-SKELETON).  Three arms closed, C ground truth verified span by
span:

- mon.c 1148-1153 (the gallop arm of ``mcalcmove``): a steed with
  ``You.ugallop`` left scales ``mmove`` by 4/3 or 5/3 (C's
  ``rn2(2) ? 4 : 5``) BEFORE the m_moving rounding.
- trap.c 2462-2479 (``trapeffect_poly_trap``'s verbbuf): riding, the
  hero leads the steed onto the trap ("You lead the <name> onto a
  polymorph trap!"); the VIASITTING half re-tokenised to `sit`.
- detect.c 351-400 (``gold_detect``): a steed-carried gold find sets
  ``steedgold`` and the sweep continues; the feeling ladder reads the
  hero's gold-golem form, the pack, then the steed's financial
  situation.

The `steed` token retires with this wave (its last rows closed or
re-tokenised: dogmove's forced domonnoise -> setvoice, throw's dz>0
potionhit -> potions, start/end_engulf's display halves -> display).
"""

from __future__ import annotations

from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import ObjType
from core.objects_defs import ObjClass
from core.detect import gold_detect
from core.types import Item, ObjectType, ScrollType, TrapType, you
from conftest import (
    SeqRng,
    make_hero,
    make_monster,
    make_world,
)


def _pm(name: str) -> int:
    return PM_NAMES.index(name)


def _pony(name="pony", mtame=2, pos=(6, 4), **kw):
    """A pony carrying its table row, parked ON the hero's square (the
    port's steed convention, test_steed280's shape)."""
    ptr = MONS[_pm(name)]
    kw.setdefault("hp", 20)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=name.replace(" ", "_"),
        pos=pos,
        name=name,
        mdata=ptr,
        mnum=ptr.pmidx,
        mtame=mtame,
        **kw,
    )


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def make_scroll(scroll_type=ScrollType.GOLD_DETECTION, id="scr_0", **kw):
    return Item(
        id=id,
        otype=ObjectType.SCROLL,
        name=scroll_type.name.lower().replace("_", " "),
        scroll_type=scroll_type,
        carrier="player",
        **kw,
    )


def add_scroll(world, scroll):
    world.items[scroll.id] = scroll
    world.hero.inventory.append(scroll)
    return scroll


def gold(id="gold_0", pos=None, carrier=None, quan=10):
    return Item(
        id=id,
        otype=ObjectType.COIN,
        name="gold piece",
        otyp=int(ObjType.GOLD_PIECE),
        oclass=int(ObjClass.COIN),
        pos=pos,
        carrier=carrier,
        quan=quan,
    )


# ------------------------------------------------------------
# mon.c 1148-1153: the gallop arm of mcalcmove
# ------------------------------------------------------------


def _gallop_world(ugallop=5):
    """Hero riding a pony (table mmove 16) with `ugallop` turns left."""
    pony = _pony(hp=20, max_hp=20)
    assert pony.mdata.mmove == 16, f"pony mmove is {pony.mdata.mmove}"
    hero = make_hero(pos=(6, 4), hp=30, usteed=pony.id, ugallop=ugallop)
    return make_world(hero=hero, monsters=[pony]), pony


def test_gallop_arm_scales_by_four_thirds_on_a_one_coin():
    """C 1152: ``mmove = ((rn2(2) ? 4 : 5) * mmove) / 3`` -- rn2(2)==1
    scales by 4/3: 16 -> 21; then the m_moving rounding (21 % 12 = 9):
    preset 8 bumps (12 + 12 = 24), preset 9 keeps (12).  The coin is
    drawn FIRST (SeqRng(1, 8))."""
    from core.monmove import mcalcmove

    w, pony = _gallop_world()
    assert mcalcmove(pony, SeqRng(1, 8), True, w) == 24
    assert mcalcmove(pony, SeqRng(1, 9), True, w) == 12


def test_gallop_arm_scales_by_five_thirds_on_a_zero_coin():
    """rn2(2)==0 scales by 5/3: 16 -> 26; rounding 26 % 12 = 2, so
    mmove drops to 24 first: preset 1 (< 2) bumps to 36, preset 2
    keeps 24."""
    from core.monmove import mcalcmove

    w, pony = _gallop_world()
    assert mcalcmove(pony, SeqRng(0, 1), True, w) == 36
    assert mcalcmove(pony, SeqRng(0, 2), True, w) == 24


def test_gallop_arm_needs_the_steed_and_the_gallop():
    """No ugallop: the arm is dormant (a plain mcalcmove -- one draw).
    Not the steed: same.  And without a world the arm is a no-op."""
    from core.monmove import mcalcmove

    w, pony = _gallop_world(ugallop=0)
    # plain mcalcmove on mmove 16: 16 % 12 = 4 -- preset 3 bumps, 4 keeps
    assert mcalcmove(pony, SeqRng(3), True, w) == 24
    assert mcalcmove(pony, SeqRng(4), True, w) == 12
    assert mcalcmove(pony, SeqRng(4), True) == 12  # no world: same

    other = make_monster(kind="goblin", pos=(8, 4))
    other.mdata = MONS[_pm("goblin")]
    other.mnum = other.mdata.pmidx
    assert other.mdata.mmove == 6
    w.actors[other.id] = other
    # the other monster is not the steed: no coin, the rounding die
    # (preset 6 >= 6: down) answers 0
    assert mcalcmove(other, SeqRng(6), True, w) == 0


def test_gallop_arm_fires_at_m_moving_false_too():
    """The worm's mcalcmove(worm, rng, False) call: the gallop arm
    runs (C's 1148 sits above the m_moving gate) -- 16 -> 21 (coin 1)
    or 16 -> 26 (coin 0), no rounding draw."""
    from core.monmove import mcalcmove

    w, pony = _gallop_world()
    assert mcalcmove(pony, SeqRng(1), False, w) == 21
    assert mcalcmove(pony, SeqRng(0), False, w) == 26


# ------------------------------------------------------------
# trap.c 2462-2479: the poly-trap verbbuf, riding
# ------------------------------------------------------------


def _poly_trap_world_riding():
    """A POLY_TRAP under a riding hero (the test_polymorph fixture's
    shape: hero on the STALKER row, polyok)."""
    from core.types import Trap as _Trap

    w = make_world(
        hero=make_hero(pos=(6, 4), hp=30),
        traps=[_Trap(id="trap_0", trap_type=TrapType.POLY_TRAP, pos=(6, 4))],
    )
    pony = _pony(hp=20, max_hp=20, pos=(6, 4))
    w.actors[pony.id] = pony
    you(w.hero).usteed = pony.id
    w.hero.mdata = MONS[_pm("stalker")]
    w.hero.mnum = _pm("stalker")
    return w


def test_poly_trap_while_riding_leads_the_steed_onto_it():
    """C 2474-2477: riding, the verbbuf is "lead %s onto" with
    x_monnam(usteed, ARTICLE_THE, SUPPRESS_SADDLE) -- the line names
    the steed, not "step".  Draws: trigger roll, shock gate, pick,
    failure roll, timer, the ant's d(2,8) (the test_polymorph budget)."""
    from core.rules import run_effects
    from core.traps import check_traps

    w = _poly_trap_world_riding()
    _, events = run_effects(
        w, check_traps(w, "player", SeqRng(5, 0, 0, 4, 500, 0, 0)), SeqRng()
    )
    assert "You lead the pony onto a polymorph trap!" in _texts(events)
    assert "You step onto a polymorph trap!" not in _texts(events)
    assert "trap_0" not in w.traps


# ------------------------------------------------------------
# detect.c 351-400: gold_detect's steedgold ladder
# ------------------------------------------------------------


def test_gold_detect_steed_carried_gold_keeps_the_sweep_going():
    """C 351-352: gold carried by the STEEED sets steedgold and the
    sweep continues (no early return); with nothing else found the
    feeling is the steed's financial situation (mtame > 0: YOUR)."""
    pony = _pony(hp=20, max_hp=20, mtame=2)
    hero = make_hero(pos=(6, 4), hp=30, usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    g = gold(carrier=pony.id)
    w.items[g.id] = g
    pony.inventory.append(g)
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert detected == 1
    assert _texts(events) == [
        "You feel interested in your pony's financial situation."
    ]
    assert s.id not in w.items  # strange_feeling used the scroll up


def test_gold_detect_steed_carried_gold_wild_steed_says_the():
    """C 396-398: a wild steed (mtame == 0) takes ARTICLE_THE."""
    pony = _pony(hp=20, max_hp=20, mtame=0)
    hero = make_hero(pos=(6, 4), hp=30, usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    g = gold(carrier=pony.id)
    w.items[g.id] = g
    pony.inventory.append(g)
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert detected == 1
    assert _texts(events) == [
        "You feel interested in the pony's financial situation."
    ]


def test_gold_detect_hero_is_a_gold_golem():
    """C 389-390: the hero's own data is PM_GOLD_GOLEM -- "You feel
    like a million <currency(2)>!" (the feeling ladder's first rung)."""
    hero = make_hero(pos=(6, 4), hp=30)
    hero.mdata = MONS[_pm("gold golem")]
    hero.mnum = _pm("gold golem")
    w = make_world(hero=hero)
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert detected == 1
    assert _texts(events) == ["You feel like a million zorkmids!"]


def test_gold_detect_steed_gold_beats_the_poor_line_but_not_the_pack():
    """The ladder order (C 384-402): steedgold beats "materially poor"
    but a hero-carried gold pile beats steedgold (the money_cnt rung
    precedes the steedgold rung)."""
    pony = _pony(hp=20, max_hp=20, mtame=1)
    hero = make_hero(pos=(6, 4), hp=30, usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    g = gold(carrier=pony.id)
    w.items[g.id] = g
    pony.inventory.append(g)
    mine = gold(id="gold_mine", carrier="player")
    w.items[mine.id] = mine
    w.hero.inventory.append(mine)
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert detected == 1
    assert _texts(events) == [
        "You feel worried about your future financial situation."
    ]
