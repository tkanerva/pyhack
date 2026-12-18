"""The genesis residue wave (Wave 146): groups, clone_mon, unmakemon.

The C spans pinned here (verified against the clone):

  - makemon.c m_initgrp 78-145 (the rnd(n) count, the C 106 level
    tuning /4 <3 /2 <5 with the 113-114 floor, the peace_minded gate
    drawn EVERY iteration -- C's continue skips the placement, not the
    draw -- the enexto_gpflags placement + the member makemon with
    MM_NOGRP, the 135-137 hostile force) + the funnel's group gate
    (makemon.c 1430-1439: G_SGROUP rn2(2), G_LGROUP rn2(3) large /
    small);
  - makemon.c clone_mon 836-944 (the 845-847 hp<=1 / G_EXTINCT gate,
    the 861-864 MON_AT / enexto adjacency, the 866-873 copy + fresh id,
    the 885-887 hp halving with the odd point to the ORIGINAL, the
    875-879 / 878 clears, the 896 track clear, the 910-915 peaceful
    lottery -- the port's flat rn2(2), no uluck);
  - makemon.c unmakemon 1513-1539 (the 1525-1527 born decrement, the
    1528-1529 G_UNIQ extinction clear, the 1531 hp=0 mark, the 1537
    mongone -> the port's direct alive=False; the 1535 discard_minvent
    half is a NAMED DIVERGENCE).

Draw budgets (MEASURED against the code with a TraceRng probe, not
guessed -- the probe settled the call shapes: the enexto lottery
lands on ``rng.rn2``, NOT ``randint``; the kitten's adj_lev is 1 at
BOTH a level-1 and a level-5 hero -- mlevel 2 drops one at depth 1,
the hero bonus never lifts it -- so newmonhp spends ONE d8 die):
initgrp spends rnd(n) (ONE preset, 1-based -- the port's ``_rnd`` is
``_rn2 + 1``), then per iteration the peace_minded gate (ONE die for
a neutral row -- the chance arm is ``rn2(16) and rn2(2 + abs(mal))``,
and the second die is SHORT-CIRCUITED when the first is 0) +
enexto_gpflags' lottery (ONE ``rn2``) + the member's own makemon
stream: adj_lev (draw-free), newmonhp's d(m_lev, 8), the gender
rn2(2), the mood, and -- because makemon's allow_minvent half runs --
the initweap tail (is_armed rows: the rn2(75) muse roll -- the
KOBOLD / ORC / GNOME / GIANT rows are armed; the FELINE / INSECT
rows are not) and the initinv tails (rn2(50) + rn2(100); the
leprechaun / gnome / soldier rows carry object rolls, the rest do
not; the likes_gold rows carry the rn2(5) + d(1,10) gold tail).
The funnel's group gate spends rn2(3) (LGROUP) BEFORE the count
die.  conftest.SeqRng answers presets VERBATIM (the standing
lesson), so the 1-based callers are fed C-shaped 1-based values
and the 0-based ones the 0-based.

    ROW CHOICE: the orc rows (the table's LGROUP anchors) carry the
    S_ORC kit arm -- a weapon lottery whose mksobj draws the SeqRng
    cannot answer (no ``rne`` / ``rnd`` / ``rn1`` methods) -- so the
    group pins run on the KITTEN row (S_FELINE: no kit arm).  NOTE:
    M2_DOMESTIC is NOT the port's always-peaceful flag (M2_PEACEFUL):
    a kitten answers peace_minded's CHANCE die; preset 0 on the first
    die answers NOT peaceful (the short-circuit False) and SPAWNS a
    member.  No orc row rides a preset pin this wave (the kit lottery
    needs the SeqRng's missing methods).

    FIXTURE RULE (the probe's lesson): makemon REFUSES an OCCUPIED
    square with NO draws (the monster_at gate, C 1193-1200) -- a pin
    that spawns through the funnel must spawn on an EMPTY square (the
    fixture owns its own), or the call answers None before any die is
    spent.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import makemon
from core.makemon import clone_mon, initgrp, unmakemon
from core.mkobj import coarse_otype, weight
from core.monst import G_EXTINCT, G_UNIQ, MONS, PM_NAMES
from core.objects import O, OBJECTS
from core.types import Item, MM_NOGRP, MM_NOCOUNTBIRTH, NO_MM_FLAGS


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw):
    """A monster carrying its table row (the test_growup _mon shape)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind, pos=pos, name=kind.capitalize(), mdata=ptr, mnum=ptr.pmidx, **kw
    )


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
    )
    w.lev = 1
    return w


# ------------------------------------------------------------
# initgrp (C: makemon.c 78-145) + the funnel's group gate (1430-1439)
# ------------------------------------------------------------


def test_initgrp_hostile_roll_spawns_a_member():
    """C 124-143: the count loop's hostile answer (the port's
    peace_minded chance die, preset 0 -> not peaceful) places a member:
    the enexto lottery + the member's own makemon stream (hp d(1,8) at
    a level-1 hero, gender, mood, initinv).  The C 125-131 "never a
    group of peacefuls" guarantee is the OTHER answer's pin (the
    always-peaceful rows skip the placement but still draw -- the
    module docstring's note)."""
    kitten = _mon("kitten", pos=(4, 3), hp=4, max_hp=4)
    w = _world(monsters=(kitten,), hero=make_hero(pos=(2, 2), ulevel=1))
    # rnd(3) count die (preset 1 -> C's rnd(3)=2), then iteration 1's
    # peace die (0 -> NOT peaceful): the enexto lottery (0), the
    # member's hp d(1,8) (0), gender (0), mood (0), initinv (0, 0);
    # iteration 2's peace die (0 -> peaceful -> continue, the empty
    # tail is the tripwire)
    rng = SeqRng(1, 0, 0, 0, 0, 0, 0, 0)
    initgrp(w, rng, kitten, (4, 3), 3, NO_MM_FLAGS)
    spawned = [m for m in w.actors.values() if m is not kitten and not m.is_hero]
    assert len(spawned) == 1  # C 124-143: one hostile iteration
    assert spawned[0].mdata is _row("kitten")
    assert not spawned[0].mpeaceful  # C 135
    # the leftovers are empty: iteration 2's peace die (0 -> peaceful
    # -> continue) was the last preset; a third iteration would raise
    # -- the tripwire is the COUNT
    assert rng._values == []


def test_initgrp_low_level_tuning_divides_the_count():
    """C 106's tuning: cnt /4 below ulevel 3.  The rnd(3) preset 2
    answers C's rnd(3)=3; 3 // 4 = 0 -> the C 113-114 floor lifts it
    to ONE iteration -- and the divided count is the observable: the
    preset budget below is spent EXACTLY by one iteration (a second
    iteration's dice would raise IndexError)."""
    kitten = _mon("kitten", pos=(4, 3), hp=4, max_hp=4)
    w = _world(monsters=(kitten,), hero=make_hero(pos=(2, 2), ulevel=1))
    # ONE iteration: its peace die (0 -> NOT peaceful -> the placement
    # runs: the enexto lottery + the member's hp d(1,8) / gender /
    # initinv rn2(50) + rn2(100))
    rng = SeqRng(2, 0, 0, 0, 0, 0, 0, 0)
    initgrp(w, rng, kitten, (4, 3), 3, NO_MM_FLAGS)
    # player + kitten + ONE member (the divided count, floored at 1)
    assert len(w.actors) == 3
    assert not rng._values  # the budget is spent exactly (the tripwire)


def test_makemon_group_gate_nogroup_draws_nothing():
    """C 1430: the group gate reads `anymon && !(mmflags & MM_NOGRP)`.
    The MM_NOGRP callers (the generator, initgrp's own members) never
    spend the group dice: the kitten row's own stream is preset exactly
    (the empty tail is the tripwire -- a spent gate die would raise
    IndexError).  The gate's ON-side dice are pinned by the initgrp
    pins above (the only SeqRng-reachable shape this wave -- the
    module docstring's row-choice note)."""
    kitten = _mon("kitten", pos=(4, 3), hp=4, max_hp=4)
    w = _world(monsters=(kitten,), hero=make_hero(pos=(2, 2), ulevel=5))
    # the kitten's own stream (the module docstring's budget), on an
    # EMPTY square (the fixture rule): hp d(1,8) (the kitten's adj_lev
    # is 1 at BOTH hero levels), gender rn2, mood, initinv rn2(50) +
    # rn2(100)
    rng = SeqRng(0, 0, 0, 0, 0)
    mon = makemon.makemon(w, rng, _row("kitten"), (5, 3), MM_NOGRP)
    assert mon is not None
    assert mon.pos == (5, 3)
    assert len([m for m in w.actors.values() if not m.is_hero]) == 2  # no group


# ------------------------------------------------------------
# clone_mon (C: makemon.c 836-944)
# ------------------------------------------------------------


def test_clone_mon_halves_hp_with_the_odd_point_to_the_original():
    """C 885-887: the clone keeps mhp // 2 and the ORIGINAL keeps the
    odd point; max HP is the same for both.  DRAW-FREE on a non-
    peaceful parent (C 910's gate): the empty SeqRng is the tripwire.
    The parent stands ON its own square (C 861: MON_AT always true),
    so the enexto lottery spends one preset."""
    orc = _mon("orc", pos=(4, 3), hp=15, max_hp=15)
    w = _world(monsters=(orc,))
    clone = clone_mon(w, orc, SeqRng(0))
    assert clone is not None
    assert clone is not orc
    assert clone.id != orc.id  # C 871: the fresh id
    assert clone.mdata is orc.mdata
    assert clone.max_hp == 15  # C 885
    assert clone.hp == 7  # C 886: 15 // 2
    assert orc.hp == 8  # C 887: the original keeps the odd point
    assert w.actors[clone.id] is clone  # C 869-870: linked into fmon


def test_clone_mon_gate_hp_one_or_extinct():
    """C 845-847: too weak (hp <= 1) or extinguished -- no clone, no
    draws (the empty SeqRng is the tripwire)."""
    weak = _mon("orc", pos=(4, 3), hp=1, max_hp=15)
    w = _world(monsters=(weak,))
    assert clone_mon(w, weak, SeqRng()) is None
    extinct = _mon("orc", pos=(4, 4), hp=10, max_hp=10)
    w2 = _world(monsters=(extinct,))
    w2.mon_state.mvitals[extinct.mnum].mvflags |= G_EXTINCT
    assert clone_mon(w2, extinct, SeqRng()) is None


def test_clone_mon_moves_off_the_occupied_square():
    """C 861-864: MON_AT is true for the default square (the parent
    stands on it), so the clone moves to an adjacent good square --
    the enexto lottery spends one preset (rn2 over the good squares of
    the first ring); the parent is NOT moved."""
    orc = _mon("orc", pos=(4, 3), hp=15, max_hp=15)
    w = _world(monsters=(orc,))
    clone = clone_mon(w, orc, SeqRng(0))
    assert clone is not None
    assert clone.pos != orc.pos
    assert w.monster_at(clone.pos) is clone
    assert w.monster_at(orc.pos) is orc


def test_clone_mon_clears_state_and_does_not_clone_the_pack():
    """C 868 / 875-879 / 878: the clone carries no mextra (the port's
    epri / eshk / edog reset), no mundetected / mavenge, an EMPTY pack
    (objects don't clone) and a cleared mtrack (C 896)."""
    orc = _mon("goblin", pos=(4, 3), hp=15, max_hp=15)
    orc.mundetected = True
    orc.mavenge = True
    orc.mtrack = [(4, 3), (4, 2)]
    coin = Item(
        id="c1",
        otype=coarse_otype(int(O.GENERIC_COIN)),
        name="fortune",
        otyp=int(O.GENERIC_COIN),
        oclass=int(OBJECTS[int(O.GENERIC_COIN)].oclass),
        quan=5,
        pos=(4, 3),
        lev=1,
    )
    w = _world(monsters=(orc,))
    coin.owt = weight(w, coin)
    coin.carrier = orc.id
    orc.inventory = [coin]
    clone = clone_mon(w, orc, SeqRng(0))
    assert clone is not None
    assert clone.inventory == []  # C 878
    assert not clone.mundetected  # C 875
    assert not clone.mavenge  # C 876's mtrapped stand-in
    assert clone.mtrack == []  # C 896
    assert clone.edog is None  # C 868: the mextra reset
    assert clone.epri is None and clone.eshk is None


def test_clone_mon_peaceful_parent_rolls_the_lottery():
    """C 910-915: a peaceful parent's clone keeps peace on a nonzero
    rn2(2) -- the port's flat lottery (no uluck; the named divergence).
    Preset 1 keeps the peace; preset 0 drops it."""
    kitten = _mon("kitten", pos=(4, 3), hp=4, max_hp=4, mpeaceful=True)
    w = _world(monsters=(kitten,))
    clone = clone_mon(w, kitten, SeqRng(0, 1))
    assert clone is not None
    assert clone.mpeaceful  # kept (the enexto lottery + the rn2(2))
    kitten2 = _mon("kitten", pos=(6, 3), hp=4, max_hp=4, mpeaceful=True)
    w2 = _world(monsters=(kitten2,))
    clone2 = clone_mon(w2, kitten2, SeqRng(0, 0))
    assert clone2 is not None
    assert not clone2.mpeaceful  # dropped (C 914's else)


def test_clone_mon_pet_parent_lottery_then_untamed():
    """C 911-912 + 928-939: a tame peaceful parent's clone rolls the
    tame lottery; the edog is reset (C 868) and the re-tame arm needs
    the thrown-food obj the port does not carry, so the clone arrives
    untamed either way -- the lottery decides the mtame FIELD only."""
    pet = _mon("kitten", pos=(4, 3), hp=4, max_hp=4, mtame=2, mpeaceful=True)
    w = _world(monsters=(pet,))
    clone = clone_mon(w, pet, SeqRng(0, 1))
    assert clone is not None
    assert clone.mtame == 2  # the lottery kept it ...
    # ... but the extra did not clone (the named divergence: C's
    # tamedog re-tame arm is unported)
    assert clone.edog is None
    pet2 = _mon("kitten", pos=(6, 3), hp=4, max_hp=4, mtame=2, mpeaceful=True)
    w2 = _world(monsters=(pet2,))
    clone2 = clone_mon(w2, pet2, SeqRng(0, 0))
    assert clone2 is not None
    assert clone2.mtame == 0  # C 912's else: the lottery dropped it


# ------------------------------------------------------------
# unmakemon (C: makemon.c 1513-1539)
# ------------------------------------------------------------


def test_unmakemon_decrements_born_and_marks_dead():
    """C 1525-1527 + 1531 + 1537: the born count goes down, hp is
    zeroed and the monster is removed (the port's direct alive=False
    mark).  DRAW-FREE.  C 1538: the function ALWAYS returns the NULL --
    the port returns None (the signature says so)."""
    orc = _mon("orc", pos=(4, 3), hp=10, max_hp=15)
    w = _world(monsters=(orc,))
    w.mon_state.mvitals[orc.mnum].born = 5
    assert unmakemon(w, orc) is None
    assert w.mon_state.mvitals[orc.mnum].born == 4
    assert orc.hp == 0  # C 1531
    assert not orc.alive  # C 1537: mongone


def test_unmakemon_nocountbirth_keeps_the_count():
    """C 1518: MM_NOCOUNTBIRTH suppresses the decrement (the revival
    arm's flag)."""
    orc = _mon("orc", pos=(4, 3), hp=10, max_hp=15)
    w = _world(monsters=(orc,))
    w.mon_state.mvitals[orc.mnum].born = 5
    unmakemon(w, orc, MM_NOCOUNTBIRTH)
    assert w.mon_state.mvitals[orc.mnum].born == 5  # untouched
    assert not orc.alive


def test_unmakemon_born_at_255_is_not_decremented():
    """C 1521-1527's comment: at the 255 cap the port assumes the
    threshold had already been reached -- no decrement."""
    orc = _mon("orc", pos=(4, 3), hp=10, max_hp=15)
    w = _world(monsters=(orc,))
    w.mon_state.mvitals[orc.mnum].born = 255
    unmakemon(w, orc)
    assert w.mon_state.mvitals[orc.mnum].born == 255


def test_unmakemon_unique_clears_extinction():
    """C 1528-1529: a G_UNIQ rejection clears its extinction flag."""
    # the Wizard of Yendor row is the port's G_UNIQ anchor
    wiz = _mon("Wizard of Yendor", pos=(4, 3), hp=60, max_hp=60)
    assert wiz.mdata.geno & G_UNIQ
    w = _world(monsters=(wiz,))
    w.mon_state.mvitals[wiz.mnum].mvflags |= G_EXTINCT
    unmakemon(w, wiz)
    assert not (w.mon_state.mvitals[wiz.mnum].mvflags & G_EXTINCT)
    assert not wiz.alive
