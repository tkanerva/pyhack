# PyHack architecture

## The rule

All game state lives in **one `World` object**. One function —
`step(world, command, rng) -> list[Event]` — advances the game by one
turn. The core has **no I/O, no global state, and no broadcast bus**:

```
 ui/console.py (keys, screen)           main.py (loop)
        | Command                              |
        v                                      v
   step(world, cmd, rng)  ---------------->  [Event, Event, ...]
        |
        +-- per-turn upkeep        (rules.tick_actor, energy.py,
        |                          rings.tick_rings, hunger.py)
        +-- movement / bump-attack (step.py; the C-port melee via
        |                          uhitm.py / mhitu.py; PHASE FOUR is
        |                          the monster turn's last phase -- a
        |                          lined-up dragon BREATHES instead of
        |                          walking: mthrowu.breamm ->
        |                          zap.dobuzz(BZ_M_BREATH(...)), the
        |                          beam's events processed inside)
        +-- traps                  (traps.py: TRAP_EFFECTS registry)
        +-- zaps                   (zap.py: the C zap.c#dobuzz beam
        |                          engine -- rays, spells and breath
        |                          share it; bounce, zap_hit,
        |                          per-square terrain; PLAN-BREATH.md)
        +-- potions                (potions.py)
        +-- scrolls                (scrolls.py: the read.c subset)
        +-- spells                 (spells.py)
        +-- eat                    (hunger.py; a multi-turn meal is the
        |                          C occupation, ticked by occupation.py)
        +-- wear / take off        (worn.py: slots + the computed AC)
        +-- rings                  (rings.py: on/off + discovery)
        +-- pickup                 (pickup.py: pickup(0|1) -- the 'g'
        |                          topmost and the ',' whole-pile walk,
        |                          the observe_object discovery intent;
        |                          the capacity group (carry_count /
        |                          lift_object / encumber_msg), the
        |                          containers (in/out/use_container,
        |                          #loot), the look_here group -- the
        |                          ':' command + the move hook's
        |                          check_here -- and the autopickup
        |                          group (autopick_testobj / autopick /
        |                          after_hero_move: the pickup(1) half
        |                          of the move AND the stair landing);
        |                          PLAN-PICKUP.md, phases A-F landed)
        +-- inventory              (invent.py: the pack + its letters,
        |                          the single writer of where an item
        |                          is; PLAN-INVENT.md)
        +-- objnam                 (objnam.py: the naming slice of
        |                          objnam.c -- xname / doname / the
        |                          articles; PLAN-INVENT phase C)
        +-- stairs                 (stairs.py: the do.c / dungeon.c subset)
        +-- search                 (detect.py: the detect.c dosearch /
        |                          find_trap / cvt_sdoor_to_door subset)
        +-- doors                  (doors.py: the lock.c doopen / doclose subset)
        +-- keys                   (lock.py: the lock.c pick_lock / picklock
        |                          subset -- the doapply `a` lock tools;
        |                          kick.py is the dokick half, PLAN-KICK.md)
        +-- vision                 (vision.py: the vision.c port)
        +-- display                (display.py: what the hero remembers
        |                          of the map, the display.c port; the
        |                          glyph space is glyph.py)
        +-- monster genesis        (makemon.py: the makemon.c funnel;
        |                          place.py: goodpos / enexto)
        +-- object genesis         (mkobj.py: the mkobj.c funnel, the
        |                          containers, mkgold)
        +-- rules                  (rules.py: dice, resist, apply_damage,
                                        level_difficulty, process_events)
```

`ui/web/` is the second front-end: the same `step()` behind a small
stdlib HTTP server, whose frames are NetHack's own tiles on an HTML5
canvas (`python -m ui.web`) -- see the tiled-web-port bullet in
"Behaviour decisions".

Events are frozen dataclasses. The UI renders `MessageEvent`s; tests
assert on the whole event list *and* the resulting world state.

## Why not the old broadcast/actor model

In single-threaded Python, a "message to an actor" is a function call
with extra indirection. The old code had **both** a message layer
(`MessageRouter`, `world.broadcast`, TypedDict messages) **and** direct
calls with direct attribute mutation (`entity.hp -= dmg` in
`TrapActor._apply_trap_effect`, `mon.attack(hero)` in `game.py`,
`react_to_damage` everywhere). That combination caused a concrete bug:
trap damage was applied **twice** (once in `TrapActor`, once in
`check_and_trigger_traps`). With one transition function and one
mutation choke point (`rules.apply_damage`), that bug class cannot
happen, and every state change is visible in a debugger.

Events-as-data keep the decoupling the broadcast was aiming for (UI,
sound, replay, tests all just consume the list) without the invisible
bus — and a recorded `(Command, [Event])` sequence *is* a replay.

## Old file -> new home

| old file      | new home                                   |
|---------------|--------------------------------------------|
| `contracts.py`| enums split into `core/types.py`; the TypedDict message schemas, `BaseActor`, `MessageRouter` and `Protocol`s are **deleted** (they were dead weight: nothing sent those messages, `world.query` always returned `None`) |
| `game.py`     | `core/step.py` + `core/worldgen.py` + `main.py` + `ui/console.py` |
| `player.py`, `monster.py` | `core/types.py` — one `Monster` dataclass; the hero is a monster with `is_hero=True` |
| `trap.py`     | `core/traps.py` — data + `TRAP_EFFECTS` registry, no actor |
| `zap.py`      | `core/zap.py` |
| `potion.py`   | `core/potions.py` |
| `spell.py`    | `core/spells.py` |
| `priest.py`, `pray.py` | the broken sketches were dropped, never ported; `src/priest.c` is now ported as the subset in `core/priest.py` (priestini / intemple / the shrine queries, PLAN-SPECIAL-ROOMS.md phase 1); `src/pray.c` is still unported (the #pray / #offer refusals name it) |
| `game.py`'s monster spawns | `core/makemon.py` (the `src/makemon.c` port) + `core/place.py` for `goodpos` / `enexto` (`src/teleport.c`); the object kit -> `core/mkobj.py` (`src/mkobj.c`) |
| `src/detect.c` | the search half in `core/detect.py` (`dosearch` / `dosearch0` / `find_trap` / `findit` / `mfind0` / `autosearch`, PLAN-KICK phase C); `cvt_sdoor_to_door` lives in `core/mklev.py` next to `dosdoor`, where the shop's door fix-up wanted it; `do_clear_area` lives in `core/vision.py` |

## Behaviour decisions

**Preserved from the old demo:** 30% trap-trigger roll; d20 vs
`20 - AC` hit formula; all damage dice (1d6 pit, 1d12 spiked pit,
1d6 fire, arrow 1d6 / dart 1d4 with `max(5, 20-AC)` hit chance,
boulder 4..20); monster stats (Goblin 8/AC7/dmg2, Orc 15/AC5/dmg4,
Bat 4/AC3/dmg1); hero 25 HP, effective AC 5 (base 10 in the starting
chain mail — the defence is now computed, see below); 40x20 level-1
map with 15 interior walls; 10 traps of the same four types; 9
monsters; `random` seed 42; the emoji log strings.

**Fixed (latent bugs in the old code):**
- Trap damage applied twice (see above) — regression test:
  `tests/test_traps.py::test_pit_deals_exactly_one_damage`.
- Teleport traps used a hard-coded 80x22 area while the map is 40x20 —
  teleports now always land on an in-bounds floor tile.
- A random wall / trap / monster could spawn on the hero's starting
  tile — `worldgen` keeps `(20,10)` free.
- Arrow keys never worked: the old code lower-cased the key and then
  compared against `"\x1b[A"`.
- Monsters could walk onto the hero or onto each other.
- Pressing enter ("wait") re-rolled the trap under the hero's feet;
  `WaitCommand` is now a true pass.
- The broken blessed/cursed potion inversion (flipped on every quaff)
  is dropped.

**Added (NetHack-faithful; the architectural choices — the session
details live in the PLAN-*.md files and the module docstrings):**

- Defence / armour (PLAN-ARMOR.md, Phases 1-4): the worn state is the
  C mechanism — `Item.owornmask` (the prop.h bitmask) + an inventory
  scan (`worn.which_armor` / `setworn`), no per-slot fields;
  `Monster.ac` is the BASE body AC and the effective AC is the
  computed `worn.uac()` (C `find_ac`), never cached; `mattacku`'s
  differential reads `AC_VALUE(uac)` (the roll only for negative AC).
  Phase 4 (erosion) is counters (`oeroded` / `oeroded2` plus the
  `oerodeproof` flag) that `ARM_BONUS` / `uac` read on every query — no
  cache invalidation; the live call sites are the fire trap and the acid
  passive attack, and `tests/test_erosion.py` is phase 4's suite.
- Bump-to-attack: walking into a monster attacks it (the old demo had
  no hero attack at all, so the game was a death-watching exercise).
  Hero melee uses the same hit formula with 1d2 damage.
- A monster adjacent to the hero attacks instead of moving.
- Sleep / stuck / confusion / poison now tick down each turn
  (`rules.tick_actor`); poison deals 1 damage per turn
  (NetHack: 1d4 every 4 rounds — simplification).
- Wands discharge (consume a charge) even when they hit a wall.  The
  beam engine is C's `dobuzz` (PLAN-BREATH.md, waves 28-33): the range
  is `7 + rnd(7)`, the walk rolls `zap_hit` per square, CARRIES THROUGH
  a hit with `range -= 2` (C wins over the old demo's first-monster
  stop), bounces off stone / the map edge (the 10/20/75 chances) and
  can therefore hit its own caster, and `zap_over_floor` burns webs,
  reveals secret doors and lets fire / cold / lightning /
  disintegration destroy a closed door.  Monster BREATH (`breamm`,
  `mthrowu.py`) is one of its callers: a lined-up dragon with `AT_BREA`
  within `BOLT_LIM` breathes INSTEAD of walking (`step`'s PHASE FOUR),
  gated on `mspec_used` (`8 + rn2(18)` turns) and the seen-resistance
  mask (`monstseesu`); the beam's damage events are processed INSIDE
  `breamm` (decision 5 -- the double-apply trap, closed by
  construction).
- The demo plays the committed C-port combat in both directions: the
  demo monsters carry their PerMonst types (goblin / hill orc / bat;
  the monster->hero hits come from the mhitu attack tables) and the
  hero starts wielding a short sword (the uhitm subset on
  weapon.py's hitval / dmgval; backstab and the weapon special
  effects are deferred).
- Property system, the query half (core/props.py): C's `u.uprops[]`
  split two ways — the intrinsic state is a set on the monster; the
  extrinsic contribution of the worn gear is derived on every query
  from the `owornmask` scan (the computed-never-cached style).  The
  per-type `<Type>_on()` / `<Type>_off()` side effects and the
  UP_BLOCKED / UP_TEMP / UP_ARTIFACT halves stay STUBs (the props.py
  docstring).
- Scroll reading (core/scrolls.py, the read.c port): `ReadCommand`
  (C: 'R'/'r') + `read_scroll()` implement the first five C
  `seffects()` — blank paper, enchant weapon, enchant armor, remove
  curse, teleportation; the remaining seventeen handlers are STUBs
  (each with its C provenance in the module docstring).  The
  teleport collapses C's cursed level-teleport and the blessed
  getpos destination to the random floor-tile set.
- Rings (PLAN-RING.md, core/rings.py): donning / doffing a ring is a
  *producer* — `ring_on` / `ring_off` emit the `DiscoveryEvent` + the
  attribute messages, and the identity mutation (`Item.dknown` /
  `Item.known`, the per-game `oc_name_known` / `oc_encountered`) is
  applied only in the core choke point `rules.apply_discovery` via
  `process_events` (the DamageEvent / StatusEvent pattern).  The
  ability an ability-ring changes is computed, never cached
  (`rules.current_ability`, the `uac` style), so it feeds to-hit for
  free; the per-turn effects are `rings.tick_rings`; the remaining
  ring effects are STUBs (the rings.py docstring).  `tests/test_rings.py`
  (PLAN-RING.md phase 6) pins the discovery contract, the ability maths,
  the AC, the two per-turn effects and the draw discipline (a ring-less
  hero costs zero rng draws).
- The stairs system (PLAN-STAIRS.md, core/stairs.py): stairs are
  TERRAIN (`TerrainType.STAIRS` + `Tile.stair_dir`, C: the `ladder`
  mask) plus per-level STAIRWAY RECORDS (`World.stairs`), not traps.
  `World.map` is the CURRENT level; visited levels are parked in
  `World.levels` (memory is the save file — coming back up restores
  everything).  Entity level-membership (`Monster.lev` / `Trap.lev` /
  `Item.lev`) is filtered in exactly four places (`World.monster_at`,
  `World.items_at`, `check_traps`, `step`'s monster loop) — a missed
  filter is a cross-level ghost.  Levels 2..N generate lazily in the
  C mklev draw order; the transition mirrors C `goto_level`'s order;
  reaching `World.max_lev` wins.  The deferred list is
  PLAN-STAIRS.md §5.
- The display layer (core/display.py + core/glyph.py, the src/display.c
  port): the screen is the hero's MEMORY of the level, not the true
  terrain.  `Tile.glyph` (C: `levl[x][y].glyph`) starts at
  `GLYPH_UNEXPLORED` and is written only by `newsym()`, and only where
  `can_see()` is true; `Tile.seenv` (the C seen vector) records the
  octants a square was seen from, so a wall the hero has not seen draws
  as stone.  `render()` calls `display.docrt()` first -- C's window
  port does the same before a redraw -- and then paints `Tile.glyph`,
  overlaying monsters and trap effects live (they are never remembered).
  Objects and known traps *are* remembered, so they survive out of
  sight; the level change needs nothing special, because the memory is
  tile state and is parked with the Map in `World.levels`.  `glyph.py`
  is C's glyph space + defsym.h symbol table (S_* -> character), which
  is also what replaced the renderer's hand-rolled glyph switches: walls
  are now `|` / `-`, corridors `#`, doors `+` closed and `|`/`-` open.
  Blindness withholds every IN_SIGHT bit (vision.c's `else if (Blind)`),
  so a blind hero sees only his memory.  STUBs: lighting (an unlit floor
  draws as stone), `wall_angle()`'s wall_info modes, the per-species
  monster glyphs.
- The hunger system (PLAN-HUNGER.md, core/hunger.py): the C 5.0
  0..2000 gauge + seven-state machine as data on `Monster`
  (`uhunger` / `uhs` / `fainted`); the per-turn ticker runs in the
  hero phase of `step` while the hero is fainted too (that is how a
  faint deepens into starvation); a big food is the C occupation
  (core/occupation.py) — the meal consumes the following turns, a
  nearby monster interrupts it, and eating the same item again
  resumes it.
- The experience system (PLAN-EXPERIENCE.md, core/experience.py): the
  exper.c port as pure functions over World.  The 5.0 structure:
  `struct permonst` has no `mexp` column, so the kill XP is COMPUTED
  from the monster's instance level (`m_lev`, pinned to
  `mdata.mlevel` at spawn — the zero-draw house rule), effective AC,
  speed and attack table.  The grant sits in the death choke point
  (`rules.apply_damage`, hero-caused kills only — C: the mon.c kill
  wrapper; 5.0's mondead does not grant XP); the zap damage sources
  are normalized to the caster id so wand / spell kills flow through
  the same gate.  Level-ups give the draw-free `newhp` (base 2 + the
  C CON table) + the `energy.newpw` Pw (its ONE draw is the only draw
  of the whole XP path, at the first level-up), under the AD&D
  at-most-one-level rule; `losexp` (the drain path) is ready for the
  mhitu AD_DRLI port.  `ueninc[]` is the per-level Pw INCREMENT (C
  newpw records it, losexp subtracts it) — not the regen period, which
  tick_energy computes from the level (C `regen_pw`).  The deferred
  list is PLAN-EXPERIENCE.md §5.
- The priest system (PLAN-SPECIAL-ROOMS.md phase 1, core/priest.py +
  core/mkroom.mktemple): the temple is an ALTAR tile with an alignment
  mask (`Tile.altarmask` = `induced_align(80)` + `AM_SHRINE`, C:
  mkroom.c mktemple in the C draw order -- priestini reads the mask
  before AM_SHRINE is set) and a peaceful priest who knows the room:
  `Epri` (C struct epri; `Monster.epri`, allocated by makemon's MM_EPRI
  -- the C newepri half, the MM_ESHK & friends still accepted-and-
  ignored) carries shralign / shroom / shrpos / shrlevel + the pacing
  timers (carried, never ticked, §5.2).  `priestini` is C's: the
  1-square ring in decl.c's xdir/ydir order (`si = rn2(N_DIRS)`), the
  `pm_good_location` test (in-bounds + SPACE_POS -- C's DRY half,
  furniture and all), the rloc() insurance, `makemon(PM_ALIGNED_CLERIC,
  MM_EPRI, in_mklev=True)`, the 2-4 spellbooks (rn1(3, 2), mkobj's
  SPBOOK_no_NOVEL through the addinv single writer); the robe tail
  waits for PLAN-MAKEMON.md phase E (its roll not taken).  The entry
  message is `intemple` (sacred / desecrated + the peace / forbidding
  feeling; untended: the C eerie lines + the 1-in-5 hostile ghost, the
  nomul(-3) a named skip), fired by the TEMPLE half of the room-entry
  hook in core.step (C: the spoteffects -> check_special_room move,
  once per room crossing).  `#pray` / `#offer` (PrayCommand /
  OfferCommand, C do_extcmd) spend a turn and refuse with C's own
  misaligned-altar line -- src/pray.c is out of scope (the plan says so
  loudly).  The priest draws as the human glyph (C S_HUMAN is `@`;
  the legend says so).
- The shop (PLAN-SPECIAL-ROOMS.md phases 4a+4b+4c, core/shk.py +
  core/shknam_data.py + core.mkroom.mkshop): the shknam.c half of a
  shop, split the way C splits it -- `mkshop` *claims* a room (the
  first ordinary, staircase-free, one-door room with a valid shape;
  lit; the shop type rolled from `shtypes[]`; `rtype = SHOPBASE + i`;
  FILL_NORMAL) and `fill_special_room` stocks it at the end of
  makelevel, so the rng stands where C leaves it.  The shop types are
  data (the 12 rows with their nine-slot `iprobs` and the twelve
  keeper-name lists, C order: `SHOPTYPES[i]` <-> `SHOPBASE + i`); the
  keeper is a `PM_SHOPKEEPER` with the `Eshk` extra (C `mextra->eshk`,
  allocated by makemon's MM_ESHK) that knows its room, its door and its
  name (`nameshk`, C's m_id/ledger/birthday seed, never repeating a
  name on a level) and carries its purse as a COIN item;
  `Room.resident` is the "whose shop is this" record (the id, not a
  pointer).  `stock_room` stocks one object per free square (the door
  row stays empty, a mimic may take a square) and repairs the doorway
  (no door -> open, secret -> real via `cvt_sdoor_to_door`, trapped ->
  locked + the "Closed for inventory" engraving, which C puts on the
  *corridor* side).  Phase 4b adds the billing half of `src/shk.c`:
  the price chain (`getprice` 4339 + `get_cost` 2898, table-driven and
  draw-free -- the 0->5 floor, the un-ID'd x4/3, C's round-half-up
  combine), the bill as a `BillEntry` dict on `Eshk` (`onbill` /
  `billable` / `add_one_tobill` / `sub_one_frombill` / `shop_debt`,
  `billct` in sync, BILLSZ = 200), the pickup hook (a picked item on a
  `costly_spot` that is not a coin and not `no_charge` is billed
  silently), the `in_shop` tracking (`Monster.in_shop`, the no_charge
  enter/leave marks in core.step's room-entry hook), and the `Pay`
  command (`p` -> `do_pay`, pay-all: the `money + credit >= total`
  gate, the "You bought ..." + `pay_debt` + the money2mon gold move,
  the "Thank you for shopping in ..." line).  The one deliberate
  deviation from C's buy path: buying *establishes credit* (the plan's
  4b override; `pay_debt` ports the debit/loan/credit branches at
  3903-3931, C's `donate_gold`), so after a clean bill `credit ==
  total` and the gold also moves to the keeper.  Phase 4c adds the
  police (core/shk.py): `stolen_value` / `rob_shop` (leaving with an
  unsettled bill becomes `eshk.robbed` + the hostile flip via
  `rile_shk` / `hot_pursuit` + the `surcharge`, fired from the
  `track_shop` leave hook), `setpaid` (the account settlement),
  `block_door` (the keeper holds the shop door while owed, checked in
  core.step's move), `alter_cost` (the EF_PAY reprice, wired into the
  enchant-weapon / enchant-armor scrolls), and `paybill` / `inherits`
  (the death-time inheritance, hooked into the death path).  Phase 4d
  adds the behaviour (core/shk.py): the dialogue (`shk_entered` the
  entry greeting — the deserted / untended line, the new-customer
  reset, the welcome ladder — and `shk_left` the leave warning, both
  on the `track_shop` hook, the warning before the 4c robbery on a
  tracked leave), the `TalkCommand` (`t`) -> `shk.talk` / `shk_chat`
  (C 5542's branch ladder; C's talk.c dotal reduced to the
  shopkeeper half), the `shkname` honorific (Mr. / Ms. from the
  prefix codes, replacing the bare-name stopgap in the 4c messages),
  the keeper's movement (`shk_target`: the `following` chase, the
  angry pursuit, the way home — the greedy single step in
  core.step's monster turn, a keeper never random-walks), and the
  anger state machine (`angry_shk_exists` / `rouse_shk` /
  `pacify_shk` / `make_happy_shk` around `rile_shk`; `do_pay` pays
  the full robbery and settles the keeper); the named skips (kops,
  M2_GREEDY, the door-stance logic, the Deaf / muteshk / plname
  halves) are in the module docstring.  The tribute "special spot"
  and `set_tin_variety(HEALTHY_TIN)` are named skips.
- The inventory core (PLAN-INVENT.md phase A, core/invent.py): the
  port of the item half of src/invent.c, and the **single writer** of
  the PACK half of an item's where-state (`addinv` / `freeinv` /
  `useup` / `useupall` / `delobj`); the floor half stays in
  core.mkobj (`place_object` / `add_to_container` /
  `delete_contents`), exactly C's invent.c / mkobj.c split.  The old
  fourth writer `items.consume_item` is deleted (its call sites are
  `invent.useup`), `worn._remove_destroyed` is `invent.delobj`,
  `pickup` and the starting kit go through `addinv`, and the
  `conftest.assert_item_locations` invariant (exactly one place per
  item, every id resolves) is the tripwire for a new one.  Letters are
  **assigned once** (C: `assigninvlet` walking a..z A..Z from
  `World.lastinvnr`, the C `gl.lastinvnr`), so `Item.invlet` -- not an
  index into the pack -- is what `ui.prompts.item_by_letter` looks
  up: dropping or picking up an item no longer re-letters the rest of
  the pack (the letter-drift defect).  `Item.charges` is retired in
  favour of C's `spe` (the wand / book / tool charge field), and
  `useup` is the one "one of these is gone" path, so eating the last
  of a stack or destroying a chest cannot orphan the contents.  The
  **display half** (phase F, COMPLETE -- the non-menu path Waves 24-27,
  the menu half Wave 41) is a set of pure formatters in the same
  module -- `xprname` / `prinv`, `display_inventory` (the
  `i` list and its per-class subsets, class headings from
  `let_to_name`), `is_inuse` / `display_in_use` (`*`), `money_cnt` /
  `doprgold` (`$`), the in-use listings (`display_wielded` /
  `display_armor` / `display_rings` / `display_amulet` /
  `display_tools` + `tool_being_used`), the tallies (`count_buc` /
  `tally_bucx` / `count_contents` / `collect_obj_classes`) and
  `dotypeinv` -- the `I` class prompt's CORE half (decision 7's
  split: the front-end asks, the core validates) -- over a reduced
  `doname` that reads the stored `Item.name`, the stack count and
  the `(being worn)` / `(wielded)` tail.  The console turns those
  keys into a `ListCommand`, answers it itself
  (`ui.console.inventory_lines`) and `core.step` returns nothing
  for it: **a listing is a render, not a turn** (C: ECMD_OK).  The
  capital `I` keeps its case (C's own inventtype binding, cmd.c
  1748).  The naming slice (`core/objnam.py`, phase C -- Wave 24,
  and the message re-routing, Wave 25), weight / encumbrance
  (phase D -- Wave 26: `weight_cap` / `inv_weight` /
  `calc_capacity` / `near_capacity` / `max_capacity`, `ENC_STAT`,
  the status line's burden word), gold (phase E -- Wave 27), the
  display menu half (phase F -- Wave 41: `prinv`, the in-use
  listings, the tallies, `dotypeinv`'s core half) and SELECTION
  (phase G -- Wave 42) have landed: `select` is C's getobj AFTER
  the keystroke (decision 7's core half -- the letter lookup's two
  retry lines, the obj_ok rejection through `silly_thing`, the gold
  arm, the throw-only count rules, the `split_otmp` split; the
  front-end's prompt / letters / retry loop stay in
  `ui/prompts.py`), the filter vocabulary is `any_obj_ok` /
  `allow_category` (the `MenuClasses` frozen value for C's four
  filter globals) / `ckvalidcat` / `ckunpaid` / `count_unpaid` /
  `is_worn_by_type` / `this_type_only`, and the multi-item surface
  is `class_letters` / `ggetobj` / `select_many` (ggetobj +
  askchain as the PURE half: the `(Item, count)` pairs for the
  caller's snapshot, C's "That was all." / "No applicable
  objects." tails -- the helper PLAN-DROP's `doddrop` and the
  loot menus were waiting on).  Still open from the plan: `#adjust`
  (phase H, deferred) and `loot_classify` / `loot_xname` (the loot
  menus -- a monster-pack wave).  Phase B (stacking:
  `mergable` / `merge_choice` / `merged` / `stackobj` /
  `splittable`) landed with the "genesis residue" session.
- The drop and wield system (PLAN-DROP.md, core/drop.py +
  core/wield.py, LANDED — archived to `done/`): the pack's floor /
  hand half of Wave 6.  Dropping is C's chain in C's order —
  `freeinv` (the item is on the floor at the hero's feet the moment
  it leaves the chain) → the weapon-slot clears (the `setu*`
  writers, the only writers) → `flooreffects` (the `FLOOR_EFFECTS`
  terrain registry, empty with every branch named and spanned — the
  pool / lava / altar / sink / grave / trap entries are the terrain
  waves') → `place_object` → `stackobj` (the floor pile may eat the
  item — the survivor is the pile, and the item's id may be gone
  when the drop returns).  `d` drops one (the `3d<letter>` count
  prefix splits via `splitobj`), `D` drops a batch in one turn (a
  SNAPSHOT of (item id, count) pairs — a merge or a useup inside the
  loop cannot invalidate the entries behind it; a refusal reports
  and the rest still drops).  The wielded state is the C mechanism,
  not a field: `Item.owornmask & W_WEP` (and `W_SWAPWEP` /
  `W_QUIVER`), the occupant found by the inventory scan
  (`worn.which_armor`) — the old `Monster.wielded` id is deleted, so
  a dangling wielded weapon is unrepresentable, and `setworn` ends
  two-weapon combat SILENTLY when a weapon slot is displaced (C
  worn.c 90-91; the message is the caller's).  `w` / `x` / `Q` / `X`
  are C's wield / swap / quiver / two-weapon commands, the
  `canletgo` refusals are the worn `W_ARMOR | W_ACCESSORY` (the
  amulet — checking only `W_ARMOR` is the plan's trap), the welded
  wielded weapon and the cursed loadstone, the corpse-paranoia prompt
  is a UI question the core's `force` flag carries, and `'A'`
  (`worn.doddoremarm`) takes everything off in one turn over C's
  takeoff_order — a cursed item reports and the loop continues (C's
  order does not abort).  The console keymap is C's, case-sensitive
  in the first letter (WASD is retired: `w` wields, `d` drops; `c`
  closes, `Z` casts, `Q` readies, `X` two-weapons, `x` swaps, capital
  `Q` still quits) — one table test pins every binding.
- The level generators (WAVE3.md / PLAN-MKLEV.md, core/mklev.py,
  core/mkroom.py, core/mkmap.py, core/doors.py): `new_world(rng,
  generator="demo"|"mklev"|"cavern")` behind a switch that defaults to
  the pinned cave (no rng draw gained or lost on the demo path);
  "mklev" is the ported rooms + corridors + doors generator (C
  mklev.c / mkroom.c / sp_lev.c / rect.c), "cavern" the cellular
  automaton (C mkmap.c).  Rooms are level state -- `Map.rooms` /
  `subrooms` / `doors` / `flags`, the identity-compared `Room`,
  `Tile.roomno` / `edge` / `lit` / `horizontal` with the C NO_ROOM /
  SHARED / ROOMOFFSET -- parked with the map in `World.levels`.  No
  ambient level globals: the Map is a parameter, the transient arrays
  are arguments (what lets a lazy level be generated while the hero
  stands on the previous one -- the niche carve used to take
  world.map and hit the parked level; map_ is threaded through).  Doors
  are terrain + a system (`core/doors.py`, C lock.c): walking into a
  closed door opens it (C domove), `x<direction>` closes one
  (CloseCommand).  Draw order is preserved through the STUBs; the
  documented divergences are PLAN-MKLEV.md §3.  The generated paths
  draw through C's RNG (`rn2` / `rnd` / `rn1` / `rnl` / `d` / `rne`),
  which `random.Random` does not have, so the caller picks the stream:
  `main.make_rng()` keeps `random.Random(42)` for the pinned cave and
  hands `core.rnd.Rng` to `--mklev` / `--cavern`, and
  `worldgen.require_c_rng()` refuses the wrong one at the entrance to
  the generators instead of letting it fail in the middle of
  `makelevel`.
- The tiled web port (`ui/web/`, the win/X11 window in place of the tty
  one, `python -m ui.web`): the display layer already splits "what is at
  a square" (`Tile.glyph`, the hero's memory) from "how a port draws
  it", so this is the same seam the console is with NetHack 5.0's own
  tile art on the far side.  `ui/web/tiles.py` is `glyphmap[].tileidx`
  -- the second half of C's `map_glyphinfo()` -- and
  `tools/convert_tiles.py` *counts* the art files (`win/share/
  monsters.txt`, `objects.txt`, `other.txt`: the three block sizes and
  the rows whose art kept a retired name, `tile_data.py`) so no atlas
  index is hand-transcribed; the rest of the layout (two tiles per
  `mons[]` row, one generic tile per object class, one per cmap symbol
  plus the altar's spare four) is stated in code against the C headers
  it comes from.  A frame is the map as a grid of atlas indices -- what
  the console's grid of characters is, already through `docrt()` -- and
  `game.js` blits each one with `drawImage`, which is `XCopyArea` in
  win/X11/winmap.c; the source rectangle is winmap.c 1570's
  `tile % TILES_PER_ROW` / `tile / TILES_PER_ROW` arithmetic.  The
  server (`ui/web/server.py`) is a deliberately small stdlib
  `http.server`: one World, one rng, one log, built the way main.py
  builds them, `GET /api/state` for the frame and `POST /api/command`
  for a key.  Monsters are drawn with their own species tiles here
  (C: `mon_to_glyph`) because `Monster.mdata` names a `mons[]` row -- the
  console's single 'M' is the tty port's stand-in, not the glyph space's
  limit.  The **atlas is NetHack's build's** (`dat/nhtiles.bmp` from
  `util/tile2bmp`; the build commands are in server.py's docstring).
  The keys are the console's -- movement (arrows and C's vi keys), `g`,
  `>` / `<`, `.`, the listings (which cost no turn), and the
  prompt-driven commands, which are C's two prompts over HTTP:
  `ui/prompts.py` (shared with the console, not a web module) is the getobj /
  getdir half (C's `obj_ok` callbacks and prompt text, the suggested
  letters as clickable choices -- the whole pack's when C would print
  "[*]" -- and C's refusal lines), and `Game.apply` is
  `read_command`'s ladder with the `input()` calls turned into round
  trips: the first key opens the question, the frame carries it, the
  next key answers it.

  **The same module answers the console.**  `ui/prompts.py` owns the
  whole ladder, not only the strings: `reply()` is one key at the open
  question as data (the question still open, or the command, plus the
  lines C prints), `interview()` loops it for a front-end that can
  block, and `nothing_to_ask()` is the empty-pack rule.  The console
  supplies a `Host` (`ui/console._Console`: `input()` for `ask`, the
  screen and the message log for `tell`, plus the terminal's wire
  format -- an arrow arrives as an escape sequence, an empty line is
  ESC); the web port calls `reply()` once per POST.  So the console's
  two-keystroke commands are C's questions too -- `Wc` is C's `W` and
  then `c` at the prompt, a bare `W` asks, and the prompt text, the
  retry loop and every refusal line come from the one module.

  The answers are C's: ESC is a quitchar ("Never
  mind."), a letter the pack does not hold asks again ("You don't have
  that object."), a non-wand at the zap prompt is "That is a silly
  thing to zap.", a key that is not a direction is "What a strange
  direction!", and the wield / quiver prompts offer getobj's `-`
  (hands), which is what the console's lone `w` / `Q` were.  A
  direction answers with a *movement* keystroke (getdir reads
  `dirchars`, the vi set; the throw's third axis is C's `<` / `>`), so
  no prompt needs two keystrokes in one POST.  The count prefix
  (`3a`), the `?` / `*` menus and the `#pray` / `#offer` / `#talk`
  extended commands stay the console's.

  **Search is the one command that asks nothing.**  `s` ->
  `core/detect.py`'s `dosearch` (C: `src/detect.c`), the 3x3 ring walk:
  a secret door (`SDOOR` -> `DOOR`, through `mklev.cvt_sdoor_to_door`,
  so a found door keeps its lock and its trap), a secret corridor
  (`SCORR` -> `CORR`), and an unseen trap -- at C's odds (1 in
  `7 - fund` per square, 1 in 8 for the trap).  It costs a turn.  The
  front-ends bind the key directly because there is no question in
  front of it, which is the split C makes too (`dosearch` reads
  nothing; it is not one of `getobj`'s or `getdir`'s callers).  The
  reason the command exists at all is `core/mklev`: the ported
  generator hides doors and corridor steps from depth 3 on, so without
  a search a generated level can be sealed -- and the dungeon's depth
  (`core.worldgen.DEFAULT_DEPTH` = 20, `--depth N` in both front-ends)
  is what lets those depth rules fire.  The monster half of the ring
  (`mfind0`) landed with PLAN-KICK phase C: `Monster.mundetected`
  (written by `step.restrap`'s ROOM arm) is the concealment state;
  the mimic and invisible-monster arms stay named skips.

**Intentional simplifications (documented, not bugs):**
- The monster and object genesis (WAVE 4a/4b, core/makemon.py,
  core/mkobj.py, core/place.py): `makemon()` is C's funnel -- position,
  then type (`rndmonst_adj`'s weighted reservoir sample), then hit
  points (`adj_lev` / `newmonhp`), then gender, then mood
  (`peace_minded` / `set_malign`), then inventory -- and it returns
  `Optional[Monster]`, because C's NULL is a normal answer (no legal
  square, a genocided species, an extinct population).  The level being
  stocked is a parameter (`map_`, `lev`, `in_mklev`), so a lazy level is
  built while the hero stands on another one; `World.monster_at_lev` is
  the single occupancy filter, and `World.hero_or_none` /
  `World.hero_ulevel` are the two hero reads that work before there is a
  hero at all (level 1 is generated first; C reads `u.ulevel` = 1 and an
  unplaced `u_at()` and gets the same answers).  `goodpos()` is C's,
  including its early returns on water and lava and the closed-door half
  of `accessible()`.  `mkclass` / `MongenOrder` walk the
  per-class generation order, `MonState.propagate` counts births and
  makes a species extinct, and `mkobj` is the object half: a subset per
  class, with `Item.contents` (a list of ids) as the only containment
  and `weight()` ported whole -- an object is registered in
  `World.items` when `mksobj()` builds it, and `place_object()` /
  `add_to_container()` then set its where-state.  Still STUBs inside
  them, each named in the module docstrings: monster groups,
  mimics, shapechangers, the timers (corpse rot / eggs / oil / ice),
  artifacts, `m_dowear` (a monster's kit is carried, not worn --
  PLAN-ARMOR.md §5) and `obj_no_longer_held`'s shop half
  (`costly_alteration`; the crysknife reversion it exists for is
  ported, and `place_object` / `add_to_container` are its two C call
  sites).  The monster table is
  C's, whole: `tools/convert_monsters.py` parses
  `include/monsters.h` and rewrites `core/monst_data.py` in C order
  (383 rows, one per `MON(...)`, so nothing renumbers), which is what
  makes `rndmonst_adj` / `mkclass` the real distribution.  There is no
  alignment system yet, so
  `peace_minded()` runs on the constant `World.hero_align` = A_NEUTRAL.
- Monster AI: a monster that can see the hero (the ported vision,
  core/vision.py) runs the FULL C-port `mmove()` (Wave 61:
  core/monmove.py -- the approach computation, the mfndpos candidate
  scan, the selection loop, the postmov door arm: monsters open and
  smash doors, flee, walk confused; the item search runs inside it).
  Still future work: the mon-vs-mon combat (mattackm), remembered
  positions (mux/muy), M2_WANDER, waking sleepers by sound.
  A monster that cannot see the hero random-walks (C: wander).
- Web/pit "stuck" lasts 10 turns (NetHack: escape checks).
- Spell study/learning mechanics dropped; books have pages (`spe`)
  only.
- Spell damage is a flat 2d6 (the old `d6 * nd` referenced a stat that
  never existed).
- `src/pray.c` is unported: a temple's `#pray` / `#offer` refuse with
  C's misaligned-altar line (core.priest.do_pray / do_offer); sacrifice,
  donation, altar wrath and the priest_talk service economy land with
  the prayer work, named in the refusals' docstrings.  (`src/priest.c`
  is ported as the phase-1 subset, see the priest-system bullet above.)

## Testing

- **Rules** are pure functions: table-driven unit tests, no mocks
  (`tests/test_rules.py`).
- **step()** is a function: build a tiny world with `conftest.make_world`,
  feed a command, assert on world state *and* the event list.
  `SeqRng` (in `conftest.py`) presets exact dice rolls.
- **Whole games** are deterministic: `new_world(random.Random(42))` +
  a command list reproduces byte-for-byte
  (`tests/test_step.py::test_same_seed_same_game`).  The rng is the
  caller's: a `random.Random` (or any object with
  `randint`/`choice`/`shuffle`) drives the demo cave, `core.rnd.Rng`
  drives a generated level -- `main.py`'s `make_rng(generator)` is the
  one place that decision is made, and
  `test_the_demo_entry_point_builds_and_steps_every_generator` runs it
  for all three generators.  `tests/test_main.py` runs `main()`
  itself, with the keyboard scripted and only the console faked: the
  shell's loop had no test until the `--mklev` rng fix.

## Suggested next steps

Wave 4a/4b has landed (core/makemon.py / core/mkobj.py /
core/place.py; the 480-row `mksobj` smoke; generated levels stocked
from the tables; the demo still byte-identical), and so has the monster
table: `tools/convert_monsters.py` reads `include/monsters.h` and
rewrites `core/monst_data.py` in C order, so `mons[]` is the whole 383
rows and `rndmonst_adj` / `mkclass` draw the real distribution (every
corpse, statue and special room reads it; a half-filled table makes
bugs look like tuning, PLAN-MAKEMON §4.6).  The queue, in dependency
order (the terrain item LANDED: `set_levltyp` + `mkfount` / `mksink`
/ `mkaltar` / `mkgrave` in core.mklev, `fill_ordinary_room`'s
fountain / sink / altar / grave rolls taken in C order, `Tile
.altarmask` + the AM_* / `align2amask` block in core.monst_defs —
the writer Wave 5's `mkswamp` and the temple altar needed; the
temple itself has landed with it, queue item 1):

1. **Wave 5: special rooms** (PLAN-SPECIAL-ROOMS.md), in the plan's
   own staging: the temple (phase 1: core/priest.py + mktemple +
   Epri + the #pray / #offer refusals + the entry hook) and the zoo
   family (phase 2: `fill_zoo` in C order with the gold budget, the
   pickers as `mkclass` + `makemon` fill-ins, the
   `fill_special_room` dispatcher in mkroom (C: sp_lev.c -- the trap
   about its home is in the plan) with the VAULT gold branch,
   `Room.needfill` + the do_room_or_subroom reset, and the two
   missing `_roll_special_room` conditions: the medusa cap faked as
   `world.max_lev - 5` + the `G_GONE` pre-checks) are LANDED (tests/
   test_zoo.py), and so is the swamp (phase 3: the engraving half of
   phase 0 in core.engrave + `mkswamp` -- the pools on the (sx+sy)%2
   squares through set_levltyp, the eels / fungus, tests/test_swamp.py
   + tests/test_engrave.py); and so is the shop's first phase (4a: the
   shknam.c `shtypes[]` table + name lists as data, `mkshop`'s room
   pick, core.shk's stock_room / shkinit / nameshk / the door fix-up,
   tests/test_shop.py) and the shop's billing half (4b: the price
   chain `getprice` / `get_cost`, the `BillEntry`-dict bill +
   `onbill` / `billable` / `add_one_tobill` / `sub_one_frombill` /
   `shop_debt`, the pickup hook + `costly_spot` / `inhishop`, the
   `in_shop` tracking + the no_charge enter/leave marks, and the `Pay`
   command `p` -> `do_pay`; tests/test_shop.py's 4b section) and the
   shop's police (4c: the leave-robbery `stolen_value` / `rob_shop` +
   the hostile flip / `surcharge`, the door block `block_door`, the
   EF_PAY reprice `alter_cost` (wired into the enchant scrolls), and
   the death-time inheritance `paybill` / `inherits`;
   tests/test_shop.py's 4c section) and the shop's behaviour
   (4d: the dialogue `shk_entered` / `shk_left` on the `track_shop`
   hook, the `TalkCommand` -> `shk.talk` / `shk_chat`, the `shkname`
   honorific, the keeper's movement `shk_target` in core.step's
   monster turn, and the anger state machine `angry_shk_exists` /
   `rouse_shk` / `pacify_shk` / `make_happy_shk`; tests/test_shop.py's
   4d section) and the vault (phase 5: `create_vault`'s 2x2
   reservation in makerooms, makelevel's sealed lit VAULT block --
   the double-filled hoard, the vtele niche, the shop roll's
   `++room_threshold`; tests/test_vault.py).  The plan is complete
   (the vault.c guard stays a separate system).  shk.c is billing
   before it is a room, which is why the shop is last and lands in
   sub-phases.
2. **The genesis residue** — ✅ **the three major pieces landed**
   (the "genesis residue" session): phase E's `m_initweap` /
   `m_initthrow` / `m_initinv` species kits, `splitobj` / `unsplitobj`,
   and the merge rules (`mergable` / `merged` / `merge_choice` /
   `stackobj` / `splittable`) including the container and pickup merge
   points.  What is left of this item: phase F's groups / `grow_up` /
   `clone_mon` / `create_critters`, `m_dowear` (a monster's kit is
   carried, not worn), the rust / rot / corrode half of
   `mkobj_erosions`, and the muse.c item pickers whose rolls are taken
   but not spent.  (The fire-trap-erodes-armour regression test is DONE
   — `tests/test_erosion.py`, which is also PLAN-ARMOR.md phase 4's
   suite and the ring suite's sibling: both landed together, and
   between them they found the missing `Item.oerodeproof` field.  The
   `Item.charges` -> `spe` migration landed with PLAN-INVENT.md phase A.)
3. **Wave 6: the inventory core** (PLAN-INVENT.md / PLAN-PICKUP.md /
   PLAN-DROP.md — invent.c / pickup.c / do.c + wield.c): phase A is
   in (`core/invent.py`: the pack, the letters, the single writer), so
   is phase B (stacking), phase F's display half
   (`display_inventory` / `xprname` / the reduced `doname`; the
   console's `i` family, which costs no turn), phase C in full
   (the `core/objnam.py` naming module, `xname` / `doname` / the
   articles — and the message re-routing through it, Wave 25: each
   site reads the naming function C uses there),
   and so is PLAN-DROP.md, the pack's floor / hand half (the drop
   family + the weapon slots + the `'A'` command + the
   case-sensitive keymap — the bullet above; the plan is archived to
   `done/`).  Weight / encumbrance (D) landed with Wave 26; the rest
   of the plan's staging — gold (E), selection (G) —
   is what turns the pack into NetHack's.  **PLAN-THROW is next in the
   queue** (item 7): it now has every primitive it needs — `splitobj`,
   `freeinv`, `place_object`, `stackobj`, the merge rules and the
   PLAN-DROP C/D weapon slots.  **Its phases 0, A and B have landed**
   (the throw substrate session + the phase B wave): the audit
   re-run, `core/bhit.py` (the reduced `bhit` both throw halves walk
   with), `core/throw.py` (the hero's `t` -- the single-shot path of
   dothrow.c, the `ThrowCommand`, and the `t` -> `#talk` keymap
   commit), `weapon.throwing_weapon`, `invent.mshot_xname`,
   `hero.mdata = MONS[PM_HUMAN]` (C's
   `gy.youmonst.data` -- the hero is now a monster `dmgval` can be
   asked about), the `owt` stamp in `worldgen` and `conftest.equip`.
   Phase C (the volley) is next.
4. ~~**The small UI debt**: wire `QuaffCommand`~~ — DONE (the drop /
   wield wave's keymap: lowercase `q<letter>` quaffs, capital `Q`
   still quits; the keymap table test pins both).
5. **Scrolls**: fill in the STUBs of `core/scrolls.py` as their
   machinery lands (the C provenance of each is in the module
   docstring); next candidates on existing machinery:
   SCR_DESTROY_ARMOR (the wrapper around the already-real
   `worn.disintegrate_arm`), SCR_LIGHT (a `lit` flag on Tile),
   SCR_CONFUSE_MONSTER (rules over nearby monsters).
6. **Full monster AI** (`mmove()`) on the ported vision: doors and
   fleeing landed in Wave 61 (core/monmove.py); remaining: the
   mon-vs-mon combat (mattackm / mdisplacem), remembered positions
   (mux/muy), M2_WANDER, waking sleepers by sound.
7. **Wave 7 / 8, then the special levels**: throwing (PLAN-THROW.md,
   dothrow.c + mthrowu.c — the shared walker `core/bhit.py`, the
   substrate and the hero's `core/throw.py` (the `t`, single-shot)
   are in; the volley (C), the `f` / quiver (D), up-down (E),
   breakage (F), the monsters' `core/mthrowu.py` (G) and spit /
   gold / tether (H) are not), breath weapons (PLAN-BREATH.md, the
   zap.c dobuzz beam engine), then PLAN-SPLEV.md's `des` API + the
   lua level programs (the most parallelisable piece left).
8. If the system/entity matrix grows, evolve into a lightweight ECS
    — the events-out design stays the same.
9. **`lock.c`'s keys** (`use_key` / `pick_lock`) -- **both halves
    landed**: the kick half as PLAN-KICK.md phase A (`#kick`,
    `core/kick.py`: the locked door is kicked down, the secret door
    uncovered, the door port's `b_trapped` STUB has its second
    caller), and the key / lockpick half as phase B (Wave 15,
    `core/lock.py` + `ApplyCommand` + the console's `a`: C 5.0 has no
    `use_key` -- the key path IS `pick_lock` -- the door and the chest
    branches, the picklock occupation, the key ring already in the
    tree via the shopkeeper's makemon kit).  The one progression risk
    on a generated level (PLAN-SEARCH.md §5) is closed twice over:
    a found-but-locked door answers to the foot AND to the key.
    ~~What remains of the item is PLAN-KICK.md phase C only~~ —
    **DONE** (Wave 43: the detect.c remainder -- `findit()` /
    `mfind0()` / the autosearch intrinsic -- landed; PLAN-KICK is
    complete).

Also due: rerun `nethack_index/tools/generate_index.py` — INDEX.md
was generated before Wave 4a/4b landed and still lists makemon.c /
mkobj.c as unported; and PLAN-EXPERIENCE.md / PLAN-ARMOR.md's status
headers predate their own landings (both systems are in and tested),
so the next session touching either should refresh the header in the
same commit.  The one manual step the table leaves is running the
converter: the generated rows are checked in, and `--check`
tells you whether the file on disk still matches the C header.
