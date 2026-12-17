# HANDOFF

## 1. Task & scope
Port NetHack (C, cloned at `../NetHack`) to pyhack, following the
PLAN-*.md specs and ARCHITECTURE.md's "Suggested next steps" queue.
**Everything in the port must hold true to the original C NetHack:
where C and a pinned test disagree, C wins and the test is re-grounded
(ever documented, never silently).**

Per-session history lives in CHANGES.md (one entry per wave) and
`done/`; this file only carries the current state and the lessons that
still bind.

## 2. Status

**Current tree state (Wave 106, the `named skip`-prose marking pass,
BATCH 2 -- `mhitm.py` DONE): a COMMENTS-ONLY wave.**  81 `SKIP:`
markers now in `core/mhitm.py` (all docstring-level -- the module's
deferrals all live in prose), spanning FOUR C files (mhitm.c ×76 /
uhitm.c ×2 / mon.c ×2 / mthrowu.c ×1); 46 distinct `needs`, most new
to the ledger.  STALE SPANS CORRECTED (C wins): the module docstring's
C-span block cited EVERY function one line off (the entry-line
convention of `nethack_index/symbols/mhitm.json`: mattackm 293 ->
292, hitmm 644 -> 643, mdamagem 1016 -> 1015, ... fourteen in all),
plus ~15 intra-prose drifts re-derived from reading mhitm.c whole
(the mdamagem stoning head is 1034-1059, gulpmm's mdamagem 912,
the silver-sear line 707-727, gazemm's ladder 768-790 ...).  Suite
2705 -> 2705 green (no code change), mypy 180 files, flake8 + black
clean; `tests/test_skip_markers.py` gates the grammar (the whole
ledger is 1266 rows, 0 malformed).  No mutation check -- comments-
only (the batch-1 rule).

**Previous round (Wave 105, BATCH 2 -- `scrolls.py` DONE):** likewise
COMMENTS-ONLY -- 159 `SKIP:` markers in `core/scrolls.py`, eight C
files; eleven stale spans corrected (CHANGES.md Wave 105).

**Next:** the marking pass BATCH 2's LAST BIG module is `core/shk.py`.
(SKIP_AUDIT §1's five "reachable now" rows are all CLOSED -- the last
with Wave 95.)

## 3. Files to read first (for the next wave)

0. `core/shk.py` for the marking pass (above).  The shape is
   `core/mhitm.py`'s Wave-106 rows (and `scrolls.py`'s Wave-105,
   `kick.py`'s Wave-104 rows): one verified
   `SKIP: <c file> <span> — needs <machinery> — <what>` row per
   deferred branch, in the module / function docstring or as a
   `# SKIP:` comment at the code site; `tools/list_skips.py` prints the
   ledger, `tests/test_skip_markers.py` gates the grammar.  NOTE:
   mhitm.py's spans turned out to live in mhitm.c / uhitm.c / mon.c /
   mthrowu.c (NOT mhitu.c / attack.c as the Wave-105 handoff guessed)
   -- check `nethack_index/symbols/<file>.json` for every callee
   BEFORE writing its row (the index's `span` arrays are exact; the
  module docstrings' spans are NOT -- Wave 106 found EVERY function
  span in mhitm.py's docstring one line off, and Wave 105 eleven in
  scrolls.py's).
1. `core/shk.py`'s module docstring -- the shop / prison / minaret
   deferrals and their named machinery (`pay_for_damage`,
   `sellobj` / `ship_object` -- SKIP_AUDIT §2's throw / zap rows
   point at them); the C spans live in shk.c / shknam.c -- read
   `nethack_index/symbols/shk.json` first.
2. `core/mhitm.py`'s module docstring -- the Wave-106 rows are the
   template (81 rows, four C files, the corrected span block).
3. The C clone is at `NetHack/src` RELATIVE TO THE WORKSPACE ROOT
   (`/Users/topik/llm_workspace/NetHack/src`) -- `rust__read_source_lines`
   takes workspace-relative paths and rejects `../NetHack/...`.  Never
   read a C file whole; the symbol spans are in
   `nethack_index/symbols/*.json`.
4. The mutation-check discipline (§4) applies to every new gate: neuter
   it, run the keyword, restore, re-run.  **A keyword filter can miss
   the pin that catches the mutation** -- run the WHOLE new suite's
   keyword for the check, and finish with the no-paths whole-suite run
   before declaring a round green.  (Comments-only marking waves do no
   mutation check.)

## 4. Key discoveries (lessons that still bind)

**House rules**

- **Verified tests are ground truth; a failing test is a core defect.**
  When a pinned test disagrees with a C-faithful core, C wins: the test
  is re-grounded, documented with the C span, never silently.
- **The 0-based `randint(0, n - 1)` convention is a house rule.**  For
  `core.rnd.Rng` it *is* C's `rn2(n)`; use the module's `_rn2()`
  adapter and grep for `randint(1,` as a bug class.  `conftest.SeqRng`
  returns presets verbatim and has no `rn1` / `shuffle` (write a local
  stand-in); an empty `SeqRng` is the tripwire for a draw-free path.
- **A test that only asserts "a hit happened" tests nothing** -- pin
  die boundaries; every latent fix needs a mutation check.
- **A masked gate is a fact, not a failure**: ask what the gate-OFF
  path does before writing a gate pin; a redundant gate's mutation is
  masked (record it).
- **C's `rnl()` / `rn2()` cannot be called on the demo cave's rng**
  (`random.Random`): new code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)` (`core.detect._rnl`,
  `core.throw._rnd` precedent).
- **An empty grep result is a fact; never re-issue the same query.**
  There is no `is_hero()` function -- the hero is a `Monster` with the
  `is_hero` FIELD; the hp fields are `hp` / `max_hp`, the meal counter
  is `meating`.
- **Docs are not evidence -- grep the tree**; and a dead round's docs /
  prepared handoff are a hypothesis, not a fact (`git status` first).
- **A session can die after writing code but before committing**:
  recovery is verify (pytest / mypy / flake8 / black), read every diff,
  fix-forward, commit; trust the tree, not the docs.
- **Damage/state changes go through the producer→event pattern**:
  producers emit `DamageEvent` / `StatusEvent` / ... intents and
  `core.rules.process_events` / `run_effects` apply them; draws stay at
  C's call sites so the SeqRng suites count them.
- **A generator producer's ENTIRE callee chain must be pure**; a
  generator that delegates to another generator must flush its scratch
  batch first (`yield from _apply_now(events)`), and every generator
  must flush BEFORE every `return`.  A test that re-applies a returned
  list with `process_events` double-applies -- re-ground it.
- **A `StatusEvent` intent needs a `message` flag** when a producer
  speaks its own line.
- **`world.monster_at` returns the HERO** (it scans `world.actors`;
  C's `m_at` never does) -- every C `m_at` call site must filter
  `is_hero`; it also filters by `lev` (`make_monster`'s default `lev`
  is 0 -- set `lev=1`, and note its id derives from the kind so two
  same-kind fixtures collide).
- **C's `an()` is a real function** (`core.hacklib_inflection.an`,
  objnam.c 2138) -- use it for articles, never a hand-written table.
- **`dataclasses.replace` on a `PerMonst` row** is the way to build a
  fixture with a custom attack table / flag bits (the dataclass is
  frozen); `burnarmor` draws even for a bare monster (its 5-way slot
  pick precedes `which_armor`) while `erode_armor` early-returns.
- **Fixture facts:** `make_monster` needs a kind with a MONSTER_STATS
  row (or explicit hp / max_hp / ac); a hand-built item needs its real
  `oclass` and the coarse `ObjectType` for `otype` (fine identity via
  `core.objects`); a bare `make_world` has no vision matrix (run
  `vision_recalc`, then force `viz_clear` -- the `_fill_sight` helper
  in `tests/test_monmove.py` is the pattern).
- **The port's `doname` ALWAYS carries the BUC word for a fresh object**
  ("an uncursed boulder") -- C's implicit-uncursed gate is unported;
  pin the port's rendering, not C's (a documented divergence).
- **`shotlimit` / the shot counter are values, not globals** (C's
  `gm.m_shot` becomes data threaded through the call chain).
- **A `SKIP:` marker must be ONE line and its `needs` field a SINGLE
  token** (`needs <token>`, no space; the note is the rest of the
  line) -- `tests/test_skip_markers.py` fails otherwise.
- **Marking-pass lessons (batch 2):** the audit's site counts have
  under-counted every module so far -- verify every span against C
  before writing the row; a module's "named skip" prose bullet list
  usually folds whole arm chains into single bullets; when a batch
  marks a module, its "named skip" prose goes with it (the ledger is
  the record; the prose may point at it); comments-only waves do NO
  mutation check.
- **A module's docstring C spans are as stale as its prose (Wave 104):
  kick.py's STUBs block cited five spans that were ALL wrong (off by
  ~300 lines -- the docstring was written against an earlier C read)
  -- read the C symbol index
  (`nethack_index/symbols/<file>.json`) FIRST and re-derive every
  span from it; the index's `span` arrays are exact.**
- **`filesystem__edit_file` is ALL-OR-NOTHING (Wave 105): ONE edit
  whose oldText misses aborts the WHOLE list -- nothing is written,
  and the tool's error echoes the file's actual text at the closest
  lines.  Copy the missed line from that echo verbatim (the
  docstrings' line wrapping is the trap -- a bullet's continuation
  lines carry the indent, a function's do not), re-send the whole
  list, and verify with the next call's diff.  Never assume the
  earlier edits of an aborted call landed.**
- **Marker grammar in practice (Wave 104):** a marker must fit on ONE
  physical line -- a WRAPPED row's note is silently TRUNCATED at the
  line break (the grammar reads one line; the row counts but the tail
  is lost -- this wave caught and fixed it, every row is one line).
  The `needs` token may carry dots / hyphens / plus / underscore
  (e.g. `ecmd-fail`, `gold-doname`) but no spaces; `--check`'s MAYBE_RE
  only trips on a line STARTING (after `#`) with `SKIP:`, so a prose
  line that merely mentions the word is safe, but a docstring bullet
  that starts its line with `SKIP:` and then wraps IS one marker --
  keep it one line.
- **The docstring's C-span block is stale in a SYSTEMATIC way
  (Wave 106): mhitm.py's module docstring cited every function one
  line ABOVE its index span -- the prose counted the `staticfn` /
  declaration line, the index counts the function-ENTRY line.  Read
  `NetHack/src/mhitm.c` whole ONCE (1514 lines, one call) when a wave
  marks the module its docstrings describe: every intra-prose span
  ("the stoning head 1032-1057") is then verifiable, and Wave 106's
  ~15 drift corrections all came from that one read.  A small module
  can still be read whole; only the 3k+ line files need the index.
- **`filesystem__edit_file` misses on CASE as often as on wrapping
  (Wave 106): two of three aborted batches were a lowercased first
  word ("the live subset" vs "The live subset") or a dropped
  backtick pair; the tool's echo shows the exact line -- copy it
  verbatim.  An edit whose oldText == newText is ALSO a miss (no-op
  edits abort the batch too -- drop them).**

**Tooling (this environment)**

- `mypy_check__run_pytest`: omit `paths` (the runner's sandbox root
  does not match the workspace, so `paths=` usually reports "file or
  directory not found"); select with `keyword=` -- a SUBSTRING match
  across the whole suite (it also runs a throwaway diagnostic whose
  name matches -- retire it before the final run).  Always finish with
  the no-paths whole-suite run (~15-20 s); a keyword run hides fixture
  bugs.  Failure output truncates the TAIL of a long assert message:
  collect facts into a small scalar list, `assert not facts,
  str(facts)`, important facts first.
- `mypy_check__run_pyflakes` runs from the workspace root (no project
  config) and ignores E501 only: pass the CHANGED files.  It reports
  pre-existing E203 noise in `core/hacklib_inflection.py`,
  `core/isaac64.py`, `core/vision.py`, `tests/test_breatha.py` -- do
  not "fix" those (black would revert).
- `mypy_check__run_black` REFORMATS the files it is given (it moves the
  closing `"""` of a docstring onto its own line after `SKIP:` rows are
  added -- expected; putting the closing `"""` on its own line by hand
  skips the reflow): run flake8 and the tests AFTER black.
- `filesystem__edit_file`: exact match of the whole line(s) in oldText
  (copy the tool's "closest text" echo when it misses); ONE bad edit
  aborts the WHOLE list (nothing written -- re-send fixed); edits apply
  in order; an EMPTY oldText inserts at the TOP of the file; `\u2014`
  escapes work for the em dash; dryRun previews.
- `filesystem__read_file` cannot take `head` and `tail` together;
  `filesystem__append_file` can leak its own tool markup into the file
  -- avoid it, use edit_file / write_file, end files with a newline.
- No shell-execution tool: `tools/list_skips.py` cannot be run (the
  validator is `tests/test_skip_markers.py`, `keyword=skip_marker`),
  and `nethack_index/tools/generate_index.py` cannot be run either
  (INDEX.md is still the 2026-10-28 run -- run it on a writable
  checkout).  There is no delete tool: move strays with
  `filesystem__move_file` to `/Users/topik/llm_workspace/.trash`.
- Counting markers without a shell: write a THROWAWAY
  `tests/test_zz_tmp_*.py` that imports `tools/list_skips.py` and
  `assert False` with the counts in the message, then move the file to
  `.trash` (a source line whose lstrip starts with `#` is a code-site
  marker; a docstring row does not; `tests/` is excluded from the
  ledger scan).
- `simplegrep__grep`: `max_matches` is a hard cap (pass an explicit
  40 / 60 / 120); no multiline regex (a `\n` in the pattern returns
  empty); it also matches inside `__pycache__/*.pyc`; it DOES work on
  the C clone (`/Users/topik/llm_workspace/NetHack/src`).  C macros
  live in `NetHack/include/*.h`, not in `src/`.
- `rust__read_source_lines` takes workspace-relative paths
  (`pyhack/...`, `NetHack/...`) with `context_before` /
  `context_after` up to 200 each.  (In some sessions its root was
  wrong and every call failed with a cargo-check error naming another
  root -- then fall back to `filesystem__read_text_file` head/tail or
  `simplegrep__grep` with before/after.)
- `simplegit__run_git_log` can go stale right after a commit; trust
  `.git/refs/heads/main` or `git show <sha>`.
- The pytest runner can serve a STALE copy of a just-edited file (test
  or core): a `filesystem__move_file` rename forces a fresh load, and
  an `inspect.getsource` diagnostic inside a throwaway test settles
  stale-vs-real.

## 5. Next steps

**The next wave: the marking pass BATCH 2 continues with
`core/shk.py`** (SKIP_AUDIT §3's LAST BIG module; see §3 item 1 --
shk.json first, then shk.c).  The batch shape: one verified
`SKIP: <c file> <span> — needs <machinery> — <what>` row per
deferred branch (module / function docstring, or a `# SKIP:` comment
at the code site), gated by `tests/test_skip_markers.py` and listed
by `tools/list_skips.py`.  After `shk.py` the audit's BIG-module
queue is EMPTY -- the remaining prose (if any) is the SMALL modules
batch 3, and SKIP_AUDIT §3's "`needs` has no oracle" note (`--
retired` mode) becomes due once the ledger is complete.

**The feature queue is ARCHITECTURE.md's "Suggested next steps"**: the
seven scroll `seffects()` STUBs (and the identification system they
wait on), the polymorph wave, the monster-AI residues, the genesis
residue, PLAN-SPLEV.md, the endgame surface and the gods, one home per
C function, and the ring / `#adjust` / loot-menu residue.  The L3
trampoline (`mmove` / `_monster_turn` as generators) stays deliberately
deferred (PLAN-MHITM-PURE.md §6).

**Housekeeping (every wave):**
- keep this file to these 5 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (still open -- see §4's tooling note).
