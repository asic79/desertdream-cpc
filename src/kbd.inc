; kbd.inc - the keyboard / joypad matrix through the PSG's port A (register
; 14) and the PPI (cpcdev template).  kbd_read fills KEYS[0..9], one byte a
; row, a bit SET = pressed (the hardware reads active low).  Register 14 is
; selected once a scan, then one read a row.  On a GX4000 the pads are rows
; 9 (pad 1) and 6 (pad 2): bit 0 up, 1 down, 2 left, 3 right, 4 fire 2,
; 5 fire 1.  Cursor keys: row 0 bit 0 up, bit 1 right, bit 2 down; row 1
; bit 0 left.  The Plus sound DMA does NOT change the CPU's PSG register
; selection on a GX4000 (docs/CPC-PLUS-NOTES.md).
; Needs: KEYS (10 bytes of RAM).  Destroys AF, BC, E, HL.
kbd_read:
        ld    bc,0xF782           ; PPI control: port A output
        out   (c),c
        ld    bc,0xF40E
        out   (c),c               ; port A = register number 14
        ld    bc,0xF6C0
        out   (c),c               ; port C: select register
        ld    bc,0xF600
        out   (c),c               ; inactive
        ld    bc,0xF792           ; port A input
        out   (c),c
        ld    hl,KEYS
        ld    e,0                 ; row 0
kr_row: ld    a,0x40              ; read PSG | the row
        or    e
        ld    bc,0xF600
        out   (c),a
        ld    b,0xF4
        in    a,(c)               ; the row's columns (active low)
        ld    b,0xF6
        out   (c),c               ; inactive (C = 0)
        cpl
        ld    (hl),a
        inc   hl
        inc   e
        ld    a,e
        cp    10
        jr    c,kr_row
        ld    bc,0xF782           ; PPI port A back to output
        out   (c),c
        ret
