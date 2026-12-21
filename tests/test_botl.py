"""Tests for core/botl.py -- the status line data model and the two tty
status lines (port of src/botl.c).

The pins are the C boundaries: the rank bands (xlev_to_rank /
rank_to_xlev), the percentage floor rule, the condition-name round trip,
the field-name aliases, and the exact text of do_statusline1 /
do_statusline2 (which ui/console.py paints).
"""

from __future__ import annotations

from conftest import make_hero, make_hero_poly, make_world
from core.botl import (
    BL_MASK_BLIND,
    BL_MASK_FOODPOIS,
    BL_MASK_SLEEPING,
    BL_MASK_SLIME,
    BL_MASK_STONE,
    BL_MASK_STRNGL,
    BLSTATS,
    CONDITION_ALIASES,
    CONDITIONS,
    CONDTESTS,
    TERRAIN_DESCR,
    BlField,
    Condition,
    bl_idx_to_fldname,
    botl_score,
    conditionbitmask2str,
    describe_level,
    do_statusline1,
    do_statusline2,
    exp_percentage,
    fldname_to_bl_indx,
    get_strength_str,
    hero_rank,
    match_str2conditionbitmask,
    max_rank_sz,
    percentage,
    rank_of,
    rank_to_xlev,
    repad_with_dashes,
    stat_cap_indx,
    stat_hunger_indx,
    str2conditionbitmask,
    xlev_to_rank,
)
from core.dungeon import endgamelevelname, init_dungeons
from core.objects import ObjClass, Prop
from core.rnd import Rng
from core.role import ROLE_WIZARD, ROLES
from core.types import DLevel, HungerState, Item, ObjectType, you


def _hero_world(**kw):
    return make_world(hero=make_hero(**kw))


# ------------------------------------------------------------
# The tables
# ------------------------------------------------------------


def test_the_field_table_is_the_27_initblstats_rows():
    """C: initblstats[MAXBLSTATS] (botl.c 703-741) -- 27 rows in C's
    array order.  C's own table puts the optional 'version' row
    BETWEEN condition and weapon, so its array slot is 23 while its
    BL_VERS id is 26 (bl_idx_to_fldname indexes the ARRAY, C's own
    reading)."""
    assert len(BLSTATS) == 27
    assert int(BlField.MAXBLSTATS) == 27
    names = [row.fldname for row in BLSTATS]
    assert names[0] == "title"
    assert names[22] == "condition"
    assert names[23] == "version"
    assert names[24] == "weapon"
    assert names[26] == "terrain"
    assert BLSTATS[23].fld == BlField.VERS
    assert BLSTATS[24].fld == BlField.WEAPON
    assert BLSTATS[26].fld == BlField.TERRAIN
    # C's array-index lookup
    assert bl_idx_to_fldname(0) == "title"
    assert bl_idx_to_fldname(18) == "hitpoints"
    assert bl_idx_to_fldname(23) == "version"
    assert bl_idx_to_fldname(26) == "terrain"
    # out of range -> C's NULL
    assert bl_idx_to_fldname(-1) is None
    assert bl_idx_to_fldname(27) is None


def test_the_pair_rows_carry_their_max_field():
    """C's INIT_BLSTATP rows: power pairs with power-max and hitpoints
    with hitpoints-max (the percentage rule reads idxmax)."""
    by_fld = {row.fldname: row for row in BLSTATS}
    assert by_fld["power"].idxmax == BlField.ENEMAX
    assert by_fld["hitpoints"].idxmax == BlField.HPMAX
    assert by_fld["experience-level"].idxmax == BlField.XP
    assert by_fld["experience"].idxmax == BlField.EXP
    # a plain row has no pair (C's -1 = BL_FLUSH)
    assert by_fld["strength"].idxmax == BlField.FLUSH


def test_the_condition_tables_are_aligned():
    """C: conditions[] (botl.c 781-813) -- 30 rows, each row's mask bit
    is 1 << its blconditions id, and the condtests[] row (botl.c
    817-850) names the same condition in the same slot."""
    assert len(CONDITIONS) == 30
    assert len(CONDTESTS) == 30
    for i, cond in enumerate(CONDITIONS):
        assert isinstance(cond, Condition)
        assert int(cond.c) == i
        assert cond.mask == 1 << i
        assert CONDTESTS[i].c == cond.c
    # the first row is the deprecated bare-hands flag; the texts are
    # the full / short / two-letter forms
    assert CONDITIONS[0].text == ("Bare", "Bar", "Bh")
    assert CONDITIONS[21].text == ("Strngl", "Stngl", "Str")


def test_the_condition_alias_groups():
    """C: condition_aliases[] (botl.c 749-776) -- six groups; 'all' is
    every mask bit, 'movement' the three travel modes."""
    aliases = dict(CONDITION_ALIASES)
    assert list(aliases) == [
        "strangled",
        "all",
        "major_troubles",
        "minor_troubles",
        "movement",
        "opt_in",
    ]
    assert aliases["all"] == (1 << 30) - 1
    assert aliases["movement"] == 0x4000 | 0x40 | 0x10000
    assert aliases["strangled"] == BL_MASK_STRNGL


def test_the_terrain_descriptions():
    """C: terrain_descr[] (botl.c 863-916) -- 47 entries; the walls are
    all 'Wall', "" is the MAX_TYPE hole, and the extra names start at
    index 39 ('Floor')."""
    assert len(TERRAIN_DESCR) == 47
    assert TERRAIN_DESCR[0] == "Stone"
    assert TERRAIN_DESCR[1] == "Wall"
    assert TERRAIN_DESCR[37] == ""
    assert TERRAIN_DESCR[39] == "Floor"
    assert TERRAIN_DESCR[42] == "Shut-door"
    assert TERRAIN_DESCR[46] == "WaterWall"


# ------------------------------------------------------------
# The rank bands (botl.c 297-415)
# ------------------------------------------------------------


def test_xlev_to_rank_bands():
    """C: xlev_to_rank (botl.c 297-311) -- 1..2=>0, 3..5=>1, 6..9=>2,
    ..., 26..29=>7, 30=>8 (and past 30 answers 8)."""
    assert [xlev_to_rank(x) for x in (1, 2)] == [0, 0]
    assert [xlev_to_rank(x) for x in (3, 5)] == [1, 1]
    assert [xlev_to_rank(x) for x in (6, 9)] == [2, 2]
    assert [xlev_to_rank(x) for x in (10, 13)] == [3, 3]
    assert [xlev_to_rank(x) for x in (26, 29)] == [7, 7]
    assert xlev_to_rank(30) == 8
    assert xlev_to_rank(40) == 8


def test_rank_to_xlev_low_ends():
    """C: rank_to_xlev (botl.c 313-329) -- the LOW end of each band."""
    assert [rank_to_xlev(r) for r in range(9)] == [1, 3, 6, 10, 14, 18, 22, 26, 30]
    assert rank_to_xlev(-1) == 1


def test_rank_of_the_hero_is_the_role_rank_title():
    """C: rank_of (botl.c 331-358) -- the Wizard's titles by experience
    level; the female form is used when the row has one."""
    w = _hero_world()
    assert w.hero_role == ROLE_WIZARD
    assert hero_rank(w) == "Evoker"
    # level 6 -> rank 2 -> Thaumaturge
    you(w.hero).ulevel = 6
    assert hero_rank(w) == "Thaumaturge"
    # level 30 -> rank 8 -> Mage
    you(w.hero).ulevel = 30
    assert hero_rank(w) == "Mage"
    # level 14 -> rank 4 -> Enchanter; the female form is Enchantress
    w2 = make_world(hero=make_hero(ulevel=14))
    assert rank_of(w2, 14, ROLES[ROLE_WIZARD].mnum, False) == "Enchanter"
    assert rank_of(w2, 14, ROLES[ROLE_WIZARD].mnum, True) == "Enchantress"
    # a level with no female spelling falls back to the male one
    assert rank_of(w2, 1, ROLES[ROLE_WIZARD].mnum, True) == "Evoker"


def test_rank_of_an_unknown_monster_is_the_hero_role():
    """C's fallback: a monnum no role claims reads gu.urole."""
    w = make_world(hero=make_hero(ulevel=10))
    assert rank_of(w, 10, 999999, False) == "Magician"


def test_max_rank_sz_is_the_longest_of_the_nine_titles():
    """C: max_rank_sz (botl.c 401-415) -- the Wizard's longest title
    (Thaumaturge / Necromancer / Enchantress = 11)."""
    assert max_rank_sz(_hero_world()) == 11
    assert max(len(r.m or "") for r in ROLES[ROLE_WIZARD].rank) == 11


def test_get_strength_str_scale():
    """C: get_strength_str (botl.c 20-37) -- plain up to 18, 18/xx in
    the percent band, 18/** at 18/100, the raw number above it."""
    assert get_strength_str(make_hero(ustr=12)) == "12"
    assert get_strength_str(make_hero(ustr=18)) == "18"
    assert get_strength_str(make_hero(ustr=19)) == "18/01"
    assert get_strength_str(make_hero(ustr=68)) == "18/50"
    assert get_strength_str(make_hero(ustr=118)) == "18/**"
    assert get_strength_str(make_hero(ustr=119)) == "19"
    assert get_strength_str(make_hero(ustr=125)) == "25"


# ------------------------------------------------------------
# The percentage helpers (botl.c 1975-2085)
# ------------------------------------------------------------


def test_percentage_floors_a_nonzero_value_at_one():
    """C: percentage (botl.c 1976-2047) -- an integer percentage never
    reads 0 while the numerator is alive; a zero max answers 0."""
    assert percentage(0, 100) == 0
    assert percentage(50, 100) == 50
    assert percentage(1, 1000) == 1  # truncation would be 0
    assert percentage(100, 100) == 100
    assert percentage(1, 3) == 33
    assert percentage(5, 0) == 0
    # C's truncating division: -100/1000 -> 0 -> bumped to 1; -500/100
    # stays -5
    assert percentage(-1, 1000) == 1
    assert percentage(-5, 100) == -5


def test_exp_percentage_band():
    """C: exp_percentage (botl.c 2051-2085) -- the percentage inside
    the level band; 100 at one short of the next threshold; 0 at
    level 30."""
    w = _hero_world(ulevel=1, uexp=0)
    assert exp_percentage(w) == 0
    you(w.hero).uexp = 10
    assert exp_percentage(w) == 50
    you(w.hero).uexp = 19  # newuexp(1) - 1 -> the drain special case
    assert exp_percentage(w) == 100
    you(w.hero).ulevel = 30
    assert exp_percentage(w) == 0


def test_stat_indices():
    """C: stat_cap_indx / stat_hunger_indx (botl.c 2130-2156)."""
    w = _hero_world()
    assert stat_cap_indx(w) == 0
    assert stat_hunger_indx(w) == int(HungerState.NOT_HUNGRY)
    you(w.hero).uhs = HungerState.HUNGRY
    assert stat_hunger_indx(w) == int(HungerState.HUNGRY)


def test_repad_with_dashes():
    """C: repad_with_dashes (botl.c 2169-2178) -- pairs of trailing
    spaces become space+dash, in twos from the end (an odd one is left
    alone)."""
    assert repad_with_dashes("abc    ") == "abc - -"
    assert repad_with_dashes("abc   ") == "abc  -"
    assert repad_with_dashes("abc") == "abc"
    assert repad_with_dashes("ab") == "ab"


# ------------------------------------------------------------
# The name lookups (botl.c 2159-2254, 3140-3230)
# ------------------------------------------------------------


def test_fldname_to_bl_indx_canonical_alias_and_prefix():
    """C: fldname_to_bl_indx (botl.c 2220-2254) -- the canonical names
    (fuzzymatch), the alias table, then a prefix; BL_FLUSH unless
    exactly one match."""
    assert fldname_to_bl_indx("strength") == BlField.STR
    assert fldname_to_bl_indx("STRENGTH") == BlField.STR
    assert fldname_to_bl_indx("hit-points") == BlField.HP  # fuzzy: '-' dropped
    assert fldname_to_bl_indx("hit-points-max") == BlField.HPMAX
    assert fldname_to_bl_indx("hp") == BlField.HP  # alias
    assert fldname_to_bl_indx("pw") == BlField.ENE  # alias
    assert fldname_to_bl_indx("flags") == BlField.CONDITION  # alias
    assert fldname_to_bl_indx("characteristics") == BlField.CHARACTERISTICS
    # prefix: unique -> the field, ambiguous -> BL_FLUSH
    assert fldname_to_bl_indx("dex") == BlField.DX
    assert fldname_to_bl_indx("p") == BlField.FLUSH
    assert fldname_to_bl_indx("nonsense") == BlField.FLUSH
    assert fldname_to_bl_indx("") == BlField.FLUSH


def test_conditionbitmask2str_round_trip():
    """C: conditionbitmask2str (botl.c 3140-3168) -- the condition
    names in table order joined by '+'; an exact alias group answers
    the alias name (but row 0, "strangled", is skipped)."""
    assert conditionbitmask2str(0) == ""
    assert conditionbitmask2str(BL_MASK_STONE) == "Stone"
    assert conditionbitmask2str(BL_MASK_STONE | BL_MASK_SLIME) == "Slime+Stone"
    assert conditionbitmask2str(BL_MASK_BLIND | BL_MASK_SLEEPING) == "Blind+Zzz"
    # the alias wins when the mask is exactly the group
    movement = dict(CONDITION_ALIASES)["movement"]
    assert conditionbitmask2str(movement) == "movement"
    assert conditionbitmask2str((1 << 30) - 1) == "all"
    # row 0 of the alias table is skipped: the condition's own text wins
    assert conditionbitmask2str(BL_MASK_STRNGL) == "Strngl"


def test_match_str2conditionbitmask_names_and_prefixes():
    """C: match_str2conditionbitmask (botl.c 3170-3206) -- canonical
    texts (fuzzymatch is case-blind and drops ' ', '-' and '_'), then
    aliases, then alias prefixes."""
    assert match_str2conditionbitmask("stone") == BL_MASK_STONE
    assert match_str2conditionbitmask("STONE") == BL_MASK_STONE
    assert match_str2conditionbitmask("food-pois") == BL_MASK_FOODPOIS
    assert match_str2conditionbitmask("strangled") == BL_MASK_STRNGL
    assert (
        match_str2conditionbitmask("major_troubles")
        == dict(CONDITION_ALIASES)["major_troubles"]
    )
    assert (
        match_str2conditionbitmask("major") == dict(CONDITION_ALIASES)["major_troubles"]
    )
    assert match_str2conditionbitmask("bogus") == 0
    assert match_str2conditionbitmask("") == 0


def test_str2conditionbitmask_list():
    """C: str2conditionbitmask (botl.c 3208-3230) -- a '+'-separated
    list; 0 when any piece is unknown."""
    assert str2conditionbitmask("stone+slime") == BL_MASK_STONE | BL_MASK_SLIME
    assert str2conditionbitmask("stone&slime") == BL_MASK_STONE | BL_MASK_SLIME
    assert str2conditionbitmask("stone") == BL_MASK_STONE
    assert str2conditionbitmask("stone+bogus") == 0
    assert str2conditionbitmask("") == 0


# ------------------------------------------------------------
# botl_score and describe_level (botl.c 418-476)
# ------------------------------------------------------------


def _coins(world, amount):
    gold = Item(
        id="gold_0",
        otype=ObjectType.FOOD,
        name="gold piece",
        oclass=int(ObjClass.COIN),
        quan=amount,
        carrier=world.hero.id,
    )
    world.items[gold.id] = gold
    world.hero.inventory.append(gold)
    return gold


def test_botl_score_counts_gold_net_of_the_starting_purse_and_depth():
    """C: botl_score (botl.c 418-436) -- urexp + (carried gold -
    umoney0, floored at 0) + the depth bonus."""
    w = _hero_world(urexp=7, umoney0=30)
    assert botl_score(w) == 7  # no gold, no depth bonus on level 1
    _coins(w, 100)
    assert botl_score(w) == 7 + 70
    you(w.hero).umoney0 = 500
    assert botl_score(w) == 7  # floored at 0, never negative
    # the depth bonus: 50/level, then +1000/level past 20
    you(w.hero).umoney0 = 0
    w.uz = DLevel(0, 5)
    assert botl_score(w) == 7 + 100 + 50 * 4
    w.uz = DLevel(0, 21)
    assert botl_score(w) == 7 + 100 + 50 * 20 + 1000


def test_describe_level_the_demo_cave_and_its_flags():
    """C: describe_level (botl.c 440-476) -- "Dlvl:n" padded to two
    columns (so "Dlvl:1 " already ends in a space), dflgs 1 the extra
    trailing space, dflgs 2 the livelog form."""
    w = _hero_world()
    assert describe_level(w) == "Dlvl:1 "
    assert describe_level(w, 1) == "Dlvl:1  "
    assert describe_level(w, 2) == "level 1, "
    w.uz = DLevel(0, 12)
    assert describe_level(w, 1) == "Dlvl:12 "


def test_describe_level_with_a_topology():
    """With the dungeon topology placed: the branch name is the
    dungeon's dname (the livelog form, "The " lowercased); the hero's
    own level is still "Dlvl:n"."""
    w = _hero_world()
    init_dungeons(w, Rng(b"botl-topo"))
    w.uz = DLevel(0, 1)
    assert describe_level(w, 1) == "Dlvl:1  "
    assert describe_level(w, 2) == "level 1, the Dungeons of Doom"


def test_endgamelevelname():
    """C: endgamelevelname (dungeon.c 3421-3448) -- the planes' names."""
    assert endgamelevelname(-5) == "Astral Plane"
    assert endgamelevelname(-1) == "Plane of Earth"
    assert endgamelevelname(-2) == "Plane of Air"
    assert endgamelevelname(-3) == "Plane of Fire"
    assert endgamelevelname(-4) == "Plane of Water"
    assert endgamelevelname(0) == "unknown plane #0"


def test_describe_level_in_quest_home_and_endgame():
    """C: describe_level's In_quest / In_endgame arms -- "Home n" on the
    Quest, the plane's name in the endgame (the status form drops the
    "Plane of " prefix)."""
    w = _hero_world()
    w.quest_dnum = 1
    w.uz = DLevel(1, 3)
    assert describe_level(w) == "Home 3"
    assert describe_level(w, 1) == "Home 3 "

    # the endgame: place the topology, then stand on the earth plane
    w2 = _hero_world()
    init_dungeons(w2, Rng(b"botl-planes"))
    planes = next(
        i for i, d in enumerate(w2.dungeons) if d.name == "The Elemental Planes"
    )
    w2.uz = DLevel(planes, 5)  # earth -> depth -1 (the fixup_level_locations shift)
    assert describe_level(w2) == "Earth"
    assert describe_level(w2, 1) == "Earth "
    assert describe_level(w2, 2) == "Plane of Earth"  # the livelog form
    w2.uz = DLevel(planes, 1)  # astral -> depth -5
    assert describe_level(w2) == "Astral Plane"


# ------------------------------------------------------------
# The two status lines (botl.c 47-250)
# ------------------------------------------------------------


def test_statusline1_the_wizard_evoker():
    """C: do_statusline1 (botl.c 47-98) -- the name, " the ", the
    rank, the pad to max_rank_sz + 15, the six characteristics and the
    alignment; the score only with showscore."""
    w = _hero_world()
    line = do_statusline1(w)
    assert line == (
        "Hero the Evoker".ljust(max_rank_sz(w) + 15)
        + "St:12 Dx:12 Co:12 In:15 Wi:12 Ch:12"
        + "  Neutral"
    )
    assert do_statusline1(w, showscore=True).endswith(" S:0")


def test_statusline1_alignments_and_the_name_case():
    """C uppercases a lowercase first letter and caps the name at
    BOTL_NSIZ (16); the alignment text is Chaotic / Neutral / Lawful."""
    from core.monst_defs import A_CHAOTIC

    w = _hero_world()
    w.hero.name = "yendor the great wizard"
    line = do_statusline1(w)
    # the first letter is uppercased and the name is capped at BOTL_NSIZ
    # (16): "yendor the great" then " the " then the rank
    assert line.startswith("Yendor the great the Evoker")
    w.hero_align = A_CHAOTIC
    assert "  Chaotic" in do_statusline1(w)
    w.hero_align = 1
    assert "  Lawful" in do_statusline1(w)


def test_statusline1_a_polymorphed_hero_shows_the_form_name():
    """C: Upolyd -> pmname(&mons[u.umonnum], Ugender) with every word
    capitalised."""
    w = make_world(hero=make_hero_poly())
    line = do_statusline1(w)
    # make_hero_poly's default form is a kobold
    assert line.startswith("Hero the Kobold  ")


def test_statusline2_the_demo_line():
    """C: do_statusline2 (botl.c 100-250) -- Dlvl + gold, HP/Pw/AC,
    Xp, T: and the conditions, in C's exact column layout (the "%-2d"
    of describe_level and the "%-2ld" of the gold make the double
    spaces, C's own)."""
    w = _hero_world()
    assert do_statusline2(w) == "Dlvl:1  $:0  HP:25(25) Pw:0(0) AC:5  Xp:1 T:0 "


def test_statusline2_showexp_and_showtime_flags():
    """The two options C reads as flags.showexp / flags.time (an empty
    tmmv still leaves its two separator spaces)."""
    w = _hero_world(uexp=15)
    assert "Xp:1/15" in do_statusline2(w, showexp=True)
    assert "T:0" not in do_statusline2(w, showtime=False)
    assert do_statusline2(w, showtime=False).endswith("Xp:1  ")


def test_statusline2_conditions_are_appended_worst_first():
    """C appends the condition texts in its own order: the fatal ones,
    the hunger text (hu_stat is space-padded), the encumbrance word,
    then the rest."""
    w = _hero_world()
    you(w.hero).intrinsics.add(Prop.BLINDED)
    you(w.hero).intrinsics.add(Prop.STUNNED)
    you(w.hero).uhs = HungerState.HUNGRY
    line = do_statusline2(w)
    # C's order: hunger (hu_stat's own trailing pad) before Blind, then
    # Stun
    assert line.endswith(" Hungry   Blind Stun")
    # the fatal conditions come first (Stone before Slime before Strngl)
    w2 = _hero_world()
    you(w2.hero).intrinsics.update({Prop.STONED, Prop.SLIMED, Prop.STRANGLED})
    assert do_statusline2(w2).endswith(" Stone Slime Strngl")


def test_statusline2_encumbrance_word():
    """The BL_CAP word (enc_stat) is the encumbrance index's text."""
    from core.invent import ENC_STAT, SLT_ENCUMBER

    w = _hero_world()
    w.hero.inventory.append(
        Item(
            id="lump_0",
            otype=ObjectType.FOOD,
            name="lump",
            oclass=ObjClass.TOOL.value,
            owt=700,
            carrier="player",
        )
    )
    assert f" {ENC_STAT[SLT_ENCUMBER]}" in do_statusline2(w)


def test_statusline2_ride_flag():
    """C: u.usteed appends " Ride" (levitation and flying are mutually
    exclusive; riding is not)."""
    w = _hero_world()
    assert " Ride" not in do_statusline2(w)
    you(w.hero).usteed = "pony_0"
    assert do_statusline2(w).endswith(" Ride")


def test_statusline2_a_polymorphed_hero_shows_hit_dice():
    """C: Upolyd -> "HD:<mlevel>" instead of the experience."""
    w = make_world(hero=make_hero_poly())
    line = do_statusline2(w)
    assert " HD:" in line
    assert "Xp:" not in line


def test_statusline2_reorders_and_mungspaces_when_too_wide():
    """C's COLNO layout: when the line does not fit, the pieces are
    reordered (health and conditions first) and mungspaces squeezes the
    runs of spaces."""
    w = _hero_world()
    you(w.hero).intrinsics.update(
        {
            Prop.BLINDED,
            Prop.DEAF,
            Prop.STUNNED,
            Prop.CONFUSION,
            Prop.HALLUC,
            Prop.LEVITATION,
            Prop.STONED,
            Prop.SLIMED,
            Prop.STRANGLED,
            Prop.SICK,
        }
    )
    you(w.hero).uhs = HungerState.WEAK
    line = do_statusline2(w)
    assert line.startswith("HP:25(25) ")
    # mungspaces: no double space survives
    assert "  " not in line
    # the conditions, in the C order, all the way to the tail
    tail = line.split("Dlvl:1 $:0")[0]
    for word in (
        "Stone",
        "Slime",
        "Strngl",
        "Weak",
        "Blind",
        "Deaf",
        "Stun",
        "Conf",
        "Hallu",
        "Lev",
    ):
        assert word in tail
