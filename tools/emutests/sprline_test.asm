; The wipe's opening wedges (poc/wipe): can a sprite be moved every line, and from which line is its new X shown?
; Built with -DSWEEP=D (tools/test_sprline.py): sprite 0 (all pen 1, red, x4 by x4: 64 mode-2 pixels by 64 lines) moved on
; each of NL lines from the raster interrupt at line START: its X written D us into the line's 64 us, along a sawtooth
; (line n: X0 + 8 (n mod 16)), so each screen line's left edge tells which write it shows.  Mode 1, the screen all pen 0.
START   equ 20
NL      equ 56
        ifndef X0
X0      equ 160
        endif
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
        ld hl,0xC000                    ; the screen: pen 0
        ld de,0xC001
        ld bc,0x3FFF
        ld (hl),0
        ldir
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
        ld hl,0x4000                    ; sprite 0: every pixel pen 1
        ld de,0x4001
        ld bc,255
        ld (hl),1
        ldir
        ld hl,0x0000                    ; pen 0 black; the sprites' pen 1 red
        ld (0x6400),hl
        ld hl,0x00F0
        ld (0x6422),hl
        ld hl,X0-64                     ; sprite 0 before the loop: left of the sawtooth, from line START - 4
        ld (0x6000),hl
        ld hl,START-4
        ld (0x6002),hl
        ld a,0x0F                       ; x4 across, x4 down
        ld (0x6004),a
        xor a
        ld (0x6804),a
        ld (0x6801),a
        ld a,START
        ld (0x6800),a
        ei
stop:   jr stop

isr:    ld hl,xtab                      ; (interrupts off: IM 1 took them)
        ld b,NL
lp:     ld e,(hl)                       ; 2
        inc hl                          ; 2
        ld d,(hl)                       ; 2
        inc hl                          ; 2
        dup SWEEP
        nop
        edup
        ld (0x6000),de                  ; 6: sprite 0's X
        dup 64-2-2-2-2-6-4-SWEEP
        nop
        edup
        djnz lp                         ; 4 (taken)
        dup 64                          ; (a line: the last X shown whole before it goes)
        nop
        edup
        ld hl,X0-64
        ld (0x6000),hl
        ei
        ret

xtab:   dup NL, n
        defw X0 + 8 * (n & 15)
        edup
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
        assert $ <= 0x4000
        assert SWEEP <= 46
