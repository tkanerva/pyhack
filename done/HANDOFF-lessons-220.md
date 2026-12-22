# HANDOFF archive: the Wave 220 lesson block

(Wave 234's compaction: the wave is DONE -- read CHANGES.md.)

**Wave 220 (mcast_summon_mons + nasty / pick_nasty) lessons**

- **The census-delta return is a masked gate in the seeded run**:
  `nasty`'s `count = monster_census(world) - census` survived
  dropping -- the seeded summon's head count (3) equals its census
  delta (no group spawn).  A pin that only asserts `count == len(new
  actors)` cannot catch it; record it as masked, do not force a
  group-spawn seed.
- **The sleeping / mpeaceful / mtame trio + `set_malign` on a direct
  pick are masked, and they touch only the `makemon`-returned head**
  (as in C): `makemon` itself calls `set_malign` (makemon.py 1144)
  and its own MM_ANGRY handling leaves the head hostile / awake /
  untamed; group members makemon spawns internally keep their own
  state (a leocrotta group member had `malign == 0` despite the
  second `set_malign` call).  Do not pin `malign != 0` on all
  summoned monsters.
- **`MONS[i]` is typed `PerMonst | None`** -- guard with an `assert`
  at the first deref (mypy), and use the literal neutral index `2`
  for `pmnames[NEUTRAL]` (the `NEUTRAL` constant is not exported
  from `core.monst`).
- **A mutation restore can silently fail in a parallel call**: the
  `mspec_used` restore raced a `run_black` and never landed; the
  next suite run showed the mutation's failure.  Restore and verify
  with a read-back (`assert t.count(...) == 1`) in the SAME script,
  never in parallel with another tool call.
- **`init_dungeons(world, Rng(seed))` + `world.uz = DLevel(dnum, 1)`**
  is the cheap Gehennom fixture (test_dungeon.py's `_topo` /
  `_dnum` shape) -- `in_hell(world)` then reads the topology.
