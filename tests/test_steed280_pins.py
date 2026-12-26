"""Wave 280 pins: the `steed` sweep (the groups 3-8 queue, PLAN-SKELETON).

Four arms closed (C ground truth, verified span by span):

- zap.c 4973-4975 (the `dobuzz` hero square): a mounted hero's steed
  takes the hit through `goto buzzmonst` (the `!rn2(3)` coin; no
  `mon_reflects` in the port).
- mhitm.c 520-523: an AT_ENGL attack never engulfs the hero's steed
  (strike = 0, no to-hit draw).
- read.c 1701 (`seffect_taming`): the hero's own square reads the
  steed as a candidate.
- read.c 1580-1597 (`seffect_remove_curse`): the steed's saddle is
  treated as part of the hero's inventory (confused: blessorcurse +
  bknown clear; unconfused: uncurse a cursed saddle).

The remaining `steed` rows stay named skips (domonnoise / sitting /
potionhit+dz / gold_detect / engulf display / gallop context).
"""

from __future__ import annotations

from core import zap
from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.objects_defs import ObjClass, W_SADDLE
from core.rules import run_effects
from core.types import Direction, Item, ObjectType, ZapEffect, you
from core.zap import ZapSpec
from core.zap import dobuzz
from conftest import SeqRng, make_hero, make_monster, make_world


def _pm(name: str) -> int:
    return PM_NAMES.index(name)


def _pony(name="pony", mtame=2, pos=(6, 4), **kw):
    """A pony carrying its table row, parked ON the hero's square (the
    port's steed convention, test_kick276's shape)."""
    ptr = MONS[_pm(name)]
    kw.setdefault("hp", 20)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=name.replace(" ", "_"),
        pos=pos,
        name=name,
        mdata=ptr,
        mnum=ptr.pmidx,
        mtame=mtame,
        **kw,
    )


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _damage(events):
    return [e for e in events if isinstance(e, DamageEvent)]


# ------------------------------------------------------------
# zap.c 4973-4975: the hero-square steed intercept
# ------------------------------------------------------------


def _beam_world(pony_hp=30):
    """Hero at (6, 4) riding a pony on the same square; a caster at
    (5, 4) fires a lightning beam east (range 1, so the beam reaches
    only the hero's square)."""
    pony = _pony(hp=pony_hp, max_hp=pony_hp, pos=(6, 4))
    hero = make_hero(pos=(6, 4), hp=30, usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    caster = make_monster(kind="goblin", pos=(5, 4), hp=30, max_hp=30)
    w.actors[caster.id] = caster
    return w, pony, caster


def test_steed_intercept_coin_hit_puts_the_beam_on_the_steed():
    """zap.c 4973: `!rn2(3)` (preset 0) + zap_hit (preset 2 = 18,
    3 - 18 < 7, hit): the steed takes the damage, the hero takes none,
    and the line is the monster hit line."""
    w, pony, caster = _beam_world()
    spec = ZapSpec(effect=ZapEffect.LIGHTNING, power=6, range=1)
    _value, events = run_effects(
        w,
        dobuzz(
            w,
            zap.bz_m_wand(zap.ZT_LIGHTNING),
            6,
            (5, 4),
            Direction.E,
            spec,
            SeqRng(0, 2, 2, 2, 2, 2, 2, 2, 1, 0, 0, 0),
            caster.id,
        ),
        SeqRng(),
    )
    assert pony.hp < 30
    assert w.hero.hp == 30
    assert any("hits the pony" in t for t in _texts(events))


def test_steed_intercept_coin_miss_keeps_the_beam_off_the_hero():
    """zap.c 4973: rn2(3) preset 1 (no intercept) -> the hero's own
    zap_hit (preset 2, hit) runs instead: the hero takes the damage,
    the steed none."""
    w, pony, caster = _beam_world()
    spec = ZapSpec(effect=ZapEffect.LIGHTNING, power=6, range=1)
    _value, events = run_effects(
        w,
        dobuzz(
            w,
            zap.bz_m_wand(zap.ZT_LIGHTNING),
            6,
            (5, 4),
            Direction.E,
            spec,
            SeqRng(1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1),
            caster.id,
        ),
        SeqRng(),
    )
    assert pony.hp == 30
    assert w.hero.hp < 30
    assert any("hits you" in t for t in _texts(events))


def test_steed_intercept_forcemiss_rolls_the_miss_line():
    """The intercept's zap_hit is still gated by `!forcemiss` (C 4886):
    with forcemiss the steed gets the miss line and no damage."""
    w, pony, caster = _beam_world()
    spec = ZapSpec(effect=ZapEffect.LIGHTNING, power=6, range=1)
    _value, events = run_effects(
        w,
        dobuzz(
            w,
            zap.bz_m_wand(zap.ZT_LIGHTNING),
            6,
            (5, 4),
            Direction.E,
            spec,
            SeqRng(0),
            caster.id,
            forcemiss=True,
        ),
        SeqRng(),
    )
    assert pony.hp == 30
    assert any("misses the pony" in t for t in _texts(events))


# ------------------------------------------------------------
# mhitm.c 520-523: the AT_ENGL steed block
# ------------------------------------------------------------


def _trapper(pos=(8, 4), **kw):
    """A trapper carrying its table row (test_mhitm's _mon shape)."""
    ptr = MONS[_pm("trapper")]
    kw.setdefault("hp", 30)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind="trapper",
        pos=pos,
        name="Trapper",
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def test_engulf_never_targets_the_hero_steed():
    """mhitm.c 518-521: `mdef == u.usteed` -> strike = 0: the arm
    `continue`s before the to-hit roll, so the engulf never happens
    and the steed is untouched (the empty SeqRng tripwire: any to-hit
    draw would exhaust it)."""
    from core import mhitm

    hero = make_hero(pos=(2, 2))
    w = make_world(hero=hero)
    trapper = _trapper(pos=(7, 4))
    pony = _pony(hp=30, max_hp=30, pos=(6, 4))
    w.actors[trapper.id] = trapper
    w.actors[pony.id] = pony
    you(hero).usteed = pony.id
    status, events = run_effects(
        w, mhitm.mattackm(w, trapper, pony, SeqRng()), SeqRng()
    )
    assert pony.hp == 30
    assert not any(
        "engulf" in t.lower() or "enclose" in t.lower() for t in _texts(events)
    )


# ------------------------------------------------------------
# read.c 1701: the taming (0, 0) steed candidate
# ------------------------------------------------------------


def test_taming_reads_the_steed_on_the_hero_square():
    """read.c 1700-1701: `m_at` never answers the hero, so the (0, 0)
    square falls back to u.usteed: a scroll of taming read while
    riding reaches the steed."""
    from core.tame import seffect_taming

    pony = _pony(hp=20, max_hp=20, pos=(6, 4))
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    scroll = Item(
        id="scroll_0",
        otype=ObjectType.SCROLL,
        name="scroll",
        otyp=int(O.SCR_TAMING),
        oclass=int(ObjClass.SCROLL),
        carrier="player",
    )
    events = seffect_taming(w, hero, scroll, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    # the steed was a candidate (the tail is the friendlier line, not
    # "Nothing interesting happens.")
    assert not any("Nothing interesting" in t for t in _texts(events))


# ------------------------------------------------------------
# read.c 1580-1597: the remove-curse saddle arm
# ------------------------------------------------------------


def _saddle_item(mon, **kw):
    return Item(
        id="saddle_0",
        otype=ObjectType.TOOL,
        name="saddle",
        otyp=int(O.SADDLE),
        oclass=int(ObjClass.TOOL),
        owornmask=W_SADDLE,
        carrier=mon.id,
        **kw,
    )


def test_remove_curse_uncurses_the_steeds_saddle():
    """read.c 1585-1596: an unconfused reading uncurse's a cursed
    saddle (the glow line is the display row)."""
    from core.scrolls import _seffect_remove_curse

    pony = _pony(hp=20, max_hp=20, pos=(6, 4))
    hero = make_hero(pos=(6, 4), usteed=pony.id)
    w = make_world(hero=hero, monsters=[pony])
    saddle = _saddle_item(pony, cursed=True, quan=1)
    pony.inventory.append(saddle)
    w.items[saddle.id] = saddle
    scroll = Item(
        id="scroll_0",
        otype=ObjectType.SCROLL,
        name="scroll",
        otyp=int(O.SCR_REMOVE_CURSE),
        oclass=int(ObjClass.SCROLL),
        carrier="player",
    )
    _seffect_remove_curse(w, hero, scroll, SeqRng())
    assert saddle.cursed is False
    assert saddle.blessed is False
