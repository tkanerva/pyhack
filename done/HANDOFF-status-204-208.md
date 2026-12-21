# HANDOFF status blocks, Waves 204-208 (archived from HANDOFF.md §2, Wave 209)

The per-wave status blocks of the hero teleport (204), the attribute
system (205), the exercise call sites (206-207) and the role system
(208), kept verbatim.

**Wave 207 (THE EXERCISE CALL SITES, PART 2 -- core/kick.py; the
`exercise` token RETIRED): LANDED.**  `exercise(world, A_*, ..., rng)`
wired at the last 19 rows -- dokick.c 88 (kickdmg's good-kick A_DEX
TRUE), 866 + 873 (kick_dumb), 887-888 (kick_ouch), 926 / 937 / 943 /
948 / 962 (`_kick_door`), 985 / 1006 / 1076 / 1095 (`_kick_nondoor`).
Ledger: rows 1818 -> **1799**; tokens 428 -> **427** (`exercise` moved
to LANDED_SYSTEMS).  Pins re-grounded for the extra draw (test_kick.py
25 streams, test_anger.py 1) + 2 new pins (the good kick's DEX
exercise; kick_ouch's A_DEX / A_STR abuse).  **FULL SUITE MEASURED:
4388 passed, 64 skipped** (one call, ~30 s).  mypy / flake8 / black
clean.

**Wave 206 (THE EXERCISE CALL SITES, PART 1 -- lock / ball / steed /
throw / zap): LANDED.**  `exercise(world, A_*, ..., rng)` wired at the
five systems' call sites and their rows closed: lock.c 94 + 157
(`_picklock`'s A_DEX), ball.c 1025 + 1032 (`drag_down`'s A_STR),
steed.c 79 (`use_saddle`'s A_WIS), dothrow.c 2267 + 2292 / 2296 /
2306 / 2308 (`thitmonst`'s A_DEX / A_STR), zap.c 4431 + 4533 + 4550
(`zhitu`'s A_STR / A_CON / A_STR).  Ledger: rows 1825 -> **1818**,
tokens 428 (the `exercise` token keeps its kick.py rows).  Pins
re-grounded for the extra draw only: test_lock (10 streams),
test_ball (1), test_breathe + test_breathhunger (the dragon breath
zhitu stream), test_throw (7), test_kick (1), test_catchup
(`_EveryDrawRng`), test_breathc (the acid arm's stream; the suit is
now PLATE_MAIL so the corrosion lands and the pin asserts `oeroded2`;
a NEW pin for the lightning arm's `exercise(A_CON, FALSE)`).  A
22-file targeted chunk (511 tests) green; mypy / flake8 / black clean.

**Wave 205 (THE ATTRIBUTE SYSTEM -- `core/attrib.py`, the attrib.c
port): LANDED.**  `core/attrib.py` (new): `adjattrib`, `acurr` /
`acurrstr` / `extremeattr` (ABON + ATEMP + ABASE; gauntlets / dunce
cap / nymph-CHA special cases), `gainstr`, `losestr`, `poison_strdmg`,
`poisontell`, `change_luck` / `stone_luck` / `set_moreluck` / `luck`,
`restore_attrib`, `exercise` / `exerper` / `exerchk`, `redist_attr`,
`vary_init_attr`, `minuhpmax` / `setuhpmax` / `adjuhploss`, `adjalign`
+ `alignlim`.  State: `You.amax` / `aexe` / `atemp` / `atime` /
`uhppeak` / `uluck` / `moreluck` / `ualign_record` / `ualign_abuse` +
`World.next_attrib_check` (600).  Wiring: `core.step` calls `exerchk`
in the per-turn block (C allmain.c 357); `rules.current_ability` ->
`attrib.acurr` (atemp included); `core.hunger`'s WEAK state sets
`atemp[A_STR] = -1` (C eat.c 3456-3471); `core.mcastu`'s
`mcast_weaken_you` (losestr) and `_touch_of_death` (minuhpmax /
setuhpmax / adjuhploss) ported.  Ledger: the `attrib` token RETIRED
(LANDED_SYSTEMS); 14 new `attrib.c` rows (`roles` x10, `artifacts`
x2, `alignment`, `poison`); rows 1813 -> 1825, tokens 429 -> 428.
`tests/test_attrib.py`: 41 pins.  Suite: 4345 -> **4449 green + 64
skipped**; mypy / flake8 / black clean.

**Wave 204 (THE HERO TELEPORT HALF -- `core/teleport.py`, the
teleport.c hero port + the rewired callers): LANDED.**  The hero
teleport functions: `noteleport_level` 30-47, `tele_restrict`
1949-1959, `tele_jump_ok` 386-417, `teleok` 420-445, `collect_coords`
578-713, `safe_teleds` 716-770, `teleds` 447-573, `teleport_pet`
785-810, `tele_to_rnd_pet` 813-838, `tele` 841-845, `scrolltele`
848-915, `tele_trap` 1491-1535, `level_tele_trap` 1537-1571,
`domagicportal` 1443-1489, `mtele_trap` 1962-2002,
`random_teleport_level` 2190-2258, `level_tele` 1164-1441, `dotele`
1033-1162, `u_teleport_mon` 2261-2292 + the `CC_*` / `TELEDS_*`
constants.  State: `Map.updest_nogo` / `Map.dndest_nogo` (the
levregion delarea boxes; written by `splev.fixup_special`).
Wiring: `rules.teleport_to_floor` = C's `tele()` / `u_teleport_mon`;
`scrolls._seffect_teleportation` -> `scrolltele`; `traps`'
`_teleport_effect` / `_level_teleporter_effect` / `_magic_portal_effect`
(the three types left `MAGICAL_TRAP_TYPES` -> the new
`WALK_BLAST_TRAPS` set); `commands.TeleportCommand` + `step` dispatch
+ `#teleport` in ui/console.py + ui/web/server.py.  Re-grounded pins
(C wins): `test_teleport_trap_does_not_teleport_the_actor` (C's
trapeffect_selector DOES have a TELEP_TRAP arm, trap.c 2972-2973), the
two magical-blast trap tests (now ANTI_MAGIC), the scroll / ring /
wand teleport draw streams.  `tests/test_teleport_hero.py`: 35 pins; 2
mutations, both CAUGHT.  Ledger: 37 rows OPENED, 1 new token
(`spells`) -> rows 1776 -> 1813, tokens 428 -> 429.  Suite: 4310 ->
4345 green + 64 skipped; mypy clean.

