# Session log: `tests/test_makemon.py` (verified)

Ground truth read: `src/makemon.c` -- `m_initweap` head 160-220,
`mkmonmoney` 575-586, `m_initinv` head 588-640, `propagate` 957-982,
`monhp_per_lvl` 985-1007, `newmonhp` 1011-1054, `makemon_rnd_goodpos`
1075-1137, `makemon` 1146-1510, `mbirth_limit` 1541-1551, `uncommon`
1592-1603, `align_shift` 1610-1637, `temperature_shift` 1640-1648,
`rndmonst`/`rndmonst_adj` 1650-1732, `mk_gen_ok` 1735-1752,
`cmp_init_mongen_order` 1759-1777, `init_mongen_order` 1806-1828,
`mkclass` 1872-1876, `mkclass_aligned` 1879-1974, `adj_lev` 2015-2046,
`mongets` 2180-2230, `peace_minded` 2267-2308, `set_malign` 2320-2366;
`src/teleport.c` `goodpos` 85-185, `enexto` 195-203; `src/dungeon.c`
`level_difficulty` 2037-2095; `src/mklev.c` `fill_ordinary_room`
938-1171 (the monster roll at 974-975); `src/invent.c` `merged`
813-948 (the COIN_CLASS re-weigh at 838-839); `src/mkobj.c`
`add_to_minv` 2658-2680, `weight`; `src/steal.c` `mpickobj` 616-685;
`include/monst.h` 271-279 (`monmin_difficulty` / `monmax_difficulty` /
`montooweak` / `montoostrong`); `include/hack.h` 1161-1190 (the MM_/GP_
bit values); `include/global.h` 423 (`MAXMONNO` 120); `include/defsym.h`
366 / `include/sym.h` 24 (`S_MIMIC_DEF` = 60, `MAXMCLASSES` = 61);
`include/monsters.h` (giant ant 89-95, killer bee 96-102, goblin 727-733,
soldier 2772-2780, shopkeeper 2707-2717, the whole S_HUMAN block
2600-2880 for the alignment column).

Every remaining **assertion** holds against the C source.  Two
assertions were wrong and were replaced; the rest of the work is
docstrings + citations.

## Corrections made (assertions that were wrong)

* `test_mkclass_aligned_respects_the_alignment` -- **the assertion was
  not C's rule and the test could never fail.**  C's filter is
  `sgn(mons[].maligntyp) != sgn(atyp)` (1926-1927), i.e. the *sign* has
  to match, so a neutral row (maligntyp 0) is skipped by a lawful
  request as well: `>= 0` was too weak (it would have accepted a
  neutral doppelganger).  Worse, the old body was
  `if ptr is not None: assert ptr.maligntyp >= 0`, and every
  *generatable* S_HUMAN row is chaotic (soldier -2, sergeant -3,
  lieutenant -4, captain -5, were-creatures -7, elves -5..-10) or
  neutral (doppelganger 0, nurse 0) -- the two lawful rows (guard +10,
  Croesus +15) are G_NOGEN and `mk_gen_ok` rejects G_NOGEN, so
  `num == 0` and C answers **NULL** (1964-1965).  The test now asserts
  `... A_LAWFUL) is None` and, as the positive control,
  `... A_CHAOTIC)` returns an S_HUMAN row with `maligntyp < 0`.
* `test_set_malign_records_the_c_score` -- the comment ("a peaceful,
  co-aligned-neutral monster is bad to kill (negative)") and the weak
  `malign <= 0` were both wrong for PM_GIANT_ANT: it is **M2_HOSTILE**,
  so C takes the `always_hostile` branch and, being coaligned with the
  neutral hero, answers **exactly 0** (2352-2357), not a negative
  score.  The test now pins `== 0` for the ant and adds the goblin
  (maligntyp -3, no M2_HOSTILE/M2_PEACEFUL, not coaligned) for the
  `malign = abs(mal) = 3` branch (2364-2365).

## Strengthened / clarified (assertions kept, coverage added)

* `test_makemon_never_lands_on_the_hero_or_another_monster`: now keeps
  a `taken` set and asserts each new monster's square is unused (the
  name promised it; only `!= hero` was checked).  C backing:
  `GP_AVOID_MONPOS` is added unconditionally at 1085/1163 and `goodpos`
  refuses `u_at` (107-112) and `MON_AT` (114-115).
* `test_makemon_honours_mm_asleep_and_mm_angry`: **MM_ANGRY was not
  actually exercised** -- the giant ant is always_hostile, so
  `peace_minded` answers FALSE with or without the bit.  Added an
  awake control (`not mon.sleeping` with no MM_ASLEEP) and moved the
  angry case onto PM_SHOPKEEPER (M2_PEACEFUL -> `peace_minded` TRUE at
  2272-2273, FALSE under MM_ANGRY at 1299) so the bit is observable.
  `PM_SHOPKEEPER`/`A_CHAOTIC` are imported from `core.monst_defs`
  (proven to exist by tests/test_shop.py and tests/test_priest.py; the
  file's other PM_*/A_LAWFUL come from `core.monst`).
* `test_mbirth_limit_is_the_population_cap`: docstring added, plus
  `makemon.MAXMONNO == 120`.

## Documentation only (assertions untouched)

* `test_level_difficulty_is_the_level_number`: `level_difficulty()` is
  `depth(&u.uz)` in the ordinary case (dungeon.c 2046-2047); the
  endgame / Amulet / Sokoban builds-up / aggravate-monster cases
  (2042-2093) are unmodelled.
* `test_the_difficulty_band_macros_are_the_c_ones`: monst.h 273-274.
* `test_rndmonst_returns_none_when_every_species_is_gone`: NULL comes
  from `selected_mndx == NON_PM` (1724-1729), which makemon turns into
  "no more monsters!" (1221-1223).
* `test_uncommon_filters_the_never_generated_species`: 1592-1603.
* `test_adj_lev_grows_with_depth` / `_never_exceeds_the_crude_upper_
  limit`: 2015-2046, `tmp2 = 3*mlevel/2` capped at 49.
* `test_newmonhp_gives_at_least_two_hit_points`: level-0 branch
  1037-1039 + the "all ones" boost 1047-1053.
* `test_makemon_returns_none_on_a_level_with_no_legal_square`: (0, 0)
  sends makemon into `makemon_rnd_goodpos` (1172-1176), whose random
  tries + full-map scan (1093-1136) all fail on stone; explicit
  coordinates are only `isok()`-checked (1188-1191).
* `test_makemon_refuses_a_genocided_species`: 1202-1207.
* `test_makemon_mm_adjacentok_moves_off_an_occupied_square`: 1193-1200.
* `test_makemon_records_the_birth_for_the_vitals`: `propagate(mndx,
  countbirth, FALSE)` at 1233, counter at 970-980.
* `test_makemon_gives_a_monster_money_and_gear`: `mkmonmoney` 575-586,
  the merge in `merged` 838-839, and the recorded divergence --
  C's `mongets` answers **NULL** when `mpickobj` merged the object away
  and freed it (2224-2227, steal.c 680), while the port answers the
  surviving stack's id.
* `test_peace_minded_follows_the_always_flags`: 2267-2308.
* both `fill_ordinary_room` tests: the exact gate is
  `(u.uhave.amulet || !rn2(3)) && somexyspace(croom, &pos)` with
  `MM_NOGRP` (mklev.c 974-975).

## Reusable C facts

* `monmin_difficulty(levdif) = levdif / 6`,
  `monmax_difficulty(levdif) = (levdif + u.ulevel) / 2` and the band
  test is **inclusive**: `montooweak` is `difficulty < lev`,
  `montoostrong` is `difficulty > lev`, so a monster at exactly the
  bound is generated.
* `rndmonst_adj` is weighted reservoir sampling; a candidate whose
  `weight = (geno & G_FREQ) + align_shift + temperature_shift` is 0 is
  skipped entirely (`rn2(totalweight)` is only drawn for weight > 0).
  `align_shift` is 0 whenever the level/dungeon alignment is AM_NONE --
  the Dungeons of Doom default -- so common monsters keep their G_FREQ
  weight.
* `mclass_maxf[]` (max `geno & G_FREQ` per mlet, 1818-1819) is the
  "the whole class has frequency 0" fallback in mkclass: `k = 1` then
  (1948-1949).  `init_mongen_order` sorts only the first `SPECIAL_PM`
  entries (`qsort(..., SPECIAL_PM, ...)`, 1824) by
  `difficulty | mlet << 8` -- that is why class runs are contiguous and
  why the mkclass loop can stop at the first class mismatch.
* makemon's ordering matters: random-position (or near-the-hero
  `enexto_core`) **before** the occupied-square check, `isok()` before
  the genocide refusal, and `MM_ASLEEP` is applied before any of the
  per-class sleeping rules (S_LEPRECHAUN 1327-1329, S_JABBERWOCK /
  S_NYMPH 1330-1334, the `gi.in_mklev` undead roll 1386-1390).
* `peace_minded()` checks always_peaceful -> always_hostile -> quest
  leader/guardian/nemesis -> erinys -> race_* -> alignment sign, and
  only the *last* branch rolls (`!!rn2(16 + record) && !!rn2(2 +
  abs(mal))`), so an always_* species never touches the rng.
* `set_malign()`'s branches in order: MS_LEADER -20; A_NONE 0/20;
  always_peaceful `-3*max(5,|mal|)` / renegade `+`; always_hostile
  coaligned 0 else `max(5,|mal|)`; coaligned peaceful `-3*max(3,|mal|)`
  else renegade `max(3,|mal|)`; otherwise `abs(mal)`.
* `newmonhp`'s paths: golem (`golemhp`), rider (`d(10,8)`), mlevel > 49
  (`2*(mlevel-6)`, and `m_lev = mhp/4`), adult dragon, level 0
  (`rnd(4)`), else `d(m_lev,8)` (x3 for a home elemental); the boost
  fires only when `mhpmax == basehp`.
* `mbirth_limit`: nazgul 9, erinys 3, everything else `MAXMONNO` 120;
  `propagate` sets G_EXTINCT at the limit (and for G_UNIQ at once,
  except the high cleric).
* `mongets` bless/curse tweaks: demons get no blessed objects, lawful
  minions get no cursed/negative-spe/eroded ones, mplayers' swords get
  `3 + rn2(4)`; the candelabrum/bell/book of the dead are forced.

## Not verifiable here

`core/` holds only `types.py`, so nothing runs: the port's `Monster`
`lev` tagging, the `Monster.id` in `World.actors`, the
`makemon.Monster` re-export and the `rng`/`world` extra parameters are
port API, checked only for internal consistency with
`tests/test_mklev.py` (which asserts the same `mon.lev == 2` after
`makelevel(..., 2)`).
