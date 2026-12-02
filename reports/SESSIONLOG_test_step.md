# Session log: `tests/test_step.py`

Verified against `../NetHack` (5.0 tree).  Static analysis only: `core/`
in this snapshot holds just `types.py`, so nothing can be executed and no
"what does the port do" question could be answered from source.

## Ground truth consulted

| area | C source |
|---|---|
| hero step, wall/door refusals | `src/hack.c` `test_move` 991-1290, `domove_core` 2711-2991, `domove_attackmon_at` 1954-1992 |
| bump attack | `src/uhitm.c` `hmon` 819, `hmon_hitmon_barehands` 836-850, to-hit 804-805 |
| monster "hit you" line | `src/mhitu.c` `hitmsg` 27-81, `mdamageu` 1900-1927 |
| monster turn | `src/mon.c` `movemon` 1329-1355, `movemon_singlemon` 1250-1326, `mcalcmove` 1124-1168, `mfndpos` 2145-2385, `mm_aggression`/`mm_displacement` 2433-2477, `monnear` 2479-2487 |
| monster AI | `src/monmove.c` `dochug` 689-960, `distfleeck` 532-567, `disturb` 326-358, `m_move` 1717-2077, `m_balks_at_approaching` 1180-1224, `postmov` 1454-1621, `accessibility`/`closed_door` 2182-2196, `set_apparxy` 2199-2267 |
| hero helplessness | `src/allmain.c` 199-216 (time block), 231-235 (movement allotment), 516-538 (`rhack`), `src/timeout.c` `fall_asleep` 950-974 |
| wear / take off / AC | `src/do_wear.c` `off_msg` 67-72, `on_msg` 74-99, `find_ac` 2473-2524, `dowear` 2432-2450, `armoroff` 1919-2008, `already_wearing` 2010-2014, `already_wearing2` 2016-2020, `canwearobj` 2030-2060, `accessory_or_armor_on` 2065-2428 |
| listings | `src/invent.c` `dispinv_with_action` 3005-3043, `ddoinv` 3047-3050, `dotypeinv` 3873-4078, `doprgold` 4555-4598, `doprinuse` 4792-4809 |
| tables | `include/monsters.h` goblin 727-733, bat 1269-1275; `include/objects.h` `ARMOR` 422-427, `HELM` 428-430, elven leather helm 445-447, chain mail 577-579; `include/prop.h` 101-108; `include/monst.h` 139-157; `include/optlist.h` 440-441 |

## Corrections made

1. **`test_cannot_move_into_wall`** -- added the C fact: the refusal is
   silent (`flags.mention_walls` is Off, optlist.h 440-441) and *free*
   (`svc.context.move = 0`, hack.c 2844-2847), and the only
   unconditional message in that branch is the Underwater one.
2. **`test_bump_attacks_the_monster`** -- documented that the port's
   1d2 is C's bare-handed `rnd(2)` (uhitm.c 847) and that the hero never
   steps into the square (hack.c 2787-2800); the goblin gets its own
   action afterwards (allmain.c 212-216).
3. **`test_bump_miss`** -- comment said "1d2=3", impossible; a goblin's
   attack is `ATTK(AT_WEAP, AD_PHYS, 1, 4)` (monsters.h 729), so 3 is a
   legal 1d4.
4. **`test_adjacent_monster_attacks_hero`** -- cited `distfleeck`/
   `dochug`; flagged "hits you for 2 damage" as the port's wording
   (C: "The goblin hits!", mhitu.c 70-77).
5. **`test_diagonally_adjacent_monster_attacks`** -- the docstring said
   "C: distmin == 1"; the real test is `monnear()` = `dist2 < 3`
   (mon.c 2481-2487, hacklib.c 673), the 8-square ring.  Fixed.
6. **`test_monster_pursues_visible_hero` / `..._can_be_diagonal`** --
   the diagonal docstring claimed "the hero cannot [move diagonally]";
   the hero can (hack.c refuses a diagonal only into an intact doorway
   1140-1150 or through a tight squeeze 1153-1171).  Added the appr
   block, the "first strictly-nearer candidate, no draw" rule, the
   column-major `mfndpos` order and the concrete C prediction (from
   (8,4) toward a hero due west, C steps to (7,3)).
7. **`test_monster_wanders_when_it_cannot_see_the_hero` ->
   `test_port_a_wall_between_monster_and_hero_means_wander`** -- the
   docstring attributed "no line of sight, no pursuit" to C.  C has no
   LOS gate on pursuit (`set_apparxy` 2199-2267 + `appr`
   1859-1891); the goblin would walk *around* the wall.
8. **`test_monster_pursues_hero_through_open_door`** -- added
   `closed_door()`/`accessible()` (monmove.c 2183-2196) and the
   doorway-diagonal rule (mon.c 2250-2254).
9. **`test_monster_cannot_see_hero_behind_closed_door` ->
   `test_port_closed_door_blocks_pursuit`** -- a closed door is a
   *movement* obstacle: `can_open` -> OPENDOOR (monmove.c 1767,
   mon.c 2105-2106), `mfndpos` admits it (2240-2242), `postmov` opens
   it ("The goblin opens a door.", 1576-1592).  C's goblin walks round
   the corner and opens the door.
10. **`test_monster_does_not_walk_onto_occupied_tile`** -- the comment
    was factually wrong about the map ("all free neighbours walled off
    except (7,4)"): the old wall list left (6,2), (8,2), (6,4) and
    (8,4) open, so the assertion only held if the port's wander roll
    happened to point at the goblin.  The bat is now walled in on seven
    sides so the test asks the real question (mon.c 2304-2321,
    monmove.c 1927-1932), and a second assertion says the two monsters
    never trade squares.
11. **`test_sleeping_monster_loses_turns`** -- added that C's
    `msleeping` is one bit ("asleep until woken", monst.h 149) woken by
    `disturb()`'s `!rn2(7)` (monmove.c 341-355); the countdown is the
    port's model.  Added the observable half (the goblin does not move).
12. **`test_asleep_hero_ignores_command`** -- C never reads the
    command (`rhack` only from the `gm.multi == 0` branch, allmain.c
    516-538); sleeping is `fall_asleep` (timeout.c 950-974, "You wake
    up.").  The port's "asleep" line is its own wording.
13. **`test_hero_death_ends_game`** -- cited `mdamageu` ->
    `done_in_by(..., DIED)` (mhitu.c 1919-1925).
14. **`test_victory_when_all_monsters_dead` ->
    `test_port_victory_when_all_monsters_dead`** -- killing the last
    monster is not a C ending (ASCENDED/ESCAPED/DIED, end.c).
15. **`test_no_steps_after_game_over` / `test_same_seed_same_game`** --
    one-line C notes (`done()` never returns; one seeded CORE stream,
    rnd.c 24-29 + options.c 7182-7183).
16. **wear / take off** -- documented `find_ac`'s base
    (`mons[u.umonnum].ac` = 10, do_wear.c 2475), `ARM_BONUS` (a_ac 5 for
    chain mail, objects.h 577-579; a_ac 1 for the elven leather helm,
    445-447), the `oc_delay` 5 / 1 multi-turn occupation, `off_msg`
    running after the unwear, and `on_msg`'s `You("are now wearing
    %s%s.")` template.
17. **`test_step_wear_refusal_consumes_no_state`** -- now really asserts
    "no state": the turn and the AC are both unchanged, which is C's
    `ECMD_OK` refusal (canwearobj 2057-2060).  Noted that C prints
    "You are already wearing that!" with a '!' (2010-2014) and the port
    uses '.'.
18. **`test_step_pickup_command`** -- documented the port-wide
    "You pick up the X." rendering (C: `prinv`/`xprname`) and
    `W_ARMH == 4` (prop.h 103).
19. **`test_an_inventory_listing_costs_no_turn`** -- added the four
    citations (all ECMD_OK) and noted that C's listing *does* print
    ("Not carrying anything." from `display_pickinv`), so "no events"
    is the port's front-end split.

## Assertions added (behavioural, not just prose)

* `test_monster_does_not_walk_onto_occupied_tile`: real wall enclosure +
  "the goblin never ends up on the bat's square".
* `test_sleeping_monster_loses_turns`: the goblin's position does not
  change while asleep.
* `test_step_wear_refusal_consumes_no_state`: `w.turn` is unchanged.

## Files touched

* `tests/test_step.py` (rewritten docstrings + the three assertion
  groups above; `flake8` clean, `black` clean)
* `KEY_DISCOVERIES.md` (new "Monster-movement / turn-engine facts"
  bullet)
* `HANDOFF.md` (status + next file)
