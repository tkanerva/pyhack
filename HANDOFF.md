# HANDOFF

## 1. Task & scope
Port NetHack (C, cloned at `../NetHack`) to pyhack, following the
PLAN-*.md specs and ARCHITECTURE.md's "Suggested next steps" queue.

This session landed **PLAN-THROW phase B** (the previous handoff's
next step): `core/throw.py`, the hero's `t` — the single-shot path of
`src/dothrow.c` — plus the keymap commit the plan names (§3.8): `t`
is C's throw key, talk moves to `#talk`.  The session opened by
recovering an interrupted one: the phase B work was fully written on
disk and green but uncommitted (and `PLAN-THROW.md`'s header already
claimed it landed), so this session verified it (pytest / mypy /
flake8), committed it, and synced the docs.

## 2. Status
**Done (this session — commit b3f94bc):**

- **`core/throw.py` (phase B):** `dothrow` (351-376) → `ok_to_throw`
  (296-313, the notake / nohands refusals — the hero is a human so
  neither arm fires; the `check_capacity()` refusal is a *named*
  skip, §5.14) → `throw_ok` (316-348, the getobj filter as a pure
  "suggest" / "downplay" verdict) → `throw_obj` (86-293, the
  single-shot half: the refusals in C's order — canletgo (the drop
  wave's gate, welded already inside), "It's too heavy" (boulder
  without `throws_rocks`), "at yourself", the wet towel — the
  multishot block (C 171-260) is phase C's, the count is 1; the slot
  clear runs in C's order, in-pack, before the `freeinv`, and only on
  the unsplit item) → `throwit` (1510-1905, the `dz == 0` flight: the
  range from strength and weight, `bhit`, the landing
  `flooreffects` → `place_object` → `stackobj` — `stackobj`'s second
  caller — plus the minimal `dz != 0` landings until phase E) →
  `throwit_mon_hit` (1482-1507) → `thitmonst` (2066-2362, the weapon
  / ammo / `HEAVY_IRON_BALL` / `BOULDER` branches — the egg / pie /
  venom / potion arms take C's final else until E/F) → `tmiss`
  (2006-2023, the miss line + the 1/3 wake) → `omon_adj` (1968-2003,
  size / sleep / immobilized / object, the 1/10 un-freeze under
  C's guards).  **`thitmonst` has no `hmon` to call** (`uhitm`'s
  `hmon_hitmon` is a raising stub): it EMITS its `DamageEvent` /
  `StatusEvent` intents and `step` runs them through
  `rules.process_events` (the uhitm / mhitu producer pattern, never a
  direct hp write).  The phase-0 needs list and every named skip (each
  with its C span) are in the module docstring.
- **`ThrowCommand(item_id, dx, dy, dz)`** + one `step` branch (the
  hero phase, through `process_events`).  The console: `t<letter>`
  then the direction prompt (`u` / `d` for the third axis; `>` / `<`
  stay the stairs; an unknown answer is the east default), a bare `t`
  asks which item first (C's getobj half), a cancelled prompt is a
  wait (C: ECMD_CANCEL).  The §3.8 keymap commit moved with it: `t` →
  throw **and** talk → `#talk` (`ui/console.py`, `main.py`'s help,
  `README.md`, and both bindings pinned in the keymap table test).
- **Two status effects** in `rules._apply_status_event`: `"wake"`
  (tmiss's wake — the sleep counter clears; C's anger / mavenge
  bookkeeping is a named skip) and `"unstick"` (omon_adj's 1/10
  un-freeze — the stuck counter clears).  The draws stay at C's call
  sites (the SeqRng suites count them); the state change rides the
  choke point.
- **Tests:** the phase B section of `tests/test_throw.py` — the demo
  dagger east to the wall (out of the pack, `world.turn` +1,
  "You throw the dagger.", draw-free — an empty `SeqRng` is the
  tripwire); the `SeqRng`-forced hit emits the table's `wsdam` as a
  `DamageEvent` (the to-hit arithmetic spelled out in the docstring,
  including the two terms the plan's own numbers forgot — see §4); the
  choke-point apply; the miss ("The dagger misses the Goblin.", the
  landing **on the target's square**) + the wake as a `StatusEvent`;
  throwing the wielded weapon (the hand empty, no "(wielded)" tail);
  the wall adjacent (the own square); the refusals in C's order (too-
  heavy before self, C 127 < 133); the split / merge landing exits;
  the by-hand arrow (halved range + the C line); the `dz` landings;
  the `omon_adj` / `throw_ok` / `ok_to_throw` arms.  **1555 → 1570
  tests green**, mypy clean over 114 files, flake8 / black clean on
  the touched files.
- **Docs in the same commit:** CHANGES.md ("Wave 7a (PLAN-THROW phase
  B)"), PLAN-THROW.md (the status header, the phase B ✅ marks, the
  "beyond it" correction), done/README.md (the PLAN-THROW row, the
  order item and the baseline line).

**Not done:** PLAN-THROW phases C–H (the volley / `f` + quiver /
up-down / breakage / monsters that throw / spit + gold + tether), the
rest of Wave 6 (PLAN-INVENT C→E → PLAN-PICKUP) and PLAN-BREATH.
Phase C is writable today — `splitobj`, the merge rules, `stackobj`
and `freeinv` are all in the tree, and `dothrow` already receives the
`shotlimit` value (the console's `3t` prefix is what phase C wires).

## 3. Files to read first (for phase C)
1. `core/throw.py` — `throw_obj` is where the multishot block (C
  171-260) lands in place of the fixed count of 1, with the
  `shotlimit` clamp and the "You shoot N X." line; `throwit`'s
  landing chain is what each shot of the volley re-uses.
2. `PLAN-THROW.md` §4 phase C (the `multishot_class_bonus` role
  table at dothrow.c 38-83, the skill switch via
  `weapon.uwep_skill_type` + `Skills`, the ammo / launcher / race /
  crossbow-strength rules, the `rnd(multishot)` draw, the
  `shotlimit` clamp, the volley loop with the projected-hp abort and
  `endmultishot`) and §5.12 (the `m_shot` global becomes a `Volley`
  value) + §6 "The volley outlives the target" (the `mhitu`
  `hero_hp` projected-hp trick — damage is applied by
  `process_events` after the producer returns, so a naive loop
  over-shoots a dead target).
3. `core/weapon.py` — `Skills` / `P_SKILL` / `weapon_type` /
  `uwep_skill_type` / `weapon_hit_bonus` are the skill-switch
  inputs; `multishot_class_bonus` does not exist yet (phase C
  creates it, C span 38-83).
4. `core/drop.py`'s `D` batch loop — the snapshot pattern the volley
  loop should follow (a snapshot of (item id, count) pairs; a split /
  merge inside the loop cannot invalidate the entries behind it).
5. `tests/test_stacking.py` + the phase B section of
  `tests/test_throw.py` — the split / merge landing exits are pinned;
  phase C adds the `sum(quan)` conservation invariant (pack + floor).

## 4. Key discoveries
- **The previous session wrote all of phase B and then died before
  committing** — the work was on disk (untracked `core/throw.py`,
  modified step / console / rules / commands / tests / docs), green
  at 1570, and `PLAN-THROW.md`'s header already claimed "phase B
  landed" although no commit existed.  The recovery was: run the
  suite, run mypy / flake8, read every diff, commit.  Trust the tree,
  not the docs — here the docs were ahead of the git state.  (A
  `tests/_debug_throw.py.bak` from the dead session is still on disk,
  untracked; `rm` it — it trips neither pytest nor mypy.)
- **The plan's own to-hit arithmetic forgot two terms.**  The phase B
  spec's numbers would not hit on the demo dagger: C 2244's −2 for a
  weapon not meant to be thrown (a dagger is not in
  `weapon.throwing_weapon`'s set) and the `Skills()` default of
  `P_ISRESTRICTED`, whose `weapon_hit_bonus` is −4.  The tests set
  the hero's weapon skill to `P_BASIC` (the C fresh-hero state — C's
  u_init starts the role's weapon there) and spell both terms out in
  the docstring so the arithmetic is C's.
- **The miss lands ON the target's square, not "beyond it."**  The
  plan's phase B item 5 said the missile lands beyond the target;
  C's `bhit` and the walker both stop the missile ON the monster's
  square and the landing uses `gb.bhitpos`.  The test pins the
  target's square; the plan's wording is corrected in its test item.
- **The wake and the un-freeze are new `StatusEvent` effects, not
  direct counter writes.**  `"wake"` (tmiss's 1/3) and `"unstick"`
  (omon_adj's 1/10) are applied in `rules._apply_status_event`; the
  draw stays at C's call site (the SeqRng suites count it) and the
  counter clear goes through the choke point — the same shape the
  ring wave used for its discovery events.
- **`shotlimit` is a value, not a prefix, in the core.**  `dothrow`
  takes it as a parameter (decision 12 / §5.15 — the C global
  becomes a value); phase B's only use is the "You throw 1 X." line
  for a prefixed throw.  Phase C adds the console's count-prefix
  parse and the clamp.

## 5. Next steps
1. **PLAN-THROW phase C** (the volley, still in `core/throw.py`):
   `multishot_class_bonus` (dothrow.c 38-83), the skill / role / race
   / crossbow-strength rules, the `rnd(multishot)` draw, the
   `shotlimit` clamp + the console's `3t` prefix, the "You shoot 3
   arrows." line, and the volley loop — one `splitobj` per shot,
   `freeinv`, `throwit`, the projected-hp abort through
   `endmultishot`.  Exit per the plan: one command, N projectiles,
   one turn; a `sum(quan)` invariant over pack + floor.
2. **Then D–H** (`f` + quiver / up-down / breakage / monsters /
   spit + gold + tether).  G is the risky one: `mattacku`'s `range2`
   gate lands *before* the first ranged call site, and the pinned
   demo must draw exactly what it drew (a goblin with an empty pack
   must `thrwmu` → `None` with zero draws).
3. **Then Wave 6's rest** (PLAN-INVENT C→E → PLAN-PICKUP): `objnam`
   (C) is what the pickup / drop / throw / shop messages wait for,
   and it is what deletes the `mshot_xname` note; encumbrance (D) is
   what PLAN-HUNGER's ticker and PLAN-THROW §5.14 wait for.
4. **Then PLAN-BREATH** (`dobuzz`) — its `stop_occupation` and
   `conftest.equip` prerequisites are in, and `core/bhit.py` is the
   walker its beams will migrate onto (PLAN-THROW phase I).
5. Small items that can interleave: the 17 `read.c` `seffects()`
   STUBs, the full `mmove()` (monsters still cannot open doors),
   PLAN-MAKEMON phase F's monster groups, `m_dowear`, and the three
   pre-existing E704s in `core/weapon.py`.
6. Keep this file updated per the 5 sections; keep every PLAN status
   header and `done/README.md`'s tables in sync in the same commit.
