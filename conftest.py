"""Shared test helpers: tiny worlds and a preset-value rng.

Kept at the repo root so that `pytest` puts the root on sys.path
(making `import core` work) and every test module can do
`from conftest import ...`.
"""

from core.monst import MONS, PM_HUMAN
from core.objects import W_QUIVER, W_WEP
from core.types import (
    you,
    Edog,
    Item,
    Map,
    Monster,
    Tile,
    TerrainType,
    Trap,
    TrapType,
    World,
    You,
)

MONSTER_STATS = {
    "goblin": dict(name="Goblin", hp=8, max_hp=8, ac=7, damage=2),
    "orc": dict(name="Orc", hp=15, max_hp=15, ac=5, damage=4),
    "bat": dict(name="Bat", hp=4, max_hp=4, ac=3, damage=1, is_flying=True),
}


def make_map(width=12, height=8, walls=()):
    """An all-floor (ROOM) grid with the given wall (STONE) tiles.

    The ROOM tiles are lit (lit=True): in C a room is lit -- mklev
    lights the rooms it builds (do_room_or_subroom sets `lit`), so a
    fixture that wants a DARK map must clear `lit` explicitly (or
    use CORRIDOR tiles) rather than rely on the default.  This is
    the PLAN-LIGHT phase B2 re-grounding: vision_recalc now sets
    IN_SIGHT only where COULD_SEE and (lit or TEMP_LIT), so an
    all-ROOM map whose tiles were unlit would see nothing."""
    tiles = [
        [Tile(typ=TerrainType.ROOM, lit=True) for _ in range(width)]
        for _ in range(height)
    ]
    for x, y in walls:
        tiles[y][x] = Tile(typ=TerrainType.STONE)
    return Map(tiles)


# the hero extra's fields (C: struct you, include/you.h): the hero
# fixtures keep writing `uhunger=` / `ulevel=` / ... as keywords (or
# poke `hero.you.uhunger` directly); this helper builds the
# ``Monster.you`` extra for them (PLAN-MONSTER-SPLIT.md Phase 2)
YOU_FIELDS = (
    "ulevel",
    "uexp",
    "urexp",
    "ulevelmax",
    "ulevelpeak",
    "ustr",
    "ucon",
    "udex",
    "uwis",
    "uint",
    "ucha",
    "uen",
    "uenmax",
    "uenpeak",
    "ueninc",
    "uhpinc",
    "uhunger",
    "uhs",
    "fainted",
    "umconf",
    "uedibility",
    "polymorph_timer",
    "rehumanized",
    "spells",  # C: svs.spl_book[] (the spellbook study wave, spell.c 393-436)
    "twoweap",
    "skills",
    "intrinsics",
    "ulycn",  # C: u.ulycn (the were-creature wave, were.c 191-237)
    "usteed",  # C: u.usteed (the riding wave, steed.c)
    "urideturns",  # C: u.urideturns (the riding wave, steed.c 386-398)
    "ugallop",  # C: u.ugallop (the riding wave, steed.c 448)
    "uball",  # C: uball -- the punishment ball's id (ball.c, Wave 203)
    "uchain",  # C: uchain -- the punishment chain's id (ball.c, Wave 203)
    "bc_order",  # C: u.bc_order -- the blind ball & chain stacking
    "bc_felt",  # C: u.bc_felt -- what the blind hero feels
    "bglyph",  # C: u.bglyph -- the glyph under the felt ball
    "cglyph",  # C: u.cglyph -- the glyph under the felt chain
    # ---- the attribute-modification state (src/attrib.c, Wave 205) ----
    "amax",  # C: u.amax.a[] -- the peak of each characteristic
    "aexe",  # C: u.aexe.a[] -- the exercise accumulation
    "atemp",  # C: u.atemp.a[] -- the temporary adjustment
    "atime",  # C: u.atime.a[] -- its countdown
    "uhppeak",  # C: u.uhppeak -- the highest max HP reached
    "uluck",  # C: u.uluck -- the luck counter
    "moreluck",  # C: u.moreluck -- the luckstone bonus
    "ualign_record",  # C: u.ualign.record -- the alignment record
    "ualign_abuse",  # C: u.ualign.abuse -- the abuse counter
    "umoney0",  # C: u.umoney0 -- the starting-gold accumulator (u_init.c, Wave 209)
    "uroleplay",  # C: u.uroleplay -- the pauper / nudist / blind conducts (u_init.c, Wave 209)
    "uconduct",  # C: u.uconduct -- the conduct counters (uhitm.c, Wave 268)
    # ---- the swallow state (Wave 250) ----
    "ustuck",  # C: u.ustuck -- the monster holding / swallowing the hero
    "ustuck_mid",  # C: u.ustuck_mid -- the gulpmm mid-swap marker
    "uswallow",  # C: u.uswallow -- the hero is inside u.ustuck
    "uswldtim",  # C: u.uswldtim -- the swallow countdown
    "uinwater",  # C: u.uinwater -- the hero is in water (Underwater)
    "digging",  # C: svc.context.digging -- the multi-turn dig state (PLAN-APPLY phase 0)
)


def make_hero(pos=(6, 4), hp=25, **kw):
    """A hero with a `PerMonst` type, like the demo's (C:
    gy.youmonst.data is mons[PM_HUMAN]; worldgen._make_hero sets the
    same row).  `mdata` is what `dmgval(otmp, &gy.youmonst)`,
    `bigmonst(&youmonst)` and `passiveum`'s scan read, so a hero
    without it cannot be the target of the ported projectile code.
    The flat `ac` / `damage` overrides stay, as in the demo.

    The hero ALWAYS carries its `You` extra (the hero-only `u.*`
    fields; a plain monster has none -- PLAN-MONSTER-SPLIT.md Phase
    2); a `uhunger=` / `ulevel=` keyword lands in the extra.
    """
    hero_kw = {key: kw.pop(key) for key in YOU_FIELDS if key in kw}
    extra = kw.pop("you", None)
    if extra is None:
        extra = You()
    for key, value in hero_kw.items():
        setattr(extra, key, value)
    defaults = dict(
        id="player",
        name="Hero",
        pos=pos,
        hp=hp,
        max_hp=hp,
        ac=5,
        damage=2,
        is_hero=True,
        mdata=MONS[PM_HUMAN],
        you=extra,
    )
    defaults.update(kw)
    return Monster(**defaults)


# the pet extra's fields (C: struct edog, mextra.h 172-184): the
# fixtures keep writing `hungrytime=` / `apport=` / ... as keywords and
# this helper builds the ``Monster.edog`` extra for them
# (PLAN-MONSTER-SPLIT.md Phase 1)
EDOG_FIELDS = (
    "hungrytime",
    "mhpmax_penalty",
    "apport",
    "whistletime",
    "ogoal",
    "dropdist",
    "droptime",
)


def make_monster(kind="goblin", pos=(8, 4), **kw):
    # the kind may be a fixture without a MONSTER_STATS row (the
    # phase H spit tests build a black naga from its table row);
    # the id still derives from the kind
    stats = dict(MONSTER_STATS.get(kind, dict(name=kind.capitalize())))
    stats["id"] = f"{kind}_0"
    stats["pos"] = pos
    # the pet extra: pet-field keywords build the Edog, and a TAME
    # fixture gets one too (C: tamedog allocates it -- a pet always
    # carries its edog).  The Edog defaults are the old Monster-field
    # defaults, so a fixture that names none is unchanged.
    pet_kw = {key: kw.pop(key) for key in EDOG_FIELDS if key in kw}
    if pet_kw or kw.get("mtame") or kw.get("edog") is not None:
        extra = kw.pop("edog", None)
        if extra is None:
            extra = Edog()
        for key, value in pet_kw.items():
            setattr(extra, key, value)
        kw["edog"] = extra
    stats.update(kw)
    return Monster(**stats)


def make_hero_poly(hp=25, mnum=None, you_extra=None, stuck=10, **kw):
    """A POLYMORPHED hero fixture (C: Upolyd TRUE): the form row's
    `mnum` / `mdata`, the `You` extra with a live polymorph timer.
    The death-suite fixtures need it because the polymorph wave's
    decision-6 arm makes a form-death REHUMANIZE at 1 hp instead of
    dying (PLAN-POLYMORPH.md); a human hero's death arm is unchanged.
    `mnum` defaults to a kobold (a low-level form, PM_KOBOLD = 59,
    monst_defs' anchor).

    `stuck` defaults to 10 (the pit stand-in the death-suite streams
    feed -- the rehumanize's C pit-timer reset draw, rn1(6, 2),
    polyself.c 897, the Wave-126/129 draw-order lesson); a caller
    whose path does NOT draw it (the kick's Upolyd loop, Wave 134)
    passes `stuck=0` so the SeqRng stream stays clean."""
    from core.monst import MONS as _MONS
    from core.monst_defs import PM_KOBOLD

    if mnum is None:
        mnum = PM_KOBOLD
    ptr = _MONS[mnum]
    kw.setdefault("stuck", stuck)
    hero = make_hero(hp=hp, mnum=mnum, mdata=ptr, you=you_extra, **kw)
    # the timer rides the You extra (C: u.mtimedone); the scanner
    # reads the literal `you(...)` call only, so the fixture writes it
    # through the accessor.
    you(hero).polymorph_timer = 500
    return hero


def make_world(map=None, hero=None, monsters=(), traps=(), items=()):
    w = World(map=map if map is not None else make_map())
    if hero is not None and hero.you is None:
        # A hand-built hero Monster (a fixture that does not go through
        # make_hero) still needs its `You` extra -- C's `u.*` fields
        # exist for gy.youmonst only (PLAN-MONSTER-SPLIT.md Phase 2);
        # `you(mon)` asserts it (Wave 121's food_detect tripwire).
        hero.you = You()
    w.actors["player"] = hero if hero is not None else make_hero()
    for m in monsters:
        w.actors[m.id] = m
    for t in traps:
        w.traps[t.id] = t
    for it in items:
        w.items[it.id] = it
        if it.carrier is not None:
            w.actors[it.carrier].inventory.append(it)
    return w


def make_trap(trap_type: TrapType, pos=(6, 4), id="trap_0"):
    return Trap(id=id, trap_type=trap_type, pos=pos)


def equip(
    world: World, mon: Monster, item: Item, wield: bool = False, quiver: bool = False
) -> Item:
    """Carry `item` in `mon`'s pack, optionally wielded / quivered.

    The test-only fourth writer the throwing suites need (PLAN-THROW.md
    phase 0 item 4): a monster's kit is otherwise made by
    core.makemon's `mongets` / `initweap` species kits, which the demo
    monsters do not get.  Both the ``W_*`` bits and ``carrier`` are set
    here, so ``assert_item_locations`` keeps holding -- and the bits go
    on the ITEM (``Item.owornmask``), the one mechanism since
    PLAN-DROP.md phase C deleted ``Monster.wielded``.

    ``wield`` / ``quiver`` are the two slots the throw path reads
    (``W_WEP`` / ``W_QUIVER``); a monster's hands have no alternate
    weapon in the subset, so there is no ``twoweap`` flag.
    """
    item.carrier = mon.id
    mon.inventory.append(item)
    world.items[item.id] = item
    if wield:
        item.owornmask |= W_WEP
    if quiver:
        item.owornmask |= W_QUIVER
    return item


def assert_item_locations(world: World) -> None:
    """Assert the PLAN-INVENT.md item-location invariant over `world`.

    Every item in ``World.items`` is in exactly ONE place -- on the
    floor (``pos``), carried (``carrier``) or inside a container (a
    parent's ``contents``) -- and every ``carrier`` / ``contents`` id
    resolves to something in the world.  The pack half of the
    where-state is written only by core.invent (addinv / freeinv /
    useup / delobj) and the floor half only by core.mkobj
    (place_object / add_to_container / delete_contents), so this is
    the tripwire for a fifth writer sneaking back in.

    Call it from any suite that mutates items, after the mutation.
    """
    parents: dict = {}
    for parent in world.items.values():
        for child_id in parent.contents:
            assert child_id in world.items, (
                f"{parent.id} lists contents id {child_id} that is not " f"in the world"
            )
            parents.setdefault(child_id, []).append(parent.id)
    for item in world.items.values():
        where = [
            name
            for name, on in (
                ("floor", item.pos is not None),
                ("carrier", item.carrier is not None),
                ("container", item.id in parents),
            )
            if on
        ]
        assert len(where) <= 1, f"{item.id} is in more than one place: {where}"
        if item.carrier is not None:
            assert (
                item.carrier in world.actors
            ), f"{item.id} is carried by unknown {item.carrier}"
        # an item that is nowhere at all is the "ghost" a bad writer
        # leaves behind (the consume_item orphan of PLAN-INVENT.md)
        assert where, (
            f"{item.id} ({item.name}) is nowhere: no pos, " f"no carrier, no container"
        )


def container_ids(world: World) -> set:
    """The ids of the items that are inside a container (the third
    where-state of `assert_item_locations`)."""
    ids = set()
    for parent in world.items.values():
        ids.update(parent.contents)
    return ids


class SeqRng:
    """Stand-in for random.Random that returns preset values in order.

    Use it where the code under test only calls randint/choice -- full
    determinism without hunting for magic seeds.
    """

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, a, b):
        return self._values.pop(0)

    def choice(self, seq):
        return self._values.pop(0)

    def rn2(self, x):
        return self._values.pop(0) % x
