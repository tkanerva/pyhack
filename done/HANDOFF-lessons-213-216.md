# HANDOFF lesson blocks, Waves 213-216 (archived by Wave 217)

**Wave 216 (the coordinate question) lessons**

- **C's `truncate_to_map` EATS the perpendicular step at the edge**
  (getpos.c 742-744: `dx += sgn(dx) * (ROWNO-1 - (cy+dy))`): a diagonal
  step into the last row lands on the SAME column.  Do not assume the
  x step survives.
- **The terrain-symbol walk's pass 1 includes the cursor square**
  (hi_x = cx on the cy row), so asking for the glyph you are standing
  on stays put -- it does NOT print "Can't find dungeon feature".
- **`CMAP_CHARS[34]` (S_grave) is `|` and `CMAP_CHARS[18]` (S_tree) is
  `#`** -- a wall-symbol test must pick a character that only stands
  for skipped cmaps (`-`: the wall pair plus a vodoor; `|` matches the
  grave, `#` the tree/bars).
- **A finish step must carry the pass's lines** (`_getpos_finish(...)`
  takes `lines`): the "Done." arm prints and ends in the same pass.
- **The getpos keys are case-sensitive** (`m`/`M` ... `z`/`Z`) while
  the console's `_answer_key` lowercases every ordinary answer: the
  console now passes `prompt.kind` and keeps the case for COORD.
- **The coordinate ladder never returns None for ESC**: C's getpos
  reads ESC itself (result -1, cc (-10,-10)) -- `answer()` dispatches
  COORD BEFORE the `CANCEL_KEYS -> None` (Never_mind) check.
- **`Reply` gained a `coord` field** and `Answer` the `StillOpen` /
  `GetposResult` members; `coordinate(world, question, host)` is the
  `interview` of the loop (the console/web callers' shape).

**Wave 215 (the verification fix-forward) lessons**

- **The bare-hero-access scanner guards the NAME, not the receiver**:
  any `.ulevel` not sitting on a `you(...)` call is an offender, so a
  dataclass field that happens to share a `You` field's name trips it
  (`Innate.ulevel` -> `Innate.level`).  Name a new field something
  outside `YOU_FIELDS` rather than adding a scanner exception.
- **C's `thitmonst(mon, obj)` takes the TARGET as its first argument**
  and reads the HERO through `gy.youmonst`: the port's `thitmonst(world,
  mon, target, item, rng)` has them the other way round, so every C
  `mon->data` read there is `target.mdata` and every
  `gy.youmonst.data` read is `mon.mdata` (the orc-vs-elf +1 was written
  off the hero's row and never fired).
- **The volley line is C's `xname(obj)`** (dothrow.c 245-247): "You
  shoot 2 elven arrows.", "You throw 3 knives." -- a pin must assert
  the item's own name, not a bare "arrows".
- **`tests/test_des_monster.py`'s `_race_index` walks `RACES`** (the
  hero race index), not `ROLES` -- the Wave-214 re-roll pin called it
  with `PM_DWARF` and died in `StopIteration`.

**Wave 214 (the `roles` sweep, part 1) lessons**

- **The demo hero is a Wizard, and C's weakmultishot term is a ROLE
  read** (dothrow.c 170-172): landing `Role_if(PM_WIZARD)` in
  `_multishot` suppressed the skill ladder for EVERY existing volley
  pin.  The re-grounding is the `_skilled` helper in tests/test_throw.py
  setting `world.hero_role` to a role outside C's weakmultishot list
  (Valkyrie, also C's default 0 in `multishot_class_bonus`).  Before
  wiring any `Role_if(...)` on a shared demo path, ask what the demo
  hero (a Wizard) does.
- **`Role_if` / `Race_if` are `role_if(world, mnum)` / `race_if(world,
  mnum)`** (core.role); `your_race(ptr)` is now `your_race(world, ptr)`
  (the race record's `selfmask` against the row's `mflags2`; MH_* ARE
  the M2_* bits).  `ROLES[world.hero_role].mnum` is C's `Role_switch`.
- **The port's `oc_skill` is `OBJECTS[otyp].subtyp`** (negative for
  ammo: `-P_BOW` etc.); `weapon.weapon_type()` returns the positive
  skill.  C's `skill != P_KNIFE` / `skill != -P_DART` reads the RAW
  subtyp.
- **`is_ammo` is the `-P_CROSSBOW .. -P_BOW` subtyp band** (weapon.c):
  darts / shurikens are NOT ammo (they pass the non-ammo weapon gate),
  sling stones / gems are (`-P_SLING`, GEM_CLASS).
- **a thitmonst to-hit pin measures the SCORE, not a lucky die**:
  `_hit_boundary` in tests/test_throw.py sweeps die 1..20 and returns
  the largest die that lands the blow (C's `tmp >= dieroll`), so a
  +1 / +2 modifier is pinned without re-deriving the whole arithmetic.
  `_DieRng` answers the to-hit die first and then the LOW end of every
  later range.
- **SeqRng answers presets VERBATIM** (`rnd(1)` can answer 2): the
  gnome-threshold pin needs the extra-draw arm to consume a preset
  (`SeqRng(1, 2)`) or the count would not discriminate.


**Wave 213 (the innate abilities) lessons**

- **The port's property model has ONE intrinsic set** (`You.intrinsics`,
  a set of `Prop`, no FROM_* source bits): C's "does any INTRINSIC bit
  survive?" test (`adjabil` 1056) has to be re-read as "does another
  table row still grant the prop at the new level?" -- a plain
  `discard` would strip an elf monk's SLEEP_RES when level 4 is lost
  although the monk's level-1 row still grants it.
- **`world.hero_role` / `world.hero_race` are INDICES** into
  `core.role.ROLES` / `RACES`; C's `Role_switch` / `Race_switch` are the
  `mnum` (`ROLES[i].mnum`) -- the innate tables key on the mnum.
- **The innate tables live in `attrib.c` in NetHack 5.0** (not
  `role.c`): grep the C source before assuming a table's home.
- **`you(hero).skills` is None in the demo** (`u_init_skills_discoveries`
  is the `newgame` row): `adjabil`'s weapon-skill half must be guarded
  and is pinned through a hand-set `Skills()`.
- **The demo hero is Wizard / human**, whose innate tables have no
  level-1 row: wiring `adjabil` at pluslvl / losexp shifts no existing
  demo draw or message stream (the first Wizard ability is level 15).
