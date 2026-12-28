"""PLAN-ITEMS phase F wave F1 -- the engrave gates + the small half.

Ground truth: src/engrave.c -- `can_reach_floor` (187-215),
`cant_reach_floor` (218-229), `sengr_at` (251-262), `u_wipe_engr`
(264-269), `engr_can_be_felt` (297-316), `read_engr_at` (318-406,
re-homed from core.pickup), `freehand` (473-478), `stylus_ok`
(481-500), `u_can_engrave` (503-542), `see_engraving` /
`feel_engraving` (1745-1763).

What must hold: the can_reach_floor ladder (swallow / stuck /
Levitation / unskilled rider / Flying), the u_can_engrave terrain
ladder (swallowed animal / whirly, lava, pool, air, inaccessible,
cantwield), stylus_ok's class ladder, u_wipe_engr's gate, sengr_at's
strict / loose match, and the engr_can_be_felt type ladder.
"""

from core import engrave
from conftest import make_hero, make_monster, make_world
from core.engrave import (
    E_BURN,
    E_DUST,
    E_ENGRAVE,
    E_ENGR_BLOOD,
    E_HEADSTONE,
    E_MARK,
)
from core.objects import ObjClass, ObjType, Prop
from core.types import Engraving, TerrainType


from core.types import you  # the hero-field accessor (the bare-access scanner)


def _hero_world(**hero_kw):
    return make_world(hero=make_hero(**hero_kw))


def _holder(**kw):
    """A grid bug carrying its table row (the test_monmove _mon shape):
    the gates read mdata, and the flat demo monsters have none."""
    from core.monst import MONS
    from core.monst_data import PM_NAMES

    ptr = MONS[PM_NAMES.index("grid bug")]
    return make_monster(
        "grid bug",
        pos=(6, 4),
        hp=4,
        max_hp=4,
        ac=8,
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


# ----------------------------------------------------------------
# can_reach_floor (engrave.c 187-215)
# ----------------------------------------------------------------


def test_can_reach_floor_true_on_plain_floor():
    w = _hero_world()
    assert engrave.can_reach_floor(w) is True


def test_can_reach_floor_false_when_swallowed():
    w = _hero_world()
    holder = _holder()
    w.actors[holder.id] = holder
    you(w.hero).ustuck = holder.id
    you(w.hero).uswallow = True
    assert engrave.can_reach_floor(w) is False


def test_can_reach_floor_hug_holder_blocks():
    """C 193-198: stuck by a creature whose arms pin it (not sticks()
    and attacktype AT_HUGS).  A grid bug has neither (its only attack
    is a bite), so the gate does NOT fire -- the stuck term needs a
    hugger row; the negative arm is what the fixture pins."""
    w = _hero_world()
    holder = _holder()
    w.actors[holder.id] = holder
    you(w.hero).ustuck = holder.id
    assert engrave.can_reach_floor(w) is True


def test_can_reach_floor_false_levitation():
    w = _hero_world(intrinsics={Prop.LEVITATION})
    assert engrave.can_reach_floor(w) is False


def test_can_reach_floor_true_flying():
    w = _hero_world(intrinsics={Prop.FLYING})
    assert engrave.can_reach_floor(w) is True


def test_can_reach_floor_unskilled_rider():
    w = _hero_world(usteed="horse_0")
    assert engrave.can_reach_floor(w) is False


# ----------------------------------------------------------------
# cant_reach_floor (engrave.c 218-229)
# ----------------------------------------------------------------


def test_cant_reach_floor_message_ladder():
    w = _hero_world()
    ev = engrave.cant_reach_floor(w, (6, 4), False, False, False)
    assert ev.text == "You can't reach the floor."
    ev = engrave.cant_reach_floor(w, (6, 4), True, False, False)
    assert ev.text == "You can't reach the ceiling."
    ev = engrave.cant_reach_floor(w, (6, 4), False, False, True)
    assert ev.text == (
        "The wand does nothing more, and the tip of the wand " "can't reach the floor."
    )


# ----------------------------------------------------------------
# sengr_at (engrave.c 251-262)
# ----------------------------------------------------------------


def test_sengr_at_strict_and_loose():
    from core.mklev import blank_map

    m = blank_map(40, 20)
    engrave.make_engr_at(m, 5, 5, "Elbereth", E_ENGRAVE)
    assert engrave.sengr_at(m, "elbereth", 5, 5, strict=True) is not None
    assert engrave.sengr_at(m, "Elbereth", 5, 5, strict=True) is not None
    assert engrave.sengr_at(m, "elber", 5, 5, strict=False) is not None
    assert engrave.sengr_at(m, "xyz", 5, 5, strict=False) is None
    # HEADSTONE never matches (C 256)
    engrave.make_engr_at(m, 6, 5, "RIP", E_HEADSTONE)
    assert engrave.sengr_at(m, "rip", 6, 5, strict=False) is None


# ----------------------------------------------------------------
# u_wipe_engr (engrave.c 264-269)
# ----------------------------------------------------------------


def test_u_wipe_engr_wipes_underfoot():
    from conftest import SeqRng

    w = _hero_world()
    engrave.make_engr_at(w.map, 6, 4, "Elbereth", E_DUST)
    engrave.u_wipe_engr(w, 2, SeqRng(0, 0, 0, 0))
    assert w.map.tile_at((6, 4)).engr.text == "lbereth"


def test_u_wipe_engr_gated_on_can_reach_floor():
    """C 267: a levitating hero cannot reach the floor -- no wipe."""
    from conftest import SeqRng

    w = _hero_world(intrinsics={Prop.LEVITATION})
    engrave.make_engr_at(w.map, 6, 4, "Elbereth", E_DUST)
    engrave.u_wipe_engr(w, 2, SeqRng())
    assert w.map.tile_at((6, 4)).engr.text == "Elbereth"


# ----------------------------------------------------------------
# engr_can_be_felt (engrave.c 297-316)
# ----------------------------------------------------------------


def test_engr_can_be_felt_ladder():
    assert engrave.engr_can_be_felt(Engraving(text="x", type=E_ENGRAVE)) is True
    assert engrave.engr_can_be_felt(Engraving(text="x", type=E_HEADSTONE)) is True
    assert engrave.engr_can_be_felt(Engraving(text="x", type=E_BURN)) is True
    assert engrave.engr_can_be_felt(Engraving(text="x", type=E_DUST)) is False
    assert engrave.engr_can_be_felt(Engraving(text="x", type=E_MARK)) is False
    assert engrave.engr_can_be_felt(Engraving(text="x", type=E_ENGR_BLOOD)) is False


# ----------------------------------------------------------------
# stylus_ok (engrave.c 481-500)
# ----------------------------------------------------------------


def test_stylus_ok_ladder():
    class FakeItem:
        def __init__(self, oclass, otyp):
            self.oclass = oclass
            self.otyp = otyp

    assert engrave.stylus_ok(None) == 1  # C: GETOBJ_SUGGEST
    assert engrave.stylus_ok(FakeItem(ObjClass.WEAPON, 0)) == 1
    assert engrave.stylus_ok(FakeItem(ObjClass.WAND, 0)) == 1
    assert engrave.stylus_ok(FakeItem(ObjClass.GEM, 0)) == 1
    assert engrave.stylus_ok(FakeItem(ObjClass.RING, 0)) == 1
    assert engrave.stylus_ok(FakeItem(ObjClass.TOOL, int(ObjType.TOWEL))) == 1
    assert engrave.stylus_ok(FakeItem(ObjClass.TOOL, int(ObjType.MAGIC_MARKER))) == 1
    assert engrave.stylus_ok(FakeItem(ObjClass.TOOL, 0)) == -1  # DOWNPLAY
    assert engrave.stylus_ok(FakeItem(ObjClass.FOOD, 0)) == -1


# ----------------------------------------------------------------
# u_can_engrave (engrave.c 503-542)
# ----------------------------------------------------------------


def test_u_can_engrave_true_on_plain_floor():
    w = _hero_world()
    assert engrave.u_can_engrave(w) is None


def test_u_can_engrave_swallowed_animal():
    w = _hero_world()
    engulfer = _holder()
    w.actors[engulfer.id] = engulfer
    you(w.hero).ustuck = engulfer.id
    you(w.hero).uswallow = True
    ev = engrave.u_can_engrave(w)
    assert ev is not None
    assert ev.text == 'What would you write?  "Jonah was here"?'


def test_u_can_engrave_lava():
    w = _hero_world()
    w.map.tiles[4][6].typ = TerrainType.LAVAPOOL
    ev = engrave.u_can_engrave(w)
    assert ev is not None
    assert "can't write on the" in ev.text


def test_u_can_engrave_pool():
    w = _hero_world()
    w.map.tiles[4][6].typ = TerrainType.POOL
    ev = engrave.u_can_engrave(w)
    assert ev is not None
    assert "can't write on the" in ev.text


def test_u_can_engrave_air():
    w = _hero_world()
    w.map.tiles[4][6].typ = TerrainType.AIR
    ev = engrave.u_can_engrave(w)
    assert ev is not None
    assert ev.text == "You can't write in thin air!"


def test_u_can_engrave_inaccessible():
    w = _hero_world()
    w.map.tiles[4][6].typ = TerrainType.STONE
    ev = engrave.u_can_engrave(w)
    assert ev is not None
    assert ev.text == "You can't write here."


# ----------------------------------------------------------------
# read_engr_at (engrave.c 318-406) -- the re-home keeps the ladder
# ----------------------------------------------------------------


def test_read_engr_at_dust_ladder():
    w = _hero_world()
    engrave.make_engr_at(w.map, 6, 4, "Elbereth", E_DUST)
    ev = engrave.read_engr_at(w, (6, 4))
    assert [e.text for e in ev] == [
        "Something is written here in the dust.",
        'You read: "Elbereth".',
    ]


def test_read_engr_at_burn_ice_arm():
    """C 344-350: a BURN engraving on ice says "melted", not "burned"."""
    w = _hero_world()
    w.map.tiles[4][6].typ = TerrainType.ICE
    engrave.make_engr_at(w.map, 6, 4, "burnt", E_BURN)
    ev = engrave.read_engr_at(w, (6, 4))
    assert ev[0].text == "Some text has been melted into the ice here."


def test_read_engr_at_blind_engrave_still_sensed():
    """C 339: the ENGRAVE arm senses when `!Blind || can_reach_floor`;
    a blind hero on plain floor (can_reach_floor TRUE) still senses it."""
    w = _hero_world(blind=5)
    engrave.make_engr_at(w.map, 6, 4, "Elbereth", E_ENGRAVE)
    ev = engrave.read_engr_at(w, (6, 4))
    assert ev[0].text == "Something is engraved here on the floor."
    assert ev[1].text == 'You feel the words: "Elbereth".'


def test_read_engr_at_blind_unreachable_engrave_not_sensed():
    """C 339's guard is a real ORS, not a TRUE: a BLIND + Levitation
    hero cannot reach the floor, so the ENGRAVE / BURN arms stay
    silent (the DUST arm's `!Blind` gate is unconditional)."""
    w = _hero_world(blind=5, intrinsics={Prop.LEVITATION})
    engrave.make_engr_at(w.map, 6, 4, "Elbereth", E_ENGRAVE)
    assert engrave.read_engr_at(w, (6, 4)) == []
    engrave.make_engr_at(w.map, 6, 4, "scorch", E_BURN)
    assert engrave.read_engr_at(w, (6, 4)) == []
