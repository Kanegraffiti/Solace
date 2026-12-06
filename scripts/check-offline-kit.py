"""Check an offline kit from a fresh environment, outside the checkout."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> None:
    wheelhouse = (Path(sys.argv[1]) / "wheelhouse").resolve()
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        env = {
            **os.environ,
            "HOME": tmp,
            "USERPROFILE": tmp,
            "PYTHONUTF8": "1",
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        }
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONHOME", None)
        venv = home / "venv"
        subprocess.check_call([sys.executable, "-m", "venv", str(venv)], cwd=home, env=env)
        bin_dir = venv / ("Scripts" if os.name == "nt" else "bin")
        suffix = ".exe" if os.name == "nt" else ""
        interpreter = bin_dir / f"python{suffix}"
        solace = bin_dir / f"solace{suffix}"
        subprocess.check_call(
            [str(interpreter), "-m", "pip", "install", "--no-index", "--find-links", str(wheelhouse),
             "kanegraffiti-solace"],
            cwd=home,
            env=env,
        )
        subprocess.check_call([str(solace), "--version"], cwd=home, env=env)
        output = subprocess.check_output(
            [str(solace), "--accept-defaults", "-c", "/diary Synthetic offline smoke",
             "-c", "/search synthetic", "-c", "/excel XLOOKUP", "-c", "/explain bash ls | grep txt"],
            cwd=home,
            env=env,
            encoding="utf-8",
        )
        for expected in ("Synthetic offline smoke", "XLOOKUP", "grep"):
            if expected not in output:
                raise SystemExit(f"Offline smoke did not find {expected!r}:\n{output}")


if __name__ == "__main__":
    main()
