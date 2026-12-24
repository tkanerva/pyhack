**Wave 246 (the gold-stealing arm / steal.c / the extract idiom) lessons**

- **`obj_extract_self` in the port is THREE writes, not two**:
  `carrier = None` + `pos = None` + `inventory.remove(item)`.  C's
  minvent / gi.invent are linked lists the extract unlinks;
  the port's `Monster.inventory` IS the carrier list, so a
  carrier-only extract leaves the item in the OLD owner's inventory
  (the pin caught it: the mhitm half's defender kept the stolen
  stack).  Every port of a C `obj_extract_self` site must spell the
  remove.
- **C's `||` short-circuit decides the draw budget, twice in
  stealgold**: the floor-pile gate (73)
  spends its `rn2(5)` ONLY when a purse exists AND the pile is not
  bigger; the tail (94) spends its `rn2(5)` ONLY when a purse exists
  (`!ygold || rn2(5)`).  Both pins budget the exact draw order: the
  floor-pile pin (bigger pile, purse exists) spends the TAIL draw
  only -- the gate draw is NOT spent.
- **The mhitm AGR_DONE arm sets hitflags ONLY (no `done`)** -- and the
  zeroed damage is what carries it: `_mdamagem`'s `mhm.damage <= 0`
  path returns `mhm.hitflags or M_ATTK_HIT`, which includes the 8.
  Do NOT set `mhm.done = True` (C 2848 sets no `done`; the flag rides
  the zero-damage return).
- **The port has no `add_to_minv`**: C's monster-pack insert is the
  port's `invent.addinv` (its merge walk == C's add_to_minv merge
  walk).  `invent.addinv` RAISES when the item is still carried --
  extract first (see the idiom above).  There is no pack-full raise:
  the hero's `inv_cnt(FALSE) < invlet_basic` test in the uhitm half is
  the only room gate (merge_choice first).
- **`rloc` on the bare 12x8 `make_map` spends TWO draws** (the
  `_rn2(rng, width-1) + 1` x pair + the `_rn2(rng, height)` y pair) on
  the FIRST candidate when it is a free floor square -- the SeqRng
  preset for an rloc pin is `(x, y)` = `(1, 0)`-style pairs; `goodpos`
  draws nothing for a non-eel (`GP_CHECKSCARY`'s onscary stub
  answers False).
- **`MonsterClass` / mlet facts (verified, do not re-grep)**:
  `Monster.mlet` does NOT exist -- the mlet guard reads
  `magr.mdata.mlet == mdef.mdata.mlet` (PerMonst.mlet,
  monst_defs.py 937).  `M_ATTK_AGR_DONE = 0x8` (the port constants in
  `core/mhitu.py` 214-218).  `invent.addinv` is at invent.py 396;
  `merge_choice` 693; `money_cnt` 1661; `findgold` 1673;
  `invlet_basic` 245; `pickup.inv_cnt` 702; `mkobj.splitobj` 865;
  `worn.setnotworn` 339; `drop.dropy` 304; `teleport.tele_restrict`
  265 / `rloc` 148; `monmove.monflee` 3637; `mhitu.hitmsg` 330;
  `attrib.exercise` 653 (A_DEX at 139, ONE rn2(19) draw);
  `display.newsym` 403; `vision.can_see` 1021;
  `mondata.slithy` 953; `hacklib_inflection.makeplural` 428 /
  `s_suffix` 643; `props.has_property` 164 with
  `Prop.LEVITATION=48 / FLYING=49` (objects_defs.py 276-277);
  `world.items_at` (types.py 2601); the gold piece cost is 1000
  (objects_data.py).  The leprechaun row: monst_data.py 2627,
  `Attack(AT_CLAW, AD_SGLD, 1, 2)`; `_row("leprechaun")` works.
- **Tooling**: `mypy_check__run_python`'s `write_text` round-trip is a
  fine bulk-edit tool when `edit_file` needs many small changes (the
  test file's import fixup); pair it with `run_pyflakes` to verify.
  Do NOT write a `SKIP:` marker row for a divergence that has no
  named token -- the token tripwire fails on an invented token (the
  `status-line` draft row); describe such divergences as prose in the
  docstring instead.

