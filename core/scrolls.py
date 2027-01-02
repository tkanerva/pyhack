"""Scroll system: read_scroll() applies the scroll's effect and
returns events (C: doread() + seffects(), src/read.c).

Ported onto the committed systems; the six implemented effects and
their C provenance:

- SCR_BLANK_PAPER     seffect_blank_paper: "blank" feedback; the
                      scroll is NOT used up (C: doread skips useup)
- SCR_ENCHANT_WEAPON  seffect_enchant_weapon (src/read.c) + chwepon
                      (src/wield.c): the +1 / blessed-rnd / spe>=9
                      amount, the soft +/-5 evaporate limit, the glow
                      line, the positive-enchant uncurse, the
                      high-spe vibration clue, and the alter_cost
                      (EF_PAY) reprice of a billed item (4c)
- SCR_ENCHANT_ARMOR   seffect_enchant_armor (src/read.c) + some_armor
                      (src/do_wear.c): the cloak/suit/shirt ->
                      helmet/gloves/boots/shield 1/4-swap pick, the
                      elven vibration/evaporate warning, the (4-s)/2
                      base power + elven/nonmagical/blessed bonuses,
                      the BUC transfer, the cap, and the alter_cost
                      (EF_PAY) reprice of a billed item (4c)
- SCR_DESTROY_ARMOR   seffect_destroy_armor (src/read.c 1324-1397,
                      the unconfused subset) + some_armor /
                      disintegrate_cursed_armor (read.c 1294-1322) on
                      worn.disintegrate_arm / worn.destroy_arm: the
                      cursed-on-cursed vibration + spe loss + the
                      make_stunned stun, the blessed choice collapse
                      (decision 5: the getobj pick becomes the plain
                      first-piece disintegration), the blessed
                      cursed-armor hunt, and the destroy_arm / "Your
                      skin itches." fallback
- SCR_REMOVE_CURSE    seffect_remove_curse (src/read.c 1489-1606,
                      ALL branches): the four You_feel feel lines
                      (the confused / hallucinating arms included);
                      a cursed scroll only disintegrates; the walk
                      gates on ``sblessed || wornmask || LOADSTONE``
                      (coins skipped, the scroll hides itself only
                      when quan == 1); the CONFUSED reader runs C's
                      ``blessorcurse(obj, 2)`` lottery (an already-
                      BUC item returns draw-free) and clears
                      ``bknown`` UNCONDITIONALLY; the unconfused
                      reader uncurses every cursed item -- silently,
                      as C's uncurse() does
- SCR_CONFUSE_MONSTER seffect_confuse_monster (src/read.c 1399-1452):
                      the non-human / cursed direct confusion, the
                      already-confused arms (the purple-glow refresh or
                      the blessed cure), and the umconf hit-charge arm

                      SKIP: read.c 1399-1452 -- needs scroll-discovery -- the already_known / learnscrolltyp disclosure split (the demo items are fully known)
                      SKIP: read.c 1416-1417 -- needs blind-variant -- the refresh arm's Blind tingle line (the port's blind half is live; the Invisible half of altfeedback is not)
                      SKIP: read.c 1420-1421 -- needs blind-variant -- the blessed cure arm's Blind line
- SCR_SCARE_MONSTER   seffect_scare_monster (src/read.c 1454-1487):
                      the per-visible-monster wake-and-flee / scare
                      walk, the pet-excluded laugh counter, and the two
                      You_hear tails (the port's MessageEvents -- no
                      sound-effect system)
- SCR_TELEPORTATION   seffect_teleportation -> scrolltele (src/
                      teleport.c), on the walkable floor-tile set
                      (rules.teleport_to_floor -- the same dungeon
                      tile check the demo's trap / monster placement
                      uses)

    SKIP: read.c 2015-2033 -- needs level-system -- the confused / cursed level_tele() arm (the demo is single-level)

- SCR_LIGHT           seffect_light (src/read.c 1741-1786) + litroom
                      (read.c 2491-2636): the not-confused arm
                      lights the room (Tile.lit radius 9 blessed /
                      5 plain + the "A lit field surrounds you!" /
                      "You are surrounded by darkness!" lines and the
                      vision recalc; lightdamage's gremlin arm is a
                      named no-op -- no polymorph state), and the
                      CONFUSED reader summons PM_YELLOW_LIGHT (plain /
                      blessed) or PM_BLACK_LIGHT (cursed) around the
                      hero -- the G_GONE species sparkle arm first.
                      litroom's dousing walk is ported over
                      snuff_lit (its artifact-light arm is a named
                      skip); the blessed artifact-light walk is a
                      named skip too; initedog (no tameness) and the
                      gremlins / rogue / Sunsword / Punished arms are
                      named skips too (the module docstring lists
                      them)

- SCR_CREATE_MONSTER seffect_create_monster (src/read.c 1608-1625):
                      the create_critters lottery -- the confused
                      reader calls it with PM_ACID_BLOB, the cursed
                      one merely gets a bigger crowd (1 + 12, plus a
                      lost rn2(73) lottery's rnd(4)), the count as C
                      computes it; the makemon module's create_critters
                      does the spawn walk at the hero's feet and its
                      known answer feeds nothing (no scroll-discovery
                      system, and the appearance layer is the makemon
                      module's named skip).

    SKIP: read.c 1608-1625 -- needs scroll-discovery -- the gk.known = TRUE sighting bookkeeping (1621)

- SCR_EARTH          seffect_earth (src/read.c 1919-1974) +
                     drop_boulder_on_monster / drop_boulder_on_player
                     (read.c 2294-2411): the 3x3 boulder walk (x-outer /
                     y-inner, the ``!scursed`` gate, the
                     isok / closed_door / IS_OBSTRUCTED / IS_AIR /
                     not-the-hero's-square gates), the confused reader's
                     rock-pile swap (BOULDER -> ROCK, ``rn1(5, 2)``
                     stones per pile), the hero's own hit (``dmgval *
                     quan``, the hard-helmet cap at 2 and its two lines),
                     the landing chain (flooreffects -> place_object ->
                     stackobj) and the ``wake_nearto(4 * 4)`` noise.
                     C's ``has_ceiling`` / rogue / endgame gate is a
                     named simplification (every level answers "has a
                     ceiling", the throw.py toss_up precedent), and
                     ``avoid_ceiling`` is always FALSE (not a quest), so
                     the plain "rumbles above/around you!" line is the
                     live arm; ``gk.known`` / ``sokoban_guilt``, the
                     engulf / steed arms and the glyph displays are
                     named skips

    SKIP: read.c 1919-1974 -- needs level-system -- the Is_rogue_level / has_ceiling / In_endgame gate (every level answers has-ceiling; the throw.py toss_up precedent)
    SKIP: read.c 1937-1949 -- needs vtense -- the avoid_ceiling avalanche / materialize line arm (always-FALSE here, not a quest)
    SKIP: read.c 1951-1952 -- needs sokoban -- the gk.known / sokoban_guilt bookkeeping

- SCR_FIRE           seffect_fire (src/read.c 1851-1917) + explode
                    (src/explode.c 199-700, the SCROLL_CLASS / AD_FIRE
                    subset): the confused-reader arms (the underwater
                    vaporize a named skip -- no water; the fire-resist
                    pretty-fire / feel-warmth lines; the burn-your-hands
                    arm with its monstunseesu and the losehp 1), and
                    the not-confused tower of flame -- the damage
                    lottery `dam = (2 * (rn1(3, 3) + 2 * cval) + 1) / 3`
                    (blessed x5, the getpos prompt -- the front-end
                    asks through scroll_coord_prompt and the answer
                    rides ReadCommand.coord), the scroll
                    consumed FIRST (C's useup(otmp) before the effect --
                    the port's useupall inside the effect, the caller
                    skips the second useup), and the 3x3 explosion:
                    "Boom!", the per-square caught-in / resists lines,
                    the fire damage through the DamageEvent choke point
                    (resist -> half, the cold-resist vs fire double,
                    the monster-death kill-XP hook), the hero's
                    burnarmor, and the noise wake.

                    PLAN-EXPLODE-PURE (Wave 87): `_seffect_fire` and
                    `explode_fire` are EFFECT-YIELDING GENERATORS --
                    the seen-res bookkeeping rides `SeenResEvent`s,
                    the burnarmor a `BurnArmorEvent`, every damage a
                    bare `DamageEvent`; `read_scroll` (the doread entry
                    point) drives the effect with `run_effects`.  C's
                    other explode callers (the exploding-bug / ball /
                    cylinder traps, burning oil) are named skips with
                    their own waves.

- explode (generic)  explode_generic (src/explode.c 199-700, the
                    TRAP_EXPLODE / AD_MAGM subset): the port's general
                    3x3 blast walk, parameterised by C's olet -- the
                    caller supplies the "str" (the caught-in / resists
                    name) and the killer string; C's own olet table
                    (str + adtyp, 314-352) and explosionmask's
                    AD_MAGM arms (78-81 / 38-41) ride the port's
                    ``_MON_RESISTS`` / ``_HERO_PROPS`` choke-point
                    tables.  The port's only generic caller today is
                    the magical-trap dig (traps.MAGICAL_TRAP_TYPES --
                    C's digging a magical trap sets it off,
                    dig.c 918-921); the burning-oil / broken-wand /
                    cancellation-zap callers stay named skips.

- explode (monster)  mon_explodes (src/explode.c 1022-1071) + explode
                    (src/explode.c 199-700, the AD_PHYS / MON_EXPLODE
                    subset) + the death hook's AT_BOOM arm
                    (mondied -> corpse_chance, mon.c 3184-3268): the
                    gas spore's death explosion.  The damage dice are
                    C's exactly (`damn ? d(damn, damd) : d(mlevel+1,
                    damd)`), the blast is CENTRED ON THE SPORE (the
                    spore is already dead -- C kills it BEFORE the
                    blast, 1053-1058), the caught-in / resists lines
                    read the monster's own name ("gas spore's
                    explosion"), and the hero's arm keeps C's gates:
                    the Invulnerable "You are unharmed!" line, the
                    PHYS life-tube halving (Maybe_Half_Phys), the
                    caught-in line and the "explosion" killer name.
                    Named skips: the engulf / grab / steed arms, the
                    hallucination name shuffle (do_hallu), the
                    engulfer_explosion_msg arms, zap_over_floor (the
                    terrain half), destroy_items / ignite_items /
                    golemeffects and the shop billing.  The trap /
                    oil / wand callers land with their own waves.
                    PLAN-EXPLODE-PURE (Wave 87): `mon_explodes` and
                    `explode_monster` are EFFECT-YIELDING GENERATORS;
                    `monster_death_effects` is one too and RETURNS
                    C's corpse_chance answer -- `rules.apply_damage`'
                    death hook drives it with `run_effects`, so a spore
                    killed by ANOTHER monster's blast explodes through
                    the same driver (the old list-on-list `events +=`
                    would have leaked a list into the stream).

    SKIP: mon.c 3184-3268 -- needs corpse -- the death hook's corpse_chance / mondied frame (corpse_chance 3185-3254, mondied 3257-3268; the port's hook carries the AT_BOOM arm only)
    SKIP: read.c 1679-1720 -- needs edog -- seffect_taming's food / edog halves and the setmangry anger bookkeeping (the ported subset is core.tame's)
    SKIP: read.c 1722-1739 -- needs genocide -- the STUB seffects dispatch arm (NotImplementedError today)
    SKIP: read.c 1830-1848 -- needs amnesia -- the STUB seffects dispatch arm (NotImplementedError today)
    SKIP: read.c 1871-1873 -- needs water -- seffect_fire's Underwater vaporize arms (confused AND not-confused)
    SKIP: read.c 1875-1875 -- needs display -- seffect_fire's shieldeff(u.ux, u.uy) glyph
    SKIP: read.c 1894-1896 -- needs scroll-discovery -- the blessed "This is a scroll of fire!" disclosure (and learnscrolltyp at 1868-1869)
    SKIP: read.c 1911-1911 -- needs slime -- burn_away_slime (timeout.c 447-453) on the tower-of-flame arm
    SKIP: read.c 1983-1983 -- needs scroll-discovery -- seffect_punishment's gk.known = TRUE

- SCR_PUNISHMENT    seffect_punishment (src/read.c 1976-1989) +
                     punish (read.c 3019-3063, the ball & chain):
                     the confused / blessed "You feel guilty." arm,
                     the worn-ball "gets heavier" levy arm (the
                     ``Punished`` read is the W_BALL slot scan --
                     C's ``uball != 0``), and the fresh-punishment
                     arm -- the "being punished" line, the chain and
                     the heavy iron ball made, addinv'd and setworn
                     (the C slot bits W_CHAIN / W_BALL, prop.h 126-
                     127, now ported; C's placebc floor placement is
                     the display half, a named skip -- the pack-scan
                     stand-in keeps the levy arm reachable), and the
                     amorphous / whirly / unsolid hero's "appears,
                     then falls away" arm (dropy of a fresh ball).
                     C's ``gk.known`` and the ``angrygods`` NULL-sobj
                     caller (the only one that ever hits the reuse
                     arm -- no scroll reaches it) are named skips

    SKIP: read.c 3019-3063 -- needs punishment-ball -- punish's reuse_ball HEAVY_IRON_BALL arm (3023-3024, 3043's dropy) and the u.uswallow deferral (3057)

- SCR_CHARGING      seffect_charging (src/read.c 1789-1828) +
                    recharge (read.c 730-1009) + stripspe / p_glow1 /
                    p_glow2 / p_glow3 (read.c 652-686) + wand_explode
                    (read.c 2414-2458): the confused-reader energy arms
                    ("You feel charged up!" / "discharged." -- the
                    ``d(6/4, 4)`` lottery and the uen / uenmax overflow
                    rule), and the sane reader's charge pick.  The
                    getobj("charge", charge_ok, ...) collapse (decision
                    5): the first CARRIED, CHARGEABLE item in pack order
                    (charge_ok's ladder -- a wand, an identified charged
                    ring, or a chargeable non-weptool tool -- or any
                    other item, the feeling-of-loss arm).  recharge's
                    WAND arm is complete (the cancel undo, the
                    ``n^3 > rn2(343)`` explosion lottery, the
                    ``rn1(5, lim - 4)`` / ``rnd`` top-up, the wish cap,
                    the three glow lines, wand_explode's dice); the
                    TOOL arm is complete (the recharged counter, the
                    bell / magic marker / magic flute families, the
                    stripspe cursed arm); the RING arm (802-834) is
                    complete too (the Wave-128 rung: the destruction
                    lottery ``spe > rn2(7) || spe <= -5`` -- the
                    pulsate-explode line, ``Ring_gone`` (the port's
                    ``useup`` clears the slot through ``setnotworn``)
                    and ``rnd(3 * abs(spe))`` "exploding ring"
                    damage, or the ``spins (counter)clockwise`` line
                    with the Ring_off -> ``spe += s`` -> Ring_on
                    dance over the worn mask); ``charge_ok``'s ring
                    rung (``oc_charged && dknown && oc_name_known``)
                    feeds the pick; the six tool cases that need
                    ported state (charged rings, oil lamps, crystal
                    ball, horn of plenty, bag of tricks, can of
                    grease) are named skips (recharge falls through
                    to the feeling-of-loss line);
                    C's ``already_known`` / ``learnscroll`` / ``useup``
                    sobjp dance is the port's read-line discipline
                    (the caller consumes).

    SKIP: read.c 729-1009 -- needs identification -- recharge's six state-hungry tool cases (896-976: oil lamp / brass lantern / crystal ball / horn of plenty / bag of tricks / can of grease); the port answers them C's not_chargable line
    SKIP: read.c 666-686 -- needs display -- p_glow1-3's hcolor colour words (the port drops the colour word)
    SKIP: read.c 795-799 -- needs shop-billing -- recharge's #if 0'd shop bill update (dead in C too)
    SKIP: read.c 2414-2458 -- needs option-system -- wand_explode's !chg "suddenly" zapping-caller arm and the exercise(A_STR) tail (attrib.c 488-518)

- SCR_TAMING        seffect_taming -> core.tame (src/read.c 1679-1720
                    + 1044-1064, dog.c 1146-1286's scroll subset):
                    the bd=1/5 neighbourhood walk (the confused reader's
                    wider net), `maybe_tame`'s SLEEP_RES resist gate
                    (the isshk exception) and `tamedog`'s gates (the
                    Medusa / wantsarti refusal, the rnd(10) tamer
                    lottery, the shopkeeper pacify, the structure gate,
                    the AT_WEAP re-wield tail).  The module's docstring
                    names the skips (the food / edog halves, the
                    setmangry anger bookkeeping).

    SKIP: dog.c 1146-1286 -- needs edog -- tamedog's edog / food halves and the setmangry anger bookkeeping (core.tame's subset is the scroll path)

- SCR_IDENTIFY      seffect_identify (src/read.c 2055-2100) +
                    identify_pack / fully_identify_obj / identify
                    (src/invent.c 2618-2786) + learnscrolltyp (read.c
                    57-66): the scroll uses itself up FIRST (C:
                    useup(sobj) before the disclosure), the confused /
                    cursed-unknown "You identify this as an identify
                    scroll." / "This is an identify scroll." lines, the
                    cval lottery (blessed or ``!scursed && !rn2(5)``
                    -> rn2(5); 0 = the whole pack) and the pack walk.
                    The target prompt is the decision-5 collapse (the
                    first cval unidentified items in pack order).  The
                    identification machinery (not_fully_identified /
                    set_cknown_lknown and the Item bknown / rknown /
                    lknown flags) lives in core.invent.

The stinking-cloud scroll landed with Wave 131 (the gas-cloud /
region machinery: core.region -- create_gas_cloud / run_regions /
inside_gas_cloud / expire_gas_cloud + the read.c do_stinking_cloud
core, the getpos prompt the decision-5 collapse of the hero's own
square).  The genocide and amnesia scrolls landed with Wave 129:

- SCR_GENOCIDE      seffect_genocide (src/read.c 1722-1739) +
                    do_genocide's ported core (read.c 2827-3017): the
                    disclosure line, the G_GENOD | G_NOCORPSE marking,
                    kill_genocided_monsters (read.c 2620-2636 -- the
                    port's mongone stand-in), the cursed "sent in"
                    summon arm (rnd(3,4) makemons at the hero's feet
                    and the census-delta line) and the self-genocide
                    arm (uhp = -1 through the DeathEvent choke point,
                    the "genocidal confusion" killer string).  The
                    blessed do_class_genocide stays a named skip; the
                    getlin prompt collapse is the decision-5 standing
                    collapse (the first G_GENO species of the level
                    band for a plain read, a free rndmonst() pass for
                    the cursed one; "none" and the 5-try refusal stay
                    unreachable).  The self-genocide arm's Unchanging
                    exemption (read.c 2929-2931) landed with Wave 136.
                    C's adjalign / polyself / rehumanize / done() /
                    livelog arms are named skips (the ledger rows
                    below).
- SCR_AMNESIA       seffect_amnesia (src/read.c 1830-1848): the Maud
                    ladder and the "releases itself" hallucination
                    override; C's forget() walk is a named skip (no
                    spells, no skills -- the exercise tail is the
                    module's standing no-op, PLAN-EXPERIENCE.md).
- SCR_STINKING_CLOUD seffect_stinking_cloud (src/read.c 1991-2003) +
                    do_stinking_cloud (3083-3106) + core.region's gas
                    cloud (region.c 1181-1309's creation, 1046-1165's
                    expiry / per-turn effect, 413-458's run_regions):
                    the disclosure line, the blessed / cursed size and
                    damage (15 + 10 * bcsign / 8 + 4 * bcsign), the
                    breadth-first growth with C's shuffle draws, the
                    enveloped line, the per-turn hero / monster ladders
                    and the thick-cloud dissipation.  The getpos prompt
                    is live (scroll_coord_prompt + the COORD question);
                    C's can_center_cloud / display_stinking_cloud_
                    positions helpers landed as can_center_cloud (the
                    highlight half is the display's).

(the magic-mapping scroll landed with Wave 126's map overlay --
``seffect_magic_mapping`` -> core.detect.do_mapping, read.c
2102-2154; the gold- and food-detection scrolls -- ``seffect_gold_detection``
-> gold_detect / ``seffect_food_detection`` -> food_detect, detect.c
334+ / 478+ -- are NOT one-liners despite PLAN-INVENT phase E's note:
C's marking is built on the map-object display machinery --
clear_stale_map / map_object / strange_feeling -- which landed with
Wave 120's detection-map group; the scrolls themselves landed in
Waves 120-121),
monster generation (create / taming / genocide), the map-object
display half (magic mapping), the level
system (fire / earth / light / teleport variants), ...

Simplifications (documented, not bugs):

The Wave-105 marking pass (BATCH 2): every named skip above became one
verified ``SKIP: <c file> <span> -- needs <machinery> -- <what>`` row
below (the ledger ``tools/list_skips.py`` lists and
``tests/test_skip_markers.py`` gates).  Every span was re-derived from
``nethack_index/symbols/`` (read.c's own index plus the blast / death /
tail sites read in the C clone); the rows correct the handful of spans
the prose had stale (noted in CHANGES.md Wave 105).  The rows are ONE
line each -- a wrapped row's note is silently truncated (the Wave-104
lesson).

SKIP: read.c 618-642 -- needs scroll-discovery -- doread's learnscroll / trycall disclosure bookkeeping and the blessed destroy-armor / fire / charging scrolls' "This is a scroll of X!" lines (the port's demo items are fully known)
SKIP: read.c 666-686 -- needs display -- p_glow1-3's hcolor colour words (the port drops the colour word)
SKIP: read.c 743-745 -- needs shop-billing -- recharge's cancel undo is ported; a billed wand's reprice (costly_alteration) is not
SKIP: read.c 795-799 -- needs shop-billing -- recharge's #if 0'd shop bill update (dead in C too)
SKIP: read.c 896-976 -- needs tool-state -- recharge's six state-hungry tool cases (oil lamp / brass lantern -- no lamplit / oil, crystal ball, horn of plenty, bag of tricks, can of grease); the port answers them C's not_chargable line
SKIP: read.c 1002-1005 -- needs tool-state -- recharge's not_chargable feeling-of-loss line (the port's live fall-through IS this arm)
SKIP: read.c 1044-1064 -- needs edog -- maybe_tame's SLEEP_RES gate is ported in core.tame; the edog / hunger-state halves of the tame walk are not
SKIP: read.c 1200-1290 -- needs conf-erode-flip -- seffect_enchant_armor's confused erodeproof flip branch (the module's documented drop)
SKIP: read.c 1352-1353 -- needs scroll-discovery -- seffect_destroy_armor's gk.known / trycall identify split
SKIP: read.c 1367-1380 -- needs getobj-prompt -- the blessed getobj("destroy armor") choice collapse (decision 5: the first-piece disintegration)
SKIP: read.c 1374-1375 -- needs scroll-discovery -- the blessed "This is a scroll of destroy armor!" disclosure
SKIP: read.c 1416-1417 -- needs blind-variant -- seffect_confuse_monster's blind tingle line (the port's blind half is live; the Invisible half of altfeedback is not)
SKIP: read.c 1420-1421 -- needs blind-variant -- seffect_confuse_monster's blessed cure blind line
SKIP: read.c 1466-1470 -- needs mfrozen -- seffect_scare_monster's wake arm (the port has no mfrozen / mcanmove pair; mflee / sleeping / stuck cleared)
SKIP: read.c 1477-1486 -- needs sound-effect -- the You_hear wailing / laughter tails (the port's MessageEvents)
SKIP: read.c 1515-1579 -- needs quiver -- seffect_remove_curse's uswapwep / uquiver auxiliary-slot arms (1526-1548; the port has no quiver)
SKIP: read.c 1553-1553 -- needs leash -- the in-use-leash wornmask arm (the port has no leash)
SKIP: read.c 1554-1569 -- needs shop-billing -- the shop water repricing arms (alter_cost / costly_alteration)
SKIP: read.c 1575-1576 -- needs scroll-discovery -- the learnscrolltyp(SCR_REMOVE_CURSE) bookkeeping
SKIP: read.c 1589-1595 -- needs display -- the steed-saddle glow line (Yobjnam2 / hcolor("amber"); the bknown write rides it)
SKIP: read.c 1601-1604 -- needs utrap-type -- seffect_remove_curse's buried-ball clasp tail (buried_ball_to_freedom; no TT_BURIEDBALL state)
SKIP: read.c 1605-1605 -- needs display -- seffect_remove_curse's update_inventory() (invent.c 2822-2851; the renderer redraws every frame)
SKIP: read.c 1621-1621 -- needs scroll-discovery -- seffect_create_monster's gk.known = TRUE on a sighting
SKIP: read.c 1627-1677 -- needs shop-billing -- seffect_enchant_weapon's billed-item reprice (chwepon's alter_cost is ported in core.shk; the scroll's own bill arms are not)
SKIP: read.c 1722-1739 -- needs genocide -- seffect_genocide (the demo never carries it; NotImplementedError today)
SKIP: read.c 1749-1756 -- needs polymorph -- seffect_light's lightdamage(sobj, TRUE, 5) gremlin-form arm (zap.c 3039-3070) and its gk.known half
SKIP: read.c 1758-1783 -- needs edog -- the per-light initedog (dog.c 44-88), msleeping = 0 and newsym on the summoned lights
SKIP: read.c 1789-1828 -- needs getobj-prompt -- seffect_charging's getobj("charge", ...) prompt collapse (decision 5) and its already_known / learnscroll / useup sobjp dance
SKIP: read.c 1807-1810 -- needs display -- the confused-charge arm's disp.botl flag
SKIP: read.c 1830-1848 -- needs amnesia -- seffect_amnesia's forget() walk (NotImplementedError today)
SKIP: read.c 1871-1873 -- needs water -- seffect_fire's Underwater vaporize arms (both the confused and the not-confused ones)
SKIP: read.c 1875-1875 -- needs display -- seffect_fire's shieldeff(u.ux, u.uy) glyph
SKIP: read.c 1894-1896 -- needs scroll-discovery -- the blessed "This is a scroll of fire!" disclosure (and learnscrolltyp at 1868-1869)
SKIP: read.c 1911-1911 -- needs slime -- burn_away_slime (timeout.c 447-453) on the tower-of-flame arm
SKIP: read.c 1928-1929 -- needs level-system -- seffect_earth's Is_rogue_level / has_ceiling / In_endgame gate (every level answers has-ceiling; the throw.py toss_up precedent)
SKIP: read.c 1937-1949 -- needs vtense -- the avoid_ceiling avalanche / materialize line arm (upstart + vtense inflection; always-FALSE here, not a quest)
SKIP: read.c 1951-1952 -- needs sokoban -- gk.known / sokoban_guilt bookkeeping
SKIP: read.c 1983-1983 -- needs scroll-discovery -- seffect_punishment's gk.known = TRUE
SKIP: read.c 2639-2821 -- needs genocide -- do_class_genocide: the wizard `*` eliminate-all arm (2706-2718), the livelog / vampshifted / polyself / rehumanize tails (2739-2766), the update_inventory (2751) and the feel_dead / gameover half (2759-2764); the class prompt, the counts and the wipe / death arms are ported (answer channel)
SKIP: read.c 2855-2890 -- needs genocide -- do_genocide's prompt ladder's second-and-later '[enter ...]' suffix and the 5-try exhaustion (the first pass is ported; the front-end re-asks on a refusal line)
SKIP: read.c 2892-2896 -- needs display -- do_genocide's 'Such creatures ...' line prints, but the re-prompt loop is the front-end's (the port answers one pass)
SKIP: read.c 2909-2912 -- needs alignment -- do_genocide's human / demon adjalign arms (no alignment system)
SKIP: read.c 2914-2928 -- needs alignment -- the thunderous-voice divine refusal (the port prints the refusal line; the voice / Deaf gate and SetVoice are not ported)
SKIP: read.c 2939-2948 -- needs polymorph -- the hallucination name shuffle (do_hallu)
SKIP: read.c 2969-2993 -- needs experience -- the killplayer death tail's done(GENOCIDED) / delayed_killer / rehumanize arms (the port dies through the DeathEvent; no cause-of-death table)
SKIP: read.c 2995-2995 -- needs display -- do_genocide's update_inventory (the renderer redraws every frame)
SKIP: read.c 3008-3016 -- needs vtense -- the "Sent in" line's plural / singular inflection (the port prints the plural form always)
SKIP: read.c 2008-2012 -- needs blind-variant -- seffect_blank_paper's Blind "don't remember" line (the port's single line)
SKIP: read.c 2015-2033 -- needs level-system -- seffect_teleportation's confused / cursed level_tele() arm (the demo is single-level; the plain scrolltele collapse)
SKIP: detect.c 413-474 -- needs map-display -- gold_detect's outgoldmap arm (cls / per-object map_object / browse_map / map_redisplay; the port repaints through docrt)
SKIP: detect.c 69-134 -- needs map-display -- C's map browsing helpers (unconstrain_map / reconstrain_map / map_redisplay / browse_map / map_monst): the port's memory carries no detection overlay
SKIP: detect.c 955-990 -- needs map-display -- display_trap_map (trap_detect's map half; sense_trap's seen+glyph half IS ported in core.detect)
SKIP: detect.c 1032-1077 -- needs chest-trap -- trap_detect's chest / buried / door trap arms (detect_obj_traps; no chest / door trap memory -- the findone arms' skip)
SKIP: potion.c 1461-1476 -- needs beginner-option -- strange_feeling's flags.beginner generic line and the dknown trycall (the scroll-discovery rows carry the call)

SKIP: detect.c 1371-1444 -- needs map-display -- show_map_spot / do_mapping's display tail (room_discovered #overview memory 1417-1418; unconstrain_map / browse_map / map_redisplay / flush_screen -- the port's renderer reads the memory)
SKIP: read.c 2147-2149 -- needs map-display -- seffect_magic_mapping's notice_mon_off / notice_mon_on pair around do_mapping (display-side bookkeeping; the port has no monster-on-map display state)
SKIP: read.c 2157-2189 -- needs mail -- seffect_mail (no mail / quest-mail system)
SKIP: read.c 2338-2338 -- needs lifesaving -- drop_boulder_on_player's Maybe_Half_Phys life-tube arm
SKIP: read.c 2364-2364 -- needs display -- drop_boulder_on_monster's invisible-monster map update (map_invisible)
SKIP: read.c 2408-2408 -- needs display -- drop_boulder_on_monster's newsym (the renderer redraws every frame)
SKIP: read.c 2414-2458 -- needs option-system -- wand_explode's !chg "suddenly" zapping-caller arm and the exercise(A_STR) tail (attrib.c 488-518)
SKIP: read.c 2543-2567 -- needs display -- litroom's blessed artifact-light walk (Sunsword / gold scales)
SKIP: read.c 2578-2617 -- needs ball-chain -- litroom's Punished ball-and-chain arms and the rogue-level whole-room loop / Sunsword spot-light arm
SKIP: read.c 2620-2634 -- needs polymorph -- litroom's gremlins list walk (the light-damages-gremlins tail that pairs with lightdamage)
SKIP: read.c 3019-3063 -- needs punishment-ball -- punish's reuse_ball HEAVY_IRON_BALL arm (3023-3024, 3043's dropy) and the u.uswallow deferral (3057)
SKIP: teleport.c 848-915 -- needs level-system -- scrolltele's learnscroll disclosure half and the level-teleport callers (the port rides rules.teleport_to_floor)
SKIP: mon.c 3197-3202 -- needs lich-quests -- corpse_chance's Vlad / LICH "body crumbles into dust" arm (no lich quest rows in the port)
SKIP: mon.c 3246-3253 -- needs corpse -- corpse_chance's corpse-drop lottery (the port has no corpse items; make_corpse mon.c 563-941 unported)
SKIP: mon.c 4410-4414 -- needs display -- wake_nearto's wake_msg / STRAT_WAITMASK meditation-wake halves (the port rides the sleep-clear StatusEvent)
SKIP: explode.c 25-115 -- needs full-olet -- explosionmask's full olet / adtyp table (the port's _MON_RESISTS / _HERO_PROPS carry the AD_FIRE / AD_PHYS / AD_MAGM subsets)
SKIP: explode.c 314-352 -- needs full-olet -- explode's olet-derived adstr / adtyp table (the port's callers pass the str and killer directly)
SKIP: explode.c 355-449 -- needs display -- explode's explmask pre-pass, tmp_at glyphs, sparkle-shield animation and the Soundeffect / "You hear a blast" arm
SKIP: explode.c 378-381 -- needs invisible-state -- explode's map_invisible / unmap_invisible update (display.c 377-385)
SKIP: explode.c 454-588 -- needs engulf -- explode's monster walk: engulfing_u / u.usteed / inside_engulfer arms, zap_over_floor (zap.c 5154-5511), destroy_items / ignite_items / burnarmor / golemeffects, seemimic, do_hallu name shuffle, shop billing
SKIP: explode.c 490-501 -- needs hallucination -- explode's per-square do_hallu explosion-name shuffle (rndmonnam)
SKIP: explode.c 503-504 -- needs engulf -- engulfer_explosion_msg (explode.c 117-179) on an engulfing monster
SKIP: explode.c 555-585 -- needs engulf -- explode's DEADMONSTER xkilled / monkilled arms (the port rides apply_damage's death path); the survivor setmangry (mon.c 4273-4327) is PORTED (Wave 144, monmove.setmangry) -- the explode wiring lands with the monster walk
SKIP: explode.c 590-683 -- needs option-system -- explode's hero arm: Maybe_Half_Phys life-tube halving (611-612), destroy_items / ugolemeffects (617-619), the grabbing double-damage (620-625) and monstseesu_ad bookkeeping (636-639)
SKIP: explode.c 641-680 -- needs death-text -- explode's killer-text / "It is fatal." / done() arms (the port rides apply_damage's death path with the source string)
SKIP: explode.c 693-699 -- needs wake-nearby -- explode's trailing wake_nearto (the port's sleep-clear stand-in; C's wake_msg / strategy halves are display / strategy)
SKIP: do_wear.c 3318-3336 -- needs worn-learn -- disintegrate_cursed_armor's makeknown half of adj_abon (the port's adj_abon carries no knowledge bookkeeping)
SKIP: wield.c 922-1053 -- needs worm-crysk -- chwepon's worm-tooth / crysknife transformation, the cursed tin-opener weld branch and the artifact / magicbane clues (the module's documented drops)

- no blind / confused / hallucinating reader variants beyond the ones
  the confuse-monster and remove-curse scrolls read themselves
  (blind / confused / hallucinating); C's `altfeedback` Invisible half
  is a named skip (no invisible state).  C's alternate-outcome
  branches (the confused destroy-armor erodeproof flip, the confused
  armor/weapon erodeproof flip, the cursed-teleport level teleport, ...)
  are dropped
- destroy armor: C's ``gk.known`` bookkeeping (doread's learnscroll /
  trycall split, read.c 636-642) and the blessed scroll's
  "This is a scroll of destroy armor!" disclosure (1374-1375) are
  named skips -- the port's scroll item carries no fine otyp and no
  scroll-discovery system exists, so the demo items are fully known;
  the fire scroll's ``learnscrolltyp`` (1868-1869) and blessed
  "This is a scroll of fire!" (1895-1896) skip with them, and C's
  ``already_known`` otyp test collapses to the port's "demo items are
  fully known" rule;
- fire / explode: the blessed scroll's controlled centre is asked
  through the COORD question (scroll_coord_prompt); an out-of-range
  answer is C's "try to reach too far, get burned" reset to the
  hero's own square (1902-1906); C's ``shieldeff`` glyph display, the
  ``tmp_at`` explosion glyphs, ``burn_away_slime`` (no slime),
  ``ignite_items`` / ``destroy_items`` / ``golemeffects`` (no
  item-destruction machinery yet -- the zap.py named skips), the
  engulf / grab / steed arms, the hallucination name shuffle
  (do_hallu), the ``engulfer_explosion_msg`` arms and the shop
  billing are named skips; C's invisible-target map update
  (378-381) is skipped with the rest of the invisible state.
  C's ``exercise(A_STR/CON, FALSE)`` on the failure arms is a named
  skip (no exercise system).  C's corpse drop (mondied ->
  ``make_corpse``) is a named skip -- the port has no corpse items;
  the gas-spore hook (``monster_death_effects``) carries the boom
  arm only.  C's ``Half_physical_damage`` (the life-tube option) is
  a named skip -- no option system (the wand_explode precedent):
  Maybe_Half_Phys is the plain damage.
- the blessed teleport's controlled destination is asked through the
  COORD question (teleport.scrolltele_prompt); C's travelcc pre-
  suggested cursor square (887-891) is a named skip (no iflags.travelcc)
- no conduct / livelog / discovery bookkeeping (makeknown / exercise /
  trycall); demo items are fully known
- enchant weapon: the worm-tooth <-> crysknife transformation, the
  cursed tin-opener weld branch and the artifact / magicbane clues are
  dropped (none of them is in the demo)
- enchant armor: the dragon-scales -> scale-mail merge is dropped (no
  dragon scales in the demo); the elven test is by table name (the
  ported Object row carries no OC_ELVEN flag; every C elven armor is
  named "elven ...")
- remove curse: C's saddle/steed case (1581-1597 -- no steed), the
  `Punished` / `unpunish` and the buried-ball tails (1599-1604 -- no
  ball & chain), the shop water repricing (1554-1555, 1565-1569, 1568
  -- no shop), the `learnscrolltyp` bookkeeping (1575-1576 -- no
  scroll-discovery system) and the uswapwep / uquiver auxiliary-slot
  special cases (1526-1548 -- the port has no quiver) are named skips;
  the wornmask stands in as C's `owornmask & ~(W_BALL | W_ART |
  W_ARTI)` positive mask (the demo's worn bits are the armor /
  accessory / weapon slots); the scroll hides itself from its own scan
  (C skips it when its quantity is 1)
- charging: C's `already_known` / `learnscroll(sobj)` disclosure and
  its `useup(sobj); *sobjp = 0` (the "disappears" message was already
  delivered) are the port's read-line discipline -- the caller's line
  and useup ARE C's; C's `getobj("charge", charge_ok, ...)` prompt is
  decision 5's collapse (the first carried, chargeable item in pack
  order, the getobj picklist discipline); C's `costly_alteration`
  (the shop repricing of a stripped / decharged item) skips with the
  shop billing; C's `charge_ok` ring rung (`oc_charged` rings with
  dknown + oc_name_known) is unreachable until the identification
  system lands; the RING arm of `recharge` and the six tool cases that
  need ported state (oil lamps / lanterns -- no `Item.lamplit` / oil,
  crystal ball, horn of plenty, bag of tricks, can of grease) are
  named skips -- recharge answers them with C's not_chargable line;
  C's `exercise(A_STR, FALSE)` of wand_explode skips with the rest

- the `some_armor` / `chwepon` monster-facing C generality is kept
  (functions over `Monster`), so the mon.c port reuses them
- confuse monster: C's `u.umconf` hit-charge counter is ported as the
  field it is (the scroll writes it; the melee drain landed in Wave
  274 -- core.uhitm's nohandglow / _hmon_hitmon's 1911-1918 arm).
  C's
  `hcolor(NH_RED / NH_PURPLE)` colour words are literals here (fixed
  colours, not object-dependent): "glow purple" / "red glow" / "red"

- spellbooks: reading one goes to `study_book` (spell.c 468-620 --
  C's `doread` hands every SPBOOK_CLASS object to it, read.c 609-611)
  instead of seffects(): the `read_book` entry below adds the spell to
  the hero's spell memory (`You.spells`, C: svs.spl_book[]), collapsed
  to C's `learn()` (spell.c 356-463) -- one study per read, the
  spellbook is NEVER used up, the `spestudied` counter / the
  MAX_SPELL_STUDY fade / the cursed `cursed_book` / the polymorphed
  books are named skips, and C's multi-turn `nomul` occupation and the
  dull-book sleep arm collapse to one turn (no occupations in the demo
  read path yet).  A monster reader gets C's silly_thing refusal
  (read.c 558-561: the getobj prompt is the hero's)

Draw-order discipline: every rng draw is an inline `_rn2()` / the
`rules.roll` rnd() site, in C order, so SeqRng tests audit the C
branches one for one.  No draw happens for a scroll that produces no
effect branch (plain +1 enchants, an unconfused remove curse, blank
paper) -- and the confused remove curse spends its dice through
`mkobj.blessorcurse`, one chance die per gated item plus a second die
only when the flip lands (C's order).

PLAN-ITEMS phase 0 (the group's to-do list; every span verified
against nethack_index/symbols/read.json) -- the text tables and the
read-command residue the port's `read_scroll` does not carry:

  SKIP: read.c 365-577 -- needs read-arms -- doread's pre-seffects arms (fortune cookie, shirt / apron / candy, dunce cap, credit card, marker, coins, Orb of Fate) and the Blind gate; the text tables (88-312) are ported
  SKIP: read.c 628-642 -- needs scroll-discovery -- doread's confused / hallucination screw-up lines and the learnscroll / trycall disclosure
  SKIP: read.c 57-76 -- needs scroll-discovery -- learnscrolltyp / learnscroll (the disclosure bookkeeping; no scroll-discovery system)
    SKIP: read.c 3082-3106 -- needs getlin -- do_stinking_cloud's create_particular parse (the #create-monster / stinking-cloud text; no text prompt)
  SKIP: read.c 3137-3409 -- needs wizard -- create_particular's 5-try getlin ladder (3372-3409) and the y_n force prompt (3268-3272); create_particular_parse / create_particular_creation are ported (the wizard `*` / random arm reads World.wizard, always False in the demo)
"""

from __future__ import annotations

from dataclasses import dataclass

from typing import Any, Generator, List, Optional, Tuple

from . import ball, mkobj, objects_defs, weapon
from .drop import dropy, flooreffects
from .events import (
    BurnArmorEvent,
    DamageEvent,
    DeathEvent,
    DiscoveryEvent,
    Event,
    MessageEvent,
    SeenResEvent,
    StatusEvent,
)
from .experience import more_experienced
from .hacklib import dist2, is_blind, is_confused, is_hallucinating
from .hacklib_inflection import an, makeplural, s_suffix
from .invent import (
    delobj,
    identify_pack,
    stackobj,
    type_name_known,
    useup,
    useupall,
)
from .items import wielded_of
from .mondata import (
    M_SEEN_FIRE,
    amorphous,
    is_whirly,
    noncorporeal,
    passes_walls,
    resists_cold,
    resists_fire,
    resists_magm,
    resists_sleep,
    unsolid,
)
from .monst_defs import (
    AD_FIRE,
    AT_BOOM,
    G_EXTINCT,
    G_GENO,
    G_GONE,
    G_GENOD,
    G_NOCORPSE,
    S_HUMAN,
)
from .objects import (
    O,
    ObjClass,
    ObjType,
    Prop,
    W_ARMC,
    W_ARM,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMOR,
    W_ACCESSORY,
    W_ARMS,
    W_ARMU,
    W_BALL,
    W_CHAIN,
    W_RINGL,
    W_RINGR,
    W_WEP,
    object_type,
)
from .rings import ring_off, ring_on
from .objnam import doname, xname
from .props import has_property
from .rules import process_events, roll, run_effects, teleport_to_floor
from .mklev import cvt_sdoor_to_door
from .vision import can_see, do_clear_area, vision_recalc
from .types import (
    MM_NOMSG,
    NO_MINVENT,
    DamageType,
    Item,
    Monster,
    MmFlags,
    ObjectType,
    Pos,
    ScrollType,
    SpellMem,
    SpellType,
    MAXSPELL,
    TerrainType,
    World,
    is_obstructed,
    is_stwall,
    you,
)
from .doors import closed_door
from .throw import ceiling
from . import worn
from .weapon import WT_IRON_BALL_INCR

# C: objclass.h -- the enchantment clamp
SPE_LIM = 99
# ------------------------------------------------------------
# The read.c text tables (88-312) -- C's strings verbatim.
# The port has no shirt / apron / candy-bar reader arms yet (the
# doread entry's pre-seffects arms stay named skips); these tables
# land now so the arms are pure lookups when the prompt layer does.
# C's o_id hash reads world.birth as ubirthday and a stable hash of
# Item.id as o_id (the port has no o_id field -- see _oid).
# ------------------------------------------------------------

MAX_ERODE = 3  # C: obj.h 129


def _oid(item: Item) -> int:
    """C: obj->o_id -- the item's identity number.  The port's Item
    has no o_id field (its id is a string); a stable hash of it
    stands in, so a given item always reads the same table row."""
    return sum(ord(ch) for ch in item.id)


def erode_obj_text(world: World, item: Item, text: str, rng) -> str:
    """C: erode_obj_text (read.c 88-97): the erosion wipe -- degrade
    ``strlen(text) * erosion / (2 * MAX_ERODE)`` characters of the
    text, seeded by ``o_id ^ ubirthday`` in C; the port's
    wipeout_text takes the rng instead (its seeded branch is a
    named skip)."""
    erosion = weapon.greatest_erosion(item)
    if erosion:
        from .engrave import wipeout_text

        cnt = len(text) * erosion // (2 * MAX_ERODE)
        return wipeout_text(text, cnt, rng)
    return text


TSHIRT_TEXT: List[str] = [
    "I explored the Dungeons of Doom and all I got was this lousy T-shirt!",
    "Is that Mjollnir in your pocket or are you just happy to see me?",
    "It's not the size of your sword, it's how #enhance'd you are with it.",
    "Madame Elvira's House O' Succubi Lifetime Customer",
    "Madame Elvira's House O' Succubi Employee of the Month",
    "Ludios Vault Guards Do It In Small, Dark Rooms",
    "Yendor Military Soldiers Do It In Large Groups",
    "I survived Yendor Military Boot Camp",
    "Ludios Accounting School Intra-Mural Lacrosse Team",
    "Oracle(TM) Fountains 10th Annual Wet T-Shirt Contest",
    "Hey, black dragon!  Disintegrate THIS!",
    "I'm With Stupid -->",
    "Don't blame me, I voted for Izchak!",
    "Don't Panic",
    "Furinkan High School Athletic Dept.",
    "Hel-LOOO, Nurse!",
    "=^.^=",
    "100% goblin hair - do not wash",
    "Aberzombie and Fitch",
    "cK -- Cockatrice touches the Kop",
    "Don't ask me, I only adventure here",
    "Down with pants!",
    "d, your dog or a killer?",
    "FREE PUG AND NEWT!",
    "Go team ant!",
    "Got newt?",
    "Hello, my darlings!",
    "Hey!  Nymphs!  Steal This T-Shirt!",
    "I <3 Dungeon of Doom",
    "I <3 Maud",
    "I am a Valkyrie.  If you see me running, try to keep up.",
    "I am not a pack rat - I am a collector",
    "I bounced off a rubber tree",
    "Plunder Island Brimstone Beach Club",
    "If you can read this, I can hit you with my polearm",
    "I'm confused!",
    "I scored with the princess",
    "I want to live forever or die in the attempt.",
    "Lichen Park",
    "LOST IN THOUGHT - please send search party",
    "Meat is Mordor",
    "Minetown Better Business Bureau",
    "Minetown Watch",
    "Ms. Palm's House of Negotiable Affection--A Very Reputable House Of Disrepute",
    "Protection Racketeer",
    "Real men love Crom",
    "Somebody stole my Mojo!",
    "The Hellhound Gang",
    "The Werewolves",
    "They Might Be Storm Giants",
    "Weapons don't kill people, I kill people",
    "White Zombie",
    "You're killing me!",
    "Anhur State University - Home of the Fighting Fire Ants!",
    "FREE HUGS",
    "Serial Ascender",
    "Real men are valkyries",
    "Young Men's Cavedigging Association",
    "Occupy Fort Ludios",
    "I couldn't afford this T-shirt so I stole it!",
    "Mind flayers suck",
    "I'm not wearing any pants",
    "Down with the living!",
    "Pudding farmer",
    "Vegetarian",
    "Hello, I'm War!",
    "It is better to light a candle than to curse the darkness",
    "It is easier to curse the darkness than to light a candle",
    "rock--paper--scissors--lizard--Spock!",
    "/Valar morghulis/ -- /Valar dohaeris/",
    "Asidonhopo once said: the namesake of my enemy is my enemy",
]


def tshirt_text(world: World, item: Item, rng) -> str:
    """C: tshirt_text (read.c 99-188) -- ``shirt_msgs[o_id % SIZE]``,
    then the erosion wipe."""
    return erode_obj_text(world, item, TSHIRT_TEXT[_oid(item) % len(TSHIRT_TEXT)], rng)


HAWAIIAN_MOTIF: List[str] = [
    "flamingo",
    "parrot",
    "toucan",
    "bird of paradise",
    "sea turtle",
    "tropical fish",
    "jellyfish",
    "giant eel",
    "water nymph",
    "plumeria",
    "orchid",
    "hibiscus flower",
    "palm tree",
    "hula dancer",
    "sailboat",
    "ukulele",
]


def hawaiian_motif(world: World, item: Item) -> str:
    """C: hawaiian_motif (read.c 190-222) -- the motif hash is
    ``o_id ^ ubirthday`` (world.birth), the tourist-shirt extra
    randomness."""
    return HAWAIIAN_MOTIF[(_oid(item) ^ world.birth) % len(HAWAIIAN_MOTIF)]


HAWAIIAN_DESIGN: List[str] = [
    "purple",
    "yellow",
    "red",
    "blue",
    "orange",
    "black",
    "green",
    "abstract",
    "geometric",
    "patterned",
    "naturalistic",
]


def hawaiian_design(world: World, item: Item) -> str:
    """C: hawaiian_design (read.c 224-252) -- the background hash is
    ``o_id ^ ~ubirthday`` (C's deliberately different hash), the
    text is ``"<plural motif> on <an background>"``."""
    bg = HAWAIIAN_DESIGN[
        (_oid(item) ^ (~world.birth & 0xFFFFFFFF)) % len(HAWAIIAN_DESIGN)
    ]
    return f"{makeplural(hawaiian_motif(world, item))} on {an(bg)}"


APRON_TEXT: List[str] = [
    "Kiss the cook",
    "I'm making SCIENCE!",
    "Don't mess with the chef",
    "Don't make me poison you",
    "Gehennom's Kitchen",
    "Rat: The other white meat",
    "If you can't stand the heat, get out of Gehennom!",
    "If we weren't meant to eat animals, why are they made out of meat?",
    "If you don't like the food, I'll stab you",
    "I am an alchemist; if you see me running, try to catch up...",
]


def apron_text(world: World, item: Item, rng) -> str:
    """C: apron_text (read.c 254-282) -- ``apron_msgs[o_id % SIZE]``,
    then the erosion wipe."""
    return erode_obj_text(world, item, APRON_TEXT[_oid(item) % len(APRON_TEXT)], rng)


CANDY_WRAPPER_TEXT: List[str] = [
    "",
    "Apollo",
    "Moon Crunchy",
    "Snacky Cake",
    "Chocolate Nuggie",
    "The Small Bar",
    "Crispy Yum Yum",
    "Nilla Crunchie",
    "Berry Bar",
    "Choco Nummer",
    "Om-nom",
    "Fruity Oaty",
    "Wonka Bar",
]


def candy_wrapper_text(item: Item) -> str:
    """C: candy_wrapper_text (read.c 296-301) -- the wrapper is the
    spe-indexed table row (the modulo is C's bullet-proofing)."""
    return CANDY_WRAPPER_TEXT[item.spe % len(CANDY_WRAPPER_TEXT)]


def assign_candy_wrapper(item: Item, rng) -> None:
    """C: assign_candy_wrapper (read.c 304-312) -- a candy bar gets a
    wrapper ``1 + rn2(SIZE - 1)`` (skipping the blank row 0)."""
    # C tests otyp == CANDY_BAR (the table row); the port's coarse
    # ObjectType has no candy member, so the otyp test is the check
    # (an otyp of 0 -- an untyped item -- is never a candy bar)
    if item.otyp == int(O.CANDY_BAR):
        item.spe = 1 + _rn2(rng, len(CANDY_WRAPPER_TEXT) - 1)


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1.

    SeqRng / Rng provide rn2 directly; the demo's random.Random does
    not, so the fallback is the 0-based duck-typed randint the port
    already uses everywhere (core.hunger / core.worn / core.mkobj)."""
    return rng.rn2(n) if hasattr(rng, "rn2") else rng.randint(0, n - 1)


def _find_scroll(world: World, monster_id: str, item_id: str) -> Optional[Item]:
    item = world.items.get(item_id)
    if item is None or item.otype != ObjectType.SCROLL or item.carrier != monster_id:
        return None
    return item


def _book_name(book: Item) -> str:
    """C: OBJ_NAME(objects[book->otyp]) in splname's quoted form.

    The port's `Item.name` carries the row's name (the demo kit's books
    are named "book of magic missile"), so the quoted form drops a
    leading "book of" -- splname reads C's own "spellbook of magic
    missile", and the C line would double the word (the objnam.c 269
    precedent).  A hand-built fixture name stays as-is."""
    name = book.name
    if name.startswith("book of "):
        name = name[8:]
    return f'"{name}"'


def _yname(mon: Monster, item: Item) -> str:
    """C Yname2 / Yobjnam2 phrasing: "Your X" for the hero (the Y
    form is capitalised -- the line is sentence-initial), "name's X"
    for a monster."""
    if mon.is_hero:
        return f"Your {item.name}"
    return f"{mon.name}'s {item.name}"


def _cap_spe(item: Item) -> None:
    """C: cap_spe (src/read.c) -- enchantment clamped to +/-SPE_LIM."""
    if abs(item.spe) > SPE_LIM:
        item.spe = SPE_LIM if item.spe > 0 else -SPE_LIM


def _is_elven(item: Item) -> bool:
    """C: is_elven_armor / is_elven_weapon (obj.h: the OC_ELVEN bit).
    The ported Object row carries no OC_ELVEN flag, and every elven
    armor / weapon of the C table is named "elven ..."; the name test
    over the table row is the exact stand-in for the demo subset."""
    row = object_type(item.otyp)
    return row is not None and row.name.startswith("elven")


def some_armor(world: World, mon: Monster, rng) -> Optional[Item]:
    """C: some_armor (src/do_wear.c) -- the armor an enchant-armor
    scroll targets: the cloak, else the suit, else the shirt; a worn
    helmet, gloves, boots or shield then takes over 1/4 of the time,
    in that order (each C `!rn2(4)` is a 1/4 draw).  None when the
    actor wears no armor at all.

    SKIP: do_wear.c 2629-2653 -- needs worn-slots -- the C genericity (any worn mask); the port's which_armor covers the demo slots
    Draw note: a slot only draws when an earlier slot was already
    selected (C `!otmph` short-circuits) -- the draw order is the
    C order, auditable with SeqRng.
    """
    otmph = (
        worn.which_armor(world, mon, W_ARMC)
        or worn.which_armor(world, mon, W_ARM)
        or worn.which_armor(world, mon, W_ARMU)
    )
    for mask in (W_ARMH, W_ARMG, W_ARMF, W_ARMS):
        otmp = worn.which_armor(world, mon, mask)
        if otmp and (otmph is None or _rn2(rng, 4) == 0):
            # C: !rn2(4) -- 1/4 chance the new slot takes over
            otmph = otmp
    return otmph


def _destroy_wielded(world: World, mon: Monster, weapon: Item) -> None:
    """C: useupall(uwep) -- the weapon disappears; the W_WEP slot
    empties with it: useup -> useupall -> delobj runs setnotworn over
    the worn mask (PLAN-DROP phase C: the old Monster.wielded field
    and its hand-written clear are gone -- the bit is the slot)."""
    useup(world, mon.id, weapon)


# ------------------------------------------------------------
# The seffect_* handlers (C: the seffects() switch, src/read.c)
# ------------------------------------------------------------


def _seffect_blank_paper(world: World, actor: Monster) -> List[Event]:
    """C: seffect_blank_paper: "This scroll seems to be blank."  The
    scroll is NOT consumed (C: doread skips useup for
    SCR_BLANK_PAPER) -- the caller handles that split.

    SKIP: read.c 2005-2013 -- needs blind-variant -- C's Blind "don't remember there being any magic words" line (the port's single line)
    """
    return [MessageEvent("This scroll seems to be blank.")]


def _seffect_enchant_weapon(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_enchant_weapon (src/read.c) + chwepon (src/wield.c).

    The amount `s` of enchantment (C's formula, verbatim): -1 for a
    cursed scroll; with a weapon, 0-or-1 (`rn2(spe) == 0`) once the
    weapon is at spe >= 9, `rnd(3 - spe/3)` for a blessed scroll
    (C's truncating division), and the flat 1 otherwise.  chwepon
    applies it: the soft +5/-5 limit can evaporate the weapon (2/3 of
    the time when the sign pushes past it), the glow line, spe += s
    (the cap is the caller's _cap_spe), a positive enchantment
    uncurses, and the high-spe vibration clue.

    SKIP: read.c 1627-1677 -- needs shop-billing -- the billed-item reprice arms of C's seffect_enchant_weapon (chwepon's alter_cost is ported in core.shk)
    """
    weapon = wielded_of(world, mon.id)
    if weapon is None:
        # C: chwepon -> strange_feeling("Your hands twitch." /
        # "itch.") + useup -- the verb follows s's sign: a non-cursed
        # scroll gives amount 1 (twitch), a cursed one -1 (itch)
        return [
            MessageEvent("Your hands itch." if scroll.cursed else "Your hands twitch.")
        ]

    if scroll.cursed:
        s = -1
    elif weapon.spe >= 9:
        # C: (rn2(uwep->spe) == 0) -- usually 0, maybe 1
        s = 1 if _rn2(rng, weapon.spe) == 0 else 0
    elif scroll.blessed:
        # C: rnd(3 - uwep->spe / 3); int() truncates toward zero, as
        # C's integer division does
        s = roll(rng, 3 - int(weapon.spe / 3))
    else:
        s = 1

    events = _chwepon(world, mon, weapon, s, rng)
    _cap_spe(weapon)
    return events


def _chwepon(world: World, mon: Monster, weapon: Item, s: int, rng) -> List[Event]:
    """C: chwepon (src/wield.c), the scroll subset (the no-weapon
    branch is handled by the caller, as in C's structure).

    SKIP: wield.c 922-1053 -- needs worm-crysk -- chwepon's worm-tooth / crysknife transformation, the cursed tin-opener weld branch, the artifact / magicbane clues and the no-weapon strange_feeling verb split (the module docstring's drops)
    """
    # C: the soft limit -- a weapon pushed past +5 (or under -5) by
    # the sign of the enchantment evaporates, 2/3 of the time
    if ((weapon.spe > 5 and s >= 0) or (weapon.spe < -5 and s < 0)) and _rn2(
        rng, 3
    ) != 0:
        # C: rn2(3) != 0 -> useupall(uwep)
        name = _yname(mon, weapon)
        _destroy_wielded(world, mon, weapon)
        return [
            MessageEvent(f"{name} violently glows for a while " f"and then evaporates.")
        ]

    # C: the glow line (xtime: |s| == 1 -> "moment", else "while";
    # s == 0 -> "violently glow")
    xtime = "moment" if s * s == 1 else "while"
    verb = "violently glows" if s == 0 else "glows"
    name = _yname(mon, weapon)
    events: List[Event] = [MessageEvent(f"{name} {verb} for a {xtime}.")]

    weapon.spe += s
    if s > 0 and weapon.cursed:
        weapon.cursed = False  # C: chwepon uncurses on a positive enchant
    # C: alter_cost (wield.c) -- an enchanted item on a shop bill is
    # repriced (the EF_PAY half, core.shk); a no-op when not billed
    from .shk import alter_cost

    alter_cost(world, weapon, 0)

    # C: the elven / high-spe vibration clue (elven short-circuits the
    # draw, as C's is_elven_weapon test does)
    if weapon.spe > 5 and (_is_elven(weapon) or _rn2(rng, 7) == 0):
        # C: !rn2(7) -- 1/7 for the non-elven case
        events.append(MessageEvent(f"{name} suddenly vibrates " f"unexpectedly."))
    return events


def _seffect_enchant_armor(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_enchant_armor (src/read.c) + some_armor (src/
    do_wear.c), the non-confused subset.

    SKIP: read.c 1200-1290 -- needs conf-erode-flip -- the confused erodeproof flip branch and the blessed getobj choice (the module's documented drops; decision 5)
    """
    armor = some_armor(world, mon, rng)
    if armor is None:
        # C: strange_feeling("Your skin glows then fades.") + useup
        return [MessageEvent("Your skin glows then fades.")]

    row = object_type(armor.otyp)
    elven = _is_elven(armor)
    sblessed, scursed = scroll.blessed, scroll.cursed

    # C: elven armor vibrates warningly when enchanted beyond a limit
    # (elven 5, else 3) -- checked against the raw spe, signed by the
    # scroll, and it evaporates when the roll says so (C: rn2(s) != 0)
    s = -armor.spe if scursed else armor.spe
    if s > (5 if elven else 3) and _rn2(rng, s) != 0:
        name = _yname(mon, armor)
        worn.setnotworn(mon, armor)  # C: remove_worn_item
        useup(world, mon.id, armor)  # C: useup(otmp)
        return [
            MessageEvent(f"{name} violently glows for a while, " f"then evaporates.")
        ]

    # C: the base power -- 2 for spe -1..+0, 1 for +1..+2, 0 for
    # +3..+4, ...; C's (4 - s) / 2 is a truncating division
    s = int((4 - s) / 2)
    # C: elven / nonmagical armor is easier to enchant; blessed
    # scrolls are more effective
    if elven:
        s += 1
    if not row.magic:
        s += 1
    if sblessed:
        s += 1
    if s <= 0:
        s = 0
        if armor.spe > 0 and _rn2(rng, armor.spe) == 0:
            # C: !rn2(otmp->spe) -- the rare +1 (draw only when spe > 0)
            s = 1
    else:
        s = roll(rng, s)
    if s > 11:
        s = 11  # C: "unlikely but possible: avoids an overflow later"
    if scursed:
        s = -s

    # C: the glow line, then the BUC transfer, then spe += s
    xtime = "moment" if s * s <= 1 else "while"
    verb = "violently glows" if s == 0 else "glows"
    name = _yname(mon, armor)
    events: List[Event] = [MessageEvent(f"{name} {verb} for a {xtime}.")]
    if scursed and not armor.cursed:
        armor.cursed = True  # C: curse(otmp)
    elif sblessed and not armor.blessed:
        armor.blessed = True  # C: bless(otmp)
    elif not scursed and armor.cursed:
        armor.cursed = False  # C: uncurse(otmp)
    armor.spe += s
    _cap_spe(armor)
    # C: alter_cost (read.c) -- an enchanted item on a shop bill is
    # repriced (the EF_PAY half, core.shk); a no-op when not billed
    from .shk import alter_cost

    alter_cost(world, armor, 0)

    # C: the trailing "suddenly vibrate unexpectedly." clue (elven
    # short-circuits the draw, as C does)
    if armor.spe > (5 if elven else 3) and (elven or _rn2(rng, 7) == 0):
        events.append(MessageEvent(f"{name} suddenly vibrates " f"unexpectedly."))
    return events


def _seffect_destroy_armor(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_destroy_armor (src/read.c 1325-1397), the unconfused
    subset (the confused erodeproof flip is the module's named
    simplification).

    The target piece is C's ``some_armor(&gy.youmonst)`` -- the SAME
    pick the enchant-armor scroll uses (the cloak, else the suit, else
    the shirt, with the 1/4 slot take-overs).

    Cursed scroll + cursed piece (1354-1362): the vibration line, the
    ``spe >= -6`` degradation (spe -1; adj_abon's ABON half is
    computed, its makeknown half is worn.adj_abon), and
    ``make_stunned((HStun & TIMEOUT) + rn1(10, 10))`` -- the port's
    stun is a turn counter, so the C's-timeout addend drops and the
    duration is the single ``rn1(10, 10)`` draw (10..19 turns).

    Cursed scroll with a piece that is NOT cursed (1363): C calls
    ``disintegrate_arm(otmp)`` -- the TARGETED shape (only otmp is a
    candidate); the port passes the same target.  Cursed scroll with
    no piece at all: C's ``disintegrate_arm(NULL)`` would destroy
    anything worn, but some_armor answered NULL precisely because
    nothing is worn -- the port's guard keeps it a no-op.

    Non-cursed scroll (1367-1396), in C's gate order: the blessed
    choice (``otmp && blessed && count_worn_armor() > 1``) is C's
    getobj prompt -- decision 5 collapse: the pick has no port
    widget, and every piece is destroyable in the no-artifact subset,
    so the walk collapses to the plain (untargeted) disintegration of
    C's first-piece order.  A blessed scroll WITHOUT the choice (one
    piece or fewer worn) runs C's cursed-armor hunt (1294-1322 -- a
    RANDOM cursed piece, ``armors[rn2(idx)]``, C's gather order
    suit, cloak, helm, shield, gloves, boots, shirt); failing that,
    and the non-blessed scroll, ``destroy_arm()`` -- whose 0 answer
    is C's ``strange_feeling(sobj, "Your skin itches.")`` + useup
    (the caller's useup handles the scroll; C's exercise arms are
    named skips).

    SKIP: read.c 1324-1397 -- needs scroll-discovery -- the gk.known / trycall identify split (1352-1353) and the blessed "This is a scroll of destroy armor!" disclosure (1374-1375)
    SKIP: read.c 1324-1397 -- needs conf-erode-flip -- the confused erodeproof flip (the module's named simplification)
    SKIP: read.c 1367-1380 -- needs getobj-prompt -- the blessed getobj("destroy armor") choice (decision 5: the plain first-piece disintegration)
    """
    otmp = some_armor(world, mon, rng)

    if scroll.cursed:
        if otmp is not None and otmp.cursed:
            # C: pline("%s.", Yobjnam2(otmp, "vibrate"))
            events: List[Event] = [MessageEvent(f"{_yname(mon, otmp)} vibrates.")]
            if otmp.spe >= -6:  # C: otmp->spe >= -6
                otmp.spe += -1
                # C: adj_abon(otmp, -1) -- ABON is computed, so this
                # is the makeknown half (a worn GoD / HoB learns)
                events += worn.adj_abon(world, mon, otmp, -1)
            # C: make_stunned((HStun & TIMEOUT) + rn1(10, 10), TRUE)
            # -- the port's stun is a turn counter; the duration is
            # C's rn1(10, 10) = rn2(10) + 10 (10..19), the C's-timeout
            # addend dropped.  The StatusEvent rides the choke point:
            # process_events routes it to rules.apply_stun, which
            # applies the counter AND prints C's make_stunned talk
            # line ("You stagger...").
            events.append(StatusEvent(mon.id, "stun", _rn2(rng, 10) + 10))
            return process_events(world, events, rng)
        # C: disintegrate_arm(otmp) -- the TARGETED shape (maybe_destroy_
        # armor's `!atmp || atmp == armor`); with no piece at all C's
        # NULL call finds nothing (some_armor answered NULL because
        # nothing is worn), so the port's guard is a no-op too.
        if otmp is None:
            return []
        return worn.disintegrate_arm(world, mon.id, rng, target=otmp)

    # C: the blessed choice gate (otmp && blessed && count > 1) is the
    # getobj prompt -- decision 5 collapse (see the docstring)
    if scroll.blessed and worn.count_worn_armor(mon) > 1:
        return worn.disintegrate_arm(world, mon.id, rng)

    if scroll.blessed:
        cursed_armors = _cursed_armors(world, mon)
        if cursed_armors:
            # C: disintegrate_cursed_armor (1294-1322) -- a RANDOM
            # cursed piece; C's armors[] gather order is
            # suit, cloak, helm, shield, gloves, boots, shirt.
            idx = _rn2(rng, len(cursed_armors))
            target = cursed_armors[idx]
            return worn.disintegrate_arm(world, mon.id, rng, target=target)

    # C: destroy_arm() -- the 0 answer is strange_feeling("Your skin
    # itches.") + useup (potion.c 1461-1476); the caller's useup
    # consumes the scroll either way.
    events = worn.destroy_arm(world, mon.id, rng)
    if not events:
        events.append(MessageEvent("Your skin itches."))
    return events


def _cursed_armors(world: World, mon: Monster) -> List[Item]:
    """C: disintegrate_cursed_armor's gather (src/read.c 1300-1314):
    the cursed pieces among the seven armor slots, in C's armors[]
    order -- suit, cloak, helm, shield, gloves, boots, shirt."""
    out: List[Item] = []
    for mask in (
        W_ARM,
        W_ARMC,
        W_ARMH,
        W_ARMS,
        W_ARMG,
        W_ARMF,
        W_ARMU,
    ):
        it = worn.which_armor(world, mon, mask)
        if it is not None and it.cursed:
            out.append(it)
    return out


def _seffect_confuse_monster(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_confuse_monster (src/read.c 1400-1452).

    C's gates, in order:

    - non-human species OR a cursed scroll (1409-1412): outright
      confusion -- C's ``You_feel("confused.")`` when not already
      confused, then ``make_confused(HConfusion + rnd(100), FALSE)``
      (the timeout ADDS; the port passes the absolute sum through
      rules.apply_confusion's max()).  C's talk is FALSE, so nothing
      else prints.
    - already confused (1413-1424): a NON-blessed scroll refreshes --
      "Your hands begin to glow purple." (the tingle arm for the
      blind) + another ``HConfusion + rnd(100)``; a BLESSED scroll
      CURES -- "A red glow surrounds your head." (the faint-buzz arm)
      + ``make_confused(0L, TRUE)``, whose talk half is C's "You feel
      less confused now." (rules.apply_confusion's clear arm).
    - not confused (1425-1450): NO confusion is applied at all -- the
      scroll loads C's ``u.umconf``, the melee hit-charge counter
      (insight.c 1633: "a counter rather than a timeout"): +3 for the
      scroll class, plus ``rnd(2)`` (non-blessed) or ``rn1(8, 2)``
      (blessed), floored to 1 once umconf >= 40.  The line is the red
      glow ladder (the umconf arms distinguish "begin to glow" /
      "intensifies" / "a" / "an even more").  The counter's drain
      landed in Wave 274 (core.uhitm's nohandglow, uhitm.c
      6314-6337 + the 1911-1918 melee arm).

    The port's ``hands`` is C's ``makeplural(body_part(HAND))`` -- the
    hero always has two hands in the subset, so "hands" verbatim.
    ``altfeedback = Blind || Invisible``: the Invisible half is the
    module's named skip (no invisible state); the blind half is live.
    """
    sblessed, scursed = scroll.blessed, scroll.cursed
    confused = is_confused(mon)
    altfeedback = is_blind(mon)

    # C: gy.youmonst.data->mlet != S_HUMAN || scursed -- a non-human
    # (a monster reader, or a polymorphed hero) is confused outright;
    # so is ANY cursed scroll.  A flat-stat demo monster carries no
    # mdata, so it takes this arm too (C's data is never NULL).
    mlet = mon.mdata.mlet if mon.mdata is not None else None
    if mlet != S_HUMAN or scursed:
        events: List[Event] = []
        if not confused:
            # C: You_feel("confused.") -> "You feel confused."
            events.append(MessageEvent("You feel confused."))
        # C: make_confused(HConfusion + rnd(100), FALSE) -- the
        # timeout adds; rnd(100) == _rn2(rng, 100) + 1 (the house
        # draw discipline), and rules.apply_confusion's max() over the
        # absolute sum reproduces set_itimeout's overwrite
        events.append(
            StatusEvent(mon.id, "confusion", mon.confused + _rn2(rng, 100) + 1)
        )
        return process_events(world, events, rng)

    if confused:
        if not sblessed:
            # C: 1414-1418 -- the refresh: the glow line (tingle when
            # blind) + another rnd(100)
            events = [
                MessageEvent(
                    "Your hands tingle."
                    if altfeedback
                    else "Your hands begin to glow purple."
                )
            ]
            events.append(
                StatusEvent(mon.id, "confusion", mon.confused + _rn2(rng, 100) + 1)
            )
            return process_events(world, events, rng)
        # C: 1419-1424 -- the blessed cure: the head line +
        # make_confused(0L, TRUE); the talk line is apply_confusion's
        # clear arm ("You feel less confused now.")
        return process_events(
            world,
            [
                MessageEvent(
                    "A faint buzz surrounds your head."
                    if altfeedback
                    else "A red glow surrounds your head."
                ),
                StatusEvent(mon.id, "confusion", 0),
            ],
            rng,
        )

    # C: 1425-1450 -- the hit-charge arm: no confusion is applied; the
    # scroll loads u.umconf (the melee drain lands with the combat
    # wave).  C's incr starts at 3 for the SCROLL_CLASS -- the port
    # only calls this for scrolls, so the class term is the constant.
    if not sblessed:
        if altfeedback:
            msg = (
                "Your hands tingle even more."
                if you(mon).umconf
                else "Your hands tingle."
            )
        elif not you(mon).umconf:
            msg = "Your hands begin to glow red."
        else:
            msg = "The red glow of your hands intensifies."
        events = [MessageEvent(msg)]
        incr = 3 + _rn2(rng, 2) + 1  # C: 3 + rnd(2)
    else:
        if altfeedback:
            msg = (
                "Your hands tingle even more sharply."
                if you(mon).umconf
                else "Your hands tingle very sharply."
            )
        else:
            msg = (
                "Your hands glow an even more brilliant red."
                if you(mon).umconf
                else "Your hands glow a brilliant red."
            )
        events = [MessageEvent(msg)]
        incr = 3 + _rn2(rng, 8) + 2  # C: 3 + rn1(8, 2) = 3 + rn2(8) + 2
    # C: after a while, repeated uses become less effective
    if you(mon).umconf >= 40:
        incr = 1
    you(
        mon
    ).umconf += incr  # C: u.umconf += incr -- the melee drain is core.uhitm's nohandglow (Wave 274)
    return events


def _seffect_scare_monster(world: World, mon: Monster, scroll: Item) -> List[Event]:
    """C: seffect_scare_monster (src/read.c 1455-1487).

    The per-monster walk (C's fmon list -> the port's actor map; C's
    DEADMONSTER skip is the port's `alive` filter, the level filter is
    the port's flat-list discipline -- only THIS level's monsters
    answer the scroll):

    - a hero who CAN see the monster (C's `cansee(mx, my)`):
      - confused reader OR cursed scroll: the WAKE arm (1468-1470) --
        C clears mflee / mfrozen / msleeping and sets mcanmove.  The
        port has no mfrozen / mcanmove pair (a frozen monster is the
        `stuck` stand-in, kick.ghitm's precedent), so the wake clears
        mflee, sleeping and stuck; mcanmove = 1 has no field to write.
      - else the monster must not resist sleep (C's
        `resist(mtmp, sobj->oclass, 0, NOTELL)` -- the oclass is
        SCROLL_CLASS and C's resist() routes that class to the
        SLEEPRES bit, att.c 2040+): a sleeper resists and stays put;
        otherwise `monflee(mtmp, 0, FALSE, FALSE)` -- the port's
        monflee subset with C's fleetime 0: the UNTIMED flee (`!first
        || !mflee` is always true for first == FALSE, so the body runs;
        `!fleetime` zeroes mfleetim; fleemsg FALSE so NO "turns to
        flee" line prints), then mflee = 1 and the tail's
        mon_track_clear (C 528-529 -- the fleeing monster forgets its
        recent squares).  C's ustuck release and the Vrock gas cloud
        are named skips.
      - `!mtmp->mtame`: ct++ -- "pets don't laugh at you" (C 1473-
        1474).  Read off `Monster.mtame` (core.tame.tamedog is the
        writer, Wave 68), so a tame pet no longer counts as a witness:
        with only a pet in sight the tail says "in the distance".

    The tail (1477-1486): a SCARE scroll (C's `otyp == SCR_SCARE_
    MONSTER` -- the port's only caller) ALWAYS speaks, even with an
    empty room (ct == 0): the confused / cursed reader hears the sad
    wailing, the sane one the maniacal laughter, and the location word
    follows ct ("close by" with witnesses, "in the distance" without).
    C's Soundeffect pair is a named skip (no sound-effect system); the
    You_hear lines are the port's MessageEvents.

    SKIP: read.c 1466-1470 -- needs mfrozen -- the wake arm's mfrozen / mcanmove fields (the port clears mflee / sleeping / stuck)
    SKIP: read.c 1477-1486 -- needs sound-effect -- the You_hear tails (the port's MessageEvents)

    The whole walk and tail are DRAW-FREE (no rng parameter -- C
    spends none); a bare test world sees everything once `step` has
    run `vision_recalc` (C's moveloop recalc runs before rhack too).
    """
    scursed = scroll.cursed
    confused = is_confused(mon)
    ct = 0
    for other in world.actors.values():
        if other.is_hero or not other.alive:
            continue  # C: DEADMONSTER; the hero is not on C's fmon list
        if other.lev != world.lev:
            continue  # C: fmon is the CURRENT level's monster list
        if not can_see(world, other.pos):
            continue  # C: cansee(mtmp->mx, mtmp->my)
        if confused or scursed:
            # C: mflee = mfrozen = msleeping = 0; mcanmove = 1
            other.mflee = 0
            other.mfleetim = 0
            other.sleeping = 0
            other.stuck = 0
        elif not _resists_scare(other):
            _monflee_untimed(other, world)
        if not other.mtame:
            ct += 1  # C 1473-1474: pets don't laugh at you
    wail = confused or scursed
    events: List[Event] = [
        MessageEvent(
            f"You hear {'sad wailing' if wail else 'maniacal laughter'} "
            f"{'in the distance' if not ct else 'close by'}."
        )
    ]
    return events


def _resists_scare(mon: Monster) -> bool:
    """C: resist(mtmp, SCROLL_CLASS, 0, NOTELL) (att.c) -- the sleep
    resistance IS the scare resistance (the oclass routes to the
    SLEEPRES bit).  A flat-stat demo monster carries no mdata; C's
    data is never NULL, and the demo kinds all sleep-resist nothing,
    so the False default is C's answer for them."""
    if mon.mdata is None:
        return False
    return resists_sleep(mon)


def _monflee_untimed(mon: Monster, world: World) -> None:
    """C: monflee(mtmp, 0, FALSE, FALSE) (monmove.c 461-530), the
    scroll's fleetime-0 subset: `!first` makes the body run, `!fleetime`
    zeroes mfleetim (C: "don't lose untimed scare"), fleemsg FALSE
    prints NOTHING, mflee = 1, and the tail's `mon_track_clear` (C
    528-529 -- "ignore recently-stepped spaces when made to flee")
    drops the backtracking memory (the tracking wave, PLAN-TRACK.md).
    C's u.ustuck release (472-473, Wave 256) rides monmove.monflee's
    world head -- the release's events are DRAINED here (the scroll
    walk prints only the You_hear tail; C's expels lines ride the
    release itself and the walk's message shape keeps C's).

    SKIP: monmove.c 521-524 -- needs gas-cloud -- monflee's Vrock gas-cloud arm (create_gas_cloud over the flee trigger; no mspec_used timer in the port)
    """
    from .monmove import monflee  # local import: cycle breaker

    # monflee's bookkeeping IS the subset (mfleetim 0, mflee 1,
    # mon_track_clear) -- one call carries C's whole function.
    # C's seffect_scare walk is draw-free; the release's mnexto enexto
    # walk keeps its no-rng reduction (the engulfer stays put).
    release = monflee(mon, 0, False, False, world=world, rng=None)
    if release is not None:
        # C's release_hero events (the Wave-256 ustuck head)
        for _ in release:
            pass


def _seffect_remove_curse(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_remove_curse (src/read.c 1490-1606), ALL branches.

    The feel line (C's You_feel, pline.c 388-400 -- "You feel" + the
    arm): the sane reader "like someone is helping you.", the confused
    one "like you need some help.", the hallucinating one "in touch
    with the Universal Oneness." / "the power of the Force against
    you!" (the four-way gate 1500-1504; the port has no monster
    feel-line -- C's You_feel is you-only, so a monster reader would
    print the same you-line; the demo never reads one).

    A cursed scroll only disintegrates (1506-1508, the whole walk is
    the else); otherwise the inventory walk (C's nxto-preserving loop,
    1515-1579 -- the port's snapshot list is safe: blessorcurse / an
    uncurse move nothing between items):

    - COIN_CLASS items are skipped (1517-1519, "gold isn't subject to
      cursing and blessing");
    - the scroll hides itself from its own scan only when its quantity
      is 1 (1520-1523, the perm_invent discipline -- a stack stays on
      the list);
    - wornmask (C's `owornmask & ~(W_BALL | W_ART | W_ARTI)`, the
      demo's positive armor / accessory / weapon mask) gates the
      unconfused walk together with the scroll's own BUC: the item is
      eligible when ``sblessed || wornmask || LOADSTONE`` (1550-1553;
      C's in-use-leash arm a named skip -- no leash).  C's uswapwep /
      uquiver auxiliary-slot arms (1526-1548) are named skips (no
      quiver); C's gate is C's answer for the demo's items.

    The arms (1557-1577):

    - the CONFUSED reader: `blessorcurse(obj, 2)` (mkobj.c 1856-1869 --
      an already-BUC item returns BEFORE either die, draw-free; else
      one 1-in-2 chance die and, when it lands, a second 1-in-2 die --
      0 curses, 1 blesses), then ``obj->bknown = 0`` UNCONDITIONALLY
      (1559-1561 -- even when the lottery did nothing); the shop water
      repricing a named skip (no shop);
    - the unconfused reader: `uncurse(obj)` -- silently (mkobj.c
      1837-1852) -- for a cursed item; the `learnscrolltyp` bookkeeping
      (1575-1576) a named skip (no scroll discovery).

    The saddle/steed arm (1580-1597) is LIVE (Wave 280): the steed's
    saddle is treated as part of the hero's inventory -- a confused
    reading blessorcurse's it (mkobj.c 1856-1869) and clears bknown;
    an unconfused one uncurse's a cursed saddle.  The glow line
    ("Your <saddle> glows amber.") stays a named `display` row (C's
    Yobjnam2 / hcolor rendering); the buried-ball clasp tail
    (1601-1604) and `update_inventory` (1605) are named skips; the
    `Punished` arm (1599-1600) IS live: the port calls
    ``unpunish()`` (read.c 3066-3078, Wave 203).

    SKIP: read.c 1515-1579 -- needs quiver -- the uswapwep / uquiver auxiliary-slot arms (1526-1548; no quiver)
    SKIP: read.c 1553-1553 -- needs leash -- the in-use-leash wornmask arm
    SKIP: read.c 1554-1569 -- needs shop-billing -- the shop water repricing arms
    SKIP: read.c 1575-1576 -- needs scroll-discovery -- the learnscrolltyp(SCR_REMOVE_CURSE) bookkeeping
    SKIP: read.c 1589-1595 -- needs display -- the steed-saddle glow line (Yobjnam2 / hcolor("amber"); the bknown write rides it)
    SKIP: read.c 1601-1604 -- needs utrap-type -- seffect_remove_curse's buried-ball clasp tail (buried_ball_to_freedom; no TT_BURIEDBALL state)
    SKIP: read.c 1605-1605 -- needs display -- update_inventory() (invent.c 2822-2851; the renderer redraws every frame)
    """
    confused = is_confused(mon)
    if is_hallucinating(mon):
        feel = (
            "the power of the Force against you!"
            if confused
            else "in touch with the Universal Oneness."
        )
    else:
        feel = (
            "like you need some help." if confused else "like someone is helping you."
        )
    events: List[Event] = [MessageEvent(f"You feel {feel}")]
    if scroll.cursed:
        events.append(MessageEvent("The scroll disintegrates."))
        return events
    sblessed = scroll.blessed
    for item in mon.inventory:
        # C 1517-1519: gold is not subject to cursing and blessing
        if item.oclass == int(ObjClass.COIN):
            continue
        # C 1520-1523: hide this scroll from itself so a known blessed
        # scroll does not lose its bknown when confused -- but only a
        # stack of one
        if item is scroll and item.quan == 1:
            continue
        # C 1524: wornmask = owornmask & ~(W_BALL | W_ART | W_ARTI) --
        # the demo's worn bits are the armor / accessory / weapon slots
        wornmask = item.owornmask & (W_ARMOR | W_ACCESSORY | W_WEP)
        # C 1550-1553: sblessed || wornmask || LOADSTONE (the in-use
        # leash arm a named skip -- no leash)
        is_loadstone = item.otyp == int(ObjType.LOADSTONE)
        if not (sblessed or wornmask or is_loadstone):
            continue
        if confused:
            # C 1557-1566: the lottery + the unconditional bknown clear
            mkobj.blessorcurse(rng, item, 2)
            item.bknown = False
        elif item.cursed:
            # C 1567-1570: uncurse(), silent; the learnscrolltyp half
            # (1575-1576) a named skip
            mkobj.uncurse(item)
    # C 1580-1597 (Wave 280): the steed's saddle, treated as part of
    # the hero's inventory.  Confused: blessorcurse + the unconditional
    # bknown clear; unconfused: uncurse a cursed saddle.  The glow
    # line (1589-1595) is the `display` row above; the bknown write
    # rides the glow branch, so it stays with the row.
    if you(mon).usteed is not None:
        from .objects import W_SADDLE as _W_SADDLE
        from .worn import which_armor as _which_armor

        steed = world.actors.get(you(mon).usteed or "")
        if steed is not None and not steed.is_hero:
            saddle = _which_armor(world, steed, _W_SADDLE)
            if saddle is not None:
                if confused:
                    mkobj.blessorcurse(rng, saddle, 2)
                    saddle.bknown = False
                elif saddle.cursed:
                    mkobj.uncurse(saddle)
    # C 1599-1600: a non-confused reading ends the punishment
    if ball.punished(world) and not confused:
        unpunish(world, mon)
    return events


def _seffect_light(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_light (src/read.c 1742-1786).

    Not confused (1749-1756): ``litroom(!scursed, sobj)`` lights or
    darkens the room, then a NON-cursed scroll calls
    ``lightdamage(sobj, TRUE, 5)`` -- which bites ONLY a gremlin-form
    hero (zap.c 3038-3070); the port has no polymorph state, so the
    call is the named no-op (C's ``gk.known = TRUE`` on its answer is
    bookkeeping, also skipped).

    Confused (1757-1784): the light- summon lottery.  A cursed scroll
    calls in PM_BLACK_LIGHT, any other the PM_YELLOW_LIGHT; when that
    species is G_GONE (genocide -- C's ``svm.mvitals[pm].mvflags &
    G_GONE``) the lights merely sparkle.  Otherwise C makes
    ``rn1(2, 3) + sblessed * 2`` lights AT the hero's square
    (``MM_EDOG | NO_MINVENT | MM_NOMSG``) and, when the hero can spot
    any of them, says "Lights appear all around you!".  The
    per-light ``initedog`` (no tameness -- a named skip; C's own
    comment says the point is tame lights that will not explode, and
    the port has no explosion either), ``msleeping = 0`` (the port's
    lights are born awake), and ``newsym`` (the display refresh; the
    renderer redraws every frame) are named skips.  ``mcan = TRUE``
    IS applied -- C's cancelled-lights state, and the field exists.

    SKIP: read.c 1749-1756 -- needs polymorph -- lightdamage's gremlin-form arm (zap.c 3039-3070) and its gk.known half
    SKIP: read.c 1758-1783 -- needs edog -- the per-light initedog (dog.c 44-88), msleeping = 0 and newsym on the summoned lights

    Draw order (C's, auditable with SeqRng): the ``rn1(2, 3)`` count
    first, then per makemon -- the gender roll (``rn2(2)`` for the
    neuter light rows), then ``newmonhp``'s ``d(1, 8)``.  The walk is
    otherwise draw-free; C's ``makemon`` NULL answer (no legal square)
    just skips that light.
    """
    events: List[Event] = []
    if not is_confused(mon):
        events += litroom(world, mon, on=not scroll.cursed, scroll=scroll)
        # C: lightdamage(sobj, TRUE, 5) -- the gremlin-form arm only
        # (zap.c 3049); no polymorph state in the port, so it is a
        # no-op and its gk.known half with it.
        return events

    from .makemon import makemon
    from .monst import MONS, PM_BLACK_LIGHT, PM_YELLOW_LIGHT

    pm = PM_BLACK_LIGHT if scroll.cursed else PM_YELLOW_LIGHT
    # C: svm.mvitals[pm].mvflags & G_GONE -- a genocided species
    # cannot be summoned
    if world.mon_state.mvitals[pm].mvflags & G_GONE:
        return [MessageEvent("Tiny lights sparkle in the air momentarily.")]
    numlights = _rn2(rng, 2) + 3 + (2 if scroll.blessed else 0)  # rn1(2, 3)
    sawlights = False
    for _ in range(numlights):
        ptr = MONS[pm]
        assert ptr is not None  # the light rows are in the table
        light = makemon(world, rng, ptr, mon.pos, MmFlags.EDOG | NO_MINVENT | MM_NOMSG)
        if light is None:
            continue  # C: the makemon NULL -- no legal square
        light.mcan = True
        if _mon_visible(world, light):
            sawlights = True  # C: canspotmon(mon) -- see the note below
    if sawlights:
        events.append(MessageEvent("Lights appear all around you!"))
    return events


def _mon_visible(world: World, mon: Monster) -> bool:
    """C: canspotmon -- the port's stand-in is ``display.mon_visible``
    ("the hero can see the square"), imported lazily the way
    detect.findit's does (the display layer reads the vision matrix;
    scrolls must not import it at module scope -- the one-way import
    rules)."""
    from .display import mon_visible

    return mon_visible(world, mon)


def _engulfing_u(world: World, mon: Optional[Monster]) -> bool:
    """C: engulfing_u(mon) (monst.h 261: ``u.uswallow && (u.ustuck ==
    (mon))``) -- is ``mon`` the engulfer that holds the hero right now?
    Wave 251: LIVE (the swallow state landed in Wave 250)."""
    if mon is None or not you(world.hero).uswallow:
        return False
    return you(world.hero).ustuck == mon.id


def _you_hear(world: World, text: str) -> Optional[MessageEvent]:
    """C: pline.c#You_hear (436-452) -- the "You hear ..." prefix
    ladder (the mcastu._you_hear shape: a deaf hero hears nothing, an
    unaware hero's line is the dream form)."""
    from .mcastu import _you_hear as _mcastu_you_hear

    return _mcastu_you_hear(world, text)


def litroom(
    world: World, mon: Monster, on: bool, scroll: Optional[Item] = None
) -> List[Event]:
    """C: litroom (src/read.c 2492-2636), the scroll subset.

    ``on`` lights the room, False (the cursed scroll) darkens it.  The
    radius is 9 for a BLESSED scroll, 5 otherwise (C's
    ``do_clear_area(u.ux, u.uy, blessed_effect ? 9 : 5, set_lit, ...)``
    -- both radii exist in the port's vision).  The message lines:

    - darkening (2504-2542): the carried-lamp dousing walk is ported
      over ``snuff_lit`` (the artifact-light arm -- ``artifact_light``
      / ``impact_arti_light`` -- is unported, so ``still_lit`` stays
      0 and the "The ambient light seems dimmer." arm is unreachable
      in this wave); the swallowed answer (Wave 256) is "It seems even
      darker in here than before."; the sighted answer is "You are
      surrounded by darkness!".
    - lighting (2543-2567): the blessed artifact-light walk a named
      skip (no Sunsword / gold scales); the swallowed arms are LIVE
      (Wave 256): a digesting engulfer reads "<Monnam>'s <stomach> is
      lit." (``s_suffix(Monnam)`` + ``mbodypart(ustuck, STOMACH)``),
      a whirly "shines briefly.", else "glistens."; the sighted line
      is "A lit field surrounds you!" (the ``no_op`` "briefly " arm is
      unreachable -- no underwater / water level).

    The C after that: the ``Punished`` ball-and-chain arms (2578,
    2616-2617 -- no ball & chain), the rogue-level whole-room loop and
    the Sunsword spot-light arm (2581-2600 -- no rogue level, no
    artifacts) are named skips, so the port always takes the
    ``do_clear_area`` branch.  C's ``vision_recalc(2)`` (2613) is the
    port's ``vision_recalc`` -- the port's vision treats everything
    lit (the no-light-sources STUB), so the visible effect here is
    the message lines plus the ``Tile.lit`` bookkeeping ``set_lit``
    does.  C's ``gv.vision_full_recalc`` flag and the ``gremlins``
    list walk (2620-2634 -- the light-damages-gremlins tail that
    pairs with lightdamage) are named skips: no gremlin list exists.

    SKIP: read.c 2517-2522 -- needs artifacts -- litroom's artifact-light arm (artifact_light / impact_arti_light: the wielded Sunsword / worn gold dragon scales arm; the port has no artifact_light, so still_lit stays 0 and the ambient-light line is unreachable)
    SKIP: read.c 2543-2567 -- needs display -- the blessed artifact-light walk (Sunsword / gold scales)
    SKIP: read.c 2578-2617 -- needs ball-chain -- the Punished ball-and-chain arms and the rogue-level loop / Sunsword spot-light arm
    SKIP: read.c 2620-2634 -- needs polymorph -- the gremlins list walk (pairs with lightdamage)
    """
    from .mondata import digests, is_whirly, mbodypart
    from .monst_defs import BodyPart
    from .steed import _monnam

    blessed_effect = scroll is not None and scroll.blessed
    events: List[Event] = []
    hero = world.hero
    ustuck: Optional[Monster] = None
    ustuck_id = you(hero).ustuck
    if you(hero).uswallow and ustuck_id is not None:
        ustuck = world.actors.get(ustuck_id)
    if on:
        if you(hero).uswallow:
            # C 2554-2563: the swallowed lighting arms (the blind
            # "no feedback" arm keeps the sighted gates below)
            if not is_blind(mon):
                if ustuck is not None and ustuck.mdata is not None:
                    if digests(ustuck.mdata):
                        events.append(
                            MessageEvent(
                                f"{s_suffix(_monnam(ustuck))} "
                                f"{mbodypart(ustuck.mdata, int(BodyPart.STOMACH))} is lit."
                            )
                        )
                    elif is_whirly(ustuck.mdata):
                        events.append(
                            MessageEvent(f"{_monnam(ustuck)} shines briefly.")
                        )
                    else:
                        events.append(MessageEvent(f"{_monnam(ustuck)} glistens."))
                elif ustuck is not None:
                    events.append(MessageEvent(f"{_monnam(ustuck)} glistens."))
        # C 2564-2567: the sighted "A lit field surrounds you!" line
        # (the no_op "briefly " arm is unreachable -- no underwater /
        # water level)
        elif not is_blind(mon):
            events.append(MessageEvent("A lit field surrounds you!"))
    else:
        # C 2504-2542: the carried-lamp dousing walk.  The port has no
        # artifact_light, so every lit item takes the snuff_lit arm and
        # still_lit stays 0 (the ambient-light line is C's shape, but
        # unreachable until the artifact-light half lands).
        from .apply import snuff_lit

        still_lit = 0
        for item in list(hero.inventory):
            if item.lamplit:
                # SKIP: read.c 2517-2522 -- needs artifacts -- the artifact_light / impact_arti_light arm (the wielded Sunsword / worn gold dragon scales arm)
                events += snuff_lit(world, item)[0]
                if item.lamplit:
                    still_lit += 1
        if not is_blind(mon):
            if still_lit:
                events.append(MessageEvent("The ambient light seems dimmer."))
            elif you(hero).uswallow:
                events.append(MessageEvent("It seems even darker in here than before."))
            else:
                events.append(MessageEvent("You are surrounded by darkness!"))
    # C 2499 + 2570-2572: no_op = (u.uswallow || Underwater ||
    # Is_waterlevel) -- the swallowed hero's clear-area walk is skipped
    if not you(hero).uswallow:
        # C 2602-2603: do_clear_area(radius 9 blessed / 5 plain) with
        # set_lit -- the port's set_lit writes Tile.lit (+ waslit
        # through the newsym bookkeeping) for every square in the area.
        # C's origin is u.ux/u.uy; the port's ``mon`` IS the reader.
        _clear_lit(world, world.hero, 9 if blessed_effect else 5, on)
    # C 2612-2613: the sighted vision recalculation (the port's
    # vision_recalc is the control-0 path; the control-2 redraw half
    # is the renderer's docrt)
    if not is_blind(mon):
        vision_recalc(world)
    return events


def _clear_lit(world: World, mon: Monster, radius: int, on: bool) -> None:
    """C's ``do_clear_area(..., set_lit, on ? &is_lit : 0)``: mark
    ``Tile.lit`` for on, clear it for off, over the hero's clear-line-
    of-sight area.  (C's set_lit also updates the waslit / vision
    bookkeeping per square; the port's vision treats everything lit --
    the no-light-sources STUB -- so the lit flag is the state.)"""

    def set_lit(x: int, y: int, arg: object) -> None:
        world.map.tiles[y][x].lit = bool(arg)

    do_clear_area(world, mon.pos, radius, set_lit, on)


def _seffect_create_monster(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_create_monster (src/read.c 1609-1625).

    The count: ``1 + ((confused || scursed) ? 12 : 0) + ((sblessed ||
    rn2(73)) ? 0 : rnd(4))``.  The ``rn2(73)`` lottery is evaluated
    ONLY on the plain scroll (a blessed one short-circuits and adds
    nothing); a losing roll adds ``rnd(4)`` (1..4).  The confused
    reader calls create_critters with ``&mons[PM_ACID_BLOB]`` --
    the acid blobs are the only thing it can create; the cursed
    reader merely gets a bigger crowd of random monsters.

    The effect prints NOTHING and applies no status of its own: the
    monsters simply appear (C's "a monster appears" layer is the
    makemon module's named skip -- MM_NOMSG is effectively always on),
    and C's ``gk.known = TRUE`` is scroll-discovery bookkeeping the
    port has no system for (a named skip).  ``create_critters`` does
    the spawn walk and answers whether the hero SAW any of them.

    SKIP: read.c 1608-1625 -- needs scroll-discovery -- the gk.known = TRUE sighting bookkeeping (1621)
    SKIP: read.c 1608-1625 -- needs appearance -- the "a monster appears" makemon message layer (MM_NOMSG is effectively always on)
    """
    from .makemon import create_critters
    from .monst import MONS, PM_ACID_BLOB

    confused = is_confused(mon)
    cnt = 1 + (12 if (confused or scroll.cursed) else 0)
    if not (scroll.blessed or _rn2(rng, 73) == 0):
        cnt += roll(rng, 4)  # C: rnd(4)
    ptr = None
    if confused:
        ptr = MONS[PM_ACID_BLOB]
        assert ptr is not None  # the acid blob row is in the table
    create_critters(world, rng, cnt, ptr, False)
    # C: if (create_critters(...)) gk.known = TRUE; -- no scroll-
    # discovery system, so the flag has no port destination
    return []


def _seffect_fire(
    world: World, mon: Monster, scroll: Item, rng, coord=None
) -> Generator[List[Event], List[Event], None]:
    """C: seffect_fire (src/read.c 1851-1917).

    The damage lottery (1862-1865): ``dam = (2 * (rn1(3, 3) + 2 * cval)
    + 1) / 3`` with C's ``cval = bcsign(sobj)`` -- a blessed scroll
    swings the roll up (cval +1), a cursed one down (cval -1).  The
    scroll is consumed FIRST (C's useup(otmp) at 1866, before the
    effect): the port's ``useupall`` does the whole-item removal here
    and the caller skips its own useup (the ``*sobjp = 0`` contract).

    Confused (1870-1890): the underwater vaporize a named skip (no
    water); a fire-resistant reader gets C's pretty-fire line (the
    ``shieldeff`` glyph display a named skip, ``monstseesu`` live) or
    the blind ``You_feel`` warmth; everyone else burns their hands --
    the ``monstunseesu(M_SEEN_FIRE)``, the losehp 1 and the burn line.
    The confused reader's scroll is consumed either way (C's useup ran
    before the branch).

    Not confused (1891-1916): the tower of flame.  A blessed scroll
    prints C's disclosure line (a named skip -- no scroll-discovery
    system, the destroy-armor precedent), multiplies ``dam`` by 5 and
    prompts for the explosion centre: the front-end asks through
    ``scroll_coord_prompt`` and hands the answer in as ``coord`` (None
    keeps the hero's own square).  C's ``can_center_cloud`` re-check
    (1902-1906) resets an out-of-range answer to the hero's square,
    and only a centre on the hero's own square (``u_at(cc)``, 1908)
    prints the "tower of flame" line (C's ``burn_away_slime`` a named
    skip -- no slime).  Then the 3x3 ``explode`` below, centred on
    ``cc``.

    AN EFFECT-YIELDING PRODUCER (PLAN-EXPLODE-PURE.md): the seen-res
    bookkeeping is a ``SeenResEvent``, the burn a bare ``DamageEvent``
    and the explosion delegates to ``explode_fire`` (a producer too)
    with ``yield from``; ``read_scroll`` (the doread entry point)
    drives this with ``core.rules.run_effects``.  The scroll
    consumption (C's useup at 1866 -- BEFORE the effect) stays a
    direct write: the item-movement channel is the standing exception.
    """
    from .mkobj import bcsign

    confused = is_confused(mon)
    cval = bcsign(scroll)
    dam = (2 * (_rn2(rng, 3) + 3 + 2 * cval) + 1) // 3  # rn1(3, 3)
    # C 1866-1867: useup(otmp); *sobjp = 0 -- consumed BEFORE the
    # effect, so read_scroll must not useup() a second time
    useupall(world, mon.id, scroll)
    if confused:
        # C 1871-1873: the Underwater arm is a named skip (no water)
        if has_property(world, mon, Prop.FIRE_RES):
            # C 1875-1882: shieldeff is display; monstseesu rides the
            # SeenResEvent (the driver applies it before the resume)
            yield [SeenResEvent(mask=M_SEEN_FIRE, learn=True)]
            if not is_blind(mon):
                yield [MessageEvent("Oh, look, what a pretty fire in your hands.")]
                return
            yield [MessageEvent("You feel a pleasant warmth in your hands.")]
            return
        # C 1884-1887: the burn-your-hands arm (losehp(1, "scroll of
        # fire", KILLED_BY_AN) -- the port's killer text rides the
        # source string)
        yield [SeenResEvent(mask=M_SEEN_FIRE, learn=False)]
        yield [
            MessageEvent("The scroll catches fire and you burn your hands."),
            DamageEvent(
                target=mon.id,
                amount=1,
                damage_type=DamageType.FIRE,
                source="scroll of fire",
            ),
        ]
        return

    # C 1862-1863: cc starts on the hero's own square
    cc: Pos = mon.pos
    # C 1894-1896: the blessed disclosure is a named skip (the
    # destroy-armor precedent); C 1897: dam *= 5
    if scroll.blessed:
        dam *= 5
        # C 1898-1906: the blessed getpos prompt -- the answer the
        # front-end asked (scroll_coord_prompt; None keeps the hero's
        # own square); an answer can_center_cloud refuses is C's "try
        # to reach too far, get burned" reset (1902-1906)
        if coord is not None:
            cc = (coord.x, coord.y)
        if not can_center_cloud(world, cc[0], cc[1]):
            cc = mon.pos
    # C 1908-1911: only a centre on the hero's own square prints the
    # tower-of-flame line (C's burn_away_slime a named skip -- no slime)
    if cc == mon.pos:
        yield [MessageEvent("The scroll erupts in a tower of flame!")]
    # C 1914-1915: explode(cc.x, cc.y, ZT_SPELL_O_FIRE, dam, SCROLL_CLASS,
    # EXPL_FIERY) -- the fire-scroll explosion subset (a producer)
    yield from explode_fire(world, mon, dam, rng, cc)


def _blast_covers(world: World, centre: Pos, pos: Pos) -> bool:
    """C: whether explode's 3x3 walk around ``centre`` reaches ``pos``
    -- the square is inside the blast AND passes the ``!isok``
    skip (explode.c 461-464 skips an off-map / stone-wall square)."""
    if abs(pos[0] - centre[0]) > 1 or abs(pos[1] - centre[1]) > 1:
        return False
    if not world.map.in_bounds(pos):
        return False
    return not is_stwall(world.map.tile_at(pos).typ)


def explode_fire(
    world: World, hero: Monster, dam: int, rng, centre: Optional[Pos] = None
) -> Generator[List[Event], List[Event], None]:
    """C: explode (src/explode.c 199-700), the SCROLL_CLASS / AD_FIRE
    subset -- the scroll of fire is the port's only explode caller
    today (the gas spore, the exploding traps and burning oil are
    named skips with their own waves).

    ``centre`` is C's explosion (x, y): the blessed scroll's getpos
    answer (the hero's own square when the caller passes none).  C's
    ``u_at(xx, yy)`` test (465-466) sets ``uhurt`` during the 3x3
    walk, so the hero's injury runs only when the hero's own square
    is a blast square.

    C's shape, kept: the 3x3 walk (row-major, i then j) with the
    out-of-bounds squares skipped (``!isok`` -> EXPL_SKIP); C does the
    MONSTERS first (454-456, "apply effects to monsters and floor
    objects first, in case the damage to the hero is fatal") and the
    hero LAST (590-683); the "Boom!" line (451-452 -- C's Soundeffect
    arm is scroll-exempt, so the blast is heard, not spoken); the
    per-square caught-in line (505-509, ``cansee``-gated); C's
    ``resist(mtmp, SCROLL_CLASS, 0, FALSE)`` (534) -- the magic-
    resistance lottery (``_resists_magic_blast``), the resist halving
    (538) and the cold-resists-fire double (549-550); the monster
    death through the port's DamageEvent choke point (the kill-XP
    hook rides it, source == hero id); the hero's own arm
    (``_hero_fire_intents``); and the noise wake (693-699,
    ``wake_nearto`` -- the port's sleep-clear StatusEvents over the
    heard radius).

    Named skips (the module docstring lists them): the glyph display
    (``tmp_at`` / ``show_glyph`` / the sparkle shield animation),
    ``zap_over_floor`` (the terrain half -- the fire rows are the
    named-empty TERRAIN_ZAPS anyway), ``burn_away_slime`` (no slimed
    state), the engulf / grab / steed arms, the shop billing and
    C's ``monstseesu_ad`` seen-resistance bookkeeping on the hero's
    hurt arm (the port's ``apply_damage`` choke point does not carry
    it; the confused scroll arm above does its own).

    Draw order: C spends exactly ONE draw here -- the ``resist()``
    magic-resistance lottery, per monster on a blast square, in the
    walk order (C's ``rn2(100 + alev - dlev)``).

    AN EFFECT-YIELDING PRODUCER (PLAN-EXPLODE-PURE.md): each square's
    caught-in / resists line and its ``DamageEvent`` are separate
    yields (the walk order is C's row-major one) and the driver
    (``core.rules.run_effects``, through ``_seffect_fire``) applies
    them before the walk resumes -- a later square's reads see the
    earlier victim's APPLIED world (C's shape: every effect is
    complete before the walk steps on, explode.c 454-456).
    """
    if centre is None:
        centre = hero.pos
    # C 451-452: the noise (the Soundeffect arm is scroll-exempt)
    yield [MessageEvent("Boom!")]
    # C 454-588: the monster half first, in the row-major walk
    for i in range(3):
        for j in range(3):
            pos = (centre[0] + i - 1, centre[1] + j - 1)
            if not world.map.in_bounds(pos) or is_stwall(world.map.tile_at(pos).typ):
                continue  # C: !isok(xx, yy) -> EXPL_SKIP
            mtmp = world.monster_at(pos)
            if mtmp is None or mtmp.is_hero:
                # C: m_at answers MONSTERS only (svl.level.monsters[],
                # which never holds the player), and a dead monster never
                # answers (C's DEADMONSTER, 372-373).  The port's
                # monster_at scans world.actors, hero included, so the
                # hero's own square is skipped here -- C gives it to the
                # uhurt arm below, not the monster half (answering it here
                # would double the hero's blast damage and print a
                # caught-in line C suppresses for this caller).
                continue
            if can_see(world, pos):
                yield [MessageEvent(f"{mtmp.name} is caught in the tower of flame!")]
            # C 511-515: destroy_items / burnarmor / ignite_items --
            # the pack burn runs BEFORE the EXPL_MON gate (the
            # itemdmg feeds the DamageEvent below).  The fire-resist
            # gate still skips the damage, not the pack burn.
            from .destroy import destroy_items, ignite_items

            itemdmg = yield from destroy_items(world, mtmp, AD_FIRE, dam, rng)
            yield [BurnArmorEvent(target=mtmp.id)]
            ignite_items(world, mtmp, rng)
            if mtmp.mdata is not None and resists_fire(mtmp):
                # C 517-526: EXPL_MON (explosionmask, 82-84) -- the
                # blast deals NO damage to a fire resistor (C's
                # golemeffects arm a named skip), and NO "resists" line
                # prints (that line is the ELSE branch's)
                continue
            if _resists_magic_blast(world, mtmp, rng):
                # C 534-538: resist() answered -- the line, then half
                if can_see(world, pos):
                    yield [MessageEvent(f"{mtmp.name} resists the tower of flame!")]
                mdam = (dam + 1) // 2
            else:
                mdam = dam
            # C 549-550: cold resistance doubles fire damage
            if mtmp.mdata is not None and resists_cold(mtmp):
                mdam *= 2
            # C 553: mhp -= mdam + itemdmg -- the destroy_items
            # collateral damage folds into the DamageEvent; the port's choke point
            # applies its OWN resist check (rules.apply_damage), which
            # agrees: a fire resistor never reaches this branch
            yield [
                DamageEvent(
                    target=mtmp.id,
                    amount=mdam + itemdmg,
                    damage_type=DamageType.FIRE,
                    source=hero.id,
                )
            ]
    # C 590-683: the hero's injury LAST (uhurt: the walk reached the
    # hero's own square, 465-466)
    if _blast_covers(world, centre, hero.pos):
        yield _hero_fire_intents(world, hero, dam)
        # C 617: destroy_items(&gy.youmonst, AD_FIRE, dam) -- the
        # hero's pack burn, after the burnarmor batch above (the
        # driver applied it before this yield resumes).
        from .destroy import destroy_items as _destroy_items

        yield from _destroy_items(world, hero, AD_FIRE, dam, rng)
    # C 693-699: explosions are noisy -- wake_nearto(x, y, max(50,
    # dam*dam)) with C's distance in SQUARED units (mon.c 4390:
    # dist2 < distance); the port's stand-in is the sleep clear (the
    # wake StatusEvent, kick.ghitm's precedent -- C's wake_msg / the
    # STRAT_WAITMASK meditation wake are display / strategy, skipped)
    noise = max(50, dam * dam)
    yield _wake_nearto_intents(world, hero, centre, noise)


def _resists_magic_blast(world: World, mtmp: Monster, rng, alev: int = 9) -> bool:
    """C: resist(mtmp, olet, 0, FALSE) (zap.c 6114-6172) --
    the magic-resistance lottery: alev 9 for the scroll class (the
    default; the MON_EXPLODE caller passes C's u.ulevel -- zap.c
    6144-6146's default arm), dlev the monster's level,
    ``rn2(100 + alev - dlev) < mr``.  C's own mhp bookkeeping
    (6162-6170) is dead here (damage == 0) and the port's monster
    side reads ``mdata.mr`` through the table row (a flat-stat demo
    monster has no mr and never resists).  C's draw is spent ONLY
    when the monster is on a blast square AND not already shielded --
    the walk's own gate."""
    if mtmp.mdata is None:
        return False
    dlev = min(50, max(1, mtmp.m_lev))
    return _rn2(rng, 100 + alev - dlev) < mtmp.mdata.mr


def _hero_fire_intents(world: World, hero: Monster, dam: int) -> List[Event]:
    """C explode 591-683's hero arm.

    C's caught-in line (594-604) does NOT print for this caller: C's
    gate is ``flags.verbose && (type < 0 || olet != SCROLL_CLASS)``
    and the scroll's type is positive with olet == SCROLL_CLASS -- the
    "tower of flame" line already told the story (C's own comment:
    "give message for any monster-induced explosion or player-induced
    one OTHER THAN scroll of fire").

    C's resistance answer is NOT re-rolled here: C's EXPL_HERO mask
    (explosionmask, 42-44) kept a fire-resistant hero out of
    ``uhurt == 2`` -- the hero takes NO blast damage when fire
    resistant (uhurt == 1; C's ``monstseesu_ad`` half a named skip).
    The port reads the same gate through ``has_property`` BEFORE the
    DamageEvent (the choke point would answer "You resist the damage!"
    instead of C's silence, so the gate lives here).

    The arms that remain: the Invulnerable arm (608-610 -- C's
    ``damu = 0`` + "You are unharmed!"), the fire arm's ``burnarmor``
    (613-616, the port's worn.burnarmor; ``ignite_items`` a named
    skip), the damage (628-632, the hero's plain ``uhp -= damu`` --
    C's Maybe_Half_Phys arm is PHYS/ACID only), and the death killer
    text (641-680 -- C's ``KILLED_BY_AN`` "tower of flame" / BURNING
    done(); the port rides apply_damage's death path with the source
    string).

    C's ``destroy_items`` (617) is live as its own batch in
    ``explode_fire`` after this one; ``ugolemeffects`` / ``exercise``
    are named skips (the module docstring).

    The INTENT half (PLAN-EXPLODE-PURE.md): the fire-resist gate and
    the Invulnerable arm stay decisions, the burnarmor is a
    ``BurnArmorEvent`` and the damage a bare ``DamageEvent`` --
    ``explode_fire`` (an effect-yielding producer) yields this batch
    and the driver applies it before the walk resumes (C applies both
    inline too, 613-632)."""
    if has_property(world, hero, Prop.FIRE_RES):
        # C 42-44 + 466: EXPL_HERO -- uhurt is 1, no hp loss, no line
        return []
    events: List[Event] = []
    if has_property(world, hero, Prop.INVULNERABLE):
        # C 608-610: Invulnerable -- unharmed, no damage at all
        events.append(MessageEvent("You are unharmed!"))
        return events
    # C 613-616: the fire arm's burnarmor (the BurnArmorEvent rides to
    # rules.apply_burn_armor -> worn.burnarmor) and ignite_items (a
    # no-op -- core.destroy.ignite_items); destroy_items (617) runs
    # as its own batch in explode_fire, after this one is applied.
    events.append(BurnArmorEvent(target=hero.id))
    # C 628-632: the hero's plain uhp -= damu
    events.append(
        DamageEvent(
            target=hero.id,
            amount=dam,
            damage_type=DamageType.FIRE,
            source="tower of flame",
        )
    )
    return events


def monster_death_effects(
    world: World, mon: Monster, rng
) -> Generator[List[Event], List[Event], Any]:
    """C: mondied -> corpse_chance (src/mon.c 3184-3268), the death
    hook's monster-side arm -- the gas spore's death explosion.

    C's corpse_chance scans the dead monster's mattk for an AT_BOOM
    ("passive attack", mondata.c 67-70 -- the gas spore's `A(AT_BOOM,
    AD_PHYS, 4, 6)`); when it finds one, C computes the dice and calls
    ``mon_explodes(mon, &mattk[i])`` (explode.c 1022-1071), then
    returns FALSE (no corpse -- the spore leaves none anyway, G_
    NOCORPSE).  The hook's callers (mondied, xkilled, the swallowed
    arms) all funnel here in C; the port's only death site today is
    ``rules.apply_damage``, which calls this right after the death
    events (the kill-XP hook's neighbour).

    C's swallowed arms (3214-3236 -- "There is an explosion in your
    stomach!" / the engulfer's indigestion) LIVE in
    ``core.adarms.corpse_chance`` (Wave 252, the mswallower funnel);
    this hook carries the non-swallowed blast only.  The corpse drop
    itself is still a named skip (the port has no corpse items --
    G_NOCORPSE types make no corpse even in C).

    SKIP: mon.c 3197-3202 -- needs lich-quests -- the Vlad / LICH "body crumbles into dust" arm (no lich quest rows in the port)

    Draw order: the AT_BOOM die (``d(damn, damd)`` when damn is set,
    C's 3207-3208) and then the blast walk's draws, in C's order.

    AN EFFECT-YIELDING PRODUCER (PLAN-EXPLODE-PURE.md) that RETURNS
    C's corpse_chance answer (the AT_BOOM mattk or None -- C 3204-3240
    answers FALSE / TRUE): ``rules.apply_damage``'s death hook drives
    it with ``core.rules.run_effects``, so a spore killed by ANOTHER
    monster's blast explodes through the same driver (the pre-wave
    list-on-list ``events +=`` shape would have leaked a list into
    the stream the moment ``explode_monster`` became a generator).
    """
    if mon.mdata is None:
        return None
    for mattk in mon.mdata.mattk:
        if mattk.aatyp != AT_BOOM:
            continue
        # C 3214-3236: a spore dying INSIDE an engulfer is CONTAINED --
        # corpse_chance answers FALSE WITHOUT calling mon_explodes.  The
        # port's death hook fires BEFORE the caller's corpse_chance
        # runs, so the swallowed-arm driver (the gulpum AD_DGST arm)
        # sets World.suppress_boom around the forced kill (the C
        # mswallower window) and the hook honours it here (reads +
        # clears the flag -- one containment per forced kill).
        if world.suppress_boom:
            world.suppress_boom = False
            return mattk
        yield from mon_explodes(world, mon, mattk, rng)
        return mattk
    return None


def mon_explodes(
    world: World, mon: Monster, mattk, rng
) -> Generator[List[Event], List[Event], None]:
    """C: mon_explodes (src/explode.c 1022-1071) -- the monster's own
    death blast (the gas spore; the AT_EXPL / exploding-bug arms are
    the trap wave's).

    C's shape, kept: the damage dice (``damn ? d(damn, damd) : d(
    mon->data->mlevel + 1, damd)``, 1029-1037 -- the spore's row is
    ``damn=4, damd=6``, so d(4, 6)); the killer name (C's ``svk.
    killer.name = "<mon> explosion"`` + KILLED_BY_AN, 1062-1064 --
    the port rides the DamageEvent source string, the throw.py
    precedent); and ``explode(mon->mx, mon->my, type, dmg,
    MON_EXPLODE, ...)`` -- the blast is CENTRED ON THE MONSTER (C
    kills it FIRST, 1053-1058, so a spore that died on its own square
    never catches in its own blast).

    C's ``if (!DEADMONSTER(mon)) mondead(mon)`` (1056-1058) is the
    port's caller's job: apply_damage already killed the monster
    before this hook runs, and the spore is dead when called -- the
    walk's DEADMONSTER skip (372-373) keeps it out of its own blast
    either way.

    The adtyp: C maps AD_PHYS to PHYS_EXPL_TYPE (-1) and the rest to
    the negative breath types; the spore is AD_PHYS, so the blast is
    plain physical (``adtyp = AD_PHYS``, 306-308) -- no resist lottery
    (explosionmask's AD_PHYS case is EXPL_NONE for everyone), no
    cold/fire doubling, and the hero's arm is the Maybe_Half_Phys one.

    AN EFFECT-YIELDING PRODUCER (PLAN-EXPLODE-PURE.md): the dice stay
    in C's order (first, before the blast) and the blast delegates
    with ``yield from``; the callers drive (``monster_death_effects``
    yields through, ``rules.apply_damage``'s hook runs the driver).

    SKIP: explode.c 1022-1071 -- needs full-olet -- the AT_EXPL / exploding-bug adtyp arms and the negative-breath type mapping (1042-1047; the spore's AD_PHYS subset is ported)
    """
    if mattk.damn:
        dmg = roll(rng, mattk.damd, mattk.damn)  # C: d(damn, damd)
    elif mattk.damd:
        mlevel = mon.mdata.mlevel if mon.mdata is not None else 0
        dmg = roll(rng, mattk.damd, mlevel + 1)  # C: d(mlevel + 1, damd)
    else:
        dmg = 0  # C 1036: the no-die arm (no table row carries it)
    yield from explode_monster(world, mon.pos, dmg, f"{mon.name}'s explosion", rng)


def explode_monster(
    world: World, pos: Tuple[int, int], dam: int, killer: str, rng
) -> Generator[List[Event], List[Event], None]:
    """C: explode (src/explode.c 199-700), the MON_EXPLODE / AD_PHYS
    subset -- the monster's own death blast (the gas spore's caller
    ``mon_explodes``; the scroll's is ``explode_fire``).

    The centre is the monster's own square, so C's ``u_at`` test
    (465-466) sets ``uhurt`` on the hero's square only when the hero
    STANDS in the blast; the monster half runs first (454-456) and
    the hero's injury LAST (590-683), as in C.

    C's arms that stay: the "Boom!" line (451-452 -- C's Soundeffect
    arm is scroll-exempt, and this caller's olet is not SCROLL_CLASS,
    so the blast is heard); the per-square caught-in line (505-509,
    ``cansee``-gated, the monster's own name in the str -- C's
    ``svk.killer.name``); the monster-death death (555-581 -- C's
    ``xkilled`` / ``monkilled``; the port rides apply_damage's death
    path with the killer string); the hero's arm -- the Invulnerable
    "You are unharmed!" line (608-610), the caught-in line (594-604,
    C's verbose gate passes for a monster blast -- ``type < 0``),
    the Maybe_Half_Phys halving (611-612 -- the life-tube OPTION, a
    named skip: no option system, so the port's damage is C's plain
    ``damu``), and the death killer text (641-680 -- C's MON_EXPLODE
    arm keeps svk.killer.name as the monster's own name; the port
    rides apply_damage's death path with the source string).

    Named skips (the module docstring lists them): the glyph display
    (``tmp_at`` / ``show_glyph`` / the sparkle shield animation),
    ``zap_over_floor`` (the terrain half), ``destroy_items`` /
    ``ignite_items`` / ``burn_away_slime`` / ``golemeffects`` (no
    item-destruction machinery), the engulf / grab / steed arms,
    the hallucination name shuffle (``do_hallu``), the
    ``engulfer_explosion_msg`` arms, the shop billing and C's
    ``monstseesu_ad`` seen-resistance bookkeeping.

    Draw order: C spends exactly ONE draw per blast square -- the
    ``resist(mtmp, MON_EXPLODE, 0, FALSE)`` magic-resistance lottery
    (534; explosionmask's AD_PHYS case leaves res at EXPL_NONE, so
    every monster on a blast square reaches the ELSE branch and the
    lottery IS spent -- C's alev is u.ulevel for a non-class olet).
    The hero's arm is draw-free (no burnarmor -- AD_PHYS, not
    AD_FIRE).

    AN EFFECT-YIELDING PRODUCER (PLAN-EXPLODE-PURE.md): each square's
    caught-in / resists line and its ``DamageEvent`` are separate
    yields and the driver applies them before the walk resumes -- a
    monster killed here triggers its own death hook (the spore chain)
    through the driver, and a later square's reads see the applied
    world (C's shape).

    SKIP: explode.c 198-700 -- needs engulf -- the walk's engulfing_u / u.usteed / inside_engulfer arms, zap_over_floor, destroy_items / ignite_items / golemeffects, seemimic, do_hallu, shop billing and the hero arm's Maybe_Half_Phys / grabbing / monstseesu_ad arms
    """
    # C 451-452: the noise
    yield [MessageEvent("Boom!")]
    # C 454-588: the monster half first, in the row-major walk
    for i in range(3):
        for j in range(3):
            sq = (pos[0] + i - 1, pos[1] + j - 1)
            if not world.map.in_bounds(sq) or is_stwall(world.map.tile_at(sq).typ):
                continue  # C: !isok(xx, yy) -> EXPL_SKIP
            mtmp = world.monster_at(sq)
            if mtmp is None or mtmp.is_hero or not mtmp.alive:
                # C: m_at answers MONSTERS only, and a DEADMONSTER is
                # zeroed (372-373) -- the spore is dead before the
                # blast, so its own square never catches in its own
                # explosion (C's 1053-1058 kill-first ordering).
                continue
            if can_see(world, sq):
                yield [MessageEvent(f"{mtmp.name} is caught in the {killer}!")]
            # C 511-515: destroy_items / burnarmor / ignite_items --
            # named skips (no item-destruction machinery); AD_PHYS is
            # not AD_FIRE, so no burnarmor here either (C 512-515).
            # C 517-526: the EXPL_MON branch -- AD_PHYS leaves res at
            # EXPL_NONE (explosionmask 37-39), so every monster falls
            # through to the ELSE damage branch (527-554), where C's
            # resist(mtmp, MON_EXPLODE, 0, FALSE) lottery IS drawn
            # (alev is u.ulevel for a non-class olet, zap.c 6144-6146).
            if _resists_magic_blast(world, mtmp, rng, alev=world.hero_ulevel):
                if can_see(world, sq):
                    yield [MessageEvent(f"{mtmp.name} resists the {killer}!")]
                mdam = (dam + 1) // 2
            else:
                mdam = dam
            # C 549-552: the cold/fire doubling is adtyp-gated (AD_
            # FIRE / AD_COLD); AD_PHYS takes neither.
            yield [
                DamageEvent(
                    target=mtmp.id,
                    amount=mdam,
                    damage_type=DamageType.MELEE,
                    source=killer,
                )
            ]
            # C 555-585: the monster that died here is handled by the
            # choke point's death path (apply_damage's DeathEvent, the
            # driver applies it before this yield's batch is done --
            # the spore chain rides the same driver); C's setmangry on
            # a SURVIVOR is a named skip (no anger system -- the
            # kick.ghitm precedent).
    # C 590-683: the hero's injury LAST -- only when the hero stands
    # on a blast square (C's uhurt gate, 465-466: u_at(xx, yy) inside
    # the 3x3 walk)
    hx, hy = world.hero.pos
    if abs(hx - pos[0]) <= 1 and abs(hy - pos[1]) <= 1:
        yield _hero_blast_intents(world, world.hero, dam, killer)
    # C 693-699: explosions are noisy -- wake_nearto(x, y, max(50,
    # dam * dam)) in SQUARED distance (mon.c 4390), the fire
    # caller's stand-in (the sleep-clear StatusEvent).
    noise = max(50, dam * dam)
    yield _wake_nearto_intents(world, world.hero, pos, noise)


def explode_generic(
    world: World,
    pos: Tuple[int, int],
    dam: int,
    str_name: str,
    killer: str,
    dmg_type: DamageType,
    rng,
) -> Generator[List[Event], List[Event], None]:
    """C: explode (src/explode.c 199-700), the TRAP_EXPLODE / AD_MAGM
    subset -- the port's general 3x3 blast walk, parameterised the way
    C parameterises ``olet`` / ``type`` (the caller supplies the blast's
    name and damage type instead of C's olet table; the port's only
    generic caller today is the magical-trap dig, traps.py).

    AN EFFECT-YIELDING PRODUCER (the mhitm generator protocol): the
    blast intents are YIELDED and the driver (``core.rules.run_effects``)
    applies them before the walk resumes -- the trap chain delegates here
    with ``yield from`` (PLAN-TRAP-PURE.md).  The other explode callers
    (``explode_fire`` / ``explode_monster``, the scroll and the gas
    spore) converted with it (PLAN-EXPLODE-PURE.md, Wave 87).

    C's shape, kept: the "Boom!" line (451-452 -- C's olet !=
    SCROLL_CLASS, so the blast is HEARD -- the port voices it); the
    monster half FIRST in the row-major walk (454-456, "in case the
    damage to the hero is fatal"), the hero's injury LAST (590-683);
    the per-square caught-in line (505-509, ``cansee``-gated, C's
    ``str`` -- "explosion" for this caller, C 440-442's
    MON_EXPLODE/TRAP_EXPLODE generic name); the monster's magic-
    resistance shield (explosionmask's AD_MAGM arm, 78-81 --
    ``resists_magm``, the port's ``_MON_RESISTS`` table: a magic
    resistor takes NO blast damage and NO "resists" line, C's
    EXPL_MON branch 517-526); the ``resist(mtmp, olet, 0, FALSE)``
    lottery (534 -- C's olet is TRAP_EXPLODE, a non-class olet, so
    alev is u.ulevel, zap.c 6144-6146's default arm), the resist
    halving (538) and the resists line; the hero's arm (``_hero_blast_
    injury``: the Invulnerable "You are unharmed!" line, the caught-in
    line -- C's verbose gate passes, ``type < 0`` for the generic
    caller -- and the killer text); the noise wake (693-699,
    ``wake_nearto``).

    C's arms that stay OUT: the cold/fire doubling is adtyp-gated
    (549-552 -- AD_MAGM takes neither); the Maybe_Half_Phys halving is
    PHYS/ACID-only (611-612 -- the life-tube OPTION is a named skip
    anyway, the wand_explode precedent); ``zap_over_floor`` (the
    terrain half), ``destroy_items`` / ``ignite_items`` / ``golemeffects``
    (no item-destruction machinery), the engulf / grab / steed arms, the
    hallucination name shuffle (``do_hallu``), the ``engulfer_explosion_
    msg`` arms and the shop billing are the module's named skips.

    Draw order: C spends exactly TWO draws per blast square -- the
    ``resist(mtmp, olet, 0, FALSE)`` lottery (534; AD_MAGM leaves
    explosionmask's res at EXPL_NONE for a non-magic-resistor, so the
    ELSE branch reaches the lottery).  The hero's arm is draw-free
    (AD_MAGM is not AD_FIRE, so no burnarmor; the Invulnerable and
    Antimagic arms read the properties, no dice).

    SKIP: explode.c 198-700 -- needs engulf -- the same deferred arms as explode_monster (the AD_MAGM / TRAP_EXPLODE subset is ported)
    """
    # C 451-452: the noise (olet != SCROLL_CLASS, so the blast is heard)
    yield [MessageEvent("Boom!")]
    # C 454-588: the monster half first, in the row-major walk
    for i in range(3):
        for j in range(3):
            sq = (pos[0] + i - 1, pos[1] + j - 1)
            if not world.map.in_bounds(sq) or is_stwall(world.map.tile_at(sq).typ):
                continue  # C: !isok(xx, yy) -> EXPL_SKIP
            mtmp = world.monster_at(sq)
            if mtmp is None or mtmp.is_hero:
                # C: m_at answers svl.level.monsters[], which never
                # holds the player -- the hero's square is the uhurt
                # arm's, not the monster half's (the explode_fire /
                # explode_monster discipline)
                continue
            if can_see(world, sq):
                yield [MessageEvent(f"{mtmp.name} is caught in the {str_name}!")]
            if mtmp.mdata is not None and resists_magm(mtmp):
                # C 517-526: EXPL_MON (explosionmask's AD_MAGM arm) --
                # the blast deals NO damage to a magic resistor, and NO
                # "resists" line prints (that line is the ELSE branch's)
                continue
            if _resists_magic_blast(world, mtmp, rng, alev=world.hero_ulevel):
                # C 534-538: resist() answered -- the line, then half
                if can_see(world, sq):
                    yield [MessageEvent(f"{mtmp.name} resists the {str_name}!")]
                mdam = (dam + 1) // 2
            else:
                mdam = dam
            # C 549-552: the cold/fire doubling is adtyp-gated; AD_MAGM
            # takes neither.  The choke point applies the magic-
            # resistance again (rules.apply_damage's own resists check),
            # which agrees: a magic resistor never reaches the DamageEvent.
            yield [
                DamageEvent(
                    target=mtmp.id,
                    amount=mdam,
                    damage_type=dmg_type,
                    source=killer,
                )
            ]
    # C 590-683: the hero's injury LAST -- only when the hero stands
    # on a blast square (C's uhurt gate, 465-466: u_at(xx, yy) inside
    # the 3x3 walk).  C's caught-in line reads str ("explosion", 440-
    # 442), NOT svk.killer.name ("caught yourself in a magical
    # explosion", 657-659) -- the two strings differ for this caller.
    hx, hy = world.hero.pos
    if abs(hx - pos[0]) <= 1 and abs(hy - pos[1]) <= 1:
        yield _hero_blast_intents(world, world.hero, dam, killer, dmg_type, str_name)
    # C 693-699: explosions are noisy -- wake_nearto(x, y, max(50,
    # dam * dam)) in SQUARED distance (mon.c 4390)
    noise = max(50, dam * dam)
    yield _wake_nearto_intents(world, world.hero, pos, noise)


def _hero_blast_intents(
    world: World,
    hero: Monster,
    dam: int,
    killer: str,
    dmg_type: DamageType = DamageType.MELEE,
    str_name: Optional[str] = None,
) -> List[Event]:
    """C explode 591-683's hero arm for a monster blast (AD_PHYS) or a
    generic magical blast (AD_MAGM), as INTENTS: the caught-in line,
    the Invulnerable arm's line, and the bare ``DamageEvent`` the
    driver applies (``explode_generic`` / ``explode_monster`` are
    effect-yielding producers and yield this batch -- PLAN-EXPLODE-PURE
    retired the list-shaped ``_hero_blast_injury`` wrapper with the
    last of the older explode callers).

    ``str_name`` is C's ``str`` (the caught-in line's name); the
    default is ``killer`` (the MON_EXPLODE caller's two strings are the
    same -- C's svk.killer.name is the monster's own "<name> explosion"
    and str reads it too, 651).  The generic caller's two strings
    DIFFER: C's str is "explosion" (440-442) while svk.killer.name is
    "caught yourself in a magical explosion" (657-659).

    The Invulnerable arm (608-610) prints "You are unharmed!" and
    zeroes the damage (C's ``damu = 0``); the Maybe_Half_Phys arm
    (611-612) is the life-tube OPTION -- a named skip (the
    wand_explode precedent), so the port's damage is C's plain
    ``damu``.  AD_PHYS is not AD_FIRE, so no burnarmor / ignite_items
    (613-616) and no destroy_items (617) -- all named skips anyway.

    The death killer text (641-680): C's MON_EXPLODE arm keeps
    svk.killer.name (the monster's own "<name> explosion", set by
    mon_explodes 1062-1063) with KILLED_BY_AN, and the TRAP_EXPLODE
    arm reads "caught yourself in a <str>" -- the port rides
    apply_damage's death path with the killer string (the source), so
    the caller passes the string C would have put in svk.killer.name.

    C's ``exercise(A_STR, FALSE)`` (682) is a named skip (the module
    rule).

    SKIP: explode.c 590-683 -- needs option-system -- the Maybe_Half_Phys life-tube halving (611-612), destroy_items / ugolemeffects (617-619), the grabbing double-damage (620-625), monstseesu_ad (636-639) and the killer-text / done() arms (641-680); the port rides apply_damage's death path
    """
    events: List[Event] = [MessageEvent(f"You are caught in the {str_name or killer}!")]
    if has_property(world, hero, Prop.INVULNERABLE):
        events.append(MessageEvent("You are unharmed!"))
        return events
    events.append(
        DamageEvent(
            target=hero.id,
            amount=dam,
            damage_type=dmg_type,
            source=killer,
        )
    )
    return events


def _seffect_earth(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_earth (src/read.c 1920-1974).

    The gate: C's ``!Is_rogue_level && has_ceiling && (!In_endgame ||
    Is_earthlevel)``.  The port has no rogue / endgame / earth levels
    and every level answers has_ceiling TRUE (the throw.py toss_up
    precedent: "every level answers has-one"), so the gate always holds
    -- a named simplification, not a blocked branch.

    The read line: C's ``u.uswallow`` arm ("rumbling.") is LIVE since
    Wave 251 (the swallow state); ``avoid_ceiling`` is C's ``In_quest ||
    !has_ceiling`` -- always FALSE here (not a quest, ceiling above),
    so the live arm is the plain rumble: "The %s rumbles above you!"
    plain / cursed, "... around you!" blessed.  The ``avoid_ceiling``
    TRUE arm (the avalanche / materialize line, with C's
    upstart + vtense) has no ported inflection (objnam's verb agreement
    is a named skip), so the hand-written "materialize(s)" spelling is
    unreachable anyway -- a documented divergence, like throw.py's.

    C's ``gk.known`` and ``sokoban_guilt`` are named skips (no scroll-
    discovery / sokoban systems).

    Then the 3x3 walk -- C's x-OUTER / y-INNER, row-major, gated
    ``isok && !closed_door && !IS_OBSTRUCTED && !IS_AIR && not the
    hero's square``, and only when ``!scursed`` -- dropping a boulder
    (or a confused reader's rock pile) on every monster square.  The
    hero's own hit runs LAST and only when ``!sblessed`` (C 1969);
    blessed-with-zero-boulders prints "But nothing else happens.".

    SKIP: read.c 1919-1974 -- needs level-system -- the rogue / has_ceiling / endgame gate (every level answers has-ceiling; the throw.py toss_up precedent)
    SKIP: read.c 1937-1949 -- needs vtense -- the avoid_ceiling avalanche / materialize line arm (always-FALSE here, not a quest)
    SKIP: read.c 1951-1952 -- needs sokoban -- the gk.known / sokoban_guilt bookkeeping
    """
    confused = is_confused(mon)
    events: List[Event] = []
    if you(mon).uswallow:
        # C 1934-1935: the swallowed hero hears the rumble, not sees it
        ev = _you_hear(world, "rumbling.")
        if ev is not None:
            events.append(ev)
    else:
        # C 1937-1940: the live arm (avoid_ceiling FALSE -- not a quest)
        where = "around" if scroll.blessed else "above"
        events.append(
            MessageEvent(
                f"The {ceiling(world.map.tile_at(mon.pos).typ)} "
                f"rumbles {where} you!"
            )
        )
    # C 1955-1967: the 3x3 walk, x-outer / y-inner.  C's isok is the
    # LEVEL's bounds (dungeon.c's COLNO/ROWNO); the port's per-map
    # bounds are the stand-in (the demo's single 12x8 level).
    nboulders = 0
    if not scroll.cursed:
        for x in range(mon.pos[0] - 1, mon.pos[0] + 2):
            for y in range(mon.pos[1] - 1, mon.pos[1] + 2):
                pos = (x, y)
                # C 1959-1962: isok / closed_door / IS_OBSTRUCTED /
                # IS_AIR (the port's terrain set has AIR = 35; the
                # inline test stands in for the IS_AIR macro) / not
                # the hero's own square
                if (
                    not world.map.in_bounds(pos)
                    or closed_door(world, pos)
                    or is_obstructed(world.map.tile_at(pos).typ)
                    or world.map.tile_at(pos).typ == TerrainType.AIR
                    or pos == mon.pos
                ):
                    continue
                mon_ev, dropped = drop_boulder_on_monster(
                    world, mon, pos, confused, rng
                )
                events += mon_ev
                nboulders += dropped
    # C 1969-1972: the hero's hit, unless blessed.  C passes
    # ``!scursed`` as helmet_protects (1970) -- a cursed scroll's
    # boulder ignores a worn helmet's protection entirely.
    if not scroll.blessed:
        events += drop_boulder_on_player(
            world, mon, confused, not scroll.cursed, False, rng
        )
    elif not nboulders:
        events.append(MessageEvent("But nothing else happens."))
    return events


def drop_boulder_on_monster(
    world: World,
    hero: Monster,
    pos,
    confused: bool,
    rng,
    victim: Optional[Monster] = None,
) -> Tuple[List[Event], int]:
    """C: drop_boulder_on_monster (src/read.c 2341-2411).

    Returns ``(events, dropped)``: the walk counts ``dropped`` into
    ``nboulders`` (C's boolean -- FALSE only when mksobj fails, and the
    port's mksobj never does), while the hit / death / wake lines ride
    the event list (C pline's them directly; the port's callers collect
    them).  The confused reader's pile is ROCK (a GEM-class object that
    MERGES, so stackobj folds successive piles); the plain one a
    BOULDER (no merge).

    The monster gate is C's ``mtmp && !amorphous && !passes_walls &&
    !noncorporeal && !unsolid``; the engulfing_u arm (2398-2403) is
    LIVE since Wave 251: an engulfer ALREADY holding the hero frees the
    boulder (C's obfree -> delobj) and falls through to the hero with
    ``skip_uswallow=TRUE`` (the boulder lands on the hero's own square
    -- the engulfer is on it too, but C's drop_boulder_on_player makes
    a SECOND boulder for the hero; the port matches: the freed boulder
    is gone and drop_boulder_on_player builds its own).  The death goes
    through the port's DamageEvent choke point with ``source = hero
    id`` -- C's ``killed(mtmp)`` kill-XP hook rides apply_damage (the
    fire-scroll precedent).  The invisible-monster map update and
    ``newsym`` are named skips (display bookkeeping); the Deaf clanging
    line is LIVE since Wave 251 (the port has the DEAF property).

    Draw order: the mksobj class init's draws (the BOULDER / ROCK
    rows are ObjClass.ROCK, whose init is draw-free; the confused
    reader's ROCK is GEM -- rn1(6, 6) then the erosion roll), then the
    confused quan draw (rn1(5, 2), 2..6), then per hit monster one
    ``dmgval`` (its base die, rnd(wsdam/wldam)).

    SKIP: read.c 2364-2364 -- needs display -- the invisible-monster map update (map_invisible; display.c 377-385)
    SKIP: read.c 2408-2408 -- needs display -- newsym (the renderer redraws every frame)
    """
    events: List[Event] = []
    # C 2348: mksobj(otyp, FALSE, FALSE) -- the NO-init shape (C's
    # "Shouldn't happen" NULL arm is the port's mksobj's never-fail
    # contract).  C draws NOTHING here; the port's mksobj always runs
    # the class init -- draw-free for the BOULDER / ROCK rows
    # (ObjClass.ROCK), but the confused reader's ROCK is GEM (rn1(6, 6)
    # + the erosion roll) -- a documented divergence, re-pinned by the
    # tests' scripted draws (the init answers, then C's own quan die)
    otyp = int(O.ROCK) if confused else int(O.BOULDER)
    otmp = mkobj.mksobj(world, rng, otyp)
    # C 2351-2352: quan / weight (C rewrites both after the mksobj;
    # the port's confused quan draw lands AFTER the class init's)
    otmp.quan = _rn2(rng, 5) + 2 if confused else 1  # C: rn1(5, 2) == 2..6
    otmp.owt = mkobj.weight(world, otmp)
    # C 2355: m_at -- the monster ON the square (the hero is excluded:
    # the walk never visits the hero's own square, and C's m_at on the
    # hero's square answers the hero, whom the gate below refuses).
    # C's gate is the monster's DATA only -- a bare demo monster (no
    # mdata) is still hit (the Wave-47 scare precedent: "the wake tests'
    # monsters carry no mdata").  The ``victim`` parameter is the
    # bounce-head's (C 2305-2308): C's m_at on the SHARED hero / engulfer
    # square answers the engulfer, but the port's monster_at answers the
    # HERO first (the standing lesson), so the caller names the victim
    # explicitly (Wave 251).
    mtmp = victim if victim is not None else world.monster_at(pos)
    if mtmp is not None and not mtmp.is_hero and _is_corporeal_mbody(mtmp):
        # C 2361-2362: the hit line (C's cansee(mtmp->mx, mtmp->my);
        # the port's cansee reads the hero's own vision matrix).  C's
        # name is doname ("a boulder" / "2 rocks"), not xname.
        if can_see(world, pos):
            events.append(MessageEvent(f"{mtmp.name} is hit by {doname(world, otmp)}!"))
        elif _engulfing_u(world, mtmp):
            # C 2365-2368: the swallowed hero HEARS the hit over his
            # head (Wave 251: LIVE).
            ev = _you_hear(
                world,
                f"something hit {s_suffix(mtmp.name)} stomach over your head!",
            )
            if ev is not None:
                events.append(ev)
        # C 2358 + 2370: the helmet, then dmgval * quan.  C's every
        # monster carries a mons[].data row (dmgval reads it); a
        # mdata-less port monster cannot answer the table, so it is
        # refused here (thitmonst's assert precedent, throw.py 2317)
        assert mtmp.mdata is not None, "drop_boulder_on_monster: no PerMonst row"
        helmet = worn.which_armor(world, mtmp, W_ARMH)
        mdmg = weapon.dmgval(otmp, mtmp.mdata, _RngLike(rng)) * otmp.quan
        if helmet is not None:
            if worn.hard_helmet(helmet):
                # C 2373-2379: the canspotmon arm prints the line, the
                # Deaf arm ("a clanging sound.") a named skip (no deaf
                # state); the cap is C's mdmg > 2 -> 2
                if _mon_visible(world, mtmp):
                    events.append(
                        MessageEvent(
                            f"Fortunately, {mtmp.name} is wearing a " "hard helmet."
                        )
                    )
                else:
                    # C 2376-2377: the Deaf-gated clang (Wave 251: LIVE)
                    if not has_property(world, world.hero, Prop.DEAF):
                        ev = _you_hear(world, "a clanging sound.")
                        if ev is not None:
                            events.append(ev)
                if mdmg > 2:
                    mdmg = 2
            elif _mon_visible(world, mtmp):
                # C 2381-2383: "X's <helmet> does not protect him."
                events.append(
                    MessageEvent(
                        f"{mtmp.name}'s {xname(world, helmet)} does not "
                        f"protect {_mhim(mtmp)}."
                    )
                )
        # C 2386-2396: the damage and the death / wake arms -- the
        # port's choke point (C's byu=TRUE killed(mtmp) rides the
        # hero-source kill-XP hook; the else arm's wakeup is the wake
        # StatusEvent)
        events += process_events(
            world,
            [
                DamageEvent(
                    target=mtmp.id,
                    amount=mdmg,
                    damage_type=DamageType.MELEE,
                    source=hero.id,
                )
            ],
            rng,
        )
        if mtmp.alive:
            # C 2395: wakeup(mtmp, byu) -- through the choke point (the
            # fire-scroll precedent: an emitted StatusEvent is an
            # INTENT; only process_events clears the sleep counter)
            events += process_events(
                world,
                [StatusEvent(target=mtmp.id, effect="wake", duration=0)],
                rng,
            )
        # C 2397: the noise (wake_nearto(x, y, 4 * 4), dist2 < 16)
        events += _wake_nearto(world, hero, pos, 4 * 4)
    elif _engulfing_u(world, mtmp):
        # C 2398-2403: an engulfer that is NOT corporeal but holds the
        # hero -- the boulder is freed (C's obfree) and the call falls
        # through to the hero with skip_uswallow=TRUE (Wave 251: LIVE).
        # C's obfree makes NO second object; drop_boulder_on_player
        # builds its own (C 2310) -- draw-neutral here.
        delobj(world, otmp.id)
        events += drop_boulder_on_player(world, hero, confused, True, True, rng)
        return events, 1
    # C 2404-2409: the landing chain (flooreffects -> place_object ->
    # stackobj; newsym a named skip)
    if not flooreffects(world, otmp, pos[0], pos[1], "fall"):
        mkobj.place_object(world, otmp, pos, world.lev, rng)
        stackobj(world, otmp)
    return events, 1


def drop_boulder_on_player(
    world: World,
    hero: Monster,
    confused: bool,
    helmet_protects: bool,
    skip_uswallow: bool,
    rng,
) -> List[Event]:
    """C: drop_boulder_on_player (src/read.c 2294-2339).

    C's ``u.uswallow`` head (2305-2308) is LIVE since Wave 251: a
    swallowed hero's boulder hits the ENGLUFFER instead (C's
    ``drop_boulder_on_monster(u.ux, u.uy, confused, byu)``); C's
    bounce-back caller (drop_boulder_on_monster's engulfing_u arm,
    2398-2403) passes skip_uswallow TRUE to stop the recursion.
    The confused reader's pile is the ROCK swap with C's ``rn1(5, 2)``
    quan; the plain one a single BOULDER.

    The corporeal gate is C's ``!amorphous && !Passes_walls &&
    !noncorporeal && !unsolid`` over the hero's PerMonst row -- the
    demo hero (PM_HUMAN) is always corporeal, so the dmg-0 arm is
    unreachable (kept for the C shape).

    The helmet arm runs only when ``helmet_protects`` (C's scroll call
    passes ``!scursed``) AND the hero wears a helmet: the hard-helmet
    line + the ``dmg > 2 -> 2`` cap, or the verbose "does not protect
    you." line (C's ``flags.verbose`` is always on for the port).

    C's ``wake_nearto`` fires BEFORE the landing chain (2330) -- kept.
    The damage is C's ``losehp(..., "scroll of earth", KILLED_BY_AN)``
    through the DamageEvent choke point (the killer text rides the
    source string, the fire-scroll precedent); ``Maybe_Half_Phys`` is
    the life-tube arm and a named skip (no life magic).

    SKIP: read.c 2338-2338 -- needs lifesaving -- the Maybe_Half_Phys life-tube arm (no life magic)
    """
    events: List[Event] = []
    # C 2305-2308: the swallowed hero's boulder hits the engulfer
    if you(hero).uswallow and not skip_uswallow:
        stuck_id = you(hero).ustuck
        stuck = world.actors.get(stuck_id or "") if stuck_id is not None else None
        if stuck is not None and not stuck.is_hero:
            ev, _dropped = drop_boulder_on_monster(
                world, hero, stuck.pos, confused, rng, victim=stuck
            )
            return events + ev
    # C 2310: mksobj(otyp, FALSE, FALSE) -- the no-init shape; the
    # port's mksobj always runs the class init (the BUC-roll divergence
    # documented in drop_boulder_on_monster)
    otyp = int(O.ROCK) if confused else int(O.BOULDER)
    otmp = mkobj.mksobj(world, rng, otyp)
    otmp.quan = _rn2(rng, 5) + 2 if confused else 1  # C: rn1(5, 2)
    otmp.owt = mkobj.weight(world, otmp)
    dmg = 0
    assert hero.mdata is not None, "drop_boulder_on_player: no PerMonst row"
    if (
        not amorphous(hero.mdata)
        and not passes_walls(hero.mdata)
        and not noncorporeal(hero.mdata)
        and not unsolid(hero.mdata)
    ):
        # C 2317-2326: the hit line (C's doname), then dmgval * quan
        # and the helmet
        events.append(MessageEvent(f"You are hit by {doname(world, otmp)}!"))
        dmg = weapon.dmgval(otmp, hero.mdata, _RngLike(rng)) * otmp.quan
        helmet = worn.which_armor(world, hero, W_ARMH)
        if helmet is not None and helmet_protects:
            if worn.hard_helmet(helmet):
                events.append(
                    MessageEvent("Fortunately, you are wearing a hard helmet.")
                )
                if dmg > 2:
                    dmg = 2
            else:
                events.append(
                    MessageEvent(f"{_yname(hero, helmet)} does not protect you.")
                )
    # C 2330: the noise fires BEFORE the landing chain (and before the
    # losehp, per C's bones-file comment)
    events += _wake_nearto(world, hero, hero.pos, 4 * 4)
    # C 2332-2336: the landing chain (newsym a named skip)
    if not flooreffects(world, otmp, hero.pos[0], hero.pos[1], "fall"):
        mkobj.place_object(world, otmp, hero.pos, world.lev, rng)
        stackobj(world, otmp)
    # C 2337-2338: losehp(Maybe_Half_Phys(dmg), "scroll of earth",
    # KILLED_BY_AN)
    if dmg:
        events += process_events(
            world,
            [
                DamageEvent(
                    target=hero.id,
                    amount=dmg,
                    damage_type=DamageType.MELEE,
                    source="scroll of earth",
                )
            ],
            rng,
        )
    return events


class _RngLike:
    """Adapt the runtime ``randint`` rng to ``core.weapon``'s RngLike
    (dmgval's base die) -- every draw falls through to the same stream
    the module already rolls (throw.py's adapter)."""

    def __init__(self, rng):
        self._r = rng

    def rnd(self, n: int) -> int:
        return self._r.randint(1, n)

    def rn2(self, n: int) -> int:
        return self._r.randint(0, n - 1)

    def d(self, n: int, x: int) -> int:
        return sum(self._r.randint(1, x) for _ in range(n))


def _is_corporeal_mbody(mon: Monster) -> bool:
    """C's ``!amorphous && !passes_walls && !noncorporeal &&
    !unsolid`` gate over a monster's data -- a bare demo monster (no
    mdata) passes (C's gate reads mons[].mflags1, and every table row
    has one; the port's flat-stat monsters carry no row, and the
    Wave-47 scare precedent hits them anyway)."""
    if mon.mdata is None:
        return True
    return not (
        amorphous(mon.mdata)
        or passes_walls(mon.mdata)
        or noncorporeal(mon.mdata)
        or unsolid(mon.mdata)
    )


def _mhim(mon: Monster) -> str:
    """C: mhim(mtmp) -- the monster's object-form pronoun.  The port
    has no gender state (the mercenary "buddy" precedent): "it" for
    everything."""
    return "it"


def _wake_nearto_intents(
    world: World, hero: Monster, pos, distance: int
) -> List[Event]:
    """The INTENT half of ``_wake_nearto``: the sleep-clear StatusEvents for
    every non-hero monster on this level within SQUARED distance
    ``distance``.  The generator producers (``explode_generic``) yield
    this list; ``_wake_nearto`` is the list-shaped wrapper (it pumps it
    through ``process_events``)."""
    events: List[Event] = []
    for other in world.actors.values():
        if other.is_hero or not other.alive or other.lev != world.lev:
            continue
        dx = other.pos[0] - pos[0]
        dy = other.pos[1] - pos[1]
        if dx * dx + dy * dy < distance:
            events.append(StatusEvent(target=other.id, effect="wake", duration=0))
    return events


def _wake_nearto(world: World, hero: Monster, pos, distance: int) -> List[Event]:
    """C: wake_nearto(x, y, dist) (mon.c 4390): every non-hero monster
    on this level within SQUARED distance ``dist`` wakes.  The port's
    stand-in is the sleep-clear StatusEvent (explode_fire's noise
    precedent -- C's wake_msg / the strategy wake are display / strategy
    skips); the wake goes THROUGH the choke point (an emitted
    StatusEvent is an intent -- only process_events clears the sleep
    counter).

    SKIP: mon.c 4410-4414 -- needs display -- wake_nearto's wake_msg / STRAT_WAITMASK meditation-wake halves (the port rides the sleep-clear StatusEvent)
    """
    return process_events(
        world, _wake_nearto_intents(world, hero, pos, distance), rng=None
    )


def _seffect_punishment(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_punishment (src/read.c 1976-1989).

    The gate: a confused or blessed reader merely feels guilty (C's
    ``You_feel("guilty.")`` -- the remove-curse feel-line precedent);
    everyone else is punished.  C's ``gk.known = TRUE`` (1983) is a
    named skip (no scroll-discovery bookkeeping -- the module
    docstring's rule).  The whole handler is DRAW-FREE (no die in C's
    seffect_punishment or in punish's live arms).

    SKIP: read.c 1976-1989 -- needs scroll-discovery -- the gk.known = TRUE bookkeeping (1983)
    """
    if is_confused(mon) or scroll.blessed:
        # C: You_feel("guilty.") -- "You feel" + the arm (pline.c
        # 388-400, the remove-curse precedent)
        return [MessageEvent("You feel guilty.")]
    return punish(world, mon, scroll, rng)


def punish(world: World, mon: Monster, scroll: Optional[Item], rng) -> List[Event]:
    """C: punish (src/read.c 3019-3063) -- the ball & chain.

    C's ``sobjp`` may be NULL (the angrygods caller checks ``!Punished``
    first); the port's ``scroll`` is None for that caller -- the
    ``cursed_levy`` read (3027) collapses to 0, and ``reuse_ball``
    (3023, the HEAVY_IRON_BALL re-use) is always None: no scroll or god
    ever passes a ball in the port, so the "Your iron ball gets
    heavier."-less reuse arms (3043's dropy) are named skips.

    C's ``Punished`` (youprop.h 77: ``uball != 0``) reads as the W_BALL
    slot scan -- the port's worn state IS the owornmask bits (the
    C-shaped mechanism, PLAN-ARMOR decision 1).  The levy arm (3032-3036)
    adds ``WT_IRON_BALL_INCR * (1 + cursed_levy)`` to the ball's owt
    (C's weight.h 18; the mkobj.weight kludge for a heavy ball, C
    3627-3628, keeps the raised owt authoritative).

    The amorphous / whirly / unsolid arm (3037-3046): C's
    ``gy.youmonst.data`` is the hero's form -- the port reads the
    hero's ``mdata`` row (the demo hero, PM_HUMAN, is corporeal, so the
    arm is the named-skip-kept-for-shape; the test pins it through a
    fixture form).  ``mkobj(BALL_CLASS, TRUE)`` is C's random-ball
    maker; the port's table has exactly one ball row, so it is made
    directly (the C maker's init is draw-free for it, mkobj.c
    1070-1073).

    The fresh-punishment arms (3030-3062): the "being punished" line,
    the chain and the heavy iron ball made and ``setworn`` (C's
    W_CHAIN / W_BALL slot bits, prop.h 126-127), the two globals
    (you.h 508-509) recorded as You.uchain / You.uball, and C's
    ``placebc`` (ball.c 120-144, Wave 203) putting both on the hero's
    square -- the pair lives on the FLOOR, exactly as C leaves it, with
    ``ball.punished`` as the ``uball != 0`` read.  A blind hero then
    sets up the "felt" state (``set_bc(1)``, 3059-3060).

    SKIP: read.c 3019-3063 -- needs punishment-ball -- the reuse_ball HEAVY_IRON_BALL arm (3023-3024, 3043's dropy) and the u.uswallow deferral (3057)
    """
    events: List[Event] = []
    cursed_levy = 1 if (scroll is not None and scroll.cursed) else 0
    # C 3030-3031: the line prints for every non-reuse call
    events.append(MessageEvent("You are being punished for your misbehavior!"))
    if ball.punished(world):
        # C 3032-3036: already punished -- the levy
        uball = ball.current_ball(world)
        events.append(MessageEvent("Your iron ball gets heavier."))
        if uball is not None:
            uball.owt += WT_IRON_BALL_INCR * (1 + cursed_levy)
        return events
    if mon.mdata is not None and (
        amorphous(mon.mdata) or is_whirly(mon.mdata) or unsolid(mon.mdata)
    ):
        # C 3037-3046: the incorporeal form cannot hold the ball
        events.append(MessageEvent("A ball and chain appears, then falls away."))
        fresh = mkobj.mksobj(world, rng, int(O.HEAVY_IRON_BALL))
        return events + dropy(world, mon, fresh, rng)
    # C 3047-3051: setworn the chain, then the ball.  C's uball / uchain
    # are the two globals (you.h 508-509) and setworn's worn[] table
    # holds the same pointers (worn.c 32-33): the port's setworn marks the
    # W_CHAIN / W_BALL bits and the ids go on the hero's You extra
    # (core.ball.punished is C's ``uball != 0``).  The objects are NOT
    # put in the pack: C's placebc puts them on the hero's square.
    chain = mkobj.mksobj(world, rng, int(O.IRON_CHAIN), init=False)
    worn.setworn(mon, chain, W_CHAIN)
    you(mon).uchain = chain.id
    fresh_ball = mkobj.mksobj(world, rng, int(O.HEAVY_IRON_BALL), init=False)
    worn.setworn(mon, fresh_ball, W_BALL)
    you(mon).uball = fresh_ball.id
    # C 3053-3062: place ball & chain if not swallowed -- the port has
    # no swallow state (ledger row) -- and a blind hero then sets up the
    # "felt" state (set_bc(1)).  C's newsym(u.ux, u.uy) is placebc's own.
    ball.placebc(world)
    if is_blind(mon):
        ball.set_bc(world, True)
    return events


def unpunish(world: World, mon: Monster) -> None:
    """C: unpunish (src/read.c 3066-3078) -- remove the ball and chain.

    C: the chain goes away -- ``setworn(0, W_CHAIN)`` (which nulls the
    global) then ``delobj(savechain)``, which unhides / newsyms the
    square it lay on; the ball then loses its slot but PERSISTS (C's
    own comment: "the chain is gone but the no longer attached ball
    persists") and stays where it lies.

    The two slot bits are cleared on the objects themselves: the port's
    ``worn.setworn(mon, None, mask)`` scan walks ``mon.inventory``
    (which reads no cycle here) and the pair lies on the FLOOR, so the
    scan would find nothing to clear -- C's worn[] table holds the
    pointers directly (worn.c 32-33).
    """
    chain = ball.current_chain(world)
    you(mon).uchain = None
    if chain is not None:
        chain.owornmask &= ~W_CHAIN
        delobj(world, chain.id)
    ball_obj = ball.current_ball(world)
    you(mon).uball = None
    if ball_obj is not None:
        ball_obj.owornmask &= ~W_BALL


def _seffect_charging(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_charging (src/read.c 1789-1828).

    The confused reader (1800-1814): a cursed scroll zeroes the Pw
    ("You feel discharged."); every other confused reader charges up --
    ``u.uen += d(sblessed ? 6 : 4, 4)``, and the overflow rule:
    current above maximum raises uenmax, otherwise current is restored
    TO maximum.  C's ``disp.botl`` is the display flag, a named skip.
    The whole confused arm is silent in C apart from the You_feel
    line (pline.c 388-400, the remove-curse / punishment precedents).

    The sane reader (1815-1827): C's ``already_known`` / ``learnscroll``
    disclosure and the ``useup(sobj); *sobjp = 0`` (the "disappears"
    message was already delivered) are the port's read-line discipline
    -- the caller's line and useup ARE C's -- and the ``getobj("charge",
    charge_ok, GETOBJ_PROMPT | GETOBJ_ALLOWCNT)`` prompt is decision 5's
    collapse: ``_charge_pick`` answers C's picklist order over the pack,
    and ``recharge`` gets C's ``scursed ? -1 : sblessed ? 1 : 0``.

    SKIP: read.c 1788-1828 -- needs getobj-prompt -- the getobj("charge", charge_ok, ...) prompt (decision 5's collapse) and the already_known / learnscroll / useup sobjp dance
    """
    if is_confused(mon):
        if scroll.cursed:
            # C 1801-1803: You_feel("discharged.") + u.uen = 0
            you(mon).uen = 0
            return [MessageEvent("You feel discharged.")]
        # C 1804-1810: You_feel("charged up!") + the d(6/4, 4) lottery
        # and the uen / uenmax overflow rule
        events: List[Event] = [MessageEvent("You feel charged up!")]
        # C: d(sblessed ? 6 : 4, 4) -- roll(rng, die, times)
        you(mon).uen += roll(rng, 4, 6 if scroll.blessed else 4)
        if you(mon).uen > you(mon).uenmax:
            # C 1807-1808: current at or near maximum raises the max
            you(mon).uenmax = you(mon).uen
        else:
            # C 1809-1810: otherwise current is restored to max
            you(mon).uen = you(mon).uenmax
        return events
    # C 1816-1827: the disclosure / useup are the caller's read line and
    # useup; the getobj collapse picks the charge target
    otmp = _charge_pick(world, mon, scroll)
    if otmp is None:
        # C: getobj answered 0 -- nothing happens (C's own refusal line
        # belongs to the getobj prompt, which the port has no widget
        # for -- the read line above already told the story)
        return []
    return recharge(
        world, mon, otmp, -1 if scroll.cursed else (1 if scroll.blessed else 0), rng
    )


def _charge_pick(world: World, mon: Monster, scroll: Item) -> Optional[Item]:
    """C: the ``getobj("charge", charge_ok, GETOBJ_PROMPT |
    GETOBJ_ALLOWCNT)`` pick, collapsed (decision 5): the first CARRIED
    item that ``charge_ok`` (src/read.c 690-725) would SUGGEST, in the
    getobj's pack order (the ``minvent`` walk -- C's picklist scans the
    inventory in order, and the first suggestion is the default choice).
    C's ring rung (``RING_CLASS && oc_charged && dknown &&
    oc_name_known``, 698-700) landed with Wave 128's charged-ring rungs
    (every ring row carries ``oc_charged`` -- the RING() macro's chrg
    slot -- objects.h).

    ``None`` is C's NULL answer (the picklist empty -- getobj's refusal):
    the caller does nothing.  C's EXCLUDE_SELECTABLE rung (weapons /
    armour selectable for the feeling-of-loss message) is NOT the
    collapse: the port's collapse keeps the loss line reachable by
    answering a chargeable item first and ANY other item only when the
    pack holds nothing chargeable."""
    for it in mon.inventory:
        if _charge_ok(world, mon, it):
            return it
    for it in mon.inventory:
        if it is scroll:
            continue  # C's picklist never offers the scroll being read
        # C's EXCLUDE_SELECTABLE rung: a non-chargeable pick is still
        # selectable -- the first one stands in for the prompt's answer
        return it
    return None


def _charge_ok(world: World, mon: Monster, item: Item) -> bool:
    """C: charge_ok's SUGGEST ladder (src/read.c 690-725): a wand, an
    identified ``oc_charged`` ring (698-700 -- Wave 128: ``dknown &&
    oc_name_known``, the item seen up close and the type's name known;
    the ring rows carry ``oc_charged`` through the RING() macro), or a
    chargeable NON-weptool tool (the lantern / magic-lamp arms' tools
    are named skips -- recharge answers them with C's not_chargable
    line until the oil / lamplit state lands; the C comment's "prevent
    leaking info" gate is dropped -- the port's suggestion rule keeps
    the same discipline: the rung below reads the row's ``charged``
    bit, and C's dknown / oc_name_known DOWNPLAY split has no picklist
    to downplay in)."""
    if item.oclass == int(ObjClass.WAND):
        return True
    if item.oclass == int(ObjClass.RING):
        # C 698-700: objects[obj->otyp].oc_charged && obj->dknown &&
        # objects[obj->otyp].oc_name_known.  type_name_known reads the
        # merged view (the per-game discovered set UNION the table's
        # always-known bit); ``ring_name``'s spelling matches.
        row = object_type(item.otyp)
        return (
            row is not None
            and row.charged
            and item.dknown
            and type_name_known(world, item.otyp)
        )
    if item.oclass == int(ObjClass.TOOL):
        if weapon.is_weptool(item):  # C: the specific check before general
            return False
        row = object_type(item.otyp)
        return row is not None and row.charged
    return False


def _stripspe(world: World, mon: Monster, item: Item) -> List[Event]:
    """C: stripspe (src/read.c 652-665) -- the cursed recharge's strip.

    A blessed item or an already-stripped one does nothing (C's
    ``pline1(nothing_happens)`` -- the port's "Nothing happens.");
    otherwise the vibration line, ``spe = 0`` and the C 662-663
    oil-lamp / brass-lantern ``age = 0`` (PLAN-LIGHT phase E2: the
    ``Item.age`` half of the lamp state is live -- the lamp is not
    snuffed here, C's ``stripspe`` writes only ``age``).  C's
    ``costly_alteration(obj, COST_UNCHRG)`` is the shop repricing,
    a named skip (the chwepon alter_cost precedent)."""
    if item.blessed or item.spe <= 0:
        return [MessageEvent("Nothing happens.")]
    events: List[Event] = [MessageEvent(f"{_yname(mon, item)} vibrates briefly.")]
    item.spe = 0
    if int(item.otyp) in (int(O.OIL_LAMP), int(O.BRASS_LANTERN)):
        item.age = 0
    return events


def _p_glow1(mon: Monster, item: Item) -> MessageEvent:
    """C: p_glow1 (src/read.c 667-671) -- the Blind arm ("vibrate")
    skips with the blind state (the module's rule); the port drops
    hcolor's colour word (the enchant-weapon precedent)."""
    return MessageEvent(f"{_yname(mon, item)} glows briefly.")


def _p_glow2(mon: Monster, item: Item) -> MessageEvent:
    """C: p_glow2 (src/read.c 673-678) -- "%s%s%s for a moment." with
    hcolor's colour word dropped (the port's rule)."""
    return MessageEvent(f"{_yname(mon, item)} glows for a moment.")


def _p_glow3(mon: Monster, item: Item) -> MessageEvent:
    """C: p_glow3 (src/read.c 680-686) -- "feebly", colour dropped."""
    return MessageEvent(f"{_yname(mon, item)} glows feebly for a moment.")


def _wand_lim(item: Item) -> int:
    """C: recharge's wand limit (src/read.c 739-741): the wishing wand
    caps at 1, a directed wand at 8, everything else at 15."""
    if item.otyp == int(O.WAN_WISHING):
        return 1
    row = object_type(item.otyp)
    return 8 if (row is not None and row.dir != objects_defs.NODIR) else 15


def _explode_k(otyp: int) -> int:
    """C: wand_explode's damage-die size switch (src/read.c 2427-2449)."""
    if otyp == int(O.WAN_WISHING):
        return 12
    if otyp in (
        int(O.WAN_CANCELLATION),
        int(O.WAN_DEATH),
        int(O.WAN_POLYMORPH),
        int(O.WAN_UNDEAD_TURNING),
    ):
        return 10
    if otyp in (
        int(O.WAN_COLD),
        int(O.WAN_FIRE),
        int(O.WAN_LIGHTNING),
        int(O.WAN_MAGIC_MISSILE),
    ):
        return 8
    if otyp == int(O.WAN_NOTHING):
        return 4
    return 6


def wand_explode(world: World, mon: Monster, item: Item, chg: int, rng) -> List[Event]:
    """C: wand_explode (src/read.c 2414-2458), the RECHARGING caller
    (``chg`` non-zero -- C's ``wand_explode(obj, rnd(lim))`` and the
    wish cap's ``wand_explode(obj, 1)``): the dice are ``d(max(2,
    spe + chg), k)`` over the type's die size, the explosion line reads
    C's "vibrates violently and" form (the ``!chg`` "suddenly" arm is
    the zapping caller's, a named skip), then the damage (C's
    ``losehp(Maybe_Half_Phys(dmg), "exploding wand", KILLED_BY_AN)``
    -- Maybe_Half_Phys is the PHYS/ACID life-tube arm, so the port
    rides the plain DamageEvent) and ``useup``.  C's ``exercise(A_STR,
    FALSE)`` is a named skip (the module rule).

    SKIP: read.c 2414-2458 -- needs option-system -- the !chg "suddenly" zapping-caller arm and the exercise(A_STR) tail (attrib.c 488-518)
    """
    n = item.spe + chg  # C 2423: the caller's chg adjustment
    if n < 2:
        n = 2  # C 2424-2425: the arbitrary minimum
    # C 2451: d(n, k) -- n dice of k sides; rules.roll is (rng, die, times)
    dmg = roll(rng, _explode_k(item.otyp), n)
    events: List[Event] = [
        MessageEvent(f"{_yname(mon, item)} vibrates violently and explodes!")
    ]
    useupall(world, mon.id, item)  # C 2455: useup(obj), obj = 0
    events += process_events(
        world,
        [
            DamageEvent(
                target=mon.id,
                amount=dmg,
                damage_type=DamageType.MELEE,
                source="exploding wand",
            )
        ],
        rng,
    )
    return events


def recharge(
    world: World, mon: Monster, item: Item, curse_bless: int, rng
) -> List[Event]:
    """C: recharge (src/read.c 730-1009) -- the charging scroll's
    implement arm; ``curse_bless`` is C's -1 (cursed scroll) / +1
    (blessed) / 0 (plain).

    The WAND arm is C's exactly: the cancel undo runs even when cursed
    (743-745), the explosion lottery is ``n > 0 && n*n*n > rn2(7*7*7)``
    (the wishing wand's lottery ignores the dice -- 761-766) into
    ``wand_explode``, and the top-up is ``rn1(5, lim + 1 - 5)`` (==
    ``rn2(5) + lim - 4``), halved by ``rnd`` for the plain scroll
    (``lim == 1`` takes 1 outright), ``spe`` raised to ``n`` or bumped
    by one, the wishing cap (782-788, the unreachable arm kept) and the
    three glow lines (789-794).  The TOOL arm: the ``rechrg < 7``
    counter bump for a charged tool (837-843), the bell (845-854), the
    magic marker (855-895 -- the recharged-marker "permanently dried
    out" arm included), the magic flute / harp family (977-995), and
    every other tool falls to C's ``not_chargable`` (1002-1005).

    The RING arm (802-834, Wave 128) is C's exactly: the destruction
    lottery (``spe > rn2(7) || spe <= -5`` -- the ring explodes even at
    -5 and -6, a +3 does not, 1-in-7 per point above), the pulsate /
    "explodes!" line with the port's plain third-person verb form (C's
    otense agreement -- the objnam vtense system is unported, a named
    simplification), C's ``Ring_gone`` stand-in (the port's ``useup``
    clears the slot through ``setnotworn``) and the ``rnd(3 *
    abs(spe))`` "exploding ring" damage, or the ``spins
    (counter)clockwise`` line with the Ring_off -> ``spe += s`` ->
    setworn -> Ring_on dance over the worn mask (``s``: blessed
    ``rnd(3)``, cursed ``-rnd(2)``, plain +1; C's ``costly_alteration``
    and shop-bill tails are named skips).

    The six tool cases that need ported state (the oil lamp / brass
    lantern -- no ``Item.lamplit`` / oil, the crystal ball, the horn of
    plenty / bag of tricks / can of grease) are named skips (the module
    docstring): they fall through to the not_chargable line, which is
    C's own answer for a non-chargable pick (``charge_ok``'s
    EXCLUDE_SELECTABLE rung).

    SKIP: read.c 729-1009 -- needs identification -- the six state-hungry tool cases (896-976); the port answers them C's not_chargable line
    SKIP: read.c 809-810 -- needs vtense -- the ring-destruction line's otense("explode") agreement (the port prints "explodes"; the objnam vtense system is unported)
    SKIP: read.c 821-822 -- needs shop-billing -- the cursed arm's costly_alteration(COST_DECHNT) reprice (the chwepon alter_cost precedent)
    """
    is_cursed = curse_bless < 0
    is_blessed = curse_bless > 0

    if item.oclass == int(ObjClass.WAND):
        lim = _wand_lim(item)
        # C 743-745: undo any prior cancellation, even when is_cursed
        if item.spe == -1:
            item.spe = 0
        # C 761-766: the explosion lottery -- v = the previous
        # recharge count, the cumulative odds table's test.  C's
        # ``otyp == WAN_WISHING ||`` short-circuit: a wishing wand that
        # was recharged before ALWAYS explodes here (the lottery die is
        # not even spent) -- C's own guard for the lim-1 wand
        n = item.recharged
        if n > 0 and (
            item.otyp == int(O.WAN_WISHING) or n * n * n > _rn2(rng, 7 * 7 * 7)
        ):
            return wand_explode(world, mon, item, roll(rng, lim), rng)  # C 764
        # C 767-768: didn't explode -- bump the counter
        item.recharged = n + 1
        if is_cursed:
            return _stripspe(world, mon, item)
        # C 774-776: the top-up amount (rn1(5, lim + 1 - 5))
        n = 1 if lim == 1 else _rn2(rng, 5) + lim + 1 - 5
        if not is_blessed:
            n = roll(rng, n)  # C 775-776: rnd(n)
        if item.spe < n:
            item.spe = n
        else:
            item.spe += 1
        if item.otyp == int(O.WAN_WISHING) and item.spe > 3:
            # C 782-788: the unreachable wish cap, kept for shape
            return wand_explode(world, mon, item, 1, rng)
        if lim == 1:
            return [_p_glow3(mon, item)]
        if item.spe >= lim:
            return [_p_glow2(mon, item)]
        return [_p_glow1(mon, item)]

    row = object_type(item.otyp)
    if item.oclass == int(ObjClass.RING) and row is not None and row.charged:
        # C 802-834: charging does not affect the ring's BUC status
        s = roll(rng, 3) if is_blessed else (-roll(rng, 2) if is_cursed else 1)
        # C 805: the ring is ON a finger when its slot bit is set
        mask = item.owornmask & (W_RINGL | W_RINGR)
        is_on = bool(mask)
        # C 808: destruction depends on the CURRENT spe, not the
        # adjustment -- and even a -5 / -6 ring still explodes
        if item.spe > _rn2(rng, 7) or item.spe <= -5:
            events: List[Event] = [
                MessageEvent(
                    f"{_yname(mon, item)} pulsates momentarily, then explodes!"
                )
            ]
            # C 811-812: Ring_gone -- C's Ring_off_or_gone + setnotworn;
            # the port's useup clears the slot through delobj's
            # setnotworn (invent.c's port), so the useup IS Ring_gone
            if is_on:
                useup(world, mon.id, item)
            # C 813-815: the damage is rnd(3 * abs(spe)) -- the PRE-
            # destruction spe (C reads obj->spe before useup(obj))
            # (spe is unchanged by the useup -- only the slot bits go)
            dmg = roll(rng, 3 * abs(item.spe))
            events += process_events(
                world,
                [
                    DamageEvent(
                        target=mon.id,
                        amount=dmg,
                        damage_type=DamageType.MELEE,
                        source="exploding ring",
                    )
                ],
                rng,
            )
            if not is_on:
                useup(world, mon.id, item)  # C 814: useup(obj), obj = 0
            return events
        # C 816-834: the spin arm -- Yname2 (no verb), "counter" for a
        # cursed decharge; C's costly_alteration (822) and the shop-bill
        # update (832-833) are named skips (the ledger rows above).
        # The line reads the module's standing _yname form (the stored
        # name -- the glow family's approximation; C's Yname2 would
        # carry the in-use suffix the port's _yname drops)
        events = [
            MessageEvent(
                f"{_yname(mon, item)} spins "
                f"{'counter' if s < 0 else ''}clockwise for a moment."
            )
        ]
        # C 823-828: update while the ring is OFF, then back on the
        # same slot (the attribute / property follow the worn mask).
        # C's Ring_off is Ring_off_or_gone's do_wear.c switch -- the
        # port's core.rings.ring_off, over the cleared mask.
        if is_on:
            worn.setworn(mon, None, mask)
            events += ring_off(world, mon, item)
        item.spe += s
        if is_on:
            worn.setworn(mon, item, mask)
            events += ring_on(world, mon, item)
        return events

    if item.oclass == int(ObjClass.TOOL):
        # C 837-843: the tool counter -- no limit, but the counter used
        # in the marker arm caps at 7
        rechrg = item.recharged
        if row is not None and row.charged and rechrg < 7:
            item.recharged = rechrg + 1
        otyp = item.otyp
        if otyp == int(O.BELL_OF_OPENING):
            # C 845-854
            if is_cursed:
                return _stripspe(world, mon, item)
            if is_blessed:
                item.spe += roll(rng, 3)
            else:
                item.spe += 1
            if item.spe > 5:
                item.spe = 5
            return []
        if otyp in (
            int(O.MAGIC_MARKER),
            int(O.TINNING_KIT),
            int(O.EXPENSIVE_CAMERA),
        ):
            # C 855-895: the marker / tinning kit / expensive camera
            # family (the dried-out arm reads the marker otyp)
            if is_cursed:
                return _stripspe(world, mon, item)
            if rechrg and otyp == int(O.MAGIC_MARKER):
                # C 860-866: previously recharged -- the counter is
                # overridden back to 1 and the marker is dried out
                item.recharged = 1
                if item.spe < 3:
                    return [MessageEvent("Your marker seems permanently dried out.")]
                return [MessageEvent("Nothing happens.")]
            if is_blessed:
                # C 867-880: 15..30 through the 50 / 75 / 127 steps
                n = _rn2(rng, 16) + 15  # C: rn1(16, 15)
                if item.spe + n <= 50:
                    item.spe = 50
                elif item.spe + n <= 75:
                    item.spe = 75
                else:
                    if item.spe + n > 127:
                        item.spe = 127
                    else:
                        item.spe += n
                return [_p_glow2(mon, item)]
            # C 881-894: 10..20 through the 50 / SPE_LIM steps
            n = _rn2(rng, 11) + 10  # C: rn1(11, 10)
            if item.spe + n <= 50:
                item.spe = 50
            elif item.spe + n > SPE_LIM:
                item.spe = SPE_LIM
            else:
                item.spe += n
            return [_p_glow2(mon, item)]
        if otyp in (
            int(O.MAGIC_FLUTE),
            int(O.MAGIC_HARP),
            int(O.FROST_HORN),
            int(O.FIRE_HORN),
            int(O.DRUM_OF_EARTHQUAKE),
        ):
            # C 977-995
            if is_cursed:
                return _stripspe(world, mon, item)
            if is_blessed:
                item.spe += roll(rng, 4, 2)  # C: d(2, 4)
                if item.spe > 20:
                    item.spe = 20
                return [_p_glow2(mon, item)]
            item.spe += roll(rng, 4)
            if item.spe > 20:
                item.spe = 20
            return [_p_glow1(mon, item)]
        # C 996-999: goto not_chargable (the named-skip tool cases and
        # every other tool answer C's own not_chargable line)

    # C 1002-1005: not_chargable -- the feeling-of-loss arm
    return [MessageEvent("You have a feeling of loss.")]


def _seffect_teleportation(
    world: World, mon: Monster, scroll: Item, rng, coord=None
) -> List[Event]:
    """C: seffect_teleportation (src/read.c 2015-2033) -> scrolltele
    (src/teleport.c 848-915; Wave 204).

    The hero reads the scroll: C's scrolltele (the noteleport refusal,
    the disorientation lottery, the controlled-destination getpos --
    the front-end asked through ``teleport.scrolltele_prompt`` and
    hands the answer in as ``coord`` -- then safe_teleds).  A monster
    reader (no C caller) keeps the plain random teleport applier.

    SKIP: read.c 2015-2033 -- needs level-system -- the confused / cursed level_tele() arm (the demo is single-level)
    """
    from .teleport import scrolltele  # local import: cycle

    if mon.is_hero:
        return scrolltele(world, rng, scroll, coord)
    return teleport_to_floor(world, mon.id, rng)


def _learnscrolltyp(world: World, scrolltyp: int, rng=None) -> bool:
    """C: learnscrolltyp (read.c 57-66): a scroll type the hero reads
    for the first time is discovered (C's ``makeknown``, through the
    DiscoveryEvent choke point) and awards 10 experience points
    (``more_experienced(0, 10)`` -- the score XP).  TRUE when it was
    news to the hero."""
    if type_name_known(world, scrolltyp):
        return False
    process_events(
        world,
        [DiscoveryEvent(otyp=scrolltyp, mark_known=True, mark_encountered=True)],
        rng,
    )
    more_experienced(world, 0, 10)
    return True


def _seffect_identify(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_identify (read.c 2055-2100), the scroll half.

    C's ``is_scroll`` is always true here (read_scroll never serves a
    spellbook; the SPE_IDENTIFY spell path of C's seffects is
    unported).  C's order:

    - ``useup(sobj)`` FIRST, before the disclosure (read.c 2071 -- C's
      own comment: the scroll is gone before learnscrolltyp's
      makeknown updates the inventory window), so read_scroll must not
      useup a second time (the FIRE precedent);
    - the disclosure: a confused reader OR a cursed scroll whose type
      was not yet known says "You identify this as an identify
      scroll."; an unconfused reader who did not know the type says
      "This is an identify scroll."; the type is then learned
      (learnscrolltyp) unless it already was.  The confused reader and
      the cursed-unknown case STOP here -- no identification at all;
    - otherwise the pack walk: ``cval`` starts at 1; a blessed scroll,
      or (not cursed AND ``!rn2(5)``), redraws it as ``rn2(5)`` (0 =
      identify everything); then ``identify_pack(cval, !already_known)``
      -- or, with an empty pack, "You're not carrying anything else to
      be identified." (C's ``is_scroll ? " else" : ""``; the spell
      form is unreachable here).

    SKIP: read.c 2090-2091 -- needs luck -- the ``cval == 1 && sblessed && Luck > 0`` bump (no Luck stat in the port)
    """
    sblessed, scursed = scroll.blessed, scroll.cursed
    confused = is_confused(mon)
    already_known = scroll.oclass == int(ObjClass.SPBOOK) or type_name_known(
        world, scroll.otyp
    )

    events: List[Event] = []
    useup(world, mon.id, scroll)  # C: useup(sobj); *sobjp = 0 -- it's gone
    if confused or (scursed and not already_known):
        events.append(MessageEvent("You identify this as an identify scroll."))
    elif not already_known:
        events.append(MessageEvent("This is an identify scroll."))
    if not already_known:
        _learnscrolltyp(world, int(scroll.otyp), rng)
    if confused or (scursed and not already_known):
        return events

    if mon.inventory:
        cval = 1
        if sblessed or (not scursed and _rn2(rng, 5) == 0):
            cval = _rn2(rng, 5)  # note: if cval == 0, identify all items
        events += identify_pack(world, mon, cval, not already_known, rng)
    else:
        events.append(
            MessageEvent("You're not carrying anything else to be identified.")
        )
    return events


def _seffect_gold_detection(
    world: World, mon: Monster, scroll: Item, rng
) -> Tuple[List[Event], int]:
    """C: seffect_gold_detection (read.c 2035-2044): the confused OR
    cursed reader runs ``trap_detect(sobj)`` (detect.c 1010-1088, the
    toes-itching arm -- core.trap_detect); everyone else runs
    ``gold_detect(sobj)`` (detect.c 334-475, core.gold_detect).

    Returns C's answer pair: the events and ``detected`` (C's int 0 /
    1 as a bool).  C's ``if (...) *sobjp = 0`` (read.c 2043) is the
    port's caller discipline: on the failure arm C's strange_feeling
    USES THE SCROLL up itself, so read_scroll skips its own useup (the
    FIRE / identify precedent); on the success arm the caller consumes
    it as doread does.

    No rng draw happens on any arm (the sweep is draw-free; C's only
    draw, the fake gold pile's rnd(10), lives in the outgoldmap display
    walk the port skips -- core.gold_detect's docstring).
    """
    from .detect import gold_detect, trap_detect

    if is_confused(mon) or scroll.cursed:
        return trap_detect(world, mon, scroll)
    return gold_detect(world, mon, scroll)

    # C's `*sobjp = 0` (2043) is the caller's `if not detected: return`
    # below -- the failure arm's strange_feeling already used the scroll
    # up, so doread's useup must not run a second time.


def _seffect_food_detection(
    world: World, mon: Monster, scroll: Item
) -> Tuple[List[Event], int]:
    """C: seffect_food_detection (read.c 2046-2053): ``food_detect(sobj)``
    (detect.c 478-594, core.food_detect) -- unlike the gold scroll's
    effect there is NO confused / cursed detour: C flips the search class
    to POTION_CLASS inside food_detect itself (484-486).  Returns C's
    answer pair (events, detected); C's ``*sobjp = 0`` (2052) is the
    port's caller discipline (the FIRE / identify precedent): on the
    failure arm C's strange_feeling already used the scroll up, so
    read_scroll skips its own useup.

    No rng draw happens on any arm (C's food_detect spends no dice)."""
    from .detect import food_detect

    return food_detect(world, mon, scroll)


def _seffect_magic_mapping(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_magic_mapping (read.c 2102-2154), the scroll half --
    the map overlay's first live caller (Wave 126: core.detect's
    do_mapping / show_map_spot, the display half of HANDOFF §5 step 1).

    C's ``is_scroll`` is always true here (read_scroll never serves a
    spellbook; the SPE_MAGIC_MAPPING spell path is unported).  C's
    order:

    - the scroll's own nommap arm (2112-2121, BEFORE the SDOOR walk):
      "Your mind is filled with crazy lines!" (+ the hallucinating
      "Wow!  Modern art." / the "head spins in bewilderment" tail),
      then confusion (HConfusion + rnd(30)) and NO mapping at all;
    - the blessed SDOOR walk (2122-2133): every secret door becomes a
      real one (C's rogue-level unblock_point arm is a named skip --
      no rogue level; C's own comment: do_mapping() already reveals
      secret passages); C's gk.known (2134) is the scroll-discovery
      system's own row;
    - the non-scroll nommap arm (2137-2142): "Your head spins as
      something blocks the spell!" + the same confusion, no mapping;
    - "A map coalesces in your mind!" (2143), then do_mapping -- with
      C's cursed-and-not-confused scramble (2144-2146): cval sets
      HConfusion = 1 for the walk (the show_map_spot cnf parameter
      scrambles 1 square in 7) and the "Unfortunately, you can't
      grasp the details." tail follows (2150-2153).  C's
      notice_mon_off / on pair (2147 / 2149) is a display-side
      bookkeeping the port has no counterpart for (named skip).

    The scroll is NOT used up here: C's seffects leaves it alive and
    doread consumes it (the caller's useup)."""
    # C's `sobj->oclass == SCROLL_CLASS` -- derived from the object
    # TABLE (the otyp identity fallback, the potions module's
    # _potion_type_from_otyp precedent): a hand-built fixture's oclass
    # field is 0, and C's oclass is never hand-set either.  The
    # scroll_type arm is the port's own dispatch tag (read_scroll's
    # st): it is the fixture's identity, so it counts as the class.
    is_scroll = (
        scroll.oclass == int(ObjClass.SCROLL)
        or scroll.scroll_type is ScrollType.MAGIC_MAPPING
        or scroll.otyp == int(ObjType.SCR_MAGIC_MAPPING)
        or object_type(scroll.otyp).oclass == int(ObjClass.SCROLL)
    )
    sblessed, scursed = scroll.blessed, scroll.cursed
    confused = is_confused(mon)
    events: List[Event] = []
    if is_scroll and world.map.flags.nommap:
        events.append(MessageEvent("Your mind is filled with crazy lines!"))
        if is_hallucinating(mon):
            events.append(MessageEvent("Wow!  Modern art."))
        else:
            events.append(MessageEvent("Your head spins in bewilderment."))
        # C 2119: make_confused(HConfusion + rnd(30), FALSE) -- apply_
        # confusion's max() over the passed absolute duration
        events += process_events(
            world, [StatusEvent(mon.id, "confusion", _rn2(rng, 30) + 1)], rng
        )
        return events
    if is_scroll and sblessed:
        # C 2122-2133: the blessed scroll finds the secret doors first
        for y in range(world.map.height):
            for x in range(world.map.width):
                pos = (x, y)
                if world.map.tile_at(pos).typ == TerrainType.SDOOR:
                    cvt_sdoor_to_door(world.map, pos)
    if world.map.flags.nommap:
        events.append(MessageEvent("Your head spins as something blocks the spell!"))
        # C 2140: the same make_confused(HConfusion + rnd(30), FALSE)
        events += process_events(
            world, [StatusEvent(mon.id, "confusion", _rn2(rng, 30) + 1)], rng
        )
        return events
    events.append(MessageEvent("A map coalesces in your mind!"))
    cval = scursed and not confused
    if cval:
        # C 2146: HConfusion = 1 -- the port's scramble is the do_mapping
        # cnf parameter (C's set_itimeout is the same one-turn state)
        mon.confused = 1
    from .detect import do_mapping

    events += do_mapping(world, rng, cnf=cval)
    if cval:
        mon.confused = 0  # C 2151: HConfusion = 0 -- restore
        events.append(MessageEvent("Unfortunately, you can't grasp the details."))
    return events


# ------------------------------------------------------------
# The genocide wave (C: seffect_genocide + do_genocide)
# ------------------------------------------------------------


def kill_genocided_monsters(world: World) -> None:
    """C: kill_genocided_monsters (read.c 2620-2636) -- every live
    monster of a genocided species is removed at once (the makemon
    NULL gate keeps new ones out).

    The port's mongone stand-in: C also frees the monster's link and
    carries its gold / luggage (the port has no carried-gold state),
    so the removal is the ``alive`` flag alone -- the same death state
    ``rules.apply_damage`` writes (C's DEADMONSTER reads this field).
    No corpse: the species is G_NOCORPSE."""
    from .monst import monsndx

    for mon in world.actors.values():
        if mon.is_hero or not mon.alive:
            continue
        # C: mondata(mtmp) answers &mons[0] for a NULL data -- a
        # flat-stat demo monster without a table row is not genocidable
        if mon.mdata is None:
            continue
        if world.mon_state.mvitals[monsndx(mon.mdata)].mvflags & G_GENOD:
            mon.alive = False


# C: read.c 2823-2825's do_genocide `how` bits.
REALLY = 1  # a real genocide (not the cursed summon arm)
PLAYER = 2  # the pick IS the hero's own species
ONTHRONE = 4  # picked while on a throne (not ported: no thrones)

THATS_ENOUGH_TRIES = "That's enough tries."  # C: thats_enough_tries
GENOCIDE_PROMPT = "What type of monster do you want to genocide?"
CLASS_GENOCIDE_PROMPT = "What class of monsters do you want to genocide?"


def _genocide_is_none(answer: str) -> bool:
    """C's 'none' decline test (read.c 2875-2876 / 2672-2673): 'none',
    "'none'" or 'nothing', case insensitive.  An empty answer is the
    ladder's empty-answer arm, handled by the caller, not a decline."""
    return answer.strip().lower() in ("none", "'none'", "nothing")


def _genocide_is_help(answer: str) -> bool:
    """C's '?' test (read.c 2885-2888 / 2680-2683)."""
    return answer.strip() in ("?", "'?'")


def _genocided_listing_events(world: World) -> List[Event]:
    """C's `list_genocided('g', FALSE)` (read.c 2886 / 2681) -- the
    '#genocided' listing.  The port has no listing surface; the
    '#genocided' command is a named skip (the listing half)."""
    return []


def do_genocide(
    world: World,
    mon: Monster,
    scroll: Item,
    rng,
    how: int,
    answer: str = "",
) -> List[Event]:
    """C: do_genocide (read.c 2827-3017) -- the species prompt ladder.

    The front-end already asked the prompt (``scrolls.genocide_prompt``
    + the TEXT question) and hands the typed line in as ``answer``;
    this function is ONE pass of C's ``for (i = 0; ; i++)`` loop: it
    validates the answer, and on an answer C would re-prompt for
    (empty, unknown, already-genocided, !G_GENO) it returns the
    refusal line and the caller re-asks.  The 5-try refusal and the
    cursed free pass ride the ``how`` bits and the ``rng``.

    ``how`` (read.c 2823-2825): REALLY (1) = a real genocide,
    PLAYER (2) = the pick IS the hero's own species, ONTHRONE (4) =
    a throne pick (unreachable: no thrones).  C's seffects passes
    ``(!scursed) | (2 * !!Confusion)`` -- the Confusion half never
    reaches here: a confused read still goes through
    ``_seffect_genocide``'s plain/cursed dispatch, and the PLAYER
    bit is set here at selection time when the answer names the
    hero's own species (C 2905-2908).

    The cursed arm (REALLY off) takes ONE free ``rndmonst()`` pass
    when the answer declines or the ladder is exhausted (C 2878-2879
    / 2849-2850), then sends ``rn1(3, 4)`` makemons at the hero's
    feet (C 3001-3007) -- the marking rides AFTER the summon, C's
    own order (G_GONE would make makemon refuse the moment it is
    marked).

    Named skips inside (the ledger rows below): the adjalign arms
    (2909-2912), the divine thunderous-voice gate's Deaf half
    (2915), the Hallucination name shuffle (2939-2948), the
    vampshifted / rehumanize tails (2899-2901 / 2991-2992), the
    livelog calls (2957-2962), and the 'Sent in' singular /
    plural inflection (3008-3016, the ``vtense`` token).
    """
    from .makemon import rndmonst
    from .monst import MONS, monname
    from .monst_defs import NON_PM
    from .mondata import is_demon, is_human, name_to_mon

    hero = world.hero_or_none
    events: List[Event] = []

    # C 2839-2843: the PLAYER half -- the pick is forced to the hero's
    # own species (u.umonster), no prompt at all.  Unreachable from
    # the port's dispatch (the PLAYER bit is only ever set at
    # selection time, below), but kept so the function is C-shaped.
    if how & PLAYER and hero is not None and hero.mdata is not None:
        ptr = hero.mdata
        mndx = ptr.pmidx
        buf = monname(ptr)
        return _genocide_finish(world, mon, scroll, rng, how, ptr, mndx, buf)

    # C 2846-2933: the prompt ladder (one pass here; the front-end
    # re-asks on a refusal line).
    if _genocide_is_none(answer):
        if not (how & REALLY):
            free = rndmonst(world, rng)
            if free is not None:
                return _genocide_finish(
                    world, mon, scroll, rng, 0, free, free.pmidx, monname(free)
                )
        return events  # C: livelog declined (named skip) -- no line
    if _genocide_is_help(answer):
        events += _genocided_listing_events(world)
        return events

    from .monst_defs import NEUTRAL

    mndx, _gender = name_to_mon(answer, NEUTRAL)
    if mndx == NON_PM or world.mon_state.mvitals[mndx].mvflags & G_GENOD:
        events.append(
            MessageEvent(
                "Such creatures do not exist in this world."
                if mndx == NON_PM
                else "Such creatures no longer exist in this world."
            )
        )
        return events
    _row = MONS[mndx]
    if _row is None:
        return events
    ptr = _row
    # C 2905-2908: own role / own race -> killplayer (the PLAYER bit).
    if _is_own_species(world, mndx):
        return _genocide_finish(
            world, mon, scroll, rng, how | PLAYER, ptr, mndx, monname(ptr)
        )
    # read.c 2909-2912: the adjalign arms are a named skip (the header
    # row above) -- no alignment system; hero_align is constant
    if is_human(ptr) or is_demon(ptr):
        pass
    # C 2914-2928: the divine refusal for a non-genocidable species.
    if not (ptr.geno & G_GENO):
        events.append(MessageEvent("No, mortal!  That will not be done."))
        return events
    # C 2929-2931: Unchanging prevents rehumanization -- the killplayer
    # bit rides the own-form arm only (handled by the selection above).
    return _genocide_finish(world, mon, scroll, rng, how, ptr, mndx, monname(ptr))


def _is_own_species(world: World, mndx: int) -> bool:
    """C: Your_Own_Role(mndx) || Your_Own_Race(mndx) (read.c 2905 /
    2733) -- the hero's role or race mnum is the pick."""
    from .role import ROLES, RACES

    return ROLES[world.hero_role].mnum == mndx or RACES[world.hero_race].mnum == mndx


def _genocide_finish(
    world: World,
    mon: Monster,
    scroll: Item,
    rng,
    how: int,
    ptr,
    mndx: int,
    buf: str,
) -> List[Event]:
    """C: do_genocide's tail (read.c 2937-3016) -- the marking, the
    wipe line, the self-genocide kill and the cursed summon, shared by
    the typed-answer and the free-pass paths."""
    from .makemon import makemon

    events: List[Event] = []
    if how & REALLY:
        # C 2965: the marking -- genocided and no corpses
        world.mon_state.mvitals[mndx].mvflags |= G_GENOD | G_NOCORPSE
        events.append(MessageEvent(f"Wiped out all {makeplural(buf)}."))
        if how & PLAYER:
            # C 2970-2981: uhp = -1, the killer string by the how bits
            mon.hp = -1
            mon.alive = False
            killer = (
                "genocidal confusion"
                if how & PLAYER and not (how & (REALLY | ONTHRONE))
                else "imperious order" if how & ONTHRONE else "scroll of genocide"
            )
            events.append(DeathEvent(target=mon.id, by=killer))
        kill_genocided_monsters(world)
        return events

    # C 2996-3016: the cursed summon -- rn1(3, 4) makemons at the
    # hero's feet, the marking AFTER the summon (C's order).
    hero = world.hero_or_none
    if hero is None:
        return events
    cnt_target = rng.randint(4, 6)  # C: rn1(3, 4) == rn2(3) + 4
    cnt = 0
    for _ in range(cnt_target):
        if makemon(world, rng, ptr, hero.pos, NO_MINVENT | MM_NOMSG) is None:
            break
        cnt += 1
        if world.mon_state.mvitals[mndx].mvflags & G_EXTINCT:
            break
    world.mon_state.mvitals[mndx].mvflags |= G_GENOD | G_NOCORPSE
    if cnt:
        # C 3011-3013: the census-delta count (the port's cnt is the
        # summon count -- the same number when the census does not
        # move); the singular / plural inflection is the vtense row.
        events.append(MessageEvent(f"Sent in some {makeplural(buf)}."))
    return events


def do_class_genocide(
    world: World, mon: Monster, scroll: Item, rng, answer: str = ""
) -> List[Event]:
    """C: do_class_genocide (read.c 2639-2821) -- the blessed
    scroll's class prompt.

    One pass of C's ``for (j = 0; ; j++)`` loop: the front-end
    asked ``CLASS_GENOCIDE_PROMPT`` (``scrolls.genocide_prompt``)
    and hands the typed line in.  A class answer wipes every
    genocidable (G_GENO, not yet G_GENOD) species of the class --
    plus the hero's own role / race species, which C wipes even
    when they carry no G_GENO bit -- printing one
    ``"Wiped out all %s."`` per species and running
    ``kill_genocided_monsters`` after each marking (C 2749-2752).

    The death arm (C 2771-2780): an own-role / own-race species in
    the class sets ``u.uhp = -1`` (the port's DeathEvent with the
    ``scroll of genocide`` killer, KILLED_BY_AN) -- except the
    Unchanging hero, which C keeps alive through the class sweep
    (the ``feel_dead`` / ``gameover`` half is a named skip).
    The wizard ``*`` arm (2706-2718: eliminate every live monster)
    needs wizard mode and stays a named skip.

    Named skips inside (ledger rows below): the `list_genocided`
    listing (2681), the livelog first-genocide call (2740-2746),
    the `vampshifted` / `polyself` / `rehumanize` tails (2753-2766),
    the ``update_inventory`` (2751), and the `gameover` feel_dead
    half (2759-2764).
    """
    from .monst import MONS, monname
    from .monst_defs import (
        G_UNIQ,
        LOW_PM,
        NUMMONS,
        NON_PM,
        PM_HIGH_CLERIC,
        S_INVISIBLE,
    )
    from .mondata import name_to_monclass

    events: List[Event] = []
    if _genocide_is_none(answer):
        return events  # C: livelog declined -- no line
    if _genocide_is_help(answer):
        events += _genocided_listing_events(world)
        return events

    class_, specific = name_to_monclass(answer, NON_PM)
    if class_ == 0 and specific != NON_PM:
        row = MONS[specific]
        if row is not None:
            class_ = row.mlet
    immunecnt = gonecnt = goodcnt = 0
    for i in range(LOW_PM, NUMMONS):
        row = MONS[i]
        if row is not None and row.mlet == class_:
            if not (row.geno & G_GENO):
                immunecnt += 1
            elif world.mon_state.mvitals[i].mvflags & G_GENOD:
                gonecnt += 1
            else:
                goodcnt += 1
    hero_mlets = set()
    for _m in _own_mnums(world):
        _row = MONS[_m]
        if _row is not None:
            hero_mlets.add(_row.mlet)
    if not goodcnt and class_ not in hero_mlets:
        if gonecnt:
            events.append(MessageEvent("All such monsters are already nonexistent."))
        elif immunecnt or class_ == S_INVISIBLE:
            events.append(
                MessageEvent("You aren't permitted to genocide such monsters.")
            )
        else:
            events.append(
                MessageEvent(
                    "That symbol does not represent any monster."
                    if len(answer) == 1
                    else "That response does not represent any monster."
                )
            )
        return events

    gameover = False
    for i in range(LOW_PM, NUMMONS):
        row = MONS[i]
        if row is None or row.mlet != class_:
            continue
        nam = makeplural(monname(row))
        own = _is_own_species(world, i)
        if own or (
            (row.geno & G_GENO) and not (world.mon_state.mvitals[i].mvflags & G_GENOD)
        ):
            world.mon_state.mvitals[i].mvflags |= G_GENOD | G_NOCORPSE
            kill_genocided_monsters(world)
            events.append(MessageEvent(f"Wiped out all {nam}."))
            if own and not gameover:
                # C 2771-2780: the own-role / own-race death.  The
                # `feel_dead` guard (2775-2779) prints 'You die.' only
                # once -- a class can hold both the role and the race
                # species (the wizard human's '@' class), so the
                # DeathEvent is emitted once too; the Unchanging
                # exemption (2759-2764) is a named skip.
                mon.hp = -1
                mon.alive = False
                events.append(DeathEvent(target=mon.id, by="scroll of genocide"))
                gameover = True
        elif world.mon_state.mvitals[i].mvflags & G_GENOD:
            if not gameover:
                events.append(
                    MessageEvent(f"{nam[0].upper() + nam[1:]} are already nonexistent.")
                )
        elif not gameover:
            # C 2786-2810: the 'aren't permitted to genocide' arm,
            # suppressed for quest beings (no quest system in the
            # port) and the PM_NINJA / samurai disjunct (no samurai
            # disjunct gate -- the port's own-role check covers it).
            from .mondata import type_is_pname
            from .monst_defs import MS_LEADER

            if row.msound == MS_LEADER:
                continue
            unique = bool(row.geno & G_UNIQ)
            named = type_is_pname(row)
            if i == PM_HIGH_CLERIC:
                unique = False
            if unique and not named:
                events.append(
                    MessageEvent(
                        f"You aren't permitted to genocide the {monname(row)}."
                    )
                )
            elif unique or named:
                events.append(
                    MessageEvent(f"You aren't permitted to genocide {monname(row)}.")
                )
            else:
                events.append(MessageEvent(f"You aren't permitted to genocide {nam}."))
    return events


def _own_mnums(world: World) -> List[int]:
    """The hero's role and race mnums (C: gu.urole.mnum /
    gu.urace.mnum)."""
    from .role import ROLES, RACES

    return [ROLES[world.hero_role].mnum, RACES[world.hero_race].mnum]


def _genocide_disclosure(world: World, scroll: Item) -> List[Event]:
    """C: seffect_genocide's head (read.c 1732-1733): the discovery
    line -- printed only when the scroll's type was not yet known, and
    only for the hero (C's You()).  C's ``gk.known = TRUE`` is the
    scroll-discovery bookkeeping the module's standing skip carries."""
    if type_name_known(world, scroll.otyp):
        return []
    return [MessageEvent("You have found a scroll of genocide!")]


def _seffect_genocide(
    world: World, mon: Monster, scroll: Item, rng, answer: Optional[str] = None
) -> List[Event]:
    """C: seffect_genocide (read.c 1722-1739) + do_genocide's ported
    core (read.c 2827-3017, the how == 0 and how == 1 arms).

    C's draw order, auditable with SeqRng: the cursed pick's
    ``rndmonst()`` lottery (the 5-try collapse) is drawn BEFORE the
    ``rn1(3, 4)`` summon count and every makemon's own draws; the
    plain pick is draw-free (the table scan).

    ``answer`` is the getlin line the front-end asked for (the TEXT
    question, ``scrolls.genocide_prompt``).  When it is supplied, the
    real ``do_genocide`` / ``do_class_genocide`` ladder runs: a
    blessed read takes the class prompt, a plain / cursed read the
    species prompt.  When it is None (no prompt layer -- every
    existing pin), the decision-5 collapse below still answers: the
    plain read takes the FIRST genocidable (G_GENO, not yet G_GENOD)
    species of the level's difficulty band, the cursed read takes one
    free ``rndmonst()`` pass (C's "no free pass" arm, 2878).  So are
    the adjalign / Unchanging / polyself / rehumanize / done() /
    livelog arms of the pick ladder and the singular-form "Sent in"
    line (the rows below).

    The self-genocide arm (the picked species IS the hero's own) writes
    ``uhp = -1`` through the DeathEvent choke point with C's "genocidal
    confusion" killer string -- C's ``done(GENOCIDED)`` equivalent.
    An Unchanging hero is exempt (C 2929-2931: Unchanging prevents
    rehumanization -- no death for its own species).
    """
    from .makemon import (
        LOW_PM,
        SPECIAL_PM,
        makemon,
        monmax_difficulty,
        monmin_difficulty,
        rndmonst,
        uncommon,
    )
    from .monst import MONS, monname, monsndx
    from .objects import Prop
    from .props import has_property

    events: List[Event] = _genocide_disclosure(world, scroll)
    if answer is not None:
        # the front-end asked the prompt (the TEXT question); the
        # real ladder runs.  Blessed scrolls take the class prompt
        # (read.c 1736), the rest the species prompt (1738).
        if scroll.blessed:
            return events + do_class_genocide(world, mon, scroll, rng, answer)
        return events + do_genocide(
            world, mon, scroll, rng, 0 if scroll.cursed else REALLY, answer
        )
    ptr = None
    if scroll.cursed:
        # C 2878: a cursed read gets ONE free rndmonst() pass (the
        # "no free pass" arm keeps C's own draw order: the lottery die
        # here, before the summon count below)
        ptr = rndmonst(world, rng)
        if ptr is None:
            # C 2849-2853: no free pass and no random monster left --
            # C's thats_enough_tries is the front-end's; the port stays
            # silent (a named skip of the prompt ladder)
            return events
    else:
        # the decision-5 pick: the first genocidable species of the
        # level band (C: name_to_mon answers one typed name)
        minmlev = monmin_difficulty(world.lev)
        maxmlev = monmax_difficulty(world.lev, world.hero_ulevel)
        for mndx in range(LOW_PM, SPECIAL_PM):
            cand = MONS[mndx]
            if (
                cand is not None
                and not uncommon(world, mndx)
                and (cand.geno & G_GENO) != 0
                and minmlev <= cand.difficulty <= maxmlev
                and not (world.mon_state.mvitals[mndx].mvflags & G_GENOD)
            ):
                ptr = cand
                break
        if ptr is None:
            # C 2892-2896: "Such creatures do not exist in this world."
            # belongs to the typed-name prompt (named skip); the port's
            # band scan can come up empty on a fully-genocided world --
            # C would re-prompt, the port stays silent
            return events

    mndx = monsndx(ptr)
    if (ptr.geno & G_GENO) == 0 or world.mon_state.mvitals[mndx].mvflags & G_GENOD:
        # the cursed free pass can land on a species C would have
        # refused (2914-2928) or an already-genocided one -- C re-prompts
        # there; the port stays silent (named skips)
        return events

    buf = monname(ptr)  # C: realbuf = ptr->pmnames[NEUTRAL]

    if scroll.cursed:
        # C 2996-3016: the "sent in" summon -- rnd(3,4) makemons at the
        # hero's feet (C's u.ux/u.uy, NO_MINVENT | MM_NOMSG), stopping
        # on the NULL answer or when the last one made the species
        # extinct; the line counts the SUMMONED count (C 3011), which
        # the makemon NULLs make smaller than the attempt count.  C's draw
        # order: the summon happens BEFORE the marking (C 2965) -- the
        # port keeps that order because G_GONE (= G_GENOD | G_EXTINCT)
        # would make makemon's own G_GONE gate refuse the species the
        # moment it is marked.
        hero = world.hero_or_none
        if hero is None:
            return events
        cnt = 0
        cnt_target = rng.randint(4, 6)  # C: rn1(3, 4) == rn2(3) + 4
        for _ in range(cnt_target):
            if makemon(world, rng, ptr, hero.pos, NO_MINVENT | MM_NOMSG) is None:
                break
            cnt += 1
            if world.mon_state.mvitals[mndx].mvflags & G_EXTINCT:
                break
        # C 2965: the marking -- genocided and no corpses (AFTER the
        # summon, C's own order)
        world.mon_state.mvitals[mndx].mvflags |= G_GENOD | G_NOCORPSE
        if cnt:
            # C 3011-3013: the line's "some " + plural / an(buf) split
            # rides the CENSUS delta; the port prints the plural form
            # always (the vtense row)
            events.append(MessageEvent(f"Sent in some {makeplural(buf)}."))
        # else: C's nothing_happens is the front-end's (silent here)
        return events

    # C 2965: the marking -- genocided and no corpses
    world.mon_state.mvitals[mndx].mvflags |= G_GENOD | G_NOCORPSE
    # C 2966: "Wiped out all <species>" (the hero's own species reads
    # "all humans" in C too -- the which == "all " arm)
    events.append(MessageEvent(f"Wiped out all {makeplural(buf)}."))
    if mon.mdata is ptr and has_property(world, mon, Prop.UNCHANGING):
        # C 2929-2931: "Unchanging prevents rehumanization" -- an
        # Unchanging hero whose picked species IS its own form does NOT
        # die (killplayer never gets set).  C's arm sits in the pick
        # loop's tail and guards `ptr == gy.youmonst.data`; the port's
        # decision-5 pick has no loop, so the guard rides the identity
        # compare below (same condition, same answer -- the C arm is
        # the gate-OFF path of the self-genocide kill).  C's 2985-2992
        # tails (the polymorphed-else rehumanize) stay named skips.
        # (The exemption is a silent state read -- no C line prints.)
        pass
    elif mon.mdata is ptr:
        # C 2969-2990: self-genocide -- the player picked its own kind
        # (the typed prompt's Your_Own_Role / Your_Own_Race check, C
        # 2905-2908, decides at SELECTION time; the port's band-scan
        # collapse compares the species ROW, C's `ptr ==
        # gy.youmonst.data` identity -- NOT mnum: the port's hero
        # carries its species in `mdata` and its mnum stays -1, so an
        # mnum compare made this arm dead code); uhp = -1 through the
        # death choke point, C's killer string is "genocidal confusion"
        # (the PLAYER bit is the confused-scroll path C's seffects
        # cannot pass -- the string the port prints is the
        # deliberate-pick arm's)
        mon.hp = -1
        mon.alive = False
        events.append(DeathEvent(target=mon.id, by="genocidal confusion"))
    # C 2994: kill_genocided_monsters() runs after BOTH arms (C's
    # if (killplayer) / else falls through to it; C's done() ends the
    # game there, the port's DeathEvent is a choke point the caller
    # keeps processing -- the walk is the structural reading)
    kill_genocided_monsters(world)
    return events


# ------------------------------------------------------------
# The create_particular family (C: read.c 3137-3409)
# ------------------------------------------------------------


@dataclass
class CreateParticularData:
    """C: struct _create_particular_data (read.c 3140-3153) -- the
    parse result `create_particular_creation` consumes."""

    quan: int = 1
    monclass: int = 61  # C: MAXMCLASSES (monst_defs.MAXMCLASSES)
    which: int = -1
    fem: int = -1  # MALE 0 / FEMALE 1 / -1 unspecified (C's `fem`)
    genderconf: int = -1  # the gender-name conflict (C's `genderconf`)
    randmonst: bool = False
    maketame: bool = False
    makepeaceful: bool = False
    makehostile: bool = False
    sleeping: bool = False
    saddled: bool = False
    invisible: bool = False
    hidden: bool = False


def _strstri(s: str, needle: str) -> int:
    """C: strstri -- the first case-insensitive occurrence index of
    `needle` in `s`, or -1."""
    return s.lower().find(needle.lower())


def _blank_keyword(bufp: str, needle: str) -> Tuple[str, bool]:
    """C's `strstri` + `memset(tmpp, ' ', ...)` (read.c 3170-3195):
    blank the FIRST case-insensitive occurrence of `needle` in
    `bufp`, returning the blanked string and whether it matched."""
    idx = _strstri(bufp, needle)
    if idx == -1:
        return bufp, False
    end = idx + len(needle)
    return bufp[:idx] + " " * len(needle) + bufp[end:], True


def create_particular_parse(
    world: World, hero: Monster, string_: str
) -> Tuple[Optional[CreateParticularData], List[Event]]:
    """C: create_particular_parse (read.c 3137-3250) -- the wizard
    `^G` / create-monster answer's parse.

    Returns `(data, events)`: `data` is None when C's parse answers
    FALSE (no valid monster was chosen); `events` carries the parse's
    own refusal lines (the port's pure parse returns them as data --
    the C `pline` of the caller rides `create_particular`'s loop).

    The walk is C's: quantity (a leading digit run, else
    `1 + (gm.multi if > 0)`), the `QUAN_LIMIT` cap (one per cell:
    `ROWNO * (COLNO - 1)` -- the map's own size), the gear / state /
    gender keyword blanking (case-insensitive `strstri`, `female`
    checked before `male`), `mungspaces`, the initial-disposition
    prefix (`tame` / `peaceful` / `hostile`), the wizard `*` /
    `random` answer, `name_to_mon` with the gender-conflict record
    (an explicit gender term against a gendered name sets
    `genderconf`), then `name_to_monclass` with the `S_invisible` ->
    stalker and `S_WORM_TAIL` -> long-worm adjustments.
    """
    from .hacklib import mungspaces
    from .monst_defs import (
        MAXMCLASSES,
        MALE,
        FEMALE,
        NEUTRAL,
        NON_PM,
        PM_LONG_WORM,
        PM_STALKER,
        S_INVISIBLE,
        S_WORM_TAIL,
    )
    from .mondata import name_to_mon, name_to_monclass

    data = CreateParticularData(
        quan=1 + (world.multi if world.multi > 0 else 0),
        monclass=MAXMCLASSES,
        which=hero.mnum if hero.mnum >= 0 else -1,
    )
    bufp = string_
    # quantity (C 3156-3161)
    if bufp and bufp[0].isdigit():
        i = 0
        while i < len(bufp) and bufp[i].isdigit():
            i += 1
        data.quan = int(bufp[:i])
        bufp = bufp[i:]
        while bufp.startswith(" "):
            bufp = bufp[1:]
    # QUAN_LIMIT (C 3163-3167): one per cell, (0..ROWNO-1) x (1..COLNO-1)
    quan_limit = len(world.map.tiles) * (len(world.map.tiles[0]) - 1)
    if data.quan < 1 or data.quan > quan_limit:
        from .minion import monster_census

        data.quan = quan_limit - monster_census(world, False)
    # gear (C 3170-3173)
    bufp, data.saddled = _blank_keyword(bufp, "saddled ")
    # state (C 3175-3186)
    bufp, data.sleeping = _blank_keyword(bufp, "sleeping ")
    bufp, data.invisible = _blank_keyword(bufp, "invisible ")
    bufp, data.hidden = _blank_keyword(bufp, "hidden ")
    # gender (C 3188-3195): female before male
    bufp, hit = _blank_keyword(bufp, "female ")
    if hit:
        data.fem = FEMALE
    bufp, hit = _blank_keyword(bufp, "male ")
    if hit:
        data.fem = MALE
    bufp = mungspaces(bufp)
    # initial disposition (C 3198-3207)
    if bufp.lower().startswith("tame "):
        bufp = bufp[5:]
        data.maketame = True
    elif bufp.lower().startswith("peaceful "):
        bufp = bufp[9:]
        data.makepeaceful = True
    elif bufp.lower().startswith("hostile "):
        bufp = bufp[8:]
        data.makehostile = True
    # wizard random (C 3209-3211)
    if world.wizard and bufp in ("*", "random"):
        data.randmonst = True
        return data, []
    # C passes gender_name_var = NEUTRAL (313... 3142); name_to_mon's
    # *gender_name_var out-param carries the gender the name hints at
    # (mondata.c 1081-1084), and the conflict check below reads the
    # RETURNED value, not the initial NEUTRAL.
    data.which, gender_name_var = name_to_mon(bufp, NEUTRAL)
    # gender conflict (C 3221-3229)
    if data.fem in (MALE, FEMALE):
        if gender_name_var != NEUTRAL and data.fem != gender_name_var:
            data.genderconf = gender_name_var
    else:
        data.fem = gender_name_var
    if data.which != NON_PM:
        return data, []
    data.monclass, which = name_to_monclass(bufp, NON_PM)
    data.which = which
    if data.which != NON_PM:
        data.monclass = MAXMCLASSES
        return data, []
    if data.monclass == S_INVISIBLE:
        data.which = PM_STALKER
        data.monclass = MAXMCLASSES
        return data, []
    if data.monclass == S_WORM_TAIL:
        data.which = PM_LONG_WORM
        data.monclass = MAXMCLASSES
        return data, []
    if data.monclass > 0:
        data.which = hero.mnum if hero.mnum >= 0 else -1
        return data, []
    return None, []


def create_particular_creation(
    world: World, hero: Monster, data: CreateParticularData, rng, force: bool = False
) -> Tuple[bool, List[Event]]:
    """C: create_particular_creation (read.c 3252-3358) -- the
    `^G` creation loop over `data`.

    Returns `(madeany, events)`.  `force` answers C's `y_n`
    ("Creating %s instead; force %s?", 3268-3272) for the
    `cant_revive` substitution: True keeps the asked species, False
    (the default) takes the substituted one.  The `y_n` prompt
    itself is a named skip (no core-side yn machinery); the
    `flash_mon` / `newcham` tails are named skips too.

    The loop is C's: the `cant_revive` substitution head, then per
    quantity a `mkclass` / `rndmonst` pick when the parse named a
    class or a random, the gender flags (with the `genderconf`
    arm), the `MM_MINVIS` / `MM_NOEXCLAM` flags, `makemon` at the
    hero's square, then the tame / peaceful / hostile, saddle,
    hider and sleeping arms.
    """
    from .makemon import makemon, mkclass, rndmonst
    from .monst import MONS
    from .monst_defs import FEMALE, MAXMCLASSES, NON_PM, PM_LONG_WORM_TAIL
    from .objects import W_SADDLE
    from .types import MmFlags
    from .tame import tamedog
    from .worn import which_armor
    from .steed import can_saddle, put_saddle_on_mon

    events: List[Event] = []
    whichpm = None
    firstchoice = NON_PM
    if not data.randmonst:
        firstchoice = data.which
        # C 3263: cant_revive(&d->which, FALSE, NULL) -- the revival
        # refusal ladder (a shopkeeper / cleric / angel becomes a
        # human zombie, a long-worm tail the long worm, a unique
        # corpse a doppelganger)
        substituted, changed = cant_revive(data.which, False, None)
        if changed and firstchoice != PM_LONG_WORM_TAIL:
            if force:
                data.which = firstchoice
            else:
                data.which = substituted
        whichpm = MONS[data.which]
    madeany = False
    for _ in range(data.quan):
        mmflags = MmFlags(0)
        if data.monclass != MAXMCLASSES:
            whichpm = mkclass(world, rng, data.monclass, 0)
        elif data.randmonst:
            whichpm = rndmonst(world, rng)
        if data.genderconf == -1:
            if (
                data.fem != -1
                and whichpm is not None
                and not _is_male(whichpm)
                and not _is_female(whichpm)
            ):
                mmflags |= MmFlags.FEMALE if data.fem == FEMALE else MmFlags.MALE
            mmflags |= MmFlags.NOEXCLAM
        else:
            # the explicit gender term overrides the gendered name
            # (C 3303-3304: d->fem is left as-is)
            mmflags |= MmFlags.FEMALE if data.fem == FEMALE else MmFlags.MALE
        if data.invisible:
            mmflags |= MmFlags.MINVIS
        mtmp = makemon(world, rng, whichpm, hero.pos, mmflags)
        if mtmp is None:
            if data.monclass == MAXMCLASSES and not data.randmonst:
                break
            continue
        mx, my = mtmp.pos
        if data.maketame:
            tamedog(world, mtmp, False, rng)
        elif data.makepeaceful or data.makehostile:
            mtmp.mtame = 0
            mtmp.mpeaceful = data.makepeaceful
            from .makemon import set_malign

            set_malign(world, mtmp)
        if (
            data.saddled
            and can_saddle(mtmp)
            and which_armor(world, mtmp, W_SADDLE) is None
        ):
            put_saddle_on_mon(world, None, mtmp, rng)
        if data.hidden and _can_hide(world, mtmp, mx, my):
            mtmp.mundetected = True
        if data.sleeping:
            mtmp.sleeping = 1
        madeany = True
    return madeany, events


def _is_male(ptr) -> bool:
    """C: is_male -- the M2_MALE flag (the port's `mondata` reader)."""
    from .mondata import is_male

    return is_male(ptr)


def _is_female(ptr) -> bool:
    """C: is_female -- the M2_FEMALE flag."""
    from .mondata import is_female

    return is_female(ptr)


def _can_hide(world: World, mtmp, mx: int, my: int) -> bool:
    """C 3337-3341: the `hidden` arm's conditions -- a hider (not a
    mimic), a hides-under species with something on the square, or an
    eel in a pool."""
    from .mondata import hides_under, is_hider
    from .monst_defs import S_EEL, S_MIMIC
    from .types import is_pool

    ptr = mtmp.mdata
    if ptr is None:
        return False
    if is_hider(ptr) and ptr.mlet != S_MIMIC:
        return True
    if hides_under(ptr) and len(world.items_at((mx, my))) > 0:
        return True
    return ptr.mlet == S_EEL and is_pool(world.map.tile_at((mx, my)).typ)


# ------------------------------------------------------------
# The amnesia wave (C: seffect_amnesia)
# ------------------------------------------------------------


# C: the ALL_SPELLS bit of forget()'s howmuch (read.c 1014-1019)
ALL_SPELLS = 1


def forget(world: World, howmuch: int, rng) -> List[Event]:
    """C: forget (read.c 1020-1041) -- the amnesia scroll's real walk.

    Draw order (C's): the ball-and-chain felt flag (no draw), the
    spell loss (losespells, only when ``howmuch & ALL_SPELLS``), then
    the skill drain's ``rnd(howmuch ? 5 : 3)`` count die, then the
    drain's own draws.  The meverseen walks (C 1034-1040: the level
    monster list and the migrating list) have no port home -- the
    port has no per-monster "ever seen" flag and no migrating
    monsters -- and stay a named skip; the ball-and-chain arm IS live
    (ball.punished, you(hero).bc_felt).  The drain messages are C's
    "You forget ..." lines, returned as MessageEvents; a hero with
    no skill state (or none advanced) draws only the count die,
    but the die still draws (C evaluates rnd() unconditionally).
    The ``exercise(A_WIS, FALSE)`` tail is C's seffect_amnesia 1847,
    NOT forget's -- the caller draws it after the Maud ladder.
    """
    from . import ball
    from .spells import losespells

    events: List[Event] = []
    if ball.punished(world):
        you(world.hero).bc_felt = 0  # C 1025-1026
    if howmuch & ALL_SPELLS:
        events += losespells(world, rng)  # C 1028-1029 (no prints)
    # C 1032: drain_weapon_skill(rnd(howmuch ? 5 : 3)) -- rnd(n)
    # is rn2(n) + 1 (1..n); _rn2 is the 0-based half.  The count
    # die draws even when the hero carries no skill state (the
    # drain is then a no-op) -- C evaluates rnd() unconditionally.
    count = _rn2(rng, 5 if howmuch else 3) + 1
    skills = you(world.hero).skills
    if skills is not None:
        from .weapon import drain_weapon_skill

        for msg in drain_weapon_skill(skills, count, rng):
            events.append(MessageEvent(msg))
    return events


def _seffect_amnesia(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_amnesia (read.c 1830-1848).

    The forget walk runs FIRST (C 1837: ``forget((!sblessed ?
    ALL_SPELLS : 0))`` -- a blessed scroll forgets only the skills,
    never the spells), then the Maud ladder: the hallucination
    override, then the player-name "Maud" check (no player-name
    state -- named skip), then the ``rn2(2)`` coin-flip between the
    two Maud lines, then C's ``exercise(A_WIS, FALSE)`` tail (1847)
    -- drawn on EVERY arm, including the hallucination override
    (C falls through to 1847).  C's ``gk.known`` is the
    scroll-discovery bookkeeping (the module's standing skip).
    """
    from .attrib import A_WIS, exercise

    events = forget(world, 0 if scroll.blessed else ALL_SPELLS, rng)
    if is_hallucinating(mon):
        # C 1838-1839: Your("mind releases itself from mundane concerns.")
        events.append(MessageEvent("Your mind releases itself from mundane concerns."))
        exercise(world, A_WIS, False, rng)  # C 1847
        return events
    if _rn2(rng, 2):
        events.append(MessageEvent("Who was that Maud person anyway?"))
    else:
        events.append(MessageEvent("Thinking of Maud you forget everything else."))
    exercise(world, A_WIS, False, rng)  # C 1847
    return events


# ------------------------------------------------------------
# The stinking-cloud wave (C: seffect_stinking_cloud +
# do_stinking_cloud + core.region's gas cloud)
# ------------------------------------------------------------


def scroll_coord_prompt(world: World, scroll: Item) -> Optional[str]:
    """C: the prompt line a scroll's getpos pre-ask prints, or None when
    this scroll asks for no coordinate.

    Two scrolls prompt: the blessed scroll of fire's explosion centre
    (read.c 1898, ``"Where do you want to center the explosion?"``)
    and the scroll of stinking cloud's (3087-3088, ``"Where do you
    want to center the %scloud?"`` -- C's ``mention_stinking`` is the
    already-known type, since the disclosure line just told the
    reader).  A PURE helper the front-ends call after getobj chose the
    scroll, so both ask the same question (the ``lock.apply_question``
    precedent); the ``GetposResult`` answer rides ``ReadCommand.coord``
    down to the effect.

    C's gates: the confused reader never reaches the fire prompt
    (1870-1890), and the not-confused Underwater arm is the standing
    ``water`` skip -- the port has no water state.
    """
    if scroll.otype != ObjectType.SCROLL:
        return None
    st = scroll.scroll_type
    if st is ScrollType.FIRE and scroll.blessed and not is_confused(world.hero):
        return "Where do you want to center the explosion?"
    if st is ScrollType.STINKING_CLOUD:
        which = "stinking " if type_name_known(world, scroll.otyp) else ""
        return f"Where do you want to center the {which}cloud?"
    return None


def genocide_prompt(world: World, scroll: Item) -> Optional[str]:
    """C: the getlin prompt a genocide scroll asks, or None when this
    scroll asks for no text answer.

    Blessed scrolls take the class prompt (``do_class_genocide``,
    read.c 2652); the plain and cursed scrolls take the species
    prompt (``do_genocide``, read.c 2855).  A PURE helper the
    front-ends call after getobj chose the scroll, so both ask the
    same question (the ``scroll_coord_prompt`` precedent); the typed
    line rides ``ReadCommand.answer`` down to the effect.  The
    confused-reader arm of C's seffects (``2 * !!Confusion``) is a
    named skip: the port has no confusion flag on the scroll read,
    so a confused reader still gets the plain prompt.

    The second-and-later prompts carry the ``[enter '?' ...]``
    suffix (C 2857-2862 / 2652-2658); the front-end re-asks with the
    suffix when the first answer was a refusal -- the first prompt is
    the plain one."""
    del world
    if scroll.otype != ObjectType.SCROLL:
        return None
    if scroll.scroll_type is not ScrollType.GENOCIDE:
        return None
    return CLASS_GENOCIDE_PROMPT if scroll.blessed else GENOCIDE_PROMPT


def can_center_cloud(world: World, x: int, y: int) -> bool:
    """C: can_center_cloud (read.c 1080-1086) -- can a cloud be
    CENTERED here?  valid_cloud_pos plus the hero's sight and the 32-
    square distance cap (C's distu is squared-distance: < 32 means
    within 5 squares + diagonals)."""
    from .region import valid_cloud_pos

    if not valid_cloud_pos(world, x, y):
        return False
    return can_see(world, (x, y)) and dist2(world.hero.pos, (x, y)) < 32


def display_stinking_cloud_positions(world: World, on_off: bool) -> None:
    """C: display_stinking_cloud_positions (read.c 1088-1113) -- the
    highlight walk do_stinking_cloud installs through
    getpos_sethilite.  On: every square within 6 of the hero that
    can_center_cloud accepts, except the hero's own (the u_at skip,
    so the map stays readable); off: clear the set (C's
    ``tmp_at(DISP_END, 0)``).  The port's display half is the
    highlight SET (World.getpos_state.cloud_target_set) -- the window
    layer draws it; the acceptance half is the C predicate whole
    (the display_spell_target_positions precedent)."""
    if not on_off:
        world.getpos_state.cloud_target_set = []
        return
    hx, hy = world.hero.pos
    world.getpos_state.cloud_target_set = [
        (hx + dx, hy + dy)
        for dx in range(-6, 7)
        for dy in range(-6, 7)
        if (hx + dx, hy + dy) != (hx, hy) and can_center_cloud(world, hx + dx, hy + dy)
    ]


def cant_revive(
    mtype: int, revival: bool, from_obj: Optional[Item] = None
) -> Tuple[int, bool]:
    """C: cant_revive (read.c 3112-3135) -- the revival / creation
    refusal ladder: returns ``(mtype, changed)`` (C mutates ``*mtype``
    and returns TRUE/FALSE).  Guards, clerics and angels become human
    zombies (a shopkeeper only when NOT reviving); a long-worm tail
    becomes the long worm; a unique-corpse species becomes a
    doppelganger unless the source carries an omonst (the port's Item
    has no omonst field, so that arm always reads FALSE -- named
    skip).  The PM anchors resolve like core.minion's."""
    from .minion import PM_ANGEL, PM_GUARD
    from .monst import PM_NAMES
    from .monst_defs import (
        PM_ALIGNED_CLERIC,
        PM_HIGH_CLERIC,
        PM_HUMAN_ZOMBIE,
        PM_LONG_WORM,
        PM_LONG_WORM_TAIL,
        PM_SHOPKEEPER,
    )

    if (
        mtype == PM_GUARD
        or (mtype == PM_SHOPKEEPER and not revival)
        or mtype == PM_HIGH_CLERIC
        or mtype == PM_ALIGNED_CLERIC
        or mtype == PM_ANGEL
    ):
        return PM_HUMAN_ZOMBIE, True
    if mtype == PM_LONG_WORM_TAIL:
        return PM_LONG_WORM, True
    from .mondata import unique_corpstat
    from .monst import MONS

    ptr = MONS[mtype] if 0 <= mtype < len(MONS) else None
    if ptr is not None and unique_corpstat(ptr) and not _has_omonst(from_obj):
        return PM_NAMES.index("doppelganger"), True
    return mtype, False


def _has_omonst(item: Optional[Item]) -> bool:
    """C: has_omonst(from_obj) -- the corpse's omonst (the species it
    really was).  The port's Item carries no omonst field, so the
    test is always FALSE (the named skip at cant_revive)."""
    return False


def _seffect_stinking_cloud(
    world: World, mon: Monster, scroll: Item, rng, coord=None
) -> List[Event]:
    """C: seffect_stinking_cloud (read.c 1991-2003) + do_stinking_cloud
    (read.c 3083-3106).

    C's draw order: the cloud's growth shuffles and the ttl draw all
    happen inside core.region.create_gas_cloud (its own docstring).

    The getpos prompt is live: the front-end asks through
    ``scroll_coord_prompt`` and hands the answer in as ``coord`` (None
    keeps the hero's own square -- the old decision-5 collapse).  C's
    refusal ladder: an aborted prompt (``getpos(...) < 0``) prints
    "Never mind." and makes no cloud; an answer ``can_center_cloud``
    refuses prints the whiff line -- "Ugh... someone cut the cheese."
    when hallucinating, else "The scroll crumbles with a whiff of
    rotten eggs." (3095-3103, the scroll-class wording).  Only a valid
    centre reaches create_gas_cloud (3104-3105).

    C's ``gk.known`` is the scroll-discovery bookkeeping (the module's
    standing skip); the disclosure line is the type_name_known gate
    (the genocide scroll's precedent -- C's SPBOOK_CLASS arm is
    unreachable, the port has no spellbook)."""
    from .mkobj import bcsign
    from .region import create_gas_cloud

    events: List[Event] = []
    if not type_name_known(world, scroll.otyp):
        # C 1999-2000: "You have found a scroll of stinking cloud!"
        events.append(MessageEvent("You have found a scroll of stinking cloud!"))
    # C 3085-3103: the getpos answer is the cloud's centre (the
    # hero's own square when the caller passed none -- the old
    # decision-5 collapse; C's cc starts there, 3089-3090)
    cc: Pos = mon.pos
    if coord is not None:
        if coord.result < 0:
            # C 3092-3094: getpos aborted -- pline1(Never_mind)
            events.append(MessageEvent("Never mind."))
            return events
        cc = (coord.x, coord.y)
        if not can_center_cloud(world, cc[0], cc[1]):
            # C 3095-3103: the out-of-range refusal ladder
            if is_hallucinating(mon):
                events.append(MessageEvent("Ugh... someone cut the cheese."))
            else:
                events.append(
                    MessageEvent("The scroll crumbles with a whiff of rotten eggs.")
                )
            return events
    # C 3104-3105: create_gas_cloud(cc.x, cc.y, 15 + 10 * bcsign(sobj),
    # 8 + 4 * bcsign(sobj))
    bc = bcsign(scroll)
    cloud, cloud_events = create_gas_cloud(
        world,
        cc[0],
        cc[1],
        15 + 10 * bc,
        8 + 4 * bc,
        rng,
    )
    events += cloud_events
    return events


# ------------------------------------------------------------
# The command entry point (C: doread)
# ------------------------------------------------------------


# ------------------------------------------------------------
# The spellbook study (C: spell.c 114-682 -- the book half)
# ------------------------------------------------------------
#
# C's doread (read.c 609-611) hands every SPBOOK_CLASS object to
# study_book() BEFORE seffects / useup, so reading a spellbook never
# consumes it and never runs a scroll effect.  study_book() (467-641)
# sets up the multi-turn study; learn() (355-463) does the work.
# The port lands the whole ladder as a one-turn collapse (C's multi-turn
# `nomul` occupation and the `delay` countdown are documented
# simplifications -- there is no book occupation in the demo read path
# yet); the know-state (C's sp_know) is now live (SpellMem.known,
# core.spells.KEEN).


def _rn1(rng, n: int, off: int) -> int:
    """C rn1(n, off): rn2(n) + off (the house rng duck-type)."""
    return _rn2(rng, n) + off


def take_gold(world: World) -> List[Event]:
    """C: take_gold (src/sit.c 14-33) -- take away the hero's money:
    every COIN_CLASS item leaves the pack.  "You feel a strange
    sensation." when there was no gold, else "You notice you have no
    gold!" (the botl redraw is the renderer's).

    Divergence: C runs a `remove_worn_item` pre-pass over the hero's
    worn gear first (a coin cannot be worn, so it is a no-op in
    practice); the port skips it -- the pack sweep alone is
    player-identical."""
    from .invent import delobj, money_cnt

    hero = world.hero
    had = money_cnt(hero) > 0
    for item in list(hero.inventory):
        if item.oclass == int(ObjClass.COIN):
            delobj(world, item.id, force=True)
    if not had:
        return [MessageEvent("You feel a strange sensation.")]
    return [MessageEvent("You notice you have no gold!")]


def cursed_book(world: World, book: Item, rng) -> Tuple[List[Event], bool]:
    """C: cursed_book (spell.c 129-185) -- the cursed-book study's
    hazard ladder, a 7-way `rn2(lev)` switch over the book's level.
    Returns (events, destroyed): the destroyed flag is C's TRUE answer
    (the case-6 exploding rune -- the caller useups the book).

    The arms: 0 the wrenching-sensation random teleport; 1 the
    threatened aggravate; 2 the blindness (BlindedTimeout + rn1(100,
    250)); 3 take_gold; 4 the comprehension-failure confusion (HConfusion
    + rn1(7, 16)); 5 the contact poison (gloved -> erode the gloves,
    else the poison strength damage with the in_use flip); 6 the
    exploding rune (Antimagic shields it, else 2*rnd(10)+5 "exploding
    rune" damage) -- the only destroying arm; default rndcurse.

    Divergences (documented, not bugs): (a) C 162-163 temporarily
    clears `in_use` around the poison arm so a death cannot destroy
    the book -- the port has no Item.in_use field and the study path
    never marks the book in_use, so the flip is a no-op; (b) the
    Antimagic shield skips C's `shieldeff` flash (the port has no
    shieldeff).  C's `Maybe_Half_Phys` halving (spell.c 177) is NOT
    a divergence: MAGIC_MISSILE is not physical damage, so C does not
    halve either -- the port's `apply_damage(..., MAGIC_MISSILE)`
    matches.  (The halving DOES matter for the hero's own exploding
    rune cast at themselves -- see `spell_backfire`, phase D.)"""
    from .attrib import poison_strdmg
    from .mcastu import aggravate, rndcurse
    from .objects_defs import Prop
    from .props import has_property
    from .rules import apply_blind, apply_confusion, apply_damage, teleport_to_floor
    from .worn import ERODE_CORRODE, EF_GREASE, EF_VERBOSE, which_armor

    events: List[Event] = []
    hero = world.hero
    lev = object_type(book.otyp).oc2
    roll_idx = _rn2(rng, lev) if lev > 0 else 0
    if roll_idx == 0:
        events.append(MessageEvent("You feel a wrenching sensation."))
        events += teleport_to_floor(world, hero.id, rng)
    elif roll_idx == 1:
        events.append(MessageEvent("You feel threatened."))
        aggravate(world, rng)
    elif roll_idx == 2:
        # C: make_blinded(BlindedTimeout + rn1(100, 250), TRUE) -- the
        # port's apply_blind SETS the absolute duration
        events += apply_blind(
            world, hero.id, hero.blind + _rn1(rng, 100, 250), talk=True
        )
    elif roll_idx == 3:
        events += take_gold(world)
    elif roll_idx == 4:
        events.append(MessageEvent("These runes were just too much to comprehend."))
        events += apply_confusion(
            world, hero.id, hero.confused + _rn1(rng, 7, 16), talk=False
        )
    elif roll_idx == 5:
        events.append(MessageEvent("The book was coated with contact poison!"))
        gloves = which_armor(world, hero, W_ARMG)
        if gloves is not None:
            ev, _code = worn.erode_obj(
                world, gloves, "gloves", ERODE_CORRODE, EF_GREASE | EF_VERBOSE, rng
            )
            events += ev
        else:
            # C: temp disable in_use; death should not destroy the book
            pres = has_property(world, hero, Prop.POISON_RES)
            strloss = _rn1(rng, 2, 1) if pres else _rn1(rng, 4, 3)
            dmg = roll(rng, 6 if pres else 10)
            events += poison_strdmg(
                world, strloss, dmg, "contact-poisoned spellbook", 0, rng
            )
    elif roll_idx == 6:
        if has_property(world, hero, Prop.ANTIMAGIC):
            events.append(MessageEvent("The book explodes, but you are unharmed!"))
        else:
            events.append(
                MessageEvent("As you read the book, it explodes in your face!")
            )
            dmg = 2 * roll(rng, 10) + 5
            events += apply_damage(
                world, hero.id, dmg, DamageType.MAGIC_MISSILE, "exploding rune"
            )
        return events, True
    else:
        events += rndcurse(world, rng)
    return events, False


def confused_book(
    world: World, book: Item, rng, studying: bool
) -> Tuple[List[Event], bool]:
    """C: confused_book (spell.c 188-207) -- study while confused: a
    `!rn2(3)` chance (and the book is not the Book of the Dead) tears
    the spellbook to pieces (destroyed = TRUE); else the hero reads
    the "next" line (mid-study) or the "first" line over and over.
    Returns (events, destroyed)."""
    events: List[Event] = []
    if _rn2(rng, 3) == 0 and book.otyp != int(ObjType.SPE_BOOK_OF_THE_DEAD):
        events.append(
            MessageEvent(
                "Being confused you have difficulties in controlling your actions."
            )
        )
        events.append(MessageEvent("You accidentally tear the spellbook to pieces."))
        return events, True
    which = "next" if studying else "first"
    events.append(
        MessageEvent(f"You find yourself reading the {which} line over and over again.")
    )
    return events, False


def deadbook_pacify_undead(world: World, mon: Monster) -> List[Event]:
    """C: deadbook_pacify_undead (spell.c 210-226) -- pacify or tame
    one undead monster: the peaceful flag, and the co-aligned close
    monster either tamed (a pet, mtame raised) or made to flee."""
    from .hacklib import distmin, sgn
    from .mondata import is_undead
    from .tame import tamedog

    events: List[Event] = []
    ptr = mon.mdata
    if ptr is None or not is_undead(ptr):
        return events
    hero = world.hero
    if not can_see(world, mon.pos):
        return events
    mon.mpeaceful = True
    if sgn(ptr.maligntyp) == sgn(world.hero_align) and distmin(mon.pos, hero.pos) < 4:
        if mon.mtame:
            if mon.mtame < 20:
                mon.mtame += 1
        else:
            tamedog(world, mon, givemsg=False)
    else:
        # C: monflee(mtmp, 0, FALSE, TRUE) -- mfleetim 0, mflee 1
        from .monmove import monflee

        monflee(mon, 0, False, True)
    return events


def deadbook(world: World, book: Item, rng) -> List[Event]:
    """C: deadbook (spell.c 230-339) -- the Book of the Dead's special
    effects.  Reading it while blind is allowed, so the blind state is
    taken into account.

    The invocation half (241-303: the bell / menorah / candelabrum
    preparation and the mkinvokearea success) is a NAMED SKIP -- the
    port has no u.uhave.bell / .menorah state and no invocation area;
    the hero at an invocation square without the relics gets C's
    "A chill runs down your spine." line.  The raise-dead half (the
    cursed arm 306-323), the blessed pacify walk (324-325) and the
    normal 3-way message ladder (327-336) are live.

    Divergences (documented, not bugs): (a) C 255-258 prints "a faint
    chime..." via You_hear when the bell relic is missing (an
    audible-only line inside the invocation half -- a named skip
    anyway); (b) C 238-240 runs `observe_object(book2)` + sets
    `book2->known = 1` on the ITEM (so "_a_ Book of the Dead" never
    prints); the port's DiscoveryEvent marks the otyp known but does
    NOT set the item's `.known` field -- a cosmetic article divergence
    (the port's objnam reads the otyp knowledge, not the item flag)."""
    from .dig import _on_stairs
    from .makemon import makemon, set_malign
    from .mkmaze import invocation_pos
    from .mkroom import mkundead
    from .monst import MONS, PM_NAMES
    from .types import NO_MINVENT

    events: List[Event] = []
    hero = world.hero
    events.append(MessageEvent("You turn the pages of the Book of the Dead..."))
    # C: makeknown(SPE_BOOK_OF_THE_DEAD) -- the discovery choke point
    if not type_name_known(world, book.otyp):
        process_events(
            world,
            [DiscoveryEvent(otyp=book.otyp, mark_known=True, mark_encountered=True)],
            rng,
        )
    is_stairs, _is_ladder = _on_stairs(world, hero.pos)
    if invocation_pos(world, world.map, hero.pos) and not is_stairs:
        if book.cursed:
            events.append(
                MessageEvent(
                    "The Book seems to be ignoring you!"
                    if is_blind(hero)
                    else "The runes appear scrambled.  You can't read them!"
                )
            )
            return events
        # C: the invocation half (bell / menorah / candelabrum) -- the
        # port has no relic state; the hero without the relics gets the
        # chill line (the bell / menorah arms are named skips).
        events.append(MessageEvent("A chill runs down your spine."))
        events.append(MessageEvent("Vlad's doppelganger is amused."))
        return events
    # when not an invocation situation
    if book.cursed:
        events.append(MessageEvent("You raised the dead!"))
        # first maybe place a dangerous adversary (C 311-317: master
        # lich, else nalfeshnee; peaceful off + set_malign)
        master_lich = MONS[PM_NAMES.index("master lich")]
        nalfeshnee = MONS[PM_NAMES.index("nalfeshnee")]
        if _rn2(rng, 3) == 0:
            mon = makemon(
                world, rng, master_lich, hero.pos, NO_MINVENT, world.map, world.lev
            )
            if mon is None:
                mon = makemon(
                    world, rng, nalfeshnee, hero.pos, NO_MINVENT, world.map, world.lev
                )
            if mon is not None:
                mon.mpeaceful = False
                set_malign(world, mon)
        # C: unturn_dead(&gy.youmonst) -- a NAMED SKIP (the port has no
        # unturn_dead; the hero's undead-turning state is not ported)
        # last place some monsters around you (C 321-323)
        mkundead(world, rng, world.map, world.lev, hero.pos, True, NO_MINVENT)
    elif book.blessed:
        # C 324-325: iter_mons(deadbook_pacify_undead) -- the pacify
        # walk over the live monsters on the hero's level
        for mon in list(world.actors.values()):
            if mon.is_hero or not mon.alive or mon.lev != world.lev:
                continue
            events += deadbook_pacify_undead(world, mon)
    else:
        # C 327-336: the normal 3-way message ladder
        roll_idx = _rn2(rng, 3)
        if roll_idx == 0:
            events.append(MessageEvent("Your ancestors are annoyed with you!"))
        elif roll_idx == 1:
            events.append(MessageEvent("The headstones in the cemetery begin to move!"))
        else:
            events.append(MessageEvent("Oh my!  Your name appears in the book!"))
    return events


def read_book(world: World, monster_id: str, item_id: str, rng) -> List[Event]:
    """C: doread's spellbook half -- the `study_book` / `learn`
    entry (spell.c 467-641 / 355-463; doread 609-611 hands every
    SPBOOK_CLASS object to study_book).

    The read routes by the book's otyp: the Book of the Dead goes to
    ``deadbook``, an untagged book (the port's blank-paper marker) to
    "This spellbook is all blank.", and a real spellbook to
    ``study_book``.  The study adds the book's spell to the hero's
    spell memory (``You.spells``, C: svs.spl_book[]) at KEEN + 1
    (C's incrnknow(i, 1)) and the book is NEVER used up -- C's doread
    returns through study_book before the useup at 636-646.

    The demo collapses (documented, not bugs):

    - one read = one study (C's multi-turn `nomul` occupation, the
      `delay` countdown of C 537-559 / 605-610, and the `nomovemsg`
      resume line are not ported -- there is no book occupation in the
      demo read path yet);
    - the `spestudied` counter's MAX_SPELL_STUDY fade is a named skip
      (no Item.spestudied);
    - the dull-book sleep arm (474-494) collapses to the one-turn
      study (the fall_asleep is a named skip);
    - the novel's tribute arm (512-535) is a named skip (no
      read_tribute / novel-title machinery);
    - the refresh question of C 565-573 stays C's yes-answer --
      re-study, no draw (the spell is already in memory, so a re-read
      is the "knowledge ... restored / keener" arm).

    A monster reader never reaches here: C's getobj prompt is the
    hero's, and the port's front-ends only ask for the hero's pack (a
    direct call gets C's silly_thing refusal, 558-561)."""
    item = world.items.get(item_id)
    if item is None or item.otype != ObjectType.BOOK or item.carrier != monster_id:
        return [MessageEvent("You don't have such a book.")]
    mon = world.actors[monster_id]
    if not mon.is_hero:
        # C: the read_ok getobj callback is the hero's own (read.c
        # 315-325, 558-561) -- a monster is never asked what to read
        return [MessageEvent("That is a silly thing to read.")]
    # C: the Book of the Dead routes to deadbook (spell.c 385-388)
    if item.otyp == int(ObjType.SPE_BOOK_OF_THE_DEAD):
        return deadbook(world, item, rng)
    spell = item.spell_type
    if spell is None:
        # C 506-510: "This spellbook is all blank."  (the port's
        # SpellType carries no blank-paper member -- an untagged book
        # IS the blank one)
        if not type_name_known(world, item.otyp):
            process_events(
                world,
                [DiscoveryEvent(otyp=item.otyp, mark_known=True)],
                rng,
            )
        return [MessageEvent("This spellbook is all blank.")]
    return study_book(world, mon, item, rng)


def study_book(world: World, hero: Monster, book: Item, rng) -> List[Event]:
    """C: study_book (spell.c 467-641) -- the spellbook study's head:
    the dull-book sleep arm, the blank-paper / novel arms, the delay
    ladder, the refresh question, the too-hard lottery and the
    confused arm, then the hand-off to ``learn`` (the port's one-turn
    collapse: C's multi-turn `nomul` occupation is not ported).

    The too-hard gate (582-601): an uncursed, non-Book-of-the-Dead
    book rolls ``rnd(20) > read_ability`` where read_ability is
    ACURR(A_INT) + 4 + u.ulevel / 2 - 2 * oc_level (+2 with lenses);
    a cursed book is always too_hard.  The too-hard arm (605-619) runs
    ``cursed_book`` and a ``!rn2(3)`` crumble-to-dust.  The confused
    arm (620-628) runs ``confused_book``."""
    from .attrib import A_INT, acurr
    from .hacklib import is_confused

    events: List[Event] = []
    # C 474-494: the dull-book sleep arm -- a NAMED SKIP (the port has
    # no fall_asleep / Sleep_resistance state); the one-turn collapse
    # studies straight through.
    # C 496-510: the blank-paper arm (handled by read_book's routing)
    # C 512-535: the novel's tribute arm -- a named skip (read_book
    # routes an untagged book to the blank line)
    # C 537-559: the delay ladder -- the one-turn collapse (no delay)
    # C 561-573: the refresh question -- C's yes-answer (re-study)
    # C 575-603: the too-hard lottery
    confused = is_confused(hero)
    too_hard = False
    if not book.blessed and book.otyp != int(ObjType.SPE_BOOK_OF_THE_DEAD):
        if book.cursed:
            too_hard = True
        else:
            row = object_type(book.otyp)
            # C 582-584: read_ability = ACURR(A_INT) + 4 + u.ulevel/2
            # - 2*oc_level (+2 with lenses; the port has no lenses)
            read_ability = acurr(hero, A_INT) + 4 + you(hero).ulevel // 2 - 2 * row.oc2
            # C 598-601: its up to random luck now -- rnd(20) > read_ability
            if roll(rng, 20) > read_ability:
                too_hard = True
    if too_hard:
        # C 605-619: the too-hard arm -- cursed_book + the crumble lottery
        cb_events, gone = cursed_book(world, book, rng)
        events += cb_events
        if gone or _rn2(rng, 3) == 0:
            if not gone:
                events.append(MessageEvent("The spellbook crumbles to dust!"))
            useup(world, hero.id, book)
        return events
    if confused:
        # C 620-628: the confused arm
        cb_events, gone = confused_book(world, book, rng, studying=False)
        events += cb_events
        if gone:
            useup(world, hero.id, book)
        return events
    # C 630-633: the study begins
    events.append(MessageEvent("You begin to memorize the runes."))
    # the hand-off to learn() (C 636-640: set_occupation(learn, ...))
    events += learn(world, hero, book, rng)
    return events


def learn(world: World, hero: Monster, book: Item, rng) -> List[Event]:
    """C: learn (spell.c 355-463) -- the study's work half: the
    unconditional "you're studying" exercise (383), the spell-memory
    scan (393-395), the already-memorised refresh arm (399-413: the
    "knowledge ... keener / restored" line + incrnknow + a SECOND
    exercise, C 412), the new-spell arm (414-436: the slot is filled at
    KEEN + 1 and the learn / add line prints), the makeknown discovery
    (438-448) and the cursed-book tail (450-457).

    Draw budget: the C-383 exercise is UNCONDITIONAL (one exercise draw
    on every study); the refresh arm adds C 412's second one, the
    new-spell arm adds none (C's 383 is the only one there).  So a
    refresh study draws exercise twice, a new spell once.

    The `spestudied` MAX_SPELL_STUDY fade (401-406 / 418-424) and the
    `check_unpaid` tail (458-459) are named skips (no Item.spestudied /
    no shop billing on a study)."""
    from .attrib import A_WIS, exercise
    from .spells import KEEN

    events: List[Event] = []
    spell = book.spell_type
    assert spell is not None  # read_book routes the untagged books away
    # C 383: exercise(A_WIS, TRUE) -- "you're studying" -- UNCONDITIONAL,
    # before the memory scan's branch: the refresh arm below draws a
    # SECOND exercise (C 412), the new-spell arm none.  (C routes the
    # Book of the Dead away at 385-388 before this point; the port's
    # read_book does the same, so this is the normal-book study draw.)
    exercise(world, A_WIS, True, rng)  # C 383: you're studying
    otyp = book.otyp
    # C: the splname -- the quoted book name (the port's _book_name)
    splname = _book_name(book)
    mem = you(hero).spells
    # C's spell-memory scan (393-395): the first slot with the spell
    # already, else the first free one
    idx: Optional[int] = None
    found = False
    for i, entry in enumerate(mem):
        if entry is not None and entry.sp_otyp == otyp:
            idx = i
            found = True
            break
        if entry is None and idx is None:
            idx = i
    if idx is None or idx >= MAXSPELL:
        # C: impossible("Too many spells memorized!") -- unreachable
        # while MAXSPELL == len(You.spells) (the port's own tripwire)
        return [MessageEvent("You have too many spells memorized!")]
    if found:
        # C 399-413: already memorized -- the refresh arm.  The
        # "keener / restored" line reads the know-state (C's spellknow)
        know = mem[idx]
        assert know is not None
        # C: spellknow(i) ? "keener" : "restored" -- the raw count's truthiness
        was_fresh = know.known > 0
        know.known = KEEN + 1  # C: incrnknow(i, 1)
        events.append(
            MessageEvent(
                f"Your knowledge of {splname} is "
                f"{'keener' if was_fresh else 'restored'}."
            )
        )
        exercise(world, A_WIS, True, rng)  # C 412: extra study
    else:
        # C 425-436: a NEW spell joins the repertoire
        row = object_type(otyp)
        mem[idx] = SpellMem(sp_id=spell, sp_lev=row.oc2, sp_otyp=otyp, known=KEEN + 1)
        # C 430-435: the first is always 'a' -- no letter mentioned
        letter = chr(ord("a") + idx) if idx > 0 else ""
        events.append(
            MessageEvent(
                f"You learn {splname}."
                if idx == 0
                else f"You add {splname} to your repertoire, as '{letter}'."
            )
        )
    # C 438-448: makeknown((int) booktype) -- the discovery choke point
    if not type_name_known(world, otyp):
        process_events(
            world,
            [DiscoveryEvent(otyp=otyp, mark_known=True, mark_encountered=True)],
            rng,
        )
    # C 450-457: the cursed-book tail -- a demon cursed it; the
    # cursed_book hazard may run (the too-hard arm already ran it for a
    # cursed book, so this is the edge where a cursed book survived the
    # study; the port keeps C's structure)
    if book.cursed:
        cb_events, destroyed = cursed_book(world, book, rng)
        events += cb_events
        if destroyed:
            useup(world, hero.id, book)
    return events


def spell_name(st: SpellType) -> str:
    """The spell's name as the learn lines spell it (magic missile)."""
    return st.name.lower().replace("_", " ")


def spell_level(st: SpellType) -> int:
    """C: objects[booktype].oc_level -- the book row's spell level
    (the SPELL() macro's `level` slot, objects_defs._spell's oc2)."""
    from .spells import SPELL_LEVELS  # local import: spells imports this module

    return SPELL_LEVELS.get(st, 1)


def seffects(
    world: World, mon: Monster, item: Item, rng, coord=None, answer=None
) -> Tuple[List[Event], bool]:
    """C: seffects (read.c 2194-2292) -- the dispatch table.  Returns
    ``(events, used_up)``: C's return value is 1 when the effect used
    the scroll up itself (``*sobjp == 0``: the scroll of fire and
    identify consume it before the effect, and the gold / food
    failure arms through strange_feeling), 0 when the caller
    (doread) should consume it.  C's exercise(A_WIS, TRUE) head
    (2200-2201, "just for trying") is the module's standing
    PLAN-EXPERIENCE no-op, and C's post-switch update_inventory()
    (2289-2290) is the renderer's every-frame redraw.

    The spellbook otypes (SPE_* in C's switch) never reach here --
    doread hands SPBOOK_CLASS objects to study_book (609-611) first;
    the scroll-only arms of the port's ladder are the whole table
    (the scrolls' C seffect_* halves are the `_seffect_*` functions)."""
    st = item.scroll_type
    if st is ScrollType.BLANK_PAPER:
        # C: seeffect_blank_paper (2223-2225); doread prints no line
        # and does no useup for it (613-614)
        return _seffect_blank_paper(world, mon), False
    if st is ScrollType.ENCHANT_WEAPON:
        return _seffect_enchant_weapon(world, mon, item, rng), False
    if st is ScrollType.ENCHANT_ARMOR:
        return _seffect_enchant_armor(world, mon, item, rng), False
    if st is ScrollType.DESTROY_ARMOR:
        return _seffect_destroy_armor(world, mon, item, rng), False
    if st is ScrollType.REMOVE_CURSE:
        return _seffect_remove_curse(world, mon, item, rng), False
    if st is ScrollType.CONFUSE_MONSTER:
        return _seffect_confuse_monster(world, mon, item, rng), False
    if st is ScrollType.SCARE_MONSTER:
        return _seffect_scare_monster(world, mon, item), False
    if st is ScrollType.TELEPORTATION:
        return _seffect_teleportation(world, mon, item, rng, coord), False
    if st is ScrollType.LIGHT:
        return _seffect_light(world, mon, item, rng), False
    if st is ScrollType.CREATE_MONSTER:
        return _seffect_create_monster(world, mon, item, rng), False
    if st is ScrollType.FIRE:
        # C: seffect_fire consumes the scroll ITSELF (read.c 1866,
        # before the effect), so the caller's useup is skipped.
        # The effect is an effect-yielding producer (PLAN-EXPLODE-PURE):
        # the entry point DRIVES it -- the applied stream rides the
        # read's events, exactly like C's seffects() applying inline.
        _value, fire_events = run_effects(
            world, _seffect_fire(world, mon, item, rng, coord), rng
        )
        return fire_events, True
    if st is ScrollType.EARTH:
        return _seffect_earth(world, mon, item, rng), False
    if st is ScrollType.PUNISHMENT:
        return _seffect_punishment(world, mon, item, rng), False
    if st is ScrollType.CHARGING:
        return _seffect_charging(world, mon, item, rng), False
    if st is ScrollType.TAMING:
        # C: seffect_taming (read.c 1680-1720) -> core.tame (the
        # scroll-of-taming / charm-monster half of C's tamedog)
        from .tame import seffect_taming

        return seffect_taming(world, mon, item, rng), False
    if st is ScrollType.IDENTIFY:
        # C: seffect_identify uses the scroll up ITSELF (read.c 2071),
        # so the caller's useup is skipped (the FIRE precedent).
        return _seffect_identify(world, mon, item, rng), True
    if st is ScrollType.GOLD_DETECTION:
        # C: on the failure arm seffect_gold_detection's
        # strange_feeling uses the scroll up (read.c 2043), so the
        # caller's useup is skipped then (the FIRE / identify
        # precedent); the success arm lets doread consume it.
        ev, detected = _seffect_gold_detection(world, mon, item, rng)
        # C's `*sobjp = 0` (2043): the failure arm (detected == 1,
        # nothing found) used the scroll up through strange_feeling
        return ev, bool(detected)
    if st is ScrollType.FOOD_DETECTION:
        # C: seffect_food_detection (read.c 2046-2053) -- the same
        # *sobjp = 0 discipline as the gold scroll (2052)
        ev, detected = _seffect_food_detection(world, mon, item)
        return ev, bool(detected)
    if st is ScrollType.MAGIC_MAPPING:
        # C: seffect_magic_mapping (read.c 2102-2154) -- the map overlay
        # (core.detect.do_mapping, Wave 126).  C's seffects leaves the
        # scroll alive, so the caller's useup consumes it as usual.
        return _seffect_magic_mapping(world, mon, item, rng), False
    if st is ScrollType.GENOCIDE:
        # C: seffect_genocide (read.c 1722-1739) + do_genocide's core
        # (read.c 2827-3017) / do_class_genocide (2639-2821); ``answer``
        # is the getlin line the front-end asked for (None keeps the
        # decision-5 collapse).  C's seffects leaves the scroll alive,
        # so the caller's useup below consumes it as usual.
        return _seffect_genocide(world, mon, item, rng, answer), False
    if st is ScrollType.AMNESIA:
        # C: seffect_amnesia (read.c 1830-1848) -- the forget walk
        # plus the Maud ladder
        return _seffect_amnesia(world, mon, item, rng), False
    if st is ScrollType.STINKING_CLOUD:
        # C: seffect_stinking_cloud (read.c 1991-2003) +
        # do_stinking_cloud (3083-3106) + core.region's gas cloud
        # (Wave 131); the getpos prompt is the hero's own square
        # when no coord answer rides in.  C's seffects leaves the
        # scroll alive, so the caller's useup below consumes it.
        return _seffect_stinking_cloud(world, mon, item, rng, coord), False
    # C 2283-2284: the default arm's impossible() -- the port raises
    # (the ledger rows above carry each STUB arm's C span)
    raise NotImplementedError(
        "the scroll of "
        f"{st.name.lower().replace('_', ' ') if st is not None else item.name} "
        "is not ported yet (C: src/read.c seffects())"
    )


def doread(
    world: World,
    monster_id: str,
    item_id: str,
    rng,
    coord=None,
    answer: Optional[str] = None,
) -> List[Event]:
    """C: doread (src/read.c 330-648) -- the #read command's entry
    point: the getobj result, ``pickup_prev = 0`` (363, before any
    effect), the 609-611 scroll-vs-book route, the
    "As you read the scroll, it disappears." line and its
    ``nodisappear`` exceptions (618-619), then seffects() and the
    caller's useup (636-645).

    ``coord`` is C's getpos answer for the three coordinate-prompting
    scrolls (the blessed scroll of fire, the stinking cloud and the
    controlled teleport): the front-end asked after getobj chose the
    scroll (``scroll_coord_prompt`` / ``teleport.scrolltele_prompt``)
    and passes the ``GetposResult`` down; None keeps each effect's
    documented collapse to the hero's own square.

    ``answer`` is C's getlin answer for a genocide scroll (the class
    prompt for a blessed read, the species prompt otherwise): the
    front-end asked after getobj chose the scroll
    (``scrolls.genocide_prompt``) and passes the typed line down;
    None keeps the decision-5 collapse (the band-scan pick / the
    cursed ``rndmonst`` free pass).

    The pre-seffects arms of C's doread -- the fortune cookie, the
    shirt / apron / Hawaiian shirt, the dunce cap, the credit card,
    the grease can, the magic marker, coins, the Orb of Fate, the
    candy bar and the Blind gate (365-577) -- are named skips (the
    port's read dispatch only ever serves scrolls and spellbooks);
    the text tables those arms print are ported (88-312, above).
    The confused / hallucination screw-up lines (628-634) and the
    learnscroll / trycall disclosure (636-642) stay named skips
    (scroll-discovery).  The scroll is consumed except
    SCR_BLANK_PAPER (C: doread skips useup for it, and prints no
    line) and except a spellbook, which never goes through here at
    all: C's doread hands the SPBOOK_CLASS object to study_book
    (609-611) before seffects, so a carried book routes to
    `read_book` (the port's read dispatch; C's read_ok getobj
    callback offers both classes, 315-325).  Returns the events
    (the "you read the scroll" line, the effect's message lines,
    and any status / teleport events the effect produces).
    """
    item = _find_scroll(world, monster_id, item_id)
    if item is None:
        # C: doread's SPBOOK_CLASS arm (read.c 609-611) -- the demo
        # front-ends route a carried book here with the same command
        # (read_ok offers scrolls AND spellbooks, 315-325)
        book = world.items.get(item_id)
        if book is not None and book.otype == ObjectType.BOOK:
            book.pickup_prev = False  # C read.c 363 (before the book arm)
            return read_book(world, monster_id, item_id, rng)
        return [MessageEvent("You don't have such a scroll.")]
    st = item.scroll_type
    if st is None:
        return [MessageEvent("You have nothing to read.")]
    # C read.c 363: scroll->pickup_prev = 0 -- read, so no longer
    # "just picked up" (set right after getobj, before any effect)
    item.pickup_prev = False

    actor = world.actors[monster_id]
    if st is ScrollType.BLANK_PAPER:
        # C: no "you read the scroll" line, no useup (613: the line
        # and the useup are both inside the `otyp != SCR_BLANK_PAPER`
        # half; seffect_blank_paper itself returns the feedback)
        effect_events, _used_up = seffects(world, actor, item, rng, coord)
        return effect_events

    # C: the "you read the scroll" line, suppressed (nodisappear) for
    # the effects that describe the scroll's fate (read.c 618-619):
    # the scroll of fire ALWAYS, and a cursed remove curse
    nodisappear = st is ScrollType.FIRE or (
        st is ScrollType.REMOVE_CURSE and item.cursed
    )
    events: List[Event] = [
        MessageEvent(
            "You read the scroll."
            if nodisappear
            else "As you read the scroll, it disappears."
        )
    ]
    effect_events, used_up = seffects(world, actor, item, rng, coord, answer)
    events += effect_events
    if not used_up:
        useup(world, monster_id, item)  # C: useup(otmp), 636-645
    return events


# The C name is the entry point; read_scroll keeps its name as the
# Python alias (the existing pins).
read_scroll = doread
