# Linux setup

For the packaged CLI, install Python 3.9+ and pipx using your distribution's
supported packages. If pipx is already on your PATH:

```bash
pipx install kanegraffiti-solace
solace --version
solace --accept-defaults -c "/assist status" -c "/excel XLOOKUP"
```

Restart your shell if it cannot see the launcher after adding pipx's bin
directory to PATH. You can instead use an isolated virtual environment and
`python -m solace` as described in [offline installation](offline-install.md).
A PyPI install of the core CLI does not require Git, a microphone or a language
model.

For a source checkout, use the root `bash install.sh`. The older
`bash setup/install.sh` forwards to it. For a development checkout, see the
[developer guide](developer_guide.md). Android users should follow
[the Termux-specific instructions](termux_setup.md) instead of using Linux
distribution packages.
