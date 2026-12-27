# TOOLING.md

The consolidated tooling / environment field guide for the pyhack project.

Collected 2025 from: the sandbox discoveries of the current session,
`done/HANDOFF-tooling.md` (the standing field guide, waves 156-208),
`done/HANDOFF-tooling-addenda-230-255.md`, and the "Tooling notes"
block of `HANDOFF.md` section 4.  The originals are left in place as
history; this file is the one to READ.

## `mypy_check__run_python` (Monty sandbox)

### `project_dir` path mounting (new this session)

- The `project_dir` parameter mounts a project folder as the sandbox
  root.  Example: `project_dir="pyhack/core"` mapped the folder to
  `/app` inside the sandbox and made its modules importable:
  `import isaac64` imported `pyhack/core/isaac64.py`
  (module `__file__` was `/app/isaac64.py`).
- Files directly under the mount root are importable by module name.
  Imports from sub-packages should also work if the mount root is on
  `sys.path` (not yet explicitly tested).
- NOTE: the file helpers (`read_text`, `write_text`, ...) remain
  WORKSPACE-relative even when `project_dir` is set.

### Disabled builtins and modules

These raise `NameError` (no error message softening):

- builtins: `dir()`, `vars()`, `eval()`
- modules: `os`, `pathlib`, `glob`, `importlib`, `subprocess`, `ast`
- `re.sub(..., <callable>)` raises TypeError (callables unsupported)

What IS available: `re` (importable), `json` (fine), and the injected
helpers `read_text` / `write_text` / `list_files` / `rename_file` /
`diff_file`.  No network, no env vars, no shell execution.

Heavy loops can hit `Monty RuntimeError: suspension limit 1000
exceeded` -- a nested per-line `re.search` over ~230 modules does, a
plain `MAYBE_RE.match` per line does not.  Use `simplegrep__grep` for
cross-module scans instead.

Locals do NOT persist between calls: reading the target file with
`read_text` at the START of the same script is required.

Parsing quirk (Wave 233/235): the snippet is parsed by a restricted
interpreter -- keep apostrophes out of single-quoted strings or the
WHOLE snippet fails to parse.

### Available workspace file helpers (pre-injected)

- `list_files(rel_dir)` -> `list[str]`: BASENAMES ONLY, NOT
  recursive.  Wants the WORKSPACE-relative path (`pyhack/core`, not
  `core`).
- `read_text(rel_path)` -> `str`
- `write_text(rel_path, content)` -> `None`: LIVE immediately, even
  when a later line of the SAME script raises -- re-read to confirm
  rather than re-running the write.  There is no top-level
  `write_text` TOOL (calling it as a tool fails with
  `KeyError('write_text')`).
- `rename_file(src_rel, dst_rel)` -> `str`: reported BROKEN in an
  earlier sandbox generation (`NameError: name 'shutil' is not
  defined`); it WORKED in the current session (moving TOOLING.md).
  If it fails again, fall back to read_text + write_text.
- `diff_file(file_a_rel, file_b_rel)` -> `str`
- For project code that must EXECUTE, write a real test file
  (`tests/test_zz_scratch_*.py`) and run it with pytest `paths=`;
  move it to the workspace `.trash` afterwards (no delete tool).
  With `project_dir` mounted, the sandbox CAN run project modules
  directly (see above) -- scratch tests may no longer be needed for
  simple probes.

### Introspection workarounds

- `dir()`/`vars()` unavailable: use `hasattr(module, "name")` /
  `getattr(module, "name", default)` to probe modules.
- No `importlib`: to inspect a module's data use `read_text` + a
  string scan, or run the real gate with pytest `keyword=`.
- No `glob`/`os`: enumerate module names explicitly (string list from
  `list_files`), read each with `read_text`.  A recursive walk must
  skip non-.py dotted names ("." not in name) or it raises
  "Not a directory".
- Bulk renames: `re.findall` to locate, then `text.replace(old, new)`
  in a loop.

## `mypy_check__run_pytest`

- Omit `paths` (the runner sandbox root may not match the workspace;
  its `paths` parameter has resolved BOTH ways historically -- if a
  `pyhack/tests/...` path is "not found", drop paths and use
  `keyword=`).  Always finish with the no-paths whole-suite run
  (~15-30 s).  A keyword run is ~2.5 s.
- `keyword=` is a pytest `-k` EXPRESSION (`"a or b"` works); it is a
  SUBSTRING match across the whole suite -- retire throwaway
  diagnostic matches before the final run.
- The failure report is cut from the HEAD: only the LAST ~8000 chars
  are shown.  Put the facts you need LAST, keep rng draw logs SHORT
  (log[:14] + a count), or collect facts into a small list and
  `assert not facts, str(facts)`.  For reading a measured value, one
  `assert False, repr(value)` per scratch test function works.
- The runner's file view CAN LAG the workspace for minutes: a
  just-edited file executes as STALE bytecode (`inspect.getsource`
  lies; only `dis` tells the truth).  Recipe: write, verify with
  mypy/flake8, commit, then run -- and when a run contradicts the
  tree, RE-RUN once before debugging.
- The tool has been DOWN for whole sessions ("XPC connection error:
  Connection invalid ... container system start") while the other
  checkers kept working.  A static-only session (mypy + flake8 +
  black + sandbox ledger recount) can still verify; owed mutation
  checks are noted for the next session.
- The sandbox cannot see the NetHack clone (`/work` is the read-only
  workspace root inside the runner; `NetHack/` is not mounted).  To
  measure dat-file data, COPY files into `pyhack/tests/_dat_tmp/`
  and read relative to `__file__`.

## `mypy_check__run_pyflakes` (flake8)

- There is NO `mypy_check__run_flake8` -- a call to it answers
  "Unknown tool".  This tool IS flake8.
- Runs from the workspace root (no project config), ignores E501
  only; pass the CHANGED files (workspace-relative paths).
- Pre-existing E203 noise in `core/hacklib_inflection.py`,
  `core/isaac64.py`, `core/vision.py`, `tests/test_breatha.py` -- do
  NOT "fix" (black reverts).  It also catches F811 duplicate imports.

## `mypy_check__run_black`

- REFORMATS the files it is given for real -- run flake8 and the
  tests AFTER black.
- Black RE-WRAPS long lines, so an exact-match edit prepared before a
  black run can miss afterwards.  Re-read the region after black
  before an exact-match edit; keep the `assert t.count(old) == 1`
  guard so a miss becomes a named failure, not a silent no-op.
- Black formats a call-bounded slice as `x[len(p) :]` -> flake8 E203
  (only E501 is ignored) -- bind the bound to a name first
  (`n = len(p)` then `x[n:]`).

## `mypy_check__run_mypy`

- `paths=[...]` runs may still print `annotation-unchecked` notes
  from unrelated files; the EXIT CODE is the verdict.
- A new module imported by `core.types` dies at conftest import time
  on ANY import-time error: run pytest on ONE small test file first
  before the full run.
- `from tests.test_kick import X` inside a test makes mypy resolve
  the module under two names ("Source file found twice under
  different module names").

## File-editing workflow (sandbox + historical `filesystem__*` tools)

- The clean way to do a surgical string edit: `read_text` at the
  start, `assert t.count(old) == 1`, `t.replace(old, new, 1)`,
  `write_text`.  A script that fails BEFORE the write leaves nothing
  half-applied.  Scope replacements by slicing the function first
  (`i = t.index("def f"); j = t.index("def g", i)`) when the target
  line appears many times.
- For LARGE block replacements, slice by `t.index(anchor)` and write
  back -- no fragile long oldText.  A wholesale module rewrite is
  steadier as ONE `write_text` than a chain of edits.
- A mutation-check RESTORE must be verified with a read-back in the
  SAME script -- never in a parallel tool call (parallel restores can
  silently fail).  Do NOT pair a file write with another tool call in
  the same block.
- Historical `filesystem__edit_file` notes (tool no longer present,
  kept for the pattern): exact match of whole lines incl. wrapping;
  ONE bad edit aborts the WHOLE list (all-or-nothing); edits apply in
  order; empty oldText inserts at the top; a no-op edit
  (oldText == newText) is silently accepted -- never use it as a
  read-back check; `dryRun` previews and writes NOTHING; a miss
  whose "closest text" looks identical is a one-character
  transcription slip; it tolerates stray `\r` and `\u2014` escapes.
- `filesystem__read_text_file` truncates at ~14k chars;
  `filesystem__read_file` cannot take head+tail together;
  `filesystem__append_file` can leak tool markup;
  `filesystem__move_file` moves whole directories;
  `filesystem__delete_file`/`delete_directory` need interactive
  confirmation (unavailable) -- move strays to the workspace `.trash`
  instead.
- Mid-file spans: `rust__read_source_lines` (workspace-relative,
  `context_before`/`context_after` up to 200 each -- over 200 is an
  ERROR, not a clamp).

## `simplegrep__grep`

- `max_matches` is a hard cap (pass an explicit 40 / 60 / 120).
- No multiline regex; matches inside `__pycache__/*.pyc` (binary
  matches are noise); works on the C clone (`NetHack/`).
- C macros live in `NetHack/include/*.h`, not `src/`.
- An empty result is a FACT -- never re-issue an identical query
  (even with changed parameters); note the source that answers and
  move on.  Batch import probes into one alternation.

## `simplegit__*`

- `simplegit__run_git_status` / `run_git_log` / `run_git_show` want
  `project_root="pyhack"`.
- `simplegit__run_git_diff(path)` wants the path RELATIVE to
  project_root (`core/zap.py`, not `pyhack/core/zap.py`).  On one
  file it is the cheap way to count ledger rows a wave closed (count
  removed `SKIP:` lines).
- `run_git_log` can go stale right after a commit; trust
  `.git/refs/heads/main` or `git show <sha>`.

## Environment facts

- The workspace the tools see is `/Users/topik/llm_workspace` (not
  `/home/topi/...`).
- There is NO shell-execution tool: `tools/list_skips.py` cannot be
  run directly (the validator is `tests/test_skip_markers.py`,
  `keyword=skip_marker`) and `nethack_index/tools/generate_index.py`
  cannot be run (`INDEX.md` is stale).
- There is NO delete tool: move strays to the workspace `.trash`.

## Project-specific check workflow notes

- Run flake8 and the tests AFTER black; run the full suite before
  each commit; the `tests/test_skip_markers.py` ledger pin is a
  manual edit in the same commit (`rows=NNNN (pinned NNNN)`).
- `SKIP:` markers: a row is counted only when the marker STARTS the
  line (after the indent and an optional `# `); the ledger counts
  OCCURRENCES, not sources (a docstring row plus its `# SKIP:`
  comment is TWO); use the STRICT grammar (tools/list_skips.py's
  MARKER_RE, both dash spellings) -- a looser regex over-counts.
  The histogram must include `core/levels/*.py`, `ui/console.py`,
  `ui/prompts.py`, `ui/web/*.py` and `main.py`.
- After any `tests/test_skip_markers.py` edit, run that test alone
  before committing.
- A draw-stream change re-grounds suites: run the file's tests, read
  the failing SeqRng index from the traceback, count C's draws from
  the source.  A `SeqRng` that runs dry raises
  `IndexError: pop from empty list` AT THE DRAW SITE -- the
  traceback's last frame names the roll the pin forgot to budget.
- A Tracer rng that logs every `(a, b, value)` draw is the cheapest
  draw-order / width probe.
- `simplegit` / git tooling and the pytest suite together form the
  verify gate: mypy clean, flake8 + black clean, whole-suite green,
  plus the mutation check the round actually made.

## Example usage (project_dir mounting, new this session)

Run with `project_dir="pyhack/core"`:

    import isaac64
    assert hasattr(isaac64, "Isaac64")
    rng = isaac64.Isaac64()
