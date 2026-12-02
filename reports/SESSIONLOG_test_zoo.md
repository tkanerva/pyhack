# SESSIONLOG -- `tests/test_zoo.py`

Ground truth read in `../NetHack`:

* `src/mkroom.c`
  - `mkzoo()` 243-254 -- claim only: `sroom->rtype = type; sroom->needfill =
    FILL_NORMAL;` ("room does not get stocked at this time ... at the end of
    makelevel()").
  - `mk_zoo_thronemon()` 256-273 -- `i = rnd(level_difficulty())`;
    `>9 PM_OGRE_TYRANT`, `>5 PM_ELVEN_MONARCH`, `>2 PM_DWARF_RULER`, else
    `PM_GNOME_RULER`; `msleeping = 1`, `mpeaceful = 0`, `set_malign`,
    `mongets(mon, MACE)`.
  - `fill_zoo()` 275-452 -- the pre-switch (`sh = sroom->fdoor`; COURT's
    `somexyspace` throne square; BEEHIVE's centre `lx + (hx-lx+1)/2` /
    `ly + (hy-ly+1)/2`; ZOO/LEPREHALL `goldlim = 500 * level_difficulty()`),
    the per-square loop 323-419 (the `!SPACE_POS` / door-adjacent
    `continue`; the `makemon(...)` picker ladder with
    `MM_ASLEEP | MM_NOGRP`; `mon->msleeping = 1`; the COURT
    `mpeaceful = 0` re-check; ZOO/LEPREHALL `i = sq(dist2(...))`,
    `if (i >= goldlim) i = 5 * level_difficulty(); goldlim -= i;
    mkgold(rn1(i, 10), sx, sy)`; MORGUE `!rn2(5)` corpse, `!rn2(10)`
    LARGE_BOX/CHEST, `!rn2(5)` make_grave; BEEHIVE `!rn2(3)` royal jelly;
    BARRACKS `!rn2(20)` LARGE_BOX/CHEST; COCKNEST `!rn2(3)` statue +
    `rn2(5)` stuffed objects + `owt`; ANTHOLE `!rn2(3)` FOOD), and the
    post-switch 420-451 (`levl[tx][ty].typ = THRONE`; the royal chest
    `somexyspace`, `rn1(50 * level_difficulty(), 10)` gold,
    `add_to_container`, `spe = 2`; the per-type level flags -- no
    LEPREHALL / COCKNEST / ANTHOLE case).
  - `mkundead()` 454-475 / `morguemon()` 477-499 / `antholemon()` 501-527
  - `courtmon()` 792-815 / `squadprob[]` 817-823 / `squadmon()` 826-847
  - `somexy()` 699-750 / `somexyspace()` 752-766 (`!occupied` + typ is
    ROOM/CORR/ICE, i.e. any free ROOM square of the rectangle)
* `src/sp_lev.c` `fill_special_room()` 2731-2805 -- subroom recursion, the
  `OROOM/THEMEROOM || needfill == FILL_NONE` early return, the
  `needfill == FILL_NORMAL` stocking switch (VAULT's `rn1(|depth|*100, 51)`
  per square, the eight zoo types) and the *unconditional* flag switch
  (VAULT/ZOO/COURT/MORGUE/BEEHIVE/BARRACKS/TEMPLE/SWAMP).
* `src/teleport.c` `enexto()` 195-203 / `enexto_core()` 218-276 (the
  `<xx,yy>` square is only tried under `GP_ALLOW_XY`).
* `src/makemon.c` 1168-1230 -- `makemon()` at an occupied square without
  `MM_ADJACENTOK` returns 0; `MM_ASLEEP` -> `msleeping = 1` (1247-1248);
  `mkclass_aligned()` 1880-1974 (`maxmlev = level_difficulty() >> 1` and the
  `montoostrong` break, 1944-1947; NULL only when no candidate passes
  `mk_gen_ok`).
* `src/mkobj.c` `mkgold()` 2018-2035 (merges into `g_at(x,y)`),
  `boxiprobs[]` 48-56 (a `COIN_CLASS` row, 7), `mkbox_cnts()` 303-384
  (`n = box->olocked ? 7 : 5` for a CHEST, `rn2(n + 1)` items, box coins =
  `rnd(level_difficulty() + 2) * rnd(75)`), `mk_tt_object()` 2242-2263,
  `add_to_container()` 2690-2710 (merges via `merged()`).
* `src/engrave.c` `make_grave()` 1705-1725 (ROOM/GRAVE + no trap ->
  `set_levltyp(GRAVE)` + a HEADSTONE engraving).
* `src/zap.c` `revive()` 877-1035 (consumes the corpse, `makemon()`s the
  corpsenm / a zombie).
* `include/monsters.h` -- the row facts used below (bugbear 494,
  hobgoblin 734 = **S_ORC**, gnome 1681, kobold 624, the four rulers
  511/1702/2068/2679, soldier/sergeant/lieutenant/captain 2772-2807, the
  S_ZOMBIE block 2421-2495, ghost 2888, wraith 2336).
* `include/rm.h` `SPACE_POS(typ)` = `typ > DOOR`; `include/mkroom.h`
  94-101 (`FILL_NONE` 0 / `FILL_NORMAL` 1 / **`FILL_LVFLAGS` 2**);
  `include/hack.h`-adjacent: `rn1(x,y)` = `rn2(x) + y` in this tree.

## What was wrong

1. **Wrong assertion -- the court's monster count.**  `fill_zoo`'s COURT
   branch places the monarch *first* (`mk_zoo_thronemon` at a
   `somexyspace()` square, 296-303) and only then runs the stocking loop;
   the loop's `makemon()` at that square hits "Does monster already exist at
   the position?" and returns 0 (makemon.c 1193-1200 -- `MM_ASLEEP |
   MM_NOGRP` has no `MM_ADJACENTOK`).  So the loop fills 59 of the 60
   stocked squares **only if** the monarch landed on one of them.
   `somexyspace()` answers *any* free ROOM square of the rectangle,
   including the row under the door that the loop skips (332-339), and the
   test's one door is a top-wall door, so that row is 10 of the 70 squares
   (~14% of seeds).  The test asserted `len(mons) == 60` flat, and the
   companion test asserted the throne is on "a stocked square"
   (`LY < ty <= HY`).  Both now follow C: the count is
   `60 + (1 if the throne square is door-skipped else 0)`, and the throne
   may be anywhere in the rectangle.
2. **Contradictory assertion -- the royal coffers.**  The docstring said
   (correctly) that a chest's own `mkbox_cnts()` loot can contain a
   `COIN_CLASS` pile and that `add_to_container()` *merges* the royal gold
   into it, but the assertion still capped the single pile at
   `rn1(250, 10) = 259`.  A merged pile can reach `259 + rnd(7) * rnd(75)`
   (mkobj.c 360-363).  Kept `len(coins) == 1` (the merge) and widened the
   bound, with the reason written down.
3. **Invented C rule -- the "difficulty band" in `courtmon`.**  The
   docstring described an mkclass "band [0, 3]" at depth 5 and "[4, 12]" at
   depth 24 whose rows "answer None -- C's anymon fallback".  C's
   `mkclass()` has no lower difficulty bound at all (`maxmlev = depth >> 1`
   only bounds the `montoostrong` *break*, makemon.c 1944-1947) and answers
   NULL only when a class has no genocidable member.  The rung ladder, the
   `i` ranges and the four-mlet outcome were right; the band story was not.
4. **A missing C contrast -- `mkundead`'s `revive` half.**  The docstring
   presented "a corpse on the target square counts as revived, so ... no
   new undead" as the rule; in C `revive()` *consumes* the corpse and puts
   a monster there (zap.c 1011-1035), so C ends with undead either way.
   Only the maker differs.  Relabelled PORT MODEL (the port answers
   "revived" and spawns nothing) and kept the two facts that do hold in C:
   the unconditional `graveyard` flag and `enexto()`'s no-`<xx,yy>` rule.
5. **Loose assertions that could pass for the wrong reason** -- `_items()`
   (floor **and** monster kit) was used for the royal-jelly, anthole-food,
   barracks-chest and cocknest-statue rolls; they are `mk*obj_at` floor
   placements, so they now use `_floor_items()`.
6. **Two depth-blind picker sets.**  `squadmon()`'s draw is
   `rnd(80 + level_difficulty())` against cumulative `cpro` 80/95/99/100,
   so at depth 5 (max 85) lieutenant and captain are unreachable; the
   barracks and squadmon tests allowed all four.  Likewise the court
   monarch is `rnd(5)` at depth 5, so only the gnome ruler (`i <= 2`) and
   the dwarf ruler (`i <= 5`) exist there -- the tests allowed the elven
   monarch and ogre tyrant (`i > 5` / `i > 9`).

## What was added (not just relabelled)

* `_door_skip()` split out of `_stocked_square()` so the court's monarch
  square can be classified the same way `fill_zoo` classifies it.
* `assert not m.flags.has_zoo` for LEPREHALL and a "no level flag at all"
  assertion for COCKNEST (both switches have no case; the module docstring
  already claimed it, nothing pinned it).
* Line/min/max citations for every claim that was previously bare
  (`mkroom.c` / `sp_lev.c` / `makemon.c` / `mkobj.c` / `teleport.c`).

## What was verified and deliberately NOT changed

* The gold replay: `goldlim = 500 * depth`, `i = sq(dist2(sx,sy,fdoor))`
  (`dist2` is already the squared distance, so `i` is its square), the
  `i >= goldlim -> 5 * depth` clamp, `goldlim -= i`, `mkgold(rn1(i, 10))`
  = `rn2(i) + 10` -> `[10, i+9]`, C's square order (`sx` outer, `sy`
  inner), and the doorless room (`i = goldlim` -> always clamped, so every
  square gets `rn1(5 * depth, 10)`).  `STOCKED == 60` (= 70 - the whole
  row under the top-wall door: the door-adjacent skip tests only
  `sy == ly && door.y == sy - 1`, not `sx`) was right.
* The BEEHIVE centre `(10, 7)`, one queen + killer bees, royal jelly
  1 in 3; the MORGUE rolls 1/5 corpse, 1/10 box (2/3 large box, 1/3 chest),
  1/5 grave and `morguemon`'s depth-5 ladder (ghost `i < 20`, wraith
  `i < 40`, else `mkclass(S_ZOMBIE)`; the demon rung needs `hd > 10` and
  the vampire rung `hd > 8` with `hd = rn2(depth)`); the COCKNEST 1/3
  statue + `rn2(5)` loot; the ANTHOLE mapping
  (`0 -> soldier ant, 1 -> fire ant, default -> giant ant`, with
  `indx = ubirthday % 3 + depth` and the `(indx + trycnt) % 3` rotation,
  so birth 0 / depth 5 is the giant ant and the two genocides step to
  soldier then fire); VAULT's `rn1(|depth| * 100, 51)` over the whole
  rectangle with no monsters; `mkundead`'s
  `(depth + 1) / 10 + rnd(5)` = 1..5 at depth 5 and the
  king-move-neighbour rule for `enexto`; `has_court / has_zoo /
  has_morgue / has_beehive / has_barracks / has_vault / graveyard`.
* `test_courtmon_ladder_tracks_depth`'s `seen5 == {S_ORC, S_HUMANOID,
  S_GNOME, S_KOBOLD}`: right, for a reason the docstring did not know --
  this tree's **hobgoblin is S_ORC** (monsters.h 734), so it merges into
  the orc rung's mlet; `S_HUMANOID` comes from the bugbear (494).
* `_claim_and_fill`'s citation of the end-of-level pass is exact:
  mklev.c 1417-1421 "Fill all special rooms now, regardless of whether
  this is a special level, proto level, or ordinary level."

## Known-open (port-side, cannot be settled in this snapshot)

* `core/` holds only `types.py`, so `mkzoo` / `fill_special_room` /
  `somexyspace` / `mkclass` / `revive` / the monster kits were not
  inspectable.  Every statement about *port* behaviour above is labelled
  as one (the `revive` no-spawn, the `None` answer from `courtmon`,
  `mkzoo`'s claim-then-fill split).
* C's third `needfill` value, `FILL_LVFLAGS` (2), stock nothing but still
  sets the level flag; `core.types` carries only `FILL_NONE` /
  `FILL_NORMAL`, so that arm has no port spelling and no test.
