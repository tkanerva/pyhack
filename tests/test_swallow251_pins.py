"""Wave 251 pins -- the swallowed-hero interactions, part 1.

C ground truth: dokick.c 1335-1351 (the swallowed kick), mondata.c
1562 / 1576 (the monstseesu / monstunseesu early-outs), lock.c
408-412 (the pick_lock refusal), read.c 1686-1688 (the taming
swallow), read.c 1934-1935 / 2305-2308 / 2398-2403 (the earth-scroll
containment chain) and mhitm.c 525-527 (the AT_ENGL engulfing_u arm).

The swallow state (you(hero).uswallow / ustuck) landed in Wave 250
(core.uhitm.gulpum + core.steed.set_ustuck); these pins drive the six
reader arms that became reachable with it.  Draw budgets are SeqRng
tripwires; an empty SeqRng is the tripwire for a draw-free path.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world
from dataclasses import replace

from core.events import MessageEvent
from core.kick import dokick
from core.lock import pick_lock
from core.mondata import M_SEEN_FIRE, monstseesu, monstunseesu
from core.monst import MONS, PM_NAMES
from core.objects import ObjType
from core.scrolls import _seffect_earth, drop_boulder_on_player
from core.tame import seffect_taming
from core.types import Item, ObjectType, ScrollType, you
from core.vision import vision_recalc


def _row(kind: str, **repl):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    if repl:
        ptr = replace(ptr, **repl)
    return ptr


def _mon(kind: str, pos=(8, 4), **kw):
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


def _seen(w):
    """test_scroll._seen: vision_recalc so a mid-read cansee gate
    answers (a bare test world sees nothing until one runs)."""
    vision_recalc(w)
    return w


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _swallowed_hero(w, stuck_id: str):
    """Put the hero inside the gullet of ``stuck_id`` (C's u.uswallow +
    u.ustuck; the set_ustuck writer, mon.c 3425-3442)."""
    hero = w.hero
    you(hero).uswallow = True
    you(hero).ustuck = stuck_id
    you(hero).ustuck_mid = 0
    return hero


def _scroll(w, scr_type: ScrollType, **kw):
    it = Item(
        id=w.new_id("obj"),
        otype=ObjectType.SCROLL,
        name=scr_type.name.lower().replace("_", " "),
        scroll_type=scr_type,
        carrier=w.hero.id,
        **kw,
    )
    w.items[it.id] = it
    return it


# ------------------------------------------------------------
# 1. dokick's u.uswallow head (dokick.c 1335-1351)
# ------------------------------------------------------------


def test_kick_swallowed_legs_pinned():
    """C 1337-1339: roll 0 -- "You can't move your legs!"; the kick
    spends the turn and NOTHING else (the one-draw tripwire)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    _swallowed_hero(w, "purple_worm_0")
    ev = dokick(w, w.hero.id, 1, 0, SeqRng(0))
    assert _msgs(ev) == ["You can't move your legs!"]


def test_kick_swallowed_burp_when_digests():
    """C 1340-1344: roll 1 + the engulfer digests -- "%s burps loudly."
    (the purple worm's AD_DGST / AT_ENGL row)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    _swallowed_hero(w, "purple_worm_0")
    ev = dokick(w, w.hero.id, 1, 0, SeqRng(1))
    assert _msgs(ev) == ["Purple worm burps loudly."]


def test_kick_swallowed_feeble_without_digests():
    """C 1345-1349: roll 1 + a NON-digesting engulfer (the soldier ant
    AD-wrap-only row) -- the fall-through feeble-kick line."""
    w = _world(monsters=[_mon("soldier ant", pos=(2, 2))])
    _swallowed_hero(w, "soldier_ant_0")
    ev = dokick(w, w.hero.id, 1, 0, SeqRng(1))
    assert _msgs(ev) == ["Your feeble kick has no effect."]


def test_kick_swallowed_roll2_feeble():
    """C 1347-1349: roll 2 (default) -- the feeble kick, no digests
    read."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    _swallowed_hero(w, "purple_worm_0")
    ev = dokick(w, w.hero.id, 1, 0, SeqRng(2))
    assert _msgs(ev) == ["Your feeble kick has no effect."]


def test_kick_unswallowed_is_unchanged():
    """The head gate: a NORMAL hero's kick does NOT draw the rn2(3)
    (the exact budget: the kick_dumb exercise(A_DEX) die + the rn2(3)
    success roll -- preset 2 -> "You kick at empty space."; the
    swallowed head's rn2(3) would have consumed the FIRST preset and
    shifted the stream)."""
    w = _world()
    ev = dokick(w, w.hero.id, 1, 0, SeqRng(0, 2))
    assert not any("feeble" in m for m in _msgs(ev))
    assert not any("legs" in m for m in _msgs(ev))
    assert any("empty space" in m for m in _msgs(ev))


# ------------------------------------------------------------
# 2. monstseesu / monstunseesu's uswallow early-out
#    (mondata.c 1562 / 1576)
# ------------------------------------------------------------


def test_monstseesu_swallowed_is_a_noop():
    """C 1562: a swallowed hero teaches nobody -- the fire-resistance
    sighting does NOT land on the watching monster (the pin's state
    assertion, not just the budget)."""
    w = _seen(_world(monsters=[_mon("orc", pos=(3, 2))]))
    _swallowed_hero(w, "orc_0")
    orc = w.actors["orc_0"]
    monstseesu(w, M_SEEN_FIRE)
    assert not orc.seen_resistance & M_SEEN_FIRE
    monstunseesu(w, M_SEEN_FIRE)
    assert not orc.seen_resistance & M_SEEN_FIRE


def test_monstseesu_normal_hero_still_teaches():
    """The gate's other side: a normal hero's sighting DOES land (the
    mutation tripwire -- neutering the early-out must not blank this).
    """
    w = _seen(_world(monsters=[_mon("orc", pos=(3, 2))]))
    orc = w.actors["orc_0"]
    monstseesu(w, M_SEEN_FIRE)
    assert orc.seen_resistance & M_SEEN_FIRE
    monstunseesu(w, M_SEEN_FIRE)
    assert not orc.seen_resistance & M_SEEN_FIRE


# ------------------------------------------------------------
# 3. pick_lock's uswallow refusal (lock.c 408-412)
# ------------------------------------------------------------


def _lock_tool(w, otyp: int, name: str):
    tool = Item(
        id=w.new_id("obj"),
        otype=ObjectType.TOOL,
        name=name,
        otyp=otyp,
        oclass=0,
        lev=w.lev,
        carrier=w.hero.id,
    )
    w.items[tool.id] = tool
    return tool


def test_pick_lock_swallowed_refusal():
    """C 408-411: "You can't lock or unlock the <mon>." -- the engulfer
    by name; no occupation starts (C's DID_NOTHING)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    _swallowed_hero(w, "purple_worm_0")
    pick = _lock_tool(w, ObjType.LOCK_PICK.value, "a lock pick")
    ev = pick_lock(w, w.hero.id, pick.id, 1, 0, SeqRng())
    assert _msgs(ev) == ["You can't lock or unlock the Purple worm."]
    assert w.occupation is None


def test_pick_lock_swallowed_card_wording():
    """C 409: the CREDIT_CARD arm's "" prefix -- "You can't unlock the
    <mon>." (no "lock or ")."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    _swallowed_hero(w, "purple_worm_0")
    card = _lock_tool(w, ObjType.CREDIT_CARD.value, "a credit card")
    ev = pick_lock(w, w.hero.id, card.id, 1, 0, SeqRng())
    assert _msgs(ev) == ["You can't unlock the Purple worm."]


# ------------------------------------------------------------
# 4. seffect_taming's swallowed-reader arm (read.c 1686-1688)
# ------------------------------------------------------------


def test_seffect_taming_swallowed_single_candidate():
    """C 1686-1688: candidates = results = vis_results = maybe_tame(
    u.ustuck) -- the ONE engulfer is the only candidate; the tail line
    reads it.  The tamedog makes it peaceful -> +1 -> "The
    neighborhood is ... friendlier." (the vis_results read: the
    swallowed hero cannot spot his own engulfer, so the arm reads the
    VIS results -- the port's canspotmon stand-in answers False here).
    """
    w = _seen(_world(monsters=[_mon("purple worm", pos=(2, 2))]))
    _swallowed_hero(w, "purple_worm_0")
    scr = _scroll(w, ScrollType.TAMING)
    ev = seffect_taming(w, w.hero, scr, SeqRng())
    msgs = _msgs(ev)
    assert any("friendlier" in m for m in msgs)
    assert w.actors["purple_worm_0"].mpeaceful


def test_seffect_taming_swallowed_no_result():
    """C 1710-1719 tail with a candidate but no result: "Nothing
    interesting seems to happen." (the cursed scroll's anger path
    returns 0 on a non-peaceful victim)."""
    w = _seen(_world(monsters=[_mon("purple worm", pos=(2, 2))]))
    _swallowed_hero(w, "purple_worm_0")
    scr = _scroll(w, ScrollType.TAMING, cursed=True)
    ev = seffect_taming(w, w.hero, scr, SeqRng())
    assert _msgs(ev) == ["Nothing interesting seems to happen."]


# ------------------------------------------------------------
# 5. the earth-scroll containment chain
#    (read.c 1934-1935 / 2305-2308 / 2398-2403)
# ------------------------------------------------------------


def test_seffect_earth_swallowed_hears_rumbling():
    """C 1934-1935: the swallowed hero HEARS "You hear rumbling." --
    not the ceiling line; the walk still runs and the hero's own hit
    bounces to the engulfer (C 2305-2308, skip_uswallow FALSE) -- the
    hero is NEVER hit; the engulfer (on the hero's own square, out of
    the walk's 3x3 reach) takes the boulder."""
    w = _seen(_world(monsters=[_mon("purple worm", pos=(2, 2), hp=60, max_hp=60)]))
    hero = _swallowed_hero(w, "purple_worm_0")
    hp_before = hero.hp
    # draws: the bounce-head's drop_boulder_on_monster makes the
    # boulder (draw-free class init) and the engulfer's dmgval base
    # die (the BOULDER row's wsdam 20 -> rnd(20) -> preset 10).
    ev = _seffect_earth(w, hero, _scroll(w, ScrollType.EARTH), SeqRng(10))
    msgs = _msgs(ev)
    assert any("rumbling" in m for m in msgs)
    assert not any("rumbles above you" in m for m in msgs)
    assert hero.hp == hp_before  # the bounce spared him
    assert w.actors["purple_worm_0"].hp < 60  # the engulfer took it


def test_drop_boulder_on_player_uswallow_bounces_to_engulfer():
    """C 2305-2308 direct: the swallowed hero's boulder hits the
    engulfer instead (the engulfer takes the dmgval * quan damage; the
    hero's own square gets NO boulder of his own).  The engulfer stands
    on the hero's own square (C's u.ux / u.uy -- the engulfer's square
    IS the hero's), so C's cansee(mtmp->mx, mtmp->my) reads the hero's
    vision of his OWN square (always lit): the "X is hit by a boulder!"
    arm (2362) is the visible one; the You_hear arm (2365-2368) is the
    unseen-square twin.  The boulder LANDS on the shared square (C
    2404-2409 -- the engulfer and the hero share it, so the landing is
    C's own shape too).
    """
    w = _seen(_world(monsters=[_mon("purple worm", pos=(2, 2), hp=60, max_hp=60)]))
    hero = _swallowed_hero(w, "purple_worm_0")
    hp_before = hero.hp
    ev = drop_boulder_on_player(w, hero, False, True, False, SeqRng(10))
    msgs = _msgs(ev)
    assert any("Purple worm is hit by" in m for m in msgs)
    assert w.actors["purple_worm_0"].hp < 60
    assert hero.hp == hp_before
    # the boulder landed on the shared square (C 2404-2409)
    assert any(it.pos == hero.pos for it in w.items.values())


def test_drop_boulder_on_monster_engulfing_u_frees_the_boulder():
    """C 2398-2403: a NON-corporeal engulfer holding the hero (the
    ghost -- C's gate refuses it the normal hit) -- the boulder is
    FREED (C's obfree -> delobj: no boulder lands anywhere) and the
    call falls through to the hero with skip_uswallow=TRUE (the hero
    takes his own boulder; C 2310 makes it fresh).  The mutation
    tripwire: neutering the engulfing_u arm leaves the boulder on the
    floor instead."""
    # the ghost stands on the HERO'S square (C's shared-square shape);
    # the port's monster_at answers the HERO there (the standing lesson),
    # so the pin drives the bounce-head (drop_boulder_on_player) which
    # names the victim explicitly (the Wave-251 victim parameter).
    w = _seen(_world(monsters=[_mon("ghost", pos=(2, 2), hp=30, max_hp=30)]))
    hero = _swallowed_hero(w, "ghost_0")
    ev = drop_boulder_on_player(w, hero, False, True, False, SeqRng(10))
    msgs = _msgs(ev)
    # the ghost is refused the monster hit (noncorporeal); the hero
    # takes the bounce (skip_uswallow TRUE -> the normal arm)
    assert any("You are hit by" in m for m in msgs)
    assert not any("ghost" in m.lower() and "hit by" in m for m in msgs)
    assert hero.hp < 25
    # the freed boulder is gone; the hero's own boulder landed on his
    # square (C 2404-2409 via drop_boulder_on_player)
    from core.objects import O

    boulders = [it for it in w.items.values() if it.otyp == O.BOULDER.value]
    assert len(boulders) == 1
    assert boulders[0].pos == hero.pos


def test_drop_boulder_on_player_skip_uswallow_is_the_normal_arm():
    """C 2305-2308 with skip_uswallow TRUE (the bounce-back caller's
    shape): the boulder lands on the hero's own square and hits him."""
    w = _seen(_world(monsters=[_mon("purple worm", pos=(2, 2), hp=60, max_hp=60)]))
    hero = _swallowed_hero(w, "purple_worm_0")
    ev = drop_boulder_on_player(w, hero, False, True, True, SeqRng(10))
    assert any("You are hit by" in m for m in _msgs(ev))
    assert hero.hp < 25
    assert any(it.pos == hero.pos for it in w.items.values())


# ------------------------------------------------------------
# 6. mattackm's AT_ENGL engulfing_u arm (mhitm.c 525-527)
# ------------------------------------------------------------


def test_mattackm_engulfing_u_no_second_engulf():
    """C 525-527: an engulfer ALREADY holding the hero does NOT attempt
    another engulf -- strike = 0 and NO to-hit draw on the AT_ENGL
    slot.  The trapper's NATTK walk (the test_mhitm engulf shape: two
    AT_ENGL slots) runs with the hero swallowed by the trapper: BOTH
    slots refuse draw-free, so the empty SeqRng is the tripwire -- ANY
    to-hit draw (the mutation: neutering the engulfing_u head) raises
    IndexError at slot 0."""
    from core.mhitm import mattackm
    from core.rules import run_effects

    w = _world(monsters=[_mon("trapper", pos=(3, 2), hp=30, max_hp=30)])
    _swallowed_hero(w, "trapper_0")
    trapper = w.actors["trapper_0"]
    result, ev = run_effects(w, mattackm(w, trapper, w.hero, SeqRng()), SeqRng())
    assert not any("engulf" in m.lower() or "swallow" in m.lower() for m in _msgs(ev))
    assert you(w.hero).uswallow  # still swallowed (the state unchanged)
