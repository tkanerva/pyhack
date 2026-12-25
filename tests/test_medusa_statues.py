"""Wave 197: the medusa level's scoreboard statues (mkmaze.c 649-685).

The pins: ``core.topten``'s three readers (``classmon``,
``get_rnd_toptenentry``, ``tt_oname``), ``mkobj.mk_tt_object`` (the
scoreboard statue with its ``rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1,
PM_ARCHEOLOGIST)`` fallback), and ``fixup_special``'s medusa arm on the
four medusa level programs (the MEASURED statue lists, the goodpos
skip, the ``rn2(2)`` pair, and the 100-try stone-resistance reroll).
"""

from __future__ import annotations

from typing import Any

import pytest

from conftest import make_world
from core import mkobj
from core import rnd as RND
from core import splev as S
from core import topten as TT
from core.des import Des
from core.dungeon import find_level, init_dungeons
from core.levels import medusa1, medusa2, medusa3, medusa4
from core.mkobj import CORPSTAT_FEMALE, CORPSTAT_MALE, mk_tt_object
from core.mondata_data import PM_HUMAN_MUMMY
from core.monst import PM_NAMES
from core.objects import O
from core.types import (
    DLevel,
    Map,
    Room,
    RoomType,
    TerrainType,
    Tile,
    TopTenEntry,
)

import core.place as PLACE

# ------------------------------------------------------------
# fixtures / stand-ins
# ------------------------------------------------------------


def _stone_map(width=80, height=21):
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return Map(tiles)


def _topo_world(seed=b"topo-probe"):
    """An 80x21 all-STONE world with the real topology, at the medusa
    level (the Wave-196 shape)."""
    w = make_world(map=_stone_map())
    init_dungeons(w, RND.Rng(seed))
    tl = find_level(w, "medusa")
    assert tl is not None
    w.uz = DLevel(dnum=tl.dnum, dlevel=tl.dlevel)
    return w


class _Logged:
    """A real Rng behind a draw log (the probe shape): every C draw goes
    to the inner Rng, the log records what it answered."""

    def __init__(self, seed: bytes = b"probe"):
        self.inner = RND.Rng(seed)
        self.log: list = []

    def rnd(self, x):
        v = self.inner.rnd(x)
        self.log.append(("rnd", x, v))
        return v

    def rn2(self, x):
        v = self.inner.rn2(x)
        self.log.append(("rn2", x, v))
        return v

    def rn1(self, x, y):
        v = self.inner.rn1(x, y)
        self.log.append(("rn1", x, y, v))
        return v

    def randint(self, a, b):
        return self.inner.randint(a, b)


class _Scripted:
    """A preset rng: each draw pops the next preset (a constant stand-in
    for the synthetic arm tests -- no real rng draws happen there)."""

    def __init__(self, rnd_value=1, rn2_value=0):
        self.rnd_value = rnd_value
        self.rn2_value = rn2_value
        self.calls: list = []

    def rnd(self, x):
        self.calls.append(("rnd", x))
        return self.rnd_value

    def rn2(self, x):
        self.calls.append(("rn2", x))
        return self.rn2_value

    def rn1(self, x, y):
        self.calls.append(("rn1", x, y))
        return y


class _FakeStatue:
    def __init__(self, corpsenm):
        self.corpsenm = corpsenm
        self.spe = 0


def _new_items(world, before: dict):
    return [i for k, i in world.items.items() if k not in before]


# ------------------------------------------------------------
# core.topten: classmon
# ------------------------------------------------------------


def test_classmon_answers_every_role_filecode():
    assert len(TT.ROLE_MNUMS) == 13
    for code, mnum in TT.ROLE_MNUMS:
        assert TT.classmon(code) == mnum
    # the filecodes are C's roles[] column, in C's roles[] order
    assert [c for c, _ in TT.ROLE_MNUMS] == [
        "Arc",
        "Bar",
        "Cav",
        "Hea",
        "Kni",
        "Mon",
        "Pri",
        "Rog",
        "Ran",
        "Sam",
        "Tou",
        "Val",
        "Wiz",
    ]
    assert TT.classmon("Wiz") == PM_NAMES.index("wizard")
    assert TT.classmon("Pri") == PM_NAMES.index("cleric")


def test_classmon_is_cs_three_char_strncmp():
    # C: !strncmp(plch, roles[i].filecode, ROLESZ) -- the first three
    # characters of the record's column decide
    assert TT.classmon("Arcxyz") == PM_NAMES.index("archeologist")
    # a column shorter than ROLESZ never matches (C's NUL comparison)
    assert TT.classmon("Ar") == PM_HUMAN_MUMMY
    assert TT.classmon("") == PM_HUMAN_MUMMY
    # C's 3.2.x former-Elf record + the impossible() fallback
    assert TT.classmon("E") == PM_NAMES.index("ranger")
    assert TT.classmon("xyz") == PM_HUMAN_MUMMY


# ------------------------------------------------------------
# core.topten: get_rnd_toptenentry
# ------------------------------------------------------------


def _entry(points=1, name="Jane", plrole="Val", plgend="F"):
    return TopTenEntry(points=points, name=name, plrole=plrole, plgend=plgend)


def test_get_rnd_toptenentry_empty_scoreboard_answers_none():
    w = make_world()
    assert w.toptens == []
    rng = _Scripted(rnd_value=7)
    assert TT.get_rnd_toptenentry(w, rng) is None
    # C draws the rank BEFORE reading: one rnd(tt_oname_maxrank)
    assert rng.calls == [("rnd", 10)]
    assert TT.TT_ONAME_MAXRANK == 10


def test_get_rnd_toptenentry_walks_to_the_rank():
    w = make_world()
    e0, e1, e2 = _entry(1, "one"), _entry(2, "two"), _entry(3, "three")
    w.toptens = [e0, e1, e2]
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=2)) is e1
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=3)) is e2


def test_get_rnd_toptenentry_rewinds_when_the_rank_is_past_the_end():
    # C: a zero answer with rank > 1 REWINDS and re-reads record 1
    w = make_world()
    e0, e1 = _entry(1, "one"), _entry(2, "two")
    w.toptens = [e0, e1]
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=9)) is e0
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=1)) is e0


def test_get_rnd_toptenentry_stops_at_a_zero_points_record():
    # a leading zero-points record is C's empty file: rank 1 -> NULL
    w = make_world()
    w.toptens = [_entry(0, "zero"), _entry(5, "five")]
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=1)) is None
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=2)) is None
    # a zero in the MIDDLE stops the walk; the rewind answers record 1
    w.toptens = [_entry(4, "four"), _entry(0, "zero"), _entry(5, "five")]
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=1)) is w.toptens[0]
    assert TT.get_rnd_toptenentry(w, _Scripted(rnd_value=3)) is w.toptens[0]


# ------------------------------------------------------------
# core.topten: tt_oname
# ------------------------------------------------------------


def test_tt_oname_answers_none_without_a_record():
    w = make_world()
    rng = _Scripted(rnd_value=3)
    # C: `if (!otmp) return NULL` BEFORE any draw
    assert TT.tt_oname(w, rng, None) is None
    assert rng.calls == []
    # an empty scoreboard: the one rnd(10) draw, then NULL
    item = mkobj.mksobj(w, RND.Rng(b"probe"), int(O.STATUE), False, False)
    before = item.corpsenm
    assert TT.tt_oname(w, rng, item) is None
    assert rng.calls == [("rnd", 10)]
    assert item.corpsenm == before


@pytest.mark.parametrize(
    "plrole,plgend,role,spe",
    [
        ("Val", "F", "valkyrie", CORPSTAT_FEMALE),
        ("Pri", "M", "cleric", CORPSTAT_MALE),
        ("Rog", "", "rogue", None),
    ],
)
def test_tt_oname_writes_the_role_and_the_gender(plrole, plgend, role, spe):
    w = make_world()
    w.toptens = [_entry(1, "Jane", plrole, plgend)]
    item = mkobj.mksobj(w, RND.Rng(b"probe"), int(O.STATUE), False, False)
    item.spe = 99
    got = TT.tt_oname(w, _Scripted(rnd_value=1), item)
    assert got is item
    assert item.corpsenm == PM_NAMES.index(role)
    assert item.spe == (99 if spe is None else spe)
    # C's oname(otmp, tt->name) is the named skip: the Item keeps its
    # type name (the port has no personal-name field)
    assert item.name == "statue"


# ------------------------------------------------------------
# mkobj.mk_tt_object (mkobj.c 2241-2263)
# ------------------------------------------------------------


def test_mk_tt_object_falls_back_to_a_random_player_type():
    w = make_world()
    rng: Any = _Logged(b"probe")
    item = mk_tt_object(w, rng, int(O.STATUE), (5, 5), 1)
    assert item.otyp == int(O.STATUE)
    assert item.pos == (5, 5)
    # C: rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1, PM_ARCHEOLOGIST) -- the
    # width is the 13 player types, the base the archeologist
    lo = PM_NAMES.index("archeologist")
    hi = PM_NAMES.index("wizard")
    rn1s = [e for e in rng.log if e[0] == "rn1"]
    assert rn1s[-1][:3] == ("rn1", hi - lo + 1, lo)
    assert item.corpsenm == rn1s[-1][3]
    assert lo <= item.corpsenm <= hi
    # a statue is built WITHOUT mksobj_init ("player statues never
    # contain books"): no contents
    assert item.contents == []


def test_mk_tt_object_statue_skips_mksobj_init_and_a_corpse_does_not(monkeypatch):
    w = make_world()
    seen: list = []
    real = mkobj.mksobj_at

    def wrap(world, rng, otyp, pos, lev, init=True, artif=False):
        seen.append((otyp, init, artif))
        return real(world, rng, otyp, pos, lev, init, artif)

    monkeypatch.setattr(mkobj, "mksobj_at", wrap)
    mk_tt_object(w, RND.Rng(b"probe"), int(O.STATUE), (5, 5), 1)
    mk_tt_object(w, RND.Rng(b"probe"), int(O.CORPSE), (6, 5), 1)
    assert seen == [(int(O.STATUE), False, False), (int(O.CORPSE), True, False)]


def test_mk_tt_object_uses_the_scoreboard_when_there_is_one():
    w = make_world()
    w.toptens = [_entry(9, "Jane", "Val", "F")]
    rng: Any = _Logged(b"probe")
    item = mk_tt_object(w, rng, int(O.STATUE), (5, 5), 1)
    assert item.corpsenm == PM_NAMES.index("valkyrie")
    assert item.spe == CORPSTAT_FEMALE
    # the rn1 fallback draw is NOT spent: tt_oname answered an object
    assert not [e for e in rng.log if e[0] == "rn1" and e[2] == 13]


# ------------------------------------------------------------
# fixup_special's medusa arm on the four level programs (MEASURED)
# ------------------------------------------------------------


def _run_medusa(module, seed: bytes = b"probe"):
    """Build the medusa program on the topology world, then run the
    fixup_special arm: returns (world, the statues the arm added)."""
    w = _topo_world()
    rng = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    module.build(des)
    before = dict(w.items)
    S.fixup_special(w, w.map, rng)
    return w, _new_items(w, before)


def _shape(item):
    return (item.pos, PM_NAMES[item.corpsenm], item.spe)


def test_medusa_arm_measured_medusa1():
    """The first room is the arrival room (38,10)-(44,11); rnd(4) is 2
    on this seed, both land inside it, and the trailing pair is the
    mkcorpstat arm (spe 0 = CORPSTAT_NONE) at the ogre leader."""
    w, new = _run_medusa(medusa1)
    r = w.map.rooms[0]
    assert (r.lx, r.ly, r.hx, r.hy) == (38, 10, 44, 11)
    assert [_shape(i) for i in new] == [
        ((41, 11), "wizard", CORPSTAT_MALE),
        ((40, 11), "healer", CORPSTAT_FEMALE),
        ((41, 11), "ogre leader", 0),
    ]
    # every statue the LOOP placed is inside the first room
    for item in new[:2]:
        assert r.lx <= item.pos[0] <= r.hx and r.ly <= item.pos[1] <= r.hy


def test_medusa_arm_measured_medusa3():
    """rnd(4) is 4 here: four scoreboard statues, three of them on the
    same square (goodpos tests the terrain, not the floor objects)."""
    _w, new = _run_medusa(medusa3)
    assert [_shape(i) for i in new] == [
        ((54, 17), "knight", CORPSTAT_MALE),
        ((54, 17), "rogue", CORPSTAT_FEMALE),
        ((54, 17), "barbarian", CORPSTAT_FEMALE),
        ((52, 15), "ranger", CORPSTAT_MALE),
        ((52, 16), "ice troll", 0),
    ]


def test_medusa_arm_measured_medusa4_both_arms_are_mk_tt_object():
    """This seed rolls rn2(2) == 1: the trailing pair is a scoreboard
    statue too (no spe-0 mkcorpstat in the list)."""
    _w, new = _run_medusa(medusa4)
    assert [_shape(i) for i in new] == [
        ((16, 3), "tourist", 3),
        ((19, 4), "cleric", CORPSTAT_FEMALE),
        ((16, 4), "healer", CORPSTAT_MALE),
    ]


def test_medusa_arm_measured_medusa2_goodpos_skips_the_loop():
    """The irregular first room's random squares: the rnd(4) count is 5
    here and the trailing rn2(2) pair is the mkcorpstat arm (spe 0).

    Wave 201 re-grounded: the long-worm tail draws (makemon.c
    1405-1409) shifted the level's draw stream, so the measured count
    is no longer the zero-loop case.

    Wave 258 re-grounded: the mimic disguise (set_mimic_sym, C
    makemon.c 1303-1306) now runs for EVERY S_MIMIC the level makes --
    medusa2's random monster picks include mimic-class rolls whose
    disguise draws shifted the stream again.

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the stream a third time -- the rnd(4) statue count is 1 here and
    the trailing rn2(2) pair is the mkcorpstat arm (spe 0); the one
    statue below is the MEASURED value on the new stream."""
    _w, new = _run_medusa(medusa2)
    assert [_shape(i) for i in new] == [((75, 17), "rothe", 0)]


def test_medusa_arm_is_the_medusa_levels_only():
    # a stronghold-level world gets no statue from the identity chain
    w = make_world(map=_stone_map(40, 20))
    init_dungeons(w, RND.Rng(b"topo-probe"))
    tl = find_level(w, "castle")
    assert tl is not None
    w.uz = DLevel(dnum=tl.dnum, dlevel=tl.dlevel)
    w.map.rooms.append(Room(2, 2, 4, 3, RoomType.OROOM))
    before = dict(w.items)
    S.fixup_special(w, w.map, _Scripted())
    assert _new_items(w, before) == []


# ------------------------------------------------------------
# the arm's structure: the rnd(4) count, the trailing rn2(2) pair,
# and the 100-try stone-resistance reroll (synthetic)
# ------------------------------------------------------------


def _arm_world():
    """A tiny medusa-level world with ONE room (2,2)-(4,3)."""
    w = _topo_world()
    w.map = Map([[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)])
    w.map.rooms.append(Room(2, 2, 4, 3, RoomType.OROOM))
    return w


@pytest.fixture
def arm(monkeypatch):
    """Record the arm's calls and return fit dummy statues (no rng tail)."""
    fit = _FakeStatue(PM_NAMES.index("archeologist"))
    calls: list = []

    def fake_tt(world, rng, otyp, pos, lev=None):
        calls.append(("tt", pos))
        return _FakeStatue(fit.corpsenm)

    def fake_corp(world, rng, otyp, mon=None, ptr=None, pos=(0, 0), lev=None, **kw):
        calls.append(("corp", pos))
        return _FakeStatue(fit.corpsenm)

    def fake_set(world, item, mndx):
        calls.append(("set_corpsenm", mndx))
        item.corpsenm = mndx

    def fake_rndmonnum(world, rng):
        calls.append(("rndmonnum",))
        return PM_NAMES.index("archeologist")

    monkeypatch.setattr(mkobj, "mk_tt_object", fake_tt)
    monkeypatch.setattr(mkobj, "mkcorpstat", fake_corp)
    monkeypatch.setattr(mkobj, "set_corpsenm", fake_set)
    monkeypatch.setattr(mkobj, "rndmonnum", fake_rndmonnum)
    return calls


def test_medusa_arm_runs_rnd4_tries_and_one_trailing_pair(arm):
    w = _arm_world()
    rng = _Scripted(rnd_value=3, rn2_value=0)  # rnd(4) -> 3, rn2(2) -> 0
    S._medusa_statues(w, w.map, rng)
    assert ("rnd", 4) in rng.calls
    tt = [c for c in arm if c[0] == "tt"]
    corp = [c for c in arm if c[0] == "corp"]
    assert len(tt) == 3  # the rnd(4) == 3 loop iterations
    assert corp == [("corp", (2, 2))]  # rn2(2) == 0 -> the mkcorpstat arm
    assert not [c for c in arm if c[0] == "set_corpsenm"]


def test_medusa_arm_rn2_chooses_the_scoreboard_statue(arm):
    w = _arm_world()
    rng = _Scripted(rnd_value=1, rn2_value=1)  # one try, rn2(2) -> 1
    S._medusa_statues(w, w.map, rng)
    tt = [c for c in arm if c[0] == "tt"]
    assert len(tt) == 2  # the loop's one + the trailing scoreboard statue
    assert not [c for c in arm if c[0] == "corp"]


@pytest.mark.parametrize(
    "species,rerolls",
    [
        ("archeologist", 0),  # an ordinary species is a fine statue
        ("iron golem", 99),  # poly_when_stoned: a golem would turn to stone
        ("cockatrice", 99),  # pm_resistance(..., MR_STONE)
    ],
)
def test_medusa_arm_rerolls_an_unfit_subject_99_times(
    arm, monkeypatch, species, rerolls
):
    """C's ``while (++tryct2 < 100 && ...)``: the increment is in the
    condition, so the body runs at most 99 times."""
    w = _arm_world()
    bad = PM_NAMES.index(species)

    def fake_tt(world, rng, otyp, pos, lev=None):
        return _FakeStatue(bad)

    monkeypatch.setattr(mkobj, "mk_tt_object", fake_tt)
    # the reroll writes neither the subject nor stops the loop: the
    # subject stays unfit for all 99 tries
    monkeypatch.setattr(
        mkobj,
        "set_corpsenm",
        lambda world, item, mndx: arm.append(("set_corpsenm", mndx)),
    )
    # the trailing mkcorpstat answers a FIT statue, so the first loop's
    # count is this pin's
    monkeypatch.setattr(
        mkobj,
        "mkcorpstat",
        lambda *a, **k: _FakeStatue(PM_NAMES.index("archeologist")),
    )
    rng = _Scripted(rnd_value=1, rn2_value=0)
    S._medusa_statues(w, w.map, rng)
    sets = [c for c in arm if c[0] == "set_corpsenm"]
    assert len(sets) == rerolls
    assert len([c for c in arm if c[0] == "rndmonnum"]) == rerolls


def test_medusa_arm_rerolls_the_trailing_pair_too(arm, monkeypatch):
    """C's second loop (``if (otmp) { tryct = 0; while (++tryct < 100 &&
    ...) }``) is the same 99-try bound as the first, on the trailing
    pair."""
    w = _arm_world()
    bad = PM_NAMES.index("iron golem")
    monkeypatch.setattr(
        mkobj,
        "mk_tt_object",
        lambda *a, **k: _FakeStatue(PM_NAMES.index("archeologist")),
    )
    monkeypatch.setattr(mkobj, "mkcorpstat", lambda *a, **k: _FakeStatue(bad))
    monkeypatch.setattr(
        mkobj,
        "set_corpsenm",
        lambda world, item, mndx: arm.append(("set_corpsenm", mndx)),
    )
    rng = _Scripted(rnd_value=1, rn2_value=0)  # one try; rn2(2) -> mkcorpstat
    S._medusa_statues(w, w.map, rng)
    assert len([c for c in arm if c[0] == "set_corpsenm"]) == 99


def test_medusa_arm_asks_goodpos_before_placing(arm, monkeypatch):
    w = _arm_world()
    asked: list = []

    def fake_goodpos(world, rng, map_, lev, pos, mdat=None, gpflags=0):
        asked.append(pos)
        return False

    monkeypatch.setattr(PLACE, "goodpos", fake_goodpos)
    rng = _Scripted(rnd_value=2, rn2_value=1)  # two tries, trailing tt
    S._medusa_statues(w, w.map, rng)
    assert asked == [(2, 2), (2, 2)]  # somex / somey at the room's low corner
    # the loop placed nothing; only the trailing pair is here
    assert [c for c in arm if c[0] == "tt"] == [("tt", (2, 2))]
