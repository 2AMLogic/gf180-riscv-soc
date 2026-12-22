"""Zero-delay gate-level boot test for synth/soc_top_synth.v (issue #203).

The DUT is the committed netlist: the core, the fabric and the boot ROM as
`gf180mcu_fd_sc_mcu7t5v0` cells, the core clock through one `icgtp_2` cell
(synth/cve2_clock_gate_icg.v), the boot ROM as the generated constant module,
and eight `sram_256x32` macro instances (the pinned functional model). The
cell models are compiled FUNCTIONAL, with no delay and no SDF: this is the
function of the mapped netlist, not its timing, and nothing here is measured.

The firmware is firmware/boot/boot_rom.hex, baked into the netlist's
`boot_rom`. It writes its result block into the first words of D-SRAM, and
the netlist's D-SRAM is four macro instances, so the bench reads and preloads
the block through the first one, `u_fabric.u_dsram.u_array.g_macro[0].u_macro`
(the upper two bits of the 10-bit word address select the macro; the block at
0x2000_0000 is in bank 0). The checks are the result-block checks of
verification/tests/boot/test_boot.py on RTL: the signature, two load-access
faults with the expected mcause, the mtvec readback, the resume word and the
boot count, including a reset in the middle of a run. Every word read must be
defined: an X or Z fails the run. Every wait is bounded by a cycle timeout.

The clock gate is watched at its pins. `E` is the core's `clock_en`
(`fetch_enable_q & (core_busy_q | ...)`), which the core's reset clears at
once; the cell's latch follows `E | TE` while `clk_i` is low and `Q = clk_i &
latch` is the core clock. The firmware has no `wfi`, so the controller never
sleeps the core: what the run shows of the cell is the core clock held off
around every reset and released afterwards, not a sleep and an interrupt wake.

`Gate` is `soc_top_bench.SocTop` (verification/tests/lib/soc_top_bench.py) --
the clock and the reset sequence, stated once there -- over the netlist, with
the macro-array peek and the clock-gate watch, which are this testbench's own.
"""
import cocotb
from cocotb.triggers import FallingEdge, ValueChange

from soc_top_bench import RESET_CYCLES, SocTop

SIG, RESUME = 0x600DC0DE, 0xD00DFEED
MTVEC = 0x0000_0001  # boot_addr_i = 0, vectored: {boot_addr[31:8], 6'b0, 2'b01}
LOAD_ACCESS_FAULT = 5
TIMEOUT = 3000  # cycles; the whole run takes well under 200

OFF = dict(sig=0, mtvec=1, traps=2, mcause=3, mepc=4, mtval=5, resume=6, boots=7)

#: The bank-0 D-SRAM macro. The netlist names the instance `\g_macro[0].u_macro`
#: (an escaped identifier); cocotb reports it without the backslash.
BANK0 = "g_macro[0].u_macro"


def fail(name, detail):
    raise AssertionError(f"gate-boot: {name}: {detail}")


def check(word, expected, name):
    if word != expected:
        fail("result", f"{name} reads {word:#x}, expected {expected:#x}")


def child(parent, name):
    """Child object `name` of `parent`, found by walking the hierarchy. The
    netlist's escaped instance names (`\\g_macro[0].u_macro`) cannot be looked
    up by name: getattr reads `[0]` as an index, and a name lookup through the
    instance finds none of its children. Walking discovers them."""
    for c in parent:
        if c._name == name:
            return c
    fail("hierarchy", f"{parent._path} has no child named {name}")


def bit(signal):
    """`signal` as 0 or 1, or "x" when it is not a defined bit."""
    try:
        return int(signal.value)
    except ValueError:
        return "x"


class Gate(SocTop):
    """`SocTop` over the netlist: the result block through the bank-0 macro,
    and the `icgtp_2` cell the core clock goes through."""

    def __init__(self, dut):
        super().__init__(dut, words=OFF)  # SOC_GATE=1: no u_dsram.mem peek
        self.mem = child(child(dut.u_fabric.u_dsram.u_array, BANK0), "mem")
        self.icg = dut.u_core.core_clock_gate_i.u_icg
        self.clk_edges = 0  # rising edges of clk_i
        self.q_edges = 0  # rising edges of the cell's Q, the core clock
        self.samples = []  # (E, TE, core_sleep_o) at every falling edge of clk_i

    def word(self, i):
        """D-SRAM word `i` through the macro; an X or Z in it fails the run."""
        index = self.words.get(i, i)
        value = self.mem[index].value
        if not value.is_resolvable:
            fail("xz", f"D-SRAM word {i} (index {index}) reads {value}, not a defined word")
        return int(value)

    def preload(self):
        """Zero the result block in the macro, so a value left by an earlier
        run cannot pass for one the firmware wrote this time. The macro has no
        reset: the boot count survives a DUT reset, so this runs once per test."""
        for i in OFF.values():
            self.mem[i].value = 0

    async def wait_word(self, i, value, timeout):
        """Wait for D-SRAM word `i` to read `value`; fail after `timeout` cycles."""
        index = self.words.get(i, i)
        for _ in range(timeout):
            await FallingEdge(self.dut.clk_i)
            if self.word(i) == value:
                return
        fail("wait", f"D-SRAM word {i} (index {index}) never became {value:#x} in {timeout} cycles; "
                     f"last {self.word(i):#x}")

    async def wait_boots(self, count, timeout):
        """Wait for the boot count to read `count`; fail after `timeout` cycles."""
        for _ in range(timeout):
            await FallingEdge(self.dut.clk_i)
            if self.word("boots") == count:
                return
        fail("wait", f"boot count never became {count} in {timeout} cycles; last {self.word('boots')}")

    def start(self):
        """Zero the result block, start the clock, and watch the clock-gate cell."""
        self.preload()
        self.start_clock()
        cocotb.start_soon(self._count_core_clock())
        cocotb.start_soon(self._sample_gate())

    async def _count_core_clock(self):
        """Count the 0 -> 1 transitions of the cell's Q. ValueChange rather
        than RisingEdge, which also fires on an X -> 1 transition."""
        last = bit(self.icg.Q)
        while True:
            await ValueChange(self.icg.Q)
            now = bit(self.icg.Q)
            if (last, now) == (0, 1):
                self.q_edges += 1
            last = now

    async def _sample_gate(self):
        """Sample E, TE and core_sleep_o at every falling edge of clk_i, when
        the cell's latch is transparent and its inputs have settled."""
        while True:
            await FallingEdge(self.dut.clk_i)
            self.clk_edges += 1
            self.samples.append((bit(self.icg.E), bit(self.icg.TE), bit(self.dut.core_sleep_o)))

    def gated(self):
        """clk_i cycles so far in which the cell's Q did not rise: the cycles
        the core clock was stopped."""
        return self.clk_edges - self.q_edges

    async def core_clock_edge(self, timeout):
        """Wait for the next rising edge of the core clock; return how many
        clk_i cycles passed stopped before it."""
        clk, q = self.clk_edges, self.q_edges
        for _ in range(timeout):
            await FallingEdge(self.dut.clk_i)
            if self.q_edges > q:
                return (self.clk_edges - clk) - (self.q_edges - q)
        fail("gate", f"the core clock did not restart within {timeout} clk_i cycles")

    def results(self, name):
        """The result block, after the resume word: the RTL boot test's checks."""
        check(self.word("sig"), SIG, "signature")
        check(self.word("mtvec"), MTVEC, "mtvec readback")
        check(self.word("traps"), 2, "trap count")
        check(self.word("mcause"), LOAD_ACCESS_FAULT, "mcause")
        check(self.word("resume"), RESUME, "resume word")
        self.dut._log.info(
            "%s: sig %#x mtvec %#x traps %d mcause %d mepc %#x mtval %#x resume %#x boots %d",
            name, self.word("sig"), self.word("mtvec"), self.word("traps"), self.word("mcause"),
            self.word("mepc"), self.word("mtval"), self.word("resume"), self.word("boots"))

    def clear_evidence(self):
        """Clear what the firmware wrote, so the next run has to write it again."""
        self.mem[OFF["sig"]].value = 0
        self.mem[OFF["resume"]].value = 0


@cocotb.test()
async def boot_result_block_matches_rtl_boot_test(dut):
    """The boot firmware runs on the netlist and writes the block test_boot.py checks on RTL."""
    soc = Gate(dut)
    soc.start()
    await soc.reset()
    await soc.wait_word("resume", RESUME, TIMEOUT)
    soc.results("boot")
    check(soc.word("boots"), 1, "boot count")


@cocotb.test()
async def core_clock_stops_and_restarts_through_the_icgtp_2(dut):
    """The core clock is the icgtp_2's Q: held off after every reset while E
    is 0, released when E is 1, and open for the whole run in between."""
    soc = Gate(dut)
    soc.start()
    await soc.reset()
    # Out of reset: clk_i keeps running, the core clock does not, while E is 0.
    held = await soc.core_clock_edge(TIMEOUT)
    if held < 1:
        fail("gate", "the core clock ran before the core left reset")
    if soc.samples[-1] != (1, 0, 0):
        fail("gate", f"E, TE, core_sleep_o read {soc.samples[-1]} at the first core clock cycle")
    opened = soc.gated()
    dut._log.info("gate: %d clk_i cycles held out of reset before the first core clock cycle", held)
    await soc.wait_word("resume", RESUME, TIMEOUT)
    # Open for the run: from the first core clock edge to the resume word, no
    # clk_i cycle is stopped.
    if soc.gated() != opened:
        fail("gate", f"{soc.gated() - opened} clk_i cycles were stopped while the firmware ran")
    soc.results("gate")

    # Running, then reset: the core's reset clears E at once and the core
    # clock stops for the reset cycles ...
    before = soc.gated()
    soc.clear_evidence()
    await soc.reset()
    # ... and restarts through the cell only once E is back: counted at the
    # first core clock cycle after it.
    held = await soc.core_clock_edge(TIMEOUT)
    stopped = soc.gated() - before
    if stopped < RESET_CYCLES:
        fail("gate", f"only {stopped} core clock cycles were stopped by a {RESET_CYCLES}-cycle reset")
    if held < 1:
        fail("gate", "the core clock did not wait for E after the reset was released")
    await soc.wait_word("resume", RESUME, TIMEOUT)
    soc.results("after restart")
    check(soc.word("boots"), 2, "boot count")
    dut._log.info("gate: %d core clock cycles stopped around the reset, %d of them after its release",
                  stopped, held)

    # The image never sleeps the core: TE is the tied-low test enable, and
    # core_sleep_o never rises.
    seen = sorted(set(soc.samples), key=str)
    if any(te != 0 or sleep != 0 or e not in (0, 1) for e, te, sleep in seen):
        fail("gate", f"E, TE, core_sleep_o samples include {seen}")
    dut._log.info("gate: %d clk_i cycles, %d core clock cycles, %d stopped; E/TE/core_sleep_o seen %s",
                  soc.clk_edges, soc.q_edges, soc.gated(), seen)


@cocotb.test()
async def reset_mid_run_preserves_boot_count(dut):
    """A reset in the middle of a run, after the boot count is incremented and
    before the resume word is written: the count survives, the run restarts."""
    soc = Gate(dut)
    soc.start()
    await soc.reset()
    await soc.wait_boots(1, TIMEOUT)
    if soc.word("resume") == RESUME:
        fail("mid-run reset", "the resume word was already written when the boot count first read 1")
    await soc.reset()
    await soc.wait_word("resume", RESUME, TIMEOUT)
    soc.results("after mid-run reset")
    check(soc.word("boots"), 2, "boot count")
    # reset after completion: clear the evidence, the firmware must rewrite it
    soc.clear_evidence()
    await soc.reset()
    await soc.wait_word("resume", RESUME, TIMEOUT)
    soc.results("after reset from completion")
    check(soc.word("boots"), 3, "boot count")
