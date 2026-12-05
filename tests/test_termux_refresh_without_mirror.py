import os
import shutil
import subprocess
from pathlib import Path

import pytest


def _write_executable(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


@pytest.mark.parametrize("fresh", [False, True])
def test_termux_installer_uses_packaged_pip_and_skips_installed_packages(tmp_path, fresh):
    root = Path(__file__).resolve().parents[1]
    project = tmp_path / "Solace"
    (project / "solace").mkdir(parents=True)
    shutil.copy2(root / "install.sh", project / "install.sh")
    (project / "requirements-termux.txt").write_text("", encoding="utf-8")
    (project / "install.py").write_text("# placeholder\n", encoding="utf-8")
    (project / "solace" / "termux_compat.py").write_text("# placeholder\n", encoding="utf-8")
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    trace = tmp_path / "python-calls.txt"
    package_trace = tmp_path / "pkg-called.txt"
    fake_python = fake_bin / "python3"
    _write_executable(
        fake_python,
        """#!/usr/bin/env bash
set -eu
if [[ "$*" == *"install --upgrade pip"* ]]; then
    exit 97
fi
if [ "${1:-}" = "-m" ] && [ "${2:-}" = "venv" ]; then
    printf '%s\\n' "$*" >> "$SOLACE_TEST_TRACE"
    target="${@: -1}"
    mkdir -p "$target/bin"
    cp "$0" "$target/bin/python"
    printf 'include-system-site-packages = true\\n' > "$target/pyvenv.cfg"
    exit 0
fi
if [ "${1:-}" = "-c" ]; then
    case "${2:-}" in
        *version_info*) printf '3.12\\n' ;;
    esac
    exit 0
fi
printf '%s\\n' "$*" >> "$SOLACE_TEST_TRACE"
exit 0
""",
    )
    if not fresh:
        (project / ".venv" / "bin").mkdir(parents=True)
        (project / ".venv" / "pyvenv.cfg").write_text(
            "include-system-site-packages = true\n", encoding="utf-8"
        )
        shutil.copy2(fake_python, project / ".venv" / "bin" / "python")
    _write_executable(fake_bin / "pip3", "#!/usr/bin/env bash\nexit 0\n")
    _write_executable(
        fake_bin / "dpkg-query",
        "#!/usr/bin/env bash\nprintf 'install ok installed'\n",
    )
    _write_executable(
        fake_bin / "pkg",
        "#!/usr/bin/env bash\nprintf 'called' > \"$SOLACE_PKG_TRACE\"\nexit 99\n",
    )

    environment = os.environ.copy()
    environment.update(
        {
            "PATH": f"{fake_bin}:{environment['PATH']}",
            "PYTHON": str(fake_python),
            "TERMUX_VERSION": "test",
            "PREFIX": "/data/data/com.termux/files/usr",
            "SOLACE_TEST_TRACE": str(trace),
            "SOLACE_PKG_TRACE": str(package_trace),
        }
    )
    completed = subprocess.run(
        ["bash", str(project / "install.sh"), "--preserve-config"],
        cwd=project,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert not package_trace.exists()
    assert completed.stdout.count("skipping repository download") == 2
    calls = trace.read_text(encoding="utf-8")
    assert ("-m venv --without-pip --system-site-packages" in calls) is fresh
    assert "pip --disable-pip-version-check install -r" in calls
    assert f"{project / 'install.py'} --skip-deps --preserve-config" in calls
