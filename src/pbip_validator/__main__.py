"""CLI entry point for python -m pbip_validator."""

import sys

from pbip_validator.validator import main

if __name__ == "__main__":
    sys.exit(main())
