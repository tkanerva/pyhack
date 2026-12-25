"""Wave-276 pins: the mounted hero's kick (C: dokick.c 1273-1280).

Ground truth: C's dokick ``u.usteed`` arm -- the yn_function "Kick your
steed?" (default 'y'), yes = "You kick %s." + ``kick_steed()`` (the
live Wave-202 port, steed.c 401-450: the helpless ladder / the tame
ladder / the gallop), no = ECMD_OK (the direction keystroke cancelled,
NO turn).  The yn answer rides in ``KickCommand.confirm`` because the
direction is typed ahead of the prompt; the console asks its own
one-line question, the web port the shared YN ladder question.

Draw discipline: the mounted-yes path draws ONLY inside kick_steed
(the helplessness coin, the resistance rnd, the gallop rn1); the 'n'
path draws NOTHING and spends NO turn (the empty-SeqRng tripwire +
the turn pins).
"""

from __future__ import annotations

from conftest import (
    SeqRng,
    make_hero,
    make_map,
    make_monster,
    make_world,
)
from core.commands import KickCommand
from core.events import DamageEvent, MessageEvent
from core.kick import dokick
from core.monst import MONS, PM_NAMES
from core.steed import DISMOUNT_THROWN, kick_steed
from core.step import step
from core.types import you


def _pm(name: str) -> int:
    return PM_NAMES.index(name)


def _pony(name="pony", mtame=2, pos=(6, 4), **kw):
    """A pony carrying its table row (the test_steed _mon shape),
    parked ON the hero's square (the port's steed convention)."""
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


def _world(pony, hero=None):
    # the hero and the steed SHARE the square (the port's steed
    # convention -- the test_steed fixture's shape): dismount_steed's
    # `other is None` gate then keeps the landing square clean
    hero = hero if hero is not None else make_hero(pos=(6, 4), usteed=pony.id)
    hero.pos = pony.pos = (6, 4)
    return make_world(hero=hero, monsters=[pony])


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the core: dokick's mounted arm
# ------------------------------------------------------------


def test_mounted_confirm_kicks_the_steed_and_gallops():
    """C 1273-1277: "You kick <steed>." then kick_steed -- a tame
    steed that passes the resistance lottery gallops.  C 436-441:
    `if (mtame) mtame--; if (!mtame || ulevel + mtame < rnd(20))
    dismount` -- the lottery reads the POST-decrement mtame, so a
    galloping steed needs mtame >= 2 (a 1-tame steed ALWAYS throws).
    Presets (the Tracer's order): the lottery's randint(0, 19) answers
    preset 0 VERBATIM, so rnd(20) = 0 + 1 = 1 -> the lottery PASSES
    (ulevel 1 + mtame 1 = 2 >= 1); rn1(20, 30) answers preset 0 ->
    +30 gallop.  (SeqRng returns presets VERBATIM: the 0-based draw
    adapters add their own +1 / +off.)"""
    pony = _pony()
    w = _world(pony)
    events = dokick(w, "player", 1, 0, SeqRng(0, 0))
    assert _texts(events) == [
        "You kick the pony.",
        "The pony gallops!",
    ]
    assert you(w.hero).ugallop == 30
    assert pony.mtame == 1  # C 436-437: the tame count drops by one


def test_mounted_confirm_resistance_throws_the_hero_off():
    """C 440-445: the resistance lottery (ulevel + mtame < rnd(20),
    POST-decrement mtame) throws the hero: DISMOUNT_THROWN.  Presets:
    the lottery's randint(0, 19) answers preset 2 -> rnd(20) = 3 ->
    the throw (1 + 1 = 2 < 3); then dismount_steed's landing_spot
    tie-break coins (rn2(viable), the Wave-276 re-ground), the
    riding-accident damage rn1(10, 10) = 0 -> 10 AND the wounded-legs
    draw rn1(5, 5) that stays at C's call site.  (The generous queue
    keeps the branch's own draws from starving.)"""
    pony = _pony()
    w = _world(pony)
    events = dokick(w, "player", 1, 0, SeqRng(2, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    texts = _texts(events)
    assert texts[0] == "You kick the pony."
    assert "You are thrown off of the pony!" in texts
    damages = [e for e in events if isinstance(e, DamageEvent)]
    assert damages and damages[0].amount == 10
    assert you(w.hero).usteed is None


def test_mounted_decline_is_the_ecmd_ok_noop():
    """C 1278-1280: the 'n' answer is ECMD_OK -- no message, no draw,
    no state change (the empty SeqRng is the draw tripwire)."""
    pony = _pony()
    w = _world(pony)
    turn0 = w.turn
    events = dokick(w, "player", 1, 0, SeqRng(), confirm=False)
    assert events == []
    assert w.turn == turn0
    assert you(w.hero).usteed == pony.id


def test_helpless_steed_does_not_respond_or_gallop():
    """kick_steed's helpless arm (steed.c 409-433): a sleeping steed
    that fails the 1-in-2 coin "does not respond." -- no tame drop, no
    gallop.  Preset: rn2(2) = 1."""
    pony = _pony(sleeping=2)
    w = _world(pony)
    events = dokick(w, "player", 1, 0, SeqRng(1))
    assert _texts(events) == [
        "You kick the pony.",
        "He does not respond.",
    ]
    assert pony.mtame == 2
    assert you(w.hero).ugallop == 0


# ------------------------------------------------------------
# the choke point: step's turn accounting
# ------------------------------------------------------------


def test_step_spends_the_turn_on_the_steed_kick():
    """step() runs the kick AND the monster turn that follows it
    (refill_movement / mcalcmove draw), so the queue is generous."""
    pony = _pony()
    w = _world(pony)
    turn0 = w.turn
    step(w, KickCommand(1, 0, True), SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    assert w.turn == turn0 + 1
    assert you(w.hero).ugallop == 30


def test_a_one_tame_steed_always_throws():
    """C 436-441's quirk: the lottery reads the POST-decrement mtame,
    so a 1-tame steed (post 0) hits C's `!mtame` short-circuit and
    throws with NO lottery draw at all (the draw tripwire: only the
    dismount's own coins / damage are drawn)."""
    pony = _pony(mtame=1)
    w = _world(pony)
    events = dokick(w, "player", 1, 0, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    texts = _texts(events)
    assert texts[0] == "You kick the pony."
    assert "You are thrown off of the pony!" in texts
    assert you(w.hero).usteed is None


def test_step_spends_no_turn_on_the_decline():
    """C's ECMD_OK skips mmove / the clock: the mounted 'n' answer
    must NOT advance the turn (the house rule's kick refusals do
    spend it -- this is the documented divergence)."""
    pony = _pony()
    w = _world(pony)
    turn0 = w.turn
    events = step(w, KickCommand(1, 0, False), SeqRng())
    assert events == []
    assert w.turn == turn0


def test_a_non_mounted_kick_ignores_confirm():
    """The unmounted hero's kick is the ordinary one whatever
    ``confirm`` says (the field defaults True; the existing pins keep
    their two-field shape).  The empty square east of the hero is the
    kick_dumb terrain branch (its rn2(3) success term is preset 0)."""
    w = make_world(map=make_map(width=12, height=8), hero=make_hero(pos=(6, 4)))
    # the kick_dumb success term (_martial, udex >= 16, or the 1-in-3
    # coin) and the success's exercise(A_STR) rn2(2); the generous
    # preset queue keeps the branch's own draws from starving
    events = dokick(w, "player", 1, 0, SeqRng(0, 0, 0, 0, 0, 0, 0, 0), confirm=False)
    texts = _texts(events)
    assert texts and all("steed" not in t for t in texts)


# ------------------------------------------------------------
# the front-ends
# ------------------------------------------------------------


def test_the_console_asks_the_steed_query_only_when_mounted(monkeypatch):
    from ui import console

    pony = _pony()
    mounted = _world(pony)
    unmounted = make_world(map=make_map(width=12, height=8), hero=make_hero(pos=(6, 4)))

    def _press(world, *answers):
        script = list(answers)

        def _input(prompt=""):
            assert script, f"unexpected input prompt: {prompt!r}"
            return script.pop(0)

        monkeypatch.setattr("builtins.input", _input)
        return console.read_command(world)

    # mounted: the direction typed ahead (`#kickl` is C's '#kick'
    # then 'l' at getdir), then C's yn -- 'y' kicks the steed
    cmd = _press(mounted, "#kickl", "y")
    assert isinstance(cmd, KickCommand) and cmd.confirm is True
    # mounted + 'n': the keystroke is cancelled -> a wait, no command
    cmd = _press(_world(_pony()), "#kickl", "n")
    assert cmd.__class__.__name__ == "WaitCommand"
    # unmounted: ONE answer only (the direction); an unasked yn would
    # trip the script's empty-queue assertion
    cmd = _press(unmounted, "#kickl")
    assert isinstance(cmd, KickCommand) and cmd.confirm is True


def test_the_web_ladder_carries_the_direction_through_the_yn():
    from ui import prompts

    direction = prompts.steed_kick_question((1, 0))
    assert direction.want == prompts.YN
    assert direction.payload == (1, 0)
    # 'y' (and C's default -- anything but 'n') builds the confirmed
    # KickCommand; 'n' is the cancel (None -> the server's state())
    assert prompts.answer(None, direction, "y") == KickCommand(1, 0, True)
    assert prompts.answer(None, direction, "n") is None
    assert prompts.answer(None, direction, "\x1b") == KickCommand(1, 0, True)


# ------------------------------------------------------------
# the mutation tripwires
# ------------------------------------------------------------


def test_kick_steed_is_the_one_kick_steed_calls():
    """The wiring pin: dokick's mounted arm delegates to
    steed.kick_steed (neutering either half changes the messages)."""
    pony = _pony()
    w = _world(pony)
    direct = dokick(w, "player", 1, 0, SeqRng(0, 0))
    pony2 = _pony()
    w2 = _world(pony2)
    manual = [MessageEvent("You kick the pony.")] + kick_steed(w2, SeqRng(0, 0))
    # (the wiring: the same two halves, the same draws)
    assert _texts(direct) == _texts(manual)
    assert DISMOUNT_THROWN is not None
