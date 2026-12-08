"""Allow running vtestgen via `python -m vtestgen`."""

import sys

from vtestgen.cli import main

if __name__ == "__main__":
    sys.exit(main())
