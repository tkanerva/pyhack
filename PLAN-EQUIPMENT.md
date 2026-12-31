# PLAN-EQUIPMENT.md — gap-matrix row 10 (Equipment & wearables), made DEEP

Status: **PHASES A/B LANDED; phase C remains the next equipment wave.**
PLAN-STATE phases 0, A1, A2a and A2b-1 have also landed.  A2b-1 makes
`You.prop_timers` the single timed-intrinsic store, so equipment's FAST and
LEVITATION readers and potion writers share C's one-timeout semantics.  The
current ledger is **2016 rows / 468 tokens**, and the suite is **6053 passed /
64 skipped**.  Format follows PLAN-STATE / PLAN-APPLY: phases, each its own
wave, every C span from `nethack_index/symbols/*.json`.

The companion plan for row 9 is **PLAN-ITEMS.md** (mkobj / o_init /
objects / potion / spell / zap / read / write / engrave).  The two
share exactly one prerequisite — the text question (`getlin`, phase P
below, PLAN-ITEMS phase P) — and nothing else.  A2b-1 is landed.  The next
state work is **PLAN-STATE A2b-2** (wire the reconciled countdown and supported
expiry arms).  This plan is the next independent candidate; phases A, E are
independent of it
(its `timers` half touches PLAN-STATE only at phase D's `artifact_light` hook).

**Divergence policy** (PLAN-STATE's header, unchanged): the port does
not have to match C 100 %; a deliberate, user-visible divergence is
legitimate if it is written down **and the player is told**.

## 1. The pick

PLAN-SKELETON's gap matrix, row 10:

| # | group | C files | fn | ex% | any% | home today | verdict |
|---|---|---|---|---|---|---|---|
| 10 | Equipment & wearables | do_wear, worn, do_name, artifact | 239 | 18.0 | 45.6 | `worn.py`, `rings.py`, `props.py` | PARTIAL — `artifact.c`, `do_name.c` missing |

The user's directive, this session: row 9 and row 10 become **DEEP**
— the matrix's own DEEP verdict: *the group's main systems exist and
are tested, named skips only*.

## 2. The measurement (this session)

The same method as row 9 (the symbol index against the 228 Python
files under `core/`, `core/levels/`, `ui/`, `main.py`):

| C file | lines | fn | exact def | any | ledger rows in the file | home today |
|---|---|---|---|---|---|---|
| `do_wear.c` | 3504 | 79 | 35 (44.3 %) | 64 (81.0 %) | 18 | `core/worn.py` |
| `worn.c` | 1421 | 27 | 9 (33.3 %) | 15 (55.6 %) | 10 | `core/worn.py` |
| `do_name.c` | 1681 | 57 | **1** (1.8 %) | 19 (33.3 %) | **0** | `core/objnam.py` (one function) |
| `artifact.c` | 2843 | 76 | **2** (2.6 %) | 23 (30.3 %) | **0** | — (two stray helpers) |
| **total** | **9449** | **239** | **47 (19.7 %)** | **121 (50.6 %)** | **28 / 12 tokens** | |

The numbers understate the *shape* of the gap in three places:

1. **`do_wear.c`'s 35 exact names include 16 STUBs — and them being
   stubs does NOT mean the hero cannot wear the gear.**  Two different
   things live in that file, and only the second is missing:

   - **What IS live (pinned in `tests/test_worn.py`): the don/doff
     mechanics.**  `worn.dowear` / `worn.dotakeoff` do the whole C
     path's *mechanical* half — the `can_wear` gates (layering, the
     form checks, shield vs two-handed), the slot mask via `setworn` /
     `which_armor`, the `on_msg` / `off_msg` line ("You are now wearing
     the chain mail."), the cursed-armor refusal, the `doddoremarm`
     take-off-all, and the AC: `uac()` recomputes `arm_bonus` over the
     seven slots on every query (`test_dowear_suit`: 10 → 5 with chain
     mail).  So a helmet, gloves, boots, shield, suit or cloak can be
     put on and taken off in the demo today, and the AC changes.
     The *passive* half of their properties is live too: `props`
     derives the extrinsic `Prop` set from the worn masks on every
     query (`props.worn_properties` reads `OBJECTS[otyp].oprop`), so a
     worn shield of reflection already answers `has_property(...
     REFLECTING)` and a worn alchemy smock the poison+acid pair.
   - **What is NOT live: the per-class *side-effect* switch.**  C runs
     one `<Type>_on()` / `<Type>_off()` function out of
     `accessory_or_armor_on` (do_wear.c 2358-2425) after the slot is
     set; those are the 16 names `core/worn.py` defines as
     `raise NotImplementedError` stubs — `Boots_on` / `Boots_off` /
     `Cloak_on` / `Cloak_off` / `Helmet_on` / `Helmet_off` /
     `Shield_on` / `Shield_off` / `Shirt_on` / `Shirt_off` /
     `Gloves_on` / `Gloves_off` / `Armor_on` / `Armor_off` /
     `Amulet_on` / `Amulet_off` (18 `NotImplementedError` in the file
     with `welded` and `stop_donning`), plus the shared
     `toggle_stealth` / `toggle_displacement` and the ring tails.
     They are **never called**: `_type_on` / `_type_off` dispatch only
     the `W_RING` mask to `core.rings.ring_on` / `ring_off` and return
     `[]` for every other mask (`tests/test_rings.py::
     test_type_on_off_dispatch_rings` pins exactly that).  So the
     stubs are the C API surface kept for the callers a future wave
     adds, not a live code path.

   What that switch holds is the *one-shot, per-otyp* effect of a don
   or a doff: the messages C prints, `adj_abon` /
   `adjust_attrib` for the items whose bonus is NOT an `oc_oprop`
   (gauntlets of power / dexterity, helm of brilliance, the
   cornuthaum's CHA ±1), the curse of the dunce cap, the helm of
   opposite alignment's `uchangealign`, `dragon_armor_handling`'s
   source masks + "you speed up" / "you slow down" lines, the
   `incr_itimeout(&HFumbling, rnd(20))` a gauntlets-of-fumbling
   don starts, the `known` / `update_inventory` bookkeeping, and the
   amulet's lifesaving / regeneration / invulnerability counters.
   It is deferred because it needs the *write* half of the property
   system (phase A: `You.prop_timers`, the timed intrinsic), which is
   why PLAN-ARMOR decision 7 left it out: the AC half stands on its
   own without it.

   **And for the demo's own gear the difference is invisible today**:
   the switch's arm for every item the demo hands out —
   `ELVEN_LEATHER_HELM`, `LEATHER_GLOVES`, `LEATHER_ARMOR`,
   `LEATHER_JACKET`, `LOW_BOOTS`, `SMALL_SHIELD`, `LEATHER_CLOAK`
   (worldgen's `_starting_kit` + `FLOOR_ARMOR`) — is a bare `break`
   in C (Helmet_on 441-447, Gloves_on 582-583, Boots_on's low-boots
   arm, Shield_on's small-shield arm, `dragon_armor_handling`'s
   no-dragon default), so C does nothing but `known = 1` +
   `update_inventory()`.  The plan's phase B is what makes the switch
   *real*; it does not gate wearing.
2. **`artifact.c` has no home at all.**  `confers_luck`
   (`core/attrib.py`) and `permapoisoned` (`core/weapon.py`) are the
   only two names that match; the 34-artifact table
   (`include/artilist.h`), `artifact_hit`, `spec_abon` / `spec_dbon`,
   `arti_reflects` / `arti_immune`, `set_artifact_intrinsic`,
   `touch_artifact`, the whole invoke family — none of it exists.
   `Item.oartifact` exists and is always 0.
3. **`do_name.c` is one function and 22 duplicates.**  The only exact
   name is `obj_pmname` (`core/objnam.py`).  The monster-name family
   the port *does* use lives as **22 private helpers in 13 modules** —
   `_monnam` ×10 (adarms, mcastu, mhitm, mhitu, minion, monmove,
   steed, were, worm, worn), `_mon_nam` ×6 (adarms, mhitm, mhitu,
   steed, throw, uhitm), `_y_monnam` ×2 (dogmove, steed), `_Monnam`
   (uhitm), `_a_monnam` (steed), `_amonnam` (minion), `_mon_nam_too`
   (mhitm).  They are *not* C's `x_monnam`: no flags, no article
   rules, no tame / known / hallucination state, and each spells the
   article its own way ("the goblin" vs "The goblin" — the
   `worn._monnam` docstring admits the divergence).

And the ledger's shape: the group's own files carry 28 rows, but the
machinery they wait for is shared across the tree —
`prop-system` 24 rows (12 of them in `worn.py`), the artifact family
(`artifacts` 44 + `artifact` 10 + `artifact-dmgval` 4 +
`artifact-immovable` 3 + `quest-artifacts` 2 = **63 rows** over 22
files), `mon-nam` 3, `worn-gear` 3, `worn-learn` 2, `worn-slots` 1,
`blindfold` 1 (apply.c's BLINDFOLD arm), `doff-wear` 1 (apply.c's
armor-removal branch), `occupation` 1 (landed machinery — a closure
candidate), `minions` / `mfrozen` / `invisibility` / `trap-type` /
`welded-weapon` rows inside the group (their other rows are other
plans').

### 2.1 What each file still owes (families, with spans)

**`do_wear.c` (3,504 lines, 79 fn)** — the AC half, the don/doff
mechanics, erosion and `d_m_dowear` are in; what is not:

| family | C functions (span) | waits for |
|---|---|---|
| the toggles | `toggle_stealth` 105-140, `toggle_displacement` 147-178 | phase B (needs phase A) |
| the 16 `<Type>_on` / `<Type>_off` | `Boots_on` 186-259 / `Boots_off` 261-323, `Cloak_on` 325-380 / `Cloak_off` 382-431, `Helmet_on` 433-515 / `Helmet_off` 517-564, `Gloves_on` 575-603 / `Gloves_off` 645-702, `Shield_on` 704-730 / `Shield_off` 732-756, `Shirt_on` 758-775 / `Shirt_off` 777-794, `Armor_on` 886-906 / `Armor_off` 908-930, `Amulet_on` 962-1087 / `Amulet_off` 1089-1189 | phase B (the 16 stubs today) |
| the ring tails | `Ring_on` 1241-1344, `Ring_off_or_gone` 1346-1446, `Armor_gone` 938-960, `Blindf_on` 1460-1492, `Blindf_off` 1494-1534 | phase B (rings → `core/rings.py`; the blindfold is a new `W_TOOL` slot) |
| the suit / gloves specials | `dragon_armor_handling` 797-884, `wielding_corpse` 607-643, `fingers_or_gloves` 59-65 | phase B |
| the don/doff occupation | `set_wear` 1538-1569, `donning` 1573-1597, `doffing` 1602-1640, `cancel_doff` 1644-1659, `cancel_don` 1663-1684, `stop_donning` 1687-1727 | phase C (`occupation` — landed) |
| the `uprops` bookkeeping | `accessory_or_armor_on` 2208-2428, `canwearobj`'s `cantweararm` / racial-exception body checks 2047-2056 | phase B (phase A's props) |
| the callbacks / gates | `already_wearing2` 2016-2020, `puton_ok` 3450-3454, `remove_ok` 3457-3461, `ia_dotakeoff` 1861-1870 | phase C |
| the item losses | `glibr` 2527-2627 (the slippery-fingers drop), `stuck_ring` 2656-2683, `unchanger` 2686-2692 | phase C (`glib` state is PLAN-ITEMS phase A's) |
| the take-off-all menu | `better_not_take_that_off` 2989-3010, `remarm_swapwep` 3061-3087, `menu_remarm` 3089-3138 | phase C (the loot-menu half is PLAN-INVENT's) |

**`worn.c` (1,421 lines, 27 fn)** — `setworn` / `setnotworn` /
`which_armor` / `find_mac` / `m_dowear` / `mon_set_minvis` /
`mon_adjust_speed` / `extra_pref` / `racial_exception` are in;
what is not:

| family | C functions (span) | waits for |
|---|---|---|
| the slot algebra | `wearmask_to_obj` 205-214, `wornmask_to_armcat` 217-246, `armcat_to_wornmask` 249-278, `wearslot` 281-351, `check_wornmask_slots` 354-471, `allunworn` 187-201 | phase D |
| the monster extrinsics | `update_mon_extrinsics` 578-712, `m_lose_armor` 1039-1051, `mon_break_armor` 1176-1335, `extract_from_minvent` 1376-1417 | phase D (needs phase A) |
| the bypass list | `clear_bypass` 1054-1064, `clear_bypasses` 1069-1116, `bypass_obj` 1118-1123, `bypass_objlist` 1126-1137, `nxt_unbypassed_obj` 1141-1152, `nxt_unbypassed_loot` 1158-1174 | phase D |
| the telepathy range | `recalc_telepat_range` 49-69 | phase D (adds `You.unblind_telepat_range`) |
| the creation tail | `m_dowear_type` 798-1002's `creation == TRUE` arms (nine of the ten `worn.c` ledger rows: 813-814, 911-922, 924-955, 956-960, 962, 966-967, 974-991, 992, 994-1001; the tenth, 866, is the `minions` disjunct phase B closes) | phase D (with the `mon-nam` block after phase E) |

**`do_name.c` (1,681 lines, 57 fn)** — one name (`obj_pmname`):

| family | C functions (span) | waits for |
|---|---|---|
| the name machine | `x_monnam` 826-1032 (207 lines, the SUPPRESS_* flag machine), `mon_nam` 1041-1046, `Monnam` 1082-1089, `noit_mon_nam` 1053-1060, `noit_or_your_mon_nam` 1062-1069, `some_mon_nam` 1073-1080, `noit_Monnam` 1091-1098, `noit_or_your_Monnam` 1100-1107, `Some_Monnam` 1109-1116, `noname_monnam` 1119-1123, `m_monnam` 1127-1131, `l_monnam` 1034-1039, `y_monnam` 1134-1147, `YMonnam` 1150-1157, `Adjmonnam` 1159-1167, `a_monnam` 1169-1174, `Amonnam` 1176-1183, `distant_monnam` 1187-1204, `mon_nam_too` 1208-1234, `monverbself` 1238-1267, `minimal_monnam` 1271-1303, `Mgender` 1306-1318, `pmname` 1320-1326, `mon_pmname` 1330-1335 | phase E (`mon-nam`; the 22 helpers collapse into this) |
| the naming commands | `do_oname` 289-369, `oname` 371-426, `do_mgivenname` 198-282, `christen_monst` 132-152, `alreadynamed` 157-195, `name_from_player` 104-128, `objtyp_is_callable` 428-463, `name_ok` 466-476, `call_ok` 479-495, `docallcmd` 498-601, `docall_xname` 604-633, `docall` 635-676, `namefloorobj` 678-757 | phase F (`name-command`; needs phase P's TEXT question) |
| the name generators | `rndghostname` 771-776, `roguename` 1441-1457, `rndcolor` 1487-1495, `coyotename` 1543-1553, `rndorcname` 1555-1572, `christen_orc` 1574-1604, `noveltitle` 1628-1641, `lookup_novel` 1644-1679, `bogusmon` 1386-1403, `bogon_is_pname` 1432-1438, `rndmonnam` 1406-1429, `hcolor` 1478-1484, `hliquid` 1510-1528 | phase F (`namegen`) |
| the name buffers | `nextmbuf` 19-27, `new_mgivenname` 30-47, `free_mgivenname` 50-57, `new_oname` 60-77, `free_oname` 80-87, `safe_oname` 94-100 | **Python-native divergence** (strings are immutable; the fixed-buffer dance has no counterpart) |

**`artifact.c` (2,843 lines, 76 fn)** — two stray helpers, nothing else:

| family | C functions (span) | waits for |
|---|---|---|
| the table | `init_artifacts` 110-116, `hack_artifacts` 86-107, `mk_artifact` 171-309, `dispose_of_orig_obj` 311-319, `restrict_name` 574-623 | phase G1 (`artifact_data.py` from `include/artilist.h`) |
| the queries | `artiname` 150-156, `artifact_name` 328-353, `exist_artifact` 355-366, `artifact_exists` 370-405, `found_artifact` 408-417, `find_artifact` 421-459, `nartifact_exist` 461-471, `artifact_origin` 477-513, `get_artifact` 2820-2833, `discover_artifact` 1112-1127, `undiscovered_artifact` 1130-1143 | phase G1 |
| the predicates | `spec_ability` 515-522, `confers_luck` 525-533, `arti_reflects` 536-550, `shade_glare` 554-571, `attacks` 625-633, `defends` 635-683, `defends_when_carried` 686-694, `protects` 697-709, `set_artifact_intrinsic` 715-893, `touch_artifact` 907-974, `arti_immune` 978-990, `bane_applies` 992-1005, `spec_applies` 1008-1060, `spec_m2` 1064-1072, `spec_abon` 1075-1087, `spec_dbon` 1090-1109, `artifact_has_invprop` 2298-2305, `abil_to_adtyp` 2319-2341, `abil_to_spfx` 2343-2370, `what_gives` 2375-2424, `is_magic_key` 2774-2786, `has_magic_key` 2789-2803, `is_art` 2807-2813 | phase G1 + G2 |
| the combat | `artifact_hit` 1446-1721 (276 lines), `Mb_hit` 1248-1434 (187 lines), `Sting_effects` 2465-2502, `count_surround_traps` 2707-2749, `mkot_trap_warn` 2752-2770 | phase G2 |
| the effects | `artifact_light` 2263-2275, `arti_speak` 2278-2296, `arti_cost` 2308-2317, `glow_color` 2426-2433, `glow_strength` 2441-2448, `glow_verb` 2450-2462 | phase G2 |
| the disclosure | `disp_artifact_discoveries` 1146-1173, `dump_artifact_info` 1176-1209 | phase G3 |
| the invoke | `invoke_ok` 1726-1745, `doinvoke` 1748-1759, `nothing_special` 1761-1766, `invoke_taming` 1768-1777, `invoke_healing` 1779-1815, `invoke_energy_boost` 1817-1835, `invoke_untrap` 1837-1845, `invoke_charge_obj` 1847-1864, `invoke_create_portal` 1866-1931, `invoke_create_ammo` 1933-1960, `invoke_banish` 1962-2019, `invoke_fling_poison` 2021-2037, `invoke_storm_spell` 2039-2051, `invoke_blinding_ray` 2053-2086, `arti_invoke_cost_pw` 2090-2102, `arti_invoke_cost` 2105-2128, `arti_invoke` 2130-2232, `finesse_ahriman` 2235-2260 | phase G3 |
| the 5.0 touch | `retouch_object` 2507-2591, `untouchable` 2597-2636, `retouch_equipment` 2639-2705 | phase G3 (needs the `ApplyCommand`'s retouch arm) |

## 3. What DEEP means for this row (the acceptance bar)

PLAN-SKELETON §4's seven criteria plus the three the deep groups
carry:

1. **Every file homed.**  `do_wear.c`→`core/worn.py` (+
   `core/rings.py`), `worn.c`→`core/worn.py`,
   `do_name.c`→**`core/do_name.py` (new)**, `artifact.c`→
   **`core/artifact.py` + `core/artifact_data.py` (new)**.
2. **The C entry points exist under their C names.**  The 16
   `<Type>_on` / `<Type>_off` do what C does (not `raise`); the
   `x_monnam` family is one implementation (not 22); the artifact
   predicates (`spec_abon` / `spec_dbon` / `arti_reflects` /
   `arti_immune` / `defends` / `attacks` / `what_gives`) and
   `artifact_hit` exist.
3. **No `NotImplementedError` in the group's own surface.**  Today
   `core/worn.py` raises 18 times (the 16 stubs + `welded` +
   `stop_donning`).  DEEP means those are code or ledger rows.
4. **The state has a home** (`core/types.py`):
   - `You.prop_timers: Dict[Prop, int]` — C's `u.uprops[p].intrinsic`
     *timeouts* (the UP_TEMP half);
   - `Monster.mextrinsics: int`, `Monster.mintrinsics: int` (C's
     `ushort` masks) + `mondata.mon_resistancebits`;
   - `You.unblind_telepat_range: int` (C's `u.unblind_telepat_range`);
   - `Monster.mgivenname: str` (C's `mextra->mgivenname`) and
     `Item.oname: str` (C's `oextra->oname`) for the naming layer;
   - `World.artifact_info` (C's `struct arti_info artiexist[]`: the
     `exists` / `found` / `gift` / `wish` / `named` / `viadip` /
     `lvldef` / `bones` / `rndm` bits, artifact.h 82-91) and the
     `artifact` table itself.
5. **The commands are reachable.**  `WearCommand` / `TakeOffCommand`
   exist; the new ones: `NameCommand` (C's `#name` = `docallcmd`,
   cmd.c 1779-1780), the `#call` alias, the `#invoke` surface
   (`doinvoke` is the `#invoke` extended command in 5.0), the
   blindfold slot's `ApplyCommand` arm (apply.c 4244-4258).
6. **A pin per entry point** at its die boundary (the `x_monnam`
   flag matrix, the `artifact_hit` dice, the `<Type>_on` message
   lines and the prop they set).
7. **The ledger is the to-do list** (see §5's phase 0).
8. **One home per C function** (ARCHITECTURE item 9): the 22
   `_monnam` / `_mon_nam` helpers are deleted with phase E, not kept
   as shims.
9. **The docstrings say what is true.**

## 4. Design decisions that bind

1. **The property system keeps the port's computed style and adds
   only the two halves that need state.**  `core/props.py` today is
   the *query*: `you(mon).intrinsics` (a `Set[Prop]`, the inherent /
   untimed state) + `worn_properties(mon)` (derived from the worn
   masks on every query).  Phase A adds:
   - **`You.prop_timers: Dict[Prop, int]`** — C's `u.uprops[p]
     .intrinsic` *timeout* (the UP_TEMP half: `HFast`, `HLevitation`,
     ...).  Written by `props.set_timeout` / `props.add_timeout`
     (the C `incr_itimeout` pair), read by `has_property` (a prop
     holds if it is in the set OR the timer is > 0), ticked once per
     turn by `props.tick_prop_timers` from the upkeep (C:
     `nh_timeout`'s property loop — PLAN-STATE phase A's `nh_timeout`
     calls it in C's order).  **No per-source counters**, as now.
   - **The block predicate** `props.w_blocks(item, mask) -> Optional[Prop]`
     — C's macro is three cases (worn.c 38-44): `MUMMY_WRAPPING` +
     `W_ARMC` blocks `INVIS`; `CORNUTHAUM` + `W_ARMH` (non-Wizard)
     blocks `CLAIRVOYANT`; `ART_EYES_OF_THE_OVERWORLD` + `W_TOOL`
     blocks `BLINDED`.  C caches this in `u.uprops[p].blocked`; the
     port **evaluates it in `has_property`** (computed, not cached —
     a prop conveyed by gear is dropped when another worn item blocks
     it).  This is what replaces the "UP_BLOCKED bookkeeping" the
     docstring STUBs.
   - **The monster masks**: `Monster.mextrinsics` (C's `ushort`) and
     `Monster.mintrinsics`, plus `mondata.mon_resistancebits(mon)` =
     `mresists | mextrinsics | mintrinsics`.  `resists_fire` /
     `resists_cold` / ... move to C's signature (`resists_fire(mon)`,
     mon's `youprop.h` macro `Resists_Elem(mon, FIRE_RES)`) —
     **67 call sites over 14 modules**, mechanical, one commit.
   - **The source query** `props.from_what` / `is_innate` /
     `innately` (attrib.c 863-1001, 3 ledger rows in `attrib.py`) —
     the "because of ..." suffix; it needs the source enumeration
     (intrinsic set / timed / worn item / artifact / form).
2. **The `<Type>_on` / `<Type>_off` side effects are producers.**  C
   mutates `u.uprops[]` and then prints.  The port's on/off hooks are
   the shape `dowear` already uses: `worn.dowear` calls `_type_on`
   which returns `List[Event]` and the caller runs them through
   `process_events` (the `core.rings.ring_on` precedent).  Phase B
   makes each `<Type>_on` return the message events **and** perform
   its state change through the props writers of phase A
   (`props.set_intrinsic` / `props.clear_intrinsic` /
   `props.set_timeout`), never a raw `You.intrinsics.add(...)` from
   ten places: `props` owns the writers.
3. **The `u.uprops[]` source masks are not ported.**  C records
   `wp->w_mask` in `u.uprops[p].extrinsic` so two rings of one
   property coexist (worn.c 93-128).  The port's derivation asks per
   item on every query, which is equivalent for the queries that want
   "does this prop hold" and cheaper than a mask bookkeeping
   invariant.  Documented in `props.py`'s docstring (already) and
   kept — phase A does **not** introduce the masks.
4. **`x_monnam` is ONE function with C's flag bits.**  C's
   `x_monnam(mon, article, adjective, suppress, called)` is a 207-line
   switch over the SUPPRESS_* bits (monst.h).  Phase E ports it whole
   (`core/do_name.py`), with the `M_*` / `SUPPRESS_*` constants in
   `core/monst_defs.py`, and the 22 private helpers become calls to
   it.  The article / capitalisation differences the helpers had are
   *re-grounded to C* (that is the point of the wave).
5. **The monster / object personal name is a field, not a buffer.**
   `Monster.mgivenname: str` (C: `mextra->mgivenname`) and
   `Item.oname: str` (C: `oextra->oname`) replace the C `nextmbuf`
   ring (a fixed scratch buffer).  `Item.name` stays the demo
   stand-in for `otyp == 0` items (the `objnam` docstring's
   documented bargain) — `oname` is the C field and wins in
   `xname` / `doname` when set.
6. **The artifact table is GENERATED, like the monster table.**  A
   `tools/convert_artifacts.py` parses `include/artilist.h`'s 34
   `A(...)` rows into `core/artifact_data.py` in C order (the
   `ART_*` indices preserved: `ART_EXCALIBUR` = 0 ... the ordering is
   the `ARTI_ENUM` expansion, `artilist.h` 14-17).  The
   `struct artifact` fields (artifact.h 45-60: `otyp`, `name`, `spfx`,
   `cspfx`, `mtype`, the three `struct attack`, `inv_prop`,
   `alignment`, `role`, `race`, `gen_spe`, `gift_value`, `cost`,
   `acolor`) become the `Artifact` dataclass.  This is the
   `tools/convert_monsters.py` precedent ("the table is C's, whole;
   nothing renumbers").
7. **`arti_info` is `World` state.**  C's `artiexist[]` is a global
   array of bitfields (artifact.h 82-91).  The port puts a
   `List[ArtiInfo]` on `World` (34 entries, C's bits) — not module
   globals (the architecture rule).
8. **`set_artifact_intrinsic` goes through phase A's props.**  An
   artifact's `spfx` / `cspfx` contribute props: the
   `UP_ARTIFACT` half.  The port derives them on query
   (`props.artifact_properties(mon)`: the wielded/worn artifact's
   `spfx` / `cspfx` → `Prop` set) — the same computed style as the
   worn gear.  `what_gives` / `abil_to_adtyp` / `abil_to_spfx` are
   the name tables.
9. **`artifact_hit` is the one big producer.**  C's 276-line
   `artifact_hit` (1446-1721) and `Mb_hit` (1248-1434) are hit
   *post-processing* (extra damage, the bane, the instakill, the
   messages).  The port's `weapon.dmgval` / `uhitm.hmon_hitmon` /
   `throw` / `kick` call sites carry `SKIP: … needs artifacts` rows
   (63 in all): phase G2 is the wave that closes them, one arms at a
   time, each with its own pin.
10. **The invoke family is the `#invoke` command.**  `doinvoke`
    (1748-1759) is reached from C's `#invoke` extended command (the
    artifact’s `inv_prop`); `arti_invoke` (2130-2232) is the
    dispatcher and the 13 `invoke_*` arms are the effects.  Costs:
    `arti_invoke_cost` / `arti_invoke_cost_pw` (the HP/Pw/skill
    ladder).
11. **The 5.0 "touch" family (`retouch_object`, `untouchable`,
    `retouch_equipment`) is the artifact's ownership rule**: touching
    an artifact you may not use.  Its call sites are the `doapply`
    retouch arm and the pickup/wield paths; the port has the
    `apply-branches` `retouch_object` row today.  Phase G3 lands it
    with the artifact state it needs.
12. **The Python-native divergences stay divergences**: the name
    buffers (`nextmbuf` / `new_oname` / `free_oname` / `safe_oname` /
    `new_mgivenname` / `free_mgivenname`), and nothing else in the
    group.

## 5. The phases

| Phase | Module | C file (fn) | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth (rows + new tokens) | — | S | — |
| P | the TEXT question (`getlin`) | getlin | S | — (shared with PLAN-ITEMS P) |
| A | `core/props.py` — the write half | worn.c 38-44 + the props queries; attrib.c 863-1001 | L | 0 |
| B | `core/worn.py` — the 16 `<Type>_on` / `<Type>_off` | do_wear.c 59-65, 105-1452 | L | A |
| C | `core/worn.py` — the don/doff occupation, the callbacks, the gates | do_wear.c 1538-1727, 1861-1870, 2016-2020, 2527-2692, 2989-3138, 3450-3461 | M | B |
| D | `core/worn.py` — worn.c: the slot algebra, the monster extrinsics, the bypass list | worn.c 49-69, 187-471, 578-712, 1039-1417 | M | A |
| E | `core/do_name.py` — the monster-naming layer, one home | do_name.c 826-1335 | L | 0 |
| F | `core/do_name.py` — the naming commands + the name generators | do_name.c 104-757, 771-776, 1386-1679 | M | P, E |
| G1 | `core/artifact.py` + `core/artifact_data.py` — the table + the predicates | artifact.c 86-513, 515-1109, 1112-1143, 2263-2317, 2375-2462, 2774-2833 | L | A |
| G2 | `core/artifact.py` — the combat | artifact.c 1248-1434, 1446-1721, 2465-2502, 2707-2770 | L | G1 |
| G3 | `core/artifact.py` — the invoke + the disclosure + the touch family | artifact.c 1146-1209, 1726-2260, 2507-2705 | M | G1 |
| H | the closure sweep | — | M | all |

### Phase 0 — the ledger truth (S)

- **Rows to write** (each span verified against the symbol index
  first): `do_name.c`'s 57 functions (today **zero** rows) over the
  standing `mon-nam` (the name machine) and the two **new** tokens
  `name-command` and `namegen`; `artifact.c`'s 76 functions over the
  existing artifact family (`artifacts` / `artifact` /
  `artifact-dmgval` / `artifact-immovable` / `quest-artifacts`) — the
  rows for the 63 call sites already exist, the *home* rows do not;
  the `do_wear.c` / `worn.c` residues that have no row yet.
- **New tokens** (2): `name-command`, `namegen`.
- **Pins**: the ledger count pin in `tests/test_skip_markers.py`
  moves with the wave's arithmetic.
- **No mutation check** (comments-only marking wave).

### Phase P — the text question (`getlin`) (S)

Shared with PLAN-ITEMS phase P (whoever arrives first lands it):
`ui/prompts.py`'s `TEXT` question kind + `text_question`, the
`TextAnswer`, the console / web round trip.  Phase F's naming
commands need it (`name_from_player` is C's `getlin`), and
`do_oname`'s "Call it:" prompt.

### Phase A — the property system, the write half (L)

`core/props.py` grows from 4 functions to the C query *and* the
write half; the state lands on `You` / `Monster`.

- **The writers**: `set_intrinsic(world, mon, prop)` /
  `clear_intrinsic` (C's `set_intrinsic` / `clear_intrinsic` over the
  `you(mon).intrinsics` set), `set_timeout` / `add_timeout` /
  `timeout_left` over `You.prop_timers`, `tick_prop_timers` (the
  per-turn countdown; C: `nh_timeout`'s property loop, timeout.c
  587-948 — PLAN-STATE phase A's `nh_timeout` is the caller and the
  order is C's).
- **`has_property(world, mon, prop)`** grows the two new terms:
  `prop in intrinsics` OR `prop_timers.get(prop, 0) > 0` OR the worn
  derivation OR `artifact_properties` — **minus** a `w_blocks` block.
- **`w_blocks(item, mask)`** — the three-case C macro.
- **The monster masks**: `Monster.mextrinsics` / `mintrinsics`,
  `mondata.mon_resistancebits(mon)`, and the 9 `resists_*` queries
  moving to C's `Monster` signature (67 call sites, one commit).
- **The source query**: `from_what` / `is_innate` / `innately`
  (attrib.c 863-1001).
- **The artifact hook** (phase G1 fills it): `artifact_properties(mon)`.
- **Closes**: the 24 `prop-system` rows across the tree — 12 in
  `worn.py` (the `<Type>_on`/`_off` rows are *phase B's* work but
  their token is this phase's), 3 `attrib.py`, 3 `potions.py`
  (PLAN-ITEMS phase A's timed writers), 2 `uhitm.py`, 1 `adarms.py`,
  1 `apply.py`, 1 `destroy.py`, 1 `steed.py`.  The token retires to
  `LANDED_SYSTEMS` when the last row closes.
- **Pins** (`tests/test_props.py` grows): the timed intrinsic's
  countdown and expiry; the block matrix (3 × both directions); the
  monster `mon_resistancebits`; the source query's ladder; the
  no-double-count rule (a prop held twice is one prop).

### Phase B — do_wear.c: the 16 `<Type>_on` / `<Type>_off` (L)

**Scope note (§2.1): this phase is the per-otyp side-effect switch, not
the wearing path.**  Donning and doffing already work and are pinned;
what lands here is the C function that runs *after* `setworn` — the
per-otyp special effect, the messages, the timed intrinsics and the
`known` bookkeeping.  For the demo's own gear those arms are bare
`break`s in C, so the phase is invisible in the demo until a magic item
is in play.

The group's headline: 16 `NotImplementedError` stubs become the C
functions, one arm at a time.  Each keeps its C name and its C span
in the docstring:

| pair | spans | what it does (C) |
|---|---|---|
| `toggle_stealth` / `toggle_displacement` | 105-140, 147-178 | the shared stealth / displacement toggles (Boots / Cloak) |
| `Boots_on` / `Boots_off` | 186-259 / 261-323 | speed, levitation, stealth, water walking, jumping; the search adjustment |
| `Cloak_on` / `Cloak_off` | 325-380 / 382-431 | stealth, displacement, protection, invisibility |
| `Helmet_on` / `Helmet_off` | 433-515 / 517-564 | telepathy, warning, clairvoyance + messages |
| `Gloves_on` / `Gloves_off` | 575-603 / 645-702 | fumbling, power, dexterity; `wielding_corpse` (607-643) |
| `Shield_on` / `Shield_off` | 704-730 / 732-756 | drain / shock resistance, the covered-hand arms |
| `Shirt_on` / `Shirt_off` | 758-775 / 777-794 | the covered-body / elven-cloak lines |
| `Armor_on` / `Armor_off` | 886-906 / 908-930 | dragon-scale resistances, reflection, antimagic, strength; `dragon_armor_handling` (797-884) |
| `Amulet_on` / `Amulet_off` | 962-1087 / 1089-1189 | ESP, life saving, regeneration, invulnerability |
| `Ring_on` / `Ring_off_or_gone` | 1241-1344 / 1346-1446 | the unported tails (the ring effects live in `core/rings.py`) |
| `Blindf_on` / `Blindf_off` | 1460-1492 / 1494-1534 | the blindfold slot (`W_TOOL`; the `blindfold` token's apply.c row) |

- `accessory_or_armor_on`'s `uprops` bookkeeping (2208-2428) and the
  `canwearobj` body checks (2047-2056) close with it.
- `Armor_gone` (938-960) / `Ring_gone` (1454-1458) — the loss paths.
- **Closes**: the 12 `prop-system` rows in `worn.py`, `worn-learn` ×2
  (from `scrolls.py`: `adj_abon`'s `makeknown` half), `worn-slots`
  (the `which_armor` genericity), `blindfold` (apply.c 4244-4258),
  `trap-type` (the foot-trap boots arm, 2119-2135), `welded-weapon`
  (the Glib / welded-gloves arm, 2143-2154), `minions` (the isminion
  disjunct of the helm gate, worn.c 866 — a `Monster.isminion`
  reader).
- **Pins**: each arm's message + the prop it sets + the counters it
  clears; the `Blindf_on` slot; the level of the AC side effects
  (`Armor_on`'s dragon scales).
- **Mutation gates**: `toggle_stealth`'s guard; `Boots_on`'s
  `W_ARMF` mask; `Amulet_on`'s lifesaving bit.

### Phase C — do_wear.c: the don/doff occupation, the callbacks, the gates (M)

- **The occupation** (1538-1727): `set_wear`, `donning`, `doffing`,
  `cancel_doff`, `cancel_don`, `stop_donning` — C's multi-turn
  don/doff.  The port's `dowear` / `dotakeoff` are one-turn today
  (PLAN-ARMOR decision 4).  `core/occupation.py` has landed
  (`occupation` is in `LANDED_SYSTEMS`) — this is the wave that makes
  the `oc_delay` occupation real: a don starts the occupation, the
  per-turn tick finishes it, an interruption cancels it.  The
  `occupation` ledger row in `worn.py` (1687-1727) closes.
- **The getobj callbacks**: `puton_ok` (3450-3454), `remove_ok`
  (3457-3461) — the `ui/prompts.py` `wear_ok` / `takeoff_ok` pairs
  (they exist; align the core callbacks to C's names).
- **`already_wearing2`** (2016-2020), **`ia_dotakeoff`** (1861-1870).
- **The item losses**: `glibr` (2527-2627, the slippery-fingers drop;
  needs PLAN-ITEMS phase A's `glib` state), `stuck_ring` (2656-2683),
  `unchanger` (2686-2692).
- **The take-off-all menu**: `better_not_take_that_off` (2989-3010),
  `remarm_swapwep` (3061-3087), `menu_remarm` (3089-3138) — the loot
  menu's `doddoremarm` half (PLAN-INVENT's `loot_*` is a different
  wave; this is the `A` command's own menu).
- **Pins**: the occupation timing (`oc_delay`), the cancel paths,
  `glibr`'s drop, `stuck_ring`'s refusal.

### Phase D — worn.c: the slot algebra and the monster extrinsics (M)

- **The slot algebra** (187-471): `allunworn`, `wearmask_to_obj`,
  `wornmask_to_armcat`, `armcat_to_wornmask`, `wearslot`,
  `check_wornmask_slots` — C's generic slot queries replacing the
  port's per-slot scans (ARCHITECTURE item 9's "one home").
- **`recalc_telepat_range`** (49-69) + `You.unblind_telepat_range`
  (the `nobjs` count, `BOLT_LIM²` per object, `-1` for none).
- **`update_mon_extrinsics`** (578-712) + `Monster.mextrinsics`:
  `INVIS` → `minvis` (unless `invis_blkd`), `FAST` →
  `mon_adjust_speed`, `ANTIMAGIC` / `REFLECTING` / `PROTECTION` are
  handled elsewhere, the rest → `res_to_mr(prop)` into the mask.
  The `worn.c` creation-tail ledger rows (the `m_dowear_type` creation tail:
  813-814, 911-922, 924-955, 956-960, 962, 966-967, 974-991, 992, 994-1001)
  close here — except the `mon-nam` one (the `!creation` puts-on
  message block, 924-955), which closes in phase E.
- **`m_lose_armor`** (1039-1051), **`mon_break_armor`** (1176-1335),
  **`extract_from_minvent`** (1376-1417) — the monster-side losses.
- **The bypass list** (1054-1174): `clear_bypass`, `clear_bypasses`,
  `bypass_obj`, `bypass_objlist`, `nxt_unbypassed_obj`,
  `nxt_unbypassed_loot` — the "take everything off but that" walk.
- **Closes**: `worn-gear` ×2, `mfrozen` ×3 (the `m_delay` /
  `mcanmove` pair — the port folds the freeze into `stuck`, the
  `Monster` docstring's decision), `invisibility` ×1 (the
  `sawmon ^ canseemon` tail).
- **Pins**: the mask round-trips (`wornmask_to_armcat` ↔
  `armcat_to_wornmask`), `update_mon_extrinsics` for each `oc_oprop`
  (the INVIS / FAST / cold-resistance arms), the bypass walk.

### Phase E — do_name.c: the monster-naming layer, one home (L)

The wave that deletes 22 private helpers and replaces them with C's
machine.

- **`core/do_name.py`** (new): `x_monnam(mon, article, adjective,
  suppress, called)` (826-1032) and the family over it: `mon_nam`,
  `Monnam`, `noit_mon_nam`, `noit_or_your_mon_nam`, `some_mon_nam`,
  `noit_Monnam`, `noit_or_your_Monnam`, `Some_Monnam`,
  `noname_monnam`, `m_monnam`, `l_monnam`, `y_monnam`, `YMonnam`,
  `Adjmonnam`, `a_monnam`, `Amonnam`, `distant_monnam`, `mon_nam_too`,
  `monverbself`, `minimal_monnam`, `Mgender`, `pmname`, `mon_pmname`.
- **The flags**: the `SUPPRESS_*` bits (`monst.h`), the article /
  adjective vocabulary, the `called` / tame / known arms.  Each
  module's `_monnam` stands down to the C call:
  `core/mhitu.py`'s `_monnam` → `do_name.Monnam`, `_mon_nam` →
  `do_name.mon_nam`, and so on for the other 11 modules.
- **The state it reads**: `Monster.mgivenname` (phase F writes it),
  `Monster.mtame` (exists), the hero's knowledge (`Item.known` /
  the seen state), the hallucination state (`hallucinating` exists) —
  the "called" arms.
- **Closes**: `mon-nam` ×3 (kick.py 305-306, worn.py 924-955,
  des.py 1994-1995) — but only after phase F adds the field
  (`christen_monst`'s write).
- **Pins**: the full flag matrix (a table over the `SUPPRESS_*`
  bits), the capitalisation arms (`Monnam` vs `mon_nam`), the
  "your <pet>" and "the <called name>" arms, `distant_monnam`'s
  article; the 13 modules' message pins re-grounded to C's text
  (this is the wave that *unifies* the spelling — the differences the
  helpers had are C's now).
- **Mutation gates**: one per flag bit; a masked mutation gets a
  strengthened pin.

### Phase F — do_name.c: the naming commands and the name generators (M)

- **The commands**: `do_oname` (289-369) / `oname` (371-426) — the
  `#name` object arm; `do_mgivenname` (198-282) /
  `christen_monst` (132-152) — the monster arm; `alreadynamed`
  (157-195), `name_from_player` (104-128, the TEXT question),
  `objtyp_is_callable` (428-463), `name_ok` (466-476), `call_ok`
  (479-495); `docallcmd` (498-601) / `docall` (635-676) /
  `docall_xname` (604-633) — the `#call` / `#name` entry;
  `namefloorobj` (678-757).
- **The state**: `Monster.mgivenname`, `Item.oname` (decision 5);
  `Item.name` stays the demo path.
- **Command**: `NameCommand` (C's `#name` = `docallcmd`, cmd.c
  1779-1780; `#call` is the alias) + the `step` arm + the console /
  web key entry (`#`-command surface).
- **The generators**: `rndghostname` (771-776), `roguename`
  (1441-1457), `rndcolor` (1487-1495), `coyotename` (1543-1553),
  `rndorcname` (1555-1572), `christen_orc` (1574-1604),
  `noveltitle` (1628-1641), `lookup_novel` (1644-1679), `bogusmon`
  (1386-1403), `bogon_is_pname` (1432-1438), `rndmonnam`
  (1406-1429), `hcolor` (1478-1484), `hliquid` (1510-1528) — the
  name pools as data (the `o_init` / `objects_data` style) and the
  draws they make (pin the die boundaries).
- **Closes**: `mon-nam` (the des.py `christen_monst` row, the
  `mgivenname` field) and the new `name-command` / `namegen` rows.
- **Pins**: the `#name` refusal ladder (already named, not callable,
  the `call_ok` gate), the `#call` arm, the generator draws
  (`rn2(len(names))`), `hcolor`'s table, the `noveltitle` /
  `lookup_novel` pair.

### Phase G — artifact.c: the table + the machine (L, three waves)

**G1 — the data and the predicates**

- **`core/artifact_data.py`** — generated by
  `tools/convert_artifacts.py` from `include/artilist.h` (the 34
  `A(...)` rows: Excalibur, Stormbringer, Mjollnir, Cleaver,
  Grimtooth, Orcrist, Sting, Magicbane, Frost Brand, Fire Brand,
  Dragonbane, Demonbane, Werebane, Grayswandir, Giantslayer,
  Ogresmasher, Trollsbane, Vorpal Blade, Snickersnee, Sunsword, the
  14 quest artifacts — the `ART_*` indices in C order), the
  `Artifact` dataclass (artifact.h 45-60), the `SPFX_*` masks
  (artifact.h 14-43), the `invoke_prop_types` (63-78).
- **`core/artifact.py`** — the home: `init_artifacts` (110-116),
  `mk_artifact` (171-309), `dispose_of_orig_obj` (311-319),
  `restrict_name` (574-623), `artiname` (150-156), `artifact_name`
  (328-353), `exist_artifact` (355-366), `artifact_exists` (370-405),
  `found_artifact` (408-417), `find_artifact` (421-459),
  `nartifact_exist` (461-471), `artifact_origin` (477-513),
  `get_artifact` (2820-2833), `discover_artifact` (1112-1127),
  `undiscovered_artifact` (1130-1143), `is_art` (2807-2813),
  `is_magic_key` / `has_magic_key` (2774-2803).
- **The predicates**: `spec_ability` (515-522), `confers_luck`
  (525-533 — re-grounded from `attrib.py`'s stand-in), `arti_reflects`
  (536-550), `shade_glare` (554-571), `attacks` (625-633), `defends`
  (635-683), `defends_when_carried` (686-694), `protects` (697-709),
  `set_artifact_intrinsic` (715-893), `touch_artifact` (907-974),
  `arti_immune` (978-990), `bane_applies` (992-1005),
  `spec_applies` (1008-1060), `spec_m2` (1064-1072), `spec_abon`
  (1075-1087), `spec_dbon` (1090-1109), `artifact_has_invprop`
  (2298-2305), `abil_to_adtyp` (2319-2341), `abil_to_spfx`
  (2343-2370), `what_gives` (2375-2424), `artifact_light`
  (2263-2275), `arti_speak` (2278-2296), `arti_cost` (2308-2317),
  `glow_color` / `glow_strength` / `glow_verb` (2426-2462).
- **State**: `World.artifact_info` (the `ArtiInfo` list, C's
  `artiexist[]` bits), `Item.oartifact` (exists, always 0 today) —
  filled by `mk_artifact` / `exist_artifact`.
- **The props hook**: `props.artifact_properties` (phase A's hook) ←
  `set_artifact_intrinsic`'s `spfx` / `cspfx` → the `Prop` set.
- Pins: the table's 34 rows (a generator test like
  `tests/test_monst_table.py`), `mk_artifact`'s gate (`SPFX_RESTR`,
  the gen_spe), `exist_artifact` / `find_artifact`,
  `spec_abon` / `spec_dbon` at their dice, `arti_reflects` /
  `arti_immune`'s table, `artifact_name`'s name.

**G2 — the combat**

- `artifact_hit` (1446-1721) — the 276-line hit post-processor;
  `Mb_hit` (1248-1434) — Magicbane's; `Sting_effects` (2465-2502);
  `count_surround_traps` (2707-2749) + `mkot_trap_warn` (2752-2770).
- **The call sites** (the 63 rows): `uhitm.py` (3 — `hitum`'s
  Cleaver cleave, `hmon_hitmon_weapon_melee`'s `artifact_hit` and
  `artifact_light`), `mhitm.py` (2), `mthrowu.py` (6),
  `throw.py` (16), `kick.py` (7 — `artifact-dmgval` /
  `artifact-immovable`), `monmove.py` (7 — `touch_artifact`,
  `has_magic_key`), `zap.py` (3 — `inventory_resistance_check`,
  `Half_spell_damage`, `resists_blnd_by_arti`), `attrib.py` (2 —
  Ogresmasher's A_CON), `invent.py` (2), `lock.py` (2),
  `mcastu.py` (2), `minion.py` (2 — demonbane / excalibur),
  `shk.py` (2 — `arti_cost`), `worn.py` (2 — the artifact-light
  burns), `detect.py` (1), `dogmove.py` (2), `mondata.py` (1 —
  `Resists_Elem`'s `defends`), `mplayer.py` (1).
- **Pins**: each arm's dice; the bane's `spec_applies`; the
  instakill gates; `touch_artifact`'s refusal; Magicbane's four
  outcomes.

**G3 — the invoke, the disclosure, the touch family**

- `invoke_ok` (1726-1745), `doinvoke` (1748-1759), `arti_invoke`
  (2130-2232), the 13 arms (`invoke_taming` 1768-1777,
  `invoke_healing` 1779-1815, `invoke_energy_boost` 1817-1835,
  `invoke_untrap` 1837-1845, `invoke_charge_obj` 1847-1864,
  `invoke_create_portal` 1866-1931, `invoke_create_ammo` 1933-1960,
  `invoke_banish` 1962-2019, `invoke_fling_poison` 2021-2037,
  `invoke_storm_spell` 2039-2051, `invoke_blinding_ray` 2053-2086),
  `nothing_special` (1761-1766), `arti_invoke_cost_pw` /
  `arti_invoke_cost` (2090-2128), `finesse_ahriman` (2235-2260).
- `disp_artifact_discoveries` (1146-1173) + `dump_artifact_info`
  (1176-1209) — the disclosure listing (a pure formatter, the
  `invent.display_inventory` pattern; a listing is not a turn).
- The 5.0 touch family: `retouch_object` (2507-2591), `untouchable`
  (2597-2636), `retouch_equipment` (2639-2705).
- **The command**: C's `#invoke` (`doinvoke`) — a `Command` in
  `core/commands.py` + the `step` arm; the `#invoke` extended-command
  name in `ui/console.py`.
- **Pins**: each invoke arm's cost (`arti_invoke_cost`), the
  `inv_prop` table, the discovery listing, `untouchable`'s gate.

### Phase H — the closure sweep (M)

The work list, one `--need` at a time: `prop-system` (24),
`artifacts` (44), `artifact` (10), `artifact-dmgval` (4),
`artifact-immovable` (3), `quest-artifacts` (2), `mon-nam` (3),
`worn-gear` (3), `worn-learn` (2), `worn-slots` (1), `blindfold` (1),
`doff-wear` (1), and the group's share of `mfrozen`, `minions`,
`invisibility`, `trap-type`, `welded-weapon`.

- Every row closes or is re-tokenised; a token whose last row closes
  retires to `LANDED_SYSTEMS` and out of `KNOWN_NEED_TOKENS` in the
  same commit.  `prop-system` and the artifact family are the two
  big retirements.
- The docstring sync: `core/worn.py`, `core/rings.py`, `core/props.py`
  headers; `ARCHITECTURE.md`'s `step()` diagram gains `core/do_name.py`
  + `core/artifact.py` (+ the two new commands); the "Behaviour
  decisions" bullet for the property system (its "STUBs" paragraph is
  now false); the queue item 9 (the 16 `<Type>_on` stubs are gone).
- `done/README.md`'s open-plan table row.

## 6. Order and dependencies

```
Phase 0 (the ledger) ──┬──► A (props) ──► B (the 16 on/off) ──► C (occupation/gates)
                       │      │
                       │      ├──► D (worn.c algebra + monster extrinsics)
                       │      └──► G1 (the table + predicates) ──► G2 (combat)
                       │                                     └──► G3 (invoke/touch)
                       ├──► E (x_monnam, one home) ──► F (the naming commands + generators)
                       └──► P (the TEXT question) ──► F
```

Hard prerequisites:

- **A before B**: the `<Type>_on` / `<Type>_off` arms write props
  (the writers are phase A's) and read `w_blocks`.
- **A before G1**: `set_artifact_intrinsic` / `what_gives` feed
  `props.artifact_properties`.
- **P before F**: `name_from_player` is a `getlin`.
- **F before E's last row**: `christen_monst`'s write
  (`Monster.mgivenname`) is the `des.py` `mon-nam` row's unlock; E
  and F can swap order if the field lands in E.
- **PLAN-ITEMS phase A before C's `glibr`** (`glib` state) and
  before `blessings` rows.
- **G2 after the `weapon.dmgval` / `uhitm` site** (the
  `special_dmgval` stub in `core/weapon.py` — ARCHITECTURE item 9's
  second stub pair — lands here).

## 7. Per-wave gates (unchanged)

mypy → flake8 → black → whole-suite pytest → the mutation check for
every new gate (neuter / run the keyword / restore / re-read /
re-run) → ledger recount IF a row moved (and the pinned counts in
`tests/test_skip_markers.py` updated with the wave's arithmetic) →
`nethack_index/INDEX.md` regenerated when the tree changed →
`HANDOFF.md` §2/§4 + `CHANGES.md` + this plan's status header →
commit.

## 8. C-fidelity reminders that bind this plan

- **Read every span from the symbol index first.**  `do_wear.c` is
  3.5k lines and `accessory_or_armor_on` alone 221; `artifact.c` 2.8k
  and `artifact_hit` 276, `Mb_hit` 187; `x_monnam` 207.
- **`w_blocks` is three cases** (worn.c 38-44), not a system: mummy
  wrapping blocks INVIS, cornuthaum blocks CLAIRVOYANT (non-Wizard),
  the Eyes of the Overworld block BLINDED.
- **C's `resists_*` take the MONSTER** (`Resists_Elem(mon, prop)` —
  youprop.h 286): the mask is `mresists | mextrinsics | mintrinsics`,
  then the wielded artifact's `defends`, then the worn/carried
  artifact's `defends_when_carried`, then the alchemy smock's
  altprop pair.
- **`u.uprops[p].intrinsic` is a TIMEOUT** when UP_TEMP — the port's
  `You.prop_timers` is that counter; `has_property` reads both.
- **The `<Type>_on` / `<Type>_off` pairs are producers**: yield the
  message events, write the props through `core.props`, never the
  `You` fields directly.
- **`x_monnam`'s SUPPRESS_* flags are the API** — port the bits, not
  a `capitalize()`.
- **`Monster.mgivenname` / `Item.oname` are C's mextra/oextra
  fields**; the C `nextmbuf` ring is a Python-native non-port.
- **The artifact table is generated from `include/artilist.h`** —
  never hand-typed (the monster table's rule).
- **`arti_info` is `World` state** (no module globals).
- **`artifact_hit` runs AFTER the damage roll** (uhitm's
  `hmon_hitmon_weapon_melee` site): the bane's `spec_dbon` is an
  addition to the already-rolled damage, and `spec_abon` a bonus to
  the to-hit.
- **C is ground truth**: where a re-grounded pin moves (the 22
  `_monnam` spellings, the `resists_*` signature), C's span is cited
  at the pin.

## 9. Out of scope

- **The group-9 work** — PLAN-ITEMS.md (they share only phase P).
- **`invent.c`'s inventory core** (the letters, the display half) —
  PLAN-INVENT, landed.
- **The loot menus** (`loot_classify` / `loot_xname`) — a
  monster-pack wave.
- **The prayer / sacrifice economy** (`arti_invoke`'s wish side,
  `gift_value`'s use): the `pray` plan.
- **The endgame** (the quest artifacts' roles beyond the table —
  `quest_artifacts`'s 2 rows are the quest system's).
- **`#adjust`** — PLAN-INVENT phase H.
- **The `src/pray.c` surface** — its own plan.
