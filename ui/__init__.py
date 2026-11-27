"""The front-ends: a tty port (``console.py``), a tiled web port
(``web/``), and the two questions both of them ask (``prompts.py``).

``prompts.py`` is imported here rather than left to be picked up as a
side effect of ``console``: it is the module the two ports share, so it
belongs in the package's front door.
"""

from . import prompts  # noqa: F401
from .console import inventory_lines, read_command, render  # noqa: F401
