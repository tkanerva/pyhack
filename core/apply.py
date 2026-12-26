"""The apply family: the `a` command's tool dispatcher (src/apply.c).

PLAN-APPLY.md's phase 0 (the serial substrate gate): the dispatcher
SKELETON only -- `doapply()`'s head and class ladder, every
not-yet-landed class routed to a one-line named SKIP, plus the
pick-axe classification (`is_pick_axe`) the dig phases build on.
The arms land in the plan's later phases: phase A/B `core/dig.py`
(the pick-axe / dig.c), phase D (tin opener + lighting), phase E
(the rest of `doapply`).

Ground truth: C's `doapply` (apply.c 4214-4426, the symbol index's
213-line span).  The head, in C's order: the `nohands` refusal
(4220-4223), the `check_capacity((char *) 0)` refusal (4224-4225),
the getobj prompt (4227-4229), the `retouch_object` turn (4231-4233),
then the class ladder: WAND_CLASS -> do_break_wand (4235-4236),
SPBOOK_CLASS -> flip_through_book (4238-4239), COIN_CLASS ->
flip_coin (4241-4242), and the `switch (obj->otyp)` from 4244.
C has NO stung / helpless arms in the head (the plan draft's
"nolimbs / stung / helpless arms it carries" is wrong -- the verified
read shows only `nohands` + capacity; the nohands line is C's own,
4221).  C's `retouch_object` turn (4231-4233) is a named skip below.

The port's shape: `doapply` is a PRODUCER (`List[Event]` out, no
I/O, no rng draws -- every phase-0 path is draw-free, and an empty
SeqRng is the tripwire).  The front-end's getobj answer rides in as
the `item_id` (the `ApplyCommand` shape); `dx` / `dy` are the target
square C's getdir would ask for (phase B's pick-axe route; the
lock-tool route keeps its own `core.lock.pick_lock` call in `step`).
`doapply` returns the ECMD verdict as a bool: True = the command
spent a turn (C's `ECMD_TIME` / the `doapply` arms' `res`), False =
C's `ECMD_OK` / `ECMD_FAIL` (no turn).  `step` spends the turn on
every verdict but the `ECMD_OK` early-outs (the `KickCommand.confirm`
precedent), so the bool is the only channel the skeleton needs.

The lock-tool branch (apply.c 4286-4290: LOCK_PICK / CREDIT_CARD /
SKELETON_KEY) is LIVE since the pick-lock wave (PLAN-KICK phase B,
`core.lock.pick_lock`): `step` still calls `pick_lock` directly for
it, and `doapply` keeps the same route for any other caller -- the
pick-lock's own `confirm` semantics ride through unchanged.

The `is_pick_axe` helper (PLAN-APPLY §2: "the pick-axe / mattock /
_axe classification") is C's `is_pick(obj) || is_axe(obj)` (apply.c
4413, the default arm's `use_pick_axe` route) over the two live
predicates (`core.weapon.is_pick` / `is_axe`, the P_PICK_AXE /
P_AXE subtyp reads).  `core.dogmove`'s "keep this digging tool" arm
(dogmove.c 86) is its first caller -- the two otyp literals there
become the helper's verdict.

Ledger (the phase-0 skeleton's rows; phases D/E land the machinery
behind the new tokens, phase F closes the standing rows):

  SKIP: apply.c 4214-4426 — needs apply-branches — the rest of doapply() beyond the head + lock-tool route (the wand / book / coin / blindfold / container / grease / axe / tinning / leash / saddle / whistle / tin / horn arms, phases D/E)
  SKIP: apply.c 4231-4233 — needs apply-branches — the retouch_object turn (evading your grasp costs a turn)
  SKIP: apply.c 4235-4236 — needs apply-branches — do_break_wand (the WAND_CLASS arm)
  SKIP: apply.c 4238-4239 — needs apply-branches — flip_through_book (the SPBOOK_CLASS arm)
  SKIP: apply.c 4241-4242 — needs apply-branches — flip_coin (the COIN_CLASS arm)
  SKIP: apply.c 4244-4258 — needs apply-branches — the BLINDFOLD / LENSES blindfold arms (Blindf_on / Blindf_off)
  SKIP: apply.c 4259-4261 — needs apply-branches — use_cream_pie
  SKIP: apply.c 4263-4265 — needs apply-branches — use_royal_jelly
  SKIP: apply.c 4266-4268 — needs apply-branches — use_whip (BULLWHIP)
  SKIP: apply.c 4269-4271 — needs apply-branches — use_grapple (GRAPPLING_HOOK)
  SKIP: apply.c 4272-4279 — needs containers — use_container (LARGE_BOX / CHEST / ICE_BOX / SACK / BAG_OF_HOLDING / OILSKIN_SACK)
  SKIP: apply.c 4280-4282 — needs containers — bagotricks (BAG_OF_TRICKS)
  SKIP: apply.c 4283-4285 — needs grease-state — use_grease (CAN_OF_GREASE)
  SKIP: apply.c 4291-4294 — needs dig — use_pick_axe (PICK_AXE / DWARVISH_MATTOCK)
  SKIP: apply.c 4295-4297 — needs tin-variety — use_tinning_kit (TINNING_KIT)
  SKIP: apply.c 4301-4303 — needs tool-state — use_saddle (SADDLE)
  SKIP: apply.c 4304-4309 — needs instruments — use_magic_whistle / use_whistle (MAGIC_WHISTLE / TIN_WHISTLE)
  SKIP: apply.c 4310-4327 — needs instruments — the EUCALYPTUS_LEAF whistle arm (use_magic_whistle / use_whistle)
  SKIP: apply.c 4314-4323 — needs bless-removal — the blessed-leaf glow + unbless on the rn2(49) roll
  SKIP: apply.c 4328-4330 — needs detect — use_stethoscope (STETHOSCOPE)
  SKIP: apply.c 4331-4333 — needs display — use_mirror (MIRROR)
  SKIP: apply.c 4334-4337 — needs bell — use_bell (BELL / BELL_OF_OPENING)
  SKIP: apply.c 4338-4340 — needs sanctum-endgame — use_candelabrum (CANDELABRUM_OF_INVOCATION)
  SKIP: apply.c 4341-4344 — needs light — use_candle (WAX_CANDLE / TALLOW_CANDLE)
  SKIP: apply.c 4345-4349 — needs light — use_lamp (OIL_LAMP / MAGIC_LAMP / BRASS_LANTERN)
  SKIP: apply.c 4350-4352 — needs light — light_cocktail (POT_OIL)
  SKIP: apply.c 4353-4355 — needs camera — use_camera (EXPENSIVE_CAMERA)
  SKIP: apply.c 4356-4358 — needs towel-state — use_towel (TOWEL)
  SKIP: apply.c 4359-4361 — needs detect — use_crystal_ball (CRYSTAL_BALL)
  SKIP: apply.c 4362-4364 — needs engrave — dowrite (MAGIC_MARKER)
  SKIP: apply.c 4365-4367 — needs tin-can-opener — use_tin_opener (TIN_OPENER)
  SKIP: apply.c 4368-4370 — needs display — use_figurine (FIGURINE)
  SKIP: apply.c 4371-4373 — needs prop-system — use_unicorn_horn (UNICORN_HORN, the cure table)
  SKIP: apply.c 4374-4385 — needs instruments — do_play_instrument (flutes / horns / harps / bugle / drums)
  SKIP: apply.c 4386-4388 — needs horn-of-plenty — hornoplenty (HORN_OF_PLENTY)
  SKIP: apply.c 4389-4394 — needs bear-traps — use_trap (LAND_MINE / BEARTRAP)
  SKIP: apply.c 4395-4400 — needs stones — use_stone (FLINT / LUCKSTONE / LOADSTONE / TOUCHSTONE)
  SKIP: apply.c 4401-4416 — needs apply-branches — the default arm's pole / pick / axe routes (is_pole / is_pick / is_axe; the pick / axe halves land with phase B's use_pick_axe)

Named skips that are NOT ledger rows (documented, not counted):

  - the artifact tail (4420-4424: `arti_speak` on an oartifact) --
    no artifact system; the row rides the `artifacts` token when a
    phase touches the tail.
  - the Hallucination banana line (4401-4405) -- the default arm is
    the one row above; the banana arm lands with it (phase E).

"""

from __future__ import annotations

from .events import MessageEvent
from .invent import EXT_ENCUMBER, near_capacity
from .lock import LOCK_TOOL_OTYPS, pick_lock
from .mondata import nohands
from .types import World
from .weapon import is_axe, is_pick

__all__ = ["doapply", "is_pick_axe"]


def is_pick_axe(item) -> bool:
    """C: `is_pick(obj) || is_axe(obj)` (apply.c 4413) -- the dig /
    chop classification `use_pick_axe` answers to.

    The two live predicates (`core.weapon.is_pick` / `is_axe`) read
    the object's OBJECTS row's skill subtyp (P_PICK_AXE / P_AXE) with
    the oclass gate (WEAPON / TOOL) -- so a pick-axe, a dwarvish
    mattock, an axe, and any other pick / axe-skill tool answers
    True, and a non-pick non-axe tool (a lock-pick, a lamp, a dagger)
    answers False.  The first caller is `core.dogmove`'s "keep this
    digging tool" arm (dogmove.c 86); `doapply`'s default arm reads
    the same verdict once phase B lands `use_pick_axe`."""
    return bool(is_pick(item) or is_axe(item))


def doapply(
    world: World,
    hero_id: str,
    item_id: str,
    dx: int = 0,
    dy: int = 0,
    rng=None,
    confirm: bool = True,
) -> tuple:
    """C: apply.c#doapply (4214-4426), the phase-0 skeleton.

    Returns `(events, spent_turn)` -- `spent_turn` is the ECMD verdict
    as a bool: True = C's `ECMD_TIME` (the command costs a turn),
    False = C's `ECMD_OK` / `ECMD_FAIL` (no turn; the `step` arm
    spends nothing on it, the `KickCommand.confirm` precedent).

    The head, in C's order (the verified read, not the plan draft's):
    the `nohands` refusal (4220-4223), then the `check_capacity`
    refusal (4224-4225, silent in C -- `check_capacity((char *) 0)`
    returns TRUE and doapply returns ECMD_OK with no message).  The
    getobj / retouch_object half is the front-end's (the `item_id`
    rides in); the class ladder then routes: the lock-tool branch
    (4286-4290) is LIVE through `core.lock.pick_lock`, every other
    class answers C's default refusal (4417-4418: "Sorry, I don't
    know how to use that.") as an `ECMD_FAIL` -- no turn, no draw.

    `rng` is accepted for signature stability (phase B's pick-axe
    route draws through it); the skeleton itself draws nothing --
    every refusal path is draw-free, and the empty-SeqRng pins trip
    on any accidental draw.
    """
    hero = world.actors[hero_id]
    item = world.items.get(item_id)
    if item is None or item.carrier != hero_id:
        # C: getobj only ever answers with a carried object; the
        # front-end never sends one that is not, so this is the
        # defensive no-op (the lock.py precedent).
        return [], False
    if hero.mdata is not None and nohands(hero.mdata):
        # C 4220-4223: You("aren't able to use or apply tools in your
        # current form.") -- ECMD_OK, no turn.
        return [
            MessageEvent("You aren't able to use or apply tools in your current form.")
        ], False
    if near_capacity(hero) >= EXT_ENCUMBER:
        # C 4224-4225: check_capacity((char *) 0) -- TRUE means
        # over-encumbered; doapply returns ECMD_OK, SILENTLY.
        return [], False
    if int(item.otyp) in LOCK_TOOL_OTYPS:
        # C 4286-4290: the lock-tool branch -- LIVE (core.lock).
        events = pick_lock(world, hero_id, item_id, dx, dy, rng, confirm)
        # pick_lock's ECMD_TIME / ECMD_OK split rides its own
        # occupation shape; the skeleton answers a turn spent
        # (the ApplyCommand house rule: a turn is spent on the
        # refusals too).
        return events, True
    # Every not-yet-landed class: the named SKIP rows in the module
    # docstring carry the spans.  C's default arm (4417-4418) is the
    # only line the skeleton answers with -- ECMD_FAIL, no turn.
    return [MessageEvent("Sorry, I don't know how to use that.")], False
