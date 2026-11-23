# HANDOFF

## 1. Task & scope
Port NetHack (C, cloned at `../NetHack`) to pyhack, following the
PLAN-*.md specs and ARCHITECTURE.md's "Suggested next steps" queue.

This session executed the queue's next item on the user's instruction:
**PLAN-THROW phases 0 and A**, plus the seven doc corrections the
previous session's audit asked for (and the two stale rows it named in
`PLAN-BREATH.md` / `done/README.md`).  Phase 0 is the substrate audit
and the helpers nothing else owned; phase A is `core/bhit.py`, the
flight walker both throwing halves call.  **No throwing behaviour is
in the tree yet** — there is no `core/throw.py`, no `core/mthrowu.py`
and no `t` / `f` command.

## 2. Status
**Done (this session):**

- **`core/bhit.py`** (phase A): `BhitType` (all six C
  `bhit_call_types` names, C's order; the four the throw path does not
  use raise `NotImplementedError` naming their wave), `Flight`
  (`pos` / `target` / `blocked` filled by the walker; `destroyed` /
  `returned` reserved for phases F / H), `closed_door` (C's
  `D_CLOSED | D_LOCKED` mask, *not* `Tile.is_door_open`),
  `blocking_terrain` (C's `mthrowu.c` 1281-1288 — one predicate, one
  home; `core.mthrowu` will import it) and `bhit()`.  The walk keeps
  C's asymmetries: the map edge and the blocking terrain back the
  missile off one square, a sink and a wall of water *are* the landing
  square, an ordinary pool is not a stop at all, and the first living
  monster ends the flight.  **The walker takes no rng at all** — C's
  two thrown-path draws (the rock skipping across a pool, the web at
  `!rn2(3)`) need terrain no generator makes, so both are named and
  empty rather than silently rolling.
- **Phase 0's helpers:** `weapon.throwing_weapon` + `_THROWING_WEAPONS`
  (dothrow.c 1429-1438); `invent.mshot_xname(item, shot, shots)`
  (objnam.c 1088-1102, the `gm.m_shot` global becoming two parameters);
  `hero.mdata = MONS[PM_HUMAN]` in **both** hero constructors
  (`worldgen._make_hero` and `conftest.make_hero` — the plan named only
  the first); `conftest.equip(world, mon, item, wield=, quiver=)`;
  `worldgen._stamp_weights` (the `obj->owt = weight(obj)` mksobj stamp
  the hand-built demo items never got — the `owt == 0` trap) and the
  `weapon_check` constants renumbered to C's values (`NO_WEAPON_WANTED
  = 0` first; all seven existed with an invented order's numbers).
- **The single behavioural ripple of `hero.mdata`:** `could_seduce`
  becomes live (a nymph can seduce a human hero), and its test now
  asserts that; `passiveum`'s scan finds `NO_ATK` (0 dice, no branch,
  no draw) and `uhitm.hmonas` needs a human monster (none is
  generated), so no other suite moved.
- **Tests:** `tests/test_bhit.py` (20 cases), `tests/test_throw.py`
  (the substrate tied together: `dmgval` against the hero's row, the
  range arithmetic against real table weights, `equip`, the volley
  name), plus cases in `test_weapon.py` / `test_invent.py` /
  `test_worldgen.py`.  **1523 → 1555 tests green**, `mypy` clean over
  113 files, `flake8` / `black` clean on the touched files.
- Docs in the same commit: this HANDOFF, CHANGES.md ("The throw
  substrate"), PLAN-THROW.md (the status header, the seven
  corrections + the two naming nits, the phase 0 / A ✅ marks, the new
  §5.14 / §5.15 divergences, the audit's corrective notes in §2, and
  the §6 / §7 / §8 updates), PLAN-BREATH.md (§2.7 and its needs rows —
  `stop_occupation` is **not** missing), done/README.md (the
  PLAN-THROW row, the order item and the baseline line) and
  ARCHITECTURE.md (queue items 3 and 7).

**Not done:** everything in PLAN-THROW phases B–H.  In particular the
`t` key is still bound twice (`ui/console.py:270` take-off with a
letter, `:223` a lone `t` for talk) and both collisions move together
in phase B (`t` → throw, talk → `#talk`); `ok_to_throw`'s
`check_capacity()` is a *named* skip until PLAN-INVENT D; `thitmonst`
must EMIT `DamageEvent`s (`uhitm` is the producer; `hmon_hitmon` is a
raising STUB); and `core/bhit.py`'s four unported call types stay
unported until the beam work.

## 3. Files to read first
1. `core/bhit.py`'s docstring — the whole C `bhit` reduction, which
   arms are kept and which are named-deferred, and why the walker
   takes no rng.  The module is the wave's model: a pure walker that
   returns a value and mutates nothing.
2. `tests/test_bhit.py` — the five exits the plan names plus the C
   asymmetries (back-up vs no-back-up), built with `conftest.make_map`
   and `make_monster`; every case is a `Flight` equality.
3. `tests/test_throw.py` — the substrate in one place, including the
   `owt` arms (a stamped boulder flies 1 square, an unstamped one 6):
   that is the shape phase B's range function should keep.
4. `PLAN-THROW.md` §2 (corrected "where pyhack stands"), §3.8-§3.10
   (the keymap, the hero's type, the `weapon_check` enum) and §5.14 /
   §5.15 (the two new divergences) before writing phase B.
5. `core/drop.py` — the pattern phase B's `throw_obj` should follow
   (`freeinv` → the slot clears → `place_object` → `stackobj`, the
   single writers, `assert_item_locations` after every mutation).

## 4. Key discoveries
- **The audit was right that the substrate is sound, and right that
  the plan's own claims had drifted — but two of its corrections were
  themselves off.**  `MONS[PM_HUMAN]` is a real row (it said so), and
  `stop_occupation` exists (it said so); but there is no
  `NEED_NOTHING` in C (the enum is the seven monst.h values, and all
  seven already existed with *wrong numbers* — `NEED_WEAPON = 0`,
  `NO_WEAPON_WANTED = 6` — which no test could catch because nothing
  read them).  The lesson is the plan's own: grep the C, not the plan
  and not the audit.
- **A walker with no rng is a better walker.**  C's `bhit` draws twice
  on the thrown path, both times for terrain that exists in C and not
  in pyhack (a pool for a skipping rock, a web).  Rather than thread
  an rng through the signature "for later", the port names both
  branches and keeps the function a pure function of (world, start,
  delta, range, kind) — the day a web or a pool-side throw exists, the
  draw arrives with the terrain that needs it.
- **The C stop tests are not symmetric, and the asymmetry is the
  behaviour.**  `!ZAP_POS(typ) || closed_door` and the map edge restore
  the previous square (the missile stops *in front of* the wall); a
  sink, a wall of water and a lava wall `break` on the square itself
  (the missile stops *in* it, and `throwit`'s floor handling — the
  "sinks in the water" lines — is what happens next).  Getting this
  backwards would land every thrown dagger one square inside every
  wall.
- **`closed_door` is not `Tile.is_door_open`.**  C's macro is
  `D_CLOSED | D_LOCKED`; the port's passability helper also treats
  `D_TRAPPED` as shut.  Two questions, two predicates — the same trap
  shape as PLAN-DROP's `W_ARMOR | W_ACCESSORY`.
- **`hero.mdata` was one line and one ripple.**  `could_seduce` was
  the only production-reachable consumer that changed answer (and it
  has no production caller); its test pinned the old "the hero has no
  type" assumption and now pins the new one.  `passiveum` is safe
  *because* `PM_HUMAN`'s non-weapon attacks are `NO_ATK` — 0 dice, so
  no rng draw moves — which is exactly the kind of thing to check
  before setting a type on a global-ish actor.
- **`owt` was the wave's only silent-data trap and it is now closed at
  the source.**  `weight()` existed and worked; the demo's items just
  never called it.  Stamping in the genesis (both constructors) keeps
  the throw path free of `owt == 0` special cases, and the test asserts
  both arms so the trap cannot come back quietly.
- **The flake8 tool of this environment ignores E131/E302/F401/E501/
  E741/E203/W503** (`.local/libexec/mypy_check.py`), and the commit
  tool runs flake8 ONLY on the files it is given.  `tests/test_weapon.py`
  carried a *misplaced* `# noqa: E741` (on the `PIERCE` import line, a
  leftover from the `ObjType as O` alias one line above); it is fixed in
  this commit because the file is touched.  `core/weapon.py` still has
  the three pre-existing E704s (one-line `def`s, weapon.py:146-148) —
  not this commit's, still two lines + a test when someone next owns it.
- **Run `black` on every touched file before committing** (13 files
  this session; `core/weapon.py` and `tests/test_bhit.py` needed it).

## 5. Next steps
1. **PLAN-THROW phase B** (`core/throw.py`, the hero's `t`): the
   single-shot path (`dothrow` / `ok_to_throw` / `throw_ok` /
   `throw_obj` / `throwit` with `dz == 0` / `throwit_mon_hit` /
   `thitmonst` / `tmiss` / `omon_adj`), the refusals in C's order,
   `ThrowCommand` + the console, one new `step` branch.  Read §4 phase
   B's three corrections first: `thitmonst` emits `DamageEvent`s (there
   is no `hmon`), `check_capacity()` is a named skip (§5.14), and the
   keymap commit carries the `t` → throw **and** talk → `#talk` moves
   (`README.md`, `main.py`, `tests/test_console.py` and the talk tests
   together).  `core/throw.py`'s docstring is where the phase-0 "needs"
   list goes.
2. **Then C–H** (volley / fire+quiver / up-down / breakage / monsters
   / spit+gold+tether).  G is the risky one: `mattacku`'s `range2`
   gate lands *before* the first ranged call site, and the pinned demo
   must draw exactly what it drew (a goblin with an empty pack must
   `thrwmu` → `None` with zero draws).
3. **Then Wave 6's rest** (PLAN-INVENT C→E → PLAN-PICKUP): `objnam`
   (C) is what the pickup / drop / throw / shop messages wait for, and
   it is what deletes the `mshot_xname` note; encumbrance (D) is what
   PLAN-HUNGER's ticker and PLAN-THROW §5.14 wait for.
4. **Then PLAN-BREATH** (`dobuzz`) — its `stop_occupation` and
   `conftest.equip` prerequisites are already in (this session closed
   those rows), and `core/bhit.py` is the walker its beams will
   migrate onto (PLAN-THROW phase I).
5. Small items that can interleave: the 17 `read.c` `seffects()`
   STUBs, the full `mmove()` (monsters still cannot open doors),
   PLAN-MAKEMON phase F's monster groups, `m_dowear`, and the three
   pre-existing E704s in `core/weapon.py`.
6. Keep this file updated per the 5 sections; keep every PLAN status
   header and `done/README.md`'s tables in sync in the same commit.
