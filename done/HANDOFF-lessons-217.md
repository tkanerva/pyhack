# HANDOFF lessons -- Wave 217 (the getpos pre-ask wiring)

Archived from HANDOFF.md §4 at Wave 219's compaction.  The wave is
DONE; read CHANGES.md Wave 217 for the per-wave detail.


**Wave 217 (the getpos pre-ask wiring) lessons**

- **C's `seffect_fire` IGNORES getpos's return value** (read.c 1901 is
  `(void) getpos(&cc, TRUE, ...)`): ESC leaves cc at the (-10,-10)
  marker, `can_center_cloud` refuses it, and the blast is centred on
  the hero's own square.  The stinking cloud is the scroll that checks
  `< 0` ("Never mind." + no cloud, 3092-3094).  The two scrolls differ
  on ESC -- do not give them one shared abort rule.
- **C's `mention_stinking` is `already_known`**: a KNOWN stinking-cloud
  scroll asks "the stinking cloud?" (the disclosure line just told the
  reader), an unknown one "the cloud?" -- the port's
  `type_name_known(world, scroll.otyp)`.
- **The 15-square cloud growth reaches ~3 squares from the centre**:
  the (9,4) centre enveloped the hero at (6,4) (the ZeroRng disruption
  skips only each square's 4th direction).  A "centre away from the
  hero" pin needs ~4 squares of distance (the (2,4) centre).
- **`uhurt` is a blast-coverage gate**: moving the centre off the hero
  must gate `_hero_fire_intents` too, not only the "tower of flame"
  line -- `_blast_covers(world, centre, pos)` is that test (inside the
  3x3, in bounds, not a stone wall: C's EXPL_SKIP).
- **The `getpos` ledger token had SIX rows in four places** -- the fire
  pair was a docstring row PLUS a ledger-list duplicate (delete both);
  `test_the_ledger_size_is_pinned` counts occurrences.  The last row
  (level_tele's text prompt) was re-tokenised `getlin`, `getpos` went
  to LANDED_SYSTEMS and out of KNOWN_NEED_TOKENS in the same commit.
- **The pre-ask shape**: the PURE helpers `scroll_coord_prompt` /
  `scrolltele_prompt` name the line (both front-ends ask it); the
  answer is a `GetposResult` riding `ReadCommand.coord` -> `step()` ->
  `read_scroll(..., coord)` -> the effect.  The console pre-asks in
  `read_command` after `_ask` (the `#loot` / ApplyCommand precedent);
  the web port in `Game.open_read_coord` + a `question.want ==
  prompts.COORD` arm that must sit BEFORE `reply`'s `outcome.command
  is None` early return (a coord Reply carries neither question nor
  command).
- **`scrolltele` re-checks the gate** (`scrolltele_prompt(world,
  scroll) is not None`): a stunned hero's coord is ignored and the
  random teleport runs -- pinned.
- **Tooling: `mypy_check__run_pytest(last_failed=True)` is rejected**
  (`unrecognized arguments: --last-failed` -- no cacheprovider); call
  it without `last_failed`.
- **Tooling: `rust__read_source_lines` served a STALE copy of
  `tests/test_teleport_hero.py`** (per-test docstrings the real file
  does not have -- a ~25-line offset, so a `marker` copied from it
  fails `t.count(old) == 1`).  Take exact source text from the Monty
  sandbox `read_text` before editing; the sandbox and pytest agree.
