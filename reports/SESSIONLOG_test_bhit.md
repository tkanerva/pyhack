# Session log: `tests/test_bhit.py` (verified)

Verified against `src/zap.c` `bhit()` (3840-4153),
`src/mthrowu.c` `blocking_terrain()` (1281-1288), `src/monmove.c`
`closed_door()` (2182-2187), `include/rm.h` (`ZAP_POS` 127,
`IS_WATERWALL` 141, `m_at` 510-516), `include/rm.h` `levl_typ_types`
(55-92, pyhack's TerrainType values match 1:1) and `src/dothrow.c`.
Every position/`Flight` assertion was re-derived step by step from the C
loop; all of them hold.  Four docstrings were corrected/extended (see
`KEY_DISCOVERIES.md` for the facts, they are reusable):
- `test_the_hero_is_never_the_target`: the old text said "m_at walks
  fmon" -- in this fork `m_at(x,y)` is a `svl.level.monsters[x][y]` grid
  lookup; and since the walker takes the start square as an argument the
  hero-exclusion is now pinned directly (`bhit(w, (5,4), EAST, 1)` steps
  ONTO the hero's square at (6,4) and must fly on: `Flight(pos=(6,4))`).
- `test_a_pool_does_not_stop_a_thrown_object`, and
  `test_a_wall_of_water_is_the_landing_square`: precise C citations (a
  pool is `ZAP_POS`; only a KICKED object falls into one; the splash /
  `ship_object` landing lives in throwit).
- `test_a_tethered_weapon_walks_the_same_squares`: C rewrites
  THROWN_TETHERED_WEAPON into THROWN_WEAPON (zap.c 3877-3879), so the
  tethered weapon differs only in display/animation and in the skipped
  `tmp_at(DISP_END)` cleanup (4037-4038, 4139-4141).
- `test_a_dead_monster_does_not_stop_the_flight`: docstring added
  (mondead -> m_detach -> mon_leaving_level takes it off the grid).
