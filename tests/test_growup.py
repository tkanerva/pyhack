"""The growth machinery (Wave 145; core.mondata + core.makemon).

The C spans pinned here (verified against the clone):

  - mondata.c grownups[] 1228-1300 + little_to_big / big_to_little
    1302-1326 (the growth tables; the kops 1296-1298 stay UNPORTED --
    no kop row in the table, the standing sparse-table rule);
  - mondata.c same_race 843-857 (the growth-table walk -- LIVE now);
  - makemon.c grow_up 2050-2178 (the HP threshold / level limit /
    the rnd(8) corpse arm / the G_GENOD death arm / the growth line);
  - mon.c m_consume_obj 1422 + 1432-1436 (the mlevelgain predicate +
    the pet gate ``ispet && m_lev < data->mlevel + 15 || !ispet``).

Draw budgets (C 2095-2103): the victim arm spends rnd(victim.m_lev + 1)
then rn2(max_increase) (only when max_increase > 1); the corpse / jelly
arm spends ONE rnd(8).  conftest.SeqRng answers presets VERBATIM, so
the 1-based ``_rnd`` callers are fed C-shaped 1-based values and the
0-based ``_rn2`` callers the 0-based one (the standing SeqRng lesson).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import mondata, monmove
from core.makemon import grow_up
from core.mkobj import coarse_otype, weight
from core.monst import MONS, PM_NAMES
from core.objects import O, OBJECTS
from core.types import Item
from core.vision import IN_SIGHT, vision_recalc


def _corpse(w, i, kind, pos):
    """A real-OBJECTS-row corpse of `kind` on the floor (the test_meat
    _typed shape)."""
    otyp = int(O.CORPSE)
    row = OBJECTS[otyp]
    it = Item(
        id=f"g_{i}",
        otype=coarse_otype(otyp),
        name=row.name,
        otyp=otyp,
        oclass=int(row.oclass),
        quan=1,
        pos=pos,
        lev=1,
        dknown=True,
        corpsenm=PM_NAMES.index(kind),
    )
    it.owt = weight(w, it)
    w.items[it.id] = it
    return it


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw):
    """A monster carrying its table row (the test_meat _mon shape)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind, pos=pos, name=kind.capitalize(), mdata=ptr, mnum=ptr.pmidx, **kw
    )


def _world(monsters=(), items=(), hero=None):
    w = make_world(
        map=make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
        items=items,
    )
    for m in monsters:
        w.actors[m.id] = m
    w.lev = 1
    return w


def _texts(events):
    return [getattr(e, "text", "") for e in events]


# ------------------------------------------------------------
# the growth tables (C: mondata.c 1228-1326)
# ------------------------------------------------------------


def test_little_to_big_follows_the_table():
    """C: little_to_big -- the kobold chain is the pin (kobold -> large
    kobold -> kobold leader); a species with no big form is the identity
    (the giant ant)."""
    kobold = PM_NAMES.index("kobold")
    large = PM_NAMES.index("large kobold")
    leader = PM_NAMES.index("kobold leader")
    assert mondata.little_to_big(kobold) == large
    assert mondata.little_to_big(large) == leader
    ant = PM_NAMES.index("giant ant")
    assert mondata.little_to_big(ant) == ant


def test_big_to_little_follows_the_table():
    """C: big_to_little -- the reverse chain; the identity for a
    littlest species."""
    kobold = PM_NAMES.index("kobold")
    large = PM_NAMES.index("large kobold")
    leader = PM_NAMES.index("kobold leader")
    assert mondata.big_to_little(large) == kobold
    assert mondata.big_to_little(leader) == large
    assert mondata.big_to_little(kobold) == kobold


def test_the_duplicate_orc_rows_keep_the_first():
    """C's linear scan takes the FIRST row whose first column matches:
    every orc sub-breed grows into the orc captain, and the dict keeps
    the FIRST occurrence (the orc itself is the first little form)."""
    orc = PM_NAMES.index("orc")
    hill = PM_NAMES.index("hill orc")
    captain = PM_NAMES.index("orc-captain")
    assert mondata.little_to_big(orc) == captain
    assert mondata.little_to_big(hill) == captain


# ------------------------------------------------------------
# same_race's growth-table walk (C: mondata.c 843-857)
# ------------------------------------------------------------


def test_same_race_growth_walk_is_live():
    """C 843-857: a same-mlet pair that is a genuine little/big pair
    matches through the walk; a same-mlet NON-growth pair does not.

    The WALK's own pin is the kitten/housecat pair (both S_FELINE, no
    earlier mlet arm): the neuter mutation that skips the walk FAILS
    this pin (the §4 masked-mutation rule -- the kobold pair is MASKED
    by C 795-798's S_KOBOLD mlet arm, which answers before the walk)."""
    kitten = _row("kitten")
    housecat = _row("housecat")
    assert mondata.same_race(kitten, housecat)  # the walk (one step up)
    ant = _row("giant ant")
    bee = _row("killer bee")
    assert not mondata.same_race(ant, bee)


# ------------------------------------------------------------
# grow_up (C: makemon.c 2050-2178)
# ------------------------------------------------------------


def test_grow_up_corpse_arm_grows_a_kobold_into_a_large_kobold():
    """C 2103-2105: the corpse arm (victim=None) spends rnd(8) and
    always levels up unless at the cap; C 2120: the level-up at the new
    form's mlevel CHAMs the row.  A kobold (row mlevel 0) at m_lev 1
    grows into a large kobold; the growth line (C 2133-2152) rides the
    event list (the in-sight fixture reads can_see)."""
    kobold = _mon("kobold", hp=8, max_hp=8, m_lev=1)
    w = _world(monsters=(kobold,))
    # the in-sight shape: vision_recalc + the hero's IN_SIGHT bit
    # (could_see is indexed [row][col] == [y][x]).  The port's _rnd is
    # `_rn2(rng, n) + 1` (makemon's standing adapter), so the preset is
    # the 0-BASED one: preset 4 answers C's rnd(8)=5 (the standing
    # SeqRng lesson, 0-based callers fed 0-based values).
    vision_recalc(w)
    x, y = kobold.pos
    w.vision.could_see[y][x] |= IN_SIGHT
    ptr, events = grow_up(w, kobold, None, SeqRng(4))
    assert ptr is _row("large kobold")
    assert kobold.mdata is ptr
    assert kobold.max_hp == 13  # 8 + rnd(8)=5
    assert kobold.hp == 13  # the cur_increase rides with it
    # C 2147-2151: the verb is the row's -- a humanoid form "becomes",
    # the rest "grows up into"; the kobold rows are humanoid, so the
    # pin reads the NEW NAME (the verb is C's own arm)
    assert any("large kobold" in t for t in _texts(events))


def test_grow_up_victim_arm_threshold_blocks_the_level():
    """C 2082-2111: the victim arm's hp_threshold is m_lev * 8; a
    monster BELOW the threshold gains hit points but NOT a level (C
    2110-2111's early return).  A kobold at m_lev 1 (threshold 8,
    max_hp 5) eats a victim's rnd(3): max_increase <= 3, so max_hp
    stays <= 8 -- no level, no form change."""
    kobold = _mon("kobold", hp=5, max_hp=5, m_lev=1)
    victim = _mon("goblin", pos=(9, 4), m_lev=2)
    w = _world(monsters=(kobold, victim))
    # presets: the victim arm's rnd(victim.m_lev + 1) = rnd(3) is fed
    # the 0-based preset 2 (the port's _rnd is `_rn2 + 1` -> C's
    # rnd(3)=3), then rn2(max_increase=3) is fed 0 -> max_hp 8, cur 0.
    # C 2110's `<=` RETURNS EARLY (8 <= 8): no level, no form change,
    # the sanity tail never runs (the hp stays 5).
    ptr, events = grow_up(w, kobold, victim, SeqRng(2, 0))
    assert ptr is _row("kobold")  # the SAME row -- no form change
    assert kobold.m_lev == 1  # no level gained (the early return)
    assert kobold.max_hp == 8  # 5 + rnd(3)=3 (the threshold cap)
    assert kobold.hp == 5  # cur_increase stayed 0 (the `> 1` gate)
    assert events == []


def test_grow_up_genocided_form_kills_the_grower():
    """C 2125-2132: a genocided growth form KILLS the grower (G_EXTINCT
    is allowed).  The kobold leader is genocided; the large kobold
    growing into it dies (the port's direct alive=False mark -- no
    forced-kill hook, the mstoning arm's precedent)."""
    large = _mon("large kobold", hp=8, max_hp=8, m_lev=1)
    w = _world(monsters=(large,))
    leader = PM_NAMES.index("kobold leader")
    w.mon_state.mvitals[leader].mvflags |= mondata.G_GENOD
    ptr, events = grow_up(w, large, None, SeqRng(5))
    assert ptr is None  # C's NULL (2132)
    assert not large.alive
    assert large.mdata is _row("kobold leader")  # C 2130's set_mon_data


def test_grow_up_dead_monster_is_a_no_op():
    """C 2059-2060: DEADMONSTER -- no growth, no draws (the empty
    SeqRng is the tripwire: any draw would raise)."""
    kobold = _mon("kobold", hp=0, max_hp=8, alive=False)
    w = _world(monsters=(kobold,))
    ptr, events = grow_up(w, kobold, None, SeqRng())
    assert ptr is None
    assert events == []
    assert kobold.max_hp == 8


# ------------------------------------------------------------
# the m_consume_obj mlevelgain arm (C: mon.c 1422 / 1432-1436)
# ------------------------------------------------------------


def test_m_consume_obj_wraith_corpse_grows_the_eater():
    """C 1422 + 1432-1436: a wraith corpse (mlevelgain) grows the
    eater through the corpse arm (victim=None).  A kobold at m_lev 1
    with a generous rnd(8) preset grows into a large kobold; the grow
    line rides the consume arm's event list (the Wave-144 producer
    lesson)."""
    kobold = _mon("kobold", hp=8, max_hp=8, m_lev=1)
    w = _world(monsters=(kobold,))
    # the in-sight shape (the grow line is C's canspotmon-gated, C
    # 2133): vision_recalc + the hero's IN_SIGHT bit, [row][col] ==
    # [y][x]
    vision_recalc(w)
    x, y = kobold.pos
    w.vision.could_see[y][x] |= IN_SIGHT
    corpse = _corpse(w, 1, "wraith", (8, 5))
    # the rnd(8) preset is 4 (the port's _rnd is `_rn2 + 1`, so
    # preset 4 answers C's rnd(8)=5); the sanity tail does not fire
    # (the large-kobold row's mlevel 1 floors lev_limit at 5)
    events, died = monmove._m_consume_obj(w, kobold, corpse, SeqRng(4))
    assert not died
    assert kobold.mdata is _row("large kobold")
    assert kobold.max_hp == 13  # 8 + rnd(8)=5
    # the grow line rides the consume arm's event list (the Wave-144
    # producer lesson); the verb is C's humanoid arm ("becomes")
    assert any("large kobold" in t for t in _texts(events))


def test_m_consume_obj_pet_at_the_level_cap_does_not_grow():
    """C 1433-1434's pet gate: a pet grows only below data->mlevel +
    15.  A pet large kobold (row mlevel 2) at m_lev 20 refuses the
    grow -- and the EMPTY SeqRng is the tripwire: the grow arm would
    spend rnd(8) and raise."""
    large = _mon("large kobold", hp=20, max_hp=20, m_lev=20, mtame=1)
    w = _world(monsters=(large,))
    corpse = _corpse(w, 1, "wraith", (8, 5))
    events, died = monmove._m_consume_obj(w, large, corpse, SeqRng())
    assert not died
    assert large.mdata is _row("large kobold")  # no form change
    assert large.max_hp == 20  # no rnd(8) was spent
