.section .text.start,"ax"
.globl _start
_start:
    la sp, _stack_top
    li t0, 0x6000
    csrs mstatus, t0
    call main
    beqz a0, 1f
    slli a0, a0, 16
    li t1, 0x3333
    or a0, a0, t1
    j 2f
1:  li a0, 0x5555
2:  li t0, 0x100000
    sw a0, 0(t0)
3:  wfi
    j 3b
