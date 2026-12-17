"""Tests for the crystal ball (core/detect.py's use_crystal_ball,
furniture_detect, monster_detect and crystal_ball_vision).

C ground truth, arm by arm (detect.c 1205-1368, use_crystal_ball):

* the blind refusal (1213-1216): "Too bad you can't see <the>."
* the impairment gate (1217-1255): a CHARGED ball whose owner is
  cursed or fails the INT roll (oops 8 / 16 / 20) attacks the seer --
  the five-armed switch: too much to comprehend / confuses / damages
  the vision (the resists_blnd arm: "assaults" + "unaffected") /
  zaps the mind / EXPLODES (useup + rnd(30) shard damage); the
  non-explode arms spend one charge (consume_obj_charge).
* the uncharged arm (1257-1267): the funky haze; a CANCELLED ball
  (spe < 0) implodes and is used up.
* the gazing (1297-1357): the charge is spent, then the look-for
  ladder.  The port's ladder default (no defchars -- the caller
  resolves the character) is C's random level_detects arm: one of the
  four words, and ret = 0 -- the nervous tail (1360-1365) never
  fires on this path (the tail is crystal_ball_vision's, pinned
  below: ret 0 -> the 1-in-100 Wizard sighting roll, else "The
  vision is unclear."; ret non-zero -> the unclear line).

monster_detect (797-862): the live-monster presence line; the
failure's strange_feeling ladder (the detector = the ball, used up;
the Hallucination "heebie jeebies" override); the display half and
the cursed wake arm (helpless) are the named skips.

furniture_detect (1090-1134): the whole-map sweep -- the found /
revealed counters and the ladder ("nothing of interest" / "map
already shows all relevant locations"); C returns 0 on EVERY path.

Port renderings pinned here (each documented in the code):

* the hcolor colour word is dropped ("All you see is funky haze.");
* the level_distance half of the level_detects arm is a named skip
  ("You see <word>, somewhere on the dungeon.");
* the tobjnam lines are the capitalised doname
  ("The crystal ball confuses you!" / "... implodes!").

Rng discipline: every die is drawn at C's call site through the
duck-typed _rnl (randint(0, n-1) == rn2(n)); the SeqRng stand-in
POPS its presets, so the tests that walk a gate feed exactly the
draws C would spend.
"""

from conftest import make_hero, make_monster, make_world

from core.detect import (
    crystal_ball_vision,
    furniture_detect,
    monster_detect,
    use_crystal_ball,
)
from core.events import MessageEvent
from core.glyph import Cmap, cmap_to_glyph
from core.objects import ObjType
from core.objects_defs import Prop
from core.types import Item, Map, ObjectType, TerrainType, Tile


class SeqRng:
    """Preset rn2 answers, in order (the conftest SeqRng discipline:
    it POPS -- an exhausted stand-in is the tripwire for an
    unexpected draw).  The values ARE C's rn2() answers; the port's
    _rnl draws randint(0, n-1), so a preset of k means rn2(n) == k."""

    def __init__(self, *values):
        self.values = list(values)

    def randint(self, lo, hi):
        return self.values.pop(0)


def ball(spe=3, blessed=False, cursed=False):
    # the name is the OBJECTS table's plural ("glass orb" -- C's
    # crystal ball is a GLASS ORB in the table; the port's doname
    # renders the stored name, so the lines read "glass orb")
    return Item(
        id="ball",
        otype=ObjectType.TOOL,
        name="glass orb",
        otyp=int(ObjType.CRYSTAL_BALL),
        carrier="player",
        spe=spe,
        blessed=blessed,
        cursed=cursed,
    )


def texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the blind refusal (1213-1216)
# ------------------------------------------------------------


def test_use_crystal_ball_blind_refusal():
    hero = make_hero(blind=5)
    world = make_world(hero=hero, items=[ball()])
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng())
    assert texts(events) == ["Too bad you can't see glass orb."]
    # the refusal spends nothing: the ball keeps its charge
    assert world.items["ball"].spe == 3


# ------------------------------------------------------------
# the uncharged arm (1257-1267): the haze, the implode
# ------------------------------------------------------------


def test_use_crystal_ball_uncharged_haze():
    hero = make_hero()
    world = make_world(hero=hero, items=[ball(spe=0)])
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng())
    assert texts(events) == ["All you see is funky haze."]
    # the haze is DRAW-FREE (C's hcolor(NULL) draw is the port's
    # dropped colour word -- no rng touched)
    assert world.items["ball"].spe == 0


def test_use_crystal_ball_cancelled_ball_implodes():
    hero = make_hero()
    world = make_world(hero=hero, items=[ball(spe=-2)])
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng())
    # C 1266-1267 -> the implode label: useup, the ball is GONE
    assert texts(events) == [
        "All you see is funky haze.",
        "A glass orb implodes!",
    ]
    assert "ball" not in world.items


# ------------------------------------------------------------
# the impairment ladder (1217-1255)
# ------------------------------------------------------------


def test_impairment_gate_uncursed_low_roll():
    # C 1218: charged && (cursed || rnd(oops) > ACURR(A_INT)); the
    # hero's INT is 15, so a roll of 16..20 (rn2(20) == 15..19) fires
    hero = make_hero(uint=15)
    world = make_world(hero=hero, items=[ball(spe=3)])
    # C's draw order: rnd(oops) GATE FIRST (16 > 15 fires), then
    # rnd(100-3*15)=rnd(55) -> impair 1, then rnd(5) -> the arm
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng(19, 0, 0))
    assert texts(events) == ["The crystal ball is too much to comprehend!"]
    # C 1254-1255: the ball survives the zap, one charge poorer
    assert world.items["ball"].spe == 2


def test_impairment_gate_no_roll_when_int_high():
    # rnd(20) == 0..14 does NOT exceed INT 15 -- the gaze runs, the
    # ladder's random arm draws once (rn2(4)); the gate roll is FIRST
    hero = make_hero(uint=15)
    world = make_world(hero=hero, items=[ball(spe=3)])
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng(0, 1))
    assert texts(events) == ["You see Medusa's lair, somewhere on the dungeon."]
    assert world.items["ball"].spe == 2  # C 1332: the charge is spent


def test_impairment_confuse_arm():
    hero = make_hero(uint=15)
    world = make_world(hero=hero, items=[ball(spe=3)])
    # the gate roll fires (19 > 15), rnd(55) -> impair 1, rnd(5) == 1
    # -> arm 2 (confuse)
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng(19, 0, 1))
    assert texts(events) == ["The crystal ball confuses you!"]
    assert hero.confused > 0  # C 1227: make_confused(HConfusion + impair)
    assert world.items["ball"].spe == 2


def test_impairment_blind_arm_resisted():
    hero = make_hero(uint=15, intrinsics={Prop.BLINDED})
    # C 1230: resists_blnd -- the port's Prop.BLINDED (the blindfold's
    # resistance): the "assaults" + "unaffected" pair, NO timeout
    world = make_world(hero=hero, items=[ball(spe=3)])
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng(19, 0, 2))
    assert texts(events) == [
        "The crystal ball assaults your vision.",
        "You are unaffected!",
    ]
    assert hero.blind == 0


def test_impairment_explode_arm():
    hero = make_hero(uint=15)
    world = make_world(hero=hero, items=[ball(spe=3)])
    # the gate roll fires (19 > 15), rnd(55) -> 1, rnd(5) == 4 ->
    # arm 5 (explode), rnd(30) == 1
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng(19, 0, 4, 0))
    assert texts(events) == [
        "The crystal ball explodes!",
        "⚠️ You take 1 damage!",  # apply_damage's own line (the port's losehp ride)
    ]
    assert "ball" not in world.items  # C 1247: useup
    assert hero.hp == 24  # C 1250: rnd(30) == 1 shard damage


def test_impairment_blind_arm_not_resisted():
    hero = make_hero(uint=15)
    world = make_world(hero=hero, items=[ball(spe=3)])
    # the gate roll fires (19 > 15), rnd(55) -> 1, rnd(5) == 2 ->
    # arm 3 (blind): C 1231-1232's make_blinded(BlindedTimeout +
    # impair) -- the port's apply_blind
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng(19, 0, 2))
    assert texts(events) == [
        "The crystal ball damages your vision!",
        "👁️ You are blinded!",
    ]
    assert hero.blind > 0


# ------------------------------------------------------------
# the gazing ladder's random arm (1354-1357) + the nervous tail
# ------------------------------------------------------------


def test_gazing_random_arm_is_draw_free_after_the_choice():
    # C 1354: rn2(SIZE(level_detects)) == rn2(4); the random arm
    # never detects, so the tail never rolls (ret = 0, C 1357)
    hero = make_hero(uint=15)
    world = make_world(hero=hero, items=[ball(spe=3)])
    events = use_crystal_ball(world, hero, world.items["ball"], rng=SeqRng(0, 0))
    assert texts(events) == ["You see Delphi, somewhere on the dungeon."]
    # exactly TWO draws: the gate roll (16 > 15? no -- 0, no fire) +
    # the level pick
    assert world.items["ball"].spe == 2


def test_crystal_ball_vision_tail():
    # C 1360-1365: ret 0 -> the 1-in-100 sighting roll; ret non-zero
    # -> "The vision is unclear." (no draw)
    events = crystal_ball_vision([], 0, SeqRng(0))
    assert texts(events) == ["You see the Wizard of Yendor gazing out at you."]
    events = crystal_ball_vision([], 0, SeqRng(5))
    assert texts(events) == ["The vision is unclear."]
    events = crystal_ball_vision([], 1, SeqRng())
    assert texts(events) == []  # ret non-zero: C prints NOTHING here


# ------------------------------------------------------------
# monster_detect (797-862)
# ------------------------------------------------------------


def test_monster_detect_no_monsters_uses_the_ball_up():
    hero = make_hero()
    world = make_world(hero=hero, items=[ball(spe=3)])
    events, ret = monster_detect(world, hero, world.items["ball"])
    assert ret == 1
    # C 817-821: strange_feeling with the ball as the detector -- the
    # line rides potion.c 1461-1476's ladder, and the ball is used up
    assert "ball" not in world.items
    assert texts(events)


def test_monster_detect_hallucinating_heebie_jeebies():
    hero = make_hero(hallucinating=3)
    world = make_world(hero=hero, items=[ball(spe=3)])
    events, ret = monster_detect(world, hero, world.items["ball"])
    assert ret == 1
    assert texts(events) == ["You get the heebie jeebies."]


def test_monster_detect_presence_line():
    hero = make_hero()
    goblin = make_monster("goblin")
    world = make_world(hero=hero, monsters=[goblin])
    events, ret = monster_detect(world, hero)
    assert ret == 0
    assert texts(events) == ["You sense the presence of monsters."]


def test_monster_detect_dead_monster_is_not_detected():
    hero = make_hero()
    # C's DEADMONSTER is the port's `alive` FIELD (not the hp):
    # a dead fixture sets alive=False (the same shape as
    # test_object_detect's dead-monster pack test)
    goblin = make_monster("goblin", alive=False)
    world = make_world(hero=hero, monsters=[goblin])
    events, ret = monster_detect(world, hero)
    assert ret == 1
    assert texts(events) == []  # no detector: C prints NOTHING (817)


# ------------------------------------------------------------
# furniture_detect (1090-1134)
# ------------------------------------------------------------


def _glyph_tile(typ, glyph):
    from core.types import Tile

    return Tile(typ=typ, glyph=glyph)


def test_furniture_detect_empty_level():
    world = make_world(hero=make_hero())
    events, ret = furniture_detect(world, SeqRng())
    assert ret == 0  # C returns 0 on EVERY path (1133)
    assert texts(events) == ["There seems to be nothing of interest on this level."]


def test_furniture_detect_real_furniture_square_reveals():
    # a throne: C's IS_FURNITURE square (1103).  The square's memory
    # starts unexplored, so the background paint changes it -- the
    # revealed counter fires and C's ladder is SILENT (1120-1123)
    tiles = [[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)]
    tiles[4][6] = Tile(typ=TerrainType.THRONE)
    world = make_world(hero=make_hero(), map=Map(tiles))
    events, ret = furniture_detect(world, SeqRng())
    assert ret == 0
    assert texts(events) == []


def test_furniture_detect_memory_glyph_furniture_counts():
    # a FOUNTAIN square whose memory is ALREADY its own background
    # glyph: found fires (1103), the paint is a no-op (the memory
    # already matches), so the revealed counter stays 0 and C's
    # "already shows" line answers (1120-1123)
    tiles = [[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)]
    fountain_glyph = cmap_to_glyph(Cmap.S_fountain)
    tiles[4][6] = Tile(typ=TerrainType.FOUNTAIN, glyph=fountain_glyph)
    world = make_world(hero=make_hero(), map=Map(tiles))
    events, ret = furniture_detect(world, SeqRng())
    assert ret == 0
    assert texts(events) == ["Your map already shows all relevant locations."]
