# PLAN-ITEMS.md — gap-matrix row 9 (Items & objects), made DEEP

**CURRENT WAVE -- PLAN-STATE PHASE 0 + A1 + A2a + A2b-1 LANDED; H3b-3a REMAINS LANDED.**
`core/objnam.py` ports the input helpers, all three postparse stages, and
top-level `readobjnam` (objnam.c 4943-5434), including the `retry`, `srch`,
`typfnd`, `any`, and `wiztrap` labels and the portable creation/fine-tuning
arms.  The state wave adds `core/timeout.py`, `World.timers` / `timer_id`,
and `Item.timed`; `splitobj` duplicates object timers as C does.  A2a also
lands the spell-protection `nh_timeout` countdown subset; corpse/glob/burn/hatch
callbacks remain deferred.  A2b-1 also reconciles the five legacy potion
timeout names into `You.prop_timers`; potion writes now accumulate through
`add_timeout`, and blessed monster detection follows C's blessed-only write.
The current ledger is **2016 rows / 468 tokens**.

The previous uncommitted H3b-2c round was completed and audited in this round.
The full suite is **6053 passed / 64 skipped**; the ledger is **2016 rows /
468 tokens**.  Focused pins cover dispatch, creation, glob
sizes/limits, retry, substitutions, and live weapon-skill ranges.

**Still deferred:** terrain wishes, artifacts, timers/light, personal naming,
corpse/statue/figurine gender and monster-state tuning, tin variety, partly
eaten food, and the ordinary wizard glob-weight prompt (the core accepts an
optional override answer).  `makewish` (zap.c 6327-6436), `item_what`, and the
WAN_WISHING call site remain deferred.

**NEXT:** PLAN-STATE phase A2b-2 wires the reconciled property countdown into
`nh_timeout` and lands its supported expiry arms; A2b-3 then audits the `step`
call order.  Only after that does phase C
apply the queue's `TimerEvent` callbacks.  After A2b, port `makewish`
(zap.c 6327-6436) using the landed `readobjnam`; keep front-end input,
inventory, conduct/livelog, artifacts, corpse, terrain, and
`hold_another_object` tails as named skips until their systems land.


H3a remains landed: `core/wish.py` ports the pure `wishcmdassist` /
history helpers (zap.c 6178-6323), with 7 pins and per-World history state.

Status: **PHASE 0 LANDED** (the ledger truth + the `objects.c` home +
the `core/write.py` home rows; the pin moved 1708 -> 1805 rows /
436 -> 443 tokens).  **PHASE P LANDED** (the `getlin` text question;
see CHANGES.md).  **PHASE A LANDED (the portable half)**: the
`PEFFECTS` table keyed by `ObjType.POT_*` + `dopotion` / `dodrink` +
the 21 portable `peffect_*` arms + `healup` + the `make_sick` /
`make_slimed` / `make_vomiting` / `make_deaf` / `make_glib` family +
the five new `Monster` status fields (`sick` / `slimed` / `deaf` /
`glib` / `vomiting`) + the timed-intrinsic state now canonical in
`You.prop_timers` (legacy C names documented, not duplicated) + the talk-guarded
`apply_confusion` / `apply_stun` / `apply_blind` /
`apply_hallucination` upgrades; the pin moved 1812 -> 1837 rows /
448 -> 450 tokens (2 new tokens: `enlightenment`,
`attrib-exercise`).  The arms that read un-ported machinery
(enlightenment / speed / levitation / oil / acid's petrification
tail / gain_level's cursed arm / see_invisible's fruitname /
restore_ability's trouble-count / water's hliquid / invisibility's
self-message) stay NAMED SKIPs -- the ledger rows in
`core/potions.py` name them.  **PHASE A TAILS LANDED** (the eight
`peffect_*` tails + the `dopotion` disclosure split; ledger 1837 ->
1828 rows / 450 -> 449 tokens).  **PHASE B LANDED** (the dip / mix
half: `mixtype` / `potion_dip` / `H2Opotion_dip` / `dodip` /
`dip_into` + the alchemic blast + the `DipCommand` / `step()` arm +
`Item.odiluted`; 14 new named-skip rows; 1828 -> 1841 rows).  **PHASE
C LANDED** (the spellbook / memory / menu half -- code AND its test
wave: `study_book` / `learn` / `cursed_book` / `confused_book` /
`deadbook` / `take_gold` + the `core/spells.py` memory half + the
pure menu formatters; 40 new pins; 1841 -> 1828 rows; the `learn()`
C-383 fidelity fix).  **PHASE F LANDED** (F1: the engrave gates + the
small half -- `core/engrave.py`'s `can_reach_floor` / `cant_reach_floor`
/ `sengr_at` / `u_wipe_engr` / `engr_can_be_felt` / `freehand` /
`stylus_ok` / `u_can_engrave` / `read_engr_at` (re-homed from
`core/pickup.py`) / `see_engraving` / `feel_engraving` + `core/throw.py`
wiring the `dothrow.c 138` wipe; 22 new pins in
`tests/test_engrave_gates.py`; 1821 -> 1809 rows.  F2: the command half
-- `doengrave` (engrave.c 961-1285) + the `engrave` occupation
(1288-1515) + the ctx helpers (545-931) + `EngraveCommand` + the `E`
key in both front-ends; 20 new pins in
`tests/test_engrave_command.py`; the `engrave` token's last 3 rows
closed and the token retired, 2 standing rows opened (the altar-wrath
and grave-disturb arms); 1809 -> 1808 rows / 449 -> 448 tokens).
**PHASE I LANDED** (the discoveries listing -- `core/o_init.py`'s `discoveries_lines` + the sort / relic machinery, 16 new pins, the `disco-list` token retired, one `sortloot` row open; 1828 -> 1823 rows).  **PHASE G LANDED** (the magic marker's write ladder -- `core/write.py`'s `dowrite` (write.c 73-385) + `cost` / `write_ok` / `write_prompt` / `new_book_description`, the MAGIC_MARKER apply arm (apply.c 4362-4364) + the console / web ladders, 22 new pins; the `write-command` token retired, three named skips opened -- `shop-billing` / `plname` / `hold-another-object`; 22 pins; 1823 -> 1821 rows / 449 tokens).  Phases D, H-J remain (H last; E's genocide-prompt + wizard family
still open -- see the Phase E section below).  **PHASE E (core)
LANDED**: the `doread` / `seffects` split (read.c 330-648 +
2194-2292; `read_scroll` is `doread`'s alias), the text tables
88-312 verbatim, `forget` (1020-1041) wired into `seffect_amnesia`,
`display_stinking_cloud_positions` (1088-1113) as the
`cloud_target_set`, and `cant_revive` (3112-3135); 20 new pins in
`tests/test_read_phase_e.py`; ledger 1803 -> 1798 rows / 448 -> 447
tokens (`book-text` / `cloud` retired, `read-arms` entered). **PHASE E wave E1 (the genocide prompt) LANDED**: `do_genocide`
(read.c 2827-3017) + `do_class_genocide` (2639-2821) over the new
`name_to_monclass` (mondata.c 1090-1176) + the `MONSYMS_EXPLAIN`
table, wired through `ReadCommand.answer` (the front-ends ask
`scrolls.genocide_prompt`); 18 new pins; ledger 1798 -> 1798 rows /
447 -> 447 tokens (the prompt rows re-tokenised `amnesia` ->
`genocide` / `display`).  The `create_particular` wizard family
remains (wave E2, see HANDOFF.md).  **PHASE E wave E2 (the
`create_particular` family) LANDED**: the parse + creation
helpers (read.c 3137-3358) over `makemon` / `cant_revive` /
`tamedog` / `put_saddle_on_mon`, gated on the new `World.wizard`;
11 new pins; ledger 1798 -> 1798 rows / 447 -> 447 tokens.  Phase
E is done; H last (needs PLAN-EQUIPMENT phase A).
**PHASE D + D2 LANDED** (spell.c's cast path + the aimed spells;
see CHANGES.md).  Written after Wave 288 against
the tree measured that wave (suite **5368 passed / 64 skipped**;
ledger **1708 rows / 436 tokens**, pinned by
`tests/test_skip_markers.py::test_the_ledger_size_is_pinned`).  Format
follows PLAN-STATE / PLAN-APPLY: phases, each phase its own wave (or
two), every C span taken from `nethack_index/symbols/*.json` — never
from a memory of the file.

The work order today is **THIS PLAN** (`HANDOFF.md` §2: phases
F / G / I next, then D / E, H last).  Phase H's `melt-ice` rows need
PLAN-STATE phase 0's `timers` token.
The companion plan for row 10 is **PLAN-EQUIPMENT.md** (do_wear /
worn / do_name / artifact); the two share exactly one prerequisite —
the text question (`getlin`, phase P below) — and nothing else.

**Divergence policy** (PLAN-STATE's header, unchanged): the port does
not have to match C 100 %; a deliberate, user-visible divergence is
legitimate if it is written down **and the player is told**.  "C is
ground truth" governs the semantics of a branch that IS ported.

## 1. The pick

PLAN-SKELETON's gap matrix, row 9:

| # | group | C files | fn | ex% | any% | home today | verdict |
|---|---|---|---|---|---|---|---|
| 9 | Items & objects | mkobj, o_init, objects, potion, spell, zap, read, write, engrave | 422 | 16.1 | 45.7 | `mkobj.py`, `o_init.py`, `objects*.py`, `zap.py`, `scrolls.py`, `spells.py`, `potions.py`, `engrave.py` | PARTIAL — `write.c` missing; potion/spell thin |

The user's directive, this session: **row 9 and row 10 are to become
DEEP** — not "a skeleton for `write.c`", but the matrix's own DEEP
verdict, *the group's main systems exist and are tested, named skips
only*.  That is the same bar row 5 (Combat) and row 6 (Monster
system) already carry.

## 2. The measurement (this session)

Re-measured against the tree the same way the matrix was (5,235 C
function names from `nethack_index/symbols/` against the 228 Python
files under `core/`, `core/levels/`, `ui/`, `main.py`; `exact` = a
`def` of the same name exists, `any` = the identifier occurs
anywhere):

| C file | lines | fn | exact def | any | ledger rows | home today |
|---|---|---|---|---|---|---|
| `mkobj.c` | 3866 | 99 | 28 (28.3 %) | 45 (45.5 %) | 3 | `core/mkobj.py` |
| `o_init.c` | 1221 | 28 | 12 (42.9 %) | 16 (57.1 %) | **0** | `core/o_init.py` |
| `objects.c` | 38 | 1 | 0 | 0 | **0** | `core/objects.py` (unnamed) |
| `potion.c` | 2930 | 66 | 3 (4.5 %) | 25 (37.9 %) | 37 | `core/potions.py` |
| `spell.c` | 2427 | 43 | 1 (2.3 %) | 12 (27.9 %) | **0** | `core/spells.py` |
| `zap.c` | 6461 | 85 | 20 (23.5 %) | 47 (55.3 %) | 75 | `core/zap.py` + `core/destroy.py` |
| `read.c` | 3411 | 62 | 13 (21.0 %) | 52 (83.9 %) | 124 | `core/scrolls.py` |
| `write.c` | 420 | 4 | **0** | 2 (50.0 %) | **0** | **—** |
| `engrave.c` | 1792 | 34 | 7 (20.6 %) | 15 (44.1 %) | **0** | `core/engrave.py` |
| **total** | **22,566** | **422** | **84 (19.9 %)** | **214 (50.7 %)** | **239 / 82 tokens** | |

Three facts behind the numbers:

1. **The exact-name column under-reads the port, but not here.**  The
   `read.c` row is the extreme case: 13 exact names and 52 identifiers,
   because the port renamed the whole effect family (`_seffect_fire`,
   `_seffect_genocide`, ...).  The `potion.c` and `spell.c` rows are the
   opposite: the port has a *port-only* quaff (`quaff()` over a 6-row
   `_PORT_OTYP_ROWS` table) and a *port-only* cast (`cast_spell()` over
   a `ZapSpec`), so the C names (`dodrink`, `dopotion`, `peffects`,
   `study_book`, `spelleffects`) do not exist at all and the C arms
   behind them do not either.
2. **The ledger is silent where the gap is widest.**  `read.c` carries
   124 rows and `zap.c` 75, but `spell.c`, `write.c`, `engrave.c`,
   `o_init.c` carry **zero** and `mkobj.c` 3.  A ledger row is a claim
   about a deferred *branch*; those four files' branches have never been
   named.  Phase 0 is therefore real work, not bookkeeping theatre: it
   is the group's to-do list.
3. **60 of the group's 239 rows already name LANDED machinery**
   (`display` 34, `shop-billing` 12, `level-system` 6, `edog` 4,
   `shop` 2, `experience` 2 — all six are in `LANDED_SYSTEMS`).  Per
   the ledger's own rule those rows are **live divergences due to
   close**, not plans: 25 % of this group's ledger is a closure
   backlog.

### 2.1 What each file still owes (families, with spans)

The full list, grouped by the machinery each family needs.  Names in
`code` are the C function names (the target entry points).

**`mkobj.c` (3,866 lines)** — the genesis funnel is in; the residue is
five families:

| family | C functions (span) | waits for |
|---|---|---|
| the `mextra` allocator | `init_oextra`, `newoextra`, `dealloc_oextra`, `newomonst`, `free_omonst`, `newomid`, `free_omid`, `new_omailcmd`, `free_omailcmd`, `copy_oextra` (79-173, 416-448) | **Python-native divergence** — the dataclass fields *are* the extra; there is no allocator to port |
| the object timers | `start_corpse_timeout` 1388-1432, `rider_revival_time` 1370-1382, `item_on_ice` 1442-1469, `start_glob_timeout` 1472-1491, `shrink_glob` 1499-1682, `shrinking_glob_gone` 1685-1716, `maybe_adjust_light` 1718-1751, `fixup_oil` 2039-2063, `corpse_revive_type` 2143-2155, `obj_attach_mid` 2161-2169, `get_mtraits` 2215-2237, `obj_timer_checks` 2454-2518 | `timers` (PLAN-STATE phase 0/C) |
| migration | `mksobj_migr_to_species` 252-265, `extract_nobj` 2610-2629, `add_to_migration` 2712-2732 | `obj-migrating` (no migrating monsters) |
| pudding merge | `obj_absorb` 3716-3769, `obj_meld` 3782-3829, `pudding_merge_message` 3832-3864 | **new token** `pudding-merge` |
| the sanity / wizard family | `obj_sanity_check` 2963-3043, `objlist_sanity` 3046-3144, `shop_obj_sanity` 3148-3215, `mon_obj_sanity` 3218-3261, `insane_obj_bits` 3263-3289, `insane_object` 3328-3354, `init_dummyobj` 3361-3385, `check_contained` 3388-3431, `check_glob` 3434-3458, `sanity_check_worn` 3461-3652, `where_name` 3310-3324, `nomerge_exception` 3292-3301, `obj_nexto` 3657-3665, `obj_nexto_xy` 3675-3710, `container_weight` 2747-2753, `dealloc_obj_real` 2829-2858, `extract_nexthere` 2637-2655 | **new token** `item-sanity` |
| the rest | `replace_object` 640-679, `unknwn_contnr_contents` 683-695, `recreate_pile_at` 2385-2404 (shop), `mk_named_object` 2267-2282 (`objname`), `is_treefruit` 2005-2014 (`tree-fruit`), `stone_object_type` 1263-1271 + `stone_furniture_type` 1275-1295 (stone-to-flesh, phase H) | the standing tokens |

**`o_init.c` (1,221 lines)** — the discovery model is in
(`oinit`, `discover_object`, `observe_object`, `undiscover_object`,
`interesting_to_discover`, `typename`); the *discoveries listing* (C's
`\` command) is not:

| family | C functions (span) | waits for |
|---|---|---|
| the discoveries list | `dodiscovered` 763-873, `doclassdisco` 890-1127, `discovered_cmp` 552-564, `sortloot_descr` 566-591, `choose_disco_sort` 610-657, `disco_typename` 660-689, `disco_append_typename` 693-721, `disco_fmt_uniq` 724-737, `disco_output_sorted` 740-760, `get_sortdisco` 1209-1220, `oclass_to_name` 876-885 | **new token** `disco-list` |
| the tileset | `shuffle_tiles` 34-50 | **named divergence** — `TILES_IN_GLYPHMAP`; `ui/web/tiles.py` owns the mapping |

**`objects.c` (38 lines, 1 fn)** — `objects_globals_init`.  The table IS
the data (`core/objects.py`, `core/objects_data.py`,
`core/objects_defs.py`, `core/objects_enum.py`); there is no init
function to port.  **Named divergence**, no code — but the module
docstring must *name* `src/objects.c` (the skeleton tripwire's rule 1).

**`potion.c` (2,930 lines)** — today: `quaff()` dispatches 6 otyps
(`_PORT_OTYP_ROWS`) over the port's reduced `PotionType` axis, plus the
landed `potionhit` / `potionbreathe` (Waves 283-284).  What C has that
the port has not:

| family | C functions (span) | waits for |
|---|---|---|
| the status writers | `itimeout` 55-64, `itimeout_incr` 67-71, `set_itimeout` 74-79, `incr_itimeout` 82-86, `make_confused` 88-104, `make_stunned` 106-131, `make_sick` 136-192, `make_slimed` 194-218, `make_stoned` 221-240, `make_vomiting` 242-255, `make_blinded` 260-331, `toggle_blindness` 335-364, `make_hallucinated` 368-438, `make_deaf` 442-457, `make_glib` 460-468 | phase A (the counters exist; 7 of 10 statuses have a `Monster` field) |
| the quaff command | `drink_ok` 504-521, `dodrink` 525-615, `dopotion` 617-641, `peffects` 1332-1425 | phase A |
| the 30 `peffect_*` arms | 645-1330 (`peffect_restore_ability` … `peffect_polymorph`) | phase A |
| the quaff tails | `healup` 1427-1458, `strange_feeling` 1460-1476 (landed), `bottlename` 1487-1494, `speed_up` 2918-2928, `split_mon` 2872-2915, `self_invis_message` 470-478, `ghost_from_bottle` 480-500 | phase A |
| the dip / mix half | `mixtype` 2121-2209, `dip_ok` 2213-2227, `dip_hands_ok` 2230-2237, `hold_potion` 2242-2262, `dodip` 2266-2372, `dip_into` 2378-2405, `poof` 2407-2413, `dip_potion_explosion` 2416-2438, `potion_dip` 2441-2792, `H2Opotion_dip` 1497-1589 | phase B |
| the bottle / djinni | `mongrantswish` 2795-2812, `djinni_from_bottle` 2814-2868, `impact_arti_light` 1594-1621 | phase B (`impact_arti_light` re-tokenised `artifact`, PLAN-EQUIPMENT phase F) |

**`spell.c` (2,427 lines)** — 1 exact name (`spell_skilltype`) plus the
port's own `cast_spell` / `known_spells` / `spell_success_chance` /
`spell_damage_bonus` / `find_book`.  What C has that the port has not:

| family | C functions (span) | waits for |
|---|---|---|
| the spellbook | `study_book` 467-641, `learn` 355-463, `cursed_book` 129-185, `confused_book` 188-207, `deadbook` 230-339, `deadbook_pacify_undead` 210-226, `book_cursed` 342-351, `book_disappears` 645-652, `book_substitution` 657-665, `age_spells` 668-682, `spell_let_to_idx` 114-126 | phase C (`spells`) |
| the spell memory | `initialspell` 2339-2359, `known_spell` 2362-2375, `spell_idx` 2378-2387, `force_learn_spell` 2390-2413, `num_spells` 2416-2425, `losespells` 1762-1827, `spellretention` 2294-2336 | phase C (`spells`) |
| the cast menu | `dovspell` 2020-2053, `dospellmenu` 2074-2168, `sortspells` 1926-1972, `spellsortmenu` 1975-2017, `spell_cmp` 1869-1921, `show_spells` 2058-2069 | phase C (**new token** `spell-menu`) |
| the cast path | `percent_success` 2172-2292, `skill_based_spellbook_id` 863-906, `rejectcasting` 686-708, `dowizcast` 786-815, `docast` 819-829, `spelltypemnemonic` 831-853 | phase D (`spell-skill`) |
| the 5.0 spells | `cast_protection` 1103-1177, `cast_chain_lightning` 1002-1100, `propagate_chain_lightning` 951-1000, `spell_backfire` 1180-1217 | phase D |
| aimed spells | `spell_aim_step` 1606-1615, `can_center_spell_location` 1618-1624, `display_spell_target_positions` 1626-1651, `throwspell` 1654-1702, `tport_spell` 1706-1757 | phase D (**new token** `spell-targeting`) |

**`zap.c` (6,461 lines)** — 20 exact names in `core/zap.py` +
`core/destroy.py`; the beam engine (`dobuzz`, `zap_hit`,
`zap_over_floor`, `zhitu`, `bhit`, `bounce_dir`, `zap_hit`) is in.  The
65 missing names are the *ends* of the beams:

| family | C functions (span) | waits for |
|---|---|---|
| the object-hit tail | ~~`bhito` 2132-2438~~ (H1b-2b), ~~`bhitpile` 2441-2520~~ (H1b-2b), `boomhit` 4161-4247, `zhitm` 4251-4412 | phase H1; `bhito` / `bhitpile` LANDED in H1b-2b |
| the hero-hit tail | ~~`bhitm` 159-573~~ (H1b-2b), ~~`zapyourself` 2718-3027~~ (H1b-2a), `zap_steed` 3100-3155, `lightdamage` 3039-3070, `ubreatheu` 3030-3036, `exclam` 3560-3567, `hit` 3569-3582, `miss` 3584-3590 | phase H1 (hero-side needs PLAN-EQUIPMENT phase A's props); `zapyourself` LANDED in H1b-2a; `bhitm` LANDED in H1b-2b |
| the dispatch | ~~`weffects` 3444-3490~~ (H1b-2c-i), `dozap` 2640-2697, ~~`zapnodir` 2552-2616~~ (H1a), ~~`backfire` 2618-2628~~ (H1a), ~~`zapsetup` 3428-3432~~ (H1a), ~~`zapwrapup` 3434-3441~~ (H1a), ~~`skiprange` 3592-3602~~ (H1a), ~~`learnwand` 122-151~~ (H1a), ~~`release_hold` 577-609~~ (H1b-1), ~~`zappable` 2527-2536~~ (H1a), ~~`maybe_explode_trap` 3607-3637~~ (H1a), `boxlock_invent` 2700-2716 | phase H1; `weffects` LANDED in H1b-2c-i |
| the maps | `zap_map` 3641-3815, `zap_updown` 3232-3425 | phase H1 |
| the transforms | `cancel_item` 1252-1376, `cancel_monst` 3163-3229, `drain_item` 1395-1469, `polyuse` 1518-1553, `create_polymon` 1559-1647, `do_osshock` 1650-1688, `obj_unpolyable` 1691-1697, `poly_obj` 1715-2003, `stone_to_flesh_obj` 2006-2126, `blank_novel` 1380-1390, `obj_shudders` 1489-1511 | phase H2 |
| the revival | `revive` 883-1154, `revive_egg` 1156-1166, `unturn_dead` 1169-1236, `unturn_you` 1238-1249, `zombie_can_dig` 862-875, `montraits` 712-827, `get_obj_location` 653-689, `get_mon_location` 691-709, `get_container_location` 840-859, `probe_objchain` 611-623, `probe_monster` 625-640 | phase H2 (`revival`, `corpses`, `riders`) |
| the terrain | `melt_ice` 5053-5093, `start_melt_ice_timeout` 5101-5125, `melt_ice_away` 5132-5146, `fracture_rock` 5550-5592, `break_statue` 5595-5619 | phase H2 (`melt-ice` → PLAN-STATE's timer queue) |
| the resist / misc | `resist` 6113-6172, `adtyp_to_prop` 5667-5685, `item_what` 5735-5777, `do_enlightenment_effect` 2538-2546, `spell_hit_bonus` 3522-3558, `ubuzz` 4772-4776, `buzz` 4778-4782 | phase H1/H3 |
| the wish | `makewish` 6327-6436, `wishcmdassist` 6178-6233, `wish_history_add` 6240-6269, `wish_history_flush` 6272-6284, `wish_history_menu` 6288-6323 | phase H3 (`wizard`) |

**`read.c` (3,411 lines)** — the strongest file by identifier (83.9 %)
and the weakest by exact name (13): the port renamed the whole
`seffect_*` family to `_seffect_*` and `doread` to `read_scroll`.  What
is actually missing:

| family | C functions (span) | waits for |
|---|---|---|
| the text tables | `erode_obj_text` 88-97, `tshirt_text` 99-188, `hawaiian_motif` 190-222, `hawaiian_design` 224-252, `apron_text` 254-282, `candy_wrapper_text` 296-301, `assign_candy_wrapper` 304-312 | phase E (**new token** `book-text`) |
| the read command | `doread` 330-648 (the port's `read_scroll` is its body), `learnscrolltyp` 57-66, `learnscroll` 69-76, `seffects` 2194-2292 (the port's `read_scroll` ladder) | phase E (`scroll-discovery`) |
| the recharge tail | `cap_spe` 79-86, `stripspe` 652-665, `p_glow1` 667-671, `p_glow2` 673-678, `p_glow3` 680-686, `charge_ok` 689-725 | phase E (`tool-state`) |
| the forget / genocide | `forget` 1020-1041, `do_class_genocide` 2638-2821, `do_genocide` 2826-3017, `cant_revive` 3112-3135 | phase E (`amnesia`, `genocide`) |
| the cloud / wizard | `do_stinking_cloud` 3082-3106, `display_stinking_cloud_positions` 1088-1113, `create_particular_parse` 3137-3250, `create_particular_creation` 3252-3358, `create_particular` 3372-3409 | phase E (`getpos`, `wizard`) |

**`write.c` (420 lines, 4 fn)** — **no home at all**:

| C function | span | what it is |
|---|---|---|
| `cost` | 13-57 | the base price of the scroll / spellbook being written (SPBOOK `10 * oc_level`; the SCR_* ladder; `impossible` + 1000) |
| `write_ok` | 60-70 | the getobj callback: SCROLL_CLASS or SPBOOK_CLASS; blank paper is SUGGEST, else DOWNPLAY |
| `dowrite` | 73-385 | the whole command: the nohands / Glib gates, the paper prompt, the blank check, the "What type of scroll do you want to write?" getlin, the name match loop (`by_name` / `by_descr`, the deferral chance for `oc_uname`), the success roll, the `mksobj` of the new scroll + the marker `spe` decrement, the failure tail |
| `new_book_description` | 394-418 | a new spellbook's description (the shuffled-descr slot) |

**`engrave.c` (1,792 lines)** — 7 exact names (the model:
`engr_at` / `make_engr_at` / `del_engr_at` / `wipe_engr_at` /
`wipeout_text` / `freehand` / `make_grave`) — the *player-facing* half
is absent:

| family | C functions (span) | waits for |
|---|---|---|
| the engrave command | `doengrave` 961-1285, `engrave` 1288-1515, `doengrave_ctx_init` 545-581, `doengrave_sfx_item_WAN` 584-744, `doengrave_sfx_item` 747-898, `doengrave_ctx_verb` 901-931 | phase F (`engrave`) |
| the gates | `u_can_engrave` 503-542, `stylus_ok` 481-500, `can_reach_floor` 187-215, `cant_reach_floor` 218-229 | phase F |
| the read half | `read_engr_at` 318-406, `sengr_at` 251-262, `engr_can_be_felt` 297-316, `see_engraving` 1745-1749, `feel_engraving` 1753-1763, `blengr` 1786-1790 | phase F |
| the rest | `random_engraving` 51-64, `u_wipe_engr` 264-269, `rloc_engr` 1688-1703, `disturb_grave` 1728-1743 | phase F |
| the save / sanity half | `sanitize_engravings` 1519-1527, `forget_engravings` 1530-1543, `engraving_sanity_check` 1545-1570, `save_engravings` 1572-1602, `rest_engravings` 1605-1641, `engr_stats` 1647-1662, `del_engr` 1666-1685 | **named divergence** (the pickle save is the serializer, PLAN-STATE phase D; `engr_stats` is wizard) |

## 3. What DEEP means for this row (the acceptance bar)

The matrix's DEEP verdict, made mechanical — the seven skeleton
criteria of PLAN-SKELETON §4 plus the three the deep groups already
carry:

1. **Every file homed.**  All nine C files are named in a
   `core/*.py` docstring: `mkobj.c`→`core/mkobj.py`,
   `o_init.c`→`core/o_init.py`, `objects.c`→`core/objects.py`,
   `potion.c`→`core/potions.py`, `spell.c`→`core/spells.py`,
   `zap.c`→`core/zap.py` + `core/destroy.py`, `read.c`→`core/scrolls.py`,
   `write.c`→**`core/write.py` (new)**, `engrave.c`→`core/engrave.py`.
2. **The C entry points exist under their C names.**  The end state
   has `dodrink` / `dopotion` / `peffects` / `dodip` / `potion_dip`
   (potion.c), `study_book` / `learn` / `spelleffects` / `dovspell`
   (spell.c), `dozap` / `weffects` / `bhito` / `bhitm` / `zapyourself`
   / `revive` / `cancel_item` / `drain_item` / `poly_obj` /
   `stone_to_flesh_obj` / `makewish` (zap.c), `doread` / `seffects`
   (read.c), `dowrite` (write.c), `doengrave` / `read_engr_at`
   (engrave.c), `dodiscovered` / `doclassdisco` (o_init.c) — as
   *wrapper names* over the port's existing renamed bodies where the
   body is the same code (the `_seffect_*` family keeps its names; the
   C name is the entry point of `read_scroll`'s ladder, documented).
3. **No `NotImplementedError` in the group's own surface.**  Today
   `core/scrolls.py` raises on the un-dispatched scroll arm (6
   occurrences).  DEEP means the group's modules raise no
   `NotImplementedError` — a deferred branch is a ledger row.
4. **The state has a home.**  New fields go on `World` / `Item` /
   `Monster` / `You` (never module globals): `You.spells` /
   `SpellMem` already exist (phase C fills `SpellMem.known`, C's
   `spellknow`); the book-text tables are data (phase E); the
   discoveries list needs nothing new (it formats `o_init`'s
   per-game state).
5. **The commands are reachable.**  `#quaff` (exists), `#dip` (new
   `DipCommand`), `#cast` (exists), `E` engrave (new
   `EngraveCommand`), `#write` = the `ApplyCommand` MAGIC_MARKER arm
   (`core/apply.py`'s `SKIP: apply.c 4362-4364 — needs engrave` closes),
   `\` discoveries (a `DiscoveriesCommand` *listing*: a render, not a
   turn, like `ListCommand`).
6. **A pin per entry point**, at the die boundary where a draw is
   involved (the `make_*` durations, the `peffect_*` says, the
   `percent_success` roll, the wish loop's draws).
7. **The ledger is the to-do list.**  Every branch the plan does not
   reach has its row; a token whose last row closes is retired to
   `LANDED_SYSTEMS` in the same commit.
8. **No dead module / no second home.**  `quaff()` and `read_scroll()`
   stay the Python-facing names *only* where the C name would be a
   lie — otherwise the C name becomes the entry point (the repo's "one
   C function, one home" rule, ARCHITECTURE item 9).
9. **The docstrings say what is true** — the module docstrings *are*
   the status of the port.

## 4. Design decisions that bind

1. **The status counters are the port's `itimeout` axis.**  C writes
   `u.uprops[CONFUSION].intrinsic = xtime` through `make_confused`.
   The port's statuses are plain ints on `Monster` (`confused`,
   `stunned`, `blind`, `hallucinating`, `stoned`, `poisoned`,
   `sleeping`) ticked by `rules.tick_actor`.  The `make_*` family
   writes **those** counters with C's duration formula and emits C's
   message lines; `itimeout` / `itimeout_incr` / `set_itimeout` /
   `incr_itimeout` are the four small arithmetic helpers over the same
   counters.  **Three statuses have no field yet** (`sick`, `deaf`,
   `glib`, plus `vomiting`/`slimed`): phase A adds them as `Monster`
   fields (`sick`, `deaf`, `glib`, `slimed`, `vomiting`) with the C
   tick in `rules.tick_actor` — that is *this* plan's state work, not
   PLAN-STATE's (C's `nh_timeout` only *counts them down*; the writers
   are potion.c's).
2. **`PotionType` is not the dispatch axis; `ObjType` is.**  C's
   `peffects` switches on `otmp->otyp` (1332-1425).  The port's
   `PotionType` is a reduced list; phase A replaces the 6-row
   `_PORT_OTYP_ROWS` set with a **`PEFFECTS` table** keyed by
   `ObjType.POT_*` in the `core/zap.py` `ZAP_EFFECTS` style, and every
   arm is a function `peffect_<name>(world, actor, item, rng)`.
   `PotionType` stays for the demo axis (no renumbering; the
   `otypes` table already carries the `POT_*` rows).
3. **`dodrink` is the command, `dopotion` is the shared effect
   dispatcher** (C 525-641: `dodrink` is the `#quaff` command;
   `dopotion` the entry the fountains and the potionbreath call too).
   The port's `quaff()` becomes an alias/wrapper over `dopotion`; the
   existing `tests/test_potions.py` pins the wrapper.
4. **The dip half needs a new command, and the fountain half is named.**
   `dodip` (potion.c 2266-2372) is C's `#dip`.  Its dungeon-feature
   arm (dipping into a fountain / sink) belongs to `fountain.c` (group
   11, not this plan): the port's `dip_into`/`H2Opotion_dip` take a
   `terrain` argument and the fountain caller is a named skip with the
   `fountain` token.  The potion-on-potion path (`mixtype` +
   `potion_dip`) is the real work.
5. **`mixtype` is a TABLE, not a ladder.**  C's 89-line `mixtype`
   (2121-2209) is a case ladder that returns the mixed otyp.  Port it
   as the function (the same switch, so the spans map one-to-one) and
   pin the pairs the table exercises.
6. **The spell memory is `You.spells`** (a `MAXSPELL` slot list of
   `SpellMem(sp_id, sp_lev, known)` — already in `core/types.py`).
   C's `svs.spl_book[]` lives in a save-bag global; the port keeps it
   on the `You` extra (the hero is its only reader).  Phase C fills
   `SpellMem.known` (C's `spellknow`/`incrnknow`) and adds the
   `spellretention` / `age_spells` writers.  **No new container.**
7. **`percent_success` is the real C formula** (spell.c 2172-2292) —
   the port's `spell_success_chance` is the documented demo collapse
   (INT base minus the unskilled penalty).  Phase D lifts the collapse
   when the skill state is read: `You.skills` exists
   (`core/weapon.py`'s `skill_level`), so `spell_skilltype` +
   `skill_based_spellbook_id` + `percent_success` can be ported whole.
   **This is a re-grounding wave**: the existing `test_spells.py` pins
   at the 100-sided boundary will move, deliberately, with C's span
   cited at each pin.
8. **`doread` is `read_scroll`'s C name.**  The port's `read_scroll`
   body is C's `doread` (read.c 330-648) + `seffects` (2194-2292)
   fused.  Phase E splits it: `doread` (the command: the getobj
   results, the `pickup_prev` clear, the scroll-vs-book route at
   609-611, the "As you read the scroll, it disappears." line, the
   `useup`) and `seffects` (the dispatch table).  The
   `_seffect_*` names stay (they are the arms, not the dispatcher).
9. **The text prompt is a new question kind** (`getlin`).  `write.c`
   (phase G), `engrave.c` (phase F) and PLAN-EQUIPMENT's naming layer
   all need "type a line".  The port's question ladder is
   `ui/prompts.py` (`ITEM` / `DIRECTION` / `THROW` / `YN` / `COORD`);
   phase P adds `TEXT` (the `getlin` token, 1 row today in
   `core/teleport.py`) next to `COORD`: a core-side
   `TextQuestion(prompt, default)` + `TextAnswer`, the `ui/prompts.reply`
   arm, and the console's line read.  Both plans list it; whoever gets
   there first lands it.
10. **`dowrite` writes a scroll/spellbook from a blank paper with a
    magic marker** — it is the MAGIC_MARKER apply arm (apply.c
    4362-4364), **not** a command.  No new Command dataclass; the
    `ApplyCommand` routes it (the SKIP row at `core/apply.py:82` closes).
11. **`doengrave` is the `E` command** (cmd.c 1720-1721).  New
    `EngraveCommand` in `core/commands.py`, the `step` arm, the `E`
    binding in `ui/console.py` + `ui/web/server.py`.  The engraving
    *text* is the TEXT question (phase P); the *stylus* choice is a
    getobj prompt (the `ui/prompts.py` `apply_ok`-style callback).
12. **The zap.c ends of the beams are effect-yielding producers**
    (PLAN-ZAP-PURE's rule).  `bhito`, `bhitm`, `zapyourself`,
    `zap_map` yield their damage/status intents and are driven by
    `rules.run_effects`; they never write the world directly except
    through the item-movement channel.  The plan's phases therefore
    land *one* arm's producer plus its wiring, never a "half arm".
13. **The `display`-token rows are a closure sweep, not code.**  The
    oracle says `display` has landed.  Of the 34 group-9 `display`
    rows, the ones that are colour words (`hcolor` / `p_glow`'s hue)
    need one small primitive — the C colour-name table — and the
    rest (`update_inventory`, `newsym`, `disp.botl`) are **named
    divergences**: the renderer repaints the whole frame, so the
    dirty-flag is a no-op.  Phase J records which is which.
14. **The Python-native divergences are written down, not ported.**
    The `mextra` allocators, `nextmbuf` / the fixed name buffers, the
    `save_*`/`rest_*` engraving pair (the pickle is the serializer),
    `shuffle_tiles` (tiles are the window's) — each gets a docstring
    paragraph, no ledger row (there is no branch to close).

## 5. The phases

Effort: S ≈ a small wave, M ≈ a normal wave, L ≈ 2-3 waves.  The chain
is `0 → P → {A, C, F, G, I}` and `A → B`, `C → D`, `C → E`, `H` last of
the item work (it needs PLAN-EQUIPMENT phase A for the hero-side
props).

| Phase | Module | C file (fn) | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth + `objects.c` home | — | S | — |
| P | `ui/prompts.py` TEXT question + `text_question` | `getlin` | S | — |
| A | `core/potions.py` — the quaff ladder | potion.c 55-1476, 2872-2928 | L | P, 0 |
| B | `core/potions.py` — the dip / mix half | potion.c 1497-2868 | L | A |
| C | `core/spells.py` — the spellbook, the memory, the menu | spell.c 114-708, 1762-2425 | L | 0 |
| D | `core/spells.py` — the cast path + the 5.0 spells | spell.c 786-829, 951-1217, 1384-1757, 2172-2292 | M | C |
| E | `core/scrolls.py` — `doread`, the text tables, the forgone | read.c 57-408, 1020-1041, 1088-1113, 2194-2292, 2638-3409 | L | C |
| F | `core/engrave.py` — the player-facing half | engrave.c 51-64, 187-406, 473-931, 961-1763, 1786-1790 | M | P |
| G | `core/write.py` — `dowrite` | write.c 13-418 | M | P |
| H1 | `core/zap.py` — the beam ends (objects, hero, dispatch, maps) | zap.c 159-573, 2552-3815, 4161-4412 | L | A (props) |
| H2 | `core/zap.py` — the transforms, the revival, the terrain | zap.c 611-1249, 1252-2126, 5053-5619 | L | H1 |
| H3 | `core/zap.py` — the wish | zap.c 5667-6436 | M | H1 |
| I | `core/o_init.py` — the discoveries list | o_init.c 552-1220 | S | 0 |
| J | the closure sweep | — | M | A..I |

### Phase 0 — the ledger truth, and the `objects.c` home (S)

The group's to-do list does not exist for four of its nine files.
This phase writes it, and claims the one orphan home.

- **`core/objects.py`**: name `src/objects.c` in the docstring;
  record `objects_globals_init` as a Python-native divergence (the
  tables are module data; there is nothing to initialise).  No code.
- **Rows to write** (each a verified span; check the symbol index
  before writing, per HANDOFF §3.3):
  - `mkobj.c`: the five families of §2.1 — `timers` (the object-timer
    family, *only where PLAN-STATE phase C does not already carry
    them*), `obj-migrating` (migration), `item-sanity` (the sanity
    family), `pudding-merge`, `shop-replace` / `shop-object` (the
    shop-object family), `objname` (`mk_named_object`), `tree-fruit`
    (`is_treefruit`), `polymorph` (`stone_object_type` /
    `stone_furniture_type`).
  - `o_init.c`: `disco-list` (the listing family — the **new token**).
  - `potion.c`: `potion-quaff` rows where no standing token fits;
    reuse `prop-system`, `invisibility`, `unaware`, `pestilence`,
    `monster-blind`, `blessings`, `mon-worn-gear`, `saddle-glow`,
    `shop-billing`, `display` where they already name the half.
  - `spell.c`: `spells` (the book + memory: the standing token),
    `spell-menu` (**new**), `spell-skill` (standing),
    `spell-targeting` (**new**).
  - `read.c`: `book-text` (**new**), `scroll-discovery` (standing),
    `tool-state` (standing), `amnesia` (standing), `genocide`
    (standing), `wizard` (standing), `getpos` (standing — the port's
    `getpos` landed, so those rows are closure candidates).
  - `write.c`: `write-command` (**new**) — the whole file.
  - `engrave.c`: `engrave` (standing — the token exists *for* the
    doengrave / read_engr_at half).
- **New tokens to enter `KNOWN_NEED_TOKENS`** (7): `disco-list`,
  `spell-menu`, `spell-targeting`, `book-text`, `write-command`,
  `item-sanity`, `pudding-merge`.
- **Pins**: the ledger count pin moves (`tests/test_skip_markers.py`
  — the row count and token count both change; update the comment
  with the wave's arithmetic, the house style).  `tools/list_skips.py
  --check` clean.
- **No mutation check** (comments-only marking wave — the house rule).

### Phase P — the text question (`getlin`) (S) — LANDED

The shared prerequisite for `write`, `engrave`, `#name` and three
standing `getlin` rows elsewhere (`teleport.py` 1190-1291's level
teleport, `minion.bribe`, `polymorph`'s controlled form).

- `ui/prompts.py`: a `TEXT = "text"` question kind next to `COORD`;
  `text_question(prompt: str, default: str = "") -> Question`; a
  `_text_prompt` renderer; `_text_answer` accepting any line, ESC =
  C's quitchar (`CANCEL`, "Never mind.").
- `core/` side: the question is data (no new module needed) — a
  `TextQuestion` value the caller builds and `step` answers with the
  `TextAnswer` text.  The console's `input()` already exists
  (`ui/console._Console`); the web port returns the text in the POST
  body.
- Pins: the prompt text round-trip; ESC cancels; the answer is
  trimmed by `mungspaces` where C does (write.c 128); the web reply
  path; a `test_console` keymap pin.
- Ledger: the `getlin` row in `core/teleport.py` closes; the token
  stays until the last row closes.

### Phase A — potion.c: the quaff ladder (L)

`core/potions.py`, the biggest single win in the group: 3 of 66 exact
names → the whole quaff surface.

- **State** (3 new `Monster` fields): `sick`, `deaf`, `glib` (C's
  `u.usick_time` / `u.udeaf` / `u.uglib` — `slimed` and `vomiting`
  too: 5).  `rules.tick_actor` ticks them in C's order; the `You`
  doc / `Monster` docstring lists them.
- **The `itimeout` four** (55-86): over the counters above.
- **The `make_*` ten** (88-468): `make_confused`, `make_stunned`,
  `make_sick`, `make_slimed`, `make_stoned`, `make_vomiting`,
  `make_blinded`, `toggle_blindness`, `make_hallucinated`,
  `make_deaf`, `make_glib` — each writes the counter with C's formula
  and emits C's line (C's `talk` argument is the guard).
- **`dodrink`** (525-615) — the `#quaff` command: the `Strangled`
  refusal, `drink_ok`'s getobj, `dopotion`.
- **`dopotion`** (617-641) + **`peffects`** (1332-1425) — the
  dispatcher: the `potion_nothing` / `potion_unkn` feel lines, the
  `makeknown` / `trycall` split, the `useup`.
- **`PEFFECTS`**: a table keyed by `ObjType.POT_*` holding the 30
  `peffect_*` arms (645-1330): restore_ability, hallucination, water,
  booze, enlightenment, invisibility, see_invisible, paralysis,
  sleeping, monster_detection, object_detection, sickness, confusion,
  gain_ability, speed, blindness, gain_level, healing, extra_healing,
  full_healing, levitation, gain_energy, oil, acid, polymorph.
- **The tails**: `healup` (1427-1458), `bottlename` (1487-1494),
  `speed_up` (2918-2928), `split_mon` (2872-2915), the two bottle
  messages (`self_invis_message` 470-478, `ghost_from_bottle` 480-500
  — the ghost arm needs `ghost_from_bottle`'s mon placement, a
  `makemon` call).
- **Closes**: the potion.c rows whose token is this system —
  `prop-system` ×3 (the "no hero fast timeout / blind timeout" rows
  become live), `invisibility` ×2, `unaware` ×2, `pestilence` ×2,
  `monster-blind` ×1, `blessings` ×1, `wake` ×1, `mon-worn-gear` ×1,
  `saddle-glow` ×2, `shop-billing` ×1, the `display` ×9 (the naming /
  `Tobjnam` half is now supported; what remains is re-tokenised).
- **Pins** (`tests/test_potions.py` grows; a new
  `tests/test_peffects.py` for the arms): every `make_*` at its die
  boundary (`rnd(5)`, `rn1(8,2)`, the `!rn2(5)` resist rolls), each
  `peffect_*`'s observable (the counter / the hp / the message), the
  `PotionType` → `ObjType` mapping table, the un-dispatched row test
  (C's switch has no default), the `dopotion` feel lines.
- **Mutation gates**: the `make_confused` duration formula; the
  `peffects` dispatch key; the `potion_nothing` line's guard.

### Phase B — potion.c: the dip / mix half (L)

- **`mixtype`** (2121-2209) — the mixing ladder as C writes it.
- **`dip_ok` / `dip_hands_ok` / `hold_potion` / `dodip`**
  (2213-2372): the `#dip` command → new `DipCommand(letter, what)` in
  `core/commands.py`, the `step` arm, the `d`-adjacent keymap entry.
- **`potion_dip`** (2441-2792 — the 352-line head), `dip_into`
  (2378-2405), `poof` (2407-2413), `dip_potion_explosion` (2416-2438).
- **`H2Opotion_dip`** (1497-1589) — the water-dip half; the fountain
  caller is a named skip (`fountain`, group 11).
- **`mongrantswish` / `djinni_from_bottle`** (2795-2868) — the djinni
  (needs `makemon` + the wish path of phase H3: the smoke's wish is
  the same `makewish`).
- **`impact_arti_light`** (1594-1621) → re-tokenised `artifact`
  (PLAN-EQUIPMENT phase F).
- **Pins**: the mix table's rows (each pair's result), the
  dip-into-potion explosion's damage dice, the water dilution, the
  `poof` line, the djinni's one-wish gate.

### Phase C — spell.c: the spellbook, the memory, the menu (L)

- **The book** (114-682): `study_book` (467-641), `learn`
  (355-463), `cursed_book` (129-185), `confused_book` (188-207),
  `deadbook` (230-339), `deadbook_pacify_undead` (210-226),
  `book_cursed` (342-351), `book_disappears` (645-652),
  `book_substitution` (657-665), `age_spells` (668-682),
  `spell_let_to_idx` (114-126).
  The port's `read_book` (scrolls.py) becomes the arm of
  `study_book`; the "one charge per cast, book survives" collapse is
  re-grounded to the C spans (the `spe` page counter already exists).
- **The memory** (1762-1827, 2294-2425): `initialspell`,
  `known_spell`, `spell_idx`, `force_learn_spell`, `num_spells`,
  `losespells`, `spellretention`; `SpellMem.known` becomes the C
  `spellknow`/`incrnknow` pair.
- **The menu** (1869-2168): `spell_cmp`, `sortspells`,
  `spellsortmenu`, `dovspell`, `show_spells`, `dospellmenu` — the
  spell list as a pure formatter (the `invent.display_inventory`
  pattern) plus the `CastCommand`'s menu (already in `ui/prompts.py`).
- **Pins**: the study roll (blessed/cursed/confused arms), the
  `book_disappears` chance, `age_spells`' retention ladder, the menu
  order (`spell_cmp`'s tie-breaks), the `SpellMem.known` transitions.
- **Closes**: the `spells` token's standing rows.

### Phase D — spell.c: the cast path and the 5.0 spells (M) — **LANDED** (the aimed spells split off as `spell-targeting` / phase D2 — **LANDED**, see the D2 entry below)

- **`percent_success`** (2172-2292) lifted whole: the INT / WIS /
  skill terms, the `spellev` difficulty growth, the role-skill table
  (`You.skills` + `spell_skilltype` 855-859).  `skill_based_spellbook_id`
  (863-906) follows.
- **The command**: `docast` (819-829), `rejectcasting` (686-708),
  `dowizcast` (786-815, the wizard-mode cast).
- **The 5.0 spells**: `cast_protection` (1103-1177),
  `cast_chain_lightning` (1002-1100) + `propagate_chain_lightning`
  (951-1000), `spell_backfire` (1180-1217).
- **The aimed spells**: `spell_aim_step` (1606-1615),
  `can_center_spell_location` (1618-1624),
  `display_spell_target_positions` (1626-1651), `throwspell`
  (1654-1702), `tport_spell` (1706-1757) — over the landed `getpos`
  (`core/getpos.py`, the COORD question).
- **Pins**: percent_success at its percentile boundary (the
  re-grounded pins — C wins), the fizzle's energy/no-energy split,
  the chain-lightning arc draws, the protection's AC bonus, the
  aimed-spell's target set.
- **Closes**: `spell-skill` (2 rows).

### Phase D2 — spell.c: the aimed spells (S) — **LANDED**

- **`spell_aim_step` (1606-1615), `can_center_spell_location`
  (1618-1624), `display_spell_target_positions` (1626-1651)** —
  `core/spells.py` (the highlight window as `World.getpos_state.
  spell_target_set`; `walk_path` (dothrow.c 656-735) in
  `core/throw.py`).
- **`throwspell` (1654-1702)** over `core/getpos.py`: the front-end
  COORD ask with `getpos_sethilite` installed (`CastCommand.coord`
  + `spells.cast_coord_prompt`); the skilled fireball arm
  (spelleffects 1421-1452) bursts with `_fireball_burst`.  The
  water gates collapse to the constant False (no `uinwater`).
- **`tport_spell` (1706-1757)** over `You.spells` (the hideaway
  pair; the return value is the reverse operation).
- **Pins**: 22 (`tests/test_spells_targeting.py`).  **Closes**:
  the `spell-targeting` token (its last row, 1804 -> 1803 rows,
  449 -> 448 tokens).

### Phase E — read.c: `doread`, the text tables and the leftovers (L) — **CORE LANDED** (the split, the text tables, the recharge tail's cap_spe / charge_ok, `forget`, the cloud highlight, `cant_revive`); the genocide prompt (`do_class_genocide` + `do_genocide`'s getlin ladder) and the `create_particular` wizard family remain

- **The split**: `doread` (330-648) becomes the entry point (the
  getobj result, `pickup_prev`, the 609-611 scroll-vs-book route, the
  "As you read the scroll, it disappears." line and its `nodisappear`
  exceptions, the `useup`); `seffects` (2194-2292) is the dispatch
  table.  `read_scroll` keeps its name as `doread`'s Python alias (the
  existing pins).
- **The text tables** (88-312): `erode_obj_text`, `tshirt_text`,
  `hawaiian_motif`, `hawaiian_design`, `apron_text`,
  `candy_wrapper_text`, `assign_candy_wrapper` — a data module or the
  top of `core/scrolls.py`, C's strings verbatim.
- **The recharge tail** (79-86, 652-725): `cap_spe`, `stripspe`,
  `p_glow1-3`, `charge_ok` — the `tool-state` rows.
- **`forget`** (1020-1041) — the amnesia scroll's real forget (needs
  phase C's spell memory): C's Maud ladder and the
  `forget_engravings` / `forget_objects` calls.
- **The genocide pair** (2638-3017) -- **LANDED (wave E1)**:
  `do_class_genocide` (the blessed class arm) + `do_genocide`'s
  getlin ladder, over the new `name_to_monclass`; `ReadCommand.answer`
  carries the typed line.  The second-and-later prompt suffix and
  the 5-try exhaustion stay named (the front-end re-asks on a
  refusal line).
- **The cloud / wizard / particular**: `do_stinking_cloud`
  (3082-3106) + `display_stinking_cloud_positions` (1088-1113) over
  the landed `getpos`; `cant_revive` (3112-3135);
  `create_particular_parse` / `create_particular_creation` /
  `create_particular` (3137-3409) — wizard mode.  **LANDED (wave
  E2)**: the parse + creation helpers (over `makemon` /
  `cant_revive` / `tamedog` / `put_saddle_on_mon`, gated on
  `World.wizard`); the entry's 5-try getlin ladder stays a named
  `wizard` row until a wizard-mode entry exists.
- **The `display` closure**: the 16 `display` rows in `scrolls.py`
  are triaged: the colour-word ones get the `hcolor` table (phase J),
  the redraw ones become named divergences.
- **Pins**: the text tables' strings, `forget`'s ladder, the class
  genocide's class prompt, `cant_revive`'s gate, the
  `display_stinking_cloud_positions` highlight set.

### Phase F — engrave.c: the player-facing half (M) — **LANDED** (F1: the gates + the small half; F2: the command)

- **F1 status**: the gates + the small half landed (the bullets below,
  minus the command); `read_engr_at` re-homed from `core/pickup.py`
  (its C 339/345 `!Blind || can_reach_floor` guard ported
  faithfully); 22 pins (`tests/test_engrave_gates.py`).  **F2 status**:
  the command half landed --
  `doengrave` + `engrave` + the ctx helpers + `EngraveCommand` + the
  `E` key in both front-ends; 20 pins
  (`tests/test_engrave_command.py`); the `engrave` token retired in the
  same commit that closed its last 3 rows (2 standing rows re-opened:
  the 1022 prayer/altar-wrath arm, the 1030-1036 grave/disturb arm).
- **The command** (961-1515): `doengrave` + `engrave` + the context
  helpers (545-931: `doengrave_ctx_init`, `doengrave_sfx_item_WAN`,
  `doengrave_sfx_item`, `doengrave_ctx_verb`) — the `E` command:
  `EngraveCommand`, the `step` arm, the `E` key in both front-ends.
  The stylus ladder (wand of digging / blade / marker / finger) is
  C's; the text is the TEXT question (phase P); the wand's charge
  burn is the `doengrave_sfx_item_WAN` half.
- **The gates** (187-229, 481-542): `u_can_engrave`, `stylus_ok`,
  `can_reach_floor`, `cant_reach_floor`.
- **The read half** (251-316, 318-406, 1745-1763, 1786-1790):
  `read_engr_at` (the `sengr_at` + `engr_can_be_felt` gates, the
  hallucination texts), `see_engraving`, `feel_engraving`, `blengr`.
  `read_engr_at` is called from the move hook (C's `spoteffects`).
- **The rest**: `random_engraving` (51-64), `u_wipe_engr` (264-269 —
  closes the `throw.py` row `dothrow.c 138`), `rloc_engr`
  (1688-1703), `disturb_grave` (1728-1743).
- **The save / sanity half** becomes a docstring note (the pickle is
  the serializer; `engr_stats` is wizard).
- **Pins**: the stylus ladder's `spe` burn, the `can_reach_floor`
  gate (levitation / pool), `read_engr_at`'s per-message ladder, the
  `u_wipe_engr` count, `random_engraving`'s once-per-turn gate.

### Phase G — write.c: `dowrite` (M)

The file's whole home is new: **`core/write.py`**.

- `cost` (13-57) — the price table (SPBOOK `10 * oc_level`, the
  SCR_* ladder, the `impossible` + 1000 fall-through).
- `write_ok` (60-70) — the getobj callback (SCROLL_CLASS /
  SPBOOK_CLASS; blank paper SUGGEST, else DOWNPLAY).
- `dowrite` (73-385) — the command body: the `nohands` / Glib gates,
  the paper prompt, the Blind gates, the blank check + `makeknown`
  (123), the getlin "What type of scroll do you want to write?", the
  name normalisation (132-142), the by-name / by-descr match loop with
  the `oc_uname` deferral chance (144-260), the success roll, the
  `mksobj` of the new scroll, the marker's `spe` burn, the failure
  tails.
- `new_book_description` (394-418) — the spellbook description slot.
- **Wiring**: `core/apply.py`'s MAGIC_MARKER arm (apply.c 4362-4364)
  → `write.dowrite`; the `SKIP: apply.c 4362-4364 — needs engrave`
  row at `apply.py:82` closes.
- **Pins**: the cost table's rows; the blank-paper refusal; the
  no-match refusal; the marker charge burn; the success roll's die
  boundary; the `spe` cap (marker's 96-use behaviour is in
  `u_init.py` 1271); a wrong-class paper is not offered.
- **Ledger**: write.c's 4 rows close; `write-command` retires to
  `LANDED_SYSTEMS`.

### Phase H — zap.c: the ends of the beams (L, three waves)

> **STATUS (wave H2a LANDED)**: the cancellation family landed --
> `cancel_item` / `blank_novel` / `drain_item` / `cancel_monst`
> (zap.c 1252-1469, 3163-3229) + the `CancelMonstEvent` intent through
> `rules.apply_cancel_monst`; the bhitm / zapyourself / bhito call sites
> wired.  Remaining H2: the transform family (`polyuse` /
> `create_polymon` / `do_osshock` / `obj_unpolyable` / `poly_obj` /
> `stone_to_flesh_obj`, zap.c 1518-2126), then revival (H2b/c).

**H1 — the beam ends (object / hero / dispatch / maps)**

- `bhito` (2132-2438) and `bhitpile` (2441-2520): the beam-hits-object
  switch (the potion/scroll/book destruction, the door/statue/trap
  arms, the "The <obj> is hit!" lines).
- `bhitm` (159-573): the beam-hits-monster switch — the 415-line head
  the port never ported (`zap_hit`'s `zhitu` covers the hero's beam
  at a monster; `bhitm` is the monster-side / wand-side detail).
- `boomhit` (4161-4247), `zhitm` (4251-4412) — the wand-of-fire /
  cold / lightning direct-hit arms.
- `weffects` (3444-3490), `dozap` (2640-2697), `zapnodir`
  (2552-2616), `backfire` (2618-2628), `zapsetup` / `zapwrapup`
  (3428-3441), `skiprange` (3592-3602), `learnwand` (122-151),
  `release_hold` (577-609), `zappable` (2527-2536),
  `maybe_explode_trap` (3607-3637), `boxlock_invent` (2700-2716).
- `zapyourself` (2718-3027 — 310 lines), `zap_steed` (3100-3155),
  `lightdamage` (3039-3070), `ubreatheu` (3030-3036), `exclam` /
  `hit` / `miss` (3560-3590).
  **Needs PLAN-EQUIPMENT phase A** (the hero-side props:
  `make_confused` etc. come from phase A; the `Prop` queries from the
  equipment plan).
- `zap_map` (3641-3815), `zap_updown` (3232-3425).
- `resist` (6113-6172), `adtyp_to_prop` (5667-5685).

**H2 — the transforms, the revival, the terrain**

- `cancel_item` (1252-1376), `cancel_monst` (3163-3229),
  `drain_item` (1395-1469).
- `poly_obj` (1715-2003 — 289 lines), `polyuse` (1518-1553),
  `create_polymon` (1559-1647), `do_osshock` (1650-1688),
  `obj_unpolyable` (1691-1697), `stone_to_flesh_obj` (2006-2126),
  `blank_novel` (1380-1390), `obj_shudders` (1489-1511).
- `revive` (883-1154 — 272 lines), `revive_egg` (1156-1166),
  `unturn_dead` (1169-1236), `unturn_you` (1238-1249),
  `zombie_can_dig` (862-875), `montraits` (712-827).
- `get_obj_location` (653-689), `get_mon_location` (691-709),
  `get_container_location` (840-859), `probe_objchain` (611-623),
  `probe_monster` (625-640).
- `melt_ice` (5053-5093), `start_melt_ice_timeout` (5101-5125),
  `melt_ice_away` (5132-5146), `fracture_rock` (5550-5592),
  `break_statue` (5595-5619).
  **The timer half waits for PLAN-STATE phase 0/C** (`timers`,
  `melt-ice`).

**H3 — the wish**

- `makewish` (6327-6436), `wishcmdassist` (6178-6233),
  `wish_history_add` / `wish_history_flush` / `wish_history_menu`
  (6240-6323), `item_what` (5735-5777),
  `do_enlightenment_effect` (2538-2546), `spell_hit_bonus`
  (3522-3558 — `spell-skill`), `ubuzz` / `buzz` (4772-4782).
- The wish needs a wish-source: wizard mode (`wizard` token) + the
  djinni (phase B) + the wand of wishing.

**Pins / gates for H**: each arm's producer is pinned through
`rules.run_effects` (the `bhit`/`dobuzz` suites' pattern); the
`zapyourself` status writes at their die boundaries; the revival
arm's corpse conditions; the ice melt's `start_melt_ice_timeout`
one-shot timer (PLAN-STATE's queue).

### Phase I — o_init.c: the discoveries list (S)

- `dodiscovered` (763-873) + `doclassdisco` (890-1127) + the sort
  helpers (`discovered_cmp` 552-564, `sortloot_descr` 566-591,
  `choose_disco_sort` 610-657, `get_sortdisco` 1209-1220) + the
  formatters (`disco_typename` 660-689, `disco_append_typename`
  693-721, `disco_fmt_uniq` 724-737, `disco_output_sorted` 740-760,
  `oclass_to_name` 876-885).
- A pure formatter (the `invent.display_inventory` pattern): the
  `\` listing with the class filter and the sort order.  It is a
  render, not a turn (`DiscoveriesCommand` / a listing, like
  `ListCommand`).
- Pins: the sort orders, the per-class filter, the "you have not
  discovered anything" arm, the count tallies.
- Ledger: `disco-list` closes on landing.

### Phase J — the closure sweep (M)

`python tools/list_skips.py --need display` (34 group-9 rows),
`--need scroll-discovery` (16), `--need shop-billing` (12),
`--need blind-variant` (6), `--need level-system` (6), `--need vtense`
(5), `--need amnesia` (5), `--need polymorph` (5), `--need
mon-worn-gear` (4), `--need edog` (4), `--need lamp-state` (4),
`--need getobj-prompt` (4), `--need sokoban` (3), `--need water` (3),
`--need slime` (3), `--need punishment-ball` (3), `--need
option-system` (3), `--need conf-erode-flip` (3), `--need weffects`
(3), `--need sleep-duration` (3), `--need melt-ice` (3) — the work
list.

- Every row either closes (the branch is now live) or is re-tokenised
  to what it actually waits for; a token whose last row closes enters
  `LANDED_SYSTEMS` and leaves `KNOWN_NEED_TOKENS` in the same commit.
- The `hcolor` primitive: C's colour-name table behind the
  `display`-token colour rows (`p_glow1-3`, the Book of the Dead's
  glow, the saddle glow); the renderer-side rows (`newsym`,
  `update_inventory`, `disp.botl`) become named divergences.
- The docstring sync: `core/potions.py`, `core/spells.py`,
  `core/scrolls.py`, `core/engrave.py` headers rewritten to the
  post-plan truth; `ARCHITECTURE.md`'s `step()` diagram gains
  `core/write.py` / the new commands; `done/README.md`'s open-plan
  table row.

## 6. Order and dependencies

```
Phase 0 (the ledger) ──┬──► P (the TEXT question) ──► F (engrave)
                       │                          └──► G (write)
                       ├──► A (quaff) ──► B (dip/mix)
                       │        │
                       │        └──► H1 (beam ends) ──► H2 (transforms)
                       │                     │        └──► H3 (the wish)
                       │                     └── (needs PLAN-EQUIPMENT A)
                       ├──► C (spellbook) ──► D (cast path)
                       │                 └──► E (read.c)
                       └──► I (the discoveries list)
                                              J (closure sweep) last
```

Hard prerequisites (the only real ordering constraints):

- **A before B**: `mixtype` / `potion_dip` read the `peffect_*` arms
  A lands (a mixed potion *quaffs*).
- **C before D**: `percent_success` reads the spell memory C fills.
- **C before E**: `forget` (the amnesia scroll) clears the spell
  memory C creates.
- **P before F and G**: both commands type a line (`doengrave`'s
  text, `dowrite`'s "What type of scroll…?").
- **H after PLAN-EQUIPMENT phase A** (the props) and, for
  `melt_ice`'s timer, PLAN-STATE phase 0.
- **J last** (it is the reconciliation).

## 7. Per-wave gates (unchanged)

mypy → flake8 → black → whole-suite pytest → the mutation check for
every new gate (neuter / run the keyword / restore / re-read /
re-run) → ledger recount IF a row moved (and the pinned counts in
`tests/test_skip_markers.py` updated with the wave's arithmetic) →
`nethack_index/INDEX.md` regenerated when the tree changed (the same
code is `pytest nethack_index/tools/tests`; `--check` says whether the
file on disk is stale) → `HANDOFF.md` §2/§4 + `CHANGES.md` + this
plan's status header → commit.

## 8. C-fidelity reminders that bind this plan

- **Read every span from the symbol index first.**  `potion.c` is
  2.9k lines, `potion_dip` alone 352; `zap.c` 6.5k, `bhitm` 415,
  `zapyourself` 310, `poly_obj` 289, `revive` 272.
- **C's `peffects` switches on `otyp`, and has no default line** —
  an un-dispatched potion is a no-op plus the useup (the existing
  `test_potions.py` un-dispatched-row pin).
- **`make_*` durations are dice, not constants**: `make_confused`
  reads `itimeout` arithmetic (`rnd(5)`-class), `make_blinded` the
  blessed/cursed ladder, `make_sick` the `!rn2` resist.  Pin each at
  its die boundary.
- **`dodrink` is not `dopotion`** (C 525 / 617): the command's
  `Strangled` refusal and the shared dispatcher's `potion_nothing` /
  `makeknown` / `useup` are different calls with different callers.
- **The spellbook is not consumed by reading** (read.c 609-611:
  `doread` hands it to `study_book` before `seffects`).
- **`percent_success` (spell.c 2172-2292) replaces the demo
  collapse** — the re-grounding is the wave's own, C's span at each
  moved pin.
- **The beam arms are effect-yielding producers** (PLAN-ZAP-PURE):
  yield intents, drive with `rules.run_effects`, never write the
  world directly except the item-movement channel.
- **`dowrite` is the MAGIC_MARKER apply arm** (apply.c 4362-4364),
  not a command; `doengrave` is the `E` command (cmd.c 1720-1721).
- **One C function, one home**: the C name becomes the entry point
  where the port's name was a placeholder (`quaff` → `dopotion`,
  `read_scroll` → `doread`); the old name stays only as a documented
  alias where a suite calls it.

## 9. Out of scope

- **The group-10 work** (do_wear / worn / do_name / artifact) —
  PLAN-EQUIPMENT.md.  The two plans share only phase P.
- **The timer stack** (timeout.c / light.c / bones.c) — PLAN-STATE.
  This plan's `melt-ice` / `timers` rows close there.
- **`fountain.c`'s dip half** (group 11): `dodip`'s terrain arm is a
  named skip (`fountain`).
- **The level generators / the quest text** (groups 13-14).
- **The C binary save format** (`sfbase.c` / `sfstruct.c`) — the
  pickle is the serializer; the engraving `save_*`/`rest_*` pair is a
  named divergence.
- **`#adjust`**, the loot menus, the `#monster` ability surface —
  their own plans/queues.
