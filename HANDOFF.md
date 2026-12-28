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

**THE IMMEDIATE TASK: none -- PLAN-ITEMS phase D LANDED.**
`percent_success` lifted whole, the 5.0 spells
(`cast_protection` / `spell_backfire` / chain lightning), `rejectcasting`
+ `docast`, and `spell_hit_bonus` wired into `dobuzz`.  Suite **5617
passed / 64 skipped**; ledger **1804 rows / 449 tokens**; mypy +
pyflakes clean; black run.  See the session note below for what
landed and what stayed open.

**THE WORK ORDER: PLAN-ITEMS** -- gap-matrix row 9 (Items & objects)
made DEEP (`PLAN-ITEMS.md`).  Landed: **0, P, A, B, C, I, G, F1, F2,
D**.  Remaining: **D2 (the aimed spells)** -- spell.c 1606-1757
(`spell_aim_step` / `can_center_spell_location` /
`display_spell_target_positions` / `throwspell` / `tport_spell`) over
the landed `core/getpos.py` -- then **E** (read.c `doread`, the text
tables, `forget`, genocide), then **H last** (needs PLAN-EQUIPMENT
phase A).  PLAN-STATE stays the fallback; PLAN-EQUIPMENT is the
companion plan.  The groups 3-8 queue is PARKED behind these.

## 2d. SESSION NOTE (phase D -- spell.c's cast path + the 5.0 spells -- LANDED)

- `core/spells.py`: `percent_success` (2172-2292) whole -- the role
  table, ACURR, gear arms (`_worn_otyp` + `UARMBON_H/G/F` 4/6/2),
  shield-weight quartering, skill/level difficulty with `math.isqrt`.
  The demo hero lands at **24 for magic missile** (was the demo
  collapse's 78); high-level spells at level 1 are legitimately 0%.
  `spell_skilltype` (855-859) + `skill_based_spellbook_id` (863-906);
  `spell_menu_rows` / `spellretention` now read the real formula.
  `cast_spell` pays the fizzle's HALF energy (C 1371-1378) and
  exercises the skill on a successful cast (1597-1599).
  `cast_protection` (1103-1177) with new `You.uspellprot / uspmtime /
  usptime` fields (filed in the frozen YOU_FIELDS list);
  `spell_backfire` (1180-1217) via `apply_confusion / apply_stun`
  (talk=False, durations added to existing counters);
  `rejectcasting` (686-708) + `docast` (818-829) -- `can_chant` is
  a named `chant` skip (no chant state); `propagate_chain_lightning`
  / `cast_chain_lightning` (951-1100) as a FIFO queue over the C
  movementdirs order (0 W, 1 NW, 2 N, 3 NE, 4 E, 5 SE, 6 S, 7 SW),
  damage through `_zap_lightning` at 2 dice.
- `core/zap.py`: `spell_hit_bonus` (3523-3558) -- the skill + DEX
  ladder -- wired into `dobuzz`'s monster squares.  `zap()` now
  folds casts into `BZ_U_SPELL` (10..19) when `spec.spell_otyp` is
  set (previously every spec folded into `BZ_U_WAND`); dobuzz
  recovers the otyp as `SPE_MAGIC_MISSILE + (btype % 10)` -- the
  five RAY spellbook rows are contiguous (objects.h 1296-1307).
  Hero square and wands keep bonus 0 (C 4976).
- Ledger: 1808 -> 1804 rows / 448 -> 449 tokens.  `spell-skill`
  RETIRED (dropped from KNOWN_NEED_TOKENS, entered in LANDED_SYSTEMS
  -- same commit, both halves).  `chant` added; `swallow` re-added
  to KNOWN_NEED_TOKENS (its chain-lightning uswallow arm is open,
  though the token still has a LANDED_SYSTEMS entry -- the oracle
  test tolerates a token that is both).
- Pins: 36 new (`tests/test_spells_percent_success.py` 13,
  `tests/test_spells_cast_protection.py` 18,
  `tests/test_spells_hit_bonus.py` 5) + re-grounded pins in
  `test_spells.py` / `test_spells_memory.py` (menu fail 22% -> 76%,
  sleep / polymorph / death given the skill the formula needs, the
  beam-continuation pin given P_BASIC attack skill, `SPELL_OTYP`
  length 9 -> 11).  Mutation checks killed the percentile-boundary
  (`>` -> `>=`) and skilled-bonus (2 -> 0) flips; both reverted.
- **Open from phase D (D2, the aimed spells):** the `spell-targeting`
  token's rows stay in `core/spells.py` (1606-1757).  `throwspell`
  needs `getpos` wiring (the port has `core/getpos.py`); `tport_spell`
  is the wizard-mode teleport-away hide/ADD pair over `You.spells`.
  `dowizcast` (786-815) is a wizard-token row, still open.
  `spells` token keeps 4 rows (initialspell, losespells in uhitm,
  teleport-away arm, role.c oc_skill write) -- NOT retired.

## 3. How to work a wave (standing house rules)

1. **Plan first, then execute.**  Read the PLAN section + the C
   spans (verify line numbers against the clone) before writing
   code; the previous session's `previous_result.md` post-mortem
   is in the prompt history.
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
