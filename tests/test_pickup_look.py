"""PLAN-PICKUP.md phase E tests: the look_here group -- look_here /
dolook / check_here (invent.c 4149-4367 / 4370-4383, pickup.c 429-456),
read_engr (engrave.c 319-406), the `:` command's wiring and the
step._do_move hook (decision 8).

C provenance:

- ``look_here``: the single-object line ("You see here a scroll."),
  the multi-object listing ("Things that are are here:" -- C's
  "%s that %s here:" with picked_some / Blind), the pile-limit count
  lines (4300-4312: "There is an object here." / "There are several
  objects here."), the blind feel line (4250-4256), the trap head
  (4217-4225: an UNSEEN trap is named), the no-object tail (4289-
  4297: the engraving, then "You see no objects here."), the pool /
  lava arms (4289-4290).
- ``dolook``: C's obj_cnt 0 -- the explicit look lists the WHOLE pile
  (the 4166-4168 skip needs obj_cnt >= pile_limit).
- ``check_here``: the count-then-look wrapper and the empty-square
  engraving tail (454).
- ``read_engr``: the six engraving lines (engrave.c 328-370) and the
  "You read the words: \"...\"." tail (397).
- The step wiring: the LookCommand arm (no turn, C: ECMD_OK) and the
  _do_move hook (the move onto a floor item's square prints C's line;
  the decision-8 audit -- no existing test walks the hero onto a floor
  item's square, which is why the suite stayed 2012 green through the
  hook).

House conventions (test_pickup_loot.py's header): the fixtures carry
their REAL weight; the look paths draw NOTHING (the empty-SeqRng
tripwire).
"""

from core import LookCommand, MoveCommand, step
from core.mkobj import coarse_otype
from core.objects import OBJECTS, ObjType
from core.pickup import check_here, describe_decor, dolook, look_here, read_engr
from core.types import Item, TerrainType, Tile, Trap, TrapType
from conftest import SeqRng, assert_item_locations, make_hero, make_world

HERO_POS = (6, 4)
O = ObjType  # noqa: E741  (the house alias, mkobj.py's own)


def _scroll(w, i, pos=HERO_POS, otyp=None) -> Item:
    """A real-OBJECTS-row scroll, discovered (dknown) and BUC-known
    (bknown -- doname's BUC gate, objnam.c 1320; the look lists
    doname, and C's doname reads the discovered form)."""
    otyp = int(O.SCR_TELEPORTATION) if otyp is None else otyp
    row = OBJECTS[otyp]
    it = Item(
        id=f"scroll_{i}",
        otype=coarse_otype(otyp),
        name=row.name,
        otyp=otyp,
        oclass=int(row.oclass),
        dknown=True,
        bknown=True,
        pos=pos,
    )
    w.items[it.id] = it
    return it


def _dagger(w, i, pos=HERO_POS) -> Item:
    """A real-OBJECTS-row dagger (test_pickup.py's shape)."""
    otyp = int(O.DAGGER)
    it = Item(
        id=f"dagger_{i}",
        otype=coarse_otype(otyp),
        name=OBJECTS[otyp].name,
        otyp=otyp,
        oclass=int(OBJECTS[otyp].oclass),
        dknown=True,
        bknown=True,
        pos=pos,
    )
    w.items[it.id] = it
    return it


# ----------------------------------------------------------------
# look_here: the lines
# ----------------------------------------------------------------


def test_look_here_single_object():
    """C 4325-4333: the one-object square -- "You see here <doname>."
    (the port's doname IS C's doname_with_price less the shop suffix).
    The name is the port's doname of the discovered fixture: the scroll
    renders through the o_init description shuffle's label (the same
    pin shape test_pickup_all's discovery test uses).  Draw-free (the
    empty-SeqRng tripwire)."""
    w = make_world()
    it = _scroll(w, 1)
    ev = look_here(w, 1)
    texts = [e.text for e in ev]
    assert len(texts) == 1
    # the discovered form: the o_init description shuffle's label, not
    # the type name (the same rendering test_pickup_all's discovery
    # test pins -- "a scroll labeled <label>")
    label = w.obj_tables.descr_of(it.otyp)
    assert texts[0] == f"You see here an uncursed scroll labeled {label}."


def test_look_here_multi_object_listing():
    """C 4334-4364: two objects -- the "Things that are here:" heading
    and one doname line each (C's NHW_MENU becomes the port's lines)."""
    w = make_world()
    _scroll(w, 1)
    _dagger(w, 2)
    ev = look_here(w, 2)
    texts = [e.text for e in ev]
    assert texts[0] == "Things that are here:"
    assert len(texts) == 3  # heading + one doname line each
    assert any("scroll" in t for t in texts[1:])
    assert any("dagger" in t for t in texts[1:])


def test_dolook_lists_the_whole_pile_past_the_limit():
    """C's dolook (4370-4383) passes obj_cnt 0, which no pile_limit
    reaches: SIX objects on the square still get the full listing --
    the explicit look "includes all objects" (C's own comment)."""
    w = make_world()
    for i in range(6):
        _dagger(w, i)
    ev = dolook(w)
    texts = [e.text for e in ev]
    assert texts[0] == "Things that are here:"
    assert sum(1 for t in texts[1:] if "dagger" in t) == 6


def test_look_here_pile_limit_count_line():
    """C 4166-4168 + 4300-4312: obj_cnt at the pile limit (5) collapses
    the listing to the count line -- "There are several objects here."
    (the word ladder: 2 = two, <5 = a few, <10 = several, else many)."""
    w = make_world()
    for i in range(5):
        _dagger(w, i)
    ev = look_here(w, 5)
    assert [e.text for e in ev] == ["There are several objects here."]


def test_look_here_below_the_limit_lists_in_full():
    """C 4168's gate with obj_cnt under the limit: ONE object and
    obj_cnt 1 is no skip -- the full single-object line answers.  (C's
    4304-4305 "There is an object here." arm needs pile_limit 1 -- C's
    "1 effectively forces always skip" -- which the port's default 5
    never reaches; the picked_some "another" arm is phase F's.)"""
    w = make_world()
    _dagger(w, 1)
    ev = look_here(w, 1)
    texts = [e.text for e in ev]
    assert len(texts) == 1 and texts[0].startswith("You see here ")


def test_look_here_empty_square():
    """C 4289-4297: nothing on the square -- "You see no objects
    here." (the engraving tail reads nothing on a plain floor)."""
    w = make_world()
    ev = look_here(w, 0)
    assert [e.text for e in ev] == ["You see no objects here."]


def test_look_here_blind_feels():
    """C 4233-4260's plain arm: a blind hero FEELS -- the feel line
    first ("You try to feel what is lying here on the floor."), then
    the object line with C's "feel" verb (4330)."""
    w = make_world(hero=make_hero(blind=5))
    _scroll(w, 1)
    ev = look_here(w, 1)
    texts = [e.text for e in ev]
    assert texts[0] == "You try to feel what is lying here on the floor."
    assert texts[1].startswith("You feel here ")


def test_look_here_blind_empty_square():
    """C 4294-4295: the blind empty square still answers ("You feel no
    objects here.") -- C's `Blind || !dfeature` gate with the dfeature
    arm a named skip."""
    w = make_world(hero=make_hero(blind=5))
    ev = look_here(w, 0)
    texts = [e.text for e in ev]
    assert "You try to feel what is lying here on the floor." in texts
    assert "You feel no objects here." in texts


def test_look_here_unseen_trap_underfoot():
    """C 4217-4225: an UNSEEN trap on the square is named before the
    object line ("There is a trap door here."); a SEEN one is not
    (trap.seen)."""
    w = make_world()
    w.traps["trap_0"] = Trap(id="trap_0", trap_type=TrapType.TRAPDOOR, pos=HERO_POS)
    _dagger(w, 1)
    ev = look_here(w, 1)
    texts = [e.text for e in ev]
    assert texts[0] == "There is a trap door here."
    w.traps["trap_0"].seen = True
    ev = look_here(w, 1)
    texts = [e.text for e in ev]
    assert len(texts) == 1 and "dagger" in texts[0]


def test_look_here_pool_square_hides_the_pile():
    """C 4289-4290: a pool square answers the no-object tail even with
    objects lying in it (no Underwater state)."""
    w = make_world()
    w.map.tiles[HERO_POS[1]][HERO_POS[0]] = Tile(typ=TerrainType.POOL)
    _dagger(w, 1)
    ev = look_here(w, 1)
    assert [e.text for e in ev] == ["You see no objects here."]


# ----------------------------------------------------------------
# read_engr (engrave.c 319-406)
# ----------------------------------------------------------------


def test_read_engr_reads_a_dust_scrawl():
    """C 328-335 + 397: the DUST engraving -- "Something is written
    here in the dust." then the words themselves."""
    from core.engrave import E_DUST, make_engr_at

    w = make_world()
    make_engr_at(w.map, *HERO_POS, "Elbereth", E_DUST)
    ev = read_engr(w, HERO_POS)
    assert [e.text for e in ev] == [
        "Something is written here in the dust.",
        'You read: "Elbereth".',
    ]


def test_read_engr_blind_feels_an_engraving():
    """C 337-342 + 397: an ENGRAVING is sensed even blind (C's
    can_reach_floor guard is TRUE here), so the blind hero gets the
    sensing line AND "You feel the words".  C's DUST arm is
    sight-gated (331: `if (!Blind)`) and the words print only inside
    `if (sensed)` -- so a blind hero reads NOTHING off a dust scrawl
    (pinned below)."""
    from core.engrave import E_DUST, E_ENGRAVE, make_engr_at

    w = make_world(hero=make_hero(blind=5))
    make_engr_at(w.map, *HERO_POS, "Elbereth", E_ENGRAVE)
    ev = read_engr(w, HERO_POS)
    assert [e.text for e in ev] == [
        "Something is engraved here on the floor.",
        'You feel the words: "Elbereth".',
    ]
    # the dust scrawl: sight-gated, so a blind hero senses nothing
    make_engr_at(w.map, *HERO_POS, "Elbereth", E_DUST)
    assert read_engr(w, HERO_POS) == []


def test_read_engr_no_engraving_is_silent():
    """C 328's `if (ep && ...)` guard: a plain floor reads nothing."""
    w = make_world()
    assert read_engr(w, HERO_POS) == []


def test_check_here_reads_the_engraving_on_an_empty_square():
    """C 454 (check_here's else arm): the empty-square tail is the
    engraving read."""
    from core.engrave import E_ENGRAVE, make_engr_at

    w = make_world()
    make_engr_at(w.map, *HERO_POS, "Dwarow", E_ENGRAVE)
    ev = check_here(w)
    texts = [e.text for e in ev]
    assert "Something is engraved here on the floor." in texts
    assert texts[-1] == 'You read: "Dwarow".'


def test_check_here_counts_then_looks():
    """C 441-452: the wrapper counts the square's objects and hands
    look_here that count -- two objects, the listing (obj_cnt 2 is
    under the pile limit, so the full listing answers)."""
    w = make_world()
    _scroll(w, 1)
    _dagger(w, 2)
    ev = check_here(w)
    texts = [e.text for e in ev]
    assert texts[0] == "Things that are here:"


# ----------------------------------------------------------------
# describe_decor's subset (phase E item 3)
# ----------------------------------------------------------------


def test_describe_decor_is_the_empty_subset():
    """The plan's item-3 subset: the function exists and answers None
    for the terrain the port generates today (the furniture lines land
    with the terrain waves)."""
    w = make_world()
    assert describe_decor(w) is None


# ----------------------------------------------------------------
# the wiring: the `:` command and the step hook
# ----------------------------------------------------------------


def test_step_look_command_costs_no_turn():
    """C: dolook returns ECMD_OK -- the `:` command answers with the
    lines and the clock does NOT advance (the ListCommand contract)."""
    w = make_world()
    _scroll(w, 1)
    turn = w.turn
    ev = step(w, LookCommand(), SeqRng())
    assert len(ev) == 1 and ev[0].text.startswith("You see here ")
    assert w.turn == turn


def test_step_move_onto_a_floor_item_says_what_is_there():
    """The decision-8 hook: a successful move onto a square with an
    item prints C's "You see here ..." line (check_here through
    _do_move); a move onto an EMPTY square prints nothing (the plain
    floor reads no engraving)."""
    w = make_world()
    _scroll(w, 1, pos=(HERO_POS[0] + 1, HERO_POS[1]))
    ev = step(w, MoveCommand(1, 0), SeqRng())
    texts = [e.text for e in ev]
    assert any(t.startswith("You see here ") and "scroll" in t for t in texts)
    # the next step (onto an empty square) says nothing extra
    w2 = make_world()
    ev2 = step(w2, MoveCommand(1, 0), SeqRng())
    assert not [e.text for e in ev2 if "see here" in e.text or "no objects" in e.text]
    assert_item_locations(w)


def test_console_colon_key_maps_to_look():
    """The console's `:` binding (C's own key, cmd.c 1764): a bare ':'
    is the LookCommand, no prompt."""
    import builtins

    from ui import read_command

    w = make_world()
    real = builtins.input
    builtins.input = lambda prompt="": ":"
    try:
        assert read_command(w) == LookCommand()
    finally:
        builtins.input = real


def test_web_colon_key_maps_to_look():
    """The web's key table: ':' is the LookCommand (C's own key)."""
    from ui.web.server import command_for_key

    assert command_for_key(":") == LookCommand()
