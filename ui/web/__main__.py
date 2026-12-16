"""``python -m ui.web`` -- run the tiled window port's server.

All the logic lives in ``server.py``; this module only gives the
package the entry point ``-m`` looks for, so the flags (``--mklev``,
``--cavern``, ``--depth N``, ``--port N``, ``--tiles PATH``) are
parsed exactly where the rest of the port documents them.
"""

import sys

from .server import main

if __name__ == "__main__":
    main(sys.argv[1:])
