# PLAN-DOG-PURE — the pet-hunger purity wave (Wave 88)

**Status: LANDED.**  `core/dogmove.py`'s `dog_hunger` / `dog_starve`
(src/dogmove.c 364-396 / 349-360) are effect-yielding generators — the
tree's LAST effect-yielding L1 producers.  The producer-conversion
analysis of the tree is now EXHAUSTED (the L3 trampoline stays
deliberately deferred, PLAN-MHITM-PURE.md §6).

## Why

The producer protocol (PLAN-MHITM-PURE.md, extended by
PLAN-TRAP-PURE.md / PLAN-ZAP-PURE.md / PLAN-EXPLODE-PURE.md) makes a
producer a GENERATOR that yields intent batches; the driver
`core.rules.run_effects` pumps each batch through `process_events`
(the choke points) BEFORE the producer resumes, so the producer reads
the APPLIED world and never writes it.  The hunger pair was the last
list-returning L1 producer: `dog_hunger` wrote `mon.confused`,
`mon.max_hp`, `mon.hp`, `ed.mhpmax_penalty` and `ed.hungrytime`
directly, and `dog_starve` called `apply_damage` inline.

## What landed

1. **`core/events.py`**: the new `EdogEvent(target, field, value)` —
   one write to the pet's hunger book (C: dogmove.c 368 / 374-375).
   `field` names `Edog.hungrytime` / `Edog.mhpmax_penalty`, OR
   `Monster.max_hp` (the halving's `mtmp->mhpmax` write rides the same
   intent so the producer never writes; the edog debt is the
   `max_hp`'s shadow).
2. **`core/rules.py`**: `apply_edog` (the writer; the edog fields
   assert the pet extra exists — C's `edog` parameter cannot be NULL)
   + its `process_events` arm.
3. **`core/dogmove.py`**: `dog_hunger` / `dog_starve` are generators.
   The intent set: `EdogEvent` (the clock / penalty / mhpmax writes),
   the REUSED `StatusEvent(effect="confusion", duration=1,
   message=False)` (C's bare `mconf = 1` through `apply_confusion` —
   the setter speaks NOTHING on a >0 duration) and `DamageEvent` (the
   hp clamp — a DamageEvent of the overshoot, the driver's apply
   clamps to 0 — and the `mondied` forced kill of `dog_starve`).
   The halving arm yields mconf + penalty + mhpmax as ONE batch (C's
   order), then reads the APPLIED `mon.max_hp` for the clamp and the
   APPLIED `mon.alive` for the DEADMONSTER re-read — C's shape.
   `dog_starve` `yield from`s its message batch and its kill batch.
4. **The entry point drives**: `dog_move`'s head (C 1011-1014) runs
   `run_effects(world, dog_hunger(world, mon), rng)`; the alive
   re-read is unchanged (C's TRUE-on-starvation return has no port
   counterpart — the death is read through `mon.alive`).
5. **The gate**: `tests/test_dogpurity.py` (the AST scan: both
   producers are generators, write no Monster / Item field and call no
   mutation choke point; `dog_move` drives `dog_hunger` with
   `run_effects`).  The six direct calls of `tests/test_doghunger.py`
   go through a `_hunger` driver helper (the protocol's shape).

## Behaviour changes (all deliberate)

- **C 388's `stop_occupation()` became a NAMED SKIP**: the call
  WRITES `world.occupation` (a mutation), and a producer may not
  write; no port pin ever carried an occupation into the halving arm
  and C's observable here is only the "You stop eating." line, which
  the port's occupation framework prints on ITS own tick.  An
  occupation-interrupt intent is a later wave's item.
- **The hp clamp is now applied damage** (a DamageEvent of the
  overshoot): the end state is identical (hp == max_hp, or dead with
  the clamp to 0), but a clamp that KILLS now runs the death hook
  through the applied damage (C's clamp cannot kill; a pet already at
  0 hp is `DEADMONSTER` before the clamp in C, so the arms never
  overlap in either tree).

## Draw discipline

`dog_hunger` / `dog_starve` / the eat bookkeeping stay DRAW-FREE
(C draws nothing between 364-396 / 349-360 / 230-250); the tests keep
the empty-SeqRng tripwire.  No pinned `SeqRng` budget moved; the
whole suite went green across the conversion (the only test edits are
the six direct calls -> the `_hunger` driver).

## Verification

- Suite 2633 -> 2637 green (the 4 gate tests of test_dogpurity.py;
  the count delta is the new file, the existing pins re-ground only
  in call shape); mypy 175 files, flake8, black clean.
- Mutation checks (each restored, re-verified): `apply_edog`
  neutered -> 3 pins red (the halving pin, the clock-reset pin, the
  walk pin — the max_hp half AND the edog half are both pinned); the
  hp clamp dropped -> exactly the clamp pin red; the `dog_move` drive
  replaced by an undriven `list(...)` -> the MMOVE_DIED pin (the
  empty-SeqRng tripwire — the walk ran on unhalved state) + the walk
  pin + the gate's bare-call pin red.