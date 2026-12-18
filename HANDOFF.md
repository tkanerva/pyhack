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

**Current tree state (Wave 139 -- the dogfood polyfood MANFOOD arm
LANDED + their paperwork, 2892 green).  The session executed §5's
item 0: dogmove's `SKIP: dog.c 1076-1079 -- needs poly` (C's
dogfood CORPSE arm's `else if (polyfood(obj) && mon->mtame > 1 &&
!starving) return MANFOOD;` -- the polyfood corpse a non-starving,
non-fresh pet CONSIDERS).  **What landed:** `dogfood`'s CORPSE arm
gained the C 1076-1079 `else if` between the POISON arms and the
vegan arm -- `monmove._polyfood(item)` (the SAME AD_POLY-row
predicate mon.c 1421's consume arm cham's on; the port's `_polyfood`
docstring records the cham-table approximation) + the
`mon.mtame > 1` gate (C's "abused" half) + `not starving`, returning
MANFOOD; the cham itself is the Wave-137 delegate's (`dog_eat`'s
consume arm, C 343 -> `_m_consume_obj` -> newcham behind the
`can_polymorph` gate).  **Tests (suite 2889 -> 2892 green, three new
pins in `tests/test_dogeat.py`):** the rank pin (the genetic-engineer
corpse is MANFOOD for a mtame-2 pet, CADAVER for a fresh mtame-1 pet
and for a starving one); the end-to-end cham pin (the in-sight shape:
the `_fill_sight` + IN_SIGHT recipe, the dog cham's into the giant
ant -- preset 0 -- carrying C's "turns into a giant ant!" NC_SHOW_MSG
line; the pet SURVIVES -- the ant's m_lev-0 HP floor roll + the
fraction cap keep it alive, so the tripwire is the cham's WORLD
state); the refusal twin (the Wave-137 DRAW-FREE-stream shape: the
whole band genocided, the one-preset stream is the tripwire).  The
fixture needed a NEW helper (`_pet_resisting_poison`, the
`dataclasses.replace` shape): the genetic engineer row carries
M1_POIS too, so C 1073-1074's `poisonous && !resists_poison` POISON
arm fires FIRST unless the eater's row carries MR_POISON.  **Mutation
check (the strengthened-pin lesson, twice): the arm-neuter mutation
was caught by the rank pin alone at first -- the cham pin SURVIVED
(its `not died` assert is masked: a neutered pet never cham's, and a
surviving cham is silent on an out-of-sight fixture); the pin was
STRENGTHENED with the in-sight recipe + the NC_SHOW_MSG line assert;
the neuter then failed BOTH pins.  Restore -> green.**  Mypy clean
(188 files), flake8 + black clean.  Ledger: 1659 -> **1657 rows**
(TWO closed: `dog.c 1076-1079` sat in the function docstring's SKIP
block AND at the code site), tokens UNCHANGED at 422 (`poly` stays
alive -- the dogmove vampshifter rows (1093-1096 / 811-820, the
missing `cham` field -- likely named divergences) + mthrowu's
`m_lined_up` concealment arm (mthrowu.c 1385-1389, TWO rows: the
module docstring + the function docstring) + invent's
`hack.c 4313-4323` weight_cap Upolyd arms are still open).  `LANDED_SYSTEMS`
UNCHANGED -- deliberately, same rule.  Paperwork: CHANGES.md Wave
139, PLAN-POLYMORPH's status header, ARCHITECTURE.md queue item 4,
done/README.md's PLAN-POLYMORPH row.

**Wave 138 and earlier (the monmove / meatobj polymorph
re-read arms, 2889 green): the session
executed §5's item 1's first remaining per-module Upolyd arm:
monmove's re-read lines -- `SKIP: mon.c 1636-1638 -- needs poly`,
`SKIP: mon.c 1717-1718 -- needs poly` and `SKIP: monmove.c 1745 --
needs poly`.  C's `meatobj` saves `original_ptr = mtmp->data` (1549)
and after EACH devour runs `ptr = mtmp->data; if (ptr != original_ptr)
return !ptr ? 2 : 1;` (1636-1638); `meatcorpse` carries the identical
re-read at 1716-1718; `m_move` re-reads `mtmp->data` after mintrap at
1745.  **What landed:** `meatobj` / `meatcorpse` save `original_ptr =
mon.mdata` up front and after `_m_consume_obj` return `(events, 2)`
when `mon.mdata is not None and mon.mdata is not original_ptr` -- C's
`res == 2` early exit; the postmov caller's `res >= 2` arms (C
1673-1674, already ported) turn it into MMOVE_DIED.  The `!ptr ? 2 : 1`
half is a NAMED DIVERGENCE at both sites (the port's `Monster.mdata`
is never NULLed by a cham -- C's forced-off-level shape is unmodelled).
The `monmove.c 1745` row closed as a **VERIFIED-NO-OP** (the HANDOFF's
own hypothesis, confirmed at the C site: C's re-read exists only
because C carries a stale `ptr` local; the port reads `mon.mdata` live
at every row-read site -- there is no stale state to re-read; no
code).  **Tests (suite 2888 -> 2889 green):** the new pin
`test_polyfood_cham_re_read_exits_the_loop_with_two` (the Wave-137
cham fixture -- the cube, the genetic-engineer corpse, the ant pick:
WITHOUT the re-read the loop walks on and returns 1, so the 2 is the
ONLY observable; the hero is NOT in sight on that fixture, so the
devour line is C 1630-1632's slurping hear line).  **The two Wave-137
cham pins were RE-GROUNDED 1 -> 2 in the same commit** (the house
rule: C wins -- C's meatobj returned 2 on exactly this fixture; the
pre-Wave-138 pins pinned the port's MISSING arm, documented at the
sites).  The refusal pin stays at 1 (the refused cham leaves `mdata`
untouched).  **Mutation check: re-read-neuter -> all THREE cham pins
caught (the walk-on return 1); restore -> green.**  Mypy clean (188
files), flake8 + black clean.  Ledger: 1665 -> **1659 rows** (SIX
closed: `mon.c 1636-1638` and `mon.c 1717-1718` -- prose + function
docstring + code site each, the standing duplicate-row shape -- and
`monmove.c 1745` -- prose + code site), tokens UNCHANGED at 422
(`poly` stays alive -- dogmove / mthrowu / invent are still open).
`LANDED_SYSTEMS` UNCHANGED -- deliberately, same rule.  Paperwork:
CHANGES.md Wave 138, PLAN-POLYMORPH's status header, ARCHITECTURE.md
queue item 4, done/README.md's PLAN-POLYMORPH row.

**Wave 137 and earlier (the m_consume_obj polyfood / slimer newcham
arm, 2888 green -- the GATED-DELEGATE template: the `can_polymorph`
gate + the C-parameter-carrying `newcham` (its `mntmp` /
NC_SHOW_MSG parameters), the DRAW-FREE-stream refusal pin; the
`newcham` callers; the genocide scroll's Unchanging exemption, 2885
green -- the SILENT-state-arm template; the death ray's form immunity,
2883 green -- the MESSAGE-ARM template; the polymorph kick-attack
loop, 2881 green):** see CHANGES.md's entries.  (Wave 134's short
form: a polymorphed hero whose
form carries AT_KICK attacks kicks WITH THE FORM's attacks --
C REPLACES the encumbrance / block / kickdmg half.  What landed: `kick._poly_kick_monster` (the
loop: the to-hit base ONCE for the whole volley through
`_poly_kick_roll_to_hit` -- the find_roll_to_hit subset, `1 +
abon(Upolyd: form mlevel - 3) + find_mac` + the monster-state
+2/+2/+2/+4 arms over the port's `stunned` / `mflee` / `sleeping` /
`stuck` stand-ins; then the NATTK scan: C's `rnd(20)` FIRST per kick,
the shade immunity arm with C's own `kick_passes_thru` string, the
hit arm through `mhitm._mdamagem` (the stoning head lives there) and
C's death-break, the miss arm through `_missum` ("You miss it.")),
**the kick command's first GENERATOR producer** -- `kick_monster`
returns a generator on the Upolyd branch, `step`'s KickCommand arm
pumps it through `rules.run_effects` (the mhitm pattern) and each
kick's damage yields through `mhitm._apply_now` so the next kick
reads the applied world; the non-kick path returns the plain event
list exactly as before (every existing pin's stream untouched).
C's `Upolyd &&` gate is NOT ported as a flag -- the form-row
AT_KICK scan answers it (the Wave-133 can_wear reading).  **The
masked-mutation lesson applied (Wave 132's rule):** the death-break
mutation SURVIVED its first pin (a dead target's second kick is
unobservable -- the `_mdamagem` apply is a no-op on a dead actor), so
the pin was STRENGTHENED with C 4873-4874's verbose "You destroy
it!" arm (the canspotmon gate as the port's `can_see` stand-in,
`vision_recalc` in the fixture -- the test_traps._seen pattern); the
mutation then failed the pin.  7 new pins in `tests/test_kick.py`
(the centaur anchor with `mlevel=3` so abon = 0; the missum line;
the no-kick form's plain path -- the KOBOLD anchor, because dokick's
own no_kick guards answer the snake / leprechaun forms first; the
strengthened death-break; the shade arm; the two-kick volley -- the
fixture DOUBLES the centaur's kick row through `dataclasses.replace`
because the minotaur has NO kick row; the step-protocol pin -- an
every-draw-1 stand-in + a direct-dokick control, see §4's Wave-134
lesson); mutation check: gate -> 6/7, shade -> 1, death-break ->
caught after strengthening; restore -> green.  Suite 2874 ->
**2881 green**, mypy clean (188 files), flake8 + black clean.
Ledger: 1663 -> **1673 rows** (the `dokick.c 183-223 -- needs
polymorph` row CLOSED; nine opened -- uhitinc / role / orc-vs-elf /
wake are the NEW tokens, the rest reused), tokens 419 -> **422**;
the pin updated in the same commit.  `conftest.make_hero_poly`
gained a `stuck` parameter (the kick fixtures pass `stuck=0` -- the
pit-timer die is not drawn on this path; the death-suite default is
unchanged).  `LANDED_SYSTEMS` UNCHANGED -- deliberately: the
per-module Upolyd arms (scrolls / monmove / dogmove / mthrowu /
invent / zap) are still open rows, so the `polymorph` / `poly`
tokens stay out of the oracle.  Paperwork: CHANGES.md Wave 134,
PLAN-POLYMORPH's status header, ARCHITECTURE.md queue item 4,
done/README.md's PLAN-POLYMORPH row.**

**Wave 133 and earlier (the polymorph wave's phase-E item 1: the
`worn.can_wear` polyform checks, 2874 green): see CHANGES.md.  The
short form: the whole-form verysmall / nohands gate + the horn /
slithy / centaur arms (do_wear.c 2037-2041 / 2075-2081 /
2107-2118); the Upolyd gate deliberately unported (the port's
predicate reads are pure); the nohands+small form-row divergence
recorded in `can_wear`'s docstring.  Wave 132 and earlier (the POLY
trap + the RIN_POLYMORPH ring tick, 2869 green; the polymorph core
`core/polymorph.py` + all four callers, the recovery commit
`eab166c`, 2865 green; the stinking cloud, 2835 green; ...): see
CHANGES.md's entries.**

**Known gap (NOT a ledger row -- pre-existing, no `needs` token fits):**
`doread`'s generic confused-reader line (C read.c 628-634, "Being
confused, you mispronounce the magic words...") is not printed by
`read_scroll` at all -- for ANY scroll.  Fixing it touches every
existing confused-scroll test's exact event list; it should be its own
small wave with a new `needs` token (add it to `KNOWN_NEED_TOKENS` +
the pinned count).

**Next:** the remaining per-module Upolyd arms --
monmove / dogmove / mthrowu / invent (§5 item 1's list; zap.py's arm
CLOSED as Wave 135, scrolls.py's Unchanging row CLOSED as Wave 136) --
then the rest of the queue.  The candidate
shortlist is `tools/list_skips.py --retired` (the histogram is in
Wave 118's CHANGES entry).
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
1. The Wave-139 dogfood polyfood MANFOOD arm (`dogfood`'s CORPSE
   `else if`) is the TEMPLATE for a RANK-arm that only makes an
   existing delegate REACHABLE: the gate reads the SAME predicate the
   delegate cham's on (`monmove._polyfood`), so the arm needs no new
   machinery -- and the fixture lesson is the row-priority trap (the
   genetic engineer carries M1_POIS: the eater's row needs MR_POISON
   or C 1073-1074's POISON arm answers first -- the
   `_pet_resisting_poison` helper).  The Wave-138 RE-READ arm
   (`meatobj` / `meatcorpse`'s
   `original_ptr` + the `res == 2` early exit) is the TEMPLATE for
   the next per-module Upolyd arm that must observe a mid-call cham:
   save the row identity up front, re-read it after the call, return
   C's early-exit code; the `!ptr` half stays a named divergence
   unless the wave models forced-off-level.  Its pin is the ONLY-
   observable shape (the walk-on return value IS the assert).  And
   `monmove._m_consume_obj`'s polyfood / slimer newcham arm (the
   Wave-137 arm) remains the TEMPLATE for a GATED-DELEGATE arm:
   the `can_polymorph` gate (the traps.py §1.7 convention) answers
   C's silent refusals, the delegate (`newcham`)
   carries the C parameters (`mntmp` / NC_SHOW_MSG), and the
   observable of a NO_NC_FLAGS call is the WORLD (the Wave-135/136
   silent-intent lessons).  Its refusal pin is the DRAW-FREE-stream
   shape (the leftover-preset shape SURVIVED the neuter -- Wave 137's
   lesson).  `scrolls._seffect_genocide`'s Unchanging gate (the
   Wave-136 arm) is the SILENT-STATE-ARM template (`has_property`
   answers C's gate, the world write is the observable);
   `zap.zhitu`'s ZT_DEATH else-branch (the Wave-135 arm) is the
   MESSAGE-ARM template (the form-row scan answers C's `Upolyd &&`
   gate, C's own message string is the pin, the arm returns BEFORE
   the damage tail).  For a
   VOLLEY arm, `core/kick.py`'s `_poly_kick_monster` /
   `_poly_kick_roll_to_hit` add the generator protocol (the
   `mhitm._apply_now` / `rules.run_effects` pump).  `core/uhitm.py`'s
   module docstring is still the WHOLE-FILE marking template;
   `core/worn.py`'s is the ALL-STUB one.
2. The C clone is at `NetHack/src` RELATIVE TO THE WORKSPACE ROOT
   (`/Users/topik/llm_workspace/NetHack/src`) -- `rust__read_source_lines`
   takes workspace-relative paths and rejects `../NetHack/...`.  Never
   read a C file whole; the symbol spans are in
   `nethack_index/symbols/*.json`.
3. The mutation-check discipline (§4) applies to every new gate: neuter
   it, run the keyword, restore, re-run.  **A keyword filter can miss
   the pin that catches the mutation** -- run the WHOLE new suite's
   keyword for the check, and finish with the no-paths whole-suite run
   before declaring a round green.  **A dead-target / no-side-effect
   mutation needs a STRENGTHENED pin (Wave 134, Wave 132's rule):
   ask what the mutation makes UNOBSERVABLE and pin C's line that
   exposes it.**  (Comments-only marking waves do no mutation check.)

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
  masked (record it).  **A masked MUTATION needs a STRENGTHENED pin
  (Waves 132 + 134): pin the C line that the mutation makes
  unobservable -- a dead target's extra attack draws nothing the pin
  can read, so the pin reads C's "You destroy it!" death arm instead.**
- **C's `rnl()` / `rn2()` cannot be called on the demo's rng**
  (`random.Random`): new code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)` (`core.detect._rnl`,
  `core.throw._rnd`, `core.kick._rnl` precedent).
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
- **`world.monster_at` returns the HERO** (it scans `world.actors`;
  C's `m_at` never does) -- every C `m_at` call site must filter
  `is_hero`; it also filters by `lev` (`make_monster`'s default `lev`
  is 0 -- set `lev=1`, and note its id derives from the kind so two
  same-kind fixtures collide).
- **C's `an()` is a real function** (`core.hacklib_inflection.an`,
  objnam.c 2138) -- use it for articles, never a hand-written table.
- **`dataclasses.replace` on a `PerMonst` row** is the way to build a
  fixture with a custom attack table / flag bits (the dataclass is
  frozen) -- Wave 134 doubled the centaur's kick row that way for the
  volley pin (the minotaur has NO kick row -- check the row before
  anchoring an attack-type pin on a species name).
- **Fixture facts:** `make_monster` needs a kind with a MONSTER_STATS
  row (or explicit hp / max_hp / ac); a hand-built item needs its real
  `oclass` and the coarse `ObjectType` for `otype` (fine identity via
  `core.objects`); a bare `make_world` has no vision matrix (run
  `vision_recalc`, then force `viz_clear` -- the `_fill_sight` helper
  in `tests/test_monmove.py` is the pattern; `tests/test_traps._seen`
  is the minimal shape).
- **The port's `doname` ALWAYS carries the BUC word for a fresh object**
  ("an uncursed boulder") -- C's implicit-uncursed gate is unported;
  pin the port's rendering, not C's (a documented divergence).
- **A `SKIP:` marker must be ONE line and its `needs` field a SINGLE
  token** (`needs <token>`, no space; the note is the rest of the
  line) -- `tests/test_skip_markers.py` fails otherwise.  **Reuse the
  EXISTING token when one fits (Wave 134: `wake` not `wakeup`,
  `encumber-msg` not `near_capacity`) -- every new token moves the
  pinned count twice.**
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
  earlier edits of an aborted call landed.**  Wave 134 added: the
  echo's line numbers belong to the file the EDIT targeted -- an edit
  list mixing two files fails wholesale on the first cross-file miss.
- **The marker grammar's `cfile` field is `.c`-only (Wave 107):
  `MARKER_RE` (tools/list_skips.py) matches `[A-Za-z0-9_]+\.c`, so a
  row anchored at a HEADER (`mondata.h 143`) or written without a
  numeric span (`talk.c dotal`) is malformed and
  `tests/test_skip_markers.py` fails the whole ledger -- anchor at the
  nearest `.c` call site and carry the header span in the note.  Run
  `keyword=skip_marker` right after the FIRST batch, not just at the
  end.**
- **A 5.9k-line C file cannot be read whole (Wave 107): shk.c is
  beyond the read-whole lesson's reach -- read it SPAN BY SPAN from
  the symbol index (one `rust__read_source_lines` call per cluster of
  functions, context_after sized to the next function's head).
  The index's spans are exact; the docstring's are not (ten stale
  spans this wave, all one-line drifts at the tails).**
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
- `mypy_check__run_black` REFORMATS the files it is given: run flake8
  and the tests AFTER black.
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
  `context_after` up to 200 each.
- `simplegit__run_git_log` can go stale right after a commit; trust
  `.git/refs/heads/main` or `git show <sha>`.
- **The shape tripwires are load-bearing and fast: adding a field to
  `You` fails `test_monster_shape.py`'s YOU_FIELDS pin and the
  tokenizer's bare-access scan -- file the field in BOTH that list and
  conftest's `YOU_FIELDS` in the same wave.  The bare-access scan is
  stricter than it reads: every `.<FIELD>` of a You field must sit on
  a LITERAL `you(...)` call -- an alias like `u = you(mon)` then
  `u.uedibility` FAILS the scan; write `you(mon).uedibility` inline.
  `conftest.make_world` defaults a `You` extra onto a hand-built hero
  Monster.**
- The pytest runner can serve a STALE copy of a just-edited file; a
  `filesystem__move_file` rename forces a fresh load -- but the
  Wave-126/129 correction stands: the runner is NOT stale by default
  (it runs the CURRENT workspace files).  **Wave 134's correction:
  when a test result flips between runs with IDENTICAL inputs, the
  file on disk may be the version you EDITED but the run may still
  use the version you renamed -- settle it with a throwaway diagnostic
  that prints `inspect.getsource` of the live function, never with
  more assertion guesses.**
- **A `step()` test's rng stream is ORDER-FRAGILE (Wave 134, the
  wave's hardest debugging): the turn's per-turn upkeep (run_regions
  / tick_polymorph / tick_actor / regen_hp / tick_rings / tick_hunger)
  AND the monster turn's attack draws INTERLEAVE with the command's
  own draws, and the interleave depends on world state (the hero's
  hunger / hp / status counters decide which upkeep arms draw).  A
  SeqRng preset list guessed from the command alone is wrong more
  often than right.  The robust shape: an EVERY-DRAW stand-in (a
  class whose `randint(a, b)` returns a constant) + a CONTROL run of
  the same world through the producer directly -- the pin then tests
  the protocol (the pump carries the generator) and the applied world,
  not the stream arithmetic.  A `TraceRng` that records every
  `(a, b, value)` call settles the order in one run when the stream
  must be pinned exactly.**
- **A test rng stand-in that answers presets verbatim breaks the
  0-based house rule in BOTH directions (Wave 129): conftest's
  `SeqRng` answers `preset % x` for `rn2`, but its `randint(a, b)`
  returns the preset VERBATIM -- `rnd(x)` callers (`randint(1, x)`)
  must be fed C-shaped 1-based values (a d(1, 6) die of 5 is preset
  5), and `rn2(x)` callers (`randint(0, x - 1)`) are fed `preset % x`
  only through the `rn2` method.  Mix them up and the production code
  is never reached -- the failure looks "impossible".**
- **Flake8 is a test (Wave 129): F821 caught a missing import -- an
  untested arm's NameError is invisible to pytest.**  Run flake8 on
  every changed file BEFORE trusting "the suite is green".
- **The hero's hallucination state is the FIELD `hallucinating`
  (Wave 129), not `hallucination`.**  A fixture that sets a near-miss
  name sets a plain attribute and the gate reads FALSE silently.
- **Pinning an untested arm can expose DEAD production code
  (Wave 130): check which PORT field actually carries a C concept
  (the row identity is `mdata`, not `mnum`; `alive` is a FIELD, not
  `hp == 0`) before writing the pin.**
- **A masked mutation needs a STRENGTHENED pin, not a different
  mutation (Wave 132, REINFORCED by Wave 134 and TWICE by Wave 135):
  the trap monster arm's newcham-dropped mutation survived an
  `mnum`-only pin, the kick loop's death-break survived an hp-alive
  pin, and the death-ray arm's SeenResEvent mutation survived BOTH an
  event-list assert AND a seen-resistance assert.  The fix is the pin:
  assert the effect's OBSERVABLE (a C line the mutation would
  suppress).  **Wave 135's two masks, both reusable: (a) an EVENT-LIST
  assert on a SILENT intent is masked -- the driver applies the intent
  and `apply_seen_res` / `apply_unworn` / ... return NOTHING, so the
  observable is the WORLD WRITE, never the event list; (b) a world
  write through a `can_see`-gated writer loop is masked on a bare
  fixture -- `m_can_see_u` reads False without a vision matrix, so use
  the `test_monmove._fill_sight` recipe (`vision_recalc` + every
  square `viz_clear = True`) before asserting the write.**
- **A tracer must be returned from the top-level call too (Wave 129):
  a `sys.settrace(tracer)` whose tracer returns None for frames it
  does not special-case sees ONLY the module-level calls.**
- **A leftover-preset tripwire is NOT a tripwire (Wave 137):** a
  refusal pin whose rng carries an UNUSED leftover preset proves
  nothing -- the neuter mutation cham's, spends the preset and the pin
  still passes (it SURVIVED the first mutation check).  The shape that
  bites is the DRAW-FREE stream: preset EXACTLY the draws before the
  gate (the meatobj lottery) and NOTHING after it -- the neuter then
  raises IndexError on the gate's own draw.
- **The port's `pick_random_form` band walk reads polyok only, NOT
  the G_GENOD flag (Wave 137):** C's own pick walk (select_newcham_form
  / polyself's) skips genocided rows, so a C-side genocide STEERS the
  pick; the port's walk does not -- a partial-genocide fixture does
  not move the port's pick, and a refusal pin must genocide the WHOLE
  band (`range(0, SPECIAL_PM + 1)`).  The band floor is LOW_PM = 0
  (preset 0 lands row 0's first pickable row -- the giant ant; the
  ant is NOT a placeholder -- `is_placeholder` is the orc / giant /
  elf / human zombie-corpse set).
- **The map's `viz_clear` gates the DISPLAY, not `can_see`
  (Wave 137):** `vision.can_see` reads the hero's IN_SIGHT view
  array; a pin that needs `can_see == True` sets
  `w.vision.could_see[y][x] |= IN_SIGHT` after `vision_recalc`
  (test_meat's `_fill_sight` note records the shape -- the old
  "fill_sight = viz_clear" recipe never fed `can_see`).
- **The port's food-class rows carry no `otyp`
  (Wave 137):** `objects_defs._food` never sets one (C's
  GLOB_OF_GREEN_SLIME is a FOOD-class index), so
  `item.otyp == int(O.GLOB_OF_GREEN_SLIME)`-shaped arms are
  table-dead until the typed-foods wave -- check a food-arm pin's
  fixture against the OBJECTS row before debugging the arm.
- **A `SKIP:` row duplicated in a module docstring AND a function
  docstring closes as TWO ledger rows (Wave 137):** the ledger counts
  every `SKIP:` occurrence -- expect the row count to drop by the
  duplicate count, not by one (the pinned-count comment must say so,
  or the next wave mis-counts).  Wave 138's count: the `mon.c
  1636-1638` / `1717-1718` rows sat in the PROSE bullet list AND the
  function docstring AND at the code site (THREE occurrences each),
  and `monmove.c 1745` in the SKIP block AND at the code site (TWO):
  six rows from three C spans -- count occurrences, never C spans.
- **A ported arm can re-ground the previous wave's pins (Wave 138):
  the two Wave-137 cham pins asserted `res == 1` because the re-read
  arm was missing; when the arm landed, C's true answer on the SAME
  fixture was 2 -- the pins were re-grounded in the landing commit
  (the house rule: C wins, documented at the site, never silently).
  Before declaring a wave green, re-run the PREVIOUS wave's pins for
  the arm it touches -- a stale pin is a fact about the missing arm,
  not a defect of the new one.**
- **A SURVIVING cham masks the death-break assert (Wave 139, the
  Wave-134/132 rule again): the dog cham pin's `not died` assert
  SURVIVED the arm-neuter mutation -- a neutered pet never cham's AND
  a cham that survives (the ant's m_lev-0 HP floor roll + the
  fraction cap) is silent on an out-of-sight fixture.  The fix: the
  in-sight recipe (`_fill_sight` + the IN_SIGHT bit) + C's NC_SHOW_MSG
  line assert ("turns into a giant ant!") -- the line is the only
  observable a SURVIVING cham produces.  And the row-priority trap:
  a polyfood fixture's eater must RESIST poison (the genetic engineer
  row carries M1_POIS) or C's earlier POISON arm answers first --
  the `_pet_resisting_poison` helper in tests/test_dogeat.py is the
  shape (the frozen row through `dataclasses.replace`, mnum / mdata
  set TOGETHER).**

## 5. Next steps

**THE NEXT WAVE IS THE POLYMORPH WAVE'S PHASE-E PER-MODULE ARMS,
REMAINING (the system + the can_wear checks (Wave 133) + the kick
loop (Wave 134) + the death ray's form immunity (Wave 135) + the
genocide scroll's Unchanging exemption (Wave 136) + the m_consume_obj
polyfood / slimer newcham arm (Wave 137) + the monmove / meatobj
polymorph re-read arms (Wave 138) + the dogfood polyfood MANFOOD
arm (Wave 139) LANDED, 2892 green;
 CHANGES.md carries the wave records.  What is LEFT, in order:**

0. **The next arm is mthrowu's `mthrowu.c 1385-1389 -- needs poly`
   (`m_lined_up`'s Upolyd-concealment arm)** -- C's `m_lined_up`
   answers FALSE for a polymorphed monster whose form CONCEALS it (the
   ranged-attack gate).  The port's `core/mthrowu.py` carries the row
   in BOTH the module docstring AND the `m_lined_up` function
   docstring -- TWO ledger rows; C-check the span against
   `nethack_index/symbols/mthrowu.json` before writing.  Then
   invent's weight_cap Upolyd arms (`hack.c 4313-4323 -- needs poly`,
   the nymph / cwt / size scaling -- `invent.weight_cap`'s docstring +
   the module SKIP block carry it).  The dogmove vampshifter rows
   (dog.c 1093-1096 / 811-820) need the `cham` field the table still
   lacks -- close them as NAMED DIVERGENCES (no code); that is the
   LAST `poly`-token work after mthrowu / invent.
1. **The per-module Upolyd arms + the "no polymorph" docstring
   closures** -- the plan's §4 item 10 rule: each arm lands as its
   caller needs it, and the docstring line becomes "polymorph is
   ported; the arm is the caller's".  The live rows to keep an eye on
   (they are why `LANDED_SYSTEMS` has NO polymorph entry yet):
   dogmove's polyfood MANFOOD arm is CLOSED as Wave 139 (the
   `dog.c 1076-1079` rows closed -- the arm reads `monmove._polyfood`
   and the cham lands through the Wave-137 delegate); monmove's
   re-reads are CLOSED as Wave 138.  So what is left is: mthrowu's
   `m_lined_up` concealment arm (mthrowu.c 1385-1389, TWO rows),
   invent's `hack.c 4313-4323` weight_cap arms, and the dogmove
   vampshifter rows (the 1093-1096 garlic `is_vampshifter` disjunct
   and the 811-820 level-upgrade arm need the `cham` field, which the
   port's table still lacks -- close as named divergences).
   (kick.py's `dokick.c 183-223` row is CLOSED as
   Wave 134 -- its `_poly_kick_monster` / `_poly_kick_roll_to_hit`
   are the VOLLEY template; zap.py's `zap.c 4507-4510` row is CLOSED
   as Wave 135 -- its zhitu else-branch is the MESSAGE-ARM template;
   scrolls.py's `read.c 2929-2931` row is CLOSED as Wave 136 -- its
   Unchanging gate is the SILENT-STATE-ARM template; monmove's
   `mon.c 1421` + `1427-1431` rows are CLOSED as Wave 137 -- its
   `_m_consume_obj` arm is the GATED-DELEGATE template: the
   `can_polymorph` gate + the C-parameter-carrying `newcham`, the
   DRAW-FREE-stream refusal pin.)  When the LAST of them closes,
   add the `polymorph` / `poly` entries to `LANDED_SYSTEMS` in the
   same commit (the oracle-map test fails on a key with no rows --
   the Wave-118 rule).
2. **THEN the rest of the queue** (ARCHITECTURE.md item 4's own
   hand-offs included): the monster-AI residues, the genesis residue,
   PLAN-SPLEV.md, the endgame surface and the gods, one home per C
   function, and the ring / `#adjust` / loot-menu residue.  The L3
   trampoline (`mmove` / `_monster_turn` as generators) stays
   deliberately deferred (PLAN-MHITM-PURE.md §6).

**Wave-139 fixture notes (for the next polymorph-adjacent wave):**
the dogfood polyfood fixture is the DOG (mtame 2) eating a GENETIC
ENGINEER corpse through `dog_eat` -- the eater's row MUST carry
MR_POISON (the `_pet_resisting_poison` helper: the genetic engineer
row carries M1_POIS, so C 1073-1074's POISON arm fires FIRST
otherwise; the frozen row through `dataclasses.replace`, mnum / mdata
set TOGETHER).  The cham pin is the IN-SIGHT shape (`_fill_sight` +
the IN_SIGHT bit on the hero's view): the "turns into a giant ant!"
NC_SHOW_MSG line is the only observable a SURVIVING cham produces --
the pet SURVIVES (the ant's m_lev-0 HP floor roll + the fraction cap;
draws `SeqRng(99, 0, 1, 0, 1, 0, 1)` -- the lottery, the pick, the
newmonhp floor die's shape).  The refusal twin genocides the WHOLE
band (`range(0, 331)`) with the ONE-preset draw-free tripwire.

**Wave-138 fixture notes (for the next polymorph-adjacent wave):**
the cham re-read pin is the ONLY-observable shape: the Wave-137 cham
fixture (the cube + the genetic-engineer corpse at the cube's square,
`SeqRng(99, 0, 1)`) now returns 2 -- WITHOUT the re-read the walk-on
returns 1, so the return value alone is the tripwire.  On that bare
fixture the hero is NOT in sight (no vision matrix, no IN_SIGHT bit),
so the devour line is the "You hear a slurping sound." hear line --
the in-sight fixture (`_fill_sight` + the IN_SIGHT bit) is the OTHER
shape.  A refusal leaves `mdata` untouched, so the re-read is a no-op
and the refusal pin keeps its 1.

**Wave-137 fixture notes (for the next polymorph-adjacent wave):**
the polyfood fixture is the GELATINOUS CUBE devouring a GENETIC
ENGINEER corpse through `meatobj` (the port's table carries exactly
ONE AD_POLY row -- row 211; `meatcorpse`'s vegan gate skips the
M1_HUMANOID corpse first, C 1679).  The pick preset 0 lands the
giant ant (the band floor is row 0 -- `pick_random_form`'s walk starts
at LOW_PM = 0; the ant is NOT a placeholder -- `is_placeholder` is
the orc / giant / elf / human zombie-corpse set only).  The in-sight
observable is the hero's IN_SIGHT bit: `w.vision.could_see[y][x] |=
IN_SIGHT` (the map's `viz_clear` gates the DISPLAY, not `can_see` --
the test_meat `_fill_sight` note).  The refusal pin genocides the
WHOLE band (`range(0, 331)`) -- the port's pick walk reads polyok
only, NOT the G_GENOD flag (C's pick walk reads the flag), so a
partial genocide does not steer the port's pick.  A food-class item
carrying no `otyp` can never match `O.GLOB_OF_GREEN_SLIME` -- the
slimer / typed-foods gap.

**Wave-136 fixture notes (for the next polymorph-adjacent wave):**
the own-species genocide fixtures are
`make_world(hero=make_hero_poly(mnum=<the band's first genocidable's
pmidx>, hp=25, stuck=0), monsters=[...])` THEN `w.hero.mdata = cand`
(`World.hero` is a READ-ONLY property -- the hero goes through
`make_world(hero=...)`; `stuck=0` keeps the empty-SeqRng tripwire
intact).  The amulet wear recipe: an `Item` with the real otyp
(`O.AMULET_OF_UNCHANGING`, whose OBJECTS row oprop IS
`Prop.UNCHANGING`), `carrier` + pack + `owornmask = W_AMUL` (conftest's
`equip()` has NO amulet slot; `props.worn_properties` reads the ITEM's
mask).  `_genocidable_row(make_world())` probes the band's first pick
on a throwaway world (the scan is deterministic).

**Wave-135 fixture notes (for the next polymorph-adjacent wave):**
the form-immunity pin (`tests/test_breathc.py`'s water-demon test) is
the seen-res observable pattern: an observer `make_monster`, the
`_fill_sight` vision recipe, the bit PRE-SET on the observer, and the
assert is that the bit SURVIVES -- never that the event list lacks an
intent (the silent-intent mask, §4).  A form-row fixture is
`make_hero_poly(mnum=PM_NAMES.index("water demon"))` -- the demon / ghoul
rows need no `dataclasses.replace` overrides for predicate pins.

**Wave-134 fixture notes (for the next polymorph-adjacent wave):**
the form-row fixtures rebuild a `PerMonst` through
`dataclasses.replace` (the row is frozen; the `mnum` / `mdata` pair
must be set TOGETHER -- test_polymorph's module-docstring rule);
`tests/test_kick.py`'s `_poly_kick_hero` is the pattern (it passes
`stuck=0` to `make_hero_poly` -- the pit-timer die is not drawn on
the kick path, and a SeqRng stream would otherwise carry a phantom
preset).  The centaur family is the kick-form anchor (the plains
centaur's row: AT_WEAP + ONE AT_KICK 1d6; a TWO-kick volley pin
DOUBLES the kick row through `replace` -- the minotaur has claws /
butt, NO kick).  A `step()`-driven pin uses the every-draw stand-in
+ direct-control shape (§4's Wave-134 lesson), never a guessed
SeqRng stream.  `conftest.make_hero_poly`'s `stuck` parameter keeps
the death-suite default (10) intact.

**The `--retired` step is DONE (Wave 118), the marking pass is DONE
(Wave 117), the identification system part 1 is DONE (Wave 119), the
gold-detection scroll + the detection-map group are DONE (Wave 120),
the food-detection scroll is DONE (Wave 121), the all-class
`object_detect` core is DONE (Wave 122), the potion of seeing is DONE
(Wave 123), the appearance layer's `doname` BUC gate is DONE
(Wave 124), `object_detect`'s detector-gated arms are DONE (Wave 125)
and the map-overlay display half (`do_mapping` / `show_map_spot` /
the magic-mapping scroll) is DONE (Wave 126 -- the `read.c
2102-2154` row is CLOSED), the crystal ball (`use_crystal_ball` /
`furniture_detect` / `monster_detect` / `crystal_ball_vision`) is
DONE (Wave 127), the `oc_charged` ring rungs are DONE (Wave 128), the
scroll of genocide + the scroll of amnesia are DONE (Wave 129), the
self-genocide arm's missing test is CLOSED (Wave 130), the stinking
cloud -- the LAST scroll STUB, on the port's first gas-cloud / region
machinery (`core.region`) -- is DONE (Wave 131: the scroll
`seffects()` queue is EMPTY), the polymorph system + its callers are
DONE (Waves 131-132), the monmove / meatobj re-read arms are DONE
(Wave 138 -- the `res == 2` early exits LANDED, the monmove.c 1745
row a VERIFIED-NO-OP), the `worn.can_wear` form checks are DONE (Wave
133), the polymorph kick-attack loop is DONE (Wave 134 -- the
`dokick.c 183-223` row is CLOSED), the death ray's form immunity is
DONE (Wave 135 -- the `zap.c 4507-4510` row is CLOSED), the
genocide scroll's Unchanging exemption is DONE (Wave 136 -- the
`read.c 2929-2931` row is CLOSED), the m_consume_obj polyfood /
slimer newcham arm is DONE (Wave 137), the monmove / meatobj
re-read arms are DONE (Wave 138) and the dogfood polyfood MANFOOD
arm is DONE (Wave 139 -- the `dog.c 1076-1079` rows are CLOSED).
Stay on
the feature queue: the polymorph wave's phase-E per-module arms are
THE next wave (ARCHITECTURE.md item 4).
The candidate shortlist is `tools/list_skips.py --retired` (the
histogram is in Wave 118's CHANGES entry).

1. **The scroll STUB queue is EMPTY (Wave 131)**: every ported
   `seffect_*` handler has landed.  The wave's named skips that a
   LATER wave may want to revisit: the region-rects / monster-list
   machinery, the `clear_regions`-on-level-change hook (World.regions
   is a World field today; a goto_level hook must clear it), the
   fog-cloud ttl arm, the towel halving, the `region_dialogue`
   per-turn lines, and the getpos prompt layer itself (the
   decision-5 collapse -- the hero's own square).  The potion of
   seeing's non-hero drinker arm reopens with a monster-AI quaff arm.
   The detector arms' dormant leftovers stay named skips.  The ring
   rung's own leftovers stay named skips (the `vtense` row, the
   `shop-billing` row, the EXCLUDE_SELECTABLE collapse).
2. **Then the rest of the queue**: the remaining per-module Upolyd
   arms (the numbered list above), the monster-AI residues, the
   genesis residue, PLAN-SPLEV.md, the endgame surface and the gods,
   one home per C function, and the ring / `#adjust` / loot-menu
   residue.  The L3 trampoline (`mmove` / `_monster_turn` as
   generators) stays deliberately deferred (PLAN-MHITM-PURE.md §6).

**The feature queue is ARCHITECTURE.md's "Suggested next steps"**:
the polymorph wave's phase-E per-module arms (item 4 -- THE next
wave; item 9's `can_wear` form checks LANDED as Wave 133 and item 4's
kick loop as Wave 134), the monster-AI residues, the genesis residue,
PLAN-SPLEV.md, the endgame surface and the gods, one home per C
function, and the ring / `#adjust` / loot-menu residue.
The L3 trampoline (`mmove` / `_monster_turn` as generators) stays
deliberately deferred (PLAN-MHITM-PURE.md §6).

**Housekeeping (every wave):**
- keep this file to these 5 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (still open -- see §4's tooling note).