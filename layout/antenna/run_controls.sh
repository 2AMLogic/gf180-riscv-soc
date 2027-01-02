#!/usr/bin/env bash
# Build each antenna control and verify fresh results from both antenna checks.
#
#   layout/antenna/run_controls.sh [OUT_DIR]       default build/antenna/controls
set -euo pipefail
cd "$(dirname "$0")/../.."
# shellcheck source=layout/antenna/run_common.sh
source layout/antenna/run_common.sh
out="${1:-build/antenna/controls}"
mkdir -p "$out"
out="$(cd "$out" && pwd -P)"
scratch="$(mktemp -d "$out/.controls.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT

antenna_tools
grade_controls "$scratch"
cp -- "$scratch"/antenna_ctrl_* "$out/"
echo "run_controls: ok"
