SECTIONS {
    . = 0;
    .text : { *(.text) . = ALIGN(4096); }
    .data : { *(.data) }
}
