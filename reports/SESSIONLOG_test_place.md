# Session log: `tests/test_place.py` (verified)

Verified against `src/teleport.c` (`goodpos` 85-185, `enexto` 195-203,
`enexto_gpflags` 205-214, `enexto_core` 218-276 with `#define
NEW_ENEXTO` at line 7, the dead `#else` ring scan 280-376,
`collect_coords` 578-713), `src/monmove.c` (`onscary` 241-303,
`closed_door` 2183-2187, `accessible` 2189-2196), `src/mon.c`
(`m_in_air` 2135-2141), `src/cmd.c` (`isok` 4334-4338),
`include/hack.h` 1162-1192 (the MM_\*/GP_\* bit space),
`include/rm.h` 119-130 (`ACCESSIBLE`, `IS_OBSTRUCTED`, `IS_POOL`,
`IS_LAVA`, `ZAP_POS`, `SPACE_POS`), `include/mondata.h` 19-30
(`is_flyer` / `is_floater` / `is_swimmer` / `amorphous`) and 190-191
(`likes_lava`), `include/monsters.h` 591-599 (blue jelly),
333-340 (floating eye), 727-733 (goblin), 1269-1275 (bat),
`src/makemon.c` 1085 + 1162-1163 (makemon's own gpflags).

## Verdict

Every *assertion* in the file was already C-true; nothing had to be
reversed.  What was wrong or missing was the **documentation** (the
file cited `src/teleport.c` and nothing else) plus two weak
assertions, one missing case that an existing docstring already claimed
(the D_NODOOR doorway), and one test name that stated a "never" C does
not state.  Twelve tests, all kept; three assertions strengthened, four
added, two renamed.

## The tests

1. `test_a_floor_square_is_good` -- correct.  `mdat=None` is C's
   `mtmp == NULL`, the "is (x,y) good for an *object*?" form (79-80), so
   the whole `if (mtmp)` block 117-171 is skipped and an empty ROOM
   square runs off the end of the gate list (184).  Docstring added.
2. `test_a_wall_is_never_good` -> **renamed**
   `test_stone_is_not_a_good_position`.  "Never" is false: teleport.c
   163-164 returns TRUE for `passes_walls(mdat) && may_passwall(x, y)`
   *before* the accessible() test (that is how an earth elemental is
   placed inside rock).  The two assertions (STONE, and `isok` failing
   on x = -1) are the object case and are right.
3. `test_the_hero_square_is_not_good_unless_allowed` -- correct
   (107-112).  Docstring now records the two exemptions the port has no
   mechanic for (`u.ustuck` swallowed, `u.usteed`).
4. `test_an_occupied_square_is_not_good` -- correct (114-115).  The
   comment "an object may share a monster's square" is right and now
   cites the line.
5. `test_a_monster_on_another_level_does_not_block` -- correct.  C's
   `MON_AT` is `m_at()` over the *current* level's fmon chain, so a
   monster parked elsewhere cannot block; the port spells that as an
   explicit level argument (`World.monster_at_lev`).
6. `test_water_refuses_a_land_monster` -- correct.  134-147 *returns*
   `is_swimmer(mdat) || (!Is_waterlevel && !is_waterwall &&
   m_in_air(mtmp))`; `m_in_air` (mon.c 2135-2141) is flyer || floater ||
   clinger-under-a-ceiling, so the bat (M1_FLY, monsters.h 1274) passes
   and the goblin does not.
7. `test_water_is_ignorable` -- correct.  172-176 refuses a
   `!accessible` square *unless* `is_pool && ignorewater`.
8. `test_a_closed_door_blocks_a_land_monster` -- correct, and
   **extended**: the docstring already claimed an "open door and a
   doorway (D_NODOOR, doormask 0) are good" but only the open door was
   asserted.  Now both D_CLOSED and D_LOCKED (the exact
   `D_LOCKED|D_CLOSED` mask of `closed_door`, monmove.c 2183-2187) are
   refused, and both D_ISOPEN and `DoorMask(0)` are accepted.
9. `test_an_amorphous_monster_squeezes_under_a_closed_door` -- correct
   (165-166, before the accessible() test).  Citations added: the blue
   jelly is `M1_AMORPHOUS` at monsters.h 597.
10. `test_enexto_finds_an_adjacent_square` -- **strengthened**.  It
    asserted `|dx| <= 1 and |dy| <= 1`, which also accepts the origin
    square the search can never return.  Now `max(|dx|, |dy|) == 1`:
    the live `enexto_core` collects rings 1..3 with `collect_coords`
    (245-246) and takes the *first* good one, each ring is shuffled as
    it is closed (697-709), and the centre only enters the list under
    `CC_INCL_CENTER` (597), which the caller never asks for.
11. `test_enexto_never_answers_the_occupied_origin_square` -- correct
    and **strengthened** the same way (`max(|dx|,|dy|) == 1`).
    `enexto_gpflags` = `enexto_core(GP_CHECKSCARY|entflags) ||
    enexto_core(entflags)` (205-214), two passes.
12. `test_enexto_gives_up_on_a_level_with_no_good_square` -- correct.
    C sets `*cc` back to `<xx,yy>` (266-268) and returns FALSE
    (271-275); the port's None is the same answer.  Points 10-12 all
    run on the **NEW_ENEXTO** branch (`#define` at line 7), so the
    3.6-style scan at 280-376 must not be used as the reference.
13. `test_the_flag_values_are_the_c_ones` -- correct; **extended** with
    `GP_ALLOW_XY` 0x00200000, `MM_IGNORELAVA` 0x00080000 and
    `NO_MM_FLAGS == 0` (hack.h 1162-1192).  Note hack.h 1185: "if more
    MM_ flag masks are added, skip or renumber the GP_ one(s)" -- the
    GP_ bits sit directly above `MM_MINVIS` 0x100000 in the same space.
14. `test_onscary_is_a_stub_that_never_scares` -> **renamed**
    `test_onscary_is_false_on_an_ordinary_floor_square`.  The old name
    said the function "never scares", which C contradicts (an altar
    square scares a vampire, 274-276; a scroll of scare monster on the
    floor scares anything fear-capable, 280-281).  For *this* square
    (goblin, plain floor, nothing on it) FALSE is the C answer as well:
    every early-out misses and `sengr_at("Elbereth", ...)` finds
    nothing (295-302).
15. `test_enexto_is_deterministic_for_a_seed` -- correct; docstring now
    says *why* (the ring shuffle draws from the caller's rng).
16. `test_floating_eye_avoids_lava` -- correct.  teleport.c 150-154 is
    a special case *before* the general `m_in_air || likes_lava` answer
    (161), and C's own comment explains it (the heat dries the eye out).
    `LAVAPOOL` is `IS_LAVA` but not `IS_POOL` (rm.h 129-130), hence the
    separate branch.

## Decisions

* **Column 0 is a legal square in pyhack, not in C.**  `isok()`
  (cmd.c 4334-4338) is `x >= 1 && x <= COLNO-1 && y >= 0 && y <=
  ROWNO-1` -- C reserves column 0 for the border, which is also why
  `collect_coords` starts at `max(lox, 1)` (teleport.c 679).  A pyhack
  Map is a plain grid and the generators paint their own STONE ring, so
  (0, y) is an ordinary square.  No assertion depends on the
  difference (the out-of-range probe is x = -1); the module docstring
  records it so nobody "fixes" `enexto` to refuse x == 0.
* **`mdat=None` has two different C meanings and they coincide here.**
  `goodpos` reads NULL as "an object"; `enexto_core` *replaces* a NULL
  mdat with `&mons[u.umonster]` (234-238), i.e. a misshapen hero.  On
  the all-floor maps the two agree, so the tests pass no type in the
  `goodpos` cases and may pass none in `enexto`; the docstrings say
  which rule each call is under.
* **`core.place` is the goodpos/enexto family of teleport.c**, as
  ARCHITECTURE.md line 41 says -- unlike the `core.pickup` case, the
  provenance line was right.

## Open follow-ups (not asserted here)

* **A trapped-but-open door.**  C's `closed_door` tests only
  `D_LOCKED | D_CLOSED`, so `D_ISOPEN | D_TRAPPED` is an accessible
  square for a land monster; `core.types.Tile.is_door_open()` rejects
  `TRAPPED` as well.  If `core.place.goodpos` uses `is_door_open()` it
  diverges on that one combination -- a candidate assertion for a later
  round (it is deliberately *not* added here, since the port side could
  not be inspected).
* **Lava for a non-eye monster.**  C answers `m_in_air(mtmp) ||
  likes_lava(mdat)` (161), so a bat may be placed on lava while a
  goblin may not.  Only the floating-eye special case is pinned; the
  general branch would be the natural next assertion (same `m_in_air`
  path the water test already exercises).
* **`is_exclusion_zone(LR_MONGEN, x, y)`** (181-182) and
  **`sobj_at(BOULDER, x, y)`** (177-179) are goodpos() gates with no
  test at all; both need level features the demo map does not have
  (a monster-gen exclusion zone; a real boulder object on the floor).
* **`GP_ALLOW_XY`** (229, 266-269) is asserted only as a bit value: the
  "try `<xx,yy>` itself as a last resort" behaviour is untested.  A
  one-square-floor map is the fixture it needs.
* the old `#else` `enexto_core` (280-376) is dead code in this tree --
  do not use it to justify a MAX_GOOD-style ring scan.
