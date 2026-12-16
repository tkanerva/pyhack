# Plan: the trap chain as an effect-yielding producer

**Status: LANDED.** The trap chain (`core/traps.py`) is the tree's
SECOND effect-yielding producer, on the protocol PLAN-MHITM-PURE.md
established. `check_traps`, `mintrap`, `_trigger_trap` and every
`TRAP_EFFECTS` entry are generators that yield intent batches;
`core.rules.run_effects` pumps each batch through `process_events` (the
choke points) before the producer resumes; the chain writes nothing.
Suite 2588 -> 2604 green.

## 1. The problem, measured

The mhitm plan's selection criterion (§1.2) is **the next decision is a
function of the last effect**. The trap chain passes it at the CALLER:

```
monmove.py (mmove's trapped head, C 1735-1744):
    head_events = mintrap(world, mon, rng)
    if not mon.alive:      return MMOVE_DIED, head_events
    if is_stuck(mon):      return MMOVE_NOTHING, head_events
```

`mintrap` mutated the world inline (the pit's `apply_damage` /
`apply_stuck`, the spiked pit's, the fire trap's `burnarmor`, the web's
`apply_stuck`, the sleeping gas's `put_to_sleep`, the teleport traps'
`teleport_to_floor`, the trap flags, the knowledge writers, the magical
blast's `delfloortrap`) and the caller then re-read `mon.alive` /
`is_stuck(mon)`.  It only worked because the effect happened to apply
inline.

The registry was also internally inconsistent: `traps.minstapetrify` had
already become an effect-yielding generator in Wave 84 (its caller is
`mthrowu.ohitmon`'s egg arm) while the rest of `TRAP_EFFECTS` still
mutated in place.

### 1.1 The writes (line numbers on `main` at `3902767`)

| line | write / call | what it changed |
|---|---|---|
| 84-110 | `apply_damage` / `apply_stuck` | pit + spiked-pit damage and stuck |
| 113-140 | `apply_damage` / `burnarmor` | fire trap |
| 143-170 | `apply_damage` | arrow / dart |
| 173 | `put_to_sleep` | sleeping gas |
| 177 | `teleport_to_floor` | teleport trap |
| 180-190 | `teleport_to_floor` | trap door |
| 193 | `apply_stuck` | web |
| 196-210 | `apply_damage` | rolling boulder |
| 48-80 | `scrolls.explode_generic` | the magical-trap blast (inline `process_events`) |
| 363 | `trap.triggered = True` | the trigger flag |
| 375-380 | `mon_learns_traps` / `mons_see_trap` | the two knowledge writers (C 3819-3820) |
| 361 / 411 | `delfloortrap` | the magical trap's `deltrap` |
| 421-424 | `trap.seen = True` | the seen flag |
| 552-553 | `trap.trap_type = PIT` / `mon.meating = 5` | mintrap's metallivorous munch |

### 1.2 Why the loop reads what it wrote

The caller's decision is a function of the applied effect (§1 above).
Inside `mintrap` the read is `mon.mdata` / `trap.trap_type` for the
metallivorous arm (before the trigger), and `check_traps`'s loop reads
`trap.triggered` / `trap.seen` on the next iteration.  The effects
themselves spend the rng (pit d6 / d12, boulder 4..20, the fire trap's
d6, the burnarmor's 5-way pick, the blast's `20 + d(3, 6)`) and the
appliers' death cascades spend more; the draw order is the batch order.

## 2. The design

The same protocol as PLAN-MHITM-PURE.md §4:

- the producer is a **generator function**; it yields `List[Event]`
  intent batches and reads the world after the send; it never writes;
- the driver is `core.rules.run_effects` (unchanged);
- the caller drives it at the place that needs the outcome
  (`_, events = run_effects(world, check_traps(world, actor_id, rng), rng)`).

### 2.1 The intents

Existing, reused as-is:

| intent | applier |
|---|---|
| `DamageEvent` | `apply_damage` (in `process_events`) |
| `StatusEvent(effect="stuck" / "sleep" / "teleport")` | the status setters |

New (in `core/events.py`, applied in `rules.process_events`):

| intent | fields | applier |
|---|---|---|
| `TrapTriggeredEvent` (was a pass-through event) | `trap_id`, `actor_id` | `apply_trap_triggered` -- `trap.triggered = True`; passed through |
| `TrapSeenEvent` (was a pass-through event) | `trap_id` | `apply_trap_seen` -- `trap.seen = True`; passed through |
| `TrapDestroyedEvent` | `trap_id` | `apply_trap_destroyed` -- `world.traps.pop` (C's deltrap); `[]` |
| `TrapChangeEvent` | `trap_id`, `trap_type` | `apply_trap_change` -- `trap.trap_type = ...` (C 3788); `[]` |
| `TrapKnowledgeEvent` | `trap_id`, `actor_id` | `apply_trap_knowledge` -- C 3819-3820's two writers (`mon_learns_traps` + `mons_see_trap`); `[]` |
| `BurnArmorEvent` | `target` | `apply_burn_armor` -- `worn.burnarmor` (C trap.c 88-160); returns its lines |
| `MeatingEvent` | `target`, `turns` | `apply_meating` -- `Monster.meating = ...` (C 3789); `[]` |

`StatusEvent` gained one field: `message: bool = True` (the intent's
message flag).  The pit / spiked-pit arms passed `message=False` to
`apply_stuck` (their own flavour line replaces the web's "is stuck in a
web!" line); the flag rides the INTENT to the setter, the concrete
`StatusEvent` keeps the default.

### 2.2 `scrolls.explode_generic` becomes a generator

The magical-trap arm (`traps._explode_generic`) delegated to
`scrolls.explode_generic`, which applied its `DamageEvent`s with inline
`process_events` inside the 3x3 walk (an L1 producer).  To keep the trap
chain pure the walk yields its batches:

- the "Boom!" line, each monster square's caught-in / resists lines and
  its `DamageEvent` are separate yields (the walk order is C's
  row-major one);
- the hero arm yields `_hero_blast_intents` (the caught-in line, the
  Invulnerable line, the bare `DamageEvent`); the old list-shaped
  `_hero_blast_injury` is a thin wrapper over the same intents (its
  other caller is `explode_monster`);
- the noise wake yields `_wake_nearto_intents` (the sleep-clear
  `StatusEvent`s); `_wake_nearto` is the list-shaped wrapper.

The two OTHER explode callers (`explode_fire` -- the scroll -- and
`explode_monster` -- the gas spore) stay L1 list producers: they are
the measured pass the earlier analysis named, and the scroll's `seffects`
paths are a larger family.  They may convert when something needs it.

### 2.3 Call sites

Eight `run_effects` drives (the old six-site shape: monmove x4, dogmove
x1, step x3):

| file | site |
|---|---|
| `monmove.mmove` | the trapped head (`mintrap`) -- the reaction reads |
| `monmove.mmove` | the shk / pri `xm == 1` postmov arm (`check_traps`) |
| `monmove.mmove` | the tengu teleport postmov arm (`check_traps`) |
| `monmove.mmove` | the walk tail's postmov (`check_traps`) |
| `dogmove.dog_move` | the move tail (`check_traps`) |
| `step._move` | the hero / monster step (`check_traps`) x3 |

## 3. The gate

`tests/test_traps_purity.py` is the enforcement (an AST scan of the
PRODUCER functions, not the whole module -- `core/traps.py` also owns
its data tables and the writer helpers a beam and the appliers call):

- every producer is a generator function and every `TRAP_EFFECTS` entry
  returns a generator;
- no producer assigns a Monster field or a Trap field;
- no producer calls a mutation choke point (`apply_damage`,
  `apply_stuck`, `put_to_sleep`, `teleport_to_floor`, `burnarmor`,
  `mon_learns_traps`, `mons_see_trap`, `delfloortrap`, `process_events`,
  `run_effects`);
- every `check_traps` / `mintrap` call in monmove / dogmove / step is
  the argument of a `run_effects(...)` call (a bare call would leave an
  undriven generator and the reaction read would go stale).

## 4. What NOT to do (unchanged from PLAN-MHITM-PURE.md)

- no generator inside an Event; the event list stays frozen data;
- no shadow simulation of damage;
- no callbacks;
- do not lift the drive to `step.py` (the L3 trampoline); the trap
  chain drives at its own call sites exactly like the mhitm sites do.

## 5. Verification

- whole-suite green (2588 -> 2604 at this wave), mypy 170 files, flake8
  / black clean;
- mutation checks (recorded in CHANGES.md): neuter `apply_trap_triggered`
  -> 8 pins red (including the one-shot double-damage regression); neuter
  the trapped head's `not mon.alive` arm -> exactly the new
  `test_mmove_trapped_monster_killed_by_its_trap_reports_died` red;
  restore the old `hero_hp` shadow projection in `mattacku` -> exactly
  the new live-read pin red (the same wave's cleanup, see CHANGES.md).
- the `SeqRng` draw pins hold: every effect's draw happens at the same
  position (the generated batch applies in list order).
