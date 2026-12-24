# HANDOFF lessons -- Wave 251 (the swallowed-hero interactions)

Archived from HANDOFF.md §4 at Wave 252's compaction (the wave is DONE
and verified -- read CHANGES.md for the per-wave detail).

**Wave 251 (the swallowed-hero interactions) lessons**

- **The port's `monster_at` answers the HERO first on a shared square**
  (the standing lesson), but C's `m_at` on the shared hero / engulfer
  square answers the ENGLUFFER -- every swallowed-hero arm that reads
  `m_at(u.ux, u.uy)` (the earth scroll's bounce-head) must name the
  victim explicitly (the `victim` parameter of
  `drop_boulder_on_monster`).  A pin that drives the bounce-head
  through the plain `monster_at` path is MASKED (the first draft's
  ghost pin: the hero answered, `_engulfing_u(hero)` was False, and
  neither arm fired).
- **A swallowed hero's own square is the engulfer's square** -- the
  3x3 walk's `pos == mon.pos` skip means the engulfer is never hit by
  the walk; the bounce-head is what hits him.
- **The `you` import in `core/mondata.py` is FUNCTION-LOCAL** (the
  module keeps `core.types` out of its header -- the same shape as
  its `from .vision import m_can_see_u` lazy import).
- **The `_you_hear` helper lives in `core/mcastu.py`** (366-378); other
  modules import it lazily (`from .mcastu import _you_hear`) -- no
  cycle (mcastu imports mhitu / mondata / hack only).
- **The mattackm AT_ENGL `engulfing_u` arm is DRAW-FREE** (C 525-527:
  `strike = 0`, no `rnd(20 + i)`) -- the pin's empty-SeqRng tripwire
  is the whole gate; a neutered head exhausts the stream at slot 0.
- **A trapper-shaped engulfer pin beats a purple-worm one** for the
  mattackm walk: the trapper's row carries TWO AT_ENGL slots (the
  test_mhitm engulf shape), so both slots refuse draw-free and the
  empty-SeqRng tripwire covers the whole walk.

