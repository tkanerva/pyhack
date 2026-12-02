# Session log: `tests/test_vault.py` (verified, whole file)

Ground truth read: `src/mklev.c` 53-55 (the `create_vault()` /
`init_vault()` / `do_vault()` macros), 366-427 (`makerooms`, the
`tried_vault` scratch-slot write at 403-410), 230-301
(`do_room_or_subroom`), 303-319 (`add_room`), 615-676 (`dosdoor`),
700-725 (`place_niche`), 727-737 (`trap_engravings`), 739-799
(`makeniche`), 820-824 (`makevtele`), 929-931 (`ROOM_IS_FILLABLE`),
1250-1421 (`makelevel`: 1304 `sort_rooms`, 1309 `room_threshold`,
1313-1314 corridors + niches, 1319-1345 the vault block, 1350-1378 the
special-room ladder, 1407-1421 the fill loops), 1548-1578
(`level_finalize_topology` -> `topologize`); `src/sp_lev.c` 1407-1479
(`check_room`), 1486-1661 (`create_room`, incl. 1553-1558 the size test
and 1652-1659 the vault scratch-slot branch), 2731-2766
(`fill_special_room`, the VAULT gold loop at 2761-2766);
`src/mkobj.c` 2016-2035 (`mkgold`); `src/mkroom.c` 41-48 (`isbig`),
193-203 (the `rnd(100)` shop-type walk); `src/shknam.c` 209-253
(`shtypes[]`); `include/global.h` 390-391 (`COLNO` 80 / `ROWNO` 21),
393 (`MAXNROFROOMS` 40); `include/mkroom.h` 95-97 (`FILL_NONE` /
`FILL_NORMAL`); `include/trap.h` 18-38 (`struct trap`, `once`),
73-93 (`TRAPDOOR` 14, `TELEP_TRAP` 15, `LEVEL_TELEP` 16, `TRAPNUM` 26).

`core/` in this snapshot is `types.py` only, so no port behaviour could
be inspected; all the fixes below are docstring/comment fixes against
C.  The one *wrong* C claim (a 2-in-3 roll) was also in an assertion
message.

## What was actually wrong

1. **"the 2-in-3 vtele roll" is a 1-in-3 roll.**  C is
   `if (!svl.level.flags.noteleport && !rn2(3)) makevtele();`
   (mklev.c 1335-1336): `!rn2(3)` is `rn2(3) == 0`, i.e. **1 in 3** (the
   `!rn2(n)`-is-1-in-n trap).  Fixed in the
   `test_add_vault_adds_the_room_and_maybe_the_entrance` docstring and
   in its closing assert message; the `noteleport` half of the gate is
   now named too.  The assertion itself (`niched >= 1` over six seeds)
   was kept -- it is a port/seed claim, not a probability.
2. **"the vault's ring is stone" was false.**  The ring is
   HWALL/VWALL plus the four corner types, painted by
   `do_room_or_subroom` (277-296); what stays STONE is the margin
   *outside* the ring that `check_room` verified.  Rewritten in the
   module docstring, and the in-test "sealed" comment now says
   `xlim + 1` / `ylim + 1` margin.
3. **`check_room` cannot shrink a vault.**  The old caveat ("the box may
   be shrunk") is backwards-but-harmless: for the vault `dx = dy = 1`
   (create_room 1545-1546), so any shrink makes `hix <= *lowx` and the
   `chk:` guard (1432) returns FALSE.  So `(hx - lx, hy - ly) == (1, 1)`
   is a C guarantee, and the docstring now says so.  Also recorded: the
   block may run `check_room` twice (a failed first box re-reserves via
   `rnd_rect() && create_vault()`, 1337-1343).
4. **"check_room's clamps ... the kept margin" in test 1 was the wrong
   rule.**  The bounds the test asserts come from the clamps
   `*lowx < 3 -> 3`, `hix > COLNO - 3 -> COLNO - 3` (and y: `2` /
   `ROWNO - 3`) with `hix = x + ddx = x + 1`, i.e. exactly
   `3 <= x <= width - 4`, `2 <= y <= height - 4`.  The margin is a
   different mechanism (`xborder`/`yborder` in the `rn2()` arguments).
5. **"there is no room record" in test 1 was loose.**  C *does* write a
   record -- `svr.rooms[svn.nroom].lx/ly` (create_room 1656-1659),
   the next scratch slot, whose `hx` makerooms then sets to -1
   (409) -- it just never bumps `svn.nroom`.  The stored `hx`/`hy` stay
   at their old values, so the slot must not be read as a room.
6. **test 4 now carries the load-bearing `&&` order.**  `rn2(2)` is the
   second operand, `!tried_vault` the third (404), so the roll is still
   drawn on every later iteration once the vault has been tried; only
   the `else` (an ordinary room) changes.  Also spelled out that
   `MAXNROFROOMS / 6` is the literal 6.
7. **test 2's size test has two arms** (`hx - lx < dx + 3 + xborder ||
   hy - ly < dy + 3 + yborder`, 1555) and the loop is `++trycnt <= 100`
   (101 passes); the 8x5 grid is a port stand-in for a small
   COLNO/ROWNO, which is now labelled as such.
8. **test 6 gained the C detail it was missing**: `maketrap` on a
   non-ROCKTRAP niche sets `ttmp->once = 1` (765-766), and a
   `TELEP_TRAP` niche gets the `"ad aerarium"` DUST engraving on the
   ROOM square inside the door (`make_engr_at(xx, yy - dy, ...)`,
   767-773; `trap_engravings[15]`, 732-733).  The port's `Trap` has no
   `once` field (types.py 1211-1219), so only the terrain/door half is
   pinned -- said out loud in the docstring.
9. **`_ShopRng`'s "mid-table"** is now the exact walk:
   `j = rnd(100) = 50`, `shtypes[0]` (general store) is 42 ->
   `50 - 42 = 8 > 0`, `shtypes[1]` (armour) is 14 -> `8 - 14 < 0`, so
   `i = 1` = the used armour dealership, `rtype = SHOPBASE + 1`
   (mkroom.c 193-203, shknam.c 209-231).  `isbig` is true for these
   rooms (9x6 = 54 > 20) but only redirects WAND/SPBOOK, so the answer
   stands.

## What was checked and deliberately NOT changed

* **the double gold fill.**  `fill_special_room(&rooms[nroom - 1])` is
  called inline (1333) and again by the end-of-level loop
  (`for (i = 0; i < svn.nroom; ++i) fill_special_room(&svr.rooms[i]);`,
  1419-1421), and each call runs the VAULT arm's
  `for x..hx for y..hy mkgold(rn1(abs(depth) * 100, 51), x, y)`
  (sp_lev.c 2761-2766).  `mkgold` grows the pile already at the square
  (`gold->quan += amount`, mkobj.c 2027-2028), so each interior square
  ends with ONE pile equal to the sum of TWO `rn1(lev * 100, 51)` draws
  -> `102 ..= 2 * (lev * 100 + 50)`.  Both ranges in the file
  (`102 <= quan <= 2 * (5 * 100 + 50)` with two fills, `51 <= quan <=
  5 * 100 + 50` with one) are right.
* **the vault really is sealed, and for two reasons.**  It is added
  after `sort_rooms` / `makecorridors` / `make_niches` (1304-1319) and
  it is `rtype == VAULT`, so `mkshop`/`pick_room` skip it and
  `ROOM_IS_FILLABLE` (`OROOM || THEMEROOM`) keeps `fill_ordinary_room`
  out.  `check_room(..., vault = TRUE)` has just proved the
  `xlim + 1`(=6)/`ylim + 1`(=5) margin all STONE, and nothing later
  digs (see the next bullet).
* **`makevtele` can only dig where a room is already `topologize`d.**
  Nothing in the ordinary (non-Lua) path calls `topologize` before
  `level_finalize_topology` (1566-1571) -- `create_room` and `add_room`
  never do -- yet both `good_rm_wall_doorpos` (96-99) and
  `cardinal_nextto_room` (683-686) compare `levl[].roomno` against the
  room index, and `roomno` is `NO_ROOM` (0) until then.  So
  `place_niche` needs an explicitly topologized room even for an
  ordinary OROOM, which is exactly why `test_vault.py` calls
  `topologize(m, room)` before `makevtele` / inside its `_add_vault`
  fixtures.  That call is **not** a port invention and must stay.
  (Consequence for the reader, not for this file: in C-as-checked-in,
  `place_niche` cannot succeed during `makecorridors`/`make_niches`
  either unless some other pass stamps `roomno` first -- flag it, do
  not "fix" a port to match the gap.)
* **`needfill` is never cleared.**  The only writes are
  `mklev.c 1332` (the vault), `mkroom.c 215`/`252` and the Lua loaders
  (sp_lev.c 2829/5681); `fill_special_room` only READS it
  (sp_lev.c 2747-2750).  "C never clears it" stands.
* **`++room_threshold`.**  `room_threshold = branchp ? 4 : 3` (1309) is
  bumped inside the vault block (1331), and the shop arm is
  `u_depth > 1 && u_depth < depth(&medusa_level) && svn.nroom >=
  room_threshold && rn2(u_depth) < 3` (1352-1354).  With no branch that
  is 3 -> 4 rooms, and `&&` short-circuits, so a refusal costs no draw
  -- the `_ShopRng` assertion in `rnd()` is only reached on a taken
  branch.  u_depth 4 also keeps the rest of the ladder quiet
  (`u_depth > 4` is false for COURT, 1355).
* **the 80x21 grid** is C's own `COLNO`/`ROWNO`, so this suite's map is
  the one place that needs no substitution argument.
* **`mk_knox_portal` (2627-2660) is not a no-op off the Knox level.**
  It is called with `(vault_x + w, vault_y + h)`, the ring's
  bottom-right corner (1334), and reaches
  `if (source->dnum < svn.n_dgns || (rn2(3) && !wizard)) return;`
  (2648) before the `u_depth > 10 && u_depth < depth(&medusa_level)`
  filter (2651-2655), i.e. it burns an `rn2(3)` on an ordinary vault
  level.  No assertion in this file depends on the draw count, so
  nothing was changed for it -- it is recorded here (and in
  `KEY_DISCOVERIES.md`) for the later draw-order work.
* the `Rect(x - 1, y - 1, x + 2, y + 2)` "interior + wall ring" box is
  right: create_vault's reservation box is `r2.lx = xabs - 1`,
  `r2.hx = xabs + wtmp = xabs + 2` (1576-1579).
