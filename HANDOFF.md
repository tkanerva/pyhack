# HANDOFF

## 1. Task & scope
Port NetHack (C, cloned at `../NetHack`) to pyhack, following the
PLAN-*.md specs and ARCHITECTURE.md's "Suggested next steps" queue.

This session executed the queue with the user's reorder: **PLAN-DROP
first, before PLAN-THROW** — wave 6c, the pack's floor / hand half
(`src/do.c`'s drop family + `src/wield.c`): items leave the pack
(`d` / `D`), the hands become the C mechanism (`w` / `x` / `Q` /
`X`, the `W_WEP` bit in place of `Monster.wielded`), and `'A'` takes
everything off in one turn.  Nothing in PLAN-THROW.md's or
PLAN-PICKUP.md's own scope was touched; their dependency rows were
updated (they read PLAN-DROP's phases as not-yet-landed).

## 2. Status
**Done (this session):**

- **`core/drop.py`** (PLAN-DROP.md phases A+B+G): `canletgo` (the
  three ported refusals — the worn `W_ARMOR | W_ACCESSORY` trap, the
  welded wielded weapon, the cursed loadstone), `drop` (the count
  prefix split via `splitobj`, the slot pre-clear in C's order), the
  `dropx` / `dropy` / `dropz` chain in the §6 order (`freeinv` → the
  slot clears → `flooreffects` → `place_object` → `stackobj`),
  `doddrop` (the snapshot batch, one turn, a refusal reports and the
  rest drops), the corpse-paranoia prompt as a pure question + the
  force-gated refusal, and `flooreffects` as the `FLOOR_EFFECTS`
  registry — empty, every C branch named with its span and the wave
  that owns it.
- **`core/wield.py`** (phases C+D+E): the `setu*` writers (`setuwep`
  the single writer of `W_WEP`), the `*gone` emptyers, the weld
  family, the gates (`wield_ok` / `ready_ok` / the bimanual-shield
  conflict / `can_twoweapon` with the cursed-alternate drop),
  `ready_weapon`, and the commands `dowield` / `doswapweapon` /
  `doquiver_core` / `dotwoweapon` / `drop_uswapwep`.
  `clear_slot_offpack` is the one direct mask write in the module
  besides `setworn`'s own (the out-of-pack form of the `dropz`
  clears, which run after `freeinv`, when the writers' inventory
  scan cannot find the item).
- **The `W_WEP` refactor** (phase C): `Monster.wielded` is GONE —
  the wielded state is `Item.owornmask & W_WEP`, read by
  `which_armor` (one mechanism for hero and monsters) and written
  only by the `setu*` writers.  `wielded_of`, the `worldgen` kit, the
  enchant-weapon destroy, `invent`'s `delobj` / `worn_suffix` /
  `is_inuse`, `setworn` (a displaced weapon ends two-weapon combat
  SILENTLY — C worn.c 90-91; the message is the caller's) and the
  uhitm / worldgen / rings / invent suites all moved off the field in
  the same commit.  A dangling wielded weapon is unrepresentable now:
  the slot is empty when the scan finds nothing.
- **The `'A'` command** (phase F, `core/worn.py`): `TAKEOFF_ORDER`,
  `count_worn_stuff`, `inaccessible_equipment` (answers False — the
  swallow machinery is unported, so the 'A' path never hits a
  NotImplementedError), `doddoremarm` (one turn over C's order; the
  weapon slots on C's do_takeoff branches; a cursed item REPORTS and
  the loop CONTINUES — the §6 trap).
- **The keymap** (decision 4): case-sensitive in the first letter —
  WASD retired (`w` wields, `d` drops), `w` / `W` / `T` / `A` / `d` /
  `D` / `x` / `X` / `Q<letter>` / `c<n/s/e/w>` / `Z<letter>` bound,
  `c` closes (C's own key), `Z` casts, capital `Q` still quits.  The
  table test (`tests/test_console.py::test_read_command_keymap_table`)
  pins every binding.
- **`tests/test_drop.py` (18 cases) + `tests/test_wield.py` (29
  cases)** — the suites the two systems had none of; `test_worn.py`
  gains the phase F suite, `test_console.py` the keymap table.
- **Baseline: 1463 → 1523 tests green**, `mypy` clean over 110 files,
  `flake8` / `black` clean on the touched files.  The pinned demo
  (`generator="demo"`) is untouched: the kit's sword carries the
  `W_WEP` bit instead of the id.
- Docs in the same commit: this HANDOFF, CHANGES.md ("The drop /
  wield wave"), PLAN-DROP.md (status header, the phase ✅ marks, the
  DoD box, the §7 landed row — and **archived to `done/`**, its scope
  fully in the tree), done/README.md (the landed table row, the
  "10 plans" list, the order), ARCHITECTURE.md (queue items, the
  inventory bullet + the new drop / wield bullet), PLAN-THROW.md
  (the dependency rows), PLAN-PICKUP.md (the `wielded` row, the
  `flooreffects` row), PLAN-INVENT.md (the blocked-on row), README.md
  (the key list) and main.py's help.

**Not done:** the `FLOOR_EFFECTS` entries (pool / lava / altar /
sink / grave / trap — the terrain waves; each is named with its span
in `core/drop.py`'s docstring); the shop's drop-theft hook
(`ship_object` / `sellobj_state`); the interactive `D` menu + the
getobj split / unsplit branches (PLAN-INVENT G's `select_many`); the
`t` key is still the take-off alias — PLAN-THROW decision 8 takes it
(C's `t` is throw); `uhitm` swings one weapon (the second attack is
the combat wave's, decision 10); `worn.welded` / `stop_donning` / the
per-type `<Type>_on/_off` remain named STUBs (the first is dead —
`core.wield.welded` is the real one; the rest the prop system's,
PLAN-ARMOR §5).

## 3. Files to read first
1. `core/drop.py`'s and `core/wield.py`'s docstrings — the whole C
   mapping, the decisions and the deliberate divergences (the §5
   lists) live there, span by span.
2. `tests/test_drop.py` and `tests/test_wield.py` — the conventions:
   the hand-built item over a REAL `OBJECTS` row (`_item`),
   `assert_item_locations` after every mutation (the location
   invariant is the drop path's heart), the refusal-continues trap as
   its own test, the turn count asserted for the batch.
3. `core/worn.py`'s `TAKEOFF_ORDER` + `doddoremarm` (line ~530 and
   ~1200) — the 'A' loop, its trap comment and the C branch
   citations.
4. `ui/console.py`'s `read_command` +
   `tests/test_console.py::test_read_command_keymap_table` — the
   keymap is one table; if you bind a key, the table test is where
   the binding lives.
5. `ARCHITECTURE.md`'s "Suggested next steps" — item 3 (Wave 6) now
   names the drop / wield landing, and **item 7 / the done/README
   order put PLAN-THROW next** (its PLAN-DROP prerequisites landed);
   the rest of Wave 6 is PLAN-INVENT C→E → PLAN-PICKUP.

## 4. Key discoveries
- **The §6 trap is the drop path's heart, and it fired on the way
  in.** The `dropz` order — clear the weapon slots, THEN
  `flooreffects`, THEN `place_object`, THEN `stackobj` — is the one
  that survives the floor pile eating the item: `stackobj` merges
  into the floor stack and the item's id may be gone when `dropz`
  returns, so nothing after it may touch the item.  The in-pack
  pre-clear in `drop` (C's order, before the message and `freeinv`)
  and the out-of-pack `clear_slot_offpack` (after `freeinv, where the
  writers' scan cannot find the item) are two different operations —
  C's `dropz` runs on the slot pointers for exactly this reason, and
  the port keeps both halves.
- **A merge can delete the second writer's idea of "the item" —
  again.** The drop wave hit the same defect class the stacking wave
  did (the previous HANDOFF's §4): `doddrop` takes a SNAPSHOT of
  (item id, count) pairs resolved before the loop, so a `stackobj`
  merge or a useup cannot invalidate the entries behind it; the
  console builds the snapshot too (`_drop_items`), and the
  corpse-paranoia answer rides `DropCommand.force` (a "no" makes the
  whole command a wait — C's getobj aborts).
- **The keymap reassignment is one commit or it is a minefield.**
  `w`/`W`, `t`/`T`, `d`/`D` all depend on the case-sensitivity;
  `c` (close) and `Z` (cast) took C's own keys only because the old
  `c` (cast) / `x` (close) bindings gave theirs up.  The table test
  exists so a regression in any one of the moved bindings fails ONE
  test, not a scattered set.
- **The `D` batch's "one turn" is the house rule made true by the
  snapshot.** C spends ECMD_TIME once for the whole command; pyhack's
  `step` advances the turn once per command, so the batch is one
  `step` call — the snapshot + the single `step` are what make "one
  turn for every item" true, and `test_drop.py` asserts the turn
  count.
- **`inaccessible_equipment` answers False instead of raising** —
  the swallow machinery is unported, so the equipment is always
  accessible.  The DoD's "no NotImplementedError reachable from
  worn.py" is the reason the named predicate exists at all: the 'A'
  loop calls it, and a raise there would be a crash, not a refusal.
- **The flake8 tool of this environment ignores
  E131/E302/F401/E501/E741/E203/W503** (`.local/libexec/mypy_check.py`),
  and the commit tool runs flake8 ONLY on the files it is given.
  `core/weapon.py:146-148` carries three pre-existing E704s
  (one-line `def`s) that predate this wave — left alone on purpose
  (weapon.py is not part of this commit; a fix is two lines + a test
  when it is next touched).
- **Run `black` on every touched file before committing** (23 files
  this session, all clean on the first run).

## 5. Next steps
1. **The queue moves to PLAN-THROW** (`dothrow.c` + `mthrowu.c` +
   `core/bhit.py`).  Its last external prerequisites landed this
   session (PLAN-DROP C/D: `setuwep` / `W_WEP` / `welded`,
   `setuqwep` / `W_QUIVER` / `doquiver_core`); the open rest of its
   §7 needs table is PLAN-INVENT C/D/E (naming, weight, gold — the
   reduced `core.invent.doname` serves until C lands, as it does for
   the drop lines).  Its phase 0 also lands
   `occupation.stop_occupation` (PLAN-BREATH's `dobuzz` waits for
   it), the `t`-key reassignment (decision 8 — the take-off alias
   goes, the keymap table test moves with it) and `MONS[PM_HUMAN]`.
   Note for phase 0's substrate audit: `World.new_ident` (its needs
   row) is `world.new_id` in the port — `splitobj`'s child uses it.
2. **Then Wave 6's rest** (PLAN-INVENT C→E → PLAN-PICKUP): `objnam`
   (C) is what the pickup / drop / shop messages are waiting for;
   encumbrance (D) is what PLAN-HUNGER's ticker waits for.
3. **Then PLAN-BREATH** (`dobuzz`) — the first real user of the ray
   code, and of `stop_occupation`.
4. Small items that can interleave: the 17 `read.c` `seffects()`
   STUBs, the full `mmove()` (monsters still cannot open doors),
   PLAN-MAKEMON phase F's monster groups, `m_dowear` (a monster's kit
   is carried, not worn), and the three pre-existing E704s in
   `core/weapon.py` (a two-line fix with a test, when weapon.py is
   next touched).
5. Keep this file updated per the 5 sections; keep every PLAN status
   header and `done/README.md`'s tables in sync in the same commit.
   A plan whose scope is fully in the tree moves to `done/` (PLAN-DROP.md
   did this session).
