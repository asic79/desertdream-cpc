; The wipe's raster version (poc/wipe): what a soft scroll and three pen colours written on every line do.
; Built with -DSWEEP=D (tools/test_lineraster.py): no pens; the scroll alone, written D us later in each line's 64 us, to find
; the moment the scroll is taken for a line (and whether a write later than it changes the line part-way).
; Mode 1, 40 words, 200 lines from 0xC000; every line the same: 8-pixel runs of pens 0, 1, 2, 3, 0, 1, ... across 320 pixels.
; From the raster interrupt at line START, timed code (interrupts off), 64 us a line for NL lines: the soft scroll (line n: 3n
; mod 16), then pen 1, pen 2, pen 3 (each two colours, changing every line, every 2nd, every 4th), about 6 us apart.
; The screenshots show, in each emulator, which line each write first shows on and from which pixel (tools/test_lineraster.py).
START   equ 20
NL      equ 150
        org 0x0000
        di
        ld sp,0xC000
        jp start
        ds 0x38-$,0
        jp isr
start:  im 1
        ld hl,crtc
        ld e,0
crl:    ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,crl
        ld bc,0x7F00
        ld a,0x89                       ; mode 1, lower ROM on
        out (c),a
        ld a,0x10                       ; the border black
        out (c),a
        ld a,0x54
        out (c),a
        ld hl,0xC000                    ; the screen: each line's 80 bytes from the pattern
        ld d,8
fra:    push hl
        ld e,25
frow:   push de
        ex de,hl
        ld hl,line
        ld bc,80
        ldir
        ex de,hl
        pop de
        dec e
        jr nz,frow
        pop hl
        ld a,h
        add a,8
        ld h,a
        dec d
        jr nz,fra
        ld bc,0xBC00                    ; the ASIC
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld bc,0x7F00
        ld a,0xB8                       ; its page in
        out (c),a
        ld hl,0x0000                    ; pen 0 black, the first line's pens
        ld (0x6400),hl
        ifdef SWEEP
        ld hl,0x00F0                    ; fixed pens: red, blue, white
        ld (0x6402),hl
        ld hl,0x000F
        ld (0x6404),hl
        ld hl,0x0FFF
        ld (0x6406),hl
        endif
        xor a
        ld (0x6804),a
        ld (0x6801),a
        ld a,START
        ld (0x6800),a
        ei
stop:   jr stop

        ifdef SWEEP
isr:    ld hl,ltab
        ld de,6                         ; (the pens' words, not used)
        ld b,NL+1                       ; (the last: scroll 0 again, at the same place in its line)
slp:    ld a,(hl)                       ; 2
        inc hl                          ; 2
        dup SWEEP
        nop
        edup
        ld (0x6804),a                   ; 4
        add hl,de                       ; 3
        dup 64-2-2-4-3-4-SWEEP
        nop
        edup
        djnz slp                        ; 4 (taken)
        ei
        ret
        else
isr:    ld hl,ltab                      ; (interrupts off: IM 1 took them)
        ld b,NL
lp:     ld a,(hl)                       ; 2
        inc hl                          ; 2
        ld (0x6804),a                   ; 4: the soft scroll
        ld e,(hl)                       ; 2
        inc hl                          ; 2
        ld d,(hl)                       ; 2
        inc hl                          ; 2
        ld (0x6402),de                  ; 6: pen 1
        ld e,(hl)                       ; 8
        inc hl
        ld d,(hl)
        inc hl
        ld (0x6404),de                  ; 6: pen 2
        ld e,(hl)                       ; 8
        inc hl
        ld d,(hl)
        inc hl
        ld (0x6406),de                  ; 6: pen 3
        dup 10                          ; (50 so far) + 10 + 4 = 64
        nop
        edup
        djnz lp                         ; 4 (taken)
        xor a
        ld (0x6804),a
        ei
        ret
        endif

        macro PALW c                    ; 0xRGB -> the ASIC's word (G << 8 | R << 4 | B)
        defw (((c) >> 4) & 15) << 8 | (((c) >> 8) & 15) << 4 | ((c) & 15)
        endm
ltab:   dup NL, n
        defb (3 * n) & 15
        PALW 0xF00 + (n & 1) * (0x0F0 - 0xF00)          ; pen 1: red / green
        PALW 0x00F + ((n >> 1) & 1) * (0xFF0 - 0x00F)   ; pen 2: blue / yellow
        PALW 0xFFF + ((n >> 2) & 1) * (0x0FF - 0xFFF)   ; pen 3: white / cyan
        edup
        defb 0,0,0,0,0,0,0
        ; 8-pixel runs of pens 0, 1, 2, 3: 2 bytes a run (mode 1: pen = bit (7 - q) | bit (3 - q) << 1)
line:   dup 10
        defb 0x00,0x00, 0xF0,0xF0, 0x0F,0x0F, 0xFF,0xFF
        edup
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
        assert $ <= 0x4000
