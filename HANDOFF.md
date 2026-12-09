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

**Current tree state (verified against git, Dec 9, the phase E
recovery round):**
**Wave 18 / PLAN-THROW phase E landed and committed this round** —
up and down.  The round BEFORE this one died mid-implementation:
it left `core/throw.py` with a phase-E docstring / import block but
NO functions (and the `flooreffects` import deleted while
`throwit`'s landing still used it — a broken tree), plus
`worn.is_metallic` / `hard_helmet` complete.  This round recovered
it: the `dz` dispatch (`_throwit_dz` = C 1581-1601, the `rn2(5)`
hitsroof draw spent at C's call site), `hitfloor` (605-647: IS_SOFT /
altar / `surface()` + seen-trap / `dropz`), `toss_up` (1255-1426:
the potion + breaktest arms NAMED until phase F — the object lands
INTACT; `harmless_missile` whole; the damage arm with the
`hard_helmet` cap and C's hitfloor-then-losehp order), `harmless_missile`
(1219-1248), `breaktest` (2639-2667), `ceiling` / `surface`
(dungeon.c 1724-1799), `_doname2`; the 8 phase E tests + the phase B
landing test re-grounded (C spends two draws on the up-throw); the
docs (CHANGES.md Wave 18, PLAN-THROW.md's status header / §1.1
monster_yields correction / ticked phase E, done/README.md).  Verified
before committing: pytest **1811 passed / 0 failures**, mypy clean
over **128 files**, black / flake8 clean on every touched file.  The
next act of the next session is **§5 item 2: PLAN-THROW phase F**
(breakage and the object-hit half).

**Landed waves (detail in CHANGES.md and each PLAN file):** Wave 18 /
PLAN-THROW phase E (up and down: `toss_up` / `hitfloor` /
`harmless_missile` / `breaktest` / `ceiling` / `surface`, the hitsroof
draw, the falling-object damage, 1811 green); Wave 17 /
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

**Not done:** PLAN-THROW phases F–H, the rest of Wave 6
(PLAN-INVENT C→E → PLAN-PICKUP), PLAN-BREATH, PLAN-KICK phase C
(`findit()` / `mfind0()` / the autosearch intrinsic; `dosearch0(1)`'s
`aflag` parameter exists, gated on `mfind0`).  Phase F is writable
today — `throw.breaktest` already landed with phase E (the gate
phase F builds `breakobj` / `breakmsg` / the `BREAK_EFFECTS`
registry around), and the potion / egg arms of `toss_up` are named
skips waiting for it (the phase E test
`test_the_potion_and_the_egg_land_intact_until_phase_f` is the
tripwire that notices when it lands).

## 3. Files to read first (for PLAN-THROW phase F)
1. `PLAN-THROW.md` §4 phase F — `breaktest` / `breakobj` /
   `breakmsg` / `hero_breaks` / `breaks`, `should_mulch_missile`,
   the `BREAK_EFFECTS` registry (the `FLOOR_EFFECTS` pattern), the
   crackable-armour arm (already-portable machinery:
   `worn.erode_obj(ERODE_CRACK)`), and the phase F test list (the
   potion-shatter-at-a-wall case).
2. `core/throw.py` — the phase E section (`hitfloor` / `toss_up` /
   `breaktest`): `hero_breaks` is the named skip inside `hitfloor`
   (C 642-643), the potion / breaktest arms of `toss_up` (C 1289-1336)
   are named skips, and `should_mulch_missile` is the named skip
   inside `thitmonst` / `throwit_mon_hit`'s `gone` flag.
3. `../NetHack/src/dothrow.c` 2474-2512 (`hero_breaks` / `breaks`),
   2537-2632 (`breakobj`), 2669-2711 (`breakmsg`), 2031-2058
   (`should_mulch_missile`) — never read the `src/` file whole.
4. `tests/test_throw.py` — the phase E section is the newest pattern;
   `test_the_potion_and_the_egg_land_intact_until_phase_f` must be
   RE-GROUNDED (with its C span documented) when the potion / egg
   arms stop landing intact.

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
  The phase E round died in the WORSE state: docstrings and imports
  written, functions not (and an import deleted that live code still
  used) — when a dirty tree shows phase-N docs, grep for the phase-N
  FUNCTIONS before assuming they exist; `python -c "import core.throw"`
  (or a quick pytest run) finds the broken import immediately.
- **An empty grep result is a fact; never re-issue the same query.**
  One round burned ~100 tool calls re-running an identical search that
  had already answered "no matches" ("`def vtense` is not ported").
  Record the empty result and move on.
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
1. ~~**PLAN-THROW phase D**~~ — **DONE** (Wave 17).
2. ~~**PLAN-THROW phase E**~~ — **DONE** (this round, Wave 18: a
   recovery round — the previous round left a broken half-implementation
   in the tree; see §2 and §4).  Then F–H.  G is the risky one:
   `mattacku`'s `range2` gate lands *before* the first ranged call
   site, and the pinned demo must draw exactly what it drew (a goblin
   with an empty pack must `thrwmu` → `None` with zero draws).
   **Phase F's reading list** is §3 (the `breakobj` / `breakmsg` /
   `hero_breaks` / `should_mulch_missile` spans, the `BREAK_EFFECTS`
   registry pattern, and the re-grounding of the potion / egg intact-
   landing test).  F is small and mostly mechanical: the gate
   (`breaktest`) already exists in the tree.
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