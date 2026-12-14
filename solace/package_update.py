"""Upgrade a PyPI install without touching an unrelated Python environment."""

import json
import os
import shutil
import subprocess
import sys
import sysconfig
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from typing import List, Tuple


class PackageUpdateError(RuntimeError):
    """The install cannot be safely upgraded in place."""


def upgrade_command(name: str) -> Tuple[List[str], dict]:
    """Select the updater for exactly the environment containing this install."""
    env = os.environ.copy()
    prefix = Path(sys.prefix).resolve()
    if prefix == Path(sys.base_prefix).resolve():
        raise PackageUpdateError(
            f"Not in an isolated Python environment. Use your original installer or install with pipx install {name}."
        )

    try:
        package = distribution(name)
    except PackageNotFoundError as exc:
        raise PackageUpdateError("The installed distribution was not found.") from exc

    location = Path(package.locate_file("")).resolve()
    site_packages = {Path(sysconfig.get_path(key)).resolve() for key in ("purelib", "platlib")}
    if location not in site_packages or prefix not in location.parents:
        raise PackageUpdateError("The installed distribution is outside this environment.")
    if package.read_text("direct_url.json") is not None:
        raise PackageUpdateError("This is a local or direct URL install. Update it from its original source.")

    pipx_metadata = prefix / "pipx_metadata.json"
    if pipx_metadata.exists():
        try:
            metadata = json.loads(pipx_metadata.read_text(encoding="utf-8"))
            package_name = metadata["main_package"]["package"]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise PackageUpdateError("The pipx install metadata could not be verified.") from exc
        if package_name != name or prefix.name != name or prefix.parent.name != "venvs":
            raise PackageUpdateError("Use pipx upgrade for the original named or shared environment.")
        pipx = shutil.which("pipx")
        if not pipx:
            raise PackageUpdateError(f"pipx is not on PATH. Restore it and run pipx upgrade {name}.")
        env["PIPX_HOME"] = str(prefix.parent.parent)
        return [pipx, "upgrade", name], env

    # Do not let pip user settings redirect this update to another installation.
    env = {key: value for key, value in env.items() if not key.upper().startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull
    return [sys.executable, "-m", "pip", "install", "--upgrade", "--index-url", "https://pypi.org/simple/", name], env


def update_package(name: str) -> int:
    try:
        command, env = upgrade_command(name)
        return subprocess.run(command, env=env, check=False).returncode
    except (PackageUpdateError, OSError) as exc:
        print(f"Solace update stopped: {exc}", file=sys.stderr)
        return 1
