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
endif
