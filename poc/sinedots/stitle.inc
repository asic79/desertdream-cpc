; ---- SINEDOTS 3D's title (poc/sinedots, stgen.py): "950 SINEDOTS 3D", from page 0's sentry at STSTART (the creature's end) to
; STEND, then the dots (sstartq).  The dots' screens (A bank 3, B bank 0, lines 200 to 231 by the split from bank 2), written
; only (both under a ROM).  The text unrolls into B (picture 0's number black over it: streveal.bin); then picture m every
; its frame (stfr) into A (m odd) or B (even): the picture there before erased (its spans 0, the text's lines the text), then
; its trapezoids filled (stgen.py's cpc()).  Bank 1 while it runs: the masks, the text's lines (a page each), the two
; screens' pictures, the RAM code; bank 2's SRAM: the interrupt (the tune, the pens of each tick, the picture due).
STML    equ 0x4000                      ; the first byte's pixels from x's low byte (x 64: its top 2 bits), pen 1
STMR    equ 0x4100                      ; the last byte's
STTXT   equ 0x4200                      ; the text's line r at STTXT + 256 r (byte b at b), 14 of them
STBUF0  equ 0x5000                      ; screen A's picture (sttrapNN.bin's), B's
STBUF1  equ 0x5300
STFILL  equ 0x6000                      ; the fill: 80 x (ld (de),a / inc de) ending here, then the RAM code
SQUICK  equ 0x82FF                      ; (1: sstart from the title, the screens clear already)

        macro SCRTC r,v
        ld bc,0xBC00+(r)
        out (c),c
        ld bc,0xBD00+(v)
        out (c),c
        endm
        include "stgen.inc"

ststart: di
        ld sp,STACK
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,ASIC_PAL
        ld b,34
1:      ld (hl),0
        inc hl
        djnz 1B
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        dec a
        ld (ASIC_PRI),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,stsram                    ; the interrupt's RAM, the RAM code
        ld de,SRAM
        ld bc,stsram_e-stsram
        ldir
        ld hl,stram
        ld de,STFILL-160
        ld bc,stram_e-stram
        ldir
        ld hl,stefill
        ld de,STFILL-0x100-160
        ld bc,stefend-stefill
        ldir
        ld hl,sltab                     ; the line tables (the dots')
        ld de,SLT
        ld bc,1024
        ldir
        ld hl,STML                      ; the masks
        ld b,0
2:      ld a,l
        rlca
        rlca
        and 3
        ld c,a
        ld a,0xF0
        inc c
3:      dec c
        jr z,4F
        srl a
        jr 3B
4:      and 0xF0
        ld (hl),a                       ; pixels (x >> 6) & 3 to 3
        inc h
        ld a,l
        rlca
        rlca
        and 3
        xor 3
        ld c,a
        ld a,0xF0
        inc c
5:      dec c
        jr z,6F
        add a,a
        jr 5B
6:      and 0xF0
        ld (hl),a                       ; pixels 0 to (x >> 6) & 3
        dec h
        inc l
        djnz 2B
        ld hl,STTXT                     ; the text's lines: none yet
        ld de,STTXT+1
        ld bc,14*256-1
        ld (hl),0
        ldir
        xor a
        ld (STBUF0),a                   ; A: no picture; B: picture 0 (its number black: only the text's lines, unrolled)
        ld (STBUF0+1),a
        ld hl,1
        ld (stnext),hl
        ld (stready),hl
        ld hl,0
        ld (stlate),hl
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,0x80+SPAGE
        ld (uppage),a
        SCRTC 1,40
        SCRTC 6,29
        SCRTC 9,7
        SCRTC 12,0
        SCRTC 13,0
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld a,199                        ; the split: line 200 on from bank 2 (it comes a line later)
        ld (ASIC_SPLT),a
        ld a,0x20
        ld (ASIC_SSA),a
        ld a,0xA0
        ld (ASIC_SSA+1),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,stirq
        ld (irqgo),hl
        ei
        ld hl,0x4000                    ; B (bank 0) and the bottoms: 0
        ld b,64
        call stclr
        ld hl,0x8000+768
        ld b,8
7:      push bc
        push hl
        ld b,3
        call stclr
        pop hl
        ld de,0x800
        add hl,de
        pop bc
        djnz 7B
        xor a                           ; picture 0 into B's buffer
        call stload
        xor a
        ld (strow),a
        ld hl,0x0000                    ; A (bank 3): 0, 1 KB at a time between the text's lines
        ld (stclra),hl
; the text unrolls: line r at STREVEAL + 2 r (picture 0's number over it), into B
streveal:
        ld hl,(stclra)
        ld a,h
        cp 0xC0
        jr z,1F
        ld b,4
        call stclr
        ld (stclra),hl
1:      ld hl,(tick)
        ld de,STREVEAL
        or a
        sbc hl,de
        jr c,streveal
        srl h
        rr l
        ld a,h
        or a
        jr nz,2F
        ld a,l
        cp 14
        jr c,3F
2:      ld a,13
3:      ld hl,strow                     ; lines 0 to A due
        cp (hl)
        jr c,4F
        ld c,(hl)
        inc (hl)
        call stline
        jr 1B
4:      ld hl,(tick)
        ld de,STSHOW
        or a
        sbc hl,de
        jr c,streveal
        ld hl,(stclra)                  ; (A cleared by now)
        ld a,h
        cp 0xC0
        jr nz,streveal
        ld c,0                          ; A's text lines
5:      push bc
        ld a,c
        add a,STTXT/256
        ld h,a
        ld l,STTXB0
        ld a,c
        add a,STTXL0
        ld e,a
        ld d,SLT/256
        ld a,(de)
        add a,STTXB0
        ld b,a
        inc d
        ld a,(de)
        adc a,0
        ld d,a
        ld e,b
        ld bc,STTXW
        ldir
        pop bc
        inc c
        ld a,c
        cp 14
        jr nz,5B

; the pictures: m into A (odd) or B (even) once m - 1 shows
        ld a,1
        ld (stm),a
stpics: ld a,(stm)
        ld e,a
        ld d,0
1:      ld hl,(stnext)                  ; picture m - 1 shown: stnext > m - 1
        or a
        sbc hl,de
        jr c,1B
        ld a,(stm)
        and 1
        xor 1                           ; the screen: 0 A, 1 B
        call sterase
        ld a,(stm)
        and 1
        xor 1
        ld c,a
        ld a,(stm)
        call stload0
        ld a,(stm)
        and 1
        xor 1
        call stdraw
        ld a,(stm)
        inc a
        ld (stm),a
        ld l,a
        ld h,0
stmade: ld (stready),hl
        cp STNPIC
        jr nz,stpics
2:      ld hl,(stnext)                  ; the last shown, then to STEND
        ld de,STNPIC
        or a
        sbc hl,de
        jr c,2B
        ld a,(STNPIC-1)&1               ; in the end's fade: the screen not shown cleared (its spans), the text's lines 0
        call sterase
        ld hl,STTXT
        ld de,STTXT+1
        ld bc,14*256-1
        ld (hl),0
        ldir
3:      ld hl,(tick)
        ld de,STEND
        or a
        sbc hl,de
        jr c,3B
        ld a,((STNPIC-1)&1)^1           ; then the one shown (black by now)
        call sterase
        ld c,0
4:      push bc                         ; both screens' text lines 0
        ld a,c
        add a,STTXL0
        ld l,a
        ld h,SLT/256
        ld e,(hl)
        inc h
        ld d,(hl)
        inc h
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld a,STTXB0
        call 5F
        ex de,hl
        call 5F
        pop bc
        inc c
        ld a,c
        cp 14
        jr nz,4B
        ld a,1
        ld (SQUICK),a
        jp sstartq
5:      push hl                         ; (STTXW bytes from HL + STTXB0: 0)
        ld bc,STTXB0
        add hl,bc
        ld b,STTXW
6:      ld (hl),0
        inc hl
        djnz 6B
        pop hl
        ret

; the text's line C into its RAM line and into B (over picture 0)
stline: push bc
        ld hl,0                         ; C x STTXW
        ld de,STTXW
        ld b,c
        inc b
        jr 2F
1:      add hl,de
2:      djnz 1B
        push hl
        ld de,sttext
        add hl,de
        ld a,c
        add a,STTXT/256
        ld d,a
        ld e,STTXB0
        ld bc,STTXW
        ldir
        pop hl
        ld de,streveal_d
        add hl,de
        pop bc
        ld a,c
        add a,STTXL0
        ld e,a
        ld d,SLT/256+2                  ; B's line table
        ld a,(de)
        add a,STTXB0
        ld c,a
        inc d
        ld a,(de)
        adc a,0
        ld d,a
        ld e,c
        ld bc,STTXW
        ldir
        ret

; B x 256 bytes below HL: 0 (HL: the bottom after)
stclr:  ld (stcsp),sp
        ld de,0
1:      di
        ld sp,hl
        dup 128
        push de
        edup
        ld hl,0
        add hl,sp
        ld sp,(stcsp)
        ei
        dec b
        jp nz,1B
        ret

; picture A into screen A & 1 ^ 1's buffer (stload: into B's)
stload: ld c,1
stload0: ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        ld de,sttrapix
        add hl,de
        ld a,(hl)                       ; its page
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld de,STBUF0
        bit 0,c
        jr z,1F
        ld de,STBUF1
1:      ld bc,STBUFLEN
        jp stcopy

sttext: incbin "sttext.bin"
streveal_d: incbin "streveal.bin"

; ---- in bank 1 (stram): the fill, the trapezoids' draw and erase, the copy
stefill:                                ; the erase's fill (A 0): k bytes from STFILL - 0x100 - 2 k (SREC's room, the dots' later)
        disp STFILL-0x100-160
        dup 80
        ld (de),a
        inc de
        edup
        assert $ == STFILL-0x100
        jp enext
        ent
stefend:
stram:
        disp STFILL-160
        dup 80                          ; the draw's fill (A 0xF0): k bytes from STFILL - 2 k
        ld (de),a
        inc de
        edup
        assert $ == STFILL
        jp dlast

; BC bytes from page A (0x80 + page) at HL to DE; page SPAGE again after
stcopy: ld (uppage),a
        push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        ldir
        ld a,0x80+SPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret

; the line tables' page for screen A (0: A, 1: B) into the routines
stlt:   add a,a
        add a,SLT/256
        ld (drow+1),a
        ld (stbrow+1),a
        ld (erow+1),a
        ld (berow+1),a
        ld (dfix+1),a
        ret

; screen A's picture (its buffer) drawn
stdraw: or a
        ld hl,STBUF0
        jr z,1F
        ld hl,STBUF1
1:      call stlt
        ld a,(hl)
        inc hl
        or a
        jr z,8F
        ld (stcnt),a
2:      call stfetch                    ; C line, B lines, IX xl, IY xr, BC' DE' their steps
        ld a,c
        sub STTXL0
        cp 14
        jr nc,3F
        add a,STTXT/256                 ; (the text's lines)
        ld (sttl),a
        call stbrow
        jr 4F
3:      call drow
4:      ld hl,(sttrp)
        ld a,(stcnt)
        dec a
        ld (stcnt),a
        jr nz,2B
8:      ld b,(hl)                       ; the shared bytes
        inc hl
        inc b
        dec b
        ret z
9:      ld c,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
dfix:   ld h,0
        ld l,c
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
        adc a,0
        ld d,a
        pop hl
        ld a,(hl)
        inc hl
        ld (de),a
        djnz 9B
        ret

; screen A's picture (its buffer) erased: its spans 0, in the text's lines the text
sterase: or a
        ld hl,STBUF0
        jr z,1F
        ld hl,STBUF1
1:      call stlt
        ld a,(hl)
        inc hl
        or a
        ret z
        ld (stcnt),a
2:      call stfetch
        ld a,c
        sub STTXL0
        cp 14
        jr nc,3F
        add a,STTXT/256
        ld (sttl),a
        call berow
        jr 4F
3:      call erow
4:      ld hl,(sttrp)
        ld a,(stcnt)
        dec a
        ld (stcnt),a
        jr nz,2B
        ret

; a trapezoid from HL: C its line, B its lines, IX xl, IY xr, BC' dxl, DE' dxr; sttrp the next (popped, the interrupts off)
stfetch: di
        ld (stfsp),sp
        ld sp,hl
        pop bc
        pop ix
        exx
        pop bc
        exx
        pop iy
        exx
        pop de
        exx
        ld (sttrp),sp
        ld sp,(stfsp)
        ei
        ret

; a trapezoid's lines drawn (not the text's): the first byte its pixels, the last its, between 0xF0
drow:   ld h,0                          ; (stlt: the line table)
        ld l,c
        ld a,ixh
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
        adc a,0
        ld d,a                          ; DE the first byte
        ld a,iyh
        sub ixh
        jr c,dnext
        jr z,dsing
        ex af,af'
        ld h,STML/256
        ld a,ixl
        ld l,a
        ld a,(hl)
        ld (de),a
        inc de
        ex af,af'
        dec a
        jr z,dlast
        add a,a
        neg
        ld l,a
        ld h,STFILL/256-1
        ld a,0xF0
        jp (hl)
dlast:  ld h,STMR/256
        ld a,iyl
        ld l,a
        ld a,(hl)
        ld (de),a
dnext:  exx
        add ix,bc
        add iy,de
        exx
        inc c
        djnz drow
        ret
dsing:   ld h,STMR/256
        ld a,iyl
        ld l,a
        ld a,(hl)
        ex af,af'
        dec h
        ld a,ixl
        ld l,a
        ex af,af'
        and (hl)
        jr z,dnext
        ld (de),a
        jr dnext

; the same in the text's lines: each byte the text's | the number's
stbrow:   ld h,0
        ld l,c
        ld a,ixh
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
        adc a,0
        ld d,a
        ld a,iyh
        sub ixh
        jr c,stbnext
        push bc
        ld b,a                          ; B: the bytes after the first
        ld h,STMR/256
        ld a,iyl
        ld l,a
        ld a,(hl)
        ld (stmr),a
        dec h
        ld a,ixl
        ld l,a
        ld c,(hl)                       ; C: this byte's pixels
        ld a,ixh                        ; HL: the text's
        ld l,a
        ld a,(sttl)
        ld h,a
1:      ld a,b
        or a
        jr nz,2F
        ld a,(stmr)
        and c
        ld c,a
2:      ld a,(hl)
        or c
        ld (de),a
        inc de
        inc l
        ld c,0xF0
        dec b
        jp p,1B
        pop bc
stbnext:  exx
        add ix,bc
        add iy,de
        exx
        ld a,(sttl)
        inc a
        ld (sttl),a
        inc c
        djnz stbrow
        ret

; a trapezoid's lines erased (not the text's): its bytes 0
erow:   ld h,0
        ld l,c
        ld a,ixh
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
        adc a,0
        ld d,a
        ld a,iyh
        sub ixh
        jr c,enext
        inc a
        add a,a
        neg
        ld l,a
        ld h,STFILL/256-2
        xor a
        jp (hl)
enext:  exx
        add ix,bc
        add iy,de
        exx
        inc c
        djnz erow
        ret

; the same in the text's lines: its bytes the text's
berow:  ld h,0
        ld l,c
        ld a,ixh
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
        adc a,0
        ld d,a
        ld a,iyh
        sub ixh
        jr c,benext
        push bc
        inc a
        ld c,a
        ld b,0
        ld a,(sttl)
        ld h,a
        ld a,ixh
        ld l,a
        ldir
        pop bc
benext: exx
        add ix,bc
        add iy,de
        exx
        ld a,(sttl)
        inc a
        ld (sttl),a
        inc c
        djnz berow
        ret

stfsp:  defw 0
stcnt:  defb 0
sttrp:  defw 0
stmr:   defb 0
sttl:   defb 0                          ; the text's page for the line (stbrow, berow: set from C)
stcsp:  defw 0
stclra: defw 0
strow:  defb 0
stm:    defb 0
        ent
stram_e:

; ---- in bank 2's SRAM: the interrupt, its variables, the pens of each tick
stsram:
        disp SRAM
stirq:  ld (stisp),sp
        ld sp,SISTACK
        call d2frame
        ld hl,(tick)                    ; the pens: the tick's
        ld de,STSTART
        or a
        sbc hl,de
        jr nc,1F
        ld hl,0
1:      ld de,STEND-STSTART
        ex de,hl
        or a
        sbc hl,de
        ex de,hl
        jr nc,2F
        ld hl,STEND-STSTART
2:      ld de,stpalix
        add hl,de
        ld l,(hl)
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        add hl,hl
        ld de,stpalix+STEND-STSTART+1
        add hl,de
        ld de,ASIC_PAL+2
        ld bc,6
        ldir
stpend: ld hl,(stnext)                  ; (the pens set: the tests' point)                  ; the picture due, if ready: tick >= STSHOW + stfr[stnext]
        ld a,l
        cp STNPIC
        jr nc,9F
        ld de,(stready)
        or a
        sbc hl,de
        jr nc,8F
        call stdue
        ex de,hl
        ld hl,(tick)
        or a
        sbc hl,de
        jr c,9F
        ld a,(stnext)
        and 1
        ld c,0x30                       ; m odd: A (bank 3, its bottoms at bank 2's 0)
        ld e,0x00
        jr nz,4F
        ld c,0x00                       ; even: B
        ld e,0xA0
4:      ld b,0xBC
        ld a,12
        out (c),a
        inc b
        out (c),c
        ld a,0x20
        ld (ASIC_SSA),a
        ld a,e
        ld (ASIC_SSA+1),a
        ld hl,(stnext)
        inc hl
        ld (stnext),hl
        jr 9F
8:      call stdue                      ; (not ready: late if due)
        ex de,hl
        ld hl,(tick)
        or a
        sbc hl,de
        jr c,9F
        ld hl,(stlate)
        inc hl
        ld (stlate),hl
9:      ld sp,(stisp)
        jp irqend
stdue:  ld hl,(stnext)                  ; picture stnext's tick: STSHOW + its frame
        ld de,stfr
        add hl,de
        ld e,(hl)
        ld d,0
        ld hl,STSHOW
        add hl,de
        ret
stfr:   incbin "stfr.bin"               ; each picture's frame of the original's 120
stisp:  defw 0
stnext: defw 0                          ; the next picture to show
stready: defw 0                         ; the pictures below it made
stlate: defw 0
stpalix: incbin "stpal.bin"             ; each tick's pens (an index), then the pens 1 to 3 of each
        ent
stsram_e:
        assert SRAM+stsram_e-stsram <= SISTACK-64
