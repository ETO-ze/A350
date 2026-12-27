/* Deliberately use a small subset of the STM32G474VE flash and SRAM1. */
ENTRY(Reset_Handler)
MEMORY {
 FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 128K
 SRAM1 (rw) : ORIGIN = 0x20000000, LENGTH = 16K
}
_stack_top = ORIGIN(SRAM1) + LENGTH(SRAM1);
SECTIONS {
 .vectors : ALIGN(512) { KEEP(*(.vectors)) } > FLASH
 .text : ALIGN(4) { *(.text .text.*) *(.rodata .rodata.*) . = ALIGN(4); } > FLASH
 .ARM.exidx : { *(.ARM.exidx*) } > FLASH
 .data : { *(.data .data.*) } > SRAM1 AT>FLASH
 .bss (NOLOAD) : ALIGN(4) { *(.bss .bss.* COMMON) . = ALIGN(4); } > SRAM1
 /DISCARD/ : { *(.comment*) *(.note*) *(.eh_frame*) }
}
ASSERT(SIZEOF(.data)==0, "Reset must initialize all variables explicitly")
ASSERT(SIZEOF(.vectors)==512, "unexpected vector table size")
ASSERT(SIZEOF(.bss)<4096, "not enough stack headroom")

