# HANDOFF lesson blocks archived at Wave 228

The Wave 221-226 lesson blocks, kept verbatim (each wave is DONE -- its
CHANGES.md entry is the authoritative record).

**Wave 226 (the minvis rows Wave 221 unblocked) lessons**

- **A state wave retires the ledger rows that said "no <field>"** --
  Wave 221 added `Monster.minvis` / `perminvis`, but six `invisibility`
  rows (des / worn x2 / shk / mhitm / minion) still read "no minvis
  field".  Sweep the token's rows after a state wave, not just the
  arms the wave itself names.
- **`w_blocks(obj, W_ARMC) == INVIS` reduces to `otyp == MUMMY_WRAPPING`**
  (the macro's only W_ARMC branch) -- the gate needs no w_blocks port.
- **`perceives(ptr)` is `M1_SEE_INVIS`** (`core.mondata.perceives`) --
  a defender whose row carries the bit sees an invisible aggressor.
- **The mcastu `invisibility` message arms are NOT gated on
  invisibility alone**: every C disjunct also reads `mtmp->mux != u.ux`
  (or `!u_at(mux, muy)`) -- the monster's remembered hero square, the
  `hero-position-memory` stand-in -- and `u.uundetected` /
  `is_obj_mappear` are `hero-disguise`.  They stay open.
- **The Archon resists fire (MR_FIRE)** -- a pyrolisk's fire gaze
  does nothing to it; the seeing-defender pin uses the Angel
  (M1_SEE_INVIS, no MR_FIRE).

**Wave 225 (the Wave-220 review fidelity fix) lessons**

- **`msummon((struct monst *) 0)` is a NULL summoner, not "the caster"**
  (wizard.c 609: "summons like WoY").  Passing the caster's id selects
  the CASTER's minion ladder, which for an ordinary AT_MAGC caster
  (shaman / lich / vampire) matches NO branch and returns empty -- and
  a pin that only asserts "the census did not change" hides it.
- **C's `trylimit = 10 + 1; do { if (!--trylimit) goto nextj; ... }` is a
  decrement-THEN-test do-while: 10 picks, not 11.**  The Python
  test-then-decrement spelling is off by one exactly when the
  rejection chain runs long.  A `for _ in range(10)` loop is both
  shorter and right; `None` is the `goto nextj`.
- **A SeqRng of EXACTLY N presets is the tripwire for an extra draw** --
  the `_caster_pick` pin (ten Aleax rolls against an S_DEMON caster)
  fails loudly on the 11th (pop from empty).
- **`_caster_pick` returns the PM index, not the NASTIES slot** --
  `pick_nasty` answers a PM index (Aleax = 122) though its ROLL_FROM
  preset is the NASTIES slot (40).
- **A zero-stream nasty pick can be DEMOTED by difcap** (cockatrice ->
  chickatrice via `big_to_little`), so "every summoned monster is in
  NASTIES" is NOT a valid assertion for the nasty path.
- **A gate pin on top of a seeded stream needs a delegating wrapper**:
  `_GateRng` intercepts only `randint` (the `_rn2` adapter) and
  `__getattr__`-delegates rn1/rn2/d to the wrapped `Rng` -- the hell
  arm's msummon runs makemon's full draw stream (`rn1(5, 4)` and up),
  which a SeqRng cannot serve.

**Wave 224 (the disintegration halves: `destroy.disintegrate_mon` + the
`zhitu` / `_zap_disintegrate` gear arms) lessons**

- **C's `oresist_disintegration` macro is a SHORT-CIRCUIT `||` chain**
  (zap.c 4752-4754): the DISINT_RES row answers BEFORE
  `obj_resists(obj, 5, 50)` (no draw), while the artifact and amulet
  gates answer AFTER it (their `rn2(100)` is already spent).  A gate
  moved across the roll shifts every later item's preset -- the
  draw-order pin is a trailing item with a preset that only the
  correct order leaves standing.
- **`disintegrate_arm(atmp)`'s `atmp` is a FILTER on C's cascade order**
  (`maybe_destroy_armor`'s `!atmp || atmp == armor`), not a direct
  slot write: `zhitu`'s four TARGETED calls (4492 / 4497-4498 /
  4504-4506) still walk cloak -> suit -> ... -> shield and destroy the
  first piece that IS `atmp` -- which is how C keeps the breath's
  cascade (shield, else suit + cloak, else cloak + shirt) while the
  scroll keeps its own.
- **C's zhitm RETURNS the otmp and dobuzz's tail (4952-4957) speaks
  the line**: the registry dispatch has no out-param, so the line +
  `m_useup` are folded into the arm -- for the SUIT as well as the
  shield (the suit arm is the easy one to leave silent; C prints the
  same "%s %s is disintegrated!" for both).
- **A monster's `find_mac` goes NEGATIVE when it wears a suit** -- the
  same `ac_value` `-rnd` draw trap the hero's `uac` had: raise the
  victim fixture's `ac` (15 for the mithril coat) or the to-hit spends
  a draw nobody budgeted.
- **The port's `dobuzz` appends its `_hit_line` after EVERY hit**;
  C prints the hit line only in the non-fatal else arm (4949-4950), so
  a fatal disintegration reads both "is disintegrated!" and the hits
  line (recorded at `_zap_disintegrate`'s docstring).
- **`UnwornEvent` is no longer emitted by `zap.py`** (Wave 224 routes
  the hero's disintegration through `worn.disintegrate_arm`, which
  removes the item inline via `invent.delobj`); the class and its
  applier stay (PLAN-ZAP-PURE's table records it).

**Wave 223 (the item-destruction wave: `core/destroy.py`) lessons**

- **AD_* numbers are MAGM=1, FIRE=2, COLD=3, SLEE=4, DISN=5,
  ELEC=6, DRST=7, ACID=8** (`core.monst_defs.DmgType`) -- a
  hand-typed mapping guessed FIRE=3 / COLD=2 / ELEC=5 and the
  first mypy-clean draft silently destroyed the wrong classes.
  Read the enum, never guess.
- **`worn.burnarmor`'s C boolean is "torso tier exits TRUE, even
  gearless"** (trap.c 124-138 falls through to `return TRUE`
  regardless of whether a piece was worn).  The port's old
  "non-empty events" reading would have gated `destroy_items`
  off exactly when C runs it.  The return became `(events,
  hit)`; every call site unpacks it.
- **`spec.range > 0` skips the `rn1(7, 7)` range draw** (dobuzz's
  fixture override) -- a pin that caps the range must not budget
  a range preset; the same trap bit the lightning pin (the
  `rnd(10)` preset is 1-based: `_rnd` = `rn2 + 1`, so preset 4
  is dmg 5).
- **A `BurnArmorEvent` applied by the driver consumes the rng
  BEFORE the generator resumes** -- the scroll-fire `FireRng`
  needed a FOURTH scripted value (damage, destroy remainder,
  burnarmor's torso case, resist lottery), not three.
- **The `SKIP:` ledger counts OCCURRENCES**: a deferred-half row
  written in a docstring AND as a code comment is TWO rows
  (destroy.py has 6, not 4).  Count them with grep, not memory.
- **`RIN_FIRE_RESISTANCE` is not `oc_charged`** (charged=0);
  `RIN_ADORNMENT` is.  The chargeit pin needs a charged row.
- **The `chargeit` gate is `rn2(3)` NONZERO** (C 5882) -- preset
  0 falls through to destruction, preset 1 charges.
- **C's `yname` / `Yname2` 1-of-1 form is the bare name** (no
  "One of" prefix when `cnt == 1 && quan == 1`); the port's
  `invent.doname` matches that shape.
- **`SeqRng.rn2(x)` returns `preset % x`** -- a preset of 5 for
  `_rn2(7)` is 5 (not 0); the recharge destruction lottery
  `spe > _rn2(7)` needs a preset ABOVE the spe to spin safely.
- **The `maybe_destroy_item` `useup` loop must break when the
  item leaves `world.items`** (quan hit 0 mid-loop) -- C
  re-reads `obj->quan` the same way, but the port's `useup`
  deletes the Item object.

**Wave 222 (the deferred mcastu tails: `nomul(0)`, `mon_spell_hits_spot`, `flashburn`) lessons**

- **`SeqRng.randint` returns presets VERBATIM (no `% n`)** -- a
  `rn2(26)` preset of 1 is truthy and a preset of 0 is falsy, so a
  gate draw and the `cnt`-collapse draw after it are indistinguishable
  to a `SeqRng` stream: the BURN `magical && !rn2(2)` gate's mutation
  is MASKED (a non-zero preset fails the gate AND zeroes the collapse
  draw in the mutant, so both versions agree).  Record it; do not
  force a seeded `Rng` to catch it.
- **castmu's initial damage dice come BEFORE the switch** (mcastu.c
  240-245, then the AD_MAGM re-roll at 290, then `mon_spell_hits_spot`
  at 294) -- a `SeqRng` stream for the MAGM arm needs fumble + initial
  `d(6, 6)` + re-roll `d(6, 6)` + spot `d(6, 6)` + the wipe walk, in
  that order; the first draft fed the walk into the initial dice and
  the `use_rubout` draws became 1..4 (rubout branch, index out of
  range on a verbatim preset).
- **`burnarmor` loops until something is affected** (worn.c's
  `_ERODE_WALK_ROLLS` cap, 5): a preset 0 with no worn gear re-rolls,
  so a pillar pin needs a terminating stream (preset 1 hits the
  torso tier and always exits).
- **A `LANDED_SYSTEMS` key can coexist with a live row** (the
  `growth_tables` precedent): `engrave` got a key for the wipe while
  throw.py's `u_wipe_engr` row keeps the token in
  `KNOWN_NEED_TOKENS` -- but a DUPLICATE dict key is an F601, so
  merge into the one entry, don't add a second.
- **`nomul(0)`'s observable halves are the wake + the occupation
  stop** (hack.c 4161-4173): `u.usleep = 0` is the hero's `sleeping`
  counter (`StatusEvent("wake")` through the rules choke point) and
  `end_running(TRUE)` is `stop_occupation`; the `gm.multi` /
  `multi_reason` half has no port state and is a documented
  divergence, not a ledger row.  The `if (gm.multi < nval) return`
  guard never fires for `nomul(0)`.

**Wave 221 (mcast_disappear / HASTE_SELF / mcast_paralyze -- the
`minvis` / `mspeed` state) lessons**

- **C's `+1` speed step goes slow -> NORMAL, not fast** (worn.c 502-507:
  `if (permspeed == MSLOW) permspeed = 0; else permspeed = MFAST`), and
  the message still says "suddenly moving faster" (the `adjust > 0`
  disjunct) -- a pin that expects the message to match the direction
  fails; pin the STATE, and pin the "much" branch only through the
  worn-speed-boots override (old 1 + new 2 == 3).
- **The `nomul` tail of `mcast_paralyze` rides `Monster.stunned`**:
  C's `nomul(-dmg)` occupation is the step's `was_asleep` gate, so
  `apply_stun(world, hero.id, dmg)` IS the paralysis -- the row
  re-opened narrowed to 764-766 (only `multi_reason` /
  `nomovemsg` stay).  `mcast_spell`'s dispatch takes `dmg = yield
  from _mcast_paralyze(...)` (the generator RETURNS C's dmg).
- **`Object`'s property field is `oproperty`** (objects_defs.py 404:
  o-p-r-o-p) -- an early draft wrote `oproperty` and mypy caught it;
  the character-level rule plus a byte-exact `read_text` check is
  the reliable spelling check before writing a field access.
- **A token is retired only when its LAST row closes** -- `invisibility`
  and `mspeed` still have rows in monmove / traps / worn / minion /
  shk / des / mhitm, so Wave 221 retires nothing; the pin moved by
  arithmetic (1814 - 6 + 1 = 1809), verified by `test_skip_markers`.
