# Wave 252 lessons (archived at Wave 253's compaction)

**Wave 252 (the swallowed-hero interactions, part 2) lessons**

- **The death-hook ordering needs a containment FLAG**: C's
  `corpse_chance` answers FALSE WITHOUT calling `mon_explodes` for a
  spore dying inside an engulfer (the blast is CONTAINED), but the
  port's death hook (`rules.apply_damage` -> `scrolls.
  monster_death_effects`) fires BEFORE the caller's `corpse_chance`
  runs.  The fix is `World.suppress_boom`: the swallowed-arm driver
  (the gulpum AD_DGST arm) sets it around the forced kill (the C
  mswallower window) and the hook reads + clears it.  A flag the hook
  CLEARS on read -- one containment per forced kill; the driver
  clears unconditionally after the pump so it cannot linger.
- **`corpse_chance`'s swallowed die is spent ONCE, on the swallowed
  arm only**: C rolls `d(damn, damd)` for BOTH arms but the
  non-swallowed arm's `tmp` is then WASTED (`mon_explodes` re-rolls
  its own, explode.c 1029-1037).  The port spends the die ONLY on the
  swallowed arm -- the non-swallowed blast rides the death hook's own
  roll (the standing draw-free reduction the spore pins ground; an
  EMPTY SeqRng is the tripwire for that path).
- **`SeqRng.randint` pops the preset VERBATIM** (conftest's `randint`
  returns `self._values.pop(0)`, NOT `a + preset`): the port's `_dice`
  draws `randint(1, x)` per die, so `SeqRng(2, 2, 2, 2)` is d(4, 6) = 8,
  not 12.  (The `SporeRng` in test_scroll.py is the `a + preset`
  shape -- the two differ; read the rng class before budgeting.)
- **The mswallower fallback's AT_ENGL gate reads the ROW**: a fixture
  engulfer must carry a real `mdata` row with an AT_ENGL attack (the
  ochre jelly, pmidx 58; the soldier ant has NONE) or
  `attacktype(msw.mdata, AT_ENGL)` refuses and the swallowed arm
  never fires.
- **`teleds`' was_swallowed capture must PRECEDE `set_ustuck(0)`**
  (C 488: the comment says the release clears `u.uswallow`) -- the
  port's old `hero.stuck = 0`-only write never touched the swallow
  state at all; the new head calls `set_ustuck(world, None)` (the
  steed.py primitive) which clears `ustuck` / `uswallow` / `uswldtim`
  / `ustuck_mid` together.
- **A swallowed hero's Punished ball re-activates through teleds'
  EXISTING 527-528 placebc tail** (C 498-504 sets `ball_active =
  True` so the tail places the pair under the NEW square) -- no new
  placement code; the mutation gate (dropping the punished arm) is
  caught by the pair-position pin.