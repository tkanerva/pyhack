# Session log: `tests/test_priest.py` (verified)

Verified against `src/priest.c` (`priestini` 219-276, `mon_aligntyp`
278-289, `p_coaligned` 369-373, `has_shrine` 375-389, `findpriest`
391-404, `intemple` 409-538), `src/mkroom.c` (`pick_room` 219-241,
`shrine_pos` 578-605, `mktemple` 607-630, `inside_room` 687-697),
`src/dungeon.c` (`induced_align` 2008-2025), `src/makemon.c`
(`m_initweap` 161-269, `m_initinv` 589-833, `set_malign` 2321-2366),
`src/sp_lev.c` (`is_ok_location` 1279-1308, `pm_good_location`
1310-1314, `pm_to_humidity` 1883-1898), `src/mkobj.c` (`mkobj`
267-301), `src/mklev.c` (`topologize` 1599-1660), `src/hack.c`
(`check_special_room` 3626-3765, the TEMPLE arm at 3725-3733),
`src/pray.c` (`dosacrifice` 1854-1896, `dopray` 2199-2231),
`include/align.h` 19-60, `include/mondata.h` 87/117/143 and
`include/monsters.h` 2749-2757.

## Verdict

One assertion was too weak to state the C fact and one was stated
loosely; the `#pray`/`#offer` test pinned a *stub* as if it were C.
Everything else needed documentation only.

## Corrections made (assertions)

1. **`p.malign < 0` -> `p.malign == -15`** (the looser form was not
   wrong, just uninformative).  Derivation: a priest's record alignment
   is `EPRI->shralign * 5` (makemon.c 2326-2336) = `A_LAWFUL * 5` = 5;
   `PM_ALIGNED_CLERIC` carries `M2_PEACEFUL`, so `always_peaceful()` is
   TRUE (mondata.h 117) and the answer is `-3 * max(5, absmal)` =
   **-15**.  Note the *order*: the `always_peaceful` arm (2346-2351)
   precedes the `coaligned` one (2358-2363), so this value does **not**
   depend on `u.ualign.type` -- a neutral hero gets the same -15.  A
   test that wanted the coaligned arm would have to use a non-M2_PEACEFUL
   species.
2. **the priest's torso garment**: the old
   `ROBE in otypes or CLOAK_OF_MAGIC_RESISTANCE in otypes` forgot
   C's middle choice.  m_initinv 721-727 is
   `rn2(7) ? ROBE : rn2(3) ? CLOAK_OF_PROTECTION : CLOAK_OF_MAGIC_RESISTANCE`,
   so the assertion is now `len({ROBE, CLOAK_OF_PROTECTION,
   CLOAK_OF_MAGIC_RESISTANCE} & otypes) == 1` -- exactly one, because
   that arm is one of an `if/else if` chain and m_initinv's generic
   tail (826-832) can only add a scroll/potion/wand (muse.c
   `rnd_defensive_item` 1222-1270 returns scrolls/potions/wands,
   `rnd_misc_item` 2653-2686 returns potions/wands/an amulet of life
   saving) -- never armour.
3. **the purse**: `money_cnt > 0` -> `20 <= money_cnt <= 29`, i.e.
   C's `mkmonmoney(mtmp, rn1(10, 20))` (727).  The extra-gold arm of the
   tail (830-832) needs `likes_gold()` = `M2_GREEDY` (mondata.h 143),
   which this row does not carry, so the pile cannot grow.
4. **the untended temple's allowed message set** was missing three of
   C's lines.  The ghost line is
   `pline("A%s ghost appears next to you%c", ngen < 5 ? "n enormous" : "",
   ngen < 10 ? '!' : '.')`, so there are **three** appear-messages
   (`An enormous ghost appears next to you!`, `A ghost appears next to
   you!`, `A ghost appears next to you.`), and the appearance is
   followed by the verbose-only `You("are frightened to death, and
   unable to move.")`.  All four are now in the set.
5. **the hero's approach square** in the room-crossing test was open
   STONE (blank_map fills with STONE) and is now a `CORR` tile: C's
   hero never stands on rock, and the point of the test is the
   doorway, not a walk out of solid stone.
6. `#pray` / `#offer` test renamed
   `test_pray_and_offer_refuse_and_spend_the_turn` ->
   **`test_pray_and_offer_are_stubbed_refusals`**, because the old name
   asserted two things that are not C:
   `dosacrifice` refuses off an altar with `You("are not %s an altar.",
   Levitation || Flying ? "over" : "on")` and returns **ECMD_OK** (a
   free action, pray.c 1860-1863), and `dopray` has **no** altar gate at
   all (pray.c 2199-2231) -- it prays wherever the hero stands.  The
   message "You feel you should not do that here." occurs nowhere in the
   C tree (grepped the whole `NetHack/`).  The assertions themselves are
   kept: they pin the port's stub for an unported `src/pray.c`, and the
   docstring now says so explicitly.

## Documentation added (no assertion change)

* `induced_align(pct)` (dungeon.c 2008-2025): three arms; the two
  `rn2(100) < pct` gates need a special-level / dungeon `flags.align`
  which pyhack has nowhere, so the answer is always
  `Align2amask(rn2(3) - 1)` = 1/2/4 (align.h 50-53, `-1 => 1, 0 => 2`,
  `A_LAWFUL => 4`).  The port drops the now-unused `pct` (mktemple
  passes 80).
* `priestini`'s candidate ring: `si = rn2(N_DIRS)` with `N_DIRS` 8
  (hack.h 655), first `pm_good_location` wins, and a human's humidity
  is plain `DRY` (sp_lev.c 1883-1898), whose arm accepts only
  `SPACE_POS` squares -- which is exactly why the walled-in ring of
  STONE forces the `if (i == N_DIRS) px = sx, py = sy` fallback.
  Explicit makemon coordinates get no terrain check, so the fallback
  priest really does stand on its altar.
* the 2..4 spellbooks: `rn1(3, 2)`, each one
  `mkobj(SPBOOK_no_NOVEL, FALSE)` = `rnd_class(bases[SPBOOK_CLASS],
  SPE_BLANK_PAPER)` (mkobj.c 285-287 + objclass.h 152), i.e. blank
  paper is possible but never the novel or the Book of the Dead.
* `mktemple` sets `altarmask = induced_align(80)` then `|= AM_SHRINE`,
  so `mask & ~0x07 == AM_SHRINE` exactly (no `AM_SANCTUM` -- that is
  sp_lev's high altar).  The port's `mktemple` returns the claimed room
  where C returns `void`, and `None` where C returns early.
* `pick_room(TRUE)` (mkroom.c 219-241) starts at
  `&svr.rooms[rn2(svn.nroom)]` and skips `rtype != OROOM`, so a second
  mktemple on a one-room level answers None after one start draw.
* `shrine_pos` (578-605): with `hx-lx` and `hy-ly` both **even** the
  `(delta % 2) && rn2(2)` half-step never fires, so this file pins the
  exact-centre case only; `tests/test_mkroom.py` owns the odd sizes.
* `intemple`'s messages: pilgrim line 461-465, intone 432-447, the
  peace/forbidding `if` 473-485 with `ALGN_DEVOUT` 14 (line 10) -- a
  fresh record is 0, so the peace line is always "an unusual"; the
  `" strange"` suffix only applies when `u.ualign.record <= ALGN_SINNED`
  is the reason, which needs an alignment record pyhack lacks; the
  untended half 501-537; and the front gate `temple_occupied(u.urooms0)`
  (419-421) is the *caller's* (check_special_room's) guard, not
  intemple's own.
* the room-entry hook: `topologize` (mklev.c 1634-1642) stamps `roomno`
  on the whole wall/door ring as well as the floor, which is why
  `levl[u.ux][u.uy].roomno` already names the temple while the hero
  stands *in the doorway* -- the entry fires there, not one square
  later.  `check_special_room` only walks newly entered rooms
  (hack.c 3654-3661) and TEMPLE is the one type it never demotes to
  OROOM (3730-3733), so a re-entry would speak again.

## Reusable facts

* `always_peaceful(ptr)` is `mflags2 & M2_PEACEFUL` (mondata.h 117),
  `always_hostile` is `M2_HOSTILE` (116), `likes_gold` is `M2_GREEDY`
  (143).  The aligned/high cleric rows both carry `M2_PEACEFUL`.
* `set_malign`'s branch order is MS_LEADER -> `A_NONE` ->
  always_peaceful -> always_hostile -> coaligned -> `abs(mal)`; a
  priest's `mal` is `shralign * 5` unless the shrine is `A_NONE`.
* `pm_good_location` = `is_ok_location(x, y, pm_to_humidity(pm))`;
  a plain humanoid is `DRY`, whose only accept arm is
  `SPACE_POS(typ)` (so a wall/stone square is never "good", but an
  altar is -- the loop simply never tests the altar square itself).
* `N_DIRS` is 8 (`N_DIRS_Z - 2`, hack.h 655).
* `mkobj(SPBOOK_no_NOVEL, ...)` with `SPBOOK_no_NOVEL == -SPBOOK_CLASS`
  (objclass.h 152) is the "any real spellbook" class code; `mkobj`
  turns it into `rnd_class(bases[SPBOOK_CLASS], SPE_BLANK_PAPER)`.
* `Align2amask(-1) == 1`, `Align2amask(0) == 2`,
  `Align2amask(A_LAWFUL) == 4`; `Amask2align` masks with `AM_MASK` (7)
  first, so stray high bits (AM_SHRINE, AM_SANCTUM) never reach it.
* "You feel you should not do that here." is a pyhack line, not a C
  one -- `grep -r "do that here" NetHack/` finds only comments.
