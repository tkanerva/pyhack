# PyHack

An experimental NetHack port in Python, rebuilt around a
**functional core / events out** architecture.

The whole game simulation lives in `core/` and is pure: no I/O, no
global state, no message bus. One function advances the game; side
effects come back as data. See [ARCHITECTURE.md](ARCHITECTURE.md) for
the design rationale and the old-file → new-file mapping.

## Layout

```
core/            pure simulation (no I/O)
  types.py         World, Monster, Trap, Item, Map, Stairway, all enums
  events.py        Event dataclasses (the "side effects out")
  commands.py      MoveCommand / WaitCommand / ZapCommand / ...
  step.py          step(world, cmd, rng) -> [Event]   <- the heart
  rules.py         dice, resistances, apply_damage, status tickers,
                   process_events (the event-apply choke point)
  worldgen.py      the dungeon (20 levels, generated lazily)
  traps.py  detect.py  zap.py  potions.py  scrolls.py  spells.py
  hunger.py
  worn.py  rings.py  pickup.py  stairs.py  doors.py  occupation.py
  uhitm.py  mhitu.py  weapon.py  vision.py  energy.py  props.py
  display.py  glyph.py   what the hero remembers of the map
  objects*.py  monst*.py  mondata*.py  o_init.py  items.py
               the C tables (declarations / data / API split)
  isaac64.py  rnd.py  hacklib*.py
               the RNG core + the hacklib helpers
ui/              console rendering + key input (the only I/O)
  prompts.py       C's getobj / getdir questions -- the prompt text,
                   the suggested letters and the retry loop, shared
                   by the console and the web port
  web/             the tiled port: tiles.py (glyph -> atlas index),
                   server.py (stdlib HTTP), game.js (HTML5 canvas)
main.py          ~40-line game loop gluing core to ui
tests/           pytest suite
tools/           the converters behind the checked-in generated tables
```

## Run

```
python main.py            # the pinned demo cave
python main.py --mklev    # a generated level: rooms, corridors, doors
python main.py --cavern   # a generated cavern
python main.py --depth 5  # any of the above, in a 5-level dungeon

python -m ui.web          # the same game in a browser, drawn with
                          # NetHack 5.0's tile art (see "Web UI")
```

Arrow keys or the vi keys `h j k l y u b n` to move (the same set the
web UI binds; WASD is retired: `w` wields, `d` drops), bump a
monster to attack it, `g` to pick up, `#loot` a container (C's `l` --
the vi `l` is the east move in both ports), `t<letter>` throw (a lone
`t` asks which item first), `f` fire the quiver (an empty quiver is
refilled by C's own `autoquiver`; `f<letter>` readies that item
first, and a `3f` prefix limits the volley like `3t`), `w<letter>`
wield a weapon (lone
`w` unwields), `W<letter>` wear armour, `T<letter>` take off, `A` take
off EVERYTHING in one turn, `#talk` talk to the shopkeeper,
`#kick` kick (it asks the direction), `a<letter>` apply a tool (C: 'a'
-> doapply -- the skeleton key / lock pick / credit card; it asks the
direction, `.` the box under your feet, and C's "Unlock it?"),
`d<letter>` drop one (a `3d<letter>` count prefix splits the stack),
`D` drop several in one turn (`D,` drops everything you carry),
`x` swap the weapons, `X` toggle two-weapon combat, `Q<letter>` ready
the quiver, `q<letter>` quaff a potion, `r<letter>` read a scroll,
`z<letter>` zap a wand, `Z<letter>` cast a book, `c` close the door one
step away (it asks the direction), `e<letter>` eat a food (letters are
the inventory letters on the screen), capital `Q` to quit.  Every
command that needs a second keystroke asks C's own question
(`ui/prompts.py`, the module the web port draws its buttons from): `W`
then the inventory letter, and a zap / beam spell / throw / `c` ask the
direction the way `getdir()` does -- the movement keys `h j k l y u b n`
(an arrow works too), plus `<` / `>` for a throw up or down at your
feet; a bare command key asks, and Enter or Esc is `"Never mind."`.
`>` goes down the stairs, `<` climbs
back up: the dungeon is 20 levels deep (`--depth N` for another),
level 2+ generates on first visit and stays intact when you come back,
and reaching the bottom level wins.  `s` searches the eight squares
around you (C: `#search`, `src/detect.c`): a **secret door** in a room
wall, a corridor that **ends suddenly** (a secret corridor), or an
unseen trap -- each found with C's own odds, and a found door is
opened by walking into it.  Without it a generated level can be a dead
end, since the room generator hides doors from depth 3 on -- and
`#kick` (C: `#kick`, `src/dokick.c`) is the way past a **locked** one:
kicking crashes the door open (or springs it, if trapped), uncovers
secret doors and corridors, kicks monsters and floor objects, and hurts
your foot against walls.  The quiet way past is C's other one
(`src/lock.c`, PLAN-KICK.md phase B): apply a **skeleton key** (the
shopkeeper carries one), a **lock pick** or a **credit card** with
`a<letter>` -- the attempt takes turns (a nearby monster interrupts
it), and a key unlocks *and* locks, a pick or card picks the lock.
Kills grant experience: the level and XP are on the status
line, and a level-up gives +2 HP plus a spell-power bump.  The status
line shows the computed effective `AC` (base 10 minus the worn gear --
go get the floor armour), the spell `Pw` (a level-N book costs 5*N Pw,
slow regen) and the hunger gauge: it
drains 1/turn, fainting / starving / choking are live, and a big
food is a multi-turn meal a nearby monster interrupts (eating the
same item again resumes it).  The map is your **memory** of the level
(NetHack's display layer): a square you have not seen is blank, a wall
only becomes `|`/`-` once you have looked at it, a corridor you walked
through stays `#`, and monsters are only drawn while you can see them
-- the floor items wear their NetHack glyphs (the defsym.h
object-class table): `?` scrolls, `)` weapons,
`[` armour, `+` spell books, `/` wands, `>` / `<` the stairs.  The
floor kit: the demo scrolls (enchant weapon/armor, remove curse,
teleportation, blank paper), the wands (striking, cold) and the books
(magic missile, cone of cold, healing); the cursed floor cloak only
comes off after a remove curse scroll.

## Web UI

`python -m ui.web` serves the same `step()` to a browser: an HTML5
canvas drawn with NetHack 5.0's own tiles, the map as a grid of tile
indices (`ui/web/tiles.py` is C's `glyphmap[].tileidx`).  Flags are
main.py's (`--mklev`, `--cavern`, `--depth N`), plus `--port N` and
`--tiles PATH`.
Keys: arrows or `hjklyubn`, `g`, `#loot`, `#kick`, `s`, `>`, `<`, `.`, `x` /
`X` / `A`, `p`, and `i` (plus the class glyphs) for the pack.  The
console port binds the same movement set (`l` is the east move there
too, and C's loot command rides `#loot` in both ports).

A command that needs a second keystroke asks C's question instead of
gluing the keys together -- and both front-ends ask it through the same
module, `ui/prompts.py`: `W` wear, `T` take off, `w` wield, `q` quaff,
`r` read, `e` eat, `z` zap, `Z` cast, `Q` ready, `t` throw, `d` drop,
and `c` for a closed door's direction.  The prompt text, the letters it
suggests and the refusal lines are C's (`getobj` / `getdir`).  In the
browser the frame carries the question ("What do you want to wear?
[c d e or ?*]") and the page draws its answers as buttons under the
map; in the console the same text is printed and answered with a typed
line (`Wc` is C's `W` and then `c` at the prompt, and a bare `W` asks).
`z` / `Z` (beam spells) / `t` then ask the direction the way C's getdir
does -- the movement keys, plus `<` / `>` for a throw's up / down --
and Esc cancels (`"Never mind."`).  The wield and quiver questions
offer C's `-` entry, which is how a browser unwields (`w`, `-`) or
empties the quiver (`Q`, `-`).

The tiles are NetHack's, so the atlas has to be built once in the
NetHack checkout (`util/tile2bmp` packs `win/share/*.txt`):

```
cd NetHack
(cd sys/unix && sh setup.sh)   # the makefiles + include/config.h
make nhtiles.bmp               # -> dat/nhtiles.bmp
```

That is the NetHack build's own rule: it links `util/tile2bmp` against
the compiled `src/` objects and runs it from `dat/`, where it finds its
input at `../win/share/`.  Without the bitmap the page still loads and
says what is missing.

## Test

```
pip install -r requirements-dev.txt
pytest            # run from the repo root
```

The tests are deterministic: the core takes an injected
`random.Random` (or any object with `randint`/`choice`) on the demo
paths -- and `core.rnd.Rng` on the ones that draw through C's
`rn2`/`rnd` (the level generators); `tests` includes a `SeqRng` helper
for exact roll-by-roll control.

## Type check

```
pip install -r requirements-dev.txt
mypy              # run from the repo root
```

The config is in `mypy.ini` at the repo root: it pins what a bare
`mypy` checks (`core`, `ui`, `tests`, `main.py`, `conftest.py`); no
error code is suppressed and no stricter flag is on — they are listed
in the file, and the strict flags are switched on one at a time as the
error count reaches zero.  The C-table split (`*_defs` / `*_data` /
the API module, and `core/objects_enum.py`'s literal `ObjType` enum)
is what keeps the checkable set honest — see the file's comments.

The C tables -- `core/objects*.py` and `core/monst*.py` -- are split
by role: the declarations (`*_defs.py`: the enums, the constants, the
row types and the row-macro builders), the table data (`*_data.py`)
and the public API (`objects.py` / `monst.py`, which adds the derived
indices and accessors).  That one-way chain (`*_data` -> `*_defs`,
api -> both) is what keeps the C-style integer constants plain and
annotation-free: with the declarations and the table in one module the
two import each other, and a type checker cannot determine the type of
a constant read from a module it is still analysing.

The one member of that family with a module of its own is
`core/objects_enum.py`: the 480-member `ObjType` enum (C:
OBJECTS_ENUM).  It is a literal class body -- one member per line, C
order, `auto()` values -- because that is the only form a type checker
can read the members from (the functional `IntEnum` API keeps the
members run-time-only, so `ObjType.DAGGER` would be an error at every
use site, and no annotation at the use sites can help).

