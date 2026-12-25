; rlal_test: one CRTC frame for each scan line (R4 = 0, R9 = 0: "rupture ligne a ligne"), the way disk 2's bars
; (poc/bars) show a ready-made row on each line, as the Amiga's copper does.
; The frame stays the shape of the WELCOME scroller's: 312 lines, VSYNC at line 272 (line 0 = the first shown),
; R0 63, R1 45, R2 48, R3 0x8E; mode 0, the soft scroll's bit 7 (its first word under the border).
;   lines 0-255   256 frames of one line each; in each line the CPU writes R12/R13 for the next line's
;                 row and pen 1's colour, in the line's blank (a loop of exactly 64 us)
;   lines 256-311 one frame of 7 rows of 8 lines, no display, VSYNC at its row 2 (line 272)
; The rows: 88 of them (row n: mode 0 pixels 88-n to 87+n in pen 1, so 2n of 176 wide), 22 in the first 2 KB of
; each bank (the only 2 KB a line with RA 0 can show).  The picture: a zigzag of rows, its colour in bands, moving
; down a line a frame.  Every 250 frames it changes to a plain purple screen (an ordinary frame: R4 38, R9 7) and back:
; the TV (the OSSC) must keep its picture through both.
; Hardware test HW-130/131 (docs/HWTESTS.md).
        include "../../src/plus.inc"
STREAM  equ 0x9800                      ; per line: R13, R12, pen 1 (2 bytes); 430 lines (a period of 174 + 256)
MATAB   equ 0x9000                      ; row n -> its MA (R13, R12) (0x8000-0x87FF: rows)
PERIOD  equ 174
GA0     equ 0x88                        ; mode 0, lower ROM on

        org 0x0000
        di
        ld sp,0xC000
        jp start

        macro WAIT1 n                   ; n us, n < 1021
        if (n) >= 5
        ld b,((n)-1)/4                  ; 2 + 4 x (k - 1) + 3
        djnz $
        dup ((n)-1)%4
        nop
        edup
        else
        dup n
        nop
        edup
        endif
        endm
        macro WAIT n                    ; n us
        dup (n)/1000
        WAIT1 1000
        edup
        WAIT1 (n)%1000
        endm
        macro CRTC r,v                  ; 6 us + 4: ld bc, out, ld bc, out
        ld bc,0xBC00+r
        out (c),c
        ld bc,0xBD00+v
        out (c),c
        endm

start:  ld bc,0x7F00+GA0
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
        ld hl,0x0000                    ; all RAM clear (writes under the ROM go to the RAM)
2:      ld (hl),0
        inc hl
        ld a,h
        cp 0xC0
        jr nz,2B
        ld hl,0xC000
3:      ld (hl),0
        inc l
        jr nz,3B
        inc h
        jr nz,3B
; the rows and their MA
        ld ix,MATAB
        ld c,0                          ; n
        ld hl,0x0002                    ; its first visible byte (word 0 under the border)
        ld de,0x0000                    ; its MA
        ld a,22
        ld (left),a
row:    ld (ix+0),e
        ld (ix+1),d
        inc ix
        inc ix
        push hl
        push de
        ld a,88                         ; pixels from 88-n to 87+n: lo, hi (excluded)
        sub c
        ld d,a
        ld a,88
        add a,c
        ld e,a
        ld b,0                          ; pixel 2k
4:      xor a
        push af
        ld a,b
        cp d
        jr c,5F
        cp e
        jr nc,5F
        pop af
        or 0x80
        push af
5:      ld a,b
        inc a
        cp d
        jr c,6F
        cp e
        jr nc,6F
        pop af
        or 0x40
        push af
6:      pop af
        ld (hl),a
        inc hl
        inc b
        inc b
        ld a,b
        cp 176
        jr nz,4B
        pop de
        pop hl
        ld a,(left)                     ; the next row: 45 words on, or the next bank
        dec a
        jr nz,7F
        ld a,h
        and 0xC0
        add a,0x40
        ld h,a
        ld l,2
        ld a,d
        and 0x30
        add a,0x10
        ld d,a
        ld e,0
        ld a,22
        jr 8F
7:      push bc
        ld bc,90
        add hl,bc
        ex de,hl
        ld bc,45
        add hl,bc
        ex de,hl
        pop bc
8:      ld (left),a
        inc c
        ld a,c
        cp 88
        jp nz,row
; the stream: line i, row of the zigzag, colour of its band
        ld ix,STREAM
        ld bc,0                         ; i
        ld e,0                          ; i mod 174
        ld d,0                          ; i / 6 mod 16 (by a counter of 6)
        ld a,6
        ld (left),a
9:      ld a,e                          ; n = v < 88 ? v : 174 - v
        cp 88
        jr c,10F
        ld a,PERIOD
        sub e
10:     add a,a
        ld l,a
        ld h,MATAB/256
        ld a,(hl)
        ld (ix+0),a
        inc hl
        ld a,(hl)
        ld (ix+1),a
        ld a,d
        add a,a
        ld l,a
        ld h,0
        push de
        ld de,colours
        add hl,de
        pop de
        ld a,(hl)
        ld (ix+2),a
        inc hl
        ld a,(hl)
        ld (ix+3),a
        inc ix
        inc ix
        inc ix
        inc ix
        inc e
        ld a,e
        cp PERIOD
        jr nz,11F
        ld e,0                          ; the stripes start again with the zigzag: no jump at its wrap
        ld d,e
        ld a,6
        jr 12F
11:     ld a,(left)
        dec a
        jr nz,12F
        ld a,d
        inc a
        and 15
        ld d,a
        ld a,6
12:     ld (left),a
        inc bc
        ld a,b
        cp 430/256
        jr nz,9B
        ld a,c
        cp 430&255
        jr nz,9B
; the palette, the scroll
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,ASIC_PAL
        ld b,34
13:     ld (hl),0
        inc hl
        djnz 13B
        ld hl,ASIC_PAL                  ; all pens purple (0x306): only pen 1 changes, line by line
        ld b,16
19:     ld (hl),0x36
        inc hl
        ld (hl),0x00
        inc hl
        djnz 19B
        ld a,0x80                       ; the soft scroll's bit 7
        ld (ASIC_SSCR),a
        xor a
        ld (ASIC_PRI),a
        ld (ASIC_SPLT),a
        ld (ASIC_DCSR),a
        ld hl,0
        ld (phase),hl
        ld (count),hl
        ld a,1
        ld (rlal),a

; ---- each frame: wait for the VSYNC (line 272), make ready, then line 0
frame:  ld b,0xF5
14:     in a,(c)                        ; out of the VSYNC first
        rra
        jr c,14B
15:     in a,(c)
        rra
        jr nc,15B                       ; (t = 0: line 272, about 7 us in)
        ld hl,(count)                   ; every 250 frames the other kind
        inc hl
        ld a,h
        or a
        jr nz,16F
        ld a,l
        cp 250
        jr nz,17F
16:     ld hl,0
        ld a,(rlal)
        xor 1
        ld (rlal),a
17:     ld (count),hl
        ld hl,(phase)                   ; the stream from line `phase` of the zigzag
        dec hl                          ; (down a line a frame)
        bit 7,h
        jr z,18F
        ld hl,PERIOD-1
18:     ld (phase),hl
        add hl,hl
        add hl,hl
        ld de,STREAM
        add hl,de
        ld a,(rlal)
        or a
        jp z,plain
        ld sp,hl                        ; (interrupts are off)
        CRTC 6,1                        ; shown again from the next frame (now past its row 1: not this one)
        pop hl                          ; line 0's row and colour
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
        pop hl
        ld (ASIC_PAL+2),hl
        WAIT 2554-109                   ; to line 0, 1 us in (the work from the VSYNC: 109 us)
        CRTC 9,0                        ; line 0: R9 = 0, R4 = 0 (by its end: a frame a line from here)
        CRTC 4,0                        ; (to 29 us)
        pop hl                          ; line 1's row
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
        pop hl
        ld (ASIC_PAL+2),hl              ; (written at about 61 us: the blank)
        WAIT 23
        ld d,254                        ; lines 1 to 254, each the next one's: from 22 us in
line:   pop hl                          ; 3
        ld bc,0xBC0C                    ; 3
        out (c),c                       ; 4
        inc b                           ; 1
        out (c),h                       ; 4
        dec b                           ; 1
        inc c                           ; 1
        out (c),c                       ; 4
        inc b                           ; 1
        out (c),l                       ; 4
        pop hl                          ; 3
        ld (ASIC_PAL+2),hl              ; 5: pen 1 at 32-33 us after the start, 54-55 in the line (the blank)
        WAIT 26
        dec d                           ; 1
        jp nz,line                      ; 3
        ld sp,0xC000                    ; line 255, 22 us in: line 256 not shown
        CRTC 6,0
        WAIT 26                         ; (from 39 us in)
        CRTC 9,7                        ; line 256, 1 us in: a frame of 7 rows of 8 lines, VSYNC at its row 2
        CRTC 4,6
        CRTC 7,2
        jp frame

plain:  ld hl,0x0036                    ; an ordinary frame, all purple
        ld (ASIC_PAL+2),hl
        CRTC 12,0x30                    ; from 0xC000, not where the last line left it
        CRTC 13,0
        WAIT 2554-67-28
        CRTC 4,38                       ; line 0
        CRTC 6,32
        CRTC 7,34
        jp frame

crtc:   defb 63,45,48,0x8E,38,0,32,34,0,7,0,0,0x00,0x00
colours: defw 0x00F0,0x0FF0,0x0F80,0x0F00,0x0F08,0x000F,0x008F,0x00FF
        defw 0x0FFF,0x0088,0x0848,0x0F44,0x0444,0x0A0F,0x0FAA,0x0F0F
        include "../../src/plus_lib.inc"

        org 0xBF00
left:   defb 0
phase:  defw 0
count:  defw 0
rlal:   defb 0
