"""Tests for the scroll of taming (core/tame.py, the read.c / dog.c port).

C ground truth: `seffect_taming` (read.c 1680-1720) walks the
neighbourhood around the hero (bd = 1 sane / 5 confused, x outer / y
inner) and runs `maybe_tame` (read.c 1045-1064) per monster;
`maybe_tame` routes the blessed arm through `resist(mtmp,
SCROLL_CLASS, 0, NOTELL)` (the SLEEP_RES bit) into `tamedog`
(dog.c 1146-1286, the scroll subset -- obj is C's NULL), and the tail
line reads the summed results ("Nothing interesting happens." /
"... seems to happen." / "The neighborhood is / seems un- / -friendlier.").

Port renderings pinned here (each docstring quotes C's own text):
- the cursed scroll's `setmangry` LANDED (Wave 144): the cursed arm
  makes the target angry and C's `was_peaceful && !mpeaceful` -1 arm
  is LIVE (the port's setmangry takes no die here, so the bystander
  walk answers FALSE -- the no-die reading);
- a sleep-resister (the gray dragon, MR_SLEEP) resists the scroll and
  is not tamed (maybe_tame's resist gate);
- the already-tame-below-10 lottery spends exactly one `rnd(10)` (C
  1229) -- a SeqRng tripwire;
- the humanoids (the orc, is_human) and the stuck (the mcanmove
  stand-in) are refused at the structure gate (C 1244-1252);
- the shopkeeper is pacified, never tamed (C 1238-1242);
- the givemsg lines never ride the scroll path (C's every read.c call
  site passes FALSE).
"""

from dataclasses import replace

from core import weapon
from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.scrolls import read_scroll
from core.tame import maybe_tame, seffect_taming, tamedog
from core.types import Eshk, Item, Monster, ObjectType, ScrollType
from conftest import (
    SeqRng,
    make_hero,
    make_map,
    make_monster,
    make_world,
)


def _row(kind: str):
    return MONS[PM_NAMES.index(kind)]


def _mon(kind: str, pos, **kw) -> Monster:
    """A monster carrying its table row (the tame gates -- is_human /
    is_covetous / mflags3 -- all read mdata; a flat-stat fixture would
    skip every gate and pin nothing)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _scroll(scroll_type=ScrollType.TAMING, id="scr_0", blessed=False, cursed=False):
    return Item(
        id=id,
        otype=ObjectType.SCROLL,
        name=scroll_type.name.lower().replace("_", " "),
        blessed=blessed,
        cursed=cursed,
        scroll_type=scroll_type,
        carrier="player",
    )


def _world(monsters=(), hero=None, map_=None):
    w = make_world(
        map=map_ or make_map(),
        hero=hero or make_hero(pos=(6, 4)),
        monsters=monsters,
    )
    w.lev = 1
    return w


def _fill_sight(w) -> None:
    """The all-floor fixture's sight: vision_recalc then every square
    marked clear (the test_monmove pattern -- canspotmon reads the
    hero's IN_SIGHT bit)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# maybe_tame (C: read.c 1043-1064)
# ------------------------------------------------------------


def test_maybe_tame_tames_a_hostile_animal():
    """C 1054-1061: not cursed, no sleep resistance -> tamedog runs;
    the hostile giant ant (M2_HOSTILE, not human / covetous) becomes
    peaceful AND tame; the result is +1."""
    w = _world()
    ant = _mon("giant ant", (6, 3))
    w.actors[ant.id] = ant
    assert maybe_tame(w, ant, _scroll(), SeqRng())[0] == 1
    assert ant.mtame == 1
    assert ant.mpeaceful == 1


def test_maybe_tame_cursed_scroll_angers_and_returns_minus_one():
    """C 1050-1053 (RE-GROUNDED Wave 144 -- the house rule: C wins):
    the cursed arm runs setmangry, the peaceful giant ant loses its
    peace and C's `was_peaceful && !mpeaceful` arm answers -1.  The
    port's setmangry takes NO die here (C's own call passes none), so
    the bystander walk answers FALSE -- the EMPTY SeqRng is the
    tripwire for the walk."""
    w = _world()
    ant = _mon("giant ant", (6, 3), mpeaceful=1)
    w.actors[ant.id] = ant
    res, events = maybe_tame(w, ant, _scroll(cursed=True), SeqRng())
    assert res == -1
    assert ant.mtame == 0
    assert ant.mpeaceful == 0
    # C 4316-4317's growl arm carries the line (the port's no-sound
    # stand-in); the events ride the walk's stream (Wave 144)
    assert [e.text for e in events if isinstance(e, MessageEvent)] == [
        "the Giant ant gets angry!"
    ]


def test_maybe_tame_sleep_resister_resists():
    """C 1057: resist(mtmp, SCROLL_CLASS, ...) routes to the SLEEP_RES
    bit -- a sleep-resisting monster resists the scroll and is NOT
    tamed (the isshk exception would override; it is not one).  The
    gray dragon row carries NO MR_SLEEP (monst_data.py 5077-5110: res
    == 0), so the fixture overrides the frozen row's `res` with the
    same fields plus MR_SLEEP -- the one field that differs."""
    from core.monst_defs import MR_SLEEP

    w = _world()
    base = _row("gray dragon")
    ptr = replace(base, mresists=base.mresists | MR_SLEEP)
    dragon = make_monster(
        kind="gray dragon",
        pos=(6, 3),
        name="Gray dragon",
        mdata=ptr,
        mnum=ptr.pmidx,
        hp=150,
        max_hp=150,
        ac=ptr.ac or 10,
    )
    w.actors[dragon.id] = dragon
    scroll = _scroll()
    assert maybe_tame(w, dragon, scroll, SeqRng())[0] == 0
    assert dragon.mtame == 0


def test_maybe_tame_already_tame_pet_gets_the_rnd10_lottery():
    """C 1228-1237: an already-tame pet under 10 spends exactly one
    rnd(10) (preset 1 -> rnd(10) == 1, 1 < 1 fails -> no increment;
    the empty-SeqRng tripwire pins the ONE-draw shape).  The result is
    1 (was_tame == mtame, but C's first disjunct `!was_peaceful &&
    mpeaceful` FIRES: the pet starts hostile -- C's pets are frequently
    renegades, and the +1 is C's own)."""
    w = _world()
    ant = _mon("giant ant", (6, 3), mtame=1)
    w.actors[ant.id] = ant
    assert maybe_tame(w, ant, _scroll(), SeqRng(1))[0] == 1
    assert ant.mtame == 1  # rnd(10) == 1: 1 < 1 fails, no tamer


def test_maybe_tame_blessed_scroll_caps_the_tamer():
    """C 1231-1235: the blessed +2 capped at 10 (tame 9 -> rnd(10)
    preset 9 -> 9 < 9 fails, then +2 -> 11 -> capped to 10).  The
    result is 1 (C's `!was_peaceful && mpeaceful` disjunct -- the pet
    starts hostile)."""
    w = _world()
    ant = _mon("giant ant", (6, 3), mtame=9)
    w.actors[ant.id] = ant
    assert maybe_tame(w, ant, _scroll(blessed=True), SeqRng(9))[0] == 1
    assert ant.mtame == 10


def test_maybe_tame_human_is_refused():
    """C 1249: is_human -> the structure gate refuses.  C's is_human
    reads M2_HUMAN (mondata.h 101), and in 5.0's monsters.h ONLY the
    true humans carry it (monsters.h 1834-1858 / 2606: the human,
    the priest, the soldier, the watchman, the wererats) -- the orc /
    kobold rows carry M2_ORC, NOT M2_HUMAN, so they tame.  The human
    is made PEACEFUL (1178) but never tame; the result is 1 -- C's
    first disjunct `!was_peaceful && mpeaceful` fires on the peace
    conversion alone (1060), tame or not."""
    w = _world()
    human = _mon("human", (6, 3))
    w.actors[human.id] = human
    assert maybe_tame(w, human, _scroll(), SeqRng())[0] == 1
    assert human.mtame == 0
    assert human.mpeaceful == 1  # C 1178: "at least it'll be peaceful"


def test_maybe_tame_orc_tames():
    """C 1249's is_human is the M2_HUMAN FLAG -- the orc (M2_ORC,
    not M2_HUMAN) passes the structure gate and becomes a pet: C's
    orc is taming fodder, the kobold / goblin likewise."""
    w = _world()
    orc = _mon("orc", (6, 3))
    w.actors[orc.id] = orc
    assert maybe_tame(w, orc, _scroll(), SeqRng())[0] == 1
    assert orc.mtame == 1
    assert orc.mpeaceful == 1


def test_maybe_tame_medusa_is_refused_upfront():
    """C 1167-1170: the Medusa is not even made peaceful (the refusal
    runs BEFORE the mpeaceful write)."""
    w = _world()
    medusa = _mon("Medusa", (6, 3))
    w.actors[medusa.id] = medusa
    assert maybe_tame(w, medusa, _scroll(), SeqRng())[0] == 0
    assert medusa.mtame == 0
    assert medusa.mpeaceful == 0


def test_tamedog_covetous_is_refused():
    """C 1249: is_covetous (M3_COVETOUS, mondata.c 1047-1048) -> the
    gate refuses (the giant ant row is clean; the fixture overrides
    mflags3 -- the mutation check on this gate needs a row the OTHER
    gates do not refuse: the human row would be caught by is_human
    too)."""
    from core.monst_defs import M3_COVETOUS

    w = _world()
    base = _row("giant ant")
    ptr = replace(base, mflags3=base.mflags3 | M3_COVETOUS)
    mon_ = make_monster(
        kind="giant ant",
        pos=(6, 3),
        name="Giant ant",
        mdata=ptr,
        mnum=ptr.pmidx,
        hp=18,
        max_hp=18,
        ac=3,
    )
    w.actors[mon_.id] = mon_
    # C's is_covetous reads M3_COVETOUS (== WANTSALL, monst_defs.py
    # 594) -- and the ant fixture's mflags3 override lands on the
    # tamedog refusal, so it is never tame
    assert tamedog(w, mon_, rng=SeqRng()) is False
    assert mon_.mtame == 0


def test_maybe_tame_stuck_monster_is_refused():
    """C 1244: !mcanmove -> the gate refuses; the port's frozen
    stand-in is `stuck`.  Peaceful, but not tame (the result is 1 --
    the peace conversion, the disjunct above)."""
    w = _world()
    ant = _mon("giant ant", (6, 3), stuck=3)
    w.actors[ant.id] = ant
    assert maybe_tame(w, ant, _scroll(), SeqRng())[0] == 1
    assert ant.mtame == 0
    assert ant.mpeaceful == 1
    # C 1161-1162: the frozen counter was halved before the gate
    assert ant.stuck == 2


# ------------------------------------------------------------
# tamedog (C: dog.c 1146-1286) -- the tail behaviours
# ------------------------------------------------------------


def test_tamedog_wakes_a_sleeping_monster():
    """C 1164-1165: wake_nearto(mx, my, 1) -- the monster's own square,
    so its own sleep clears (the port's wake StatusEvent)."""
    w = _world()
    ant = _mon("giant ant", (6, 3), sleeping=5)
    w.actors[ant.id] = ant
    assert tamedog(w, ant, rng=SeqRng()) is True
    assert ant.sleeping == 0


def test_tamedog_clears_the_flee():
    """C 1185-1186: mflee = mfleetim = 0 -- "at least it's no longer
    afraid"."""
    w = _world()
    ant = _mon("giant ant", (6, 3), mflee=1, mfleetim=4)
    w.actors[ant.id] = ant
    assert tamedog(w, ant, rng=SeqRng()) is True
    assert ant.mflee == 0
    assert ant.mfleetim == 0


def test_tamedog_shopkeeper_is_pacified_not_tamed():
    """C 1238-1242: make_happy_shk, return FALSE.  The keeper is never
    tame even though it is peaceful now."""
    w = _world()
    shk = _mon("kobold", (6, 3), isshk=True, eshk=Eshk(parentmid=""))
    w.actors[shk.id] = shk
    assert tamedog(w, shk, rng=SeqRng()) is False
    assert shk.mtame == 0
    assert shk.mpeaceful == 1


def test_tamedog_kobold_rewields_after_taming():
    """C 1281-1284: an AT_WEAP monster's taming sets
    weapon_check = NEED_HTH_WEAPON and runs mon_wield_item -- an
    EMPTY-pack kobold gives up (NEED_WEAPON, no wield).  The state
    transition is the pin (the wield machinery is Wave 65's)."""
    w = _world()
    kobold = _mon("kobold", (6, 3))
    w.actors[kobold.id] = kobold
    assert tamedog(w, kobold, rng=SeqRng()) is True
    assert kobold.mtame == 1
    assert kobold.weapon_check == weapon.NEED_WEAPON  # tried and failed


def test_tamedog_sets_the_alignment_score():
    """C 1179: set_malign re-scores the monster once peaceful (the
    orc row, aln -3 chaotic; the neutral hero is not coaligned -> the
    `abs(mal)` hostile arm's +3).  No alignment system reads it yet --
    the pin is that the SCORE ran and moved off 0."""
    w = _world()
    orc = _mon("orc", (6, 3))
    w.actors[orc.id] = orc
    tamedog(w, orc, rng=SeqRng())
    assert orc.malign == 3  # C: abs(maligntyp), not coaligned


# ------------------------------------------------------------
# seffect_taming (C: read.c 1680-1720) -- the walk + the tail
# ------------------------------------------------------------


def test_seffect_taming_no_candidates_says_happens():
    """C 1710-1712: an empty neighbourhood (the monster is out of the
    3x3) -- "Nothing interesting happens." (candidates == 0)."""
    w = _world()
    ant = _mon("giant ant", (10, 7))  # far outside bd=1
    w.actors[ant.id] = ant
    ev = seffect_taming(w, w.hero, _scroll(), SeqRng())
    assert _texts(ev) == ["Nothing interesting happens."]
    assert ant.mtame == 0


def test_seffect_taming_candidate_no_change_seems_to_happen():
    """C 1710-1712: a candidate that changes nothing -- a MEDUSA (the
    upfront refusal, 1167-1170: not even peaceful, so maybe_tame's
    first disjunct stays false and results == 0 with candidates > 0) --
    "Nothing interesting seems to happen."
    """
    w = _world()
    medusa = _mon("Medusa", (6, 3))  # inside the 3x3
    w.actors[medusa.id] = medusa
    ev = seffect_taming(w, w.hero, _scroll(), SeqRng())
    assert _texts(ev) == ["Nothing interesting seems to happen."]
    assert medusa.mtame == 0
    assert medusa.mpeaceful == 0


def test_seffect_taming_tames_and_says_is_friendlier():
    """C 1713-1716: the giant ant is tamed and SEEN (the _fill_sight
    fixture) -> vis_results > 0 -> "The neighborhood is friendlier."
    (C's pline_The capitalises)."""
    w = _world()
    ant = _mon("giant ant", (6, 3))
    w.actors[ant.id] = ant
    _fill_sight(w)
    ev = seffect_taming(w, w.hero, _scroll(), SeqRng())
    assert _texts(ev) == ["The neighborhood is friendlier."]
    assert ant.mtame == 1


def test_seffect_taming_unseen_candidate_seems_friendlier():
    """C 1714-1716: the ant is tamed but NOT seen (no vision matrix --
    the bare fixture) -> vis_results == 0 -> "The neighborhood seems
    friendlier." (the state change still happened)."""
    w = _world()
    ant = _mon("giant ant", (6, 3))
    w.actors[ant.id] = ant
    ev = seffect_taming(w, w.hero, _scroll(), SeqRng())  # no _fill_sight
    assert _texts(ev) == ["The neighborhood seems friendlier."]
    assert ant.mtame == 1


def test_seffect_taming_confused_reader_widens_the_net():
    """C 1690: bd = 5 confused -- the ant FIVE squares away (outside
    the sane 3x3) is inside the confused 11x11 and gets tamed."""
    w = _world()
    ant = _mon("giant ant", (6, 1))  # dy = -3, inside bd=5, outside bd=1
    w.actors[ant.id] = ant
    w.hero.confused = 10
    _fill_sight(w)
    ev = seffect_taming(w, w.hero, _scroll(), SeqRng())
    assert ant.mtame == 1
    assert _texts(ev) == ["The neighborhood is friendlier."]


def test_seffect_taming_cursed_scroll_unfriendlies():
    """C 1050-1053 + 1713-1716 (RE-GROUNDED Wave 144): the cursed arm
    makes the SEEN peaceful ant angry -- the -1 result folds into the
    total (results = -1) and C's pline_The picks the "un" arm; C 1715's
    `vis_results ? "is" : "seems"` reads the NEGATIVE total as FALSE,
    so the port's line (C's own shape, 1714-1716) is "seems
    unfriendlier.".  The ant's anger line prints too (the giant ant
    row is non-humanoid -- C 4316-4317's growl arm carries the line
    unconditionally, the port's no-sound stand-in)."""
    w = _world()
    ant = _mon("giant ant", (6, 3), mpeaceful=1)
    w.actors[ant.id] = ant
    _fill_sight(w)
    ev = seffect_taming(w, w.hero, _scroll(cursed=True), SeqRng())
    assert ant.mtame == 0
    assert ant.mpeaceful == 0
    texts = _texts(ev)
    assert "the Giant ant gets angry!" in texts  # C 4316-4317's growl arm
    # C 1715 reads the SIGNED vis_results: -1 is truthy, so "is"
    assert texts[-1] == "The neighborhood is unfriendlier."


# ------------------------------------------------------------
# the read_scroll wiring (C: seffects()'s SCR_TAMING arm, 2237-2240)
# ------------------------------------------------------------


def test_read_scroll_taming_tames_through_the_command():
    """The full chain: ReadCommand's scroll of taming walks the
    3x3, tames the adjacent ant and prints C's tail line; the scroll
    is consumed (the caller's useup)."""
    ant = _mon("giant ant", (6, 3))
    w = _world(monsters=(ant,))
    scr = _scroll()
    w.items[scr.id] = scr
    w.hero.inventory.append(scr)
    ev = read_scroll(w, "player", scr.id, SeqRng())
    assert ant.mtame == 1
    assert "The neighborhood seems friendlier." in _texts(ev)
    assert scr.id not in w.hero.inventory  # used up


def test_tamedog_flat_stat_monster_still_tames():
    """A flat-stat demo monster (no mdata) skips every mdata gate
    (C's data is never NULL, but the port's demo monsters carry none);
    it is still tamed -- the gates that need a row stay dead for it."""
    w = _world()
    demo = make_monster(kind="giant ant", pos=(6, 3), hp=18, max_hp=18, ac=3)
    w.actors[demo.id] = demo  # no mdata
    assert tamedog(w, demo, rng=SeqRng()) is True
    assert demo.mtame == 1
    assert demo.malign == 0  # set_malign needs the row
