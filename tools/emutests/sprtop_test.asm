; Can a hardware sprite show in the top border, above the picture's first line?  (The ball's triangle: its tip
; lies 24 lines above the ball's window, BOARD "BALL'S TRIANGLE".)  konCePCja counts a sprite's lines from the
; picture's first line and takes every line above it as line 0: there, none shows.  The ASIC's counter may
; instead run on through the bottom border; then a sprite at Y = 312 - 16 shows just above the picture.
;
; The standard screen (200 lines, R7 = 30), the picture dark blue, the border black.  Three sprites, each
; 64 x 16 (x4 across):
;   red    Y = -16 (0x1F0): just above the picture, if Y counts back from its first line
;   green  Y = 296: just above the picture, if the count runs on from the last frame (312 lines)
;   white  Y = 0: the picture's first 16 lines (for comparison)
; tools/build_emutest.sh sprtop_test -> build/sprtop_test.cpr
        include "../../src/plus.inc"

        org 0x0000
        di
        ld sp,0xC000
        jp start

start:  ld bc,0x7F00+0x88                ; mode 0, the lower ROM (this code) on
        out (c),c
        call asic_unlock
        ld hl,crtc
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
        ld a,RMR2_P0
        call rm_set
        ld hl,0xC000                    ; the picture: pen 0
        ld de,0xC001
        ld bc,0x3FFF
        ld (hl),0
        ldir
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,ASIC_SPRRAM               ; sprites 0, 1, 2: all pens 1, 2, 3; the rest empty
        ld c,1
2:      ld b,0
3:      ld (hl),c
        inc hl
        djnz 3B
        inc c
        ld a,c
        cp 4
        jr nz,2B
        ld de,ASIC_SPRRAM+0x300+1
        ld bc,0xCFF
        ld (hl),0
        ldir
        ld hl,ASIC_SPR                  ; all 16 off, then the three
        ld b,128
4:      ld (hl),0
        inc hl
        djnz 4B
        ld hl,places
        ld de,ASIC_SPR
        ld a,3
5:      ld bc,4
        ldir
        ex de,hl
        ld (hl),0x0D                    ; x4 across, x1 down
        ld c,4
        add hl,bc
        ex de,hl
        dec a
        jr nz,5B
        ld hl,ASIC_PAL                  ; pens and border black, then pen 0 dark blue, sprite pens 1 to 3
        ld b,34
6:      ld (hl),0
        inc hl
        djnz 6B
        ld hl,0x0008
        ld (ASIC_PAL),hl
        ld hl,pens
        ld de,ASIC_SPRPAL
        ld bc,6
        ldir
        xor a
        ld (ASIC_PRI),a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld (ASIC_DCSR),a
        jr $

crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
places: defw 96,0x1F0                   ; red: X, Y
        defw 288,296                    ; green
        defw 480,0                      ; white
pens:   defw 0x00F0,0x0F00,0x0FFF       ; red, green, white
        include "../../src/plus_lib.inc"
