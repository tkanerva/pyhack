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

**Current tree state (Wave 125, the detector-gated arms of
`object_detect`: a FEATURE wave).**
`object_detect` gained C's two detector arguments (`detector`, C's
otmp, and `class`, defaulting to NULL / 0 -- every existing caller and
pin unchanged) and its detector-gated arms went LIVE (the appearance
layer's remaining pieces after Wave 124): `do_dknown` (detect.c
609-611 -- a BLESSED potion / spellbook detector), the new
`observe_recursively` (C detect.c 248-258: the contents-chain walk,
emitting `DiscoveryEvent(mark_encountered)` -- C's observe_object does
NOT makeknown, o_init.c 449 -- applied through `rules.apply_discovery`,
the house choke point; C's Hallucination guard, o_init.c 447, is a
NAMED SKIP -- apply_discovery takes no actor), the three observation
walks (hero pack 639-641 / floor 650-651 / monster pack 675-676,
applied BEFORE the ladder lines so no intent escapes unapplied) and
the `if (detector)` `strange_feeling` line (688-690: "You feel a lack
of something." through the module's existing `strange_feeling`, which
USES the detector up, potion.c 1475).  `core.potions.quaff`'s SEEING
arm passes the flask as the detector (C: `object_detect(otmp, 0)`), so
a blessed potion of seeing now observes everything it sweeps; the
double-useup (strange_feeling's + dopot's) is invisible -- the port's
`useup` is idempotent (the Wave-120 masked-gate lesson).  One test
RE-GROUNDED to C: test_potions' empty-level quaff pin said "silence"
under the old NULL-detector path; with the detector live the port
prints C's exact "You feel a lack of something." (potion.c 1463-1467)
-- the NULL-detector silence stays pinned through core.detect
directly.  7 new tests (5 test_object_detect + 2 test_potions); suite
2776 → 2783 green, mypy clean (184 files), flake8 + black clean.
Mutation check: 3 of 3 caught (neuter do_dknown → 4 fails; drop the
detector strange_feeling arm → 3; drop the detector argument at the
quaff call site → 3); restore → green.  Ledger UNCHANGED (no row added
or closed -- the detector arms land whole; the `read.c 2102-2154` row
still waits on do_mapping's map overlay).  `LANDED_SYSTEMS` UNCHANGED.
ARCHITECTURE.md's queue item 3 synced in the same commit.

**Previous round (Wave 124, the appearance layer -- `doname`'s BUC
gate on `bknown`): see CHANGES.md.**  The one-line summary: `_doname`
reads `Item.bknown` (C objnam.c 1320-1351 -- a bknown-clear item
prints NO BUC word), `worldgen._starting_kit` marks the hero's gear
BUC-known like C's newgame, the four earth-scroll boulder pins in
test_scroll re-grounded to C, the BUC-word suites' fixtures set
`bknown=True`; suite 2775 → 2776, mutations 2/2 caught.

**Wave 123 and earlier (the potion of seeing, ...): see
CHANGES.md.**  (Wave 123's record, kept for continuity)
`core.potions.quaff` gains the SEEING arm (`peffect_object_detection`,
potion.c 954-961 -- C: `if (object_detect(otmp, 0)) return 1;
exercise(A_WIS, TRUE);`): the port calls Wave 122's landed
`object_detect(world, actor)` and prints C's class-0 NULL-detector
ladder verbatim ("objects" / the Hallucination "something"; the
detector-gated core arms -- do_dknown, the `if (detector)`
strange_feeling line -- are the core's named skips and wait on the
appearance layer).  C's exercise tail is the module's standing skip
(no attribute exercise, PLAN-EXPERIENCE.md) and C's return-1 arm is
unobservable in the port (the empty event list IS the silence), so
the quaff's whole observable is the ladder plus dopotion's useup.
The arm is GATED on `actor.is_hero`: C's pline ladder is u.*-shaped
and the port's object_detect prints the hero line verbatim, so a
NON-hero drinker would get the wrong subject -- left a no-op
(documented divergence, pinned) until a monster-AI quaff arm exists
(none does).  `PotionType.SEEING` (C's POT_OBJECT_DETECTION) + the
otyp identity fallback (`_potion_type_from_otyp` + `_PORT_OTYP_ROWS`):
a table-known `ObjType.POT_OBJECT_DETECTION` resolves to the effect
without a hand-set PotionType; an un-ported C row (POT_SEE_INVISIBLE
and the rest of C's switch, which has NO default line) stays a no-op
quaff plus the useup (pinned); a type-less hand-built fixture keeps
the standing HEALING default (existing tests untouched).  7 new tests
in `tests/test_potions.py`.  Suite 2768 → 2775 green, mypy clean
(184 files), flake8 + black clean.  Mutation check: 3 of 3 caught
(neuter the SEEING dispatch → 4 fails; neuter the otyp fallback → 1;
invert the hero gate → 1); restore → green.  Ledger UNCHANGED (no row
added or closed -- the arm lands whole).  `LANDED_SYSTEMS` UNCHANGED.
ARCHITECTURE.md's queue item 3 synced in the same commit.

**Wave 122 and earlier (the all-class object detection, the food
detection scroll, ...): see CHANGES.md.**
(Wave 122's record, kept for continuity) `core/detect.py` gained
`object_detect` (detect.c 602-789, the NULL-detector / class-0 path
-- the shared detection core of the potion of seeing, potion.c 957,
and the crystal ball, detect.c 1345/1350).  READING THE C FIRST: the
scroll's own `seffect_magic_mapping` (read.c 2102-2154) does NOT call
`object_detect` -- its ladder is `do_mapping()` (the map-overlay
walk the port has no window for), so the `read.c 2102-2154` SKIP row
STAYS (its note now says so).  What landed: the word ladder (class 0
= "objects"; C's Hallucination "something" override IS ported); the
ALL_CLASSES stale sweep with its answer LIVE (C's own gate
`!clear_stale_map(...) && !ct` short-circuits -- the stale-but-empty
case falls through to the "absence" line); the ct / ctu tally (floor
items, hero's square = ctu; every monster-carried item = ct, no
break on the class-0 path); and the three-arm answer: the SILENT C 1
(C's `strange_feeling` is gated on `if (detector)` and the detector
is NULL -- the port prints NOTHING, a pin), "You sense objects
nearby.", "You detect the presence / absence of objects."  Named
skips (docstring): the display half (the gold / food scrolls' same
skip), the boulder / def_oc_syms symbol half, the do_dknown /
observe_recursively observation half, the steed arm, the cursed /
mimic / findgold monster arms.  DRAW-FREE -- no rng parameter, pinned
by signature.  `ALL_CLASSES` (C detect.c 65, MAXOCLASSES + 1 = 19, NOT
a class index) + `check_map_spot`'s any-class arm (C 271); the class
filter still narrows for the gold / food scrolls.  `tests/test_object_detect.py`
= 11 tests.  Suite 2757 -> 2768 green, mypy clean (184 files), flake8
+ black clean.  Mutation check: 3 of 3 caught (drop the monster walk;
drop the hallucination override; drop the stale sweep) -> 1 / 1 / 1
fail; restore -> green.  Ledger UNCHANGED: 1636 rows, 409 tokens, 0
malformed (no `detect.c 602-789` row ever existed; the
`read.c 2102-2154` row stays).  `LANDED_SYSTEMS` UNCHANGED.
ARCHITECTURE.md's queue item 2 updated in the same commit (the
seffect STUB count stays four -- only the detection core landed).

**Previous round (Wave 121, the scroll of food detection): a FEATURE
wave.**  `core/detect.py` gains `food_detect` (detect.c 478-594: the
confused / cursed reader flips the class to POTION_CLASS in place; the
stale sweep's answer LIVE; the ct / ctu tally with C's `(!ct || !ctu)`
exit; the three-arm ladder) + `_seffect_food_detection` (read.c
2046-2053, the `*sobjp = 0` discipline).  `You.uedibility` got its
writer; `conftest.make_world` defaults a `You` extra onto a hand-built
hero.  14 tests; suite 2743 -> 2757; mutations 3/3 caught.

**Known gap (NOT a ledger row -- pre-existing, no `needs` token fits):**
`doread`'s generic confused-reader line (C read.c 628-634, "Being
confused, you mispronounce the magic words...") is not printed by
`read_scroll` at all -- for ANY scroll.  Fixing it touches every
existing confused-scroll test's exact event list; it should be its own
small wave with a new `needs` token (add it to `KNOWN_NEED_TOKENS` +
the pinned count).

**Next:** the map-overlay display half (`do_mapping` / `map_object` /
the detection overlay -- closes the `read.c 2102-2154` row) and
`object_detect`'s do_dknown / observe_recursively observation half +
the detector-gated `strange_feeling` line (the appearance layer's
remaining pieces); the crystal ball (detect.c 1345/1350) is the next
detector caller.  The candidate shortlist is
`tools/list_skips.py --retired` (the histogram is in Wave 118's
CHANGES entry).
Lessons that still bind for the feature waves: check the CURRENT ledger
rows BEFORE adding a row (Wave 109); a drafted row must be C-CHECKED
against the symbol index before writing (five consecutive waves lost
their draft to already-ported); the marker grammar's `cfile` is
`[A-Za-z0-9_]+\.c` ONLY (anchor a header-macro row at its nearest `.c`
call site); survey wordings `named skip` / `dropped|STUB|needs` /
`unported|deferred|reduces to|dead`; comments-only marking waves do NO
mutation check.  When a feature wave lands a system, add its entry to
`LANDED_SYSTEMS` in the same commit it deletes the markers it closes;
a new marker's token must be added to `KNOWN_NEED_TOKENS` (the drift
tripwire fails otherwise).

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
- **`filesystem__edit_file` is ALL-OR-NOTHING and the Wave-105 lesson
  bit again (Wave 120): a batch whose ONE oldText misses (a line
  rewrapped by black, a comment word) writes NOTHING -- re-copy the
  echo's closest lines verbatim and re-send the whole list.  Also:
  `conftest.make_world` only packs HERO-side items (an item whose
  `carrier` is a MONSTER id must also be appended to that monster's
  `inventory` by hand in a fixture), and `invent.delobj` is IDEMPOTENT
  -- an end-state pin cannot catch a dropped double-useup skip (the
  Wave-120 masked mutation; mark such a gate masked, don't fight it).
- The shape tripwires are load-bearing and fast: adding a field to
  `You` fails `test_monster_shape.py`'s YOU_FIELDS pin and the
  tokenizer's bare-access scan -- file the field in BOTH that list and
  conftest's `YOU_FIELDS` in the same wave (Wave 120 did; the failure
  message names the exact list).  **The bare-access scan is stricter
  than it reads (Wave 121): every `.<FIELD>` of a You field must sit
  on a LITERAL `you(...)` call -- an alias like `u = you(mon)` then
  `u.uedibility` FAILS the scan (the tokenizer checks the two tokens
  before the field, not data flow); write `you(mon).uedibility`
  inline.**  And `conftest.make_world` now defaults a `You` extra
  onto a hand-built hero Monster (a bare `Monster(is_hero=True)`
  fixture has `you is None` and `you(mon)` ASSERTS -- Wave 121's
  first food_detect run hit exactly that).
- The pytest runner can serve a STALE copy of a just-edited file (test
  or core): a `filesystem__move_file` rename forces a fresh load, and
  an `inspect.getsource` diagnostic inside a throwaway test settles
  stale-vs-real.

## 5. Next steps

**The `--retired` step is DONE (Wave 118), the marking pass is DONE
(Wave 117), the identification system part 1 is DONE (Wave 119), the
gold-detection scroll + the detection-map group are DONE (Wave 120),
the food-detection scroll is DONE (Wave 121), the all-class
`object_detect` core is DONE (Wave 122), the potion of seeing is DONE
(Wave 123), the appearance layer's `doname` BUC gate is DONE
(Wave 124) and `object_detect`'s detector-gated arms (do_dknown /
observe_recursively + the strange_feeling line) are DONE (Wave 125) --
stay on the feature queue.**
The candidate shortlist is `tools/list_skips.py --retired` (the
histogram is in Wave 118's CHANGES entry).

1. **The map-overlay display half** (`do_mapping` / `map_object` /
   the detection overlay -- this closes the `read.c 2102-2154` row;
   the crystal ball, detect.c 1345/1350, is the next detector caller
   and the appearance layer's detector arms LANDED with Wave 125).
   The potion of seeing's non-hero drinker arm, a no-op since Wave
   123, reopens with a monster-AI quaff arm.  The detector arms'
   dormant leftovers stay named skips (strange_feeling's trycall /
   flags.beginner, observe_object's Hallucination guard -- o_init.c
   447, apply_discovery takes no actor).  The remaining
   scroll STUBs are `seffect_amnesia` (the spell-forget system),
   `seffect_genocide` (the monster-generation system) and
   `seffect_stinking_cloud` (the gas-cloud / region machinery);
   `seffect_magic_mapping` itself stays a STUB until the map overlay
   lands.
2. **Then the rest of the queue**: the polymorph wave, the monster-AI
   residues, the genesis residue, PLAN-SPLEV.md, the endgame surface
   and the gods, one home per C function, and the ring / `#adjust` /
   loot-menu residue.  The L3 trampoline (`mmove` / `_monster_turn`
   as generators) stays deliberately deferred (PLAN-MHITM-PURE.md §6).

**The feature queue is ARCHITECTURE.md's "Suggested next steps"**: the
six remaining scroll `seffects()` STUBs (and the detect.c display half
they wait on), the polymorph wave, the monster-AI residues, the genesis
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
