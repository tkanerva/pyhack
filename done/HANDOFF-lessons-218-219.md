**Waves 218-219 (the first mcastu arms: mcast_insects, aggravate,
rndcurse) lessons**

- **`_highc` had the wrong mask**: C's `highc` masks `~040` -- OCTAL 40
  = 0x20.  The port used hex `0x40`, so 'a' -> ')' (not 'A') and
  `makeplural("He")` came out "4hey".  Fixed + pinned.  When a C mask
  is an octal literal, write `0x20` and say so in the comment.
- **black vs flake8 E203**: `run_black` re-spaces a complex slice
  (`a[spot - 3 : spot + 1]`) and flake8 then reports E203 (there is NO
  repo flake8 config ignoring it).  Fix: bind the bounds to simple
  names first (`end = start + len(lit)` then `a[start:end]`) -- black
  leaves a simple-name slice alone.  And `run_commit_python` refuses a
  file with ANY flake8 hit, so a pre-existing E203 in a file you touch
  has to be fixed in the same commit (two in hacklib_inflection.py
  were).
- **The masked gates of this wave (recorded, not failures)**: (a)
  mcast_insects' `msleeping = mpeaceful = mtame = 0` trio -- makemon's
  own `MM_ANGRY` already leaves the beast hostile, awake and untamed;
  (b) rndcurse's `otmp->cursed` skip -- the port's `curse()` is the
  flag flip only (C's guards the artifact "resists" line and its
  curse() side effects).
- **`_you_hear` (pline.c 436-452) is the first `You_hear` port**:
  `(Deaf && !Unaware)` is silent, Unaware is "You dream that you
  hear ...", else "You hear ...".  C's Underwater arm is a named skip.
  Use it for new "you hear" lines rather than a bare MessageEvent.
- **`Item.bknown` is a `bool`** (not the C 0/1 int): assigning `1` is
  a mypy error -- write `True` / `False`.
- **The port has no telepathy**: mcast_insects' `seecaster` is
  `canseemon() || the DETECT_MONSTERS prop`; C's `tp_sensemon()`
  disjunct is dropped (the detect.py / step.py reading) and named in
  the module docstring.
- **A "seen caster, unseen monsters" fixture**: `vision_recalc` +
  `m.viz_clear` all-True (the `_sight` helper) then clear ONE square
  (`w.vision.could_see[y][x] = 0`); `monster_census(world, True)` is
  `_canspotmon` = `can_see` of the monster's square, so the census
  then grows while `_canseemon(caster)` is False.
- **A new monster fixture whose `kind` is not in conftest's
  MONSTER_STATS needs explicit `hp / max_hp / ac`** (`make_monster`
  raises TypeError otherwise).
- **Retiring a token**: when the LAST row of a token closes, delete it
  from `KNOWN_NEED_TOKENS`, add a `LANDED_SYSTEMS` entry with a short
  rationale, and update the pin in `test_the_ledger_size_is_pinned`
  arithmetically (rows delta = closed - opened; tokens delta from the
  retirement) -- all in the same commit (Wave 219 retired `aggravate`).
- **`monster_census` / `has_aggravatables` conventions**: `stuck` is
  the port's `!mcanmove` stand-in (a `stuck` monster is what
  aggravate's `!rn2(5)` wake roll clears); `mstrategy` carries the
  real C `STRAT_*` bits (core.makemon).

