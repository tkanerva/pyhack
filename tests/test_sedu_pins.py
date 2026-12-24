"""Wave 248: the seduction-arm family (``core.adarms._ad_sedu`` +
``_ad_ssex``, uhitm.c 4622-4779) over the NEW ``core.traps.mselftouch``
(trap.c 3916-3936) and the ``core.mthrowu.possibly_unwield`` /
``mwepgone`` (weapon.c 746-795 / 938-946).

Every arm pin drives ``mhitm_adtyping`` through the bare ``_adtyping``
/ ``_adtyping_hero`` drivers (tests/test_sgld_pins.py's shape,
re-implemented here so the ledger pin lives beside the arm's test
module).  The mhitm half is the wave (the uhitm / mhitu halves are the
``steal()``-machinery skips -- they only zero the damage).
"""

from dataclasses import replace

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.adarms import HitmonData, mhitm_adtyping
from core.events import MessageEvent
from core.monst import AD_SEDU, AD_SSEX, AD_SITM, AT_CLAW, Attack
from core.objects import OBJECTS, ObjClass, ObjType, W_SADDLE, W_WEP
from core.types import Item, Monster, ObjectType, you


class FixedRng:
    """An rng that answers every draw with one preset value (the
    draw-fragile statue / dismount paths only care THAT they draw)."""

    def __init__(self, value=0):
        self.value = value
        self.draws = 0

    def _draw(self):
        self.draws += 1
        return self.value

    def randint(self, a, b):
        return self.value

    def rn1(self, a, b):
        return self._draw()

    def rn2(self, n):
        return self._draw() % n

    def rne(self, a, b):
        return self._draw()

    def choice(self, seq):
        return seq[0]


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


def _item(name="something", otyp=0, carrier=None, **kw):
    """A hand-built item (the decision-8 demo shape: otyp 0 keeps the
    stored name through ``doname``)."""
    return Item(
        id=f"item_{name.replace(' ', '_')}",
        otype=ObjectType.TOOL,
        name=name,
        otyp=otyp,
        carrier=carrier,
        **kw,
    )


def _corpse(corpsenm: int, carrier=None, wielded=True):
    """A petrifying corpse (C: the CORPSE otyp in the FOOD class)."""
    row = OBJECTS[ObjType.CORPSE.value]
    return Item(
        id=f"corp_{corpsenm}",
        otype=ObjectType.FOOD,
        name=row.name,
        otyp=ObjType.CORPSE.value,
        oclass=int(row.oclass),
        corpsenm=corpsenm,
        carrier=carrier,
        owornmask=W_WEP if wielded else 0,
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
# the uhitm / mhitu halves (C 4629-4693): the steal() skips, damage zeroed
# ------------------------------------------------------------


def test_ad_sedu_uhitm_half_zeroes_the_damage():
    """C 4629-4632: the hero's seduction / theft attack -- ``steal_it``
    is a port STUB, so the live half is ``damage = 0`` (empty SeqRng:
    no draw on this path)."""
    nymph = _mon("wood nymph", pos=(7, 4), hp=30, max_hp=30)
    hero = make_hero(pos=(8, 4))
    w = _world(monsters=[nymph], hero=hero)
    mhm, events = _adtyping(w, hero, Attack(AT_CLAW, AD_SEDU, 1, 6), nymph, 5, SeqRng())
    assert mhm.damage == 0
    assert _msgs(events) == []


def test_ad_sedu_mhitu_half_zeroes_the_damage():
    """C 4633-4693: a seducer hits the hero -- the whole half is the
    ``steal()``-machinery ladder (steal.c 342-614, unported), so the
    live half is ``damage = 0`` (empty SeqRng: no draw)."""
    nymph = _mon("wood nymph", pos=(7, 4), hp=30, max_hp=30)
    w = _world(monsters=[nymph])
    mhm, _events = _adtyping(
        w, nymph, Attack(AT_CLAW, AD_SEDU, 1, 6), make_hero(pos=(8, 4)), 5, SeqRng()
    )
    assert mhm.damage == 0


# ------------------------------------------------------------
# the mhitm half (C 4694-4747): the theft, fully live
# ------------------------------------------------------------


def test_ad_sedu_mhitm_mcan_returns_before_the_zero():
    """C 4698-4699: a cancelled attacker returns BEFORE the item scan
    and BEFORE the ``damage = 0`` tail -- the rolled dice RIDE (the
    port's divergence from zeroing on mcan)."""
    nymph = _mon("wood nymph", pos=(7, 4), hp=30, max_hp=30)
    nymph.mcan = 1
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    sword = _item("excalibur", carrier="orc_0")
    w = _world(monsters=[nymph, orc])
    w.items[sword.id] = sword
    orc.inventory.append(sword)
    mhm, events = _adtyping(w, nymph, Attack(AT_CLAW, AD_SEDU, 1, 6), orc, 5, SeqRng())
    assert mhm.damage == 5  # the mcan return leaves the dice untouched
    assert sword.carrier == "orc_0"  # nothing stolen
    assert _msgs(events) == []


def test_ad_sedu_mhitm_empty_inventory_zeroes_and_moves_nothing():
    """C 4701-4705 + 4746: an empty defender pack -- no item to steal,
    the scan finds nothing, the arm falls to ``damage = 0`` (no line,
    no move)."""
    nymph = _mon("wood nymph", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    w = _world(monsters=[nymph, orc])
    _sight(w)
    mhm, events = _adtyping(w, nymph, Attack(AT_CLAW, AD_SEDU, 1, 6), orc, 5, SeqRng())
    assert mhm.damage == 0
    assert orc.inventory == []
    assert _msgs(events) == []


def test_ad_sedu_mhitm_steals_the_first_item():
    """C 4701-4725: the first pack item moves to the attacker (the
    three-write extract + ``addinv``), the gv.vis && canseemon
    "steals %s from %s!" line is spoken, the STRAT_WAITFORU bit clears
    and the damage is zeroed LAST.  The attacker is a NON-nymph (no
    rloc tail) so the theft is isolated -- no draws needed."""
    thief = _mon("goblin", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    sword = _item("excalibur", carrier="orc_0")
    w = _world(monsters=[thief, orc])
    w.items[sword.id] = sword
    orc.inventory.append(sword)
    _sight(w)
    mhm, events = _adtyping(w, thief, Attack(AT_CLAW, AD_SEDU, 1, 6), orc, 5, SeqRng())
    msgs = _msgs(events)
    assert any("steals excalibur from the Orc!" in m for m in msgs), msgs
    assert sword.carrier == "goblin_0"  # the carrier moved
    assert sword not in orc.inventory
    assert sword in thief.inventory
    assert mhm.damage == 0
    from core.makemon import STRAT_WAITFORU

    assert not (orc.mstrategy & STRAT_WAITFORU)  # the strategy bit cleared


def test_ad_sedu_mhitm_tame_attacker_skips_cursed_items():
    """C 4701-4703: a TAME attacker skips the cursed items (C's
    ``!magr->mtame || !obj->cursed``) and takes the first NON-cursed
    one; a wild attacker takes the cursed one first."""
    # tame attacker: the cursed sword is skipped, the blessed stick taken
    # (a NON-nymph so no rloc tail -- the filter is what is pinned)
    tame = _mon("goblin", pos=(7, 4), hp=30, max_hp=30, mtame=1)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    cursed = _item("cursed blade", carrier="orc_0", cursed=True)
    stick = _item("stick", carrier="orc_0")
    w = _world(monsters=[tame, orc])
    w.items[cursed.id] = cursed
    w.items[stick.id] = stick
    orc.inventory.extend([cursed, stick])
    _sight(w)
    _adtyping(w, tame, Attack(AT_CLAW, AD_SEDU, 1, 6), orc, 5, SeqRng())
    assert stick.carrier == "goblin_0"  # the non-cursed one went
    assert cursed.carrier == "orc_0"  # the cursed one stayed
    # a wild attacker takes the cursed one FIRST
    wild = _mon("goblin", pos=(7, 4), hp=30, max_hp=30)
    orc2 = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    cursed2 = _item("cursed blade", carrier="orc2_0", cursed=True)
    stick2 = _item("stick", carrier="orc2_0")
    w2 = _world(monsters=[wild, orc2])
    w2.items[cursed2.id] = cursed2
    w2.items[stick2.id] = stick2
    orc2.inventory.extend([cursed2, stick2])
    _sight(w2)
    _adtyping(w2, wild, Attack(AT_CLAW, AD_SEDU, 1, 6), orc2, 5, SeqRng())
    assert cursed2.carrier == "goblin_0"  # the wild one takes the cursed first


def test_ad_sedu_mhitm_petrify_corpse_kills_the_defender():
    """C 4728-4735: the defender wields a petrifying corpse -- the
    ``mselftouch`` self-touch turns it to stone (``MonsterStoneEvent``
    -> ``apply_monstone``), the DEADMONSTER arm fires
    ``M_ATTK_DEF_DIED`` + ``grow_up`` and sets ``done``.  The defender
    is made TINY so ``apply_monstone`` takes the rock path (one draw,
    the rock's quantity); the attacker grows (``grow_up``'s victim arm,
    one draw)."""
    from core.monst_defs import PM_COCKATRICE, MSize

    # a NON-nymph attacker (no rloc tail) -- the petrify path is the wave
    thief = _mon("goblin", pos=(7, 4), hp=30, max_hp=30)
    # a TINY defender -> the rock path in apply_monstone (no rndmonnum)
    tiny = replace(_row("goblin"), msize=MSize.TINY)
    orc = _mon("goblin", pos=(8, 4), hp=30, max_hp=30)
    orc.mdata = tiny
    # the defender carries a SEPARATE stealable item FIRST, then wields
    # the petrifying corpse -- the scan takes the first (the sword), the
    # corpse stays wielded so mselftouch reads it through MON_WEP.
    sword = _item("excalibur", carrier="goblin_0")
    corpse = _corpse(PM_COCKATRICE, carrier="goblin_0", wielded=True)
    w = _world(monsters=[thief, orc])
    w.items[sword.id] = sword
    w.items[corpse.id] = corpse
    orc.inventory.extend([sword, corpse])
    _sight(w)
    mhm, events = _adtyping(
        w, thief, Attack(AT_CLAW, AD_SEDU, 1, 6), orc, 5, FixedRng(0)
    )
    assert not orc.alive  # the petrification killed it
    assert mhm.hitflags & 4  # M_ATTK_DEF_DIED
    assert mhm.done
    # C 4729-4735: the DEADMONSTER arm RETURNS before the ``damage = 0``
    # tail (4746), so the rolled dice RIDE on the dead path (moot --
    # ``done`` makes _mdamagem return the hitflags without applying).
    assert mhm.damage == 5


def test_ad_sedu_mhitm_nymph_rloc_tail():
    """C 4736-4744: a wood nymph (S_NYMPH) that survives the steal
    teleports away (``rloc(RLOC_NOMSG)``) and sets
    ``M_ATTK_AGR_DONE``.  The nymph moves off its square; the
    "suddenly disappears!" line is NOT spoken here (the forced sight
    keeps ``can_see`` True after the move)."""
    nymph = _mon("wood nymph", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    sword = _item("excalibur", carrier="orc_0")
    w = _world(monsters=[nymph, orc])
    w.items[sword.id] = sword
    orc.inventory.append(sword)
    _sight(w)
    start = nymph.pos
    mhm, events = _adtyping(
        w, nymph, Attack(AT_CLAW, AD_SEDU, 1, 6), orc, 5, SeqRng(1, 0)
    )
    assert mhm.hitflags & 8  # M_ATTK_AGR_DONE
    assert mhm.damage == 0
    assert nymph.pos != start  # the rloc moved the nymph
    assert sword.carrier == "wood_nymph_0"


def test_ad_sedu_mhitm_saddle_dismount_arm():
    """C 4714-4716: when the stolen item IS the steed's saddle and the
    hero rides that steed, the arm dismounts (``dismount_steed(DISMOUNT_POLY)``
    -> "You can no longer ride <steed>." and ``u.usteed`` cleared)."""
    nymph = _mon("wood nymph", pos=(7, 4), hp=30, max_hp=30)
    steed = _mon("goblin", pos=(8, 4), hp=30, max_hp=30)
    hero = make_hero(pos=(2, 2))
    you(hero).usteed = steed.id
    saddle = Item(
        id="saddle_0",
        otype=ObjectType.ARMOR,
        name="saddle",
        otyp=int(ObjType.SADDLE),
        oclass=int(ObjClass.ARMOR),
        carrier="goblin_0",
        owornmask=W_SADDLE,
    )
    w = _world(monsters=[nymph, steed], hero=hero)
    w.items[saddle.id] = saddle
    steed.inventory.append(saddle)
    _sight(w)
    rng = FixedRng(0)
    mhm, events = _adtyping(w, nymph, Attack(AT_CLAW, AD_SEDU, 1, 6), steed, 5, rng)
    msgs = _msgs(events)
    assert you(hero).usteed is None  # the dismount happened
    assert any("no longer ride" in m for m in msgs), msgs
    assert saddle.carrier == "wood_nymph_0"  # the saddle was stolen


# ------------------------------------------------------------
# _ad_ssex (C 4750-4779): pure delegation to _ad_sedu
# ------------------------------------------------------------


def test_ad_ssex_mhitm_delegates_to_sedu():
    """C 4773-4778: the mhitm ssex arm delegates to ``mhitm_ad_sedu``
    -- the same theft runs (the item moves, the damage zeroes).  A
    NON-nymph attacker (no rloc tail)."""
    thief = _mon("goblin", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    sword = _item("excalibur", carrier="orc_0")
    w = _world(monsters=[thief, orc])
    w.items[sword.id] = sword
    orc.inventory.append(sword)
    _sight(w)
    mhm, events = _adtyping(w, thief, Attack(AT_CLAW, AD_SSEX, 1, 6), orc, 5, SeqRng())
    assert any("steals excalibur from the Orc!" in m for m in _msgs(events))
    assert sword.carrier == "goblin_0"
    assert mhm.damage == 0


def test_ad_situ_dispatch_sedu_and_sitm_share_the_arm():
    """C 4798-4799: AD_SITM AND AD_SEDU both dispatch to
    ``mhitm_ad_sedu`` (the case fallthrough) -- AD_SITM runs the same
    theft as AD_SEDU.  A NON-nymph attacker (no rloc tail)."""
    thief = _mon("goblin", pos=(7, 4), hp=30, max_hp=30)
    orc = _mon("orc", pos=(8, 4), hp=30, max_hp=30)
    sword = _item("excalibur", carrier="orc_0")
    w = _world(monsters=[thief, orc])
    w.items[sword.id] = sword
    orc.inventory.append(sword)
    _sight(w)
    mhm, events = _adtyping(w, thief, Attack(AT_CLAW, AD_SITM, 1, 6), orc, 5, SeqRng())
    assert any("steals excalibur from the Orc!" in m for m in _msgs(events))
    assert sword.carrier == "goblin_0"
    assert mhm.damage == 0
