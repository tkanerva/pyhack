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

**THE IMMEDIATE TASK: PLAN-ITEMS phase E — read.c: `doread`, the text
tables and the leftovers (L).**  Read the phase section in
PLAN-ITEMS.md (search "### Phase E"), then work in this order:
1. **The split**: `doread` (330-648) becomes the entry point (the
   getobj result, `pickup_prev`, the 609-611 scroll-vs-book route,
   the "As you read the scroll, it disappears." line and its
   `nodisappear` exceptions, the `useup`); `seffects` (2194-2292)
   is the dispatch table.  `read_scroll` keeps its name as `doread`'s
   Python alias (the existing pins).
2. **The text tables** (88-312): `erode_obj_text`, `tshirt_text`,
   `hawaiian_motif`, `hawaiian_design`, `apron_text`,
   `candy_wrapper_text`, `assign_candy_wrapper` — C's strings verbatim
   (a data module or the top of `core/scrolls.py`).
3. **The recharge tail** (79-86, 652-725): `cap_spe`, `stripspe`,
   `p_glow1-3`, `charge_ok` — the `tool-state` rows.
4. **`forget`** (1020-1041) — the amnesia scroll's real forget (needs
   phase C's spell memory, landed): C's Maud ladder and the
   `forget_engravings` / `forget_objects` calls.
5. **The genocide pair** (2638-3017): `do_class_genocide` (the
   blessed class arm, needs the TEXT question for the class prompt),
   `do_genocide`'s getlin ladder.
6. **The cloud / wizard / particular**: `do_stinking_cloud`
   (3082-3106) + `display_stinking_cloud_positions` (1088-1113)
   over the landed `getpos`; `cant_revive` (3112-3135);
   `create_particular_parse` / `create_particular_creation` /
   `create_particular` (3137-3409) — wizard mode.
7. **The `display` closure**: the 16 `display` rows in `scrolls.py`
   are triaged: the colour-word ones get the `hcolor` table (phase
   J), the redraw ones become named divergences.
Pins: the text tables' strings, `forget`'s ladder, the class
genocide's class prompt, `cant_revive`'s gate,
`display_stinking_cloud_positions`' highlight set.

**PLAN-ITEMS LANDED so far: 0, P, A, B, C, I, G, F1, F2, D, D2.**
Remaining: **E**, then **H last** (needs PLAN-EQUIPMENT phase A).
PLAN-STATE stays the fallback; PLAN-EQUIPMENT is the companion
plan.  The groups 3-8 queue is PARKED behind these.

## 2d. SESSION NOTE (phase D2 -- the aimed spells -- LANDED)

- `core/spells.py`: `spell_aim_step` (1606-1615, ZAP_POS or an
  open DOOR/SDOOR), `can_center_spell_location` (1618-1624),
  `display_spell_target_positions` (1626-1651) -- the highlight
  window as `World.getpos_state.spell_target_set` (the window layer
  draws it), `throwspell` (1654-1702) over `core/getpos.py` (the
  front-end COORD ask with `getpos_sethilite` installed; gates in
  C's order; the water gates collapse to the constant False), and
  `tport_spell` (1706-1757) over `You.spells` (the hideaway pair,
  the return value is the reverse operation).  `walk_path`
  (dothrow.c 656-735) landed in `core/throw.py` (Bresenham, fixed
  dominant-axis iteration).
- The skilled fireball arm (spelleffects 1421-1452): at P_SKILLED+
  `cast_spell` asks throwspell and bursts with `_fireball_burst`
  (C's explode walk: `rnd(8)+1` centres, offset `rnd(3)-2`, bounce
  back to the picked centre off-map / unseen / wall / swallowed);
  the unskilled arm keeps the demo's adjacent `_fireball`.
  `CastCommand.coord` carries the pick through `core/step.py`, the
  console's `_cast_coord_command` and the web's `open_cast_coord`
  (+ the `reply` COORD branch keyed on question key "Z").
  `spells.cast_coord_prompt` is the pure gate both front-ends ask.
  Cone-of-cold keeps its beam arm.
- Verification: **5639 passed / 64 skipped** (was 5617); mypy +
  pyflakes clean; black run; ledger **1804 -> 1803 rows / 449 ->
  448 tokens**, `spell-targeting` retired to LANDED_SYSTEMS.
  22 new pins (`tests/test_spells_targeting.py`).  Two mutation
  checks killed their pins (the ZAP_POS `>= POOL` boundary, the
  ADD arm's `known=KEEN`) and were reverted; a first mutation
  survived and produced a new POOL-boundary pin.
- **Open from phase D2:** the cone-of-cold explode radius (the
  fireball's own damage table, phase H scope); `spells` keeps 4
  rows (initialspell, losespells in uhitm, teleport-away arm,
  role.c oc_skill write); `dowizcast` stays a wizard-token skip.
  Phase E's `do_stinking_cloud` should reuse the
  `display_spell_target_positions` / `GetposState.spell_target_set`
  pattern.

## 3. How to work a wave (standing house rules)

1. **Plan first, then execute.**  Read the PLAN section + the C
   spans (verify line numbers against the clone) before writing
   code.
2. **C is ground truth.**  Where a pinned test disagrees, C wins
   and the test is re-grounded with C's span cited at the pin.
   Compute re-grounded numbers from the formula, not by observing
   the run.
3. **Gates before commit:** mypy -> pyflakes -> black -> pytest
   whole suite -> `test_skip_markers.py` alone.  Then CHANGES.md
   entry, PLAN header, HANDOFF update, commit.
4. **SKIP ledger:** a row closes only when the branch is ported;
   a retired token leaves `KNOWN_NEED_TOKENS` and enters
   `LANDED_SYSTEMS` in the same commit (drift tripwire).  The pin
   in `tests/test_skip_markers.py` moves in the same commit.
5. **Mutation check** every wave: flip one constant / operator,
   confirm a pin dies, restore + verify by read-back in the same
   script.
6. **Draw streams:** a `SeqRng` that runs dry raises `IndexError`
   AT the draw site -- the traceback's last frame names the roll
   the pin forgot to budget.  The beam walk bounces off the east
   edge and re-tests monsters -- budget a second chance draw.
7. **House gotchas:** `cast_spell`'s bare-access rule -- a
   `you(hero).field` read must sit on a literal `you(...)` call,
   never an alias (the shape scanner, `test_monster_shape.py`).
   New `You` fields must be filed in the frozen `YOU_FIELDS` list
   in `tests/test_monster_shape.py`.  `zap_hit`'s bonus is 0 on
   the hero square by C's own rule (zap.c 4976) -- only the monster
   squares get `spell_hit_bonus`.  `equip()` sets only W_WEP /
   W_QUIVER -- armor fixtures must set `owornmask` themselves.
   Adding a `SpellType` member needs `SPELL_LEVELS` + `SPELL_OTYP`
   rows (and the `test_spell_otyp` length pin moves).
   `is_metallic()` takes an ITEM (it reads `_row(item).material`),
   not an Object row -- use `_row(object_type(otyp))` on a row.
   `tile_at` is not assignable -- set `.typ` / `.door_mask` on the
   returned tile, or write `w.map.tiles[y][x]`.
   `viz_clear` is read at `vision_recalc`, not lazily: pins that
   need an unseen square must recalc after the sight change.
8. **Unfinished-session detection:** if the tree is dirty at
   session start, finish the missing things, note it in HANDOFF,
   and commit before starting new work.

## 4. Tooling notes
See TOOLING.md (the field guide) -- read it before the first
tool-heavy action.  In short: no shell; `mypy_check__run_python`
is the edit engine (read_text / assert count==1 / write_text, in
one script); `rust__read_source_lines` for C spans (max 200
context each way); the pytest runner can serve stale bytecode --
commit, then run, and re-run once before debugging a contradiction.
