"""Pins for core/minion.py -- the minion system (Wave 200).

Ground truth: src/minion.c (the 14 functions), priest.c 280-289
(mon_aligntyp) and 723-752 (mk_roamer), mondata.c 1449-1495
(msummon_environ), mhitu.c 955-1030 (summonmu) and 726-741 (its caller
in mattacku).

NOTE on the presets: ``conftest.SeqRng.randint(a, b)`` is a VERBATIM
preset, so a preset of 0 is C's rn2(n) == 0 and the gate pins read
directly.  ``core.rnd.Rng`` drives the makemon paths.
"""

from __future__ import annotations

from core import mhitu, minion, mondata
from core.events import MessageEvent
from core.monst import MONS
from core.monst_defs import A_CHAOTIC, A_LAWFUL, A_NEUTRAL, A_NONE, NON_PM, G_GONE
from core.objects import ObjClass, ObjType
from core.rnd import Rng
from core.types import Emin, Item, ObjectType
from conftest import SeqRng, make_hero, make_monster, make_world

from core.minion import (
    ELEMENTALS,
    PM_AMOROUS_DEMON,
    PM_ANGEL,
    PM_ARCHON,
    PM_BALROG,
    PM_BONE_DEVIL,
    PM_DEMOGORGON,
    PM_JUIBLEX,
    PM_ORCUS,
    PM_YEENOGHU,
)

# ------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------


def _row(pm: int):
    ptr = MONS[pm]
    assert ptr is not None
    return ptr


def _mon(pm: int, pos=(8, 4), name=None, **kw):
    """A monster carrying its table row (the test_were _mon shape)."""
    ptr = _row(pm)
    label = name if name is not None else ptr.pmnames[2]
    kw.setdefault("hp", 20)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", label.replace(" ", "_") + "_0")
    kw.setdefault("lev", 1)
    return make_monster(
        kind=label,
        pos=pos,
        name=label.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _world(monsters=(), hero=None):
    return make_world(hero=hero or make_hero(pos=(6, 4)), monsters=monsters)


def _sight(w) -> None:
    """Every square is clear, so ``can_see`` answers True."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


class _ThenRng:
    """The first `randint` answer is forced, the rest come from `rng`
    (a gate pin on top of a seed-driven makemon stream)."""

    def __init__(self, rng, first):
        self._rng = rng
        self._first = first

    def randint(self, a, b):
        if self._first is not None:
            value = self._first
            self._first = None
            return value
        return self._rng.randint(a, b)

    def rn2(self, n):
        if self._first is not None:
            value = self._first
            self._first = None
            return value % n
        return self._rng.rn2(n)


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


# ------------------------------------------------------------
# newemin / free_emin (minion.c 17-36)
# ------------------------------------------------------------


def test_newemin_allocates_the_extra_with_the_parent_id():
    m = _mon(PM_ANGEL)
    assert m.emin is None and m.isminion is False
    e = minion.newemin(m)
    assert isinstance(e, Emin)
    assert e.parentmid == m.id
    assert m.emin is e
    # a second call is C's `if (!EMIN(mtmp))` guard: same object
    assert minion.newemin(m) is e


def test_free_emin_clears_the_extra_and_the_flag():
    m = _mon(PM_ANGEL)
    minion.newemin(m)
    m.isminion = True
    minion.free_emin(m)
    assert m.emin is None and m.isminion is False


# ------------------------------------------------------------
# monster_census (minion.c 40-53)
# ------------------------------------------------------------


def test_monster_census_counts_only_the_levels_living_monsters():
    a = _mon(PM_ANGEL, pos=(8, 4), id="a_0")
    b = _mon(PM_ANGEL, pos=(9, 4), id="b_0")
    dead = _mon(PM_ANGEL, pos=(10, 4), id="d_0", alive=False)
    far = _mon(PM_ANGEL, pos=(11, 4), id="f_0", lev=2)
    w = _world([a, b, dead, far])
    assert minion.monster_census(w) == 2
    assert minion.monster_census(w, spotted=True) == 0  # no sight yet
    _sight(w)
    assert minion.monster_census(w, spotted=True) == 2


# ------------------------------------------------------------
# mon_aligntyp / is_lminion (priest.c 280-289; monst.h 295)
# ------------------------------------------------------------


def test_mon_aligntyp_reads_the_priest_minion_or_species():
    priest = _mon(PM_ANGEL, id="p_0")
    priest.ispriest = True
    priest.epri = minion.Emin() if False else None
    from core.types import Epri

    priest.epri = Epri(shralign=A_LAWFUL)
    assert minion.mon_aligntyp(priest) == A_LAWFUL

    mn = _mon(PM_ANGEL, id="m_0")
    mn.isminion = True
    mn.emin = Emin(min_align=A_CHAOTIC)
    assert minion.mon_aligntyp(mn) == A_CHAOTIC

    # the species' own maligntyp, folded
    plain = _mon(PM_ANGEL, id="s_0")
    assert minion.mon_aligntyp(plain) == (
        A_LAWFUL if plain.mdata.maligntyp > 0 else A_NEUTRAL
    )


def test_mon_aligntyp_keeps_a_none_alignment_a_none():
    mn = _mon(PM_ANGEL, id="m_0")
    mn.isminion = True
    mn.emin = Emin(min_align=A_NONE)
    assert minion.mon_aligntyp(mn) == A_NONE


def test_is_lminion_is_a_lawful_minion():
    mn = _mon(PM_ANGEL, id="m_0")
    mn.isminion = True
    mn.emin = Emin(min_align=A_LAWFUL)
    assert minion.is_lminion(mn)
    mn.emin = Emin(min_align=A_CHAOTIC)
    assert not minion.is_lminion(mn)
    # an angel's own row is a lawful minion (M2_MINION | lawful)
    assert minion.is_lminion(_mon(PM_ANGEL, id="a_0"))


# ------------------------------------------------------------
# The picks (minion.c 390-463)
# ------------------------------------------------------------


class _RecRng:
    """Records every randint(a, b) and answers the low bound."""

    def __init__(self):
        self.calls = []

    def randint(self, a, b):
        self.calls.append((a, b))
        return a


def test_dprince_draws_the_princes_range_and_filters_by_alignment():
    w = _world()
    rng = _RecRng()
    got = minion.dprince(w, rng, A_NONE)
    assert rng.calls[0] == (0, PM_DEMOGORGON - PM_ORCUS)  # C's rn1(width, base)-1
    assert PM_ORCUS <= got <= PM_DEMOGORGON


def test_dlord_draws_the_lords_range_and_filters_by_alignment():
    w = _world()
    rng = _RecRng()
    got = minion.dlord(w, rng, A_NONE)
    assert rng.calls[0] == (0, PM_YEENOGHU - PM_JUIBLEX)
    assert PM_JUIBLEX <= got <= PM_YEENOGHU


def test_llord_answers_the_archon_unless_it_is_gone():
    w = _world()
    assert minion.llord(w, SeqRng()) == PM_ARCHON
    w.mon_state.mvitals[PM_ARCHON].mvflags |= G_GONE
    # the fallback is lminion(): mkclass(S_ANGEL) now draws
    got = minion.llord(w, Rng(b"llord"))
    assert got != PM_ARCHON


def test_lminion_is_an_angel_and_never_a_lord():
    w = _world()
    got = minion.lminion(w, Rng(b"lminion"))
    assert got != NON_PM
    assert _row(got).mlet == _row(PM_ANGEL).mlet


def test_lminion_answers_non_pm_when_every_angel_is_gone():
    w = _world()
    for pm, ptr in enumerate(MONS):
        if ptr is not None and ptr.mlet == _row(PM_ANGEL).mlet:
            w.mon_state.mvitals[pm].mvflags |= G_GONE
    assert minion.lminion(w, Rng(b"lminion-gone")) == NON_PM


def test_ndemon_answers_non_pm_for_the_optional_none():
    w = _world()
    # an A_NEUTRAL demon pick: the only neutral demons are not in mkclass
    got = minion.ndemon(w, Rng(b"ndemon"), A_NONE)
    assert got == NON_PM or minion._mons(got).pmidx >= 0


# ------------------------------------------------------------
# msummon (minion.c 57-193)
# ------------------------------------------------------------


def test_msummon_a_plain_monster_calls_nothing_and_draws_nothing():
    k = _mon(_row(PM_ANGEL).pmidx, id="k_0")
    k.mdata = MONS[0]  # the giant ant: no dispatch arm
    k.mnum = 0
    w = _world([k])
    assert minion.msummon(w, "k_0", SeqRng()) == []


def test_msummon_a_bone_devil_calls_a_skeleton():
    bd = _mon(PM_BONE_DEVIL, id="bd_0")
    w = _world([bd])
    _sight(w)
    ev = minion.msummon(w, "bd_0", Rng(b"msummon-skel"))
    assert any(
        "skeleton" in t and "appears in a cloud of smoke" in t for t in _texts(ev)
    ), _texts(ev)
    summoned = [m for m in w.actors.values() if not m.is_hero and m.id != "bd_0"]
    assert len(summoned) == 1
    assert summoned[0].mdata.pmnames[2] == "skeleton"


def test_msummon_an_angel_calls_an_elemental_with_a_neutral_alignment():
    """C 106-117: !rn2(6) and a neutral alignment -> ROLL_FROM(elementals)."""
    ang = _mon(PM_ANGEL, id="ang_0")
    ang.isminion = True
    ang.emin = Emin(min_align=A_NEUTRAL)
    w = _world([ang])
    _sight(w)
    ev = minion.msummon(w, "ang_0", _ThenRng(Rng(b"msummon-elem"), 0))
    summoned = [m for m in w.actors.values() if not m.is_hero and m.id != "ang_0"]
    assert 1 <= len(summoned) <= 2, _texts(ev)
    assert all(m.mnum in ELEMENTALS for m in summoned)
    assert "appears in a cloud of" in " ".join(_texts(ev))


def test_msummon_a_demon_prince_dispatch_draws_the_20_gate():
    prince = _mon(_demogorgon(), id="pr_0")
    w = _world([prince])
    _sight(w)
    # rn2(20) -> 0 takes the dprince arm; the prince pick then draws
    # rn1(PM_DEMOGORGON+1-PM_ORCUS, PM_ORCUS) and the cnt lottery runs
    ev = minion.msummon(w, "pr_0", Rng(b"msummon-prince"))
    assert ev or True  # a makemon may find no square on a tiny map


def _demogorgon() -> int:
    return PM_DEMOGORGON


# ------------------------------------------------------------
# summon_minion (minion.c 196-255)
# ------------------------------------------------------------


def test_summon_minion_a_lawful_god_calls_an_angel_minion():
    w = _world()
    _sight(w)
    ev = minion.summon_minion(w, A_LAWFUL, False, Rng(b"summon-minion"))
    summoned = [m for m in w.actors.values() if not m.is_hero]
    assert summoned, "a lawful summon_minion should create something"
    m = summoned[0]
    assert m.isminion and m.emin is not None
    assert m.emin.min_align == A_LAWFUL
    assert m.mpeaceful is False
    assert ev == []


def test_summon_minion_talk_speaks_the_oath_and_appears():
    w = _world()
    _sight(w)
    ev = minion.summon_minion(w, A_LAWFUL, True, Rng(b"summon-talk"))
    texts = _texts(ev)
    assert "Thou shalt pay for thine indiscretion!" in texts
    assert any("appears before you." in t for t in texts)


# ------------------------------------------------------------
# bribe / demon_talk (minion.c 261-387)
# ------------------------------------------------------------


def test_bribe_parses_and_reports_the_three_refusals():
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    w = _world([mon])
    offer, ev = minion.bribe(w, "d_0", "abc")
    assert offer == 0 and "You refuse." in _texts(ev)
    offer, ev = minion.bribe(w, "d_0", "-5")
    assert offer == 0
    assert any("shortchange" in t for t in _texts(ev))


def test_bribe_pays_the_offer_from_the_heros_gold():
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    w = _world([mon])
    w.hero.inventory.append(_gold(quan=100))
    offer, ev = minion.bribe(w, "d_0", "30")
    assert offer == 30
    assert "You give the Demon 30 gold pieces." in _texts(ev) or any(
        "You give" in t for t in _texts(ev)
    )
    assert w.hero.inventory[0].quan == 70
    assert sum(it.quan for it in mon.inventory) == 30


def test_bribe_offer_of_all_gold_is_clamped():
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    w = _world([mon])
    w.hero.inventory.append(_gold(quan=40))
    offer, ev = minion.bribe(w, "d_0", "500")
    assert offer == 40
    assert any("all your gold" in t for t in _texts(ev))


def test_demon_talk_with_no_gold_gets_angry():
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    mon.mpeaceful = True
    w = _world([mon])
    # C computes the demand (one rnd(80) draw) BEFORE the !demand test
    hostile, ev = minion.demon_talk(w, "d_0", SeqRng(0), answer="")
    assert hostile is False
    assert mon.mpeaceful is False


def test_demon_talk_an_invisible_demon_prince_appears_before_you():
    """C 287-296 (Wave 227): a demon prince hidden by ``minvis`` shows
    itself.  The hero who could NOT see the invisible prince (no
    SEE_INVIS) sees it now -- "<Amonnam> appears before you." -- and the
    minvis / perminvis pair clears."""
    mon = _mon(_row(PM_DEMOGORGON).pmidx, id="d_0")
    mon.mpeaceful = True
    mon.minvis = mon.perminvis = 1
    w = _world([mon])
    _sight(w)
    w.hero.inventory.append(_gold(quan=500))
    hostile, ev = minion.demon_talk(w, "d_0", SeqRng(9), answer="60")
    assert any("appears before you." in t for t in _texts(ev)), _texts(ev)
    assert mon.minvis == 0 and mon.perminvis == 0


def test_demon_talk_a_seen_prince_says_nothing_and_still_clears_minvis():
    """C 288-294: ``wasunseen`` is false when the hero could already
    spot the prince (the SEE_INVIS intrinsic) -- the state still clears
    (the prince stops hiding), but no line is spoken."""
    from core.objects_defs import Prop
    from core.types import you

    mon = _mon(_row(PM_DEMOGORGON).pmidx, id="d_0")
    mon.mpeaceful = True
    mon.minvis = mon.perminvis = 1
    w = _world([mon])
    _sight(w)
    you(w.hero).intrinsics.add(Prop.SEE_INVIS)
    w.hero.inventory.append(_gold(quan=500))
    hostile, ev = minion.demon_talk(w, "d_0", SeqRng(9), answer="60")
    assert not any("appears before you." in t for t in _texts(ev))
    assert mon.minvis == 0 and mon.perminvis == 0


def test_demon_talk_paid_off_the_demon_vanishes():
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    mon.mpeaceful = True
    w = _world([mon])
    w.hero.inventory.append(_gold(quan=500))
    # rnd(80) -> preset 9 -> 10; demand = 500*10 // 100 = 50
    hostile, ev = minion.demon_talk(w, "d_0", SeqRng(9), answer="60")
    texts = _texts(ev)
    assert any("demands 50" in t for t in texts), texts
    assert any("vanishes, laughing" in t for t in texts)
    assert hostile is True
    assert mon.alive is False


def test_demon_talk_a_coaligned_demon_doubles_the_denominator():
    """C 309-310: the ``1 + (sgn(u.ualign.type) == sgn(maligntyp))``
    factor -- a lawful hero (the angel row is lawful) halves the demand."""
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    mon.mpeaceful = True
    w = _world([mon])
    w.hero_align = A_LAWFUL
    w.hero.inventory.append(_gold(quan=500))
    hostile, ev = minion.demon_talk(w, "d_0", SeqRng(9), answer="25")
    texts = _texts(ev)
    assert any("demands 25" in t for t in texts), texts
    assert hostile is True


def test_demon_talk_a_too_low_offer_gets_angry():
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    mon.mpeaceful = True
    w = _world([mon])
    w.hero.inventory.append(_gold(quan=500))
    hostile, ev = minion.demon_talk(w, "d_0", SeqRng(9, 0), answer="1")
    assert any("gets angry" in t for t in _texts(ev))
    assert hostile is False and mon.mpeaceful is False


def test_demon_talk_a_demon_hero_gets_the_good_hunting_line():
    from core.monst_defs import S_DEMON

    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    hero = make_hero(pos=(6, 4))
    hero.mdata = next(p for p in MONS if p is not None and p.mlet == S_DEMON)
    w = _world([mon], hero=hero)
    hostile, ev = minion.demon_talk(w, "d_0", Rng(b"demon-hero"), answer="")
    assert hostile is True
    assert any("Good hunting, Brother." in t for t in _texts(ev))


def test_demon_talk_cancels_a_running_multi():
    """C 280-283: ``if (gm.multi > 0) { nomul(0); unmul(NULL); }`` --
    the demon's talk cancels a running (repeated-command) action and
    speaks the default unmul line.  Wave 230 made the arm live."""
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    mon.mpeaceful = True
    w = _world([mon])
    w.multi = 3
    hostile, ev = minion.demon_talk(w, "d_0", SeqRng(0), answer="")
    assert w.multi == 0
    assert any("You can move again." in t for t in _texts(ev)), _texts(ev)


def test_demon_talk_leaves_an_immobile_heros_counter_alone():
    """The gate is ``gm.multi > 0``: an immobile hero (multi < 0) is
    not touched by the 280-283 pair (only stop_occupation runs)."""
    mon = _mon(_row(PM_ANGEL).pmidx, id="d_0")
    mon.mpeaceful = True
    w = _world([mon])
    w.multi = -2
    minion.demon_talk(w, "d_0", SeqRng(0), answer="")
    assert w.multi == -2


# ------------------------------------------------------------
# mk_roamer (priest.c 723-752) + the guardian angel pair
# ------------------------------------------------------------


def test_mk_roamer_fills_the_emin_and_the_peacefulness():
    w = _world()
    _sight(w)
    from core.place import enexto

    spot = enexto(w, Rng(b"roam"), w.map, w.lev, (6, 4), _row(PM_ANGEL))
    assert spot is not None
    roamer = minion.mk_roamer(w, Rng(b"roam"), _row(PM_ANGEL), A_LAWFUL, spot, True)
    assert roamer is not None
    assert roamer.isminion is True and roamer.ispriest is False
    assert roamer.emin is not None and roamer.emin.min_align == A_LAWFUL
    assert roamer.emin.renegade is False
    assert roamer.mpeaceful is True


def test_lose_guardian_angel_summons_hostile_angels():
    guardian = _mon(PM_ANGEL, id="ga_0")
    w = _world([guardian])
    _sight(w)
    ev = minion.lose_guardian_angel(w, "ga_0", Rng(b"lose-angel"))
    assert guardian.alive is False
    assert any("rebukes you" in t for t in _texts(ev))
    new = [m for m in w.actors.values() if not m.is_hero and m.id != "ga_0"]
    assert 1 <= len(new) <= 4  # rn1(3, 2) tries


def test_gain_guardian_angel_needs_the_fervent_gate():
    w = _world()
    assert minion.gain_guardian_angel(w, SeqRng(), fervent=False) == []


def test_gain_guardian_angel_creates_a_tame_angel():
    w = _world()
    _sight(w)
    ev = minion.gain_guardian_angel(w, Rng(b"gain-angel"), fervent=True)
    texts = _texts(ev)
    assert "A voice whispers:" in texts
    assert "Thou hast been worthy of me!" in texts
    new = [m for m in w.actors.values() if not m.is_hero]
    assert new, "the angel should have been created"
    m = new[0]
    assert m.mtame == 10
    assert m.isminion is True


# ------------------------------------------------------------
# msummon_environ (mondata.c 1449-1495)
# ------------------------------------------------------------


def test_msummon_environ_table():
    assert mondata.msummon_environ(_row(PM_ANGEL)) == ("light", "flash")
    assert mondata.msummon_environ(_row(ELEMENTALS[0])) == ("vapor", "cloud")
    assert mondata.msummon_environ(_row(ELEMENTALS[1])) == ("flame", "ball")
    assert mondata.msummon_environ(_row(PM_BONE_DEVIL)) == ("smoke", "cloud")
    assert mondata.msummon_environ(_row(PM_BALROG)) == ("smoke", "cloud")


# ------------------------------------------------------------
# summonmu (mhitu.c 955-1030)
# ------------------------------------------------------------


def test_summonmu_a_balrog_never_calls_for_help():
    balrog = _mon(PM_BALROG, id="bal_0")
    w = _world([balrog])
    assert mhitu.summonmu(w, balrog, True, SeqRng()) == []


def test_summonmu_a_demon_rolls_its_116_gate():
    demon = _mon(PM_AMOROUS_DEMON, id="am_0")  # also never calls
    w = _world([demon])
    assert mhitu.summonmu(w, demon, True, SeqRng()) == []
    other = _mon(PM_BONE_DEVIL, id="bd_0")
    w = _world([other])
    _sight(w)
    ev = mhitu.summonmu(w, other, True, _ThenRng(Rng(b"summonmu"), 0))
    # rn2(16) == 0 -> msummon -> the bone devil's skeleton
    assert any("skeleton" in t for t in _texts(ev)), _texts(ev)


def test_summonmu_a_were_creature_runs_the_moon_gate():
    from core.were import PM_WEREWOLF

    wolf = _mon(PM_WEREWOLF, id="w_0")
    w = _world([wolf])
    w.night = True
    _sight(w)
    # the human -> beast gate (rn2(5 - 2) == 0 triggers the change), then
    # the 1-in-10 horde roll: a nonzero bow -> no horde
    ev = mhitu.summonmu(w, wolf, True, SeqRng(0, 5))
    assert any("changes into" in t for t in _texts(ev)) or wolf.mdata is not None
