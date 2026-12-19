"""PLAN-SPLEV row 5 prerequisite: the end-of-level fill_special_room
tail in core.des.finalize_level.

C runs the stocking loop for EVERY level: makelevel's tail
(mklev.c 1417-1421, "regardless of whether this is a special level,
proto level, or ordinary level") AND lspo_finalize_level's own loop
(sp_lev.c 6067-6069).  The port's makelevel carries the ordinary-level
half (step 9); finalize_level now carries the proto-level half -- the
end-of-level shop stocking the town programs (minetn-2 … minetn-7)
create through des.room({type="shop"}) / des.region({type="shop",
filled=1}).

The pin is the wiring's own observable: a shop room's FILL_NORMAL
stocking sets Map.flags.has_shop (and the shopkeeper, when the room
has a usable door -- a doorless room leaves the shop empty exactly as
C's shkinit does).  The OROOM no-op pin is the refusal half: C's
fill_special_room refuses an ordinary room before any stocking.
"""

from __future__ import annotations

from conftest import make_world
from core import rnd as RND
from core.des import Des, finalize_level
from core.mklev import add_room
from core.types import FILL_NORMAL, Map, RoomType, TerrainType, Tile


def _stone_world(width=80, height=21):
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def test_finalize_level_stocks_a_shop_room():
    """A FILL_NORMAL shop room is stocked by finalize_level's tail:
    the has_shop flag lands (the doorless room leaves the shop empty,
    C's shkinit -1 arm -- the flag is the wiring's observable)."""
    w = _stone_world()
    room = add_room(w.map, 10, 5, 15, 9, True, RoomType.SHOPBASE)
    room.needfill = FILL_NORMAL
    des = Des(world=w, map=w.map, rng=RND.Rng(b"fill-tail"))
    finalize_level(des)
    assert w.map.flags.has_shop is True


def test_finalize_level_refuses_ordinary_rooms():
    """C's fill_special_room refuses an OROOM room before any stocking
    (the bigrm / tut / oracle programs' rooms all answer this -- the
    wiring is a no-op for every pre-row-5 level)."""
    w = _stone_world()
    add_room(w.map, 10, 5, 15, 9, True, RoomType.OROOM)
    des = Des(world=w, map=w.map, rng=RND.Rng(b"fill-tail-ooroom"))
    finalize_level(des)
    assert w.map.flags.has_shop is False
