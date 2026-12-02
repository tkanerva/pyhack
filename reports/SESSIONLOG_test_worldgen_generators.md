# SESSIONLOG test_worldgen_generators.py

Ground truth: `../NetHack` only.  `core/` in this review snapshot holds
`types.py` alone, so no port implementation could be inspected; every
change below is a docstring/comment change, and each *assertion* was
kept unless C contradicted the claim attached to it.

The file has two halves that needed different treatment:

* the **generator seam** (`new_world(generator=...)`, `generate_level`)
  is port machinery.  Its C content is only the background rules the
  generated levels exercise (filler dice, depth gates);
* the **door half** (`core.doors`) is a port of `doopen` / `doclose`,
  so every message and every state transition has a C line behind it.

## Ground truth read (this tree)

| what | where |
| --- | --- |
| `doopen` (wrapper) | `src/lock.c` 771-776 |
| `doopen_indir` | `src/lock.c` 780-923 -- hands 788, pit 794-818, Confusion/Stunned 825-826, the learned-something turn 831-839, non-door replies 841-852, `!(doormask & D_CLOSED)` + switch 855-875, `verysmall` 898-901, `rnl(20)` roll 904, "door opens."/trap 906-914, "door resists!" 916-919, `ECMD_TIME` 922 |
| `obstructed` | `src/lock.c` 925-953 |
| `doclose` | `src/lock.c` 957-1051 -- self 979-982, non-door 1007-1018, NODOOR/obstructed/BROKEN/CLOSED-LOCKED 1020-1031, `verysmall` 1034-1037, `rn2(25)` roll 1038-1047 |
| `b_trapped` | `src/trap.c` 6695-6710 |
| `closed_door` / `accessible` | `src/monmove.c` 2182-2187 / 2189-2196 |
| `does_block` door arm | `src/vision.c` 165-169 |
| walk into a door | `src/hack.c` 1074-1111 |
| `Some_Monnam` / `some_mon_nam` | `src/do_name.c` 1109-1116 / 1073-1080 |
| door bit values | `include/rm.h` 233-240 (`D_NODOOR` 0, `D_BROKEN` 1, `D_ISOPEN` 2, `D_CLOSED` 4, `D_LOCKED` 8, `D_TRAPPED` 16) |
| `ACCESSIBLE` | `include/rm.h` 125 (`(typ) >= DOOR`) |
| `maybe_sdoor` | `src/mklev.c` 1796-1800 |
| the one random special room | `src/mklev.c` 1309-1331, 1347-1378 |
| `fill_ordinary_room` | `src/mklev.c` 938-1171 |
| `rndmonst` | `src/makemon.c` 1650-1671 |

## What was wrong and is now fixed

1. **`test_closed_door_helper_is_the_c_macro` -- the C claim was simply
   false.**  It said "C: closed_door() is D_CLOSED only -- a locked door
   is *not* 'closed'".  This tree's `closed_door()` is a **function**
   (`IS_DOOR(typ) && (doormask & (D_LOCKED | D_CLOSED))`, monmove.c
   2182-2187), so a locked door *is* closed in C -- it is exactly what
   `accessible()` and the hero's walk-into-a-door test use.  Renamed to
   `test_port_closed_door_answers_d_closed_only` and relabelled: the
   port helper answers the narrower question `doopen_indir` asks first
   (`if (!(door->doormask & D_CLOSED))`, lock.c 855), which is what makes
   a locked door come out as "This door is locked."  All three
   assertions were kept (they describe the port helper), plus prose
   pointing at `Tile.is_door_open()` so nobody reuses the helper as C's
   function.  This contradicted our own pinned fact in
   `KEY_DISCOVERIES.md` (`closed_door` = D_LOCKED|D_CLOSED), which is
   how it was caught.

2. **`test_the_default_dungeon_generates_every_level` -- an invented
   depth rule.**  It claimed "shops need `depth < max_lev - 5`".  There
   is no such rule in this tree: the single random special room is
   picked at mklev.c 1347-1378 and a shop needs
   `u_depth > 1 && u_depth < depth(&medusa_level) && svn.nroom >=
   room_threshold && rn2(u_depth) < 3` (a *3-in-depth* chance, with
   `room_threshold` 3, 4 on a branch level, +1 for a vault).  The
   docstring now carries that plus the theme-room ladder (court > 4,
   leprechaun hall > 5, zoo > 6, temple > 8, beehive > 9, morgue > 11,
   anthole > 12, barracks > 14, swamp > 15, cockatrice nest > 16), the
   `maybe_sdoor` gate, the filler's trap count and `rndmonst`, and says
   that DEFAULT_DEPTH 20 is the port's number, not a C one.

3. **`test_generated_world_is_playable` -- a mis-quoted C line.**  It
   quoted `if (!rn2(3)) makemon((struct permonst *) 0, ...)`.  The real
   code is two lines: `if ((u.uhave.amulet || !rn2(3)) && somexyspace(
   croom, &pos))` then `makemon((struct permonst *) 0, pos.x, pos.y,
   MM_NOGRP)` (mklev.c 974-975).  The amulet clause and MM_NOGRP are
   load-bearing (they are why a level can be empty and why the group
   roll is skipped), so they are now quoted correctly.

4. **`test_opening_a_trapped_door_destroys_it` had no docstring, and its
   second line is not C's.**  C: `if (door->doormask & D_TRAPPED) {
   b_trapped("door", FINGER); door->doormask = D_NODOOR; ... }`
   (lock.c 907-911, plus `add_damage` in a shop), and `b_trapped`
   (trap.c 6695-6710) prints "KABOOM!!  The door was booby-trapped!",
   does `rnd(5 + (lvl < 5 ? lvl : 2 + lvl / 2))` damage, wakes the
   neighbourhood and stuns the hero.  "A trap on the door goes off!"
   exists nowhere in the tree -- it is the port's shorter rendering, now
   labelled PORT MODEL.  The assertion itself is C-correct: the door
   ends as D_NODOOR, i.e. `DoorMask(0)`.

5. **Missing citations added** (claims that were right but unpinned):
   - walk into a closed/locked door: `doopen_indir` from `domove`
     (hack.c 1074-1111), with `svc.context.move` left FALSE when the
     door is still closed (1111) -- "opening a door is not a move";
   - the refusal messages and the `pline("This door%s.", mesg)` splice
     (lock.c 841-896, switch 859-875, no-door reply 851);
   - the open roll `rnl(20) < (ACURRSTR + A_DEX + A_CON) / 3` (904),
     the resist branch (916-919) and `ECMD_TIME` (922);
   - the close roll -- a **different die**, `rn2(25)` (1033-1043);
   - doclose's check order: NODOOR -> obstructed -> BROKEN ->
     `D_CLOSED|D_LOCKED` "already closed" (1020-1031);
   - `obstructed()` and its `Some_Monnam` line (925-953, do_name.c
     1109-1116);
   - `does_block`'s door arm and `accessible()` (vision.c 165-169,
     monmove.c 2189-2196), with a pointer to `test_vision.py`, which
     already pins the full mask table;
   - the filler's own objects -- gold (mklev.c 986-987), statue
     (1002-1006) and the last random-class object (1158-1170) -- which
     is what "the count is a floor now" was describing.

6. **`test_a_monster_in_the_doorway_blocks_closing` -- whose name is in
   the line.**  C's `obstructed()` uses `Some_Monnam()`, i.e.
   `x_monnam(ARTICLE_THE)` capitalised: "The goblin blocks the way!".
   The port prints "Goblin blocks the way!" because the demo monster is
   literally named "Goblin".  Labelled (PORT MODEL for the name, C for
   the refusal).

## Deliberately NOT changed

* Every port assertion in the generator half: the three generator
  names, the rng-type refusals, `HERO_POS` / `(20, 10)` / ten traps /
  `map.rooms == []` for DEMO, the kit-id subset and its `>= 22` count,
  DEFAULT_DEPTH 20, and the `for lev in 2..DEFAULT_DEPTH` loop.  The
  DEMO scene is the port's own cave (test_worldgen.py labels it); the
  other two are the port's generators, whose C counterparts roll their
  own dice.
* The `main.make_rng` import in
  `test_the_demo_entry_point_builds_and_steps_every_generator`: `main.py`
  is not in this review snapshot, so that import could not be checked
  here (no pytest run either).
* `test_deeper_levels_use_the_same_generator`'s
  `tile_at((room.lx, room.ly)).typ == ROOM`.  In C that is *usually* true
  but not guaranteed: `fill_ordinary_room` places fountains, sinks,
  altars and graves through `somexyspace`, whose `somexy` corners
  include `(lx, ly)`.  It is a port observation, not a C invariant; kept
  as is and recorded here rather than "fixed" into C's shape.
* The two-line event list for the trapped door, and the whole
  `test_random_walk_never_breaks_the_world` smoke test (port).
* `_door_world`'s fixture (a 10x8 cave, a north-south wall at x=6, a
  hero at (5,5)): port scaffolding, and every door state it builds is
  one C really produces.

## Open follow-ups (not asserted here)

* **`doors.closed_door` name collision.**  If anything outside the open
  command reads it, that is a port bug against monmove.c 2182-2187 --
  the code-review round should grep for its callers.  The test can only
  document the divergence.
* **The trapped door's damage is missing.**  C loses hp, wakes nearby
  monsters and stuns (`b_trapped`, trap.c 6695-6710); the port only
  reports the trap and clears the door.  If C parity is wanted it is a
  `core.traps`/`core.doors` job, and this test's event list is where the
  extra lines would appear.
* **The close roll is never exercised to failure.**  `doclose` has the
  same resist branch (lock.c 1044-1047) as the open; there is no
  `Weak`-style stub for it.  Adding one needs the port's close-roll rng
  method name (`rn2`), which could not be confirmed here.
