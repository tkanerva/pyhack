"""Tests for the priest system (core.priest) and the temple room
(core.mkroom.mktemple) -- PLAN-SPECIAL-ROOMS.md phase 1.

Ground truth: src/priest.c (priestini 219-276, has_shrine 375-389,
findpriest 391-404, intemple 409-538), src/mkroom.c (mktemple 607-630,
shrine_pos 578-605, pick_room 219-241), src/dungeon.c (induced_align
2008-2025) and src/makemon.c (set_malign 2321-2366 plus the MS_PRIEST
kit of m_initweap 263-269 / m_initinv 721-727).

What must hold: a temple is a room with exactly one ALTAR (the shrine)
carrying AM_SHRINE + a legal alignment, and a peaceful priest who knows
the room (the Epri extra) standing on its 1-square ring; entering a
tended temple gives the pilgrim message and the peace / forbidding
feeling, an untended one the C eerie lines and a 1-in-5 hostile ghost.

The two command entry points at the bottom are *port stubs*: src/pray.c
is not ported, so #pray / #offer answer the port-wide refusal line and
cost a turn.  C's own answers for the same two commands on an ordinary
square are different in both respects -- see that test's docstring.
"""

from core import invent, mkroom, priest
from core.commands import MoveCommand, OfferCommand, PrayCommand
from core.events import MessageEvent
from core.mklev import add_door, add_room, blank_map, topologize
from core.monst_defs import (
    A_CHAOTIC,
    A_LAWFUL,
    A_NEUTRAL,
    AM_LAWFUL,
    AM_NEUTRAL,
    AM_SHRINE,
    amask2align,
)
from core.objects import O, ObjClass
from core.rnd import Rng
from core.step import step
from core.types import DoorMask, RoomType, TerrainType, Tile, World
from conftest import assert_item_locations, make_hero

W, H = 40, 20


def _rng(seed: int = 1) -> Rng:
    """The temple draws through the NetHack rng API (rn2 / rnd / rn1),
    i.e. core.rnd.Rng -- not random.Random."""
    return Rng(b"priest-test:%d" % seed)


def _room_map(rtype: RoomType = RoomType.OROOM):
    """A single lit 7x5 room (floor 5..11 by 4..8, centre 8,6) with one
    door, like the other room tests (tests/test_mkroom.py).

    Both `hx - lx` and `hy - ly` are even, so C's shrine_pos (mkroom.c
    578-605) answers exactly the hypothetical centre (8,6) and the
    `(delta % 2) && rn2(2)` half-step draw never happens -- this file
    therefore pins the centre case only; tests/test_mkroom.py owns the
    odd-size `rn2(2)` half-step.
    """
    m = blank_map(W, H)
    room = add_room(m, 5, 4, 11, 8, True, rtype, False)
    topologize(m, room)
    add_door(m, 5, 3, room)
    return m, room


def _world(m, hero_pos=(1, 1)):
    w = World(map=m)
    w.actors["player"] = make_hero(pos=hero_pos)
    return w


def _shrine(m):
    """The one ALTAR on the map (a temple has exactly one)."""
    return next(
        (x, y)
        for y in range(H)
        for x in range(W)
        if m.tile_at((x, y)).typ == TerrainType.ALTAR
    )


def _texts(world_events) -> list:
    return [e.text for e in world_events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# induced_align (C: dungeon.c)
# ------------------------------------------------------------


def test_induced_align_is_the_three_way_roll_masked():
    """C: induced_align(pct) (dungeon.c 2008-2025) has three arms:

        if (lev && lev->flags.align)  if (rn2(100) < pct) return it;
        if (svd.dungeons[u.uz.dnum].flags.align)
                                      if (rn2(100) < pct) return it;
        al = rn2(3) - 1;  return Align2amask(al);

    pyhack has neither a special level nor a dungeon alignment, so the
    two gated arms never fire (and the port drops their now-unused
    `pct` argument -- mktemple passes 80).  The answer is therefore
    always `Align2amask(rn2(3) - 1)`, i.e. Align2amask(-1/0/1) =
    AM_CHAOTIC/AM_NEUTRAL/AM_LAWFUL = 1/2/4 (align.h 50-53), and over
    enough seeds all three must come out."""
    masks = {priest.induced_align(_rng(s)) for s in range(30)}
    assert masks == {1, 2, 4}


# ------------------------------------------------------------
# priestini (C: priest.c)
# ------------------------------------------------------------


def test_priestini_places_a_peaceful_priest_by_the_shrine():
    """C: priestini (priest.c 219-276):

        si = rn2(N_DIRS);                       /* N_DIRS is 8 */
        for (i = 0; i < N_DIRS; i++) { px,py = ring(si + i);
            if (pm_good_location(px, py, prim)) break; }
        if (i == N_DIRS) px = sx, py = sy;
        priest = makemon(&mons[PM_ALIGNED_CLERIC], px, py, MM_EPRI);
        EPRI->shroom = (sroom - svr.rooms) + ROOMOFFSET;
        EPRI->shralign = Amask2align(levl[sx][sy].altarmask);
        EPRI->shrpos = <sx,sy>; assign_level(&EPRI->shrlevel, lvl);
        mpeaceful = 1; ispriest = 1; isminion = 0; msleeping = 0;
        set_malign(priest);
        for (cnt = rn1(3, 2); cnt > 0; --cnt)          /* 2..4 books */
            mpickobj(priest, mkobj(SPBOOK_no_NOVEL, FALSE));

    The clean 7x5 room's ring is all ROOM floor, and a human's humidity
    is plain DRY (pm_to_humidity, sp_lev.c 1883-1898), so the very first
    candidate wins: the priest never lands on the shrine.
    """
    m, room = _room_map()
    w = _world(m)
    pos = (8, 6)  # the room center, C's shrine spot
    m.tile_at(pos).typ = TerrainType.ALTAR
    m.tile_at(pos).altarmask = AM_LAWFUL  # pre-AM_SHRINE, C's order
    p = priest.priestini(w, m, room, pos, False, 1, _rng())
    assert p is not None
    # NAMS("priest", "priestess", "aligned cleric"): index 2 is NEUTRAL
    assert p.mdata is not None and p.mdata.pmnames[2] == "aligned cleric"
    assert p.mpeaceful and p.ispriest and p.sleeping == 0
    epri = p.epri
    assert epri is not None
    assert epri.shroom == m.room_of(room)
    assert epri.shralign == A_LAWFUL  # amask2align of the mask
    assert epri.shrpos == pos
    assert epri.shrlevel == 1
    # set_malign: a priest's record alignment is shralign * 5 (makemon.c
    # 2326-2336), and PM_ALIGNED_CLERIC is M2_PEACEFUL, i.e.
    # always_peaceful() (mondata.h 117), so the answer is
    # -3 * max(5, abs(5)) = -15 -- it does not depend on the hero's
    # alignment, because that branch precedes the coaligned one.
    assert p.malign == -15
    # on the 1-square ring around the shrine, never on the shrine
    assert p.pos != pos
    assert max(abs(p.pos[0] - pos[0]), abs(p.pos[1] - pos[1])) <= 1
    # the goodies: rn1(3, 2) = 2 + rn2(3) spellbooks, every one of them
    # an SPBOOK_CLASS row out of rnd_class(bases[SPBOOK], SPE_BLANK_PAPER)
    # (mkobj.c 285-287: "no novel", so blank paper but never the novel
    # or the Book of the Dead), all carried
    books = [it for it in p.inventory if it.oclass == int(ObjClass.SPBOOK)]
    assert 2 <= len(books) <= 4
    otypes = {it.otyp for it in p.inventory}
    # ... on top of makemon's own kit for a MS_PRIEST (m_initweap
    # 263-269 gives the mace with spe rnd(3), cursed half the time;
    # m_initinv 721-727 gives rn2(7) ? ROBE : rn2(3) ? CLOAK_OF_PROTECTION
    # : CLOAK_OF_MAGIC_RESISTANCE, then SMALL_SHIELD, then rn1(10, 20)
    # gold).  All three torso garments share the W_ARMC slot, which is
    # the one priestini may then curse/uncurse.  m_initinv's generic
    # tail (826-832) can only add a scroll/potion/wand (muse.c's
    # rnd_defensive_item 1222-1270, rnd_misc_item 2653-2686) and the
    # extra-gold arm needs M2_GREEDY, which this row lacks -- so the
    # torso count stays 1 and the purse stays 20..29.
    assert int(O.MACE) in otypes
    torso = {
        int(O.ROBE),
        int(O.CLOAK_OF_PROTECTION),
        int(O.CLOAK_OF_MAGIC_RESISTANCE),
    }
    assert len(torso & otypes) == 1
    assert int(O.SMALL_SHIELD) in otypes
    assert all(it.carrier == p.id for it in p.inventory)
    purse = invent.money_cnt(p)  # C: mkmonmoney(mtmp, rn1(10, 20))
    assert 20 <= purse <= 29
    assert_item_locations(w)


def test_priestini_falls_back_to_the_shrine_square_when_the_ring_fails():
    """C: `if (i == N_DIRS) px = sx, py = sy` (priest.c 239-240).

    pm_good_location (sp_lev.c 1310-1314) is `is_ok_location(x, y,
    pm_to_humidity(pm))`; for a human that humidity is plain DRY, and
    the DRY arm accepts only SPACE_POS squares (sp_lev.c 1297-1302), so
    a ring of STONE (IS_OBSTRUCTED, and not SPACE_POS) is not good and
    all eight candidates fail.

    A priest on the shrine square is then C's makemon answer: explicit
    coordinates get no goodpos()/terrain check (only `MON_AT` would move
    the newcomer), so the priest really does end up standing on its own
    altar.
    """
    m, room = _room_map()
    w = _world(m)
    pos = (8, 6)
    m.tile_at(pos).typ = TerrainType.ALTAR
    m.tile_at(pos).altarmask = AM_LAWFUL
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx or dy:
                m.tiles[6 + dy][8 + dx] = Tile(typ=TerrainType.STONE)
    p = priest.priestini(w, m, room, pos, False, 1, _rng())
    # the ring is all stone, so the search lands on the shrine -- and
    # C's makemon at an explicit square does not re-test the terrain
    # (pm_good_location is the caller's contract), so the priest ends
    # up standing on the shrine itself
    assert p is not None and p.pos == pos


# ------------------------------------------------------------
# mktemple (C: mkroom.c)
# ------------------------------------------------------------


def test_mktemple_builds_the_shrine_and_the_priest():
    """C: mktemple (mkroom.c 607-630):

        if (!(sroom = pick_room(TRUE))) return;
        sroom->rtype = TEMPLE;
        shrine_spot = shrine_pos(sroom - svr.rooms + ROOMOFFSET);
        levl[...] = ALTAR;  lev->altarmask = induced_align(80);
        priestini(&u.uz, sroom, sx, sy, FALSE);
        lev->altarmask |= AM_SHRINE;
        svl.level.flags.has_temple = 1;

    pick_room(TRUE) needs an OROOM with `doorct == 1` (or `!rn2(5)`)
    and no stair, which the helper's one-door room is.  The port's
    mktemple returns the room it claimed (C's returns void) and None
    where C returns early.
    """
    m, room = _room_map()
    w = _world(m)
    claimed = mkroom.mktemple(w, m, [], [], _rng(), 1)
    assert claimed is room
    assert room.rtype == RoomType.TEMPLE
    assert m.flags.has_temple
    altars = [
        (x, y)
        for y in range(H)
        for x in range(W)
        if m.tile_at((x, y)).typ == TerrainType.ALTAR
    ]
    assert len(altars) == 1
    shrine = altars[0]
    mask = m.tile_at(shrine).altarmask
    # induced_align(80) can only answer one of the three align bits, and
    # the only other bit C adds is AM_SHRINE -- no AM_SANCTUM, which is
    # sp_lev's high altar, not mktemple's.
    assert mask & ~0x07 == AM_SHRINE
    align = amask2align(mask & ~AM_SHRINE)
    assert align in (A_CHAOTIC, A_NEUTRAL, A_LAWFUL)
    # the shrine is inside the room (C: the center, or a free square)
    assert room.contains(shrine)
    p = priest.findpriest(w, 1, m.room_of(room))
    assert p is not None
    assert p.epri is not None and p.epri.shrpos == shrine
    assert p.epri.shralign == align
    assert p.lev == 1 and p.mpeaceful
    assert max(abs(p.pos[0] - shrine[0]), abs(p.pos[1] - shrine[1])) <= 1
    # C's has_shrine (priest.c 375-389): an ALTAR that still carries
    # AM_SHRINE and whose mask still names the priest's own alignment.
    assert priest.has_shrine(p, m)
    assert_item_locations(w)


def test_second_mktemple_on_a_one_room_level_returns_none():
    """C: pick_room(TRUE) (mkroom.c 219-241) starts at
    `&svr.rooms[rn2(svn.nroom)]`, walks `nroom` slots with a wrap, and
    skips every room whose `rtype != OROOM` (plus both stair rooms) --
    so once the only room is a TEMPLE, the second claim finds nothing,
    mktemple returns before touching the level (`if (!(sroom =
    pick_room(TRUE))) return;`) and there is still exactly one altar.

    (The search still costs the one `rn2(nroom)` start draw; it does not
    re-stock, re-light or crash.)"""
    m, room = _room_map()
    w = _world(m)
    first = mkroom.mktemple(w, m, [], [], _rng(), 1)
    assert first is room
    second = mkroom.mktemple(w, m, [], [], _rng(2), 1)
    assert second is None
    altars = sum(
        1
        for y in range(H)
        for x in range(W)
        if m.tile_at((x, y)).typ == TerrainType.ALTAR
    )
    assert altars == 1


# ------------------------------------------------------------
# intemple (C: priest.c, reduced)
# ------------------------------------------------------------


def _tended_temple():
    m, room = _room_map()
    w = _world(m)
    mkroom.mktemple(w, m, [], [], _rng(), 1)
    return w, m, room


def test_intemple_tended_temple_gives_the_entry_and_the_peace():
    """C: intemple's tended half (priest.c 423-500).  With a shrine the
    priest owns, the hero co-aligned with it and a non-sinful alignment
    record, the messages are

        "Pilgrim, you enter a sacred place!"      (461-465)
        You("experience %s sense of peace.",
            u.ualign.record >= ALGN_DEVOUT ? "a" : "an unusual")  (480-482)

    ALGN_DEVOUT is 14 (priest.c 10) and a fresh hero's record is 0, so
    the peace line is the "an unusual" form; pyhack has no alignment
    record at all, so it can only ever be that form.  (C would also
    print the "The priest intones:" introduction first, 432-447.)
    """
    w, m, room = _tended_temple()
    shrine = _shrine(m)
    # the hero is co-aligned with the altar: the C peace branch
    w.hero_align = amask2align(m.tile_at(shrine).altarmask & ~AM_SHRINE)
    texts = _texts(priest.intemple(w, room, _rng()))
    assert "Pilgrim, you enter a sacred place!" in texts
    assert "You experience an unusual sense of peace." in texts


def test_intemple_gives_the_forbidding_feeling_when_misaligned():
    """C: the other half of the same if (priest.c 473-485) --
    `!shrined || !p_coaligned(priest) || u.ualign.record <= ALGN_SINNED`
    gives `You("have a%s forbidding feeling...", "")` for a merely
    misaligned hero (`" strange"` is appended only when the record is
    the reason, which needs an alignment record pyhack does not have).
    The pilgrim line itself does not change: the place is still
    sacred."""
    w, m, room = _tended_temple()
    shrine = _shrine(m)
    align = amask2align(m.tile_at(shrine).altarmask & ~AM_SHRINE)
    w.hero_align = A_CHAOTIC if align != A_CHAOTIC else A_LAWFUL
    texts = _texts(priest.intemple(w, room, _rng()))
    assert "Pilgrim, you enter a sacred place!" in texts
    assert "You have a forbidding feeling..." in texts


def test_intemple_desecrated_when_the_shrine_is_gone():
    """C: has_shrine() (priest.c 375-389) requires the square to still
    be an ALTAR carrying AM_SHRINE *and* to still match the priest's
    alignment; with the altar gone `shrined` is FALSE, so the pilgrim
    line says "desecrated" (461-465) and the forbidding branch is taken
    on `!shrined` alone (473-477).
    """
    w, m, room = _tended_temple()
    shrine = _shrine(m)
    m.tile_at(shrine).typ = TerrainType.ROOM
    texts = _texts(priest.intemple(w, room, _rng()))
    assert "Pilgrim, you enter a desecrated place!" in texts
    assert "You have a forbidding feeling..." in texts


def test_intemple_untended_temple_is_eerie_and_maybe_ghosted():
    """C: the untended half (priest.c 501-537) -- `switch (rn2(4))`
    picks the eerie line (case 3 prints nothing), then `!rn2(5)` gives a
    1-in-5 ghost made at the hero's own square with MM_NOMSG, so
    makemon's `x,y == the hero && !in_mklev` arm moves it to a
    neighbouring square via enexto_core; it is then made hostile.

    Across seeds the ghost must come out at least once, and every
    message must be one of C's lines.  The ghost's line depends on how
    many ghosts the level has already born (`ngen < 5` -> "enormous",
    `ngen < 10` -> '!' instead of '.'), and it is followed by the
    (verbose-only) fright line.

    The suite calls intemple() directly, so C's own front gate -- "don't
    do anything if hero is already in the room", `temple_occupied(
    u.urooms0)` at priest.c 419-421, which is about the room string the
    hero had *last* turn, not about where his square is now -- is the
    caller's (check_special_room's) business and is not exercised here.
    """
    eerie = {
        # rn2(4) == 0 / 1 / 2; case 3 prints nothing
        "You have an eerie feeling...",
        "You feel like you are being watched.",
        "A shiver runs down your spine.",
    }
    ghost_lines = {
        # pline("A%s ghost appears next to you%c", ...) -- canspotmon()
        "An enormous ghost appears next to you!",
        "A ghost appears next to you!",
        "A ghost appears next to you.",
        # ... or, when the ghost cannot be spotted:
        "You sense a presence close by!",
        # the nomul(-3) rider of the appearance (flags.verbose):
        "You are frightened to death, and unable to move.",
    }
    allowed = eerie | ghost_lines
    ghosts = 0
    for seed in range(30):
        # a TEMPLE room with its shrine, and no priest: untended
        m = blank_map(W, H)
        room = add_room(m, 5, 4, 11, 8, True, RoomType.TEMPLE, False)
        topologize(m, room)
        w = _world(m, hero_pos=(5, 4))
        m.tile_at((8, 6)).typ = TerrainType.ALTAR
        m.tile_at((8, 6)).altarmask = AM_SHRINE | AM_NEUTRAL
        events = priest.intemple(w, room, _rng(seed))
        for text in _texts(events):
            assert text in allowed, text
        ghost = next(
            (
                a
                for a in w.actors.values()
                if not a.is_hero
                and a.mdata is not None
                and a.mdata.pmnames[2] == "ghost"
            ),
            None,
        )
        if ghost is not None:
            ghosts += 1
            assert not ghost.mpeaceful
            # C 531-535: the fright line, then nomul(-3) + the reason
            # + the "You regain your composure." nomovemsg (Wave 230:
            # the real World.multi counter).
            assert w.multi == -3
            assert w.multi_reason == "being terrified of a ghost"
            assert w.nomovemsg == "You regain your composure."
            hero = w.hero
            assert (
                max(abs(ghost.pos[0] - hero.pos[0]), abs(ghost.pos[1] - hero.pos[1]))
                <= 1
            )
    assert ghosts, "a 1-in-5 ghost over 30 seeds must come out at least once"


# ------------------------------------------------------------
# the refused entry points (C: src/pray.c -- NOT ported)
# ------------------------------------------------------------


def test_pray_and_offer_are_stubbed_refusals():
    """src/pray.c is not ported: both commands answer the port-wide
    placeholder line and spend a turn.

    C's answers for the same two commands on an ordinary square are:

      * #offer -> dosacrifice (pray.c 1854-1867): `!on_altar()` gives
        You("are not %s an altar.", Levitation || Flying ? "over" : "on")
        ("You are not on an altar.") and returns **ECMD_OK**, i.e. the
        refusal is a FREE action, not a turn;
      * #pray -> dopray (pray.c 2199-2231): there is no altar gate at
        all -- the hero prays wherever he stands ("You begin praying to
        <deity>.") unless he is a demon whose god is repugnant to him.

    So neither the text below nor the turn it costs is a C rule; both
    are the stub's, and they belong to src/pray.c when it lands.
    """
    m, _room = _room_map()
    w = _world(m)
    for cmd in (PrayCommand(), OfferCommand()):
        events = step(w, cmd, _rng())
        assert "You feel you should not do that here." in _texts(events)
    # the stub's convention (C would answer ECMD_OK here -- see above)
    assert w.turn == 2, "the stub refusals spend a turn each"


# ------------------------------------------------------------
# the room-entry hook (C: check_special_room, the temple half)
# ------------------------------------------------------------


def test_temple_entry_message_fires_on_the_room_crossing_only():
    m, room = _room_map()
    w = _world(m)
    mkroom.mktemple(w, m, [], [], _rng(), 1)
    # an open doorway on the room's top wall, the hero just outside it.
    # The door keeps the stamped roomno / edge / lit of the wall tile it
    # replaces: topologize marks that whole ring (mklev.c 1634-1642), so
    # C's `levl[u.ux][u.uy].roomno` already names the room while the
    # hero stands in the doorway -- which is why the entry fires there
    # and not one square later.  The approach square is a corridor (C's
    # hero never stands on open rock, and column 0 is the border).
    m.tiles[2][5] = Tile(typ=TerrainType.CORR)
    wall = m.tiles[3][5]
    m.tiles[3][5] = Tile(
        typ=TerrainType.DOOR,
        door_mask=DoorMask(0),  # D_NODOOR: an open doorway
        roomno=wall.roomno,
        edge=wall.edge,
        lit=wall.lit,
    )
    w.actors["player"] = make_hero(pos=(5, 2))
    # crossing into the temple fires the entry message...
    events = step(w, MoveCommand(0, 1), _rng())
    assert any("Pilgrim, you enter a" in t for t in _texts(events))
    # ...and moving on inside the room does not re-fire it (C's
    # check_special_room only walks the newly *entered* rooms,
    # hack.c 3654-3661, and TEMPLE is the one type it never demotes to
    # OROOM, so a re-entry would speak again)
    events = step(w, MoveCommand(0, 1), _rng())
    assert not any("Pilgrim" in t for t in _texts(events))
