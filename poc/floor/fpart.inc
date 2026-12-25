; ---- disk 2's chequered floor (poc/floor, fgen.py): block 1's page FPAGE (its free room) as the upper ROM, from SINEDOTS's end
; (page 0's fentry0).  Option A (ASiC's, 2026-12-19): each pair of lines a CRTC frame of its own (R9 1, R4 0), its row (R12,
; R13) written in the pair before, its two pens in the blank before it; the Z80 works the pairs out as the original works its lines.
; The frame: 139 pairs from line 299 to 264 (the original's lines 28 to 305), then a frame of 34 lines (265 to 298, R9 0, R4 33,
; its VSYNC at 272 as every scene's) for the tune.  Mode 1, R1 45, the first word under the border (the soft scroll's bit 7).
; The pairs, each a step of 128 us, interrupts off (fs_v: one of 10 copies, by the row's family and parity): the next pair's two
; lines (SP: the sine read two a line, BC: one a line; HL: the row counter, negated), its colour, its row into R12 and R13, the
; pens.  The row counter's new row: the next copy.  Then black steps (fblk) to pair 138; pair 139 black: ftr, the border frame.
; In it (fborder): the tune, the next frame's start and its pairs 0 and 1; HALT to the sync at the border's line 33
; (fsync): pair 0 from line 299.  No drum plays in the floor's ticks (no drum list: tools/test_floor.py): the drums' volumes are
; not copied (b_on 1: the tune leaves them to the display, which skips them).  So the sync is the drums' channel, 0: the ASIC serves
; the channels in turn, and AceDL put channel 2's INT 9 us later in frames where the SID voice's channel 1 wrote the AY on that line
; (ticks 10809 to 11456, a flash each time; ASiC saw them, 2026-12-20); channel 0's comes first.
FPAGE   equ PG1_11
FPOFF   equ 9952                        ; (page 11's free room: tools/build_welcome.sh)
FTPAGE  equ PG1_21
FTOFF   equ 13684                       ; (page 21's: the tables, fl21.bin)
FRB1PG  equ PG1_19                         ; bank 1's rows: page 19's free room, bank 3's last 1024 bytes page 17's (build_welcome.sh)
FRB1OFF equ 13824
FRB3PG  equ PG1_17
FRB3OFF equ 15360
FRR     equ 0xB400                      ; RAM (bank 2): the sine backwards + 8 (FRRLEN)
FV      equ 0xBA30                      ; the variables
FROWLO  equ 0xBB00                      ; R13 by v's low byte, then R12
FROWHI  equ 0xBC00
FCODE   equ 0xBD00                      ; the timed code (768 bytes)
FNP     equ 0x9300                      ; the pairs shown by n (FNPN of them; then FNSHOW)
FTMP    equ 0x5000                      ; (bank 1, the setup's: the sine, the shades, the colours)
FPRI    equ 255                         ; (PRI not 0: no Gate Array interrupts; 255 never met in these frames)
FDLIST  equ 0x9360                      ; the sync: channel 0's list, PAUSE FDP, INT, STOP: its INT at line 298, from line 265
                                        ; (+ 6: channel 2's twin in the last frame, PAUSE FDP, NOP, STOP)
        ifndef FDP
FDP     equ 33
        endif
FPEN    equ 40                          ; the pens' first write starts so many us into a pair's last line (lands at ~45 and ~51:
                                        ; after the line's pixels, ~38, before the next's, ~58: bars.asm's BTC)
        ifndef FRENT
FRENT   equ 76                          ; the sync's handler (irqgo's) starts so many us into line 298 (AceDL 2 more, as HW-142)
        endif
        assert FRR+FRRLEN <= FV && (FRR&1023) == 0 && FV+0xD0 <= FROWLO

        include "fgen.inc"

fk5     equ FV                          ; the frame's start: k5, k6 (fgen.py)
fk6     equ FV+2
fpp     equ FV+4                        ; its parity bit: fpar's byte, the bit
fpm     equ FV+6
fsp     equ FV+8                        ; step 1's SP, BC, HL
fbc     equ FV+10
fnd     equ FV+12
fr1     equ FV+14                       ; pair 1's R13, R12
fcnt    equ FV+16                       ; the steps with a pair shown (A')
fnblk   equ FV+17                       ; the black steps
fop0    equ FV+21                       ; a pair's pens (pair 1's for fsync)
fop1    equ FV+23
fready  equ FV+27                       ; the setup done (fidle: then the entry)
fns     equ FV+28                       ; n (its low byte) of the start in fk5, fk6, fpp, fpm
fcpp    equ FV+29                       ; the logo's copy (lgen.py's plan, block 1's page LCPPG): the next entry's page byte
fnxtn   equ FV+31                       ; minus its tick
flcpo   equ FV+33                       ; the copy's page byte: 0x80 + block 0's page, bit 6 a sink (DE' LSINK each frame)
fpar    equ FV+0x40                     ; the frames' parities (fl21.bin's)
        assert fpar+(FKEND-FKS+7)/8 <= FV+0xD0

        macro FCRTC r,v                 ; 14 us
        ld bc,0xBC00+(r)
        out (c),c
        ld bc,0xBD00+(v)
        out (c),c
        endm

; ---- a step (variant v: the family's colour page, the pen with the colour, the pen black; itself, the next)
        macro FSTEP fpg,pcol,pzer,self,next
        pop de                          ; 3: line A: v = R[k6] + R[k5] (CY: its bit 8)
        ld a,(bc)                       ; 2
        inc bc                          ; 2
        add a,e                         ; 1
        ld e,a                          ; 1
        ld a,0                          ; 2
        adc a,a                         ; 1
        ld d,a                          ; 1
        add hl,de                       ; 3: the counter (16)
        ld d,fpg                        ; 2: its colour
        ld a,(de)                       ; 2
        ld ixl,a                        ; 2
        inc d                           ; 1
        ld a,(de)                       ; 2
        ld ixh,a                        ; 2 (11)
        ld d,FROWHI/256                 ; 2: its row
        ld a,(de)                       ; 2
        exx                             ; 1
        ld bc,0xBC0C                    ; 3
        out (c),c                       ; 4
        inc b                           ; 1
        out (c),a                       ; 4
        exx                             ; 1
        dec d                           ; 1
        ld a,(de)                       ; 2
        exx                             ; 1
        dec b                           ; 1
        inc c                           ; 1
        out (c),c                       ; 4
        inc b                           ; 1
        out (c),a                       ; 4 (33)
        exx                             ; 1
        exx                             ; 1: the logo's copy (poc/logo/lgen.py): 2 bytes from the upper ROM (the drums'
        ldi                             ; 5  volumes were here: none play in the floor's ticks)
        ldi                             ; 5
        exx                             ; 1
        nop
        nop
        pop de                          ; 3: line B
        ld a,(bc)                       ; 2
        inc bc                          ; 2
        add a,e                         ; 1
        ld e,a                          ; 1
        ld a,0                          ; 2
        adc a,a                         ; 1
        ld d,a                          ; 1
        add hl,de                       ; 3 (16: t = 91)
        ex af,af'                       ; 1: the pairs shown
        dec a                           ; 1
        jp z,fx                         ; 3 (t = 96)
        ex af,af'                       ; 1
        bit 7,h                         ; 2: a new row?
        jr z,.nr                        ; 2 / 3
        dup 7
        nop
        edup
        dup 5                           ; (t = 108)
        nop
        edup
        ld (pcol),ix                    ; 6: the pens (t = 113)
        ld (pzer),iy                    ; 6
        jp self                         ; 3 (t = 128)
.nr:    ld de,-FNDROW                   ; 3
        add hl,de                       ; 3
        dup 5
        nop
        edup
        ld (pcol),ix
        ld (pzer),iy
        jp next
        endm

; ---- one pair worked out in the border, as a step does (untimed): BC = k5's address, IX = k6's, HL the counter, IYL the row's
; family and parity -> its pens to pa (pen 0) and pb (pen 1), its row (R13, R12) to fr1; BC, IX, HL, IYL on to the next pair
        macro FPAIR pa,pb,now
        ld a,(bc)                       ; line A: v = R[k6] + R[k5]
        inc bc
        add a,(ix+0)
        ld e,a
        ld a,0
        adc a,a
        ld d,a
        add hl,de
        push hl
        ld d,iyh                        ; its colour: the family's page (IYH), v's low byte
        ld a,(de)
        ld l,a
        inc d
        ld a,(de)
        ld h,a
        ld a,iyl
        rra
        jr c,1F
        ld (pb),hl                      ; an even row: pen 0 black
        ld hl,0
        ld (pa),hl
        jr 2F
1:      ld (pa),hl                      ; odd: pen 1 black
        ld hl,0
        ld (pb),hl
2:      ld d,FROWHI/256                 ; its row
        ld a,(de)
        if now
        exx                             ; (pair 0's: to the CRTC now)
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),a
        dec b
        inc c
        out (c),c
        inc b
        exx
        dec d
        ld a,(de)
        exx
        out (c),a
        exx
        else
        ld (fr1+1),a
        dec d
        ld a,(de)
        ld (fr1),a
        endif
        pop hl
        ld a,(bc)                       ; line B
        inc bc
        add a,(ix+2)
        ld e,a
        ld a,0
        adc a,a
        ld d,a
        add hl,de
        ld de,4
        add ix,de
        bit 7,h
        jr nz,3F
        ld de,-FNDROW                   ; a new row: the next family and parity, its colour page
        add hl,de
        ld a,iyl
        inc a
        cp 10
        jr c,4F
        xor a
4:      ld iyl,a
        add a,fvpg&255
        ld e,a
        ld d,fvpg/256
        ld a,(de)
        ld iyh,a
3:
        endm

; ---- from page 0's fentry0 (SINEDOTS's end; this page in, the interrupt sdidle's: the tune at line 255)
fsetup: di
        ld sp,STACK
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,fram                      ; the RAM code
3:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        jr z,4F
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ldir
        pop hl
        inc hl
        inc hl
        jr 3B
4:      ld hl,fidle                     ; the tune by the interrupt, from RAM
        ld (irqgo),hl
        xor a
        ld (fready),a
        ei
        ld hl,FTOFF+0xC000+FD_RLO       ; page 21's tables: the rows' R13, R12
        ld de,FROWLO
        ld bc,512
        ld a,0x80+FTPAGE
        call fcpy
        ld hl,FTOFF+0xC000+FD_RR        ; the sine backwards + 8 (fgen.py's rr)
        ld de,FRR
        ld bc,FRRLEN
        ld a,0x80+FTPAGE
        call fcpy
        ld hl,FTOFF+0xC000+FD_NP        ; the pairs shown
        ld de,FNP
        ld bc,FNPN
        ld a,0x80+FTPAGE
        call fcpy
        ld hl,FTOFF+0xC000+FD_PAR       ; the parities
        ld de,fpar
        ld bc,FD_LEN-FD_PAR
        ld a,0x80+FTPAGE
        call fcpy
        ld hl,FTOFF+0xC000+FD_SH        ; the shades, the families' colours: bank 1 for the next
        ld de,FTMP
        ld bc,256
        ld a,0x80+FTPAGE
        call fcpy
        ld hl,FTOFF+0xC000+FD_FAM
        ld de,FTMP+256
        ld bc,110
        ld a,0x80+FTPAGE
        call fcpy
fsu_fam:
; the families' colours by v's low byte: page lo, page + 1 hi (HL: the shades, L = E; BC: the family's colours, their page B)
        ld ix,ffpg
        ld iyl,5
        ld iyh,0                        ; the family's colours' low byte (FTMP + 256 + 22 f)
7:      ld d,(ix+0)
        ld e,0
        ld h,FTMP/256
        ld b,FTMP/256+1
8:      ld l,e
        ld a,(hl)                       ; its shade
        add a,a
        add a,iyh
        ld c,a
        ld a,(bc)
        ld (de),a
        inc c
        ld a,(bc)
        inc d
        ld (de),a
        dec d
        inc e
        jr nz,8B
        ld a,iyh
        add a,22
        ld iyh,a
        inc ix
        dec iyl
        jr nz,7B
fsu_rows:
; the rows: each bank's 2 KB from the ROM (fgen.py's banks: page 11's, 19's, 17's) to RA 0's and again to RA 1's
        ld ix,frcp
9:      ld a,(ix+0)                     ; its page (0: the end)
        or a
        jr z,12F
        ld l,(ix+1)
        ld h,(ix+2)
        ld e,(ix+3)
        ld d,(ix+4)
        ld c,(ix+5)
        ld b,(ix+6)
        push af
        push hl
        push de
        push bc
        call fcpy16
        pop bc
        pop de
        pop hl
        pop af
        set 3,d
        call fcpy16
        ld bc,7
        add ix,bc
        jr 9B
12:
fsu_end: ld hl,FRR+((1-FI5)&1023)         ; the first frame's start (its addresses)
        ld (fk5),hl
        ld hl,FRR+((2-FI6)&1023)
        ld (fk6),hl
        ld hl,fpar
        ld (fpp),hl
        ld a,0x80
        ld (fpm),a
        xor a
        ld (fns),a
        di
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,ASIC_PAL                  ; all black, no split, the first word under the border
        ld b,34
13:     ld (hl),0
        inc hl
        djnz 13B
        xor a
        ld (ASIC_SPLT),a
        ld a,0x80
        ld (ASIC_SSCR),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        FCRTC 1,45
        ld a,1                          ; the tune leaves the drums' volumes to the display (music.inc's BARSDMA): none play
        ld (b_on),a                     ; in the floor's ticks, the floor skips them
        xor a
        ld (b_dma2),a
        ld hl,0x1000+FDP
        ld (FDLIST),hl
        ld hl,0x4010
        ld (FDLIST+2),hl
        ld hl,0x4020
        ld (FDLIST+4),hl
        ld (FDLIST+10),hl
        ld hl,0x1000+FDP                ; its twin for channel 2 in the last frame: PAUSE FDP, NOP, STOP, no INT of its own.  With
        ld (FDLIST+6),hl                ; both INTs on one line, AceDL served channel 2's ~9 us later, inside ltr; ltr's DCSR write
        ld hl,0x4000                    ; cleared its flag but AceDL kept the Z80's request: ltr's EI took it at once, lgo came two
        ld (FDLIST+8),hl                ; lines early and the logo's frames were garbled (ASiC's report, 2026-12-23; FINDINGS A10)
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        xor a
        ld (ASIC_DMA0+2),a              ; (channel 0's prescaler 0: a line a step; channel 2's too, the logo's sync lists then)
        ld (ASIC_DMA0+10),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,0xC000+LCPOFF+2           ; the logo's copy: its plan's first entry (its tick 1)
        ld (fcpp),hl
        ld hl,-1
        ld (fnxtn),hl
        ld a,1
        ld (fready),a                   ; (fidle: the entry from the next interrupt)
        ei
        jr $

frcp:   defb 0x80+FPAGE                 ; the rows' copies: page, from, to, bytes (16 at a time)
        defw frb0,0x0000,FRB0LEN
        defb 0x80+FPAGE
        defw frb2,0x8000,FRB2LEN
        defb 0x80+FPAGE
        defw frb3a,0xC000,1008
        defb 0x80+FRB1PG
        defw 0xC000+FRB1OFF,0x4000,FRB1LEN
        defb 0x80+FRB3PG
        defw 0xC000+FRB3OFF,0xC000+1008,1024
        defb 0
        assert FRB0LEN%16 == 0 && FRB1LEN%16 == 0 && FRB2LEN%16 == 0
ffpg:   defb 0x90,0x98,0xA0,0xA8,0xB0   ; the families' colour pages (their order in floor.py's FAM)
fslots: defw 0x0000
        defb 23
        defw 0x4000
        defb 23
        defw 0xC000
        defb 23
        defw 0x8000
        defb 8
        defw 0
        defb 0
        assert FNP%256 == 0 && FNPN <= 256 && FNP+FNPN <= FDLIST
        assert (fsv&255) <= 256-20 && (fvpg&255) <= 256-10
fsv:    defw fs0,fs1,fs2,fs3,fs4,fs5,fs6,fs7,fs8,fs9
fvpg0   equ 0x90
fvpg:   defb 0x90,0x98,0xA0,0xA8,0xB0,0x90,0x98,0xA0,0xA8,0xB0

; ---- the border (from ftr2, untimed; this page in): the tune, the next frame
fborder:
        ld sp,STACK
fb_t0:  call d2frame                    ; the clock, the tune
fb_t1:  ld hl,(tick)                    ; the frame: n = tick - FK0 - FKS, 0 to FKEND - FKS (else black)
        ld de,-FK0-FKS
        add hl,de
        ld b,h
        ld c,l
        ld de,-(FKEND-FKS+1)
        add hl,de
        jp c,fblack
        ifdef LOGO                      ; (the logo's checks: only in the last frame and the black ones, 23 us less in the floor's)
        ld a,h                          ; tick LSTART - 1, the floor's last frame (HL -1): its list's twin on channel 2 as well, so
                                        ; channel 2 is where the logo's ltr has always found it
        and l                           ; (enabled, at its list's STOP): the logo's first list starts on the same line (with
        inc a                           ; channel 2 off, konCePCja started it a line apart and the logo's frames came out a line off)
        jr nz,1F
        assert LSTART-1 == FK0+FKEND
        ld a,0x55
        ld (ftr2or+1),a
        ld hl,FDLIST+6                  ; (the twin, the setup's)
        ld (ASIC_DMA0+8),hl
        ld a,5                          ; (the tune keeps both on)
        ld (b_dma2),a
1:
        endif
3:      ld a,(fns)                      ; the start's frame up to n (one a frame; more if the floor began late)
        cp c
        jr z,19F
        ld hl,(fpp)                     ; from the last frame's start: k5 - 9, k6 + 8 (7 if it ended on an odd row: fpar's bit)
        ld a,(fpm)
        and (hl)
        ld de,8
        jr z,4F
        dec e
4:      ld hl,(fk6)
        add hl,de
        ld a,h
        and 3
        or FRR/256
        ld h,a
        ld (fk6),hl
        ld hl,(fk5)
        ld de,-9
        add hl,de
        ld a,h
        and 3
        or FRR/256
        ld h,a
        ld (fk5),hl
        ld hl,fpm
        rrc (hl)
        jr nc,5F
        ld hl,(fpp)
        inc hl
        ld (fpp),hl
5:      ld hl,fns
        inc (hl)
        jr 3B
19:
fb_n:   ld a,b                          ; pairs shown: min(139, (4 + 3 n) / 2), from FNP
        or a
        jr nz,20F
        ld a,c
        cp FNPN
        jr nc,20F
        ld h,FNP/256
        ld l,c
        ld a,(hl)
        jr 21F
20:     ld a,FNSHOW
21:     ld (fcnt),a
        neg
        add a,FNSHOW
        ld (fnblk),a
        ld bc,(fk5)                     ; (addresses in FRR: 1024-aligned)
        ld ix,(fk6)
        ld hl,FND0
        ld iy,0x0000+fvpg0*256          ; (IYL: the row's family and parity, 0 to 9; IYH: its colour page)
fb_c0:  FPAIR ASIC_PAL,ASIC_PAL+2,1     ; pair 0: its pens now, its row now
fb_p0:  FPAIR fop0,fop1,0                 ; pair 1: by fsync
fb_c1:  ld (fbc),bc
        ld (fnd),hl
        ld (fsp),ix
        ld a,iyl                        ; step 1's copy
        add a,a
        add a,fsv&255
        ld l,a
        ld h,fsv/256
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,(fcnt)
        dec a
        jr 23F
fblack:
        ifdef LOGO
        ld hl,(tick)                    ; the floor's frames done: the KEFRENS logo (poc/logo, block 0)
        ld de,-LSTART
        add hl,de
        ld a,h
        or l
        jp z,ltramp
        assert LSTART == FK0+FKEND+1
        endif
        ld de,0                         ; a black frame: pairs 0 and 1 black, then the black steps
        ld (ASIC_PAL),de
        ld (ASIC_PAL+2),de
        ld (fop0),de
        ld (fop1),de
        ld a,FNSHOW-2
        ld (fnblk),a
        ld de,fxb
23:     ld (fjp+1),de
        ex af,af'                       ; A': the steps with a pair shown
        ld iy,0
        ld ix,(fop0)
        ld de,(fr1)
        jp fhalt0



frb0:   incbin "frb0.bin"               ; the rows in banks 0, 2 and 3's first part (fgen.py's banks)
frb2:   incbin "frb2.bin"
frb3a:  incbin "frb3a.bin"

; ---- the RAM code: (address, length, source) for fsetup
fram:   defw FCODE,fcode_e-fcode_s,fcode_s
        defw 0x9200,fv01_e-fv01_s,fv01_s
        defw 0x9A00,fv23_e-fv23_s,fv23_s
        defw 0xA200,fv45_e-fv45_s,fv45_s
        defw 0xAA00,fv67_e-fv67_s,fv67_s
        defw 0xB200,fv89_e-fv89_s,fv89_s
        defw 0

; the steps: v = the row's family (v mod 5: its colour page) and parity (v mod 2: 0 the colour in pen 1, pen 0 black)
fv01_s: disp 0x9200
fs0:    FSTEP 0x90,ASIC_PAL+2,ASIC_PAL,fs0,fs1
        assert $ <= 0x9280
        ds 0x9280-$
fs1:    FSTEP 0x98,ASIC_PAL,ASIC_PAL+2,fs1,fs2
        assert $ <= 0x9300
        ent
fv01_e:
fv23_s: disp 0x9A00
fs2:    FSTEP 0xA0,ASIC_PAL+2,ASIC_PAL,fs2,fs3
        assert $ <= 0x9A80
        ds 0x9A80-$
fs3:    FSTEP 0xA8,ASIC_PAL,ASIC_PAL+2,fs3,fs4
        assert $ <= 0x9B00
        ent
fv23_e:
fv45_s: disp 0xA200
fs4:    FSTEP 0xB0,ASIC_PAL+2,ASIC_PAL,fs4,fs5
        assert $ <= 0xA280
        ds 0xA280-$
fs5:    FSTEP 0x90,ASIC_PAL,ASIC_PAL+2,fs5,fs6
        assert $ <= 0xA300
        ent
fv45_e:
fv67_s: disp 0xAA00
fs6:    FSTEP 0x98,ASIC_PAL+2,ASIC_PAL,fs6,fs7
        assert $ <= 0xAA80
        ds 0xAA80-$
fs7:    FSTEP 0xA0,ASIC_PAL,ASIC_PAL+2,fs7,fs8
        assert $ <= 0xAB00
        ent
fv67_e:
fv89_s: disp 0xB200
fs8:    FSTEP 0xA8,ASIC_PAL+2,ASIC_PAL,fs8,fs9
        assert $ <= 0xB280
        ds 0xB280-$
fs9:    FSTEP 0xB0,ASIC_PAL,ASIC_PAL+2,fs9,fs0
        assert $ <= 0xB300
        ent
fv89_e:

fcode_s: disp FCODE
; ---- the sync: DMA channel 0's INT at line 298 (FDLIST, from ftr2); handler at FRENT us into it; then line 299 (pair 0)
FSA     equ FRENT-64                    ; (us into line 299 when fsync starts)
        assert FSA >= 0 && FSA <= 30
fsync:  FCRTC 9,1                       ; 14: pairs of lines (R9 by line 299's end, R4 by line 300's)
        FCRTC 4,0                       ; 14
        BMA                             ; 23: pair 1's row (DE)
        ld a,(flcpo)                    ; 4: the logo's copy's block 0 (the PicoGX's read, CPC-PLUS-NOTES.md) and page
        and 0xBF                        ; 2
        ld c,a                          ; 1
        ld b,UROM_PORT/256              ; 2
        ld a,(0x3FFF-PBLK0)             ; 4
        out (c),c                       ; 4 (17)
        BWAIT1 64+FPEN-FSA-74-17
        ld bc,(fbc)                     ; 6
        ld de,(fop1)                    ; 6
        ld sp,(fsp)                     ; 6
        ld hl,(fnd)                     ; 5 (74)
        ld (ASIC_PAL),ix                ; 6: pair 1's pens
        ld (ASIC_PAL+2),de              ; 6
fjp:    jp 0                            ; 3: step 1 (its copy, or fxb)
; ---- a step's end when the pairs shown are done (t = 96): black pens; the black steps, or ftr
fx:     ld a,(fnblk)                    ; 4
        ld ixl,a                        ; 2
        or a                            ; 1
        dup 10                          ; (t = 113)
        nop
        edup
        ld (ASIC_PAL),iy                ; 6
        ld (ASIC_PAL+2),iy              ; 6
        jp z,ftr                        ; 3 (t = 128)
; ---- a black step
fblk:   BWAIT1 128-2-3
        dec ixl                         ; 2
        jp nz,fblk                      ; 3
; ---- step 139 (pair 139, black): the border frame from it, line 265 (ftr2 at its start, t = 3)
ftr:    ld sp,STACK                     ; 3 (no wait here: R4 33 below landed ~6 us before line 265's end, and the DMA's cycles
                                        ; made it 3 to 6 us late in some frames (AceDL, ticks 11289 and 11294): the border frame a
                                        ; line late, frames of 313 and 311 lines, ASiC's OSSC lost its sync (2026-12-23).  Now
                                        ; ~9 us earlier: the list's address at line 265's start, its CRTC writes ~18 us from its end)
ftr2:   ld hl,FDLIST                    ; 3: the sync's list, from this line (its HSYNC: ~46 us in)
        ld (ASIC_DMA0+0),hl             ; 5
        ld a,(ASIC_DCSR)                ; 4: the SID voice's as it is, channel 0 on, its interrupt cleared
        and 2                           ; 2
ftr2or: or 0x41                         ; 2 (0x55 in the last frame: channel 2 too, fborder)
        ld (ASIC_DCSR),a                ; 4 (20 us)
        FCRTC 9,0                       ; the border frame: 34 lines of one, its VSYNC at its line 7 (272: R7 7 from the entry;
        FCRTC 4,33                      ; the pairs' frames never reach row 7)
        ld a,(0x3FFF-PBLK1)             ; block 1 again (the copy's may be another: the PicoGX's read, CPC-PLUS-NOTES.md)
        ld bc,UROM_PORT+0x80+FPAGE
        out (c),c
        jp fborder
; a black frame's step 1 (t = 0): as fx
fxb:    BWAIT1 96-3
        jp fx                           ; 3 (t = 96)
; ---- the end of the border: the HALT to fsync (irqgo's, ASIC_PRI's from the entry; DE, IX, IY, AF', the others' ready)
fhalt0: ld hl,(tick)                    ; 5: the logo's copy for this frame's steps (HL', DE': the steps' LDIs; the border keeps
        ld bc,(fnxtn)                   ; 6  them): the plan's next entry from its tick on
        add hl,bc                       ; 3
        jr c,fhload                     ; 2
fhl1:   ld a,(flcpo)                    ; 4
        bit 6,a                         ; 2: a sink: to LSINK again (HL' on: reads only)
        jr z,1F                         ; 3
        exx
        ld de,LSINK
        exx
1:                                      ; (its block and page: fsync's)
        ei                              ; (the ASIC's page in: the interrupt's, kernel.inc)
        halt
fhload: push de                         ; the entry: its page byte, from (HL'), to (DE'); the next's tick
        ld bc,UROM_PORT+0x80+LCPPG
        out (c),c
        ld hl,(fcpp)
        ld a,(hl)
        ld (flcpo),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push de
        push bc
        exx
        pop de
        pop hl
        exx
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (fcpp),hl
        xor a
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
        ld (fnxtn),de
        pop de
        jr fhl1
; ---- the setup's: the tune by the interrupt, then the entry
        ifdef LOGO
ltramp: ld a,(0x3FFF-PBLK0)             ; block 0: the logo's (lpart.inc)
        ld bc,UROM_PORT+0x80+LPAGE
        out (c),c
        jp lentry
        endif
fidle:  ld a,(fready)                   ; 4: the setup done: this frame's tune in the floor's border
        or a                            ; 1
        jp nz,fentry                    ; 3
        call d2frame
        jp irqend
; the entry: at line 255 of SINEDOTS's frame (R9 7, R4 38): its row 33 (264) the last, a line; then ftr2 at 265, 3 us in
fentry: ld sp,STACK                     ; 3
        FCRTC 7,7                       ; (line 255: SINEDOTS's VSYNC is past)
        ld a,FPRI                       ; 6: no raster interrupt from here (the sync: channel 0's, from ftr2)
        ld (ASIC_PRI),a
        ld a,1                          ; 6: (the tune keeps channel 0 on)
        ld (b_dma2),a
        ld hl,fsync                     ; 8
        ld (irqgo),hl
        BWAIT (264-255)*64+10-FRENT-8-3-14-6-6-8
        FCRTC 9,0                       ; (line 264, 10 us in: its row's first line)
        FCRTC 4,33
        FCRTC 6,1                       ; (R6 1 from here: the pairs' frames show their row, the border's only its first line)
        BWAIT 64+3-10-42-3
        jp ftr2
; the setup's copies: BC bytes from HL in page A (0x80 + page) to DE, interrupts on (uppage A meanwhile: the tune puts it back)
fcpy:   call fcpg
        ldir
        jr fcpe
fcpy16: call fcpg                       ; (BC a multiple of 16)
1:      dup 16
        ldi
        edup
        jp pe,1B
fcpe:   ld a,0x80+FPAGE
fcpg:   ld (uppage),a
        push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        ret
        assert $ <= FCODE+0x300
        ent
fcode_e:
