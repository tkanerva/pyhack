"""PLAN-ITEMS phase D2: the aimed spells (spell.c 1606-1757).

Pins computed from C, not observed:

- spell_aim_step (1606-1615): !isok, or !ZAP_POS (typ < POOL) and not
  an open door, stops the walk.
- can_center_spell_location (1618-1624): distmin > 10, !isok,
  !cansee, IS_STWALL -- any one refuses.
- display_spell_target_positions (1626-1651): the 21x21 window
  minus the hero's square, filtered by can_center_spell_location;
  off clears the set.
- throwspell (1654-1702): distmin > 10 dissipates; swallowed cuts
  short and exercises A_WIS FALSE (one rn2(2) draw); an unseen
  unspotted square or a stone wall fails to lock; the Bresenham
  walk (dothrow.c 656-735) stops one square short of a wall.
- tport_spell (1706-1757): the first slot that is teleport-away or
  empty; HIDE stores and blanks, ADD writes KEEN into the empty
  slot and returns REMOVESPELL, REMOVE / UNHIDE restore the saved
  entry; the return value is the reverse operation.
- the skilled fireball arm (spell.c 1421-1452): the explode walk
  (rnd(8) + 1 centres, each offset rnd(3) - 2, bouncing back to
  the picked centre when the offset is off-map / unseen / a wall).
"""

from core.events import MessageEvent
from core.getpos import GetposResult
from core.objects import ObjType
from core.spells import (
    ADD_SPELL,
    HIDE_SPELL,
    NOOP_SPELL,
    REMOVESPELL,
    UNHIDESPELL,
    cast_coord_prompt,
    cast_spell,
    can_center_spell_location,
    display_spell_target_positions,
    spell_aim_step,
    spell_skilltype,
    throwspell,
    tport_spell,
)
from core.throw import walk_path
from core.types import (
    DoorMask,
    Item,
    ObjectType,
    SpellMem,
    SpellType,
    TerrainType,
    you,
)
from core.vision import vision_recalc
from core.weapon import P_SKILLED, Skills
from conftest import SeqRng, make_map, make_monster, make_world


def _fill_sight(w) -> None:
    """The all-floor fixture's sight (the test_dogmove pattern)."""
    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _set_fire_skill(world, level=P_SKILLED):
    skills = you(world.hero).skills
    if skills is None:
        skills = Skills()
        you(world.hero).skills = skills
    skill = spell_skilltype(int(ObjType.SPE_FIREBALL))
    skills.skill[skill] = level
    skills.max_skill[skill] = level


def _book(world, spell_type=SpellType.FIREBALL, uen=20):
    you(world.hero).uen = you(world.hero).uenmax = uen
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name="Book",
        spe=1,
        spell_type=spell_type,
        carrier="player",
    )
    world.items["book_0"] = book
    world.hero.inventory.append(book)
    return world


# ---- walk_path (dothrow.c 656-735) ----


def test_walk_path_straight_and_diagonal():
    assert walk_path((6, 4), (9, 4), lambda x, y: True) == (9, 4)
    assert walk_path((6, 4), (8, 6), lambda x, y: True) == (8, 6)
    assert walk_path((6, 4), (6, 4), lambda x, y: True) == (6, 4)


def test_walk_path_stops_one_square_short_of_a_wall():
    """The callback refuses (8, 5): the walk returns the previous
    square, (7, 4) -- the Bresenham step from (6, 4) to (9, 5) visits
    (7, 4) then (8, 5) (err 1*2=2 <= 3 after the first step, then
    2+2=4 > 3 steps y)."""
    assert walk_path((6, 4), (9, 5), lambda x, y: (x, y) != (8, 5)) == (7, 4)


def test_walk_path_major_axis_is_y_when_dy_dominates():
    """From (6, 4) to (7, 8): dy=4 > dx=1, so y advances every step
    and x steps only when err > dy (after the second step)."""
    seen = []
    walk_path((6, 4), (7, 8), lambda x, y: seen.append((x, y)) or True)
    assert seen == [(6, 5), (6, 6), (7, 7), (7, 8)]


# ---- spell_aim_step (spell.c 1606-1615) ----


def test_spell_aim_step_zap_pos_and_open_doors():
    w = make_world(map=make_map(width=12, height=8))
    assert spell_aim_step(w, 6, 4)  # ROOM is ZAP_POS (typ >= POOL)
    w.map.tile_at((5, 4)).typ = TerrainType.POOL
    assert spell_aim_step(w, 5, 4)  # POOL itself is the ZAP_POS boundary
    assert spell_aim_step(w, 11, 7)  # the last isok square
    assert not spell_aim_step(w, 12, 4)  # !isok: x == width
    assert not spell_aim_step(w, 0, 4)  # !isok: column 0
    assert not spell_aim_step(w, 6, 8)  # !isok: y == height
    w.map.tile_at((8, 4)).typ = TerrainType.STONE
    assert not spell_aim_step(w, 8, 4)  # !ZAP_POS
    # DOOR (23) IS ZAP_POS (typ >= POOL), so a closed door still
    # passes C's test -- the IS_DOOR/D_ISOPEN clause only bites the
    # SDOOR (14) arm, which is !ZAP_POS
    w.map.tile_at((9, 4)).typ = TerrainType.DOOR
    assert spell_aim_step(w, 9, 4)  # closed DOOR is ZAP_POS
    w.map.tile_at((9, 4)).typ = TerrainType.SDOOR
    assert not spell_aim_step(w, 9, 4)  # closed secret door
    w.map.tile_at((9, 4)).door_mask = DoorMask.ISOPEN
    assert spell_aim_step(w, 9, 4)  # open secret door


# ---- can_center_spell_location (spell.c 1618-1624) ----


def test_can_center_spell_location_gates():
    w = make_world(map=make_map(width=24, height=12))
    _fill_sight(w)
    assert can_center_spell_location(w, (16, 4))  # distmin 10
    assert not can_center_spell_location(w, (17, 4))  # distmin 11
    assert not can_center_spell_location(w, (0, 4))  # !isok
    w.map.tile_at((8, 4)).typ = TerrainType.STONE
    _fill_sight(w)
    # _fill_sight overrides viz_clear, so clear the sight to (10, 4)
    # directly and recalc: vision_recalc keeps the viz_clear override
    # only where the square is already seen (see _fill_sight's use in
    # test_getpos), so recompute from scratch here
    w.map.viz_clear = [[False] * w.map.width for _ in range(w.map.height)]
    vision_recalc(w)
    assert not can_center_spell_location(w, (8, 4))  # IS_STWALL
    assert not can_center_spell_location(w, (10, 4))  # unseen behind the wall


# ---- display_spell_target_positions (spell.c 1626-1651) ----


def test_display_spell_target_positions_window_minus_hero():
    w = make_world(map=make_map(width=24, height=12))
    _fill_sight(w)
    display_spell_target_positions(w, True)
    got = w.getpos_state.spell_target_set
    assert (6, 4) not in got  # the hero's square is skipped (u_at)
    assert (16, 4) in got  # distmin 10
    assert (17, 4) not in got  # beyond the window
    assert (6, 12) not in got  # y == height, !isok
    # all-floor: every isok square of the 21x21 window except the
    # hero's -- x 1..16 (16 values), y 0..11 (12 values)
    assert len(got) == 16 * 12 - 1
    display_spell_target_positions(w, False)
    assert w.getpos_state.spell_target_set == []


def test_display_spell_target_positions_excludes_walls():
    w = make_world(map=make_map(width=24, height=12, walls=[(8, 4)]))
    _fill_sight(w)
    display_spell_target_positions(w, True)
    assert (8, 4) not in w.getpos_state.spell_target_set


# ---- throwspell (spell.c 1654-1702) ----


def test_throwspell_returns_the_picked_square():
    w = make_world()
    _fill_sight(w)
    events, drop = throwspell(w, GetposResult(result=0, x=8, y=4))
    assert events == []
    assert drop == (8, 4)
    # the hilite callbacks were installed (C's getpos_sethilite)
    assert w.getpos_state.getvalid is not None
    assert w.getpos_state.hilitefunc is not None


def test_throwspell_esc_is_silent():
    w = make_world()
    assert throwspell(w, GetposResult(result=-1, x=-10, y=-10)) == ([], None)
    assert throwspell(w, None) == ([], None)


def test_throwspell_dissipates_beyond_10():
    w = make_world()
    _fill_sight(w)
    events, drop = throwspell(w, GetposResult(result=0, x=17, y=4))
    assert drop is None
    assert events == [MessageEvent("The spell dissipates over the distance!")]


def test_throwspell_swallow_cut_short_exercises_wis():
    w = make_world()
    _fill_sight(w)
    you(w.hero).uswallow = True
    # exercise(A_WIS, FALSE) draws one rn2(2) (attrib.py)
    events, drop = throwspell(w, GetposResult(result=0, x=8, y=4), SeqRng(1))
    assert drop is None
    assert events[0] == MessageEvent("The spell is cut short!")


def test_throwspell_mind_lock_on_unseen_square():
    w = make_world(map=make_map(width=12, height=8, walls=[(8, 4)]))
    vision_recalc(w)
    events, drop = throwspell(w, GetposResult(result=0, x=10, y=4))
    assert drop is None
    assert events == [MessageEvent("Your mind fails to lock onto that location!")]


def test_throwspell_mind_lock_on_wall():
    w = make_world(map=make_map(width=12, height=8, walls=[(8, 4)]))
    _fill_sight(w)
    events, drop = throwspell(w, GetposResult(result=0, x=8, y=4))
    assert drop is None
    assert events == [MessageEvent("Your mind fails to lock onto that location!")]


def test_throwspell_walk_stops_short_of_a_wall():
    """The picked square (9, 4) is beyond a closed secret door (8, 4):
    spell_aim_step refuses (8, 4) (!ZAP_POS), so the drop is the
    square before it, (7, 4)."""
    w = make_world(map=make_map(width=12, height=8))
    _fill_sight(w)
    w.map.tile_at((8, 4)).typ = TerrainType.SDOOR
    events, drop = throwspell(w, GetposResult(result=0, x=9, y=4))
    assert events == []
    assert drop == (7, 4)


# ---- tport_spell (spell.c 1706-1757) ----


def _teleport_entry(known=1234):
    return SpellMem(
        sp_id=SpellType.TELEPORT,
        sp_lev=3,
        sp_otyp=int(ObjType.SPE_TELEPORT_AWAY),
        known=known,
    )


def test_tport_spell_add_into_empty_slot_returns_remove():
    w = make_world()
    assert tport_spell(w, ADD_SPELL) == REMOVESPELL
    entry = you(w.hero).spells[0]
    assert entry is not None
    assert entry.sp_id == SpellType.TELEPORT
    assert entry.known == 20000  # KEEN (spell.c 1739)
    assert entry.sp_lev == 3  # SPELL_LEVELS[TELEPORT]


def test_tport_spell_hide_blanks_and_unhide_restores():
    w = make_world()
    you(w.hero).spells[0] = _teleport_entry(known=4321)
    assert tport_spell(w, HIDE_SPELL) == UNHIDESPELL
    assert you(w.hero).spells[0] is None
    assert tport_spell(w, UNHIDESPELL) == NOOP_SPELL
    restored = you(w.hero).spells[0]
    assert restored is not None
    assert restored.known == 4321  # the saved retention rides back
    assert restored.sp_id == SpellType.TELEPORT


def test_tport_spell_remove_restores_after_add():
    w = make_world()
    assert tport_spell(w, ADD_SPELL) == REMOVESPELL
    assert tport_spell(w, REMOVESPELL) == NOOP_SPELL
    # the ADD saved the empty slot, so REMOVE restores None
    assert you(w.hero).spells[0] is None


def test_tport_spell_noop_when_already_present():
    w = make_world()
    you(w.hero).spells[0] = _teleport_entry()
    assert tport_spell(w, ADD_SPELL) == NOOP_SPELL
    assert tport_spell(w, UNHIDESPELL) == NOOP_SPELL
    assert you(w.hero).spells[0] is not None


# ---- the skilled fireball arm (spell.c 1421-1452) ----


def test_cast_coord_prompt_only_for_skilled_fireball():
    w = make_world()
    _book(w)
    assert cast_coord_prompt(w, w.items["book_0"]) is None  # unskilled
    _set_fire_skill(w)
    assert (
        cast_coord_prompt(w, w.items["book_0"])
        == "Where do you want to cast the spell?"
    )
    _book(w, spell_type=SpellType.MAGIC_MISSILE)
    assert cast_coord_prompt(w, w.items["book_0"]) is None  # not fireball


def test_skilled_fireball_bursts_at_the_picked_square():
    """The explode walk (spell.c 1426-1451): n = rnd(8) + 1 centres;
    each centre offset rnd(3) - 2 from the previous.  With SeqRng
    (2, ...) the failure roll passes (2 <= chance) and the burst
    rolls n = 2 + 1 = 3 centres: offsets (0, 0), (0, 0), (0, 0)
    land the monster at the picked square three times, taking
    1d6 per centre.  The monster has 30 hp, so it survives the
    first hit and the third hit is the one the pin counts."""
    monster = make_monster("goblin", pos=(8, 4), hp=30, max_hp=30)
    w = make_world(monsters=[monster])
    _fill_sight(w)
    _set_fire_skill(w)
    _book(w)
    rng = SeqRng(2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2)
    events = cast_spell(
        w, "player", "book_0", None, rng, coord=GetposResult(result=0, x=8, y=4)
    )
    assert any(isinstance(e, MessageEvent) and "fireball" in e.text for e in events)
    assert monster.hp == 30 - (2 + 2 + 2)


def test_unskilled_fireball_keeps_the_adjacent_burst():
    """Without the skill the demo's adjacent burst still runs (no
    coord needed): a monster next to the hero takes 1d6.  The demo
    hero's unskilled fireball is 0% (percent_success), so the pin
    grants the fireball-school skill at P_BASIC -- below P_SKILLED,
    so the adjacent burst is the arm, not the throwspell aim."""
    monster = make_monster("goblin", pos=(7, 4), hp=30, max_hp=30)
    w = make_world(monsters=[monster])
    _fill_sight(w)
    from core.weapon import P_BASIC

    _set_fire_skill(w, level=P_BASIC)
    # a level-4 fireball at P_BASIC needs the level term to clear
    # percent_success (level 1 -> 0%); a level-30 hero lands at
    # 11*15//2 - isqrt(900*3 + 2000) = 14, then 14*(20-1)//15 - 1
    # = 16 -- the SeqRng(2, ...) first draw passes
    you(w.hero).ulevel = 30
    _book(w)
    cast_spell(w, "player", "book_0", None, SeqRng(2, 5))
    assert monster.hp == 30 - 5


def test_skilled_fireball_esc_casts_nothing():
    """throwspell returns 0 on ESC: no blast, but the cast line and
    the energy / page still land (C drains after the effect block)."""
    monster = make_monster("goblin", pos=(8, 4), hp=30, max_hp=30)
    w = make_world(monsters=[monster])
    _fill_sight(w)
    _set_fire_skill(w)
    _book(w)
    cast_spell(
        w,
        "player",
        "book_0",
        None,
        SeqRng(2),
        coord=GetposResult(result=-1, x=-10, y=-10),
    )
    assert monster.hp == 30
    assert you(w.hero).uen == 20 - 20  # level 4 -> 20 Pw
