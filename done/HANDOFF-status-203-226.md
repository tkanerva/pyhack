# HANDOFF status blocks archived at Wave 228

The §2 completed-wave status paragraphs for Waves 203-226, kept verbatim.
Their CHANGES.md entries are the authoritative per-wave record.

**Wave 226 (the minvis rows Wave 221 unblocked -- the `invisibility`
sweep) is DONE -- its CHANGES.md entry stands** (Ledger 1797 -> 1793
rows, the `invisibility` token keeps its 8; suite 4722 green; its
`des` / `shk` / `mhitm` / `worn` arms are live).

**Wave 225 (the Wave-220 review fidelity fix -- `mcastu.nasty`'s
`msummon(NULL)` + the `trylimit` off-by-one): LANDED AND VERIFIED.**
`nasty`'s hell arm calls `msummon(world, None, rng)` -- C wizard.c 609
is ALWAYS a NULL summoner (`msummon((struct monst *) 0)`), and the
caster's id had been passed instead (no ordinary AT_MAGC caster's
ladder matches: the 1-in-10 Gehennom arm did nothing).
`_caster_pick(world, difcap, s_cls, rng)` is C's `trylimit = 10 + 1;
do { if (!--trylimit) goto nextj; ... }` do-while as a 10-iteration
loop (the port's countdown spent 11 picks per j); it returns None for
C's `goto nextj`.  `pick_nasty`'s juvenile test is the
`endswith((" hatchling", " pup", " cub"))` ladder, the two `.mondata`
imports are merged, and `MAXNASTIES` / `has_aggravatables` /
`aggravate` / `rndcurse` are in `__all__`.  Ledger unchanged: **1797
rows / 427 tokens**.  Suite **4717 passed, 64 skipped** (2 new pins +
4 re-grounded in `tests/test_mcastu.py`); mypy / flake8 / black clean;
four mutation checks all caught.

**Wave 224 (the disintegration halves) is DONE -- its CHANGES.md entry
stands (Ledger 1799 -> 1797 rows, 426 -> 427 tokens, the NEW token
`kill-bookkeeping`; suite 4715 green).**

**Wave 223 (the item-destruction wave -- `core/destroy.py`) is DONE
-- its CHANGES.md entry stands (Ledger 1806 -> 1799 rows, 426 tokens;
suite 4707 green).**  What stays `item-destruction`: throw.py 275
(`container_impact_dmg`, its own wave) and scrolls.py's explode.c
590-683 hero arm (option-system token).

**Wave 222 (the deferred mcastu tails: `nomul(0)`,
`mon_spell_hits_spot`, `flashburn`) and Wave 221 (the `minvis` /
`mspeed` state: `_mcast_disappear` / HASTE_SELF / `_mcast_paralyze`)
are DONE -- their CHANGES.md entries stand; the standing ledger
facts are in the table below (`flashburn` retired to LANDED_SYSTEMS).**

**Waves 218-220 (the deferred mcastu arms: `mcast_insects`, `aggravate` + `rndcurse`, `mcast_summon_mons` + `nasty()` / `pick_nasty()`) are archived to `done/HANDOFF-status-218-220.md`; their CHANGES.md entries stand.**

**Wave 217 (the getpos pre-ask wiring) and Wave 216 (the getpos prompt
loop) are in CHANGES.md -- VERIFIED; their closed ledger rows stand
(`getpos` retired to LANDED_SYSTEMS, `getlin` the new token).**

**Waves 213-215 are archived to `done/HANDOFF-status-213-215.md`**;
their CHANGES.md entries stand.

**Wave 212 (the reachable ride + the tele_restrict gates) is in
CHANGES.md (Wave 212) -- VERIFIED by the Wave-215 whole-suite run; its
4 closed ledger rows stand.**

**Wave 211 (the coordinate prompt: `core/getpos.py`, the getpos.c
data model + pure half) is in CHANGES.md (Wave 211) -- its suite run
passed (4538 green); Waves 216-217 closed the rest of the `getpos`
token (the prompt loop, then the six caller rows).**

**Wave 210 (the status line -- `core/botl.py`) is in CHANGES.md
(Wave 210); group 3 is COMPLETE (Wave 210).**

**Waves 208-209 (the role system, the starting kit) are archived to
`done/HANDOFF-status-208-209.md`; their CHANGES.md entries stand.**

**(Waves 204-208 -- the hero teleport, the attribute system, the
exercise call sites, the role system -- are archived to
`done/HANDOFF-status-204-208.md`; their CHANGES.md entries stand.)**

**Wave 203 (the ball & chain -- `core/ball.py`) LANDED** (its status block archived to `done/HANDOFF-status-198-199.md`; the CHANGES.md entry and the §5 follow-ups stand).

**(Waves 198-199 -- `core/mcastu.py` and `core/were.py` -- are archived to
`done/HANDOFF-status-198-199.md`; their CHANGES.md entries stand.)**

**Waves 149-198 (PLAN-SPLEV phases 1-9 + the Quest's 65 programs and
their audits + the per-dungeon fillers + Vlad's Tower + the wizard
tower + the invocation level's vibrating square (195) +
`fixup_special`'s identity chain (196) + the medusa leaderboard
statues (197) + the monster spellcasting port (198)):** see
CHANGES.md's per-wave entries; the level-program templates they left
are in §3's file list.
