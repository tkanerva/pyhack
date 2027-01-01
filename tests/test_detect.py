"""Tests for the search command (C: src/detect.c; core.detect).

The subject is the one command that makes a generated dungeon
traversable: a room whose only door came out secret (`mklev.maybe_sdoor`
from depth 3 on), or a corridor that stops in the rock (an SCORR from
`dig_corridor`), is unreachable until the hero feels along the wall.

Every case drives `dosearch` (or `step` with a `SearchCommand`) on a
hand-built map, with the roll preset: `SeqRng(0)` is the successful
draw (`0` is C's "not rnl(...)"), `SeqRng(1)` the failed one.
"""

from core import SearchCommand, display
from core.commands import Command, MoveCommand
from core.detect import MAX_FUND, _search_fund, dosearch, find_trap
from core.events import MessageEvent, TrapSeenEvent
from core.hacklib import an
from core.objects import ObjType, W_TOOL
from core.rnd import Rng
from core.step import step
from core.traps import TRAP_NAMES, trapname
from core.types import (
    DoorMask,
    Item,
    ObjectType,
    Tile,
    TerrainType,
    Trap,
    TrapType,
)
from core.worldgen import MKLEV, generate_level, new_world
from conftest import SeqRng, make_hero, make_map, make_monster, make_world

# ============================================================
# an() and trapname(): the two helpers C's message is built from
# ============================================================


def test_an_is_cs_article_pick():
    """C: objnam.c#an -- "a <consonant>", "an <vowel>", no article for
    the three names that carry their own, and the words whose vowel is
    pronounced as a consonant."""
    assert an("pit") == "a pit"
    assert an("arrow trap") == "an arrow trap"
    assert an("web") == "a web"
    assert an("ice") == "ice"  # C: no article
    assert an("the stairs") == "the stairs"  # C: no article
    assert an("one-eyed monster") == "a one-eyed monster"
    assert an("unicorn") == "a unicorn"
    assert an("useful tool") == "a useful tool"
    assert an("x-ray") == "an x-ray"
    # C's x- rule looks at the next letter only (a vowel or not), so the
    # z-sound of "xylophone" is not its business: C prints "an
    # xylophone".  Kept for fidelity; no trap name starts with an x.
    assert an("xylophone") == "an xylophone"
    assert an("xylophonist") == "an xylophonist"
    assert an("") == "an []"  # C's impossible() fallback


def test_every_trap_type_has_its_defsym_name():
    """C: trap.c#trapname reads the defsym.h `explanation` column."""
    assert trapname(TrapType.PIT) == "pit"
    assert trapname(TrapType.SPIKED_PIT) == "spiked pit"
    assert trapname(TrapType.TRAPDOOR) == "trap door"
    assert trapname(TrapType.ARROW_TRAP) == "arrow trap"
    assert trapname(TrapType.SLEEPING_GAS) == "sleeping gas trap"
    assert trapname(TrapType.ROLLING_BOULDER) == "rolling boulder trap"
    # every ported trap type is named (no silent "trap" fallback)
    assert set(TRAP_NAMES) == set(TrapType)


# ============================================================
# The secret door (C: SDOOR -> DOOR)
# ============================================================


def _walled_world(typ: TerrainType, mask: DoorMask = DoorMask(0)):
    """A hero at (6, 4) with one `typ` tile at (7, 4) -- the wall the
    hero is facing.

    The tile is lit: it stands in the wall ring of a lit room, and C
    lights that ring (mklev.c 249-254 -- the room's bounding box grown
    by one), so a found door is in IN_SIGHT and gets its own glyph.
    PLAN-LIGHT phase B2's IN_SIGHT gate needs the square lit first."""
    w = make_world(map=make_map(walls=((7, 4),)))
    w.map.tiles[4][7] = Tile(typ=typ, door_mask=mask, horizontal=False, lit=True)
    return w


def test_a_secret_door_in_the_ring_is_found():
    w = _walled_world(TerrainType.SDOOR, DoorMask.CLOSED)
    events = dosearch(w, SeqRng(0))
    assert w.map.tile_at((7, 4)).typ == TerrainType.DOOR
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert texts == ["You find a hidden door."]


def test_a_failed_roll_leaves_the_secret_door_alone():
    """C: `if (rnl(7 - fund)) continue;` -- a plain hero finds a given
    secret door one search in seven."""
    w = _walled_world(TerrainType.SDOOR, DoorMask.CLOSED)
    events = dosearch(w, SeqRng(1))
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR
    assert events == []


def test_the_found_door_is_closed_and_keeps_its_trap():
    """C: cvt_sdoor_to_door adds D_CLOSED unless the door was locked,
    and keeps D_TRAPPED."""
    w = _walled_world(TerrainType.SDOOR, DoorMask.TRAPPED)
    dosearch(w, SeqRng(0))
    tile = w.map.tile_at((7, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask & DoorMask.CLOSED
    assert tile.door_mask & DoorMask.TRAPPED


def test_a_locked_secret_door_stays_locked():
    """C's `if (!(newmask & D_LOCKED)) newmask |= D_CLOSED;` -- a locked
    secret door is exposed locked (mklev.dosdoor makes 1 in 5 of the
    non-shop ones locked)."""
    w = _walled_world(TerrainType.SDOOR, DoorMask.LOCKED)
    dosearch(w, SeqRng(0))
    tile = w.map.tile_at((7, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask & DoorMask.LOCKED
    assert not tile.door_mask & DoorMask.CLOSED


def test_the_found_door_is_drawn_on_the_map():
    """The console and the web port repaint `Tile.glyph` from the terrain
    once per frame (display.docrt), so a found door shows up without a
    feel_location half -- that is the STUB the module docstring names."""
    w = _walled_world(TerrainType.SDOOR, DoorMask.CLOSED)
    display.docrt(w)
    before = w.map.tile_at((7, 4)).glyph
    dosearch(w, SeqRng(0))
    display.docrt(w)
    after = w.map.tile_at((7, 4)).glyph
    assert after != before, "the wall symbol became a door symbol"


# ============================================================
# The secret corridor (C: SCORR -> CORR)
# ============================================================


def test_a_secret_corridor_is_found():
    w = make_world(map=make_map(walls=((7, 4),)))
    w.map.tiles[4][7] = Tile(typ=TerrainType.SCORR)
    events = dosearch(w, SeqRng(0))
    assert w.map.tile_at((7, 4)).typ == TerrainType.CORR
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert texts == ["You find a hidden passage."]


def test_a_failed_roll_leaves_the_secret_corridor_alone():
    w = make_world(map=make_map(walls=((7, 4),)))
    w.map.tiles[4][7] = Tile(typ=TerrainType.SCORR)
    assert dosearch(w, SeqRng(1)) == []
    assert w.map.tile_at((7, 4)).typ == TerrainType.SCORR


# ============================================================
# The trap half (C: find_trap)
# ============================================================


def _trap_world(trap_type: TrapType = TrapType.PIT, **trap_kw):
    trap = Trap(id="trap_0", trap_type=trap_type, pos=(7, 4), **trap_kw)
    return make_world(traps=(trap,)), trap


def test_an_unseen_trap_is_found():
    w, trap = _trap_world()
    events = dosearch(w, SeqRng(0))
    assert trap.seen is True
    assert any(isinstance(e, TrapSeenEvent) and e.trap_id == "trap_0" for e in events)
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert texts == ["You find a pit."]


def test_the_trap_line_is_an_trapname():
    """C: You("find %s.", an(trapname(trap->ttyp, FALSE)))."""
    w, _ = _trap_world(TrapType.ARROW_TRAP)
    texts = [e.text for e in dosearch(w, SeqRng(0)) if isinstance(e, MessageEvent)]
    assert texts == ["You find an arrow trap."]


def test_a_failed_trap_roll_leaves_it_unseen():
    """C: `!rnl(8)` -- one search in eight per square."""
    w, trap = _trap_world()
    assert dosearch(w, SeqRng(1)) == []
    assert trap.seen is False


def test_a_seen_trap_costs_no_draw():
    """An empty SeqRng is the tripwire: C's `!trap->tseen &&` short
    circuits before the roll, so a known trap must not touch the rng."""
    w, trap = _trap_world()
    trap.seen = True
    assert dosearch(w, SeqRng()) == []


def test_find_trap_is_the_state_change_and_the_line():
    w, trap = _trap_world(TrapType.SPIKED_PIT)
    events = find_trap(w, trap)
    assert trap.seen is True
    assert [e.text for e in events if isinstance(e, MessageEvent)] == [
        "You find a spiked pit."
    ]


# ============================================================
# What the ring does not touch
# ============================================================


def test_the_heros_own_square_is_skipped():
    """C: `if (u_at(x, y)) continue;` -- standing on a trap is not
    searching it (walking does that, core.traps.check_traps)."""
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(6, 4))
    w = make_world(traps=(trap,))
    assert dosearch(w, SeqRng()) == []
    assert trap.seen is False


def test_squares_off_the_map_are_skipped():
    """C: `if (!isok(x, y)) continue;` -- a hero in the corner searches
    three squares, not nine, and nothing raises."""
    w = make_world(map=make_map(), hero=make_hero(pos=(0, 0)))
    assert dosearch(w, SeqRng()) == []


def test_nothing_found_is_silence():
    """C's dosearch0 prints nothing when the ring holds nothing --
    "You don't find anything." belongs to findit(), the wand-of-secret-
    door-detection path (not ported)."""
    w = make_world()
    assert dosearch(w, SeqRng()) == []


def test_a_trap_under_a_secret_door_is_not_also_checked():
    """C: "Be careful not to find anything in an SCORR or SDOOR" -- the
    two conversions are an if/else chain, so a door square runs no trap
    roll."""
    w = _walled_world(TerrainType.SDOOR, DoorMask.CLOSED)
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(7, 4))
    w.traps["trap_0"] = trap
    events = dosearch(w, SeqRng(0))  # ONE draw: the door's
    assert w.map.tile_at((7, 4)).typ == TerrainType.DOOR
    assert trap.seen is False
    assert len(events) == 1


def test_a_monster_in_the_ring_is_found_by_the_search():
    """C: mfind0() is the monster half of the ring (landed with
    PLAN-KICK phase C): a monster on a ring square is scanned, and one
    the hero cannot see counts as found -- C's "You feel an unseen
    monster!" line -- and the ring walk STOPS there (C's
    `mfres > 0` early return).  The fixture monster has no PerMonst
    type, so it is never a concealer; the pin is the !canspotmon arm."""
    w = make_world(monsters=[make_monster(pos=(7, 4))])
    events = dosearch(w, SeqRng())
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert texts == ["You feel an unseen monster!"]


def test_a_concealed_hider_is_uncovered_and_stops_hiding():
    """C: the mundetected arm -- a hider kind (is_hider / hides_under /
    S_EEL) that is currently concealed is FOUND by the search
    (mundetected = 0) even though the hero can see its square: C's
    spotted-monster line, "You find %s." (the unseen-monster line is
    the !canspotmon arm above)."""
    from core.monst import MONS, PM_CAVE_SPIDER

    spider = make_monster(
        "cave spider",
        pos=(7, 4),
        hp=7,
        max_hp=7,
        ac=3,
        damage=2,
        mdata=MONS[PM_CAVE_SPIDER],
        mundetected=True,
    )
    w = make_world(monsters=[spider])
    display.docrt(w)  # the hero sees the square
    events = dosearch(w, SeqRng())
    assert spider.mundetected is False
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert texts == ["You find a cave spider."]


# ============================================================
# The roll's divisor (C: the `fund` bonus)
# ============================================================


class _RecordingRng:
    """A rng that records the modulus of every draw (C: rn2's n)."""

    def __init__(self, answer: int = 0) -> None:
        self.answer = answer
        self.drawn: list = []

    def randint(self, a: int, b: int) -> int:
        self.drawn.append(b - a + 1)  # randint(0, n-1) is rn2(n)
        return self.answer


class _DoorRng(SeqRng):
    """`SeqRng` plus C's ``rnl``: the search draws through the demo's
    duck-typed ``randint`` while a door's push-open draws ``rnl(20)``
    (core.doors) -- a real command path touches both."""

    def rnl(self, x: int, luck: int = 0) -> int:
        return self._values.pop(0)


def test_a_plain_hero_searches_at_one_in_seven():
    w = _walled_world(TerrainType.SDOOR, DoorMask.CLOSED)
    rng = _RecordingRng(answer=1)
    dosearch(w, rng)
    assert rng.drawn == [7]  # C: rnl(7 - fund), fund 0


def test_lenses_add_two_to_fund():
    """C: `if (ublindf && ublindf->otyp == LENSES && !Blind) fund += 2;`
    -- the divisor drops to 5, so a search finds a door 1 time in 5."""
    w = _walled_world(TerrainType.SDOOR, DoorMask.CLOSED)
    lenses = Item(
        id="lenses_0",
        otype=ObjectType.TOOL,
        name="lenses",
        otyp=ObjType.LENSES.value,
        owornmask=W_TOOL,
    )
    w.items[lenses.id] = lenses
    lenses.carrier = "player"
    w.hero.inventory.append(lenses)
    rng = _RecordingRng(answer=1)
    dosearch(w, rng)
    assert rng.drawn == [5]


def test_lenses_do_not_help_a_blind_hero():
    w = _walled_world(TerrainType.SDOOR, DoorMask.CLOSED)
    lenses = Item(
        id="lenses_0",
        otype=ObjectType.TOOL,
        name="lenses",
        otyp=ObjType.LENSES.value,
        owornmask=W_TOOL,
    )
    w.items[lenses.id] = lenses
    lenses.carrier = "player"
    w.hero.inventory.append(lenses)
    w.hero.blind = 5
    rng = _RecordingRng(answer=1)
    dosearch(w, rng)
    assert rng.drawn == [7]


def test_fund_is_capped_at_five():
    """C: `if (fund > 5) fund = 5;` (detect.c 2031-2032) -- `fund` is
    SUBTRACTED from the secret-door/passage divisor (`rnl(7 - fund)`), so
    capping it at 5 caps how much better than 1-in-7 a search can get.
    The trap roll `!rnl(8)` does NOT read fund at all."""
    assert _search_fund(make_world()) == 0
    assert MAX_FUND == 5


def test_the_trap_roll_is_one_in_eight():
    w, _ = _trap_world()
    rng = _RecordingRng(answer=1)
    dosearch(w, rng)
    assert rng.drawn == [8]


# ============================================================
# One search covers the whole ring, in C's order
# ============================================================


def test_the_ring_runs_in_cs_order_and_finds_both_in_one_turn():
    """C's loop is x outer / y inner, so a square to the west is searched
    before one to the east -- and one search covers the whole ring: a
    secret door *and* a trap can be found in the same turn (each find
    has its own `continue`, none of them returns early).

    C's `aflag` (autosearch vs explicit) gates none of this -- it gates
    only `feel_location()` (blind/visible-region case, 2040), `mfind0()`
    (2064), `unmap_invisible()` (2076) and the uswallow message (2023),
    all of which are the feel/display or monster half (STUBs here), which
    is why `dosearch0` carries no flag in the port.
    """
    w = make_world(map=make_map(), hero=make_hero(pos=(6, 4)))
    # west of the hero: a secret door.  East of it: an unseen trap.
    w.map.tiles[4][5] = Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.CLOSED)
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(7, 4))
    w.traps[trap.id] = trap
    events = dosearch(w, SeqRng(0, 0))  # the door's roll, then the trap's
    assert w.map.tile_at((5, 4)).typ == TerrainType.DOOR
    assert trap.seen is True
    texts = [e.text for e in events if isinstance(e, MessageEvent)]
    assert texts == ["You find a hidden door.", "You find a pit."]


# ============================================================
# Through step(): the command, the turn, and a real generated level
# ============================================================


def test_search_spends_a_turn():
    # the bare hero has no monsters, so the end-of-turn movement
    # ration (Wave 63, allmain.c 235) draws NOTHING
    w = make_world()
    turn = w.turn
    step(w, SearchCommand(), SeqRng())
    assert w.turn == turn + 1


def test_search_is_in_the_command_union():
    """step()'s dispatch is keyed on the Command union, so the new
    command has to be a member of it."""
    assert isinstance(SearchCommand(), Command)


def test_a_sealed_room_can_be_entered_after_searching():
    """The whole reason the command exists: a hero in a corridor next to
    a room whose only door is secret.  Before the search it cannot get
    in; after it, it walks through.

    C: the found door is D_CLOSED, so the first step into it is the
    push-open -- C's doopen_indir (lock.c
    ``rnl(20) < (ACURRSTR + ACURR(A_DEX) + ACURR(A_CON)) / 3``); with the
    demo hero's 12/12/12 that is ``rnl(20) < 12``, so the preset roll of
    1 opens it.  The hero does NOT enter the doorway that turn
    (doopen_indir returns ECMD_TIME), which is why the push and the walk
    are two steps here.
    """
    w = make_world(map=make_map(walls=((7, 4),)), hero=make_hero(pos=(6, 4)))
    w.map.tiles[4][7] = Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.CLOSED)
    w.map.tiles[4][8] = Tile(typ=TerrainType.ROOM, lit=True)
    step(w, MoveCommand(1, 0), SeqRng())  # a wall: no move
    assert w.hero.pos == (6, 4)
    step(w, SearchCommand(), _DoorRng(0))
    assert w.map.tile_at((7, 4)).typ == TerrainType.DOOR
    # the push-open: C's domove opens a closed door instead of moving
    step(w, MoveCommand(1, 0), _DoorRng(1))
    assert w.map.tile_at((7, 4)).door_mask & DoorMask.ISOPEN
    assert w.hero.pos == (6, 4)
    # and the next step walks through the doorway
    step(w, MoveCommand(1, 0), _DoorRng())
    assert w.hero.pos == (7, 4)


def test_a_generated_level_deep_enough_to_have_secret_doors_is_searchable():
    """The generator side of the command: past depth 2, mklev punches
    secret DOORS (mklev.maybe_sdoor) and secret corridor steps
    (dig_corridor's SCORR).  This is the level generation the search
    exists for -- and the map it works on."""
    found = 0
    for seed in range(1, 9):
        w = new_world(Rng(b"search:%d" % seed), generator=MKLEV, levels=6)
        m = generate_level(w, 5, Rng(b"search-deep:%d" % seed))
        found += sum(
            1
            for row in m.tiles
            for tile in row
            if tile.typ in (TerrainType.SDOOR, TerrainType.SCORR)
        )
    assert found, "a depth-5 mklev level hides doors / corridors to find"
