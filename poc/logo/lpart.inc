; ---- disk 2's KEFRENS logo (poc/logo, lgen.py): block 0's page LPAGE (its free room) as the upper ROM, from the floor's border of
; tick LSTART (fpart.inc's ltramp, block 0 selected).  Mode 0 (ASiC's choice, 2026-12-20): 16 pens, one changed before each
; line, 16 sprites over the snake's head; each frame's colours from its palette (logo.py's: the original's fades).
; The floor copied the picture into the RAM (lgen.py's plan), and the lines' pens (LSWR) and the volumes' routine (LVR).
; The frame: A (lines 8 to 183: rows 0 to 21, bank 0, R9 7, R4 21), B (184 to 247: rows 22 to 29, bank 3, R4 7), the border (248
; to 7: 72 lines of one, R9 0, R4 71, its VSYNC at its line 24, 272).  The sync: DMA channel 2's list from line 248 (PAUSE 71,
; INT): lgo FRENT us into line 6, so 12 into line 7 (the floor's way).  R6: 0 from line 247 (B's last line, black), 30 from line 7
; (the border's last): so the border is dark whether the CRTC blanks at VCC = R6 only or at VCC >= R6 (konCePCja's).
; In the border: the tune, the next frame's palette, pens, shift.  The drums' volumes (the pad plays from 11477): the lines copy
; them, two a line in lines 10 to 164 (b_on 1, as the bars: music.inc), from the upper ROM's b_page: LVR, in the RAM, switches
; to it and back to LPAGE around its two LDIs.
        include "rooms.inc"             ; LPOFF: page 17's free room (poc/disk2/rooms.py)
LV      equ 0xBA30                      ; the variables (the floor's, done)
lr13    equ LV                          ; R13 of A and B: 1, 0 when shifted 8 lores pixels or more
LPAL    equ 0xBB00                      ; the frame's palette, 64 bytes (index i at 2 i)
LDL0    equ 0x8640                      ; the sync's lists: from line 299 (ltr), from line 248 (the border); (not near the floor's
LDL1    equ 0x8648                      ; at 0x9360: the pad's volumes go to 0x9300 to 0x97FF)
LSW     equ 38                          ; a line's pen change starts so many us in (its writes ~47 and ~52: after the pixels, ~37,
                                        ; before the next's, ~58)
LPAD    equ 11477                       ; the pad's first frame (channel 1)
LSA     equ FRENT-64                    ; (us into line 7 when lgo starts)
        include "lgen.inc"

        macro LSWAP                     ; 15 us: the next line's pen (SP: its index x 2, pen x 2; D 0x64, H LPAL's page)
        pop bc                          ; 3
        ld l,c                          ; 1
        ld e,b                          ; 1
        ldi                             ; 5
        ldi                             ; 5
        endm

; ---- the entry: the floor's border of tick LSTART, after the tune (ltramp: block 0, page LPAGE; SP STACK, the ASIC's page in;
; line 281 to 291 by the tune's time): what must be in before line 298's end, then the HALT to ltr
lentry: ld a,0x80+LPAGE
        ld (uppage),a                   ; (the tune puts it back)
        ld a,0x80                       ; (and the Gate Array's mode: mode 0, both ROMs on)
        ld (garom),a
        ld bc,0x7F00+0x80
        out (c),c
        FCRTC 4,54                      ; the floor's border on to line 7 (its row 33 at 298 not its last)
        FCRTC 1,44
        FCRTC 12,0x00                   ; A: bank 0, its slot 0's first word
        FCRTC 13,1
        ld hl,0x1000+19                 ; the lists: PAUSE, INT, STOP
        ld (LDL0),hl
        ld hl,0x1000+70
        ld (LDL1),hl
        ld hl,0x4010
        ld (LDL0+2),hl
        ld (LDL1+2),hl
        ld hl,0x4020
        ld (LDL0+4),hl
        ld (LDL1+4),hl
        ld hl,ltr                       ; the floor's list's INT (line 298): ltr
        ld (irqgo),hl
        ei
        halt

; ---- the floor's list's INT: FRENT us into line 298, so 12 into 299 (the floor's border, its VCC 34); then frame 0 ready by line 6
ltr:    ld hl,LDL0                      ; 3: the sync's list from this line: lgo at line 7
        ld (ASIC_DMA0+8),hl             ; 5 (20 us in: far from the DMA's step at the HSYNC, ~46)
        FCRTC 7,24                      ; 14: the VSYNC at the border's line 24 (272) from here (the floor's at 272 is past)
        ld a,(ASIC_DCSR)                ; channel 2 on, its interrupt cleared; the floor's channel 0 off (the pad's from 11477), its
        and 2                           ; interrupt cleared
        or 0x54
        ld (ASIC_DCSR),a
        ld a,4                          ; (the tune keeps channel 2 on)
        ld (b_dma2),a
        FCRTC 6,0                       ; (as from B's last line: R6 30 at line 7, lgo's)
        ld hl,lgo
        ld (irqgo),hl
        ld sp,STACK
        ld hl,0
        ld (ASIC_BORDER),hl
        ld hl,LY0                       ; the sprites: 4 x 4 at the head, X x 2, Y x 1 (X: lprep's)
        ld de,16
        ld a,SPR_X2Y1
        dup 4,cy
        dup 4,cx
        ld (ASIC_SPR+8*(4*cy+cx)+2),hl
        ld (ASIC_SPR+8*(4*cy+cx)+4),a
        edup
        add hl,de
        edup
        call lprep                      ; frame 0's
        call lvols                      ; its volumes (the tune's at tick LSTART: b_on 1 from the floor)
        ei
        halt                            ; lgo

; ---- a frame: LSA us into line 7 (the border's last)
lgo:    FCRTC 6,30                      ; 14: A and B show all their rows (VCC 71 here: the border stays dark)
        BWAIT1 51-LSA-14
        FCRTC 9,7                       ; 14: rows of 8 from A's first: its value at the line's start, ~30 us from either line's
                                        ;     decision (the ASIC's at R1: line 7's to stay 1 line, line 8's to be 8; AceDL's INT
                                        ;     up to 9 us late with the pad's DMA)
        ld sp,LSWR                      ; 3
        ld d,ASIC_PAL/256               ; 2
        ld h,LPAL/256                   ; 2 (t = 8 in line 8)
        BWAIT1 LSW-8
        LSWAP                           ; line 8's: line 9's pen
        FCRTC 4,21                      ; 14: A's 22 rows (R4 by row 0's end, line 15)
        ld bc,0xBC0C                    ; 14: B's R12: bank 3
        out (c),c
        ld bc,0xBD30
        out (c),c
        BWAIT1 64-15-28
        LSWAP                           ; line 9's
        ld bc,0xBC0D                    ; 16: B's R13
        out (c),c
        inc b
        ld a,(lr13)
        out (c),a
        ld iy,lvback                    ; 4: LVR's way back
        ld a,164-10+1                   ; 2: lines 10 to 164, two volumes each
        BWAIT1 64-15-16-4-2
1:      LSWAP                           ; 15
        jp LVR                          ; 3 + 32
lvback: BWAIT1 64-15-35-4
        dec a                           ; 1
        jp nz,1B                        ; 3
        LSWAP                           ; line 165's
        ld a,184-166+1                  ; 2: lines 166 to 184
        BWAIT1 64-15-2
1:      LSWAP
        BWAIT1 64-15-4
        dec a
        jp nz,1B
        LSWAP                           ; line 185's (B's row 0)
        FCRTC 4,7                       ; 14: B's 8 rows (R4 by row 0's end, line 191)

        ld a,245-186+1                  ; 2: lines 186 to 245 (245's: the picture's last line's, 238, at 246)
        BWAIT1 64-15-14-2
1:      LSWAP
        BWAIT1 64-15-4
        dec a
        jp nz,1B
        BWAIT1 64-LSW+10                ; line 247 (B's last: its row's black line), 10 us in
        FCRTC 6,0                       ; 14: the border dark from its VCC 0 (t = 24)
        BWAIT1 51-24
        FCRTC 9,0                       ; 14: the border's rows of one: its value at line 248's start (as R9 7 at line 8)
        ld hl,LDL1                      ; 3: the sync's list from this line: lgo at line 7 (~9 us in: far from the DMA's
        ld (ASIC_DMA0+8),hl             ; 5  step at the HSYNC)
        ld a,(ASIC_DCSR)                ; 12
        and 3
        or 0x14
        ld (ASIC_DCSR),a                ; (t = 21)
        BWAIT 64+64+20-21               ; line 250, 20 us in: far from the lines' ends
        FCRTC 4,71                      ; 14: its 72 rows (R4 by row 7's end, line 255)

; ---- the border
        ld sp,STACK
        call d2frame                    ; the clock, the tune (the upper ROM: LPAGE again, uppage)
        ifdef CREDITS                   ; (the credits from tick CEN's border: poc/credits/crpart.inc)
        ld hl,(tick)
        ld de,-(CEN-1)
        add hl,de
        ld a,h
        or l
        jr nz,8F
        ld hl,0x1000+38                 ; tick CEN - 1: the list from the next frame's line 248 to INT at line 287 (crtrans)
        ld (LDL1),hl
        jr 9F
8:      dec hl
        ld a,h
        or l
        jp z,crentry
9:
        endif
        call lprep                      ; the next frame's palette, shift, sprites
        FCRTC 12,0x00                   ; A's start
        ld bc,0xBC0D
        out (c),c
        inc b
        ld a,(lr13)
        out (c),a
        call lvols
        ld hl,(tick)                    ; ticks LSTART + 3 to + 6: the pad's two lists (channel 1's: LOADs of R9, STOP) made again,
        ld de,-(LSTART+3)               ; as music_init made them: scenes since have laid their tables over the first (the floor's
        add hl,de                       ; FNP and FDLIST at 0x9300, and more): its volumes went into a broken list (the pad garbled
        ld a,h                          ; from 11477 on, ASiC's report, 2026-12-20; AceDL: 213 to 281 of 311 wrong)
        or a
        jr nz,7F
        ld a,l
        cp 4                            ; (+ 5 and + 6: channel 2's, LOADs of R10: the starfield's and the cube's stack was on them,
        jr nc,7F                        ; the credits' drum on channel C at 13057 played a broken list)
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,lrmk
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        ex de,hl
6:      ld ix,0                         ; (~1.4 ms, interrupts off: the border's work ends by its row 36 of 71)
        add ix,sp
        ld sp,hl
        ld hl,0x4020                    ; STOP
        push hl
        ld h,a                          ; LOAD R9 (R10), 0
        ld l,0
        ld b,311/8
5:      dup 8
        push hl
        edup
        djnz 5B
        dup 311-8*(311/8)
        push hl
        edup
        ld sp,ix
7:      ei
        halt                            ; lgo
        assert LSTART+6 < LPAD-1        ; (the pad's first list: filled at tick LPAD - 1)
lrmk:   defw LISTS+LSTRIDE+2*311+2 : defb 9,0           ; each list's end, its register
        defw LISTS+LSTRIDE+0x280+2*311+2 : defb 9,0
        defw LISTS+2*LSTRIDE+2*311+2 : defb 10,0
        defw LISTS+2*LSTRIDE+0x280+2*311+2 : defb 10,0

; the volumes' first (1 + 2 x 155: 311: LV1, in the RAM: the page is switched there), the lines' from and to (HL', DE'), their
; page into LVR (the bars' bcopy)
lvols:  ld a,(b_page)
        ifdef DLATE                     ; single cart: a part in an extra bank (pack.py's late) is read with it as the RAM's
        cp 0xC4                         ; configuration all the logo long (the ASIC's page covers it but in LVR): LVR's two
        jr c,1F                         ; switches the ASIC's page out and in again, the same bytes and time
        ld (ramcfg),a
        ld b,0x7F
        out (c),a
        ld hl,0x7F00+RMR2_P0
        ld (LVR+2),hl
        ld (LV1+2),hl
        ld hl,0x7F00+RMR2_P0_ASIC
        ld (LVR+13),hl
        ld (LV1+10),hl
        jr 2F
1:      ld l,a
        ld h,UROM_PORT/256
        ld (LVR+2),hl
        ld (LV1+2),hl
        ld hl,UROM_PORT+0x80+LPAGE
        ld (LVR+13),hl
        ld (LV1+10),hl
2:
        else
        ld (LVR+2),a
        ld (LV1+2),a
        endif
        exx
        ld hl,(b_src)
        ld de,(b_dst)
        exx
        jp LV1

; ---- the frame of (tick): its palette into LPAL, its pens (the first line's), the sprites' pens, the shift, the sprites' X
lprep:  ld hl,(tick)                    ; k = tick - LSTART; past LNFR (or before 0): black
        ld de,-LSTART
        add hl,de
        ld de,LNFR
        or a
        sbc hl,de
        add hl,de
        jr nc,1F
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,lfrm
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        ex de,hl
        jr 2F
1:      ld hl,LPBLACK
        xor a
2:      ld de,LPAL
        dup 64
        ldi
        edup
        ld c,a                          ; the shift: SSCR 2 sh (to 7), else R13 a word back and 2 (sh - 8)
        ld b,1
        cp 8
        jr c,3F
        sub 8
        dec b
3:      add a,a
        or 0x80                         ; (the first word under the border: the scroll's left edge shows the last line's end
        ld (ASIC_SSCR),a                ; else; that word is black, the rows' bytes 0 and 1 or the one before's last two)
        ld a,b
        ld (lr13),a
        ld l,c
        ld h,0
        add hl,hl
        ld de,48+2*LX0                  ; the sprites' X: the picture's (its byte 6 at 48), 2 a lores pixel
        add hl,de
        ld de,32
        dup 4,cx
        ld (ASIC_SPR+8*cx),hl
        ld (ASIC_SPR+8*cx+32),hl
        ld (ASIC_SPR+8*cx+64),hl
        ld (ASIC_SPR+8*cx+96),hl
        add hl,de
        edup
        ld hl,0
        ld (ASIC_PAL),hl
        LSETP                           ; pens 1 to 15, the sprites' (lgen.inc)
        ret

        include "lg17.inc"
