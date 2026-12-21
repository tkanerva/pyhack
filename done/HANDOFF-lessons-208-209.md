# HANDOFF lesson blocks, Waves 208-209 (archived by Wave 210)

**Wave 209 (the starting kit: core/u_init.py + attrib's init_attr) lessons**

- **Generate the big C tables with the sandbox, never by hand**: the
  C source IS readable from `mypy_check__run_python`
  (`read_text("NetHack/src/u_init.c")` -- workspace-root relative), so
  the 26 trobj tables / INV_SUBS / 13 def_skill tables were parsed with
  a brace-matching script and WRITTEN into the module at an
  `# @@TABLES@@` marker.  Hand-typing 700 lines of table data across 13
  roles is how a transcription bug gets in.
- **The CamelCase -> UPPER_SNAKE conversion doubles underscores**
  (`Skill_A` -> `SKILL__A`): grep the emitted names against the
  references afterwards (mypy's "did you mean" catches it at once).
- **C's `{0,...}` terminator row is dropped in Python** (sequences
  know their length) -- but `UNDEF_TYP` (also 0) is a REAL trotyp and
  must not be rewritten into `O.UNDEF_TYP.value` by the generator.
- **A frozen dataclass does NOT satisfy `weapon.ObjLike`** (it wants
  settable `otyp` / `oclass` / `spe` / `blessed`): C's local
  `struct obj odummy` of `knows_class` is a plain (mutable) dataclass
  `_ObjRef` with those four fields.
- **`trquan` draws even for a quan of 1** (`1 + rn2(1)`): a SeqRng pin
  that reaches `ini_inv_adjust_obj` must budget that draw BEFORE the
  `rn2(4)` of the magic marker's `spe` bump.
- **`RACES` order is human / elf / dwarf / gnome / orc** (role.c): an
  orc fixture is `hero_race = 4`, not 3 (the gnome is the no-op arm).
- **`mksobj(..., init=False)` is the fixture's object builder** (no
  draws for a plain weapon); the full `mksobj(..., init=True)` path
  (mkobj_erosions) draws `rn2(100)` -- use a seeded `core.rnd.Rng` for
  an end-to-end kit pin, SeqRng only for the small unit gates.
- **A `SKIP:` row's token must already exist or be added in the same
  commit**: `newgame` (u_init_misc) is the new token; `objname` /
  `opoisoned` / `spells` / `options` were standing ones.

**Wave 208 (the role system: core/role.py) lessons**

- **`PM_NAMES`'s capitalisation, again**: the quest leaders / nemeses
  are capitalised ("Arch Priest", "Lord Carnarvon", "King Arthur",
  "Master of Thieves", ...); a lowercase `_pm("arch priest")` dies at
  IMPORT time (core.types imports core.role), killing the whole suite
  at conftest.  Resolve the names from PM_NAMES case-insensitively in
  one script, not by hand.
- **C's `strstri` is case-BLIND** (hacklib.c 740): the
  `priest/priestess'` possessive fix in build_plselection_prompt must
  be a case-insensitive match (`buf.lower().endswith(...)`) -- the
  role names are capitalised ("Priest/Priestess"), so the port's
  case-sensitive test could never fire.
- **`validalign` / `validgend` intersect the ROLE and the RACE masks**:
  elf allows only CHAOTIC, dwarf only LAWFUL, gnome only NEUTRAL, orc
  only CHAOTIC (RACES[i].allow carries the alignment bits).  So
  "elf + lawful" is impossible for EVERY role -- a pin premise that
  looks obvious and is wrong (the `_prefix_match` / `pick_*` drafts
  hit it).  A PICK_RIGID test needs a genuinely unique (race, gender,
  align) -- filter the other candidates out with `filter_roles`.
- **`randrace` divides a `rn2(n * 100)` by 100** (C's guard against
  bad rngs): a SeqRng preset for a 4-race role is 0..399, so preset
  250 is the FOURTH candidate (index 3), not index 2.
- **`str2gend` / `str2align` loop only ROLE_GENDERS / ROLE_ALIGNS
  rows** (C's own loops): "neuter" and "unaligned" never parse (the
  "group" / A_NONE rows are unreachable from the parsers).
- **The demo hero's role_init is draw-free** because every facet of
  the fixed Wizard / human / male / neutral selection is valid (and
  the Wizard has gods, so the pantheon loop does not draw): a
  `SeqRng()` (empty) is the tripwire for role_init's explicit path.
  The random path takes exactly THREE draws: randrole_filtered,
  randrace, randalign (the gender follows flags.female).
- **A prompt-pin needs the caller's state**: build_plselection_prompt
  reads `role_state.initrole` / initrace / initalign / initgend for its
  mutual-exclusion fallback (role.c 1623-1635); with an all-ROLE_NONE
  state and a complete argument tuple the four post-attribute slots are
  re-added after the prompt.
