# HANDOFF status archive: Waves 268-273

Compacted out of HANDOFF.md §2 at Wave 274 (the file was over the
~800-line housekeeping guidance).  The per-wave detail lives in
CHANGES.md; this file carries the §2 status blocks as they stood.

## Wave 273 (the passive / passive_obj hero defences) LANDED

The §5 pick (a) item 3's family: C's `passive` (5864-6120, the largest
single function in uhitm.c) + `passive_obj` (6126-6195) and the hitum
call sites 787-789 + 808-811 -- `_passive_events` (an intents
producer; the damage rides typed DamageEvents, the Gulpmu precedent;
the petrification rides `do_stone_u`; the stun rides `apply_stun`).
The AD_FIRE/ACID/RUST/CORR object arms, the acid splash, the AD_STON
gate chain, the AD_MAGM missiles, the AD_ENCH gates, the live half
(rn2(3): the PLYS / COLD / FIRE / ELEC / STUN arms).  17 named-skip
rows replace the two big rows (the token set UNCHANGED -- the
`passive` token keeps its 8 kick.py rows, no retirement); ledger
**1653 -> 1668 rows / 414 tokens**.  10 new pins in
`tests/test_uhitm273_passive_pins.py`; FOUR mutations CAUGHT,
restore verified.  The draw-stream shift re-grounded 17 pre-existing
pins (the trailing rn2(3) passive gate).  Suite **5201 passed, 64
skipped**; mypy / flake8 / black clean.

## Wave 272 (the misc_obj per-object arms) -- DONE

Summarized in CHANGES.md.

## Waves 269-272 -- DONE

Summarized in CHANGES.md and `done/HANDOFF-lessons-270-271.md`.

## Wave 269 (the steed joust family) LANDED

`joust()`, the 1041-1047 gate, `_hmon_hitmon_jousting` and the
1825-1826 tail (CHANGES.md's Wave-269 entry carries the detail;
ledger 1654 -> 1656 before Wave 270's cleanup).

## Wave 268 (the first_weapon_hit family) LANDED

The never-hit-with-wielded-weapon conduct (`You.uconduct`, the C
1834-1844 gate, `World.conduct_log`; CHANGES.md carries the detail).

## Waves 251-267 -- DONE

Wave 265: the REVIEW fix wave (the swallow system's nine findings,
`tests/test_swallow265_pins.py`, REVIEW.md CLOSED); Wave 266: the
thrown-dagger pin; Wave 267: the hero-weapon stubs moved to
`core/mthrowu.py`.  Lesson blocks archived to
`done/HANDOFF-lessons-25*.md` / `done/HANDOFF-lessons-26*.md`.