# Session log: `tests/test_shop.py` (verified, whole file)

Ground truth read: `src/shknam.c` 21-30 (the name-prefix codes), 209-354
(`shtypes[]` + the sentinel row), 377-439 (`veggy_item`, `shkveg`),
453-483 (`mkshobj_at`, the mimic gate), 485-554 (`nameshk`), 581-624
(`good_shopdoor`), 627-692 (`shkinit`), 694-714
(`stock_room_goodpos`), 717-801 (`stock_room`), 835-905
(`get_shop_item`, `Shknam`, `shkname`, `shkname_is_pname`);
`src/mkroom.c` 94-216 (`mkshop`), 219-241 (`pick_room`), 1059-1106
(`invalid_shop_shape`); `src/mklev.c` 1599-1660 (`topologize`),
1347-1378 (the `do_mkroom(SHOPBASE)` roll); `src/detect.c` 1588-1604
(`cvt_sdoor_to_door`); `src/shk.c` 399-434 (`setpaid`), 495-507
(`addupbill`), 567-576 (`inside_shop`), 579-625 (`u_left_shop`),
686-719 (`rob_shop`), 722-747 (`deserted_shop`), 749-860
(`u_entered_shop`), 1038-1048 (`inhishop`), 1309-1326 (`pay`), 1356-1390
(`pacify_shk`, `rile_shk`), 1393-1405 (`rouse_shk`), 1407-1449
(`make_happy_shk`), 1461-1476 (`hot_pursuit`), 1758-2051 (`dopay`),
2066-2189 (`pay_billed_items`), 2241-2324 (`dopayobj`), 2506-2592
(`paybill`), 2598-2701 (`inherits`), 2885-3010 (`oid_price_adjustment`,
`get_cost`), 3329-3385 (`add_one_tobill`), 3472-3509 (`billable`),
3511-3621 (`addtobill`), 3258-3278 (`alter_cost`), 3775-3894
(`stolen_value`), 3990-4018 (`sellobj`'s `no_charge`), 4340-4380
(`getprice`), 4901-5015 (`shk_move`), 5542-5623 (`shk_chat`), 5766-5808
(`costly_gold`), 5811-5843 (`block_door`); `src/sounds.c` 1250-1410
(`dotalk`/`dochat`), 678-743 (`domonnoise`'s `MS_SELL` arm);
`src/pickup.c` 1911-1946 (`pick_obj`'s billing hook);
`src/read.c` 1233-1291 (`seffect_enchant_armor`'s two `alter_cost`
calls); `src/makemon.c` 702-720 (the shopkeeper `m_initinv` kit);
`include/mkroom.h` 27-41 (`struct shclass`, `iprobs[9]`), 51-81 (the
room-type enum, `UNIQUESHOP`, `ANY_SHOP`, `FILL_*`), `include/rm.h`
233-300 (the `D_*` bits and `WM_MASK`), `include/mextra.h` 114
(`BILLSZ 200`), `include/defsym.h` 466-484 (`MAXOCLASSES` 18),
`include/objects.h` 1098, 1145-1177 (royal jelly is VEGGY; potion
costs).

It is the largest suite in the repo (1960 lines); every test was read and
checked against the C above.  **No assertion was found to be C-false**
apart from the two items in "Real bugs" below; the rest of the session was
docstring work (the file had several wrong C citations and one phantom
rule).

## Real bugs found in the file (both fixed)

1. **`test_paybill_takes_everything_when_in_the_shop` pinned a rule C
   does not have.**  `inherits()`'s all-possessions arm is
   `eshkp->robbed -= umoney; if (robbed < 0) robbed = 0;` (shk.c
   2664-2674) followed by `setpaid()` (2696) -- so a hero who was not
   already a robber ends at `robbed == 0` no matter how big the bill is.
   The old assertion `eshk.robbed == max(0, debt - 200)` was *trivially*
   true (the bill was a 20-gp potion of healing, so both sides were 0)
   while the comment claimed "the gold covered part of the debt".  Now
   `assert eshk.robbed == 0` with the clamp spelled out.
2. **`test_the_name_follows_the_seed` had the seed's signs backwards.**
   C is `name_wanted += ledger_no + (nseed % 13) - (nseed % 5)`
   (shknam.c 505-507); the docstring said
   `m_id + ledger_no - (nseed % 13) + (nseed % 5)`.

Also fixed a "vacuous helper": `_find_armor_cost(any_base)` took a `cost`
argument it never used (the ARMOR branch of `getprice` only adds
`10 * spe`, so any armor row will do).  Renamed to `_find_armor_otyp()`
with the argument gone, so nobody reads it as a filter.

## Wrong C claims corrected in docstrings

* `test_pickup_in_shop_bills_the_item` said "No extra message -- C's
  pickup line is the only one".  C's `pick_obj` calls
  `addtobill(otmp, TRUE, FALSE, FALSE)` (pickup.c 1935) with `silent`
  FALSE, so the keeper quotes: `"For you, <honorific>; only N gold
  pieces for this <item>."` (shk.c 3587-3607).  The port's
  `You pick up the X.` + silence is a port-wide rendering pinned in three
  suites -- documented, not changed.
* `test_mkshop_rolls_the_type_from_the_table` mentioned an "overshoot
  [that] lands on the general store"; the eleven probs sum to exactly
  100, so there is no overshoot.  The whole eleven-band ladder is now
  spelled out.
* `test_mkshop_refuses_a_room_the_stairs_are_in` said pick_room has
  "rn2(3)"; precisely, upstairs always disqualifies and downstairs only
  on `has_dnstairs(sroom) && rn2(3)`, and only in the `!strict` callers
  (mkroom.c 232-236).
* `test_every_free_square_gets_an_object_but_the_door_row` claimed "the
  shopkeeper's own square is stocked too".  It never is:
  `stock_room_goodpos` rejects the whole row (or column) on the door's
  wall side (shknam.c 702-706), and `good_shopdoor` always puts the
  keeper one square in from the door -- i.e. inside that rejected band.
  That is where `STOCKED == 60` (70 - the 10-square top row) comes from.
* `test_stolen_value_is_the_bill_total` described C's `stolen_value` as a
  per-item sum "collapsed to the 4b model".  C's function *prices one
  object* (bill line, else `get_pricing_units * get_cost`, plus contents
  and contained gold), adds it to `robbed` (or `debit` when `peaceful`)
  and calls `hot_pursuit()`.  The port's `stolen_value(w, keeper)` is its
  own helper = `addupbill() + debit`; documented as such.
* `test_do_pay_clears_the_bill_and_moves_the_gold` and
  `test_pay_debt_establishes_credit_on_a_clean_account` both pin
  "buying establishes credit".  C never does that: `pay()` runs
  `check_credit()` and **spends** credit (shk.c 1309-1318), `setpaid()`
  zeroes `credit`/`debit`/`loan` (429-432), and a partial debit payment
  is refused outright (1986-1990).  Both docstrings now say the
  assertions are pyhack's account model.
* `test_do_pay_compensates_a_robbery_and_calmes_the_keeper`: C's "you
  compensate" arm needs an **empty** bill (`!billct && !debit`,
  1915/1921-1936), its text carries no amount, and `pay()` already does
  `robbed -= tmp` (1320-1325), so C settles bill + robbery over two `p`
  commands while the port does it in one.
* `test_talk_answers_from_the_keeper_of_the_shop` cited `dotal` (a
  non-existent function) and ignored dochat's higher-priority
  `shop_object()` -> `price_quote()` arm (sounds.c 1282-1292) and the
  fact that C needs a direction/adjacent keeper.  Corrected to
  `dotalk`/`dochat`/`MS_SELL` -> `shk_chat`, with the port's whole-shop
  search named as a simplification.
* `test_talk_with_no_keeper_says_no_one`, `test_a_surcharge_keeper_greets
  _unwelcoming` and `test_an_angry_keeper_greets_with_dare_return` now
  quote C's own lines next to the port's rendering (C's voiced surcharge
  line is "Back again, <plname>?  I've got my <eye> on you."; the
  "seems unwelcoming" text is its Deaf/mute variant; the dare-return line
  is "So, %s, you dare return to %s %s?!").
* `test_coin_is_never_billed`: the COIN skip is only half the story --
  the coin arm calls `costly_gold()`, which spends credit and books the
  rest as `debit + loan` (shk.c 5766-5808), i.e. gold taken from a shop
  is a DEBT, not a freebie.
* `test_entering_the_shop_marks_carried_gear_no_charge`: the entry-time
  `no_charge` mark on the pack has no C counterpart (C sets `no_charge`
  in `sellobj` when an item is *dropped*, 4001-4018).  Labelled a port
  model.

## New C facts pinned while checking (reusable)

* **`get_cost`'s un-ID'd surcharge is a one-in-four lottery in C**:
  `oid_price_adjustment(obj, obj->o_id) > 0` is literally
  `(oid % 4) == 0` (shk.c 2885-2895, 2963-2967).  The port's
  `get_cost(w, obj, shkp)` takes no object id and marks up every unknown
  object; the test now says so instead of implying C always charges 4/3.
  The arithmetic that *is* C's: `tmp = getprice(); if (!tmp) tmp = 5;
  tmp *= 4; divisor = 3; tmp = ((tmp*10)/divisor + 5)/10;` and
  `tmp <= 0 -> 1` (2910-2999).  Charisma never bites for the test hero
  (`ucha` 12, C's CHA ladder touches only <=10, 16-17, 18, >18).
* **`spec`/`spe` naming**: `getprice`'s ARMOR/WEAPON arm is `spe > 0 ->
  +10*spe`; the TOOL arm halves only `Is_candle()` rows with
  `age < 20 * oc_cost`; POT_WATER is free only when neither blessed nor
  cursed; FOOD is `* u.uhs` when `u.uhs >= HUNGRY && !shk_buying` and is
  set to 0 by `oeaten` *after* that.
* **`shkinit`'s kit**: `mkmonmoney(shk, 1000 + 30*rnd(100))`, then
  `TOUCHSTONE` unconditionally for `shkrings`, then `SCR_CHARGING` for
  `shktools || shkwands || (shkrings && rn2(2)) || (shkgeneral &&
  rn2(5))`, then `nameshk()` (shknam.c 682-689).  `makemon`'s
  `PM_SHOPKEEPER` arm additionally gives an unconditional `SKELETON_KEY`
  plus the `rn2(4)` wand/potion ladder (makemon.c 702-720).
* **`nameshk`**: `name_wanted = m_id + ledger_no + (nseed%13) -
  (nseed%5)`, `female = name_wanted & 1`, then `% names_avail`; only a
  name COLLISION (or `shktools`) leaves the type's list.  A prefix
  `_`/`-` forces female, `|`/`+` forces male, `=` leaves the gender
  alone (533-536).  `Shknam()` = `shkname()` capitalised, **no
  honorific**; the honorific lives at the call sites (`end.c` 267-272,
  `append_honorific`).
* **`stock_room`'s door repair order** is NODOOR -> ISOPEN, then
  SDOOR -> DOOR (which strips `WM_MASK` 0x07 and ORs `D_CLOSED` back
  in), then `& D_TRAPPED -> D_LOCKED`; the "Closed for inventory"
  engraving then goes to the square one step OUTSIDE the shop (`m--`
  / `m++` on the x side first, then `n--` / `n++` on the y side),
  coercing a non-ROOM/non-CORR square to ROOM or CORR.
* **`u_entered_shop` order**: reset-if-new-customer (`visitct = 0`,
  `following = 0`, `customer = plname`, `pacify_shk(TRUE)`) -> the
  `muteshk || following` early return -> invisibility -> ANGRY /
  surcharge / robbed / welcome.  The welcome is the only branch that
  does `visitct++`, which is why a robbed re-entry leaves `visitct` at
  0.
* **`u_left_shop`'s two-step**: the "Please pay before leaving." /
  "Don't you leave without paying!" warning fires on the BOUNDARY
  square and returns; `rob_shop()` (credit first, then `robbed +=
  total`, `setpaid`, `hot_pursuit`) only runs on the next move.  The
  port fires both in one move because its door square is already
  outside; the test pins the warning-first ORDER, which is C's order.
* **`rob_shop`'s credit half** prints "Your credit of N gold pieces is
  used to cover your shopping bill." and returns FALSE (no robbery, no
  `robbed`); `setpaid` clears `credit`.
* **`shk_chat` is a strict ladder** and the two purse arms are strict:
  `< 50` = "business is bad", `> 4000` = "business is good", so 50 and
  4000 both fall through to the shoplifters line.
* **`block_door` needs six things at once** (shop room, DOOR tile,
  `*u.ushops` == that room, keeper `inhishop()` at home next to that
  exact door, not helpless, `debit || billct || robbed`).

## Left as-is on purpose (port models / port-wide renderings)

* "You pick up the X." for C's `prinv` ("a - an apple" + " (N in
  total)."), and the silent billing.
* "You don't owe any gold here." / "You are not in a shop." /
  "No one around to talk to." / "You don't have enough gold to pay." for
  C's "You do not owe %s anything.", "There appears to be no shopkeeper
  here to receive your payment.", the `yn_function` prompt and "don't
  have enough gold to buy the item on your bill."
* The entry-time `no_charge` marking of the pack and the
  payment-creates-credit account model (both docstring'd above).
* The `_FixedRng`/`STOCKED = 60` scaffolding is unchanged and still
  correct.

## Next

`HANDOFF.md` section 5 now points at `test_spells.py` (the next file
alphabetically after `test_shop.py`).
