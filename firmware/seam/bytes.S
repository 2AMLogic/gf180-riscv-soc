# Byte and halfword stores to D-SRAM (issue #262), run by
# verification/tests/soc_seam_gf180/test_seam_bytes.py. Repo-owned: the
# stamped firmware stores with sw only.
#
# Each target word is first filled with BG by sw, then one sb or sh changes part
# of it. Every byte of a source register differs from the BG byte of its lane,
# so a write to a lane the store did not select changes the word.
# D-SRAM word: [0] SIG at the end; [1+k] BG with sb to byte lane k, k = 0..3;
# [5] BG with sh to the low half; [6] BG with sh to the high half;
# [7+k] lbu of lane k of word 1+k; [11] lhu of word 5; [12] lhu of word 6, high.
#include "../soc/soc.inc"
    .equ BG, 0x11223344

    .macro BYTE lane, src
    li   t1, \src
    sw   s1, 4+4*\lane(s0)
    sb   t1, 4+4*\lane+\lane(s0)
    lbu  t2, 4+4*\lane+\lane(s0)
    sw   t2, 28+4*\lane(s0)
    .endm

    VECTORS
_entry:
    li   s0, DSRAM
    li   s1, BG
    sw   zero, 0(s0)
    BYTE 0, 0xE3E2E1A5
    BYTE 1, 0xE3E2E1B6
    BYTE 2, 0xE3E2E1C7
    BYTE 3, 0xE3E2E1D8
    li   t1, 0xE3E2BEEF
    sw   s1, 20(s0)
    sh   t1, 20(s0)
    lhu  t2, 20(s0)
    sw   t2, 44(s0)
    li   t1, 0xE3E2CAFE
    sw   s1, 24(s0)
    sh   t1, 26(s0)
    lhu  t2, 26(s0)
    sw   t2, 48(s0)
    li   t1, SIG
    sw   t1, 0(s0)
_spin:
    j    _spin
