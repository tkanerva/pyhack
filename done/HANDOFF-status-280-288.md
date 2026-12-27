# HANDOFF status: Waves 280-288 (archived from §2)

**Wave 280 LANDED** (the
`steed` sweep): five `steed` rows closed (the `dobuzz` hero-square
intercept zap.c 4973-4975, the mhitm AT_ENGL steed block, the
taming (0, 0) square, the remove-curse saddle arm, the `can_carry`
stale row) + two re-tokenised (saddle glow -> `display`, saddle-
billing -> `shop-billing`); ledger **1701 -> 1696 rows / 432
tokens**; suite **5292 passed, 64 skipped**.  The `steed` token
keeps 8 rows: `domonnoise` (sounds.c), the VIASITTING / `dosit`
arm, the `potionhit` + `dz` throw arm, `gold_detect`'s steedgold
feeling, the `start_engulf` display half, the gallop context.

**Wave 281 LANDED** (the `steed` sweep, part 2): three rows closed
-- the gallop arm (mon.c 1148-1153, `mcalcmove`'s new `world`
parameter), the poly-trap verbbuf (trap.c 2462-2479: riding leads
the steed onto the trap), `gold_detect`'s steedgold ladder
(detect.c 351-400) -- and five re-tokenised (domonnoise ->
`setvoice`, throw's dz>0 potionhit -> `potions`, start/end_engulf
halves -> `display`, the VIASITTING half -> the new `sit` token);
the `steed` token RETIRED to LANDED_SYSTEMS; ledger **1696 -> 1694
rows / 432 -> 431 tokens**; suite **5301 passed, 64 skipped**.

**Wave 282 LANDED** (the `martial` rows): the comes-loose branch
(dokick.c 615-647) and the box arm (650-676) ported -- the
`!martial() && rn2(20) > ACURR(A_DEX)` fail test, the
`(!rn2(3) || martial())` return, `container_impact_dmg` (glass /
egg / mirror / hero's-egg luck arms), `breakchestlock`'s
!destroyit arm (new `Item.obroken`), the lock `!rn2(5) ||
(martial() && !rn2(2))` and lid `!rn2(3) || (martial() &&
!rn2(2))` bonuses; the `otrp` `chest_trap` trigger stays a named
skip (trap.c 6297).  `martial` + `comes-loose` + `container-impact`
retired; ledger **1694 -> 1694 rows / 431 -> 428 tokens**; suite
**5310 passed, 64 skipped**.  Draw-order fact: a martial hero's
`kick_range += _rnd(rng, 3)` (C 578-579) eats the FIRST preset
before any lock / lid / dex roll.

**Wave 283 LANDED** (the `potionhit` port): `potionhit` (potion.c
1625-1928) as an effect-yielding producer in `core/potions.py` +
`potionhit_events` driver + the POTHIT_* constants, with `healmon`
(mon.c 4605), `mcureblindness` (muse.c 2872), `sleep_monst` /
`paralyze_monst` (mhitm.c 1210-1246), `resist` (zap.c 6114),
`wakeup` (mon.c 4342), `killed` / `monkilled`, and the bottle-name
tables.  Wired into all six call sites (toss_up 1289, the steed
`dz` arm 1592-1596, `thitmonst` 2320, `m_throw`'s hero branch 698,
`ohitmon` 361, `thitu` 133 scatter) plus `_hmon_hitmon_potion`
(uhitm.c 1094, the stub).  Five new `Monster` fields (`mcanmove` /
`mfrozen` / `mconf` / `mblinded` / `mcansee`, monst.h 106-110).
Ledger **1694 -> 1716 rows / 428 -> 435 tokens** (6 `potions` rows
close; 22 open in potions.py; 7 new tokens: `acid`, `bhitm`,
`healmon`, `pestilence`, `potionbreathe`, `saddle-glow`, `sleep`);
suite **5318 passed, 64 skipped**.  C-reads caught en route:
`wakeup` touches ONLY `msleeping` (the freeze / confusion the
switch just set survive it); the SeqRng 0-based preset rule
(preset 24 -> `rnd(25)` = 25, not 26).  The groups 3-8 queue's
next picks are the Dec-2026 survey residuals (getpos window half,
botl windowport/hilite, mcastu invisibility arms, `zap_over_floor`
water / ironbars halves) and the `potionbreathe` vapour switch
(potion.c 1932-2118, the `potions` token's remaining rows).

**Wave 285 LANDED** (the `zap_over_floor` damage-type switch):
the terrain arms of `zap_over_floor` (zap.c 5176-5388) in
`core/zap.py` -- fire over ICE melts it (`melt_ice`), fire over a
POOL evaporates it (`rangemod -3`), fire over a FOUNTAIN makes
steam and dries it up (`rangemod -1`), cold over a POOL / LAVAPOOL
freezes it (the `chance = max(2, 5 + temperature * 10)` lavawall
gate), ZT_POISON_GAS places a 1x1 gas cloud on a `ZAP_POS` square
(`create_gas_cloud(x, y, 1, 8)`), and lightning / acid over
IRONBARS melt / corrode it (the lightning `rn2(10)` 9/10 pass
roll, the `W_NONDIGGABLE` arm, `rangemod -3`).  The tails stay
named skips: `melt-ice` (the `start_melt_ice_timeout` /
`obj_ice_effects` / `trap_ice_effects` / boulder / `minliquid`
machinery), `waterlevel` (`Is_waterlevel` is constant False in
the port, so only POOL is reachable) and `ironbars`
(`dissolve_bars`'s DOOR / CORR choice + the shop damage record).
The wave exposed a latent encoding bug: `ZapEffect` enum values
are declaration order, not C's ZT digits (the sleep wand is digit
3, not 6) -- `zap()` / `use_wand` now translate through
`_ZT_DIGIT` (zap.c 45-53; digits 0-7, 8 and 9 unassigned).
Ledger **1718 rows / 434 -> 436 tokens** (the two new tokens
`melt-ice` / `waterlevel` entered `KNOWN_NEED_TOKENS`); suite
**5338 passed, 64 skipped**.  TWO mutations CAUGHT (the
cold-freeze ICE write, the lightning `rn2(10)` pass roll).

**Wave 286 LANDED** (the hero displacement): `core.props
.hero_displaced` -- the HDisplaced || EDisplaced query
(youprop.h 202-204, the intrinsic / worn-Prop.DISPLACED halves,
exactly `hero_invis`'s shape) -- closed the `displaced` /
`displacement` tokens: set_apparxy's `notthere` term (monmove.c
2220, incl. the PM_DISPLACER_BEAST exception), the mcastu
`cursetxt` / `castmu` / `mcast_summon_mons` / `mcast_insects`
displaced-image message arms, and the priest / shopkeeper
`monnear` "displaced image doesn't fool" lines; the mfndpos
square redirect re-tokenised to `elbereth` with the onscary
gate.  Ledger **1718 -> 1713 rows / 436 -> 434 tokens**; suite
**5346 passed, 64 skipped**; 8 new pins; THREE mutations CAUGHT
(the `notthere` drop, the displacer-beast exception drop, the
castmu suffix drop).

**Wave 288 LANDED** (`core/options.py` -- the option table + rc
parser skeleton): `OptionsState` on `World.options`, a boolean
option table (autoquiver / fireassist / discover / autopickup /
pickup / pickup_thrown / pickup_stolen / mention_walls /
mention_decor / lit_corridor / mention_map), `set_option` /
`get_option`, the `paranoia[]` table + `parse_paranoia` (bare
reset, `+` / `-` augment, `!` / `no` negation, `none` / `all`)
and `parse_config`.  Three read-sites wired: `allow_category`'s
`ParanoidAutoAll` gate (pickup.c 527-529), `dofire`'s
`flags.autoquiver` gate (dothrow.c 511, default OFF -- two
pre-existing pins re-grounded), and botl's `weapon_status` /
`armor_status` (botl.c 481-615).  The `options` token RETIRED;
the botl hilite rows re-tokenised to `status-hilite` /
`status-updates`; new tokens `options-table` / `windowport`.
Ledger **1709 -> 1708 rows / 433 -> 436 tokens**; suite **5358
passed, 64 skipped**; THREE mutations CAUGHT (the dofire
autoquiver gate, the ParanoidAutoAll gate, the `2H-`
capitalisation).  The next pick is the `dohide` / `#monster`
writer for the `uundetected` state (polyself.c 1777) or the
`menu` machinery for the getpos `?` help / PICK_ONE rows.

**The Wave-288 review fix LANDED** (CHANGES.md carries the detail):
the two mypy errors in `parse_config` (the `n` name reused for a
str) and its dead `=` branch -- replaced by a `_split_value` that
splits on `:` OR `=`, as C does; `pickup_thrown` / `pickup_stolen`
defaults flipped to On (their `optlist.h` rows are `opt_out`, On);
`armor_status`'s hat-vs-helm answer now calls the ported
`core.worn.hard_helmet` (`helm_simple_name`, objnam.c 5547-5562)
instead of sniffing the item's name, and `_mc_augmented` reads the
two ring slots separately; `core/weapon.py`'s `_OC_NAMES`
(`weapon_descr`'s class-name fallback) was off by one -- no slot for
C's "random class" placeholder -- so FOOD read the POTION name and
`weapon_status`'s cream-pie arm could never fire (a wielded pie was
"Potion"); `World.options` is now `Optional[OptionsState]` through
the `TYPE_CHECKING` block (no `type: ignore`), and the stale
tut1 / types / options docstrings + three `options.c` SKIP spans are
corrected.  Ledger unchanged (**1709 rows / 436 tokens**); suite
**5359 -> 5368 passed, 64 skipped** (9 new pins); mypy clean;
flake8 / black clean.

**Wave 277 (PLAN-APPLY phase 0) LANDED.**  `core/apply.py`'s
`doapply` skeleton (the verified head: `nohands` + silent
`check_capacity`; the lock-tool route live; 38 named SKIP rows for
the unlanded classes), `You.digging` (C's `svc.context.digging`,
context.h 31-37), `is_pick_axe` (`is_pick || is_axe`) wired into
`core/dogmove`, eight new ledger tokens.  Suite **5243 passed, 64
skipped**; mypy / flake8 / black clean; ledger **1661 -> 1699 rows
/ 413 -> 421 tokens**.  10 new pins in
`tests/test_apply0_skeleton.py`; THREE mutations CAUGHT (the
default-arm message, the `is_axe` half, the `nohands` gate).
CHANGES.md's Wave-277 entry carries the detail, incl. the
`u.utool` correction and the "no stung / helpless arms in C's head"
verification.

**Wave 276 (the mounted kick) LANDED** (archived in CHANGES.md):
dokick.c 1273-1280, ledger 1664 -> 1661 rows / 413 tokens; suite
5233 passed, 64 skipped; TWO draw-stream fidelity fixes
(`steed.landing_spot`'s inverted tie-break coin, `kick._rnd`'s
off-by-one), 22 pins re-grounded.

**The Waves 268-275 status blocks are archived to
`done/HANDOFF-status-272-275.md`** (those waves are DONE -- read
CHANGES.md for the per-wave detail).

**The Waves 203-250 are DONE** -- their status + lesson blocks were
archived to `done/HANDOFF-status-*.md` / `done/HANDOFF-lessons-*.md`
(read CHANGES.md for the per-wave detail).  The standing facts they
carried (one line each): the hero-position memory (`Monster.mux` /
`muy` + `set_apparxy` + `should_see`), the mcastu invisibility arms,
`You.ux0` / `uy0` + the mthrowu URETREATING roll, the ball & chain,
the steed / minion / worm / were-creature / mcastu systems, `core/botl.py`
/ `core/attrib.py`, the item-destruction / disintegration waves, the
`mspeed` / `minvis` states, the hero-weapon damage pipeline (Wave
236), the mhitm arms (Waves 238-248), the `martial()` kick family
(Wave 249), the swallow system (Wave 250) and the swallowed-hero
interactions (Waves 251-256).
