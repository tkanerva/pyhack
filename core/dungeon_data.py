"""The dungeon topology data (hand-port of ``dat/dungeon.lua``).

Table policy (the ``*_data.py`` convention, core.monst_data /
core.objects_data): the table is C's, whole -- every dungeon and every
level record of ``dat/dungeon.lua`` in the file's own order, with the
Lua's own numbers.  The machinery that READS it (init_dungeons, the
placement walk, the predicates) is core.dungeon; this module carries
only the data rows, as plain dicts keyed the way the Lua keys them
(``name`` / ``bonetag`` / ``base`` / ``range`` / ``branches`` /
``levels`` / ``flags`` / ``lvlfill`` / ``chance`` / ``entry`` /
``alignment`` / ``chainlevel`` / ``protofile`` / ``themerooms`` /
``nlevels``), so the port of ``init_dungeon_dungeons`` (dungeon.c
996-1118) stays a straight field walk.

The Lua's own comments are kept where they carry a rule (the minend
no-bones note, the x- prefix quest substitution).  Records the port
does NOT use yet keep their Lua fields verbatim (``nlevels`` -- C
reads it in init_dungeon_levels' rndlevs; ``protofile`` -- Vlad's
Tower's proto; ``themerooms`` -- the themed rooms, a separate wave).

C: dat/dungeon.lua (the whole file); the readers are dungeon.c
init_dungeon_dungeons 996-1118 / init_dungeon_levels 796-864 /
init_dungeon_branches 866-930.
"""

from __future__ import annotations

from typing import Dict, List

# C: dat/dungeon.lua's `dungeon = { ... }` -- the nine dungeons, in the
# file's order.  A record's fields are the Lua's own (see the module
# docstring); the flag strings are get_dgn_flags' (dungeon.c 747-749:
# town / hellish / mazelike / roguelike / unconnected) and the
# alignment strings get_dgn_align's (783-788: unaligned / noalign /
# lawful / neutral / chaotic).
DUNGEONS: List[Dict] = [
    # -- The Dungeons of Doom ------------------------------------------------
    {
        "name": "The Dungeons of Doom",
        "bonetag": "D",
        "base": 25,
        "range": 5,
        "alignment": "unaligned",
        "themerooms": "themerms.lua",
        "branches": [
            # The Gnomish Mines: a down staircase from the main dungeon.
            {"name": "The Gnomish Mines", "base": 2, "range": 3},
            # Sokoban: an up staircase, chained relative to the oracle.
            {
                "name": "Sokoban",
                "chainlevel": "oracle",
                "base": 1,
                "direction": "up",
            },
            # The Quest: a portal, chained relative to the oracle.
            {
                "name": "The Quest",
                "chainlevel": "oracle",
                "base": 6,
                "range": 2,
                "branchtype": "portal",
            },
            # Fort Ludios: a portal.
            {
                "name": "Fort Ludios",
                "base": 18,
                "range": 4,
                "branchtype": "portal",
            },
            # Gehennom: chained relative to the castle, no down stairs.
            {
                "name": "Gehennom",
                "chainlevel": "castle",
                "base": 0,
                "branchtype": "no_down",
            },
            # The Elemental Planes: an up staircase, no down stairs.
            {
                "name": "The Elemental Planes",
                "base": 1,
                "branchtype": "no_down",
                "direction": "up",
            },
        ],
        "levels": [
            # The rogue level: C's dungeon.h flag strings are
            # "roguelike" (get_dgn_flags 748); the Lua's own spelling
            # is kept verbatim and mapped in core.dungeon.
            {
                "name": "rogue",
                "bonetag": "R",
                "base": 15,
                "range": 4,
                "flags": "roguelike",
            },
            {
                "name": "oracle",
                "bonetag": "O",
                "base": 5,
                "range": 5,
                "alignment": "neutral",
            },
            {
                "name": "bigrm",
                "bonetag": "B",
                "base": 10,
                "range": 3,
                "chance": 40,
                "nlevels": 13,
            },
            {
                "name": "medusa",
                "base": -5,
                "range": 4,
                "nlevels": 4,
                "alignment": "chaotic",
            },
            {"name": "castle", "base": -1},
        ],
    },
    # -- Gehennom -------------------------------------------------------------
    {
        "name": "Gehennom",
        "bonetag": "G",
        "base": 20,
        "range": 5,
        "flags": ["mazelike", "hellish"],
        "lvlfill": "hellfill",
        "alignment": "noalign",
        "branches": [
            # Vlad's Tower: an up staircase from Gehennom.
            {"name": "Vlad's Tower", "base": 9, "range": 5, "direction": "up"},
        ],
        "levels": [
            {"name": "valley", "bonetag": "V", "base": 1},
            {"name": "sanctum", "base": -1},
            {"name": "juiblex", "bonetag": "J", "base": 4, "range": 4},
            {"name": "baalz", "bonetag": "B", "base": 6, "range": 4},
            {"name": "asmodeus", "bonetag": "A", "base": 2, "range": 6},
            {"name": "wizard1", "base": 11, "range": 6},
            # 5.0.0: wizard2 / wizard3 chain relative to wizard1.
            {"name": "wizard2", "bonetag": "X", "chainlevel": "wizard1", "base": 1},
            {"name": "wizard3", "bonetag": "Y", "chainlevel": "wizard1", "base": 2},
            {"name": "orcus", "bonetag": "O", "base": 10, "range": 6},
            {"name": "fakewiz1", "bonetag": "F", "base": -6, "range": 4},
            {"name": "fakewiz2", "bonetag": "G", "base": -6, "range": 4},
        ],
    },
    # -- The Gnomish Mines ----------------------------------------------------
    {
        "name": "The Gnomish Mines",
        "bonetag": "M",
        "base": 8,
        "range": 2,
        "alignment": "lawful",
        "flags": ["mazelike"],
        "lvlfill": "minefill",
        "levels": [
            {
                "name": "minetn",
                "bonetag": "T",
                "base": 3,
                "range": 2,
                "nlevels": 7,
                "flags": "town",
            },
            # 5.0.0: minend changed to no-bones to simplify achievement
            # tracking (the Lua's own comment; the bonetag is commented
            # out in the dat file too).
            {"name": "minend", "base": -1, "nlevels": 3},
        ],
    },
    # -- The Quest -------------------------------------------------------------
    {
        "name": "The Quest",
        "bonetag": "Q",
        "base": 5,
        "range": 2,
        "levels": [
            # The x- prefix is the quest role substitution: C's
            # fixup_level_locations (dungeon.c 1147-1152) rewrites the
            # proto to <role filecode><suffix> ("Hea-strt" .. "Wiz-goal")
            # -- the registry stems of the 13 quest roles (PLAN-SPLEV
            # phase 7 row 12).
            {"name": "x-strt", "base": 1, "range": 1},
            {"name": "x-loca", "bonetag": "L", "base": 3, "range": 1},
            {"name": "x-goal", "base": -1},
        ],
    },
    # -- Sokoban ---------------------------------------------------------------
    {
        "name": "Sokoban",
        "base": 4,
        "alignment": "neutral",
        "flags": ["mazelike"],
        "entry": -1,
        "levels": [
            {"name": "soko1", "base": 1, "nlevels": 2},
            {"name": "soko2", "base": 2, "nlevels": 2},
            {"name": "soko3", "base": 3, "nlevels": 2},
            {"name": "soko4", "base": 4, "nlevels": 2},
        ],
    },
    # -- Fort Ludios ------------------------------------------------------------
    {
        "name": "Fort Ludios",
        "base": 1,
        "bonetag": "K",
        "flags": ["mazelike"],
        "alignment": "unaligned",
        "levels": [
            {"name": "knox", "bonetag": "K", "base": -1},
        ],
    },
    # -- Vlad's Tower -----------------------------------------------------------
    {
        "name": "Vlad's Tower",
        "base": 3,
        "bonetag": "T",
        "protofile": "tower",
        "alignment": "chaotic",
        "flags": ["mazelike"],
        "entry": -1,
        "levels": [
            {"name": "tower1", "base": 1},
            {"name": "tower2", "base": 2},
            {"name": "tower3", "base": 3},
        ],
    },
    # -- The Elemental Planes ----------------------------------------------------
    {
        "name": "The Elemental Planes",
        "bonetag": "E",
        "base": 6,
        "alignment": "unaligned",
        "flags": ["mazelike"],
        "entry": -2,
        "levels": [
            {"name": "astral", "base": 1},
            {"name": "water", "base": 2},
            {"name": "fire", "base": 3},
            {"name": "air", "base": 4},
            {"name": "earth", "base": 5},
            # The dummy surface level: C's fixup_level_locations
            # (dungeon.c 1181-1192) shifts the endgame's depth_start so
            # earth reads depth -1 instead of 0.
            {"name": "dummy", "base": 6},
        ],
    },
    # -- The Tutorial --------------------------------------------------------------
    {
        "name": "The Tutorial",
        "base": 2,
        "flags": ["mazelike", "unconnected"],
        "levels": [
            {"name": "tut-1", "base": 1},
            {"name": "tut-2", "base": 2},
        ],
    },
]

# C: fixup_level_locations' level_map[] (dungeon.c 707-741) -- the
# hardcoded special-level names the topology resolves to fixed C
# variables (air_level .. tower3_level).  The port's readers use the
# proto names through find_level; the table is kept so the
# resolution order is on record.
LEVEL_MAP_NAMES: tuple = (
    "air",
    "earth",
    "fire",
    "water",
    "astral",
    "dummy",
    "medusa1",
    "medusa2",
    "medusa3",
    "medusa4",
    "minetn",
    "oracle",
    "sokoban",
    "soko1",
    "soko2",
    "soko3",
    "soko4",
    "knox",
    "valley",
    "sanctum",
    "juiblex",
    "orcus",
    "asmodeus",
    "baalz",
    "wizard1",
    "wizard2",
    "wizard3",
    "fakewiz1",
    "fakewiz2",
    "tower1",
    "tower2",
    "tower3",
    "quest",
    "x-strt",
    "x-loca",
    "x-goal",
)

__all__ = ["DUNGEONS", "LEVEL_MAP_NAMES"]
