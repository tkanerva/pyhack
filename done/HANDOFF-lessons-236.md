# HANDOFF lessons — Wave 236 (the hero-weapon damage pipeline)

(archived by Wave 238's compaction; the wave is DONE -- see CHANGES.md)

**Wave 236 (the hero-weapon damage pipeline) lessons**

- **The hero attack is now an effect-yielding producer, and the
  CALLER changes with it**: `uhitm(world, mon_id, rng)` drives
  `_hitum` through `core.rules.run_effects` itself and returns the
  APPLIED event list -- a caller that still wraps it in
  `process_events` DOUBLE-APPLIES the DamageEvent.  `core/step.py` was
  the only production caller.
- **The C draw order of a hero hit** (each test's SeqRng depends on
  it): `double_punch`'s `rn2(5)` (only when no weapon) -> the d20 ->
  `exercise(A_DEX)`'s `rn2(19)` (on a hit) -> the damage die
  (`dmgval`'s rnd(6) or the bare-hand rnd(2)) -> the Rogue backstab
  `rnd(ulevel)` -> `hmon_hitmon_stagger`'s `rnd(100)` (unarmed and
  dmg > 1) -> `known_hitum`'s `rn2(25)` flee roll (only if the target
  survives).  A killing blow spends no flee roll.
- **C's `mon->mhp -= hmd.dmg` happens AFTER the hit message is
  decided but BEFORE killed()**: in the port the message batch is
  emitted first and the DamageEvent intent second, so
  "You hit the goblin." lands before the choke point's "dies" line.
- **`weapon_hit_bonus(NULL)` is NOT zero**: an unskilled bare-hand hero
  gets +1 (weapon.c 1595-1614), so the bare-hand threshold is
  `20 - AC + 1 + abon` (12 against the goblin), not `20 - AC`.
  `_weapon_hit_bonus` now runs for bare hands too.
- **The skill damage bonus is real**: `weapon_dam_bonus` adds +1 at
  P_SKILLED (and +2 at P_EXPERT), and `dbon` adds the strength term --
  the old demo dealt the bare `dmgval` die, so the pinned amounts rose
  by 1 (and test_rings' STR 17 hero by 2: `dbon(17) == 1`).
- **The message wording moved to C's**: `You hit the goblin.` /
  `!` (C's `exclam`: `.` up to 4 damage, `!` above) with the port's
  emoji prefix, the verb switch (bash / lash / smite / hit) and
  `You miss the goblin.` / `You miss it.` -- the `can_see` gate means
  a bare fixture (no `vision_recalc`) reads "it": the tests use the
  `_sight` helper (the test_mhitm / test_monmove `_fill_sight` shape).
- **`backstabbable` was a PORT MODEL that disagreed with C**: C's
  test (920-931) is `!amorphous && !is_whirly && !noncorporeal &&
  mlet not BLOB/EYE/FUNGUS && canseemon && (mflee || helpless)` -- a
  fleeing bat or ogre IS backstabbable, a standing goblin is NOT.
  It now takes the optional `world` (the canseemon read).
