"""Compatibility entry point for Git checkouts; use the solace command for new installs."""
from solace.launcher import main

if __name__ == "__main__":
    raise SystemExit(main())
