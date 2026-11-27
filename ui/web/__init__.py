"""The web front-end: a tiled window port over a throwaway HTTP server.

``python -m ui.web`` starts it; ``ui/web/server.py`` is the whole
implementation and the module docstring there is the manual (the
routes, the atlas build, what the client is sent).

The three pieces of the port:

    ground truth    core/display.py decides *what* is at a square --
                    ``Tile.glyph``, the hero's memory of the level
    window port     this package: ``tiles.py`` turns a glyph into an
                    atlas index (C: ``glyphmap[].tileidx``), and
                    ``game.js`` blits it onto an HTML5 canvas
    input           ``../prompts.py`` is the two questions C asks before
                    a command can run (``getobj()`` for the object,
                    ``getdir()`` for the direction) -- shared with the
                    console, which reads a typed line where the page
                    answers with two POSTs

Nothing in ``core/`` knows this exists.  ``ui/console.py`` and this
package share the display layer, the inventory formatters, the command
set and ``ui/prompts.py``'s questions; the rest of their keymaps is
their own (a browser has no Enter between keys, a terminal has no
buttons).
"""

from .. import prompts  # noqa: F401
from . import tile_data, tiles  # noqa: F401
from .server import Game, main, serve  # noqa: F401

__all__ = ["Game", "main", "prompts", "serve", "tile_data", "tiles"]
