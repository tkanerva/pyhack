# HANDOFF follow-up lists -- Waves 200-204 (archived Wave 213)

**Wave 204 left these hero-teleport follow-ups** (cheap; the hero
teleport machinery now exists):

- **`tele_restrict` now EXISTS** (`core.teleport.tele_restrict` +
  `noteleport_level`, reading `Map.flags.noteleport`): the standing
  `needs noteleport` rows whose gate is exactly this function are now
  closable -- `monmove.py`'s tengu arm (monmove.c 1843-1844), and
  `minion.py`'s tele_restrict gate (minion.c 304-305).  The unicorn
  NOTONL arms and the stasis-field rows stay.
- **`trap->teledest` / `trap->once`**: the port's Trap carries neither
  -- `tele_trap` / `mtele_trap`'s fixed-destination and once-only
  vault arms are ledger rows (`teleport-traps` / `vaults`).  Adding
  the two fields (des's `lspo_trap` teledest param set) closes four
  rows at once.
- **`mlevel_tele_trap` (the monster level teleport, `migration`)** --
  the monster arm of `_level_teleporter_effect` / `_magic_portal_effect`
  waits on `migrate_to_level`.
- **`level_tele`'s heaven arms** (newlev < 0: the death / escape /
  lifesaving ladder) and its destination fixups (medusa find_hell,
  the Quest clamp, the uninvoked-Sanctum clamp, `get_level`) --
  ledger rows (`lifesaving` / `quests` / `sanctum-endgame`).
- **`dotele`'s spell arm** (C's `castit` -> `spelleffects(
  SPE_TELEPORT_AWAY)`; the new `spells` token) and its y/n prompts
  (`getobj-prompt`).
- **`teleds`'s remaining arms**: switch_terrain (`hero-terrain`),
  fill_pit (`boulders`), the vault guard (`vaults`), nomul(0)
  (`movement-multipliers`), swallowing / mimichide (`swallow` /
  `hiding`), update_player_regions (`region`).
- **`teleport_pet`'s leash arm** -- needs a `Monster.mleashed` field
  (the `leash` token); `u_teleport_mon`'s stasis gate (`noteleport`)
  and engulfing arm (`swallow`).
- **the `in_out_region` gates** of `teleok` / `drop_ball`: the
  `region` token.
- **`rules.teleport_to_floor` is now a misnomer** (it dispatches to
  `tele()` / `u_teleport_mon`): a rename (and its two callers'
  docstrings) is a cheap cleanup.

**Wave 203 left these ball & chain follow-ups** (cheap; the ball-chain
machinery now exists):

- the `needs punishment-ball` rows: `punish`'s `reuse_ball` arm
  (read.c 3023-3024 / 3043's dropy -- no caller passes a ball yet) and
  the `u.uswallow` deferral (read.c 3057);
- the `needs utrap-type` row: `seffect_remove_curse`'s buried-ball
  clasp tail (read.c 1601-1604, `buried_ball_to_freedom`);
- the `ball-chain` row still standing: litroom's Punished arms
  (read.c 2578-2617 -- the two `move_bc` calls are now available;
  the rogue-level loop / Sunsword spot-light half is the other half);
- `drop_ball`'s trap arms (ball.c 900-931) and the jerk-back hit
  (794-829, `needs hmon` / `region`): the `hmon(victim, uball,
  HMON_DRAGGED, dieroll)` call needs the extra-argument `hmon` the
  port's `uhitm` does not expose;
- `drag_ball`'s `cause_delay` `nomul(-2)` (hack.c 2984-2987) and the
  "cannot drag" `nomul(0)` (ball.c 784-785): both wait on the
  `movement-multipliers` token;
- `ballfall` / `drag_down` / `drop_ball`'s `Maybe_Half_Phys` and
  `drag_down`'s two `exercise(A_STR, FALSE)` calls: the `half-damage`
  and `exercise` tokens (the exercise half lands with group 3's
  `core/attrib.py`);
- the swallowed / hiding arms of `placebc_core`, `unplacebc_core`,
  `set_bc` and `move_bc` (`needs swallow` / `needs hiding`);
- `drop_ball`'s `spoteffects(TRUE)` and `in_out_region` gates (the
  `spot-effects` / `region` tokens) and the `drop_ball` caller in
  `dothrow.c 1896` (throwing the ball -- the throw wave's hook);
- `drag_down` / `ballfall`'s C callers are the FALLING arms of do.c's
  `goto_level` (1787-1817): the port's `goto_level` still prints only
  the plain "You descend the stairs." line, so both functions are
  pinned but not yet called from the stairs path;
- the hero-teleport half of `teleport.c` (group 4's next item) will
  want `drag_ball` + `unplacebc`/`placebc` (teleport.c 467-528).

**Wave 202 left these steed follow-ups** (cheap; the `needs steed`
ledger rows are now UNBLOCKED -- the state exists):

- the 19 `needs steed` rows (they stayed open: this wave wired only the
  two hooks C's core path has): `core.dogmove`'s four (`dogmove.c`
  497-498 / 966-967 / 1018-1023, `steal.c` 828-833); `core.monmove`'s
  three (`mon.c` 2036-2037 can_carry's steed arm x2, `mon.c` 1148-1153
  mcalcmove's gallop -- needs the hero's `ugallop`, so mcalcmove would
  take a world / hero argument); `core.zap`'s `zap.c` 4973-4975 (the
  steed takes the beam); `core.traps`' `trap.c` 2462-2479; `core.tame`'s
  `read.c` 1701; `core.throw`'s `dothrow.c` 1592-1596; `core.scrolls`'
  `read.c` 1581-1597 x2 + `detect.c` 351-400; `core.uhitm`'s joust
  (2097-2129) + the two engulf arms; `core.mhitm`'s `mhitm.c` 520-523;
  `core.shk`'s `shk.c` 4982; `core.kick`'s `dokick.c` 1273-1280 x3
  (`kick_steed` is live; the "Kick your steed?" y/n prompt needs a
  confirm parameter on `dokick` / the KickCommand).
- the `#ride` UI binding: `ui/console.py` + `ui/prompts.py` (a
  DIRECTION question -> `RideCommand(dx, dy)`), the C key is `#ride`
  (cmd.c 1840).
- `poly_steed`'s C caller: mon.c 5527-5528 (newcham's steed arm);
  `dismount_steed(DISMOUNT_GENERIC)` at mon.c 2805-2806 (the steed
  dies); `dismount_steed(DISMOUNT_POLY)` at dogmove.c 1489-1490.
- `dismount_steed(DISMOUNT_KNOCKED)`'s `knock_dir` (the knockback
  direction is a parameter today; joust / knockback is unported).
- `steed_vs_stealth` is a STUB (the `prop-system` row); the stealth
  messages after mount / dismount therefore cannot fire yet.

**Wave 201 left these worm follow-ups** (cheap, in the module's or the
caller's own ledger rows):

- **the `gn.notonhead` / `gb.bhitpos` rows are still standing**
  (`monmove.c 1794-1795 / 2097-2098 / 2111-2112` -- `needs worms`,
  now really `needs bhitpos`): a hit on a worm's TAIL square attacks
  the worm's head stats until the not-on-head state lands
  (`mhitm.c 603`, `mhitm.c 246-251`, `mhitm.c 246-251`'s tail
  re-place).
- **`cutworm`'s callers are still named skips**: `uhitm.c 642`
  (`hmon`'s slice-or-chop) and `dothrow.c 2265` (the thrown axe).
  `core.worm.cutworm` is live and tested but nobody calls it yet.
- **`wormhitu` is wired only for the ADJACENT head**
  (`core.step._monster_turn`'s `distmin == 1` head, C's PHASE FOUR);
  C's "the head is far but a tail segment is next to the hero" case
  needs the `status != MMOVE_DONE` gate the port's step does not
  model yet.
- **`makemon.c 1386-1390`'s mklev sleep arm is partial**: only the
  ndemon disjunct is ported; C's PM_WUMPUS / PM_LONG_WORM /
  PM_GIANT_EEL disjuncts and the `!u.uhave.amulet` gate are not (the
  `_class_fixups` comment says so).  Adding those draws shifts the
  Quest level pins -- re-ground them in the same wave.
- **`detect_wsegs` is a STUB** (`map-display`): the port's display has
  no `show_glyph` / detection-glyph API yet; `save_worm` / `rest_worm`
  (`save-format`) wait for the per-level round trip.

**Wave 200 left three next-step hooks in the minion system itself**
(cheap follow-ups, in the module's own ledger rows): `demon_talk`'s
C caller is monmove.c's dochug 802-825 (the demonic-blackmail arm --
the port's `core.step._monster_turn` has no MS_BRIBE arm yet);
`summon_minion`'s callers are pray.c's (group 15);
`gain_guardian_angel`'s is do.c 2059 (the Astral entry).  And
`makemon.c 1414-1428`'s default-emin arm (an angel / cleric created
without MM_EMIN becomes a minion) is still unported (a ledger row to
open when makemon.c is next swept).
