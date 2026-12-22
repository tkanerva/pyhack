# PLAN-ZAP-PURE — the beam engine as an effect-yielding producer

Status: LANDED (Wave 86).  The `dobuzz` beam walk, `zap_over_floor`,
`zhitu`, `_buzz_hero`, `zap`, `use_wand` and every `ZAP_EFFECTS` entry
are GENERATORS that yield intent batches; the driver
`core.rules.run_effects` applies each batch before the producer
resumes, and the beam READS the applied world.

## Why

PLAN-MHITM-PURE.md gave the producer protocol to `mhitm`;
PLAN-TRAP-PURE.md gave it to the trap chain.  `core/zap.py` was the
third target in ARCHITECTURE.md's queue and the second-biggest win of
that analysis: the walk re-reads `world.monster_at(pos)` every square
while its registry mutated in place (`_zap_polymorph` wrote
`target.name`, `_zap_cancellation` called `cancel_items`,
`_zap_teleport` moved the monster mid-walk) and `zap_over_floor` /
`zhitu` / `_buzz_hero` wrote inline (`cvt_sdoor_to_door`,
`destroy_door`, `burn_web`, `monstseesu`, `erode_armor`,
`setnotworn`, `stop_occupation`).  A later victim's decision now reads
an earlier victim's applied state — C's shape, where every effect is
complete before the walk steps on.

## The shape

- `ZAP_EFFECTS` entries: `effect(world, caster, target, spec, rng) ->
  Generator[List[Event]]`.  The damage rows keep their pure decision
  (`_emit_damage`, rolls included — the die order is C's) and yield a
  one-batch generator.  The four stateful rows (POLYMORPH,
  CANCELLATION, TELEPORT, UNDEAD_TURNING's `name` read) become
  generators yielding intent batches.
- `zhitu` is a generator; the disintegration arms yield their
  `UnwornEvent`s (the `setnotworn` writes) as INTENTS, in C's order,
  BEFORE the lethal `DamageEvent`.  (Wave 224: the arms now call
  `worn.disintegrate_arm` — which clears the slot AND removes the
  item inline, C's `wornarm_destroyed` — and yield its message
  events; `zap.py` no longer emits `UnwornEvent`.)
- `zap_over_floor` is a generator that RETURNS C's `rangemod` (the
  walk applies it — dropping it is the §6 trap) and yields
  `TrapDestroyedEvent` / `SecretDoorEvent` / `DoorDestroyEvent`.
- `dobuzz` is a generator that RETURNS nothing; callers that need the
  outcome read the applied world (the protocol's rule).
- `zap` / `use_wand` / `cast_spell` / `breamm` stay list-returning
  entry points: they drive the producer with `run_effects` and return
  the applied stream (C's entry points apply; the walk is pure).

## The new intents (core/events.py + the rules appliers)

| intent | C writer | applier |
|---|---|---|
| `PolymorphEvent(target, new_name)` | bhitm WAN_POLYMORPH (`target.name`) | `apply_polymorph` |
| `CancelItemsEvent(target)` | bhitm WAN_CANCELLATION (`cancel_items`) | `apply_cancel_items` |
| `TeleportEvent(target)` | bhitm WAN_TELEPORTATION (`teleport_to_floor`) | `apply_teleport` (reuses the "teleport" status arm — the move happens EXACTLY ONCE; the old `_zap_teleport` returned `teleport_to_floor`'s list and `process_events` applied its StatusEvent a SECOND time: the pre-existing double-teleport is gone) |
| `SeenResEvent(mask, learn)` | `monstseesu` / `monstunseesu` (mondata.c 1556-1582) | `apply_seen_res` |
| `UnwornEvent(target, item_id)` | `setnotworn` (the Wave-31 zhitu disintegration stand-in, C 4479-4506; unemitted since Wave 224's `worn.disintegrate_arm`) | `apply_unworn` |
| `TrapDestroyedEvent` (REUSED) | `delfloortrap` (the burning web) | `apply_trap_destroyed` |
| `SecretDoorEvent(pos)` | `cvt_sdoor_to_door` (C 5412-5423) | `apply_secret_door` |
| `DoorDestroyEvent(pos, damgtype)` | `destroy_door` (C 5426-5501) | `apply_door_destroy` |

`ErodeArmorEvent` is REUSED for `zhitu`'s acid-corrosion arm.

## The draw-order facts (all pinned)

- The applied batches draw NOTHING on the pinned paths: `apply_damage`
  draws only on a kill (the XP level-up) or an AT_BOOM death;
  `put_to_sleep` / `apply_stuck` / the status setters draw nothing;
  `teleport_to_floor` draws (`choice`) but its position was drawn at
  PRODUCTION time before (the old code drew it inside the effect, the
  new code inside the intent's application — one draw either way, the
  same value); `erode_armor` draws its slot walk, unchanged; the
  `stop_occupation` throw into a primed occupation generator runs that
  generator's own draws at the same stream position as before.
- So the per-square `SeqRng` budgets of test_zap / test_breathb/c/d /
  test_breathe / test_spells / test_experience are byte-identical, and
  the whole pinned suite re-greens without re-grounding.
- `zhitu`'s disintegration arms now apply their `setnotworn` writes
  through the driver before the walk continues: C applies them inline
  too (the applied-at-yield shape is C's, not a divergence).  Since
  Wave 224 the arms call `worn.disintegrate_arm` directly (the slot
  clear and the pack removal are one `invent.delobj` write).

## The gate (tests/test_zap_purity.py)

The traps-purity gate's shape, restricted to the producers: every
producer is a generator function; every `ZAP_EFFECTS` entry returns a
generator (a bare dummy call runs no body); no producer writes a
Monster or Item field; no producer calls a mutation choke point
(`process_events`, `run_effects`, `apply_damage`, `teleport_to_floor`,
`cancel_items`, `monstseesu`, `monstunseesu`, `erode_armor`,
`setnotworn`, `destroy_door`, `burn_web`, `delfloortrap`,
`cvt_sdoor_to_door`, `stop_occupation`, `heal`); the call sites
(`breamm`, `use_wand`, `cast_spell`, `zap`) drive the producers with
`run_effects` and never call them bare.

## Exit

- whole suite green, mypy / flake8 / black clean;
- the mutation checks (recorded in CHANGES.md);
- the docstrings the wave touched say what is now true;
- ARCHITECTURE.md's queue + the "producers NOT converted" paragraph
  fixed in the same commit.