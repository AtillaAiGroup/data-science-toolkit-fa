"""Allow ``python -m data_science_toolkit_fa …`` as an alias for the CLI."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
