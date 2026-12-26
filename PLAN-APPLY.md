# PLAN-APPLY.md — the apply family (`apply.c` + `dig.c`)

Status: **COMPLETE (Wave 279)** — all phases landed: A (the hole
machine), B (the `dig()` occupation + `use_pick_axe` / `use_pick_axe2`
+ `doapply` wiring), C (the dig tails: `liquid_flow` / `dig_up_grave`
/ `mdig_tunnel` / `bury_an_obj` / `bury_objs` / `unearth_objs` /
`bury_you` heads), D (tin + lighting), E (the rest of `doapply`:
22 message-head arms, the saddle / crystal-ball delegations) and F
(the closure sweep: `may_dig` + the monmove `mdig_tunnel` gate, the
`dig` token down to its one `m_digweapon_check` row).  Suite 5286
passed / 64 skipped; ledger 1701 rows / 432 tokens.

(Phase 0, Wave 277: the serial substrate gate — lanes A and B branched.)
Phase 0 (the serial substrate gate) is merged: `core/apply.py`'s
`doapply` skeleton (the verified head, the lock-tool route live,
38 ledger rows for the unlanded classes), `You.digging`
(`svc.context.digging`, context.h 31-37 — C has no `u.utool` /
`digting`), `is_pick_axe` wired into `core/dogmove`, the eight new
ledger tokens. Suite 5243 passed / 64 skipped; ledger 1699 rows /
421 tokens. Phases A/B/D/E run in parallel per §7 from here;
phase F stays last.
Format follows PLAN-KICK / PLAN-THROW / PLAN-SEARCH: phases, each
phase its own wave, C spans verified against the symbol index
(`nethack_index/symbols/apply.c.json`, `.../dig.c.json`) before any
code is written.

**This plan is DESIGNED FOR PARALLEL EXECUTION across two work
trees.** See §7 for the lane rules; every phase below names its
files, ledger tokens and dependency edges so two sessions can work
without meeting until merge time. The dependency graph is the only
serial constraint; everything else is free to run in parallel.

## 1. Why

Two ledger facts make this a family, not a pick:

1. `core/lock.py:82` — `SKIP: apply.c 4244-4309 — needs
   apply-branches — the rest of doapply() (lands with its own plan)`.
   Today `ApplyCommand` routes lockpicks / skeleton keys / credit
   cards only; every other tool apply in C's `doapply()` dispatcher is
   absent.
2. The `dig` token is a LIVE dependency of already-landed code:
   `core/monmove.py` (the `can_tunnel` needspick gate,
   `m_digweapon_check`, the ALLOW_DIG arm of mon_allowflags, the
   may_passwall / treeok rockok gate, the peaceful shop / temple dig
   avoidance — rows at monmove.c 1913-1916, 1992-1993 and mon.c
   2101-2102, 2217-2226) and `core/traps.py` (dig.c 918-921, the
   `dighole` magical-trap blast caller, POLY_TRAP included).
   `dig.c` has NO module at all (PLAN-SKELETON group 11: PARTIAL).

C's `doapply()` is the tool dispatcher; its largest arm — the pick-axe
— is `dig.c`'s `use_pick_axe` / `use_pick_axe2`. The family is
therefore `apply.c` (the dispatcher + the non-pick arms) plus `dig.c`
(the pick arm, whole).

## 2. Shared substrate contract (LANDS FIRST — phase 0, serial gate)

Phase 0 lands the shared data the parallel lanes import. It is the
ONLY serial phase: no lane branch may start until phase 0 is merged.
Its contents are fixed here so the contract does not move afterwards:

- **`core/apply.py`** — the dispatcher SKELETON only:
  `doapply(world, obj, dx, dy, rng)` as a producer with the C
  tool-class ladder (`TIN_CAN` / `EXPensive CAMERA` / ... refusals
  and the class dispatch), every not-yet-landed class routed to a
  named `SKIP: apply.c <span> — needs <token>` row. The skeleton's
  signature and event shape are FINAL at phase 0.
- **`World.digting` / `You.utool`** fields on `core/types.py` (the C
  `u.utool` multi-turn tool state — C's `doing` flag rides on it).
- **`tools.PICK_AXE` detection**: the pick-axe / mattock /
 _axe classification helper (`is_pick_axe`), reusing the existing
  `core.objects` oclass machinery; `dogmove.py`'s
  "keep this digging tool" arm (C dogmove.c 86) becomes its first
  non-dig caller.
- **New ledger tokens** added to `KNOWN_NEED_TOKENS` in
  `tools/list_skips.py`: `apply-branches` (exists), `dig` (exists),
  `tin-can-opener`, `camera`, `leash`, `bless-removal`,
  `horn-of-frearity`... — the FINAL token list is pinned by phase 0
  (one commit, `tools/list_skips.py` + the oracle test only).
- **The phase-0 pins**: `tests/test_apply0_skeleton.py` (the
  dispatcher refuses an unlanded class with C's line; the utool
  state round-trips through events).

Nothing else in `core/apply.py` or `core/dig.py` exists at phase 0.

## 3. The phases

Effort: S ≈ small wave, M ≈ normal, L ≈ 2-3 waves. Lane column says
which parallel lane may run it (see §7).

| Phase | Module | C file (fn count) | Entry points | Depends on | Lane |
|---|---|---|---|---|---|
| 0 | `core/apply.py` (skeleton), types, tokens | apply.c (dispatcher head) | `doapply` skeleton, `utool` state, `is_pick_axe` | — | serial |
| A | `core/dig.py` (data + core) | dig.c (38 fn, part 1) | `dig`, `dig_check`, `digactualhole`, `dighole`, `holetime` | 0 | B |
| B | `core/dig.py` (the tool wave) | dig.c (part 2) | `use_pick_axe`, `use_pick_axe2`, the multi-turn `utool` loop, wall / door / statue / grave / tree / sink / throne / altar / fountain arms | A | B |
| C | `core/dig.py` (the tails) | dig.c (part 3) | `bury_an_obj` / `bury_objs` / `bury_you`, `dig_up_grave`, `unearth_objs`, `liquid_flow`, `mdig_tunnel` | A | A |
| D | `core/apply.py` (tin + light arms) | apply.c | the tin opener (food / zombie / corpse ladder), the oil / lamp lighting arms | 0 | A |
| E | `core/apply.py` (rest of doapply) | apply.c 4244-4309 + the remainder | camera, leash, horn, blessing / uncursing, credit-card generalisation, `#apply` ext-cmd wiring | 0 | A |
| F | closure sweep | dig.c + apply.c rows elsewhere | the ledger rows the family closes: monmove ×5, traps ×2, muse 1261-1262 (sokoban dig retry), mthrowu's digging arms, dogmove | A, B, D, E | B |

Phase F is deliberately last and single-owner: it touches OTHER
modules (`monmove.py`, `traps.py`, ...) whose rows close only when
the machinery they name exists. It is the plan's integration wave.

### Phase 0 — the substrate (serial gate)

Contents fixed in §2. Definition of done: skeleton dispatcher with
every unlanded class SKIPped, `utool` state, `is_pick_axe`, tokens
registered, pins green. C spans: apply.c's `doapply` head through the
symbol index; verify, do not copy this plan's numbers.

### Phase A — `core/dig.py` core (lane B)

`dig` / `dig_check` / `digactualhole` / `dighole` / `holetime`: the
hole-in-the-wall state machine (the `Map` hole fields the C
`no_long` / `drawbridge`-style square bits already carry —
`types.py` notes the diggable / passwall half is written by
`core.des`). `dighole`'s magical-trap blast arm (dig.c 918-921) is
implemented HERE but its caller wiring stays for phase F. Pins at
every die boundary (the `dig_check` failure odds, the trap blast
damage `20 + d(3,6)`).

### Phase B — the tool wave (lane B)

`use_pick_axe` / `use_pick_axe2`: the multi-turn dig (`utool` + the
`step` timer hook), the arm ladder C's `dig.c` walks (wall / door /
statue / grave / tree / sink / throne / altar / fountain / corridor
end), the exhaustion draw, the "You begin to dig through..." flow.
`ApplyCommand` gains the pick-axe route (the dispatcher's
`T_IN_A_TIN`-class siblings stay SKIPped). This is the wave that
makes digging playable: hero digs wall → hole → passage.

### Phase C — the dig tails (lane A)

`bury_an_obj` / `bury_objs` / `bury_you` (the statue / grave burying
semantics the port's `splev` docstrings already reference),
`dig_up_grave` + the grave-wake arms, `unearth_objs`, `liquid_flow`
(the fountain / pool flow the water-level skips reference),
`mdig_tunnel` (the monster digger tunnel half — pairs with
`muse`'s digging-item arm and monmove's can_tunnel gate in phase F).

### Phase D — tin + light arms (lane A)

apply.c's tin-opener ladder (`try_tin_open`: the food / corpse /
zombie / "nothing happens" outcomes with C's odds) and the lighting
arms (oilskin / lamp / wax mouth / torch). The lamp/lighting arm
STOPS at "the light source is created" — `core/light.py` does not
exist yet (PLAN-SKELETON wave 2), so the light-source registration is
a named `needs light` row, not a stub.

### Phase E — rest of `doapply()` (lane A)

apply.c 4244-4309 (the row `core/lock.py:82` names) and the
remainder: the camera (STOP at `release_camera_demon` — that arm
stays `needs artifacts`, the hero-weapon ledger already parks the
EXPENSIVE_CAMERA row), the leash, the horn (STOP at the unicorn-horn
cure table — `needs prop-system` rows stay), blessing / uncursing,
the `#apply` extended-command wiring in both front-ends. Every STOP
is a named row, per house rule.

### Phase F — the closure sweep (lane B, after A+B+D+E merge)

`python tools/list_skips.py --need dig` is the work list: the
monmove ×5 gates, traps ×2 (`dighole` caller wiring + POLY_TRAP),
muse 1261-1262, mthrowu's digging arms, dogmove's pick-axe arm.
Token bookkeeping per house rule: `dig` retires to
`LANDED_SYSTEMS` in the SAME commit that closes its last row;
`apply-branches` likewise if phase E closed it.

## 4. Per-wave gates (unchanged, every lane)

mypy → flake8 → black → whole-suite pytest → mutation check every
new pin (neuter / run keyword / restore / read-back / re-run) →
ledger recount IF a row moved → HANDOFF §2/§4/§5 + CHANGES.md +
PLAN status header → commit. A scratch probe is a real test file
(`tests/test_zz_scratch_*.py`) and goes to `.trash` after.

## 5. C-fidelity reminders that bind this plan

- `doapply`'s class ladder order is C's; verify from
  `nethack_index/symbols/apply.c.json`, span by span — never read
  apply.c whole (5k+ lines).
- The dig odds are die boundaries: pin them, never "a dig happened".
- `use_pick_axe2`'s multi-turn loop is a timer / `utool` state, not a
  blocking loop — the producer→event pattern; the interruption arms
  (nearby monster, hunger) ride `step`.
- The `dig` token's rows are ALREADY in the ledger (monmove / traps):
  do not add duplicates; phase F closes existing rows by deleting the
  markers.
- A SKIP marker is one line, single token; reuse `dig` /
  `apply-branches` — do not mint near-synonyms.

## 6. Out of scope

- `core/light.py` (the light-source system) — phases D/E stop at
  registration and name the row.
- The camera demon / artifacts — phase E names the row.
- `dig_up_grave`'s quest / grave-temple semantics beyond the C arms
  in dig.c.
- The `#adjust` / wizard apply.

## 7. Parallel-execution rules (two work trees)

The repo's law (§7 of PLAN-SKELETON) plus these lane rules:

1. **One owner per file per wave.** The file table above is the
   ownership map. Phase F is the single exception and runs only after
   A+B+D+E are merged.
2. **Lane A and lane B never share a wave's file set.** Lane B owns
   `core/dig.py`, `core/monmove.py` (phase F), `core/traps.py`
   (phase F). Lane A owns `core/apply.py` (phases D/E), `core/lock.py`
   (its row closes in E), `core/muse.py` (phase F is B's — do not
   touch muse in A).
3. **Shared files are phase-0-only or single-owner:** `core/types.py`
   (phase 0), `tools/list_skips.py` + the oracle test (token commits
   are serial by nature — sequence them with a rebase),
   `HANDOFF.md` / `CHANGES.md` (append-only per wave; conflicts here
   are trivial and resolved at merge), `conftest.py` (add-only).
4. **Test files are per-phase:** `tests/test_apply0_*`,
   `test_digA_*`, `test_digB_*`, ... — two lanes never write the same
   test file. Re-grounding an EXISTING pin file (the draw-stream rule)
   belongs to the lane that owns the change, in that lane's commit.
5. **Branch naming:** `wave/apply-<phase>-<slug>` off the shared
   base. Merge order is forced by dependencies (0 → {A,B,D,E} any
   order → F); the other merges rebase, and the rebase surface is
   small BECAUSE of rules 1-4.
6. **The mutation check runs on the MERGED tree, not just the lane
   branch**, for every pin whose gate another lane's code can mask
   (phase F especially).
7. **Do not parallelise file writes inside one session** (the standing
   tooling rule) — the lane rules are about sessions / trees, not tool
   calls.