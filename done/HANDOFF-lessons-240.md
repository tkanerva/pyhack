# HANDOFF lesson block, Wave 240 (archived at Wave 241)

**Wave 240 (the curs arm + the owed suite run) lessons**

- **C's `mhitm_ad_tlpt` 2948-2952 clamp is DEAD CODE**: the 2930
  disjunct `mhm->damage >= mdef->mhp` tests the same condition first,
  so the else-branch can only be reached with damage < mhp.  A lethal
  `AD_TLPT` blow short-circuits the WHOLE arm -- no negation roll, no
  teleport, no message.  Wave 239 pinned the clamp (that pin WAS the
  failure the owed suite run caught); the port no longer carries it.
- **A draw-stream change from an earlier wave surfaces as a FAILING
  old pin in the NEXT suite run** -- the Wave 64 pyrolisk gaze pins
  did not budget the negation `rn2(10)` (C 2589) nor `destroy_items`'
  `rn2(5)` (C 2620) that Waves 237/238 put between the gaze dice and
  slot 1's `rnd(20)`.  A gaze pin's budget is now: the d(2,6) dice (2
  draws), the negation, the destroy limit roll, then the melee
  dieroll.  When two waves land static-only, budget for BOTH.
- **`_ad_slow`'s `mdef.mspeed == MSLOW` gate is only observable
  through the STRAT_WAITFORU clear it wraps** -- `mon_adjust_speed(-1)`
  itself no-ops at MSLOW, so a pin must set `mstrategy =
  STRAT_WAITFORU` on the already-slow defender and assert the bit
  SURVIVES (and assert it is CLEARED on the normal path).
- **`_ad_tlpt`'s `was_seen` disjunct needs an UNSEEN-defender pin**:
  clear the IN_SIGHT bit at BOTH the origin and the destination (the
  rloc lands at (1,0)); with `_sight(w)` alone the message cannot fire
  either way.
- **`mgc_atk_negated`'s `verbosely` gate needs a DIRECT helper pin**:
  no FALSE call site supplies `events` (they call the helper without
  the list), so the `events is not None` half masks the mutation.
  Call `mgc_atk_negated(w, magr, mdef, SeqRng(0), False, events)` with
  a cloak fixture and assert no message.
- **`_ad_curs`'s `pd` is read at the TOP** (C 3019-3020) -- the
  `were_change` call can swap `mdef.mdata`, so the clay-golem test
  compares the ORIGINAL row (the port reads `pd = mdef.mdata` first,
  same as C).
- **`world.night` is C's `night()`** (calendar.c 214-220) -- the
  gremlin gate reads it; a gremlin fixture is a DAY fixture unless
  `w.night = True`.
- **`were_change(world, mon_id, rng)` returns events and its beast arm
  ALWAYS spends `rn2(30)`** -- a werewolf defender's curse pin needs
  `SeqRng(0, 0)` (curse roll, then the change) to see `were_changes
  == 1`.
- **`mdef.mcan` is a bool** in the port (C's `mcan = 1`) -- mypy
  rejects `= 1`.
- **`mhitm._gv_vis(world, magr, mdef)`** is the port's `gv.vis`
  (can_see of EITHER combatant); a bare `_world` (no `_sight`) sees
  nothing, which is the "You hear laughter." fixture.
- **`mypy_check__run_pytest` is BACK** (it ran all session); the
  "pytest lag" seen at the start was NOT a lag -- those `edit_file`
  calls had `dryRun: true`, so nothing was written.  If a run
  contradicts the tree, check the edit landed first.