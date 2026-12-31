# PLAN-QUEST.md — quest gameplay (`src/quest.c` + `src/questpgr.c`)

**Status: NOT STARTED (phase 0).**  Written against the tree at commit
`391c929` (ledger **2016 rows / 468 tokens**, suite 6077 passed / 64
skipped).  Spans verified against `nethack_index/symbols/quest.json`
and `.../questpgr.json`; the ledger rows against
`python tools/list_skips.py --need quests`.

## 1. Why — what exists and what does not

The **level programs exist and are tested**: `core/levels/` carries all
**65 quest levels** (13 roles x `strt` / `loca` / `goal` / `fila` /
`filb`), and `tests/test_quest_arc.py` .. `test_quest_wiz.py` pin them.
The **topology program exists** too: `core/dungeon_data.py` describes
The Quest (bonetag `Q`, `x-strt` / `x-loca` / `x-goal`),
`dungeon._fixup_level_locations` rewrites the `x-` protos to the role's
filecode, and `core.mklev.place_branch` / `mkportal` /
`teleport.domagicportal` can place and fire a portal.

What is missing is **everything that makes those levels a quest**:

| C file | fn | lines | home today |
|---|---|---|---|
| `quest.c` | 22 | 523 | — |
| `questpgr.c` | 22 | 684 | — |

- no `quest_status` (C's `struct q_score`, `include/quest.h` 8-41) —
  no leader / nemesis / "quest started" bookkeeping at all;
- no `u.uevent` (`qcalled` / `qexpelled` / `qcompleted`) and no
  `u.uhave.questart` (C `you.h` 39-58 / 30-37);
- no leader, nemesis or quest-guardian talk, no `finish_quest`, no
  `expulsion`, no `is_pure` / `ok_to_quest` gates;
- no pager: the 13 roles' quest text (C `dat/quest.lua`) is not in the
  tree, and neither is its `%X` template engine.

**Reachability — the structural blocker.**  In play the world is a
linear ladder: `World.lev` + `World.levels: dict[int, Map]`
(`types.py` 2573-2580), filled by `worldgen.generate_level`.  The
topology (`World.dungeons` / `World.sp_levchn` / `World.branches`) is
built by `core.dungeon.init_dungeons`, which **`new_world()` never
calls** — only `tests/test_dungeon.py` does.  So the quest levels are
code no player can reach yet, and neither is the quest portal.  A quest
plan that does not say this first is a plan that lands code nothing
runs.

## 2. The ledger rows this plan closes

| token | rows | where |
|---|---|---|
| `quests` | 12 | `role.py` 4 (the leader / guardian / nemesis / godgend fixups), `teleport.py` 3 (the `In_quest` range arm and the two `level_tele` fixups), `monmove.py` 2 (the `qst_guardians_respond` arm and the guardian disjuncts), `dogmove.py` 1, `throw.py` 1 (`special_obj_hits_leader`), `zap.py` 1 (the `Is_qstart` disjunct) |
| `quest-artifacts` | 2 | `dogmove.py` 1, `throw.py` 1 |
| `quest-art` | 1 | `zap.py` 1 (the knight double-damage gate's `u.uhave.questart`) |
| `lich-quests` | 3 | `scrolls.py` 2, `adarms.py` 1 (the Vlad / LICH corpse dust) — a **different** subsystem: the lich-quest corpse rule, not the Quest |

18 rows, four tokens (the three quest tokens plus the lich one, which
needs only `mcorsenm` checking, not this plan).

## 3. The phases

| Phase | Module | C (fn) | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth | — | S | — |
| P | the reachability prerequisite (the topology in play) | — | L | — |
| A | `core/quest.py` — the state and the gates | quest.c 139-177, 89-136 | M | P (for the gates to be reachable) |
| B | `core/quest.py` — the assignment ladder | quest.c 25-87, 185-279 | M | A |
| C | `core/quest.py` — the talk | quest.c 281-518 | M | A |
| D | `core/questpgr.py` — the pager data + engine | questpgr.c (22 fn) | L | A |
| E | the wiring (the C call sites) | quest.c callers | M | B, C, D |
| F | the quest artifact end-to-end | questpgr.c 68-72 + the artifact plan | M | PLAN-ARTIFACTS |
| G | the closure sweep | — | M | all |

### Phase 0 — the ledger truth (S, comments only)

- The 18 rows above exist already.  Phase 0 adds the **home rows**:
  `core/quest.py`'s module docstring carries quest.c's 22 functions as
  `SKIP:` rows (the `core/artifact.py` precedent), and
  `core/questpgr.py`'s carries questpgr.c's 22 — the ledger is the
  to-do list, so the to-do list must be grep-able before code exists.
- Two **new tokens** (add to `KNOWN_NEED_TOKENS` in
  `tools/list_skips.py` and move `tests/test_skip_markers.py`'s pins in
  the same commit): `quest-text` (the `dat/quest.lua` conversion) and
  `quest-status` (the `q_score` state).  `quests` stays the token for
  the call-site rows.

### Phase P — the reachability prerequisite (L)

**Not quest code**: the quest cannot be played until a game runs on the
topology.  The decisions this phase takes (they are plan-level, so they
are written down here):

1. `new_world()` calls `core.dungeon.init_dungeons(world, rng)` when it
   builds a generated world (the demo cave stays the pinned cave: no
   topology, no draws).
2. A level's identity becomes `(dnum, dlevel)` — `World.uz` already is
   that pair (`types.py` 2585).  `World.levels` gains a `DLevel` key (or
   the existing int key becomes `lev` within `uz.dnum`), and
   `stairs.goto_level` reads `world.dungeons[uz.dnum].dunlev_ureached`
   instead of a flat `max_lev`.
3. `mklev`'s level generation consults `dungeon.find_level` /
   `is_special` and, for a special level, calls
   `core.levels.build_level(world, map_, rng, proto)` — the 65 programs
   are already registered by stem.
4. `place_branch` is called from `mklev.makelevel` at C's site
   (`mklev.c` 1381-1390 / 1694-1751) so the branch portals and stairs
   exist.
5. The demo world keeps its pinned draw sequence: `init_dungeons` draws,
   so it runs only for `generator != DEMO` (the `--mklev` / `--cavern`
   worlds and the new `--topology` world).

Pins: a generated world has `dungeons` non-empty and `quest_dnum >= 0`;
a quest level builds through `build_level` when `uz` names it; the demo
world's draw count is unchanged (the standing
`test_new_world_makes_no_new_rng_draws` pin).

> If the topology-in-play work is taken as its own plan (a
> PLAN-TOPOLOGY.md), phase P shrinks to "call the reader" and the quest
> phases below are unchanged.

### Phase A — the state and the gates (M)

New `core/quest.py`.

- **`World.quest_status`** — C's `struct q_score` (`include/quest.h`
  10-50).  A dataclass (or an int + named masks), one field per
  bitfield, C's names: `first_start`, `met_leader`, `not_ready`,
  `pissed_off`, `got_quest`, `killed_leader`, `first_locate`,
  `met_intermed`, `got_final`, `made_goal`, `met_nemesis`,
  `killed_nemesis`, `in_battle`, `cheater`, `touched_artifact`,
  `offered_artifact`, `got_thanks`, `ldrgend`, `nemgend`, `godgend`,
  `leader_is_dead`, `leader_m_id`.
- **`You.uevent`** — C's `struct u_event` (`you.h` 39-58).  Add the
  struct with C's bit names; the quest bits are `qcalled`, `qexpelled`,
  `qcompleted`.  (The remaining bits — `uhand_of_elbereth`, `invoked`,
  `udemigod`, ... — get their fields in the same dataclass so the
  later prayer / endgame plans write rather than re-home state.)
- **`You.uhave`** — C's `struct u_have` (`you.h` 30-37): `amulet`,
  `bell`, `book`, `menorah`, `questart`.  Today `zap.py` 3536 waits for
  `u.uhave.questart`.
- The gates:
  - `ok_to_quest` (139-144) — the `is_pure(FALSE) > 0 || Qstat(killed_leader)`
    pair;
  - `not_capable` (146-150) — the refusal text for a hero who is not
    ready;
  - `is_pure` (152-177) — the alignment / level ladder, over
    `MIN_QUEST_ALIGN = 20` (`You.ualign_record`, written by
    `attrib.adjalign`) and `MIN_QUEST_LEVEL = 14` (`You.ulevel`), and
    the `Qstat(pissed_off)` / `Qstat(not_ready)` arms.
- `role.role_init`'s three fixups close here too (`role.py` 4 rows):
  `ldrgend` / `nemgend` / `godgend` (role.c 2028-2085) — the `rn2(2)`
  gender rolls and the `kv` / `svq` writes they guard.  **Draw order**:
  these are `role_init` draws, and `role_init` runs in `new_world` for a
  generated world; the demo's `_role_init_demo` stays draw-free.

Pins: the two thresholds at 19/20 and 13/14; `killed_leader` overrides;
`is_pure(TRUE)` vs `is_pure(FALSE)` (C's two modes differ — read 152-177
before writing); the three gender rolls draw once each.

### Phase B — the assignment ladder (M)

- `on_start` 25-37 (first entry onto `qstart_level`),
  `on_locate` 39-59, `on_goal` 61-87, and `onquest` 89-104 — the
  per-level-arrival hook (C's caller: `do.c` 1899, in `goto_level`).
- `nemdead` 106-113 and `leaddead` 115-122 — the death hooks (C
  callers `mon.c` 2774 / 2781, in `monkilled`).
- `artitouch` 124-136 — the pickup touch (C caller `invent.c` 989, in
  `addinv`).
- `expulsion` 185-216 — the `level_tele` to the quest start when the
  hero is expelled.
- `finish_quest` 225-279 — the completion ladder (C callers:
  `dothrow.c` 2194 and `chat_with_leader` 297/311).

Pins: each `qcalled` / `qexpelled` / `qcompleted` transition sets its
bit AND its `quest_status` partner; `onquest` is a no-op off the quest;
`finish_quest`'s two entry shapes (the artifact vs the thrown unique).

### Phase C — the talk (M)

- `chat_with_leader` 281-368, `leader_speaks` 370-391,
  `chat_with_nemesis` 393-400, `nemesis_speaks` 402-422,
  `nemesis_stinks` 425-438, `chat_with_guardian` 440-448,
  `prisoner_speaks` 450-470, `quest_chat` 472-492, `quest_talk`
  494-511, `quest_stat_check` 513-518.
- C callers: `monmove.c` 715 (`quest_stat_check`), 722 / 981
  (`quest_talk` — the leader / nemesis speak when they are near);
  `sounds.c` 731 (`quest_chat` — the `#chat` command).  The port's
  `TalkCommand` exists (`core/commands.py` 266) and its `step` arm
  exists; the `sounds.c` chat layer is **not** ported, so phase C wires
  `quest_talk` at the `monmove` site (C's own automatic arm) and adds
  the `#chat` dispatch as a named row until `sounds.c` lands.
- Every string comes from the pager (phase D) — no literal quest text
  in `quest.py` except C's own impossible() guards.

### Phase D — the pager (L)

New `core/questpgr.py` plus the data.

- **The data**: `dat/quest.lua` (13 roles + `common` + `msg_fallbacks`)
  converted to a Python table by `tools/convert_questtext.py` — the
  `nethack_index/NETHACK-CONVERSION-QUEST-PLAN.md` file is the data /
  token reference (`%p` player, `%l` leader, `%o` artifact, `%n`
  nemesis, `%g` guardian, `%d` deity, `%H` homebase, `%a` alignment,
  plus the grammar suffixes `C` / `a` / `h` / `i` / `j` / `p` / `s` /
  `t`).  No Lua runtime.
- **The engine**: `com_pager_core` 469-627 (the dispatcher),
  `convert_line` 329-422, `convert_arg` 237-327, `qtext_pronoun`
  200-235, `skip_pager` 460-467.
- **The delivery**: `deliver_by_pline` 424-438 and
  `deliver_by_window` 440-458 become event producers (a
  `MessageEvent` list / a text-window event) — the port never prints
  from the core.
- **The helpers**: `quest_info` 32-48, `ldrname` 51-59,
  `neminame` 125-133, `guardname` 135-141, `homebase` 143-147,
  `stinky_nemesis` 151-196, `is_quest_artifact` 68-72,
  `find_quest_artifact` 90-122, `qt_pager` 645-650, `qt_montype`
  652-667, `deliver_splev_message` 670-680, `com_pager` 639-643,
  `free_questpager` 630-637 (a no-op in Python — named).
- Pins: the token substitution table (one pin per token and per
  suffix); the fallback chain (`goal_alt -> goal_next`); a role's
  `assignquest` resolves with the leader's name; an unknown msgid is
  C's `impossible` not a crash; the data table's row count per role.

### Phase E — the wiring (M)

The five C sites that gate on `ok_to_quest` and the four that drive
quest state, each with its own pin (the call site is the feature):

| C call site | what the port wires |
|---|---|
| `do.c` 1585 | the level-entry refusal onto `qstart_level` |
| `do.c` 1899 | `onquest` at `goto_level` |
| `dokick.c` 1952 | `ok_to_quest` gate of the quest-level kick arm |
| `zap.c` 3292 | `ok_to_quest` gate of the quest-level zap arm |
| `pager.c` 1605 | the quest-level look description |
| `invent.c` 989 | `artitouch` on pickup |
| `dothrow.c` 2194 | `finish_quest` on the thrown artifact |
| `mon.c` 2774 / 2781 | `nemdead` / `leaddead` on the kill |

`monmove.py`'s two `quests` rows (`mon.c` 4214-4224 and 4321-4322: the
shk / priest shrug arms and `qst_guardians_respond`) close here too.

### Phase F — the quest artifact end-to-end (M)

- `is_quest_artifact` (questpgr.c 68-72) reads `Item.oartifact` +
  the table's `role` — depends on PLAN-ARTIFACTS phase A/B.
- The `u.uhave.questart` writer (pickup / drop), closing `zap.py`'s
  `quest-art` row (zap.c 165: the knight double-damage gate).
- The launcher +1 (`dothrow.c` 220-222) and the dog preference
  (`dog.c` 1008) — the two `quest-artifacts` rows.

### Phase G — the closure sweep (M)

`python tools/list_skips.py --need quests` (and `quest-artifacts`,
`quest-art`) is the work list.  Each row closes or is re-tokenised to
what it actually waits for.  When the LAST row of a token closes, the
token moves to `LANDED_SYSTEMS` in the same commit
(`tools/list_skips.py` + `tests/test_skip_markers.py`).

## 4. Design decisions that bind

1. **Quest state is `World` / `You` state**, never module globals
   (C's `svq.quest_status` / `u.uevent` / `u.uhave` all become fields).
2. **The quest text is data, not code**: a generated table from
   `dat/quest.lua`; a missing msgid is a named error, not `KeyError`.
3. **`quest_talk` / `quest_chat` are producers**: they return the
   message events; the `step` / `monmove` caller runs them.
4. **No quest string is duplicated in `quest.py`** — if C prints it,
   the pager owns it.
5. **The demo cave stays questless**: none of this runs for
   `generator == DEMO`, and no demo draw moves.
6. **`qstart_level` / `qlocate_level` / `qgoal_level`** follow the
   topology (C's `dungeon.c` globals become lookups on `world.dungeons`
   at `quest_dnum`), not a new pair of globals.

## 5. Testing — the spec for `tests/test_quest.py`

- **A. the state** — the `q_score` defaults (all zero / `NON_PM`),
  the `uevent` / `uhave` bit setters, `leader_m_id` identity.
- **B. the gates** — `is_pure` at 19/20 and 13/14, `ok_to_quest`,
  `not_capable`'s line.
- **C. the ladder** — `on_start`/`on_locate`/`on_goal` fire once each
  (`first_start` / `first_locate` / `made_goal`); `nemdead` /
  `leaddead`; `artitouch`; `expulsion`; `finish_quest`.
- **D. the talk** — `quest_talk` dispatches on the role's `ldrnum` /
  `neminum` / `guardnum`; the leader's two states (not ready / ready);
  the nemesis's three lines; a non-quest monster is a no-op.
- **E. the pager** — the token table, the fallback, one role's full
  `assignquest` text rendered from the generated data.
- **F. the wiring** — one pin per C call site in the table above (the
  `goto_level` hook, the `addinv` touch, the `monkilled` hook).
- **G. determinism** — the demo world's draw count unchanged; a quest
  world's `init_dungeons` draws are seeded and pinned (the
  `tests/test_dungeon.py` seeded-pin style).

## 6. Gates (per wave, unchanged)

mypy -> flake8 -> black -> whole-suite pytest -> `test_skip_markers.py`
alone -> mutation check every new pin -> ledger recount -> CHANGES.md
entry, HANDOFF §2, this file's status header -> commit.

## 7. Out of scope

- The lich-quest corpse rule (`lich-quests`, 3 rows) — `mcorsenm`
  data only.
- The endgame (the Sanctum, the Amulet, the Elemental Planes) — its own
  plan; the `sanctum-endgame` rows stay.
- `sounds.c`'s `#chat` command (the whole chat layer) — a named row
  here, its own plan.
- The `dat/quest.lua` *text* is C's; this plan ports the engine, not
  the prose.
