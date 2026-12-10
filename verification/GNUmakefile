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
	@echo "the boot and the soc-gpio and soc-timer benches read the behavioural D-SRAM (u_fabric.u_dsram.mem) through tests/lib/soc_top_bench.py; the gf180 seam has none, so run them with SRAM_MODEL=behavioural" >&2; exit 1
endif

.PHONY: seam
seam:
	$(MAKE) --no-print-directory -C $(HERE) SRAM_MODEL=seam xbar-1rw periph-decode soc-banner soc-echo soc-negative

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
# `override`, so that a value given on the command line is made absolute as
# well. The runs change directory to resolve the paths in the request: a
# relative output or report path would land in the request's directory, and
# the stamped top reads its boot ROM image relative to klt's output directory,
# so ARCHTEST_SIM has to stay exactly this deep inside the repository.
override KLT_BIN := $(if $(findstring /,$(KLT)),$(abspath $(KLT)),$(KLT))
override ARCHTEST_SIM := $(if $(filter /%,$(ARCHTEST_SIM)),,$(HERE)/)$(ARCHTEST_SIM)
override ARCHTEST_REPORT := $(abspath $(ARCHTEST_REPORT))
ARCHTEST_DIR := $(HERE)/tests/archtest
ARCHTEST_REQUEST := $(ARCHTEST_SIM).request.json
ARCHTEST_NEGATIVE := $(ARCHTEST_SIM)-negative

ifneq ($(words $(subst /, ,$(patsubst $(REPO)/%,%,$(ARCHTEST_SIM)))),3)
$(error ARCHTEST_SIM must be three directories below the repository root: the stamped top reads its boot ROM image relative to klt's output directory)
endif

.PHONY: archtest archtest-build archtest-negative
archtest-build:
	@mkdir -p "$(ARCHTEST_SIM)"
	KLT="$(KLT_BIN)" "$(REPO)/scripts/build-archtest.sh"
	python3 -I "$(HERE)/tools/archtest_request.py" "$(ARCHTEST_DIR)/fv_request.json" > "$(ARCHTEST_REQUEST)"

archtest: archtest-build
ifneq ($(ARCHTEST_REPORT),)
	@cd $(ARCHTEST_DIR) && "$(KLT_BIN)" functional-verification - -o $(ARCHTEST_SIM) --format json \
	    < $(ARCHTEST_REQUEST) > $(ARCHTEST_REPORT) && echo "report: $(ARCHTEST_REPORT)"
else
	@cd $(ARCHTEST_DIR) && "$(KLT_BIN)" functional-verification - -o $(ARCHTEST_SIM) --format $(ARCHTEST_FORMAT) \
	    < $(ARCHTEST_REQUEST)
endif

# The self-check must be able to fail: with one reference result of I-add-00
# corrupted (ARCHTEST_PERTURB, read by the stamped bench), that test alone is
# run and has to fail with ACT4's fail code. The check is local
# (tools/check_archtest_negative.py), so a setup error cannot stand in for it.
archtest-negative: archtest-build
	@rm -rf $(ARCHTEST_NEGATIVE)
	python3 -I "$(HERE)/tools/archtest_request.py" "$(ARCHTEST_DIR)/fv_request.json" --testcase rv32i/I/I-add-00 \
	    > $(ARCHTEST_NEGATIVE).request.json
	python3 -I "$(HERE)/tools/check_archtest_negative.py" "$(KLT_BIN)" $(ARCHTEST_DIR) $(ARCHTEST_NEGATIVE)
endif
