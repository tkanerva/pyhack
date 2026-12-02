# Session log: `tests/test_hunger.py` (verified)

Ground truth: `src/eat.c` (`gethungry`, `newuhs`, `unfaint`, `is_fainted`, `lesshungry`, `morehungry`, `choke`, `doeat`, `start_eating`, `eatfood`, `done_eating`, `fprefx`, `rottenfood`, `init_uhunger`, `hu_stat`), `include/objects.h`
(the food rows), `include/youprop.h`, `include/hack.h` and
`src/spell.c`.  The reusable facts:

- the `newhs` ladder (eat.c 3374) is `h > 1000` SATIATED, `h > 150`
  NOT_HUNGRY, `h > 50` HUNGRY, `h > 0` WEAK, else FAINTING -- every
  boundary strict.  `hu_stat[]` is exactly `"Satiated", "        ",
  "Hungry  ", "Weak    ", "Fainting", "Fainted ", "Starved "`.
- `gethungry` (3168): early-out `u.uinvulnerable ||
  iflags.debug_hunger`; the ordinary `u.uhunger--` needs
  `(!Unaware || !rn2(10))` (the rn2(10) is drawn ONLY when Unaware,
  i.e. `gm.multi < 0 && (unconscious() || is_fainted())`, youprop.h
  399) AND a food-eating hero AND `!Slow_digestion`;
  `accessorytime = rn2(20)` is rolled UNCONDITIONALLY (3196); the odd
  half burns Regeneration and heavy encumbrance, the even half burns
  Hunger and Conflict and then switches on 0/4/8/12/16 (left ring,
  worn amulet, right ring, `u.uhave.amulet` = carrying the real
  Amulet); ends with `newuhs(TRUE)`.
- ring/amulet cases: `uleft`/`uright` except MEAT_RING, burn when
  `spe` nonzero or the type is not `oc_charged` -- plus, for
  RIN_PROTECTION only, when it is the hero's sole protection source
  (`(EProtection & ~W_RING) == 0`, the case-4/12 clauses pyhack
  drops).  A worn FAKE_AMULET_OF_YENDOR is free.
- case 0 fires only when the slow digestion is NOT a worn
  RIN_SLOW_DIGESTION.  Note the double effect: Slow_digestion also
  suppresses the ordinary decrement, so the intrinsic case loses ONE
  point (899) and the ring case loses NONE (900) -- the old 898/899
  pair was impossible in C.
- `newuhs(incr)` (3367): `newhs == FAINTING` ->
  `div = sgn(h) * ((abs(h) + 5) / 10)`; `is_fainted()` forces
  newhs = FAINTED; the faint fires on `u.uhs <= WEAK ||
  rn2(20 - div) >= 19` (so 1 in 20 at div 0, 3 in 22 at div -2), gated
  on `!is_fainted() && gm.multi >= 0`, duration `10 - div`;
  the ELIF `u.uhunger < -(100 + 10*ACURR(A_CON))` is the starvation
  death (STARVED, killer "starvation", `done(STARVING)`); the message
  switch only speaks for HUNGRY (`are beginning to feel hungry` at
  h >= 145 else `feel hungry`; `only feel hungry now` when !incr) and
  WEAK (`are beginning to feel weak` at h >= 45 else `feel weak`;
  `are still weak`; C prints `Wizard/Elf/Valkyrie needs food, badly!`
  instead for those roles); then `if ((Upolyd ? u.mh : u.uhp) < 1)` ->
  "You die from hunger and exhaustion." (killer "exhaustion").
- `lesshungry` (3294): `canchoke` is snapshotted at meal start
  (`u.uhs == SATIATED`, 3082); `>= 2000` -> choke; `>= 1500 &&
  !Hunger` -> the once-per-meal "You're having a hard time..." line
  (+ `gm.multi = -2` outside a meal); ends with `newuhs(FALSE)`.
- `choke(food)` (245): early-return unless `u.uhs == SATIATED` (the
  AMULET_OF_STRANGULATION exception aside);
  `Breathless || Hunger || (!Strangled && !rn2(20))` survives ->
  vomit + `morehungry(Hunger ? u.uhunger - 60 : 1000)`; else
  "You choke over your %s." with `foodword()` = the flat class word
  ("food" for all FOOD_CLASS), killer = `killer_xname(food)`.
- meal bookkeeping: `reqtime = oc_delay` (apple 1, melon 1, tripe 2,
  cram 3, food ration 5, K-ration 1, C-ration 1), `nmod =
  -oeaten/reqtime`, so a bite is `nutrition / reqtime` (cram 200,
  tripe 100, food ration 160); nutrition column of `objects.h`:
  apple 50, melon 100, tripe 200, cram 600, food ration 800,
  K-ration 400, C-ration 300.  A one-bite meal is finished inside
  `start_eating` with NO occupation and NO "You finish" line.
- `doeat` order: floorfood -> is_edible ("You cannot eat that!") ->
  worn mask `W_ARMOR|W_TOOL|W_AMUL|W_SADDLE` ("You can't eat something
  you're wearing.") -> the rotten-food branch (`otmp->cursed ||` age +
  `!rn2(7)`) -> `fprefx` -> nutrition -> `start_eating`.
  **A cursed food is a ROTTEN food** ("Blecch!  Rotten food!", rn2(4)
  dizziness, rn2(4) blindness, rn2(3) unconsciousness, `oeaten >>= 1`,
  no meal that turn) -- only a cursed FORTUNE_COOKIE reaches
  `give_feedback`'s "terrible!".
- `fprefx` (2104): FOOD_RATION `<= 200` "This food really hits the
  spot!" / `< 700` "This satiates your stomach!" / else silent; tripe
  for a non-carnivorous humanoid "Yak - dog food!" + a free
  `more_experienced(1, 0)` + `rn2(2)` vomiting; the give_feedback
  default prints `This <xname> is <terrible!/bland./delicious!>`
  (bland for CRAM/K/C rations).
- `spelleffects_check` (spell.c 1271): `u.uhunger <= 10` (except
  SPE_DETECT_FOOD) -> "You are too hungry to cast that spell.", no
  turn; a cast then COSTS `energy * 2` nutrition (halved at INT 15 for
  a Wizard, floored at `u.uhunger - 3`) -- pyhack does not charge it
  yet.
- the UNIX build prints "Core dumped." for a plain apple/pear before
  `give_feedback` (`#ifdef UNIX`, eat.c 2192) -- an easter egg the port
  skips.
- `ate.c`'s `eatfood` occupation needs ONE MORE round than the port:
  the final bite only returns "still busy" and `done_eating(TRUE)`
  (the "You finish eating ..." line) comes on the next round.

`black` and `flake8` are clean on the file.
