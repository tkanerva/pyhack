# HANDOFF lesson blocks: Waves 227-228

(Archived from HANDOFF.md §4 by Wave 229's compaction; the waves
are DONE -- read CHANGES.md.)

**Wave 228 (the `roles` sweep's tail) lessons**

- **`count_buc` / `tally_bucx` / `allow_category` take the `World` now**
  (the role read is C's global `gu.urole`): the port's tallies used to
  take a bare `Monster`.  A signature that needs a C global goes back to
  `world` -- the `class_letters` and `ui.console._type_choices` callers
  pass it through.
- **C writes the Cleric `bknown` BEFORE the filterfunc test** (invent.c
  3600-3601 precede 3603-3604) and BEFORE the class filter's rejection
  (pickup.c 538-539 sits between the coins' early answer 535-536 and
  the class test 561-562): a pin on the `bknown` flag of an item the
  filter EXCLUDES (or of a coin with a class filter) is the order trap.
- **`mergable`'s `Role_if(PM_CLERIC)` guard is a NO-OP in the sighted
  branch** the port models: the Cleric test is one disjunct of C's
  `bknown != bknown && !Role_if(PM_CLERIC) && (Blind || Hallucination)`
  term, and the port skips the whole term when sighted.  A ledger row
  can name a role it will never need.
- **`Roles` is an index, not a constant**: the tests derive the ROLES
  index from the PM_* (`next(i for i, r in enumerate(ROLES) if r.mnum ==
  PM_CLERIC)`) -- `ROLES` has no `ROLE_CLERIC`; the port only names
  `ROLE_WIZARD` (12) and `RACE_HUMAN`.
- **`PM_CLERIC` / `PM_TOURIST` live in `core.role`**, not
  `core.monst_defs` (which carries the A_* / MZ_* / S_* defines): an
  import probe guessed `monst_defs` and failed at the test.
- **The x- quest proto rewrite lands in `_fixup_level_locations`** --
  AFTER the placement walk (C's own order), so it changes `tl.proto`
  only: the placement is role-independent, and registry lookups
  (`LEVELS["Wiz-strt"]`) start working.  A test that still looks up
  "x-strt" after `init_dungeons` is looking for a name that no longer
  exists.
- **`tut-1`'s role gates read `ROLES[hero_role].name.m`** ("Wizard" for
  the demo): the old `hero.name` stand-in ("Hero") matched neither
  Knight nor Monk, so the gates were table-dead until the table read
  landed.  The frame origin (+3,+3) puts the Knight engraving on
  (15,4) and the Monk armour on (22,17).
- **`get_cost`'s three price adjustments share one mult / div pair**
  (the un-ID'd x4/3, the visible-gear x4/3, the charisma ladder): the
  charisma dead zone 11..15 is what keeps the existing price pins
  unchanged (the hero's default `ucha` is 12); a ladder pin needs
  `you(hero).ucha` set per rung and C's round-half-up
  (`((base * mult * 10) // div + 5) // 10`).

**Wave 227 (the `mspeed` consumer + the `nomul` home) lessons**

- **C's `nomul(0)` has a GUARD: `if (gm.multi < nval) return;`
  (hack.c 4163-4164).**  For `nval == 0` that is `gm.multi < 0` -- a
  SLEEPING hero is not woken.  Wave 222's `_nomul_zero` docstring
  claimed the guard "never fires for nomul(0)" and two of its pins
  asserted the opposite of C; the port's three `gm.multi < 0`
  stand-ins are asleep / fainted / paralysed (the step's `was_asleep`
  trio), so the guard is modelled there and the pins were re-grounded.
  The sleep-breath pin (test_breathe) was the tripwire that caught it.
- **`u.usleep` is NOT the sleep duration** (`fall_asleep` sets it to
  `svm.moves`, timeout.c 972; `unconscious()` reads it beside
  `gm.multi < 0`).  The port fuses both into `Monster.sleeping`, so
  `nomul`'s `u.usleep = 0` is a no-op for an awake hero -- a
  documented divergence, not a ledger row.
- **A `match` on module-level int constants is a CAPTURE PATTERN**
  (`case ZT_FIRE:` binds the name).  The mcastu switches match on the
  enum members (`case MCastSpell.DEATH_TOUCH:` / `case DmgType.FIRE:`)
  -- dotted value patterns.  The ZT_* #defines stay an if/elif ladder
  for that reason.
- **A monster fixture's `name` is PascalCase and hides a missing
  `Monnam` article.**  The conftest `make_monster(kind=...)` capitalises
  the name, so a substring pin ("moving faster") passed while the text
  read "goblin is suddenly moving faster" (C: "The goblin is ...").
  Set `mon.name = "goblin"` and assert the whole sentence.
- **A ledger row's C SPAN can be wrong even when its prose is right**:
  mthrowu's `gm.multi` nomul(0) was cited as 642-643 (that is
  `gm.mesg_given = 0`); the call is 688-689.  ball's refusal row said
  784-785 (the is_pool test) for the 779 nomul.  Re-read the span
  before closing a row.
- **`movement-multipliers` is really TWO things**: the `nomul(0)`
  cancel (no `gm.multi` state needed -- wake + occupation stop) and
  the NEGATIVE multiplier (`nomul(-2)` / `nomul(-dmg)`).  Only the
  latter needs the counter; the token now keeps exactly one row
  (hack.c 2984-2987).
- **`mcalcmove`'s mspeed arm lands BEFORE the `m_moving` rounding**
  (mon.c 1138-1146 then 1155-1166): a hasted goblin's 8 becomes 0 or
  12, never 8.  A pin on the raw arm passes `m_moving=False` (draw-free).
