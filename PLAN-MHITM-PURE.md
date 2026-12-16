# Plan: the mon-vs-mon loop as an effect-yielding producer

**Status: LANDED — all phases.** Phases 0-3 and 5 landed in one wave
(suite 2565 -> 2586 green): the `_mdamagem_events` collector is gone
(phase 0), the intent events / appliers / driver exist (`core.events`,
`core.rules.run_effects`; phase 1), `mdisplacem` (phase 2) and the
`mattackm` melee loop + its helpers (phase 3) are generators driven by
`run_effects` at the six call sites, and `tests/test_mhitm_purity.py`
is the gate (phase 5 -- with the two phase-4 names, `breamm` /
`spitmm`, as the named `REMAINDER`).

Phase 4 (the ranged arms) landed in the next wave (suite 2586 -> 2588
green): `breamm` / `breamu`, `spitmm` / `spitmu`, `m_throw`, `ohitmon`,
`monshoot`, `thrwmu` and `return_from_mtoss` (plus
`traps.minstapetrify` and `mhitu.mattacku`) are effect-yielding
generators; `mattackm`'s two ranged arms delegate with `yield from`
(after flushing the scratch batch, so the stream order is the old
append order).  The new intents: `CooldownEvent` (the `mspec_used`
write; the applier `core.rules.apply_cooldown`) and the reused
`StatusEvent(effect="wake")` (ohitmon's C 382 wake),
`MonsterStoneEvent` (the egg arm through `minstapetrify`).  The one
remaining write of the arm: the item-movement channel (the venom's
`mksobj` / `delobj`, freeinv / splitobj / place_object / stackobj /
addinv / setuwep) — named in the mthrowu docstring.  The gate's
`REMAINDER` ledger is retired: its two tests now assert the ranged arms
are delegated with `yield from` and that `breamm` / `spitmm` are
generator functions.  Stream changes: the breath's line + beam intents
now ride the caller's stream (the old direct process_events inside
breamm dropped them), and ohitmon's non-lethal `DamageEvent` is now
exposed (the sanctioned §4.4 change, same as phase 3's mhitm hit);
`minstapetrify`'s "turns to stone." line is now part of its yielded
batch.

This is the plan for the one
producer in the tree that still applied its own effects: the
`core/mhitm.py` loop (`mattackm`, `mdisplacem` and their helpers).
The question it answers is whether `mattackm` can become a
non-mutating function, and whether the answer is "a generator embedded
in an Event that `step.py` unwraps".

Short answer: **the generator is right, the Event is wrong.** The
producer becomes a *generator* (`Generator[List[Event], List[Event],
int]`), it is **returned** (not wrapped in an Event), and a new driver
`rules.run_effects(world, gen, rng)` applies each batch it yields
through the existing choke points (`process_events`).  The drive
cannot sit in `step.py` without turning `mmove` / `_monster_turn` into
generators too — see §3.

## 1. The problem, measured

`core/mhitm.py` is the only "producer" that writes.  Its docstring says
so and gives the reason:

> the loop APPLIES its damage as it goes -- C's loop MUST react to a
> death mid-sequence (its `res[i] & DEF_DIED` / `AGR_DIED` early exits
> and the return-attack gate of `m_move_aggress` both read the live
> monster state), so the producer-defer pattern of mhitu (events out,
> process later) does NOT fit here.

### 1.1 The writes (line numbers on `main` at `90a1c74`)

| line | write / call | what it changes |
|---|---|---|
| 407, 431 | `_mdamagem_events.append` / `.extend` | a **module-level** collector list (the only global side channel in the module) |
| 410 | `monstone(world, magr, rng)` | mdamagem stoning head: pack → statue/rock + kill |
| 419 | `apply_damage(world, mdef.id, damage, …)` | the hit's damage (mdef hp / alive + death effects) |
| 573 | `apply_damage(world, magr.id, magr.hp, …)` | `_explmm`'s self-kill |
| 622-624 | `mdef.mundetected = False; mdef.sleeping = 0; mdef.stuck = 0` | mdisplacem's reveal + wake + unstick |
| 643 | `monstone(world, magr, rng)` | mdisplacem's stoning head |
| 650-651 | `magr.pos = (tx, ty); mdef.pos = (fx, fy)` | the displacement swap |
| 688-775 | `monstone` body: `mdef.stuck = 0`, `freeinv`, `flooreffects`, `mkcorpstat`, `add_to_container`, `place_object`, `mksobj_at`, `stackobj`, `apply_damage` | the statue / rock + the kill |
| 860 | `erode_armor(world, magr, ERODE_CORRODE, rng)` | passivemm acid splash (item `oeroded` / destroy) |
| 912 | `apply_damage(world, magr.id, tmp, …)` | passivemm's assess_dmg |
| 984 | `mdef.mundetected = False` | gazemm |
| 1155 | `mdef.sleeping = 0` | the confused/helpless defender's +4 wake (C 322-325) |
| 1159 | `mdef.mundetected = False` | the reveal (C 327-351) |
| 1197-1198 | `magr.weapon_check = NEED_HTH_WEAPON`; `mon_wield_item(world, magr)` | the AT_WEAP wield gate (C 406-411) |
| 1251 | `breamm(…)` | the AT_BREA arm (applies through `dobuzz`) |
| 1276 | `spitmm(…)` | the AT_SPIT arm (`mksobj` / `delobj`, `m_throw` → `ohitmon` → `apply_damage`) |

Plus the out-parameter: `mdisplacem(…, events: List[Event])` fills the
caller's list (it does not return events).

And the module-level `_mdamagem_events` is **not needed at all**: all
four callers of `_mdamagem` (`_hitmm` 506, `_explmm` 568, `_gazemm`
993, `_gulpmm` 1083) already carry the `events` list that `mattackm`
returns.  It could take `events` and append, exactly like every other
helper.  That is a free, independent win (Phase 0).

### 1.2 Why the loop reads what it wrote

The loop is only "impure" because the next iteration's decision is a
function of the last iteration's effect:

- `mattackm` 1170-1173: `if i > 0 and (world.monster_at(mdef.pos) is
  not mdef or not magr.alive or not mdef.alive): continue`;
- 1298-1305: the six early exits — `DEF_DIED`, `AGR_DIED`,
  `AGR_DONE` / `_helpless(magr)`, `not mdef.alive`;
- 428-432 (`_mdamagem`): `if not mdef.alive: return M_ATTK_DEF_DIED`;
- 572-577 (`_explmm`): the self-kill, then `mdef.alive` re-read;
- 921-922 (`_passivemm`): `if not magr.alive: return … AGR_DIED`;
- 1084 (`_gulpmm`): `status & (AGR_DIED | DEF_DIED)`;
- 1258-1261 / 1281-1284 (the brea / spit arms): the death re-reads.

### 1.3 Who consumes the result synchronously

The `M_ATTK_*` bits are read by the caller **immediately**:

- `monmove.m_move_aggress` 2208 / 2230 (`MMOVE_DIED`; the return-attack
  gate `(mstatus & (HIT | DEF_DIED)) == HIT`);
- `monmove.mmove` 2054 (the ALLOW_MDISP arm: `MMOVE_DIED` / `MMOVE_MOVED`
  / `MMOVE_DONE`);
- `dogmove.pet_ranged_attk` 483 / 498;
- `dogmove.dog_move` 1190 / 1209 (ALLOW_M) and 1222 (ALLOW_MDISP).

So no caller can defer the attack's *outcome* to `step`.

## 2. What "pure" can mean here

Three levels, in the order a wave would land them:

| level | meaning | how |
|---|---|---|
| L0 (today) | direct field writes + `apply_damage` | what `mhitm.py` does now |
| L1 | every write is an **intent Event** applied by a choke point, but the apply still runs inside the producer | `process_events(world, batch, rng)` called inline |
| L2 | the producer **does not mutate**: it yields intent batches and the driver applies them before it resumes | the generator of §4 |
| L3 | the drive itself is lifted to `step.py` | requires `mmove` + `_monster_turn` to become generators too (§3) |

**A plain `List[Event]` cannot reach L2.**  A list is computed in full
before anything is applied; the loop above is a *decision procedure*
whose next step depends on the applied effect.  The alternatives are:

- **shadow-simulate** the damage (track hp locally, predict the death):
  rejected — it duplicates `apply_damage`'s death cascade
  (`monster_death_effects` → `explode_monster` → `apply_damage`, kill
  XP, resist reads) and would drift the moment either side changes;
- **defer** (emit every slot blindly): rejected — that is the mhitu
  trade-off, and here the early exits are load-bearing (a dead defender
  must not be hit three more times; `m_move_aggress` gates on the bits);
- **lazy**: a generator.  The tree already has exactly this idiom —
  `core/occupation.py`'s generator protocol (state in the frame, each
  `send` resumes) and `lock.py` / `hunger.py`.

## 3. The generator question: an Event that carries a generator?

The intuition (a Python generator as the continuation) is right and is
the recommended shape.  The packaging (put it **inside an Event**) is
not, for four concrete reasons:

1. **`Event` is frozen data and the public contract.**  `events.py`'s
   docstring: "events ... returned as plain data"; `ARCHITECTURE.md`:
   "Events are frozen dataclasses. The UI renders `MessageEvent`s;
   tests assert on the whole event list" and "a recorded
   `(Command, [Event])` sequence *is* a replay".  A generator is
   mutable, single-use, non-serialisable control flow — the list would
   stop being data.
2. **The unwrap point is not `step.py`.**  `m_move_aggress` needs
   `mstatus` before it can do anything else (return `MMOVE_DIED`; gate
   the return attack).  By the time `step` sees the returned list the
   decision has been made.  "Unwrap at step" only works if the
   *decision* also moves into the continuation, i.e. if `mmove` and
   `_monster_turn` become generators (the L3 trampoline) — a separate
   wave, not this plan.
3. **Ordering.**  An Event that is a *program* must run exactly where
   it sits in the list, strictly left to right.  `events += …`,
   `_msgs(events)` filters, the UI loop, a future replay — all of them
   would have to know to *execute* rather than *consume* it.
4. **Leaks.**  Any early return or exception between the producer and
   the unwrapper leaves a live, undriven generator in the list.

So: **the producer returns the generator**; the driver drives it at the
place that needs the value (the caller in `monmove` / `dogmove`), and
what the caller hands upward is the flat list of applied events — the
same list shape as today.

## 4. The design

### 4.1 Protocol

The same shape as an occupation generator, but per call instead of
per turn:

```python
# core/events.py -- the alias, next to the Event dataclasses
Effect = List[Event]
# a producer: yields intent batches, receives the applied events,
# returns its result value (the M_ATTK_* bits, an int)
```

- the producer is a **generator function**;
- it **yields** a `List[Event]` of *new* intents (messages + the
  state-changing intents of §4.3);
- the driver applies the batch and **sends back** the applied concrete
  events (`applied = yield batch`);
- after the send the producer resumes and may **read `world`** — the
  effect is applied; it must never **write** `world`;
- the producer's **return value** (`return res` → `StopIteration.value`)
  is the result bits.

### 4.2 The driver

One function in `core/rules.py`, next to `process_events`:

```python
def run_effects(world, gen, rng):
    """Drive an effect-yielding producer (the mhitm generator protocol).

    Every yielded batch goes through process_events (the choke points)
    before the producer resumes; the returned list is the applied
    stream in yield order.  Returns (producer_return_value, events)."""
    out: List[Event] = []
    try:
        batch = next(gen)                      # prime
        while True:
            applied = process_events(world, batch, rng)
            out += applied
            batch = gen.send(applied)
    except StopIteration as stop:
        return stop.value, out
    finally:
        gen.close()
```

This is the *only* new mutator: `process_events` already is the one
choke point for `DamageEvent` / `StatusEvent` / `DiscoveryEvent`; the
new intents of §4.3 are routed there beside them.

### 4.3 The intent events and their choke points

Existing, reused as-is:

| intent | applier |
|---|---|
| `DamageEvent` | `apply_damage` (already in `process_events`) |
| `StatusEvent(effect="wake")` | `sleeping = 0` (exists — `_apply_status_event` 629) |
| `StatusEvent(effect="unstick")` | `stuck = 0` (exists — 637) |

New (all in `core/events.py`, all applied in `rules.process_events` or
`_apply_status_event`):

| intent | fields | choke point |
|---|---|---|
| `StatusEvent(effect="reveal")` | `target` | `mundetected = False` — one new branch in `_apply_status_event` |
| `MonsterStoneEvent` | `target: str` | `apply_monstone(world, target, rng)` — the `monstone` body, moved here; **returns `[]`** so the message stream stays exactly what it is today (the forced kill's `apply_damage` events are dropped today, 775) |
| `ErodeArmorEvent` | `target: str`, `kind: int` (the `ERODE_*` code) | `apply_erode_armor` → `worn.erode_armor` |
| `DisplaceEvent` | `actor: str`, `other: str` | the two `pos` assignments (`mdisplacem` 246-257) |
| `WieldEvent` | `target: str`, `item_id: Optional[str]`, `weapon_check: int` | `mon_wield_item` split into a pure decision (`select_hwep` / `select_rwep` + the weapon_check state, already reads) and an applier (`wield.setuwep` + the `weapon_check` write) |

`monstone` also moves out of `mhitm.py` to the choke-point home: it has
three callers (`mhitm` ×2, `traps.py` 575, `monmove.py` 1071) and two of
them are mutating paths that can call
`process_events(world, [MonsterStoneEvent(mon.id)], rng)` instead —
dropping `from .mhitm import monstone` from both.

Two things are deliberately **not** eventified in the first pass: the
two ranged arms.  `breamm` (mthrowu 674) and `spitmm` (589) apply
through `dobuzz` / `m_throw` → `ohitmon` → `apply_damage`; they are a
producer chain of their own (Phase 4).

### 4.4 The ordering / rng contract

The driver calls `process_events` **at the yield point**, so every
draw the applier makes (`monster_death_effects`' dice, `monstone`'s
statue lottery and `mkcorpstat` fixup, `erode_armor`'s rolls) happens
at the same position in the sequence as today — the `SeqRng` pins hold.

The order inside a batch is the list order; `process_events` applies
in list order.  `_flush`-style helper:

```python
def _apply_now(events: List[Event]):
    """Yield the pending intents; the driver applies them and resumes."""
    batch = list(events)
    events.clear()
    yield batch
```

lets the helpers keep taking an `events: List[Event]` and stay
unchanged except for a `yield from _apply_now(events)` (or `yield from
_helper(...)`) before each state-dependent read:

```python
def _mdamagem(world, magr, mdef, mattk, mwep, dieroll, rng, events):
    damage = _dice(rng, mattk.damn, mattk.damd)
    ...
    if <stoning head>:
        if _gv_vis(world, magr, mdef):
            events.append(MessageEvent(f"{_monnam(magr)} turns to stone!"))
        events.append(MonsterStoneEvent(target=magr.id))
        yield from _apply_now(events)
        return M_ATTK_AGR_DIED
    if damage <= 0:
        return M_ATTK_HIT
    events.append(DamageEvent(target=mdef.id, amount=damage,
                              damage_type=adtyp_to_damage(mattk.adtyp),
                              source=magr.id))
    yield from _apply_now(events)
    if not mdef.alive:                          # the applied state is visible
        return M_ATTK_DEF_DIED
    return M_ATTK_HIT
```

and the callers become `res[i] = yield from _hitmm(...)` etc.
`mattackm` itself ends with `return (M_ATTK_HIT if struck else
M_ATTK_MISS)` exactly as today.

A visible consequence worth stating up front: because the driver
accumulates the applied stream, a **non-lethal** mon-vs-mon hit now
puts its `DamageEvent` in the returned list (today `_mdamagem` drops
it, 419-432).  That matches what `uhitm` / `mhitu` already produce for
the hero paths, and nothing renders a `DamageEvent`.  If a byte-exact
list is wanted instead, the generator can do `applied = yield batch`
and keep only what it wants — say so in the commit message either way.

### 4.5 The call sites

After the change the public producer is a generator:

```python
mstatus, atk_events = rules.run_effects(world, mhitm.mattackm(world, mon, mtmp2, rng), rng)
mstatus, ev         = rules.run_effects(world, mhitm.mdisplacem(world, mon, other, False, rng), rng)
```

Six call sites (the four files of §1.3) and the ~45 direct calls in
`tests/test_mhitm.py` (one test helper: `_attack(w, a, b, rng)`).
`run_effects` returning `(value, events)` keeps the existing
`(status, events)` destructuring shape at every site.

## 5. Phases

### Phase 0 — the collector + the pins (half a wave, no new concepts)

- `_mdamagem(world, magr, mdef, mattk, mwep, dieroll, rng, events)`:
  append to `events` (every caller already has it); delete
  `_mdamagem_events` and the drain at 1290-1291.
- `tests/test_mhitm.py` pins that are missing today (they are the
  contract every later phase must keep):
  - **the loop stops at a death**: a NATTK ≥ 2 attacker vs a 1-hp
    defender — a `SeqRng` holding *exactly* slot 0's draws (an
    exhausted `SeqRng` raises `IndexError`), one hit line, `DEF_DIED`;
  - the same for the `AGR_DIED` mid-loop exit (already partly covered
    by the stoning / passive tests);
  - the **event-kind stream** for: a non-lethal hit (today: no
    `DamageEvent`), a lethal hit (`DamageEvent` + `DeathEvent` + the
    ☠️ line), a stoning (today: no death line), a displacement.

### Phase 1 — the protocol, the driver, the appliers (no behaviour change)

- `core/events.py`: the new intent dataclasses of §4.3 (not wired
  yet), the `Effect` alias, the protocol in the module docstring.
- `core/rules.py`: `run_effects`; the new `_apply_status_event`
  branches (`reveal`) and the new appliers (`apply_monstone` — moved
  from `mhitm`, `apply_erode_armor`, `apply_displace`, `apply_wield`).
- `tests/test_effects.py`: the driver unit tests — a toy generator
  yielding a `DamageEvent` sees the hit applied *before* it resumes;
  the return value comes through; the emitted list is the applied
  stream; a raising producer closes cleanly.
- Re-route the two non-mhitm `monstone` callers (`traps.py`,
  `monmove.py`) through `process_events` (their own paths are already
  mutating producers — this is a one-line shape change each).

### Phase 2 — `mdisplacem` (the smallest conversion; proves the pattern)

- `mdisplacem` → generator returning the `M_ATTK_*` bits; the
  `events` out-parameter goes away; the writes become
  `StatusEvent(reveal/wake/unstick)`, `MonsterStoneEvent`,
  `DisplaceEvent`.
- the two call sites (`monmove.mmove` 2054, `dogmove.dog_move` 1222)
  and the tests drive with `run_effects`.
- the ordering trap to watch: the "moves X out of Y way!" line reads
  `can_see` at the **post-swap** positions (650-660) — flush the
  `DisplaceEvent`, then compute the line, exactly C's order.

### Phase 3 — `mattackm`'s melee loop (the main wave)

- `_mdamagem`, `_hitmm`, `_melee_arm`, `_explmm`, `_gazemm`, `_gulpmm`,
  `_passivemm` → generators (`yield from`); `mattackm` → generator
  returning the bits.
- the in-loop writes become intents: the +4 wake (1155), the reveal
  (1159), the wield gate (1197-1198), the damage / stone of §4.3.
- the four call sites of §1.3 drive with `run_effects`; the tests go
  through one `_attack()` helper.
- `_mdamagem`'s non-death `DamageEvent` decision (see §4.4) lands
  here; pin the chosen stream in the same commit.

### Phase 4 — the ranged arms

- `breamm` / `spitmm` → generators (they already build intent lists —
  `dobuzz` returns intents); `ohitmon`'s inline `apply_damage`
  (mthrowu 542) and `m_throw` become `yield` sites.
- its two mhitm call sites become `yield from breamm(...)` /
  `yield from spitmm(...)`; the hero-target callers (`breamu`,
  `spitmu`, `thrwmu`) drive the same way.
- the `mksobj` / `delobj` of the venom item is a registry write: either
  an intent (a `CreateItemEvent`) or, as today, left as the one
  remaining write of this arm, named.

### Phase 5 — the enforcement + docs

- `tests/test_mhitm_purity.py`: the gate that Phase 1-4 make pass —
  a tokenizer/AST scan of `core/mhitm.py` that there is **no
  assignment to a `Monster` field** (the frozen lists live in
  `tests/test_monster_shape.py`) and **no call to `apply_damage` /
  `monstone` / `erode_armor` / `mon_wield_item` / `process_events`**
  (the `test_monster_shape` scan is the house shape), plus "no
  module-level mutable globals".
- module docstrings (`mhitm`, `rules`, `events`), ARCHITECTURE.md's
  `step` diagram if it mentions the mhitm contract, CHANGES entry.

## 6. What NOT to do

- **No generator inside an Event** (§3).  If a continuation is needed
  it is the producer's return value; the event list stays data.
- **No shadow simulation** of the damage (§2) — the death cascade is
  real code in `apply_damage`.
- **No callbacks** (`apply=fn` parameters): the tree's stated porting
  rule is to avoid C's callback style; a generator is its inversion.
- **Do not lift the drive to `step.py` in this plan.**  That is the
  L3 trampoline and needs `mmove` / `_monster_turn` generator-aware —
  its own wave, only if the pattern proves out.
- **Do not change a message or a draw** in Phases 1-3; the only
  sanctioned stream change is the §4.4 `DamageEvent`, and only if the
  Phase 0 pins are updated in the same commit.

## 7. Ordering and cost

| phase | files | risk | slot |
|---|---|---|---|
| 0 — collector + pins | `mhitm.py`, `tests/test_mhitm.py` | none | now |
| 1 — protocol + driver + appliers | `events.py`, `rules.py`, `traps.py`, `monmove.py`, new test | low | after 0 |
| 2 — `mdisplacem` | `mhitm.py`, `monmove.py`, `dogmove.py`, tests | low | with 1 or next |
| 3 — the melee loop | `mhitm.py`, `monmove.py`, `dogmove.py`, tests | medium (the loop) | its own wave |
| 4 — the ranged arms | `mthrowu.py`, `mhitm.py`, tests | medium | separate wave |
| 5 — enforcement + docs | tests + docs | none | with 3/4 |

Phase 0 and Phase 1 are independently shippable; 2 proves the pattern
before the big one; 4 can wait indefinitely without blocking 3.

## 8. Verification

- whole suite green after each phase (2565 on `main` at `90a1c74`);
  `mypy` (167 files) + flake8 + black clean;
- the Phase 0 pins are the regression net — run the whole
  `tests/test_mhitm.py` keyword for the mutation checks, per the
  house rule; neuter the new `reveal` applier / the `DEF_DIED` early
  exit and confirm exactly the pin turns red;
- the `SeqRng` draw pins are the ordering guard: if a yield point
  moves an `apply_damage` (or a `monstone`) draw, a preset stream
  fails.
