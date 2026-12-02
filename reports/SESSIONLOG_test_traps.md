# Session log: `tests/test_traps.py` (verified, whole file)

Ground truth read: `src/trap.c` 1029-1042 (`set_utrap`), 1060-1082
(`floor_trigger`), 1084-...(the `check_in_air` gate), 1192-1251
(`trapeffect_arrow_trap`), 1565-1595 (`trapeffect_slp_gas_trap`),
1827-2013 (`trapeffect_pit`), 2072-2088 (`trapeffect_telep_trap`),
2108-2279 (`trapeffect_web`), 2939-2996 (`trapeffect_selector`),
2998-3063 (`dotrap`), 3735-3843 (`mintrap`), 5291-5340 (`untrap_prob`),
5342-5374 (`cnv_trap_obj`), 5443-5530 (`try_disarm`), 5553-5593
(`disarm_holdingtrap`), 5631-5676 (`disarm_squeaky_board` /
`disarm_shooting_trap`), 5850-5994 (`untrap`: the `tseen` gate and the
per-type switch); `src/mthrowu.c` 72-155 (`thitu`);
`src/teleport.c` 1491-1535 (`tele_trap`); `src/weapon.c` 215-356
(`dmgval`); `src/mhitm.c` 1222-1246 (`sleep_monst`);
`src/timeout.c` 950-974 (`fall_asleep`); `include/trap.h` (the trap
type enum, `struct trap` 18-38, `is_pit`/`is_hole`/`floor_trigger`'s
neighbours); `include/hack.h` 1252-1253 (`Maybe_Half_Phys`);
`include/objects.h` 114-125 (the `WEAPON` / `PROJECTILE` macros),
141-143 (the arrow row: sdam 6 / ldam 6).

`tests/test_traps.py` runs against a port whose `core/traps.py` is not
in this snapshot, so no assertion could be re-derived -- the file needed
no assertion *changes*.  What it needed was the C/port split the old
docstrings did not make: four of its numbers are port models wearing C
clothes, and one test name claimed something C does not say.

## What was actually wrong

1. **`test_pit_deals_exactly_one_damage` was a misnomer.**  "One" counts
   the damage APPLICATIONS (that is the regression), not the amount: C's
   ordinary pit is `losehp(Maybe_Half_Phys(rnd(6)), "fell into a pit")`
   -- 1..6 hp -- and the preset 4 is that die.  Renamed
   **`test_pit_applies_its_damage_once`**, and the arithmetic done out
   loud (25 - 4 = 21).
2. **`stuck == 10` is a port constant, not a C duration.**  C sets
   `set_utrap(rn1(6, 2), TT_PIT)` = **2..7** turns, before the damage
   (trap.c 1923).  Documented as a port model in the pit test.
3. **The port's lead-in roll has no C counterpart.**  C applies the
   effect on the FIRST step onto an unseen trap; the only escape is for
   an already-seen trap, at 1 in 5 (`already_seen && !Fumbling && ...
   && !rn2(5)` -> "You escape the pit.", 3038-3046), and a
   levitating/flying hero skips any `floor_trigger` trap entirely
   (3029-3037).  `test_untriggered_trap_is_marked_seen` therefore pins a
   port model ("the hero spots it in time"); the same phrase the
   already-reviewed `test_erosion.py` uses for the fire trap.
4. **`test_arrow_trap_hit_and_miss`'s "hero ac 5 -> hit chance 15"** was
   a port number in a C comment slot.  C is
   `thitu(8, dam, &otmp, "arrow")`, a miss iff
   `u.uac + tlev <= rnd(20)` (mthrowu.c 106): with AC 5 and the trap's
   pseudo-level 8 a roll of 14..20 hits -- **7 in 20**, and the
   comparison is strict.  The port's flat `20 - ac` = 15 is the same
   divergence `test_rules.py`/`test_uhitm.py` own for melee.  Also
   documented: the arrow is a REAL object (`t_missile`), the damage is
   `dmgval` = `rnd(oc_wsdam)` 1..6 (the row is 6/6) plus `spe` minus
   erosion, a hit `obfree`s it and a miss drops it with `place_object` +
   `stackobj` (1216-1224), and a later firing has the 1-in-15 "loud
   click" `deltrap` (1202-1208).
5. **The web and gas durations are dice in C.**  The web is an eight-arm
   strength ladder (trap.c 2184-2205) whose first six arms are dice:
   `rn1(6,6)` 6..11 (STR <= 3), `rn1(6,4)` 4..9, `rn1(4,4)` 4..7,
   `rn1(4,2)` 2..5, `rn1(2,2)` 2..3, `rnd(2)` 1..2, a flat 1 below 69,
   and a tear-through (0 + `deltrap`) at 69+.  So `stuck == 10` is
   reachable only in the STR <= 3 arm.  Sleep is
   `fall_asleep(-rnd(25), TRUE)` = 1..25 turns, i.e. 25 is the die's
   MAXIMUM.  Both labelled port constants; the `set_utrap(1, TT_WEB)`
   pre-set (2151) and the `webmaker` immunity (2129) are named too.
6. **`test_triggered_trap_is_inert` describes a PORT model.**  C keeps
   the trap; a pit damages again on the next fall.  The only
   "already fired" bit is `trap->once` (trap.h 26), owned by the
   shooting traps (and by the Ranger quest's bottomless pit, 1897-1901).
   The docstring now says so instead of implying a C one-shot rule.
7. **`test_disarmed_trap_is_inert` likewise.**  C has no `disarmed`
   flag: a success `deltrap`s the trap, and an arrow trap's success arm
   is `disarm_shooting_trap(ttmp, ARROW)` ->
   `cnv_trap_obj(ARROW, 50 - rnl(50), ttmp, FALSE)` = 1..50 arrows on
   the square (5666-5676 / 5344-5374).  The attempt is
   `untrap_prob`'s `rn2(chance)` with chance starting at 3
   (5291-5340), a failure sets the trap off ("Whoops...",
   `dotrap(ttmp, FAILEDUNTRAP)`, 5483-5520), and only a trap the hero
   has already seen can be worked on (`!ttmp->tseen -> 0`, 5895-5896).
   The port's roll-free `disarm_trap` (no rng parameter) is a port
   model.
8. **`test_monster_can_trigger_traps_too`** gained the monster-side
   numbers: `mintrap` (3736) -> the same selector ->
   `thitm(0, mtmp, 0, rnd(relevant_spikes ? 10 : 6), FALSE)`
   (2005-2006), i.e. 1..10 hp from a spiked pit (iron shoes drop it to
   `rnd(6)`, 2004); `mtrapped = 1` unless `passes_walls` (1992-1993);
   and the two gates a fresh goblin does not meet -- an already-seen
   trap is escaped 3 times in 4 (`already_seen && rn2(4)`, 3815-3816)
   and a flying/levitating monster skips a `floor_trigger` trap
   (3812-3813; SPIKED_PIT is one, 1075).
9. **The teleport test's C shape** was spelled out: `seetrap` then
   `tele_trap` (2078-2080) -> `tele()`, a `goodpos` square anywhere on
   the level (teleport.c 1531-1532), with the `teledest` (`teleds`,
   1512-1530) and `once` (`vault_tele`, 1508-1511) variants.  TELEP_TRAP
   is NOT a `floor_trigger` trap, so levitation does not save you.

## Not changed

Every preset, every `assert`, and the file's test set.  Without
`core/traps.py` a preset cannot be re-derived, and these eight tests are
already shaped like the C effects (one damage event, a hero arm and a
monster arm, a seen-but-not-triggered arm, a disarmed arm).
