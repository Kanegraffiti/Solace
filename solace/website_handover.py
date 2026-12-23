"""Preview and run Solace's bundled website check after explicit consent."""

from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Sequence

WORKFLOW = Path(__file__).with_name("website_handover_workflow.py").resolve()
OK = "All expected environment settings are present."
MISSING = re.compile(r"Missing environment settings: [A-Za-z_][A-Za-z0-9_]*(?:, [A-Za-z_][A-Za-z0-9_]*)*")
FAILURES = {
    "Set PARSLET_HANDOVER_PROJECT to an existing project folder.": "The project folder is no longer available.",
    "TTK is not installed or not on PATH.": "TTK is not installed or not on PATH.",
    "TTK could not complete the check. Check the project and your TTK version.": (
        "TTK could not check this folder. Check that it has an environment example and that TTK supports JSON mode."
    ),
    "TTK did not return a supported JSON report. Check your TTK version.": (
        "TTK did not return the expected report. This check requires TTK's site-env-check JSON mode."
    ),
}


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="solace check-website",
        description="Preview a local environment settings check and confirm before running it.",
    )
    parser.add_argument("folder", help="Exact website folder")
    args = parser.parse_args(argv)
    try:
        folder = Path(args.folder).expanduser().resolve(strict=True)
        if not folder.is_dir():
            raise ValueError
    except (OSError, RuntimeError, ValueError):
        print("Choose an existing website folder, not a file.", file=sys.stderr)
        return 2

    # Ignore relative PATH entries, including the project or current directory.
    local_paths = [Path(p) for p in os.get_exec_path() if os.path.isabs(p)]
    parslet = next((found for path in local_paths if (found := shutil.which(str(path / "parslet")))), None)
    if not parslet:
        print("Parslet is not installed or not on PATH. Solace did not install anything.", file=sys.stderr)
        return 2
    command = [parslet, "run", str(WORKFLOW), "--offline", "--no-cache"]
    print(f"Website folder: {str(folder)!r}")
    print(f"Command: {shlex.join(command)!r}")
    print("Checks which environment settings are missing with TTK. Does not show their values.", flush=True)
    if not sys.stdin.isatty():
        print("Not run. Open an interactive terminal to confirm.", file=sys.stderr)
        return 2

    try:
        approved = input("Run this check? [y/N] ").strip().casefold() in {"y", "yes"}
    except (EOFError, KeyboardInterrupt):
        approved = False
    if not approved:
        print("Cancelled. No check was run.")
        return 0

    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PATH"] = os.pathsep.join(map(str, local_paths))
    env["PARSLET_HANDOVER_PROJECT"] = str(folder)
    try:
        with TemporaryDirectory(prefix="solace-handover-") as workdir:
            result = subprocess.run(
                command,
                cwd=workdir,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=45,
                check=False,
            )
    except (OSError, subprocess.TimeoutExpired):
        print("Parslet could not complete the check. Verify the local installation and try again.", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nCheck interrupted.", file=sys.stderr)
        return 130

    # Never echo raw child logs or error output. Show only the recipe's report.
    lines = result.stdout.splitlines()
    reports = [line for line in lines if line == OK or line in FAILURES or MISSING.fullmatch(line)]
    if result.returncode or len(reports) != 1:
        print("Parslet did not complete the website check. Verify your Parslet and TTK versions.", file=sys.stderr)
        return 2
    report = reports[0]
    if report in FAILURES:
        print(FAILURES[report], file=sys.stderr)
        return 2
    print(report)
    return 0 if report == OK else 1
