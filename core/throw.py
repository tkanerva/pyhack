"""The hero's throw: src/dothrow.c (PLAN-THROW.md phases B, C, D and E).

The `t` command: the item leaves the pack (a stack splits, one object
flies), the projectile walks the line (core.bhit, the shared walker of
phase A), it stops at a wall / a monster / the edge of its range, it
resolves a hit that is *not* melee (thitmonst's to-hit, the table's
wsdam damage), and it lands on the floor where it can be picked up
again.  The monster half (src/mthrowu.c) is phase G's core/mthrowu.py.

Function map (the C spans are dothrow.c's; the deferred functions name
their phase in PLAN-THROW.md §1.1):

- ``dothrow`` (351-376): ok_to_throw -> the item (C's getobj("throw",
  throw_ok): the console resolved it, ``item_id`` carries it) ->
  throw_obj with the command's direction;
- ``ok_to_throw`` (296-313): the notake / nohands refusals AND C's
  third gate, the encumbrance check (310 -- ``check_capacity((char
  *) 0)``, hack.c 4399-4409: ``near_capacity() >= EXT_ENCUMBER`` ->
  "You can't do that while carrying so much stuff.");
- ``throw_ok`` (316-348): the getobj filter, as a pure verdict
  (C's only EXCLUDE is the NULL item, so every carried item is a
  candidate; the ladder's suggest / downplay ranking is data until
  C's getobj menu lands, PLAN-INVENT G);
- ``throw_gold`` (2713-2789): the COIN_CLASS branch -- the whole
  pile flies as ONE object (no split, no volley), the zero-direction
  refusal with C's unsplit merge-back, the dz arms (the ceiling
  line, the helm line, the "hits the <surface>" line), the first-
  square probe and the bhit flight with the monster hand-off to
  ``kick.ghitm`` (the catch helper, dokick.c 294-407, where the
  gold lives because C's does); phase H item 2;
- ``throw_obj`` (86-293): the refusals in C's order, the multishot
  block (C 163-237: the entry gate at 163-168, the skill /
  role / race / crossbow rules, the ``rnd(multishot)`` draw at
  233, the ``quan`` / ``shotlimit`` clamps at 234-237), the volley
  / count line (C 240-248) and the volley loop (C 250-272: one
  split per shot, the slot clear on the whole-object arm, freeinv,
  throwit, the projected-hp abort -- decision 13);
- ``_multishot`` (C 163-237): the volley-count block in C's order --
  the entry gate (``quan > 1`` and the launcher / weapon-class rule,
  the Confusion / Stunned term out), the skill ladder (the
  P_SKILL(weapon_type) switch), the weakmultishot dexterity rule
  (``ACURR(A_DEX) <= 6``), the crossbow-strength rule (C's human
  threshold 18), the ``rnd(multishot)`` draw, the ``quan`` and
  ``shotlimit`` clamps;
- ``multishot_class_bonus`` (38-83): the per-role volley bonus table
  (the port has no role selection yet -- the table is data, the
  hero's role reads None and the default arm answers);
- ``throwit`` (1510-1905): the dz == 0 flight -- the range from
  strength and weight, bhit, the monster hand-off, the landing
  (place_object + stackobj, the drop chain's shape), and the
  throw-and-return branch (1721-1834, phase H item 3: the
  ``rn2(100)`` return roll, the catch / miss-return / fail arms, the
  tethered aklys's slip-from-the-hand rules);
- ``auto_return`` (30-34, the AutoReturn macro): the throw-and-return
  question -- the WIELDED aklys or the boomerang (the Mjollnir /
  Valkyrie arm is out, no artifacts); phase H item 3;
- ``return_throw_to_inv`` (1910-1965): the returning missile into the
  pack -- the split-undo half, the slot re-equip from ``wep_mask``,
  the two-weapon reinstatement; phase H item 3;
- the cursed / greased slip (1528-1549, at the top of ``throwit``,
  phase H item 4): the ``rn2(7)`` grip roll -- the misfire line for
  ammo with its launcher, C's "slips as you throw it!" for a greased
  or throwable item, the ``rn2(3) - 1`` pair that aims the missile at
  a random direction (or straight down on the (0, 0) pair), and the
  ``impaired = TRUE`` the return branch and the ceiling arm read;
  the stamina drop right after it (1551-1562) stays §5.14's named
  skip (no capacity machinery);
- ``sho_obj_return_to_u`` (1442-1458): the display-only return flight
  -- the plan's no-op (§5.1, no animation);
- ``throwit``'s dz dispatch (1581-1601): the ``u.dz != 0`` branch --
  the returning missile (the aklys thrown up hits the ceiling and
  returns to the hand, C 1582-1589; phase H item 3), ``toss_up(obj,
  rn2(5) && !Underwater)`` for ``dz < 0`` (the hitsroof draw is C's:
  4/5 of the time the object hits the roof and falls back), the
  steed-potion arm (no steed, named) and ``hitfloor(obj, TRUE)`` for
  ``dz > 0``;
- ``hitfloor`` (605-647): throw at your own feet -- the IS_SOFT / uinwater
  arm (``dropy``, no line), the altar arm (``doaltarobj``, phase H /
  PLAN-SPECIAL-ROOMS, named), the verbose ``surface()`` line with the
  seen-trap adjust (TRAPDOOR / pit; C's HOLE arm is named -- the port's
  TrapType has no HOLE member), ``hero_breaks`` (642-643: BRK_FROM_INV,
  the breaktest / breakmsg / breakobj breakage) and ``dropz`` (the
  drop chain -- C returns WITHOUT it when the object broke);
- ``throw_gold``'s first-square probe (C 2759-2760) reads
  ``!isok || !ZAP_POS || closed_door`` -- C has NO water-wall arm
  there (unlike ``bhit.blocking_terrain``); the port's predicate is
  ``not in_bounds or is_obstructed or closed_door`` (the function's
  docstring names it);
- ``toss_up`` (1255-1426): the object hits the ceiling and falls back
  on top of the hero's head -- the potion arm (``potionhit``, §5.6, a
  named skip; the hitfloor tail's ``hero_breaks`` shatters and destroys
  the bottle), the breaktest arm (``breakmsg`` / ``breakobj`` + the
  egg / pie / venom "all over your face" line, the blindinc riding the
  StatusEvent; the petrifier arm named), the ``harmless_missile`` arm
  ("It doesn't hurt."), and the damage arm
  (``dmgval`` / the weight-based fallback, the ``hard_helmet``
  cap, ``hitfloor`` then ``losehp`` in C's order).  The petrifier /
  artifact / silver-sears / Maybe_Half_Phys / shade / blessed arms are
  named skips (no petrification, no artifacts, no half-phys);
- ``ceiling`` (dungeon.c 1724-1758) and ``surface`` (dungeon.c
  1760-1799; the section banner's "1724-1799" is the pair's span --
  ``has_ceiling`` (1700-1709) / ``avoid_ceiling`` (1711-1722) are NOT
  ported), reduced: the port's terrain set answers the air / pool /
  ice / lava / stairs / altar / fountain / grave / room arms; the
  water / fire / quest / vault / temple / shop / earth / drawbridge
  levels do not exist (named per arm);
- ``harmless_missile`` (1219-1248): "this object cannot hurt anything
  when it lands" -- the food list, the hose / tricks bag ``spe`` rule,
  the empty containers, the scroll class, the CLOTH material;
- ``throwit_mon_hit`` (1482-1507): the walk-to-hit hand-off;
- ``thitmonst`` (2066-2362): the to-hit, the damage, the miss line --
  the weapon / ammo / HEAVY_IRON_BALL / BOULDER branches, the egg /
  pie / venom / potion arms with their dex gate (the befriend /
  guaranteed_hit arms take C's final else);
- ``tmiss`` (2006-2023): the miss line + the 1/3 wake (the volley
  ordinal rides ``mshot_xname``: "the 2nd arrow");
- ``omon_adj`` (1968-2003): the target's size / sleep / immobilized /
  object adjustments;
- ``throwit_return`` (1460-1466): folded into the returns (decision 4
  -- the value IS the exit);
- ``endmultishot`` (589-601): the "you stop throwing" early-cancel
  line, emitted by the volley loop's projected-hp abort;
- ``autoquiver`` (380-442): the `f` refill -- with an empty quiver,
  ready the best ammo / missile / throwable the pack holds (C's four
  candidates and its pick order; the dknown / artifact / sling /
  aklys arms are named skips); phase D;
- ``find_launcher`` (446-465): a launcher for ammo in the pack,
  avoiding cursed items (C's bknown arms reduce to the curse field);
  phase D.  Ported for the plan's record; C's only caller is
  dofire's fireassist re-queue (571), which the command queue would
  consume -- §3.14's "reports, does not re-queue";
- ``dofire`` (468-586): the `f` command -- the quiver, the
  autoquiver refill with its "You ready the X." feedback, the
  doquiver_core fallback behind the console's ``f<letter>``, and
  then throw_obj (582); the fireassist arms are out with the command
  queue (§3.14); phase D.

The two mutation channels (PLAN-THROW.md decision 5), exactly as
drop / pickup / uhitm use them: item movement (splitobj / freeinv /
place_object / stackobj) through core.invent + core.mkobj, the single
writers; hit-points out as DamageEvent intents, applied by
rules.process_events (step runs the dothrow events through it -- the
uhitm / mhitu producer pattern).  There is no hmon to call
(``core.uhitm`` has the C-port producer and ``hmon_hitmon`` only as a
raising stub), so thitmonst EMITS its DamageEvent / MessageEvent
intents and never touches hp.

The phase-0 needs this module stands on (PLAN-THROW.md §7, the
"landed" half):

- PLAN-INVENT A: ``invent.freeinv`` (the pack half), the ``Item.quan``
  / ``owt`` / ``invlet`` / ``carrier`` state;
- PLAN-INVENT B: ``invent.stackobj`` (the landing merge -- the second
  caller after core.drop.dropz);
- PLAN-MKOBJ A/B: ``mkobj.splitobj`` (one off the stack -- the child
  is free, the parent keeps its letter), ``mkobj.place_object`` (the
  floor writer);
- PLAN-DROP C: the weapon slots -- ``wield.setuwep`` / ``setuswapwep``
  / ``setuqwep`` (the only writers) + ``worn.which_armor`` +
  ``drop.canletgo`` (the throw gate, word "throw");
- phase A: ``bhit.bhit`` (the walker), ``BhitType.THROWN_WEAPON``;
- phase 0: ``weapon.throwing_weapon``, ``invent.mshot_xname``,
  ``hero.mdata = MONS[PM_HUMAN]`` (what dmgval reads), the ``owt``
  stamp (what the range reads).  C's ``throwing_weapon`` function
  (dothrow.c 1429-1438) itself is PORTED as ``weapon.throwing_weapon``
  -- the verdict the ported spans read IS C's function, not a
  reduction;
- the tables: ``weapon.{is_ammo, is_weptool, is_launcher,
  ammo_and_launcher, matching_launcher, greatest_erosion, weapon_type,
  hitval, dmgval, weapon_hit_bonus, Skills, BOLT_LIM}`` (core.weapon),
  ``mondata.{notake, nohands, throws_rocks}``, ``hacklib.distmin``,
  ``rules.current_ability`` (the computed STR / DEX), ``is_pool``
  (core.types).

Deliberate divergences (the port's own; the C-level ones are
PLAN-THROW.md §5):

- **A single throw prints "You throw the X."**  C prints nothing for
  a one-shot throw (its "You shoot N X." / "You throw N X." line is
  the multishot / shotlimit feedback, gated on
  ``multishot > 1 || shotlimit > 0``, C 263-268); the port prints the
  drop family's cousin line so the turn is visible in the log.  The C
  line stands in for it exactly where C prints it (a volley, or a
  prefixed throw), with C's own verb ("shoot" for ammo with its
  launcher wielded) and its own singular/plural pick.
- **Every refusal spends a turn** (the house rule of PLAN-DROP
  decision 11 / the WieldCommand docstring): C's ECMD_OK / ECMD_TIME
  / ECMD_CANCEL split does not exist in step -- one command is one
  turn, the listing commands excepted.
- **The dz != 0 halves are C's** (phase E): the up-line spends C's
  ``rn2(5)`` hitsroof draw at C's call site (the SeqRng suites count
  it), the falling-object damage rides a DamageEvent against the hero
  (the producer→event pattern), and the potion / breaktest arms are
  phase F's ``breakmsg`` / ``breakobj`` (a potion thrown up shatters on
  the roof, an egg splatters; ``potionhit``'s contents are still §5.6's
  named skip).
- **The named skips inside the ported spans** are the ``SKIP:`` ledger
  below (ARCHITECTURE.md's marker; every row verified against the C
  clone, the function docstrings point at the rows -- the old bullet
  list's word ``phase F`` notes were stale: the breaktest / breakobj
  landing (1836-1849), the splash lines (1850-1859) and
  should_mulch_missile (2278-2283) are PORTED).

STUBs / named skips (the ``SKIP:`` ledger, ARCHITECTURE.md -- each row
verified against the C clone; the prose above and the function
docstrings point at them):

  SKIP: dothrow.c 33 — needs artifacts — the AutoReturn macro's Mjollnir (Valkyrie) arm (only the wielded aklys arm is live)
  SKIP: dothrow.c 122-126 — needs artifacts — the ``is_art(obj, ART_MJOLLNIR) && obj != uwep`` "must be wielded" refusal
  SKIP: dothrow.c 127-132 — needs artifacts — the Mjollnir ``ACURR(A_STR) < STR19(25)`` half of "It's too heavy." (the BOULDER half IS ported)
  SKIP: dothrow.c 139-149 — needs stoning — the bare-handed cockatrice-corpse ``instapetrify`` arm
  SKIP: dothrow.c 150-154 — needs weldmsg — the ``welded(obj)`` ``weldmsg`` refusal (canletgo's second arm refuses it first)
  SKIP: dothrow.c 168 — needs stun — the ``Stunned`` term of the multishot entry gate (the Confusion half IS read)
  SKIP: dothrow.c 174 — needs fumbling — the ``Fumbling`` term of weakmultishot (the ``A_DEX <= 6`` rule IS live)
  SKIP: dothrow.c 220-222 — needs quest-artifacts — the ``is_quest_artifact(uwep)`` launcher +1
  SKIP: dothrow.c 271 — needs encumber-msg — the volley loop's ``encumber_msg()`` call (also 1734 / 1750 / 1963)
  SKIP: dothrow.c 322 — needs beliefs — the ``obj->bknown && welded(obj)`` downplay arm (the welded check stands alone)
  SKIP: dothrow.c 325-328 — needs artifacts — throw_ok's ``AutoReturn`` / ``ART_MJOLLNIR`` STR gate
  SKIP: dothrow.c 390 — needs discovery — the ``!otmp->dknown`` gate of autoquiver's scan
  SKIP: dothrow.c 390 — needs artifacts — the ``otmp->oartifact`` gate of autoquiver's scan
  SKIP: dothrow.c 399-404 — needs sling — the ``uslinging()`` branch of the rock / flint / glass-gem ladder (the port maps any ROCK to omisc)
  SKIP: dothrow.c 455-462 — needs beliefs — find_launcher's ``bknown`` arms (the port skips any cursed item; no blessed bookkeeping)
  SKIP: dothrow.c 475-477 — needs artifacts — dofire's ``uwep_Throw_and_Return`` opening (the 506-509 arm)
  SKIP: dothrow.c 511-528 — needs command-queue — the ``flags.autoquiver`` off branch (the polearm / bullwhip apply, the fireassist swap re-queue; the option read itself is core.options)
  SKIP: dothrow.c 557-580 — needs command-queue — the fireassist arms (the swap / wield re-queue, the ``use_pole`` arm)
  SKIP: dothrow.c 593 — needs mon-moving — endmultishot's ``svc.context.mon_moving`` half (the hero acts, not the dungeon)
  SKIP: dothrow.c 610 — needs water — the ``u.uinwater`` term of hitfloor's IS_SOFT early-out
  SKIP: dothrow.c 614-615 — needs altars — ``doaltarobj(obj)``
  SKIP: dothrow.c 628-630 — needs hole-trap — the HOLE trap arm (the port's ``TrapType`` has no HOLE member)
  SKIP: dothrow.c 644-645 — needs shop-shipobj — ``ship_object`` (the landing's shop check)
  SKIP: dothrow.c 1265-1266 — needs ceiling — the ``!has_ceiling(&u.uz)`` "flies up into" arm (every port level has a ceiling)
  (dothrow.c 1289-1290: ``potionhit(&gy.youmonst, obj, POTHIT_HERO_THROW)`` -- live)
  SKIP: dothrow.c 1306-1314 — needs stoning — the petrifier egg arm (with the 1401-1414 ``goto petrify``)
  SKIP: dothrow.c 1346-1347 — needs poly — the ``stone_missile(obj) && passes_rocks`` harmless terms (the hero is always human)
  SKIP: dothrow.c 1351-1354 — needs artifacts — the ``artifact_hit`` roll of the damage arm
  SKIP: dothrow.c 1367-1368 — needs shades — the ``PM_SHADE`` ``dmg = 0`` arm
  SKIP: dothrow.c 1369-1370 — needs blessings — the ``obj->blessed && mon_hates_blessings`` ``rnd(4)`` arm
  SKIP: dothrow.c 1371-1372 — needs silver-haters — the ``is_silver && Hate_silver`` ``rnd(20)`` arm
  SKIP: dothrow.c 1376-1379 — needs udaminc — the ``u.udaminc`` ring bonus and its ``< 0`` clamp
  SKIP: dothrow.c 1380 — needs half-damage — ``Maybe_Half_Phys(dmg)``
  SKIP: dothrow.c 1394-1396 — needs stoning — the ``!petrifier`` / ``flags.verbose`` gate on "%s does not protect you."
  SKIP: dothrow.c 1401-1414 — needs stoning — the ``goto petrify`` arm ("You turn to stone." / ``done(STONING)``)
  SKIP: dothrow.c 1415-1416 — needs silver-haters — the "The silver sears you!" line
  SKIP: dothrow.c 1417-1418 — needs poly — the ``harmless`` hit("... but doesn't hurt.") line
  SKIP: dothrow.c 1442-1458 — needs display — ``sho_obj_return_to_u`` (the return-flight ``tmp_at`` animation)
  SKIP: dothrow.c 1488-1490 — needs shop-billing — the shopkeeper-catch arm of throwit_mon_hit (``isshk && OBJ_MINVENT``)
  SKIP: dothrow.c 1498-1501 — needs shop-billing — the ``hot_pursuit(mon)`` call site (hot_pursuit IS ported in core.shk; the arm's ``in_rooms`` / ``u.ushops`` gate is not wired)
  SKIP: dothrow.c 1522-1523 — needs stun — the ``Stunned`` term of throwit's ``impaired`` (Confusion / Blind / Hallucination ARE read)
  SKIP: dothrow.c 1522-1523 — needs fumbling — the ``Fumbling`` term of throwit's ``impaired``
  SKIP: dothrow.c 1551-1562 — needs stamina — the low-stamina "drops from your grasp" arm (§5.14)

  SKIP: dothrow.c 1591 — needs underwater — the ``!Underwater`` term of the ``toss_up(obj, rn2(5) && ...)`` call
  (dothrow.c 1592-1596: the ``u.usteed`` potionhit arm -- live)
  SKIP: dothrow.c 1603-1613 — needs boomerang — the boomerang branch (``boomhit`` is unported, so ``auto_return``'s boomerang arm goes with it)
  SKIP: dothrow.c 1628-1633 — needs punishment-ball — the ``obj == uball`` range caps
  SKIP: dothrow.c 1652-1660 — needs levitation — the ``Is_airlevel || Levitation`` range recoil
  SKIP: dothrow.c 1664-1665 — needs artifacts — the ``is_art(obj, ART_MJOLLNIR)`` range halving
  SKIP: dothrow.c 1670-1671 — needs punishment-ball — the ``obj == uball && u.utrap`` range = 1 arm
  SKIP: dothrow.c 1673-1674 — needs underwater — the ``Underwater`` range = 1 cap
  SKIP: dothrow.c 1683-1684 — needs levitation — the post-``bhit`` ``hurtle`` recoil
  SKIP: dothrow.c 1729 — needs display — the ``sho_obj_return_to_u(obj)`` call (the display its flight arm)
  SKIP: dothrow.c 1733 — needs addinv-before — the ``addinv_before(obj, oldslot)`` pack-order calls (also 1749 / 1942; the port's ``addinv`` appends)
  SKIP: dothrow.c 1741-1742 — needs display — the ``newsym`` refresh after the catch (also 1755-1756 / 1897-1898 / 2787)
  SKIP: dothrow.c 1766-1771 — needs levitation — the Blind / Levitation message pick ("beneath" vs "at")
  SKIP: dothrow.c 1786-1788 — needs artifacts — the ``artifact_hit`` call of the miss-return arm
  SKIP: dothrow.c 1789 — needs half-damage — ``Maybe_Half_Phys(dmg)`` on the miss-return damage
  SKIP: dothrow.c 1797 — needs shop-shipobj — the ``ship_object`` call before the ``dropy``
  SKIP: dothrow.c 1850 — needs deafness — the ``!Deaf && !Underwater`` gate of the splash lines
  SKIP: dothrow.c 1865-1873 — needs shop-billing — the shopkeeper-snatch arm (``is_pick`` / ``check_shop_obj`` / ``mpickobj``)
  SKIP: dothrow.c 1875-1878 — needs shop-shipobj — the landing's ``ship_object`` arm
  SKIP: dothrow.c 1884-1888 — needs item-destruction — ``container_impact_dmg`` (and the 1887 ``impact_disturbs_zombies``)
  SKIP: dothrow.c 1891-1892 — needs shop-billing — the landing's ``check_shop_obj`` charge
  SKIP: dothrow.c 1895-1896 — needs punishment-ball — the ``drop_ball`` call (``obj == uball``)
  SKIP: dothrow.c 1899-1900 — needs display — the ``obj_sheds_light`` vision recalculation
  SKIP: dothrow.c 1919-1934 — needs boomerang — return_throw_to_inv's split-undo half (an aklys has ``merge == 0``; no boomerang split exists)
  SKIP: dothrow.c 1990 — needs punishment-ball — the ``obj != uball`` guard of the HEAVY_IRON_BALL +2 (the port always adds 2)
  SKIP: dothrow.c 2016-2019 — needs mimic — the ``canseemon`` / ``M_AP_TYPE`` miss-line branch
  SKIP: dothrow.c 2020-2021 — needs wake — the ``wakeup(mon, TRUE)`` call (the sleep clear rides StatusEvent; C's anger / mavenge bookkeeping is unported)
  SKIP: dothrow.c 2048 — needs mon-moving — should_mulch_missile's ``svc.context.mon_moving ? !rn2(3) : !rnl(4)`` half

  SKIP: dothrow.c 2092-2093 — needs luck — the ``Luck`` term of thitmonst's base to-hit
  SKIP: dothrow.c 2092-2093 — needs hit-inc — the ``u.uhitinc`` term of thitmonst's base to-hit
  SKIP: dothrow.c 2092-2093 — needs poly — the ``maybe_polyd(mlevel, u.ulevel)`` term of thitmonst's base to-hit
  SKIP: dothrow.c 2143-2155 — needs unicorns — the gem-to-unicorn arm (``gem_accept``, 2366-2440)
  SKIP: dothrow.c 2160-2206 — needs quests — the ``special_obj_hits_leader`` arm (``is_quest_artifact`` / oc_unique / the leader)
  SKIP: dothrow.c 2210 — needs caitiff — ``check_caitiff(mon)``
  SKIP: dothrow.c 2214-2216 — needs kicked — the ``hmode == HMON_KICKED`` adjustments (the port only throws)
  SKIP: dothrow.c 2223-2224 — needs artifacts — the ``spec_abon(uwep, mon)`` arm
  SKIP: dothrow.c 2263-2266 — needs hmon — the ``hmon(mon, obj, hmode, dieroll)`` call and its ``cutworm`` (the port's ``_hit_line`` is the reduced dmgval value)
  SKIP: dothrow.c 2279-2280 — needs shop-billing — the ``check_shop_obj`` call inside the mulch arm
  SKIP: dothrow.c 2284 — needs passive-objects — ``passive_obj(mon, obj, 0)``
  SKIP: dothrow.c 2287-2288 — needs wake — the ``HMON_APPLIED`` miss ``wakeup(mon, TRUE)``
  SKIP: dothrow.c 2294-2299 — needs punishment-ball — the ``was_swallowed`` / ``placebc`` ball arm
  SKIP: dothrow.c 2325-2333 — needs throw-food — the ``befriend_with_obj`` / ``dogfood`` ``tamedog`` arm

  SKIP: dothrow.c 2483 — needs vision — hero_breaks' ``in_view`` (``Blind ? FALSE : (from_invent || cansee)``)
  SKIP: dothrow.c 2506 — needs vision — breaks' ``in_view`` (``Blind ? FALSE : cansee``)
  SKIP: dothrow.c 2514-2528 — needs makemon — ``release_camera_demon`` (the camera's imp / homunculus)
  SKIP: dothrow.c 2552-2555 — needs luck — the MIRROR's ``change_luck(-2)``
  SKIP: dothrow.c 2558-2559 — needs zap-explode — the POT_OIL ``lamplit`` ``explode_oil`` arm
  SKIP: dothrow.c 2560-2577 — needs potions — the ``potionbreathe`` arm (the peculiar-odor line + the breath)
  SKIP: dothrow.c 2585-2586 — needs luck — the EGG's ``change_luck(-min(quan, 5))``
  SKIP: dothrow.c 2587-2588 — needs zap-explode — the ``PM_PYROLISK`` egg explosion flag
  SKIP: dothrow.c 2600-2626 — needs shop-billing — the breakobj shop arm (``check_shop_obj`` / ``costly_spot`` / ``make_angry_shk``)
  SKIP: dothrow.c 2629-2630 — needs zap-explode — the pyrolisk ``explode(x, y, -11, d(3, 6), ...)``
  SKIP: dothrow.c 2642-2651 — needs artifacts — the ``obj_resists`` / ``nonbreakchance`` gate of breaktest
  SKIP: dothrow.c 2652 — needs artifacts — the ``!obj->oartifact`` condition of breaktest's glass arm
  SKIP: dothrow.c 2692-2693 — needs vision — breakmsg's unseen ``You_hear("%s shatter!", something)`` arm

  SKIP: dothrow.c 2741-2742 — needs water — the air / water-level + ``Underwater`` gate of throw_gold's ceiling line
  SKIP: dothrow.c 2772-2775 — needs shop-shipobj — throw_gold's ``ship_object`` arm
  SKIP: dothrow.c 2784-2785 — needs shop-sellobj — throw_gold's ``sellobj`` call
  SKIP: dothrow.c 2787 — needs display — throw_gold's ``newsym``
  SKIP: dungeon.c 1733-1750 — needs special-rooms — the vault / temple / shop / water-level / fire-level / quest / ``Underwater`` ceiling arms
  SKIP: dungeon.c 1751-1752 — needs special-rooms — the ``!Is_earthlevel`` disjunct of ceiling's IS_ROOM arm
  SKIP: dungeon.c 1772 — needs water — surface's water-level "air bubble" arm
  SKIP: dungeon.c 1775-1776 — needs underwater — surface's ``Underwater`` "bottom" arm
  SKIP: dungeon.c 1795 — needs special-rooms — the ``!Is_earthlevel`` disjunct of surface's IS_ROOM arm
"""

from __future__ import annotations

from math import isqrt
from typing import (
    Callable,
    Dict,
    Generator,
    List,
    Optional,
    Tuple,
)

from . import drop, engrave, invent, mkobj, weapon, wield
from .attrib import A_DEX, A_STR, exercise
from .bhit import BhitType, bhit, closed_door
from .drop import canletgo, flooreffects
from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .hacklib import (
    distmin,
    is_blind,
    is_confused,
    is_hallucinating,
    is_stuck,
    ordin,
)
from .hacklib_inflection import an, makeplural, s_suffix
from .mondata import (
    digests,
    enfolds,
    is_animal,
    is_elf,
    is_orc,
    is_whirly,
    nohands,
    notake,
    throws_rocks,
    touch_petrifies,
)
from .monst import MONS, PM_NAMES
from .monst_defs import MZ_MEDIUM
from .monmove import _engulfing_u as engulfing_u  # C: engulfing_u (monst.h 261)
from .objects import OBJECTS, Material, ObjClass, ObjType, Skill
from .options import get_option
from .potions import POTHIT_HERO_THROW, potionhit_events
from .role import (
    PM_CAVE_DWELLER,
    PM_CLERIC,
    PM_ELF,
    PM_GNOME,
    PM_HEALER,
    PM_MONK,
    PM_NINJA,
    PM_ORC,
    PM_RANGER,
    PM_ROGUE,
    PM_SAMURAI,
    PM_TOURIST,
    PM_WIZARD,
    RACES,
    ROLES,
    race_if,
    role_if,
    your_race,
)
from .rules import current_ability, is_polymorphed, run_effects
from .traps import minstapetrify
from .uhitm import HMON_THROWN, _apply_now, _hmon_hitmon  # C: hmon (Wave 262 wiring)
from .types import (
    DamageType,
    Item,
    Monster,
    Pos,
    TerrainType,
    TrapType,
    World,
    is_door,
    is_lava,
    is_obstructed,
    is_pool,
    is_room,
    is_wall,
    you,
)
from .weapon import P_EXPERT, P_SKILLED, Skills
from .worn import (
    ERODE_CRACK,
    EF_DESTROY,
    EF_VERBOSE,
    ER_DESTROYED,
    W_ARMG,
    W_ARMH,
    W_QUIVER,
    W_SWAPWEP,
    W_WEP,
    erode_obj,
    find_mac,
    hard_helmet,
    is_crackable,
    is_flammable,
    which_armor,
)

O = ObjType  # noqa: E741 -- short alias for table lookups


# ------------------------------------------------------------
# The C roll shapes (the uhitm adapter pattern: the demo's
# random.Random has no C rolls, randint is the one stream)
# ------------------------------------------------------------


def walk_path(
    src: Tuple[int, int],
    dest: Tuple[int, int],
    check_proc: Callable[[int, int], bool],
) -> Tuple[int, int]:
    """C: walk_path (dothrow.c 656-735) -- Bresenham's line algorithm
    from ``src`` to ``dest``, calling ``check_proc(x, y)`` for each
    location except the starting one.  If the proc answers False the
    walk stops and the returned square is the location *before* the
    failed callback; on success the returned square is ``dest``.

    The port's ``check_proc`` is a bare two-argument predicate (C's
    ``genericptr_t arg`` has no callers needing a payload yet);
    ``throwspell`` (spell.c 1697) is the only caller today.  The
    step ordering mirrors C exactly: the dominant axis advances
    first, the error term adds the minor delta shifted left, and the
    minor axis steps when the error exceeds the dominant delta."""
    dx = dest[0] - src[0]
    dy = dest[1] - src[1]
    x_change = -1 if dx < 0 else 1
    y_change = -1 if dy < 0 else 1
    dx, dy = abs(dx), abs(dy)
    x, y = src
    prev_x, prev_y = x, y
    err = 0
    if dx < dy:
        for _ in range(dy):
            prev_x, prev_y = x, y
            y += y_change
            err += dx << 1
            if err > dy:
                x += x_change
                err -= dy << 1
            if not check_proc(x, y):
                return (prev_x, prev_y)
    else:
        for _ in range(dx):
            prev_x, prev_y = x, y
            x += x_change
            err += dy << 1
            if err > dx:
                y += y_change
                err -= dx << 1
            if not check_proc(x, y):
                return (prev_x, prev_y)
    return dest


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return rng.randint(1, n)


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1."""
    return rng.randint(0, n - 1)


class _RngLike:
    """Adapt the runtime ``randint`` rng to ``core.weapon``'s RngLike
    (dmgval's base die and the extra-damage rolls) -- every draw
    falls through to the same stream the module already rolls."""

    def __init__(self, rng):
        self._r = rng

    def rnd(self, n: int) -> int:
        return self._r.randint(1, n)

    def rn2(self, n: int) -> int:
        return self._r.randint(0, n - 1)

    def d(self, n: int, x: int) -> int:
        return sum(self._r.randint(1, x) for _ in range(n))


# ------------------------------------------------------------
# The fire command (C: autoquiver / find_launcher / dofire,
# dothrow.c 380-586; phase D)
# ------------------------------------------------------------


def find_launcher(mon: Monster, ammo: Optional[Item]) -> Optional[Item]:
    """C: find_launcher (dothrow.c 446-465): a launcher for ``ammo``
    in the pack, avoiding known cursed items; None when there is no
    match.

    C's ``bknown`` (belief) arms collapse to the port's one curse
    field: C skips an item known to be cursed and prefers a known-
    blessed match over an unknown one; the port skips a ``cursed``
    item outright and has no blessed bookkeeping, so the first
    non-cursed match wins (C's ``oX`` fallback).  ``ammo`` None is
    C's NULL guard.
    """
    if ammo is None:
        return None
    for otmp in mon.inventory:
        if otmp.cursed:
            continue
        if weapon.ammo_and_launcher(ammo, otmp):
            return otmp
    return None


def autoquiver(world: World, mon: Monster) -> None:
    """C: autoquiver (dothrow.c 380-442): the `f` refill -- with an
    empty quiver, ready the best throwable the pack holds.  An
    occupied quiver returns untouched (C 385-386), and a pack with
    nothing appropriate leaves it empty too (the caller's refusal).

    The scan keeps C's four candidates -- ``oammo`` (ammo matched with
    the wielded launcher), ``omissile`` (a hand missile), ``altammo``
    (ammo matched with the ALTERNATE weapon) and ``omisc`` (a
    mismatched ammo / throwable) -- and the pick order is C's too
    (432-439: oammo > omissile > altammo > omisc).

    The named skips inside the scan, each with its C span:

    - the ``!otmp->dknown`` gate (390): C skips unseen objects --
      the port's ``Item.dknown`` exists but hand-built items carry
      it False, and the discovery system owns it (PLAN-INVENT), so
      the scan reads everything carried;
    - the ``!otmp->oartifact`` gate (390): no artifacts;
    - the rock / flint / glass-gem ``uslinging()`` arms (392-404):
      the port has no sling, so the rock ladder reduces to ``omisc``
      (C's own else-of-slinging), and the known-name gates ride with
      the dknown skip above;
    - the ``AKLYS`` continue (424-425) IS ported (phase H's tether
      landed): a throw-and-return weapon is not an autoquiver
      candidate.
    """
    if which_armor(world, mon, W_QUIVER) is not None:
        return  # C: `if (uquiver) return;`
    wep = which_armor(world, mon, W_WEP)
    swap = which_armor(world, mon, W_SWAPWEP)
    oammo: Optional[Item] = None
    omissile: Optional[Item] = None
    altammo: Optional[Item] = None
    omisc: Optional[Item] = None
    for otmp in mon.inventory:
        # SKIP: dothrow.c 390 — needs discovery — the !dknown gate (unseen items are not candidates)
        # SKIP: dothrow.c 390 — needs artifacts — the oartifact gate
        if otmp.owornmask:
            continue  # C: skip worn / artifact / unseen (named above)
        if otmp.otyp == int(O.ROCK):
            # C's rock / flint / glass-gem ladder, the sling arms out:
            # a rock is C's omisc (the else of `uslinging()`)
            if not omisc:
                omisc = otmp
        elif otmp.oclass == int(ObjClass.GEM):
            # C: skip non-rock gems -- ammo, but the player selects
            # them explicitly
            continue
        elif weapon.is_ammo(otmp):
            if weapon.ammo_and_launcher(otmp, wep):
                oammo = otmp
            elif weapon.ammo_and_launcher(otmp, swap):
                altammo = otmp
            else:
                # C: mismatched ammo (no better than an ordinary weapon)
                if not omisc:
                    omisc = otmp
        elif weapon.is_missile(otmp):
            omissile = otmp
        elif otmp.oclass == int(ObjClass.WEAPON) and weapon.throwing_weapon(otmp):
            # C: an ordinary throwable weapon; the P_DAGGER arm's
            # `!omissile` guard is dead (the is_missile arm above
            # already fills omissile for a dart), so it reduces to
            # C's own arms
            if otmp.otyp == int(O.AKLYS):
                continue  # phase H: the throw-and-return weapon
            elif not omisc:
                omisc = otmp
    # C's pick order (432-439)
    choice = oammo or omissile or altammo or omisc
    if choice is not None:
        wield.setuqwep(world, mon, choice)


def _dofire_gen(
    world: World,
    mon_id: str,
    item_id: Optional[str],
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int = 0,
) -> Generator[List[Event], List[Event], List[Event]]:
    """C: dofire (dothrow.c 468-586): the `f` command -- fire the
    quiver, not the pack.  The generator form (Wave 262): the throw
    ``yield from``s ``_throw_obj_gen`` so the hit pipeline lands through
    the driver's pump.  The shape is C's:

    - ``ok_to_throw`` first (498; the port's shotlimit / multi reset
      is the command value, phase C's rule);
    - ``obj = uquiver`` (501).  C's throw-and-return opening
      (506-509, the wielded aklys / Mjollnir over ammo) is phase H's
      and is named, not ported;
    - no quiver: when ``flags.autoquiver`` is on (core.options)
      ``autoquiver`` fills it and the "You ready: X." feedback
      line (529-540); with the option off, C's 511-528 branch
      (the polearm / bullwhip apply, the fireassist swap re-queue)
      is still out -- the port has no polearm and no command
      queue (PLAN-THROW.md §3.14 -- a fireassist that cannot
      re-queue REPORTS, it does not do), so the off branch keeps
      the ``f<letter>`` prompt as its answer;
    - still nothing: the console's ``f<letter>`` spelling answers
      C's doquiver_core fallback (543-555 -- the console resolves the
      item, readying it through ``doquiver_core``, and the throw
      follows in the same command); a bare ``f`` with nothing to
      autoquiver gets C's refusal line (538) and no prompt, which is
      C's own behaviour with ``flags.autoquiver`` on;
    - ``throw_obj(obj, shotlimit)`` (582), with C's ECMD_OK/ECMD_TIME
      split gone into the house rule (one command, one turn).  C's
      fireassist arms (557-580: the auto-wield / auto-swap re-queue
      for quivered ammo, the ``use_pole`` of a wielded polearm) are
      out with the command queue and the polearm (PLAN-THROW.md
      §3.14 -- the port reports, it does not re-queue): quivered ammo
      whose launcher is not wielded takes ``throw_obj``'s own by-hand
      path (the halved range and the "by hand" line, C 1637-1650).
      The quiver slot is NOT pre-cleared here: C's ``throw_obj``
      clears it through the volley loop's whole-object arm (275-279)
      once the last missile splits off, in C's own order.

    ``item_id`` is the console's ``f<letter>`` answer: C's quiver
    first (501), the getobj answer only as the doquiver_core fallback
    -- so a letter that names the quivered item is simply C's
    already-readied case.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    refusal = ok_to_throw(mon)
    if refusal is not None:
        yield [MessageEvent(refusal)]
        return []
    events: List[Event] = []
    obj = which_armor(world, mon, W_QUIVER)
    if obj is None:
        # C 511: flags.autoquiver gates the refill (core.options)
        if get_option(world, "autoquiver"):
            # C 529-540: the autoquiver fills the quiver
            autoquiver(world, mon)
        obj = which_armor(world, mon, W_QUIVER)
        if obj is not None:
            # C's prinv feedback (535), "less verbose": C clears the
            # W_QUIVER bit around the name so doname's worn tail
            # ("(wielded)" in the port) drops out (534-536), through
            # the slot's single writer both ways -- no draw, no
            # message, the bit is back before the throw
            wield.setuqwep(world, mon, None)
            name = invent.doname(mon, obj)
            wield.setuqwep(world, mon, obj)
            # Wave 262: the ready line rides its OWN batch, yielded
            # BEFORE the throw (run_effects folds only YIELDED
            # batches into its applied stream -- a bare `return`
            # list would vanish from the driver's output, and the
            # accumulated scratch must not be re-yielded: the
            # DamageEvents would apply twice)
            yield [MessageEvent(f"You ready the {name}.")]
            events += yield from _throw_obj_gen(
                world, mon, obj, shotlimit, dx, dy, dz, rng
            )
            return events
        # C 538: "You have nothing appropriate for your quiver." --
        # C prints it and falls through to the doquiver_core prompt
        # (543-555); the port's bare `f` stops at the refusal, and the
        # `f<letter>` spelling IS the prompt's answer, asked below
        if item_id is None:
            yield [MessageEvent("You have nothing appropriate for your quiver.")]
            return []
        events += yield from _dofire_prompt_gen(
            world, mon, item_id, dx, dy, dz, rng, shotlimit
        )
        return events
    if item_id is not None:
        # C's doquiver_core fallback never runs with a quiver filled
        # (544's `if (!obj)`); the console's letter is then C's
        # already-readied item -- the throw goes from the quiver
        pass
    events += yield from _throw_obj_gen(world, mon, obj, shotlimit, dx, dy, dz, rng)
    return events


def _dofire_prompt_gen(
    world: World,
    mon: Monster,
    item_id: str,
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int,
) -> Generator[List[Event], List[Event], List[Event]]:
    """C 543-555, the dofire half of the console's ``f<letter>``:
    ``doquiver_core("fire")`` -- the console already ran the getobj
    half and carries the letter's item, so this is C's ready-the-
    chosen-missile step (its own feedback line and slot moves ride
    ``doquiver_core``), then the throw from the freshly readied
    quiver.  A stale / missing id is C's getobj refusal; a failed
    ready (C's ECMD_REFUSE) is C's 551 early return."""
    from .wield import doquiver_core  # local import: wield owns the slot writers

    item = world.items.get(item_id)
    if item is None or item.carrier != mon.id:
        yield [MessageEvent("You don't have that.")]
        return []
    events = doquiver_core(world, mon.id, item_id, rng)
    quiver = which_armor(world, mon, W_QUIVER)
    if quiver is None:
        # C: res != ECMD_OK && res != ECMD_TIME -- the ready failed
        yield events
        return []
    events += yield from _throw_obj_gen(world, mon, quiver, shotlimit, dx, dy, dz, rng)
    return events


# ------------------------------------------------------------
# The gates (C: ok_to_throw / throw_ok, dothrow.c 296-348)
# ------------------------------------------------------------


def ok_to_throw(mon: Monster) -> Optional[str]:
    """C: ok_to_throw (dothrow.c 296-313): the refusals before the
    getobj prompt -- ``notake`` (the type cannot hold), ``nohands``
    (the type has no hands) and ``check_capacity((char *) 0)`` (310).
    The hero is a human (MONS[PM_HUMAN], phase 0) so neither flag arm
    can fire in the port; they read the row anyway, as C reads
    gy.youmonst.data.

    The capacity gate is C's ``check_capacity`` (hack.c 4399-4409):
    ``near_capacity() >= EXT_ENCUMBER`` -> "You can't do that while
    carrying so much stuff." (the ``You_cant`` form, C's NULL-str
    arm).  The port answers C's ``doloot_core`` caller the same way
    (pickup.py) -- one shape, the same C function behind it.
    """
    if mon.mdata is not None:
        if notake(mon.mdata):
            return "You are physically incapable of throwing or shooting anything."
        if nohands(mon.mdata):
            return "You can't throw or shoot without hands."
    if invent.near_capacity(mon) >= invent.EXT_ENCUMBER:
        return "You can't do that while carrying so much stuff."
    return None


def throw_ok(world: World, mon: Monster, item: Item) -> str:
    """C: throw_ok (dothrow.c 316-348): the getobj filter of the `t`
    prompt, as a pure verdict -- "suggest" (C GETOBJ_SUGGEST) or
    "downplay" (C GETOBJ_DOWNPLAY).

    C's only GETOBJ_EXCLUDE is the NULL item, so every carried item is
    a candidate and the console's letter entry never needs this
    function to refuse; the day C's getobj menu lands (PLAN-INVENT G)
    the ladder ranks it.  The arms, in C's order:

    - the known-to-be-welded (C's ``bknown && welded`` -- the port has
      no belief bookkeeping, the welded check stands alone): downplay;
    - a throw-and-return weapon (C's AutoReturn: the boomerang, the
      WIELDED aklys -- the Mjollnir arm is out, no artifacts):
      suggest;
    - the single weapon in the hand (uwep, or the two-weapon's
      uswapwep): downplay;
    - coins: suggest (throw_gold, phase H);
    - weapons: suggest (unless slinging -- C's ``!uslinging()`` half);
    - gems while slinging (C's ``uslinging()`` half): suggest;
    - a boulder for a rock-thrower (``throws_rocks``): suggest.

    Everything else downplays.
    """
    wep = which_armor(world, mon, W_WEP)
    if item.owornmask & W_WEP and wield.welded(world, mon, item):
        return "downplay"
    if item.otyp == int(O.BOOMERANG) or (
        item.otyp == int(O.AKLYS) and item.owornmask & W_WEP
    ):
        return "suggest"
    swap = which_armor(world, mon, W_SWAPWEP)
    if item.quan == 1 and item is wep:
        return "downplay"
    if item.quan == 1 and item is swap and you(mon).twoweap:
        return "downplay"
    if item.oclass == int(ObjClass.COIN):
        return "suggest"
    slinging = wep is not None and weapon.weapon_type(wep) == int(Skill.P_SLING)
    if not slinging and item.oclass == int(ObjClass.WEAPON):
        return "suggest"
    if slinging and item.oclass == int(ObjClass.GEM):
        return "suggest"
    if (
        mon.mdata is not None
        and throws_rocks(mon.mdata)
        and item.otyp == int(O.BOULDER)
    ):
        return "suggest"
    return "downplay"


# ------------------------------------------------------------
# The command (C: dothrow, dothrow.c 351-376)
# ------------------------------------------------------------


def _dothrow_gen(
    world: World,
    mon_id: str,
    item_id: Optional[str],
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int = 0,
) -> Generator[List[Event], List[Event], List[Event]]:
    """C: dothrow (dothrow.c 351-376): the `t` command -- ok_to_throw,
    the item (C's getobj("throw", throw_ok): the console resolved it,
    ``item_id`` carries it -- the console's bare-`t` prompt is the
    getobj half, PLAN-THROW.md §3.7) and then throw_obj with the
    direction the command carries (C's getdir half; the prompt order
    item -> direction completes BEFORE the core runs, which is what
    makes C's unsplit_stack restore unreachable).  The generator form
    (Wave 262): the throw ``yield from``s ``_throw_obj_gen`` so the hit
    pipeline lands through the driver's pump.

    ``shotlimit`` is C's gc.command_count (the ``3t`` prefix): C reads
    it out of the command global in ok_to_throw, the port receives the
    value (decision 12 / §5.15 -- values, not globals).  Phase C
    clamps the volley to it (``_multishot``) and voices it through C's
    count line ("You throw 1 dagger." -- the line's gate is
    ``multishot > 1 || shotlimit > 0``, so a prefixed throw of one is
    voiced; an unprefixed single throw keeps the port's own line).
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    item = world.items.get(item_id) if item_id is not None else None
    if item is None or item.carrier != mon_id:
        yield [MessageEvent("You don't have that.")]
        return []
    refusal = ok_to_throw(mon)
    if refusal is not None:
        yield [MessageEvent(refusal)]
        return []
    events: List[Event] = []
    events += yield from _throw_obj_gen(world, mon, item, shotlimit, dx, dy, dz, rng)
    # Wave 262: the generator's own accumulated stream is C's order --
    # YIELD it through the pump (run_effects folds only YIELDED batches
    # into its applied stream; a bare `return` list would vanish from
    # the driver's output).  The batches the callee already yielded are
    # skipped: the pump is idempotent for MessageEvents, but the
    # DamageEvents must not apply twice, so the tail yields only what
    # the callee did NOT yield -- the events list carries them all, and
    # the callee flushed its own scratch through _apply_now, so the
    # TAIL is empty by construction: yield nothing extra.
    return events


# ------------------------------------------------------------
# The throw (C: throw_obj, dothrow.c 86-293 -- the single-shot half)
# ------------------------------------------------------------


def _throw_obj_gen(
    world: World,
    mon: Monster,
    item: Item,
    shotlimit: int,
    dx: int,
    dy: int,
    dz: int,
    rng,
) -> Generator[List[Event], List[Event], List[Event]]:
    """C: throw_obj (dothrow.c 86-293): the refusals in C's order, the
    multishot block (C 171-260, in ``_multishot``), the volley / count
    line (C 263-268) and the volley loop (C 271-284) -- the generator
    form (Wave 262): each shot ``yield from``s ``_throwit_gen``, so the
    hit pipeline's damage lands (through the driver's pump) BEFORE the
    next shot's split / projection reads the world.

    C's unsplit_stack restore (288-292) is unreachable: every refusal
    above the split leaves the stack whole, and the direction is
    resolved by the console before the command runs (see dothrow).
    The named skips inside the span are in the module docstring.

    The slot clear is C's order (drop.py's in-pack form) and C's
    whole-object arm only (C 275-279): the setu* writers (the only
    writers) run while the item is still in the pack, BEFORE the line
    and the freeinv -- the split child carries no mask (splitobj's
    owornmask == 0), so a counted throw leaves the parent's slot
    alone.  C's ``remove_worn_item`` clears the three weapon slots;
    the W_ARMOR / W_ACCESSORY item was refused by canletgo above.

    The volley loop's projected-hp abort is the PORT's (decision 13):
    C's loop keeps throwing past a dead target (the remaining missiles
    may hit whatever is behind); the port tracks projected hp -- the
    ``mhitu`` ``hero_hp`` trick -- and stops the moment the target is
    provably dead, through ``endmultishot``.
    """
    # C 104-116: the gold branch -- throw the WHOLE pile through
    # throw_gold (phase H item 2), BEFORE canletgo / the MJOLLNIR /
    # boulder / zero-direction refusals, and BEFORE the split: C's
    # comment says throw_gold unsplit/frees the object itself, so
    # throw_obj's unsplit_stack restore is bypassed.  The quiver
    # exception is load-bearing: quivered gold flies as ordinary
    # ammo (C's `obj != uquiver`), one coin per shot, the volley
    # loop below
    if (
        item.oclass == int(ObjClass.COIN)
        and which_armor(world, mon, W_QUIVER) is not item
    ):
        # Wave 262: the gold events ride the generator's OWN stream --
        # yielded (the driver's pump applies them) and returned with
        # them (the accumulated-stream convention the hand-off
        # documents).  throw_gold is draw-free and emits no
        # DamageEvents -- its state writes are C's own direct writes,
        # the same reduction throwit makes
        gold_events = throw_gold(world, mon, item, dx, dy, dz, rng)
        yield from _apply_now(gold_events)
        return gold_events
    refusal = canletgo(world, mon, item, "throw")
    if refusal is not None:
        yield [MessageEvent(refusal)]
        return []
    # C 117-127: the MJOLLNIR arms (no artifacts: Item.oartifact is
    # accepted and always 0 -- named, not ported); the boulder half of
    # "It's too heavy." is the hero's type question (throws_rocks)
    if item.otyp == int(O.BOULDER) and (
        mon.mdata is None or not throws_rocks(mon.mdata)
    ):
        yield [MessageEvent("It's too heavy.")]
        return []
    # C 133-136: the direction is the command's; a zero triple is the
    # "at yourself" refusal
    if not dx and not dy and not dz:
        yield [MessageEvent("You cannot throw an object at yourself.")]
        return []
    # C 138: the engraving underfoot is wiped (u_wipe_engr(2)) -- the
    # wave-F1 engrave port; can_reach_floor-gated inside
    yield from _apply_now(list(engrave.u_wipe_engr(world, 2, rng)))
    # C 170: the wet towel dries (silent -- C's verbose is FALSE)
    if weapon.is_wet_towel(item):
        weapon.dry_a_towel(item, -1, False)
    # C 171-260: the multishot block (the volley count, in C's order)
    wep = which_armor(world, mon, W_WEP)
    multishot = _multishot(world, mon, item, wep, shotlimit, rng)
    shooting = weapon.ammo_and_launcher(item, wep)
    # C 263-268: the volley / count line, before the loop (C's xname
    # carries no worn tail, so C's order is safe; the PORT's
    # single-shot line below is built after the slot clear, for its
    # tail -- the divergence the module docstring names)
    line: Optional[str] = None
    if multishot > 1 or shotlimit > 0:
        # C 243-248: singular(obj, xname) for a one-missile volley,
        # the plural xname otherwise (C's own singular / plural pick)
        name = item.name if multishot == 1 else makeplural(item.name)
        line = f"You {'shoot' if shooting else 'throw'} {multishot} {name}."
    # C 271-284: the volley loop -- one split per shot, the slot clear
    # on the whole-object arm, freeinv, throwit; the projected-hp
    # abort is the PORT's (decision 13)
    events: List[Event] = []
    obj: Optional[Item] = item
    flyer: Item
    announced = False
    # decision 13's baseline (Wave 262): who was ALIVE before the volley
    # -- the abort fires only on a monster that died THIS shot
    alive_before = {m.id: m.alive for m in world.actors.values()}
    # C 250: wep_mask is the object's worn mask BEFORE the loop (the
    # return-to-hand path reads it to re-equip); C 255: twoweap is
    # re-read per shot.  oldslot (C's `otmp->nobj`, the whole-object
    # arm only) has no pack-order slot writer in the port (C's
    # addinv_before's half, NAMED -- the port's addinv appends).
    wep_mask = item.owornmask
    for shot in range(1, multishot + 1):
        twoweap = you(mon).twoweap
        if obj is not None and obj.quan > 1:
            # C 271-273: one off the stack (the child is free; the
            # parent keeps its letter and the rest)
            flyer = mkobj.splitobj(world, obj, 1)
        else:
            assert obj is not None, "the shotlimit clamp keeps multishot <= quan"
            flyer = obj
            # C 275-279: the slot clear (in-pack form, C's order)
            if flyer.owornmask & W_WEP:
                wield.setuwep(world, mon, None)
            if flyer.owornmask & W_SWAPWEP:
                wield.setuswapwep(world, mon, None)
            if flyer.owornmask & W_QUIVER:
                wield.setuqwep(world, mon, None)
            obj = None
        if not announced:
            if line is None:
                # the PORT's single-shot line (divergence, module
                # docstring): after the slot clear, so it has no
                # "(weapon in hand)" tail
                line = f"You throw the {invent.doname(mon, flyer)}."
            events.append(MessageEvent(line))
            announced = True
        invent.freeinv(world, mon.id, flyer)
        shot_events = yield from _throwit_gen(
            world,
            mon,
            flyer,
            dx,
            dy,
            dz,
            rng,
            shot=shot,
            shots=multishot,
            wep_mask=wep_mask,
            twoweap=twoweap,
        )
        events += shot_events
        # decision 13 (Wave 262 re-grounded): the hit pipeline now
        # applies its damage through the driver's pump, so the ACTUAL
        # hp is the projection -- C's loop would keep throwing past the
        # corpse; the port stops when a NON-HERO monster died THIS SHOT
        # (the pre-shot alive snapshot below is the baseline -- a
        # monster already dead BEFORE the volley, or killed by a later
        # tail, must NOT halt the loop), through endmultishot (the
        # hero's own death is the game-over path, not a volley stop)
        if any(
            not m.alive and not m.is_hero and alive_before.get(m.id, True)
            for m in world.actors.values()
        ):
            events += endmultishot(shot, multishot, shooting)
            break
    # C 285: encumber_msg -- PLAN-INVENT D (§5.14), named
    yield from _apply_now(events)
    return events


# ------------------------------------------------------------
# Throwing gold (C: throw_gold, dothrow.c 2713-2789; phase H
# item 2).  The catch helper lives in core.kick as ghitm
# (dokick.c 294-407), where C's does.
# ------------------------------------------------------------


def _helm_simple_name(helm: Item) -> str:
    """C: helm_simple_name (objnam.c 5547-5562): the headgear word --
    headgear that protects against a falling rock is a "helm", that
    which does not is a "hat" (``!hard_helmet(helmet) ? "hat" :
    "helm"``).  ``worn.hard_helmet`` IS C's hard_helmet."""
    return "helm" if hard_helmet(helm) else "hat"


def throw_gold(
    world: World, mon: Monster, item: Item, dx: int, dy: int, dz: int, rng
) -> List[Event]:
    """C: throw_gold (dothrow.c 2713-2789): throwing a COIN_CLASS pile
    -- the WHOLE pile flies as one object (C's comment: "Throwing gold
    is usually for getting rid of it when a leprechaun approaches, or
    for bribing an oncoming angry monster.  So throw the whole object.").

    C's arms, in C's order:

    - the zero direction (2719-2727): "You cannot throw gold at
      yourself." and, when the item is the last split's parent or
      child, ``unsplitobj`` -- C's comment says the merge-back is
      "essential for gold" (C's own throw_obj has the same shape for
      any object); the refusal is C's ECMD_CANCEL, the house rule
      spends the turn;
    - ``freeinv`` (2728): unconditional -- the gold leaves the pack
      BEFORE the refusals, because every path below lands or gives it
      away;
    - the ``u.uswallow`` arm (2729-2738): a named skip -- nothing
      swallows the hero;
    - ``dz != 0`` (2740-2751): the landing square is the hero's own.
      ``dz < 0`` with a ceiling over the head prints "The gold hits
      the <ceiling>, then falls back on top of your head." and, worn
      helm or no, "Fortunately, you are wearing <hat|helm>!" -- C's
      ``!Is_airlevel && !Underwater && !Is_waterlevel`` gate always
      passes in the port (no air / water levels, never underwater),
      a documented divergence.  ``dz > 0`` prints nothing here; the
      floor line rides the landing below.  Both fall through to it.
    - ``dz == 0`` (2752-2777): ``range = ACURRSTR / 2 - owt / 40`` --
      C has NO ``max(1)`` clamp here (unlike ``throwit``; C's comment:
      "consistent with range for normal objects" -- a spent range
      simply answers the thrower's square).  The first-square probe
      ``!isok || !ZAP_POS || closed_door`` lands the gold on the
      hero's own square with no flight -- C's probe has NO water-wall
      arm, so the port predicate is ``not in_bounds or
      is_obstructed(typ) or closed_door(...)``, NOT
      ``bhit.blocking_terrain`` (which adds WATER / LAVAWALL).  Else
      the flight is ``bhit(dx, dy, range, THROWN_WEAPON)``; C's
      ``if (!obj) return`` (the object gone in flight) is dead in the
      port (the walker never destroys).  A monster hand-off is
      ``ghitm`` (the catch helper, core.kick -- dokick.c 294-407,
      where C's does); the ``ship_object`` arm (2773-2774) is a
      named skip (§5.3; the shop landed in Wave 5's 4a-4d, but
      shk.c's ship_object is still unported).

    The landing (2779-2788): ``flooreffects(..., "fall")`` (the item
    may go), the ``dz > 0`` floor line, ``place_object`` (with the
    rng for its crysknife roll), ``sellobj`` (named skip) and
    ``stackobj`` -- the floor pile absorbs the gold.  ``newsym`` is
    the display's no-op.

    The port prints no single-throw feedback line of its own here:
    the pile's flight answers in the log through C's own lines (the
    miss / catch / landing), and C prints nothing for a bare throw of
    a coin stack either.
    """
    if not dx and not dy and not dz:
        # C 2719-2727: the self-refusal + the split merge-back
        if (
            item.id == world.split_parent or item.id == world.split_child
        ) and item.carrier is not None:
            mkobj.unsplitobj(world, item)
        return [MessageEvent("You cannot throw gold at yourself.")]
    invent.freeinv(world, mon.id, item)  # C 2728
    events: List[Event] = []
    # C 2729-2738: the swallowed arm -- the gold disappears into the
    # swallower (a digester's says "entrails"); C's add_to_minv is the
    # port's addinv (invent.py's docstring: addinv merges on the way in,
    # exactly as C's add_to_minv does)
    if you(mon).uswallow:
        engulfer = _engulfer(world)
        if engulfer is not None:
            swallower = _mon_nam(engulfer)
            if engulfer.mdata is not None and digests(engulfer.mdata):
                swallower = s_suffix(swallower) + " entrails"
            events.append(MessageEvent(f"The gold disappears into {swallower}."))
            invent.addinv(world, engulfer.id, item)
        return events
    landing: Pos
    if dz != 0:
        landing = mon.pos
        if dz < 0:
            # C 2741-2749: the ceiling line -- the air / water level
            # gates always pass in the port (named divergence).  C's
            # line reads the LITERAL "gold" (pline_The("gold hits ...")).
            events.append(
                MessageEvent(
                    "The gold hits the "
                    f"{ceiling(world.map.tile_at(mon.pos).typ)}, then "
                    "falls back on top of your head."
                )
            )
            uarmh = which_armor(world, mon, W_ARMH)
            if uarmh is not None:
                events.append(
                    MessageEvent(
                        f"Fortunately, you are wearing "
                        f"{an(_helm_simple_name(uarmh))}!"
                    )
                )
    else:
        # C 2753-2754: the range from strength and weight -- NO clamp
        range_ = current_ability(mon, "str") // 2 - item.owt // 40
        # C 2756-2762: the first-square probe (NO water-wall arm)
        tx, ty = mon.pos[0] + dx, mon.pos[1] + dy
        if (
            not world.map.in_bounds((tx, ty))
            or is_obstructed(world.map.tile_at((tx, ty)).typ)
            or closed_door(world, (tx, ty))
        ):
            landing = mon.pos
        else:
            # C 2764-2766: the flight; C's `if (!obj) return` (the
            # object gone in flight) is dead -- the walker never
            # destroys
            flight = bhit(world, mon.pos, (dx, dy), range_, BhitType.THROWN_WEAPON)
            if flight.target is not None:
                # C 2769-2771: the gold hand-off.  ghitm's own import
                # is local: kick imports this module at module level
                from .kick import ghitm  # local import: kick -> throw

                caught, catch_events = ghitm(world, flight.target, item, rng)
                events += catch_events
                if caught:
                    # C 2770-2771: caught -- ghitm took the gold (the
                    # item may even be merged away); the caller must
                    # NOT touch it afterwards
                    return events
            # SKIP: dothrow.c 2772-2775 — needs shop-shipobj — the
            # ship_object arm (a landing in a shop's territory)
            landing = flight.pos
    # C 2779-2788: the landing
    if flooreffects(world, item, landing[0], landing[1], "fall"):
        return events  # the item is gone
    if dz > 0:
        # C 2781-2782: the literal "gold" again
        events.append(MessageEvent(f"The gold hits the {surface(world, landing)}."))
    mkobj.place_object(world, item, landing, mon.lev, rng)
    # SKIP: dothrow.c 2784-2785 — needs shop-sellobj — sellobj (the
    # shop landed in Wave 5's 4a-4d; shk.c's sellobj is unported)
    invent.stackobj(world, item)
    # C 2787: newsym -- the display's no-op
    return events


# ------------------------------------------------------------
# The flight (C: throwit, dothrow.c 1510-1905)
# ------------------------------------------------------------


def _throwit_gen(
    world: World,
    mon: Monster,
    item: Item,
    dx: int,
    dy: int,
    dz: int,
    rng,
    shot: int = 0,
    shots: int = 0,
    wep_mask: int = 0,
    twoweap: bool = False,
) -> Generator[List[Event], List[Event], List[Event]]:
    """C: throwit (dothrow.c 1510-1905): the flight -- the generator
    form (Wave 262).  The monster hand-off ``yield from``s
    ``throwit_mon_hit`` (the thitmonst generator), so the hit pipeline's
    damage lands (through the driver's pump) BEFORE the landing / return
    branches read the world -- C's own order (the hero acts, the world
    moves, the missile lands).  Phase B is the
    ``dz == 0`` half (the range from strength and weight, bhit, the
    monster hand-off, the landing); phase E replaced the minimal dz
    landings with C's dispatch (1581-1601: ``toss_up`` / ``hitfloor``);
    phase H item 3 added the throw-and-return branch (1721-1834: the
    ``rn2(100)`` return roll, the catch / miss-return / fail arms, the
    tethered aklys's slip-from-the-hand rules) and the tethered range
    cap (1666-1669).  The named skips inside the span are in the
    module docstring; the ones worth repeating at the call site:

    - the stamina drop (1551-1562) is §5.14's named skip (PLAN-INVENT
      D) -- until then the grip never fails from weight.  The cursed /
      greased slip (1528-1549) landed with phase H item 4, at C's own
      position -- the top of ``throwit``, so a cursed stack volleys
      with a slip roll PER SHOT, as C rolls it;
    - the boomerang branch (1603-1613) is NAMED: its flight is
      ``boomhit``, which is not ported (the AutoReturn macro's
      boomerang arm goes with it -- ``auto_return`` covers the wielded
      aklys only);
    - the levitation recoil (1652-1660) is out with levitation (§5.2
      keeps the range halving WITH the levitation port);
    - the landing is the drop chain's (dropz's shape): flooreffects
      (the registry may eat the item) -> place_object -> stackobj (the
      floor pile absorbs it -- the item's id may be gone when this
      returns).  C's breaktest / breakobj sits before the
      flooreffects (1836-1849) and is phase F's (breaktest / breakmsg
      / breakobj landed).  C also calls
      obj_no_longer_held right here (1864, before a shopkeeper or a
      monster can snatch the missile); the port's place_object makes
      that call itself (mkobj.c 2345), and since the reversion is
      idempotent the one call gives C's answer -- a thrown crysknife
      lands as a worm tooth.

    The in-flight object is a parameter, never a global (decision 4):
    the walker returns the Flight, the caller keeps the item.

    ``shot`` / ``shots`` are C's ``gm.m_shot.i`` / ``.n`` -- the volley
    counter the miss line's ordinal reads (C reads the global;
    §5.12/§5.15 make it a value).  0 / <=1 means "no volley": the
    plain name.

    ``wep_mask`` is C's ``wep_mask`` parameter (dothrow.c 1513: the
    object's worn mask before it left the pack -- the return path reads
    it to re-equip, C 1524 / 1950-1955) and ``twoweap`` C's
    two-weapon mode at the throw (1514, restored at 1740 / 1959-1960).
    """
    # C 1522: the impaired hero (Confusion || Stunned || Blind ||
    # Hallucination || Fumbling); the Stunned / Fumbling terms are
    # named (no such field -- the module docstring's skip list).
    # C 1524 + 1566: the AutoReturn question and the tethered flag.
    # SKIP: dothrow.c 1522-1523 — needs stun — the Stunned / Fumbling terms of impaired
    impaired = is_confused(mon) or is_blind(mon) or is_hallucinating(mon)
    # C 1528-1549 (phase H item 4): the cursed / greased slip.  At
    # C's own position -- the top of throwit, i.e. PER SHOT of a
    # volley (throw_obj's loop calls throwit once per missile) -- and
    # BEFORE the dz dispatch, so a slipped vertical throw (the
    # ``(u.dx || u.dy)`` gate fails) never rolls.  The die is spent
    # only when the item is cursed or greased AND the throw has a
    # horizontal component (C's ``&&`` order short-circuits).  C's
    # u.dx / u.dy / u.dz become the port's locals; the mutated values
    # ride into the range / bhit / dispatch below.
    slip_events: List[Event] = []
    if (item.cursed or item.greased) and (dx or dy):
        if not _rn2(rng, 7):
            wep = which_armor(world, mon, W_WEP)
            slipok = True
            if weapon.ammo_and_launcher(item, wep):
                # C 1531-1532: the misfire arm
                slip_events.append(MessageEvent(f"{_tobjnam(mon, item)} misfires!"))
            elif item.greased or weapon.throwing_weapon(item):
                # C 1534-1538: the slip arm (C's BUG comment about the
                # plural name rides verbatim -- a greased pair of
                # gloves says "slip" for a plural subject in C too)
                slip_events.append(
                    MessageEvent(f"{_tobjnam(mon, item)} slips as you throw it!")
                )
            else:
                # C 1539-1540: cursed but not meant to be thrown --
                # the roll was spent, the throw keeps its direction
                slipok = False
            if slipok:
                dx = _rn2(rng, 3) - 1
                dy = _rn2(rng, 3) - 1
                if not dx and not dy:
                    dz = 1  # C 1545-1546: straight down, at your feet
                # C 1547: the slip impairs the grip -- the flag the
                # return branch (1721+) and the ceiling arm (1582-1589)
                # read below
                impaired = True
    arw = weapon.autoreturn_weapon(item)
    returning = auto_return(item, wep_mask)
    tethered = bool(arw is not None and arw.tethered and (wep_mask & W_WEP) != 0)
    tether_released = False  # C's tether_released_msg dedup (1525)
    if dz != 0:
        # C 1581-1601: the dz dispatch (phase E; no bhit on this axis).
        # The slip's own lines precede it (a slipped (0,0) pair just
        # set dz = 1, so the dispatch sees the new value, as C's does)
        dz_events: List[Event] = list(slip_events)
        yield from _apply_now(dz_events)
        return dz_events + _throwit_dz(
            world,
            mon,
            item,
            dz,
            rng,
            returning=returning,
            tethered=tethered,
            impaired=impaired,
            wep_mask=wep_mask,
            twoweap=twoweap,
        )
    wep = which_armor(world, mon, W_WEP)
    # C 1615-1618: the range from strength (crossbows are independent)
    crossbowing = (
        wep is not None
        and weapon.ammo_and_launcher(item, wep)
        and weapon.weapon_type(wep) == int(Skill.P_CROSSBOW)
    )
    urange = (18 if crossbowing else current_ability(mon, "str")) // 2
    # C 1619-1635: the weight half (the owt stamp of phase 0 is what
    # keeps this a real weight -- the owt == 0 trap of PLAN-THROW.md
    # §6, pinned in tests/test_throw.py)
    divisor = 100 if item.otyp == int(O.HEAVY_IRON_BALL) else 40
    range_ = max(urange - item.owt // divisor, 1)
    events: List[Event] = list(slip_events)  # C 1532 / 1538: the slip's
    # own line prints before the flight resolves
    if weapon.is_ammo(item):
        # C 1637-1650: the launcher half
        if weapon.ammo_and_launcher(item, wep):
            if crossbowing:
                range_ = weapon.BOLT_LIM
            else:
                range_ += 1
        elif item.oclass != int(ObjClass.GEM):
            range_ //= 2
            events.append(
                MessageEvent(
                    "You aren't wielding a "
                    f"{weapon.skill_name(weapon.weapon_type(item))}, so you "
                    f"throw your {weapon.weapon_descr(item)} by hand."
                )
            )
    # C 1662-1671: the range overrides.  The MJOLLNIR arm (1664-1665)
    # is named (no artifacts); the uball trap arms (1670-1671) are
    # named (no ball).  The tethered arm (1666-1669, phase H item 3):
    # the aklys's cord limits the range to isqrt(arw->range) -- 17 for
    # the table's AKLYS_LIM * AKLYS_LIM.
    if item.otyp == int(O.BOULDER):
        range_ = 20
    elif tethered and arw is not None:
        range_ = min(range_, isqrt(arw.range))
    # C 1676-1679: the walk (the shared walker, phase A)
    flight = bhit(world, mon.pos, (dx, dy), range_, BhitType.THROWN_WEAPON)
    if flight.target is not None:
        # C 1703-1706: the monster hand-off -- the thitmonst GENERATOR
        # (Wave 262): its hit pipeline lands through the driver's pump
        # before the landing / return branches read the world.  The
        # generator's RETURN value is its own ``(events, gone)`` pair;
        # the events it accumulated are already applied (it flushed its
        # scratch through _apply_now before every return), so the port
        # keeps the stream for the caller's order and reads `gone` from
        # the pair.
        hit_events, gone = yield from _throwit_mon_hit_gen(
            world, mon, item, flight.target, rng, shot, shots
        )
        events += hit_events
        if gone:
            # C: thitmonst consumed the missile (should_mulch_missile
            # or hmon's own otyp arms) -- throwit_return(TRUE), no
            # landing.  C's `gt.thrownobj = 0` (1879) is the port's
            # delobj inside thitmonst: the id is already out of
            # world.items, so the landing chain must NOT run (its
            # flooreffects panics on a carried / freed item).
            # C 1708-1717: a consumed TETHERED weapon still says its
            # piece ("The tether comes off your arm.") -- unreachable
            # for the aklys (no thitmonst arm consumes a club), kept
            # for C's shape.
            if tethered and not tether_released:
                events.append(MessageEvent("The tether comes off your arm."))
                tether_released = True
            return events
    # C 1718-1720 (Wave 255): the swallowed hero's missile is swallowed
    # (unless it is a returning aklys -- C's `!iflags.returning_missile`
    # gate); swallowit consumed it, the journey ends
    if you(mon).uswallow and not returning:
        swallowit(world, mon, item)
        yield from _apply_now(events)
        return events
    # C 1721-1834 (phase H item 3): the throw-and-return branch.
    # C's `u.uswallow` arms (1793-1796, 1828-1831) are LIVE (Wave 255):
    # the swallowed hero's returning aklys goes down the gullet too;
    # sho_obj_return_to_u (1729) is the plan's no-op (§5.1, no animation).
    if returning:
        if _rn2(rng, 100):  # C 1725: the return journey (99 of 100)
            if not impaired and _rn2(rng, 100):  # C 1731: the catch
                events.append(
                    MessageEvent(f"{_doname2(mon, item)} returns to your hand!")
                )
                # C 1733-1740: into the pack (addinv_before's oldslot
                # half is named), the autoquivered aklys un-readied,
                # then wielded, then the two-weapon mode restored
                back = invent.addinv(world, mon.id, item)
                if back.owornmask & W_QUIVER:
                    wield.setuqwep(world, mon, None)
                wield.setuwep(world, mon, back)
                wield.set_twoweap(world, mon, twoweap)
            else:
                # C 1744-1806: the miss-return -- rn2(2): 0 lands at
                # the feet, 1 hits the arm (dmg + rnd(3), C 1774)
                dmg = _rn2(rng, 2)
                if tethered:
                    # C 1746-1757: "it usually returns to your
                    # inventory, despite impairment" -- the pack half
                    # first, whatever the dmg roll says
                    back = invent.addinv(world, mon.id, item)
                    if back.owornmask & W_QUIVER:
                        wield.setuqwep(world, mon, None)
                if not dmg:
                    if tethered:
                        # C 1762-1764: the tether slips from the hand
                        events.append(
                            MessageEvent(
                                f"Your tethered {item.name} snaps back but "
                                "the tether slips from your arm."
                            )
                        )
                        tether_released = True
                    elif is_blind(mon):
                        # C 1766-1771: the blind arm (no levitation:
                        # "at", not "beneath"); "Something" is C's
                        events.append(MessageEvent("Something lands at your feet."))
                    else:
                        events.append(
                            MessageEvent(
                                f"{_doname2(mon, item)} returns back to you, "
                                "landing at your feet."
                            )
                        )
                else:
                    dmg += _rnd(rng, 3)
                    if tethered:
                        events.append(
                            MessageEvent(
                                f"Your tethered {item.name} returns and hits "
                                "your arm!"
                            )
                        )
                    elif is_blind(mon):
                        events.append(
                            MessageEvent(f"{_doname2(mon, item)} hits your arm!")
                        )
                    else:
                        events.append(
                            MessageEvent(
                                f"{_doname2(mon, item)} flies back toward you, "
                                "hitting your arm!"
                            )
                        )
                    # C 1789: losehp (the artifact_hit arm 1786-1788
                    # is named -- no artifacts; Maybe_Half_Phys is the
                    # module's named skip)
                    # SKIP: dothrow.c 1786-1788 — needs artifacts — the artifact_hit arm
                    # SKIP: dothrow.c 1789 — needs half-damage — Maybe_Half_Phys(dmg)
                    events.append(
                        DamageEvent(
                            target=mon.id,
                            amount=dmg,
                            damage_type=DamageType.MELEE,
                            source=mon.id,
                        )
                    )
                if not tethered:
                    # C 1792-1798: the untethered missile lands at the
                    # hero's feet -- or, swallowed (1793-1796, Wave
                    # 255), down the gullet; the ship_object arm stays
                    # named.  Dead for the aklys today (the boomerang
                    # arm is named out) -- C's shape kept.
                    if you(mon).uswallow:
                        # C 1793-1796 (Wave 255): swallowed -- the
                        # missile goes down the gullet
                        swallowit(world, mon, item)
                        yield from _apply_now(events)
                        return events
                    events += drop.dropy(world, mon, item, rng)
                elif not tether_released:
                    # C 1800-1804: the tether comes off (pline_The)
                    events.append(
                        MessageEvent(f"The {item.name} tether comes off your arm.")
                    )
                    tether_released = True
            # C 1807: throwit_return(TRUE) -- the journey ends here
            yield from _apply_now(events)
            return events
        # C 1809-1833: the fail arm -- the rn2(100) rolled 0
        if tethered:
            if not tether_released:
                events.append(MessageEvent("The tether comes off your arm."))
                tether_released = True
            # C 1817-1824's comment: the weapon is auto-picked up when
            # its square is stepped on (C's how_lost = LOST_THROWN);
            # the port has no how_lost, so it lands on the floor like
            # any missile (the pickup wave's autopickup would read the
            # square, not the flag)
        else:
            events.append(MessageEvent(f"{_doname2(mon, item)} fails to return!"))
        if you(mon).uswallow:
            # C 1828-1831 (Wave 255): the swallowed hero's failed
            # aklys goes down the gullet instead of landing
            swallowit(world, mon, item)
            yield from _apply_now(events)
            return events
        # C 1832: fall through to the landing below
    # C 1836-1849: the landing breakage -- a hard square (!IS_SOFT)
    # that passes breaktest, or any VENOM_CLASS object (C's comment:
    # "venom fails breaktest() but we want to force breakage even when
    # location IS_SOFT()").  C's IS_SOFT is exactly AIR / CLOUD /
    # IS_POOL (rm.h 140); the port's `hitfloor` already pins that set
    # (its own IS_SOFT arm), so the same three reads it.  The tmp_at
    # flash is the no-animation divergence (§5.1); C's cansee in
    # breakmsg is the port's True (no vision model).
    x, y = flight.pos
    typ = world.map.tile_at((x, y)).typ
    soft = typ == TerrainType.AIR or typ == TerrainType.CLOUD or is_pool(typ)
    if (not soft and breaktest(item)) or item.oclass == int(ObjClass.VENOM):
        events += breakmsg(mon, item, True)
        if breakobj(world, mon, item, True, True, rng):
            yield from _apply_now(events)
            return events  # C: throwit_return(TRUE)
    # C 1850-1859: the water / lava splash lines
    events += _splash_lines(world, item, x, y)
    # C 1860-1901: the landing (the drop chain's shape)
    if flooreffects(world, item, x, y, "fall"):
        yield from _apply_now(events)
        return events  # the item is gone (C: throwit_return(TRUE))
    # SKIP: dothrow.c 1865-1873 — needs shop-billing — the shopkeeper-snatch arm
    # C 1874: the landing's snuff_candle (PLAN-LIGHT phase E2) -- before
    # the ship_object arm (named, above) and the place_object landing
    from .apply import snuff_candle as _snuff_candle

    _snuff_ev, _snuffed = _snuff_candle(world, item)
    if _snuffed:
        events += _snuff_ev
    # SKIP: dothrow.c 1875-1878 — needs shop-shipobj — the ship_object arm
    mkobj.place_object(world, item, (x, y), mon.lev, rng)
    invent.stackobj(world, item)  # the floor pile may eat it (the id may go)
    yield from _apply_now(events)
    return events


def _throwit_dz(
    world: World,
    mon: Monster,
    item: Item,
    dz: int,
    rng,
    returning: bool = False,
    tethered: bool = False,
    impaired: bool = False,
    wep_mask: int = 0,
    twoweap: bool = False,
) -> List[Event]:
    """C 1581-1601: the ``u.dz`` dispatch of throwit (phase E; the
    returning-missile arm landed with phase H item 3).

    C's arms, in C's order:

    - ``dz < 0`` with a returning missile (a wielded aklys -- C's
      ``iflags.returning_missile && !impaired``; the boomerang arm is
      named out, no ``boomhit``): "The X hits the ceiling and returns
      to your hand!" -- C's line (1587-1588) through ``ceiling()``
      and ``return_throw_to_inv`` (1589).  The arm runs BEFORE the
      hitsroof draw, so a caught aklys thrown up spends NO ``rn2(5)``
      (the empty-SeqRng tripwire pins it); an impaired hero's aklys
      falls through to C's own ``else if (u.dz < 0)`` toss_up arm;
    - ``dz < 0``: ``toss_up(obj, rn2(5) && !Underwater)`` -- the
      hitsroof draw is C's and is SPENT at this call site (the
      SeqRng suites count it; 4 of 5 times the object hits the roof
      and falls back on the hero's head).  The ``Underwater`` term
      needs no underwater state to read (NAMED SKIP: the port is never
      underwater);
    - ``dz > 0`` with a steed and a potion: ``potionhit`` on the
      steed (the holy-water-vs-cursed-saddle arm, 1592-1596, the
      ``rn2(6)`` gate) -- the steed identity reads through
      ``current_steed``; a miss falls through to C's own else;
    - else: ``hitfloor(obj, TRUE)`` (1598).

    ``throwit_return(TRUE)`` (1600) is folded into the return (the
    plan's decision 4: the value IS the exit).  ``tethered`` is C's
    parameter read by no arm here (the tether's only dz arm is the
    returning one above) -- kept so the call site's shape matches
    C's.
    """
    if dz < 0:
        if returning and not impaired:
            # C 1587-1589: the aklys hits the ceiling and comes back
            events: List[Event] = [
                MessageEvent(
                    f"{_doname2(mon, item)} hits the "
                    f"{ceiling(world.map.tile_at(mon.pos).typ)} "
                    "and returns to your hand!"
                )
            ]
            events += return_throw_to_inv(world, mon, item, wep_mask, twoweap)
            return events
        hitsroof = _rn2(rng, 5) != 0  # C: rn2(5) && !Underwater
        return toss_up(world, mon, item, hitsroof, rng)
    # C 1592-1596: dz > 0 with a steed and a potion, rn2(6): the
    # holy-water-vs-cursed-saddle arm (the steed identity reads
    # through You.usteed)
    from .steed import current_steed

    steed = current_steed(world)
    if (
        dz > 0
        and steed is not None
        and item.oclass == int(ObjClass.POTION)
        and _rn2(rng, 6)
    ):
        return potionhit_events(world, steed, item, POTHIT_HERO_THROW, rng)
    return hitfloor(world, mon, item, True, rng)


def auto_return(item: Item, wep_mask: int) -> bool:
    """C: the ``AutoReturn`` macro (dothrow.c 30-34): is this a
    throw-and-return weapon?  The macro's three arms: the WIELDED
    aklys (``(wep_mask & W_WEP)`` and the otyp), Mjollnir for a
    Valkyrie (NAMED -- no artifacts, no role selection), and the
    boomerang (NAMED -- its flight is ``boomhit``, not ported; C's own
    ARWEP table carries no boomerang row either, the entry is
    commented out).  So the port's answer is the aklys arm alone.
    """
    if (wep_mask & W_WEP) and int(item.otyp) == int(O.AKLYS):
        return True
    return False


def return_throw_to_inv(
    world: World, mon: Monster, item: Item, wep_mask: int, twoweap: bool
) -> List[Event]:
    """C: return_throw_to_inv (dothrow.c 1910-1965): a throw-and-return
    missile coming back into the pack -- re-wield what was wielded
    before the throw, reinstate two-weapon mode.

    C's split-undo half (1919-1934: a boomerang split off a stack goes
    back by ``unsplitobj``) is NAMED: every object that reaches this
    path is an aklys, whose table row has ``merge == 0`` -- a split
    pair can never exist for it, and C's own ``unsplitobj`` would fail
    and fall through to the addinv half anyway.  ``oldslot``
    (``addinv_before``'s pack-order half) is named with it: the port's
    ``addinv`` appends.

    ``encumber_msg`` (1963) is §5.14's named skip (PLAN-INVENT D).
    Pure: no draws (the caller spent them).
    """
    events: List[Event] = []
    back = invent.addinv(world, mon.id, item)  # C 1942: addinv_before
    # C 1946-1948: in case addinv autoquivered it -- an item that came
    # back into a slot it should not keep (wielded before) is un-readied
    if back.owornmask & W_QUIVER and (
        (back.owornmask | wep_mask) & (W_WEP | W_SWAPWEP)
    ):
        wield.setuqwep(world, mon, None)
    # C 1950-1955: the slot re-equip, C's elif chain, each gated on
    # the slot being empty (C's !uwep / !uswapwep / !uquiver)
    if (wep_mask & W_WEP) and which_armor(world, mon, W_WEP) is None:
        wield.setuwep(world, mon, back)
    elif (wep_mask & W_SWAPWEP) and which_armor(world, mon, W_SWAPWEP) is None:
        wield.setuswapwep(world, mon, back)
    elif (wep_mask & W_QUIVER) and which_armor(world, mon, W_QUIVER) is None:
        wield.setuqwep(world, mon, back)
    # C 1959-1960: reinstate the two-weapon mode after a successful
    # catch (the throw ended it when the slot cleared)
    if twoweap and not you(mon).twoweap:
        wield.set_twoweap(world, mon, True)
    return events


# ------------------------------------------------------------
# Up and down (C: toss_up / hitfloor / harmless_missile /
# breaktest / ceiling / surface, dothrow.c 1255-1426 / 605-647 /
# 1219-1248 / 2639-2667, dungeon.c 1724-1799; phase E)
# ------------------------------------------------------------


def _mon_nam(mon: Monster) -> str:
    """C: mon_nam(m) -- "the <name>" (the mthrowu / adarms shape)."""
    return f"the {mon.name}"


def _doname2(mon: Monster, item: Item) -> str:
    """C: ``Doname2(obj)`` -- doname wrapped in ``The()`` (objnam.c
    2263-2269 -> the() 2210-2213): the article is capitalised and a
    leading "the " is not doubled.  The port's ``doname`` carries no
    article yet (PLAN-INVENT phase C is open), so the "The " is the
    port's spelling of C's article -- the same rendering ``tmiss`` /
    ``_hit_line`` already pin."""
    name = invent.doname(mon, item)
    if name.startswith("the "):
        return "The " + name[4:]
    return f"The {name}"


def _tobjnam(mon: Monster, item: Item) -> str:
    """C: ``Tobjnam(obj, verb)`` (objnam.c) -- ``xname`` with the
    article capitalised (C's ``The()`` over the name), the subject of
    the slip / misfire lines (dothrow.c 1532 / 1538, mthrowu.c
    627-628).  Same rendering rule as ``_doname2``: the port's
    ``doname`` carries no article yet (PLAN-INVENT phase C is open),
    so the "The " is the port's spelling of C's article.  The verb
    itself is the caller's -- the two C sites carry it in their own
    line template."""
    name = invent.doname(mon, item)
    if name.startswith("the "):
        return "The " + name[4:]
    return f"The {name}"


def swallowit(world: World, mon: Monster, item: Item) -> None:
    """C: swallowit (dothrow.c 1469-1476): the swallowed hero's missile
    goes down the swallower's gullet.  C's ``mpickobj(u.ustuck, obj)``
    (which clears gt.thrownobj) is the port's ``addinv`` (invent.py:
    addinv merges on the way in exactly as add_to_minv does).  C's
    ``throwit_return`` halves are the caller's -- every C caller
    ``return`` right after, and the port's callers end the throw the
    same way.  The ``obj != uball`` gate is dead in the port (no ball &
    chain; ``You.uball`` is not live here)."""
    ustuck = you(mon).ustuck
    if ustuck is not None:
        invent.addinv(world, ustuck, item)


def hitfloor(
    world: World, mon: Monster, item: Item, verbosely: bool, rng
) -> List[Event]:
    """C: hitfloor (dothrow.c 605-647): the object hits the floor at
    the hero's feet -- the landing half of ``dz > 0`` (and of the
    falls-back arms of ``toss_up``, which call it with
    ``verbosely == False``).

    C's arms, in C's order:

    - ``IS_SOFT`` (AIR / CLOUD / IS_POOL) or in water or swallowed:
      ``dropy(obj)`` with NO line (C 610-613).  The port reads the
      tile's terrain for the IS_SOFT half and ``u.uswallow`` for the
      swallow half (Wave 255); ``u.uinwater`` stays a NAMED skip (no
      underwater);
    - ``IS_ALTAR``: ``doaltarobj(obj)`` (614-615) -- NAMED skip
      (PLAN-SPECIAL-ROOMS: no altar offerings); C falls through to the
      drop below either way, so the port simply skips the call;
    - ``verbosely``: the "%s %s the %s." line (616-640) --
      ``Doname2(obj)`` + ``otense(obj, verb)`` + ``surface(ux, uy)`.
      The port's flyer is always ``quan == 1`` (C's own note at 1263),
      so ``otense`` is always singular ("hits" / "strikes" for a
      wand of striking, C 617) and is spelled out, not ported; the
      seen-trap adjust (623-638) reads ``Trap.seen`` (C's ``tseen``):
      TRAPDOOR -> "trap door", PIT / SPIKED_PIT -> "edge of the pit";
      C's HOLE arm ("edge of the hole") is NAMED -- the port's
      ``TrapType`` has no HOLE member;
    - ``hero_breaks`` (642-643): the breaktest / breakmsg / breakobj
      breakage (C returns WITHOUT the dropz when it broke);
    - ``ship_object`` (644-645):
      SKIP: dothrow.c 644-645 — needs shop-shipobj — ship_object;
    - ``dropz(obj, TRUE)`` (646): the landing -- ``core.drop.dropz``
      already IS C's chain (clear the slots offpack, flooreffects,
      place_object, stackobj).
    """
    pos = mon.pos
    typ = world.map.tile_at(pos).typ
    # C 610-613: IS_SOFT or in water or swallowed -- the object lands
    # silently (dropy) (the uinwater term is the named skip)
    if (
        typ == TerrainType.AIR
        or typ == TerrainType.CLOUD
        or is_pool(typ)
        or you(mon).uswallow
    ):
        return drop.dropy(world, mon, item, rng)
    events: List[Event] = []
    if typ == TerrainType.ALTAR:
        # SKIP: dothrow.c 614-615 — needs altars — doaltarobj(obj)
        pass  # C: doaltarobj(obj) -- NAMED skip (PLAN-SPECIAL-ROOMS)
    elif verbosely:
        # C 616-640: the verbose line; otense is singular (quan == 1)
        verb = "strikes" if item.otyp == int(O.WAN_STRIKING) else "hits"
        surf = surface(world, pos)
        # C 623-638: the seen-trap adjust (HOLE named -- no member)
        for trap in world.traps.values():
            if trap.pos == pos and trap.lev == mon.lev and trap.seen:
                if trap.trap_type == TrapType.TRAPDOOR:
                    surf = "trap door"
                elif trap.trap_type in (TrapType.PIT, TrapType.SPIKED_PIT):
                    surf = "edge of the pit"
                break
        events.append(MessageEvent(f"{_doname2(mon, item)} {verb} the {surf}."))
    # C 642-645: hero_breaks (642-643, phase F: BRK_FROM_INV, so the
    # shatter line is the in-view one and the item may be destroyed --
    # C returns WITHOUT the dropz when it broke), then ship_object
    # (644-645: SKIP — needs shop-shipobj)
    if hero_breaks(world, mon, item, pos[0], pos[1], True, rng):
        return events
    return events + drop.dropz(world, mon, item, rng)


def toss_up(world: World, mon: Monster, item: Item, hitsroof: bool, rng) -> List[Event]:
    """C: toss_up (dothrow.c 1255-1426): the hero tosses the object
    upwards; ``hitsroof`` is C's ``rn2(5) && !Underwater`` argument
    (the caller spent the draw -- 4 times in 5 the object hits the
    roof and falls back on the hero's head).

    C's ``has_ceiling(&u.uz)`` gate (1265) needs a per-level ceiling
    concept the port does not have (every level answers "has one" --
    a documented divergence), so the action is C's "hits" / "almost
    hits" and never "flies up into".

    The hitsroof+breaktest branch BEFORE the main line (1268-1279:
    "X hits the ceiling." + ``breakmsg`` + ``breakobj``) is C's: the
    object breaks on the roof (phase F) and is gone -- C returns FALSE
    and the caller's throwit_return cleans up.  C's comment (1271-1272)
    is the crackable armour's: breaktest says yes, breakobj usually
    says no (the erosion counter), so the FALSE branch lands it intact
    with hitfloor(False) -- ported.

    The main line (1284-1285) is C's: "%s %s the %s, then falls back
    on top of your %s." (``body_part(HEAD)`` is "head").

    The arms after the line, in C's order:

    - POTION_CLASS: ``potionhit`` (1289-1290) -- the potion's contents
      apply (the crash line + the hero switch); ``potionhit`` consumes
      the bottle (its ``obfree``), so no ``hitfloor`` landing follows.
    - ``breaktest`` (1291-1336): ``breakmsg`` + ``breakobj`` (phase F)
      then C's otyp switch -- the EGG / CREAM_PIE / BLINDING_VENOM
      "You've got it all over your face!" line; the pie / venom blindinc
      (1294-1299: ``can_blnd`` -> ``rnd(25)`` -> ``make_blinded``)
      rides the StatusEvent ("blind", the choke point's effect); the
      petrifier egg arm (1306-1314) is NAMED (no petrification, no
      corpsenm eggs); when the object is gone (C 1332-1333) the
      function returns without the landing, else ``hitfloor(obj,
      False)`` (1335);
    - ``harmless_missile`` (1337-1340): "It doesn't hurt." then
      ``hitfloor(obj, False)`` -- ported whole (it is pure);
    - the damage arm (1341-1424): ``dmgval`` against the hero's
      ``PerMonst`` row, the weight-based fallback for a non-weapon
      (``(owt + WT_TO_DMG - 1) / WT_TO_DMG``, clamped, ``rnd``,
      cap 6), the ``hard_helmet`` cap and its "Fortunately" line,
      then ``hitfloor(obj, TRUE)`` and ``losehp`` IN C'S ORDER
      (1420 before 1423).  The artifact (1351-1354), PM_SHADE
      (1367-1368), blessed (1369-1370) and silver-sears (1371-1372,
      1415-1416) arms are NAMED skips (no artifacts, no shade, the
      hero is human -- ``hates_blessings`` / ``hates_silver`` never
      fire); ``udaminc`` (1376-1379) and ``Maybe_Half_Phys`` (1380)
      are named too (no increase-damage rings, no half-phys); the
      petrifier arm (1401-1414) is named (no petrification); the
      ``stone_missile && passes_rocks`` "harmless" arm (1346-1347,
      1384-1392, 1417-1418) is named (no rock-passing hero), so the
      helmet verdict reduces to C's ``less_damage`` branch.  C's
      ``helm_simple_name`` reads the worn item's name here.

    The ``losehp`` rides a ``DamageEvent`` (the producer pattern);
    death rides ``apply_damage``'s DeathEvent.  C's
    ``monster_yields`` is NOT in this span (it belongs to the
    boomerang path's ``boomhit``, phase H).
    """
    assert mon.mdata is not None, "toss_up: the hero has no PerMonst row"
    action = "hits" if hitsroof else "almost hits"
    name = _doname2(mon, item)
    ceil = ceiling(world.map.tile_at(mon.pos).typ)
    # C 1267-1279: the hitsroof + breaktest branch -- the object breaks
    # on the roof and is gone; the crackable armour usually survives
    # the crack (breakobj's erosion counter), so hitfloor(False) lands
    # it (C's own FALSE branch, 1273-1277)
    if hitsroof and breaktest(item):
        roof: List[Event] = [MessageEvent(f"{name} hits the {ceil}.")]
        roof += breakmsg(mon, item, True)
        if breakobj(world, mon, item, True, True, rng):
            return roof  # C 1278: return FALSE -- the object is gone
        # C 1273-1277: the crackable armour usually survives -- land
        # it.  C's own hitfloor tail would run hero_breaks AGAIN on
        # the same object (a second crack); C lives with it (the
        # comment at 1271-1272 is exactly about this), so the port
        # does too -- the FALSE branch calls hitfloor, whose tail is
        # hero_breaks(BRK_FROM_INV).
        return roof + hitfloor(world, mon, item, False, rng)
    events: List[Event] = [
        MessageEvent(
            f"{name} {action} the {ceil}, then falls back on top of " "your head."
        )
    ]
    if item.oclass == int(ObjClass.POTION):
        # C 1289-1290: potionhit(&gy.youmonst, obj, POTHIT_HERO_THROW)
        # -- the potion is consumed by potionhit (its obfree), so no
        # hitfloor landing follows (C returns from toss_up directly)
        return events + potionhit_events(world, mon, item, POTHIT_HERO_THROW, rng)
    if breaktest(item):
        # C 1291-1336: breakmsg + breakobj, then C's otyp switch -- the
        # "all over your face" line for the egg / pie / blinding venom;
        # the blindinc draw (1294-1299) is spent BEFORE the break (C's
        # comment: "need to check for blindness result prior to
        # destroying obj") and rides the StatusEvent; the petrifier egg
        # arm (1306-1314) is named (no petrification, no corpsenm)
        events += breakmsg(mon, item, True)
        blindinc = 0
        if item.otyp in (int(O.CREAM_PIE), int(O.BLINDING_VENOM)):
            # C's can_blnd(&youmonst, &youmonst, AT_WEAP, obj) reduces
            # to the hero's row (no resistance read yet: can_blnd's
            # half that reads props / the resistances is the props
            # wave's); the rnd(25) draw stays at C's call site
            blindinc = _rnd(rng, 25)
        gone = not breakobj(world, mon, item, True, True, rng)
        otyp = item.otyp
        if otyp in (int(O.EGG), int(O.CREAM_PIE), int(O.BLINDING_VENOM)):
            events.append(MessageEvent("You've got it all over your face!"))
            if blindinc:
                # C 1320-1327: the venom's own line + make_blinded
                if otyp == int(O.BLINDING_VENOM):
                    events.append(MessageEvent("It blinds you!"))
                events.append(
                    StatusEvent(target=mon.id, effect="blind", duration=blindinc)
                )
        if gone:
            # C 1332-1333: the object is gone, no landing
            return events
        return events + hitfloor(world, mon, item, False, rng)
    if harmless_missile(item):
        events.append(MessageEvent("It doesn't hurt."))
        return events + hitfloor(world, mon, item, False, rng)
    # C 1341-1424: the damage arm
    dmg = weapon.dmgval(item, mon.mdata, _RngLike(rng))
    if dmg == 0:
        # C 1356-1373: probably not a weapon -- base on weight
        # (WT_TO_DMG is 100, weight.h); the shade / blessed / silver
        # arms inside are named skips
        dmg = (item.owt + 99) // 100
        dmg = 1 if dmg <= 1 else _rnd(rng, dmg)
        if dmg > 6:
            dmg = 6
    uarmh = which_armor(world, mon, W_ARMH)
    # C 1344-1345: the is_silver / Hate_silver term is named (the hero
    # is human -- no silver-hatred reads here)
    less_damage = hard_helmet(uarmh)
    if dmg > 1 and less_damage:
        dmg = 1
    # C 1376-1380: u.udaminc and Maybe_Half_Phys -- named skips
    if uarmh is not None:
        # C 1382-1397: the helmet verdict (the petrifier arm named --
        # no petrification; the "harmless" stone-missile arm named --
        # no rock-passing hero; helm_simple_name reads the name)
        if less_damage and dmg < mon.hp:
            events.append(MessageEvent("Fortunately, you are wearing a hard helmet."))
        else:
            events.append(MessageEvent(f"Your {uarmh.name} does not protect you."))
    # C 1420-1423: hitfloor FIRST, then losehp -- C's own order
    events += hitfloor(world, mon, item, True, rng)
    if dmg > 0:
        events.append(
            DamageEvent(
                target=mon.id,
                amount=dmg,
                damage_type=DamageType.MELEE,
                source="falling object",
            )
        )
    return events


#: C: harmless_missile's food / tool list (dothrow.c 1225-1239)
_HARMLESS_OTYPS = frozenset(
    {
        int(O.SLING),
        int(O.EUCALYPTUS_LEAF),
        int(O.KELP_FROND),
        int(O.SPRIG_OF_WOLFSBANE),
        int(O.FORTUNE_COOKIE),
        int(O.PANCAKE),
        int(O.RUBBER_HOSE),
        int(O.BAG_OF_TRICKS),
        int(O.SACK),
        int(O.OILSKIN_SACK),
        int(O.BAG_OF_HOLDING),
    }
)


def harmless_missile(item: Item) -> bool:
    """C: harmless_missile (dothrow.c 1219-1248): "this object cannot
    hurt anything when it lands" -- toss_up's no-damage arm.

    The arms, in C's order: the arbitrary food / tool list (the sling,
    the eucalyptus leaf, the kelp frond, the wolfsbane sprig, the
    fortune cookie, the pancake -- always True); the rubber hose and
    the bag of tricks (``spe < 1``); the sack, the oilskin sack and
    the bag of holding (``!Has_contents`` -- the port reads
    ``Item.contents``); then the scroll class and the CLOTH material
    (1241-1244).  Everything else is False.
    """
    otyp = int(item.otyp)
    if otyp in _HARMLESS_OTYPS:
        if otyp in (int(O.RUBBER_HOSE), int(O.BAG_OF_TRICKS)):
            return item.spe < 1
        if otyp in (int(O.SACK), int(O.OILSKIN_SACK), int(O.BAG_OF_HOLDING)):
            return not item.contents
        return True
    if item.oclass == int(ObjClass.SCROLL):
        return True
    return OBJECTS[otyp].material == Material.CLOTH


# ------------------------------------------------------------
# Breakage (C: breakobj / breakmsg / hero_breaks / breaks /
# should_mulch_missile, dothrow.c 2537-2711 / 2474-2512 /
# 2031-2058; phase F)
# ------------------------------------------------------------


# The C break-effect helpers return (events, gone): `gone` is C's
# "the object is consumed HERE" (the potion's fatal potionhit); False
# means breakobj's own delobj does the destroying.
BreakEffect = Callable[[World, Monster, Item], Tuple[List[Event], bool]]


def _break_effect_key(item: Item) -> int:
    """C's registry key: ``obj->oclass == POTION_CLASS ? POT_WATER :
    obj->otyp`` (breakobj 2551, breaktest 2655, breakmsg 2678)."""
    if item.oclass == int(ObjClass.POTION):
        return int(O.POT_WATER)
    return int(item.otyp)


def _break_mirror(world: World, mon: Monster, item: Item) -> Tuple[List[Event], bool]:
    """C 2552-2555: breaking the mirror is bad luck when the hero
    caused it -- NAMED SKIP: the port has no luck property (the
    change_luck(-2) call has no state to write; cf. §5 and the luck
    skip in thitmonst's to-hit)."""
    return [], False


def _break_potion(world: World, mon: Monster, item: Item) -> Tuple[List[Event], bool]:
    """C 2556-2579: every potion -- C marks the obj in_use, explodes a
    LIT oil (2558-2559: explode_oil, the explode.c wave -- the Item has
    no lamplit field, so the arm is unreachable), and otherwise
    breathes the contents when the square is next to the hero
    (2560-2577: the peculiar-odor line, then potionbreathe).

    The port applies no contents (PLAN-THROW.md §5.6 -- `potionhit` /
    `potionbreathe` belong to the potion wave), so the effect is a
    NAMED skip and the object is simply destroyed by the caller's
    delobj.  The lit-oil branch is NAMED with its C span above."""
    return [], False


def _break_camera(
    world: World, mon: Monster, item: Item
) -> Tuple[List[Event], bool]:  # pragma: no cover - never reached
    """C 2580-2581: release_camera_demon -- apply.c's wave (§5.6)."""
    raise NotImplementedError("phase F: the camera demon is apply.c's")


def _break_egg(world: World, mon: Monster, item: Item) -> Tuple[List[Event], bool]:
    """C 2583-2589: the egg -- C's bad-luck line for breaking a
    monster egg (``change_luck(-min(quan, 5))``) is a NAMED skip (no
    luck property), and the PM_PYROLISK explosion arm (2587-2588) is
    the explode.c wave -- the port's eggs carry no corpsenm, so the
    arm cannot fire."""
    return [], False


def _break_boulder_statue(
    world: World, mon: Monster, item: Item
) -> Tuple[List[Event], bool]:
    """C 2590-2595: the boulder / statue -- "caller will handle object
    disposition; we're just doing the shop theft handling" (C 2592:
    fracture = TRUE, so no delobj here; the shop arm, 2600-2626, is
    §5.3)."""
    return [], False


#: C: breakobj's effect switch (2551-2598), as a registry -- the
#: FLOOR_EFFECTS pattern (PLAN-DROP decision 7).  The key is C's
#: ``obj->oclass == POTION_CLASS ? POT_WATER : obj->otyp``; an entry is
#: ``(handler, fracture)``, and C's ``delobj`` runs for every entry
#: whose ``fracture`` is False (C 2627-2628).  The handler's ``gone``
#: is C's early ``return 1`` (the fatal ``potionhit``).
BREAK_EFFECTS: Dict[int, Tuple[BreakEffect, bool]] = {
    int(O.MIRROR): (_break_mirror, False),
    int(O.POT_WATER): (_break_potion, False),  # really, all potions
    int(O.EXPENSIVE_CAMERA): (_break_camera, False),
    int(O.EGG): (_break_egg, False),
    int(O.BOULDER): (_break_boulder_statue, True),
    int(O.STATUE): (_break_boulder_statue, True),
    # NAMED entries for the arms that need machinery the port does not
    # have (each names its C and its owning wave):
    #   POT_OIL lit (2558-2559): explode_oil -- the explode.c wave
    #     (§5.2); the Item has no lamplit field yet, so the arm is
    #     unreachable as well as unported.
    #   PM_PYROLISK egg (2587-2588): explode(x, y, -11, d(3,6), ...) --
    #     the explode.c wave.
    #   the camera's release_camera_demon (2580-2581): apply.c (§5.6).
}

#: C: breakmsg's switch (2669-2711), same registry pattern: the line
#: template for the "shatter" arms (the ``None`` entries are C's
#: whole-line arms -- "Splat!" / "Splash!" / the in-view-only pie).
#: C's default arm is the "glass or crystal wand" line ("into a
#: thousand pieces"); C's ``impossible()`` for a non-wand default is
#: named -- the port's breakable set never reaches it.
BREAK_MESSAGES: Dict[int, Optional[str]] = {
    int(O.LENSES): " into a thousand pieces",
    int(O.MIRROR): " into a thousand pieces",
    int(O.CRYSTAL_BALL): " into a thousand pieces",
    int(O.EXPENSIVE_CAMERA): " into a thousand pieces",
    int(O.POT_WATER): "",  # really, all potions
    int(O.EGG): None,  # "Splat!"
    int(O.MELON): None,  # "Splat!"
    int(O.CREAM_PIE): "__PIE__",  # "What a mess!" (in-view only)
    int(O.ACID_VENOM): None,  # "Splash!"
    int(O.BLINDING_VENOM): None,  # "Splash!"
}


def breakmsg(mon: Monster, item: Item, in_view: bool) -> List[MessageEvent]:
    """C: breakmsg (dothrow.c 2669-2711): the break line.

    The crackable armour returns silently (2674-2675: breakobj's
    erode_obj delivers its own message).  Otherwise the registry:
    the "into a thousand pieces" arms (the lenses / mirror / crystal
    ball / camera), the potions ("shatter(s)" -- C's
    ``(obj->quan == 1L) ? "s" : ""``), the egg / melon "Splat!", the
    cream pie's "What a mess!" (in-view only, 2702-2704) and the two
    venoms' "Splash!".

    The unseen half (2692-2693) is C's "You_hear(\"%s shatter!\",
    something)" -- NAMED SKIP: the port has no vision model to gate
    `in_view` on (callers pass True, C's ``!Blind``).  C's
    ``Doname2`` is ``_doname2``; C's default ``impossible()`` for a
    non-wand is named (the port's breakable set never reaches it)."""
    if is_crackable(item):
        return []
    key = _break_effect_key(item)
    entry = BREAK_MESSAGES.get(key)
    if entry is None and key not in BREAK_MESSAGES:
        return []  # C's default: no line (the impossible arm is named)
    if entry == "__PIE__":
        return [MessageEvent("What a mess!")] if in_view else []
    if entry is None:
        # EGG / MELON -> "Splat!", the venoms -> "Splash!"
        line = "Splat!" if key in (int(O.EGG), int(O.MELON)) else "Splash!"
        return [MessageEvent(line)]
    if key == int(O.POT_WATER):
        # C 2691-2697: the shatter line -- Doname2, quan's plural "s",
        # and no "pieces" tail for the potions
        plural = "" if item.quan == 1 else "s"
        return [MessageEvent(f"{_doname2(mon, item)} shatter{plural}!")]
    return [MessageEvent(f"{_doname2(mon, item)} shatter{entry}!")]


def breakobj(
    world: World,
    mon: Monster,
    item: Item,
    hero_caused: bool,
    from_invent: bool,
    rng=None,
) -> bool:
    """C: breakobj (dothrow.c 2537-2632): the break itself.  The
    return is C's int: True when the object went away (delobj ran, or
    a handler consumed it on the spot), False when it survived (the
    crackable armour below the MAX_ERODE crack).

    C's arms, in C's order:

    - the crackable armour (2547-2549): ``erode_obj(ERODE_CRACK,
      EF_DESTROY | EF_VERBOSE)`` -- the already-ported machinery
      (crystal plate mail and the helm of brilliance crack up to
      MAX_ERODE times before they shatter); the return is C's
      ``== ER_DESTROYED``.  C passes ``armor_simple_name`` as the
      message name; the port passes None and erode_obj reads
      ``item.name``;
    - the registry (2551-2598): ``BREAK_EFFECTS`` -- the mirror (the
      luck arm named: no luck property), every potion (the
      lit-oil / potionbreathe arms named, §5.6), the camera
      (apply.c), the egg (the pyrolisk explode named), the boulder /
      statue (fracture: no delobj -- the caller handles
      disposition);
    - the shop arm (2600-2626): NAMED skip (§5.3 — the shop landed in
      Wave 5's 4a-4d; shk.c's pay_for_damage / sellobj are unported);
    - ``delobj`` for every non-fracture entry (2627-2628) --
      ``invent.delobj``, the single deletion point;
    - the pyrolisk ``explode`` (2629-2630): the explode.c wave.

    C's ``in_use`` marker (2557) has no pyhack counterpart (no
    longjmp out of a fatal potion effect).  C's ``from_invent`` /
    ``hero_caused`` parameters ride for the registry's luck arms (the
    named skips); nothing else reads them today.
    """
    # C 2547-2549: the crackable armour -- erode_obj says so (and
    # delivers its own messages under EF_VERBOSE)
    if is_crackable(item):
        # C 2548-2549: the return is `== ER_DESTROYED`; erode_obj
        # delivers the crack / shatter messages itself (EF_VERBOSE),
        # and C passes armor_simple_name -- the port reads item.name
        # through erode_obj's None.  C's blessed-resistance draw inside
        # erode_obj (its ``!rnl(4)``) needs a C-shaped rng; the port's
        # call sites hand over the randint stream, so it rides the
        # _RngLike adapter (the module's own; the demo's
        # random.Random has no rnl/rn2 methods -- cf. detect._rnl).
        events, code = erode_obj(
            world, item, None, ERODE_CRACK, EF_DESTROY | EF_VERBOSE, _RngLike(rng)
        )
        return code == ER_DESTROYED
    # SKIP: dothrow.c 2600-2626 — needs shop-billing — the breakobj shop arm
    entry = BREAK_EFFECTS.get(_break_effect_key(item))
    if entry is None:
        return True  # C: no switch arm -- delobj below still runs
    handler, fracture = entry
    _events, gone = handler(world, mon, item)
    if gone:
        return True  # C's early `return 1` (the fatal potion arm)
    if not fracture:
        invent.delobj(world, item.id)  # C 2628: delobj(obj)
    return True


def hero_breaks(
    world: World,
    mon: Monster,
    item: Item,
    x: int,
    y: int,
    from_invent: bool,
    rng=None,
) -> bool:
    """C: hero_breaks (dothrow.c 2474-2494): break the object at
    (x, y) if it is going to break; True when it broke.

    C's ``BRK_KNOWN_OUTCOME`` / ``BRK_FROM_INV`` flags reduce to the
    port's two call shapes (the callers here already ran ``breaktest``
    where C's flag would have): the ``!brk`` default IS
    ``breaktest``, so the flagless callers agree.  C's ``in_view``
    half (``Blind ? FALSE : (from_invent || cansee(x, y))``) reduces
    to C's ``from_invent`` term -- the port has no Blind / cansee
    model (NAMED skip, as in ``breakmsg``).
    """
    # SKIP: dothrow.c 2483 — needs vision — the in_view Blind / cansee half
    if not breaktest(item):
        return False
    breakmsg(mon, item, from_invent)
    breakobj(world, mon, item, True, from_invent, rng)
    return True


def breaks(world: World, mon: Monster, item: Item, x: int, y: int, rng=None) -> bool:
    """C: breaks (dothrow.c 2501-2512): the caller-side wrapper -- the
    object breaks for a reason other than the hero doing something to
    it (C's ``hero_caused`` FALSE, ``from_invent`` FALSE).

    C's ``in_view = Blind ? FALSE : cansee(x, y)`` is NAMED (no
    vision model): the port passes ``from_invent == False`` through
    ``hero_breaks``' reduced in_view, so the shatter line is the
    in-view one -- same rendering as the other ``in_view`` named
    skips."""
    return hero_breaks(world, mon, item, x, y, False, rng)


def should_mulch_missile(world: World, item: Optional[Item], rng) -> bool:
    """C: should_mulch_missile (dothrow.c 2031-2058): whether a HIT
    missile is used up (thitmonst's 2278-2283: obfree, then return 1
    so the caller does not place it).

    Only ammo (excluding magic stones) or hand missiles break; the
    boomerang and every ``oc_magic`` row never do (C 2038-2041).
    The chance is C's: ``3 + greatest_erosion(obj) - obj->spe``,
    ``rn2(chance)`` above 1 else ``!rn2(4)`` (2046-2047).

    The blessed rescue (2048-2049) is C's ``svc.context.mon_moving``
    half named -- the port's hero never throws while the dungeon
    moves, so the draw is ``rnl(4)`` at the port's luckless hero: one
    ``rn2(4)`` through the ``randint`` adapter (the demo's
    ``random.Random`` has no ``rnl``; cf. ``detect._rnl``).

    The flint / hard-gem rescue (2051-2055) spends C's ``rn2(2)`` at
    its own call site (the SeqRng suites count it).
    """
    if item is None:
        return False
    if not (weapon.is_ammo(item) or weapon.is_missile(item)):
        return False
    if item.otyp == int(O.BOOMERANG) or OBJECTS[int(item.otyp)].magic:
        return False
    chance = 3 + weapon.greatest_erosion(item) - item.spe
    broken = _rn2(rng, chance) != 0 if chance > 1 else _rn2(rng, 4) == 0
    # SKIP: dothrow.c 2048 — needs mon-moving — the svc.context.mon_moving blessed half (the port's rnl is one rn2(4))
    if item.blessed and _rn2(rng, 4) == 0:
        broken = False
    row = OBJECTS[int(item.otyp)]
    if (int(item.oclass) == int(ObjClass.GEM) and row.tough) or int(item.otyp) == int(
        O.FLINT
    ):
        if _rn2(rng, 2) == 0:
            broken = False
    return broken


def _splash_lines(world: World, item: Item, x: int, y: int) -> List[MessageEvent]:
    """C 1850-1859 (throwit's landing tail): the water / lava splash.
    The ``!Deaf && !Underwater`` gate is NAMED (no deafness, never
    underwater); the flammable half reads ``worn.is_flammable`` (C's
    ``is_flammable(obj)``).

    C's threshold is ``weight(obj) > WT_SPLASH_THRESHOLD`` and
    ``WT_SPLASH_THRESHOLD = 9`` (weight.h 11) -- the weight is in
    TENTHS of a pound, so the port reads ``item.owt > 9`` (the stamped
    owt of phase 0 is C's ``obj->owt = weight(obj)``)."""
    # SKIP: dothrow.c 1850 — needs deafness — the !Deaf && !Underwater gate
    typ = world.map.tile_at((x, y)).typ
    if is_pool(typ) or (is_lava(typ) and not is_flammable(item)):
        return [MessageEvent("Splash!" if item.owt > 9 else "Plop!")]
    return []


def breaktest(item: Item) -> bool:
    """C: breaktest (dothrow.c 2639-2667): will this object break when
    it hits hard something at speed?  The gate ``toss_up`` and
    ``hero_breaks`` read; ``breakobj`` / ``breakmsg`` / the
    ``BREAK_EFFECTS`` registry are the phase-F companions below
    (PLAN-THROW.md §4 phase F).

    C's first two checks reduce: ``obj_resists`` is the artifact
    escape (no artifacts -- NAMED skip), and the glass-armour
    ``nonbreakchance`` term only feeds it.  What is left is C's own:
    glass material outside the gem class (2652-2654), and the otyp
    switch -- every potion (C's ``POT_WATER`` stand-in for
    POTION_CLASS), the camera, the egg, the cream pie, the melon and
    both venoms (2655-2663).
    """
    # SKIP: dothrow.c 2642-2651 — needs artifacts — the obj_resists / nonbreakchance gate
    otyp = int(item.otyp)
    if OBJECTS[otyp].material == Material.GLASS and item.oclass != int(ObjClass.GEM):
        return True
    if item.oclass == int(ObjClass.POTION):
        otyp = int(O.POT_WATER)  # C: "really, all potions"
    return otyp in (
        int(O.EXPENSIVE_CAMERA),
        int(O.POT_WATER),
        int(O.EGG),
        int(O.CREAM_PIE),
        int(O.MELON),
        int(O.ACID_VENOM),
        int(O.BLINDING_VENOM),
    )


def ceiling(typ: TerrainType) -> str:
    """C: ceiling (src/dungeon.c 1724-1758), reduced to the port's
    terrain set: AIR -> "sky"; a room square, a wall, a door or a
    secret door -> "ceiling"; everything else (corridors, pools, ice,
    lava, furniture) -> "rock cavern".

    The vault / temple / shop / water / fire / quest level arms and
    the ``Underwater`` arm are NAMED skips -- the port has no special
    levels and is never underwater.
    """
    if typ == TerrainType.AIR:
        return "sky"
    if is_room(typ) or is_wall(typ) or is_door(typ) or typ == TerrainType.SDOOR:
        return "ceiling"
    return "rock cavern"


def surface(world: World, pos: Pos) -> str:
    """C: surface (src/dungeon.c 1760-1799), reduced: hitfloor's
    verbose line reads it.  The arms, in C's order: the swallowed-hero
    maw arm (1766-1770 -- LIVE, Wave 257: ``u_at(x, y) && u.uswallow &&
    is_animal(u.ustuck->data)`` -> "maw" (digests) / "husk" (enfolds) /
    "nonesuch" (C's can't-happen fall-through); the port reads the hero's
    ``ustuck`` through ``you(...)``), air / cloud (1771-1773 -- the
    water-level "air bubble" arm named), pool -> "water" (the
    ``Underwater`` "bottom" arm named), ice, lava, the lowered
    drawbridge ("bridge"), altar, grave ("headstone"), fountain, stairs
    (C's ``On_stairs``), wall / secret door, door ("doorway"), room
    ("floor"), and "ground" for the rest (corridors -- the earth-level
    arm is named, no earth levels).
    """
    # C 1766-1770: the swallowed-hero arm (u_at(x, y): the square IS
    # the hero's -- the port's pos is the square under test)
    hero = world.hero
    if pos == hero.pos and you(hero).uswallow:
        ustuck = you(hero).ustuck
        engulfer = world.actors.get(ustuck) if ustuck is not None else None
        mdat = engulfer.mdata if engulfer is not None else None
        if mdat is not None and is_animal(mdat):
            if digests(mdat):
                return "maw"
            if enfolds(mdat):
                return "husk"
            return "nonesuch"  # C's can't-happen fall-through
    typ = world.map.tile_at(pos).typ
    if typ in (TerrainType.AIR, TerrainType.CLOUD):
        return "cloud" if typ == TerrainType.CLOUD else "air"
    if is_pool(typ):
        return "water"
    if typ == TerrainType.ICE:
        return "ice"
    if is_lava(typ):
        return "lava"
    if typ == TerrainType.DRAWBRIDGE_DOWN:
        return "bridge"
    if typ == TerrainType.ALTAR:
        return "altar"
    if typ == TerrainType.GRAVE:
        return "headstone"
    if typ == TerrainType.FOUNTAIN:
        return "fountain"
    if typ == TerrainType.STAIRS:
        return "stairs"
    if is_wall(typ) or typ == TerrainType.SDOOR:
        return "wall"
    if is_door(typ):
        return "doorway"
    if is_room(typ):
        return "floor"
    return "ground"


# ------------------------------------------------------------
# The hit resolution (C: throwit_mon_hit / thitmonst / tmiss /
# omon_adj, dothrow.c 1482-1507 / 2066-2362 / 2006-2023 / 1968-2003)
# ------------------------------------------------------------


def _throwit_mon_hit_gen(
    world: World,
    mon: Monster,
    item: Item,
    target: Monster,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Generator[List[Event], List[Event], Tuple[List[Event], bool]]:
    """C: throwit_mon_hit (dothrow.c 1482-1507): the hand-off from the
    walk to the hit resolution -- the generator form (Wave 262).  C's
    two branches the port skips: the shopkeeper-catch (the ``isshk &&
    OBJ_MINVENT`` half -- the hero's throw never arrives from a
    monster's pack) and the ``hot_pursuit`` call site (``hot_pursuit``
    itself IS ported in core.shk; the arm's ``in_rooms`` / ``u.ushops``
    gate is not wired -- it is in the ledger below).  The snuff_candle
    line (1491) is LIVE (PLAN-LIGHT phase E2): a lit candle or
    candelabrum snuffs before the hit, its line flushing through
    ``_apply_now`` ahead of ``_thitmonst_gen``'s own stream.

    The generator snuffs first (C's order: snuff, then thitmonst)
    and ``yield from``s ``_thitmonst_gen`` -- the hand-off adds the
    snuff's line to the hit resolution's ``(events, gone)`` pair.

    The port's argument order is ``(mon, item, target)`` -- C's is
    ``thitmonst(target, obj)`` (done/HANDOFF-lessons-213-216.md).
    """
    from .apply import snuff_candle as _snuff_candle

    # C 1491: the snuff, before the hit resolution (the line flushes
    # through _apply_now ahead of _thitmonst_gen's own stream; the
    # _throwit_gen yield-from pumps this generator directly, so the
    # snuff lives here, not in a driver wrapper)
    snuff_events, _snuffed = _snuff_candle(world, item)
    yield from _apply_now(snuff_events)
    return (yield from _thitmonst_gen(world, mon, target, item, rng, shot, shots))


def throwit_mon_hit(
    world: World,
    mon: Monster,
    item: Item,
    target: Monster,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Tuple[List[Event], bool]:
    """C: throwit_mon_hit (dothrow.c 1482-1507): the hand-off from the
    walk to the hit resolution -- the DRIVER form (Wave 262): pumps
    ``_throwit_mon_hit_gen`` through ``rules.run_effects`` and returns
    the applied stream + C's ``gone`` flag (the ``(events, gone)``
    contract every pre-Wave-262 caller reads).

    Returns (events, gone): gone is True when thitmonst consumed the
    missile -- phase F's should_mulch_missile (C 2278-2283: obfree, no
    landing) or the otyp consume arms (the egg / pie / venom /
    potion, C 2314-2323).

    ``shot`` / ``shots`` ride through to thitmonst's miss line --
    C's mshot_xname reads the volley state out of the ``gm.m_shot``
    global; §5.12 makes it a value.

    The consume (C 2278-2283: ``obfree``) is ``invent.delobj`` (C's
    own deletion point, invent.c 1429-1462): it pops ``world.items``
    AND clears the carrier's pack half in one step -- C's obfree needs
    no pack removal because freeinv already ran before the flight.

    The port's argument order is ``(mon, item, target)`` -- C's is
    ``thitmonst(target, obj)`` (done/HANDOFF-lessons-213-216.md).
    """
    # Pump the generator (C's order: the 1491 snuff, then the hit
    # resolution), the _thitmonst driver's own pump shape: the
    # generator's RETURNED events ride the tail of the applied
    # stream (the Wave-263 vanish-arm rule).
    _gen_ret, applied = run_effects(
        world, _throwit_mon_hit_gen(world, mon, item, target, rng, shot, shots), rng
    )
    _returned, gone = _gen_ret  # type: ignore[misc]
    return applied + list(_returned), bool(gone)


def _thitmonst(
    world: World,
    mon: Monster,
    target: Monster,
    item: Item,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Tuple[List[Event], bool]:
    """The DRIVER (Wave 262): pumps ``_thitmonst_gen`` through
    ``rules.run_effects`` (the uhitm() driver shape) and returns the
    applied event stream + C's ``gone`` flag -- the ``(events, gone)``
    contract every pre-Wave-262 caller reads.

    Every intent the pipeline emits (the hit line, the damage, the
    poison tails, the wake) is applied through the choke points BEFORE
    the generator resumes, so the returned list is C's stream in C's
    order with the world already moved (the uhitm() precedent).
    """
    # run_effects returns (producer_return_value, applied_stream); the
    # generator's return value is C's (events, gone) pair -- the
    # `gone` flag is its SECOND element (the events half is the
    # generator's own scratch, already flushed through the pump).
    # Wave 263: the generator's RETURNED events ride the tail of the
    # applied stream -- the pump replaced the vanish arm's wake
    # StatusEvent with the applied state ([]), so the returned half
    # carries the generator's OWN intent list (the wake + the vanish
    # line); without it the callers (kick's hand-off, the swallow pins)
    # lose the arm's observable lines.
    _gen_ret, applied = run_effects(
        world, _thitmonst_gen(world, mon, target, item, rng, shot, shots), rng
    )
    return applied + list(_gen_ret[0]), _gen_ret[1]


def thitmonst(
    world: World,
    mon: Monster,
    target: Monster,
    item: Item,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Tuple[List[Event], bool]:
    """C: thitmonst (dothrow.c 2066-2362): the projectile hit -- the
    DRIVER form (Wave 262).  The generator half is ``_thitmonst_gen``
    (its docstring carries the C provenance); this wrapper pumps it
    through ``rules.run_effects`` and returns the applied stream +
    C's ``gone`` flag -- the ``(events, gone)`` contract every
    pre-Wave-262 caller (kick.py's hand-off, the test suite) reads.

    The hit arms delegate to the REAL uhitm pipeline (C's ``hmon``),
    so the Wave-260/261 poison cluster is reachable through this public
    entry.

    The port's argument order is ``(mon, item, target)`` -- C's is
    ``thitmonst(target, obj)`` (done/HANDOFF-lessons-213-216.md).
    """
    return _thitmonst(world, mon, target, item, rng, shot, shots)


def _thitmonst_gen(
    world: World,
    mon: Monster,
    target: Monster,
    item: Item,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Generator[List[Event], List[Event], Tuple[List[Event], bool]]:
    """C: thitmonst (dothrow.c 2066-2362): the projectile hit -- the
    to-hit, the damage, the miss line.  Phase B is the weapon / ammo /
    HEAVY_IRON_BALL / BOULDER branches; the egg / cream pie / venom /
    potion arms (2314-2323) are LIVE with C's dex gate; the befriend /
    guaranteed_hit arms (2325-2356) stay skipped and take C's final
    else -- the miss line (2357-2359).

    **Wave 262 (the hero-throw wiring):** the hit arms now call the
    REAL ``uhitm._hmon`` pipeline (C's ``hmon(mon, obj, hmode,
    dieroll)``, dothrow.c 2263 / 2297 / 2309 / 2317) through
    ``_hmon_thrown`` -- the Wave-260/261 poison cluster (uhitm.c
    1048-1063 / 1509-1538) is reachable through the public throw API.
    The generator yields the pipeline's pending intents into the
    CALLER's batch (the ``events`` scratch) and resumes with the
    applied world, so the kill reads below see C's post-damage state.
    The driver (``thitmonst``) pumps it through
    ``rules.run_effects`` (the uhitm() driver shape).

    The to-hit, in C's order, with the named skips:

    - the base (2092-2093): ``-1 + find_mac(mon) + ulevel`` -- the
      Luck / u.uhitinc / polyd terms are out (no luck property, no
      hit-inc rings, no polymorph), but ``find_mac`` is the C
      function (src/worn.c 717-736) through ``worn.find_mac``: the
      target's PerMonst row ``ac`` minus the armour it wears.  It is
      worth a lot -- a bare goblin's row is 10 -- and it is the same
      quantity ``uhitm._weapon_attack`` reads for melee
      (``mon.mdata.ac``), so a thrown and a swung dagger now agree;
    - the dex ladder (2094-2101): ``current_ability(mon, "dex")``
      (base + the worn ability rings);
    - the distance (2107-2110): ``3 - distmin``, clamped at -4;
    - the gloves (2113-2128): ported (the four glove rows exist; the
      C default impossible() is unreachable -- the port's table has
      only those four);
    - ``omon_adj`` (2130): the size / sleep / immobilized / object
      arms;
    - the orc-vs-elf (2131-2133) is live (the hero's race / form);
      the guaranteed_hit swallow (2134-2136), the gem-to-unicorn
      (2143-2155; §5.5), the special_obj_hits_leader (2157-2206; no
      quest) and ``check_caitiff`` (2210; no alignment / caitiff
      record) arms are out.

    The die: C's ``dieroll = rnd(20)`` (2208), the hit is
    ``tmp >= dieroll``.  The damage is the uhitm pipeline's (the
    weapon's dmgval / the ranged 1d2, the skill bonus, the poison
    arm); the should_mulch_missile consume landed with phase F, C
    2278-2283.
    """
    assert target.mdata is not None, (
        "thitmonst: the target has no PerMonst row (production monsters "
        "always do -- tests pass make_monster(mdata=MONS[...]))"
    )
    # C 2074 (Wave 255): engulfing_u(mon) -- the hero is swallowed INSIDE
    # this target right now: the missile cannot miss (2134-2136) and the
    # egg / potion arms skip their dex roll (2316 / 2321), falling
    # through to the "vanishes into" arm (2334-2356) when the normal hit
    # did not take
    guaranteed_hit = engulfing_u(world, target)
    tmp = -1 + you(mon).ulevel + find_mac(world, target)
    dex = current_ability(mon, "dex")
    if dex < 4:
        tmp -= 3
    elif dex < 6:
        tmp -= 2
    elif dex < 8:
        tmp -= 1
    elif dex >= 14:
        tmp += dex - 14
    disttmp = 3 - distmin(mon.pos, target.pos)
    if disttmp < -4:
        disttmp = -4
    tmp += disttmp
    # C 2113-2128: gloves are a hindrance to proper use of bows
    gloves = which_armor(world, mon, W_ARMG)
    wep = which_armor(world, mon, W_WEP)
    if (
        gloves is not None
        and wep is not None
        and weapon.weapon_type(wep) == int(Skill.P_BOW)
    ):
        if gloves.otyp == int(O.GAUNTLETS_OF_POWER):
            tmp -= 2
        elif gloves.otyp == int(O.GAUNTLETS_OF_FUMBLING):
            tmp -= 3
        # LEATHER_GLOVES / GAUNTLETS_OF_DEXTERITY: no adjustment (C's
        # two break arms)
    adj, events = omon_adj(world, target, item, True, rng)
    tmp += adj
    # the omon_adj intents (the 1/10 un-freeze) ride the driver's pump
    # (the producer pattern: the scratch flushes through _apply_now)
    yield from _apply_now(events)
    # C 2131-2133: elves hate orcs -- the TARGET is an orc and the hero
    # is an elf: maybe_polyd(is_elf(youmonst.data), Race_if(PM_ELF)) --
    # a polymorphed hero reads the form's row
    hero_data = mon.mdata
    if target.mdata is not None and is_orc(target.mdata):
        hero_is_elf = (
            hero_data is not None and is_elf(hero_data)
            if is_polymorphed(mon)
            else race_if(world, PM_ELF)
        )
        if hero_is_elf:
            tmp += 1
    if guaranteed_hit:
        tmp += 1000  # C 2134-2136: guaranteed hit
    dieroll = _rnd(rng, 20)
    if (
        item.oclass == int(ObjClass.WEAPON)
        or weapon.is_weptool(item)
        or item.oclass == int(ObjClass.GEM)
    ):
        if weapon.is_ammo(item):
            # C 2217-2238: the ammo adjustments
            if not weapon.ammo_and_launcher(item, wep):
                tmp -= 4
            else:
                tmp += wep.spe - weapon.greatest_erosion(wep)
                hero_skills = you(mon).skills
                skills = hero_skills if hero_skills is not None else weapon.Skills()
                tmp += weapon.weapon_hit_bonus(
                    skills, wep, twoweap=you(mon).twoweap, in_hands=True
                )
                # C 2223-2224: the artifact spec_abon -- named skip
                # (needs artifacts).  C 2230-2237: elves and samurai are
                # trained with bows, especially their own special types.
                if (
                    (race_if(world, PM_ELF) or role_if(world, PM_SAMURAI))
                    and (
                        not is_polymorphed(mon)
                        or (mon.mdata is not None and your_race(world, mon.mdata))
                    )
                    and weapon.weapon_type(wep) == int(Skill.P_BOW)
                ):
                    tmp += 1
                    if (
                        race_if(world, PM_ELF) and int(wep.otyp) == int(O.ELVEN_BOW)
                    ) or (role_if(world, PM_SAMURAI) and int(wep.otyp) == int(O.YUMI)):
                        tmp += 1
        else:
            # C 2239-2249: the thrown non-ammo weapon
            if item.otyp == int(O.BOOMERANG):
                tmp += 4
            elif weapon.throwing_weapon(item):
                tmp += 2
            else:
                # C 2244: `obj == gt.thrownobj` -- everything that
                # reaches here was thrown (no kick in the port)
                tmp -= 2
            hero_skills = you(mon).skills
            skills = hero_skills if hero_skills is not None else weapon.Skills()
            tmp += weapon.weapon_hit_bonus(
                skills, item, twoweap=you(mon).twoweap, in_hands=False
            )
        if tmp >= dieroll:
            # C 2263: hmon(mon, obj, hmode, dieroll) -- the REAL uhitm
            # pipeline (Wave 262).  The generator yields the pipeline's
            # intents into the caller's batch and resumes with the
            # applied world, so the kill reads below see C's state.
            survives = yield from _hmon_thrown(
                world, mon, target, item, dieroll, rng, events, shot, shots
            )
            events += exercise(world, A_DEX, True, rng)  # C: 2267
            # C 2268-2273 (Wave 255): if the hero was swallowed and the
            # projectile killed the engulfer, the missile was already
            # given to the engulfer (and dropped with it) -- C's
            # `wasthrown && !gt.thrownobj`; the port's hmon never
            # routes the missile, so a KILLED engulfer target consumes
            # the missile (the swallowed-hero reduction, documented).
            # C's `!hmon(...)` IS the port's `not survives` (the
            # generator returns C's boolean, Wave 262)
            if guaranteed_hit and not survives:
                yield from _apply_now(events)
                return events, True
            # C 2275-2283: the projectile sometimes disappears on a
            # hit (should_mulch_missile); obfree, then return 1 so the
            # caller does not place it (C's check_shop_obj half is
            # §5.3's)
            if should_mulch_missile(world, item, rng):
                invent.delobj(world, item.id)
                yield from _apply_now(events)
                return events, True
        else:
            events += tmiss(item, target, True, rng, shot, shots, item.otyp)
        yield from _apply_now(events)
        return events, False
    if item.otyp == int(O.HEAVY_IRON_BALL) or item.otyp == int(O.BOULDER):
        # C 2291-2312: the ball and the boulder -- the strength exercise
        # is unconditional, the dexterity one rides the hit
        events += exercise(world, A_STR, True, rng)  # C: 2292 / 2306
        if tmp >= dieroll:
            events += exercise(world, A_DEX, True, rng)  # C: 2296 / 2308
            # C 2297 / 2309: hmon(mon, obj, hmode, dieroll) -- the REAL
            # uhitm pipeline (Wave 262); C's ball arm reads the return
            # (the placebc swallowed arm) -- no ball in the port, so the
            # value is unused, as C's (void) boulder arm's is
            yield from _hmon_thrown(
                world, mon, target, item, dieroll, rng, events, shot, shots
            )
        else:
            events += tmiss(item, target, True, rng, shot, shots, item.otyp)
        yield from _apply_now(events)
        return events, False
    # C 2314-2318: the egg / cream pie / venom arms -- the dex gate
    # (C's guaranteed_hit is the swallow's, §5.4 named) then hmon and
    # `return 1`: hmon used it up -- C's hmon consumes these otypes
    # itself (uhitm.c 1186-1192: the EGG arm's "always either used up
    # or transformed"), so there is no landing and no should_mulch
    # arm.  The port's _hit_line is C's hmon value (the per-otyp
    # damage arms are the uhitm wave's); the CONSUME is C's contract
    # of the `return 1`, so the delobj rides here -- otherwise the
    # caller would land an object C's hmon just used up (the §6.5
    # no-item-leak invariant covers the consumed case too)
    if item.otyp in (
        int(O.EGG),
        int(O.CREAM_PIE),
        int(O.BLINDING_VENOM),
        int(O.ACID_VENOM),
    ):
        if guaranteed_hit or current_ability(mon, "dex") > _rnd(rng, 25):
            # C 2316 (Wave 255): the swallowed hero's egg / pie / venom
            # always lands (no dex roll).  C 2317: hmon(mon, obj, hmode,
            # dieroll) -- the REAL uhitm pipeline (Wave 262)
            yield from _hmon_thrown(
                world, mon, target, item, dieroll, rng, events, shot, shots
            )
            invent.delobj(world, item.id)
            yield from _apply_now(events)
            return events, True
    elif item.oclass == int(ObjClass.POTION):
        # C 2320-2323: potionhit(&mon, obj, POTHIT_HERO_THROW) -- the
        # object is ALWAYS used up (potion.c 1623's contract), contents
        # applied by potionhit (the crash line + the switch).  The dex
        # gate (2321) is C's; the swallowed hero's potion always lands
        # (Wave 255).
        if guaranteed_hit or current_ability(mon, "dex") > _rnd(rng, 25):
            yield from _apply_now(events)
            events += potionhit_events(world, target, item, POTHIT_HERO_THROW, rng)
            return events, True
    # C 2325-2359: the befriend / guaranteed_hit arms -- no tame dog
    # (§5.4); the guaranteed_hit arm IS the swallow's (Wave 255)
    # SKIP: dothrow.c 2325-2333 — needs throw-food — the befriend / dogfood tamedog arm
    if guaranteed_hit:
        # C 2334-2356 (Wave 255): the swallowed hero's missile that the
        # normal hit arms did not take vanishes into the engulfer.
        # C's wakeup(mon, TRUE) (2340) is the port's wake StatusEvent
        # (tmiss's shape); the cockatrice-corpse arm's delobj half
        # (2345-2348) is DEAD here -- `!u.uswallow` can never hold
        # inside the arm (the arm assumes guaranteed_hit IS the
        # swallow, C's own comment), so the port keeps the minstapetrify
        # + the statue stays (the standing no-monument reduction)
        events.append(StatusEvent(target=target.id, effect="wake", duration=0))
        if item.otyp == int(O.CORPSE) and item.corpsenm >= 0:
            corpse_mons = MONS[item.corpsenm] if item.corpsenm < len(MONS) else None
            if (
                corpse_mons is not None
                and corpse_mons.pmidx == PM_NAMES.index("cockatrice")
                and touch_petrifies(corpse_mons)
            ):
                engulfer_mon = _engulfer(world)
                md = engulfer_mon.mdata if engulfer_mon is not None else None
                # C reads minstapetrify's own resists_ston guard (3863-3864)
                if md is not None and is_animal(md) and engulfer_mon is not None:
                    # C: minstapetrify(u.ustuck, TRUE) -- the generator
                    # protocol: drain the batch (the byplayer forced-kill
                    # shape; the driver applies it in production)
                    gen = minstapetrify(world, engulfer_mon, True, rng)
                    while True:
                        try:
                            batch = next(gen)
                        except StopIteration:
                            break
                        if batch:
                            events += batch
        engulfer = _engulfer(world)
        md = engulfer.mdata if engulfer is not None else None
        trail = (
            " entrails"
            if md is not None and digests(md)
            else " currents" if md is not None and is_whirly(md) else ""
        )
        monname = _mon_nam(engulfer) if engulfer is not None else "it"
        if trail:
            monname = s_suffix(monname)
        # C 2356: pline("%s into %s%s.", Tobjnam(obj, "vanish"), ...) --
        # the verb conjugates with the object's number
        verb = "vanish" if item.quan > 1 else "vanishes"
        events.append(
            MessageEvent(f"{_doname2(mon, item)} {verb} into {monname}{trail}.")
        )
        return events, False
    events += tmiss(item, target, True, rng, shot, shots, item.otyp)
    return events, False


def _engulfer(world: World) -> Optional[Monster]:
    """The engulfer holding the hero right now (C's ``u.ustuck`` while
    ``u.uswallow``; Wave 255).  ``you.mon.ustuck`` is the primary read;
    ``world.mswallower`` (the Wave-250 writer) is the fallback for a
    half-built fixture."""
    hero = world.hero
    ustuck = you(hero).ustuck
    if ustuck is not None:
        mon = world.actors.get(ustuck)
        if mon is not None:
            return mon
    mswallower = world.mswallower
    if mswallower is not None:
        return world.actors.get(mswallower)
    return None


def _hmon_thrown(
    world: World,
    mon: Monster,
    target: Monster,
    item: Item,
    dieroll: int,
    rng,
    events: List[Event],
    shot: int = 0,
    shots: int = 0,
) -> Generator[List[Event], List[Event], bool]:
    """C: the ``hmon(mon, obj, hmode, dieroll)`` call of the hit arms
    (dothrow.c 2263 / 2297 / 2309 / 2317): the REAL uhitm pipeline.
    Yields the pipeline's pending intents into the CALLER's batch (the
    ``events`` scratch the caller flushes through the driver's
    ``run_effects`` pump) and resumes with the applied world, so the
    read after the ``yield from`` sees C's post-damage state.  Returns
    C's boolean (does the monster survive?).

    ``hmode`` is HMON_THROWN for every port arm (C's ``hmode`` is
    HMON_MELEE for the kick, which the port routes through the same
    hand-off -- the kick's own hmode term is a named skip; the
    poison gate reads thrown == HMON_THROWN, uhitm.c 1048-1063).
    """
    return (
        yield from _hmon_hitmon(
            world, mon, target, item, HMON_THROWN, dieroll, 0, rng, events, shot, shots
        )
    )


def tmiss(
    item: Item,
    target: Monster,
    maybe_wakeup: bool,
    rng,
    shot: int = 0,
    shots: int = 0,
    otyp: Optional[int] = None,
) -> List[Event]:
    """C: tmiss (dothrow.c 2006-2023): the miss line + the wake roll.

    C's canseemon / M_AP_TYPE halves (the "it" vs "the goblin" wording
    for a mimic or an unseen target) are out -- no mimic in the port,
    so the line is C's ``miss()`` shape: "The X misses the Y."  The
    name is ``mshot_xname(item, shot, shots)`` -- phase C's volley
    ordinal rides it ("the 2nd arrow"; §5.12: C reads the volley out
    of the ``gm.m_shot`` global, the port passes a value).  ``otyp``
    is C's ``gm.m_shot.o`` -- the volley's otyp, which the name only
    carries when the flying missile is the SAME row as the volleyed
    stack (objnam.c 1091); the default None never matches, so a
    hand-built call keeps the plain name.

    The wake (2020-2021): C draws ``rn2(3)`` unconditionally when
    maybe_wakeup and wakes the target on the 1/3; the draw stays in
    C's position (the SeqRng suites count it), the state change rides
    the StatusEvent (the "wake" effect -- rules._apply_status_event
    clears the sleep counter; C's wakeup anger / mavenge bookkeeping
    is named).
    """
    volley = shots if (otyp is None or otyp == int(item.otyp)) else 0
    name = invent.mshot_xname(item, shot, volley)
    # C's miss() shape: The(missile) ... mon_nam(mon) -- "the Goblin".
    # C's The() (objnam.c 2263-2269 -> the() 2210-2213) strips a
    # leading "the " and capitalises, so the volley ordinal's own
    # article is not doubled ("The 1st dagger", not "The the 1st").
    subject = "The " + name[4:] if name.startswith("the ") else f"The {name}"
    # SKIP: dothrow.c 2016-2019 — needs mimic — the canseemon / M_AP_TYPE miss-line branch
    events: List[Event] = [MessageEvent(f"{subject} misses the {target.name}.")]
    if maybe_wakeup and _rn2(rng, 3) == 0:
        events.append(StatusEvent(target=target.id, effect="wake", duration=0))
    return events


def omon_adj(
    world: World,
    target: Monster,
    item: Item,
    mon_notices: bool,
    rng,
) -> Tuple[int, List[Event]]:
    """C: omon_adj (dothrow.c 1968-2003): the target's size, sleep,
    immobilization and the object's own to-hit, as (bonus, events).

    The immobilized arm (1980-1986): C's mcanmove / mfrozen freeze is
    the port's stuck counter (web / pit); the 1/10 un-freeze (C's
    ``!rn2(10)`` -> mcanmove = 1) rides the StatusEvent (the
    "unstick" effect -- the counter clears in rules._apply_status_
    event), and the draw only under C's guards (the target is frozen,
    can move, and the thrower notices -- a mmove == 0 creature is
    never un-frozen, and the +4 bonus is still there).

    The object arm (1988-2001): the heavy iron ball +2 (C's
    ``obj != uball`` -- no ball in the port, so always +2), the
    boulder +6, and the weapon / weptool / gem classes the object's
    ``hitval`` (C's default arm).
    """
    mdata = target.mdata
    assert mdata is not None, "omon_adj: the target has no PerMonst row"
    tmp = int(mdata.msize) - int(MZ_MEDIUM)
    events: List[Event] = []
    if target.sleeping > 0:
        tmp += 2
    if is_stuck(target) or mdata.mmove == 0:
        tmp += 4
        if mon_notices and mdata.mmove > 0 and _rn2(rng, 10) == 0:
            events.append(StatusEvent(target=target.id, effect="unstick", duration=0))
    if item.otyp == int(O.HEAVY_IRON_BALL):
        tmp += 2  # C: obj != uball -- no ball in the port
    elif item.otyp == int(O.BOULDER):
        tmp += 6
    elif (
        item.oclass == int(ObjClass.WEAPON)
        or weapon.is_weptool(item)
        or item.oclass == int(ObjClass.GEM)
    ):
        tmp += weapon.hitval(
            item, mdata, in_pool=is_pool(world.map.tile_at(target.pos).typ)
        )
    return tmp, events


def dothrow(
    world: World,
    mon_id: str,
    item_id: Optional[str],
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int = 0,
) -> List[Event]:
    """C: dothrow (dothrow.c 351-376): the `t` command -- the DRIVER
    form (Wave 262).  The generator half is ``_dothrow_gen`` (its
    docstring carries the C provenance); this wrapper pumps it through
    ``rules.run_effects`` and returns the applied stream (the step.py /
    test contract: a plain event list).
    """
    _events, applied = run_effects(
        world, _dothrow_gen(world, mon_id, item_id, dx, dy, dz, rng, shotlimit), rng
    )
    return applied


def dofire(
    world: World,
    mon_id: str,
    item_id: Optional[str],
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int = 0,
) -> List[Event]:
    """C: dofire (dothrow.c 468-586): the `f` command -- the DRIVER
    form (Wave 262).  The generator half is ``_dofire_gen`` (its
    docstring carries the C provenance); this wrapper pumps it through
    ``rules.run_effects`` and returns the applied stream.
    """
    _events, applied = run_effects(
        world, _dofire_gen(world, mon_id, item_id, dx, dy, dz, rng, shotlimit), rng
    )
    return applied


def throwit(
    world: World,
    mon: Monster,
    item: Item,
    dx: int,
    dy: int,
    dz: int,
    rng,
    shot: int = 0,
    shots: int = 0,
    wep_mask: int = 0,
    twoweap: bool = False,
) -> List[Event]:
    """C: throwit (dothrow.c 1510-1905): the flight -- the DRIVER form
    (Wave 262).  The generator half is ``_throwit_gen`` (its docstring
    carries the C provenance); this wrapper pumps it through
    ``rules.run_effects`` and returns the applied stream.
    """
    _events, applied = run_effects(
        world,
        _throwit_gen(world, mon, item, dx, dy, dz, rng, shot, shots, wep_mask, twoweap),
        rng,
    )
    return applied


def throw_obj(
    world: World,
    mon: Monster,
    item: Item,
    shotlimit: int,
    dx: int,
    dy: int,
    dz: int,
    rng,
) -> List[Event]:
    """C: throw_obj (dothrow.c 86-293): the throw -- the DRIVER form
    (Wave 262).  The generator half is ``_throw_obj_gen`` (its
    docstring carries the C provenance); this wrapper pumps it through
    ``rules.run_effects`` and returns the applied stream.
    """
    _events, applied = run_effects(
        world, _throw_obj_gen(world, mon, item, shotlimit, dx, dy, dz, rng), rng
    )
    return applied


__all__ = [
    "BREAK_EFFECTS",
    "BREAK_MESSAGES",
    "autoquiver",
    "breakmsg",
    "breakobj",
    "breaks",
    "breaktest",
    "ceiling",
    "dofire",
    "dothrow",
    "endmultishot",
    "find_launcher",
    "harmless_missile",
    "hero_breaks",
    "hitfloor",
    "multishot_class_bonus",
    "ok_to_throw",
    "omon_adj",
    "should_mulch_missile",
    "surface",
    "swallowit",
    "throw_obj",
    "throw_ok",
    "throwit",
    "throwit_mon_hit",
    "thitmonst",
    "tmiss",
    "toss_up",
]


# ------------------------------------------------------------
# The volley count (C: the multishot block inside throw_obj,
# dothrow.c 171-260; phase C)
# ------------------------------------------------------------


def multishot_class_bonus(pm: int, ammo: Item, launcher: Optional[Item]) -> int:
    """C: multishot_class_bonus (dothrow.c 38-83): the role's volley bonus.

    ``pm`` is C's ``Role_switch`` (the role's mnum --
    ``ROLES[world.hero_role].mnum``); ``launcher`` is C's ``uwep``
    (nullable).  The skill is the ammo's ``oc_skill`` (the port's
    ``OBJECTS[otyp].subtyp``).  A ninja FALLS THROUGH to the samurai
    arm (C 68-77), so a ninja shuriken / dart stack with a yumi and ya
    also collects the samurai bonus.
    """
    skill = OBJECTS[int(ammo.otyp)].subtyp
    multishot = 0
    if pm == PM_CAVE_DWELLER:
        # give bonus for low-tech gear
        if skill == -int(Skill.P_SLING) or skill == int(Skill.P_SPEAR):
            multishot += 1
    elif pm == PM_MONK:
        # allow higher volley count despite the skill limitation
        if skill == -int(Skill.P_SHURIKEN):
            multishot += 1
    elif pm == PM_RANGER:
        # encourage use of other missiles besides daggers
        if skill != int(Skill.P_DAGGER):
            multishot += 1
    elif pm == PM_ROGUE:
        if skill == int(Skill.P_DAGGER):
            multishot += 1
    elif pm in (PM_NINJA, PM_SAMURAI):
        if pm == PM_NINJA and skill in (
            -int(Skill.P_SHURIKEN),
            -int(Skill.P_DART),
        ):
            multishot += 1
        # role-specific launcher and its ammo (C's fallthrough arm)
        if (
            int(ammo.otyp) == int(O.YA)
            and launcher is not None
            and int(launcher.otyp) == int(O.YUMI)
        ):
            multishot += 1
    return multishot


def _multishot(
    world: World,
    mon: Monster,
    item: Item,
    wep: Optional[Item],
    shotlimit: int,
    rng,
) -> int:
    """C: the multishot block (dothrow.c 171-260), in C's order.

    The entry gate (163-168): ``quan > 1`` (one object can never
    volley), and ammo needs its launcher wielded while any other
    stackable WEAPON_CLASS object qualifies (C's
    ``matching_launcher(obj, uwep)`` / ``oclass == WEAPON_CLASS``);
    the ``Confusion || Stunned`` term is read for the half that
    exists (``is_confused``; the port has no stunned property --
    named skip).  The count then walks C's ladder:

    - the skill bonus (177-188): P_SKILL(weapon_type(obj)) -- expert
      is +1 and falls through to skilled's +1, basic or unskilled is
      nothing, and weakmultishot suppresses the +1; weakmultishot is
      C's whole term -- Role_if(PM_WIZARD) || Role_if(PM_CLERIC) ||
      (Role_if(PM_HEALER) && skill != P_KNIFE) ||
      (Role_if(PM_TOURIST) && skill != -P_DART) || ACURR(A_DEX) <= 6
      (the ``Fumbling`` term is a named skip);
    - ``multishot_class_bonus`` (190; C 38-83): the per-role volley
      bonus, called with ``Role_switch`` (``ROLES[world.hero_role]
      .mnum``), the ammo and the launcher;
    - the race bow (193-214): ``Race_switch`` -- elf + elven arrow and
      elven bow, orc + orcish arrow and orcish bow, gnome + a
      crossbow-skill stack -- only when not weakmultishot; the
      quest-artifact launcher +1 (220-222) is a named skip;
    - the crossbow-strength rule (228-231): a crossbow volley at
      C's human threshold (``ACURRSTR < 18``, 16 for a gnome race)
      spends one extra ``rnd(multishot)`` draw -- C's own double draw
      for that arm, kept so the draw stream stays C's;
    - the final ``rnd(multishot)`` (233), the ``quan`` clamp (234-235)
      and the ``shotlimit`` clamp (236-237).

    The ``rnd(1)`` fact of this tree (rnd.c 60-64: RND() has no
    shortcut for x == 1) is why a stack throw is NOT draw-free in C
    even when the volley comes out one -- the draw below stays at
    C's call site (the SeqRng suites count it).
    """
    multishot = 1
    if item.quan <= 1:
        return multishot
    if weapon.is_ammo(item):
        if not weapon.matching_launcher(item, wep):
            return multishot
    elif item.oclass != int(ObjClass.WEAPON):
        return multishot
    if is_confused(mon):
        return multishot  # C's Stunned term is a named skip
    skill = OBJECTS[int(item.otyp)].subtyp
    # C 170-174: the weakmultishot term (the Fumbling half is a named skip)
    weakmultishot = (
        role_if(world, PM_WIZARD)
        or role_if(world, PM_CLERIC)
        or (role_if(world, PM_HEALER) and skill != int(Skill.P_KNIFE))
        or (role_if(world, PM_TOURIST) and skill != -int(Skill.P_DART))
        or current_ability(mon, "dex") <= 6
    )
    hero_skills = you(mon).skills
    skills = hero_skills if hero_skills is not None else Skills()
    level = skills.skill[weapon.weapon_type(item)]
    if level == P_EXPERT:
        multishot += 1
        # C falls through to the skilled arm
        if not weakmultishot:
            multishot += 1
    elif level == P_SKILLED:
        if not weakmultishot:
            multishot += 1
    # C 190: ...or is using a special weapon for their role
    multishot += multishot_class_bonus(ROLES[world.hero_role].mnum, item, wep)
    # C 193-214: ...or using their race's special bow; no bonus for spears.
    # The quest-artifact launcher +1 (220-222) is a named skip.
    if not weakmultishot:
        race = RACES[world.hero_race].mnum
        if race == PM_ELF:
            if (
                int(item.otyp) == int(O.ELVEN_ARROW)
                and wep is not None
                and int(wep.otyp) == int(O.ELVEN_BOW)
            ):
                multishot += 1
        elif race == PM_ORC:
            if (
                int(item.otyp) == int(O.ORCISH_ARROW)
                and wep is not None
                and int(wep.otyp) == int(O.ORCISH_BOW)
            ):
                multishot += 1
        elif race == PM_GNOME:
            # arbitrary; there isn't any gnome-specific gear
            if skill == -int(Skill.P_CROSSBOW):
                multishot += 1
        # PM_HUMAN / PM_DWARF / default: no bonus
    # C 228-231: crossbows are slow to load -- high strength is needed
    if (
        multishot > 1
        and skill == -int(Skill.P_CROSSBOW)
        and weapon.ammo_and_launcher(item, wep)
        and current_ability(mon, "str") < (16 if race_if(world, PM_GNOME) else 18)
    ):
        multishot = _rnd(rng, multishot)
    multishot = _rnd(rng, multishot)
    if multishot > item.quan:
        multishot = item.quan
    if shotlimit > 0 and multishot > shotlimit:
        multishot = shotlimit
    return multishot


def endmultishot(shot: int, multishot: int, shooting: bool) -> List[MessageEvent]:
    """C: endmultishot (dothrow.c 589-601): the early-cancel line of
    the volley loop's projected-hp abort (decision 13 -- C's own loop
    keeps throwing past a dead target; the port stops when the target
    is provably dead).  C's guard ``gm.m_shot.i < gm.m_shot.n`` is
    the loop's ``shot < multishot`` -- a cancel on the last shot
    prints nothing and resets nothing; C's verbose half is always
    true here (the hero acts, not the dungeon), and its
    svc.context.mon_moving half is a named skip that never fires for
    the hero.
    """
    if shot < multishot:
        return [
            MessageEvent(
                f"You stop {'firing' if shooting else 'throwing'} after "
                f"the {shot}{ordin(shot)} "
                f"{'shot' if shooting else 'toss'}."
            )
        ]
    return []
