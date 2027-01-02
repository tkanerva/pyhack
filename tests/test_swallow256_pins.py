"""Wave 256 pins -- the mbodypart ladder + the litroom swallowed arms.

C ground truth:

- polyself.c 1971-2140 ``mbodypart``: the 13 part-name tables under the
  special-case chain (the paw arms 2063-2077, the yeti thumbs, the claw
  overload 2082-2086, the mumak / mastodon trunk + shark skin +
  jellyfish tentacle + floating-eye cornea 2087-2097, the class ladder
  2098-2139).  The port's divergence: the ``impossible`` arm (2057-
  2060) answers "mystery part".
- read.c 2504-2542 (darkening): the carried-lamp dousing walk
  (PLAN-LIGHT phase E4a) snuffs a lit oil lamp in the hero's pack
  -- ``still_lit`` stays 0 (no artifact_light), so the swallowed
  answer is "It seems even darker in
  here than before." (2538-2539) and the sighted answer is the plain
  darkness line.
- read.c 2543-2567 (lighting): swallowed -> ``digests(ustuck)`` reads
  "<Monnam>'s <stomach> is lit." over ``s_suffix(Monnam)`` +
  ``mbodypart(ustuck, STOMACH)``, ``is_whirly`` reads "shines
  briefly.", else "glistens."; not swallowed -> "A lit field surrounds
  you!".

Draw discipline: the litroom pins are draw-free (no rng consumer on the
message arms).
"""

from conftest import make_hero, make_map, make_monster, make_world

from core.monmove import monflee
from core.monst import MONS, PM_NAMES
from core.monst_defs import BodyPart
from core.mondata import mbodypart
from core.scrolls import litroom
from core.types import you


def _row(name):
    ptr = MONS[PM_NAMES.index(name)]
    assert ptr is not None
    return ptr


def _world(hero=None, monsters=()):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _swallowed_by(w, mon):
    """C's u.uswallow + u.ustuck over ``mon`` (the Wave-254/255 shape)."""
    hero = w.hero
    hero.pos = mon.pos
    you(hero).uswallow = True
    you(hero).ustuck = mon.id
    you(hero).ustuck_mid = 0
    w.mswallower = mon.id
    return hero


def _msgs(events):
    return [e.text for e in events if type(e).__name__ == "MessageEvent"]


# ------------------------------------------------------------
# polyself.c 1971-2140 -- mbodypart
# ------------------------------------------------------------


def test_mbodypart_digesting_swallower_stomach():
    """C 2557-2559's word: a purple worm's STOMACH reads "stomach"
    (the WORM table's last entry, polyself.c 1971-1990)."""
    assert mbodypart(_row("purple worm"), int(BodyPart.STOMACH)) == "stomach"


def test_mbodypart_floating_eye_cornea():
    """C 2095-2096: the floating eye's EYE reads "cornea"."""
    assert mbodypart(_row("floating eye"), int(BodyPart.EYE)) == "cornea"


def test_mbodypart_shark_hair_is_skin():
    """C 2089-2090: the shark's HAIR reads "skin" (sharks have no
    scales -- the special case beats the S_EEL fish ladder below)."""
    assert mbodypart(_row("shark"), int(BodyPart.HAIR)) == "skin"


def test_mbodypart_jellyfish_tentacle():
    """C 2091-2094: the jellyfish's ARM / FINGER / HAND / FOOT / TOE
    all read "tentacle"."""
    row = _row("jellyfish")
    for part in (
        int(BodyPart.ARM),
        int(BodyPart.FINGER),
        int(BodyPart.HAND),
        int(BodyPart.FOOT),
        int(BodyPart.TOE),
    ):
        assert mbodypart(row, part) == "tentacle", part
    # and its HEAD falls through to the jelly table (not a tentacle)
    assert mbodypart(row, int(BodyPart.HEAD)) == "cerebral area"


def test_mbodypart_no_part_is_mystery():
    """C 2057-2060's impossible arm: the port answers "mystery part"."""
    assert mbodypart(_row("goblin"), int(BodyPart.NO_PART)) == "mystery part"


def test_mbodypart_dog_hand_is_paw():
    """C 2063-2070: a dog's HAND reads "paw" (the paw family)."""
    assert mbodypart(_row("dog"), int(BodyPart.HAND)) == "paw"
    assert mbodypart(_row("dog"), int(BodyPart.HANDED)) == "pawed"
    assert mbodypart(_row("dog"), int(BodyPart.FOOT)) == "rear paw"


def test_mbodypart_humanoid_hand_is_hand():
    """C 2098-2105: a human's HAND reads "hand" (the humanoid table;
    a human is in not_claws so the claw overload at 2082-2086 does not
    fire)."""
    assert mbodypart(_row("human"), int(BodyPart.HAND)) == "hand"


# ------------------------------------------------------------
# read.c 2504-2542 -- the darkening swallowed arm
# ------------------------------------------------------------


def test_litroom_darkening_swallowed_says_even_darker():
    """C 2538-2539: swallowed, the darkening scroll says "It seems even
    darker in here than before." (NOT the surrounded-by-darkness
    line)."""
    mon = make_monster(
        kind="ochre jelly",
        pos=(2, 2),
        name="Ochre jelly",
        mdata=_row("ochre jelly"),
        mnum=_row("ochre jelly").pmidx,
        hp=20,
        max_hp=20,
        ac=5,
        id="ochre_jelly_0",
        lev=1,
    )
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    events = litroom(w, w.hero, False)
    assert _msgs(events) == ["It seems even darker in here than before."]


def _pin_litroom_dousing_walk_snuffs_carried_lamp():
    """Pin (PLAN-LIGHT phase E4a): ``litroom(w, hero, False)`` douses
    the hero's lit oil lamp (read.c 2504-2542).  The lamp is built
    lit with a light source at the hero's square, the same wiring
    tests/test_light.py's _snuff_setup uses; after the darkening the
    snuff line has printed, ``lamplit`` is clear and no light source
    remains, and the answer is still the surrounded-by-darkness line
    (still_lit == 0 -- the artifact-light arm is unported)."""
    from core.light import LS_OBJECT, new_light_source
    from core.objects import ObjType
    from core.types import Item, ObjectType

    facts = []
    w = _world()
    hero = w.hero
    lamp = Item(
        id="lamp_0",
        otype=ObjectType.TOOL,
        name="oil lamp",
        otyp=int(ObjType.OIL_LAMP),
        carrier="player",
        age=200,
        lamplit=True,
    )
    w.items["lamp_0"] = lamp
    hero.inventory.append(lamp)
    new_light_source(w, hero.pos[0], hero.pos[1], 3, LS_OBJECT, "lamp_0")
    events = litroom(w, hero, False)
    msgs = _msgs(events)
    if "Your oil lamp goes out!" not in msgs:
        facts.append(f"snuff line missing: {msgs!r}")
    if lamp.lamplit:
        facts.append("lamplit still set after the dousing walk")
    if w.light_sources:
        facts.append(f"light source not removed: {w.light_sources!r}")
    if msgs[-1:] != ["You are surrounded by darkness!"]:
        facts.append(f"darkening answer wrong: {msgs!r}")
    assert not facts, str(facts)


def test_litroom_dousing_walk_snuffs_carried_lamp():
    _pin_litroom_dousing_walk_snuffs_carried_lamp()


def test_litroom_darkening_not_swallowed_says_surrounded():
    """The control: the non-swallowed darkening line is unchanged.
    (C's do_clear_area origin is u.ux/u.uy -- the port's ``mon``
    argument IS the reader, so the control passes the hero.)"""
    w = _world()
    events = litroom(w, w.hero, False)
    assert _msgs(events) == ["You are surrounded by darkness!"]


# ------------------------------------------------------------
# read.c 2543-2567 -- the lighting swallowed arms
# ------------------------------------------------------------


def test_litroom_lighting_swallowed_digests_reads_stomach_lit():
    """C 2557-2559: swallowed by a DIGESTING engulfer (the purple
    worm, the port's only AD_DGST engulfer), the lighting scroll says
    "<Monnam>'s stomach is lit." over s_suffix(Monnam)."""
    worm = make_monster(
        kind="purple worm",
        pos=(2, 2),
        name="Purple worm",
        mdata=_row("purple worm"),
        mnum=_row("purple worm").pmidx,
        hp=30,
        max_hp=30,
        ac=6,
        id="purple_worm_0",
        lev=1,
    )
    w = _world(monsters=[worm])
    _swallowed_by(w, worm)
    events = litroom(w, w.hero, True)
    assert _msgs(events) == ["The Purple worm's stomach is lit."]


def test_litroom_lighting_swallowed_whirly_shines_briefly():
    """C 2560-2561: swallowed by a WHIRLY engulfer, the line reads
    "<Monnam> shines briefly."."""
    # an air elemental: is_whirly (S_VORTEX class), no AD_DGST engulfer
    # row in the port -- the whirly arm reads via is_whirly alone
    vortex = make_monster(
        kind="air elemental",
        pos=(2, 2),
        name="Air elemental",
        mdata=_row("air elemental"),
        mnum=_row("air elemental").pmidx,
        hp=20,
        max_hp=20,
        ac=4,
        id="air_elemental_0",
        lev=1,
    )
    w = _world(monsters=[vortex])
    _swallowed_by(w, vortex)
    events = litroom(w, w.hero, True)
    assert _msgs(events) == ["The Air elemental shines briefly."]


def test_litroom_lighting_swallowed_plain_glistens():
    """C 2562-2563: swallowed by a non-digesting, non-whirly engulfer
    (the ochre jelly), the line reads "<Monnam> glistens."."""
    mon = make_monster(
        kind="ochre jelly",
        pos=(2, 2),
        name="Ochre jelly",
        mdata=_row("ochre jelly"),
        mnum=_row("ochre jelly").pmidx,
        hp=20,
        max_hp=20,
        ac=5,
        id="ochre_jelly_0",
        lev=1,
    )
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    events = litroom(w, w.hero, True)
    assert _msgs(events) == ["The Ochre jelly glistens."]


def test_litroom_lighting_not_swallowed_says_lit_field():
    """The control: the non-swallowed lighting line is unchanged."""
    w = _world()
    events = litroom(w, w.hero, True)
    assert _msgs(events) == ["A lit field surrounds you!"]


def test_litroom_swallowed_no_clear_area_noop():
    """C 2499 + 2570-2572: ``no_op = (u.uswallow || ...)`` -- the
    swallowed hero's clear-area walk is skipped (the tiles stay
    unlit)."""
    mon = make_monster(
        kind="ochre jelly",
        pos=(2, 2),
        name="Ochre jelly",
        mdata=_row("ochre jelly"),
        mnum=_row("ochre jelly").pmidx,
        hp=20,
        max_hp=20,
        ac=5,
        id="ochre_jelly_0",
        lev=1,
    )
    w = _world(monsters=[mon])
    # explicit dark map: conftest.make_map now lights ROOM tiles, and
    # this pin asserts the swallowed clear-area walk left the tile
    # unlit -- the no-op must be visible against darkness
    for row in w.map.tiles:
        for tile in row:
            tile.lit = False
    _swallowed_by(w, mon)
    litroom(w, w.hero, True)
    # the swallowed hero's square (the engulfer's) stays unlit
    x, y = mon.pos
    assert w.map.tiles[y][x].lit is False


def test_litroom_lighting_not_swallowed_clears_area():
    """The control for the no_op pin above: NOT swallowed, the clear-
    area walk runs and the hero's square becomes lit."""
    w = _world()
    litroom(w, w.hero, True)
    x, y = w.hero.pos
    assert w.map.tiles[y][x].lit is True


# ------------------------------------------------------------
# monmove.c 472-473 + 360-372 -- monflee's ustuck release
# ------------------------------------------------------------


def _engulfer(kind, pos=(8, 4)):
    row = _row(kind)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=row,
        mnum=row.pmidx,
        hp=20,
        max_hp=20,
        ac=5,
        id=f"{kind}_0",
        lev=1,
    )


class _NullRng:
    """A never-dry rng: the expels -> mnexto -> enexto walk keeps its
    no-rng reduction on None, so a real object answers every draw."""

    def randint(self, a, b):
        return a

    def rn2(self, x):
        return 0

    def rn1(self, x, off=0):
        return 1 + off

    def choice(self, seq):
        return seq[0]


def test_monflee_swallowed_engulfer_expels_the_hero():
    """C 472-473 + 362-366: a scared monster that IS u.ustuck (the
    hero swallowed) releases it -- the port's expels ladder says
    "You get expelled ...!" (the ochre jelly: not a digester, not an
    enfolder with AD_WRAP... the jelly enfolds: it carries the
    "unfolds" arm only with AD_WRAP; the ochre jelly is a plain
    engulfer -> the squelch line)."""
    mon = _engulfer("ochre jelly", pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    # the expels -> mnexto -> enexto walk spends draws; a local rng
    # answers them without running dry
    release = monflee(mon, 30, first=False, fleemsg=False, world=w, rng=_NullRng())
    assert release is not None
    batches = list(release)
    assert any("expelled" in e.text for batch in batches for e in batch), str(batches)
    # the hero is out: the swallow state cleared
    hero = w.hero
    assert you(hero).uswallow is False
    assert you(hero).ustuck is None
    # and the monster still got its flee bookkeeping
    assert mon.mflee == 1


def test_monflee_held_not_swallowed_gets_released():
    """C 367-369: stuck (not swallowed) and not ``sticks`` --
    unstuck + "You get released!" (the human hero's row is not a
    stinger)."""
    mon = _engulfer("goblin", pos=(8, 4))
    w = _world(monsters=[mon])
    hero = w.hero
    you(hero).ustuck = mon.id
    you(hero).uswallow = False
    release = monflee(mon, 30, first=False, fleemsg=False, world=w, rng=_NullRng())
    assert release is not None
    batches = [batch for batch in release]
    assert any("You get released!" in e.text for batch in batches for e in batch)
    assert you(hero).ustuck is None


def test_monflee_no_world_keeps_the_old_bookkeeping():
    """The compatibility control: a world-less call keeps the old
    bookkeeping-only shape (the pre-Wave-256 pins call it so)."""
    mon = _engulfer("goblin", pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    assert monflee(mon, 30, first=False, fleemsg=False, rng=_NullRng()) is None
    assert mon.mflee == 1
    # the hero is still swallowed (no world -> no release)
    assert you(w.hero).uswallow is True


def test_monflee_other_monster_is_not_released():
    """The gate control: u.ustuck is ANOTHER monster -- the fleeing
    monster does not release anyone (C 364's ``mon == u.ustuck``)."""
    holder = _engulfer("goblin", pos=(9, 4))
    mon = _engulfer("ochre jelly", pos=(8, 4))
    w = _world(monsters=[holder, mon])
    _swallowed_by(w, mon)
    assert (
        monflee(holder, 30, first=False, fleemsg=False, world=w, rng=_NullRng()) is None
    )
    assert you(w.hero).uswallow is True


# ------------------------------------------------------------
# zap.c 4816-4834 -- dobuzz's uswallow head
# ------------------------------------------------------------


def test_dobuzz_swallowed_hero_zaps_the_engulfer():
    """C 4816-4826: the swallowed hero's OWN zap (a fire-bolt spec) hits
    u.ustuck through the ZAP_EFFECTS registry and the "rips into"
    line reads over mon_nam(ustuck) + exclam("!")."""
    from core.types import Direction
    from core.zap import ZapEffect, ZapSpec, zap

    mon = _engulfer("ochre jelly", pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    spec = ZapSpec(effect=ZapEffect.FIRE, power=3, range=5)
    events = zap(w, "player", Direction.E, spec, _NullRng())
    assert any(
        "rips into the Ochre jelly!" in getattr(e, "text", "") for e in events
    ), str(events)
    # the engulfer took the damage (the driver applied the batch)
    assert mon.hp < 20 or any(type(e).__name__ == "DamageEvent" for e in events)


def test_dobuzz_swallowed_monster_breath_is_a_noop():
    """C 4819-4820: ``if (type < 0) return`` -- a monster's breath
    (the port's breamm passes a negative btype) never reaches the
    engulfer: NO damage, NO line, no beam walk."""
    from core.types import Direction
    from core.zap import ZapEffect, ZapSpec, dobuzz

    mon = _engulfer("ochre jelly", pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    spec = ZapSpec(effect=ZapEffect.FIRE, power=3, damage_bonus=0)
    batches = list(
        dobuzz(w, -25, 3, w.hero.pos, Direction.E, spec, _NullRng(), "player")
    )
    assert batches == [], str(batches)
    assert mon.hp == 20


def test_scare_scroll_releases_the_swallowing_engulfer():
    """C read.c 1471-1472: the scare scroll's ``monflee(mtmp, 0, FALSE,
    FALSE)`` walks the engulfer too -- the swallowed hero is expelled
    (the Wave-256 release rides monmove.monflee's world head)."""
    from core.objects import OBJECTS, ObjType
    from core.types import Item, ObjectType

    mon = _engulfer("ochre jelly", pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    # the hero must SEE the engulfer (C's cansee gate)
    from core.vision import vision_recalc

    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    w.lev = 1
    mon.lev = 1
    from core.scrolls import _seffect_scare_monster

    row = OBJECTS[int(ObjType.SCR_SCARE_MONSTER)]
    scr = Item(
        id="scr_0",
        otype=ObjectType.SCROLL,
        name=row.name,
        otyp=int(ObjType.SCR_SCARE_MONSTER),
        oclass=int(row.oclass),
        quan=1,
        owt=row.weight,
    )
    _seffect_scare_monster(w, w.hero, scr)
    # the engulfer fled AND the hero was expelled
    assert mon.mflee == 1
    assert you(w.hero).uswallow is False
    assert you(w.hero).ustuck is None
