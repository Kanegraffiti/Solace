"""Small entry point shared by pip installs and module execution."""
import sys
from importlib.metadata import PackageNotFoundError, version

DISTRIBUTION = "kanegraffiti-solace"


def main() -> int:
    args = sys.argv[1:]
    if args == ["--version"]:
        try:
            print(f"Solace {version(DISTRIBUTION)}")
        except PackageNotFoundError:
            print("Solace (source checkout)")
        return 0
    if args and args[0] == "update":
        if len(args) != 1:
            print("Usage: solace update", file=sys.stderr)
            return 2
        from solace.package_update import update_package

        return update_package(DISTRIBUTION)
    from solace.launcher import main as launch

    return launch(args)
