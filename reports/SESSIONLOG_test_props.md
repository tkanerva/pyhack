# Session log -- `tests/test_props.py`

Static verification against the C ground truth (`../NetHack`).  No port
sources were available (`core/` holds `types.py` only), so nothing was
executed; every claim below comes from the C tree.  The file starts with
`pytest.importorskip("core.props", ...)` because `core/props.py` is the
PLAN-ARMOR.md module; `core/types.py:1173-1177` is the port's own
statement of the model it must implement ("intrinsic properties ... the
worn-gear contribution is computed, never stored
(`core.props.worn_properties` / `has_property`)").

## Ground truth read

| Subject | C site |
| --- | --- |
| the per-property query macros (`Fire_resistance` = `HFire_resistance \|\| EFire_resistance`) | `include/youprop.h` 24-... (Fire 25-28, Blinded 87-93, Clairvoyant 179-182, Invis 195-199, Stealth 206-210) |
| `enum prop_types` order / values | `include/prop.h` 14-82 (`FIRE_RES`=1 ... `STEALTH`=42, `LAST_PROP`=68) |
| "Property #0 is not used" | `prop.h` 11 |
| `u.uprops[].intrinsic` + `TIMEOUT` / `FROMEXPER` / `FROMRACE` / `FROMOUTSIDE` / `INTRINSIC` | `prop.h` 133-140 |
| `res_to_mr` (the first 8 props are the MR_* bits) | `prop.h` 23-26 |
| `W_*` worn masks (`W_ARM` 1, `W_ARMC` 2, `W_RINGL` 0x20000, `W_RINGR` 0x40000, `W_WEP` 0x100, `W_QUIVER` 0x200, `W_ART` 0x1000) | `prop.h` 100-126 |
| `struct obj.oc_oprop` (a single `uchar`) | `include/objclass.h` 88 |
| the `OBJECT()` macro's `prp` slot, and `ARMOR()`/`CLOAK()`/`RING()`/`AMULET()` passing `power` into it | `include/objects.h` 41-46, 422-433, 736-740, 831-834 |
| `setworn` / `setnotworn` (the extrinsic bookkeeping) | `src/worn.c` 71-184 |
| the `worn[]` slot table (16 slots, no W_SADDLE) | `src/worn.c` 18-35 |
| `w_blocks()` (the three blocking items) | `src/worn.c` 37-44 |
| the `worn[]` "restoring a saved game" bypass and the `W_ARM \| I_SPECIAL` guard | `src/worn.c` 79-83 |
| `update_mon_extrinsics()` (the monster side) | `src/worn.c` 566-684 |
| `Resists_Elem()` (query-time rescan of the pack) | `src/mondata.c` 126-197 |
| `mon_resistancebits()` = `data->mresists \| mextrinsics \| mintrinsics` | `include/monst.h` 124-125, 284-285 |
| `set_artifact_intrinsic()` (W_ART = carried artifact) | `src/artifact.c` 711-745 |
| carry effects: `arti_reflects()` / `defends()` / `defends_when_carried()` / `protects()` | `src/artifact.c` 536-550, 635-, 686-694, 697-709 |
| `wield_ok()` / `ready_ok()` (non-weapons are DOWNPLAY, not EXCLUDE) | `src/wield.c` 334-348 / 297-332 |

## The rules that mattered

1. **There is no C `has_property()`.**  The query is a per-property
   macro of the form `(#define Fire_resistance (u.uprops[FIRE_RES]
   .intrinsic || u.uprops[FIRE_RES].extrinsic)` -- youprop.h 25-28).
   The port's single function is a port convenience, and the file's
   docstring now says so instead of implying a C function.
2. **The extrinsic half is `setworn`'s, and it is one property per
   item.**  `p = objects[obj->otyp].oc_oprop; u.uprops[p].extrinsic |=
   wp->w_mask;` (worn.c 123-125) and `&= ~wp->w_mask` on removal
   (168-169).  `oc_oprop` is a *single* `uchar` (objclass.h 88), so
   the elven cloak's `STEALTH` (objects.h 615-616) is its whole
   contribution -- "its own property only" is exactly right.
3. **The bit recorded is the SLOT mask, not the property.**  So two
   rings of fire resistance are independent and clearing `W_RINGL`
   leaves `W_RINGR`'s contribution (`setnotworn` only clears the masks
   of the slots that item occupies, 160-176).  New test.
4. **Property #0 means "none".**  `orcish cloak` / `mummy wrapping` are
   `CLOAK(... 0 ...)` rows (objects.h 611-619), so `setworn` writes
   `u.uprops[0].extrinsic` -- a slot nothing ever queries.  New test.
5. **Not every worn mask grants.**  `setworn` skips the whole block for
   `W_SWAPWEP | W_QUIVER`, and for `W_WEP` it requires
   `obj->oclass == WEAPON_CLASS || is_weptool(obj)` (worn.c 115-128,
   with the comment "Prevent getting/blocking intrinsics from wielding
   potions, through the quiver, etc.").  Both states are *reachable*:
   `wield_ok` (wield.c 336-348) and `ready_ok` (299-332) only downplay
   a ring/amulet, they never exclude it.  New test.
6. **The alchemy smock is the one two-property row.**  `CLOAK("alchemy
   smock", "apron", 0, 1, POISON_RES, ...)` (objects.h 630-632) but a
   worn apron confers poison *and* acid resistance: `altprop()`
   (`POISON_RES + ACID_RES - oc_oprop`, worn.c 566-575) plus an explicit
   `W_ARMC && otyp == ALCHEMY_SMOCK && (propindx == POISON_RES ||
   propindx == ACID_RES)` arm in `Resists_Elem` (mondata.c 188-193).
   New test -- a plain "one prop per row" scan gets this wrong.
7. **C *does* re-scan the pack at query time** for the eight elemental
   resistances: `Resists_Elem` (mondata.c 171-196) tries
   `u.uprops[p].intrinsic || u.uprops[p].extrinsic` first, then scans
   `gi.invent` for `(owornmask & slotmask) && oc_oprop == propindx`,
   where `slotmask = W_ARMOR | W_ACCESSORY`, plus `W_WEP` only when the
   wielded item is a weapon/weptool and `W_SWAPWEP` only while
   `u.twoweap` -- note **`W_QUIVER` is never in it**.  So the port's
   scan-the-pack `has_property` is C's own fallback path, not an
   invention (the previous HANDOFF line "C never looks through the
   inventory at query time" is only true of the plain youprop macros).
8. **"Carried is not worn" has one exception: artifacts.**
   `set_artifact_intrinsic` sets extrinsic bits for a carried artifact
   (`W_ART`, artifact.c 711-745) and `Resists_Elem` adds
   `defends_when_carried` (mondata.c 194).  The test now says
   "ordinary object".
9. **`blocked` is a third field and this port does not model it.**
   `w_blocks` (worn.c 37-44): mummy wrapping blocks INVIS, cornuthaum
   blocks CLAIRVOYANT unless `Role_if(PM_WIZARD)`, Eyes of the Overworld
   block BLINDED; the queries are `(...) && !B<prop>` (youprop.h 92,
   182, 198, 210).  Documented, not tested (it needs a field the port
   does not have).
10. **Monsters are a completely different, much narrower model.**
    `mintrinsics` / `mextrinsics` are 16-bit masks whose low 8 bits
    mirror `mons[].mresists` (`mon_resistancebits`, monst.h 124-125,
    284-285), only the 8 elemental props are representable
    (`res_to_mr`, prop.h 25-26), and `update_mon_extrinsics` ignores
    CLAIRVOYANT / STEALTH / TELEPAT outright and special-cases
    INVIS (sets `minvis`) and FAST (`mon_adjust_speed`) instead of
    setting a bit (worn.c 596-632).  Documented in the module
    docstring; `has_property` is one rule for both.

## Changes made to the file

* Module docstring: rewritten around the youprop.h macro shape,
  `setworn`/`setnotworn`, and the five consequences; added the two
  out-of-scope sections (`blocked`; the monster masks) and dropped the
  now-false claim that `Monster` does not have `intrinsics` yet -- it
  exists (`core/types.py:1177`, `field(default_factory=set)`).
* `_item()` -- gained an `id=` argument (two rings of the same type in
  one world would otherwise share an id).
* `_prop()` / `_oprop` -- new helper: `Prop(OBJECTS[otyp].oprop)`, so
  every "the row really says X" check is a named-prop comparison
  (`FIRE_RES` = 1, `STEALTH` = 42, `POISON_RES` = 6, `ACID_RES` = 7 in
  prop.h 14-22, 42).
* `test_carried_but_not_worn_gives_nothing` -- docstring now cites
  `Resists_Elem`'s slot mask and names the artifact exception; added
  the non-vacuity check that the row's `oprop` really is `FIRE_RES`.
* `test_worn_ring_gives_extrinsic_and_removal_takes_it_away` --
  docstring cites worn.c 123-125 / 168-169 and `W_RINGL` = 0x20000.
  Assertions unchanged.
* `test_two_rings_of_one_property_are_tracked_per_slot` -- **new**.
* `test_worn_cloak_gives_its_own_property_only` -- docstring quotes the
  `CLOAK(...)` row and the single-`uchar` `oc_oprop`; added
  `assert _prop(ELVEN_CLOAK) == Prop.STEALTH` and a `COLD_RES` negative
  so "only" is really tested.
* `test_worn_row_without_a_property_conveys_nothing` -- **new**
  (orcish cloak, `oprop == 0`).
* `test_wielded_or_quivered_item_conveys_nothing` -- **new**
  (`W_WEP` and `W_QUIVER` on a ring, with a `W_RINGL` control).
* `test_worn_apron_gives_both_of_its_resistances` -- **new**
  (alchemy smock -> `POISON_RES` *and* `ACID_RES`).
* `test_intrinsic_needs_no_item` -- dropped the stale "Monster gains
  the field with the port" comment, added `assert hero.intrinsics ==
  set()` and an intrinsic-survives-unwearing check (the query is an
  OR).

## Not fixed here (outside this file, flagged for a later pass)

* `tests/test_rings.py:594-605` (`test_passive_ring_conveys_its_prop`)
  asserts exactly the same "carried != worn, `W_RINGL` grants, 0 takes
  it away" loop over 15 ring rows -- correct, and now backed by the same
  C citations; it would be a good place to notice the `W_QUIVER` /
  `W_WEP` guard too.
* `HANDOFF.md`'s old line "C never looks through the inventory at
  query time, unlike the port's `has_property`" is only true for the
  plain youprop macros -- see rule 7.  Corrected in this session's
  HANDOFF section.
* `core/types.py:1173-1177` says "mprops for monsters", but C has no
  `mprops` macro or field: the monster half is `mintrinsics` /
  `mextrinsics` (monst.h 124-125) plus `mons[].mresists`.  Comment-only,
  and outside this session's scope.
