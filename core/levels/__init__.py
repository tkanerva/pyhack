"""The level programs (PLAN-SPLEV phase 7, §3.1: the front end is an
interface, not a dependency).

One Python module per ``dat/*.lua`` level program (option D -- the
hand port; PLAN-SPLEV.md §2), each carrying the same ``des.*`` calls in
the same order as its Lua source.  ``build_level`` is C's
``create_des_coder`` + ``load_lua`` + ``load_special`` chain made
explicit: the caller hands over the level's Map + rng, the helper builds
the ``Des``, runs the program, then runs ``core.splev.load_special``'s
post passes.

TOPOLOGY (phase 8 part 1, Wave 182): the dungeon topology that answers
"which program for which level?" (C's ``dlevel`` ->
``dat/dungeon.lua``) lives in ``core.dungeon`` (``init_dungeons`` +
the ``Dungeon`` / ``TopoLevel`` / ``Branch`` records + the
``find_level`` / ``is_special`` lookups; the data is
``core.dungeon_data``).  The BRANCH STAIRS / portals (which
``stway->tolev`` points where) are phase 8 part 2 -- the named skips
at ``core.dungeon``'s sites.  ``build_level`` stays the entry point.
"""

from typing import Any, Callable, Dict

from ..des import Des
from ..splev import load_special
from ..types import Map, World

# C: the level programs, keyed by their dat/<name>.lua stem.  A level
# module exposes ``build(des)`` (PLAN-SPLEV.md §3.1's interface).
LevelProgram = Callable[[Des], None]

LEVELS: Dict[str, LevelProgram] = {}


def register(name: str) -> Callable[[LevelProgram], LevelProgram]:
    """Decorator: add a level program to the registry under its
    ``dat/<name>.lua`` stem."""

    def deco(fn: LevelProgram) -> LevelProgram:
        LEVELS[name] = fn
        return fn

    return deco


def build_level(world: World, map_: Map, rng: Any, name: str = "bigrm-1") -> Des:
    """C's ``load_special`` head made explicit: build the coder, run the
    level program, run the post passes.  Returns the ``Des`` (a caller
    that needs the coder's own fields -- ``splev_map`` and friends --
    reads it back)."""
    from . import (  # noqa: F401  (registers the programs)
        arcfila,
        arcfilb,
        arcgoal,
        arcloca,
        arcstrt,
        asmodeus,
        baalz,
        barfila,
        barfilb,
        bargoal,
        barloca,
        barstrt,
        bigrm1,
        bigrm2,
        bigrm3,
        bigrm4,
        bigrm5,
        bigrm6,
        bigrm7,
        bigrm8,
        bigrm9,
        bigrm10,
        bigrm11,
        bigrm12,
        bigrm13,
        castle,
        cavfila,
        cavfilb,
        cavgoal,
        cavloca,
        cavstrt,
        fakewiz1,
        fakewiz2,
        heafilb,
        heafila,
        heagoal,
        healoca,
        heastrt,
        hellfill,
        juiblex,
        knifila,
        knifilb,
        knigoal,
        kniloca,
        knistrt,
        knox,
        medusa1,
        medusa2,
        medusa3,
        medusa4,
        monfila,
        monfilb,
        mongoal,
        monloca,
        monstrt,
        minend1,
        minend2,
        minend3,
        minefill,
        minetn1,
        minetn2,
        minetn3,
        minetn4,
        minetn5,
        minetn6,
        minetn7,
        oracle,
        orcus,
        prifila,
        prifilb,
        prigoal,
        priloca,
        pristrt,
        rogfila,
        rogfilb,
        roggoal,
        rogloca,
        rogstrt,
        samfila,
        samfilb,
        samgoal,
        samloca,
        samstrt,
        soko11,
        soko12,
        soko21,
        soko22,
        soko31,
        soko32,
        soko41,
        soko42,
        sanctum,
        toufila,
        toufilb,
        tougoal,
        touloca,
        toustrt,
        tower1,
        tower2,
        tower3,
        tut1,
        tut2,
        valley,
        valfila,
        valfilb,
        valgoal,
        valloca,
        valstrt,
        wizfila,
        wizfilb,
        wizard1,
        wizard2,
        wizard3,
        wizgoal,
        wizloca,
        wizstrt,
    )

    program = LEVELS.get(name)
    if program is None:
        raise KeyError(f"no level program '{name}'")
    des = Des(world=world, map=map_, rng=rng)
    program(des)
    load_special(world, map_, rng, des)
    return des
