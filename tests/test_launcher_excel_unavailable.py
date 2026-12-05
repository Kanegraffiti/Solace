import os
import subprocess
import sys
from pathlib import Path


def test_missing_expat_does_not_prevent_cli_use(tmp_path):
    root = Path(__file__).resolve().parents[1]
    source = """
import sys

class BrokenExpat:
    def find_spec(self, fullname, *args):
        if fullname == "pyexpat":
            raise ImportError('cannot locate symbol "XML_GetCurrentLineNumber64"')

sys.meta_path.insert(0, BrokenExpat())
from solace import launcher
assert "openpyxl" not in sys.modules
raise SystemExit(launcher.main([
    "--accept-defaults",
    "-c", "/excel XLOOKUP",
    "-c", "/diary Journal survived the XML failure",
    "-c", "/search survived",
]))
"""
    completed = subprocess.run(
        [sys.executable, "-c", source],
        cwd=root,
        env={**os.environ, "HOME": str(tmp_path), "OPENPYXL_LXML": "False"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "Excel is unavailable" in completed.stdout
    assert "Journal survived" in completed.stdout
