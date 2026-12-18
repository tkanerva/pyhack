# PLAN-CATCHUP.md — the catchup wave (the pet / monster catch-up machinery)

**Status: LANDED (this wave).**  `mon_catchup_elapsed_time` (src/dog.c
630-727) landed in `core/monmove.py` with the two C writers of the
monster move clock: `update_mlstmv` (dog.c 294-298, called from C's
goto_level before savelev, do.c 1649) and `set_mon_lastmove`
(dog.c 286-290).  The hook is C's restore.c 1238-1254 shape: when the
hero REVISITS a parked level, every monster of it catches up for the
time spent elsewhere (the port's `goto_level` getlev half).

## 1. What landed

- `Monster.lastmove` (types.py): C's `mtmp->mlstmv` (the monster move
  clock, C's svm.moves — the port reads `world.turn`).  The dataclass
  default 0 is the C zeromonst seed; `update_mlstmv` stamps every
  monster at the level leave.
- `mon_catchup_elapsed_time(world, mon, nmv, rng)`: the full C arm
  chain —
  - the `LARGEST_INT` paranoia clamp (646-649);
  - the blind / frozen / fleetime counters (653-670): each floor-clamps
    at 1 ("set to 1 and allow final decrement in movemon()").  The port
    reads blind / mfleetim directly; the frozen counter is the `stuck`
    stand-in (the standing rule);
  - the temporary-trouble escapes (673-678): trapped (`stuck`
    stand-in) `rn2(imv+1) > 20`, confused `> 25`, stunned `> 5`;
  - the meal (681-686): `imv > meating` finishes the meal (the port's
    `finish_meating` reduces to `meating = 0` — the mimic disguise half
    is a named skip, no M_AP_TYPE), else the counter drops;
  - `mspec_used` (687-690);
  - the tameness decay (693-701): `wilder = (imv + 75) / 150`, the
    three-arm chain (decay / untame / hostile) — DRAWN ONLY WHEN THE
    FIRST TWO ARMS MISS (`rn2(wilder)` with wilder == 0 is C's
    `rn2(0)` — the port's `_rn2` raises on n <= 0, the C-faithful
    reading: a die at wilder 0 is unreachable);
  - the pet starvation pre-check (705-712): `mtame && !isminion &&
    (carnivorous || herbivorous)` with the +500/mhp<3 or +750 clocks —
    the pet goes WILD instead of dying on the next dog_move;
  - the leashed-monster `impossible` arm (714-719): DEAD (no leash);
  - the heal (721-724): `healmon(mtmp, imv, 0)` with the `imv /= 20`
    for a non-regenerating row (the port's `rules.heal` nxtra=0 is the
    same cap shape);
  - `set_mon_lastmove` (726).
- The writers: `set_mon_lastmove` stamps on EVERY monster move (the
  step's monster loop, C's m_move head via dochug — the port reads it
  at the `_monster_turn` call site); `update_mlstmv` stamps the old
  level's monsters in `goto_level` before the map is parked (C's
  do.c 1649, before savelev 1657).
- The hook: `goto_level`'s revisit half (C's restore.c getlev loop) —
  when the hero takes a parked level back, every live non-hero monster
  of it with `lastmove < turn - 1` runs the catchup for
  `turn - 1 - lastmove` moves (C's `elapsed = svm.moves -
  svo.omoves`, restore.c 1143; the `mlstmv < moves - 1` gate is C's
  own, 494).  The pet's `edog.hungrytime -= elapsed` (restore.c
  1252-1253) rides with it — C's own order: the hunger clock first,
  then the catchup.  The hider's re-hide lottery (restore.c 1260-1261)
  is a named skip (it would spend a `rnd(10)` on EVERY revisit for
  every monster — a stream change no pin could carry; recorded here).
- `finish_meating` (dogmove.c 1449-1459): the `meating = 0` half is
  now live (the mimicking half stays a named skip — the port has no
  M_AP_TYPE disguise).

## 2. Named skips (each with its C span)

- dog.c 636-645 — the DEBUG / impossible heads (no DEBUG build).
- dog.c 714-719 — the leashed-monster arm (no leash in the port).
- dogmove.c 1453-1458 — the mimic disguise reset of `finish_meating`
  (no M_AP_TYPE / mappearance).
- restore.c 1256-1261 — the restore_cham half (no polymorph) and the
  hider's re-hide lottery (the stream change; named above).
- mon_arrive (dog.c 418-627) stays UNPORTED as a whole: its only live
  caller path is the migration system (the keepdogs / losedogs
  migration), which the port does not have (no migrating monsters, no
  limbo); the catchup's own reader (the restore loop) is ported.

## 3. Draw discipline

The catchup spends dice ONLY for a pet with a decay that misses both
the `mtame > wilder` and the `rn2(wilder)` arms — i.e. a pet at low
tame after a long separation (C-faithful: `rn2(0)` is C's own UB the
port refuses).  Every other arm is draw-free.  No pinned SeqRng budget
moved: the existing suites never revisit a parked level with a pet, so
no new die lands on any pinned stream.

## 4. Mutation checks (each restored, re-verified)

- the tameness decay gate neutered (`if False and mon.mtame`): exactly
  the 4 tameness pins red (the decay / untame / hostile / hunger-clock
  revisit pins).
- the pet starvation pre-check gate neutered: exactly the 2 wild pins
  red (the +750 and the low-hp +500 arms).
- the heal tail dropped (`if False and ...`): exactly the 2 heal pins
  red (the direct heal pin + the revisit heal pin).
- the `update_mlstmv` writer dropped (`if False:`): exactly the stamp
  pin red (the revisit pins stay green -- a stale clock still
  produces a catchup, just the wrong size; the stamp pin is the
  discriminator).
- the revisit hook dropped (`if False and nmv > 0`): exactly the 2
  revisit pins red.

## 5. Fixture facts the wave forced (for the next round)

- the demo's win stand-in bites a level-crossing fixture: the
  bottom-level victory (goto_level, `target_lev == world.max_lev`)
  ends the game on the first descent (the fixture carries depth 3).
  (The second one this list used to carry, "all monsters cleared"
  in step._finish, has since been RETIRED -- reaching the bottom
  level is the only victory, so the revisit fixtures' parked watcher
  no longer ends anything.)  The revisit fixtures carry a flat-stat,
  ASLEEP level-2 watcher -- asleep it neither walks nor melee-draws,
  and with no table row the per-turn movement refill skips it
  draw-free, the standing flat-stat rule).
- the port's elapsed is `turn - 1 - lastmove` (C's `mlstmv < moves - 1`
  gate, dog.c 494); the revisit heal pin answers 99 // 20 = 4 plus
  the starting hp.
- C's `rn2(0)` in the untame arm is UNREACHABLE (the arm is gated on
  `mtame` truthy and `mtame > wilder` misses only at mtame <= wilder;
  at wilder 0 that means mtame == 0) -- the port's `_rn2` raising on
  n <= 0 is the C-faithful reading, pinned by the empty-SeqRng
  no-die-at-zero-wilder test.