"""Wave 250: the swallow system's pins.

The monster-facing half (``core.mhitu.gulpmu`` / ``expels`` /
``gulp_blnd_check`` + ``core.steed.set_ustuck`` / ``unstuck``) is pinned
in ``tests/test_mhitu.py``'s AT_ENGL tests and ``tests/test_mhitm.py``'s
engulf gates; this file pins the HERO-facing half (``core.uhitm.gulpum``
-- the hero swallows a monster) plus the hero-dispatch arms in
``_hitum`` (the AT_ENGL intercept, the shade arm, the failed_grab gate,
the zombie / mummy sickness tail).

C ground truth: ``gulpum`` (uhitm.c 4957-5195), the AT_ENGL dispatch
(5769-5794), ``engulf_target`` (mhitm.c 806-845), ``start_engulf`` /
``end_engulf`` (4930-4955).

Draw budgets are SeqRng tripwires.  **A polymorphed hero's
``exercise()`` call draws NOTHING** (``core.attrib.exercise`` returns
early for a non-Wis attribute of an Upolyd hero), so every pin budget
here is: the to-hit d20 FIRST (the port's threshold model), then
``gulpum``'s entry ``d(damn, damd)`` (C 4962 -- spent BEFORE the
``engulf_target`` gate), then the per-arm draws: the AD_DGST kill path
spends ``corpse_chance``'s ``rn2(tmp)`` ONLY (no exercise die -- see
above); the AD_ELEC / AD_COLD / AD_FIRE arms spend ``rn2(2)``; the
AD_DREN arm spends ``rn2(4)``; the zombie / mummy sickness tail spends
``rn2(5)`` + ``rnd(8)``.

**The purple worm's only AT_ENGL attack is AD_DGST**, so
``_hero_engulf_attack`` (the ``attacktype_fordmg(..., AT_ENGL, AD_ANY)``
walk) always picks it -- the pins that want an AD_PHYS / AD_ACID /
... arm call ``gulpum`` DIRECTLY with a hand-built ``Attack`` (the
``_gulp_direct`` helper), mirroring C's ability to hold any mattk.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world
from dataclasses import replace

from core.events import MessageEvent
from core.monst import (
    AD_DGST,
    AD_PHYS,
    AT_ENGL,
    Attack,
    MONS,
    PM_NAMES,
    S_ZOMBIE,
)
from core.monst_defs import MSize
from core.types import Monster, you
from core.uhitm import uhitm


def _row(kind: str, **repl):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    if repl:
        ptr = replace(ptr, **repl)
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """The test_adarms ``_mon`` shape (``msize=`` swaps a field on the
    row -- the PerMonst is frozen, so the swap rides ``replace``)."""
    msize = kw.pop("msize", None)
    ptr = _row(kind, **({"msize": msize} if msize is not None else {}))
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


def _gulp_direct(w, mon_id: str, atk: Attack, rng):
    """Drive ``uhitm`` against a hand-built attack table: the fixture's
    form row is swapped so ``_hero_engulf_attack`` picks ``atk``
    (the purple worm's real ENGL attack is AD_DGST only, so the AD_
    PHYS / ACID / ... pins need a direct table -- the same query C
    makes through ``attacktype_fordmg``).  The hero is ALSO re-sized to
    the target's (C's engulf_target size gate, mhitm.c 815-817, refuses
    a defender SMALLER than the non-whirly aggressor -- the pins here
    pair an orc-sized hero with an orc-sized target).  Returns the
    event list."""
    hero = w.hero
    mon = w.actors[mon_id]
    hero.mdata = replace(hero.mdata, mattk=(atk,), msize=mon.mdata.msize)
    return uhitm(w, mon_id, rng)


def _engulfer_hero(kind: str, pos=(2, 2), uhunger=0, **kw):
    """A hero polymorphed into ``kind`` (an engulfer form): the row swap
    + the polymorph timer (the ``is_polymorphed`` read) + the hunger
    level (C 4983's gate).  ``stuck=0`` keeps the pit stand-in out of
    the draw stream (the conftest default is 10).  ``msize=`` / ``mattk=``
    swap fields on the form row (the PerMonst is frozen -- ``replace``).
    """
    from conftest import make_hero_poly

    repl = {k: kw.pop(k) for k in ("msize", "mattk") if k in kw}
    ptr = _row(kind, **repl)
    hero = make_hero_poly(hp=25, mnum=ptr.pmidx, stuck=0, **kw)
    hero.mdata = ptr
    you(hero).uhunger = uhunger
    # C's engulf_target size gate (mhitm.c 815-817) reads BOTH rows and
    # refuses a defender SMALLER than the non-whirly aggressor: the
    # hero form is re-sized to the TARGET's (the pins pair an orc-sized
    # hero with an orc-sized target -- the purple worm's MZ_GIGANTIC
    # would refuse every human-sized prey).
    if "msize" not in repl:
        hero.mdata = replace(hero.mdata, msize=_row("orc").msize)
    return hero


# ------------------------------------------------------------
# the hero-dispatch arms (_hitum's AT_ENGL intercept)
# ------------------------------------------------------------


def test_hitum_routes_an_engulfer_hero_to_gulpum():
    """C 5769-5794: a hero whose form carries an AT_ENGL attack routes
    the hit to ``gulpum`` instead of the weapon pipeline.  The purple
    worm form (Attack(AT_ENGL, AD_DGST, 1, 10)) swallows an orc: the
    to-hit d20 hits, ``gulpum`` runs the AD_DGST arm (the orc is
    totally digested -- the forced kill + the corpse_chance ``rn2`` +
    the exercise(A_CON) die), and the hero ends the turn having eaten
    the orc."""
    w = _world(
        monsters=[_mon("orc", pos=(3, 2), hp=20, max_hp=20)],
        hero=_engulfer_hero("purple worm", pos=(2, 2)),
    )
    orc = w.actors["orc_0"]
    # draws: the to-hit d20 (1 -> hits), the entry d(1, 10) (5), the
    # AD_DGST kill path's corpse_chance rn2(3) (0 -> a corpse can drop)
    # + the unconditional grow_up tail's two draws (the Wave-247
    # budget: rnd(victim m_lev + 1) + rn2(max_increase)).  NO exercise
    # die -- a polymorphed hero's exercise(A_DEX / A_CON) draws nothing
    # (attrib.py's is_polymorphed early return).
    # The hero is a GIANT FORM here (MZ_GIGANTIC) swallowing an
    # MZ_HUMAN orc: C's engulf_target size gate (mhitm.c 815-817)
    # allows a SMALLER defender (only a LARGER one is refused).
    ev = uhitm(w, orc.id, SeqRng(1, 5, 0, 0, 0))
    assert not orc.alive
    msgs = _msgs(ev)
    # C 5077: the "You totally digest" line (the AD_DGST arm's tail)
    assert any("totally digest" in m for m in msgs)


def test_hitum_engulf_dgst_kill_path():
    """The AD_DGST kill arm through the dispatch (C 5035-5106): a
    digesting (HUNGRY) hero-sized engulfer form totally digests an
    equal-sized orc -- the forced kill, the nutrition gain, the
    "totally digest" + "digest" lines.  Returns M_ATTK_DEF_DIED."""
    w = _world(
        monsters=[_mon("orc", pos=(3, 2), hp=20, max_hp=20, msize=MSize.HUMAN)],
        hero=_engulfer_hero(
            "orc", pos=(2, 2), uhunger=0, mattk=(Attack(AT_ENGL, AD_DGST, 1, 10),)
        ),
    )
    orc = w.actors["orc_0"]
    hero = w.hero
    before = you(hero).uhunger
    # draws: the to-hit d20 (1), the entry d(1, 10) (5 -- the forced
    # kill ignores it), the corpse_chance rn2(3) (0 -> a corpse can
    # drop -> the nutrition).  NO newuhs draw (uhunger 0 -> FAINTING,
    # but uhs <= WEAK short-circuits the faint roll -- the faint fires
    # draw-free); NO grow_up draws (the hero-kill path is not
    # _mdamagem's); NO exercise draw (a poly'd hero).
    ev = uhitm(w, orc.id, SeqRng(1, 5, 0))
    assert not orc.alive
    # C 5073: the nutrition delta is (cnutrit + 1) // 2 -- the orc's
    # cnutrit is 150 (monst_defs PM_ORC) -> +75
    assert you(hero).uhunger == before + 75
    msgs = _msgs(ev)
    assert any("totally digest" in m for m in msgs)
    assert any("You digest" in m for m in msgs)


def test_hitum_engulf_miss_runs_missum():
    """C 5791-5793: a MISS on the engulfer hero's to-hit runs missum
    (the "You miss" line) -- gulpum is never reached (the empty tail is
    the tripwire)."""
    w = _world(
        monsters=[_mon("orc", pos=(3, 2), hp=20, max_hp=20)],
        hero=_engulfer_hero("purple worm", pos=(2, 2)),
    )
    orc = w.actors["orc_0"]
    # threshold 20 - 10 (the orc's AC) = 10; the preset 15 misses
    ev = uhitm(w, orc.id, SeqRng(15))
    assert orc.hp == 20
    assert any("miss" in m.lower() for m in _msgs(ev))


def test_hitum_engulf_shade_is_harmless():
    """C 5776-5778: the shade arm -- a hero engulfer trying to swallow
    a SHADE speaks "Your attempt to surround <mon> is harmless." and
    gulpum never runs (the empty tail is the tripwire)."""
    w = _world(
        monsters=[_mon("shade", pos=(3, 2), hp=20, max_hp=20)],
        hero=_engulfer_hero("purple worm", pos=(2, 2)),
    )
    shade = w.actors["shade_0"]
    # the to-hit d20 (1 -> hits) ONLY -- no exercise die (a poly'd
    # hero's exercise(A_DEX) is draw-free); the shade arm speaks
    # (uhitm's break arm) and gulpum never runs (empty tail tripwire)
    ev = uhitm(w, shade.id, SeqRng(1))
    assert shade.hp == 20  # untouched
    assert any("harmless" in m for m in _msgs(ev))


def test_hitum_engulf_failed_grab_is_refused():
    """C 5779-5780: the failed_grab gate -- an unsolid target (the
    ghost) refuses the engulf; the miss line already given, gulpum
    never runs (the empty tail is the tripwire)."""
    w = _world(
        monsters=[_mon("ghost", pos=(3, 2), hp=20, max_hp=20)],
        hero=_engulfer_hero("purple worm", pos=(2, 2)),
    )
    ghost = w.actors["ghost_0"]
    # the to-hit d20 (1 -> hits) only; failed_grab refuses (no draws)
    ev = uhitm(w, ghost.id, SeqRng(1))
    assert ghost.hp == 20  # untouched
    assert not any("digest" in m for m in _msgs(ev))


# ------------------------------------------------------------
# gulpum's arms (the hero swallows a monster)
# ------------------------------------------------------------


def test_gulpum_ad_phys_pummeled_and_damages():
    """C 5107-5119 + 5181-5194: the AD_PHYS arm on a non-fog-cloud
    target -- the "pummeled with your debris" line (a non-enfolds form),
    the d(1, 10) damage lands, the target survives, and the expel line
    closes the attack (C 5187: "You expel <mon>!").  A plain (non-
    digesting) engulfer hero: the expel verb is "expel".  The target is
    an orc-sized form (``replace``'s msize -- C's engulf_target size
    gate, mhitm.c 815-817, refuses a defender SMALLER than the
    non-whirly aggressor; the purple worm is MZ_GIGANTIC)."""
    w = _world(
        monsters=[_mon("orc", pos=(3, 2), hp=30, max_hp=30, msize=MSize.HUMAN)],
        hero=_engulfer_hero("orc", pos=(2, 2), uhunger=0),
    )
    orc = w.actors["orc_0"]
    # the hand-built AD_PHYS table rides the hero's form row (the orc
    # form's real attack is AT_WEAP); draws: the to-hit d20 (1 -> hits,
    # threshold 20 - 10 = 10), the entry d(1, 10) (5) -- the orc
    # survives (30 - 5 = 25) and the expel line runs (no exercise draws
    # for a poly'd hero)
    ev = _gulp_direct(w, orc.id, Attack(AT_ENGL, AD_PHYS, 1, 10), SeqRng(1, 5))
    assert orc.hp == 25
    msgs = _msgs(ev)
    assert any("pummeled with your debris" in m for m in msgs)
    assert any("expel" in m for m in msgs)


def test_gulpum_ad_phys_kills_and_returns_def_died():
    """C 5182-5185: a lethal AD_PHYS gulp kills the target and returns
    M_ATTK_DEF_DIED (the zombie / mummy sickness tail at 5783-5789 does
    NOT fire for a non-undead target)."""
    w = _world(
        monsters=[_mon("orc", pos=(3, 2), hp=3, max_hp=3, msize=MSize.HUMAN)],
        hero=_engulfer_hero("orc", pos=(2, 2), uhunger=0),
    )
    orc = w.actors["orc_0"]
    # the to-hit d20 (1 -> hits), the entry d(1, 10) (9 -> lethal)
    ev = _gulp_direct(w, orc.id, Attack(AT_ENGL, AD_PHYS, 1, 10), SeqRng(1, 9))
    assert not orc.alive
    msgs = _msgs(ev)
    assert any("pummeled with your debris" in m for m in msgs)
    assert not any("expel" in m for m in msgs)  # dead -> no expel line


def test_gulpum_ad_dgst_kill_path():
    """C 5035-5106: the AD_DGST arm -- a digesting (HUNGRY, so the head
    runs) hero totally digests a non-rider target: the forced kill, the
    nutrition gain, the "You totally digest" + "You digest" lines, the
    nomul delay (the multi_reason / nomovemsg writes) and the
    exercise(A_CON) tail.  Returns M_ATTK_DEF_DIED."""
    w = _world(
        monsters=[_mon("orc", pos=(3, 2), hp=20, max_hp=20)],
        hero=_engulfer_hero("purple worm", pos=(2, 2), uhunger=0),
    )
    orc = w.actors["orc_0"]
    hero = w.hero
    before = you(hero).uhunger
    # the to-hit d20 (1), the entry d(1, 10) (5), the corpse_chance
    # rn2(3) (0 -> a corpse can drop -> the nutrition gain).  No
    # exercise draws -- a poly'd hero's exercise(A_CON) is draw-free.
    ev = uhitm(w, orc.id, SeqRng(1, 5, 0))
    assert not orc.alive
    # C 5073: the nutrition delta is (cnutrit + 1) // 2 -- the orc's
    # cnutrit is 150 (monst_defs PM_ORC) -> +75
    assert you(hero).uhunger == before + 75
    msgs = _msgs(ev)
    assert any("totally digest" in m for m in msgs)
    assert any("You digest" in m for m in msgs)


def test_gulpum_engulf_target_gate_refuses_a_huge_target():
    """C 4980-4981 + mhitm.c 815-817: the engulf_target size gate -- a
    target >= MZ_HUGE cannot be swallowed; gulpum returns M_ATTK_MISS
    with NO line and NO further draw (the entry d(damn, damd) is spent
    at C 4962 BEFORE the gate, then the gate refuses silently)."""
    w = _world(
        monsters=[_mon("lurker above", pos=(3, 2), hp=30, max_hp=30)],
        hero=_engulfer_hero("purple worm", pos=(2, 2), uhunger=1600),
    )
    lurker = w.actors["lurker_above_0"]
    # the to-hit d20 (1 -> hits), the entry d(1, 10) (5) -- then the
    # size gate refuses (MZ_HUGE); no gulp line, no damage
    ev = uhitm(w, lurker.id, SeqRng(1, 5))
    assert lurker.hp == 30  # untouched
    msgs = _msgs(ev)
    assert not any("engulf" in m or "swallow" in m for m in msgs)


def test_gulpum_petrify_arm_stones_the_hero():
    """C 5019-5031: the fatal_gulp petrify arm -- a touch-petrifies
    target (the cockatrice) swallows the hero into stone: the "You
    engulf <mon>." line then the hero's petrification (the port's
    ``do_stone_u``).  The hero is NOT killed (the stone is the
    status); the attack returns (the AGR_DIED / MISS pair)."""
    w = _world(
        monsters=[_mon("cockatrice", pos=(3, 2), hp=20, max_hp=20)],
        hero=_engulfer_hero("purple worm", pos=(2, 2), uhunger=1400),
    )
    hero = w.hero
    # the to-hit d20 (1 -> hits, threshold 20 - 6 = 14), the entry
    # d(1, 10) (5 -- spent BEFORE the gate, C 4962); the petrify arm
    # runs (no further draws -- do_stone_u's poly_when_stoned gate is
    # false for this form).  uhunger=1400 (< 1500, so the C 4983 head
    # gate RUNS for the digesting hero) + the worm's digests() -> the
    # C 5025 "englut" wording, not "engulf".
    ev = uhitm(w, w.actors["cockatrice_0"].id, SeqRng(1, 5))
    msgs = _msgs(ev)
    assert any("You englut" in m for m in msgs)
    # the hero is stoned (the StatusEvent("stone") carrier)
    from core.hacklib import is_stoned

    assert is_stoned(hero)


def test_gulpum_zombie_sickness_tail():
    """C 5783-5789: the zombie / mummy sickness tail -- a DEF_DIED gulp
    of an undead (the zombie carrier form; the port has no zombie
    mlet, so the fixture's row is swapped) spends ``rn2(5)`` +
    ``rnd(8)`` and the hero takes the self-burn.  The budget: the
    to-hit d20 (1), the entry d(1, 10) (5 -> lethal on the 20-hp
    zombie), the corpse_chance rn2(3) (1 -> no corpse -> tmp = 0, the
    "totally digest" line only), then the tail's rn2(5) (0 -> fires) +
    rnd(8) (4 -> the hero loses 4 hp)."""
    w = _world(
        monsters=[_mon("orc", pos=(3, 2), hp=20, max_hp=20, msize=MSize.HUMAN)],
        hero=_engulfer_hero("orc", pos=(2, 2)),
    )
    orc = w.actors["orc_0"]
    hero = w.hero
    orc.mdata = replace(orc.mdata, mlet=S_ZOMBIE)
    orc.mnum = orc.mdata.pmidx
    hp_before = hero.hp
    # the hero's form row must CARRY the hand-built DGST attack (the
    # _gulp_direct swap sets mattk + msize; the zombie's mlet swap is
    # on the orc)
    hero.mdata = replace(hero.mdata, mattk=(Attack(AT_ENGL, AD_DGST, 1, 10),))
    # the budget: the to-hit d20 (1), the entry d(1, 10) (5), the
    # corpse_chance rn2(3) (1 -> NO corpse -> tmp = 0, the "totally
    # digest" line only; no newuhs draw -- uhs <= WEAK short-circuits,
    # no grow_up draws -- the hero-kill path), then the tail's rn2(5)
    # (2 -> NON-ZERO fires, C's truthiness) + rnd(8) (the SeqRng
    # returns the preset VERBATIM, so the preset IS the damage: 4 ->
    # the hero loses 4 hp).
    ev = _gulp_direct(w, orc.id, Attack(AT_ENGL, AD_DGST, 1, 10), SeqRng(1, 5, 1, 2, 4))
    assert not orc.alive
    msgs = _msgs(ev)
    assert any("totally digest" in m for m in msgs)
    assert hero.hp == hp_before - 4  # C 5788: mdamageu(mon, rnd(8))
