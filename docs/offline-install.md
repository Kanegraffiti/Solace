# Install Solace from a USB drive or memory card

A complete kit has this guide, `TARGET.txt`, `SHA256SUMS.txt` and a
`wheelhouse` folder. A source ZIP or the Solace wheel on its own is **not**
an offline kit. Use a kit that matches your operating system, CPU and Python
version, as listed in `TARGET.txt`. The destination must already have Python
and pip. Copy the entire folder to the device, then open a terminal in it.
Do not copy an already installed virtual environment between computers.

## Linux or macOS

```sh
python3 -m venv "$HOME/.solace-venv"
"$HOME/.solace-venv/bin/python" -m pip install --no-index --find-links=wheelhouse kanegraffiti-solace
"$HOME/.solace-venv/bin/python" -m solace --version
"$HOME/.solace-venv/bin/python" -m solace
```

## Windows PowerShell

```powershell
py -m venv "$HOME\.solace-venv"
& "$HOME\.solace-venv\Scripts\python.exe" -m pip install --no-index --find-links=wheelhouse kanegraffiti-solace
& "$HOME\.solace-venv\Scripts\python.exe" -m solace --version
& "$HOME\.solace-venv\Scripts\python.exe" -m solace
```

## Android with Termux

A Linux kit does not substitute for a Termux kit. Termux needs its own
compatible Python, pip and native cryptography packages already installed.
Create a virtual environment in the **Termux home**, not on the card:

```sh
python3 -m venv --without-pip --system-site-packages "$HOME/.solace-venv"
"$HOME/.solace-venv/bin/python" -m pip install --no-index --find-links=wheelhouse kanegraffiti-solace
"$HOME/.solace-venv/bin/python" -m solace --version
```

If dependency resolution fails, the kit or native prerequisites don't match
the device. Do not remove `--no-index` on a machine that must stay offline.
Use `python -m solace` with the chosen interpreter to avoid PATH differences.

## Prepare a kit on a connected machine

Build on a machine (or runner) matching the offline destination. From the
Solace source checkout, use a virtual environment and run:

```sh
python -m pip install build
python -m build
python scripts/build-offline-kit.py dist/kanegraffiti_solace-0.1.1-py3-none-any.whl Solace-Offline
python scripts/check-offline-kit.py Solace-Offline
```

Use the actual wheel filename produced by your build if the version differs.
The final command checks the kit in a fresh environment using `--no-index`
and runs basic CLI smoke tests.

The script stops if a dependency has no compatible wheel. On Termux where
native wheels may not be available, provision the matching packages from
Termux separately. No kit includes Python, a model, or anyone's personal
journal. The base kit supports Markdown export; PDF export is a separate
install extra. Keep the checksums from a trusted copy and compare them after moving
the files. Installing does not enable optional sync or local model use.
