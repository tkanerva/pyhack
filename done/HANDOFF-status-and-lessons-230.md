# HANDOFF archive -- Wave 230 (the movement multiplier)

**Wave 230 (the movement multiplier -- C's `gm.multi`): LANDED AND
VERIFIED.**  `World.multi` / `multi_reason` / `nomovemsg` (decl.h
595 / 596 / 661) are the state; `core/hack.py` is the home of `nomul`
(hack.c 4160-4173), `nomul_zero` (the call-site name for `nomul(0)`)
and `unmul` (hack.c 4175-4208); `core.step` runs the countdown
(allmain.c 380-389) and the `gm.multi == 0` action gate (533-537) and
charges the ball drag's `nomul(-2)` (hack.c 2984-2987);
`core.rules.interrupt_multi` (allmain.c 1018-1026) hangs off
`regen_hp`'s reached_full (684-685); `_mcast_paralyze` rides
`nomul(-dmg)` (mcastu.c 764) with C's `gm.multi >= 0` message gates;
the priest's untended ghost does its `nomul(-3)` + "You regain your
composure." (priest.c 531-535); the autosearch hook reads the
PRE-countdown value (C's gate is at 343, the increment at 381); the
four stale mhitu `multi` rows are gone (the callee's `nomul_zero` was
already live).
Ledger: **1760 -> 1753 rows, 421 -> 418 tokens** (`movement-multipliers`,
`multi`, `multi-turn-stun` retired to LANDED_SYSTEMS; `multi-turn`
keeps its one detect.py row -- the crystal ball's gazing delay).
Suite **4779 passed, 64 skipped** (23 new pins + 3 re-grounded); mypy /
flake8 / black clean; twelve mutation checks (one MASKED at first,
then pinned).

**Wave 230 (the movement multiplier -- C's `gm.multi`) lessons**

- **C's nomul GUARD is the whole of `nomul(0)`'s behaviour**: `if
  (gm.multi < nval) return;` (hack.c 4163-4164) means `nomul(0)`
  returns at once while `gm.multi < 0` -- so the zero arm's
  `multi_reason` clear (4170) only fires when the counter is >= 0.  A
  first draft test asserted the clear after a -2; it is C-false.
- **The negative counter costs n-1 dropped turns, not n**: the
  countdown is C's allmain.c 381-388 `if (++gm.multi == 0) unmul()`,
  and the action gate is the POST-increment `gm.multi == 0` (533-537)
  -- so `multi = -3` drops two commands and the hero ACTS on the
  third turn (the same turn unmul speaks).  -2 drops one.
- **`gm.multi` reads twice in the moveloop at DIFFERENT times**: the
  autosearch hook (343-345) reads the PRE-countdown value, the
  occupation block (486) and the rhack gate (517-537) the
  POST-countdown one.  core.step keeps `multi_before` for the
  autosearch gate -- the first draft used the post value and the
  SDOOR pin caught it.
- **`gn.nomovemsg` is `Optional[str]`**: None is C's NULL (falls back
  to "You can move again."), "" is C's SILENT setting (the ball drag
  hack.c 2987, the crystal-ball gaze detect.c 1315).  Do not
  collapse the two -- `unmul` prints only a non-empty message.
- **The port's sleep / faint / stun counters did NOT go away**: C's
  `fall_asleep` is `nomul(-n)` (timeout.c 951-974) but the port keeps
  the duration in `Monster.sleeping`; the trio stays as the
  negative-multi stand-ins inside `nomul`'s guard (the existing
  `test_castmu_nomul_zero_leaves_a_sleeping_hero_asleep` pin is
  unchanged).  Adding `World.multi` added a SECOND state, it did not
  replace the first.
- **The `cause_delay` gate was MASKED until the nothing-moved drag
  pin**: mutating `if drag.cause_delay:` to `if True:` survived every
  drag pin (they all drag).  The pin that catches it is the
  ball.c 588-591 nothing-moved arm -- put the chain ON the
  destination (`dist2((x,y), chainpos) <= 2`) so `drag_ball` answers
  `DragResult(True, ..., cause_delay=False)`.
- **`_mcast_paralyze`'s re-grounding is the `stunned` -> `multi`
  triple** (tests/test_mcastu.py): the three old pins asserted
  `hero.stunned == 14 / 7 / 1`; C's spell is `nomul(-dmg)` with the
  `multi_reason` and the default `nomovemsg`.  The `stunned` counter
  is still C's HStun (the `_mcast_stun_you` / confuse arms).

**Wave 229 (the just-picked state) lessons**

- **`addinv` is C's `addinv_core0` for the HERO only**: the port uses it
  for a monster's pack too (`mongets`), which C does with
  `add_to_minv`.  Both the `pickup_prev` write (invent.c 1142) and the
  loot-reset (1077-1080) are gated on `mon.is_hero` -- a monster's pack
  never carries a just-picked flag.
- **`merged`'s hand-over is gated on `otmp->where == OBJ_INVENT`**
  (invent.c 847-848), the HERO's pack: read as
  `world.actors[otmp.carrier].is_hero` (a monster's pack is
  OBJ_MINVENT).  The `added:` label's write (1142) is unconditional on
  the hero path, so a merge survivor is marked even when its own flag
  was clear.
- **`addinv` marking what it adds re-grounds every old "always 0"
  pin**: a test that builds a pack with `addinv` now has just-picked
  items -- `tally_bucx(...).justpicked` counts them,
  `this_type_only(item, "P")` is True and the console's `_type_choices`
  offers 'P'.  The Wave-228 pins that read 0 were C-false (C's addinv
  writes 1 at `added:`).
- **The new-game path needs C's reset**: `core.worldgen._starting_kit`
  fills the pack through `addinv` (C's ini_inv, u_init.c 1355), so
  allmain.c 70's `reset_justpicked(gi.invent)` must run after the kit
  or the whole demo pack answers the 'P' filter on turn 0.
- **`loot_reset_justpicked` is a World flag, not a global**: C arms it
  in the `doloot` wrapper (2174/2176) and `addinv_core0` consumes it
  (1077-1080).  The port's `World.loot_reset_justpicked` + the `doloot`
  set/clear pair is the same shape; `addinv` clears the flag as it
  resets, so the wrapper's trailing clear is defensive.
- **`dotypeinv`'s 'P' is a filter arm like the BUC letters**: C's
  `this_type_only` answers `pickup_prev` FIRST (3843-3844, before the
  coin / BUC arms), the vocabulary adds 'P' only when `tally_BUCX`'s
  jcnt is non-zero (3946-3947), and the empty line is the switch's
  after-phrase " that were just picked up" (4032-4034).
