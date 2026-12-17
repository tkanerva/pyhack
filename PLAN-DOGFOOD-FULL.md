# PLAN-DOGFOOD-FULL.md — the typed-food-rows wave (LANDED)

**Status: LANDED (this wave).**  The full `dogfood` switch (src/dog.c
999-1138) replaced the Wave-73 stand-in, and `same_race` (src/mondata.c
771-871) landed in `core/mondata.py` as its humanoid-cannibal arm's
dependency.

## 1. What landed

- `core/dogmove.py`'s `dogfood` is now C's FULL function: the
  `obj_resists(0, 95)` head, the FOOD_CLASS head (fx / fptr), the
  Rider / flesh-petrifies arms, the killer-bee royal-jelly arm (the
  queen-bee TEST live through a new `_find_monster` world scan), the
  carni/herbi gate, the LIVE starving / mblind heads, the ghoul arm
  (the aged-corpse DOGFOOD / stale-egg CADAVER rows, `Item.age` for
  C's `peek_at_iced_corpse_age`, obj.h's `stale_egg`), the full
  per-otyp switch (the meat rows, EGG + the pyrolisk arm, CORPSE +
  the aged / acidic / poisonous POISON arms + the vegan /
  humanoid-cannibal / generic rows, GLOB_OF_GREEN_SLIME,
  CLOVE_OF_GARLIC, TIN, APPLE, CARROT, BANANA, the `> SLIME_MOLD`
  default with the starving ACCFOOD upgrade) and the non-food default
  tail (the strangulation-amulet / slow-digestion TABU, the silver /
  cube-organic / metallivorous arms, the UNDEF tail).
- `core/mondata.py`'s `same_race` (C 771-871): the full arm chain
  MINUS the big_to_little / little_to_big growth-table walk (849-857,
  a SKIP marker — the grow_up machinery, PLAN-MAKEMON phase F).  The
  gargoyle / bee / long-worm pair arms (859-866) are explicit and
  carry the pair behaviour the skipped walk would have given.
- `core/mondata_data.py`: the PM_ anchor set grew (PM_GARGOYLE,
  PM_WINGED_GARGOYLE, PM_KILLER_BEE, PM_LIZARD, PM_LICHEN,
  PM_PYROLISK, PM_QUEEN_BEE).
- `tests/test_dogfood_full.py`: 17 new pins (the switch arms, the
  ghoul arm, the non-food tail, the same_race arms).

## 2. Named skips (each with its C span)

- dog.c 1006 — the `opoisoned` head (no `Item.opoisoned` field).
- dog.c 1008 — the `is_quest_artifact` disjunct (no quests).
- dog.c 1033 — the royal jelly's `grow_up` half (the DOGFOOD answer
  stands; nothing grows a bee into a queen).
- dog.c 1078 — the polyfood MANFOOD arm (no polyfood / polymorph).
- dog.c 1094 — the garlic arm's `is_vampshifter` disjunct (no cham
  field; the `is_undead` half is live but FIXTURE-UNREACHABLE — see
  §4's masked-gate note).
- mondata.c 843-857 — the growth-table walk (SKIP marker).

## 3. The re-grounded pins (C wins, documented)

The Wave-73 stand-in ranked a carrot / pancake DOGFOOD for ANY
carnivore / herbivore.  C's real arms (1099-1113) rank them MANFOOD
for a plain carnivore (the ACCFOOD upgrade only when starving).  The
CONSEQUENCE chain through the eat path:

- `dog_invent`'s eat arm (`edible <= CADAVER`, dogmove.c 439-443) no
  longer fires for a non-starving dog's carrot — the re-grounded pins
  in test_apport / test_dogeat / test_dogmove / test_petmemory carry
  a MEATBALL (C 1059-1064: DOGFOOD for a carnivore) where the wave's
  fixture needs an eaten food.
- `test_dogfood_carrot_is_dogfood_for_a_carnivore` became
  `test_dogfood_carrot_is_manfood_for_a_carnivore` (+ a blind-dog
  DOGFOOD pin, C 1041-1042's mblind arm).
- `test_dog_goal_food_beats_the_hero` / the ogoal-clearing pin use a
  meatball (MANFOOD is not a goal rank, C 545).
- The cursed-carrot pin: the cursed carrot now ranks MANFOOD, fails
  the eat gate, and the FETCH lottery misses — ONE die, not eaten.

**Draw discipline held:** no new lottery sites; the rank answers
changed but every `obj_resists` die stays spent at the same call
sites (the head runs before the switch), so no `SeqRng` budget moved
except the two pins above whose ITEM changed (the die count is
unchanged; the fixture's food row changed).

## 4. Mutation checks (each restored, re-verified)

- the ghoul arm gate neutered (`if False and ...`): exactly the ghoul
  pin red.
- the CORPSE POISON arms neutered (`if False:`): exactly the 3
  corpse pins red.
- the strangulation / slow-digestion TABU arm neutered: exactly the
  TABU pin red.
- the garlic arm's undead TABU arm: a DOCUMENTED MASKED GATE — C
  1035's diet gate runs first and no ported undead row carries a diet
  flag, so no fixture can reach it (the unrepresented-row rule); the
  code site carries the note.

## 5. C facts pinned

- C 1101-1102's carrot arm is `(herbi || mblind) ? DOGFOOD :
  starving ? ACCFOOD : MANFOOD` — a plain carnivore's carrot is
  MANFOOD, the Wave-73 stand-in's DOGFOOD was the reduction.
- C has NO pancake arm in dogfood's switch (5.0): the pancake takes
  the default with the SLIME_MOLD split (AFTER slime mold in
  objects.h → the carnivore side).
- C's `same_race` S_ZOMBIE arm is per-MLET: two zombies of different
  bases DO match; a living human does NOT match its zombie form (the
  player-race head fires first, and the zombie row carries no
  M2_HUMAN).
- C's goblin vs orc is TRUE (both rows carry S_ORC — the mlet is the
  species group).
- The gelatinous-cube corpse is BOTH vegan (S_BLOB) and acidic
  (M1_ACID): C 1073's acidic arm fires first for a non-resister.
- Every ported metallivorous / undead row carries NEITHER diet flag,
  so the tin ACCFOOD answer and the garlic TABU arm are
  fixture-unreachable (the standing unrepresented-row rule).