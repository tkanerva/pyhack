"""The imperative shell: a ~40-line game loop around the pure core.

keys in   ->  read_command()
command   ->  step(world, cmd, rng)
events    ->  message log + screen
"""

from __future__ import annotations

import os
import random
import sys
from typing import List, Union

from core import GameOverEvent, ListCommand, MessageEvent, step
from core.calendar import getnow, midnight, night, phase_of_the_moon
from core.rnd import Rng
from core.worldgen import CAVERN, DEFAULT_DEPTH, DEMO, MKLEV, new_world
from ui import inventory_lines, read_command, render

# The seed of the game (the old demo's 42).
SEED = 42


def make_rng(generator: str) -> Union[random.Random, Rng]:
    """The game rng a world made by `generator` runs on.

    Two streams, and the choice is the generator's:

    - the pinned demo cave keeps ``random.Random(42)``, the stream every
      earlier wave's expectations were recorded on;
    - the generated levels (``--mklev`` / ``--cavern``) draw through the
      ported C RNG -- ``rn2`` / ``rnd`` / ``rn1`` / ``rnl`` / ``d`` /
      ``rne``, which ``random.Random`` does not have (PLAN-MKLEV.md
      decision 8) -- so they run on ``core.rnd.Rng``; it also exposes
      ``randint`` / ``choice`` / ``shuffle``, so the whole runtime
      (step, the monster AI, the combat dice) works on it unchanged.

    Seeded from the same number, so a generated game is as reproducible
    as the demo's: the same seed draws the same level.
    """
    if generator == DEMO:
        return random.Random(SEED)
    return Rng(b"pyhack:%d" % SEED)


def depth_arg(argv) -> int:
    """`--depth N`: how many levels the dungeon has (C: num_dunlevs).

    The default is ``worldgen.DEFAULT_DEPTH``; the web port parses the
    same flag the same way (ui.web.server.parse_args), so the two
    front-ends cannot drift on what a game is.
    """
    if "--depth" in argv:
        position = list(argv).index("--depth")
        try:
            depth = int(argv[position + 1])
        except (IndexError, ValueError):
            raise SystemExit("--depth wants a number")
        if depth < 1:
            raise SystemExit("--depth wants at least 1 level")
        return depth
    return DEFAULT_DEPTH


def main() -> None:
    # the level generator (WAVE3.md): --mklev / --cavern, the default
    # is the pinned demo cave; the rng follows the generator
    generator = (
        MKLEV if "--mklev" in sys.argv else (CAVERN if "--cavern" in sys.argv else DEMO)
    )
    depth = depth_arg(sys.argv)
    rng = make_rng(generator)
    # the wall clock enters the game exactly here (C: midnight() /
    # ubirthday); World.midnight and World.birth stay fixed for the
    # whole game (deterministic step).  The night / moon-phase pair
    # (C: night(), flags.moonphase) is sampled the same way -- the
    # were-creature moon gate (core.were.were_change) reads it
    world = new_world(
        rng,
        midnight=midnight(),
        generator=generator,
        levels=depth,
        night=night(),
        moonphase=phase_of_the_moon(),
    )
    world.birth = getnow()
    log: List[str] = []

    print("🎮 PyHack — functional core, events out")
    print("   (start with --mklev or --cavern for a generated level: rooms")
    print("   and corridors with doors, or a cavern)")
    print("   Arrows or the vi keys h j k l y u b n to move (WASD is retired:")
    print("   w wields, d drops) | g pick up | Q to quit")
    print("   > go down the stairs | < climb back up: the dungeon has", depth)
    print("   levels (--depth N picks another depth); level 2+ generates on")
    print("   first visit and stays intact when you come back.  Reaching the")
    print("   bottom level wins!")
    print("   s searches the eight squares around you (C: 's' -> dosearch):")
    print("   a secret door in a wall, a corridor that ends suddenly, an")
    print("   unseen trap.  Walk into a found door to open it.  #kick breaks")
    print("   one down when it is locked (C: '#kick' -> dokick: doors,")
    print("   monsters, floor objects -- and your foot, against walls)")
    print("   #loot works a container: #loot<letter> a carried one,")
    print("   #loot asks the direction -- '.' the one under your feet)")
    print("   a<letter> applies a tool (C: 'a' -> doapply -> pick_lock, src/lock.c):")
    print("   the skeleton key / lock pick / credit card unlock (and lock!) a door,")
    print("   or pick the lock of a chest under your feet -- '.' is the self;")
    print("   the attempt takes turns and a nearby monster interrupts it")
    print("   w<letter> wield a weapon (lone w unwields) | W<letter> wear armour")
    print("   T<letter> take off | A take off EVERYTHING in one turn")
    print("   t<letter> throw (lone t asks which item first; 3t<letter> throws")
    print("   at most 3 -- C's count prefix, the volley limit) | f fire the")
    print("   quiver (an empty one is refilled by C's autoquiver; f<letter>")
    print("   readies that item first; 3f limits the volley) | #talk talk to")
    print("   the shopkeeper | d<letter> drop one (d3<letter> drops 3 of a stack)")
    print("   D drops several in one turn (D, drops everything you carry)")
    print("   x swap the weapons | X toggle two-weapon combat | Q<letter> ready")
    print("   ammunition (the quiver) | c<direction> close the door one step away")
    print("   r<letter> read a scroll | z<letter> zap a wand | Z<letter> cast a spell")
    print("   A command that needs an object asks which one -- C's own prompt,")
    print("   'What do you want to wear? [c d e or ?*]' -- and a bare command")
    print("   key asks for the letter (Enter or Esc is 'Never mind.').  A zap,")
    print("   a beam spell, a throw, an apply, c and #kick ask the direction the")
    print("   way C's getdir does: the movement keys h j k l y u b n (arrows work")
    print("   too), plus < / > for a throw up or down at your feet, and '.' for")
    print("   an apply's self (the box under your feet).")
    print("   The floor carries a healing potion: pick it up (g) and")
    print("   drink it with q<letter>.  Capital Q still quits.")
    print("   i lists everything you carry (C: ddoinv); a class glyph")
    print('   lists just that class: ) weapons, [ armour, " amulets,')
    print("   = rings, ( tools.  * shows what you wear and wield (and what")
    print("   is quivered / swap-wielded), and $ your wallet.  A listing")
    print("   costs no turn.  A cursed item refuses its command and the")
    print("   rest of the batch goes on (A reports and keeps going).")
    print("   Every carried item keeps its own letter (C: invlet_constant):")
    print("   picking up or dropping one never re-letters the rest of the pack.")
    print("   e<letter> eat a food (the demo floor carries an apple, an orange,")
    print("   a food ration and a melon -- pick them up with g first).  The big")
    print("   foods are a multi-turn meal (a food ration: 5 turns, first bite")
    print("   instant): a monster that comes near interrupts it, and eating")
    print("   the same item again resumes where you left off.")
    print("   (zaps and beam spells ask for the direction, as above)")
    print(
        "   The floor scrolls (enchant weapon/armor, remove curse, "
        "teleportation, blank paper) are read with r<letter> -- the "
        "cursed cloak needs a remove curse scroll before it can come off."
    )
    print(
        "   The floor wands (striking, cold) and books (magic missile, "
        "cone of cold, healing) are the zap-port demo kit: the wand of "
        "cold and the cone of cold book run the SAME effect (the shared "
        "zap registry)."
    )
    print("   : looks at what is here without picking anything up")
    print("   (C: ':' -> dolook) -- and walking onto a square with an")
    print("   item on it says what you see there (C's check_here).")
    print("   Bump into a monster to attack it!")
    print("   Traps trigger when you step on them (30% chance).")
    print("   The AC on the status line is the computed effective AC")
    print("   (base 10 - your worn gear; wear the floor armour!).")
    print("   Pw on the status line is spell power: casting a level-N book")
    print("   costs 5*N Pw, and it regens slowly (1 Pw every 37 turns at")
    print("   level 1).  Your hunger is on the status line too: the gauge")
    print("   drains 1/turn (900 at start); at 'Weak' you may faint, a")
    print("   fainted hero starves if not fed, and eating while 'Satiated'")
    print("   can choke you (choking is 19/20 fatal).  Too hungry (<= 10)")
    print("   you can't cast spells.")
    print("   The floor items wear their NetHack glyphs")
    print("   (defsym.h): ? scrolls, ) weapons, [ armour, + spell books,")
    print("   / wands.")
    print("   The map is your memory: a square you have not seen is blank,")
    print("   a wall is | or - only once you have looked at it, a corridor")
    print("   you walked down stays #, and monsters show only while you can")
    print("   see them (the floor glyphs you have seen are remembered).")
    print()

    while not world.over:
        os.system("cls" if os.name == "nt" else "clear")
        print(render(world, log))
        cmd = read_command(world, log=log)
        if cmd is None:
            break
        if isinstance(cmd, ListCommand):
            # a listing is a RENDER, not a turn (C: ddoinv & co. return
            # ECMD_OK): the console answers it from the world, the player
            # reads it at leisure, and the loop redraws -- step() is
            # never called, so the clock does not advance
            print()
            for line in inventory_lines(world, cmd.what):
                print("   " + line)
            input("   (press Enter) ")
            continue
        events = step(world, cmd, rng)
        for e in events:
            if isinstance(e, MessageEvent):
                log.append(e.text)
            elif isinstance(e, GameOverEvent):
                log.append(e.reason)

    os.system("cls" if os.name == "nt" else "clear")
    print(render(world, log))
    if not world.hero.alive:
        print("💀 HERO DEAD — Thanks for playing the NetHack demo!")
    else:
        # the ONLY victory is reaching the bottom level (the stairs'
        # goto_level win; "all monsters cleared" is no longer an
        # ending -- the demo ends at level `depth`)
        print("🎉 You have reached the bottom of the dungeon!")


if __name__ == "__main__":
    main()
