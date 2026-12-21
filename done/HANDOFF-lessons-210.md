# HANDOFF lessons -- Wave 210 (the status line: core/botl.py)

# Archived from HANDOFF.md §4 at Wave 211; the block is kept verbatim.

**Wave 210 (the status line: core/botl.py) lessons**

- **C's `initblstats[]` array order is NOT the `BL_*` enum order**: the
  optional "version" row sits at array slot 23 (between condition 22
  and weapon 24) while its enum id is `BL_VERS` = 26 (weapon 23, armor
  24, terrain 25 -> slots 24 / 25 / 26).  `bl_idx_to_fldname(idx)`
  indexes the ARRAY (`initblstats[idx].fldname`), so 23 answers
  "version" and 25 answers "armor".  C is the ground truth -- keep the
  quirk, do not "fix" it.
- **The double spaces of the status line are C's `%-2d` / `%-2ld`**: 
  `describe_level(w)` (dflgs 0) is `"Dlvl:1 "` (already trailing), dflgs 1
  appends ANOTHER space (do_statusline2's argument), the gold field
  `"$:0 "` is left-justified 2, and the format's own separators add the
  rest.  The demo line is exactly
  `"Dlvl:1  $:0  HP:25(25) Pw:0(0) AC:5  Xp:1 T:0 "`.
- **do_statusline1's pad counts the two spaces already appended**: C
  computes `j = strlen(newbot1)` AFTER the `"  "`, so the visible gap
  between the rank and `"St:"` is `2 + (max_rank_sz + 15 - j)`.  A pin
  written as `name + " " * pad + "St:"` is off by two.
- **`fuzzymatch` drops the ignored chars, not the length**: "hit-points"
  matches `hitpoints` (HP), NOT `hitpoints-max`; the max row needs
  "hit-points-max".
- **`repad_with_dashes` walks in TWOS**: an odd trailing space stays a
  space ("abc   " -> "abc  -").
- **C's integer division truncates toward zero** (Python's `//` floors):
  `percentage(-1, 1000)` is 0 -> bumped to 1 by the non-zero rule, while
  `percentage(-5, 100)` is -5.  botl._cdiv is the shared helper.
- **`DLevel` is FROZEN**: a test that moves the hero writes `w.uz =
  DLevel(dnum, dlevel)`, not `w.uz.dlevel = n`.
- **`w.hero.you.ulevel` trips the bare-hero-field scanner** (the
  receiver is the NAME `you`, not a `you(...)` call): write
  `you(w.hero).ulevel` in tests too.
- **The demo world has NO dungeon topology** (`world.dungeons == []`):
  `depth(world, world.uz)` raises and `deepest_lev_reached` answers 0.
  botl's `_depth` / `_deepest_reached` fall back to the linear
  `world.lev` (core.teleport._depth's convention); a test that wants the
  real answer calls `init_dungeons(w, Rng(b"seed"))` first (the
  planes' depth_start is shifted so earth reads -1, astral -5).
- **options are keyword arguments, not globals**: the port has no
  option system (the `options` token), so `do_statusline1(showscore
  =False)` / `do_statusline2(showexp=False, showtime=True)` keep the
  two lines pure.
