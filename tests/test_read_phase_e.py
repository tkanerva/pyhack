"""PLAN-ITEMS phase E pins: the doread / seffects split, the read.c
text tables, forget(), the stinking-cloud highlight set and
cant_revive.

C ground truth: src/read.c -- doread 330-648, the text tables
88-312, forget 1020-1041, display_stinking_cloud_positions
1088-1113, cant_revive 3112-3135, seffects 2194-2292.
"""

from core.events import MessageEvent
from core.scrolls import (
    APRON_TEXT,
    CANDY_WRAPPER_TEXT,
    HAWAIIAN_DESIGN,
    HAWAIIAN_MOTIF,
    TSHIRT_TEXT,
    ALL_SPELLS,
    apron_text,
    assign_candy_wrapper,
    cant_revive,
    candy_wrapper_text,
    doread,
    display_stinking_cloud_positions,
    erode_obj_text,
    forget,
    hawaiian_design,
    hawaiian_motif,
    read_scroll,
    seffects,
    tshirt_text,
)
from core.types import Item, ObjectType, SpellMem, SpellType, you
from core.vision import vision_recalc
from conftest import SeqRng, make_world


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def _scroll(scroll_type, id="scr_0", blessed=False, cursed=False, otyp=None):
    it = Item(
        id=id,
        otype=ObjectType.SCROLL,
        name=scroll_type.name.lower().replace("_", " "),
        blessed=blessed,
        cursed=cursed,
        scroll_type=scroll_type,
        carrier="player",
    )
    if otyp is not None:
        it.otyp = otyp
    return it


def _add(world, scroll):
    world.items[scroll.id] = scroll
    world.hero.inventory.append(scroll)
    return scroll


# ------------------------------------------------------------
# the doread / seffects split (read.c 330-648 + 2194-2292)
# ------------------------------------------------------------


def test_doread_is_the_entry_and_read_scroll_its_alias():
    """The C name is the entry point; the pins keep the Python name."""
    assert read_scroll is doread


def test_seffects_reports_used_up_for_fire_and_identify():
    """C: seffects answers 1 when the effect used the scroll up itself
    (fire 1866, identify 2071) and 0 when doread should consume it."""
    from core.types import ScrollType

    w = make_world()
    scr = _add(w, _scroll(ScrollType.IDENTIFY, otyp=1))
    events, used_up = seffects(w, w.hero, scr, SeqRng())
    assert used_up is True
    assert scr.id not in w.items  # identify consumed itself

    w2 = make_world()
    scr2 = _add(w2, _scroll(ScrollType.ENCHANT_WEAPON, otyp=1))
    events2, used_up2 = seffects(w2, w2.hero, scr2, SeqRng())
    assert used_up2 is False  # the caller (doread) consumes it
    assert scr2.id in w2.items


def test_seffects_default_arm_is_the_impossible_raise():
    """C 2283-2284: the default arm's impossible("What weird effect
    is this?").  No ScrollType is unported in the table today, so the
    arm is pinned through a scroll with no scroll_type tag."""
    w = make_world()
    scr = Item(id="scr_x", otype=ObjectType.SCROLL, name="mystery", carrier="player")
    try:
        seffects(w, w.hero, scr, SeqRng())
    except NotImplementedError:
        pass
    else:
        raise AssertionError("expected the default arm to raise")


# ------------------------------------------------------------
# the text tables (read.c 88-312) -- C's strings verbatim
# ------------------------------------------------------------


def test_tshirt_table_is_Cs_verbatim_and_indexed_by_o_id():
    """C 102-184: shirt_msgs[o_id % SIZE].  The port's _oid is a
    stable hash of Item.id; an item whose hash lands on row 0 reads
    C's first line."""
    assert TSHIRT_TEXT[0] == (
        "I explored the Dungeons of Doom and all I got was this lousy T-shirt!"
    )
    assert TSHIRT_TEXT[-1] == (
        "Asidonhopo once said: the namesake of my enemy is my enemy"
    )
    assert len(TSHIRT_TEXT) == 71
    w = make_world()
    # find an id whose hash is 0 mod 71 by scanning candidate ids
    for k in range(2000):
        item = Item(id=f"shirt_{k}x", otype=ObjectType.ARMOR, name="shirt")
        if sum(ord(ch) for ch in item.id) % len(TSHIRT_TEXT) == 0:
            assert tshirt_text(w, item, SeqRng()) == TSHIRT_TEXT[0]
            break
    else:
        raise AssertionError("no candidate id landed on row 0")


def test_apron_table_verbatim():
    assert APRON_TEXT[0] == "Kiss the cook"
    assert APRON_TEXT[-1] == (
        "I am an alchemist; if you see me running, try to catch up..."
    )
    assert len(APRON_TEXT) == 10
    w = make_world()
    item = Item(id="apron_0", otype=ObjectType.TOOL, name="apron")
    assert (
        apron_text(w, item, SeqRng()) == APRON_TEXT[sum(ord(c) for c in item.id) % 10]
    )


def test_hawaiian_motif_and_design_hashes():
    """C 218 / 246: motif uses o_id ^ ubirthday, the design
    o_id ^ ~ubirthday -- the two hashes differ, so the same shirt
    need not pair the same motif with the same background."""
    assert len(HAWAIIAN_MOTIF) == 16
    assert HAWAIIAN_MOTIF[0] == "flamingo"
    assert len(HAWAIIAN_DESIGN) == 11
    assert HAWAIIAN_DESIGN[-1] == "naturalistic"
    w = make_world()
    item = Item(id="hawaiian_0", otype=ObjectType.ARMOR, name="hawaiian shirt")
    oid = sum(ord(c) for c in item.id)
    assert hawaiian_motif(w, item) == HAWAIIAN_MOTIF[(oid ^ w.birth) % 16]
    design = hawaiian_design(w, item)
    bg = HAWAIIAN_DESIGN[(oid ^ (~w.birth & 0xFFFFFFFF)) % 11]
    assert design.endswith("on " + ("an " if bg[0] in "aeiou" else "a ") + bg)


def test_candy_wrapper_text_and_assign():
    """C 284-301: the spe-indexed wrapper table, spe 0 is blank;
    assign (304-312) rolls 1 + rn2(SIZE - 1) -- never 0."""
    assert CANDY_WRAPPER_TEXT[0] == ""
    assert CANDY_WRAPPER_TEXT[-1] == "Wonka Bar"
    assert len(CANDY_WRAPPER_TEXT) == 13
    from core.objects import O

    item = Item(
        id="candy_0",
        otype=ObjectType.FOOD,
        name="candy bar",
        spe=12,
        otyp=int(O.CANDY_BAR),
    )
    assert candy_wrapper_text(item) == "Wonka Bar"
    item.spe = 13  # the modulo bullet-proofing wraps to row 0
    assert candy_wrapper_text(item) == ""
    # SeqRng(11).rn2(12) == 11 -> spe 12
    assign_candy_wrapper(item, SeqRng(11))
    assert item.spe == 12
    # a non-candy item is untouched
    other = Item(
        id="rock_0", otype=ObjectType.TOOL, name="rock", spe=3
    )  # otyp 0: not a candy bar
    assign_candy_wrapper(other, SeqRng(0))
    assert other.spe == 3


def test_erode_obj_text_degrades_by_erosion():
    """C 88-97: no erosion leaves the text alone; erosion 3 (MAX_ERODE)
    wipes len * 3 // 6 characters through wipeout_text."""
    w = make_world()
    item = Item(id="shirt_x", otype=ObjectType.ARMOR, name="shirt", oeroded=0)
    assert erode_obj_text(w, item, "Don't Panic", SeqRng()) == "Don't Panic"
    item.oeroded = 3
    out = erode_obj_text(w, item, "Don't Panic", SeqRng(*([0] * 10)))
    assert len(out) <= len("Don't Panic") and out != "Don't Panic"


# ------------------------------------------------------------
# forget() (read.c 1020-1041) + seffect_amnesia (1830-1848)
# ------------------------------------------------------------


def _skilled_hero():
    from core.weapon import P_SKILLED, Skills
    from core.objects import Skill

    w = make_world()
    skills = Skills()
    dagger = int(Skill.P_DAGGER)
    skills.skill[dagger] = P_SKILLED
    skills.skill_record.append(dagger)
    skills.skills_advanced = 1
    you(w.hero).skills = skills
    return w


def test_forget_loses_spells_only_when_all_spells():
    """C 1028-1029: losespells runs only under ALL_SPELLS (a blessed
    scroll's forget(0) keeps the repertoire).  forget() with a hero
    that has one memorised spell and SeqRng(0): losespells' nzap
    roll is 0, so nothing is forgotten yet the walk still runs."""
    w = make_world()
    you(w.hero).spells[0] = SpellMem(sp_id=SpellType.MAGIC_MISSILE, known=20001)
    # SeqRng(0, 0): losespells' nzap die (0 -> no loss), then the
    # rnd(5) count die (no skills: the drain is a no-op)
    forget(w, ALL_SPELLS, SeqRng(0, 0))
    assert you(w.hero).spells[0].known == 20001  # nzap 0: no loss
    forget(w, 0, SeqRng(0))  # rnd(3) count die only
    assert you(w.hero).spells[0].known == 20001


def test_forget_drains_skills_with_rnd_count():
    """C 1032: drain_weapon_skill(rnd(howmuch ? 5 : 3)).  howmuch
    truthy draws rn2(5); SeqRng(0) makes the count 1, so the one
    advanced dagger skill drops one level and the forget line
    prints."""
    w = _skilled_hero()
    from core.objects import Skill
    from core.weapon import P_BASIC

    ev = forget(w, ALL_SPELLS, SeqRng(0, 0))  # count die, then the pick die
    assert _texts(ev) == ["You forget some of your training in dagger."]
    assert you(w.hero).skills.skill[int(Skill.P_DAGGER)] == P_BASIC


def test_forget_clears_bc_felt_only_when_punished():
    """C 1025-1026: Punished clears u.bc_felt."""
    w = make_world()
    you(w.hero).bc_felt = 2
    forget(w, 0, SeqRng(0))
    assert you(w.hero).bc_felt == 2  # not punished: untouched
    you(w.hero).uball = "ball_0"
    forget(w, 0, SeqRng(0))
    assert you(w.hero).bc_felt == 0


def test_amnesia_blessed_keeps_spells_but_still_drains():
    """C 1837: forget((!sblessed ? ALL_SPELLS : 0)) -- blessed keeps
    the spells, the skill drain still runs (rnd(3) here), then the
    Maud ladder.  Budget: rnd(3) die (0 -> count 1), one drain pick
    (0), the Maud rn2(2) (0 -> Thinking), the exercise rn2(2) (0)."""
    from core.types import ScrollType

    w = _skilled_hero()
    from core.objects import Skill
    from core.weapon import P_BASIC

    # a memorised spell the blessed arm must NOT forget (C 1837)
    you(w.hero).spells[0] = SpellMem(sp_id=SpellType.MAGIC_MISSILE, known=20001)
    scr = _add(w, _scroll(ScrollType.AMNESIA, blessed=True))
    ev = doread(w, "player", scr.id, SeqRng(0, 0, 0, 0))
    assert _texts(ev) == [
        "As you read the scroll, it disappears.",
        "You forget some of your training in dagger.",
        "Thinking of Maud you forget everything else.",
    ]
    assert you(w.hero).skills.skill[int(Skill.P_DAGGER)] == P_BASIC
    assert you(w.hero).spells[0].known == 20001  # blessed: no losespells


def test_amnesia_plain_draws_forget_before_the_maud_die():
    """C's order: forget's rnd(5) count die (and the drain's own
    draws) come BEFORE the rn2(2) Maud flip.  A no-skills hero
    draws exactly: count die, Maud die, exercise die -- SeqRng(0, 1,
    0) gives the "Who was that Maud" arm."""
    from core.types import ScrollType

    w = make_world()
    scr = _add(w, _scroll(ScrollType.AMNESIA))
    ev = doread(w, "player", scr.id, SeqRng(0, 1, 0))
    assert _texts(ev) == [
        "As you read the scroll, it disappears.",
        "Who was that Maud person anyway?",
    ]


def test_amnesia_hallucination_still_draws_forget_and_exercise():
    """C 1837-1847: the hallucination arm skips the rn2(2) Maud
    flip but forget's count die and the exercise tail still draw
    (SeqRng(0, 0): count, exercise)."""
    from core.types import ScrollType

    w = make_world()
    w.hero.hallucinating = 5
    scr = _add(w, _scroll(ScrollType.AMNESIA))
    ev = doread(w, "player", scr.id, SeqRng(0, 0))
    assert _texts(ev) == [
        "As you read the scroll, it disappears.",
        "Your mind releases itself from mundane concerns.",
    ]


# ------------------------------------------------------------
# display_stinking_cloud_positions (read.c 1088-1113)
# ------------------------------------------------------------


def _seen_world(width=20, height=14, hero_pos=(10, 7)):
    from conftest import make_hero, make_map

    w = make_world(make_map(width=width, height=height), hero=make_hero(pos=hero_pos))
    vision_recalc(w)
    return w


def test_display_stinking_cloud_positions_highlight_set():
    """C 1094-1108: on -- every square within 6 that can_center_cloud
    accepts, except the hero's own square; off -- cleared."""
    w = _seen_world()
    assert w.getpos_state.cloud_target_set == []
    display_stinking_cloud_positions(w, True)
    s = w.getpos_state.cloud_target_set
    assert w.hero.pos not in s
    assert s  # an open room has valid centres
    for x, y in s:
        assert abs(x - w.hero.pos[0]) <= 6 and abs(y - w.hero.pos[1]) <= 6
    assert (w.hero.pos[0] + 1, w.hero.pos[1]) in s
    # C 1092 scans dist 6, but can_center_cloud's dist2 < 32 (1081-1086)
    # is the tighter cut: (5,1) -> 26 passes, (5,3) -> 34 fails, and
    # a straight 6 -> 36 fails (the 6-scan only matters diagonally)
    assert (w.hero.pos[0] - 5, w.hero.pos[1] - 1) in s
    assert (w.hero.pos[0] - 5, w.hero.pos[1] - 3) not in s
    assert (w.hero.pos[0] - 6, w.hero.pos[1]) not in s
    display_stinking_cloud_positions(w, False)
    assert w.getpos_state.cloud_target_set == []


def test_display_stinking_cloud_positions_skips_unseen_squares():
    """can_center_cloud requires cansee (1081-1086): a world with no
    vision recalc highlights nothing."""
    w = make_world()
    display_stinking_cloud_positions(w, True)
    assert w.getpos_state.cloud_target_set == []


# ------------------------------------------------------------
# cant_revive (read.c 3112-3135)
# ------------------------------------------------------------


def test_cant_revive_guards_and_clerics_become_zombies():
    """C 3119-3123: guard / high cleric / aligned cleric / angel
    (and a shopkeeper when not reviving) -> PM_HUMAN_ZOMBIE."""
    from core.minion import PM_ANGEL, PM_GUARD
    from core.monst_defs import (
        PM_ALIGNED_CLERIC,
        PM_HIGH_CLERIC,
        PM_HUMAN_ZOMBIE,
        PM_SHOPKEEPER,
    )

    for mtype in (PM_GUARD, PM_HIGH_CLERIC, PM_ALIGNED_CLERIC, PM_ANGEL):
        assert cant_revive(mtype, True) == (PM_HUMAN_ZOMBIE, True)
    assert cant_revive(PM_SHOPKEEPER, False) == (PM_HUMAN_ZOMBIE, True)
    # a shopkeeper CAN be revived now (C's comment): revival keeps it
    assert cant_revive(PM_SHOPKEEPER, True) == (PM_SHOPKEEPER, False)


def test_cant_revive_long_worm_tail_and_ordinary_species():
    from core.monst_defs import PM_LONG_WORM, PM_LONG_WORM_TAIL, PM_GOBLIN

    assert cant_revive(PM_LONG_WORM_TAIL, True) == (PM_LONG_WORM, True)
    assert cant_revive(PM_GOBLIN, True) == (PM_GOBLIN, False)


def test_cant_revive_unique_corpse_becomes_doppelganger():
    """C 3127-3133: a unique_corpstat species with no omonst source
    becomes a doppelganger.  The port's Item has no omonst field, so
    the arm fires for any from_obj (or None)."""
    from core.monst import MONS, PM_NAMES
    from core.mondata import unique_corpstat

    unique = next(
        m for m, row in enumerate(MONS) if row is not None and unique_corpstat(row)
    )
    assert cant_revive(unique, True) == (PM_NAMES.index("doppelganger"), True)
    assert cant_revive(unique, False) == (PM_NAMES.index("doppelganger"), True)


def test_cant_revive_out_of_range_type_is_unchanged():
    assert cant_revive(99999, True) == (99999, False)
    assert cant_revive(-1, True) == (-1, False)
