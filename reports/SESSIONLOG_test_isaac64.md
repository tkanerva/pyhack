# Session log: `tests/test_isaac64.py` (verified)

Verified against `src/isaac64.c` (`isaac64_init` 118-122, `isaac64_reseed`
124-159, `isaac64_mix` 103-115, `isaac64_update` 50-101, `lower_bits` 39-42,
`upper_bits` 45-48, `isaac64_next_uint64` 161-164, `isaac64_next_uint`
166-177) and `include/isaac64.h` (constants 7-9, `isaac64_ctx` 28-35,
doc comments 39-67).  `src/rnd.c` (`rn2_on_display_rng` 70-75, `RND` 60-63,
`init_isaac64` 43-58) for the downstream `rn2`/`rn2_on_display_rng` context.
This is a vendored-algorithm structural test, not a turn-engine test; all
assertions are code-against-C and were checked line by line.

Corrections made (docstrings only; no test bodies changed -- the
assertions were all correct):

* `test_same_seed_same_sequence`: added a docstring citing isaac64_init
  (zeroes a/b/c, clears r[], calls isaac64_reseed).
* `test_zero_seed_and_empty_seed_work`: docstring now cites isaac64_reseed
  leaving r[] all-zero (the 0x9E3779B97F4A7C13 constant is set *after* the
  r[] walk, so an empty seed is equivalent to an 8-byte zero seed).
* `test_first_block_consumed_in_reverse`: docstring now cites
  isaac64_update's `_ctx->n = ISAAC64_SZ` and next_uint64's `r[--n]`.
* `test_next_uint_range`: docstring now documents the `0 < _n < 2**64`
  contract (isaac64.h 71-72) and that n = 1<<63 is permitted.
* `test_next_uint_covers_all_small_values`: docstring now explains the
  rejection loop's exact trigger (`(d+n-1) & MASK < d` only for
  near-2**64 n), so small-n output is uniform.
* `test_next_uint_rejects_bad_n`: docstring cites the `n > 0` requirement
  from isaac64.h 71-73; the test pins n=0 raising ValueError.
* `test_seed_longer_than_max_is_truncated`: docstring now cites
  isaac64_reseed's `_nseed > ISAAC64_SEED_SZ_MAX -> truncate` (isaac64.c
  132).
* `test_odd_length_seed`: docstring corrected -- full 8-byte words are
  little-endian uint64_t XOR-ed into r[i] (seed[0]<<0 ... seed[7]<<56);
  a 3-byte seed has no full word and its tail is folded via
  ri = seed[0] | seed[1]<<8 | seed[2]<<16 (isaac64.c 139-144).
* `test_reseed_changes_the_sequence`: docstring cites reseed() being
  "uninitialized" on a fresh ctx vs mix-in-place on an existing one.
* `test_state_is_masked_to_64_bits`: docstring now correctly states the
  C code relies on uint64_t wraparound, not on MASK, and that the test
  asserts the port does the same.
* `test_different_seeds_diverge`, `test_same_seed_same_sequence` bodies
  unchanged.

Assertions left unchanged (all hold):
* 1000-draw determinism, 64-draw divergence, zero/empty seed equivalence,
  block-reverse structure (first = r[255], 256th = r[0], 257th is fresh),
  range of next_uint for n in (1, 2, 3, 7, 20, 100, 1<<20, 1<<63),
  coverage for n=3 and n=2, ValueError on n=0, truncation to SEED_SZ_MAX,
  odd-length tail, reseed on an existing ctx changes the sequence,
  64-bit masking of _m/_r and a/b/c.

A golden-sequence test could not be added because the tree publishes no
known-answer vectors; the docstring already notes this.
