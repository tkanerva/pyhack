# Tooling addenda, Waves 230-255 (archived by Wave 264)

The per-wave sandbox / tooling notes that used to live in HANDOFF.md
section 5 item 8.  READ the relevant block before a wave that touches
the ledger, runs mutation checks, or fights the sandbox.

**Wave 230 notes:** `mypy_check__run_python` has NO `glob` (nor
`os` / `pathlib`) -- to scan the ledger across `core/*.py`,
enumerate the module names explicitly (a plain string list; the
dir listing is `filesystem__list_directory`), read each with
`read_text` and apply the `SKIP:` regex; grouping by the
cfile->group table from PLAN-SKELETON section 3 gives the per-group
histogram in ONE call (the fastest way to pick the next wave).
`filesystem__edit_file` silently ACCEPTS a no-op edit
(`oldText == newText`) inside a multi-edit call -- never use it
as a read-back check; use `mypy_check__run_python`'s
`read_text(...).count(...)`.  A mutation that SURVIVES is a pin
gap, not a tool failure: the `if drag.cause_delay:` mutant needed a
new pin (the nothing-moved drag) to catch.

**Wave 247 notes:** the unconditional `grow_up` tail (C 1115-1116)
runs on EVERY kill through `_mdamagem`, so EVERY existing kill pin
needs two extra draws (`rnd(victim m_lev + 1)` + `rn2(max_increase`
when > 1)); a pin whose budget was too loose SURVIVED the mutation
-- strengthen it to a STATE assertion (`max_hp == before + 1`), not
just the budget, and give the eater a real `m_lev` (the fixture's
`lev` keyword is the DUNGEON level, not the instance level --
`grow_up`'s threshold reads `m_lev`, default 0 -> threshold 4 ->
the gain clamps to 0).  The `_digestion_tail` returns a THREE-tuple
`(tail, agr_died, early)` -- the `early` flag is the wraith arm's
"dont grow up twice" signal (C 1106-1107 RETURNS before the
unconditional grow_up).  The dgst virtual corpse's `mksobj`
gender coin (C mkobj.c 1216-1223) runs REGARDLESS of `init` --
a neutral-gender victim spends its `rn2(2)`.

**Wave 248 notes:** the DEADMONSTER arm RETURNS before the
`damage = 0` tail (the rolled dice ride on the dead path -- pin the
input value, not 0).  The petrify pin needs a TINY defender (the
rock path in `apply_monstone`; the statue path runs `rndmonnum`,
~300 draws) AND a SEPARATE stealable item FIRST in the pack (the
wielded corpse must survive the theft so `mselftouch` reads it
through `MON_WEP`).  Build a `FixedRng` (randint / rn1 / rn2 / rne
/ choice) for the draw-fragile paths -- `SeqRng` lacks `rn1` / `rne`
and the statue / rock paths need them.  A non-nymph attacker
isolates the theft (no S_NYMPH rloc tail -> no draws).

**Wave 231 notes:** the ledger histogram MUST include
`core/levels/*.py` (~110 modules, 8 rows) plus `ui/console.py`,
`ui/prompts.py` and `main.py`, or the row count is 8 short and the
token count is off by the levels' 3.  `simplegrep__grep` also
matches `__pycache__/*.pyc` (the binary matches are noise -- use
`mypy_check__run_python`'s `read_text` loop for scanning `core/`).
`mypy_check__run_pytest`'s `keyword` filter is the cheap way to
run one gate's tests during a mutation check.  `filesystem__edit_file`
needs the FULL old text; for a long block rewrite,
`mypy_check__run_python` with `t.index(start) / t.index(end)` and
a slice replace is steadier than a giant oldText.

**Wave 233/235 notes:** a `SKIP:` row is only COUNTED when the marker
STARTS the line (after the indent and an optional `# `):
`iter_markers`'s MAYBE_RE is `^\s*(?:#\s*)?SKIP:`.  A scan with a
looser regex over-counts by ~4 rows -- compute the ledger pin from
the strict shape.  A mutation RESTORE that searches a generic line
(`    return True`) can match a dozen sites and the
`assert t.count(old) == 1` guard refuses -- scope the replacement by
slicing the function first (`i = t.index("def f"); j = t.index("def g", i)`).
`mypy_check__run_python` code is parsed by a restricted interpreter:
keep apostrophes out of single-quoted strings (write the docstring
text without the apostrophe character) or the whole snippet fails to PARSE.

**Wave 236 notes:** the ledger histogram must also include
`ui/web/*.py` (the first scan was one token short until it did).
`mypy_check__run_python` has no `subprocess` / `json` is
fine but the git tools live in `simplegit__*`.  A wholesale module
rewrite is steadier as ONE `write_text` of the assembled text than
a chain of `edit_file` calls; write the parts to
`core/<mod>.py.part<N>` and merge in one `read_text`/`write_text`
pass (drop the parts into `/Users/topik/llm_workspace/.trash`
afterwards).  When a draw-stream change re-grounds a suite, run the
file's tests, read the failing SeqRng index from the traceback, and
count C's draws from the source -- the new sequence is usually the
old one plus the new `exercise` / flee draw.

**Wave 237 notes:** `mypy_check__run_python` also has NO
`importlib` -- to inspect a module's data (e.g. a token tuple) use
`read_text` + a string scan, or run the real gate with the
`keyword` filter.  A ledger recount must use the STRICT marker
grammar (`tools/list_skips.py`'s MARKER_RE, both dash spellings)
over `core/**` + `ui/**` + `main.py` -- a looser regex over-counts.
`filesystem__read_file` cannot take `head` AND `tail` together;
use `simplegrep__grep` with before/after context for mid-file
spans.

**Wave 238 note:** `mypy_check__run_pytest` was DOWN for a whole
session ("XPC connection error: Connection invalid") while
`run_mypy`, `run_pyflakes`, `run_black` and `run_python` all
worked -- so a session can still verify statically: the ledger
recount runs in the sandbox (`read_text` over a list built by
walking `list_files`, with the strict MAYBE_RE / MARKER_RE), and
`run_black` on the changed files doubles as the formatting gate
(re-run `run_pyflakes` after it).  `mypy_check__run_python`'s
`list_files` wants the WORKSPACE-relative path (`pyhack/core`, not
`core`) and returns names only (no recursion).

**Wave 239 notes:** `mypy_check__run_pytest` was DOWN again (the
same XPC error) -- a static-only session (mypy + flake8 + black +
a sandbox ledger recount) cannot run the mutation checks, so they
are owed by the next session.  A sandbox loop that `read_text`s
~230 modules and regexes every line hits `Monty RuntimeError:
suspension limit 1000 exceeded` -- the ledger recount (a plain
`MAYBE_RE.match` per line, ~229 files) does NOT; but a nested
per-line `re.search` over all modules does.  Use `simplegrep__grep`
for cross-module identifier scans instead.
`filesystem__read_text_file`'s `head=N` re-reads a file from line 1
(calling `head=470` then `head=721` reads the file TWICE) -- use
`rust__read_source_lines` with `context_before`/`context_after` for a
mid-file span and read a doc file once.

**Wave 245 notes:** the bare `_adtyping` test driver does NOT apply
`mhm.damage` (production's `_mdamagem` does) -- do not "fix" it by
applying the damage (that double-applies and breaks the drli /
fire / tlpt pins); pin the scratch value instead.  A C global
threaded as a parameter (`gs.skipdrin`) must ride the PRODUCER's
return tuple (`(result, skipdrin)`), not a fresh scratch -- and a
loop-level gate needs a LOOP-level pin (the first mutation run
survived with no pin reading it).  A ledger recount MUST use the
strict MARKER_RE (the `SEP` regex accepts BOTH the em dash and the
ASCII `--`; a looser regex over-counts).

**Wave 241 notes:** the pytest tool is UP and the whole suite runs in
~30 s -- the mutation-check loop (neuter -> keyword-run -> restore ->
re-run) is cheap again.  A `SeqRng` that runs dry mid-arm raises
`IndexError: pop from empty list` AT THE DRAW SITE -- read the
traceback's last frame to find WHICH roll the pin forgot to budget.
`filesystem__edit_file`'s oldText must match the file's WRAPPING
exactly -- when it misses, copy the closest-lines echo verbatim or
split into smaller edits.

**Wave 249 notes:** a `from tests.test_kick import X` in a test
makes mypy resolve `test_kick` under TWO module names ("Source file
found twice under different module names") and the whole `run_mypy`
gate fails with exit 2 -- import test helpers FLAT (`from test_kick
import X`, the conftest shape).  A stale `.mypy_cache` does NOT
cause this error (the cache was cleared and it persisted) -- it is
the package-import shape, always.
`mypy_check__run_python`'s `next()` over a `list` works but the
sandbox rejects some builtin shapes -- use explicit `for` loops when
locating line indices.  `run_black` REWRITES files: re-run
`run_pyflakes` + the file's tests after it (the standing rule), and
re-run `run_mypy` before committing when black touched a file AFTER
the mypy run.

**Wave 252 note:** `mypy_check__run_python`'s `read_text` / `write_text`
are WORKSPACE-relative -- a project file is `pyhack/done/x.md`, NOT
`done/x.md` (a project-relative path silently writes OUTSIDE the
repo, at the workspace root).  Always prefix project files with
`pyhack/`.

**Wave 253 notes:** the ledger recount's RECURSIVE walk (a stack of
`list_files` dirs over `pyhack/core` + `pyhack/ui` + `pyhack/main.py`)
is the recipe that matches the pin exactly; a flat walk misses
`core/levels`.  A mutation gate whose two arms answer the same state
on the same tile is MASKED -- strengthen the pin by making the mutant
DIVERGE (move the object off the hero's square; make the hero
invisible so the mutant must draw).  The `mypy_check__run_python`
sandbox has no `importlib` -- load `tools/list_skips.py` by
re-implementing its regexes inline (the recount shape) or run the
real gate with `keyword=`.

**Wave 255 notes:** the sandbox's recursive `list_files` walk must
SKIP non-.py entries whose name contains a dot (a stylesheet /
data file raises "Not a directory" when pushed on the stack) -- the
guard is `"." not in name`.  A ledger recount that disagrees with
the hand arithmetic is the TREE's truth: re-count by token (the
per-token row lists) before editing the pin.
`mypy_check__run_black` reformats the test file too -- re-run
`run_pyflakes` on it after (the standing rule).

**Standing base (from the older waves, kept here for completeness):**
the pytest tool is BACK (Wave 216+); the flake8 tool is
`mypy_check__run_pyflakes` (no `run_flake8`);
`mypy_check__run_python`'s `read_text` / `write_text` is the clean
way to do a surgical string edit (assert `t.count(old) == 1` then
`replace`); `mypy_check__run_black` really REWRITES the files it is
given -- re-run `run_pyflakes` and the file's tests after it.  The
pytest runner's file view can lag the workspace for minutes (a
just-edited file executes as old bytecode -- when a run contradicts
the tree, RE-RUN once before debugging).  The ledger pin is a manual
edit in `tests/test_skip_markers.py` (count `SKIP:` OCCURRENCES
deleted, not sources: a docstring row plus its `# SKIP:` code comment
is TWO).  `simplegit__run_git_diff` wants the path RELATIVE to
project_root (`core/zap.py`, not `pyhack/core/zap.py`).  A
mutation-check RESTORE can silently fail in a parallel call --
restore and verify with a read-back in the SAME script, never in
parallel with another tool call.
