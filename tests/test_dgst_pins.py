"""Wave 247: the digestion arm (``core.adarms._ad_dgst`` +
``corpse_chance`` + ``_digestion_tail``; uhitm.c 4491-4567, mon.c
3184-3254, mhitm.c 1096-1116).

The arm pins drive ``mhitm_adtyping`` through the bare ``_adtyping``
driver (tests/test_sgld_pins.py's shape); the tail pins drive
``core.mhitm._mdamagem`` through the same bare driver so the death
chain (the AD_DGST tail + the unconditional grow_up, C 1115-1116)
runs for real.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.adarms import HitmonData, mhitm_adtyping
from core.events import MessageEvent
from core.monst import AD_DGST, AD_PHYS, AT_BITE, AT_CLAW, Attack
from core.types import Monster

_adtyping_last: list = []  # the last _adtyping call's applied events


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


def _adtyping(w, magr, mattk, mdef, damage, rng):
    """The test_adarms bare driver (no mattackm loop)."""
    from core import rules

    mhm = HitmonData(damage=damage)
    events: list = []

    def gen():
        yield from mhitm_adtyping(w, magr, mattk, mdef, mhm, rng, events)

    _result, applied = rules.run_effects(w, gen(), rng)
    applied += rules.process_events(w, events, rng)
    global _adtyping_last
    _adtyping_last = applied
    return mhm, applied


def _mdamagem(w, magr, mattk, mdef, rng):
    """The bare ``_mdamagem`` driver: the arm's scratch rides C's
    damage apply and the death tail (the AD_DGST chain + the
    unconditional grow_up, C 1096-1116) runs for real."""
    from core import rules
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
# the uhitm / mhitu halves (C 4499-4504): the damage is zeroed
# ------------------------------------------------------------


def test_ad_dgst_hero_half_zeroes_the_damage():
    """C 4499-4501: the hero's digestion hit deals NO damage (the
    digestion is the monster-vs-monster effect).  Empty SeqRng: this
    path draws nothing."""
    gob = _mon("goblin", pos=(7, 4), hp=30, max_hp=30)
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[gob], hero=hero)
    mhm, events = _adtyping(w, hero, Attack(AT_CLAW, AD_DGST, 1, 6), gob, 5, SeqRng())
    assert mhm.damage == 0
    assert _msgs(events) == []


def test_ad_dgst_mhitu_half_zeroes_the_damage():
    """C 4502-4504: a digestion attacker hitting the hero deals NO
    damage (empty SeqRng: no draw on this path)."""
    gob = _mon("goblin", pos=(8, 4), hp=30, max_hp=30)
    w = _world(monsters=[gob])
    mhm, _events = _adtyping(
        w, gob, Attack(AT_CLAW, AD_DGST, 1, 6), make_hero(pos=(7, 4)), 5, SeqRng()
    )
    assert mhm.damage == 0


# ------------------------------------------------------------
# the mhitm half: the Rider-fatal head (C 4511-4529)
# ------------------------------------------------------------


def test_ad_dgst_eating_famine_kills_the_eater():
    """C 4511-4527: an orc that bites Famine belches, DIES (the
    mondied forced kill, eat.py's _forced_kill shape) and the arm
    sets M_ATTK_AGR_DIED + done.  Draw-free on this path."""
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    famine = _mon("Famine", pos=(7, 4), hp=20, max_hp=20)
    w = _world(monsters=[orc, famine])
    _sight(w)
    mhm, events = _adtyping(w, orc, Attack(AT_BITE, AD_DGST, 1, 6), famine, 5, SeqRng())
    assert any("belches feebly, shrivels up and dies" in m for m in _msgs(events))
    assert not orc.alive  # C 4519: mondied(magr)
    assert mhm.hitflags & 2  # C 4526: M_ATTK_AGR_DIED
    assert mhm.done  # C 4527


def test_ad_dgst_eating_death_vomits():
    """C 4514-4518: Death's ladder word is the vomit line."""
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    death = _mon("Death", pos=(7, 4), hp=20, max_hp=20)
    w = _world(monsters=[orc, death])
    _sight(w)
    mhm, events = _adtyping(w, orc, Attack(AT_BITE, AD_DGST, 1, 6), death, 5, SeqRng())
    assert any("vomits violently and drops dead" in m for m in _msgs(events))
    assert not orc.alive
    assert mhm.hitflags & 2


def test_ad_dgst_eating_pestilence_coughs():
    """C 4516-4517: Pestilence's ladder word is the cough line."""
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    pest = _mon("Pestilence", pos=(7, 4), hp=20, max_hp=20)
    w = _world(monsters=[orc, pest])
    _sight(w)
    _adtyping(w, orc, Attack(AT_BITE, AD_DGST, 1, 6), pest, 5, SeqRng())
    assert any("coughs spasmodically and collapses" in m for m in _msgs(_adtyping_last))


# ------------------------------------------------------------
# the mhitm half: the Burrrrp! tail + the full-hp damage (C 4530-4536)
# ------------------------------------------------------------


def test_ad_dgst_burrrrp_and_full_hp_damage():
    """C 4530-4536: the Burrrrp! line, then ``mhm->damage =
    mdef->mhp`` -- the digestion deals the defender's FULL current hp
    (a wounded goblin at 12 of 30 rides 12).  Then corpse_chance's
    lottery (3252: the goblin's geno & G_FREQ == 2 -> the disjunct
    FALSE, MZ_SMALL -> verysmall FALSE -> tmp 2) spends ONE rn2(2);
    the verbatim preset 2 (non-zero) -> no corpse -> the chain ends
    (the empty tail is the tripwire)."""
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    gob = _mon("goblin", pos=(7, 4), hp=12, max_hp=30)
    w = _world(monsters=[orc, gob])
    _sight(w)
    mhm, events = _adtyping(w, orc, Attack(AT_CLAW, AD_DGST, 1, 6), gob, 5, SeqRng(2))
    assert "Burrrrp!" in _msgs(events)
    assert mhm.damage == 12
    assert gob.alive  # the damage rides the CALLER's apply (bare driver)


# ------------------------------------------------------------
# the pet-nutrition chain (C 4545-4565)
# ------------------------------------------------------------


def test_ad_dgst_pet_gains_nutrition_from_the_virtual_corpse():
    """C 4545-4565: a TAMED non-minion eater of a corpse-leaving
    victim builds the virtual corpse (C's ``corpsenm != NON_PM``
    short-circuit -- the random-subject lottery is NEVER spent) and
    reads its cnutrit through dog_nutrition, which also writes the
    meating (3 + cwt >> 6); the quartering and the halving run and
    the ``EDOG->hungrytime += nutrit`` rides the EdogEvent.  Draws:
    the corpse_chance lottery (the goblin: tmp 2, preset 0 -> a
    corpse) + mksobj's gender coin (C 1216-1223 runs REGARDLESS of
    init -- the goblin row is neither male nor female, so C spends
    its rn2(2) too)."""
    from core.types import Edog

    dog = _mon(
        "dog",
        pos=(8, 4),
        hp=30,
        max_hp=30,
        mtame=1,
        edog=Edog(hungrytime=100),
        meating=8,
    )
    gob = _mon("goblin", pos=(7, 4), hp=12, max_hp=30)
    w = _world(monsters=[dog, gob])
    _sight(w)
    mhm, events = _adtyping(
        w, dog, Attack(AT_CLAW, AD_DGST, 1, 6), gob, 5, SeqRng(0, 0)
    )
    assert mhm.damage == 12
    # dog_nutrition wrote the meating (the EATER's row: the dog, cwt
    # 400): 3 + (400 >> 6) == 9, then the quartering (9 + 3) // 4 == 3
    assert dog.meating == 3
    # C 4564: hungrytime += nutrit -- the EATER (the dog) is MZ_MEDIUM
    # (x5); the goblin victim's cnutrit 100 x 5 == 500, the > 1
    # halving -> 250.  The EdogEvent APPLIES silently (apply_edog
    # returns []), so the pin reads the state, not the stream
    assert dog.edog is not None
    assert dog.edog.hungrytime == 100 + 250


# ------------------------------------------------------------
# corpse_chance (mon.c 3184-3254) -- the lottery arms
# ------------------------------------------------------------


def test_corpse_chance_big_monster_always_true_draw_free():
    """C 3249-3251: the always-TRUE draw-free arm -- a golem (the
    clay golem row; is_golem needs no flag, the row answers it)."""
    from core.adarms import corpse_chance

    glom = _mon("clay golem", pos=(7, 4))
    w = _world(monsters=[glom])
    chance, events = corpse_chance(w, glom, None, SeqRng())
    assert chance is True
    assert events == []


def test_corpse_chance_spore_arm_is_false_draw_free():
    """C 3204-3241: a gas spore (AT_BOOM) never leaves a corpse and
    the arm spends NO draw here (the explosion already rode the death
    hook -- apply_damage's monster_death_effects)."""
    from core.adarms import corpse_chance

    w = _world(monsters=[_mon("gas spore", pos=(7, 4))])
    chance, _events = corpse_chance(w, w.actors["gas_spore_0"], None, SeqRng())
    assert chance is False


def test_corpse_chance_lottery_uses_the_frequency_table():
    """C 3252-3253: tmp = 2 + ((geno & G_FREQ) < 2) + verysmall --
    the goblin (geno & G_FREQ == 2 -> the disjunct FALSE; MZ_SMALL ->
    verysmall FALSE) rolls ONE rn2(2): preset 0 -> a corpse, the
    verbatim non-zero preset 2 -> no corpse."""
    from core.adarms import corpse_chance

    w = _world(monsters=[_mon("goblin", pos=(7, 4))])
    gob = w.actors["goblin_0"]
    chance, _e = corpse_chance(w, gob, None, SeqRng(0))
    assert chance is True
    chance, _e = corpse_chance(w, gob, None, SeqRng(2))
    assert chance is False


# ------------------------------------------------------------
# _digestion_tail through _mdamagem (mhitm.c 1096-1116)
# ------------------------------------------------------------


def test_mdamagem_killing_a_green_slime_turns_the_eater_into_one():
    """C 1096-1102 + 1115-1116: the orc kills the green slime with a
    AD_DGST hit; the tail runs the forced newcham (C passes
    &mons[PM_GREEN_SLIME]) with NC_SHOW_MSG, then the UNCONDITIONAL
    grow_up tail feeds the eater.  Budget: d(1,8) = 8 (the kill; the
    slime is at 8 hp), the newcham's newmonhp d(6,8) (six presets,
    all 0 -> the all-ones boost), then the grow_up pair
    rnd(slime m_lev + 1) = 7 + rn2(max_increase) = 0."""
    from core import mhitm

    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    slime = _mon("green slime", pos=(7, 4), hp=8, max_hp=8)
    w = _world(monsters=[orc, slime])
    result, events = _mdamagem(
        w, orc, Attack(AT_CLAW, AD_DGST, 1, 8), slime, SeqRng(8, 0, 0, 0, 0, 0, 7, 0)
    )
    assert result & mhitm.M_ATTK_DEF_DIED
    assert not slime.alive
    assert orc.name == "green slime"  # the forced newcham ran
    assert any("turns into" in m for m in _msgs(events))


def test_mdamagem_killing_a_wraith_grows_the_eater_up_and_returns_early():
    """C 1103-1107: the orc kills the wraith with AD_DGST; the tail
    runs grow_up(magr, NULL) -- the CORPSE arm's rnd(8) -- and
    RETURNS EARLY ("dont grow up twice": the unconditional 1116
    grow_up never runs; a second pair of draws would exhaust the
    budget and raise).  Budget: d(1,8) = 8 (the kill; the wraith is
    at 8 hp), the dgst arm's corpse_chance lottery (the wraith: tmp
    2, preset 0 -> a corpse, but the orc is no pet so the chain
    skips) and the grow_up corpse draw rnd(8) = 6 (makemon._rnd is
    _rn2 + 1 over the VERBATIM preset -> preset 5 reads as C's 6)."""
    from core import mhitm

    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    wraith = _mon("wraith", pos=(7, 4), hp=8, max_hp=8)
    w = _world(monsters=[orc, wraith])
    before = orc.max_hp
    result, events = _mdamagem(
        w, orc, Attack(AT_CLAW, AD_DGST, 1, 8), wraith, SeqRng(8, 0, 5)
    )
    assert result & mhitm.M_ATTK_DEF_DIED
    assert not wraith.alive
    assert orc.max_hp == before + 6  # grow_up's corpse arm ran


def test_mdamagem_killing_a_nurse_heals_the_eater():
    """C 1108-1109 + 1115-1116: the orc kills the nurse with AD_DGST;
    the tail heals it to full (message=False -- no line) and the
    unconditional grow_up tail runs.  Budget: d(1,8) = 8 (the kill),
    the grow_up pair rnd(nurse m_lev + 1) = preset 2 (C's rnd(2) ->
    max_increase 2 > 1 -> the rn2(2) follow-up, preset 0)."""
    from core import mhitm

    orc = _mon("orc", pos=(8, 4), hp=10, max_hp=30)
    nurse = _mon("nurse", pos=(7, 4), hp=8, max_hp=8)
    w = _world(monsters=[orc, nurse])
    result, events = _mdamagem(
        w, orc, Attack(AT_CLAW, AD_DGST, 1, 8), nurse, SeqRng(8, 2, 0)
    )
    assert result & mhitm.M_ATTK_DEF_DIED
    assert orc.hp == 30  # healed to full
    assert not any("recovers" in m for m in _msgs(events))


def test_mdamagem_plain_kill_grows_the_eater_up():
    """C 1115-1116: EVERY monster kill through mdamagem feeds the
    eater experience -- the orc's plain AD_PHYS kill of the goblin
    spends the grow_up pair after the death (the unconditional tail;
    an exhausted SeqRng is the tripwire).  Budget: d(1,8) = 8 (the
    kill), rnd(goblin m_lev + 1) = 1, rn2(max_increase) = 0."""
    from core import mhitm

    # the orc's m_lev (the INSTANCE level, not the fixture's `lev`
    # dungeon level) sets grow_up's threshold: m_lev 5 -> 40, so the
    # victim arm's rnd(goblin m_lev + 1) = 1 gain (7 + 1 < 41) moves
    # the max hp observably; max_increase 1 -> no rn2 follow-up
    orc = _mon("orc", pos=(8, 4), hp=7, max_hp=7, m_lev=5)
    gob = _mon("goblin", pos=(7, 4), hp=8, max_hp=8)
    w = _world(monsters=[orc, gob])
    before = orc.max_hp
    result, _events = _mdamagem(
        w, orc, Attack(AT_CLAW, AD_PHYS, 1, 8), gob, SeqRng(8, 0)
    )
    assert result & mhitm.M_ATTK_DEF_DIED
    assert not gob.alive
    assert orc.max_hp == before + 1  # grow_up ran
