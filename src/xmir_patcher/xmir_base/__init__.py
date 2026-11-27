"""Vendored third-party packages: fdt, telnetlib (stdlib module, removed in Python 3.13), ubireader.

Vendored code is kept byte-identical to upstream; `ubireader` uses absolute
self-imports (`from ubireader import settings`), so this directory must be on
sys.path for `import fdt` / `import telnetlib` / `import ubireader` to resolve
to the vendored copies. `import xmir_base` (done by gateway.py and every entry
script) activates this bootstrap.
"""

import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
