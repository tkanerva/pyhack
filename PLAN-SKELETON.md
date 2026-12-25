# PLAN-SKELETON.md — the source-group skeleton (the gap-closure plan)

**Status: PROPOSED — not started.**  Written 2026-12-20 against Wave 185
(HEAD `ee6e53b`): **3945 tests green + 51 skipped**, `mypy` clean over
343 files, 1679 `SKIP:` rows over 425 tokens.

**Update (Wave 198):** group 8's missing module LANDED --
`core/mcastu.py` (the mcastu.c port: the `mcastu.h` tables,
`choose_monster_spell`, `castmu`, `mcast_spell`, the per-spell bodies,
`buzzmu`) + the `mhitu.py` AT_MAGC arm; the group-8 gap is CLOSED (the
port is at 4132 green + 64 skipped, 1716 SKIP rows over 427 tokens).

**Update (Wave 199):** group 6's `were.c` LANDED -- `core/were.py`
(the 8 functions: `were_change`, `counter_were`, `were_beastie`,
`new_were`, `were_summon`, `you_were`, `you_unwere`, `set_ulycn`) +
`You.ulycn` and the World `night` / `moonphase` / `were_changes`
fields, wired into `core.step` (the monster loop's `were_change`, the
hero's lycanthropy lottery) and `core.polymorph.tick_polymorph`.  The
port is at 4167 green + 64 skipped, 1723 SKIP rows over 427 tokens.
Group 6's remaining missing file is `worm.c`; groups 3, 4, 5, 7 remain
open -- see HANDOFF.md §5's groups 3-8 queue.

**Update (Wave 200):** group 7's `minion.c` LANDED --
`core/minion.py` (the 14 minion.c functions + `mon_aligntyp` /
`mk_roamer` / `is_lminion`) + the `Emin` extra and `Monster.isminion`,
`mondata.msummon_environ`, and the mhitu `summonmu` arm (mattacku's
726-741 gate).  The port is at 4201 green + 64 skipped, 1746 SKIP rows
over 427 tokens.  Group 7's remaining missing file is `steed.c`;
groups 3, 4, 5 and group 6's `worm.c` remain open -- see HANDOFF.md
§5's groups 3-8 queue.

**Update (Wave 203):** group 5's `ball.c` LANDED -- `core/ball.py`
(the 17 ball.c functions + `punished` / `current_ball` /
`current_chain`) + `You.uball` / `You.uchain` / `You.bc_order` /
`bc_felt` / `bglyph` / `cglyph` + `World.bcrestriction`, the `punish`
rewrite (the pair now lies on the FLOOR under the hero) + `unpunish`,
and the `step` / `stairs` / `dropz` wiring.  The port is at 4310 green
+ 64 skipped, 1776 SKIP rows over 428 tokens.  Group 5's missing files
are CLOSED (`explode.c`'s live half already lived in core/scrolls.py);
groups 3 and 4 remain open -- see HANDOFF.md §5's groups 3-8 queue.

**Update (Wave 204):** group 4's hero teleport half LANDED --
`core/teleport.py` now carries teleport.c's hero side too:
`noteleport_level`, `tele_restrict`, `tele_jump_ok`, `teleok`,
`collect_coords`, `safe_teleds`, `teleds`, `teleport_pet`,
`tele_to_rnd_pet`, `tele`, `scrolltele`, `tele_trap`,
`level_tele_trap`, `domagicportal`, `mtele_trap`,
`random_teleport_level`, `level_tele`, `dotele` and
`u_teleport_mon`, plus the `Map.updest_nogo` / `dndest_nogo` boxes and
the `#teleport` command.  `rules.teleport_to_floor` is now C's `tele()`
/ `u_teleport_mon`; the scroll / trap / ring / wand callers ride the
new code.  The port is at 4345 green + 64 skipped, 1813 SKIP rows over
429 tokens.  Group 4's remaining missing file is `core/getpos.py`
(the coordinate prompt); groups 3 (attrib / u_init / botl) and the
deferred mcastu arms remain open -- see HANDOFF.md §5's groups 3-8
queue.

**Update (Wave 202):** group 7's `steed.c` LANDED -- `core/steed.py`
(the 15 steed.c functions + `steed_vs_stealth` + `current_steed`) +
`You.usteed` / `You.urideturns` / `You.ugallop`, the
`core.commands.RideCommand` + the step dispatch arm, the steed-follow +
`exercise_steed` hook in `step._do_move` and the monster-loop steed
skip.  The port is at 4279 green + 64 skipped, 1761 SKIP rows over 427
tokens.  Group 7's missing files are CLOSED; groups 3, 4 and 5 remain
open -- see HANDOFF.md §5's groups 3-8 queue.

**Update (Wave 201):** group 6's `worm.c` LANDED -- `core/worm.py`
(the 28 worm.c functions + `rnd_nextto_goodpos` + `worm_at`) +
`Wseg` / `WormTail` / `World.worms` / `Monster.wormno` and the
`World.monster_at_lev` tail fallthrough, the makemon PM_LONG_WORM arm,
the monmove wiring (`wormno` not_special, `worm_move` / `worm_nomove`,
the purple-worm-vs-shrieker aggression pair with the ALLOW_TM gate,
the displacement gate), the `wormgone` death hook and `wormhitu`.
The port is at 4236 green + 64 skipped, 1743 SKIP rows over 427
tokens.  Group 6's missing file is CLOSED; groups 3, 4, 5 and group
7's `steed.c` remain open -- see HANDOFF.md §5's groups 3-8 queue.

**Update (Wave 205):** group 3's `attrib.c` LANDED --
`core/attrib.py` (the attribute system: `adjattrib`, `acurr` /
`acurrstr` / `extremeattr`, `gainstr` / `losestr` / `poison_strdmg` /
`poisontell`, `change_luck` / `stone_luck` / `set_moreluck`,
`restore_attrib`, `exercise` / `exerper` / `exerchk`, `redist_attr` /
`vary_init_attr`, `minuhpmax` / `setuhpmax` / `adjuhploss`, `adjalign`)
+ the `You` attribute arrays (`amax` / `aexe` / `atemp` / `atime`,
`uhppeak`, `uluck`, `moreluck`, `ualign_record`, `ualign_abuse`) +
`World.next_attrib_check`, the `step()` exerchk hook, the hunger
`atemp[A_STR]` write, `rules.current_ability` -> `attrib.acurr`, and
the mcastu `mcast_weaken_you` / `touch_of_death` arms.  The `attrib`
token retired.  The port is at 4449 green + 64 skipped, 1825 SKIP rows
over 428 tokens.  Group 3's remaining files are `u_init.c` and
`botl.c`; the 26 `exercise` call-site rows wait for their suites'
draw-stream re-grounding -- see HANDOFF.md §4's groups 3-8 queue.

**Update (Wave 208):** group 3's `role.c` LANDED -- `core/role.py`
(the role / race / gender / align tables, the validators and `str2*`
parsers, `ok_*` / `pick_*` / `rand*`, `rigid_role_checks`, the filter
bookkeeping, the selection prompt text, `plnamesuffix`, `role_init`,
`hero_gods`, `Hello` / `Goodbye`, `character_race`, `role_if` /
`race_if`) + `World.hero_role` / `hero_race` / `World.role_state`
(`RoleState`), wired into `core.worldgen` (`_role_init_demo`) and
`core.steed` (`_role_if_knight`).  The port is at 4440 green + 64
skipped, 1816 SKIP rows over 428 tokens.  Group 3's remaining files
are `u_init.c` and `botl.c` -- see HANDOFF.md §4's groups 3-8 queue.

**Update (Wave 209):** group 3's `u_init.c` LANDED --
`core/u_init.py` (the 13 role trobj tables + INV_SUBS + the 13
def_skill tables, the 16 inventory functions, `u_init_role` /
`u_init_race` / `ini_inv` / `u_init_inventory_attrs` /
`u_init_skills_discoveries`, `You.umoney0` / `You.uroleplay` /
`World.u_init`) + `core/attrib.py`'s `init_attr` trio (`rnd_attr` /
`init_attr_role_redist` / `init_attr`).  `u_init_misc` keeps a ledger
row (the `newgame` token).  The port is at 4473 green + 64 skipped,
1818 SKIP rows over 429 tokens.  Group 3's remaining file is
`core/botl.py`; group 4's remaining file is `core/getpos.py` -- see
HANDOFF.md's groups 3-8 queue.

**Update (Wave 210):** group 3's LAST file `botl.c` LANDED --
`core/botl.py` (the `BlField` / `BlCondition` / `BLSTATS` /
`CONDITIONS` / `CONDITION_ALIASES` / `CONDTESTS` / `TERRAIN_DESCR`
tables, the rank / percentage / condition-name helpers,
`botl_score`, `describe_level`, and the two tty status lines
`do_statusline1` / `do_statusline2`) + `core.dungeon`'s `is_knox` /
`single_level_branch` / `endgamelevelname`; `ui/console.py` now paints
C's two status lines.  The windowport / status-hilite half is 13 ledger
rows (the `options` / `menu` tokens) plus the `version` token for the
showvers arm.  The port is at 4507 green + 64 skipped, 1833 SKIP rows
over 430 tokens.  **GROUP 3 IS COMPLETE**; group 4's remaining file is
`core/getpos.py` -- the queue head (HANDOFF.md §5 item 2).

**Update (Wave 211):** group 4's last file `getpos.c` LANDED --
`core/getpos.py` (the `GLOC_*` / `GFILTER_*` / `GPCOORDS_*` tables, the
default getpos keys, `xytodir` / `directionname`, `dxdy_to_dist_descr`,
`coord_desc`, `truncate_to_map`, `cmp_coord_distu`, the area filter's
`gloc_filter_*` flood fill, `known_vibrating_square_at`,
`gather_locs_interesting` / `gather_locs`, `mapxy_valid`, the hilite
state pair and `getpos_refresh`) + `GetposState` (`World.getpos_state`)
+ `core.glyph`'s `glyph_to_cmap` / `glyph_is_monster` /
`GLYPH_MONSTER` / the ten `is_cmap_*` predicates + `core.display.glyph_at`.
The prompt loop (`getpos.c 770-1167`), the help / menu windows and
`auto_describe` are 5 ledger rows.  The port is at 4538 green + 64
skipped, 1838 SKIP rows over 430 tokens.  **GROUP 4's file home is
CLOSED**; the coordinate question (the prompt loop as a third `want` in
`ui/prompts.py` + the six `needs getpos` caller rows) is the queue head
-- see HANDOFF.md §5 item 2.

**Update (Wave 212):** the reachable ride + the tele_restrict gates --
`#ride` got its UI binding (`ui/prompts.py`'s `#ride` DIRECTION question
-> `RideCommand`, the console's `#ride<dir>` and the web `EXTCMD` row),
`core.monmove`'s tengu arm + `core.minion.demon_talk` now call
`core.teleport.tele_restrict`, and `core.polymorph.newcham` calls
`core.steed.poly_steed` for the steed (C: mon.c 5527-5528).  Four
ledger rows closed (1838 -> 1834 rows, 430 tokens).  NB: the pytest
tool was DOWN that session -- the wave's suite run is the next
session's first step.  The queue head is unchanged: the coordinate
question itself (the getpos prompt loop + the six `needs getpos`
caller rows).

**Update (Wave 213):** the innate abilities LANDED in
`core/attrib.py` -- the `Innate` row type, the 13 role + 5 race tables
(attrib.c 23-105), `role_abil` / `check_innate_abil` / `adjabil`
(788-815, 817-851, 1005-1074), wired into `core.experience.pluslvl` /
`losexp` (exper.c 356 / 230).  Three `roles` ledger rows closed, four
re-tokenised (`prop-system` x3, `map-display` x1); 1834 -> 1831 rows,
430 tokens.  NB: the pytest tool was DOWN again this session (the
`mypy_check__run_pytest` XPC error) -- run the suite first next session.
The queue head is unchanged: the coordinate question (the getpos prompt
loop in `ui/prompts.py` + the six `needs getpos` caller rows).

**Update (Wave 214):** the `roles` sweep, part 1 -- the volley bonus.
`core/throw.py` gained C's `multishot_class_bonus` (dothrow.c 38-83),
the whole weakmultishot term, the race-bow switch, the gnome crossbow
threshold, the thitmonst orc-vs-elf +1 and the elf / samurai bow
training; `core/mthrowu.py`'s `monmulti` the class + racial bonus
(mthrowu.c 241-250); `core/role.py` the `your_race` macro.  Also the
lock.c Rogue chance bonus (`core/lock.py`) and the create_monster
In_mines re-roll (`core/des.py`).  TWELVE + 2 rows closed: 1831 -> 1817
rows, 430 tokens (`roles` still has 13 rows).  NB: the pytest tool was
DOWN again -- run the suite first next session.  The queue head is
unchanged: the coordinate question (the getpos prompt loop in
`ui/prompts.py` + the six `needs getpos` caller rows).

**Update (Wave 216):** the coordinate question's prompt loop LANDED --
`core/getpos.py` gained `GetposResult` / `GetposStep`, `getpos_begin`
and `getpos_key` (getpos.c 841-854 / 859-1150: the pick keys, the
movement keys, the run-rush prefix, the `$` `#` `"` `!` `@` `*`
toggles, the twelve `GLOC_KEYS` cycles, the terrain-symbol walk, the
unknown-direction line, the "Done." arm), and `ui/prompts.py` the
`COORD` want (`CoordAsk`, `_coord_prompt`, `_coord_answer`,
`coordinate_question`, `coordinate`, `Reply.coord`); the console keeps
the case of a coordinate answer.  The `getpos.c 770-1167` row CLOSED:
1817 -> 1816 rows, 430 tokens (the `getpos` token stands: the six
caller rows are next).  Whole suite 4581 green, mypy / flake8 clean.
The queue head is unchanged in name: the six `needs getpos` caller rows
(the pre-ask wiring in core/scrolls.py and core/teleport.py).

**Update (Wave 217):** the getpos pre-ask wiring LANDED -- the six
`needs getpos` caller rows are CLOSED.  `core/scrolls.py` gained
`scroll_coord_prompt` (the pure prompt line) and the `coord` argument
of `read_scroll` / `_seffect_fire` / `_seffect_stinking_cloud` /
`_seffect_teleportation` (the fire explosion centre, the stinking-cloud
centre with C's Never mind / whiff / cut-the-cheese ladder, the
controlled teleport); `core/teleport.py` gained `scrolltele_prompt` +
the `coord` argument of `scrolltele` (Teleport_control / blessed /
!Stunned, the steed-named line, teleok, "Sorry..."); `ReadCommand.coord`
rides `step()` into the core; the console and the web port ask the
shared COORD question (ui.prompts.coordinate_question).  Five `getpos`
rows closed, the sixth (level_tele's text prompt) re-tokenised to a NEW
token `getlin`; `getpos` retired to LANDED_SYSTEMS: 1816 -> 1811 rows,
430 tokens.  Whole suite 4599 green, mypy / flake8 clean.  Group 4's
`getpos` queue is EMPTY: what stays in core/getpos.py is the window
half (the `?` help, the PICK_ONE menu, auto_describe, the hilite
selection -- `menu` / `map-display` rows).  The next queue head is the
rest of the `roles` sweep (13 rows) or the deferred `mcastu` arms.

**Update (Wave 218):** the first deferred `mcastu` arm LANDED --
`core/mcastu.py`'s `_mcast_insects` (mcastu.c 644-726: the ant/snake
swarm, the enexto+mkclass+makemon loop with `i <= quan` and the floor
at 3, and C's message ladder), plus `_you_hear` (pline.c 436-452, the
first You_hear port) and `_unaware`; `core/hacklib_inflection.py`
gained `upstart` (hacklib.c 114-119) and `vtense` (objnam.c
2592-2682).  One `monster-spawn` row closed, one `hallucination` row
opened: 1811 rows / 430 tokens (unchanged).  Whole suite 4611 green.
Also fixed a latent `_highc` mask bug (C's is octal ~040 == 0x20).

**Update (Wave 219):** the AGGRAVATION and CURSE_ITEMS arms LANDED --
`core/mcastu.py`'s `aggravate` (wizard.c 493-511) and `rndcurse`
(sit.c 567-638) plus their two dispatch arms.  Two rows closed, five
sit.c rows opened; `aggravate` retired to LANDED_SYSTEMS: 1811 -> 1814
rows, 430 -> 429 tokens.  Whole suite 4622 green.  What is left of the
deferred mcastu arms: `mcast_disappear` (needs `minvis`), the
`nomul` arms, `mon_adjust_speed`, and the item-destruction tails.

**Update (Wave 220):** the SUMMON_MONS arm LANDED --
`core/mcastu.py`'s `NASTIES` table (wizard.c 31-50, 44 entries via
PM_NAMES), `pick_nasty` (wizard.c 537-581), `nasty` (wizard.c 590-711)
and `_mcast_summon_mons` (mcastu.c 420-447).  The `summoning` row
closed, one `rogue-level` row opened (the Is_rogue_level re-roll):
1814 rows (net zero), 428 tokens.  Whole suite 4637 green.

**Update (Wave 221):** the `minvis` / `mspeed` state LANDED --
`Monster.minvis` / `perminvis` / `invis_blkd` / `permspeed` / `mspeed`
(monst.h 114-115, 211-214), `core.monst_defs` `MSLOW` / `MFAST`,
`core/worn.py`'s `mon_set_minvis` (worn.c 473-485) and
`mon_adjust_speed` (worn.c 487-564) + `extra_pref`'s gate, and
`core/mcastu.py`'s `_mcast_disappear`, the HASTE_SELF arm and
`_mcast_paralyze` plus their two `spell_would_be_useless` gates.
Six rows closed, one re-opened narrowed (the `nomul` tail rides
`stunned`): 1814 -> 1809 rows, 428 tokens.  Whole suite 4663 green.
What is left of the deferred mcastu arms: the `nomul(0)` rows
(castmu 207, buzzmu 1001), the `flashburn` / `destroy_items` /
`mon_spell_hits_spot` tails and `buzzmu`'s `canseemon` gate.

**Update (Wave 222):** the deferred `mcastu` tails LANDED -- `core.mcastu._nomul_zero` (hack.c 4161-4173: the hero's `sleeping` clears via a `StatusEvent("wake")` intent + `stop_occupation`, wired into `castmu` 207 and `buzzmu` 1001; the `canseemon` 1002 row was stale wording), `core.zap.mon_spell_hits_spot` (zap.c 5514-5547: the AD_MAGM / AD_ACID engraving wipe, then `zap_over_floor` with C's `-ZT_SPELL(adtyp - 1)` encoding), `core.zap.flashburn` (zap.c 3074-3094: `resists_blnd` reduced to blind / Unaware / AD_BLND / `Prop.BLINDED`, the blind riding a `StatusEvent("blind")` intent; wired into the lightning arm and `_buzz_hero`), and `core.engrave.wipeout_text` / `wipe_engr_at` (engrave.c 121-184 / 272-291).  `_mcast_fire_pillar` / `_mcast_lightning` became effect-yielding producers returning `dmg`.  Three rows closed, `flashburn` retired to LANDED_SYSTEMS, `burn-away-slime` re-tokenised to `slime`: 1809 -> 1806 rows, 428 -> 426 tokens.  Whole suite 4683 green.  What is left of the deferred mcastu arms: the `invisibility` message arms.

**Update (Wave 223):** the item-destruction wave LANDED -- `core/destroy.py` (`destroy_items` / `destroyable` / `maybe_destroy_item` / `inventory_resistance_check` / `obj_resists` / `ignite_items` / `burn_floor_objects`) wired into zhitm / zhitu / mcastu / `explode_fire` / `zap_over_floor`; `worn.burnarmor` returns `(events, hit)` (C's boolean).  13 rows closed, 6 opened in destroy.py: 1806 -> 1799 rows, 426 tokens.  Whole suite 4707 green.  What stays `item-destruction`: throw.py's `container_impact_dmg` and scrolls.py's explode.c 590-683 hero arm; the `zhitu` DEATH `disintegrate_arm` half (zap.c 4492) and `dobuzz`'s `disintegrate_mon` (4927-4928) are separate named rows.

**Update (Wave 227):** the review's Steps 1-3 LANDED -- `core/monmove.mcalcmove` reads `Monster.mspeed` (mon.c 1138-1146: MSLOW / MFAST, before the `m_moving` rounding), `core/hack.py` is the new home of `nomul(0)` (`nomul_zero`, hack.c 4161-4173, with C's `if (gm.multi < nval) return;` guard read through the asleep / fainted / paralysed trio) and every `nomul(0)` site calls it (mthrowu x4, ball, zap x2, teleport), and the Wave-221/222 sweep debt closed (`minstapetrify`'s `mon_adjust_speed(-3)`, `searches_for_item`'s invisibility / speed arms, `demon_talk`'s minvis reveal, `_buzz_hero`'s docstring).  Seventeen rows closed, `mspeed` and `minvis+mspeed` retired to LANDED_SYSTEMS: 1793 -> 1776 rows, 427 -> 425 tokens.  Whole suite 4736 green.  `movement-multipliers` keeps one row (hack.c 2984-2987's `nomul(-2)`, the `gm.multi` counter the port still has not got).

**Update (Wave 230):** the movement multiplier (C's `gm.multi`, groups
3 / 4 / 5's shared turn engine state) LANDED -- `World.multi` /
`multi_reason` / `nomovemsg`, `core.hack.nomul` / `unmul`
(hack.c 4160-4173 / 4175-4208), core.step's countdown (allmain.c
380-389) and `gm.multi == 0` gate (533-537), `core.rules.interrupt_multi`
(allmain.c 1018-1026), `_mcast_paralyze`'s `nomul(-dmg)`, the priest
ghost's `nomul(-3)` and the ball drag's `nomul(-2)`.  Seven ledger rows
closed; `movement-multipliers`, `multi` and `multi-turn-stun` retired
to LANDED_SYSTEMS: 1760 -> 1753 rows, 421 -> 418 tokens.  The whole
suite is **4779 passed, 64 skipped**.  The groups 3-8 queue keeps the
same shape: every group has its home; the work left is the standing
`SKIP:` ledger (group 3's `menu`/`options` window half, group 4's
`map-display` rows, group 5's `mhitm-ad` / `hero-weapon`, group 6's
`mimic`/`dig`/`artifacts`, group 7's `leash`/`deafness`, group 8's
`vision`/`ironbars`).

**Update (Wave 236):** the hero-weapon damage pipeline LANDED --
`core/uhitm.py` rewritten to C's hero attack pipeline (an
effect-yielding producer driven by `core.rules.run_effects`): `hitum`
757-815, `known_hitum` 586-646, `hmon` 818-834, `hmon_hitmon`
1753-1935 and its family (barehands 837-882, weapon_ranged 884-917,
weapon_melee 933-1067, weapon 1069-1092, do_hit 1386-1433, dmg_recalc
1435-1507, stagger 1569-1585, msg_hit / msg_silver / msg_lightobj
1636-1730, misc_obj's weight arm 1341-1382), `double_punch` 735-754,
`missum` 5197-5214, `shade_aware` 1991-2011 and the C-shaped
`backstabbable` 920-931.  The hero's damage is C's now: the strength
(`dbon`) and weapon-skill (`weapon_dam_bonus`) bonuses, the skill
training, the Rogue backstab and the below-half flee roll.  Ledger:
1749 -> 1758 rows, 416 tokens stand (17 closed, 26 sub-arm rows
opened).  The whole suite is **4808 passed, 64 skipped**.  Group 5's
`hero-weapon` keeps 26 rows (the sub-arms inside the ported functions
plus the misc_obj / potion / cleave / passive STUBs); the next
group-5 lever is `mhitm-ad` (42 rows).

**Update (Wave 270):** the wet-towel damage bonus + the stagger verb
landed -- the C 1358-1373 `is_wet_towel` arm of `hmon_hitmon_misc_obj`
(the `spe`-based bonus, the iron-golem doubling, the uncapped re-roll,
the `dryit` lottery) + the C 1872-1875 dryit tail (`dry_a_towel` after
the hit message, its message as a MessageEvent); and the NEW
`core/mondata.stagger` / `locomotion` (mondata.c 1366-1407, the
locoverbs tables) wired into the C 1578-1580 stagger line
(`makeplural(stagger(...))`).  Plus the STALE 1825-1826 jousting-tail
row deleted (Wave 269 closed it in arithmetic but the docstring row
survived).  8 pins, FOUR mutations CAUGHT, suite 5171 green + 64
skipped, ledger 1656 -> 1653 rows / 414 tokens (3 closed; the
`hero-weapon` token stays, 21 rows).

**Update (Wave 274):** the nohandglow / umconf melee-drain family
landed -- C's `hmon_hitmon` umconf arm (uhitm.c 1911-1918) +
`nohandglow` (6314-6337): `_nohandglow` (the drain message ladder +
the `u.umconf--` write) + `_resists_spbook` (C's
`resist(mon, SPBOOK_CLASS, 0, NOTELL)` mr lottery, the
scrolls._resists_magic_blast shape) + the `_hmon_hitmon` arm (the
silent confusion StatusEvent + C's "appears confused." line).  This
COMPLETES the confuse-monster scroll loop (read -> glowing hands ->
melee hit drains + confuses).  4 rows CLOSED (`1911-1918`,
`6314-6337`, the two `umconf-drain` rows) -> 1 row OPENED (`1915 --
needs mon-stun`); the `umconf-drain` token RETIRED to LANDED_SYSTEMS:
ledger 1668 -> 1665 rows / 414 -> 413 tokens; 13 `hero-weapon` rows
stand.  12 pins, FOUR mutations CAUGHT; zero draw-stream shift; suite
5213 green + 64 skipped.

**Update (Wave 273):** the passive / passive_obj hero defences landed
-- C's `passive` (uhitm.c 5864-6120, the largest single function in
uhitm.c) + `passive_obj` (6126-6195) and the hitum call sites 787-789
/ 808-811: `_passive_events` (an intents producer; the damage rides
typed DamageEvents, the Gulpmu precedent; the petrification rides
`do_stone_u`; the stun rides `apply_stun`).  The AD_FIRE/ACID/RUST/CORR
object arms, the acid splash, the AD_STON gate chain, the AD_MAGM
missiles, the AD_ENCH gates, the live half (rn2(3): the PLYS / COLD /
FIRE / ELEC / STUN arms).  17 named-skip rows replace the two big rows
(the token set UNCHANGED; the `passive` token keeps its 8 kick.py
rows): ledger 1653 -> 1668 rows / 414 tokens; 14 `hero-weapon` rows
stand.  10 pins, FOUR mutations CAUGHT; the draw-stream shift
re-grounded 17 pre-existing pins; suite 5201 green + 64 skipped.

**Update (Wave 272):** the misc_obj per-object arms landed -- FIVE of
`hmon_hitmon_misc_obj`'s per-object arms (uhitm.c 1130-1340: the
mirror shatter 1130-1141, the petrifying corpse touch 1151-1176, the
garlic flee 1259-1264, the cream pie / blinding venom blind arm
1265-1318, the acid venom arm 1319-1340), `_hmon_hitmon_misc_obj` now
an effect-yielding producer threaded through `_hmon_hitmon_do_hit` /
`_hmon`.  TWO fidelity fixes (C wins): the mirror's `useup` (not
`useupall` -- C 1134 decrements a stacked mirror) and the pie's
stacked-melee `An(singular(obj))` article (C 1283-1284); the
resists_ston mutation check exposed the doreturn-vs-`break` defect
(C 1162-1163 falls through with dmg 1) -- fixed.  The old single
ledger row 1118-1383 SPLIT into the camera row (1142-1150, needs
`release_camera_demon`) + the egg row (1186-1258, needs `stale_egg`):
ledger 1652 -> 1653 rows / 414 tokens; 17 `hero-weapon` rows stand.
11 pins, FIVE mutations CAUGHT, suite 5191 green + 64 skipped.

**Update (Wave 269):** the steed joust family landed -- `joust()`
(uhitm.c 2097-2129: the Stunned head, the wielded-lance sanity check,
the P_SKILL ladder with the two-weapon degradation, the `rn2(5) <
skill_rating` odds), the 1041-1047 joust gate in weapon_melee, the
`hmon_hitmon_jousting` 2d(10|2) bonus + the "You joust ..." line +
the conduct record (1540-1567) and the 1825-1826 jousting tail;
6 pins, BOTH gate mutations CAUGHT, suite 5163 green + 64 skipped,
ledger 1654 -> 1656 rows / 414 tokens (4 closed / 5 opened).

**Update (Wave 268):** the first `hero-weapon` row family landed --
the never-hit-with-wielded-weapon conduct: `You.uconduct` (the C
`struct u_conduct`), known_hitum's weaphit counter (616-617 + the
Vorpal restore 638-639), hmon_hitmon's first-hit gate (1834-1844) and
the `first_weapon_hit` livelog record (1962-1989, over the new
`core/objnam.simpleonames`); 5 pins, the gate mutation CAUGHT,
suite 5157 green + 64 skipped, ledger 1656 -> 1654 rows / 414 tokens.

**Update (Wave 237):** the monster-vs-monster attack-type family LANDED
-- `core/adarms.py` (the uhitm.c 2280-4832 `mhitm_ad_*` arms: 25 arms +
`HitmonData` + `mhitm_adtyping` + `mgc_atk_negated` + the new
`DrainLifeEvent` / `rules.apply_drain_life`), wired through `mhitm.py`'s
`_mdamagem`.  The 15 arms needing machinery the port has not got keep
their `mhitm-ad` rows in `core/uhitm.py`; the `adtyp-arms` token retired.
Ledger **1749 -> 1730 rows, 415 tokens**; suite **4827 passed, 64
skipped**.

**Update (Wave 238):** the elemental mhitm trio LANDED --
`core/adarms.py`'s `_ad_fire` / `_ad_cold` / `_ad_elec` (uhitm.c
2520-2739's mhitm halves) plus `mondata.on_fire` (mondata.c 1411-1445)
and `monmove.golemeffects` (mon.c 5753-5780).  Three `mhitm-ad` rows
CLOSED (fire / cold / elec) and TWO rows opened in `core/adarms.py`'s
docstring for the deferred disjuncts (`resistances` = `defended()`,
`display` = `shieldeff`): **1730 -> 1729 rows, 415 tokens stand**.  14
new pins in `tests/test_adarms.py`; mypy / flake8 / black clean.  The
`mypy_check__run_pytest` tool was DOWN that session, so the whole-suite
run is the next session's step 0.

**Update (Wave 239):** the mhitm status pair + the negation message
LANDED -- `core/adarms.py`'s `_ad_slow` (uhitm.c 3651-3687) and
`_ad_tlpt` (2858-2955) (the mhitm halves) plus `mgc_atk_negated`'s
`verbosely` third parameter ("avoids harm.", C 90-95) wired at the five
C-TRUE call sites (plys / drli / fire / cold / elec).  Two `mhitm-ad`
rows CLOSED (slow / tlpt) and ONE row opened in `core/adarms.py`'s
docstring for the slow arm's deferred `defended(mdef, AD_SLOW)` gate
(the standing `resistances` token): **1729 -> 1728 rows, 415 tokens
stand**.  9 new pins in `tests/test_adarms.py`; mypy / flake8 / black
clean.  The `mypy_check__run_pytest` tool was DOWN again, so the
whole-suite run is the next session's step 0 (expect 4841 + 9 = 4850
passed, 64 skipped).

**Update (Wave 240):** the curse arm LANDED -- `core/adarms.py`'s
`_ad_curs` (uhitm.c 3014-3096's mhitm half: the gremlin daylight gate,
the `rn2(10)` cancel + `mdef.mcan` + STRAT_WAITFORU clear, the
`were_change` delegation, the clay-golem kill, the laughter / chuckles
line) + the `AD_CURS` dispatch entry.  ONE `mhitm-ad` row CLOSED (the
curs row in `core/uhitm.py`) and TWO rows opened in `core/adarms.py`'s
docstring (`deafness` for the !Deaf gate, `pet-sadness` for the mtame
gloom line -- both standing tokens): **1728 -> 1729 rows, 415 tokens
stand**.  The owed Wave 238/239 suite run found 3 failures, all
re-grounded to C (the two pyrolisk gaze draw budgets and the dead
`_ad_tlpt` clamp), and the owed Wave 239 mutation checks ran (5 gates;
2 survived -> 3 pins strengthened).  Whole suite **4860 passed, 64
skipped**; mypy / flake8 / black clean.  The `mhitm-ad` queue keeps 9
rows: dren / sgld / drin / slim / poly / do_stone_u / dgst / sedu /
ssex.

**Update (Wave 241):** the polymorph arm LANDED -- `core/adarms.py`'s
`_ad_poly` (uhitm.c 3728-3774's mhitm half) + `_mon_poly` (mhitm.c
1121-1207, the monster-vs-monster half of `mon_poly`) + the `AD_POLY`
dispatch entry.  ONE `mhitm-ad` row CLOSED (the poly row in
`core/uhitm.py`) and FOUR rows opened in `core/adarms.py`'s docstring
(`display` / `resistances` / the NEW `cham` / `hero-weapon`): **1729 ->
1732 rows, 415 -> 416 tokens**.  10 new pins in `tests/test_adarms.py`;
the cham-gate mutation SURVIVED once (a chameleon is a shapeshifter) ->
a strengthened pin caught it.  Whole suite **4870 passed, 64 skipped**;
mypy / flake8 / black clean.  The `mhitm-ad` queue keeps 8 rows: dren /
sgld / drin / slim / do_stone_u / dgst / sedu / ssex.

**Update (Wave 242):** the slime arm LANDED -- `core/adarms.py`'s
 `_ad_slim` (uhitm.c 3525-3600's mhitm half: the always-spent negation
 `rn2(10)`, the `!rn2(4) && !slimeproof` gate, the forced
 `newcham(mdef, &mons[PM_GREEN_SLIME])` with C's `gv.vis && canseemon`
 ncflags reduced to the port's `can_see` stand-in, the WAITFORU clear,
 the death re-reads, M_ATTK_HIT and the zeroed damage) + the `AD_SLIM`
 dispatch entry.  ONE `mhitm-ad` row CLOSED (the slim row in
 `core/uhitm.py`) and TWO rows opened in `core/adarms.py`'s docstring
 (both standing tokens: `hero-weapon` for the arm's mhitu half 3553-3574,
 `vision` for the ncflags canseemon half 3583): **1732 -> 1733 rows, 416
 tokens stand**.  6 new pins in `tests/test_adarms.py`; five mutation
 gates run, ALL caught.  Whole suite **4876 passed, 64 skipped**; mypy /
 flake8 / black clean.  The `mhitm-ad` queue keeps 7 rows: dren /
 sgld / drin / do_stone_u / dgst / sedu / ssex.

**Why this plan exists.**  The per-system `PLAN-*.md` files are deep
where the port has been deep (`PLAN-SPLEV.md`, `PLAN-THROW.md`,
`PLAN-BREATH.md`, ...), but the *surface* measured by
`nethack_index/NETHACK-SOURCE-GROUPS.md` (131 C files in 24 groups) is
very uneven: some groups are faithful down to the RNG draw, others have
no module at all (`save.c`, `options.c`, `role.c`, `cmd.c`, `dig.c`,
`mcastu.c`, `quest.c`, `pray.c`, `artifact.c`, `pline.c`, ...).

The goal of this plan is **not** to close the 1679 named skips.  It is
to give **every source group a home**: a module, its state, an entry
point, a way to reach it, a test, and a `SKIP:` ledger row for what it
defers.  Once every group has an address, the deep work can be
scheduled per system without re-discovering the map.

---

## 1. Scope

**In scope**

- a `core/<c-file>.py` module (or a named home in an existing module)
  for every C file in the 24 groups that has none today;
- the state fields the group needs on `World` / `Monster` / `You` /
  `Item` / `Map` (`core/types.py`);
- the entry points — the C function names, or the port's rename named in
  the docstring (the repo's existing convention, e.g. `core/zap.py`);
- a reachable call path (a `step()` arm, a `Command` in
  `core/commands.py`, or a documented caller);
- a `tests/test_<module>.py` with at least one pin per entry point;
- a `SKIP:` row per deferred branch (the ledger grammar,
  `HANDOFF.md` §3.3), and the `KNOWN_NEED_TOKENS` bookkeeping;
- the doc sync: `ARCHITECTURE.md`'s map, `nethack_index/INDEX.md`
  regeneration, `CHANGES.md` wave entries.

**Out of scope (stays named)**

- the semantics of the 1679 standing skips — each belongs to its own
  system's plan;
- the remaining special levels (PLAN-SPLEV phase 10: the 9 Gehennom
  files, the fillers, the Planes);
- the deliberate Python replacements: **group 23** (the Lua binding
  layer `nhlua.c` / `nhlobj.c` — replaced by `core/des.py` +
  `core/selection.py`) and **`windows.c`** (the platform layer — the
  `ui/` package).

---

## 2. The measurement (what is "already ported")

The index's own ledger (`nethack_index/ledger/port_status.json`,
2026-10-28) predates Waves 149-185 — it still reports 100 `none` files.
The numbers below were **re-measured on 2026-12-20** from
`nethack_index/symbols/_index.json` (5,235 C function names in 131
files) against the current tree (199 Python files under `core/`,
`core/levels/`, `ui/` plus `main.py`; 2,035 `def`s):

- **exact** — share of the C file's function names that exist as a
  Python `def` of the *same name* (strong evidence, low recall — the
  port deliberately renames: C `dobuzz` → `zap.py`, `dungeon.c` →
  `core/dungeon.py`'s own names);
- **any** — share that appear as an identifier anywhere in pyhack
  (docstring cross-references count: an **upper bound**, not proof of
  behaviour).

Treat the two columns as ends of a range; the **home** column is the
verdict that matters (a module that exists and is tested).

## 3. The gap matrix (24 groups + the 3 unfiled files = 131)

`fn` = C functions; `ex` = exact-name match %; `any` = identifier match %.
Verdict: **DEEP** = the group's main systems exist and are tested (named
skips only); **PARTIAL** = a home exists for part of the group, a
substantial part has none; **MISSING** = no module at all;
**N/A** = deliberately replaced.

| # | group | C files | fn | ex% | any% | home today | verdict |
|---|---|---|---|---|---|---|---|
| 1 | Core Game Loop & Entry | allmain, decl | 21 | 9.5 | 33 | `main.py`, `core/step.py`, `core/worldgen.py` | PARTIAL — no `newgame` / `moveloop_core` |
| 2 | RNG & utilities | rnd, isaac64, hacklib, strutil, alloc | 92 | 20.7 | 57.6 | `core/rnd.py`, `isaac64.py`, `hacklib.py`, `hacklib_inflection.py` | PARTIAL — `strutil.c` (pmatch) missing |
| 3 | Player & attributes | u_init, attrib, invent, objnam, botl, display | 412 | 20.1 | 43.4 | `invent.py`, `objnam.py`, `display.py`, `vision.py`, `energy.py`, `u_init.py`, `attrib.py`, `botl.py` | DEEP — `u_init.c` (Wave 209) and `botl.c` (Wave 210) landed; named skips only |
| 4 | Movement & navigation | hack, do, stairs, teleport, getpos, detect | 258 | 17.8 | 42.6 | `step.py`, `stairs.py`, `teleport.py`, `getpos.py`, `detect.py`, `doors.py` | PARTIAL — the hero teleport landed (Wave 204) and `core/getpos.py` the coordinate prompt's data model (Wave 211); the prompt loop (`getpos`) + its six caller rows are the open piece |
| 5 | Combat | uhitm, mhitu, mhitm, weapon, wield, ball, explode | 250 | 42.8 | 89.6 | `uhitm.py`, `mhitu.py`, `mhitm.py`, `weapon.py`, `wield.py`, `ball.py` | DEEP — `ball.c` landed (Wave 203); named skips only |
| 6 | Monster system | monst, mon, makemon, monmove, mondata, were, worm | 321 | 28.0 | 59.2 | `monst*.py`, `makemon.py`, `monmove.py`, `mondata.py`, `were.py`, `worm.py` | DEEP — `were.c` (Wave 199) and `worm.c` (Wave 201) landed; named skips only |
| 7 | Special monster AI | dog, dogmove, steed, minion, muse, mplayer | 121 | 20.7 | 43.8 | `dogmove.py`, `tame.py`, `muse.py`, `mplayer.py`, `minion.py`, `steed.py` | DEEP — `minion.c` (Wave 200) and `steed.c` (Wave 202) landed; named skips only |
| 8 | Ranged & spellcasting | mcastu, mthrowu, mplayer | 60 | 35.0 | 60.0 | `mthrowu.py`, `bhit.py`, `zap.py`, `mcastu.py` | DEEP — `mcastu.c` landed (Wave 198); the deferred mcastu arms are ledger rows |
| 9 | Items & objects | mkobj, o_init, objects, potion, spell, zap, read, write, engrave | 422 | 16.1 | 45.7 | `mkobj.py`, `o_init.py`, `objects*.py`, `zap.py`, `scrolls.py`, `spells.py`, `potions.py`, `engrave.py` | PARTIAL — `write.c` missing; potion/spell thin |
| 10 | Equipment & wearables | do_wear, worn, do_name, artifact | 239 | 18.0 | 45.6 | `worn.py`, `rings.py`, `props.py` | PARTIAL — `artifact.c`, `do_name.c` missing |
| 11 | Traps & terrain | trap, dig, dbridge, fountain, lock | 227 | 5.3 | 27.8 | `traps.py`, `lock.py`, `doors.py` | PARTIAL — `dig.c`, `fountain.c` missing |
| 12 | Player actions & commands | cmd, apply, eat, pickup, dothrow, dokick, sit, iactions | 444 | 14.2 | 30.2 | `pickup.py`, `throw.py`, `kick.py`, `hunger.py`, `commands.py` | PARTIAL — no `cmd.py`, `apply.c`, `sit.c`, `iactions.c` |
| 13 | Dungeons & level gen | dungeon, mklev, mkmap, mkmaze, mkroom, extralev, sp_lev, region, vault, rect | 480 | 36.5 | 68.8 | `dungeon.py`, `mklev.py`, `mkmap.py`, `mkmaze.py`, `mkroom.py`, `des.py`, `splev.py`, `selection.py`, `mapfrag.py`, `region.py` | DEEP — `extralev.c` missing; vault guard named skip |
| 14 | Quest system | quest, questpgr | 44 | 0.0 | 2.3 | — | **MISSING** (the 65 level programs exist; the system does not) |
| 15 | Prayer, religion, rumors | pray, priest, rumors, music | 99 | 6.1 | 30.3 | `core/priest.py` | PARTIAL — `pray.c`, `rumors.c`, `music.c` |
| 16 | Messages & UI display | pline, rip, track, pager, drawing, symbols, glyphs, coloratt, sounds | 225 | 2.2 | 15.1 | `events.MessageEvent`, `glyph.py`, `track.py` | **MOSTLY MISSING** |
| 17 | Shop & economy | shk, shknam | 157 | 24.2 | 70.1 | `shk.py`, `shknam_data.py` | DEEP |
| 18 | Player state & status | exper, timeout, polyself, light, bones | 142 | 9.9 | 26.1 | `experience.py`, `polymorph.py`, `energy.py` | PARTIAL — `timeout.c`, `light.c`, `bones.c` missing |
| 19 | Save / load | save, restore, revision, sfbase, sfstruct, dlb | 208 | 0.0 | 1.0 | — | **MISSING** |
| 20 | Config & platform | options, sys, cfgfiles, files, earlyarg, windows | 508 | 0.0 | 0.4 | — (`windows.c` → `ui/`) | **MISSING** |
| 21 | Endgame & special modes | wizard, wizcmds, end, report, topten | 133 | 0.0 | 6.0 | `events.GameOverEvent` only | **MISSING** |
| 22 | Role & alignment data | role, calendar, date | 60 | 16.7 | 20.0 | `calendar.py` | **MISSING** (`role.c`, `date.c`) |
| 23 | Lua integration | nhlua, nhlobj, nhlsel, selvar | 179 | 2.2 | 28.5 | `selection.py` (nhlsel/selvar) | **N/A** — Lua is replaced |
| 24 | Minor utilities | mdlib, mail, nhmd4, version, utf8map | 53 | 0.0 | 1.9 | — | **MISSING** |
| — | (unfiled) | vision.c | 24 | 66.7 | 83.3 | `core/vision.py` | DEEP |
| — | (unfiled) | insight.c | 46 | 0.0 | 4.3 | — | **MISSING** |
| — | (unfiled) | steal.c | 16 | 12.5 | 50.0 | `uhitm.py` (partial) | PARTIAL |

**Read the numbers with care.**  `exact` under-reads where the port
renamed (`dungeon.c` 13 % exact — `core/dungeon.py` exists; `uhitm.c`
22 % exact but 98 % any).  `any` over-reads — a docstring mention counts
as a hit (`trap.c` 29 %, `eat.c` 35 %).  And a single C file can span
several pyhack modules, or several C files may share one (the port's
"one C function, one home" rule is a *goal*, not yet a fact:
`ARCHITECTURE.md` item 9).

---

## 4. What "skeleton" means (the acceptance bar)

A source group is **skeleton-complete** when all seven hold:

1. **A home.**  Every C file in the group is named in the docstring of a
   `core/*.py` module (the existing "port of src/x.c" convention: e.g.
   `core/traps.py` names `src/trap.c`).
2. **The data.**  The types / constants / tables the C file owns live in
   `core/types.py`, `core/*_defs.py` or the module itself (the
   `*_defs` / `*_data` / API split the repo already uses).
3. **The entry points.**  The module exposes the C file's main entry
   points as functions (same names where practical; a rename says so).
   A "skeleton" function is one that does the common path for real and
   returns the C-shaped answer — not a `NotImplementedError`.
4. **The state.**  Any state the group needs has a field on
   `World` / `Monster` / `You` / `Item` / `Map` (no module-level
   globals — the architecture rule).
5. **The call path.**  It is reachable: a `step()` arm, a `Command`
   dataclass in `core/commands.py`, or a documented caller from a
   landed system.  A dead module is not a skeleton.
6. **A pin.**  `tests/test_<module>.py` exists and pins each entry
   point's observable (the die boundaries where a draw is involved —
   the repo's mutation-check discipline, HANDOFF §3.4).
7. **The ledger.**  Every branch the skeleton does not implement has a
   one-line `SKIP: <c file> <span> — needs <token> — <what>` marker;
   a new token goes into `KNOWN_NEED_TOKENS` in
   `tools/list_skips.py`.

A wave that lands a skeleton MUST also: `mypy` clean, `flake8` /
`black` clean, whole suite green, no `NotImplementedError` stubs
without a reason, `nethack_index/INDEX.md` regenerated, `ARCHITECTURE.md`
module map and `CHANGES.md` updated.

---

## 5. The plan — Wave 0 plus eight skeleton waves, dependency-ordered

The ordering follows `NETHACK-SOURCE-GROUPS.md`'s own
"Suggested Conversion Order", collapsed onto what is actually missing.
Effort is about sessions: **S** ≈ a small wave, **M** ≈ a normal wave,
**L** ≈ 2-3 waves.

### Wave 0 — re-measure the index  (S, docs only)

The committed ledger (`nethack_index/ledger/port_status.json`) predates
Waves 149-185: it still says 100 files `none`, 30 `partial-subset`,
1 `stub-complete`.  Re-run `python nethack_index/tools/generate_index.py`
and commit the refreshed `INDEX.md` / ledger / `drift.md` (and add this
plan's `PLAN-SKELETON.md` row to `done/README.md` only when a plan is
archived — a new plan lives in the repo root).  No code change.

### Wave 1 — Foundation utilities and the role data  (S/M)

*Groups 2, 22, 3 (part), 24 (part).*  Everything else reads these.

| new module | C file | entry points to skeleton | why first |
|---|---|---|---|
| `core/strutil.py` | `strutil.c` (9 fn) | `pmatch`, `pmatchi`, `pmatch_internal`, `strbuf_*` | pattern matching for prompts / option names / `do_name` / `cmd` — today **zero** occurrences of `pmatch` in the tree |
| `core/role.py` | `role.c` (47 fn) | the role/race/align/gender tables, `ok_role`/`ok_race`/`ok_align`/`ok_gend`, `pick_*`/`rand*`, `genl_player_selection`, `plnamesuffix` | `World.hero_align` exists but is a constant `A_NEUTRAL` — there is no role/race system at all; `u_init`, prayer, quest, botl, options all need it (**LANDED Wave 208**: the tables, validators, pickers, filters, prompt text, `role_init`, `Hello`/`Goodbye`, `role_if`/`race_if`; the tty selection UI is the `role-menu` rows) |
| `core/u_init.py` | `u_init.c` (17 fn) | `u_init_role`, `u_init_race`, `u_init_skills_discoveries`, `u_init_misc`, `u_init_inventory_attrs`, `skills_for_role`, `ini_inv*`, `knows_class`/`knows_object`, `pauper_reinit`, `restricted_spell_discipline` | the starting-kit path is hard-coded in `core/worldgen.py` (`_starting_kit`) today (**LANDED Wave 209**: the tables, the 16 inventory functions, `u_init_inventory_attrs` / `u_init_skills_discoveries`; `u_init_misc` is the `newgame` ledger row and `worldgen._starting_kit` stays the demo's pinned kit until `newgame` lands) |
| `core/version.py` | `version.c` + `date.c` + `mdlib.c` | `VERSION_STRING` etc. | trivial; `date.c` and `mdlib.c` are otherwise homeless |
| `core/utf8map.py` | `utf8map.c` (6 fn) | the utf8 map | tiny |
| `core/nhmd4.py` | `nhmd4.c` (4 fn) | md4 hash | tiny (names/locks) |

State: `You.urole` / `You.urace` / `You.ualign` records; `Role` / `Race`
records; `World.hero_role` (currently absent — `hero_align` only).
Tests: `tests/test_role.py`, `test_u_init.py`, `test_strutil.py`.

### Wave 2 — Attributes, status, messages, time  (M/L)

*Groups 3 (rest), 18, 16, and the message half of everything.*

| new module | C file | entry points to skeleton |
|---|---|---|
| `core/attrib.py` | `attrib.c` (34 fn) | `acurr`/`acurrstr`, `exercise`/`exerchk`/`exerper`, `adjattrib`, `gainstr`/`losestr`, `adjalign`/`uchangealign`, `setuhpmax`/`minuhpmax`, `set_moreluck`/`stone_luck`, `init_attr`, `role_abil`, `restore_attrib` |
| `core/botl.py` | `botl.c` (77 fn) | the status-line data (`blstats`): `do_statusline1`/`2`, `describe_level`, `exp_percent*`, the condition bits (`conditionbitmask2str`, `parse_condition`), `botl_score` — the status line lives in `ui/console.py` today; `core` has no data model for it (**LANDED Wave 210**: the field / condition tables, the rank / percentage / condition-name helpers, `botl_score`, `describe_level`, `do_statusline1` / `do_statusline2` — painted by `ui/console.py`; the windowport status update + the hilite option parser are ledger rows) |
| `core/timeout.py` | `timeout.c` (54 fn) | the timer queue: `insert_timer`/`remove_timer`/`peek_timer`, `run_timers`/`nh_timeout`, the object timers (`begin_burn`/`end_burn`, `burn_object`, `hatch_egg`, `attach_egg_hatch_timeout`, `attach_fig_transform_timeout`), the dialogue table, `save_timers`/`restore_timers` |
| `core/light.py` | `light.c` (29 fn) | `new_light_source`/`del_light_source`, `do_light_sources`, `obj_sheds_light`/`obj_is_burning`, `candle_light_range`, `show_transient_light` |
| `core/pline.py` | `pline.c` (31 fn) | the message layer: `pline`/`vpline`/`You`/`You_hear`/`You_see`/`You_cant`/`pline_The`/`verbalize`/`impossible`, message history, `Norep` |
| `core/insight.py` | `insight.c` (46 fn) | `enlightenment`, `show_achievements`, `achieve_rank`, `attrval`, `cause_known` |
| `core/sounds.py` | `sounds.c` (44 fn) | `domonnoise`, `dotalk`, `dosounds`, `maybe_gasp`, `growl`, `beg`, the sound-effect names |

State: `World.timers` (the C timer list), `World.light_sources`,
`You` attribute-exercise counters (`exer`/`exerper`), message history.
`core/pline.py` is the natural home for the `MessageEvent` producer
(one event per `pline` call, the C formatting vocabulary).

### Wave 3 — Commands and the missing player actions  (M/L)

*Group 12 (rest), 11 (rest), 4 (part).*

| new module | C file | entry points to skeleton |
|---|---|---|
| `core/cmd.py` | `cmd.c` (148 fn) | the command table (`cmdlist` / `extcmdlist`: key → command), `get_count`, the command queue, `cmdname_from_func`/`key2txt`, the extended-command names (`#kick`, `#loot`, ...) — the key→Command mapping lives in `ui/console.py` and `ui/web/server.py` today (twice); a shared table is the "one home" win |
| `core/apply.py` | `apply.c` (76 fn) | `doapply` — the tool dispatcher: `use_pick_axe` → `dig`, the instrument → `music`, the leash, the camera, the bag of tricks, the horn, ... (`ApplyCommand` exists but only routes lockpicks) |
| `core/dig.py` | `dig.c` (38 fn) | `use_pick_axe`/`use_pick_axe2`, `dig`, `dig_check`, `digactualhole`, `dighole`, `holetime`, `bury_an_obj`/`bury_objs`/`bury_you`, `dig_up_grave`, `liquid_flow`, `mdig_tunnel`, `zap_dig`, `unearth_objs` |
| `core/fountain.py` | `fountain.c` (16 fn) | `drinkfountain`, `dipfountain`, `dowaternymph`, `dowatersnakes`, `dowaterdemon`, `dofindgem`, `dogushforth`, `dryup`, `breaksink`, `drinksink`, `dipsink` |
| `core/dbridge.py` | `dbridge.c` (28 fn) | the drawbridge/portcullis state machine (`open_drawbridge`, `close_drawbridge`, `open_portcullis`, `close_portcullis`, `destroy_drawbridge`, `is_opening`, ...) — `des.drawbridge` writes the map square; the mechanic is unported |
| `core/sit.py` | `sit.c` (7 fn) | `dosit`, `throne_sit_effect`, `special_throne_effect`, `take_gold`, `lay_an_egg`, `rndcurse`, `attrcurse` (a 5.0 feature) |
| `core/iactions.py` | `iactions.c` (5 fn) | `itemactions`, `ia_addmenu`, the two classification helpers (a 5.0 feature) |

Also in this wave: the **hero teleport** half of `teleport.c` (`dotele`,
`tele`, `level_tele`, the teleport-trap destination) — `core/teleport.py`
today is the monster `rloc`/`rloc_to`/`mnexto` subset only; and
`core/getpos.py` (the 22-function `getpos.c` "pick a coordinate"
dialog — the port has no `getpos` at all; the `ui/` prompt layer is
where it would be rendered, `core` is where the answer is consumed).

### Wave 4 — Items, equipment, artifacts  (M)

*Groups 9 (rest), 10 (rest), 5 (rest).*

| new module | C file | entry points to skeleton |
|---|---|---|
| `core/artifact.py` | `artifact.c` (76 fn) | `init_artifacts` + the artifact table, `artifact_hit`, `artifact_light`/`arti_light_radius`, `arti_reflects`/`arti_immune`/`confers_luck`, `arti_speak`, `doinvoke`/`arti_invoke`, `artifact_name`/`artiname`, `exists_artifact`/`find_artifact`/`get_artifact`, `artifact_origin`, `disp_artifact_discoveries` |
| `core/do_name.py` | `do_name.c` (57 fn) | `do_oname`/`oname`/`alreadynamed`/`name_from_player` (object naming), `do_mname` (monster naming), `new_mgivenname`/`new_oname`, `corpse_xname`'s input half, `shk_name` |
| `core/write.py` | `write.c` (4 fn) | `dowrite`, `write_ok`, `cost`, `new_book_description` — the writing command has no entry point at all today |
| `core/ball.py` | `ball.c` (21 fn) | `placebc`/`unplacebc`, `drag_ball`, `move_bc`, `ballfall`, `drop_ball`, `bc_order`, `set_bc`, `litter`, `drag_down`, `check_restriction` |
| `core/explode.py` | `explode.c` (8 fn) | `explode`, `explosionmask`, the radius/damage helpers (today `core/scrolls.py` has one `explode_fire` arm) |

And the **thin homes to fill in**, not new modules:

- `core/potions.py` (185 lines) vs `potion.c` (66 fn, 1.5 % exact) — the
  quaff path only; the dip/mix/misc entries (`dip_into`, `H2Opotion_dip`,
  `drink_ok`, `make_hallucinated`, `split_mon`, `toggle_blindness`, ...)
  are the skeleton to add;
- `core/spells.py` (344 lines) vs `spell.c` (43 fn, 0 % exact) — the
  caster half is in `zap.py`; add the `spelleffects` / spell-memory /
  `study_book` entry points;
- `core/zap.py` (1,969 lines) vs `zap.c` (85 fn, 12.9 % exact) — ported
  deep by name-different functions; the remaining zap-case entries are
  skeleton rows;
- `core/scrolls.py` (3,863 lines) vs `read.c` (62 fn, 19.4 % exact) —
  the 15-of-22 scroll effects are in; name the rest;
- `core/engrave.py` (99 lines) vs `engrave.c` (34 fn, 14.7 % exact) —
  the minimal create/look-up/delete model; add the writing/reading
  entry points (`engr_at`, `make_engr_at`, `del_engr_at`, `read_engr`).

### Wave 5 — Monsters: the missing special types  (M)

*Groups 6 (rest), 7 (rest), 8 (rest).*

| new module | C file | entry points to skeleton |
|---|---|---|
| `core/were.py` | `were.c` (8 fn) | `were_change`, `you_were`/`you_unwere`, `were_summon`, `set_ulycn`, `new_were`, `counter_were`, `were_beastie` |
| `core/worm.py` | `worm.c` (28 fn) | the long-worm segments: `initworm`, `worm_move`/`worm_nomove`, `place_wsegs`, `cutworm`, `shrink_worm`, `wormgone`, `wormhitu`, `toss_wsegs`, `count_wsegs`, `wseg_at`, `detect_wsegs`, `see_wsegs` |
| `core/mcastu.py` | `mcastu.c` (26 fn) | `castmu`, `choose_monster_spell`, `mcast_spell`, the 16 `mcast_*` effect entries (`mcast_lightning`, `mcast_fire_pillar`, `mcast_geyser`, `mcast_summon_mons`, `mcast_clone_wiz`, `touch_of_death`, ...), `buzzmu` |
| `core/steed.py` | `steed.c` (15 fn) | `mount_steed`/`dismount_steed`, `doride`, `can_ride`, `can_saddle`, `use_saddle`, `put_saddle_on_mon`, `landing_spot`, `exercise_steed`, `kick_steed`, `stucksteed` |
| `core/minion.py` | `minion.c` (14 fn) | `summon_minion`, `demon_talk`, `bribe`, `dlord`/`dprince`/`llord`/`lminion`, `ndemon`, `gain_guardian_angel`, `lose_guardian_angel`, `monster_census` |
| `core/muse.py` | `muse.c` (45 fn, 9 % today) | the item-use AI: `m_use_offensive`, `m_use_defensive`, `m_use_misc`, the `use_*` entries |

### Wave 6 — The world: extra levels, vault guard, quests, prayer, music  (M/L)

*Groups 13 (rest), 14, 15 (rest).*

| new module | C file | entry points to skeleton |
|---|---|---|
| `core/extralev.py` | `extralev.c` (6 fn) | `makeroguerooms`, `makerogueghost`, `miniwalk`, `roguecorr`, `roguejoin`, `corr` (the classic Rogue level) |
| `core/vault.py` | `vault.c` (25 fn) | the vault guard: `gd_move`, the `fakecorr` corridor bookkeeping, `paygd`, `clear_fcorr`, `restfakecorr`, `setgd`, `in_vault`, `gd_sound` — the *level* side (the 2×2 room, `makevtele`) is already in `core/mklev.py` |
| `core/quest.py` | `quest.c` (22 fn) | `quest_talk`/`quest_chat`, `leader_speaks`, `nemesis_speaks`, `chat_with_guardian`, `prisoner_speaks`, `on_start`/`on_locate`/`on_goal`, `finish_quest`, `is_pure`, `ok_to_quest`, `expulsion` |
| `core/questpgr.py` | `questpgr.c` (22 fn) | the quest text expansion — `nethack_index/NETHACK-CONVERSION-QUEST-PLAN.md` is the data/template plan (quest.lua → table + `%X` substitution) |
| `core/rumors.py` | `rumors.c` (17 fn) | `outrumor`, `outoracle`, `getrumor`, `doconsult`, `init_rumors`, `rumor_check` |
| `core/music.py` | `music.c` (14 fn) | `do_play_instrument`, `do_improvisation`, `charm_snakes`, `charm_monsters`, `calm_nymphs`, `awaken_monsters`, `put_monsters_to_sleep`, `do_earthquake`, `do_pit`, `obj_to_instr` |
| `core/pray.py` | `pray.c` (45 fn) | the prayer surface behind the existing `core/priest.py` `do_pray`/`do_offer` (today 6 landed names): `can_pray`, `prayer_done`, `critically_low_hp`, `stuck_in_wall`, the altar-wrath arms |

Also: generalise `core/region.py` (507 lines, the gas-cloud subset of
`region.c`'s 38 fn) — regions as first-class level state (the
`World.regions` list exists; the generic region create/remove/expire
entry points are the skeleton).

### Wave 7 — Persistence, options, endgame, and the loop  (L)

*Groups 19, 20, 21, 1, 24 (rest).*

| new module | C file | entry points to skeleton |
|---|---|---|
| `core/save.py` + `core/restore.py` | `save.c` (26), `restore.c` (33) | a **Python-native** serializer (`world → dict → json`) — the C binary `sfbase.c`/`sfstruct.c` field layer is *not* the target (a Python rewrite: no version uplift, no `revision.c`); the contract is "save → restore round-trips the full World" |
| `core/options.py` | `options.c` (238 fn) + `cfgfiles.c` (103) + `sys.c` + `earlyarg.c` + `files.c` (70) | the option table + defaults (`opt_*`), the rc-file parser (a small subset), the `--flag` table; `World.options` (today: a handful of ad-hoc `World` fields such as `autopickup`, `pickup_types`) |
| `core/end.py` | `end.c` (30) + `report.c` (10) + `topten.c` (24) | game over: `done`, `done_intro`/`done_stuff`, the death report, the score/`topten` record (the `GameOverEvent` exists; the rest has no home) |
| `core/wizard.py` | `wizard.c` (21) + `wizcmds.c` (48) | wizard mode: `wiz_*` commands, `wiz_level_tele`, `wiz_kill`, `wiz_identify`, `wiz_genesis`, `wiz_flip_level`, the sanity checks |
| `core/allmain.py` | `allmain.c` (17 fn) | `newgame`, `moveloop_core` (the turn clock: `svm.moves`, movement, `gethungry`, timers), `welcome` — `main.py` is a 40-line loop; `step()` is one turn |
| `core/mail.py` | `mail.c` (10 fn) | the mail daemon skeleton |

Also: `core/bones.py` (`bones.c`, 16 fn — `savebones`, `getbones`,
`can_make_bones`, `resetobjs`; the small `bones.c` skeleton can ride
with save/restore), and the `decl.c` mapping (4 fn — the C global-state
declarations belong to the `World` fields of `core/types.py`; document
the mapping).

### Wave 8 — Wiring, docs, and the ledger gate  (S, after each wave)

- `core/__init__.py` exports; the `step()` arms for the new commands;
  the `ui/console.py` + `ui/web/server.py` key bindings (driven by the
  Wave-3 `core/cmd.py` table, not duplicated);
- `ARCHITECTURE.md`: the "Old file -> new home" map and the "Suggested
  next steps" queue;
- regenerate `nethack_index/INDEX.md` (`python
  nethack_index/tools/generate_index.py`) — today's committed ledger is
  from 2026-10-28 and stale;
- `CHANGES.md` wave entry; `HANDOFF.md` §2 the current wave only;
- **optional cleanup** (ARCHITECTURE item 9): the `NotImplementedError`
  stubs whose real implementation lives elsewhere — Wave 267 removed
  `core/weapon.py`'s 6 monster weapon-selection stubs (their home is
  `core/mthrowu.py`; the names are gone, not re-delegated), 5 stay
  (the artifact pair + the menu trio); `core/worn.py`'s 16
  `<Type>_on`/`<Type>_off` remain; one C function, one home.

---

## 6. Order and dependencies

```
Wave 1  strutil, role, u_init, version/date/mdlib, utf8map, nhmd4
   │
   ├─► Wave 2  attrib, botl, timeout, light, pline, insight, sounds
   │        │
   │        ├─► Wave 3  cmd, apply, dig, fountain, dbridge, sit, iactions,
   │        │           hero teleport, getpos
   │        │
   │        ├─► Wave 4  artifact, do_name, write, ball, explode
   │        │           (+ potion / spell / zap / read / engrave entry points)
   │        │
   │        ├─► Wave 5  were, worm, mcastu, steed, minion, muse
   │        │
   │        └─► Wave 6  extralev, vault guard, quest, questpgr,
   │                    rumors, music, pray, region
   │
   └─► Wave 7  save/restore, options, end/report/topten, wizard,
               allmain (newgame / moveloop_core), mail, bones
```

Hard prerequisites (the only real ordering constraints):

- **role.c → u_init.c** (`u_init_role` reads the role table);
- **attrib.c → timeout.c / light.c** (both read the ability and the
  `You` fields);
- **artifact.c → do_name.c / objnam.c** (the artifact name goes through
  the naming layer);
- **mcastu.c → mcastu's `mcast_*` need `zap.dobuzz`'s beam engine**
  (already landed: `core/zap.py` has the `dobuzz` walk);
- **quest.c → role.c** (the leader/nemesis are per-role) and
  **questpgr → the quest text data** (the conversion plan in
  `nethack_index/NETHACK-CONVERSION-QUEST-PLAN.md`);
- **save/restore → every state field** (do it last: the serializer has
  to see the final `World` shape).

Cheapest wins first: Wave 1 (role/strutil) and Wave 5 (were/worm/mcastu)
are tiny; Waves 2-4 and 6 are the bulk; Wave 7 is the long one and
should follow the rest.

---

## 7. Cross-cutting rules (the repo's law — do not re-learn)

- **Pure core, events out**: no I/O, no globals; state lives on
  `World` / `Monster` / `You` / `Item` / `Map`; side effects are
  `Event`s returned from `step()` (see `ARCHITECTURE.md` §"The rule").
- **State changes go through the producer → event pattern**; a pure
  compute arm is the exception (no rng, no events).
- **C is ground truth**: where C and a pinned test disagree, C wins and
  the test is re-grounded, with the C span documented at the site.
- **RNG parity**: use `core.rnd.Rng` (`rn2`/`rnd`/`rn1`/`d`, the
  `_rn2` adapters); never `random.Random` on a path C draws through.
  New gated branches are pinned at their die boundary.
- **The skip ledger** (`tools/list_skips.py`, `tests/test_skip_markers.py`):
  one line per deferred branch, single-token `needs`; a new token goes
  into `KNOWN_NEED_TOKENS`; a token whose last row closes goes into
  `LANDED_SYSTEMS` and out of `KNOWN_NEED_TOKENS` in the same commit.
- **A wave is not done** until: suite green, `mypy` clean, `flake8` /
  `black` clean, the mutation check run, docstrings updated,
  `ARCHITECTURE.md` queue still true, `INDEX.md` regenerated,
  `PLAN-*.md` status header in sync.

## 8. Verification gates for this plan

1. Per-wave: `pytest` (whole suite), `mypy`, `flake8`, `black`; the
   mutation check for every new gate.
2. A **skeleton tripwire** (new test, `tests/test_skeleton_coverage.py`):
   every C file of the 24 groups is named in some `core/**/*.py`
   docstring, or is on an explicit `REPLACED` list (group 23's Lua,
   `windows.c`).  This is the mechanical definition of "every group has
   a home" — run it at the end of each wave.
3. `python nethack_index/tools/generate_index.py --check` after the
   ledger is regenerated (Wave 0).
4. `python tools/list_skips.py --check` — no malformed marker.

## 9. What is explicitly NOT in this plan

- Closing the 1679 `SKIP:` rows (Wave 185 baseline) — the per-system
  plans own those (`PLAN-SPLEV.md` phase 10, `PLAN-RING.md`,
  `PLAN-ARMOR.md`, `PLAN-HUNGER.md`, ...);
- the remaining level programs (the Gehennom set, the fillers, the
  Planes — PLAN-SPLEV §6 rows 11-13);
- replacing the demo's pinned 40×20 layout (the generators still build
  40×20; the 80×21 `Map` is a phase-0 item of PLAN-SPLEV);
- a Lua runtime (group 23 is replaced, not ported).
