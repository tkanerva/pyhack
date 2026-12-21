# HANDOFF tooling notes (archived from HANDOFF.md §4 at Wave 203)

The tooling / environment lessons of Waves 156-202, kept verbatim.

**Tooling (this environment)**

- **`black` RE-WRAPS long lines**, so an exact-match edit prepared
  before a black run can miss afterwards (Wave 196: a mutation
  restore's `assert t.count(old) == 1` answered 0 because black had
  split `loc_f = iswall if ... else iswall_or_stone` over three lines).
  Re-read the region after black before an exact-match edit; the
  count-assert is what turns the miss into a named failure instead of a
  silent no-op.


- **`mypy_check__run_python`'s `list_files(rel)` is NOT recursive** (it returns only the
  top-level entries of the directory) and `os` / pathlib are disabled in the sandbox:
  for a repo-wide "which files mention X" walk use `simplegrep__grep` (it takes a path
  and returns line numbers), not a Python loop.
- **A huge pytest `assert False, facts` message is cut from the HEAD**, not the tail
  (the runner keeps the LAST ~8k chars): print the summary lines LAST, and keep a
  recording-rng log SHORT (`log[:14]` + a count) -- a full draw log buries the facts.
- **The flake8 tool is `mypy_check__run_pyflakes`** -- there is no `mypy_check__run_flake8` (a call to it answers "Unknown tool").  It takes `paths` (workspace-relative).
- **`mypy_check__run_python`'s `write_text` is LIVE immediately**, even when a later line of the SAME script raises (a NameError at the trailing print still left the writes in place) -- re-read to confirm rather than re-running the write.
- **`mypy_check__run_python` reads and writes workspace files**
  (`read_text(rel)` / `write_text(rel, s)`, workspace-relative paths):
  the cheapest way to do a LARGE block replacement in HANDOFF.md / a
  docstring -- slice by `t.index(anchor)` and write back, no fragile
  long `oldText`.  There is no top-level `write_text` TOOL (calling it
  as a tool fails with `KeyError('write_text')`).
- **A `filesystem__edit_file` miss whose "closest text" looks IDENTICAL is a
  one-character transcription slip** (Wave 195: the file's
  `core/mkmaze.makemaz` was in the oldText as `core.mkmaze.makemaz`).  For
  HANDOFF / doc edits use `mypy_check__run_python` + `assert t.count(old) == 1`
  + `t.replace(old, new, 1)` + `write_text`: the assert names the broken
  edit before anything is written (a list of edits that fails writes
  NOTHING, so nothing is half-applied).
- **`filesystem__read_text_file` TRUNCATES at ~14k characters** (the
  1400-line HANDOFF.md came back cut off, "This is all you will get"):
  for a big file use `mypy_check__run_python`'s `read_text` + slice
  (print `f"{i+1}: {line}"` for the range you need) -- Wave 188 did
  that for HANDOFF §2-§5 and the C dat files.
- **`mypy_check__run_pytest`'s `keyword=` is a pytest -k EXPRESSION**
  (`keyword="quest_val or fill_levels"` works -- Wave 188 chained two
  suites in one mutation run).
- **`filesystem__edit_file` survives `\u2014` escapes** (a JSON edit
  can carry an em dash as `\u2014`; the written text is the character).
- `filesystem__edit_file`: the `dryRun` parameter PREVIEWS and writes
  NOTHING -- a printed diff is not a write (Wave 169 lost two edits
  that way: the diff looked applied and the file was unchanged; mypy
  caught it).  Omit `dryRun` (or pass false) on every real edit, and
  re-read the file when a later edit says "could not find exact
  match".
- **Never re-issue an identical query** (even after a non-empty result
  you already saw); an empty grep result is a fact -- note the
  port-side source that answers and MOVE ON.  Batch import probes into
  one alternation grep.  Prefer whole-file `filesystem__read_text_file`
  for port-side modules under ~700 lines.
- `mypy_check__run_pytest`: omit `paths` (the runner sandbox root does
  not match the workspace); select with `keyword=` (a SUBSTRING match
  across the whole suite -- a throwaway diagnostic also matches, retire
  it before the final run).  Always finish with the no-paths whole-suite
  run (~15-20 s).  A long failure message is cut at the HEAD: the
  runner shows the LAST ~8000 chars ("... showing the last 8000")
  -- so put the facts you need LAST, or collect them into a small
  scalar list and `assert not facts, str(facts)` (Wave 191 lost a
  probe's terrain/monster lines that way).  Keyword runs ~2.5 s.
- `mypy_check__run_pyflakes`: runs from the workspace root (no project
  config), ignores E501 only -- pass the CHANGED files.  Pre-existing
  E203 noise in `core/hacklib_inflection.py`, `core/isaac64.py`,
  `core/vision.py`, `tests/test_breatha.py` -- do not "fix" (black
  reverts).  It also catches F811 duplicate imports.
- `mypy_check__run_black` REFORMATS the files it is given: run flake8
  and the tests AFTER black.  Black formats a slice whose bound is a
  CALL as `x[len(p) :]` -> flake8 E203 (only E501 is ignored) -- bind
  the bound to a name first (`n = len(p)` then `x[n:]`).
- `filesystem__edit_file`: exact match of the whole line(s) in oldText
  (copy the tool's "closest text" echo verbatim when it misses); ONE
  bad edit aborts the WHOLE list (nothing written -- re-send fixed);
  edits apply in order; an EMPTY oldText inserts at the TOP; `\u2014`
  escapes work; dryRun previews.  It misses on CASE / wrapping as
  often as anything; oldText == newText is also a miss; a list mixing
  two files fails wholesale.
- `filesystem__read_file` cannot take `head` and `tail` together;
  `filesystem__append_file` can leak tool markup -- avoid it (use
  edit_file / write_file); end files with a newline (a `"\n"` append
  strips it; black adds one).
- **The pytest sandbox CANNOT see the NetHack clone** (`/work` is the
  read-only workspace root inside the runner; `NetHack/` is not
  mounted).  To measure dat-file data, COPY files into
  `pyhack/tests/_dat_tmp/` and read relative to `__file__`; move them to
  `.trash` when done.  A probe's assert message is truncated at the
  HEAD -- print facts in order.
- **The Monty sandbox's `rename_file` is BROKEN** (Wave 187): it raises
  `NameError: name 'shutil' is not defined`.  Use the
  `filesystem__move_file` tool for a whole directory (below), and
  `read_text` / `write_text` (workspace-relative) to copy files in.
- **`filesystem__move_file` moves a DIRECTORY too** (Wave 186): the
  whole 83-file `tests/_dat_tmp/` goes to `.trash/_dat_tmp_wNNN/` in ONE
  call (no 83 move calls, no leftover empty dir); restore it the same
  way.  `filesystem__delete_file` refuses (no interactive confirmation).
- The workspace the tools see is `/Users/topik/llm_workspace` (NOT
  `/home/topi/...`); `simplegit__run_git_status` wants
  `project_root="pyhack"`.  No shell-execution tool: `tools/list_skips.py`
  cannot be run (the validator is `tests/test_skip_markers.py`,
  `keyword=skip_marker`) and `nethack_index/tools/generate_index.py`
  cannot be run (`INDEX.md` is stale).  No delete tool: move strays with
  `filesystem__move_file` to `/Users/topik/llm_workspace/.trash`;
  `filesystem__delete_directory` cannot get the interactive
  confirmation, so an empty `tests/_dat_tmp/` dir is left behind
  after the dat copies are moved (git ignores it; harmless).
- `simplegrep__grep`: `max_matches` is a hard cap (pass an explicit
  40 / 60 / 120); no multiline regex; matches inside `__pycache__/*.pyc`;
  works on the C clone.  C macros live in `NetHack/include/*.h`, not
  `src/`.
- `rust__read_source_lines`: workspace-relative paths with
  `context_before` / `context_after` up to 200 each (over 200 is an
  ERROR, not a clamp).
- `simplegit__run_git_log` can go stale right after a commit; trust
  `.git/refs/heads/main` or `git show <sha>`.
- **The pytest runner's file view can lag the workspace for minutes** (a
  just-edited file executes as old bytecode; `inspect.getsource` lies --
  only `dis.get_instructions` tells the truth).  Recipe: write the code,
  verify with mypy / flake8, commit, then run the suite.  Wave 166 saw
  it again: a freshly-added module ran as STALE bytecode (the registry
  pin failed although the import list carried it) -- when a run
  contradicts the tree, RE-RUN before debugging.
- **The shape tripwires are load-bearing**: adding a field to `You`
  fails `test_monster_shape.py`'s YOU_FIELDS pin and the bare-access
  scan -- file it in BOTH that list and conftest's YOU_FIELDS.  Every
  `.<FIELD>` of a You field must sit on a LITERAL `you(...)` call
  (`you(mon).uedibility`, never an alias).  A new `Monster` field goes in
  MONSTER_FIELDS.
- **A `step()` test's rng stream is ORDER-FRAGILE** (per-turn upkeep +
  monster-turn draws interleave with the command's own): use an
  EVERY-DRAW stand-in + a CONTROL run, or a `TraceRng` that records
  every `(a, b, value)`.  A leftover-preset tripwire is NOT a tripwire
  -- the shape that bites is the DRAW-FREE stream.
- **Flake8 is a test** (F821 caught a missing import).  Run it on every
  changed file BEFORE trusting "the suite is green".
- Counting markers without a shell: a THROWAWAY `tests/test_zz_tmp_*.py`
  that imports `tools/list_skips.py` and `assert False` with the counts
  in the message, then move it to `.trash`.
- **Wave 174's probe lesson:** when a pin fails in a way that
  contradicts the code you just read, suspect YOUR OWN ASSUMPTIONS
  before the sandbox -- the Wave-174 round spent a dozen probe runs on
  a `selection.negate()` that was never a flip (C's no-arg arm is a
  whole-map `clear(1)`); the dis / bounds / map dumps were all
  correct, the MODEL was wrong.  A probe that builds the world TWICE
  in one test (the `_build` helper + a manual `Des`) compares two
  DIFFERENT rng streams -- keep a probe to ONE build, and replay the
  program's exact call sequence when you need its intermediate state
  (a `des._dbg`-style hook on the module, removed before the commit).
- **The Wave-175 row-index lesson:** counting table rows with a source
  regex (a `\n    _name(` pattern) MISCOUNTS -- the Wave-175 round read the
  helm-of-brilliance otyp as 97 (a regex over objects_data.py) and
  built a whole "unresolvable id" workaround on it; the DIRECT walk of
  `OBJECTS` answered 96 and the id resolved cleanly.  NEVER derive a
  table index from a source regex -- walk the table at runtime.
- **The pytest runner SWALLOWS `print()` output** (Wave 180): a probe
  that `print`s its dump shows NOTHING in the runner's report -- the
  working probe shape is `assert False, "\n".join(facts)` (the facts
  ride the failure message).  One probe test per level (the runner
  shows the FIRST failure only), keyword-run each.

- **The sandbox's `list_files` / `read_text` read the WORKSPACE
  ROOT, not the project (Wave 183):** `read_text("nethack_index/
  symbols/dungeon.json")` works; `read_text("pyhack/...")` is the
  project-relative form; `../nethack_index/...` is REFUSED ("path
  outside project root").  The symbol index JSONs are `{"functions":
  [{name, span, ...}]}` -- walk `d["functions"]` for a name -> span
  lookup (the cheapest C-span source; grep line numbers are the JSON
  line, not the C line).

- **`filesystem__edit_file` MANGLED a fragment row TWICE in a row
  (Wave 180):** an edit whose oldText / newText differ only in a
  backslash-escape (`r"..."` prefixing) dropped the row's trailing
  characters and a follow-up fix dropped the NEXT row's too.  When a
  fragment row must change, do the whole `_MAP_ROWS` block through
  `mypy_check__run_python` (slice by `t.index("_MAP_ROWS = (")`,
  rewrite the rows, write back) and re-verify EVERY row's width +
  byte-comparison against the `tests/_dat_tmp/` copy in the SAME
  call.  The raw-string form (`r"..."`) is the W605 fix for a
  backslash-in-fragment row (Tou-strt's `\`, Tou-loca's `\.`).

- **A sandbox edit is live immediately** (Wave-175): the
  "stale bytecode" lag did NOT reproduce -- an edited module ran its
  new code on the next pytest run (verified with
  `inspect.getsource`).  When a probe contradicts an edit, re-run
  ONCE, then suspect the model (the Wave-174 rule), not the sandbox.

- **A mutation-check RESTORE can silently fail (Wave 181):** a
  two-edit restore call (restore edit A + apply mutation edit B) left
  edit B APPLIED and edit A's restore LOOKED applied in the diff --
  the next full-suite run showed the mutation's failures.  After
  EVERY mutation restore, re-read the mutated line (`rust__read_source_lines`)
  before trusting the restore; a failed restore shows up as a
  full-suite failure that looks like a NEW bug.

- **`filesystem__edit_file` aborts the WHOLE list on one bad edit
  (re-confirmed Wave 181):** a multi-edit call where one oldText
  missed wrote NOTHING (the tool's echo showed the closest text);
  re-send with the echo's exact text.  The same call's earlier
  edits are NOT applied -- re-check the file state after any miss.

- **The topology's branch end1 / end2 placement runs AFTER the
  placement walk (Wave 182):** C's `add_branch` is reached through
  `init_dungeon_set_depth` (the depth computation's caller, dungeon.c
  966), which runs after `init_dungeon_dungeons`' num_dunlevs roll and
  after the placement walk -- the branch records' end1 / end2 are
  complete before the depth computation and the fixup.  The port keeps
  ONE pass (the module's step 5b); do NOT "fix" it by moving the
  branch records earlier (the chainlevel reads would then see the
  unplaced protos).

- **A collision scan whose seed never collides is MASKED (Wave 182):**
  `parent_dlevel`'s branch-collision do-while (dungeon.c 426-434)
  survived dropping the whole scan -- the probe seed's branch bases
  (Mines 3, Sokoban 7, Quest 13, Ludios 18, Gehennom 27, planes 1,
  Vlad 9) never land on each other, so the scan's first pick is always
  clean.  A boundary seed (two branches sharing a base) would catch
  it; record the masked mutation, do not build a synthetic-collision
  pin (the C data has no such case).

- **A clamp on a field no data record exercises is MASKED (Wave 182):**
  `_read_entry`'s positive clamp (C 952-953) survived -- every data
  record's entry is either 0, negative, or within its depth.  Same
  shape: the mutation is unobservable in the DATA, not in the code.

- **The maze walkers' `flags = 0` half is unobservable (Wave 184):**
  C's `walkfrom` / `mazewalk` write `levl[x][y].flags = 0` alongside
  the typ; the port's `Tile` has NO generic `flags` field (C's rm.flags
  is the altarmask / wall_info overload, split into `Tile.altarmask` /
  `Tile.wallprop`), so the maze walkers carry the typ write only (the
  named divergence at `core.mkmaze._write`).  C's `okay()` only admits
  a move into a STONE square, so a carved square is never re-admitted
  -- the IS_DOOR guard is belt-and-braces, NOT a loop terminator.
- **`fill_empty_maze` reads the GLOBAL `gx.x_maze_max` / `gy.y_maze_max`
  (decl.c 840/853: `(COLNO-1) & ~1` / `(ROWNO-1) & ~1`), NOT the des
  frame's maze bounds (Wave 184):** `lspo_map`'s fragment placement does
  NOT touch the globals, so on a small test map the frame's bounds make
  `mapfact` huge and the stock loops run forever (the port's first draft
  hung on exactly that).  The port reads `(map_.width - 1) & ~1` /
  `(map_.height - 1) & ~1` -- the C truth.
- **`maze1xy` on an all-STONE map ALWAYS gives up (Wave 184):** C's
  `is_ok_location(x, y, DRY)` needs `space_pos(typ)` (typ > DOOR), and
  STONE is NOT space_pos -- so a solid level's stock picker exhausts its
  2000 tries and answers the LAST draw (an even square is possible).
  A `maze1xy` pin must CARVE ROOM squares first (the real mazewalk
  callers run on a carved level); a humidity=0 pin on a solid map tests
  the give-up path, not the picker.
- **A loose "corridor near the start" pin MASKS the mazewalk parity
  bump (Wave 184):** walkfrom from an odd/odd start reaches only
  odd/odd cells (2-square steps), so the parity-bump WRITE square
  (odd/even, e.g. (35,8) for a west walk from (36,8)) is written ONLY
  by the bump -- pin THAT square's terrain to catch the bump's
  direction.  The first draft's `any(|rx-35|<=4 ...)` corridor pin
  SURVIVED the x-bump direction flip.
- **The `fill_empty_maze` threshold pin needs a seed ABOVE BOTH
  thresholds (Wave 184):** the C gate is `mapcount > mapcountmax//10`
  (140 on an 80x21 map); a `//2` mutation threshold is 702 -- a seed
  between them (e.g. mapcount 644) survives the mutation.  Unmark a
  region large enough to sit above BOTH (the port's pin unmarks y<=12,
  mapcount 988).
- **The topology is rng-parameterised, never a global (Wave 182):**
  `init_dungeons(world, rng)` takes C's global seed as a parameter;
  every draw (chance gates, num_dunlevs rolls, placement picks, the
  branch walk) rides it in C's order.  The module docstring carries
  the draw-order notes -- keep them when adding a draw.

- **The demo / mklev worlds keep the linear behaviour on purpose
  (Wave 182):** dnum 0 IS The Dungeons of Doom; `depth` /
  `level_difficulty` reduce to `world.lev`; `world.uz` tracks
  `world.lev` (goto_level keeps the pair in step).  A world that ran
  `init_dungeons` reads the topology; a world that did not keeps the
  old answer -- the two shapes coexist by design (`rules.
  level_difficulty` delegates on `world.dungeons`).

**Tooling notes (Wave 201):**

- `mypy_check__run_python`'s `list_files(rel_dir)` returns BASENAMES
  only (no paths) and the sandbox cannot run project code: use
  `read_text("pyhack/<dir>/<name>.py")` for files and pytest for
  anything that must EXECUTE the port.
- The pytest tool truncates its report at ~8000 chars: to read a
  measured value (the level-pin re-grounding workflow), write a scratch
  `tests/test_zz_scratch.py` with ONE `assert False, repr(value)` per
  test function and run it with `paths=` -- then move the file to
  `/Users/topik/llm_workspace/.trash/` (there is no delete tool).
- `filesystem__edit_file` is all-or-nothing: if one edit in the list
  misses, NOTHING is written (re-read the closest lines the error
  quotes and retry).
- `simplegit__run_git_diff(project_root, path)` on one file is the cheap
  way to count the ledger rows a wave closed (count the removed
  `SKIP:` lines -- a row can sit in a docstring AND as a `# SKIP:`
  comment, and both are counted by the scanner).
- The full suite is ~30 s; run it before each commit, and remember the
  `test_skip_markers.py` row/token pin is a manual edit in the same
  commit (`rows=NNNN (pinned NNNN)`).

**Tooling notes (Wave 208):**

- `mypy_check__run_python` has no `ast` and no `subprocess`, and
  `re.sub(..., <callable>)` raises TypeError -- for bulk renames use
  `text = text.replace(old, new)` in a loop (and `re.findall` to
  locate the keys).  Reading the target file with `read_text` at the
  START of the same call is required (the locals do not persist).
- `mypy_check__run_mypy(paths=[...])` still prints `annotation-
  unchecked` notes from unrelated files; the exit code is the
  verdict (`exit 0 = no issues`).
- A new module that is imported by `core.types` (as `core.role` is)
  dies at conftest import time on ANY import-time error: run
  `run_pytest` on ONE small test file first (that is enough to catch
  it) before the full run.
- `filesystem__edit_file` tolerates stray `\r` characters in oldText
  (a JSON-escaping slip still matched a multi-line block).  Use
  `dryRun: true` to check a multi-edit block before applying it.

## 5. Next steps

