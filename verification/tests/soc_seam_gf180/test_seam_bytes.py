"""Byte and halfword stores by the core, checked in the D-SRAM (issue #262).

firmware/seam/bytes.S fills each target word with BG, changes part of it with
one `sb` or `sh`, and reads that part back with `lbu` or `lhu`. The bench reads
the words from the memory model, so a neighbouring lane that changed shows.
"""
import cocotb
from seam_mem import result_block
from soc_bench import SIG, Soc

BG = 0x11223344
TIMEOUT = 2000  # cycles; the run takes about 200
NWORDS = 13

EXPECTED = {
    1: (0x112233A5, "sb to lane 0"),
    2: (0x1122B644, "sb to lane 1"),
    3: (0x11C73344, "sb to lane 2"),
    4: (0xD8223344, "sb to lane 3"),
    5: (0x1122BEEF, "sh to the low half"),
    6: (0xCAFE3344, "sh to the high half"),
    7: (0xA5, "lbu of lane 0"),
    8: (0xB6, "lbu of lane 1"),
    9: (0xC7, "lbu of lane 2"),
    10: (0xD8, "lbu of lane 3"),
    11: (0xBEEF, "lhu of the low half"),
    12: (0xCAFE, "lhu of the high half"),
}


@cocotb.test()
async def byte_and_halfword_stores(dut):
    soc = Soc(dut)
    soc.preload(NWORDS)
    soc.start_clock()
    await soc.reset()
    await soc.wait_word(0, SIG, TIMEOUT)
    for i, (expected, name) in EXPECTED.items():
        got = soc.word(i)
        assert got == expected, (
            f"seam-fw: lanes: {name}: D-SRAM word {i} reads {got:#010x}, expected {expected:#010x}")


block = result_block(NWORDS)
