# PLAN-LIGHT.md — the light sources (`src/light.c`)

**Status: PHASES 0, A, B1, B2, C, D, E1, E2, E3, E4a AND E4b LANDED; the
phase-E rows are all closed (E4b landed `trap.c`'s `fire_damage` +
`apply.c`'s `catch_lit` and wired `potions.py`'s burning-oil arm,
retiring the `burning` token).  What remains of PLAN-LIGHT is phase
H (the 6 wizard / sanity rows: `light_stats`, `relink_light_sources`,
`maybe_write_ls`, `light_sources_sanity_check`, `write_ls`,
`wiz_light_sources`) and phase F (the 2 artifact rows
`arti_light_radius` / `arti_light_description`, which wait on the
artifact table).**  Phase B is
split: B1 landed `do_light_sources` (light.c 168-250) -- the TEMP_LIT
sweep, additive and changing nothing about IN_SIGHT; B2 landed the
IN_SIGHT switch-over (vision.c 703, 755-784) plus the re-grounding of
every pin that relied on "everything visible" (the `conftest.make_map`
lit ROOM default and the fixtures that needed light -- or darkness --
on purpose).  The ledger is unchanged by B2: **2032 rows / 467
tokens**.  Suite 6140 passed / 64 skipped after B2.  Phase C landed the object side (light.c 705-715, 728-838, 842-877): **2032 - 8 = 2024 rows / 467 tokens**, suite 6156 passed / 64 skipped.  Phase D landed the transient light
(light.c 256-417) plus the `minion.py` angel call site:
**2024 - 5 - 2 = 2017 rows / 467 tokens**.  Phase E1 landed the
burning lifecycle (timeout.c 1344-1844) plus the `des.py` / `objnam.py`
wiring: **2017 - 2 = 2015 rows / 467 tokens**.  Phase E2 landed the
snuff (`core/apply.py`'s `snuff_candle` / `snuff_lit`, apply.c
1474-1517, plus all ten call sites -- kick, throw x2, mthrowu,
mhitm, uhitm, mhitu, scrolls' `_stripspe`): **2015 - 10 = 2005
rows / 467 - 3 = 464 tokens** (three tokens retired:
`snuff-candle`, `candles` and `lit-object`), suite **6218 passed /
64 skipped** (6196 + 22 pins).  Phase E3 landed the three `light`
rows in `core/apply.py` (use_candle's candelabrum attach arm,
use_lamp's cursed-flicker / oil-spill arms, light_cocktail's
split1off / unpaid arms): **2005 - 3 + 5 = 2007 rows / 464
tokens**, suite **6232 passed / 64 skipped** (6218 + 14 pins).  Phase E4a landed the five `lamp-state` rows: `core/timeout.py`'s
`burn_away_slime` (timeout.c 447-453, over `rules.make_slimed`) wired
into `peffect_oil`'s lamplit arm, `core/mkobj.py`'s `fixup_oil`
(mkobj.c 2039-2063; `transforms._fixup_oil` now delegates to it) wired
into `_dip_mix` case 4, and `litroom`'s carried-lamp dousing walk over
`snuff_lit`: **2007 - 5 + 2 = 2004 rows / 464 - 1 = 463 tokens**
(the `lamp-state` token retires; the 2 opened rows are `artifacts`
rows for litroom's 2517-2522 artifact-light arm), suite **6238 passed /
64 skipped** (6234 + 4 pins).  And review-fix round 3 fixed
the five issues from the A-E1
code review without moving the ledger.  Written against the tree at commit
`391c929` (ledger **2016 rows / 468 tokens**, suite 6077 passed / 64
skipped).  Phase A landed as PLAN-LIGHT phase A (the light-source list,
`core/light.py` + `World.light_sources`; ledger **2033 rows / 467
tokens**).  Spans verified against `nethack_index/symbols/light.json`
(29 fn / 985 lines).  This is the standalone detail for `PLAN-STATE.md`
§3 phase B; the timer side (`begin_burn` / `end_burn` / `burn_object`)
is that plan's phase C and is referenced here, not repeated.

## 1. Why — the ledger truth

`light.c` has **no home**: the symbol index maps the file to
`core/vision.py` with state `none`.  The port's visibility is a
placeholder and says so (`vision.py` 30-32, 76-77, 992-995):

    TEMP_LIT = 0x4  # location is temporarily lit (STUB: unused until light.c)
    # STUB: no light sources yet (light.c) -- everything the hero could
    # see is treated as lit, so IN_SIGHT gets every COULD_SEE cell.

So **IN_SIGHT == COULD_SEE** for a sighted hero: a dark corridor is as
visible as a lit room, and nothing anywhere in the port lights anything.

| token | rows | where |
|---|---|---|
| `light` | 4 | `apply.py` 3 (the candelabrum attach, `use_lamp`'s flicker, `light_cocktail`'s split), `objnam.py` 1 (a lit wish) |
| `lamp-state` | 10 | `scrolls.py` 4 (`stripspe` x2, `litroom` x2), `potions.py` 3 (`peffect_oil`, `burn_away_slime`, the oil fixup), `minion.py` 2 (the angel's transient light), `des.py` 1 (`begin_burn`'s `lit=` flag) |
| `burning` | 2 | `mhitu.py` 1 (`gulpmu`'s `snuff_lit`), `potions.py` 1 (`fire_damage`'s burning oil) |
| `lit-object` | 2 | `mhitm.py` 1, `uhitm.py` 1 |

18 rows, four tokens.

## 2. What already exists

| piece | where | note |
|---|---|---|
| the lit flag | `Tile.lit` (`types.py` 943) | written by `mklev` (347, 1447), `mkroom` (838), `mkmap` (283, 303, 505), `des` (1871, 2108), `scrolls.litroom` (1835) — **the room-lighting half is landed** |
| the remembered-light flag | `Tile.waslit`, `display.newsym` (394-395) | C's `lev->waslit = (lev->lit != 0)` |
| the bit | `vision.TEMP_LIT` (`vision.py` 77) | defined, unused |
| the item flag | `Item.lamplit` (`types.py` 1434), `Item.age` (1438), `Item.timed` (1479) | the state exists; nothing maintains a list |
| the timer queue | `core/timeout.py` (`start_timer` / `run_timers` / `Timer`) | `begin_burn`'s caller side (PLAN-STATE phase 0 landed) |
| the lamp's on/off head | `apply.use_lamp` (the `lamplit` toggle), `apply.use_candle`, `apply.light_cocktail` | the on/off heads are live; the state tails are the `light` rows |

**Missing:** `World.light_sources` (C's `light_base`, `decl.h` 542), the
29 functions, and the vision switch-over.

## 3. The phases

| Phase | Module | C (fn) | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth | — | S | — |
| A | `core/light.py` — the list | light.c 61-165, 718-722 | M | — |
| B1 | `core/light.py` — `do_light_sources` (the TEMP_LIT sweep) | light.c 168-250 | M | A |
| B2 | `vision.vision_recalc` — the IN_SIGHT switch-over | vision.c 703, 755-784 | L | B1 |
| C | `core/light.py` — the object side | light.c 705-715, 728-838, 842-877 | M | A |
| D | `core/light.py` — the transient light | light.c 256-417 | M | A |
| E | the burning lifecycle wiring | light.c + timeout.c 1711-1822 | M | C, PLAN-STATE C |
| F | the artifact light | light.c 880-931 | S | PLAN-ARTIFACTS |
| G | the save half | light.c 420-493 | S | PLAN-SAVE-RESTORE |
| H | the wizard / sanity half | light.c 500-702, 934-975 | S | — |
| I | the closure sweep | — | M | all |

### Phase 0 — the ledger truth (S, comments only)

`core/light.py` is new: its docstring carries `light.c`'s 29 functions
as `SKIP:` rows (the `core/artifact.py` precedent).  `vision.py`'s two
STUB comments become pointers to the module.  No new tokens: `light`,
`lamp-state`, `burning` and `lit-object` are the standing vocabulary.

**Phase 0 LANDED:** `core/light.py` exists, docstring only -- no
imports, no executable code.  The docstring states that `light.c`
has no home yet (the symbol index points at `core/vision.py` with
state `none`) and carries 27 `SKIP:` rows, one per unported
`light.c` function, all on the standing `light` token with spans
verified against `nethack_index/symbols/light.json` and phase tags
(A: the list; B: `do_light_sources` + the vision switch-over; C:
the object side; D: the transient light; E: the burning lifecycle
wiring; F: the artifact light, waiting on PLAN-ARTIFACTS; H: the
wizard / sanity half).  The save pair (`save_light_sources`
420-471 / `restore_light_sources` 478-493) gets no row: the pickle
IS the serialiser (`core/save.py`, PLAN-SAVE-RESTORE landed), so
the pair closes by deletion and the retired `save-format` token is
not re-used.  `core/vision.py`'s three STUB comments about `light.c`
now point at `core/light.py` (PLAN-LIGHT), worded true -- the light
list is NOT built yet.  The ledger moved 2011 -> 2038 rows (27
opened), tokens remain 467.  Phase A (the list) is next.

### Phase A — the list (M)

- **`World.light_sources: List[LightSource]`** — C's `light_base`
  (`decl.h` 542, `hack.h` 614-621): one entry per light:
  `x`, `y`, `range`, `type` (C's `enum ls_sources`, `vision.h` 15-20:
  `LS_NONE` / `LS_OBJECT` / `LS_MONSTER` -- *what the light is attached
  to*, an object or a monster; the kind of lamp -- candle / lantern /
  oil lamp / magic lamp -- is the object's own class, and the transient
  flash is `LS_OBJECT` with a null id; there is no `LightType` enum in
  C, and every `new_light_source` / `del_light_source` call site uses
  `LS_OBJECT` or `LS_MONSTER`), the source's id (`Item.id` or a monster
  id), the `lev`.
- `new_light_source` 61-65 / `new_light_core` 68-94 /
  `del_light_source` 98-138 / `delete_ls` 141-165 /
  `any_light_source` 718-722.
- The level-change rule: a source is per-level (C's `light_base` is
  `svl.level` state) — the port keys it by `lev` or swaps the list with
  the level (the `World.levels` parking rule, PLAN-STAIRS decision 3).
- Pins: add / remove by type+id; the duplicate rule; `any_light_source`;
  the list survives a level change and back.

**Phase A LANDED:** `core/light.py` gains the five list functions --
`new_light_source` / `new_light_core` (61-65 / 68-94),
`del_light_source` / `delete_ls` (98-138 / 141-165) and
`any_light_source` (718-722) -- over `World.light_sources` (C's
`light_base`, `decl.h` 542, a `default_factory` list beside `traps` /
`items`, so the pickle save carries it with no save code).  Entries
prepend (C's head insert), carry `type` as the `LsSource` IntEnum
(C's `enum ls_sources`, `vision.h` 15-20 -- see the bullet above for
why the `LightType` premise was wrong), and stamp `lev = world.lev`
(the `Item.lev` convention, so the list survives a level change and
back).  C's `impossible()` arms are a `None` return on the illegal
range and a documented no-op on a not-found delete.  18 `Pin:` pins in
`tests/test_light.py` (the range guard's truth table, prepend order,
first-match delete, per-level `lev`, the `LS_*` values).  Ledger
**2038 - 5 = 2033 rows; tokens remain 467**.  Next: phase B --
`do_light_sources` + the vision switch-over.

### Phase B — split into B1 and B2

Phase B was originally one wave: `do_light_sources` plus the vision
switch-over.  It is split because the two halves have different risk:
the sweep is additive (it writes TEMP_LIT bits nobody reads yet), and
the switch-over changes IN_SIGHT everywhere.

### Phase B1 — `do_light_sources` (M)

`do_light_sources` 168-250: the sweep over `light_sources`, the
per-type radius, the `TEMP_LIT` write into the vision array.  It
touches nothing about IN_SIGHT; `vision_recalc` does not call it yet.

**Phase B1 LANDED:** `core/light.py` gains `do_light_sources(world,
cs_rows)` -- the sweep over `World.light_sources`, iterating a copy of
the list.  Each entry is re-resolved: `LS_OBJECT` via
`core/revive.py`'s `get_obj_location` (a range-0 camera flash keeps
the caller-set square), `LS_MONSTER` via `get_mon_location`, ids
resolved through `world.items` / `world.actors`.  The at-hero duplicate
rule (`at_hero_range`) drops a source whose range does not exceed the
largest already seen at the hero square, and the marking loop walks
`circle_ptr(ls.range)` clamped to `world.map.width` / `world.map.height`
(row/col 0 are real in the port, not C's off-level), marking TEMP_LIT
only where COULD_SEE already holds at the hero square and where
`clear_path` reaches elsewhere.  One port rule: entries whose
`lev != world.lev` are skipped -- C's `light_base` is per-level by
construction, the port's list is flat.  `vision_recalc`'s STUB
comments were reworded to stay true (the list and the sweep exist;
the call and the IN_SIGHT switch-over are phase B2), and the
`light.c 168-250` ledger row closed: **2033 - 1 = 2032 rows, tokens
remain 467**.  14 new pins in `tests/test_light.py` (the circle
boundary at `range` and `range+1`, the COULD_SEE-following at-hero
arm, the wall blocking `clear_path`, a missing id, the range-0 flash,
the at-hero duplicate ladder, the level filter, and the never-IN_SIGHT
pin).  Mutation check: flipping `at_hero_range >= ls.range` to `>` kept
an equal-range duplicate and killed
`test_at_hero_duplicate_equal_range_is_dropped`; restored, verified by
read-back, green again.

### Phase B2 — the IN_SIGHT switch-over (L)

**The behavioural wave.**  C's `vision_recalc` ends its could-see pass
and then calls `do_light_sources(next_array)` (`vision.c` 703) to OR in
the `TEMP_LIT` bits; the IN_SIGHT decision is then
`COULD_SEE && (levl->lit || (next_row[col] & TEMP_LIT))`
(`vision.c` 755-756).

- `vision.vision_recalc`'s STUB loop is **replaced**: IN_SIGHT only
  where `Tile.lit` or `TEMP_LIT`, exactly C's condition, including the
  door/wall neighbour rule (vision.c 760-784).
- **Risk, and the mitigation**: this removes IN_SIGHT from every dark
  square, so existing pits whose fixtures rely on "everything visible"
  will fail.  They are re-grounded, not papered over (the house rule):
  the fixtures that need sight set `Tile.lit` (or add a light source);
  the demo cave's map is lit by `mklev`/`des` already, so its pinned
  behaviour should hold — measure first with a scratch probe
  (`tests/test_zz_scratch_light.py`, deleted after).
- Pins: a dark corridor is not IN_SIGHT; a lit room is; a lit lamp on
  the floor lights a radius (the ring boundary at `range` and
  `range+1`); `waslit` memory in a dark corridor still draws as lit.

**Phase B2 LANDED:** `vision.vision_recalc` now calls
`do_light_sources(world, hv.could_see)` after the could-see pass
(vision.c 703) and sets IN_SIGHT only where `COULD_SEE` and
(`Tile.lit` or `TEMP_LIT`), plus the door / secret door / wall
neighbour rule (vision.c 760-784), which is a NARROWING inside that
gate (corrected in review-fix round 3): a door, secret door or wall
the hero cannot see through (`viz_clear` False) must be lit or
`TEMP_LIT` itself, and is then seen only when the adjacent square
toward the hero is lit or `TEMP_LIT` too (C's `else goto
not_in_sight`).  The blind
branch still gets no IN_SIGHT at all; xray / night vision
(vision.c 744-754) stays unported; `waslit` memory stays
`display.newsym()`'s job.  The re-grounding: `conftest.make_map`
lights its ROOM tiles (C's room light, mklev 249-253), the door /
corridor / stair fixtures that needed sight got `lit=True` back
(`tests/test_console.py`, `tests/test_monmove.py`,
`tests/test_display.py`), the `_should_see` pin's lit term started
from explicitly dark squares, `test_litroom_swallowed_no_clear_area_noop`
clears the whole map, and the mklev `'#'` pin stands the hero on a
lit room square and lights only the corridors in his line of sight.
One earlier pin, `test_docrt_records_exactly_what_the_hero_can_see`,
was deleted in this wave: its wall fixture could not be made to
match C's neighbour rule without lighting the wall itself, and
the surviving wall / corridor / stair pins cover the same `newsym`
contract.  5 new pins in `tests/test_light.py` (dark corridor not
`can_see`; lit room seen, dark room not; a floor lamp lights its
radius, boundary at `range` vs `range+1`;
`test_door_needs_both_its_own_light_and_a_lit_neighbour_toward_the_hero`
(renamed and re-grounded in round 3 -- it asserts all three states);
`waslit` memory still renders `'#'` in a dark corridor).  Mutation check: flipping
the `lit || TEMP_LIT` test to `lit and TEMP_LIT` killed
`test_lit_room_is_can_see_and_dark_room_is_not` and
`test_floor_lamp_lights_its_radius_at_range_not_range_plus_one`;
restored, verified by read-back, green again.  Ledger unchanged:
**2032 rows / 467 tokens** (no row's reason became true today).
Next: phase C -- the object side.

### Phase C — the object side (M)

- `obj_sheds_light` 762-767, `obj_is_burning` 770-775,
  `snuff_light_source` 728-759, `candle_light_range` 842-877,
  `obj_move_light_source` 705-715, `obj_split_light_source` 778-803,
  `obj_merge_light_sources` 807-822, `obj_adjust_light_radius` 825-838.

**Phase C LANDED:** `core/light.py` gains the eight object-side
functions under their C names -- `obj_move_light_source`
(705-715), `snuff_light_source` (728-759), `obj_sheds_light`
(762-767), `obj_is_burning` (770-775), `obj_split_light_source`
(778-803), `obj_merge_light_sources` (807-822),
`obj_adjust_light_radius` (825-838) and `candle_light_range`
(842-877) -- plus the `is_candle` / `ignitable` helpers (obj.h
382-383 / 397-402) and an `artifact_light` stand-in (the
artifact table is PLAN-ARTIFACTS; only the worn gold-dragon
scale rows survive, the Sunsword arm comes with phase F).
`snuff_light_source` / `obj_merge_light_sources` run C's
`end_burn` (timeout.c 1803-1822) through a local `_end_burn`
(timer-attached: stop the BURN_OBJECT timer and remove the
source; unattached: remove the source and clear `lamplit`;
magic lamps always unattached, C 1811).  Two call sites are
wired, exactly C's: `mkobj.splitobj` (mkobj.c 500-501, the
`obj_sheds_light` gate) and `invent.merged` (invent.c 850-852,
the `lamplit` gate).  `obj_move_light_source` is ported but
wired nowhere -- C has no caller for it in `src/` and the
pickup / drop paths have no safe `src`/`dest` site -- so its
only callers are the pins; phase E owns the burning-lifecycle
wiring.  16 new pins in `tests/test_light.py` (the
`obj_is_burning` / `obj_sheds_light` truth tables, the
`candle_light_range` ladder incl. the 7-candle cap, a lit lamp
followed by its source, a split keeping one source, a merge
collapsing two, `snuff_light_source` incl. the magic-lamp /
artifact arms, the merge stopping the loser's BURN_OBJECT
timer); the mutation check (`spe < 7` -> `spe < 6`) killed
`test_candle_light_range_candelabrum_ladder`, restored with
read-back.  Ledger **2032 - 8 = 2024 rows, tokens remain 467**.
Next: phase D -- the transient light.
- These are the ones the object code calls: `obj_split_light_source` on
  `splitobj`, `obj_merge_light_sources` on `merged`,
  `obj_move_light_source` on a pickup/drop.
- Pins: a lit lamp followed by its light source; a split stack keeps
  one source; a merge collapses two; `candle_light_range`'s ladder
  (the 7-candle cap).

### Phase D — the transient light (M)

- `show_transient_light` 256-324, `transient_light_cleanup` 329-357,
  `discard_flashes` 360-370, `find_mid` 375-395, `whereis_mon`
  397-417.
- The port's transient light is a one-turn `TEMP_LIT` (C's `flash` list).
- Pins: an angel's arrival lights its square (the `minion.py` 2 rows);
  the light is gone the next turn; two flashes do not accumulate.


**Phase D LANDED:** `core/light.py` gains the five transient-light
functions under their C names -- `show_transient_light` (256-324),
`transient_light_cleanup` (329-357), `discard_flashes` (360-370),
`find_mid` (375-395) and `whereis_mon` (397-417) -- over the new
`Monster.mtemplit` flag (types.py, monst.h 169).  A camera flash
(obj None) is a range-0 `LS_OBJECT` source with a null id; the
object half places the in-flight object (the port's `OBJ_FREE`)
at the passed square for one `vision_recalc`, flags in-range
monsters `mtemplit` where `can_see` holds, and takes the object
back off by clearing `pos`; cleanup discards the flashes and
clears the flags.  `find_mid` / `whereis_mon` read the flat
`world.actors` map by `FM_*` flag (`lev != world.lev` for
FM_MIGRATE, `mtame > 0` for FM_MYDOGS; `nid` is the `Monster.id`,
None for C's 0).  The `minion.py` call site is wired:
`msummon` flashes an 'A'-class summon (minion.c 160-168, the
`!Blind` gate) and ends it with `transient_light_cleanup` on
`xlight` (181-186), closing the two `lamp-state` rows there.
13 new pins in `tests/test_light.py` (incl. the angel
arrival); the mutation check
(`dx * dx + dy * dy <= radius_squared` -> `<`) killed
`test_camera_flash_lights_only_its_square_and_flags_a_seen_monster`
(range 0: `0 < 0` excludes the flash square), restored with
read-back.  Ledger **2024 - 5 - 2 = 2017 rows,
tokens remain 467**.  Next: phase E -- the burning lifecycle
wiring.
### Review-fix round 3 (the PLAN-LIGHT A-E1 review)

The review's five items, all fixed: the door / wall neighbour rule
nested back inside C's lit gate (`core/vision.py`, plus four
re-grounded fixtures and the renamed door pin); `burn_object`'s candle
/ candelabrum message arms given C's literal "candle" wording, the
post-consumption line (timeout.c 1626-1630) and the carried `Yname2`
forms; the `objnam` lit-wish pin revived (`readobjnam("lit oil
lamp")`, mutation-checked); five stale / inverted docstrings in
`core/light.py`; and `place_object`'s `rng` threaded at both new call
sites.  Ledger unchanged: **2015 rows / 467 tokens**; suite **6196
passed / 64 skipped**.

### Phase E — the burning lifecycle wiring (M)

The `begin_burn` / `end_burn` / `burn_object` callbacks themselves
landed in **phase E1**: `core/timeout.py` gains `begin_burn` /
`end_burn` / `cleanup_burn` / `burn_object` / `see_lamp_flicker` /
`lantern_message` (timeout.c 1344-1844) and the `BURN_OBJECT`
dispatch in `run_timers`, and the `des.py` `lit=` floor path and the
`objnam.py` lit wish call `begin_burn`.  **2017 - 2 = 2015 rows /
467 tokens**; 22 new pins in `tests/test_light.py`, suite 6191
passed / 64 skipped.  The snuff half of the call sites landed in
**phase E2**: `core/apply.py` gains `snuff_candle` / `snuff_lit`
(apply.c 1474-1517) over `timeout.end_burn(item, TRUE)`, with the
visibility-gated messages (`Shk_Your` / `Yname2` + `otense`), and
every ledger call site wired -- the kick's pre-bhit snuff
(dokick.c 734), the throw's monster-hit and landing snuffs
(dothrow.c 1491 / 1874), the monster tether-return landing
(mthrowu.c 942), the flaming-gated snuff loops of `gulpmm`
(mhitm.c 868-871) and `gulpum` (uhitm.c 4984-4987), `gulpmu`'s hero
pack (mhitu.c 1397-1402) and `stripspe`'s oil-lamp / brass-lantern
`age = 0` tail (read.c 662-663).  22 new pins in
`tests/test_light.py`; **2015 - 10 = 2005 rows / 467 - 3 = 464
tokens** (three tokens retired: `snuff-candle`, `candles`,
`lit-object`; `burning` keeps its potions.py 1991 row and
`lamp-state` keeps its other rows); suite **6218 passed / 64
skipped** (6196 + 22 pins).  The rest of phase E splits into:

- **E3 LANDED** -- the three `light` rows in `core/apply.py`
  (use_candle's candelabrum attach arm, use_lamp's cursed-flicker /
  oil-spill arms, light_cocktail's split1off / unpaid arms): the
  attach arm (splitobj cap at 7, `end_burn` / `spe` merge,
  `obj_merge_light_sources`), the cursed lotteries (`rn2(2)` /
  `rn2(3)`, spill glib), the Underwater refusals (a real
  `You.uinwater`), `begin_burn` / `end_burn` on every light / snuff,
  and `light_cocktail`'s split1off head and snuff re-merge.  3 rows
  closed, 5 opened (4 `shop-billing`, 1 `hold-another-object`):
  **2005 - 3 + 5 = 2007 rows / 464 tokens**; 14 new pins, suite
  **6232 passed / 64 skipped**.  Commit `7f005e0`.  Review-fix
  round 4 then fixed the cursed-flicker verb agreement in
  `use_lamp` (both verbs through `vtense`, name via `makeplural`
  -- "The wax candles flicker for a moment, then die.") and
  the candle snuff line to C's `yname` form ("You snuff out
  your wax candle."); the fidelity pass over the three
  functions found nothing else to change and no new deferred
  sub-branch (every shop / drop arm is already a row), so the
  ledger stays **2007 rows / 464 tokens**; 2 new pins, suite
  **6234 passed / 64 skipped**.
- **E4a LANDED** -- the five `lamp-state` rows: `core/potions.py`
  298 / 1191 (peffect_oil's `burn_away_slime` tail -- `core/timeout.py`'s
  `burn_away_slime`, timeout.c 447-453, over `rules.make_slimed`),
  `core/potions.py` 1861 (`_dip_mix` case 4's mkobj random-pick +
  `fixup_oil` arm -- `core/mkobj.py`'s `fixup_oil`, mkobj.c
  2039-2063, with `transforms._fixup_oil` delegating to it) and
  `core/scrolls.py` 423 / 1758 (litroom's carried-lamp dousing walk
  over `snuff_lit`; `still_lit` stays 0 and the ambient-light line
  is unreachable, with the 2517-2522 artifact-light arm a new
  `artifacts` row -- the blessed artifact walk, Punished, rogue /
  Sunsword and gremlin rows stay).  5 rows closed, 2 opened (both
  `artifacts`): **2007 - 5 + 2 = 2004 rows / 464 - 1 = 463 tokens**
  (`lamp-state` retires to `LANDED_SYSTEMS`); 4 new pins, suite
  **6238 passed / 64 skipped**.
- **E4b LANDED** -- `core/potions.py` 2004 (the `burning` row:
  the burning-oil arm's `fire_damage(obj, TRUE, ux, uy)` call,
  potion.c 2649) wired through `core/destroy.py`'s `fire_damage`
  (trap.c 4456-4545: catch_lit first, the luck lottery, scroll /
  spellbook `dindx` 3 / 4, potion `dindx` 1 / 2, else
  `erode_obj(..., ERODE_BURN, EF_DESTROY)`), whose first callee is
  `core/apply.py`'s `catch_lit` (apply.c 1577-1627, over
  `core/light.py`'s new `age_is_relative`) plus
  `timeout.begin_burn`.  1 row closed, 3 opened (the container /
  STATUE arm `containers`, catch_lit's shop arm `shop-billing`
  and its `set_msg_xy` hint `display`): **2004 - 1 + 3 = 2006
  rows / 463 - 1 = 462 tokens** (`burning` retires to
  `LANDED_SYSTEMS`); 20 new pins, suite **6258 passed / 64
  skipped**.  Phase E is now all closed.
- then phase H (the wizard / sanity rows) and phase F (the
  artifact light, which waits on the artifact table).

### Phase F — the artifact light (S)

`arti_light_radius` 880-911, `arti_light_description` 915-931 — the
two light.c artifacts rows wait on PLAN-ARTIFACTS phase A (the table).

### Phase G — the save half (S)

`save_light_sources` 420-471 / `restore_light_sources` 478-493: no
code (the pickle carries the list — PLAN-SAVE-RESTORE.md); the rows
close there.

### Phase H — the wizard / sanity half (S)

`light_stats` 500-511, `relink_light_sources` 516-563 (a no-op in
Python), `maybe_write_ls` 570-603, `light_sources_sanity_check`
605-630, `write_ls` 633-702, `wiz_light_sources` 934-975 — named rows
until the wizard plan (PLAN-SKELETON Wave 7) lands.

### Phase I — the closure sweep (M)

`python tools/list_skips.py --need light` (and `lamp-state`, `burning`,
`lit-object`) is the work list.  A token whose last row closes moves to
`LANDED_SYSTEMS` in the same commit.

## 4. Design decisions that bind

1. **A light source is a separate list entry** (x, y, range, type, id) —
   `Item.lamplit` is the item's flag, not the light.
2. **`begin_burn` creates the source, `end_burn` / `snuff_light_source`
   removes it** — never an ad-hoc list edit from a caller.
3. **The vision order is the gate**: `do_light_sources` runs before the
   IN_SIGHT loop (C `vision.c` 703), and the IN_SIGHT test is C's
   `COULD_SEE && (lit || TEMP_LIT)`.
4. **Room lighting is `Tile.lit`** (already the writer of record); the
   light list is only the *dynamic* half.
5. **`World.light_sources` is level state** like `World.traps` /
   `World.items` — no module globals.
6. **The candle cap is 7** (`candle_light_range`), C's own.

## 5. Testing — the spec for `tests/test_light.py`

- **A. the list** — add / del / `any_light_source`; the per-level
  lifetime.
- **B. the vision** — dark corridor not IN_SIGHT; lit room IN_SIGHT;
  a lit lamp's radius; the door/wall neighbour rule; `waslit` memory.
- **C. the objects** — `obj_sheds_light`'s truth table;
  `obj_split` / `obj_merge` / `obj_move` keep one source;
  `candle_light_range`'s ladder.
- **D. the transient** — the angel's flash, gone next turn.
- **E. the burning** — a lit oil lamp's source exists and the timer
  removes it; `snuff_lit` at the swallow; `stripspe`'s oil reset.
- **F. the artifact** — `arti_light_radius` from the table.
- **G. determinism** — a light-free turn draws nothing new.

## 6. Gates (per wave, unchanged)

mypy -> flake8 -> black -> whole-suite pytest -> `test_skip_markers.py`
alone -> mutation check every new pin -> ledger recount -> CHANGES.md
entry, HANDOFF §2, this file's status header -> commit.

## 7. Out of scope

- `begin_burn` / `end_burn` / `burn_object` themselves (PLAN-STATE §3
  phase C) — this plan wires their callers.
- Night vision / xray / the rogue level / underwater vision — the
  other half of `vision.py`'s own STUB list, a different plan.
- The wizard's light commands (`wiz_light_sources`).
- The magic-lamp's wish (PLAN-ITEMS' `makewish`).
