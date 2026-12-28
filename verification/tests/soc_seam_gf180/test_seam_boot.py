"""The boot firmware over either SRAM model (issue #262).

The tests are the stamped tests/boot/test_boot.py ones, imported unchanged; seam_mem points
their D-SRAM peek at the model the simulator was compiled with.
"""
from seam_mem import result_block

from test_boot import (  # noqa: F401
    boot_signature_and_unmapped_read,
    reset_mid_run_restarts_from_zero,
    trap_vector_behaviour,
)

block = result_block(8)
