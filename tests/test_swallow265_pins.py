"""Wave 265: the monster-facing swallow pins (REVIEW.md findings 1-9).

``tests/test_swallow_pins.py``'s docstring claimed the monster-facing
half was pinned in ``test_mhitu.py`` / ``test_mhitm.py``; it was not
(finding 9).  This file pins ``core.mhitu.gulpmu`` (the swallow-you arm,
the per-attack arms and the regurgitate tail), ``expels``,
``gulp_blnd_check`` and the ``mattacku`` AT_ENGL gate, plus the two
``core.uhitm.gulpum`` fixes (the rider digest arm, finding 6, and the
fog-cloud subject, finding 5).

C ground truth: ``gulpmu`` (mhitu.c 1288-1587), the AT_ENGL dispatch
(mhitu.c 844-871 -- the swallow gate is ``u.uswallow ||
(!mtmp->mspec_used && tmp > rnd(20+i))``), ``expels`` (mhitu.c 263-306),
``gulpum``'s rider arm (uhitm.c 5037-5045).

Draw budgets are SeqRng tripwires: ``gulpmu`` spends its entry
``d(damn, damd)`` FIRST (C 1292, before every gate); a HUMAN hero's
``exercise`` spends ONE die (a poly'd hero's draws nothing --
attrib.py:786); the AD_DREN / element arms spend ``rn2(4)`` /
``rn2(2)``; the ``expels`` -> ``unstuck`` tail spends ``rnd(2)`` when
the rng is live (steed.py:1179) and ``mnexto`` -> ``enexto`` spends
``rn2(len(good))``.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world
from dataclasses import replace

from core.events import DamageEvent, DeathEvent, MessageEvent
from core.mhitu import (
    M_ATTK_HIT,
    M_ATTK_MISS,
    expels,
    gulp_blnd_check,
    gulpmu,
    mattacku,
)
from core.monst import (
    AT_NONE,
    AD_BLND,
    AD_DGST,
    AD_DREN,
    AD_ELEC,
    AD_PHYS,
    AT_ENGL,
    MONS,
    PM_NAMES,
    Attack,
)
from core.monst_defs import M1, MSize
from core.rules import run_effects
from core.types import Monster, you

# ------------------------------------------------------------
# fixtures (the test_swallow_pins shapes)
# ------------------------------------------------------------


def _row(kind: str, **repl):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    if repl:
        ptr = replace(ptr, **repl)
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    msize = kw.pop("msize", None)
    repl = {"msize": msize} if msize is not None else {}
    for key in ("mattk", "mflags1", "mresists"):
        if key in kw:
            repl[key] = kw.pop(key)
    ptr = _row(kind, **repl)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    if "max_hp" not in kw:
        kw["max_hp"] = kw["hp"]
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    row = kw.pop("mdata", None) or ptr
    return make_monster(kind=kind, pos=pos, name=name, mdata=row, mnum=row.pmidx, **kw)


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _engl_row(row, atk):
    """The C shape: the swallower's row carries the engulfer attack in
    slot 0, padded to NATTK with AT_NONE slots (getmattk indexes the
    table per attack slot; C's monsters always carry NATTK entries)."""
    from core.monst import NATTK

    slots = [atk] + [Attack(AT_NONE, 0, 0, 0)] * (NATTK - 1)
    return replace(row, mattk=tuple(slots))


def _run_gulpmu(w, mon_id: str, mattk, rng):
    """Drive ``gulpmu`` through the driver; return (result, events).
    ``mattk`` is the ATTACK the swallower's row must carry (the port's
    generator receives the mattk itself -- C's gulpmu reads it through
    ``mattk->aatyp``; the fixture's ``_mon(mattk=...)`` swaps it onto
    the row so the two agree, the C shape)."""
    mon = w.actors[mon_id]
    if mattk is not None and mon.mdata is not None:
        mon.mdata = _engl_row(mon.mdata, mattk)
    return run_effects(w, gulpmu(w, mon, w.hero, mattk, rng), rng)


# the purple worm: MZ_GIGANTIC, res/conv 0,0 (does NOT resist stone),
# its real AT_ENGL row is AD_DGST 1,10 -- the engulfer of choice
WORM_ATK = Attack(AT_ENGL, AD_DGST, 1, 10)


# ------------------------------------------------------------
# finding 1: the damage double-apply is gone
# ------------------------------------------------------------


def test_gulpmu_swallow_you_arm_damage_applied_once():
    """C 1292-1403 + 1559-1561: the swallow-you arm -- the entry
    d(1,10) (5), the AD_DGST exercise die (1), the uswldtim rnd(lev+5)
    (4), then the forced mdamageu: the hero takes EXACTLY 5 (the
    pre-fix double-apply made it 10)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    hp_before = hero.hp
    _res, ev = _run_gulpmu(w, "purple_worm_0", WORM_ATK, SeqRng(5, 1, 4))
    msgs = _msgs(ev)
    assert any("swallows you whole" in m for m in msgs)  # C 1327 ladder
    assert any("digests you" in m for m in msgs)
    assert hero.hp == hp_before - 5  # ONE application, not two
    assert you(hero).uswallow
    assert you(hero).ustuck == "purple_worm_0"
    assert not any(isinstance(e, DamageEvent) and e.amount == 10 for e in ev)


def test_gulpmu_ad_phys_arm_damage_applied_once():
    """Same single-application proof on the non-DMDST uswldtim path:
    the entry d(1,10) (6), the rnd(lev+5) (4 -> tim 2+), the exercise
    die (2), the hero loses exactly 6."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    hp_before = hero.hp
    atk = Attack(AT_ENGL, AD_PHYS, 1, 10)
    # the AD_PHYS arm's exercise die is draw-free for a poly'd hero --
    # this hero is HUMAN, so it spends one: entry (6), exercise (2),
    # then the rnd(lev+5) (4 -> tim 2+)
    _res, ev = _run_gulpmu(w, "purple_worm_0", atk, SeqRng(6, 2, 4))
    assert hero.hp == hp_before - 6
    assert any("pummeled with debris" in m for m in _msgs(ev))


# ------------------------------------------------------------
# finding 2: touch_petrifies reads the HERO's form, the stone
# resistance the swallower's
# ------------------------------------------------------------


def test_gulpmu_petrify_tail_reads_the_hero_form():
    """C 1567: ``touch_petrifies(gy.youmonst.data) && !resists_ston(
    mtmp)`` -- a cockatrice-FORM hero swallowed by a purple worm gets
    the hurried regurgitation.  The budget: the entry d(1,10) (5), the
    AD_DGST exercise die (1), the rnd(lev+5) (4 -> tim 2+, so the arm
    is not the digest tail), then the petrify tail's expels ->
    unstuck rnd(2) (1) + mnexto enexto rn2 (0)."""
    # the hero's form carries the engulfer attack the generator's head
    # gate reads (C: gulpmu(mtmp, mattk) -- the mattk is the CALLER's;
    # the hero's row only needs the touch_petrifies pmidx read)
    cock_form = _row("cockatrice", msize=MSize.MEDIUM)
    hero = make_hero(pos=(2, 2), mnum=cock_form.pmidx, mdata=cock_form)
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))], hero=hero)
    # the budget: the entry d(1,10) (5), the AD_DGST exercise die (1),
    # the rnd(lev+5) (4 -> tim 2+), then the petrify tail's expels ->
    # unstuck rnd(2) (1) + mnexto enexto rn2 (0)
    _res, ev = _run_gulpmu(w, "purple_worm_0", WORM_ATK, SeqRng(5, 1, 4, 1, 0))
    msgs = _msgs(ev)
    # C 1568-1571: the verb ladder reads the SWALLOWER's row -- the
    # purple worm digests, so the word is "regurgitates"
    assert any("very hurriedly regurgitates you" in m for m in msgs), msgs
    assert not you(w.hero).uswallow  # the hero was expelled


def test_gulpmu_stone_resistant_swallower_blocks_the_petrify_tail():
    """C 1567's second half: the swallower resists stone -- even a
    petrifying hero form gets NO hurried line (the C 1573 arm decides
    instead).  The budget: entry (5), exercise (1), rnd(20) (4 -> tim
    3+, no expel)."""
    from core.monst_defs import MR

    cock_form = replace(_row("cockatrice", msize=MSize.MEDIUM), mattk=(WORM_ATK,))
    hero = make_hero(pos=(2, 2), mnum=cock_form.pmidx, mdata=cock_form)
    worm_row = replace(
        _row("purple worm"), mresists=_row("purple worm").mresists | MR.STONE
    )
    w = _world(monsters=[_mon("purple worm", pos=(2, 2), mdata=worm_row)], hero=hero)
    _res, ev = _run_gulpmu(w, "purple_worm_0", WORM_ATK, SeqRng(5, 4, 1))
    assert not any("hurriedly" in m for m in _msgs(ev))
    assert you(w.hero).uswallow


# ------------------------------------------------------------
# finding 3: the mattacku AT_ENGL gate (C 844-871)
# ------------------------------------------------------------


def test_mattacku_at_engl_gate_fails_to_a_miss():
    """C 848-854: the swallow runs only when the roll beats
    ``rnd(20+i)`` -- a failing roll (tmp 16, roll 16 -> near miss)
    yields missmu and NO swallow (the empty tail: gulpmu would need
    its entry draw)."""
    # mattacku's hit differential reads the ROW's mlevel (the purple
    # worm's is 15 -> tmp = 30, which no rnd(20) can beat), so the pin
    # swaps the row's mlevel to 0: tmp = ac_value(5) + 10 + 0 = 15; the
    # gate draw rnd(20+i) = 15 -> tmp NOT > roll (C 848: ``tmp > j``) ->
    # missmu (the NEAR-miss line: tmp == j, C 854), and the AT_ENGL arm
    # never reaches the generic hitmu die (the empty tail is the
    # tripwire: gulpmu would need its entry draw)
    worm = _mon(
        "purple worm",
        pos=(3, 2),
        hp=30,
        max_hp=30,
        ac=0,
        mattk=(WORM_ATK,),
    )
    worm.mdata = replace(worm.mdata, mlevel=0)
    worm.mdata = _engl_row(worm.mdata, WORM_ATK)
    w = _world(monsters=[worm], hero=make_hero(pos=(2, 2), ac=5))
    ev = run_effects(w, mattacku(w, worm.id, SeqRng(15)), SeqRng())[1]
    assert not you(w.hero).uswallow
    assert any("just misses you" in m for m in _msgs(ev))


def test_mattacku_at_engl_gate_passes_and_swallows():
    """C 848-852: the roll beats tmp (16) -- gulpmu runs: the gate
    rnd(20) (1), the entry d(1,10) (5), the exercise die (1), the
    rnd(lev+5) (4); the forced mdamageu lands ONCE."""
    worm = _mon(
        "purple worm",
        pos=(3, 2),
        hp=30,
        max_hp=30,
        ac=0,
        mattk=(WORM_ATK,),
    )
    worm.mdata = _engl_row(worm.mdata, WORM_ATK)
    w = _world(monsters=[worm], hero=make_hero(pos=(2, 2), ac=5))
    hero = w.hero
    hp_before = hero.hp
    # tmp = ac_value(5) + 10 + the row's mlevel (15) = 30; the gate
    # rnd(20) (1 -> tmp > roll), the entry d(1,10) (5), the AD_DGST
    # exercise die (1), the rnd(m_lev+5) (4 -> tim 2+)
    ev = run_effects(w, mattacku(w, worm.id, SeqRng(1, 5, 1, 4)), SeqRng())[1]
    assert you(hero).uswallow
    assert hero.hp == hp_before - 5  # single application (finding 1)
    assert any("swallows you whole" in m for m in _msgs(ev))


def test_mattacku_at_engl_already_swallowed_skips_the_roll():
    """C 847: the ``u.uswallow`` disjunct -- while swallowed, gulpmu
    runs with NO rnd(20+i) draw (the digest turn: entry (5) + the
    exercise die (1) only)."""
    worm = _mon(
        "purple worm",
        pos=(2, 2),
        hp=30,
        max_hp=30,
        ac=0,
        mattk=(WORM_ATK,),
    )
    worm.mdata = _engl_row(worm.mdata, WORM_ATK)
    w = _world(monsters=[worm], hero=make_hero(pos=(2, 2), ac=5))
    hero = w.hero
    you(hero).uswallow = True
    you(hero).ustuck = worm.id
    you(hero).uswldtim = 2
    hp_before = hero.hp
    # the digest turn: NO gate draw (C 847's short-circuit -- the
    # uswallow disjunct skips rnd(20+i)), the entry d(1,10) (5), the
    # AD_DGST exercise die (1) -- then the uswldtim decrement takes
    # tim 2 -> 1, so the arm's adv word is "utterly" (uswldtim == 1)
    # and the digest die lands.  The EMPTY-stream tripwire: if the gate
    # ever re-drew rnd(20+i) first, the entry die would read the 5 as
    # the gate and the run would diverge
    ev = run_effects(w, mattacku(w, worm.id, SeqRng(5, 1)), SeqRng())[1]
    assert hero.hp == hp_before - 5, [getattr(e, "text", e) for e in ev]
    assert any("digests you" in m for m in _msgs(ev))


# ------------------------------------------------------------
# finding 5: the fog-cloud arms (both halves)
# ------------------------------------------------------------


def test_gulpmu_fog_cloud_swallower_breathless_hero_takes_no_damage():
    """C 1439-1448: the SWALLOWER is the fog cloud; the Breathless /
    Amphibious zero-damage read is the HERO's form.  The budget: the
    entry d(1,6) (3) -- zeroed by the arm -- the rnd(lev+5) (4); NO
    exercise die (the fog arm skips it, C 1449-1452)."""
    breathless_row = _row("Famine", mflags1=M1.BREATHLESS)
    hero = make_hero(pos=(2, 2), mnum=breathless_row.pmidx, mdata=breathless_row)
    w = _world(monsters=[_mon("fog cloud", pos=(2, 2))], hero=hero)
    hp_before = hero.hp
    atk = Attack(AT_ENGL, AD_PHYS, 1, 6)
    # the entry d(1,6) (3) -- zeroed by the arm; the rnd(lev+5) (4 ->
    # tim 2+); NO exercise die (the fog arm skips it, C 1449-1452)
    _res, ev = _run_gulpmu(w, "fog_cloud_0", atk, SeqRng(3, 4))
    assert hero.hp == hp_before  # tmp = 0 (C 1447-1448)
    assert any("laden with moisture" in m for m in _msgs(ev))
    assert any("seem unharmed" in m for m in _msgs(ev))


def test_gulpum_fog_cloud_reads_the_hero_form():
    """uhitm.c 5108: the fog-cloud test reads the HERO's form -- the
    "laden with your moisture" line rides even though the VICTIM (the
    purple worm) is no fog form.  The budget: the to-hit d20 (1 ->
    hits), the entry d(1,6) (4); a poly'd hero's exercise is
    draw-free."""
    from core.uhitm import uhitm

    # a GIGANTIC fog-form hero (the C 815-817 size gate refuses a
    # defender smaller than the non-whirly aggressor -- the purple worm
    # is MZ_GIGANTIC too); the hero STANDS ON the worm's square (the
    # C 811-813 engulf_target disjunct the port's gulpum gate reads --
    # distmin 0 skips the terrain walk, the same stand-in as
    # mattacku's range2)
    fog_form = _row(
        "fog cloud",
        msize=MSize.GIGANTIC,
        mattk=(Attack(AT_ENGL, AD_PHYS, 1, 6),),
    )
    # the hero is POLYMORPHED into the fog form (a human-form hero with
    # a hand-set mdata is NOT Upolyd -- is_polymorphed reads the timer).
    # The fog form's own AT_ENGL row is the gate the hero must CARRY
    # (C's hmonas reads the ATTACKER's mattk)
    from conftest import make_hero_poly

    hero = make_hero_poly(hp=25, mnum=fog_form.pmidx, stuck=0, pos=(3, 2))
    hero.mdata = fog_form
    w = _world(
        monsters=[_mon("purple worm", pos=(3, 2), hp=30, max_hp=30)],
        hero=hero,
    )
    # the to-hit d20 (1 -> hits: the threshold 20 - 10 = 10, the worm
    # fixture's ac), the entry d(1,6) (4); a poly'd hero's exercise is
    # draw-free
    ev = uhitm(w, "purple_worm_0", SeqRng(1, 4))
    msgs = _msgs(ev)
    assert any("laden with your moisture" in m for m in msgs), msgs
    assert not any("seems unharmed" in m for m in msgs)  # the worm's row
    assert w.actors["purple_worm_0"].hp == 30 - 4


# ------------------------------------------------------------
# finding 6: the rider digest kills the HERO
# ------------------------------------------------------------


def test_gulpum_rider_digest_kills_the_hero():
    """C 5037-5045: a RIDER in the AD_DGST switch -- the hero gets
    "Unfortunately, digesting any of it is fatal." and dies; the
    forced-kill arm must NOT run against the rider (C's 5019
    ``fatal_gulp && !is_rider`` sends the rider PAST the petrify head).
    The budget: the to-hit d20 (1 -> hits), the entry d(8,8) (8); the
    rider arm's done(DIED) is draw-free (the DeathEvent rides
    apply_damage)."""
    from core.uhitm import uhitm

    famine = MONS[PM_NAMES.index("Famine")]
    assert famine is not None
    famine_row = replace(famine, mattk=(Attack(AT_ENGL, AD_DGST, 8, 8),))
    w = _world(
        monsters=[_mon("Famine", pos=(3, 2), hp=100, max_hp=100)],
        hero=make_hero(pos=(2, 2), mnum=famine_row.pmidx, mdata=famine_row),
    )
    mon = w.actors["Famine_0"]
    mon.mdata = famine_row  # the AT_ENGL row the hero's form must match
    # the budget: the to-hit d20 (1 -> hits, the threshold 20 - (-5)
    # = 25), the entry d(8, 8) -- EIGHT dice, all reading the SAME
    # preset (SeqRng pops per die): 8 dice of 8 = 64
    ev = uhitm(w, mon.id, SeqRng(1, 8, 8, 8, 8, 8, 8, 8, 8))
    msgs = _msgs(ev)
    assert any("digesting any of it is fatal" in m for m in msgs)
    assert mon.alive  # the rider is NOT the forced-kill victim any more
    assert any(isinstance(e, DeathEvent) and e.target == "player" for e in ev)


# ------------------------------------------------------------
# finding 7: the small arms
# ------------------------------------------------------------


def test_gulpmu_ad_dren_gate_is_the_rn2_truthy():
    """C 1537-1542: ``rn2(4)`` TRUTHY (3-in-4) drains -- the pre-fix
    ``== 0`` fired on 1-in-4.  The budget: the entry d(1,10) (5), the
    rnd(lev+5) (4), the rn2(4) (1 -> TRUTHY -> the drain runs: the
    hero's Pw drops by the die)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    you(hero).uen = 20
    atk = Attack(AT_ENGL, AD_DREN, 1, 10)
    # the entry d(1,10) (5), the rnd(lev+5) (4 -> tim 2+), the rn2(4)
    # (1 -> TRUTHY -> the drain runs)
    _res, ev = _run_gulpmu(w, "purple_worm_0", atk, SeqRng(5, 4, 1))
    assert you(hero).uen == 20 - 5  # the drain ran (tmp = the die)
    assert hero.hp == 25  # tmp = 0 -> no damage


def test_gulpmu_ad_dren_gate_truthy_fires_three_in_four():
    """The polarity's negative half: preset 0 -> ``rn2(4)`` is FALSY
    (1-in-4) -> NO drain (the pre-fix code drained exactly here)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    you(hero).uen = 20
    atk = Attack(AT_ENGL, AD_DREN, 1, 10)
    _res, ev = _run_gulpmu(w, "purple_worm_0", atk, SeqRng(5, 4, 0))
    assert you(hero).uen == 20  # no drain
    assert hero.hp == 25


def test_gulpmu_ad_blnd_latch_and_vision_clears():
    """C 1472-1484: the blind arm -- the hero was NOT blind, gets
    "You cant see in here!", the blind lands, tmp = 0 (no damage).
    The budget: the entry d(1,10) (5), the rnd(lev+5) (4)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    atk = Attack(AT_ENGL, AD_BLND, 1, 10)
    _res, ev = _run_gulpmu(w, "purple_worm_0", atk, SeqRng(5, 4))
    msgs = _msgs(ev)
    assert any("cant see in here" in m for m in msgs)
    assert hero.blind > 0  # the StatusEvent applied (the applier's line)
    assert hero.hp == 25  # tmp = 0 -> no damage


def test_gulpmu_ad_blnd_already_blind_no_line():
    """C 1473/1481-1483: a hero who is ALREADY blind gets NO "cant see
    in here" line (the else arm only bumps HBlinded)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    hero.blind = 5
    atk = Attack(AT_ENGL, AD_BLND, 1, 10)
    _res, ev = _run_gulpmu(w, "purple_worm_0", atk, SeqRng(5, 4))
    assert not any("cant see in here" in m for m in _msgs(ev))


def test_gulpmu_dismount_verb_ladder_flows_and_oozes():
    """C 1327-1329: the unsolid swallower "flows" and the amorphous one
    "oozes" over the hero (the port's ladder used to fall through to
    "engulfs you" for both).  The budget: the entry d(1,10) (5), the
    rnd(lev+5) (4), the exercise die (1)."""
    ghosty = _row(
        "purple worm",
        mflags1=M1.UNSOLID,
        mattk=(Attack(AT_ENGL, AD_DGST, 1, 10),),
    )
    w = _world(
        monsters=[_mon("purple worm", pos=(2, 2), mdata=ghosty)],
        hero=make_hero(pos=(2, 2)),
    )
    _res, ev = _run_gulpmu(w, "purple_worm_0", WORM_ATK, SeqRng(5, 4, 1))
    msgs = _msgs(ev)
    assert any("flows over you" in m for m in msgs)

    amorph = _row(
        "purple worm",
        mflags1=M1.AMORPHOUS,
        mattk=(Attack(AT_ENGL, AD_DGST, 1, 10),),
    )
    w2 = _world(
        monsters=[_mon("purple worm", pos=(2, 2), mdata=amorph)],
        hero=make_hero(pos=(2, 2)),
    )
    _res2, ev2 = _run_gulpmu(w2, "purple_worm_0", WORM_ATK, SeqRng(5, 4, 1))
    assert any("oozes over you" in m for m in _msgs(ev2))


def test_expels_blast_uses_ad_any():
    """C 277: ``attacktype_fordmg(mdat, AT_ENGL, AD_ANY)`` -- a whirly
    engulfer whose engulf attack is AD_ELEC gets the "shower of sparks"
    line (the AD_BLND-only query could never find it).  The budget:
    unstuck's rnd(2) (1) + mnexto enexto's rn2 (0)."""
    vortex_row = _row("dust vortex", mattk=(Attack(AT_ENGL, AD_ELEC, 1, 6),))
    vortex = _mon(
        "dust vortex",
        pos=(2, 2),
        hp=30,
        max_hp=30,
        mdata=vortex_row,
    )
    w = _world(monsters=[vortex], hero=make_hero(pos=(2, 2)))
    you(w.hero).ustuck = vortex.id
    you(w.hero).uswallow = True
    ev = run_effects(w, expels(w, vortex, SeqRng(1, 0)), SeqRng())[1]
    msgs = _msgs(ev)
    assert any("shower of sparks" in m for m in msgs)
    assert not you(w.hero).uswallow


# ------------------------------------------------------------
# finding 8: gulp_blnd_check's gate + return shape
# ------------------------------------------------------------


def test_gulp_blnd_check_gate_needs_uswallow():
    """C 1277: no uswallow -> FALSE with no draw and no gulpmu run."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    # drive it through the driver: the gate refuses before any yield,
    # so the run completes with the FALSE return value
    res, ev = run_effects(
        w, gulp_blnd_check(w, w.actors["purple_worm_0"], hero, SeqRng()), SeqRng()
    )
    assert res is False
    assert ev == []


def test_gulp_blnd_check_returns_true_when_it_runs():
    """C 1283: when the gate passes and gulpmu runs, the check returns
    TRUE regardless of gulpmu's own M_ATTK result.  gulpmu's budget:
    the entry d(1,10) (5), the rnd(lev+5) (4)."""
    worm = _mon("purple worm", pos=(2, 2))
    w = _world(monsters=[worm])
    hero = w.hero
    you(hero).uswallow = True
    you(hero).ustuck = worm.id
    you(hero).uswldtim = 1
    # gulpmu's budget: the entry d(1,10) (5), the rnd(lev+5) (4 ->
    # tim 3, so the C 1573 arm does NOT fire), then the AD_BLND
    # per-attack arm's flush (no draw).  The check picks the engulfer's
    # own BLND attack from ITS row (C's can_blnd walk)
    blnd_atk = Attack(AT_ENGL, AD_BLND, 1, 10)
    worm.mdata = _engl_row(worm.mdata, blnd_atk)
    rng = SeqRng(5, 4)
    res, ev = run_effects(w, gulp_blnd_check(w, worm, hero, rng), rng)
    assert res is True, (res, [getattr(e, "text", e) for e in ev])


# ------------------------------------------------------------
# finding 9's mutation-gate companions: the dispatch + the head gate
# ------------------------------------------------------------


def test_gulpmu_per_attack_arm_returns_hit_when_swallow_continues():
    """The already-swallowed digest path (C 1405+): ustuck matches,
    the timer decrements, the arm damage lands once and the function
    returns M_ATTK_HIT (the generator's return value -- the driver
    merges it)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    you(hero).uswallow = True
    you(hero).ustuck = "purple_worm_0"
    you(hero).uswldtim = 3
    hp_before = hero.hp
    # the digest turn: the entry d(1,10) (5), the exercise die (1)
    res, ev = _run_gulpmu(w, "purple_worm_0", WORM_ATK, SeqRng(5, 1))
    assert res == M_ATTK_HIT
    assert hero.hp == hp_before - 5  # the digest die, applied once
    assert you(hero).uswldtim == 2  # the C 1415 decrement


def test_gulpmu_ustuck_mismatch_returns_miss():
    """C 1405-1406: the per-attack arm's head gate -- a swallowed hero
    whose ustuck is NOT this monster gets M_ATTK_MISS (and the entry
    die is the only draw)."""
    w = _world(monsters=[_mon("purple worm", pos=(2, 2))])
    hero = w.hero
    you(hero).uswallow = True
    you(hero).ustuck = "someone_else"
    res, ev = _run_gulpmu(w, "purple_worm_0", WORM_ATK, SeqRng(5))
    assert res == M_ATTK_MISS
    assert hero.hp == 25  # no damage
