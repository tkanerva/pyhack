#!/usr/bin/env python3
"""List the port's deferred branches: the ``SKIP:`` markers.

ARCHITECTURE.md's "The skip ledger" section defines the marker::

    SKIP: <c file> <span> — needs <machinery> — <what is deferred>

It is written as a comment beside the deferred branch, or as a line in
the module / function docstring when the branch has no code site of
its own.  This tool is the mechanical-retrieval half: it collects every
marker in the tree, parses it, and prints the rows (or, with
``--check``, fails on a malformed one).

Why it exists: a ``named skip`` written in prose is found only by
somebody who remembers to look.  A marker is greppable, table-able,
and -- with ``--by-need`` -- answers "what lands the day <machinery>
lands?" in one command.  The rule that keeps it honest: **when the
machinery a marker names lands in a wave, that marker is the wave's
work** (the branch is closed and the marker deleted in that commit).

Usage::

    python tools/list_skips.py                # the table, one row per marker
    python tools/list_skips.py --by-need      # grouped by the machinery
    python tools/list_skips.py --need poly    # only the markers waiting on poly
    python tools/list_skips.py --check        # exit 1 on a malformed marker
    python tools/list_skips.py --retired      # rows whose machinery HAS landed
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

# The directories the ledger lives in.  tests/ is excluded on purpose: a
# test that quotes a marker must not become one.
SCAN_DIRS = ("core", "ui")
SCAN_FILES = ("main.py",)

# The marker grammar.  The separators accept the em dash the convention
# uses as well as the ASCII " -- " a plain-text editor produces, and the
# span is "N" or "N-M".
SEP = r"(?:\u2014|--|-)"
MARKER_RE = re.compile(
    r"SKIP:\s*(?P<cfile>[A-Za-z0-9_]+\.c)\s+"
    r"(?P<span>[0-9]+(?:\s*[-\u2013]\s*[0-9]+)?)"
    r"\s*" + SEP + r"\s*needs\s+(?P<need>[A-Za-z0-9_][A-Za-z0-9_.+-]*)"
    r"\s*" + SEP + r"\s*(?P<note>\S.*)$"
)

# Any line that LOOKS like a marker, for the --check complaint: a line
# STARTING with the token (after an optional comment marker) but not
# the grammar is a malformed marker, not prose.  A sentence that merely
# mentions the word is not one.
MAYBE_RE = re.compile(r"^\s*(?:#\s*)?SKIP:")


# The oracle: which ledger `needs` tokens name machinery that has LANDED
# in the tree (SKIP_AUDIT §3's "needs has no oracle" note -- Wave 118).
# A retired token's rows are the FEATURE-WAVE candidates: the ledger's own
# rule (ARCHITECTURE.md, "The skip ledger") says such a marker is "a live
# divergence, not a plan", so its branch is due to close.
#
# The map is deliberately CONSERVATIVE and HAND-CURATED: only whole
# systems with a real home go in, never a token that merely resembles a
# module name (a token that merely names a field, a data row or a
# sub-arm of a landed system is NOT retired here -- the oracle errs
# toward false negatives).  Adding a landing wave's entries is part of
# that wave's work, like deleting the markers it closed; the drift
# tripwires are tests/test_skip_markers.py, which pins the token set,
# the row count and this map's keys against the ledger.
#
# Every entry was checked against the tree (Wave 118).  Wave 142's
# CHECK (the HANDOFF §5 item 0's own verify gate -- grep `needs poly`
# after closing the dogmove vampshifter rows) found the plan's premise
# WRONG: the dogmove rows were NOT the last `poly` rows -- FOURTEEN
# `poly` rows are still live (mthrowu's ucatchgem x2, monmove's
# poly_when_stoned, stairs' restore_cham, rules' vamp_stone, traps'
# poly_when_stoned, throw x3, mhitm x6) and EIGHT `polymorph` rows
# (kick x2, scrolls x5, mhitu, uhitm), and they wait for machinery
# that is NOT the polymorph system itself: the per-monster `cham`
# field (restore_cham / vamp_stone / the vampirshifter rows), the
# stone-missile / passes-rocks terms, the hero-catch machinery, the
# gremlin-form lightdamage pair.  So NEITHER token enters the map yet
# (the oracle errs toward false negatives); each enters when ITS LAST
# row closes.  Checked and REJECTED on purpose -- they read like a
# module name, but the rows wait for a half that is NOT in the tree:
# `alignment` (core/types.py:
# "there is no alignment system"; hero_align is the constant A_NEUTRAL),
# `prop-system` (core/props.py is only the QUERY half -- worn_properties
# / has_property; the worn.py rows wait for the u.uprops[] WRITE half),
# `beliefs` (only the cursed-item bookkeeping half exists), `tame` (no
# row uses the token -- the ledger spells it `pet` / `pets`).
LANDED_SYSTEMS: Dict[str, str] = {
    # the blindfold slot (PLAN-EQUIPMENT phase B wave B2: Blindf_on /
    # Blindf_off over the W_TOOL eyewear slot + the apply.c 4244-4258
    # toggle arm -- the LAST blindfold row closed)
    "blindfold": "core/worn.py (Blindf_on / Blindf_off) + core/apply.py (the eyewear toggle arm)",
    # the object transform family (PLAN-ITEMS phase H wave H2b: the
    # zap.c 1489-2126 transform family landed as core/transforms.py --
    # obj_shudders / polyuse / create_polymon / do_osshock /
    # obj_unpolyable / poly_obj / stone_to_flesh_obj -- so the LAST
    # `polyself` row closed)
    "polyself": "core/transforms.py (obj_shudders / polyuse / create_polymon / do_osshock / obj_unpolyable / poly_obj / stone_to_flesh_obj) + core/zap.py (the bhito / bhitpile arms)",
    # the revival family (PLAN-ITEMS phase H wave H2c: the zap.c
    # 611-1249 revival + probe family landed as core/revive.py --
    # probe_objchain / probe_monster / get_obj_location /
    # get_mon_location / montraits / get_container_location /
    # zombie_can_dig / revive / revive_egg / unturn_dead /
    # unturn_you + corpse_revive_type -- so the LAST `revival` row
    # closed)
    "revival": "core/revive.py (probe_objchain / probe_monster / get_obj_location / get_mon_location / montraits / get_container_location / zombie_can_dig / revive / revive_egg / unturn_dead / unturn_you) + core/zap.py (the bhitm / bhito / zapyourself arms) + core/mkobj.py (corpse_revive_type)",
    # the shop
    "shop": "core/shk.py (the shopkeeper, phases 4a-4d)",
    "shop-billing": "core/shk.py (add_one_tobill / sub_one_frombill / do_pay / paybill)",
    "shop-resident": "core/shk.py (Eshk: room / door / name / purse)",
    "shopkeeper-catch": "core/shk.py (hot_pursuit / angry_shk_exists / rob_shop)",
    # the pet
    "pet": "core/dogmove.py + core/tame.py (dog_move / dog_goal / tamedog)",
    "pets": "core/dogmove.py + core/tame.py (the pet system)",
    "edog": "core/types.py Monster.edog (the Edog extra) + core/tame.py initedog",
    # the level transition
    "level-system": "core/stairs.py (goto_level / go_stairs / world.levels)",
    # the map layers
    "vision": "core/vision.py",
    "display": "core/display.py",
    "potionbreathe": "core/potions.py (the vapour switch, potion.c 1932-2118, Wave 284)",
    # containers (the contents model + #loot)
    "containers": "core/types.py Item.contents + core/pickup.py (use_container / doloot)",
    # the engraving model (Wave 222 added the wipe: wipe_engr_at /
    # wipeout_text, engrave.c 272-291 / 121-184, driven by
    # zap.mon_spell_hits_spot; PLAN-ITEMS phase F wave F2 added the
    # player-facing half -- doengrave / the engrave occupation / the
    # ctx helpers -- so the token's LAST 3 rows closed and it left
    # KNOWN_NEED_TOKENS in the same commit)
    "engrave": "core/engrave.py (engr_at / make_engr_at / del_engr_at / wipe_engr_at / doengrave)",
    # PLAN-ITEMS phase D: percent_success / skill_based_spellbook_id /
    # spell_hit_bonus landed -- the last `spell-skill` rows closed
    "spell-skill": "core/spells.py (percent_success / spell_skilltype) + core/zap.py (spell_hit_bonus)",
    # PLAN-ITEMS phase D2 (the aimed spells): spell_aim_step /
    # can_center_spell_location / display_spell_target_positions /
    # throwspell / tport_spell landed -- the last `spell-targeting`
    # row (spell.c 1606-1757) closed
    "spell-targeting": "core/spells.py (spell_aim_step / can_center_spell_location / display_spell_target_positions / throwspell / tport_spell) + core/throw.py (walk_path)",
    # the magic marker's write ladder (PLAN-ITEMS phase G: the last
    # `write-command` rows closed -- core/write.py's dowrite)
    "write-command": "core/write.py (cost / write_ok / dowrite / new_book_description)",
    # the occupation generators
    "occupation": "core/occupation.py",
    # experience & leveling
    "experience": "core/experience.py",
    "attrib-exercise": "core/attrib.py (adjattrib / exercise -- the phase-A potion tails closed the last rows)",
    # tracking
    "track": "core/track.py (Monster.mtrack + the writers/readers)",
    # the anger bookkeeping (Wave 144: the LAST `anger` / `setmangry`
    # rows closed -- the kick / monster-throw / tame / trap / gas-cloud
    # sites now call monmove.setmangry)
    "anger": "core/monmove.py (setmangry / peacefuls_respond / monflee)",
    "setmangry": "core/monmove.py (setmangry / peacefuls_respond / monflee)",
    # the growth tables (Wave 145: the machinery LANDED -- mondata's
    # grownups[] + little_to_big / big_to_little, the m_consume_obj
    # mlevelgain arm and grow_up's royal-jelly arm are live.  The token
    # STAYS in KNOWN_NEED_TOKENS: ONE row still carries it -- dog.c
    # 1029-1033, the jelly's grow-half in dogfood(), kept as a NAMED
    # DIVERGENCE (C's dogfood() has no grow call -- the grow rides the
    # dog_eat consume delegate instead).  When that row closes the
    # token retires (the same-commit rule).)
    "growth_tables": "core/mondata.py (GROWNUPS / little_to_big / big_to_little) + core/makemon.py (grow_up)",
    # the stairway half of the des layer (Wave 153: the two
    # `sp_lev.c 4157-4230 -- needs create-stairway` rows closed when
    # l_create_stairway landed as core.des.stair / des.ladder, so the
    # token left KNOWN_NEED_TOKENS in the same commit)
    "create-stairway": "core/des.py (l_create_stairway: stair / ladder / good_stair_loc)",
    # (NO `poly` / `polymorph` key -- Wave 142's verified finding: see
    # the note above the map; the tokens enter when their LAST row
    # closes.)
    # the maze walkers (Wave 184: PLAN-SPLEV phase 9 -- the four
    # `sp_lev.c 5779-5879 -- needs mazewalk` rows closed when
    # lspo_mazewalk landed as core.des.mazewalk + core.mkmaze's
    # walkfrom / fill_empty_maze, so the token left
    # KNOWN_NEED_TOKENS in the same commit)
    "mazewalk": "core/mkmaze.py (walkfrom / maze1xy / fill_empty_maze) + core/des.py (lspo_mazewalk)",
    # the scoreboard (Wave 197: the medusa level's leaderboard statues --
    # fixup_special mkmaze.c 649-685 -- landed as core.topten (classmon /
    # get_rnd_toptenentry / tt_oname + World.toptens) + mkobj.mk_tt_object,
    # so the token left KNOWN_NEED_TOKENS in the same commit)
    "leaderboard": "core/topten.py (classmon / get_rnd_toptenentry / tt_oname) + World.toptens + core/mkobj.py (mk_tt_object)",
    # monster spellcasting (Wave 198: core/mcastu.py -- the six
    # functions mcastu.c's callers needed, the mhitu AT_MAGC arm and
    # the `mcastu.c 1006 -- needs mcastu` row's buzzmu call; the
    # token left KNOWN_NEED_TOKENS in the same commit)
    "mcastu": "core/mcastu.py (choose_monster_spell / castmu / mcast_spell / buzzmu) + core/mhitu.py (the AT_MAGC arm)",
    # the attribute system (Wave 205: core/attrib.py -- the attrib.c port --
    # closed the two last `attrib` rows, mcastu's mcast_weaken_you
    # losestr and touch_of_death's drain, so the token left
    # KNOWN_NEED_TOKENS in the same commit)
    "attrib": "core/attrib.py (adjattrib / acurr / exercise / exerchk / losestr / setuhpmax / adjuhploss)",
    # the exercise call sites (Wave 206 + 207: the kick / lock / ball /
    # throw / zap / steed calls wired): the LAST `exercise` rows --
    # kick.py's dokick.c arms -- closed, so the token left
    # KNOWN_NEED_TOKENS in the same commit
    "exercise": "core/attrib.py (exercise / exerper / exerchk) + the kick / lock / ball / throw / zap / steed call sites",
    # the coordinate prompt (Wave 211 the getpos.c data model + loop,
    # Wave 216 the COORD question, Wave 217 the scroll pre-ask wiring):
    # the five last `getpos` rows -- the fire / stinking-cloud /
    # teleport-scroll getpos prompts -- closed when scroll_coord_prompt /
    # scrolltele_prompt + ui.prompts.COORD went live; the sixth
    # (level_tele's text prompt) is re-tokenised `getlin`.  The token
    # therefore left KNOWN_NEED_TOKENS in the same commit
    "getpos": "core/getpos.py (getpos_begin / getpos_key) + ui/prompts.py (COORD) + core/scrolls.py (scroll_coord_prompt) + core/teleport.py (scrolltele_prompt)",
    # the aggravation spell (Wave 219: core.mcastu.aggravate -- the
    # wizard.c 493-511 port + the MCAST_AGGRAVATION arm): the LAST
    # `aggravate` row closed, so the token left KNOWN_NEED_TOKENS in
    # the same commit
    "aggravate": "core/mcastu.py (aggravate) + the MCAST_AGGRAVATION arm",
    # the summon-nasties spell (Wave 220: core.mcastu's NASTIES table
    # + pick_nasty + nasty + the MCAST_SUMMON_MONS arm): the LAST
    # `summoning` row closed, so the token left KNOWN_NEED_TOKENS in
    # the same commit
    "summoning": "core/mcastu.py (pick_nasty / nasty) + the MCAST_SUMMON_MONS arm",
    # flashburn (Wave 222: zap.flashburn, zap.c 3074-3094 -- the
    # light-induced blindness, the resists_blnd reduction + the blind
    # StatusEvent intent; the artifact sparkle arm stays a named
    # `artifact` row).  The LAST `flashburn` rows closed (mcastu.c 596
    # and zap.c 5002-5003), so the token left KNOWN_NEED_TOKENS in
    # the same commit
    "flashburn": "core/zap.py (flashburn) + core/mcastu.py (the lightning arm)",
    # the tin opener (PLAN-APPLY phase D: eat.c 3102's use_tin_opener +
    # start_tin's reqtime ladder, routed through doapply 4365-4367; the
    # opentin / consume_tin occupation is the `tin-occupation` row)
    "tin-can-opener": "core/apply.py (use_tin_opener / start_tin)",
    # the monster speed / invisibility state's last rows (Wave 227:
    # `mcalcmove`'s MSLOW / MFAST arms went live -- mon.c 1138-1146 --
    # and the two muse.c searches_for_item arms, the WAN_MAKE_INVISIBLE
    # / POT_INVISIBILITY / WAN_SPEED_MONSTER / POT_SPEED rows, closed
    # with them).  Both tokens left KNOWN_NEED_TOKENS in the same
    # commit; `invisibility` still has live rows (the hero-Invis ones).
    "mspeed": "core/worn.py (mon_adjust_speed) + core/monmove.py (mcalcmove's MSLOW / MFAST arms)",
    "minvis+mspeed": "core/monmove.py (searches_for_item's invisibility / speed arms) + core/worn.py (mon_set_minvis / mon_adjust_speed)",
    # the steed system (Wave 202 core/steed.py; Wave 281 closed the last
    # `steed` rows: the gallop arm mon.c 1148-1153, the poly-trap
    # verbbuf trap.c 2462-2479, gold_detect's steedgold detect.c
    # 351-400; the rest re-tokenised -- dogmove's forced domonnoise to
    # setvoice, throw's dz>0 potionhit to potions, start/end_engulf's
    # display halves to display, the VIASITTING half to the new `sit`)
    "steed": "core/steed.py (mount_steed / doride / kick_steed / dismount_steed) + core/monmove.py (the gallop arm) + core/traps.py (the poly-trap verbbuf) + core/detect.py (gold_detect's steedgold)",
    # the hero-position memory (Wave 233: Monster.mux / Monster.muy +
    # core.monmove.set_apparxy + the should_see test; Wave 235: the
    # mthrowu URETREATING roll with You.ux0 / uy0).  The LAST
    # `hero-position-memory` row closed, so the token left
    # KNOWN_NEED_TOKENS in the same commit.
    "hero-position-memory": "core/types.py (Monster.mux / muy, You.ux0 / uy0) + core/monmove.py (set_apparxy / _should_see / _appr_computation) + core/mthrowu.py (_uretreating)",
    # the role system's read sites (Wave 228: the last `roles` rows --
    # the Cleric bknown writes (invent.count_buc / tally_bucx /
    # allow_category, the inventory's own `bknown` write), shk.get_cost's
    # DUNCE_CAP / tourist-shirt / shirtless x4/3, fixup_special's
    # quest-cleric graveyard flag, the x- quest-proto substitution and
    # tut-1's u.role read -- closed, so the token left
    # KNOWN_NEED_TOKENS in the same commit.  The `roles+justpicked` pair
    # was RE-TOKENISED to the standing `justpicked` token (the Cleric
    # half landed, C's pickup_prev counter is still open) and left
    # KNOWN_NEED_TOKENS with no map entry: that machinery did not land.)
    "roles": "core/role.py (ROLES / role_if) + the read sites (invent.count_buc / tally_bucx / allow_category, shk.get_cost, splev.fixup_special, dungeon._fixup_level_locations, levels.tut1)",
    # the charisma ladder (Wave 228: shk.get_cost's ACURR(A_CHA) mult /
    # div ladder -- the token's LAST row closed when the attribute
    # system's acurr (Wave 205) gave it a reader)
    "charisma": "core/attrib.py (acurr) + core.rules.current_ability + core.shk.get_cost",
    # the just-picked state (Wave 229: Item.pickup_prev -- the 4 remaining
    # rows closed: tally_BUCX's jcp count (invent.c 3642-3643) and
    # allow_category's 'P' filter (pickup.c 588-589); so the token left
    # KNOWN_NEED_TOKENS in the same commit)
    "justpicked": "core/types.py Item.pickup_prev + core.invent (addinv / freeinv / merged / tally_bucx / allow_category / this_type_only / dotypeinv) + core.pickup (reset_justpicked / count_justpicked / find_justpicked) + core.mkobj.splitobj + core.scrolls.read_scroll",
    # the movement multiplier (Wave 230: World.multi / multi_reason /
    # nomovemsg -- C's gm.multi / gm.multi_reason / gn.nomovemsg): the
    # last `movement-multipliers` row (the ball drag's nomul(-2)), the
    # five `multi` rows (mhitu's breamu / spitmu nomul(0) notes -- the
    # callee's nomul_zero was already live -- and allmain.c 684-685's
    # reached_full interrupt_multi) and the `multi-turn-stun` row
    # (priest.c 531-535's frightened-to-death nomul(-3)) closed, so all
    # three tokens left KNOWN_NEED_TOKENS in the same commit.
    "movement-multipliers": "core/hack.py (nomul / unmul / nomul_zero) + core/types.py World.multi + core.step.py (the allmain.c 381-388 countdown and the multi == 0 action gate) + core.ball/core.step (drag_ball's nomul(-2))",
    "multi": "core/hack.py (nomul / nomul_zero / unmul) + World.multi / multi_reason / nomovemsg + core.step.py (the countdown) + core.mcastu.py (_mcast_paralyze's nomul(-dmg))",
    "multi-turn-stun": "core/hack.py (nomul) + core.priest.py (the untended ghost's nomul(-3) + nomovemsg) + core.step.py (the countdown)",
    # the crystal-ball gazing delay (Wave 231: use_crystal_ball's
    # nomul(-rnd(charged ? 10 : 2)) + the Hallucination arm's
    # nomul(-rnd(charged ? 4 : 2)), with C's multi_reason and the
    # silent nomovemsg): the LAST `multi-turn` row closed, so the token
    # left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the same
    # commit.
    "multi-turn": "core/detect.py (use_crystal_ball: the gazing delay's nomul / multi_reason / nomovemsg)",
    # the hero's raw-damage entry (Wave 250: core/mhitu.py's mdamageu
    # -- the apply_damage shape with the swallower as the source; the
    # LAST `mdamageu` row closed, so the token left KNOWN_NEED_TOKENS
    # and entered LANDED_SYSTEMS in the same commit).
    "mdamageu": "core/mhitu.py (mdamageu: the hero's raw-damage entry, the apply_damage shape)",
    # the swallow system (Wave 257: the swallowed-hero interactions --
    # the gulpmm mswallower window + the surface maw arm closed the
    # `swallow` token's LAST TWO rows, so the token left
    # KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the same commit)
    "swallow": "core/mhitu.py (gulpmu / gulpum / expels) + core/monst.py (set_ustuck / unstuck) + the swallowed-hero arms (throw.py's surface maw arm, mhitm.py's gulpmm mswallower window, uhitm.py's engulf arms)",
    # the meal-counter end (Wave 259: mdisplacem's C 215
    # finish_meating call closed the `meateating` token's LAST row --
    # the token left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in
    # the same commit; the meal machinery itself landed in Wave 258:
    # core/dogmove.py's finish_meating + core/step.py's meal tick)
    "meateating": "core/dogmove.py (finish_meating) + core/step.py (the meal tick) + core/mhitm.py (mdisplacem's finish_meating call)",
    # the poison coat (Wave 261: the throwing wave -- the LAST
    # `opoisoned` rows closed: dogmove.dogfood's 1006 head, monmove
    # meatmetal's 1485 skip gate + meatobj's 1597 engulf disjunct,
    # mthrowu.ohitmon's 403-417 poison arm, the m_throw 745-754
    # hero-hit `poisoned()` arm (core/attrib.poisoned) and the mkobj
    # 886-887 genesis roll -- so the token left KNOWN_NEED_TOKENS and
    # entered LANDED_SYSTEMS in the same commit)
    "opoisoned": "core/weapon.py (is_poisonable) + the mkobj.mksobj_init genesis roll + the readers (dogmove.dogfood, monmove.meatmetal / meatobj, mthrowu.ohitmon / m_throw, uhitm's poison cluster, attrib.poisoned)",
    # the umconf melee drain (Wave 274: the confuse-monster scroll's
    # hit charge now drains on a hand-to-hand hit -- core/uhitm.py's
    # nohandglow + _resists_spbook and the _hmon_hitmon 1911-1918 arm
    # closed the LAST TWO `umconf-drain` rows, so the token left
    # KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the same commit)
    "umconf-drain": "core/uhitm.py (nohandglow / _resists_spbook + the _hmon_hitmon 1911-1918 arm) + core/scrolls.py (the charge writer)",
    # the martial() bonus (Wave 282: the last three `martial` rows
    # closed -- the comes-loose dexterity rescue (616), the box-lock
    # break bonus (657) and the lid-slam bonus (665), with
    # container_impact_dmg + breakchestlock landed; the token left
    # KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the same commit)
    "martial": "core/kick.py (_martial + the comes-loose / box arms, container_impact_dmg / breakchestlock)",
    # the hero displacement (Wave 286: core.props.hero_displaced --
    # the HDisplaced || EDisplaced query, youprop.h 202-204, the
    # intrinsic / worn-Prop.DISPLACED halves) closed the LAST
    # `displaced` and `displacement` rows: set_apparxy's notthere term
    # (monmove.c 2220), the mcastu cursetxt / castmu / summon / insects
    # message arms, the priest / shopkeeper monnear lines, and the
    # mfndpos square redirect (re-tokenised to elbereth with the
    # onscary gate).  The token left KNOWN_NEED_TOKENS and entered
    # LANDED_SYSTEMS in the same commit.
    "displaced": "core/props.py (hero_displaced) + core/monmove.py (set_apparxy's notthere term) + core/mcastu.py / core/priest.py / core/shk.py (the displaced-image message arms)",
    "displacement": "core/props.py (hero_displaced) + core/monmove.py (set_apparxy's notthere term) + core/mcastu.py / core/priest.py / core/shk.py (the displaced-image message arms)",
    # the hero-disguise state (Wave 287: You.uundetected + the hero's
    # Monster.m_ap_type / mappearance, read through core.glyph's
    # is_obj_mappear): the four hero-disguise rows -- mcastu.c 72-73
    # (cursetxt), monmove.c 1869-1870 (the appr reset) and the two
    # mthrowu.c 1386-1387 rows (the Upolyd concealment) -- closed.
    # The token left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in
    # the same commit.  The writers (dohide / #monster) stay a named
    # skip (polyself.c 1777), so the state is read-only for now.
    "hero-disguise": "core/types.py (You.uundetected) + core/glyph.py (is_obj_mappear) + core/mcastu.py / core/monmove.py / core/mthrowu.py (the four reader arms)",
    # the option system (Wave 288: core/options.py -- the boolean
    # option table + the rc parse + the paranoia bitmask): the
    # `options` token's rows closed -- allow_category's
    # ParanoidAutoAll gate (pickup.c 527-529), dofire's
    # flags.autoquiver gate (dothrow.c 511), u_init's discover kit
    # (u_init.c 1383-1384), tut-1's nh.parse_config lines and
    # botl's weapon_status / armor_status (botl.c 480-615, now
    # re-tokenised `windowport`); the full allopt table is the new
    # `options-table` token.  The token left KNOWN_NEED_TOKENS in
    # the same commit.
    "options": "core/options.py (OptionsState / set_option / get_option / parse_config / parse_paranoia / init_options) + core/invent.py (allow_category) + core/throw.py (dofire) + core/botl.py (weapon_status / armor_status) + core/u_init.py (the discover kit)",
    # the save / restore serialiser (PLAN-SAVE-RESTORE phase D: the
    # pickle landed as core/save.py -- SaveGame / save_game /
    # restore_game -- so the six `save-format` rows closed by
    # deletion: the save_* / rest_* family is never ported one by
    # one, and the token left KNOWN_NEED_TOKENS in the same commit)
    "save-format": "core/save.py (SaveGame / save_game / restore_game -- the pickle IS the serialiser; the save_* / rest_* family closes by deletion)",
    # the snuff (PLAN-LIGHT phase E2: the apply.c 1474-1517 pair
    # landed as core/apply.py's snuff_candle / snuff_lit -- the
    # visibility-gated, end_burn(TRUE) snuff of a lit candle /
    # candelabrum / oil lamp / magic lamp / brass lantern / potion
    # of oil -- and every ledger call site wired: the kick's
    # pre-bhit snuff (dokick.c 734), the throw's monster-hit and
    # landing snuffs (dothrow.c 1491 / 1874) and the monster
    # tether-return landing (mthrowu.c 942).  The LAST
    # `snuff-candle` row closed, so the token left KNOWN_NEED_TOKENS
    # and entered LANDED_SYSTEMS in the same commit)
    "snuff-candle": "core/apply.py (snuff_candle / snuff_lit) + core/kick.py / core/throw.py / core/mthrowu.py / core/mhitm.py / core/uhitm.py / core/mhitu.py (the call sites)",
    # the candles token (PLAN-LIGHT phase E2: the throw's two
    # `snuff_candle` rows (dothrow.c 1491 / 1874) and the monster
    # tether-return landing's (mthrowu.c 942) closed with the
    # apply.c snuff pair landing -- the LAST `candles` row closed,
    # so the token left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS
    # in the same commit)
    "candles": "core/apply.py (snuff_candle / snuff_lit) + core/throw.py / core/mthrowu.py (the call sites)",
    # the lit-object token (PLAN-LIGHT phase E2: the flaming-gated
    # snuff_lit inventory loops of gulpmm (mhitm.c 868-871) and
    # gulpum (uhitm.c 4984-4987) closed with the apply.c snuff pair
    # landing -- the LAST `lit-object` row closed, so the token
    # left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the same
    # commit)
    "lit-object": "core/apply.py (snuff_candle / snuff_lit) + core/mhitm.py / core/uhitm.py / core/mhitu.py (the flaming-gated snuff loops)",
    # the lamp-state token (PLAN-LIGHT phase E4a: the last five
    # `lamp-state` rows closed -- potions.py's peffect_oil
    # burn_away_slime tail and its module-docstring twin, the
    # potion-dip case-4 mkobj / fixup_oil arm, and scrolls.py's
    # litroom dousing walk (module-docstring + litroom docstring).
    # The work lives in core/timeout.py's burn_away_slime, over
    # core/rules.py's make_slimed; core/mkobj.py's fixup_oil (the
    # transforms._fixup_oil copy now delegates to it); and
    # core/scrolls.py's litroom walk over core/apply.py's snuff_lit.
    # The token left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in
    # the same commit.  The burning potions.py 1991 fire_damage row
    # is E4b, not this wave.)
    "lamp-state": "core/timeout.py (burn_away_slime, over core/rules.py make_slimed) + core/potions.py (peffect_oil / _dip_mix case 4) + core/mkobj.py (fixup_oil) + core/scrolls.py (litroom's dousing walk, over core/apply.py snuff_lit)",
    # the burning token (PLAN-LIGHT phase E4b: the last `burning`
    # row closed -- potions.py's burning-oil arm now calls
    # core.destroy.fire_damage (trap.c 4456-4545), whose first callee
    # is core.apply.catch_lit (apply.c 1577-1627) over
    # core.timeout.begin_burn.  The container / statue arm is a
    # `containers` ledger row; catch_lit's shop arm is `shop-billing`
    # and its set_msg_xy hint is `display`.  The token left
    # KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the same
    # commit.)
    "burning": "core/destroy.py (fire_damage) + core/apply.py (catch_lit) + core/light.py (age_is_relative) + core/potions.py (the burning-oil dip arm)",
}

# The token spellings the tree actually uses (the 2026-12-17 histogram:
# 1628 rows, 408 distinct tokens, 0 malformed).  Alphabetical, six per
# line; `likes_gems` is the underscore variant of `likes-gems` -- both
# spellings are in the tree, so both are listed.  The drift tripwire in
# tests/test_skip_markers.py fails on an ADDED or a DROPPED token: a new
# marker's token is added here deliberately, because this list IS the
# record of what the tree waits for.
KNOWN_NEED_TOKENS: Tuple[str, ...] = tuple("""
    abuse-dog achievement achievements acid-damage acid-weapon-damage addinv-before
    after-shk-move air-levels airlevel+steed alignment altar-wrath
    altars amnesia annoyance-throttle appearance appeasement
    apply-branches archon artifact artifact-dmgval artifact-immovable artifacts
    attack-checks attack-substitution attack-table autounlock b-trapped ball-chain
    bear-traps beg beliefs bhit bhitpos bill-sentinel boxlock branch-visited branch-walk
    blessings blind-feedback blind-variant blood-not-gold bones boomerang
    beginner-option boulders boundary-grace box-knowledge breathing bulky-armor buried-obj
    caitiff cancellation ceiling cham chant chest-trap
    cold commands command-queue conf-erode-flip
    conflict containers corpse corpse-look corpses
    conduct credit credit-report cursed-items customer-name
    dead-code-arm deafness death-text debt-words debug defchars dig
    discovery disease-state glib
    display doff-wear door-block-entry door-stance
    drawbridge eaten-food-tables eating ecmd-fail edog elbereth
    encumber-msg enlightenment engulf experience exploding-wands
    feel-map finish_meating fly-state flying follow-msg
    fog-cloud free-epri frozen full-olet fumbling garlic gas-cloud gas-clouds
    gender-state genocide getlin getobj-prompt gift glass-gem
    glob-pricing globby gold-doname gold-drop gold-scatter golem
    grab grab-hold grab-unsolid grave gravesickness grease-state
    hold-another-object
    grid-bugs growth_tables guard guards half-damage hallucination
    hero-breaks hero-catch hero-gender hero-terrain hero-weapon
    helpless hidden-monster hiding hit-inc hmon hole-trap holes
    hunger-goal ice-slide identification in-flight-breakage instruments inventory-redraw
    invisibility invisible-state iron-shoes ironbars item-destruction item-drain itemized-pay
    kicked kicked-location kickstr kill-bookkeeping killed knockback
    kops large-stacks leash leprechauns level-system
    light
    levitation levname lich-quests lifesaving likes-gems likes_gems lined-up-stand-in
    liquid-namer livelog lizard loadstone-awareness los-vision
    level-detects level-specific-nocorpse luck m2-greedy mail makemon map-display
    mapseen
    marcher mb_trapped mdefend
    proto-registry
    orc-vs-elf role
    menu message-gating mfrozen migration melt-ice
    mimic minions mintrap mnexto
    mon-death mon-explodes-typed mon-moving mon-nam mon-state mon-stun
    mondata-big-little
    mon-worn mon-worn-gear monflee monster-blind monster-items monster-ranged
    monster-gender monster-sight monster-spawn monster-state monster-targets move-context move-counter
    mpickobj mseenres msg-pacing
    name-command namegen
    muse mute new-epri-allocation newgame newsym noise noteleport
    mineralize
    obj-migrating objname occupation occupation-interrupt offmap oid-pricing
    score-log
    option-system options-table orcus-level paralysis paralyze passive
    passive-dmg passive-objects per-instance-monster pet pet-sadness pet-trap-sense
    petrification pets pick-axe plname poison poison-gas
    poly polymorph polypath portal potions
    pray-system prayer price-quotes priest-names priest-ranged priest-talk
    pronoun prop-system propellor protection-source punishment-ball quest-artifacts
    quests quiver reachability rebound reflection region
    region-rects repair repo-loc resistances resume-context revisit-stream revival-ghosts revival-names revival-traits
    rider-corpse riders rock-throwers rogue-level role-menu roles rolling-boulders
    rotting rust-traps saleable sanctuary sanctum-endgame
    read-arms
    scroll-discovery seduce seduction setvoice shade
    shades shkgone shop shop-billing shop-damage shop-networking
    shop-object shop-replace shop-resident shop-room-tracking shop-sellobj shop-shipobj
    shopkeeper-catch shortsighted silver-haters sink sleep-duration slime slimed
    sling sokoban sound sound-effect sound-effects
    special-levels special-rooms special-stock speed-system spells splitting
    spot-effects
    stamina stashed-gold statue-trap status-hilite status-updates stoning strangulation strategy
    stun svc-bypass swallow swallowed-monster telekinesis
    teleport teleport-traps throne-loot throw-food thrown-axe thrwmm
    towel-state
    item-sanity pudding-merge sortloot spell-menu
    dig-actual dig-grave dig-occ fountain liquid-flow mdig-tunnel tin-occupation zap-dig buried whip grapple sit
    terrain-wishes tight-squeeze timers tin-variety tool-state tools+leashes towns
    camera
    acid bhitm healmon pestilence saddle-glow sleep
    bless-removal
    horn-of-plenty
    bell
    stones
    detect
    track trap-knowledge trap-sense trap-type tree-fruit tribute typed-eggs
    uball udaminc ugolemeffects uhitinc uinwater unaware
    underwater unicorns unported-queries unwield-states urooms-tracking uskin
    utrap-type vault-teleport visited-levels vaults verbosity version vision vtense wake windowport
    wake-nearby watchmen water water-damage waterlevel weapon-check weapon-group wish-prompt
    weapon-skill web weffects welded-weapon weldmsg wizard
    wizard-debug worm-crysk worm-tail worms worn-curse worn-gear
    worn-learn worn-slots wounded-legs zap-explode zombie zombies
    rehumanize handedness m-respond multishot probe-monster
    mummy-wrapping-block mimic-reveal quest-art
    """.split())


@dataclass(frozen=True)
class Skip:
    """One parsed marker."""

    path: str  # repo-relative, e.g. core/monmove.py
    line: int  # 1-based
    cfile: str  # e.g. monmove.c
    span: str  # "1853-1854" (normalised to an ASCII hyphen)
    need: str  # the machinery it waits for
    note: str


def scan_files(root: Path) -> List[Path]:
    """Every Python file the ledger covers, sorted."""
    out: List[Path] = []
    for name in SCAN_DIRS:
        base = root / name
        if base.is_dir():
            out.extend(sorted(base.rglob("*.py")))
    for name in SCAN_FILES:
        path = root / name
        if path.is_file():
            out.append(path)
    return [p for p in out if "__pycache__" not in p.parts]


def iter_markers(root: Path) -> "tuple[List[Skip], List[str]]":
    """Every parsed marker, and every marker-shaped line that did not
    parse (``path:line: text``)."""
    skips: List[Skip] = []
    bad: List[str] = []
    for path in scan_files(root):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.split("\n"), start=1):
            if not MAYBE_RE.search(line):
                continue
            match = MARKER_RE.search(line.rstrip())
            if match is None:
                bad.append("{}:{}: {}".format(rel, lineno, line.strip()))
                continue
            span = re.sub(r"\s*[-\u2013]\s*", "-", match.group("span"))
            skips.append(
                Skip(
                    path=rel,
                    line=lineno,
                    cfile=match.group("cfile"),
                    span=span,
                    need=match.group("need"),
                    note=match.group("note").strip(),
                )
            )
    return skips, bad


def render_table(skips: Sequence[Skip]) -> str:
    """The flat table: one row per marker, the file:line first so an
    editor can jump to it."""
    if not skips:
        return "(no SKIP: markers)"
    width = max(len(s.path) for s in skips) + 6
    width = min(width, 40)
    out: List[str] = []
    out.append(
        "{:<{w}} {:<16} {:<14} {}".format(
            "where", "c span", "needs", "what is deferred", w=width
        )
    )
    out.append(
        "{:<{w}} {:<16} {:<14} {}".format("-" * 5, "-" * 6, "-" * 5, "-" * 20, w=width)
    )
    for s in skips:
        out.append(
            "{:<{w}} {:<16} {:<14} {}".format(
                "{}:{}".format(s.path, s.line),
                "{} {}".format(s.cfile, s.span),
                s.need,
                s.note,
                w=width,
            )
        )
    return "\n".join(out)


def render_by_need(skips: Sequence[Skip]) -> str:
    """Grouped by the machinery waited for -- the "what unblocks
    together" view."""
    groups: Dict[str, List[Skip]] = {}
    for s in skips:
        groups.setdefault(s.need, []).append(s)
    out: List[str] = []
    for need in sorted(groups, key=lambda n: (-len(groups[n]), n)):
        rows = groups[need]
        out.append("{} ({}):".format(need, len(rows)))
        for s in rows:
            out.append(
                "    {}:{}  {} {}  -- {}".format(
                    s.path, s.line, s.cfile, s.span, s.note
                )
            )
        out.append("")
    return "\n".join(out).rstrip() or "(no SKIP: markers)"


def find_retired(
    skips: Sequence[Skip],
    landed: Dict[str, str] = LANDED_SYSTEMS,
) -> List[Tuple[str, List[Skip], str]]:
    """Every landed machinery token, its rows and its home, sorted by
    descending row count then token -- the feature-wave candidate list.

    Tokens the ledger does not use at all are NOT reported: the oracle
    maps machinery, not rows, and the drift tripwire (the token-set
    test) is the other half of the honesty contract.
    """
    groups: Dict[str, List[Skip]] = {}
    for s in skips:
        groups.setdefault(s.need, []).append(s)
    out: List[Tuple[str, List[Skip], str]] = []
    for token, rows in groups.items():
        if token in landed:
            out.append((token, rows, landed[token]))
    out.sort(key=lambda t: (-len(t[1]), t[0]))
    return out


def render_retired(skips: Sequence[Skip]) -> str:
    """The --retired view: rows whose `needs` machinery HAS landed."""
    retired = find_retired(skips)
    if not retired:
        return "(no SKIP: rows name landed machinery)"
    out: List[str] = []
    for token, rows, home in retired:
        out.append("{} ({} rows) -- {}:".format(token, len(rows), home))
        for s in rows:
            out.append(
                "    {}:{}  {} {}  -- {}".format(
                    s.path, s.line, s.cfile, s.span, s.note
                )
            )
        out.append("")
    out.append(
        "{} of {} rows name landed machinery".format(
            sum(len(rows) for _, rows, _ in retired), len(skips)
        )
    )
    return "\n".join(out).rstrip()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--root", default=None, help="repo root (default: the parent of tools/)"
    )
    parser.add_argument(
        "--by-need",
        action="store_true",
        help="group the rows by the machinery waited for",
    )
    parser.add_argument(
        "--need", default=None, help="only the markers waiting on this machinery"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if any marker-shaped line is malformed",
    )
    parser.add_argument(
        "--retired",
        action="store_true",
        help="only the rows whose machinery HAS landed (the candidates)",
    )
    args = parser.parse_args(argv)

    root = (
        Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    )
    skips, bad = iter_markers(root)

    if args.need is not None:
        skips = [s for s in skips if s.need == args.need]

    if args.check:
        if bad:
            for line in bad:
                print("malformed SKIP marker: {}".format(line), file=sys.stderr)
            print(
                "{} malformed, {} parsed".format(len(bad), len(skips)), file=sys.stderr
            )
            return 1
        print("{} SKIP markers, all well-formed".format(len(skips)))
        return 0

    if args.retired:
        print(render_retired(skips))
    elif args.by_need:
        print(render_by_need(skips))
    else:
        print(render_table(skips))
    if bad and args.need is None:
        print(
            "\n{} malformed SKIP marker(s) -- run --check".format(len(bad)),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
