"""Collect a Solace wheel and binary dependencies for this Python/platform."""
import argparse
import hashlib
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, help="Solace wheel built with python -m build")
    parser.add_argument("destination", type=Path, help="New directory for the portable kit")
    args = parser.parse_args()
    wheel = args.wheel.resolve(strict=True)
    if not wheel.name.startswith("kanegraffiti_solace-") or wheel.suffix != ".whl":
        parser.error("Pass a kanegraffiti_solace wheel.")
    dest = args.destination.resolve()
    if dest.exists():
        parser.error(f"Destination already exists: {dest}")

    wheelhouse = dest / "wheelhouse"
    wheelhouse.mkdir(parents=True)
    subprocess.check_call(
        [sys.executable, "-m", "pip", "download", "--only-binary=:all:", "--dest", str(wheelhouse), str(wheel)]
    )
    root = Path(__file__).resolve().parents[1]
    shutil.copyfile(root / "docs" / "offline-install.md", dest / "START-HERE.md")
    (dest / "TARGET.txt").write_text(
        f"{platform.system()} {platform.machine()} · {sys.implementation.name} {platform.python_version()}\n",
        encoding="utf-8",
    )
    files = [dest / "START-HERE.md", dest / "TARGET.txt", *sorted(wheelhouse.glob("*.whl"))]
    checksums = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(dest).as_posix()}\n" for path in files
    )
    (dest / "SHA256SUMS.txt").write_text(checksums, encoding="ascii")
    print(f"Copy this entire folder: {dest}")


if __name__ == "__main__":
    main()
