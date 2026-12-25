# HANDOFF lessons: Waves 270-271 (archived by Wave 272's compaction)

Those waves are DONE -- read CHANGES.md for the per-wave detail.

## Wave 271 (the Healer anatomy bonus) lessons

- **The TWO-WORLD trap**: a fixture helper that builds a world AND a
  helper that rebuilds another world around the same hero silently
  drops per-world state (`hero_role` reset to the Wizard default) --
  the bonus never fired and every pin read the un-bonus'd damage.
  Rule: the role / state must land on the world the hit RUNS in;
  prefer ONE builder that takes `(weapon, role, died, pm)` and
  returns `(world, mon)`.
- **A `(ledger row)` code-site comment is NOT a ledger row**: the
  scanner counts only `SKIP:`-prefixed lines (`tools/list_skips.py`
  MARKER_RE).  Closing a row that had BOTH a docstring `SKIP:` row
  and a code-site `(ledger row)` comment removes ONE row, not two
  (Wave 271: 1653 -> 1652, not 1651).  The TREE's count is the pin.
- **The knife's `wsdam` is 3 (d1d3), not the dagger's 4**, and the
  unskilled P_KNIFE `weapon_dam_bonus` is -2 -- the pin arithmetic
  for a melee weapon hit is `base + bonuses + recalc` (the recalc
  arm `_hmon_hitmon_dmg_recalc` runs AFTER the 949-952 arm, C's
  order; it can ADD or SUBTRACT).  Budget the recalc when pinning a
  weapon-damage arm.
- **`PM_HEALER` / `PM_SAMURAI` live in `core.role`** (the role
  anchors), NOT `core.monst`; `core.monst` re-exports only the
  monster anchors.  `World.hero` is a read-only property (the hero
  is `w.actors["player"]`; `make_world(hero=...)` is the setter).
- **There is no `PM_GOLEM`**: the constants are `PM_IRON_GOLEM =
  259`, `PM_KOBOLD = 59`, `PM_XAN = 117` in `core/monst_defs.py`
  (`core.monst` re-exports from `monst_defs` / `monst_data`).  One
  empty grep is a fact -- stop after the first.

## Wave 270 (the wet towel + stagger verb) lessons

- **SeqRng returns the preset VERBATIM -- a width-blind rng MASKS a
  width mutation**: the iron-golem doubling changes the re-roll's
  WIDTH (`rnd(7)` vs `rnd(4)`), not the preset; a pin that only reads
  the returned value cannot see it.  The `TracingRng` (the Wave-263
  pattern, now living in
  `tests/test_uhitm270_towel_stagger_pins.py`) records every
  `(a, b)` draw width -- assert the width `(1, 7)` is the doubling's
  observable.  `randint(0, n-1)` is the 0-based house convention: C's
  `rn2(spe+1)` reads as `(0, spe)`.
- **A dry-a-towel message is a RETURN value, not a print**: C's
  `dry_a_towel(obj, -1, TRUE)` prints; the port's `weapon.dry_a_towel`
  returns the message (the no-I/O rule) -- the caller appends it as a
  MessageEvent.  Same shape as `wet_a_towel`.
- **The C `def` parameter is a Python keyword**: mondata.c's
  `locomotion(ptr, def)` / `stagger(ptr, def)` read as `dflt` in the
  port (the docstring says so).  `core/mondata.stagger` / `locomotion`
  are LIVE; future call sites: mhitm.c 1415, mhitu.c 2580, uhitm.c
  4398/4416.
- **A stale docstring SKIP row survives a re-grounded pin** (the
  Wave-269 `1825-1826` row): when a wave closes a row in its
  arithmetic, grep the span again in the NEXT wave's cleanup -- the
  pin re-grounded to the tree count masks the leftover.