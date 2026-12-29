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

**THE IMMEDIATE TASK: PLAN-ITEMS phase E (remainder) -- the
genocide prompt and the `create_particular` wizard family.**  The
phase E core LANDED this session (the `doread` / `seffects` split,
the text tables, `forget`, the cloud highlight set, `cant_revive`;
ledger 1803 -> 1798 rows / 448 -> 447 tokens, 20 pins in
`tests/test_read_phase_e.py`).  What remains, in order:

1. **The genocide pair** (2638-3017): `do_class_genocide` (the
   blessed class arm -- the class prompt rides the TEXT question,
   phase P's `getlin` machinery; see how `_seffect_genocide`'s
   decision-5 pick is documented) and `do_genocide`'s getlin ladder
   ("none" / "?" answers, the 5-try refusal, `name_to_mon`).
   The ported core is `_seffect_genocide` (how == 0 / 1 arms) --
   the blessed read currently collapses to the same plain pick.
   Existing ledger rows: 2639-2821, 2855-2890, 2892-2896,
   2909-2912, 2914-2928, 2939-2948, 2969-2993, 2995-2995,
   3008-3016.  `cant_revive` (3112-3135) is already ported -- the
   genocide arm's unique-corpse half can reuse it.
2. **`create_particular_parse` / `create_particular_creation` /
   `create_particular`** (3137-3409) -- wizard mode (`#monster` /
   `#wish` family).  Wizard-only: port the parse + creation
   helpers over the landed `makemon` / `cant_revive`, or keep them
   as a single named wizard-token row with the exact C spans.
3. **The `display` closure**: the remaining `display` rows in
   `scrolls.py` are triaged -- the colour-word ones get the
   `hcolor` table (phase J), the redraw ones become named
   divergences.  (`p_glow1-3`'s hcolor words, 666-686, are the
   first candidates; the `litroom` / `punish` display rows follow.)

Do NOT redo the landed core.  `forget`'s meverseen walks stay a
named skip (no per-monster ever-seen flag); the `doread` pre-seffects
arms (365-577) stay a named skip under the `read-arms` token.

**PLAN-ITEMS LANDED so far: 0, P, A, B, C, I, G, F1, F2, D, D2,
E (core).**  Remaining: **E (genocide prompt + wizard family)**,
then **H last** (needs PLAN-EQUIPMENT phase A).  PLAN-STATE stays
the fallback; PLAN-EQUIPMENT is the companion plan.  The groups
3-8 queue is PARKED behind these.

## 2d. SESSION NOTE (phase E core -- LANDED)

- `core/scrolls.py`: `seffects(world, mon, item, rng, coord) ->
  (events, used_up)` is read.c 2194-2292's dispatch table (C's
  return value: 1 when the effect used the scroll up itself --
  fire 1866, identify 2071, gold/food failure arms -- 0 for the
  caller's useup); `doread` (330-648) is the entry point and
  `read_scroll = doread` keeps the pins' name.  The FIRE
  `run_effects` drive moved with its arm into `seffects`; the
  purity pin moved too.
- The text tables (88-312) sit at the top of `core/scrolls.py`:
  C's strings verbatim (71 shirt rows counted against the C
  source).  C's `o_id` hashes read `world.birth` as ubirthday and
  a stable hash of `Item.id` as o_id (no o_id field); erosion
  rides `engrave.wipeout_text`.
- `forget(world, howmuch, rng)` (1020-1041) wired into
  `seffect_amnesia` (1830-1848): punished `bc_felt` clear,
  `losespells` under ALL_SPELLS only (blessed keeps spells), then
  `drain_weapon_skill(rnd(howmuch ? 5 : 3))` -- the count die
  draws unconditionally, C's `rnd()` evaluated before the drain.
  The Maud ladder then the `exercise(A_WIS, FALSE)` tail (1847,
  every arm).  The two old amnesia pins were re-grounded with
  forget's count die first.  Lesson: a skills-None hero still
  draws the count die -- an unconditional-draw guard that skips
  on `skills is None` is a fidelity bug.
- `display_stinking_cloud_positions` (1088-1113) is the
  `cloud_target_set` on `World.getpos_state` (the
  `display_spell_target_positions` precedent); the `can_center_cloud`
  `dist2 < 32` cut is tighter than the 6-scan.
- `cant_revive` (3112-3135): the guard/cleric/angel -> zombie
  ladder (shopkeeper only when NOT reviving), worm tail -> worm,
  unique-corpse -> doppelganger (the `has_omonst` test is always
  False -- no Item omonst field).
- Verification: 20 new pins (`tests/test_read_phase_e.py`); two
  mutation checks killed their pins (shopkeeper `!revival` gate,
  blessed forget's ALL_SPELLS gate) and were restored by read-back;
  a first `forget` 5/3 mutation survived and produced the pin
  that exposed the unconditional-draw bug.  Ledger 1803 -> 1798
  rows / 448 -> 447 tokens (`book-text` / `cloud` retired,
  `read-arms` entered); `test_scroll_purity`'s fire-drive pin
  moved to `seffects`.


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
