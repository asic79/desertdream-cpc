; XPR block-switch rate test cart (2026-12-21): the single cart's tune reader (poc/music/music.inc, TSTUBON) switches
; the PicoGX's blocks about 200 times a second, for the whole demo.  This cart switches 8 times a frame (400 a second), for ever,
; from RAM as the reader does: to block 1, block 0, block 2, block 0, twice; in each, 32 bytes of page 7 (0xA0 + the block in
; every byte) through the upper ROM, and page 0's IDBYTE.  A white band moves down the screen; on any wrong read the screen goes
; red and the band stops.  The question: "after 10 minutes, is the white band still moving?"
; RAM: 0x8000 the frames (4 bytes), 0x8004 the error (0 none; else the block that read wrong + 1).
; Build: tools/build_xprrate.sh (-> build/xpr_rate_test.xpr); tools/test_xprrate.py (konCePCja).
        ifndef BLOCK
        define BLOCK 0
        endif
FRAMES  equ 0x8000
ERROR   equ 0x8004
ROW     equ 0x8005
RAMCODE equ 0x9000
        org 0x0000
        di
        ld sp,0xA000
        im 1
        ld bc,0x7F89                    ; mode 1, lower ROM on, upper ROM off
        out (c),c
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
        ld bc,0x7F00                    ; pen 0 black, pen 3 white, the border black
        out (c),c
        ld a,0x54
        out (c),a
        ld c,3
        out (c),c
        ld a,0x4B
        out (c),a
        ld c,0x10
        out (c),c
        ld a,0x54
        out (c),a
        ld hl,0xC000                    ; the screen: pen 0
        ld de,0xC001
        ld bc,0x3FFF
        ld (hl),0
        ldir
        ld hl,0x8000
        ld de,0x8001
        ld bc,16
        ld (hl),0
        ldir
        ld hl,visit                     ; the switching, in the RAM
        ld de,RAMCODE
        ld bc,visit_e-visit
        ldir
frame:  ld b,0xF5                       ; the VSYNC
1:      in a,(c)
        rra
        jr nc,1B
        ld b,2                          ; 8 switches: 1, 0, 2, 0, twice
2:      push bc
        ld a,1
        call RAMCODE
        ld a,2
        call RAMCODE
        pop bc
        djnz 2B
        ld hl,FRAMES                    ; the frames
        inc (hl)
        jr nz,3F
        inc hl
        inc (hl)
        jr nz,3F
        inc hl
        inc (hl)
3:      ld a,(FRAMES)                   ; the band: a row down every 2 frames
        and 1
        jr nz,frame
        ld a,(ROW)
        ld c,0
        call band
        ld a,(ROW)
        inc a
        cp 25
        jr c,4F
        xor a
4:      ld (ROW),a
        ld c,0xFF
        call band
        jr frame
; A = the row, C = the byte: its 8 lines of 80 bytes
band:   ld l,a
        ld h,0
        add hl,hl                       ; x 80
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,0xC000
        add hl,de
        ld b,8
5:      push bc
        push hl
        ld (hl),c
        ld d,h
        ld e,l
        inc de
        ld bc,79
        ldir
        pop hl
        ld de,0x800
        add hl,de
        pop bc
        djnz 5B
        ret
; ---- in the RAM: A = a block: in, its page 7 checked, page 0 checked; back to block 0, page 0 checked
visit:  ld l,a
        cpl
        ld e,a                          ; (0xFF - block: the switch address's low byte)
        ld d,0x3F
        ld a,(de)                       ; the switch
        ld a,(IDBYTE)
        cp l
        jr nz,bad
        ld bc,0x7F81                    ; the upper ROM on: page 7
        out (c),c
        ld bc,0xDF87
        out (c),c
        ld a,l
        add a,0xA0
        ld hl,0xC000
        ld b,32
6:      cp (hl)
        jr nz,bad
        inc hl
        djnz 6B
        ld bc,0x7F89
        out (c),c
        ld a,(0x3FFF)                   ; block 0 again
        ld a,(IDBYTE)
        or a
        ret z
bad:    ld bc,0x7F89                    ; red, and stop
        out (c),c
        ld a,(IDBYTE)
        inc a
        ld (ERROR),a
        ld bc,0x7F00
        out (c),c
        ld a,0x4C
        out (c),a
        ld c,0x10
        out (c),c
        out (c),a
        jr $
visit_e:
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
        assert $ < 0x3F00
        ds 0x3F00-$
IDBYTE: defb BLOCK
        ds 0x3FFC-$
        defb 0,0,0,0                    ; the switch addresses: never fetch here
