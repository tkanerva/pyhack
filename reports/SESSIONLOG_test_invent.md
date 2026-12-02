# Session log: `tests/test_invent.py` (verified)

Ground truth read: `src/invent.c` -- `invletter_value` 389-399,
`sortloot_cmp` 401-530, `inuse_classify` 67-142 + `inuse_headers` 62-65,
`assigninvlet` 693-732, `inv_rank`/`reorder_invent` 734-769,
`addinv_core1` 959-1005, `addinv_core2` 1024-1049, `addinv_core0`
1055-1148, `addinv` 1151-1155, `carry_obj_effects` 1186-1196,
`useupall` 1310-1317, `useup` 1319-1333, `consume_obj_charge` 1336-1346,
`freeinv_core` 1355-1399, `freeinv` 1401-1409, `delobj`/`delobj_core`
1429-1462, `is_inuse` 2163-2170, `prinv` 2915-2930, `obj_to_let`
2901-2909, `xprname` 2935-2995, `dispinv_with_action` 3004-3043,
`display_pickinv` 3097-3470, `display_inventory` 3473-3499, `dotypeinv`
3872-4078, `doprinuse` 4791-4809, `useupf` 4814-4835, `names[]`/`let_to_name`
4841-4891, `reassign` 4906-4936, `currency` 1545-1554; `src/mkobj.c`
`weight` 1902-1991, `obj_extract_self`/`extract_nobj` 2571-2629,
`splitobj`; `src/shk.c` `delete_contents` 1189-1196, `obfree` 1199-1288;
`src/hack.c` `money_cnt` 4509-4522; `src/u_init.c` 1373-1377;
`src/objnam.c` `mshot_xname` 1089-1102, `xname` tail 1384-1632;
`src/hacklib.c` `ordin` 624-631; `src/options.c` `def_inv_order` 118-122,
`set_menuobjsyms_flags` 7484-7489; `include/defsym.h` 466-485
(class ids), `include/hack.h` 575-587 (`NOINVSYM` '#', `CONTAINED_SYM`
'>', `invlet_basic` 52), `include/objclass.h` 136-142 (`MAXOCLASSES`).

Every **assertion** holds against the C source.  The changes are
documentation (docstrings + one new "Divergences" comment block), plus
one new inline comment on the two `pytest.raises(addinv)` cases.  No
assertion was altered -- and deliberately so for the display group; see
below.

## Corrections made (docstrings that stated C wrongly)

* `test_first_letter_is_a`: the old text claimed "reset_globals leaves
  lastinvnr at -1".  Nothing in 5.0 does: `u_init_inventory_attrs`
  (u_init.c 1375) parks it at **51** ("next inv letter to try to use
  will be 'a'").  'a' still comes out first because the walk's
  `i == invlet_basic -> i = -1` wrap makes 52 equivalent to -1 -> 0.
  The port's `World.lastinvnr = -1` default reaches the same slot.
* `test_a_full_pack_gets_noinvsym`: the walk-termination explanation
  (i returns to `lastinvnr` with `inuse[i]` still set, then 729-730
  answers `inuse[i] ? NOINVSYM : ...`) is now spelled out.
* `test_a_colliding_letter_is_cleared_first`: the collision is cleared
  *inside* the `inuse[]` scan (708-717), which both marks used letters
  and zeroes `otmp->invlet` when another object holds it; 718-720
  early-returns only for a *free* letter.
* `test_lastinvnr_walks_forward_and_wraps`: notes that the 52-slot
  wrap is covered by the full-pack test, not this one.
* `test_a_monster_pack_carries_no_letters`: `assigninvlet` is only ever
  reached through the hero paths (`addinv` / `hold_another_object`); a
  monster's `minvent` is spliced by `mongets`/`initweap` and never gets
  a letter.
* `test_addinv_extracts_the_item_from_the_floor` / `_refuses_an_item_
  that_is_already_carried` / `_refuses_an_item_inside_a_container`: C
  `panic("addinv: obj not free")` (1064-1065) is the truth behind the
  port's `ValueError`; the contained case needs `obj_extract_self`,
  which also re-weighs the container (mkobj.c 2582-2586).
* `test_freeinv_puts_the_item_on_the_carrier_s_square`: **C's freeinv
  does not touch the floor.**  It is `extract_nobj(obj, &gi.invent)` +
  `pickup_prev = 0` + `freeinv_core` + `update_inventory`, leaving
  `obj->where == OBJ_FREE`; the floor placement is the drop path's
  `place_object`.  The port folds it in because its one-place invariant
  has no "free" state (`conftest.assert_item_locations`).  Also
  recorded: `freeinv_core` curses a LOADSTONE on the way out
  (1386-1387) -- not ported.
* `test_useup_takes_one_from_a_stack`: C also clears `obj->in_use`, and
  `weight()` = `quan * oc_weight`, or `(quan + 1) >> 1` when
  `oc_weight` is 0 (mkobj.c 1990) -- which is the hand-built item case,
  hence "3 -> 2" really does change `owt`.
* `test_delobj_finds_the_item_wherever_it_is`: notes the unported
  `obj_resists(obj, 0, 0)` guard (1446-1454) that saves the Amulet, the
  invocation tools and Rider corpses.
* `test_delobj_clears_the_worn_slot` / `_clears_the_wielded_slot`: the
  old text said "delobj's setnotworn".  In C `delobj` never calls it:
  `useupall` does `setnotworn(obj); freeinv(obj); obfree(obj, 0)`
  (1310-1317) and `obfree` only repeats it inside an
  `impossible("obfree: deleting worn obj")` net (shk.c 1279-1286).  A
  port delete therefore has to be the clearing point.
* `test_let_to_name_the_pseudo_letters`: C's `let_to_name(0)` is a
  latent bug -- `strchr(oth_symbols, 0)` matches the terminator and
  answers `oth_names[1]`, past a 1-element array.  Only real callers
  (class ids 1..17, `CONTAINED_SYM`) matter; the port's "Illegal
  objects" for 0 is a port nicety.
* `test_mshot_xname_is_the_volley_name`: the C gate is
  `m_shot.n > 1 && m_shot.o == obj->otyp`; the prefix is
  `"the %d%s "` with `ordin()`'s suffix.
* `test_xprname_is_the_c_letter_line`: with `flags.invlet_constant`
  (default) and a real object, C **ignores** the `let` argument and
  prints `obj->invlet` (2948-2949, 2982-2983); the hands case is a NULL
  obj with let `HANDS_SYM` '-'.
* `test_display_inventory_lists_one_class`: `You have no such objects.`
  is dotypeinv's (`You("have no %sobjects%s.", "such ", "")`,
  4046-4050), not display_pickinv's; "Not carrying anything." is the
  empty-`lets`/empty-pack line (3181-3184).
* `test_display_in_use_is_only_the_worn_and_wielded`: the C filter is
  `is_inuse()` = `carried && (is_worn || tool_being_used)`, i.e. any
  non-zero `owornmask` (worn, wielded, swapped **or quivered**) plus an
  active lamp / attached leash.
* `test_a_gold_pile_shows_its_count_under_coins`,
  `test_the_wallet_line`, `test_doname_counts_a_stack`,
  `test_doname_marks_the_gear_in_use`: exact citations added
  (`def_inv_order`, `money_cnt`, `doprgold`/`currency`, `prinv`'s
  quan-stuffing trick, xname's suffix switch).

## The display group: assertions kept, divergence documented

A new "Divergences" block above `test_doname_counts_a_stack` records
three places where the port's *rendering* is not C's text.  The
assertions were left as the port's answers, because the test items are
hand-built (`otyp == 0`) so C's otyp-driven namer branches have no row
to read:

1. **wield suffix** -- C's `" (wielded)"` is for a stack (quan != 1),
   wielded ammo/missiles, or a wielded non-weapon; a lone non-ammo
   weapon reads `" (weapon in right hand)"` (objnam.c 1571-1621).
2. **enchantment** -- C renders it as a *prefix*, `"%+d "` (1424-1426
   for WEAPON/ARMOR, 1502-1504 for a known charged RING), so
   "+1 ring of protection"; the port prints a trailing `" (+1)"`.
3. **the `*` list** -- C sorts by `inuse_classify`'s rating
   *descending* under `inuse_headers` ("Inventory in use", Accessories,
   Wielded/Readied Weapons, Worn Armor, Miscellaneous), so accessories
   come first; the port reuses the `i`-list class headings.

Also recorded there: C's `display_pickinv` filters on *invlet*
characters (3315) and compares class glyphs only in
`display_inventory`'s canned-key path (3482-3486); the by-class listing
is a different command (`dotypeinv` -> `query_objlist`).  The port
folds both into `display_inventory`.

## Not verified / not verifiable here

`test_the_demo_world_satisfies_the_invariant`,
`test_pickup_and_useup_keep_the_invariant`,
`test_display_inventory_lists_the_demo_pack`,
`test_display_inventory_lists_one_class`,
`test_rendering_does_not_touch_the_pack`: they assert `core.worldgen` /
`core.mkobj` / `core.pickup` behaviour (the demo kit's ids and letters).
Those modules are not readable in this workspace and have no C
one-to-one (the demo level has no C counterpart), so only the pack
mechanics they *exercise* were checked.  The invariant itself
(`assert_item_locations`) is a pure port construct and matches
PLAN-INVENT's one-place rule.
