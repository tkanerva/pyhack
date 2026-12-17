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

**Current tree state (Wave 116, the marking pass BATCH 3 remainder --
`kick.py`'s leftover prose DONE): a COMMENTS-ONLY wave.**  The survey
(all four wordings) found `kick.py` DENSELY marked already (Wave
104's 308 rows): every leftover prose item anchored to an existing
row, and **NO new row survived** (one drafted row died as
already-ported -- C's `make_happy_shk` call, dokick.c 336, IS
`shk.make_happy_shk`).  Every C span the wave touched was verified
cluster by cluster against the clone (kickdmg 41-123,
`maybe_kick_monster` 125-143, `kick_monster` 145-288, `ghitm`
294-407, `kick_door` 908-970, `kick_dumb` / `kick_ouch` 863-906) --
ALL exact.  ONE stale prose claim corrected: the Simplifications
bullet's "C's `monkick` is the monster-side twin" points at a
function this C clone does NOT have (the whole-clone grep is empty) --
the monster-side kick lives in the AT_KICK attack type (`mhitu` /
`mhitm` arms, the AT_KICK rows in `monst_data`).  ONE stale phrasing
corrected (`kick_monster`'s "the port's monsters do not move on a
kick" reads as an mmove absence -- it is row 110's wording: mmove
exists since Wave 61, no kick path calls it).  TWO undocumented
divergences recorded in place (DIVERGENCE comments, not rows): C's
`ghitm` priest arm picks on `mpeaceful` (the port always says the
contribution line; the SetVoice is already a row).  Suite 2705 ->
2705 green, mypy clean, flake8 + black clean; ledger **1627 rows, 0
malformed** (unchanged -- no new row).  No mutation check --
comments-only (the batch rule).

**Previous round (Wave 115, `throw.py` DONE):** densely marked
already (~150 rows); NO new row survived (`throwing_weapon` died as
already-ported -- weapon.py owns it); four stale spans corrected
against the index (the multishot block 163-237, the volley count /loop,
`gem_accept` 2366-2440); throw_gold's missing water-wall arm confirmed
exact.

**Next:** BATCH 3's remaining work is ONLY the marked modules'
leftover NON-row prose -- `dogmove.py` DONE (Wave 111), `invent.py`
DONE (Wave 112), `mthrowu.py` DONE (Wave 113), `zap.py` DONE
(Wave 114), `throw.py` DONE (Wave 115) and `kick.py` DONE (Wave 116),
so the remainder is **ONLY `monmove.py` ~25 sites** (the 2026-12-17
survey UNDER-counts every module -- budget one round; `monmove.py` is
the BIGGEST remainder module and the last one: when THAT is empty,
batch 3 is DONE and the wave goes straight to the feature queue
below; SKIP_AUDIT §3's `--retired` mode (`tools/list_skips.py`) is
due once the ledger is complete).  Batches 1/2's lesson: the audit's
site counts UNDER-count every module; Wave 109's lesson: check the
module's CURRENT ledger rows BEFORE adding any; Wave 111's lesson: a
leftover "named skip" mention is either already a row elsewhere
(check other modules first -- `finish_meating` had rows in
monmove.py / types.py) or a NEW row whose span comes from the symbol
index, and a row anchored at a CALL SITE should be re-anchored at the
DEFINITION when the definition lives in another `.c` file.  Wave
112's confirmation: survey with `named skip` AND `dropped|STUB|needs`
wordings.  Wave 113's: ALSO with `unported|deferred|no .* state |
reduces to|dead` -- and a drafted row must be C-CHECKED BEFORE
writing (three consecutive waves now lost their draft to
already-ported: Wave 113's welded-weapon arm, Wave 114's
`stop_occupation`, Wave 115's `throwing_weapon`, and Wave 116's
`make_happy_shk` call -- four in a row).  Wave 116's confirmation: a
C-check of a densely-marked module can still find UNDOCUMENTED
divergences (the `ghitm` priest arm) -- record them as DIVERGENCE
comments at the site, not as rows.

## 3. Files to read first (for the next wave)

0. The shape of a marking pass: one verified
   `SKIP: <c file> <span> — needs <machinery> — <what>` row per
   deferred branch, in the module / function docstring or as a
   `# SKIP:` comment at the code site; `tools/list_skips.py` prints
   the ledger, `tests/test_skip_markers.py` gates the grammar.
   **The grammar's `cfile` is `[A-Za-z0-9_]+\.c` ONLY (Wave 107):
   a `.h` file name, or a non-span token like `talk.c dotal`, makes
   the row MALFORMED and the gate fails -- anchor a header-macro row
   at its nearest `.c` call site and put the header span in the note
   (the m2-greedy row is the pattern).**  Check
   `nethack_index/symbols/<file>.json` for every callee BEFORE
  writing its row (the index's `span` arrays are exact; the module
  docstrings' spans are NOT -- Waves 105/106/107 each found a
  batch of one-line drifts).
1. `core/uhitm.py`'s module docstring -- the Wave-110 rows are the
   template for the WHOLE-FILE marking (95 rows: one per unported C
   function, spans straight from `nethack_index/symbols/uhitm.json`,
   every STUB docstring span-anchored, and the subset-ported functions
   told apart from the STUBs in their own docstrings).  `core/shk.py`'s
   (Wave 107) is the other big-module template; `core/worn.py`'s
   (Wave 109) is the ALL-STUB one; `core/priest.py`'s / `core/mhitu.py`'s
   are the mixed-prose ones.
2. The C clone is at `NetHack/src` RELATIVE TO THE WORKSPACE ROOT
   (`/Users/topik/llm_workspace/NetHack/src`) -- `rust__read_source_lines`
   takes workspace-relative paths and rejects `../NetHack/...`.  Never
   read a C file whole; the symbol spans are in
   `nethack_index/symbols/*.json`.
3. The mutation-check discipline (§4) applies to every new gate: neuter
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
- **The marker grammar's `cfile` field is `.c`-only (Wave 107):
  `MARKER_RE` (tools/list_skips.py) matches `[A-Za-z0-9_]+\.c`, so a
  row anchored at a HEADER (`mondata.h 143`) or written without a
  numeric span (`talk.c dotal`) is malformed and
  `tests/test_skip_markers.py` fails the whole ledger -- anchor at
  the nearest `.c` call site and carry the header span in the note.
  The gate caught both this wave; run `keyword=skip_marker` right
  after the FIRST batch, not just at the end.**
- **Batch 3's grep shape (Wave 108): `simplegrep__grep "named skip"`
  over `core/` hits BOTH ledger-row notes and leftover prose -- a
  row's note carries the same words, so check the line does NOT
  start (after `#`) with `SKIP:` before converting it.  A module
  already marked (dogmove / invent / mthrowu / monmove / zap /
  throw / kick / shk / scrolls / mhitm / mhitu) only needs its
  NON-row prose checked; the STUB-list prose of an UNMARKED module
  (next: `uhitm.py`) is the batch's biggest single item.
- **A 5.9k-line C file cannot be read whole (Wave 107): shk.c is
  beyond the read-whole lesson's reach -- read it SPAN BY SPAN from
  the symbol index (one `rust__read_source_lines` call per cluster
  of functions, context_after sized to the next function's head).
  The index's spans are exact; the docstring's are not (ten stale
  spans this wave, all one-line drifts at the tails).**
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
- The workspace the tools see is `/Users/topik/llm_workspace` (NOT
  `/home/topi/llm_workspace`, which a user prompt may quote -- every
  `filesystem__*` / `simplegit__*` / `simplegrep__*` call resolves
  against the former; `simplegit__run_git_status` wants
  `project_root="pyhack"`, absolute paths are rejected).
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

**The next wave: the marking pass BATCH 3 closes out with
`monmove.py` -- the LAST remainder module.**  The BIG modules are all
marked (`shk.py` Wave 107, `uhitm.py` Wave 110), the small leftovers
closed with Wave 109, `dogmove.py` Wave 111, `invent.py` Wave 112,
`mthrowu.py` Wave 113, `zap.py` Wave 114, `throw.py` Wave 115 and
`kick.py` Wave 116.  What remains: `monmove.py`'s leftover NON-row
prose (~25 sites per the survey, which under-counts -- Wave 101 marked
it with 209 rows, so it is DENSELY marked already like `zap` /
`throw` / `kick` were), one verified row per §3 item 0 (the
`.c`-only grammar rule applies; check the module's CURRENT rows -- in
ANY module -- before adding one; re-anchor a call-site row at its
definition; survey with `named skip` AND `dropped|STUB|needs` AND
`unported|deferred|reduces to|dead` wordings; C-CHECK every drafted
row before writing it -- four consecutive waves lost their draft to
already-ported, the latest `make_happy_shk` in Wave 116; an
undocumented divergence found during the check is recorded as a
DIVERGENCE comment at the site, not as a row).
When that is empty the marking pass is DONE:
SKIP_AUDIT §3's "`needs` has no oracle" note (`--retired` mode in
`tools/list_skips.py`) becomes due, and the next wave goes straight
to the feature queue below.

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
