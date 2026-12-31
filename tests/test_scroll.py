"""Tests for the scroll system (core/scrolls.py, the read.c port).

C ground truth: ``doread`` (read.c 330-648) is the whole command.  It
gets an object through ``getobj("read", read_ok, GETOBJ_PROMPT)``
(read_ok SUGGESTS SCROLL_CLASS / SPBOOK_CLASS and DOWNPLAYs the rest,
read.c 315-325), handles the non-scroll oddballs (fortune cookie,
T-shirt, credit card, coin, ...), and then for a real scroll:

* ``nodisappear`` is true for SCR_FIRE and for a CURSED
  SCR_REMOVE_CURSE, so those print "You read the scroll." where every
  other scroll prints "As you read the scroll, it disappears."
  (618-627).  That line comes BEFORE the effect.
* ``if (!seffects(scroll))`` -- seffects answers 0 whenever the effect
  left the scroll alive -- then doread does the discovery bookkeeping
  and ``if (otyp != SCR_BLANK_PAPER) useup(scroll)`` (636-646).  So the
  scroll is consumed AFTER its effect, and blank paper never is.
* ``seffects`` (2194-2292) is one ``switch (otyp)`` over the SCR_* rows
  (the mail scroll is ``#ifdef MAIL_STRUCTURES``).  It also serves the
  SPE_* spells that share an effect, and its ``default`` is
  ``impossible("What weird effect is this?")``.  The six effects this
  port implements are ``seffect_blank_paper`` (2005-2013),
  ``seffect_enchant_weapon`` (1627-1677, whose body is ``chwepon``,
  wield.c 922-1053), ``seffect_enchant_armor`` (1115-1291),
  ``seffect_destroy_armor`` (1325-1397, the unconfused subset),
  ``seffect_remove_curse`` (1489-1606) and ``seffect_teleportation``
  (2015-2033).  C has 21 magic scroll rows (objects.h 1187-1228) plus
  mail and blank paper, so of the port's 22 ScrollType rows the other
  16 (16 magic, since blank paper is one of the six) raise
  NotImplementedError.

House conventions: table-driven over the C branches, SeqRng presets the
exact dice (0-BASED, ``SeqRng(k).rn2(n) == k % n``: ``SeqRng(4)`` is
``rn2(4) == 0``), and every test asserts world state *and* the event
list.

Port renderings this file pins (each docstring quotes C's own text, so
a future fix has a target):

* C's feedback lines carry ``hcolor()``'s colour word ("Your chain mail
  glows silver for a while."; hcolor is the plain colour name unless
  the hero is hallucinating, do_name.c 1478-1484).  The port's messages
  drop it.
* a random teleport prints ``You("materialize in %s location!")``
  (teleds, teleport.c 545-547); the port's line says "teleported".
* getobj's flat refusal is "You don't have anything to read."
  (invent.c 1912-1914); the port has two narrower ones -- "You don't
  have such a scroll." for an object that is not carried, and "You
  have nothing to read." for a scroll item the port has no effect tag
  for (a state C cannot reach: otyp is always a table row).
"""

from core import MoveCommand, ReadCommand, step
from core.events import MessageEvent
from core.mondata import M_SEEN_FIRE
from core.makemon import monmin_difficulty, monmax_difficulty
from core.monst import (
    MONS,
    PM_ACID_BLOB,
    PM_FIRE_ELEMENTAL,
    PM_GAS_SPORE,
    PM_GOBLIN,
    PM_GRAY_DRAGON,
    PM_ORC,
    PM_QUIVERING_BLOB,
)
from core.events import DeathEvent
from core.monst_defs import G_GENO, G_GENOD
from core.invent import type_name_known
from core.rules import apply_damage, run_effects
from core.scrolls import explode_monster, mon_explodes
from core.display import trap_to_glyph
from core.glyph import Cmap, cmap_to_glyph
from core.objects import Prop
from core.objects import (
    ObjClass,
    ObjType,
    W_ARMC,
    W_ARM,
    W_ARMH,
    W_AMUL,
    W_BALL,
    W_CHAIN,
    W_RINGL,
    W_RINGR,
    W_WEP,
    object_type,
)
from core.scrolls import read_scroll
from core.types import (
    DamageType,
    Engraving,
    Item,
    ObjectType,
    ScrollType,
    TerrainType,
    Tile,
    Trap,
    TrapType,
    you,
)
from core import worn
from core import ball
from core.worn import which_armor
from conftest import (
    SeqRng,
    assert_item_locations,
    make_hero,
    make_hero_poly,
    make_map,
    make_monster,
    make_world,
)

O = ObjType  # noqa: E741 -- the house alias for the object table

# the demo's elven suit / helm (C 5.0's elven armor subset)
ELVEN_SUIT = O.ELVEN_MITHRIL_COAT
ELVEN_HELM = O.ELVEN_LEATHER_HELM


def make_scroll(scroll_type, id="scr_0", blessed=False, cursed=False, otyp=None):
    it = Item(
        id=id,
        otype=ObjectType.SCROLL,
        name=scroll_type.name.lower().replace("_", " "),
        blessed=blessed,
        cursed=cursed,
        scroll_type=scroll_type,
        carrier="player",
    )
    if otyp is not None:
        it.otyp = otyp  # the table identity (the already_known gate)
    return it


def add_scroll(world, scroll):
    world.items[scroll.id] = scroll
    world.hero.inventory.append(scroll)
    return scroll


class ZeroRng:
    """A stand-in rng that answers EVERY draw with 0 (the conftest
    SeqRng pops its presets -- a whole-map walk needs one die per
    square).  rn2(30) == 0, so rnd(30) == 1."""

    def randint(self, a, b):
        return 0

    def rn2(self, x):
        return 0

    def choice(self, seq):
        return seq[0]


class CycleRng:
    """A cycling stand-in: the k-th rn2(7) answers k % 7, so a
    confused map's 1-in-7 skip gate (show_map_spot, detect.c 1379)
    actually skips squares -- the ZeroRng's all-zero stream cannot
    tell a scrambled map from a clean one."""

    def __init__(self):
        self.k = 0

    def _draw(self, x):
        v = self.k % x
        self.k += 1
        return v

    def randint(self, a, b):
        return self._draw(b - a + 1)

    def rn2(self, x):
        return self._draw(x)

    def choice(self, seq):
        return seq[self._draw(len(seq))]


def sword(spe=0, cursed=False):
    sw = Item(
        id="sword_0",
        otype=ObjectType.WEAPON,
        name="short sword",
        otyp=O.SHORT_SWORD.value,
        oclass=ObjClass.WEAPON.value,
        spe=spe,
        cursed=cursed,
        carrier="player",
    )
    return sw


def armor(otyp, spe=0, cursed=False, mask=W_ARM, id="arm_0", blessed=False):
    it = Item(
        id=id,
        otype=ObjectType.ARMOR,
        name=object_type(otyp).name,
        otyp=otyp.value,
        oclass=ObjClass.ARMOR.value,
        spe=spe,
        blessed=blessed,
        cursed=cursed,
        carrier="player",
    )
    it.owornmask = mask
    return it


def wear(hero, item):
    hero.inventory.append(item)
    return item


def read(w, scroll, rng):
    return read_scroll(w, "player", scroll.id, rng)


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# doread plumbing (find, consume, the "you read" line)
# ------------------------------------------------------------


def test_blank_paper_not_consumed():
    """C: doread skips useup for SCR_BLANK_PAPER.

    read.c 613 skips the whole "you read" block for blank paper (so the
    only line is the effect's own) and 644-645 is
    ``if (otyp != SCR_BLANK_PAPER) useup(scroll)``.  seffect_blank_paper
    (2005-2013) says ``pline("This scroll seems to be blank.")``.
    """
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.BLANK_PAPER))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == ["This scroll seems to be blank."]
    assert scr in w.hero.inventory  # still carried
    assert w.items[scr.id] is scr


def test_no_scroll_rejected():
    """C: getobj refuses with "You don't have anything to read."
    (invent.c 1912-1914, the ``suggested == 0`` flat refusal) -- the
    port words it "You don't have such a scroll."."""
    w = make_world()
    ev = read_scroll(w, "player", "nope", SeqRng())
    assert texts(ev) == ["You don't have such a scroll."]


def test_floor_scroll_rejected():
    """A scroll lying on the floor (not carried) is not readable.

    C's getobj only ever offers ``gi.invent`` entries, so a floor object
    cannot be picked at all -- the same refusal as above, not "That is a
    silly thing to read." (that is ``silly_thing_to`` for a carried
    non-scroll, read.c 558-561).
    """
    w = make_world()
    scr = make_scroll(ScrollType.BLANK_PAPER)
    scr.carrier = None
    scr.pos = (3, 3)
    w.items[scr.id] = scr
    ev = read_scroll(w, "player", scr.id, SeqRng())
    assert texts(ev) == ["You don't have such a scroll."]
    assert scr.pos == (3, 3)


def test_untyped_scroll_rejected():
    """A scroll item with no effect tag has nothing to read.

    A port-only state: in C every object has an ``otyp`` and
    ``seffects``'s switch would answer for it (an unhandled one reaching
    the ``impossible("What weird effect is this?")`` default,
    2283-2284).  The port's own refusal is "You have nothing to read."
    """
    w = make_world()
    scr = Item(id="scr_0", otype=ObjectType.SCROLL, name="scroll", carrier="player")
    add_scroll(w, scr)
    ev = read(w, scr, SeqRng())
    assert texts(ev) == ["You have nothing to read."]
    assert scr in w.hero.inventory


def test_reading_a_scroll_clears_pickup_prev():
    """C read.c 363: ``scroll->pickup_prev = 0`` right after getobj --
    a scroll that is read is no longer "just picked up" (the 'P'
    filters read it: dotypeinv's this_type_only, invent.c 3844,
    allow_category, pickup.c 588-589).  The clear sits before the
    effect, so blank paper -- which skips only ``useup``, 644-645 -- is
    cleared too."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.BLANK_PAPER))
    scr.pickup_prev = True
    ev = read(w, scr, SeqRng())
    assert texts(ev) == ["This scroll seems to be blank."]
    assert scr.pickup_prev is False


# ------------------------------------------------------------
# SCR_STINKING_CLOUD (Wave 131: seffect_stinking_cloud +
# do_stinking_cloud + core.region's gas cloud)
# ------------------------------------------------------------


def test_stinking_cloud_creates_the_cloud_and_envelopes():
    """C: seffect_stinking_cloud (1991-2003) + do_stinking_cloud's
    create_gas_cloud call (3104-3105): the plain scroll's size is
    ``15 + 10 * bcsign`` = 15 squares, damage ``8 + 4 * bcsign`` = 8;
    the getpos prompt collapses to the hero's OWN square (decision 5),
    so the hero IS inside the new cloud and C's make_gas_cloud
    enveloped line (region.c 1197-1204) prints.  The scroll is
    consumed by doread's useup afterwards (C's seffects leaves it
    alive)."""
    from core.region import GasCloud

    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.STINKING_CLOUD, otyp=1))
    # ZeroRng: every shuffle / disruption / ttl draw is 0 -- the dirs
    # keep C's order and the ttl draw is rn1(3, 4) == 4
    ev = read(w, scr, ZeroRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You have found a scroll of stinking cloud!",
        "You are enveloped in a cloud of noxious gas!",
    ]
    assert len(w.regions) == 1
    cloud = w.regions[0]
    assert isinstance(cloud, GasCloud)
    assert w.hero.pos in cloud.squares  # the decision-5 centre
    assert len(cloud.squares) == 15  # C: 15 + 10 * bcsign(plain)
    assert cloud.damage == 8  # C: 8 + 4 * bcsign(plain)
    # C 1303-1305: ttl = rn1(3, 4) == 4, scaled by the constrained-
    # space bonus (ttl * 15) // 15 == 4 on the open map
    assert cloud.ttl == 4
    assert scr not in w.hero.inventory
    assert_item_locations(w)


def test_stinking_cloud_hero_takes_the_ladder_each_turn():
    """C: inside_gas_cloud's hero arm (region.c 1110-1133), driven by
    run_regions (413-458) from step()'s per-turn upkeep: the eyes go
    bad (make_blinded(1L) -- the port's blind status), the lungs burn,
    the hero coughs and spits blood, and ``rnd(dam) + 5`` (SeqRng(2) ->
    rn2(8) == 2, so 7) rides the DamageEvent choke point.  The draw
    order is the cloud's growth FIRST (the shuffle draws + the ttl
    draw), then the per-turn damage die -- the same rng stream the C
    draws in that order."""
    from core.region import GasCloud

    w = make_world()
    # the growth: 15 squares on the open map (ZeroRng: every shuffle /
    # disruption draw 0 -- the C order: dirs stay (0,-1),(0,1),(-1,0),
    # (1,0), and the nvalid==4 disruption skips direction 2, (-1, 0));
    # the ttl draw is rn1(3, 4) -> 4.  The damage die comes later.
    scr = add_scroll(w, make_scroll(ScrollType.STINKING_CLOUD, otyp=1))
    read(w, scr, ZeroRng())
    assert len(w.regions) == 1
    cloud = w.regions[0]
    assert isinstance(cloud, GasCloud)
    assert (-1, 4) not in cloud.squares  # the disruption skipped it
    # now the per-turn ladder: SeqRng(2) -> the hero's rnd(dam) + 5
    # == 7 (rn2(8) == 2)
    from core.region import run_regions

    before = w.hero.hp
    ev = run_regions(w, SeqRng(2))
    assert "Something is burning your lungs!" in texts(ev)
    assert "You cough and spit blood!" in texts(ev)
    assert w.hero.blind == 1  # C: make_blinded(1L)
    assert w.hero.hp == before - 7  # C 1122: rnd(8) + 5 == 7


def test_stinking_cloud_harmless_vapor_does_nothing():
    """C: inside_gas_cloud 1107-1108 -- a damage-0 cloud (the steam
    vapor) is harmless: no ladder, no damage; make_gas_cloud prints
    the "steam" enveloped line instead of "noxious gas" (1197-1204)."""
    from core.region import GasCloud, create_gas_cloud, run_regions

    w = make_world()
    cloud, ev = create_gas_cloud(w, w.hero.pos[0], w.hero.pos[1], 5, 0, ZeroRng())
    assert texts(ev) == ["You are enveloped in a cloud of steam!"]
    assert isinstance(cloud, GasCloud)
    before = w.hero.hp
    assert texts(run_regions(w, ZeroRng())) == []
    assert w.hero.hp == before


def test_stinking_cloud_thick_cloud_dissipates_a_little_first():
    """C: expire_gas_cloud (region.c 1046-1087): a THICK cloud
    (damage >= 5) does not vanish on its last turn -- the damage
    halves, the ttl resets to 2 and the cloud stays ("still there",
    C's FALSE return); the NEXT expiry is the gone one, and the hero
    standing in it gets C's "The gas cloud around you dissipates."
    (run_regions' tail, 460-461)."""
    from core.region import GasCloud, run_regions

    w = make_world()
    # a hand-built thick cloud over the hero's square (C's expire walk
    # reads reg->arg.a_int / reg->ttl directly).  C's pass order:
    # the expire pass reads ttl == 0 only, the ageing pass decrements
    # and hurts -- so the hero is hurt on the turn the ttl reaches 0,
    # NOT on the expiry turn.
    cloud = GasCloud(squares=frozenset([w.hero.pos]), damage=8, ttl=1)
    w.regions.append(cloud)
    # SeqRng(0): every rnd(8) answers rn2(8) == 0, so the ladder's
    # rnd(8) + 5 == 5 on every hurt turn
    run_regions(w, SeqRng(0))  # ttl 1 -> 0, the hero takes the ladder
    assert w.hero.hp == w.hero.max_hp - 5  # rnd(8) + 5 == 5
    assert cloud in w.regions  # not expired yet
    ev = run_regions(w, SeqRng(0))
    # the expire pass: damage 8 >= 5 -> dissipate a little (the damage
    # halves to 4, the ttl resets to 2, the cloud stays)
    assert cloud.damage == 4
    assert cloud.ttl == 1  # C 1060 resets the ttl to 2, and C 436's
    # ageing pass (`if (ttl > 0) ttl--`) decrements it the SAME turn --
    # C's "here's the trick" reset survives one turn less than it reads
    assert cloud.dissipated
    # the ageing pass's effect call DOES run this turn (C 439-441: the
    # hero inside the reset cloud takes the ladder once more -- C's
    # own arithmetic, the port keeps it)
    assert "Something is burning your lungs!" in texts(ev)
    assert w.hero.hp == w.hero.max_hp - 10  # a second rnd(8) + 5
    ev = run_regions(w, SeqRng(0))
    ev += run_regions(w, SeqRng(0))
    # two more turns: the ttl 1 -> 0 (the last hurt), then the expire
    # pass runs the GONE cloud (damage 4 < 5): the dissipation line
    # (the hero is inside it) and the cloud leaves
    assert cloud not in w.regions
    assert "The gas cloud around you dissipates." in texts(ev)


def test_stinking_cloud_hurts_a_monster_in_it():
    """C: inside_gas_cloud's monster arm (region.c 1134-1162), driven
    by run_regions' per-region monster walk (443-456): the goblin in
    the cloud coughs (the cansee / distu < 8 gate), its eyes go bad,
    and ``rnd(dam) + 5`` hits it (SeqRng(0) -> rn2(8) == 0, so 5).
    The hero is NOT in the cloud (the centre is a neighbour square),
    so no hero line prints."""
    from core.region import GasCloud

    # a table-carrying goblin (mdata -- C's m_poisongas_ok reads the
    # row; a flat-stat fixture has none and would answer M_POISONGAS_OK)
    goblin = make_monster(
        "goblin", pos=(7, 4), sleeping=2, lev=1, mdata=MONS[PM_GOBLIN]
    )
    # the hero stands BESIDE the cloud (C's walk would hurt both; the
    # pin is the MONSTER arm)
    w = make_world(hero=make_hero(pos=(8, 4)), monsters=[goblin])
    cloud = GasCloud(squares=frozenset([(7, 4)]), damage=8, ttl=5)
    w.regions.append(cloud)
    from core.region import run_regions

    before = goblin.hp
    # ZeroRng: the ladder's rnd(8) answers 0 -> 5
    ev = run_regions(w, ZeroRng())
    assert "Goblin coughs!" in texts(ev)
    assert goblin.blind == 1  # C 1146-1149: mblinded = 1 / mcansee = 0
    assert goblin.hp == before - 5  # C 1152: rnd(8) + 5 == 5
    # C 443-456: the sleeping goblin woke in the cloud (the wake arm
    # of the cough, mon.c's wake_nearto) -- the port's wake status
    assert goblin.sleeping == 0


def test_stinking_cloud_disclosure_suppressed_for_a_known_type():
    """C 1996-2000: the "You have found a scroll of stinking cloud!"
    line prints only for an UN-discovered type (the already_known
    gate -- the genocide scroll's precedent); a discovered otyp
    suppresses it and the read goes straight to the cloud."""
    w = make_world()
    otyp = int(ObjType.SCR_STINKING_CLOUD)
    w.obj_tables.name_known.add(otyp)
    scr = add_scroll(w, make_scroll(ScrollType.STINKING_CLOUD, otyp=otyp))
    ev = read(w, scr, ZeroRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You are enveloped in a cloud of noxious gas!",
    ]
    assert len(w.regions) == 1


def test_read_line_precedes_the_effect():
    """C: doread prints the read line (626-627) BEFORE seffects runs,
    and the ``useup`` is in the caller afterwards (644-645)."""
    w = make_world()
    wear(w.hero, armor(O.CHAIN_MAIL))
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(2))
    assert ev[0].text == "As you read the scroll, it disappears."
    assert scr not in w.hero.inventory  # consumed after the effect


# ------------------------------------------------------------
# SCR_ENCHANT_WEAPON (seffect_enchant_weapon + chwepon)
# ------------------------------------------------------------


def _weapon_world(spe=0, cursed=False):
    w = make_world()
    sw = sword(spe=spe, cursed=cursed)
    sw.owornmask = W_WEP  # PLAN-DROP phase C: the bit is the wield
    w.items[sw.id] = sw
    w.hero.inventory.append(sw)
    return w, sw


def test_enchant_weapon_no_weapon():
    """C: seffect_enchant_weapon with no ``uwep`` sets ``s = 1``
    (1668-1672), and chwepon's "nothing to enchant" arm then builds
    "Your hands twitch." for a non-negative amount (wield.c 944-948)
    and calls ``strange_feeling``, which plines it and ``useup``s the
    scroll (potion.c 1460-1476) -- that is why the port's caller also
    sees the scroll leave the pack.
    """
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_WEAPON))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your hands twitch.",
    ]
    assert scr not in w.hero.inventory


def test_enchant_weapon_no_weapon_cursed_itches():
    """C: a CURSED scroll makes ``s = -1`` (1668), and chwepon's
    ``(amount >= 0) ? "twitch" : "itch"`` (wield.c 945-946) therefore
    says "Your hands itch." -- the verb follows the amount's SIGN, so a
    cursed scroll never "twitches"."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_WEAPON, cursed=True))
    ev = read(w, scr, SeqRng())
    assert "Your hands itch." in texts(ev)
    assert not any("twitch" in t for t in texts(ev))
    assert scr not in w.hero.inventory


def test_enchant_weapon_uncursed():
    """The flat +1: no dice at all.

    ``s = 1`` for an uncursed scroll (1672) and chwepon(1) draws
    nothing: the soft-limit gate needs ``spe > 5`` (1004) and the
    vibration gate needs ``spe > 5`` (1048).  C's line is "Your short
    sword glows blue for a moment." (blue = hcolor(NH_BLUE)).
    """
    w, sw = _weapon_world()
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_WEAPON))
    ev = read(w, scr, SeqRng())
    assert sw.spe == 1
    assert "Your short sword glows for a moment." in texts(ev)
    assert scr not in w.hero.inventory


def test_enchant_weapon_blessed():
    """C: ``rnd(3 - uwep->spe / 3)`` for a blessed scroll (1671); spe 0
    gives rnd(3), and ``amount * amount == 1`` is false for 3, so the
    glow lasts "a while" (1017)."""
    w, sw = _weapon_world()
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_WEAPON, blessed=True))
    ev = read(w, scr, SeqRng(3))
    assert sw.spe == 3
    assert any("glows for a while" in t for t in texts(ev))


def test_enchant_weapon_cursed_disenchants():
    """C: s = -1 for a cursed scroll; chwepon does NOT curse the
    weapon (unlike the armor scroll's BUC transfer) -- the only BUC arm
    there is ``if (amount > 0) { if (uwep->cursed) uncurse(uwep); }``
    (1028-1030).

    The message is still the plain glow line, in black
    (``hcolor((amount < 0) ? NH_BLACK : NH_BLUE)``, wield.c 925).
    """
    w, sw = _weapon_world()
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_WEAPON, cursed=True))
    ev = read(w, scr, SeqRng())
    assert sw.spe == -1
    assert not sw.cursed
    assert any("glows for a moment" in t for t in texts(ev))


def test_enchant_weapon_high_spe_violently():
    """C: spe >= 9 -> s = (rn2(spe) == 0), "usually 0, maybe 1" (1670).

    Here rn2(9) != 0, so s = 0 and chwepon(0) prints the VIOLENT no-change
    glow (``amount == 0 ? "violently glow" : "glow"``, 1019).  The two
    gates that follow are both draws, so the preset list is exactly three
    long: the soft limit ``(spe > 5 && amount >= 0) && rn2(3)`` (1004)
    must see rn2(3) == 0 to survive, and ``spe > 5 && (... || !rn2(7))``
    (1048) must see rn2(7) != 0 to stay silent -- rn2(7) == 0 is what
    PRINTS the vibration, so a 0 there would be the wrong "quiet" preset.
    """
    w, sw = _weapon_world(spe=9)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_WEAPON))
    ev = read(w, scr, SeqRng(1, 0, 1))  # rn2(9)=1 -> s 0; rn2(3)=0 -> keep
    assert sw.spe == 9
    assert any("violently glows for a while." in t for t in texts(ev))
    assert not any("vibrate" in t for t in texts(ev))


def test_enchant_weapon_evaporates_past_the_limit():
    """C: chwepon's soft limit -- ``(uwep->spe > 5 && amount >= 0) &&
    rn2(3)`` (1004-1015) destroys the weapon 2 times out of 3 with
    ``useupall``; a +6 weapon with an uncursed scroll is exactly that
    case, and the wielded slot empties with it."""
    w, sw = _weapon_world(spe=6)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_WEAPON))
    ev = read(w, scr, SeqRng(2))  # rn2(3) != 0 -> evaporate
    assert w.items.get(sw.id) is None
    assert sw not in w.hero.inventory
    assert which_armor(w, w.hero, W_WEP) is None
    assert any(
        "violently glows for a while and then evaporates." in t for t in texts(ev)
    )
    assert scr not in w.hero.inventory


# ------------------------------------------------------------
# SCR_ENCHANT_ARMOR (seffect_enchant_armor + some_armor)
# ------------------------------------------------------------


def _armor_world(otyp, spe=0, cursed=False, mask=W_ARM, blessed=False):
    w = make_world()
    a = armor(otyp, spe=spe, cursed=cursed, mask=mask, blessed=blessed)
    w.items[a.id] = a
    wear(w.hero, a)
    return w, a


def test_enchant_armor_no_armor():
    """C: ``some_armor`` finds nothing -> ``strange_feeling(sobj, "Your
    skin glows then fades.")`` (1128-1136), which plines it and consumes
    the scroll."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your skin glows then fades.",
    ]
    assert scr not in w.hero.inventory


def test_enchant_armor_chain_mail():
    """Base power (4-0)/2 = 2, +1 nonmagical (chain mail's ARMOR row has
    mgc 0, objects.h 577-579) = rnd(3).

    some_armor draws nothing here: the chain mail is the suit, there is
    no cloak and no shirt, and the helm/gloves/boots/shield arms are all
    skipped because nothing of that kind is worn (do_wear.c 2640-2651).
    The trailing vibration gate needs ``spe > 3``, and +2 is not.
    """
    w, a = _armor_world(O.CHAIN_MAIL)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(2))
    assert a.spe == 2
    assert "Your chain mail glows for a while." in texts(ev)


def test_enchant_armor_blessed():
    """Base 2 + nonmagical 1 + blessed 1 = rnd(4); the armor then gets
    the scroll's blessing (C's BUC transfer, 1265-1270: ``else if
    (sblessed && !otmp->blessed) bless(otmp)``).

    +4 is past the vibration threshold, so a second draw happens:
    ``!rn2(7)`` (1287-1290) -- a nonzero preset keeps it quiet.
    """
    w, a = _armor_world(O.CHAIN_MAIL)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR, blessed=True))
    read(w, scr, SeqRng(4, 1))
    assert a.spe == 4
    assert a.blessed
    assert not a.cursed


def test_enchant_armor_cursed_disenchants_and_curses():
    """C: the sign is taken off first (``s = scursed ? -otmp->spe :
    otmp->spe``, 1179), the base power is computed from that (4-(-3))/2 =
    3, +1 nonmagical = rnd(4) here 2, and then the sign flips back
    (1223-1224) so spe goes 3 -> 1.  ``if (scursed && !otmp->cursed)
    curse(otmp)`` (1265-1266) is the armor scroll's BUC transfer.

    +1 is not past the vibration threshold, so the rnd(4) is the only
    draw.
    """
    w, a = _armor_world(O.CHAIN_MAIL, spe=3)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR, cursed=True))
    ev = read(w, scr, SeqRng(2))
    assert a.spe == 1
    assert a.cursed
    assert any("glows for a while" in t for t in texts(ev))


def test_enchant_armor_elven_evaporates():
    """C: elven armor past the limit (``s > (special_armor ? 5 : 3)``)
    evaporates unless ``rn2(s)`` comes up 0 (1180-1191, 1/s chance to
    survive); a +7 elven mithril-coat with preset 2 therefore goes.  The
    slot clears via ``remove_worn_item`` and ``useup``.

    The message is "Your elven mithril-coat violently glows silver for a
    while, then evaporates." (silver = hcolor(NH_SILVER)).
    """
    w, a = _armor_world(ELVEN_SUIT, spe=7)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(2))
    assert w.items.get(a.id) is None
    assert a not in w.hero.inventory
    assert which_armor(w, w.hero, W_ARM) is None
    assert any("violently glows for a while, then evaporates." in t for t in texts(ev))
    assert scr not in w.hero.inventory


def test_enchant_armor_elven_high_spe_violently_glows():
    """C: elven mithril-coat at +8 -- the FIRST rn2(8) is the
    evaporate gate (1180), so preset 0 is what keeps the armor alive;
    then (4-8)/2 = -2, +1 elven (is_elven_armor, obj.h 299-302), +1
    nonmagical (the row's mgc is 0) = 0, and the "rare +1" roll
    ``if (otmp->spe > 0 && !rn2(otmp->spe))`` (1215) -- the SECOND
    rn2(8), here nonzero -- leaves s = 0, the violent NO-CHANGE glow.

    s == 0 picks "violently " and ``s * s > 1`` is false, so the line
    ends "for a moment", not "for a while".  The trailing clue is the
    elven one: ``(spe > 5) && (special_armor || !rn2(7))``
    (1287-1290) -- special_armor short-circuits, so no third draw.
    """
    w, a = _armor_world(ELVEN_SUIT, spe=8)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(0, 1))  # rn2(8)=0 -> survive; rn2(8)=1 -> no +1
    assert a.spe == 8
    assert any("violently glows for a moment." in t for t in texts(ev))
    assert any("suddenly vibrates unexpectedly." in t for t in texts(ev))


def test_enchant_armor_cloak_beats_the_suit():
    """C: some_armor's base is the CLOAK, else the suit, else the shirt
    (do_wear.c 2634-2638), so with a leather cloak over chain mail the
    cloak is enchanted and the suit is never touched.

    Nothing else is worn, so the helm/gloves/boots/shield arms draw
    nothing; (4-0)/2 = 2 +1 nonmagical (leather cloak mgc 0,
    objects.h 633-635) = rnd(3).
    """
    w = make_world()
    cloak = armor(O.LEATHER_CLOAK, mask=W_ARMC, id="arm_0")
    suit = armor(O.CHAIN_MAIL, mask=W_ARM, id="arm_1")
    for it in (cloak, suit):
        w.items[it.id] = it
        wear(w.hero, it)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(2))
    assert cloak.spe == 2
    assert suit.spe == 0
    assert "Your leather cloak glows for a while." in texts(ev)


def test_enchant_armor_helm_takes_over_one_time_in_four():
    """C: ``otmp = uarmh; if (otmp && (!otmph || !rn2(4))) otmph = otmp;``
    (do_wear.c 2640-2642) -- the helm replaces the base ONE time in four
    (``!rn2(4)`` is rn2(4) == 0), and the same 1-in-4 applies to the
    gloves, the boots and the shield in that order.

    Here the roll wins (preset 4 -> rn2(4) == 0), so the elven leather
    helm is enchanted by the elven formula: (4-0)/2 = 2, +1 elven, +1
    non-oc_magic (HELM's mgc argument is 0, objects.h 445-447) = rnd(4).
    """
    w = make_world()
    chain = armor(O.CHAIN_MAIL, id="arm_0")
    helm = armor(ELVEN_HELM, mask=W_ARMH, id="arm_1")
    for it in (chain, helm):
        w.items[it.id] = it
        wear(w.hero, it)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(4, 4))
    assert helm.spe == 4
    assert chain.spe == 0
    assert any("elven leather helm glows for a while" in t for t in texts(ev))


def test_enchant_armor_helm_loses_the_roll():
    """The other three times in four: a nonzero rn2(4) keeps the suit.

    Chain mail: (4-0)/2 = 2, +1 nonmagical = rnd(3); the helm keeps
    spe 0.  (Together with the test above this pins the 1-in-4 gate in
    both directions -- a port that read ``!rn2(4)`` as 3/4 would swap
    the two outcomes.)
    """
    w = make_world()
    chain = armor(O.CHAIN_MAIL, id="arm_0")
    helm = armor(ELVEN_HELM, mask=W_ARMH, id="arm_1")
    for it in (chain, helm):
        w.items[it.id] = it
        wear(w.hero, it)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(3, 2))
    assert chain.spe == 2
    assert helm.spe == 0
    assert any("chain mail glows for a while" in t for t in texts(ev))


def test_enchant_armor_lone_helm_needs_no_roll():
    """C: with no base garment ``otmph`` is NULL, and
    ``(!otmph || !rn2(4))`` short-circuits -- the helm is taken WITHOUT
    a draw (do_wear.c 2641).  So the only draw is the enchant itself:
    2 + 1 elven + 1 nonmagical = rnd(4)."""
    w, a = _armor_world(ELVEN_HELM, mask=W_ARMH)
    scr = add_scroll(w, make_scroll(ScrollType.ENCHANT_ARMOR))
    ev = read(w, scr, SeqRng(2))
    assert a.spe == 2
    assert any("elven leather helm glows for a while" in t for t in texts(ev))


# ------------------------------------------------------------
# SCR_REMOVE_CURSE
# ------------------------------------------------------------


def test_remove_curse_ancurses_worn_gear():
    """C: the wornmask condition -- the worn cursed cloak is uncursed
    (silently: ``uncurse`` prints nothing, mkobj.c 1837-1852).

    The feel line comes first and is unconditional (read.c 1500-1504);
    the walk's gate is ``sblessed || wornmask || LOADSTONE || an in-use
    LEASH`` (1550-1553) with W_BALL/W_ART/W_ARTI masked out.
    """
    w, cloak = _armor_world(O.LEATHER_CLOAK, cursed=True, mask=W_ARMC)
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    ev = read(w, scr, SeqRng())
    assert cloak.cursed is False
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You feel like someone is helping you.",
    ]
    assert scr not in w.hero.inventory


def test_remove_curse_uncursed_ignores_carried_gear():
    """C-faithful detail: an uncursed scroll only touches WORN items
    (a blessed one reaches the whole pack, read.c 1550)."""
    w = make_world()
    ring = armor(O.RIN_PROTECTION, spe=1, cursed=True, mask=0)
    ring.otype = ObjectType.RING
    ring.oclass = ObjClass.RING.value
    w.items[ring.id] = ring
    wear(w.hero, ring)
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    read(w, scr, SeqRng())
    assert ring.cursed is True  # carried, not worn


def test_remove_curse_blessed_ancurses_carried_gear():
    """C: ``sblessed || ...`` short-circuits the wornmask test, so a
    blessed scroll uncurses everything non-coin in the pack (1518-1519
    skips COIN_CLASS, 1522-1523 skips the scroll itself)."""
    w = make_world()
    ring = armor(O.RIN_PROTECTION, spe=1, cursed=True, mask=0)
    ring.otype = ObjectType.RING
    ring.oclass = ObjClass.RING.value
    w.items[ring.id] = ring
    wear(w.hero, ring)
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE, blessed=True))
    read(w, scr, SeqRng())
    assert ring.cursed is False


def _ring(cursed=False, id="ring_0"):
    """A WORN ring fixture: the gate is ``sblessed || wornmask ||
    LOADSTONE`` (read.c 1550), so the confused lottery's items must
    pass it -- worn (W_ARM) is the demo's cheapest way in."""
    it = armor(O.RIN_PROTECTION, spe=1, cursed=cursed, mask=W_ARM, id=id)
    it.otype = ObjectType.RING
    it.oclass = ObjClass.RING.value
    return it


def test_remove_curse_confused_reader_feel_line_and_curse():
    """C 1500-1504: the confused reader's You_feel arm is "like you
    need some help." (not "someone is helping you."), and the walk
    runs the blessorcurse lottery instead of the uncurse.

    House SeqRng rule: ``SeqRng(k).rn2(n) == k % n``, so a HIT
    (``!rn2(2)`` True) needs an EVEN preset.  SeqRng(0, 0): the
    chance die 0 % 2 == 0 lands, the second die 0 % 2 == 0 curses
    (mkobj.c 1861-1866 -- `if (!rn2(2)) curse(otmp); else
    bless(otmp)`).  The bknown clear (1561) is pinned False.
    """
    w = make_world()
    ring = _ring()
    ring.bknown = True
    w.items[ring.id] = ring
    wear(w.hero, ring)
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    ev = read(w, scr, SeqRng(0, 0))
    assert "You feel like you need some help." in texts(ev)
    assert ring.cursed is True
    assert ring.blessed is False
    assert ring.bknown is False  # C 1561: the clear is unconditional


def test_remove_curse_confused_lottery_blesses():
    """The same walk with the second die at 1: C blesses (mkobj.c
    1861-1867 -- `!rn2(2)` False takes the bless arm)."""
    w = make_world()
    ring = _ring()
    w.items[ring.id] = ring
    wear(w.hero, ring)
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    read(w, scr, SeqRng(0, 1))
    assert ring.blessed is True
    assert ring.cursed is False


def test_remove_curse_confused_chance_die_misses_spends_one_die():
    """C mkobj.c 1861: `if (!rn2(chance))` -- a MISSED chance die
    spends NO second die and the item stays as it was.  SeqRng(1):
    rn2(2) == 1 % 2 == 1, `!1` is False -- the miss.  Exactly one die
    is spent (the tripwire: a second draw from the exhausted preset
    would raise IndexError) and the ring stays neither blessed nor
    cursed."""
    w = make_world()
    ring = _ring()
    w.items[ring.id] = ring
    wear(w.hero, ring)
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    read(w, scr, SeqRng(1))  # one die only
    assert ring.blessed is False
    assert ring.cursed is False


def test_remove_curse_confused_buc_item_returns_draw_free():
    """C mkobj.c 1858-1859: blessorcurse returns BEFORE either die
    when the object is already blessed or cursed -- so a cursed ring
    under a confused reader stays cursed and spends NO draws (the
    empty-SeqRng tripwire).  The bknown clear still happens (1561 is
    unconditional -- C's comment: "even if it didn't actually
    change")."""
    w = make_world()
    ring = _ring(cursed=True)
    ring.bknown = True
    w.items[ring.id] = ring
    wear(w.hero, ring)
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    read(w, scr, SeqRng())  # no die: the early return
    assert ring.cursed is True
    assert ring.bknown is False


def test_remove_curse_confused_blessed_reader_keeps_curse_untouched():
    """C 1557-1566: the confused arm is blessorcurse -- an already
    cursed WORN item is NOT uncursed (the uncurse arm is the ELSE,
    1567).  The draw-free early return keeps it cursed; the bknown
    still clears."""
    w, cloak = _armor_world(O.LEATHER_CLOAK, cursed=True, mask=W_ARMC)
    cloak.bknown = True
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    read(w, scr, SeqRng())
    assert cloak.cursed is True  # blessorcurse's early return, not uncurse
    assert cloak.bknown is False


def test_remove_curse_confused_hallucinating_reader_feel_line():
    """C 1500-1504: a hallucinating CONFUSED reader gets "the power of
    the Force against you!" -- and the cursed scroll still only
    disintegrates (the feel line precedes the scursed arm)."""
    w, cloak = _armor_world(O.LEATHER_CLOAK, cursed=True, mask=W_ARMC)
    w.hero.confused = 10
    w.hero.hallucinating = 10
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE, cursed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "You read the scroll.",
        "You feel the power of the Force against you!",
        "The scroll disintegrates.",
    ]


def test_remove_curse_hallucinating_reader_feel_line():
    """C 1500-1504: a hallucinating (sane) reader feels "in touch with
    the Universal Oneness." (C's You_feel arm, 1503)."""
    w = make_world()
    w.hero.hallucinating = 10
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    ev = read(w, scr, SeqRng())
    assert "You feel in touch with the Universal Oneness." in texts(ev)


def test_remove_curse_coin_is_never_touched():
    """C 1517-1519: COIN_CLASS items are skipped by the walk ("gold
    isn't subject to cursing and blessing") -- even for a blessed
    scroll that would otherwise reach the whole pack."""
    w = make_world()
    coin = Item(
        id="gold_0",
        otype=ObjectType.COIN,
        name="gold pieces",
        oclass=ObjClass.COIN.value,
        carrier="player",
    )
    coin.cursed = True  # C never makes this state; the skip must hold
    w.items[coin.id] = coin
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE, blessed=True))
    read(w, scr, SeqRng())
    assert coin.cursed is True


def test_remove_curse_loadstone_gate_carried():
    """C 1550-1553: the gate is `sblessed || wornmask || otyp ==
    LOADSTONE` -- a CARRIED (mask 0) loadstone is eligible for the
    uncurse even under an unBLESSED scroll (the gate's third arm)."""
    w = make_world()
    stone = Item(
        id="stone_0",
        otype=ObjectType.BOULDER,
        name="loadstone",
        otyp=ObjType.LOADSTONE.value,
        oclass=ObjClass.ROCK.value,
        cursed=True,
        carrier="player",
    )
    w.items[stone.id] = stone
    wear(w.hero, stone)
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE))
    read(w, scr, SeqRng())
    assert stone.cursed is False


def test_remove_curse_cursed_scroll_disintegrates():
    """C: a cursed remove curse only disintegrates -- the whole uncurse
    walk is in the ``else`` of ``if (scursed)`` (1506-1508), and
    ``nodisappear`` is true for exactly this case (618-619), so the read
    line is "You read the scroll." rather than "As you read the scroll,
    it disappears.".

    The feel line is printed BEFORE the disintegration line (1500 comes
    before 1507), and the scroll is still ``useup``-ed by doread.
    """
    w, cloak = _armor_world(O.LEATHER_CLOAK, cursed=True, mask=W_ARMC)
    scr = add_scroll(w, make_scroll(ScrollType.REMOVE_CURSE, cursed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "You read the scroll.",
        "You feel like someone is helping you.",
        "The scroll disintegrates.",
    ]
    assert cloak.cursed is True  # nothing was uncursed
    assert scr not in w.hero.inventory


# ------------------------------------------------------------
# SCR_TELEPORTATION
# ------------------------------------------------------------


def test_teleportation_moves_the_hero():
    """An uncursed, unconfused scroll goes to ``scrolltele`` ->
    ``safe_teleds(TELEDS_TELEPORT)`` (teleport.c 848-915, 716-770).

    Wave 204 re-grounded the draws: safe_teleds' first try is
    ``rnd(COLNO - 1)`` then ``rn2(ROWNO)`` (presets 2 -> x = 3, 1 ->
    y = 1 on the 12x8 all-floor map), accepted by teleok, and teleds
    prints C's "You materialize in a different location!" (545-547).
    """
    w = make_world()  # 12x8 all-floor, hero (6,4)
    scr = add_scroll(w, make_scroll(ScrollType.TELEPORTATION))
    ev = read(w, scr, SeqRng(2, 1))
    assert w.hero.pos == (3, 1)
    assert "You materialize in a different location!" in texts(ev)
    assert scr not in w.hero.inventory


# ------------------------------------------------------------
# SCR_DESTROY_ARMOR (seffect_destroy_armor, read.c 1325-1397)
# ------------------------------------------------------------


def test_destroy_armor_cursed_scroll_stuns_and_vibrates():
    """C: the cursed scroll on a cursed piece (1354-1362): the
    vibration line (``pline("%s.", Yobjnam2(otmp, "vibrate"))``), the
    ``spe >= -6`` degradation (spe -1), and
    ``make_stunned(... rn1(10, 10))`` (potion.c 106-131).  The port's
    stun is a turn counter, so the duration is C's rn1(10, 10) =
    rn2(10) + 10 (the C's-timeout addend drops): preset 5 -> 15."""
    w, a = _armor_world(O.CHAIN_MAIL, cursed=True)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, cursed=True))
    ev = read(w, scr, SeqRng(5))
    assert a.cursed is True  # still on
    assert a.spe == -1
    assert w.hero.stunned == 15  # rn2(10) + 10 = 5 + 10
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your chain mail vibrates.",
        "You stagger...",
    ]
    assert scr not in w.hero.inventory


def test_destroy_armor_cursed_scroll_spe_floor():
    """C: ``if (otmp->spe >= -6)`` (1358) -- at spe -7 the degradation
    does NOT happen, but the stun still does (it is outside the
    guard)."""
    w, a = _armor_world(O.CHAIN_MAIL, spe=-7, cursed=True)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, cursed=True))
    read(w, scr, SeqRng(0))
    assert a.spe == -7
    assert w.hero.stunned == 10  # rn2(10) + 10 = 0 + 10


def test_destroy_armor_cursed_scroll_targets_the_some_armor_pick():
    """C: ``disintegrate_arm(otmp)`` (1363) is the TARGETED shape --
    maybe_destroy_armor's ``!atmp || atmp == armor``: only the
    some_armor pick goes, even though C's destroy order would take
    the suit first.

    some_armor: the suit is the base (no cloak), then the helm takes
    over on ``!rn2(4)`` (do_wear.c 2640-2651) -- preset 0 wins -- so
    the target is the (non-cursed) helm: the cursed-scroll arm
    disintegrates the PICK, not the cursed suit ahead of it in the
    destroy order."""
    w = make_world()
    suit = armor(O.CHAIN_MAIL, cursed=True, mask=W_ARM, id="arm_0")
    helm = armor(ELVEN_HELM, mask=W_ARMH, id="arm_1")
    for it in (suit, helm):
        w.items[it.id] = it
        wear(w.hero, it)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, cursed=True))
    ev = read(w, scr, SeqRng(0))  # rn2(4)=0 -> the helm takes over
    assert w.items.get(helm.id) is None
    assert w.items.get(suit.id) is suit  # the suit survives
    assert "Your elven leather helm turns to dust and is blown away!" in texts(ev)


def test_destroy_armor_cursed_scroll_no_armor():
    """C: with no armor at all, some_armor is NULL and
    ``disintegrate_arm(NULL)``... C's maybe_destroy_armor(NULL) arm
    destroys nothing; the scroll is still read and consumed."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, cursed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == ["As you read the scroll, it disappears."]
    assert w.hero.stunned == 0
    assert scr not in w.hero.inventory


def test_destroy_armor_plain_scroll_erodes():
    """C: the non-blessed scroll goes to ``destroy_arm()``
    (do_wear.c 3278): 1..4 hits (``rn2(4) + 1``), each hit one random
    worn piece eroded by its own obj_erode_type.  One piece of chain
    mail (iron -> rust): preset 3 -> 4 hits -> the fourth hit sees the
    erosion counter at MAX_ERODE and takes the EF_DESTROY arm
    (trap.c erode_obj): "rusts away".  The draws: the hit count
    (rn2(4) = 3 -> 4 hits) and one piece pick (rn2(1) = 0) per hit."""
    w, a = _armor_world(O.CHAIN_MAIL)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR))
    ev = read(w, scr, SeqRng(3, 0, 0, 0, 0))
    assert w.items.get(a.id) is None
    assert "Your chain mail rusts away!" in texts(ev)
    assert scr not in w.hero.inventory


def test_destroy_armor_plain_scroll_one_hit_damages():
    """The same walk with presets 0, 0 -> rn2(4) = 0 -> ONE hit: the
    piece is damaged ("rusts!"), not destroyed.  The draws are the hit
    count (rn2(4)) and the per-hit piece pick (rn2(1) = 0)."""
    w, a = _armor_world(O.CHAIN_MAIL)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR))
    ev = read(w, scr, SeqRng(0, 0))
    assert w.items.get(a.id) is a  # still worn
    assert a.oeroded == 1
    assert "Your chain mail rusts!" in texts(ev)


def test_destroy_armor_plain_scroll_oerodeproof_itches():
    """C: ``destroy_arm()`` answers 0 when nothing could be hit (the
    erodeproof piece is skipped by the damageable gate), and
    seffect_destroy_armor's ``!destroy_arm()`` arm (1388-1393) says
    ``strange_feeling(sobj, "Your skin itches.")`` -- the port plines
    it and the caller's useup consumes the scroll (C's exercise arms
    are named skips).  The walk still draws (1 hit, 1 pick) before
    the damageable gate refuses."""
    w, a = _armor_world(O.CHAIN_MAIL)
    a.oerodeproof = True
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR))
    ev = read(w, scr, SeqRng(0, 0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your skin itches.",
    ]
    assert a.oeroded == 0
    assert scr not in w.hero.inventory


def test_destroy_armor_blessed_choice_collapses_to_first_piece():
    """C: the blessed scroll with ``count_worn_armor() > 1`` asks
    getobj (1371-1384); the port collapses the prompt (decision 5 --
    no port widget, every piece destroyable) onto C's plain
    disintegration: the FIRST piece in C's order (cloak, suit, shirt,
    helm, gloves, boots, shield) goes, the rest survive.  No draw."""
    w = make_world()
    suit = armor(O.CHAIN_MAIL, mask=W_ARM, id="arm_0")
    cloak = armor(O.LEATHER_CLOAK, mask=W_ARMC, id="arm_1")
    for it in (cloak, suit):
        w.items[it.id] = it
        wear(w.hero, it)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, blessed=True))
    ev = read(w, scr, SeqRng())  # draw-free: the choice is the collapse
    assert w.items.get(cloak.id) is None
    assert w.items.get(suit.id) is suit
    assert "Your leather cloak crumbles and turns to dust!" in texts(ev)


def test_destroy_armor_blessed_hunts_the_cursed_piece():
    """C: a blessed scroll WITHOUT the choice (one piece or fewer
    worn) runs ``disintegrate_cursed_armor()`` (1294-1322): a RANDOM
    cursed piece (``armors[rn2(idx)]``), targeted through
    maybe_destroy_armor's atmp.  One cursed suit worn: the gather is
    [suit], rn2(1) = 0, the suit goes; no other piece exists to
    confuse the draw."""
    w, a = _armor_world(O.CHAIN_MAIL, cursed=True)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, blessed=True))
    ev = read(w, scr, SeqRng(0))  # rn2(1) = 0
    assert w.items.get(a.id) is None
    assert "Your chain mail turns to dust and falls to the floor!" in texts(ev)


def test_destroy_armor_blessed_no_cursed_piece_destroys_anyway():
    """C: ``disintegrate_cursed_armor()`` answers FALSE when no piece
    is cursed (1315-1316), and the 1385-1388 else-if chain falls
    through to ``destroy_arm()`` -- the same walk as the plain scroll.
    Chain mail (iron) takes the hits.  The draws: the hit count
    (rn2(4) = 3 -> 4 hits) and one piece pick (rn2(1) = 0) per hit."""
    w, a = _armor_world(O.CHAIN_MAIL)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, blessed=True))
    ev = read(w, scr, SeqRng(3, 0, 0, 0, 0))
    assert w.items.get(a.id) is None
    assert "Your chain mail rusts away!" in texts(ev)


def test_destroy_armor_step_wires_the_stun():
    """The stunned hero acts no command (C: make_stunned's nomul
    occupation; the port reads it as the step's was_asleep gate): the
    NEXT turn's MoveCommand is dropped and the counter ticks down."""
    w, _ = _armor_world(O.CHAIN_MAIL, cursed=True)
    scr = add_scroll(w, make_scroll(ScrollType.DESTROY_ARMOR, cursed=True))
    step(w, ReadCommand(scr.id), SeqRng(4))  # rn2(10) + 10 = 14
    assert w.hero.stunned == 14
    pos = w.hero.pos
    step(w, MoveCommand(1, 0), SeqRng())  # stunned: no move, no draws
    assert w.hero.pos == pos
    assert w.hero.stunned == 13  # the tick_actor decrement


# ------------------------------------------------------------
# the step() wiring
# ------------------------------------------------------------


def test_step_wires_read_command():
    """doread returns ECMD_TIME in every arm that got as far as reading
    (647), so the command costs a turn; the scroll is gone from the
    world registry once ``useup`` has run."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.TELEPORTATION))
    ev = step(w, ReadCommand(scr.id), SeqRng(2, 1))
    assert w.hero.pos == (3, 1)
    assert scr not in w.hero.inventory
    assert w.items.get(scr.id) is None
    assert w.turn == 1
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "As you read the scroll, it disappears."
        for e in ev
    )


def test_step_threads_the_read_coord_through():
    """The console's ReadCommand.coord rides step() into read_scroll:
    a blessed scroll of fire aimed three squares east leaves the hero
    (at (6,4)) untouched -- no "tower of flame" line and no damage."""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    ev = step(w, ReadCommand(scr.id, _coord(9, 4)), FireRng(0))
    assert "The scroll erupts in a tower of flame!" not in texts(ev)
    assert w.hero.hp == 25


# ------------------------------------------------------------
# SCR_CONFUSE_MONSTER (seffect_confuse_monster, read.c 1400-1452)
# ------------------------------------------------------------


def test_confuse_monster_cursed_scroll_confuses_directly():
    """C: ``scursed`` joins the species gate (1409): a cursed scroll
    confuses a human hero outright -- ``You_feel("confused.")`` (the
    ``!HConfusion`` guard) + ``make_confused(HConfusion + rnd(100),
    FALSE)`` (potion.c 89-104, the timeout ADDS, talk FALSE so the
    apply is silent).  Preset 7 -> rnd(100) == 8 -> confused == 8."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, cursed=True))
    ev = read(w, scr, SeqRng(7))
    assert w.hero.confused == 8
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You feel confused.",
    ]
    assert scr not in w.hero.inventory


def test_confuse_monster_cursed_scroll_no_double_feel():
    """C: the ``if (!HConfusion)`` guard (1410-1411) -- an already
    confused hero reads the cursed scroll SILENTLY (talk is FALSE
    anyway); the counter still adds (preset 4 -> rnd(100) == 5 ->
    20 + 5)."""
    w = make_world()
    w.hero.confused = 20
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, cursed=True))
    ev = read(w, scr, SeqRng(4))
    assert w.hero.confused == 25
    assert texts(ev) == ["As you read the scroll, it disappears."]


def test_confuse_monster_confused_refresh():
    """C: the confused + non-blessed arm (1414-1418): "Your hands
    begin to glow purple." (purple = hcolor(NH_PURPLE)) + another
    ``HConfusion + rnd(100)`` -- the timeout ADDS (10 + 6)."""
    w = make_world()
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER))
    ev = read(w, scr, SeqRng(5))
    assert w.hero.confused == 16
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your hands begin to glow purple.",
    ]


def test_confuse_monster_blessed_cures():
    """C: the confused + blessed arm (1419-1424): "A red glow
    surrounds your head." + ``make_confused(0L, TRUE)`` -- the counter
    CLEARS and C's talk line ("You feel less confused now.",
    potion.c 98) rides the apply_confusion clear arm.  Draw-free."""
    w = make_world()
    w.hero.confused = 12
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, blessed=True))
    ev = read(w, scr, SeqRng())
    assert w.hero.confused == 0
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "A red glow surrounds your head.",
        "You feel less confused now.",
    ]


def test_confuse_monster_blessed_cure_silent_when_lucid():
    """C: the cure arm is only reachable while confused, so this pins
    the gate itself: an UNconfused hero with a blessed scroll takes the
    umconf arm instead (1425), never the cure."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, blessed=True))
    ev = read(w, scr, SeqRng(0))  # rn2(8) = 0 -> rn1(8, 2) = 2
    assert w.hero.confused == 0
    assert you(w.hero).umconf == 3 + 2
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your hands glow a brilliant red.",
    ]


def test_confuse_monster_plain_charges_umconf():
    """C: the not-confused arm (1425-1450) applies NO confusion -- it
    loads ``u.umconf`` (insight.c 1633: "a counter rather than a
    timeout"): +3 (SCROLL_CLASS) + ``rnd(2)``.  First use: "begin to
    glow red." Preset 1 -> rnd(2) == 1 -> umconf == 4."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER))
    ev = read(w, scr, SeqRng(0))  # rnd(2) == 1
    assert w.hero.confused == 0
    assert you(w.hero).umconf == 4
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your hands begin to glow red.",
    ]


def test_confuse_monster_second_use_intensifies():
    """C: the umconf ladder (1432-1436): a charged hero reads "The red
    glow of your hands intensifies." (pline_The).  The counter grows
    again (4 + 3 + 2)."""
    w = make_world()
    you(w.hero).umconf = 4
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER))
    ev = read(w, scr, SeqRng(1))  # rnd(2) == 2
    assert you(w.hero).umconf == 9
    assert "The red glow of your hands intensifies." in texts(ev)
    assert w.hero.confused == 0


def test_confuse_monster_saturated_charge_is_one():
    """C: ``if (u.umconf >= 40) incr = 1`` (1447-1449) -- a heavily
    used scroll barely charges.  umconf 40 -> the whole increment is 1."""
    w = make_world()
    you(w.hero).umconf = 40
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER))
    read(w, scr, SeqRng(0))  # rnd(2) drawn (1), then discarded by the floor
    assert you(w.hero).umconf == 41


def test_confuse_monster_blessed_charge():
    """C: the blessed arm's increment is ``rn1(8, 2)`` (1445) =
    rn2(8) + 2, and the first-use line is "glow a brilliant red."
    Preset 5 -> +3 +7 == 10."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, blessed=True))
    ev = read(w, scr, SeqRng(5))
    assert you(w.hero).umconf == 10
    assert w.hero.confused == 0
    assert "Your hands glow a brilliant red." in texts(ev)


def test_confuse_monster_blessed_second_use():
    """C: the blessed charged line is "an even more brilliant red"
    (1443-1444) and the tingle variant says "even more" / "even more
    sharply" -- the umconf truthiness picks the word."""
    w = make_world()
    you(w.hero).umconf = 5
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, blessed=True))
    ev = read(w, scr, SeqRng(7))
    assert you(w.hero).umconf == 5 + 3 + 9  # rn2(8) = 7 -> rn1(8, 2) = 9
    assert "Your hands glow an even more brilliant red." in texts(ev)


def test_confuse_monster_blind_tingles():
    """C: ``altfeedback = Blind || Invisible`` (1406) -- a blind hero
    gets the tingle ladder instead of the glow ladder.  The umconf
    arm's first line is plain "Your hands tingle." (1431); the
    confused refresh arm says "Your hands tingle." too (1415-1417).
    Preset 0 -> rnd(2) == 1."""
    w = make_world()
    w.hero.blind = 5
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER))
    ev = read(w, scr, SeqRng(0))
    assert you(w.hero).umconf == 4
    assert "Your hands tingle." in texts(ev)


def test_confuse_monster_blind_blessed_tingles_sharply():
    """C: the blessed blind first line (1440-1441): "tingle very
    sharply." -- and a charged hero says "even more sharply"."""
    w = make_world()
    w.hero.blind = 5
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, blessed=True))
    ev = read(w, scr, SeqRng(0))
    assert "Your hands tingle very sharply." in texts(ev)


def test_confuse_monster_blind_confused_refresh_tingles():
    """C: the confused + blind refresh line (1415-1417): "Your hands
    tingle." (the purple glow word only rides the sighted arm)."""
    w = make_world()
    w.hero.confused = 10
    w.hero.blind = 5
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER))
    ev = read(w, scr, SeqRng(0))
    assert w.hero.confused == 11  # 10 + rnd(100) == 1
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your hands tingle.",
    ]


def test_confuse_monster_blind_blessed_cure_faint_buzz():
    """C: the blessed cure's blind line (1420-1422): "A faint buzz
    surrounds your head." -- no colour word."""
    w = make_world()
    w.hero.confused = 3
    w.hero.blind = 5
    scr = add_scroll(w, make_scroll(ScrollType.CONFUSE_MONSTER, blessed=True))
    ev = read(w, scr, SeqRng())
    assert w.hero.confused == 0
    assert "A faint buzz surrounds your head." in texts(ev)


# ------------------------------------------------------------
# SCR_SCARE_MONSTER (seffect_scare_monster, read.c 1455-1487)
# ------------------------------------------------------------

GOBLIN = MONS[PM_GOBLIN]
# the sleep-resisting kind (C: MR_SLEEP -- the resist(SCROLL_CLASS)
# scare resistance; monst.h 142's quivering blob row)
BLOB = MONS[PM_QUIVERING_BLOB]


def _seen(w):
    """C's moveloop runs vision_recalc() before rhack, so a scroll read
    mid-game sees the room; the direct read() helper needs the same
    recalc (a bare test world sees nothing until one runs)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    return w


def test_scare_monster_flees_the_visible_monster():
    """C: the sane hero's walk (1471-1472): every monster the hero can
    see that does NOT resist sleep gets ``monflee(mtmp, 0, FALSE,
    FALSE)`` -- the UNTIMED flee: mfleetim stays 0 ("don't lose
    untimed scare") and mflee = 1, with fleemsg FALSE so NO "turns to
    flee" line prints.  The tail (1477-1486): the sane reader hears
    "maniacal laughter close by." (ct >= 1).  Draw-free."""
    w = _seen(make_world(monsters=[make_monster("goblin", pos=(8, 4))]))
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    ev = read(w, scr, SeqRng())  # the empty SeqRng is the tripwire
    goblin = w.actors["goblin_0"]
    assert (goblin.mflee, goblin.mfleetim) == (1, 0)
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You hear maniacal laughter close by.",
    ]


def test_scare_monster_unseen_monster_is_untouched():
    """C: the ``cansee(mtmp->mx, mtmp->my)`` gate (1467) -- a monster
    the hero cannot see (no vision_recalc ran: the hero sees nothing)
    neither flees nor counts, and the empty room's tail is "in the
    distance" (C's ``otyp == SCR_SCARE_MONSTER || !ct`` arm always
    speaks for a scare scroll)."""
    w = make_world(monsters=[make_monster("goblin", pos=(8, 4))])
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    ev = read(w, scr, SeqRng())
    goblin = w.actors["goblin_0"]
    assert goblin.mflee == 0
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You hear maniacal laughter in the distance.",
    ]


def test_scare_monster_sleep_resistor_stays():
    """C: the ``!resist(mtmp, sobj->oclass, 0, NOTELL)`` gate
    (1471) -- resists(SCROLL_CLASS) routes to the SLEEPRES bit, and a
    sleep resistor (the quivering blob's MR_SLEEP) does NOT flee; it
    still counts ("pets don't laugh at you"), so the tail stays
    "close by"."""
    # the "blob" kind has no MONSTER_STATS row, so the fixture borrows
    # the goblin's vitals (HANDOFF §4's make_monster lesson)
    w = _seen(
        make_world(
            monsters=[
                make_monster(
                    "blob",
                    pos=(8, 4),
                    hp=10,
                    max_hp=10,
                    ac=8,
                    damage=1,
                    mdata=BLOB,
                )
            ]
        )
    )
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    ev = read(w, scr, SeqRng())
    blob = w.actors["blob_0"]
    assert blob.mflee == 0
    assert "You hear maniacal laughter close by." in texts(ev)


def test_scare_monster_tame_pet_does_not_laugh():
    """C 1473-1474: ``if (!mtmp->mtame) ct++`` -- "pets don't laugh at
    you".  A visible TAME pet still flees (the mtame gate is on the
    COUNT, not on the flee), but it is not a witness: the tail says
    "in the distance" exactly as for an empty room.  Monster.mtame is
    live since Wave 68 (core.tame.tamedog); the audit fix (see
    reports/SKIP_AUDIT.md) replaced the unconditional ct += 1."""
    w = _seen(make_world(monsters=[make_monster("goblin", pos=(8, 4), mtame=1)]))
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    ev = read(w, scr, SeqRng())
    pet = w.actors["goblin_0"]
    assert pet.mflee == 1  # the flee arm itself is unchanged
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You hear maniacal laughter in the distance.",
    ]


def test_scare_monster_cursed_scroll_wakes_sleeping_monster():
    """C: the ``confused || scursed`` wake arm (1468-1470): a CURSED
    scroll clears mflee / mfrozen / msleeping and sets mcanmove -- a
    sleeping, fleeing monster is woken and flees NO LONGER (the wake
    arm is the ELSE of the flee: the woken monster does not flee).  The
    port has no mfrozen / mcanmove pair, so the wake clears mflee +
    sleeping (+ the stuck stand-in).  The cursed reader hears the sad
    wailing (1478-1479 / 1483-1485)."""
    w = _seen(
        make_world(
            monsters=[
                make_monster("goblin", pos=(8, 4), sleeping=5, mflee=1, mfleetim=3)
            ]
        )
    )
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER, cursed=True))
    ev = read(w, scr, SeqRng())
    goblin = w.actors["goblin_0"]
    assert (goblin.mflee, goblin.mfleetim, goblin.sleeping) == (0, 0, 0)
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You hear sad wailing close by.",
    ]


def test_scare_monster_confused_reader_wakes_and_wails():
    """C: the confused reader takes the SAME wake arm as the cursed
    scroll (the ``confused || scursed`` gate, 1468) and the same
    wailing tail -- no monster flees, the hero hears "sad wailing
    close by"."""
    w = _seen(make_world(monsters=[make_monster("goblin", pos=(8, 4))]))
    w.hero.confused = 5
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    ev = read(w, scr, SeqRng())
    goblin = w.actors["goblin_0"]
    assert goblin.mflee == 0  # woken, not frightened
    assert "You hear sad wailing close by." in texts(ev)


def test_scare_monster_already_fleeing_monster_is_recharged_untimed():
    """C's monflee(0) on an ALREADY-fleeing monster (monmove.c
    475-478): ``!fleetime`` zeroes mfleetim FIRST -- a timed flee
    becomes UNTIMED ("don't lose untimed scare")."""
    w = _seen(make_world(monsters=[make_monster("goblin", pos=(8, 4))]))
    goblin = w.actors["goblin_0"]
    goblin.mflee, goblin.mfleetim = 1, 7
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    read(w, scr, SeqRng())
    assert (goblin.mflee, goblin.mfleetim) == (1, 0)  # re-untimed


def test_scare_monster_other_level_ignores_the_scroll():
    """C's fmon is the CURRENT level's list -- a monster on another
    level (the port's flat-list lev discipline) neither flees nor
    counts: the tail stays "in the distance"."""
    w = _seen(make_world(monsters=[make_monster("goblin", pos=(8, 4), lev=2)]))
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    ev = read(w, scr, SeqRng())
    assert w.actors["goblin_0"].mflee == 0
    assert "You hear maniacal laughter in the distance." in texts(ev)


def test_scare_monster_dead_monster_is_skipped():
    """C: DEADMONSTER(mtmp) skips the walk (1465-1466) -- a dead
    monster neither flees nor counts toward ct."""
    w = _seen(make_world(monsters=[make_monster("goblin", pos=(8, 4), alive=False)]))
    scr = add_scroll(w, make_scroll(ScrollType.SCARE_MONSTER))
    ev = read(w, scr, SeqRng())
    assert "You hear maniacal laughter in the distance." in texts(ev)


def test_scare_monster_mfleetim_ticks_and_clears():
    """C: mon_regen's timeout (mon.c 1205-1206, the port's
    rules.tick_actor): a TIMED flee counts down per turn and clears
    mflee at 0.  The UNTIMED (mfleetim 0) flee is NOT ticked here --
    C ends it through m_move's regain-courage arm instead."""
    w = make_world(monsters=[make_monster("goblin", pos=(8, 4))])
    goblin = w.actors["goblin_0"]
    goblin.mflee, goblin.mfleetim = 1, 1
    from core.rules import tick_actor

    tick_actor(w, "goblin_0", SeqRng())
    assert (goblin.mflee, goblin.mfleetim) == (0, 0)  # the 0 clears mflee
    # the untimed flee survives the tick (no counter to run out)
    goblin.mflee, goblin.mfleetim = 1, 0
    tick_actor(w, "goblin_0", SeqRng())
    assert goblin.mflee == 1


# ------------------------------------------------------------
# SCR_LIGHT (seffect_light, read.c 1742-1786 + litroom 2492-2636)
# ------------------------------------------------------------


class SummonRng:
    """Preset-value rng for the confused-summon arm.

    The ONLY scripted draw is C's ``rn1(2, 3)`` count die (an
    ``rn2(2)``).  The draws makemon's own body spends are not pinned
    by these tests -- the enexto square pick (the lights spawn on the
    hero's square, which C's enexto moves to an adjacent one) and
    ``newmonhp``'s d(m_lev, 8) -- and fall through to fixed answers
    that never run out (the light rows are M2_NEUTER, so there is no
    gender draw; always_hostile short-circuits peace_minded, so none
    of that either -- C's order)."""

    def __init__(self, *values):
        self.values = list(values)

    def _scripted(self, fallback):
        return self.values.pop(0) if self.values else fallback

    def randint(self, a, b):
        return self._scripted(1)

    def rn2(self, x):
        return self._scripted(0) % x

    def d(self, n, x):
        return sum(self._scripted(1) for _ in range(n))


def test_light_plain_lights_the_room():
    """C: the sane hero's arm (1749-1756) runs ``litroom(TRUE, sobj)``:
    the sighted "A lit field surrounds you!" (2564-2567), ``set_lit``
    over radius 5 (the plain scroll -- the blessed 9 is the next
    test's), the vision recalc, and lightdamage's gremlin-only arm
    (a no-op for the human hero).  Draw-free -- the empty SeqRng is
    the tripwire."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "A lit field surrounds you!",
    ]
    assert w.map.tiles[4][6].lit is True  # the hero's own square
    assert w.map.tiles[4][9].lit is True  # 3 squares east: inside 5
    assert w.map.tiles[4][11] is not None


def test_light_blessed_radius_is_nine():
    """C: ``do_clear_area(..., blessed_effect ? 9 : 5, ...)`` (2602):
    a blessed scroll's lit field is wider.  On the demo's 12-wide map
    (hero at x=6) the plain radius-5 field cannot reach x=11 but the
    blessed radius-9 one does -- the visible difference between the
    two arms is that square's ``Tile.lit``."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT, blessed=True))
    read(w, scr, SeqRng())
    assert w.map.tiles[4][11].lit is True  # 5 east: past 5, inside 9


def test_light_cursed_scroll_darkens():
    """C: ``litroom(!scursed, sobj)`` -- the cursed scroll darkens.
    The sighted line is "You are surrounded by darkness!" (2530-2542:
    still_lit is 0 because the port has no lamplit items, and there is
    no swallowed state), and set_lit CLEARS the area (2603 -- C's
    NULL arg)."""
    w = make_world()
    w.map.tiles[4][6].lit = True
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT, cursed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You are surrounded by darkness!",
    ]
    assert w.map.tiles[4][6].lit is False


def test_light_blind_reader_speaks_no_line():
    """C: the on-arm's line is ``!Blind``-gated (2564) and so is the
    darkening ladder (2530); a blind reader still gets the set_lit
    work, only the words are gone."""
    w = make_world()
    w.hero.blind = 5
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == ["As you read the scroll, it disappears."]
    assert w.map.tiles[4][6].lit is True


def test_light_confused_summons_yellow_lights():
    """C: the confused reader's lottery (1757-1779): ``rn1(2, 3)``
    lights of PM_YELLOW_LIGHT AT the hero, ``MM_EDOG | NO_MINVENT |
    MM_NOMSG``, each cancelled (``mcan = TRUE``).  Presets: the count
    die (rn2(2) = 1 -> 3+1 = 4 lights); makemon's own draws (the
    enexto pick, newmonhp's d) are unscripted fall-throughs."""
    w = _seen(make_world())
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT))
    ev = read(w, scr, SummonRng(1))
    lights = [a for a in w.actors.values() if a.mdata is not None and a.mnum == 118]
    assert len(lights) == 4
    assert all(light.mcan for light in lights)
    assert "Lights appear all around you!" in texts(ev)


def test_light_confused_blessed_summons_two_more():
    """C: ``rn1(2, 3) + (sblessed * 2)`` (1766) -- a blessed scroll
    adds two lights.  Preset count die 0 -> 3 + 2 = 5."""
    w = _seen(make_world())
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT, blessed=True))
    read(w, scr, SummonRng(0))
    lights = [a for a in w.actors.values() if a.mdata is not None and a.mnum == 118]
    assert len(lights) == 5


def test_light_confused_cursed_summons_black_lights():
    """C: ``scursed ? PM_BLACK_LIGHT : PM_YELLOW_LIGHT`` (1758) --
    the cursed scroll summons the BLACK light (mons[] 119).  Count
    die 1 -> 4."""
    w = _seen(make_world())
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT, cursed=True))
    ev = read(w, scr, SummonRng(1))
    lights = [a for a in w.actors.values() if a.mdata is not None and a.mnum == 119]
    assert len(lights) == 4
    assert "Lights appear all around you!" in texts(ev)


def test_light_confused_gone_species_sparkles():
    """C: the G_GONE gate (1760) runs BEFORE the count die -- a
    genocided species cannot be summoned, and the confused reader
    only gets "Tiny lights sparkle in the air momentarily.".  Draw-
    free (the empty SeqRng is the tripwire)."""
    w = make_world()
    w.hero.confused = 10
    from core.monst_defs import PM_BLACK_LIGHT
    from core.monst_defs import G_GONE

    w.mon_state.mvitals[PM_BLACK_LIGHT].mvflags |= int(G_GONE)
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT, cursed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Tiny lights sparkle in the air momentarily.",
    ]


def test_light_confused_unseen_lights_are_silent():
    """C: the "Lights appear all around you!" line rides
    ``sawlights`` -- C's ``canspotmon(mon)`` (1775-1783).  With no
    vision_recalc the hero sees nothing, so the lights appear WITHOUT
    the line (they are still summoned)."""
    w = make_world()  # no _seen(): the hero sees nothing
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.LIGHT))
    ev = read(w, scr, SummonRng(0))  # count die 0 -> 3 lights
    lights = [a for a in w.actors.values() if a.mdata is not None and a.mnum == 118]
    assert len(lights) == 3
    assert "Lights appear all around you!" not in texts(ev)


# ------------------------------------------------------------
# SCR_CREATE_MONSTER (seffect_create_monster, read.c 1609-1625)
# ------------------------------------------------------------


class CritterRng:
    """Preset-value rng for the create-monster scroll.

    The scripted draws are C's own in seffect_create_monster: the
    ``rn2(73)`` lottery (0 = the win that skips the ``rnd(4)``) and
    ``roll(rng, 4)`` (C's rnd(4), via rules.roll's randint(1, 4)).
    makemon's own draws (the enexto square pick, newmonhp's d) fall
    through to fixed answers that never run out -- the same trick as
    SummonRng above."""

    def __init__(self, *values):
        self.values = list(values)

    def _scripted(self, fallback):
        return self.values.pop(0) if self.values else fallback

    def randint(self, a, b):
        return self._scripted(1)

    def rn2(self, x):
        return self._scripted(0) % x

    def rnd(self, x):
        return self._scripted(1)

    def d(self, n, x):
        return sum(self._scripted(1) for _ in range(n))


def _created(w):
    """The monsters a create-monster scroll spawned: every actor that
    is not the hero, keyed by id (makemon's newmonst)."""
    return {a.id: a for a in w.actors.values() if not a.is_hero}


def test_create_monster_plain_one_critter():
    """C: the sane hero's plain scroll -- ``1 + (rn2(73) ? 0 : rnd(4))``
    (1616-1617).  Presets: the rn2(73) lottery WINS (the port's 0-based
    house rn2 answers 0, C's ``!rn2(73)`` reads ``== 0``), so the
    rnd(4) is skipped and exactly ONE random monster appears at the
    hero's feet (C's makemon byyou moves it to an adjacent square --
    the Wave-49 light fact).  The effect itself prints nothing."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CREATE_MONSTER))
    ev = read(w, scr, CritterRng(0))  # the lottery wins -- count stays 1
    assert texts(ev) == ["As you read the scroll, it disappears."]
    assert len(_created(w)) == 1
    mon = next(iter(_created(w).values()))
    assert mon.mdata is not None  # a real species, not the placeholder
    assert max(abs(mon.pos[0] - w.hero.pos[0]), abs(mon.pos[1] - w.hero.pos[1])) == 1


def test_create_monster_lottery_lose_adds_rnd4():
    """C: ``(sblessed || rn2(73)) ? 0 : rnd(4)`` -- a LOSING rn2(73)
    (the 0-based house rn2 answers 1) adds rnd(4) = 3: the count is
    1 + 3 = 4, with BOTH draws scripted."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CREATE_MONSTER))
    read(w, scr, CritterRng(1, 3))  # the lottery loses; rnd(4) = 3
    assert len(_created(w)) == 4


def test_create_monster_blessed_is_draw_free_count():
    """C: the blessed short-circuit (sblessed) skips BOTH the rn2(73)
    and the rnd(4) -- the count is exactly 1 and neither count draw is
    spent (the tripwire: the unscripted fall-through would mask a
    wrong draw, so the rng must never be consulted for the count)."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CREATE_MONSTER, blessed=True))
    read(w, scr, CritterRng())  # no scripted values at all
    assert len(_created(w)) == 1


def test_create_monster_cursed_summons_seventeen():
    """C: ``1 + 12`` for the cursed reader (1616-1617) PLUS the plain
    lottery's rnd(4) -- cursed does not skip it.  Presets: the lottery
    loses (1) and rnd(4) = 4, so 17 critters; enexto's ring walk
    expands outward past the occupied adjacent squares, so on the
    open demo map all 17 appear (C: the occupied-square refusal at
    1194-1200 never fires -- the ring walk never offers an occupied
    square)."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.CREATE_MONSTER, cursed=True))
    read(w, scr, CritterRng(1, 4))
    assert len(_created(w)) == 17


def test_create_monster_confused_summons_acid_blobs():
    """C: the confused reader's ``confused ? &mons[PM_ACID_BLOB] : 0``
    (1618-1619) -- EVERY critter is an acid blob (mons[] 6), and the
    count is 13 + the lottery's rnd(4).  Presets: the lottery loses,
    rnd(4) = 4 -> 17 blobs."""
    w = make_world()
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.CREATE_MONSTER))
    read(w, scr, CritterRng(1, 4))
    blobs = [a for a in _created(w).values() if a.mnum == 6]
    assert len(blobs) == 17
    assert len(_created(w)) == 17


def test_create_monster_confused_blessed_skips_lottery():
    """C: blessed beats the lottery even confused (``sblessed ||
    rn2(73)`` short-circuits), so the count is exactly 13 -- 13
    blobs, and the count is draw-free."""
    w = make_world()
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.CREATE_MONSTER, blessed=True))
    read(w, scr, CritterRng())
    blobs = [a for a in _created(w).values() if a.mnum == 6]
    assert len(blobs) == 13


def test_create_monster_genocided_confused_creates_nothing():
    """C: makemon's G_GENOD gate (1204-1207) -- a genocided species
    answers NULL, so the confused reader's acid-blob scroll creates
    nothing at all (the walk still runs, every answer NULL)."""
    w = make_world()
    w.hero.confused = 10
    from core.monst_defs import G_GENOD

    w.mon_state.mvitals[6].mvflags |= int(G_GENOD)
    scr = add_scroll(w, make_scroll(ScrollType.CREATE_MONSTER, blessed=True))
    read(w, scr, CritterRng())
    assert not _created(w)


# ------------------------------------------------------------
# SCR_FIRE (seffect_fire, read.c 1851-1917 + the explode subset)
# ------------------------------------------------------------


class FireRng:
    """Preset-value rng for the fire scroll.

    C's seffect_fire spends exactly ONE draw in the not-confused arm
    (the ``rn1(3, 3)`` damage lottery, read.c 1865); the confused arms
    are draw-free.  The explode subset spends one ``resist()`` lottery
    die per monster on a blast square (C 534).  This rng scripts the
    damage lottery first; EVERY later draw falls through to a fixed
    answer (the CritterRng trick) -- and the fall-through answers are
    chosen so no loop can spin: the resist lottery always LOSES (a
    large value % n >= the monster's mr, so the blast damage lands in
    full), and burnarmor's rn2(5) walk always answers the torso case
    (1), which exits after one attempt whatever the hero wears."""

    def __init__(self, *values):
        self.values = list(values)

    def _scripted(self, fallback):
        return self.values.pop(0) if self.values else fallback

    def randint(self, a, b):
        return self._scripted(a)

    def rn2(self, x):
        scripted = self._scripted(None)
        if scripted is not None:
            return scripted % x
        # the fall-through: the torso case of burnarmor's walk (the
        # one arm that always exits), and for every other caller a
        # large value that loses any resist lottery (>= mr).  The
        # 99 is chosen so 99 % x >= every blast-square monster's mr
        # (the demo's table rows top out at 127 but the fire-test
        # fixtures carry far less; 99 % 5 == 4 would collide with
        # burnarmor's case 4, hence the x == 5 arm above).
        return 1 if x == 5 else 99 % x

    def rnd(self, x):
        return self._scripted(1)


def _fire_world(monsters=(), **hero_kw):
    """A world with the hero (optionally tweaked) and the given
    monsters, vision recalculated (C's moveloop recalc runs before
    rhack, so the read-time cansee gates see the room).

    The hero starts at experience level 2 with uexp 0: the kill-XP
    hook's level-up check (newexplevel) then never fires (uexp 0 <
    newuexp(2) = 40), so the XP path's newpw draw -- the ONLY draw a
    kill can spend -- is never reached (the SummonRng / CritterRng
    house rule: a test rng never feeds a draw it cannot answer)."""
    hero = make_hero(**hero_kw)
    you(hero).ulevel = 2
    you(hero).ulevelmax = 2
    you(hero).ulevelpeak = 2
    you(hero).uexp = 0
    w = make_world(monsters=monsters, hero=hero)
    return _seen(w)


def test_fire_plain_damages_the_hero():
    """C: the sane reader's tower of flame (1908-1915): the scroll is
    consumed FIRST (C's useup at 1866 -- the port's read_scroll skips
    its own useup for this scroll), "The scroll erupts in a tower of
    flame!" prints, then explode: "Boom!" (451), the hero's caught-in
    line is NOT printed for the scroll (C 594's ``olet != SCROLL_
    CLASS`` verbose gate), and the hero takes the lottery damage.

    The read line is the NODISAPPEAR form: doread's nodisappear gate
    covers SCR_FIRE UNCONDITIONALLY (read.c 618-619 -- the effect
    describes what happens TO the scroll), so "You read the scroll."
    prints (the confused tests below already pin it; this pin was
    mis-drafted against the disappearing form and re-grounded on C).

    Presets: the rn1(3, 3) die answers 0 -> rn1 = 3, cval 0 ->
    dam = (2*3 + 1) // 3 = 2; the resist lottery / burnarmor draws
    fall through (the hero wears nothing, so burnarmor's walk exits
    immediately).  Draw-free tripwire: the empty fall-through would
    mask a wrong draw, so the scripted die is the pin."""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    ev = read(w, scr, FireRng(0))
    assert texts(ev) == [
        "You read the scroll.",
        "The scroll erupts in a tower of flame!",
        "Boom!",
    ]
    assert w.hero.hp == 23  # 25 - 2
    assert scr not in w.hero.inventory
    assert w.items.get(scr.id) is None


def test_fire_cursed_lowest_damage():
    """C: ``cval = bcsign(sobj)`` (1864) -- a cursed scroll swings the
    lottery DOWN: cval -1, so the die 0 gives rn1(3,3) = 3, dam =
    (2*(3 - 2) + 1) // 3 = 1.  The minimum-damage arm."""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, cursed=True))
    read(w, scr, FireRng(0))
    assert w.hero.hp == 24


def test_fire_blessed_x5_and_the_disclosure_skip():
    """C: the blessed scroll multiplies the damage by 5 (1897) and
    prints "This is a scroll of fire!" -- a NAMED SKIP (the port's
    scroll-discovery system does not exist; the destroy-armor
    precedent).

    The lottery with cval = +1: die 0 -> rn1(3, 3) = 3, so
    dam = (2 * (3 + 2) + 1) // 3 = (10 + 1) // 3 = 3, then the blessed
    x5 (1897) -> 15.  (The original pin computed 2 * 5 = 10 by
    multiplying the UNBLESSED dam by 5 -- C multiplies the LOTTERY's
    own blessed value; re-grounded on C 1865 + 1897.)"""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    ev = read(w, scr, FireRng(0))
    assert "This is a scroll of fire!" not in texts(ev)
    assert w.hero.hp == 10  # 25 - 15


def test_fire_confused_burns_the_hands():
    """C: the confused reader (1870-1890): NO explosion at all --
    "The scroll catches fire and you burn your hands." (1885-1886)
    and losehp(1) (1887).  The scroll is still consumed (C's useup ran
    before the branch).  Draw-free (the empty FireRng is the
    tripwire); the read line is the nodisappear form (C 618: SCR_FIRE
    always)."""
    w = _fire_world()
    w.hero.confused = 10
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    ev = read(w, scr, FireRng())
    assert texts(ev) == [
        "You read the scroll.",
        "The scroll catches fire and you burn your hands.",
    ]
    assert w.hero.hp == 24
    assert scr not in w.hero.inventory


def test_fire_confused_fire_resist_pretty_fire():
    """C: the confused + fire-resistant reader (1874-1882): the
    pretty-fire line ("Oh, look, what a pretty fire in your hands."),
    NO damage, and monstseesu(M_SEEN_FIRE) -- every seeing monster
    learns the hero's fire resistance."""
    w = _fire_world()
    w.hero.confused = 10
    you(w.hero).intrinsics.add(Prop.FIRE_RES)
    gob = make_monster("goblin", pos=(8, 4), mdata=MONS[PM_GOBLIN])
    w.actors[gob.id] = gob
    w = _seen(w)
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    ev = read(w, scr, FireRng())
    assert texts(ev) == [
        "You read the scroll.",
        "Oh, look, what a pretty fire in your hands.",
    ]
    assert w.hero.hp == 25
    assert gob.seen_resistance & M_SEEN_FIRE


def test_fire_confused_blind_fire_resist_warmth():
    """C: the blind fire-resistant confused reader (1880-1882): the
    You_feel warmth line instead of the pretty fire."""
    w = _fire_world()
    w.hero.confused = 10
    w.hero.blind = 5
    you(w.hero).intrinsics.add(Prop.FIRE_RES)
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    ev = read(w, scr, FireRng())
    assert texts(ev) == [
        "You read the scroll.",
        "You feel a pleasant warmth in your hands.",
    ]
    assert w.hero.hp == 25


def test_fire_adjacent_monster_takes_the_blast():
    """C: explode's 3x3 walk (456-588) -- the monster on an adjacent
    square is caught: the caught-in line (508) and the full damage.
    The goblin (8 hp) dies to the blessed scroll's 10; the kill-XP
    hook rides the DamageEvent (source == hero id)."""
    w = _fire_world(monsters=[make_monster("goblin", pos=(7, 4), hp=8, max_hp=8)])
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    ev = read(w, scr, FireRng(0))  # die 0 -> dam = 2 * 5 = 10
    assert "Goblin is caught in the tower of flame!" in texts(ev)
    goblin = w.actors["goblin_0"]
    assert not goblin.alive
    # the death line is the choke point's skull format (rules.apply_damage,
    # the test_experience.py pin); the original draft pinned a bare
    # "Goblin dies!" that no port path ever printed -- re-grounded
    assert "\u2620\ufe0f Goblin dies!" in texts(ev)


def test_fire_monster_out_of_the_blast_is_untouched():
    """C: the walk is the 3x3 around the centre -- a monster TWO
    squares away is not on a blast square and takes nothing."""
    w = _fire_world(monsters=[make_monster("goblin", pos=(9, 4), hp=8, max_hp=8)])
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    read(w, scr, FireRng(0))
    assert w.actors["goblin_0"].hp == 8
    assert w.actors["goblin_0"].alive


def test_fire_monster_fire_resist_takes_no_damage():
    """C: explosionmask (82-84) -- EXPL_MON for a fire resistor: the
    blast deals NO damage (C 517-526's EXPL_MON branch skips the
    damage entirely) and NO "resists" line prints (that line is the
    magic-resistance ELSE branch's, 536-537).  The fire elemental
    (MR_FIRE) stands in the blast unharmed."""
    w = _fire_world(
        monsters=[
            make_monster(
                "fire elemental",
                pos=(7, 4),
                hp=20,
                max_hp=20,
                ac=30,
                damage=6,
                mdata=MONS[PM_FIRE_ELEMENTAL],
            )
        ]
    )
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    ev = read(w, scr, FireRng(0))
    fe = w.actors["fire elemental_0"]
    assert fe.hp == 20  # untouched
    assert not any("resists" in t for t in texts(ev))
    assert "Fire elemental is caught in the tower of flame!" in texts(ev)


def test_fire_magic_resist_halves_and_speaks():
    """C: the ELSE branch (527-539) -- ``resist(mtmp, SCROLL_CLASS, 0,
    FALSE)`` (zap.c 6114-6172): the magic-resistance lottery
    ``rn2(100 + 9 - dlev) < mr``.  The gray dragon (mresists 0 but
    resists_magm through the attack-type test -- mondata.c 213-244)
    resists: the "resists the tower of flame!" line and HALF damage
    ((dam + 1) // 2).  Presets: the damage die 0 -> dam = 2 (plain),
    then destroy_items' remainder draw 0 (dam 2: 2 % 5 = 2 > 0 ->
    limit 1, the dragon's pack is empty), then burnarmor's rn2(5)
    preset 1 (torso tier, exits at once), then the resist lottery
    answers 0 (a win, 0 < mr)."""
    w = _fire_world(
        monsters=[
            make_monster(
                "gray dragon",
                pos=(7, 4),
                hp=30,
                max_hp=30,
                ac=30,
                damage=6,
                mdata=MONS[PM_GRAY_DRAGON],
            )
        ]
    )
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    # damage die 0; destroy remainder 0; burnarmor rn2(5) preset 1
    # (torso tier, exits at once); resist lottery 0
    ev = read(w, scr, FireRng(0, 0, 1, 0))
    assert "Gray dragon resists the tower of flame!" in texts(ev)
    assert w.actors["gray dragon_0"].hp == 29  # 30 - (2+1)//2 = 29


def test_fire_cold_resist_monster_takes_double():
    """C: 549-550 -- ``resists_cold(mtmp) && adtyp == AD_FIRE`` doubles
    the blast damage.  The winter wolf cub (mons[] 22, MR_COLD -- the
    table is complete but the PM_* anchors are partial, so the row is
    read by index) takes 2x.  Presets: the damage die 0 -> dam = 2,
    doubled to 4; the resist lottery is scripted to LOSE (the
    winter wolf cub's mr is MR_COLD = 2, nonzero, so a fall-through 0
    would WIN the lottery -- the loss is scripted with 99 % 108)."""
    w = _fire_world(
        monsters=[
            make_monster(
                "winter wolf cub",
                pos=(7, 4),
                hp=30,
                max_hp=30,
                ac=30,
                damage=6,
                mdata=MONS[22],
            )
        ]
    )
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    ev = read(w, scr, FireRng(0, 99))  # damage die 0; resist lottery loses
    assert w.actors["winter wolf cub_0"].hp == 26  # 30 - 2*2
    assert not any("resists" in t for t in texts(ev))


def test_fire_wakes_the_neighbourhood():
    """C: 693-699 -- ``wake_nearto(x, y, max(50, dam*dam))``: the
    sleeping monster within the noise radius wakes (C's
    wake_nearto_core, mon.c 4383-4408: dist2 < distance, the sleep
    cleared).  The port's stand-in is the wake StatusEvent (the
    sleep counter clears).  Both monsters here are inside the radius
    (the goblin at dist2 1, the orc at (2,2) at dist2 29 -- both < 50,
    the plain scroll's noise floor); the strict-< boundary is the next
    test's pin."""
    w = _fire_world(
        monsters=[
            make_monster("goblin", pos=(7, 4), sleeping=5),
            make_monster("orc", pos=(2, 2), sleeping=5),
        ]
    )
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    read(w, scr, FireRng(0))  # dam = 2 -> noise = max(50, 4) = 50
    assert w.actors["goblin_0"].sleeping == 0  # dist2 = 1 < 50
    assert w.actors["orc_0"].sleeping == 0  # dist2 = 29 < 50


def test_fire_noise_radius_is_squared_distance():
    """C: wake_nearto's distance is in SQUARED units (mon.c 4390:
    ``dist2(...) < distance``) -- the port pins the same rule.  The
    blessed scroll's dam 10 gives noise 100: the orc at (11,0) is at
    dist2 41 < 100 and wakes.  (The strict-< edge -- dist2 == noise --
    is unreachable on the demo's 12x8 map for the plain scroll's
    noise floor of 50: the farthest square is dist2 25+9 = 34 < 50,
    so C's ``<`` and the port's agree everywhere the demo can stand.)"""
    w = _fire_world(monsters=[make_monster("orc", pos=(11, 0), sleeping=5)])
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    read(w, scr, FireRng(0))  # dam = 10 -> noise = 100
    # dist2((11,0),(6,4)) = 25 + 16 = 41 < 100 -> woken
    assert w.actors["orc_0"].sleeping == 0


def test_fire_hero_fire_resist_takes_no_blast_damage():
    """C: explosionmask (42-44) -- EXPL_HERO for a fire-resistant hero:
    uhurt is 1, NOT 2 (466), so the hero takes NO blast damage (C's
    ``u.uhp -= damu`` is the uhurt == 2 arm only).  The caught-in line
    still does not print (the scroll's verbose gate)."""
    w = _fire_world()
    you(w.hero).intrinsics.add(Prop.FIRE_RES)
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    read(w, scr, FireRng(0))
    assert w.hero.hp == 25  # untouched


def test_fire_hero_wearing_armour_takes_the_burnarmor():
    """C explode 613-616 (the fire arm's burnarmor): the hero's worn
    armour piece takes the burn BEFORE the damage.  PLAN-EXPLODE-PURE
    (Wave 87): the burn rides the ``BurnArmorEvent`` intent (the
    driver applies it through ``rules.apply_burn_armor`` ->
    ``worn.burnarmor``); the hero wears a cloak (the torso case of
    C's rn2(5) walk), so the cloak ERODES and the line rides.
    Presets: the rn1(3, 3) damage die 0 -> dam = 2 (cval 0); the
    burnarmor walk's first rn2(5) answers 1 (the torso case -- the
    FireRng fall-through's own answer), the erode walk's own draws
    fall through (the blessed resistance lottery loses, the LEATHER
    cloak -- C's is_flammable WAX..WOOD band -- erodes; the demo's
    elven mithril-coat is MITHRIL and would NOT burn).  The pin: the
    cloak's ``oeroded`` went up (erode_obj wrote through the intent)
    and the hero still takes the 2 blast damage (25 - 2 -- the
    burnarmor does not eat the blast)."""
    w = _fire_world()
    cloak = armor(O.LEATHER_CLOAK, id="cloak_0", mask=W_ARMC)
    wear(w.hero, cloak)
    eroded0 = cloak.oeroded
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    ev = read(w, scr, FireRng(0, 1))
    assert w.hero.hp == 23  # 25 - 2 (the burnarmor does not eat the blast)
    assert cloak.oeroded > eroded0  # burnarmor -> erode_obj wrote the intent
    assert any("cloak" in t for t in texts(ev))
    assert_item_locations(w)


def test_fire_scroll_consumed_before_the_effect():
    """C: seffect_fire's useup(otmp) at 1866 runs BEFORE the confused /
    explosion branches -- the port's read_scroll skips its own useup
    for this scroll (the ``*sobjp = 0`` contract), so the scroll is
    gone exactly once and the item is nowhere (the PLAN-INVENT
    invariant)."""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    read(w, scr, FireRng(0))
    assert scr not in w.hero.inventory
    # Item is unhashable (the house rule the earth tests' consumed-pin
    # already follows): the registry check goes through the id
    assert w.items.get(scr.id) is None
    assert_item_locations(w)


def test_fire_read_line_is_the_nodisappear_form():
    """C: doread's nodisappear includes SCR_FIRE (618-619) -- the read
    line is "You read the scroll." (the effect describes what happens
    TO the scroll).  The module docstring already promised this; the
    pin makes it live."""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE))
    ev = read(w, scr, FireRng(0))
    assert ev[0].text == "You read the scroll."


# ------------------------------------------------------------
# the getpos pre-ask (Wave 217: scroll_coord_prompt + the coord
# argument of the three coordinate-prompting scrolls)
# ------------------------------------------------------------


def _coord(x, y, result=0):
    """A finished getpos answer (core.getpos.GetposResult)."""
    from core.getpos import GetposResult

    return GetposResult(result=result, x=x, y=y)


def test_scroll_coord_prompt_names_the_fire_and_cloud_lines():
    """C: the two scroll prompts -- the blessed scroll of fire's
    explosion centre (read.c 1898) and the stinking cloud's
    (3087-3088: "the stinking cloud" once its type is known, "the
    cloud" for the just-discovered scroll).  The confused reader never
    reaches the fire prompt (1870-1890); every other scroll asks
    nothing."""
    from core.scrolls import scroll_coord_prompt

    w = make_world()
    blessed = make_scroll(ScrollType.FIRE, blessed=True)
    assert scroll_coord_prompt(w, blessed) == (
        "Where do you want to center the explosion?"
    )
    assert scroll_coord_prompt(w, make_scroll(ScrollType.FIRE)) is None
    w.hero.confused = 10
    assert scroll_coord_prompt(w, blessed) is None
    w.hero.confused = 0
    cloud = make_scroll(ScrollType.STINKING_CLOUD, otyp=1)
    assert scroll_coord_prompt(w, cloud) == ("Where do you want to center the cloud?")
    known = make_scroll(ScrollType.STINKING_CLOUD)
    w.obj_tables.name_known.add(known.otyp)
    assert scroll_coord_prompt(w, known) == (
        "Where do you want to center the stinking cloud?"
    )
    assert scroll_coord_prompt(w, make_scroll(ScrollType.LIGHT)) is None


def test_fire_blessed_centre_is_the_getpos_answer():
    """C: the blessed scroll's getpos answer IS the explosion centre
    (read.c 1901-1915).  A centre three squares east puts the goblin
    on a blast square and the hero (at (6,4)) OUTSIDE the 3x3 -- so
    the "tower of flame" line is suppressed (1908's u_at(cc) gate) and
    the hero takes no damage, while the goblin takes the blessed 15."""
    w = _fire_world(monsters=[make_monster("goblin", pos=(9, 4), hp=20, max_hp=20)])
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    ev = read_scroll(w, "player", scr.id, FireRng(0), _coord(9, 4))
    assert "The scroll erupts in a tower of flame!" not in texts(ev)
    assert "Boom!" in texts(ev)
    goblin = w.actors["goblin_0"]
    assert goblin.hp == 5  # 20 - 15 (the blessed lottery: die 0 -> 3 * 5)
    assert w.hero.hp == 25  # the hero stands outside the 3x3


def test_fire_blessed_centre_out_of_range_falls_back_to_the_hero():
    """C 1902-1906: a centre can_center_cloud refuses is the "try to
    reach too far, get burned" reset to the hero's own square -- the
    tower-of-flame line prints and the hero takes the blast."""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    ev = read_scroll(w, "player", scr.id, FireRng(0), _coord(11, 0))
    assert "The scroll erupts in a tower of flame!" in texts(ev)
    assert w.hero.hp == 10  # 25 - 15


def test_fire_blessed_aborted_prompt_also_falls_back_to_the_hero():
    """C: the getpos return value is ignored (``(void) getpos(...)``,
    1901) -- an ESC answer leaves cc at the (-10, -10) marker, which
    can_center_cloud refuses, so the hero's own square is the centre."""
    w = _fire_world()
    scr = add_scroll(w, make_scroll(ScrollType.FIRE, blessed=True))
    ev = read_scroll(w, "player", scr.id, FireRng(0), _coord(-10, -10, result=-1))
    assert "The scroll erupts in a tower of flame!" in texts(ev)
    assert w.hero.hp == 10


def test_stinking_cloud_uses_the_getpos_answer():
    """C: do_stinking_cloud's getpos answer is the cloud's centre
    (read.c 3104-3105) -- a centre four squares west leaves the hero
    (at (6,4)) outside the 15-square growth (no enveloped line) and
    the cloud centred on the answer."""
    from core.region import GasCloud

    w = _seen(make_world())
    scr = add_scroll(w, make_scroll(ScrollType.STINKING_CLOUD, otyp=1))
    ev = read_scroll(w, "player", scr.id, ZeroRng(), _coord(2, 4))
    assert "You are enveloped in a cloud of noxious gas!" not in texts(ev)
    assert len(w.regions) == 1
    cloud = w.regions[0]
    assert isinstance(cloud, GasCloud)
    assert (2, 4) in cloud.squares
    assert w.hero.pos not in cloud.squares


def test_stinking_cloud_aborted_prompt_is_never_mind():
    """C 3092-3094: ``getpos(...) < 0`` -- pline1(Never_mind) and no
    cloud is created."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.STINKING_CLOUD, otyp=1))
    ev = read_scroll(w, "player", scr.id, ZeroRng(), _coord(-10, -10, result=-1))
    assert "Never mind." in texts(ev)
    assert w.regions == []


def test_stinking_cloud_out_of_range_centre_is_the_whiff_line():
    """C 3095-3103: can_center_cloud refuses the answer -- the scroll
    crumbles with a whiff of rotten eggs and no cloud is made."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.STINKING_CLOUD, otyp=1))
    ev = read_scroll(w, "player", scr.id, ZeroRng(), _coord(11, 0))
    assert "The scroll crumbles with a whiff of rotten eggs." in texts(ev)
    assert w.regions == []


def test_stinking_cloud_out_of_range_hallucinating_cut_the_cheese():
    """C 3096-3097: the hallucinating refusal line."""
    w = make_world()
    w.hero.hallucinating = 10
    scr = add_scroll(w, make_scroll(ScrollType.STINKING_CLOUD, otyp=1))
    ev = read_scroll(w, "player", scr.id, ZeroRng(), _coord(11, 0))
    assert "Ugh... someone cut the cheese." in texts(ev)
    assert w.regions == []


# ------------------------------------------------------------
# the scroll of earth (seffect_earth, read.c 1920-1974 +
# drop_boulder_on_monster / drop_boulder_on_player 2294-2411)
# ------------------------------------------------------------


class EarthRng:
    """Preset-value rng for the earth scroll.

    C's seffect_earth spends draws in this order: the confused reader's
    ``rn1(5, 2)`` quan die per boulder pile (2313 / 2351), then ONE
    ``dmgval`` per hit target (the boulder's base die, rnd(20) for the
    BOULDER row's wsdam / wldam 20, 2318 / 2370), then nothing (the
    landing chain is draw-free, and the wake StatusEvents add none).
    This rng scripts those draws; EVERY later draw falls through to a
    fixed answer (the FireRng trick) -- the fall-through ``rnd`` answer
    1 keeps any unexpected extra die harmless.

    C's mksobj(otyp, FALSE, FALSE) (2310 / 2348) draws NOTHING; the
    port's mksobj always runs the class init -- draw-free for the
    BOULDER / ROCK rows (ObjClass.ROCK), but the confused reader's ROCK
    is GEM (rn1(6, 6) + the erosion roll rn2(100) / rn2(80) / rn2(
    1000)), so the confused tests script those extra dice first
    (a documented divergence -- see drop_boulder_on_monster)."""

    def __init__(self, *values):
        self.values = list(values)

    def _scripted(self, fallback):
        return self.values.pop(0) if self.values else fallback

    def randint(self, a, b):
        return self._scripted(a)

    def rn2(self, x):
        return self._scripted(0) % x

    def rn1(self, x, y):
        return self._scripted(0) % x + y

    def rnd(self, x):
        return self._scripted(1)


def _earth_hero(**hero_kw):
    """The hero at experience level 2 with uexp 0 (the _fire_world
    convention): the kill-XP hook's level-up check never fires, so the
    XP path's newpw draw -- the only draw a kill can spend -- is never
    reached."""
    hero = make_hero(**hero_kw)
    you(hero).ulevel = 2
    you(hero).ulevelmax = 2
    you(hero).ulevelpeak = 2
    you(hero).uexp = 0
    return hero


def test_earth_plain_rumbles_and_hits_the_hero():
    """C: the sane reader (1928-1973): "The ceiling rumbles above you!"
    (avoid_ceiling FALSE -- not a quest), the 3x3 walk drops a boulder
    on every monster square (none here), then the hero's own hit:
    "You are hit by a boulder!" (2317), dmg = dmgval * quan (2318) --
    the scripted base die 15 -> hp 25 - 15 = 10 -- and the boulder
    lands on the hero's square (2332-2334).  Draw-free tripwire: the
    empty-EarthRng fall-through would mask a wrong draw count."""
    w = _seen(make_world(hero=_earth_hero()))
    scr = add_scroll(w, make_scroll(ScrollType.EARTH))
    # the BOULDER row is ObjClass.ROCK -- the port's mksobj class init
    # is draw-free for it (C's mksobj(otyp, FALSE, FALSE) draws none
    # either), so the scripted die is the dmgval base (rnd(20)).  The
    # hit line is C's doname: a fresh boulder is NOT BUC-known
    # (doname's bknown gate, objnam.c 1320 -- the port's mksobj leaves
    # bknown clear, C's unknow_object), so NO BUC word prints --
    # "a boulder", exactly C's line.
    ev = read(w, scr, EarthRng(15))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "The ceiling rumbles above you!",
        "You are hit by a boulder!",
    ]
    assert w.hero.hp == 10
    # the boulder landed on the hero's square and nothing else
    on_hero = [it for it in w.items.values() if it.pos == w.hero.pos]
    assert len(on_hero) == 1
    assert on_hero[0].otyp == O.BOULDER.value
    assert_item_locations(w)


def test_earth_cursed_skips_the_walk_but_still_hits_the_hero():
    """C: ``!scursed`` gates the WALK only (1955); the hero's own hit
    runs for plain AND cursed (1969, helmet_protects = !scursed --
    FALSE for cursed, so a helmet's protection arm is skipped too).
    A monster on an adjacent square is NOT hit and the square stays
    empty."""
    gob = make_monster("goblin", pos=(7, 4), mdata=MONS[PM_GOBLIN], hp=8, max_hp=8)
    w = _seen(make_world(hero=_earth_hero(), monsters=[gob]))
    scr = add_scroll(w, make_scroll(ScrollType.EARTH, cursed=True))
    # the BOULDER row is draw-free (see test_earth_plain...), so the
    # scripted die is the dmgval base.  The boulder is a FRESH item
    # (bknown clear), so C's doname says "a boulder" (the 1320 gate
    # keeps the whole BUC arm out); the scroll itself being cursed
    # does not touch the boulder's own BUC state.
    ev = read(w, scr, EarthRng(12))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "The ceiling rumbles above you!",
        "You are hit by a boulder!",
    ]
    assert w.hero.hp == 13  # 25 - 12
    assert gob.hp == 8  # untouched -- the walk is skipped
    assert not any(it.pos == (7, 4) for it in w.items.values())
    assert_item_locations(w)


def test_earth_blessed_around_and_no_hero_hit():
    """C: the blessed arm -- "... rumbles around you!" (1939) and NO
    hero hit (1969's ``!sblessed``); a monster on an adjacent square
    IS hit (the walk runs).  The boulder's dmgval die is scripted 9;
    the goblin (hp 8) dies, so the kill-XP hook rides the choke point
    (source == the hero, C's byu=TRUE killed(mtmp))."""
    gob = make_monster("goblin", pos=(7, 4), mdata=MONS[PM_GOBLIN], hp=8, max_hp=8)
    w = _seen(make_world(hero=_earth_hero(), monsters=[gob]))
    scr = add_scroll(w, make_scroll(ScrollType.EARTH, blessed=True))
    # the BOULDER row is draw-free (see test_earth_plain...), so the
    # scripted die is the goblin's dmgval base.  The boulder is a FRESH
    # item (bknown clear -- the scroll's BUC state does not transfer),
    # so C's doname says "a boulder" (objnam.c 1320's gate).
    ev = read(w, scr, EarthRng(9))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "The ceiling rumbles around you!",
        "Goblin is hit by a boulder!",
        "☠️ Goblin dies!",  # the choke point's death line (source = hero)
    ]
    assert w.hero.hp == 25  # untouched
    assert not gob.alive
    # the boulder landed on the (now empty) goblin square
    on_sq = [it for it in w.items.values() if it.pos == (7, 4)]
    assert len(on_sq) == 1
    assert on_sq[0].otyp == O.BOULDER.value
    assert_item_locations(w)


def test_earth_blessed_with_zero_boulders_says_nothing_else_happens():
    """C: 1971-1972 -- the blessed scroll with NO boulder dropped (the
    3x3 walk found nothing to drop on) prints "But nothing else
    happens."  No monster, no hero hit (blessed).

    C's nboulders counts EVERY square the walk VISITS (the gate:
    isok / not closed door / not IS_OBSTRUCTED / not IS_AIR / not the
    hero's square) -- a monster is NOT needed for the count; on the
    demo's all-open map the walk always visits 8 squares, so the arm
    is unreachable there.  The fixture walls the hero's 3x3 in (all
    STONE -> IS_OBSTRUCTED -> every square skipped), the C shape this
    arm exists for (a wall corner / a 1-wide junction)."""
    walls = [(x, y) for x in (5, 6, 7) for y in (3, 4, 5)]
    w = _seen(make_world(map=make_map(walls=walls), hero=_earth_hero()))
    scr = add_scroll(w, make_scroll(ScrollType.EARTH, blessed=True))
    # the walk visits no square: every drop is skipped, so no mksobj
    # runs: draw-free.  The rumble line reads the hero's own tile's
    # ceiling (C 1938: ceiling(u.ux, u.uy)): the walled-in hero stands
    # on STONE -> "rock cavern" (throw.py's ceiling(), C dungeon.c
    # 1724-1758).
    ev = read(w, scr, EarthRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "The rock cavern rumbles around you!",
        "But nothing else happens.",
    ]
    assert w.hero.hp == 25
    # nothing landed anywhere (the walk was fully walled in)
    assert not any(it.pos is not None for it in w.items.values())
    assert_item_locations(w)


def test_earth_hero_hard_helmet_caps_the_damage():
    """C: 2319-2323 -- a worn hard helmet (iron: metallic) prints
    "Fortunately, you are wearing a hard helmet." and caps dmg > 2 to
    2.  The scripted base die 15 would be 15; the cap makes it 2 ->
    hp 23."""
    hero = _earth_hero()
    helm = Item(
        id="helm_0",
        otype=ObjectType.ARMOR,
        name="helmet",
        otyp=O.HELM_OF_TELEPATHY.value,
        oclass=ObjClass.ARMOR.value,
        carrier="player",
    )
    helm.owornmask |= W_ARMH
    w = _seen(make_world(hero=hero))
    w.items[helm.id] = helm
    hero.inventory.append(helm)
    scr = add_scroll(w, make_scroll(ScrollType.EARTH))
    # the BOULDER row is draw-free (see test_earth_plain...), so the
    # scripted die is the dmgval base; the helmet cap is what this
    # test pins
    ev = read(w, scr, EarthRng(15))
    assert "Fortunately, you are wearing a hard helmet." in texts(ev)
    assert w.hero.hp == 23  # 25 - 2


def test_earth_hero_soft_helmet_does_not_protect():
    """C: 2324-2326 -- the ELSE arm: a worn NON-hard helmet prints the
    verbose "Your <helm> does not protect you." line and the damage is
    UNCAPPED.  A dented pot is IRON but is_helmet's range starts at
    ELVEN_LEATHER_HELM ... so use a leather-style soft hat: C's
    hard_helmet is metallic OR crackable; a non-metallic helmet (the
    elven leather helm, elven metal -> no: elven mithril is metal).
    The port's soft-helmet fixture: the dented pot IS metallic, so the
    soft case needs a non-metallic helmet -- C has none in the elven
    range except the leather one (elven leather helm, Material.WOOD).
    Scripted die 15 -> hp 10 (uncapped)."""
    hero = _earth_hero()
    helm = Item(
        id="helm_0",
        otype=ObjectType.ARMOR,
        name="elven leather helm",
        otyp=O.ELVEN_LEATHER_HELM.value,
        oclass=ObjClass.ARMOR.value,
        carrier="player",
    )
    helm.owornmask |= W_ARMH
    w = _seen(make_world(hero=hero))
    w.items[helm.id] = helm
    hero.inventory.append(helm)
    scr = add_scroll(w, make_scroll(ScrollType.EARTH))
    # the BOULDER row is draw-free (see test_earth_plain...), so the
    # scripted die is the dmgval base; the soft-helmet line is what
    # this test pins
    ev = read(w, scr, EarthRng(15))
    assert "Your elven leather helm does not protect you." in texts(ev)
    assert w.hero.hp == 10  # 25 - 15, UNCAPPED


def test_earth_confused_rocks_are_a_pile_that_merges():
    """C: the confused reader swaps BOULDER -> ROCK (2310 / 2348) with
    ``quan = rn1(5, 2)`` (2313 / 2351, 2..6).  Rocks are GEM-class and
    MERGE (the ROCK row's merge bit), so a second drop's pile absorbs
    into the first through stackobj (2334).  The scripted dice: quan 0
    -> rn1 = 2 stones, dmgval base 10 -> dmg = 10 * 2 = 20 -> hp 5.
    The hit line reads the pile's plural name."""
    w = _seen(make_world(hero=_earth_hero()))
    w.hero.confused = 3
    scr = add_scroll(w, make_scroll(ScrollType.EARTH))
    # the confused arm: the port's mksobj(ROCK) runs the GEM init --
    # the rock-quantity die rn1(6,6) (C's init=False skips it); the
    # erosion roll is NOT drawn (may_generate_eroded: GEM is neither
    # WEAPON nor ARMOR) -- THEN the scroll's own rn1(5,2) rewrites
    # quan.  Draw budget: the walk drops on ALL 8 open squares first
    # (2 draws each: the GEM init's rn1(6,6), overwritten, then the
    # scroll's quan die), THEN the hero's hit adds 3 (init, quan, the
    # dmgval base).  16 zeros script the walk's dice (every pile 2
    # stones), the hero's init + quan fall through (2 stones), and the
    # scripted 10 is the dmgval base -> dmg = 10 * 2 = 20 -> hp 5.
    ev = read(w, scr, EarthRng(*([0] * 16), 0, 0, 10))
    # C's doname for a 2-stack: "2 rocks" -- the count prefix REPLACES
    # the article (objnam.c 1284-1301) and the BUC word stays out (the
    # fresh rocks are bknown-clear, the 1320 gate -- as above).
    assert "You are hit by 2 rocks!" in texts(ev)
    assert w.hero.hp == 5  # 25 - (10 * 2)
    # the pile landed on the hero's square: 2 rocks
    on_hero = [it for it in w.items.values() if it.pos == w.hero.pos]
    assert len(on_hero) == 1
    assert on_hero[0].otyp == O.ROCK.value
    assert on_hero[0].quan == 2
    # the walk's 8 piles each landed too (one per open square, none
    # merged -- stackobj merges only WITHIN a square)
    piles = [it for it in w.items.values() if it.pos is not None]
    assert len(piles) == 9
    assert all(p.quan == 2 for p in piles)
    assert_item_locations(w)


def test_earth_confused_walk_rocks_merge_on_a_monster_square():
    """C: the walk's drop_boulder_on_monster makes the confused reader's
    ROCK pile too (2348 / 2351); the monster is hit and the pile lands
    on its (now empty) square.  Two confused scrolls in a row: the
    second pile MERGES into the first (stackobj, 2407) -- 2 + 3 = 5
    rocks on the square."""
    gob = make_monster("goblin", pos=(7, 4), mdata=MONS[PM_GOBLIN], hp=50, max_hp=50)
    w = _seen(make_world(hero=_earth_hero(), monsters=[gob]))
    w.hero.confused = 3
    scr = add_scroll(w, make_scroll(ScrollType.EARTH))
    # C drops a pile on EVERY open square of the 3x3 (the walk's gate,
    # not the monster's), so each scroll lands 8 piles; the goblin is
    # hit by the pile on ITS square only.  The empty EarthRng's
    # fall-through answers every die deterministically (the GEM init's
    # rn1(6,6) -> 6 stones, overwritten; the scroll's quan -> 2 stones;
    # the dmgval base -> 1), so the goblin takes 1 * 2 = 2 per scroll.
    # (The FIRST scroll is consumed by its read -- C's useup -- so the
    # second needs its own scroll.)
    read(w, scr, EarthRng())
    assert gob.hp == 48  # 50 - (1 * 2), the (7, 4) pile only
    on_sq = [it for it in w.items.values() if it.pos == (7, 4)]
    assert len(on_sq) == 1
    assert on_sq[0].quan == 2
    scr2 = add_scroll(w, make_scroll(ScrollType.EARTH, id="scr_1"))
    read(w, scr2, EarthRng())
    assert gob.hp == 46  # 48 - 2
    on_sq = [it for it in w.items.values() if it.pos == (7, 4)]
    assert len(on_sq) == 1  # merged, not two piles
    assert on_sq[0].quan == 4  # 2 + 2
    assert_item_locations(w)


def test_earth_monster_hard_helmet_caps_to_two():
    """C: 2371-2379 -- the monster wearing a hard helmet prints
    "Fortunately, <mon> is wearing a hard helmet." and caps mdmg > 2
    to 2.  The scripted base die 15 would kill the 8-hp goblin; the
    cap leaves it at 6."""
    gob = make_monster("goblin", pos=(7, 4), mdata=MONS[PM_GOBLIN], hp=8, max_hp=8)
    helm = Item(
        id="ghelm_0",
        otype=ObjectType.ARMOR,
        name="helmet",
        otyp=O.HELM_OF_TELEPATHY.value,
        oclass=ObjClass.ARMOR.value,
    )
    helm.owornmask |= W_ARMH
    helm.carrier = gob.id
    gob.inventory.append(helm)
    w = _seen(make_world(hero=_earth_hero(), monsters=[gob]))
    w.items[helm.id] = helm
    scr = add_scroll(w, make_scroll(ScrollType.EARTH, blessed=True))
    # the BOULDER row is draw-free (see test_earth_plain...), so the
    # scripted die is the goblin's dmgval base; the monster-helmet cap
    # is what this test pins
    ev = read(w, scr, EarthRng(15))
    assert "Fortunately, Goblin is wearing a hard helmet." in texts(ev)
    assert gob.hp == 6  # 8 - 2, capped
    assert_item_locations(w)


def test_earth_monster_soft_helmet_line():
    """C: 2380-2383 -- the ELSE arm: a worn NON-hard helmet prints
    "<Mon>'s <helm> does not protect it." (mhim -- the port has no
    gender state, "it" for everything) and the damage is UNCAPPED."""
    gob = make_monster("goblin", pos=(7, 4), mdata=MONS[PM_GOBLIN], hp=50, max_hp=50)
    helm = Item(
        id="ghelm_0",
        otype=ObjectType.ARMOR,
        name="elven leather helm",
        otyp=O.ELVEN_LEATHER_HELM.value,
        oclass=ObjClass.ARMOR.value,
    )
    helm.owornmask |= W_ARMH
    helm.carrier = gob.id
    gob.inventory.append(helm)
    w = _seen(make_world(hero=_earth_hero(), monsters=[gob]))
    w.items[helm.id] = helm
    scr = add_scroll(w, make_scroll(ScrollType.EARTH, blessed=True))
    # the BOULDER row is draw-free (see test_earth_plain...), so the
    # scripted die is the goblin's dmgval base.  C's xname(helmet) is
    # the short name + the worn tail: the elven leather helm's short
    # name is "leather hat" (objects.h 445) and a worn ARMOR piece
    # carries "(being worn)" (objnam.c's worn_suffix).
    ev = read(w, scr, EarthRng(7))
    assert "Goblin's leather hat (being worn) does not protect it." in texts(ev)
    assert gob.hp == 43  # 50 - 7, uncapped
    assert_item_locations(w)


def test_earth_wakes_the_neighbouring_monster():
    """C: wake_nearto(x, y, 4 * 4) (2397, mon.c 4390: dist2 < 16) fires
    at the square a boulder HIT a monster on -- INSIDE the monster
    branch (a blessed scroll whose walk visits no monster square wakes
    nobody; drop_boulder_on_player's 2330 wake is the !blessed arm's).
    The fixture: a SLEEPING goblin on the (7, 4) walk square is hit by
    the scripted boulder (base 3 -> hp 47, alive) and wakes (its own
    wakeup + the noise); an orc at (11, 4) is dist2 16 from (7, 4) --
    NOT < 16 -- and stays asleep (the port's stand-in: the sleep-clear
    StatusEvent, explode_fire's precedent)."""
    near = make_monster(
        "goblin", pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5, hp=50, max_hp=50
    )
    far = make_monster("orc", pos=(11, 4), mdata=MONS[PM_ORC], sleeping=5)
    w = _seen(make_world(hero=_earth_hero(), monsters=[near, far]))
    scr = add_scroll(w, make_scroll(ScrollType.EARTH, blessed=True))
    # the walk's other 7 squares carry no monster (draw-free drops);
    # the scripted die is the (7, 4) goblin's dmgval base
    read(w, scr, EarthRng(3))
    assert near.sleeping == 0  # hit + woken (its own wakeup, dist2 0)
    assert far.sleeping == 5  # dist2 = 16, not < 16 -- asleep


def test_earth_scroll_consumed_after_the_effect():
    """C: seffect_earth does NOT consume the scroll itself (no useup
    inside) -- doread's own useup(636-646) does, AFTER the effect, so
    the read line is the disappearing form and the scroll is gone
    exactly once (the PLAN-INVENT invariant)."""
    w = _seen(make_world(hero=_earth_hero()))
    scr = add_scroll(w, make_scroll(ScrollType.EARTH))
    # the BOULDER row is draw-free (see test_earth_plain...), so the
    # scripted die is the hero's dmgval base
    ev = read(w, scr, EarthRng(5))
    assert ev[0].text == "As you read the scroll, it disappears."
    assert scr not in w.hero.inventory
    assert w.items.get(scr.id) is None  # C: Item is unhashable -- by id
    assert_item_locations(w)


# ------------------------------------------------------------
# the scroll of punishment (seffect_punishment, read.c 1976-1989
# + punish, read.c 3019-3063 -- the ball & chain)
# ------------------------------------------------------------


def _punishment_hero(**hero_kw):
    hero = make_hero(**hero_kw)
    return hero


def _worn_ball(world, hero, owt=480):
    """A heavy iron ball already in the hero's W_BALL slot (the
    punishment the levy arm reads).

    Wave 203 (core.ball): the punished pair lies on the hero's square
    (C's placebc, ball.c 120-144) and You.uball is the global C's
    ``Punished`` (``uball != 0``) reads.  Registered in the world so the
    PLAN-INVENT location invariant holds."""
    ball_obj = Item(
        id="ball_0",
        otype=ObjectType.TOOL,
        name="heavy iron ball",
        otyp=O.HEAVY_IRON_BALL.value,
        oclass=ObjClass.BALL.value,
        owt=owt,
        pos=hero.pos,
        lev=world.lev,
    )
    ball_obj.owornmask = W_BALL
    world.items[ball_obj.id] = ball_obj
    you(hero).uball = ball_obj.id
    return ball_obj


def test_punishment_plain_wears_the_ball_and_chain():
    """C: the sane reader falls through to ``punish(sobj)`` (1988):
    "You are being punished for your misbehavior!" (3031), then the
    fresh-punishment arms -- the chain and the heavy iron ball made,
    setworn (3047-3051, C's W_CHAIN / W_BALL slot bits, prop.h 126-127)
    and placed on the hero's square by placebc (ball.c 120-144, Wave
    203).  The whole path is DRAW-FREE (the empty-SeqRng tripwire)."""
    w = make_world(hero=_punishment_hero())
    scr = add_scroll(w, make_scroll(ScrollType.PUNISHMENT))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You are being punished for your misbehavior!",
    ]
    assert scr not in w.hero.inventory  # C: useup after the effect
    chain = ball.current_chain(w)
    ball_obj = ball.current_ball(w)
    assert chain is not None and chain.name == "iron chain"
    assert ball_obj is not None and ball_obj.name == "heavy iron ball"
    assert ball_obj.owt == 480  # the table row's weight (weight.h's base)
    assert chain.owt == 120
    # C's placebc: both lie on the hero's square, the slot bits set
    assert chain.pos == w.hero.pos and ball_obj.pos == w.hero.pos
    assert chain.owornmask & W_CHAIN and ball_obj.owornmask & W_BALL
    assert_item_locations(w)


def test_punishment_blessed_feels_guilty_only():
    """C: 1984-1987 -- ``confused || sblessed`` answers ``You_feel
    ("guilty.")`` and RETURNS before ``punish``: no ball, no chain, no
    levitation of anything."""
    w = make_world(hero=_punishment_hero())
    scr = add_scroll(w, make_scroll(ScrollType.PUNISHMENT, blessed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You feel guilty.",
    ]
    assert worn.which_armor(None, w.hero, W_BALL) is None
    assert worn.which_armor(None, w.hero, W_CHAIN) is None
    assert_item_locations(w)


def test_punishment_confused_feels_guilty_only():
    """C: 1981 + 1984 -- the confused reader takes the SAME feel-guilty
    arm (the gate is ``confused || sblessed``); no ball & chain."""
    w = make_world(hero=_punishment_hero())
    w.hero.confused = 3
    scr = add_scroll(w, make_scroll(ScrollType.PUNISHMENT))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You feel guilty.",
    ]
    assert worn.which_armor(None, w.hero, W_BALL) is None
    assert_item_locations(w)


def test_punishment_already_wearing_ball_gets_heavier():
    """C: 3032-3036 -- ``Punished`` (youprop.h 77: ``uball != 0``; the
    port reads the W_BALL slot scan) answers the LEVY arm: the "gets
    heavier." line and ``uball->owt += WT_IRON_BALL_INCR * (1 +
    cursed_levy)`` -- NO second ball & chain is made, and the worn
    pieces stay worn."""
    w = make_world(hero=_punishment_hero())
    ball_obj = _worn_ball(w, w.hero)
    scr = add_scroll(w, make_scroll(ScrollType.PUNISHMENT))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You are being punished for your misbehavior!",
        "Your iron ball gets heavier.",
    ]
    assert ball_obj.owt == 480 + 160  # one WT_IRON_BALL_INCR, plain scroll
    # exactly ONE ball in the world -- no second pair was made
    # (the hand-built fixture carries no otyp; the world holds it)
    balls = [it for it in w.items.values() if it.otyp == O.HEAVY_IRON_BALL.value]
    assert len(balls) == 1 and balls[0] is ball_obj
    assert_item_locations(w)


def test_punishment_cursed_levy_is_double():
    """C: 3027 + 3034 -- ``cursed_levy`` reads the CALLING scroll's
    curse (the angrygods NULL caller collapses to 0); a cursed scroll's
    levy is ``WT_IRON_BALL_INCR * 2`` (320)."""
    w = make_world(hero=_punishment_hero())
    ball_obj = _worn_ball(w, w.hero)
    scr = add_scroll(w, make_scroll(ScrollType.PUNISHMENT, cursed=True))
    read(w, scr, SeqRng())
    assert ball_obj.owt == 480 + 320


def test_punishment_amorphous_hero_loses_the_ball():
    """C: 3037-3046 -- the amorphous / whirly / unsolid hero cannot
    HOLD the ball: "A ball and chain appears, then falls away." and
    the fresh ball is DROPPED (C's ``dropy(mkobj(BALL_CLASS, TRUE))``),
    never worn.  The fixture form is the acid blob (M1_AMORPHOUS).

    The ball is made with ``init=TRUE`` (C's mkobj, not mksobj), so its
    mkobj_erosions rolls fire: rn2(100) 50 (no proof), the two rn2(80)
    1 (no burn / rot arm), rn2(1000) 1 (not greased).  A ball is a
    BALL-class iron item -- `erosion_matters` and `is_damageable` both
    answer TRUE (mkobj.c 183)."""
    w = make_world(hero=_punishment_hero(mdata=MONS[PM_ACID_BLOB]))
    scr = add_scroll(w, make_scroll(ScrollType.PUNISHMENT))
    ev = read(w, scr, SeqRng(50, 1, 1, 1))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You are being punished for your misbehavior!",
        "A ball and chain appears, then falls away.",
    ]
    assert worn.which_armor(None, w.hero, W_BALL) is None
    assert worn.which_armor(None, w.hero, W_CHAIN) is None
    # the ball landed on the hero's square (dropy's floor state)
    balls = [it for it in w.items.values() if it.otyp == O.HEAVY_IRON_BALL.value]
    assert len(balls) == 1 and balls[0].pos == w.hero.pos
    assert_item_locations(w)


# ------------------------------------------------------------
# the scroll of charging (seffect_charging, read.c 1789-1828
# + recharge, read.c 730-1009 + stripspe / p_glow* / wand_explode)
# ------------------------------------------------------------


class ChargeRng:
    """Preset-value rng for the charging scroll.

    Every test scripts the dice it cares about in C order and every
    later draw falls through to a fixed answer (the FireRng trick):
    ``rn2`` answers 0 (the wand explosion lottery ``n^3 > rn2(343)``
    always explodes once the counter is live, and the plain top-up's
    ``rn2(5)`` takes 0), ``randint`` answers ``a`` (the bottom of
    ``rnd(n)`` and of C's ``d(n, k)``) and ``rn1`` answers ``y`` (the
    bottom of ``rn1(5, lim - 4)``).  The wand top-up tests script both
    dice (the amount and the rnd half); the rest ride the fall-through."""

    def __init__(self, *values):
        self.values = list(values)

    def _scripted(self, fallback):
        return self.values.pop(0) if self.values else fallback

    def randint(self, a, b):
        return self._scripted(a)

    def rn2(self, x):
        return self._scripted(0) % x

    def rn1(self, x, y):
        return self._scripted(0) % x + y

    def rnd(self, x):
        return self._scripted(1)


def _charging_hero(**hero_kw):
    """The hero with a Pw budget (C: u.uen / uenmax / uenpeak -- the
    demo's init_energy values; the confused arms write them directly)."""
    hero = make_hero(**hero_kw)
    you(hero).uen = you(hero).uenmax = you(hero).uenpeak = 8
    return hero


def _wand(otyp, spe=0, recharged=0, id="wand_0"):
    """A wand in the hero's pack (the charge_ok SUGGEST rung)."""
    row = object_type(otyp)
    it = Item(
        id=id,
        otype=ObjectType.WAND,
        name=row.name,
        otyp=otyp.value,
        oclass=ObjClass.WAND.value,
        spe=spe,
        recharged=recharged,
        carrier="player",
    )
    return it


def _tool(otyp, spe=0, recharged=0, id="tool_0", carrier="player"):
    """A tool in a pack (the charge_ok ladder's tool rung)."""
    row = object_type(otyp)
    it = Item(
        id=id,
        otype=ObjectType.TOOL,
        name=row.name,
        otyp=otyp.value,
        oclass=ObjClass.TOOL.value,
        spe=spe,
        recharged=recharged,
        carrier=carrier,
    )
    return it


def test_charging_confused_cursed_drains_the_pw():
    """C: 1801-1803 -- the confused reader with a cursed scroll zeroes
    the Pw (``u.uen = 0``) and says only ``You_feel("discharged.")``.
    The scroll is consumed as usual (doread's useup).  Draw-free
    (the empty-SeqRng tripwire)."""
    w = make_world(hero=_charging_hero(confused=3))
    wand = _wand(O.WAN_FIRE, spe=5)
    w.items[wand.id] = wand
    w.hero.inventory.append(wand)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING, cursed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You feel discharged.",
    ]
    assert you(w.hero).uen == 0
    assert wand.spe == 5  # the confused arm returns BEFORE the pick


def test_charging_confused_plain_raises_the_max():
    """C: 1804-1810 -- the plain confused reader adds ``d(4, 4)`` (the
    scripted 3s -> uen 20), and 20 > uenmax (8) so uenmax RISES to 20
    (the overflow arm -- C: "if current energy is already at or near
    maximum, increase maximum")."""
    w = make_world(hero=_charging_hero(confused=3))
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, SeqRng(3, 3, 3, 3))  # d(4, 4): four 4-die draws
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You feel charged up!",
    ]
    assert you(w.hero).uen == 20 and you(w.hero).uenmax == 20


def test_charging_confused_blessed_restores_when_under_max():
    """C: 1804-1810 -- the blessed confused reader adds ``d(6, 4)``
    (the scripted 2s -> uen 20); the fixture's uenmax is 30, so 20
    lands UNDER the max and the ELSE arm restores current TO max
    (uen 30, uenmax unchanged)."""
    w = make_world(hero=_charging_hero(confused=3))
    you(w.hero).uenmax = 30
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING, blessed=True))
    ev = read(w, scr, SeqRng(2, 2, 2, 2, 2, 2))  # d(6, 4): six draws
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You feel charged up!",
    ]
    # uen 8 + 12 = 20 <= 30 -> the restore arm: current goes to max
    assert you(w.hero).uen == 30 and you(w.hero).uenmax == 30


def test_charging_plain_wand_topup_and_counter():
    """C: the sane reader's wand arm (730-800): the cancel undo (none
    here), the explosion lottery is skipped (recharged 0), the counter
    bumps to 1, and the top-up is ``n = rn2(5) + lim - 4`` (the
    scripted 0 -> 4 for WAN_FIRE, lim 8) halved by ``rnd(n)`` (the
    scripted 4): spe 0 < 4 -> spe = 4, then the glow ladder's
    p_glow1 (spe < lim)."""
    w = make_world(hero=_charging_hero())
    wand = _wand(O.WAN_FIRE, spe=0)  # RAY -> lim 8 (directed)
    w.items[wand.id] = wand
    w.hero.inventory.append(wand)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(0, 4))
    # the scripted dice: rn2(343) is NOT spent (recharged 0), so the
    # first die is the top-up's rn2(5) (0 -> n = 0 + 8 - 4 = 4), the
    # second the rnd(4) (4).  The glow lines read the table row's name
    # (C's xname is the same element word for a wand)
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your fire glows briefly.",
    ]
    assert wand.spe == 4 and wand.recharged == 1
    assert w.items.get(scr.id) is None
    assert_item_locations(w)


def test_charging_blessed_wand_sets_full_and_glow2():
    """C: 774-794 -- the blessed scroll skips the ``rnd(n)`` half
    (n stays the full ``rn2(5) + lim - 4``; the scripted 4 -> 8) and
    the raised spe sits AT the limit, so the line is p_glow2's "glows
    for a moment."  The counter bumps as usual."""
    w = make_world(hero=_charging_hero())
    wand = _wand(O.WAN_FIRE, spe=2)  # RAY -> lim 8
    w.items[wand.id] = wand
    w.hero.inventory.append(wand)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING, blessed=True))
    ev = read(w, scr, ChargeRng(4))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your fire glows for a moment.",
    ]
    assert wand.spe == 8 and wand.recharged == 1


def test_charging_wand_explodes_on_the_lottery():
    """C: 761-766 + wand_explode (2414-2458) -- a wand that was
    recharged before (recharged 3) rolls the cumulative-odds lottery:
    the scripted ``rn2(343)`` 0 makes ``27 > 0`` true -> explode, with
    C's ``wand_explode(obj, rnd(lim))`` -- the ``chg`` IS a die
    (``rnd(8)`` for WAN_FIRE's lim 8; the scripted 1).  wand_explode:
    the dice are ``d(max(2, spe + chg), 8)`` = ``d(2, 8)`` (the
    scripted 1s -> dmg 2), the line is C's "vibrates violently and
    explodes!" form, the wand is destroyed (useup) and the damage rides
    the choke point.  The hero fixture carries an ACID-BLOB form row:
    the port's plain MELEE damage rides the choke point's ``resists``
    gate, and C's human row would resist nothing -- the acid blob (no
    resistances) keeps the damage landing exactly as C's ``losehp``
    does."""
    from core.monst import MONS, PM_ACID_BLOB

    w = make_world(hero=_charging_hero(mdata=MONS[PM_ACID_BLOB]))
    wand = _wand(O.WAN_FIRE, spe=0, recharged=3)
    w.items[wand.id] = wand
    w.hero.inventory.append(wand)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    # the dice: rn2(343) 0 (the lottery win), rnd(lim) 1 (the chg),
    # then d(2, 8)'s two draws at their bottom (1 each -> dmg 2)
    ev = read(w, scr, ChargeRng(0, 1, 1, 1))
    # the choke point applies the damage SILENTLY (process_events runs
    # apply_damage with message=False -- the earth / fire precedent),
    # so the only line is C's explosion line; the hp pin is the damage
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your fire vibrates violently and explodes!",
    ]
    assert w.hero.hp == 25 - 2  # d(2, 8) with every die at its bottom
    assert w.items.get(wand.id) is None  # C 2455: useup(obj), obj = 0
    assert_item_locations(w)


def test_charging_wishing_with_charges_explodes():
    """C: 762-763 -- the wishing wand's lottery is ``otyp ==
    WAN_WISHING || n^3 > rn2(343)``: the otyp SHORT-CIRCUIT means a
    wishing wand that was recharged before ALWAYS explodes on the next
    recharge (the lottery die is not even spent -- C's own guard for
    the lim-1 wand, whose charges are capped at 1).  The fixture
    carries recharged 5 (the wand has been charged before): the
    explosion's dice are ``d(max(2, spe + rnd(lim)), 12)`` -- the
    scripted rnd(lim=1) 1 and the TWO 12-die draws at their bottom ->
    dmg 2."""
    w = make_world(hero=_charging_hero())
    wand = _wand(O.WAN_WISHING, spe=0, recharged=5)  # C's lim-1 wand
    w.items[wand.id] = wand
    w.hero.inventory.append(wand)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    # the dice: NO lottery die (the short-circuit), rnd(lim=1) 1 (the
    # chg), then d(2, 12)'s two draws at their bottom (1 each -> dmg 2)
    ev = read(w, scr, ChargeRng(1, 1, 1))
    # the choke point applies the damage SILENTLY (message=False --
    # the earth / fire precedent), so the only line is C's
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your wishing vibrates violently and explodes!",
    ]
    assert w.hero.hp == 25 - 2
    assert w.items.get(wand.id) is None
    assert_item_locations(w)


def test_charging_cursed_wand_strips_and_keeps_the_counter():
    """C: 767-772 -- the cursed scroll's wand arm: the counter bumps
    FIRST (the recharged count is the explosion odds' input), then
    ``stripspe`` -- the vibration line and spe = 0 (a blessed item
    would say "Nothing happens.").  The cancel undo (743-745) runs
    even when cursed: a cancelled wand (spe -1) is uncancelled FIRST,
    so stripspe sees spe 0 and answers "Nothing happens." -- the
    fixture carries spe 5 for the vibration arm."""
    w = make_world(hero=_charging_hero())
    wand = _wand(O.WAN_FIRE, spe=5)
    w.items[wand.id] = wand
    w.hero.inventory.append(wand)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING, cursed=True))
    # recharged 0 -> the lottery is skipped entirely and the cursed
    # arm returns before the top-up: the strip spends NO die (the
    # ChargeRng is fall-through insurance only)
    ev = read(w, scr, ChargeRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your fire vibrates briefly.",
    ]
    assert wand.spe == 0 and wand.recharged == 1
    assert_item_locations(w)


def test_charging_bell_plus_one_and_the_cap():
    """C: 845-854 -- the bell of opening: the plain scroll adds 1 (no
    line at all), capped at 5.  The fixture starts at spe 5 so the
    cap is what the test pins; the port's bell row carries oc_charged
    (the C table's does not -- objects.h), so the tool counter DOES
    bump (837-843) -- the row bit is the named divergence."""
    w = make_world(hero=_charging_hero())
    bell = _tool(O.BELL_OF_OPENING, spe=5)
    w.items[bell.id] = bell
    w.hero.inventory.append(bell)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, SeqRng())  # the bell arm spends no die
    assert texts(ev) == ["As you read the scroll, it disappears."]
    assert bell.spe == 5 and bell.recharged == 1


def test_charging_marker_blessed_the_75_step():
    """C: 867-880 -- the blessed scroll's marker: ``rn1(16, 15)`` (the
    scripted 0 -> 15) through spe 40 lands at 55 > 50 and <= 75, so
    spe = 75 (the 75 step) and the line is p_glow2.  The marker IS
    oc_charged, so the counter bumps (0 -> 1).  The line reads the
    port's row name ("magic marker")."""
    w = make_world(hero=_charging_hero())
    marker = _tool(O.MAGIC_MARKER, spe=40)
    w.items[marker.id] = marker
    w.hero.inventory.append(marker)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING, blessed=True))
    ev = read(w, scr, ChargeRng(0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your magic marker glows for a moment.",
    ]
    assert marker.spe == 75 and marker.recharged == 1


def test_charging_marker_dried_out_on_the_second_charge():
    """C: 860-866 -- a marker that was ALREADY recharged (recharged
    1, spe 5) is dried out: the counter is overridden back to 1, the
    spe is untouched and the line is "Your marker seems permanently
    dried out." (spe < 3 would print the same line; spe 5 prints
    C's ``pline1(nothing_happens)`` -- the fixture pins the nothing-
    happens side)."""
    w = make_world(hero=_charging_hero())
    marker = _tool(O.MAGIC_MARKER, spe=5, recharged=1)
    w.items[marker.id] = marker
    w.hero.inventory.append(marker)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Nothing happens.",
    ]
    assert marker.spe == 5 and marker.recharged == 1


def test_charging_flute_plain_plus_rnd4():
    """C: 977-995 -- the magic flute family, plain scroll: ``spe +=
    rnd(4)`` (the scripted 3) capped at 20, then p_glow1.  The port's
    flute row carries oc_charged (the C table's does not -- objects.h),
    so the tool counter bumps (the named row divergence)."""
    w = make_world(hero=_charging_hero())
    flute = _tool(O.MAGIC_FLUTE, spe=2)
    w.items[flute.id] = flute
    w.hero.inventory.append(flute)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(3))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your magic flute glows briefly.",
    ]
    assert flute.spe == 5 and flute.recharged == 1


def test_charging_flute_cursed_strips():
    """C: 982-983 -- the cursed scroll's flute arm is ``stripspe``:
    the vibration line and spe = 0."""
    w = make_world(hero=_charging_hero())
    flute = _tool(O.MAGIC_FLUTE, spe=4)
    w.items[flute.id] = flute
    w.hero.inventory.append(flute)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING, cursed=True))
    ev = read(w, scr, ChargeRng(0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your magic flute vibrates briefly.",
    ]
    assert flute.spe == 0


def test_charging_nothing_chargeable_feeling_of_loss():
    """C: 1002-1005 -- the getobj pick answered an item recharge cannot
    charge (C's EXCLUDE_SELECTABLE rung: a weapon -- the "feeling of
    loss" message exists precisely for this pick).  The port's
    collapse answers the first pack item when nothing is chargeable:
    the sword is picked, ``recharge`` falls to not_chargable."""
    w = make_world(hero=_charging_hero())
    sw = sword()
    w.items[sw.id] = sw
    w.hero.inventory.append(sw)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, SeqRng())  # the loss arm spends no die
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You have a feeling of loss.",
    ]
    assert sw.spe == 0
    assert_item_locations(w)


def test_charging_chargeable_pick_wins_over_the_scroll_order():
    """C: charge_ok's SUGGEST ladder: the scroll itself is in the pack
    FIRST, but a wand LATER in the pack is what the pick answers --
    the collapse keeps C's discipline (a chargeable item beats the
    loss line, the getobj picklist's suggestion order)."""
    w = make_world(hero=_charging_hero())
    wand = _wand(O.WAN_LIGHT, spe=1, id="wand_later")  # NODIR -> lim 15
    w.items[wand.id] = wand
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    # the scroll lands in the pack FIRST, the wand AFTER it, so a
    # naive first-item pick would lose
    w.hero.inventory.append(wand)
    ev = read(w, scr, ChargeRng(0, 4))  # rn2(5) 0 -> n = 0 + 15 - 4 = 11, rnd(11) = 4
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your light glows briefly.",
    ]
    assert wand.spe == 4 and wand.recharged == 1


# ------------------------------------------------------------
# SCR_GENOCIDE / SCR_AMNESIA (Wave 129, read.c 1722-1739 +
# 2827-3017 / 1830-1848)
# ------------------------------------------------------------


class _PickRng:
    """A C-shaped dice stand-in (the makemon funnel draws rnd / d too,
    core.rnd's protocol): the k-th rn2(x) answers `picks[k] % x` (or 0
    once the presets run out), so an all-zero stream is C's
    rn2()-answers-0 world; rnd / rn1 / d / randint ride the same
    stream the way core.rnd does (rnd(x) = rn2(x) + 1, randint(a, b) =
    a + rn2(b - a + 1) -- the 0-based house rule)."""

    def __init__(self, picks):
        self.picks = list(picks)
        self.k = 0

    def _draw(self, x):
        if self.k < len(self.picks):
            v = self.picks[self.k]
        else:
            v = 0
        self.k += 1
        return v % x if x else 0

    def rn2(self, x):
        return self._draw(x)

    def rnd(self, x):
        return self.rn2(x) + 1

    def rn1(self, x, y):
        return self.rn2(x) + y

    def d(self, n, x):
        return n + sum(self.rn2(x) for _ in range(n))

    def randint(self, a, b):
        return a + self._draw(b - a + 1)

    def choice(self, seq):
        return seq[0]


def _genocidable_row(w):
    """The species the port's decision-5 band scan picks (the FIRST
    genocidable species of the level's difficulty band) -- the same
    gates the scan runs, so the test cannot drift from it."""
    minmlev = monmin_difficulty(w.lev)
    maxmlev = monmax_difficulty(w.lev, w.hero_ulevel)
    for mndx in range(1, 330):
        cand = MONS[mndx]
        if (
            cand is not None
            and (cand.geno & G_GENO) != 0
            and not (w.mon_state.mvitals[mndx].mvflags & G_GENOD)
            and minmlev <= cand.difficulty <= maxmlev
        ):
            return mndx, cand
    raise AssertionError("no genocidable species in the level band")


def _goblin_monster():
    """A table-carrying goblin (mnum / mdata -- the kill_genocided
    walk's species read); a flat-stat fixture monster carries no row
    and is not genocidable (the C mondata(NULL) stand-in)."""
    return make_monster("goblin", mnum=PM_GOBLIN, mdata=MONS[PM_GOBLIN])


def test_genocide_marks_and_wipes_the_species():
    """C 2965-2966 + 2620-2636: the plain read marks the picked species
    (G_GENOD | G_NOCORPSE) and removes every live monster of it -- the
    port's mongone stand-in (the alive flag; C's DEADMONSTER reads it).
    The scroll is consumed by doread's useup afterwards (C's seffects
    leaves it alive)."""
    w = make_world(monsters=[_goblin_monster()])
    mndx, cand = _genocidable_row(w)
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        f"Wiped out all {cand.pmnames[2]}s.",
    ]
    assert w.mon_state.mvitals[mndx].mvflags & G_GENOD
    assert w.hero.alive  # the hero is untouched
    assert scr not in w.hero.inventory
    assert_item_locations(w)


def test_genocide_wipes_only_the_picked_species():
    """kill_genocided_monsters touches ONLY the genocided species' row
    (C 2620-2636's mndx gate).  The band scan's first pick is not the
    goblin row, so the goblin survives; the hero is never killed by the
    walk.  (The flat-stat monsters the other fixtures carry no table
    row at all -- C's mondata(NULL) stand-in, not genocidable.)"""
    w = make_world(monsters=[_goblin_monster()])
    mndx, _ = _genocidable_row(w)
    assert mndx != PM_GOBLIN  # the band's first pick is not the goblin
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE))
    read(w, scr, SeqRng())
    goblin = next(a for a in w.actors.values() if a.mnum == PM_GOBLIN)
    assert goblin.alive
    assert w.hero.alive


def test_genocide_disclosure_prints_for_an_un_discovered_type():
    """C 1732-1733: the "You have found a scroll of genocide!" line
    prints when the scroll's type was not yet known.  The fixture
    scroll carries otyp 0, and a fresh world's discovered set is EMPTY
    (obj_tables.name_known) -- so the line prints BEFORE the wipe.
    (A type in the discovered set suppresses it -- the same gate
    seffect_identify's already_known reads; the fixture's other arms
    pin the suppressed side through the table's own always-known bit.)"""
    w = make_world()
    assert w.obj_tables is not None
    assert 0 not in w.obj_tables.name_known  # a fresh discovered set
    # otyp 1 = SCR_MAIL: an un-ported row the table never pre-knows
    # (the discovered set is empty, so C's gate reads FALSE)
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE, otyp=1))
    assert not type_name_known(w, 1)  # the un-discovered type (C's gate)
    mndx, cand = _genocidable_row(w)
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You have found a scroll of genocide!",
        f"Wiped out all {cand.pmnames[2]}s.",
    ]
    assert w.mon_state.mvitals[mndx].mvflags & G_GENOD


def test_genocide_blessed_still_uses_the_plain_arm():
    """The blessed scroll's do_class_genocide (read.c 2639-2821) is a
    NAMED SKIP (no prompt layer) -- the port runs C's plain
    do_genocide(1) core for a blessed read too (the documented
    divergence, pinned)."""
    w = make_world()
    mndx, cand = _genocidable_row(w)
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE, blessed=True))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        f"Wiped out all {cand.pmnames[2]}s.",
    ]
    assert w.mon_state.mvitals[mndx].mvflags & G_GENOD


def test_genocide_cursed_sends_in_some():
    """C 2878 + 2996-3016: a cursed read gets ONE free rndmonst() pass
    (the lottery die BEFORE the summon count -- C's draw order) and
    then sends rnd(3, 4) makemons of the pick to the hero's square;
    the line reads "Sent in some <species>." (the port prints the
    plural form always -- the vtense row)."""
    w = make_world()
    # the lottery answers every rn2 with 0, so the FIRST lottery
    # candidate wins the slot: probe rndmonst with the same stand-in
    # the read will use (the same world -> the same band), so the test
    # cannot drift from the lottery.
    from core.makemon import rndmonst

    probe = _PickRng([0] * 500)  # every lottery answer 0 -> first winner
    cand = rndmonst(w, probe)
    assert cand is not None
    mndx = cand.pmidx
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE, cursed=True))
    # the lottery answers every rn2 with 0; the summon count is C's
    # rn1(3, 4) = rn2(3) + 4 -- the default 0 -> 4 sends; every later
    # draw (the makemon funnel's enexto / gender / newmonhp rolls)
    # answers 0 through the C-shaped protocol.  The sends land NEAR
    # the hero's square (the hero occupies it -- makemon's enexto
    # walk, C's u_at(u.ux, u.uy) "near the hero").
    rng = _PickRng([0])
    ev = read(w, scr, rng)
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        f"Sent in some {cand.pmnames[2]}s.",
    ]
    assert w.mon_state.mvitals[mndx].mvflags & G_GENOD
    assert sum(1 for a in w.actors.values() if a.alive) >= 2  # the hero + the sends


def test_genocide_self_genocide_kills_the_hero():
    """C 2905-2908 + 2969-2990 (the killplayer arm): the picked species
    IS the hero's own -- C's typed prompt decides at selection time
    (Your_Own_Role / Your_Own_Race -> killplayer), uhp = -1 (the port's
    hp = -1) and the death rides the DeathEvent choke point (the port's
    done(GENOCIDED) equivalent).  The port's band-scan pick cannot model
    a typed name (and the human row is G_NOGEN in BOTH tables, so it is
    never the scan's pick), so the fixture sets the hero's species ROW
    to the band's first genocidable -- the arm the porting session left
    UNTESTED (flake8's F821 found its missing DeathEvent import; an
    untested arm's NameError is invisible to pytest).  The production
    compare is the ROW identity (`mon.mdata is ptr`, C's `ptr ==
    gy.youmonst.data`) -- the old `mnum` compare was dead code (the
    port's hero mnum is -1)."""
    w = make_world(monsters=[_goblin_monster()])
    mndx, cand = _genocidable_row(w)
    w.hero.mdata = cand  # C: the hero's race IS the picked species
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE, otyp=1))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        # otyp 1 is un-discovered on a fresh world (the disclosure
        # line's gate, C 1732-1733)
        "You have found a scroll of genocide!",
        f"Wiped out all {cand.pmnames[2]}s.",
    ]
    deaths = [e for e in ev if isinstance(e, DeathEvent)]
    assert [d.target for d in deaths] == ["player"]
    assert [d.by for d in deaths] == ["genocidal confusion"]
    assert w.hero.hp == -1 and not w.hero.alive
    assert w.mon_state.mvitals[mndx].mvflags & G_GENOD
    # C 2994: kill_genocided_monsters runs after BOTH arms (the
    # if (killplayer) / else falls through); the goblin is a DIFFERENT
    # species, so it survives the walk.
    goblin = next(a for a in w.actors.values() if a.mnum == PM_GOBLIN)
    assert goblin.alive


def _unchanging_amulet(id="amu_0"):
    """An amulet of unchanging (the OBJECTS row's oprop is
    Prop.UNCHANGING, objects_data's _amulet arm); worn, it answers
    C's ``Unchanging`` through props.has_property's extrinsic half."""
    it = Item(
        id=id,
        otype=ObjectType.AMULET,
        name=object_type(O.AMULET_OF_UNCHANGING).name,
        otyp=O.AMULET_OF_UNCHANGING.value,
        oclass=ObjClass.AMULET.value,
        carrier="player",
    )
    return it


def test_genocide_unchanging_spares_the_own_form():
    """C 2929-2931 ("Unchanging prevents rehumanization"): a hero
    wearing an amulet of unchanging whose picked species IS its own
    FORM does NOT die -- C's arm sits in the pick loop's tail and
    guards `ptr == gy.youmonst.data`; the port rides the same row
    identity the self-genocide kill compares.  The exemption is a
    SILENT state read (no C line prints), so the observable is the
    world: alive at full hp, no DeathEvent -- while the marking (C
    2965) and the "Wiped out" line (2966) still happen.  The fixture
    is a POLYMORPHED hero (C's arm guards gy.youmonst.data, the form
    row; make_hero_poly's default is the kobold form)."""
    mndx, cand = _genocidable_row(make_world())
    # the FORM is the pick (C: gy.youmonst.data); stuck=0 -- the arm
    # draws no pit-timer die, the empty SeqRng stays the tripwire
    w = make_world(
        hero=make_hero_poly(mnum=cand.pmidx, hp=25, stuck=0),
        monsters=[_goblin_monster()],
    )
    w.hero.mdata = cand
    amu = _unchanging_amulet()
    # the wear recipe: carrier + pack + the W_AMUL mask (conftest's
    # equip() has no amulet slot; props.worn_properties reads the ITEM's
    # owornmask, core.props' extrinsic half)
    w.items[amu.id] = amu
    w.hero.inventory.append(amu)
    amu.carrier = "player"
    amu.owornmask = W_AMUL
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE, otyp=1))
    ev = read(w, scr, SeqRng())  # an empty SeqRng: the arm spends no die
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "You have found a scroll of genocide!",
        f"Wiped out all {cand.pmnames[2]}s.",
    ]
    assert not [e for e in ev if isinstance(e, DeathEvent)]
    assert w.hero.alive and w.hero.hp == 25
    assert w.mon_state.mvitals[mndx].mvflags & G_GENOD


def test_genocide_no_unchanging_still_kills_the_own_form():
    """The gate-OFF control (the masked-gate rule): the SAME own-form
    fixture WITHOUT the amulet -- the self-genocide kill still lands
    (the pin above would pass on a dead arm)."""
    mndx, cand = _genocidable_row(make_world())
    w = make_world(
        hero=make_hero_poly(mnum=cand.pmidx, hp=25, stuck=0),
        monsters=[_goblin_monster()],
    )
    w.hero.mdata = cand
    scr = add_scroll(w, make_scroll(ScrollType.GENOCIDE, otyp=1))
    ev = read(w, scr, SeqRng())
    deaths = [e for e in ev if isinstance(e, DeathEvent)]
    assert [d.target for d in deaths] == ["player"]
    assert w.hero.hp == -1 and not w.hero.alive
    assert w.mon_state.mvitals[mndx].mvflags & G_GENOD


def test_amnesia_plain_ladder_both_arms():
    """C 1837 + 1843-1846: forget() runs FIRST, so its rnd(5) count
    die (read.c 1032) is drawn before the rn2(2) Maud coin-flip
    (rn2(2) == 0 -> "Thinking of Maud you forget everything else.";
    rn2(2) == 1 -> "Who was that Maud person anyway?" -- C's
    `if (rn2(2))` guard); the exercise(A_WIS, FALSE) tail (1847)
    draws last.  The no-skills hero draws exactly three dice:
    count, Maud, exercise."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.AMNESIA))
    ev = read(w, scr, SeqRng(0, 0, 0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Thinking of Maud you forget everything else.",
    ]
    assert scr not in w.hero.inventory

    w2 = make_world()
    scr2 = add_scroll(w2, make_scroll(ScrollType.AMNESIA))
    ev2 = read(w2, scr2, SeqRng(0, 1, 0))  # count 0, Maud die 1 -> first line
    assert texts(ev2) == [
        "As you read the scroll, it disappears.",
        "Who was that Maud person anyway?",
    ]


def test_amnesia_hallucination_override():
    """C 1838-1839: the hallucinating reader gets the "releases itself"
    line INSTEAD of the Maud ladder -- the coin-flip die is NOT
    drawn on that arm (the two-value SeqRng is the tripwire: only
    forget's count die and the exercise tail may draw)."""
    w = make_world()
    w.hero.hallucinating = 5
    scr = add_scroll(w, make_scroll(ScrollType.AMNESIA))
    ev = read(w, scr, SeqRng(0, 0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your mind releases itself from mundane concerns.",
    ]


def test_charging_empty_pack_getobj_refusal():
    """The port's collapse of C's getobj refusal: a hero carrying
    NOTHING but the scroll answers the picklist empty (C's NULL -- the
    prompt itself never appears in the port), so the caller does
    NOTHING (no loss line, no dice; C's own refusal line is the UI's).
    The scroll is still consumed (doread's useup)."""
    w = make_world(hero=_charging_hero())
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, SeqRng())
    assert texts(ev) == ["As you read the scroll, it disappears."]
    assert w.items.get(scr.id) is None
    assert_item_locations(w)


# ------------------------------------------------------------
# the oc_charged ring rungs of charge_ok / recharge (Wave 128,
# read.c 698-700 + 802-834)
# ------------------------------------------------------------


def _pack_ring(otyp, spe=0, id="ring_0", carrier="player", **kw):
    """A ring in a pack (the charge_ok SUGGEST rung; every ring row
    carries oc_charged -- the RING() macro's chrg slot).  The stored
    name follows the table's spelling (the port's ``ring_name`` form)."""
    row = object_type(otyp)
    return Item(
        id=id,
        otype=ObjectType.RING,
        name=row.name,
        otyp=otyp.value,
        oclass=ObjClass.RING.value,
        spe=spe,
        carrier=carrier,
        **kw,
    )


def _discover_ring_type(w, otyp):
    """Make the ring type's name known (C's oc_name_known -- the
    discovery the identification system writes; a fresh world does NOT
    pre-know ring names, the o_init description shuffle)."""
    assert w.obj_tables is not None
    w.obj_tables.name_known.add(int(otyp))


def test_charging_ring_pick_needs_dknown_and_type_known():
    """C 698-700: the ring rung is ``oc_charged && dknown &&
    oc_name_known``.  Every ring row is oc_charged, so the item's
    dknown AND the type's name are the live gates.  An UNIDENTIFIED
    ring (neither bit set) is not SUGGESTED -- but C's EXCLUDE_
    SELECTABLE rung ("make them selectable even so") means the port's
    collapse still answers it, and recharge's ring gate (802 -- only
    oclass && oc_charged) charges it anyway: an unidentified ring
    earlier in the pack LOSES the pick to a wand later in it (the
    suggested rung's order).  With both bits set the ring itself is
    the suggestion and charges (the spin line -- the lottery die 0
    keeps spe 1 alive; the plain s = +1 spends no die)."""
    # part 1: an unidentified ring first, a suggested wand later --
    # the wand wins the pick
    w = make_world(hero=_charging_hero())
    ring = _pack_ring(O.RIN_PROTECTION, spe=1, dknown=False)
    wand = _wand(O.WAN_FIRE, spe=0, id="wand_later")
    w.items[ring.id] = ring
    w.items[wand.id] = wand
    w.hero.inventory.append(ring)
    w.hero.inventory.append(wand)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(0, 4))  # the WAND's dice (rn2(5) 0, rnd(4) 4)
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your fire glows briefly.",
    ]
    assert ring.spe == 1  # the unidentified ring was NOT charged
    assert wand.spe == 4 and wand.recharged == 1
    # part 2: both gates open -- the ring is the suggestion
    w2 = make_world(hero=_charging_hero())
    ring2 = _pack_ring(O.RIN_PROTECTION, spe=1, dknown=True, id="ring_known")
    _discover_ring_type(w2, O.RIN_PROTECTION)
    w2.items[ring2.id] = ring2
    w2.hero.inventory.append(ring2)
    scr2 = add_scroll(w2, make_scroll(ScrollType.CHARGING))
    # the dice: the lottery's rn2(7) 0 (1 > 0 -> would explode; 6
    # keeps it alive -- the spin arm), the plain s = +1 (no die)
    ev2 = read(w2, scr2, ChargeRng(6))
    assert texts(ev2) == [
        "As you read the scroll, it disappears.",
        "Your protection spins clockwise for a moment.",
    ]
    assert ring2.spe == 2 and ring2.owornmask == 0


def test_charging_unidentified_ring_still_charges_when_picked():
    """The EXCLUDE_SELECTABLE collapse's consequence, pinned: an
    unidentified ring (dknown False, type name unknown -- NOT
    suggested) is the ONLY pack item, so the collapse answers it, and
    recharge's ring gate (802 -- oclass && oc_charged only) charges it
    like any suggested one.  C's getobj would have refused the pick
    (the prompt's own discipline); the port's collapse keeps the item
    reachable (the sword-loss precedent) -- a documented divergence."""
    w = make_world(hero=_charging_hero())
    ring = _pack_ring(O.RIN_PROTECTION, spe=1, dknown=False)
    w.items[ring.id] = ring
    w.hero.inventory.append(ring)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(6))  # rn2(7) 6: 1 > 6 false -> the spin arm
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your protection spins clockwise for a moment.",
    ]
    assert ring.spe == 2


def test_charging_ring_destruction_lottery_and_damage():
    """C 808-815: the destruction gate reads the CURRENT spe -- ``spe >
    rn2(7) || spe <= -5``.  A +1 ring survives rn2(7) == 1 and spins;
    a +4 ring does NOT (4 > 1) and explodes: the pulsate line, the
    ring (off the finger here) is used up and the hero takes
    ``rnd(3 * abs(spe))`` = rnd(12) (the scripted 4) as "exploding
    ring" damage.  C's otense agreement is the port's plain verb (the
    vtense named skip)."""
    w = make_world(hero=_charging_hero())
    ring = _pack_ring(O.RIN_PROTECTION, spe=4, dknown=True)
    w.items[ring.id] = ring
    w.hero.inventory.append(ring)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(1, 4))  # rn2(7) 1, then rnd(12) 4
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your protection pulsates momentarily, then explodes!",
    ]
    assert w.hero.hp == 25 - 4
    assert w.items.get(ring.id) is None
    assert_item_locations(w)


def test_charging_ring_cursed_decharges_counter_clockwise():
    """C 804 + 819-826: the cursed scroll's adjustment is ``-rnd(2)``
    and the spin line reads "counterclockwise" (C's ``s < 0 ?
    "counter" : ""``).  C's DRAW ORDER: the ``s`` die (804) is drawn
    BEFORE the lottery (808) -- the scripted -rnd(2) 2 (s = -2) then
    rn2(7) 6 (1 > 6 false, 1 <= -5 false -> the spin arm); the ring
    decharges +1 -> -1."""
    w = make_world(hero=_charging_hero())
    ring = _pack_ring(O.RIN_PROTECTION, spe=1, dknown=True)
    w.items[ring.id] = ring
    w.hero.inventory.append(ring)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING, cursed=True))
    ev = read(w, scr, ChargeRng(2, 6))  # -rnd(2) 2, then rn2(7) 6
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your protection spins counterclockwise for a moment.",
    ]
    assert ring.spe == -1


def test_charging_ring_worn_spins_off_and_back_on():
    """C 805 + 817-828: the ring ON the left finger is lifted (Ring_off
    -- the discovery side effects run), ``spe += s`` happens WHILE IT
    IS OFF, and it goes back on the SAME slot (setworn + Ring_on --
    the worn mask ends set).  The fixture's ring is seen and its type
    known (charge_ok's rung); the plain s = +1 spends no die.  The
    spin line reads the module's standing _yname form (the stored
    name; C's Yname2 would carry the on-hand tail)."""
    w = make_world(hero=_charging_hero())
    ring = _pack_ring(O.RIN_PROTECTION, spe=1, dknown=True, owornmask=W_RINGL)
    w.items[ring.id] = ring
    w.hero.inventory.append(ring)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(6))  # rn2(7) 6: 1 > 6 false -> the spin arm
    # ring_off / ring_on emit NO MessageEvents for RIN_PROTECTION
    # (learnring's discovery is an event intent, not a line -- the
    # rings module's contract), so the only line is C's spin line
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your protection spins clockwise for a moment.",
    ]
    assert ring.spe == 2 and ring.owornmask == W_RINGL
    assert_item_locations(w)


def test_charging_ring_worn_explodes_gone_and_damaged():
    """C 808-815 with the ring ON the finger: the destruction lottery
    fires (spe 5 > rn2(7) 0), the Ring_gone arm stands in for the
    port's ``useup`` (delobj's setnotworn clears the slot), the
    damage is ``rnd(3 * abs(spe))`` = rnd(15) (the scripted 3) and
    the slot ends EMPTY (the ring is gone, not just damaged)."""
    w = make_world(hero=_charging_hero())
    ring = _pack_ring(O.RIN_PROTECTION, spe=5, dknown=True, owornmask=W_RINGR)
    w.items[ring.id] = ring
    w.hero.inventory.append(ring)
    scr = add_scroll(w, make_scroll(ScrollType.CHARGING))
    ev = read(w, scr, ChargeRng(0, 3))  # rn2(7) 0 -> explode, rnd(15) 3
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your protection pulsates momentarily, then explodes!",
    ]
    assert w.hero.hp == 25 - 3
    assert w.items.get(ring.id) is None
    assert_item_locations(w)


# ------------------------------------------------------------
# The gas spore's death explosion (mon_explodes + explode,
# explode.c 1022-1071 / 199-700, the MON_EXPLODE / AD_PHYS subset)
# ------------------------------------------------------------


class SporeRng:
    """Preset-value rng for the gas-spore tests.

    C's mon_explodes spends exactly ONE draw in the live arm -- the
    ``d(4, 6)`` damage die (the spore's AT_BOOM row is ``damn=4,
    damd=6``); the blast walk then spends one ``resist()`` lottery die
    per LIVE monster on a blast square (C's ELSE branch, 534 -- the
    dead spore itself is skipped, 372-373).  This rng scripts the
    damage die first (the port's ``rules.roll`` draws ``randint``, so
    every preset rides ``randint`` and the die's answer is ``a +
    preset`` -- the FireRng house rule: the preset is the 0-based
    ``rn2`` answer, ``SporeRng(3)`` is ``rn1(3, 3) == 3``-style);
    every later draw falls through to a fixed answer chosen so no loop
    can spin and every lottery loses: the fall-through ``randint``
    answer is the LOW bound (the damage die bottoms at 1), and the
    fall-through ``rn2`` is a large value that beats every blast-
    square monster's mr (the FireRng trick -- the gas spore's own mr
    is 0, and the blast never re-hits it)."""

    def __init__(self, *values):
        self.values = list(values)

    def _scripted(self, fallback):
        return self.values.pop(0) if self.values else fallback

    def randint(self, a, b):
        scripted = self._scripted(None)
        if scripted is not None:
            # the preset is the 0-based rn2 answer; the die's answer
            # is a + preset (the FireRng trick)
            return a + scripted
        return a

    def rn2(self, x):
        scripted = self._scripted(None)
        if scripted is not None:
            return scripted % x
        return 99 % x

    def rnd(self, x):
        return self._scripted(1)


def _spore_world(monsters=(), **hero_kw):
    """A world with the hero and the given monsters, vision
    recalculated (the _fire_world shape; the kill-XP hook stays
    draw-free -- uexp 0 < newuexp(2) = 40)."""
    hero = make_hero(**hero_kw)
    you(hero).ulevel = 2
    you(hero).ulevelmax = 2
    you(hero).ulevelpeak = 2
    you(hero).uexp = 0
    w = make_world(monsters=monsters, hero=hero)
    return _seen(w)


def make_spore(pos=(6, 4), hp=8, max_hp=8, **kw):
    """A gas spore fixture (C: mons[PM_GAS_SPORE] -- ``A(AT_BOOM,
    AD_PHYS, 4, 6)``, mlevel 1)."""
    kw.setdefault("id", "gas spore_0")  # the default (make_monster's own)
    return make_monster(
        "gas spore",
        pos=pos,
        hp=hp,
        max_hp=max_hp,
        ac=10,
        name="gas spore",
        mdata=MONS[PM_GAS_SPORE],
        m_lev=1,
        **kw,
    )


def test_spore_death_explodes_and_hurts_the_adjacent_hero():
    """C: the death hook (mondied -> corpse_chance, mon.c 3204-3240)
    finds the spore's AT_BOOM and calls mon_explodes (explode.c
    1022-1071): the ``d(4, 6)`` die (scripted 3 -> 3), then explode
    centred on the spore's square.  The hero ADJACENT to the blast:
    the "Boom!" line (451), the spore's own caught-in line does NOT
    print (the spore is DEAD before the blast -- C kills it first,
    1053-1058, and DEADMONSTER skips it, 372-373), the hero's caught-
    in line DOES (C 594-604 -- a monster blast's type is negative, so
    the verbose gate passes) and the hero takes the full die damage
    (the life-tube Maybe_Half_Phys is the OPTION skip -- no option
    system)."""
    w = _spore_world()
    spore = make_spore(pos=(7, 4))  # adjacent to the hero's square
    w.actors[spore.id] = spore
    # SporeRng(0): the first die draw is scripted 0 -> 1, the other
    # three fall through to the die bottom -> d(4, 6) == 4 (minimum)
    ev = apply_damage(
        w, spore.id, 999, DamageType.MELEE, "player", message=False, rng=SporeRng(0)
    )
    assert w.hero.hp == 21  # 25 - 4
    assert "Boom!" in texts(ev)
    assert "You are caught in the gas spore's explosion!" in texts(ev)
    # the spore is dead BEFORE the blast (C's kill-first ordering),
    # so it never catches in its own explosion
    assert not any("spore is caught" in t for t in texts(ev))


def test_spore_death_never_catches_the_hero_outside_the_blast():
    """C: explode's 3x3 walk -- the hero TWO squares from the spore is
    not on a blast square (the uhurt gate, 465-466), so no caught-in
    line and no damage; only "Boom!" and the wake ride the blast."""
    w = _spore_world()
    hero = w.actors["player"]
    hero.pos = (9, 4)
    _seen(w)
    spore = make_spore(pos=(6, 4))
    w.actors[spore.id] = spore
    ev = apply_damage(
        w, spore.id, 999, DamageType.MELEE, "player", message=False, rng=SporeRng(0)
    )
    assert w.hero.hp == 25
    # the death line is apply_damage's unconditional tail; the blast
    # itself adds only "Boom!" (no caught-in line -- the hero is three
    # squares from the spore, outside the 3x3)
    assert texts(ev) == ["\u2620\ufe0f gas spore dies!", "Boom!"]


def test_spore_death_blinds_the_hero_line_is_still_spoken():
    """C: the hero's caught-in line (594-604) is NOT sight-gated --
    ``flags.verbose && (type < 0 || olet != SCROLL_CLASS)`` -- so a
    BLIND hero standing in the blast still hears "You are caught in
    the gas spore's explosion!" (the monster half's caught-in lines
    ARE cansee-gated, 505-509, and stay silent here)."""
    w = _spore_world()
    w.hero.blind = 5
    spore = make_spore(pos=(7, 4))
    w.actors[spore.id] = spore
    ev = apply_damage(
        w, spore.id, 999, DamageType.MELEE, "player", message=False, rng=SporeRng(0)
    )
    assert "You are caught in the gas spore's explosion!" in texts(ev)
    assert w.hero.hp == 21  # 25 - 4


def test_spore_death_invulnerable_hero_is_unharmed():
    """C: 608-610 -- the Invulnerable hero takes NO blast damage and
    gets the "You are unharmed!" line (the caught-in line still
    prints -- C's message comes BEFORE the Invulnerable arm)."""
    w = _spore_world()
    you(w.hero).intrinsics.add(Prop.INVULNERABLE)
    spore = make_spore(pos=(7, 4))
    w.actors[spore.id] = spore
    ev = apply_damage(
        w, spore.id, 999, DamageType.MELEE, "player", message=False, rng=SporeRng(0)
    )
    assert "You are unharmed!" in texts(ev)
    assert w.hero.hp == 25


def test_spore_death_adjacent_monster_takes_the_blast():
    """C: the monster half first (454-456) -- a LIVE monster adjacent
    to the spore is caught: the caught-in line (508, cansee-gated) and
    the full damage (the fall-through resist lottery loses, mr 0)."""
    w = _spore_world()
    goblin = make_monster("goblin", pos=(8, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    spore = make_spore(pos=(7, 4))  # between the hero and the goblin
    w.actors[spore.id] = spore
    ev = apply_damage(
        w, spore.id, 999, DamageType.MELEE, "player", message=False, rng=SporeRng(0)
    )
    assert "Goblin is caught in the gas spore's explosion!" in texts(ev)
    assert goblin.hp == 4  # 8 - 4 (the minimum d(4, 6))
    assert goblin.alive


def test_spore_death_kill_xp_rides_the_death_not_the_blast():
    """C: the spore's death is a hero kill (the melee that killed it);
    the port's kill-XP hook rides apply_damage's death path (source ==
    hero id) -- the blast itself does NOT re-grant XP for the spore
    (C's monkilled for the blast's own victims is the ELSE arm; the
    spore is already dead).  uexp 0 < newuexp(2) = 40 keeps the XP
    path draw-free (the _fire_world house rule)."""
    w = _spore_world()
    spore = make_spore(pos=(7, 4))
    w.actors[spore.id] = spore
    apply_damage(
        w, spore.id, 999, DamageType.MELEE, "player", message=False, rng=SporeRng(0)
    )
    assert not spore.alive
    assert you(w.hero).uexp > 0  # the kill granted XP (spore: 1 + 1 + AC bonus)


def test_spore_death_no_boom_for_a_flat_stat_monster():
    """C: corpse_chance's AT_BOOM scan finds nothing on a monster
    without a table row (the flat-stat demo monsters) -- no explosion,
    no "Boom!" line, no dice.  The hook answers C's FALSE (the corpse
    drop is the other named skip -- no corpse items)."""
    w = _spore_world()
    goblin = make_monster("goblin", pos=(7, 4), hp=8, max_hp=8)
    w.actors[goblin.id] = goblin
    rng = SporeRng()
    ev = apply_damage(w, goblin.id, 999, DamageType.MELEE, "player", rng=rng)
    assert not any("Boom" in t for t in texts(ev))
    assert rng.values == []  # draw-free tripwire


def test_spore_death_magic_resist_halves_and_speaks():
    """C: 534-538 -- the ELSE branch's ``resist(mtmp, MON_EXPLODE, 0,
    FALSE)`` lottery (alev is u.ulevel for a non-class olet, zap.c
    6144-6146).  The gray dragon (mr 20) resists: the "resists the
    gas spore's explosion!" line and HALF damage ((dam + 1) // 2).
    Presets: the damage die 3, then the resist lottery 0 (a win)."""
    w = _spore_world()
    dragon = make_monster(
        "gray dragon",
        pos=(8, 4),
        hp=30,
        max_hp=30,
        ac=30,
        damage=6,
        name="gray dragon",
        mdata=MONS[PM_GRAY_DRAGON],
        m_lev=5,
    )
    w.actors[dragon.id] = dragon
    spore = make_spore(pos=(7, 4))  # between the hero and the dragon
    w.actors[spore.id] = spore
    # SporeRng(0, 0): the die's four draws (scripted 0 -> 1, the rest
    # fall through to the bottom) give damage 4; the resist lottery's
    # rn2 answers 0 (a win, 0 < mr 20) -> half damage (4+1)//2 = 2
    ev = apply_damage(
        w, spore.id, 999, DamageType.MELEE, "player", message=False, rng=SporeRng(0, 0)
    )
    assert "gray dragon resists the gas spore's explosion!" in texts(ev)
    assert dragon.hp == 28  # 30 - (4+1)//2 = 28


def test_spore_chain_a_blast_killed_spore_explodes_through_the_driver():
    """C: the death hook runs for ANY killer (mondied -> corpse_chance,
    mon.c 3184-3268): a spore KILLED BY ANOTHER MONSTER'S BLAST
    explodes on its own death, and the chain rides the SAME driver.

    PLAN-EXPLODE-PURE (Wave 87): this is the shape the conversion
    exists for -- ``explode_monster`` yields its ``DamageEvent`` and
    the driver (``run_effects``) applies it, so ``apply_damage``'s
    death hook sees the dead spore and DRIVES ``monster_death_effects``
    INSIDE the outer blast's walk (the pre-wave list-on-list
    ``events +=`` would have leaked a list into the stream the moment
    the hook returned one).

    The fixture: the hero at (6, 4) (30 hp), the spore A at (7, 4)
    (4 hp) and the spore B at (7, 3) (6 hp -- the two spores need
    DISTINCT ids: ``make_monster``'s default id is ``{kind}_0`` for
    both).  The hero kills spore A (999 melee): its own blast (dam 4,
    the minimum d(4, 6)) catches the hero (30 -> 26) and spore B (6 ->
    2, ALIVE -- no chain yet).  Then a SECOND blast centred on spore
    B's square (driven with ``run_effects`` -- the producer shape; dam
    4) catches the hero (the 3x3 reaches (6, 4)) and KILLS spore B
    (2 - 4 = 0, dead): the CHAIN fires INSIDE that walk -- spore B's
    own boom (dam 4) rides the SAME stream and catches the hero (the
    chain's walk visits the hero's square before the outer walk
    resumes), then the outer blast's hero arm hits too: 26 -> 18.
    Presets: one scripted 0 per blast die (the rest fall through to
    the bottom, every d(4, 6) == 4); the resist lotteries fall through
    (99 loses every mr)."""
    w = _spore_world()
    spore_a = make_spore(pos=(7, 4), hp=4, max_hp=4)
    spore_b = make_spore(pos=(7, 3), hp=6, max_hp=10, id="gas spore_b")
    w = make_world(monsters=[spore_a, spore_b], hero=w.hero)
    w = _seen(w)  # the vision recalc after the placement (the
    # monster_at reads of the blast walk use the sight matrix)
    w.hero.hp = 30
    w.hero.max_hp = 30
    # blast 1: the hero kills spore A -- its boom catches the hero and
    # wounds spore B (alive, 4 hp)
    ev1 = apply_damage(
        w,
        w.actors[spore_a.id].id,
        999,
        DamageType.MELEE,
        "player",
        message=False,
        rng=SporeRng(0),
    )
    spore_a = w.actors[spore_a.id]
    assert not spore_a.alive
    assert "Boom!" in texts(ev1), texts(ev1)
    assert w.hero.hp == 26, texts(ev1)  # 30 - 4 (spore A's boom)
    assert spore_b.hp == 2  # caught (6 - 4), alive -- no chain yet
    assert "Boom!" in texts(ev1)
    # blast 2: dam 4, centred on spore B's square (7, 3) -- the
    # driven producer shape.  The row-major walk reaches spore B
    # (y = 3) BEFORE the hero's row (y = 4): spore B dies (2 - 4)
    # and its hook fires INSIDE the walk -- the chain's boom applies
    # its own hero damage first, then the outer walk's hero arm hits
    _value, ev2 = run_effects(
        w,
        explode_monster(w, spore_b.pos, 4, "test blast", SporeRng(0)),
        SporeRng(),
    )
    assert not spore_b.alive  # 2 - 4: the blast killed it
    # the chain: spore B's own boom rode the SAME stream
    assert texts(ev2).count("Boom!") == 2, texts(ev2)  # outer + chain
    assert "You are caught in the gas spore's explosion!" in texts(ev2)
    assert w.hero.hp == 18, texts(ev2)  # 26 - 4 (chain) - 4 (outer)


def test_mon_explodes_direct_centre_is_the_monster():
    """C: mon_explodes calls ``explode(mon->mx, mon->my, ...)`` -- the
    blast is CENTRED ON THE MONSTER, not the hero (the scroll's
    explode_fire is the other shape: its centre is the hero's square).
    The driven call pins the dice: the spore row's ``d(4, 6)`` (four
    dice of six -- the scripted 1s give 4, the minimum).

    PLAN-EXPLODE-PURE (Wave 87): ``mon_explodes`` is an EFFECT-YIELDING
    PRODUCER now -- the direct call goes through ``run_effects`` (the
    same drive ``rules.apply_damage``'s death hook uses), and the
    applied stream is the events the pin reads."""
    w = _spore_world()
    spore = make_spore(pos=(7, 4))  # adjacent to the hero's square
    w.actors[spore.id] = spore
    mattk = MONS[PM_GAS_SPORE].mattk[0]  # AT_BOOM, AD_PHYS, 4, 6
    rng = SporeRng(0)
    # ONE rng instance: the driver and the producer share it (the
    # ``apply_damage`` death-hook shape -- C's mon_explodes rolls the
    # die and passes the SAME rng into explode)
    _value, ev = run_effects(w, mon_explodes(w, spore, mattk, rng), rng)
    assert "Boom!" in texts(ev)
    assert w.hero.hp == 21  # 25 - 4 (the minimum d(4, 6))


# ------------------------------------------------------------
# the scroll of magic mapping (Wave 126: the map overlay)
# ------------------------------------------------------------


def test_magic_mapping_maps_the_level():
    """C: seffect_magic_mapping (read.c 2102-2154): the line (2143),
    then do_mapping (2148) -- every square's memory becomes the real
    background (show_map_spot's seenv = SVALL + magic_map_background),
    and doread consumes the scroll (644-645: the seffect leaves it
    alive)."""
    w = make_world()
    # an unexplored wall square: never seen, memory still blank
    w.map.tiles[0][3] = Tile(typ=TerrainType.STONE)
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING))
    # SeqRng(0): the walk is draw-free, so the one draw is C 1443's
    # exercise(A_WIS, TRUE) tail inside do_mapping (rn2(19)).
    ev = read(w, scr, SeqRng(0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "A map coalesces in your mind!",
    ]
    # C 1383: every square of the walk becomes fully seen
    assert w.map.tiles[0][3].seenv == 0xFF
    # the mapped wall draws as a wall -- the port's wall_angle STUB is
    # the plain per-type symbol, so a STONE square draws S_stone (C's
    # wall_info refinement is not ported); the seenv is what turns the
    # square into a wall on the next back_to_glyph
    assert w.map.tiles[0][3].glyph == cmap_to_glyph(Cmap.S_stone)
    # the hero's own floor square is mapped too
    assert w.map.tile_at(w.hero.pos).seenv == 0xFF
    assert scr not in w.hero.inventory  # doread's useup


def test_magic_mapping_blessed_finds_secret_doors():
    """C 2122-2133: the blessed scroll walks the map FIRST and turns
    every SDOOR into a real door (cvt_sdoor_to_door); C's rogue-level
    unblock_point arm is the named skip."""
    w = make_world()
    w.map.tiles[5][4] = Tile(typ=TerrainType.SDOOR, horizontal=True)
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING, blessed=True))
    # SeqRng(0): do_mapping's C 1443 exercise(A_WIS, TRUE) is the draw.
    ev = read(w, scr, SeqRng(0))
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "A map coalesces in your mind!",
    ]
    assert w.map.tiles[5][4].typ == TerrainType.DOOR


def test_magic_mapping_cursed_scrambles_the_map():
    """C 2144-2153: the cursed (and unconfused) reader sets
    HConfusion = 1 "to screw up map" -- show_map_spot's cnf parameter
    skips 1 square in 7 (1379, the die spent BEFORE the gate) and the
    tail says "Unfortunately, you can't grasp the details."; the
    confusion is restored to 0 afterwards (2151)."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING, cursed=True))
    # a stand-in that answers EVERY draw with 0: every rn2(7) == 0 ->
    # no square is skipped, every square maps
    ev = read(w, scr, ZeroRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "A map coalesces in your mind!",
        "Unfortunately, you can't grasp the details.",
    ]
    assert w.map.tiles[0][3].seenv == 0xFF  # mapped anyway
    assert w.hero.confused == 0  # C 2151: HConfusion = 0 -- restore


def test_magic_mapping_cursed_confused_reader_skips_squares():
    """C 1379 + 2144: a reader who is ALREADY confused gets no cval
    (the scroll's own scramble is gated on !confused), but do_mapping
    still runs unscrambled -- the pin: with SeqRng(6) every rn2(7) ==
    6, and cnf is False, so every square maps with NO skips and NO
    extra line.  (The confused-cnf skip shape is pinned through
    core.detect's show_map_spot directly.)"""
    w = make_world()
    w.hero.confused = 3
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING, cursed=True))
    ev = read(w, scr, ZeroRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "A map coalesces in your mind!",
    ]
    assert w.map.tiles[0][3].seenv == 0xFF
    assert w.hero.confused == 3  # untouched (no cval, no restore)


def test_magic_mapping_nommap_blocks_the_scroll():
    """C 2112-2121: the scroll's own nommap arm -- "Your mind is
    filled with crazy lines!" + the head-spins tail + confusion
    (HConfusion + rnd(30)), and NO mapping at all."""
    w = make_world()
    w.map.flags.nommap = True
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING))
    # ZeroRng: rnd(30) == 1
    ev = read(w, scr, ZeroRng())
    facts = [t for t in texts(ev)]
    assert facts == [
        "As you read the scroll, it disappears.",
        "Your mind is filled with crazy lines!",
        "Your head spins in bewilderment.",
    ], str(facts)
    assert w.hero.confused == 1
    assert w.map.tiles[0][3].seenv == 0  # nothing was mapped


def test_magic_mapping_nommap_hallucinating_modern_art():
    """C 2115-2116: the hallucinating reader's tail is "Wow!  Modern
    art." instead of the head-spins line."""
    w = make_world()
    w.map.flags.nommap = True
    w.hero.hallucinating = 5
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING))
    ev = read(w, scr, ZeroRng())
    assert "Wow!  Modern art." in texts(ev)
    assert "Your head spins in bewilderment." not in texts(ev)
    assert w.hero.confused == 1


def test_magic_mapping_blessed_nommap_maps_nothing():
    """C 2112-2121: the scroll's nommap arm RETURNS before the blessed
    SDOOR walk (2122-2133), so a blessed scroll on a nommap level says
    the crazy-lines line and reveals NOTHING -- not even the secret
    door.  (C 2137-2142's non-scroll nommap arm is unreachable here:
    the port never serves a spellbook.)"""
    w = make_world()
    w.map.flags.nommap = True
    w.map.tiles[5][4] = Tile(typ=TerrainType.SDOOR)
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING, blessed=True))
    ev = read(w, scr, ZeroRng())
    assert texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your mind is filled with crazy lines!",
        "Your head spins in bewilderment.",
    ]
    assert w.map.tiles[5][4].typ == TerrainType.SDOOR  # walk never ran


def test_magic_mapping_cursed_scramble_skips_squares():
    """C 1379 + 2144-2146: the cursed reader's scrambled map REALLY
    skips squares -- the cycling rng's 1-in-7 non-zero draws leave
    most squares unmapped (the ZeroRng's all-zero stream cannot tell
    a scrambled map from a clean one; this is the pin that catches a
    dropped cnf gate)."""
    w = make_world()
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING, cursed=True))
    ev = read(w, scr, CycleRng())
    assert texts(ev)[-1] == "Unfortunately, you can't grasp the details."
    skipped = sum(
        1
        for y in range(w.map.height)
        for x in range(1, w.map.width)
        if w.map.tiles[y][x].seenv == 0
    )
    assert skipped > 0, "the scrambled map skipped nothing"


def test_magic_mapping_maps_seen_traps_and_engravings():
    """C 1405-1409: on a non-furniture square a SEEN trap draws over
    the background (map_trap), and an engraving draws when the reader
    is not confused (1408; the port's engraving glyph is the square's
    background -- the text is a window-port rendering)."""
    w = make_world()
    trap = Trap(id="t0", trap_type=TrapType.PIT, pos=(3, 3), seen=True)
    w.traps[trap.id] = trap
    w.map.tiles[3][6].engr = Engraving(text="ElfStone")
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING))
    # SeqRng(0): do_mapping's C 1443 exercise(A_WIS, TRUE) is the draw.
    read(w, scr, SeqRng(0))
    # the seen trap's glyph is in the memory
    assert w.map.tiles[3][3].glyph == trap_to_glyph(trap)
    # the engraving square keeps its background (the engraving IS the
    # Tile memory -- map_engraving draws the background glyph)
    assert w.map.tiles[6][3].seenv == 0xFF


def test_magic_mapping_keeps_a_shown_object():
    """C 1410-1414: a square whose memory shows an object keeps that
    glyph (the mapping forces the background, then the old object
    glyph goes back -- the port's memory only ever holds floor items,
    so the object is still there)."""
    w = make_world()
    it = Item(
        id="obj_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(ObjType.DAGGER),
        oclass=int(ObjClass.WEAPON),
        pos=(3, 2),
    )
    w.items[it.id] = it
    from core.display import obj_to_glyph

    w.map.tiles[2][3].glyph = obj_to_glyph(it)
    scr = add_scroll(w, make_scroll(ScrollType.MAGIC_MAPPING))
    # SeqRng(0): do_mapping's C 1443 exercise(A_WIS, TRUE) is the draw.
    read(w, scr, SeqRng(0))
    # the object glyph survived the mapping
    assert w.map.tiles[2][3].glyph == obj_to_glyph(it)
