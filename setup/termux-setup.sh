#!/usr/bin/env bash
# Install the Termux prerequisites before running Solace's main installer.
set -euo pipefail

pkg install -y git python
echo 'From the Solace directory, run: bash install.sh'
