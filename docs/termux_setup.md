# Termux Setup

Install from inside Termux, using its home directory rather than shared
Android storage:

```bash
cd ~
pkg install -y git python
git clone https://github.com/Kanegraffiti/Solace.git
cd Solace
bash install.sh
```

The installer uses Termux's `python-pip` and `python-cryptography` packages.
Do not run `pip install --upgrade pip` to install or repair Solace on Termux.
The core install does not need a voice stack or a local AI model.

For an existing install, run `solace update`. If the checkout updated but the
launcher or dependencies did not finish refreshing, run the following from the
Solace checkout. It preserves the journal and profile while refreshing the
launcher and Python environment.

```bash
bash install.sh --preserve-config
```

To check that the launcher works from another directory without changing your
journal or enabling AI:

```bash
cd ~
solace --accept-defaults -c "/assist status" -c "/excel XLOOKUP"
```

Look for the assistant status and an explanation of XLOOKUP. A missing model
is expected if you have not installed one. For backup and recovery, use
the [journal backup guide](../README.md#backup-and-sync).

## Optional Termux Toolkit connection

Solace automatically detects Termux Toolkit when `ttk help` works in the same
terminal. No toolkit path needs to be added to Solace's configuration.

Inside Solace, check the connection with:

```text
/toolkit status
/toolkit list
```

Use `/toolkit man files move-files` to read a manual or
`/toolkit run move-files --help` to invoke a toolkit command. Solace calls the
public `ttk` interface and does not access toolkit internals directly.
