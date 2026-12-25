# CHECKLIST — PLAN-APPLY phase 0 (the substrate gate)

Branch: `wave/apply-0-substrate` off the shared base (post-Wave-276
HEAD).  Owner: ONE session.  Phase 0 is the plan's only serial phase:
lanes A/B/D/E branch from its merge, so nothing here may be "mostly
done" at hand-off time.  Read first: `done/HANDOFF-tooling.md`,
HANDOFF §4 lessons, PLAN-APPLY.md §2 (the contract this phase pins).

## 0. Before any edit

- [ ] `git status` clean; `git log --oneline -5` matches the expected
      base (the docs are not evidence — trust the tree).
- [ ] Whole-suite gate FIRST (the cheap check, HANDOFF §5.0):
      `mypy_check__run_pytest` with no paths → expect 5233 passed /
      64 skipped.  Any other number = the base moved; re-read HANDOFF
      §2 before continuing.
- [ ] Read the CURRENT ledger rows before adding any:
      `python tools/list_skips.py --need apply-branches` and
      `--need dig` (an existing row is reused, never duplicated).
- [ ] Verify every C span from the symbol index, NOT from PLAN-APPLY:
      `nethack_index/symbols/apply.c.json` — locate `doapply`, read
      its span array, then read apply.c SPAN BY SPAN with
      `rust__read_source_lines` (never whole; the file is 5k+ lines).
      Same for the `utool`-touching arms you cite.
- [ ] One empty grep for an identifier is a fact; do not re-issue with
      spelling variants (the Wave-244 rule).

## 1. `core/types.py` — the `utool` state (add-only)

- [ ] `You.utool` field (the C `u.utool` multi-turn tool state) with
      the C-shaped default; docstring names the C field and span.
- [ ] Whatever hole/tool square bits `dig_check` will need (the
      `types.py` 447-448 note already says the diggable / passwall
      half is written by `core.des` — do NOT redesign it; add only
      what the C `u.utool` arm needs).
- [ ] mypy clean on `core/types.py` immediately after.

## 2. `core/apply.py` — the dispatcher skeleton (new file)

- [ ] Module docstring: "port of src/apply.c", the C fn count, the
      phase map (phases D/E land here), and the PLAN-APPLY pointer.
- [ ] `doapply(world, obj, dx, dy, rng)` — a PRODUCER (events out, no
      I/O): the C tool-class ladder head, every not-yet-landed class
      routed to a one-line named SKIP (grammar: `SKIP: apply.c
      <span> — needs <token> — <what>`, single token, one line).
- [ ] The refusals C's `doapply` head answers before dispatch
      (the `nolimbs` / `stung` / helpless arms it carries — verify
      from the index, do not copy spans from this checklist).
- [ ] `is_pick_axe(obj)` — the pick-axe / mattock / axe
      classification via `core.objects` oclass machinery; wire
      `dogmove.py`'s "keep this digging tool" arm (C dogmove.c 86) to
      it as the first caller (a dead helper is not a skeleton —
      PLAN-SKELETON §4 acceptance bar 5).
- [ ] `ApplyCommand` (existing in `core/commands.py`) gains NO new
      field this phase; the pick-axe route lands in phase B.
- [ ] `step()` dispatch: `ApplyCommand` with a non-lockpick tool
      reaches `doapply` and returns C's refusal line as events.

## 3. Ledger tokens (serial, one commit)

- [ ] New tokens in `KNOWN_NEED_TOKENS` (`tools/list_skips.py`):
      only the ones phases D/E will actually mint — pin the FINAL
      list NOW (PLAN-APPLY §2), e.g. `tin-can-opener`, `camera`,
      `leash`, `bless-removal`; reuse `apply-branches` / `dig` where
      an existing row fits.
- [ ] No token moves to `LANDED_SYSTEMS` this phase (no row closes).
- [ ] The oracle test (`tests/test_skip_markers.py` or the drift
      tripwire) passes BOTH halves: new token registered, no
      `LANDED_SYSTEMS` key with live rows.
- [ ] `python tools/list_skips.py --check` — no malformed marker.

## 4. Pins — `tests/test_apply0_skeleton.py` (new file)

- [ ] Refusal pin: unlanded class → C's exact line, pinned as a die-
      free string (no rng on a refusal path — an empty `SeqRng` is
      the tripwire; `SeqRng(*values)` is VARIADIC).
- [ ] `utool` state pin: the field round-trips through events; a
      hand-built world fixture per the fixture facts (make_hero +
      vision only if a `can_see` gate is pinned).
- [ ] `is_pick_axe` pin: pick-axe / mattock / axe true; a random tool
      false — at the oclass boundary, not "it returned something".
- [ ] dogmove pin: the 86 arm still keeps exactly one digging tool
      (re-run any existing dogmove tests that touch it — a ported arm
      can re-ground the previous wave's pins).
- [ ] NO pin asserts "something happened" — every gate is pinned at
      its observable (the house rule).

## 5. Mutation check (every new gate)

- [ ] Neuter each new gate one at a time (the dispatcher refusal,
      `is_pick_axe`), run the NEW suite's keyword, confirm the pin
      FAILS, restore, READ-BACK verify the restore in the same
      script (a parallel restore can silently fail), re-run green.
- [ ] A masked mutation → STRENGTHEN the pin, record the fact.
- [ ] Scratch probes are real tests (`tests/test_zz_scratch_w*.py`),
      run with `paths=`, moved to `/Users/topik/llm_workspace/.trash`
      after (`filesystem__move_file`; the delete tool refuses).
- [ ] Do NOT parallelise file writes — one write per tool block.

## 6. Whole-suite gates, in order

- [ ] `mypy_check__run_mypy` (project_root `pyhack`) — clean.
- [ ] `mypy_check__run_pyflakes` on `pyhack/` — clean.
- [ ] `mypy_check__run_black` on the touched files — then re-run
      flake8 once (black can re-write).
- [ ] `mypy_check__run_pytest` NO PATHS — expect 5233 + the new pins,
      64 skipped.  A new failure anywhere is a real defect
      (draw-stream-shift lesson), not a flake — re-run once first
      (the runner-lag rule) before debugging.

## 7. Docs + ledger bookkeeping (same commit as the code)

- [ ] PLAN-APPLY.md status header: phase 0 LANDED (wave number,
      baseline counts) — same commit, never a follow-up.
- [ ] `done/README.md` table row for PLAN-APPLY (new plan lives at
      the repo root; the done/ table tracks status).
- [ ] CHANGES.md: the wave entry (what landed, C spans, pins,
      mutation results).
- [ ] HANDOFF.md: §2 carries THIS wave only (previous wave's block
      compacts to done/ if the file nears 800 lines); §5's pick list
      updated — the next pick is now "PLAN-APPLY phase A (lane B) +
      phase C or D (lane A) in parallel per PLAN-APPLY §7".
- [ ] `nethack_index/INDEX.md` regenerated IF the tree changed the
      indexed surface (`python nethack_index/tools/generate_index.py`
      from the workspace root — check the tool's current contract
      first; it is still-open per HANDOFF §3).
- [ ] Ledger recount (strict recursive-walk recipe,
      `done/HANDOFF-tooling-addenda-230-255.md`) — rows moved, so
      recount and update the HANDOFF pin line.

## 8. Commit + hand-off

- [ ] ONE commit (or the minimal split: tokens commit, then the rest
      — the token commit is the serial one): message
      `Wave NNN: PLAN-APPLY phase 0 — doapply skeleton, utool state, is_pick_axe (N pins)`.
- [ ] `mypy_check__run_commit_python` on every touched .py (flake8
      gates the commit).
- [ ] Announce on the branch: phase 0 merged → lanes A and B may
      branch `wave/apply-A-*` / `wave/apply-B-*` per PLAN-APPLY §7.
      Phase F does NOT start until A+B+D+E are all merged.

## Known traps for THIS phase specifically

- The `dig` token's rows ALREADY exist (monmove ×5, traps ×2).  Phase
  0 adds NO `dig` rows — it only registers the D/E tokens.  A
  duplicate row fails the drift tripwire.
- `core/lock.py:82`'s `apply-branches` row stays OPEN this phase —
  phase E closes it.  Do not touch `core/lock.py`.
- `ApplyCommand` already routes lockpicks; the dispatcher must not
  regress that route (a pin for it belongs to the existing lock
  tests — re-run `tests/` keyword `lock`, do not re-pin it here).
- `dogmove.py`'s pick-axe arm is the ONLY existing-code edit allowed
  in this phase (the `is_pick_axe` wiring).  Anything else in an
  existing module is a scope leak — record it as a row instead.