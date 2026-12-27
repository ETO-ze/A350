ENTRY(Reset_Handler)
MEMORY {
  FLASH(rx) : ORIGIN = 0x08000000, LENGTH = 512K
  RAM(rwx)  : ORIGIN = 0x20000000, LENGTH = 64K
}
_stack_top = ORIGIN(RAM)+LENGTH(RAM);
SECTIONS {
    .vectors : ALIGN(512) { KEEP(*(.vectors)) } > FLASH
    .text : ALIGN(4) { *(.text .text.*) *(.rodata .rodata.*) . = ALIGN(4); } > FLASH
    .ARM.exidx : { *(.ARM.exidx*) } > FLASH
    .data : ALIGN(4) {
        _sdata = .; *(.data .data.*) . = ALIGN(4); _edata = .;
    } > RAM AT>FLASH
    _sidata = LOADADDR(.data);
    .bss (NOLOAD) : ALIGN(4) {
        _sbss = .; *(.bss .bss.* COMMON) . = ALIGN(4); _ebss = .;
    } > RAM
    end = .; _end = .;
    /DISCARD/ : { *(.comment*) *(.note*) *(.eh_frame*) }
}
ASSERT(SIZEOF(.vectors)==512, "vector width")
ASSERT(_end<_stack_top-16384, "stack headroom")
