# HANDOFF lessons -- Waves 196-198 (fixup_special, the medusa
# leaderboard statues, the monster spellcasting)

# Archived from HANDOFF.md §4 at Wave 211; the blocks are kept verbatim.

**Wave 198 (monster spellcasting: core/mcastu.py) lessons**

- **`rn2(m_lev)` needs `ml != 0`** (castmu 152's `&& ml`): the
  `rn2(0)` shape is undefined and unguarded (C's own contract).
- **`spell_would_be_useless`'s MCF_SIGHT gate is the HERO's view of the
  caster's square** (C's `couldsee(mx, my)`): a bare fixture world has
  no sight, so every sight-gated spell answers "useless" until
  `vision_recalc` + the all-clear `viz_clear` (the `_fill_sight`
  shape in tests/test_monmove.py).
- **`monstseesu` skips a monster whose `lev != world.lev`**: a
  `make_monster` fixture defaults `lev` to 0 -- pass `lev=1` for any
  test asserting the seen-resistance observable.
- **`CooldownEvent` / `SeenResEvent` have NO event-stream observable**
  (their appliers return `[]`): assert the world fields
  (`mon.mspec_used`, `mon.seen_resistance`).
- **A directed spell needs a nonzero dmg** (mcast_spell 808-811's
  impossible guard): a `mcast_spell` test must pass `dmg > 0` or the
  call is a no-op.
- **`castmu` vs `buzzmu` is the `range2` gate**: adjacent -> castmu,
  distant -> buzzmu; a wiring test puts the monster NEXT to the hero.
- **A new hero-field read in a test must use `you(w.hero)`** (the
  `test_monster_shape` bare-access tripwire).

**Wave 197 (the medusa level's leaderboard statues: `core.topten.py` +
`mkobj.mk_tt_object` + the `fixup_special` medusa arm) lessons**

- **C's `while (++tryct2 < 100 && ...)` increments IN the condition**:
  `tryct2 = 0` then the test sees 1..99, so the body runs at most **99**
  times.  The Python `while tryct2 < 100: ...; tryct2 += 1` is one
  iteration too many; write the increment first (the pin is 99).
- **An empty scoreboard IS the port's normal path**: there is no record
  file, so `tt_oname` answers NULL and `mk_tt_object` spends C's
  `rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1, PM_ARCHEOLOGIST)` (width 13,
  base 331 -- the archeologist).  Model the scoreboard as DATA
  (`World.toptens`, empty by default) so the readers stay live code:
  the tests drive both halves (empty -> the fallback; a record -> the
  role/gender write).
- **`goodpos(x, y, NULL, 0)` tests the TERRAIN only** (C's `if (mtmp)`
  guards the monster / object tests): medusa-3's arm stacks THREE
  statues on one square (54,17) on the probe seed, and medusa-1's
  trailing pair lands on a square that already holds a statue.  Pin the
  MEASURED list, never "one statue per square".
- **`svr.rooms[0]` is the FIRST room the dat DEFINES**: medusa-1's is
  the arrival room (38,10)-(44,11); medusa-2's is the irregular
  leaderboard-statue region (64,4)-(75,17), most of which is not
  accessible -- the goodpos gate skips BOTH loop tries there and only
  the trailing pair lands (the measured `goodpos` skip).
- **The medusa dats place their own statues** (a dozen of them): diff
  `world.items` before / after `fixup_special` to see the ARM's own
  (the Wave-196 baalz lesson shape).  `new` dict-order is creation
  order, which makes the measured list pinnable.
- **A `set_corpsenm` test stand-in that WRITES the corpsenm ends a
  reroll loop after one iteration** -- the 99-try pin needs a no-op
  recorder; the fake `rndmonnum` + no-op `set_corpsenm` pair is the
  shape.
- **`classmon` compares with C's `strncmp(plch, filecode, ROLESZ)`**
  (`ROLESZ = 3`, topten.c 36): `plch[:3] == code` (a prefix match --
  "Arcxyz" answers the archeologist) and a column shorter than 3 never
  matches.  The `"E"` 3.2.x record and the `impossible()` fallback
  (PM_HUMAN_MUMMY) are the two non-table arms.
- **`mksobj`'s "regardless of !init" switch is what gives an
  uninitialised statue its subject and gender** (C 1212-1229): the
  `mk_tt_object` statue is built with `init = FALSE` (no books) and
  still carries a `corpsenm` -- the `rn1` fallback only OVERWRITES it.

**Wave 196 (fixup_special's level-identity arms: baalz_fixup, the gb.bughack box, the locale fix) lessons**

- **C's `locale[3][3]` in `fix_wall_spines` is `[column][row]`**
  (mkmaze.c 266-275): the port had built it ROW-major since Wave 155
  while `extend_spine` read C's `[col][row]` indices, so every
  wallification read the wrong neighbours.  NO terrain-count pin saw
  it; the single `fix_wall_spines` unit test had "measured" the
  transposed answer.  When a C 2-D table is `[col][row]` and the Python
  is a list comprehension over rows, the transpose is one line away --
  re-read C's assignment order, and when a pin is "measured, not
  derived" make sure the MEASUREMENT is against C's reading.
- **C's `gb.bughack` initial value is `{COLNO, ROWNO, 0, 0}`** (decl.c
  227-229) -- a box whose low corner is PAST the map (so
  `within_bounded_area` fails on its first test), and the sentinel
  `delarea.x1 == COLNO` that says "no corner recorded yet".  Zeros
  would swallow the first pool.  The port's maps vary in size, so
  `baalz_fixup` re-seeds the delarea sentinel from the map's own
  COLNO / ROWNO at its head (documented at the site).
- **The rear-leg corner fixup does NOT fire on the real baalz level**
  (measured on the probe seed: the two delarea squares come out TLWALL
  with a TDWALL below and a TLWALL with a TUWALL above -- neither
  matches C 542-552).  It is only observable through a SYNTHETIC map:
  monkeypatch `core.splev.wallification` with a fake writing the shape
  C's condition expects (TLWALL over TUWALL / TRWALL over TDWALL) and
  pin the corner + the `rloc` (C's RLOC_NOMSG is the port's
  `msg=False`; `m_at` is `world.monster_at` + the hero filter).
- **`build_level(w, w.map, rng, "baalz")` MIRRORS the level** for the
  probe seed (`flip_level_rnd`'s two `rn2(2)` rolls) -- the end-to-end
  boxes become (5,6,50,16) / (12,8,12,14) instead of (30,6,75,16) /
  (68,8,68,14).  Pin the PROGRAM-ONLY shape (+ `fixup_special`) for the
  box arithmetic (the Wave-161 lesson, again).
- **`world.uz` is the identity, `world.lev` the level's records:**
  the topology predicates read `world.uz`; `world.monster_at` (the
  port's `m_at`) filters on `world.lev`.  A fixture that sets only
  `uz` sees NO monsters on the level.
- **The port's `m_at` returns the hero** (it scans world.actors) --
  every C `m_at` site filters `is_hero`; `baalz_fixup`'s two do.
- **A C `if/else if` chain over level identity must be kept as a
  chain:** `fixup_special`'s arms are exclusive (medusa / quest cleric
  / stronghold / baalz / ransacked); an `if`-per-arm rewrite would let
  two fire.  The port keeps C's order with the unported arms as
  `pass` + a SKIP row.
- **`fixup_special` now takes `rng`** (C reads `rnd()` in the medusa
  arm and `rloc` in the baalz arm): every caller passes it
  (`load_special`); the two old test call sites were updated.
