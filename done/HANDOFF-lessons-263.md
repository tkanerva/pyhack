# Wave 263 lesson block (archived by Wave 266)

The Wave-263 status block is summarized in CHANGES.md (that wave is
DONE -- the throw-driver recovery, the step.py double-apply fix and
the `_thitmonst` event merge are all landed and pinned).  The lessons
that still bind:

- **A DRIVER's output is ALREADY APPLIED -- never wrap it in
  `process_events` again.**  The Wave-262 conversion made `dothrow` /
  `dofire` drivers that pump through `run_effects` themselves; step
  still wrapped them and every DamageEvent landed twice.  The rule:
  when a function becomes a driver, EVERY caller that used to feed it
  through a choke point must drop the choke point (the use_wand /
  uhitm precedent).  The tracer (a `Tracer` rng that logs every
  `(a, b, value)` draw) is the cheap way to find these: the log shows
  the exact draw order AND the applied hp.
- **A generator's RETURN value is invisible to the driver unless the
  driver merges it.**  `_thitmonst`'s vanish arm appends the wake +
  line to its scratch and RETURNS the pair; the pump replaced the
  yielded wake with `[]` and the returned half was dropped.  The fix:
  `return applied + list(_gen_ret[0]), _gen_ret[1]` -- the returned
  events ride the tail.  (The standing Wave-262 rule -- "yield every
  intent batch" -- is the better shape; the merge is the recovery for
  the arms that return instead.)
- **The woken-adjacent-monster pin shape**: when a thrown hit WAKES a
  target that is ALREADY adjacent (the hero threw from the next
  square), the monster phase runs mattacku (to-hit rnd(20+i) + the
  damage die) BEFORE the end-of-turn refill ration -- the presets are
  dieroll, damage die, exercise die, mattacku to-hit, mattacku damage,
  refill ration (SIX draws for the choke-point pin).
- **The volley's final damage amounts carry the hero's combat
  bonuses** (dbon(STR 12) + weapon_dam_bonus): a preset damage die of
  4 lands as 6.  Read the APPLIED amount, not the die.
- **The `alive_before` snapshot removal is MASKED in the single-monster
  fixture** (the goblin dies THIS shot, so the snapshot and the
  whole-world scan agree) -- a masked mutation needs a SECOND monster
  that was already dead before the volley; recorded as a fact, not
  chased (the abort's own removal IS caught).