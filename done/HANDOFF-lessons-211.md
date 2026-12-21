# HANDOFF lessons: Wave 211 (the coordinate prompt -- core/getpos.py)

Archived from HANDOFF.md §4 by Wave 212 (the compaction rule).

**Wave 211 (the coordinate prompt: core/getpos.py) lessons**

- **The port's glyph space has no monster block, so `glyph_at` needed a
  sentinel**: `core.glyph.GLYPH_MONSTER = -1` + `glyph_is_monster`.
  The negative value keeps every range test safe (`glyph_is_cmap` is
  `0 <= g < MAXPCHARS`).  `display.glyph_at` answers the sentinel for a
  VISIBLE monster (`mon_visible` -> needs `can_see`, i.e. a
  `vision_recalc` + `_fill_sight` fixture) and the memory `Tile.glyph`
  otherwise.
- **C's `switch (gloc) { default: case GLOC_MONS: ... }` shares the
  monster arm**: a naive `if gloc == GLOC_MONS` ladder would drop the
  default.  And `GLOC_VALID` with NO getvalid callback FALLS THROUGH
  into GLOC_INTERESTING (keep both).
- **`GLOC_EXPLORE`'s `!glyph_is_nothing(glyph_to_cmap(glyph))` is dead**
  (a cmap index is never GLYPH_NOTHING) -- the port keeps the shape,
  with a comment (the Wave-202 dead-clause rule).
- **The port's object glyph block is per CLASS**: C's `GLOC_OBJS`
  boulder / rock exclusion becomes the ROCK class's own glyph
  (`objclass_to_glyph(ObjClass.ROCK)`), so the whole class drops out
  with them and the gem-class `ROCK` cannot be told from any gem.
  Documented in the module docstring, not "fixed".
- **The port's worm tails are a Wseg chain, not Monsters**:
  `world.monster_at` answers the worm on a tail square, so C's
  long-worm-tail glyph exclusion is `mon.wormno and mon.pos != pos`
  (`_worm_tail_at`).  A test builds the chain by hand:
  `wm.wormno = worm.get_wormno(w)`, `worm.initworm(w, wm, 0)`, then
  link `Wseg`s tail-first onto `slot.tail` (the test_worm `_chain`
  shape).
- **`is_cmap_corr` stops at `S_litcorr`** (C's range): the room
  engraving symbol `S_engrcorr` is NOT a corridor; `is_cmap_engraving`
  is the separate pair.
- **`Selection.floodfill` returns a NEW Selection** (C's
  `selection_floodfill` floods in place): `state.gloc_filter_map =
  state.gloc_filter_map.floodfill(world.map, x, y, False, check=...)`.
  Its `_isok` is x `1..wid-1` (column 0 unused) -- the same convention
  as C's `isok`, which is why `gather_locs` loops `x` from 1.
- **The area filter's `seenv` gate is what keeps never-seen squares
  out**: a fixture must run `vision_recalc` + `docrt` first (docrt sets
  `Tile.seenv` and the memory glyphs), and clearing one square's
  `seenv` afterwards is the pin for the gate.
- **`cmp_coord_distu`'s tie-break makes "equidistant" compare
  NONZERO** when the two y differ: two Chebyshev-distance-1 points
  `(7,5)` and `(7,4)` compare 1, not 0.  Write the pin with the
  tie-break in mind (the first draft claimed 0 and failed).
- **The State is a World field** (`World.getpos_state`, a `GetposState`
  in core/types.py, the `role_state` / `u_init` pattern) -- C's
  file-level statics (the two callbacks, the hilite state pair, the
  area filter scratch, `gg.getposx` / `getposy`); core/getpos.py is
  its only reader/writer.
- **`getpos_sethilite`'s reset rule**: changing the valid-target
  callback resets `hilite_state` to the default (which is
  `HiliteState.BACKGROUND` when `bgcolors`); passing the SAME callback
  leaves the state alone.  The toggle cycles modulo 2 (or 3 with
  bgcolors) and calls the hilite callback TRUE / FALSE around
  `GOODPOS_SYMBOL`.

