"""Wave 257 pins -- the REVIEW.md fixes + the swallowed-hero arms that
closed the ``swallow`` token's last rows.

C ground truth:

- uhitm.c 4542 (the mhitm dgst gate): ``!corpse_chance(mdef, magr, TRUE)
  || DEADMONSTER(magr)`` -- the re-read the port had dropped;
- uhitm.c 4550 (the pet-nutrition gate): ``magr->mtame && !magr->isminion``
  -- the EATER's isminion field, not the victim's M2_MINION row flag;
- mhitm.c 1115-1116: ``M_ATTK_DEF_DIED | (grow_up(magr, mdef) ? 0 :
  M_ATTK_AGR_DIED)`` -- the NULL (the G_GENOD growth death) grows the
  AGR_DIED bit;
- uhitm.c 2842-2844 + do_name.c 863/876: the sgld line reads
  ``mon_nam(mdef)`` under the ``canseemon(mdef)`` gate, so C's
  x_monnam(ARTICLE_THE) never answers "it" (``do_it`` needs
  ``!canspotmon``);
- dungeon.c 1766-1770: surface's swallowed-hero arm -- ``u_at(x, y) &&
  u.uswallow && is_animal(u.ustuck->data)`` -> "maw" (digests) /
  "husk" (enfolds) / "nonesuch" (the can't-happen fall-through);
- mhitm.c 900-912 (gulpmm): the position swap is display bookkeeping
  only (C's own comment) -- a NAMED DIVERGENCE; C 909-911's
  ``gm.mswallower`` window IS live (the port's death hook fires BEFORE
  the caller's corpse_chance, so a swallowed AT_BOOM defender's blast
  is CONTAINED through ``World.suppress_boom`` -- the
  uhitm._engulf_mhitm precedent).

Draw budgets:

- the pet-nutrition pin (the virtual corpse): the corpse_chance lottery
  (the goblin: tmp 2, preset 0 -> a corpse) + mksobj's gender coin (the
  goblin row is neither male nor female, so C's ``rn2(2)`` runs
  regardless of init -- the test_dgst_pins precedent);
- the grow-up death pin: the mdamagem dice d(1, 6) + the grow_up
  victim-arm ``rnd(victim.m_lev + 1)`` (the goblin m_lev 0 -> rnd(1));
- the gulpmm containment pin: the to-hit (rnd(20 + i)), the mdamagem
  dice d(1, 6), then the death hook's blast walk -- the contained path
  spends NOTHING extra (the death hook reads + clears
  ``suppress_boom`` and returns before ``mon_explodes``), so the blast
  die is never rolled.
"""

import dataclasses

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import rules
from core.events import MessageEvent
from core.mhitm import M_ATTK_AGR_DIED, M_ATTK_DEF_DIED, mattackm
from core.monst import AD_DGST, AD_PHYS, AD_SGLD, AT_BITE, AT_CLAW, AT_ENGL, Attack
from core.monst import MONS, PM_NAMES
from core.throw import hitfloor, surface
from core.types import DamageType, Item, Monster, ObjectType, you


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


def _adtyping(w, magr, mattk, mdef, damage, rng):
    """The bare ``mhitm_adtyping`` driver (the test_dgst_pins shape:
    no mattackm loop)."""
    from core.adarms import HitmonData, mhitm_adtyping

    mhm = HitmonData(damage=damage)
    events: list = []

    def gen():
        yield from mhitm_adtyping(w, magr, mattk, mdef, mhm, rng, events)

    _result, applied = rules.run_effects(w, gen(), rng)
    return mhm, applied


def _mdamagem(w, magr, mattk, mdef, rng):
    """The bare ``_mdamagem`` driver (the test_dgst_pins shape)."""
    from core.mhitm import _mdamagem

    events: list = []

    def gen():
        result, skipdrin = yield from _mdamagem(
            w, magr, mdef, mattk, None, 0, rng, events, False
        )
        return result

    result, applied = rules.run_effects(w, gen(), rng)
    applied += rules.process_events(w, events, rng)
    return result, applied


# ------------------------------------------------------------
# REVIEW.md fix 1 (uhitm.c 4550): the minion gate reads the EATER
# ------------------------------------------------------------


def test_ad_dgst_minion_eater_gets_no_nutrition():
    """C 4550: ``magr->mtame && !magr->isminion`` -- a TAMED minion
    eater (the god-sent shape: ``Monster.isminion`` True) gets NO
    nutrition from the virtual corpse.  The control (the non-minion pet
    pin in test_dgst_pins) proves the gate is the isminion flag and
    nothing else: same draws, same corpse, same meating write, but no
    EdogEvent.  Draws: the corpse_chance lottery (the goblin: tmp 2,
    preset 0 -> a corpse) + mksobj's gender coin (preset 0)."""
    from core.types import Edog

    dog = _mon(
        "dog",
        pos=(8, 4),
        hp=30,
        max_hp=30,
        mtame=1,
        isminion=True,
        edog=Edog(hungrytime=100),
        meating=8,
    )
    gob = _mon("goblin", pos=(7, 4), hp=12, max_hp=30)
    w = _world(monsters=[dog, gob])
    _sight(w)
    mhm, events = _adtyping(
        w, dog, Attack(AT_CLAW, AD_DGST, 1, 6), gob, 5, SeqRng(0, 0)
    )
    assert mhm.damage == 12  # the arm ran (the Burrrrp! + full-hp damage)
    # the minion gate (C 4550) skips the WHOLE virtual-corpse chain:
    # dog_nutrition never runs, so the meating write never lands and no
    # EdogEvent rides (the control pin: test_dgst_pins' non-minion pet
    # gets meating 3 + hungrytime += 250 on the same draws).
    assert dog.meating == 8  # untouched (dog_nutrition never ran)
    assert dog.edog is not None
    assert dog.edog.hungrytime == 100  # NO nutrition (the minion gate)


# ------------------------------------------------------------
# REVIEW.md fix 2 (mhitm.c 1115-1116): the grow_up NULL grows AGR_DIED
# ------------------------------------------------------------


def test_mdamagem_grow_up_growth_death_sets_agr_died():
    """C 1115-1116: ``M_ATTK_DEF_DIED | (grow_up(magr, mdef) ? 0 :
    M_ATTK_AGR_DIED)`` -- the eater grows into a G_GENOD form and DIES
    (C 2125-2132: the growth death); the NULL return must grow the
    AGR_DIED bit.  A kobold (little_to_big = large kobold) with the
    large-kobold vitals genocided: the kill of a goblin feeds it, the
    level-up lands it into the dead form, and the result bits carry
    BOTH death flags.  Draws: the mdamagem dice d(1, 6) (preset 5, the
    kill) + the grow_up victim-arm ``rnd(victim.m_lev + 1)`` (the
    goblin m_lev 0 -> rnd(1) -> preset 0 -> max_increase 0); the
    growth-death path spends no further die."""
    from core.monst_defs import G_GENOD

    kob = _mon("kobold", pos=(8, 4), hp=8, max_hp=8, m_lev=0)
    gob = _mon("goblin", pos=(7, 4), hp=1, max_hp=8)
    w = _world(monsters=[kob, gob])
    _sight(w)
    # the large kobold's form is genocided -> the growth death (C 2131)
    large_kobold = PM_NAMES.index("large kobold")
    w.mon_state.mvitals[large_kobold].mvflags |= G_GENOD
    result, events = _mdamagem(
        w, kob, Attack(AT_BITE, AD_PHYS, 1, 6), gob, SeqRng(5, 0)
    )
    assert result & M_ATTK_DEF_DIED  # the goblin died to the bite
    assert result & M_ATTK_AGR_DIED  # the grow-up death (the NULL arm)
    assert not kob.alive  # the growth death marked the eater dead
    msgs = _msgs(events)
    assert any("grows up into" in m for m in msgs)  # the growth line ran


# ------------------------------------------------------------
# the surface() swallowed-hero maw arm (dungeon.c 1766-1770)
# ------------------------------------------------------------


def _swallowed_hero(w, engulfer):
    """C's u.uswallow + u.ustuck over ``engulfer`` (the Wave-254/255
    swallowed-state shape)."""
    hero = w.hero
    hero.pos = engulfer.pos
    you(hero).uswallow = True
    you(hero).ustuck = engulfer.id
    you(hero).ustuck_mid = 0
    w.mswallower = engulfer.id
    return hero


def test_surface_swallowed_hero_maw_over_a_digesting_engulfer():
    """C 1766-1770: the swallowed hero's square reads "maw" when the
    engulfer DIGESTS (the purple worm: AT_ENGL + AD_DGST, is_animal)."""
    worm = _mon("purple worm", pos=(6, 4), hp=60, max_hp=60)
    w = _world(monsters=[worm])
    _swallowed_hero(w, worm)
    assert surface(w, worm.pos) == "maw"


def test_surface_swallowed_hero_husk_over_an_enfolding_engulfer():
    """C 1766-1770: "husk" when the engulfer ENFOLDS (the trapper:
    AT_ENGL + AD_WRAP, is_animal, not a digester)."""
    trapper = _mon("trapper", pos=(6, 4), hp=30, max_hp=30)
    w = _world(monsters=[trapper])
    _swallowed_hero(w, trapper)
    assert surface(w, trapper.pos) == "husk"


def test_surface_swallowed_hero_nonesuch_over_an_animal_engulfer_without_either():
    """C 1766-1770's can't-happen fall-through: an is_animal engulfer
    that neither digests nor enfolds answers "nonesuch".  The table has
    no such row (C: "fingers crossed"), so the fixture hand-builds one
    (the ochre jelly with its AT_ENGL attack stripped)."""
    from core.monst_defs import M1

    base = _row("ochre jelly")
    # strip the AT_ENGL row (the jelly's only attack) -> no digests,
    # no enfolds; ADD the M1_ANIMAL bit (the jelly is M1_AMORPHOUS, not
    # an animal) so C's is_animal gate passes and the can't-happen
    # fall-through is what answers.
    no_eng = dataclasses.replace(
        base,
        mattk=tuple(a for a in base.mattk if a.aatyp != AT_ENGL),
        mflags1=base.mflags1 | M1.ANIMAL,
    )
    engulfer = make_monster(
        "ochre jelly",
        pos=(6, 4),
        hp=20,
        max_hp=20,
        ac=10,
        name="ochre jelly",
        mdata=no_eng,
        mnum=base.pmidx,
    )
    w = _world(monsters=[engulfer])
    _swallowed_hero(w, engulfer)
    assert surface(w, engulfer.pos) == "nonesuch"


def test_surface_non_animal_engulfer_falls_through_to_the_terrain_arm():
    """C 1766-1770's ``is_animal`` gate: a swallowed hero held by a
    NON-animal (the ochre jelly is M1_AMORPHOUS, not M1_ANIMAL) does NOT
    read the maw arm -- the terrain arm answers (the ROOM square is
    "floor")."""
    jelly = _mon("ochre jelly", pos=(6, 4), hp=20, max_hp=20)
    w = _world(monsters=[jelly])
    _swallowed_hero(w, jelly)
    assert surface(w, jelly.pos) == "floor"


def test_surface_unswallowed_hero_reads_the_terrain_arm():
    """The control: a hero who is NOT swallowed reads the terrain arm
    even on the engulfer's square (the ``u.uswallow`` gate)."""
    worm = _mon("purple worm", pos=(6, 4), hp=60, max_hp=60)
    w = _world(monsters=[worm])
    assert surface(w, worm.pos) == "floor"


def test_hitfloor_verbose_line_when_swallowed_is_the_silent_dropy_arm():
    """C 610-613 (hitfloor's head): the swallowed hero's throw at his
    own feet lands SILENTLY (the IS_SOFT / uswallow early-out -- C's
    605-647 verbose line never runs).  The maw arm is pinned directly
    above; this pin grounds the early-out the surface() arm rides
    behind."""
    worm = _mon("purple worm", pos=(6, 4), hp=60, max_hp=60)
    w = _world(monsters=[worm])
    _swallowed_hero(w, worm)
    from core.objects import ObjClass, ObjType

    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(ObjType.DAGGER),
        oclass=int(ObjClass.WEAPON),
        quan=1,
    )
    w.items[dagger.id] = dagger
    # the drop chain (dropy -> dropz -> flooreffects) needs the item
    # FREE (C: the thrown missile is extracted from the pack first --
    # the test_throw hitfloor pins' shape).
    events = hitfloor(w, w.hero, dagger, True, SeqRng())
    assert all("maw" not in m for m in _msgs(events))


# ------------------------------------------------------------
# the gulpmm mswallower window (mhitm.c 909-911) -- the containment
# ------------------------------------------------------------


def test_gulpmm_contains_a_swallowed_spore_boom():
    """C 909-911: ``gm.mswallower = magr`` around the mdamagem -- the
    port's containment rides ``World.suppress_boom`` (the death hook
    fires BEFORE the caller's corpse_chance).  A trapper swallows a gas
    spore and the mdamagem dice kill it: the blast is CONTAINED (no
    "Boom!" line, no blast damage to the trapper) and the window's
    state is reset afterwards (mswallower None, suppress_boom False).
    Draws: the to-hit (rnd(20) -- preset 1, a hit), the mdamagem dice
    d(1, 6) (preset 5, the kill), then the unconditional grow_up tail
    (C 1115-1116: ``rnd(victim.m_lev + 1)`` -- the spore m_lev 0 ->
    rnd(1) -> preset 0, max_increase 0, no further die); the contained
    path spends NOTHING more (the hook reads + clears the flag before
    mon_explodes)."""
    trapper = _mon("trapper", pos=(8, 4), hp=30, max_hp=30)
    spore = _mon("gas spore", pos=(7, 4), hp=3, max_hp=3)
    w = _world(monsters=[trapper, spore])
    _sight(w)
    result, events = rules.run_effects(
        w, mattackm(w, trapper, spore, SeqRng(1, 5, 0)), SeqRng()
    )
    msgs = _msgs(events)
    assert "Boom!" not in msgs  # the blast was contained
    assert trapper.hp == 30  # no blast damage to the engulfer
    assert not spore.alive  # the spore died to the gulp
    assert result & M_ATTK_DEF_DIED  # the defender died (the early exit)
    assert w.mswallower is None  # C 911: the window is reset
    assert w.suppress_boom is False  # the hook consumed it; the window reset it


def test_gulpmm_uncontained_spore_boom_when_the_flag_is_not_set():
    """The control: with the window's containment removed (the mutation
    shape), the same spore death EXPLODES -- the "Boom!" line and the
    engulfer's caught-in damage.  This pin grounds that the containment
    is the window's doing, not an accident of the fixture."""
    trapper = _mon("trapper", pos=(8, 4), hp=30, max_hp=30)
    spore = _mon("gas spore", pos=(7, 4), hp=3, max_hp=3)
    w = _world(monsters=[trapper, spore])
    _sight(w)
    # drive the death hook directly WITHOUT the window (the uncontained
    # shape): the blast walk spends the d(4, 6) die (4 presets) + one
    # resist() lottery die per live monster on a blast square (the
    # trapper; the hero is not a monster) -- the test_swallow2_pins
    # control's draw shape.
    from core.rules import apply_damage

    ev = apply_damage(
        w,
        spore.id,
        999,
        DamageType.MELEE,
        "player",
        message=False,
        rng=SeqRng(2, 2, 2, 2, 2),
    )
    assert "Boom!" in _msgs(ev)  # the uncontained blast
    assert trapper.hp < 30  # the blast caught the adjacent engulfer


# ------------------------------------------------------------
# the sgld message re-ground (uhitm.c 2842-2844)
# ------------------------------------------------------------


def test_ad_sgld_mhitm_line_reads_mon_nam_not_the_bare_name():
    """C 2842-2844: the line reads ``mon_nam(mdef)`` under the
    ``canseemon(mdef)`` gate -- the rendering is "the Orc" (the port's
    _monnam shape), NEVER the bare "Orc" and never "it" (the gate
    excludes C's do_it case).  The test_sgld_pins pin grounds the full
    arm; this one isolates the message rendering."""
    from core.objects import ObjClass, ObjType

    lepr = _mon("leprechaun", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    gold = Item(
        id="gold_0",
        otype=ObjectType.COIN,
        name="gold piece",
        otyp=int(ObjType.GOLD_PIECE),
        oclass=int(ObjClass.COIN),
        quan=7,
        carrier="orc_0",
    )
    w = _world(monsters=[lepr, orc])
    w.items[gold.id] = gold
    orc.inventory.append(gold)
    _sight(w)
    mhm, applied = _adtyping(
        w, lepr, Attack(AT_CLAW, AD_SGLD, 1, 2), orc, 5, SeqRng(1, 0)
    )
    msgs = _msgs(applied)
    assert "the Leprechaun steals some gold from the Orc." in msgs
    assert not any("from Orc." in m and "from the Orc." not in m for m in msgs)
