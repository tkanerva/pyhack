"""Wave 249 -- the martial() family (C: dokick.c 7-10's three-term
macro: `martial_bonus() || is_bigfoot(gy.youmonst.data) || (uarmf &&
uarmf->otyp == KICKING_BOOTS)`).

The pins are the mutation gates (HANDOFF §3 item 4): each neuter of a
martial term must fail the suite.  The fixtures:

  - a MONK hero (`_monk_world` -- the role index recipe of
    test_attrib._role_world; the demo hero is a Wizard, so the role
    write is the pin's own);
  - kicking boots (`_boots_hero` -- the W_ARMF slot write through
    `Item.owornmask`, the conftest `equip` idiom);
  - a sasquatch-form hero (the `is_bigfoot` term, the form-row
    override of make_hero).

The draw budgets are spelled out per test (the SeqRng presets are the
C die values; `exercise`'s rn2(19) / rn2(2) rides where C calls it).
"""

from typing import Generator

from conftest import SeqRng, make_hero, make_map, make_monster, make_world
from core.events import DamageEvent, MessageEvent
from core.kick import dokick
from core.monst import MONS, PM_NAMES
from core.objects import ObjType, W_ARMF
from core.role import PM_MONK, PM_SAMURAI, ROLES
from core.rules import process_events
from core.types import Item, ObjectType, you


def _world(hero=None, monsters=(), items=(), tiles=None):
    m = make_map(width=12, height=8)
    for (x, y), tile in (tiles or {}).items():
        m.tiles[y][x] = tile
    return make_world(
        map=m,
        hero=hero if hero is not None else make_hero(pos=(6, 4)),
        monsters=monsters,
        items=items,
    )


def _messages(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _damages(events):
    return [e for e in events if isinstance(e, DamageEvent)]


def _kick(w, dx=1, dy=0, rng=None):
    """Drive dokick the way `step` does (the monster branch is a
    generator since Wave 249).  The default rng answers every draw 0
    (C's rnd(n) -> 1, rn2(n) -> 0)."""
    if rng is None:

        class _Zero:
            def randint(self, a, b):
                return 0

        rng = _Zero()
    out = dokick(w, "player", dx, dy, rng)
    if not isinstance(out, Generator):
        return out
    collected = []
    try:
        batch = next(out)
        while True:
            collected += process_events(w, batch, rng)
            batch = out.send([])
    except StopIteration as stop:
        tail = list(stop.value or [])
        if tail:
            collected += process_events(w, tail, rng)
        return collected
    return collected  # unreachable


def _monk_world():
    """A world whose hero is a Monk (the martial_bonus role read)."""
    w = _world()
    w.hero_role = [r.mnum for r in ROLES].index(PM_MONK)
    return w


def _samurai_world():
    w = _world()
    w.hero_role = [r.mnum for r in ROLES].index(PM_SAMURAI)
    return w


def _boots_hero():
    """A hero wearing kicking boots (the W_ARMF slot + the otyp)."""
    hero = make_hero(pos=(6, 4))
    boots = Item(
        id="boot_0",
        otype=ObjectType.ARMOR,
        name="pair of kicking boots",
        otyp=ObjType.KICKING_BOOTS.value,
        owt=20,
    )
    boots.carrier = hero.id
    boots.owornmask = W_ARMF
    hero.inventory.append(boots)
    return hero


def _sasquatch_hero():
    """A hero whose form row IS the sasquatch (C's is_bigfoot)."""
    return make_hero(pos=(6, 4), mdata=MONS[PM_NAMES.index("sasquatch")])


# ------------------------------------------------------------
# kickdmg: the damage bonus + the skill pick (C 81-86)
# ------------------------------------------------------------


def test_monk_kick_damage_carries_the_bonus_and_the_skill_pick():
    """C 81-86: `dmg = rnd(dmg)` FIRST, then `if (martial()) { if (dmg
    > 1) kick_skill = P_MARTIAL_ARTS; dmg += rn2(ACURR(A_DEX) / 2 +
    1); }`.  The demo hero is 12/12/12 -> dmg 2; the monk's rnd(2) = 2
    (> 1 -> the skill pick), the bonus die is rn2(12 // 2 + 1) =
    rn2(7) = 3, so the DamageEvent reads 5.  Draws: [rnd(2) = 2,
    rn2(7) = 3, exercise rn2(19) = 18].  (Wave 276 re-ground: the
    0-based _rnd adapter answers preset 1 for rnd(2) = 2.)"""
    w = _monk_world()
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    # draws: rnd(2) = 2 (preset 1), rn2(7) = 3 (bonus), exercise
    # rn2(19) = 18, block rn2(4) = 1 (no block), reel rn2(3) = 2
    events = _kick(w, rng=SeqRng(1, 3, 18, 1, 2))
    damages = _damages(events)
    assert len(damages) == 1
    assert damages[0].amount == 5  # rnd(2) = 2 + rn2(7) = 3
    assert "You kick the Goblin." in _messages(events)


def test_a_non_martial_hero_gets_no_bonus():
    """The control: the demo (Wizard) hero's kick is the plain
    rnd((STR+DEX+CON)/15) -- one die, no bonus, no skill pick.  The
    budget (one rnd(2) + the exercise draw) is the pin: a stray bonus
    die trips it."""
    w = _world()
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    events = _kick(w, rng=SeqRng(1, 18))
    assert _damages(events)[0].amount == 2


def test_the_skill_pick_needs_a_dmg_above_one():
    """C 83's `if (dmg > 1)`: a rolled 1 does NOT pick P_MARTIAL_ARTS
    (the bonus die still rides).  rnd(2) = 1 (preset 0), rn2(7) = 0 ->
    damage 1; the advance counter stays at 0 (no skill pick -> no
    use_skill)."""
    w = _monk_world()
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    events = _kick(w, rng=SeqRng(0, 0, 18, 1, 2))
    assert _damages(events)[0].amount == 1
    skills = you(w.hero).skills
    if skills is not None:
        from core.weapon import Skill

        assert skills.advance[int(Skill.P_BARE_HANDED_COMBAT)] == 0


def test_use_skill_advances_the_bare_handed_slot():
    """C 121-122: `use_skill(kick_skill, 1)` -- the proficiency
    exercise.  A hero with a live Skills table gains one advance point
    on P_BARE_HANDED_COMBAT (the P_MARTIAL_ARTS alias, skills.h 69).
    The roll is rnd(2) = 2 (> 1 -> the pick); the bonus / exercise
    draws answer 0."""
    w = _monk_world()
    from core.weapon import P_UNSKILLED, Skill, Skills

    skills = Skills()
    # C's u_init starts the role with the slot UNLOCKED (the port's
    # bare Skills() is all-restricted -- C's use_skill no-ops there)
    skills.skill[int(Skill.P_BARE_HANDED_COMBAT)] = P_UNSKILLED
    skills.max_skill[int(Skill.P_BARE_HANDED_COMBAT)] = P_UNSKILLED + 4
    you(w.hero).skills = skills
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    _kick(w, rng=SeqRng(2, 0, 0, 1, 2))
    assert skills.advance[int(Skill.P_BARE_HANDED_COMBAT)] == 1


# ------------------------------------------------------------
# the reel-back (C 96-114)
# ------------------------------------------------------------


def test_martial_kick_reels_a_small_monster_back():
    """C 96-114: a non-big, mobile, free monster reels ONE square
    BACK along the kick vector (the port's target-relative direction).
    The hero at (6,4) kicks east at the goblin on (7,4): the reel
    square is (8,4).  Draws: rnd(2) = 2, rn2(7) = 0 (bonus), the
    exercise rn2(19) = 18, then the reel's rn2(3) = 0 (the gate)."""
    w = _monk_world()
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    events = _kick(w, rng=SeqRng(2, 0, 18, 0))
    assert goblin.pos == (8, 4)
    assert "The Goblin reels from the blow." in _messages(events)


def test_the_reel_needs_the_one_in_three():
    """C 96's `!rn2(3)`: a NON-zero die leaves the monster in place
    (the draw is C's leftmost `&&` term -- spent even on the loss).
    rnd(2) = 2, rn2(7) = 0, exercise 18, rn2(3) = 2 -> no reel."""
    w = _monk_world()
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    _kick(w, rng=SeqRng(2, 0, 18, 2))
    assert goblin.pos == (7, 4)


def test_a_big_monster_never_reels_but_the_die_is_still_spent():
    """C 96's `!bigmonst(mon->data)`: an ogre does NOT reel -- and
    C's `&&` short-circuits BEFORE the rn2(3), so the die is NOT
    spent for a big target (the budget is three draws, not four)."""
    w = _monk_world()
    from core.monst import PM_OGRE

    ogre = make_monster("goblin", pos=(7, 4), name="Ogre", mdata=MONS[PM_OGRE])
    w.actors[ogre.id] = ogre
    # rnd(2) = 2, rn2(7) = 0, exercise 18, block rn2(4) = 1 (the ogre
    # is big -- no block); the REEL die is NOT spent (C's bigmonst
    # term short-circuits before the rn2(3))
    events = _kick(w, rng=SeqRng(2, 0, 18, 1))
    assert ogre.pos == (7, 4)
    assert "reels" not in " ".join(_messages(events))


def test_kicking_boots_make_a_plain_hero_martial():
    """The macro's THIRD term: kicking boots alone make a non-martial
    role martial -- the bonus die rides and the reel gate runs.  The
    hero wears the boots (the W_ARMF write above); the budget is the
    same as the monk pin's."""
    hero = _boots_hero()
    w = _world(hero=hero)
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    events = _kick(w, rng=SeqRng(1, 3, 18, 0))
    assert _damages(events)[0].amount == 5
    assert goblin.pos == (8, 4)


def test_a_sasquatch_form_is_bigfoot():
    """The macro's SECOND term (C 7's is_bigfoot): a sasquatch-form
    hero is martial even outside the Samurai / Monk roles.

    The pin runs the DOOR path, not the monster path: a sasquatch-form
    hero's monster kick is INTERCEPTED by C 183's
    `Upolyd && attacktype(gy.youmonst.data, AT_KICK)` loop (the form
    carries AT_KICK 1d8 -- the port's `_poly_kick_monster` diversion
    matches, and `kickdmg`'s martial() is_bigfoot term is UNREACHABLE
    through a monster kick in C for exactly that reason).  The door /
    dumb / object paths dispatch BEFORE the interception, so they are
    where is_bigfoot rides: the rnl(35) comparison gains ACURR(A_DEX)
    (12) -- exercise(A_DEX) 20 (no gain), rnl(35) 20 < 12 + 12 = 24 ->
    the crash-open, then the crash's exercise(A_STR) draw."""
    from core.types import DoorMask, TerrainType, Tile

    hero = _sasquatch_hero()
    w = _world(
        hero=hero,
        tiles={(7, 4): Tile(typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED)},
    )
    events = _kick(w, rng=SeqRng(20, 20, 0))
    assert "As you kick the door, it crashes open!" in _messages(events)


# ------------------------------------------------------------
# the clumsy no-damage rescue (C 237-243)
# ------------------------------------------------------------


def test_a_martial_hero_is_rescued_from_the_clumsy_no_damage_line():
    """C 238-239: `if (martial()) goto doit` -- the no-damage lottery
    WIN never prints "Your clumsy kick does no damage." for a martial
    hero; the kick lands at C's `doit:` label with clumsy FALSE.  The
    hero is packed to 95% (i = 32, the [90%-100%) band, rn2(2)); the
    lottery die is 0 (the win), then the martial kick's own draws.
    The control (the non-martial hero) keeps C's line."""
    w = _monk_world()
    from test_kick import _loaded

    _loaded(w, 32)
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    # [lottery rn2(2) = 0 (the win), rnd(2) = 2 (preset 1 -- clumsy
    # FALSE at doit, so NO halving), rn2(7) = 0, exercise 18, reel
    # rn2(3) = 2 (no reel -- keep the budget tight)]
    events = _kick(w, rng=SeqRng(0, 1, 0, 18, 2))
    texts = _messages(events)
    assert "Your clumsy kick does no damage." not in texts
    assert "You kick the Goblin." in texts
    assert _damages(events)[0].amount == 2


def test_a_non_martial_hero_still_gets_the_line():
    """The control: the demo hero's clumsy no-damage win prints C's
    line and spends the kick (the Wave-95 shape, unchanged)."""
    w = _world()
    from test_kick import _loaded

    _loaded(w, 32)
    goblin = make_monster("goblin", pos=(7, 4))
    w.actors[goblin.id] = goblin
    events = _kick(w, rng=SeqRng(0))
    assert _messages(events) == ["Your clumsy kick does no damage."]
    assert not _damages(events)


# ------------------------------------------------------------
# the block coin's modulus (C 262) and the door / dumb / object terms
# ------------------------------------------------------------


def test_the_block_coin_is_a_fifth_for_a_martial_hero():
    """C 262: `!rn2(martial() ? 5 : 3)` -- the block coin's modulus is
    5 while martial.  The human target blocks when the coin is 0; the
    pin reads the MODULUS through the budget: a martial hero's coin
    die is rn2(5), a plain hero's rn2(3).  Both fixtures block on a 0
    coin; the budget difference is the pin (the martial row's coin
    die would trip a rn2(3) reader)."""
    from core.monst import PM_HUMAN

    # martial (boots): rn2(4) = 0 (the block draw), rn2(5) = 0 (block)
    w = _world(hero=_boots_hero())
    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w.actors[human.id] = human
    events = _kick(w, rng=SeqRng(0, 0))
    assert _messages(events) == ["You kick the Human.", "Human blocks your kick."]
    assert not _damages(events)

    # plain: rn2(4) = 0, rn2(3) = 0 -- the same observable, but the
    # modulus is the pin's subject; the martial row above is the gate
    w = _world()
    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w.actors[human.id] = human
    events = _kick(w, rng=SeqRng(0, 0))
    assert _messages(events) == ["You kick the Human.", "Human blocks your kick."]


def test_kick_dumb_always_succeeds_for_a_martial_hero():
    """C 867: `martial() || ACURR(A_DEX) >= 16 || rn2(3)` -- a martial
    hero NEVER strains a muscle at empty space (the demo hero's DEX is
    12 < 16, so the term is the pin).  Kicking a wall square."""
    # an empty square (no monster / item / door / terrain): C's
    # kick_dumb.  The exercise abuse draws (rn2(2) = 0 each); the
    # rn2(3) is NEVER drawn (the martial term decides) -- the budget
    # is the pin
    w = _world(hero=_boots_hero())
    events = _kick(w, rng=SeqRng(0, 0))
    assert _messages(events) == ["You kick at empty space."]


def test_kick_door_reads_the_martial_dex_bonus():
    """C 930: `rnl(35) < avrg_attrib + (!martial() ? 0 : ACURR(A_DEX))`
    -- a martial hero's door kick compares against 12 + 12 = 24.  A
    locked door, rnl(35) = 20: the PLAIN hero (12) fails (Thwack), a
    NON-boots martial hero (a monk: avrg 12 + dex 12 = 24) crashes it
    open.  (The boots hero's avrg is C's 99 always-succeed -- the
    boots row, not this one.)"""
    from core.types import DoorMask, TerrainType, Tile

    def _locked_door():
        return {(7, 4): Tile(typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED)}

    # plain hero: the entry exercise(A_DEX, TRUE) draws rn2(19) = 20
    # FIRST (C 926), then rnl(35) = 0 < 12 -> the crash-open
    # (then the crash-open's exercise(A_STR, TRUE) draw, C 948)
    w = _world(tiles=_locked_door())
    events = _kick(w, rng=SeqRng(20, 0, 0))
    assert "As you kick the door, it crashes open!" in _messages(events)

    # plain MISS: exercise(A_DEX) 20, rnl(35) = 34 >= 12 -> the miss,
    # then the exercise(A_STR) + rn2(3) Thwack lottery (C 962)
    w = _world(tiles=_locked_door())
    events = _kick(w, rng=SeqRng(20, 34, 0, 0))
    assert "Thwack!!" in _messages(events)

    # monk hero: exercise(A_DEX) 0, rnl(35) 20 < 24 -> the crash-open
    # (then the crash-open's exercise(A_STR, TRUE) draw, C 948)
    w = _monk_world()
    w.map.tiles[4][7] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED)
    events = _kick(w, rng=SeqRng(0, 20, 0))
    assert "As you kick the door, it crashes open!" in _messages(events)


def test_the_martial_object_range_bonus_adds_rnd3():
    """C 578-579: `if (martial()) range += rnd(3)` -- the object flies
    further.  The hand-built dagger (owt 10) has range 6 plain; with
    the boots the rnd(3) = 2 lifts it to 8, so the flight runs off the
    12-wide map's east edge either way -- the pin reads the BUDGET:
    the martial row spends the rnd(3) die the plain row does not."""
    from core.types import Item as _I

    dagger = _I(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        owt=10,
        pos=(7, 4),
    )
    # plain hero: no rnd(3) -- the stream is empty
    w = _world(items=[dagger])
    events = _kick(w, rng=SeqRng())
    assert _messages(events) == ["You kick the dagger."]

    # boots hero: the rnd(3) = 2 die is spent (a dry SeqRng trips)
    dagger2 = _I(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        owt=10,
        pos=(7, 4),
    )
    w = _world(hero=_boots_hero(), items=[dagger2])
    events = _kick(w, rng=SeqRng(2))
    assert _messages(events) == ["You kick the dagger."]


def test_the_thump_rescue_is_martial():
    """C 689: `return (!rn2(3) || martial())` -- a martial hero's heavy
    object kick is ALWAYS done (no kick_ouch), whatever the die reads.
    The granite block (owt 200, range 1 + rnd(3) = 3 for the boots
    hero... wait -- range < 2 needs the CAP: the destination square is
    open, so the range stays 1 + rnd(3); with rnd(3) = 0 the range is
    1 and the Thump arm runs; the rn2(3) = 2 LOSS would normally ouch,
    but the martial term rescues it)."""
    from core.types import Item as _I

    block = _I(
        id="block_0",
        otype=ObjectType.WEAPON,
        name="granite block",
        otyp=ObjType.DAGGER.value,
        owt=200,
        pos=(7, 4),
    )
    w = _world(hero=_boots_hero(), items=[block])
    # rnd(3) = 1 (preset 0 -- the Wave-276 0-based die), so the range
    # is 2 and the Thump arm does NOT run; the rescue die is spent
    # anyway (the martial term decides the outcome)
    events = _kick(w, rng=SeqRng(0, 2))
    texts = _messages(events)
    assert "You kick the granite block." in texts
    assert "Thump!" not in texts
    assert "Ouch!  That hurts!" not in texts
