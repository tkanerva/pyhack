"""Wave 143's pins for the anger bookkeeping: monmove.setmangry +
monmove.peacefuls_respond (C: mon.c 4274-4327 / 4171-4266) and the
timed flee primitive monmove.monflee (C: monmove.c 461-530).

The sight shape is the Wave-137 rule: `can_see` reads the hero's
IN_SIGHT view array, so every pin that needs the hero to SEE a
monster sets `w.vision.could_see[y][x] |= IN_SIGHT` after
`vision_recalc` (the map's `viz_clear` gates the DISPLAY, not
`can_see`).  The `m_can_see_u` half needs no matrix (the port's
reduction: the hero visible => the monster sees the hero).
"""

from __future__ import annotations

from conftest import make_hero, make_monster, make_world

from core.events import MessageEvent
from core.monmove import monflee, peacefuls_respond, setmangry
from core.monst import MONS, PM_NAMES
from core.vision import vision_recalc


class SeqRng:
    """The conftest stand-in shape (presets verbatim through
    randint); the anger pins count the draws, so the stand-in is
    local."""

    def __init__(self, presets):
        self.presets = list(presets)

    def randint(self, a, b):
        assert self.presets, f"the draw-free path drew ({a}, {b})"
        return self.presets.pop(0)

    def rn2(self, n):
        return self.presets.pop(0) % n


def _sight(w) -> None:
    """Every square of the fixture map in the hero's IN_SIGHT view
    (the Wave-137 recipe; the open fixture map needs no path walk)."""
    from core.vision import IN_SIGHT

    vision_recalc(w)
    for y in range(w.map.height):
        for x in range(w.map.width):
            w.vision.could_see[y][x] |= IN_SIGHT


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# --------------------------------------------------------------- setmangry


def test_setmangry_wild_peaceful_humanoid_flips_and_speaks():
    """C 4298-4315: a peaceful wild humanoid loses mpeaceful and
    says "the N gets angry!" when the hero can see it.  The fixture
    carries the orc ROW (the humanoid gate reads mdata, not the id:
    the mnum / mdata pair rule)."""
    w = make_world(hero=make_hero(pos=(4, 4)), monsters=[make_monster(kind="orc")])
    orc = w.actors["orc_0"]
    # the FIXTURE's mdata is None (make_monster is the flat-stat
    # shape) -- the humanoid gate reads the ROW, so the fixture needs
    # the real one (the mnum / mdata pair rule)
    orc.mdata = MONS[PM_NAMES.index("orc")]  # the orc row (M1_HUMANOID)
    orc.mpeaceful = True
    _sight(w)

    events = setmangry(w, orc, via_attack=False)

    assert orc.mpeaceful is False
    assert _texts(events) == ["the Orc gets angry!"]


def test_setmangry_non_peaceful_clears_strategy_but_flips_nothing():
    """C 4297-4299: the STRAT_WAITMASK clear is UNCONDITIONAL, but a
    hostile monster prints NOTHING (the peaceful gate returns first)."""
    from core.makemon import STRAT_CLOSE, STRAT_WAITFORU

    w = make_world(hero=make_hero(pos=(4, 4)), monsters=[make_monster(pos=(6, 4))])
    goblin = w.actors["goblin_0"]
    goblin.mstrategy = STRAT_CLOSE | STRAT_WAITFORU | 0x40  # a non-mask bit survives
    _sight(w)

    events = setmangry(w, goblin, via_attack=False)

    assert goblin.mstrategy == 0x40
    assert events == []


def test_setmangry_pet_keeps_its_peace():
    """C 4303-4304: the mtame early-out -- a pet is never made angry
    this way (no message, mpeaceful untouched)."""
    w = make_world(
        hero=make_hero(pos=(4, 4)), monsters=[make_monster(kind="orc", mtame=2)]
    )
    dog = w.actors["orc_0"]
    dog.mdata = make_monster(kind="orc").mdata
    dog.mpeaceful = True
    _sight(w)

    events = setmangry(w, dog, via_attack=False)

    assert dog.mpeaceful is True
    assert events == []


def test_setmangry_non_humanoid_growl_arm_speaks():
    """C 4316-4317's ELSE arm: a NON-humanoid monster's anger line
    is the growl -- the port has no sound library, so the growl arm
    carries C's "gets angry!" line (the named setvoice row records
    the gap).  This pin keeps the arm honest: the line prints whether
    or not the hero sees the monster (the see gate is the humanoid
    arm's alone)."""
    w = make_world(hero=make_hero(pos=(4, 4)), monsters=[make_monster(kind="bat")])
    bat = w.actors["bat_0"]
    bat.mdata = MONS[PM_NAMES.index("jackal")]  # a non-humanoid row
    bat.mpeaceful = True
    _sight(w)

    events = setmangry(w, bat, via_attack=False)

    assert bat.mpeaceful is False
    assert _texts(events) == ["the Bat gets angry!"]


def test_setmangry_walled_in_monster_is_silent():
    """C 4314's couldsee gate: a humanoid the hero CANNOT see prints
    NOTHING when it flips (the mutation pin: a neutered see gate
    turns this red -- the flip still happens, the line does not).
    The shape: a WALL column between hero and monster -- the port's
    vision_recalc lazily fills the whole OPEN map on the first can_see
    query (a bare fixture always answers "in sight"), so the wall is
    the fixture shape that answers FALSE."""
    from conftest import make_map

    # the wall column at x=4 blocks the line of sight: the hero at
    # (2, 4), the orc at (8, 4) -- the column spans the WHOLE map
    # height (a partial wall leaves a see-around path; the fixture
    # map is 12x8)
    m = make_map(walls=[(4, y) for y in range(8)])
    w = make_world(
        map=m,
        hero=make_hero(pos=(2, 4)),
        monsters=[make_monster(kind="orc", pos=(8, 4))],
    )
    orc = w.actors["orc_0"]
    orc.mdata = MONS[PM_NAMES.index("orc")]  # the humanoid gate reads the ROW
    orc.mpeaceful = True
    # NO _sight(): the wall column blocks the line of sight

    from core.vision import can_see

    assert not can_see(w, orc.pos)  # the gate's own answer is FALSE

    events = setmangry(w, orc, via_attack=False)

    assert orc.mpeaceful is False  # the flip happened
    assert events == []  # but the line did not print


def test_setmangry_blind_hero_keeps_the_engraving():
    """C 4291-4293: the "The engraving beneath you fades." line is
    Blind-gated, but the engraving is deleted EITHER WAY -- a blind
    hero sees the hypocrisy line without the fade line, and the
    square is still clean (the mutation pin: a neutered del_engr_at
    leaves the engraving and this assert turns red)."""
    from core.engrave import E_DUST, engr_at, make_engr_at

    w = make_world(hero=make_hero(pos=(4, 4), blind=5), monsters=[])
    make_engr_at(w.map, 4, 4, "Elbereth", E_DUST)

    # the target stands ON the hero's square (C's u.ux/u.uy read):
    # a non-onscary peaceful target -- the `|| mpeaceful` disjunct.
    orc = make_monster(kind="orc", pos=(4, 4))
    orc.mdata = MONS[PM_NAMES.index("orc")]
    orc.mpeaceful = True
    _sight(w)

    events = setmangry(w, orc, via_attack=True)

    # the flip tail still speaks (C 4313-4318: the anger line is
    # independent of the blindness -- the hero's Blind gates only the
    # fade line; the target stands ON the hero's square, so the
    # couldsee gate of the tail reads the hero's own square)
    assert _texts(events) == [
        "You feel like a hypocrite.",
        "the Orc gets angry!",
    ]
    assert engr_at(w.map, 4, 4) is None


def test_setmangry_sees_the_engraving_fade_when_not_blind():
    """C 4291-4293's live arm: the fade line prints for a seeing
    hero and the engraving is deleted."""
    from core.engrave import E_DUST, engr_at, make_engr_at

    w = make_world(hero=make_hero(pos=(4, 4)), monsters=[])
    make_engr_at(w.map, 4, 4, "Elbereth", E_DUST)
    orc = make_monster(kind="orc", pos=(4, 4))
    orc.mdata = MONS[PM_NAMES.index("orc")]
    orc.mpeaceful = True
    _sight(w)

    events = setmangry(w, orc, via_attack=True)

    assert _texts(events) == [
        "You feel like a hypocrite.",
        "The engraving beneath you fades.",
        "the Orc gets angry!",
    ]
    assert engr_at(w.map, 4, 4) is None


def test_setmangry_no_engraving_no_hypocrisy():
    """The via_attack head is gated on the engraving: without one the
    flip is silent (C 4276's engr_at gate)."""
    w = make_world(hero=make_hero(pos=(4, 4)), monsters=[make_monster(kind="orc")])
    orc = w.actors["orc_0"]
    orc.mdata = MONS[PM_NAMES.index("orc")]
    orc.mpeaceful = True
    _sight(w)

    events = setmangry(w, orc, via_attack=True)

    assert _texts(events) == ["the Orc gets angry!"]


# --------------------------------------------------- peacefuls_respond


def test_peacefuls_respond_low_level_bystander_flees_and_flips():
    """C 4222-4246: a peaceful humanoid bystander whose mlevel <
    rn2(10) flees (the "turns to flee." line) and loses its peace.
    Draws: rn2(5) gasp, rn2(10) flee arm, rn2(50) fleetime."""
    orc_row = MONS[PM_NAMES.index("orc")]
    goblin_row = MONS[PM_NAMES.index("goblin")]
    w = make_world(
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="goblin", pos=(6, 4), mpeaceful=True),  # the target
            make_monster(kind="orc", pos=(8, 4), mpeaceful=True),  # the bystander
        ],
    )
    target = w.actors["goblin_0"]
    target.mdata = goblin_row  # C's mndx reads the ROW, not the id
    bystander = w.actors["orc_0"]
    bystander.mdata = orc_row  # the orc row (mlevel 1)
    _sight(w)

    events = peacefuls_respond(w, target, rng=SeqRng([0, 5, 3]))

    assert _texts(events) == ["the Orc turns to flee.", "the Orc gets angry!"]
    assert bystander.mpeaceful is False
    assert bystander.mflee == 1
    assert bystander.mfleetim == 3 + 25  # C 4226: rn2(50) + 25


def test_peacefuls_respond_high_level_bystander_only_flips():
    """C 4222's flee arm is mlevel-gated (``mlevel < rn2(10)``): the
    ORC row carries mlevel 1, so the preset-1 answer (1 < 1 is FALSE)
    makes the gate FALSE -- the bystander does NOT flee but still
    flips (the CONTROL of the arm above; the flee die is never
    drawn)."""
    goblin_row = MONS[PM_NAMES.index("goblin")]
    w = make_world(
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="goblin", pos=(6, 4), mpeaceful=True),  # the target
            make_monster(kind="orc", pos=(8, 4), mpeaceful=True),  # the bystander
        ],
    )
    target = w.actors["goblin_0"]
    target.mdata = goblin_row
    bystander = w.actors["orc_0"]
    bystander.mdata = MONS[PM_NAMES.index("orc")]  # the orc row (mlevel 1)
    _sight(w)

    # draws: rn2(5) gasp, rn2(10) -> 1 (the gate 1 < 1 is FALSE: no
    # flee, no flee die)
    events = peacefuls_respond(w, target, rng=SeqRng([0, 1]))

    assert _texts(events) == ["the Orc gets angry!"]
    assert bystander.mpeaceful is False
    assert bystander.mflee == 0


def test_peacefuls_respond_sleeping_bystander_is_skipped():
    """C 4184's msleeping term: a sleeping bystander neither flees
    nor flips (the gate precedes every draw -- the sleeping one's
    absence from the draw stream is the pin)."""
    w = make_world(
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="orc", pos=(6, 4), mpeaceful=True),  # the target
            make_monster(kind="goblin", pos=(8, 4), mpeaceful=True, sleeping=5),
        ],
    )
    target = w.actors["orc_0"]
    target.mdata = MONS[PM_NAMES.index("orc")]  # the orc row (mlevel 1)
    bystander = w.actors["goblin_0"]
    bystander.mdata = MONS[PM_NAMES.index("goblin")]  # the goblin row (mlevel 0)
    _sight(w)

    # C 4180-4181 skips the TARGET explicitly ("the mpeaceful test
    # catches this since mtmp is no longer peaceful, but be explicit"),
    # and C 4184's msleeping term skips the sleeping bystander -- so
    # the walk draws NOTHING: the EMPTY rng is the tripwire (a gate
    # that ran after a draw would raise IndexError here).
    events = peacefuls_respond(w, target, rng=SeqRng([]))

    assert events == []
    assert bystander.mpeaceful is True
    assert bystander.sleeping == 5  # untouched
    assert target.mpeaceful is True  # C skips the target (4180-4181)


def test_peacefuls_respond_same_species_arm_flees():
    """C 4248-4257: a non-humanoid bystander of the target's species
    spends rn2(3) / rn2(4) / rn2(6) and flees (rn2(25) + 15); the
    port carries NO "And then starts to flee." tail (the growl
    stand-in never sets last_msg -- the docstring's divergence)."""
    w = make_world(
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="bat", pos=(6, 4), mpeaceful=True),  # the target
            make_monster(
                kind="bat", id="bat_1", pos=(8, 4), mpeaceful=True
            ),  # the bystander (the hand-built distinct id: the fixture's id derives from the kind)
        ],
    )
    jackal = MONS[PM_NAMES.index("jackal")]
    target = w.actors["bat_0"]
    target.mdata = jackal
    bystander = w.actors["bat_1"]
    bystander.mdata = jackal  # the SAME row (the port's identity comparison)
    _sight(w)

    events = peacefuls_respond(w, target, rng=SeqRng([0, 0, 0, 2]))

    assert events == []  # the flee line is the bystander's own (no message here)
    assert bystander.mflee == 1
    assert bystander.mfleetim == 2 + 15  # C 4257: rn2(25) + 15


# ---------------------------------------------------------------- monflee


def test_monflee_timed_sets_fleetim_and_flag():
    """C 484/526: a fresh monster gets the timer (capped at 127) and
    mflee = 1."""
    mon = make_monster(kind="goblin", pos=(6, 4))

    monflee(mon, 30, first=True, fleemsg=False)

    assert mon.mflee == 1
    assert mon.mfleetim == 30


def test_monflee_accumulates_on_an_already_fleeing_monster():
    """C 479-484: first=True on a fleeing monster ACCUMULATES the
    timers (capped); first=False always runs the body (the scroll's
    untimed call shape)."""
    mon = make_monster(kind="goblin", pos=(6, 4))
    mon.mflee = 1
    mon.mfleetim = 50

    monflee(mon, 100, first=True, fleemsg=False)
    assert mon.mfleetim == 127  # the C 484 cap

    monflee(mon, 0, first=False, fleemsg=False)
    assert mon.mfleetim == 0  # C: "don't lose untimed scare"
    assert mon.mflee == 1


def test_monflee_zero_fleetime_is_untimed():
    """C 477-478: fleetime 0 zeroes mfleetim (the untimed flee)."""
    mon = make_monster(kind="goblin", pos=(6, 4))
    mon.mfleetim = 42

    monflee(mon, 0, first=True, fleemsg=False)

    assert mon.mfleetim == 0
    assert mon.mflee == 1


# ------------------------------------------------ the Wave-144 WIRING
#
# The tail: setmangry's C 4325-4326 `if (!svc.context.mon_moving)
# peacefuls_respond(mtmp)` -- the filter is FALSE at every hero-action
# site, so the walk runs INSIDE setmangry when a die is on hand.


def test_setmangry_calls_the_bystanders_walk_when_handed_a_die():
    """C 4325-4326 wired (Wave 144): a peaceful target flipped with an
    rng walks the bystanders too -- the second peaceful humanoid loses
    its peace through the walk's flip arm (the draws: the target's own
    rn2(5) gasp + rn2(10) flee gate, then the bystander's same pair)."""
    orc_row = MONS[PM_NAMES.index("orc")]
    goblin_row = MONS[PM_NAMES.index("goblin")]
    w = make_world(
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="goblin", pos=(6, 4), mpeaceful=True),  # the target
            make_monster(kind="orc", pos=(8, 4), mpeaceful=True),  # the bystander
        ],
    )
    target = w.actors["goblin_0"]
    target.mdata = goblin_row
    bystander = w.actors["orc_0"]
    bystander.mdata = orc_row
    _sight(w)

    # draws: the target rn2(5) + rn2(10) (1 -> no flee), the
    # bystander rn2(5) + rn2(10) (0 -> 1 < 0 FALSE, no flee either)
    events = setmangry(w, target, via_attack=False, rng=SeqRng([0, 1, 0, 1]))

    assert target.mpeaceful is False
    assert bystander.mpeaceful is False  # the walk's flip arm
    assert _texts(events) == ["the Goblin gets angry!", "the Orc gets angry!"]


def test_setmangry_no_die_answers_the_walk_false():
    """The no-die reading (C's setmangry takes no rng; the port's
    maybe_tame call shape): without a die the bystander walk answers
    FALSE -- the target still flips and speaks, the bystander does not
    move (the EMPTY rng is the tripwire: a walk that drew would raise
    IndexError)."""
    goblin_row = MONS[PM_NAMES.index("goblin")]
    w = make_world(
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="goblin", pos=(6, 4), mpeaceful=True),  # the target
            make_monster(kind="orc", pos=(8, 4), mpeaceful=True),  # the bystander
        ],
    )
    target = w.actors["goblin_0"]
    target.mdata = goblin_row
    bystander = w.actors["orc_0"]
    bystander.mdata = MONS[PM_NAMES.index("orc")]
    _sight(w)

    events = setmangry(w, target, via_attack=False)

    assert target.mpeaceful is False
    assert bystander.mpeaceful is True
    assert _texts(events) == ["the Goblin gets angry!"]


def test_setmangry_bystanders_flag_off_skips_the_walk():
    """The explicit `bystanders=False` caller shape (the no-die
    reading made explicit): the walk does not run even with a die --
    the EMPTY rng is the tripwire."""
    w = make_world(
        hero=make_hero(pos=(4, 4)),
        monsters=[
            make_monster(kind="goblin", pos=(6, 4), mpeaceful=True),  # the target
            make_monster(kind="orc", pos=(8, 4), mpeaceful=True),  # the bystander
        ],
    )
    target = w.actors["goblin_0"]
    target.mdata = MONS[PM_NAMES.index("goblin")]
    bystander = w.actors["orc_0"]
    bystander.mdata = MONS[PM_NAMES.index("orc")]
    _sight(w)

    events = setmangry(w, target, via_attack=False, rng=SeqRng([]), bystanders=False)

    assert target.mpeaceful is False
    assert bystander.mpeaceful is True
    assert _texts(events) == ["the Goblin gets angry!"]


# ------------------------------------------------ the kick site (Wave 144)


def test_kick_angers_a_peaceful_target_before_the_kick_line():
    """C 151-152 (wired Wave 144): kick_monster's FIRST act is
    `setmangry(mon, TRUE)` -- "anger target even if wild miss will
    occur" -- so the anger line rides AHEAD of "You kick the Orc.".
    The fixture is a peaceful wild humanoid (the orc ROW; the human
    hero's kick damage zeroes on a thick-skinned row, so the flip is
    the observable, not the damage)."""
    from conftest import SeqRng as _SeqRng

    from core.kick import dokick
    from core.monst import MONS, PM_NAMES

    w = make_world(
        hero=make_hero(pos=(6, 4)),
        monsters=[make_monster(kind="orc", pos=(7, 4))],
    )
    orc = w.actors["orc_0"]
    orc.mdata = MONS[PM_NAMES.index("orc")]  # the humanoid gate reads the ROW
    orc.mpeaceful = True
    _sight(w)

    # Wave 249: the monster branch is a GENERATOR (the kickdmg martial
    # reel-back needs the yield-to-apply protocol) -- drive it the way
    # step's pump does
    from typing import Generator

    from core.rules import process_events

    rng = _SeqRng(0, 0, 0)
    out = dokick(w, "player", 1, 0, rng)
    if isinstance(out, Generator):
        events = []
        try:
            batch = next(out)
            while True:
                events += process_events(w, batch, rng)
                batch = out.send([])
        except StopIteration as stop:
            events += process_events(w, list(stop.value or []), rng)
    else:
        events = out

    assert orc.mpeaceful is False
    texts = _texts(events)
    assert texts[0] == "the Orc gets angry!"  # C 152: BEFORE the kick line
    assert "You kick the Orc." in texts
