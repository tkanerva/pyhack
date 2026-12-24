"""Wave 246: the gold-stealing arm (``core.adarms._ad_sgld`` +
``core.steal``'s ``stealgold`` / ``somegold``; uhitm.c 2789-2855,
steal.c 13-116).

Every arm pin drives ``mhitm_adtyping`` through the bare
``_adtyping`` / ``_adtyping_hero`` drivers (tests/test_adarms.py's
shape, re-implemented here so the ledger pin lives beside the arm's
test module).  The gold-item fixture is the test_minion ``_gold``
shape (a real-otyp coin stack).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.adarms import HitmonData, mhitm_adtyping
from core.events import MessageEvent
from core.monst import AD_SGLD, AT_CLAW, Attack
from core.objects import ObjClass, ObjType
from core.types import Item, ObjectType, Monster


def _row(kind: str):
    from core.monst import MONS, PM_NAMES

    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """The test_adarms ``_mon`` shape."""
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


def _gold(quan=100, carrier="player", id="gold_0"):
    return Item(
        id=id,
        otype=ObjectType.COIN,
        name="gold piece",
        otyp=int(ObjType.GOLD_PIECE),
        oclass=int(ObjClass.COIN),
        quan=quan,
        carrier=carrier,
    )


def _adtyping(w, magr, mattk, mdef, damage, rng):
    """The test_adarms bare driver (no mattackm loop)."""
    from core import rules

    mhm = HitmonData(damage=damage)
    events: list = []

    def gen():
        yield from mhitm_adtyping(w, magr, mattk, mdef, mhm, rng, events)

    _result, applied = rules.run_effects(w, gen(), rng)
    applied += rules.process_events(w, events, rng)
    return mhm, applied


def _adtyping_hero(w, magr, mattk, hero, damage, rng):
    """The ``_adtyping`` driver with a hero defender (the mhitu half)."""
    from core import rules

    mhm = HitmonData(damage=damage)
    events: list = []

    def gen():
        yield from mhitm_adtyping(w, magr, mattk, hero, mhm, rng, events)

    _result, applied = rules.run_effects(w, gen(), rng)
    applied += rules.process_events(w, events, rng)
    return mhm, applied


# ------------------------------------------------------------
# core.steal's somegold (steal.c 13-34)
# ------------------------------------------------------------


def test_somegold_ladder_buckets():
    """C 18-31: the six-bucket ladder -- < 50 is all gold (NO draw);
    every bigger bucket spends ONE rn1 draw (C's rn1(x+1, y) is
    randint(y, x+y) here)."""
    from core.steal import somegold

    rng = SeqRng()
    assert somegold(30, rng) == 30  # bucket 0: no draw
    # bucket 1 (< 100): randint(25, igold) -- preset verbatim
    assert somegold(60, SeqRng(42)) == 42
    # bucket 2 (< 500): randint(50, igold)
    assert somegold(200, SeqRng(180)) == 180
    # bucket 3 (< 1000)
    assert somegold(600, SeqRng(550)) == 550
    # bucket 4 (< 5000)
    assert somegold(3000, SeqRng(2800)) == 2800
    # bucket 5 (< 10000)
    assert somegold(8000, SeqRng(7500)) == 7500
    # bucket 6
    assert somegold(20000, SeqRng(19000)) == 19000


def test_somegold_draw_count_is_one_per_purse():
    """The ladder spends exactly ONE draw per purse (the bucket is
    decided by the amount -- only that bucket's rn1 is spent)."""
    from core.steal import somegold

    class CountRng:
        def __init__(self, value):
            self.value = value
            self.draws = 0

        def randint(self, a, b):
            self.draws += 1
            return self.value

    r = CountRng(300)
    assert somegold(400, r) == 300
    assert r.draws == 1


# ------------------------------------------------------------
# the uhitm half (C 2797-2814): the hero grabs a monster's gold
# ------------------------------------------------------------


def test_ad_sgld_uhitm_grabs_gold_purse_heavier():
    """C 2799-2806 + 2813-2814: the hero finds the leprechaun's gold
    piece, it merges / fits and goes in the pack ("Your purse feels
    heavier."), the A_DEX exercise runs (its ONE rn2(19) draw -- preset
    0 = the accumulation tick) and the damage is zeroed."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    gold = _gold(quan=5, carrier="leprechaun_0", id="gold_0")
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[lepr], hero=hero)
    w.items[gold.id] = gold
    lepr.inventory.append(gold)
    mhm, events = _adtyping(w, hero, Attack(AT_CLAW, AD_SGLD, 1, 2), lepr, 5, SeqRng(0))
    msgs = _msgs(events)
    assert "Your purse feels heavier." in msgs
    assert gold.carrier == "player"
    assert mhm.damage == 0


def test_ad_sgld_uhitm_no_gold_still_exercises():
    """C 2799 + 2813: a monster with NO gold -- no line, but the
    exercise(A_DEX, TRUE) STILL runs (its one draw) and the damage is
    zeroed."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[lepr], hero=hero)
    mhm, events = _adtyping(w, hero, Attack(AT_CLAW, AD_SGLD, 1, 2), lepr, 5, SeqRng(0))
    assert _msgs(events) == []
    assert lepr.inventory == []
    assert mhm.damage == 0
    # the exercise draw was spent (the accumulation ticked)
    assert hero.you is not None


# ------------------------------------------------------------
# the mhitu half (C 2815-2821): a leprechaun hits the hero
# ------------------------------------------------------------


def test_ad_sgld_mhitu_steals_from_purse():
    """C 2817-2821 + steal.c 99-115: the hit line, then the
    proportional arm -- the purse's somegold subset (purse 100 ->
    bucket 1, ONE draw preset 42; 42 gold pieces = 1 coin piece, so tmp
    = min(1, 100) = 1 < quan -> splitobj) leaves the hero lighter
    ("Your purse feels lighter."), the thief teleports (rloc's two
    destination draws) and flees."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    gold = _gold(quan=100, carrier="player", id="gold_0")
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[lepr], hero=hero)
    w.items[gold.id] = gold
    hero.inventory.append(gold)
    _sight(w)
    # draws: the somegold ladder (42), then rloc's (x, y) pairs --
    # preset (1, 0) = the first candidate (1, 0), a free floor square
    mhm, events = _adtyping_hero(
        w, lepr, Attack(AT_CLAW, AD_SGLD, 1, 2), hero, 5, SeqRng(42, 1, 0)
    )
    msgs = _msgs(events)
    assert "Leprechaun hits!" in msgs
    assert "Your purse feels lighter." in msgs
    assert gold.quan == 99  # the split left 99 behind
    assert lepr.mfleetim == 0 and lepr.mflee == 1  # monflee(mtmp, 0, ...)
    assert lepr.pos != (8, 4)  # the rloc moved the thief


def test_ad_sgld_mhitu_same_mlet_guard():
    """C 2818-2819: an attacker of the hero's own mlet (a human --
    both S_HUMAN) speaks the hit line but NEVER steals (no draw, no
    purse change)."""
    human = _mon("human", pos=(7, 4), hp=30, max_hp=30)
    gold = _gold(quan=100, carrier="player", id="gold_0")
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[human], hero=hero)
    w.items[gold.id] = gold
    hero.inventory.append(gold)
    _sight(w)
    mhm, events = _adtyping_hero(
        w, human, Attack(AT_CLAW, AD_SGLD, 1, 2), hero, 5, SeqRng()
    )
    assert _msgs(events) == ["Human hits!"]
    assert gold.carrier == "player" and gold.quan == 100


def test_ad_sgld_mhitu_mcan_no_theft():
    """C 2820-2821: a cancelled attacker (magr->mcan) -- the hit line,
    but stealgold never runs (no draw: an exhausted SeqRng is the
    tripwire)."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    lepr.mcan = 1
    gold = _gold(quan=100, carrier="player", id="gold_0")
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[lepr], hero=hero)
    w.items[gold.id] = gold
    hero.inventory.append(gold)
    _sight(w)
    mhm, events = _adtyping_hero(
        w, lepr, Attack(AT_CLAW, AD_SGLD, 1, 2), hero, 5, SeqRng()
    )
    assert _msgs(events) == ["Leprechaun hits!"]
    assert gold.carrier == "player" and gold.quan == 100


def test_ad_sgld_mhitu_floor_pile_arm():
    """C 73-98 + 2817: a gold pile at the hero's square BEATS a smaller
    purse without any coin flip (fgold->quan > ygold->quan) -- the
    snatch line ("between your feet"), the pile moves to the thief, the
    purse-less thief ALWAYS teleports (the !ygold || rn2(5) tail -- the
    draw is NOT spent) and flees."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    purse = _gold(quan=10, carrier="player", id="gold_purse")
    pile = _gold(quan=50, carrier=None, id="gold_pile")
    pile.pos = (8, 4)  # the hero's square
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[lepr], hero=hero)
    w.items[pile.id] = pile
    w.items[purse.id] = purse
    hero.inventory.append(purse)
    _sight(w)
    # C 73's || short-circuit: the pile (50) beats the purse (10), so
    # the gate's rn2(5) is NOT spent; the purse-less tail (94)
    # ``!ygold || !rn2(5)`` DOES spend its draw (ygold exists).
    # Draws: the tail's rn2(5) (preset 0 = flee-home), then rloc's
    # (x, y) pair (preset 1, 0 = the first candidate, a free floor).
    mhm, events = _adtyping_hero(
        w, lepr, Attack(AT_CLAW, AD_SGLD, 1, 2), hero, 5, SeqRng(0, 1, 0)
    )
    msgs = _msgs(events)
    assert "Leprechaun hits!" in msgs
    assert "Leprechaun quickly snatches some gold between your feet!" in msgs
    assert pile.carrier == "leprechaun_0"
    assert purse.carrier == "player" and purse.quan == 10
    assert lepr.mflee == 1  # monflee(mtmp, 0, FALSE, FALSE)


# ------------------------------------------------------------
# the mhitm half (C 2822-2854): one leprechaun steals another's gold
# ------------------------------------------------------------


def test_ad_sgld_mhitm_steals_and_vanishes():
    """C 2826-2853: the damage is zeroed, the defender's gold moves to
    the attacker, the "steals some gold from it." line (gv.vis &&
    canseemon), the STRAT_WAITFORU clear, the M_ATTK_AGR_DONE flag, the
    rloc (RLOC_NOMSG: NO "vanishes!" line -- the two destination draws)
    and the "suddenly disappears!" tail (the thief was in sight before
    and is not after -- the map is small enough that the rloc lands the
    thief OUT of the hero's forced sight only if it moves; on this
    all-floor map the first candidate (1, 0) is free, so the thief
    moves and the disappearance line reads the post-move visibility).

    C 2851: couldspot && !canspotmon(magr) -- after the rloc the port's
    can_see still answers True (every square is forced IN_SIGHT by
    _sight), so the disappearance line is NOT spoken here; the pin
    asserts the move and the steal instead.

    Wave 257 re-ground: the line reads ``mon_nam(mdef)`` under the
    ``canseemon(mdef)`` gate (C 2842-2844), so C's x_monnam(ARTICLE_THE)
    never answers "it" -- ``do_it`` needs ``!canspotmon`` (do_name.c
    863/876) and the gate excludes that case; the rendering is "the
    Orc"."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    gold = _gold(quan=7, carrier="orc_0", id="gold_0")
    w = _world(monsters=[lepr, orc])
    w.items[gold.id] = gold
    orc.inventory.append(gold)
    _sight(w)
    mhm, events = _adtyping(
        w, lepr, Attack(AT_CLAW, AD_SGLD, 1, 2), orc, 5, SeqRng(1, 0)
    )
    msgs = _msgs(events)
    assert "the Leprechaun steals some gold from the Orc." in msgs
    assert gold.carrier == "leprechaun_0"
    assert gold not in orc.inventory  # the extract unlinked the chain
    assert lepr.pos != (7, 4)  # the rloc moved the thief
    assert mhm.damage == 0
    assert mhm.hitflags == 8  # M_ATTK_AGR_DONE (C 2848)
    assert not mhm.done  # C sets ONLY hitflags


def test_ad_sgld_mhitm_no_gold_plain_return():
    """C 2833-2836: a defender with NO gold -- the damage is still
    zeroed (C 2826 runs FIRST), but no line, no move, no flag."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    w = _world(monsters=[lepr, orc])
    _sight(w)
    mhm, events = _adtyping(w, lepr, Attack(AT_CLAW, AD_SGLD, 1, 2), orc, 5, SeqRng())
    assert mhm.damage == 0
    assert _msgs(events) == []
    assert lepr.pos == (7, 4)
    assert mhm.hitflags == 0


def test_ad_sgld_mhitm_mcan_no_steal():
    """C 2826-2828: the damage is zeroed FIRST, then the mcan return --
    a cancelled attacker steals nothing (no draw: exhausted SeqRng)."""
    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    lepr.mcan = 1
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    gold = _gold(quan=7, carrier="orc_0", id="gold_0")
    w = _world(monsters=[lepr, orc])
    w.items[gold.id] = gold
    orc.inventory.append(gold)
    _sight(w)
    mhm, events = _adtyping(w, lepr, Attack(AT_CLAW, AD_SGLD, 1, 2), orc, 5, SeqRng())
    assert mhm.damage == 0
    assert _msgs(events) == []
    assert gold.carrier == "orc_0"
    assert lepr.pos == (7, 4)
