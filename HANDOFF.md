# HANDOFF

## 1. Task & scope
Port NetHack (C, cloned at `../NetHack`) to pyhack, following the
PLAN-*.md specs and ARCHITECTURE.md's "Suggested next steps" queue.
**Everything in the port must hold true to the original C NetHack:
where C and a pinned test disagree, C wins and the test is re-grounded
(ever documented, never silently).**

Per-session history lives in CHANGES.md (one entry per wave) and
`done/`; this file only carries the current state and the lessons that
still bind.

## 2. Status

**PLAN-ARTIFACTS PHASE 0 LANDED -- the artifact ledger truth
(comments only).** Five prose-only sites gain a real `artifacts`
`SKIP:` row: `core/mkobj.py`'s three `mk_artifact` call sites
(`mkobj.c 889-893` WEAPON lottery, `1098-1102` ARMOR lottery,
`1252-1256` unique-object tail) and `core/objnam.py`'s `xname` /
`doname` artifact arms (`objnam.c 660-661` `find_artifact` discovery,
`1006-1008` the artifact "The" downcase).  The wish path and
`invent.py`'s `1828-1829` row already had rows -- verified before
adding, nothing duplicated.  Ledger **2006 + 5 = 2011 rows / 462
tokens** (`artifacts` 123 -> 128 rows); pin + `facts` updated with
the arithmetic comment.  mypy / flake8 / Black clean; `skip_marker`
8 passed; suite unchanged at 6258 passed / 64 skipped (comments
only).  Next: PLAN-ARTIFACTS phase A -- `tools/convert_artifacts.py`
+ the generated `core/artifact_data.py` + `core/artifact.py`'s
`artilist` / `artiname`, closing the three `artifact.py` loader rows
(86-107, 110-116, 150-156) for 2011 - 3 = 2008 rows.

**PLAN-LIGHT PHASE E4b LANDED -- `fire_damage` / `catch_lit`, the
`burning` token retires.** Phase E is now all closed: the last
`burning` row (`potions.py` 2004's burning-oil arm) calls
`core.destroy.fire_damage(world, item, force, x, y, rng) ->
(events, destroyed)` (trap.c 4456-4545), whose first callee is
`core.apply.catch_lit(world, item, rng)` (apply.c 1577-1627) over
`core.light.age_is_relative` (obj.h 388-392) and
`timeout.begin_burn`.  `catch_lit` refuses in C's order (magic
lamp / candelabrum `spe == 0`, relative-age `age == 0`, brass
lantern, cursed candelabrum, then the cursed oil / magic lamp
`!rn2(2)` lottery -- one draw) and speaks C's line ("Your oil
lamp catches light!" / blind "feels warm."); `fire_damage`
runs catch_lit first, then the container / STATUE arm (a
`containers` ledger row -- C returns FALSE for STATUE / ICE_BOX,
so it is unreachable with no containers), the `!force` luck
lottery (one `rn2(20)`, unforced only), scroll / spellbook
`dindx` 3 / 4 (SCR_FIRE / SPE_FIREBALL immune, Book of the Dead
smokes), potion `dindx` 1 / 2, else `erode_obj(..., ERODE_BURN,
EF_DESTROY)`.  The sight gate is `!Blind && couldsee`.  The
potions.py call site appends the events; `wisx` stays FALSE and
the exercise + useup tail runs as before.  Ledger **2004 - 1 + 3
= 2006 rows / 463 - 1 = 462 tokens** (`burning` left
`KNOWN_NEED_TOKENS`, entered `LANDED_SYSTEMS` with the four home
modules; the 3 opened rows are the `containers` arm, catch_lit's
`shop-billing` arm and its `set_msg_xy` `display` hint).  20 new
pins (`test_light` catch_lit / dip, `test_destroy` fire_damage);
mutation-checked (the cursed-lamp `!` flip killed the lottery
pin; the scroll `dindx` 3 -> 4 flip was invisible because rows 3
and 4 share the singular verb -- restored both with read-back).
mypy / flake8 / Black clean; suite **6258 passed / 64 skipped**
(6238 + 20); `skip_marker` 8 passed.  Follow-up: `ignite_items`
is still a documented no-op whose docstring reason ("no
`Item.lamplit`") is now stale -- rewiring it over `catch_lit`
waits.  Next: phase H (the wizard / sanity rows) and phase F
(the artifact light, waiting on the artifact table).

**PLAN-LIGHT PHASE E4a LANDED -- the five `lamp-state` rows, and the
token retires.** Phase E4 split into two waves: E4a (this wave) is
the five `lamp-state` rows; E4b is the one `burning` row
(`potions.py` 1991's `fire_damage(obj, TRUE, ux, uy)` arm, which
needs `trap.c`'s `fire_damage` ported).  Landed: `core/timeout.py`'s
`burn_away_slime` (timeout.c 447-453, over `rules.make_slimed` --
prints only on the 0<->nonzero flip) wired into `peffect_oil`'s
lamplit arm immediately after the fire damage; `core/mkobj.py`'s
`fixup_oil(world, potion, source)` (mkobj.c 2039-2063, `world.turn`
for `svm.moves`) with `transforms._fixup_oil` now a thin delegation,
wired into `_dip_mix` case 4 (`mkobj(POTION_CLASS, FALSE)` +
`fixup_oil` + `delobj` for C's `obfree`; `_dip_mix` already had an
`rng` in scope, so no signature change); and `litroom`'s
carried-lamp dousing walk over `snuff_lit` (read.c 2504-2542, the
`still_lit` message arm present but unreachable -- the
`artifact_light` / `impact_arti_light` arm is a new `artifacts`
ledger row at 2517-2522, in both the module docstring and the
function docstring).  Ledger **2007 - 5 + 2 = 2004 rows / 464 - 1 =
463 tokens** (`lamp-state` left `KNOWN_NEED_TOKENS`, entered
`LANDED_SYSTEMS` with the four home modules).  4 new pins
(`test_peffects` slimed / unslimed, `test_dip` case-4 oil pick +
`fixup_oil` arms, `test_swallow256_pins` dousing walk);
mutation-checked (`fixup_oil`'s `MAX_OIL_IN_FLASK` -> 0 killed the
`fixup_oil` pin; the dropped `if Slimed` gate was behaviorally
invisible through `make_slimed`'s own flip gate, so it was
restored and the `fixup_oil` mutation is the one that counts).
mypy / flake8 / Black clean; suite **6238 passed / 64 skipped**
(6234 + 4); `skip_marker` 8 passed.  Note: `zap.py` / `mcastu.py`
still carry `slime`-token rows saying burn_away_slime has "no
slimed state" -- that wording is now stale; left untouched this
wave.  Next: E4b (potions.py 1991), then phase H and F.

**REVIEW-FIX ROUND 4 LANDED -- the E3 cursed-flicker verb agreement
and a fidelity pass over `use_candle` / `use_lamp` / `light_cocktail`
(apply.c 1389-1471, 1629-1703, 1705-1768).** `use_lamp`'s cursed
flicker hard-coded "flickers" while only "die" went through `vtense`;
C's `Tobjnam(obj, "flicker")` + `otense(obj, "die")` agrees both
verbs with the stack's plurality, so the fix pluralizes the name
(`makeplural`) and runs both verbs through
`vtense(None if quan == 1 else "they", ...)` -- "The wax candles
flicker for a moment, then die." (new pin
`test_use_lamp_cursed_flicker_plural_candle_stack`, `SeqRng(0)`:
candles take no `rn2(3)`).  The fidelity pass also fixed the candle
snuff line to C's `You("snuff out %s.", yname(obj))` ("You snuff out
your wax candle.", via `_snuff_owner_prefix`); draw order, the
attach / split / merge / `useupall` / `weight` order and the
`begin_burn` placement all check out (the one remaining burn-vs-
message ordering difference is unobservable -- the burn helpers
emit no messages).  No new deferred sub-branch: every shop / drop
arm is already a ledger row, so **ledger 2007 rows / 464 tokens,
unchanged**.  2 new pins; mutation-checked (the flicker verb
flipped to always-singular killed the plural pin, restored with
read-back).  mypy / flake8 / Black clean; suite **6234 passed /
64 skipped** (6232 + 2); `skip_marker` 8 passed.

**PLAN-LIGHT PHASE E3 LANDED -- the three `light` rows in
`core/apply.py`.** `use_candle`'s candelabrum attach arm
(apply.c 1389-1471: the `confirm` prompt, the splitobj cap at 7,
the `end_burn` on a lit candle, the age merge / `spe` increment,
the ignite / goes-out half, the seven-candles line,
`obj_merge_light_sources`, `useupall`, the `weight` refresh),
`use_lamp`'s cursed lotteries (apply.c 1630-1703: `rn2(2)` then
`rn2(3)`, the spill through `make_glib` / `fingers_or_gloves`,
the flicker and blind half), the Underwater refusals (a real
`You.uinwater` field, you.h 431) and `begin_burn` / `end_burn`
on every light / snuff, and `light_cocktail`'s split1off head
and snuff re-merge (apply.c 1705-1768).  The deferred sub-arms
are real ledger rows: 4 `shop-billing` (the unpaid verbalize /
`check_unpaid` / costly-spot arms) and 1 `hold-another-object`
(the split1off drop tail).  Ledger **2005 - 3 + 5 = 2007 rows,
464 tokens** (`light` keeps its 8 `core/light.py` rows).
14 new pins in `tests/test_light.py`; mutation-checked (the
cap `> 7` -> `> 8` killed by the pin's spe 6 + quan 2 boundary
case, restored with read-back).  mypy / flake8 / Black clean;
suite **6232 passed / 64 skipped** (6218 + 14); `skip_marker`
8 passed. Next: E4 (potions.py 298 / 1191 / 1861 / 1991 and
scrolls.py 423 / 1758 -- litroom's dousing walk), then phase H
(wizard / sanity) and phase F (the artifact light, waiting on
the artifact table).

**REVIEW-FIX ROUND 3 LANDED -- the PLAN-LIGHT A-E1 review.**
Five issues from the code review of the six PLAN-LIGHT commits, all
fixed.  (1) `vision_recalc`'s door / wall neighbour rule was applied
OUTSIDE C's lit gate; C (vision.c 755-784) nests it inside, so a door
must be lit or `TEMP_LIT` ITSELF and then have the square toward the
hero lit too.  The loop is now C's shape (second `continue`), the
comment / plan / changelog say "narrowing", and four fixtures that
only passed by the loose rule were re-grounded (a door or secret door
in a lit room's ring IS lit -- mklev.c 249-254): `test_detect`'s
`_walled_world`, `test_console`'s secret-door pin, `test_covetous`'s
postmov-door pin, and the B2 door pin, renamed to
`test_door_needs_both_its_own_light_and_a_lit_neighbour_toward_the_hero`.
(2) `burn_object`'s candle / candelabrum arms: C hard-codes "candle"
at 75 / 15, so the floor candelabrum lead, the missing
post-consumption line (hallucination / blind / "Its flame dies.") and
the carried `Yname2` arms ("Your oil lamp ...", not "The oil lamp")
are now C's; `_candle_lead` / `_yname2` / `_plural_name` are the
helpers.  (3) the `objnam` lit-wish pin was never collected (no
`test_` wrapper) and raised on a missing `ReadObjNameData.original` --
now `test_objnam_lit_wish_calls_begin_burn`, driven through
`readobjnam("lit oil lamp", ...)`, mutation-checked by deleting the
`begin_burn` call.  (4) five stale / inverted docstrings in
`core/light.py` (the `snuff_light_source` timer_attached sentence said
the opposite of the code).  (5) `place_object` now gets its `rng` at
both new call sites (`show_transient_light` takes one and threads it;
`minion.msummon` passes its own).  4 new pins + 1 revived; ledger
**2015 rows / 467 tokens** (unchanged); mypy / flake8 / Black clean;
suite **6196 passed / 64 skipped** (6191 + 4 + 1).  Next: phase E --
the remaining burning-lifecycle call sites.

**PLAN-LIGHT PHASE E1 LANDED -- the burning lifecycle.**
`core/timeout.py` gains `begin_burn` / `end_burn` /
`cleanup_burn` / `burn_object` / `see_lamp_flicker` /
`lantern_message` (timeout.c 1344-1844) and the `BURN_OBJECT`
dispatch in `run_timers` (after the OBJECT `timed` decrement,
re-arm / extinction events riding in the same return list).
The fuel ladder is C's (lamp 150 / 100 / 50 / 25, candle 75 /
15, diluted oil 3/4 rounded up); a successful `start_timer`
debits `age` by `turns`, a duplicate start clears `lamplit`,
and a fresh light creates the `LS_OBJECT` source at
`get_obj_location` with `CONTAINED_TOO | BURIED_TOO`.
`end_burn` owns the timer half (stop + unused-turns credit,
the `cleanup_burn` fold); `light.py`'s `_end_burn` delegates
to it.  `burn_object` settles away-timers in one step and
fires the current-turn milestones (lamp / lantern / candle /
candelabrum / oil), with C's `Yname2` / `an(xname)` /
`Shk_Your` name forms and the Hallucination lantern line.
`des._create_object`'s `lit=` floor path and `objnam`'s lit
wish call `begin_burn`.  22 new pins in `tests/test_light.py`;
the mutation check (`> 150` -> `> 149`) killed the oil-lamp
ladder pin, restored with read-back.  Ledger **2017 - 2 =
2015 rows, tokens remain 467** (the blanket timeout.c
980-1892 row narrowed to 980-1341 for the still-unported egg /
figurine callbacks); mypy / flake8 / Black clean; suite
**6191 passed / 64 skipped** (baseline 6169 + 22 new pins).
Next: phase E -- the remaining call sites (apply / scrolls /
potions / mhitu / mhitm / uhitm).

**PLAN-LIGHT PHASE D LANDED -- the transient light.**
`core/light.py` gains the five transient-light functions
(light.c 256-417): `show_transient_light`,
`transient_light_cleanup`, `discard_flashes`, `find_mid` and
`whereis_mon`, over the new `Monster.mtemplit` flag (types.py,
monst.h 169).  A camera flash (`obj` None) is a range-0
`LS_OBJECT` source with a null id; the object half places the
in-flight object (the port's `OBJ_FREE`) at the passed square
for one `vision_recalc`, flags in-range `mtemplit` monsters
where `can_see` holds, and takes it back off by clearing
`pos`.  `find_mid` / `whereis_mon` read the flat `world.actors`
map by `FM_*` flag (`lev != world.lev` for FM_MIGRATE,
`mtame > 0` for FM_MYDOGS).  The `minion.py` call site is
wired: `msummon` flashes an 'A'-class summon (minion.c
160-168, `!Blind` gate) and ends it with
`transient_light_cleanup` on `xlight` (181-186); the two
`minion.py` `lamp-state` rows close with it.  13 new pins
in `tests/test_light.py` (incl. the angel arrival); the
mutation check (`<= radius_squared` -> `<`) killed the
camera-flash pin (range 0: `0 < 0` excludes the flash
square), restored with read-back.  Ledger **2024 - 5 - 2 =
2017 rows, tokens remain 467**; mypy / flake8 / Black
clean; `skip_marker` keyword run 8 passed; suite **6169
passed / 64 skipped** (baseline 6156 + 13 new pins).
Next: phase E -- the burning lifecycle wiring.

**PLAN-LIGHT PHASE C LANDED -- the object side.** `core/light.py`
gains the eight object-side functions (light.c 705-715, 728-838,
842-877): `obj_move_light_source`, `snuff_light_source`,
`obj_sheds_light`, `obj_is_burning`, `obj_split_light_source`,
`obj_merge_light_sources`, `obj_adjust_light_radius` and
`candle_light_range` (the 7-candle cap).  The predicates read
C's `ignitable` macro (obj.h 397-402) over `Item.otyp` via new
`is_candle` / `ignitable` helpers; `artifact_light` is a
stand-in (only the worn gold-dragon scale rows -- the artifact
table is PLAN-ARTIFACTS, phase F).  `snuff_light_source` /
`obj_merge_light_sources` run C's `end_burn` through a local
`_end_burn` (timer-attached stops the BURN_OBJECT timer and
removes the source; magic lamps always take the unattached
half).  Two call sites wired: `mkobj.splitobj` (mkobj.c 500-501)
and `invent.merged` (invent.c 850-852).  `obj_move_light_source`
has no C caller in `src/` and no safe pickup/drop site, so it
is pins-only -- phase E owns the burning-lifecycle wiring.
16 new pins in `tests/test_light.py`; the mutation check
(`spe < 7` -> `spe < 6`) killed the candelabrum ladder pin,
restored with read-back.  Ledger **2032 - 8 = 2024 rows,
tokens remain 467**; mypy / flake8 / Black clean; `skip_marker`
keyword run 8 passed; suite **6156 passed / 64 skipped**
(baseline 6140 + 16 new pins).  Next: phase D -- the transient
light (light.c 256-417).

**PLAN-LIGHT PHASE B2 LANDED -- the IN_SIGHT switch-over.**
`core/vision.py`'s `vision_recalc` now calls
`core.light.do_light_sources(world, hv.could_see)` after the
could-see pass (vision.c 703) and sets IN_SIGHT only where
`COULD_SEE` and (`Tile.lit` or `TEMP_LIT`), with the door /
secret door / wall neighbour rule (vision.c 760-784): an opaque
door / wall must be lit or `TEMP_LIT` itself AND have the adjacent
square toward the hero lit or `TEMP_LIT` (CORRECTED in review-fix
round 3 -- B2 had it as an alternative to the lit gate).  Blind heroes still get no IN_SIGHT; xray /
night vision is still unported; `waslit` memory is still
`display.newsym()`'s job.  Re-grounded: `conftest.make_map` lights
ROOM tiles, the door / corridor / stair fixtures that needed sight
carry `lit=True`, the `_should_see` pin starts dark,
`test_litroom_swallowed_no_clear_area_noop` clears the whole map,
and the mklev `'#'` pin lights only the corridors in the hero's
line of sight; `test_docrt_records_exactly_what_the_hero_can_see`
was deleted (its fixture could not match C's neighbour rule).  5
new pins in `tests/test_light.py`; the mutation check
(`lit || TEMP_LIT` -> `lit and TEMP_LIT`) killed two of them,
restored with read-back.  Ledger **2032 rows / 467 tokens**
(unchanged -- no row's reason became true); mypy / flake8 / Black
clean; suite **6140 passed / 64 skipped** (baseline 6136 + 5 new
pins - 1 deleted pin); `skip_marker` keyword run 8 passed.  Next:
phase C -- the object side (light.c 705-715, 728-838, 842-877).

**PLAN-LIGHT PHASE B1 LANDED -- `do_light_sources` (the TEMP_LIT
sweep; the B/B1-B2 split).** Phase B is split: B1 landed
`core/light.py`'s `do_light_sources(world, cs_rows)` (light.c
168-250) -- the sweep over `World.light_sources` (a copy of the
list), re-resolving each entry through `core/revive.py`'s
`get_obj_location` / `get_mon_location` (ids via `world.items` /
`world.actors`; a range-0 camera flash keeps the caller-set square),
the at-hero duplicate rule (`at_hero_range`, light.c 196-203), and
the `circle_ptr` marking loop clamped to `world.map.width` /
`world.map.height` -- TEMP_LIT only where COULD_SEE holds at the
hero square and where `clear_path` reaches elsewhere.  One port
rule: entries with `lev != world.lev` are skipped (C's `light_base`
is per-level; the port's list is flat).  Additive only:
`vision_recalc` does not call it yet and IN_SIGHT is still every
COULD_SEE cell -- `core/vision.py`'s three STUB comments reworded
to stay true.  14 new `Pin:` pins in `tests/test_light.py`; the
mutation check (`>=` -> `>` on the at-hero rule) killed
`test_at_hero_duplicate_equal_range_is_dropped`, restored with
read-back.  Ledger **2033 - 1 = 2032 rows, tokens remain 467**;
mypy / flake8 / Black clean; suite 6136 passed / 64 skipped.  Next: phase B2
-- the IN_SIGHT switch-over (vision.c 755-784) + re-grounding the
"everything visible" pins.


**PLAN-LIGHT PHASE A LANDED -- the light-source list.**
`core/light.py` gains `new_light_source` / `new_light_core`
(light.c 61-65 / 68-94), `del_light_source` / `delete_ls` (98-138 /
141-165) and `any_light_source` (718-722) over
`World.light_sources` (C's `light_base`, decl.h 542; beside
`traps` / `items`, `default_factory` list, so the pickle save
carries it with no save code).  Entries prepend (C's head insert),
stamp `lev = world.lev` (the `Item.lev` convention), and carry
`type` as C's `enum ls_sources` (`LS_NONE` / `LS_OBJECT` /
`LS_MONSTER`, vision.h 15-20) -- the plan's `LightType`
(CANDLE / LANTERN / LAMP / MAGIC / TEMP / ARTIFACT) premise was
WRONG and is corrected in PLAN-LIGHT.md and CHANGES.md: the kind
of lamp is the object's class, not the source's type.  C's
`impossible()` arms are a `None` return (illegal range) / a
documented no-op (not-found delete).  18 `Pin:` pins in
`tests/test_light.py`; the mutation check (`>` -> `>=` on the range
guard) killed `test_range_guard_truth_table`, restored with
read-back.  Ledger **2038 - 5 = 2033 rows, tokens remain 467**;
mypy / flake8 / Black clean.  Next: phase B -- `do_light_sources`
+ the vision switch-over.

**PLAN-LIGHT PHASE 0 LANDED -- the ledger truth (comments only).**
`core/light.py` is new, docstring only, and is the home for
`src/light.c` (29 functions / 985 lines, per
`nethack_index/symbols/light.json`); the symbol index entry pointed
at `core/vision.py` with state `none` -- the file had no home.  The
docstring carries 27 `SKIP:` rows, one per unported `light.c`
function (phases A/B/C/D/E/F/H), all on the standing `light`
token, and states the documented fact: the port has no light
sources at all today (`TEMP_LIT` defined and unused; `IN_SIGHT`
is `COULD_SEE` for a sighted hero; `Tile.lit` / `Tile.waslit`
landed, `Item.lamplit` / `Item.timed` exist with no list).
`save_light_sources` / `restore_light_sources` get no row -- the
pickle IS the serialiser (`core/save.py`, PLAN-SAVE-RESTORE landed
and complete), so the pair closes by deletion.  `core/vision.py`'s
three STUB comments now point at `core/light.py` (PLAN-LIGHT),
worded true: the light list is NOT built yet.  Ledger **2011 + 27
= 2038 rows, tokens remain 467**; suite **6104 passed / 64
skipped** (unchanged -- comments only); mypy / flake8 / Black
clean.  Next: phase A -- the list (`World.light_sources`,
`new_light_source` / `new_light_core` / `del_light_source` /
`delete_ls` / `any_light_source`).

**PLAN-SAVE-RESTORE PHASE E LANDED -- the regression suite
(pins only, `tests/test_save.py` now 12 pins).** Three new pins
close the plan: the same-next-events headline (save a stepped
world, `core.step.step` both halves with the same `WaitCommand`,
events / turn / hero position / actors equal and the rngs still
agreeing on a following draw -- proof the rng rode along and a
load never re-seeds), the round trip over the timed-intrinsic
and track state (property timers set via `core.props.set_timeout`
pinned non-vacuously on `you(hero).prop_timers`; correction --
the plan said `ultrack`, which does not exist: the hero track is
`World.utrack` / `utpnt` and the per-monster track is
`Monster.mtrack`), and both rng kinds (`random.Random(42)` and
`core.rnd.Rng` both continuing their streams). Docstrings
cleaned up to describe the finished file. Mutation check:
`restore_game` handing back a freshly seeded rng killed the
same-next-events and both-rng-kinds pins; restored with read-back
verification. Ledger unchanged (2011 rows / 467 tokens); suite
**6104 passed / 64 skipped**; mypy / flake8 / Black clean. The
plan is complete -- phases 0, A, B, C, D and E landed.

**PLAN-SAVE-RESTORE PHASE D LANDED -- the ledger sweep (the six
`save-format` rows).**  The pickle in `core/save.py`
(`SaveGame` / `save_game` / `restore_game`) IS the serialiser, so
the `save_*` / `rest_*` family closes by deletion, never by
porting one by one.  Six rows closed, each owning module's
docstring carrying the closure sentence: `core/artifact.py` x2
(`save_artifacts` / `restore_artifacts`, artifact.c 118-128 /
132-146), `core/dungeon.py`'s `save_dungeon` / `restore_dungeon`
half (dungeon.c 148-206 / 210-263), `core/timeout.py`'s
`save_timers` / `restore_timers` (2667-2728), `core/track.py`'s
`save_track` / `rest_track` (74-105) and `core/worm.py`'s
`save_worm` / `rest_worm` (527-568).  The dungeon row's
`ledger_to_dnum` / `ledger_to_dlev` half (1412-1437) was NOT
ported and was not deleted: it re-opened as one narrow row under
`visited-levels` (callers checked -- `lev_by_name`'s VISITED
gate / `print_dungeon` / mapseen selection; `dog.c` 913's `tolev`
has no port home, and `level-system` is already landed).  The
`save-format` token retired in the same commit: out of
`KNOWN_NEED_TOKENS`, into `LANDED_SYSTEMS` in
`tools/list_skips.py`.  Ledger **2011 rows / 467 tokens** (2016
- 6 + 1 re-opened; 468 - 1); suite **6101 passed / 64 skipped**;
mypy / flake8 / Black clean.  Next: phase E -- the regression
suite (`tests/test_save.py`).

**PLAN-SAVE-RESTORE PHASE C LANDED -- the front-ends (the only I/O).**
`main.py` gains `path_arg(argv, flag)`, `load_game(path)` and
`write_save(path, world, rng)`: `--load PATH` restores via
`restore_game` and bypasses `make_rng` / `new_world` entirely (the
save carries the world and the rng), with a missing / bad file a
clean `SystemExit`; `--save PATH` writes after the loop under two
front-end decisions -- a finished game (`world.over`: hero dead or
victory) writes NOTHING (C's save file does not outlive the
character; the save is a quit-time save, C's `dosave()`), and a
`SaveRefused` prints `str(exc)` and writes no file.  `ui/web/
server.py` gains `Game.save()` / `Game.load(blob)` (restore first,
replace only on success, fresh-game log / listing / question state)
and `POST /api/save` (200 `{"blob": "<base64>"}`; 409 `{"error":
...}` with no blob on a refusal) plus `POST /api/load` (200 the
restored frame; 400 `{"error": ...}` for a malformed body or a bad
blob, game unchanged).  The server writes no file -- the browser
keeps the bytes.  Fifteen new test cases land (ten in `tests/test_main.py`, five in
`tests/test_web.py`, including a new `web_game` fixture);
two mutation checks killed and restored with read-back.  Ledger
unchanged (2016 rows / 468 tokens); suite **6101 passed / 64
skipped**; mypy / flake8 / Black clean.  Next: phase D -- the
ledger sweep closing the six standing `save-format` rows.

**PLAN-SAVE-RESTORE PHASE B LANDED -- the save-safety guard.**
`core/save.py`'s `save_game` now guards the save: while
`world.occupation is not None` it raises `SaveRefused` before any
pickling (no blob, no mutation) with the exact message `"You
cannot save the game while you are <Occupation.text>."` -- a
documented, player-announced divergence (the front-end prints
`str(exc)` and writes no file), since C saves a running
occupation.  Any other unpicklable state is a loud refusal, not a
traceback: the pickle runs inside a `try`, and a
`TypeError` / `AttributeError` becomes `SaveRefused("cannot
save: <the offending state>")`, naming the first top-level world
entry that fails to pickle as `"<name> (<type>)"` (the original
exception's text when the culprit is nested deeper).  The
prompt-scoped `getpos_state` callables are already dropped by
`World.__getstate__` (phase A), not phase B; the stale docstring
phrasing is corrected.  `tests/test_save.py` adds four pins (the
mid-occupation refusal, the same save succeeding once the
occupation ends, an unpicklable `world.extras` generator refused as
`SaveRefused` naming `extras (generator)`, and a tripwire walking a
restored world for any live `types.GeneratorType`); the mutation
check flipped `world.occupation is not None` -> `is None` and
killed the occupation-refusal pin, then restored it (verified by
read-back).  No token retires and no new token is added; the six
standing save-format rows stay for the phase D sweep.  Ledger
unchanged (2016 rows / 468 tokens); suite **6086 passed / 64
skipped**; mypy / flake8 / Black clean.

**REVIEW-FIX ROUND 1 (OPEN) -- the exercise() call sites.**  A review of
the last ten commits (`1e60140` .. `d829cc7`) found eleven `exercise()`
call sites whose docstrings still claimed "no attribute-exercise system"
-- a reason obsolete since Wave 205 landed `core.attrib.exercise`.  Twelve
sites are now wired (the ten potion `peffect_*` arms + `rules.make_sick` +
`detect.do_mapping`, plus the reduced `quaff()` ladder's SEEING / HEALING
twins), the stale prose is reworded, `tests/test_exercise_sites.py` adds
20 pins, and five SeqRng pins were re-grounded for the new `rn2(19)` /
`rn2(2)` draws.  Ledger unchanged (**2016 rows / 468 tokens**); suite
**6073 passed / 64 skipped**; mypy / flake8 / Black clean; two mutation
checks killed and restored.  **The round is NOT closed** -- the batch
below is the next slice of the same class.

**NEXT BATCH (grounded, same class): the remaining exercise() call
sites.**  `core.attrib.exercise` is already there for every one of them,
so the work is the wiring + the draw-stream re-grounding (each site adds
an `rn2(19)` gain or an `rn2(2)` abuse to a pinned path):

- `detect.gold_detect` -- detect.c 469.  Its docstring says the sweep is
  draw-free; that stops being true here (the missing draw IS this one).
- `detect.food_detect` -- detect.c 587 (the prose skip at the tail).
- `detect.find_trap` -- detect.c 1940.  A SILENT drop today: the
  docstring says C exercises wisdom, the code does not.
- `detect.mfind0` -- detect.c 2001 (the prose skip inside the find).
- `detect.dosearch0` -- detect.c 2047 / 2057 / 2083 (the hidden-door,
  hidden-passage and statue-trap arms).
- `lock.py` -- the unwired lock.c 130 / 133 / 224 / 238 / 248 / 917 /
  1045 calls (the pick_lock pair 94 / 157 IS wired).
- `polymorph.py` -- the polyself sites (C 758 / 810 / 1172).
- `potion.c` 707-713 (`peffect_hallucination`): the skip row says
  "needs enlightenment", but the blessed/uncursed roll and its
  `exercise(A_WIS, TRUE)` do NOT need it -- only the `enlightenment()`
  call does.  Splitting that row is the honest fix.

Do NOT re-introduce a prose-only skip: the whole class stayed invisible
because the reason lived in a docstring instead of a ledger row.  A site
whose machinery exists gets wired, or gets a `SKIP:` row with a reason
that is actually true.

**PLAN-STATE PHASE 0 + A1 + A2a + A2b-1 LANDED.**  `core/timeout.py` has
`nh_timeout(world)` at `step`'s existing post-turn boundary; it decrements spell
protection and then runs `run_timers`.  A2b-1 removed the five independent
legacy timeout integers (and the unused levitation flag): `You.prop_timers` is
now the single timed-intrinsic map.  Potion arms use `add_timeout`, preserving
C's accumulation/clamping and RNG order.  Blessed monster detection writes the
timeout; unblessed detection does not.  Equipment FAST/LEVITATION readers and
spell/zap writers share the same entries.  Eight new regression pins plus the
existing pins cover mapping, accumulation, clamping and countdown.  The ledger
is **2016 rows / 468 tokens**; mypy, flake8, Black and the full suite are green
(**6053 passed / 64 skipped**).  The `add_timeout` replacement mutation was
killed and restored with read-back.  The generic countdown is NOT yet wired.

**IMMEDIATE NEXT TASK: PLAN-STATE phase A2b-2 -- wire the reconciled property
countdown and supported expiry arms.**  In `core/timeout.py`, call
`tick_prop_timers(world, world.hero)` at C's property-loop position (after the
spell-protection arm, before `run_timers`).  Port only arms whose complete state
and side effects exist; for FAST/INVIS/SEE_INVIS/DETECT_MONSTERS, test the full
`has_property` result before printing expiry text because untimed intrinsic and
worn sources remain independent.  Keep luck/other heads, fatal illness/slime/
stone arms, unsupported dialogues, levitation movement, and display refreshes as
named skips.  Add step-boundary pins that prove one decrement per property per
turn and no expiry message while another source still holds the property.
Do not change actor/polymorph/region sites in this wave; their order is A2b-3.

A2b-3 audits `step.py`'s `run_regions` / `tick_polymorph` / `tick_actor` sites
against `allmain.c` 266-306 and `timeout.c` 587-948, preserving RNG order.
`fall_asleep` (950-974) and `do_storms` (1846-1892) stay separate named rows.
After A2b, phase C applies object callbacks and phase D is save/restore.

The other concrete queues are: `makewish` (zap.c 6327-6436) using landed
`readobjnam`, with front-end input, inventory, conduct/livelog, artifacts,
corpse, terrain, and `hold_another_object` tails still named skips; and
PLAN-EQUIPMENT phase C (do_wear.c 1538-1727, 1861-1870, 2016-2020, 2527-2692,
2989-3138, 3450-3461), the independent don/doff occupation/callback wave.

Other queues: PLAN-EQUIPMENT phase B is done (B1 `32e9515`, B2 `86330d1`);
phase C is the next equipment wave, while phase G artifacts remain deferred.
These are separate from H3b-2b.

EQUIPMENT phase B is DONE (B1 `32e9515`, B2 `86330d1`; ledger
**2004 rows / 461 tokens**, suite **5886 passed / 64 skipped**).
The phase-A/B prerequisites are landed.  Grounding found H1 as
planned is partly landed already, so it splits into three waves,
in order:

0. **H1a (this session) -- the dispatch ends in `core/zap.py`**, all
   pure or intent-driven, all pinned in `tests/test_zap_h1a.py`:
   `zappable` (2530-2536, WAND_WREST_CHANCE 121 / WAND_BACKFIRE_
   CHANCE 100, charges the Item.spe), `learnwand` (123-151, over
   `o_init.discover_object` / `observe_object` on `world.obj_tables`
   + `exercise(A_WIS, TRUE)` only via `weffects`' disclosure arm),
   `zapnodir` (2553-2616: LIGHT via `scrolls.litroom` +
   `lightdamage`, SECRET_DOOR via `detect.findit`, STASIS (World.
   stasis_until, new field), CREATE_MONSTER via
   `makemon.create_critters`, WISHING (named skip: `makewish` is
   H3), ENLIGHTENMENT via `do_enlightenment_effect`), `zapsetup` /
   `zapwrapup` (3428-3441, `World.obj_zapped` scratch flag),
   `do_enlightenment_effect` (2538-2546: "self-knowledgeable" +
   `exercise(A_WIS, TRUE)`), `backfire` (2619-2628, `d(spe+2, 6)`
   -> `DamageEvent` + `useupall` + `exercise(A_STR, FALSE)`),
   `skiprange` (3592-3602), `exclam` (3560-3567) + `hit`/`miss`
   (3569-3590, the `_hit_line`/`_miss_line` rendering folded -- do
   NOT duplicate), `maybe_explode_trap` (3607-3637:
   `dig.undestroyable_trap` / `is_magical_trap` / `deltrap`,
   explosion via `scrolls.explode_generic` driven by `run_effects`,
   `World.trap_at` lookup), `resist` (6113-6172, the alev/dlev
   lottery, damage halved, `DamageEvent`), `ubuzz` / `buzz`
   (4772-4782, thin `dobuzz` wrappers), `ubreatheu` (3030-3036:
   `dtyp = 20 + adtyp - 1`, `zhitu` with `flash_str`), `boxlock_invent`
   (2700-2716: boxes are `Is_box` LARGE_BOX/CHEST carried by the
   hero; the `boxlock` mechanics are a named skip -- no `boxlock`
   exists in `lock.py`, `Is_box` lives at lock.py:202).  `dozap`
   itself is NOT a wave here: its getobj / getdir / shop halves
   stay named skips; `use_wand` stays the entry point.  Ledger
   rows this closes: `zap.c 2552-2628` (zapnodir/backfire),
   `zap.c 2538-2546` (do_enlightenment_effect), `zap.c 6113-6172`
   (resist), `zap.c 3592-3602` (skiprange), `zap.c 3560-3590`
   (exclam/hit/miss), `zap.c 4772-4782` (ubuzz/buzz), `zap.c
   3428-3441` (zapsetup/zapwrapup).  Rows that stay open, narrower:
   `zap.c 2640-2697` (dozap), `zap.c 3428-3490` (`weffects` itself
   is H1b), `zap.c 2132-2520` (bhito/bhitpile -- H1b), `zap.c
   2718-3155` (zapyourself/zap_steed/lightdamage -- H1b).
1. **H1b-2 -- bhitm / zapyourself / bhito / bhitpile / zap_map /
   zap_updown / weffects** (H1b-1 landed `lightdamage` /
   `release_hold` / `zap_steed`'s teleport arm / `boomhit` -- see
   §2b).  The 415-line `bhitm` switch needs H2's poly/cancel
   arms; land the damage arms now, keep poly/cancel as named
   skips; `zap_map`'s engraving arms over `engrave.engr_at` /
   `wipe_engr_at` / `del_engr` are in reach.  `zap_updown` and
   `zap_map`'s drawbridge/stairs arms stay named skips.  `dozap`
   stays a named skip (getobj / getdir / shop halves).
2. **H2 -- transforms, revival, terrain** (cancel_item /
   cancel_monst / drain_item / poly_obj / polyuse / create_polymon /
   revive / revive_egg / unturn_dead / melt_ice / fracture_rock /
   break_statue / the location probes).  The melt-ice timer waits
   for PLAN-STATE phase 0/C -- land the timer-free arms and keep
   `melt_ice`'s timer a named skip.
3. **H3 -- the wish** (makewish / wishcmdassist / wish_history_* /
   item_what / do_enlightenment_effect / spell_hit_bonus / ubuzz).
   `do_enlightenment_effect` lands in H1a; `spell_hit_bonus` is
   already ported (`zap.py:1101`); keep `makewish` gated on a
   `World.wizard` flag (default False, the create_particular
   precedent) if the front-ends cannot ask.

(The superseded H1a / H1b wave plans + session notes 2e..2m and 2b/2c are archived in done/HANDOFF-h1b-archive-2026-12-30.md; their substance lives on in CHANGES.md and git.)
**2n. SESSION NOTE (H1b-2c-iv -- LANDED, this session).**  `zap_updown`
(zap.py, zap.c 3232-3425) landed as a LIST-RETURNING ENTRY POINT and was
wired into `weffects`' IMMEDIATE arm at C's call site (3459-3460), and
the `dz` axis landed with it: `ZapCommand.dz` (default 0), `use_wand`'s
`dz` kwarg, `step.py`'s pass-through, and the prompts' `z` ladder now
asks the THROW want so the `<` / `>` vertical keys are offered (the
vertical answer rides `ZapCommand.dz`).  **REACHABILITY (a C-fidelity
fact, recorded not papered over):** C's plain `getdir` (dozap 2667) binds
only the 8 movement keys (`N_DIRS`, cmd.c 3470), so `u.dz` is 0 for a zap
and `zap_updown` is DEAD CODE in stock C NetHack (its live callers are the
up-down-aware `getdir_up_down`, `use_pick_axe2`, the throw).  The port
nonetheless lands it faithfully and threads the axis so the arms are
reachable and pinnable -- a deliberate, written divergence (the
player-facing reach is WIDER than C's); C's semantics for every branch
that IS reached stay byte-faithful.  Arms: the WAN_PROBING up line
("You probe towards the %s.", `ceiling`) + the down arm's bhitpile +
zap_map + "You probe beneath %s." (`surface`) + "Your probe reveals
nothing."; the WAN_OPENING / SPE_KNOCK skeleton (named skips); the
striking + dz < 0 falling-rock arm (the `rn2(3)` gate + `rnd(hard_helmet
? 2 : 6)` + `losehp(Maybe_Half_Phys)` + `mksobj_at(ROCK)` + the dknown
write through `apply_discovery` + `stackobj`); the dz > 0 trap arm
(striking + TRAPDOOR -> HOLE with the three shatter lines + `tseen` +
`dotrap` through `traps._trigger_trap`; locking + HOLE -> TRAPDOOR with
the two swirls lines + `tseen`; `disclose` only in the SEEN branches,
C 3344-3347 / 3359-3363); the SPE_STONE_TO_FLESH blood lines (the
air/water/quest gates read constantly FALSE); the dz > 0 bhitpile +
zap_map tail.  Named skips: the probing map-terrain half +
display_binventory (`mapseen`), the opening/knock trap-holding arms
(`hole-trap`), the drawbridge arms (`drawbridge`), closeholdingtrap
(`utrap-type`), the dotrap fall-through tail (`hole-trap`), the Is_qstart
disjunct (`quests`), the hides_under upward arm (`hiding`).  The
`zap_map` 3659-3697 engraving row CLOSED (the dz path landed, the subset
is reachable).  Ledger **2001 -> 2004 rows / 461 -> 461 tokens** (4 rows
closed -- the 3232-3425 header, the 3659-3697 engraving row, the two
3459-3460 call-site rows; 7 narrower rows opened; NO new tokens).  16 new
pins (`tests/test_zap_h1b2c_iv.py`); one mutation killed (the trapdoor
striking gate flipped to locking -- the pin died on `disclose`).  Suite
5870 -> 5886 passed / 64 skipped.  PIN RE-GROUNDING: the `z` ladder
question's `want` moved DIRECTION -> THROW (the `<` / `>` offer), moving
the prompt-text pins in test_prompts.py (x3), test_console.py (x1) and
test_web.py (x1) -- re-grounded, never silently.  Gotchas hit: (1) C's
probing `ptmp` counts ONLY the bhitpile hits + the ICE/furniture
lastseentyp diff + display_binventory -- a trap reveal feeds NEITHER, so
C prints BOTH "You find a pit." AND "Your probe reveals nothing." (the
pin asserts the quirk); (2) the `disclose` flag on the trap arm is set
ONLY in the SEEN branches (an unseen trapdoor / hole prints its line and
stays quiet); (3) the stone-to-flesh dz > 0 tail still runs `zap_map`,
whose SPE_STONE_TO_FLESH arm erodes an ENGRAVE (drawing d(2,4) + the wipe
roll) and speaks its own line -- the pin budgets the draws and asserts
the BLOOD line's absence, not silence.

**HISTORICAL QUEUE (superseded; see the H3b-2 instruction above): PLAN-ITEMS phase H, wave H2b --
the remaining transform family (`polyuse` 1518-1553 / `create_polymon`
1559-1647 / `do_osshock` 1650-1688 / `obj_unpolyable` 1691-1697 /
`poly_obj` 1715-2003 / `stone_to_flesh_obj` 2006-2126 / `obj_shudders`
1489-1511 -- the `polyself` token, the narrowed 1518-2126 ledger row),
then H2c (revival: `revive` 883-1154 / `revive_egg` / `unturn_dead` /
`unturn_you` / the location probes -- the `revival` token), then H3
(the wish).**

**2o. SESSION NOTE (H2a -- LANDED, an unfinished-round finish).**  The
previous session left the tree dirty (items.py / zap.py /
test_zap_intents.py modified, test_zap_h2a.py new, HANDOFF untouched).
This session finished it: (1) the clay-golem pin fixed (vision_recalc +
viz_clear, the test_mcastu._sight shape -- 14/14 green); (2) the KNOWN
GAP closed: `_zap_cancellation` now yields `CancelMonstEvent` (the new
intent in events.py: target / oclass / youattack / allow_cancel_kill /
self_cancel / rng, `oclass` default 11 = ObjClass.WAND as a plain int
-- events.py does not import objects_defs) applied by the new
`rules.apply_cancel_monst`, which OWNS the death ride (cancel_monst's
DamageEvent batches -> apply_damage, the kill-XP hook); the producer
stays pure and `test_zap_purity`'s FORBIDDEN_CALLS gained
`cancel_monst`.  (3) The re-grounded `test_cancellation_wand_cancels_
the_monster` pin (renamed from `..._zeroes_the_charges`) found THREE
fixture facts via scratch probes: the fixture wand's `otyp=0` read as
NODIR (the pin now carries `otyp=int(ObjType.WAN_CANCELLATION)`);
C's bhitm call passes `self_cancel=FALSE` (the pack SURVIVES -- the pin
asserts `spe == 5`); a dataless monster's resist arm draws NOTHING
(the pin budgets 2 draws: A_WIS + range).  (4) Ledger: the previous
session's zap.py line 203 packed two LANDED rows + one SKIP row on ONE
line -- the marker grammar counts a SKIP only when it STARTS the line,
so `polyself` vanished from the token set; split into three lines.
Rows 2004 -> 2001, tokens 461.  Mutation check: `cancelled_spe` -1 -> 0
killed two pins, restored by read-back.  Suite 5886 -> 5900 passed /
64 skipped.  Gotchas: the Monty sandbox parses the whole snippet with a
restricted interpreter -- an apostrophe inside any single-quoted string
(abandoned) kills the WHOLE script (three failed writes before the
lesson); `make_world`'s default map is 12x8 with the hero at (6, 4).

**2p. SESSION NOTE (H2b -- LANDED, an unfinished-round finish).**  The
previous session left the tree dirty (core/transforms.py new +
untracked, core/zap.py modified, HANDOFF untouched).  This session
finished it: (1) black + re-verify (transforms.py / zap.py already
black-clean); (2) ONE C-fidelity fix -- C's `poly_obj` STRANGE_OBJECT
branch calls `mkobj(obj->oclass, FALSE)` (init FALSE), the port's
first draft passed the default `init=True`; fixed to
`mkobj(world, rng, oclass, False, False)`; (3) the NEW pin suite
`tests/test_zap_h2b.py` (32 pins) -- the deep draw chains (makemon's
initweap / initinv / muse pickers, mkobj's class walk) need the
`rnd` / `rn1` / `rne` / `d` dice surface, so the suite carries a
`_ScriptRng` (the test_weapon.ScriptedRng shape); conftest.SeqRng
answers presets VERBATIM through randint / rn2 only and runs dry on
the makemon chain -- the _ScriptRng is the fix; (4) the ledger pin
re-grounded: THREE rows CLOSED (the zap.py module-ledger
`1518-2126 -- needs polyself` row, the bhito `2205-2235 -- needs
polymorph` row, the `2426-2428 -- needs petrification` row), the
`polyself` token RETIRES (out of KNOWN_NEED_TOKENS, into
LANDED_SYSTEMS in tools/list_skips.py in the same commit), 2001 ->
1998 rows, 461 -> 460 tokens; (5) `test_zap_h1b2b.py`'s
`test_bhito_default_is_affected` re-grounded (the poly arm now DRAWS);
(6) one mutation killed one pin (obj_shudders' `zap_odds //= 2` ->
`//3`, killed by the draw-RANGE pin `(0, 5)` vs `(0, 3)`) and was
restored with read-back; (7) CHANGES.md entry + this note.  Suite
5900 -> 5932 passed / 64 skipped.  Gotchas hit: (a) the meld line in
`create_polymon` is `can_see`-gated (C 1643) -- the fixture needs
`vision_recalc` + `viz_clear` all-True (the `_sight` shape); (b) the
`does_block` port reads TERRAIN only (no boulder object state), so the
boulder block-point pin exercises the arm through `block_point`'s
row-cache instead; (c) `stone_to_flesh_obj`'s material gate needs a
MINERAL / GEMSTONE item -- `RIN_ADORNMENT` is WOOD, `RIN_GAIN_STRENGTH`
is MINERAL (granite); (d) the `SeqRng`-vs-`_ScriptRng` split is now a
standing pattern: shallow pins (one or two randint draws) stay on
SeqRng, deep chains (makemon / mkobj) ride _ScriptRng.

**2q. SESSION NOTE (H2c -- LANDED, an unfinished-round finish).**  The
previous session left the tree dirty exactly as its post-mortem
predicted (`HANDOFF.md` / `core/events.py` / `core/rules.py` /
`core/types.py` modified; `core/revive_part1.tmp` +
`core/revive_part2.tmp` untracked; `core/revive.py` never written).
This session finished it: (1) assembled `core/revive.py` from the two
`.tmp` drafts (now in `.trash`) with the four KNOWN defects fixed --
`newcham(..., mntmp=mptr)` (not `mdata=`), the `corpse.ox/oy` write
DROPPED (Item has no ox/oy -- a recorded no-op divergence, the module
docstring owns it), the doppelganger gate as
`new_type == PM_NAMES.index("doppelganger")` (no `mlet == S_HUMAN`
leftover), and the rng THREADED (`unturn_dead(..., rng)` /
`UnturnDeadEvent.rng` / `apply_unturn_dead(world, e, rng)` with the
driver-rng fallback, the `apply_cancel_monst` precedent); (2) wired
the three call sites -- bhitm 243-262 (inline arm: `unturn_dead`
first, then the undead's `rnd(8)` + dbldam + SPE `spell_damage_bonus`
through `resist(NOTELL)`), bhito 2346-2406 (the norevive
save/clear/restore + the resurrected/disappears/appears/reviving
ladder + `exercise(A_WIS, TRUE)`), zapyourself 2917-2921
(`unturn_you`), and the `_zap_undead_turning` registry producer
rewritten to yield `UnturnDeadEvent` then the damage; (3) RE-GROUNDED
two pins -- the old registry pin's "turned and flees!" / "is
unaffected." lines are NOT C (C prints neither; the flee is the named
skip `SKIP: zap.c 259`), same for `test_zap_beam_water_does_not_stop_
the_wand`; (4) the ledger: 7 rows closed, 8 new named skips opened
(`revival-traits` / `revival-ghosts` / `revival-names` / `svc-bypass`
NEW tokens; `eating` / `timers` / `shop-billing` /
`eaten-food-tables` standing), the monmove.py Rider-corpse rows
RE-TOKENISED `revival` -> `rider-corpse` (6 rows) so `revival`
retired into LANDED_SYSTEMS in the same commit; (5) 25 new pins
(`tests/test_zap_h2c.py`); one mutation killed one pin (`revive`'s
`corpse.quan > 1` -> `> 2`) and was restored by read-back.  Suite
5932 -> 5957 passed / 64 skipped.  Ledger **1998 -> 2000 rows / 460 ->
464 tokens**.  Gotchas hit: (a) the revival's makemon chain under
`NO_MINVENT|NOWAIT|NOMSG` draws THREE presets (not four -- the
`_sight`-less bhitm shape measured 3 with a counting rng); (b) C's
`unturn_dead` returns the revival COUNT and pline()s the lines through
the GLOBAL stream -- the port's returns the MESSAGE list, so the
bhitm arm folds the list into its own events and `wake` rides "any
revival line" (a recorded divergence, unreachable in the pinned
shapes); (c) a kobold zombie IS undead, so C's `nonliving` verb is
"reanimates", not "comes alive"; (d) the bare-access shape scanner
(`test_monster_shape`) wants `you(hero).usteed` on a LITERAL -- no
`hero_you = you(hero)` alias; (e) the pytest runner served STALE
bytecode for several rounds (the same probe script gave different
answers across runs) -- re-run before debugging a contradiction;
(f) `PM_DOPPELGANGER` does not exist as a constant -- resolve it as
`PM_NAMES.index("doppelganger")` (the post-mortem's warning held).

**HISTORICAL QUEUE (superseded; H3b-1 is landed and H3b-2 is next): PLAN-ITEMS phase H, wave H3 --
the wish.  PLAN (surveyed against NetHack/src/zap.c 2589-2599 +
the wish family):**

- `makewish` / `wishcmdassist` / `wish_history_*` / `item_what`
  (the wish's item-what ladder).  `do_enlightenment_effect` landed in
  H1a; `spell_hit_bonus` is already ported (`zap.py:1101`).
- Keep `makewish` gated on a `World.wizard` flag (default False, the
  `create_particular` precedent) if the front-ends cannot ask.
- The `WISHING` arm of `zapnodir` (2589-2599) is the named skip to
  close; the `dowizcast` wizard-token row stays.


## 2d. SESSION NOTE (phase E core -- LANDED)

- `core/scrolls.py`: `seffects(world, mon, item, rng, coord) ->
  (events, used_up)` is read.c 2194-2292's dispatch table (C's
  return value: 1 when the effect used the scroll up itself --
  fire 1866, identify 2071, gold/food failure arms -- 0 for the
  caller's useup); `doread` (330-648) is the entry point and
  `read_scroll = doread` keeps the pins' name.  The FIRE
  `run_effects` drive moved with its arm into `seffects`; the
  purity pin moved too.
- The text tables (88-312) sit at the top of `core/scrolls.py`:
  C's strings verbatim (71 shirt rows counted against the C
  source).  C's `o_id` hashes read `world.birth` as ubirthday and
  a stable hash of `Item.id` as o_id (no o_id field); erosion
  rides `engrave.wipeout_text`.
- `forget(world, howmuch, rng)` (1020-1041) wired into
  `seffect_amnesia` (1830-1848): punished `bc_felt` clear,
  `losespells` under ALL_SPELLS only (blessed keeps spells), then
  `drain_weapon_skill(rnd(howmuch ? 5 : 3))` -- the count die
  draws unconditionally, C's `rnd()` evaluated before the drain.
  The Maud ladder then the `exercise(A_WIS, FALSE)` tail (1847,
  every arm).  The two old amnesia pins were re-grounded with
  forget's count die first.  Lesson: a skills-None hero still
  draws the count die -- an unconditional-draw guard that skips
  on `skills is None` is a fidelity bug.
- `display_stinking_cloud_positions` (1088-1113) is the
  `cloud_target_set` on `World.getpos_state` (the
  `display_spell_target_positions` precedent); the `can_center_cloud`
  `dist2 < 32` cut is tighter than the 6-scan.
- `cant_revive` (3112-3135): the guard/cleric/angel -> zombie
  ladder (shopkeeper only when NOT reviving), worm tail -> worm,
  unique-corpse -> doppelganger (the `has_omonst` test is always
  False -- no Item omonst field).
- Verification: 20 new pins (`tests/test_read_phase_e.py`); two
  mutation checks killed their pins (shopkeeper `!revival` gate,
  blessed forget's ALL_SPELLS gate) and were restored by read-back;
  a first `forget` 5/3 mutation survived and produced the pin
  that exposed the unconditional-draw bug.  Ledger 1803 -> 1798
  rows / 448 -> 447 tokens (`book-text` / `cloud` retired,
  `read-arms` entered); `test_scroll_purity`'s fire-drive pin
  moved to `seffects`.


- `core/spells.py`: `spell_aim_step` (1606-1615, ZAP_POS or an
  open DOOR/SDOOR), `can_center_spell_location` (1618-1624),
  `display_spell_target_positions` (1626-1651) -- the highlight
  window as `World.getpos_state.spell_target_set` (the window layer
  draws it), `throwspell` (1654-1702) over `core/getpos.py` (the
  front-end COORD ask with `getpos_sethilite` installed; gates in
  C's order; the water gates collapse to the constant False), and
  `tport_spell` (1706-1757) over `You.spells` (the hideaway pair,
  the return value is the reverse operation).  `walk_path`
  (dothrow.c 656-735) landed in `core/throw.py` (Bresenham, fixed
  dominant-axis iteration).
- The skilled fireball arm (spelleffects 1421-1452): at P_SKILLED+
  `cast_spell` asks throwspell and bursts with `_fireball_burst`
  (C's explode walk: `rnd(8)+1` centres, offset `rnd(3)-2`, bounce
  back to the picked centre off-map / unseen / wall / swallowed);
  the unskilled arm keeps the demo's adjacent `_fireball`.
  `CastCommand.coord` carries the pick through `core/step.py`, the
  console's `_cast_coord_command` and the web's `open_cast_coord`
  (+ the `reply` COORD branch keyed on question key "Z").
  `spells.cast_coord_prompt` is the pure gate both front-ends ask.
  Cone-of-cold keeps its beam arm.
- Verification: **5639 passed / 64 skipped** (was 5617); mypy +
  pyflakes clean; black run; ledger **1804 -> 1803 rows / 449 ->
  448 tokens**, `spell-targeting` retired to LANDED_SYSTEMS.
  22 new pins (`tests/test_spells_targeting.py`).  Two mutation
  checks killed their pins (the ZAP_POS `>= POOL` boundary, the
  ADD arm's `known=KEEN`) and were reverted; a first mutation
  survived and produced a new POOL-boundary pin.
- **Open from phase D2:** the cone-of-cold explode radius (the
  fireball's own damage table, phase H scope); `spells` keeps 4
  rows (initialspell, losespells in uhitm, teleport-away arm,
  role.c oc_skill write); `dowizcast` stays a wizard-token skip.
  Phase E's `do_stinking_cloud` should reuse the
  `display_spell_target_positions` / `GetposState.spell_target_set`
  pattern.

## 3. How to work a wave (standing house rules)

1. **Plan first, then execute.**  Read the PLAN section + the C
   spans (verify line numbers against the clone) before writing
   code.
2. **C is ground truth.**  Where a pinned test disagrees, C wins
   and the test is re-grounded with C's span cited at the pin.
   Compute re-grounded numbers from the formula, not by observing
   the run.
3. **Gates before commit:** mypy -> pyflakes -> black -> pytest
   whole suite -> `test_skip_markers.py` alone.  Then CHANGES.md
   entry, PLAN header, HANDOFF update, commit.
4. **SKIP ledger:** a row closes only when the branch is ported;
   a retired token leaves `KNOWN_NEED_TOKENS` and enters
   `LANDED_SYSTEMS` in the same commit (drift tripwire).  The pin
   in `tests/test_skip_markers.py` moves in the same commit.
5. **Mutation check** every wave: flip one constant / operator,
   confirm a pin dies, restore + verify by read-back in the same
   script.
6. **Draw streams:** a `SeqRng` that runs dry raises `IndexError`
   AT the draw site -- the traceback's last frame names the roll
   the pin forgot to budget.  The beam walk bounces off the east
   edge and re-tests monsters -- budget a second chance draw.
7. **House gotchas:** `cast_spell`'s bare-access rule -- a
   `you(hero).field` read must sit on a literal `you(...)` call,
   never an alias (the shape scanner, `test_monster_shape.py`).
   New `You` fields must be filed in the frozen `YOU_FIELDS` list
   in `tests/test_monster_shape.py`.  `zap_hit`'s bonus is 0 on
   the hero square by C's own rule (zap.c 4976) -- only the monster
   squares get `spell_hit_bonus`.  `equip()` sets only W_WEP /
   W_QUIVER -- armor fixtures must set `owornmask` themselves.
   Adding a `SpellType` member needs `SPELL_LEVELS` + `SPELL_OTYP`
   rows (and the `test_spell_otyp` length pin moves).
   `is_metallic()` takes an ITEM (it reads `_row(item).material`),
   not an Object row -- use `_row(object_type(otyp))` on a row.
   `tile_at` is not assignable -- set `.typ` / `.door_mask` on the
   returned tile, or write `w.map.tiles[y][x]`.
   `viz_clear` is read at `vision_recalc`, not lazily: pins that
   need an unseen square must recalc after the sight change.
8. **Unfinished-session detection:** if the tree is dirty at
   session start, finish the missing things, note it in HANDOFF,
   and commit before starting new work.
9. **A prose skip is a silent skip.**  The ledger counts `SKIP:` rows
   only, so a docstring that says "X is the standing skip" is invisible
   to `test_skip_markers.py` -- and its REASON can go stale without
   anything noticing (the review-fix round 1 finding: eleven
   `exercise()` sites still said "no attribute-exercise system" six
   days after `core.attrib.exercise` landed, and the token was already
   RETIRED).  Wire the site, or give it a `SKIP:` row whose reason is
   true TODAY.  When you retire a token, grep the sentence it was
   retired for -- the rows move, the prose does not.

## 4. Tooling notes
See TOOLING.md (the field guide) -- read it before the first
tool-heavy action.  In short: no shell; `mypy_check__run_python`
is the edit engine (read_text / assert count==1 / write_text, in
one script); `rust__read_source_lines` for C spans (max 200
context each way); the pytest runner can serve stale bytecode --
commit, then run, and re-run once before debugging a contradiction.
