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
        +-- per-turn upkeep        (rules.tick_actor, rules.regen_hp,
        |                          energy.py, rings.tick_rings,
        |                          hunger.py)
        +-- movement / bump-attack (step.py; the C-port melee via
        |                          uhitm.py / mhitu.py; PHASE FOUR is
        |                          the monster turn's last phase -- a
        |                          lined-up dragon BREATHES instead of
        |                          walking: mthrowu.breamm ->
        |                          zap.dobuzz(BZ_M_BREATH(...)), both
        |                          effect-yielding producers driven by
        |                          rules.run_effects)
        +-- traps                  (traps.py: TRAP_EFFECTS registry -- the
        |                          trap chain is an EFFECT-YIELDING
        |                          PRODUCER: check_traps / mintrap /
        |                          _trigger_trap / the registry entries
        |                          yield intent batches, driven by
        |                          rules.run_effects; PLAN-TRAP-PURE.md)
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
        |                          articles; PLAN-INVENT phase C; H3b-1
        |                          also lands readobjnam's input helpers)
        +-- stairs                 (stairs.py: the do.c / dungeon.c subset)
        +-- search                 (detect.py: the detect.c dosearch /
        |                          find_trap / cvt_sdoor_to_door subset)
        +-- doors                  (doors.py: the lock.c doopen / doclose subset)
        +-- keys                   (lock.py: the lock.c pick_lock / picklock
        |                          subset -- the `a` lock tools doapply
        |                          routes; kick.py is the dokick half,
        |                          PLAN-KICK.md)
        +-- vision                 (vision.py: the vision.c port)
        +-- display                (display.py: what the hero remembers
        |                          of the map, the display.c port; the
        |                          glyph space is glyph.py)
        +-- monster genesis        (makemon.py: the makemon.c funnel;
        |                          place.py: goodpos / enexto)
        +-- object genesis         (mkobj.py: the mkobj.c funnel, the
        |                          containers, mkgold)
        +-- rules                  (rules.py: dice, resist, apply_damage,
        |                          level_difficulty, process_events)
        +-- experience             (experience.py: the exper.c port --
        |                          the kill-XP formula and the level-up;
        |                          the grant sits in rules.apply_damage)
        +-- monster move           (monmove.py: mmove -- the approach,
        |                          the mfndpos scan, the selection loop,
        |                          the postmov door / pickup tail and the
        |                          special arms; dogmove.py: dog_move,
        |                          dog_goal, dog_invent, dog_hunger,
        |                          dog_eat, best_target / pet_ranged_attk
        |                          -- the pet; tame.py: tamedog /
        |                          maybe_tame / seffect_taming)
        +-- monster combat         (mhitm.py: mattackm / mdisplacem /
        |                          mdamagem -- monster vs monster; the
        |                          EFFECT-YIELDING PRODUCER: a generator
        |                          that yields intent batches, driven by
        |                          rules.run_effects -- the death-reactive
        |                          loop reads the applied world between
        |                          yields; PLAN-MHITM-PURE.md)
        +-- monster missiles       (mthrowu.py: thitu / m_throw / breamm /
        |                          spitmm / thrwmu / ohitmon; throw.py:
        |                          the hero's dothrow / dofire / throwit /
        |                          autoquiver; bhit.py: the shared flight
        |                          walker)
        +-- teleport               (teleport.py: rloc / rloc_to /
        |                          rloc_pos_ok / mnexto)
        +-- shop                   (shk.py: the shopkeeper -- the price
        |                          chain, the bill, the robbery, the
        |                          dialogue, the movement, the anger
        |                          machine)
        +-- priest                 (priest.py: priestini / intemple /
        |                          do_pray / do_offer / move_special /
        |                          pri_move)
        +-- engrave                (engrave.py: the engrave.c subset)
        +-- kick                   (kick.py: dokick / ghitm)
        +-- apply                  (apply.py: doapply -- the apply.c tool
        |                          dispatcher: the nohands / capacity
        |                          head, the class ladder, the lock-tool
        |                          route, the tin / lighting arms and
        |                          the 22 message-head arms;
        |                          PLAN-APPLY.md, phases 0-F landed)
        +-- dig                    (dig.py: the dig.c port -- dig_typ /
        |                          dig_check / digactualhole / dighole /
        |                          holetime, the dig() occupation
        |                          (use_pick_axe / use_pick_axe2), the
        |                          bury / liquid_flow / mdig_tunnel
        |                          tails; PLAN-APPLY.md, phases A-C)
```

`ui/web/` is the second front-end: the same `step()` behind a small
stdlib HTTP server, whose frames are NetHack's own tiles on an HTML5
canvas (`python -m ui.web`) -- see the tiled-web-port bullet in
"Behaviour decisions".

Events are frozen dataclasses. The UI renders `MessageEvent`s; tests
assert on the whole event list *and* the resulting world state.

The producers that must REACT to their own effects are
**effect-yielding producers** (PLAN-MHITM-PURE.md, PLAN-TRAP-PURE.md,
PLAN-ZAP-PURE.md): core/mhitm.py's `mattackm` / `mdisplacem` (C's
death-reactive NATTK loop) and the ranged chain it delegates to --
core/mthrowu.py's `breamm` / `spitmm` (with `m_throw`, `ohitmon`,
`monshoot`, `thrwmu`, `return_from_mtoss`) and core/mhitu.py's
`mattacku` (phase 4) -- core/traps.py's trap chain (`check_traps` /
`mintrap` / `_trigger_trap` and every `TRAP_EFFECTS` entry, with
`scrolls.explode_generic` the magical-trap blast walk it delegates
to; the caller's reaction is `monmove.mmove`'s trapped head reading
`mon.alive` / `is_stuck(mon)` after the driven `mintrap`) -- and
core/zap.py's beam engine (`dobuzz` / `zap_over_floor` / `zhitu` /
`_buzz_hero` and every `ZAP_EFFECTS` entry; the entry points
`use_wand` / `cast_spell` / `zap` / `breamm` drive it, and
`breamm`'s delegation is the monster side's reaction).  Each is a
generator that
yields a batch of intent events, receives the applied events back
(`gen.send`), reads the world after the send and never writes it (the
item-movement channel -- freeinv / splitobj / place_object / stackobj
-- stays a direct write through the single writers).
`core.rules.run_effects(world, gen, rng)` is the driver: it pumps each
batch through `process_events` before resuming, and returns the
producer's `StopIteration.value` (the `M_ATTK_*` bits) with the applied
stream -- the same `(result, events)` shape the old direct calls had.
The generator is the producer's return value, NOT an Event: a list is
frozen data / a replay, a generator is mutable control flow.

The producer analysis is EXHAUSTED: `dogmove.dog_hunger` /
`dog_starve` (the LAST L1 list-returning producers) converted in
PLAN-DOG-PURE.md, Wave 88 -- they are generators now (the
`EdogEvent` intent carries the edog clock / penalty AND the
halving's `mhpmax` write; `dog_move`'s head drives them with
`run_effects`), and the gate is `tests/test_dogpurity.py`.  What
remains unconverted is the deliberate L3 trampoline (PLAN-MHITM-PURE.md
§6).  The `zap.ZAP_EFFECTS` registry and the `dobuzz` beam walk
WERE the third family to convert (PLAN-ZAP-PURE.md, Wave 86), and
the scroll explosion loops the FOURTH (PLAN-EXPLODE-PURE.md, Wave 87):
`_seffect_fire` / `explode_fire` / `explode_monster` / `mon_explodes` /
`monster_death_effects` are generators now, the entry points
(`read_scroll`, `rules.apply_damage`'s death hook) drive them with
`run_effects`, and the gate is `tests/test_scroll_purity.py`.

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
- Hero hit-point regeneration: C's `regen_hp` (allmain.c 631-686, the
  moveloop's "maybe heal" block, 288-296) is `core.rules.regen_hp`, run
  from `step`'s per-turn upkeep after `tick_actor` and before
  `tick_energy` (C's order: `nh_timeout` -> `regen_hp` -> `regen_pw`).
  A hurt hero heals when `u.ulevel + ACURR(A_CON) > rn2(100)` — the
  roll is spent on every hurt turn — and the `Regeneration` property (a
  worn ring of regeneration, or an intrinsic) adds a guaranteed +1 to
  that roll (1 or 2 hp a turn, never 0).  The encumbrance gate is C's
  636 (`wtcap < MOD_ENCUMBER || !u.umoved`), with `u.umoved` tracked as
  `World.hero_moved` (set by a successful hero step in `step._do_move`,
  cleared by `step` after the upkeep).  `core.rings.tick_rings` no
  longer heals — the ring is `regen_hp`'s `U_CAN_REGEN()` arm (one home
  per C function); the `reached_full` -> `interrupt_multi("You are in
  full health.")` line is live (Wave 230: `World.multi`; the gate stays
  C's `gm.multi > 0` half — the port has no run / travel repeat).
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
  mask (`monstseesu`); the beam's intents are YIELDED by `breamm` and
  applied by the `run_effects` driver at the yield point (PLAN-MHITM-
  PURE.md phase 4: the breath's line and beam events now ride the
  caller's stream once -- the old direct process_events inside dropped
  them; the double-apply trap is closed by the single driver).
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
  (C: 'R'/'r') + `read_scroll()` dispatch 16 of C's `seffects()` —
  blank paper, enchant weapon, enchant armor, destroy armor, remove
  curse, confuse monster, scare monster, teleportation, light, create
  monster, fire, earth, punishment, charging, taming (the last three
  from Waves 55-57, the taming from Wave 68) and identify (Wave 119:
  `seffect_identify` + the core.invent identification machinery —
  `not_fully_identified` / `fully_identify_obj` / `identify_pack` /
  `learnscrolltyp`, through the `DiscoveryEvent` choke point and the
  new `Item.rknown` / `Item.lknown` flags).  The remaining six —
  genocide, gold detection, food detection, magic mapping, amnesia and
  stinking cloud — raise `NotImplementedError` (each names its C
  provenance and the machinery it waits for in the module docstring).
  The teleport collapses C's cursed level-teleport to the random
  floor-tile set; the blessed scroll's getpos destination is asked
  through the COORD question (Wave 217: `scrolltele_prompt` +
  `scroll_coord_prompt`).  Reading a carried
  SPELLBOOK routes to `read_book()` (the collapsed `study_book` /
  `learn()`, spell.c): the spell joins the hero's spell memory
  (`You.spells`, the `SpellMem` slot list) and the book survives —
  C's doread never uses a book up (read.c 609-611); the draw-free
  demo collapse is documented in the module docstring.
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
  `Q` still quits) — one table test pins every binding.  Movement is
  the arrows AND the vi set `h j k l y u b n`, the same one the web
  port binds (C's loot command `l` rides `#loot` in both ports).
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
  `makelevel`.  The special-level work's FIRST piece landed in Wave
  149: `core/selection.py` is the point-set algebra `src/selvar.c` is
  (the 26 functions + the `nhlsel.c` API the `dat/*.lua` level programs
  call), over a `wid` x `hei` grid, with the `TerrainType.MAX_TYPE` /
  `MATCH_WALL` wildcards in `core/types.py` -- PLAN-SPLEV.md phase 1.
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
  them, each named in the module docstrings: mimics, shapechangers,
  the timers (corpse rot / eggs / oil / ice), artifacts, and
  `obj_no_longer_held`'s shop half
  (`costly_alteration`; the crysknife reversion it exists for is
  ported, and `place_object` / `add_to_container` are its two C call
  sites).  Monster groups (`m_initgrp` + the funnel's group gate,
  Wave 146) and monster armour (`worn.m_dowear`, Wave 147 -- a kit is
  now WORN and `find_mac` reads it) landed.  The monster table is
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
  The special-move arms landed in Waves 73-77 (the pet's `dog_move`,
  the covetous attack, the shk / priest, the tengu teleport, the
  monster-key unlock), the monster-target attack arms in Waves 62-67
  (core/mhitm.py: `mattackm` / `mdisplacem` -- monster vs monster)
  and the monster's own missiles / breath in Waves 20-33 and 64-66
  (core/mthrowu.py).  Still future work: remembered positions
  (mux/muy), M2_WANDER, waking sleepers by sound, the swallow head of
  `m_move` (monmove.c 1853-1854 -- no swallow state yet).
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

The queue as of Wave 90 (the catchup wave), in dependency
order.  Every item names the module it lands in and the machinery it
is waiting for.  A landed item is deleted from this list, not struck
out: the history is in `CHANGES.md`.

1. **The effect-yielding-producer analysis is EXHAUSTED** (the pet-
hunger pair `dogmove.dog_hunger` / `dog_starve` LANDED as Wave 88 --
   PLAN-DOG-PURE.md -- the last L1 producers; the gate is
   `tests/test_dogpurity.py`).  The L3 trampoline (`mmove` /
   `_monster_turn` generators) stays deliberately deferred
   (PLAN-MHITM-PURE.md §6).
2. **The scroll `seffects()` queue is EMPTY** (`core/scrolls.py`):
   every ported scroll effect has landed -- the identify scroll in
   Wave 119; the gold- and food-detection scrolls in Waves 120-121;
   the magic-mapping scroll in Wave 126 on the map overlay
   (`do_mapping` / `show_map_spot`, detect.c 1371-1444); the genocide
   and amnesia scrolls in Wave 129; and the stinking cloud in Wave
   131 (`_seffect_stinking_cloud` -> `core.region` -- the port's
   first gas-cloud / region home: `create_gas_cloud` / `run_regions` /
   `inside_gas_cloud` / `expire_gas_cloud`, region.c's gas-cloud
   subset, plus `do_stinking_cloud`'s read.c core; the getpos prompt
   is live (Wave 217: `scroll_coord_prompt` + the COORD question)).
3. **The identification system's remaining half**: the identify scroll
   and its machinery landed in Wave 119 (core.invent's
   `not_fully_identified` / `fully_identify_obj` / `identify_pack`,
   `Item.bknown` / `rknown` / `lknown`, `DiscoveryEvent`'s mark_*
   flags); the potion of seeing landed in Wave 123 (the first
   `object_detect` caller, core.potions' quaff); the appearance
   layer's `doname` BUC gate landed in Wave 124 (objnam.c
   1320-1351 -- a bknown-clear item prints no BUC word, and
   `worldgen._starting_kit` marks the hero's own gear BUC-known like
   C's newgame); and `object_detect`'s detector-gated arms landed in
   Wave 125 (C's `detector` / `class` arguments, the do_dknown /
   observe_recursively observation half and the `if (detector)`
   `strange_feeling` line, detect.c 609-690 -- the quaff passes the
   flask as the detector); and the detect.c map-object display half
   landed in Wave 126 (`do_mapping` / `show_map_spot` / the
   magic-mapping scroll -- the `read.c 2102-2154` row is closed; the
   overlay's window tail -- browse_map / map_redisplay / room_
   discovered -- stays a named `map-display` skip); and the crystal
   ball landed in Wave 127 (`use_crystal_ball` / `furniture_detect` /
   `monster_detect` / `crystal_ball_vision` -- detect.c 797-862 /
   1090-1134 / 1205-1368; the defchars class ladder stays the
   front-end's, the random level_detects arm is the port's default,
   and the `level-detects` / `defchars` / `helpless` / `multi-turn`
   tokens are new ledger rows); and the `oc_charged` ring rungs of
   `charge_ok` / `recharge` landed in Wave 128 (read.c 698-700 +
   802-834 -- the ring's destruction lottery / spin arm and the
   identified-ring suggestion rung; the `read.c 689-725` and
   `read.c 802-834` rows are closed; and the scroll of genocide /
   amnesia landed in Wave 129 (`_seffect_genocide` -- do_genocide's
   ported core, read.c 2827-3017, with the cursed "Sent in" summon
   arm and the self-genocide death -- and `_seffect_amnesia`,
   read.c 1830-1848, the Maud ladder).  The stinking cloud landed
   in Wave 131 (queue item 2); what is left is the identification
   system's own leftovers.
4. **The polymorph wave's phase-E leftovers** (PLAN-POLYMORPH.md --
   the SYSTEM LANDED: `core/polymorph.py`, the potion / wand / trap /
   ring callers, the `step` timer hook, the `apply_damage` form-death
   arm; the wave's own named skips -- `poly_when_stoned`'s
   minstapetrify arm, the slimer / polyfood / mimic rows -- stay
   open): the `worn.can_wear` polyform checks LANDED in Wave 133
   (the whole-form verysmall / nohands gate + the horn / slithy /
   centaur arms; the Upolyd gate deliberately unported -- the
   divergence is recorded in `can_wear`'s docstring) and the
   polymorph KICK-attack loop LANDED in Wave 134 (`kick.
   _poly_kick_monster`, dokick.c 183-223 -- the form's AT_KICK
   attacks replace the encumbrance half; the kick command's first
   generator producer, pumped through `rules.run_effects`; the
   `dokick.c 183-223 -- needs polymorph` row is CLOSED), the death
   ray's form immunity LANDED in Wave 135 (`zhitu`'s nonliving /
   is_demon arm, zap.c 4507-4510 -- the form row answers C's
   `Upolyd &&` gate; the `zap.c 4507-4510 -- needs poly` row is
   CLOSED), the genocide scroll's Unchanging exemption LANDED in
   Wave 136 (`do_genocide`'s 2929-2931 arm -- the self-genocide
   kill gated by `props.has_property(Prop.UNCHANGING)`; the
   `read.c 2929-2931 -- needs polymorph` row is CLOSED), the
   m_consume_obj polyfood / slimer newcham arm LANDED in Wave 137
   (mon.c 1420-1431 -- the `_polyfood` predicate (the port's AD_POLY
   approximation) + the `can_polymorph`-gated newcham call; `newcham`
   gained C's `mntmp` / NC_SHOW_MSG parameters; the `mon.c 1421` +
   `mon.c 1427-1431` rows are CLOSED -- five ledger rows, the
   duplicate docstring pairs), the monmove / meatobj polymorph
   re-read arms LANDED in Wave 138 (mon.c 1636-1638 / 1717-1718 --
   `meatobj` / `meatcorpse` return C's res == 2 early exit when the
   devour CHAMs the eater; m_move's monmove.c 1745 ptr re-read after
   mintrap CLOSED as a VERIFIED-NO-OP -- the port reads `mon.mdata`
   live at every row-read site; six ledger rows closed), the dogfood
   polyfood MANFOOD arm LANDED in Wave 139 (dog.c 1076-1079 -- a
   mtame > 1 non-starving pet CONSIDERS a polyfood corpse; the cham
   lands through the Wave-137 delegate; the `dog.c 1076-1079 -- needs
   poly` rows are CLOSED), and m_lined_up's Upolyd-concealment arm
   LANDED in Wave 140 (mthrowu.c 1385-1389 -- a polymorphed hero is
   NOT lined up on an rn2(25) roll; the `mthrowu.c 1385-1389 -- needs
   poly` rows are CLOSED, the u.uundetected / U_AP_TYPE disjuncts
   behind the new `hero-disguise` token), and weight_cap's Upolyd
   arms LANDED in Wave 141 (hack.c 4313-4323 -- the nymph /
   cwt / size scaling behind `rules.is_polymorphed`, the form row's
   `mlet` / `cwt` / `msize`; the `hack.c 4313-4323 -- needs poly`
   rows are CLOSED; C 4319-4322's strong-human-weight ELSE arm is
   table-unreachable -- named in the pins), and the dogmove
   vampshifter rows CLOSED in Wave 142 as NAMED DIVERGENCES (no code:
   the per-monster `cham` field the macros read, monst.h 228-230, is
   not in the port's table and no pet ever cham's into a
   vampirshifter's weak form -- the `dogmove.c 811-820` +
   `dog.c 1093-1096` rows are CLOSED); what is
   left is the remaining `poly` / `polymorph`-token rows (Wave 142's
   verified finding: the dogmove rows were NOT the last ones --
   fourteen `poly` rows (mthrowu's ucatchgem, monmove /
   traps' poly_when_stoned, stairs' restore_cham, rules'
   vamp_stone, throw x3, mhitm x6) and eight `polymorph` rows
   (kick x2, scrolls x5, mhitu, uhitm) are still live, waiting for
   the `cham` field / rock / hero-catch / gremlin machinery, NOT for
   the polymorph system -- neither token enters `LANDED_SYSTEMS`
   until its LAST row closes) +
   the remaining "no
   polymorph"
   docstring closures (each lands as its caller needs it -- the
   plan's §4 item 10 rule), and the §8 hand-offs (`#monster`
   abilities, the controlled path, the dragon-armor merge).
   Tracked in HANDOFF §5.
5. **The monster-AI residues** (the named skips of Waves 60-91): the
   `u.uswallow` head of `m_move` (monmove.c 1853-1854 -- needs the
   swallow machinery; porting the gate alone would be dead code),
   `revive_corpse` (the timeout.c wave), the `mstun` write (no
   monster-stun field), and `domonnoise`.  The `setmangry` anger
   bookkeeping LANDED with Wave 143 and its WIRING LANDED with Wave
   144 (`core/monmove.py` -- `setmangry` + `peacefuls_respond` +
   the timed `monflee`; the kick / mthrowu / tame / traps / region /
   ghitm-wakeup sites now call it, the last `anger` / `setmangry`
   rows CLOSED and both tokens retired -- the explode rows
   re-tokened to `engulf` / `wake-nearby`; the `Trap.madeby_u` field
   exists but no arming system writes it yet).  The catchup machinery LANDED with
   Wave 90 (PLAN-CATCHUP.md -- `mon_catchup_elapsed_time` + the
   `mlstmv` clock writers + the level-revisit hook); the tracking
   system LANDED with Wave 91 (PLAN-TRACK.md -- `core/track.py` +
   `Monster.mtrack` + the m_move / dog_move readers + the writer
   wiring); `mon_arrive`'s migration half stays unported (no
   migrating monsters).  The `dogfood` residues of Wave 89 stay
   named (the `opoisoned` head, `is_quest_artifact`, the royal jelly's
   `grow_up` half) -- each waits on its own system (the poison /
   quest / grow_up waves); the polyfood MANFOOD arm LANDED with Wave
   139 (the cham wave's delegate), and the garlic arm's
   `is_vampshifter` disjunct CLOSED as a NAMED DIVERGENCE with Wave
   142 (the per-monster `cham` field is not ported).
6. **The genesis residue**: PLAN-MAKEMON phase F is DONE (Wave 146 --
   `initgrp` + the funnel's LIVE group gate, `clone_mon`,
   `unmakemon`; the `clone` token retired; `grow_up` + the growth
   tables landed with Wave 145, the `growth_tables` token in
   `LANDED_SYSTEMS` with its ONE remaining jelly row kept as a named
   divergence; `split_mon`'s monster arm deferred -- its caller is
   unported).  `m_dowear` LANDED with Wave 147 (worn.c 756-1002 +
   the funnel's C 1445 call -- a monster's kit is WORN and find_mac
   reads it; the twelve new ledger rows are the C side effects the
   port cannot run yet, all off the creation=TRUE path).  The residue
   is CLOSED with Wave 148: `mkobj_erosions`' rust / rot / corrode
   arms (core.mkobj -- both counters, the greasing roll outside C's
   if/else, may_generate_eroded's C gate with its one `move-counter`
   skip) and the muse.c item pickers (core.muse -- rnd_offensive_item
   / rnd_defensive_item / rnd_misc_item, wired into the m_initweap /
   m_initinv tails; four new ledger rows, the is_vampshifter disjunct
   a named divergence).
7. **PLAN-SPLEV.md** -- **phases 1-9 COMPLETE (Waves 149-187)**: the
   selection algebra, `core/selection.py` (the
   26 `selvar.c` functions + the `nhlsel.c` API, the `TerrainType.MAX_TYPE`
   / `MATCH_WALL` wildcards); the map-fragment reader, the `char2typ`
   legend and the coordinate frame, `core/mapfrag.py`; `core/des.py`
   (phases 3-5: the 34 `des` methods, the room stack, `des.monster` /
   `des.object`); `core/splev.py` (phase 6: the `load_special` post
   passes); the level programs (phase 7: 103 programs registered in
   `core/levels/__init__.py`, the registry + `build_level`);
   `core/dungeon.py` + `core/dungeon_data.py` (phase 8 part 1: the
   dungeon topology -- the `d_level` pair, the `Dungeon` / `TopoLevel`
   / `Branch` records, the placement walk, the accessors, the `In_*`
   predicates); the branch stairs / portals (phase 8 part 2, Wave 183:
   `place_branch` + `mkportal` in `core/mklev.py`, the stairway
   `tolev` + the tolev-driven `go_stairs` in `core/stairs.py`,
   `branch_codes` in `core/dungeon.py`); the fillers and mazes
   (phase 9, Wave 184: `core/mkmaze.py` -- `create_maze` / `walkfrom`
   / `mazexy` / `okay` / `maze0xy` / `maze_inbounds` /
   `maze_remove_deadends` / `populate_maze` / `makemaz` / `mktrap_maze`
   / `lvlfill_maze_grid` / `maze1xy` / `fill_empty_maze` -- +
   `core/des.py`'s `mazewalk` + `level_init`'s MAZE / MAZEGRID arms;
   the four standing `mazewalk` SKIP rows closed).  Wave 187 closed the phase's
   last item, the per-dungeon fillers: `core/levels/minefill.py` +
   `core/levels/hellfill.py` + the new `core/nhlib.py` (`percent` /
   `whole_map` / `hell_tweaks`) + `core.dungeon.invocation_lev`.
   What is left: the makemaz
   protofile registry (the named skip, `mkmaze.c 1129-1195 -- needs
   proto-registry`), phase 10 (Sokoban / Gehennom / the Quest /
   the Planes), and the §6 queue's rows 11-13 (Gehennom: 9 of 11
   files need the mazegrid init; the Quest: COMPLETE; the Planes).
   The phase-0 gaps still open: the 80x21 `Map` + console viewport
   (the generators still build 40x20), lighting, the full trap table.
8. **The endgame surface and the gods**: the Amulet, the planes, and
   the `core.stairs` win stand-in ("reach depth 20"; the old "all
   monsters cleared" arm is RETIRED -- reaching the bottom level is
   the only victory); `src/pray.c` (prayer / sacrifice / donation / altar
   wrath / the priest_talk service economy) -- `#pray` / `#offer`
   still refuse with C's misaligned-altar line.
9. **One home per C function**: `core/worn.py` still has the 16
   `<Type>_on` / `<Type>_off` stubs.  (`core/weapon.py`'s 11 stubs
   are down to 5 -- Wave 267 moved the monster weapon-selection family
   (`select_rwep` / `select_hwep` / `mon_wield_item` /
   `possibly_unwield` / `mwepgone` / `setmnotwielded`) out entirely:
   their real implementations already lived in `core/mthrowu.py`, and
   the stub names are GONE from `core/weapon.py`, so a caller that
   imports a moved name from the old home fails at import.  The
   remaining 5 are the artifact pair `special_dmgval` / `silver_sears`
   (do_wear.c / worn.c) and the menu trio `add_skills_to_menu` /
   `show_skills` / `enhance_weapon_skill` (cmd.c).)
10. **The remaining plan residue**: the ring active effects
   (PLAN-RING.md), `#adjust` (PLAN-INVENT phase H), the loot menus
   (`loot_classify` / `loot_xname` -- a monster-pack wave).
11. If the system/entity matrix grows, evolve into a lightweight ECS
    -- the events-out design stays the same.

## Definition of done for a wave

A wave is not finished until **all** of these hold.  The things that
keep rotting are the things that are not in the loop:

- the code and its tests: whole-suite green, `mypy` clean, flake8 /
  black clean, and the mutation check the round actually made
  (recorded in `CHANGES.md`);
- the module docstrings the wave touched say what is now true -- the
  docstrings *are* the status of the port;
- `ARCHITECTURE.md`'s `step()` diagram and this queue are still true:
  fix the line the wave invalidated, in the same commit;
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (`python nethack_index/tools/generate_index.py`; the
  same code is `pytest nethack_index/tools/tests`; `--check` says
  whether the file on disk is stale);
- the `PLAN-*.md` status header of the plan the wave belongs to is in
  sync, and `done/README.md`'s tables when a plan is archived;
- `HANDOFF.md` §2 carries the CURRENT wave only (its §1 says so);
- every `SKIP:` marker the wave retired is gone, and every new one is
  marked (below).

## The skip ledger (`SKIP:` markers)

A deferred branch is a fact about the port, so it is written down in a
form a machine can read.  The marker is one line, in a comment beside
the deferred branch (or in the docstring, when the branch has no code
site of its own):

    SKIP: <c file> <span> — needs <machinery> — <what is deferred>

for example:

    # SKIP: monmove.c 1853-1854 — needs swallow — the u.uswallow head
    # SKIP: read.c 1680-1720 — needs poly — the polyfood arm of m_consume_obj

`needs` is the machinery the branch waits for, in the same vocabulary
the PLAN-*.md files use (`swallow`, `poly`, `shop`, `tame`, `light`,
`timeout`, `ident`, `gods`, `splev`, ...).  `tools/list_skips.py`
collects them:

    python tools/list_skips.py            # one row per marker
    python tools/list_skips.py --by-need  # grouped by the machinery waited for
    python tools/list_skips.py --check    # exit 1 on a malformed marker
    python tools/list_skips.py --retired  # rows whose machinery HAS landed

The rule that keeps the ledger honest: **when the machinery a marker
names lands in a wave, that marker is the wave's work** -- the branch
is closed and the marker deleted in that same commit.  A marker whose
`needs` is already in the tree is a live divergence, not a plan.

`--retired` applies that rule mechanically: it cross-checks every
`needs` token against `LANDED_SYSTEMS` in the same file, a conservative
hand-curated map of the systems that HAVE landed (15 tokens = 159
candidate rows at Wave 118), and prints them as the feature-wave
shortlist.  A landing wave adds its entry there in the same commit it
deletes the markers it closes; `tests/test_skip_markers.py` pins the
map's keys, the token vocabulary and the ledger size.
