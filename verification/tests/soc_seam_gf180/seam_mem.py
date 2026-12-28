"""Point `soc_top_bench.SocTop` at the D-SRAM of either SRAM model (issue #262).

The stamped benches (tests/boot, tests/soc) read firmware results from
`u_fabric.u_dsram.mem`, which only the behavioural wrapper has. `install()`
replaces that one peek, so the stamped tests run unchanged, with their own
checks, on the gf180 seam too: there a D-SRAM word lives in the `mem` array of
one of the four `sram_256x32` macros of `u_fabric.u_dsram.u_array`, the bank
given by the upper two bits of the 10-bit word address. `SEAM_FW_MODEL` names
the model the simulator was compiled with (`behavioural` or `seam`).

Every word read has to be defined: an X or Z in it fails the run.
"""
import os
import sys
from pathlib import Path

import cocotb
from cocotb.triggers import RisingEdge

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS / d) for d in ("boot", "soc")]

from soc_top_bench import SocTop  # noqa: E402

BANK_WORDS = 256


class MacroMem:
    """The D-SRAM as one word-indexed memory over the four macros' arrays."""

    def __init__(self, dut):
        array = dut.u_fabric.u_dsram.u_array
        self.banks = [array.g_macro[k].u_macro.mem for k in range(4)]

    def __getitem__(self, index):
        return self.banks[index // BANK_WORDS][index % BANK_WORDS]


def _init(self, dut, words=None):
    model = os.environ["SEAM_FW_MODEL"]
    assert model in ("behavioural", "seam"), f"SEAM_FW_MODEL={model!r}"
    self.dut = dut
    self.gate = False
    self.mem = MacroMem(dut) if model == "seam" else dut.u_fabric.u_dsram.mem
    self.words = words or {}


def _word(self, i):
    index = self.words.get(i, i)
    value = self.mem[index].value
    if not value.is_resolvable:
        raise AssertionError(
            f"seam-fw: xz: D-SRAM word {i} (index {index}) reads {value}, not a defined word")
    return int(value)


async def _wait_word(self, i, value, timeout):
    for _ in range(timeout):
        await RisingEdge(self.dut.clk_i)
        if self.word(i) == value:
            return
    raise AssertionError(
        f"seam-fw: wait: D-SRAM word {i} never became {value:#x} in {timeout} cycles")


def install():
    SocTop.__init__ = _init
    SocTop.word = _word
    SocTop.wait_word = _wait_word


def result_block(nwords):
    """A cocotb test, run after the others, that writes D-SRAM words
    0..nwords-1 to `SEAM_FW_DUMP`; the make target compares the two models'
    files. The memory holds what the last test's firmware run left."""

    async def dump(dut):
        soc = SocTop(dut)
        lines = [f"{i} {soc.word(i):08x}\n" for i in range(nwords)]
        Path(os.environ["SEAM_FW_DUMP"]).write_text("".join(lines))
        dut._log.info("result block: %s", " ".join(line.split()[1] for line in lines))

    return cocotb.test(stage=1, name="result_block")(dump)


install()
