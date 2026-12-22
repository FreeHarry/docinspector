"""Run the launcher when the package is started directly.

..  code-block:: shell

    $ python -m docinspector
    $ python ./src/docinspector
"""

import sys
from pathlib import Path

# Make `python ./src/docinspector` work like `python -m docinspector`.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Import only after `sys.path` is set.
from docinspector.launcher import launch

if __name__ == "__main__":
    sys.exit(launch())
