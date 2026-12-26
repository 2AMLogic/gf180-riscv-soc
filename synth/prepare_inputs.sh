#!/usr/bin/env bash
# Prepare the two generated inputs synth/soc_top.request.json lists under
# build/synth/ (untracked), from the files they derive from:
#
#   boot_rom_const.v    firmware/boot/boot_rom.hex, through
#                       synth/gen_boot_rom.py
#   cve2_top_nogate.v   build/cve2/cve2_top.v without its stamped
#                       cve2_clock_gate module
#
# Both are rewritten on every run, so a synthesis reads the current boot
# image and converted core, never a file left behind by an earlier one
# (issue #230). Each is written beside its target and renamed into place,
# so a run reading these files in the same worktree sees the old file or
# the new one, never a partial write.
#
# synth/regen.sh and layout/timing/synth_variant.sh call this. Needs python3
# and build/cve2/cve2_top.v (scripts/fetch-cve2.sh, scripts/convert-cve2.sh).
# Installs nothing.
set -euo pipefail
cd "$(dirname "$0")/.."

[[ -r build/cve2/cve2_top.v ]] || { echo "prepare_inputs: build/cve2/cve2_top.v is missing" >&2; exit 1; }

mkdir -p build/synth
tmp_boot="$(mktemp build/synth/.boot_rom_const.XXXXXX)"
tmp_nogate=""
trap 'rm -f -- "$tmp_boot" "$tmp_nogate"' EXIT
tmp_nogate="$(mktemp build/synth/.cve2_top_nogate.XXXXXX)"

# The constant ROM replaces the stamped rtl/common/boot_rom.sv, which the
# Yosys front end cannot read ($readmemh, plusargs).
python3 -I synth/gen_boot_rom.py firmware/boot/boot_rom.hex "$tmp_boot"
mv -fT -- "$tmp_boot" build/synth/boot_rom_const.v

# cve2_clock_gate is replaced at synthesis by synth/cve2_clock_gate_icg.v
# (spec/clock-gate-decision.md). sv2v merged the stamped module into
# cve2_top.v, so a copy without it goes to the untracked build tree; the
# stamped sources and build/cve2/cve2_top.v are untouched.
python3 -I - build/cve2/cve2_top.v "$tmp_nogate" <<'PY'
import re, sys
src, dst = sys.argv[1:3]
text = open(src).read()
pat = re.compile(r"^module cve2_clock_gate \(.*?^endmodule[^\n]*\n", re.S | re.M)
text, n = pat.subn("", text)
if n != 1:
    sys.exit(f"prepare_inputs: expected exactly one cve2_clock_gate module in {src}, found {n}")
open(dst, "w").write(text)
PY
mv -fT -- "$tmp_nogate" build/synth/cve2_top_nogate.v
