import importlib
import sys


def test_launcher_routes_update_without_starting_cli(temp_home, monkeypatch):
    sys.modules.pop("solace.launcher", None)
    launcher = importlib.import_module("solace.launcher")
    result = type(
        "UpdateResult",
        (),
        {
            "changed": False,
            "previous_commit": "same",
            "current_commit": "same",
            "preserved_data": [],
        },
    )()
    monkeypatch.setattr(launcher, "update_solace", lambda _: result)
    monkeypatch.setattr(launcher.core, "main", lambda _: (_ for _ in ()).throw(AssertionError("CLI started")))

    assert launcher.main(["update"]) == 0


def test_launcher_rejects_update_arguments(temp_home):
    sys.modules.pop("solace.launcher", None)
    launcher = importlib.import_module("solace.launcher")

    assert launcher.main(["update", "--force"]) == 2


def test_installed_update_does_not_import_interactive_dependencies(tmp_path):
    import os
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    source = """
import runpy
import sys
from solace import updater

class BlockInteractiveImports:
    def find_spec(self, fullname, *args):
        if fullname == "solace.cli" or fullname.split(".")[0] in { "openpyxl", "pyexpat", "rich", "cryptography"}:
            raise AssertionError(f"Unexpected update dependency: {fullname}")

sys.meta_path.insert(0, BlockInteractiveImports())
updater.update_solace = lambda project: updater.UpdateResult(False, "old", "old", [])
sys.argv = ["solace", "update"]
runpy.run_path("solace/launcher.py", run_name="__main__")
"""
    completed = subprocess.run(
        [sys.executable, "-c", source],
        cwd=root,
        env={**os.environ, "HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "Solace is already up to date" in completed.stdout
