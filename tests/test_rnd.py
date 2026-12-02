"""Tests for the NetHack RNG semantics (core.rnd).

Ground truth is `src/rnd.c`: `RND` (60-64), `rn2_on_display_rng` (69-73),
`rn2` (94-107), `rnl` (111-151), `rnd` (154-165),
`rnd_on_display_rng` (167-171), `d` (174-188), `rne` (191-210) and
`rnz` (213-229).

Two test styles, mirroring the repo's existing convention:
- Scripted: preset draw sequences exercise the *math* (rnl/rne/rnz/d)
  table-driven, independent of the underlying generator.
- Real Rng: structural properties (ranges, determinism, the
  randint/choice duck-type the older core relies on).

Three port conventions worth stating up front:
- C's `rnl(x)` reads the GLOBAL `Luck`; the port passes it in
  (`rnl(x, luck=...)`, the same duck test_detect.py and
  test_worldgen_generators.py use).  Same rule, different plumbing.
- C's bad arguments are `impossible()` plus a replacement return --
  `rn2(0)` -> 0 (97-101), `rnd(0)` -> 1 (157-161), `d(1, 0)` -> 1
  (179-183); that arm is compiled in because
  NH_DEVEL_STATUS != NH_STATUS_RELEASED.  The port raising ValueError
  instead is its own, stricter choice.
- C draws the main stream through `RND` (63) and the display stream
  through its own `rnglist[DISP]` context (18-29), so the two are
  independent *states*, not two views of one generator.
"""

from core.rnd import Rng


class Scripted:
    """Duck for Rng whose rn2/rne pop preset values (C-style table
    tests, no generator involved).

    A preset is C's *result* of the draw (it is returned verbatim, not
    `% x`), so a script that runs dry raises IndexError -- which is what
    pins "C draws exactly this many values".  A call that draws too FEW
    would silently leave presets behind, so every test below also
    checks that the script was consumed completely.
    """

    def __init__(self, *values):
        self.values = list(values)

    def rn2(self, x):
        return self.values.pop(0)

    def rne(self, x, ulevel=1):
        return self.values.pop(0)

    def rnz(self, x):
        # not used by these tests; rnz is tested through Rng below
        raise NotImplementedError


def _rnl(s, x, luck):
    """`Rng.rnl` through the script, pinning the number of draws.

    C draws once for the value (`i = RND(x)`, 142) and a second time for
    the gate (`rn2(37 + abs(adjustment))`, 143) -- and the gate exists
    only inside `if (adjustment && ...)`, so a zero adjustment costs one
    draw, not two.
    """
    out = Rng.rnl(s, x, luck=luck)
    assert s.values == [], f"{len(s.values)} preset(s) left un-drawn"
    return out


def test_rnl_no_luck_is_plain_rn2():
    # Luck 0 -> adjustment 0, so `if (adjustment && ...)` short circuits
    # and the gate roll never happens: exactly one draw, RND(10).
    assert _rnl(Scripted(5), 10, 0) == 5


def test_rnl_good_luck_shifts_down():
    # luck 6, x 10 (x <= 15 -> the divided arm): adjustment =
    # (abs(6) + 1) / 3 * sgn(6) = 2 * 1 = 2; draws 5 (RND(10)) then 1
    # (rn2(37 + 2 = 39), truthy) -> 5 - 2 = 3.
    assert _rnl(Scripted(5, 1), 10, 6) == 3


def test_rnl_bad_luck_shifts_up_and_clamps():
    # luck -6: adjustment = (6 + 1) / 3 * sgn(-6) = -2; draws 9 then 1
    # -> i -= adjustment -> 11 -> clamped to x - 1 = 9 (rnl 145-148).
    assert _rnl(Scripted(9, 1), 10, -6) == 9
    # the |Luck| <= 1 band scales to 0 ("-1,0,1 -> 0 (no adjustment)",
    # rnd.c 134), so there is no adjustment and no gate roll at all.
    assert _rnl(Scripted(4), 10, -1) == 4


def test_rnl_adjustment_gated_by_second_roll():
    # adjustment 2, but the gate `rn2(39)` comes up 0 (false): the shift
    # is skipped and the raw draw stands.  A 0 draw *is* the "no
    # adjustment" answer -- nothing rare about it.
    assert _rnl(Scripted(5, 0), 10, 6) == 5


def test_rnl_small_x_scales_luck_by_third():
    # x = 5 <= 15, luck 13 -> adjustment = (13 + 1) / 3 = 4; draws 0
    # then 1 -> 0 - 4 = -4 -> clamped to 0 (rnl 145-146).
    assert _rnl(Scripted(0, 1), 5, 13) == 0


def test_rnl_wide_range_uses_raw_luck():
    """`if (x <= 15)` is the scaling gate (rnd.c 123-140): above it the
    adjustment is `Luck` itself, never `Luck / 3`."""
    # boundary: x == 15 is still the divided arm -> adjustment 2, so a
    # draw of 5 becomes 3.
    assert _rnl(Scripted(5, 1), 15, 6) == 3
    # x == 16 is the raw arm -> adjustment 6, so the same draw of 5
    # becomes -1 and clamps to 0.
    assert _rnl(Scripted(5, 1), 16, 6) == 0
    # luck 20 raw: i = 10 - 20 = -10 -> clamp 0 (a port that divided
    # would answer 10 - 7 = 3).
    assert _rnl(Scripted(10, 1), 20, 20) == 0
    # luck -20 raw: i = 2 + 20 = 22 -> clamp to x - 1 = 19 (a port that
    # divided would answer 2 + 7 = 9).
    assert _rnl(Scripted(2, 1), 20, -20) == 19


def test_rne_counts_successive_rolls():
    # C: `utmp = (u.ulevel < 15) ? 5 : u.ulevel / 3` (rne 196) -> at
    # ulevel 30 utmp = 10; then `while (tmp < utmp && !rn2(x)) tmp++`
    # (198-199): two 0 draws climb tmp to 3, the 1 stops the loop.
    s = Scripted(0, 0, 1)
    assert Rng.rne(s, 100, ulevel=30) == 3
    assert s.values == []


def test_rne_capped_at_five_for_low_level():
    # ulevel 1 -> utmp = 5, so FOUR 0 draws reach the cap; the loop then
    # stops on `tmp < utmp` without a fifth roll.
    s = Scripted(0, 0, 0, 0)
    assert Rng.rne(s, 100, ulevel=1) == 5
    assert s.values == []


def test_rne_cap_lifts_at_ulevel_18():
    # The ternary's two arms meet at 15..17 (15/3 == 5), so 18 is the
    # first level whose cap exceeds the low-level 5: five 0 draws.
    s = Scripted(0, 0, 0, 0, 0)
    assert Rng.rne(s, 100, ulevel=18) == 6
    assert s.values == []


def test_rnz_arms_are_asymmetric():
    """C: `tmp = 1000L + rn2(1000); tmp *= rne(4); if (rn2(2)) x =
    x * tmp / 1000; else x = x * 1000 / tmp;` (rnz 219-227) -- the two
    arms are not mirror images, only tmp == 1000 makes x a fixed
    point."""
    # rn2(1000) = 0 -> tmp = 1000; rne = 1; rn2(2) = 1 -> the multiply
    # arm: 700 * 1000 / 1000 = 700 exactly, and the script is fully
    # consumed (draw order rn2(1000), rne(4), rn2(2)).
    s = Scripted(0, 1, 1)
    assert Rng.rnz(s, 700) == 700
    assert s.values == []
    # rn2(1000) = 999 -> tmp = 1999; rne 1; rn2(2) = 0 -> the divide
    # arm: 700000 // 1999 = 350 (350.17 floored).
    s = Scripted(999, 1, 0)
    assert Rng.rnz(s, 700) == 350
    assert s.values == []
    # the same tmp with rn2(2) truthy gives 700 * 1999 // 1000 = 1399,
    # not 700 or 350 -- that is the asymmetry.
    s = Scripted(999, 1, 1)
    assert Rng.rnz(s, 700) == 1399
    assert s.values == []


def test_real_rng_ranges_and_determinism():
    """The three documented contracts: `0 <= rn2(x) < x` (rnd.c 93),
    `1 <= rnd(x) <= x` (153) and `n <= d(n,x) <= n*x` (173)."""
    a, b = Rng(b"t1"), Rng(b"t1")
    draws_a = [a.rn2(20) for _ in range(500)]
    draws_b = [b.rn2(20) for _ in range(500)]
    assert draws_a == draws_b
    assert all(0 <= v < 20 for v in draws_a)

    assert all(1 <= a.rnd(6) <= 6 for _ in range(200))

    # d(n, x) sums n draws of RND(x) (+1 each) onto a base of n.
    for _ in range(200):
        v = a.d(3, 6)
        assert 3 <= v <= 18


def test_real_rng_rejects_bad_args():
    """C's devel arm replaces a bad argument instead of refusing it:
    rn2 97-101 returns 0, rnd 157-161 returns 1, d 179-183 returns 1,
    each after an impossible().  Raising ValueError is the port's
    choice.  `d(0, 0)` is legal in C -- the guard is
    `x == 0 && n != 0` -- and `n <= d(n, x)` then makes the answer 0
    with no draw at all."""
    rng = Rng(b"x")
    for fn in (lambda: rng.rn2(0), lambda: rng.rnd(0), lambda: rng.d(1, 0)):
        try:
            fn()
            assert False, "expected ValueError"
        except ValueError:
            pass
    # d(0, 0) and d(0, x) are both legal in the C code (0, no draw):
    assert rng.d(0, 0) == 0
    assert rng.d(0, 5) == 0


def test_real_rng_shuffle_and_choice():
    rng = Rng(b"shuffle")
    items = list(range(30))
    shuffled = items[:]
    rng.shuffle(shuffled)
    assert sorted(shuffled) == items
    assert shuffled != items  # overwhelmingly likely
    for v in (rng.choice(items), rng.choice([7, 8, 9])):
        assert v in items or v in (7, 8, 9)


def test_real_rng_randint_choice_ducktype():
    """The older demo core calls rng.randint(a, b) and rng.choice(seq);
    Rng must satisfy that contract."""
    rng = Rng(b"duck")
    for _ in range(200):
        assert 1 <= rng.randint(1, 20) <= 20
    vals = [rng.randint(3, 3) for _ in range(10)]
    assert all(v == 3 for v in vals)
    for _ in range(100):
        assert rng.choice(["a", "b"]) in ("a", "b")


def test_display_stream_is_separate_and_deterministic():
    """C keeps two isaac64 contexts, `rnglist[CORE]` and
    `rnglist[DISP]` (rnd.c 24-29), fed by two separate `set_random`
    calls (options.c 7182-7183): `rn2_on_display_rng` (69-73) never
    touches the state `RND` (63) draws from."""
    # both streams are deterministic under a fixed seed
    c, d = Rng(b"disp"), Rng(b"disp")
    assert [c.rn2(1000) for _ in range(50)] == [d.rn2(1000) for _ in range(50)]
    assert [c.rn2_display(1000) for _ in range(50)] == [
        d.rn2_display(1000) for _ in range(50)
    ]
    # drawing from the display stream must not advance the main stream
    a, b = Rng(b"disp"), Rng(b"disp")
    a.rn2_display(1000)
    assert a.rn2(1000) == b.rn2(1000)
    # the two streams must not be identical sequences.  C gets this from
    # two independent sys_random_seed() values; the port derives both
    # from the one seed, so its display state has to be derived
    # differently or it would be a copy of the main one.
    e = Rng(b"disp")
    main_seq = [e.rn2(1 << 62) for _ in range(16)]
    e2 = Rng(b"disp")
    disp_seq = [e2.rn2_display(1 << 62) for _ in range(16)]
    assert main_seq != disp_seq
