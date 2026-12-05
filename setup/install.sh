#!/usr/bin/env bash
# Compatibility entry point; use the maintained installer in the repo root.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec bash "$ROOT_DIR/install.sh" "$@"
