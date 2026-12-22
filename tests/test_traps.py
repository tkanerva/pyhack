"""Tests for the trap system, including regression tests for bugs that
the old broadcast architecture caused.

Ground truth is ``src/trap.c``.  C has TWO entry points into ONE effect
table, and this suite's two actors pin one each:

* the hero walks onto the square -> ``dotrap`` (trap.c 2998-3063);
* a monster walks onto it -> ``mintrap`` (trap.c 3736-3843);
* both then go through ``trapeffect_selector`` (2940-2996) to the
  per-type ``trapeffect_*``, which branches on ``mtmp == &gy.youmonst``.

Inside those effects C's hero numbers are DICE, not constants:
``trapeffect_pit`` does ``set_utrap(rn1(6, 2), TT_PIT)`` -> 2..7 turns
(1923) and ``losehp(Maybe_Half_Phys(rnd(adj_pit ? 3 : 6)), "fell into a
pit")`` (1953); the web time is an eight-arm strength ladder of
``rn1``/``rnd`` (2184-2205); sleeping gas is
``fall_asleep(-rnd(25), TRUE)`` (1578).  So the port's constants
(``stuck == 10``, ``sleeping == 25``) are port models; each test says so
where it pins one.

What C does NOT have is a general "spent" bit: ``struct trap`` carries
only ``ttyp`` / ``tseen`` / ``once`` / ``madeby_u`` (trap.h 24-27), the
one-shot ``once`` belongs to the shooting traps alone (trap.c 1202,
1231), and a pit hits the hero again every time he falls into it.  The
port's ``Trap.triggered`` one-shot flag -- and its ``Trap.disarmed``
flag, where C's #untrap deletes the trap outright -- are the port's own
book-keeping.

Neither does the port's lead-in roll (the FIRST preset value in nearly
every test here) have a C counterpart: C runs the effect on the first
step onto an unseen trap, and only lets the hero escape a trap he has
already SEEN, at 1 in 5 (``already_seen && !Fumbling && ...
&& !rn2(5)``, 3038-3046).  ``SeqRng``'s first value is the port's
"spotted it in time" roll -- the same "port's lead-in roll" that
``tests/test_erosion.py`` documents for the fire trap.
"""

from core.events import DamageEvent, MessageEvent, TrapSeenEvent
from core.traps import check_traps, disarm_trap, mons_see_trap
from core.types import TrapType
from conftest import (
    SeqRng,
    make_hero,
    make_hero_poly,
    make_map,
    make_monster,
    make_trap,
    make_world,
)


def _row(kind):
    from core.monst import MONS, PM_NAMES

    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _drive(w, actor_id, rng):
    """PLAN-TRAP-PURE.md: ``check_traps`` is an EFFECT-YIELDING PRODUCER now
    -- ``core.rules.run_effects`` drives it (applies every yielded batch
    through the choke points) and returns the applied event stream, the
    same list the old direct call returned."""
    from core.rules import run_effects

    _, events = run_effects(w, check_traps(w, actor_id, rng), rng)
    return events


def _mon(kind, pos=(8, 4), **kw):
    """A monster carrying its table row (the trap-knowledge gates read
    mdata; the conftest make_monster contract supplies the vitals for a
    kind with no MONSTER_STATS row)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind, pos=pos, name=kind.capitalize(), mdata=ptr, mnum=ptr.pmidx, **kw
    )


def world_on_trap(trap_type):
    # the hero is POLYMORPHED: the polymorph wave's decision-6 arm
    # rehumanizes a form-death at 1 hp, so the death path stays pinned
    # through the form (PLAN-POLYMORPH.md); the trap tests that kill
    # the hero rely on it.
    return make_world(
        hero=make_hero_poly(hp=25), traps=[make_trap(trap_type, pos=(6, 4))]
    )


def test_pit_applies_its_damage_once():
    """Regression: the old architecture applied trap damage twice
    (TrapActor._apply_trap_effect subtracted HP, then
    check_and_trigger_traps called react_to_damage with the same roll).

    "Once" counts the damage APPLICATIONS, not the size: C's ordinary
    pit costs ``rnd(6)`` = 1..6 hp (trap.c 1953; ``rnd(3)`` when
    ``adj_nonconjoined_pit`` and no damage at all when stepping out of
    the conjoined twin, which the ``!conj_pit`` guard at 1951 drops),
    so the preset roll of 4 is that die and 21 hp is 25 - 4.  A spiked
    pit instead costs ``rnd(10)`` (1928) unless iron shoes make the
    spikes irrelevant (1904-1906).  ``feeltrap(trap)`` at 1855 is how
    C's ``tseen`` gets set on the way in.

    ``stuck == 10`` is a port constant: C sets
    ``set_utrap(rn1(6, 2), TT_PIT)`` -- 2..7 turns of ``u.utrap`` -- at
    trap.c 1923, before the damage.
    """
    w = world_on_trap(TrapType.PIT)
    ev = _drive(w, "player", SeqRng(5, 4))  # lead-in roll 5, pit roll 4
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 4
    assert w.hero.hp == 21
    assert w.traps["trap_0"].triggered
    assert w.hero.stuck == 10


def test_untriggered_trap_is_marked_seen():
    """The port's lead-in roll came up 75, so the hero spots the pit in
    time, keeps all 25 hp, and the trap is only marked ``seen``.

    C has no such roll.  ``dotrap`` runs the effect on the first step
    onto an unseen trap (and a levitating/flying hero skips any
    ``floor_trigger`` trap entirely, 3029-3037), and the only way past
    a pit is the already-seen arm ``already_seen && ... && !rn2(5)`` ->
    "You escape the pit." (trap.c 3038-3046) -- which is 1 in 5, and
    which leaves ``tseen`` exactly as it already was.  Read ``seen`` as
    "the hero knows about this square", not as C's post-effect ``tseen``
    (a hero who has fallen in also has it set).
    """
    w = world_on_trap(TrapType.PIT)
    ev = _drive(w, "player", SeqRng(75))
    assert not w.traps["trap_0"].triggered
    assert w.traps["trap_0"].seen
    assert w.hero.hp == 25
    assert any(isinstance(e, TrapSeenEvent) for e in ev)


def test_triggered_trap_is_inert():
    """PORT MODEL, not a C rule: C keeps the trap where it is, so
    falling into the same pit again costs another ``rnd(6)`` (trap.c
    1923/1953).  The only "already fired" bit in C is ``trap->once``
    (trap.h 26), and it belongs to the shooting traps: a LATER firing
    of an arrow or dart trap has a 1-in-15 chance of a "loud click" and
    ``deltrap`` (trap.c 1202-1208 / 1231-1239); a pit's ``once`` is used
    only by the Ranger quest's bottomless pit (1897-1901).

    So the single application (hp still 21, not 17) pins the port's
    one-shot ``Trap.triggered`` flag, which is what makes the old
    double-damage regression impossible to reintroduce.
    """
    w = world_on_trap(TrapType.PIT)
    _drive(w, "player", SeqRng(5, 4))
    _drive(w, "player", SeqRng(5, 4))
    assert w.hero.hp == 21  # no second application


def test_arrow_trap_hit_and_miss():
    """C: "An arrow shoots out at you!" (trap.c 1211), then
    ``t_missile(ARROW, trap)`` makes a REAL arrow object and
    ``dam = dmgval(otmp, &gy.youmonst)`` -- for an arrow that is
    ``rnd(oc_wsdam)`` = 1..6 against a small hero (objects.h 141-143
    gives the row 6/6), plus ``otmp->spe`` (floored at 0) and minus any
    erosion (weapon.c 215-302, 344-353).

    The to-hit is ``thitu(8, Maybe_Half_Phys(dam), &otmp, "arrow")``,
    i.e. a MISS iff ``u.uac + tlev <= rnd(20)`` (mthrowu.c 106) -- so
    with the hero's AC 5 and the trap's pseudo-level 8 the roll must be
    14..20 to hit: 7 in 20, and the comparison is STRICT at the top of
    the miss range.  A hit frees the arrow (``obfree``); a miss drops it
    on the floor with ``place_object`` + ``stackobj`` (trap.c
    1216-1224).

    The numbers here are the PORT's: a flat ``20 - ac`` = 15 threshold
    (the same divergence test_rules.py and test_uhitm.py own for melee),
    so d20 = 10 hits and d20 = 16 misses, and the third preset is the
    3 hp the port books.  Neither 15 nor the flat-d20 form is C's.
    """
    w = world_on_trap(TrapType.ARROW_TRAP)  # hero ac 5 -> port threshold 15
    ev = _drive(w, "player", SeqRng(5, 10, 3))  # lead-in, d20=10, 3 dmg
    assert [e.amount for e in ev if isinstance(e, DamageEvent)] == [3]

    w2 = world_on_trap(TrapType.ARROW_TRAP)
    ev2 = _drive(w2, "player", SeqRng(5, 16))  # d20 = 16 misses
    assert not any(isinstance(e, DamageEvent) for e in ev2)


def test_web_sticks_actor():
    """C's web time is a strength ladder whose first six arms are dice
    (trap.c 2184-2205): STR <= 3 ``rn1(6,6)`` = 6..11, < 6 ``rn1(6,4)``
    = 4..9, < 9 ``rn1(4,4)`` = 4..7, < 12 ``rn1(4,2)`` = 2..5, < 15
    ``rn1(2,2)`` = 2..3, < 18 ``rnd(2)`` = 1..2, < 69 a flat 1, and
    STR >= 69 tears through in 0 turns with the trap deleted (2198-2203).
    ``set_utrap(1, TT_WEB)`` is planted first "because time will be
    adjusted below" (2151), and a ``webmaker`` (a spider) walks on its
    own web untouched (2129-2134).

    ``stuck == 10`` is therefore a port constant: 10 is reachable only
    in the STR <= 3 arm, so no ordinary hero can be stuck that long in
    C.  The port's ``stuck`` is C's ``u.utrap``.
    """
    w = world_on_trap(TrapType.WEB)
    _drive(w, "player", SeqRng(5))
    assert w.hero.stuck == 10


def test_sleeping_gas_puts_to_sleep():
    """ "A cloud of gas puts you to sleep!" then
    ``fall_asleep(-rnd(25), TRUE)`` (trap.c 1577-1578) -- a die, 1..25
    turns, so 25 is that die's MAXIMUM and the port's flat 25 is a port
    model, not a C duration.  A hero with ``Sleep_resistance`` or
    ``breathless()`` sees only "You are enveloped in a cloud of gas!"
    (1573-1575) and keeps moving; the monster arm gates on
    ``!resists_sleep && !breathless && !helpless`` and uses
    ``sleep_monst(mtmp, rnd(25), -1)``, which sets ``mfrozen`` (not
    ``msleeping``) (1585-1592).
    """
    w = world_on_trap(TrapType.SLEEPING_GAS)
    _drive(w, "player", SeqRng(5))
    assert w.hero.sleeping == 25


def test_teleport_trap_teleports_the_hero():
    """C: a TELEP_TRAP DOES have a walk-onto trapeffect -- trap.c's
    ``trapeffect_selector`` has a TELEP_TRAP arm (2972-2973) ->
    trapeffect_telep_trap (2072-2088) -> tele_trap (teleport.c
    1491-1535) -> tele() -> safe_teleds(TELEDS_TELEPORT).

    (Wave 204 re-grounded this: the pre-wave pin read the selector as
    having no arm for the type and kept the port's magical blast stand-
    in.  The C arm is there; the blast is C's *destruction* trigger
    only -- dig.c 918-921.)

    Draws: the 30% walk roll, then safe_teleds' ``rnd(COLNO-1)`` and
    ``rn2(ROWNO)`` pair (the first random try is accepted on the
    all-floor map: preset 2 + 1 = 3, preset 1 -> (3, 1))."""
    w = world_on_trap(TrapType.TELEPORTATION)
    ev = _drive(w, "player", SeqRng(3, 2, 1))
    assert w.hero.pos == (3, 1)
    assert "You materialize in a different location!" in texts(ev)
    # C's tele_trap leaves an ordinary trap in place
    assert "trap_0" in w.traps


def test_magical_trap_hero_triggers_the_blast():
    """The hero standing on a magical trap detonates it (the port's
    named stand-in for C's destruction trigger -- the module
    docstring).  The lines: "Boom!" (C 451-452, olet != SCROLL_CLASS so
    the blast is HEARD) and the hero's caught-in line (C 594-604: the
    verbose gate passes for the generic caller -- olet TRAP_EXPLODE is
    a non-class olet).  The die's answer (the presets are the die
    answers, SeqRng as-is) sets the damage; the hero at 25 hp takes the
    full blast and dies (the death line is apply_damage's unconditional
    tail)."""
    w = world_on_trap(TrapType.ANTI_MAGIC)
    # 20 + (3+2+1) = 26.
    ev = _drive(w, "player", SeqRng(3, 2, 1))
    assert w.hero.pos == (6, 4)  # no teleport, no move
    assert "Boom!" in texts(ev)
    assert "You are caught in the explosion!" in texts(ev)
    # the form-death rehumanized (decision 6): alive at 1 hp.
    assert w.hero.alive and w.hero.hp == 1  # 25 - 26 -> 1
    assert "trap_0" not in w.traps  # C's deltrap


def test_monster_can_trigger_traps_too():
    """The monster path is ``mintrap`` (trap.c 3736), which reaches the
    same ``trapeffect_selector`` and lands in ``trapeffect_pit``'s
    ``else`` arm: ``thitm(0, mtmp, (struct obj *) 0,
    rnd(relevant_spikes ? 10 : 6), FALSE)`` (2005-2006), i.e. 1..10 hp
    from a spiked pit (``relevant_spikes`` starts TRUE for SPIKED_PIT,
    1836, and ``wearing_iron_shoes`` clears it, 2004) -- the goblin's
    8 hp minus the preset 7 leaves 1.  C also sets ``mtrapped = 1``
    unless the monster ``passes_walls`` (1992-1993).

    Two C gates this fresh goblin does not meet, worth naming because
    "a monster always triggers a trap" is false: a monster that has
    already SEEN such a trap escapes it 3 times in 4
    (``already_seen && rn2(4)``, 3815-3816), and a flying/levitating
    monster skips any ``floor_trigger`` trap outright (3812-3813) --
    SPIKED_PIT is one (1075).
    """
    w = make_world(
        monsters=[make_monster(pos=(6, 4))],
        traps=[make_trap(TrapType.SPIKED_PIT, pos=(6, 4))],
    )
    _drive(w, "goblin_0", SeqRng(5, 7))
    assert w.actors["goblin_0"].hp == 1
    assert w.traps["trap_0"].triggered


def _seen(w):
    """C's moveloop runs vision_recalc() before rhack, so a trap that
    goes off mid-game sees the room; the direct check_traps() helper
    needs the same recalc (the _fire_world / _spore_world shape)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    return w


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# The trap-knowledge writers (Wave 69): C 3819-3820 -- the triggering
# actor's mon_learns_traps + mons_see_trap's watching-monster walk
# (mondata.c 1641-1655).  Monster.mtrapseen existed since Wave 60 with
# live readers (the mfndpos / m_search_items trap gates) and no writer;
# this is the first one.
# ------------------------------------------------------------


def test_triggered_trap_teaches_the_triggering_monster():
    """C 3819: ``mon_learns_traps(mtmp, tt)`` -- whoever stepped on it
    remembers the type.  The goblin triggers the pit (the port's 30%
    stand-in), so its mtrapseen carries the PIT bit (ttyp 1, the
    TRAP_TTYPS table).  The hero gets the SAME write when HE triggers
    (C runs the arm for any actor -- the dotrap / mintrap tail is one
    code path); the port's reader of the hero's knowledge is the
    ``Trap.seen`` bit, so the mtrapseen half is inert for him."""
    from core.monmove import TRAP_TTYPS

    w = make_world(
        monsters=[_mon("goblin", pos=(6, 4))],
        traps=[make_trap(TrapType.PIT, pos=(6, 4))],
    )
    _drive(w, "goblin_0", SeqRng(5, 7))  # trigger, pit dmg 7
    bit = 1 << (TRAP_TTYPS[TrapType.PIT] - 1)
    assert w.actors["goblin_0"].mtrapseen == bit
    assert w.hero.mtrapseen == 0  # the hero is not on the square
    # the hero's OWN trigger writes his (inert) mtrapseen too
    w2 = world_on_trap(TrapType.PIT)
    _drive(w2, "player", SeqRng(5, 4))
    assert w2.hero.mtrapseen == bit


def test_monsters_watch_the_trap_and_learn_it():
    """C: mons_see_trap (mondata.c 1641-1655) -- the OTHER monsters
    with eyes and a line of sight to the square learn the type too.
    The kobold watches from two squares away (the all-floor test map,
    clear_path holds); the goblin (far away, no line -- C's dist2 gate
    is a named skip, the m_cansee gate is the live half; here the
    kobold's sight is the discriminator through the wall fixture).

    The wall variant pins the m_cansee gate: with a STONE column
    between the watcher and the trap square it learns NOTHING."""
    from core.monmove import TRAP_TTYPS

    # the clear map: the kobold watches and learns
    kobold = _mon("kobold", pos=(8, 4))
    w = _seen(
        make_world(
            hero=make_hero(pos=(2, 2)),
            monsters=[_mon("goblin", pos=(6, 4)), kobold],
            traps=[make_trap(TrapType.PIT, pos=(6, 4))],
        )
    )
    _drive(w, "goblin_0", SeqRng(5, 7))
    bit = 1 << (TRAP_TTYPS[TrapType.PIT] - 1)
    assert kobold.mtrapseen == bit

    # the wall between watcher and trap: nothing learned
    kobold2 = _mon("kobold", pos=(8, 4))
    w2 = _seen(
        make_world(
            map=make_map(walls=((7, 3), (7, 4), (7, 5))),
            hero=make_hero(pos=(2, 2)),
            monsters=[_mon("goblin", pos=(6, 4)), kobold2],
            traps=[make_trap(TrapType.PIT, pos=(6, 4))],
        )
    )
    _drive(w2, "goblin_0", SeqRng(5, 7))
    assert kobold2.mtrapseen == 0


def test_mons_see_trap_skips_animal_mindless_and_eyeless():
    """C's fmon-walk gates (1648-1650): ``is_animal || mindless ||
    !haseyes`` monsters do NOT learn.  The jackal (M1_ANIMAL) and the
    acid blob (M1_MINDLESS -- a C fact the round pinned: the blob is
    eyeless AND mindless; the port's haseyes is M1_NOEYES, mondata.h
    46, the same flag C's is) stand adjacent to the trap; neither
    carries the bit, while the sighted kobold two squares off does (the
    clear-map variant of the watch test).

    The bat arm (its mcansee is its own blindsight in C) is a named
    divergence: the port's m_can_see reads the clear_path line for it
    too, and on the recalc'd fixture the (5,4)->(6,4) sight does NOT
    hold, so the port's bat learns NOTHING where C's would -- pinned as
    observed."""
    from core.monmove import TRAP_TTYPS

    jackal = _mon("jackal", pos=(6, 3))
    blob = _mon("acid blob", pos=(6, 5))
    bat = _mon("bat", pos=(5, 4))
    kobold = _mon("kobold", pos=(8, 4))
    w = _seen(
        make_world(
            hero=make_hero(pos=(2, 2)),
            monsters=[
                _mon("goblin", pos=(6, 4)),
                jackal,
                blob,
                bat,
                kobold,
            ],
            traps=[make_trap(TrapType.PIT, pos=(6, 4))],
        )
    )
    _drive(w, "goblin_0", SeqRng(5, 7))
    bit = 1 << (TRAP_TTYPS[TrapType.PIT] - 1)
    assert jackal.mtrapseen == 0  # is_animal
    assert blob.mtrapseen == 0  # mindless (M1_MINDLESS)
    assert bat.mtrapseen == 0  # the named divergence, pinned as observed
    assert kobold.mtrapseen == bit  # the sighted watcher learns


def test_mons_see_trap_learns_only_the_fired_type():
    """The watchers learn the trap's OWN type only (C's
    ``mon_learns_traps(mtmp, ttmp->ttyp)``) -- a web going off teaches
    the WEB bit (ttyp 10), not the pit one."""
    from core.monmove import TRAP_TTYPS

    kobold = _mon("kobold", pos=(8, 4))
    w = _seen(
        make_world(
            hero=make_hero(pos=(2, 2)),
            monsters=[_mon("goblin", pos=(6, 4)), kobold],
            traps=[make_trap(TrapType.WEB, pos=(6, 4))],
        )
    )
    _drive(w, "goblin_0", SeqRng(5))  # trigger (no damage die)
    assert kobold.mtrapseen == 1 << (TRAP_TTYPS[TrapType.WEB] - 1)


def test_mons_see_trap_direct_call_shape():
    """The direct call: mons_see_trap walks the world's actors, skips
    the hero and the flat-stat monsters, and writes the trap's ttyp --
    the same shape check_traps runs on the trigger arm (C's two call
    sites, trap.c 3052 / 3820)."""
    from core.monmove import TRAP_TTYPS

    kobold = _mon("kobold", pos=(6, 3))
    w = _seen(make_world(monsters=[kobold], traps=[]))
    trap = make_trap(TrapType.FIRE_TRAP, pos=(6, 4))
    mons_see_trap(w, trap)
    assert kobold.mtrapseen == 1 << (TRAP_TTYPS[TrapType.FIRE_TRAP] - 1)
    # the hero is never in C's fmon walk
    assert w.hero.mtrapseen == 0


def test_disarmed_trap_is_inert():
    """C has no ``disarmed`` bit -- a successful #untrap DESTROYS the
    trap.  For an arrow trap the success arm is
    ``disarm_shooting_trap(ttmp, ARROW)``: ``You("disarm %s trap.")``
    then ``cnv_trap_obj(ARROW, 50 - rnl(50), ttmp, FALSE)``, which
    places that many arrows on the square and calls ``deltrap``
    (trap.c 5666-5676 / 5344-5374).  A pit cannot be disarmed at all
    ("You cannot disable this trap." / "Try filling the pit instead.",
    5980-5990), and an unsqueaked board or a bear trap is repaired or
    converted the same way.

    The attempt itself is a skill roll -- ``untrap_prob`` returns
    ``rn2(chance)`` with chance starting at 3 and moving with
    Confusion/Blind/Stunned/Fumbling/``madeby_u``/role (5291-5340) --
    and a failure sets the trap off instead ("Whoops...",
    ``dotrap(ttmp, FAILEDUNTRAP)``, 5483-5520).  Only a trap the hero
    has already seen can even be worked on
    (``if (ttmp && !ttmp->tseen) ttmp = 0;``, 5895-5896).

    So the port's ``Trap.disarmed`` -- the trap stays in the world, it
    just skips its effect -- and its roll-free ``disarm_trap`` (no rng
    parameter) are port models.  This pins that the flag really does
    stop the effect, which is the only thing the port needs it for.
    """
    w = world_on_trap(TrapType.ARROW_TRAP)
    disarm_trap(w, "trap_0", "player")
    assert w.traps["trap_0"].disarmed
    _drive(w, "player", SeqRng(5))
    assert not w.traps["trap_0"].triggered


# ------------------------------------------------------------
# The magical traps (C: trap.h's is_magical_trap -- the port's
# MAGICAL_TRAP_TYPES): the generic blast (scrolls.explode_generic,
# the TRAP_EXPLODE / AD_MAGM subset) instead of a trapeffect_*
# entry (C has none -- the blast is the destruction trigger's, dig.c
# 918-921).
# ------------------------------------------------------------


def test_magical_trap_blasts_and_deletes_itself():
    """C's dig.c 918-921 caller: ``explode(x, y, 0, 20 + d(3, 6),
    TRAP_EXPLODE, EXPL_MAGICAL)`` then ``deltrap(ttmp)``.  The port
    answers the walk-onto trigger with the same blast (the named
    stand-in for C's destruction trigger, the module docstring).

    The die: the port's ``roll(rng, 6, 3)`` draws randint per die, so
    the presets are the die answers (SeqRng as-is) and the damage
    is 20 + 6 = 26 -- the hero at 25 hp takes it all and dies (the
    death line is apply_damage's unconditional tail).  The lines: "Boom!"
    (C 451-452, olet != SCROLL_CLASS so the blast is heard) and the
    hero's caught-in line (C 594-604, the verbose gate passes -- the
    generic caller's olet is TRAP_EXPLODE, a non-class olet).  The trap
    is DELETED (C's deltrap), not merely triggered.

    The anti-magic trap is C's ANTI_MAGIC (trap.h's separate row), and
    C's trapeffect_selector has no arm for it either -- the old port's
    "anti magic trap cancels your items" was an invention; the
    cancellation machinery (items.cancel_items) belongs to C's
    cancellation ZAP (zap.c 745), not to this trap."""
    w = make_world(
        hero=make_hero_poly(hp=25),
        traps=[make_trap(TrapType.ANTI_MAGIC, pos=(6, 4))],
    )
    # 20 + (3+2+1) = 26.
    ev = _drive(w, "player", SeqRng(3, 2, 1))
    assert w.hero.pos == (6, 4)  # no effect of its own
    assert "Boom!" in texts(ev)
    assert "You are caught in the explosion!" in texts(ev)
    # the form-death rehumanized (decision 6): alive at 1 hp.
    assert w.hero.alive and w.hero.hp == 1  # 25 - 26 -> 1
    assert "trap_0" not in w.traps  # C's deltrap


def test_magical_trap_monster_trigger_hero_unharmed():
    """C's uhurt gate (465-466: ``u_at(xx, yy)`` inside the 3x3 walk):
    a hero NOT on a blast square takes no damage.  The port's
    ``check_traps`` only fires a trap UNDER the acting actor (C's
    dotrap / mintrap run for whoever steps on it), so the scenario is
    a goblin standing on the magical trap (it triggers the blast) with
    the hero far away: the goblin is on the blast centre, takes the
    full damage and dies; the hero (off the 3x3) is unharmed and sees
    only the "Boom!" + the goblin's caught-in line (cansee-gated, so
    the world is vision-recalced).  The die presets are the die answers
    (SeqRng as-is): 3 + 2 + 1 = 6, so the damage is 20 + 6 = 26; the
    goblin (8 hp) dies to it."""
    goblin = make_monster("goblin", pos=(6, 4))
    w = _seen(
        make_world(
            hero=make_hero(pos=(2, 2)),
            monsters=[goblin],
            traps=[make_trap(TrapType.ANTI_MAGIC, pos=(6, 4))],
        )
    )
    ev = _drive(w, "goblin_0", SeqRng(3, 2, 1))
    assert not w.actors["goblin_0"].alive
    assert "Goblin is caught in the explosion!" in texts(ev)
    assert any("dies!" in t for t in texts(ev))
    assert w.hero.hp == 25  # off the blast -- no uhurt
    assert "trap_0" not in w.traps  # C's deltrap


def test_magical_trap_magic_resistor_takes_no_damage():
    """C's explosionmask AD_MAGM arm (78-81): a magic-resisting monster
    gets EXPL_MON (517-526) -- NO blast damage and NO "resists" line
    (that line is the ELSE branch's).  The port reads the same gate
    through ``mondata.resists_magm`` over the fixture's mdata row (the
    gray dragon's PM row carries MR_MAGR, mondata.py's resists_magm --
    the baby-gray-dragon arm included, C's mondata.c 213-244).  The
    dragon stands on the trap (it triggers); the hero is ADJACENT, on a
    blast square, and takes the full damage (the die presets are the
    die answers, SeqRng as-is: 3 + 2 + 1 = 6, so 26 -- the hero dies
    at 25 hp)."""
    from core.monst import MONS, PM_GRAY_DRAGON

    dragon = make_monster(
        "gray dragon",
        pos=(6, 4),
        hp=30,
        max_hp=30,
        ac=0,
        name="gray dragon",
        mdata=MONS[PM_GRAY_DRAGON],
        m_lev=5,
    )
    w = _seen(
        make_world(
            # adjacent -- on a blast square; POLYMORPHED so the
            # decision-6 form-death rehumanize keeps the death path
            # pinned (PLAN-POLYMORPH.md).
            hero=make_hero_poly(hp=25, pos=(6, 3)),
            monsters=[dragon],
            traps=[make_trap(TrapType.ANTI_MAGIC, pos=(6, 4))],
        )
    )
    ev = _drive(w, "gray dragon_0", SeqRng(3, 2, 1))
    # the magic resistor: no damage, no "resists" line, no death
    assert w.actors[dragon.id].hp == 30
    assert not any("resists" in t for t in texts(ev))
    assert "gray dragon is caught in the explosion!" in texts(ev)
    # the adjacent hero took the blast and rehumanized (decision 6).
    assert w.hero.alive and w.hero.hp == 1
    assert "trap_0" not in w.traps


# ------------------------------------------------------------
# minstapetrify (C: trap.c 3861-3883, the ohitmon caller's arm)
# ------------------------------------------------------------


def test_minstapetrify_drops_intrinsic_speed_and_says_so():
    """C 3872-3874 (Wave 227): minstapetrify calls
    ``mon_adjust_speed(mon, -3)`` -- the petrify arm of worn.c: an
    intrinsically fast monster drops to normal speed and the hero sees
    "<Monnam> is slowing down." BEFORE the stone line (C 3876-3877).
    Both lines are Monnam-framed ("The goblin ..."), C's own shape."""
    from core.traps import minstapetrify
    from core.vision import vision_recalc

    mon = make_monster("goblin", pos=(8, 4), lev=1, name="goblin")
    mon.mdata = _row("goblin")
    mon.mnum = mon.mdata.pmidx
    mon.permspeed = mon.mspeed = 2  # MFAST
    w = make_world(hero=make_hero(pos=(6, 4)), monsters=[mon])
    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]

    events = next(minstapetrify(w, mon, True, SeqRng()))
    msgs = [e.text for e in events if isinstance(e, MessageEvent)]
    assert msgs == ["The goblin is slowing down.", "The goblin turns to stone."]
    assert (mon.permspeed, mon.mspeed) == (0, 0)
