OUTPUT_ARCH(riscv)
ENTRY(_start)
MEMORY { RAM (rwx) : ORIGIN = 0x80000000, LENGTH = 1M }
SECTIONS {
 .text : { *(.text.start) *(.text*) } > RAM
 .rodata : { *(.rodata*) *(.srodata*) } > RAM
 .data : { *(.data*) *(.sdata*) } > RAM
 .bss : { *(.bss*) *(.sbss*) *(COMMON) } > RAM
 . = ALIGN(16);
 . += 16384;
 _stack_top = .;
}
