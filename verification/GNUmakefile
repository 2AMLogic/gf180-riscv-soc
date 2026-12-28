HERE := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))

.NOTPARALLEL:

ifneq ($(filter soc-negative,$(MAKECMDGOALS)),)
# Handle the negative control locally without loading its stamped recipe.
# Forward any other requested goals through the normal runner.
other_goals := $(filter-out soc-negative,$(MAKECMDGOALS))
.PHONY: soc-negative $(other_goals)
export SOC_NEGATIVE_MAKE := $(MAKE)
soc-negative:
	@python3 -I "$(HERE)/tools/check_soc_negative.py"
ifneq ($(other_goals),)
$(other_goals):
	$(MAKE) --no-print-directory $@
endif
else
REPO := $(abspath $(HERE)/..)
include $(HERE)/Makefile

SRAM_MODEL ?= behavioural
MACRO_MODEL ?= $(REPO)/build/sram-model/sram_256x32.v

RTL := $(REPO)/rtl/common
SRAM_BEHAVIOURAL := $(HERE)/models/soc_sram_i_behavioural.sv
SRAM_SEAM := $(REPO)/rtl/soc_sram_i.sv $(REPO)/rtl/soc_sram_d.sv $(MACRO_MODEL)

ifeq ($(SRAM_MODEL),behavioural)
SRAM := $(SRAM_BEHAVIOURAL)
else ifeq ($(SRAM_MODEL),seam)
SRAM := $(SRAM_SEAM)
else
$(error SRAM_MODEL must be behavioural or seam, not '$(SRAM_MODEL)')
endif

FABRIC_SRC := $(RTL)/obi_xbar.sv $(RTL)/boot_rom.sv $(SRAM) $(RTL)/uart.sv \
              $(RTL)/gpio.sv $(RTL)/timer.sv $(RTL)/soc_fabric.sv
SOC_SRC := $(FABRIC_SRC) $(RTL)/rst_sync.sv $(CVE2_V) $(RTL)/soc_top.sv

FABRIC_ARGS := -Psoc_fabric.ISRAM_1RW=1 -Psoc_fabric.ISRAM_AW=10 -Psoc_fabric.DSRAM_AW=10
SOC_ARGS := -Psoc_top.ISRAM_1RW=1 -Psoc_top.ISRAM_AW=10 -Psoc_top.DSRAM_AW=10

SOC_LEAVES := $(addprefix soc-,$(SOC_TESTS))
FABRIC_LEAVES := xbar-fabric xbar-1rw periph-decode boot boot-1rw $(SOC_LEAVES)
SIM_LEAVES := $(FABRIC_LEAVES) xbar-rst $(addprefix periph-,$(PERIPH_TESTS)) soc-gate
PEEK_LEAVES := boot boot-1rw soc-gpio soc-timer
SEAM_LEAVES := $(filter-out $(PEEK_LEAVES),$(FABRIC_LEAVES))

.PHONY: fresh
fresh:
	@rm -f $(wildcard $(HERE)/sim_build/*/sim.vvp)
$(SIM_LEAVES): fresh

xbar-fabric periph-decode: export COMPILE_ARGS = $(FABRIC_ARGS)
boot boot-1rw $(SOC_LEAVES): export COMPILE_ARGS = $(SOC_ARGS)
xbar-fabric: export FABRIC_ISRAM_1RW = 1
xbar-fabric: export FABRIC_SRAM_AW = 10

.PHONY: sram-model
sram-model:
	@"$(REPO)/scripts/fetch-sram-model.sh" --check

ifeq ($(SRAM_MODEL),seam)
$(SEAM_LEAVES): | sram-model
soc-banner soc-echo: export SOC_GATE = 1
.PHONY: needs-behavioural-sram
$(PEEK_LEAVES): needs-behavioural-sram
needs-behavioural-sram:
	@echo "the boot and the soc-gpio and soc-timer benches read the behavioural D-SRAM (u_fabric.u_dsram.mem) through tests/lib/soc_top_bench.py; the gf180 seam has none, so run them with SRAM_MODEL=behavioural, or run their tests on the seam with seam-fw-boot, seam-fw-gpio and seam-fw-timer" >&2; exit 1
endif

.PHONY: seam
seam:
	$(MAKE) --no-print-directory -C $(HERE) SRAM_MODEL=seam xbar-1rw periph-decode soc-banner soc-echo soc-negative seam-fw seam-fw-negative

# Firmware that reads and writes D-SRAM, run through the core over each SRAM
# model in SEAM_FW_MODELS (tests/soc_seam_gf180): the stamped boot, GPIO and
# timer tests with their D-SRAM peek pointed at the macro arrays, and the
# repo-owned byte/halfword store image. Each run writes its result block, and
# with both models the two files have to be equal. These targets name their own
# sources, so SRAM_MODEL does not change them. SEAM_RTL is where the two gf180
# wrappers are read from; the negative control points it at a faulted copy.
SEAM_RTL ?= $(REPO)/rtl
SEAM_FW_MODELS ?= behavioural seam
SEAM_FW_BUILD ?= $(HERE)/sim_build/seam_fw
SEAM_FW_TESTS := boot gpio timer bytes
SEAM_FW_LEAVES := $(addprefix seam-fw-,$(SEAM_FW_TESTS))
SEAM_FW_SRAM_behavioural = $(SRAM_BEHAVIOURAL)
SEAM_FW_SRAM_seam = $(SEAM_RTL)/soc_sram_i.sv $(SEAM_RTL)/soc_sram_d.sv $(MACRO_MODEL)
SEAM_FW_HEX_boot := $(REPO)/firmware/boot/boot_rom.hex
SEAM_FW_HEX_gpio := $(REPO)/firmware/soc/gpio.hex
SEAM_FW_HEX_timer := $(REPO)/firmware/soc/timer.hex
SEAM_FW_HEX_bytes := $(REPO)/firmware/seam/bytes.hex

# $(1): firmware name, $(2): SRAM model. The blank line ends the recipe line.
define seam_fw_run
@rm -f "$(SEAM_FW_BUILD)_$(1)_$(2)/result-block.txt"
+SEAM_FW_MODEL=$(2) SEAM_FW_DUMP="$(SEAM_FW_BUILD)_$(1)_$(2)/result-block.txt" SOC_GATE= SOC_PERTURB= \
$(MAKE) -f $(HERE)/cocotb.mk \
    TESTDIR=$(HERE)/tests/soc_seam_gf180 TOPLEVEL=soc_top MODULE=test_seam_$(1) \
    VERILOG_SOURCES="$(RTL)/obi_xbar.sv $(RTL)/boot_rom.sv $(SEAM_FW_SRAM_$(2)) $(RTL)/uart.sv $(RTL)/gpio.sv $(RTL)/timer.sv $(RTL)/soc_fabric.sv $(RTL)/rst_sync.sv $(CVE2_V) $(RTL)/soc_top.sv" \
    PLUSARGS=+rom_hex=$(SEAM_FW_HEX_$(1)) \
    SIM_BUILD="$(SEAM_FW_BUILD)_$(1)_$(2)" \
    COCOTB_RESULTS_FILE="$(SEAM_FW_BUILD)_$(1)_$(2)/results.xml"

endef

.PHONY: seam-fw seam-fw-negative $(SEAM_FW_LEAVES)
seam-fw: $(SEAM_FW_LEAVES)

$(SEAM_FW_LEAVES): export COMPILE_ARGS = $(SOC_ARGS)
$(SEAM_FW_LEAVES): fresh | sram-model
$(SEAM_FW_LEAVES): seam-fw-%:
	$(CHECK_COCOTB)
	$(CHECK_CVE2)
	$(foreach model,$(SEAM_FW_MODELS),$(call seam_fw_run,$*,$(model)))
	$(if $(word 2,$(SEAM_FW_MODELS)),cmp "$(SEAM_FW_BUILD)_$*_behavioural/result-block.txt" "$(SEAM_FW_BUILD)_$*_seam/result-block.txt")

# The lane check must be able to fail: with one write-mask bit of the D-SRAM
# wrapper stuck on in a scratch copy (tools/check_seam_negative.py), the byte
# store test has to fail at its named assertion.
seam-fw-negative: seam-fw-bytes
	@SEAM_NEGATIVE_MAKE="$(MAKE)" "$(PYTHON_BIN)" -I "$(HERE)/tools/check_seam_negative.py"

# Zero-delay gate-level boot run: synth/soc_top_synth.v with the pinned
# gf180mcu_fd_sc_mcu7t5v0 Verilog cell models (FUNCTIONAL: no specify blocks,
# no delay, no SDF) and the pinned macro model, through the repo-owned bench
# tests/soc_gate_gf180. tools/check_gate_inputs.py refuses a netlist, PDK or
# macro model that is not the pinned one, naming the reason, and writes the
# hashes it checked beside the results. The checks and the compile read the
# same paths: GATE_CELL_MODELS is the one list of cell model files for both. PDK_ROOT is read as scripts/setup-env.sh reads it.
PDK_ROOT ?= $(HOME)/.ciel
GF180_VERILOG := $(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/verilog
GATE_PRIMITIVES := $(GF180_VERILOG)/primitives.v
GATE_LIBRARY := $(GF180_VERILOG)/gf180mcu_fd_sc_mcu7t5v0.v
GATE_CELL_MODELS := $(GATE_PRIMITIVES) $(GATE_LIBRARY)
GATE_NETLIST ?= $(REPO)/synth/soc_top_synth.v
GATE_SIM_BUILD ?= $(HERE)/sim_build/soc_gate_gf180

.PHONY: soc-gate-gf180 _soc-gate-gf180-faulted soc-gate-gf180-negative
# Force Icarus to rebuild even when older sources are selected in the same directory.
# Only the negative control's child run substitutes the planted copy's digest.
# The clean target always lets check_gate_inputs.py read the inventory pin.
soc-gate-gf180 _soc-gate-gf180-faulted:
ifneq ($(strip $(COCOTB_TEST_FILTER) $(COCOTB_TESTCASE) $(TESTCASE)),)
	$(error Unset COCOTB_TEST_FILTER, COCOTB_TESTCASE and TESTCASE to run all gate boot tests)
endif
	$(CHECK_COCOTB)
	@"$(PYTHON_BIN)" -I "$(HERE)/tools/check_gate_inputs.py" \
	    --netlist "$(GATE_NETLIST)" $(foreach model,$(GATE_CELL_MODELS),--cell-model "$(model)") \
	    --macro-model "$(MACRO_MODEL)" \
	    $(if $(filter _soc-gate-gf180-faulted,$@),--netlist-sha256 "$(GATE_NETLIST_SHA256)") \
	    --json "$(GATE_SIM_BUILD)/inputs.json"
	@tool="$${ICARUS_BIN_DIR:+$$ICARUS_BIN_DIR/}iverilog"; \
	    compiler=$$(command -v "$$tool") && test -f "$$compiler" && test -x "$$compiler" || { \
	        echo "gate boot requires an executable $$tool" >&2; exit 1; \
	    }
	SOC_GATE=1 $(MAKE) -B -f $(HERE)/cocotb.mk \
	    TESTDIR=$(HERE)/tests/soc_gate_gf180 TOPLEVEL=soc_top MODULE=test_boot_gate \
	    VERILOG_SOURCES="$(GATE_NETLIST) $(GATE_CELL_MODELS) $(MACRO_MODEL)" \
	    COMPILE_ARGS="-DFUNCTIONAL" \
	    SIM=icarus TOPLEVEL_LANG=verilog VHDL_SOURCES= SIM_BUILD="$(GATE_SIM_BUILD)" \
	    COCOTB_RESULTS_FILE="$(GATE_SIM_BUILD)/results.xml"

# The fault check must be able to fail: with one cell of the netlist changed
# in a scratch copy (tools/check_gate_negative.py), the same bench has to fail
# at a named assertion. The check is local, so a hash rejection, a missing
# tool or a compile error cannot stand in for that failure.
soc-gate-gf180-negative: soc-gate-gf180
	@SOC_GATE_NEGATIVE_MAKE="$(MAKE)" "$(PYTHON_BIN)" -I "$(HERE)/tools/check_gate_negative.py"

# ACT4 architecture tests (riscv-arch-test at the pin in reuse.lock.json).
# The origin's archtest targets are not in the stamped Makefile, which is
# pinned before they landed; its Makefile at the ACT4 commits also drops
# xbar-1rw and boot-1rw, so it is not re-stamped. The layer defines the three
# targets after the origin's recipes, with the one difference this repo needs:
# the stamped request names the origin's flat rtl/, so tools/archtest_request.py
# re-points it at rtl/common/ and the behavioural SRAM wrapper and feeds it to
# klt on stdin, read from the request's own directory. The run goes through klt
# rather than cocotb.mk because its report is the evidence (ARCHTEST_FORMAT,
# text or json; ARCHTEST_REPORT names a file for the JSON report). On a test
# failure klt exits 3 and GNU make exits 2.
# The stamped top names its boot ROM image relative to klt's output directory,
# so ARCHTEST_SIM has to stay exactly this deep inside the repository.
KLT ?= klt
ARCHTEST_SIM ?= $(HERE)/sim_build/archtest
ARCHTEST_FORMAT ?= text
ARCHTEST_REPORT ?=

ifneq ($(filter archtest archtest-build archtest-negative,$(MAKECMDGOALS)),)
ifneq ($(SRAM_MODEL),behavioural)
$(error ACT4 requires SRAM_MODEL=behavioural for its testbench RAM)
endif
ifneq ($(filter archtest,$(MAKECMDGOALS)),)
archtest_selection := $(foreach var,COCOTB_TEST_FILTER COCOTB_TESTCASE ARCHTEST_MANIFEST,$(if $($(var)),$(var)))
ifneq ($(strip $(archtest_selection)),)
$(error Unset $(strip $(archtest_selection)) to run the complete ACT4 selection)
endif
endif

# Resolve paths before mkdir, the image build or any shell redirection, even
# for make -n. Relative options are relative to the invoking Make directory.
shquote = '$(subst ','"'"',$(1))'
override export KLT_BIN := $(if $(findstring /,$(KLT)),$(abspath $(KLT)),$(KLT))
ifneq ($(ARCHTEST_REPORT),)
override export ARCHTEST_REPORT := $(if $(filter /%,$(ARCHTEST_REPORT)),,$(CURDIR)/)$(ARCHTEST_REPORT)
endif
override export ARCHTEST_SIM := $(shell python3 -I "$(HERE)/tools/archtest_paths.py" $(call shquote,$(ARCHTEST_SIM)) \
    $(if $(filter archtest-negative,$(MAKECMDGOALS)),--negative) \
    $(if $(and $(filter archtest,$(MAKECMDGOALS)),$(ARCHTEST_REPORT)),--report $(call shquote,$(ARCHTEST_REPORT))))
ifeq ($(ARCHTEST_SIM),)
$(error Could not validate the ACT4 output paths)
endif
override ARCHTEST_DIR := $(HERE)/tests/archtest
override export ARCHTEST_REQUEST := $(ARCHTEST_SIM).request.json
override export ARCHTEST_NEGATIVE := $(ARCHTEST_SIM)-negative
# The stamped converter changes directories before invoking sv2v.
cve2_build := $(or $(CVE2_BUILD),$(REPO)/build/cve2)
override export CVE2_BUILD := $(if $(filter /%,$(cve2_build)),,$(CURDIR)/)$(cve2_build)
override export CVE2_OUT := $(or $(CVE2_OUT),$(CVE2_BUILD)/upstream)
ifneq ($(findstring /,$(SV2V)),)
override export SV2V := $(if $(filter /%,$(SV2V)),,$(CURDIR)/)$(SV2V)
endif
export RTL ARCHTEST_FORMAT

.PHONY: archtest archtest-build archtest-negative
archtest-build:
	@mkdir -p "$$ARCHTEST_SIM"
	KLT="$$KLT_BIN" "$(REPO)/scripts/build-archtest.sh"
	python3 -I "$(HERE)/tools/archtest_request.py" "$(ARCHTEST_DIR)/fv_request.json" \
	    --rtl "$$RTL" --cve2 "$$CVE2_BUILD/cve2_top.v" > "$$ARCHTEST_REQUEST"

archtest: archtest-build
ifneq ($(ARCHTEST_REPORT),)
	@cd "$(ARCHTEST_DIR)" && "$$KLT_BIN" functional-verification - -o "$$ARCHTEST_SIM" --format json \
	    < "$$ARCHTEST_REQUEST" > "$$ARCHTEST_REPORT" && echo "report: $$ARCHTEST_REPORT"
else
	@cd "$(ARCHTEST_DIR)" && "$$KLT_BIN" functional-verification - -o "$$ARCHTEST_SIM" --format "$$ARCHTEST_FORMAT" \
	    < "$$ARCHTEST_REQUEST"
endif

# The self-check must be able to fail: with one reference result of I-add-00
# corrupted (ARCHTEST_PERTURB, read by the stamped bench), that test alone is
# run and has to fail with ACT4's fail code. The check is local
# (tools/check_archtest_negative.py), so a setup error cannot stand in for it.
archtest-negative: archtest-build
	python3 -I "$(HERE)/tools/archtest_request.py" "$(ARCHTEST_DIR)/fv_request.json" \
	    --rtl "$$RTL" --cve2 "$$CVE2_BUILD/cve2_top.v" --testcase rv32i/I/I-add-00 \
	    > "$$ARCHTEST_NEGATIVE.request.json"
	python3 -I "$(HERE)/tools/check_archtest_negative.py" "$$KLT_BIN" "$(ARCHTEST_DIR)" "$$ARCHTEST_NEGATIVE"
endif
endif
