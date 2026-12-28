#!/usr/bin/env bash
# Build the repo-owned byte/halfword store image from firmware/seam/bytes.S.
#
#   firmware/seam/build.sh           write firmware/seam/bytes.hex
#   firmware/seam/build.sh --check   rebuild and fail if the checked-in hex differs
#
# The entry point to the stamped firmware/build-image.sh, which defines the
# image format and --check. CI simulates the checked-in hex and installs no
# RISC-V compiler. The checked-in hex was built with riscv64-unknown-elf-gcc
# 16.1.0 (the ACT4 toolchain):
#
#   RISCV_PREFIX=riscv64-unknown-elf firmware/seam/build.sh
#
# The hex is generated: never edit it by hand.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
exec "$ROOT/firmware/build-image.sh" "$ROOT/firmware/seam" \
    bytes.S:bytes.hex "$@"
