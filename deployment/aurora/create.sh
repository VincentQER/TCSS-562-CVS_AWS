#!/usr/bin/env bash
# Thin Git Bash entry point; plan is the default and never contacts AWS.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if (( $# == 0 )); then set -- plan; fi
exec "${PYTHON:-python}" "$SCRIPT_DIR/deploy.py" "$@"
