# PLAN-STATE.md — the state-over-time family (timeout.c + light.c + bones.c) and the save game

Status: **PHASE 0, A1, A2a AND A2b-1 LANDED.**  `core/timeout.py` has the
ordered queue and a bounded `nh_timeout`; phases A1/A2a add the supported
dialogue helpers and spell-protection countdown.  A2b-1 makes `You.prop_timers`
the single timed-intrinsic representation for potion, spell and equipment state.
The generic property/expiry loop and full tick/region call-order reconciliation
remain phase A2b.
The ledger is **2016 rows / 468 tokens**.  Format follows PLAN-APPLY /
PLAN-KICK / PLAN-THROW:
phases, each phase its own wave, C spans verified against the symbol index before
any code is written.

**Divergence policy (the user's directive, this session): the port
does NOT need to be 100 % compatible with C NetHack.**  A deliberate,
user-visible divergence is legitimate — as long as it is written down
(here and in the module docstring) and the PLAYER IS TOLD.  The house
rule "C is ground truth" governs the semantics of a branch that IS
ported; it is not a ban on refusing a C-legal action for a
Python-native reason.  The first instance is the save game below: C
saves a running occupation, the port refuses the save and says so.

## 1. Why

PLAN-SKELETON's gap matrix, rows 18 and 19 — the pick:

| # | group | C files | fn | ex% | any% | home today | verdict |
|---|---|---|---|---|---|---|---|
| 18 | Player state & status | exper, timeout, polyself, light, bones | 142 | 9.9 | 26.1 | `experience.py`, `polymorph.py`, `energy.py` | PARTIAL — `timeout.c`, `light.c`, `bones.c` missing |
| 19 | Save / load | save, restore, revision, sfbase, sfstruct, dlb | 208 | 0.0 | 1.0 | — | **MISSING** |

Row 19 is the save subsystem: it is what `timeout.c`'s `save_timers` /
`restore_timers`, `light.c`'s `save_light_sources` /
`restore_light_sources` and `bones.c`'s `savebones` / `getbones` are
built on.  The family is therefore three missing C files plus the
save game that ties them together.

| C file | fn | lines | home today |
|---|---|---|---|
| `timeout.c` | 54 | 2777 | — (the per-turn countdown is `rules.tick_actor` + `polymorph.tick_polymorph` + `region.run_regions`, called from `step`; no queue) |
| `light.c` | 29 | 985 | — (`Item.lamplit` exists since PLAN-APPLY phase D; there is no light-source list and no `do_light_sources`) |
| `bones.c` | 16 | 844 | — |
| `save.c` + `restore.c` | 26 + 33 | 1227 + 1688 | — (no save of any kind) |

99 of those functions (54 + 29 + 16) have no module, and the state
they own is absent from `core/types.py`: no `World.timers`, no
`World.light_sources`, no bones record, no save record.

The ledger already names the machinery (this is the closure sweep's
work list — 26 rows over 7 tokens):

| token | rows | where |
|---|---|---|
| `timers` | 3 | `invent.py` (carry_obj_effects' cursed-figurine transform; mergable's hatching-egg refusal ×2) |
| `melt-ice` | 3 | `zap.py` (start_melt_ice_timeout / spot_time_left / spot_stop_timers) |
| `light` | 3 | `apply.py` (the candelabrum attach; use_lamp's flicker; light_cocktail's split1off) |
| `lamp-state` | 7 | `des.py` (begin_burn); `minion.py` (show_transient_light ×2); `scrolls.py` (stripspe ×2, litroom ×2) |
| `burning` | 3 | `invent.py` (mergable's lamplit term ×2); `mhitu.py` (gulpmu's snuff_lit) |
| `bones` | 4 | `priest.py` (clearpriests / restpriest); `shk.py` (restshk ×2) |
| `save-format` | 3 | `dungeon.py` (save_dungeon / restore_dungeon); `track.py` (save_track); `worm.py` (save_worm) |

Plus two prose skips in the same group: `core/polymorph.py`'s
`set_uasmon` light-source arm (C 720-730) and the `dohide` writer
for `You.uundetected` (Wave 287 left the state READ-ONLY).

## 2. The save game — the directive, and what the probes measured

**The directive (this session):** the save subsystem is in scope now,
and a `pickle.dump` of the relevant data structures is enough at this
early stage.

That is also the repo's own rule for the row: PLAN-SKELETON's Wave 7
says `core/save.py` + `core/restore.py` are "a **Python-native**
serializer ... the C binary `sfbase.c`/`sfstruct.c` field layer is
*not* the target (no version uplift, no `revision.c`); the contract is
'save → restore round-trips the full World'".

**Measured this session** (four scratch probes, deleted after):

- `pickle.dumps(make_world())` — OK;
- a stepped world + the game `Rng`: `dumps` → `loads`, then the next
  `step()` on both halves yields the same events — OK (the `Rng` is
  two `Isaac64` cores: plain ints and lists; `random.Random` pickles
  too, so the demo stream is covered);
- a `mklev`-generated `World` (5 levels, after 3 steps) + `Rng` — OK;
- `World.occupation` (an `Occupation` holding a **generator frame**)
  — `TypeError: cannot pickle 'generator' object`.  That is the ONE
  blocker in a live `World`.

The save record is therefore `(world, rng)` + a version tag, and the
one decision to take is the occupation — taken below (phase D, §3):
refuse the save while an occupation runs, and tell the player.

## 3. The phases

Effort: S ≈ small wave, M ≈ normal, L ≈ 2-3 waves.  No lanes: the
chain is 0 → A → C and 0 → B → C, plus D → E; **D (the save) is
independent of the rest and may be taken first.**

| Phase | Module | C file (fn) | Entry points | Depends on |
|---|---|---|---|---|
| 0 | `core/timeout.py` (the queue), `World.timers` | timeout.c 2221-2774 (the queue half) | `Timer` / `TimerKind` / `TimerFunc`, `start_timer` / `stop_timer` / `peek_timer` / `run_timers`, `insert_timer` / `remove_timer`, `obj_move_timers` / `obj_split_timers` / `obj_stop_timers` / `obj_has_timer`, `spot_stop_timers` / `spot_time_expires` / `spot_time_left`; the `step` hook | — |
| A | `core/timeout.py` (`nh_timeout`) | timeout.c 116-585, 587-948, 950-974, 1846-1892 | `nh_timeout`, the dialogue tables, `done_timeout`, `fall_asleep`, `burn_away_slime`, `slimed_to_death`, `do_storms` | 0 |
| B | `core/light.py`, `World.light_sources` | light.c (29 fn) | `new_light_source` / `del_light_source` / `do_light_sources`, `obj_sheds_light` / `obj_is_burning`, `candle_light_range`, `show_transient_light`, `snuff_light_source`, `obj_move_light_source` / `obj_split_light_source` / `obj_merge_light_sources`, `any_light_source`, the vision hookup | 0 |
| C | `core/timeout.py` (the object timers) | timeout.c 980-1892 | `burn_object`, `begin_burn`, `end_burn`, `cleanup_burn`, `attach_egg_hatch_timeout` / `kill_egg` / `hatch_egg` / `learn_egg_type`, `attach_fig_transform_timeout`, `slip_or_trip`, `see_lamp_flicker` / `lantern_message` | A, B |
| D | `core/save.py` | save.c / restore.c (Python-native; the C field layer is NOT the target) | `SAVE_VERSION`, `SaveGame`, `save_game(world, rng) -> bytes`, `restore_game(blob) -> (world, rng)`; the front-end flags | — |
| E | `core/bones.py` | bones.c (16 fn) | `savebones`, `getbones`, `can_make_bones`, `resetobjs`, `sanitize_name`, `drop_upon_death`, `give_to_nearby_mon`, `fixuporacle`, `remove_mon_from_bones`, `bones_include_name`, `set_ghostly_objlist`, `fix_ghostly_obj`, `newebones`, `free_ebones`, `no_bones_level`, `goodfruit` | D |
| F | closure sweep | — | the 26 ledger rows above + the `dohide` writer and `set_uasmon`'s light-source arm | 0..E |

### Phase 0 — the timer queue (S/M)

New `core/timeout.py`, the port of timeout.c's queue half, and the
state on `World`:

- `World.timers: List[Timer]` (C: `gt.timer_base`, the ordered
  `timer_element` chain, timeout.h 62-70).
- `Timer`: `when` (C `long timeout`: the absolute move the timer
  fires at), `tid` (C `tid`), `kind` (`TimerKind`: `TIMER_LEVEL` /
  `TIMER_GLOBAL` / `TIMER_OBJECT` / `TIMER_MONSTER`, timeout.h 12-19),
  `func` (`TimerFunc`: `ROT_ORGANIC` … `MELT_ICE_AWAY`, timeout.h
  37-49), `arg` (the object / monster id, C's `anything arg`), the
  level / position a `TIMER_LEVEL` timer carries.  No `needs_fixup`:
  C's pointer-patching `relink_timers` is the port's no-op.
- C's ordering rule, pinned: `insert_timer` (timeout.c 2466-2480)
  inserts BEFORE the first entry with `timeout >= gnu->timeout`, so
  two timers due the same turn fire LAST-IN-FIRST-OUT;
  `run_timers` (2221-2241) pops while `when <= world.turn` and
  decrements the object's `timed` counter for a `TIMER_OBJECT`
  (the port needs `Item.timed` for that — one new field);
  `start_timer` (2246-2292) REFUSES a duplicate
  (`kind` + `func` + `arg` already queued: C's `impossible`).
- The `step` hook: `run_timers(world, rng)` once per turn, in the
  hero upkeep next to `tick_polymorph` / `tick_actor` (C: `nh_timeout`
  runs once per turn from the moveloop, allmain.c 266-274).  Phase A
  then subsumes the call under `nh_timeout`; the ordering is C's.
  The port's per-turn counters (stoned / confused / asleep …) are
  NOT timers and do not move here — C's `HStun`-style property
  countdown is `nh_timeout`'s own loop, not the timer list.
- The unimplemented halves (the `nh_timeout` body, the object-timer
  callbacks) go in the module docstring as named rows with the
  standing `timers` token — no new token.
- Pins in `tests/test_timeout.py`: start / stop / peek; the tie
  order; `run_timers` fires only at `when <= turn`; the duplicate
  refusal; `obj_stop_timers` / `obj_has_timer`; `spot_time_left`;
  the draw-free queue.

### Phase 0 result — landed

`core/timeout.py` ports `start_timer` / `stop_timer` / `peek_timer` /
`run_timers` / `insert_timer` / `remove_timer`, the object move/split/stop
helpers, `obj_has_timer`, and the spot queries.  Timers use absolute deadlines,
LIFO ordering for equal deadlines, duplicate refusal, and `Item.timed`
bookkeeping.  `run_timers` returns `TimerEvent` data and draws no randomness.
`splitobj` duplicates object timers as C does (`mkobj.c 498-499`) and clears
both `timed` and `lamplit` on the child (`mkobj.c 470-471`).  `merged` stops the
incoming item's timers (`invent.c 850-854`), and `delobj` stops attached timers
before deletion (`mkobj.c 2780-2782`).  The spot helpers accept an optional level
so parked-level timers retain identity.

The callback bodies are NOT landed: `TimerEvent` records expiry, while
rot/revive/burn/hatch/glob/melt effects remain named skips for phase C.  A2a
lands only the bounded `nh_timeout` subset described below; the remaining
dialogue/property arms stay named skips.  Save/restore remains phase D.

### Phase A — `nh_timeout` and the dialogue tables (M)

**Phase A2a — spell-protection slice, landed.**  `core/timeout.py` adds
`nh_timeout` and the `usptime` countdown (652-662).  `core/worn.py`'s `uac`
includes hero `uspellprot`, as C's `find_ac` does (do_wear.c 2502).  The generic
property loop is deliberately not wired: legacy potion fields and `You.prop_timers`
are not yet unified, and `has_property` does not read all of those fields.  The
existing actor, polymorph and region ticks remain at their current sites;
reconciling their order with C's `nh_timeout` / `run_regions` sequence is a
separate A2b wave.  Two focused pins cover spell-protection layers and the `step`
boundary; the AC pin covers `uspellprot` in `uac`.

**Phase A1 — landed helper slice (previous wave).**  `core/region.py` ports
`region_danger` (region.c 1341-1362) over the gas-cloud subset, including the
nonliving / breathless / poison-resistance safeguards.  `core/timeout.py` adds
`sleep_dialogue` (267-274) and `region_dialogue` (548-569).  A1 deliberately
did not wire a partial wrapper; A2a subsequently added the bounded wrapper
above.  `fall_asleep` and `do_storms` stay named skips.

- A2a's `nh_timeout(world)` runs the spell-protection countdown, then
  `run_timers`.  `region_dialogue` remains an independent A1 helper until the
  C call order is reconciled.  The generic property loop remains deferred.
  The existing per-turn ticks (`rules.tick_actor`, `polymorph.tick_polymorph`,
  `region.run_regions`) stay in `step`; their C call-order reconciliation is
  A2b-3, not something A2a claims to have completed.
- The dialogues the port's state can reach: `stoned_dialogue`
  (136-185 — today inlined in `rules._tick_stoned`), `sleep_dialogue`
  (267-274), `region_dialogue` (553-569), `done_timeout` (574-585).
  The rest (vomiting / choke / sickness / levitation / slime / phaze)
  have no port state yet and stay named `timers` rows.
- A2b-1 LANDED: the legacy C names map to `INVIS`, `SEE_INVIS`, `FAST`,
  `LEVITATION` and `DETECT_MONSTERS` entries in `You.prop_timers`; the five
  independent `You` integer fields and `levitation_special` were removed.
  Potion arms now use `add_timeout` (C's `incr_itimeout`) with unchanged RNG
  order.  Blessed monster detection accumulates its timeout; unblessed
  detection no longer writes it, matching C 916-949.  Equipment's timed FAST
  and LEVITATION helpers read the canonical map.  Regression pins cover
  repeated potions, mixed sources, clamping and one-per-property countdown.
- A2b-2 NEXT: wire `tick_prop_timers` into `nh_timeout` and port only the
  supported expiry arms (including FAST, INVIS, SEE_INVIS and DETECT_MONSTERS)
  without inventing messages for unported machinery.  The remaining heads,
  fatal expiry arms and dialogues stay named skips until their systems land.
- A2b-3 remains the actor/polymorph/region tick-order audit.  Falling asleep,
  storms and all other unsupported expiry arms remain separate named rows.
- `fall_asleep` (950-974), `do_storms` (1846-1892).
- `done_timeout`'s five expiry arms: stoned is already live in `rules`;
  slimed/sickness/strangulation and the other unsupported arms remain named
  skips in `core/timeout.py`.

### Phase B — `core/light.py` (M)

The light-source list, `World.light_sources` (C: `light_base`,
decl.h 542), the 29 light.c functions:

- the list: `new_light_source` (61-65) / `new_light_core` (68-94) /
  `del_light_source` (98-138) / `delete_ls` (141-165);
- the sweep: `do_light_sources` (168-250) — the port's `vision.py`
  is the consumer (the reports' note: C's `do_light_sources` supplies
  the TEMP_LIT bit, vision.c 703, before the IN_SIGHT loop);
- the object side: `obj_sheds_light` (762-767), `obj_is_burning`
  (770-775), `snuff_light_source` (728-759), `candle_light_range`
  (842-877), `obj_move_light_source` (705-715),
  `obj_split_light_source` (778-803), `obj_merge_light_sources`
  (807-822), `obj_adjust_light_radius` (825-838);
- transient light: `show_transient_light` (256-324),
  `transient_light_cleanup` (329-357), `discard_flashes` (360-370),
  `find_mid` (375-395), `whereis_mon` (397-417);
- named rows: `arti_light_radius` (880-911) / `arti_light_description`
  (915-931) need the artifact system; `save_light_sources` /
  `restore_light_sources` (420-493) are resolved by the pickle save
  (phase D) and close there; the wiz/sanity half
  (`light_stats` / `relink_light_sources` / `wiz_light_sources` /
  `light_sources_sanity_check` / `maybe_write_ls` / `write_ls`).

The `light` token's 3 rows (apply.py) and the `lamp-state` / `burning`
rows close in phase C (they need `begin_burn`, the timer side) —
phase B makes the list exist, phase C drives it.

### Phase C — the object timers (L)

timeout.c 980-1892: the callbacks the queue exists for.
`burn_object` (1382-1680, the largest), `begin_burn` (1711-1797),
`end_burn` (1803-1822), `cleanup_burn` (1827-1844),
`attach_egg_hatch_timeout` (980-1005), `kill_egg` (1008-1013),
`hatch_egg` (1016-1189), `learn_egg_type` (1192-1200),
`attach_fig_transform_timeout` (1203-1218), `slip_or_trip`
(1221-1341), `see_lamp_flicker` (1344-1356), `lantern_message`
(1359-1376).  `begin_burn` is where the light source is created
(`new_light_source`) — that is why this phase waits for B.

The rows it closes: `timers` ×3 (invent.py), `lamp-state` ×7,
`burning` ×3, `light` ×3.

### Phase D — the save game (S)

`core/save.py`, pure (no filesystem — the front-end writes the bytes):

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

- **`SAVE_VERSION`** is the EDITLEVEL analogue: a mismatch refuses
  loudly (`ValueError`) rather than loading a half-shaped World.
- **The occupation** (the one blocker the probe found; the decision
  is the user's, under the divergence policy above).  C saves the
  occupation (`go.occupation` is an enum + the `svc.context` structs)
  and resumes it after the load; the port's occupation is a generator
  FRAME (`core/occupation.py`'s docstring), which cannot be pickled.
  DECISION: **`save_game` refuses while `world.occupation is not
  None`** — no partial state, no resumed meal, no silently dropped
  occupation — and the refusal is announced: C's own phrasing, e.g.
  "You cannot save the game while you are eating the food ration."
  (`Occupation.text` is the context string the status line already
  shows).  The player simply has to be unoccupied: the occupation
  ends on its next tick or its interruption, and the same save then
  succeeds.  The refusal is a `SaveRefused(Exception)` carrying the
  message (`core/save.py`): the front-end prints `str(exc)` and writes
  NO file.  It is pinned as a refusal, not as a fault.  This is a
  deliberate divergence from C (documented here; a `save-format` ledger
  row in `core/save.py`'s docstring records it).  Consequences:
  `occupation` never needs to be picklable and no `World.__getstate__`
  hack is needed for it; the two `getpos` callbacks
  (`GetposState.getvalid` / `hilitefunc`) are closures, so
  `__getstate__` drops those two (belt-and-braces — they are installed
  only for the duration of a prompt, which never spans a save).
- **No C save/restore functions are ported.**  The pickle IS the
  serializer and Python keeps the object graph's references, so
  `save_timers` / `restore_timers` (2667-2728), `save_light_sources`
  / `restore_light_sources`, `save_dungeon` / `restore_dungeon`,
  `save_track` / `rest_track`, `save_worm` / `rest_worm` need no
  code; C's `relink_timers` / `relink_light_sources` are the port's
  no-ops.  The `save-format` token's three rows name exactly those
  functions: phase D closes `track.py` + `worm.py` and, once the
  `dungeon.py` row's `ledger_to_dnum` / `ledger_to_dlev` half is
  checked (it may be re-tokenised rather than deleted), retires the
  token to `LANDED_SYSTEMS` out of `KNOWN_NEED_TOKENS` in the same
  commit.
- The front-ends are the only I/O: `main.py --load PATH` /
  `main.py --save PATH`, and the web server's `POST /api/save`.
  (The seed-derived `make_rng` is bypassed on `--load` — the save
  carries the rng.)
- Pins (`tests/test_save.py`): the round-trip identity (turn, actors,
  items, levels); the SAME-NEXT-EVENTS pin (both halves step once
  and agree); the rng continues; the version mismatch raises; the
  mid-occupation save REFUSES with the player-facing line (and writes
  nothing); the same save then succeeds once the occupation ends;
  the `getpos` callbacks survive being dropped.

### Phase E — `core/bones.py` (M)

bones.c (16 fn), the dead hero's level: `can_make_bones` (355-385),
`savebones` (402-626), `getbones` (630-757), `resetobjs` (50-193),
`sanitize_name` (197-220), `drop_upon_death` (258-303),
`give_to_nearby_mon` (225-255), `fixuporacle` (307-352),
`remove_mon_from_bones` (389-399), `bones_include_name` (762-781),
`set_ghostly_objlist` (784-791), `fix_ghostly_obj` (796-816),
`newebones` (818-830), `free_ebones` (833-840), `no_bones_level`
(17-34), `goodfruit` (41-48).

- A bones file is a pickled level snapshot (`BonesFile`), the same
  serializer as phase D — that is why this waits for D.
- Core stays I/O-free: `savebones` RETURNS the record and `getbones`
  TAKES one; the store (a file / directory under the front-end) is
  the front-end's, exactly like the save blob.
- Wired at the death path (`world.over` in `step.py` / the hero
  `DeathEvent` in `rules.apply_damage`) and at level generation
  (`mklev` / `worldgen.generate_level` → `getbones`).
- Closes the 4 `bones` rows (`priest.clearpriests` / `restpriest`,
  `shk.restshk` ×2) — those are the bones-save/restore munging and a
  dead hero's bill.

### Phase F — the closure sweep

`python tools/list_skips.py --need timers` (and `melt-ice`, `light`,
`lamp-state`, `burning`, `bones`, `save-format`) is the work list
(26 rows over 7 tokens, §1).  Every row that names the new machinery
either closes (the branch is now live) or is re-tokenised to what it
actually waits for.  Token bookkeeping per the house rule: a token
whose LAST row closes enters `LANDED_SYSTEMS` and leaves
`KNOWN_NEED_TOKENS` in the SAME commit.  Also here: the `dohide`
writer (`You.uundetected` becomes writable) and `polyself`'s
`set_uasmon` light-source arm — the two prose skips of group 18.

## 4. Per-wave gates (unchanged)

mypy → flake8 → black → whole-suite pytest → mutation check every
new pin (neuter / run keyword / restore / read-back / re-run) →
ledger recount IF a row moved → `nethack_index/INDEX.md` regenerated
when the tree changed → HANDOFF §2/§4/§5 + CHANGES.md + this plan's
status header → commit.  A scratch probe is a real test file
(`tests/test_zz_scratch_*.py`) and goes to `.trash` after.

## 5. C-fidelity reminders that bind this plan

- **Compatibility is not 100 % — C is ground truth for the semantics
  of a branch that IS ported.**  A deliberate divergence is allowed
  if it is documented AND the player is told (the divergence policy,
  top of this file).  The save-vs-occupation refusal is the first:
  refuse the C-legal save, and print the reason.  Never a silent
  difference; never a crash-like refusal.
- Read every span from the symbol index first — never the C file
  whole (`timeout.c` is 2.8k lines, `burn_object` alone is 300).
- The timer queue is ORDERED BY `when` with a LIFO tie rule
  (insert_timer, 2466-2480); `run_timers` pops while
  `when <= svm.moves` and decrements an object's `timed` counter.
  Pin the order, not "a timer fired".
- `nh_timeout` runs ONCE per turn (allmain.c 266-274); C's property
  countdown (`HStun` …) is NOT in the timer list — do not fuse the
  two.
- `Item.lamplit` (PLAN-APPLY phase D) is the lit flag; a light source
  is a SEPARATE list entry (x, y, range, type, id — hack.h 614-621),
  created by `begin_burn` and removed by `end_burn` / `snuff_light_source`.
- `do_light_sources` feeds `vision.py`'s TEMP_LIT step before the
  IN_SIGHT loop (vision.c 703): the vision order is the gate.
- A bones file is a saved LEVEL, not a saved game: `getbones` is
  called from the level generator, `savebones` from the death path.
- The save is Python-native (pickle).  There is no `sfbase` /
  `sfstruct` / `revision` port and no `EDITLEVEL` uplift; the
  contract is the round trip plus `SAVE_VERSION`.

## 6. Out of scope

- The C binary save format (`sfbase.c`, `sfstruct.c`, `revision.c`,
  `dlb.c`) — deliberately not the target (PLAN-SKELETON Wave 7).
- `arti_light_radius` / `arti_light_description` and every artifact
  arm — they wait for the artifact system.
- `#pray` / the gods, the endgame, `allmain.c`'s `newgame` /
  `moveloop_core` — their own plans.
- The `dohide` writer's `#monster` command surface (the `hiding`
  token's monmove / ball rows are a different family).
