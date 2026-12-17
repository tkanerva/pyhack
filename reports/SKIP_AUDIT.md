# Skip audit — "skips now reachable" after Wave 82

The port's discipline is that every deferred branch names the machinery
it waits for.  That discipline only pays off if the list is *re-read*
after the machinery lands.  This is that re-read, done with the
doc-debt pass.

**How it was done.** Every `named skip` / `no X` / `no writer yet`
claim in `core/` (≈200 comment sites plus the docstring bullets) was
checked against the tree: does the named machinery exist today?  The
ones that do are *live divergences*; the ones whose reason is stale are
*wrong prose*.  The checks were by hand (grep + reading the named
module); nothing here is asserted from memory of the plan files.

**The permanent half.** `ARCHITECTURE.md` now defines a machine-readable
marker, and `tools/list_skips.py` retrieves it:

    SKIP: <c file> <span> — needs <machinery> — <what is deferred>

```
python tools/list_skips.py             # the table
python tools/list_skips.py --by-need   # grouped by the machinery waited for
python tools/list_skips.py --check     # exit 1 on a malformed marker
```

This pass seeds the ledger with the markers whose `needs` is real
(`swallow`, `poly`, `steed`, `mspeed`, `shop-sellobj`, `shop-shipobj`,
`mon-worn-gear`, …) and records the now-reachable ones below.

---

## 1. Skips that are reachable NOW (the audit's real output)

Ordered by how cheap they are to close.  Each one says what named the
machinery and what has to be threaded in.

| # | site | C span | why it is reachable | work to close |
|---|---|---|---|---|
| 1 | `core/scrolls.py::_seffect_scare_monster` | read.c 1473-1474 | `Monster.mtame` (Wave 68) | **fixed in this pass** — `ct += 1` is now `if not other.mtame: ct += 1` |
| 2 | `core/throw.py::ok_to_throw` | dothrow.c 310 `check_capacity` | `invent.near_capacity` / `EXT_ENCUMBER` (PLAN-INVENT D, Wave 26); `pickup.doloot_core` already uses the pair as C's `check_capacity` | **fixed in Wave 92** -- the `near_capacity(mon) >= EXT_ENCUMBER` gate (the `You_cant` line, after the notake / nohands arms in C's order); the boulder refusal pin re-grounded (C's dothrow 368 runs the gate before throw_obj 371, and a 6000-unit boulder busts EXT_ENCUMBER in C too -- the old "It's too heavy."-via-dothrow pin was a port-only artifact) |
| 3 | `core/monmove.py::mon_would_consume_item` dogfood arm | monmove.c 1044-1047 | `Monster.mtame` (W68), the edog fields (W78-82, now behind `Monster.edog`), `dogmove.dogfood` (W73) | **fixed in Wave 93** -- `world` + `rng` threaded through (the defaults keep the world-free corpse-eater caller shape), C's `has_edog()` / `EDOG->hungrytime <= svm.moves` live, the caller site threads the turn's rng |
| 4 | `core/mthrowu.py::breamm` pet-hunger arm | mthrowu.c 1138-1144 | `Monster.mtame` + `Edog.hungrytime` (`Monster.edog`) | **fixed in Wave 94** -- the `>= 10` gate + `-= 10` ride the Wave-88 `EdogEvent` intent (C's `!isminion` is the port's always-true); the wave also FOUND a bug: the port's `if not utarget: return` early-out sat where C's cooldown block ends, but C's hunger arm is a SIBLING that runs on BOTH target shapes -- the cooldown block is now gated instead |
| 5 | `core/kick.py` encumbrance-clumsy computation | dokick.c 225-248 | `invent.inv_weight` / `weight_cap` (W26) | **fixed in Wave 95** -- `_encumbrance_clumsy` (C's band table verbatim: the 70% gate, the no-damage `return` with its line, the always-TRUE lowest band); `kick_monster` threads the flag (the `rn2(clumsy ? 3 : 4)` modulus, the `(clumsy \|\| !bigmonst)` disjunct, the `"clumsy "` block line) and `kickdmg` the `dmg //= 2` halving; the `martial()` rescue and `passive()` stay named |

None of 2-5 was closed in this pass: each changes a draw budget or a
message and so belongs to a wave with tests and a mutation check, not
to a doc commit.  They are named here so the next wave can take them in
order.

## 2. Stale prose fixed in this pass (the reason named missing machinery)

| file | what was wrong | now |
|---|---|---|
| `core/types.py` `ScrollType` | "the five implemented effects … the rest are STUBs" | 15 of 22 dispatch, the 7 remaining named |
| `core/types.py` `Monster.cknown` | "No writer yet" | writer is `pickup.look_inside` (Wave 37) |
| `core/types.py` `Monster.mtrapseen` | "No writer yet … the m_search_items trap gate never fires" | writers are `traps.mons_see_trap` + `check_traps` (Wave 69) |
| `core/types.py` `Monster.mtame` | "No writer yet … the edog extra stays unported" | writer `tame.tamedog` (W68) + `dog_eat` (W82); the edog fields are listed |
| `core/monmove.py` docstring | "no tameness (mtame is always 0 today) … `dog_eat` is the `_m_consume_obj` stand-in" | the edog half landed (W78-82); the dogfood arm is the reachable one |
| `core/monmove.py` `m_search_items` | "`mtrapseen` … no writer exists yet" | writers landed (W69) |
| `core/monmove.py` covetous head | "the port has no mgoal field" | `Monster.mgoal` exists (W74); no writer yet |
| `core/worn.py` ×4 | "EF_PAY … no shops" / "destroy-armor scroll … no live call site" | the shop landed (W5's 4a-4d) but `mkobj.costly_alteration` is unported; the scroll call site exists (`scrolls._seffect_destroy_armor`) |
| `core/throw.py` ×5 | "§5.3, no shops" | the shop landed; `shk.c`'s `sellobj` / `ship_object` are the unported part |
| `core/mthrowu.py` ×2 | "no shop", "no pets in the demo / no EDOG" | as above; the pet arm is reachable (§1 #4) |
| `core/zap.py` | "no shops today" | `shk.c`'s `pay_for_damage` is the unported part |
| `core/detect.py` `mfind0` | "no `Monster.mtame`" | `mtame` is live; the missing piece is a `y_monnam` namer |
| `core/invent.py` ×2 | "`cknown` … no writer yet" | writer is `pickup.look_inside` (Wave 37) |
| `core/kick.py` | "`monflee` (no pets …)" | the pet state landed; no mimic / alignment record is the live reason |
| `ARCHITECTURE.md` | "the first five scrolls … seventeen STUBs", "Still future work: the mon-vs-mon combat", the whole queue | rebuilt from the tree |
| `PLAN-EXPERIENCE.md` / `PLAN-ARMOR.md` | status headers predate their landings | LANDED status + the deferred list pointed at |

## 3. What this audit did NOT do

- **The corpus is not fully marked yet -- BATCH 1 LANDED (Wave 96),
  BATCH 2 IN PROGRESS (Wave 97: `lock.py` DONE; Wave 98: `invent.py`
  DONE -- 37 markers, docstring-level only, three C files
  (invent.c ×30 / hack.c ×4 / pickup.c ×3), two stale-span
  corrections against C; Wave 99: `dogmove.py` DONE -- 55 new markers
  (34 docstring-level, 21 code-site), spanning dogmove.c ×44 /
  dog.c ×8 / steal.c ×1, every span verified against C).**  The `SKIP:` ledger has
  the markers this pass added (the audited sites) PLUS Wave 96's 38
  new markers across the SMALL modules (`stairs.py`, `tame.py`,
  `types.py`, `rules.py`, `traps.py`, `step.py`, `makemon.py`,
  `mondata.py`, `mkobj.py`, `worn.py`, `track.py`, `mhitu.py`,
  `priest.py`, `teleport.py` -- CHANGES.md Wave 96) PLUS Wave 97's 19
  markers in `lock.py` (the first BIG module -- CHANGES.md Wave 97;
  three of its docstring spans were STALE and corrected against C:
  the resume branch is 380-403 not 405-425, the magic-key arm is
  101-135 not 118-146, doapply()'s other branches are apply.c
  4244-4309 not 4235-4310) PLUS Wave 98's 37 markers in `invent.py`
  (docstring-level only -- the module's deferrals all live in
  docstrings; two corrections caught against C: tool_being_used's
  lamplit / LEASH arm is 4761-4762, and a drafted "addinv fumble
  lottery" claim was dropped -- there is no lottery in addinv_core0,
  the real deferred arms are the quiver merge and the setuqwep tail;
  CHANGES.md Wave 98) PLUS Wave 99's 55 markers in `dogmove.py`
  (the audit's ~15-site estimate grew: the full verification against
  C found deferrals the prose had folded into bullet lists -- the
  `needs` vocabulary grew with hunger-goal, mon-stun, eaten-food-
  tables, quest-artifacts, minions, quests, reflection, kicked-
  location, portal, swallow, conflict, beg (throw-food, growth_tables,
  shop-billing, poly, vision, leash, steed, region reused; the one
  pre-existing marker (types.py's finish_meating, dogmove.c
  1453-1458) re-verified CORRECT against C -- CHANGES.md
  Wave 99) PLUS Wave 100's 73 markers in `mthrowu.py` (61
  docstring-level, 12 code-site; mthrowu.c ×61 / weapon.c ×12 -- the
  ~20-site estimate grew again under full C verification; THREE stale
  prose claims corrected: `mwepgone` (weapon.c 938) and
  `possibly_unwield` (weapon.c 747) are weapon.c functions not "the
  mon.c wave", and `setmnotwielded` is PORTED by the module although
  the deferred list claimed it -- CHANGES.md Wave 100) PLUS Wave 101's
  209 markers in `monmove.py` (184 docstring-level, 25 code-site;
  mon.c ×112 / monmove.c ×76 / muse.c ×10 / trap.c ×4 / dog.c ×3 /
  dogmove.c ×1 / makemon.c ×1 / mondata.c ×1 / vault.c ×1 -- the
  ~20-site estimate grew massively under full C verification; the
  stale prose claims corrected: the can_track "no tracking state"
  note (landed Wave 91), the mfndpos / mmove "monster-occupied square
  is not a candidate" sentences (ALLOW_M / ALLOW_MDISP live since
  Wave 62), the statue / magic-trap / rolling-boulder trap-arm notes
  (the first two are vacuous -- no such TrapType member -- and the
  ROLLING_BOULDER_TRAP arm IS representable and unported), the
  mon_allowflags isshk arm (ported) and the "pet's eating, unported"
  notes (dog_eat landed Wave 82) -- CHANGES.md Wave 101) PLUS Wave 102's
  93 markers in `zap.py` (84 docstring-level, 9 code-site; zap.c ×85 /
  muse.c ×2 / trap.c ×1 / mcastu.c ×1 / priest.c ×1 / timeout.c ×1 /
  music.c ×1 / apply.c ×1 -- the ~15-site estimate grew ~6× under
  full C verification; STALE PROSE CORRECTED: the "no flee AI"
  wording (Monster.mflee / the flee walk exist; monflee itself is the
  unported part) and "no mac" (find_mac is live; the missing piece is
  bhitm's own rnd(20) < 10 + find_mac check for the force bolt), and
  the ubreatheu span is 3031-3036 not 3030-3036 -- CHANGES.md
  Wave 102) PLUS Wave 103's 149 markers in `throw.py` (125
  docstring-level, 24 code-site; dothrow.c ×143 / dungeon.c ×6 -- the
  ~12-site estimate grew ~12× under full C verification; STALE PROSE
  CORRECTED: the "phase F" notes for the breaktest / breakobj
  landing, the splash lines and should_mulch_missile (all three
  PORTED), autoquiver's AKLYS continue (ported), thitmonst's egg /
  pie / venom / potion arms (live with the dex gate) and "hot_pursuit
  is unported" (it is ported in core.shk; the call site's
  in_rooms / u.ushops gate is not wired); 13 span corrections listed
  in CHANGES.md Wave 103) PLUS Wave 104's 308 markers in `kick.py`
  (231 docstring-level, 77 code-site; dokick.c ×308 -- the ~25-site
  estimate grew ~12× under full C verification; FIVE stale spans
  corrected against C: the no_kick guards are 1267-1312 not 940-985,
  the `u.uswallow` head is 1335-1351 not 998-1012, the pit-side kick
  is 1352-1356 not 1013-1016, `wake_nearby` / `u_wipe_engr` are
  1385-1386 not 1046-1047, and the "next five tests" comment is
  1395-1406 not 1050-1090; the stale "no `mmove()`" prose claim was
  corrected -- mmove exists since Wave 61, the `maybe_mnexto` skip
  itself is real and its row's `needs` is `mnexto`; 69 distinct
  `needs` in the module, most new to the ledger; and the wave's own
  lesson: a marker must be ONE physical line -- a wrapped row's note
  is silently truncated at the line break -- CHANGES.md
  Wave 104) PLUS Wave 105's 159 markers in `scrolls.py` (158
  docstring-level, 1 code-site; read.c ×127 / explode.c ×16 / mon.c
  ×7 / do_wear.c ×3 / teleport.c ×2 / wield.c ×2 / dog.c ×1 /
  monmove.c ×1 -- the ~30-site estimate grew ~5× under full C
  verification; ELEVEN stale spans corrected against C: the module
  docstring's seffect_destroy_armor / remove_curse /
  confuse_monster / scare_monster / light / litroom /
  create_monster / earth / taming and recharge spans are all off by
  one line against `nethack_index/symbols/read.json`, monflee is
  monmove.c 461-530, and the fire docstring's "1908" u_at test is
  1902 in this C revision; 45 distinct `needs` in the module, most
  new to the ledger -- CHANGES.md Wave 105) PLUS Wave 106's 81
  markers in `mhitm.py` (all docstring-level; mhitm.c ×76 /
  uhitm.c ×2 / mon.c ×2 / mthrowu.c ×1; 46 distinct `needs`; the
  module docstring's C-span block cited EVERY function one line off
  against `nethack_index/symbols/mhitm.json` -- fourteen corrections
  -- plus ~15 intra-prose drifts re-derived from reading mhitm.c
  whole; CHANGES.md Wave 106).
  The remaining prose is the BIG modules, to be converted
  module by module in later rounds: `shk.py` (the LAST).
  Converting them is mechanical but
  large: done module by module so the diff stays reviewable (the
  audit's own rule -- batches 1 and 2 proved the shape: prose bullet
  -> one `SKIP:` marker line with its C span, verified against the C
  source, gated by `tests/test_skip_markers.py`).  Wave 110 closes the
  BIG-module half of that list (`uhitm.py`; `shk.py` was already
  marked in Wave 107):
- **The corpus is fully marked for the BIG modules as of Wave 110:
  `uhitm.py` DONE (95 markers, all docstring-level; uhitm.c ×95 -- the
  attack-check front end, the 16-row `hmon_hitmon_*` family, the
  42-row `mhitm_ad_*` family, the swallow / steed / knockback / mimic /
  pet heads, the passive-defence pair; 17 distinct `needs`, most new to
  the ledger: caitiff, attack-table, splitting, mdefend, knockback,
  mimic, hero-weapon, weapon-skill).  NO stale spans were found -- the
  module's prose carried no C spans at all (function names only), so
  the wave was pure anchoring; every span came from
  `nethack_index/symbols/uhitm.json` and every STUB docstring plus the
  three subset-ported functions (`known_hitum` / `hmonas` /
  `backstabbable`) now names its own span.  The ledger stands at 1599
  rows, 0 malformed.  What remains of BATCH 3 is the marked modules'
  leftover NON-row prose (`invent` / `kick` / `throw` / `monmove` /
  `zap` / `mthrowu` / `dogmove`), then §3's `--retired` note below.
- **Wave 111 starts the remainder with `dogmove.py` DONE:** its
 leftover prose (the dead-arm bullet, the `max_passive_dmg` /
 `domonnoise` mentions, the file's tail helpers, and six function
 docstrings) became 10 new rows + one stale-span correction
 (`dog_eat` 216-347 -> 217-347) + prose re-anchored to the ledger;
 one row re-anchored at its definition (`domonnoise`: dogmove.c 967
 was the call site, the row now sits at `sounds.c 678-1244 needs
 setvoice`).  The ledger stands at **1609 rows, 0 malformed**.
 Remaining remainder modules: `invent` / `kick` / `throw` / `monmove` /
 `zap` / `mthrowu`.
- **Wave 112 continues with `invent.py` DONE:** its leftover prose
 (the 7 "named skip" mentions, merge_choice's dropped branches, the
 xprname pseudo-letters, splittable's welded arm) became 2 new rows
 (`invent.c 2948-2949 needs containers`, `1666-1667 needs
 welded-weapon`), one row re-anchored at its definition (doprwep's
 menu half out of `display_armor` into `display_wielded`), one
 stale-span correction (`display_pickinv` 3098 -> 3097) and the
 rest re-anchored to existing rows; the ledger stands at **1611
 rows, 0 malformed**.  Remaining remainder modules: `kick` /
 `throw` / `monmove` / `zap` / `mthrowu`.
- **Wave 113 continues with `mthrowu.py` DONE:** its leftover prose
 (the 7 "named skip" mentions plus the prose-only deferrals in
 thitu / m_throw / return_from_mtoss / select_rwep / mon_wield_item)
 became 15 new rows (new tokens `message-gating`, `likes-gems`,
 `loadstone-awareness`), one row re-anchored at its definition
 (the monster-targets row 1001-1076 -> `thrwmm` 968-1012), TEN
 stale spans corrected against the index / C (ohitmon 316 -> 320,
 ucatchgem / u_catch_thrown_obj / hit_bars / hits_bars / linedup's
 blocking_terrain cite / m_lined_up 1398-1402 / select_rwep 533 /
 select_hwep 705 / mon_wield_item 801), and ONE stale prose claim
 corrected (m_throw's hero-branch `stop_occupation` is PORTED, not a
 named skip -- the drafted row was dropped); the ledger stands at
 **1626 rows, 0 malformed**.  Remaining remainder modules: `kick` /
 `throw` / `monmove` / `zap`.
- **Wave 114 continues with `zap.py` DONE:** the survey (all four
 wordings) found the module DENSELY marked already (Wave 102's 93
 rows); the leftover prose anchored to existing rows except ONE new
 row -- `zap.c 4600-4601 needs artifacts` (the `Half_spell_damage`
 halving: C's test IS written in the port, the residue is the missing
 prop; the prose's "no Half_spell_damage conveys it" reworded) -- and
 ONE stale prose claim corrected (monflee's scroll subset IS ported,
 scrolls.py's `monmove.c 461-530` row; the flee is deferred only at
 the `unturn_dead` call site); one stale span corrected
 (`destroy_items` 5978-6111 -> 5979-6111, the prose bullet was off by
 one); `stop_occupation` (C 5004) C-checked PORTED (a clarifying note
 row records it so the next survey does not re-draft).  Remaining
 remainder modules: `kick` / `throw` / `monmove`.
- **Wave 115 continues with `throw.py` DONE:** the survey (all four
 wordings) found the module DENSELY marked already (~150 ledger rows,
 the module docstring's row list + the code-site rows); every leftover
 prose item anchored to an existing row and NO new row survived the
 C-check -- one drafted row died as already-ported (C's
 `throwing_weapon`, dothrow.c 1429-1438, IS `weapon.throwing_weapon`;
 a clarifying function-map bullet records it so the next survey does
 not re-draft).  Stale spans corrected against the index: the
 multishot block is C 163-237 (NOT the "171-260" the function map +
 `_multishot` docstring claimed; the draw is 233, the clamps
 234-237), the volley count line 240-248, the volley loop 250-272,
 `gem_accept` 2366-2440 (the unicorns row said 2490).  One C-check
 confirmed a divergence as exact: throw_gold's first-square probe
 (C 2759-2760) has NO water-wall arm.  Remaining remainder modules:
 `kick` / `monmove`.
- **Wave 116 continues with `kick.py` DONE:** the survey (all four
 wordings) found the module DENSELY marked already (Wave 104's 308
 rows, verified cluster by cluster against the C reads); every
 leftover prose item anchored to an existing row and NO new row
 survived -- one drafted row died as already-ported (C's
 `make_happy_shk` call IS `shk.make_happy_shk`, span cited there).
 ONE stale prose claim corrected: the Simplifications bullet's
 "C's `monkick` is the monster-side twin" points at a function this C
 clone does NOT have (the whole-clone grep is empty) -- the
 monster-side kick lives in the AT_KICK attack type (`mhitu` / `mhitm`
 arms, the AT_KICK rows in `monst_data`).  ONE stale phrasing
 corrected: `kick_monster`'s docstring said "the port's monsters do
 not move on a kick" (reads as an `mmove` absence) -- it is row 110's
 wording (mmove exists since Wave 61; no kick path calls it).  TWO
 undocumented divergences recorded in place (not rows): C's ghitm
 priest arm picks on `mpeaceful` (the port always says the
 contribution line; the SetVoice is already a row) -- noted at both
 the docstring and the code site.  Remaining remainder module:
 `monmove`.
- **Wave 117 continues with `monmove.py` DONE -- BATCH 3 is COMPLETE:
  the survey (all four wordings, plus a `TODO|stand-in|no port
  state|later` sweep) found the module DENSELY marked already (Wave
  101's 209 markers); every leftover prose item anchored to an
  existing row and NO new row survived the C-check.  C verification:
  `could_reach_item` (dogmove.c 1363-1371, read whole) is EXACTLY the
  port's `place.could_reach_item` (the boulder-arm divergence claim
  is true as written), and `m_move` 1716-2077 /
  `m_balks_at_approaching` 1180-1224 match the index exactly.  The
  ledger stands at **1627 rows, 0 malformed** (unchanged).  The
  marking pass is DONE; the next wave goes to the `--retired` mode
  below and then the feature queue.
- **`needs` has no "is this machinery in the tree yet?" oracle — CLOSED
  in Wave 118: `tools/list_skips.py --retired`** cross-checks every
  `needs` token against `LANDED_SYSTEMS`, a conservative hand-curated
  map (15 tokens → 159 candidate rows: shop-billing 44, display 33,
  vision 33, containers 16, level-system 7, shop-resident 7, edog 5,
  pet 3, shopkeeper-catch 3, pets 2, shop 2, engrave 1, experience 1,
  occupation 1, track 1).  The oracle was checked against the tree and
  REJECTS on purpose (they read like a module name but the rows wait for
  a half not in the tree): `polymorph`, `alignment`, `prop-system`
  (core/props.py is the query half only), `beliefs`, `tame` (no row
  uses the token).  The 408-token `needs` vocabulary is pinned in
  `KNOWN_NEED_TOKENS`, and `tests/test_skip_markers.py` pins the ledger
  size (1628 rows, 408 tokens, 0 malformed), the token set and the
  oracle's keys (⊆ known ⊆ used).  A landing wave adds its entry to
  `LANDED_SYSTEMS` alongside deleting the markers it closes.
- **A few stale claims were noted but not touched** because the code
  path was not verified in this pass: ~~`kick.py`'s "the port's
  monsters do not move on a kick (no `mmove()`)"~~ — CORRECTED in
  Wave 104's marking pass (mmove has existed since Wave 61; the
  `maybe_mnexto` skip is real and its row's `needs` is `mnexto`), and
  ~~the `mhitm.py` helper notes that say "no polymorph"~~ — the
  `mhitm.py` half is now ledger ROWS (Wave 106: the poly rows carry
  their C spans -- the mdamagem / mdisplacem stoning heads, the
  vampirshifter arm, the AD_DGST arms); the `mhitu.py` note stays
  open for the small-modules batch.
