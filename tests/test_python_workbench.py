import os
import subprocess
import sys
from pathlib import Path

import pytest

from solace.logic.python_workbench import MAX_SOURCE_BYTES, complete_source, debug_source, read_source


def test_debug_reports_line_and_does_not_run_source():
    assert "Line 1" in debug_source("def invalid(\n").explanation
    assert "mutable default" in debug_source("def f(items=[]):\n    return items\n").explanation
    assert "Runtime behaviour was not tested" in debug_source("raise RuntimeError('must not run')").explanation


def test_complete_suggests_a_small_body_and_declines_other_code():
    complete = complete_source("def normalise_status(value):\n    pass\n")
    assert complete.code == "return value.strip().casefold()"
    assert "line 2" in complete.explanation
    assert not complete_source("def other(value):\n    pass\n").code
    assert not complete_source("def normalise_status(value):\n    return value\n").code


def test_read_size_limit(tmp_path):
    source = tmp_path / "big.py"
    source.write_bytes(b"#" * (MAX_SOURCE_BYTES + 1))
    with pytest.raises(ValueError, match="32 KiB"):
        read_source(source)


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("/assist python generate argparse", "ArgumentParser"),
        ('/assist python complete "sample file.py"', "strip().casefold()"),
        ('/code python debug "sample file.py"', "Runtime behaviour was not tested"),
    ],
)
def test_workbench_cli_does_not_change_source(tmp_path, command, expected):
    script = tmp_path / "sample file.py"
    original = "def normalise_status(value):\n    pass\n"
    script.write_text(original, encoding="utf-8")
    env = dict(os.environ, HOME=str(tmp_path), PYTHONPATH=str(Path(__file__).resolve().parents[1]))
    result = subprocess.run(
        [sys.executable, "-m", "solace", "--accept-defaults", "-c", command],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    visible = " ".join(result.stdout.replace("│", " ").split())
    assert expected in visible
    assert script.read_text(encoding="utf-8") == original
