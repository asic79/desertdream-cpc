; The golden creature's part in welcome.xpr (poc/creature, README.md): block 2's page CPAGE (welcome.asm: cre1.bin, org 0xC000,
; laid into the page's free room), the upper ROM.  From centry (b0.inc: the tunnel's loop, all its pictures shown, at tick CTAKE).
; cgen.py makes the data (in block 2's free room: cgen.inc's pieces) and the rotozoom's frame (ckern.inc, cpswap.inc).
;
; 1. The picture (from CTAKE): mode 0, bank 0 a screen of 62 bytes a row (R1 = CPICR1), the picture at its bytes 18 to 61, lines 7 to
;    246; its pens faded by the interrupt (cpirq, line 255: the tune, then the fade's step for the tick).  Meanwhile the main loop
;    puts the rotozoom's things in RAM: texture B (0xC000, the upper ROM off), the frame's code (0x4000), picture 0 (buffer B),
;    the black sprites over the rows' first 24 bytes, picture 1's values.
; 2. The rotozoom (from tick CROTO, cswitch): each frame the code in RAM (ckern.inc) from line 304, then cborder: the tune, a new
;    picture's buffers and values each CPER frames; HALT to the raster interrupt at line 302 (csync), the next frame's start.
;    Buffers A (0x0000) and B (0x4000): the one shown, the one being made.  The texture's columns 0 to 63 the lower ROM's page 7
;    at 0x8000 (RMR2 0xB7), 64 to 127 the RAM at 0xC000: a texel at 0x8000 + 256 x column + row.
; 3. Past the last picture (cend): standard frames again, black, the tune by the interrupt (the next part: not yet).
;
; RAM: bank 0 the picture's screen, then buffer A (its first 2 KB) and the volumes' sink (0x0800); bank 1 buffer B (its first 2 KB:
; the buffers are the kernel's stack too, so not under the texture's ROM), the frame's code (0x4800); bank 2 CRAM (0x8800: the code
; the interrupt and the copies run, the variables), the tune's; bank 3 texture B.
CPAGE   equ PG2_1
CTAKE   equ 6742                        ; (the tunnel black from 6742: tunnel.py's TOFF)
CRAM    equ 0x8800
CFRAM   equ 0x4800
CSINK   equ 0x0800                      ; (the volumes' copy before the tune's first: RAM no one reads)
CSYNCL  equ 38                          ; the sync: the border frame's line 38 (line 302)
CSYNCW  equ 21                          ; (us: csync's wait, measured: cfr from line 304, 1 us in)

        macro CWAIT n                   ; n us (B destroyed; n >= 5)
        ld b,((n)-1)/4
        djnz $
        dup ((n)-1)%4
        nop
        edup
        endm
        macro CCRTC r,v                 ; 14 us
        ld bc,0xBC00+(r)
        out (c),c
        ld bc,0xBD00+(v)
        out (c),c
        endm
        macro CFILL top,n               ; n bytes below top: 0 (interrupts off; B, DE destroyed)
        ld (CRSP),sp
        ld sp,top
        ld de,0
        ld b,(n)/32
1:      dup 16
        push de
        edup
        djnz 1B
        ld sp,(CRSP)
        endm

        include "cgen.inc"

; ---- from centry (the tunnel's colours black): the picture's screen and its fade, then the rotozoom's things
cstart: ld sp,STACK
        ld a,GA_MODE0_LOUP
        ld (garom),a
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,ASIC_PAL                  ; the pens, the border, the sprites' pens: black
        ld de,ASIC_PAL+1
        ld (hl),0
        ld bc,0x3F
        ldir
        ld hl,ASIC_SPR+4                ; no sprites yet
        ld de,8
        ld b,16
1:      ld (hl),0
        add hl,de
        djnz 1B
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld a,255
        ld (ASIC_PRI),a
        ld (CRSP),sp                    ; the sprites 0 to 14 all pen 1 (black), 3 across and 5 down: x4, the rows' first 24 bytes
        ld sp,ASIC_SPRRAM+15*256        ; and every line (whether the ASIC counts a sprite's lines from the 312-line frame or from
        ld hl,0x0101                    ; each one-line CRTC frame: wipe/README.md)
        ld b,15*256/32
1:      dup 16
        push hl
        edup
        djnz 1B
        ld sp,(CRSP)
        ld ix,ASIC_SPR
        ld hl,0                         ; Y
        ld c,5
2:      ld de,0                         ; X
        ld b,3
3:      ld (ix+0),e
        ld (ix+1),d
        ld (ix+2),l
        ld (ix+3),h
        push bc
        ld bc,8
        add ix,bc
        ex de,hl
        ld bc,64
        add hl,bc
        ex de,hl
        pop bc
        djnz 3B
        ld de,64
        add hl,de
        dec c
        jr nz,2B
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,cram                      ; the RAM's code
        ld de,CRAM
        ld bc,cram_e-cram
        ldir
        ld hl,cpirq
        ld (irqgo),hl
        xor a
        ld (b_on),a
        CCRTC 1,CPICR1                  ; the picture's screen: bank 0, 62 bytes a row
        CCRTC 12,0
        CCRTC 13,0
        im 1
        ei
        ld hl,0x4000                    ; bank 0 clear, in 4 parts (the interrupts off while SP fills)
2:      di
        CFILL hl,0x1000
        ei
        ld de,-0x1000
        add hl,de
        ld a,h
        or l
        jr nz,2B
; the picture: line i at bank 0's slice (7 + i) & 7, row (7 + i) / 8, byte CPICX
        ld hl,cpicp
        ld de,CPICL0                    ; the screen's line
        call cpicr
        call cpicr
; buffer B (0x4000, below the frame's code: the stack runs in the buffers, so RAM to read too): clear, picture 0's rows at B + 24
        di
        CFILL 0x4800,0x800
        ei
        ld hl,cpic0
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld de,0x4000+CBUFOFF
        ld bc,63*32
        call ccopy
; texture B: 0xC000 clear (the rows 240 to 255 black), each column's 240 bytes at 0xC000 + 256 (column - 64)
        ld hl,0x0000
2:      di
        CFILL hl,0x1000
        ei
        ld de,-0x1000
        add hl,de
        ld a,h
        cp 0xC0
        jr nz,2B
        ld hl,ctexp
        ld de,0xC000
        call ctexr
        call ctexr
; the frame's code
        ld hl,cfram                     ; (packed: tools/build_welcome.sh, welcome.asm's cfram.bin)
        ld de,CFRAM
        call unzxp
; frame 0: picture 0 shown from B, picture 1 made into A
        ld a,0x10
        ld (cfront),a
        ld (cfr12+1),a
        inc a
        ld (cev12_1+1),a
        inc a
        ld (cev12_2+1),a
        inc a
        ld (cev12_3+1),a
        xor a
        ld (cback),a
        ld hl,CBUFOFF+63*32
        ld (cfr_sp+1),hl
        ld hl,0
        ld (cm),hl
        ld hl,cparp                     ; the records: picture 0's, then 1's into rb
        ld (cpp),hl
        ld a,(hl)
        ld (cpgr),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (cpa),de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (cpn),de
        di
        call cnextrec
        call cparm
        ei
        ifdef DLATE
        jp clate                        ; (the late banks meanwhile, from the RAM; cswitch from the interrupt at tick CROTO - 1)
        else
        jr $                            ; (cswitch from the interrupt at tick CROTO - 1)
        endif

; the picture's piece (HL: page, address, count; E: the screen's line, on past it): its lines, 44 bytes each; HL past it
cpicr:  call cpiece
1:      ld a,e                          ; the line's address: (L & 7) x 0x800 + (L >> 3) x 62 + CPICX
        and 7
        add a,a
        add a,a
        add a,a
        ld b,a
        ld c,0
        ld a,e
        rrca
        rrca
        rrca
        and 31
        ld l,a
        ld h,0
        push de
        ld d,h
        ld e,l
        add hl,hl                       ; x 31, x 2
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de
        add hl,hl
        add hl,bc
        ld bc,CPICX
        add hl,bc
        ex de,hl
        ld hl,(cpsrc)
        ld a,(cppage)
        ld bc,CPICW
        call ccopy
        ld (cpsrc),hl
        pop de
        inc e
        ld hl,cpcnt
        dec (hl)
        jr nz,1B
        pop hl
        ret
; texture B's piece (HL: page, address, count; D: the next column's page of RAM): its columns, 240 bytes each; HL past it
ctexr:  call cpiece
1:      push de
        ld hl,(cpsrc)
        ld a,(cppage)
        ld bc,240
        call ccopy
        ld (cpsrc),hl
        pop de
        inc d
        ld hl,cpcnt
        dec (hl)
        jr nz,1B
        pop hl
        ret
; a piece's page, address, count (HL) into cppage, cpsrc, cpcnt; HL past it, on the stack under the return
cpiece: ld a,(hl)
        ld (cppage),a
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (cpsrc),bc
        ld a,(hl)
        inc hl
        ld (cpcnt),a
        ex (sp),hl
        jp (hl)

; the next picture's record: A its page, HL its address (cpp, cpgr, cpa, cpn: the piece, its page, the record, records left)
cnextrec:
        ld hl,(cpn)
        dec hl
        ld a,h
        or l
        jr z,1F
        ld (cpn),hl
        ld hl,(cpa)
        ld de,24
        add hl,de
        ld (cpa),hl
        ld a,(cpgr)
        ret
1:      ld hl,(cpp)
        ld de,5
        add hl,de
        ld (cpp),hl
        ld a,(hl)
        ld (cpgr),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (cpa),de
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld (cpn),bc
        ex de,hl
        ret

; ---- from cpirq at tick CROTO - 1 (the raster interrupt at line 255, about 45 us into line 256; the ASIC's page in): the frame
; ends after row 32 (line 263), the next (264, the border's: 5 rows, its VSYNC at row 1, 272) dark; the rotozoom's pens, sprites,
; width; the tune (its volumes left for the frame's copy from here: b_on); the sync
cswitch:
        ld sp,STACK
        ifdef DLATE                     ; (clate's bank out, if it were still at it)
        xor a
        ld (ramcfg),a
        ld bc,0x7FC0
        out (c),c
        endif
        CCRTC 4,32
        CCRTC 6,0
        ld hl,cpal
        ld de,ASIC_PAL
        ld bc,32
        ldir
        ld hl,ASIC_SPR+4
        ld de,8
        ld b,15
1:      ld (hl),0x0F                    ; x4 by x4
        add hl,de
        djnz 1B
        CWAIT 400                       ; (to line 264 or past)
        CCRTC 4,4
        CCRTC 7,1
        CCRTC 1,28
        CCRTC 12,CBLACKMA>>8            ; line 304: the black line (bank 0's)
        CCRTC 13,CBLACKMA&255
        ld a,1
        ld (b_on),a
        ld a,0x80+CPAGE
        ld (uppage),a
        call d2frame                    ; tick CROTO
        ld bc,0x7F00+RMR2_P0
        out (c),c
        call cvol
        ld a,CPER
        ld (cfc),a
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld a,CSYNCL
        ld (ASIC_PRI),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,csync
        ld (irqgo),hl
        ei
        halt

cvol:   ld hl,(b_src)                   ; the tune's volumes for the frame's copy
        ld (csrc+1),hl
        ld hl,(b_dst)
        ld (cdst+1),hl
        ld a,(b_page)
        ld (cpg+1),a
        ret

; ---- the raster interrupt at line 302 (from 0x38: the ASIC's page in): to line 304, 1 us in
csync:  CCRTC 6,1                       ; (shown from line 304: the border frame's rows past)
        CWAIT CSYNCW
        ld bc,0x7F00+0xB0+PG2_7         ; the texture's columns 0 to 63 at 0x8000
        out (c),c
        jp cfr

; ---- the border (from the frame's code, about line 268: SP the stack, RAM at 0x4000, the upper ROM on): the tune, then the
; volumes for the next frame's copy, each CPER frames a new picture; HALT to the sync
cborder:
        ld a,0x80+CPAGE
        ld (uppage),a
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        call d2frame
        ld bc,0x7F00+RMR2_P0
        out (c),c
        call cvol
        ld hl,cfc
        dec (hl)
        call z,cnewpic
        ld a,(cfc)
        dec a
        call z,cprep
        CCRTC 12,CBLACKMA>>8            ; line 304: the black line
        CCRTC 13,CBLACKMA&255
        ei
        halt

; a new picture: the one made shown, the other buffer made next; the next picture's values into rb
cnewpic:
        ld (hl),CPER
        ld hl,(cm)
        inc hl
        ld (cm),hl
        ld de,CNSHOW
        or a
        sbc hl,de
        jp nc,cend
        ld a,(cback)
        ld (cfront),a
        ld (cfr12+1),a
        inc a
        ld (cev12_1+1),a
        inc a
        ld (cev12_2+1),a
        inc a
        ld (cev12_3+1),a
        ld a,(cfront)
        xor 0x10
        ld (cback),a
        ld hl,CBUFOFF+63*32
        jr z,1F
        ld hl,0x4000+CBUFOFF+63*32
1:      ld (cfr_sp+1),hl
        ld hl,(cm)                      ; (past the last, rb keeps its values)
        inc hl
        ld de,CNSHOW
        or a
        sbc hl,de
        ret nc
; rb's values from cstage (cprep's, the frame before): pops, quicker than cparm's ldi (this frame has the most to do)
        ld (cpsp),sp
        ld sp,cstage
        pop hl
        ld (rb+1),hl
        pop hl
        ld (rb_cu+1),hl
        pop hl
        ld (rb_q2+1),hl
        pop hl
        ld (rb_k31lo+1),hl
        pop hl
        ld a,l
        ld (rb_k31hi+1),a
        pop hl
        ld (rb_k30+1),hl
        pop hl
        ld (rb_c+1),hl
        pop hl
        ld (rb_d4v+1),hl
        pop hl
        ld (rb_m+1),hl
        pop hl
        ld (rb_u30+1),hl
        pop hl
        ld (cfr_du+1),hl
        pop hl
        ld (cfr_dv+1),hl
        ld sp,(cpsp)
        ret

; the frame before a new picture's: the record after it into cstage (if there is one: cm + 2 < CNSHOW)
cprep:  ld hl,(cm)
        inc hl
        inc hl
        ld de,CNSHOW
        or a
        sbc hl,de
        ret nc
        call cnextrec
        jp cstcopy

; the pens back from the reflection's (from the frame's code past line 262: the upper ROM's page on)
cprest: ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,cpal+2
        ld de,ASIC_PAL+2
        dup 30
        ldi
        edup
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ret

        include "cpswap.inc"

; ---- past the last picture (from cnewpic, the border's frame past its VSYNC): the frame on to line 311, standard frames from
; the next (R4 38, its VSYNC at row 34: line 272), black; the tune's volumes by the tune again
cend:   ld sp,STACK
        CCRTC 4,5
        CWAIT 330                       ; (past line 272: this frame's VSYNC)
        CCRTC 7,34
        call cvolc                      ; (the volumes the frame's copy would have made)
        xor a
        ld (b_on),a
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,ASIC_SPR+4
        ld de,8
        ld b,16
1:      ld (hl),0
        add hl,de
        djnz 1B
        ld a,CSYNCL
        ld (ASIC_PRI),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,cend2
        ld (irqgo),hl
        ei
        halt
cend2:  ld sp,STACK                     ; (line 302)
        CWAIT 1000                      ; (to the new frame, line 2 or so)
        CCRTC 4,38
        ld a,255
        ld (ASIC_PRI),a
        ld hl,cidle
        ld (irqgo),hl
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ei
        ifdef SINEDOTS
1:      ld hl,(tick)                    ; to SINEDOTS 3D (poc/sinedots): block 1, from page 0
        ld de,STAKE
        or a
        sbc hl,de
        jr c,1B
        jp sentry
        else
        jr $
        endif

; ---- in RAM (CRAM): the interrupt's and the copies' code (another page in the upper ROM while they run), the variables
cram:
        disp CRAM
; the raster interrupt while the picture shows (line 255; from 0x38, the ASIC's page in): the tune, the fade's step for the tick
cpirq:  ld hl,(tick)
        ld de,CROTO-1
        or a
        sbc hl,de
        jr nz,1F
        ld a,0x80+CPAGE
        ld b,UROM_PORT/256
        out (c),a
        jp cswitch
1:      call d2frame
        call cstep
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,cfade
        add hl,de
        ld a,0x80+CPAGE
        ld b,UROM_PORT/256
        out (c),a
        ld de,ASIC_PAL
        ld bc,32
        ldir
cpfaded: ld a,(uppage)                  ; (tools/test_creature.py: the pens written)
        ld b,UROM_PORT/256
        out (c),a
        jp irqend
; the fade's step at the tick: 0 before CFADEIN, then one more each 2 ticks to 15; from CFADEOUT one less each 2 to 0
cstep:  ld hl,(tick)
        ld de,CFADEIN
        or a
        sbc hl,de
        jr c,9F
        ld de,30
        or a
        sbc hl,de
        jr nc,1F
        add hl,de
        srl l
        ld a,l
        ret
1:      ld hl,(tick)
        ld de,CFADEOUT
        or a
        sbc hl,de
        ld a,15
        ret c
        ld de,32
        or a
        sbc hl,de
        jr nc,9F
        add hl,de
        srl l
        sub l
        ret
9:      xor a
        ret
; after the last picture: the tune
cidle:  call d2frame
        jp irqend
; a copy from another page (A: its byte, 0x80 + page; HL from, DE to, BC bytes); the upper ROM's page CPAGE again after
ccopy:  ld (uppage),a
        push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        ldir
        ld a,0x80+CPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret
; a picture's record (A: its page, HL: it) into rb and the frame (cgen.py's Steps.record)
cparm:  ld b,UROM_PORT/256
        out (c),a
        ld de,rb+1
        ldi
        ldi
        ld de,rb_cu+1
        ldi
        ldi
        ld de,rb_q2+1
        ldi
        ldi
        ld de,rb_k31lo+1
        ldi
        ldi
        ld de,rb_k31hi+1
        ldi
        inc hl
        ld de,rb_k30+1
        ldi
        ldi
        ld de,rb_c+1
        ldi
        ldi
        ld de,rb_d4v+1
        ldi
        ldi
        ld de,rb_m+1
        ldi
        ldi
        ld de,rb_u30+1
        ldi
        ldi
        ld de,cfr_du+1
        ldi
        ldi
        ld de,cfr_dv+1
        ldi
        ldi
        ld bc,UROM_PORT+0x80+CPAGE
        out (c),c
        ret
; (cprep's) the record at A:HL into cstage (RAM: the upper ROM changes)
cstcopy: ld b,UROM_PORT/256
        out (c),a
        ld de,cstage
        ld bc,24
        ldir
        ld bc,UROM_PORT+0x80+CPAGE
        out (c),c
        ret
; the volumes the frame would have copied (cend)
cvolc:  ld a,(b_page)                   ; (from the tune's block: music.inc's tvol)
        ld hl,(b_src)
        ld de,(b_dst)
        call tvol
        ld bc,UROM_PORT+0x80+CPAGE
        out (c),c
        ret
CRSP:   defw 0                          ; SP while a fill runs
cpsp:   defw 0                          ; SP while cpswap runs
cfc:    defb 0                          ; the shown picture's frames left
cm:     defw 0                          ; the shown picture
cfront: defb 0                          ; the buffers' banks (R12's bits): shown, being made
cback:  defb 0
cpp:    defw 0                          ; the records: the piece (cparp), its page, the record, records left
cpgr:   defb 0
cpa:    defw 0
cpn:    defw 0
cstage: defs 24                         ; the next picture's record (cprep)
cppage: defb 0                          ; (cpiece: a piece of the picture or the texture)
cpsrc:  defw 0
cpcnt:  defb 0
        ifdef DLATE
; single cart: the tune's late banks (pack.py's late: dlate.inc) unpacked while the picture fades in, interrupts on (cpirq is in the
; RAM, and puts uppage back; the tune's bank reader puts ramcfg back): the stream's page as the upper ROM, the bank at 0x4000
clate:  ld hl,dlate
        ld b,DLATEN
1:      push bc
        di
        ld a,(hl)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
        ld (ramcfg),a
        ld bc,0x7F00+RMR2_P0            ; (the ASIC's page out: the bank at 0x4000)
        out (c),c
        out (c),a
        ex de,hl
        ld de,0x4000
        call zsinit
        ei
2:      ld bc,0x4000
        call zstep
        jr nz,2B
        pop hl
        pop bc
        djnz 1B
        di
        xor a
        ld (ramcfg),a
        ld bc,0x7FC0
        out (c),c
        ld a,0x80+CPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,1
        ld (cldone),a                   ; (tools/test_creature.py: the banks in before CROTO)
        ei
        jr $
cldone: defb 0
        include "dlate.inc"
        endif
        ent
cram_e:
        assert CRAM+cram_e-cram <= 0x8B00

; ---- the frame's code (RAM at CFRAM)
cfram:  incbin "cfram.zxp"               ; the code at CFRAM packed (welcome.asm assembles it as cfram.bin)
cfram_e:                                ; (unzxp: page 0's)
