"""``ui.web.prompts`` is ``ui.prompts`` -- the bridge, not the module.

The questions left this package when the console started asking them
too (CHANGES.md, "Wave 11"): they are pure (core in, data out) and both
front-ends ask them, so they live in ``ui/prompts.py`` -- and they had
to, because ``ui.web`` imports the console, so a console importing
``ui.web.prompts`` would have closed an import cycle.

This module keeps the old name working (``from ui.web import prompts``,
``ui.web.prompts.ask``).  New code should import ``ui.prompts``.
"""

from ..prompts import *  # noqa: F401,F403
