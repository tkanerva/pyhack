# Plan: split `Monster` before it grows further

**Status: LANDED (Phase 0, 1, 2 and 4; Phase 3 deferred by its own
"only if it grows" rule — the status block is 10 fields, not > 15).
Commits: `b5901dc` (Phase 0 + 1 — the shape ledger and the `Edog`
extra), `1713175` (Phase 2 + 4 — the `You` extra, the `you(mon)`
accessor and the bare-access guard).** This is the plan for the
split the Wave-82 analysis asked for: `core/types.py`'s `Monster` has
become a union god-object and the cost of deferring grows with every
wave.

**What the tree now carries:** `Monster.edog: Optional[Edog]` (Phase
1: the pet extra; `core.dogmove.edog(mon)` / `has_edog(mon)` are
C's EDOG / has_edog macros; allocated by `makemon`'s MM_EDOG and
`core.tame.tamedog`), `Monster.you: Optional[You]` (Phase 2: the hero
half; `core.types.you(mon)` is the `u.` accessor; allocated in
`core.worldgen._make_hero` and `conftest.make_hero` only), the
`conftest.make_monster` / `make_hero` keyword routing (`hungrytime=`
... build the `Edog`; `uhunger=` ... the `You`), and
`tests/test_monster_shape.py` (the frozen field lists for Monster,
Edog and You + the tokenizer scan that every hero-field read goes
through `you(...)`).

## 1. The problem, measured

`Monster` (core/types.py 1092-1420) is **~79 dataclass fields**. They
are four different things sharing one namespace:

| group | count | examples |
|---|---|---|
| the monster half (C `struct monst`) | ~26 | `mnum` `female` `mpeaceful` `malign` `mcan` `mspec_used` `mstrategy` `mgoal` `mundetected` `mtrapseen` `mtame` `weapon_check` `epri` `eshk` `in_shop` |
| the hero half (C `struct you`, `u.*`) | ~29 | `ulevel` `uexp` `urexp` `ulevelmax` `ulevelpeak` `ustr` `ucon` `udex` `uwis` `uint` `ucha` `uen` `uenmax` `uenpeak` `ueninc[30]` `uhpinc[30]` `uhunger` `uhs` `fainted` `umconf` `twoweap` `skills` `intrinsics` |
| the pet half (C `struct edog` + `mtame`) | 7 | `hungrytime` `mhpmax_penalty` `apport` `whistletime` `ogoal` `dropdist` `droptime` |
| the shape the whole port shares | ~17 | `id` `name` `pos` `hp` `max_hp` `ac` `alive` `is_hero` `lev` `mdata` `m_lev` `movement` `inventory` + the timers (`sleeping` `stuck` `poisoned` `confused` `blind` `hallucinating` `stunned` `mflee` `mfleetim` `meating`) |

Three things went wrong, in order:

1. **The edog extra was flattened onto `Monster` while `epri` / `eshk`
   got their own dataclasses.** Waves 78-82 each added one or two
   fields straight onto the class (`hungrytime`, `mhpmax_penalty`,
   `apport`, `whistletime`, `ogoal`, `dropdist`, `droptime`). C keeps
   those in `struct edog` behind the `EDOG(mon)` macro, allocated by
   `has_edog()` -- the port's `Epri` / `Eshk` already follow that
   pattern; the pet fields do not.
2. **Hero-only fields live on every monster.** A goblin carries
   `ulevel`, `ueninc[30]`, `uhpinc[30]`, `skills`, `uhunger` and 20
   more. Nothing stops a `monmove` helper from reading `mon.ulevel`
   (and `score_targ` does read a `ulevel` -- through the hero it was
   passed, but the type does not say so).
3. **The field comments are now a 300-line block** and several have
   gone stale in exactly the way documents do (see the doc-debt pass).

`is_hero: bool` is the only discriminator, so "this is the hero" is a
run-time check every caller has to remember.

## 2. Principles

- **C is the shape.** C already separates `struct monst`, `struct you`
  and the `mextra` extras (`mextra.h` 172-235: `epri`, `eshk`, `edog`,
  `emin`, `ebones`, `mgivenname`, `mcorpsenm`). We copy C's grouping
  and C's names; we do not invent a new taxonomy.
- **No behaviour change.** Each phase is a mechanical, reviewable
  rename + constructor change. No phase may touch a draw, a message, or
  a test expectation that is not a field path.
- **The type is the guard.** After the split, a hero-only read on a
  monster is an `AttributeError` at the first call, not a silent zero.
- **One commit per phase**, between feature waves (not inside one), and
  the whole suite green after each.

## 3. Phases

### Phase 0 — pin the shape (half a wave, now)

A test file `tests/test_monster_shape.py` that holds the *inventory*:

- the frozen list of field names per group (hero / pet / monster), read
  off `dataclasses.fields(Monster)`;
- a failure message that says "a field was added — put it in the right
  group and update this list", so the next wave cannot grow the class
  silently;
- a check that `conftest.make_monster`'s keywords cover every monster
  field (the fixtures build monsters by keyword, so a new field with no
  fixture path shows up here).

This is the cheap half: it makes the next wrong-shaped add a red test
instead of a review comment.

### Phase 1 — `Edog` (the edog extra; the smallest, freshest group)

- `@dataclass class Edog` in `core/types.py` with C's field names and
  defaults (`mextra.h` 172-184): `hungrytime` `mhpmax_penalty` `apport`
  `whistletime` `ogoal` `dropdist` `droptime` (the four C fields the
  port does not have yet -- `parentmid` `abuse` `revivals`
  `killed_by_u` -- stay absent; they land with their readers).
- `Monster.edog: Optional[Edog] = None`, exactly like `epri` / `eshk`.
- A tiny accessor pair in `core/dogmove.py` (where C's macros live):
  `edog(mon)` -> the struct, `has_edog(mon)` -> bool, matching
  `EDOG(mon)` / `has_edog(mon)`.
- Writer: `core.tame.initedog` allocates it (`mon.edog = Edog()`), the
  way `makemon` allocates `Epri` / `Eshk` (`MM_EPRI` / `MM_ESHK`).
- The mechanical rename: `mon.hungrytime` -> `mon.edog.hungrytime`
  (and the six others) in `core/dogmove.py`, `core/monmove.py`,
  `core/tame.py`, `core/types.py`'s comments, and the four pet test
  files (`test_dogmove.py`, `test_doghunger.py`, `test_apport.py`,
  `test_petmemory.py`, `test_petranged.py`, `test_dogeat.py`).
- `conftest.make_monster`: `hungrytime=` etc. stay as keywords and
  build the `Edog` (so the call sites keep reading the same).

Blast radius: ~7 files, no behaviour. **Do this one first** — it is the
group that is still being extended, so it is also the one that will
keep growing if it is left alone.

### Phase 2 — `You` (the hero half: C `struct you`)

- `@dataclass class You` with the hero fields: the XP block
  (`ulevel` `uexp` `urexp` `ulevelmax` `ulevelpeak` `uhpinc`
  `uen` `uenmax` `uenpeak` `ueninc`), the ability block (`ustr` `ucon`
  `udex` `uwis` `uint` `ucha`), `uhunger` `uhs` `fainted` `umconf`
  `twoweap` `skills` `intrinsics`.
- `Monster.you: Optional[You] = None` — allocated for the hero only
  (`worldgen`'s hero builder); `Monster.is_hero` stays (C has
  `u.umonst` and the `youmonst` identity; the port keeps the bool).
- Accessor: `you(mon)` in `core/types.py` (or a `hero_you(world)`
  helper) so a call site reads `you(mon).ulevel` and the reader knows
  what it is holding.
- The mechanical rename is the work: `core/experience.py`,
  `core/hunger.py`, `core/energy.py`, `core/weapon.py` (`Skills`),
  `core/props.py`, `core/rings.py`, `core/step.py`, `ui/console.py`
  and the tests. ~12 source files; the test churn is mechanical
  (`hero.ulevel` -> `hero.you.ulevel`).
- `conftest.make_world` / `make_hero` create the `You`; a fixture that
  pokes `hero.uexp` goes through it.

Blast radius: the biggest one, but it is a pure rename with a dataclass
in front of it. Recommended after Phase 1 has soaked a wave so the
`edog` pattern is proven.

### Phase 3 — the shared-status block (optional, later)

`sleeping` `stuck` `poisoned` `confused` `blind` `hallucinating`
`stunned` `mflee` `mfleetim` `meating` are the port's status counters.
C keeps `mflee` etc. on `monst` and the hero's `u.*` twins; the port
already unified them on `Monster` (one ticker, `rules.tick_actor`).
That unification is good — leave it. If the block grows past ~15
fields, group it as `Status` then, not before.

### Phase 4 — the enforcement

- `tests/test_monster_shape.py` pins the post-split shape.
- A grep test (or a small `tools/` check) that no module under `core/`
  mentions `\.ulevel|\.uexp|\.ustr|...` on a value it does not know is
  a hero — after Phase 2 this is free: the attribute does not exist on
  a monster, so the type checker and the suite enforce it.

## 4. What NOT to do

- **No inheritance** (`class Hero(Monster)`). The architecture says the
  hero is a monster with `is_hero=True`; `isinstance` branches would
  multiply the same way the field union did. Composition, as in C.
- **No ECS.** ARCHITECTURE.md's "if the matrix grows" note is not this
  — this is a union of *three C structs*, and C already tells us the
  boundary.
- **No property-shim layer.** A `@property` forwarding
  `mon.ulevel` -> `mon.you.ulevel` would leave the old call sites
  working and let the split rot. Do the rename; the compiler and the
  suite do the rest.
- **Not inside a feature wave.** A refactor that changes field paths
  and also changes behaviour makes a red test unreadable.

## 5. Ordering and cost

| phase | files | risk | recommended slot |
|---|---|---|---|
| 0 — shape test | 1 new test | none | now |
| 1 — `Edog` | ~7 | low, mechanical | the next documentation/cleanup round |
| 2 — `You` | ~12 + tests | medium (wide rename) | a dedicated wave of its own |
| 3 — status block | 0 | — | only if it grows |

The one thing that must not happen is more fields on `Monster`: the
next `PLAN-POLYMORPH` / `PLAN-SPLEV` work will want `cham` (polymorph
form), `ustuck` (swallow), `mtrack` (tracking) and a minion extra.
Every one of those belongs in an existing extra (`Epri`-style) or a
new one, **not** as the 80th field on `Monster`.  Phase 0 is what makes
that conversation happen before the commit rather than after it.
