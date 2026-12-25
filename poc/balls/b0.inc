; The balls' part (poc/balls, README.md) in welcome.xpr: page 0's share (welcome.asm includes it).  From the tick BTAKE (4844,
; the tune's position 13: white, then "BY THE WAY...", then the balls) the interrupts are this part's: the stars' slate, in
; the frame before (its tick already BTAKE), takes them (bslate): IM 1, one raster interrupt a frame at line 255 (bframe).  The
; cube's main loop comes to bgo two frames earlier (BTXT: the stars' last picture shown, the other screen free; the cube's
; last written), which puts block 2's page BPAGE in the upper ROM and goes on there (bpart.inc: the text into that screen).
BTAKE   equ 4844
BTXT    equ BTAKE-2
BPAGE   equ PG2_16

; slate (stars.asm) at BTAKE: AF BC DE HL pushed, IM 2.  All white (the border too), the sprites and the split off; then IM 1,
; the interrupt at line 255; mode 0 (the lines left are the border's)
bslate: ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,ASIC_PAL
        ld b,17
1:      ld (hl),0xFF
        inc hl
        ld (hl),0x0F
        inc hl
        djnz 1B
        ld hl,ASIC_SPR+4
        ld de,8
        ld b,16
2:      ld (hl),0
        add hl,de
        djnz 2B
        xor a
        ld (ASIC_SPLT),a
        ld a,255
        ld (ASIC_PRI),a
        ld hl,bframe
        ld (irqgo),hl
        ld a,GA_MODE0_LOUP
        ld (garom),a
        ld bc,0x7F00+GA_MODE0_LOUP
        out (c),c
        im 1
        ld a,1
        ld (btaken),a
        ld a,BZN
        ld (bzmax),a
        ld a,(drmr2)                    ; (the cube's mapping, as slate leaves it)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret

; from the cube's main loop (rwel.inc) at BTXT: page BPAGE up, the RAM at 0x4000 (the cube's interrupts, to BTAKE, map
; their page and then these back: cmok 0, drmr2)
bgo:    di
        ld a,32
        ld (bzmax),a
        ld a,2
        ld (bblk),a
        xor a
        ld (cmok),a
        ld a,RMR2_P0
        ld (drmr2),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld a,0x80+BPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ei
        jp bentry

; the frame's interrupt, line 255 of frame t (its tick): frame t + 1's colours and screen, then the clock and the tune
bframe: ld a,(0x3FFF-PBLK2)                   ; (block 2: this part's pages; bblk, the main loop's, put back at the end)
        ld hl,(tick)
        inc hl
        ld de,TB
        or a
        sbc hl,de
        jp nc,bfb
        add hl,de
        push hl
        ld a,0x80+BPAGE                 ; (btpal: the tune puts (uppage) back)
        ld b,UROM_PORT/256
        out (c),a
        ld de,BTOUT                     ; the palette: n steps from white from BTIN + 2n, m to black from BTOUT + 2m
        or a
        sbc hl,de
        jr nc,3F
        pop hl
        push hl
        ld de,BTIN
        or a
        sbc hl,de
        ld a,0
        jr c,4F
        srl h
        rr l
        ld a,l
        cp 15
        jr c,4F
        ld a,15
        jr 4F
3:      srl h
        rr l
        ld a,h
        or a
        ld a,15
        jr nz,5F
        ld a,l
        cp 15
        jr c,5F
        ld a,15
5:      add a,16
4:      ld l,a                          ; x 34
        ld h,0
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld de,btpal
        add hl,de
        ld de,ASIC_PAL
        ld bc,34
        ldir
        pop hl                          ; the text's screen from BTIN + 2, once it is written
        ld a,(bscrok)
        or a
        jr z,6F
        ld de,BTIN+2
        or a
        sbc hl,de
        jr c,6F
        ld hl,(bscr)
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
6:      call d2frame
        ld a,1
        ld (bvf),a
        ld a,(bblk)
        call bblk1
        jp irqend

; ---- the balls (bgen.py): from frame TB.  HL = k (frame t + 1 is model frame k): its colours, and the picture due if ready (else
; the last ready: late)
bfb:    ld de,BNK
        or a
        sbc hl,de
        add hl,de
        jr c,1F
        ld hl,BNK-1
1:      push hl
        ld a,0x80+BPG15
        ld b,UROM_PORT/256
        out (c),a
        inc hl                          ; PALS + 32 * ((k + 1) / 4)
        srl h
        rr l
        srl h
        rr l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,BPALS
        add hl,de
        ld de,ASIC_PAL+2
        ld bc,14
        ldir
        ld de,ASIC_PAL+18
        ld bc,14
        ldir
        pop hl
        ld de,BDUE
        add hl,de
        ld c,(hl)
        ld a,(bnready)
        or a
        jr z,9F
        dec a
        cp c
        jr c,2F
        ld a,c
2:      ld c,a
        inc a
        ld (bshown),a
        bit 0,c
        ld hl,BSMAF
        jr z,3F
        ld hl,BSMAT
3:      ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
9:      call d2frame
        ld a,1
        ld (bvf),a
        ld a,(bblk)
        call bblk1
        jp irqend

; ---- the main loop (from bpart.inc, the text written): the free screen cleared, then the text's once black, then picture n into
; screen n & 1 (0 the free one, BSMAF; 1 the text's), once picture n - 1 is shown (the interrupt's bshown): the back ball, the
; front (bball: each line's chord is code, PUSHes onto the screen; through a buffer for a ball past the window's edges and for row
; 23, which crosses into the next bank), then the picture's list (blist: the old picture's leftovers cleared, the front's ends
; where the back shows in their empty pixels)
        include "bgen.inc"
BPG15   equ PG2_15
BPGB    equ 0x80+PG2_12                 ; ball 0's page (ball 1's: bgen.py's records)
        if ((BTXT-T0)/2)&1              ; (bpart.inc: the text in A; T0 the stars')
        assert 0                        ; (bgen.py: picture n in A if n even)
BSMAT   equ SMAA
BSMAF   equ SMAB
BXORT   equ 0
BXORF   equ 0x80
        else
BSMAT   equ SMAB
BSMAF   equ SMAA
BXORT   equ 0x80
BXORF   equ 0
        endif
BRWB    equ 0x8700                      ; the back ball's chords, a line each (to 0x87EF: SDIAGM at 0x87F8)
BRWF    equ 0xBB00                      ; the front's
BBUF    equ 0xB6C0                      ; a chord (64 bytes; the cube's RAM, free now)
BBLACK  equ BTOUT+30                    ; (btext.py: all black)
BB_PG   equ 0                           ; a ball (bbk, bfr: bgen.py's record): its page (0: none), ph << 7 | clipped, the centre's
BB_PH   equ 1                           ; column + BIAS, its first and last line, its chords (from page 14, then the RAM's), how
BB_C    equ 2                           ; many
BB_S    equ 3
BB_E    equ 4
BB_RP   equ 5
BB_N    equ 7
BIAS    equ 64
BWL     equ 4
BWR     equ 84

bmain:  ld a,0x80+BPAGE
        call bmap
        ld a,BXORF
        call bclr
1:      ld hl,(tick)
        ld de,BBLACK
        or a
        sbc hl,de
        jr c,1B
        ld a,BXORT
        call bclr
        xor a
        ld (bn),a
bpic:   ifdef TUNNEL                    ; (the dot tunnel from TTAKE: poc/dottunnel)
        ld hl,(tick)
        ld de,TTAKE
        or a
        sbc hl,de
        jp nc,tentry
        endif
        ld a,(bn)
        cp BNPIC
        jr nc,bpic
        cp 2
        jr c,2F
        ld c,a
1:      ld a,(bshown)
        cp c
        jr c,1B
2:      ld a,0x80+BPG15
        call bmap
        ld a,(bn)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,BRECS
        add hl,de
        ld de,bbk
        ld bc,16
        ldir
        ld a,(bn)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,BSREF
        add hl,de
        ld de,bsref
        ld bc,4
        ldir
        ld a,(bn)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,BCLIPS
        add hl,de
        ld de,bclips
        ld bc,8
        ldir
        ld a,0x80+PG2_14
        call bmap
        ld ix,bbk
        ld de,BRWB
        call brows
        ld ix,bfr
        ld de,BRWF
        call brows
        ld a,(bn)
        rra
        ld a,BXORF
        jr nc,3F
        ld a,BXORT
3:      ld (bxor),a
        ld ix,bbk                       ; the back: the lines before those the front covers (bgen.py's hidden), then after
        ld a,(bclips+4)
        or a
        jr z,4F
        ld (ix+BB_N),a
        ld hl,(bclips)
        call bball
4:      ld a,(bclips+7)
        or a
        jr z,5F
        ld ix,bbk
        ld (ix+BB_N),a
        ld a,(bclips+5)
        ld (ix+BB_S),a
        ld a,(bclips+6)
        add a,(ix+BB_RP)
        ld (ix+BB_RP),a
        jr nc,6F
        inc (ix+BB_RP+1)
6:      ld hl,(bclips)
        call bball
5:      ld ix,bfr
        ld hl,(bclips+2)
        call bball
        call blist
        ld hl,bn
        inc (hl)
        ld a,(hl)
        ld (bnready),a
        jp bpic

; IX = a ball, DE = where its chords go
brows:  ld a,(ix+BB_PG)
        or a
        ret z
        ld l,(ix+BB_RP)
        ld h,(ix+BB_RP+1)
        ld (ix+BB_RP),e
        ld (ix+BB_RP+1),d
        ld c,(ix+BB_N)
        ld b,0
        ldir
        ret

; A = the page (0x80 + p): up
bmap:   ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret

; A = a line: HL = its column 0 in the screen (bxor).  (C lost; ROW: a ball's page up)
blad:   ld c,a
        and 0xF8
        rrca
        rrca
        ld l,a
        ld h,BROW/256
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        ld a,c
        and 7
        add a,a
        add a,a
        add a,a
        add a,h
        ld h,a
        ld a,(bxor)
        xor h
        ld h,a
        ret

; ---- IX = a ball: its lines, the interrupts off but for a moment each line.  One bank: HL its chords, B the lines left, C the
; line; the other: DE the line's centre (column 0 + the centre's).  IXL the phase's bit; the chord's code returns by IY
bball:  ld (bcs),hl                      ; (HL: its lines past the window, the first and the last)
        ld a,(ix+BB_PG)
        or a
        ret z
        call bmap
        ld a,(ix+BB_C)
        ld (bcb),a
        ld c,(ix+BB_S)
        ld b,(ix+BB_N)
        ld l,(ix+BB_RP)
        ld h,(ix+BB_RP+1)
        ld a,(ix+BB_PH)
        and 0x80
        ld ixl,a
        ld (bsp),sp
        di
        jp brow1
bret:   ld sp,(bsp)                     ; (the interrupts a moment each line)
        ei
        ld a,d                          ; (a line on: + 0x800)
        add a,8
        ld d,a
        di
        exx
        inc c
        ld a,c
        and 7
        jr z,brow
        djnz bfl
        jr bdone
bfl:    ld a,(hl)                       ; ---- straight onto the screen
        inc hl
        or ixl
        exx
        ld c,a
        ld l,a
        ld h,BERL/256
        ld a,(hl)
        add a,e
        ld l,a
        ld a,d
        adc a,0
        ld h,a
        ld sp,hl
        ld l,c
        ld h,BCLO/256
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        jp (hl)
brow:   dec b
        jr z,bdone
brow1:  ld sp,(bsp)                     ; a row: its line's address
        ei
        nop
        di
        push hl
        push bc
        ld a,c
        call blad
        ld a,(bcb)
        sub BIAS
        ld e,a
        add a,a
        sbc a,a
        ld d,a
        add hl,de
        push hl
        exx
        pop de
        exx
        pop bc
        ld a,c
        and 0xF8
        cp 184
        ld a,0
        jr nz,1F
        inc a
1:      ld (b23),a                      ; through the buffer: row 23, and the rows with lines past the window
        or a
        jr nz,11F
        ld a,(bce)
        cp c
        jr c,12F
        ld a,c
        or 7
        ld hl,bcs
        cp (hl)
        jr c,12F
11:     ld a,1
        jr 13F
12:     xor a
13:     pop hl
        or a
        jr nz,2F
        ld iy,bret
        jr bfl
2:      ld iy,bsret
        jr bsl
bdone:  ld sp,(bsp)
        ei
        ret
bsl:    ld a,(hl)                       ; ---- through the buffer
        inc hl
        or ixl
        exx
        ld l,a
        ld h,BERL/256
        ld a,(hl)
        ld (bse),a
        ld h,BCLO/256
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld sp,BBUF+64
        jp (hl)
bsret:  ld a,(bse)                      ; the window's part of [centre - E, centre + E)
        ld c,a
        ld a,(bcb)
        sub c
        cp BWL+BIAS
        jr nc,1F
        ld a,BWL+BIAS
1:      ld (bsf),a
        ld b,a
        ld a,(bcb)
        add a,c
        cp BWR+BIAS+1
        jr c,2F
        ld a,BWR+BIAS
2:      sub b
        jr z,9F
        jr c,9F
        ld c,a                          ; C = how many
        ld (bsde),de
        ld a,(bcb)
        ld l,a
        ld a,b
        sub l                           ; the first - the centre
        ld l,a
        add a,a
        sbc a,a
        ld h,a
        add hl,de
        ex de,hl                        ; DE = there
        ld a,(bcb)
        ld h,a
        ld a,(bsf)
        sub h
        add a,(BBUF&255)+64
        ld hl,bse
        sub (hl)
        ld l,a                          ; the buffer: 64 - E + the first - the centre
        ld h,BBUF/256
        ld b,0
        ld a,(b23)
        or a
        jr nz,3F
        ldir
        jr 8F
3:      ld a,(bsf)                      ; row 23: the columns from 24 in the next bank
        sub BIAS+24
        jr c,4F
        ld a,d
        add a,0x38
        ld d,a
        ldir
        jr 8F
4:      neg                             ; the bytes before column 24
        cp c
        jr nc,41F
        ld b,a
        ld a,c
        sub b
        push af
        ld c,b
        ld b,0
        ldir
        ld a,d
        add a,0x38
        ld d,a
        pop af
        ld c,a
41:     ld b,0
        ldir
8:      ld de,(bsde)
9:      ld sp,(bsp)                     ; (the interrupts a moment each line)
        ei
        ld a,d
        add a,8
        ld d,a
        di
        exx
        inc c
        ld a,c
        and 7
        jp z,brow
        dec b
        jp nz,bsl
        jp bdone

; ---- the picture's list (bgen.py: blocks 0 and 1, pages 12 to 16): zeros where the old picture had something the new has not,
; then the front's ends' bytes where the back shows in their empty pixels.  Screen A's addresses (B: the high byte's bit 7)
blist:  ld a,(bsref)
        call bblock
        ld a,(bsref+1)
        call bmap
        ld hl,(bsref+2)
        ld b,0
        ld ixh,blch/256
1:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        or a
        jp z,2F
        add a,a
        neg
        add a,blchend&255
        ld ixl,a
        ex de,hl
        jp (ix)
        if (($ & 255) + 176) > 255
        ds 256 - ($ & 255)
        endif
blch:   dup 88
        ld (hl),b
        inc l
        edup
blchend: ex de,hl
        jp 1B
2:      ld b,(hl)
        inc hl
        inc b
        jr 4F
3:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (de),a
4:      djnz 3B
        ld a,2
; A = a block (0 to 2, disk 2's): the cart's (PicoGX: a read of page 0's 0x3FFF - its cart block, pmap.inc's PBLKn)
bblock: ld (bblk),a
bblk1:  or a
        jr nz,1F
        ld a,(0x3FFF-PBLK0)
        ret
1:      dec a
        jr nz,2F
        ld a,(0x3FFF-PBLK1)
        ret
2:      ld a,(0x3FFF-PBLK2)
        ret

        ifdef TUNNEL
; the dot tunnel (poc/dottunnel/tpart.inc): block 2 for good, its page as the upper ROM
        include "tgen.inc"
tentry: di
        ld a,(0x3FFF-PBLK2)
        ld a,0x80+TPPAGE
        ld b,UROM_PORT/256
        out (c),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        jp tinit
        endif
        ifdef CREATURE
; the golden creature (poc/creature/cpart.inc): from the tunnel's loop, all its pictures shown, at tick CTAKE; its page CPAGE
centry: di
        ld a,0x80+CPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld bc,0x7F00+GA_MODE0_LOUP
        out (c),c
        jp cstart
        endif
        ifdef SINEDOTS
sentry: di                              ; (from the creature's end: block 2's page 1 at 0xC000)
        ld a,(0x3FFF-PBLK1)             ; block 1 (the PicoGX: page 0 the same)
        ld a,0x80+SPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        jp ststart
        endif
        ifdef FLOOR
fentry0: di                             ; (from SINEDOTS's end: block 1, its page in)
        ld a,0x80+FPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        jp fsetup
        endif

