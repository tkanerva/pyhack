# Session log: `tests/test_display.py` (verified)

Verified against `src/display.c`
(`newsym` 916-1099, `map_background` 278-287, `map_object` 332-366,
`map_trap` 295-305, the `_map_location` macro 448-472,
`back_to_glyph` 2327-2468, `wall_angle` 3553-3828,
`set_seenv`/`seenv_matrix` 3399-3418, `docrt`/`docrt_flags`
1742-1814), `include/defsym.h` (the `ch` column 90-182 and
`OBJCLASS` 466-484), `include/display.h` (the glyph offsets 506-551,
`glyph_is_*` 723-980, `_mon_visible` 92 / `_canseemon` 117),
`include/rm.h` (SV0..SVALL 392-400), `include/sym.h` (SYM_NOTHING /
SYM_UNEXPLORED 112-113), `src/symbols.c` (`get_othersym` 150-155),
`src/drawing.c` (`def_oc_syms`, note the `{ '\0', "", "" }`
RANDOM_CLASS placeholder), `src/mklev.c` (`clear_level_structures`
849-868, the `zerorm = { GLYPH_UNEXPLORED, 0, ... }` initializer)
and `src/vision.c` (`vision_recalc` 511-830, the Blind branch
548-583, `view_from` 2002-2091).  Every assertion holds; seven
docstrings were corrected/extended (the defsym `ch` table, the
glyph-space blank markers, the trap `tseen` gate, `mon_visible` vs
`canseemon`, the unlit-corridor square, back_to_glyph's STAIRS
case, and the other-level `m_at` note).
