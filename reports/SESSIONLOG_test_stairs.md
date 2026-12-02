# Session log: `tests/test_stairs.py` (verified, whole file)

Ground truth read: `src/do.c` 1109-1127 (`u_stuck_cannot_go`), 1129-1294
(`dodown`), 1296-1344 (`doup`), 1416-1455 (`u_collide_m`), 1486-1491
(`goto_level` signature), 1570-1730 (goto_level: quest gate,
`buried_ball_to_punishment`, `savelev`, `reset_utrap`, `keepdogs`, the
`mklev()`/`getlev()` branch, `stairway_free_all`), 1753-1818 (the
arrival placement + the descend/climb lines), 1834-1835 (`u_collide_m`
call); `src/stairs.c` (whole file: `stairway_add`, `stairway_free_all`,
`stairway_at`, `stairway_find*`, `u_on_sstairs`/`u_on_upstairs`/
`u_on_dnstairs`, `On_stairs*`, `stairs_description`); `src/mklev.c`
2160-2201 (`mkstairs`), 2251-2286 (`generate_stairs`), 968-1000
(`fill_ordinary_room`'s monster/trap/gold/object rolls), 2036-2115
(`mktrap`, location via `somexyspace`); `src/mkroom.c` 752-766
(`somexyspace`); `src/dungeon.c` 1506-1554 (`next_level`/`prev_level`);
`src/hack.c` 1693-1705 (`u_rooted`), 1585 (`climb_pit` from `domove`);
`src/pline.c` 403-411 (`You_cant`); `src/end.c` 1410-1430 (the endings);
`src/allmain.c` 505-538 (`moveloop_core`'s `gm.multi` gate), 815-832
(`newgame` -> `mklev` + `u_on_upstairs`); `src/mon.c` 3960-3991
(`mnexto`); `src/timeout.c` 951-973 (`fall_asleep`); `src/rnd.c` 288-295
(`reseed_random`); `src/sp_lev.c` 4195-4221 (`l_*_stairway`: a special
level's `ladder()` bypasses `mkstairs`); `include/you.h` 558 (`next2u`),
`include/stairs.h` 8-15 (`struct stairway`); `src/trap.c` 1923,
1953-1956 (pit utrap + damage).

`tests/test_stairs.py` is export-only in this snapshot (`core/` holds
nothing but `types.py`), so every claim about *port* behaviour is left
alone unless the C rule behind it was wrong.  The file needed no
assertion changes at all -- what it needed was a C/port split, because
four of its "facts" were port renderings wearing C clothes.

## What was actually wrong

1. **"You are now on level 2 of 3."** was presented (via the neighbouring
   comments) as part of the level-change contract.  C prints no such line
   anywhere: a level change says "You descend the stairs." /
   "You climb up the stairs." (do.c 1766-1771, 1804-1807,
   `flags.verbose`-gated) and the depth lives in the status line
   (botl.c) and the ^O overview.  Labelled a port model in the module
   docstring and in `test_descend_and_climb_back`.
2. **The "victory" at the bottom level.**  C's endings are ASCENDED /
   ESCAPED / DIED / ... (end.c 49-60); there is no "reached the bottom of
   the dungeon" ending or message.  `test_bottom_level_has_up_stairs_only
   _and_victory` now says so, and keeps the assertion (the port is what
   runs).
3. **`test_stuck_hero_cannot_use_the_stairs` was a C falsehood.**  C has
   no trap gate on the stairs at all: `dodown` never reads `u.utrap`,
   `doup` only escapes a pit (`climb_pit`, do.c 1308-1311), and
   `goto_level` calls `reset_utrap(FALSE)` (do.c 1625) *because* a
   trapped hero may leave the level.  C's "stuck" is `u.ustuck` (a
   monster holding you, no timer), whose refusal is
   `u_stuck_cannot_go()` -- "You are being held, and cannot go down." /
   "... swallowed ..." / "... engulfed ..." (do.c 1109-1127) on
   ECMD_TIME.  pyhack's `Monster.stuck` is the `u.utrap` counter
   (`core/types.py:1080`, "turns of stuck remaining (web / pit)"), and
   "You are stuck and can't use the stairs." is the port's own wording.
   Renamed to **`test_port_stuck_timer_blocks_the_stairs`** (the
   `test_port_*` convention already used in `test_spells.py`).
4. **"You can't go down here." on the bottom level is unreachable in C**:
   `mkstairs` refuses to build a down stair at the end of a dungeon
   (mklev.c 2192-2193) and `dodown` has no bottom-level test, so its
   refusals are about the hero, not the depth.  Documented in
   `test_down_on_the_bottom_level_refused`; the assertion stays (it pins
   the port's guard, wording taken from the C "no stair underfoot" arm).
5. **"no floor items on new levels"** was asserted as if it were a rule.
   C's `fill_ordinary_room` (mklev.c 968-1000) gives every ordinary room
   a 1-in-3 monster, a `!rn2(8 - lev/6)` trap loop, 1-in-3 gold and a
   1-in-3 random object; the 10 traps / 9 monsters / `items == []` are
   the port generator's constants, now labelled as such.

## Claims that were checked and are right (kept, with citations added)

* level 1 has a down stair only, the bottom has an up stair only
  (`generate_stairs`, mklev.c 2263-2285: down unless `Is_botlevel()`,
  up unless `u.uz.dlevel == 1`).
* "You descend the stairs." / "You climb up the stairs." / "You can't go
  down here." / "You can't go up here." are exact C texts
  (`You_cant` is literally `"You can't "`, pline.c 403-411).
* the hero arrives *on* the destination's stairs: `goto_level` prefers
  the stairway that leads back to `u.uz0` (`stairway_find_from`,
  do.c 1755-1776) and only falls back on `u_on_upstairs()` /
  `u_on_dnstairs()` -- so the docstring's "C: u_on_upstairs" is the
  fallback, not the usual path.
* the arrival collision is `u_collide_m` and **`!rn2(2)` moves the
  HERO**: `if (!rn2(2) && enexto(...) && next2u(...)) u_on_newpos(cc.x,
  cc.y); else mnexto(mtmp, RLOC_NOMSG);` (do.c 1436-1440).  `SeqRng(2)`
  -> `rn2(2) == 0` -> hero arm; `SeqRng(1)` -> monster arm.  `next2u` is
  `distu <= 2` (you.h 558) and `mnexto` may put the monster behind a
  wall, so "the adjacent tile" is the port's normal case.
* stair squares are free of generated monsters/objects/traps
  (`somexyspace` accepts ROOM/CORR/ICE only, mkroom.c 752-766; `mktrap`
  uses it too, mklev.c 2097) -- but a monster can walk onto one later,
  which is why `u_collide_m` exists.
* a sleeping hero never acts: `fall_asleep` = `nomul(<negative>)`
  (timeout.c 951-973) and `moveloop_core` only reads a command when
  `gm.multi >= 0` (allmain.c 516-538).
* cross-level isolation and per-level traps/items match C's one-level-
  in-memory model (`savelev` + `fmon`), with one documented gap: C's
  `keepdogs(FALSE)` (do.c 1630-1631) lets pets adjacent to the hero
  follow, and the port keeps every monster on its own level -- which is
  what makes "all 9 stayed behind" a port statement rather than a C one.

## Two C details worth carrying forward

* **C's level generation is lazy but happens INSIDE the transition**:
  `goto_level` calls `stairway_free_all()` (1694) and then either
  `mklev()` (1706, first visit) or `getlev()` (1718, revisit, plus
  `reseed_random`, rnd.c 288-295).  So a first descent really does draw
  map-making numbers mid-command (the port's model), while a revisit
  draws none.  An earlier draft of this session's docstring said C
  "reads the level from its file instead of generating it" -- wrong.
* **`doup` has two gates `dodown` does not**: `near_capacity() >
  SLT_ENCUMBER` -> "Your load is too heavy to climb the stairs/ladder."
  (ECMD_TIME) and, on `ledger_no(&u.uz) == 1`, "Beware, there will be no
  return!  Still climb?" (1330-1335).  `dodown`'s own extra arms:
  controlled levitation ended first, ceiling hider, pit/hole plunge,
  `flags.autodig` pick, the Valley gate, `next_to_u()`.

## Note for a later re-check of `test_traps.py`

C's pit gives `set_utrap(rn1(6, 2), TT_PIT)` = **2..7** turns
(trap.c 1923) and `losehp(Maybe_Half_Phys(rnd(adj_pit ? 3 : 6)))`
(1953-1956).  `test_traps.py` asserts `w.hero.stuck == 10`, which is the
port's constant -- fine as a port pin, but it is not a C duration.

## Verification done

`flake8` (via the workspace tool, E501 ignored) is clean on the file.
`pytest` cannot run: `core/` is not present in this snapshot.
