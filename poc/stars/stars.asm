; Disk 2: the starfield (README.md), after the bars, in the WELCOME scroller's page (welcome.asm includes it after bars.asm).
; From tick SEXIT the bars' line-by-line frames end: plain frames of 39 rows, the sync where it was, all pens purple; the screens are
; made ready.  At SBLACK all black, mode 1, 44 words a line; from T0 the stars (gen.py: picture m at ticks T0 + 2m and T0 + 2m + 1).
; Screen A: MA 0x1C00 (bank 1 and bank 2's first 768 bytes of each 2 KB), B: MA 0x3C00 (bank 3 and bank 0's): picture m into m & 1.
; A star: its address and its mirror's from the table (POP), its pixel ORed into each.  A's tables are read through the upper ROM
; (cart pages 4, 5, 30), B's through the lower ROM at 0x4000 (RMR2: pages 1 to 3): bank 3 and bank 0 then read as RAM, so
; the drawing code is in RAM (bank 2) and the interrupts are IM 2.  While the table is the stack, the interrupts are off, at most
; 32 stars (about 10 lines).
; The band of text: bank 0's 0x300 to 0x6C7 of each 2 KB (gen.py's order), then two empty rows; shown by four splits a frame: at the
; band's top an empty row (its edge: pen 0 0xEEF), from the next line the text (the vertical soft scroll makes its first line the
; picture's line 0 whatever the line's row address), at its bottom an empty row again, then the stars.  The pens change in the
; line before each (a raster interrupt two lines before: H1, H2); a warning interrupt 12 lines before (W) sets `safe`, so that the
; drawing runs with the interrupts on (slower) until the handler is done.
SEXIT   equ 2180
SE6     equ 31*64+34                    ; (calibrated) from the VSYNC's end to R6's write at line 311, char 52
        ifdef WIPE
SBLACK  equ WSTART+NPIC+40              ; (the wipe's fade ends there: its hold goes on to sblack)
        else
SBLACK  equ 2365
        endif
T0      equ 2370
SPDAT   equ PG1_6                          ; the cart's pages: the counts and bands, the texts (B's tables 1 to 3, A's 4, 5, 30: gen.py's
SPBAND  equ PG1_31                         ; PAGES, sdir's page byte)
SMAA    equ 0x1C00
SMAB    equ 0x3C00
SZERO   equ 0x0364                      ; bank 0's 0x6C8: two empty rows
SZEROW  equ ((SZERO&255)<<8)|(SZERO>>8)       ; (SSA's byte order: written with ld (ASIC_SSA),hl)
SIMG    equ 0x0180                      ; bank 0's 0x300: the text
SLLINE  equ 255                         ; slate's raster interrupt: the next frame's screen (the last line PRI can name)
WL      equ 16                          ; the warning, so many lines before the handler's line
SFLINE  equ 170                         ; the frame's interrupt (the tune): after the band's last line (167), the most time before
                                        ; the next band (78); from the bars' 255 in steps of 5 lines a frame (a sample loses 5 lines)
SIVT    equ 0xBB00                      ; IM 2's table (I = 0xBB, IVR 0: the raster interrupt's vector at +6, and at +4: a real
                                        ; ASIC now and then acknowledges a raster interrupt as channel 0's, the "Plus vectored
                                        ; interrupt bug"; channel 0 raises none here)
SCODE   equ 0x8300                      ; RAM code: 0x8300 to 0x87FF, 0xBB08 to 0xBFFF
SCODE2  equ 0xBB08
SVARS   equ 0xB700                      ; (past b_on and b_dma2, which the tune still reads, and the bars' BSCR)
RMR2_P0_LO4 equ 0xA8                    ; + page: the lower ROM at 0x4000
HTT     equ 5                           ; (calibrated) after the HALT to the band's pens (its top line)
HTB     equ 5                           ; to the stars' pens (its bottom line)
HW      equ 4                           ; the top's pens to the stars' split (after line top's decision, R1)
HD2     equ 61                          ; (calibrated) on from sh1 to the bottom's pens, bottom - top = 3: line bottom, char 4 as H2
NSPR    equ 11                          ; the edges: 11 sprites, 16 pixels x 4 (mode 2's), 1 line
SPX0    equ 0                           ; (calibrated) the sprites' X and Y of our pixel 0, line 0
SPY0    equ 0
SPMAG   equ 0x0D                        ; x 4 across, x 1 down

        macro PALW c                    ; 0xRGB -> the ASIC's word (G << 8 | R << 4 | B)
        defw (((c) >> 4) & 15) << 8 | (((c) >> 8) & 15) << 4 | ((c) & 15)
        endm
        macro SSAW ma                   ; an address for SSA, read by LD (ASIC_SSA),HL
        defw (((ma) & 255) << 8) | ((ma) >> 8)
        endm
PW_EDGE equ 0x0EEF
PW_BG   equ 0x0203
PW_B1   equ 0x0BAD
PW_B2   equ 0x087A
PW_B3   equ 0x0426
PW_NEAR equ 0x0EDF
PW_FAR  equ 0x097A
PW_BOTH equ 0x0FFF

; ---- variables (the bars' are over)
s_m     equ SVARS                       ; the picture to draw next (word)
s_ready equ SVARS+2                     ; the last drawn (word)
s_shown equ SVARS+4                     ; the one shown (word)
safe    equ SVARS+6
drmr2   equ SVARS+7                     ; RMR2 while not in an interrupt
sbuf    equ SVARS+8                     ; the screen being drawn: 0 A, 1 B
spsave  equ SVARS+9
tptr    equ SVARS+11
left    equ SVARS+13
gi      equ SVARS+14
gm      equ SVARS+15                    ; 0 erase, 1 draw
gp      equ SVARS+16
gc      equ SVARS+18
gn      equ SVARS+20
h_top   equ SVARS+21                    ; this frame's band
h_d     equ SVARS+22                    ; bottom - top
h_bot   equ SVARS+23
s_row   equ SVARS+24                    ; the edges' sprites' second row (0: none)
h_v     equ SVARS+25
h_ssa   equ SVARS+26
h_sst   equ SVARS+28
h_short equ SVARS+30
s_t2    equ SVARS+31                    ; text 2 copied so far (88-byte pieces)
s_txt   equ SVARS+32                    ; the text in RAM
s_shbuf equ SVARS+33                    ; the screen shown: 0 A, 1 B
opg     equ SVARS+34
odir    equ SVARS+35                    ; 32
ocnt    equ SVARS+67                    ; 16
npg     equ SVARS+83
ndir    equ SVARS+84
ncnt    equ SVARS+116
h_spy   equ SVARS+132                   ; the sprites' Y in the band (word)
s_pri   equ SVARS+134                   ; the frame's interrupt line (to SFLINE)
s_end   equ SVARS+135
h_ssta  equ SVARS+136                   ; h_sst for screen A (schoose: B's is 0x2000 on)
gt      equ SVARS+138                   ; spass: the group's gtab (word)
s_npri  equ SVARS+141                   ; what slate (line SLLINE) sets for the next frame: the raster line, its handler (word),
s_nvec  equ SVARS+142                   ; and whether that is sframe's
s_narm  equ SVARS+144
s_arm   equ SVARS+145                   ; sframe may run (the raster line is SFLINE's): once a frame, whatever calls it
s_nspl  equ SVARS+146                   ; the next frame's first split, which slate writes in the border: its line (0: none) and
s_nssa  equ SVARS+147                   ; its address (word, SSA's order) - written while the stars show, a line of them moved a word
cmode   equ SVARS+150                   ; (RCUBE) the rainbow cube's part: sframe hands the next frame to the cube's raster line
cmok    equ SVARS+152                   ; (RCUBE) 1 while the cube's mapping is in (its page up, the ASIC's at 0x4000): its raster
                                        ; interrupts then skip the mapping (rstub, rqret)
sgch    equ SVARS+153                   ; (RCUBE) stars a stretch with the interrupts off: 32, the cube's part 4 (its ramp's
sgdent  equ SVARS+154                   ; interrupts come every 6 lines); the drawing's and the erasing's entry for a stretch
sgeent  equ SVARS+156
c_clp   equ SVARS+158                   ; (RCUBE) the cube's RAM and sprites cleared ahead: the next 64-byte piece (88: done)
c_pri   equ SVARS+151                   ; c_pri (rbot's RBLINE first, then RQ0: rwel.inc)
mcol    equ SVARS+140                   ; (SMEAS: the main loop's border colour, for the interrupts to put back)
        assert c_pri < 0xB800 && sgeent < 0xB7FF && c_clp < 0xB800

; ---- from the bars' border (bborder), at SEXIT, before the tune (played here once the CRTC is switched); interrupts off, the ASIC's page in
; SMEAS (a hardware test): the border's colour says what the CPU does, so the border down the screen is the frame's timeline:
; black waiting, blue a picture made ready, green drawn; yellow the tune, red the rest of the frame's interrupt, orange slate.
; (The handlers write the Gate Array only for RMR2 and the ROMs, never the pen: so pen 16 stays selected between two OUTs.)
MBLACK  equ 0x54
MBLUE   equ 0x55
MGREEN  equ 0x52
MYELLOW equ 0x4A
MRED    equ 0x4C
MORANGE equ 0x4E
        macro MEAS col                  ; (A, BC)
        ifdef SMEAS
        ld bc,0x7F10
        out (c),c
        ld a,col
        out (c),a
        endif
        endm
        macro MMAIN col                 ; the main loop's (A, BC)
        ifdef SMEAS
        ld a,col
        ld (mcol),a
        ld bc,0x7F10
        out (c),c
        out (c),a
        endif
        endm
        macro MREST                     ; an interrupt's end: the main loop's again (A, BC)
        ifdef SMEAS
        ld bc,0x7F10
        out (c),c
        ld a,(mcol)
        out (c),a
        endif
        endm
; one interrupt source (docs/TESTPLAN-DISK2.md section 4): the raster interrupt only, so every IM 2 slot holds the handler
; in force - whatever vector the ASIC drives (its "vectored interrupt bug"), the right handler runs
        macro SETV                      ; HL = the handler
        ifdef NOVEC4                    ; (as HW-150's cart: +6 only)
        ld (SIVT+6),hl
        else
        ld (SIVT+0),hl
        ld (SIVT+2),hl
        ld (SIVT+4),hl
        ld (SIVT+6),hl
        endif
        endm
        macro SDG n                     ; (SDIAG: a hardware test's marker, the step reached; kernel.inc shows it after a restart)
        ifdef SDIAG
        ld a,n
        ld (SDIAGM+4),a
        endif
        endm
sexit:
        ifdef SDIAG
        ld hl,'D'+'S'*256
        ld (SDIAGM),hl
        ld hl,'R'+'T'*256
        ld (SDIAGM+2),hl
        endif
        SDG 1                           ; blue: the bars' end, before the switch
        ifndef WIPE                     ; (the wipe, poc/wipe, runs from block 0's page 6: the switch is in its hold)
        ifdef SRAMSW                    ; (a hardware test: the switching read done from RAM, as HW-1's first half)
        ld hl,0x3A+((0x3FFF-PBLK1)&255)*256 ; LD A,(0x3FFE): RET at 0xBFF0
        ld (0xBFF0),hl
        ld hl,0xC93F
        ld (0xBFF2),hl
        call 0xBFF0
        else
        ld a,(0x3FFF-PBLK1)              ; the cart's block 1 (PicoGX): the same page 0, the starfield's pages, the tune
        endif
        endif
        SDG 2                           ; green: block 1
        ld a,(ASIC_DCSR)                ; channel 2 off
        and 3
        ld (ASIC_DCSR),a
        xor a
        ld (b_dma2),a
        ld b,0xF5                       ; the VSYNC (line 272): from it the plain frame's R7
3:      in a,(c)
        rra
        jr nc,3B
        BCRTC 7,34
        ld b,0xF5
4:      in a,(c)                        ; its end (line 280)
        rra
        jr c,4B
        BWAIT SE6                       ; R6 after line 311's pixels: the next frame shown from its line 0 (written in that
        BCRTC 6,32                      ; frame, after its row 0 had matched R6 = 0, it stayed black: one frame between the bars
        BWAIT 3*64+16                   ; and the purple; konCePCja shows from the write on, a CRTC from the frame's start)
        BCRTC 4,38                      ; the next frame's line 3: 39 rows
        call d2frame                    ; this frame's tune (bborder left it for after the switch)
        ld a,(b_on)                     ; the volumes of the frame the lines would have copied
        or a
        jr z,1F
        xor a
        ld (b_on),a
        ld bc,0x7F00+BGA
        out (c),c
        ld a,(b_page)                   ; (from the tune's block: music.inc's tvol)
        ld hl,(b_src)
        ld de,(b_dst)
        call tvol
1:
        ld a,255
        ld (ASIC_PRI),a
        ld (s_pri),a
        ld a,RMR2_P0
        call rm_set
        im 1
        ifdef WIPE
        ld hl,wpurple                   ; (the wipe's: the tune's line kept for it)
        else
        ld hl,sfr0
        endif
        ld (irqgo),hl
        ld a,0x80+SPBAND
        ld (uppage),a
        ld a,GA_MODE0_LOUP
        ld (garom),a
        ld sp,STACK
        ei
        SDG 3                           ; yellow: the interrupts on (IM 1)
; ---- all purple: the screens cleared, the first text, the RAM code
        ld hl,0x4000                    ; A
        ld de,0x4000
        call szero
        ld hl,0xC000                    ; B
        ld de,0x4000
        call szero
        ld hl,0x8000                    ; their 768 bytes in banks 2 and 0, and bank 0's empty rows
        call sz768
        ld hl,0x0000
        call sz768
        ld hl,0x06C8
        ld b,8
5:      push bc
        push hl
        ld de,0x778-0x6C8
        call szero
        pop hl
        ld de,0x800
        add hl,de
        pop bc
        djnz 5B
        ifndef WIPE                     ; (the wipe: in its hold, from block 1)
        call stext                      ; text 1
        endif
        ld a,DRAMN                      ; (text 1 out of the extra RAM: from now on the tune's samples go in, by sidle)
        ld (zj_lim),a
        ld hl,ZSTAR
        ld (zj_bud),hl
        ld hl,scram
        ld de,SCODE
        ld bc,scram_e-scram
        ldir
        ld hl,scram2
        ld de,SCODE2
        ld bc,scram2_e-scram2
        ldir
        ld hl,fstub
        SETV
        ld a,1
        ld (s_arm),a
        ifdef RCUBE
        ld a,32
        ld (sgch),a
        ld hl,UD
        ld (sgdent),hl
        ld hl,UE
        ld (sgeent),hl
        xor a
        ld (c_clp),a
        endif
        xor a
        ld (safe),a
        ld (s_t2),a
        inc a
        ld (s_txt),a
        ld (s_shbuf),a
        ld hl,2
        ld (s_m),hl
        dec hl
        ld (s_ready),hl
        ld (s_shown),hl
        SDG 4                           ; white: all made ready, waiting for the black
        ifdef WIPE                      ; the wipe from tick WSTART (from the interrupt), then its hold and fade (wsetup.inc's
        call wready                     ; whold) to here
        ld hl,(tick)                    ; (the tick this was ready in: tools/test_welcome.py checks it is before WSTART)
        ld (wpdone),hl
6:      halt
        jr 6B
        else
6:      ld hl,(tick)
        ld de,SBLACK
        or a
        sbc hl,de
        jr c,6B
        endif
; ---- all black: mode 1, 44 words, B (empty) shown; the stars' pens; IM 2 from here
sblack: di
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,ASIC_PAL
        ld b,32
7:      ld (hl),0
        inc hl
        djnz 7B
        ld hl,PW_NEAR
        ld (ASIC_PAL+2),hl
        ld hl,PW_FAR
        ld (ASIC_PAL+4),hl
        ld hl,PW_BOTH
        ld (ASIC_PAL+6),hl
        ld hl,PW_EDGE                   ; the edges: sprites 0 to 10, row 0 in sprite pen 1 (the rest clear), off
        ld (ASIC_PAL+0x22),hl
        ld sp,ASIC_SPRRAM+NSPR*256      ; 6 ms by the stack (szero took 34, the interrupts off: a tick lost)
        ld hl,0
        ld b,NSPR*256/32
1:      dup 16
        push hl
        edup
        djnz 1B
        ld sp,STACK
        ld c,1
        xor a
        call srow
        xor a
        dup 16, n                       ; X across, all off
        ld hl,SPX0+64*n
        ld (ASIC_SPR+8*n),hl
        ld (ASIC_SPR+4+8*n),a
        edup
        xor a
        ld (s_row),a
        ld (ASIC_SSCR),a
        ld (ASIC_SPLT),a
        ld (s_nspl),a
        ld (ASIC_IVR),a                 ; IM 2: the raster interrupt's vector at I * 256 + 6
        ld a,RMR2_P0
        call rm_set
        ld (drmr2),a
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        BCRTC 1,44
        BCRTC 12,SMAB>>8
        BCRTC 13,SMAB&255
        ld a,0x80+SPDAT
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,SIVT/256
        ld i,a
        im 2
        ld hl,sframe
        ld (irqgo),hl
        ifdef SMEAS
        ld a,MBLACK
        ld (mcol),a
        endif
        ei
        SDG 5                           ; red: black, IM 2, the interrupts on
; ---- the pictures
smain:  ld hl,(s_m)
        ld de,SPICS
        or a
        sbc hl,de
        jp nc,shold
        ld hl,(s_m)                     ; its screen free: picture m - 1 shown (from m = 3)
        ld de,3
        or a
        sbc hl,de
        jr c,2F
        MMAIN MBLACK
1:      ld hl,(s_m)                     ; (the check first: no step once the screen is free)
        dec hl
        ld de,(s_shown)
        or a
        sbc hl,de
        jr z,3F
        call sidle
        jr 1B
3:      call sidcl                      ; (the cube's clear a step a picture at least, as before the samples' step: else
                                        ; its rest falls on the cube's start, 3735, and the pictures there are late)
2:      call sdpic
        ifdef RCUBE                     ; the cube's part from picture SPCUBE: the cube's main loop, the stars a step at a time
        ld hl,(s_m)
        ld de,SPCUBE-2
        or a
        sbc hl,de
        jp z,cgo
        endif
        jp smain
; picture s_m drawn (its screen free), s_m on
sdpic:
        MMAIN MBLUE
        ld hl,(s_m)                     ; the new: q = (m - 1) & 31, the screen m & 1
        ld a,l
        and 1
        ld (sbuf),a
        ifdef RCUBE                     ; the cube's part, from SPCUBE + 2 (the old picture a cube one too): plain lists
        push hl
        ld de,SPCUBE+2
        or a
        sbc hl,de
        pop hl
        jp nc,scpic
        endif
        ld a,l
        dec a
        ld de,npg
        call sdir1
        ld hl,(s_m)
        ld de,ncnt
        call scnt1
        ld hl,(s_m)                     ; the old: m - 2 (none before 4)
        ld de,4
        or a
        sbc hl,de
        jr nc,3F
        ld hl,ocnt
        ld b,16
4:      ld (hl),0
        inc hl
        djnz 4B
        xor a
        ld (opg),a
        jr 5F
3:      ld hl,(s_m)
        ld a,l
        sub 3
        ld de,opg
        call sdir1
        ld hl,(s_m)
        dec hl
        dec hl
        ld de,ocnt
        call scnt1
5:
        MMAIN MGREEN
        call sdraw
6:      ld hl,(s_m)
        ld (s_ready),hl
        inc hl
        ld (s_m),hl
        SDG 6                           ; orange: a picture drawn
        ret
        ifdef RCUBE
; one 64-byte piece of the cube's RAM (RSPA 0x400, RV 0x200) and sprites (4 KB) cleared; Z when all are (any mapping: the
; ASIC's page put in for the sprites, the mapping put back)
sclr1:  ld a,(c_clp)
        cp 88
        ret z
        inc a
        ld (c_clp),a
        dec a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        cp 16
        jr nc,1F
        ld de,RSPA
        jr 3F
1:      cp 24
        jr nc,2F
        ld de,RV-16*64
3:      add hl,de
        call sclr64
        or 1
        ret
2:      ld de,ASIC_SPRRAM-24*64
        add hl,de
        di
        ld a,(drmr2)
        push af
        ld a,RMR2_P0_ASIC
        ld (drmr2),a
        ld b,0x7F
        out (c),a
        ei
        call sclr64
        di
        pop af
        ld (drmr2),a
        ld b,0x7F
        out (c),a
        ei
        or 1
        ret
sclr64: ld (hl),0
        ld d,h
        ld e,l
        inc de
        ld bc,63
        ldir
        ret
; a cube part's picture: the old (m - 2) list's bytes cleared, the new's pixels put in (gen.py's cdir; the interrupts on)
scpic:  ld a,l
        sub 3
        call scdir
        ld (opg),a
        ld (odir),hl
        ld a,(s_m)
        dec a
        call scdir
        ld (npg),a
        ld (ndir),hl
        call scdraw
        jp 6B
scdir:  and 31                          ; q -> A its page, HL its list
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        ld de,cdir
        add hl,de
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ret
; ---- the cube's part (poc/rainbow/rwel.inc).  cgo: block 2 (page 31 the cube's), its page in, to its cinit
cgo:    ld a,(0x3FFF-PBLK2)
        call cmap
        jp cinit
; chook: a picture of stars drawn if its screen is free, then the cube's mapping again (keeps IX); from the cube's page
chook:  push ix
        call sstep
        pop ix
cmap:   ld a,RMR2_P0_ASIC
        ld (drmr2),a
        ld b,0x7F
        out (c),a
        ld a,0x80+RCPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,1
        ld (cmok),a
        ret
sstep:  ld hl,(s_m)
        ld de,SPICS
        or a
        sbc hl,de
        ret nc
        ld hl,(s_m)
        dec hl
        ld de,(s_shown)
        or a
        sbc hl,de
        ret nz
        ld hl,(s_m)                     ; (the plain lists from SPCUBE + 2 need only page 0: the cube's mapping stays)
        ld de,SPCUBE+2
        sbc hl,de
        jp nc,sdpic
        xor a
        ld (cmok),a
        ld a,RMR2_P0                    ; the stars' mapping (as from their start): the RAM at 0x4000, their data page up
        ld (drmr2),a
        ld b,0x7F
        out (c),a
        ld a,0x80+SPDAT
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        jp sdpic
        endif
shold:
        MMAIN MBLACK
1:      call sidle
        jr 1B

; A = q (any), DE -> page byte then 16 words: sdir's q & 31
sdir1:  and 31
        ld l,a
        ld h,0
        ld b,h
        ld c,l
        add hl,hl                       ; 33q
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,bc
        ld bc,sdir
        add hl,bc
        ld bc,33
        ldir
        ret
; HL = picture m, DE -> its 16 counts (the data page is the upper ROM; from SPCUBE row SPCUBE + (m - SPCUBE) & 31, gen.py)
scnt1:  push de
        ld de,SPCUBE
        or a
        sbc hl,de
        jr c,1F
        ld a,l
        and 31
        ld l,a
        ld h,0
1:      add hl,de
        pop de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,0xC000
        add hl,bc
        ld bc,16
        ldir
        ret

; the waiting's work: text 2 into RAM, 88 bytes a time, once text 1 is done (STXT2 ticks on)
sidcl:                                  ; after the last band (3570, the sprites free): the cube's RAM and sprites cleared ahead
        ifdef RCUBE
        ld hl,(tick)
        ld de,3580
        or a
        sbc hl,de
        call nc,sclr1
        endif
        ret

ZSTAR   equ 8                           ; (a step: about 2500 T-states at most)
sidle:  call zfill                      ; (a step of the samples' unpacking into the extra RAM: done by the balls, 4868)
        call sidcl
        ld a,(s_t2)
        cp 88
        ret z
        ld hl,(tick)
        ld de,T0+420
        or a
        sbc hl,de
        ret c
        ld a,(s_t2)                     ; piece k: slice k / 11, its (k mod 11) x 88
        ld c,0
1:      cp 11
        jr c,2F
        sub 11
        inc c
        jr 1B
2:      ld l,a                          ; within = 88 a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de                       ; 24 a
        ld e,l
        ld d,h
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl                       ; 64 a
        add hl,de                       ; 88 a
        push hl
        ld a,c                          ; + 968 the slice: the source's offset
        ld de,968
1:      or a
        jr z,2F
        add hl,de
        dec a
        jr 1B
2:      ld de,0xC000+SBT2
        add hl,de
        ex (sp),hl                      ; the destination: 0x300 + 0x800 slice + within
        ld a,c
        add a,a
        add a,a
        add a,a
        add a,3
        add a,h
        ld d,a
        ld e,l
        pop hl
        di
        ld a,0x80+SPBAND
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ei
        ld bc,88
        ldir
        di
        ld a,0x80+SPDAT
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ei
        ld hl,s_t2
        inc (hl)
        ld a,(hl)
        cp 88
        ret nz
        ld a,2
        ld (s_txt),a
        ret

; text 1 -> bank 0 (all purple: the interrupts may come): its 8 slices packed (gen.py's sband.bin), unpacked into the extra RAM's
; bank 4 at 0x4000 (128 KB: the decoder reads back what it wrote, and 0x0300 is under the lower ROM; the bars' runs are done with),
; then each to 0x300 + 0x800 slice
stext:  ld a,0x80+SPBAND
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld bc,0x7FC4
        out (c),c
        ld hl,0xC000
        ld de,0x4000
        ld b,8
1:      push bc
        call unzxp
        pop bc
        djnz 1B
        ld hl,0x4000
        ld de,0x0300
        ld a,8
1:      push af
        push de
        ld bc,968
        ldir
        pop de
        ld a,d
        add a,8
        ld d,a
        pop af
        dec a
        jr nz,1B
        ld bc,0x7FC0
        out (c),c
        ret
; zero DE bytes from HL (written, never read: under a ROM too)
szero:  ld (hl),0
        inc hl
        dec de
        ld a,d
        or e
        jr nz,szero
        ret
sz768:  ld b,8
1:      push bc
        push hl
        ld de,768
        call szero
        pop hl
        ld de,0x800
        add hl,de
        pop bc
        djnz 1B
        ret

; ---- the interrupts while all purple (IM 1)
sfr0:   call d2frame
        ld a,RMR2_P0_ASIC               ; (d2frame's music leaves it)
        call rm_set
        ld a,(s_pri)                    ; to SFLINE, 5 lines a frame
        cp SFLINE+5
        jr c,1F
        sub 5
        ld (s_pri),a
        ld (ASIC_PRI),a
1:      jp irqend

; ---- the frame's interrupt (line SFLINE): the tune, the next frame's picture and band
sframe: ld a,(s_arm)                    ; (only once a frame: armed when the line was set to SFLINE)
        or a
        jp z,irqend
        xor a
        ld (s_arm),a
        MEAS MRED
        ld a,SLLINE                     ; slate next, set first: if this runs past the line, slate's request waits for it
        ld (ASIC_PRI),a
        ld hl,slate
        SETV
        MEAS MYELLOW
        call d2frame
        MEAS MRED
        ld a,RMR2_P0_ASIC               ; (d2frame's music leaves it)
        call rm_set
        ifdef RCUBE
        ld a,(cmode)
        or a
        jp nz,sfcube
        endif
        ld hl,(tick)                    ; i = tick - T0: the next frame's
        ld de,T0
        or a
        sbc hl,de
        jp c,sfnone
        push hl
2:      pop hl                          ; its band
        ld de,STICKS
        or a
        sbc hl,de
        jp nc,sfnone
        add hl,de
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,0xC000+SBOFF
        add hl,de
        ld bc,0x7F00+GA_MODE1_LOUP      ; (B's drawing has the upper ROM off)
        out (c),c
        ld a,0x80+SPDAT
        ld b,UROM_PORT/256
        out (c),a
        ld a,(hl)                       ; top
        inc hl
        ld d,(hl)                       ; bottom
        inc hl
        ld e,(hl)                       ; text
        ld l,a                          ; (top: read while the page is there)
        ld b,UROM_PORT/256
        ld a,(uppage)
        out (c),a
        ld a,(garom)
        ld b,0x7F
        out (c),a
        ld a,e
        or a
        jp z,sfnone
        ld a,l
        ld (h_top),a
        ld a,d
        ld (h_bot),a
        sub l
        ld (h_d),a
        ld a,(h_top)                    ; the soft scroll: (8 - (top + 1)) & 7, and the text's address: SIMG itself (a GX4000
        inc a                           ; shows its line 0 first, HW-152's video, as AceDL; konCePCja needs SIMG - 44 where the
        neg                             ; scroll is not 0: FINDINGS K6)
        and 7
        ld hl,SIMG
        rlca
        rlca
        rlca
        rlca
        ld (h_v),a
        ld a,l                          ; (SSA's order)
        ld l,h
        ld h,a
        ld (h_ssa),hl
        ld a,d                          ; the stars' row of line bottom + 1
        inc a
        rrca
        rrca
        rrca
        and 31
        ld hl,SMAA
        ld bc,44
        or a
        jr z,6F
7:      add hl,bc
        dec a
        jr nz,7B
6:
        ld a,l
        ld l,h
        ld h,a
        ld (h_ssta),hl
        ld a,(h_d)                      ; the edges' sprites at top; the bottom's in their row bottom - top (up to 3), or moved
        cp 4                            ; there in the band
        ld c,0
        jr nc,8F
        ld c,a
8:      ld a,(s_row)
        cp c
        jr z,9F
        push bc
        or a
        ld c,0
        call nz,srow
        pop bc
        ld a,c
        ld (s_row),a
        or a
        ld c,1
        call nz,srow
9:      ld a,(h_top)
        call sspry
        ld a,SPMAG
        call smag
        ld a,(h_d)
        cp 4
        ld a,(h_top)
        jr c,1F
        ld a,(h_bot)
1:      ld l,a
        ld h,0
        ld de,SPY0
        add hl,de
        ld (h_spy),hl
        ld a,(h_d)                      ; 1: the two edges only, the sprites'
        dec a
        jr z,sfnob
        ld a,(h_top)                    ; the text from top + 1 (slate sets it)
        ld (s_nspl),a
        ld hl,(h_ssa)
        ld (s_nssa),hl
        ld a,(h_d)                      ; short: the bottom's interrupt from sh1 (else from W2)
        cp WL+8
        ld a,0
        jr nc,5F
        inc a
5:      ld (h_short),a
        ld a,(h_top)                    ; the band's first: slate sets it
        sub WL+3
        ld (s_npri),a
        ld hl,sw
        ld (s_nvec),hl
        xor a
        ld (s_narm),a
        MREST
        jp irqend
        ifdef RCUBE
sfcube: xor a                           ; the cube's part: no band, the sprites the cube's; slate hands the next frame to it
        ld (s_nspl),a
        ld a,(c_pri)
        ld (s_npri),a
        ld hl,rstub
        ld (s_nvec),hl
        xor a
        ld (s_narm),a
        MREST
        jp irqend
        endif
sfnone: xor a                           ; no band: the sprites off
        call smag
sfnob:  xor a
        ld (s_nspl),a
        ld a,SFLINE                     ; no band: slate sets the next sframe
        ld (s_npri),a
        ld hl,fstub
        ld (s_nvec),hl
        ld a,1
        ld (s_narm),a
        MREST
        jp irqend
; the edges' sprites' Y: A + SPY0
sspry:  ld l,a
        ld h,0
        ld de,SPY0
        add hl,de
        dup NSPR, n
        ld (ASIC_SPR+2+8*n),hl
        edup
        ret
; their magnification: A
smag:   dup NSPR, n
        ld (ASIC_SPR+4+8*n),a
        edup
        ret
; row A of the edges' sprites in pen C
srow:   rlca
        rlca
        rlca
        rlca
        ld l,a
        ld h,ASIC_SPRRAM/256
        ld e,NSPR
1:      ld b,16
2:      ld (hl),c
        inc l
        djnz 2B
        ld a,l
        sub 16
        ld l,a
        inc h
        dec e
        jr nz,1B
        ret

; ---- the RAM code: the drawing (0x8300)
scram:
        disp SCODE
; A = the table's cart page: the mapping for screen (sbuf)
smap:   di
        ld e,a
        xor a
        ld (cmok),a
        ld a,(sbuf)
        or a
        jr nz,1F
        ld a,e
        add a,0x80
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,RMR2_P0
        ld (drmr2),a
        out (c),a
        ei
        ret
1:      ld a,e
        add a,RMR2_P0_LO4
        ld (drmr2),a
        ld b,0x7F
        out (c),a
        ld a,GA_MODE1_LO
        ld (garom),a
        out (c),a
        ei
        ret
smap0:  di
        xor a
        ld (cmok),a
        ld a,0x80+SPDAT
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,RMR2_P0
        ld (drmr2),a
        out (c),a
        ei
        ret
; the picture: the old erased (opg, odir, ocnt), the new drawn (npg, ndir, ncnt)
sdraw:  ld a,(opg)
        call smap
        ld hl,odir
        ld (gp),hl
        ld hl,ocnt
        ld (gc),hl
        ld hl,sge
        ld (sgo+1),hl
        call spass
        ld a,(npg)
        call smap
        ld hl,ndir
        ld (gp),hl
        ld hl,ncnt
        ld (gc),hl
        ld hl,sgd
        ld (sgo+1),hl
        call spass
        jp smap0
; the 16 groups through sgo's routine (sgd or sge): (gc) their counts, (gp) their tables, gtab their masks
spass:  ld hl,gtab
        ld (gt),hl
        ld a,16
        ld (gi),a
1:      ld hl,(gc)
        ld a,(hl)                       ; its count
        inc hl
        ld (gc),hl
        or a
        jr z,4F
        ld hl,(gp)                      ; its table
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (gp),hl
        ld hl,(gt)                      ; its masks, C's high byte
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld l,(hl)
        ex de,hl
        ld d,e
sgo:    call 0
        pop hl
        inc hl
2:      ld (gt),hl
        ld hl,gi
        dec (hl)
        jr nz,1B
        ret
4:      ld hl,(gp)
        inc hl
        inc hl
        ld (gp),hl
        ld hl,(gt)
        inc hl
        inc hl
        inc hl
        jr 2B

; a group drawn: HL its table, A its count, C the star's mask, B the mirror's; 32 a time with the interrupts off
; (the pause between: an interrupt's latency), then the rest; one a time with them on while a band's handler is near (safe)
sgd:    ld (tptr),hl
        ld (left),a
        ld (spsave),sp
sgd1:   ld a,(safe)
        or a
        jp nz,sgds
        ld a,(left)
        ifdef RCUBE
        ld hl,sgch
        sub (hl)
        jr c,1F
        ld (left),a
        ld hl,(sgdent)
        di
        ld sp,(tptr)
        jp (hl)
1:      add a,(hl)
        else
        sub 32
        jr c,1F
        ld (left),a
        di
        ld sp,(tptr)
        jp UD
1:      add a,32
        endif
        ret z
        add a,a
        add a,UDT&255
        ld l,a
        ld h,UDT>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        xor a
        ld (left),a
        di
        ld sp,(tptr)
        jp (hl)
UD:     dup 32
        pop hl
        ld a,(hl)
        or c
        ld (hl),a
        pop hl                          ; its mirror
        ld a,(hl)
        or b
        ld (hl),a
        edup
UDE:    ld (tptr),sp
        ld sp,(spsave)
        ei
        jp sgd1
sgds:   ld a,(left)                     ; with the interrupts on: one star a time
        or a
        ret z
        dec a
        ld (left),a
        ld hl,(tptr)
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tptr),hl
        ld h,a
        ld l,e
        ld a,(hl)
        or c
        ld (hl),a
        ld hl,(tptr)                    ; its mirror
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tptr),hl
        ld h,a
        ld l,e
        ld a,(hl)
        or b
        ld (hl),a
        jp sgd1
        ds (64-($&63))&63
UDT:    defw UDE                        ; the rest's entry: UDT + 2 x the rest (in one page)
        dup 31, k
        defw UDE-8*(k+1)
        edup
        assert (UDT&255) <= 256-64
; group g: the star's mask, the mirror's (its own bitplane), C's high byte (g = pixel + 4 bitplane + 8 the middle)
gtab:   dup 16, g
        defb 0x80 >> ((g&3) + 4*((g>>2)&1)), 0x80 >> (3-(g&3) + 4*((g>>2)&1)), 0xFA - 0x38*(g>>3)
        edup
        ifdef RCUBE
scdraw: ld a,(opg)                      ; (in RAM: the lists' page in either ROM)
        call smap
        ld hl,(odir)
        ld b,(hl)
        inc hl
        xor a
1:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        inc hl
        ld (de),a
        djnz 1B
        ld a,(npg)
        call smap
        ld hl,(ndir)
        ld b,(hl)
        inc hl
2:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        or (hl)
        ld (de),a
        inc hl
        djnz 2B
        di                              ; the cube's mapping back (as cmap)
        ld a,RMR2_P0_ASIC
        ld (drmr2),a
        ld b,0x7F
        out (c),a
        ld a,0x80+RCPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,1
        ld (cmok),a
        ei
        ret
        endif
        ent
scram_e:
        assert SCODE+scram_e-scram <= 0x8800

; ---- the RAM code: the interrupts (0xBB08)
scram2:
        disp SCODE2
; the frame's: through the kernel's (0x38), the lower ROM at 0x0000 first; back to the drawing's mapping after
fstub:  push bc
        ld bc,0x7F00+RMR2_P0
        out (c),c
        pop bc
        push hl
        ld hl,frest
        ex (sp),hl
        jp 0x0038
        ifdef RCUBE
; the cube's raster interrupts: its page in, the ASIC's at 0x4000, then its handler (rjump); they end at rqret: the mapping back
rstub:  push af
        ld a,(cmok)
        or a
        jp nz,rjump
        push bc
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld bc,UROM_PORT+0x80+RCPAGE
        out (c),c
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        pop bc
        jp rjump
rqret:  ld a,(cmok)
        or a
        jr nz,1F
        push bc
        ld b,UROM_PORT/256
        ld a,(uppage)
        out (c),a
        ld b,0x7F
        ld a,(garom)
        out (c),a
        ld a,(drmr2)
        out (c),a
        pop bc
1:      pop af
        ei
        ret
        endif
frest:  push af
        push bc
        ld b,0x7F
        ld a,(drmr2)
        out (c),a
        ld a,(garom)
        out (c),a
        pop bc
        pop af
        ret
; W, WL lines before the band's top: the stars with the interrupts on from the next pause; then H1
sw:     push af
        push bc
        push de
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld a,1
        ld (safe),a
        ld a,(h_top)
        sub 3
        ld (ASIC_PRI),a
        ld hl,sh1
        SETV
        jp shout
; W2: the same before H2
sw2:    push af
        push bc
        push de
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld a,1
        ld (safe),a
        ld a,(h_bot)
        sub 3
        ld (ASIC_PRI),a
        ld hl,sh2
        SETV
        jp shout
; H1, line top - 2: from the HALT after line top - 1's HSYNC (to the microsecond), the band's soft scroll and pens in line top (under the
; edge's sprites, any time in it); after line top's split decision the stars' split; the sprites to the bottom; on to the bottom's
; pens from here (bottom - top up to 7) or from H2
sh1:    push af
        push bc
        push de
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld a,(h_top)
        sub 1
        call shsyn
        ld a,(h_v)
        ld c,a
        ei
        halt
        BWAIT HTT
        ld a,c                          ; line top
        ld (ASIC_SSCR),a
        ld hl,PW_BG
        ld (ASIC_PAL),hl
        ld hl,PW_B1
        ld (ASIC_PAL+2),hl
        ld hl,PW_B2
        ld (ASIC_PAL+4),hl
        ld hl,PW_B3
        ld (ASIC_PAL+6),hl
        BWAIT HW
        ld a,(h_bot)                    ; (after line top's decision)
        ld (ASIC_SPLT),a
        ld hl,(h_sst)
        ld (ASIC_SSA),hl
        ld hl,(h_spy)
        dup NSPR, n
        ld (ASIC_SPR+2+8*n),hl
        edup
        ld a,(h_d)
        cp 5
        jr nc,2F
        ld c,a                          ; 3 (2 and 4 not used): on to the bottom's line
        BWAIT HD2
        dec c
        dec c
        dec c
        jr z,sbseq
3:      BWAIT1 60                       ; (60 + dec c, jr nz 4)
        dec c
        jr nz,3B
        jr sbseq
2:      cp 8                            ; 5 to 7: H2 from here, from the HALT after line bottom - 1
        jr nc,4F
        ld a,(h_bot)
        sub 1
        call shsyn
        ei
        halt
        BWAIT HTB
        jr sbseq
4:
        ld a,(h_short)                  ; 8 on: H2 an interrupt, W2's first if long
        or a
        jr nz,1F
        xor a
        ld (safe),a
        ld a,(h_bot)
        sub WL+3
        ld (ASIC_PRI),a
        ld hl,sw2
        SETV
        jr shout
1:      ld a,(h_bot)
        sub 3
        ld (ASIC_PRI),a
        ld hl,sh2
        SETV
        jr shout
; H2, line bottom - 2: from the HALT after line bottom - 1's HSYNC, the stars' soft scroll and pens in line bottom (under the sprites)
sh2:    push af
        push bc
        push de
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld a,(h_bot)
        sub 1
        call shsyn
        ei
        halt
        BWAIT HTB
sbseq:  xor a                           ; line bottom
        ld (ASIC_SSCR),a
        ld hl,0
        ld (ASIC_PAL),hl
        ld hl,PW_NEAR
        ld (ASIC_PAL+2),hl
        ld hl,PW_FAR
        ld (ASIC_PAL+4),hl
        ld hl,PW_BOTH
        ld (ASIC_PAL+6),hl
shend:  xor a                           ; (the split stays: sframe's)
        ld (safe),a
        ld a,SFLINE
        ld (ASIC_PRI),a
        ld hl,fstub
        SETV
        ld a,1
        ld (s_arm),a
shout:  ld b,0x7F
        ld a,(drmr2)
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
; the line A's interrupt to shsy, which returns with the interrupts off: from the HALT after the line's end, to the microsecond
shsyn:  ld (ASIC_PRI),a
        ld hl,shsy
        SETV
shsy:   ret
; the raster interrupt at line SLLINE (sframe sets it): the next frame's picture, as late as one interrupt source allows (a
; picture done by then is shown in the next frame): m = i / 2 (i = tick - T0, d2frame's tick on), the last drawn if late; R12 to its
; screen; H1's split under the band (h_sst) into it; then the next frame's first raster line and handler, as sframe chose them
slate:  push af
        push bc
        push de
        push hl
        ifdef BALLS                     ; (the balls' part from BTAKE takes the interrupts: poc/balls/b0.inc)
        ld hl,(tick)
        ld de,BTAKE
        or a
        sbc hl,de
        jp nc,bslate
        endif
        MEAS MORANGE
        ld hl,(tick)
        ld de,T0
        or a
        sbc hl,de
        jr c,9F
        srl h
        rr l
        ld de,2
        or a
        sbc hl,de
        jr c,9F
        add hl,de
        ld de,SPICS-1                   ; (none past the last)
        or a
        sbc hl,de
        add hl,de
        jr c,6F
        ex de,hl
6:      ex de,hl
        ld hl,(s_ready)                 ; (late: the last drawn)
        or a
        sbc hl,de
        ifdef SLAG                      ; (a hardware test: the border red while the picture is late, black on time)
        ld bc,0x7F10
        out (c),c
        ld a,0x54
        jr nc,7F
        ld a,0x4C
7:      out (c),a
        ld hl,(s_ready)
        or a
        sbc hl,de
        endif
        jr nc,8F
        ld de,(s_ready)
8:      ld hl,(s_shown)
        or a
        sbc hl,de
        jr z,9F
        ld (s_shown),de
        ld a,e
        and 1
        ld (s_shbuf),a
        ld a,SMAA>>8
        jr z,1F
        ld a,SMAB>>8
1:      ld bc,0xBC0C
        out (c),c
        inc b
        out (c),a
9:      ld hl,(h_ssta)                  ; (SSA's order: the high byte first)
        ld a,(s_shbuf)
        or a
        jr z,2F
        ld a,l
        add a,(SMAB-SMAA)>>8
        ld l,a
2:      ld (h_sst),hl
        ld bc,0x7F00+RMR2_P0_ASIC       ; the next frame's first interrupt, as sframe chose it
        out (c),c
        ld a,(s_nspl)
        ld (ASIC_SPLT),a
        ld hl,(s_nssa)
        ld (ASIC_SSA),hl
        ld a,(s_npri)
        ld (ASIC_PRI),a
        ld hl,(s_nvec)
        SETV
        ld a,(s_narm)
        ld (s_arm),a
        ld b,0x7F
        ld a,(drmr2)
        out (c),a
        MREST
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
; a group erased: HL its table, A its count, D C's high byte (as sgd, with C = 0)
sge:    ld (tptr),hl
        ld (left),a
        ld (spsave),sp
        ld c,0
sge1:   ld a,(safe)
        or a
        jp nz,sges
        ld a,(left)
        ifdef RCUBE
        ld hl,sgch
        sub (hl)
        jr c,1F
        ld (left),a
        ld hl,(sgeent)
        di
        ld sp,(tptr)
        jp (hl)
1:      add a,(hl)
        else
        sub 32
        jr c,1F
        ld (left),a
        di
        ld sp,(tptr)
        jp UE
1:      add a,32
        endif
        ret z
        add a,a
        add a,UET&255
        ld l,a
        ld h,UET>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        xor a
        ld (left),a
        di
        ld sp,(tptr)
        jp (hl)
UE:     dup 32
        pop hl
        ld (hl),c
        pop hl                          ; its mirror
        ld (hl),c
        edup
UEE:    ld (tptr),sp
        ld sp,(spsave)
        ei
        jp sge1
sges:   ld a,(left)
        or a
        ret z
        dec a
        ld (left),a
        ld hl,(tptr)
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tptr),hl
        ld h,a
        ld l,e
        ld (hl),c
        ld hl,(tptr)                    ; its mirror
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tptr),hl
        ld h,a
        ld l,e
        ld (hl),c
        jp sge1
        ds (64-($&63))&63
UET:    defw UEE
        dup 31, k
        defw UEE-4*(k+1)
        edup
        assert (UET&255) <= 256-64
        ent
scram2_e:
        assert SCODE2+scram2_e-scram2 <= 0xC000

        include "sdir.inc"
