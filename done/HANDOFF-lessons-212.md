# HANDOFF lessons -- Wave 212 (the reachable ride + the tele_restrict gates)

**Wave 212 (the reachable ride + the tele_restrict gates) lessons**

- **`mypy_check__run_pytest` can be DOWN for a whole session**: every
  call answered `Error: interrupted: "XPC connection error: Connection
  invalid" ... container system start` (an Apple-container problem, not
  the repo's).  The other tools (mypy, flake8, black, the Monty sandbox)
  worked.  What to do: keep working carefully, mypy + flake8 + black
  after every edit (they catch the name / signature / syntax classes),
  write the tests anyway, record the outage in §2 and §5, and HAVE THE
  NEXT SESSION RUN THE SUITE FIRST.
- **The ledger count can be re-derived without pytest**: read every
  `core/**/*.py` + `ui/**/*.py` + `main.py` with the Monty sandbox's
  `read_text`, apply `tools/list_skips.py`'s `MAYBE_RE` THEN its
  `MARKER_RE` (a `- SKIP:` bullet line is NOT a ledger row -- MAYBE_RE
  requires the line to START with `SKIP:`/`# SKIP:`), and count rows and
  tokens.  `list_files(dir)` is one level -> walk `core/levels` too.
  The pin to update is `tests/test_skip_markers.py`'s `assert
  len(skips) == N and len(tokens) == M` (and the `facts` string).
- **`ui/prompts.ask()` is the shared home for `#`-extended questions**:
  a new extended command (like `#ride`) goes in `prompts.ask` (returns
  the Question), `_direction_answer` (builds the Command), the console's
  `read_command` (`raw[:5] == "#name"` + `_ask`), `web/server.command_for_key`
  (returns None, with a comment) and `ui/web/game.js`'s `EXTCMD` array.
- **A steed hook in `newcham` is guarded by
  `you(world.hero).usteed == mon.id`** (`usteed` is an id, not a Monster)
  and sits AFTER the turn-into message (C prints 5481 then calls
  poly_steed at 5528) and BEFORE the `show_msg` short-circuit.
- **C's `tele_restrict` is a bool + a line**, so the port's gate is a
  `(restricted, events)` tuple: add its events, then skip the arm when
  restricted -- do not fold it into the `and` chain of the `if`
  (a short-circuit would drop the message).
