"""The SKIP: ledger stays machine-readable.

ARCHITECTURE.md's "The skip ledger" section defines the marker::

    SKIP: <c file> <span> — needs <machinery> — <what is deferred>

and ``tools/list_skips.py`` is the retriever (``--by-need`` groups by
the machinery waited for, ``--check`` fails on a malformed marker).
These tests are the tripwire: a marker that does not parse is a ledger
row nobody can list.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    """Import tools/list_skips.py by path (tools/ is not a package).

    The module is registered in sys.modules before it runs: the
    ``@dataclass`` decorator looks its own module up there.

    Wave 144: ``sys.dont_write_bytecode`` around the exec -- the
    runner's sandbox once served a STALE __pycache__ bytecode of this
    module (the drift tripwire saw the current file while the oracle
    test saw the pre-Wave-144 map from a stale .pyc); the guard makes
    every run compile from source.
    """
    name = "list_skips_tool"
    old_dwb = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(
            name, ROOT / "tools" / "list_skips.py"
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = old_dwb
    return module


def test_every_skip_marker_parses():
    mod = _load()
    skips, bad = mod.iter_markers(ROOT)
    assert bad == [], "malformed SKIP markers: %s" % (bad,)
    assert skips, "the ledger is empty -- has the marker convention moved?"


def test_the_marker_grammar_reads_its_fields():
    mod = _load()
    match = mod.MARKER_RE.search(
        "    # SKIP: monmove.c 1853-1854 — needs swallow — the u.uswallow head"
    )
    assert match is not None
    assert match.group("cfile") == "monmove.c"
    assert match.group("span") == "1853-1854"
    assert match.group("need") == "swallow"
    assert match.group("note") == "the u.uswallow head"


def test_a_marker_without_the_needs_clause_is_malformed():
    mod = _load()
    # the two-dash spelling parses, a missing "needs" does not
    assert (
        mod.MARKER_RE.search("SKIP: zap.c 10-12 -- needs poly -- the arm") is not None
    )
    assert mod.MARKER_RE.search("SKIP: zap.c 10-12 the arm") is None


def test_the_ledger_size_is_pinned():
    """The ledger's row count and token count, pinned (Wave 118).

    A row silently lost or gained is a drift fact; the counts make it
    a loud one.  When a wave lands machinery it RETIRES rows (the
    ledger's own rule), so this number goes DOWN in that commit --
    update it deliberately, never by loosening the test.
    """
    mod = _load()
    skips, bad = mod.iter_markers(ROOT)
    tokens = {s.need for s in skips}
    # Wave 210 (the status line data model -- core/botl.py: the botl.c
    # port: the field / condition tables, the rank / percentage /
    # condition-name helpers, botl_score, describe_level,
    # do_statusline1 / do_statusline2): 15 rows OPENED in core/botl.py --
    # the windowport / option half (12 `options` + 3 `menu` rows, all
    # standing tokens), plus the do_statusline2 Sick-text row (`poison`,
    # standing) and its showvers arm, one NEW token `version`:
    # 1818 -> 1833 rows, 429 -> 430 tokens.
    # Wave 209 (the starting kit -- core/u_init.py: the u_init.c port:
    # the 13 role trobj tables, INV_SUBS, the 13 skill tables, the 16
    # inventory functions): 5 rows OPENED in core/u_init.py (4 with
    # standing tokens: objname / opoisoned / spells / options; 1 NEW
    # token `newgame` for u_init_misc), and 3 closed in core/attrib.py
    # (rnd_attr / init_attr_role_redist / init_attr -- the role table
    # landed in Wave 208): 1816 -> 1818 rows, 428 -> 429 tokens.
    # Wave 204 (the hero teleport half -- core/teleport.py: teleds /
    # safe_teleds / collect_coords / teleok / tele_trap / level_tele_trap
    # / domagicportal / level_tele / dotele / u_teleport_mon / ...):
    # 37 rows OPENED, all in core/teleport.py, one NEW token (`spells`,
    # the dotele teleport-away spell arm) and 36 with standing tokens:
    # 1776 -> 1813 rows, 428 -> 429 tokens.
    # Wave 237 (the monster-vs-monster attack-type family --
    # core/adarms.py: the 25 ported mhitm_ad_* arms + the
    # mhitm_adtyping dispatch + mhitm_mgc_atk_negated, uhitm.c
    # 2280-4832): 28 rows CLOSED -- the 27 `mhitm-ad` rows of
    # core/uhitm.py whose arms landed (the 15 deferred arms keep the
    # standing token: dren / fire / cold / elec / sgld / tlpt / curs /
    # drin / slim / slow / poly / do_stone_u / dgst / sedu / ssex) plus
    # core/mhitm.py's one `adtyp-arms` row (its LAST row -- the token
    # leaves KNOWN_NEED_TOKENS in the same commit): 1758 -> 1730 rows,
    # 416 -> 415 tokens.
    # PLAN-ITEMS phase A (the potion quaff ladder -- core/potions.py's
    # PEFFECTS table + dopotion / dodrink + the peffect_* arms, plus
    # core/rules.py's make_sick / make_slimed / make_vomiting /
    # make_deaf / make_glib / healup + the talk-guarded apply_*
    # upgrades): 25 rows OPENED (the phase-A named skips: the
    # un-landed peffect arms' tails + the dopotion disclosure split)
    # and 2 NEW tokens (`enlightenment`, `attrib-exercise`):
    # 1812 -> 1837 rows, 448 -> 450 tokens.
    # PLAN-EQUIPMENT phase B wave B1 (the do_wear.c <Type>_on/_off
    # switch -- toggle_stealth / toggle_displacement / the 16 stubs /
    # dragon_armor_handling / Armor_gone / Ring_gone / adjust_attrib /
    # fingers_or_gloves / the cantweararm body check): 17 prop-system
    # rows CLOSED in core/worn.py (the 1241-1452 ring row re-opens
    # narrower for the B2 stealth / invisibility tails) and 18
    # narrower named-skip rows OPENED in the new arms (alignment x2,
    # display x3, artifacts x3, breathing x2, hallucination,
    # hero-terrain, glib, petrification, polymorph, slimed, and the
    # NEW tokens strangulation x2); 1 worn-learn row closed in
    # core/scrolls.py (adj_abon is live): 1940 - 17 + 1 + 18 - 1 = 1941
    # rows, 449 + 3 = 452 tokens (glib, slimed, strangulation).
    # PLAN-EQUIPMENT phase B wave B2 (the blindfold slot -- Blindf_on /
    # Blindf_off over the W_TOOL eyewear slot + the apply.c 4244-4258
    # toggle arm -- and the Ring_on / Ring_off_or_gone stealth and
    # invisibility tails): 3 rows CLOSED (worn.py 1460-1534, worn.py
    # 1241-1452, apply.c 4244-4258) and 3 narrower named-skip rows
    # OPENED in the new arms (ball-chain x2, roles); `blindfold`
    # retired (its last row closed): 1941 - 3 + 3 = 1941 rows,
    # 452 - 1 + 1 = 452 tokens (`roles` is new).
    # PLAN-ITEMS phase H wave H1a (the zap.c dispatch ends -- zappable /
    # learnwand / zapnodir / backfire / zapsetup / zapwrapup /
    # do_enlightenment_effect / skiprange / exclam / hit / miss /
    # maybe_explode_trap / resist / ubuzz / buzz / ubreatheu /
    # boxlock_invent in core/zap.py): 3 rows CLOSED (zap.c 2552-2628,
    # zap.c 6113-6172, zap.c 2538-2546) and 4 narrower named-skip
    # rows OPENED in the new arms (wizard x1 -- the WAN_WISHING arm,
    # display x2 -- the enlightenment display + shieldeff_mon,
    # boxlock x1 -- the carried-box walk; the 3428-3441 zapsetup /
    # zapwrapup portion landed, the weffects row narrowed): 1941 - 3
    # + 4 = 1943 rows, 452 + 1 = 453 tokens (`boxlock` is new).
    # PLAN-ITEMS phase H wave H1b-1 (the self-contained beam ends --
    # lightdamage / release_hold / zap_steed's teleport arm / boomhit
    # in core/zap.py): 3 header rows NARROWED (the 2718-3155 row to
    # zapyourself, the 4161-4412 row to zhitm, the 159-573 row kept
    # with a LANDED line) and 9 narrower named-skip rows OPENED in the
    # new arms (rehumanize x1, handedness x1, m-respond x1, multishot
    # x1, probe-monster x1, fumbling x2, display x1, the bhitm default
    # block x1): 1943 + 9 = 1952 rows, 453 + 5 = 458 tokens (rehumanize,
    # handedness, m-respond, multishot, probe-monster are new).
    # PLAN-ITEMS phase H wave H1b-2a (zapyourself -- zap.c 2718-3027,
    # core/zap.py): the 2718-3027 header row CLOSED (turned into a
    # LANDED line) and 18 finer named-skip rows OPENED inside the new
    # function (display x7 -- the shieldeff glyphs + the newsym,
    # cancellation, speed-system x2, revival, trap-type, probe-monster,
    # petrification, sleep-duration, mummy-wrapping-block): 1952 - 1 +
    # 18 = 1969 rows, 458 + 1 = 459 tokens (`mummy-wrapping-block` is
    # new; the rest are standing tokens).
    # PLAN-ITEMS phase H wave H1b-2c-iii (zap_map -- zap.c 3641-3815,
    # core/zap.py + the engrave.py HEADSTONE guard fix): the 3641-3815
    # header row CLOSED (turned into a LANDED line) + the bhit
    # 3933-3938 zap_map-call-site row CLOSED (the call is live) and 6
    # narrower named-skip rows OPENED inside zap_map (weffects x1 --
    # the dormant dz engraving subset, namegen x1 -- random_engraving,
    # drawbridge x1, mapseen x2 -- the map-terrain half + the
    # force_decor arm, rogue-level x1 -- the SDOOR draft tail):
    # 1997 - 2 + 6 = 2001 rows, tokens UNCHANGED at 461.
    # PLAN-ITEMS phase H wave H1b-2c-iv (zap_updown -- zap.c 3232-3425,
    # core/zap.py + the dz axis on ZapCommand / use_wand / step / the
    # prompts' z ladder): the 3232-3425 header row CLOSED (turned into a
    # LANDED line) + the 3659-3697 engraving row CLOSED (the dz path
    # landed, the subset is reachable) + the two 3459-3460 zap_updown
    # call-site rows CLOSED (the call is live) and 7 narrower named-skip
    # rows OPENED inside zap_updown (mapseen x1, hole-trap x2,
    # drawbridge x1, utrap-type x1, quests x1, hiding x1):
    # 2001 - 4 + 7 = 2004 rows, tokens UNCHANGED at 461.
    facts = "rows=%d (pinned 2011), tokens=%d (pinned 462), malformed=%d" % (
        len(skips),
        len(tokens),
        len(bad),
    )
    # Wave 173 (PLAN-SPLEV phase 7, §6 row 12 part 5: the Knight role,
    # core/levels/knistrt.py .. knigoal.py + core/mplayer.py): ONE row
    # CLOSED -- the create_monster mk_mplayer arm (sp_lev.c 1985-1986,
    # des.py) is LIVE now (core/mplayer.py's mk_mplayer) -- and TWO
    # opened in the new core/mplayer.py: the special (endgame) mplayer
    # arm (mplayer.c 137-304 -- needs sanctum-endgame, the standing
    # token) and the is_art(ART_MAGICBANE) spe reset (mplayer.c
    # 273-274 -- needs artifacts, also standing): 1688 -> 1687 -> 1689.
    # The TOKEN count is UNCHANGED (426).
    # Wave 164 (PLAN-SPLEV phase 7, §6 row 8: the castle,
    # core/levels/castle.py + core.des.drawbridge): TWO rows opened --
    # castle's two `des.mazewalk` calls (sp_lev.c 5779-5879 -- needs
    # mazewalk, the standing token from bigrm-10 / minend-3, so the
    # TOKEN count is UNCHANGED at 426): 1686 -> 1688 rows.
    # Wave 163 (PLAN-SPLEV phase 7, §6 row 7: the Medusa hall levels,
    # core/levels/medusa1.py .. medusa4.py): FOUR rows opened -- the
    # Perseus statue's personal name, one per level program (sp_lev.c
    # 3699-3713 -- needs objname, the STANDING token from the des.py
    # lspo_object row, so the TOKEN count is UNCHANGED at 426): 1682 ->
    # 1686 rows.
    # Wave 162 (PLAN-SPLEV phase 7, §6 row 6: the Mines' end levels,
    # core/levels/minend1.py / minend2.py / minend3.py): ONE row opened
    # -- minend-3's `des.mazewalk` (sp_lev.c 5779-5879 -- needs
    # mazewalk, the standing token from bigrm-10's row, so the TOKEN
    # count is UNCHANGED at 426): 1681 -> 1682 rows.
    # Wave 158 (PLAN-SPLEV phase 7, §6 row 3: the tutorial level
    # programs, core/levels/tut1.py / tut2.py): FIVE rows opened --
    # tut-1's three nh.parse_config lines (`nhlua.c 1879 -- needs
    # options`, the options token is standing) and two more (the
    # `nhlua.c 1637-1651 -- needs commands` key-binding lookup and
    # the `nhlua.c 2006-2008 -- needs roles` u.role read -- the roles
    # token is standing, `commands` is NEW): 1676 -> 1681 rows,
    # tokens 425 -> 426 (`commands`, in KNOWN_NEED_TOKENS).
    # Wave 154 (PLAN-SPLEV phase 5: core/des.py's des.monster /
    # des.object -- the lspo_monster / lspo_object table, create_monster
    # + create_object, find_montype / find_objtype, name_to_monplus):
    # NINE rows opened, all with tokens already in the tree -- the eight
    # create_monster arms (roles x2, alignment, mon-nam, mimic,
    # invisibility, mfrozen, poly) and name_to_monplus's title_to_mon
    # fallback (roles).  Then FOUR more for create_object (objname,
    # achievement, lamp-state, buried-obj): 1661 -> 1674.  TOKENS
    # 422 -> 424 (`objname` and `buried-obj` are new).
    # Wave 153 (PLAN-SPLEV phase 4: core/des.py's ROOM half -- des.room /
    # region / corridor, create_door, l_create_stairway): TWO rows closed
    # (`sp_lev.c 4157-4230 -- needs create-stairway`: des.stair /
    # des.ladder now exist) and ONE opened (core/mklev.py's
    # level_finalize_topology, `mklev.c 1554 -- needs mineralize` --
    # C's mineralize() gold/gem seeding has no port yet): 1662 -> 1661.
    # TOKENS 422 -> 422: `create-stairway` retired (dropped from
    # KNOWN_NEED_TOKENS, entered LANDED_SYSTEMS) and `mineralize` is new.
    # Wave 150 (PLAN-SPLEV phase 2: core/mapfrag.py -- the map-fragment
    # reader, the char2typ legend and the coordinate frame) CLOSED ONE
    # row: `nhlsel.c 681-720 -- needs special-levels` (`selection.match`
    # now builds the map-fragment selection from core.mapfrag).
    # 1661 -> 1660.  The TOKEN count is UNCHANGED (421): `special-levels`
    # is still live through the priest.py sanctum row.
    # Wave 152 (PLAN-SPLEV phase 3: core/des.py -- the des API's "no
    # rooms" half) OPENED TWO rows, both `sp_lev.c 4157-4230 -- needs
    # create-stairway` (l_create_stairway: des.stair / des.ladder raise
    # until the stairway machinery lands): 1660 -> 1662.  The TOKEN
    # count 421 -> 422 (`create-stairway` is new).
    # Wave 149 (PLAN-SPLEV phase 1: the selection algebra, core/selection.py)
    # OPENED ONE row and CLOSED none: selection.match()'s map-fragment
    # constructor (nhlsel.c 681-720 -- `special-levels`, the token already
    # in the tree, so the TOKEN count is UNCHANGED (421)).
    # Wave 148 (the genesis residue's last two pieces: mkobj_erosions'
    # rust / rot / corrode half + the muse.c item pickers) CLOSED no row
    # and OPENED five, all for machinery the port has not built yet, and
    # the TOKEN count is UNCHANGED (421) -- every one was already in the
    # tree:
    #   - core/mkobj.py: may_generate_eroded's initial-inventory gate
    #     (mkobj.c 180-181 -- `move-counter`);
    #   - core/muse.py (the new module): rnd_defensive_item's
    #     noteleport_level retry (muse.c 1235-1236 -- `noteleport`) and
    #     its Sokoban digging retry (1261-1262 -- `sokoban`), plus the
    #     two mtmp->isgd terms (1264-1265 and 2674-2675 -- `guard`);
    #     the is_vampshifter disjunct (2669) stays a NAMED DIVERGENCE
    #     (no cham field, the Wave-142 rule).
    # Wave 147 (the genesis residue: m_dowear -- the monster's armour)
    # CLOSED no row and OPENED twelve, all in core/worn.py's new
    # m_dowear / m_dowear_type / extra_pref code (1643 -> 1655): the
    # mfrozen guard (worn.c 813-814), the minvis cloak arm (855-857),
    # the isminion disjunct (866), the m_delay terms (911-922) and its
    # mfrozen / mcanmove write (956-960), the !creation puts-on message
    # block (924-955), the two update_mon_extrinsics calls (962 / 992 --
    # worn-gear), the two artifact-light arms (966-967 / 974-991), the
    # invisible-monster tail (994-1001 -- invisibility) and extra_pref's
    # permspeed gate (1345 -- mspeed).  The TOKEN count is UNCHANGED
    # (421): every token the new rows carry was already in the tree.
    # Wave 146 (the genesis residue: groups / clone_mon / unmakemon)
    # CLOSED ONE row: `makemon.c 896 -- needs clone` (the
    # mon_track_clear docstring's SKIP row -- the clone_mon caller now
    # exists and clears the copied memory inline).  The token count
    # went DOWN by one (422 -> 421): `clone` had NO other row (the
    # mhitm pudding-splitting arm is `clone-mon`, a DIFFERENT token --
    # the standing near-miss rule), so the token retires from
    # KNOWN_NEED_TOKENS in the same commit.
    # Wave 145 (the growth_tables machinery) CLOSED SIX rows: the
    # `mondata.c 843-857` growth-walk row (same_race's SKIP block --
    # the walk is LIVE now) and the `mon.c 1432-1436 -- needs
    # growth_tables` pair (the module docstring + the
    # _m_consume_obj docstring -- the mlevelgain grow arm is LIVE).
    # The token count is UNCHANGED (422): ONE `growth_tables` row
    # stays -- dog.c 1029-1033, the jelly's grow-half in dogfood(),
    # kept as a NAMED DIVERGENCE (C's dogfood() has no grow call; the
    # grow rides the dog_eat consume delegate) -- so the token stays in
    # KNOWN_NEED_TOKENS and enters LANDED_SYSTEMS while still known
    # (the oracle test's retired-key shape: no rows would be STALE;
    # this key HAS one row, so it is sound).  When that row closes the
    # token retires (the same-commit rule).
    # Wave 144 (the anger WIRING) CLOSED TEN rows -- the last
    # `anger` (eight) + `setmangry` (two) rows, so BOTH tokens enter
    # LANDED_SYSTEMS and leave KNOWN_NEED_TOKENS in the same commit
    # (the drift tripwire fails on either half):
    # `dokick.c 152 -- needs setmangry` x3 (the module docstring, the
    # kick_monster docstring, the code site) and
    # `dokick.c 317-318 -- needs setmangry` x2 (the ghitm docstring,
    # the code site); `mthrowu.c 491-492 -- needs anger` x1;
    # `read.c 1050-1053 -- needs anger` x1 + `read.c 1051 -- needs
    # anger` x1 (maybe_tame's docstring + the code site);
    # `trap.c 3825-3826 -- needs anger` x1; `dokick.c 301 -- needs
    # anger` x1 (the ghitm wakeup arm -- C's wakeup anger bookkeeping
    # lands through setmangry); `rules.py dothrow.c 2020-2021 -- needs
    # anger` x1 (the wake choke point -- C 4359's via_attack arm lives
    # at the hero-action sites); the two `scrolls.py` explode rows
    # RE-TOKENED (explode.c 555-585 anger -> engulf -- its own monster
    # walk token; explode.c 693-699 anger -> wake-nearby -- the
    # standing token of the wake_nearto machinery; they stay rows, so
    # the net row drop is ten, not twelve) -- the anger token retires
    # by the GREP, not by the plan's site list.
    # Wave 142 (the dogmove vampshifter closures) CLOSED THREE rows:
    # `dogmove.c 811-820 -- needs poly` (the module docstring's SKIP
    # block) and `dog.c 1093-1096 -- needs poly` (the dogfood function
    # docstring + the garlic code-site comment) -- the `is_vampshifter`
    # arms close as NAMED DIVERGENCES (no code): the polymorph system
    # is ported, but the per-monster `cham` field the macros read
    # (monst.h 228-230) is not in the port's table and no pet ever
    # cham's into a vampirshifter's weak form, so the arms are
    # unreachable by design.  The token count is UNCHANGED (423): the
    # plan's premise that the dogmove rows were the LAST `poly` rows
    # was WRONG (Wave 142's verify gate -- grep `needs poly`): fourteen
    # `poly` rows (mthrowu x2, monmove, stairs, rules, traps, throw x3,
    # mhitm x6) and eight `polymorph` rows (kick x2, scrolls x5, mhitu,
    # uhitm) are still live, waiting for the `cham` field / rock /
    # hero-catch / gremlin machinery -- NOT for the polymorph system.
    # NEITHER token gets a LANDED_SYSTEMS key yet (the oracle errs
    # toward false negatives); each enters when its LAST row closes.
    # Wave 141 (the weight_cap Upolyd arms) CLOSED TWO rows:
    # `hack.c 4313-4323 -- needs poly` (invent's module SKIP block +
    # the weight_cap function docstring) -- the nymph / cwt / size
    # scaling arms now read the form row behind `rules.is_polymorphed`.
    # The token count is UNCHANGED (423): the `poly` token stays alive
    # through the dogmove vampshifter rows (the LAST `poly` work --
    # they close as named divergences next wave, and THEN `poly` /
    # `polymorph` enter LANDED_SYSTEMS).
    # Wave 140 (m_lined_up's Upolyd-concealment arm) CLOSED TWO rows:
    # `mthrowu.c 1385-1389 -- needs poly` (the module docstring's
    # divergence bullet + the m_lined_up function docstring) -- the
    # polymorphed hero is NOT lined up on an rn2(25) roll now.  The
    # token count went UP by ONE: the arm's u.uundetected / U_AP_TYPE
    # disjuncts stay behind a NEW `hero-disguise` token (two rows:
    # the module docstring + the function docstring), and the `poly`
    # token stays alive through the remaining per-module Upolyd rows
    # (invent's weight_cap + the dogmove vampshifter rows).
    # Wave 139 (the dogfood polyfood MANFOOD arm) CLOSED TWO rows:
    # `dog.c 1076-1079 -- needs poly` (the function docstring's SKIP
    # block + the code site) -- the arm now reads monmove._polyfood
    # and the cham itself lands through the Wave-137 _m_consume_obj
    # delegate.  The token count is UNCHANGED (the `poly` token stays
    # alive through the remaining per-module Upolyd rows: the
    # dogmove vampshifter rows / mthrowu / invent).
    # Wave 138 (the monmove / meatobj polymorph re-read arms) CLOSED
    # SIX rows: `mon.c 1636-1638 -- needs poly` (meatobj's cham
    # re-read: prose + function docstring + code site) and
    # `mon.c 1717-1718 -- needs poly` (meatcorpse's, same three
    # occurrences) -- the arms now return C's res == 2 early exit --
    # plus `monmove.c 1745 -- needs poly` (m_move's ptr re-read after
    # mintrap, prose + code site) as a VERIFIED-NO-OP closure (the
    # port reads mon.mdata live at every row-read site).  The token
    # count is UNCHANGED (the `poly` token stays alive through the
    # remaining per-module Upolyd rows: dogmove / mthrowu / invent).
    # Wave 137 (the m_consume_obj polyfood / slimer newcham arm)
    # CLOSED FIVE rows: the `mon.c 1421 -- needs poly` and
    # `mon.c 1427-1431 -- needs poly` pair in the module docstring AND
    # the function docstring (the standing duplicate-row shape), plus
    # the code-site row -- the polymorph system's newcham now answers
    # C's mntmp / NC_SHOW_MSG parameters; the token count is UNCHANGED
    # (the `poly` token stays alive through the remaining per-module
    # Upolyd rows).
    # Wave 135 (the death ray's form immunity) CLOSED the
    # `zap.c 4507-4510 -- needs poly` row (the nonliving / is_demon
    # arm now reads the hero's form row); the token count is
    # UNCHANGED (the `poly` token stays alive through the remaining
    # per-module Upolyd rows).  Wave 134's count also counted the
    # `dokick.c 927` prose mention (kick.py's docstring -- a `SKIP:`
    # prefixed mention, not a ledger row); the count below is the
    # verified one.
    # Wave 134 (the polymorph kick-attack loop) closed the
    # `dokick.c 183-223 -- needs polymorph` row and opened nine:
    # kick.py's _poly_kick_roll_to_hit (uhitinc / role / orc-vs-elf
    # are the new tokens; luck / caitiff / utrap-type / encumber-msg
    # already existed) and _missum's wake row, plus the loop's
    # passive / paralysis call sites.
    # Wave 155 (PLAN-SPLEV phase 6, the `load_special` post passes) OPENED
    # ONE row and closed none: `sp_lev.c 916-921 -- needs display` (the
    # extras half of flip_level -- set_wall_state + flip_visuals +
    # vision_reset; #wizfliplevel only, level creation passes
    # extras=False).  The token count is UNCHANGED at 424: the row reuses
    # the STANDING `display` token (the mthrowu.py 824-845 / 1210-1212
    # newsym rows) rather than adding a near-miss `display-memory`.
    # Everything else core/splev.py defers is a NAMED DIVERGENCE in the
    # module docstring or a table-dead arm, not a ledger row: the
    # escape-item list (Can_fall_thru / ROLL_FROM), the water / air /
    # medusa / quest / stronghold / baalz / ransacked-mines identity
    # arms (no u.uz -- phase 8), and the rolling-boulder launch /
    # conjoined-pit trap arms (the port's Trap carries no launch record).
    # Wave 157 (PLAN-SPLEV phase 7 continued: the bigrm-2..13 level
    # programs) OPENED ONE row: `sp_lev.c 5779-5879 -- needs mazewalk`
    # (core/levels/bigrm10.py's des.mazewalk call -- C's lspo_mazewalk /
    # walkfrom / fill_empty_maze are the corrmaze walker, phase 9).
    # The token count went UP by ONE: `mazewalk` is new.
    # Wave 178 (PLAN-SPLEV phase 7, §6 row 12 part 10: the Valkyrie
    # quest) CLOSED ONE row: `mondata.c 1074-1075 -- needs roles` (the
    # title_to_mon fallback of name_to_monplus -- the botl.c 367-399
    # rank-title walk + the role.c 30-576 rank-title table are ported
    # in core/mondata.py; the rest of roles[] stays unported and keeps
    # the STANDING `roles` token for its other rows).  Rows 1689 ->
    # 1688; the token count stays 426 (the `roles` token's last row
    # did NOT close -- the des.py 1959-1961 In_mines re-roll and the
    # invent / pickup / throw / lock rows still carry it).
    # Wave 182 (PLAN-SPLEV phase 8 part 1: the dungeon topology,
    # core/dungeon.py + core/dungeon_data.py) OPENED FOUR rows -- all
    # STANDING tokens, so the count stays 426:
    # `dungeon.c 1507-1554 -- needs portal` (next_level / prev_level's
    # branch-aware destinations -- the stair transitions stay in
    # core.stairs' linear world.lev +/- 1 until the branch stairs
    # land), `dungeon.c 148-263 -- needs save-format` (the bones /
    # ledger / save-restore half), `dungeon.c 1143-1171 -- needs
    # portal` (fixup_level_locations' knox branch reposition) and
    # `dungeon.c 1147-1152 -- needs roles` (the x- prefix quest
    # substitution).  Rows 1688 -> 1692.
    # Wave 183 (PLAN-SPLEV phase 8 part 2: the branch stairs /
    # portals, core/mklev.py's place_branch + mkportal, core/stairs.py's
    # tolev-driven go_stairs) CLOSED ONE row -- `dungeon.c 1507-1554 --
    # needs portal` (next_level / prev_level's branch-aware
    # destinations are LIVE: the stairway's tolev drives the
    # transition) -- and REWORDed `dungeon.c 1143-1171 -- needs
    # portal` (the knox reposition now names mk_knox_portal, mklev.c
    # 2628-2663, as its machinery).  The token stays STANDING (the
    # reworded knox row still carries it); rows 1692 -> 1691.
    # Wave 184 (PLAN-SPLEV phase 9: the fillers and mazes,
    # core/mkmaze.py + core/des.py's mazewalk / level_init maze arms)
    # CLOSED FOUR rows -- the three `des.mazewalk` programs' rows
    # (bigrm-10 x1, minend-3 x1, castle x2, all `sp_lev.c 5779-5879 --
    # needs mazewalk`; lspo_mazewalk is LIVE now: core.des.mazewalk +
    # core.mkmaze's walkfrom / fill_empty_maze) -- and OPENED ONE in
    # core/mkmaze.py's makemaz (`mkmaze.c 1129-1195 -- needs
    # proto-registry`, the protofile naming / load_special arm; NEW
    # token): 1691 -> 1689 -> 1690 -> 1689 -> 1688.  The TOKEN count
    # stays 426 (`mazewalk` retired to LANDED_SYSTEMS, `proto-registry`
    # new).
    # Wave 196 (fixup_special's level-identity arms + baalz_fixup + the
    # bughack box + the fix_wall_spines locale fix): FOUR rows opened in
    # core/splev.py's fixup_special (the water / air level arm -- the
    # standing `sanctum-endgame`; the medusa leaderboard statues -- NEW
    # token `leaderboard`; the quest cleric's graveyard flag -- `roles`,
    # standing; the ransacked Mines' stolen_booty -- `towns`, standing):
    # 1688 -> 1692 rows, tokens 426 -> 427.
    # Wave 197 (the medusa level's leaderboard statues: core/topten.py +
    # mkobj.mk_tt_object + fixup_special's medusa arm) CLOSED that row
    # (`mkmaze.c 649-685 -- needs leaderboard`) and OPENED ONE in
    # core/topten.py (`topten.c 1438 -- needs objname`, the record's name
    # on the object -- the STANDING objname token, the des.py row's).
    # Rows 1692 -> 1692; the TOKEN count 427 -> 426 (`leaderboard`
    # retired to LANDED_SYSTEMS in the same commit).
    # Wave 198 (the monster spellcasting port: core/mcastu.py + the
    # mhitu AT_MAGC arm) CLOSED THREE rows -- the two `mhitu.c
    # 926-928 -- needs los-vision` copies (the module docstring +
    # the code site: the AT_MAGC arm is LIVE now) and the
    # `mcastu.c 1006 -- needs mcastu` row (buzzmu calls dobuzz) --
    # and OPENED 27 in the new core/mcastu.py (the deferred branches
    # of the 26 mcastu.c functions).  Rows 1692 -> 1716.  The TOKEN
    # count 426 -> 427: `mcastu` retired to LANDED_SYSTEMS (its last
    # row closed) and two new tokens entered KNOWN_NEED_TOKENS --
    # `attrib` (touch_of_death's minuhpmax / setuhpmax / adjuhploss,
    # mcast_weaken_you's losestr) and `aggravate` (the AGGRAVATION
    # spell's aggravate() call).
    # Wave 199 (the were-creature system: core/were.py, the were.c port)
    # OPENED SEVEN rows in the new module, all STANDING tokens (so the
    # TOKEN count stays 427): the howl gate's !Deaf half (`deafness`),
    # the se_canine_howl Soundeffect (`sound`), the mfrozen / mcanmove
    # half of the wake (`frozen`), mon_break_armor (`mon-worn-gear`),
    # possibly_unwield (`unwield-states`), the svc.context.mon_moving
    # guard (`move-context`) and the onscary gate (`elbereth`).  Rows
    # 1716 -> 1723.
    # Wave 200 (the minion system: core/minion.py, the minion.c port)
    # CLOSED ONE row -- `mhitu.c 955-1030 -- needs summoning` (the
    # summonmu STUB is LIVE now: msummon / were_summon / new_were) --
    # and OPENED 21 in the new core/minion.py plus THREE in core/mhitu.py
    # (the summonmu gate's cham disjunct -- `polymorph`; the were_summon
    # report's growl_sound line -- `sound`; its Deaf disjunct --
    # `deafness`), all STANDING tokens (the TOKEN count stays 427).
    # Rows 1723 - 1 + 24 = 1746.
    # Wave 201 (the worm system: core/worm.py, the worm.c port) CLOSED
    # EIGHT rows -- the four monmove wiring rows (monmove.c 1771-1772
    # the wormno not_special gate, 2059-2060 worm_move, 2072-2073
    # worm_nomove), the aggression pair (mon.c 2445-2447, TWICE: the
    # module docstring row and the _mm_aggression one), the ALLOW_TM
    # gate (mon.c 2310-2314, TWICE: the mfndpos docstring row and its
    # in-code SKIP comment) and the displacement gate (mon.c 2472) --
    # and OPENED FIVE in the new core/worm.py (save_worm / rest_worm --
    # `save-format`; detect_wsegs -- `map-display`; the two sanity
    # checks -- `wizard-debug`; the MCORPSENM reset -- `poly`), all
    # STANDING tokens (the TOKEN count stays 427).
    # Rows 1746 - 8 + 5 = 1743.
    # Wave 202 (the riding system: core/steed.py, the steed.c port) OPENED
    # 18 rows in the new module (the Wounded_legs prompt, the two
    # touch_petrifies arms, the roles/leash/underwater gates, half-damage
    # x2, unwield-states x2, the utrap-type mtrapped arm, the water/lava
    # drop, sokoban_guilt, float_down, and the steed_vs_stealth prop-system
    # row at polyself.c), all STANDING tokens (the TOKEN count stays 427).
    # Rows 1743 + 18 = 1761.
    # Wave 203 (the ball & chain: core/ball.py, the ball.c port + the
    # punish / unpunish / drag_ball / drop_ball wiring) OPENED 15 rows --
    # the 14 in the new core/ball.py (half-damage, the two swallow arms,
    # the three maybe_unhide_at arms, the nomul(0), the jerk-back arm
    # (hmon), the drop_ball trap / region / spoteffects tails, the two
    # exercise arms) and the hack.c 2984-2987 nomul(-2) in core/step.py --
    # with ONE NEW token (`spot-effects`: drop_ball's spoteffects tail) and
    # CLOSED ZERO (the ball-chain rows it narrows stayed rows: the
    # read.c 3019-3063 punish rows became `punishment-ball` rows and the
    # read.c 1599-1604 unpunish rows became `utrap-type` ones).
    # Rows 1761 + 15 = 1776, tokens 427 -> 428 (`spot-effects`).
    # Wave 205 (the attribute system: core/attrib.py) retired `attrib`
    # and opened 14 `attrib.c` rows -> 1825 rows, 428 tokens.
    # Wave 206 (the exercise call sites, part 1) CLOSED SEVEN rows and
    # opened none: lock.c 94 + 157 (picklock's exercise(A_DEX, TRUE)),
    # ball.c 1025 + 1032 (drag_down's exercise(A_STR, FALSE)),
    # steed.c 79 (use_saddle's exercise(A_WIS, FALSE)), dothrow.c 2267
    # (thitmonst's exercise(A_DEX, TRUE); the 2292 / 2296 / 2306 / 2308
    # arms rode the same row) and zap.c 4431 (zhitu's magic-missile
    # exercise(A_STR, FALSE); the 4533 / 4550 arms ride it too).
    # 1825 - 7 = 1818 rows, tokens 428.
    # Wave 207 (the exercise call sites, part 2: core/kick.py) CLOSED
    # the last 19 `exercise` rows -- dokick.c 88 (x3 rows), 866 (x2),
    # 873 (x2), 887-888, 926, 937, 943, 948, 962, 985 (x2), 1006 (x2),
    # 1076, 1095 -- so the token RETIRED to LANDED_SYSTEMS.
    # 1818 - 19 = 1799 rows, tokens 428 -> 427.
    # Wave 208 (the role system: core/role.py, the role.c port) CLOSED ONE
    # row -- steed.c 308-316 (the Role_if(PM_KNIGHT) mount-resistance
    # exemption is LIVE: core.steed._role_if_knight) -- and OPENED 18 in
    # the new module: TWELVE `role-menu` rows (the tty selection UI:
    # role_selection_prolog / role_menu_extra / genl_player_selection /
    # genl_player_setup x2 / reset_role_filtering / maybe_skip_seps /
    # plsel_startmenu / setup_rolemenu / setup_racemenu / setup_gendmenu /
    # setup_algnmenu), ONE `plname` row (plnamesuffix's genericusers
    # filter + askname), FOUR `quests` rows (role_init's quest leader /
    # guardian / nemesis fixes + godgend) and ONE `spells` row (the
    # Cleric SPE_LIGHT oc_skill write).  ONE NEW token: `role-menu` (the
    # selection UI).  1799 - 1 + 18 = 1816 rows, tokens 427 -> 428.
    # Wave 211 (the coordinate prompt: core/getpos.py, the getpos.c
    # port) OPENED 5 rows in the new module -- the prompt loop itself
    # (`getpos`, getpos.c 770-1167), the help window and the candidate
    # menu (2 `menu` rows: getpos_help / getpos_menu), the automatic
    # cursor description and the hilite selection refresh (2
    # `map-display` rows: auto_describe / getpos_sethilite's selection
    # half).  No new token.  1833 + 5 = 1838 rows, tokens 430.
    # Wave 212 (the reachable ride + the tele_restrict gates): the
    # `#ride` UI binding (ui/prompts.py's `#ride` DIRECTION question ->
    # RideCommand, console + web + game.js EXTCMD) CLOSED nothing; the
    # tele_restrict gates CLOSED FOUR rows -- monmove's tengu arm (the
    # docstring row + its `# SKIP:` code comment, monmove.c 1843-1844),
    # the minion demon_talk row (minion.c 304-305) and the stale
    # core/teleport.py docstring row for tele_restrict itself
    # (teleport.c 1950-1959, live since Wave 204).  No token moved
    # (`noteleport` still has 11 rows): 1838 -> 1834 rows, tokens 430.
    # Wave 213 (the innate abilities: attrib.c's role_abil /
    # check_innate_abil / adjabil and the role/race innate tables)
    # CLOSED THREE `roles` rows (attrib.c 788-815, 817-851, 1005-1074)
    # and RE-TOKENISED four -- innately / is_innate / from_what need the
    # prop-system's FROM_* source bits, postadjabil needs the display
    # layer's see_monsters (map-display).  No token moved (roles still
    # has 25 rows): 1834 -> 1831 rows, tokens 430.
    # Wave 214 (the `roles` sweep, part 1 -- the volley bonus): CLOSED
    # TWELVE `roles` rows -- core/throw.py's seven docstring rows
    # (dothrow.c 38-83 multishot_class_bonus, 170-172 the weakmultishot
    # role terms, 190 the class-bonus call, 193-214 the race-bow
    # switch, 230 the gnome crossbow threshold, 2131-2133 the
    # orc-vs-elf +1, 2230-2237 the elf / samurai bow) plus the three
    # `# SKIP:` code comments that duplicated three of them, and
    # core/mthrowu.py's two (mthrowu.c 241 the class-bonus call,
    # 244-250 the racial +1).  No token moved (roles still has 14
    # rows): 1831 -> 1819 rows, tokens 430.
    # ...core/lock.py's one `lock.c 634` row (the Role_if(PM_ROGUE)
    # chance bonus is live) and core/des.py's one sp_lev.c 1959-1961
    # row (the In_mines your_race re-roll is live): 1819 -> 1817 rows,
    # tokens 430.
    # ...core/getpos.py's one `getpos.c 770-1167` row (the prompt loop
    # is live -- getpos_begin / getpos_key): 1817 -> 1816 rows, tokens 430.
    # Wave 217 (the getpos pre-ask wiring) CLOSED FIVE `getpos` rows --
    # core/scrolls.py's two fire-scroll rows (the module docstring and
    # the ledger list), its stinking-cloud row, the seffect_teleportation
    # docstring row, and core/teleport.py's scrolltele row -- and
    # RE-TOKENISED the sixth (level_tele's text prompt) to a NEW token
    # `getlin`.  `getpos` retired to LANDED_SYSTEMS and left
    # KNOWN_NEED_TOKENS in the same commit: 1816 - 5 = 1811 rows,
    # tokens 430 (getpos out, getlin in).
    # Wave 218 (mcast_insects) CLOSED the one `monster-spawn` row
    # (mcastu.c 644-726) and OPENED one `hallucination` row (the
    # bogusmon() name shuffle, mcastu.c 677-678): rows and tokens
    # unchanged (monster-spawn still has other rows; hallucination is
    # a standing token) -- 1811 rows, 430 tokens.
    # Wave 219 (aggravate + rndcurse) CLOSED the two last rows of the
    # mcast_spell docstring: `mcastu.c 826-830 -- needs aggravate` and
    # `mcastu.c 831-835 -- needs cursed-items`, and OPENED five sit.c
    # rows in the new core.mcastu.rndcurse (2 `artifact`, 3 `display`).
    # `aggravate` retired to LANDED_SYSTEMS and left KNOWN_NEED_TOKENS
    # in the same commit (`cursed-items` still has other rows):
    # 1811 - 2 + 5 = 1814 rows, tokens 430 - 1 = 429.
    # Wave 220 (mcast_summon_mons + nasty / pick_nasty) CLOSED the
    # one `summoning` row (mcastu.c 420-447 -- the MCAST_SUMMON_MONS
    # arm is live) and OPENED one `rogue-level` row (wizard.c 549-551,
    # the Is_rogue_level uppercase-symbol re-roll in pick_nasty).
    # `summoning` retired to LANDED_SYSTEMS and left
    # KNOWN_NEED_TOKENS in the same commit: 1814 - 1 + 1 = 1814 rows
    # (net zero), tokens 429 - 1 = 428.
    # Wave 221 (mcast_disappear / HASTE_SELF / mcast_paralyze --
    # Monster.minvis / perminvis / invis_blkd / permspeed / mspeed,
    # core.worn.mon_set_minvis / mon_adjust_speed) CLOSED six rows:
    # the spell_would_be_useless 957 / 962 gates, the mcast_spell
    # 489-501 / 852-855 / 745-768 arms and worn.c 1345 (extra_pref).
    # The mcast_paralyze row re-opened narrowed (mcastu.c 764-766 --
    # the nomul tail rides the stunned counter, so only the
    # multi_reason / nomovemsg half stays): 1814 - 6 + 1 = 1809 rows,
    # tokens unchanged at 428 (invisibility / mspeed still have rows).
    # Wave 222 (the deferred mcastu tails: nomul(0) as _nomul_zero,
    # mon_spell_hits_spot + engrave.wipe_engr_at, flashburn in
    # core.zap, the fire pillar / lightning producers) CLOSED three
    # rows: mcastu.c 207 / 1001 / 1002, zap.c 5002-5003 and
    # mcastu.c 596.  `flashburn` retired to LANDED_SYSTEMS and left
    # KNOWN_NEED_TOKENS in the same commit: 1809 - 3 = 1806 rows,
    # tokens 428 - 1 = 427.  (The destroy_items / ignite_items rows
    # stay -- the item-destruction wave; the burn_away_slime rows
    # re-tokenised `burn-away-slime` -> `slime` (already a known
    # token), so the token count nets 427 - 1 = 426.)
    # Wave 223 (the item-destruction wave -- core/destroy.py:
    # destroy_items / destroyable / maybe_destroy_item /
    # inventory_resistance_check / obj_resists / ignite_items /
    # burn_floor_objects, wired into zhitm / zhitu / mcastu /
    # explode_fire / zap_over_floor): THIRTEEN rows closed -- zap.py
    # (5979-6111, trap.c 7164, 4285-4290, 4303-4304, 4377-4378,
    # 5503-5507, 5542, 4447-4452), mcastu (265, 557-561, 589) and
    # scrolls (explode.c 511-515) -- and SIX opened in destroy.py
    # (the Book of the Dead glow, potionbreathe, Ring_gone and the
    # useupf shop-billing halves, each counted in its docstring and
    # at its code site): 1806 - 13 + 6 = 1799.  Tokens UNCHANGED at
    # 426 (item-destruction stays live through throw.py 275 +
    # mcastu 280/294, re-tokenised to water, and mcastu 594,
    # re-tokenised to ironbars; display / potions / prop-system /
    # shop-billing are all standing tokens).
    # Wave 224 (the disintegration halves: core.destroy.disintegrate_mon
    # (zap.c 4737-4770), zap.zhitu's DEATH-breath disintegrate_arm wiring
    # (4480-4506) and zap._zap_disintegrate's monster gear arms
    # (4329-4352)) CLOSED four rows: the three `mon-worn-gear` rows in
    # _zap_disintegrate (4334-4336, 4337-4341, 4342-4350) and zhitu's
    # 4492 `item-destruction` row -- and OPENED two: the PM_DEATH
    # `healmon` row (zap.c 4315-4321, `riders`, standing) and
    # disintegrate_mon's `monkilled` / `xkilled` tail (zap.c 4766-4769,
    # the NEW token `kill-bookkeeping`): 1799 - 4 + 2 = 1797 rows,
    # tokens 426 -> 427 (item-destruction stays live through throw.py
    # 275; `mon-worn-gear` still has seven rows elsewhere).
    # Wave 225 (the Wave-220 review fidelity fix -- mcastu.nasty's
    # msummon(NULL) + the trylimit off-by-one) touched NO SKIP row:
    # 1797 rows, 427 tokens.
    # Wave 226 (the minvis rows Wave 221 unblocked): FOUR `invisibility`
    # rows CLOSED -- des.py 's sp_lev.c 2146-2148 (create_monster's
    # invisible attribute), shk.py's shk.c 2615 (inherits' minvis
    # clearing), mhitm.py's mhitm.c 763 (gazemm's minvis && !perceives
    # gate) and worn.py's worn.c 855-857 (the mummy-wrapping cloak
    # gate): 1797 - 4 = 1793 rows, tokens UNCHANGED at 427 (the
    # `invisibility` token still has eight rows: the hero-Invis ones
    # and the mcastu message arms).
    # Wave 227 (the mspeed wiring + the nomul home: mcalcmove's MSLOW /
    # MFAST arms, searches_for_item's invisibility / speed arms,
    # minstapetrify's mon_adjust_speed(-3), demon_talk's minvis arm,
    # core.hack.nomul_zero wired at every nomul(0) site): SEVENTEEN
    # rows CLOSED -- monmove (mon.c 1138-1146, muse.c 2721-2725 x2),
    # traps (trap.c 3874), minion (minion.c 280-283, 287-296), mthrowu
    # (1058 x2, 1127 x2, 642-643, 1263), ball (784-785), zap (4972,
    # 5004), teleport (539) and the mcastu.c 764-766 divergence:
    # 1793 - 17 = 1776 rows, tokens 427 - 2 = 425 (`mspeed` and
    # `minvis+mspeed` retired to LANDED_SYSTEMS in the same commit;
    # `movement-multipliers` keeps ONE row -- hack.c 2984-2987's
    # nomul(-2), which needs the gm.multi counter the port has not got).
    # Wave 228 (the `roles` sweep's tail: the Cleric knowledge arms and
    # their four homes): TWELVE rows CLOSED -- the Cleric bknown write
    # pairs in core/invent.py (invent.c 3600-3601 count_buc, pickup.c
    # 538-539 allow_category), the mergable bknown guard pair
    # (invent.c 4478-4479: a no-op in the sighted branch the port
    # models), the Item.bknown comment row (invent.c 3599-3601), shk's
    # DUNCE_CAP / tourist-shirt / shirtless x4/3 (shk.c 2969-2973), the
    # charisma ladder (shk.c 2975-2986), fixup_special's quest-cleric
    # graveyard flag (mkmaze.c 686-688), the x- quest-proto substitution
    # (dungeon.c 1147-1152) and tut-1's u.role read (nhlua.c 2006-2008)
    # -- and the TWO `roles+justpicked` rows RE-TOKENISED to `justpicked`
    # (the Cleric half landed; C's pickup_prev counter is still open):
    # 1776 - 12 = 1764 rows, tokens 425 - 3 = 422 (`roles`,
    # `roles+justpicked` and `charisma` left KNOWN_NEED_TOKENS; `roles`
    # and `charisma` entered LANDED_SYSTEMS).
    # Wave 229 (the justpicked state: Item.pickup_prev): FOUR rows CLOSED
    # -- the two tally_BUCX jcp rows (invent.c 3642-3643, the module
    # docstring list + the tally_bucx docstring) and the two
    # allow_category 'P' filter rows (pickup.c 588-589, the module
    # docstring list + the allow_category docstring): 1764 - 4 = 1760
    # rows, tokens 422 - 1 = 421 (`justpicked` left KNOWN_NEED_TOKENS and
    # entered LANDED_SYSTEMS in the same commit).
    # Wave 230 (the movement multiplier: World.multi / multi_reason /
    # nomovemsg -- C's gm.multi / gm.multi_reason / gn.nomovemsg): SEVEN
    # rows CLOSED -- the LAST `movement-multipliers` row (hack.c
    # 2984-2987, core/step.py's ball-drag nomul(-2)), the FIVE `multi`
    # rows (mhitu.c 873-881 x2 docstring + x2 code comment -- the
    # breamu / spitmu `nomul(0)` the callees already run through
    # core.hack.nomul_zero -- and allmain.c 684-685's reached_full
    # interrupt_multi in core/rules.py) and the `multi-turn-stun` row
    # (priest.c 531-535's frightened-to-death nomul(-3)): 1760 - 7 =
    # 1753 rows, tokens 421 - 3 = 418 (`movement-multipliers`, `multi`
    # and `multi-turn-stun` left KNOWN_NEED_TOKENS and entered
    # LANDED_SYSTEMS in the same commit; `multi-turn` keeps its one
    # detect.py row -- the crystal ball's gazing delay).
    # Wave 231 (the crystal-ball parity wave: use_crystal_ball restructured
    # to C's detect.c 1205-1368 shape -- the Hallucination arm's nomul +
    # psychedelic ladder, the prompt / quitchar gate, the "peer into" line
    # and the gazing delay's nomul(-rnd(charged ? 10 : 2)) with C's
    # multi_reason and the silent nomovemsg, the uncharged arm; plus two
    # C-fidelity fixes: C's rnd(oops) > ACURR(A_INT) gate (the port's
    # rn2(oops) >= INT -- it was `>`), and crystal_ball_vision's tail,
    # which fires on C's NON-ZERO ret (nothing detected)).  ONE row
    # closed -- the `multi-turn` row (detect.c 1313-1315) -- and ONE
    # added: the poly_gender() word of the psychedelic ladder's second
    # case (`hero-gender`, detect.c 1274-1275): 1753 rows stand, tokens
    # 418 - 1 = 417 (`multi-turn` left KNOWN_NEED_TOKENS and entered
    # LANDED_SYSTEMS in the same commit).
    # Wave 232 (the hero-invisibility state: core.props.hero_invis --
    # has_property(hero, Prop.INVIS), the intrinsic / worn half -- wired
    # into shk's u_entered_shop "senses your presence" head and
    # block_door's "senses your motion", plus vision.m_can_see_u's
    # C's (!Invis || perceives(m->data))): ONE row closed (shk.c
    # 5838-5839) and the two shk.c 799-809 rows re-tokenised from
    # `invisibility` to `deafness` (the port's head is live; only the
    # 804-807 Deaf alternate is deferred): 1753 - 1 = 1752 rows, tokens
    # 417 stand (`invisibility` keeps four rows: monmove's should_see
    # pair and the two mcastu message arms).
    # Wave 233 (the hero-position memory: Monster.mux / Monster.muy +
    # core.monmove.set_apparxy (monmove.c 2199-2268), wired at m_move's
    # own call site 1763, plus the `should_see` test 1863-1865 that
    # reads it): SIX rows CLOSED -- the module docstring's mux/muy
    # divergence row (monmove.c 1857-1858), the `should_see` row
    # (1863-1865), the TWO `1882-1890` track-rewrite gate rows (the
    # mmove docstring + the code comment) and the TWO `2024` mux-muy
    # disjunct rows -- the `invisibility` row 1868-1870 is RE-TOKENISED
    # to `hero-disguise` (the Invis half is live now; the is_obj_mappear
    # / u.uundetected disjuncts stay), and FIVE rows added: the two new
    # set_apparxy rows (2213 `swallow` -- u.ustuck; 2220-2229
    # `displacement` -- C's Displaced), can_ooze's stuff_prevents_passage
    # row (`monster-items`, monmove.c 2320-2355) and can_fog's
    # is_vampshifter row (`poly`, 2369-2370) plus the re-tokenised
    # hero-disguise row: 1752 - 6 + 4 = 1750 rows, tokens 417 stand
    # (`hero-position-memory` keeps the mthrowu.c 1255-1259 URETREATING
    # row -- that one waits on `u.ux0`, the HERO's previous square).
    # Wave 234 (the mcastu invisibility message arms: cursetxt 70-71 /
    # castmu 220-221 over the Wave-233 mux/muy memory -- the shared
    # _invis_misdirected predicate): TWO rows re-tokenised
    # `invisibility` -> `hero-disguise` (the Displaced / is_obj_mappear
    # / u.uundetected remainders); 1750 rows and 417 tokens stand.
    # Wave 235 (You.ux0 / uy0 + the mthrowu URETREATING roll): ONE row
    # closed (mthrowu.c 1255-1259) and the `hero-position-memory` token
    # RETIRED (out of KNOWN_NEED_TOKENS, into LANDED_SYSTEMS in the
    # same commit): 1750 - 1 = 1749 rows, tokens 417 - 1 = 416.
    # Wave 236 (the hero-weapon damage pipeline -- core/uhitm.py's
    # hitum -> known_hitum -> hmon -> hmon_hitmon family, an
    # effect-yielding producer under core.rules.run_effects): 17 rows
    # CLOSED (hitum 757-815, known_hitum 586-646, hmon 818-834,
    # hmon_hitmon_barehands 837-882, hmon_hitmon_weapon_ranged 884-917,
    # hmon_hitmon_weapon_melee 933-1067, hmon_hitmon_weapon 1069-1092,
    # hmon_hitmon_do_hit 1386-1433, hmon_hitmon_dmg_recalc 1435-1507,
    # hmon_hitmon_stagger 1569-1585, hmon_hitmon_msg_hit 1636-1660,
    # hmon_hitmon_msg_silver 1662-1699, hmon_hitmon_msg_lightobj
    # 1701-1730, hmon_hitmon 1753-1935, double_punch 735-754, missum
    # 5197-5214, shade_aware 1991-2011) and 26 rows OPENED (the
    # sub-arms that stay deferred inside the ported functions -- all
    # standing tokens): 1749 - 17 + 26 = 1758 rows, tokens 416 stand.
    # Wave 238 (the elemental mhitm arms -- core/adarms.py's _ad_fire /
    # _ad_cold / _ad_elec, uhitm.c 2520-2739's mhitm half, plus
    # mondata.on_fire and monmove.golemeffects): THREE rows CLOSED (the
    # fire / cold / elec `mhitm-ad` rows in core/uhitm.py) and TWO rows
    # OPENED in core/adarms.py's docstring for the disjuncts the port
    # still defers (both standing tokens: `resistances` for the
    # defended() dragon-scales / artifact test, `display` for the
    # shieldeff flash): 1730 - 3 + 2 = 1729 rows, tokens 415 stand.
    # Wave 239 (the mhitm-ad status pair + the negation message --
    # core/adarms.py's _ad_slow / _ad_tlpt, uhitm.c 3651-3687 / 2858-2955
    # mhitm halves, and mgc_atk_negated's `verbosely` "avoids harm."
    # line, C 90-95, wired at the five C-TRUE call sites plys / drli /
    # fire / cold / elec): TWO rows CLOSED (the slow / tlpt `mhitm-ad`
    # rows in core/uhitm.py) and ONE row OPENED in core/adarms.py's
    # docstring for the slow arm's deferred ``defended(mdef, AD_SLOW)``
    # gate (a standing token, `resistances`): 1729 - 2 + 1 = 1728 rows,
    # tokens 415 stand.
    # Wave 240 (the curse arm -- core/adarms.py's _ad_curs, uhitm.c
    # 3014-3096's mhitm half): ONE `mhitm-ad` row CLOSED (the curs row
    # in core/uhitm.py) and TWO rows OPENED in core/adarms.py's
    # docstring for the disjuncts the port still defers (both standing
    # tokens: `deafness` for the !Deaf gate around the laughter lines,
    # `pet-sadness` for the mtame gloom line): 1728 - 1 + 2 = 1729
    # rows, tokens 415 stand.
    # Wave 241 (the polymorph arm -- core/adarms.py's _ad_poly +
    # _mon_poly, uhitm.c 3728-3774's mhitm half with mon_poly,
    # mhitm.c 1121-1207): ONE `mhitm-ad` row CLOSED (the poly row in
    # core/uhitm.py) and FOUR rows OPENED in core/adarms.py's docstring
    # for the disjuncts the port still defers: `display` (the
    # resists_magm shieldeff flash, mhitm.c 1152-1153), `resistances`
    # (the resist(WAND_CLASS, TELL) lottery, 1154-1156), the NEW token
    # `cham` (the mdef->cham == NON_PM / pm_to_cham system-shock gate,
    # 1157-1158) and `hero-weapon` (the arm's uhitm / mhitu halves,
    # 3736-3763): 1729 - 1 + 4 = 1732 rows, tokens 415 + 1 = 416.
    # Wave 242 (the slime arm -- core/adarms.py's _ad_slim, uhitm.c
    # 3525-3600's mhitm half over the newcham machinery): ONE `mhitm-ad`
    # row CLOSED (the slim row in core/uhitm.py) and TWO rows OPENED in
    # core/adarms.py's docstring for the disjuncts the port still defers
    # (both standing tokens: `hero-weapon` for the arm's mhitu half,
    # 3553-3574, `vision` for the ncflags canseemon half, 3583): 1732 -
    # 1 + 2 = 1733 rows, tokens 416 stand.
    # Wave 243 (the energy-drain arm -- core/adarms.py's _ad_dren over
    # xdrainenergym, mhitm.c 1459-1470): ONE `mhitm-ad` row CLOSED (the
    # dren row in core/uhitm.py); NO rows opened (the arm's uhitm / mhitu
    # halves ride the standing `hero-weapon` rows, and the helper's Pw /
    # spellbook side is the hero `energy` system, also standing):
    # 1733 - 1 = 1732 rows, tokens 416 stand.
    # Wave 244 (the stoning arm's mhitu half + do_stone_u --
    # core/adarms.py's _ad_ston mdef.is_hero branch over core/uhitm.py's
    # do_stone_u, uhitm.c 4212-4253 / 3923-3942, with the Stoned state
    # (Monster.stoned + rules.apply_stoned / _tick_stoned)):
    # ONE `mhitm-ad` row CLOSED (the do_stone_u row in core/uhitm.py);
    # NO rows opened (the !Deaf gates around the cough / hiss lines are
    # inert -- the port has no deaf state, the same reduction as the
    # curs arm's; the new moon / glare arms are live):
    # 1732 - 1 = 1731 rows, tokens 416 stand.
    # Wave 245 (the brain-eating arm -- core/adarms.py's _ad_drin, ALL
    # THREE halves (uhitm.c 3167-3303) over the new core/eat.py
    # eat_brains (eat.c 606-759), with the HitmonData.skipdrin field
    # (C's gs.skipdrin) and the mattackm loop gate (mhitm.c 387-388)):
    # TWO rows CLOSED (the drin row in core/uhitm.py + the mhitm.c 372
    # gs.skipdrin row -- the `mind-flayer` token's LAST row, so the
    # token leaves KNOWN_NEED_TOKENS in the same commit) and FIVE rows
    # OPENED in core/adarms.py's docstring for the disjuncts the port
    # still defers (all standing tokens: `mdefend` for the uhitm
    # half's m_slips_free + defender-helmet block, 3204-3212;
    # `lifesaving` for the uhitm / mhitm halves' lifsav amulet reads +
    # consumed-amulet skipdrin tails, 3213-3220 / 3299-3301;
    # `resistances` for the mhitu half's defends disjunct, 3225;
    # `spells` for the mhitu half's losespells, 3265): 1731 - 2 + 5 =
    # 1734 rows, tokens 416 - 1 = 415.
    # Wave 246 (the gold-stealing arm -- core/adarms.py's _ad_sgld, ALL
    # THREE halves (uhitm.c 2789-2855) over the new core/steal.py
    # stealgold / somegold, steal.c 13-116): ONE `mhitm-ad` row CLOSED
    # (the sgld row in core/uhitm.py); NO rows opened (the arm's halves
    # are complete -- C's disp.botl redraw and body_part table are the
    # module docstring's named divergences, not ledger rows): 1734 - 1 =
    # 1733 rows, tokens 415 stand.
    # Wave 247 (the digestion arm -- core/adarms.py's _ad_dgst, ALL
    # THREE halves (uhitm.c 4491-4567) over the local corpse_chance
    # (mon.c 3184-3254, non-swallowed half), plus the mdamagem
    # post-death chain mhitm.c 1096-1116 as core/adarms.
    # _digestion_tail wired into _mdamagem with the unconditional
    # grow_up tail): THREE rows CLOSED (the dgst row in core/uhitm.py
    # + the mhitm.c 1098-1116 row in BOTH docstring copies of
    # core/mhitm.py) and SEVEN rows OPENED in core/adarms.py's
    # docstring for the disjuncts the port still defers (standing
    # tokens: `setvoice` (uhitm.c 4530-4534), `lifesaving` (4538-4539),
    # `lich-quests` (mon.c 3197-3202), `swallow` (3214-3236), `cham`
    # (mhitm.c 1099-1100), `prop-system` (1111); the ONE new token
    # `level-specific-nocorpse` (mon.c 3246-3247) joins
    # KNOWN_NEED_TOKENS in the same commit): 1733 - 3 + 7 = 1737 rows,
    # tokens 415 + 1 = 416.
    # Wave 248 (the seduction-arm family -- core/adarms.py's _ad_sedu /
    # _ad_ssex, uhitm.c 4622-4779, over the NEW core/traps.mselftouch +
    # the mthrowu possibly_unwield / mwepgone).  TWO ledger steps, both
    # in this wave:
    # (a) the mthrowu checkpoint: the TWO weapon.c rows in
    #     core/mthrowu.py CLOSE (mwepgone 938 / possibly_unwield 747)
    #     and ONE `unwield-states` row OPENS (the !AT_WEAP drop arm,
    #     weapon.c 761-777): net -1 row, tokens stand (1737 -> 1736);
    # (b) the adarms close-out: the TWO `mhitm-ad` rows in
    #     core/uhitm.py CLOSE (sedu 4622-4748 + ssex 4750-4779) and the
    #     `mhitm-ad` token RETIRES (its last rows -- out of
    #     KNOWN_NEED_TOKENS in the same commit); FOUR `seduction` rows
    #     OPEN in core/adarms.py (the uhitm half's steal_it, the mhitu
    #     half's steal() ladder, the steal.c 342-614 machinery row and
    #     the ssex SYSOPT_SEDUCE arm): net 1736 - 2 + 4 = 1738 rows,
    #     tokens 416 - 1 = 415.
    # RECOUNTED STRICTLY (the scanner sees 1738 rows / 415 tokens).
    # Wave 249 (the martial() family -- core/kick.py: the three-term
    # `martial()` macro's nine LIVE sites: kickdmg's damage bonus +
    # P_MARTIAL_ARTS pick + reel-back hop + use_skill, the clumsy
    # no-damage `goto doit` rescue, the block coin's
    # rn2(martial() ? 5 : 3), the object's + rnd(3) range, the Thump
    # rescue, kick_dumb's success term, kick_door's + ACURR(A_DEX)):
    # 18 rows CLOSED, 3 RE-TOKENISED (the 616 / 657 / 665 rows live
    # inside the comes-loose / container-impact named-skip branches --
    # they stay `martial`-tokenised there): net 1738 - 18 = 1720
    # rows; the `martial` token STAYS (its 3 rows are the branch
    # duplicates), tokens 415 stand.
    # RECOUNTED STRICTLY (the scanner sees 1720 rows / 415 tokens).
    # Wave 250 (the swallow system -- core/mhitu.py's gulpmu / expels /
    # gulp_blnd_check / mdamageu + core/steed.py's set_ustuck / unstuck
    # + core/mhitm.py's _engulf_target hero halves + core/uhitm.py's
    # gulpum): the uhitm.c 4957-5195 `swallow` row CLOSES and SEVEN
    # rows OPEN in core/uhitm.py for the arms the port still defers
    # (the standing `lit-object` / `cham` / `lifesaving` / `polymorph` /
    # `slime` tokens + the ONE new token `conduct` (uhitm.c 5016-5017,
    # eating_conducts) joins KNOWN_NEED_TOKENS in the same commit; the
    # `mdamageu` token RETIRES -- its last row closed -- out of
    # KNOWN_NEED_TOKENS and into LANDED_SYSTEMS in the same commit):
    # net 1720 - 1 (the uhitm swallow row) - 4 (the mhitu rows the
    # previous session's checkpoint already closed: expels / gulp_blnd_check /
    # gulpmu / mdamageu) + 7 (the new uhitm rows) = 1722 rows, tokens
    # 415 + 1 (`conduct`) - 2 (`mdamageu` retired, the mhitu `resistances`
    # row still stands) = 414.
    # Wave 250 (the swallow system -- core.mhitu's gulpmu / expels /
    # gulp_blnd_check / mdamageu + core.uhitm's gulpum + the steed
    # set_ustuck / unstuck + the mhitm engulf gates): the mhitu rows
    # CLOSED (expels / gulp_blnd_check / gulpmu / mdamageu / the
    # dispatch arm) and the uhitm rows RE-OPENED for the arms that
    # stayed (the snuff_lit loops, the vampshifter newcham, the
    # eating_conducts call, the mlifesaver read, the corpsenm_digested
    # / afternmv writes, the make_slimed call) + the two new
    # start/end_engulf display rows: 1720 -> 1724 rows (the wave's
    # comment arithmetic was off by 2 -- RECOUNTED STRICTLY: the
    # scanner sees 1724 rows / 414 tokens; `conduct` is the one new
    # token, `mdamageu` retired).
    # Wave 251 (the swallowed-hero interactions, part 1 -- core/kick.py's
    # dokick uswallow head (dokick.c 1335-1351), core/mondata.py's
    # monstseesu / monstunseesu uswallow early-outs (mondata.c
    # 1562 / 1576), core/lock.py's pick_lock uswallow refusal (lock.c
    # 408-412), core/tame.py's seffect_taming swallowed-reader arm
    # (read.c 1686-1688), core/scrolls.py's earth-scroll containment
    # chain (read.c 1934-1935 / 2305-2308 / 2365-2368 / 2376-2377 /
    # 2398-2403) and core/mhitm.py's AT_ENGL engulfing_u arm (mhitm.c
    # 525-527)): 8 `swallow` rows CLOSED (the kick.py x2, the mondata
    # row, the lock row, the tame row, the scrolls 1934-1935 x2, the
    # mhitm row) and 2 rows RE-TOKENISED to standing tokens (the
    # scrolls 2294-2339 row -> ONE `lifesaving` row (Maybe_Half_Phys,
    # read.c 2338); the 2341-2411 row -> TWO `display` rows (the
    # map_invisible 2364 + newsym 2408)): 8 closed - 2 re-tokenised
    # + 1 new lifesaving + 1 second display row = 1724 - 6 = 1718.
    # RECOUNTED STRICTLY: the scanner sees 1718 rows / 414 tokens.
    # Wave 252 (the swallowed-hero interactions, part 2 --
    # core/teleport.py's teleds was_swallowed arm (teleport.c
    # 488-504), core/adarms.py's corpse_chance swallowed AT_BOOM arms
    # (mon.c 3214-3236, over the new World.suppress_boom containment
    # flag) + the core/uhitm.py gulpum AD_DGST driver (uhitm.c
    # 5063-5070) and core/adarms.py's mhitm dgst gate (uhitm.c
    # 4542), the core/scrolls.py death-hook containment read): 3
    # `swallow` rows CLOSED (the teleport 488-489 row, the adarms
    # 3214-3236 row, the scrolls 3214-3236 row); no new token (the
    # `swallow` token still carries its remaining rows -- the dobuzz
    # head, the monflee release / Vrock cloud): 1718 - 3 = 1715.
    # RECOUNTED STRICTLY: the scanner sees 1715 rows / 414 tokens.
    # Wave 253 (the swallowed-hero interactions, part 3 + the steed
    # heads -- core/ball.py's unplacebc_core swallowed head (ball.c
    # 149-161) + set_bc's uswallow disjunct (387), core/dogmove.py's
    # dog_goal steed head (497-498) + dog_move's steed / swallowed
    # heads (1018-1027), core/monmove.py's set_apparxy grabber
    # disjunct (2213) + _appr_computation's engulfing_u disjunct
    # (1860) + can_carry's steed arm (mon.c 2036-2037)): 7 rows CLOSED
    # (the ball 149-161 + 387, the dogmove 497-498 + 1018-1023 +
    # 1024-1027, the monmove 2213 + 1860, the mon.c 2036-2037), 1 row
    # RE-TOKENISED (the ball's water-level extraction -> `sanctum-
    # endgame`) and 1 row RE-TOKENISED + 1 NEW token (the mon.c
    # 1148-1153 gallop arm -> `steed-gallop-context`): 1715 - 8 =
    # 1707 rows by the arithmetic, but the arithmetic was wrong: the
    # mon.c 2036-2037 row sat in monmove.py's can_carry DOCSTRING and
    # its code-site twin was never a second row (one row, one
    # closure), and the ball's water-level row was RE-TOKENISED not
    # CLOSED (1715 - 7 closed = 1708).  The token count: 414 + 1 new
    # (`steed-gallop-context`) = 415 (no token retired: `swallow` /
    # `steed` / `swallowed-monster` / `sanctum-endgame` all keep
    # rows).  RECOUNTED STRICTLY (the recursive walk, 231 files):
    # 1708 rows / 415 tokens.
    # Wave 254 (the swallowed-hero interactions, part 4 --
    # core/teleport.py's u_teleport_mon engulfing_u arm (teleport.c
    # 2278-2283: the engulfer holding the hero is itself teleported --
    # the "You are no longer inside the <name>!" feedback, unstuck,
    # then rloc; C's m_into_limbo fallback is the standing no-limbo
    # reduction)): ONE `swallow` row CLOSED (the teleport 2278-2283
    # row) and NO rows opened (the arm's halves are complete -- the
    # limbo tail is the standing reduction, not a new row): 1708 - 1 =
    # 1707 rows, tokens 415 stand (the `swallow` token keeps its
    # remaining rows -- the throw.py arms, the scrolls' litroom /
    # seffect arms, the dobuzz head, the monflee release).
    # RECOUNTED STRICTLY: the scanner sees 1707 rows / 415 tokens.
    # Wave 255 (the swallowed-hero interactions, part 5 -- the throw.py
    # swallowed arms): SEVEN `swallow` rows CLOSED (dothrow.c 610
    # hitfloor -- docstring + code site, 1571-1580 throwit head --
    # docstring + code site, 2074 guaranteed_hit -- docstring + code
    # site, 2334-2356 the vanish arm -- docstring + code site, 2729-2738
    # throw_gold -- docstring + code site) and NO rows opened: 1707 - 7
    # = 1700 rows, tokens 415 stand (`swallow` KEEPS 11 live rows --
    # the mhitm _gulpmm swap, monflee's ustuck release, the scrolls'
    # litroom / seffect arms, zap's dobuzz head, throw.py's surface maw
    # arm).
    # RECOUNTED STRICTLY (the recursive walk, 231 files): 1700 rows /
    # 415 tokens.
    # Wave 256 (the swallowed-hero interactions, part 6 -- the mbodypart
    # ladder + the litroom swallowed arms + monflee's ustuck release):
    # FIVE rows CLOSED -- the scrolls module-docstring + litroom
    # docstring `read.c 2504-2542 -- needs swallow` pair (the
    # darkening uswallow arm is LIVE), the `read.c 1475-1476 -- needs
    # swallow` pair (the module-docstring + the seffect_scare_monster
    # docstring: the release rides monflee's world head) and the
    # `read.c 2543-2567 -- needs swallow` row (re-tokenised: the row
    # stays under `display` for the artifact-light walk); ONE row
    # RE-TOKENISED (the monmove.py monflee + scrolls.py
    # _monflee_untimed `monmove.c 461-530 -- needs swallow` rows ->
    # `monmove.c 521-524 -- needs gas-cloud`, the Vrock gas-cloud arm
    # only).  1700 - 5 = 1695 by the arithmetic, then the stale
    # module-ledger `read.c 2504-2542` twin (the litroom docstring's
    # row was the SECOND copy; the module-level ledger row at
    # scrolls.py 430 was stale) closed too: 1694 rows.  TOKENS 415 ->
    # 416 (`gas-cloud` NEW -- the monflee Vrock arm; `swallow` keeps
    # its 3 remaining rows: the mhitm _gulpmm swap, the throw.py
    # surface maw arm, the zap.py dobuzz head).
    # The dobuzz head row (zap.c 4816-4834) was ONE row (the dobuzz
    # docstring; no code-site twin): 1694 - 1 = 1693 rows.  TOKENS
    # 416 stand (`gas-cloud` keeps its 2 rows; `swallow` keeps 2: the
    # mhitm _gulpmm swap, the throw.py surface maw arm).
    # RECOUNTED STRICTLY (the recursive walk, 231 files): 1693 rows /
    # 416 tokens.
    # Wave 257 (the swallowed-hero interactions, part 7 -- the REVIEW.md
    # fixes + the swallow token's retirement): TWO `swallow` rows CLOSED
    # -- the throw.py `dungeon.c 1766-1770 -- needs swallow` surface maw
    # arm (the arm is LIVE) and the mhitm.py `mhitm.c 900-912 -- needs
    # swallow` gulpmm swap (a NAMED DIVERGENCE: the swap is display
    # bookkeeping only; C 909-911's mswallower window is LIVE).
    # 1693 - 2 = 1691 rows.  TOKENS 416 -> 415 (`swallow` RETIRED: its
    # last two rows closed, so it entered LANDED_SYSTEMS and left
    # KNOWN_NEED_TOKENS in the same commit; `swallowed-monster` is a
    # DIFFERENT token and keeps its 2 rows).
    # RECOUNTED STRICTLY (the recursive walk, 231 files): 1691 rows /
    # 415 tokens.
    # Wave 258 (the mimic disguise -- set_mimic_sym, quickmimic,
    # finish_meating, seemimic, the deadmimic tail and the search gate):
    # ELEVEN rows CLOSED -- TEN `mimic` rows (the types.py 1985
    # finish_meating row; the monmove module-ledger 152/153 pair + the
    # _m_consume_obj 1271/1272 pair; the monmove search-gate 1386 row --
    # module-ledger + docstring + code-site; the step.py 443 meal-tick
    # row; the dogmove quickmimic 1473-1543 row) and ONE `leash` row
    # (the dogmove mnum_leashable 1463-1471 row -- the helper is now
    # live) -- and NO rows opened (the wave left the standing `mimic`
    # token's OTHER rows -- the des.py appear_as arm, the mhitm gazemm
    # head, the kick / uhitm reveal arms -- live): 1691 - 11 = 1680
    # rows.  TOKENS 415 stand (`mimic` keeps 18 live rows and `leash`
    # keeps its own, so neither retires).
    # RECOUNTED STRICTLY (the recursive walk, 231 files): 1680 rows /
    # 415 tokens.
    # Wave 259 (the mimic-reveal queue -- the seemimic arms across
    # mthrowu / mhitm / kick / uhitm): FOURTEEN rows CLOSED -- FIVE
    # `mimic` rows (the mthrowu ohitmon 351 miss-gate + 380-381
    # seemimic pair; the mhitm module-ledger 21 40-72 row + the
    # _hitmm 655 row + the _missmm 79 row; the gazemm 746-747 row)
    # and EIGHT `hidden-monster` rows (the kickdmg 65-66 trio --
    # module-ledger + kickdmg-docstring + code site; the kick_monster
    # 164-175 trio -- module-ledger + kick_monster-docstring + code
    # site) -- PLUS ONE row RE-TOKENISED (the kick module-ledger
    # 170-172 display row: the reveal's map_invisible / newsym pair
    # stays deferred under the SAME token, so `hidden-monster` does
    # NOT retire -- its glyph-bookkeeping rows 1415-1428 / 1445 stay
    # open).  ONE `meateating` row closed (the mdisplacem 214
    # finish_meating row -- the call is LIVE) so `meateating` RETIRES
    # (entered LANDED_SYSTEMS, left KNOWN_NEED_TOKENS in the same
    # commit).  1680 - 15 = 1665 rows (the measured tree count; the
    # wave's row arithmetic is one row short -- a docstring row's
    # removal landed with a reflow -- the TREE's count is the pin).
    # TOKENS 415 -> 414 (`mimic` keeps its remaining rows -- step.py /
    # throw.py / lock.py / shk.py / des.py / monmove.py).
    # RECOUNTED STRICTLY (the recursive walk, 231 files): 1665 rows /
    # 414 tokens.
    # Wave 260 (the opoisoned state + the hero poison cluster --
    # core/uhitm.py's _hmon_hitmon_weapon_melee poison gates 1048-1066,
    # _hmon_hitmon_poison 1509-1538 and the _hmon_hitmon poison tails
    # 1897-1921, over the new Item.opoisoned field + the mkobj genesis
    # roll + the makemon orcish arrow + the u_init kit clear):
    # FIVE rows CLOSED -- the four `hero-weapon` rows (1048-1063,
    # 1064-1066, 1509-1538, 1899-1910) and the one `opoisoned` row
    # (u_init.c 1224-1225, the kit clear).  `opoisoned` does NOT retire:
    # its six mthrowu (143-146 / 403-417 / 706-710) + dogmove (629) +
    # monmove (1430 / 1528) rows stand -- those arms need the
    # poisoned() / thitu machinery, a LATER wave.
    # 1665 - 5 = 1660 rows, tokens 414 stand.
    # Wave 261 (the throwing wave -- the opoisoned cluster goes LIVE):
    # SIX rows CLOSED -- dogmove.dogfood's dog.c 1006 head, monmove
    # meatmetal's mon.c 1485 skip gate, meatobj's mon.c 1597 engulf
    # disjunct, mthrowu.ohitmon's mthrowu.c 403-417 poison arm, the
    # m_throw 745-754 hero-hit `poisoned()` arm (core/attrib.poisoned
    # landed; the stale mthrowu.c 143-146 thitu row was retired with
    # the verified C read -- thitu has NO poison arm) and the mkobj
    # 886-887 genesis roll; TWO rows OPENED -- attrib.c 345-355
    # (`score-log`, the killer-name prefix classification) and attrib.c
    # 389-390 (`gas-clouds`, the Half_gas_damage towel halving).
    # `opoisoned` RETIRES (entered LANDED_SYSTEMS, left
    # KNOWN_NEED_TOKENS in the same commit); `score-log` enters.
    # 1660 - 6 + 2 = 1656 rows, tokens 414 - 1 + 1 = 414.
    # RECOUNTED STRICTLY (the recursive walk, 231 files): 1656 rows /
    # 414 tokens.
    # Wave 268 (the first_weapon_hit family -- the never-hit-with-
    # wielded-weapon conduct): TWO rows CLOSED in core/uhitm.py --
    # `uhitm.c 616-617 -- needs hero-weapon` (the u.uconduct.weaphit
    # counter: known_hitum now increments it and restores it on the
    # Vorpal-Blade no-damage arm) and `uhitm.c 1834-1844 -- needs
    # hero-weapon` (the first_weapon_hit call: the live gate reads
    # HitmonData.weaphit and the port records the livelog line in
    # World.conduct_log; first_weapon_hit itself is no longer a stub).
    # The `conduct` token (uhitm.c 5016-5017, gulpum's eating_conducts)
    # stays -- its machinery (the food conduct) is not this wave:
    # 1656 - 2 = 1654 rows, tokens 414 stand.
    # Wave 269 (the steed joust family): FOUR rows CLOSED in
    # core/uhitm.py -- `uhitm.c 1041-1047 -- needs steed` (the joust
    # gate is live), `uhitm.c 1540-1567 -- needs hero-weapon`
    # (hmon_hitmon_jousting landed), `uhitm.c 1825-1826 -- needs
    # hero-weapon` (the jousting tail) and `uhitm.c 2097-2129 -- needs
    # steed` (joust landed); FIVE rows OPENED in core/uhitm.py --
    # `uhitm.c 1553-1563` (item-destruction, the broken-lance shatter
    # tail), `uhitm.c 1564-1565` (per-instance-monster,
    # mhurtle_to_doom), `uhitm.c 2103-2104` (fumbling), `uhitm.c
    # 2111-2112` (utrap-type, the u.utrap term) and `uhitm.c
    # 2123-2125` (item-destruction, the lance-break lottery); the
    # `steed` token does NOT retire (start_engulf / end_engulf 4930-4955
    # keep it):
    # 1654 - 4 + 5 = 1655... RECOUNTED STRICTLY: 1656 rows / 414
    # tokens (the docstring's 1553-1563 / 1564-1565 rows landed twice --
    # once in the docstring list, once at the code site -- the tree's
    # count is the pin).
    # Wave 271 (the Healer anatomy bonus wave): ONE ledger row CLOSED
    # -- the module-docstring `uhitm.c 949-952 -- needs hero-weapon`
    # (the code site carried a `(ledger row)` comment, which the
    # scanner does NOT count -- only `SKIP:`-prefixed lines are rows);
    # the Healer anatomy bonus landed (the gate reads
    # world.mon_state.mvitals[].died, whose writer is
    # rules.apply_damage's monster-death arm, mon.c 3139-3141); the
    # `hero-weapon` token does NOT retire (16 rows stand): 1653 - 1 =
    # 1652 rows (the TREE's count is the pin).
    # Wave 270 (the wet-towel + stagger-verb wave): THREE rows CLOSED in
    # core/uhitm.py -- `uhitm.c 1578-1580 -- needs hero-weapon` (the
    # stagger() verb flavour: mondata.stagger landed and the line reads
    # makeplural(stagger(...))), `uhitm.c 1825-1826 -- needs hero-weapon`
    # (the STALE jousting tail row -- Wave 269's arithmetic closed it
    # but the docstring row survived; the tail is live since then) and
    # `uhitm.c 1872-1875 -- needs hero-weapon` (the dryit wet-towel
    # tail: dry_a_towel after the hit message); the `hero-weapon` token
    # does NOT retire (21 rows stand):
    # 1656 - 3 = 1653 rows.  RECOUNTED STRICTLY (the recursive walk):
    # 1653 rows / 414 tokens.
    # Wave 272 (the misc_obj per-object arms): the OLD single row
    # `uhitm.c 1118-1383 -- needs hero-weapon` (the per-object-type hit
    # effects block) is SPLIT: its five landed arms (mirror 1130-1141,
    # corpse 1151-1176, garlic 1259-1264, pie/venom 1265-1318, acid
    # venom 1319-1340) close, and the block's two remaining arms keep
    # rows -- `uhitm.c 1142-1150` (the EXPENSIVE_CAMERA arm,
    # release_camera_demon unported) and `uhitm.c 1186-1258` (the EGG
    # arm, stale_egg unported).  Net: 1652 - 1 + 2 = 1653 rows; the
    # `hero-weapon` token keeps its rows (no retirement).
    # Wave 273 (the passive / passive_obj arms): THREE rows CLOSED --
    # the docstring `uhitm.c 789 -- needs passive` (the hitum call site;
    # the `passive` token keeps its 8 kick.py rows, no retirement),
    # `uhitm.c 5864-6120 -- needs hero-weapon` and `uhitm.c 6126-6195
    # -- needs hero-weapon` (the two big passive rows).  They SPLIT into
    # the 17 named sub-rows the port's shaped subset defers (the AD_STON
    # done_in_by, the AD_MAGM shieldeff, the five AD_PLYS paralysis /
    # reflection arms, the three ugolemeffects calls, the healmon /
    # split_mon tail, the four passive_obj mcan gates, the AD_ENCH
    # drain_item arm) + ONE in-code luck row (6051-6052).  Net:
    # 1653 - 3 + 17 + 1 = 1668 rows; RECOUNTED STRICTLY (the recursive
    # walk): 1668 rows / 414 tokens (the token set is UNCHANGED --
    # `passive` keeps its kick.py rows, the new sub-rows reuse the
    # standing paralysis / reflection / ugolemeffects / monster-spawn /
    # mon-worn-gear / item-drain / hero-weapon / luck tokens).
    # Wave 274 (the nohandglow / umconf melee-drain family): FOUR rows
    # CLOSED -- `uhitm.c 1911-1918 -- needs hero-weapon` (the umconf
    # melee arm landed: core/uhitm.py's _nohandglow + _resists_spbook +
    # the _hmon_hitmon arm), `uhitm.c 6314-6337 -- needs
    # per-instance-monster` (nohandglow itself) and the TWO
    # `read.c 1428-1449 -- needs umconf-drain` rows (scrolls.py's
    # module-docstring + ledger row; the in-code writer comment is not
    # scanner-counted).  ONE row OPENED -- `uhitm.c 1915 -- needs
    # mon-stun` (the confusion-line ``!mon->mstun`` term; the standing
    # mon-stun token).  The `umconf-drain` token's LAST TWO rows closed,
    # so it left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the
    # same commit.  Net: 1668 - 4 + 1 = 1665 rows; 414 - 1 = 413
    # tokens (`hero-weapon` and `per-instance-monster` keep their other
    # rows, no retirement).
    # Wave 275 (the mhitm_ad_stun family): ONE row CLOSED --
    # `mhitm.c 1396-1402 -- needs mon-stun` (the AD_STUN stagger arm of
    # passivemm landed: the port's stunned counter IS the mstun
    # stand-in, the stagger-verb ladder rides the line).  The
    # `mon-stun` token does NOT retire (its dogmove / monmove / kick /
    # uhitm rows stand): 1665 - 1 = 1664 rows / 413 tokens.
    # Wave 276 (the mounted kick) CLOSED the three `dokick.c 1273-1280`
    # steed rows: 1664 - 3 = 1661 rows / 413 tokens.
    # Wave 277 (PLAN-APPLY phase 0 -- the doapply skeleton,
    # core/apply.py, You.digging, is_pick_axe wired into dogmove):
    # THIRTY-EIGHT rows OPENED in core/apply.py's docstring ledger
    # (the doapply head + every not-yet-landed class, C's verified
    # spans from apply.c 4214-4426; the lock-tool branch is live and
    # mints no row).  EIGHT NEW tokens: `tin-can-opener`, `camera`,
    # `bless-removal`, `horn-of-plenty`, `light` (PLAN-APPLY §2's
    # final token list) plus `bell`, `stones`, `detect` (the
    # skeleton's use_bell / use_stone / use_stethoscope rows);
    # `leash` / `apply-branches` / `dig` already stood.  No row
    # closed.  RECOUNTED by the scanner: 1661 + 38 = 1699 rows,
    # 413 + 8 = 421 tokens.
    # Wave 278 (PLAN-APPLY phases A + D -- core/dig.py's hole machine
    # + apply.py's tin opener / lighting arms): EIGHT rows OPENED in
    # core/dig.py's docstring (the dig() occupation, use_pick_axe,
    # furniture_handled, digactualhole's tail, liquid_flow,
    # dig_up_grave, mdig_tunnel, zap_dig) and THREE in core/apply.py
    # (the use_candle candelabrum arm, use_lamp's flicker arms,
    # light_cocktail's split arms) plus the eat.c tin-occupation row;
    # THREE rows CLOSED (apply.c 4345-4349 use_lamp, 4350-4352
    # light_cocktail, 4365-4367 use_tin_opener).  EIGHT NEW tokens:
    # `dig-actual`, `dig-grave`, `dig-occ`, `fountain`, `liquid-flow`,
    # `mdig-tunnel`, `tin-occupation`, `zap-dig`; `tin-can-opener`
    # RETIRED to LANDED_SYSTEMS.  RECOUNTED: 1699 + 8 = 1707 rows,
    # 421 + 8 - 1 = 428 tokens.
    # Wave 281 (the `steed` sweep, part 2): TWO rows CLOSED -- the
    # gallop arm (mon.c 1148-1153, mcalcmove's world-gated arm) and
    # gold_detect's steedgold (detect.c 351-400, the steed-carrier /
    # gold-golem / feeling ladder) -- and FIVE re-tokenised (dogmove's
    # forced domonnoise -> setvoice, throw's dz>0 potionhit -> potions,
    # start/end_engulf's display halves -> display, the poly-trap
    # VIASITTING half -> the NEW token `sit`): the `steed` token's last
    # row is gone, so it retires to LANDED_SYSTEMS in the same commit
    # and `steed-gallop-context` goes with it.  RECOUNTED: 1696 - 2 =
    # 1694 rows, 432 - 2 + 1 = 431 tokens.
    # Wave 282 (the `martial` rows): the comes-loose branch (615-647)
    # and the box arm (650-676) LANDED -- the three `martial` rows
    # (616 / 657 / 665) close and the `comes-loose` /
    # `container-impact` tokens retire with their last rows, replaced
    # by four `shop-billing` / `zombies` / `chest-trap` rows + one
    # `shop-billing` row in _container_impact_dmg: RECOUNTED: 1694 - 5
    # + 5 = 1694 rows, 431 - 3 = 428 tokens.
    # Wave 283 (the `potionhit` port): the six `potions` rows close
    # (throw's toss_up / steed, mthrowu's ohitmon / hero-branch,
    # throw's thitmonst) and potions.py opens 22 rows for the
    # switch's named halves (7 new tokens: acid, bhitm, healmon,
    # pestilence, potionbreathe, saddle-glow, sleep): RECOUNTED:
    # 1694 - 6 + 22 = 1710... scanner: 1716 rows, 428 + 7 = 435
    # tokens (the `potions` token keeps its potionbreathe rows).
    # Wave 284 (the potionbreathe vapour switch, potion.c 1932-2118,
    # core/potions.py): the two `potionbreathe` rows (the module
    # docstring 1906-1911 / 1932-2118) and destroy.py's zap.c 5928-5932
    # docstring row CLOSE; five sub-rows open inside the switch
    # (1910-1911 display, 2001-2004 prop-system, 2068 prop-system,
    # 2071-2079 prop-system, 2081-2082 splitting, 2111-2115 display)
    # and the `potionbreathe` token RETIRES: 1716 - 3 + 6 = 1719?
    # scanner: 1718 rows, 435 - 1 = 434 tokens (the module docstring
    # row 1910-1911 was a re-token of the closed 1906-1911 row, not a
    # net gain, and one of the six sub-rows re-tokenised the closed
    # 1932-2118 row's span).
    # Wave 285 (the zap_over_floor damage-type switch, zap.c 5176-5388,
    # core/zap.py): the five `water` / `ironbars` terrain rows close and
    # re-open as `melt-ice` / `waterlevel` tails -- the row count holds
    # at 1718 and the token count grows by two: 434 + 2 = 436.
    # Wave 286 (the hero displacement, core/props.py hero_displaced):
    # five rows close -- set_apparxy's notthere row, castmu's 223-224
    # row, priest.c 200-201, shk.c 4920-4921, and the mfndpos pair
    # (2273-2280 + 2283-2286 merged into ONE elbereth row); cursetxt's
    # 72-76 row narrows to 72-73 in place: 1718 - 5 = 1713 rows, and
    # the `displaced` / `displacement` tokens RETIRE: 436 - 2 = 434.
    # Wave 287 (the hero-disguise state, You.uundetected + the hero's
    # m_ap_type / mappearance through core.glyph.is_obj_mappear): the
    # four `hero-disguise` rows close -- mcastu.c 72-73 (cursetxt),
    # monmove.c 1869-1870 (the appr reset) and the two mthrowu.c
    # 1386-1387 rows (module docstring + the m_lined_up docstring):
    # 1713 - 4 = 1709 rows, and the `hero-disguise` token RETIRES:
    # 434 - 1 = 433.
    # Wave 288 (core/options.py -- the option table + rc parser
    # skeleton): the `options` token's rows close -- invent's two
    # ParanoidAutoAll rows, throw's dothrow.c 511-528 row (re-tokenised
    # to `command-queue`), u_init's discover row, tut-1's three
    # nh.parse_config rows, botl's 480-615 weapon/armor row
    # (re-tokenised to `windowport`) and botl's eight hilite rows
    # (re-tokenised to `status-hilite` / `status-updates`) -- and
    # the token RETIRES (433 - 1), four new tokens entering
    # (`options-table`, `windowport`, `status-hilite`,
    # `status-updates`): 1709 - 1 = 1708 rows, 433 + 3 = 436 tokens.
    # The Wave-286 review fix: ONE row OPENED -- `priest.c 212-213 --
    # needs invisibility` (pri_move's `else if (Invis) avoid = FALSE`
    # arm: the docstring claimed "no hero invisibility", but
    # core.props.hero_invis has been live since Wave 234, so the arm is
    # a one-line wiring job and gets the row it should always have had).
    # The token already stands (potions x2, worn x1): 1708 + 1 = 1709
    # rows / 436 tokens.
    # The Waves 282-285 review fix: ONE row CLOSED -- the
    # `SKIP: zap.c 5350-5356 -- needs gas-clouds` row in
    # core/zap.py's `_zap_poison_gas` docstring, which contradicted
    # the same file's TERRAIN_ZAPS table (Wave 285 made that 1x1 cloud
    # placement live); the token stays (monmove's gas-clouds row):
    # 1709 - 1 = 1708 rows / 436 tokens.
    # PLAN-ITEMS phase 0 (the group's to-do list -- the ledger truth of
    # gap-matrix row 9, every span verified against
    # nethack_index/symbols/*.json): rows OPENED across the group's
    # nine files (the new module core/write.py carries the four
    # `write-command` home rows), and SEVEN new tokens (`disco-list`,
    # `spell-menu`, `spell-targeting`, `book-text`, `write-command`,
    # `item-sanity`, `pudding-merge`, all entered in
    # KNOWN_NEED_TOKENS in the same commit): 1708 -> 1805 rows,
    # 436 -> 443 tokens.  Comments-only marking wave -- no mutation
    # check (the house rule).
    # PLAN-ITEMS phase P (the getlin text question + the level_tele
    # controlled arm): the `SKIP: teleport.c 1190-1291 -- needs getlin`
    # row CLOSED (the last `getlin` row in core/teleport.py; the token
    # stays -- core/scrolls.py's do_stinking_cloud row still carries
    # it), and rows OPENED: teleport.c's dotele vault line
    # (`vault-teleport`), level_tele's named skips inside the ported
    # controlled arm (buried-ball / next_to_u / heaven / quests --
    # standing tokens), lev_by_name's four (mapseen / levname /
    # visited-levels / branch-visited) and get_level's branch-walk
    # (the last four NEW tokens): 1805 -> 1812 rows, 443 -> 448
    # tokens (the tree's count is the pin).
    # PLAN-ITEMS phase A tails (the potion quaff ladder's leftovers --
    # core/potions.py): the restore_ability / water / oil / speed /
    # enlightenment / see_invisible / acid / invisibility tails landed
    # and the `attrib-exercise` token's BOTH rows closed (the token
    # left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the same
    # commit); rows CLOSED: the 8 phase-A named-skip rows whose arms
    # landed + the dopotion disclosure row's feel half; rows OPENED:
    # the 6 new named skips (the do_enlightenment_effect / speed_up /
    # burn_away_slime / trycall / display-half tails): 1837 -> 1828
    # rows, 450 -> 449 tokens (the tree's count is the pin).
    # PLAN-ITEMS phase B (the dip / mix half -- core/potions.py's
    # mixtype / potion_dip / H2Opotion_dip / dodip / dip_into + the
    # alchemic blast): the stale `prop-system` docstring row for the
    # dip / mix half CLOSED (the half landed; its per-arm named skips
    # are the new rows below); rows OPENED: 14 (the water_damage /
    # poly / display / shop-billing / lamp-state / burning /
    # zap-explode / fountain / prop-system tails of the dip arms):
    # 1828 -> 1841 rows, 449 tokens (every token standing -- prop-
    # system keeps its 8 other rows).
    # PLAN-ITEMS phase C (the spellbook / memory / menu half --
    # core/spells.py's spell memory + menu formatters and
    # core/scrolls.py's study_book / learn / cursed_book /
    # confused_book / deadbook): 13 rows CLOSED (the spell.c
    # memory block -- spell_idx / known_spell / num_spells /
    # initialspell / force_learn_spell / losespells /
    # spellretention / spelltypemnemonic -- plus the menu
    # formatter half spell_cmp / sortspells / show_spells, and
    # the read.c study + book arms): 1841 -> 1828 rows;
    # tokens unchanged (449 -- `spells` keeps its 2 rows,
    # `spell-menu` its interactive cast-menu row).
    # PLAN-ITEMS phase I (the discoveries listing -- core/o_init.py's
    # discoveries_lines / disco_fmt_uniq / oclass_to_name /
    # get_sortdisco + the DISCO_ORDER_LET sort machinery): 6 rows
    # CLOSED (the six `disco-list` rows of the module docstring --
    # the token's LAST rows, so it left KNOWN_NEED_TOKENS in the
    # same commit) and 1 opened (`sortloot`, the sortloot_descr
    # 566-591 key the port has no loot_classify for): 1828 -> 1823
    # rows, 449 tokens (the `sortloot` row REPLACES `disco-list`'s --
    # the token count stays 449).
    # PLAN-ITEMS phase G (the magic marker's write ladder --
    # core/write.py's cost / write_ok / dowrite / new_book_description
    # + the apply.c 4362-4364 routing): 5 rows CLOSED (the four
    # `write-command` home rows of core/write.py -- the token's LAST
    # rows, so it left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in
    # the same commit -- plus the `engrave` row at apply.py:82) and 3
    # opened (the write.c named skips: check_unpaid / shop-billing,
    # svp.plname / plname, hold_another_object / the NEW token
    # `hold-another-object`): 1823 -> 1821 rows, 449 tokens
    # (`write-command` retired, `hold-another-object` entered -- the
    # token count is unchanged).
    # PLAN-ITEMS phase F wave F1 (engrave.c's gates + the small half --
    # core/engrave.py's can_reach_floor / cant_reach_floor / sengr_at /
    # u_wipe_engr / engr_can_be_felt / freehand / stylus_ok /
    # u_can_engrave / read_engr_at (re-homed from core/pickup.py) /
    # see_engraving / feel_engraving + core/throw.py's dothrow.c 138
    # wipe): 12 rows CLOSED (the 11 engrave rows whose arms landed +
    # the dothrow.c 138 row) and 0 opened: 1821 -> 1809 rows, 449
    # tokens (the `engrave` token keeps its 3 remaining rows --
    # doengrave / engrave / the ctx helpers, F2 -- so it does not
    # retire yet).
    # PLAN-ITEMS phase F wave F2 (the engrave command -- core/engrave.py's
    # doengrave + the engrave occupation + the ctx helpers, wired as
    # EngraveCommand with the `E` key in both front-ends): the `engrave`
    # token's LAST 3 rows CLOSED (engrave.c 961-1285 / 1288-1515 /
    # 545-931) and 2 opened (the doengrave altar / grave arms' named
    # skips: engrave.c 1022 `prayer` / altar_wrath and 1030-1036 `grave`
    # / disturb_grave -- both standing tokens): 1809 -> 1808 rows,
    # 449 -> 448 tokens -- `engrave` left KNOWN_NEED_TOKENS and its
    # LANDED_SYSTEMS entry (core/engrave.py) is now the oracle for the
    # closed rows.
    # PLAN-ITEMS phase D (spell.c's cast path + the 5.0 spells):
    # percent_success + skill_based_spellbook_id (2 spells.py rows),
    # rejectcasting + docast (1), the 5.0 spells (1) and
    # spell_hit_bonus (zap.py's last spell-skill row, plus the row
    # split out of 786-829 for dowizcast) CLOSED -- 5 rows net, and
    # 2 opened (the can_chant / chain-lightning uswallow arms):
    # 1808 -> 1804 rows; `spell-skill` retired, `chant` added and
    # `swallow` waited-for again: 448 -> 449 tokens.
    # PLAN-ITEMS phase D2 (the aimed spells -- spell.c 1606-1757):
    # the last `spell-targeting` row (spell_aim_step /
    # can_center_spell_location / display_spell_target_positions /
    # throwspell / tport_spell, over core.getpos, plus the skilled
    # fireball arm's throwspell / _fireball_burst) CLOSED, and no
    # rows opened: 1804 -> 1803 rows; `spell-targeting` retired to
    # LANDED_SYSTEMS (449 -> 448 tokens).
    # PLAN-ITEMS phase E (read.c: the doread / seffects split, the
    # text tables 88-312, forget 1020-1041, the cloud highlight
    # 1088-1113, cant_revive 3112-3135): 7 rows CLOSED (the
    # forget / cloud / cant_revive / text-table / cap_spe /
    # charge_ok rows and the 330-648 row, replaced by 2 narrower
    # rows -- the pre-seffects arms 365-577 and the disclosure
    # 628-642): 1803 - 7 + 2 = 1798 rows; `book-text` and `cloud`
    # retired (their last rows closed), `read-arms` entered:
    # 448 -> 447 tokens.
    # PLAN-EQUIPMENT phase 0 (the ledger truth for gap-matrix row 10):
    # 50 rows opened in the NEW core/do_name.py (do_name.c's 57
    # functions minus the ported obj_pmname and the 6 Python-native
    # name-buffer divergences; 13 name-command, 24 mon-nam, 13 of the
    # NEW token namegen), 74 in the NEW core/artifact.py (artifact.c's
    # 76 minus the stand-ins confers_luck / permapoisoned; 72 artifacts
    # + 2 save-format), and 21 residues in core/worn.py (14 do_wear.c
    # + 7 worn.c, all verified unrowed and unported): 1798 + 145 = 1943
    # rows, 447 + 2 = 449 tokens (the NEW tokens name-command and
    # namegen).  Comments-only marking wave, no mutation check.
    # PLAN-EQUIPMENT phase A1 (the property write half -- You.prop_timers
    # + the writers / w_blocks / the source query in core/props.py): 3
    # rows CLOSED (attrib.c 863-877 / 879-900 / 904-1001, the innately /
    # is_innate / from_what source query): 1943 -> 1940 rows, 449 tokens.
    # Review session 2026-12-29 (the H1a/H1b-1 + EQUIPMENT A/B fix wave,
    # PLAN-REVIEW-FIX): 1 row OPENED in core/worn.py -- Blindf_off's
    # gulp_blnd_check gate (do_wear.c 1526, the standing `swallow`
    # token, so the TOKEN count is UNCHANGED): 1952 -> 1953 rows,
    # 458 tokens.
    # PLAN-ITEMS phase H wave H1b-2b (bhitm / bhito / bhitpile, the
    # beam-hit switches): 21 rows OPENED in core/zap.py -- the
    # named-skip arms of the three switches (revival / polymorph /
    # cancellation / trap-type / probe-monster / petrification /
    # boulders / boxlock) plus the two NEW tokens `mimic-reveal`
    # (the healing arm's disguised-mimic set_mimic_sym /
    # mimic_hit_msg) and `quest-art` (the knight double-damage
    # gate's u.uhave.questart half): 1969 -> 1990 rows,
    # 459 -> 461 tokens.
    # PLAN-ITEMS phase H wave H1b-2c-i (weffects, zap.c 3444-3490):
    # the 3445-3490 header row CLOSED (turned into a LANDED line) and
    # 2 narrower named-skip rows OPENED inside the new function -- the
    # zap_updown call site (3459-3460, the `weffects` token) and the
    # zap_dig call site (3473-3474, the standing `zap-dig` token): no
    # NEW tokens: 1990 - 1 + 2 = 1991 rows, 461 tokens.
    # PLAN-ITEMS phase H wave H1b-2c-ii (bhit's ZAPPED_WAND walk --
    # core/zap.py's _zap_beam + core/lock.py's doorlock): the reduced
    # walk's `apply.c 4008-4093` row CLOSED (deleted with
    # _zap_immediate) and 7 narrower named-skip rows OPENED (zap.py:
    # the zap_map call site 3933-3938 (`weffects`), the probing
    # invisible-object arm 4052-4057 (`invisible-state`), the
    # shop-door damage tail 4081-4085 (`shop-billing`); lock.py:
    # rogue-level 1137-1159, mb_trapped 1216, shop-billing 1263-1264,
    # occupation-interrupt 1267-1271 -- all standing tokens): 1991 - 1
    # + 7 = 1997 rows, 461 tokens (no NEW tokens).
    # PLAN-ITEMS phase H wave H2b (the object transform family --
    # core/transforms.py: obj_shudders / polyuse / create_polymon /
    # do_osshock / obj_unpolyable / poly_obj / stone_to_flesh_obj,
    # zap.c 1489-2126, wired into zap.py's bhito 2205-2235 +
    # 2426-2428 and bhitpile 2479 / 2498-2499): THREE rows CLOSED --
    # the zap.py module-ledger `zap.c 1518-2126 -- needs polyself`
    # row (turned into a LANDED line), the bhito `zap.c 2205-2235 --
    # needs polymorph` row and the bhito `zap.c 2426-2428 -- needs
    # petrification` row (both turned into LANDED lines) -- and NO
    # rows opened (the family's named skips -- the bypass / mail /
    # sokoban / shop-billing / timer / spbestudied / animate_statue /
    # leash arms -- are recorded as divergences in the transforms.py
    # docstring, not as ledger rows).  The `polyself` token RETIRES
    # (its last row closed: out of KNOWN_NEED_TOKENS, into
    # LANDED_SYSTEMS in the same commit); `polymorph` /
    # `petrification` keep their other rows (zap.py 263-334 /
    # 2980-3017 / 490-520 + the rest of the tree): 2001 - 3 = 1998
    # rows, 461 - 1 = 460 tokens.
    # PLAN-ITEMS phase H wave H2c (the revival family -- core/revive.py:
    # probe_objchain / probe_monster / get_obj_location /
    # get_mon_location / montraits / get_container_location /
    # zombie_can_dig / revive / revive_egg / unturn_dead /
    # unturn_you + corpse_revive_type; the bhitm 243-262 /
    # bhito 2346-2406 / zapyourself 2917-2921 call sites wired):
    # 7 rows CLOSED (the zap.py module-ledger 1170-1236 / 883-1249 /
    # 653-859 rows + the bhitm 246 registry row folded into the
    # _zap_undead_turning docstring + the zapyourself 2917-2921 /
    # bhitm 243-262 / bhito 2346-2406 rows) and 6 named-skip rows
    # OPENED in core/revive.py (revival-traits / revival-ghosts /
    # revival-names / eating / timers / shop-billing /
    # eaten-food-tables) + 1 in zap.py (svc-bypass, the bhitm
    # 256 arm); the monmove.py Rider-corpse rows RE-TOKENISED
    # `revival` -> `rider-corpse` (6 rows; `revive_corpse` itself is
    # unlanded).  The `revival` token RETIRES (out of
    # KNOWN_NEED_TOKENS, into LANDED_SYSTEMS in the same commit);
    # `rider-corpse` / `revival-traits` / `revival-ghosts` /
    # `revival-names` / `svc-bypass` are NEW: 1998 - 7 + 7 = 1998...
    # recount: 1998 - 3 (module rows) - 3 (call-site rows) + 7 (new
    # revive.py rows) + 1 (svc-bypass) = 2000 rows; 460 - 1
    # (`revival` out) + 5 (new) = 464 tokens.
    # PLAN-ITEMS H3b-1 (objnam.c 3966-4271): init / preparse /
    # parse_charges landed; TWO narrower rows opened for postparse1/2/3
    # (4273-4933) and readobjnam itself (4943-5434).  The objname token is
    # still required, so 2000 + 2 = 2002 rows and 464 tokens are unchanged.
    # PLAN-ITEMS H3b-2c (objnam.c 4699-4933): postparse2/3 landed.  The broad
    # postparse row closed and two dependency rows opened (artifacts and
    # fruitadd); 2002 - 1 + 2 = 2003 rows, 464 tokens unchanged.
    # PLAN-ITEMS H3b-3a (top-level readobjnam dispatch + creation and the
    # portable fine-tuning half): the broad readobjnam row becomes a LANDED
    # line, ten narrow dependency rows open (terrain-wishes, wish-prompt,
    # light, monster-gender, monster-state, tin-variety, objname, artifacts,
    # eating, and the mkobj glob timer).  Four tokens are new:
    # monster-gender, monster-state, terrain-wishes, wish-prompt.
    # 2003 - 1 + 10 = 2012 rows; 464 + 4 = 468 tokens.
    # PLAN-STATE phase 0 (core/timeout.py): the ordered queue, object timer
    # bookkeeping, spot queries and the step hook land.  Three narrow rows
    # open for the unported nh_timeout body, object callbacks, and save/restore;
    # all three tokens already exist: 2012 + 3 = 2015 rows, 468 tokens.
    # The same wave also landed the C mergable lamplit / timed-egg checks at
    # invent.c 4470 and 4494-4498, closing their four duplicated ledger rows:
    # 2015 - 4 = 2011 rows; tokens remain 468.
    # PLAN-STATE phase A1 (dialogue helpers + region_danger): the old
    # region-dialogue row closes, while three named rows open for the
    # remaining property countdown, fall_asleep, and do_storms.  The
    # timeout.c 587-948 marker remains for the full property loop; no partial
    # nh_timeout wrapper is wired.  The region-dialogue row closes and two new
    # rows open, so 2011 -> 2012 rows; tokens remain 468 (sleep-duration and
    # air-levels were already known).
    # PLAN-STATE phase A2a (spell-protection slice): the broad 587-948
    # marker closes and five precise deferred rows open (heads, creamed,
    # haze display, gallop/flying setup, and remaining property expiry arms).
    # The A1 fall_asleep / object-callback / storm / save rows remain:
    # 2012 - 1 + 5 = 2016 rows.  Tokens remain 468; every need is known.
    # PLAN-SAVE-RESTORE phase D (the ledger sweep): the six `save-format`
    # rows CLOSED by deletion -- artifact.py x2 (save_artifacts /
    # restore_artifacts, artifact.c 118-128 / 132-146), dungeon.py's
    # save_dungeon / restore_dungeon half (148-263), timeout.py's
    # save_timers / restore_timers (2667-2728), track.py's
    # save_track / rest_track (74-105), worm.py's save_worm / rest_worm
    # (527-568) -- the pickle in core/save.py is the serialiser, so the
    # save_* / rest_* family is never ported one by one.  The dungeon
    # row's ledger_to_dnum / ledger_to_dlev half (1412-1437) was
    # RE-TOKENISED, not deleted: one new `visited-levels` row opened
    # in its place (a live read over world.dungeons, waiting on the
    # visited-level / mapseen state its callers read through).
    # `save-format` RETIRED (out of KNOWN_NEED_TOKENS, into
    # LANDED_SYSTEMS in the same commit): 2016 - 6 + 1 = 2011 rows,
    # 468 - 1 = 467 tokens.
    # PLAN-LIGHT phase 0 (the ledger truth -- core/light.py, docstring
    # only): 27 rows OPENED, one per unported light.c function except
    # the save_light_sources / restore_light_sources pair, which the
    # pickle closes by deletion (PLAN-SAVE-RESTORE landed).  Every
    # row carries the standing `light` token (4 rows today: apply.py
    # x3, objnam.py x1), so no token is added: 2011 + 27 = 2038
    # rows; tokens remain 467.
    # PLAN-LIGHT phase A (the light-source list -- core/light.py:
    # LsSource / LightSource / new_light_source / new_light_core /
    # del_light_source / delete_ls / any_light_source, plus
    # World.light_sources): 5 rows CLOSED (light.c 61-65, 68-94,
    # 98-138, 141-165, 718-722) and none opened; every row carried
    # the standing `light` token, so no token moves: 2038 - 5 =
    # 2033 rows; tokens remain 467.
    # PLAN-LIGHT phase B1 (the TEMP_LIT sweep -- core/light.py's
    # do_light_sources, light.c 168-250): 1 row CLOSED (the
    # TEMP_LIT sweep; the IN_SIGHT switch-over split to phase B2
    # stays live through the vision STUB, not a ledger row) and
    # none opened; the row carried the standing `light` token, so
    # no token moves: 2033 - 1 = 2032 rows; tokens remain 467.
    # PLAN-LIGHT phase C (the object side -- core/light.py:
    # obj_move_light_source / snuff_light_source / obj_sheds_light
    # / obj_is_burning / obj_split_light_source /
    # obj_merge_light_sources / obj_adjust_light_radius /
    # candle_light_range, light.c 705-715, 728-838, 842-877):
    # 8 rows CLOSED and none opened; every row carried the
    # standing `light` token, so no token moves: 2032 - 8 =
    # 2024 rows; tokens remain 467.
    # PLAN-LIGHT phase D (the transient light -- core/light.py:
    # show_transient_light / transient_light_cleanup /
    # discard_flashes / find_mid / whereis_mon, light.c 256-417,
    # plus Monster.mtemplit (types.py)): 5 rows CLOSED and
    # none opened; every row carried the standing `light`
    # token, so no token moves: 2024 - 5 = 2019 rows;
    # tokens remain 467.  Then the minion.py wiring (the
    # angel's show_transient_light / xlight call site and the
    # transient_light_cleanup tail, minion.c 164-168 / 185):
    # 2 more rows CLOSED, both on the standing `lamp-state`
    # token, which still has 8 other rows, so no token moves:
    # 2019 - 2 = 2017 rows; tokens remain 467.
    # PLAN-LIGHT phase E1 (the burning lifecycle -- core/timeout.py:
    # begin_burn / end_burn / cleanup_burn / burn_object /
    # see_lamp_flicker / lantern_message, timeout.c 1344-1844,
    # plus the BURN_OBJECT dispatch in run_timers; the des.py
    # lit= floor path and the objnam.py lit-wish arm call
    # begin_burn): 2 rows CLOSED (the des.py lamp-state row and
    # the objnam.py light row) and none opened -- the blanket
    # timeout.c 980-1892 row was narrowed, not deleted: it
    # becomes the 980-1341 row (the egg / figurine /
    # slip_or_trip callbacks, still unported) while the
    # 1846-1892 do_storms row stays, a net of zero rows.
    # The closed rows carried the standing `lamp-state` / `light`
    # tokens, both of which keep other rows, so no token moves:
    # 2017 - 2 = 2015 rows; tokens remain 467.
    # PLAN-LIGHT phase E2 (the snuff -- core/apply.py's snuff_candle /
    # snuff_lit, apply.c 1474-1517, over timeout.end_burn(TRUE), with
    # the call sites wired): 10 rows CLOSED -- kick.py x2 (the two
    # dokick.c 734 copies, `snuff-candle`), throw.py x2 (dothrow.c
    # 1491 / 1874, `candles`), mthrowu.py x1 (mthrowu.c 942,
    # `candles`), mhitm.py x1 (mhitm.c 870-873, `lit-object`),
    # uhitm.py x1 (uhitm.c 4984-4987, `lit-object`), mhitu.py x1
    # (mhitu.c 1397-1402, `burning` -- the token keeps the potions.py
    # 1991 fire_damage row), and scrolls.py x2 (read.c 652-665,
    # `lamp-state` -- stripspe's oil-lamp / brass-lantern age = 0
    # tail; the token keeps its other rows): 2015 - 10 = 2005 rows.
    # THREE tokens lose their LAST row and RETIRE (out of
    # KNOWN_NEED_TOKENS, into LANDED_SYSTEMS in the same commit):
    # `snuff-candle` (kick x2), `candles` (throw x2 + mthrowu) and
    # `lit-object` (mhitm + uhitm): 467 - 3 = 464 tokens.
    # PLAN-LIGHT phase E3 (the three `light` rows in core/apply.py
    # -- use_candle's candelabrum attach arm, use_lamp's cursed-
    # flicker / oil-spill arms, light_cocktail's split1off /
    # unpaid arms): 3 rows CLOSED, 5 rows OPENED -- use_candle's
    # unpaid shop-verbalize (1448-1457, `shop-billing`), use_lamp's
    # check_unpaid (1684-1685, `shop-billing`) and candle costly-
    # spot arm (1690-1699, `shop-billing`), light_cocktail's
    # unpaid costly_spot charge (1744-1755, `shop-billing`) and
    # the split1off drop tail (1759-1765, `hold-another-object`):
    # 2005 - 3 + 5 = 2007 rows; the `light` token keeps its 8 rows
    # in core/light.py, so no token moves: tokens remain 464.
    # PLAN-LIGHT phase E4a (the last five `lamp-state` rows closed:
    # potions.py 298 / 1191 -- peffect_oil's burn_away_slime tail, now
    # core/timeout.py's burn_away_slime over rules.make_slimed;
    # potions.py 1861 -- _dip_mix case 4's mkobj random-pick +
    # fixup_oil arm, now core/mkobj.py's fixup_oil; scrolls.py 423 /
    # 1758 -- litroom's carried-lamp dousing walk, now the snuff_lit
    # walk): 5 rows CLOSED, 2 rows OPENED (the docstring + inline
    # `artifacts` rows for litroom's 2517-2522 artifact-light arm,
    # both on the standing `artifacts` token, so no token is added):
    # 2007 - 5 + 2 = 2004 rows.  `lamp-state` loses its LAST row and
    # RETIRES (out of KNOWN_NEED_TOKENS, into LANDED_SYSTEMS in the
    # same commit): 464 - 1 = 463 tokens.
    # PLAN-LIGHT phase E4b (the last `burning` row closed: potions.py's
    # burning-oil arm now calls core.destroy.fire_damage (trap.c
    # 4456-4545), whose catch_lit head (apply.c 1577-1627) lights the
    # item or the luck lottery / scroll / spellbook / potion arms
    # destroy it): 1 row CLOSED, 3 rows OPENED -- destroy.py's
    # Is_container / STATUE burning arm (`containers`), catch_lit's
    # unpaid shop arm (`shop-billing`) and its set_msg_xy floor hint
    # (`display`), all standing tokens: 2004 - 1 + 3 = 2006 rows.
    # `burning` loses its LAST row and RETIRES (out of
    # KNOWN_NEED_TOKENS, into LANDED_SYSTEMS in the same commit):
    # 463 - 1 = 462 tokens.
    # PLAN-ARTIFACTS phase 0 (the ledger truth, comments only): five
    # prose-only sites gain a real row -- mkobj.c's three mk_artifact
    # calls (the WEAPON / ARMOR lotteries 889-893 and 1098-1102, and the
    # unique-object tail 1252-1256) and objnam.c's xname find_artifact
    # discovery half (660-661) and doname's artifact "The" downcase
    # (1006-1008).  The wish path already has its rows (zap.c 6327-6436
    # in zap.py, objnam.c 4906-4915 and 5405-5415 in objnam.py) and
    # invent.py's 1828-1829 row exists, so nothing is duplicated:
    # 2006 + 5 = 2011 rows; the `artifacts` token keeps 128 rows, so
    # tokens remain 462.
    assert len(skips) == 2011 and len(tokens) == 462 and bad == [], facts


def test_every_ledger_token_is_known_and_the_known_tokens_are_used():
    """The drift tripwire for KNOWN_NEED_TOKENS (Wave 118).

    A new marker's token must be added to the tuple (deliberately --
    the tuple is the record of what the tree waits for); a known token
    that no row uses any more must be dropped (a retired machinery
    landed, or the row's spelling drifted).
    """
    mod = _load()
    skips, _bad = mod.iter_markers(ROOT)
    used = {s.need for s in skips}
    known = set(mod.KNOWN_NEED_TOKENS)
    added = sorted(used - known)
    dropped = sorted(known - used)
    assert not added and not dropped, "added=%r dropped=%r" % (added, dropped)


def test_the_oracle_map_is_sound():
    """LANDED_SYSTEMS only names machinery the tree really waits for.

    A key with no rows is a stale oracle entry (the machinery landed
    and its rows were closed); a key that is not a known token is a
    typo waiting to hide a candidate.

    Wave 144's correction (the retired-token shape): a RETIRED token
    -- anger / setmangry, the Wave-118 same-commit rule's output: the
    last row closed, the token dropped from KNOWN_NEED_TOKENS, the map
    key ENTERED -- has no rows BY DESIGN, and the old "not a known
    token" half failed it.  The two checks now read: STALE = a key
    with no rows whose token is STILL known (a live machinery whose
    rows all vanished -- drift); UNKNOWN = a key WITH rows whose token
    is NOT known (the original typo intent -- a row's spelling hides
    behind a map entry).  A retired key (no rows, not known) is sound;
    the drift tripwire's added / dropped halves guard the tuple.
    """
    mod = _load()
    skips, _bad = mod.iter_markers(ROOT)
    used = {s.need for s in skips}
    known = set(mod.KNOWN_NEED_TOKENS)
    landed = set(mod.LANDED_SYSTEMS)
    stale = sorted((landed - used) & known)
    unknown = sorted((landed & used) - known)
    assert not stale and not unknown, "stale=%r unknown=%r" % (stale, unknown)


def test_retired_finds_the_rows_whose_machinery_landed():
    """The --retired mode: synthetic rows only, no shell needed."""
    mod = _load()

    def mk(need, path, line):
        return mod.Skip(
            path=path, line=line, cfile="x.c", span="1-2", need=need, note="n"
        )

    # Wave 257: the unlanded control token moved off `swallow` (that
    # machinery LANDED -- the token entered LANDED_SYSTEMS, so the old
    # "not landed" example would now be reported as retired).
    skips = [
        mk("shop", "core/x.py", 1),
        mk("shop", "core/y.py", 2),
        mk("mimic", "core/x.py", 3),  # not landed
    ]
    retired = mod.find_retired(skips)
    assert [t for t, _, _ in retired] == ["shop"], retired
    token, rows, home = retired[0]
    assert len(rows) == 2 and rows[0].path == "core/x.py"
    assert "shk.py" in home
    text = mod.render_retired(skips)
    assert "shop (2 rows)" in text and "2 of 3 rows" in text
    assert mod.render_retired([mk("mimic", "core/x.py", 3)]) == (
        "(no SKIP: rows name landed machinery)"
    )


def test_main_retired_mode_returns_zero():
    """The --retired flag is wired into main() (the tool cannot be
    run in this environment, so the wiring is pinned here)."""
    mod = _load()
    assert mod.main(["--root", str(ROOT), "--retired"]) == 0
