; Disk 2's first scene, part two: the bars (README.md), in the WELCOME scroller's page (welcome.asm includes this).
; Each scan line 0 to 255 is a CRTC frame of its own (R4 = 0, R9 = 0): it shows the row whose address was written in the line before,
; in pen 1, whose colour was written in that line's blank.  Rows (built at the start): 88, row n mode 0 pixels 88 - n to 87 + n,
; 22 in the first 2 KB of each bank, the only part a line with RA 0 shows.  A frame is a list of runs (runs.py): count, row, colours.
; The CPU counts each line's time itself, interrupts off: on the GX4000 the sound DMA takes none of it (HW-146), so a line is 64 us
; of code whatever the tune does.  One sync a frame: the raster interrupt at line 310 (the border frame's line 54), which no DMA
; delays (a DMA channel's INT comes 2 to 11 us late there: HW-142, the bars' late colours HW-143).  Each line, BTC us in:
;   the next line's colour; then a run goes on: two of the tune's sample volumes into its DMA list (music.inc's copy, BARSDMA) and
;   the colour after; or a new run: its count, its row (R12, R13), its colours
; Lines 256 to 311 are one ordinary frame of 7 rows, its VSYNC at line 272, as the scroller's (the OSSC keeps its picture: HW-137).
; In it: the tune; the next frame's runs into RAM (from the bars' pages, the upper ROM: in the
; lines it holds the tune's samples); its lines 0 and 1 worked out; then HALT until the raster interrupt at line 310, so that line 0
; starts in time whatever the tune took.
; From tick BSETUP: the screen all purple, the rows built, the colours copied (runs.py's HOLES); the tune by the interrupt.  At BT0 - 2
; the tune is played at line BFIRSTL; that frame's raster interrupt at line 255 is the first sync.
BT0     equ 1219                        ; the tick after which the bars' frame 0 shows (bars.py: made at 1218, shown in the next)
BSETUP  equ 1211                        ; (the scroller is all purple from 1211: its star gone; the setup takes 4.7 frames,
                                        ; measured, and must end before line BFIRSTL of BT0 - 2)
BTC     equ 44                          ; each line's step: the next line's colour written so many us into it (CRTC char BTC + 8;
                                        ; it lands 4 to 6 us later, between the line's last pixel, char ~46, and the next's first, ~66)
BRENT   equ 49                          ; (measured: CRTC char 57 of line 310; bline0 at char 9 of line 0, as before) the raster
                                        ; interrupt's handler starts so many us into its line
BSYNC   equ 2*64+1-BRENT-6-4-3-3        ; bsync: to line 0, 1 us in
NLINES  equ 254                         ; the lines' steps: lines 0 to 253
BFIRSTL equ 200                         ; the first frame's tune: at this line, well before its sync at 255
BSYNCL  equ 54                          ; the border frame's line 54: line 310
BSINK   equ 0x0800                      ; RAM no one uses (under the lower ROM): where the lines' copies go when done
BIVR    equ 0x60                        ; the raster interrupt's vector: BTAB + 6 (but any slot: all the same)
BGA     equ 0x80                        ; mode 0, both ROMs
BVARS   equ D2SID+0x30
b_on    equ BVARS                       ; the display copies the volumes (music.inc)
b_src   equ BVARS+1                     ; the volumes' next frame: from, to, page
b_dst   equ BVARS+3
b_page  equ BVARS+5
bptr    equ BVARS+6                     ; the next frame's runs: where, page
bpage   equ BVARS+8
bcol    equ BVARS+11                    ; line 1's colour
bnext   equ BVARS+13                    ; the runs from line 2
bcnt    equ BVARS+15                    ; and the count
b_dma2  equ BVARS+16                    ; channel 2's bit in the DCSR, as the tune writes it (music.inc)
BTAB    equ (BVARS&0xFF00)+BIVR         ; IM 2's table (I = its page)
BREC    equ BTAB+0x20                   ; the frame's runs, made 8 bytes each: 31 at most (runs.py's RUNS)
BSCR    equ BREC+0x100                  ; where the volumes go before the first list (622 bytes)
        assert b_dma2 < BTAB && BTAB+8 <= BREC
        assert BTC >= 34 && BTC <= 52 && BSYNC > 0
        assert BSCR+622 <= 0xB800

        macro BWAIT1 n                  ; n us, n < 1021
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
        macro BWAIT n                   ; n us (B destroyed)
        dup (n)/1000
        BWAIT1 1000
        edup
        BWAIT1 (n)%1000
        endm
        macro BCRTC r,v                 ; 14 us
        ld bc,0xBC00+(r)
        out (c),c
        ld bc,0xBD00+(v)
        out (c),c
        endm

        macro BSETV                     ; HL -> every slot of IM 2's table
        ld (BTAB),hl
        ld (BTAB+2),hl
        ld (BTAB+4),hl
        ld (BTAB+6),hl
        endm

        macro BMA                       ; DE = a row -> R12, R13 (for the CRTC's next frame); not a call: SP may be the runs
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),d
        dec b
        inc c
        out (c),c
        inc b
        out (c),e
        endm

; ---- from the scroller's loop, at BSETUP
        macro BDG n                     ; (SDIAG: the step reached, as stars.asm's SDG; kernel.inc shows it after a restart)
        ifdef SDIAG
        ld a,n
        ld (SDIAGM+4),a
        endif
        endm
bsetup: call zdone                      ; (the extra RAM's runs all in: welcome.asm's zfill)
        di
        ifdef SDIAG
        ld hl,'D'+'S'*256
        ld (SDIAGM),hl
        ld hl,'R'+'T'*256
        ld (SDIAGM+2),hl
        endif
        BDG 7                           ; magenta: the bars being made ready
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,ASIC_PAL                  ; all pens purple (the border stays black), no sprites, no split
        ld b,16
1:      ld (hl),PURPLE&255
        inc hl
        ld (hl),PURPLE>>8
        inc hl
        djnz 1B
        xor a
        ld (ASIC_SPR+4),a
        ld (ASIC_SPR+12),a
        ld (ASIC_SPR+20),a
        ld (ASIC_SPLT),a
        ld a,SCROLLX
        ld (ASIC_SSCR),a
        ld a,255
        ld (ASIC_PRI),a
        ld a,RMR2_P0
        call rm_set
        ld hl,bsirq
        ld (irqgo),hl
        ld a,BGA
        ld (garom),a
        ld a,BPG0
        ld (uppage),a
        ld bc,0x7F00+BGA
        out (c),c
        ld b,UROM_PORT/256
        out (c),a
        ei
; the rows: each half of 44 bytes from a template, its word 0 under the border
        ld c,1                          ; n
2:      ld a,c                          ; its address: bank (n - 1) / 22, (n - 1) mod 22 rows of 90 bytes
        dec a
        ld b,0
3:      cp 22
        jr c,4F
        sub 22
        inc b
        jr 3B
4:      ld hl,2                         ; its byte 2: 2 + 90 a
        ld de,90
        or a
        jr z,1F
5:      add hl,de
        dec a
        jr nz,5B
1:      ld a,b                          ; + the bank
        rrca
        rrca
        add a,h
        ld h,a
        ex de,hl
        push bc
        ld a,c                          ; m = n / 2
        srl a
        ld hl,btl                       ; left: btl[m ..], or btlo for n odd
        jr nc,1F
        ld hl,btlo
1:      push af
        add a,l
        ld l,a
        jr nc,6F
        inc h
6:      ld bc,44
        ldir
        pop af                          ; right: btr[44 - m ..], btro for n odd
        ld hl,btr
        jr nc,7F
        ld hl,btro
7:      neg
        add a,44
        add a,l
        ld l,a
        jr nc,8F
        inc h
8:      ld c,44
        ldir
        pop bc
        inc c
        ld a,c
        cp ROWS+1
        jr nz,2B
; the colours into the holes: (address, length, bytes)..., 0
        ld hl,0xC000
9:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        jr z,10F
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ldir
        jr 9B
10:     ld hl,BFIRST                    ; (the first frames in the extra RAM: welcome.asm's zfill unpacked them)
        ld (bptr),hl
        ld a,0xC4
        ld (bpage),a
        xor a
        ld (b_on),a
        ld (b_dma2),a
        ld hl,0xC000
        ld (b_src),hl
        ld hl,BSCR
        ld (b_dst),hl
        ld a,BPG0
        ld (b_page),a
; to tick BT0 - 2, then the tune at line 248 of the next frame, without its copy
11:     ld hl,(tick)
        ld de,BT0-2
        or a
        sbc hl,de
        jr c,11B
        di
        ld hl,bfirsti
        ld (irqgo),hl
        ld a,RMR2_P0_ASIC
        call rm_set
        ld a,BFIRSTL
        ld (ASIC_PRI),a
        ld a,RMR2_P0
        call rm_set
        ld a,1
        ld (b_on),a
        ei
12:     ld hl,(tick)                    ; (its interrupt: the tick is BT0 - 1)
        ld de,BT0-1
        or a
        sbc hl,de
        jr c,12B
; from here IM 2, one source: the raster interrupt, every slot the same handler whatever vector the ASIC drives
; (docs/TESTPLAN-DISK2.md); this frame's at line 255 the first sync
        di
        ld a,RMR2_P0_ASIC
        call rm_set
        ld a,255
        ld (ASIC_PRI),a
        ld a,BIVR
        ld (ASIC_IVR),a
        ld a,BTAB/256
        ld i,a
        ld hl,bsync1
        BSETV
        BDG 8                           ; cyan: IM 2 from here
        im 2
        call bempt                      ; an empty frame first
        ld sp,BREC
        ld a,1
        ld iy,bf1
        jp bstep
bf1:    ld (ASIC_PAL+2),bc
        BMA
        ld iy,bf2
        jp bstep
bf2:    ld (bnext),sp
        ld sp,STACK
        ld (bcnt),a
        ld (bcol),bc
        ld iy,(bcol)
        call bcopy
        ei
        halt                            ; to line 255: bsync1

bsirq:  call d2frame                    ; the interrupt while it is made ready: at line 255
        jp irqend
bfirsti: call d2frame                   ; at line BFIRSTL, the frame before the first
        jp irqend
; the volumes' copy for the lines, and their page
bcopy:  ld a,(b_page)
        ld b,UROM_PORT/256
        out (c),a
        exx
        ld hl,(b_src)
        ld de,(b_dst)
        ld bc,311
        ldi                             ; (so that the lines copy them by two: they copy at least 2 x 223)
        inc de
        exx
        ret
; the next line (not timed; SP = the runs, A its count): DE its row, BC its colour; back by IY
bstep:  dec a
        jr nz,1F
        pop af
        pop de
        pop bc
        pop hl
        jp (iy)
1:      ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        jp (iy)

; ---- the sync: the raster interrupt at line 310 (the border frame's line 54), or at line 255 before the first frame (bsync1)
bsync1: BWAIT (310-255)*64              ; (to where bsync would start)
bsync:  ld sp,(bnext)                   ; 6
        ld a,(bcnt)                     ; 4
        ld ixl,NLINES                   ; 3: the lines' steps
        BWAIT BSYNC
        jp bline0                       ; 3
; ---- line 0, 1 us in: the lines' frames from here; line 1's row and colour (DE, IY); then line 0's step from its colour on
bline0: ld bc,0xBC09                    ; 24: R9 = 0, R4 = 0
        out (c),c
        inc b
        out (c),0
        dec b
        ld c,4
        out (c),c
        inc b
        out (c),0
        BMA                             ; 23: line 1's row
        ld (ASIC_PAL+2),iy              ; 6: its colour (written 48 us in)
; line 0's step from after its colour (bl1's, on to line 1's step at BTC + 64)
        dec a                           ; 1
        jr z,b0nw                       ; 2 / 3
        exx                             ; 18
        ldi
        inc de
        ldi
        inc de
        jp po,b0done
        dup 6                           ; 9
        nop
        edup
        jp b0back
b0done: ld de,BSINK
        ld bc,0x8000
        jp b0back
b0back: exx                             ; 9
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        dec ixl                         ; (54 + 39) 2
        BWAIT1 BTC+64-54-39-2-3
        jp bl                           ; 3
b0nw:   pop af                          ; 6
        pop de
        BMA                             ; 23: R12 from about 12 us into line 1
        pop de                          ; 6
        pop hl
        dec ixl                         ; (54 + 39) 2
        BWAIT1 BTC+64-54-39-2-3
        jp bl                           ; 3
; ---- the step of line L (0 to 253), BTC us into it, 64 us each whichever way: line L + 1's colour (DE); a run goes on: two
; volumes, line L + 2's colour into DE; a new run: its count, its row into R12 and R13 (written from about 17 us into line L + 1:
; the CRTC takes it at line L + 2's start), its first colour into DE, where its next are into HL
bl:     ld (ASIC_PAL+2),de              ; 6
        dec a                           ; 1
        jr z,bnw                        ; 2 / 3
        exx                             ; 18: two volumes
        ldi
        inc de
        ldi
        inc de
        jp po,bvdone
        dup 6                           ; 9: as bvdone
        nop
        edup
        jp bvback
bvdone: ld de,BSINK                     ; the frame's 311 copied: the rest where they do no harm
        ld bc,0x8000
        jp bvback
bvback: exx                             ; 9
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        dec ixl                         ; (45) 2
        jp z,blend                      ; 3
        BWAIT1 64-45-2-3-3
        jp bl                           ; 3
bnw:    pop af                          ; 6: the run's count, row
        pop de
        BMA                             ; 23
        pop de                          ; 6: its first colour, where its next are
        pop hl
        dec ixl                         ; (45) 2
        jp z,blend                      ; 3
        BWAIT1 64-45-2-3-3
        jp bl                           ; 3
blend:  BWAIT1 64-45-2-3                ; line 254, BTC us in
; ---- line 254, BTC us in: line 255's colour, the border's frame
blast:  ld (ASIC_PAL+2),de              ; 6
        di
        ld sp,STACK                     ; 3
        BWAIT 50-15+58-BTC              ; (measured: blast at char 58 + 8 of the line as before)
        BCRTC 6,0                       ; line 255, about 50 us in (past its pixels): not shown from line 256
        BWAIT 64+3-50
        BCRTC 9,7                       ; line 256, about 3 us in: a frame of 7 rows of 8 lines, its VSYNC at row 2 (line 272)
        BCRTC 4,6
        BCRTC 7,2
        ld a,BSYNCL                     ; the next sync: line 310
        ld (ASIC_PRI),a
        ld hl,bsync
        BSETV
; ---- the border
bborder:
        ifdef STARS                     ; the starfield's (poc/stars) from tick SEXIT: before the tune, so that it switches the CRTC
        ld hl,(tick)                    ; while this frame's VSYNC is still ahead (the tune and its volumes' copy after: a 56-line
        ld de,SEXIT-1                   ; frame otherwise, docs/TESTPLAN-DISK2.md)
        or a
        sbc hl,de
        jp nc,sexit
        endif
        call d2frame                    ; the clock, the tune
        BCRTC 6,1                       ; (past this frame's row 1: shown from the next)
        ld hl,(tick)                    ; the frame to show: tick - BT0
        ld de,-BT0
        add hl,de
        ld de,bempty
        bit 7,h
        jr nz,3F
        ld de,BFRAMES
        or a
        sbc hl,de
        ld de,bempty
        jr nc,3F
        ld a,(bpage)                    ; its runs into RAM (from an extra bank at 0x4000, or a page at 0xC000)
        call brmap
        ld hl,(bptr)
        ld a,(hl)
        or a
        jr nz,2F
        call bnextp
        ld a,(hl)
2:      inc hl                          ; its runs (5 bytes) as the lines take them (8): 0, the count, R13, R12, the first colour,
        ld ixl,a                        ; where the next is
        ld de,BREC
4:      xor a
        ld (de),a
        inc de
        ldi
        ldi
        ldi
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld h,b
        ld l,c
        ldi
        ldi
        ex de,hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ex de,hl
        pop hl
        dec ixl
        jr nz,4B
        ld (bptr),hl
        call bunmap
        ld de,BREC
3:      ld hl,BREC
        or a
        sbc hl,de
        call nz,bempt
        ld sp,BREC
        ld a,1
        ld iy,bb1
        jp bstep
bb1:    ld (ASIC_PAL+2),bc              ; line 0's (now the border)
        BMA
        ld iy,bb2
        jp bstep
bb2:    ld (bnext),sp
        ld sp,STACK
        ld (bcnt),a
        ld (bcol),bc
        ld iy,(bcol)
        call bcopy
bhalt:  ei
        halt                            ; to line 310: bsync

; A = the runs' bank (0xC4 to 0xC7: the extra RAM at 0x4000, the ASIC's page out) or page (0x80 + n at 0xC000) in -> HL its start
brmap:   cp 0xC4
        jr c,1F
        ld bc,0x7F00+RMR2_P0
        out (c),c
        out (c),a
        ld hl,0x4000
        ret
1:      ld b,UROM_PORT/256
        out (c),a
        ld hl,0xC000
        ret
; the next bank (after 0xC7: the raw frames' first page, BRAWA) or page in -> HL its first frame
bnextp: call bunmap
        ld a,(bpage)
        cp 0xC7
        jr nz,1F
        ld a,BPG0+BRAW
        ld (bpage),a
        call brmap
        ld hl,BRAWA
        ret
1:      inc a
        ld (bpage),a
        jr brmap
; the RAM's first 64 KB and the ASIC's page again (after an extra bank)
bunmap: ld a,(bpage)
        cp 0xC4
        ret c
        ld bc,0x7FC0
        out (c),c
        ld c,RMR2_P0_ASIC
        out (c),c
        ret
bempt:  ld hl,bempty
        ld de,BREC
        ld bc,8
        ldir
        ret
; an empty frame: 256 lines of row 1 in the paper's colour
bempty: defb 0,0
        defw BROW1,BPAPC,BPAPER+2
; the rows' halves: left from btl + n / 2 (btlo for n odd), right from btr + 44 - n / 2 (btro)
btl:    ds 44,0
        ds 44,0xC0
btlo:   ds 43,0
        defb 0x40
        ds 44,0xC0
btr:    ds 44,0xC0
        ds 44,0
btro:   ds 44,0xC0
        defb 0x80
        ds 43,0
ROWS    equ 88
