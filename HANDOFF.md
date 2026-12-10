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

**Current tree state (verified against git, Dec 10, the phase G
recovery round; tree clean at b863c98):**
**Wave 20 / PLAN-THROW phase G landed and committed this round** —
monsters that throw.  The round BEFORE this one died in the cleanest
failure mode yet: the FULL implementation (core/mthrowu.py, the 14
case test suite, the mhitu range2 gate, step's PHASE FOUR, the
weapon_check field) and PLAN-THROW.md's ticked phase G were in the
uncommitted tree, but CHANGES.md, done/README.md and this file were
untouched.  This round verified the tree exactly as left — pytest
**1832 passed**, mypy clean over **130 files**, flake8 and black clean
on every touched file; the dead round's plan-header claim ("1832
green, mypy clean over 130 files") held EXACTLY, no fixes were needed
— synced the docs (CHANGES.md Wave 20, done/README.md's baseline +
PLAN-THROW row, PLAN-THROW's status header's case count) and committed
as **b863c98**.  What landed: `core/mthrowu.py` (`thitu` /
`drop_throw` / `monmulti` / `monshoot` / `m_throw` / `thrwmu` /
`select_rwep` + `mon_wield_item` (the two fill-ins of core.weapon's
stubs, living in mthrowu because their only callers are) / `linedup`
/ `m_lined_up` / `lined_up` / the pack helpers; 17/28 ported, eleven
deferrals named in the module docstring; the flight walks in
`m_throw`, NOT on `core.bhit` — C's loop is its own, a documented
divergence), `Monster.weapon_check` (a documented divergence from C's
zeroed struct: the default is `NEED_WEAPON` so a kit monster arms on
its first ranged attack), `mattacku`'s `range2` gate (the melee forms
continue at range, `AT_WEAP` at range routes to `thrwmu`), and
`step._monster_turn`'s PHASE FOUR (an AT_WEAP monster that sees the
hero shoots after moving, through `process_events`; an unarmed
monster draws NOTHING — §6.2's tripwire pins the demo's byte-identical
path).  The next act of the next session is **§5 item 2: PLAN-THROW
phase H** (spit / gold / tether: `spitmu` / `spitmm`, the aklys return
flight, the cursed/greased slip roll).

**Wave 19 (the round before) / PLAN-THROW phase F** —
breakage and the object-hit half, committed at c93d494.  The round
before THAT died mid-implementation, with the phase F
functions, tests and a temporary debug file uncommitted, two broken
spots.  That round recovered it:
`breakobj` (2537-2632: the crackable-armour arm via
`worn.erode_obj(ERODE_CRACK)`, the `BREAK_EFFECTS` registry with the
luck / potionbreathe / lit-oil / pyrolisk / camera-demon arms NAMED,
`delobj` for the non-fracture entries), `breakmsg` (2669-2711, the
`BREAK_MESSAGES` registry), `hero_breaks` (2474-2494) / `breaks`
(2501-2512), `should_mulch_missile` (2031-2058), the `throwit`
landing breakage (1836-1849) + `_splash_lines` (1850-1859),
`hitfloor`'s `hero_breaks` tail (642-643), `toss_up`'s
hitsroof+breaktest branch (1267-1279) and breaktest arm (1291-1336,
the blindinc `StatusEvent`), `thitmonst`'s mulch consume (2278-2283)
and the egg / pie / venom / potion hit arms (2314-2323).  The
recovery round's own fixes: the dead round's **inverted mulch
semantics in comments and one test preset** (C 2047 `broken =
rn2(chance)` breaks on the NONZERO; the code was right, the comments
said "breaks on the 0" and the broken-arrow test's preset 0 actually
meant "survives" — fixed: the break test presets 1, the land test
0), the arrow-consume test re-grounded through the REAL `dothrow`
chain (a direct `throwit` on a carried arrow only pops
`world.items` — clearing the pack half is `freeinv` / `delobj`'s job,
which `throw_obj` runs before the flight), a mypy variance error in
`toss_up`'s early branch (`List[MessageEvent]` vs `List[Event]`),
and two F841s.  The 8 phase F tests, the re-grounded E/F tripwire
(`test_the_potion_and_the_egg_break_on_the_roof_phase_f`), the docs
(CHANGES.md Wave 19, PLAN-THROW.md's status header / ticked phase F /
§4 phase E corrections, done/README.md's row + baseline).  Verified
before committing: pytest **1818 passed / 0 failures**, mypy clean
over **128 files**, black / flake8 clean on every touched file.

**Landed waves (detail in CHANGES.md and each PLAN file):** Wave 20 /
PLAN-THROW phase G (monsters that throw: `core/mthrowu.py` 17/28,
`mattacku`'s `range2` gate, step's PHASE FOUR, `Monster.weapon_check`,
1832 green, b863c98); Wave 19 /
PLAN-THROW phase F (breakage + the object-hit half: `breakobj` /
`breakmsg` / `hero_breaks` / `breaks`, `should_mulch_missile`, the
`BREAK_EFFECTS` / `BREAK_MESSAGES` registries, the landing / roof /
hit-floor breakage arms, the `thitmonst` consume arms, 1818 green);
Wave 18 /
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

**Not done:** PLAN-THROW phase H, the rest of Wave 6
(PLAN-INVENT C→E → PLAN-PICKUP), PLAN-BREATH, PLAN-KICK phase C
(`findit()` / `mfind0()` / the autosearch intrinsic; `dosearch0(1)`'s
`aflag` parameter exists, gated on `mfind0`).  Phase H is writable
today.  Two stray `tests/test_dbg*.py.bak` files (the phase F and
phase G dead rounds' debug scripts, renamed out of pytest discovery)
sit untracked; they are safe to delete, but the tooling here has no
delete.  `ADDITIONAL_INFO.md` was a stray in an earlier round and is
now gone; the current untracked surface after b863c98 is just the two
`.bak` files.

## 3. Files to read first (for PLAN-THROW phase H)
1. `PLAN-THROW.md` §4 phase H — spit (`spitmu` / `spitmm`, `AT_SPIT`'s
   `mattacku` arm that phase G left a named skip), gold (the
   `m_throw` gold branch / `dmg_zap`-free coin damage), the tether
   (the aklys `return_from_mtoss` — the RANGE gate of `thrwmu`
   1241-1246 is already ported; the return flight is not), and the
   cursed / greased slip roll (C mthrowu.c 622-637, `rn2(7)` — phase G
   named it as phase H's item 4; the hero's `throwit` in `core/throw.py`
   shares the roll, check whether C shares it there too before
   duplicating).
2. `core/mthrowu.py`'s module docstring — the "Deliberate divergences"
   list is the phase H checklist: it names every skip phase G left and
   which of them phase H owns (`spitmu` / `spitmm`, the tether return,
   the slip roll).
3. `../NetHack/src/mthrowu.c` — never read it whole; the symbol spans
   are in `nethack_index/symbols/mthrowu.json`.  `spitmu` / `spitmm`
   are in `src/mhitu.c` / `spitem.c`.
4. `core/step.py` — PHASE FOUR (landed with phase G) is where the
   `AT_SPIT` shot will hang off the sight check; keep the demo's
   seeded game byte-identical for non-spitters.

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
  The phase F round died in the BETTER state: everything written,
  nothing committed, two tests red — the recovery is then verify,
  fix-forward, delete the debug strays, commit.  Two recovery
  lessons from it: (1) **C's `broken = rn2(chance)` breaks on the
  NONZERO** — the dead round's comments inverted it and one test
  preset followed the inversion; when a dirty tree's comments claim a
  semantic, re-read the C line, do not trust the comment.  (2) A
  consume test must go through the REAL command chain (`dothrow`):
  a direct `throwit` on a carried item only pops `world.items`, the
  pack half needs `freeinv` (`throw_obj` runs it before the flight),
  and the arrow's wsdam 1d6 spends a draw between the dieroll and
  the mulch roll — the SeqRng must carry ALL of C's draws.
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
- **A dead round's docs can be ahead of the tree, or behind it.**  The
  phase G round wrote PLAN-THROW's ticked header but NOT CHANGES.md /
  done/README.md / HANDOFF.md — so this file's "current state" was
  stale while the plan's was right.  Check git status FIRST: the diff
  tells you which half of the docs the dead round touched.  And the
  dead round's numbers may be exact — verify before "correcting"
  anything (the phase G round's "1832 green / 130 files" held to the
  digit; no fixes were needed).
- **Tooling notes (Dec 10, phase F recovery round):**
  `mypy_check__run_pytest`'s `paths` parameter is unreliable — with
  `project_root=pyhack`, both `tests/test_throw.py` (resolved against
  the workspace root, one level too high) and `pyhack/tests/
  test_throw.py` (reported not-found despite existing) failed; the
  reliable invocations are NO paths (full discovery, ~15 s) or
  `keyword=` to select one test.  The tool also does not surface the
  tests' stdout — for a debug script, collect the facts into a list
  and fail an assert whose message carries them.  There is no file
  delete tool: to retire a stray, `filesystem__move_file` it to a
  `*.bak` name (out of pytest's `test_*.py` discovery).

## 5. Next steps
1. ~~**PLAN-THROW phase D**~~ — **DONE** (Wave 17).
2. ~~**PLAN-THROW phase E**~~ — **DONE** (Wave 18).  ~~**PLAN-THROW
   phase F**~~ — **DONE** (Wave 19, recovery round).  ~~**PLAN-THROW
   phase G**~~ — **DONE** (this round, Wave 20: the cleanest recovery
   yet — full implementation + plan header uncommitted, docs and
   commit missing; verified as-is, docs synced, committed as b863c98).
   **Then phase H** (spit / gold / tether).  H's risk is the shared
   cursed / greased slip roll: C rolls it in `m_throw` (622-637) and
   the hero's `throwit` must be checked for the SAME roll before
   pyhack duplicates or shares it — get the C span first.  **Phase H's
   reading list** is §3.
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