# PLAN-EXPLODE-PURE — the scroll explosion loops as effect-yielding producers

Status: LANDED (Wave 87).  `_seffect_fire`, `explode_fire`,
`explode_monster`, `mon_explodes` and the monster-death hook's
`monster_death_effects` are GENERATORS that yield intent batches; the
entry points (`read_scroll`, `rules.apply_damage`'s death hook) stay
list-returning and DRIVE with `core.rules.run_effects`.  The scroll
explosion loops — HANDOFF §5's first remaining target of the
producer-conversion analysis — are the tree's FOURTH effect-yielding
producer family.

## Why

The analysis (ARCHITECTURE.md's queue item 1) measured these two
walks as a "measured pass" — but the discipline they need is the same
as the trap chain's, and two latent double-draw shapes were found in
the review:

- `_seffect_fire` called `monstseesu` / `monstunseesu` inline (the
  zap-pure wave already turned both into `SeenResEvent` intents) and
  its confused burn arm applied its `DamageEvent` with an inline
  `process_events`;
- `_hero_fire_injury` called `worn.burnarmor` inline (the trap-pure
  wave already turned `burnarmor` into `BurnArmorEvent`) and applied
  the hero's damage inline;
- a gas spore killed by ANOTHER monster's blast applied its own
  blast through `apply_damage`'s death hook as a list-on-list — the
  `events += List[List[Event]]` shape that would have leaked a list
  into the stream the moment `explode_monster` became a generator.

The walk discipline (the later square's reads see the earlier victim's
APPLIED world) is C's shape: every effect is complete before the walk
steps on (explode.c 454-456's own comment — "apply effects to monsters
and floor objects first, in case the damage to the hero is fatal").

## The shape

- `_seffect_fire` is a generator; `read_scroll` (the doread entry
  point) DRIVES it with `run_effects` and appends the applied stream.
  The scroll's consumption (`useupall`, C 1866 — before the effect)
  stays a direct write: the item-movement channel is the standing
  exception.
- `explode_fire` / `explode_monster` are generators: the "Boom!"
  line, each square's caught-in / resists line and its `DamageEvent`
  are separate yields (the walk order is C's row-major one); the
  hero's injury and the noise wake yield `_hero_fire_intents` /
  `_hero_blast_intents` / `_wake_nearto_intents`.
- `_hero_fire_injury` becomes a pure intent helper
  (`_hero_fire_intents`): the fire-resist gate and the Invulnerable
  arm stay decisions; the burnarmor becomes a `BurnArmorEvent`; the
  damage a bare `DamageEvent`.
- `mon_explodes` is a generator (its dice stay in C's order, first);
  `monster_death_effects` is a generator that RETURNS C's
  corpse_chance answer; `rules.apply_damage`'s death hook drives it
  with `run_effects` (the hook's own draws — the spore die and the
  blast walk — keep their stream position: the driver applies each
  batch before the walk resumes, exactly as the old inline
  application did).

## The intents (all EXISTING — no new event class)

| intent | C writer | applier |
|---|---|---|
| `SeenResEvent(mask, learn)` | `monstseesu` / `monstunseesu` (read.c 1875-1887's fire arms) | `apply_seen_res` |
| `DamageEvent` | the blast / burn / hero damage | `apply_damage` |
| `BurnArmorEvent(target)` | `burnarmor` (explode.c 613-616, the fire arm) | `apply_burn_armor` |
| `StatusEvent(effect="wake")` | `wake_nearto` (explode.c 693-699) | the status arm |

## The draw-order facts (all pinned)

- The applied batches draw NOTHING on the pinned paths: `apply_damage`
  draws only on a kill (the XP level-up — the fire fixtures sit at
  uexp 0 < newuexp(2) = 40, the `_fire_world` / `_spore_world`
  house rule), `apply_burn_armor`'s walk draws at the same stream
  position the inline call did, the seen-res writers and the wake
  arm are draw-free.
- So every pinned `SeqRng` budget is byte-identical and the whole
  pinned suite re-greens without re-grounding.
- The gas-spore hook keeps its draw order through the driver: the
  `d(4, 6)` die, then the walk's per-square resist lottery, then the
  hero arm — the same order the inline application spent them in.

## The gate (tests/test_scroll_purity.py)

The traps / zap gates' shape, restricted to the producers: every
producer is a generator function; no producer assigns a Monster or
Item field; no producer calls a mutation choke point or a writer the
appliers own (`process_events`, `run_effects`, `apply_damage`,
`teleport_to_floor`, `burnarmor`, `monstseesu`, `monstunseesu`,
`useupall`, `useup` — the scroll consumption stays in the entry
point); the call sites (`read_scroll`, `rules.apply_damage`) drive the
producers with `run_effects` and never call them bare.

## Exit

- whole suite green, mypy / flake8 / black clean;
- the mutation checks (recorded in CHANGES.md);
- the docstrings the wave touched say what is now true;
- ARCHITECTURE.md's queue + the "producers NOT converted" paragraph
  fixed in the same commit.