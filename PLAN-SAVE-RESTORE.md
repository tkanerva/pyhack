# PLAN-SAVE-RESTORE.md — the save game (`src/save.c` + `src/restore.c`, Python-native)

**Status: PHASES 0, A, B, C, D AND E LANDED; plan complete.**  Phase 0 -- the ledger truth -- landed: `core/save.py` is new, docstring only, and its module docstring carries the save subsystem's ledger truth (C's binary field-by-field serialiser is deliberately not the target; the pickle is; the `save_*` / `rest_*` family closes by deletion; the six standing `save-format` rows by home module and C span; the occupation-refusal divergence, documented and player-announced; the I/O-free core).  Phase A landed on top of it: `SAVE_VERSION = 1`, `SaveGame(version, world, rng)`, `save_game` returning bytes and `restore_game` taking bytes and returning `(world, rng)` (no re-seeding), and `SaveRefused`, defined but not yet raised; `World.__getstate__` drops the prompt-scoped `getpos_state` callables on the way out.  The ledger is unchanged (2016 rows / 468 tokens)  Phase B landed on top of that: the save-safety guard in `save_game` -- the occupation refusal (a documented, player-announced divergence) and a loud `SaveRefused` for any other unpicklable state.  The ledger is unchanged (2016 rows / 468 tokens) and the suite is 6086 passed / 64 skipped.  Phase C landed on top of that: the front-ends -- `main.py`'s
  `--save` / `--load` flags (a quit-time save that writes nothing for a
  finished game and prints the refusal for a live occupation; a load
  that bypasses `make_rng` / `new_world` and turns a bad file into a
  clean `SystemExit`) and `ui/web/server.py`'s `POST /api/save` /
  `POST /api/load` (base64 blobs, a 409 refusal, a bad blob leaving
  the game unchanged).  The ledger is unchanged (2016 rows / 468 tokens)
  and the suite is 6101 passed / 64 skipped.  Phase D landed on top
of that: the ledger sweep -- the six `save-format` rows closed by
deletion (a closure sentence in each owning module's docstring),
`ledger_to_dnum` / `ledger_to_dlev` re-tokenised to `visited-levels`
instead of deleted, and the `save-format` token retired into
`LANDED_SYSTEMS`.  The ledger is 2011 rows / 467 tokens and the
suite is 6101 passed / 64 skipped.  Phase E landed on top of
that: the regression suite (pins only, ``tests/test_save.py`` --
the same-next-events headline, the timed-intrinsic / track round
trip and both rng kinds; the ``ultrack`` correction recorded
below) and the plan is complete.  The ledger is unchanged (2011
rows / 467 tokens) and the suite is 6104 passed / 64 skipped.
Written against the tree at commit
`391c929` (ledger **2016 rows / 468 tokens**, suite 6077 passed / 64
skipped).  This is the standalone detail for `PLAN-STATE.md` §3 phase D;
the file's divergence policy (below) is that plan's and is kept here
word for word in spirit.

## 1. Why — the ledger truth

Group 19 of the gap matrix ("Save / load") is the port's only **zero**
row: `save.c` is **26 functions / 1,227 lines** and `restore.c`
**33 / 1,688**, and the port has no save of any kind — every game dies
with the process.

| token | rows | where |
|---|---|---|
| `save-format` | 6 | `artifact.py` 2 (`save_artifacts` / `restore_artifacts`, artifact.c 118-146), `dungeon.py` 1 (`save_dungeon` / `restore_dungeon` / `ledger_to_dnum` / `ledger_to_dlev`, dungeon.c 148-263), `timeout.py` 1 (`save_timers` / `restore_timers`, timeout.c 2667-2728), `track.py` 1 (`save_track` / `rest_track`, track.c 74-105), `worm.py` 1 (`save_worm` / `rest_worm`, worm.c 527-568) |

Six rows, one token, one missing system.  Nothing in the tree writes or
reads a save; `main.py` has no `--save` / `--load`, the web server has
no save endpoint.

**What the C code is, and what it is not.**  C's save is a binary
field-by-field serialiser (`sfbase.c` / `sfstruct.c` / `revision.c` /
`dlb.c`, with `EDITLEVEL` version uplifting).  **That layer is NOT the
target** (PLAN-SKELETON Wave 7: "a Python-native serializer ... the
contract is 'save → restore round-trips the full World'").  So the 59
`save_*` / `rest_*` functions are not ported one by one: the pickle
*is* the serialiser, and each `save_x` / `restore_x` row closes by
deletion with a sentence in the module docstring that says so (the
"no code needs writing" closure — the ledger's own rule: a row closes
when the branch is ported **or** the machinery it names lands).

## 2. The measured facts (the probes PLAN-STATE §2 recorded)

- `pickle.dumps(make_world())` — OK.
- A stepped world + the game rng: `dumps` → `loads`, then the next
  `step()` on both halves yields the same events — OK.  The `Rng` is
  two `Isaac64` cores (plain ints and lists) and `random.Random`
  pickles too, so **both** streams (the demo's and the generated
  levels') are covered.
- A `mklev`-generated world (5 levels, after 3 steps) + rng — OK
  (`World.levels` is a `dict[int, Map]` of plain dataclasses).
- `World.occupation` holds an `Occupation.gen` **generator frame** —
  `TypeError: cannot pickle 'generator' object`.  That is the ONE
  blocker in a live `World`.
- `World.getpos_state.getvalid` / `.hilitefunc` are closures
  (`core/types.py` 2085-2086) — picklable only if the closure is a
  module-level function; they are installed only for the duration of a
  prompt, so `__getstate__` dropping both is belt-and-braces.

## 3. The phases

| Phase | Module | Entry points | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth | — | S | — |
| A | `core/save.py` — the record, the API, the version tag | `SAVE_VERSION`, `SaveGame`, `save_game`, `restore_game`, `SaveRefused` | S | — |
| B | the occupation refusal (the documented divergence) | `save_game`'s guard | S | A |
| C | the front-ends (the only I/O) | `main.py --save/--load`, `ui/web/server.py` | M | A |
| D | the ledger sweep — the six `save-format` rows | — | M | A |
| E | the regression suite | `tests/test_save.py` | M | A-D |

### Phase 0 — the ledger truth (S, comments only)

`core/save.py` is new: its docstring carries the six `save-format`
rows' resolution in one place (the `save_*` / `restore_*` family are
not ported; the pickle replaces them) and names the one divergence.
No new token: `save-format` is the standing one, and it is the token
that retires in phase D.

**Phase 0 LANDED:** `core/save.py` exists, docstring only -- no
imports, no executable code.  The docstring states that C's save is
a binary field-by-field serialiser (save.c 26 functions / 1227
lines, restore.c 33 / 1688; sfbase.c / sfstruct.c / revision.c /
dlb.c; the EDITLEVEL uplift) that is deliberately NOT the target,
that the pickle IS the serialiser, and that the `save_*` / `rest_*`
family closes by deletion when the machinery lands.  It lists the
six standing `save-format` rows by home module and C span
(verified against their modules), names the occupation-refusal
divergence as deliberate, written down and player-announced, and
states that the core is I/O-free.  The ledger is unchanged (2016
rows / 468 tokens); no token retires and no new token is added.
Phase A lands the record and the API next.

### Phase A — the record and the API (S)

```python
SAVE_VERSION = 1


@dataclass
class SaveGame:
    version: int
    world: World
    rng: object          # core.rnd.Rng, or random.Random (the demo stream)


def save_game(world, rng) -> bytes: ...
def restore_game(blob) -> tuple[World, object]: ...
```

- **`SAVE_VERSION` is the `EDITLEVEL` analogue**: a mismatch refuses
  loudly (`ValueError`) rather than loading a half-shaped `World`.
- **Pure**: no filesystem, no paths, no clock.  `save_game` returns
  bytes; `restore_game` takes bytes.  The front-end owns the file (the
  same split as the level generators' `map_` parameter).
- **`__getstate__` on `World`** (or a copy in `save_game`) drops
  `getpos_state.getvalid` / `.hilitefunc` — the two callables.  They are
  prompt-scoped; a save never happens inside a prompt.
- Pins: round-trip identity (turn, actors, items, `levels`,
  `dungeons`, `timers`, `obj_tables`, `vision`); the version mismatch
  raises; the bytes are stable for a fixed world (a `pickle` of a
  deterministic world is deterministic enough for an equality pin on the
  restored object graph, not on the bytes).

**Phase A LANDED:** `core/save.py` carries the record and the API
below the phase 0 docstring (kept intact; a phase-A note appended).
`SAVE_VERSION = 1` is the version tag: `restore_game` refuses a blob
whose record version differs with a `ValueError` naming both
versions, never loading a half-shaped record.  `SaveGame(version,
world, rng)` is the dataclass; the rng rides with the record, so a
load never re-seeds.  `save_game` returns bytes and `restore_game`
takes bytes -- no filesystem, paths or clock.  `SaveRefused` is
defined and exported but nothing raises it yet.  `World.__getstate__`
(`core/types.py`) saves a clean `GetposState()` in place of the live
one, so the prompt-scoped `getvalid` / `hilitefunc` closures are
dropped on the way out and the caller's world is not mutated.
`tests/test_save.py` pins the round trip on a stepped world (turn,
actors, items, levels, dungeons, timers, obj_tables, vision -- by
`==` where the structure supports it, per-field otherwise), the
restored rng continuing the stream, the version mismatch, the
dropped callables, and the `SaveRefused` message type; the mutation
check flipped the version comparison `!=` -> `==` and killed the
version pin.  The ledger is unchanged (2016 rows / 468 tokens) and
the suite is 6082 passed / 64 skipped.  Phase B lands the occupation
refusal next.

### Phase B — the save-safety guard (S)

Pickle cannot serialise a **live generator** or a **closure**.  The
audit (below) says a live `World` has exactly two such sites, and the
guard is written once, in `save_game`, rather than trusting each future
system to remember:

**B1 — the occupation refusal (the decision, under PLAN-STATE's
divergence policy: C saves a running occupation, the port refuses and
tells the player).**

- `save_game` raises `SaveRefused(message)` while
  `world.occupation is not None` — no partial state, no resumed meal, no
  silently dropped occupation.
- The message names the task from `Occupation.text` ("eating the food
  ration"), C's own phrasing: *"You cannot save the game while you are
  eating the food ration."*
- It is a **documented, announced divergence**: recorded in
  `core/save.py`'s docstring, in this file, and printed by the
  front-end (`str(exc)`), which writes NO file.
- Pinned as a refusal, not as a fault: the exception type, the message,
  and "the same save succeeds once the occupation ends".
- Consequences: `Occupation.gen` never needs to be picklable and no
  `World.__getstate__` hack is needed for it.

**B2 — the prompt-scoped callables are dropped, not relied on.**
`World.getpos_state.getvalid` / `.hilitefunc` (`types.py` 2085-2086)
are the only other non-picklable state, and they exist only for the
duration of a prompt.  `save_game` copies the `GetposState` with both
set to `None`; the restored world's is a clean one.

**B3 — anything else is a LOUD refusal, not a traceback.**
`save_game` runs the pickle inside a `try`, and converts a
`TypeError`/`AttributeError` about picklability into
`SaveRefused("cannot save: <the offending state>")`.  So a system that
later parks a generator or a closure on `World` produces an announced
refusal (the player is told, no file is written) instead of a crash or
— worse — a silently under-saved world.

**The audit behind B3** (checked at `391c929`; re-run when the guard
lands):

| candidate | verdict |
|---|---|
| `World.occupation.gen` (`occupation.py` 94) | live generator between turns — **the** blocker; B1 |
| `World.getpos_state.getvalid` / `.hilitefunc` | callables, prompt-scoped; B2 |
| the effect-producer generators (`rules.run_effects`, `mhitm` / `zap` / `dogmove` producers) | **not** a blocker: `run_effects` closes the generator in a `finally` (`rules.py` 1750-1751), so none is alive when `step()` returns |
| `World.timers` / `Timer` (`timeout.py`) | plain records (ids + kind/func codes), not callables |
| `World.obj_tables`, `World.vision`, `World.levels`, `World.mon_state`, the `dataclass` extras | plain data |
| the rng: `core.rnd.Rng` (two `Isaac64` cores) and `random.Random` | both pickle (measured, PLAN-STATE §2) |

The walk is also a **test**, not only prose: pinch the restored graph
for a `types.GeneratorType` anywhere in `World` and assert none (the
tripwire that catches a future system parking one).

**Phase B LANDED** (commit `af62791`): the save-safety guard in `core/save.py`'s `save_game`.
B1, the occupation refusal: while `world.occupation is not None` the save
raises `SaveRefused` before any pickling, with the exact message `"You
cannot save the game while you are <Occupation.text>."` -- a documented,
player-announced divergence (the front-end prints `str(exc)` and writes
no file).  B3, the loud refusal: the pickle runs inside a `try`, and a
`TypeError` / `AttributeError` becomes `SaveRefused("cannot save: <the
offending state>")`, naming the first top-level world entry that fails
to pickle as `"<name> (<type>)"` (the original exception's text when
the culprit is nested deeper) -- never a plain traceback.  B2 needed no
new code: the prompt-scoped `getpos_state` callables are already dropped
by `World.__getstate__` (phase A).  `tests/test_save.py` pins the
mid-occupation refusal, the same save succeeding once the occupation
ends, an unpicklable `world.extras` generator refused as `SaveRefused`
naming `extras (generator)`, and a tripwire walking a restored world
for any live `types.GeneratorType`; the mutation check flipped
`world.occupation is not None` -> `is None` and killed the occupation
refusal pin, then restored it (verified by read-back).  The ledger is
unchanged (2016 rows / 468 tokens) and the suite is 6086 passed / 64
skipped.  Phase C lands the front-end flags next.

### Phase C — the front-ends (M)

- `main.py`: `--save PATH` writes `save_game(world, rng)` when the game
  ends (or on a key), `--load PATH` restores and **bypasses
  `make_rng`** (the save carries the rng; the seed is not used).
- `ui/web/server.py`: `POST /api/save` (returns the blob) and
  `POST /api/load` — the browser keeps the bytes; the server stays
  stateless (the existing `parse_args` flag parsing is shared).
- A refused save answers with the message and no blob.
- Pins: the console flag parse (`--save` without a path is an error),
  the web route's round trip.

**Phase C LANDED:** `main.py` carries `path_arg(argv, flag)`
(`None` when absent, `SystemExit` when the flag has no value, in the
`depth_arg` style), `load_game(path)` and `write_save(path, world,
rng)`.  `--load PATH` reads the file and calls `restore_game`,
bypassing `make_rng` and `new_world` entirely -- the save carries
the world and the rng, so the seed is not used and no worldgen
draws happen -- and a missing / unreadable file or a bad blob
(version `ValueError`, unpickling error) is a clean `SystemExit`
naming the problem, never a traceback.  `--save PATH` writes
`save_game`'s bytes after the loop exits under two front-end
decisions, recorded in `write_save`'s docstring and `CHANGES.md`:
a finished game writes NOTHING (`world.over` -- hero dead or the
victory -- since C's save file does not outlive the character; the
save is for a game the player quit, C's `dosave()` is a quit-time
save), and a `SaveRefused` prints `str(exc)` and writes no file.
`ui/web/server.py` gains `Game.save()` (thin over `save_game`,
`SaveRefused` propagates) and `Game.load(blob)` (`restore_game`
first, replace only on success, reset the log / listing / question
and prompt-ladder state as a fresh game's, return the new frame),
plus `POST /api/save` (no body needed; 200 JSON `{"blob":
"<base64>"}` -- JSON cannot carry raw bytes -- and 409 `{"error":
...}` with no blob on a refusal) and `POST /api/load` (`{"blob":
"<base64>"}`; 200 the restored frame, 400 `{"error": ...}` for a
malformed body or a bad blob -- version `ValueError`, base64,
unpickling -- with the game left unchanged).  The server writes no
file; the browser keeps the bytes.  The module docstring's endpoint
list carries both routes.  Fifteen new test cases land: ten in
`tests/test_main.py` (nine functions -- the flag parse for both
flags, the save-then-load round trip restoring the played turns,
the `T:2` status line on load, missing / bad `--load` files as clean
`SystemExit`s, the live-meal refusal writing no file, and the
finished game writing no file) and five in `tests/test_web.py` (the
socket round trip, the 409 refusal via a new `web_game` fixture
exposing the `Game`, a garbage and a version-mismatched load leaving
the turn unchanged, and the malformed body).  Two mutation checks:
dropping the `world.over` guard killed
`test_a_finished_game_writes_no_save`, and flipping the
`_handle_save` refusal branch to a 200 blob killed
`test_save_while_an_occupation_is_live_is_a_409_without_blob`; both
restored and verified by read-back.  The ledger is unchanged (2016
rows / 468 tokens) and the suite is 6101 passed / 64 skipped.  Phase D
lands the ledger sweep next.

### Phase D — the ledger sweep (M)

- The six `save-format` rows close: `track.py`, `worm.py`,
  `timeout.py`'s `save_timers` / `restore_timers`, `artifact.py`'s
  `save_artifacts` / `restore_artifacts`, and `dungeon.py`'s
  `save_dungeon` / `restore_dungeon` **once its `ledger_to_dnum` /
  `ledger_to_dlev` half is checked** — that half may be re-tokenised to
  whatever it actually waits for rather than deleted.
- When the last `save-format` row closes, the token moves to
  `LANDED_SYSTEMS` in `tools/list_skips.py` and leaves
  `KNOWN_NEED_TOKENS` in the SAME commit; `tests/test_skip_markers.py`'s
  token-set and row-count pins move with it.

**Phase D LANDED** (commit `6d1a71b`): the ledger sweep.  All six `save-format` rows
closed by deletion, each owning module's docstring carrying the
closure sentence (the pickle in `core/save.py` -- `SaveGame` /
`save_game` / `restore_game` -- is the serialiser; the `save_*` /
`rest_*` family is never ported one by one): `core/artifact.py` x2
(`save_artifacts` artifact.c 118-128, `restore_artifacts` 132-146;
the module docstring's "waits for PLAN-STATE save-format" prose
reworded), `core/dungeon.py`'s `save_dungeon` / `restore_dungeon`
half (148-206 / 210-263), `core/timeout.py`'s `save_timers` /
`restore_timers` (2667-2728), `core/track.py`'s `save_track` /
`rest_track` (74-105) and `core/worm.py`'s `save_worm` /
`rest_worm` (527-568).  Spans re-checked against the C sources
first (all six confirmed: the `save_*` definition starts each span,
the `rest_*` definition ends it -- `rest_worm` itself runs to
worm.c 603, but its row closes by deletion regardless).  The
dungeon row's `ledger_to_dnum` / `ledger_to_dlev` half (1412-1437)
was NOT deleted: it is a live read over `world.dungeons`, not a
serialiser arm, and no port of it exists, so it re-opened as one
narrow row under `visited-levels` -- the callers checked first
were `do.c` 1663 (tutorial discard), `dog.c` 913 (`goto_level`'s
`tolev`), `dungeon.c` 2171 (`lev_by_name` / `print_dungeon`) and
`dungeon.c` 3345 (mapseen selection); the live callers read the
visited / mapseen state (`lev_by_name`'s VISITED gate already
carries a `visited-levels` row) while `dog.c` 913 has no port home
(no migrating monsters) and `level-system` is already landed
(`core/stairs.py` `goto_level`), so `visited-levels` is the
honest token.  `save-format` retired in the same commit: out of
`KNOWN_NEED_TOKENS` and into `LANDED_SYSTEMS` (home `core/save.py`)
in `tools/list_skips.py`; `core/save.py`'s module docstring is
past tense.  Ledger 2016 -> 2011 rows / 468 -> 467 tokens; the
`tests/test_skip_markers.py` pin moved with the arithmetic and a
new comment records the wave.  No new code, no new pin, no
mutation check (n/a -- the sweep adds no executable machinery).
The suite is 6101 passed / 64 skipped.  Phase E lands the
regression suite next.

### Phase E — the regression suite (M)

`tests/test_save.py`:

- **the round trip** — `restore_game(save_game(w, rng))` equals the
  original on turn, the actors, the items, `levels`, `dungeons`,
  `timers`, `World.utrack` / `World.utpnt` and `Monster.mtrack`,
  `prop_timers` (the plan's original `ultrack` text was wrong --
  no such field exists in this tree: the hero track is
  `World.utrack` with `World.utpnt`, and the per-monster track
  is `Monster.mtrack`; corrected when phase E landed);
- **the SAME-NEXT-EVENTS pin** — both halves `step()` once and agree
  (the headline: the rng continues);
- **the rng continues** — a `SeqRng`-free real `Rng`: the restored
  draw sequence matches the original's;
- **the version mismatch raises**;
- **the mid-occupation save REFUSES** — `SaveRefused`, the
  player-facing line, and no blob;
- **the same save then succeeds** once the occupation ends;
- **the `getpos` callbacks survive being dropped** (the restored world's
  `getpos_state` is a clean `GetposState`);
- **no live generator anywhere in `World`** after a `step` — a walk of
  the restored graph finding `types.GeneratorType` (the B3 tripwire);
- **an unpicklable state is a `SaveRefused`, not a traceback** — plant a
  generator on a `World` field and assert the refusal names it and no
  blob is produced;
- **both rng kinds** (the demo `random.Random` and the generated `Rng`).

**Phase E LANDED:** pins only, in `tests/test_save.py` (12 pins,
9 existing + 3 new; no production code changed).  The
same-next-events headline steps both halves with the same
`WaitCommand` and pins equal events, turn, hero position, actors
and a following draw; the timed-intrinsic / track pin sets
property timers via `core.props.set_timeout` and pins
`you(restored.hero).prop_timers == you(world.hero).prop_timers`
non-vacuously, plus `World.utrack` / `World.utpnt` and
`Monster.mtrack` for every actor (the `ultrack` correction
above); and both rng kinds pin -- `random.Random(42)` restored
as a `random.Random` continuing the stream, and `core.rnd.Rng`
continuing its own.  The module docstring and the
`SaveRefused` pin's docstring are cleaned up to describe the
finished file.  Mutation check: `restore_game` returning a
freshly seeded rng instead of `record.rng` killed the
same-next-events pin (`['events differ', 'rng draw differs']`)
and the both-rng-kinds pin (`['demo stream diverges', 'game
stream diverges']`); the original line was restored and
verified by read-back.  Ledger unchanged (2011 rows / 467
tokens -- the `save-format` token left `KNOWN_NEED_TOKENS` in
phase D); suite 6104 passed / 64 skipped; mypy / flake8 /
Black clean.  Committed in `3c3f12a`.  Phases 0, A, B, C, D and E are all landed -- the
plan is complete.

## 4. Design decisions that bind

1. **Pickle is the serialiser.**  No `sfbase` / `sfstruct` / `revision`
   / `dlb` port, no `EDITLEVEL` uplift, no `relink_*` (they are the
   port's no-ops: Python keeps the object graph's references).
2. **`SAVE_VERSION` refuses loudly**, never loads a mismatched shape.
3. **The core is I/O-free**; the file is the front-end's.
4. **The occupation refusal is a divergence, announced** — the first
   instance of the policy in PLAN-STATE's header.
4b. **The save-safety guard is one function, not a per-system
   convention**: refuse on a live occupation (B1), strip the prompt
   callables (B2), and turn any other unpicklable into a
   `SaveRefused` (B3).  A future system that parks a generator on
   `World` must fail *loudly*, not silently lose state.
5. **The save carries the rng**, so `--load` never re-seeds.
6. **One record type**: `SaveGame` (version + world + rng).  A bones
   file (PLAN-BONES.md) is a *level* snapshot, a different record of the
   same machinery.

## 5. Gates (per wave, unchanged)

mypy -> flake8 -> black -> whole-suite pytest -> `test_skip_markers.py`
alone -> mutation check every new pin -> ledger recount -> CHANGES.md
entry, HANDOFF §2, this file's status header -> commit.

## 6. Out of scope

- The C binary save format (`sfbase.c`, `sfstruct.c`, `revision.c`,
  `dlb.c`) — deliberately not the target.
- `savelev` / `getlev`'s per-level field walks (`save.c` 460-1007,
  `restore.c` 1073-1360) — the pickle covers them.
- `save_msghistory` / `restore_msghistory`, `save_gamelog` /
  `restore_gamelog`, `restore_menu`, `store_plname_in_file` — UI state
  the port does not carry; named rows if ever needed.
- The bones file (bones.c) — PLAN-BONES.md, which depends on this plan's
  record shape.
