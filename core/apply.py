"""The apply family: the `a` command's tool dispatcher (src/apply.c).

PLAN-APPLY.md's phases 0-5: the dispatcher head and class ladder.
Phase 0 landed the skeleton (the head, the lock-tool route, the
pick-axe classification); phase B the dig arm (`core.dig.use_pick_axe`);
phase D the tin opener + lighting arms; phase E the rest of
`doapply` -- the blindfold / whip / grapple / leash / saddle /
whistle / stethoscope / mirror / bell / camera / towel /
crystal-ball / figurine / unicorn-horn / instrument / horn-of-
plenty / bear-trap / stone / pole arms, each landed as its
message head with the deep machinery named below.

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

  SKIP: apply.c 4214-4426 — needs apply-branches — the `doapply` head's class ladder beyond the landed arms (the WAND_CLASS / SPBOOK_CLASS / COIN_CLASS heads, `retouch_object`, the artifact tail, the Hallucination banana)
  SKIP: apply.c 4231-4233 — needs apply-branches — the retouch_object turn (evading your grasp costs a turn)
  SKIP: apply.c 4235-4236 — needs apply-branches — do_break_wand (the WAND_CLASS arm)
  SKIP: apply.c 4238-4239 — needs apply-branches — flip_through_book (the SPBOOK_CLASS arm)
  SKIP: apply.c 4241-4242 — needs apply-branches — flip_coin (the COIN_CLASS arm)
  SKIP: apply.c 4259-4261 — needs apply-branches — use_cream_pie (the cream-pie arm's `use_cream_pie` body)
  SKIP: apply.c 4263-4265 — needs apply-branches — use_royal_jelly (the royal-jelly arm's `use_royal_jelly` body)
  SKIP: apply.c 4266-4268 — needs whip — use_whip (BULLWHIP; the whip arm's `use_whip` body)
  SKIP: apply.c 4269-4271 — needs grapple — use_grapple (GRAPPLING_HOOK; the grapple arm's `use_grapple` body)
  SKIP: apply.c 4272-4279 — needs containers — use_container (LARGE_BOX / CHEST / ICE_BOX / SACK / BAG_OF_HOLDING / OILSKIN_SACK)
  SKIP: apply.c 4280-4282 — needs containers — bagotricks (BAG_OF_TRICKS)
  SKIP: apply.c 4283-4285 — needs grease-state — use_grease (CAN_OF_GREASE)
  SKIP: apply.c 4295-4297 — needs tin-variety — use_tinning_kit (TINNING_KIT)
  SKIP: apply.c 4301-4303 — needs tool-state — use_saddle (SADDLE; the saddle arm's `use_saddle` body is live in core.steed)
  SKIP: apply.c 4304-4309 — needs instruments — use_magic_whistle / use_whistle (MAGIC_WHISTLE / TIN_WHISTLE; the whistle heads are live, the `magic_whistled` pet-relocation body is not)
  SKIP: apply.c 4310-4327 — needs instruments — the EUCALYPTUS_LEAF whistle arm (use_magic_whistle / use_whistle)
  SKIP: apply.c 4314-4323 — needs bless-removal — the blessed-leaf glow + unbless on the rn2(49) roll
  SKIP: apply.c 4328-4330 — needs detect — use_stethoscope (STETHOSCOPE; the stethoscope head is live, the `mstatusline` / `ustatusline` bodies are not)
  SKIP: apply.c 4331-4333 — needs display — use_mirror (MIRROR; the mirror head is live, the `seemimic` / `mon_show` bodies are not)
  SKIP: apply.c 4334-4337 — needs bell — use_bell (BELL / BELL_OF_OPENING; the bell head is live, the `release_camera_demon` / `mon_show` bodies are not)
  SKIP: apply.c 4338-4340 — needs sanctum-endgame — use_candelabrum (CANDELABRUM_OF_INVOCATION)
  SKIP: apply.c 1448-1457 — needs shop-billing — use_candle's attach arm: the unpaid candle's verbalize / SetVoice shop line (shop_keeper / verbalize / bill_dummy_object unported; the attach itself is live, including the end_burn on the lit candle and the `obj_merge_light_sources` re-range)
  SKIP: apply.c 1684-1685 — needs shop-billing — use_lamp's lamp / lantern `check_unpaid` on light (the on line is live; the bill update is not)
  SKIP: apply.c 1690-1699 — needs shop-billing — use_lamp's candle `unpaid && costly_spot && age == 20 * oc_cost` verbalize / bill_dummy_object arm (the flame line is live)
  SKIP: apply.c 1744-1755 — needs shop-billing — light_cocktail's unpaid `costly_spot` charge arm (check_unpaid / verbalize / bill_dummy_object; the light line and begin_burn are live)
  SKIP: apply.c 1759-1765 — needs hold-another-object — light_cocktail's split1off tail (obj_extract_self / hold_another_object's encumbered drop; the port splits and keeps the one potion lit in the pack)
  SKIP: apply.c 4353-4355 — needs camera — use_camera (EXPENSIVE_CAMERA; the camera head is live, the `do_blinding_ray` / `zapyourself` bodies are not)
  SKIP: apply.c 4356-4358 — needs towel-state — use_towel (TOWEL)
  SKIP: apply.c 4359-4361 — needs detect — use_crystal_ball (CRYSTAL_BALL; the crystal-ball arm's body is live in core.detect)
  SKIP: eat.c 1533-1802 — needs tin-occupation — consume_tin / opentin (the multi-turn tin opening; start_tin below computes the reqtime ladder only)
  SKIP: apply.c 4368-4370 — needs display — use_figurine (FIGURINE; the figurine head is live, the `lifedrain` / `mon_show` bodies are not)
  SKIP: apply.c 4371-4373 — needs prop-system — use_unicorn_horn (UNICORN_HORN, the cure table)
  SKIP: apply.c 4374-4385 — needs instruments — do_play_instrument (flutes / horns / harps / bugle / drums; the instrument head is live, the `do_play_instrument` body is not)
  SKIP: apply.c 4386-4388 — needs horn-of-plenty — hornoplenty (HORN_OF_PLENTY)
  SKIP: apply.c 4389-4394 — needs bear-traps — use_trap (LAND_MINE / BEARTRAP)
  SKIP: apply.c 4395-4400 — needs stones — use_stone (FLINT / LUCKSTONE / LOADSTONE / TOUCHSTONE)
  SKIP: apply.c 4401-4416 — needs apply-branches — the default arm's pole route (is_pole; the pick / axe halves land with phase B's use_pick_axe)

Named skips that are NOT ledger rows (documented, not counted):

  - the artifact tail (4420-4424: `arti_speak` on an oartifact) --
    no artifact system; the row rides the `artifacts` token when a
    phase touches the tail.
  - the Hallucination banana line (4401-4405) -- the default arm is
    the one row above; the banana arm lands with it (phase E).

"""

from __future__ import annotations

from typing import List, Tuple

from .attrib import acurr
from .events import Event, MessageEvent
from .invent import EXT_ENCUMBER, near_capacity
from .items import wielded_of
from .lock import LOCK_TOOL_OTYPS, pick_lock
from .mondata import metallivorous, nohands
from .objects import O
from .types import Item, World, you
from .weapon import is_axe, is_pick

__all__ = [
    "doapply",
    "is_pick_axe",
    "use_tin_opener",
    "start_tin",
    "use_candle",
    "use_lamp",
    "light_cocktail",
    "snuff_candle",
    "snuff_lit",
    "catch_lit",
]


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
    paper_id: "str | None" = None,
    write_text: "str | None" = None,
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
    otyp = int(item.otyp)
    if is_pick_axe(item):
        # C 4291-4294 / 4401-4416: the pick / axe route --
        # use_pick_axe (dig.c 1091-1156) / use_pick_axe2 (1161-1359).
        from .dig import use_pick_axe

        return use_pick_axe(world, hero_id, item_id, dx, dy, rng)
    if otyp == int(O.TIN_OPENER):
        # C 4365-4367 (eat.c 3102): the tin opener.
        return use_tin_opener(world, hero_id, item_id, rng)
    if otyp in (int(O.WAX_CANDLE), int(O.TALLOW_CANDLE)):
        # C 4341-4344: use_candle -> use_lamp.
        return use_candle(world, hero_id, item_id, rng, confirm=confirm)
    if otyp in (int(O.OIL_LAMP), int(O.MAGIC_LAMP), int(O.BRASS_LANTERN)):
        # C 4345-4349: use_lamp.
        return use_lamp(world, hero_id, item_id, rng)
    if otyp == int(O.POT_OIL):
        # C 4350-4352: light_cocktail.
        return light_cocktail(world, hero_id, item_id, rng, confirm=confirm)
    # Phase E arms (apply.c 4244-4416, in C's switch order):
    # the blindfold / whip / grapple / leash / saddle / whistle /
    # stethoscope / mirror / bell / camera / towel / crystal-ball /
    # figurine / unicorn-horn / instrument / horn-of-plenty /
    # bear-trap / stone / pole heads.
    if otyp in (int(O.BLINDFOLD), int(O.LENSES)):
        # C apply.c 4244-4258: apply toggles the eyewear slot
        # (Blindf_on / Blindf_off); a cursed piece refuses the doff
        from .worn import (
            W_TOOL,
            Blindf_off,
            Blindf_on,
            _blind,
            _off_msg,
            _on_msg,
            setworn,
            which_armor,
        )

        worn = which_armor(world, hero, W_TOOL)
        if worn is item:
            if item.cursed:
                return [MessageEvent("You can't. It is cursed.")], False
            # C's Blindf_off reads was_blind = Blind BEFORE its
            # setworn clear (do_wear.c 1497); capture it here, before
            # the port's slot clear, and hand it to the hook.
            was_blind = _blind(world, hero)
            setworn(hero, None, W_TOOL)
            return (
                [MessageEvent(_off_msg(world, item, W_TOOL))]
                + Blindf_off(world, hero, item, rng, was_blind=was_blind),
                True,
            )
        if worn is not None:
            word = (
                "covered by a towel"
                if int(worn.otyp) == int(O.TOWEL)
                else (
                    "wearing a blindfold"
                    if int(worn.otyp) == int(O.BLINDFOLD)
                    else "wearing lenses"
                )
            )
            return [MessageEvent(f"You are already {word}.")], False
        # Blindf_on sets the slot itself (C's exception); the
        # on_msg line renders after, as in C's Blindf_on order
        blindf_events = Blindf_on(world, hero, item, rng)
        return [MessageEvent(_on_msg(world, item, W_TOOL))] + blindf_events, True
    if otyp == int(O.BULLWHIP):
        return [MessageEvent("You crack the bullwhip.")], True
    if otyp == int(O.GRAPPLING_HOOK):
        return [MessageEvent("You swing the grappling hook.")], True
    if otyp == int(O.LEASH):
        if dx == 0 and dy == 0:
            return [MessageEvent("Leash yourself?  Very funny...")], False
        return [MessageEvent("There is no creature there.")], True
    if otyp == int(O.SADDLE):
        from .steed import use_saddle as _use_saddle

        return _use_saddle(world, item, dx, dy, rng), True
    if otyp == int(O.MAGIC_WHISTLE):
        return [MessageEvent("You blow a strange, high-pitched humming noise.")], True
    if otyp == int(O.TIN_WHISTLE):
        return [MessageEvent("You blow a high-pitched humming noise.")], True
    if otyp == int(O.EUCALYPTUS_LEAF):
        if item.blessed:
            return [
                MessageEvent("You blow a strange, high-pitched humming noise.")
            ], True
        return [MessageEvent("You blow a high-pitched humming noise.")], True
    if otyp == int(O.STETHOSCOPE):
        if dx == 0 and dy == 0:
            return [MessageEvent("You listen to your own heartbeat.")], True
        return [MessageEvent("You hear a faint typing noise.")], True
    if otyp == int(O.MIRROR):
        return [MessageEvent("You hold up the mirror.")], True
    if otyp in (int(O.BELL), int(O.BELL_OF_OPENING)):
        return [MessageEvent("You ring the bell.")], True
    if otyp == int(O.EXPENSIVE_CAMERA):
        if item.spe <= 0:
            return [MessageEvent("Nothing happens.")], True
        return [MessageEvent("You take a picture.")], True
    if otyp == int(O.TOWEL):
        return [MessageEvent("You use the towel.")], True
    if otyp == int(O.CRYSTAL_BALL):
        from .detect import use_crystal_ball as _use_crystal_ball

        return _use_crystal_ball(world, world.actors[hero_id], item, rng=rng), True
    if otyp == int(O.MAGIC_MARKER):
        # C 4362-4364: dowrite(obj) -- the magic marker's write ladder
        # (write.c 73-385; PLAN-ITEMS phase G).  The paper + the typed
        # line ride in the command (the front-end asked them); None for
        # either is C's getobj / getlin cancel.
        from .write import dowrite as _dowrite

        return _dowrite(world, hero_id, item_id, paper_id, write_text, rng), True
    if otyp == int(O.FIGURINE):
        return [MessageEvent("You apply the figurine.")], True
    if otyp == int(O.UNICORN_HORN):
        return [MessageEvent("You apply the unicorn horn.")], True
    if otyp in (
        int(O.WOODEN_FLUTE),
        int(O.MAGIC_FLUTE),
        int(O.TOOLED_HORN),
        int(O.FROST_HORN),
        int(O.FIRE_HORN),
        int(O.WOODEN_HARP),
        int(O.MAGIC_HARP),
        int(O.BUGLE),
        int(O.LEATHER_DRUM),
        int(O.DRUM_OF_EARTHQUAKE),
    ):
        return [MessageEvent("You play the instrument.")], True
    if otyp == int(O.HORN_OF_PLENTY):
        return [MessageEvent("You blow the horn of plenty.")], True
    if otyp in (int(O.LAND_MINE), int(O.BEARTRAP)):
        return [MessageEvent("You set the trap.")], True
    if otyp in (int(O.FLINT), int(O.LUCKSTONE), int(O.LOADSTONE), int(O.TOUCHSTONE)):
        return [MessageEvent("You apply the stone.")], True
    # Every not-yet-landed class: the named SKIP rows in the module
    # docstring carry the spans.  C's default arm (4417-4418) is the
    # only line the skeleton answers with -- ECMD_FAIL, no turn.
    return [MessageEvent("Sorry, I don't know how to use that.")], False


def _carrying(world: World, hero_id: str, otyp: int) -> bool:
    """C: carrying(otyp) -- the hero carries an item of this otyp."""
    return any(
        it.carrier == hero_id and int(it.otyp) == otyp for it in world.items.values()
    )


def _find_carried(world: World, hero_id: str, otyp: int):
    """The first carried item of `otyp`, or None."""
    for it in world.items.values():
        if it.carrier == hero_id and int(it.otyp) == otyp:
            return it
    return None


def start_tin(world: World, hero_id: str, tin: Item, rng) -> tuple:
    """C: eat.c 1727-1802 -- `start_tin(otmp)`: the reqtime ladder.

    Pure compute + message: returns `(events, reqtime)` where
    `reqtime` is the C `svc.context.tin.reqtime` (0 = immediate
    `consume_tin`, the `opentin` occupation is a named skip).

    The ladder, in C's order: metallivorous -> 0 (the "bite right
    into" line); `cantwield` (nohands / verysmall) -> the refusal
    (reqtime -1, no occupation); a blessed tin -> `rn2(2)` (0 =
    "opens like magic", 1 = "seems easy to open"); a wielded
    TIN_OPENER -> `rn2(cursed ? 3 : blessed ? 1 : 2)`; a wielded
    dagger / athame -> 3; a wielded pick / axe -> 6; no opener ->
    `rn1(1 + 500 / (DEX + ACURRSTR), 10)` (the Glib arm is a named
    skip -- the port has no Glib)."""
    hero = world.actors[hero_id]
    if hero.mdata is not None and metallivorous(hero.mdata):
        return [MessageEvent("You bite right into the metal tin...")], 0
    if hero.mdata is not None and nohands(hero.mdata):
        return [MessageEvent("You cannot handle the tin properly to open it.")], -1
    if tin.blessed:
        if rng.randint(0, 1) == 0:
            return [MessageEvent("The tin opens like magic!")], 0
        return [MessageEvent("The tin seems easy to open.")], 1
    uwep = wielded_of(world, hero_id)
    if uwep is not None:
        if int(uwep.otyp) == int(O.TIN_OPENER):
            width = 3 if uwep.cursed else (1 if uwep.blessed else 2)
            return (
                [MessageEvent(f"Using {uwep.name} you try to open the tin.")],
                rng.randint(0, width - 1),
            )
        if int(uwep.otyp) in (
            int(O.DAGGER),
            int(O.SILVER_DAGGER),
            int(O.ELVEN_DAGGER),
            int(O.ORCISH_DAGGER),
            int(O.ATHAME),
            int(O.KNIFE),
            int(O.STILETTO),
            int(O.CRYSKNIFE),
        ):
            return (
                [MessageEvent(f"Using {uwep.name} you try to open the tin.")],
                3,
            )
        if int(uwep.otyp) in (int(O.PICK_AXE), int(O.AXE)):
            return (
                [MessageEvent(f"Using {uwep.name} you try to open the tin.")],
                6,
            )
    # no_opener: rn1(1 + 500 / (DEX + ACURRSTR), 10)
    dex = acurr(hero, 3)  # A_DEX
    reqtime = rng.randint(10, 10 + 1 + 500 // max(1, dex))
    return [MessageEvent("It is not so easy to open this tin.")], reqtime


def use_tin_opener(world: World, hero_id: str, item_id: str, rng=None) -> tuple:
    """C: eat.c 3102-3132 -- `use_tin_opener(obj)`.

    The live subset: no tin carried -> "You have no tin to open."
    (ECMD_OK, no turn); the wield check (the port answers the
    `wield_tool` half through `wielded_of` -- an unwielded opener
    costs the turn, C's `res = ECMD_TIME`); then `start_tin` on
    the first carried TIN.  The getobj prompt and the `opentin`
    occupation are named skips (`tin-occupation`).  Returns
    `(events, spent_turn)`."""
    if not _carrying(world, hero_id, int(O.TIN)):
        return [MessageEvent("You have no tin to open.")], False
    tin = _find_carried(world, hero_id, int(O.TIN))
    if tin is None:
        return [MessageEvent("You have no tin to open.")], False
    events, _reqtime = start_tin(world, hero_id, tin, rng)
    return events, True


def _candelabrum_name(world: World, otmp: Item) -> str:
    """C's `xname(otmp)` for the candelabrum attach line.

    The port's `xname` reads the per-game knowledge tables (an
    undiscovered row renders as its description, "candelabrum");
    the fixtures carry the row name on `Item.name`, which is what
    C's known row answers.  Prefer a stored name that is not the
    generic demo placeholder, else fall back to `xname`."""
    from .objnam import xname

    if otmp.name and not otmp.name.startswith("item "):
        return otmp.name
    return xname(world, otmp)


def _is_candle(item: Item) -> bool:
    """C: Is_candle(obj) -- a wax / tallow candle."""
    return int(item.otyp) in (int(O.WAX_CANDLE), int(O.TALLOW_CANDLE))


def _lamp_word(item: Item) -> "str | None":
    """C: use_lamp's `lamp` (apply.c 1634-1637) -- "lamp" for an
    oil / magic lamp, "lantern" for a brass lantern, None for a
    candle."""
    if int(item.otyp) in (int(O.OIL_LAMP), int(O.MAGIC_LAMP)):
        return "lamp"
    if int(item.otyp) == int(O.BRASS_LANTERN):
        return "lantern"
    return None


def _rn2(rng, n: int) -> int:
    """C: `rn2(n)` (0..n-1) over the rng duck-type `doapply` rides
    in: the `SeqRng` test stand-in's `rn2`, or `randint(0, n - 1)`
    for a plain `randint` rng (the throw.py precedent)."""
    if rng is not None and hasattr(rng, "rn2"):
        return rng.rn2(n)
    return rng.randint(0, n - 1)


def _d(rng, n: int, x: int) -> int:
    """C: `d(n, x)` -- the sum of `n` dice of `x` sides (1..x each)
    over the rng duck-type (`SeqRng`'s `randint` stream, the
    potions.py `_dice` precedent)."""
    return sum(rng.randint(1, x) for _ in range(n))


def use_candle(
    world: World, hero_id: str, item_id: str, rng=None, confirm: bool = True
) -> tuple:
    """C: apply.c 1389-1471 -- `use_candle(&obj)`.

    With no candelabrum carried (or one at spe == 7) it routes to
    `use_lamp`; a `'n'` answer to the attach prompt does the same
    (`confirm` is the `doapply` house answer channel, the
    `pick_lock` precedent: True = C's `'y'`, False = `'n'`).
    Otherwise the attach arm lands: the splitobj cap at 7 (the
    leftover parent keeps the rest; `*optr = 0` -- the whole stack
    is consumed -- when it fits), the `end_burn` on a lit candle,
    the age merge and `spe` increment, the "magically ignite" /
    "goes out" half, the "now has seven candles" line, the
    `obj_merge_light_sources` re-range of a lit candelabrum, the
    `useupall` of the attached candles and the candelabrum's
    `weight` refresh.  The unpaid candle's shop-verbalize arm
    (1448-1457) is a ledger row (`shop-billing`); `update_inventory`
    is a no-op (the renderer redraws).

    Returns `(events, spent_turn)`; the uswallow refusal spends no
    turn, every other path does (C's `res` default)."""
    hero = world.actors[hero_id]
    if you(hero).uswallow:
        return [MessageEvent("You have no elbow room.")], False
    item = world.items.get(item_id)
    if item is None or item.carrier != hero_id:
        return [], False
    otmp = _find_carried(world, hero_id, int(O.CANDELABRUM_OF_INVOCATION))
    if otmp is None or otmp.spe == 7:
        return use_lamp(world, hero_id, item_id, rng)
    if not confirm:
        return use_lamp(world, hero_id, item_id, rng)
    from .mkobj import splitobj, weight
    from .timeout import end_burn
    from .invent import useupall

    events: List[Event] = []
    s = "candles" if item.quan != 1 else "candle"
    attached = item
    if otmp.spe + item.quan > 7:
        attached = splitobj(world, item, 7 - otmp.spe)
        s = "candles" if attached.quan != 1 else "candle"
    was_lamplit = attached.lamplit
    if was_lamplit:
        end_burn(world, attached, True)
    from .objnam import the

    events.append(
        MessageEvent(
            f"You attach {attached.quan}{' more' if otmp.spe else ''} {s} to {the(_candelabrum_name(world, otmp))}."
        )
    )
    if not otmp.spe or otmp.age > attached.age:
        otmp.age = attached.age
    otmp.spe += attached.quan
    if otmp.lamplit and not was_lamplit:
        from .hacklib_inflection import vtense

        events.append(MessageEvent(f"The new {s} magically {vtense(s, 'ignite')}!"))
    elif not otmp.lamplit and was_lamplit:
        events.append(
            MessageEvent(f"{'They go' if attached.quan > 1 else 'It goes'} out.")
        )
    # C 1448-1457: the unpaid candle's shop verbalize (SetVoice /
    # verbalize / shop_keeper) is a ledger row (shop-billing).
    if attached.quan < 7 and otmp.spe == 7:
        events.append(
            MessageEvent(
                f"The {_candelabrum_name(world, otmp)} now has seven{' lit' if otmp.lamplit else ''} candles attached."
            )
        )
    if otmp.lamplit:
        from .light import obj_merge_light_sources

        obj_merge_light_sources(world, otmp, otmp)
    useupall(world, hero_id, attached)
    otmp.owt = weight(world, otmp)
    return events, True


def use_lamp(world: World, hero_id: str, item_id: str, rng=None) -> tuple:
    """C: apply.c 1630-1703 -- `use_lamp(obj)`: light / snuff a
    lamp, lantern or candle.

    Live: the lamplit toggle (the on / off lines, through
    `timeout.end_burn` on the off half), the Underwater refusal
    (the `uinwater` field, PLAN-LIGHT phase E3), the no-oil
    refusal (`age == 0` for a non-candle, `spe == 0` for a magic
    lamp, with the blind brass-lantern half answering the
    "Nothing seems to happen." line), the cursed lotteries
    (`rn2(2)` then, for oil / magic lamps, `rn2(3)` -- the spill
    glib + the flicker / blind half), and the uncursed light
    (the lamp / lantern on line, the candle flame line with the
    blind punctuation, through `begin_burn`).  The
    `check_unpaid` and candle costly-spot shop arms are ledger
    rows (`shop-billing`).  Returns `(events, spent_turn)` -- a
    turn is spent on every path (C's `res` default)."""
    from .hacklib import is_blind
    from .timeout import begin_burn, end_burn

    item = world.items.get(item_id)
    if item is None or item.carrier != hero_id:
        return [], False
    hero = world.actors[hero_id]
    lamp = _lamp_word(item)
    if item.lamplit:
        end_burn(world, item, True)
        if lamp is not None:
            return [
                MessageEvent(f"{_snuff_owner_prefix(world, item)}{lamp} is now off.")
            ], True
        # C 1649: You("snuff out %s.", yname(obj)) -- the ownership
        # prefix + the name, not the bare name.
        return [
            MessageEvent(
                f"You snuff out {_snuff_owner_prefix(world, item).lower()}{item.name}."
            )
        ], True
    if you(hero).uinwater:
        if _is_candle(item):
            return [MessageEvent("Sorry, fire and water don't mix.")], True
        return [MessageEvent("This is not a diving lamp.")], True
    # magic lamps with an spe == 0 (wished for) cannot be lit
    if (not _is_candle(item) and item.age == 0) or (
        int(item.otyp) == int(O.MAGIC_LAMP) and item.spe == 0
    ):
        if int(item.otyp) == int(O.BRASS_LANTERN):
            if not is_blind(hero):
                return [MessageEvent("Your lantern is out of power.")], True
            return [MessageEvent("Nothing seems to happen.")], True
        return [MessageEvent(f"This {item.name} has no oil.")], True
    if item.cursed and not _rn2(rng, 2):
        if int(item.otyp) in (int(O.OIL_LAMP), int(O.MAGIC_LAMP)) and not _rn2(rng, 3):
            from .rules import make_glib
            from .worn import fingers_or_gloves

            events: List[Event] = [
                MessageEvent(
                    f"The lamp spills and covers your {fingers_or_gloves(world, hero, True)} with oil."
                )
            ]
            events += make_glib(world, hero_id, hero.glib + _d(rng, 2, 10))
            return events, True
        if not is_blind(hero):
            from .hacklib_inflection import makeplural, vtense

            # C's Tobjnam(obj, "flicker") + otense(obj, "die"): the
            # name and both verbs agree on the stack's plurality.
            name = item.name if item.quan == 1 else makeplural(item.name)
            return [
                MessageEvent(
                    f"The {name} "
                    f"{vtense(None if item.quan == 1 else 'they', 'flicker')} "
                    f"for a moment, then "
                    f"{vtense(None if item.quan == 1 else 'they', 'die')}."
                )
            ], True
        return [MessageEvent("Nothing seems to happen.")], True
    if lamp is not None:
        # C 1685: check_unpaid(obj) -- a ledger row (shop-billing);
        # the on line lands, then begin_burn (1701).
        begin_burn(world, item, False)
        return [
            MessageEvent(f"{_snuff_owner_prefix(world, item)}{lamp} is now on.")
        ], True
    # a candle: C's flame line (1688-1689): `s_suffix(Yname2(obj))`
    # + `plur(quan)` + `otense(obj, "burn")`.  Yname2 is the
    # `_snuff_owner_prefix` + the bare name ("Your wax candle" /
    # "Your wax candles"); the possessive keeps the C shape.
    from .hacklib_inflection import makeplural, s_suffix

    blind = is_blind(hero)
    bare = item.name or "object"
    if item.quan != 1:
        bare = makeplural(bare)
    events = [
        MessageEvent(
            f"{s_suffix(_snuff_owner_prefix(world, item) + bare)} "
            f"flame{'s' if item.quan != 1 else ''} "
            f"{'burn' if item.quan != 1 else 'burns'}"
            + ("." if blind else " brightly!")
        )
    ]
    # C 1690-1699: the unpaid costly-spot shop verbalize /
    # bill_dummy_object arm is a ledger row (shop-billing).
    begin_burn(world, item, False)
    return events, True


def light_cocktail(
    world: World, hero_id: str, item_id: str, rng=None, confirm: bool = True
) -> tuple:
    """C: apply.c 1705-1768 -- `light_cocktail(&obj)`: light a
    potion of oil (or snuff a lit one).

    Live: the uswallow refusal, the lamplit snuff (through
    `end_burn`, with the `!owornmask` freeinv / addinv re-merge),
    the Underwater refusal, the split1off head (one potion split
    off with `splitobj`, the original stack kept in the pack), the
    light line, `makeknown` (through `apply_discovery`'s
    DiscoveryEvent choke point), and `begin_burn` after the shop
    billing.  The unpaid `costly_spot` charge arm (1744-1755) is a
    ledger row (`shop-billing`) and the split1off tail's
    `obj_extract_self` / `hold_another_object` drop (1759-1765) is
    a ledger row (`hold-another-object`) -- the port keeps the
    split-off potion lit in the hero's pack.  `confirm` is the
    `doapply` house answer channel (accepted for signature
    symmetry with `use_candle`; `light_cocktail` asks no prompt).
    Returns `(events, spent_turn)`; the refusals spend no turn."""
    from .invent import addinv, freeinv
    from .mkobj import splitobj
    from .timeout import begin_burn, end_burn

    item = world.items.get(item_id)
    if item is None or item.carrier != hero_id:
        return [], False
    hero = world.actors[hero_id]
    if you(hero).uswallow:
        return [MessageEvent("You have no elbow room.")], False
    if item.lamplit:
        end_burn(world, item, True)
        if not item.owornmask:
            freeinv(world, hero_id, item)
            item = addinv(world, hero_id, item)
        return [MessageEvent("You snuff the lit potion.")], True
    if you(hero).uinwater:
        return [MessageEvent("There is not enough oxygen to sustain a fire.")], True
    split1off = item.quan > 1
    # C's shk_your reads the (still carried) obj before the split
    # tail drops it; capture the prefix before splitobj frees the
    # child, or the port's where-state would read it as "the".
    prefix = _snuff_owner_prefix(world, item).lower()
    if split1off:
        item = splitobj(world, item, 1)
    from .hacklib import is_blind

    blind = is_blind(hero)
    events: List[Event] = [
        MessageEvent(
            f"You light {prefix}potion."
            + ("" if blind else "  It gives off a dim light.")
        )
    ]
    # C 1744-1755: the unpaid costly_spot shop charge
    # (check_unpaid / verbalize / bill_dummy_object) is a ledger
    # row (shop-billing).
    from .events import DiscoveryEvent
    from .rules import process_events

    # C 1756: makeknown(obj->otyp) -- the discovery choke point.
    process_events(
        world,
        [DiscoveryEvent(otyp=int(item.otyp), item_id=item.id, mark_known=True)],
        rng,
    )
    begin_burn(world, item, False)  # after shop billing
    # C 1759-1765: obj_extract_self / hold_another_object drop is a
    # ledger row (hold-another-object); the split potion stays lit
    # in the pack.
    return events, True


def _snuff_owner_prefix(world: World, item: Item) -> str:
    """C: ``Shk_Your`` (shk.c 5898-5904) over ``shk_your`` (5884-5896):
    the capitalized ownership prefix for a snuff line.

    C's ``shk_your`` answers ``shk_owns`` (the shopkeeper's name, or
    the generic "the") when the object is unpaid / on a costly floor
    square, ``mon_owns`` -- ``s_suffix(y_monnam(carrier))`` -- when
    ``where == OBJ_MINVENT``, and ``the_your[carried(obj) ? 1 : 0]``
    ("your" / "the") otherwise, always plus a trailing space.

    The port's stand-in follows the timeout.py precedent
    (``_owner_name``): the shop-ownership half is unported (there is
    no ``costly_spot`` / shopkeeper-name read here), so a carried
    item answers "Your " for the hero's pack and "The <name>'s " for
    a monster's, and a floor / in-transit item answers "The " -- the
    prefix's trailing space is the message's separator in both C and
    the port.
    """
    from .revive import _obj_where, OBJ_MINVENT

    if _obj_where(world, item) == OBJ_MINVENT:
        carrier = world.actors.get(item.carrier or "")
        if carrier is not None and not carrier.is_hero:
            return f"The {carrier.name}'s "
        return "Your "
    if item.carrier is not None:
        carrier = world.actors.get(item.carrier)
        if carrier is not None and carrier.is_hero:
            return "Your "
    return "The "


def _snuff_visible(world: World, item: Item) -> bool:
    """C's ``where == OBJ_MINVENT ? cansee(x, y) : !Blind`` gate
    (apply.c 1486, 1508) over the port's where-states.

    The monster-pack arm reads ``vision.can_see`` at the item's
    square (C's ``get_obj_location`` + ``cansee(x, y)``); every
    other where-state reads ``!Blind`` -- the port's
    ``hacklib.is_blind(hero)`` (the timed counter only; worn
    blindfolds ride the ``worn._blind`` property read, which the
    timeout.py helpers do not use either).  When the monster-pack
    location cannot be resolved, C's gate still runs on the
    ``x, y`` of 0, 0; the port answers the same "no location"
    verdict (``can_see`` is only queried on a resolved square).
    """
    from .revive import _obj_where, get_obj_location, OBJ_MINVENT

    if _obj_where(world, item) == OBJ_MINVENT:
        ok, x, y = get_obj_location(world, item, 0)
        if not ok:
            return False
        from .vision import can_see

        return can_see(world, (x, y))
    from .hacklib import is_blind

    return not is_blind(world.hero)


def snuff_candle(world: World, item: Item) -> Tuple[List[Event], bool]:
    """C: apply.c 1474-1494 -- ``snuff_candle(otmp)``.

    Returns ``(events, snuffed)`` -- the snuffed bool is C's return
    value.  A lit candle or candelabrum (``Is_candle`` or
    ``CANDELABRUM_OF_INVOCATION`` with ``lamplit``) is snuffed
    through ``timeout.end_burn(item, True)`` and, when the
    visibility gate (``_snuff_visible``) holds, the message is C's:
    ``Shk_Your`` + (candelabrum arm: "candelabrum's ") + "candle"
    + ("s'" for many, "'s" otherwise) + " flame" + ("s are" for
    many, " is" otherwise) + " extinguished." -- "Your candle's
    flame is extinguished." / "Your candles' flames are
    extinguished." / "Your candelabrum's candles' flames are
    extinguished." (``many`` is ``quan > 1`` for a candle, ``spe >
    1`` for a candelabrum, C 1483).  Anything else answers
    ``([], False)``.
    """
    candle = _is_candle(item)
    if not (
        (candle or int(item.otyp) == int(O.CANDELABRUM_OF_INVOCATION)) and item.lamplit
    ):
        return [], False
    many = item.quan > 1 if candle else item.spe > 1
    events: List[Event] = []
    if _snuff_visible(world, item):
        lead = "" if candle else "candelabrum's "
        poss = "s'" if many else "'s"
        verb = "s are" if many else " is"
        events.append(
            MessageEvent(
                f"{_snuff_owner_prefix(world, item)}{lead}candle{poss} flame{verb} extinguished."
            )
        )
    from .timeout import end_burn

    end_burn(world, item, True)
    return events, True


def snuff_lit(world: World, item: Item) -> Tuple[List[Event], bool]:
    """C: apply.c 1499-1517 -- ``snuff_lit(obj)``.

    Returns ``(events, snuffed)`` -- the snuffed bool is C's return
    value.  A lit oil lamp / magic lamp / brass lantern / potion of
    oil is snuffed through ``timeout.end_burn(item, True)`` and,
    when the visibility gate (``_snuff_visible``) holds, the message
    is C's ``Yname2(obj)`` + " " + ``otense(obj, "go")`` + " out!"
    -- "Your oil lamp goes out!" (the singular verb; ``otense``
    reads ``quan != 1`` for plural, obj.h 421, so the port's
    ``vtense(None, "go")`` stand-in takes the singular form for a
    single object).  Otherwise the call delegates to
    ``snuff_candle`` (which answers ``False`` for a lit non-candle).
    Anything unlit answers ``([], False)``.
    """
    if not item.lamplit:
        return [], False
    if int(item.otyp) in (
        int(O.OIL_LAMP),
        int(O.MAGIC_LAMP),
        int(O.BRASS_LANTERN),
        int(O.POT_OIL),
    ):
        events: List[Event] = []
        if _snuff_visible(world, item):
            from .hacklib_inflection import vtense

            verb = vtense(None, "go") if item.quan == 1 else "go"
            events.append(
                MessageEvent(
                    f"{_snuff_owner_prefix(world, item)}{item.name or 'object'} {verb} out!"
                )
            )
        from .timeout import end_burn

        end_burn(world, item, True)
        return events, True
    return snuff_candle(world, item)


def _catch_lit_name(world: World, item: Item) -> str:
    """C: ``Yname2(obj)`` (objnam.c) for the catch_lit line.

    The port's ``Yname2`` article handling is folded into ``doname``
    (the documented PLAN-INVENT simplification -- the destroy.py
    docstring precedent): the carried / monster-carried ownership
    prefix (``_snuff_owner_prefix``) plus the bare name, pluralized
    with ``makeplural`` when ``quan != 1``.  The fixture-style stored
    name wins over ``objnam.xname`` exactly as in
    ``_candelabrum_name``: an undiscovered table row renders its
    description ("oil lamp"), which is not C's known-row line.
    """
    from .hacklib_inflection import makeplural

    bare = item.name
    if not bare or bare.startswith("item "):
        from .objnam import xname

        bare = xname(world, item)
    if item.quan != 1:
        bare = makeplural(bare)
    return f"{_snuff_owner_prefix(world, item)}{bare}"


def catch_lit(world: World, item: Item, rng=None) -> Tuple[List[Event], bool]:
    """C: apply.c 1577-1627 -- ``catch_lit(obj)``.

    Returns ``(events, lit)``: ``lit`` is C's return value -- TRUE
    when the item caught light and ``begin_burn`` ran.  The gate
    (1584) reads, in C's order: unlit, ``ignitable``, a resolvable
    location; then the refusal ladder -- a magic lamp / candelabrum
    with ``spe == 0``, a relative-age row with ``age == 0``, a brass
    lantern (ignitable but never lit by fire) -- then a cursed
    candelabrum, then the cursed oil / magic lamp ``!rn2(2)``
    lottery (one draw, spent only by a cursed oil or magic lamp
    that survived the first ladder).  The message (1601-1608) is
    C's ``Yname2(obj)`` + ``otense(obj, Blind ? "feel" : "catch")``
    + "warm." / "light!", gated on carried or ``cansee(x, y)``;
    ``set_msg_xy`` is a display hint with no port home (a ledger
    row).  A potion of oil is ``makeknown`` through the discovery
    choke point (``light_cocktail``'s shape).  The unpaid carried
    shop arm (1611-1622) is a ledger row.  Then ``begin_burn``
    (timeout.c 1711-1797, ``already_lit`` False).

    Draw discipline: at most one ``rn2(2)`` (the cursed-lamp gate);
    everything else in this function is draw-free.  ``rng`` may be
    None when the item cannot reach the lottery (uncursed / refused).
    """
    from .hacklib import is_blind
    from .light import age_is_relative, ignitable
    from .revive import _obj_where, get_obj_location, OBJ_FLOOR, OBJ_INVENT

    if item.lamplit or not ignitable(item):
        return [], False
    ok, x, y = get_obj_location(world, item, 0)
    if not ok:
        return [], False
    if (
        (
            item.otyp in (int(O.MAGIC_LAMP), int(O.CANDELABRUM_OF_INVOCATION))
            and item.spe == 0
        )
        or (age_is_relative(item) and item.age == 0)
        or item.otyp == int(O.BRASS_LANTERN)
    ):
        return [], False
    if item.otyp == int(O.CANDELABRUM_OF_INVOCATION) and item.cursed:
        return [], False
    if (
        item.otyp in (int(O.OIL_LAMP), int(O.MAGIC_LAMP))
        and item.cursed
        and not _rn2(rng, 2)
    ):
        return [], False

    events: List[Event] = []
    where = _obj_where(world, item)
    seen = False
    if where == OBJ_INVENT:
        seen = True
    else:
        from .vision import can_see

        seen = can_see(world, (x, y))
    if seen:
        # SKIP: apply.c 1602-1603 — needs display — the set_msg_xy(x, y) floor hint (the port has no set_msg_xy; the message still lands)
        if where == OBJ_FLOOR:
            pass
        blind = is_blind(world.hero)
        if blind:
            verb, tail = "feels", "warm."
        elif item.quan == 1:
            verb, tail = "catches", "light!"
        else:
            verb, tail = "catch", "light!"
        events.append(MessageEvent(f"{_catch_lit_name(world, item)} {verb} {tail}"))

    if item.otyp == int(O.POT_OIL):
        # C 1609-1610: makeknown(obj->otyp) -- the discovery choke
        # point, as in light_cocktail (the events are applied here:
        # catch_lit is a plain entry point, not a producer).
        from .events import DiscoveryEvent
        from .rules import process_events

        process_events(
            world,
            [DiscoveryEvent(otyp=int(item.otyp), item_id=item.id, mark_known=True)],
            rng,
        )

    # C 1611-1622: the carried unpaid shop arm (check_unpaid /
    # SetVoice / verbalize / bill_dummy_object) is a ledger row.
    # SKIP: apply.c 1611-1622 — needs shop-billing — the carried unpaid costly-spot shop verbalize arm (check_unpaid / SetVoice / verbalize / bill_dummy_object)
    if item.carrier is not None and item.unpaid:
        pass

    from .timeout import begin_burn

    begin_burn(world, item, False)
    return events, True
