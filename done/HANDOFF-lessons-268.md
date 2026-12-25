# Wave 268 lesson block (archived by Wave 270's compaction)

**Wave 268 (the first_weapon_hit family) lessons**

- **A C global read becomes a HitmonData VALUE** (the §5.12 rule):
  C's `hmd.dmg > 0 && u.uconduct.weaphit <= 1` gate reads the global
  `u.uconduct` at hmon_hitmon time; the port copies the counter into
  `HitmonData.weaphit` when the generator starts, so the gate reads a
  value.  The counter itself stays on `You.uconduct` (the writer is
  known_hitum, the reader the gate).
- **A new You field is a THREE-file tripwire**: `core/types.py` (the
  dataclass), `conftest.YOU_FIELDS` and
  `tests/test_monster_shape.py`'s frozen list -- the whole suite fails
  (the shape test) until all three agree.  The tokenizer scan also
  enforces that every `.FIELD` read goes through `you(...)` -- a test
  that writes `hero.uconduct` fails it (the Wave-121 lesson).
- **The conduct record rides `World.conduct_log`** (a plain
  `List[str]`), not a MessageEvent: C's livelog is a side log the
  player does NOT see in the message stream -- putting it in the
  event stream would double-print.  The all-state-in-the-World rule
  applies to the livelog file as much as to `u`.