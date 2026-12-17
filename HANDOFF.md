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

**Current tree state (Wave 121, the scroll of food detection): a
FEATURE wave.**
`core/detect.py` gains `food_detect` (detect.c 478-594 -- the
confused / cursed reader flips the search class to POTION_CLASS and
the word to "something" IN PLACE, 484-486: unlike the gold scroll
there is NO trap_detect detour; the stale sweep's answer is LIVE here
-- it feeds the message ladder; the ct / ctu tally walks with C's
`(!ct || !ctu)` loop exit; the three-arm ladder: the stale "sense a
lack of" arm with the blessed tingle, the "Your nose twitches."
twitch arm through `strange_feeling` (the useup), the `!ct` "smell
food nearby." arm and the detected tingle-and-smell ladder; the ct >
0 display half, the steed arm, `gk.known` and the `flags.beginner`
save/restore are named skips; DRAW-FREE -- an empty SeqRng is the
tripwire).  `core/scrolls.py` lands `_seffect_food_detection`
(read.c 2046-2053) + the dispatch branch (the same `*sobjp = 0`
discipline as the gold scroll -- the FIRE / identify precedent); the
STUB list shrinks to four handlers.  `You.uedibility` finally has a
writer (via `you(mon)`).  `conftest.make_world` gives a hand-built
hero Monster a default `You` extra (the accessor's assert is the
tripwire that caught the gap).  `tests/test_food_detect.py` = 14
tests.  Suite 2743 -> 2757 green, mypy clean (183 files), flake8 +
black clean.  Mutation check: 3 of 3 caught (drop the confused/cursed
class flip -> 4 fail; drop `clear_stale_map` -> 2; drop the
`uedibility` write -> 1); restore -> green.  Ledger UNCHANGED: 1636
rows, 409 tokens, 0 malformed (the `read.c 2046-2053` row was scrubbed
in Wave 120; no `detect.c 478-594` row ever existed).  `LANDED_SYSTEMS`
UNCHANGED.  No PLAN status header changed (no PLAN tracks the
detect scrolls' STUB list -- ARCHITECTURE.md's queue item 2 carries
it and was updated: "the last four scroll STUBs").

**Previous round (Wave 120, the gold-detection scroll + the
detection-map group): a FEATURE wave.**
`core/detect.py` gains the detection-map group -- `object_in_class`
(o_in's container chain), `check_map_spot` / `clear_stale_map` (the
stale-memory sweep through the new `display.unmap_object`),
`strange_feeling` (the failure line + the detector's useup),
`sense_trap`, `trap_detect` (the cursed / confused toes arm) and
`gold_detect` (draw-free; the outgoldmap display arm and the steed /
gold-golem arms are named skips).  `core/scrolls.py` lands
`_seffect_gold_detection` (read.c 2035-2044; the effect returns C's
`(events, detected)` pair and the dispatch skips doread's useup on
the failure arm -- the FIRE / identify precedent).  `core/display.py`
gains `unmap_object` and a docrt fix (the remembered object per
square now goes through `object_at` -- the vobj_at freshness rule;
a CARRIED hand-built item no longer leaks into the memory).  `core/glyph.py`
gains `glyph_to_objclass`.  `You.uedibility` is FILED (no writer yet
-- the food-detection wave's tingle state; the shape tripwires took
it as designed).  `tests/test_gold_detect.py` = 17 tests.  Suite
2726 -> 2743 green, mypy clean (182 files), flake8 + black clean.
Mutation check: 3 of 4 mutations caught (drop the confused/cursed
arm; drop `sense_trap`; drop `clear_stale_map`); the `*sobjp = 0`
skip's mutation is MASKED -- `invent.delobj` is idempotent, so the
end state is identical (recorded in the test's docstring).  Ledger
**1636 rows, 409 tokens, 0 malformed** (new token `beginner-option`).
`LANDED_SYSTEMS` is UNCHANGED: no landed token's rows were closed
(the map-display rows stay -- the overlay half is still absent).

**Older (Wave 119, the identification system part 1 --
the identify scroll + the identify machinery): a FEATURE wave.**
`core/invent.py` gains the identification group -- `not_fully_identified`
(objnam.c 1810-1843: the known/dknown/bknown/name hallmarks, the
container/box cknown/lknown pair, `rknown` for the damageable classes),
`set_cknown_lknown`, `fully_identify_obj` (a `DiscoveryEvent` intent --
the choke point is still the single writer), `identify` (fully identify,
then `prinv`), `count_unidentified`, `identify_pack` (C's three arms;
the ggetobj/menu_identify prompt is the decision-5 collapse: the first
`id_limit` unidentified items in pack order) and `type_name_known`.
`Item.rknown` / `Item.lknown` are new (types.py) and `DiscoveryEvent`
gains `mark_bknown` / `mark_rknown` / `mark_cknown` (applied in
`rules.apply_discovery`).  `core/scrolls.py` lands `_seffect_identify`
(read.c 2055-2100) + `_learnscrolltyp` (read.c 57-66: `makeknown` +
`more_experienced(0, 10)`): the scroll uses itself up FIRST (the FIRE
precedent, so the caller's useup is skipped), the confused /
cursed-unknown disclosure arm with its early return, the cval lottery,
and the dispatch branch.  `tests/test_identify.py` = 16 new tests.
Suite 2710 -> 2726 green, mypy clean (181 files), flake8 + black clean.
Mutation check: 3 mutations (drop the confused/cursed early return;
ignore the id_limit branch; drop `mark_bknown`) -> 9 new tests fail ->
restore -> green.  Ledger **1632 rows, 408 tokens, 0 malformed** pinned
(1628 - the `read.c 2055-2100 -- needs identification` row + 5 new
verified rows: objnam.c 1828-1829 artifacts, invent.c 2635-2636
artifacts, invent.c 2640-2641 typed-eggs, invent.c 2772-2784 menu,
read.c 2090-2091 luck).  `LANDED_SYSTEMS` is UNCHANGED: the token
`identification` is still used by the four ring-rung rows
(`charge_ok` 689-725 x2, `recharge` 802-834, `read.c 729-1009`), and
the oracle's soundness test rejects a key no row uses -- their real
blocker is the `oc_charged` ring state, not the identify scroll.

**Known gap left by this wave (NOT marked with a ledger row -- pre-
existing, and none of the existing `needs` tokens fits):** `doread`'s
generic confused-reader line (C read.c 628-634, "Being confused, you
mispronounce the magic words...") is not printed by `read_scroll` at
all -- for ANY scroll.  Fixing it will touch every existing confused-
scroll test's exact event list; it should be its own small wave with a
new `needs` token (add it to `KNOWN_NEED_TOKENS` + the pinned count).

**Previous round (Wave 118, `--retired` mode in `tools/list_skips.py`):**
the `needs` oracle (`LANDED_SYSTEMS` 15 tokens = 159 candidate rows,
`KNOWN_NEED_TOKENS` 408 tokens, `--retired`, 5 tests; that round also
rescued an interrupted session).

**Next:** the magic-mapping unlock (`object_detect`, detect.c
602-800 -- the `read.c 2102-2154` row stays; the identification system
is its other half, landed in Wave 119) and then the appearance layer
(`doname`'s BUC gate on `bknown` -- core.objnam still reads it "always
known").  The candidate shortlist is `tools/list_skips.py --retired`
(159 rows across 15 landed tokens; the histogram is in Wave 118's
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
gold-detection scroll + the detection-map group are DONE (Wave 120)
and the food-detection scroll is DONE (Wave 121) -- stay on the
feature queue.**  The candidate shortlist is
`tools/list_skips.py --retired` (the histogram is in Wave 118's
CHANGES entry).

1. **The magic-mapping unlock** (`object_detect`, detect.c 602-800 --
   the `read.c 2102-2154` row stays; the identification system is its
   other half, landed in Wave 119) and then **the appearance layer**
   (`doname`'s BUC gate on `bknown`).  The remaining scroll STUBs are
   `seffect_amnesia` (the spell-forget system), `seffect_genocide`
   (the monster-generation system) and `seffect_stinking_cloud` (the
   gas-cloud / region machinery).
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
