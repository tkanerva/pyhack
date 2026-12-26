"""Tests for the wand system.

SCOPE: the port's entry point is
``core.zap.use_wand(world, actor_id, WandType, Direction, rng)`` -- a
PORT MODEL command.  C has no such function: it has ``dozap`` (zap.c
2641-2697) -> ``weffects`` (3444-3490) -> the ray walker ``dobuzz``
(4793-5051) -> the per-type damage ``zhitm`` (4251-4412), with the zap
type built out of the object type by
``BZ_U_WAND(BZ_OFS_WAN(otyp))`` (hack.h 1493-1497).  Every assertion here
is therefore about the port's model, and where a number is the port's own
it says so instead of wearing C's name.

Three port models recur below and are not repeated in every docstring:

* **the wand is an argument, not a getobj answer.**  C picks the object
  with ``getobj("zap", zap_ok, ...)`` (zap.c 2652-2654), so it asks, and
  a refusal costs no turn (ECMD_CANCEL).
* **a spent wand is deleted.**  C never deletes a wand that ran out:
  ``dozap`` calls useupall() only when ``obj->spe < 0`` after the zap
  (2691-2693), i.e. after ``zappable`` wrested a last charge out of an
  already empty wand (2530-2534).  A wand generated with charges
  (mkobj.c 1123-1124: ``rn1(5, 4)`` = 4..8 for a RAY wand) simply ends at
  0 and stays in the pack.
* **one straight beam, no bounce.**  C's ``dobuzz`` bounces the bolt off
  a map edge or STONE square (``goto make_bounce``, 4848-4849); the
  port's beam stops at its limit instead (the bounce is PLAN-BREATH
  phase D).  The to-hit roll (``zap_hit``, rn2(20), 4718-4734) landed
  with phase B, so every pinned sequence below carries a comment per
  draw position.
"""

from core import Direction
from core.events import MessageEvent
from core.types import Item, ObjectType, WandType
from core.zap import use_wand
from conftest import SeqRng, make_monster, make_world


def world_with_wand(wand_type, **monster_kw):
    """A hero carrying one wand with ``spe == 1`` and a goblin two
    squares east of him.

    ``spe`` is the charge count (C: obj->spe); 1 is a hand-built fixture
    -- a generated RAY wand starts with 4..8 (mkobj.c 1123-1124) -- and
    one zap empties it, which is what makes the port's "delete the spent
    wand" model visible at all.
    """
    mon = make_monster(pos=(8, 4), **monster_kw)
    w = make_world(monsters=[mon])
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=1,
        wand_type=wand_type,
        carrier="player",
    )
    w.items["wand_0"] = wand
    w.hero.inventory.append(wand)
    return w


def test_fire_wand_deals_six_d6_damage():
    """A wand of fire does ``d(nd, 6)`` with ``nd = 6`` -- 6d6, 6..36 --
    not a flat 6.

    C: ``weffects``' ray branch is ``ubuzz(BZ_U_WAND(BZ_OFS_WAN(otyp)),
    (otyp == WAN_MAGIC_MISSILE) ? 2 : 6)`` (zap.c 3477-3479), and
    ``zhitm``'s ZT_FIRE arm is ``tmp = d(nd, 6)`` (zap.c 4279).  The
    first draw of a ray is its range, ``range = rn1(7, 7)`` = 7 + rn2(7)
    = 7..13 (zap.c 4837; hack.h 1552 defines ``rn1(x,y)`` as ``rn2(x)+y``
    in this tree), then come the six damage dice.

    The presets are two 2s and five 1s, i.e. 7 points of damage: a
    "flat 6" model would leave the 8 hp goblin on 2, 6d6 leaves it on 1,
    so the SUM is pinned and not just the size of one die (all-ones
    presets make 6d6 and a flat 6 indistinguishable).

    Phase B (dobuzz part 1) added the ``zap_hit`` rn2(20) between the
    range and the dice, so the sequence now carries eight presets, one
    per draw position: the range, the to-hit, then six d6 (five 1s and
    a 2 = 7 damage).  The to-hit preset is 1 (chance = 1) -- against
    the goblin's find_mac of 7 that hits (3 - 1 < 7) -- and the range
    preset is 2, so the beam reaches the target two squares away; after
    the hit ``range -= 2`` empties it (C 4965), so nothing is drawn
    past the goblin and the eighth preset IS the sixth die.

    Wave 223 (the item-destruction tail, zhitm ZT_FIRE 4285-4290)
    appends burnarmor's ``rn2(5)``: preset 1 (the torso tier) exits
    TRUE on the first roll -- the goblin wears nothing, so the two
    ``!rn2(3)`` gates are still spent (preset 1 each, skipping the
    destroy_items / ignite_items calls).
    """
    w = world_with_wand(WandType.FIRE)
    # range rn1(7,7), zap_hit rn2(20), then the six d6, then
    # burnarmor rn2(5) and the two !rn2(3) gates
    use_wand(
        w,
        "player",
        WandType.FIRE,
        Direction.E,
        SeqRng(2, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1),
    )
    assert w.actors["goblin_0"].hp == 1  # 8 - 7
    # PORT MODEL: the port drops the spent wand; C leaves it at spe 0.
    assert w.items == {}


def test_death_wand_does_not_hurt_undead():
    """Undead are on C's "the death ray does nothing" list.

    C's ``zhitm`` ZT_DEATH arm (zap.c 4313-4355) first lets the Death
    monster itself off (``mon->data == &mons[PM_DEATH]`` -> healmon,
    4315-4321), then shields every target matching ``nonliving(mon->data)
    || is_demon(mon->data) || is_vampshifter(mon) || resists_magm(mon)``
    (4322-4327).  ``nonliving(ptr)`` is ``is_undead(ptr) ||
    ptr == &mons[PM_MANES] || weirdnonliving(ptr)``, the last being
    ``is_golem(ptr) || mlet == S_VORTEX`` (mondata.h 218-220), and
    ``is_demon`` is the M2_DEMON bit, not S_DEMON (mondata.h 110; the
    Riders are S_DEMON without it, monsters.h 3141-3143).  So the port's
    "undead / demon / golem" covers three of C's seven escapes; the
    manes, vortex, vampshifter and magic-resistance arms are not
    modelled.  Everything else takes ``tmp = mon->mhp + 1`` (4354): the
    ray kills outright, with no damage dice and no saving throw.

    Both checks are flag tests, not rolls, so a resisted death ray draws
    NO damage dice -- but phase B's ``zap_hit`` rolls one rn2(20) per
    monster square BEFORE the effect (the to-hit is rolled even against
    a resisting target, C 4886), so the sequence is the range then the
    to-hit.  The to-hit preset is 1 (chance = 1) against the goblin's
    find_mac of 7: 3 - 1 < 7, a hit -- the resistance is what stops the
    ray, not a miss.  ``max_hp=20`` against ``hp=3`` is there so that a
    *heal* would show up as loudly as a wound: the old demo's "undead
    absorb the death ray" is not C (C heals only the Death monster
    itself, 4315-4321), so this pins "neither healed nor hurt".  The
    range preset is 2 so that the beam reaches the goblin two squares
    away; a beam that fell short would leave hp at 3 for the wrong
    reason.
    """
    w = world_with_wand(WandType.DEATH, is_undead=True, hp=3, max_hp=20)
    # range rn1(7,7), zap_hit rn2(20) -- no dice: resisted
    ev = use_wand(w, "player", WandType.DEATH, Direction.E, SeqRng(2, 1))
    assert w.actors["goblin_0"].hp == 3  # resisted: neither healed nor hurt
    # PORT MODEL, the port's rendering: C's only line for this hit is the
    # generic "The bolt hits the goblin." (dobuzz 4949-4950 -> hit(),
    # zap.c 3569-3582) -- the shield effect prints no text at all, it is
    # sparkle glyphs (shieldeff, display.c 1109-1124).
    assert any("is unaffected" in e.text for e in ev if isinstance(e, MessageEvent))


def test_sleep_wand_puts_to_sleep():
    """PORT MODEL: the port sets ``Monster.sleeping = 25``.

    C's wand of sleep is a RAY like fire and death, so it lands in
    ``zhitm``'s ZT_SLEEP arm: ``tmp = 0;`` then
    ``sleep_monst(mon, d(nd, 25), WAND_CLASS)`` with the same ``nd = 6``
    (zap.c 4306-4312), i.e. 6d25 = 6..150.  ``sleep_monst`` (mhitm.c
    1222-1246) adds the target's existing ``mfrozen``, caps the total at
    127 and clears ``mcanmove``; it does NOT touch ``msleeping`` -- a
    zapped monster is *paralysed* for N turns, not asleep.  It bails out
    (shield, no effect) on ``resists_sleep(mon) || defended(mon, AD_SLEE)
    || resist(mon, WAND_CLASS, ...)``.

    The pinned 25 is a port constant that happens to equal the die's
    maximum in C's ``d(nd, 25)``, and no draw is taken for it.  Phase
    B's ``zap_hit`` adds one rn2(20) between the range and the effect
    (the to-hit rolls even against a sleeping-capable target), so the
    sequence is the range (2, the beam reaches a target two squares
    away) then the to-hit (1: chance 1 < find_mac 7, a hit).
    ``test_potions.py`` pins the same 25 for the sleeping-gas trap and
    for this wand, so it is a port-wide duration (C: ``rnd(25)`` for the
    trap, trap.c 1578), documented here rather than changed.

    C's feedback is only the generic hit line with ``exclam(0)`` = "."
    (zap.c 3560-3567, 4949-4950); "falls asleep" is the *potion*'s line
    (potion.c 1805), not the wand's.
    """
    w = world_with_wand(WandType.SLEEP)
    # range rn1(7,7), zap_hit rn2(20) -- the sleep itself draws nothing
    use_wand(w, "player", WandType.SLEEP, Direction.E, SeqRng(2, 1))
    assert w.actors["goblin_0"].sleeping == 25


def test_demon_resists_fire_wand():
    """PORT MODEL: the port reads ``Monster.is_demon`` as fire resistance.

    C has no such shortcut.  ``zhitm``'s ZT_FIRE arm shields the target on
    ``resists_fire(mon) || defended(mon, AD_FIRE)`` (zap.c 4275-4278), and
    ``resists_fire`` is ``Resists_Elem(mon, FIRE_RES)`` (monst.h 286),
    which tests ``(mresists | mextrinsics | mintrinsics) & MR_FIRE``
    (mondata.c 129-172) -- a permonst ROW flag plus instance resistances
    and artifacts; the demon bit is not consulted.  All the M2_DEMON rows
    in monsters.h do carry MR_FIRE, which is why the port's shortcut
    usually agrees, but it is not the rule: the djinni is mlet S_DEMON
    with ``MR_POISON | MR_STONE`` only (monsters.h 3188-3194) and burns.

    The shield ``break`` happens before ``tmp = d(nd, 6)`` (4279), so no
    damage dice are rolled -- but phase B's ``zap_hit`` still spends one
    rn2(20) on the monster square before the effect (C rolls the to-hit
    first, 4886), so the sequence is the range then the to-hit.  The
    to-hit preset 1 is a HIT against the goblin's find_mac of 7
    (3 - 1 < 7), so "hp unchanged" cannot mean "the ray missed"; the
    range preset of 2 keeps the beam reaching a target two squares
    away.
    """
    w = world_with_wand(WandType.FIRE, is_demon=True)
    # range rn1(7,7), zap_hit rn2(20) -- no dice: fire resistance
    use_wand(w, "player", WandType.FIRE, Direction.E, SeqRng(2, 1))
    assert w.actors["goblin_0"].hp == 8  # untouched


def test_no_target_still_consumes_charge():
    """C charges the wand before it knows what the beam will reach.

    ``dozap``'s first gate after getobj is ``zappable(obj)`` (zap.c
    2659), and ``zappable`` does the ``wand->spe--`` itself
    (2528-2536) -- BEFORE the ``getdir`` call whose cancellation would
    otherwise be free.  A beam that runs its range out with nothing in
    the way (``dobuzz`` 4843-4965) has therefore still cost a charge, so
    "no target still consumes a charge" is C's answer, not just the
    port's.

    The *deletion* is the port's: see the module docstring -- C's wand
    ends at ``spe == 0`` and stays in the pack.  The off-map goblin is a
    port fixture too; in C a bolt that leaves the map bounces
    (``!isok(sx, sy) -> make_bounce``, 4848-4849) and can come back at
    the hero, and ``m_at`` never sees a square that is not on the map.
    """
    w = world_with_wand(WandType.FIRE)
    w.actors["goblin_0"].pos = (50, 4)  # off the 12-wide map
    use_wand(w, "player", WandType.FIRE, Direction.E, SeqRng(1))
    assert w.items == {}  # the charge is gone (C spends it too)
    assert w.actors["goblin_0"].hp == 8


def test_missing_wand_is_a_message_not_a_crash():
    """The refusal is a message, and the turn is not spent.

    C: ``dozap`` asks ``getobj("zap", zap_ok, ...)`` (zap.c 2652) and
    ``zap_ok`` accepts WAND_CLASS only (2631-2637); with no wand in the
    pack getobj prints "You don't have anything to zap." and answers a
    null object, so ``dozap`` returns ECMD_CANCEL (invent.c 1912-1914;
    zap.c 2653-2654) -- no charge, no beam, no turn.

    The port's wording (a line that mentions the *wand*) is its own
    rendering of that refusal, in the same family as the other suites'
    "You don't have such a potion."; nothing is dealt or moved.
    """
    w = make_world(monsters=[make_monster(pos=(8, 4))])
    ev = use_wand(w, "player", WandType.FIRE, Direction.E, SeqRng())
    msgs = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert msgs, "a missing wand must give a message, not a crash"
    assert "wand" in msgs[0].lower()
    assert w.actors["goblin_0"].hp == 8  # nothing was zapped


# ------------------------------------------------------------
# flashburn / mon_spell_hits_spot (Wave 222 -- zap.c 3074-3094,
# 5514-5547)
# ------------------------------------------------------------

from core import engrave, zap  # noqa: E402
from core.events import StatusEvent  # noqa: E402
from core.monst_defs import AD_COLD, AD_ELEC, AD_FIRE, AD_MAGM  # noqa: E402
from core.objects_defs import Prop  # noqa: E402
from core.rules import run_effects  # noqa: E402
from core.types import you  # noqa: E402
from conftest import make_hero  # noqa: E402


def test_flashburn_blinds_with_the_c_line_and_status():
    """zap.c 3076-3081: not resists_blnd -> "You are blinded by the
    flash!" + make_blinded(duration, FALSE) (the port's blind
    StatusEvent intent, duration passed through)."""
    w = make_world(hero=make_hero())
    events = zap.flashburn(w, 42)
    assert events == [
        MessageEvent("You are blinded by the flash!"),
        StatusEvent(target="player", effect="blind", duration=42),
    ]
    # driven through the choke point the counter lands
    run_effects(w, _flashburn_gen(events), SeqRng())
    assert w.hero.blind == 42


def _flashburn_gen(events):
    yield events


def test_flashburn_resists_when_already_blind():
    """zap.c 253 (resists_blnd): Blind -> TRUE, so flashburn is a
    no-op (no line, no duration change)."""
    hero = make_hero()
    hero.blind = 10
    w = make_world(hero=hero)
    assert zap.flashburn(w, 42) == []
    assert w.hero.blind == 10


def test_flashburn_resists_a_blinded_hero_via_the_property():
    """zap.c 267-270 (the Blnd_resist catchall): the port's Prop.BLINDED
    property (the blindfold / towel carry it) makes resists_blnd TRUE."""
    hero = make_hero()
    you(hero).intrinsics.add(Prop.BLINDED)
    w = make_world(hero=hero)
    assert zap.flashburn(w, 42) == []


def test_flashburn_resists_an_unaware_hero():
    """zap.c 253: Unaware (sleeping / fainted) -> resists_blnd TRUE."""
    hero = make_hero()
    hero.sleeping = 3
    w = make_world(hero=hero)
    assert zap.flashburn(w, 42) == []


def test_mon_spell_hits_spot_wipes_a_missile_engraving():
    """zap.c 5523-5528: AD_MAGM wipes ``strlen(etext) + d(6, 6)``
    characters of the engraving at the spot.  The engraving is DUST,
    so wipe_engr_at skips the collapse draw and spends exactly two
    draws per degraded character: the d(6, 6) roll is six 1s (6),
    cnt = 5 + 6 = 11 -- more than the text length, so every pass
    degrades something; with index 0 / use_rubout 0 every pass hits
    '?' (a punctuation hit -> space), and the leading-space strip
    leaves the engraving empty and deleted."""
    w = make_world(hero=make_hero(pos=(6, 4)))
    engrave.make_engr_at(w.map, 6, 4, "Elber", engrave.E_DUST)
    # d(6, 6) is six 1s -> cnt = 5 + 6 = 11 passes.  The stream walks
    # indices 0..4 with use_rubout 0: the first five passes degrade
    # each character to '?', the next five turn each '?' into a space
    # (the punctuation arm), the last pass hits a space and is spent.
    # The wipeout trailing trim empties the text, so wipe_engr_at
    # deletes the engraving (C 287-288).
    rng = SeqRng(*([1] * 6), *(v for i in range(11) for v in (i % 5, 0)))
    result, events = run_effects(
        w, zap.mon_spell_hits_spot(w, (6, 4), AD_MAGM, rng), rng
    )
    assert w.map.tile_at((6, 4)).engr is None


def test_mon_spell_hits_spot_fire_and_cold_keep_the_engraving():
    """zap.c 5523: only AD_MAGM / AD_ACID touch the engraving; the
    fire / cold halves go straight to zap_over_floor, which is a
    no-op on a plain floor square -- no draw, no change."""
    w = make_world(hero=make_hero(pos=(6, 4)))
    engrave.make_engr_at(w.map, 6, 4, "Elber", engrave.E_DUST)
    for adtyp in (AD_FIRE, AD_COLD, AD_ELEC):
        result, events = run_effects(
            w, zap.mon_spell_hits_spot(w, (6, 4), adtyp, SeqRng()), SeqRng()
        )
        assert w.map.tile_at((6, 4)).engr.text == "Elber"
        assert events == []


# ------------------------------------------------------------
# zap_over_floor's damage-type switch (Wave 285): the terrain arms
# (zap.c 5176-5388) -- fire over ice / pool / fountain, cold over
# pool / lava, poison-gas clouds, lightning / acid over iron bars.
# ------------------------------------------------------------


def _terrain_world(pos=(6, 4), typ=None, wall_info=0, hero_pos=(1, 1)):
    """A make_world whose tile at ``pos`` has terrain ``typ``."""
    w = make_world(hero=make_hero(pos=hero_pos))
    if typ is not None:
        tile = w.map.tile_at(pos)
        tile.typ = typ
        tile.wall_info = wall_info
    return w


def test_zap_over_floor_fire_melts_ice():
    """zap.c 5187-5188: fire over ICE runs melt_ice -- the tile becomes
    POOL and the 'ice crackles and melts' line is spoken."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.ICE)
    rangemod, events = run_effects(
        w, _zap.zap_over_floor(w, (6, 4), _zap.ZT_FIRE, SeqRng()), SeqRng()
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.POOL
    assert rangemod == 0
    assert any(
        isinstance(e, MessageEvent) and "ice crackles and melts" in e.text
        for e in events
    )


def test_zap_over_floor_fire_evaporizes_a_pool():
    """zap.c 5189-5242: fire over a POOL evaporates it -- the tile
    becomes ROOM (the pit write is the named waterlevel tail) and the
    range drops by 3.  C's steam cloud is live: `create_gas_cloud(x, y,
    rnd(5), 0)` (5200), drawn BEFORE the tile write, as C does it.

    Draws: the rnd(5) (preset 0 -> cloudsize 1, which breaks the grow
    loop at once), then create_gas_cloud's ttl rn1(3, 4) (preset 0 ->
    4 turns)."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.POOL)
    rangemod, events = run_effects(
        w, _zap.zap_over_floor(w, (6, 4), _zap.ZT_FIRE, SeqRng(0, 0)), SeqRng()
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.ROOM
    assert rangemod == -3
    # the harmless steam cloud is on the square (damage 0)
    steam = [reg for reg in w.regions if (6, 4) in reg.squares]
    assert len(steam) == 1 and steam[0].damage == 0
    assert any(
        isinstance(e, MessageEvent) and "water evaporates" in e.text for e in events
    )


def test_zap_over_floor_fire_steams_a_fountain():
    """zap.c 5243-5249: fire over a FOUNTAIN makes steam and dries it
    up -- the tile becomes ROOM, the range drops by 1, and the steam is
    C's `create_gas_cloud(x, y, rnd(3), 0)` (5244) with the message
    after it.

    Draws: the rnd(3) (preset 0 -> cloudsize 1, which breaks the grow
    loop at once), then create_gas_cloud's ttl rn1(3, 4) (preset 0 ->
    4 turns)."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.FOUNTAIN)
    rangemod, events = run_effects(
        w, _zap.zap_over_floor(w, (6, 4), _zap.ZT_FIRE, SeqRng(0, 0)), SeqRng()
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.ROOM
    assert rangemod == -1
    steam = [reg for reg in w.regions if (6, 4) in reg.squares]
    assert len(steam) == 1 and steam[0].damage == 0
    assert any(
        isinstance(e, MessageEvent) and "Steam billows" in e.text for e in events
    )


def test_zap_over_floor_cold_freezes_a_pool():
    """zap.c 5252-5336: cold over a POOL freezes it -- the tile becomes
    ICE, rangemod -3, and no draw is spent (the chance roll fires only
    for lavawalls)."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.POOL)
    rangemod, events = run_effects(
        w, _zap.zap_over_floor(w, (6, 4), _zap.ZT_COLD, SeqRng()), SeqRng()
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.ICE
    assert rangemod == -3
    assert any(
        isinstance(e, MessageEvent) and "water freezes" in e.text
        for e in events
    )


def test_zap_over_floor_cold_freezes_lava_to_room():
    """zap.c 5288: cold over LAVAPOOL turns it to ROOM (the lava cools
    and solidifies), rangemod -3."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.LAVAPOOL)
    rangemod, events = run_effects(
        w, _zap.zap_over_floor(w, (6, 4), _zap.ZT_COLD, SeqRng()), SeqRng()
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.ROOM
    assert rangemod == -3


def test_zap_over_floor_lightning_melts_ironbars():
    """zap.c 5362-5383: lightning over IRONBARS melts it on a rn2(10)
    fail (preset 0 -> rn2(10) == 0, the 1-in-10 melt) -- the tile
    becomes ROOM and rangemod drops by 3.  A preset of 5 passes the
    roll and leaves the bars intact."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.IRONBARS)
    rangemod, events = run_effects(
        w, _zap.zap_over_floor(w, (6, 4), _zap.ZT_LIGHTNING, SeqRng(0)), SeqRng()
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.ROOM
    assert rangemod == -3

    w = _terrain_world(typ=TerrainType.IRONBARS)
    rangemod, events = run_effects(
        w,
        _zap.zap_over_floor(w, (6, 4), _zap.ZT_LIGHTNING, SeqRng(5)),
        SeqRng(),
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.IRONBARS
    assert rangemod == 0


def test_zap_over_floor_acid_corrodes_ironbars():
    """zap.c 5361-5383: acid over IRONBARS corrodes it away (no rn2(10)
    pass roll -- that is the lightning arm only)."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.IRONBARS)
    rangemod, events = run_effects(
        w, _zap.zap_over_floor(w, (6, 4), _zap.ZT_ACID, SeqRng()), SeqRng()
    )
    assert w.map.tile_at((6, 4)).typ == TerrainType.ROOM
    assert rangemod == -3
    assert any(
        isinstance(e, MessageEvent) and "corrode away" in e.text for e in events
    )


def test_zap_over_floor_poison_gas_places_a_cloud():
    """zap.c 5350-5356: ZT_POISON_GAS over a ZAP_POS square places a
    1x1 gas cloud (damage 8)."""
    from core import zap as _zap
    from core.types import TerrainType
    from core.rules import run_effects

    w = _terrain_world(typ=TerrainType.POOL)
    # create_gas_cloud draws the ttl only (cloudsize 1 breaks before the
    # shuffle loop): rn2(3) + 4.
    run_effects(
        w,
        _zap.zap_over_floor(w, (6, 4), _zap.ZT_POISON_GAS, SeqRng(0)),
        SeqRng(),
    )
    clouds = [
        reg for reg in w.regions if (6, 4) in reg.squares and reg.damage == 8
    ]
    assert len(clouds) == 1
