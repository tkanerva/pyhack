# PLAN-BONES.md — bones: the dead hero's level (`src/bones.c`)

**Status: NOT STARTED (phase 0).**  Written against the tree at commit
`391c929` (ledger **2016 rows / 468 tokens**, suite 6077 passed / 64
skipped).  Spans verified against `nethack_index/symbols/bones.json`
(16 fn / 844 lines).  This is the standalone detail for `PLAN-STATE.md`
§3 phase E.

## 1. Why — the ledger truth

`bones.c` is **16 functions / 844 lines** and has no home.  A bones
file is **a saved level, not a saved game**: `savebones` runs from the
death path, `getbones` from the level generator, and every other bones
function is one of the two sides' munging.

| token | rows | where |
|---|---|---|
| `bones` | 4 | `priest.py` 83 (`clearpriests`, priest.c 918-929), 84 (`restpriest`, priest.c 932-939); `shk.py` 112 (`restshk`, shk.c 289-305), 126 (`paybill`'s non-local keeper `mongone`, shk.c 2587-2590) |
| `repo-loc` | 3 | `shk.py` 128 / 1557 / 1615 — the shopkeeper repo channel a bones file inherits (`shk.c` 2526-2528, 2689-2694) |
| `bones` (in `save-format`) | — | `dungeon.py` 237's `save_dungeon` row mentions the bones half; it closes with PLAN-SAVE-RESTORE |

**What already exists** (this system is less bare than it looks):

| piece | where | note |
|---|---|---|
| the bonetag / boneid | `Dungeon.bonetag` (`types.py` 1142), `TopoLevel.boneid` (1187), `core/dungeon_data.py` | the dat file's tags are in the tree: Doom `D`, the Rogue level `R`, Oracle `O`, big-room `B`, Gehennom `G`, the Mines `M` / `T`, the Quest `Q` / `L`, Fort Ludios `K`, Vlad's Tower `T`, the Planes `E`, plus the per-level tags (`valley` `V`, `juiblex` `J`, `baalz` `B`, `asmodeus` `A`, `wizard2` `X`, `wizard3` `Y`, `orcus` `O`, `fakewiz1` `F`, `fakewiz2` `G`) |
| the options | `options.PARANOID_BONES`, `ParanoiaEntry(..., "bones", 1)` (`options.py` 127) | C's `paranoid_confirmation` bones flag already exists |
| the dead hero | `world.over = True` + `GameOverEvent` (`step.py` 1017-1021) | the death hook site |
| the ghost | `PM_GHOST` (`core.monst`) | C's bones ghost monster |
| the serializer | PLAN-SAVE-RESTORE.md | the same pickle machinery |
| the level store | `World.levels: dict[int, Map]` | a level snapshot is what a bones record is |

## 2. The phases

| Phase | Module | C (fn) | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth | — | S | — |
| A | `core/bones.py` — the record and the policy gates | bones.c 17-48, 197-220, 355-385, 762-781 | M | — |
| B | the death side (`savebones`) | bones.c 50-193, 225-303, 307-352, 389-399, 402-626, 784-816 | L | A |
| C | the load side (`getbones`) and the level-generator hook | bones.c 630-757, 818-840 | L | A |
| D | the store (the front-end) | `main.py`, `ui/web/server.py` | S | B, C |
| E | the ledger sweep | — | M | all |

### Phase 0 — the ledger truth (S, comments only)

`core/bones.py` is new: its docstring carries `bones.c`'s 16 functions
as `SKIP:` rows (the `core/artifact.py` precedent).  No new tokens:
`bones` and `repo-loc` are the standing vocabulary.

### Phase A — the record and the policy gates (M)

**The record** — `BonesFile`, a plain dataclass (picklable, the
`SaveGame` sibling):

| field | C |
|---|---|
| `level` (the `Map` snapshot: tiles, traps, stairs, rooms) | C's `savelev` |
| `actors` (the monsters left on it, incl. the ghost) | `savebones`'s `savemonchn` |
| `items` | `saveobjchn` |
| `fruit` / `bonesid` / `when` | `savebones`'s fruit + the timestamp |
| `bones_include_name` / `name` | `bones_include_name` 762-781 |
| `ghostly` | `set_ghostly_objlist` 784-791 / `fix_ghostly_obj` 796-816 |

**The gates**:

- `no_bones_level` 17-34 — the dungeon / level flags that refuse bones
  (the dat `no-bones` note in `dungeon_data.py` 166-168, the
  `boneid == ""` case, the hell/rogue special cases read from the
  clone).
- `can_make_bones` 355-385 — the death-time gate (the hero's level
  must have a bonetag, the game must not be finished, `PARANOID_BONES`
  considered).
- `bones_include_name` 762-781 — the "remember me" name flag.
- `sanitize_name` 197-220 — the hero-name scrub (C's `strchr` walk
  over the illegal characters).
- `goodfruit` 41-48 — the fruit id sanity.

Pins: each gate's truth table; a level without a bonetag makes no
bones; the sanitized name; `PARANOID_BONES`' prompt answer.

### Phase B — the death side (L)

- `savebones` 402-626 (225 lines): the level snapshot walk, the ghost
  creation, the `bonesid`, the "you hear a distant rumble" flavour.
- `drop_upon_death` 258-303, `give_to_nearby_mon` 225-255, `resetobjs`
  50-193 (144 lines: the object reset — `norevive`, the timer stops,
  the cursed/uncursed scrub, the ghostly list), `fixuporacle` 307-352
  (the Oracle level's statue / the Oracle's return),
  `remove_mon_from_bones` 389-399.
- **Wired at the death path**: `step.py` 1017-1021 (`world.over = True`
  / `GameOverEvent`) — C's caller is `done()` in `end.c`, which the
  port does not have yet, so the hook sits at the one place the port's
  game ends.
- **Core stays I/O-free**: `savebones(world, rng) -> Optional[BonesFile]`
  RETURNS the record; the front-end stores it.
- Pins: a death on a bones-bearing level returns a record whose level
  equals the map at the moment of death; the ghost exists; the hero's
  items are on the floor; `resetobjs`' truth table (a resurrectable
  corpse loses its revive, a lit lamp is snuffed, ...);
  `fixuporacle`.

### Phase C — the load side (L)

- `getbones` 630-757 (128 lines): read the record, the ghost's
  placement, the "the remains of a previous adventurer" line, the
  `bonesid` / time adjust.
- `newebones` 818-830, `free_ebones` 833-840 (the port's record is a
  dataclass: `free` is a no-op — named).
- **The level-generator hook**: C calls `getbones` from `mklev()`.
  The port's site is `worldgen.generate_level` / `mklev`
  (`core/mklev.makelevel`), before the ordinary generation fills the
  level: if a bones record exists for this level's bonetag, restore it
  instead of generating.
- Pins: a saved record reloads into a level whose tiles match; a second
  `getbones` on the same record is consumed (C deletes the file); the
  ghost is hostile; a bones level is not regenerated.

### Phase D — the store (the front-end) (S)

- The console: a `--bones DIR` flag (default off — the deterministic
  port should not write files unless asked); the death path writes
  `<DIR>/<bonetag>_<n>.bones`; the level generator looks one up.
- The web server: the same, with the store in a temp dir (or disabled).
- A `paranoid_bones` confirmation on load (C's `PARANOID_BONES`
  option is already in `options.py`).
- Pins: the round trip through the store; a corrupt record is refused
  (a `ValueError`, not a crash); no file is written when `can_make_bones`
  is False.

### Phase E — the ledger sweep (M)

`python tools/list_skips.py --need bones` (and `repo-loc`) is the work
list: the 4 `bones` rows in `priest.py` / `shk.py`
(`clearpriests`, `restpriest`, `restshk` x2) and the 3 `repo-loc` rows
close when the record carries the priest / keeper munging.  When the
last `bones` row closes, the token moves to `LANDED_SYSTEMS` in the
same commit (`tools/list_skips.py` + `tests/test_skip_markers.py`).

## 3. Design decisions that bind

1. **A bones file is a level snapshot, not a world.**  The record is
   `Map` + the actors / items / traps on it, not a `World`.
2. **Core is I/O-free**: `savebones` returns, `getbones` takes; the
   store is the front-end's (the `SaveGame` split, PLAN-SAVE-RESTORE).
3. **The same serializer** as the save (pickle) — no second format.
4. **Determinism first**: the port writes no bones file unless the
   front-end asks, so a test world's behaviour never depends on a
   previous game.
5. **`no_bones_level` reads the topology** (`Dungeon.bonetag` /
   `TopoLevel.boneid` / the dat `no-bones` flag) — no second table.
6. **The ghost is a `Monster`** with `PM_GHOST` and the deceased's name
   (`Monster.mgivenname`? if absent, the `name` field), C's own.

## 4. Testing — the spec for `tests/test_bones.py`

- **A. the gates** — `no_bones_level`, `can_make_bones`,
  `bones_include_name`, `sanitize_name`, `goodfruit`.
- **B. the death side** — a record from a death; the ghost; the floor
  items; `resetobjs`' truth table; `fixuporacle`;
  `remove_mon_from_bones`.
- **C. the load side** — the round trip (savebones → getbones) yields
  the same map; the ghost's placement; the record is consumed; the
  generator hook restores instead of generating.
- **D. the store** — the file round trip; the corrupt record;
  `PARANOID_BONES`' prompt.
- **E. determinism** — a bones-free world draws exactly as today (the
  `test_new_world_draw_sequence_unchanged` pattern); a bones level's
  draws are the record's, not the generator's.

## 5. Gates (per wave, unchanged)

mypy -> flake8 -> black -> whole-suite pytest -> `test_skip_markers.py`
alone -> mutation check every new pin -> ledger recount -> CHANGES.md
entry, HANDOFF §2, this file's status header -> commit.

## 6. Out of scope

- The `end.c` game-over flow (`done`, the death report, the topten /
  xlogfile) — its own plan (PLAN-SKELETON Wave 7).
- The `shk.c` shopkeeper repo channel (`repo-loc`'s 3 rows) beyond
  carrying the record — it is the shop plan's.
- Cross-game bones *sharing* between a web session and the console.
