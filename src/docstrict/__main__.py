"""Run the launcher when the package is started directly.

..  code-block:: shell

    $ python -m docstrict
    $ python ./src/docstrict
"""

import sys
from pathlib import Path

# Make `python ./src/docstrict` work like `python -m docstrict`.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Import only after `sys.path` is set.
from docstrict.launcher import launch

if __name__ == "__main__":
    sys.exit(launch())
