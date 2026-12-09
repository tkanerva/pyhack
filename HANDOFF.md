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

**Current tree state (verified against git, Dec 9, the phase D round):**
**Wave 17 / PLAN-THROW phase D landed and committed this round** — `f`
+ launcher + quiver: `core/throw.py` gained `find_launcher` (C 446-465),
`autoquiver` (C 380-442, the four candidates and the pick order) and
`dofire` (C 468-586, the fireassist arms out with the command queue —
§3.14); `FireCommand(item_id, dx, dy, dz, shotlimit)` + the console's
`f` / `f<letter>` / `3f` spellings + the shared `f` question in
`ui/prompts.py` + the `step` wiring; 9 phase D tests + the keymap rows;
the docs (CHANGES.md Wave 17, PLAN-THROW.md's status header and ticked
phase D, done/README.md, README.md, main.py's help).  Verified before
committing: pytest **1803 passed / 0 failures**, mypy clean over **128
files**, black / flake8 clean on every touched file.  The working tree
was clean at the start of the round (no interrupted work to recover;
`ADDITIONAL_INFO.md` and `ui/web/__main__.py` remain the two known
untracked strays).  The next act of the next session is **§5 item 2:
PLAN-THROW phase E** (up and down).

**Landed waves (detail in CHANGES.md and each PLAN file):** Wave 17 /
PLAN-THROW phase D (`f` + launcher + quiver: `autoquiver` / `find_launcher`
/ `dofire`, the `FireCommand` + the `f` / `f<letter>` / `3f` spellings,
1803 green); Wave 16 /
PLAN-THROW phase C (the volley: C's dothrow.c 171-260 multishot block,
`endmultishot` 589-601, the `shot`/`shots` pair threaded through
`throwit`/`throwit_mon_hit`/`thitmonst`/`tmiss`, the miss ordinal —
C's `The()` strips the article, objnam.c 2210-2213; named skips in the
module docstring), **committed** (verified no-diff against HEAD at
40383d7, Dec 9); Wave 15 / PLAN-KICK phase B
(`a` / `core/lock.py`, C's `pick_lock`, c61a394); Wave 14 / PLAN-KICK
phase A (`#kick` / `core/kick.py`, C's `dokick`, 9053694); Wave 13
(worldgen, the cavern re-grounded under the fidelity rule, 0c7e69c);
Wave 12 (PLAN-SEARCH: `core/detect.py`, the `s` key, the 20-level
dungeon); Wave 11 (`ui/prompts.py`, the shared question ladder); waves
≤ 10 (the throw substrate `core/bhit.py` + phase B, the drop/wield wave
incl. `W_QUIVER`/`doquiver_core`, the round-3/4 review fixes, the
test-fixing session, the test verification round 564d1ad / fafe462).

**Not done:** PLAN-THROW phases E–H, the rest of Wave 6
(PLAN-INVENT C→E → PLAN-PICKUP), PLAN-BREATH, PLAN-KICK phase C
(`findit()` / `mfind0()` / the autosearch intrinsic; `dosearch0(1)`'s
`aflag` parameter exists, gated on `mfind0`).  Phase E is writable
today — it builds on phase B's minimal `dz` landings (`_throwit_dz`)
and phase F's breakage will replace the potion-shatter special.

## 3. Files to read first (for PLAN-THROW phase E)
1. `PLAN-THROW.md` §4 phase E — `toss_up` (`dz < 0`: the ceiling
   line, the boomerang / egg / potion specials reduced to what exists,
   `monster_yields`), `hitfloor` (`dz > 0`: `IS_SOFT` / altar /
   `surface()` / `hero_breaks` / `dropz`), the range-1 / range-0
   interactions (`u.dz` non-zero skips `bhit`), and the phase E test
   list.  Note the phase E/F interplay: E1's "an egg that hits the
   ceiling breaks" needs phase F's `breakobj` — reduce to the
   non-breaking specials first, as the plan's own item 1 says.
2. `core/throw.py` — `_throwit_dz` (phase B's minimal `dz != 0`
   landings) is what phase E replaces; `throwit`'s range block and
   the named-skip list in the module docstring are the contract.
3. `core/weapon.py` — `harmless_missile`'s inputs (the sling / leaf /
   scroll / cloth / bag classes) are phase F's, but `toss_up`'s
   egg / potion specials read the same object table.
4. `tests/test_throw.py` — `test_the_dz_landings_are_the_throwers_own_square`
   pins the CURRENT minimal behaviour and must be re-grounded (with
   its C span documented) when phase E replaces it; the phase D
   section is the newest pattern for a `f`-path test.
5. `../NetHack/src/dothrow.c` 1255-1426 (`toss_up`) and 605-647
   (`hitfloor`) — never read either `src/` file whole.

## 4. Key discoveries (lessons that still bind)
- **The 0-based `randint(0, n - 1)` convention is a house rule.**  For
  `core.rnd.Rng` it *is* C's `rn2(n)`.  Use the module's `_rn2()`
  adapter; a reviewer should grep for `randint(1,` as a bug class.
- **Verified tests are ground truth; a failing test is a core defect.**
  The suite was verified against `../NetHack` (564d1ad / fafe462).
  Tests that were never C-verified are the port's scene; when they
  disagree with a C-faithful core, the tests get re-grounded (documented,
  with the C span), never silently.
- **C's `rnl()` / `rn2()` cannot be called on the demo cave's rng**
  (`random.Random`).  New code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)` (`core.detect._rnl`,
  `core.throw._rnd` precedent).
- **A test that only asserts "a hit happened" tests nothing.**
  `SeqRng` presets are returned verbatim and every positive to-hit hits
  a 1, so `SeqRng(1, …)` hides bugs; pin die boundaries (e.g. 17 hits /
  18 misses).  Every latent fix needs a mutation check — a test that
  never saw a failure proves nothing.
- **An empty `SeqRng` is the tripwire** for draw-free paths (the
  single-throw, the normal crysknife); only gated paths draw.
- **A session can die after writing code but before committing.**
  Recovery pattern: run pytest / mypy / flake8, read every diff, commit.
  Trust the tree, not the docs — a plan header once claimed "landed"
  with no commit, and a verification round once claimed "clean tree /
  already committed" while 10 files sat uncommitted (recovered as
  7e36dbb).  Check for stray files (`.bak`, note files) before a
  recovery commit; `ADDITIONAL_INFO.md` is a known untracked stray.
- **Docs are not evidence — grep the tree.**  A plan row once mapped a
  C function to a same-named port function that didn't exist
  (`obj_no_longer_held`).
- **Damage/state changes go through the producer→event pattern.**
  Producers (`throw`, `kick`, `lock`, `uhitm`/`mhitu`) emit
  `DamageEvent` / `StatusEvent` intents; `rules.process_events` applies
  them.  Draws stay at C's call sites so the SeqRng suites count them.
- **C's `an()` is a real function** (`core.hacklib_inflection.an`,
  objnam.c 2138) — use it for articles, never a hand-written table; it
  reproduces C's quirks ("an xylophone") faithfully.
- **A raised depth default was safe only because level 1 is
  depth-independent**; `tests/test_worldgen_generators.py` generates
  every level for all three generators as the guard.
- **`shotlimit` / the shot counter are values, not globals** (the C
  `gm.m_shot` global becomes data threaded through the call chain).
- **Tooling notes (Dec 9 verification round):** `mypy_check__run_pyflakes`
  ignores E501 only — it does NOT ignore **E203**, so black's slice
  whitespace (`x[a : b]`) trips it in 3 files outside phase C
  (`core/hacklib_inflection.py`, `core/isaac64.py`, `core/vision.py`,
  7 hits total): treat those as pre-existing noise, do not "fix" them
  (black would revert).  `filesystem__search_files` globs match ONE
  path segment unless the pattern starts with `**` — use `**/*.bak` to
  scan for strays at any depth.  And the workspace's flake8 tool has no
  project_root parameter; pass paths relative to the workspace root
  (`pyhack/...`), and a nonexistent path (e.g. `pyhack/rules`) aborts
  the run with E902.  `simplegit__run_git_log` can go STALE: right
  after a successful commit it kept showing the pre-commit log (HEAD
  40383d7) while the repo's `.git/refs/heads/main` held the new sha
  (c1574fe) — when the two disagree, trust `.git/refs/heads/main` (or
  `git show <sha>` on the exact sha) over the log tool.

## 5. Next steps
1. ~~**Verify + commit PLAN-THROW phase C**~~ — **DONE** (Dec 9,
   recovery round; commit **7e36dbb**).  The earlier round's
   "nothing to commit / already committed in 40383d7" verdict was
   **wrong**: the tree held phase C's full diff uncommitted (an
   interrupted session's work).  This round re-ran the checks against
   the tree — pytest **1794 passed / 0 failures**, mypy clean over
   **128 files**, black clean (7 files unchanged), flake8 clean on the
   touched files (the 7 pre-existing E203s are outside them, §4),
   `**/*.bak` scan clean — and committed all 10 files with a recovery
   commit message.  Docs (`CHANGES.md` Wave 16, PLAN-THROW.md's status
   header and ticked phase C, `done/README.md`) were part of the
   interrupted session's diff and rode along in the same commit.
2. ~~**PLAN-THROW phase D**~~ — **DONE** (this round, Wave 17):
   `f` + launcher + quiver landed and committed; the reading list that
   follows is phase E's now.  Then E–H.  G is the risky one:
   `mattacku`'s `range2` gate lands *before* the first ranged call
   site, and the pinned demo must draw exactly what it drew (a goblin
   with an empty pack must `thrwmu` → `None` with zero draws).
   **Phase E's reading list** (PLAN-THROW.md §4 phase E + §3.6): the
   `toss_up` / `hitfloor` spans (dothrow.c 1255-1426 / 605-647) that
   replace `core/throw._throwit_dz`'s minimal landings, the `dz`-skips-
   `bhit` range rules, and the phase B/F interplay (the potion that
   breaks on the ceiling is phase E's test but phase F's `breakobj` —
   plan §4 E1 says "an egg that hits the ceiling breaks", which needs
   the break machinery; read §4 phase E's item list against what
   exists before writing).
3. **Then Wave 6's rest** (PLAN-INVENT C→E → PLAN-PICKUP), **then
   PLAN-BREATH** (`dobuzz`; `core/bhit.py` is the walker its beams
   migrate onto), **then PLAN-KICK phase C** (`findit()` / `mfind0()` /
   the autosearch intrinsic).
4. Interleavable small items: the 17 `read.c` `seffects()` STUBs, the
   full `mmove()` (monsters cannot open doors), PLAN-MAKEMON phase F's
   monster groups, `m_dowear`, the three pre-existing E704s in
   `core/weapon.py`.  Doc debt: rerun `nethack_index/tools/generate_index.py`
   (INDEX.md still lists makemon.c / mkobj.c / mkroom.c / shknam.c as
   unported); refresh the stale status headers of `PLAN-ARMOR.md`,
   `PLAN-EXPERIENCE.md`, `PLAN-INVENT.md`.
5. Keep this file to these 5 sections; keep every PLAN status header
   and `done/README.md`'s tables in sync in the same commit.