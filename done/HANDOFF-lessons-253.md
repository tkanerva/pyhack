# Wave 253 lesson block (archived by Wave 254)

The Wave 253 status block + lesson block, archived per the
current+previous-wave rule (read CHANGES.md for the per-wave detail).

**Wave 253 (the swallowed-hero interactions, part 3 + the steed
heads) lessons**

- **A head-gate pin whose two arms answer the SAME state on the same
  tile is MASKED** (twice this wave): `set_bc`'s swallowed arm and the
  sighted walk both read the hero's square when the pair sits ON it;
  `set_apparxy`'s grabber head and the displ-0 ladder arm both store
  the hero's square draw-free for a VISIBLE hero.  The fix is to make
  the mutant DIVERGE: move the pair off the hero's square (the two
  arms then read different tiles) and make the hero INVISIBLE (the
  mutant must draw -- an empty SeqRng raises).  A masked mutation is a
  pin gap: strengthen the pin, never record it.
- **A steed / swallowed pet that shares the hero's square has
  `udist == 0`**: C's dog_move steed head (1018-1023) forces
  `udist = 1` BEFORE the `not udist` swallowed-monster early return
  (1024-1027), so a MOUNTED steed never takes the swallowed head --
  the two heads are order-sensitive, not interchangeable.
- **The `engulfing_u` disjunct of C's 1860 confused arm SHORT-CIRCUITS
  the whole should_see / draw block** (no draw, no track rewrite) --
  the port's `_engulfing_u` is a third copy of the same two-field read
  (scrolls / mhitm twins); a fourth home is not needed.
- **The ledger recount recipe that WORKS in the sandbox**: a recursive
  `list_files` walk over `pyhack/core` + `pyhack/ui` (+ `pyhack/ui/web`)
  + `pyhack/main.py` with the strict MAYBE_RE / MARKER_RE -- 231
  files, no suspension-limit hit, and it matches the pin exactly
  (1708 / 415 this wave).  A NON-recursive walk misses `core/levels`
  (the Wave-231 lesson) -- always walk recursively.