"""The timer firmware over either SRAM model (issue #262).

The tests are the stamped tests/soc/test_timer.py ones, imported unchanged; seam_mem points
their D-SRAM peek at the model the simulator was compiled with.
"""
from seam_mem import result_block

from test_timer import timer_interrupt_exactly_once  # noqa: F401

block = result_block(6)
