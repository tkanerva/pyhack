# Session log: `tests/test_pickup.py` (verified)

Verified against `src/pickup.c` (`pickup` 672-910, `pickup_object`
1806-1892, `pick_obj` 1900-1946, `pickup_prinv` 1951-1976,
`lift_object` 1708-1805, `carry_count` 1573-1705), `src/hack.c`
(`pickup_checks` 3787-3872, `dopickup` 3874-3892), `src/invent.c`
(`prinv` 2915-2931, `xprname` 2935-2995, `assigninvlet` 693-732,
`merged` 812-948, `addinv_core0` 1055-1148), `src/mkobj.c`
(`place_object` 2320-2365), `src/pline.c` (`There` 424-433),
`src/u_init.c` 1375, `include/rm.h` 500 (`OBJ_AT`),
`include/objects.h` 78-103 (slot 0 + the GENERIC dummies) and 199-202
(the dagger row).

## Verdict

All five tests' *state* claims hold against C.  No behavioural
assertion had to be changed.  One docstring was **factually wrong** and
is fixed (the merge test claimed C's pickup line names the object that
was lying on the floor); everything else was documentation and one
added C rule (the merged stack's weight).

## The tests

1. `test_pickup_takes_topmost_item` -- correct.  `place_object` pushes a
   non-boulder onto the head of `svl.level.objects[x][y]`
   (mkobj.c 2360-2364) and `pickup()` walks the chain from that head
   (pickup.c 742-747), so the *most recently placed* object is the
   "topmost" one.  Docstring now also records the boulder exception
   (a non-boulder lands *under* a run of boulders, 2351-2359).
2. `test_pickup_empty_tile` -- the rule (the plain-floor arm of
   `pickup_checks`' decor chain, hack.c 3844-3846) is right.  C's text
   there is `There("is nothing here to pick up.")`; the port's
   "You see nothing here to pick up." is its own rendering (see
   "Decisions" below).  Docstring now lists the other arms of the chain
   (throne / sink / grave / fountain / open door / altar / stairs), so
   the all-ROOM map is motivated.
3. `test_pickup_ignores_items_on_other_tiles` -- correct; `OBJ_AT` and
   the chain are per square (rm.h 500).
4. `test_pickup_merges_a_duplicate_into_the_pack` -- **fixed**.  The
   old docstring said the line "still names the object that was lying
   there (C: the picked object, before it merges)".  False:
   `pickup_object` does `obj = pick_obj(obj)` and `pick_obj` returns
   `addinv(otmp)` (pickup.c 1883, 1940), so `pickup_prinv(obj, count,
   "lifting")` prints the object *where it ended up* -- the carried
   stack -- and `prinv`/`xprname` add " (N in total)." when the count
   lifted is smaller than the stack it merged into
   (invent.c 2918-2927).  The assertions were right: `merged(&otmp,
   &obj)` sums the newcomer into the *inventory* stack and
   `obfree()`s the newcomer (1101-1114, 836, 944), `assigninvlet` is
   skipped on the merge path (so letter and `gl.lastinvnr` stay put,
   731), and the survivor is re-weighed (842 -- new assertion
   `first.owt == weight(w, first) == 20`).
5. `test_pickup_through_step` -- correct.  `dopickup` ->
   `pickup_checks` -> `pickup(-count)`; a pickup that tried to take
   something is `ECMD_TIME`.  The empty pack gets letter 'a':
   `assigninvlet` starts at `gl.lastinvnr + 1` with `gl.lastinvnr == 51`
   (u_init.c 1375), wraps past `invlet_basic` (52) to -1 and then to 0
   (invent.c 721-731) -- the same slot the port reaches from
   `World.lastinvnr = -1`.

## Decisions

* **The port's pickup lines are port renderings, not C text.**  C never
  prints "You pick up the X.": `pickup_object` ends in
  `pickup_prinv` -> `prinv` -> `xprname`, i.e. the inventory form
  `"a - a dagger"` (+ " (N in total)."), and the empty-floor line is
  `There("is nothing here to pick up.")`.  The same two renderings are
  pinned by `test_step.py` (`test_step_pickup_command`) and
  `test_shop.py` (line 942), so changing them here alone would make the
  three suites disagree; the module docstring now states C's real text
  and says the assertions pin the port's rendering.  A later
  "verify round" can decide globally whether the port should switch to
  C's wording.
* **The module's C provenance was wrong.**  `core.pickup` was described
  as "the pickobj subset"; C's function is `pick_obj` (pickup.c 1901),
  and it is only the tail of the path (extract + bill + `addinv`).
  What the port actually reimplements is the *selection* + transfer:
  `pickup()`'s chain head + `pickup_object()`'s happy path.  The
  docstring now lists the C functions by span and names what the subset
  leaves out (menus / count prefix / `lift_object` encumbrance / pool,
  lava, swallow and `can_reach_floor` gates / corpse and artifact arms
  / `observe_object` / shop billing).

## Reusable facts (also in KEY_DISCOVERIES.md)

* Floor-pile order is "newest on top": `place_object` inserts at the
  head, except that a non-boulder is threaded *after* the last
  consecutive boulder so the map can draw the boulder.
* `pick_obj` is where the shop billing lives (1905-1938): `robshop =
  !u.uswallow && otmp != uball && costly_spot(ox, oy)`, then
  `addtobill(otmp, TRUE, FALSE, FALSE)` **before** `addinv` (so the
  merge can see `unpaid`) and `remote_burglary` **after**.  A port with
  an unwired `_shop_billing` diverges here: the hook belongs inside the
  pickup, not next to it.
* `pickup_object` calls `observe_object(obj)` whenever `!Blind`
  (1821-1822), i.e. picking an object up reveals it (`dknown`).
* The encumbrance refusals are in `carry_count` (1573-1705) /
  `lift_object` (1708-1805): "You can only lift one of the ...",
  "There are several objects here." is `pickup()` 822, and a partial
  lift explains C's " (N in total)." suffix.
* `pickup()` returns `n_tried > 0` (909), so "tried and failed" still
  costs a turn, while a `pickup_checks` refusal (`0`) does not.
* Nothing on this path draws a random number for an ordinary object in
  an ordinary square -- the empty `SeqRng()` in these tests is a real
  assertion, not a formality.
* A `mrg` bit of 0 (`BITS(nmkn, mrg, ...)`, objects.h 42-43) is what
  makes slot 0 (`STRANGE_OBJECT`) and the 17 `GENERIC` dummies
  unstackable; the dagger row is `mrg` 1 and weighs 10 units.
