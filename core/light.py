"""Light sources: the port of src/light.c.

PLAN-LIGHT phase 0 (the ledger truth, comments only): this module is
the home for src/light.c (29 functions, 985 lines, per
nethack_index/symbols/light.json).  The symbol index entry for the
file currently points at core/vision.py with state `none` -- the
file has no home yet.  The functions themselves land in phases
A through H (see PLAN-LIGHT.md): the list (A), do_light_sources and
the vision switch-over (B), the object side (C), the transient
light (D), the burning lifecycle wiring (E), the artifact light
(F), the wizard / sanity half (H); the save half (G) needs no code
at all (below).  Until then every unported function carries a
verified SKIP row below, so the to-do list is greppable instead of
remembered.  This file is a docstring only: no imports, no code.

Today the port has no light sources at all.  core/vision.py defines
TEMP_LIT = 0x4 (vision.py 77) and never uses it; its
vision_recalc() STUB treats every COULD_SEE cell as lit, so
IN_SIGHT is COULD_SEE for a sighted hero (a blind hero gets no
IN_SIGHT at all, as in C).  The room-lighting half is landed --
Tile.lit (types.py 943) and Tile.waslit (types.py 962) -- but the
dynamic half is missing: Item.lamplit (types.py 1434) and
Item.timed (types.py 1479) exist, yet nothing maintains a list of
light sources (C's light_base).  The standing `light` token already
carries 4 rows (apply.py x3, objnam.py x1).

The save / restore pair (save_light_sources 420-471,
restore_light_sources 478-493) gets NO SKIP row and is never
ported one by one: the pickle IS the serialiser (core/save.py:
SaveGame / save_game / restore_game, PLAN-SAVE-RESTORE landed), so
the pair closes by deletion, as the save_* / rest_* family does
everywhere.  A row's reason must be true today, and there is
nothing left for a row to wait for.

SKIP rows (span verified against nethack_index/symbols/light.json):

SKIP: light.c 61-65 — needs light — the light-source factory entry (phase A)
SKIP: light.c 68-94 — needs light — the light-source constructor and duplicate rule (phase A)
SKIP: light.c 98-138 — needs light — light-source deletion by type and id (phase A)
SKIP: light.c 141-165 — needs light — the light-source node deletion (phase A)
SKIP: light.c 168-250 — needs light — the TEMP_LIT sweep and the vision switch-over (phase B)
SKIP: light.c 256-324 — needs light — showing a transient flash (phase D)
SKIP: light.c 329-357 — needs light — transient-light cleanup (phase D)
SKIP: light.c 360-370 — needs light — discarding pending flashes (phase D)
SKIP: light.c 375-395 — needs light — finding a monster by id for transient light (phase D)
SKIP: light.c 397-417 — needs light — locating a monster for transient light (phase D)
SKIP: light.c 500-511 — needs light — light-source statistics (phase H)
SKIP: light.c 516-563 — needs light — relinking light sources after a level change (phase H; a no-op in Python)
SKIP: light.c 570-603 — needs light — the save-side light-source writer (phase H)
SKIP: light.c 605-630 — needs light — the light-source sanity check (phase H)
SKIP: light.c 633-702 — needs light — writing one light source (phase H)
SKIP: light.c 705-715 — needs light — moving a light source with its object (phase C)
SKIP: light.c 718-722 — needs light — the any-light-source query (phase A)
SKIP: light.c 728-759 — needs light — snuffing a light source at a square (phase C)
SKIP: light.c 762-767 — needs light — the sheds-light predicate (phase C)
SKIP: light.c 770-775 — needs light — the burning predicate (phase C)
SKIP: light.c 778-803 — needs light — splitting a light source with its object (phase C)
SKIP: light.c 807-822 — needs light — merging light sources on object merge (phase C)
SKIP: light.c 825-838 — needs light — adjusting a light source's radius (phase C)
SKIP: light.c 842-877 — needs light — the candle radius ladder, 7-candle cap (phase C)
SKIP: light.c 880-911 — needs light — the artifact light radius from the artifact table (phase F; waits on PLAN-ARTIFACTS)
SKIP: light.c 915-931 — needs light — the artifact light description (phase F; waits on PLAN-ARTIFACTS)
SKIP: light.c 934-975 — needs light — the wizard light-source command (phase H)
"""
