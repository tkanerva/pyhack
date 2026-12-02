# Key discoveries

* **SeqRng is 0-BASED**: `conftest.SeqRng.rn2(x)` is `value % x`, so
  `SeqRng(0)` is C's `rn2(n) == 0` / `!rn2(n)` and `SeqRng(k)` is
  `rn2(n) == k` (a value may exceed the modulus, e.g. 500 -> rn2(80)
  20).  `SeqRng.randint` / `.choice` return the value as it is.  A
  RANGE test `rn2(n) >= k` is satisfied by any preset in k..n-1, and a
  preset equal to n wraps to 0 and FAILS -- that trap had
  `test_hunger.py`'s faint roll pinned to `SeqRng(22)` for
  `rn2(22) >= 19` (repaired to 19).  Some suites (`test_mhitu.py`'s
  comments) still describe a **1-based** convention ("preset 1 -> rn2
  0"); those files' preset comments are stale and must be re-derived
  from conftest when they come up.  `test_hunger.py` and
  `test_erosion.py` are done.  `test_detect.py` states the 0-based rule
  correctly.  This is the single most error-prone thing found so far: a
  wrong preset usually shows up as a `continue`/re-roll that drains the
  list (`IndexError`) rather than as a clean assertion failure.
  `test_mhitu.py` was the predicted offender: **seven** presets were
  1-based (all the `!rn2(2)` grease rolls and the `rn2(3)` cursed-armor
  roll), see `SESSIONLOG_test_mhitu.md`.

* **mkmap (the cavern generator, `test_mkmap.py`) facts** (all pinned
  there, see `SESSIONLOG_test_mkmap.md`):
  - dimensions are compile-time: `WIDTH = COLNO - 2` (78),
    `HEIGHT = ROWNO - 1` (20); a port must substitute `map_width - 2` /
    `map_height - 1` (on a 40x20 map the `init_fill` limit is
    `38*19*2/5 = 288`).  `init_map` covers x 1..COLNO-1 (column 0 is
    off limits and is never even visited) and resets ONLY `roomno`,
    `typ`, `lit` -- `edge` survives.  `init_fill` lands on the limit
    exactly (it counts conversions, not attempts), and `get_map`'s box
    is `col <= 0 || row < 0 || col > WIDTH || row >= HEIGHT -> bg_typ`.
  - `pass_one` = 0..2 fg neighbours -> bg, 5..8 -> fg, 3/4 no-op;
    `pass_two` = only `count == 5` -> bg; `pass_three` = `count < 3` ->
    bg.  N_P1_ITER 1, N_P2_ITER 1, N_P3_ITER 2.
  - **a mkmap level has NO ROOMS**: join_map's `add_room(...)` records
    are scaffolding and `join_map_cleanup` (mkmap.c 245-255) drops them,
    wipes every `levl[].roomno` to NO_ROOM and zeroes `nroom`.  So
    `finish_map`'s `rlit` loop does nothing, `topologize` has nothing to
    stamp, and neither `fill_ordinary_room` nor `fill_special_room`
    stocks the level (`dat/minefill.lua` places its monsters, objects
    and traps itself).
  - join_map digs with `ftyp = fg_typ`, so a cavern has **no CORR and no
    doors** (`SCORR` needs `ftyp == CORR` plus `maybe_sdoor(100)`), and
    the join is a *chain* (each room dug to the previous `croom`), so
    the whole cavern is one connected component.  `somexy` on an
    irregular room only returns `!edge && roomno == idx` floor
    (100 random tries, then an exhaustive scan), which is what makes the
    corridor endpoints real floor.  Blobs of `n_loc_filled <= 3` are
    erased instead of becoming rooms.
  - `wallify_map(x1,y1,x2,y2)` (sp_lev.c 2865-2892) rewrites only STONE
    squares that have a ROOM (or CROSSWALL) neighbour in their 3x3 box,
    and only into HWALL (neighbour in another row) or VWALL (same row);
    the corner types come from the display's `wall_angle`, not from
    here.
  - `finish_map` lights LAVAPOOL squares even when `lit` is off; a `lit`
    cavern lights every fg square + every passable bg square + (when
    `walled`) every wall.
  - `remove_rooms`/`remove_room` (mkmap.c 378-436) have **no caller** in
    NetHack 5.0 (the old ASCII MAP overlay used them; the Lua loader
    calls `map_cleanup` + `wallification` instead) -- dead code.
* Level-generator (mklev/mkroom/sp_lev/rect) facts, all now pinned in
  `test_mklev.py` (see `SESSIONLOG_test_mklev.md`):
  - `makelevel`'s rooms+corridors order (mklev.c 1293-1415):
    `makerooms` -> `sort_rooms` -> **`generate_stairs`** ->
    `makecorridors` -> `make_niches` -> mklev_sanity_check -> **vault**
    (created *after* the corridors, which is why it has no door and no
    corridor) -> `do_mkroom` (one special room) -> `place_branch` ->
    `fill_ordinary_room` per room -> `fill_special_room` for every room.
    `topologize` runs even later, in `level_finalize_topology()`
    (1565-1572), so furniture/stairs keep their roomno.
  - `generate_stairs` (2251-2286): **down first** unless
    `Is_botlevel()` (dunlev == dunlevs_in_dungeon), **up second** unless
    `u.uz.dlevel == 1`; both via `somexyspace()` (a free ROOM/CORR/ICE
    square of the room) so they can never overwrite each other, and
    `generate_stairs_find_room` prefers a room with no stair yet
    (phase 2/1/0 relax that).  `mkstairs` sets typ STAIRS +
    ladder LA_UP(1)/LA_DOWN(2) and `impossible()`s on non-ROOM/
    CORR/ICE terrain rather than refusing.
  - `do_room_or_subroom` (230-301): clamps lowx/lowy to >=1 and
    hix/hiy to <= COLNO-2/ROWNO-2, lights lowx-1..hix+1 x
    lowy-1..hiy+1 when lit, always resets `doorct = 0`, and paints the
    wall ring + the four corner types **only when `special` is FALSE**
    (a special room's terrain was drawn by the caller).
  - `topologize` (1599-1660): stamps roomno on the interior first, then
    the lowy-1/hiy+1 rows and the lowx-1/hix+1 columns set `edge` and
    turn an already-claimed square into SHARED (SHARED = 1,
    ROOMOFFSET = 3, NO_ROOM = 0 -- roomno 1 is NOT a room index).
  - `sort_rooms` (209-228) qsorts by **lx only** (`mkroom_cmp` 59-69)
    and renumbers through each room's stored `roomnoidx`;
    `makecorridors` relies on it (joins room N with N+1 by default).
  - `check_room` (sp_lev.c 1406-1479) is NOT "fail on any non-STONE":
    it either fails at once (`!rn2(3)`, 1 in 3) or **shrinks** the box
    past the offender and retries at `chk`, so a taken spot ends FALSE
    only after the box has been eaten down to `hix <= *lowx`.  xlim/ylim
    are XLIM 4 / YLIM 3 (+1 for a vault).
  - `dig_corridor` (sp_lev.c 2549-2664): 4-adjacent single steps, counts
    each STONE -> CORR conversion in `*npoints` (SCORR instead when
    `maybe_sdoor(100)`), turns on `!rn2(dix - diy + 1)` or when the next
    square is already dug; returns FALSE on a 500-step overrun.
  - doors: `dosdoor` (614-676) is the only writer.  DOOR = D_NODOOR 2/3
    (D_ISOPEN in a shop) else D_ISOPEN 1/5, D_LOCKED 1/6-of-rest,
    D_CLOSED, `|D_TRAPPED` (1/25, difficulty >= 5, non-shop, non-open);
    SDOOR = D_LOCKED (`shdoor || !rn2(5)`), else D_CLOSED, `|D_TRAPPED`
    (1/20, difficulty >= 4).  D_BROKEN is never generated.  `dodoor`
    picks SDOOR via `maybe_sdoor(8)`; `maybe_sdoor(n)` =
    `depth > 2 && !rn2(max(2, n))`.
  - `fill_ordinary_room` (938-1171): monster only when
    `(u.uhave.amulet || !rn2(3)) && somexyspace()` -- **one room in
    three**, and `makemon(NULL, x, y, MM_NOGRP)`, so **no MM_ASLEEP**
    (the "put a sleeping monster inside" comment at 968 is stale); the
    traps loop is `x = 8 - level_difficulty()/6` (min 2) with
    `while (!rn2(x) && ++trycnt < 1000)`.  Furniture order: fountain
    (1/10), sink (1/60), altar (1/60), grave (`!rn2(80 - 2*depth)`),
    and every position comes from `somexyspace` -> `somexy` ->
    `somex`/`somey` (rn1 over lx..hx), i.e. corners included.
  - `mkshop` (mkroom.c 94-216) needs `rtype == OROOM`, no stair, and
    `doorct == 1` (non-wizard), plus a legal `invalid_shop_shape`; it
    lights an unlit room, sets `rtype = SHOPBASE + i` (shop type by
    `rnd(100)` against `shtypes[].prob`, wand/book -> general store in a
    big room) and `needfill = FILL_NORMAL`.  `mkzoo(type)` =
    `pick_room(FALSE)` + `rtype = type` + `FILL_NORMAL`; `pick_room`
    accepts a room when `doorct == 1 || !rn2(5) || wizard`.
  - `flood_fill_rm` (mkmap.c 152-242) does reach diagonal neighbours
    (the `i-1`/`i+1` recursion in the rows above/below), so an
    8-connected flood is the C-faithful reachability test.
  - `rect.c` `split_rects` thresholds read `COLNO`/`ROWNO`
    (`old_r.hx < COLNO - 1 ? 2*XLIM : XLIM+1`, `+4` each) and compare
    with a strict `>`; a port that substitutes map width/height can
    differ from C by one piece at the map edge.

* Hero status macros the turn engine reads: `Unaware` is
  `(gm.multi < 0 && (unconscious() || is_fainted()))` (youprop.h 399),
  NOT just "fainted" -- so `!Unaware || !rn2(10)` draws only while the
  hero is out.  `Slow_digestion` is `HSlow_digestion ||
  ESlow_digestion` (youprop.h 291) and it suppresses the ORDINARY
  gethungry decrement as well as gating case 0, so a hero with slow
  digestion loses 0 or 1 point per turn, never 2.

* `core/` in this workspace contains ONLY `types.py`: the implementation of
  the modules under test is NOT present, so no test can be executed (there
  is nothing to import) and no "what does the port do" question can be
  answered by reading code.  Verify `tests/` against the C source only.
* There is no git repository around `pyhack/` (no `.git`), so the
  `run_commit_python` tool cannot be used; `run_pyflakes` (flake8, E501
  ignored) and `run_black` work and were run on the edited file.
* `conftest.py` helpers used by the newer suites: `make_map` (all ROOM,
  `walls=(pos,...)` paints STONE), `make_hero` (default pos (6,4), has
  `mdata=MONS[PM_HUMAN]`), `make_monster` (default pos (8,4), `kind` in
  goblin/orc/bat), `make_world(map, hero, monsters, traps, items)`,
  `make_trap`, `equip(world, mon, item, wield=, quiver=)`
  (the W_* bits go on `Item.owornmask`, `carrier` is set),
  `assert_item_locations(world)` (the one-place invariant tripwire),
  `container_ids`, `SeqRng(*values)` (randint/choice/rn2 stub).
* C facts worth reusing (inventory / pack facts first, then the
  older map / drop / engraving / erosion / search / display notes):
* Inventory / pack facts (all now pinned in test_invent.py):
  - `invletter_value` (invent.c 389-399): '$'=1, 'a'-'z'=2..27,
    'A'-'Z'=28..53, '#'=`1 + invlet_basic + 1` = 54, catchall 55
    (`invlet_basic` is 52, hack.h 584; `NOINVSYM` is '#' and
    `CONTAINED_SYM` is '>', hack.h 575-576).
  - `assigninvlet` (693-732): COIN_CLASS -> GOLD_SYM, no letter spent.
    The `inuse[]` scan both marks used letters and ZEROES
    `otmp->invlet` when another object holds it (715-716); 718-720
    early-returns only for a *free* a..z/A..Z letter.  The walk is
    `for (i = lastinvnr + 1; i != lastinvnr; i++)` with
    `i == invlet_basic -> i = -1`, so it cannot loop when all 52 are
    taken (answer NOINVSYM); 729-731 records `lastinvnr = i`.
  - **gl.lastinvnr starts at 51**, not -1: `u_init_inventory_attrs`
    (u_init.c 1375) sets 51 on purpose -- "next inv letter to try to
    use will be 'a'" -- because 51+1 wraps to -1 then 0.  pyhack's
    `World.lastinvnr = -1` reaches the same slot.  Nothing in the
    tree assigns -1 (the types.py comment "C: reset_globals" is off).
  - `inv_rank(o) = o->invlet ^ 040` (prog.h/hack.h, invent.c 734-735:
    octal 040 = 32): '#'(3) '$'(4) a..z(65..90) A..Z(97..122) -- that
    is `reorder_invent`'s sort key, run after every addinv insert
    (1120-1121) when `flags.invlet_constant` (the default).
  - `addinv_core0` (1055-1148) panics unless `obj->where == OBJ_FREE`;
    it clears `no_charge`, tries a quiver merge then a whole-pack
    merge, and only then `assigninvlet` + insert-at-head + reorder.
    `carry_obj_effects` runs at the end (1144) as `addinv_core2`
    (luck/archeologist-scroll) does at 1143.
  - `freeinv` (1401-1409) is `extract_nobj` + `pickup_prev = 0` +
    `freeinv_core` + `update_inventory`: it leaves `where ==
    OBJ_FREE`, it does NOT place on the floor (the drop path's
    `place_object` does that) and it does not touch `owornmask`.
    `freeinv_core` uncurses nothing but *curses a LOADSTONE* (1386-87)
    and fixes the luckstone / figurine timer.
  - `useup` (1319-1333) = `in_use = FALSE`, `quan--`,
    `owt = weight(obj)`; quan 1 falls into `useupall` =
    `setnotworn + freeinv + obfree` (1310-1317).  So **setnotworn's
    real call site is useupall, not delobj/obfree**: `obfree` repeats
    it only inside `impossible("obfree: deleting worn obj")`
    (shk.c 1279-1286).
  - `delobj` (1429-1433) = `delobj_core(obj, FALSE)`, whose only guard
    is `obj_resists(obj, 0, 0)` (the Amulet, the invocation tools,
    Rider corpses); then `obj_extract_self` + `obfree` (which
    `delete_contents`es a container's loot).
  - `weight()` (mkobj.c 1902-1991) = `quan * objects[otyp].oc_weight`,
    or `(quan + 1) >> 1` when `oc_weight` is 0 (the hand-built
    `otyp == 0` item case); coins weigh `max((quan + 50)/100, 1)`.
  - `carry_obj_effects` (1186-1196) only attaches the cursed-figurine
    transform timeout (needs timeout.c).
  - class ids / names: MAXOCLASSES is 18 (defsym.h 466-485) --
    ILLOBJ 1, WEAPON 2, ARMOR 3, RING 4, AMULET 5, TOOL 6, FOOD 7,
    POTION 8, SCROLL 9, SPBOOK 10, WAND 11, COIN 12, GEM 13, ROCK 14,
    BALL 15, CHAIN 16, VENOM 17; `names[]` (invent.c 4841-4845) is
    indexed by that id ("Weapons", "Comestibles", "Gems/Stones",
    "Boulders/Statues", ...).
  - `flags.inv_order` order (options.c `def_inv_order` 118-122): COIN,
    AMULET, WEAPON, ARMOR, FOOD, SCROLL, SPBOOK, POTION, RING, WAND,
    TOOL, GEM, ROCK, BALL, CHAIN -- coins first, weapons before armor,
    rings after potions.  (The `sortloot` non-sortpack order
    `def_srt_order`, invent.c 155-159, is a different one.)
  - `let_to_name` (4851-4891): takes a CLASS ID (or '>' for
    CONTAINED_SYM); the glyph suffix is `7 - len` spaces (never
    negative) then `"  ('%c')"`, only when the arg is a class id
    1..17; `unpaid` prepends "Unpaid ".  `let_to_name(0)` is a latent
    C bug (strchr matches the terminator -> oth_names[1]).
  - `display_pickinv` (3097-3470): empty pack AND empty `lets` ->
    "Not carrying anything"; `lets` there filters on INVLET chars
    (3315), while `display_inventory`'s canned-key path compares class
    glyphs (3482-3486); the by-class listing is dotypeinv ->
    query_objlist (header = `let_to_name(*pack)`, pickup.c 1104-1130).
    `menu_head_objsym` (the glyph on a class header) defaults FALSE
    (options.c 2230-2235, 7484-7489), so plain "Weapons".
  - dotypeinv's empty-class line is `You("have no %sobjects%s.",
    "such ", "")` = "You have no such objects." (4046-4050).
  - `xprname` (2935-2995): `"%c - %.*s%s"`; with
    `flags.invlet_constant` and a real obj the `let` argument is
    IGNORED (obj->invlet wins); `dot` appends '.'; a nonzero `cost`
    switches to the `%-45.*s` price form; the `quan` argument is
    stuffed into obj->quan and restored.
  - `doprgold` (4553-4598) verbose branch: "Your wallet is empty" /
    "Your wallet contains N <currency>" + '.'; `currency` is
    "zorkmid" / makeplural (hallucination list unported).
  - `doprinuse` (4791-4809) + `is_inuse` (2163-2170): the `*` list is
    `carried && (is_worn || tool_being_used)` -- any nonzero owornmask
    INCLUDING quivered -- and C sorts it by `inuse_classify`'s rating
    DESCENDING under `inuse_headers` (Accessories first, Miscellaneous
    last; invent.c 62-65, 1490-1505, sortloot_cmp 413-427).
  - xname's use-suffixes (objnam.c 1384-1632): " (being worn)" for
    AMULET/ARMOR/TOOL, " (on left hand)" / " (on right hand)" for
    rings, and -- the easy one to get wrong -- **" (wielded)" only for
    a stack (quan != 1), wielded ammo/missiles or a wielded non-weapon;
    a lone non-ammo weapon reads " (weapon in right hand)"**
    (1571-1621).  The enchantment is a PREFIX `"%+d "`
    (1424-1426, rings 1502-1504), so "+1 ring of protection", never
    a trailing "(+1)".
  - `mshot_xname` (objnam.c 1089-1102) prefixes `"the %d%s "` only
    when `m_shot.n > 1 && m_shot.o == obj->otyp`; `ordin`
    (hacklib.c 624-631) is "th" for 11..13 and for 0/4..9.
  - `money_cnt` (hack.c 4509-4522) answers the FIRST COIN_CLASS
    stack's quan, not a sum.
  - **`Norep()` suppresses a repeated line** (pline.c 246-263,
    327-336: PLINE_NOREPEAT drops the message when it equals
    `gp.prevmsg`).  Any test that expects the *same* message text twice
    from one world is suspect; give the second case its own world.
  - the drop family's order: `dodrop` -> `drop` = canletgo (worn /
    welded / cursed loadstone / leash / saddle) -> corpse prompt ->
    clear uwep+uquiver+uswapwep -> swallow|sink-ring|can_reach_floor|
    altar -> `You("drop %s.", doname(obj))` (SKIPPED on an altar) ->
    `dropx` = freeinv -> ship_object/doaltarobj -> `dropy` -> `dropz`
    (clear the three slots again -> `flooreffects` -> place_object ->
    stackobj -> newsym).
  - `canletgo` (do.c 664-711): `obj->owornmask & (W_ARMOR|W_ACCESSORY)`
    where `W_ARMOR` is the 7 armor slots and `W_ACCESSORY` is
    W_RING|W_AMUL|W_TOOL (prop.h 108-122); then `obj == uwep &&
    welded(uwep)` (`welded` = cursed && !oerodeproof, `bimanual` gives
    "hands"); then a cursed loadstone -- whose message has a `%s` =
    " any of" kludge that only fires for `"throw"` on a stack; then
    leash; then saddle.  Each message is gated on `*word`, the
    refusal is not.
  - `getobj` + counts: a count **above** the stack is refused ("You
    don't have that many!  You have only N.") and re-prompts; only
    `cnt == quan` drops whole; `splitobj(otmp, cnt)` requires
    `num < quan`, returns the new child, and the child **copies the
    parent's invlet** (`*otmp = *obj`) -- C's floor objects keep stale
    letters, pyhack's `Item.invlet` is inventory-only.
  - `stackobj`/`merged`: place_object puts the NEW object at the head
    of the pile, then `merged(&obj, &otmp)` grows the new one's `quan`
    and `obfree()`s the older pile -- so the just-dropped object
    survives a merge, the pre-existing pile's id dies.
  - C's multi-drop (`doddrop` -> ggetobj -> askchain) snapshots the
    pack with `sortloot(..., SORTLOOT_INVLET, ...)` and walks it with
    the `bypass` bit BECAUSE drop mutates `gi.invent`; a refusal is
    0 (ECMD_FAIL) and does not stop the batch (only a negative return
    does).
  - `flooreffects` panics unless `obj->where == OBJ_FREE`; its
    branches are boulder-in-pool, boulder-into-pit/hole, lava, pool,
    the hero's own pit/shaft, globby merge, monster+visible altar, hot
    ground + potion.  A fountain is NOT handled.
  - the cockatrice-corpse paranoid prompt only guards *dropping*, and
    dropping it is not fatal (`fatal_corpse_mistake` is called from
    pickup.c's pick-up / put-in / container paths).  Gate =
    `u_safe_from_fatal_corpse(obj, st_all)`: gloves, non-corpse,
    !touch_petrifies (cockatrice/chickatrice only), Stone_resistance.
    `paranoid_ynq(TRUE, ...)` needs a typed "yes"; empty input stays
    'n'.
  - `PM_KILLER_BEE` is 1 (monsters.h: giant ant 0, killer bee 1);
    `find_ac` subtracts 2 for a worn AMULET_OF_GUARDING.
  - C's `which_armor()` answers only the 7 armor slots and calls
    `impossible()` otherwise -- reading `uwep`/`uquiver`/`uswapwep` in
    a port test via `which_armor(w, hero, W_WEP)` is a pyhack
    generalisation, not a C usage.
  - Watch out: `test_throw.py` also uses `canletgo`; there the
    loadstone " any of" wording is the throw-side variant.
  - `ZAP_POS(typ)` is `typ >= POOL` (rm.h 127), so STONE..SCORR (and TREE,
    SDOOR, SCORR) are the terrain that *backs a missile up one square*;
    DOOR is ZAP_POS, a closed one is caught by `closed_door()`.
  - `closed_door(x,y)` = `IS_DOOR(typ) && (doormask & (D_LOCKED|D_CLOSED))`
    -- D_TRAPPED alone is NOT closed, while `Tile.is_door_open()` in
    types.py counts TRAPPED as impassable.
  - `IS_WATERWALL(typ)` is `typ == WATER` only (rm.h 141); `blocking_terrain`
    (mthrowu.c 1281-1288) adds LAVAWALL separately, and bhit (3909-3912)
    stops on either *without* backing up.  A pool is not a stop for a
    thrown object at all.
  - `m_at()` is the monsters[x][y] grid, the hero is not in it; a dead
    monster is off the grid.
  - bhit's only other thrown-weapon stops in this fork: iron bars
    (`hits_bars`, 3918-3927, back-up), a web (1/3, 3942-3953, no back-up),
    and a sink (`IS_SINK`, 4106-4107, no back-up).  The sink/water-wall
    asymmetry the test file pins is exactly this.
* Object-genesis facts (`test_mkobj.py`, all pinned in
  `SESSIONLOG_test_mkobj.md`):
  - `mksobj()` (mkobj.c 1178-1259) sets `quan = 1`,
    `oclass = objects[otyp].oc_class`, `where = OBJ_FREE`,
    `corpsenm = NON_PM`, runs `mksobj_init` **only if `init`**, then a
    "regardless of init" switch that fixes corpse/statue/figurine
    corpsenm+gender `spe`, oil, leash and novel, and finally
    `otmp->owt = weight(otmp)` (1257) -- the ONE place a fresh object's
    weight is stamped (neither `place_object` nor
    `obj_no_longer_held` ever re-weighs).
  - `mksobj_init` switches on the CLASS and has **no ILLOBJ_CLASS
    case**, so `mksobj(STRANGE_OBJECT)` with `init` panics; only
    `init = FALSE` is harmless.  The two ILLOBJ slots are otyp 0 (the
    real "strange object") and otyp 1 (`GENERIC_ILLOBJ`, objects.h
    78-86); 1..17 are the GENERIC per-class dummies.
  - `weight()` (1902-1991): globby -> stored owt; container/statue ->
    `wt + cwt` (a STATUE of a real monster instead `3*cwt/2`, floored
    at `(2*msize + 1) * 100`; a BAG_OF_HOLDING scales cwt x2 / (x+3)/4
    / (x+1)/2 by BUC); CORPSE -> `quan * cwt`; coins
    `max((quan+50)/100, 1)`; HEAVY_IRON_BALL with owt -> owt;
    candelabrum -> + spe tallow candles; else `wt * quan` or
    `(quan + 1) >> 1`.
  - `mkgold(amount, x, y)` grows the pile already at the square and
    returns it (2020-2034); `amount <= 0` rolls
    `1 + rnd(level_difficulty() + 2) * rnd(30 / max(12 - depth, 2))`,
    so the smallest pile is 2.  `g_at` (invent.c 1613-1623) answers
    the first COIN_CLASS object of a pile.
  - `mkbox_cnts`: ICE_BOX 20, CHEST `olocked ? 7 : 5`, LARGE_BOX
    `olocked ? 5 : 3`, SACK/OILSKIN_SACK 0 while `moves <= 1 &&
    !in_mklev` else 1, BAG_OF_HOLDING 1, then `n = rn2(n + 1)` -- so an
    empty chest is normal.  `mksobj_init` locks a CHEST/LARGE_BOX 1
    time in 5 and traps it 9 times in 10 (1010-1014).
  - `mkcorpstat(objtype, mtmp, ptr, x, y, flags)`: `init = flags &
    CORPSTAT_INIT`; `(0,0)` = random square via rloco;
    `spe = flags & CORPSTAT_SPE_VAL (7)` OVERWRITES mksobj's gender
    roll; a non-NULL `ptr` overrides corpsenm and re-stamps owt (2124).
    CORPSTAT_NONE 0 / FEMALE 1 / MALE 2 / NEUTER 3 / HISTORIC 4 /
    INIT 8 / BURIED 0x10 (hack.h 1205-1210).  `fill_ordinary_room`
    passes **CORPSTAT_INIT**, not CORPSTAT_NONE (mklev.c 1004-1006).
  - `place_object` panics unless OBJ_FREE, calls
    `obj_no_longer_held` *before* inserting, and puts a non-boulder
    under the last consecutive boulder (else at the head of the pile).
    `add_to_container` panics unless OBJ_FREE, runs the held check only
    when the container is not OBJ_INVENT/OBJ_MINVENT, and merges into
    an existing child first (returning the survivor).  Neither updates
    the container's owt.
  - `obj_no_longer_held` (do.c 890-920): NULL -> return; recurses over
    `cobj` (the `else if` does NOT skip the switch on the container
    itself); the only arm is CRYSKNIFE -> `!oerodeproof || !rn2(10)` ->
    `otyp = WORM_TOOTH; oerodeproof = 0` (no re-weigh, no quan change:
    one die for a whole stack).  Call sites: place_object 2345,
    add_to_container 2698, throwit 1864 (before place_object 1880 and
    stackobj 1894).
  - `bless`/`curse` clear the other BUC bit and both return early for
    COIN_CLASS; `blessorcurse` returns before ANY draw when the object
    is already marked, then `!rn2(chance)` gates `!rn2(2) ? curse :
    bless`; `bcsign = !!blessed - !!cursed`.
  - `rnd_class(first,last)` (objnam.c 5437-5453) can only answer inside
    `[first,last]`.  `money_cnt` = the FIRST coin stack, never a sum --
    but coins always merge (`mergable`, invent.c 4443-4445), so the
    pack holds one pile.  worm tooth and crysknife are BOTH weight 20
    (objects.h 228-233).
* Room-primitive facts (`test_mkroom.py`, all pinned in
  `SESSIONLOG_test_mkroom.md`):
  - `isbig` (mkroom.c 41-48) = `(hx-lx+1) * (hy-ly+1) > 20` -- a
    STRICT `>` on the floor rectangle; it is mkshop's "big rooms cannot
    be wand or book shops" gate (196-201), nothing else.
  - **mkshop and pick_room are two different room pickers.**  mkshop
    (94-216) walks `rooms[]` from index 0 and needs `rtype == OROOM`, no
    stair, `doorct == 1` (a wizard with SHOPTYPE also accepts
    `doorct != 0`) and a non-dead-end shape.  `pick_room(strict)`
    (219-241) starts at a *random* room, walks `nroom` steps with a
    wrap, and its accept test is `doorct == 1 || !rn2(5) || wizard` --
    so a room with NO door at all is picked 1 time in 5.  `!strict`
    skips `has_upstairs || (has_dnstairs && rn2(3))`, `strict` skips
    either stair; the only callers are `mkzoo` (FALSE, 248) and
    `mktemple` (TRUE, 614).  `mkswamp` picks `rooms[rn2(nroom)]`
    directly (538) and re-checks the stairs itself.
  - `inside_room` (686-697): a rectangular room answers `lx-1 <= x <=
    hx+1 && ly-1 <= y <= hy+1` -- the WALL RING counts -- while an
    irregular room answers `!edge && roomno == (croom - svr.rooms) +
    ROOMOFFSET`.  Every "is this stair in the room" / "is this square
    the subroom's" question is therefore ring-inclusive.
  - `somex`/`somey` (675-685) are `rn1(hx-lx+1, lx)` / `rn1(hy-ly+1,
    ly)`: inclusive over the floor rectangle.  `somexy` (703-750) has
    three arms -- irregular (100 tries for `!edge && roomno == idx`,
    then an EXHAUSTIVE bounding-box scan, then FALSE), no-subroom
    (somex/somey straight away, **no terrain check**, C's own 699-702
    comment warns it can answer a wall square), and subroom (retry
    while `IS_WALL` or `inside_room(subroom)`, up to 100 tries, then
    FALSE).  `somexyspace` (753-766) = `somexy && isok && !occupied &&
    typ in {ROOM, CORR, ICE}` retried `while (trycnt++ < 100 &&
    !okay)` -- 101 draws, never an early give-up.
  - `occupied` (mklev.c 1809-1815) = `t_at || IS_FURNITURE || is_lava ||
    is_pool || invocation_pos`; monsters and floor objects are NOT in it
    (mkswamp adds `!OBJ_AT && !MON_AT` itself, 552).  `is_pool` stops at
    DRAWBRIDGE_UP, so a LAVAPOOL is lava only -- two separate clauses.
  - `nexttodoor` (632-647) is the **3x3 box including the square
    itself** (dx = dy = 0) and accepts `IS_DOOR || SDOOR`.
    `has_dnstairs`/`has_upstairs` (649-673) walk `gs.stairs` and ask
    `inside_room(sroom, stway->sx, stway->sy)`; the direction is the
    record's `up`, never the terrain.
  - `shrine_pos` (576-605): `lx + (hx-lx)/2`, `ly + (hy-ly)/2`, each
    with an extra `+1` only when that delta is ODD **and** `rn2(2)`;
    the `somexyspace` fallback fires when `roomno != this room` or the
    terrain is not ROOM/ICE/CLOUD.
  - `search_special` (774-790) walks `svr.rooms[]` then `gs.subrooms[]`
    in order, first hit wins: ANY_TYPE (-1) = `rtype != OROOM`, ANY_SHOP
    (-2) = `rtype >= SHOPBASE`, otherwise `rtype == type`.
  - `invalid_shop_shape` (1059-1106) reads only the room's FIRST door
    (`svd.doors[sroom->fdoor]`), counts the ROOM squares in that door's
    3x3 clipped to the room box (`< 1` -> `impossible()` + TRUE), and
    when that count is exactly 1 recounts the 3x3 around that lone
    square (skipping it): one ROOM neighbour left = a dead end = TRUE.
    mkshop only reaches it with `doorct == 1`, so a doorless room is a
    question C never asks.
  - `pos_to_room(x, y)` (mklev.c 1679-1691) is C's only "which room is
    this square in" primitive (first `inside_room` hit, NULL if none);
    there is no stair -> room lookup in C.
* Engraving facts (all now pinned in test_engrave.py):
  - C keeps ONE level-wide list `head_engr` (decl.h 65) of
    (engr_x, engr_y)-keyed nodes, many per level; `engr_at` is a linear
    walk, `make_engr_at` does `if ((ep = engr_at(x, y)) != 0) del_engr(ep)`
    and then pushes a fresh node on the HEAD, so a square holds at most
    one engraving and the newest is head_engr.
  - `engr_at`/`make_engr_at`/`del_engr_at` do NO bounds check (the nodes
    are heap, not a grid); every C caller passes an isok() square.  A
    port-side out-of-bounds guard is therefore a port decision, not a C
    rule.
  - `make_engr_at`'s type is `(e_type > 0) ? e_type : rnd(N_ENGRAVE - 1)`
    = rnd(5), so a *random* engraving is DUST..ENGR_BLOOD (1..5) and
    never HEADSTONE.  engrave.h: DUST 1, ENGRAVE 2, BURN 3, MARK 4,
    ENGR_BLOOD 5, HEADSTONE 6, N_ENGRAVE 6 -- there is no other set
    (no E_PLAIN/E_PEN/E_SABER anywhere).
  - the ported callers: `mkswamp` (mkroom.c 555) `del_engr_at` before
    turning the square into a POOL; `stock_room` (shknam.c 762) puts the
    "Closed for inventory" DUST engraving on the shop door square.
  - other engraving players worth knowing for later files: `sengr_at`
    ignores HEADSTONE and needs `engr_time <= svm.moves`;
    `wipe_engr_at` never erodes HEADSTONE/nowipeout, DUST and ENGR_BLOOD
    erode 1 char per call, others `rn2(1 + 50/(cnt+1)) ? 0 : 1`, and an
    emptied text `del_engr`s the node.
* Erosion facts (all now pinned in test_erosion.py):
  - `erode_obj(otmp, ostr, type, ef_flags)`'s branch order (trap.c
    190-353): a NULL object -> ER_NOTHING; the `type` switch only sets
    `vulnerable`, `is_primary` (CORRODE/ROT tick oeroded2, BURN/RUST/
    CRACK tick oeroded) and clears `check_grease` for BURN/ROT, plus the
    hero's own AD_FIRE / AD_ACID resistance early-outs; then grease ->
    `!erosion_matters` (silent) -> `!vulnerable || (oerodeproof &&
    rknown)` (quiet unless EF_VERBOSE) -> `oerodeproof || (blessed &&
    !rnl(4))` ("Somehow, ...", sets rknown) -> `erosion < MAX_ERODE`
    (damage; adverb ""/" further"/" completely") -> EF_DESTROY at
    MAX_ERODE ("<action> away!"/"shatters!", unwear then delobj) ->
    else the "looks completely <msg>" line (needs verbose && print).
  - `ARM_BONUS(obj) = a_ac + spe - min(greatest_erosion(obj), a_ac)`
    (hack.h 1543) and `greatest_erosion` is the MAX of oeroded and
    oeroded2 (obj.h 126): corrosion costs AC exactly like rust, and the
    penalty can never exceed a_ac.  Chain mail a_ac 5.
  - `mkobj_erosions` (mkobj.c 196): rn2(100) -> proof, ELSE the two
    erosion rolls (`!rn2(80)` then `do { oeroded++ } while (oeroded < 3
    && !rn2(9))`, then the same for oeroded2 on rottable/corrodeable);
    the grease roll `!rn2(1000)` is OUTSIDE that if/else, so proof and
    greased can co-occur.  `may_generate_eroded` also refuses the
    hero's initial kit (`svm.moves <= 1 && !gi.in_mklev`), WORM_TOOTH /
    UNICORN_HORN and artifacts.
  - `burnarmor` (trap.c 87): dries ONE wet towel first (rn2(spe + 1)),
    then `switch (rn2(5))`: 0 helmet (ostr "<material> <helm/hat>"),
    1 cloak/suit/shirt (the torso tier, returns TRUE), 2 shield
    ("wooden shield"), 3 gloves, 4 boots.  Each is `erode_obj(piece,
    ostr, ERODE_BURN, EF_GREASE)` with NO EF_VERBOSE -- the damage line
    is ungated, only the "not affected"/"completely" lines are not.
  - `erode_armor(mdef, hurt)` (uhitm.c 126): `hurt` IS the ERODE_* type
    (AD_RUST/AD_CORRODE/AD_ROT handlers); same 5-way roll; the torso
    tier breaks, the other four `continue` on a missing piece or
    ER_NOTHING, so with nothing worn C spins in `while (1)` and the port
    returns no events at all.
  - `destroy_arm` (do_wear.c 3278): pool order suit, cloak, helmet,
    shield, gloves, boots, shirt (uarm, uarmc, uarmh, uarms, uarmg,
    uarmf, uarmu -- NOT the disintegrate order); `hits = rn2(4) + 1`;
    pick `armors[rn2(idx)]`; erode only when erosion_matters &&
    is_damageable && !oerodeproof && obj_erode_type != ERODE_NONE; the
    call is EF_PAY|EF_DESTROY (no grease check, no EF_VERBOSE); break on
    ER_DESTROYED.  `hits` is drawn in the declaration initializer, so C
    rolls rn2(4) even when nothing is worn (`if (!idx) return 0` comes
    after it) -- keep a spare preset if a test covers that case.
  - `disintegrate_arm` (do_wear.c 3201): cloak, suit, shirt, helmet,
    gloves, boots, shield; a resisting cloak also spares the suit and
    shirt; every candidate passes `obj_resists(armor, 0, 90)` (zap.c
    1472) = one rn2(100) that only artifacts can fail (they resist
    90%); `wornarm_destroyed` unwears then `useup`s; gloves loss calls
    selftouch.
  - `dofiretrap` (trap.c 4236): 2d4 damage, then `if
    (burnarmor(&gy.youmonst) || rn2(3)) destroy_items(...)`.
  - the naming helpers these messages use: `cloak_simple_name` gives
    "cloak"/"robe"/"wrapping"/"apron" (never "leather cloak"),
    `suit_simple_name` gives "mail" for any name ending in " mail",
    `helm_simple_name` gives "helm"/"hat" off `hard_helmet`.
* Watch out: `test_throw.py` (later in the alphabet) depends on the same
  walker and states "bhit stops the missile on the target's own square" --
  consistent with test_bhit.py.
* The search command (reusable facts, all now pinned in test_detect.py):
  - `dosearch0()` (detect.c 2016) `fund` = a wielded artifact's
    `SPFX_SEARCH` spe + 2 for worn LENSES while `!Blind`, capped at 5
    (2031-2032).  It is SUBTRACTED from the secret-door/passage divisor
    (`rnl(7 - fund)`); the trap roll `!rnl(8)` never reads fund.
  - the ring is `x` outer / `y` inner (2033-2034), `isok()`- and
    `u_at()`-guarded; the SDOOR / SCORR / everything-else branches are
    an if/else chain ("Be careful not to find anything in an SCORR or
    SDOOR"), so no trap roll happens on a revealed door square.
  - only `mfind0()` returning >0 returns EARLY (2069-2070, the ring
    stops); a found trap or a revealed door just continues the ring.
    `dosearch0` returns 1 either way, so a search always costs a turn.
  - `cvt_sdoor_to_door` (1587-1604): `newmask = doormask & ~WM_MASK`;
    rogue level -> D_NODOOR, else `|= D_CLOSED` unless D_LOCKED -- so
    D_TRAPPED and D_LOCKED survive, and a found secret door is CLOSED.
  - `dosdoor`'s SDOOR branch (mklev.c 665-672) is `shdoor || !rn2(5)` ->
    D_LOCKED else D_CLOSED, plus `!shdoor && difficulty >= 4 &&
    !rn2(20)` -> |= D_TRAPPED.  (The 1-in-5-locked note in the test's
    docstring is right; the 1/5-open + 1/6-locked mask logic at 623-633
    is the *DOOR* branch, not this one.)
  - `maybe_sdoor(chance)` = `depth > 2 && !rn2(max(2, chance))`:
    `dodoor` uses 8, `dig_corridor` uses 100 per corridor step.
  - the push-open after a found door is `doopen_indir` (lock.c 780):
    `rnl(20) < (ACURRSTR + A_DEX + A_CON)/3` -- with the demo hero's
    12/12/12, a roll of 1 opens -- and the hero does not step into the
    doorway that turn.
  - `an("")` is C's `impossible()` fallback `"an []"`; `just_an`'s
    vowel exceptions are one- (not `one-_ `), eu, uke, ukulele,
    unicorn, uranium, useful, plus `x` + non-vowel -> "an"
    (`vowels = "aeiouAEIOU"`, decl.c 111).
  - Display facts (all now pinned in test_display.py):
    - a fresh level's tile is `zerorm = { GLYPH_UNEXPLORED, 0, ... }`
      (mklev.c 852) -- glyph unexplored, seenv 0, waslit 0.  Anything
      that never enters `cansee()` stays exactly like that.
    - `glyph_is_cmap` is the whole GLYPH_CMAP_STONE_OFF..S_goodpos
      span; `glyph_is_unexplored(g)` is `g == GLYPH_UNEXPLORED`;
      `glyph_is_object` covers the OBJ/BODY/STATUE clusters.  Both
      "nothing" markers draw blank because SYM_NOTHING and
      SYM_UNEXPLORED default to `DEF_NOTHING = ' '` (hack.h 50).
    - defsym's char column: closed door '+' (both orientations), open
      door '-' = S_vodoor / '|' = S_hodoor (NOT the other way round),
      all stairs '<' up / '>' down, and every symbol in the trap block
      is '^' except S_web ('"') and S_vibrating_square ('~').
    - `back_to_glyph` gates the wall shape on `seenv`
      (`seenv ? wall_angle() : S_stone`) and picks S_litcorr vs S_corr
      by `waslit` (both '#'), S_dnstair vs S_upstair by `ladder &
      LA_DOWN`.
    - `_map_location` precedence: visible object > `tseen` trap >
      revealed engraving > background.  So an unfound trap is just
      background, and a monster never lands in levl[].glyph (it is
      drawn on the monster layer over the freshly mapped background).
    - C's `mon_visible(mon)` is only invisibility/undetected;
      `canseemon` adds `cansee(mx,my) || see_with_infrared`.  The
      port's 2-arg `display.mon_visible(w, mon)` is the canseemon one.
    - `set_seenv`: `seenv |= seenv_matrix[sign(y0-y)+1][sign(x-x0)+1]`
      -- row 1 is {SV3, SVALL, SV7}, so a viewer WEST of the square
      sets SV7 and one EAST sets SV3; same square -> SVALL.
    - Blind: vision_recalc computes only COULD_SEE, never IN_SIGHT
      (548-583), so can_see() is false everywhere and newsym's
      "can't see" arms only replay the memory -> the map never
      changes while blind.
    - pyhack has no light sources yet, so `can_see()` == `could_see()`
      (tests/test_vision.py pins this); unlit corridors/stairs are
      still "seen", which is why those test tiles need no `lit=True`.


* `src/hacklib.c` contains **no status queries**.  The `is_*` /
  `can_see` family the port keeps in `core.hacklib` are C *inline*
  reads of the `struct monst` bitfields -- `msleeping` (monst.h 149),
  `mblinded` (151), `mconf` (157), `mtrapped` (159) -- and of the hero
  property macros (`Blind` youprop.h 103, `Confusion` 84, `Stunned`
  81, `Hallucination` 120).  There is NO `mpoisoned`/`mstuck` field.
  C's monster sight test is `!mblinded && mcansee` (insight.c 3326);
  setting `mblinded` clears `mcansee` (region.c 1146-1148) and the
  countdown restores it when it hits 0 (mon.c 1201-1202).  C's
  `canseemon()` is a *different* question -- "can the HERO see this
  monster" (`_canseemon`, display.h 117-120).  A port `can_see(mon)`
  with one argument is the monster's own sight, not canseemon.
* C has **no poison status**: poison is immediate damage (plus possible
  strength loss) gated on `resists_poison()` (monst.h 288).  The
  `ispoisoned` field at you.h 541 belongs to `struct _hitmon_data` (the
  hit-message bookkeeping), not to the hero.  `Monster.poisoned` is a
  port-invented countdown (test_rules.py ticks it 1 hp/turn,
  test_mhitu.py sets it to 7) -- a port model, not a C rule.
* `Hallucination` never affects sight; it only swaps what is *drawn*
  (`what_mon` / `what_obj`, display.h 196-197).
* A fresh monster is `cg.zeromonst` (makemon.c 1234-1235) with
  `mcansee = mcanmove = TRUE` set at 1296, so it starts awake, unblind
  and sighted.
* The port has a `core/hacklib_inflection.py` module holding the
  inflect-backed `makeplural` / `makesingular` / `s_suffix` /
  `ing_suffix` (the C function index records the split); `core.hacklib`
  re-exports them.  Useful for the objnam-facing suites.
* makemon / monster-genesis facts (all now pinned in test_makemon.py):
  - the difficulty band is **inclusive**: `montooweak` is
    `difficulty < lev` and `montoostrong` is `difficulty > lev`
    (monst.h 278-279), with `monmin_difficulty(levdif) = levdif / 6`
    and `monmax_difficulty(levdif) = (levdif + u.ulevel) / 2`
    (monst.h 273-274).  `level_difficulty()` is just `depth(&u.uz)`
    for an ordinary hero (dungeon.c 2046-2047).
  - `rndmonst_adj` is weighted reservoir sampling over mndx
    `LOW_PM..SPECIAL_PM`: `weight = (geno & G_FREQ) + align_shift(ptr) +
    temperature_shift(ptr)`, drawn only when weight > 0
    (`rn2(totalweight) < weight`); `align_shift` is 0 unless the level /
    dungeon has an AM_* alignment (the Dungeons of Doom is AM_NONE), so
    a common monster keeps exactly its G_FREQ.  Nothing selected ->
    NULL (makemon.c 1724-1729).
  - `uncommon(mndx)` = G_NOGEN|G_UNIQ, or the G_GONE mvitals bits, or
    (outside Gehennom) G_HELL (1592-1603).
  - `init_mongen_order` sorts ONLY the first SPECIAL_PM entries
    (`qsort(..., SPECIAL_PM, ...)`, 1824) by `difficulty | mlet << 8`,
    which is why a class's rows are contiguous and mkclass can stop at
    the first class mismatch; `mclass_maxf[]` is the per-mlet max of
    `geno & G_FREQ` (1818-1819) and 0 for a class with no frequency at
    all (then mkclass uses k = 1, 1948-1949).
  - `mkclass_aligned`'s alignment filter is a **sgn()** comparison
    (1926-1927), so A_LAWFUL also rejects a neutral row; G_NOGEN rows
    are always rejected (`gn_mask = G_NOGEN|G_UNIQ`, 1933-1938), which
    is why S_HUMAN + A_LAWFUL answers NULL (no generatable lawful
    human exists).  `S_MIMIC_DEF` (60) is < MAXMCLASSES (61) but no row
    carries it -> impossible() + NULL.
  - `makemon`'s **order** is the load-bearing part: (0,0) ->
    `makemon_rnd_goodpos`; x,y == the hero and !in_mklev ->
    `enexto_core` near the hero; `isok()`; occupied square ->
    NULL unless MM_ADJACENTOK (then `enexto_core`); G_GENOD -> NULL;
    then `propagate` (birth count / G_EXTINCT), struct init,
    `MM_ASLEEP` (msleeping = 1), place_monster, and
    `mpeaceful = MM_ANGRY ? FALSE : peace_minded(ptr)`.  Explicit
    coordinates get NO goodpos() check (that is how special levels put
    a monster inside a wall).
  - `goodpos` rejects the hero's square unless GP_ALLOW_U (107-112)
    and an occupied square under GP_AVOID_MONPOS (114-115), which
    makemon always sets.
  - `newmonhp`: golem -> `golemhp`; rider -> d(10,8); mlevel > 49 ->
    `2*(mlevel-6)` and `m_lev = mhp/4`; adult dragon; `m_lev == 0` ->
    `rnd(4)` with basehp 1; else `d(m_lev,8)` (x3 for a home elemental).
    The "all ones" boost fires only when `mhpmax == basehp` -> the
    floor is 2 hp for a level-0/1 monster, never 1.
  - `adj_lev` = `mlevel + (depth - mlevel)/5` (or -1 when the species
    is deeper than the level) `+ (u.ulevel - mlevel)/4`, clamped to
    `0..min(3*mlevel/2, 49)`; the Wizard of Yendor instead gets
    `mlevel + died` (capped 49).
  - `mbirth_limit`: nazgul 9, erinys 3, else MAXMONNO = 120
    (global.h 423).
  - `peace_minded` order: always_peaceful TRUE, always_hostile FALSE,
    MS_LEADER/MS_GUARDIAN TRUE, MS_NEMESIS FALSE, erinys, race_*,
    then the alignment SIGN, then the Amulet, then minions; only the
    final co-aligned branch rolls (`!!rn2(16 + record) &&
    !!rn2(2 + abs(mal))`).
  - `set_malign` order: MS_LEADER -20; A_NONE 0/20; always_peaceful
    `-3*max(5,|mal|)` (renegade +); always_hostile coaligned 0 else
    `max(5,|mal|)`; coaligned peaceful `-3*max(3,|mal|)` (renegade
    `max(3,|mal|)`); else `abs(mal)`.
  - `mongets` returns NULL when `mpickobj` merged the object away
    (2224-2227 / steal.c 680); the *pre-existing* stack survives a
    merge in both `add_to_minv` and `merged`, and `merged` re-weighs
    COIN_CLASS (invent.c 838-839).  `mkmonmoney` skips amount <= 0.
  - `fill_ordinary_room`'s monster roll is
    `(u.uhave.amulet || !rn2(3)) && somexyspace(croom, &pos)` with
    `MM_NOGRP` (mklev.c 974-975) -- one room in three, not one *level*
    in three.
* ISAAC-64 facts (all pinned in test_isaac64.py):
  - `ISAAC64_SZ` = 256 (1<<8), `ISAAC64_SZ_LOG` = 8, `ISAAC64_SEED_SZ_MAX`
    = 256<<3 = 2048 (include/isaac64.h 7-9).  `ISAAC64_MASK`
    (isaac64.c 17) = 0xFFFFFFFFFFFFFFFF.
  - `isaac64_init()` zeroes a/b/c, clears r[] and calls `isaac64_reseed()`.
    `isaac64_reseed()`: clamps _nseed to SEED_SZ_MAX, walks
    `_nseed>>3` full 8-byte words (each XOR-ed into r[i] as a little-endian
    uint64_t: seed[i<<3]<<0 ... seed[i<<3|7]<<56); a trailing partial
    byte tail is folded via `ri = seed[0]; for(j=1;j<_nseed;j++) ri |= seed[j]<<(j<<3)`
    (so an odd-length tail is a 3-byte little-endian tail for b"abc").
    Then all-`0x9E3779B97F4A7C13` x[8], 4 mixes, add r[], mix again into m[]
    (2 passes over the r[]-added x), then `isaac64_update(_ctx)`.
  - `isaac64_update()` resets b = b+(++c), walks ISAAC64_SZ/2 (128)
    indices in pairs (the `++i` pattern, 4 inlined updates per loop
    body), sets `_ctx->n = ISAAC64_SZ` (256) at the end.
  - `isaac64_next_uint64()`: `if(!_ctx->n) isaac64_update(_ctx);` then
    returns `_ctx->r[--_ctx->n]` -- the first draw of a block is r[255],
    the 256th is r[0], and the next draw rolls a fresh block.
  - `isaac64_next_uint()`: do-loop, `r = next_uint64(); v = r % n; d = r - v;`
    `while(((d+n-1)&MASK)<d);` -- this only triggers when the 64-bit-wrapped
    `d+n-1` ends up smaller than d, i.e. only for n very close to 2**64.
    Small n never rejects.  `isaac64_next_uint()` requires 0 < n < 2**64
    (isaac64.h); the port raises ValueError for n=0.
  - `isaac64_init()`/`reseed()` are interchangeable on a *fresh* ctx (both
    recompute from the seed), but `reseed()` on an *existing* ctx mixes
    the new seed into the current state -- the sequence changes.
  - The port's `next_uint64()` masked fields (_a, _b, _c, _m, _r) stay in
    [0, MASK]; the C code relies on uint64_t wraparound, not on MASK.
  - No golden vectors are published in the tree; test_isaac64.py pins
    structural properties only (determinism, range, seed sensitivity,
    block structure, rejection logic).  A golden-sequence test should
    be added if a compiled C original can be produced.

* RNG (`src/rnd.c`) facts, all pinned in `test_rnd.py` (see
  `SESSIONLOG_test_rnd.md`):
  - `rnl(x)` reads the GLOBAL `Luck`.  `if (x <= 15)` scales it to
    `(abs(L)+1)/3 * sgn(L)` (11..13 -> 4, 8..10 -> 3, 5..7 -> 2,
    2..4 -> 1, -1..1 -> 0); `x > 15` uses the raw `Luck` with **no**
    division.  The boundary is inclusive at 15.
  - the shift gate is `if (adjustment && rn2(37 + abs(adjustment)))`, so
    a 0 draw means "keep the raw roll" (the common case, not an
    escape) and a zero adjustment costs NO second draw.  Result is
    clamped to `0 .. x-1`.
  - `rne(x)`: `utmp = (u.ulevel < 15) ? 5 : u.ulevel / 3` (the two arms
    meet at 15..17), `tmp = 1; while (tmp < utmp && !rn2(x)) tmp++`, so
    the answer is in `1..utmp` and costs exactly `result - 1` draws.
  - `rnz(i)`: `tmp = 1000 + rn2(1000); tmp *= rne(4); if (rn2(2))
    x = x*tmp/1000; else x = x*1000/tmp;` -- the two arms are NOT
    mirror images; only `tmp == 1000` makes x a fixed point, so
    `rnz(700)` is 1399 one way and 350 the other at tmp 1999.
  - `d(n,x)` is `tmp = n; while (n--) tmp += RND(x);`, i.e. the base is
    `n`, the answer is in `n..n*x`, and `d(0, x) == 0` with no draw
    (the only illegal zero-x case is `x == 0 && n != 0`).
  - `rnd(x) = RND(x) + 1`; `rnd_on_display_rng(x) =
    rn2_on_display_rng(x) + 1` (the port does not expose the latter).
  - C's bad-argument arm (`x <= 0` for rn2/rnd, the d guard) is
    `impossible()` + a replacement return -- 0 for `rn2`, 1 for `rnd`,
    1 for `d` -- compiled in whenever
    `NH_DEVEL_STATUS != NH_STATUS_RELEASED`.  A port raising
    ValueError is stricter, not different-in-spirit; say so instead of
    calling C the same.
  - the two streams are two isaac64 contexts, `rnglist[CORE]` and
    `rnglist[DISP]` (24-29), each seeded by its own `init_random`
    (options.c 7182-7183): separate STATE.  C does not promise
    different sequences, it just gets them from two
    `sys_random_seed()` values.
  - `shuffle_int_array` (298-310) is Fisher-Yates with an early
    `continue` when `iswap == i`: the swap is skipped, the draw is not.

* Monster-attacks-hero (mhitu) facts (all now pinned in
  `test_mhitu.py`):
  - the to-hit block (mhitu.c 708-718) is
    `tmp = AC_VALUE(u.uac) + 10; tmp += mtmp->m_lev;` plus `+4` while
    `gm.multi < 0`, `-2` for an unseen invisible hero / a blind
    attacker, `-2` for a trapped attacker, then `if (tmp <= 0) tmp = 1`.
    `u.uac` is the COMPUTED AC (find_ac), not `mons[].ac`.
  - `AC_VALUE(AC) = (AC) >= 0 ? (AC) : -rnd(-(AC))` (hack.h 1555): a
    non-negative AC costs no draw, a negative one draws `rnd(|AC|)`
    *before* the hit roll.
  - the attack lands when `tmp > (j = rnd(20 + i))` (806 melee / 848
    engulf / 912 weapon; `i` is the attack index), so a roll of exactly
    `tmp` is the "just misses" case passed to `missmu`.  Note the
    roll grows with the attack index: `rnd(21)` for the second attack.
  - `hitmu`'s order (1144-1267): base `d(damn,damd)` -> a SECOND full
    `d(damn,damd)` for `is_undead() || is_vampshifter()` at
    `midnight()` (added into the same figure) -> `mhitm_adtyping` ->
    `mhitm_knockback` -> `u.uac < 0` reduction -> `mdamageu` ->
    `passiveum` (`!Upolyd` returns before any draw).
  - **`mhitm_knockback` draws unconditionally**: `knockdistance =
    rn2(3) ? 1 : 2` is a declaration initializer (uhitm.c 5258) and
    `rn2(6)` follows at 5269, so a C-faithful hit costs two extra
    values before anything else.  pyhack does not model knockback, so
    the mhitu presets stop after the damage roll.
  - `midnight()` is `getlt()->tm_hour == 0` (calendar.c 222-226);
    `night()` is `hour < 6 || hour > 21`.
  - poison (`AD_DRST`/`AD_DRDX`/`AD_DRCO`) is mhitm_ad_drst: a `!rn2(8)`
    gate, then `poisoned(buf, <attr>, <species>, 30, FALSE)`.
    `poisoned()` (attrib.c 317) has NO duration: `i = rn2(fatal)`, so
    1-in-30 is the "deadly" branch (`uhp <= 6 + 4d6` -> death),
    24-in-30 is `rn1(10,6)` hp damage and 5-in-30 is `d(2,2)` attribute
    loss.  pyhack's timered `Monster.poisoned` is a port invention.
  - `getmattk` substitutes the attack at `indx` when `indx > 0 &&
    prev_result[indx-1] > M_ATTK_MISS` (any nonzero result, i.e. the
    previous attack hit) and the adtyp is AD_DISE/AD_PEST/AD_FAMN *and*
    equals the previous slot's adtyp -> AD_STUN in a COPY of the attack
    (`alt_attk_buf`), never in `mons[]`.  AD_DREN scales by `u.uen` and
    the SEDUCE=0 option rewrites AD_SSEX -- both need the hero/monster.
  - `u_slip_free` (1047-1085): `AT_ENGL` returns FALSE first (grease
    never stops being swallowed); then `obj = uarmc ? uarmc : uarm`,
    else `uarmu`, and `AD_DRIN` OVERRIDES that with `uarmh`.  Protection
    needs `greased || otyp == OILSKIN_CLOAK` and `(!cursed || rn2(3))`;
    the grease roll is `if (obj->greased && !rn2(2))` -> "The grease
    wears off." + `greased = 0`.  The noun is `xname` only when greased
    or `oc_name_known`, else `cloak_simple_name`.
  - `magic_negation` (1089-1137): `mc` = MAX (not sum) of the worn
    `W_ARMOR` slots' `a_can`; extrinsic Protection adds 2 for an amulet
    of guarding / 1 otherwise and the result caps at 3; with no
    extrinsic Protection an intrinsic source (HProtection + u.ublessed,
    uspellprot) floors it at 1, and nothing worn is 0.  Its caller
    `mhitm_mgc_atk_negated` is `negated = !(rn2(10) >= 3 * armpro)`.
  - `explmu` (1589-1664): `tmp = d(damn,damd)` is both the power and
    the blindness duration; the AD_BLND arm is
    `if (mon_visible(mtmp) || (rnd(tmp /= 2) > u.ulevel))` (so a
    visible exploder costs no draw) then `make_blinded(tmp, FALSE)`;
    AD_COLD/FIRE/ELEC go through `mon_explodes`, everything else just
    `mondead()`s (an AD_BLND exploder takes no self-damage in C).
  - `could_seduce` answers 0/1/2: animals never; the attacker must be
    S_NYMPH or the amorous demon with an AD_SEDU/AD_SSEX/AD_SITM attack;
    then `genagr == 1 - gendef` -> 1, else 2 for a nymph (0 otherwise).
    So a female hero/nymph target flips 1 to 2 -- gender, not just
    species, decides.
  - species rows used by the suite: goblin `LVL(0, 6, 10, 0, -3)`
    AT_WEAP/AD_PHYS 1d4 (monsters.h 727); centipede `LVL(2, 4, 3, 0, 0)`
    AT_BITE/AD_DRST 1d3 (948); yellow light `LVL(3, 15, 0, 0, 0)`
    AT_EXPL/AD_BLND 10d20 (1169); zruty `LVL(9, 8, 3, 0, 0)`
    3d4/3d4/3d6 (1195); wraith `LVL(6, 12, 4, 15, -6)` AT_TUCH/AD_DRLI
    1d6 with M2_UNDEAD (2336); wood nymph S_NYMPH/M2_FEMALE with
    AT_CLAW AD_SITM then AT_CLAW AD_SEDU (702).
  - `ARMOR(name,desc,kn,mgc,blk,power,prob,delay,wt,cost,ac,can,sub,
    metal,c,sn)` (objects.h 422-442): a_ac is `10 - ac` and a_can is
    `can`.  Values: plate 7/2, chain 5/1, leather armor 2/1, leather
    jacket 1/0, elven cloak 1/1, oilskin cloak 1/2, helmet 1/0, small
    shield 1/0, leather gloves 1/0, low boots 1/0.  find_ac also
    subtracts a worn RIN_PROTECTION's `spe` and 2 for an amulet of
    guarding.

* Monster-table facts (all now pinned in `test_monst.py`, see
  `SESSIONLOG_test_monst.md`):
  - **`NUMMONS` is 383 in the DEFAULT build of this tree, and every
    `PM_*` value hangs off that.**  `include/monsters.h` has 394 `MON()`
    rows; 11 of them are not compiled in: `CHARON` is never defined
    anywhere (so "Cerberus" 311-321 and "Charon" 2870-2882 drop out),
    and nine rows sit in `#if 0` blocks -- beholder (367-377), baby
    shimmering dragon (1365-1375), shimmering dragon (1466-1482),
    vorpal jabberwock (1815-1825), vampire mage (2301-2312),
    Earendil + Elwing (3491-3514), Goblin King (3657-3668), High-elf
    (3800-3810).  `MAIL_STRUCTURES` IS always defined (global.h 438),
    so "mail daemon" (3176-3186) stays.  Walking the `defsym.h` class
    runs with those exclusions gives the anchors: giant ant 0,
    cockatrice 10, goblin 70, bat 126, baby gray dragon 133,
    gray dragon 143, yellow dragon 152, skeleton 248, ghost 287,
    water demon 289, mail daemon 314, djinni 315, long worm tail 330
    (= `SPECIAL_PM`), archeologist 331, apprentice 382.
  - the ten ADULT dragons are one contiguous run (gray, gold, silver,
    red, white, orange, black, blue, green, yellow) and the shimmering
    dragon is `#if 0` in BOTH `monsters.h` 1466-1482 and `objects.h`
    536-539 -- that is what makes `defended()`'s
    `GRAY_DRAGON_SCALES + (mndx - PM_GRAY_DRAGON)` (mondata.c 111)
    line up, and `objects.h` 493-495 says the armour order mirrors
    monst.c on purpose.
  - **`M1_NOLIMBS` is `0x6000` = `M1_NOHANDS|0x4000`** (monflag.h
    97-99), NOT `M1_NOEYES|M1_NOHANDS` (`0x3000`): a limbless monster
    still has eyes (the garter snake row spells out NOLIMBS and has no
    NOEYES).  The masks that *are* exact sums: `M1_OMNIVORE` =
    `M1_CARNIVORE|M1_HERBIVORE` (116), `M3_COVETOUS` =
    `M3_WANTSALL` (164/168), `M3_WAITMASK` =
    `M3_WAITFORU|M3_CLOSE` (169).  `M1_FLY` is 1 (85); `G_GENO` 0x20,
    `G_NOCORPSE` 0x10, `G_SGROUP` 0x80, `G_NOGEN` 0x200, `G_UNIQ`
    0x1000 (194-201).
  - **exactly three rows have no attacks at all** (six `NO_ATTK`):
    shrieker 1660, mail daemon 3177, long worm tail 3330.  An
    `AT_NONE` slot with a real adtyp is a normal *passive* (floating
    eye `AT_NONE/AD_PLYS 0,70`; blue jelly `AD_COLD`; spotted jelly
    `AD_ACID`; gelatinous cube's second slot `AD_PLYS`; fire
    elemental's second slot `AD_FIRE`).
  - `struct attack` is four `uchar`s (permonst.h 40-43), so table
    `aatyp` is 0..255 (`AT_WEAP` 254, `AT_MAGC` 255) and table `adtyp`
    is 0..253 (`AD_CURS`, monattk.h 92); `AT_ANY`/`AD_ANY` are -1 and
    only ever used as wildcard arguments.  `DISTANCE_ATTK_TYPE(atyp)`
    (monattk.h 31-34) = `AT_SPIT || AT_BREA || AT_MAGC || AT_GAZE`.
  - the accessors mirror C macros, not functions: `monsndx(ptr) ==
    ptr->pmidx` (mondata.h 10), `is_golem` = `mlet == S_GOLEM` (108),
    `monsym(ptr)` = `def_monsyms[(int) ptr->mlet].sym` (267) -- the
    `defch` helper -- and `pmname(ptr, g)` (264-265) answers
    `pmnames[g]` only for a non-NULL MALE/FEMALE slot, else
    `pmnames[NEUTRAL]`; NEUTRAL is 2 because
    `enum mgender { MALE, FEMALE, NEUTRAL }` (monflag.h 214), and a
    `NAM()` row (monst.c 32) leaves the first two slots NULL.
  - C has **no `is_dragon()`**; the species ranges are spelled out
    inline (`PM_GRAY_DRAGON..PM_YELLOW_DRAGON` in `defended()` and in
    `makemon.c` 998/1032 for `adj_lev`).  Colour column: `CLR_BROWN` 3,
    `CLR_GRAY` 7 (color.h 17/21).  `WT_ETHEREAL` is 0 (weight.h 10).
* Object-table initialization facts (`test_o_init.py`, all pinned in
  `SESSIONLOG_test_o_init.md`):
  - **22 real gems** in this tree (`objects.h` 1526-1569,
    `MARKER(LAST_REAL_GEM, JADE)` 1571), and `setgemprobs` keeps a
    *constant budget of 171*: it zeroes the first `9 - lev/3` rows
    (`j < 9 - lev/3`, so `j` is at least 0 and at most 9) and gives the
    rest `(171 + k) / (LAST_REAL_GEM + 1 - first)`.  Per-gem probability
    therefore *rises* with depth: 13/14 at lev 0 (divisor 13),
    7/8 at lev >= 27 (divisor 22).  `lev` is `ledger_no()` clamped to
    `maxledgerno()` (58-60), which never matters above lev 27.
  - `randomize_gem_colors` (84-109) is three independent rolls in the
    order turquoise `rn2(2)`, aquamarine `rn2(2)`, fluorite `rn2(4)`;
    `COPY_OBJ_DESCR` copies `oc_descr_idx` **and** `oc_color` together.
    Fluorite: 0 = keeps "violet", 1 = sapphire (blue), 2 = diamond
    (white), 3 = emerald (green).
  - `init_objects` (150-235): `oc_name_idx = oc_descr_idx = i` for every
    row, then a walk from `first = MAXOCLASSES` (18) sets
    `bases[oclass]`, running `setgemprobs(NULL)` + `randomize_gem_colors`
    when it reaches GEM_CLASS; `bases[MAXOCLASSES] = bases[MAXOCLASSES+1]
    = NUM_OBJECTS`; then a **downward** gap-fill loop copies
    `bases[last+1]` into any empty `bases[last]`, which is why
    `bases[ILLOBJ_CLASS] == bases[WEAPON_CLASS] == FIRST_OBJECT (18)` --
    the ILLOBJ range is EMPTY and its probability total is 0 (the walk
    never visits the generics or the real strange object at 0).
    `init_oclass_probs` exempts ILLOBJ from its `impossible()` repair.
    Two more steps: the `oc_name_known` repair (211-225) forces
    `oc_name_known = 0` for every row that HAS a description and `1` for
    every row without one (so a described potion like water is never
    pre-known, whatever its `kn` bit says), and the last line is
    `objects[WAN_NOTHING].oc_dir = rn2(2) ? NODIR : IMMEDIATE`.
  - `shuffle(o_low, o_high, domaterial)` (112-148) returns without
    drawing when fewer than 2 rows are unknown; otherwise for each
    unknown `j` it draws `i = j + rn2(o_high - j + 1)` and retries only
    while `i` is *known* (so `i` may be < j), swapping `oc_descr_idx`,
    `oc_tough`, `oc_color` and, when `domaterial`, `oc_material`.
    `shuffle_all` does the whole classes AMULET/POTION/RING/SCROLL/
    SPBOOK/WAND/VENOM with domaterial TRUE, then the four ARMOR
    sub-ranges (HELMET, LEATHER_GLOVES, CLOAK_OF_PROTECTION,
    SPEED_BOOTS) with domaterial FALSE.
  - `obj_shuffle_range(otyp, &lo, &hi)` (268-318): the default answer is
    `(otyp, otyp)`; ARMOR has four literal sub-ranges; POTION is
    `bases[POTION] .. POT_WATER - 1` with **no** magic scan (water is
    the last potion, `objects.h` 1177, so the non-magic potions --
    sickness, fruit juice, acid, oil -- are inside the range);
    AMULET/SCROLL/SPBOOK scan forward to the first
    `oc_unique || !oc_magic` row; RING/WAND/VENOM are whole classes.
    The scan's stop row matters: amulets stop at the *fake* Amulet of
    Yendor (deliberately non-magic and placed before the real one,
    `objects.h` 861-869), spellbooks at blank paper (1425; the novel and
    the Book of the Dead come after), scrolls at `SCR_MAIL` (1263).
  - `discover_object(oindx, mark_as_known, mark_as_encountered,
    credit_hero)` (453-494) rejects `oindx < FIRST_OBJECT` (18) and then
    enters ONE block if *either* flag would change something -- and that
    block owns the flat `disco[]` insert (472-475), so an
    **encounter-only** discovery still takes the first free slot of its
    class's range; only `oc_name_known` is skipped.  `observe_object`
    (441-451) is `dknown = 1` + `discover_object(x, FALSE, TRUE, FALSE)`
    and also refuses to run while `Hallucination`.
  - `undiscover_object` (497-523) only acts when the type is *neither*
    known nor encountered; it finds the slot, shifts the rest of the
    class forward one and zeroes the last.
  - `interesting_to_discover(i)` = `oc_uname || ((oc_name_known ||
    oc_encountered) && OBJ_DESCR)` -- so a pre-known *undescribed* row
    (any weapon, boulder, statue, rock) is NOT interesting.
  - the port's flat `typename()` is a simplification of C's
    `obj_typename` (objnam.c 201-293), which *layers*
    `"potion of healing called slime (purple-red)"`; the port keeps just
    the most specific label (description < real name < "called" name).
  - **`objects.h` rows and `objects[]` slots are not the same table.**
    `OBJ_NAME`/`OBJ_DESCR` (objclass.h 190-191) index `obj_descr[]`,
    which is why `shuffle` can give a real scroll one of the 20 extra
    `SC01..SC20` labels (rows with a descr but no name).
  - **The object numbering includes `SCR_MAIL`** (settled and pinned in
    `test_objects.py`, see `SESSIONLOG_test_objects.md`).  C's scroll
    class is 43 rows (21 magic + 20 extra labels + mail + blank paper)
    because `MAIL_STRUCTURES` is unconditional (global.h 438), so
    `SCR_MAIL` 364, `SCR_BLANK_PAPER` 365, `SPE_DIG` 366,
    `SPE_BLANK_PAPER` (LAST_SPELL) 407, `WAN_LIGHT` 410, `GOLD_PIECE`
    438, `FIRST_REAL_GEM` 439, `LAST_REAL_GEM` 460, `LAST_GLASS_GEM`
    469, `ROCK` 474, `BOULDER` 475 and `NUM_OBJECTS` **481**.  The port's
    table had been one row short of that everywhere from blank paper on
    (364/365/406/480); `tests/test_objects.py` now pins the C values, so
    a still-short `core/objects.py` fails there on purpose.  The
    `test_o_init` scroll shuffle range is unaffected in *value* (C's
    `SCR_MAIL - 1` = `SC20` = 363 either way).

* Object-table facts (`test_objects.py`, all pinned there -- see
  `SESSIONLOG_test_objects.md`):
  - **`BITS`' argument order is `(nmkn, mrg, uskn, ctnr, mgc, chrg,
    uniq, nwsh, big, tuf, dir, sub, mtrl)`** (objects.h 42-43): `uniq`
    is the 7th and `nwsh` the 8th, so `GENERIC`'s
    `BITS(0,0,0,0,0,0,0,1,...)` makes the 17 class dummies *nowish*,
    never *unique*.  The OBJECT() struct-init order after `bits` is
    `prp, class, dly, color, prob, wt, cost, sdam, ldam, oc1, oc2,
    nut` (objclass.h 47-112 spells the bitfield order out).
  - row counts per class in this tree: weapons 18-88 (71), armour
    89-172 (84 = 12 helms + 10 dragon mails + 10 dragon scales + 15
    suits + 2 shirts + 12 cloaks + 9 shields + 4 gloves + 10 boots;
    the shimmering mail/scales are `#if 0`, 509-512/536-539), rings
    173-200 (28), amulets 201-213 (13), tools 214-263 (50), food
    264-296 (33), potions 297-322 (26), scrolls 323-365 (43),
    SPBOOK class 366-409 (44: 41 `SPELL` rows + blank paper + novel +
    Book of the Dead), wands 410-437 (25 + the 3 description-only
    `WAN1..WAN3`), coin 438, gems 439-469 (22 real 439-460 + 9 glass
    461-469), gray stones 470-474 (luckstone, loadstone, touchstone,
    flint, rock -- the `ROCK(...)` macro rows are still `GEM_CLASS`),
    boulder 475, statue 476, heavy iron ball 477, iron chain 478,
    blinding/acid venom 479-480.  `NUM_OBJECTS` 481.
  - `objects[]` is `NUM_OBJECTS + 1` long (objclass.h 187) only
    because objects.h 1645-1649 appends a nameless "deadly Array
    Terminator" fencepost in the INIT/DESCR passes; it must NOT become
    a table row.
  - `init_objects`'s `bases[]`: the class walk starts at
    `first = MAXOCLASSES` so `bases[ILLOBJ_CLASS]` is only ever filled
    by the downward gap-fill, i.e. `bases[ILLOBJ] == bases[WEAPON] ==
    FIRST_OBJECT == 18` and the ILLOBJ range is EMPTY (18..17);
    `bases[RANDOM_CLASS]` is 18 too.  `bases[MAXOCLASSES] =
    bases[MAXOCLASSES+1] = NUM_OBJECTS` (202).  `ROCK_CLASS` starts at
    the BOULDER, not at the gray stones.
  - derived constants (objclass.h 179-185): `NUM_REAL_GEMS` 22,
    `NUM_GLASS_GEMS` 9, `MAXSPELL` 42 (LAST_SPELL 407 - FIRST_SPELL
    366 + 1), amulets 13.
  - `class_sym`/`DEF_OC_SYMS` comes from defsym.h 466-484: the table
    starts at index 1 (ILLOBJ `]`), index 0 is the RANDOM placeholder
    `{'\0', "", ""}` (drawing.c 25); COIN's defchar name is
    `GOLD_SYM` (`OBJCLASS2`, defsym.h 446-448/479) -- there is no
    `COIN_SYM`.  `MAXOCLASSES` 18.
  - the SPBOOK "LEATHER pages" detail: `#define PAPER LEATHER`
    (objects.h 1292) covers exactly `SPE_DIG` and `SPE_MAGIC_MISSILE`
    (the `#undef` is at 1299), every later book is PAPER 5.
  - the `SC01..SC20` extra labels are `magic` with `prob 0` and no
    name, which is why `obj_shuffle_range`'s "first non-magic scroll"
    scan runs over them and stops at `SCR_MAIL`; blank paper is
    non-magic with prob 28 / cost 60.
  - material enum (objclass.h 12-35): PAPER 5, LEATHER 7, WOOD 8,
    BONE 9, DRAGON_HIDE 10, IRON 11, METAL 12, COPPER 13, SILVER 14,
    GOLD 15, PLATINUM 16, MITHRIL 17, PLASTIC 18, GLASS 19, GEMSTONE
    20, MINERAL 21; armour categories ARM_SUIT 0 .. ARM_SHIRT 6.

* Pickup facts (all now pinned in `test_pickup.py`, see
  `SESSIONLOG_test_pickup.md`):
  - **C never prints "You pick up the X."**  `pickup_object` ends in
    `pickup_prinv(obj, count, "lifting")` -> `prinv` -> `xprname`
    (pickup.c 1883-1887, invent.c 2915-2995), i.e. the *inventory*
    form `"a - a dagger"` plus `" (N in total)."` when the count lifted
    is smaller than the stack it merged into.  The empty-floor line is
    `There("is nothing here to pick up.")` (hack.c 3845).  pyhack's
    "You pick up the X." / "You see nothing here to pick up." are port
    renderings pinned by three suites (`test_pickup.py`,
    `test_step.py::test_step_pickup_command`, `test_shop.py:942`), so
    treat them as a global decision, not a per-file fix.
  - `core.pickup` is NOT "the pickobj subset" as ARCHITECTURE.md says:
    C's function is `pick_obj` (pickup.c 1901) and it is only the tail
    of the path (extract + shop bill + `addinv`).  The port
    reimplements `pickup()`'s chain-head selection plus
    `pickup_object()`'s happy path.
  - floor pile order is **newest on top** (`place_object` inserts at
    the head, mkobj.c 2360-2364), except that a non-boulder is threaded
    *after* the last consecutive boulder (2351-2359) so the map can draw
    the boulder; `pickup()` walks from that head (pickup.c 742-747).
  - `pick_obj` owns the shop billing (1905-1938): `robshop =
    !u.uswallow && otmp != uball && costly_spot(ox, oy)`, then
    `addtobill(otmp, TRUE, FALSE, FALSE)` **before** `addinv` (so the
    merge sees `unpaid`) and `remote_burglary` **after**; a port whose
    `_shop_billing` is unwired diverges here.
  - pickup's merge direction: `addinv_core0` walks with
    `merged(&otmp, &obj)` -- `otmp` is the *carried* stack, `obj` the
    newcomer -- so the carried stack survives, the newcomer is
    `obfree`'d, the survivor is re-weighed and `assigninvlet` is
    skipped (letter + `gl.lastinvnr` unchanged).  `pick_obj` returns
    that survivor, which is what the message names.
  - `pickup_object` calls `observe_object(obj)` whenever `!Blind`
    (1821-1822): picking an object up reveals it (`dknown`).
  - the refusals live in `carry_count` / `lift_object`
    (pickup.c 1573-1805), and `pickup()` returns `n_tried > 0` (909) --
    "tried and failed" costs a turn, a `pickup_checks` refusal does
    not.
  - C's first inventory letter for a fresh hero is still 'a':
    `assigninvlet` starts at `gl.lastinvnr + 1` with `gl.lastinvnr
    == 51` (u_init.c 1375) and wraps past `invlet_basic` 52 to -1 then
    0 (invent.c 721-731).

* **goodpos / enexto / onscary facts** (`src/teleport.c`,
  `src/monmove.c`; all pinned in `test_place.py`, see
  `SESSIONLOG_test_place.md`):
  - `goodpos()` (teleport.c 85-185) has a fixed gate ORDER: `isok`
    98-99 -> hero's square 107-112 -> `MON_AT && GP_AVOID_MONPOS`
    114-115 -> the per-monster block 117-171 (pool 134-147, eel 148-149,
    lava 150-162, `passes_walls && may_passwall` 163-164, `amorphous &&
    closed_door` 165-166, `checkscary && onscary` 167-170) ->
    `accessible` 172-176 -> boulder 177-179 -> exclusion zone 181-182.
    The two "return TRUE" arms (163-166) come **before** the
    accessible() test, so a wall-walker may stand in rock and a jelly in
    a closed doorway.  "A wall is never good" is therefore false as
    stated.
  - **`mdat == NULL` does not mean the same thing everywhere**:
    `goodpos` reads it as "is this square good for an *object*?" (79-80,
    the whole `if (mtmp)` block is skipped), while `enexto_core`
    **replaces** a NULL type with `&mons[u.umonster]`, the hero's own
    species (234-238).  Do not write a test that assumes they agree in
    general -- they agree only on plain floor.
  - a pool square is a *return*, not a fall-through: the non-hero arm is
    `is_swimmer(mdat) || (!Is_waterlevel && !is_waterwall &&
    m_in_air(mtmp))`, and `m_in_air` (mon.c 2135-2141) is flyer ||
    floater (S_EYE / S_LIGHT) || clinger under a ceiling -- monsters do
    **not** levitate in this formula.  Lava is a separate branch (150-162)
    whose first case is the floating eye refusing unconditionally.
  - `accessible()` is `ACCESSIBLE(typ) && !closed_door()` (monmove.c
    2189-2196) and `closed_door()` is exactly
    `IS_DOOR && (doormask & (D_LOCKED | D_CLOSED))` (2183-2187).
    `D_TRAPPED` is *not* a closed-door bit, so a trapped-but-open door
    is accessible in C -- `Tile.is_door_open()` in `core/types.py`
    rejects TRAPPED too, which is a known divergence if `goodpos` uses
    it.
  - **`isok()` is `x >= 1`** (cmd.c 4334-4338): C reserves column 0 for
    the border (that is also why `collect_coords` starts at
    `max(lox, 1)`, teleport.c 679).  pyhack maps are plain grids, so
    (0, y) is ordinary here; do not "fix" `enexto` to refuse x == 0.
  - `enexto()` 195-203 and `enexto_gpflags()` 205-214 each run
    `enexto_core` **twice** -- first with GP_CHECKSCARY, then without,
    joined by `||`.
  - **this tree `#define NEW_ENEXTO`** (teleport.c 7), so the live
    `enexto_core` is the `collect_coords` one at 218-276; the
    MAX_GOOD ring scan at 280-376 is the dead `#else` branch.  Both
    versions start at ring 1 and never consider the origin, but only the
    new one's "gather, then take the first good spot" shape explains the
    draw order (`collect_coords` 578-713: expanding rings, each ring
    shuffled as it closes, 697-709; `CC_INCL_CENTER` 597 is what would
    add `<cx,cy>`).  `enexto_core`'s whole-map sweep re-collects and
    **skips the first `nearcandyct` entries** (260-264) rather than
    remembering them.
  - on an all-floor map `enexto` therefore answers distmin 1
    (`max(|dx|,|dy|) == 1`), never the origin -- assert that, not
    `|dx| <= 1 and |dy| <= 1`, which the origin would satisfy.
  - `onscary()` (monmove.c 241-303) can be TRUE: an altar square for a
    vampire/`is_vampshifter` (274-276) and a scroll of scare monster on
    the floor for anyone fear-capable (280-281); `<0,0>` is the
    "auditory scare" flag that short-circuits to TRUE (246-247, 270-271).
    The final arm is `sengr_at("Elbereth", ...)` AND not (shopkeeper /
    vault guard / can't see / peaceful / minotaur / Inhell /
    In_endgame) AND (the hero is on the square or displaced onto it or
    the engraving guards objects) -- so "onscary never scares" is a port
    stub, not a C rule.
  - makemon's own `gpflags` are `MM_IGNOREWATER? | GP_CHECKSCARY |
    GP_AVOID_MONPOS` (makemon.c 1162-1163), and
    `makemon_rnd_goodpos` re-adds `GP_AVOID_MONPOS` (1085) -- it is a
    GP_ bit that a makemon caller passes through, which is why the MM_
    and GP_ bits share one 25-bit space (hack.h 1162-1192).

* Quaff / potion facts (`test_potions.py`, all pinned there -- see
  `SESSIONLOG_test_potions.md`):
  - the path is `dodrink` (potion.c 525) -> `getobj("drink", drink_ok)`
    -> `dopotion` (618) -> `peffects` (1333) -> `useup(otmp)` (639).
    `peffects` is the ONE POT_* dispatcher (1376-1401); the other
    switches over potion types in the file belong to `potionhit`,
    `boh_loss` and the dip arms, not to quaff.
  - `drink_ok` (505-521) allows `oclass == POTION_CLASS` only, so a
    carried non-potion is rejected by getobj's callback check ->
    `silly_thing` -> "That is a silly thing to drink." (invent.c 2071,
    2094-2131; the text is `silly_thing_to`, decl.c 43).  The other
    getobj refusal is "You don't have that object." (invent.c 2059) and
    an empty pack gives "You don't have anything to drink." (1913).
    pyhack renders all of them as "You don't have such a potion."
    (also documented in tests/test_console.py).
  - **`healup(nhp, nxtra, curesick, cureblind)` does not cap at
    `u.uhpmax`**: `u.uhp += nhp; if (u.uhp > u.uhpmax) u.uhp =
    (u.uhpmax += nxtra);` (potion.c 1436-1441).  `nxtra` is the
    permanent max-HP gain, so a healing potion drunk at (or near) full
    health raises the maximum: `peffect_healing` passes
    `!cursed ? 1 : 0` with `nhp = 8 + d(4 + 2*bcsign, 4)` (uncursed
    8 + 4d4 = 12..24), `peffect_extra_healing` 5/2/0 with
    `16 + d(4 + 2*bcsign, 8)`, `peffect_full_healing` `4 + 4*bcsign`
    with 400.  A port that does `hp = min(hp + heal, max_hp)` deletes
    the mechanic.
  - `bcsign(otmp) = !!blessed - !!cursed` (mkobj.c 1871-1875); every
    BUC-sensitive potion formula in potion.c reads it.  Confusion is
    `rn1(7, 16 - 8*bcsign)` = 16..22 / 8..14 / 24..30 turns; the
    sleeping potion is `rn1(10, 25 - 12*bcsign)` = 25..34 / 13..22 /
    37..46; paralysis the same `rn1(10, 25 - 12*bcsign)`.
  - `make_confused` there is wrapped in `itimeout_incr` (68-71), which
    *adds* to a running timeout and clamps it to `TIMEOUT` -- the
    durations stack, they do not become a boolean.
  - `useup` of a `quan == 1` object is `useupall` = `setnotworn` +
    `freeinv` + `obfree` (invent.c 1310-1333): the empty bottle is
    deleted, never dropped on the floor.
  - C's potion class is 26 rows (objects.h 1125-1177) with SEPARATE
    "sleeping" and "sickness" potions and **no** potion of cancellation
    and none of "increase AC", so `PotionType.SLEEPING_SICKNESS` /
    `CANCELLATION` / `INCREASE_AC` are port-only members; the port's
    sleep durations are constants (15 for the potion, 25 for the
    sleeping-gas trap and the wand of sleep) whereas C has four
    unrelated formulas: potion `rn1(10, 25 - 12*bcsign)` (909), gas trap
    `rnd(25)` (trap.c 1578), wand/spell sleep vs. the hero `rnd(50)`
    (zap.c 2878) and vs. a monster `d(1 + spe, 12)` (zap.c 485).

* Temple / priest facts (all pinned in `test_priest.py`, see
  `SESSIONLOG_test_priest.md`):
  - `induced_align(pct)` (dungeon.c 2008-2025) has three arms; the two
    `rn2(100) < pct` gates need a special-level / dungeon
    `flags.align`, which pyhack has nowhere, so the answer is always
    `Align2amask(rn2(3) - 1)` = 1 / 2 / 4 (align.h 50-53: `-1 => 1`,
    `0 => 2`, `A_LAWFUL => 4`).  `Amask2align` masks with `AM_MASK`
    (7) first, so stray high bits (AM_SHRINE 8, AM_SANCTUM 0x10) never
    reach it.
  - `mktemple` (mkroom.c 607-630): `pick_room(TRUE)` -> `rtype = TEMPLE`
    -> `shrine_pos` -> `typ = ALTAR`, `altarmask = induced_align(80)`
    -> `priestini` -> `altarmask |= AM_SHRINE` -> `has_temple = 1`.
    So the shrine mask is one align bit plus AM_SHRINE and **nothing
    else** (AM_SANCTUM is sp_lev's high altar).  `pick_room(TRUE)`
    (219-241) starts at `&svr.rooms[rn2(svn.nroom)]`, walks `nroom`
    slots, and skips `rtype != OROOM` plus either stair -- a doorless
    room is accepted 1 time in 5, but only `mkzoo` (FALSE) /
    `mktemple` (TRUE) call it.
  - `shrine_pos` (578-605) is `lx + (hx-lx)/2` with a `+1` only when
    the delta is ODD **and** `rn2(2)`; `somexyspace` replaces it when
    `roomno != this room` or the terrain is not ROOM/ICE/CLOUD.  An
    even-sized room therefore answers the exact centre with no draw.
  - `priestini` (priest.c 219-276): `si = rn2(N_DIRS)` with `N_DIRS`
    8 (hack.h 655) picks the ring start, the first
    `pm_good_location(px, py, prim)` wins, and only when all eight fail
    does it fall back to the shrine square (`if (i == N_DIRS) px = sx,
    py = sy`).  `pm_good_location` = `is_ok_location(x, y,
    pm_to_humidity(pm))` (sp_lev.c 1310-1314); a plain humanoid's
    humidity is `DRY`, whose only accept arm is `SPACE_POS(typ)` -- so
    STONE/wall fails while an ALTAR (SPACE_POS) would pass.  Explicit
    makemon coordinates get **no** terrain re-check, so the fallback
    priest really stands on its own altar.
  - the `EPRI` fields C fills: `shroom` = `(sroom - svr.rooms) +
    ROOMOFFSET` (3 for the first room), `shralign` =
    `Amask2align(altarmask)`, `shrpos` = the shrine, `shrlevel` =
    the level; then `mpeaceful = 1`, `ispriest = 1`, `isminion = 0`,
    `msleeping = 0`, `set_malign`, `rn1(3, 2)` spellbooks
    (`mkobj(SPBOOK_no_NOVEL, FALSE)` = `rnd_class(bases[SPBOOK_CLASS],
    SPE_BLANK_PAPER)`, mkobj.c 285-287 / objclass.h 152), and a
    `rn2(2)` curse/uncurse of the `W_ARMC` garment depending on
    `p_coaligned`.
  - the MS_PRIEST kit (makemon.c `m_initweap` 263-269, `m_initinv`
    721-727): MACE with `spe = rnd(3)` (cursed 1/2), then
    `rn2(7) ? ROBE : rn2(3) ? CLOAK_OF_PROTECTION :
    CLOAK_OF_MAGIC_RESISTANCE`, SMALL_SHIELD, `mkmonmoney(rn1(10, 20))`
    = 20..29 gold.  Both cleric rows are `MS_PRIEST`, `S_HUMAN` and
    `M2_PEACEFUL`.  m_initinv's generic tail (826-832) can only add a
    scroll/potion/wand (muse.c `rnd_defensive_item` 1222-1270,
    `rnd_misc_item` 2653-2686) and its extra-gold arm needs
    `likes_gold()` = `M2_GREEDY` (mondata.h 143), which a cleric
    lacks.
  - **`set_malign`'s order matters more than its values**: MS_LEADER
    (-20) -> `A_NONE` (0/20) -> `always_peaceful` (`-3*max(5,|mal|)`,
    renegade `+`) -> `always_hostile` -> `coaligned`
    (`-3*max(3,|mal|)`) -> `abs(mal)`.  A priest's `mal` is
    `EPRI->shralign * 5` (2326-2336), and `always_peaceful(ptr)` is
    `mflags2 & M2_PEACEFUL` (mondata.h 117), so a lawful priest is
    **-15** regardless of the hero's alignment -- the always_peaceful
    arm precedes the coaligned one.  The last arm makes a merely
    peaceful, non-co-aligned monster *positive* ("no penalty").
  - `intemple` (priest.c 409-538) starts with
    `if (temple_occupied(u.urooms0)) return;` -- the room string the
    hero had **last** turn, i.e. the caller's guard, not a test of his
    current square.  Tended half: intone line 432-447 (`d(10,500)`
    pacing), pilgrim line 461-465 (`shrined ? "sacred" : "desecrated"`,
    where `shrined = has_shrine(priest)` = ALTAR + AM_SHRINE + matching
    `shralign`), then peace vs forbidding 473-497 (`ALGN_SINNED` -4,
    `ALGN_DEVOUT` 14; the peace text is "a"/"an unusual" and the
    forbidding one gets `" strange"` only when the alignment *record*
    is the reason).  Untended half: `switch (rn2(4))` eerie line (case
    3 silent) then `!rn2(5)` -> `makemon(&mons[PM_GHOST], u.ux, u.uy,
    MM_NOMSG)` (so enexto puts it adjacent), `mpeaceful = 0`,
    `nomul(-3)`.
  - the ghost line is
    `pline("A%s ghost appears next to you%c", ngen < 5 ? "n enormous" :
    "", ngen < 10 ? '!' : '.')` -- THREE variants -- or
    `You("sense a presence close by!")` when `!canspotmon`, and the
    verbose-only `You("are frightened to death, and unable to move.")`.
  - `check_special_room`'s TEMPLE arm (hack.c 3725-3733) calls
    `intemple(roomno + ROOMOFFSET)` and then sets `msg_given = (rt ==
    TEMPLE || rt >= SHOPBASE); rt = 0;` -- so a temple is never demoted
    to OROOM and speaks on every *new* entry, while other special rooms
    are one-shot.  `topologize` (mklev.c 1634-1651) stamps `roomno` on
    the wall/door **ring** too, which is why the entry fires while the
    hero is still standing in the doorway.
  - "You feel you should not do that here." is a pyhack line, not C:
    `dopray` has no altar gate at all (pray.c 2199-2231) and
    `dosacrifice`'s off-altar refusal is `You("are not %s an altar.",
    Levitation || Flying ? "over" : "on")` returning **ECMD_OK**, i.e.
    a free action (pray.c 1860-1863).

* getobj / getdir prompt facts (pinned in `test_prompts.py`, see
  `SESSIONLOG_test_prompts.md`):
  - **`getobj` refuses before it prompts** when nothing is suggested:
    `if (suggested == 0 && !forceprompt && !allownone) {
    You("don't have anything %sto %s.", inaccess ? "else " : "", word);
    return NULL; }` (invent.c 1912-1914).  A pack with only a dagger and
    `W`/wear gives "You don't have anything to wear." -- the `" [*]"`
    and `" [%s or ?*]"` brackets (1930-1935) are only reached when
    `forceprompt` (`GETOBJ_PROMPT`) or `allownone` kept the question
    open.  "Not carrying anything." is `display_pickinv`'s line for the
    `?`/`*` answer, **not** getobj's empty-pack line (that mistake sits
    in `test_console.py:664` too).
  - the `GETOBJ_*` classification is what decides a prompt:
    SUGGEST -> goes into `lets`/the brackets; DOWNPLAY -> into `altlets`
    and `forceprompt = TRUE`; EXCLUDE -> dropped *and* re-checked after
    the loop, where `silly_thing(word, otmp)` answers and NULL comes
    back (2071-2074); EXCLUDE_INACCESS also feeds the "anything *else*
    to <verb>" wording via `inaccess`.
  - the hands entry (`HANDS_SYM '-'`, hack.h 577 -> `&hands_obj`) is a
    *callback* answer for a NULL object: `wield_ok` SUGGEST always
    (so `w` keeps asking even over an empty pack, wield.c 372-374),
    `ready_ok` SUGGEST only while `uquiver` and DOWNPLAY otherwise
    (wield.c 301-302; DOWNPLAY still sets `allownone`, so `'-'` stays a
    legal answer, just unlisted), everyone else EXCLUDE (-> `'-'` is the
    `mime_action` no-op, invent.c 1955-1958).  `getobj_hands_txt`
    (1719-1736) renders it "your bare hands (wielded)" / "empty quiver
    (nothing readied)" / "your hands".
  - the prompt `word` belongs to the *caller*, and two are not the
    command name: quaff passes "drink" (potion.c 571), quiver passes
    "ready" (wield.c 512/517, or "fire" from #fire).  `Z`/#cast is
    `getspell` (spell.c 820-829) and `D`/#droptype, `A`/#takeoffall are
    `ggetobj`/askchain (do.c 936, do_wear.c 3038) -- no `getobj` at all.
  - `getdir` prints **no** letter list: `yn_function("In what
    direction?", NULL, ...)` (cmd.c 3996-3997).  `sdir[] =
    "hykulnjb><"` (3354) puts **`'>'` at DIR_DOWN and `'<'` at DIR_UP**
    (3977-3978), i.e. down *before* up in the array; `.`/`s` mean
    "here" and `_` is the fake mouse.  A non-movement key gives
    `pline("What a strange direction!")` + `return 0` (4103-4119).
  - **a failed direction is the caller's business**: doclose ->
    ECMD_CANCEL (lock.c 974-975), throw_obj -> ECMD_CANCEL (dothrow.c
    98-102), but dozap prints `"%s glows and fades."` and returns
    ECMD_TIME (zap.c 2667-2669, 2696).  dozap only asks at all when
    `objects[otyp].oc_dir != NODIR`.
  - `quitchars[] = " \r\n\033"` (decl.c 96): space, CR, LF **and** ESC
    all quit a prompt.  getobj prints `Never_mind` (1950-1953); getdir
    is silent and the caller decides (so the port's "Never mind." at the
    direction prompt is a port rendering).
  - `doquiver_core` refuses an empty pack itself, before getobj ("You
    have nothing to ready for firing.", wield.c 527-532), and its hands
    answer prints "You now have no ammunition readied." / "You already
    have no ammunition readied!" for ECMD_OK (542-551).
  - the port has no `GETOBJ_*` model, so two renderings are port-wide
    conventions, not C rules: a question with nothing suggested lists
    the whole pack (`test_prompts.py`, `test_web.py:480`,
    `test_console.py:727-733`), and an ITEM question over an empty pack
    is never asked (`test_console.py:663-669`).

* **property / extrinsic facts (pinned in `test_props.py`, see
  `SESSIONLOG_test_props.md`)**:
  - **C has no `has_property()`**: a property query is a
    ``youprop.h`` macro, `#define Fire_resistance
    (u.uprops[FIRE_RES].intrinsic || u.uprops[FIRE_RES].extrinsic)`
    (25-28).  The `u.uprops[]` extrinsic half is written ONLY by
    `setworn`/`setnotworn` (worn.c 71-184), per slot of the 16-entry
    `worn[]` table (18-35): `p = objects[otyp].oc_oprop;
    u.uprops[p].extrinsic |= wp->w_mask` on wear (123-125) and
    `&= ~wp->w_mask` on removal (168-169).
  - **`oc_oprop` is ONE `uchar`** (objclass.h 88), so a row conveys one
    property or none -- never a set.  `ARMOR()`/`CLOAK()`/`RING()`/
    `AMULET()` all pass their `power` argument into it
    (objects.h 422-433, 736-740, 831-834).  The one exception is the
    **alchemy smock**, which confers poison *and* acid resistance:
    `altprop()` = `POISON_RES + ACID_RES - oc_oprop` (worn.c 566-575)
    plus an explicit `W_ARMC && otyp == ALCHEMY_SMOCK` arm in
    `Resists_Elem` (mondata.c 188-193).
  - **the bit stored is the SLOT mask, not the property**: two rings
    granting the same resistance are independent, and clearing
    `W_RINGL` leaves `W_RINGR` standing.  `u.uprops[0]` is "not used"
    (prop.h 11), which is where an `oc_oprop == 0` row (orcish cloak,
    mummy wrapping) lands.
  - **not every mask grants**: `setworn` skips `W_SWAPWEP | W_QUIVER`
    entirely and requires `oclass == WEAPON_CLASS || is_weptool(obj)`
    for `W_WEP` (worn.c 115-128).  Both states are reachable, because
    `wield_ok` (wield.c 336-348) and `ready_ok` (299-332) only
    DOWNPLAY a non-weapon instead of excluding it.
  - **C does re-scan the pack at query time** for the eight elemental
    resistances: `Resists_Elem` (mondata.c 126-197) tries the
    `u.uprops[]` word first, then scans `gi.invent` for
    `(owornmask & (W_ARMOR | W_ACCESSORY | W_WEP-if-weapon |
    W_SWAPWEP-if-twoweap)) && oc_oprop == propindx`, plus the worn
    alchemy smock, plus `defends_when_carried` artifacts -- note
    `W_QUIVER` is never in `slotmask`.  So a port that computes
    `has_property` by scanning the worn gear is following C's own
    fallback, not inventing one.
  - **"carried is not worn" has an artifact exception**:
    `set_artifact_intrinsic` ORs extrinsic bits under the `W_ART` mask
    for a merely carried artifact (artifact.c 711-745, prop.h 113).
  - C's third field is **`blocked`**: `w_blocks` (worn.c 37-44) makes a
    mummy wrapping block INVIS, a cornuthaum block CLAIRVOYANT for a
    non-wizard, and the Eyes of the Overworld block BLINDED; the
    queries are `(...) && !B<prop>` (youprop.h 92, 182, 198, 210).
  - **monsters use a different, narrower model**: `mintrinsics` /
    `mextrinsics` are 16-bit masks whose low 8 bits mirror
    `mons[].mresists`, tested by `mon_resistancebits()` (monst.h
    124-125, 284-285); only the 8 elemental props fit (`res_to_mr`,
    prop.h 25-26); `update_mon_extrinsics` ignores
    CLAIRVOYANT/STEALTH/TELEPAT and special-cases INVIS/FAST (worn.c
    578-684).

* **ring facts (pinned in `test_rings.py`, see `SESSIONLOG_test_rings.md`)**:
  - **this tree has no `rings.c`** and the ring functions DO exist, under
    capitalised names, in `src/do_wear.c`: `Ring_on` (1241-1344),
    `Ring_off_or_gone` (1346-1446), `Ring_off` (1448-1452), `Ring_gone`
    (1454-1458), `learnring` (1192-1220), `adjust_attrib` (1222-1239),
    `toggle_stealth` (105-140), plus `on_msg`/`off_msg` (74-99 / 67-72).
    `accessory_or_armor_on` (2208-2428) and `armor_or_accessory_off`
    (1770-1829) are their callers.  (An earlier HANDOFF line claiming
    there is "no ring_on/ring_off at all" was wrong -- it was a
    lower-case grep.)
  - **the wear order is `setworn` -> `Ring_on` -> `on_msg`** (2408-2415)
    and the takeoff order is **`off_msg` -> `Ring_off`** (1809-1817).
    That is deliberate: `off_msg` is `You("were wearing %s.",
    doname(otmp))` and the C comment there spells the wanted output out
    as "you were wearing a moonstone ring (on right hand)", i.e. the
    hand is named because the worn mask is still set.  `on_msg` for a
    ring is `prinv()` -- the plain inventory line with the invlet.
  - `Ring_on` opens by unwielding the ring when it was `uwep` /
    `uswapwep` / `uquiver` (1247-1254): a ring is a legal weapon, and it
    cannot stay wielded and worn.  `setworn` cannot do this itself
    because the ring slot is already taken.
  - **`learnring` (1192-1220) is two halves, and the second re-reads the
    first's effect**: `if (observed)` -> `observe_object()` when the
    type is already known, else `makeknown(otyp)` when `ring->dknown`;
    then `if (ring->dknown && oc_name_known)` -> a row with `oc_charged`
    sets `ring->known = 1` ("might be +0").  So ONE call both discovers
    the type and reveals the enchantment of a charged ring -- no second
    pass needed.  `#if 0`'d arm: an unobserved ring is never discovered.
  - `makeknown(x)` is the macro `discover_object((x), TRUE, TRUE, TRUE)`
    (hack.h 1547) -- **type-level**, and it also credits the wisdom
    exercise.  `discover_object`'s gate is `(!oc_name_known &&
    mark_as_known) || (!oc_encountered && mark_as_encountered) ||
    (Samurai && Japanese_item_name())` (o_init.c 463-466), so a known
    AND encountered type inserts no second `disco[]` entry.
    `observe_object` (440-451) is the object-level one: sets
    `obj->dknown = 1` and marks encountered with `mark_as_known` FALSE,
    skipping generic objects and a hallucinating hero.
  - **`adjust_attrib` prints nothing.**  It does `ABON(which) += val`
    and `disp.botl = TRUE` (1222-1239); the "You feel strong!" /
    "very strong!" wording belongs to `adjattrib` (attrib.c 194-195,
    `You_feel("%s%s!", (incr > 1 || incr < -1) ? "very " : "",
    attrstr)`) with `plusattr[]`/`minusattr[]` = strong/weak,
    smart/stupid, wise/foolish, agile/clumsy, tough/fragile,
    charismatic/repulsive (attrib.c 10-15).  The ring path never calls
    it, so wearing a ring of gain strength is silent in C apart from the
    status line.  `ABON` is per-attribute, so two rings of gain strength
    really do add.
  - a negative `spe` charged ring is legal: `mksobj` gives a charged
    ring `rn2(2) ? rne(3) : -rne(3)`, re-rolls a 0 as `rn2(4) - rn2(3)`
    and curses a negative 4 times in 5 (mkobj.c 1128-1142).
  - **the ring of regeneration is not a fountain of youth**: regen_hp
    (allmain.c 631-686) with `U_CAN_REGEN()` = `Regeneration || (Sleepy
    && u.usleep)` (628) gives `heal = (u.ulevel + ACURR(A_CON)) >
    rn2(100)` PLUS a guaranteed `+1` -- 1 or 2 hp per turn, never 0 --
    and the `rn2(100)` is drawn every hurt turn even with NO ring
    (`encumbrance_ok` alone opens the block, 665).  A worn regeneration
    ring and a worn ring of hunger are also billed in `gethungry`'s
    `rn2(20)` accessory block (eat.c 3196-3209).
  - the teleport ring is `if (Teleportation && !rn2(85)) tele();`
    (allmain.c 309, inside `if (!u.uinvulnerable)`), and the message is
    NOT "you teleport": `teleds` prints `You("materialize in %s
    location!", ...)` (teleport.c 545-547).  `Teleportation` failing the
    `&&` means **no draw at all** for a hero without it.
  - **`oc_charged` for a ring is the row's `spec`** (the `RING()` macro
    puts `spec` in the `BITS` chrg slot, 736-740), so exactly six rows
    have an enchantment: adornment, gain strength, gain constitution,
    increase accuracy, increase damage, protection -- and `Ring_on` only
    learnrings the first three plus protection; the two increase rings
    just add `spe` to `u.uhitinc`/`u.udaminc` (1325-1330), so their
    enchantment is never revealed.
  - **C has no `RING_FIRST`/`RING_LAST`**: the ring test is
    `obj->oclass == RING_CLASS || obj->otyp == MEAT_RING`
    (do_wear.c 2219, 2408) -- class-based, with the meat ring as the one
    exception because it is a FOOD_CLASS row (objects.h 1064).  The 28
    ring rows are objects.h 741-827; the only `MARKER()`s in that file
    are generics / amulets / spells / gems, so a port's
    `RING_FIRST`/`RING_LAST` are derived constants.
  - **ring naming (objnam.c 904-913) has FOUR arms**, and the one that
    is easy to miss is the description: `!dknown` -> bare "ring";
    `oc_name_known` -> "ring of <name>"; `oc_uname` -> "ring called
    <name>"; else `Sprintf(buf, "%s ring", dn)` with `dn` =
    `OBJ_DESCR` = the STONE ("wooden ring", "iron ring").  A fresh
    RING_CLASS object starts dknown 0 (`clear_dknown`, mkobj.c
    828-848), and `xname` itself calls `observe_object` when not blind
    (objnam.c 627-628), so *naming an object makes it dknown*.
    The enchantment is a PREFIX: `if (known && oc_charged)
    Sprintf(eos(prefix), "%+d ", obj->spe)` (1502-1504) -> C prints
    "+1 ring of protection" (and "+0" for a known +0), never "(+1)".
    The worn-hand suffix is " (on left hand)" / " (on right hand)"
    (1496-1501).
  - **protection ring AC**: `find_ac` subtracts `uleft->spe` and
    `uright->spe` separately (2492-2495), so two protection rings stack
    their enchantment; its `oc_oprop` is PROTECTION, whose other half is
    +1 MC that deliberately does NOT stack (objects.h 758-761).  A +0
    ring adds nothing and `Ring_on` skips `find_ac` for it (1338-1341).
  - **the to-hit numbers the ring tests lean on**: `find_roll_to_hit` =
    `1 + abon() + find_mac(mtmp) + u.uhitinc + sgn(Luck)*((|Luck|+2)/3)
    + u.ulevel + hitval(weapon) + weapon_hit_bonus(weapon)` (uhitm.c
    364-427) and `hitum` hits when `rnd(20) < tmp` (781) -- no natural-20
    rule in this tree.  `abon`'s STR breakpoint is **17** and it adds a
    flat +1 while `u.ulevel < 3` (weapon.c 962-977), so a level-1 hero
    with STR 12/DEX 12 has abon == 1; `weapon_hit_bonus` is +2 at
    P_SKILLED (1571-1573); `find_mac` is the monster's own AC
    (worn.c 716-736 -- HIGHER is easier to hit).  For the suites'
    standard goblin (AC 10) with a skilled short sword that makes tmp 15,
    i.e. C's last hitting roll is **14** -- while test_uhitm.py and
    test_rings.py describe a "20 - AC + bonuses" threshold of 13.  The
    port's framing is one point stricter than C's; settle it in
    `test_uhitm.py` (still to be verified) rather than in one suite.

* **the TWO to-hit formulas, and the port's "20 - AC"** (pinned in
  `test_rules.py`, see `SESSIONLOG_test_rules.md`):
  - hero vs monster: `tmp = 1 + abon() + find_mac(mtmp) + u.uhitinc +
    sgn(Luck)*((|Luck|+2)/3) + ulevel` plus `hitval`/`weapon_hit_bonus`
    for a weapon attack (uhitm.c 364-427); hit when `dieroll = rnd(20)`
    satisfies `tmp > dieroll` (uhitm.c 780-781).
  - monster vs hero: `tmp = AC_VALUE(u.uac) + 10 + mtmp->m_lev`
    (+4 if `gm.multi < 0`, -2 for blind/invisible-not-perceived, -2 if
    the monster is trapped, floored at 1) and attack number **i** rolls
    `rnd(20 + i)` (mhitu.c 708-718, 806, 912) -- later attacks of the
    same round are easier.  `AC_VALUE` (hack.h 1555) is
    `ac >= 0 ? ac : -rnd(-ac)`, i.e. a *negative* AC is randomly
    weakened, so C's threshold RISES with a worse AC.
  - **both tests are strict** (`>`, not `>=`): a port that tests
    `d20 <= threshold` carries a threshold one larger than C for the
    same probability.
  - the port's flat-melee `hit_chance` is `20 - defender.ac`, which is
    neither formula: it equals C's monster-vs-hero number only at ac 5
    and its slope is inverted, so `Monster.ac` is an ascending defence
    score there but C's descending `uac` in core.worn's find_mac/find_ac.
    Do not "fix" one suite to the other convention without settling it
    repo-wide.
* **a monster's resistances are table data, never a species predicate**
  (`test_rules.py`): `resists_fire(mon)` is `Resists_Elem(mon, FIRE_RES)`
  (monst.h 286-293), whose first test is
  `data->mresists | mextrinsics | mintrinsics` (monst.h 284-285) against
  one of the eight MR_* bits fire..stone (monflag.h 62-69).  Sweeping
  monsters.h for the flag-based shortcuts the port uses:
  - M2_UNDEAD all carry MR_COLD **except** the vampires: vampire 2285,
    vampire lord 2295, Vlad 2317 (`MR_SLEEP | MR_POISON` only).
  - M2_DEMON: all 23 rows carry MR_FIRE, but the imps are not M2_DEMON
    at all (imp row's mresists is `0, 0`, 563).
  - S_GOLEM: all 11 rows carry MR_SLEEP; MR_FIRE only on the flesh
    golem (2558) and the iron golem (2591).
  - "death resistance" is not a property: the death paths refuse
    `nonliving(ptr) || is_demon(ptr)` (zap.c 4322 monsters, 2901/4507
    hero), and `nonliving()` = `is_undead || PM_MANES || is_golem ||
    mlet == S_VORTEX` (mondata.h 218-220).
  - a resisted element sets `mhm->damage = 0` (uhitm.c 2552-2558 fire,
    2640-2645 cold) but still runs `golemeffects` (fire HEALS an iron
    golem, mon.c 5765-5766; slows a flesh golem, 5760) and, for fire,
    `destroy_items`/`ignite_items`.  Resisting one element is a
    *vulnerability* to the other: `+7` for a cold-resistant monster hit
    by fire, `+d(nd,3)` for a fire-resistant one hit by cold
    (zap.c 4283-4284, 4301-4302).
* **`healup` with `nxtra == 0` is not a cap** (re-confirmed in
  `test_rules.py`): `u.uhp += nhp; if (u.uhp > u.uhpmax) u.uhp =
  (u.uhpmax += nxtra)` (potion.c 1436-1441).  A three-argument healing
  helper is the `nxtra == 0` form; the potion path passes `nxtra > 0`
  and grows the maximum.
* **the hero's random teleport** is `safe_teleds` (teleport.c 716-770):
  40 tries of `rnd(COLNO-1)`/`rn2(ROWNO)` accepted by `teleok(x, y,
  FALSE)` (419-444 = not a trap AND `goodpos(x, y, &youmonst, 0)` --
  which rejects the hero's own square because GP_ALLOW_U is unset --
  AND `tele_jump_ok` AND `in_out_region`), then a ring-ordered shuffled
  scan of the whole map, then a trap square as the last resort.  So
  "the hero always lands on a different, accessible square" is a C rule,
  while "never on a trap" is not (except in the first 40 tries).
* **one turn, one `nh_timeout()`** (allmain.c 266-274, inside the
  "once-per-turn things" block after both sides are out of movement):
  its `if ((upp->intrinsic & TIMEOUT) && !(--upp->intrinsic & TIMEOUT))`
  loop (timeout.c 670-671) takes exactly 1 off EVERY timed property
  (blindness, hallucination, confusion, sleepiness ...) and runs the
  expiry arm at 0 (BLINDED 743-751, HALLUC 778-783, each with
  `stop_occupation()`).  `u.ucreamed` is a second, independent blindness
  clock (649-650).  C's hero poison is NOT a per-turn tick: `poisoned()`
  (attrib.c 316-408) is a one-shot `rn2(fatal)` -> instant kill
  (`6 + d(4, 6)`), `rn1(10, 6)` hp, or an attribute drain.
  `regen_hp` (allmain.c 631-686, gated at 291-296) draws `rn2(100)` only
  on a hurt turn and is a separate call from `nh_timeout`.
* **`d(n, x)`'s die is 0-based** (rnd.c 79 `RND(x) = Rand() % x`, used
  by `d` at 174-188): the answer is in `n..n*x` and `n == 0` draws
  nothing.  The port's `roll(rng, x, n=1)` = `n` calls of
  `randint(1, x)`, the same distribution, and it consumes exactly `n`
  presets -- worth pinning with a leftover-script check.

* Scroll facts (`src/read.c`, `src/wield.c`, `src/do_wear.c`;
  all now pinned in `test_scroll.py`, see `SESSIONLOG_test_scroll.md`):
  - **`doread`** (read.c 330-648): `getobj("read", read_ok,
    GETOBJ_PROMPT)` with `read_ok` = SUGGEST for SCROLL/SPBOOK,
    DOWNPLAY otherwise, EXCLUDE for NULL (315-325).  Then
    `nodisappear = (otyp == SCR_FIRE || (otyp == SCR_REMOVE_CURSE &&
    scroll->cursed))` (618-619) picks between "You read the scroll." and
    "As you read the scroll, it disappears." (620-627) -- printed BEFORE
    the effect; `SCR_BLANK_PAPER` skips that whole block (613) AND the
    `useup` (644-645).  The final `useup(scroll)` is in the CALLER, so
    the order is: read line -> effect -> `useup`.
  - **`seffects`** (2194-2292) is one `switch (otyp)` over the 23 SCR_*
    cases (mail is `#ifdef MAIL_STRUCTURES`, which global.h 438 always
    defines), shares cases with the SPE_* spells, and returns
    `sobj ? 0 : 1` -- i.e. **0 means "the scroll survived"**.  An effect
    that consumed the scroll (`strange_feeling`, `useup`, `useupall`)
    zeroes `*sobjp` and doread then skips the second useup.
  - `seffect_enchant_armor` (1115-1291): `some_armor` picks the target;
    then `s = scursed ? -otmp->spe : otmp->spe` (1179); the DESTROY gate
    is `s > (is_elven_armor || wizard's cornuthaum ? 5 : 3) && rn2(s)`
    (1180); the base power is `s = (4 - s) / 2` (1202) **+1 for
    special_armor +1 for `!oc_magic` +1 for a blessed scroll** (1206-1211);
    `s <= 0` clamps to 0 and then rolls the rare +1
    `if (otmp->spe > 0 && !rn2(otmp->spe))` (1215); otherwise
    `s = rnd(s)` (1218), `if (scursed) s = -s` (1223-1224).  The tail is
    BUC transfer (`curse`/`bless`/`uncurse`, 1265-1270), `spe += s` +
    `cap_spe` (1271-1285) and the vibration clue
    `(spe > 5/3) && (special_armor || !rn2(7))` (1287-1290).
  - **`some_armor`** (do_wear.c 2628-2653): base = CLOAK (`uarmc`),
    else SUIT (`uarm`), else SHIRT (`uarmu`); then helm, gloves, boots,
    shield each `if (otmp && (!otmph || !rn2(4))) otmph = otmp` -- a
    1-in-4 takeover, and **no draw at all** when there is no base
    garment (the `||` short-circuits).
  - `seffect_enchant_weapon` (1627-1677) + **`chwepon`** (wield.c
    922-1053): `s = scursed ? -1 : !uwep ? 1 : (uwep->spe >= 9) ?
    (rn2(uwep->spe) == 0) : sblessed ? rnd(3 - uwep->spe / 3) : 1`.
    chwepon's refusals: no `uwep` / not a weapon or weptool ->
    `"Your hands twitch."` or `"Your hands itch."` (`amount >= 0 ? ...`,
    945-946) via `strange_feeling`; a cursed tin opener instead gets
    un-cursed with a "glow with amber aura" line.  The soft limit
    `((spe > 5 && amount >= 0) || (spe < -5 && amount < 0)) && rn2(3)`
    destroys the stack with `useupall` (1004-1015).  The glow line's
    duration is `(amount * amount == 1) ? "moment" : "while"`, "violently
    glow" for amount 0 (1016-1020).  chwepon never curses a weapon --
    the only BUC arm is `if (amount > 0 && uwep->cursed) uncurse` -- and
    it does not print through `hcolor`-free text (the colour is
    `hcolor(amount < 0 ? NH_BLACK : NH_BLUE)`, 925).
  - `seffect_remove_curse` (1489-1606): `You_feel("like someone is
    helping you.")` FIRST and unconditionally (1500-1504); a cursed
    scroll only adds `pline_The("scroll disintegrates.")` and skips the
    whole walk (`if (scursed) ... else for (...)`, 1506-1508).  The walk
    skips COIN_CLASS and the scroll itself, masks off
    `W_BALL|W_ART|W_ARTI`, and zeroes the wornmask of a `uswapwep`
    outside twoweapon and of a quivered non-mergeable / non-slung item
    (1524-1549).  The gate is `sblessed || wornmask || otyp == LOADSTONE
    || (otyp == LEASH && leashmon)` (1550-1553).  Confused ->
    `blessorcurse(obj, 2)` + `bknown = 0`; otherwise a cursed object is
    `uncurse`d SILENTLY (mkobj.c 1837-1852 prints nothing).  The steed's
    saddle is handled separately (1581-1597), `Punished` is
    `unpunish`ed (1599-1600).
  - `seffect_teleportation` (2015-2033): confused or cursed ->
    `level_tele()` (a different LEVEL); otherwise
    `scrolltele(sobj)` -> `safe_teleds(TELEDS_TELEPORT)` on an ordinary
    level (a blessed scroll instead lets the hero pick a spot, 872-905).
    The message is `teleds`' `You("materialize in %s location!",
    same ? "the same" : "a different")` (teleport.c 545-547).
  - `strange_feeling(obj, txt)` (potion.c 1460-1476) is
    `pline1(txt)` -> `trycall` (when dknown) -> `useup(obj)`: it is the
    "consumed, no effect" tail shared with the potion/scroll misfires.
  - the enchant messages all pass through `hcolor()` (do_name.c
    1478-1484), which is the plain colour name unless the hero is
    hallucinating -- so C says "glows silver for a while", "violently
    glows black ...", not just "glows".
  - C's 21 magic scroll rows are objects.h 1187-1228 (enchant armor,
    destroy armor, confuse monster, scare monster, remove curse, enchant
    weapon, create monster, taming, genocide, light, teleportation, gold
    detection, food detection, identify, magic mapping, amnesia, fire,
    earth, punishment, charging, stinking cloud), then the 20
    `XTRA_SCROLL_LABEL` rows, then mail, then blank paper.

## test_shop.py (see `SESSIONLOG_test_shop.md`)
  - **`mkshop` is `mkroom.c` 94-216, and the stocking is a SECOND pass.**
    mkshop only picks the room (OROOM, no `<`/`>` stair, `doorct == 1`
    for a non-wizard, `!invalid_shop_shape`), lights the whole rectangle
    (`lx-1..hx+1`, walls included), rolls the type by subtracting
    `shtypes[i].prob` from `rnd(100)` until `<= 0`, downgrades a big
    room's WAND/SPELLBOOK shop to `i = 0`, sets `rtype = SHOPBASE + i`
    and `needfill = FILL_NORMAL`.  `stock_room` (shknam.c 717-801) does
    the keeper + the objects, at the end of makelevel.
  - **the row/column rule of `stock_room_goodpos`** (shknam.c 694-714)
    is the whole "one object per free square" contract: for a
    RECTANGULAR room it rejects every square of the row (or column) that
    lies against the door's wall (`sx == lx && door.x == lx-1`, ...),
    then anything that is not `IS_ROOM`.  For an irregular room it
    instead rejects `edge`, `roomno != rmno` and
    `distmin(square, door) <= 1`.  Because `good_shopdoor` always puts
    the keeper one step in from the door, **the keeper's own square is
    always in the rejected band** -- C never stocks under the keeper.
  - the shop type table is `shtypes[]` (shknam.c 209-354): **12 real
    rows plus a nameless sentinel**, probs 42/14/10/10/5/5/3/3/3/3/2 +
    the unique lighting store at 0, and `iprobs[9]` (mkroom.h 36-39) is
    nine slots that short rows zero-fill.  Index `i` maps to
    `SHOPBASE + i` = ARMORSHOP(15) .. CANDLESHOP(25), so index 0 is the
    general store at plain SHOPBASE and index 10 is FODDERSHOP(24).
  - **`get_cost`'s un-ID'd surcharge is a 1-in-4 lottery**:
    `oid_price_adjustment(obj, o_id) > 0` is literally `o_id % 4 == 0`
    (shk.c 2885-2895).  The deterministic half is
    `tmp = getprice(); if (!tmp) tmp = 5; tmp = ((tmp*4*10/3) + 5)/10;
    tmp <= 0 -> 1`, and the anger surcharge `tmp += (tmp + 2)/3` is
    applied last, after the artifact x4 (2910-3009).  `getprice` itself
    (4340-4380) is a six-arm switch: FOOD (`* u.uhs` when
    `u.uhs >= HUNGRY && !shk_buying`, then `oeaten -> 0`), WAND
    (`spe == -1 -> 0`), POTION (`POT_WATER` and neither blessed nor
    cursed -> 0), ARMOR/WEAPON (`+10*spe` when `spe > 0`), TOOL
    (candle with `age < 20*oc_cost` -> `/2`).
  - **`shkinit`** (shknam.c 627-692) is the whole keeper record:
    `mkmonmoney(1000 + 30*rnd(100))`, `TOUCHSTONE` for `shkrings`,
    `SCR_CHARGING` for `shktools || shkwands || (shkrings && rn2(2)) ||
    (shkgeneral && rn2(5))`, then `nameshk`.  `makemon`'s own
    `PM_SHOPKEEPER` arm adds an unconditional `SKELETON_KEY` plus the
    `rn2(4)` wand/potion ladder (makemon.c 702-720).
  - `nameshk`'s seed has the signs `+ (nseed % 13) - (nseed % 5)`
    (shknam.c 505-507); `female = name_wanted & 1`, and the picked name
    is `% names_avail` of the type's OWN list (the general list is only
    a collision fallback).  `Shknam()` is `shkname()` capitalised with
    **no honorific** -- the "Mr./Ms." only comes from the call sites
    (`end.c` 267-272, `append_honorific` in the "For you, ..." quote).
  - **`u_entered_shop`'s order is the message contract** (shk.c
    749-853): no keeper -> `deserted_shop`; `!inhishop` -> `deserted_shop`
    too; then the new-customer reset (`visitct = 0`, `following = 0`,
    `customer = plname`, `pacify_shk(TRUE)`), then
    `if (muteshk(shkp) || eshkp->following) return;`, then
    invisibility, then ANGRY / surcharge / robbed / welcome.  **Only the
    welcome branch does `visitct++`**, so a robbed or angry re-entry
    leaves the counter alone.
  - `pacify_shk(shkp, clear_surcharge)` marks the keeper peaceful and,
    when asked, undoes the markup with `price -= (price + 3)/4`; it does
    NOT touch `robbed`/`visitct`.  `rile_shk` is `price += (price + 2)/3`
    and only once.  `make_happy_shk` calls
    `pacify_shk(shkp, FALSE)` -- the markup stays.  `pay()` also does
    `robbed -= tmp` (clamped at 0) on EVERY payment, so each purchase
    chips away at a robbery.
  - `dopay` (1758-2051) is much richer than a pay-all: a
    `m_next2u` keeper wins over the resident, an angry non-resident is
    handled by the `shkp != resident && NOTANGRY` arm, the
    **"you compensate" arm needs an EMPTY bill** (`!billct && !debit`)
    and prints no amount, the bill itself is itemized per entry
    (`dopayobj` -> "You bought %s for %ld gold piece%s."), and the
    thank-you line needs `!ANGRY(shkp)`.
  - `inherits` (2598-2701, the death path) has two arms: the "gratefully
    inherits all your possessions" one needs in-shop + inhishop + no
    `billct`/`robbed`/`debit` + peaceful + not following; the other takes
    ALL possessions whenever `uinshop` (clamping `robbed -= umoney` at
    0) and only `loss` otherwise.  `setpaid` wipes the bill and
    `credit`/`debit`/`loan` at the end either way.
  - `u_left_shop` warns on the BOUNDARY square ("Please pay before
    leaving." / "Don't you leave without paying!" for a surcharged
    keeper) and only robs on the next move; `rob_shop` spends the credit
    first and prints "Your credit of N gold pieces is used to cover your
    shopping bill." when it covers everything.
  - `block_door` needs six things at once (shop roomno, DOOR tile,
    `*u.ushops` == that room, keeper `inhishop()` at home next to that
    exact door, not helpless, `debit || billct || robbed`); `shk_move`
    makes an angry keeper ADJACENT (`distu < 3`) attack, and a peaceful
    debt-free keeper on its own square `return 0` (the `GDIST < 3` arm).
    `shk_chat` is a strict ladder with `< 50` / `> 4000` purse arms.
  - `no_charge` in C is set when the hero DROPS something the keeper
    does not want (sellobj, 4001-4018) and cleared by `setpaid`'s
    `clear_no_charge` and by `billable(reset_nocharge=TRUE)`; coins
    taken from a shop are not billed but booked as
    `debit + loan` by `costly_gold` (5766-5808).  pyhack's
    entry-time pack marking and its "payment creates credit" account are
    port models, not C.

## test_spells.py (see `SESSIONLOG_test_spells.md`)
  - **the spell price is `5 * oc_level`**: `spelleffects_check` sets
    `*energy = SPELL_LEV_PW(spellev(spell))` and spell.h 36 is
    `(lvl) * 5`; `spellev` is `oc_level`, which the `SPELL()` macro
    (objects.h 1277-1281) fills from its 6th argument.  So magic missile
    2 -> 10, sleep 3 -> 15, fireball 4 -> 20, polymorph 6 -> 30, finger
    of death 7 -> 35, healing **1 -> 5**.  `u.uen -= energy` is in
    *spelleffects* (1397), after the check, and the refusal arm sets
    `res = ECMD_OK` -- no turn is spent, no Pw is lost.
  - **C has TWO beam walkers and the port has one.**  Only the five
    contiguous RAY rows `SPE_MAGIC_MISSILE .. SPE_FINGER_OF_DEATH`
    (objects.h 1296-1307, "must be in this order; see buzz()") reach
    `ubuzz`/`dobuzz` (zap.c 3475-3476) with `nd = u.ulevel / 2 + 1`;
    IMMEDIATE rows (healing, polymorph, cancellation, teleport away,
    force bolt, ...) take `weffects`' `bhit(rn1(8, 6), ZAPPED_WAND,
    bhitm, bhito, &obj)` (zap.c 3462), the thrown-missile walker that
    DOES stop on the first affected monster (4044-4051) and one square
    in front of a wall (4090-4093).  The port's "one line, stop at the
    first monster, stop at the wall" is therefore right for the IMMEDIATE
    rows and a simplification for the RAY rows.
  - **`dobuzz` does NOT stop at a monster**: each hit costs
    `range -= 2` (4965) and the loop walks on (that is why one wand of
    death clears a corridor).  Only the **fireball** breaks there --
    `if (mon) { if (fireball) break; ...}` (4879-4880), then
    `explode(sx, sy, type, d(12, 6), 0, EXPL_FIERY)` (5041); cone of
    cold does not (`fireball = (type == ZT_SPELL(ZT_FIRE))`, 4807).
  - **a wall does not stop a `dobuzz` bolt, it bounces.**  `STONE` /
    off-map jumps to `make_bounce` before the monster lookup
    (4848-4849); `bounce_dir` (4677-4715) reverses a straight N/S/E/W
    bolt with **no draw** (`!*ddx || !*ddy`) -- so the bolt comes back at
    the caster and the `u_at(sx, sy)` arm can hit him (4971-5006) -- and
    otherwise reverses 1 time in `bchance` (10 stone/off-map, 20 mines
    wall, 75 else, 5017-5019).
  - **the per-spell numbers are dice**: magic missile `d(nd, 6)` +
    `spell_damage_bonus` (0 for Int 15 below level 5, zap.c 3506-3507);
    sleep `sleep_monst(mon, d(nd, 25), ...)` -> **1d25**, stored in
    `mfrozen` (a *frozen* counter, not `msleeping`), capped 127
    (zap.c 4306-4312, mhitm.c 1222-1246); finger of death kills outright
    (`tmp = mon->mhp + 1`, no save) unless
    `nonliving || is_demon || is_vampshifter || resists_magm`
    (4322-4323, 4354); a self-heal is `healup(d(6, 4), 0, FALSE, ...)`
    = 6d4 (zapyourself 2922-2927) -- *not* the potion's
    `8 + d(4 + 2*bcsign, 4)`.
  - `nonliving(ptr)` is `is_undead || PM_MANES || is_golem || S_VORTEX`
    (mondata.h 218-220), so "undead ignore finger of death" is only the
    first of five C escapes; Riders are not in the list at all
    (dobuzz 4901-4915) and Death is *healed* by the ray (4315-4321).
  - **casting never consumes a spellbook.**  `docast` casts from
    `svs.spl_book[]` (spell.c 818-829) and `spelleffects` makes a
    throw-away `pseudo` object with `quan = 20L /* do not let useup get
    it */` (1401-1403).  The book is destroyed by *reading* it:
    `study_book` (467-641) crumbles a cursed or too-hard book
    ("The spellbook crumbles to dust!", `gone || !rn2(3)`, 605-619) and
    fades a re-read known spell to blank paper past
    `MAX_SPELL_STUDY` (3, spell.h 12; 400-411).  The counter is
    `obj->spestudied` == the `usecount` overload (obj.h 169), **not**
    `obj->spe` -- a port "book charge" in `Item.spe` is a port model.
  - the port's success chance is a single hundred-sided draw; the five
    presets in the suite read `86 - 4 * spell level`.  C's
    `percent_success` (spell.c 2170-2283) is a role/stat/armour/skill
    formula, and a *failed* cast costs HALF the energy (1371-1378).
  - `spelleffects_check` prints the spell-knowledge warnings
    (1261-1269) *before* the energy gate and `age_spells` drains
    `spellknow` once per turn (667-682); the port models neither.

## test_stacking.py (see `SESSIONLOG_test_stacking.md`)
  - **the merge contract is `mergable(into, combine)`, a chain of `if`s
    in invent.c 4429-4551**, and its ORDER is the rule: `obj == otmp` /
    `otyp` / `nomerge` / `!objects[otyp].oc_merge` (4439-4441) ->
    `COIN_CLASS` returns TRUE *before* any BUC compare (4443-4445) ->
    cursed/blessed (4447) -> `how_lost` (4450-4454) -> `globby` returns
    TRUE, which short circuits every rule below (4462-4463) ->
    unpaid/spe/no_charge/obroken/otrapped/lamplit (4468-4471) ->
    FOOD-only `oeaten`/`orotten` (4473-4475) -> dknown + oeroded/oeroded2
    + greased, with `bknown` only under `Blind || Hallucination`
    (4477-4482) -> `erosion_matters`-gated `oerodeproof`/`rknown`
    (4484-4487) -> CORPSE/EGG/TIN `corpsenm` (4489-4492) -> hatching eggs
    and revivable corpses (4494-4498) -> candle `age / 25` (4500-4503) ->
    burning oil (4505-4507) -> `unpaid && !same_price` (4509-4511) ->
    omonst/omid extras (4513-4516) -> oname lengths+strncmp (4518-4527) ->
    omailcmd (4529-4532) -> SCR_MAIL `o_id % 2` (4534-4541) -> oartifact
    (4543-4545) -> `known != known` under Blind/Hallucination
    (4547-4548).
  - **a named object DOES merge with an unnamed one.**  The oname test is
    length-based: the lengths only have to match when BOTH are non-empty
    (`(objnamelth && otmpnamelth) || obj->otyp == CORPSE`), so a CORPSE
    is the only row where "one named, one not" is fatal.  `merged()` then
    gives the survivor the name (`if (!has_oname(otmp) &&
    has_oname(obj)) otmp = *potmp = oname(otmp, ONAME(obj),
    ONAME_SKIP_INVUPD)`, 843-844) -- and 5.0's `oname()` (do_name.c
    371-426) attaches an oextra name in place, allocating **no** o_id, so
    a merge is still id-free.
  - **`merged()` keeps its FIRST argument** (the 'into' stack), sums `quan`
    (except globs), averages `age` from the two PRE-merge quantities and
    only for an unlit non-glob (831-833 before 835-836), re-stamps `owt`
    (and zeroes `bknown` for coins) but skips puddings (838-842), teaches
    the survivor `known`/`rknown`/`bknown` (862-875), runs the
    `#adjust` worn-mask fixup only when the loser is worn and the winner
    carried -- primary weapon > alternate weapon > quiver (877-902) --
    then `obj_extract_self` + `obfree` (845, 944).
  - **`stackobj(obj)` calls `merged(&obj, &otmp)`** (4415-4427), so the
    object that just LANDED is the survivor and the floor pile is freed;
    `nexthere` order, one merge per call.
  - **`merge_choice` asks `mergable(chain_entry, obj)`** and punts on a
    `SCR_SCARE_MONSTER` newcomer (whose `quan` doubles as turns of
    protection, invent.c 782-783); its two shop guards (788-801)
    temporarily clear `obj->no_charge` and reject a billable floor item in
    a tended shop, so it is the one non-pure function in the family.
  - **`addinv` merges into `uquiver` FIRST** (1101-1106), then walks the
    pack with `merged(&otmp, &obj)` and calls `assigninvlet` only when
    nothing merged (1108-1116); it also clears the newcomer's `no_charge`
    (1071) before any compare.
  - **`splittable` = `!(cursed LOADSTONE || (obj == uwep && welded(uwep)))`**
    (1662-1668), and `welded` is `obj == uwep && cursed && (erodeable
    weapon || weptool || heavy iron ball || iron chain || tin opener)`
    (wield.c 63-69, 1055-1063) -- it also sets `bknown`.  A cursed
    wielded *non*-weapon is splittable.
  - **`splitobj` panics on `cobj || num <= 0 || quan <= num`** (mkobj.c
    461-464), copies the struct (so the child inherits the parent's
    invlet, BUC, spe, erosion and age) and then zeroes `o_id`, `timed`,
    `lamplit`, `owornmask`, `pickup_prev`, `lua_ref_cnt` and re-stamps
    `quan`/`owt` (466-478), records `svc.context.objsplit.{parent,child}_
    oid` (480-481), links the child right after the parent in `nobj`
    (and `nexthere` on the floor, 482-488) and re-splits bill, timers and
    light (493-501).  `nextoid()` skips ids to preserve
    `oid_price_adjustment`, so the child's o_id is not "parent + 1".
  - **`unsplitobj` only understands four where-states**: INVENT,
    MINVENT, CONTAINED; OBJ_FREE / OBJ_FLOOR / OBJ_ONBILL / OBJ_MIGRATING
    / OBJ_BURIED all answer NULL (569-586).  It needs the *pair* to be
    findable in ONE list (604-618) and then `merged(&oparent, &ochild)`
    (621); `clear_splitobjs` zeroes both oids (625-629).
  - **`add_to_container` panics unless the object is OBJ_FREE**, merges
    into the existing stack, else PREPENDS (`container->cobj = obj`,
    mkobj.c 2695-2708).  A container has no stored weight to update:
    `weight(container)` adds the contents up every call (1926-1948).
  - **`erosion_matters` (objnam.c 1193-1211)** is class based: WEAPON,
    ARMOR, BALL, CHAIN always; TOOL only when it is a weptool; everything
    else never.
  - **`Is_candle` = TALLOW_CANDLE || WAX_CANDLE** (obj.h 382-383), and
    `mergable`'s `age / 25` (invent.c 4500-4503) is a stacking heuristic
    -- `begin_burn`'s candle arm buckets at 75 and 15 (timeout.c
    1749-1760), so the "see begin_burn()" comment there does not justify
    the 25.
  - table facts used by the suite: CONTAINER and row 0 pass `mrg` 0
    (objects.h 884-887, 77-80); FOOD, POTION, COIN, GEM and ROCK pass 1
    (so corpse/egg/tin/potion/loadstone all stack, and only the corpsenm
    test keeps two tins of different meat apart), while WAND passes 0
    (`BITS(0, 0, 1, ...)`, 1445-1448) -- wands never stack; dagger is
    `WEAPON(..., wt 10, ...)` (200-202) and arrow `PROJECTILE(..., wt 1,
    ...)` (141-143), which is where the 40 / 7 / 3 in the tests come from.

## test_stairs.py (see `SESSIONLOG_test_stairs.md`)

  - **5.0 has no `dostairs()`/`use_stairs()`**: the commands are
    `dodown()` (do.c 1129-1294) and `doup()` (do.c 1296-1344); the level
    change is `goto_level()` (do.c 1486) via `next_level()` /
    `prev_level()` (dungeon.c 1506-1554).
  - **a staircase is a LIST entry, not a map tile**: `gs.stairs` of
    `struct stairway` (stairs.h 8-15, sx/sy/tolev/up/isladder/
    u_traversed/next), added by `stairway_add()` and looked up ONLY by
    `stairway_at()` (stairs.c 8-47).  `levl[x][y]` just gets
    `typ = STAIRS` + `ladder = LA_UP(1)/LA_DOWN(2)` (mkstairs, mklev.c
    2197-2200) and that field only selects the "stairs" vs "ladder"
    wording.  pyhack's `rebuild_stairs` scans the tiles instead, the
    reverse direction, so a hand-placed tile + rebuild is a port
    shortcut (the C-consistent way to make a stair is `stairway_add` +
    stamp the tile).
  - `generate_stairs` (mklev.c 2251-2286): DOWN unless `Is_botlevel()`,
    UP unless `u.uz.dlevel == 1`, both via `somexyspace()` (ROOM/CORR/
    ICE only, mkroom.c 752-766) and `generate_stairs_find_room` prefers
    a room with no stair yet (phase 2/1/0).  **`mkstairs` refuses a
    down stair at the end of a dungeon** (`dunlev(&u.uz) ==
    dunlevs_in_dungeon`, 2192-2193) and refuses an up stair on depth 1,
    so those states are unreachable -- only a special level's
    `ladder()` bypasses it with a direct `stairway_add` (sp_lev.c 4201-4217).
  - **`mktrap` also uses `somexyspace`** (mklev.c 2097) and
    `occupied()` includes furniture, so generation never puts a monster,
    an object or a trap on a stair -- but a monster can WALK there
    later, which is what `u_collide_m` is for (the stale
    "put a sleeping monster inside" comment in `fill_ordinary_room` at
    mklev.c 968-972 is about exactly that arrival case).
  - arrival order: `goto_level` -> `stairway_free_all()` (1694) -> level
    made (`mklev`, 1706) or reloaded (`getlev`, 1718, which reseeds the
    rng, rnd.c 288-295) -> hero placed on the stairway back to `u.uz0`
    (`stairway_find_from`, 1755-1776) with `u_on_upstairs()` /
    `u_on_dnstairs()` (stairs.c 125-142) as the fallback -> `u_collide_m`
    (1834-1835).  So C's generation is lazy but happens INSIDE the
    transition, on the live `rn2` stream; only a revisit draws nothing.
  - `u_collide_m` (do.c 1419-1450): `!rn2(2) && enexto(...) &&
    next2u(...)` -> the HERO moves (next2u is `distu <= 2`, you.h 558);
    else `mnexto(mtmp, RLOC_NOMSG)` moves the monster
    (mon.c 3960-3991: `enexto` + `rloc_to`, may land behind a wall).
    A leftover monster on the hero's square gets `rloc`'d afterwards.
  - return codes: `u_rooted()` (hack.c 1693-1705, `!mmove`, "You are
    rooted to the ground.") and `u_stuck_cannot_go()` (do.c 1109-1127,
    "You are being held/swallowed/engulfed, and cannot go up/down.")
    answer ECMD_TIME; `stucksteed(TRUE)`, "You can't go up here."
    (1313-1316), "You can't go down here." (1235-1239, plus " yet" on a
    VIBRATING_SQUARE) and both "You are held back by your pet!" arms
    answer ECMD_OK.  `You_cant()` is literally `"You can't "` (pline.c
    403-411).
  - `doup`'s extra gates, in order: a `TT_PIT` trap is escaped with
    `climb_pit()` (1308-1311); `near_capacity() > SLT_ENCUMBER` says
    "Your load is too heavy to climb the stairs/ladder." on ECMD_TIME
    (1324-1329 -- doup ONLY, dodown has no weight gate);
    `ledger_no(&u.uz) == 1` asks "Beware, there will be no return!
    Still climb?" (1330-1335).
  - `dodown`'s extra arms, in order: controlled levitation is ended
    first (`float_down`), plain levitation only prints "You are
    floating..." and returns ECMD_OK; a ceiling hider (lurker/piercer)
    drops out of hiding for ECMD_TIME; with no stairs underfoot a seen
    pit/hole is plunged into, else `flags.autodig && uwep` is a pick,
    else "You can't go down here."; the Valley gate asks
    "Are you sure you want to enter?"; `!next_to_u()` is the pet
    refusal.
  - **a trapped hero MAY change level**: `goto_level` calls
    `reset_utrap(FALSE)` (do.c 1625) and `fill_pit`/`set_ustuck(NULL)`
    right after `savelev`, so neither a web/pit `u.utrap` nor a held
    `u.ustuck` survives a level change.  C's "stuck" is `u.ustuck`
    (no timer); pyhack's `Monster.stuck` ("turns of stuck remaining")
    is the `u.utrap` counter, so a port gate on the stairs is a port
    model.
  - sleep: `fall_asleep()` is `nomul(<negative>)` (timeout.c 951-973)
    and `moveloop_core` only calls `rhack()` when `gm.multi >= 0`
    (allmain.c 516-538), so a sleeping hero never reads a command at
    all.
  - messages C really prints on a level change: "You descend the
    stairs." / "climb down the ladder" (do.c 1804-1807) and "You climb
    up the stairs." (1766-1771), all `flags.verbose`-gated, plus "You
    fall down the stairs." when `near_capacity() > UNENCUMBER ||
    Punished || Fumbling` (1787-1803).  **C has NO "You are now on
    level N of M." line** -- the depth is the status line (botl.c).
  - C's endings are ASCENDED/ESCAPED/DIED/... (end.c 49-60): reaching
    the bottom of a dungeon is not a victory.  A pyhack "victory at the
    bottom level" is a demo model.
  - note for whoever re-opens `test_traps.py`: C's pit sets
    `set_utrap(rn1(6, 2), TT_PIT)` = 2..7 turns (trap.c 1923), so the
    port's `stuck == 10` is a port constant, not a C duration; the
    damage is `losehp(Maybe_Half_Phys(rnd(adj_pit ? 3 : 6)))`
    (1953-1956).

* Monster-movement / turn-engine facts, all pinned in `test_step.py`
  (see `SESSIONLOG_test_step.md`):
  - **a C monster spends a MOVEMENT BUDGET, it does not act every
    turn.**  `movemon_singlemon` returns immediately for any monster
    whose `movement < NORMAL_SPEED` (12) (mon.c 1256-1259), and the
    budget is only re-issued at the *end* of a turn by
    `mtmp->movement += mcalcmove(mtmp, TRUE)` (allmain.c 231-235) --
    so `movement` starts at 0 (`cg.zeromonst`) and a freshly created
    monster never acts on its first turn.  `mcalcmove` (mon.c
    1125-1168) *rounds* a sub-12 speed down to 0 and only restores 12
    when `rn2(NORMAL_SPEED) < mmove_adj` (1162-1165): a speed-6 goblin
    acts in ~half the turns, a speed-22 bat sometimes twice.  pyhack's
    "every monster acts every turn" is a port model -- say so in any
    test that observes one turn of monster behaviour (`test_mhitu.py`
    has the same caveat).
  - **there is NO line-of-sight gate on a monster's pursuit.**  The
    hero's believed position comes from `set_apparxy()` (monmove.c
    2199-2267), which degrades it only for `!mcansee`, invisibility and
    displacement (plus the xorn's gold-smell arm); a sighted,
    un-displaced monster sets `mux/muy` to the hero's REAL square
    whatever lies between.  `appr` (m_move, monmove.c 1859-1891) keys
    off the `mcansee` *flag*, not off LOS, and `couldsee(omx,omy)` is
    used only for `should_see` (the invisibility roll + `can_track`).
    The only LOS test in the path is `m_balks_at_approaching`'s
    `!m_canseeu(mtmp)` early-out (monmove.c 1195), and that helper only
    acts on monsters with a launcher+ammo, a polearm in range, an
    autoreturn weapon or a ranged attack (1198-1221).  So "a wall
    between them -> the monster wanders" and "a closed door hides the
    hero" are BOTH port models, not C rules.
  - **a closed door is a movement obstacle only, and hand-ed monsters
    open it.**  `mfndpos` drops a `D_CLOSED` square unless the caller
    passed `OPENDOOR` or `UNLOCKDOOR` (mon.c 2240-2242); `mon_allowflags`
    sets OPENDOOR when `can_open = !(nohands(ptr) || verysmall(ptr))`
    (m_move, monmove.c 1767; mon.c 2105-2106) and UNLOCKDOOR when the
    monster holds a key / is the Wizard / is a Rider (2107-2108).  The
    actual door handling is NOT in `m_move`: the monster moves INTO the
    doorway and `postmov` (monmove.c 1519-1621) turns the door into
    D_ISOPEN ("The goblin opens a door."), or lets an amorphous monster
    ooze under it ("flows under"/"oozes under", 1549-1553), or crashes
    it for a doorbuster (`D_NODOOR`/`D_BROKEN`, 1593-1601).  Note the
    "monster in a closed doorway" state really exists for one instant.
  - **pursuit is deterministic, wandering is not.**  `m_move`'s
    candidate loop keeps a square while `dist2` strictly improves
    (`nearer = ndist < nidist`, monmove.c 1969-1982), so `appr == 1`
    costs NO draw and the winner is the FIRST strictly-nearer entry of
    `mfndpos`; `appr == 0` is reservoir sampling, `!rn2(++chcnt)` per
    candidate (1972).  `mfndpos` enumerates its 3x3 box **column-major**
    (`for nx` outside `for ny`, mon.c 2212-2213), which is why a
    goblin at (8,4) chasing a hero due west steps to the diagonal
    (7,3) (dist2 26 < 36) -- a specific, checkable C prediction.
  - `mfndpos`'s neighbour rules worth reusing: another monster's square
    is a candidate only under `ALLOW_M` (`mm_aggression`, mon.c
    2304-2314) or `ALLOW_MDISP` (`mm_displacement`, 2315-2321) --
    ordinary monsters never share a square; a diagonal is refused for
    `NODIAG()` species, beside an intact doorway, and between long-worm
    segments (2250-2260); lavender/garlic/boulder/trap/scare squares
    each have their own `continue`; `cnt == 0` makes `m_move` return
    MMOVE_NOMOVES (monmove.c 1927-1932).
  - **`msleeping` is ONE BIT** -- `Bitfield(msleeping, 1); /* asleep
    until woken */` (monst.h 149) -- so a sleeping monster has no
    countdown: `dochug` returns at once unless `disturb()` (monmove.c
    326-358) wakes it, and `disturb` needs LOS + `mdistu <= 100` +
    (not stealthy) + a species gate + `!rn2(7)` for an ordinary
    monster.  The fields that really are countdowns are `mblinded`,
    `mfrozen` and `mfleetim`, each decremented in `mon_regen`'s caller
    (mon.c 1200-1206).  `Monster.sleeping` as a per-turn counter is a
    port model.
  - `monnear(mon,x,y)` is `dist2 < 3` with the diagonals removed for
    `NODIAG()` species (mon.c 2481-2487) -- i.e. the 8-square ring, NOT
    `distmin == 1`.  `distfleeck` sets `nearby` from it (monmove.c
    540-542) and `dochug` only reaches `m_move` when `!nearby` or one
    of the "special move anyway" clauses holds (882-887).
  - `distfleeck` draws unconditionally: `bravegremlin = (rn2(5) == 0)`
    is a declaration initializer (monmove.c 538), and it is called TWICE
    in a `dochug` that reaches `m_move` (791, 915); `monflee` adds
    `rnd(rn2(7) ? 10 : 100)` only when the monster actually turns to
    flee (564).
  - **a refused hero step is FREE in 5.0.**  `domove_core` sets
    `svc.context.move = 0` when `test_move` refuses (hack.c 2844-2847),
    and `moveloop_core` only runs the "actual time passed" block when
    `svc.context.move` is set (allmain.c 199-216) -- so walking into a
    wall, unlike the "Ouch!  You bump into a door." arm which sets it
    TRUE (hack.c 1119-1127), costs no turn at all.  A bump ATTACK does
    spend the move (`domove_attackmon_at` -> `do_attack` returns TRUE,
    2787-2800) and never moves the hero into the monster's square.
  - a wall bump's message is `flags.mention_walls`-only, and that
    option is Off by default (optlist.h 440-441): `pline_dir(dir,
    "It's %s.", "solid stone")` (hack.c 1056-1069).  C's verb for a
    monster's blow is `hitmsg`'s "The goblin hits!" (mhitu.c 27-81)
    with NO damage number -- the number is `showdamage(n)`'s status-line
    delta (1912/1920) -- so "hits you for 2 damage" is the port's.
  - do_wear: both wear and take-off honour `oc_delay` as a multi-turn
    occupation -- `nomul(-oc_delay)` + "You finish your dressing
    maneuver." (do_wear.c 2395-2399) and "You finish taking off your
    %s." (1923-1972) -- chain mail's delay is 5 and the elven leather
    helm's is 1 (objects.h 577-579, 445-447).  `find_ac` starts from
    the hero's FORM (`mons[u.umonnum].ac`, 10 for a human) and subtracts
    `ARM_BONUS` per worn piece (2473-2524), so a one-step port wear is a
    port model.  `off_msg` ("You were wearing %s.") is deliberately
    called AFTER the unwear (2002-2004) so the name never gains
    " (being worn)"; `already_wearing(c_that_)` prints with a '!'
    (2010-2014) where the port uses '.'.
  - `ddoinv`/`dotypeinv`/`doprinuse`/`doprgold` all return ECMD_OK
    (invent.c 3047, 4077, 4808, 4597; `dispinv_with_action` is
    documented "always returns 'ok'", 3000-3002), which is the C form of
    "a listing costs no turn".

## test_swamp.py (see `SESSIONLOG_test_swamp.md`)

- `mkswamp` (mkroom.c 529-574, 45 lines -- read it whole) is **five
  ATTEMPTS**: `for (i = 0; i < 5; i++)` draws `&svr.rooms[rn2(svn.nroom)]`
  each time (538), so a room can be drawn twice (the repeat then fails
  `rtype != OROOM`, being a SWAMP already) and fewer than five rooms can
  end up wet.  The refusal is `hx < 0 || rtype != OROOM ||
  has_upstairs(sroom) || has_dnstairs(sroom)` (539-541).
- the square filter runs in two stages and the ORDER matters: first
  `IS_ROOM(levl[sx][sy].typ) && roomno == (sroom - svr.rooms) +
  ROOMOFFSET` (549-551), then the four `!`s `!OBJ_AT && !MON_AT &&
  !t_at && !nexttodoor` (552-553) -- so a **trap** blocks a pool as well
  as an object, a monster and a nearby door -- and only then
  `if ((sx + sy) % 2)` picks POOL (after `del_engr_at`, 555) from the
  EVEN-sum `else if (!rn2(4))` fungus roll (567).
- `eelct` is **level-wide**: `if (!eelct || !rn2(4))` (557) gives the
  whole sweep exactly ONE guaranteed eel (on the first qualifying pool
  square) and a 1-in-4 roll per square after that; the species is
  `rn2(5) ? PM_GIANT_EEL : rn2(2) ? PM_PIRANHA : PM_ELECTRIC_EEL`
  (559-563) = 4/5, 1/10, 1/10.  The C comment rejects
  `mkclass(S_EEL, 0)` because that class also holds jellyfish, shark and
  kraken (monsters.h 3205-3251) -- an eel test should pin the species
  SET, not just the class.
- `svl.level.flags.has_swamp = 1` is inside the attempt loop, AFTER the
  square scan (572), so it is set iff some room was accepted.
- **`fill_special_room` has no SWAMP stocking arm** (sp_lev.c
  2731-2805): it returns at `rtype == OROOM || needfill == FILL_NONE`
  (2746-2748); its `FILL_NORMAL` switch handles VAULT + the `fill_zoo`
  family only (2760-2777); SWAMP appears solely in the trailing
  flag-only switch as `has_swamp = TRUE` (2801-2803), which mkswamp has
  already done itself.  So "the swamp is stocked inline" is true twice
  over -- and `mkswamp` never writes `needfill`.
- `mkclass(cl, 0)` can return NULL (every row of the class genocided),
  and that NULL goes straight into `makemon(NULL, x, y, flags)`, which
  builds a RANDOM appropriate monster (makemon.c 1217-1232).  Every
  `makemon(mkclass(...))` site has that arm.
- the swamp's own geometry check worth pinning numerically: a 10x7
  floor is 35 odd-sum / 35 even-sum squares, and with one door whose
  3x3 box covers a single odd square, exactly 34 pools appear -- one
  number that catches "parity applied, door guard missing" (35).

## test_throw.py (see `SESSIONLOG_test_throw.md`)

- **the thrown to-hit is INCLUSIVE where melee is strict.**
  `thitmonst` hits on `if (tmp >= dieroll)` (dothrow.c 2251, 2293,
  2307) with `dieroll = rnd(20)` (2208); `uhitm.c` melee hits on
  `rnd(20) < tmp` (780-781).  A threshold of 17 is "17 hits, 18
  misses" for a throw and "16 hits, 17 misses" in melee.
- the thrown to-hit terms, in order (2092-2249): `-1 + Luck +
  find_mac(mon) + u.uhitinc + u.ulevel`; the dex ladder (`< 4` -3,
  `< 6` -2, `< 8` -1, `>= 14` adds `dex - 14`); `disttmp = 3 -
  distmin(hero, mon)` clamped at -4; a bow-gloves penalty; `omon_adj`;
  `+1` for an orc target when the hero is an elf; `+1000` when
  engulfed; then for a weapon/weptool/gem: boomerang `+4`,
  `throwing_weapon` `+2`, otherwise (only when it is the thrown
  object) `-2`, plus `weapon_hit_bonus(obj)`.  Ammo without its
  launcher instead takes `-4` (2218-2219).
- **`omon_adj` is five rules in one number** (1967-2003): `msize -
  MZ_MEDIUM` (so a MZ_SMALL goblin is -1), `+2` while `msleeping`,
  `+4` while `!mcanmove || !data->mmove` (with the
  `mon_notices && data->mmove && !rn2(10)` un-freeze clearing
  `mcanmove` *and* `mfrozen`), `+2` for a HEAVY_IRON_BALL that is not
  `uball`, `+6` for a BOULDER, else `hitval()` for a weapon / weptool
  / gem.
- **`hitval` is the ROW's `oc_hitbon` plus `spe` plus type-specific
  extras** (weapon.c 149-187), not a skill term -- the dagger's is 2
  (objects.h 200-202), which is why the fixture's total is 17.
  `weapon_hit_bonus` (the skill term) scores P_BASIC 0 and BOTH
  P_UNSKILLED and P_ISRESTRICTED -4 (1564-1570).
- **damage: `dmgval` picks `oc_wldam` only for `bigmonst` (msize >=
  MZ_LARGE)** and `oc_wsdam` otherwise (weapon.c 225-296), then
  `+ spe` with a floor of 0, then erosion with a floor of 1.  A dagger
  is rnd(4) small / rnd(3) large.  But ammo thrown without a launcher
  does NOT go through `dmgval`: `hmon_hitmon_weapon_ranged` gives
  `rnd(2)` (uhitm.c 884-895).
- the range: `urange = ACURRSTR / 2` (a crossbow uses a flat 18/2),
  `range = urange - owt / 40` (`/100` for HEAVY_IRON_BALL), floor 1,
  then `BOULDER -> 20`, Mjolnir `(range+1)/2`, `Underwater -> 1`,
  ammo+launcher `range++` (BOLT_LIM for crossbow), by-hand ammo
  `range /= 2` (1614-1674).  A boulder's weight-subtracted number is
  computed and then thrown away.
- **a missile's landing is `place_object` then `stackobj(obj)`
  (dothrow.c 1880, 1894)** -- the newcomer is the survivor, so a pile
  on the landing square is the one that dies (the `merged()`
  first-argument rule).  `bhit` stops a thrown object ON a monster's
  square, IN FRONT of a wall / closed door (`!ZAP_POS || closed_door`
  backs off one step, zap.c 4090-4093) but ON a sink, water wall, iron
  bars or lava wall (3909-3912, 4106-4107).
- **`rn2(1)` / `rnd(1)` consume a random number here** (`RND(x)` =
  `isaac64_next_uint64(...) % x`, rnd.c 60-64, 155-165), so
  "draw-free" claims must check the callers: `throw_obj`'s multishot
  block (163-235) draws on every `quan > 1` throw, while a single
  object from the pack draws nothing at all.
- C's messages around a throw: a SINGLE throw is silent (the count
  line `You("%s %d %s.",...)` needs `multishot > 1 || shotlimit > 0`,
  243-248); a hit is `hit(mshot_xname(obj), mon, exclam(dmg))` ->
  "The dagger hits the goblin" with no number, "." up to damage 4
  (uhitm.c 1646-1647, zap.c 3560-3567); a miss is `miss(...)` ->
  "The dagger misses the goblin." (3584-3590); down is `hitfloor`'s
  "The dagger hits the floor." (dothrow.c 606-647); up is `toss_up`'s
  "%s hits the ceiling, then falls back on top of your head."
  (1284-1285) *after* an `rn2(5)` that a port stand-in may skip.
- the refusal set and its turn cost: `canletgo` "You cannot throw
  something you are wearing." / "... welded to your hand." (do.c
  667-684, ECMD_OK), "It's too heavy." for a BOULDER without
  `throws_rocks` (ECMD_TIME -- the only one of the three that costs a
  turn), "You cannot throw an object at yourself." (ECMD_OK,
  dothrow.c 118-137).  `ok_to_throw`'s nohands arm is a `You_cant`
  -> "You can't throw or shoot without hands." (305-307).
- a weapon hit does not wake a sleeping monster -- the only
  `msleeping = 0` in `hmon_hitmon` is the cream pie / blinding venom
  arm (uhitm.c 1265-1267); a miss wakes 1 time in 3 (`tmiss`,
  2020-2021).

## test_traps.py (see `SESSIONLOG_test_traps.md`)

Two entry points into ONE effect table, which is the first thing to get
right in any trap test: the hero's is `dotrap(struct trap *, unsigned)`
(trap.c 2998-3063) and a monster's is
`mintrap(struct monst *, unsigned)` (3736-3843); both end in
`trapeffect_selector` (2940-2996), and every `trapeffect_*` branches on
`mtmp == &gy.youmonst`.  A hero test that "works" through `mintrap`-only
logic, or vice versa, is pinning the wrong half.

- **the trigger gate is asymmetric.**  The hero gets no roll on a FIRST
  encounter; only an already-`tseen` trap can be escaped, at 1 in 5
  (`already_seen && !Fumbling && !undestroyable_trap(ttype) &&
  ttype != ANTI_MAGIC && !forcebungle && !plunged && !conj_pit &&
  !adj_pit && (!rn2(5) || (is_pit && is_clinger))`, 3038-3046 ->
  "You escape the pit.").  A monster gets the same idea as 3 in 4
  (`already_seen && rn2(4) && !forcebungle`, 3815-3816).  `already_seen`
  for a monster is `mon_knows_traps(mtmp, tt) || (tt == HOLE &&
  !mindless(mptr))` (3798-3799).  A port with a pre-trigger "spotting"
  roll is a port model -- say so.
- **`floor_trigger()` + `check_in_air()` is the "you sail over it"
  gate** (1060-1082, used at 3029-3037 and 3812-3813).  The list is the
  ten contact traps plus PIT/SPIKED_PIT/HOLE/TRAPDOOR; **WEB, TELEP_TRAP,
  LEVEL_TELEP, MAGIC_PORTAL, MAGIC_TRAP, ANTI_MAGIC, POLY_TRAP,
  STATUE_TRAP and VIBRATING_SQUARE are not on it**, so levitation saves
  you from the pit and not from the web or the teleporter.
- **every hero duration/damage is a die**: pit `set_utrap(rn1(6, 2),
  TT_PIT)` = 2..7 (1923) then `losehp(Maybe_Half_Phys(rnd(adj_pit ? 3 :
  6)), "fell into a pit")` (1953) -- or `rnd(10)` (conj 4, adj 6) for a
  spiked pit (1928), and *no damage at all* for a plain pit when
  `conj_pit` (the `!conj_pit` guard at 1951).  Web = the eight-arm
  strength ladder (2184-2205).  Sleeping gas =
  `fall_asleep(-rnd(25), TRUE)` (1578), so 25 is the maximum.  A port
  constant that happens to equal a die's max (25 for 1d25) reads like C
  and is not.
- **the arrow trap shoots a REAL object**: `t_missile(ARROW, trap)` then
  `dam = dmgval(otmp, &gy.youmonst)` (1212-1213) -- `rnd(oc_wsdam)`
  1..6 for the arrow row (objects.h 141-143, sdam 6 / ldam 6) plus `spe`
  minus erosion.  The to-hit is `thitu(8, Maybe_Half_Phys(dam), &otmp,
  "arrow")` (1216) and `thitu`'s test is a **miss iff
  `u.uac + tlev <= rnd(20)`** (mthrowu.c 106) -- INCLUSIVE on the miss
  side (the same shape as the thrown-missile arm in `test_throw.py`),
  so AC 5 vs tlev 8 hits on 14..20 = 7 in 20.  A hit `obfree`s the
  arrow, a miss drops it with `place_object` + `stackobj` (1216-1224).
  The `once` self-destruct is `trap->once && trap->tseen && !rn2(15)`
  -> "You hear a loud click!" + `deltrap` (1202-1208), checked BEFORE
  `trap->once = 1`, so it can only fire on a later triggering.
- **`struct trap` has NO spent/disarmed bit** -- only `ttyp`, `tseen`,
  `once`, `madeby_u` (trap.h 24-27).  A pit hurts you again on the next
  fall.  #untrap DELETES the trap: `disarm_shooting_trap` ->
  `cnv_trap_obj(otyp, 50 - rnl(50), ttmp, FALSE)` (1..50 arrows on the
  square, 5666-5676 / 5344-5374); a pit cannot be disarmed at all
  ("Try filling the pit instead.", 5980-5990).  The attempt is
  `rn2(chance)` with chance starting at 3 and moved by
  Confusion/Hallucination/Blind/Stunned/Fumbling/`madeby_u`/role
  (`untrap_prob`, 5291-5340), a failure SETS THE TRAP OFF
  ("Whoops..." -> `dotrap(ttmp, FAILEDUNTRAP)` or `move_into_trap`,
  5483-5520), and only a `tseen` trap is a candidate
  (`if (ttmp && !ttmp->tseen) ttmp = 0;`, 5895-5896).
- **monster numbers differ from the hero's**: pit damage is
  `thitm(0, mtmp, 0, rnd(relevant_spikes ? 10 : 6), FALSE)` (2005-2006)
  -- one die, both variants, and `relevant_spikes` starts TRUE only for
  SPIKED_PIT (1836), cleared by `wearing_iron_shoes` (2004).
  `mtrapped = 1` unless `passes_walls` (1992-1993).  Sleeping gas on a
  monster gates on `!resists_sleep(mtmp) && !breathless && !helpless`
  and calls `sleep_monst(mtmp, rnd(25), -1)`, which sets **`mfrozen`**
  (`min(amt,127)`), not `msleeping` (mhitm.c 1222-1246).
- `set_utrap(tim, typ)` is one assignment plus
  `float_vs_flight()` (1029-1042); the port's `Monster.stuck` is C's
  `u.utrap`.  `fall_asleep(how_long, wakeup_msg)` is
  `nomul(how_long)` + `gn.nomovemsg = "You wake up."` (timeout.c
  950-974).
- a teleport trap's C order is `seetrap(trap)` then `tele_trap(trap)`
  (2078-2080); `tele_trap` has four arms -- endgame/antimagic ("a
  wrenching sensation"), `!next_to_u()` (`shudder_for_moment`), `once`
  (`deltrap` + `vault_tele`), and a fixed `teledest` (`teleds` after
  displacing any monster standing there with `enexto`+`rloc_to`), with
  `tele()` as the fallback (teleport.c 1491-1535).  A hard-coded
  destination area in a port is never C's `COLNO x ROWNO`.

## test_uhitm.py (see `SESSIONLOG_test_uhitm.md`)

- **The hero-vs-monster to-hit, in full** (`find_roll_to_hit`, uhitm.c
  364-427; the roll is `hitum`'s 780-781):
  `tmp = 1 + abon() + find_mac(mon) + u.uhitinc +
  sgn(Luck)*((abs(Luck)+2)/3) + maybe_polyd(mlevel, u.ulevel)`, then for
  a weapon/claw attack `+ hitval(weapon)` (only `if (weapon)`) `+
  weapon_hit_bonus(weapon)` (418-424).  `mhit = (tmp > rnd(20) ||
  u.uswallow)` -- **STRICT**, so the last *hitting* roll is `tmp - 1`.
  `abon()` = the STR ladder (`<6` -2, `<8` -1, `<17` 0, `<18/50` 1,
  `<18/100` 2, else 3) `+ (u.ulevel < 3)` kludge, then the DEX half
  (`<4` -3, `<6` -2, `<8` -1, `<14` +0, else `+ dex - 14`; weapon.c
  962-988).  `find_mac(mon)` is `mons[].ac` minus the monster's worn
  `ARM_BONUS` (amulet of guarding a flat -2), capped at AC_MAX
  (worn.c 716-736).  For the demo hero (level 1, STR 12, DEX 12):
  abon 1, so **AC 10 -> tmp 13 (last roll 12) bare-handed and tmp 15
  (last roll 14) with a P_SKILLED short sword** (weapon_hit_bonus +2,
  weapon.c 1571-1573; hitval 0 for spe 0 / oc_hitbon 0).  The port's
  `known_hitum` returns `20 - AC + abon + weapon_hit_bonus` compared
  with `roll <=`, i.e. 10 / 13 -- one and two points stricter than C;
  a **labelled port model**, not a C rule (same wording in
  `test_rings.py`).
- **`backstabbable` is NOT a size or flying test** (uhitm.c 919-931):
  `!amorphous && !is_whirly && !noncorporeal && mlet != S_BLOB &&
  mlet != S_EYE && mlet != S_FUNGUS && canseemon(mon) && (mon->mflee
  || helpless(mon))`.  So a standing goblin is not backstabbable and a
  fleeing bat or ogre *is*.  Its only caller is the rogue's
  `dmg += rnd(u.ulevel)` in `hmon_hitmon_weapon_melee` (960-965),
  behind `Role_if(PM_ROGUE) && !Upolyd && hmd->hand_to_hand`.
  `hmonas` likewise has ONE argument: it is `do_attack`'s `Upolyd` half
  (`if (Upolyd) hmonas(mtmp); else hitum(...)`, 565-568), runs the
  hero's own six attack slots and returns `!DEADMONSTER(mon)`
  (5858-5859).  Port predicates with a second `hero` argument are the
  port's shape.
- **the damage build-up** (`hmon_hitmon_dmg_recalc`, 1435-1507): base
  damage + `u.udaminc` + `dbon()` (STR `<16` 0, `<18` 1, weapon.c
  1000-1005; x3/4 for a dual hit, x3/2 for a bimanual weapon) +
  `weapon_dam_bonus` (**+1 at P_SKILLED, +2 at P_EXPERT, -2/-3 for
  unskilled**, weapon.c 1643-1712), floored at 1.  Base damage:
  bare hand `rnd(!martial_bonus() ? 2 : 4)` (847; `use_weapon_skill`
  true, so the bare-hand skill bonus applies); melee weapon
  `dmgval(obj, mon)` = `oc_wsdam`/`oc_wldam` by `bigmonst` (short sword
  1d6 small / 1d8 large, objects.h 244-246).
- **extra draws a hero attack costs in C that a port may skip**: a
  surviving hit draws `rn2(25)` for `known_hitum`'s flee check (the
  `rn2(25)` is the FIRST operand, 625-628, so it is drawn even when the
  monster is above half HP); an unarmed hit with damage > 1 draws
  `rnd(100)` for `hmon_hitmon_stagger` (1569-1585, gated by
  `!bigmonst && !thick_skinned`).  `mon_maybe_unparalyze` (350-359)
  draws only when `!mtmp->mcanmove`.
- **C's messages here carry no numbers**: `hmon_hitmon_msg_hit`
  (1636-1660) is `You("%s %s%s", verb, mon_nam(mon), exclam(dmg))` with
  the verb "bash"/"lash"/"smite"(barbarian)/"hit" and `exclam()` =
  `"."` at damage <= 4, `"!"` above, `"?"` negative (zap.c 3560-3567);
  `missum` (5197-5214) is "You miss <mon>." (or "You miss it." when
  unseen / `!flags.verbose`, plus `wakeup`).  A port that prints
  "for N damage" and drops the article is printing its own line.
- in C the HP loss happens inside the producer (`mon->mhp -= hmd.dmg`,
  1845) followed by death handling, `hmon_hitmon_pet/splitmon/msg_hit`,
  and a `wakeup(mon, TRUE)` for a surviving victim (1926); `DEADMONSTER`
  (= `mhp < 1`) is tested at the CALL sites (577, 5848), never in
  `hmon`.  So `Monster.alive`, a "flat" monster with no `mdata`, and the
  intent/`process_events` split are all pyhack book-keeping.
- **`pmnames[2]` is NEUTRAL, not female**: `enum mgender { MALE,
  FEMALE, NEUTRAL }` (monflag.h 214-215) and
  `NAMS(male, female, neutral)` (e.g. "dwarf lord"/"dwarf lady"/"dwarf
  leader").  Read the names as `pmnames[2] == neutral` when a fixture
  builds a monster from a species row.

## test_vault.py (see `SESSIONLOG_test_vault.md`)

- **`create_vault()` is a macro**: `#define create_vault()
  create_room(-1, -1, 2, 2, -1, -1, VAULT, TRUE)` (mklev.c 53), and
  `do_vault()` is `gv.vault_x != -1` (55).  The vault branch of
  `create_room` (sp_lev.c 1545-1573) forces `dx = dy = 1` regardless of
  the w/h arguments, calls `split_rects(r1, &r2)` with
  `r2 = (xabs-1, yabs-1, xabs+2, yabs+2)` and then writes ONLY
  `svr.rooms[svn.nroom].lx/ly` (1656-1659) -- `svn.nroom` is not
  bumped, no terrain is painted.  makerooms copies those two fields to
  `gv.vault_x/vault_y` and sets `rooms[nroom].hx = -1` (403-410).
- **the vault always comes out exactly 2x2**: the vault block re-runs
  `check_room(&vault_x, &w, &vault_y, &h, TRUE)` with `w = h = 1`
  (1323-1325), and `check_room` can only SHRINK a box, so any shrink
  trips `if (hix <= *lowx || hiy <= *lowy) return FALSE;` (1432) --
  TRUE means untouched.  It also proves the `xlim + 1` = 6 /
  `ylim + 1` = 5 margin is all STONE, which is why a vault is sealed.
  On a failure the block reserves a SECOND time
  (`rnd_rect() && create_vault()`, 1337-1343) and re-checks.
- `check_room`'s clamps (sp_lev.c 1423-1430) are `*lowx < 3 -> 3`,
  `*lowy < 2 -> 2`, `hix > COLNO - 3 -> COLNO - 3`,
  `hiy > ROWNO - 3 -> ROWNO - 3`, and it writes the (possibly clamped)
  `*ddx = hix - *lowx`.  For the vault (`ddx = 1`, so `hix = x + 1`)
  that is the band `3 <= x <= COLNO - 4`, `2 <= y <= ROWNO - 4`.
- `makerooms`' vault test is
  `svn.nroom >= (MAXNROFROOMS / 6) && rn2(2) && !tried_vault`
  (mklev.c 404).  Two things to remember: `MAXNROFROOMS` is 40 so the
  gate is **6 rooms**, and because `rn2(2)` is the SECOND operand it is
  still drawn on every later iteration once `tried_vault` is set (the
  iteration then just makes an ordinary room).  The size test in
  `create_room` is
  `hx - lx < dx + 3 + xborder || hy - ly < dy + 3 + yborder`
  (1555) with `xborder = (lx > 0 && hx < COLNO - 1) ? 2 * xlim :
  xlim + 1` (same for y), and the retry loop is
  `while (++trycnt <= 100 && !r1)`.  A NULL `rnd_rect()` returns FALSE
  at once ("No more rects...", 1535-1540).
- **the vault's gold is filled TWICE and merged**: the block itself
  calls `fill_special_room(&rooms[nroom - 1])` (1333) and
  `makelevel` fills every room again at the end
  (`for (i = 0; i < svn.nroom; ++i) fill_special_room(&svr.rooms[i])`,
  1419-1421).  The VAULT arm is
  `mkgold(rn1(abs(depth) * 100, 51), x, y)` for every interior square
  (sp_lev.c 2761-2766) and `mkgold` adds to the pile already there
  (`gold->quan += amount`, mkobj.c 2027-2028).  So one pile per square,
  two draws deep: `102 ..= 2 * (lev * 100 + 50)` (one fill:
  `51 ..= lev * 100 + 50`).
- the vault's flags/book-keeping: `add_room(..., TRUE, VAULT, FALSE)`
  (lit, so `do_room_or_subroom` lights the ring and sets `rlit`),
  `has_vault = 1`, `++room_threshold`, `needfill = FILL_NORMAL`
  (never cleared anywhere -- `fill_special_room` only reads it),
  `doorct = 0` (add_room always resets it), and `mk_knox_portal` at
  `(vault_x + w, vault_y + h)` -- the ring's bottom-right corner
  (1334).  That call is NOT free even off the Knox level: it burns an
  `rn2(3)` at its "2/3 chance of deferring until a later level" test
  (2648) before the `u_depth > 10` filter (2653) rules the level out,
  so any draw-count-sensitive preset list has to allow for it.  It is
  the level's LAST room because `add_room` appends and the
  `sort_rooms` pass is long over (1304).
- **`makevtele()` = `makeniche(TELEP_TRAP)`** (820-824), and the gate is
  `!svl.level.flags.noteleport && !rn2(3)` (1335-1336) -- **1 in 3**,
  not 2 in 3.  `makeniche` (739-799) tries up to 8 rooms
  (`rn2(svn.nroom)`, skipping `rtype != OROOM` and skipping a room with
  `doorct == 1` unless `rn2(5) == 0`); `place_niche` puts the DOOR on
  the room's wall square `(xx, yy)` and the niche one step OUT,
  `(xx, yy + dy)`.  With a real `trap_type`: `rm->typ = SCORR`,
  `maketrap`, `ttmp->once = 1` (unless the type was rewritten to
  ROCKTRAP), the `trap_engravings[]` text at `(xx, yy - dy)` -- the
  square INSIDE the room, DUST, aged by `wipe_engr_at(..., 5, FALSE)` --
  then `dosdoor(xx, yy, aroom, SDOOR)`: `shdoor || !rn2(5)` -> D_LOCKED
  else D_CLOSED, `|= D_TRAPPED` on
  `!shdoor && difficulty >= 4 && !rn2(20)` (665-672).  `TELEP_TRAP` is
  15 (trap.h 74), so its engraving is `"ad aerarium"` (731-733; 14 is
  the trapdoor's "Vlad was here", 16 the level-teleporter's).
- **`place_niche` needs a `topologize`d room even in C.**
  `good_rm_wall_doorpos` (mklev.c 71-102) tests
  `(room - svr.rooms) + ROOMOFFSET != levl[tx][ty].roomno` and
  `cardinal_nextto_room` (678-697) tests `!levl[].edge && roomno ==
  rmno`; `roomno` is `NO_ROOM` (0) until `topologize` runs.  In the
  ordinary (non-Lua) path the only `topologize` call is
  `level_finalize_topology`'s loop (1566-1571) plus `mkshop`
  (mkroom.c 206-210) -- `create_room`/`add_room` never call it.  A test
  that wants a niche, corridor door or `inside_room` answer must call
  `topologize` itself; that is the C contract, not a port shortcut.
- `MAXNROFROOMS` is 40 (global.h 393) and `MAXNROFROOMS / 6 == 6`;
  COLNO 80 / ROWNO 21 (390-391), so an 80x21 test map is C-sized and
  needs no substitution argument.  `FILL_NONE` 0 / `FILL_NORMAL` 1
  (mkroom.h 95-97).  `shtypes[]` probabilities are general store 42,
  armour 14, scroll 10, potion 10, weapon 5, ... (shknam.c 209-253), so
  `rnd(100) == 50` lands `i = 1`, the used armour dealership
  (`rtype = SHOPBASE + 1`); `isbig` (area > 20) only redirects the
  WAND/SPBOOK answers to the general store.

## test_vision.py (see `SESSIONLOG_test_vision.md`)

* **C's sight is two bits, and lit is the difference.**
  `COULD_SEE 0x1` / `IN_SIGHT 0x2` / `TEMP_LIT 0x4`, with
  `cansee(x,y) = viz_array[y][x] & IN_SIGHT` and
  `couldsee(x,y) = ... & COULD_SEE` (vision.h 10-29).  `vision_recalc()`
  sets IN_SIGHT in exactly two places: the night/xray-vision circles
  (vision.c 670-698; **`u.nv_range = 1` by default**, u_init.c 1019, so
  even a dark corridor's 8 neighbours plus the hero's own square are IN
  SIGHT) and `(COULD_SEE) && (lev->lit || TEMP_LIT)` (755-756, 786-787).
  light.c's `do_light_sources()` only supplies the TEMP_LIT bit (703) --
  "IN_SIGHT comes from light.c" is the wrong way round.  A port with no
  light state has to collapse the two, and must say that it does.
* **`m_cansee` is `clear_path`, `m_canseeu` is the HERO's could-see
  bit.**  `#define m_cansee(m,x2,y2) clear_path(m->mx,m->my,x2,y2)` and
  `#define m_canseeu(m) ((!Invis || perceives(m)) && !Underwater &&
  couldsee(m->mx, m->my))` (vision.h 42-53).  Neither tests blindness --
  the header says both "assume the monster is not blind" and every
  caller writes `mtmp->mcansee && m_canseeu(mtmp)` itself (monmove.c
  181, priest.c 206, vault.c 1286, shk.c 4975, mon.c 4185).  A port
  helper that folds `mcansee` in is a PORT MODEL.
* **the blocked square is visible; the one behind it is not.**  A
  visible run's pointers start at the first *blocked* column
  (`if (dig_left) dig_left--; /* point at first blocked point */`,
  vision.c 235-248), and `view_from` uses `left_ptrs/right_ptrs` for its
  source row (2030-2031).  That is why a wall face, a closed door, a
  boulder and a mimic-looking-like-a-boulder are `couldsee()` while the
  square beyond them is not -- do not "fix" a test that expects the
  wall/door/boulder tile itself.
* **`does_block()` (153-202), the whole rule:** block when
  `IS_OBSTRUCTED(typ)` (`typ < POOL`, so STONE..DBWALL **and TREE 13,
  SDOOR 14, SCORR 15**) or `typ == TREE` (redundant) or a DOOR with
  `doormask & (D_CLOSED|D_LOCKED|D_TRAPPED)`; then `CLOUD`,
  `IS_WATERWALL` (WATER 18), `LAVAWALL` 21, `Underwater && is_moat`;
  then any BOULDER in the square's object chain; then a
  `!minvis || See_invisible` monster that `is_lightblocker_mappear`;
  and returns **2** (not 1) for a gas cloud region.  POOL, MOAT,
  LAVAPOOL, IRONBARS and DRAWBRIDGE_UP do **not** block.
* **the table is maintained incrementally, and the door cases are
  explicit**: `block_point`/`unblock_point`/`recalc_block_point`
  (865-917) wrap `fill_point`/`dig_point` (967-1148), which rewrite the
  left/right pointer runs; `place_object` blocks a BOULDER square only
  if it had no boulder yet (mkobj.c 2346-2349), `remove_object` calls
  `recalc_block_point` for a boulder (2522-2533), the hero's door-open
  is `doormask = D_ISOPEN; recalc_block_point` (lock.c 913-915) and the
  door-close is `doormask = D_CLOSED; block_point` (lock.c 1041-1043).
  A test that edits terrain/objects must make the same call before
  reading `clear_path`/`couldsee`.
* **`clear_path` = `_q1.._q4_path` (1419-1601) and nothing else.**
  Dispatch is `col1 < col2 ? (row1 > row2 ? q1 : q4) : (row1 > row2 ?
  q2 : row1 == row2 && col1 == col2 ? TRUE : q3)` (1617-1631);
  `is_clear(row,col)` is `viz_clear_rows[row][col]` (1162); the loops
  run `k = dy - 1` (or `dx - 1`) times, i.e. strictly-between squares
  only, so a single diagonal step never checks the two corner tiles and
  an endpoint is never tested.
* **`view_from`'s range argument**: `0` = unlimited (what the hero's own
  vision uses, vision_recalc 624-626), otherwise `1..MAX_RADIUS` (15,
  vision.h 71) with `limits = circle_ptr(range) + 1`; the "can the next
  row still be in the circle" test is `*limits >= *(limits + 1)` on the
  non-increasing `circle_data[]` runs.  `do_clear_area` (2107-2147) has
  two paths: hero-centered = circle box filtered by `couldsee()` (with
  `min_x` clamped to 1 and a `panic` outside `1..MAX_RADIUS`), anything
  else = `view_from` with the circle as `limits`.
* **`circle_data[]` radius n** (vision.c 24-70): 1: `1,1`; 2: `2,2,1`;
  3: `3,3,2,1`; 4: `4,4,4,3,2`; 5: `5,5,5,4,3,2`.  `circle_start[]` =
  0,1,3,6,10,15,21,...  The row with `dy = 0` keeps its full offset,
  which is why a radius-2 area is 5 + 5 + 5 + 3 + 3 = 21 squares.
* **column 0 is not a square in C.**  `vision_reset` starts every row at
  x = 1 with `block = TRUE` ("location (0,y) is always stone; it's
  !isok()", 228-232), so `viz_clear[y][0]` stays 0 and the pointers
  there are 0; `view_from` compensates with a `!scol` /
  `scol == COLNO-1` hack (2037-2043) and `newsym` has a `col != 0`
  guard (vision.c 827-835).  A port whose map is a plain rectangle will
  see **one extra tile** for any source on column 0 -- label it, do not
  "fix" either side.
* **the blind hero** (vision.c 548-583): `view_from` still fills the
  could-see array ("so that monsters can see you, even if you can't see
  them") and the function jumps straight past the IN_SIGHT loop, so
  `cansee()` is false everywhere -- the hero's own square included --
  while `couldsee()` and `m_canseeu()` keep working.  The hero falls
  back on `levl[].glyph` ("what the hero thinks is there", rm.h 160) via
  `newsym()`'s `if (cansee(x,y))`-vs-`show_mem:` split (display.c 953,
  1094-1096).

## test_weapon.py (see `SESSIONLOG_test_weapon.md`)

* **the skill-level enum does NOT start at 0**: `P_ISRESTRICTED = 0`,
  `P_UNSKILLED = 1`, `P_BASIC = 2`, `P_SKILLED = 3`, `P_EXPERT = 4`,
  `P_MASTER = 5`, `P_GRAND_MASTER = 6` (skills.h 90-104), while the
  *skill* enum starts `P_NONE = 0, P_DAGGER = 1, ... P_UNICORN_HORN = 27
  (= P_LAST_WEAPON)`, spells 28-34, `P_BARE_HANDED_COMBAT = 35`,
  `P_TWO_WEAPON_COMBAT = 36`, `P_RIDING = 37`,
  `P_NUM_SKILLS = 38` (13-66).  So `slots_required` (= the CURRENT
  level for a weapon skill) charges 1/2/3 for
  unskilled->basic/basic->skilled/skilled->expert, and the
  unarmed/martial ladder is `(level+1)/2` = 1/1/2/2/3.
  `P_NONE == 0` is a **real, always-restricted slot**, so
  `unrestrict_weapon_skill(P_NONE)` is well defined, not UB.
* **`practice_needed_to_advance(level) = level*level*20`** (skills.h
  106), called with `P_SKILL - 1` in `skill_init` -- hence advance 0
  for an unskilled skill and 20 for a basic one; unskilled needs 20 to
  promote, basic 80, skilled 180, expert 320.
* **`skill_advance` never resets practice** (only
  `drain_weapon_skill` rolls it back, to
  `prevadv + rn2(curradv - prevadv)`); two-weapon and mounted attack
  bonuses read the **min** of the pair skill and the weapon skill;
  bare-hand formulas are `((max(skill,1)-1+2)*martial)/2` for to-hit
  and `((max(skill,1)-1+1)*martial3)/2` for damage (so skilled+martial
  is +4/+4 and grand-master+martial is +3/+9 on top, while
  unskilled is 0/0).
* **`u.weapon_slots` starts at 0** (a global-zeroed `struct you`;
  `skill_init` never touches it) and grows by `newlevel - oldlevel`
  per level change (attrib.c 1068-1073) plus one for a prayer gift
  (pray.c 994); only a **pauper** is seeded with 2 (u_init.c 884).  A
  port that hands the hero a credit at turn 1 is diverging on purpose.
* **`weapon_type()` flips the SIGN of `oc_skill`**, which is how ammo
  answers its launcher's skill: arrows/bolts/gems store
  `-P_BOW`/`-P_CROSSBOW`/`-P_SLING` (the `GEM` and `ROCK` macros store
  `-P_SLING`, so a **diamond or flint is sling ammo**), while
  `P_NONE == 0` is not negative and stays `P_NONE` (a towel).
* **5.0 `WEPTOOL` puts the strike mode in TWO fields**: `BITS(...,
  hitbon, sub, mat)` (i.e. `oc_dir`) *and* `OBJECT(..., hitbon, 0, ...)`
  (i.e. `oc_hitbon = oc_oc1`, objects.h 892-897).  So
  `hitval(PICK_AXE)` is `WHACK 4 + 2` and `hitval(UNICORN_HORN)` is
  `PIERCE 1`, where a plain `WEAPON` row's `oc_hitbon` is a genuine
  to-hit number (dagger 2, tsurugi 2, dwarvish mattock **-1**).
* **`hitval`'s monster-type list**: `kebabable[] = {S_XORN, S_DRAGON,
  S_JABBERWOCK, S_NAGA, S_GIANT}` (weapon.c 71-73, so a **gray dragon**
  is a kebab target); trident +4 only when the monster *stands in
  water* (`is_pool(mon->mx, mon->my)`), else +2 for `S_EEL`/`S_SNAKE`;
  picks need `passes_walls && thick_skinned` (xorn and earth elemental
  are the real carriers of `M1_WALLWALK|M1_THICK_HIDE`).
* **`dmgval` order** (which the RNG presets pin): base die (`oc_wldam`
  if `bigmonst`, else `oc_wsdam`) -> the size-specific extra-damage
  switch -> `+= spe` with a floor of 0 (weapons/weptools only) ->
  `oc_material <= LEATHER && thick_skinned -> 0` -> `PM_SHADE &&
  !shade_glare -> 0` -> the heavy-iron-ball step
  (`(owt - 480)/160`, `rnd(4*wt)`, cap 25) -> blessed `rnd(4)` /
  wooden `rnd(4)` / silver `rnd(20)` / artifact-light `rnd(8)` in that
  order (and halved if `spec_dbon() == 25`) -> `-= greatest_erosion`
  with a floor of 1 only when the total is positive.
  `CREAM_PIE` returns 0 before any die.
* **the `<= LEATHER` thick-skin clause is about missiles, not
  weapons**: every weapon is IRON/WOOD/BONE/METAL/SILVER (> LEATHER 7),
  so the case it exists for is `ACID_VENOM` (LIQUID, 6/6, spit).
* **`is_wooden()` is a pointer compare** to `&mons[PM_WOOD_GOLEM]`
  (mondata.h 68) -- a port keeps the `pmidx`, not a flag.
  `thick_skinned()` *is* the `M1_THICK_HIDE` flag.  A wood golem and a
  stone golem are both `MZ_LARGE` + `M1_THICK_HIDE`, so swapping the
  `pmidx` between them is safe for the axe/`rnd(4)` bonus.
* **`throwing_weapon()` excludes ammo by construction**: `is_missile`'s
  window is `-P_BOOMERANG..-P_DART`, which does not overlap the ammo
  window `-P_CROSSBOW..-P_BOW`; the non-sword blade clause also wants
  `oc_dir & PIERCE`, which is why the **scalpel** (knife skill like the
  knife, but `oc_dir == SLASH`) is excluded.
* **throw-and-return is a 5.0 table with one live row**:
  `arwep[] = { {AKLYS, (BOLT_LIM/2)^2 = 25, tethered 1} }`; the
  boomerang row is commented out (weapon.c 512-517).
  `monmightthrowwep()` is plain membership in `rwep[]` only -- the
  BULLWHIP lives in `hwep[]`, and `select_rwep` can still throw an EGG,
  a BOULDER or (for Kops) a CREAM_PIE without any `rwep[]` entry.
* `kebabable`, `practice_needed_to_advance`, `oc_hitbon`, `P_NONE`-as-
  slot-0 and the `WEPTOOL` double-store were each mislabeled by a
  comment in this file; the numbers (hitval/dmgval/abon/dbon/skill
  tables) were all correct.

## test_web.py (see `SESSIONLOG_test_web.md`)

The tiled window port, not the turn engine.  Two halves: the atlas (pure
arithmetic over NetHack's art files, all checkable) and the server
(port-only).  Reusable C facts:

* **The atlas is three art files concatenated** in `util`/`win/share`
  order: `win/share/tile2bmp.c` 116-119 lists
  `{"monsters.txt", "objects.txt", "other.txt"}`, "monsters must be first
  because main uses it twice".  Counts are the **last `# tile N` index + 1**:
  monsters 789 (last `# tile 788 (invisible monster, nogender)`), objects
  483 (482 = `splash of venom`), other 243 (242 = `sokoban walls trwall`);
  total **1515**.  So block bases are `MONSTER_BASE` 0, `OBJECT_BASE`
  **789**, `OTHER_BASE` **1272**.  `TILE_X`/`TILE_Y` 16
  (`win/share/tile.h` 28/31), `TILES_PER_ROW` 40 (`include/tile2x11.h` 24),
  and the blit rect is `(tile % TILES_PER_ROW, tile / TILES_PER_ROW)`
  (`win/X11/winmap.c` 1570-1571 -- note **win/X11**, there is no
  `src/winmap.c`).
* **`other.txt` is defsym.h's cmap order with the altar expanded to five
  tiles**: symbols 0..32 are art 0..32, `S_altar` (33) becomes art 33..37
  (unaligned / chaotic / **neutral 35** / lawful / other), and every later
  symbol is shifted by +4 (`S_grave` 34 -> 38, `S_pit` 59 -> 63,
  `S_trapped_chest` 73 -> 77).  The neutral tile is C's choice:
  `cmap_to_glyph` maps `S_altar` to `altar_to_glyph(AM_NEUTRAL)`
  (display.h 625).  The art names use the `PCHAR2` *alternate* strings
  ("corridor", "staircase up"), which is why they read like the C table.
* **C's `MAXPCHARS` is 88, not 74**: `defsym.h` numbers run 0..73 for cmap
  A + B, then the four beams 74..77, then cmap C 78..87 ending at
  `S_goodpos` 87 (`include/sym.h` 29-34).  A port whose cmap enum stops at
  `S_trapped_chest` has 74 entries -- a port constant, not a C one.
* **object classes 0..17 ARE the art's generic tiles**: `RANDOM_CLASS = 0`
  then defsym.h gives `WEAPON_CLASS` 2 ... `VENOM_CLASS` 17,
  `MAXOCLASSES` 18 (objclass.h 136-142), matching `objects.txt` tile 0
  `strange object`, 1 `strange / generic strange`, 2 `weapon / generic
  weapon`, 17 `venom / generic venom`.  C's `obj_to_glyph` itself is
  per-*otyp* (display.h 963-968: statue / corpse / `obj_is_generic`
  cases); the class tile is only the generic fallback.
* **The art keeps pairs for monsters the build does not compile in**, which
  is the only reason `2*monsndx + female` needs an offset table.  The row
  table is `mons_init[]` in **`include/monsters.h`**, not `src/monst.c`
  (which only `memcpy`s it, monst.c 69-76).  Two live examples: `Cerberus`
  sits inside `#ifdef CHARON` (monsters.h 311-321) and `CHARON` is defined
  nowhere in the tree; `beholder` sits inside `#if 0 /* not yet
  implemented */` (367-377).  Hence row 26 = hell hound (art 52/53) but
  row 27 = **gas spore** (art 56/57) -- the Cerberus pair 54/55 is spare.
  789 tiles = 2*394 pairs + 1, and 394 - 383 rows = **11** spare pairs.
* **`glyph_to_mon` answers `NUMMONS`** for anything unclassified ("final
  NUMMONS is legal array index because of trailing fencepost entry",
  display.h 775-793) -- so C never has to draw a monster with no art, and
  a fallback tile for a bad index is a port model.  `mon_to_glyph` is
  `what_mon(monsndx(mon->data), rng)` + the `mon->female` offset
  (display.h 554-556).
* `map_all_unexplored` -- the "fresh screen" fill -- is
  `win/X11/winmap.c` 1172-1205: `GLYPH_NOTHING` in column 0 and
  `GLYPH_UNEXPLORED` everywhere else, both turned into a `tileidx` through
  `map_glyphinfo`.
* **`getobj` is the question engine** (`src/invent.c`): the text is
  `"What do you want to %s?"` (:1919) + `" [%s or ?*]"` (:1934), or
  `" [*]"` when the filter allows nothing (:1931-1932) -- `[*]` means "the
  `*` menu", not "the pack's letters".  quitchar -> `pline1(Never_mind)`
  (:1950-1953); `HANDS_SYM` -> `&hands_obj` **only when `allownone`**
  (otherwise `mime_action(word)`, :1955-1958); a letter you do not carry ->
  `"You don't have that object."` + `continue` (:2058-2062); a letter you
  *do* carry but the filter rejects -> `silly_thing()` (:2071-2073), whose
  text is `"That is a silly thing to %s."` (`src/decl.c` 43).  `'-'` is
  `HANDS_SYM` (hack.h 577) and is how C unwields / empties the quiver:
  `dowield` and `ready_weapon` both pass `GETOBJ_PROMPT | GETOBJ_ALLOWCNT`
  (wield.c 378, 537).
* `dozap` is `getobj("zap", zap_ok)` -> `need_dir = oc_dir != NODIR` ->
  `getdir` (zap.c 2652-2667); `doclose` is `getdir` alone (lock.c 974) and
  a doorless square answers "You see no door there." (lock.c 1014-1015).
  `getdir` prompts `"In what direction?"` (cmd.c 3996), refuses a non
  direction with `"What a strange direction!"` + `return 0`
  (cmd.c 4116-4119), and keeps `'<'`/`'>'` as up/down (proved by the
  prefix branch at 4213-4217).
* **The command table's letters** (`src/cmd.c` `cmdlist[]`): `','` pickup
  (1805) -- **`'g'` is `"rush"`, a movement prefix** (1845); `'#'` is
  `doextcmd()` (455, 1675); `'c'` close (1701) vs `'Z'` cast (1695);
  `'A'` takeoffall (1894), `'T'` takeoff (1892), `'X'` twoweapon (1919),
  `'x'` swap (1890), `'p'` pay (1801), `'.'` wait (1936), `'>'`/`'<'`
  down/up (1709/1923).  A front-end's own keys (arrows, Enter, `g` for
  pickup) are front-end choices, not C's.
* `You("are now wearing %s%s.")` is `src/do_wear.c` 96, so the port's
  "You are now wearing the leather cloak." is C's line verbatim.

## test_wield.py (see `SESSIONLOG_test_wield.md`)

* **two-weapon permission is an ATTACK-TABLE test, not a skill.**
  `could_twoweap(ptr)` = more than one of `mattk[0..2]` is `AT_WEAP`
  (mondata.h 123-132), applied to `gy.youmonst.data` (wield.c 770) --
  i.e. the hero's *role monster row* (`u.umonnum`), not
  `P_TWO_WEAPON_COMBAT`.  Both-`AT_WEAP` roles: archeologist, barbarian,
  knight, rogue, samurai, tourist, valkyrie; one only: cave dweller,
  healer, monk, cleric, ranger, wizard (monsters.h 3345-3460).  So a
  **Ranger or Monk cannot dual-wield in C and a Knight can**, whatever
  their role's skill table says.  `P_TWO_WEAPON_COMBAT` (skill type 36)
  only prices the attack: to-hit `-9/-7/-5/-3` and damage
  `-3/-1/0/+1`, each min'd with the weapon's own skill (weapon.c
  1531-1582, 1643-1700).
* **the `getobj` answer enum has the exclusions on the negative side**:
  `GETOBJ_EXCLUDE = -3`, `GETOBJ_EXCLUDE_NONINVENT = -2`,
  `GETOBJ_EXCLUDE_INACCESS = -1`, `GETOBJ_EXCLUDE_SELECTABLE = 0`,
  `GETOBJ_DOWNPLAY = 1`, `GETOBJ_SUGGEST = 2` (hack.h 510-539).  Any port
  that returns 0/1 for downplay/suggest has renamed the pair -- check the
  branch ORDER against `ready_ok` (wield.c 296-332) and `wield_ok`
  (334-347) instead of the numbers.
* **`wield_ok` refuses only gold**: `GETOBJ_EXCLUDE` for COIN_CLASS,
  `SUGGEST` for WEAPON_CLASS/weptool, **`DOWNPLAY` for everything else**
  -- so C happily wields a potion and just marks `gu.unweapon` so melee
  says "you begin bashing" (wield.c 128-134).  `wield_tool` (686-763) is
  the #rub/#apply path and has nothing to do with the (w)ield command.
* **gold has its own refusal message**: getobj's guard
  `obj_ok(otmp) <= GETOBJ_EXCLUDE` prints `You("cannot %s gold.", word)`
  -> "You cannot wield gold." (invent.c 2007-2014), while a non-gold
  `GETOBJ_EXCLUDE` object goes through `silly_thing()` -> "That is a
  silly thing to wield." (invent.c 2071-2073, decl.c 43).  A single
  "You can't wield that." for both is a port-wide rendering.
* **`delobj` does NOT clear a worn/wielded slot**: it only
  `obj_extract_self` + `obfree`s (invent.c 1429-1462); `obfree` does not
  call `setnotworn` either.  The clear is the caller's
  (`useup` -> `useupall` -> `setnotworn`, invent.c 1311-1317; trap.c
  4507 for destruction).  `setnotworn` is also where a destroyed
  `uwep`/`uswapwep` ends two-weapon combat (worn.c 158-159), the other
  silent clear being `setworn`'s, for the object being DISPLACED
  (worn.c 90-91).  A port that folds the setnotworn half into its delobj
  is fine; a citation that says "delobj's setnotworn" is not.
* **the wielded / alternate / quivered annotations** (objnam.c
  1571-1631): `W_WEP` -> "(weapon in right hand)" ("wielded in" while
  dual-wielding, "tethered to" for an aklys), and for a *stack*, ammo or
  missile simply "(wielded)"; `W_SWAPWEP` -> "(wielded in left hand)"
  only while `u.twoweap`, else "(alternate weapon; not wielded)".
  `URIGHTY` is a handedness field (you.h 564), not "always right".
* **the weld line has a hand word**: `"The " + aobjnam(wep,"weld") +
  " itself to your " + (right-handed ? "dominant right " : "dominant
  left ") + "hand!"` for one-handed items, and `makeplural(hand)` with
  no dominant-word for `bimanual` ones (wield.c 196-209).  `weldmsg`
  (1064-1080) does *not* add the dominant word and only pluralises for
  bimanual, but its `Yobjnam2` -> `aobjnam` DOES prepend the stack
  count ("Your 3 daggers are welded to your hand!", objnam.c 2273-2287).
* **C's turn costs around the slots**: `ready_weapon` returns
  `ECMD_TIME` for a real wield *and* for a real unwield, `ECMD_OK` for
  "already bare handed" (wield.c 175-195); `doquiver_core` is **free**
  unless it unwielded the primary or ended two-weapon combat
  (670-683); `dotwoweapon` costs a turn only when
  `rnd(20) > ACURR(A_DEX)` on the way ON and never on the way OFF
  (848-869).  A port that charges one turn per command is modelling
  something else.
* **`W_*` bits** (prop.h 101-127): `W_ARM` 0x1, `W_ARMC` 0x2, `W_ARMH`
  0x4, `W_ARMS` 0x8, `W_ARMG` 0x10, `W_ARMF` 0x20, `W_ARMU` 0x40,
  `W_ARMOR` = 0x7f, `W_WEP` 0x100, `W_QUIVER` 0x200, `W_SWAPWEP` 0x400,
  `W_ACCESSORY` = rings/amulet/tool, `W_SADDLE` 0x100000.  The three
  weapon slots are mutually exclusive by construction (wield.c header
  comment) and `doswapweapon`'s degenerate case is
  `uwep == oldwep` == both NULL (wield.c 491-493), which is why the
  nothing-to-do swap prints only "You are already bare handed."

## test_worldgen.py (see SESSIONLOG_test_worldgen.md)

The demo scene (`new_world`) is port-only; these are the C facts the
suites keep re-using:

* **`skill_init()` gives a held weapon `P_BASIC`, not the role table's
  value.**  Order (weapon.c 1738-1781): every skill
  `P_ISRESTRICTED` -> every non-ammo weapon *in the pack* `P_BASIC`
  (1750-1761) -> the role table sets `P_MAX_SKILL` and turns a
  still-restricted entry into `P_UNSKILLED` (1773-1781).  So a level-1
  hero is BASIC with the weapon in hand and the table entry is a
  *ceiling*.  `P_SHORT_SWORD` has ceiling `P_SKILLED` for
  Cleric/Knight/Valkyrie (u_init.c 330/351/529) and `P_EXPERT` for the
  Rogue (417).  Any port that reports the ceiling as the current level
  is modelling, not porting.
* **the hero's permonst row is `mons[u.umonnum]`, never `PM_HUMAN`**:
  `u.umonnum = u.umonster = gu.urole.mnum` (u_init.c 991), and
  `set_uasmon` does `gy.youmonst.data = &mons[u.umonnum]`
  (polyself.c 40-43).  `PM_HUMAN` is `G_NOGEN` and exists "for corpses"
  (monsters.h 2598-2601) -- but it is a real row with ac 10 and it is
  the *role* rows, not it, that a human hero uses; all thirteen role
  rows are `LVL(10, 12, 10, ...)` (3345-3460), so the AC-10 base is the
  same either way.
* **`passiveum` takes the FIRST `AT_NONE`/`AT_BOOM` slot**, it does not
  scan for a damaging one (mhitu.c 2448-2460): `damn` -> `d(damn,damd)`,
  else `damd` -> `d(mlevel+1,damd)`, else 0.  `PM_HUMAN` is one
  `AT_WEAP (1d6)` + five `NO_ATTK` (monsters.h 2602-2603), and
  `NO_ATTK` is `{0,0,0,0}` (monst.c 17) with `AT_NONE == 0`
  (monattk.h 12), so the scan lands on a 0-dice slot.
* **`pmnames[2]` is NEUTRAL, not female** (`enum mgender { MALE,
  FEMALE, NEUTRAL }`, monflag.h 214) and `NAM(x)` fills only index 2
  (`{0,0,x}`, monst.c 32).
* **`owt` has two C stamping points**: `mksobj`'s last statement
  (`otmp->owt = weight(otmp)`, mkobj.c 1257) and
  `ini_inv_adjust_obj`'s re-stamp after quan/spe/blessedness
  (u_init.c 1248).  `weight()` = oc_weight x quan with special cases and
  a `((int) quan + 1) >> 1` floor, so it is never 0 for quan >= 1
  (mkobj.c 1903-1991).  Weapon/armor oc_weight and a_c are the
  `wt` / `ac` arguments of the `WEAPON` / `ARMOR` macros
  (objects.h 114-119, 422-427), e.g. DAGGER 10, CHAIN_MAIL a_c 5.
* **a role's starting item**: `{typ, spe, class, quan_min, quan_max,
  bless}` trobj rows (u_init.c 54-145), and `ini_inv_adjust_obj` forces
  `obj->cursed = 0` (1223), sets `spe` only when `trspe != UNDEF_SPE`
  (1233), and sets `blessed` only when `trbless != UNDEF_BLESS` (1243)
  -- so a starting short sword is a +0 uncursed one (Rogue, 134).
* **`find_ac()`** (do_wear.c 2471-2525): base `mons[u.umonnum].ac`,
  minus `ARM_BONUS` of each worn slot, minus `spe` of a WORN
  `RIN_PROTECTION` (2492-2495) -- an unworn +1 ring does not change the
  AC -- then `- u.ublessed` / `- u.uspellprot` and an `AC_MAX` cap.
  Called once at birth from `u_init_skills_discoveries` (u_init.c 1413).
* **`init_uhunger()` is 900 / `NOT_HUNGRY`** (eat.c 129-130; the enum
  `SATIATED 0 .. STARVED 6`, hack.h 564-572).
* **`newpw()`'s initial draw is conditional**: at `u.ulevel == 0` it
  adds `rnd(role.enadv.inrnd)` if non-zero and `rnd(race.enadv.inrnd)`
  if non-zero (exper.c 49-54), and `newpw()` is called once from
  `u_init` (997).  A human's race energy `inrnd` is 0
  (`{1,0,2,0,2,0}`, role.c 601), so a caster role costs exactly one
  draw -- which is what a "the wiring adds one draw" claim is worth.

## test_worldgen_generators.py (see `SESSIONLOG_test_worldgen_generators.md`)

* **The door command pair, line by line** (`src/lock.c`):
  `doopen` 771-776 (a wrapper for `doopen_indir(0, 0)`), `doopen_indir`
  780-923, `obstructed` 925-953, `doclose` 957-1051.
  - open: hands (788), pit (794-818), `Confusion || Stunned` costs the
    turn (825-826), `portcullis || !IS_DOOR` -> "There is no obvious way
    to open the drawbridge." / "The drawbridge is already open." /
    "<Feels|Seems> like something lootable over there." / `You("%s no
    door there.", Blind ? "feel" : "see")` (841-852).
  - then `if (!(door->doormask & D_CLOSED))` -> a switch whose `mesg`
    goes into `pline("This door%s.", mesg)` (855-875): D_BROKEN
    " is broken", D_NODOOR "way has no door", D_ISOPEN " is already
    open", default (locked) " is locked".  **A bit test, not equality**,
    so D_CLOSED|D_TRAPPED is a *closed* door.
  - `verysmall` -> "You're too small to pull the door open."
    (898-901); the roll is `rnl(20) < (ACURRSTR + A_DEX + A_CON) / 3`
    (904) -> "The door opens." (906) or "The door resists!" (919); both
    branches `return ECMD_TIME` (922).
  - `doopen_indir` also *learns* things and charges a turn for a glyph
    change (831-839), and Confusion/Stunned charge one outright
    (825-826) -- so a refused open is not always free.
  - trapped door: `b_trapped("door", FINGER); doormask = D_NODOOR;`
    then `add_damage` in a shop (907-911).  `b_trapped` (trap.c
    6695-6710) is "KABOOM!!  The %s was booby-trapped!" +
    `rnd(5 + (lvl < 5 ? lvl : 2 + lvl / 2))` hp + wake_nearby +
    `make_stunned`.  There is **no** "A trap on the door goes off!" line
    anywhere in C.
  - close: D_NODOOR first, then `obstructed()` ("%s blocks the way!"),
    then D_BROKEN, then `D_CLOSED | D_LOCKED` -> "This door is already
    closed.", then the `rn2(25) < (STR+DEX+CON)/3` roll -> "The door
    closes." / "The door resists!" (1020-1051).  **The two rolls use
    different dice**: `rnl(20)` to open, `rn2(25)` to close.
* **`closed_door()` is `IS_DOOR(typ) && (doormask & (D_LOCKED |
  D_CLOSED))`** (monmove.c 2182-2187) -- it is a *function* in this tree,
  not the 3.6 macro, and a locked door IS closed.  It is what
  `accessible()` (2189-2196) and the hero's walk-into-a-door test
  (hack.c 1075) use, so `doors.closed_door()` answering D_CLOSED only is
  a PORT MODEL: it is the question `doopen_indir` asks first
  (lock.c 855), not C's function.  `Map.is_walkable` uses
  `Tile.is_door_open()`, which does include D_LOCKED, so the two do not
  contradict each other -- but nothing may reuse the helper as
  `closed_door`.
* **`does_block()`'s door arm** is `doormask & (D_CLOSED | D_LOCKED |
  D_TRAPPED)` (vision.c 165-169): D_ISOPEN, D_BROKEN and D_NODOOR are
  see-through, D_TRAPPED *alone* is opaque (mask table pinned in
  `test_vision.py`).
* **the depth-gated level content** (`src/mklev.c`): `maybe_sdoor`
  (1796-1800) is `depth(&u.uz) > 2 && !rn2(max(2, chance))`; the ONE
  random special room is picked at 1347-1378 -- shop only when
  `u_depth > 1 && u_depth < depth(&medusa_level) && svn.nroom >=
  room_threshold && rn2(u_depth) < 3` (a *3-in-depth* chance, and
  `room_threshold` is 3, or 4 on a branch level / +1 for a vault,
  1309-1331), then court > 4, leprechaun hall > 5, zoo > 6, temple > 8,
  beehive > 9, morgue > 11, anthole > 12, barracks > 14, swamp > 15,
  cockatrice nest > 16.  There is **no `max_lev - 5` shop rule** in 5.0
  -- that shape is a remembered 3.6/older-tree fact.
* **`fill_ordinary_room` (mklev.c 938-1171) contents, in order**:
  monster `if ((u.uhave.amulet || !rn2(3)) && somexyspace())` ->
  `makemon(NULL, MM_NOGRP)` (+ a WEB under a giant spider) 974-979;
  traps `x = 8 - level_difficulty()/6`, min 2, `while (!rn2(x) &&
  ++trycnt < 1000)` 980-985; gold `!rn2(3)` 986-987; fountain `!rn2(10)`,
  sink `!rn2(60)`, altar `!rn2(60)`, grave `!rn2(80 - 2*depth)` 990-1000;
  statue `!rn2(20)` via `mkcorpstat(STATUE, ..., CORPSTAT_INIT)`
  1002-1006; bonus item 1026-1128; a box/chest `!rn2(nroom*5/2)`
  1131-1139; graffiti `!rn2(27 + 3*abs(depth))` 1141-1155; and last a
  RANDOM_CLASS object `!rn2(3)` plus repeats `while (!rn2(5))`
  1157-1170.  Every position is `somexyspace` -> ROOM/CORR/ICE only.
* **`rndmonst()` reads the depth** (`level_difficulty()` -> min/max
  monster level, makemon.c 1650-1671), which is what makes a monster
  table "depth-dependent".

## test_worn.py (see `SESSIONLOG_test_worn.md`)

- **the AC formulas, exactly**: `ARM_BONUS(obj) = a_ac + spe -
  min(greatest_erosion(obj), a_ac)` (hack.h 1543-1545) with
  `greatest_erosion` = MAX of `oeroded`/`oeroded2` (obj.h 126, so rust
  and corrosion cost the same); `find_ac` (do_wear.c 2471-2525) starts
  from `mons[u.umonnum].ac`, subtracts one `ARM_BONUS` per armor slot
  (arm, cloak, helm, **boots, shield, gloves**, shirt -- 2478-2491),
  `uleft->spe`/`uright->spe` for RIN_PROTECTION, a flat 2 for a worn
  AMULET_OF_GUARDING, `u.ublessed` **only while `HProtection &
  INTRINSIC`** and `u.uspellprot` always, then caps `abs(uac)` at
  `AC_MAX` = 99 (you.h 472).  A monster's AC is `find_mac`:
  `mon->data->ac` minus the same bonuses for objects whose `owornmask`
  meets `mon->misc_worn_check`, amulet flat 2, same cap (worn.c
  716-736); rings/eyewear are never worn by monsters (738-740).
- **`AC_VALUE(AC) = AC >= 0 ? AC : -rnd(-AC)`** (hack.h 1555) and
  `ac_value` is NOT the `AC_MAX` clamp: positive is the identity with no
  draw, negative rolls `rnd(|AC|)`.
- **a weapon row's `a_ac` is its hit bonus**: `a_ac` shares the `oc1`
  union slot, and `WEAPON(...)` puts `hitbon` there (objects.h 114-119),
  so `ARM_BONUS(short sword)` is 0+spe, not "armor only".
- **`wearing_armor` != `is_worn`**: the first is the 7 armor slots
  (invent.c 2148-2153), the second is `W_ARMOR|W_ACCESSORY|W_SADDLE|
  W_WEAPONS` (2155-2161), so C calls a wielded weapon "worn" but not
  "armor".
- **`which_armor`'s hero branch is 7 slots wide** (worn.c 1008-1027:
  W_ARM..W_ARMU, otherwise `impossible("bad flag in which_armor")`);
  only the *monster* branch scans `minvent` for any flag.  A port that
  answers `which_armor(w, hero, W_RING)` is generalising.
- **`takeoff_order[]`** (do_wear.c 17-21), outer layer first:
  WORN_BLINDF(`W_TOOL`), W_WEP, WORN_SHIELD, WORN_GLOVES, LEFT_RING,
  RIGHT_RING, WORN_CLOAK, WORN_HELMET, WORN_AMUL, WORN_ARMOR,
  WORN_SHIRT, WORN_BOOTS, W_SWAPWEP, W_QUIVER, 0.
- **the 'A' command is a multi-turn OCCUPATION, not one turn**:
  `doddoremarm` returns ECMD_OK ("the time ... is already completely
  accounted for in take_off()", 3052-3056); `take_off` unwears one item
  per pass (2906-2921) charging `objects[otyp].oc_delay` (2975-2976) plus
  a cloak-swap kludge for a suit (2941-2942), and finishes with "You
  finish disrobing." / "You finish disarming." (2927, 3044-3049).
  Selection happens earlier: `menu_remarm` lists every `is_worn` item
  and `select_off`s each pick (3126-3133).
- **two different refusals, two different call paths**: `You_cant("take
  that off without taking off your %s first.")` (simple names, cloak
  then `" and "` + suit) is `armor_or_accessory_off`, i.e. **'T' only**
  (1777-1798).  On 'A', `select_off`'s suit/shirt block instead says
  `You("cannot %s to take off %s.", "remove your cloak" | "remove your
  suit" | "release your sword", the(xname(otmp)))` (2758-2777).
- **`cursed()` is a function with a message** (do_wear.c 1891-1917):
  `(otmp == uwep) ? welded(otmp) : otmp->cursed` -> `You("can't.  %s
  cursed.")` -- DOUBLE space, and "They are cursed." for boots, gloves,
  LENSES and any stack (1901-1902).  It is the `select_off` basic curse
  check (2784), so a cursed item is refused **with a message** on both
  'T' and 'A' (no `impossible()`, no silence), and it sets `bknown`.
- **wear/take-off time and wording come from `oc_delay`**: chain mail 5,
  low boots 2, gauntlets/leather gloves 1, helmet 1, leather cloak 0,
  elven cloak 0, Hawaiian shirt 0 (objects.h 444-701).  With a delay C
  says "You finish your dressing maneuver." (2395-2399) / "You finish
  taking off your <simple name>." (1923-1972); `off_msg`'s "You were
  wearing %s." (`doname` -> "a chain mail") only runs in the no-delay
  arm (1973-2005) and in the 'A' loop (2911-2912).
- **`canwearobj`'s branch order for a suit is cloak FIRST**
  (2178-2188): `uarmc` -> "cannot wear armor over a %s", then `uarm` ->
  "are already wearing some armor".  The shirt branch's noun is
  `(uarm && !uarmc) ? "armor" : cloak_simple_name(uarmc)` (2164-2166).
  A worn suit is never named ("some armor"), a worn helm is
  `helm_simple_name` -> "helm"/"hat", a cloak is `cloak_simple_name` ->
  "cloak"/"robe"/"wrapping"/"apron", a suit in the take-off message is
  `suit_simple_name` -> "mail"/"jacket".
- **`already_wearing()` ends with '!' for `c_that_`**
  ("You are already wearing that!", 2010-2014); every other call ends
  with '.'.  `You_cant` is literally "You can't " (pline.c 403-411).
- **the ring hand is a PROMPT**: `uleft` -> RIGHT_RING, `uright` ->
  LEFT_RING, else "Which ring-finger, Right or Left?" (2264-2288);
  "There are no more ring-fingers to fill." only when *both* are full
  (2258-2262).
- **`count_worn_stuff` never counts weapons** (1732-1766): it fills
  `Narmorpieces` (helm, shield, gloves, boots + ONE of cloak/suit/shirt,
  the outermost) and `Naccessories` (2 rings, amulet, blindfold).
- **`inaccessible_equipment` is the covering check**, not swallowing:
  suit under cloak / shirt under suit-or-cloak / ring under gloves,
  gated by `BLOCKSACCESS(x) = anycovering || (x->cursed && x->bknown)`,
  message "You need to take off X to Y Z." (3338-3400).
- **two-weapon teardown wording**: `setworn` clears `u.twoweap`
  silently (worn.c 90-91, 158-159); `do_takeoff`'s W_WEP arm says "You
  are no longer wielding either weapon." or "You are <empty_handed()>."
  (2831-2838, `empty_handed` = "bare handed" for a gloveless humanoid,
  wield.c 157-166); W_SWAPWEP says "You [are ]no longer [wielding two
  weapons at once|have a second weapon readied]." chosen off a
  **per-call** `was_twoweap` (2827, 2839-2843).  `untwoweapon`'s
  "can no longer wield two weapons at once" (wield.c 82, 911-919) is a
  different message and not on this path.

## test_zap.py (see `SESSIONLOG_test_zap.md`)
- **`rn1(x, y)` in THIS tree is `rn2(x) + y`** (hack.h 1552), not the old
  `rnd(x) + y - 1`.  So `rn1(7, 7)` is 7..13 and `rn1(5, 4)` is 4..8 -- a
  citation that copies the classic `rnd(x)+y-1` reading is off by one at the
  top end.  Check the macro before writing any `rn1` range.
- **the wand road**: `dozap` (zap.c 2641-2697) -> `zappable` (2527-2536, the
  `spe--`) -> `getdir` (2667) -> `weffects` (3444-3490) -> `ubuzz`/`dobuzz`
  (4793-5051) -> `zhitm` (4251-4412).  **The charge is spent in `zappable`,
  before the direction is even asked**, so a cancelled `getdir` or a beam that
  hits nothing still costs a charge.  A 1-charge wand ends at `spe == 0` and
  **stays in the pack**: `useupall` runs only when `obj->spe < 0` after the
  zap (2691-2693), i.e. after a *wrested* charge from an empty wand
  (`spe == 0` -> `rn2(WAND_WREST_CHANCE)`; 121, hack.h 1428).  Generated RAY
  wands start with `rn1(5, 4)` = 4..8 charges (mkobj.c 1123-1124).
- **`nd` is 6 for every RAY wand except magic missile** (2):
  `otyp >= WAN_MAGIC_MISSILE && otyp <= WAN_LIGHTNING` (zap.c 3477-3479), and
  the six are contiguous + all `oc_dir == RAY` in objects.h 1488-1500.  The
  per-type damage is then `d(nd, 6)` -- fire **6d6** (4279), not a flat 6, and
  sleep `d(nd, 25)` = **6d25** (4310).
- **`dobuzz` does not stop at a monster** (`range -= 2`, 4965); only the
  fireball and the Riders break.  Every step also rolls `zap_hit`
  (`chance = rn2(20)`, then `3 - chance < AC_VALUE(ac)`, or `rnd(10) < ac` on
  a 0, 4718-4734) and bounces off a map edge / STONE square instead of
  stopping (4848-4849).  A port with a straight one-line beam models none of
  that.
- **`sleep_monst` paralyzes, it does not put to sleep** (mhitm.c 1222-1246):
  `mcanmove = 0`, `mfrozen = min(amt + mfrozen, 127)`, never `msleeping`
  (that is only the `amt <= 0` arm).  `resists_sleep || defended(AD_SLEE) ||
  resist(mon, how, 0, NOTELL)` -> shield only.  The **wand's** `how` is
  `WAND_CLASS`; the sleeping-gas trap passes `-1`, which skips `resist()`
  (trap.c 1587, `rnd(25)`), and the potion passes `POTION_CLASS`
  (potion.c 1804, `rnd(12)`).  `bhitm`'s `case WAN_SLEEP` is the **broken
  wand** arm `d(1 + spe, 12)` (zap.c 480-489), not the ray.
- **"falls asleep" is never the wand's line**: the potion says
  "%s falls asleep." (potion.c 1805), the trap "%s suddenly falls asleep!"
  (trap.c 1588), while a zapped monster only gets `hit()`'s generic
  "%s %s %s%s" (3569-3582) with `exclam(0)` = "." (3563-3566).
- **`shieldeff()` prints NOTHING** (display.c 1109-1124) -- it is sparkle
  glyphs.  So every "X resists" message a port shows for a *monster* on the
  zap path is a port rendering; C's monster-side lines are the generic
  `hit()`/`miss()` (plus "You seem unaffected." in `zapyourself`, 4509, and
  mthrowu's acid-venom line, 436, which are other paths).
- **death ray**: `mon->data == &mons[PM_DEATH]` -> `healmon` (Death is HEALED
  and grows, 4315-4321); else `nonliving(ptr) || is_demon(ptr) ||
  is_vampshifter(mon) || resists_magm(mon)` -> nothing (4322-4327); else
  `tmp = mon->mhp + 1` -- instant kill, no saving throw (4354).
  `nonliving` = `is_undead || ptr == &mons[PM_MANES] || is_golem ||
  mlet == S_VORTEX` (mondata.h 218-220), i.e. **seven** escapes in all, not
  the three a port usually keeps.
- **`is_demon(ptr)` is `mflags2 & M2_DEMON`, not `mlet == S_DEMON`**
  (mondata.h 110).  The Riders are S_DEMON without the bit (monsters.h
  3141-3143), and the djinni (3188-3194) is S_DEMON with
  `MR_POISON | MR_STONE` only.  **Fire resistance is a ROW flag**:
  `resists_fire(mon)` = `Resists_Elem(mon, FIRE_RES)` (monst.h 286) tests
  `(mresists | mextrinsics | mintrinsics) & MR_FIRE` plus artifacts and worn
  dragon armor (mondata.c 129-172) -- every M2_DEMON row happens to carry
  MR_FIRE, so "demons resist fire" usually looks right and is still not the
  rule.
- a missing wand never reaches the zap switch: `zap_ok` accepts WAND_CLASS
  only (zap.c 2631-2637) and getobj prints "You don't have anything to zap."
  (invent.c 1912-1914) before `dozap` returns ECMD_CANCEL -- no turn spent.

## test_zoo.py (see `SESSIONLOG_test_zoo.md`)

- **`mkzoo()` only CLAIMS a room** (`rtype` + `needfill = FILL_NORMAL`,
  mkroom.c 243-254); the stocking is `fill_special_room` at the end of
  `makelevel` (mklev.c 1417-1421, "Fill all special rooms now, regardless of
  whether this is a special level, proto level, or ordinary level").  A test
  that expects monsters after `mkzoo` alone is pinning the wrong function.
- **`fill_zoo` has TWO switches and they are not the same list.**  The
  per-square one (323-419) arms ZOO/LEPREHALL (gold), MORGUE, BEEHIVE,
  BARRACKS, COCKNEST, ANTHOLE; the level-flag one (420-451) arms COURT,
  BARRACKS, ZOO, MORGUE, SWAMP, BEEHIVE -- so **ANTHOLE / COCKNEST /
  LEPREHALL set no flag**, and `fill_special_room`'s own flag switch
  (sp_lev.c 2779-2804: VAULT/ZOO/COURT/MORGUE/BEEHIVE/BARRACKS/TEMPLE/
  SWAMP) agrees.
- **the gold budget is per DRAW, not per square, and `rn1` is off by one
  from the classic tree**: `goldlim = 500 * level_difficulty()`; for each
  stocked square `distval = dist2(sx, sy, fdoor)` (already the squared
  distance) and `i = sq(distval)`; `if (i >= goldlim) i = 5 *
  level_difficulty()`; `goldlim -= i`; `mkgold(rn1(i, 10), sx, sy)`.
  This tree's `rn1(x, y)` is `rn2(x) + y`, so a pile is `[10, i + 9]`.  A
  **doorless** room takes `i = goldlim`, which always trips the clamp, so it
  is `rn1(5 * depth, 10)` on every square; and `pick_room` accepts a
  doorless room only `!rn2(5)` (1 in 5), otherwise it wants `doorct == 1`.
  `mkgold()` merges into an existing pile at the square (mkobj.c 2018-2035).
- **the door-adjacent skip is a whole ROW/COLUMN, not one square**: the
  four-clause test at mkroom.c 332-339 keys on `sy == ly && door.y == ly - 1`
  (etc.) without looking at the other coordinate, so a top-wall door costs
  the entire row under it (10 squares of a 10x7 room).
- **the court monarch is placed BEFORE the loop, so it can be the 61st
  monster**: `mk_zoo_thronemon` uses `somexyspace()` (any free ROOM square
  of the rectangle, which includes the door-skipped row), and the loop's
  `makemon()` at that square returns 0 because makemon refuses an occupied
  square without `MM_ADJACENTOK` (makemon.c 1193-1200; the call passes
  `MM_ASLEEP | MM_NOGRP`).  Count = stocked squares + (1 if the monarch
  landed off them).  The THRONE terrain is written at that square *after*
  the loop (`levl[tx][ty].typ = THRONE`, 423), so it cannot skip anything.
- **`mk_zoo_thronemon`'s ruler is `rnd(level_difficulty())`** with
  `>9 ogre tyrant / >5 elven monarch / >2 dwarf ruler / else gnome ruler`
  (256-273) -- at depth 5 only gnome/dwarf exist.  It also gets
  `msleeping = 1`, `mpeaceful = 0`, `set_malign`, `mongets(MACE)`.
- **`squadmon()` draws `rnd(80 + level_difficulty())` against cumulative
  `cpro` 80/95/99/100** (817-847), so the nominal "soldier 80 / sergeant 15
  / lieutenant 4 / captain 1" table is *not* the distribution: at depth 5
  the draw caps at 85 and lieutenant/captain are unreachable; the fallback
  `ROLL_FROM(squadprob)` needs `sel_prob >= 100` (depth 20+).  `G_GONE` on
  the picked row -> NULL.
- **`courtmon()` is a class picker ladder, not a species list**:
  `i = rn2(60) + rn2(3 * level_difficulty())`, then `i > 100/95/85/75/60`
  -> `mkclass(S_DRAGON/GIANT/TROLL/CENTAUR/ORC)`, `i > 45/30` -> fixed
  `PM_BUGBEAR` / `PM_HOBGOBLIN`, `i > 15` -> `mkclass(S_GNOME)`, else
  `mkclass(S_KOBOLD)` (792-815).  At depth 5 `i` maxes at 73 (four low
  rungs only); at depth 24 it reaches 130.  **This tree's hobgoblin is
  S_ORC** (monsters.h 734) and the bugbear is S_HUMANOID (494), so the
  depth-5 mlets are `{S_ORC, S_HUMANOID, S_GNOME, S_KOBOLD}`.
- **`mkclass()` has no lower difficulty bound** (makemon.c 1880-1974): the
  only depth gate is `maxmlev = level_difficulty() >> 1`, used for the
  `montoostrong` *break* (1944-1947), so a too-weak species is always a
  candidate; NULL means "no genocidable member of the class", not
  "out of band".  A court monster from a NULL answer is C's
  `makemon(NULL, ...)` = a random anymon (1212-1230).
- **`antholemon()` maps 0 -> soldier ant, 1 -> fire ant, default -> giant
  ant** (`switch ((indx + trycnt) % 3)`, mkroom.c 501-527) with
  `indx = ubirthday % 3 + level_difficulty()`; the `trycnt` rotation skips
  `G_GONE` species and NULL comes back only if all three are gone.  It is
  draw-free, so every square agrees and birth 0 / depth 5 = giant ant.
- **`morguemon()`'s depth-5 ladder is ghost `i < 20` / wraith `i < 40` /
  `mkclass(S_ZOMBIE)`** with `i = rn2(100)`, `hd = rn2(level_difficulty())`;
  the demon rung needs `hd > 10 && i < 10` and the vampire rung
  `hd > 8 && i > 85`, so neither can fire below depth 9-11.  Every zombie
  class row is S_ZOMBIE (kobold..giant zombie, ghoul, skeleton, monsters.h
  2421-2495).
- **box loot may already be gold, and `add_to_container` MERGES it**
  (mkobj.c 48-56 `boxiprobs[]` has a `COIN_CLASS` row at 7%, `mkbox_cnts`
  draws `rn2(n + 1)` items with `n = olocked ? 7 : 5` for a CHEST, and box
  coins are `rnd(level_difficulty() + 2) * rnd(75)`; the merge is
  `merged()` in add_to_container, 2700-2703).  So the court's royal
  `rn1(50 * depth, 10)` pile can exceed 259 whenever the chest's own loot
  had coins -- a `<= 259` assertion contradicts its own merge note.
- **`mkundead()` is `(level_difficulty() + 1) / 10 + rnd(5)` attempts**
  (mkroom.c 454-475), each `morguemon()` on an `enexto()` square, and the
  `graveyard` flag is set AFTER the loop unconditionally.  `enexto()` never
  answers `<xx, yy>` itself unless `GP_ALLOW_XY` is in the flags
  (teleport.c 242-275), so with `NO_MM_FLAGS` every spawn is a king-move
  neighbour; the `revive_corpses` arm calls `revive()`, which CONSUMES the
  corpse and `makemon()`s the corpsenm (zap.c 1011-1035) -- C gets undead
  either way, so "the square stays empty" is a port model.
- **`fill_special_room` has THREE needfill values** (mkroom.h 94-101):
  `FILL_NONE` 0 returns immediately; `FILL_NORMAL` 1 stocks; **`FILL_LVFLAGS`
  2 stocks nothing but still runs the flag switch** (the switch at
  sp_lev.c 2779 is outside the `if (needfill == FILL_NORMAL)` block).
  VAULT's stocking is `rn1(abs(depth(&u.uz)) * 100, 51)` on *every* square
  of the rectangle, with no space or occupancy check (2761-2766).
- `make_grave()` (engrave.c 1705-1725) refuses a square that is not ROOM/
  GRAVE or that holds a trap, then sets GRAVE and writes a HEADSTONE
  engraving -- so a successful 1-in-5 roll is still not a guaranteed grave.
- `somexyspace()` (mkroom.c 752-766) is `somexy()` + `isok` + `!occupied` +
  typ in {ROOM, CORR, ICE}; it does NOT know about the door-adjacent row
  `fill_zoo` skips, which is what lets a COURT monarch land in it.
