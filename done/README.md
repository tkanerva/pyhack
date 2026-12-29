# `done/` — the plans that are finished

The `HANDOFF-*.md` files here are the archived per-wave status / lesson
blocks of the session handoff (HANDOFF.md keeps only the current +
previous wave; the rest is archived here as the waves close -- read
CHANGES.md for the per-wave detail).  `HANDOFF-tooling-addenda-230-255.md`
is the archived sandbox / tooling addenda (Wave 264's compaction of
HANDOFF section 5 item 8).  `HANDOFF-lessons-264.md` is the Wave-264
lesson block (Wave 265's compaction).

**Criterion for landing here:** the plan's *own* delivery scope is in the
tree and tested, and everything the plan still names as open belongs to a
*different* system's plan (a hand-off), not to this plan's own modules.
A plan with an unreached phase, an unpromised test or a stub in its own
`core/*.py` surface stays in the repo root.

Baseline when this folder was made: **1370 tests pass**, `mypy` clean
over 103 files, `flake8` clean.  (After the ring + erosion test suites
below: **1412 tests**, mypy over 105.  After the "genesis residue"
session: **1463 tests**, mypy over 106.  After the drop / wield wave:
**1523 tests**, mypy over 110.  After PLAN-THROW phases 0 and A:
**1555 tests**, mypy over 113.  After PLAN-THROW phase B:
**1570 tests**, mypy over 114.  After the round-3 throw review
(`worn.find_mac` in the to-hit, the arithmetic pinned at its die
boundary): **1573 tests**.  After the round-4 review
(`mkobj.obj_no_longer_held`, the crysknife reversion): **1583 tests**.
After the shared question ladder (Wave 11): **1679 tests**.  After the
search wave (Wave 12): **1713 tests**, mypy over 125 files.  After the
test-fixing session (sixteen core fixes, the ledger in CHANGES.md):
**1724 tests** plus the four known cavern worldgen failures.  After the
worldgen wave (Wave 13, the cavern re-grounded against C -- mkmap.c
246-255, the emptiness pinned rather than accidental): **1729 tests**.
After the kick wave (Wave 14, PLAN-KICK.md phase A -- `#kick`, the
locked-door dead end closed): **1757 tests**.  After the keys wave
(Wave 15, PLAN-KICK.md phase B -- `a` / pick_lock, `core/lock.py`,
the locked door's quiet way past): **1787 tests** (1757 + the 30 in
`tests/test_lock.py`), mypy clean over 128 files -- verified and
committed as c61a394 (the landing session had no shell; the
verification run and the one fidelity fix it found -- the broken-box
refusal's article, C's `ansimpleoname`, lock.c 507-508 -- landed in
the session after).  After the volley (Wave 16, PLAN-THROW.md phase
C): **1794 tests**.  After the quiver (Wave 17, PLAN-THROW.md phase D
-- `f` / `autoquiver` / `find_launcher` / `dofire`, the
`FireCommand` + the `f` / `f<letter>` / `3f` spellings): **1803
tests**, mypy clean over 128 files.  After up-down (Wave 18,
PLAN-THROW.md phase E -- `toss_up` / `hitfloor` / `harmless_missile`
/ `breaktest` / `ceiling` / `surface`, the `rn2(5)` hitsroof draw,
the falling-object damage with the `hard_helmet` cap): **1811
tests**, mypy clean over 128 files.  After breakage (Wave 19,
PLAN-THROW.md phase F -- `breakobj` / `breakmsg` / `hero_breaks` /
`breaks`, `should_mulch_missile`, the `BREAK_EFFECTS` /
`BREAK_MESSAGES` registries, the landing / roof / hit-floor
breakage arms, the `thitmonst` consume arms): **1818 tests**, mypy
clean over 128 files.  After monsters that throw (Wave 20,
PLAN-THROW.md phase G -- `core/mthrowu.py`: `thitu` / `drop_throw` /
`monmulti` / `monshoot` / `m_throw` / `thrwmu` / `select_rwep` /
`mon_wield_item` / `linedup` / the pack helpers, `Monster.weapon_check`,
`mattacku`'s `range2` gate and step's PHASE FOUR call site): **1832
tests**, mypy clean over 130 files.  After the spit (Wave 21,
PLAN-THROW.md phase H item 1 -- `spitmu` / `spitmm`'s hero-target
half, `m_throw`'s blinding-venom + acid arms, `thitu`'s
`damage_type` parameter, `mattacku`'s `AT_SPIT` route): **1836
tests**, mypy clean over 130 files.  After the aklys tether (Wave 22,
PLAN-THROW.md phase H item 3 -- `throw.auto_return` /
`return_throw_to_inv`, `throwit`'s return branch + the tethered range
cap + the ceiling-return arm, `mthrowu.return_from_mtoss` with
`m_throw`'s tethered arms): **1847 tests**, mypy clean over 130
files.  After the cursed / greased slip (Wave 23, PLAN-THROW.md
phase H item 4 -- `throwit`'s 1528-1549 grip roll and `m_throw`'s
622-637 half, both spans ported, not a shared helper): **1855
tests**, mypy clean over 130 files.  After the naming slice (Wave
24, PLAN-INVENT.md phase C -- `core/objnam.py`: `xname` / `doname` /
`obj_typename` / `simple_typename` / `just_an` / `the` /
`corpse_xname` / `cxname` / `singular` / `add_erosion_words` /
`currency`, the demo bargain's `otyp == 0` arm,
`tests/test_objnam.py`'s 19 cases; the message re-routing is the
named remainder): **1874 tests**, mypy clean over 132 files.  After
the message routing (Wave 25, PLAN-INVENT.md phase C item 4 -- each
message site routed through the naming function C actually uses there
(`xname` for pickup / `on_msg`, `singular(xname)` for the "delicious"
line, `food_xname` for "finish eating", the FULL `doname` ONLY for
`off_msg` and the console's xprname listing; the worn tail came off
`doname`; the starting kit marked seen; ≈20 pins re-grounded through
the implicit-uncursed prefix arms): **1874 tests** (the suite count is
unchanged -- the routing re-grounded pins, it added none), mypy clean
over 132 files.  After weight / encumbrance (Wave 26,
PLAN-INVENT.md phase D -- the encumbrance half of `src/hack.c`
4295-4396 in `core/invent.py`: `weight_cap` / `inv_weight` /
`calc_capacity` / `near_capacity` / `max_capacity`, `ENC_STAT`, the
`WT_*` / `MAX_CARR_CAP` constants and the `UNENCUMBERED`..`OVERLOADED`
levels; the status line's burden word; hunger's odd-branch encumbered
burn closed; `tests/test_encumbrance.py`'s 14 cases + the hunger
burn test): **1889 tests**, mypy clean over 133 files.  After the gold
reads (Wave 27, PLAN-INVENT.md phase E -- `findgold` /
`contained_gold` / `hidden_gold` + `Item.cknown`, the `doprgold`
stashed-away tail, `gold_wt`; `tests/test_invent.py`'s 5 cases): **1894
tests**, mypy clean over 133 files.  After the breath substrate
(Wave 28, PLAN-BREATH.md phase 0 -- `Monster.mspec_used` /
`seen_resistance` + the step decrement, the eight `mondata.resists_*`
queries + the seen-resistance writers, `rules.resists` reading
`PerMonst.mresists`, `doors.destroy_door`, `traps.t_at` /
`delfloortrap` / `burn_web`; `tests/test_breath0.py`'s 7 cases):
**1901 tests**, mypy clean over 134 files.  After the dobuzz encoding
and the names (Wave 29, PLAN-BREATH.md phase A -- `ZT_*` / `BZ_*` /
`zaptype`, the three tables `FLASH_TYPES` / `HALLU_BLASTS` /
`BREATH_NAMES`, `rnd_hallublast` / `flash_str` / `breath_name`,
`ZapEffect` += ACID / POISON_GAS / DISINTEGRATE; `tests/test_breatha.py`'s
8 cases): **1909 tests**, mypy clean over 135 files.  After the beam
walk (Wave 30, PLAN-BREATH.md phase B -- `dobuzz` part 1: `zap_hit`
(4718-4734) with `worn.ac_value` / `find_mac`, the real per-square walk
(the `rn1(7,7)` range, the STONE / off-map stop WITHOUT the bounce, the
first-monster `zap_hit` + `range -= 2` carry-through, the miss line, the
hero square's phase-C stub), `zap()` as the wrapper, `use_wand` splitting
on the objects table's `oc_dir` (five RAY wands on `dobuzz`, five
IMMEDIATE on the reduced walk), `ZAP_EFFECTS` as producers with
`use_wand` / `cast_spell` ending in `process_events`; the five
`test_zap.py` + four `test_spells.py` + one `test_experience.py`
sequences migrated per draw position, the first-monster-stop pin
re-grounded as C's carry-through; `tests/test_breathb.py`'s 8 cases):
**1919 tests**, mypy clean over 136 files.  After the hero victim
(Wave 31, PLAN-BREATH.md phase C -- `dobuzz` part 2: `zhitu`
(4414-4605) through `props.has_property` with the disintegration order
shield → suit (+ cloak) → death (NOT the scroll's order) and the
`Half_spell_damage` wand/spell-only halving, and the COMPLETE hero
square `_buzz_hero` (4971-5006: the `zap_hit(worn.uac(hero), 0)` roll,
the hit / miss lines with the Blind tingle arm, the `Prop.REFLECTING`
reversal the walk continues through, the `monstseesu(M_SEEN_REFL)`
bookkeeping); `tests/test_breathc.py`'s 17 cases):
**1936 tests**, mypy clean over 137 files.  After the terrain and
the bounce (Wave 32, PLAN-BREATH.md phase D -- `dobuzz` part 3:
`bounce_dir` (4677-4715), the `make_bounce` block (5012-5037, the
10/20/75 chances and the "The <flash> bounces!" line behind C's extra
--range), `zap_over_floor` (5154-5511) as the `TERRAIN_ZAPS` table --
the burning web, the secret-door reveal, the closed-door destruction
table via `doors.destroy_door` (whose annotation was corrected to
`DamageType`), the rangemod the walk applies (`-1000` = stop),
`LevelFlags.in_mines` for the 1/20 arm; `tests/test_breathd.py`'s 13
cases, the `test_spells.py` stone pin re-grounded as C's bounce-back):
**1949 tests**, mypy clean over 138 files.  After the breath (Wave 33,
PLAN-BREATH.md phase E -- `breamm` / `breamu` (the `m_lined_up` →
`mcan` cough → the seen-resistance short-circuit → `!mspec_used and
rn2(3)` → `dobuzz(BZ_M_BREATH(...))` → the cooldown; the beam's events
through `process_events` INSIDE `breamm`), `mattacku`'s `AT_BREA`
route, the `step` PHASE FOUR ranged-attack arm, the monster-victim
`DISINTEGRATE` registry arm (`_zap_disintegrate`); `tests/test_breathe.py`'s
10 cases, the `test_breatha.py` registry pin re-grounded):
**1959 tests**, mypy clean over 139 files.  After the paperwork
(Wave 34, PLAN-BREATH.md phase F -- the `zap.py` docstring's
three-traversals header + the owned Simplifications list,
`ARCHITECTURE.md`'s `dobuzz` rows + the carry-through bullet, the
`CHANGES.md` Wave 34 entry with the five decisions, `PLAN-THROW.md`'s
resolved cross-references; NO code change):
**1959 tests**, mypy clean over 139 files.  After pickup phase A
(Wave 35, PLAN-PICKUP.md phase A -- `pickup(0\|1)`, the ',' whole-pile
walk, `pick_obj` / the `observe_object` discovery through the choke
point, `PickupCommand(all=False)` + the ',' key in both front-ends;
`tests/test_pickup_all.py`'s 7 cases):
**1966 tests**, mypy clean over 140 files.  After pickup phase B
(Wave 36, PLAN-PICKUP.md phase B -- `carry_count` / `lift_object` /
`encumber_msg` / `gold_capacity` / `inv_cnt` / `carrying`, the
partial-stack split in `_pick_one`, the per-turn `encumber_msg` hook
in `step`, `World.hero_encumbrance` (C's `go.oldcap`);
`tests/test_pickup_capacity.py`'s 17 cases, the shop coin fixture
re-grounded with the pile's `owt`):
**1983 tests**, mypy clean over 141 files.  After the containers
(Wave 37, PLAN-PICKUP.md phase C -- the container group in
`core/pickup.py`: `delta_cwt` / `container_at` / `able_to_loot` /
`u_handsy` + `freehand` / `stash_ok`, the two movers `in_container`
(PUT IN) / `out_container` (TAKE OUT), `use_container` collapsed to
c's three answers (decision 5), `look_inside` -- the `cknown` writer
-- and `carry_count`'s container arm; `ContainerCommand` + the `step`
arm + the console's `l` key + the web's `#loot`;
`tests/test_pickup_containers.py`'s 15 cases):
**1998 tests**, mypy clean over 142 files.  After `#loot`
(Wave 38, PLAN-PICKUP.md phase D -- `doloot` / `doloot_core` (C
2181-2353: the `check_capacity` refusal, the nohands gate, the
`able_to_loot` reach gate on the direction's square, the 2339 /
2348-2351 refusals) + `do_loot_cont` (2091-2166: the locked ladder's
two `lknown` shapes read through `cknown`, the bag-of-tricks bite
through `apply_damage` + the makeknown discovery); the `step` arm
routes the floor direction through `doloot`, the invented "You see no
container here." line deleted per the fidelity rule;
`tests/test_pickup_loot.py`'s 14 cases):
**2012 tests**, mypy clean over 143 files.  After `look_here`
(Wave 39, PLAN-PICKUP.md phase E -- `look_here` (invent.c 4149-4367:
the pile-limit skip, the trap head, the blind feel line, the
no-object / single-object / listing arms), `dolook` (the `:` command,
obj_cnt 0 = the whole pile), `check_here` (pickup.c 429-456),
`read_engr` (engrave.c 319-406) and `describe_decor`'s item-3 subset;
`LookCommand` + the console's and the web's `:` keys + the `step` arm
(ECMD_OK, no turn) + the `_do_move` hook (decision 8 -- the audit
found no existing test walking onto a floor item's square);
`tests/test_pickup_look.py`'s 20 cases, the hook mutation-checked):
**2032 tests**, mypy clean over 144 files.  After autopickup
(Wave 40, PLAN-PICKUP.md phase F -- the plan is COMPLETE: the
autopickup group in `core/pickup.py` -- `autopick_testobj` (C 929-965:
the costly_spot gate with C's calc_costly once-per-walk discipline, the
`pickup_types` class-glyph match), `autopick` (C 974-1003, the two
walks collapsed into one snapshot pass) and `after_hero_move` (C's
spoteffects → `pickup(1)` half, hack.c 3381 + the
`check_here(n_picked > 0)` tail); `World.autopickup` /
`World.pickup_types` (C's flags.pickup / pickup_types); the hook is
now C's own shape in BOTH `step._do_move` and `stairs.goto_level` (C
do.c 2003); the " (except gold)" knapsack suffix (1753-1756, phase
B's named skip) landed with `_nxt_gold_on_floor`;
`tests/test_pickup_autopick.py`'s 15 cases, the selection gate
mutation-checked; one fixture re-grounded -- test_stairs.py's armor
fixture carries its real oclass, because C's `strchr(otypes, '\0')`
matches the oclass-0 placeholder's glyph):
**2047 tests**, mypy clean over 145 files.  After the display menu
half (Wave 41, PLAN-INVENT.md phase F -- the plan's phases A-F are
now COMPLETE: `core/invent.py`'s `prinv` (C 2915-2931, the
" (N in total)." partial-stack tail), `tool_being_used` (C 4749-4763),
the in-use listings `display_wielded` / `display_armor` /
`display_rings` / `display_amulet` / `display_tools` (C's doprwep /
doprarm / doprring / dopramulet / doprtool), the tallies
`count_buc` / `tally_bucx` (the `BucTally` NamedTuple) /
`count_contents` / `collect_obj_classes`, and `dotypeinv` as the CORE
half of decision 7's split -- `TypePick`, the BUC letters through
this_type_only's filter; `Item.bknown` + `W_SADDLE` are the new
model fields; the console's capital `I` keeps its case (C's own
inventtype binding, cmd.c 1748 -- the old fold onto `i` re-grounded)
and answers C's yn_function ladder over the collected vocabulary, a
BUC letter listing through the prinv form; the web's `I` gets C's ESC
answer; `tests/test_invent.py` +12, `tests/test_console.py` +2, the
BUC arm mutation-checked):
**2061 tests**, mypy clean over 145 files.  After the selection
group (Wave 42, PLAN-INVENT.md phase G -- `core/invent.py`'s
`select` (C 2002-2088, getobj's CORE half: the letter lookup's two
retry lines, the obj_ok rejection through `silly_thing`, the gold
arm, the throw-only count rules, the `split_otmp` split), the
filter vocabulary (`any_obj_ok`, `silly_thing` (the Amulet arm --
the OBSOLETE_HANDLING block is `#ifdef`'d off in C),
`count_unpaid` / `ckunpaid`, the `MenuClasses` frozen filter set +
`parse_menu_classes`, `allow_category` (pickup.c 523-592, the coin
special case + the goldX coin arm), `ckvalidcat`,
`is_worn_by_type`, `this_type_only` (3839-3869),
`have_nothing_to`), and the multi-item surface (`class_letters`
(2233-2258), `ggetobj`'s answer parse (2297-2349) and `select_many`
-- ggetobj + askchain (2376-2541) as the PURE half: the
`(Item, count)` pairs for the caller's snapshot, C's tail lines
"That was all." / "No applicable objects."; `tests/test_invent.py`
+14, the `splittable` gate mutation-checked):
**2075 tests**, mypy clean over 145 files.  After the detect.c
remainder (Wave 43, PLAN-KICK.md phase C -- the plan is COMPLETE:
`core/detect.py`'s `findit` (C 1791-1898: the radius-8
`do_clear_area` sweep -- C's BOLT_LIM is hack.h 48's 8, NOT the
weapon's -- and the "You reveal ...!" message ladder verbatim) with
`_findone` (C 1639-1726), `mfind0` (C 1965-2013) and `autosearch`
(the `has_property(Prop.SEARCHING)` + `LevelFlags.noautosearch` gate
over `dosearch0(1)`, hooked in `core.step` at C's allmain.c 343
position); `dosearch0` grew C's `aflag` with the `mfres > 0` early
return; the state: `Monster.mundetected` + `step.restrap` (the ROOM
arm of C mon.c 4670-4702, the only writer) + the monster loop's
is_hider gate (mon.c 1291-1299); `tests/test_detect_find.py`'s 37
cases + one re-ground in `test_detect.py`, the early return
mutation-checked): **2109 tests**, mypy clean over 146 files.
After the gold throw (Wave 44, PLAN-THROW.md phase H item 2 -- the
plan is COMPLETE: `core/throw.py`'s `throw_gold` (dothrow.c
2713-2789: the whole COIN_CLASS pile as ONE object, the zero-
direction refusal with the unsplitobj merge-back, the dz arms with
C's literal "gold" lines, the no-clamp range, the first-square
probe with no water-wall arm, the bhit flight + the monster hand-off)
and `core/kick.py`'s `ghitm` (dokick.c 294-407: the three gates --
the forced wake + draw-free miss, the stuck harmless hit, the catch --
and the verbalize ladder: the shopkeeper / priest / mercenary arms);
the `throw_obj` branch (C 104-116) with the quiver exception;
`tests/test_throw_gold.py`'s 20 cases, the quiver exception
mutation-checked):
**2129 tests**, mypy clean over 147 files.)

| plan | landed as | tests |
|---|---|---|
| `PLAN-MKLEV.md` | `core/mklev.py`, `core/mkroom.py`, `core/mkmap.py`, `core/doors.py`, `new_world(generator=…)` -- and the worldgen wave's re-grounding: a cavern holds no rooms and is not stocked room by room (C: join_map_cleanup, mkmap.c 246-255; stocking is PLAN-SPLEV's `des` work), so the worldgen tests' rooms / monsters / demo-kit assertions are mklev's and the cavern's emptiness is pinned | `test_mklev.py`, `test_mkroom.py`, `test_mkmap.py`, `test_worldgen_generators.py` (incl. `test_a_bare_cavern_holds_no_room_records`) |
| `PLAN-SPECIAL-ROOMS.md` | phases 0-5: `core/priest.py`, `core/engrave.py`, `core/shk.py`, `core/shknam_data.py`, `core.mkroom` (temple / zoo / swamp / shop pick / vault), `core.mklev` (vault + `makevtele`) | `test_priest.py`, `test_zoo.py`, `test_swamp.py`, `test_engrave.py`, `test_shop.py`, `test_vault.py` |
| `PLAN-EXPERIENCE.md` | `core/experience.py` + the `Monster` XP fields + the `apply_damage` kill hook + the status line | `test_experience.py` |
| `PLAN-DROP.md` | `core/drop.py` (the drop family, phases A+B) + `core/wield.py` (the weapon slots, phases C+D+E) + the `W_WEP` refactor (`Monster.wielded` deleted; `items.wielded_of`, the `worldgen` kit, the enchant-weapon destroy, `invent`'s `delobj` / `worn_suffix` / `is_inuse`, `setworn`'s silent twoweap clear) + the `'A'` take-off-all in `core/worn.py` (phase F) + the empty `FLOOR_EFFECTS` registry (phase G) + the case-sensitive keymap (decision 4) | `test_drop.py` (18), `test_wield.py` (29), `test_worn.py` (the phase F suite), `test_console.py` (the keymap table) |

Named skips that are **not** residue: the `src/vault.c` guard and
`mk_knox_portal` (PLAN-SPECIAL-ROOMS.md), the themed-room Lua hook
(PLAN-SPLEV.md), the `mktrap` type table / `makeniche` treasure
(PLAN-MAKEMON.md §5-G, PLAN-MKOBJ.md phase G).

---

# What is still open (the 12 plans left in the repo root)

| **PLAN-APPLY.md** | **phase 0 LANDED (Wave 277) — the serial substrate gate** (`core/apply.py`'s `doapply` skeleton: the verified head (apply.c 4220-4225: `nohands` + silent `check_capacity`), the lock-tool branch live through `core.lock.pick_lock`, every other class a named SKIP row; `You.digging` (C's `svc.context.digging`, context.h 31-37 — the plan's `u.utool` / `World.digting` names do not exist in C); `is_pick_axe` (`is_pick \|\| is_axe`, apply.c 4413) wired into `core/dogmove`'s keep arm; eight new ledger tokens: `tin-can-opener`, `camera`, `bless-removal`, `horn-of-plenty`, `light`, `bell`, `stones`, `detect`; 10 pins in `tests/test_apply0_skeleton.py`; suite 5243 passed / 64 skipped, ledger 1699 rows / 421 tokens) | phases A/B (lane B: `core/dig.py` — `dig` / `dig_check` / `dighole`, then `use_pick_axe` / `use_pick_axe2`), C (lane A: the dig tails), D (lane A: tin opener + lighting), E (lane A: the rest of `doapply`), F (lane B, last: the closure sweep — monmove ×5, traps ×2, muse, mthrowu, dogmove) run in parallel per PLAN-APPLY §7 from the phase-0 merge; the `core/lock.py:82` `apply-branches` row stays open until phase E |

## The open-plan table

Ordered by "how much of it is already there". Each row names the concrete
residue, verified against the code, not just against the plan headers
(several headers are stale — PLAN-ARMOR.md and PLAN-INVENT.md understate
themselves, PLAN-EXPERIENCE.md's did, HUNGER's §5 predates the
occupation port).

| plan | state | what is actually left |
|---|---|---|
| **PLAN-INVENT.md** | **phases A-G landed** (the pack's single writer, stable letters, the stacking group; the display half — `core/invent.py`'s `xprname` / `display_inventory` / `display_in_use` / `doprgold`, then **the menu half, Wave 41**: `prinv`, `tool_being_used`, the in-use listings `display_wielded` / `display_armor` / `display_rings` / `display_amulet` / `display_tools`, the tallies `count_buc` / `tally_bucx` / `count_contents` / `collect_obj_classes` and `dotypeinv`'s core half, `Item.bknown` + `W_SADDLE`, the capital `I` keeping its case; **the selection group, Wave 42 (phase G)**: `select` (getobj's core half — the retry lines, the gold arm, the throw count rules, the split), the filter vocabulary (`any_obj_ok` / `silly_thing` / `count_unpaid` / `ckunpaid` / `MenuClasses` + `parse_menu_classes` / `allow_category` / `ckvalidcat` / `is_worn_by_type` / `this_type_only` / `have_nothing_to`) and `class_letters` / `ggetobj` / `select_many` (the multi-item walk as the pure half); **phase C in full** — the module (`core/objnam.py` — `xname` / `doname` / `obj_typename` / `just_an` / `the` / `corpse_xname` / `singular` / `add_erosion_words` / `currency`, `tests/test_objnam.py`) and the message re-routing (Wave 25); **phase D** (Wave 26: the weight / encumbrance group, `tests/test_encumbrance.py`); **phase E's gold reads** (Wave 27: `findgold` / `contained_gold` / `hidden_gold` + `Item.cknown`, the `doprgold` stashed-away tail, `gold_wt`; the two STUBs stay named skips) | **C**'s only remainder is the full 30-otyp exit table (a coverage nicety); **D**'s only remainder is the small predicates (`carrying` / `o_on` / … — a caller pulls each in); **E**'s remainder is the leprechaun robbery and the `cknown` writers; **F** is COMPLETE except the menu half of `display_pickinv` (selecting an entry) and the unpaid / billx arms (PLAN-SPECIAL-ROOMS); **G** is LANDED except `loot_classify` / `inuse_classify` / `loot_xname` (the loot menus are the decision-5 collapse — they land with a monster-pack wave); then **H** `#adjust` (deferred by the plan) |
| **PLAN-MKOBJ.md** | phases A-E in substance (`core/mkobj.py`), plus `splitobj` / `unsplitobj` and the container merge rules; the fire-trap regression test is `tests/test_erosion.py::test_fire_trap_erodes_the_worn_armour` | `mkobj_erosions` / `may_generate_eroded` are WHOLE (Wave 148 — both counter arms, the greasing roll, C's gate with its one `move-counter` skip), phase G's residue (the bonus item, the chest `!rn2(nroom*5/2)`, the graffiti — `make_engr_at` now exists) |
| **PLAN-MAKEMON.md** | phases A-E landed in full (383-row table, the funnel, `mkclass`, `newmonhp`, `peace_minded`, `mongets`, the `initweap` / `initthrow` / `initinv` species kits, and the last piece **`m_dowear`** — Wave 147, so the kit is WORN); **F** landed with Waves 145-146 (`grow_up` + the growth tables, `initgrp` + the funnel's group gate, `clone_mon`, `unmakemon`, `create_critters`); the muse.c item pickers (`core.muse` — `rnd_offensive_item` / `rnd_defensive_item` / `rnd_misc_item`, the m_initweap / m_initinv tails) landed with Wave 148 | `set_mimic_sym`, **G**'s trap-type table + `mktrap_victim` + the special-room fillers |
| **PLAN-ARMOR.md** | phases 1-4 landed and tested — phase 4's suite is `tests/test_erosion.py` (16 tests), which also caught the missing `Item.oerodeproof`; **the `can_wear` form checks landed with the polymorph wave's phase E** (Wave 133 -- the whole-form verysmall / nohands gate + the horn / slithy / centaur arms, do_wear.c 2037-2041 / 2075-2081 / 2107-2118; the foot-trap boots arm + the cantweararm body check + the Glib / welded arms stay named skips) | the per-type `<Type>_on()` / `<Type>_off()` side effects, still `NotImplementedError` in `core/worn.py` — `core/props.py` is the *query* half only; `stop_donning` (PLAN-ARMOR.md decisions 4/7) |
| **PLAN-HUNGER.md** | the eat.c core is in (`core/hunger.py`: ticker, `uhs` machine, faint, choke, the multi-turn meal via `core/occupation.py`); the **encumbrance** decrement in `gethungry` landed with PLAN-INVENT D (Wave 26 — eat.c 3202-3203, the odd-branch burn); **polyself nutrition landed with the polymorph wave** (`core/polymorph.newman`, `uhunger = rn1(500,500)`) | the `ATEMP` base/temp ability split (WEAK's −1 STR), the "concentration falters" cast gate, tins, corpses / eggs, the polymorphic `is_edible` branches (PLAN-POLYMORPH §5's named skip), potion / fountain nutrition, the purple-worm swallow |
| **PLAN-RING.md** | phases 1, 2, 3 (regen + teleport) and 5 landed; discovery is real; phase 6's spec is in the tree as `tests/test_rings.py` (26 tests); **the per-turn POLYMORPH ring landed with the polymorph wave** (`core/rings.tick_rings`, allmain.c 326-339 -- pinned in `tests/test_polymorph.py`) | the active effects (levitation, stealth, invisibility / see-invisible, warning, the hunger drain, conflict, accuracy / damage), ring **generation** in `mksobj`, the `ring_name` UI wiring |
| **PLAN-POLYMORPH.md** | **phases A-D landed + phase E's core** (the recovery commit `eab166c`: `core/polymorph.py` -- is_polymorphed / can_polymorph / set_uasmon / pick_random_form / polymon / polyman / rehumanize / break_armor / drop_weapon_poly / polyself / newman / newcham / tick_polymorph; the `rules.apply_damage` form-death arm; the `mhitu` rehumanized round-end signal; the potions / zap POLYMORPH re-routes; the `step` timer hook; the `You.polymorph_timer` / `You.rehumanized` tripwires; `tests/test_polymorph.py`, 30 cases.  This session: phase D's last two callers -- the POLY trap (`TrapType.POLY_TRAP` + `traps._poly_trap_effect`, trap.c 2456-2528's hero / monster arms) and the RIN_POLYMORPH ring tick (`rings.tick_rings`, allmain.c 326-339); 4 new pins, suite 2865 -> 2869.  Wave 133: phase E item 1 -- the `worn.can_wear` form checks (the whole-form verysmall / nohands gate + the horn / slithy / centaur arms, do_wear.c 2037-2041 / 2075-2081 / 2107-2118; the Upolyd gate deliberately unported -- the divergence is recorded); 5 new pins, suite 2869 -> 2874.  Wave 134: the polymorph kick-attack loop -- `kick._poly_kick_monster` (dokick.c 183-223, the form's AT_KICK attacks replace the encumbrance half; the kick command's first generator producer through `rules.run_effects`; the `dokick.c 183-223` ledger row CLOSED); 7 new pins, suite 2874 -> 2881.  Wave 135: the death ray's form immunity -- `zhitu`'s nonliving / is_demon arm (zap.c 4507-4510 -- the form row answers C's `Upolyd &&` gate; the `zap.c 4507-4510` ledger row CLOSED; the seen-res observable lesson: an event-list assert on a silent intent is MASKED twice over -- the observer's `seen_resistance` bit is the observable); 2 new pins, suite 2881 -> 2883.  Wave 136: the genocide scroll's Unchanging exemption -- `do_genocide`'s 2929-2931 arm (the self-genocide kill gated by `props.has_property(Prop.UNCHANGING)` -- C's `Unchanging &&` conjunct unported as a flag; the `read.c 2929-2931` ledger row CLOSED); 2 new pins, suite 2883 -> 2885.  Wave 137: the m_consume_obj polyfood / slimer newcham arm (mon.c 1420-1431 -- the `_polyfood` predicate (the port's AD_POLY approximation: exactly ONE AD_POLY row, the genetic engineer) + the `can_polymorph`-gated newcham call; `polymorph.newcham` gained C's `mntmp` / NC_SHOW_MSG parameters, the trap / wand callers pass `show_msg=True`; the slimer disjunct is table-dead -- the food rows carry no otyp; the `mon.c 1421` + `mon.c 1427-1431` rows CLOSED (five ledger rows: the duplicate docstring pairs); 3 new pins, suite 2885 -> 2888.  Wave 138: the monmove / meatobj polymorph re-read arms -- `meatobj` / `meatcorpse` return C's res == 2 early exit when the devour CHAMs the eater (mon.c 1636-1638 / 1717-1718 -- the two Wave-137 cham pins re-grounded 1 -> 2); m_move's monmove.c 1745 ptr re-read after mintrap CLOSED as a VERIFIED-NO-OP (the port reads `mon.mdata` live); six ledger rows closed (1665 -> 1659); 1 new pin, suite 2888 -> 2889.  Wave 139: the dogfood polyfood MANFOOD arm (dog.c 1076-1079 -- a mtame > 1 non-starving pet CONSIDERS a polyfood corpse; the cham lands through the Wave-137 `_m_consume_obj` delegate; the `dog.c 1076-1079` rows CLOSED (1659 -> 1657); 3 new pins incl. the strengthened in-sight cham pin, suite 2889 -> 2892.  Wave 140: m_lined_up's Upolyd-concealment arm -- mthrowu.c 1385-1389 (a polymorphed hero is NOT lined up on an rn2(25) roll; `m_lined_up` gained an optional `rng`; the u.uundetected / U_AP_TYPE disjuncts stay behind the new `hero-disguise` token; the `mthrowu.c 1385-1389 -- needs poly` rows CLOSED (1657 rows unchanged, tokens 422 -> 423); 2 new pins incl. the strengthened wielded-goblin thrwmu pin, suite 2892 -> 2894.  Wave 141: weight_cap's Upolyd arms -- hack.c 4313-4323 (the nymph / cwt / size scaling behind `rules.is_polymorphed` + the form row's `mlet` / `cwt` / `msize`; the `hack.c 4313-4323 -- needs poly` rows CLOSED (1657 -> 1655, tokens unchanged); C 4319-4322's strong-human-weight ELSE arm is table-unreachable -- named; one re-ground: the rock-thrower boulder pin's hand-set ettin `mdata` IS the Upolyd read, so its cap is 762 not 650; 3 new pins, suite 2894 -> 2897.  Wave 142: the dogmove vampshifter rows CLOSED as NAMED DIVERGENCES -- dogmove.c 811-820 / dog.c 1093-1096 (the `is_vampshifter` arms are unreachable by design: the per-monster `cham` field, monst.h 228-230, is not in the port's table and no pet cham's into a vampirshifter's weak form; comments-only, ledger 1655 -> 1652, tokens unchanged); the verify gate also found the dogmove rows were NOT the last `poly` rows (fourteen `poly` + eight `polymorph` rows still live, waiting for the `cham` / rock / hero-catch / gremlin machinery -- neither token enters `LANDED_SYSTEMS` until its LAST row closes); suite stays 2897 green.  Wave 143: the anger bookkeeping LANDED -- `core/monmove.py`'s `setmangry` (mon.c 4274-4327: the Elbereth hypocrisy head, the unconditional STRAT_WAITMASK clear, the peaceful flip with the mtame early-out, the message tail) + `peacefuls_respond` (mon.c 4171-4266: the bystander walk -- the gasp die, the mlevel flee arm, the same-species arm, the bystander flip) + the timed `monflee` (monmove.c 461-530: the fleetime accumulation + the 127 cap + mon_track_clear); the standing `needs setmangry` / `needs anger` rows stay NAMED until the wiring wave calls them (ledger 1652 -> 1661, tokens 423 -> 424 -- the new `mondata-big-little` token; the quest rows reuse the standing `quests` token); 19 new pins, suite 2897 -> 2912; the mutation check's see-gate pin needed the wall-column fixture (a bare fixture always answers "in sight").  Wave 144: the anger WIRING LANDED -- `setmangry`'s C 4325-4326 tail (`peacefuls_respond` under the always-FALSE mon_moving filter when a die is on hand) + the call sites (kick 152 / ghitm 301+317-318, mthrowu 491-492, tame's maybe_tame cursed arm + the -1 arm LIVE through the `(res, events)` tuple, traps' madeby_u arm behind the new `Trap.madeby_u` field, region's heros_fault-always-TRUE arm); the last `anger` x8 + `setmangry` x2 rows CLOSED (ledger 1661 -> 1650), BOTH tokens entered `LANDED_SYSTEMS` + left `KNOWN_NEED_TOKENS` (tokens 424 -> 422; the two scrolls.py explode rows re-tokened to `engulf` / `wake-nearby` -- the plan's site list was incomplete, the grep ruled); `test_the_oracle_map_is_sound` corrected for the retired-token shape; 4 new pins + 3 re-grounded, suite 2912 -> 2917; the wave's hard debug: the pytest runner served stale BYTECODE (the disassembly probe is the definitive check -- §4's lesson) | phase E's leftovers, tracked in HANDOFF §5: the remaining per-module Upolyd arms (the `poly_when_stoned` rows etc.) + the remaining "no polymorph" docstring closures (each lands as its caller needs it -- the plan's §4 item 10 rule), the `#monster` abilities / the controlled path / the dragon-armor merge (§8's hand-offs) |
| **PLAN-PICKUP.md** | **ALL PHASES LANDED (Waves 35-40)** (`core/pickup.py`: `pickup(0\|1)` -- the 'g' topmost and the ',' whole-pile walk with the §6 snapshot trap, `pick_obj` / the `addinv` handoff, the `observe_object` discovery as a `DiscoveryEvent` through `rules.apply_discovery` applied before the line, `PickupCommand(all=False)` + the ',' key in both front-ends; the capacity group -- `carry_count` (the max_capacity projection, the GOLD_WT correction, the GOLD_CAPACITY closed form, the four message shapes), `lift_object` (the loadstone / boulder override, the 52-letter knapsack limit, the encumbrance warning), `encumber_msg` against `World.hero_encumbrance` (C's `go.oldcap`) hooked per-turn in `step`, `inv_cnt` / `carrying`, the partial-stack split in `_pick_one`; the container group -- `delta_cwt` / `container_at` / `able_to_loot` / `u_handsy` + `freehand` / `stash_ok`, the movers `in_container` (PUT IN) / `out_container` (TAKE OUT), `use_container` collapsed to C's three answers (decision 5), `look_inside` (the `cknown` writer), `carry_count`'s container arm; the `#loot` group -- `doloot` / `doloot_core` (the check_capacity / nohands / reach gates, the 2339 + 2348-2351 refusals) + `do_loot_cont` (the locked ladder's two `lknown` shapes through `cknown`, the bag-of-tricks bite), `ContainerCommand` + the `step` arm (the floor direction rides `doloot`) + the console's `l` key + the web's `#loot`; the look_here group -- `look_here` / `dolook` / `check_here` / `read_engr` / `describe_decor`'s subset, `LookCommand` + the `:` keys + the no-turn `step` arm + the `_do_move` hook (decision 8); the autopickup group -- `autopick_testobj` / `autopick` / `after_hero_move` (the pickup(1) half of the move hook AND the stair landing, C do.c 2003), `World.autopickup` / `pickup_types`, the " (except gold)" knapsack suffix; `tests/test_pickup_all.py` 7 cases + `tests/test_pickup_capacity.py` 17 cases + `tests/test_pickup_containers.py` 15 cases + `tests/test_pickup_loot.py` 14 cases + `tests/test_pickup_look.py` 20 cases + `tests/test_pickup_autopick.py` 15 cases) | nothing — the plan is complete; the menu selection (`query_objlist` / `loot_classify` / `simple_look` / `n_or_more`) waits for PLAN-INVENT phase G, `loot_mon` for a monster-pack wave, `#tip` and the hazards are the §5 divergences |
| **PLAN-SEARCH.md** | the command is in (`core/detect.py`: `dosearch` / `dosearch0` / `find_trap`, the `SearchCommand`, the `s` key in both front-ends, the depth bump to `DEFAULT_DEPTH` 20 + `--depth N`, `tests/test_detect.py`'s 29 cases); **the rest landed with PLAN-KICK phase C (Wave 43)**: `findit()` / `mfind0()` / `autosearch` + the `aflag` parameter (see the PLAN-KICK row) | the only residue is §5 item 4 -- **monster searching** (`m_search_items`, `monmove.c`: monsters finding the hero's items, independent of this command) -- and the wand-of-secret-door-detection CALLER of `findit` (the function is ported; no wands of that type are in the kit) |
| **PLAN-THROW.md** | **ALL PHASES LANDED (0, A-H)** (`core/bhit.py`, the reduced `bhit`; `core/throw.py`, the hero's `t` and `f` — `dothrow.c`'s single-shot path (phase B), the volley (phase C: `_multishot`, the count line, the volley loop with the projected-hp abort, `endmultishot`, the `shot`/`shots` value through the miss line), the quiver (phase D: `autoquiver`, `find_launcher`, `dofire` — the fireassist arms out with the command queue, §3.14), up-down (phase E: `toss_up` / `hitfloor` / `harmless_missile` / `breaktest` / `ceiling` / `surface`, the `rn2(5)` hitsroof draw, the falling-object damage with the `hard_helmet` cap; `worn.hard_helmet` / `is_metallic`) and breakage (phase F: `breakobj` / `breakmsg` / `hero_breaks` / `breaks`, `should_mulch_missile`, the `BREAK_EFFECTS` / `BREAK_MESSAGES` registries, the landing / roof / hit-floor breakage arms, the `thitmonst` consume arms — the potion / camera / pyrolisk contents named for their owning waves); the `ThrowCommand` (+ `shotlimit`) + the `t` → `#talk` keymap commit + the console's `3t` prefix; the `FireCommand` + the console's `f` / `f<letter>` / `3f` spellings + the shared `f` question in `ui/prompts.py`; `weapon.throwing_weapon`; `invent.mshot_xname`; `hero.mdata = MONS[PM_HUMAN]`; the `owt` stamp in `worldgen`; `conftest.equip`; the `weapon_check` constants renumbered to C's values; the `wake` / `unstick` / `blind` status effects in `rules`; the spit (phase H item 1: `spitmu` / `spitmm`, `m_throw`'s venom arms, `thitu`'s `damage_type`, `mattacku`'s `AT_SPIT` route); the aklys tether (phase H item 3: `throw.auto_return` / `return_throw_to_inv`, `throwit`'s return branch + the tethered range cap + the ceiling-return arm, `mthrowu.return_from_mtoss` with `m_throw`'s tethered arms); the cursed / greased slip (phase H item 4: `throwit`'s `rn2(7)` grip roll + `m_throw`'s 622-637 half); the gold throw (phase H item 2, Wave 44: `throw.throw_gold` + `kick.ghitm`, the throw_obj branch with the quiver exception); monsters that throw (phase G: `core/mthrowu.py` -- `thitu` / `drop_throw` / `monmulti` / `monshoot` / `m_throw` / `thrwmu`, `select_rwep` + `mon_wield_item` + `Monster.weapon_check`, `linedup` / `m_lined_up` / `lined_up`, the pack helpers, `mattacku`'s `range2` gate and C monmove.c's PHASE FOUR in `step._monster_turn`; the flight walks in `m_throw`, not on `core.bhit` -- C's loop is its own; `tests/test_mthrowu.py`, 14 cases incl. the §6.2 zero-draw tripwire; `tests/test_throw_gold.py`, 20 cases)) | nothing -- the plan is complete; the §5 named skips (the shops / swallow / artifacts / roles) belong to their own waves |
| **PLAN-BREATH.md** | **ALL PHASES LANDED (0, A, B, C, D, E, F — Waves 28-34)** (Wave 28: the substrate -- `Monster.mspec_used` / `seen_resistance` + the `step` decrement, the eight `mondata.resists_*` queries + `m_seenres` / `monstseesu` / `monstunseesu`, `rules.resists` reading `PerMonst.mresists` (the four booleans are the `mdata is None` fallback), `doors.destroy_door`, `traps.t_at` / `delfloortrap` / `burn_web`, the needs list audited into `zap.py`; `tests/test_breath0.py`, 7 cases.  Wave 29: the encoding + the names -- `ZT_*` / `BZ_*` / `bz_ofs_ad` / `zaptype`, `FLASH_TYPES` / `HALLU_BLASTS` / `BREATH_NAMES`, `rnd_hallublast` / `flash_str` / `breath_name`, `ZapEffect` += ACID / POISON_GAS / DISINTEGRATE with the first two in `ZAP_EFFECTS`; `tests/test_breatha.py`, 8 cases.  Wave 30: `dobuzz` part 1 -- `zap_hit`, the real walk with the `range -= 2` carry-through, `zap()` as the wrapper, the `oc_dir` split in `use_wand`, `ZAP_EFFECTS` as producers + `process_events` at the two hero-side entry points; `tests/test_breathb.py`, 8 cases.  Wave 31: `dobuzz` part 2 -- `zhitu` (the eleven cases through `has_property`, the disintegration order shield → suit (+ cloak) → death NOT the scroll's order, `Half_spell_damage` wand/spell-only, the killer-text verb ladder) + the COMPLETE hero square (`_buzz_hero`: the `zap_hit(worn.uac(hero), 0)` roll, the hit / miss lines with the Blind tingle, the `Prop.REFLECTING` reversal the walk continues through); `tests/test_breathc.py`, 17 cases.  Wave 32: `dobuzz` part 3 -- `bounce_dir` (4677-4715), the `make_bounce` block (5012-5037, the 10/20/75 chances, the "bounces!" line behind C's extra --range), `zap_over_floor` (5154-5511) as the `TERRAIN_ZAPS` table (the burning web, the secret-door reveal, the closed-door destruction table; the rangemod the walk applies), `LevelFlags.in_mines`; `tests/test_breathd.py`, 13 cases.  Wave 33: phase E -- the breath itself: `mthrowu.breamm` / `breamu` (C 1092-1150 / 1274-1278 -- the `m_lined_up` → `mcan` cough → the seen-resistance short-circuit → `!mspec_used and rn2(3)` → `dobuzz(BZ_M_BREATH(...))` → the cooldown; the beam's events go through `process_events` INSIDE `breamm`), `mattacku`'s `AT_BREA` case behind `range2` (C 873-877), the `step` PHASE FOUR ranged-attack arm, and the monster-victim `DISINTEGRATE` registry arm (`_zap_disintegrate`, C zhitm 4329-4352); `tests/test_breathe.py`, 10 cases.  Wave 34: phase F -- the paperwork: `zap.py`'s docstring gained the three-traversals header (`bhit` / `dobuzz` / `m_throw`) and the owned Simplifications list (the six unwired `dobuzz` call sites with their waves, the `wakeup` tail, shop billing, `destroy_items` / `ignite_items`, `Half_spell_damage`); `ARCHITECTURE.md`'s turn-loop diagram + the carry-through bullet; `CHANGES.md` Wave 34 with the five decisions; `PLAN-THROW.md`'s cross-references resolved) | nothing — the plan is complete; playability (a placed dragon) needs PLAN-MAKEMON A+C+D |
| **PLAN-SPLEV.md** | **phases 1-9 COMPLETE (Waves 149-187)**: `core/selection.py` (phase 1), `core/mapfrag.py` (phase 2), `core/des.py` (phases 3-5: the des API + the room stack + `des.monster` / `des.object` + Wave 164's `des.drawbridge`), `core/splev.py` (phase 6: the `load_special` post passes), `core/mplayer.py` (Wave 173: the create_monster mk_mplayer arm), `core/mondata.py` (Wave 178: the `title_to_mon` rank-title fallback), the level programs (phase 7: `bigrm-1 … -13`, `tut-1` / `tut-2`, `oracle`, `minetn-1 … -7`, `minend-1 … -3`, `medusa-1 … -4`, `castle`, `knox`, `soko1-1 … soko4-2`, `valley` / `sanctum`, `tower1` / `tower2` / `tower3`, `fakewiz1` / `fakewiz2`, `wizard1` / `wizard2` / `wizard3`, `orcus` / `asmodeus`, `baalz`, `juiblex`, `Hea-strt` … `Hea-goal`, `Arc-strt` … `Arc-goal`, `Bar-strt` … `Bar-goal`, `Cav-strt` … `Cav-goal`, `Kni-strt` … `Kni-goal`, `Mon-strt` … `Mon-goal`, `Pri-strt` … `Pri-goal`, `Rog-strt` … `Rog-goal`, `Sam-strt` … `Sam-goal`, `Val-strt` … `Val-goal`, `Ran-strt` … `Ran-goal`, `Tou-strt` … `Tou-goal`, `Wiz-strt` … `Wiz-goal` -- 115 programs registered), `core/dungeon.py` + `core/dungeon_data.py` (phase 8 part 1, Wave 182: the dungeon topology -- the `d_level` pair, the `Dungeon` / `TopoLevel` / `Branch` records, the placement walk, the accessors, the `In_*` predicates), the branch stairs / portals (phase 8 part 2, Wave 183: `place_branch` + `mkportal` in `core/mklev.py`, the stairway `tolev` + the tolev-driven `go_stairs` in `core/stairs.py`, `branch_codes` in `core/dungeon.py`), the fillers and mazes (phase 9, Wave 184: `core/mkmaze.py` -- `create_maze` / `walkfrom` / `mazexy` / `okay` / `maze0xy` / `maze_inbounds` / `maze_remove_deadends` / `populate_maze` / `makemaz` / `mktrap_maze` / `lvlfill_maze_grid` / `maze1xy` / `fill_empty_maze` / `pick_vibrasquare_location` (Wave 195) + `invocation_pos` -- + `core/des.py`'s `mazewalk` + `level_init`'s MAZE / MAZEGRID arms; the four standing `mazewalk` SKIP rows closed), the per-dungeon fillers (phase 9 part 2, Wave 187: `core/levels/minefill.py` + `core/levels/hellfill.py` + the new `core/nhlib.py` (`percent` / `whole_map` / `hell_tweaks`) + `core/dungeon.invocation_lev`; plus the `level_init` `deadends` negation + `makemaz`'s `create_maze` gate fixed), `tests/test_levels.py` / `test_tut.py` / `test_oracle.py` / `test_minetn.py` / `test_minend.py` / `test_medusa.py` / `test_castle.py` / `test_knox.py` / `test_soko.py` / `test_gehennom.py` / `test_gehennom_tower.py` / `test_gehennom_fakewiz.py` / `test_gehennom_wizard.py` / `test_gehennom_orcus_asmodeus.py` / `test_gehennom_baalz.py` / `test_gehennom_juiblex.py` / `test_quest_healer.py` / `test_quest_arc.py` / `test_quest_bar.py` / `test_quest_cav.py` / `test_quest_kni.py` / `test_quest_mon.py` / `test_quest_pri.py` / `test_quest_rog.py` / `test_quest_sam.py` / `test_quest_val.py` / `test_quest_ran.py` / `test_quest_tou.py` / `test_quest_wiz.py` / `test_dungeon.py` / `test_branch_stairs.py` / `test_des*.py` / `test_splev.py` / `test_mapfrag.py` / `test_selection.py` / `test_fill_tail.py` / `test_mkmaze.py` / `test_fill_levels.py`) | the makemaz protofile registry (the named skip, `mkmaze.c 1129-1195 -- needs proto-registry`), phase 10 (Gehennom / the Quest / the Planes) -- Wave 195 closed the invocation level's vibrating square (`core.mkmaze.pick_vibrasquare_location` + `invocation_pos` + `Map.inv_pos` + makemaz's Invocation_lev arm, the down staircase -> VIBRATING_SQUARE trap, + `core.stairs.stairway_find_dir`); `mkinvokearea` (mklev.c 2413-2501) and makemaz's production caller stay phase 10, and the §6 queue's rows 11-13 (Gehennom: COMPLETE (14 of 14) -- valley / sanctum (Wave 167), tower1-3 (Wave 189), fakewiz1-2 (Wave 190), wizard1-3 (Wave 191), orcus / asmodeus (Wave 192), baalz (Wave 193), juiblex (Wave 194, + the swamp level_init style); the Quest: COMPLETE (13 of 13 roles, Wave 181) and VERIFIED against the dats (Wave 185 by counts, Wave 186 by the count / identifier / pinned-coordinate probes; its last defect fixed in Wave 188 -- Val-strt's ice-pool block now draws its 13 + 3 random points through `core.nhlib.random_square` / `set_new_grow`); the Planes); the knox reposition + the quest role substitution ride their own waves (the standing skips); Wave 196 made `fixup_special`'s level-identity chain LIVE (the stronghold graveyard, `core.mkmaze.baalz_fixup` + the `core.splev.BUGHACK` box, the Mine Town `has_town`) and fixed `fix_wall_spines`' `locale` to C's `[column][row]`; Wave 197 added the medusa level's scoreboard statues (`core/topten.py` -- classmon / get_rnd_toptenentry / tt_oname -- + `World.toptens` + `mkobj.mk_tt_object` + `core.splev._medusa_statues`; `tests/test_medusa_statues.py`) -- the water / air, quest-cleric and ransacked arms keep their SKIP rows |
| **PLAN-ITEMS.md** | **PHASES 0 / P / A LANDED** — gap-matrix row 9 (Items & objects) made DEEP: the 9 C files measured (422 fn, 84 exact names, 19.9 %; 239 ledger rows over 82 tokens, 60 of them naming landed machinery).  Phase 0 landed the ledger truth: the group's to-do list written as verified SKIP rows (mkobj / o_init / spell / engrave / read / potion / write / zap), seven new tokens (`disco-list`, `spell-menu`, `spell-targeting`, `book-text`, `write-command`, `item-sanity`, `pudding-merge`), `core/objects.py`'s docstring names `src/objects.c` + the `objects_globals_init` divergence, and `core/write.py` is the new module's home (four `write-command` rows); pin 1708 -> 1805 rows / 436 -> 443 tokens.  Phase P landed the `getlin` text question (`ui/prompts.py`'s TEXT kind + `core/teleport.py`'s `teleport_control_prompt` + `dotele`'s `destination` / `trigger`); pin 1805 -> 1812 rows / 443 -> 448 tokens.  Phase A (the portable half) landed the potion quaff ladder: C's `dodrink` -> `dopotion` -> `peffects` dispatch over the `ObjType.POT_*` axis, the `PEFFECTS` table + 21 portable `peffect_*` arms + `healup` + the `make_*` family + the five new `Monster` status fields + the six new `You` intrinsic-timeout fields + the talk-guarded `apply_*` upgrades; pin 1812 -> 1837 rows / 448 -> 450 tokens.  **Phase A tails LANDED** (the phase-A leftover pass): the acid fix_petrification tail + the `exercise(A_CON, FALSE)` + the hallucination "tangy" pick; the invisibility `self_invis_message` + the cursed aggravate arm; `peffect_restore_ability` full (the `unfixable_trouble_count` helper + the good / better / great ladder + the `!blessed` break + the blessed level loop); `peffect_enlightenment` (the cursed / blessed halves + the `do_enlightenment_effect` named skip); `peffect_water` full (the `hliquid` table + the `hates_blessings` / align gate + the lycanthropy arms); `peffect_oil` + `peffect_speed` (the HFast timeout write + the intrinsic line); `peffect_see_invisible` (the taste ladder + the fruit-juice hunger arm); the `dopotion` disclosure split (the `potion_nothing` feel line + the `DiscoveryEvent` / `more_experienced` makeknown half; `trycall` stays a named skip); `apply_stoned` re-grounded to C's `set_itimeout` SET semantics (the 0-clear cure); the `attrib-exercise` token RETIRED; pin 1837 -> 1828 rows / 450 -> 449 tokens; suite 5418 passed / 64 skipped; 5 mutation checks killed | phases B (the dip / mix half), C-D (spell.c: the spellbook/memory/menu, then `percent_success` + the 5.0 spells), E (read.c: `doread`, the text tables, `forget`, the genocide pair), F (engrave.c: `doengrave` + `read_engr_at`), G (`core/write.py`: `dowrite`), H1-H3 (zap.c: the beam ends, the transforms/revival, the wish), I (o_init.c: the discoveries list), J (the closure sweep) |
| **PLAN-EQUIPMENT.md** | **PHASE 0 LANDED** -- gap-matrix row 10 (Equipment & wearables) made DEEP: the 4 C files measured (239 fn, 47 exact names, 19.7 %; `do_wear.c`'s 35 include 16 `NotImplementedError` stubs; `do_name.c` is one name + 22 duplicate `_monnam` helpers in 13 modules; `artifact.c` has no home).  Phase 0 landed the ledger truth: `core/do_name.py` (NEW home, 50 rows: 24 `mon-nam` + 13 `name-command` + 13 `namegen`) and `core/artifact.py` (NEW home, 74 rows: 72 `artifacts` + 2 `save-format`), plus 21 `do_wear.c` / `worn.c` residue rows in `core/worn.py`; two new tokens (`name-command`, `namegen`); pin 1798 -> 1943 rows / 447 -> 449 tokens.  **PROPOSED (this session)** — gap-matrix row 10 (Equipment & wearables) made DEEP: the 4 C files measured (239 fn, 47 exact names, 19.7 %; `do_wear.c`'s 35 include 16 `NotImplementedError` stubs; `do_name.c` is one name + 22 duplicate `_monnam` helpers in 13 modules; `artifact.c` has no home) | phases 0 (the ledger truth: `do_name.c` / `artifact.c` carry zero rows; two new tokens), P (`getlin`, shared with PLAN-ITEMS), A (props: the write half — `prop_timers`, `w_blocks`, `mextrinsics`/`mintrinsics`, `mon_resistancebits`, `from_what`), B (do_wear.c: the 16 `<Type>_on`/`_off`), C (the don/doff occupation + gates), D (worn.c: the slot algebra, `update_mon_extrinsics`, the bypass list), E-F (do_name.c: `x_monnam` as one home, then the naming commands + generators), G1-G3 (artifact.c: the generated 34-row table + predicates, the combat (`artifact_hit`/`Mb_hit`), the invoke/touch family), H (the closure sweep — `prop-system` 24 rows + the artifact family 63 rows retire) |

## Suggested order (dependency-correct)

1. ~~**The test debt first**~~ — DONE: `tests/test_rings.py` (PLAN-RING.md
   phase 6) and `tests/test_erosion.py` (PLAN-ARMOR.md phase 4, plus the
   fire-trap regression PLAN-MKOBJ.md's DoD asked for) are in the tree,
   1412 tests green.  What is left of that item is nothing; the two
   plans' remaining entries are feature work (the ring effects and the
   `<Type>_on/off` side effects), listed in their own rows above.
2. ~~**The genesis residue** (PLAN-MKOBJ / PLAN-MAKEMON)~~ — DONE:
   `splitobj` / `unsplitobj`, the merge rules (`mergable` / `merged` /
   `merge_choice` / `stackobj` / `splittable`), the container and
   pickup merge points, and the `m_initweap` / `m_initthrow` /
   `m_initinv` species kits are in, with `tests/test_stacking.py` (50
   cases) and the re-pinned monster/shop/zoo suites; 1463 tests green.
   Leftovers, all owned by other rows: the rust / rot / corrode erosion
   predicates (PLAN-MKOBJ), the muse.c item pickers.  (`m_dowear` landed
   with Wave 147; monster groups with Wave 146.)
3. **PLAN-THROW** (`dothrow.c` + `mthrowu.c` + `bhit`) — first in the
   queue, and **its phases 0, A and B have landed** (`core/bhit.py` is
   the flight walker; `core/throw.py` is the hero's `t` — the
   single-shot path of `dothrow.c`, with the keymap commit of §3.8 —
   and the helper set — `weapon.throwing_weapon`,
   `invent.mshot_xname`, `hero.mdata = MONS[PM_HUMAN]`, the `owt` stamp,
   `conftest.equip` — is in and tested).  What is left is phases
   C–H (the volley, `f` + quiver, up-down, breakage,
   `core/mthrowu.py`, spit / gold / tether).  The open rest of its
   needs table is PLAN-INVENT C/D/E.
4. **Wave 6: the pack** (PLAN-INVENT C→E, then
   PLAN-PICKUP — PLAN-DROP, the pack's floor / hand half, landed with
   the drop / wield wave). **C is done** (the module, Wave 24, and
   the message routing, Wave 25) and **D is done** (Wave 26 — the
   encumbrance group; PLAN-HUNGER's ticker got its encumbered burn).
   **E (gold) landed (Wave 27)** and unblocked PLAN-PICKUP, whose
   **ALL phases have now landed** (A: Wave 35, B: Wave 36, C: Wave 37,
   D: Wave 38, E: Wave 39, F: Wave 40 — autopickup, the " (except
   gold)" knapsack suffix, the stair-landing hook) — the plan is
   COMPLETE.
   The drop lines still read the reduced
   `core.invent.doname` (PLAN-DROP's residue — the shop / drop messages
   are the remaining `invent.doname` readers).
5. ~~**PLAN-BREATH** (`dobuzz`)~~ — **DONE** (Waves 28-34, ALL
   phases): the beam engine (`dobuzz`: walk, `zap_hit`, terrain, the
   bounce, `zhitu` / `zhitm`), the encoding + the name tables, and the
   breath itself (`breamm` / `breamu`, the `mattacku` `AT_BREA` route,
   the `step` PHASE FOUR arm) + the paperwork (Wave 34).  A dragon in a
   test room is the most dangerous thing in the dungeon; a dragon in a
   GENERATED room waits for PLAN-MAKEMON A+C+D.
6. **The scroll STUBs** (17 of `read.c`'s `seffects()` still raise) and
   `mmove()` — small, self-contained, and both are prerequisites for the
   special levels' feel.
7. **PLAN-SPLEV** last: it is the most parallelisable piece, but it needs
   `des.room` → `fill_special_room` and `des.object` → `mksobj` to be
   usable.

## Doc rot found while doing this (worth one cleanup commit)

- `ARCHITECTURE.md` queue item 4 ("wire `QuaffCommand`") is **done** —
  `ui/console.py` binds lowercase `q` to it.
- `ARCHITECTURE.md` "Also due": `nethack_index/tools/generate_index.py`
  has still not been rerun (the last commit message says so); `INDEX.md`
  keeps calling `mkroom.c` / `shknam.c` unported.
- `PLAN-EXPERIENCE.md`'s status header said "nothing implemented yet"
  (corrected in place here); `PLAN-ARMOR.md` and `PLAN-INVENT.md` also
  understate their landings in their first paragraph.
- `core/hunger.py`, `core/occupation.py` and `tests/test_hunger.py` cite
  a **`PLAN-OCCUPATION.md` that does not exist in the tree**. Either it
  was never written or it is missing from the clone.
- The three files archived here were **moved, not copied**: docstrings and
  docs that name them by name (`PLAN-SPECIAL-ROOMS.md phase 2`) still read
  fine, but a link that assumed the repo root will not resolve.
