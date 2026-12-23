# HANDOFF archives -- the Wave 237 / 238 lesson blocks

Archived by Wave 239's compaction (both waves are DONE -- read
CHANGES.md for the per-wave detail).

**Wave 238 (the elemental mhitm arms) lessons**

- **C's `mhitm_ad_fire` / `_cold` / `_elec` have THREE branches**: the
  `magr == &youmonst` (uhitm: the HIPPO's attack on a monster), the
  `mdef == &youmonst` (mhitu: a monster's breath on the HERO) and the
  `else` (mhitm: monster vs monster).  Wave 238 ported ONLY the mhitm
  else-branch; the hero halves are still unported (the hero's typed
  melee rides `core/uhitm.py`'s own pipeline).
- **`destroy_items` is NOT gated by resistance** and its return is
  ADDED to `mhm.damage`; the `orig_dmg` C passes is the damage that
  came INTO the arm (captured before the resists branch zeroes
  `mhm.damage`).  Its `limit` early-return is the draw-free path:
  `dmg_in // 5` stacks plus one if `dmg_in % 5 > rn2(5)` -- damage 3
  spends exactly ONE `rn2(5)` and returns 0 (so a pin at 3 needs one
  preset, not two).
- **`golemeffects` runs BEFORE `mhm.damage = 0`** (C passes the
  incoming damage: the iron golem's fire heal is that full amount; the
  flesh golem's elec heal is `(dam + 5) / 6`).
- **`healmon`'s truthiness** is the port's `mon.hp > before` after
  `rules.heal(world, mon.id, amt, message=False)` (the heal itself
  mutates the world directly -- golemeffects is NOT a pure producer;
  it returns only the message events).
- **`mon_adjust_speed(mon, -1)`** speaks only when the speed actually
  changed, the monster can move, is neither stuck nor asleep and
  `can_see` -- so a golem pin needs `_sight(w)` (as always).
- **The arm's flush points** are C's own: `yield from _apply_now(events)`
  after the resists gate and again after `ignite_items`; the message
  batch and the kill ride that same flush.
- **A `PM_` leaf anchor is looked up by PM_NAMES's NEUTRAL name**
  (`_pm("water elemental")`, `_pm("fog cloud")`, ...) -- a wrong
  spelling raises at import and kills the whole suite.
- **The pytest tool can be DOWN for a whole session** (the XPC
  `Connection invalid` error, Waves 212-214 and 238).  When it is:
  verify statically (mypy, flake8, black, a sandbox ledger recount
  with the STRICT `MAYBE_RE` / `MARKER_RE`), commit with the NB in
  CHANGES.md, and make the whole-suite run the NEXT session's step 0.

**Wave 237 (the mhitm-ad family) lessons**

- **The bare-dispatch test driver must FLUSH the scratch list**:
  `mhitm_adtyping`'s plain arms append intents to the caller's scratch
  `events` and never yield (only the kill / state-read-back arms
  `yield from _apply_now(events)`).  In production `_mdamagem` flushes
  the same list; a bare test generator that drives the dispatch WITHOUT
  flushing sees an empty applied stream and the world is untouched.
  The fix: after driving, `applied += rules.process_events(w, events,
  rng)` (or make the test generator flush).  A test that calls the
  dispatch and asserts on `mhm` / the scratch list must also EXHAUST
  the generator (`list(mhitm_adtyping(...))`) -- calling a generator
  function runs NOTHING until driven.
- **C's `mhitm_mgc_atk_negated` draw order (74-99)**: the mcan test
  (83-84) comes FIRST and returns WITHOUT the roll; the
  `rn2(10) >= 3 * armpro` negation roll is spent only for a non-
  cancelled attacker.  And C 2495's `&&` order in the drli arm is the
  negation call inside the condition -- the rn2(3) gate is evaluated
  FIRST (short-circuit), so a failed gate spends NO negation roll.
- **A level-0 monster drained by AD_DRLI dies outright (C 2509-2510)**:
  the "loses hp + max_hp" pin needs `m_lev >= 1`; the level-0 arm has
  its own pin.  `Monster.m_lev` defaults to 0 in fixtures.
- **The statue-making arms spend a rndmonnum reservoir**: any pin that
  reaches `apply_monstone` (the MonsterStoneEvent) needs the
  `_StatRng` shape (presets ride `randint`; the `rn2(n) = 0` reservoir
  tail) -- a bare SeqRng dies with IndexError mid-statue.
- **The ported AD_SAMU zeroes the damage (C 4585-4587)** -- the
  covetous wizard's AT_CLAW now does NOTHING to its target; the old
  "AD_SAMU is a named skip, the damage rides" premise is false.
- **A stoning touch returns `M_ATTK_DEF_DIED` (bit 4), NOT
  `M_ATTK_HIT`** -- the arm sets the hitflags C sets (3972-3974).
- **`_ad_phys`'s wielded-weapon `dmgval` die lands ON TOP of the
  rolled attack dice** -- every armed-monster pin's draw budget grows
  by one `rnd(6)` (the silver-sear and dagger-boundary pins).
