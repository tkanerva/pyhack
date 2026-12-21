# HANDOFF lessons, Waves 204-207 (archived from HANDOFF.md §4, Wave 209)

The lesson blocks of the hero teleport (204), the attribute system
(205), the exercise call sites (206-207) and the role system (208),
kept verbatim.

**Wave 206-207 (the exercise call sites: lock / ball / steed / throw /
zap / kick) lessons**

- **`tests/test_monster_shape.py::test_no_bare_hero_field_access_anywhere`
  rejects a local alias for `you(...)`**: `u = you(mon); u.uluck = 0`
  is reported as a bare hero-field access -- the detector only accepts
  `you(mon).field` spelled out (its alias arm looks for the NAME before
  the `you(` call, not after).  So hero-field writes must repeat
  `you(...)`; do not "tidy" them into a local.
- **Every wired `exercise()` call shifts that suite's SeqRng stream by
  one draw**: `exercise(..., True)` reads `rn2(19)` (`> acurr` gains),
  `exercise(..., False)` reads `rn2(2)` (subtracts `rn2(2)` from the
  aexe counter).  The no-op preset is 0 for both (0 > acurr is false;
  subtracting 0 changes nothing), so re-grounding is usually one extra
  0 -- but mind the call's POSITION: `kick_door`'s A_DEX exercise is
  drawn BEFORE the `rnl(35)` (the stream's first preset), not after.
- **The full suite DOES complete in one call now** (~30 s for 4388
  passed + 64 skipped): the earlier "the runner times out at 100 s"
  note is stale.  Run the whole suite (`run_pytest` with no paths)
  before declaring a wave green; the Wave-205 "4449 green" figure was
  a miscount from a run that never finished (the real total is 4388).

**Wave 205 (the attribute system: core/attrib.py + the exerchk hook)
lessons**

- **A new per-turn draw shifts EVERY pinned SeqRng stream.**  Hooking
  `exerchk` into `step()` adds `rn2(19)` on every 10th move (the
  hunger exercise), so a long `step` loop with a fixed `SeqRng` runs
  out (`test_step_regenerates_a_hurt_hero` now uses an every-draw
  `_LowRng`; the `exercise` call sites' own draws are why the 26
  `exercise` rows are still open -- each needs its suite re-grounded).
- **A generator's `yield` of an already-applied `DamageEvent` is
  applied TWICE** (`run_effects` -> `process_events` -> `apply_damage`):
  a producer that calls a direct mutator (`losestr` / `apply_damage`)
  must yield `[e for e in events if not isinstance(e, DamageEvent)]`.
- **`acurr(A_STR)` has NO 25 clamp** (C returns `max(tmp, 3)` for the
  3..125 encoding); the other five clamp at 25.
- **`u.uhppeak` starts at the starting max HP** (C u_init.c 996); the
  port seeds it in `experience.init_experience` (a fixture that sets
  `max_hp` by hand must set `uhppeak` too or `setuhpmax` records the
  NEW value as the peak).
- **`ALIGNLIM` is `10 + svm.moves / 200` in 5.0** (align.h 17), not
  the 3.6 `10 + ulevel/3`; the port's `alignlim(world)` reads
  `world.turn + 1`.

**Wave 204 (the hero teleport half: core/teleport.py + the rewiring)
lessons**

- **C's `trapeffect_selector` DOES have TELEP_TRAP / LEVEL_TELEP /
  MAGIC_PORTAL arms** (trap.c 2968-2973).  The port had "no arm for
  them" pinned in tests/test_traps.py since an old wave (wrongly: the
  selector lists all three).  Read the selector BEFORE trusting a
  pinned claim about C.
- **`goodpos(x, y, &gy.youmonst, 0)` ALLOWS the hero's own square**
  (goodpos's `mtmp != &gy.youmonst` guard, teleport.c 108): teleok's
  hero call wants the port's `GP_ALLOW_U`; and C's `m_at` monster test
  is the port's `_mon_at` (world.monster_at_lev returns the HERO too
  -- filter `is_hero`).
- **`u_teleport_mon`'s C boolean is not the event list's truthiness**:
  `rloc(...)` returns `[]` for a move with no message (can_see false
  on a bare map) -- judge success by the monster's position, not by
  `if events`.
- **`_rn2(rng, n) + 1` is C's `rnd(n)`; SeqRng returns the preset
  VERBATIM**, so a test preset must be 0-based (2 -> x = 3).  A
  preset tuple in a safe_teleds test is a TypeError ("can only
  concatenate tuple") -- the old `choice`-preset shape is gone.
- **`world.dungeons` is EMPTY on the demo/bare worlds**: any C
  `depth()` / `dunlevs_in_dungeon()` read needs a fallback (the port's
  `_depth` answers the plain dlevel, `_dunlevs` `world.max_lev`).
  `in_endgame` / `in_sokoban` answer False on a bare world (dnum -1).
- **`world.map.flags.noteleport` IS live** (des sets it) -- the
  noteleport gate is no longer "constantly FALSE": `noteleport_level`
  reads it (a covetous mdata bypasses it via `is_covetous`).
- **A trap effect producer may call a direct mutator** (`tele_trap` /
  `mtele_trap` / `level_tele_trap` / `domagicportal` return event
  lists while moving the hero): the purity AST gate only scans the
  named producer functions' own assignments/calls (the `polyself`
  precedent), so a new name is not flagged -- document the shape.
- **The sandbox's `mypy_check__run_python` RESETS globals between
  calls**: a write-after-edit sequence must re-`read_text` the file in
  the same call (a stale `orig` variable raised NameError and once
  left a mutation in the tree -- restore from a fresh read).
- **`Map.updest` / `dndest` are the inarea 4-tuples only**; C's
  `tele_jump_ok` reads the `.nlx` box (the levregion delarea) -- the
  port added `updest_nogo` / `dndest_nogo` beside them (the existing
  test_splev pin of the 4-tuples stays).

