# Wave 255 lessons (archived by Wave 256)

**Wave 255 (the swallowed-hero interactions, part 5) lessons**

- **The `Item` dataclass needs the coarse `otype` field** (a required
  positional) -- the fixture recipe is `test_mthrowu._item`'s shape:
  the coarse ObjectType mapped from the ObjClass, the fine otyp /
  oclass / name from `OBJECTS[otyp]`.  `Item(id=..., name=...)` alone
  raises TypeError at construction.
- **A swallowed `thitmonst` hit's draw budget is dieroll + dmgval base
  die + exercise gain die, IN THAT ORDER** -- `_hit_line` runs BEFORE
  the `exercise(A_DEX)` call, and the dagger (WEAPON class, neither
  ammo nor missile) spends NO mulch die.  A GEM (the flint) is sling
  ammo in the port's table and DOES spend the mulch chance die + the
  flint save die.  Read the traceback's last frame to find which roll
  the pin forgot (the standing Wave-241 rule, re-confirmed).
- **The petrify pin needs an engulfer that is an ANIMAL and does NOT
  resist stone**: the cockatrice itself is a stone resistor (MR_STONE
  in its row) -- C's `minstapetrify` reads `resists_ston` on the
  engulfer and no-ops on it.  The purple worm is M1_ANIMAL with no
  MR_STONE (and it is the port's only AD_DGST engulfer -- the
  "entrails" trail pin).
- **A silent-arm pin must assert the SILENCE** (`_msgs(events) ==
  []`), never a surface-word guess: the first hitfloor pin asked for
  "the stone floor" and the mutation SURVIVED (the port's surface word
  is "floor" / "ground" -- the leaked line said "The dagger hits the
  floor.").  The re-grounded pin catches the mutation.
- **C's 2268-2273 kill-consume reads the port's DamageEvent, not the
  state**: the port's `_hit_line` emits the damage intent and the
  DRIVER applies it, so `target.alive` is still True inside
  `thitmonst` -- the killed-engulfer arm scans the event list for a
  DamageEvent whose amount covers the target's hp.