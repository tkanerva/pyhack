# Archived HANDOFF block -- Wave 258 (the mimic disguise family)

(Wave 259's compaction: the wave is DONE -- read CHANGES.md for the
per-wave detail.)

**Wave 258 (the mimic disguise family -- set_mimic_sym, quickmimic,
finish_meating, seemimic, the deadmimic tail, the search gate) LANDED
AND VERIFIED.**  The previous session left this wave UNCOMMITTED with a
list of known defects; this session finished it defect-by-defect:

- **makemon.py `set_mimic_sym`** (C 2392-2550) -- the OBJ_AT /
  door-wall / maze / boulder / ZOO+VAULT / DELPHI / TEMPLE / SHOP arms,
  the syms[] roll, the mcorpsenm shape tail, the altar alignment, the
  block_point tail; `_class_fixups`' S_MIMIC arm wired (C 1303-1306).
  TWO defects fixed: the SHOP arm's `depth(&u.uz)` crashed every
  pre-topology world (now `_shop_depth` -- the linear `world.lev`
  fallback); `_assign_sym`'s mkobj dummy was a GHOST (now `delobj`'d --
  C's obfree; the port's mkobj registers in World.items).
- **dogmove.py the mimic family** (C 1431-1543) -- `_qm_table` (S_sink
  is a **glyph.Cmap** symbol, NOT monst_defs), `finish_meating`,
  `mnum_leashable`, `quickmimic` (RETURNS `List[Event]` -- the previous
  session's `world.messages.append` had no such field), the steed head.
- **monmove.py** -- the deadmimic predicate + the quickmimic tail,
  `seemimic`, the m_search_items `mappearance` disjunct, the catchup's
  finish_meating call; the stale SKIP rows closed.
- **step.py** -- the meal tick calls finish_meating at 0.
- **types.py / monst_defs.py / glyph.py / mondata.py / mkobj.py /
  mondata_data.py** -- the disguise state fields, the MapAppearance
  enum, `is_lightblocker_mappear`, `can_be_hatched`, `mkobj(init=)`.
  The `PM_SCORPIUS` anchor is **"Scorpius"** (the previous session's
  lowercase crashed EVERY import at module load).

**Re-grounded pins (the C-faithful draw shift):** `set_mimic_sym` now
runs for EVERY S_MIMIC a level makes, so the seeded level-gen streams
shifted -- test_quest_rog (the dagger quantity), test_gehennom_juiblex
(the mimic count 5->3 + the shuffle species), test_medusa_statues
(medusa2) re-grounded to the MEASURED values (documented at each site).
`test_monster_shape.py` gained the three new Monster fields.
Ledger **1680 rows / 415 tokens** (TEN `mimic` + ONE `leash` row
closed; neither token retires).  24 new pins
(`tests/test_mimic258_pins.py`); NINE mutation gates -- EIGHT caught,
ONE masked (the seemimic unblock: `does_block` does not read m_ap_type
yet).  Suite **5079 passed, 64 skipped**; mypy / flake8 / black clean.

**Wave 258 lessons:**

- **`S_sink` lives in `glyph.Cmap`, NOT `monst_defs`** (and `S_DOG` is
  a monster class in `monst.py`).  The qm[] table's furniture row mixes
  the two namespaces -- read the symbol's home before importing it.
- **A `_pm("...")` anchor's name is the PM_NAMES spelling, EXACTLY**:
  `PM_SCORPIUS = _pm("Scorpius")` (capital S).  A lowercase anchor
  raises `ValueError` at MODULE LOAD (`PM_NAMES.index`), crashing every
  import in the tree -- the whole suite died on collection.
- **A producer that speaks inlined RETURNS its events**: `quickmimic`
  returns `List[Event]` and the caller appends -- there is NO
  `World.messages` field.  `dismount_steed` also returns events.
- **A C-faithful draw at a GENESIS call site shifts every seeded
  level-gen stream** -- run the WHOLE suite and re-ground the measured
  pins (never "fix" the draw).
- **A `mkobj(..., init=False)` shape roll MUST free its dummy** (C's
  obfree): the port's mkobj registers the object in `World.items`.
- **`depth(&u.uz)` crashes a pre-topology world**: read depth through a
  fallback (`_shop_depth` / `rules.level_difficulty`'s linear
  `world.lev` shape).
- **A masked gate is a fact**: the seemimic unblock arm's light effect
  is NOT observable (the port's `does_block` STUB does not read
  `m_ap_type`), so a neutered-unblock mutation SURVIVES -- recorded at
  the pin's docstring, not "fixed" with a fake fixture.
- **`mypy_check__run_python`'s sandbox CANNOT import the project** --
  the draw-log / build experiments run as TEMPORARY
  `assert False, "ACTUAL=%r"` debug edits inside the real test file,
  then are reverted and re-grounded.
