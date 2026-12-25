; How late in a line may the Plus split be written?  (konCePCja against AceDL against a GX4000.)
; 31 bands of 8 lines, k = 0..30.  In each, on line N = 8k+2, one ASIC register is written at a character that is one further right
; than in the band above: about 36 + k.  Red lines in a band (N+1 to N+4) = the split happened.
;   test 1 (1 white pip):  &6802 is ready, SPLT (&6801) := N           red = in time
;   test 2 (2 pips):       SPLT = N is ready, SSA's high byte := red   red = in time
;   test 3 (3 pips):       all is ready, SPLT := 0                     red = too LATE to take it away
; Geometry (yellow pips): 1: R1 40 R2 46 R3 8E   2: R1 44   3: R2 48   4: R3 86 (a short HSYNC).
; The write's place does not move with the geometry: the raster interrupt comes at R2, the delay makes up for it.
; Pad: left / right the test, up / down the geometry.  The bands are counted from the top.
; Red bands counted (2026-12-14), geometry 1 2 3 4:
;   konCePCja 916317a + 0024: tests 1, 2: 28 28 28 28   test 3: 3 3 3 3      (the line's end)
;   AceDL:                    tests 1, 2:  4  8  4  4   test 3: 27 23 27 27  (the end of the display, R1)
;   a GX4000: not run yet
        ifndef TEST
TEST    equ 0
        endif
        ifndef GEO
GEO     equ 0
        endif
BANDS   equ 31
D0      equ 45                          ; nops before the write in band 0, with R2 = 46
test    equ 0x8000
geo     equ 0x8001
band    equ 0x8002
padold  equ 0x8003
        org 0x0000
        di
        ld sp,0x9000
        im 1
        jp start
        ds 0x38-$,0
        jp (hl)                         ; HL: so many nops; DE, A: what to write where
sled:   ds 100,0
sledend: ld (de),a
        ld b,24                         ; until the next line
        djnz $
        ld a,(band)                     ; from N+5 on blue again
        add a,a
        add a,a
        add a,a
        add a,6
        ld c,a
        ld a,0x30
        ld (0x6802),a
        ld a,c
        ld (0x6801),a
        ld b,46                         ; past that
        djnz $
        ld a,(band)
        inc a
        cp BANDS
        jr c,1F
        call frame
        xor a
1:      ld (band),a
        call setup
        ei
        ret
; band A to come
setup:  ld c,a
        add a,a
        add a,a
        add a,a
        add a,2
        ld b,a                          ; B = N
        dec a
        ld (0x6800),a
        ld a,(geo)                      ; the nops: D0 + k + 46 - R2
        cp 2
        ld a,D0
        jr nz,1F
        sub 2
1:      add a,c
        ld hl,sledend
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ld de,0x6801
        ld a,(test)
        dec a
        jr z,2F
        dec a
        jr z,3F
        ld (0x6801),a                   ; test 1 (A is not 0 but 254: a line that never is)
        ld a,0x10
        ld (0x6802),a
        ld a,b
        ret
2:      ld a,0x30
        ld (0x6802),a
        ld a,b
        ld (0x6801),a
        inc e
        ld a,0x10
        ret
3:      ld a,0x10
        ld (0x6802),a
        ld a,b
        ld (0x6801),a
        xor a
        ret
; once a frame: the pad
frame:  ld bc,0xF40E
        out (c),c
        ld bc,0xF6C0
        out (c),c
        ld bc,0xF600
        out (c),c
        ld bc,0xF792
        out (c),c
        ld bc,0xF649                    ; row 9
        out (c),c
        ld b,0xF4
        in a,(c)
        ld bc,0xF782
        out (c),c
        ld bc,0xF600
        out (c),c
        cpl
        ld c,a
        ld a,(padold)
        cpl
        and c
        ld b,a
        ld a,c
        ld (padold),a
        ld hl,test
        bit 2,b
        jr z,1F
        ld a,(hl)
        add a,2
        jr 2F
1:      bit 3,b
        jr z,3F
        ld a,(hl)
        inc a
2:      cp 3
        jr c,$+4
        sub 3
        ld (hl),a
        jr show
3:      inc hl
        ld a,(hl)
        bit 0,b
        jr z,4F
        dec a
        jr 5F
4:      bit 1,b
        ret z
        inc a
5:      and 3
        ld (hl),a
; the geometry into the CRTC, the pips into the blue block's first row
show:   ld a,(geo)
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,geos
        add hl,de
        ld e,1
1:      ld b,0xBC
        out (c),e
        ld a,(hl)
        inc hl
        ld b,0xBD
        out (c),a
        inc e
        ld a,e
        cp 4
        jr nz,1B
        ld hl,0xC000+64                 ; white: the test.  The blue that is seen is mostly the block's second row
        ld b,40
        call pipclr
        ld a,(geo)
        dec a
        ld hl,0xC000+80+2
        jr nz,5F
        ld l,88+2
5:      push hl
        ld a,(test)
        ld c,0xF0
        call pips
        pop hl
        ld a,l
        add a,12
        ld l,a
        ld a,(geo)
        ld c,0x00
pips:   inc a
        ld b,a
1:      ld (hl),c
        inc l
        ld (hl),c
        set 3,h
        ld (hl),c
        dec l
        ld (hl),c
        res 3,h
        inc l
        inc l
        inc l
        djnz 1B
        ret
pipclr:
1:      ld (hl),0xFF
        set 3,h
        ld (hl),0xFF
        res 3,h
        inc l
        djnz 1B
        ret
geos:   defb 40,46,0x8E,0, 44,46,0x8E,0, 40,48,0x8E,0, 40,46,0x86,0

start:  ld hl,crtc
        ld e,0
1:      ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,1B
        ld bc,0x7F89                    ; mode 1, lower ROM on, upper off
        out (c),c
        ld hl,inks
        ld e,0
2:      out (c),e
        ld a,(hl)
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 4
        jr nz,2B
        ld a,0x10
        out (c),a
        ld a,0x54
        out (c),a
        ld hl,0xC000                    ; blue, pen 3
        ld de,0xC001
        ld bc,0x3FFF
        ld (hl),0xFF
        ldir
        ld hl,0x4000                    ; red, pen 2
        ld de,0x4001
        ld bc,0x3FFF
        ld (hl),0x0F
        ldir
        ld a,TEST
        ld (test),a
        ld a,GEO
        ld (geo),a
        xor a
        ld (band),a
        ld (padold),a
        ld bc,0xBC00
        ld hl,knock
        ld e,17
3:      ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,3B
        ld bc,0x7FB8
        out (c),c
        xor a
        ld (0x6803),a
        ld (0x6804),a
        ld (0x6C0F),a
        call show
        xor a
        call setup
        ei
4:      halt                            ; (no jitter)
        jr 4B
crtc:   defb 63,40,46,0x8E,38,0,31,35,0,7,0,0,0x30,0x00
inks:   defb 0x4A,0x4B,0x4C,0x55
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
