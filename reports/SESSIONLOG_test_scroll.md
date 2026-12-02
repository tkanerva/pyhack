# Session log: `tests/test_scroll.py` (verified)

Ground truth read: `src/read.c` 315-325 (`read_ok`), 330-648
(`doread`), 1115-1291 (`seffect_enchant_armor`), 1489-1606
(`seffect_remove_curse`), 1627-1677 (`seffect_enchant_weapon`),
2005-2033 (`seffect_blank_paper`, `seffect_teleportation`), 2194-2292
(`seffects`), 2192-2193 (its header comment); `src/wield.c` 922-1053
(`chwepon`); `src/do_wear.c` 2628-2653 (`some_armor`);
`src/potion.c` 1460-1476 (`strange_feeling`); `src/mkobj.c` 1837-1869
(`uncurse`, `blessorcurse`); `src/do_name.c` 1478-1484 (`hcolor`);
`src/teleport.c` 545-547 (`teleds`' materialize line), 716-770
(`safe_teleds`), 848-915 (`scrolltele`); `include/objects.h` 1181-1266
(the 21 `SCROLL` rows + the 20 `XTRA_SCROLL_LABEL` rows + mail + blank
paper), 422-447 (`ARMOR`/`HELM` macro argument order, the elven leather
helm row), 574-579 (elven mithril-coat, chain mail), 633-635 (leather
cloak), 615-616 (elven cloak); `include/obj.h` 296-302
(`is_elven_armor`); `core/types.py` 124-153 (`ScrollType`).

## The two gates of `doread`, both now pinned

* `nodisappear = (otyp == SCR_FIRE || (otyp == SCR_REMOVE_CURSE &&
  scroll->cursed))` (618-619) chooses between **"You read the scroll."**
  and **"As you read the scroll, it disappears."** (626-627).  The line
  is printed BEFORE `seffects` runs, and the `useup` is in the CALLER
  (644-645) -- which is why "the scroll is consumed after the effect".
* `if (otyp != SCR_BLANK_PAPER) useup(scroll)` (644-645) plus the same
  test around the read line (613): blank paper is never consumed and
  never announces itself, so its only line is
  `seffect_blank_paper`'s "This scroll seems to be blank.".
* `seffects` returns `sobj ? 0 : 1`, i.e. "0 = the scroll is still
  there" -- an effect that consumed the scroll (via `strange_feeling` /
  `useup` / `useupall`) zeroes `*sobjp` and then doread skips the
  second useup.  Both `strange_feeling` arms (no weapon to enchant, no
  armor to enchant) are exactly that shape.

## Real bugs found in the file (all fixed)

1. **cursed enchant-weapon with nothing wielded said "twitch".**
   `chwepon`'s no-target arm is
   `(amount >= 0) ? "twitch" : "itch"` (wield.c 945-946) and
   `seffect_enchant_weapon` sets `s = scursed ? -1 : !uwep ? 1 : ...`
   (1668-1672), so a CURSED scroll gives **"Your hands itch."**.  The
   test asserted "Your hands twitch." and was renamed
   `test_enchant_weapon_no_weapon_cursed_itches`.
2. **the high-spe enchant-weapon presets evaporated the weapon.**
   `chwepon`'s soft limit is `(uwep->spe > 5 && amount >= 0) && rn2(3)`
   (1004-1015): a nonzero `rn2(3)` DESTROYS the +9 weapon.  The old list
   `SeqRng(1, 1, 1)` therefore hit the evaporate arm while its docstring
   claimed "no evaporate: rn2(3) == 0".  It is now `SeqRng(1, 0, 1)` =
   `rn2(9)=1 -> s=0`, `rn2(3)=0 -> survive`, `rn2(7)=1 -> no vibration`.
   (The docstring also had the vibration polarity backwards: the
   message fires on `!rn2(7)`, i.e. `rn2(7) == 0`.)
3. **`some_armor`'s helm takeover is 1-in-4, not 3-in-4.**
   `otmp = uarmh; if (otmp && (!otmph || !rn2(4))) otmph = otmp;`
   (do_wear.c 2640-2642) -- `!rn2(4)` is `rn2(4) == 0`.  The old test
   (`test_enchant_armor_prefers_helmet_by_roll`) said "takes over 3/4 of
   the time" and preset `SeqRng(3, 4)`, which under C selects the SUIT,
   not the helm.  Replaced by a pair of tests that pin the gate in both
   directions (`..._helm_takes_over_one_time_in_four` with
   `SeqRng(4, 4)` and `..._helm_loses_the_roll` with `SeqRng(3, 2)`),
   so a port that reads `!rn2(4)` as `rn2(4)` fails one of them.
4. **the elven high-spe armor test pinned the evaporate branch.**
   `if (s > (special_armor ? 5 : 3) && rn2(s))` (1180) is the FIRST
   draw: `SeqRng(1, 1)` on a +8 elven mithril-coat reads `rn2(8) == 1`,
   which EVAPORATES the armor.  To reach the no-change violent glow the
   gate must come up 0, and the "rare +1" roll is the SECOND
   `rn2(otmp->spe)` (1215).  Now `SeqRng(0, 1)`, and since `s == 0` the
   line ends **"for a moment"** (`(s * s > 1) ? "while" : "moment"`,
   1260), not "for a while" as the old assertion said.  The elven
   vibration clue short-circuits (`special_armor || !rn2(7)`), so no
   third draw.

## New tests added (C rules the file never exercised)

* `test_enchant_armor_cloak_beats_the_suit` -- `some_armor`'s base is
  the CLOAK, else the SUIT, else the SHIRT (2634-2638).
* `test_enchant_armor_lone_helm_needs_no_roll` -- with no base garment
  `(!otmph || !rn2(4))` short-circuits, so a lone helm is enchanted with
  no `some_armor` draw at all (the preset list proves it: one value).
* the two helm-takeover tests above (one direction each).

## Verified correct as they stood

`test_blank_paper_not_consumed`, `test_no_scroll_rejected`,
`test_floor_scroll_rejected`, `test_untyped_scroll_rejected`,
`test_unported_scroll_is_a_stub`, `test_read_line_precedes_the_effect`,
`test_enchant_weapon_no_weapon`, `test_enchant_weapon_uncursed`
(zero draws -- the soft-limit and vibration gates both need `spe > 5`),
`test_enchant_weapon_blessed` (`rnd(3 - spe/3)`),
`test_enchant_weapon_cursed_disenchants` (chwepon never curses a weapon;
the only BUC arm is `if (amount > 0) uncurse`, 1028-1030),
`test_enchant_weapon_evaporates_past_the_limit` (one draw),
`test_enchant_armor_no_armor`, `test_enchant_armor_chain_mail`,
`test_enchant_armor_blessed` (2nd preset = the vibration gate),
`test_enchant_armor_cursed_disenchants_and_curses` (the sign is taken
off, the base computed from `(4 - (-spe))/2`, then flipped back),
`test_enchant_armor_elven_evaporates`,
`test_remove_curse_*` (all four: the walk is in the `else` of
`if (scursed)`; the gate is `sblessed || wornmask || LOADSTONE ||
leashmon`; `uncurse` is silent; the feel line precedes the
disintegrate line), `test_teleportation_moves_the_hero`,
`test_step_wires_read_command`.

## Port renderings the file pins (documented, not "fixed")

* C's glow/vibrate lines carry an `hcolor()` colour word ("glows silver
  for a while", "glows black for a moment"; `hcolor` returns the plain
  colour name unless hallucinating, do_name.c 1478-1484).  The port
  omits it, consistently, in every enchant message.
* `teleds` says "You materialize in a different location!"
  (teleport.c 545-547); the port's line contains "teleported"
  (pinned identically in `test_rings.py`).
* getobj's flat refusal is "You don't have anything to read."
  (invent.c 1912-1914); the port uses "You don't have such a scroll."
  (not carried / unknown id) and "You have nothing to read." (no effect
  tag -- a state C cannot reach).
* `ScrollType` has 22 rows = C's 21 magic scrolls + blank paper; the
  port drops `SCR_MAIL` (as `core/objects.py` does).  C compiles the
  mail row unconditionally (`MAIL_STRUCTURES`, global.h 438), so
  `seffects` has 23 SCR_* cases, and 17 of the port's rows are still
  `NotImplementedError` stubs (17 magic: 21 magic - the 4 implemented
  magic ones).

## Not modelled by the port (so not tested here)

the `confused` arms of both enchant effects (enchant armor then only
re/proofs and cannot change spe, 1137-1163; enchant weapon instead
proofs `uwep`, 1640-1667), `Is_dragon_scales` -> scale-mail merge
(1226-1253), `will_weld` cursed tin opener, WORM_TOOTH <-> CRYSKNIFE
retooling (chwepon 956-994), `blessorcurse`'s confused remove-curse arm
(1557-1566), the steed-saddle half (1581-1597), `Punished`/`unpunish`
(1599-1600), the blessed-scroll `teleok` control arm (872-905) and
`level_tele` for a cursed/confused teleport scroll (2022-2026).
