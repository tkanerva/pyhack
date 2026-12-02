# Session log: `tests/test_occupation.py` (verified)

Ground truth: `src/cmd.c` (`set_occupation` 206-216, `reset_occupations`
195-200), `src/allmain.c` (`moveloop_core`'s occupation block 486-512,
`stop_occupation` 691-703, `gethungry()` call site 355), `src/hack.c`
(`unmul` 4177-4208, `monster_nearby` 4106-4127, `rounddiv` 4551-4572),
`src/eat.c` (`eatfood` 522-546, `done_eating` 548-578, `start_eating`
2025-2079, `doeat` 2820-3089, `bite` 3134-3164, `reset_eat` 307-319,
`do_reset_eat` 427-452, `consume_oeaten` 3811-3877,
`maybe_finished_meal` 3879-3894, `lesshungry` 3292-3338, `choke`
244-288), `include/objects.h` (apple 1080, food ration 1110),
`include/youprop.h` 399.

## What was wrong (and is now fixed)

1. **`test_choke_vomit_ends_the_meal_and_keeps_the_piece` had a 1-based
   preset.**  The survive branch of `choke()` is `Breathless || Hunger ||
   (!Strangled && !rn2(20))` (eat.c 258), i.e. C's *zero* draw; the test
   passed `SeqRng(1)`, which is `rn2(20) == 1` and therefore the 19-in-20
   **death** branch.  Now `SeqRng(0)`.  (Same 1-based leftover family as
   `test_hunger.py`'s old faint roll and `test_mhitu.py`'s seven presets.)
   The rest of that test was right: the survived choke ends the meal
   (bite() returns 1 and start_eating only continues through the
   leftover-bites check, 2054-2068), the vomit line and
   `morehungry(1000)` give 1950 + 160 - 1000 = 1110, and the piece stays.

2. **`test_choke_death_during_a_meal_tick` pinned a state C forbids.**
   It started the meal at 200 (NOT_HUNGRY), then flipped `u.uhs` to
   SATIATED mid-meal by hand and expected a choke.  But
   `victual.canchoke` is snapshotted **once**, in `doeat` (`=
   (u.uhs == SATIATED)`, eat.c 3082), and `lesshungry` only reaches
   `choke()` when it is set (`if (!iseating || canchoke)`, 3302) -- so
   the choke can only ever happen to a hero whose gauge was SATIATED
   *when the meal began*.  Rewritten to start at 1800 (SATIATED, so
   canchoke TRUE, and `uhs` stays SATIATED because 1960 > 1000): the
   first bite lands at 1960 and only crosses the 1500 warning, the next
   crosses 2000 and `rn2(20) = 13` kills.  This form is also immune to
   whether the port snapshots canchoke or re-reads `u.uhs`.

3. **`test_step_fainted_hero_suspends_the_meal` asserted a metabolism
   point that C does not charge.**  A fainted hero is `Unaware`
   (`gm.multi < 0 && (unconscious() || is_fainted())`, youprop.h 399), so
   the decrement needs `(!Unaware || !rn2(10))` (eat.c 3179) to draw a
   **zero**; the test's `SeqRng(1)` blocks it.  `uhunger` is 360, not
   359.  (Cross-checked against the already-verified
   `test_hunger.py::test_tick_hunger_fainted_slow_metabolism`, which is
   exactly this pair: 0 -> 899, 9 -> 900.)

4. **`oeaten` is the port's EATEN counter, not C's remainder.**  The file
   was reading as if `r.oeaten == 160` / later `800` were C values; in C
   the piece starts at `obj_nutrition()` and counts *down*, the "no bites
   left" marker is 1 (consume_oeaten 3872-3876), and the weight is
   recomputed from it.  Nothing had to change numerically (the port is
   self-consistent), but the module docstring and the meal / plan /
   "fully eaten" docstrings now say which convention is which.

5. **The one-round-short meal is a documented port convention, not a C
   behaviour.**  C's `eatfood` is `if (++usedtime <= reqtime) { if (bite())
   return 0; return 1; } else { done_eating(TRUE); return 0; }`
   (538-545): the final bite only answers "still busy", and the round
   that prints "You finish eating ..." and `useup`s the piece is the
   *next* one -- consume_oeaten's long comment (3841-3857) explains that
   the object deliberately survives its last bite.  So a C food ration
   costs 6 turns (`test_step_full_ration_meal` pins 5), and C's
   `done_eating` message for a resumed meal lands one round later than
   `test_ration_interrupted_by_nearby_monster` has it.  The old
   docstring ("the piece consumed on the last bite (C: done_eating's
   useup + finish line)") asserted the opposite; every affected test now
   states the deviation.  `_meal_plan` / `test_fully_eaten_item...` are
   pure port machinery (C has no such state at all) and say so.

6. **Line numbers**, all re-derived (the previous session found every
   inherited number wrong in `test_o_init.py`, so every claim here was
   re-checked):
   - `cmd.c:195-215` -> `reset_occupations` is 195-200,
     `set_occupation` 206-216.
   - `stop_occupation` 690-703 -> **691**-703.
   - `done_eating` 548-578 -> the `void` return type is 548, the body
     549-578.
   - `reset_eat` 307-320 -> body 309-319.
   - `eatfood` 524-546 and `bite` 3138-3164 and the reqtime/nmod block
     3054-3082 were already right.
   - the two hack.c citations were right (`unmul` 4177-4208,
     `rounddiv` 4551-4572) and `monster_nearby` 4106-4127 was added.

## Reusable facts recorded in KEY_DISCOVERIES.md

* canchoke snapshot + choke()'s own `u.uhs == SATIATED` guard = a choke
  needs a *pre-meal* satiated hero.
* the 1500 full-warning line **also prompts "Continue eating?"** in C
  whenever `canchoke && reqtime - usedtime > 1` (eat.c 3325-3333), and
  `paranoid_query` asks even with `ParanoidEating` off (`paranoid_ynq`'s
  `else` arm calls `yn_function`, cmd.c 5675-5681) with default 'n'.
  The port prints the warning only.
* `Unaware` -> a nonzero `rn2(10)` means *no* hunger decrement.
* `stop_occupation`'s "You stop ..." line is suppressed by
  `maybe_finished_meal`, which instead runs `eatfood()` (i.e. the meal
  finishes rather than stopping) when `usedtime >= reqtime`.
* C has no "already busy" message and `doeat` has no occupancy guard.
* `food_xname(otmp, TRUE)` is `the(xname)` -> the occupation text is
  "eating the food ration" and the finish line reads "You finish eating
  the food ration."

`black` and `flake8` are clean on the file.  No pytest run is possible
(`core/` holds only `types.py` in this workspace), so this is static
verification against the C tree only.
