# PLAN-SEARCH.md — the `#search` command (`src/detect.c`)

**Status: LANDED** (`core/detect.py`, `SearchCommand`, the `s` key in
both front-ends, the depth bump, `tests/test_detect.py`).  This file is
the design record: the C it ports, the decisions taken where the port
had to choose, every named STUB with the reason, and what is left for
the waves that follow.

## 1. Why this command, and why now

Two separate holes, one cause.

1. **A generated level can be sealed.**  `core/mklev` ports NetHack's
   real level generator, and the real generator hides its work:
   - `maybe_sdoor()` (`mklev.c` 1806) turns a room door into a
     **secret door** (`SDOOR`) with 1 chance in `max(2, 8)` from depth
     3 on;
   - `dig_corridor()` (`sp_lev.c`) leaves **secret corridor** steps
     (`SCORR`) where a corridor gives up early -- "a corridor which may
     be blocked off";
   - `makeniche()` puts a secret door in front of the vault's
     teleportation niche.

   `SDOOR` is part of the wall (`is_obstructed`), `SCORR` is part of
   the rock (`dig_corridor`'s own test treats it like stone), and the
   port had no way to convert either.  So a room whose only door came
   out secret was unreachable, and the level could be
   uncompletable -- the one gameplay-blocking gap the generator had.
2. **The dungeon was three levels deep.**  `new_world(levels=3)` was
   chosen when level 1 was the pinned demo cave and levels 2..3 only
   existed to prove the stairs worked.  Three levels is *one deeper
   than the first depth that hides anything* (`maybe_sdoor`'s
   `depth > 2`), so even with a search key nothing could be found, and
   the shop roll's `depth < max_lev - 5` cap could never fire.

## 2. The C being ported

`src/detect.c`:

| C | what it does |
|---|---|
| `dosearch()` (2096-2104) | the `#search` command: `cmd_safety_prevention` then `dosearch0(0)` |
| `dosearch0(aflag)` (2015-2093) | the work: the 3x3 ring, the two conversions, the trap and monster halves |
| `find_trap()` (1934-1962) | `tseen = 1`, `exercise(A_WIS)`, `map_trap`, `You("find %s.", an(trapname(...)))` |
| `cvt_sdoor_to_door()` (1588-1604) | `SDOOR` -> `DOOR`, `D_CLOSED` unless it was `D_LOCKED`, keep `D_TRAPPED` |
| `mfind0()` (1964-2013) | the hidden-monster half -- **STUB** |
| `trapname()` (`trap.c` 7102-7158) | the trap's name, from the defsym.h `explanation` column |
| `an()` (`objnam.c` 2138-2184) | the indefinite article ("a pit", "an arrow trap") |

The two helpers went where C keeps them, not into `detect.py`:
`core.traps.trapname()` + `TRAP_NAMES`, and
`core.hacklib_inflection.an()` (re-exported through `core.hacklib`,
which already re-exports that module's `makeplural` and friends).

`cvt_sdoor_to_door` was already in `core/mklev.py` -- the shop's door
fix-up (`core.shk.stock_room`) needed it in the special-rooms wave --
so `detect` imports it rather than growing a second copy.

## 3. Decisions

**D1. C's `aflag` is dropped, deliberately.**  `dosearch0(aflag)`
splits explicit searching (the `s` key) from the *autosearch* intrinsic
(the hero searches as it walks).  The flag is read in exactly two
places -- `mfind0()` and the `unmap_invisible()` cleanup -- and the
**trap and secret-terrain halves are ungated** (an autosearch reveals
traps too).  Both gated branches are STUBs here, so a parameter that
cannot change an answer would be a lie in the signature.  When
`mfind0` lands, the flag comes back with it in the same commit.

**D2. The roll goes through the duck-typed rng vocabulary.**  C draws
`rnl(7 - fund)` and `rnl(8)`.  `rnl` is `rn2` adjusted by Luck, and the
port's hero has no Luck stat, so both calls are plain `rn2`.  The port
had a choice:
- `rng.rnl(n, 0)` -- C's name, but only `core.rnd.Rng` has it, and the
  **pinned demo cave runs on `random.Random`** (`main.make_rng`) and
  *has ten traps to find*.  A search next to an unseen trap would have
  raised `AttributeError` from inside a keypress.
- `rng.randint(0, n - 1)` -- the vocabulary both rngs have, and
  `Rng.randint(0, n - 1)` *is* `Rng.rn2(n)`, so a generated level draws
  exactly what C draws.

The second one, wrapped in `_detect._rnl()`, with the reason in its
docstring.  When a Luck stat lands, `_rnl` is the one place that
changes.

**D3. The loop order is C's, exactly.**  `for x ... for y ...` (x
outer), skipping `u_at()` and `!isok()`.  A seeded search has to draw
the same numbers C draws, because the rng stream is shared with
everything else on the turn.

**D4. No `feel_location` half.**  C refreshes the map by hand after a
find (`feel_location` / `feel_newsym`) because its display is a
*separate* memory the terrain change does not touch.  pyhack's
`Tile.glyph` is recomputed from the terrain by
`display.docrt()` once per frame (the console's `render`, the web
port's `map_tiles`), and both front-ends call it -- so a found door
appears on the next frame with no extra code.  Pinned by
`test_the_found_door_is_drawn_on_the_map`.

**D5. `find_trap` is the state change and the line; no `cls()` /
`--More--`.**  C's `find_trap` redraws and waits when the trap glyph
was covered by something else.  The port has no window to clear and no
`--More--`; `map_location` draws a `Trap.seen` trap from the memory
like any other feature.  The `TrapSeenEvent` matches what
`core.traps.check_traps` already emits for a trap the hero feels.

**D6. The depth default lives in one place.**  `DEFAULT_DEPTH = 20` in
`core/worldgen.py`; `new_world(levels=DEFAULT_DEPTH)`; `main.py` and
`ui/web/server.py` both parse `--depth N` through `main.depth_arg`.
Twenty is not a NetHack number (the real dungeon is a graph of
branches); it is "deep enough for every ported depth rule to fire, and
still a short test game".

**D7. Level 1 does not move.**  No generator reads another level's
depth, so the pinned demo cave is byte-for-byte the same map at depth
3 and at depth 20 -- which is why raising the default broke nothing
but the two "of 3" strings in the tests, and why the pinned draws of
every earlier wave still hold.

## 4. Named STUBs (with the reason, not as a TODO list)

| C | why it has no port |
|---|---|
| ~~`mfind0()`~~ | **LANDED** (Wave 43 / PLAN-KICK phase C): `Monster.mundetected` + `step.restrap` are the state, `detect.mfind0` the scan.  The mimic (`M_AP_TYPE`) and invisible-glyph arms stay named skips (no state). |
| `u.uswallow` | nothing swallows the hero yet (`mhitu`'s swallow needs the `u.ustuck` / `u.uswldtim` machinery). |
| `feel_location()` / `unmap_invisible()` | see D4. |
| `exercise(A_WIS, TRUE)` | the CALL SITE is unwired (core.attrib.exercise landed in Wave 205; the old "no attribute-exercise system" reason is obsolete). |
| `nomul(0)` | no multi-turn action counter to zero (that is `core.occupation`'s). |
| `cmd_safety_prevention()` | C's `safe_wait` option; pyhack has no options.  The half that matters -- don't act while asleep or fainted -- is `step()`'s own gate. |
| `STATUE_TRAP` (`activate_statue_trap`) | nothing generates a statue trap; the type is not in `TrapType`. |
| Hallucination trap names | `trapname()` returns the true name (no `halu_trapnames[]`). |
| artifacts (`SPFX_SEARCH`) | pyhack has no artifacts; the weapon half of `fund` is the 0 C gives a plain weapon. |

## 5. Where the rest of the search story goes

1. ~~**Autosearch**~~ — **DONE** (Wave 43 / PLAN-KICK phase C):
   `detect.autosearch` (the `has_property(Prop.SEARCHING)` +
   `LevelFlags.noautosearch` gate over `dosearch0(1)`), hooked in
   `core.step` between the command dispatch and the monster phase
   (C's allmain.c 343 position), and the `aflag` parameter landed
   with D1's debt paid -- it gates `mfind0` (with C's `mfres > 0`
   early return) and the two feel/unmap skips.
2. **`#kick` (`dokick`) and keys**, so a *locked* found door can be
   dealt with: `cvt_sdoor_to_door` keeps `D_LOCKED` (1 SDOOR in 5 from
   `dosdoor`), and `core.doors.open_door` answers "This door is
   locked." with no way past it.  That is the remaining progression
   risk, and it is a `lock.c` wave, not a `detect.c` one.  **DONE**
   (Waves 14-15, PLAN-KICK phases A+B).
3. ~~**`findit()` (`detect.c` 1791-1898)**~~ — **DONE** (Wave 43 /
   PLAN-KICK phase C): the radius-8 `do_clear_area` sweep (C's
   `BOLT_LIM` is hack.h 48's 8, NOT the weapon's 34) and the "You
   reveal ...!" message ladder verbatim, with `_findone`'s per-square
   callback; the wand-of-secret-door-detection CALLER is unported
   (no wands of that type in the kit), the function is the ported
   half.
4. ~~**Monster searching** (`m_search_items`, `monmove.c`): monsters
   finding the hero's items -- independent of this command.~~  **DONE**
   (Wave 60): `core/monmove.py` -- `m_search_items` (monmove.c
   1329-1450, SQSRCHRADIUS 5, C's gate order, the `(done, goal, appr)`
   out-parameter port), `mpickstuff` (mon.c 1851-1915), the carry
   gates (`curr_mon_load` / `max_mon_load` / `can_touch_safely` /
   `can_carry`), the interest gates (`mon_would_take_item` /
   `mon_would_consume_item` / `searches_for_item`), `could_reach_item`
   (dogmove.c, in `core.place`), and the two step hooks (the caller
   gate's `(!mpeaceful || !rn2(10))` draw -- hostiles spend none --
   and postmov's pickup tail).  The named skips are in the module
   docstring (no tameness writers, no Elbereth, no mines, no
   `lined_up`).
